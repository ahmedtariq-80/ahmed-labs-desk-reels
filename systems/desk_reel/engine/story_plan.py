#!/usr/bin/env python3
"""
story_plan - the script drives the desk.  Replaces the hand-typed acts in generate_motion_plan.py.

  python tools/printcut/story_plan.py                       # uses public/assets/script_beats.json + narration.words.json
  python tools/printcut/story_plan.py --seed 11 --mode punchy

Reads   public/assets/script_beats.json      beats: role + items (+ optional word each item lands on)
        public/assets/narration.words.json   Whisper word timestamps
Writes  public/assets/motion_plan.json       same schema DeskReel.tsx already reads
        public/assets/captions.json          per-word size tier / colour / pill / position
        public/assets/hook.json              two-line hook (small + big) with times
        public/assets/strips_auto/*.png      slipgen strips, one per item
        story_preview/beat_XX.png + storyboard.png   LOOK AT THESE before rendering the video

Script beat format (see STORY_PATTERNS.md for roles):
  {"role": "contrast", "items": ["KIDS", {"text": "PLAY", "at": "play"}, {"image": "assets/cutouts/x.png", "width": 270}],
   "keyword": "kids"}            keyword = the word that gets the caption pill
  "at" = the spoken word an item lands on ("word" or "word#2" for the 2nd occurrence). Default: the item's first word.
"""
import argparse, json, math, os, re, sys, random, zlib
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SKILL_SCRIPTS = ROOT / ".agents" / "skills" / "ahmed-labs-desk-reels" / "scripts"
sys.path.insert(0, str(HERE))
if str(SKILL_SCRIPTS) not in sys.path:
    sys.path.append(str(SKILL_SCRIPTS))
import slipgen as sg          # noqa: E402
try:
    import visuals as vz      # noqa: E402  (Lucide icon library -> printed cut-outs; needs cairosvg + scipy)
except Exception:             # keep strips-only mode working if the optional libs are missing
    vz = None
try:
    import mascot as mc       # noqa: E402  (approved printed mascot cut-outs in assets/mascot/*.png)
except Exception:
    mc = None
import motion as mp           # noqa: E402
import story_engine as E      # noqa: E402

MAX_MASCOT = 4
MIN_MASCOT_HOLD = 0.5

FRAME_WH = (1080, 1920)
# Strips live above the caption line (spec: captions at y=1330, nothing in the bottom 25%).
SAFE_BOUNDS = (70, 340, 1010, 1250)
CAPTION_BAND = (0, 1260, 1080, 1420)
CAPTION_RECT = (220, 1290, 860, 1380)            # motion paths avoid flying through the caption
H_STRIP = 82
CAP = int(H_STRIP * 0.52)
LAND_EARLY = 0.05                                # strip lands this long before its word is spoken
FONT_SHORTSTACK = str(HERE / "fonts" / "ShortStack-Regular.ttf")
PLATE_RGB = (0, 73, 65)                          # sampled from desk.png

STYLE_BY_ROLE = {"hook": ["toss"], "claim": ["toss", "flick"], "question": ["shuffle", "toss", "drag"],
                 "contrast": ["slide", "drag"], "list": ["slide", "drag"], "cause_effect": ["slide", "flick"],
                 "twist": ["flick", "toss"], "resolution": ["slide", "toss"], "cluster": ["shuffle", "toss"],
                 "data": ["slide"], "cycle": ["slide", "flick"], "timeline": ["slide"], "hierarchy": ["slide", "drag"]}


# ---------------------------------------------------------------- words
def flat_words(whisper):
    """Whisper JSON (segments[].words[] or words[]) -> [{'w','start','end'}]."""
    raw = whisper.get("words") or [w for seg in whisper.get("segments", []) for w in seg.get("words", [])]
    return [dict(w=(x.get("word") or x.get("text") or "").strip(), start=float(x["start"]), end=float(x["end"])) for x in raw]


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


def find_word(words, spec, after=0):
    """'promise' -> first match at index >= after; 'promise#2' -> 2nd occurrence in the whole script."""
    m = re.match(r"^(.+?)(?:#(\d+))?$", spec.strip().lower())
    key, nth = norm(m.group(1).split()[0]), int(m.group(2) or 0)
    hits = [i for i, w in enumerate(words) if norm(w["w"]).startswith(key)]
    if nth:
        return hits[nth - 1] if len(hits) >= nth else None
    return next((i for i in hits if i >= after), None)


