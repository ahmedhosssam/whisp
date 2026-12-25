"""Capture the microphone in real time, in memory only: uv run record (Ctrl+C to stop)"""

import queue
import sys
from collections.abc import Iterator

import numpy as np
import sounddevice as sd

SAMPLE_RATE = 16_000  # Hz, the rate Whisper expects
CHUNK_SECONDS = 0.1


def stream() -> Iterator[np.ndarray]:
    """Yield mono float32 chunks (-1 to 1) as they are spoken, until the caller stops.

    Capture runs on its own thread, so chunks queue up while the caller is busy
    instead of being lost.
    """
    chunks: queue.Queue[np.ndarray] = queue.Queue()

    def on_audio(data: np.ndarray, frames: int, time, status: sd.CallbackFlags) -> None:
        if status:
            print(f"mic: {status}", file=sys.stderr)
        chunks.put(data[:, 0].copy())  # sounddevice reuses its buffer

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        blocksize=int(SAMPLE_RATE * CHUNK_SECONDS),
        channels=1,
        dtype="float32",
        callback=on_audio,
    ):
        while True:
            yield chunks.get()


def record() -> np.ndarray:
    """Record until Ctrl+C, showing a live volume bar, and return all the audio."""
    print("Listening... press Ctrl+C to stop.")
    chunks: list[np.ndarray] = []
    try:
        for chunk in stream():
            chunks.append(chunk)
            volume = float(np.sqrt(np.mean(chunk**2)))
            bar = "#" * min(int(volume * 200), 40)
            print(f"\r[{bar:<40}]", end="", flush=True)
    except KeyboardInterrupt:
        pass

    audio = np.concatenate(chunks) if chunks else np.zeros(0, np.float32)
    print(f"\nStopped. Recorded {len(audio) / SAMPLE_RATE:.1f} seconds.")
    return audio


def main() -> None:
    record()


if __name__ == "__main__":
    main()
