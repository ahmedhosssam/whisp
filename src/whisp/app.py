"""The menu bar app: uv run whisp

Records you while the popup is on screen. Press Ctrl+C to stop, and what you said is
printed in the terminal.
"""

import signal
import sys
import threading

from AppKit import (
    NSApplication,
    NSApplicationActivationPolicyAccessory,
    NSImage,
    NSMenu,
    NSStatusBar,
    NSVariableStatusItemLength,
)
from PyObjCTools import AppHelper

from whisp.dictate import DEFAULT_MODEL, NoSoundError, dictate, load_model
from whisp.popup import Popup
from whisp.voice_level import VoiceLevel


def add_menu_bar_icon():
    """The icon beside the clock. With no Dock icon, its menu is how you quit."""
    item = NSStatusBar.systemStatusBar().statusItemWithLength_(NSVariableStatusItemLength)
    item.button().setImage_(
        NSImage.imageWithSystemSymbolName_accessibilityDescription_("waveform", "Whisp")
    )
    menu = NSMenu.alloc().init()
    menu.addItemWithTitle_action_keyEquivalent_("Quit Whisp", "terminate:", "q")
    item.setMenu_(menu)
    return item


def main() -> None:
    load_model(DEFAULT_MODEL)  # first, so the popup only appears once Whisp is ready to listen

    app = NSApplication.sharedApplication()
    app.setActivationPolicy_(NSApplicationActivationPolicyAccessory)  # no Dock icon
    icon = add_menu_bar_icon()  # noqa: F841 (the icon disappears if this is released)
    voice = VoiceLevel()
    popup = Popup(voice)
    stop = threading.Event()

    def on_ctrl_c(signum, frame) -> None:
        signal.signal(signal.SIGINT, signal.SIG_DFL)  # pressing it again quits at once
        stop.set()
        AppHelper.callAfter(popup.hide)

    def listen() -> None:
        try:
            text = dictate(stop=stop, on_chunk=voice.hear)
            print(f"\n{text or '(no speech detected)'}", flush=True)
        except NoSoundError as error:
            print(error, file=sys.stderr)
        finally:
            AppHelper.callAfter(app.terminate_, None)

    signal.signal(signal.SIGINT, on_ctrl_c)
    popup.show()
    # AppKit needs the main thread, so the dictation gets its own.
    threading.Thread(target=listen, daemon=True).start()
    app.run()


if __name__ == "__main__":
    main()
