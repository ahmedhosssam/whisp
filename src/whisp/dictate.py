"""Record your voice, then print what you said: uv run dictate [model]"""

import sys
import threading
from collections.abc import Callable
from functools import cache

import numpy as np
from pywhispercpp.model import Model

from whisp.recording import record

DEFAULT_MODEL = "base.en"


class NoSoundError(Exception):
    """The mic delivered only silence, which is what macOS does when it isn't allowed."""


@cache  # loading takes a moment, so later dictations reuse the model
def load_model(model_name: str) -> Model:
    return Model(model_name, print_progress=False, redirect_whispercpp_logs_to=None)


def dictate(
    model_name: str = DEFAULT_MODEL,
    stop: threading.Event | None = None,
    on_chunk: Callable[[np.ndarray], None] | None = None,
) -> str:
    """Record until Ctrl+C and return what was said, or "" if there was no speech.

    Outside the main thread, set `stop` to end the recording instead. `on_chunk` gets
    each piece of audio as it arrives.
    """
    # Loaded before recording, so a failed download can't cost you what you said.
    model = load_model(model_name)

    audio = record(stop, on_chunk)
    if not audio.any():
        raise NoSoundError(
            "No sound was captured. Allow your terminal to use the mic in "
            "System Settings > Privacy & Security > Microphone."
        )

    # suppress_nst leaves out notes such as [BLANK_AUDIO], which aren't speech.
    return " ".join(segment.text for segment in model.transcribe(audio, suppress_nst=True))


def main() -> None:
    model_name = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_MODEL
    try:
        text = dictate(model_name)
    except NoSoundError as error:
        sys.exit(str(error))
    print(f"\n{text or '(no speech detected)'}")


if __name__ == "__main__":
    main()
