"""Notice when the Option key is held down on its own."""

from collections.abc import Callable

from AppKit import (
    NSEvent,
    NSEventMaskFlagsChanged,
    NSEventMaskKeyDown,
    NSEventMaskLeftMouseDown,
    NSEventModifierFlagCommand,
    NSEventModifierFlagControl,
    NSEventModifierFlagOption,
    NSEventModifierFlagShift,
    NSEventTypeFlagsChanged,
)

OPTION = NSEventModifierFlagOption
MODIFIERS = (
    OPTION | NSEventModifierFlagCommand | NSEventModifierFlagControl | NSEventModifierFlagShift
)


def watch_option(
    on_press: Callable[[], None],
    on_release: Callable[[], None],
    on_cancel: Callable[[], None],
) -> None:
    """Call on_press when Option goes down, then on_release when it comes up.

    If another key or a click comes in between, it was a shortcut such as Option+Left,
    so on_cancel is called instead of on_release.
    """
    holding = False
    was_down = False  # so a cancelled hold only starts again after Option is let go

    def on_event(event):
        nonlocal holding, was_down
        if event.type() == NSEventTypeFlagsChanged:
            keys = event.modifierFlags() & MODIFIERS
            if holding and keys != OPTION:
                holding = False
                on_cancel() if keys & OPTION else on_release()
            elif keys == OPTION and not was_down:
                holding = True
                on_press()
            was_down = bool(keys & OPTION)
        elif holding:
            holding = False
            on_cancel()
        return event

    mask = NSEventMaskFlagsChanged | NSEventMaskKeyDown | NSEventMaskLeftMouseDown
    # The global monitor sees the keys typed in other apps, the local one those typed in Whisp.
    NSEvent.addGlobalMonitorForEventsMatchingMask_handler_(mask, on_event)
    NSEvent.addLocalMonitorForEventsMatchingMask_handler_(mask, on_event)
