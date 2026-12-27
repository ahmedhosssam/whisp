"""The floating window in the top-right corner that shows the animation.

To see it on its own, without the menu bar icon: uv run python -m whisp.popup (Ctrl+C to stop)
"""

import signal
import time

from AppKit import (
    NSApplication,
    NSApplicationActivationPolicyAccessory,
    NSBackingStoreBuffered,
    NSColor,
    NSPanel,
    NSScreen,
    NSStatusWindowLevel,
    NSView,
    NSWindowCollectionBehaviorCanJoinAllSpaces,
    NSWindowCollectionBehaviorFullScreenAuxiliary,
    NSWindowStyleMaskBorderless,
    NSWindowStyleMaskNonactivatingPanel,
)
from Foundation import NSRunLoop, NSRunLoopCommonModes, NSTimer
from Quartz import CABasicAnimation, CASpringAnimation, CGRectMake

from whisp.ink import SIZE, Ink
from whisp.log import log_errors, logger, setup
from whisp.voice_level import VoiceLevel

MARGIN = 12  # points from the screen's edges; also room for the pop to overshoot
FPS = 60


class Popup:
    """Floats above every app without taking focus or clicks."""

    def __init__(self, voice: VoiceLevel) -> None:
        self._voice = voice
        screen = NSScreen.mainScreen()
        area = screen.visibleFrame()  # excludes the menu bar
        logger.debug("Showing the popup on %s", screen.localizedName())
        side = SIZE + 2 * MARGIN
        self._panel = NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(
            CGRectMake(
                area.origin.x + area.size.width - side,
                area.origin.y + area.size.height - side,
                side,
                side,
            ),
            NSWindowStyleMaskBorderless | NSWindowStyleMaskNonactivatingPanel,
            NSBackingStoreBuffered,
            False,
        )
        self._panel.setLevel_(NSStatusWindowLevel)
        self._panel.setCollectionBehavior_(
            NSWindowCollectionBehaviorCanJoinAllSpaces
            | NSWindowCollectionBehaviorFullScreenAuxiliary
        )
        self._panel.setOpaque_(False)
        self._panel.setBackgroundColor_(NSColor.clearColor())
        self._panel.setHasShadow_(False)
        self._panel.setIgnoresMouseEvents_(True)
        self._panel.setHidesOnDeactivate_(False)

        self._ink = Ink(screen.backingScaleFactor())
        self._ink.layer.setPosition_((side / 2, side / 2))
        view = NSView.alloc().initWithFrame_(CGRectMake(0, 0, side, side))
        view.setWantsLayer_(True)
        view.layer().addSublayer_(self._ink.layer)
        self._panel.setContentView_(view)

    def show(self) -> None:
        """Pop onto the screen and start following the voice."""
        started = time.monotonic()

        @log_errors
        def on_frame(timer) -> None:
            try:
                self._ink.update(time.monotonic() - started, *self._voice.read())
            except Exception:
                timer.invalidate()  # or the same error would fill the log 60 times a second
                raise

        self._timer = NSTimer.timerWithTimeInterval_repeats_block_(1 / FPS, True, on_frame)
        # Common modes keep it moving while a menu is open.
        NSRunLoop.mainRunLoop().addTimer_forMode_(self._timer, NSRunLoopCommonModes)

        self._panel.orderFrontRegardless()  # unlike makeKeyAndOrderFront_, keeps focus where it is

        pop = CASpringAnimation.animationWithKeyPath_("transform.scale")
        pop.setFromValue_(0.1)
        pop.setToValue_(1.0)
        pop.setDamping_(14)
        pop.setStiffness_(220)
        pop.setDuration_(pop.settlingDuration())
        self._ink.layer.addAnimation_forKey_(pop, "pop")

        fade = CABasicAnimation.animationWithKeyPath_("opacity")
        fade.setFromValue_(0.0)
        fade.setToValue_(1.0)
        fade.setDuration_(0.2)
        self._ink.layer.addAnimation_forKey_(fade, "fade")

    def hide(self) -> None:
        """Stop the animation and take the popup off the screen."""
        self._timer.invalidate()
        self._panel.orderOut_(None)


def main() -> None:
    setup()
    app = NSApplication.sharedApplication()
    app.setActivationPolicy_(NSApplicationActivationPolicyAccessory)  # no Dock icon
    signal.signal(signal.SIGINT, signal.SIG_DFL)  # let Ctrl+C end AppKit's loop

    voice = VoiceLevel()
    popup = Popup(voice)
    popup.show()
    voice.start()
    app.run()


if __name__ == "__main__":
    main()
