#!/usr/bin/env python3
"""Draw chaophraya's default wallpaper: a river at night.

Soft ribbons of light blue (the default focused border colour, #add8e6)
meander across a deep blue background, like the Chao Phraya winding through
the city lights. The result is the same on every run (fixed seed).

    python3 make-wallpaper.py                      # wallpaper.png, 3840x2160
    python3 make-wallpaper.py -W 1920 -H 1080 -o out.png

Needs numpy and Pillow (python-numpy, python-pillow).
"""
import argparse
import os

import numpy as np
from PIL import Image

TOP = np.array([0x07, 0x0e, 0x1a]) / 255     # sky-dark navy
BOTTOM = np.array([0x10, 0x23, 0x38]) / 255  # water-lit blue
GLOW = np.array([0x2a, 0x4a, 0x6a]) / 255    # haze over the river
RIBBON = np.array([0xad, 0xd8, 0xe6]) / 255  # light blue, #add8e6
WARM = np.array([0xff, 0xb8, 0x6b]) / 255    # a few lantern lights


def draw(width, height, seed=7):
    rng = np.random.default_rng(seed)
    # Work in units of the height so any size looks the same.
    y, x = np.mgrid[0:height, 0:width].astype(np.float32)
    u, v = x / height, y / height
    aspect = width / height

    # Background: vertical gradient plus a wide glow along the river's path.
    t = (v ** 1.3)[..., None]
    img = TOP * (1 - t) + BOTTOM * t
    glow = np.exp(-(((v - 0.62) / 0.28) ** 2)) * np.exp(-(((u - aspect * 0.55) / (aspect * 0.7)) ** 2))
    img += GLOW * (0.35 * glow)[..., None]

    # The river: ribbons sharing one meandering path, each with its own
    # offset, width and phase, so they braid like currents.
    xs = u[0]
    def path(phase):
        return (0.60
                + 0.085 * np.sin(xs * 2.1 + 0.6 + phase)
                + 0.040 * np.sin(xs * 4.7 + 1.9 + phase * 1.7)
                + 0.015 * np.sin(xs * 11.0 + phase * 3.1))

    light = np.zeros((height, width), np.float32)
    for i in range(9):
        phase = rng.uniform(-0.5, 0.5)
        offset = rng.uniform(-0.07, 0.07)
        w = rng.uniform(0.004, 0.03) * (1 + 0.5 * np.sin(xs * 1.3 + i))  # width along x
        alpha = rng.uniform(0.10, 0.28)
        center = path(phase) + offset
        d = v - center[None, :]
        band = np.exp(-((d / w[None, :]) ** 2))
        edge = np.exp(-(((np.abs(d) - w[None, :]) / 0.0012) ** 2))      # thin bright rim
        fade = np.clip(np.sin(np.pi * xs / aspect) * 1.4, 0, 1) ** 0.7  # soften the ends
        light += (alpha * band + 0.35 * alpha * edge) * fade[None, :]
    # Screen-blend the light so overlaps brighten without clipping hard.
    light = 1 - np.exp(-light * 1.6)
    img = 1 - (1 - img) * (1 - RIBBON * light[..., None])

    # Reflections: short horizontal streaks of light scattered on the water.
    for _ in range(160):
        cx = rng.uniform(0, aspect)
        cy = path(0)[min(int(cx * height), width - 1)] + rng.normal(0, 0.05)
        length, a = rng.uniform(0.01, 0.06), rng.uniform(0.04, 0.16)
        col = WARM if rng.random() < 0.18 else RIBBON
        y0, y1 = int((cy - 0.004) * height), int((cy + 0.004) * height) + 1
        x0, x1 = int((cx - length) * height), int((cx + length) * height) + 1
        y0, x0 = max(y0, 0), max(x0, 0)
        if y0 >= y1 or x0 >= x1:
            continue
        su, sv = u[y0:y1, x0:x1], v[y0:y1, x0:x1]
        s = np.exp(-(((su - cx) / length) ** 2) - (((sv - cy) / 0.0011) ** 2)) * a
        img[y0:y1, x0:x1] = 1 - (1 - img[y0:y1, x0:x1]) * (1 - col * s[..., None])

    # Faint stars in the upper sky.
    n = int(220 * aspect)
    sx = rng.uniform(0, width, n).astype(int)
    sy = (rng.uniform(0, 1, n) ** 1.8 * height * 0.42).astype(int)
    img[sy, sx] += rng.uniform(0.05, 0.3, n)[:, None] * RIBBON

    # Vignette, then a little dither so the gradients don't band.
    r = np.sqrt(((u - aspect / 2) / aspect) ** 2 + (v - 0.5) ** 2)
    img *= (1 - 0.45 * np.clip(r - 0.25, 0, 1) ** 1.5)[..., None]
    img = img * 255 + rng.uniform(-0.5, 0.5, (height, width, 1))
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("-W", "--width", type=int, default=3840)
    p.add_argument("-H", "--height", type=int, default=2160)
    p.add_argument("-o", "--output", default=os.path.join(here, "wallpaper.png"))
    a = p.parse_args()
    draw(a.width, a.height).save(a.output, optimize=True)
    print(a.output)


if __name__ == "__main__":
    main()
