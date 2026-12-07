#!/usr/bin/env python3
"""
make_fx - film-grain frames for the camera look (spec: grain sigma ~3). Six small tiles cycled at 12 fps.
  python tools/printcut/make_fx.py   -> public/assets/fx/grain_0..5.png (540x960, grey noise, used with mix-blend-mode: overlay)
"""
from pathlib import Path
import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parents[2] / "public" / "assets" / "fx"
OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(11)
for i in range(6):
    g = np.clip(128 + rng.normal(0, 38, (960, 540)), 0, 255).astype("uint8")
    Image.fromarray(g, "L").save(OUT / f"grain_{i}.png", optimize=True)
print("wrote 6 grain tiles to", OUT)