# ---------------------------------------------------------------- strips (real PNGs from slipgen)
class Sprites:
    def __init__(self, out_dir, root, assets_dir=None, rel_prefix="assets"):
        self.dir, self.root = out_dir, root
        self.assets_dir = assets_dir or (root / "public" / "assets")
        self.rel_prefix = rel_prefix.strip("/")
        self.cache, self.images = {}, {}
        self.mult = 1.0                               # per-beat size multiplier (few items -> bigger strips)
        out_dir.mkdir(parents=True, exist_ok=True)

    def _resolve_file(self, rel_path):
        p_pub = self.root / "public" / rel_path
        if p_pub.is_file():
            return p_pub
        sub = rel_path
        for pref in (f"{self.rel_prefix}/", "assets/"):
            if sub.startswith(pref):
                sub = sub[len(pref):]
                break
        p_local = self.assets_dir / sub
        if p_local.is_file():
            return p_local
        raise FileNotFoundError(f"Image not found: {rel_path} (checked {p_pub} and {p_local})")

    def register_image(self, label, rel_path, width):
        im = Image.open(self._resolve_file(rel_path))
        k = width / im.width
        self.images[label] = (rel_path, (width, int(round(im.height * k))))

    def register_sprite(self, label, spr, fn):
        spr.save(self.dir / fn)
        rel = f"{self.rel_prefix}/strips_auto/{fn}"
        self.images[label] = (rel, spr.size)
        return rel, spr.size

    def size_fn(self, text, kind):
        if text in self.images:
            return self.images[text][1]
        key = (text, kind)
        if key not in self.cache:
            spr = sg.strip("" if kind == "arrow" else text, "black", cap=CAP, seed=zlib.crc32(text.encode()) % 9973,
                           height=H_STRIP, arrow=(kind == "arrow"), max_w=160 if kind == "arrow" else None)
            self.cache[key] = spr.size
        w, h = self.cache[key]
        return (w * self.mult, h * self.mult) if kind != "image" else (w, h)

    def render(self, s, ident, seed):
        """Final PNG for one placed strip, honouring its ink and scale. Returns (rel_path, (w, h))."""
        if s.text in self.images:
            rel, size = self.images[s.text]
            return rel, size
        h = int(H_STRIP * self.mult * s.scale); cap = int(CAP * self.mult * s.scale)
        ink = {"teal": "teal", "black": "black", "blue": "blue", "green": "green", "red": "red"}.get(s.ink, "black")
        spr = sg.strip("" if s.kind == "arrow" else s.text, ink if s.kind != "arrow" else "blue", cap=cap,
                       seed=zlib.crc32(s.text.encode()) % 9973, height=h, arrow=(s.kind == "arrow"),
                       max_w=int(160 * self.mult) if s.kind == "arrow" else None)
        fn = f"{ident}.png"
        spr.save(self.dir / fn)
        return f"{self.rel_prefix}/strips_auto/{fn}", spr.size


def slug(t):
    return re.sub(r"[^a-z0-9]+", "_", t.lower()).strip("_")[:18] or "x"


def max_zoom(strips, ox, oy, base=1.015, margin=28, w=1080, h=1920):
    """Largest punch-in scale that keeps every strip fully in frame (accounts for the 1.04 base push + drift)."""
    smax = 9.0
    for st in strips:
        x0, y0, x1, y1 = st.bbox()
        for px, py in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
            for p1, o, lim in ((w / 2 + (px - w / 2) * base, ox, w), (h / 2 + (py - h / 2) * base, oy, h)):
                d = p1 - o
                if d > 1e-6: smax = min(smax, (lim - margin - o) / d)
                elif d < -1e-6: smax = min(smax, (o - margin) / -d)
    return max(1.0, smax)


def density_mult(n):
    """Few items -> bigger strips so the mat is not mostly empty (reference reels fill the mat)."""
    return 1.80 if n <= 2 else 1.50 if n == 3 else 1.25 if n <= 5 else 1.12 if n <= 7 else 1.0


def free_spot(strips, w, h, area, margin=40, step=30):
    """Best empty spot for a w x h picture: clear of every strip by `margin`, then closest to the middle."""
    x0, y0, x1, y1 = area
    boxes = [s.bbox() for s in strips]
    cx, cy, best = (x0 + x1) / 2, (y0 + y1) / 2, None
    y = y0 + h / 2 + 10
    while y <= y1 - h / 2 - 10:
        x = x0 + w / 2 + 10
        while x <= x1 - w / 2 - 10:
            box = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
            g = min([max(b[0] - box[2], box[0] - b[2], b[1] - box[3], box[1] - b[3]) for b in boxes] or [999])
            if g >= margin:
                score = (min(g, 160), -math.hypot(x - cx, y - cy))
                if best is None or score > best[0]: best = (score, x, y)
            x += step
        y += step
    return best


