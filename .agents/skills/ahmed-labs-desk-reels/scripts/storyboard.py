#!/usr/bin/env python3
"""
storyboard - turn ANY script into desk scenes: strips for the words, printed cut-outs for the pictures.

  python storyboard.py plan.json --plate mat.png -o board          # render a storyboard sheet from a beat plan
  python storyboard.py --auto "Your script text..." --plate mat.png -o board   # rough auto-plan (a starting point only)

A plan is a list of beats. The AI agent writes it (see references/SCRIPT_TO_SCENES.md); this tool finds a picture for
each concept, prints and cuts it, lays everything out with the layout/size/alignment rules, checks overlaps, and renders
one still per beat so you approve the storyboard BEFORE any video render.

Beat types and their fields:
  hook     {"say", "lines": ["small line", "BIG LINE"], "icon": ["keyword"...]}
  list     {"say", "items": [{"text": "HEADLINE", "icon": ["headline"], "ink": "black"}, ...]}      (2-4 items)
  columns  {"say", "left": ["FEATURE", "WHAT IT IS"], "right": ["BENEFIT", "WHAT YOU GET"], "icons": [["list"], ["gift"]]}
  flow     {"say", "steps": [{"text": "FIX ONE THING", "icon": ["fix"]}, ...]}                      (2-4 steps, arrows between)
  stat     {"say", "number": "3", "label": "REASONS", "icon": [...]}                                  (never invent statistics)
  example  {"say", "label": "THE ROOF", "sub": "NOT THE LADDER", "icon": ["roof"], "concept": true}
  cta      {"say", "texts": ["DM 'AUDIT'", "AHMED LABS"], "icon": ["send"]}
  mascot   {"say", "pose": "thinking", "text": "WHAT IF ?", "rot": -3}   a reaction beat: the desk is clear, the mascot cut-out is the picture
Any beat may add a small cameo: "cameo": {"pose": "thumbsup", "height": 300, "prefer": ["BR", "BL"]}. It is placed only in free space
(never over strips, hook text or the caption band) and is skipped with a note if nothing fits.
Picture choice: "icon" keywords -> visuals.find_icons -> printed cut-out. Or give "picture": "path.png" to use your own image via printcut.
"""
import argparse, json, math, os, random, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import slipgen as sg, visuals as vz, printcut as pc, mascot as mc

PAPER, TEAL = (245, 245, 239), (31, 78, 74)
def _font(name, size):
    return ImageFont.truetype(os.path.join(HERE, "fonts", name), size)

H_STRIP = 86
CAP = int(H_STRIP * .52)


# ------------------------------------------------------------------ pictures
def picture(spec, color="black", size=280, seed=0):
    """A printed cut-out for a beat: user's own picture if given, else the best icon for the keywords."""
    if isinstance(spec, dict) and spec.get("picture"):
        random.seed(seed); np.random.seed(seed)
        return pc.make_cutout(Image.open(spec["picture"]), "rect", 24, "", width=size + 80), "own picture"
    kws = spec if isinstance(spec, list) else spec.get("icon", [])
    names = vz.find_icons(kws, 1)
    if not names:
        return None, "no icon found for " + ", ".join(kws)
    return vz.icon_cutout(names[0], color, size=size, margin=22, seed=seed), names[0]


def fit(spr, target):
    k = target / max(spr.size)
    return spr.resize((max(1, int(spr.width * k)), max(1, int(spr.height * k))), Image.LANCZOS)


def S(text, ink="black", seed=0, arrow=False, max_w=None):
    return sg.strip(text, ink, cap=CAP, seed=seed, height=H_STRIP, arrow=arrow, max_w=max_w)


# ------------------------------------------------------------------ layouts (plate pixel coordinates, mat ~ x 60-880, y 470-1280)
def lay_hook(b, W, H, seed):
    out, notes = [], []
    spr, nm = picture(b, "teal", 330, seed)
    if spr: out.append([fit(spr, 330), W / 2, 880, "icon"]); notes.append(nm)
    return out, notes, b.get("lines", [])


