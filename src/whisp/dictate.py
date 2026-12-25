"""Record your voice, then print what you said: uv run dictate [model]"""

import sys

from pywhispercpp.model import Model

from whisp.recording import record


def main() -> None:
    model_name = sys.argv[1] if len(sys.argv) > 1 else "base.en"

    # Loaded before recording, so a failed download can't cost you what you said.
    model = Model(model_name, print_progress=False, redirect_whispercpp_logs_to=None)

    audio = record()
    if not audio.any():
        sys.exit(
            "No sound was captured. Allow your terminal to use the mic in "
            "System Settings > Privacy & Security > Microphone."
        )

    text = " ".join(segment.text for segment in model.transcribe(audio))
    print(f"\n{text or '(no speech detected)'}")


if __name__ == "__main__":
    main()