def add_visual(b, bi, strips, rendered, sprites, area, seed, problems):
    """b["visual"] = ["button"] -> a printed Lucide icon dropped into the largest free spot of the beat."""
    kws = b.get("visual")
    if not kws: return None
    if vz is None:
        problems.append(f"beat {bi + 1}: visual needs `pip install cairosvg scipy`"); return None
    names = vz.find_icons(kws if isinstance(kws, list) else [kws], 1)
    if not names:
        problems.append(f"beat {bi + 1}: no icon found for {kws}"); return None
    for size in (b.get("visual_size", 300), 250, 200, 160):
        spr = vz.icon_cutout(names[0], b.get("visual_ink", "black"), size=size, margin=22, seed=seed + bi)
        spot = free_spot(strips, spr.width, spr.height, area)
        if spot:
            fn = f"icon_b{bi + 1:02d}_{slug(names[0])}.png"
            label = f"ICON:{bi + 1}"
            rel, sz = sprites.register_sprite(label, spr, fn)
            st = E.Strip(label, spot[1], spot[2], random.Random(seed + bi).uniform(-6, 6), kind="image")
            strips.append(st); rendered.append((rel, sz))
            return label
    problems.append(f"beat {bi + 1}: no free room for the '{names[0]}' picture (use fewer/shorter items or visual_size)")
    return None


def cameo_spot(strips, w, h, area, prefer=("BR", "BL", "TR", "TL", "C"), pad=24):
    """First non-overlapping free corner inside `area` (above captions & bottom 25%, clear of hook/strips)."""
    x0, y0, x1, y1 = area
    boxes = [s.bbox() for s in strips]
    spots = {
        "BR": (x1 - w / 2 - 8, y1 - h / 2 - 8),
        "BL": (x0 + w / 2 + 8, y1 - h / 2 - 8),
        "TR": (x1 - w / 2 - 8, y0 + h / 2 + 8),
        "TL": (x0 + w / 2 + 8, y0 + h / 2 + 8),
        "C": ((x0 + x1) / 2, (y0 + y1) / 2),
    }
    for key in prefer:
        if key not in spots:
            continue
        cx, cy = spots[key]
        mine = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
        if mine[0] < x0 - 1 or mine[2] > x1 + 1 or mine[1] < y0 - 1 or mine[3] > y1 + 1:
            continue
        if any(mine[0] < b[2] + pad and b[0] - pad < mine[2] and mine[1] < b[3] + pad and b[1] - pad < mine[3] for b in boxes):
            continue
        return cx, cy
    return None


def add_cameo(b, bi, strips, rendered, sprites, area, plate_img, seed, mascot_count, problems):
    """b['cameo'] = {'pose': 'thumbsup', ...} -> small printed mascot cut-out in free space."""
    cam = b.get("cameo")
    if not cam:
        return None, mascot_count
    if mascot_count >= MAX_MASCOT:
        problems.append(f"beat {bi + 1}: cameo skipped (max {MAX_MASCOT} mascot appearances per reel)")
        return None, mascot_count
    if mc is None:
        problems.append(f"beat {bi + 1}: mascot.py not found in skill scripts"); return None, mascot_count
    pose = cam.get("pose", "thumbsup")
    req_h = int(cam.get("height", 280))
    rot = float(cam.get("rot", random.Random(seed + bi * 17).uniform(-4, 4)))
    prefer = tuple(cam.get("prefer", ["BR", "BL", "TR", "TL", "C"]))
    for h_try in (req_h, min(req_h, 240), 200):
        spr = mc.cutout(pose, height=h_try, margin=22, seed=seed + bi, rot=rot, plate=plate_img, pos=(540, 820))
        spot = cameo_spot(strips, spr.width, spr.height, area, prefer=prefer)
        if not spot:
            fs = free_spot(strips, spr.width, spr.height, area, margin=24, step=24)
            spot = (fs[1], fs[2]) if fs else None
        if spot:
            fn = f"mascot_b{bi + 1:02d}_{pose}.png"
            label = f"MASCOT_CAMEO:{bi + 1}"
            rel, sz = sprites.register_sprite(label, spr, fn)
            st = E.Strip(label, spot[0], spot[1], 0.0, kind="mascot")
            st.w, st.h = sz
            strips.append(st); rendered.append((rel, sz))
            return label, mascot_count + 1
    return None, mascot_count


