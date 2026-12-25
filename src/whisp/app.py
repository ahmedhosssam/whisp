"""The menu bar app: uv run whisp

Only the UI for now: the animation follows your voice, but nothing is recorded or transcribed.
"""

import signal

from AppKit import (
    NSApplication,
    NSApplicationActivationPolicyAccessory,
    NSImage,
    NSMenu,
    NSStatusBar,
    NSVariableStatusItemLength,
)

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
    app = NSApplication.sharedApplication()
    app.setActivationPolicy_(NSApplicationActivationPolicyAccessory)  # no Dock icon

    # AppKit's loop never returns to Python, so let Ctrl+C end the process directly.
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    icon = add_menu_bar_icon()  # noqa: F841 (the icon disappears if this is released)
    voice = VoiceLevel()
    popup = Popup(voice)
    popup.show()
    voice.start()
    app.run()


if __name__ == "__main__":
    main()
