"""The menu bar app itself. app.py starts it in the background.

To keep it in the terminal and see any errors: uv run python -m whisp.menu_bar
"""

import sys
from pathlib import Path

import rumps
from AppKit import NSApplication, NSApplicationActivationPolicyAccessory

from whisp.single_instance import claim

ICON = Path(__file__).with_name("icon.png")


def main() -> None:
    lock = claim()  # held until Whisp quits
    if not lock:
        sys.exit("Whisp is already running.")

    NSApplication.sharedApplication().setActivationPolicy_(
        NSApplicationActivationPolicyAccessory  # no Dock icon
    )
    # template=True lets macOS recolor the icon for light and dark menu bars.
    rumps.App("Whisp", icon=str(ICON), template=True, quit_button="Quit").run()


if __name__ == "__main__":
    main()
