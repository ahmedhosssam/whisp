"""The menu bar app itself. app.py starts it in the background.

Hold Option to talk, and let go to paste what you said wherever the cursor is.

To keep it in the terminal and see the log as it runs: uv run python -m whisp.menu_bar
"""

import os
import sys
import threading
import time
from pathlib import Path

import numpy as np
import rumps
from AppKit import NSApplication, NSApplicationActivationPolicyAccessory
from PyObjCTools import AppHelper
from Quartz import CGRequestPostEventAccess

from whisp.dictate import NoSoundError
from whisp.hotkey import watch_option
from whisp.language_menu import LanguageMenu
from whisp.languages import Language, last_used
from whisp.log import PERMITTED, log_errors, logger, setup
from whisp.microphone_menu import MicrophoneMenu
from whisp.paste import paste
from whisp.popup import Popup
from whisp.single_instance import claim
from whisp.voice_level import VoiceLevel

ICON = Path(__file__).with_name("icon.png")

# Bluetooth headphones send pure silence for about a second, until their mic is really on.
MIC_ON = 0.00005  # any sound above this means it's on, even the faint noise of a quiet room
MIC_WAIT_SECONDS = 1.5  # after this, assume it's on, since some mics are silent until you speak


class Dictation:
    """Listens while Option is held, then transcribes and pastes. One at a time."""

    def __init__(self) -> None:
        self.language: Language | None = None  # none until the first model is ready
        self._listening = False
        self._busy = False  # from the start until the text is pasted

    def use(self, language: Language) -> None:
        """Dictate in this language from the next hold on. Its model must be loaded already."""
        if not self.language:
            watch_option(self.start, self.finish, self.cancel)
        self.language = language
        logger.info("Ready for %s. Hold Option to talk.", language.name)

    def start(self) -> None:
        if self._busy:
            logger.warning("Ignored this hold: the last dictation isn't finished yet")
            return
        self._listening = self._busy = True
        self._cancelled = False
        self._stop = threading.Event()
        self._popup = None  # shown once the mic is on, so that it means "speak now"
        # AppKit needs the main thread, so recording and transcribing get their own.
        threading.Thread(target=self._dictate, args=(self.language,), daemon=True).start()

    @log_errors
    def _show_popup(self, voice: VoiceLevel) -> None:
        if self._listening:  # or Option was let go before the mic was on
            self._popup = Popup(voice)
            self._popup.show()

    def finish(self) -> None:
        if self._listening:
            self._listening = False
            self._stop.set()
            if self._popup:
                self._popup.hide()

    def cancel(self) -> None:
        if self._listening:
            self._cancelled = True
            self.finish()

    def _dictate(self, language: Language) -> None:
        voice = VoiceLevel()
        started = time.monotonic()
        mic_on = False

        def on_chunk(chunk: np.ndarray) -> None:
            nonlocal mic_on
            if not mic_on:
                waited = time.monotonic() - started
                if np.abs(chunk).max() < MIC_ON and waited < MIC_WAIT_SECONDS:
                    return
                mic_on = True
                logger.debug("The mic was on after %.2f seconds", waited)
                AppHelper.callAfter(self._show_popup, voice)
            voice.hear(chunk)

        text = ""
        try:
            text = language.dictate(stop=self._stop, on_chunk=on_chunk)
        except NoSoundError as error:
            logger.error(error)
        finally:
            AppHelper.callAfter(self._done, text)

    @log_errors
    def _done(self, text: str) -> None:
        self._busy = False
        if self._cancelled:
            logger.info("Discarded the recording")
        elif text:
            paste(text)
        else:
            logger.info("Nothing to paste")


def end() -> None:
    """Quit at once, even in the middle of a dictation."""
    logger.info("Quitting")  # if the log ends without this, Whisp crashed or was killed
    # A normal exit crashes in the speech engine, which expects its model to be freed first.
    # Freeing it here wouldn't be enough, because that can't be done while it's transcribing.
    os._exit(0)


def main() -> None:
    setup()
    lock = claim()  # held until Whisp quits
    if not lock:
        logger.error("Whisp is already running.")
        sys.exit(1)

    NSApplication.sharedApplication().setActivationPolicy_(
        NSApplicationActivationPolicyAccessory  # no Dock icon
    )
    # Seeing Option in other apps and pasting both need the Accessibility permission.
    # macOS asks for it here if it's missing.
    if CGRequestPostEventAccess():
        logger.debug("The Accessibility permission is granted")
    else:
        logger.warning(
            "The Accessibility permission is missing, so Whisp can't notice Option or paste. "
            "Allow %s in System Settings > Privacy & Security > Accessibility.",
            PERMITTED,
        )

    rumps.events.before_quit.register(end)
    rumps.events.on_sleep.register(lambda: logger.info("The Mac is going to sleep"))
    rumps.events.on_wake.register(lambda: logger.info("The Mac woke up"))

    # template=True lets macOS recolor the icon for light and dark menu bars.
    app = rumps.App("Whisp", icon=str(ICON), template=True, quit_button="Quit")
    languages = LanguageMenu(app, Dictation())
    mics = MicrophoneMenu(app)
    app.menu = [languages.item, mics.item, rumps.separator]
    languages.choose(last_used())
    app.run()


if __name__ == "__main__":
    main()
