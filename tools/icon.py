#!/usr/bin/env python3
"""Draw the catalog icon as a 64 px PNG: three bars of rising height over a dark ground,
for canopy height, people and power lines. No third-party logo; stac-js rejects SVG.

    python3 tools/icon.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "catalog" / "_assets" / "icon.png"
S = 256  # drawn at 4x, saved at 64 px
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle([0, 0, S - 1, S - 1], radius=48, fill="#0f2d24")
for i, (h, col) in enumerate([(90, "#addd8e"), (140, "#de4968"), (190, "#41ab5d")]):
    x = 40 + i * 64
    d.rounded_rectangle([x, 220 - h, x + 44, 220], radius=10, fill=col)
d.line([(28, 228), (228, 228)], fill="#e9e3d0", width=8)
OUT.parent.mkdir(parents=True, exist_ok=True)
img.resize((64, 64), Image.LANCZOS).save(OUT)
print(OUT)
