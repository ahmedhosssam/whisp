"""Notice when the Option key is held down on its own."""

from collections.abc import Callable

from AppKit import (
    NSEvent,
    NSEventMaskFlagsChanged,
    NSEventModifierFlagCommand,
    NSEventModifierFlagControl,
    NSEventModifierFlagFunction,
    NSEventModifierFlagOption,
    NSEventModifierFlagShift,
    NSEventTypeSystemDefined,
)
from Foundation import NSProcessInfo, NSTimer
from Quartz import (
    CGEventSourceSecondsSinceLastEventType,
    kCGEventKeyDown,
    kCGEventLeftMouseDown,
    kCGEventOtherMouseDown,
    kCGEventRightMouseDown,
    kCGEventSourceStateCombinedSessionState,
)

from whisp.log import log_errors, logger

HOLD_SECONDS = 0.5  # how long Option must be held before anything starts
CHECK_SECONDS = 0.05  # how often to check for a shortcut while Option is held

OPTION = NSEventModifierFlagOption
MODIFIERS = (
    OPTION
    | NSEventModifierFlagCommand
    | NSEventModifierFlagControl
    | NSEventModifierFlagShift
    | NSEventModifierFlagFunction
)
# Any of these while Option is held makes it a shortcut.
PRESSES = (
    kCGEventKeyDown,
    kCGEventLeftMouseDown,
    kCGEventRightMouseDown,
    kCGEventOtherMouseDown,
    NSEventTypeSystemDefined,  # volume, brightness and the like
)


def _now() -> float:
    """Seconds since the Mac started, the clock that key events use."""
    return NSProcessInfo.processInfo().systemUptime()


def _pressed_since(moment: float) -> bool:
    """Whether any key or mouse button has been pressed since `moment`.

    It asks macOS when the last press was, not which key it was. Waiting to be told about keys
    isn't enough: when a shortcut belongs to an app, such as Option+Tab in a window manager,
    macOS tells only that app.
    """
    elapsed = _now() - moment
    return any(
        CGEventSourceSecondsSinceLastEventType(kCGEventSourceStateCombinedSessionState, press)
        < elapsed
        for press in PRESSES
    )


def watch_option(
    on_press: Callable[[], None],
    on_release: Callable[[], None],
    on_cancel: Callable[[], None],
) -> None:
    """Call on_press once Option has been held for HOLD_SECONDS, then on_release when it comes up.

    Letting go sooner does nothing, and neither does a shortcut such as Option+Tab. If the
    shortcut comes after on_press, on_cancel is called instead of on_release.
    """
    timer = None  # running while Option is held and nothing else has been pressed
    pressed_at = 0.0
    holding = False  # from on_press until on_release or on_cancel
    was_down = False  # so after a shortcut, Option must be let go before it counts again

    def stop(then: Callable[[], None], why: str) -> None:
        nonlocal timer, holding
        if not timer:
            return
        timer.invalidate()
        timer = None
        if holding:
            holding = False
            logger.info("The hold ended: %s", why)
            then()
        else:
            logger.debug("Ignored Option, held under %s seconds: %s", HOLD_SECONDS, why)

    @log_errors
    def on_check(_) -> None:
        nonlocal holding
        if _pressed_since(pressed_at):
            stop(on_cancel, "it was a shortcut")
        elif not holding and _now() - pressed_at >= HOLD_SECONDS:
            holding = True
            logger.info("Option is held")
            on_press()

    @log_errors
    def on_modifiers(event):
        nonlocal timer, pressed_at, was_down
        keys = event.modifierFlags() & MODIFIERS
        if keys == OPTION:
            if not was_down:
                pressed_at = event.timestamp()
                timer = NSTimer.scheduledTimerWithTimeInterval_repeats_block_(
                    CHECK_SECONDS, True, on_check
                )
        elif keys & OPTION:
            stop(on_cancel, "it was a shortcut with another modifier key")
        elif _pressed_since(pressed_at):  # the key came after the last check
            stop(on_cancel, "it was a shortcut")
        else:
            stop(on_release, "Option was let go")
        was_down = bool(keys & OPTION)
        return event

    # The global monitor sees the modifier keys pressed in other apps, the local one those
    # pressed in Whisp. Neither sees the other keys, so Whisp never knows what you type.
    NSEvent.addGlobalMonitorForEventsMatchingMask_handler_(NSEventMaskFlagsChanged, on_modifiers)
    NSEvent.addLocalMonitorForEventsMatchingMask_handler_(NSEventMaskFlagsChanged, on_modifiers)
