"""Measure the voice level: how loud and how sharp your voice is right now.

The animation uses it to move with your voice. Only the latest 32 ms of sound is held,
and nothing is recorded or transcribed.
"""

import numpy as np
import sounddevice as sd

from whisp.log import logger
from whisp.recording import SAMPLE_RATE

BLOCK = 512  # samples per reading, about 32 ms
BANDS = 5  # slices of pitch, from deep to hissing

# Where each band starts and ends in the spectrum: 120 Hz to 5 kHz, evenly spaced to the ear.
_EDGES = (np.geomspace(120, 5000, BANDS + 1) * BLOCK / SAMPLE_RATE).astype(int)
_WINDOW = np.hanning(BLOCK)


class VoiceLevel:
    def __init__(self) -> None:
        self._block = np.zeros(BLOCK, np.float32)
        self._floor = -50.0  # dB, the room's own noise, learned while listening

    def hear(self, block: np.ndarray) -> None:
        """Take in the latest BLOCK samples of sound."""
        self._block = block

    def start(self) -> None:
        """Listen to the mic directly. Don't use this while recording; pass the audio to hear()."""

        def on_audio(data: np.ndarray, frames: int, time, status: sd.CallbackFlags) -> None:
            self.hear(data[:, 0].copy())  # sounddevice reuses its buffer

        try:
            self._stream = sd.InputStream(
                samplerate=SAMPLE_RATE,
                blocksize=BLOCK,
                channels=1,
                dtype="float32",
                callback=on_audio,
            )
            self._stream.start()
        except sd.PortAudioError as error:
            logger.error("The animation won't follow your voice, because the mic failed: %s", error)

    def read(self) -> tuple[float, np.ndarray]:
        """The volume from 0 to 1, and how much of the sound is in each band (adds up to 1)."""
        block = self._block
        loudness = 20 * np.log10(np.sqrt(np.mean(block**2)) + 1e-5)

        # Drop to a quieter room at once, but rise so slowly that speech doesn't count as noise.
        self._floor += (loudness - self._floor) * (0.3 if loudness < self._floor else 0.0005)
        self._floor = min(max(self._floor, -70.0), -35.0)
        volume = float(np.clip((loudness - self._floor - 8) / 36, 0, 1))

        spectrum = np.abs(np.fft.rfft(block * _WINDOW))
        bands = np.array([spectrum[a:b].max() for a, b in zip(_EDGES, _EDGES[1:])])
        bands = np.sqrt(bands) + 1e-6  # so the deep bands don't drown the others
        return volume, bands / bands.sum()
