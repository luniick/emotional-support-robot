"""Robot movements as data: poses (6 joint angles in degrees), light colours and timings.

Keeping the choreographies as data instead of hundreds of lines of repeated calls makes them
easy to read, test (joint limits, timing) and adjust.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Tuple

# typing.Tuple instead of tuple[...] so the module also runs on Python 3.8 (ROS Noetic)
Pose = Tuple[float, float, float, float, float, float]
Colour = Tuple[int, int, int]

# Joint limits of the myCobot 280 in degrees (J1-J5: +-165, J6: +-175).
JOINT_LIMITS: Pose = (165, 165, 165, 165, 165, 175)

ZERO: Pose = (0, 0, 0, 0, 0, 0)
IDLE_POSE: Pose = (88.68, -138.51, 155.65, -128.05, -90, -15.29)  # curled up ("snake")
IDLE_COLOUR: Colour = (50, 50, 50)
READY_COLOUR: Colour = (240, 240, 240)

HEAD_TILT: list[tuple[Pose, float]] = [
    ((0, 0, 0, -10, -20, 0), 0.5),
    ((0, 0, 0, 10, 20, 0), 0.5),
    (ZERO, 0.5),
]


@dataclass(frozen=True)
class BreathingPhase:
    """One side of the box: move to a corner while the light changes, for ``seconds``."""

    name: str
    corner: Pose
    speed: int
    colours: tuple[Colour, ...] = ()


@dataclass(frozen=True)
class Breathing:
    start_pose: Pose = (-90, 30, 15, -45, 90, 0)
    start_colour: Colour = (0, 0, 255)
    phase_seconds: float = 4.0  # box breathing: 4 s in, 4 s hold, 4 s out, 4 s hold
    phases: tuple[BreathingPhase, ...] = (
        BreathingPhase("breathe in", (45, 30, 15, -45, -45, 0), 17,
                       ((0, 60, 255), (0, 120, 255), (0, 180, 255), (0, 240, 255))),
        BreathingPhase("hold", (30, 45, 90, -130, -30, 0), 10),
        BreathingPhase("breathe out", (-75, 45, 90, -130, 75, 0), 17,
                       ((0, 180, 255), (0, 120, 255), (0, 60, 255), (0, 0, 255))),
        BreathingPhase("hold", (-90, 30, 15, -45, 90, 0), 10),
    )


BREATHING = Breathing()
BREATHING_CYCLES = {"ANXIOUS_SHORT": 3, "ANXIOUS_MEDIUM": 9, "ANXIOUS_LONG": 30}


@dataclass(frozen=True)
class Dance:
    """A sequence of (pose, wait in seconds) repeated until the song ends. ``None`` = pause."""

    colour: Colour
    song_seconds: float
    steps: list[tuple[Pose | None, float]] = field(default_factory=list)
    speed: int = 100


def _repeat(moves: list[tuple[Pose | None, float]], times: int) -> list[tuple[Pose | None, float]]:
    return moves * times


_DANCE_208 = (
    _repeat([((-1.49, 115, -153.45, 30, -33.42, 137.9), 0.15), ((-1.49, 55, -153.45, 80, 33.42, 137.9), 0.15)], 3)
    + _repeat([((50, 15, 5, 20, 40, 0), 0.15), ((-50, -15, -5, -30, -56, 0), 0.15)], 3)
    + _repeat([((70, 25, 15, 15, 50, 0), 0.15), ((-70, -25, -15, -30, -56, 0), 0.15)], 3)
    + [(None, 0.35)]  # short pause without moving
    + _repeat([((0, 0, 0, 20, 30, 0), 0.15), ((-10, 20, 0, -45, -30, 0), 0.15)], 3)
    + [
        ((-90.0, 3.16, 0.08, -3.07, 90.52, -43.94), 0.15),
        ((22.58, 13.62, 22.5, 23.2, -88.24, -38.75), 0.15),
        ((-99.84, 3.86, -19.51, -36.29, -162.24, -25.4), 0.15),
        ((-99.84, -21.18, -23.73, -45.7, 87.53, -25.57), 0.15),
        ((87.53, -5.18, 7.11, -2.63, 87.18, -25.66), 0.15),
        ((88.15, -30.05, 47.19, -2.37, 87.09, -25.66), 0.15),
        ((88.15, 30.84, -50.44, -2.37, 87.01, -25.66), 0.15),
        ((88.06, -30.41, 57.83, -2.37, 87.01, -25.66), 0.15),
        ((96.32, 11.42, 71.36, 58.79, -91.49, -18.54), 0.15),
        ((-73.03, -75.67, 77.69, 54.14, 80.77, -20.83), 0.15),
        ((-97.64, -1.4, -17.4, -24.52, 81.38, -20.83), 0.15),
        ((-97.47, -1.4, -49.04, -27.94, 80.77, -20.91), 0.15),
        ((-98.26, -1.31, 33.83, -22.41, 80.94, -20.91), 0.15),
        ((-2.98, -50.44, 51.67, 36.38, 82.26, -21.35), 0.15),
        ((-85.16, -6.67, 6.15, -4.3, -79.62, -5.97), 0.15),
        ((-97.47, -1.4, -49.04, -27.94, 80.77, -20.91), 0.15),
    ]
)

_DANCE_244 = (
    _repeat([((0, -15, -20, 20, 40, 50), 0.15), ((0, 15, 20, 20, -40, 50), 0.15)], 3)
    + _repeat([
        ((-90.0, 3.16, 0.08, -3.07, 90.52, -43.94), 0.15),
        ((-89.47, 24.52, -35.41, -2.02, 78.92, -34.27), 0.1),
        ((-89.56, -27.86, 49.13, -15.38, 80.59, -34.27), 0.1),
        ((2.72, -0.79, 2.28, -0.17, -6.06, -2.19), 0.1),
        ((2.9, 4.21, 84.37, 41.66, -6.06, -2.19), 0.15),
    ], 3)
    + _repeat([((-1.49, 55, -150, 80, 100, 137.9), 0.15), ((-1.49, 115, -150, 30, -100, 137.9), 0.15)], 3)
    + _repeat([((0, 0, 0, 20, 30, 0), 0.15), ((-10, 20, 0, -45, -30, 0), 0.15)], 3)
)

DANCES = {
    "HAPPY_208": Dance(colour=(255, 20, 147), song_seconds=192, steps=_DANCE_208),
    "HAPPY_244": Dance(colour=(255, 140, 0), song_seconds=183, steps=_DANCE_244),
}


def all_poses() -> list[Pose]:
    """Every pose used anywhere (for limit checks)."""
    poses = [ZERO, IDLE_POSE, BREATHING.start_pose] + [p for p, _ in HEAD_TILT]
    poses += [phase.corner for phase in BREATHING.phases]
    for dance in DANCES.values():
        poses += [p for p, _ in dance.steps if p is not None]
    return poses
