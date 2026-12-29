# ESRA — Emotional Support Robot

ESRA is a small robot arm (Elephant Robotics myCobot 280) that reacts to how the user feels. The user talks to an Android app ("Hey ESRA, I'm nervous"); the app sends the recognised emotion through Firebase Firestore, and the robot answers with a movement and light routine:

- **Anxious / nervous:** a guided box-breathing exercise. The arm traces a square, one side per breathing phase (in – hold – out – hold), while its light fades between dark and light blue. Short, medium or long session (3, 9 or 30 cycles).
- **Happy:** a dance to the chosen song, until the song ends.
- **Wake word / not understood:** the robot straightens up and tilts its "head" to show that it is listening.

University team project on human–robot interaction. **This repository contains the robot side, which I wrote:** the ROS node in Python that listens to the app's messages and controls the arm. The Android app (speech recognition, wake word, music) was written by a teammate and is not included.

## Architecture

```text
Android app  ──writes {sender: ANDROID, body}──▶  Firestore document  ──listener──▶  ROS node (Python)
     ▲                                               android-robot-communication/      │
     └──────────────reads {sender: ROBOT, body}──────── MESSAGE ◀──── replies ─────────┤
                                                                                          ▼
                                                                    myCobot 280 (Wi-Fi socket or USB)
```

| Module | Purpose |
| --- | --- |
| `protocol.py` | Message names shared with the app |
| `choreography.py` | Poses, colours and timings of all routines, as data |
| `controller.py` | Turns messages into behaviours; one worker thread, cancellable at every step |
| `firestore_channel.py` | One Firestore listener and the robot's replies |
| `scripts/esra_node.py` | ROS node; publishes received messages and behaviour start/end on `esra/events` |
| `tools/enable_wifi.py` | Puts the arm into Wi-Fi mode |

Message flow: the app sends `WAKEWORD`, `NOMATCH`, `ANXIOUS_SHORT|MEDIUM|LONG`, `HAPPY_208|244` or `STOP`; the robot answers `AWAKE`, `NOMATCHRESPONSE`, `PLAYING`, `ANXIOUS_END` or `SNAKE` (idle).

## Design notes

- **Non-blocking listener.** Firestore calls the listener on its own thread. The listener only queues the next behaviour; a single worker thread runs it. A new emotion or `STOP` cancels the running behaviour, which stops within one movement step.
- **One listener.** The listener is registered once at start-up. The message from before the node started is ignored, so an old command does not start a dance.
- **Choreographies as data.** Each dance is a list of poses with timings, repeated until the song ends. Tests check every pose against the joint limits of the arm.
- **Timed breathing phases.** Each phase lasts 4 seconds (configurable in `choreography.py`): the arm moves to the next corner of the square while the light changes step by step.
- **No secrets in the code.** The Firebase key file, the robot's address and the Wi-Fi password come from environment variables or ROS parameters.

## Running

Requirements: ROS Noetic (Python 3.8), `pip install -r requirements.txt`, a Firebase project with the shared document, and the arm in Wi-Fi mode or connected by USB.

```bash
cd ros_ws && catkin_make && source devel/setup.bash
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/firebase-service-account.json   # never commit this file
roslaunch esra_robot esra.launch robot_host:=192.168.1.106                      # or serial_port:=/dev/ttyACM0
```

To put the arm into Wi-Fi mode (USB connection; if access is denied: `sudo chmod 666 /dev/ttyACM0`):

```bash
ESRA_WIFI_PASSWORD=... python3 tools/enable_wifi.py --ssid <network>
```

## Tests

The behaviours are tested with a simulated arm, message channel and clock, so they run without ROS or hardware:

```bash
pytest
```

They cover the replies to the app, the number of breathing cycles and the corners reached, the dance length, interrupting a dance with `STOP`, replacing a running behaviour, joint limits, and that only one Firestore listener exists.

This version was restructured after the project and has not yet been run on the physical arm again, so speeds and phase durations may need fine-tuning there.

## Tech

Python · ROS Noetic (rospy) · Firebase Firestore (firebase-admin) · pymycobot · threading · pytest

## License

MIT (see `LICENSE`). Covers the code in this repository only.
