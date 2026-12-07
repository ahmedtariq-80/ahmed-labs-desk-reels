"""
desk_story_engine - decides WHAT goes WHERE and WHEN, from the script's story, and keeps
strips + captions + voice in harmony.  Canvas 1080x1920.  Pure Python (+ Pillow for --demo).

    python story_engine.py --demo            # renders demo_arrangements.png + demo_harmony.png
    python story_engine.py --plan script.json --words words.json --out timeline.json

Pipeline
  script beats (text + role + items)  ->  pick_arrangement (role pool, rhythm rules, seed)
  -> place strips (arrangement fn + resolve overlaps + keep-out zones)
  -> caption/strip timeline keyed to word timestamps (harmony rules)  ->  timeline.json
The timeline is engine-agnostic: feed it to your renderer (Remotion, ffmpeg, your own) and to
slipgen/motion for the look.  All randomness comes from one seed, so same seed = same video.
"""
import json, math, random, argparse

W, H = 1080, 1920
AREA = (90, 330, 990, 1230)             # x0,y0,x1,y1 where strips may live
CAPTION_BAND = (0, 1250, 1080, 1420)    # captions live here (y centre 1330); strips never enter
STRIP_H = 90                            # one height for every strip (skill rule)
GAP = 18


# ---------------------------------------------------------------- strips
DESIGN_BOX = (90, 330, 990, 1230)       # the box the arrangement recipes are written in
SIZE_FN = None                          # optional: size_fn(text, kind) -> (w, h) of the REAL strip/image at scale 1


def configure(area=None, caption_band=None, size_fn=None, strip_h=None):
    """Adapt the engine to your frame: safe area, caption band, real strip sizes. Call once at start."""
    global AREA, CAPTION_BAND, SIZE_FN, STRIP_H
    if area: AREA = tuple(area)
    if caption_band: CAPTION_BAND = tuple(caption_band)
    if size_fn: SIZE_FN = size_fn
    if strip_h: STRIP_H = strip_h


def remap(strips):
    """Recipes are written in DESIGN_BOX; spread their centres over the real AREA (sizes are never scaled)."""
    dx0, dy0, dx1, dy1 = DESIGN_BOX; ax0, ay0, ax1, ay1 = AREA
    if tuple(AREA) == DESIGN_BOX:
        return strips
    for s in strips:
        s.x = ax0 + (s.x - dx0) / (dx1 - dx0) * (ax1 - ax0)
        s.y = ay0 + (s.y - dy0) / (dy1 - dy0) * (ay1 - ay0)
    return strips


def strip_size(text, scale=1.0, kind="word"):
    if SIZE_FN:
        w, h = SIZE_FN(text, kind)
        return (w, h) if kind == "image" else (w * scale, h * scale)
    w = max(165, min(420, 38 + 27 * len(text)))
    return w * scale, STRIP_H * scale


class Strip:
    def __init__(self, text, x=0, y=0, rot=0.0, scale=1.0, ink="black", kind="word"):
        self.text, self.x, self.y, self.rot, self.scale, self.ink, self.kind = text, x, y, rot, scale, ink, kind
        self.w, self.h = strip_size(text, scale, kind)
        if kind == "arrow" and not SIZE_FN:
            self.w, self.h = 130, STRIP_H

    def bbox(self):
        r = math.radians(self.rot)
        bw = abs(self.w * math.cos(r)) + abs(self.h * math.sin(r))
        bh = abs(self.w * math.sin(r)) + abs(self.h * math.cos(r))
        return (self.x - bw / 2, self.y - bh / 2, self.x + bw / 2, self.y + bh / 2)

    def to_dict(self):
        return dict(text=self.text, x=round(self.x), y=round(self.y), rot=round(self.rot, 1),
                    scale=self.scale, ink=self.ink, kind=self.kind, w=round(self.w), h=round(self.h))


def _overlap(a, b, pad=0):
    return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])


def resolve(strips, overlap_ok=False, iters=80):
    """Push strips apart, keep them inside AREA and out of the caption band."""
    x0, y0, x1, y1 = AREA
    for _ in range(iters):
        moved = False
        for s in strips:                              # clamp to area
            bx0, by0, bx1, by1 = s.bbox()
            dx = (x0 - bx0) if bx0 < x0 else (x1 - bx1) if bx1 > x1 else 0
            dy = (y0 - by0) if by0 < y0 else (y1 - by1) if by1 > y1 else 0
            if dx or dy:
                s.x += dx; s.y += dy; moved = True
        if not overlap_ok:
            for i, a in enumerate(strips):
                for b in strips[i + 1:]:
                    A, B = a.bbox(), b.bbox()
                    if _overlap(A, B, GAP * 0.5):
                        ox = min(A[2], B[2]) - max(A[0], B[0]) + GAP
                        oy = min(A[3], B[3]) - max(A[1], B[1]) + GAP
                        if oy < ox:
                            d = oy / 2 * (1 if a.y <= b.y else -1)
                            a.y -= d; b.y += d
                        else:
                            d = ox / 2 * (1 if a.x <= b.x else -1)
                            a.x -= d; b.x += d
                        moved = True
        if not moved:
            break
    return strips


