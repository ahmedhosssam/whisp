"""Keep a log of what Whisp does in LOG_FILE, so a bug can be traced after it happened."""

import faulthandler
import logging
import platform
import sys
import threading
from collections.abc import Callable
from functools import wraps
from importlib.metadata import version
from logging.handlers import WatchedFileHandler
from pathlib import Path

LOG_FILE = Path.home() / "Library/Logs/Whisp/log.txt"
MAX_BYTES = 5_000_000  # past this, the next start moves the log to log.old.txt and begins a new one

# Who macOS gives the permissions to: Whisp.app, or the terminal when Whisp runs from the code.
PERMITTED = "Whisp" if getattr(sys, "frozen", False) else "your terminal"

logger = logging.getLogger("whisp")


def setup() -> None:
    """Start logging. Every command calls this first.

    Everything goes to LOG_FILE. The terminal gets the same messages, except the debug ones.
    """
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    if LOG_FILE.exists() and LOG_FILE.stat().st_size > MAX_BYTES:
        LOG_FILE.replace(LOG_FILE.with_name("log.old.txt"))

    # Watched, so a running Whisp moves to the new file if this one is renamed or deleted.
    file = WatchedFileHandler(LOG_FILE, encoding="utf-8")
    file.setFormatter(
        logging.Formatter(
            "%(asctime)s.%(msecs)03d %(levelname)-8s [%(process)d %(threadName)s] "
            "%(module)s.%(funcName)s:%(lineno)d  %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )
    # On the root logger, to also keep what the libraries log, such as failed downloads.
    logging.basicConfig(level=logging.INFO, handlers=[file])
    logger.setLevel(logging.DEBUG)

    messages = logging.StreamHandler(sys.stdout)
    messages.setLevel(logging.INFO)
    messages.addFilter(lambda record: record.levelno < logging.WARNING)
    logger.addHandler(messages)
    if sys.stderr.isatty():  # in the background it's the log file, which has the problems already
        problems = logging.StreamHandler(sys.stderr)
        problems.setLevel(logging.WARNING)
        logger.addHandler(problems)

    sys.excepthook = _on_crash
    threading.excepthook = lambda crash: _on_crash(
        crash.exc_type, crash.exc_value, crash.exc_traceback
    )
    # Crashes in native code, such as the speech engine, end Python before it can log anything.
    faulthandler.enable(LOG_FILE.open("a"))

    logger.debug(
        "===== Whisp %s, macOS %s on %s, Python %s: %s",
        version("whisp"),
        platform.mac_ver()[0],
        platform.machine(),
        platform.python_version(),
        " ".join(sys.argv),
    )


def _on_crash(kind, error, trace) -> None:
    if issubclass(kind, KeyboardInterrupt):
        logger.info("Stopped with Ctrl+C.")
    else:
        logger.critical("Nothing handled this error", exc_info=(kind, error, trace))


def log_errors(function: Callable) -> Callable:
    """Put this on every function macOS calls. It drops their errors without a word."""

    @wraps(function)
    def wrapper(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except Exception:
            logger.exception("%s failed", function.__qualname__)
            raise

    return wrapper