def lay_list(b, W, H, seed):
    out, notes, y = [], [], 600
    for i, it in enumerate(b["items"]):
        s = S(it["text"], it.get("ink", "black"), seed + i)
        out.append([s, 110 + s.width / 2, y, f"S{i}"])
        spr, nm = picture(it, "black", 150, seed + 10 + i)
        if spr: out.append([fit(spr, 150), 735, y, f"P{i}"]); notes.append(f"{it['text']}: {nm}")
        y += 175
    return out, notes, []


def lay_columns(b, W, H, seed):
    left = [(t, "green" if i == 0 else "black") for i, t in enumerate(b["left"])]
    right = [(t, "blue" if i == 0 else "black") for i, t in enumerate(b["right"])]
    pl = sg.layout_columns(left, right, arrows=[(1, "blue")] if len(left) > 1 and len(right) > 1 else [], x_left=90, x_right=495,
                           y0=580, height=H_STRIP, gap=42, seed=seed)
    out, notes = [list(p) for p in pl], []
    for j, (cx, spec) in enumerate(((260, b.get("icons", [[], []])[0]), (690, b.get("icons", [[], []])[1]))):
        if spec:
            spr, nm = picture(spec, "teal" if j == 0 else "black", 240, seed + 20 + j)
            if spr: out.append([fit(spr, 240), cx, 1010, f"P{j}"]); notes.append(nm)
    return out, notes, []


def lay_flow(b, W, H, seed):
    """Steps joined by arrows. Horizontal if the strips fit across the mat, otherwise a vertical chain (arrows point down)."""
    n = len(b["steps"]); out, notes = [], []
    strips = [S(st["text"], "teal" if i == 0 else "black", seed + i) for i, st in enumerate(b["steps"])]
    if sum(s.width for s in strips) + (n - 1) * 90 + 140 <= W - 120:                          # horizontal
        xs = np.linspace(170, W - 170, n)
        for i, s in enumerate(strips): out.append([s, xs[i], 740, f"S{i}"])
        for i in range(n - 1):
            gap = (xs[i + 1] - strips[i + 1].width / 2) - (xs[i] + strips[i].width / 2) - 14
            if gap > 60:
                a = S("", "blue", seed + 30 + i, arrow=True, max_w=int(gap)); out.append([a, (xs[i] + strips[i].width / 2 + xs[i + 1] - strips[i + 1].width / 2) / 2, 740, f"A{i}"])
        pics = [(xs[i], 980) for i in range(n)]
    else:                                                                                      # vertical chain
        ys = np.linspace(600, 600 + 215 * (n - 1), n)
        for i, s in enumerate(strips): out.append([s, 120 + s.width / 2, ys[i], f"S{i}"])
        for i in range(n - 1):
            a = S("", "blue", seed + 30 + i, arrow=True, max_w=70).rotate(-90, expand=True, resample=Image.BICUBIC)
            out.append([a, 120 + strips[i].width / 2 * .55, (ys[i] + ys[i + 1]) / 2, f"A{i}"])
        pics = [(735, ys[i]) for i in range(n)]
    for i, st in enumerate(b["steps"]):
        spr, nm = picture(st, "black", 170, seed + 40 + i)
        if spr: out.append([fit(spr, 170), pics[i][0], pics[i][1], f"P{i}"]); notes.append(f"{st['text']}: {nm}")
    return out, notes, []


def lay_stat(b, W, H, seed):
    random.seed(seed); np.random.seed(seed)
    f = _font("ShortStack-Regular.ttf", 230); bb = f.getbbox(b["number"])
    im = Image.new("RGBA", (bb[2] - bb[0] + 8, bb[3] - bb[1] + 8), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - bb[0], 4 - bb[1]), b["number"], font=f, fill=(28, 28, 30, 255))
    card, _ = pc.make_cutout(im, "rect", 60, "", width=900), None
    out = [[card, W / 2, 780, "NUM"], [S(b["label"], "teal", seed + 1), W / 2, 1010, "LABEL"]]
    notes = []
    if b.get("icon"):
        spr, nm = picture(b, "black", 160, seed + 5)
        if spr: out.append([fit(spr, 160), 760, 1010, "P"]); notes.append(nm)
    return out, notes, []


