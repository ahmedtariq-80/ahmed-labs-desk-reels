#!/usr/bin/env python3
"""
printcut - turn any picture (or a frame from a video) into a printed, scissor-cut paper cut-out.

  python printcut.py photo.jpg -o assets/cutouts
  python printcut.py photo.jpg --caption "THE AD" --margin 30
  python printcut.py logo.png                       # transparent PNG -> cut along its outline
  python printcut.py --video short.mp4 --at 12.5    # grab a frame, then print + cut it
  python printcut.py --batch my_pictures/ -o assets/cutouts
  python printcut.py photo.jpg --subject            # cut around the main subject (needs rembg or opencv)

Output: a transparent PNG per picture (paper + printed picture + cut edge, no shadow - the video engine
adds shadows and perspective), a preview sheet, and manifest.json.
Requires: Python 3.9+, pillow, numpy. Optional: rembg or opencv-python-headless (--subject), ffmpeg (--video).
"""
import argparse, glob, json, math, os, random, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
IMG_EXT = (".png", ".jpg", ".jpeg", ".webp", ".bmp")


def font(size):
    for name in ("PatrickHand-Regular.ttf", "ShortStack-Regular.ttf"):
        for d in (os.path.join(HERE, "fonts"), HERE):
            p = os.path.join(d, name)
            if os.path.exists(p):
                return ImageFont.truetype(p, size)
    return ImageFont.load_default()


