"""Paste text wherever the cursor is, in any app."""

from AppKit import NSPasteboard, NSPasteboardTypeString, NSWorkspace
from Quartz import (
    CGEventCreateKeyboardEvent,
    CGEventPost,
    CGEventSetFlags,
    CGPreflightPostEventAccess,
    kCGEventFlagMaskCommand,
    kCGHIDEventTap,
)

from whisp.log import logger

V_KEY = 9


def paste(text: str) -> None:
    """Put the text on the clipboard, then press Command+V."""
    app = NSWorkspace.sharedWorkspace().frontmostApplication()
    logger.info("Pasting into %s: %s", app.localizedName() if app else "no app", text)

    clipboard = NSPasteboard.generalPasteboard()
    clipboard.clearContents()
    if not clipboard.setString_forType_(text, NSPasteboardTypeString):
        logger.error("macOS refused to put the text on the clipboard")
    if not CGPreflightPostEventAccess():
        logger.error("The Accessibility permission is missing, so macOS will ignore the paste")
    # The release has no Command, or macOS thinks it's still held and Option never looks alone again.
    for down, modifiers in ((True, kCGEventFlagMaskCommand), (False, 0)):
        event = CGEventCreateKeyboardEvent(None, V_KEY, down)
        CGEventSetFlags(event, modifiers)
        CGEventPost(kCGHIDEventTap, event)