def lay_example(b, W, H, seed):
    out, notes = [], []
    spr, nm = picture(b, "black", 380, seed)
    if spr: out.append([fit(spr, 380), W / 2, 790, "P"]); notes.append(nm)
    out.append([S(b["label"], "green", seed + 1), W / 2, 1075, "LABEL"])
    if b.get("sub"): out.append([S(b["sub"], "black", seed + 2), W / 2, 1185, "SUB"])
    if b.get("concept"):
        t = sg.strip("CONCEPT EXAMPLE. NOT A REAL CLIENT.", "black", cap=22, seed=seed + 3, height=46)
        out.append([t, W / 2, 1245, "CONCEPT"])
    return out, notes, []


def lay_cta(b, W, H, seed):
    t = b.get("texts", ["DM 'AUDIT'", "AHMED LABS"])
    out = [[S(t[0], "teal", seed), W / 2, 740, "DM"], [S(t[1], "black", seed + 1), W / 2, 880, "BRAND"]]
    notes = []
    spr, nm = picture(b, "black", 230, seed + 2)
    if spr: out.append([fit(spr, 230), W / 2, 1060, "P"]); notes.append(nm)
    return out, notes, []


def lay_mascot(b, W, H, seed):
    """Reaction beat: the mascot cut-out alone (plus an optional one-line strip below). Poses: see mascot.POSES."""
    txt = b.get("text"); hgt = 440 if txt else 520
    spr = mc.cutout(b.get("pose", "thinking"), hgt, 26, seed, b.get("rot", -3))
    out = [[spr, W / 2, 740 if txt else 770, "MASCOT"]]
    if txt: out.append([S(txt, "teal", seed + 1), W / 2, 1020, "LABEL"])
    return out, [b.get("pose", "thinking")], []


LAYOUTS = dict(mascot=lay_mascot, hook=lay_hook, list=lay_list, columns=lay_columns, flow=lay_flow, stat=lay_stat, example=lay_example, cta=lay_cta)


# ------------------------------------------------------------------ render
def render_beat(b, plate, seed=0):
    bg = plate.convert("RGBA"); W, H = bg.size
    out, notes, lines = LAYOUTS[b["type"]](b, W, H, seed)
    cam = b.get("cameo")
    if cam:                                                      # small mascot reaction in free space only
        spr = mc.cutout(cam.get("pose", "thinking"), cam.get("height", 300), 22, seed + 7, cam.get("rot", 3))
        slot = mc.find_slot(out, spr.size, W, H, bool(lines), tuple(cam.get("prefer", ("BR", "BL", "TR", "TL"))))
        if slot: out.append([spr, slot[0], slot[1], "MASCOT"]); notes.append("cameo " + cam.get("pose", "thinking"))
        else: notes.append("cameo skipped: no free space")
    ok, rep = sg.check_layout([(s, x, y, n) for s, x, y, n in out], bounds=(0, 0, W, H))
    for spr, cx, cy, name in out:
        sg.paste_with_shadow(bg, spr, cx, cy)
    d = ImageDraw.Draw(bg)
    if lines:                                           # hook: small line + big line, as in the reference
        f1, f2 = _font("ShortStack-Regular.ttf", 54), _font("ShortStack-Regular.ttf", 86)
        d.text((W / 2, 545), lines[0], font=f1, fill=PAPER, anchor="mm")
        big = lines[1] if len(lines) > 1 else ""
        k = 1.0
        while f2.getlength(big) * k > W * .8 and k > .4: k -= .05
        d.text((W / 2, 650), big, font=_font("ShortStack-Regular.ttf", int(86 * k)), fill=PAPER, anchor="mm")
    return bg.convert("RGB"), ok, rep, notes


