"""Pixel-only document quality signals (no text, no labels). Used as routing risk features.
Thresholds are fixed here before calibration and documented; they are not fitted on test data."""
from __future__ import annotations

import io

import numpy as np
from PIL import Image

BLUR_LAPVAR_MIN = 100.0    # below: soft or blurred text strokes
CONTRAST_MIN = 0.45        # page background minus darkest ink (p1), 0..1 scale
DARK_BG_MAX = 0.6          # median luminance below this: dark/photocopied page


def assess(png: bytes) -> dict:
    g = np.asarray(Image.open(io.BytesIO(png)).convert("L"), dtype=np.float32) / 255.0
    h, w = g.shape
    s = max(1, int(max(h, w) / 1400))          # normalise scale so scores compare across sizes
    g = g[::s, ::s]
    lap = (-4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]) * 255.0
    lapvar = float(lap.var())
    p1, med = np.percentile(g, [1, 50])
    contrast = float(med - p1)
    ink = float((g < 0.5).mean())
    flags = []
    if lapvar < BLUR_LAPVAR_MIN:
        flags.append("BLURRY")
    if contrast < CONTRAST_MIN:
        flags.append("LOW_CONTRAST")
    if med < DARK_BG_MAX:
        flags.append("DARK_BACKGROUND")
    return {"lapvar": round(lapvar, 1), "contrast": round(contrast, 3), "ink": round(ink, 4), "flags": flags}
