"""Start Whisp in the menu bar and give the terminal back: uv run whisp"""

import subprocess
import sys

from whisp.log import LOG_FILE, logger, setup
from whisp.single_instance import claim


def main() -> None:
    setup()
    lock = claim()
    if not lock:
        logger.info("Whisp is already running.")
        return
    lock.close()  # the menu bar app claims it for itself

    with LOG_FILE.open("a") as errors:
        process = subprocess.Popen(
            [sys.executable, "-m", "whisp.menu_bar"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=errors,  # so errors printed by the libraries are kept too
            start_new_session=True,  # keeps it running after the terminal closes
        )
    logger.debug("Started the menu bar app in the background, as process %d", process.pid)


if __name__ == "__main__":
    main()
