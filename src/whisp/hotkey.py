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
from Foundation import NSTimer

HOLD_SECONDS = 0.5  # how long Option must be held before anything starts

OPTION = NSEventModifierFlagOption
MODIFIERS = (
    OPTION | NSEventModifierFlagCommand | NSEventModifierFlagControl | NSEventModifierFlagShift
)


def watch_option(
    on_press: Callable[[], None],
    on_release: Callable[[], None],
    on_cancel: Callable[[], None],
) -> None:
    """Call on_press once Option has been held for HOLD_SECONDS, then on_release when it comes up.

    Letting go sooner does nothing. If another key or a click comes while it's held, it was
    a shortcut such as Option+Left, so on_cancel is called instead of on_release.
    """
    timer = None  # running while we wait to see if Option stays down
    holding = False
    was_down = False  # so a cancelled hold only starts again after Option is let go

    def on_held(_) -> None:
        nonlocal timer, holding
        timer = None
        holding = True
        on_press()

    def stop(then: Callable[[], None]) -> None:
        nonlocal timer, holding
        if timer:
            timer.invalidate()
            timer = None
        elif holding:
            holding = False
            then()

    def on_event(event):
        nonlocal timer, was_down
        if event.type() == NSEventTypeFlagsChanged:
            keys = event.modifierFlags() & MODIFIERS
            if keys != OPTION:
                stop(on_cancel if keys & OPTION else on_release)
            elif not was_down:
                timer = NSTimer.scheduledTimerWithTimeInterval_repeats_block_(
                    HOLD_SECONDS, False, on_held
                )
            was_down = bool(keys & OPTION)
        else:
            stop(on_cancel)
        return event

    mask = NSEventMaskFlagsChanged | NSEventMaskKeyDown | NSEventMaskLeftMouseDown
    # The global monitor sees the keys typed in other apps, the local one those typed in Whisp.
    NSEvent.addGlobalMonitorForEventsMatchingMask_handler_(mask, on_event)
    NSEvent.addLocalMonitorForEventsMatchingMask_handler_(mask, on_event)
