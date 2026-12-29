"""Messages exchanged with the Android app through one Firestore document.

Both sides write ``{"sender": ..., "body": ...}`` to ``android-robot-communication/MESSAGE``.
The robot reacts only to messages whose sender is ``ANDROID``.
"""

from __future__ import annotations

COLLECTION = "android-robot-communication"
DOCUMENT = "MESSAGE"

SENDER_APP = "ANDROID"
SENDER_ROBOT = "ROBOT"

# app -> robot
IDLE = "SNAKE"
WAKE_WORD = "WAKEWORD"
NO_MATCH = "NOMATCH"
STOP = "STOP"
HAPPY_SONGS = ("HAPPY_208", "HAPPY_244")
ANXIOUS_LENGTHS = ("ANXIOUS_SHORT", "ANXIOUS_MEDIUM", "ANXIOUS_LONG")

# robot -> app
AWAKE = "AWAKE"
PLAYING = "PLAYING"
NO_MATCH_RESPONSE = "NOMATCHRESPONSE"
ANXIOUS_END = "ANXIOUS_END"
