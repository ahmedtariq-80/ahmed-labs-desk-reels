#!/usr/bin/env python3
"""
mascot - the AHMED LABS mascot as a printed, scissor-cut paper cut-out on the desk.

  python mascot.py --demo plate.png -o out          # pose-swap row on a desk plate (with and without paper edge)

The mascot is NEVER redrawn. Poses come from assets/mascot/*.png (the approved poses, transparent, with sparks/props removed:
spark lines and the lightbulb are separate printed props, use visuals.py for a "lightbulb" icon). Cut-outs go through printcut so the
paper edge, grain and shadow match every other object on the desk. A white/grey paper edge is part of the look on the desk
(the flat-carousel rule "no border" does not apply here).

API
  cutout(pose, height=520, margin=26, seed=0, rot=0, plate=None, pos=None)  -> RGBA sprite
  find_slot(placed, size, W, H, has_hook_lines=False, prefer=(...))          -> (cx, cy) or None
"""
import argparse, os, random, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import printcut as pc, slipgen as sg

POSES = ["thinking", "analyzing", "pointing", "idea", "writing", "thumbsup", "happy"]
ASSETS = os.path.normpath(os.path.join(HERE, "..", "assets", "mascot"))
# allowed area on a 941x1671 plate: the mat, above the caption band; bottom 25 percent of the frame stays empty
MAT = (60, 470, 880, 1065)


def load_pose(name):
    if name not in POSES:
        raise ValueError(f"unknown pose '{name}'. approved poses: {', '.join(POSES)}")
    return Image.open(os.path.join(ASSETS, name + ".png")).convert("RGBA")


def cutout(pose, height=520, margin=26, seed=0, rot=0, plate=None, pos=None):
    """Printed paper cut-out of a pose. height = final height in plate pixels. If a plate and a position are given,
    paper colour, grain and softness are matched to the photo (printcut.grade_sprite, preset none: his colours stay his own)."""
    random.seed(seed); np.random.seed(seed)
    src = load_pose(pose)
    spr = pc.make_cutout(src, "contour", margin, "", width=max(300, int(height * src.width / src.height * 1.15)))
    if isinstance(spr, tuple): spr = spr[0]
    if plate is not None and pos is not None:
        try: spr = pc.grade_sprite(spr, "none", bg=plate.convert("RGB"), bgpos=pos)
        except Exception as e: print("grade skipped:", e)
    k = height / spr.height
    spr = spr.resize((max(1, int(spr.width * k)), max(1, int(spr.height * k))), Image.LANCZOS)
    if rot: spr = spr.rotate(rot, expand=True, resample=Image.BICUBIC)
    return spr


def find_slot(placed, size, W, H, has_hook_lines=False, prefer=("BR", "BL", "TR", "TL", "C"), pad=24):
    """First free spot for a sprite of `size` (w, h): inside the mat, above the caption band, not touching any placed item,
    not on the hook text rows. Returns (cx, cy) or None (then skip the cameo, never overlap)."""
    sw, sh = size; x0, y0, x1, y1 = MAT
    if has_hook_lines: y0 = max(y0, 700)
    boxes = [(cx - s.width / 2 - pad, cy - s.height / 2 - pad, cx + s.width / 2 + pad, cy + s.height / 2 + pad) for s, cx, cy, _ in placed]
    spots = {"BR": (x1 - sw / 2, y1 - sh / 2), "BL": (x0 + sw / 2, y1 - sh / 2), "TR": (x1 - sw / 2, y0 + sh / 2),
             "TL": (x0 + sw / 2, y0 + sh / 2), "C": ((x0 + x1) / 2, (y0 + y1) / 2)}
    for key in prefer:
        cx, cy = spots[key]
        mine = (cx - sw / 2, cy - sh / 2, cx + sw / 2, cy + sh / 2)
        if mine[0] < x0 - 1 or mine[2] > x1 + 1 or mine[1] < y0 - 1 or mine[3] > y1 + 1: continue
        if any(mine[0] < b[2] and b[0] < mine[2] and mine[1] < b[3] and b[1] < mine[3] for b in boxes): continue
        return cx, cy
    return None


def _demo(plate_path, out):
    os.makedirs(out, exist_ok=True)
    plate = Image.open(plate_path).convert("RGBA"); W, H = plate.size
    for margin in (26, 0):
        tiles = []
        for i, (pose, rot) in enumerate((("thinking", -4), ("idea", 3), ("thumbsup", -2))):
            c = plate.copy(); spr = cutout(pose, 520, margin, seed=i, rot=rot, plate=plate, pos=(W // 2, 760))
            sg.paste_with_shadow(c, spr, W // 2, 760); tiles.append(c.convert("RGB").crop((100, 430, 840, 1110)))
        sheet = Image.new("RGB", (sum(t.width for t in tiles) + 16 * (len(tiles) - 1), tiles[0].height), "white"); x = 0
        for t in tiles: sheet.paste(t, (x, 0)); x += t.width + 16
        sheet.save(os.path.join(out, f"swap_edge{margin}.jpg"), quality=90); print("wrote", f"swap_edge{margin}.jpg")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--demo", metavar="PLATE"); ap.add_argument("-o", "--out", default="mascot_demo")
    a = ap.parse_args()
    if a.demo: _demo(a.demo, a.out)
    else: ap.print_help()
