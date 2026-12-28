"""Capture the microphone in real time, in memory only: uv run record (Ctrl+C to stop)"""

import queue
import sys
import threading
import time
from collections.abc import Callable, Iterator

import numpy as np
import sounddevice as sd

from whisp import microphones
from whisp.log import logger, setup

SAMPLE_RATE = 16_000  # Hz, the rate Whisper expects
CHUNK_SECONDS = 0.032  # short, so the animation keeps up with the voice


def stream(stop: threading.Event | None = None) -> Iterator[np.ndarray]:
    """Yield mono float32 chunks (-1 to 1) as they are spoken, until the caller stops or sets `stop`.

    Capture runs on its own thread, so chunks queue up while the caller is busy
    instead of being lost.
    """
    chunks: queue.Queue[np.ndarray] = queue.Queue()

    def on_audio(data: np.ndarray, frames: int, time, status: sd.CallbackFlags) -> None:
        if status:
            logger.warning("The mic reported a problem: %s", status)
        chunks.put(data[:, 0].copy())  # sounddevice reuses its buffer

    with (
        microphones.reserve() as device,
        sd.InputStream(
            samplerate=SAMPLE_RATE,
            blocksize=int(SAMPLE_RATE * CHUNK_SECONDS),
            device=device,
            channels=1,
            dtype="float32",
            callback=on_audio,
        ) as mic,
    ):
        logger.info("Recording from %s.", sd.query_devices(mic.device)["name"])
        while not (stop and stop.is_set()):
            try:
                yield chunks.get(timeout=0.1)
            except queue.Empty:
                pass  # nothing from the mic yet; check `stop` again


def record(
    stop: threading.Event | None = None,
    on_chunk: Callable[[np.ndarray], None] | None = None,
) -> np.ndarray:
    """Record until Ctrl+C and return all the audio.

    Python sends Ctrl+C only to the main thread, so from any other thread, set `stop` instead.
    `on_chunk` gets each piece of audio as it arrives. Use it rather than opening the mic
    again: two streams at once stop each other.
    """
    if stop is None:
        logger.info("Listening... press Ctrl+C to stop.")
    started = time.monotonic()
    chunks: list[np.ndarray] = []
    try:
        for chunk in stream(stop):
            chunks.append(chunk)
            if on_chunk:
                on_chunk(chunk)
    except KeyboardInterrupt:
        sys.stdout.write("\n")  # the terminal shows ^C, so the next message needs its own line

    audio = np.concatenate(chunks) if chunks else np.zeros(0, np.float32)
    logger.info("Stopped. Recorded %.1f seconds.", len(audio) / SAMPLE_RATE)
    # Much less sound than time means the mic started late or dropped some of it.
    logger.debug(
        "The mic was in use for %.1f seconds. The loudest sound was %.3f, from 0 (silence) to 1.",
        time.monotonic() - started,
        np.abs(audio).max(initial=0),
    )
    return audio


def main() -> None:
    setup()
    record()


if __name__ == "__main__":
    main()
