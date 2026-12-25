"""The animation: a drop of ink that swells and changes shape with your voice."""

import math

import numpy as np
from Quartz import (
    CAGradientLayer,
    CALayer,
    CAShapeLayer,
    CATransaction,
    CGColorCreateSRGB,
    CGPathAddLines,
    CGPathCloseSubpath,
    CGPathCreateMutable,
    CGRectMake,
    kCAGradientLayerRadial,
)

from whisp.voice_level import BANDS

# Sizes in points
SIZE = 96  # the whole disc
CENTER = SIZE / 2
REST = 9  # radius of the drop when it's quiet
SWELL = 15  # how much the loudest voice adds to it
LOBES = 22  # how far its shape can stretch

NIGHT = (0.07, 0.06, 0.10)
CREAM = (1.00, 0.96, 0.86)
AMBER = (1.00, 0.74, 0.28)
CORAL = (1.00, 0.40, 0.30)
ROSE = (0.85, 0.20, 0.42)


def _gradient(size: float, stops) -> CAGradientLayer:
    """A round gradient centered on the disc. stops: (position from 0 center to 1 edge, rgb, alpha)."""
    layer = CAGradientLayer.layer()
    layer.setType_(kCAGradientLayerRadial)
    layer.setFrame_(CGRectMake(CENTER - size / 2, CENTER - size / 2, size, size))
    layer.setStartPoint_((0.5, 0.5))
    layer.setEndPoint_((1.0, 1.0))
    layer.setLocations_([position for position, _, _ in stops])
    layer.setColors_([CGColorCreateSRGB(*rgb, alpha) for _, rgb, alpha in stops])
    return layer


class Ink:
    """Call update() once per frame; the drawing is in .layer."""

    def __init__(self, scale: float) -> None:
        self._volume = 0.0
        self._tone = np.full(BANDS, 1 / BANDS)

        self.layer = CALayer.layer()
        self.layer.setFrame_(CGRectMake(0, 0, SIZE, SIZE))

        disc = _gradient(SIZE, [(0, (0.15, 0.10, 0.16), 0.96), (1, NIGHT, 0.96)])
        disc.setCornerRadius_(CENTER)
        disc.setMasksToBounds_(True)
        disc.setBorderWidth_(1)
        disc.setBorderColor_(CGColorCreateSRGB(*CREAM, 0.14))

        self._halo = _gradient(SIZE * 0.8, [(0, CORAL, 0.6), (1, ROSE, 0)])

        self._shape = CAShapeLayer.layer()
        self._shape.setFrame_(CGRectMake(0, 0, SIZE, SIZE))
        self._shape.setContentsScale_(scale)
        drop = _gradient(SIZE, [(0, CREAM, 1), (0.14, AMBER, 1), (0.42, CORAL, 1), (0.6, ROSE, 1)])
        drop.setMask_(self._shape)

        for layer in (disc, self._halo, drop):
            self.layer.addSublayer_(layer)

    def update(self, now: float, volume: float, tone: np.ndarray) -> None:
        """Draw the frame at `now` seconds. volume and tone are what VoiceLevel.read() returns."""
        rising = volume > self._volume
        self._volume += (volume - self._volume) * (0.5 if rising else 0.18)  # rise fast, fall gently
        self._tone += (tone - self._tone) * 0.2

        angle = np.linspace(0, math.tau, 72, endpoint=False)
        radius = REST + 0.7 * math.sin(now * 1.8) + SWELL * self._volume  # breathes when it's quiet
        for band, share in enumerate(self._tone):
            # Deep sounds pull the drop into broad lobes, sharp ones into many small ones.
            spin = now * (0.7 + 0.3 * band) * (-1) ** band
            radius = radius + LOBES * self._volume * share * np.cos((band + 2) * angle + spin)
        x = CENTER + radius * np.cos(angle)
        y = CENTER + radius * np.sin(angle)
        path = CGPathCreateMutable()
        CGPathAddLines(path, None, list(zip(x.tolist(), y.tolist())), len(angle))
        CGPathCloseSubpath(path)

        CATransaction.begin()
        CATransaction.setDisableActions_(True)  # every frame is drawn here; don't blend them
        self._shape.setPath_(path)
        self._halo.setOpacity_(0.15 + 0.85 * self._volume)
        CATransaction.commit()