# ------------------------------------------------------------------ input helpers
def grab_frame(video, at):
    tmp = os.path.join(tempfile.gettempdir(), f"printcut_frame_{os.getpid()}.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(at), "-i", video, "-frames:v", "1", tmp], check=True)
    return Image.open(tmp).convert("RGBA")


def has_alpha(im, frac=0.02):
    a = np.array(im.split()[3])
    return (a < 250).mean() > frac


def subject_cut(im):
    """Return RGBA with the background removed (rembg if installed, else OpenCV GrabCut)."""
    try:
        from rembg import remove
        return remove(im.convert("RGBA"))
    except Exception:
        pass
    try:
        import cv2
        rgb = np.array(im.convert("RGB"))
        mask = np.zeros(rgb.shape[:2], np.uint8)
        h, w = mask.shape
        rect = (int(w * .04), int(h * .04), int(w * .92), int(h * .92))
        cv2.grabCut(rgb, mask, rect, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_RECT)
        m = np.where((mask == 1) | (mask == 3), 255, 0).astype("uint8")
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        out = im.convert("RGBA"); out.putalpha(Image.fromarray(m).filter(ImageFilter.GaussianBlur(1.2)))
        return out
    except Exception:
        sys.exit("--subject needs 'rembg' or 'opencv-python-headless' (pip install opencv-python-headless)")


# ------------------------------------------------------------------ the "printed" look
def printed_look(im):
    """Make a photo look like it came out of a home printer: lifted blacks, capped whites,
    slightly faded colour, faint inkjet banding and grain."""
    a = np.array(im.convert("RGB"), float)
    lum = a.mean(axis=2, keepdims=True)
    a = lum + (a - lum) * 0.90                    # slightly less saturated than the screen
    a = 20 + a / 255 * (234 - 20)                 # printers can't do pure black or paper-white
    a = (a - 128) * 0.95 + 128
    rows = np.convolve(np.random.normal(0, 1.6, a.shape[0] + 8), np.ones(5) / 5, "same")[4:-4]
    a += rows[:, None, None]                      # faint horizontal banding
    a += np.random.normal(0, 2.2, a.shape[:2])[..., None]
    a[..., 0] *= 1.01; a[..., 2] *= 0.985         # tiny warm cast
    out = Image.fromarray(np.clip(a, 0, 255).astype("uint8")).convert("RGBA")
    out.putalpha(im.split()[3])
    return out.filter(ImageFilter.GaussianBlur(0.4))


# ------------------------------------------------------------------ scissor cut
def rect_mask(w, h, ml, mr, mt, mb):
    """Irregular, slightly skewed 'cut by hand' outline around a rectangular print."""
    r = random.uniform
    tl = (r(2, ml * .7), r(2, mt * .7)); tr = (w - r(2, mr * .7), r(2, mt * .7))
    br = (w - r(2, mr * .7), h - r(2, mb * .7)); bl = (r(2, ml * .7), h - r(2, mb * .7))
    pts = []
    for (x0, y0), (x1, y1) in zip([tl, tr, br, bl], [tr, br, bl, tl]):
        pts.append((x0, y0))
        for t in (0.33, 0.66):
            pts.append((x0 + (x1 - x0) * t + r(-2.2, 2.2), y0 + (y1 - y0) * t + r(-2.2, 2.2)))
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m


def contour_mask(alpha, margin):
    """Cut around the picture's own outline: an even offset (like scissors following the shape), rounded
    corners, a little wobble. Uses scipy when available (best); otherwise a square-kernel fallback."""
    h, w = alpha.size[1], alpha.size[0]
    small = np.random.rand(h // 16 + 2, w // 16 + 2)
    nz = (np.array(Image.fromarray((small * 255).astype("uint8")).resize((w, h), Image.BICUBIC), float) / 255 - .5) * 70
    try:
        from scipy import ndimage as ndi
        a = np.array(alpha) > 40
        dist = ndi.distance_transform_edt(~a)
        m = ndi.binary_fill_holes(dist <= margin * 1.05)
        big = np.array(Image.fromarray((m * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(max(3, margin * .55))), float)
        mask = Image.fromarray((((big + nz * .45) > 128) * 255).astype("uint8"))
    except ImportError:
        sc = 3
        sm = alpha.resize((w // sc + 1, h // sc + 1), Image.BILINEAR)
        sm = sm.filter(ImageFilter.MaxFilter(2 * max(1, margin // sc) + 1))
        sm = sm.filter(ImageFilter.MaxFilter(21)).filter(ImageFilter.MinFilter(21))
        sm = sm.point(lambda v: 255 if v > 20 else 0).filter(ImageFilter.GaussianBlur(1.6))
        big = np.array(sm.resize((w, h), Image.BICUBIC), float)
        mask = Image.fromarray((((big + nz * .85) > 128) * 255).astype("uint8"))
    try:                                              # scissors cut in straight strokes: simplify the outline to a polygon (needs opencv)
        import cv2
        m8 = (np.array(mask) > 128).astype("uint8") * 255
        cs, _ = cv2.findContours(m8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        out = np.zeros_like(m8)
        for c in cs:
            cv2.fillPoly(out, [cv2.approxPolyDP(c, max(2.0, margin * .30), True)], 255)
        mask = Image.fromarray(out)
    except ImportError:
        pass
    return mask.filter(ImageFilter.GaussianBlur(0.8)).point(lambda v: 255 if v > 128 else 0)


# ------------------------------------------------------------------ build the cut-out
def make_cutout(src, mode, margin, caption, paper=(247, 247, 243), width=520):
    src = src.convert("RGBA")
    if src.width > width:
        src = src.resize((width, int(src.height * width / src.width)), Image.LANCZOS)
    pr = printed_look(src)
    pw, ph = pr.size
    cap_h = 0
    if caption:
        f = font(max(22, int(pw * 0.075)))
        cap_h = int(f.size * 1.5)
    if mode == "rect":
        ml, mr, mt, mb = [margin * random.uniform(.7, 1.3) for _ in range(4)]
        mb += cap_h
        w, h = int(pw + ml + mr), int(ph + mt + mb)
        mask = rect_mask(w, h, ml, mr, mt, mb)
        ox, oy = int(ml), int(mt)
    else:
        w, h = pw + 2 * margin, ph + 2 * margin + cap_h
        a = Image.new("L", (w, h), 0); a.paste(pr.split()[3], (margin, margin))
        mask = contour_mask(a, margin)
        ox, oy = margin, margin
    arr = np.zeros((h, w, 3), float) + np.array(paper, float)
    arr += np.random.normal(0, 2.6, (h, w))[..., None]                       # paper grain
    gy, gx = np.mgrid[0:h, 0:w]
    arr *= (1.025 - 0.055 * ((gx / w) * .5 + (gy / h) * .5))[..., None]      # light from top-left
    body = Image.fromarray(np.clip(arr, 0, 255).astype("uint8")).convert("RGBA")
    body.alpha_composite(pr, (ox, oy))
    if caption:
        d = ImageDraw.Draw(body)
        d.text((w / 2, oy + ph + cap_h * 0.55), caption, font=f, fill=(30, 30, 30, 255), anchor="mm")
    full = Image.new("RGBA", (w + 4, h + 4), (0, 0, 0, 0))
    edge = Image.new("L", full.size, 0); edge.paste(mask, (2, 3))             # paper thickness
    thick = Image.new("RGBA", full.size, (196, 196, 188, 255)); thick.putalpha(edge); full.alpha_composite(thick)
    top = Image.new("RGBA", full.size, (0, 0, 0, 0)); top.paste(body, (0, 0))
    m2 = Image.new("L", full.size, 0); m2.paste(mask, (0, 0)); top.putalpha(m2); full.alpha_composite(top)
    bb = full.split()[3].getbbox()
    return full.crop(bb) if bb else full



# ------------------------------------------------------------------ grading: blend the cut-out into a real background
def _region(bg, cx, cy, r):
    a = np.array(bg.convert("RGB"), float); h, w = a.shape[:2]
    return a[max(0, int(cy - r)):min(h, int(cy + r)), max(0, int(cx - r)):min(w, int(cx + r))]


def paper_base(bg, pos):
    """Colour of real paper as lit in the photo: the brighter pixels around a point you name."""
    reg = _region(bg, pos[0], pos[1], 45).reshape(-1, 3)
    L = reg.mean(axis=1)
    return reg[L >= np.percentile(L, 60)].mean(axis=0)


def grade_sprite(spr, preset="cold", bg=None, bgpos=None, paperref=None):
    a = np.array(spr, float); rgb = a[..., :3].copy(); al = a[..., 3] / 255
    if paperref is not None and bg is not None:
        gain = paper_base(bg, paperref) / np.array([244.0, 247.0, 243.0]) * 1.12      # make our paper = the real paper
        rgb = rgb * gain
    elif preset == "cold":
        rgb = rgb * np.array([0.90, 0.97, 1.06]) * 0.80                            # cooler, dimmer
    rgb = 128 + (rgb - 128) * 0.96
    rgb += (1 - rgb / 255) * np.array([1.5, 2.5, 4.5])                              # faint cold tint in the darks
    L = rgb.mean(axis=2, keepdims=True); rgb = L + (rgb - L) * 0.92                 # a little less saturated
    blur5 = np.array(Image.fromarray((al * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(5)), float) / 255
    band = np.clip((1 - blur5) * 2, 0, 1) * (al > 0.5)                              # inside, near the cut edge
    rgb *= (1 - 0.07 * band[..., None])                                             # contact darkening at the edge
    b3 = np.array(Image.fromarray((al * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(2.5)), float) / 255
    gy, gx = np.gradient(b3); mag = np.hypot(gx, gy) + 1e-6
    face = np.clip((gx * 0.6 + gy * 0.8) / mag, 0, 1) * np.clip(mag * 9, 0, 1)      # outward normal faces the lamp (top-left)
    rgb += (face * band * 14)[..., None] * np.array([0.9, 0.95, 1.0])               # thin edge highlight
    if bg is not None:
        pos = bgpos or (bg.width / 2, bg.height * .78)
        bm = _region(bg, pos[0], pos[1], 120).reshape(-1, 3).mean(axis=0)
        rgb = rgb * (1 - 0.10 * band[..., None]) + bm * 0.10 * band[..., None]      # colour bounce from the desk
        reg = _region(bg, pos[0], pos[1], 70).mean(axis=2)
        hp = reg - np.array(Image.fromarray(reg.astype("uint8")).filter(ImageFilter.GaussianBlur(2)), float)
        sig = float(np.clip(hp.std() * 0.8, 1.2, 5.0))
    else:
        sig = 2.0
    rgb += np.random.normal(0, sig, al.shape)[..., None]                            # same grain as the background
    out = Image.fromarray(np.clip(rgb, 0, 255).astype("uint8")).convert("RGBA")
    out.putalpha(Image.fromarray(a[..., 3].astype("uint8")))
    return out.filter(ImageFilter.GaussianBlur(0.5))                                # match the photo's softness


def blend_preview(raw_graded, bg, pos, path):
    """Side-by-side: raw cut-outs (left) vs graded (right), dropped onto the real background."""
    r = 330
    crops = []
    for which in (0, 1):
        base = bg.convert("RGBA").crop((int(pos[0] - r * 1.1), int(pos[1] - r * .8), int(pos[0] + r * 1.1), int(pos[1] + r * .8)))
        n = len(raw_graded)
        for i, pair in enumerate(raw_graded):
            sp = pair[which]
            sc = min(1.0, 300 / sp.width, 260 / sp.height) * 0.9
            sp = sp.resize((int(sp.width * sc), int(sp.height * sc * .72)), Image.LANCZOS).rotate(random.uniform(-5, 5), expand=True, resample=Image.BICUBIC)
            cx = base.width * (i + 1) / (n + 1); cy = base.height * .52
            for off, bl, op in (((0, 16), 14, .45), ((0, 3), 3, .6)):
                sh = Image.new("L", (sp.width + 80, sp.height + 80), 0); sh.paste(sp.split()[3], (40, 40))
                sh = sh.filter(ImageFilter.GaussianBlur(bl)).point(lambda v: int(v * op))
                blk = Image.new("RGBA", sh.size, (0, 0, 0, 0)); blk.putalpha(sh)
                base.alpha_composite(blk, (int(cx - sp.width / 2 - 40 + off[0]), int(cy - sp.height / 2 - 40 + off[1])))
            base.alpha_composite(sp, (int(cx - sp.width / 2), int(cy - sp.height / 2)))
        crops.append(base.convert("RGB"))
    sheet = Image.new("RGB", (crops[0].width * 2 + 10, crops[0].height), (0, 0, 0))
    sheet.paste(crops[0], (0, 0)); sheet.paste(crops[1], (crops[0].width + 10, 0)); sheet.save(path)


# ------------------------------------------------------------------ preview sheet
def preview(items, path):
    cols = min(3, len(items)); rows = math.ceil(len(items) / cols)
    cw, ch = 640, 520
    sheet = Image.new("RGB", (cols * cw, rows * ch), (58, 38, 24))
    base = np.array(sheet, float) + np.random.normal(0, 5, (rows * ch, cols * cw))[..., None]
    sheet = Image.fromarray(np.clip(base, 0, 255).astype("uint8")).convert("RGBA")
    for i, (name, spr) in enumerate(items):
        s = min(1.0, 460 / spr.width, 380 / spr.height)
        sp = spr.resize((int(spr.width * s), int(spr.height * s)), Image.LANCZOS).rotate(random.uniform(-6, 6), expand=True, resample=Image.BICUBIC)
        x = (i % cols) * cw + (cw - sp.width) // 2; y = (i // cols) * ch + (ch - sp.height) // 2
        for off, bl, op in (((0, 14), 14, .40), ((0, 3), 3, .55)):
            sh = Image.new("L", (sp.width + 80, sp.height + 80), 0); sh.paste(sp.split()[3], (40, 40))
            sh = sh.filter(ImageFilter.GaussianBlur(bl)).point(lambda v: int(v * op))
            blk = Image.new("RGBA", sh.size, (0, 0, 0, 0)); blk.putalpha(sh)
            sheet.alpha_composite(blk, (x - 40 + off[0], y - 40 + off[1]))
        sheet.alpha_composite(sp, (x, y))
    sheet.convert("RGB").save(path)


# ------------------------------------------------------------------ CLI
def main():
    ap = argparse.ArgumentParser(description="Turn any picture into a printed, scissor-cut paper cut-out.")
    ap.add_argument("inputs", nargs="*", help="image files")
    ap.add_argument("--batch", help="folder of images")
    ap.add_argument("--video", help="video file to grab a frame from"); ap.add_argument("--at", type=float, default=1.0, help="seconds into the video")
    ap.add_argument("-o", "--out", default="cutouts")
    ap.add_argument("--mode", choices=["auto", "rect", "contour"], default="auto")
    ap.add_argument("--subject", action="store_true", help="remove the background and cut around the main subject")
    ap.add_argument("--margin", type=int, default=26, help="white paper margin in pixels")
    ap.add_argument("--caption", default="", help="printed label under the picture")
    ap.add_argument("--width", type=int, default=520, help="max picture width before printing")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--grade", choices=["none", "cold"], default="none", help="colour grade the cut-out")
    ap.add_argument("--bg", help="background photo to blend into (grain, light colour and softness are matched)")
    ap.add_argument("--bg-pos", help="x,y in the background photo where the cut-out will sit")
    ap.add_argument("--paper-ref", help="x,y of a real sheet of paper in the background photo: our paper is matched to it")
    ap.add_argument("--no-preview", action="store_true")
    a = ap.parse_args()

    files = list(a.inputs)
    if a.batch:
        files += sorted(p for p in glob.glob(os.path.join(a.batch, "*")) if p.lower().endswith(IMG_EXT))
    jobs = [(os.path.splitext(os.path.basename(f))[0], Image.open(f)) for f in files]
    if a.video:
        jobs.append((f"{os.path.splitext(os.path.basename(a.video))[0]}_{a.at:g}s", grab_frame(a.video, a.at)))
    if not jobs:
        ap.error("give at least one image, --batch folder, or --video")
    os.makedirs(a.out, exist_ok=True)
    manifest, shown, pairs = [], [], []
    bgimg = Image.open(a.bg) if a.bg else None
    bgpos = tuple(float(v) for v in a.bg_pos.split(",")) if a.bg_pos else None
    paperref = tuple(float(v) for v in a.paper_ref.split(",")) if a.paper_ref else None
    for i, (name, im) in enumerate(jobs):
        random.seed(a.seed + i); np.random.seed(a.seed + i)
        im = im.convert("RGBA")
        if a.subject:
            im = subject_cut(im)
        mode = a.mode if a.mode != "auto" else ("contour" if has_alpha(im) else "rect")
        spr = make_cutout(im, mode, a.margin, a.caption, width=a.width)
        raw = spr
        if a.grade != "none" or a.bg:
            spr = grade_sprite(raw, a.grade if a.grade != "none" else "cold", bgimg, bgpos, paperref)
            pairs.append((raw, spr))
        if a.subject: name += "_subject"
        fn = f"{name}_cut.png"; spr.save(os.path.join(a.out, fn))
        manifest.append({"name": name, "file": fn, "mode": mode, "size": list(spr.size), "caption": a.caption})
        shown.append((name, spr)); print(f"{fn}  [{mode}]  {spr.size[0]}x{spr.size[1]}")
    if pairs and bgimg is not None:
        blend_preview(pairs, bgimg, bgpos or (bgimg.width / 2, bgimg.height * .78), os.path.join(a.out, "blend_preview.png"))
    mpath = os.path.join(a.out, "manifest.json")
    old = json.load(open(mpath)) if os.path.exists(mpath) else []
    merged = {m["name"]: m for m in old}
    merged.update({m["name"]: m for m in manifest})          # keep earlier cut-outs, update repeated names
    json.dump(list(merged.values()), open(mpath, "w"), indent=2)
    if not a.no_preview:
        allspr = [(m["name"], Image.open(os.path.join(a.out, m["file"]))) for m in list(merged.values())[-9:]]
        preview(allspr, os.path.join(a.out, "preview.png"))


if __name__ == "__main__":
    main()
