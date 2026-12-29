"""Firestore connection: one listener on the shared message document, and replies to it."""

from __future__ import annotations

import logging
import os
from typing import Callable

from . import protocol as msg

log = logging.getLogger(__name__)


class FirestoreChannel:
    """Wraps the shared document. ``credentials_path`` is a Firebase service-account key file;
    keep it outside the repository and pass it via the ``GOOGLE_APPLICATION_CREDENTIALS``
    environment variable or the ROS parameter ``~credentials``."""

    def __init__(self, credentials_path: str | None = None, client=None):
        if client is None:
            import firebase_admin
            from firebase_admin import credentials, firestore

            path = credentials_path or os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
            if not path:
                raise RuntimeError("set GOOGLE_APPLICATION_CREDENTIALS to the Firebase service-account key file")
            if not firebase_admin._apps:
                firebase_admin.initialize_app(credentials.Certificate(path))
            client = firestore.client()
        self._doc = client.collection(msg.COLLECTION).document(msg.DOCUMENT)
        self._watch = None
        self._skip_first = True

    def send(self, body: str) -> None:
        log.info("-> app: %s", body)
        self._doc.update({"body": body, "sender": msg.SENDER_ROBOT})

    def listen(self, handler: Callable[[str, str], None]) -> None:
        """Register exactly one listener. The first snapshot (the document's state at start-up)
        is skipped, so an old message does not trigger a behaviour when the node starts."""
        if self._watch is not None:
            raise RuntimeError("already listening")

        def on_snapshot(snapshots, changes, read_time):
            if self._skip_first:
                self._skip_first = False
                return
            if not snapshots:
                return
            data = snapshots[0].to_dict() or {}
            log.info("<- %s: %s", data.get("sender"), data.get("body"))
            handler(data.get("sender", ""), data.get("body", ""))

        self._watch = self._doc.on_snapshot(on_snapshot)

    def close(self) -> None:
        if self._watch is not None:
            self._watch.unsubscribe()
            self._watch = None
