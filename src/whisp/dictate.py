"""Record your voice, then print what you said: uv run dictate [model]"""

import sys
import threading
from collections.abc import Callable
from functools import cache

import numpy as np
from huggingface_hub import hf_hub_download
from pywhispercpp.model import Model
from pywhispercpp.utils import redirect_stderr

from whisp.recording import record

DEFAULT_MODEL = "base.en"


class NoSoundError(Exception):
    """The mic delivered only silence, which is what macOS does when it isn't allowed."""


@cache  # loading takes a moment, so later dictations reuse the model
def load_model(model_name: str) -> Model:
    return Model(model_name, print_progress=False, redirect_whispercpp_logs_to=None)


@cache
def load_qwencleo_asr():
    """QwenCleo-ASR shrunk to 8 bits: 2.2 GB instead of 4.1. Downloaded on first use."""
    path = hf_hub_download(
        "reomar15/QwenCleo-ASR-transcribe-cpp-GGUF",
        "QwenCleo-ASR-1.7B-Q8_0.gguf",
        revision="08c66976a0496e1e3f1a88965eea123631e634fa",  # so the file can't change under us
    )
    with redirect_stderr(to=None):  # hides the logs it prints as soon as it's imported
        import transcribe_cpp

        transcribe_cpp.set_log_callback(None)
        return transcribe_cpp.Model(path)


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


def dictate_qwnecleo_asr(
    stop: threading.Event | None = None,
    on_chunk: Callable[[np.ndarray], None] | None = None,
) -> str:
    """Like dictate(), but with QwenCleo-ASR, for Egyptian Arabic mixed with English."""
    asr = load_qwencleo_asr()
    from transcribe_cpp import OutputTruncated  # down here because the load above hides its logs

    audio = record(stop, on_chunk)
    if not audio.any():
        raise NoSoundError(
            "No sound was captured. Allow your terminal to use the mic in "
            "System Settings > Privacy & Security > Microphone."
        )

    with asr.session() as session:
        try:
            return session.run(audio, language="ar").text  # English words still come out in English
        except OutputTruncated as error:
            # It got stuck repeating itself, often on a sound that isn't speech, or ran out of room.
            print("The model stopped early, so some words may be missing.", file=sys.stderr)
            return error.partial_result.text  # what it had by then, without the repeats


def main() -> None:
    model_name = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_MODEL
    try:
        text = dictate_qwnecleo_asr()
    except NoSoundError as error:
        sys.exit(str(error))
    print(f"\n{text or '(no speech detected)'}")


if __name__ == "__main__":
    main()
