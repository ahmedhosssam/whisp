"""The menu bar app itself. app.py starts it in the background.

Hold Option to talk, and let go to paste what you said wherever the cursor is.

To keep it in the terminal and see any errors: uv run python -m whisp.menu_bar
"""

import sys
import threading
from pathlib import Path

import rumps
from AppKit import NSApplication, NSApplicationActivationPolicyAccessory
from PyObjCTools import AppHelper
from Quartz import CGRequestPostEventAccess

from whisp.dictate import NoSoundError, dictate_qwnecleo_asr, load_qwencleo_asr
from whisp.hotkey import watch_option
from whisp.paste import paste
from whisp.popup import Popup
from whisp.single_instance import claim
from whisp.voice_level import VoiceLevel

ICON = Path(__file__).with_name("icon.png")


class Dictation:
    """Listens while Option is held, then transcribes and pastes. One at a time."""

    def __init__(self) -> None:
        self._listening = False
        self._busy = False  # from the start until the text is pasted

    def start(self) -> None:
        if self._busy:
            return  # still transcribing the last one
        self._listening = self._busy = True
        self._cancelled = False
        self._stop = threading.Event()
        voice = VoiceLevel()
        self._popup = Popup(voice)
        self._popup.show()
        # AppKit needs the main thread, so recording and transcribing get their own.
        threading.Thread(target=self._dictate, args=(voice,), daemon=True).start()

    def finish(self) -> None:
        if self._listening:
            self._listening = False
            self._stop.set()
            self._popup.hide()

    def cancel(self) -> None:
        if self._listening:
            self._cancelled = True
            self.finish()

    def _dictate(self, voice: VoiceLevel) -> None:
        text = ""
        try:
            text = dictate_qwnecleo_asr(stop=self._stop, on_chunk=voice.hear)
        except NoSoundError as error:
            print(error, file=sys.stderr)
        finally:
            AppHelper.callAfter(self._done, text)

    def _done(self, text: str) -> None:
        self._busy = False
        if text and not self._cancelled:
            paste(text)


def main() -> None:
    lock = claim()  # held until Whisp quits
    if not lock:
        sys.exit("Whisp is already running.")

    NSApplication.sharedApplication().setActivationPolicy_(
        NSApplicationActivationPolicyAccessory  # no Dock icon
    )
    # Seeing Option in other apps and pasting both need the Accessibility permission.
    # macOS asks for it here if it's missing.
    CGRequestPostEventAccess()

    dictation = Dictation()
    # template=True lets macOS recolor the icon for light and dark menu bars.
    app = rumps.App("Whisp", title="…", icon=str(ICON), template=True, quit_button="Quit")

    def load() -> None:
        load_qwencleo_asr()
        AppHelper.callAfter(on_loaded)

    def on_loaded() -> None:
        app.title = None  # removes the "…"
        watch_option(dictation.start, dictation.finish, dictation.cancel)

    threading.Thread(target=load, daemon=True).start()  # so the icon doesn't wait for the model
    app.run()


if __name__ == "__main__":
    main()
