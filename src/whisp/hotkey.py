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
    NSEventTypeKeyDown,
)
from Foundation import NSTimer

from whisp.log import log_errors, logger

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

    @log_errors
    def on_held(_) -> None:
        nonlocal timer, holding
        timer = None
        holding = True
        logger.info("Option is held")
        on_press()

    def stop(then: Callable[[], None], why: str) -> None:
        nonlocal timer, holding
        if timer:
            timer.invalidate()
            timer = None
            logger.debug("Ignored Option, held under %s seconds: %s", HOLD_SECONDS, why)
        elif holding:
            holding = False
            logger.info("The hold ended: %s", why)
            then()

    # The log never says which key was pressed, or it would record what you type.
    @log_errors
    def on_event(event):
        nonlocal timer, was_down
        if event.type() == NSEventTypeFlagsChanged:
            keys = event.modifierFlags() & MODIFIERS
            if keys != OPTION:
                if keys & OPTION:
                    stop(on_cancel, "another modifier key was pressed")
                else:
                    stop(on_release, "Option was let go")
            elif not was_down:
                timer = NSTimer.scheduledTimerWithTimeInterval_repeats_block_(
                    HOLD_SECONDS, False, on_held
                )
            was_down = bool(keys & OPTION)
        elif event.type() == NSEventTypeKeyDown:
            stop(on_cancel, "a key was pressed")
        else:
            stop(on_cancel, "the mouse was clicked")
        return event

    mask = NSEventMaskFlagsChanged | NSEventMaskKeyDown | NSEventMaskLeftMouseDown
    # The global monitor sees the keys typed in other apps, the local one those typed in Whisp.
    NSEvent.addGlobalMonitorForEventsMatchingMask_handler_(mask, on_event)
    NSEvent.addLocalMonitorForEventsMatchingMask_handler_(mask, on_event)