# ---------------------------------------------------------------- arrangements
# Each takes (items, rng) and returns a list of Strip.  `meaning` is what the shape SAYS.
CX = (AREA[0] + AREA[2]) / 2
CY = (AREA[1] + AREA[3]) / 2


def columns(items, rng):            # two headers + rows under each (contrast)
    half = max(1, len(items) // 2) if len(items) > 2 else 1
    L, R = items[:half], items[half:]
    out = []
    for col, xc in ((L, 300), (R, 780)):
        for i, t in enumerate(col):
            out.append(Strip(t, xc, 430 + i * (STRIP_H + GAP), rng.uniform(-1.5, 1.5), ink="teal" if i == 0 else "black"))
    return out


def columns_arrows(items, rng):     # reference look: header row, then Li -> Ri on every row with an arrow between
    half = max(1, len(items) // 2) if len(items) > 2 else 1
    L, R = items[:half], items[half:]
    out = []
    for i in range(max(len(L), len(R))):
        y = 430 + i * (STRIP_H + GAP)
        if i < len(L): out.append(Strip(L[i], 275, y, rng.uniform(-1.5, 1.5), ink="teal" if i == 0 else "black"))
        if i >= 1 and i < len(L) and i < len(R):
            out.append(Strip("", CX, y, 0, kind="arrow"))          # the arrow sits between the columns on the same row
        if i < len(R): out.append(Strip(R[i], 805, y, rng.uniform(-1.5, 1.5), ink="teal" if i == 0 else "black"))
    return out


def what_if(items, rng):            # TOP / WHAT IF + "?" / BOTTOM...: the doubt beat of the reference
    out = [Strip(items[0], CX, 450, rng.uniform(-1.5, 1.5), ink="teal")]
    mid = Strip(items[1], CX - 50, 760, rng.uniform(-2, 2)) if len(items) > 1 else None
    if mid:
        out.append(mid)
        q = Strip("?", mid.x + mid.w / 2 + 70, mid.y - 6, rng.uniform(4, 10), ink="blue", kind="mark")
        out.append(q)
    for i, t in enumerate(items[2:]):
        out.append(Strip(t, CX, 1080 + i * (STRIP_H + GAP), rng.uniform(-2, 2), ink="teal" if i == 0 else "black"))
    return out


def split_diag(items, rng):         # two worlds, top-left vs bottom-right
    out = []
    for i, t in enumerate(items):
        top = i < (len(items) + 1) // 2
        k = i if top else i - (len(items) + 1) // 2
        out.append(Strip(t, (330 if top else 720) + k * 40, (470 if top else 900) + k * (STRIP_H + GAP), rng.uniform(-4, 4)))
    return out


def matrix2x2(items, rng):          # consulting 2x2: four quadrants
    pos = [(310, 520), (770, 520), (310, 940), (770, 940)]
    return [Strip(t, *pos[i], rng.uniform(-2, 2)) for i, t in enumerate(items[:4])]


def seesaw(items, rng):             # one heavy side, one light side (tilted line of strips)
    a, b = items[0], items[-1]
    return [Strip(a, 320, 700, -8, scale=1.4, ink="teal"), Strip(b, 760, 640, -8, scale=0.9)] + \
           [Strip(t, 540, 900 + i * 110, rng.uniform(-3, 3)) for i, t in enumerate(items[1:-1][:2])]


def staircase(items, rng, up=False):  # growth / levels
    out = []
    n = len(items)
    for i, t in enumerate(items):
        k = (n - 1 - i) if up else i
        out.append(Strip(t, 260 + i * 120, 450 + k * (STRIP_H + GAP), rng.uniform(-2, 2)))
    return out


def domino(items, rng):             # chain reaction: tilt grows along the row
    n = len(items)
    return [Strip(t, 200 + i * (700 / max(1, n - 1)), 620 + i * 40, -4 + i * (30 / max(1, n - 1))) for i, t in enumerate(items)]


def arrow_chain(items, rng):        # A -> B -> C stacked, arrows between
    out, y = [], 440
    for i, t in enumerate(items):
        out.append(Strip(t, CX, y, rng.uniform(-1.5, 1.5)))
        y += STRIP_H + GAP
        if i < len(items) - 1:
            out.append(Strip("v", CX, y, 0, kind="arrow"))
            y += STRIP_H + GAP
    return out


def fork(items, rng):               # one source, two paths
    out = [Strip(items[0], CX, 450, 0, ink="teal")]
    if len(items) > 1: out.append(Strip(items[1], 290, 780, -3))
    if len(items) > 2: out.append(Strip(items[2], 790, 780, 3))
    for i, t in enumerate(items[3:5]):
        out.append(Strip(t, 290 if i == 0 else 790, 780 + STRIP_H + GAP + 20, rng.uniform(-2, 2)))
    return out


def funnel(items, rng):             # many -> one (rows get narrower toward the bottom)
    out, rows = [], [3, 2, 1] if len(items) >= 6 else [2, 1]
    k = 0
    for r, n in enumerate(rows):
        for j in range(n):
            if k >= len(items): break
            xs = CX + (j - (n - 1) / 2) * 340
            out.append(Strip(items[k], xs, 470 + r * 150, rng.uniform(-2, 2), ink="teal" if r == len(rows) - 1 else "black"))
            k += 1
    return out


def orbit(items, rng):              # core idea + parts circling it
    out = [Strip(items[0], CX, CY - 20, 0, scale=1.45, ink="teal")]
    rest = items[1:6]
    for i, t in enumerate(rest):
        a = math.radians(-90 + i * 360 / max(1, len(rest)) + rng.uniform(-8, 8))
        out.append(Strip(t, CX + 330 * math.cos(a), CY - 20 + 300 * math.sin(a), rng.uniform(-8, 8)))
    return out


def pile(items, rng):               # mess; the LAST item is the clean answer, off to the side
    out = [Strip(t, CX + rng.uniform(-90, 90), CY - 80 + rng.uniform(-90, 90), rng.uniform(-35, 35)) for t in items[:-1]]
    out.append(Strip(items[-1], 800, 1100, 0, ink="teal", scale=1.2))
    return out


def receipt(items, rng):            # line items + a TOTAL at the bottom, separated
    out = [Strip(t, 330, 430 + i * (STRIP_H + 10), rng.uniform(-1, 1)) for i, t in enumerate(items[:-1][:5])]
    out.append(Strip(items[-1], 680, 430 + len(out) * (STRIP_H + 10) + 30, 0, scale=1.25, ink="teal"))
    return out


def odd_one_out(items, rng):        # neat row, one rebel (the LAST item)
    n = len(items)
    out = [Strip(t, 200 + i * (680 / max(1, n - 2)) if n > 2 else 300 + i * 300, 560, 0) for i, t in enumerate(items[:-1])]
    out.append(Strip(items[-1], CX + 60, 860, rng.choice([-14, 14]), scale=1.3, ink="teal"))
    return out


def wall(items, rng):               # repetition grid; the LAST item breaks the pattern
    out, cols = [], 3
    for i, t in enumerate(items):
        r, c = divmod(i, cols)
        out.append(Strip(t, 220 + c * 320, 440 + r * (STRIP_H + GAP), rng.uniform(-1, 1)))
    if out: out[-1].ink, out[-1].rot = "teal", 6
    return out


def bridge(items, rng):             # two sides + an arrow between them (decoration, never replaces an item)
    out = [Strip(items[0], 290, 520, -2, ink="teal"), Strip(items[1] if len(items) > 1 else "", 790, 520, 2, ink="teal"),
           Strip("", CX, 520, 0, kind="arrow")]
    for i, t in enumerate(items[2:]):
        out.append(Strip(t, 290 if i % 2 == 0 else 790, 640 + (i // 2) * 108, rng.uniform(-2, 2)))
    return out


def big_claim(items, rng):          # ONE huge strip, nothing else
    return [Strip(items[0], CX, CY - 60, rng.uniform(-2, 2), scale=2.0, ink="teal")]


def scatter(items, rng):            # doubt / thinking: poisson-ish scatter, tilted
    out = []
    for t in items:
        for _ in range(60):
            x, y = rng.uniform(220, 860), rng.uniform(430, 1120)
            c = Strip(t, x, y, rng.uniform(-18, 18))
            if all(not _overlap(c.bbox(), o.bbox(), 30) for o in out):
                out.append(c); break
    return out


def timeline(items, rng):           # horizontal line, alternating above / below
    n = len(items)
    return [Strip(t, 170 + i * (740 / max(1, n - 1)), 640 + (-1) ** i * 120, rng.uniform(-2, 2)) for i, t in enumerate(items)]


def zigzag(items, rng):             # S-path, eye travels like a story
    out = []
    for i, t in enumerate(items):
        out.append(Strip(t, 300 if i % 2 == 0 else 780, 440 + i * 125, rng.uniform(-3, 3)))
    return out


def cycle(items, rng):              # loop (Harmon circle, flywheel)
    n = len(items)
    return [Strip(t, CX + 310 * math.cos(math.radians(-90 + i * 360 / n)), CY - 30 + 310 * math.sin(math.radians(-90 + i * 360 / n)),
                  rng.uniform(-4, 4), ink="teal" if i == 0 else "black") for i, t in enumerate(items)]


def pyramid(items, rng):            # 1 / 2 / 3 hierarchy
    out, k = [], 0
    for r, n in enumerate([1, 2, 3]):
        for j in range(n):
            if k >= len(items): break
            out.append(Strip(items[k], CX + (j - (n - 1) / 2) * 330, 470 + r * 140, rng.uniform(-1.5, 1.5), ink="teal" if r == 0 else "black"))
            k += 1
    return out


def ladder(items, rng):             # rungs: alternate left/right, rising
    return [Strip(t, 340 if i % 2 == 0 else 740, 1100 - i * 120, rng.uniform(-3, 3)) for i, t in enumerate(items)]


def spotlight(items, rng):          # one big in centre, others pushed to the edges (focus by exclusion)
    out = [Strip(items[0], CX, CY - 60, 0, scale=1.7, ink="teal")]
    ys = [430, 570, 1080, 1170]                     # staggered rows so wide strips never need to share a row
    for i, t in enumerate(items[1:5]):
        st = Strip(t, 0, ys[i], rng.uniform(-6, 6))
        st.x = DESIGN_BOX[0] + st.w / 2 + 14 if i % 2 == 0 else DESIGN_BOX[2] - st.w / 2 - 14   # hug the side, whatever the width
        out.append(st)
    return out


ARR = dict(columns=columns, columns_arrows=columns_arrows, what_if=what_if, split_diag=split_diag, matrix2x2=matrix2x2, seesaw=seesaw,
           staircase=staircase, staircase_up=lambda i, r: staircase(i, r, up=True),
           domino=domino, arrow_chain=arrow_chain, fork=fork, funnel=funnel, orbit=orbit,
           pile=pile, receipt=receipt, odd_one_out=odd_one_out, wall=wall, bridge=bridge,
           big_claim=big_claim, scatter=scatter, timeline=timeline, zigzag=zigzag, cycle=cycle,
           pyramid=pyramid, ladder=ladder, spotlight=spotlight)

# (min, max) items each arrangement can show WITHOUT dropping any
CAPACITY = dict(columns=(2, 8), columns_arrows=(4, 8), what_if=(2, 5), split_diag=(2, 7), matrix2x2=(4, 4), seesaw=(2, 4), staircase=(2, 6),
                staircase_up=(2, 6), domino=(2, 6), arrow_chain=(2, 3), fork=(3, 5), funnel=(3, 6),
                orbit=(3, 6), pile=(3, 8), receipt=(2, 6), odd_one_out=(3, 6), wall=(4, 9), bridge=(2, 6),
                big_claim=(1, 1), scatter=(2, 8), timeline=(3, 6), zigzag=(2, 6), cycle=(3, 6),
                pyramid=(3, 6), ladder=(2, 7), spotlight=(2, 5))

OVERLAP_OK = {"pile"}
SPARSE = {"big_claim", "spotlight", "odd_one_out", "bridge", "fork"}   # for the dense/sparse rhythm rule

# story ROLE -> which arrangements may express it (first = default flavour)
ROLE_POOLS = {
    "hook":         ["big_claim", "spotlight"],
    "contrast":     ["columns_arrows", "columns", "split_diag", "matrix2x2", "seesaw"],
    "cause_effect": ["domino", "arrow_chain", "funnel", "zigzag"],
    "list":         ["receipt", "staircase", "ladder", "pyramid"],
    "claim":        ["big_claim", "spotlight", "orbit"],
    "question":     ["what_if", "scatter", "pile", "odd_one_out"],
    "data":         ["wall", "receipt", "staircase_up"],
    "twist":        ["odd_one_out", "bridge", "big_claim", "fork"],
    "cluster":      ["pile", "orbit", "scatter"],
    "cycle":        ["cycle"],
    "timeline":     ["timeline", "zigzag", "ladder"],
    "hierarchy":    ["pyramid", "funnel", "spotlight"],
    "resolution":   ["big_claim", "bridge", "spotlight"],
}

# proven story SHAPES (see STORY_PATTERNS.md) -> sequence of roles
SHAPES = {
    "before_after":        ["question", "cluster", "resolution"],
    "myth_truth":          ["claim", "twist", "resolution"],
    "problem_cause_fix":   ["cause_effect", "funnel_cause", "resolution"],
    "question_build_answer": ["question", "cluster", "claim"],
    "compare_twist":       ["contrast", "twist", "bridge_res"],
    "story_spine":         ["list", "cause_effect", "twist", "cause_effect", "resolution"],
    "pas":                 ["claim", "cluster", "resolution"],
    "nested_loops":        ["question", "contrast", "question", "resolution"],
}


def pick_arrangement(role, prev, rng, n_items, max_items=None):
    """Pool by role; must FIT the item count (nothing dropped); never repeat prev; alternate dense/sparse."""
    fits = lambda a: CAPACITY[a][0] <= n_items <= CAPACITY[a][1]
    pool = [a for a in ROLE_POOLS.get(role, ["scatter"]) if fits(a)]
    if not pool:                                   # role pool can't hold this many: use any arrangement that fits
        pool = [a for a in ARR if fits(a)]
    nonrep = [a for a in pool if a != prev]
    pool = nonrep or pool
    if prev in SPARSE:
        pool = [a for a in pool if a not in SPARSE] or pool
    elif prev is not None:
        pool = [a for a in pool if a in SPARSE] or pool
    return rng.choice(pool)


_ANCHORS = (-50, 50, 130)                # content centre relative to the middle of AREA
_prev_anchor = [None]


def recenter(strips, rng):
    """Spread a beat a little (never shrinks) and centre it on a varied anchor so layouts use the whole mat."""
    global _prev_anchor
    if not strips or tuple(AREA) == DESIGN_BOX:
        return strips
    x0, y0, x1, y1 = AREA
    bb = [s.bbox() for s in strips]
    cw = max(b[2] for b in bb) - min(b[0] for b in bb); ch = max(b[3] for b in bb) - min(b[1] for b in bb)
    cx = (max(b[2] for b in bb) + min(b[0] for b in bb)) / 2; cy = (max(b[3] for b in bb) + min(b[1] for b in bb)) / 2
    kx = max(1.0, min(1.15, 0.80 * (x1 - x0) / cw)) if cw else 1.0
    ky = max(1.0, min(1.30, 0.55 * (y1 - y0) / ch)) if ch else 1.0
    choices = [a for a in _ANCHORS if a != _prev_anchor[0]]
    anchor = rng.choice(choices); _prev_anchor[0] = anchor
    ty = (y0 + y1) / 2 + anchor
    for s in strips:
        s.x = (x0 + x1) / 2 + (s.x - cx) * kx
        s.y = ty + (s.y - cy) * ky
    return strips


def place_beat(role, items, prev, rng, force=None):
    """force = arrangement name chosen by the script ("arrange": "what_if"); otherwise picked from the role pool."""
    name = force if force in ARR else pick_arrangement(role, prev, rng, len(items))
    strips = recenter(remap(ARR[name](list(items), rng)), rng)
    resolve(strips, overlap_ok=name in OVERLAP_OK)
    return name, strips


def check_layout(strips, overlap_ok=False):
    """Layout check in the spirit of slipgen.check_layout. Returns list of problems."""
    probs = []
    x0, y0, x1, y1 = AREA
    if len([x for x in strips if x.kind not in ("arrow", "mark")]) > 10:
        probs.append("more than 10 objects")
    for i, s in enumerate(strips):
        b = s.bbox()
        if b[0] < x0 - 2 or b[1] < y0 - 2 or b[2] > x1 + 2 or b[3] > y1 + 2:
            probs.append(f"'{s.text}' outside area")
        if _overlap(b, CAPTION_BAND):
            probs.append(f"'{s.text}' in caption band")
        if not overlap_ok:
            for o in strips[i + 1:]:
                if _overlap(b, o.bbox(), 4):
                    probs.append(f"'{s.text}' overlaps '{o.text}'")
    return probs


# ---------------------------------------------------------------- captions + harmony
def caption_events(words, pill_idx):
    """words: [{'w','start','end'}]. One word at a time. A keyword gets a highlight pill.
    Window = word start..end (+0.10 s if a pause follows). Pop = 1.07x scale on the first 2 frames."""
    ev = []
    for i, w in enumerate(words):
        end = w["end"]
        if i + 1 < len(words) and words[i + 1]["start"] - end > 0.25:
            end += 0.10
        ev.append(dict(t0=round(w["start"], 3), t1=round(end, 3), text=w["w"], pill=i in pill_idx,
                       y=1330, size=88, pop=1.07))
    return ev



# ---------------------------------------------------------------- typography (size / colour / position)
# Letter-height tiers in px at 1080 wide (font px ~ 1.47 x letter height). Measured from the reference reel:
# hook small ~47, body ~60, hook big ~105.  XL is for ONE climax word per reel.
TIERS = dict(S=47, M=60, L=105, XL=150)
FONT_K = 1.47
PALETTE = dict(text=(255, 255, 255), pill_bg=(245, 245, 239), teal=(31, 78, 74), blue=(31, 70, 160),
               black=(15, 15, 15), alert=(150, 35, 35))
CONNECTORS = {"a", "an", "the", "of", "to", "and", "or", "is", "are", "was", "be", "in", "on", "as", "at",
              "than", "more", "that", "this", "for", "it", "so", "if", "but"}
NEGATIONS = {"not", "never", "no", "stop", "don't", "dont", "without", "nothing", "wrong", "myth"}
POP = dict(S=1.05, M=1.07, L=1.12, XL=1.30)
ZONES = dict(low=1330, high=400)        # caption centre y: default low; "high" = just inside the top of the mat


def luminance(rgb):
    f = lambda c: (c / 255) / 12.92 if c / 255 <= 0.03928 else (((c / 255) + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast_ratio(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def readable_ink(bg_rgb):
    """White or black, whichever reads better on the plate colour (>= 4.5:1 or it warns)."""
    w, k = PALETTE["text"], PALETTE["black"]
    best = w if contrast_ratio(w, bg_rgb) >= contrast_ratio(k, bg_rgb) else k
    return best, contrast_ratio(best, bg_rgb)


def fit_font_px(text, font_px, max_w=0.90 * W, char_w=0.56):
    """Shrink a line so it never leaves the safe width (approx width = chars * px * char_w; use PIL in render)."""
    est = len(text) * font_px * char_w
    return int(font_px * min(1.0, max_w / est)) if est else font_px


def measure_px(text, font_path, px):
    from PIL import ImageFont
    return ImageFont.truetype(font_path, int(px)).getlength(text)


def fit_to_width(text, font_path, target_w, lo=20, hi=320):
    """Largest font size whose rendered width <= target_w (measured with the real font)."""
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if measure_px(text, font_path, mid) <= target_w: lo = mid
        else: hi = mid
    return lo


def fit_hook(small, big, font_path=None, big_width=0.67 * W, y_small=400, y_big=520):
    """Two-line hook. The big line fills ~67% of the width (measured with the real font). A long headline is
    split over two lines so it stays big (target letter height ~105 px). The small line is big / 2.25 but never
    below 58 px (readable). `floor` = lowest y the hook occupies: keep layouts below it while it is on screen."""
    lines = [big]
    if font_path:
        px = fit_to_width(big, font_path, big_width)
        words = big.split()
        if px < 110 and len(words) > 1:
            best = None
            for k in range(1, len(words)):
                a, b = " ".join(words[:k]), " ".join(words[k:])
                wmax = max(measure_px(a, font_path, 100), measure_px(b, font_path, 100))
                if best is None or wmax < best[0]: best = (wmax, a, b)
            _, a, b = best
            longer = a if measure_px(a, font_path, 100) >= measure_px(b, font_path, 100) else b
            px2 = fit_to_width(longer, font_path, big_width)
            if px2 > px * 1.2: lines, px = [a, b], min(px2, 190)
    else:
        px = int(big_width / (max(1, len(big)) * 0.45))
    small_px = max(int(px / 2.25), 58)
    gap = int(px * 1.08)
    floor = int(y_big + (len(lines) - 1) * gap + px * 0.70 + 26)
    return dict(small=small, big=big, big_lines=lines, big_px=int(px), small_px=small_px, y_small=y_small,
                y_big=y_big, line_gap=gap, floor=floor)


def merge_short(words, min_dur=0.12):
    """Whisper gives some words 0.05-0.10 s. Fold each into the next word ("on your") so every caption is readable."""
    units, i, n = [], 0, len(words)
    while i < n:
        w = words[i]; text, start, end, idx = w["w"], w["start"], w["end"], [i]
        while i + 1 < n:
            dur = (end - start) + (0.10 if words[i + 1]["start"] - end > 0.25 else 0)
            if dur >= min_dur: break
            i += 1; text += " " + words[i]["w"]; end = words[i]["end"]; idx.append(i)
        units.append(dict(w=text, start=start, end=end, idx=idx)); i += 1
    return units


def style_words(words, pill_idx, beat_spans, mode="calm", plate_rgb=(31, 90, 160), seed=7):
    """Decide size tier, colour, background and position for EVERY caption word.
    mode 'calm'   = reference look: all body words M, keyword on a pill (L is never used).
    mode 'punchy' = emphasis: keyword L, negation L, number L, connectors S, ONE XL climax word.
    Rules (all modes): never change position mid-phrase; max 2 L in a row; XL at most once;
    a word shown on a pill is never S; text colour auto-picked for contrast against the plate;
    words shorter than 0.12 s are folded into the next word."""
    ink, ratio = readable_ink(plate_rgb)
    units = merge_short(words)
    out, l_run, xl_used = [], 0, False
    climax = max(pill_idx) if pill_idx else None            # last keyword = the climax word
    for k, u in enumerate(units):
        raw = u["w"]; clean = raw.split()[-1].strip(".,!?;:").lower()
        tier = "M"
        is_key = any(j in pill_idx for j in u["idx"])
        if mode == "punchy":
            if clean in CONNECTORS and len(u["idx"]) == 1: tier = "S"
            if is_key or clean in NEGATIONS or any(ch.isdigit() for ch in clean): tier = "L"
            if climax in u["idx"] and not xl_used: tier, xl_used = "XL", True
            if tier == "L" and l_run >= 2: tier = "M"
        l_run = l_run + 1 if tier in ("L", "XL") else 0
        if is_key and tier == "S": tier = "M"
        zone = "low"
        for (a, b, z) in beat_spans:
            if a <= u["start"] < b: zone = z
        color = PALETTE["alert"] if clean in NEGATIONS and mode == "punchy" else ink
        end = u["end"]
        if k + 1 < len(units) and units[k + 1]["start"] - end > 0.25: end += 0.10
        px = fit_font_px(raw, TIERS[tier] * FONT_K)
        out.append(dict(t0=round(u["start"], 3), t1=round(end, 3), text=raw, tier=tier, font_px=px,
                        letter_h=TIERS[tier], pill=is_key, pill_bg=PALETTE["pill_bg"] if is_key else None,
                        color=PALETTE["teal"] if is_key else color, y=ZONES[zone], zone=zone, pop=POP[tier]))
    return out, ratio


def hook_event(small, big):
    """Two-line hook (reference style): small line over big line, ratio ~2.25, big ~67% of width."""
    return dict(t0=0.0, t1=3.0, small=small, big=big, small_size=47, big_size=105, ratio=2.25, y_small=380, y_big=520)


def build_timeline(beats, words, seed=7, shape=None, mode="calm", plate_rgb=(31, 90, 160)):
    """beats: [{'text','role','items':[...], 'keyword':str(optional), 'ink':{...}}]
    Strips land 0.05 s BEFORE their keyword is spoken; the caption pill uses the strip's ink colour."""
    rng = random.Random(seed)
    roles = SHAPES.get(shape) if shape else None
    prev, tl, cursor = None, dict(seed=seed, beats=[], captions=[], problems=[]), 0
    pill_idx = set()
    for bi, b in enumerate(beats):
        role = b.get("role") or (roles[bi % len(roles)] if roles else "list")
        role = {"funnel_cause": "hierarchy", "bridge_res": "resolution"}.get(role, role)
        name, strips = place_beat(role, b["items"], prev, rng)
        probs = check_layout(strips, overlap_ok=name in OVERLAP_OK)
        tl["problems"] += [f"beat {bi} ({name}): {p}" for p in probs]
        # timing: find the keyword (or first item) in the word stream after the cursor
        key = (b.get("keyword") or b["items"][0]).lower()
        t = None
        for j in range(cursor, len(words)):
            if words[j]["w"].strip(".,!?;:").lower().startswith(key.split()[0]):
                t, cursor = words[j]["start"], j; break
        t = 0.0 if t is None else t
        # one strip per spoken phrase: stagger remaining strips along the following words
        land = []
        for k, s in enumerate(strips):
            wi = min(len(words) - 1, cursor + k)
            land.append(round(max(0, words[wi]["start"] - 0.05), 3))
        pill_idx.add(cursor)
        prev_clear = bi > 0
        tl["beats"].append(dict(index=bi, role=role, arrangement=name, clear_before=prev_clear,
                                clear_style="swipe" if role in ("twist", "resolution") else "sweep",
                                strips=[dict(s.to_dict(), land=l) for s, l in zip(strips, land)]))
        prev = name
        tl["beats"][-1]["t_start"] = t
        tl["beats"][-1]["caption_zone"] = "high" if name == "big_claim" else "low"
    spans = []
    for i, b in enumerate(tl["beats"]):
        end = tl["beats"][i + 1]["t_start"] if i + 1 < len(tl["beats"]) else 1e9
        spans.append((b["t_start"], end, b["caption_zone"]))
    tl["captions"], tl["caption_contrast"] = style_words(words, pill_idx, spans, mode, plate_rgb, seed)
    if tl["caption_contrast"] < 4.5:
        tl["problems"].append(f"caption contrast {tl['caption_contrast']:.1f}:1 below 4.5 on this plate")
    # harmony check: a caption word and a strip must never land on the same frame twice in a row
    return tl


def check_harmony(tl):
    """Rules that keep strips, captions and voice working together. Returns problems list."""
    probs = list(tl["problems"])
    lands = sorted(s["land"] for b in tl["beats"] for s in b["strips"])
    for a, b in zip(lands, lands[1:]):
        if 0 < b - a < 0.18:
            probs.append(f"two strips land {b - a:.2f}s apart (<0.18s): reads as noise")
    for c in tl["captions"]:
        if c["t1"] - c["t0"] < 0.12:
            probs.append(f"caption '{c['text']}' shown {c['t1'] - c['t0']:.2f}s (<0.12s): unreadable")
    xl = [c for c in tl["captions"] if c.get("tier") == "XL"]
    if len(xl) > 1:
        probs.append("more than one XL word in the reel")
    run = 0
    for c in tl["captions"]:
        run = run + 1 if c.get("tier") in ("L", "XL") else 0
        if run > 3:
            probs.append("more than 3 big words in a row: emphasis stops working"); break
    return probs


# ---------------------------------------------------------------- demo
def _demo():
    from PIL import Image, ImageDraw, ImageFont
    import os
    fdir = "/mnt/skills/plugins/ahmed-labs-desk-reels/scripts/fonts"
    try:
        f_s = ImageFont.truetype(os.path.join(fdir, "PatrickHand-Regular.ttf"), 44)
        f_c = ImageFont.truetype(os.path.join(fdir, "ShortStack-Regular.ttf"), 88)
    except Exception:
        f_s = f_c = ImageFont.load_default()
    sample = {
        "columns": ["KIDS", "PLAY", "IDEAS", "ADULTS", "WORK", "MONEY"],
        "columns_arrows": ["KIDS", "PLAY", "IDEAS", "MAKING", "ADULTS", "WORK", "PRODUCTIVITY", "MONEY"],
        "what_if": ["KIDS", "WHAT IF", "ADULTS"],
        "split_diag": ["OLD WAY", "SLOW", "COSTLY", "NEW WAY", "FAST"],
        "matrix2x2": ["LOW", "HIGH", "CHEAP", "PREMIUM"],
        "seesaw": ["TRUST", "ADS", "PROOF"],
        "staircase": ["VIEWS", "LIKES", "LEADS", "SALES"],
        "domino": ["BAD HOOK", "NO WATCH", "NO REACH", "NO SALES"],
        "arrow_chain": ["IDEA", "TEST", "SCALE"],
        "fork": ["CHOICE", "SAFE", "BOLD"],
        "funnel": ["REELS", "ADS", "EMAIL", "SEO", "DMS", "CLIENT"],
        "orbit": ["STRATEGY", "HOOK", "OFFER", "PROOF", "CTA"],
        "pile": ["TREND", "IDEA", "TOOL", "TIP", "HACK", "SYSTEM"],
        "receipt": ["HOOK", "STORY", "OFFER", "TOTAL"],
        "odd_one_out": ["RULE", "RULE", "RULE", "BREAK IT"],
        "wall": ["POST", "POST", "POST", "POST", "POST", "POST", "WHY"],
        "bridge": ["BRAND", "BUYER", "STORY"],
        "big_claim": ["STOP SELLING"],
        "scatter": ["WHY", "HOW", "WHEN", "WHO"],
        "timeline": ["2019", "2021", "2023", "NOW"],
        "zigzag": ["NOTICE", "CARE", "ACT", "WIN"],
        "cycle": ["IDEA", "MAKE", "POST", "LEARN"],
        "pyramid": ["WHY", "WHAT", "HOW", "TOOLS", "TIPS", "TASKS"],
        "ladder": ["START", "LEARN", "BUILD", "SELL"],
        "spotlight": ["ONE THING", "NOISE", "NOISE", "NOISE", "NOISE"],
    }
    names = list(sample)
    cw, ch, cols = 360, 640, 6
    rows = math.ceil(len(names) / cols)
    sheet = Image.new("RGB", (cols * cw, rows * ch), "white")
    bad = []
    for n, name in enumerate(names):
        rng = random.Random(3)
        strips = ARR[name](sample[name], rng)
        resolve(strips, overlap_ok=name in OVERLAP_OK)
        bad += [f"{name}: {p}" for p in check_layout(strips, name in OVERLAP_OK)]
        im = Image.new("RGB", (W, H), (31, 90, 160))
        d = ImageDraw.Draw(im)
        d.rectangle(CAPTION_BAND, outline=(255, 255, 255), width=3)
        d.text((60, 1300), "caption band", font=f_s, fill=(255, 255, 255))
        d.rectangle((0, 1440, W, H), fill=(20, 60, 110))
        for s in strips:
            if s.kind == "arrow":
                d.text((s.x - 20, s.y - 30), "->" if name != "arrow_chain" else "v", font=f_c, fill=(255, 255, 255)); continue
            lay = Image.new("RGBA", (int(s.w) + 40, int(s.h) + 40), (0, 0, 0, 0))
            ld = ImageDraw.Draw(lay)
            ld.rectangle((20, 20, 20 + s.w, 20 + s.h), fill=(245, 245, 239))
            fs = ImageFont.truetype(os.path.join(fdir, "PatrickHand-Regular.ttf"), int(52 * s.scale)) if f_s != ImageFont.load_default() else f_s
            col = (31, 78, 74) if s.ink == "teal" else (15, 15, 15)
            ld.text((20 + s.w / 2, 20 + s.h / 2), s.text, font=fs, fill=col, anchor="mm")
            lay = lay.rotate(-s.rot, expand=True, resample=Image.BICUBIC)
            im.paste(lay, (int(s.x - lay.width / 2), int(s.y - lay.height / 2)), lay)
        d.text((40, 40), name, font=f_c, fill=(255, 255, 255))
        sheet.paste(im.resize((cw, ch)), ((n % cols) * cw, (n // cols) * ch))
    sheet.save("demo_arrangements.png")
    print("arrangements:", len(names), "| problems:", bad or "none")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--plan"); ap.add_argument("--words"); ap.add_argument("--out", default="timeline.json")
    ap.add_argument("--seed", type=int, default=7); ap.add_argument("--mode", default="calm"); ap.add_argument("--shape")
    a = ap.parse_args()
    if a.demo:
        _demo()
    elif a.plan and a.words:
        beats = json.load(open(a.plan)); words = json.load(open(a.words))
        tl = build_timeline(beats, words, a.seed, a.shape, a.mode)
        tl["harmony_problems"] = check_harmony(tl)
        json.dump(tl, open(a.out, "w"), indent=1)
        print("wrote", a.out, "| problems:", tl["harmony_problems"] or "none")
    else:
        ap.print_help()