# ---------------------------------------------------------------- planning
def plan(script, whisper, seed, mode, out_dir=None, rel_prefix="assets", desk_path=None):
    words = flat_words(whisper)
    assets_dir = Path(out_dir) if out_dir else (ROOT / "public" / "assets")
    plate_file = Path(desk_path) if desk_path else (ROOT / "public" / "assets" / "desk.png")
    plate_img = Image.open(plate_file).convert("RGBA") if plate_file.is_file() else None
    sprites = Sprites(assets_dir / "strips_auto", ROOT, assets_dir=assets_dir, rel_prefix=rel_prefix)
    beats = script["beats"]
    mascot_count = 0
    for b in beats:                                   # normalise items to dicts, register image items
        items = []
        for it in b.get("items", []):
            it = dict(text=it) if isinstance(it, str) else dict(it)
            if it.get("image"):
                it["text"] = it.get("text") or "IMG:" + slug(it["image"])
                sprites.register_image(it["text"], it["image"], it.get("width", 270))
            items.append(it)
        b["items"] = items
    E.configure(area=SAFE_BOUNDS, caption_band=CAPTION_BAND, size_fn=sprites.size_fn, strip_h=H_STRIP)
    hook_fit = E.fit_hook(script["hook"]["small"], script["hook"]["big"], FONT_SHORTSTACK) if script.get("hook") else None
    rng = random.Random(seed)
    out_items, caption_spans, pill_idx, problems, exit_secs = [], [], set(), [], []
    prev_arr, cursor, recent = None, 0, []
    first_land = []                                   # first landing time per beat

    placed = []                                       # per beat: dict(role, arrangement, strips, lands, ids)
    for bi, b in enumerate(beats):
        role = b.get("role", "list")
        floor = hook_fit["floor"] if (bi == 0 and hook_fit) else None
        area = (SAFE_BOUNDS[0], floor, SAFE_BOUNDS[2], SAFE_BOUNDS[3]) if floor else SAFE_BOUNDS
        E.configure(area=area)

        if role == "mascot":
            if mc is None:
                problems.append(f"beat {bi + 1}: mascot.py not found in skill scripts")
                continue
            raw_poses = b.get("poses") or [{"pose": b.get("pose", "thinking"), "at": b.get("at")}]
            if mascot_count + len(raw_poses) > MAX_MASCOT:
                raw_poses = raw_poses[:max(0, MAX_MASCOT - mascot_count)]
                if not raw_poses:
                    problems.append(f"beat {bi + 1}: mascot beat skipped (max {MAX_MASCOT} mascot appearances)")
                    continue
            has_text = bool(b.get("text"))
            m_height = int(b.get("height", 460 if has_text else 540))
            cx = (area[0] + area[2]) / 2
            cy = (area[1] + area[3]) / 2 - (70 if has_text else 10)
            rot = float(b.get("rot", random.Random(seed + bi).uniform(-3, 3)))
            strips, rendered, lands, swap_group = [], [], [], []
            base = max(0.0, words[min(cursor, len(words) - 1)]["start"] - LAND_EARLY) if words else 0.0
            for pi, pspec in enumerate(raw_poses):
                pspec = dict(pose=pspec) if isinstance(pspec, str) else dict(pspec)
                pname = pspec.get("pose", "thinking")
                spr = mc.cutout(pname, height=m_height, margin=24, seed=seed + bi * 13 + pi, rot=rot, plate=plate_img, pos=(int(cx), int(cy)))
                fn = f"mascot_b{bi + 1:02d}_p{pi + 1:02d}_{pname}.png"
                label = f"MASCOT:{bi + 1}:{pi + 1}"
                rel, sz = sprites.register_sprite(label, spr, fn)
                st = E.Strip(label, cx, cy, 0.0, kind="mascot")
                st.w, st.h = sz
                spec_at = pspec.get("at") or (b.get("keyword") if pi == 0 else None)
                wi = find_word(words, spec_at, after=cursor) if spec_at else None
                t_land = max(0.0, words[wi]["start"] - LAND_EARLY) if wi is not None else (base + pi * 0.8)
                if pi > 0:
                    t_land = max(t_land, lands[-1] + MIN_MASCOT_HOLD)
                if wi is not None:
                    cursor = max(cursor, wi)
                mascot_count += 1
                strips.append(st); rendered.append((rel, sz)); lands.append(round(t_land, 3))
                swap_group.append(len(strips) - 1)
            texts = [raw_poses[0].get("pose", "thinking") if isinstance(raw_poses[0], dict) else str(raw_poses[0])]
            if has_text:
                txt = str(b["text"])
                texts.append(txt)
                sprites.mult = 1.25
                ts_strip = E.Strip(txt, cx, min(area[3] - 60, cy + m_height / 2 + 75), 0.0, kind="word")
                rel_t, sz_t = sprites.render(ts_strip, f"s{bi + 1:02d}_txt_{slug(txt)}", seed)
                ts_strip.w, ts_strip.h = sz_t
                spec_t = b.get("text_at") or txt
                wi_t = find_word(words, spec_t, after=cursor) if spec_t else None
                t_txt = max(0.0, words[wi_t]["start"] - LAND_EARLY) if wi_t is not None else (lands[0] + 0.25)
                if wi_t is not None:
                    cursor = max(cursor, wi_t)
                strips.append(ts_strip); rendered.append((rel_t, sz_t)); lands.append(round(t_txt, 3))
            key = b.get("keyword") or (b.get("text") or "").split()[0:1]
            key = key[0] if isinstance(key, list) and key else key
            ki = find_word(words, key, after=cursor) if key else None
            if ki is not None:
                pill_idx.add(ki); cursor = ki
            E.configure(area=SAFE_BOUNDS)
            placed.append(dict(role="mascot", arr="mascot_focus", strips=strips, rendered=rendered,
                               lands=lands, texts=texts, swap_group=swap_group))
            prev_arr = "mascot_focus"
            first_land.append(min(lands) if lands else 0)
            continue

        texts = [it["text"] for it in b["items"]]
        # while the two-line hook is on screen, the first beat must keep below it
        if b.get("arrange") and b["arrange"] in E.CAPACITY:
            lo, hi = E.CAPACITY[b["arrange"]]
            if not lo <= len(texts) <= hi:
                problems.append(f"beat {bi + 1}: '{b['arrange']}' needs {lo}-{hi} items, got {len(texts)}")
        by_text = {it["text"]: it for it in b["items"]}
        for attempt in range(24):                     # retry placement until the checker is happy (deterministic per seed)
            brng = random.Random(seed * 100003 + bi * 1009 + attempt)
            n_words = len([t for t in texts if t not in sprites.images])
            pick = b.get("arrange") if b.get("arrange") in E.ARR else E.pick_arrangement(role, prev_arr, brng, len(texts))
            sprites.mult = b.get("size") or (1.0 if pick in ("big_claim", "spotlight") else density_mult(n_words))
            name, strips = E.place_beat(role, texts, prev_arr, brng, force=pick)
            rendered = []
            for si, s in enumerate(strips):           # real PNGs -> real sizes -> resolve again -> slipgen.check_layout
                if s.text in sprites.images:
                    s.scale, s.kind = 1.0, "image"
                rel, size = sprites.render(s, f"s{bi + 1:02d}_{si + 1:02d}_{slug(s.text)}", seed)
                s.w, s.h = size
                rendered.append((rel, size))
            E.resolve(strips, overlap_ok=name in E.OVERLAP_OK)
            ok, rep = sg.check_layout([(Image.new("RGBA", sz), s.x, s.y, f"{s.text}") for s, (_, sz) in zip(strips, rendered)],
                                      bounds=area, min_gap=6 if name not in E.OVERLAP_OK else -999)
            if ok or name in E.OVERLAP_OK and not any(r.startswith("OUT") for r in rep):
                break
        if not ok and not (name in E.OVERLAP_OK and not any(r.startswith("OUT") for r in rep)):
            problems.append(f"beat {bi + 1} ({name}) after {attempt + 1} tries: " + "; ".join(r for r in rep if r.startswith(("OVERLAP", "OUT"))) + "  " + str([(q.text, round(q.x), round(q.y), round(q.w), round(q.rot)) for q in strips]))
        vlabel = add_visual(b, bi, strips, rendered, sprites, area, seed, problems)
        if vlabel: by_text[vlabel] = {"at": b.get("visual_at") or b.get("keyword") or texts[0]}
        clabel, mascot_count = add_cameo(b, bi, strips, rendered, sprites, area, plate_img, seed, mascot_count, problems)
        if clabel:
            cam_at = (b.get("cameo") or {}).get("at") or b.get("keyword") or (texts[0] if texts else "")
            by_text[clabel] = {"at": cam_at}
        # timing: each item lands on its own spoken word (looked up independently, so "kids ... adults" columns still sync)
        raw = []
        for s in strips:
            spec = by_text.get(s.text, {}).get("at") or ("" if s.kind in ("arrow", "image", "mark") else s.text)
            wi = find_word(words, spec, after=cursor) if spec else None
            raw.append(None if wi is None else max(0.0, words[wi]["start"] - LAND_EARLY))
        base = max(0.0, words[min(cursor, len(words) - 1)]["start"] - LAND_EARLY)
        tl = list(raw)
        for i, s in enumerate(strips):
            if tl[i] is not None: continue
            if s.kind == "arrow":                     # arrow lands just before the word it points at
                nxt = next((raw[j] for j in range(i + 1, len(strips)) if raw[j] is not None), None)
                tl[i] = None if nxt is None else nxt - 0.30
            elif s.kind == "mark":                    # "?" lands just after the strip it belongs to
                prv = next((tl[j] for j in range(i - 1, -1, -1) if tl[j] is not None), None)
                tl[i] = None if prv is None else prv + 0.30
        k = 0
        for i in range(len(tl)):                      # unmatched items / images: spread from the beat start
            if tl[i] is None: tl[i] = base + 0.45 * k; k += 1
        last = None
        for i in sorted(range(len(tl)), key=lambda i: tl[i]):       # chronological spacing: never two on one audio beat
            gap = 0.20
            if last is not None and tl[i] < last + gap: tl[i] = last + gap
            last = tl[i]
        lands = [round(max(0.0, t), 3) for t in tl]
        key = b.get("keyword") or (strips[0].text if strips else "")
        ki = find_word(words, key, after=cursor) if key else None
        if ki is not None:
            pill_idx.add(ki); cursor = ki
        E.configure(area=SAFE_BOUNDS)
        placed.append(dict(role=role, arr=name, strips=strips, rendered=rendered, lands=lands, texts=texts))
        prev_arr = name
        first_land.append(min(lands) if lands else 0)

    # motion plan: entries via motion.pick_entry, clear_sweep between beats
    sfx, camera = [], []
    SFX_BY_STYLE = {"slide": "slide", "toss": "toss", "flick": "flick", "drag": "drag", "shuffle": "shuffle"}
    for bi, pb in enumerate(placed):
        nxt = first_land[bi + 1] if bi + 1 < len(placed) else None
        last = max(pb["lands"]) if pb["lands"] else 0
        min_hold_end = last + (MIN_MASCOT_HOLD if any(s.kind == "mascot" for s in pb["strips"]) else 0.7)
        exit_sec = None if nxt is None else round(max(nxt - 0.30, min_hold_end), 3)
        exit_secs.append(exit_sec)
        swap_group = pb.get("swap_group") or []
        sweep_in, entries = [], []
        for si, (s, (rel, size), t) in enumerate(zip(pb["strips"], pb["rendered"], pb["lands"])):
            is_swap_next = len(swap_group) > 1 and si in swap_group[1:]
            style = "flick" if s.kind == "mascot" else rng.choice(STYLE_BY_ROLE.get(pb["role"], ["slide"]))
            if is_swap_next:
                entry = dict(style="flick", angle=0.0, states=[dict(x=s.x, y=s.y, rot=s.rot, scale=1.0, lift=0.0)])
                sfx.append(dict(t=round(t, 3), file="flick", vol=0.42))
            else:
                entry = mp.pick_entry(final_xy=(s.x, s.y), size=size, frame_wh=FRAME_WH, seed=seed * 1000 + bi * 50 + si,
                                      style=style, avoid_rects=[CAPTION_RECT], min_sep=45, recent=recent, final_rot=s.rot)
                recent.append(entry["angle"])
                states = entry["states"]
                settle = next((i for i, q in enumerate(states) if q["lift"] <= 0.02), len(states) - 1)
                if s.kind == "mascot":
                    sfx.append(dict(t=round(t, 3), file="flick", vol=0.38))
                    sfx.append(dict(t=round(t + settle / mp.FPS_OBJ, 3), file="slap", vol=0.48))
                elif s.kind == "word" or s.kind == "image":
                    sfx.append(dict(t=round(t, 3), file=SFX_BY_STYLE.get(entry["style"], "slide"), vol=0.30))
                    sfx.append(dict(t=round(t + settle / mp.FPS_OBJ, 3), file="slap", vol=0.50 if s.kind == "word" else 0.55))
                else:
                    sfx.append(dict(t=round(t + settle / mp.FPS_OBJ, 3), file="tick" if s.kind == "arrow" else "pop", vol=0.40))
            entries.append((s, rel, size, t, entry))
            is_swap_prev = len(swap_group) > 1 and si in swap_group[:-1]
            if not is_swap_prev:
                sweep_in.append((s.x, s.y, s.rot, size))
        exits_swept = (mp.clear_sweep(sweep_in, angle=(rng.uniform(0, 360)), stagger=1, frame_wh=FRAME_WH, seed=seed + bi)
                       if exit_sec is not None else [None] * len(sweep_in))
        sweep_iter = iter(exits_swept)
        r1 = lambda v, n=2: round(v, n)
        for si, (s, rel, size, t, entry) in enumerate(entries):
            if len(swap_group) > 1 and si in swap_group[:-1]:
                next_si = swap_group[swap_group.index(si) + 1]
                item_exit_sec = pb["lands"][next_si]
                ex = dict(angle=0.0, states=[dict(x=s.x, y=s.y, rot=s.rot, scale=1.0, lift=0.0, hidden=True)])
            else:
                item_exit_sec = exit_sec
                ex = next(sweep_iter)
            out_items.append(dict(
                id=f"b{bi + 1:02d}_{slug(s.text)}_{len(out_items)}", src=rel, width=size[0], height=size[1], startSec=t, exitSec=item_exit_sec,
                entry=dict(style=entry["style"], angle=r1(entry["angle"]),
                           states=[dict(x=r1(q["x"]), y=r1(q["y"]), rot=r1(q["rot"]), scale=r1(q["scale"], 4), lift=r1(q["lift"], 4)) for q in entry["states"]]),
                exit=None if ex is None else dict(angle=r1(ex["angle"]), states=[dict(x=r1(q["x"]), y=r1(q["y"]), rot=r1(q["rot"]),
                                                  scale=r1(q["scale"], 4), lift=r1(q["lift"], 4), hidden=bool(q.get("hidden", False))) for q in ex["states"]])))
        if exit_sec is not None:
            sfx.append(dict(t=round(exit_sec, 3), file="sweep", vol=0.35))
        # camera: every beat pushes in slowly; claim/twist/resolution (and big_claim) punch in hard on the strips
        key_beat = pb["role"] in ("claim", "twist", "resolution") or pb["arr"] == "big_claim"
        bbs = [q.bbox() for q in pb["strips"]]
        cx = (min(b[0] for b in bbs) + max(b[2] for b in bbs)) / 2; cy = (min(b[1] for b in bbs) + max(b[3] for b in bbs)) / 2
        want = 1.075 if key_beat else 1.03
        peak = round(min(want, max_zoom(pb["strips"], cx, cy)), 4)         # never crop a strip out of frame
        camera.append(dict(t0=round(min(pb["lands"]), 3), t1=round(exit_sec if exit_sec else max(pb["lands"]) + 2.5, 3),
                           peak=peak, ease_in=0.35 if key_beat else 1.4, ease_out=0.45,
                           ox=round(cx), oy=round(cy)))
        end = exit_sec if exit_sec is not None else 1e9
        caption_spans.append((first_land[bi], end if exit_sec else 1e9, "high" if pb["arr"] == "big_claim" else "low"))

    # captions + hook
    cap_words, ratio = E.style_words(words, pill_idx, caption_spans, mode, PLATE_RGB, seed)
    hook = None
    if script.get("hook"):
        h = script["hook"]; hw = find_word(words, h.get("at", ""), 0) if h.get("at") else 0
        t0 = words[hw or 0]["start"] if words else 0.0
        t1 = round(exit_secs[0], 3) if exit_secs and exit_secs[0] else round(t0 + 3.0, 3)
        hook = dict(hook_fit, t0=round(t0, 3), t1=t1)
    sfx.sort(key=lambda e: e["t"])
    return dict(items=out_items, captions=cap_words, hook=hook, placed=placed, problems=problems, contrast=ratio, sfx=sfx, camera=camera)


