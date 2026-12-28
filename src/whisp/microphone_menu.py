"""The Microphone submenu: chooses which mic Whisp records from."""

from collections.abc import Callable
from functools import partial

import rumps
from Foundation import NSObject

from whisp import microphones
from whisp.log import log_errors, logger


class _BeforeOpening(NSObject):
    """Calls `update` each time the menu is about to open."""

    update: Callable[[], None]

    @log_errors
    def menuNeedsUpdate_(self, menu) -> None:
        self.update()


class MicrophoneMenu:
    """Lists the mics that are connected, with a check mark on the one Whisp uses."""

    def __init__(self, app: rumps.App) -> None:
        self.item = rumps.MenuItem("Microphone")
        self._names: list[str] = []
        self._show()
        # So the list is right even if you've just connected your headphones.
        self._before_opening = _BeforeOpening.alloc().init()  # kept here, as the menu doesn't
        self._before_opening.update = self._show
        app.menu._menu.setDelegate_(self._before_opening)

    def _on_click(self, name: str, _) -> None:
        logger.info("Chose the mic %s", name)
        microphones.choose(name)
        self._show()

    def _show(self) -> None:
        """Make the submenu match the mics that are connected."""
        names = microphones.names()
        if names != self._names:
            logger.debug("The mics are now: %s", ", ".join(names) or "none")
            self._names = names
            if self.item:  # it has no menu to clear before the first mic
                self.item.clear()
            for name in names:
                self.item.add(rumps.MenuItem(name, callback=partial(self._on_click, name)))

        current = microphones.current()
        for name, item in self.item.items():
            item.state = name == current
        self.item.title = f"Microphone: {current}" if current else "Microphone"
