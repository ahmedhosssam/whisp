"""Record your voice, then print what you said: uv run dictate [model]"""

import logging
import sys
import threading
import time
from collections.abc import Callable
from functools import cache

import numpy as np
from huggingface_hub import hf_hub_download
from pywhispercpp.model import Model
from pywhispercpp.utils import redirect_stderr

from whisp.log import logger, setup
from whisp.recording import record

DEFAULT_MODEL = "base.en"


class NoSoundError(Exception):
    """The mic delivered only silence, which is what macOS does when it isn't allowed."""


@cache  # loading takes a moment, so later dictations reuse the model
def load_model(model_name: str) -> Model:
    return Model(model_name, print_progress=False, redirect_whispercpp_logs_to=None)


def _log_engine(level: int, message: str) -> None:
    """Log what transcribe.cpp reports, except its debug messages, which are only noise."""
    levels = {1: logging.DEBUG, 2: logging.WARNING, 3: logging.ERROR}
    if level in levels:
        logger.log(levels[level], "transcribe.cpp: %s", message.rstrip())


@cache
def load_qwencleo_asr():
    """QwenCleo-ASR shrunk to 8 bits: 2.2 GB instead of 4.1. Downloaded on first use."""
    logger.info("Loading QwenCleo-ASR. The first time, this downloads 2.2 GB.")
    started = time.monotonic()
    path = hf_hub_download(
        "reomar15/QwenCleo-ASR-transcribe-cpp-GGUF",
        "QwenCleo-ASR-1.7B-Q8_0.gguf",
        revision="08c66976a0496e1e3f1a88965eea123631e634fa",  # so the file can't change under us
    )
    with redirect_stderr(to=None):  # hides the logs it prints as soon as it's imported
        import transcribe_cpp

        transcribe_cpp.set_log_callback(_log_engine)
        model = transcribe_cpp.Model(path)
    logger.info("Loaded QwenCleo-ASR in %.1f seconds.", time.monotonic() - started)
    return model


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

    logger.debug("Transcribing")
    started = time.monotonic()
    with asr.session() as session:
        try:
            result = session.run(audio, language="ar")  # English words still come out in English
        except OutputTruncated as error:
            # It got stuck repeating itself, often on a sound that isn't speech, or ran out of room.
            logger.warning("The model stopped early, so some words may be missing: %r", error)
            result = error.partial_result  # what it had by then, without the repeats
    logger.debug(
        "Transcribed in %.1f seconds: %d characters", time.monotonic() - started, len(result.text)
    )
    return result.text


def main() -> None:
    setup()
    model_name = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_MODEL
    try:
        text = dictate_qwnecleo_asr()
    except NoSoundError as error:
        logger.error(error)
        sys.exit(1)
    logger.info("%s", text or "(no speech detected)")


if __name__ == "__main__":
    main()
