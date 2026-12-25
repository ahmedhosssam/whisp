"""Make sure only one Whisp runs at a time."""

import fcntl
from pathlib import Path
from typing import TextIO

LOCK = Path.home() / "Library/Application Support/Whisp/whisp.lock"


def claim() -> TextIO | None:
    """Mark Whisp as running, or return None if it already is.

    Whisp counts as running until the returned file is closed. macOS closes it when the
    process ends, even after a crash.
    """
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    lock = LOCK.open("w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        lock.close()
        return None
    return lock