def render_plan(plan, plate_path, out_dir, seed=3):
    os.makedirs(out_dir, exist_ok=True)
    plate = Image.open(plate_path)
    tiles, log = [], []
    for i, b in enumerate(plan["beats"]):
        img, ok, rep, notes = render_beat(b, plate, seed + i * 13)
        img.save(os.path.join(out_dir, f"beat_{i + 1:02d}_{b['type']}.png"))
        tiles.append((img, b)); log.append(dict(beat=i + 1, type=b["type"], layout_ok=ok, pictures=notes, check=rep))
        print(f"beat {i + 1} {b['type']:8s} layout {'ok' if ok else 'PROBLEM'}  pictures: {notes}")
    # storyboard sheet
    tw = 300; th = int(tw * plate.height / plate.width); pad = 12; cap_h = 92
    cols = min(4, len(tiles)); rows = math.ceil(len(tiles) / cols)
    sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + cap_h + pad) + pad + 40), (22, 22, 22))
    sd = ImageDraw.Draw(sheet); f = _font("PatrickHand-Regular.ttf", 17); ft = _font("PatrickHand-Regular.ttf", 24)
    sd.text((pad, 8), plan.get("title", "Storyboard"), font=ft, fill=(240, 240, 235))
    for i, (img, b) in enumerate(tiles):
        x = pad + (i % cols) * (tw + pad); y = 40 + pad + (i // cols) * (th + cap_h + pad)
        sheet.paste(img.resize((tw, th), Image.LANCZOS), (x, y))
        words = (f"{i + 1}. {b['type'].upper()}: " + b.get("say", "")).split(); line, ly = "", y + th + 4
        for w in words:
            if f.getlength(line + " " + w) > tw: sd.text((x, ly), line, font=f, fill=(225, 225, 220)); ly += 20; line = w
            else: line = (line + " " + w).strip()
        sd.text((x, ly), line, font=f, fill=(225, 225, 220))
    sheet.save(os.path.join(out_dir, "storyboard.png"))
    json.dump(log, open(os.path.join(out_dir, "storyboard_log.json"), "w"), indent=2)
    return log


# ------------------------------------------------------------------ rough auto-plan (a starting point; the AI agent should improve it)
def auto_plan(text, title="Auto plan"):
    sents = [s.strip() for s in re.split(r"(?<=[.?!])\s+", text.strip()) if s.strip()]
    beats = []
    for i, s in enumerate(sents):
        low = s.lower(); kws = vz.keywords_from(s, 3)
        words = [w.upper() for w in re.findall(r"[A-Za-z']+", s) if w.lower() not in vz.STOP][:2] or ["IDEA"]
        if i == 0:
            parts = re.split(r"[.:?!]\s*", s)
            beats.append(dict(type="hook", say=s, lines=[" ".join(s.split()[:2]), " ".join(s.split()[2:]) or s], icon=kws))
        elif re.search(r"\b(send|save|dm|follow|try|share)\b", low) and i >= len(sents) - 2:
            beats.append(dict(type="cta", say=s, icon=["send"]))
        elif re.search(r"\bvs\.?\b|\bversus\b|\binstead of\b|\bnot\b.*\bbut\b", low):
            beats.append(dict(type="columns", say=s, left=[words[0], "WHAT IT IS"], right=[words[-1], "WHAT YOU GET"], icons=[kws[:1], kws[1:2]]))
        elif re.search(r"\b(then|so|leads to|because)\b", low):
            beats.append(dict(type="flow", say=s, steps=[dict(text=w, icon=[k]) for w, k in zip([" ".join(words[:1]), " ".join(words[-1:]), "RESULT"], (kws + kws)[:3])]))
        else:
            beats.append(dict(type="example", say=s, label=" ".join(words), icon=kws))
    return dict(title=title, beats=beats)


def main():
    ap = argparse.ArgumentParser(description="Script -> desk scenes storyboard.")
    ap.add_argument("plan", nargs="?"); ap.add_argument("--auto", help="script text for a rough auto-plan")
    ap.add_argument("--plate", required=True); ap.add_argument("-o", "--out", default="board"); ap.add_argument("--seed", type=int, default=3)
    a = ap.parse_args()
    plan = auto_plan(a.auto) if a.auto else json.load(open(a.plan))
    if a.auto:
        os.makedirs(a.out, exist_ok=True); json.dump(plan, open(os.path.join(a.out, "auto_plan.json"), "w"), indent=2)
    render_plan(plan, a.plate, a.out, a.seed)


if __name__ == "__main__":
    main()
