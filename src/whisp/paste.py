"""Paste text wherever the cursor is, in any app."""

from AppKit import NSPasteboard, NSPasteboardTypeString
from Quartz import (
    CGEventCreateKeyboardEvent,
    CGEventPost,
    CGEventSetFlags,
    kCGEventFlagMaskCommand,
    kCGHIDEventTap,
)

V_KEY = 9


def paste(text: str) -> None:
    """Put the text on the clipboard, then press Command+V."""
    clipboard = NSPasteboard.generalPasteboard()
    clipboard.clearContents()
    clipboard.setString_forType_(text, NSPasteboardTypeString)
    # The release has no Command, or macOS thinks it's still held and Option never looks alone again.
    for down, modifiers in ((True, kCGEventFlagMaskCommand), (False, 0)):
        event = CGEventCreateKeyboardEvent(None, V_KEY, down)
        CGEventSetFlags(event, modifiers)
        CGEventPost(kCGHIDEventTap, event)
