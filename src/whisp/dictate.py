"""Record your voice, then print what you said: uv run dictate [model]"""

import logging
import sys
import threading
import time
from collections.abc import Callable
from functools import cache

import numpy as np
from pywhispercpp.constants import MODELS_DIR
from pywhispercpp.model import Model
from pywhispercpp.utils import redirect_stderr

from whisp.download import download
from whisp.log import PERMITTED, logger, setup
from whisp.recording import record

DEFAULT_MODEL = "base.en"
SILENCE = 0.01  # nobody spoke if the loudest sound is below this; normal speech is above 0.1

# Both models hide what they print while loading. If they did it at the same time, the second
# could leave stderr hidden for good, and with it any crash.
_hiding_stderr = threading.Lock()


class NoSoundError(Exception):
    """The mic delivered only silence, which is what macOS does when it isn't allowed."""


def download_model(model_name: str, on_progress: Callable[[int], None] | None = None) -> str:
    """Get a Whisper model, 148 MB for base.en. pywhispercpp's own folder keeps it."""
    return download(
        "ggerganov/whisper.cpp",
        f"ggml-{model_name}.bin",
        revision="5359861c739e955e79d9a303bcbc70fb988958b1",  # so the file can't change under us
        folder=MODELS_DIR,
        on_progress=on_progress,
    )


@cache  # loading takes a moment, so later dictations reuse the model
def load_model(model_name: str) -> Model:
    path = download_model(model_name)
    started = time.monotonic()
    with _hiding_stderr:
        model = Model(path, print_progress=False, redirect_whispercpp_logs_to=None)
    logger.info("Loaded Whisper %s in %.1f seconds.", model_name, time.monotonic() - started)
    return model


def _log_engine(level: int, message: str) -> None:
    """Log what transcribe.cpp reports, except its debug messages, which are only noise."""
    levels = {1: logging.DEBUG, 2: logging.WARNING, 3: logging.ERROR}
    if level in levels:
        logger.log(levels[level], "transcribe.cpp: %s", message.rstrip())


def download_qwencleo_asr(on_progress: Callable[[int], None] | None = None) -> str:
    """Get QwenCleo-ASR shrunk to 8 bits: 2.2 GB instead of 4.1."""
    return download(
        "reomar15/QwenCleo-ASR-transcribe-cpp-GGUF",
        "QwenCleo-ASR-1.7B-Q8_0.gguf",
        revision="08c66976a0496e1e3f1a88965eea123631e634fa",  # so the file can't change under us
        on_progress=on_progress,
    )


@cache
def load_qwencleo_asr():
    path = download_qwencleo_asr()
    started = time.monotonic()
    # Hides the logs it prints as soon as it's imported.
    with _hiding_stderr, redirect_stderr(to=None):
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
            f"No sound was captured. Allow {PERMITTED} to use the mic in "
            "System Settings > Privacy & Security > Microphone."
        )

    logger.debug("Transcribing")
    started = time.monotonic()
    # suppress_nst leaves out notes such as [BLANK_AUDIO], which aren't speech.
    text = " ".join(segment.text for segment in model.transcribe(audio, suppress_nst=True))
    logger.debug(
        "Transcribed in %.1f seconds: %d characters", time.monotonic() - started, len(text)
    )
    return text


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
            f"No sound was captured. Allow {PERMITTED} to use the mic in "
            "System Settings > Privacy & Security > Microphone."
        )
    if np.abs(audio).max() < SILENCE:
        logger.debug("Not transcribing, because the loudest sound was below %s", SILENCE)
        return ""  # given only silence, this model makes up words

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
