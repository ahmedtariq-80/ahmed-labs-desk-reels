#!/usr/bin/env python3
"""
slipgen - hand-lettered paper strips that look like marker on cut paper.

  python slipgen.py "KIDS" --ink green -o strips
  python slipgen.py "PLAY" "IDEAS" "MAKING" --ink black -o strips
  python slipgen.py --arrow --ink blue -o strips
  python slipgen.py --demo background.jpg -o demo          # drop a sample set onto your own background

Each strip is a transparent PNG with NO shadow (the engine / --demo add it).
Python API:  strip("PLAY", ink="black", seed=3) -> RGBA image ;  paste_with_shadow(canvas, spr, cx, cy)
"""
import argparse, math, os, random, sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "ShadowsIntoLightTwo-Regular.ttf"
INKS = {"black": (26, 26, 28), "blue": (30, 62, 188), "green": (22, 108, 70), "teal": (31, 78, 74), "red": (186, 40, 40)}
PAPER = (234, 234, 229)


def _font(size):
    for d in (os.path.join(HERE, "fonts"), HERE):
        p = os.path.join(d, FONT)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _lowfreq(w, h, scale, amp):
    small = np.random.rand(h // scale + 2, w // scale + 2)
    im = Image.fromarray((small * 255).astype("uint8")).resize((w, h), Image.BICUBIC)
    return (np.array(im, float) / 255 - .5) * 2 * amp


# ------------------------------------------------------------------ marker handwriting
def marker_text(text, ink, cap=50):
    """Hand-lettered capitals: pen thickness, uneven pressure, letter-by-letter wobble."""
    ink = INKS.get(ink, ink) if isinstance(ink, str) else ink
    S = 3                                                    # draw big, shrink for natural edges
    f = _font(int(cap * 1.9 * S))
    pen = max(2, int(cap * .045 * S))
    glyphs, widths = [], []
    for c in text.upper():
        tile = Image.new("L", (int(cap * 3 * S), int(cap * 3.4 * S)), 0)
        d = ImageDraw.Draw(tile)
        d.text((cap * .6 * S, cap * .5 * S), c, font=f, fill=255, stroke_width=pen, stroke_fill=255)
        tile = tile.rotate(random.uniform(-3.2, 3.2), resample=Image.BICUBIC)
        k = random.uniform(.94, 1.06)
        tile = tile.resize((int(tile.width * k), int(tile.height * k)), Image.BICUBIC)
        glyphs.append(tile); widths.append(f.getlength(c) * k * random.uniform(.98, 1.1) + (cap * .18 * S if c == " " else cap * .14 * S))
    total = int(sum(widths) + cap * 2 * S)
    H = int(cap * 3.4 * S)
    canvas = Image.new("L", (total, H), 0)
    x = cap * .3 * S
    for g, w, c in zip(glyphs, widths, text.upper()):
        if c != " ":
            canvas.paste(255, (int(x - cap * .6 * S), int(random.uniform(-.05, .05) * cap * S)), g)
        x += w
    a = np.array(canvas.filter(ImageFilter.GaussianBlur(S * .5)), float)
    a = np.clip((a - 70) * 1.5, 0, 255)                       # soft ink edge
    a *= 0.84 + 0.16 * (_lowfreq(a.shape[1], a.shape[0], 30 * S, 1) * .5 + .5) * 1.0   # uneven pressure
    out = Image.new("RGBA", (a.shape[1], a.shape[0]), ink + (0,))
    out.putalpha(Image.fromarray(np.clip(a, 0, 255).astype("uint8")))
    out = out.resize((out.width // S, out.height // S), Image.LANCZOS)
    bb = out.split()[3].point(lambda v: 255 if v > 24 else 0).getbbox()
    out = out.crop(bb) if bb else out
    k = cap / out.height                                        # lock capital height to `cap` px
    return out.resize((max(1, int(out.width * k)), cap), Image.LANCZOS)


def marker_arrow(ink, length=240):
    ink = INKS.get(ink, ink) if isinstance(ink, str) else ink
    S = 3
    W, H = (length + 80) * S, 150 * S
    a = Image.new("L", (W, H), 0); d = ImageDraw.Draw(a)
    y0 = H / 2 + random.uniform(-6, 6) * S
    pts = []
    for i in range(41):
        t = i / 40
        pts.append((40 * S + t * length * S, y0 - 12 * S * math.sin(t * math.pi) * .6 + random.uniform(-.8, .8) * S))
    for i, (x, y) in enumerate(pts):
        r = (3.6 + 1.2 * math.sin(i / 40 * math.pi)) * S                  # pressure swells mid-stroke
        d.ellipse([x - r, y - r, x + r, y + r], fill=255)
    hx, hy = pts[-1]
    for sgn in (-1, 1):
        for i in range(21):
            t = i / 20; x = hx - 50 * S * t; y = hy + sgn * 38 * S * t + random.uniform(-.6, .6) * S
            r = (3.4) * S; d.ellipse([x - r, y - r, x + r, y + r], fill=255)
    arr = np.array(a.filter(ImageFilter.GaussianBlur(S * .6)), float)
    arr = np.clip((arr - 70) * 1.5, 0, 255) * (0.86 + 0.14 * (_lowfreq(W, H, 40 * S, 1) * .5 + .5))
    out = Image.new("RGBA", (W, H), ink + (0,)); out.putalpha(Image.fromarray(arr.astype("uint8")))
    out = out.resize((W // S, H // S), Image.LANCZOS)
    bb = out.split()[3].point(lambda v: 255 if v > 24 else 0).getbbox()
    return out.crop(bb)


# ------------------------------------------------------------------ the paper strip
def strip(text="", ink="black", cap=50, paper=PAPER, seed=None, arrow=False, angle=None, padx=None, pady=None, height=None, max_w=None):
    if seed is not None:
        random.seed(seed); np.random.seed(seed)
    content = marker_arrow(ink, int(cap * 3.5)) if arrow else marker_text(text, ink, cap)
    if arrow and height:                                    # arrow lives inside the same row height as the text strips
        k = min(1.0, (height * .58) / content.height, ((max_w or 10 ** 6) - 30) / content.width)
        content = content.resize((max(1, int(content.width * k)), max(1, int(content.height * k))), Image.LANCZOS)
    cw, ch = content.size
    px = padx if padx is not None else random.uniform(.55, .95) * cap
    py = pady if pady is not None else (random.uniform(.50, .70) * cap if not arrow else random.uniform(.22, .32) * cap)
    w, h = int(cw + 2 * px), int(ch + 2 * py)
    if height:
        h = int(height + random.uniform(-2, 2))                # every strip in a row/column shares one height (+- cut jitter)
        if arrow and max_w: w = int(min(w, max_w))
    j = lambda a=3.0: random.uniform(-a, a)
    # hand-cut outline: independent corner offsets, slightly bowed edges
    c = [(j(3.5) + 3, j(3.5) + 3), (w - 3 + j(3.5), j(3.5) + 3), (w - 3 + j(3.5), h - 3 + j(3.5)), (j(3.5) + 3, h - 3 + j(3.5))]
    pts = []
    for (x0, y0), (x1, y1) in zip(c, c[1:] + c[:1]):
        pts += [(x0, y0), ((x0 + x1) / 2 + j(1.3), (y0 + y1) / 2 + j(1.3))]
    mask = Image.new("L", (w + 6, h + 6), 0); ImageDraw.Draw(mask).polygon([(x + 1, y + 1) for x, y in pts], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(.6))
    arr = np.zeros((h + 6, w + 6, 3), float) + np.array(paper, float)
    arr += np.random.normal(0, 2.0, arr.shape[:2])[..., None]                    # paper grain
    arr += _lowfreq(w + 6, h + 6, 60, 3.0)[..., None]                            # soft unevenness / slight curl
    gy, gx = np.mgrid[0:h + 6, 0:w + 6]
    ang = random.uniform(0, 2 * math.pi)
    arr *= (1 + 0.035 * ((gx - w / 2) * math.cos(ang) + (gy - h / 2) * math.sin(ang)) / max(w, h))[..., None]
    body = Image.fromarray(np.clip(arr, 0, 255).astype("uint8")).convert("RGBA")
    ox = int((w - cw) / 2 + j(cap * .12) + 3); oy = int((h - ch) / 2 + j(cap * .08) + 3)
    body.alpha_composite(content, (ox, oy))
    # thin cut edge: faint light on the lamp side, faint dark on the far side
    m = np.array(mask, float) / 255
    gy_, gx_ = np.gradient(np.array(mask.filter(ImageFilter.GaussianBlur(1.2)), float) / 255)
    mag = np.hypot(gx_, gy_) + 1e-6
    face = np.clip((gx_ * .6 + gy_ * .8) / mag, -1, 1) * np.clip(mag * 6, 0, 1)
    b = np.array(body, float)
    b[..., :3] += (face * 22)[..., None] * (m[..., None] > .5) * np.array([1, 1, 1])
    body = Image.fromarray(np.clip(b, 0, 255).astype("uint8"), "RGBA"); body.putalpha(mask.point(lambda v: 255 if v > 128 else 0).filter(ImageFilter.GaussianBlur(.5)))
    out = body.rotate(angle if angle is not None else random.uniform(-2.4, 2.4), resample=Image.BICUBIC, expand=True)
    bb = out.split()[3].getbbox()
    return out.crop(bb)


def _shadow(alpha, off, blur, op):
    pad = int(blur * 3) + 2
    big = Image.new("L", (alpha.width + 2 * pad, alpha.height + 2 * pad), 0); big.paste(alpha, (pad, pad))
    big = big.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * op))
    s = Image.new("RGBA", big.size, (0, 0, 0, 0)); s.putalpha(big); return s, off


def paste_with_shadow(canvas, spr, cx, cy, tight=(1.5, 3.0, 2.2, .40), soft=(5, 9, 8, .14)):
    """Natural strip-on-mat shadow: a tight contact shadow plus a very soft spread."""
    a = spr.split()[3]
    for ox, oy, bl, op in (soft, tight):
        sh, _ = _shadow(a, (ox, oy), bl, op)
        canvas.paste(sh, (int(cx - sh.width / 2 + ox), int(cy - sh.height / 2 + oy)), sh)
    canvas.paste(spr, (int(cx - spr.width / 2), int(cy - spr.height / 2)), spr)


# ------------------------------------------------------------------ layout rules + checker
def layout_columns(left, right, arrows=(), x_left=215, x_right=540, y0=470, height=80, gap=16, jitter=5, cap=None, paper=PAPER, seed=11):
    """Two aligned columns of equal-height strips. Rules enforced:
       - one height for every strip (size rule)
       - left edges aligned to the column line (+- `jitter` px, hand-placed feel)
       - same vertical pitch (height + gap, small wobble)
       - arrows sit in the gap between the columns, same row, never wider than the gap
       Returns placements [(sprite, cx, cy, label)] and the boxes for checking."""
    random.seed(seed); np.random.seed(seed)
    cap = cap or int(height * .52)
    out = []
    def col(items, x0, tag):
        y = y0
        for i, (t, ink) in enumerate(items):
            spr = strip(t, ink, cap=cap, paper=paper, seed=seed + 7 * i + (0 if tag == "L" else 50), height=height)
            cx = x0 + random.uniform(-jitter, jitter) + spr.width / 2
            cy = y + spr.height / 2                        # pitch uses the REAL sprite height (tilt makes it taller than `height`)
            out.append([spr, cx, cy, f"{tag}{i}:{t}"])
            y += spr.height + gap + random.uniform(0, 3)
    col(left, x_left, "L"); col(right, x_right, "R")
    left_w = max((o[0].width for o in out if o[3].startswith("L")), default=0)
    for r, ink in arrows:                                  # arrow on row r, between the columns
        lrow = [o for o in out if o[3].startswith(f"L{r}:")][0]; rrow = [o for o in out if o[3].startswith(f"R{r}:")][0]
        gx0 = lrow[1] + lrow[0].width / 2 + 10; gx1 = rrow[1] - rrow[0].width / 2 - 10
        spr = strip("", ink, cap=cap, paper=paper, seed=seed + 99, arrow=True, height=height, max_w=int(gx1 - gx0))
        out.append([spr, (gx0 + gx1) / 2, lrow[2] + random.uniform(-2, 2), f"A{r}"])
    return out


def check_layout(placements, bounds=None, min_gap=6):
    """Report overlaps, size spread and alignment. Returns (ok, report)."""
    boxes = []
    for spr, cx, cy, name in placements:
        w, h = spr.size; boxes.append((name, cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))
    rep, ok = [], True
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            if a[1] < b[3] + min_gap and b[1] < a[3] + min_gap and a[2] < b[4] + min_gap and b[2] < a[4] + min_gap:
                ok = False; rep.append(f"OVERLAP {a[0]} / {b[0]}")
    if bounds:
        for n, x0, y0, x1, y1 in boxes:
            if x0 < bounds[0] or y0 < bounds[1] or x1 > bounds[2] or y1 > bounds[3]:
                ok = False; rep.append(f"OUT OF BOUNDS {n}")
    hs = [b[4] - b[2] for b in boxes]
    rep.append(f"heights px: min {min(hs):.0f} max {max(hs):.0f} (spread {max(hs) - min(hs):.0f})")
    for tag in ("L", "R"):
        xs = [b[1] for b in boxes if b[0].startswith(tag)]
        if xs: rep.append(f"column {tag} left-edge spread: {max(xs) - min(xs):.0f}px")
    return ok, rep


# ------------------------------------------------------------------ demo + CLI
def demo(bg_path, out, scale=0.87, seed=11, paper_ref=None):
    bg = Image.open(bg_path).convert("RGBA")
    if paper_ref:
        reg = np.array(bg.convert("RGB").crop((paper_ref[0] - 20, paper_ref[1] - 12, paper_ref[0] + 20, paper_ref[1] + 12)), float).reshape(-1, 3)
        L = reg.mean(axis=1); paper = tuple(reg[L >= np.percentile(L, 50)].mean(axis=0))
    else:
        paper = PAPER
    pl = layout_columns([("KIDS", "green"), ("PLAY", "black"), ("IDEAS", "black"), ("MAKING", "black")],
                        [("ADULTS", "blue"), ("WORK", "black")], arrows=[(1, "blue")],
                        x_left=215, x_right=545, y0=500 + 560, height=int(86 * scale / .87), paper=paper, seed=seed)
    ok, rep = check_layout(pl, bounds=(0, 0, bg.width, bg.height))
    print("layout ok" if ok else "layout problems", *rep, sep="\n  ")
    for spr, cx, cy, name in sorted(pl, key=lambda p: p[3]):
        paste_with_shadow(bg, spr, cx, cy)
    bg.convert("RGB").save(out)


def main():
    ap = argparse.ArgumentParser(description="Hand-lettered paper strips.")
    ap.add_argument("texts", nargs="*"); ap.add_argument("--ink", default="black"); ap.add_argument("--arrow", action="store_true")
    ap.add_argument("-o", "--out", default="strips"); ap.add_argument("--cap", type=int, default=50, help="capital-letter height in px")
    ap.add_argument("--seed", type=int, default=7); ap.add_argument("--demo", help="background image to drop a sample set on")
    ap.add_argument("--paper-ref", help="x,y of real paper in the background (match its colour)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.demo:
        pr = tuple(int(v) for v in a.paper_ref.split(",")) if a.paper_ref else None
        demo(a.demo, os.path.join(a.out, "demo.png"), paper_ref=pr); print("demo.png"); return
    items = [(None, True)] if a.arrow else []
    items += [(t, False) for t in a.texts]
    man = []
    for i, (t, ar) in enumerate(items):
        spr = strip(t or "", a.ink, cap=a.cap, seed=a.seed + i, arrow=ar)
        name = ("arrow" if ar else t.lower().replace(" ", "_")) + f"_{a.ink}_strip.png"
        spr.save(os.path.join(a.out, name)); man.append({"text": t, "file": name, "ink": a.ink, "size": list(spr.size)}); print(name, spr.size)
    json.dump(man, open(os.path.join(a.out, "strips_manifest.json"), "w"), indent=2)


if __name__ == "__main__":
    main()
