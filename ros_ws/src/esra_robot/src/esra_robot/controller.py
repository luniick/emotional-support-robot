"""Reacts to messages from the app by running robot behaviours.

Design
------
- ``handle_message`` is called from the Firestore listener thread and never blocks: it cancels the
  running behaviour (if needed) and queues the next one.
- One worker thread runs the behaviours one after another.
- Behaviours wait through ``Context.wait``, which returns ``False`` as soon as the behaviour is
  cancelled, so STOP takes effect within one movement step.

The robot and the message channel are passed in, so the logic can be tested without hardware.
"""

from __future__ import annotations

import logging
import queue
import threading
import time
from typing import Callable, Optional, Protocol

from . import choreography as ch
from . import protocol as msg

log = logging.getLogger(__name__)


class Robot(Protocol):
    """The subset of the pymycobot API that the behaviours use."""

    def send_angles(self, angles, speed): ...
    def sync_send_angles(self, angles, speed, timeout=15): ...
    def set_color(self, r, g, b): ...
    def stop(self): ...


class Channel(Protocol):
    def send(self, body: str) -> None: ...


class Timer:
    """Real time. Tests replace it with a fake clock."""

    def now(self) -> float:
        return time.monotonic()

    def wait(self, cancelled: threading.Event, seconds: float) -> bool:
        """Wait ``seconds``; return False if cancelled meanwhile."""
        return not cancelled.wait(max(seconds, 0.0))


class Context:
    def __init__(self, robot: Robot, channel: Channel, timer: Timer, cancelled: threading.Event):
        self.robot, self.channel, self.timer, self.cancelled = robot, channel, timer, cancelled

    @property
    def active(self) -> bool:
        return not self.cancelled.is_set()

    def wait(self, seconds: float) -> bool:
        return self.timer.wait(self.cancelled, seconds)

    def move(self, pose, speed: int, wait: float = 0.0) -> bool:
        if not self.active:
            return False
        self.robot.send_angles(list(pose), speed)
        return self.wait(wait)

    def colour(self, rgb) -> None:
        self.robot.set_color(*rgb)


# ---------------------------------------------------------------------------
# Behaviours
# ---------------------------------------------------------------------------

def go_idle(ctx: Context, speed: int = 50) -> None:
    """Curl up and dim the light (the app shows the robot as sleeping)."""
    ctx.robot.send_angles(list(ch.IDLE_POSE), speed)
    ctx.colour(ch.IDLE_COLOUR)


def head_tilt(ctx: Context) -> bool:
    for pose, pause in ch.HEAD_TILT:
        if not ctx.move(pose, 50, pause):
            return False
    return True


def get_ready(ctx: Context, speed: int = 50) -> None:
    """Straighten up, white light, tilt the head: the robot is listening."""
    ctx.colour(ch.READY_COLOUR)
    if ctx.move(ch.ZERO, speed, 2.0):
        head_tilt(ctx)


def wake_up(ctx: Context) -> None:
    ctx.channel.send(msg.AWAKE)
    get_ready(ctx)


def no_match(ctx: Context) -> None:
    head_tilt(ctx)
    ctx.channel.send(msg.NO_MATCH_RESPONSE)


def breathe(ctx: Context, cycles: int, breathing: ch.Breathing = ch.BREATHING) -> None:
    """Box breathing: the arm traces a square, one side per phase, while the light changes."""
    ctx.channel.send(msg.PLAYING)
    ctx.colour(breathing.start_colour)
    if not ctx.move(breathing.start_pose, 50, 2.0):
        return
    for cycle in range(cycles):
        for phase in breathing.phases:
            log.info("breathing cycle %d: %s", cycle + 1, phase.name)
            if not ctx.move(phase.corner, phase.speed):
                return
            steps = max(len(phase.colours), 1)
            for colour in phase.colours or (None,):
                if colour is not None:
                    ctx.colour(colour)
                if not ctx.wait(breathing.phase_seconds / steps):
                    return
    ctx.channel.send(msg.ANXIOUS_END)
    get_ready(ctx, speed=30)


