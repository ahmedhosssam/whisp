"""Record your voice, then print what you said: uv run dictate [model]"""

import sys
from functools import cache

from pywhispercpp.model import Model

from whisp.recording import record


class NoSoundError(Exception):
    """The mic delivered only silence, which is what macOS does when it isn't allowed."""


@cache  # loading takes a moment, so later dictations reuse the model
def _load(model_name: str) -> Model:
    return Model(model_name, print_progress=False, redirect_whispercpp_logs_to=None)


def dictate(model_name: str = "base.en") -> str:
    """Record until Ctrl+C and return what was said, or "" if there was no speech."""
    # Loaded before recording, so a failed download can't cost you what you said.
    model = _load(model_name)

    audio = record()
    if not audio.any():
        raise NoSoundError(
            "No sound was captured. Allow your terminal to use the mic in "
            "System Settings > Privacy & Security > Microphone."
        )

    return " ".join(segment.text for segment in model.transcribe(audio))


def main() -> None:
    model_name = sys.argv[1] if len(sys.argv) > 1 else "base.en"
    try:
        text = dictate(model_name)
    except NoSoundError as error:
        sys.exit(str(error))
    print(f"\n{text or '(no speech detected)'}")


if __name__ == "__main__":
    main()
