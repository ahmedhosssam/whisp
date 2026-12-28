"""Which mic to record from: the one chosen in the menu, or else the one macOS uses.

macOS switches to a headset's mic when you connect it, so that's what Whisp uses by default.
"""

import threading
from collections.abc import Iterator
from contextlib import contextmanager

import sounddevice as sd

from whisp.single_instance import LOCK

CHOICE = LOCK.with_name("microphone.txt")  # the name of the mic chosen last

_portaudio = threading.Lock()  # held while a mic is open, since looking for mics would close it
_found: dict[str, int] = {}  # the mics seen in the last look, with PortAudio's number for each
_default: str | None = None  # the one macOS uses


def _look() -> None:
    """Find the mics that are connected right now."""
    global _found, _default
    # PortAudio only looks when it starts. sounddevice can restart it too, but hides stderr
    # meanwhile, which goes wrong if a speech model is loading and doing the same.
    sd._check(sd._lib.Pa_Terminate())
    sd._check(sd._lib.Pa_Initialize())
    _found = {mic["name"]: mic["index"] for mic in sd.query_devices() if mic["max_input_channels"]}
    _default = sd.query_devices(kind="input")["name"] if _found else None


def names() -> list[str]:
    """The mics that are connected. While one is recording, those from the last look."""
    if _portaudio.acquire(blocking=False):
        try:
            _look()
        finally:
            _portaudio.release()
    return list(_found)


def current() -> str | None:
    """The mic Whisp uses: the chosen one while it's connected, or else the one macOS uses."""
    chosen = CHOICE.read_text(encoding="utf-8") if CHOICE.exists() else None
    return chosen if chosen in _found else _default


def choose(name: str) -> None:
    """Use this mic from the next recording on, also after a restart."""
    CHOICE.write_text(name, encoding="utf-8")


@contextmanager
def reserve() -> Iterator[int | None]:
    """Give PortAudio's number for the current mic, which stays valid until the block ends."""
    with _portaudio:
        _look()
        yield _found.get(current())
