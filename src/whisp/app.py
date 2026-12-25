"""Start Whisp in the menu bar and give the terminal back: uv run whisp"""

import subprocess
import sys

from whisp.single_instance import claim


def main() -> None:
    lock = claim()
    if not lock:
        print("Whisp is already running.")
        return
    lock.close()  # the menu bar app claims it for itself

    subprocess.Popen(
        [sys.executable, "-m", "whisp.menu_bar"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,  # keeps it running after the terminal closes
    )


if __name__ == "__main__":
    main()