# ---------------------------------------------------------------- preview (look at this before rendering)
def preview(result, desk_path, out_dir, script, assets_dir=None, rel_prefix="assets"):
    out_dir.mkdir(parents=True, exist_ok=True)
    desk = Image.open(desk_path).convert("RGB")
    k = max(FRAME_WH[0] / desk.width, FRAME_WH[1] / desk.height)            # object-cover, as in Remotion
    desk = desk.resize((int(desk.width * k), int(desk.height * k)), Image.LANCZOS)
    desk = desk.crop(((desk.width - FRAME_WH[0]) // 2, 0, (desk.width - FRAME_WH[0]) // 2 + FRAME_WH[0], FRAME_WH[1]))
    f_small = ImageFont.truetype(FONT_SHORTSTACK, 40)
    tiles = []
    for bi, pb in enumerate(result["placed"]):
        canvas = desk.convert("RGBA")
        swap_skip = set((pb.get("swap_group") or [])[:-1])
        for si, (s, (rel, _sz)) in enumerate(zip(pb["strips"], pb["rendered"])):
            if si in swap_skip:
                continue
            p_pub = ROOT / "public" / rel
            if not p_pub.is_file() and assets_dir is not None:
                sub = rel[len(f"{rel_prefix}/"):] if rel.startswith(f"{rel_prefix}/") else rel
                p_pub = Path(assets_dir) / sub
            im = Image.open(p_pub).convert("RGBA")
            im = im.rotate(-s.rot, expand=True, resample=Image.BICUBIC)
            sg.paste_with_shadow(canvas, im, s.x, s.y)
        d = ImageDraw.Draw(canvas)
        d.rectangle(SAFE_BOUNDS, outline=(255, 255, 255, 70), width=2)
        d.text((60, 1560), f"beat {bi + 1}: {pb['role']} -> {pb['arr']}", font=f_small, fill=(255, 255, 255))
        t = canvas.convert("RGB"); t.save(out_dir / f"beat_{bi + 1:02d}_{pb['arr']}.png"); tiles.append(t)
    tw = 300; th = int(tw * FRAME_WH[1] / FRAME_WH[0]); cols = min(4, len(tiles)); rows = math.ceil(len(tiles) / cols)
    sheet = Image.new("RGB", (cols * (tw + 10) + 10, rows * (th + 10) + 10), (22, 22, 22))
    for i, t in enumerate(tiles):
        sheet.paste(t.resize((tw, th), Image.LANCZOS), (10 + (i % cols) * (tw + 10), 10 + (i // cols) * (th + 10)))
    sheet.save(out_dir / "storyboard.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", default=str(ROOT / "public/assets/script_beats.json"))
    ap.add_argument("--words", default=str(ROOT / "public/assets/narration.words.json"))
    ap.add_argument("--out-dir", default=str(ROOT / "public/assets"))
    ap.add_argument("--rel-prefix", default="assets")
    ap.add_argument("--desk", default=str(ROOT / "public/assets/desk.png"))
    ap.add_argument("--seed", type=int, default=None); ap.add_argument("--mode", default=None, choices=["calm", "punchy"])
    ap.add_argument("--preview", default=str(ROOT / "story_preview"))
    a = ap.parse_args()
    script = json.load(open(a.script, encoding="utf-8")); whisper = json.load(open(a.words, encoding="utf-8"))
    seed = a.seed if a.seed is not None else script.get("seed", 7); mode = a.mode or script.get("mode", "calm")
    assets = Path(a.out_dir); assets.mkdir(parents=True, exist_ok=True)
    res = plan(script, whisper, seed, mode, out_dir=assets, rel_prefix=a.rel_prefix, desk_path=a.desk)
    json.dump(dict(fpsObj=mp.FPS_OBJ, frameWidth=FRAME_WH[0], frameHeight=FRAME_WH[1], items=res["items"]),
              open(assets / "motion_plan.json", "w", encoding="utf-8"), indent=2)
    json.dump(res["captions"], open(assets / "captions.json", "w", encoding="utf-8"), indent=1)
    json.dump(res["hook"], open(assets / "hook.json", "w", encoding="utf-8"), indent=1)
    json.dump(dict(segments=res["camera"]), open(assets / "camera.json", "w", encoding="utf-8"), indent=1)
    json.dump(res["sfx"], open(assets / "sfx.json", "w", encoding="utf-8"), indent=1)
    desk_path = Path(a.desk) if Path(a.desk).is_file() else (ROOT / "public/assets/desk.png")
    preview(res, desk_path, Path(a.preview), script, assets_dir=assets, rel_prefix=a.rel_prefix)
    probs = res["problems"] + E.check_harmony(dict(problems=[], beats=[dict(strips=[dict(land=i["startSec"])]) for i in res["items"]], captions=res["captions"]))
    print(f"seed {seed} mode {mode}: {len(res['items'])} objects, {len(res['captions'])} caption words, contrast {res['contrast']:.1f}:1")
    for pb in res["placed"]:
        print(f"  {pb['role']:12s} -> {pb['arr']:12s} {pb['texts']}")
    print("problems:", probs or "none")


if __name__ == "__main__":
    main()
