"""The menu bar icon while a model downloads: an arrow that keeps dropping into a tray.

To see it on its own: uv run python -m whisp.download_icon (Ctrl+C to stop)
"""

import signal
import time

from AppKit import (
    NSApplication,
    NSApplicationActivationPolicyAccessory,
    NSBezierPath,
    NSColor,
    NSImage,
    NSLineCapStyleRound,
    NSLineJoinStyleRound,
    NSStatusBar,
    NSStatusBarButton,
    NSVariableStatusItemLength,
)
from Foundation import NSRunLoop, NSRunLoopCommonModes, NSTimer

from whisp.log import log_errors, setup

FPS = 20
DROP_SECONDS = 1.2  # how long each arrow takes

# Sizes in points
SIZE = 20  # the same as icon.png
LINE = 1.6
TRAY = ((3.5, 7), (3.5, 3.5), (16.5, 3.5), (16.5, 7))
TOP, BOTTOM = 12, 7  # where the arrow's tip starts and lands


def _draw(*lines, alpha: float = 1.0) -> None:
    """Draw them in one stroke, so they don't get darker where they cross."""
    path = NSBezierPath.bezierPath()
    for start, *rest in lines:
        path.moveToPoint_(start)
        for point in rest:
            path.lineToPoint_(point)
    path.setLineWidth_(LINE)
    path.setLineCapStyle_(NSLineCapStyleRound)
    path.setLineJoinStyle_(NSLineJoinStyleRound)
    NSColor.blackColor().colorWithAlphaComponent_(alpha).setStroke()
    path.stroke()


def frame(moment: float) -> NSImage:
    """The icon at `moment`, from 0 when the arrow appears to 1 when it's gone."""
    fall = min(moment / 0.6, 1)
    tip = TOP + (BOTTOM - TOP) * fall * fall  # speeds up, as if it fell
    alpha = min(moment / 0.2, (1 - moment) / 0.2, 1)  # fades in, rests in the tray, fades out

    @log_errors
    def draw(_) -> bool:
        _draw(TRAY)
        shaft = ((10, tip + 6.5), (10, tip))
        head = ((7, tip + 3), (10, tip), (13, tip + 3))
        _draw(shaft, head, alpha=alpha)
        return True

    image = NSImage.imageWithSize_flipped_drawingHandler_((SIZE, SIZE), False, draw)
    image.setTemplate_(True)  # lets macOS recolor it for light and dark menu bars
    return image


class DownloadIcon:
    """Takes over the icon of a menu bar button from start() until stop()."""

    def __init__(self) -> None:
        self._timer = None

    def start(self, button: NSStatusBarButton) -> None:
        if self._timer:
            return
        self._button = button
        self._usual = button.image()
        started = time.monotonic()

        @log_errors
        def on_frame(_) -> None:
            button.setImage_(frame((time.monotonic() - started) / DROP_SECONDS % 1))

        self._timer = NSTimer.timerWithTimeInterval_repeats_block_(1 / FPS, True, on_frame)
        # Common modes keep it moving while the menu is open.
        NSRunLoop.mainRunLoop().addTimer_forMode_(self._timer, NSRunLoopCommonModes)

    def stop(self) -> None:
        if self._timer:
            self._timer.invalidate()
            self._timer = None
            self._button.setImage_(self._usual)


def main() -> None:
    setup()
    app = NSApplication.sharedApplication()
    app.setActivationPolicy_(NSApplicationActivationPolicyAccessory)  # no Dock icon
    signal.signal(signal.SIGINT, signal.SIG_DFL)  # let Ctrl+C end AppKit's loop

    item = NSStatusBar.systemStatusBar().statusItemWithLength_(NSVariableStatusItemLength)
    DownloadIcon().start(item.button())
    app.run()


if __name__ == "__main__":
    main()
