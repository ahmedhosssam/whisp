"""Transcribe an audio/video file: uv run transcribe <file> [model]"""

import sys

from pywhispercpp.model import Model

from whisp.log import logger, setup


def timestamp(t: int) -> str:
    """whisper.cpp timestamps are in units of 10 ms."""
    minutes, seconds = divmod(t / 100, 60)
    return f"{int(minutes):02d}:{seconds:05.2f}"


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit("usage: uv run transcribe <audio-or-video-file> [model]")

    setup()
    path = sys.argv[1]
    model_name = sys.argv[2] if len(sys.argv) > 2 else "base.en"

    # Downloaded on first use. redirect_whispercpp_logs_to=None hides whisper.cpp's logs.
    model = Model(model_name, print_progress=False, redirect_whispercpp_logs_to=None)

    for segment in model.transcribe(path):
        logger.info("[%s -> %s] %s", timestamp(segment.t0), timestamp(segment.t1), segment.text)


if __name__ == "__main__":
    main()