def dance(ctx: Context, song: str) -> None:
    """Repeat the song's choreography until the song is over, then go idle."""
    routine = ch.DANCES[song]
    ctx.channel.send(msg.PLAYING)
    ctx.colour(routine.colour)
    deadline = ctx.timer.now() + routine.song_seconds
    while ctx.active and ctx.timer.now() < deadline:
        for pose, pause in routine.steps:
            if not ctx.active or ctx.timer.now() >= deadline:
                break
            if pose is None:
                ctx.wait(pause)
            else:
                ctx.move(pose, routine.speed, pause)
    if ctx.active:
        ctx.channel.send(msg.IDLE)
        go_idle(ctx)


def stop(ctx: Context) -> None:
    ctx.channel.send(msg.IDLE)
    ctx.robot.stop()
    go_idle(ctx)


# ---------------------------------------------------------------------------
# Controller
# ---------------------------------------------------------------------------

class Controller:
    def __init__(
        self,
        robot: Robot,
        channel: Channel,
        timer: Optional[Timer] = None,
        on_event: Optional[Callable[[str], None]] = None,
    ):
        self.robot, self.channel = robot, channel
        self.timer = timer or Timer()
        self.on_event = on_event or (lambda event: None)
        self._queue: "queue.Queue[Optional[tuple[str, Callable[[Context], None]]]]" = queue.Queue()
        self._cancelled = threading.Event()
        self._lock = threading.Lock()
        self._worker = threading.Thread(target=self._run, name="esra-behaviours", daemon=True)
        self._worker.start()

    # called from the Firestore thread ------------------------------------------------
    def handle_message(self, sender: str, body: str) -> None:
        if sender != msg.SENDER_APP:
            return  # the robot's own replies come back through the same document
        behaviour = self._behaviour_for(body)
        if behaviour is None:
            log.warning("ignoring unknown message %r", body)
            return
        self.on_event(f"received {body}")
        # everything except "didn't understand" interrupts the current behaviour
        self.start(body, behaviour, interrupt=body != msg.NO_MATCH)

    def start(self, name: str, behaviour: Callable[[Context], None], interrupt: bool = True) -> None:
        """Queue a behaviour; with ``interrupt`` the running one is cancelled first."""
        with self._lock:
            if interrupt:
                self._cancelled.set()
            self._queue.put((name, behaviour))

    def _behaviour_for(self, body: str) -> Optional[Callable[[Context], None]]:
        if body == msg.IDLE:
            return go_idle
        if body == msg.WAKE_WORD:
            return wake_up
        if body == msg.NO_MATCH:
            return no_match
        if body == msg.STOP:
            return stop
        if body in msg.HAPPY_SONGS:
            return lambda ctx: dance(ctx, body)
        if body in msg.ANXIOUS_LENGTHS:
            return lambda ctx: breathe(ctx, ch.BREATHING_CYCLES[body])
        return None

    # worker thread --------------------------------------------------------------------
    def _run(self) -> None:
        while True:
            item = self._queue.get()
            try:
                if item is None:
                    return
                name, behaviour = item
                with self._lock:
                    if self._queue.empty():
                        self._cancelled = threading.Event()  # a fresh, uncancelled run
                    cancelled = self._cancelled
                if cancelled.is_set() and name != msg.STOP:
                    continue  # superseded by a newer message before it started
                self.on_event(f"start {name}")
                behaviour(Context(self.robot, self.channel, self.timer, threading.Event() if name == msg.STOP else cancelled))
                self.on_event(f"end {name}")
            except Exception:  # keep the node alive if one behaviour fails
                log.exception("behaviour failed")
            finally:
                self._queue.task_done()

    def wait_until_idle(self) -> None:
        """Block until all queued behaviours have finished (used by tests and shutdown)."""
        self._queue.join()

    def shutdown(self) -> None:
        self._cancelled.set()
        self._queue.put(None)
        self._worker.join(timeout=5)
