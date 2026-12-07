#!/usr/bin/env python3
"""
visuals - find a picture for ANY concept in a script and print+cut it like paper.

Source of pictures (always licence-clean): the Lucide icon set (ISC licence, ~2,100 line icons with tags).
  python visuals.py search headline picture button
  python visuals.py make lightbulb -o out        # printed cut-out PNG of one icon
Python:
  from visuals import find_icons, icon_cutout
  names = find_icons(["conversion", "funnel"])            # ranked icon names
  spr = icon_cutout(names[0], color="black", size=300)    # RGBA printed, scissor-cut cut-out

Order of visual sources the agent should try (see references/SCRIPT_TO_SCENES.md):
  1 user-provided picture/screenshot -> printcut.py     2 this icon library     3 AI-image prompt for the user to generate
  4 stock photo only if the licence is checked           5 never a real brand logo.
Needs: pillow, numpy, scipy, cairosvg (pip install cairosvg scipy). First run downloads Lucide (~5 MB) to ~/.cache/ahmed_labs/lucide.
"""
import io, json, os, re, sys, urllib.request, zipfile, random
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(os.path.expanduser("~"), ".cache", "ahmed_labs", "lucide")
ZIP_URL = "https://codeload.github.com/lucide-icons/lucide/zip/refs/heads/main"

# marketing / explainer vocabulary -> icon names (checked to exist at load time; missing ones are skipped)
SYN = {
    "promise": ["handshake", "badge-check"], "headline": ["heading-1", "newspaper"], "ad": ["megaphone", "layout-template"],
    "ads": ["megaphone"], "advert": ["megaphone"], "picture": ["image"], "image": ["image"], "photo": ["camera"], "video": ["video", "clapperboard"],
    "button": ["mouse-pointer-click"], "click": ["mouse-pointer-click"], "cta": ["mouse-pointer-click"], "link": ["link"],
    "audience": ["users", "target"], "customer": ["user", "users"], "customers": ["users"], "buyer": ["shopping-cart"], "people": ["users"],
    "target": ["target"], "goal": ["flag", "target"], "conversion": ["funnel"], "funnel": ["funnel"], "sales": ["badge-dollar-sign", "trending-up"],
    "sell": ["badge-dollar-sign"], "price": ["tag", "circle-dollar-sign"], "money": ["coins", "banknote"], "cost": ["circle-dollar-sign"],
    "time": ["clock"], "deadline": ["alarm-clock"], "today": ["calendar"], "fast": ["zap"], "speed": ["gauge"], "wait": ["hourglass"],
    "trust": ["shield-check"], "proof": ["badge-check"], "review": ["star"], "reviews": ["star"], "quality": ["gem"], "premium": ["gem", "crown"],
    "idea": ["lightbulb"], "think": ["brain"], "brain": ["brain"], "psychology": ["brain"], "attention": ["eye"], "notice": ["eye"], "look": ["eye"],
    "read": ["book-open"], "story": ["book-open"], "copy": ["pen-line"], "write": ["pencil"], "words": ["type"], "text": ["type"], "message": ["message-circle"],
    "email": ["mail"], "mail": ["mail"], "phone": ["smartphone"], "mobile": ["smartphone"], "website": ["globe"], "page": ["file-text"], "landing": ["layout-template"],
    "data": ["chart-bar"], "chart": ["chart-bar"], "growth": ["trending-up"], "results": ["chart-line"], "test": ["flask-conical"], "experiment": ["flask-conical"],
    "mistake": ["triangle-exclamation-point", "triangle-alert"], "warning": ["triangle-exclamation-point", "triangle-alert"], "problem": ["circle-exclamation-point", "circle-alert"], "wrong": ["circle-x"], "fix": ["wrench"], "tool": ["wrench"],
    "question": ["circle-question-mark", "circle-help"], "why": ["circle-question-mark", "circle-help"], "answer": ["message-square-reply"], "check": ["check"], "done": ["circle-check"], "right": ["circle-check"],
    "brand": ["badge"], "logo": ["shapes"], "design": ["pen-tool", "palette"], "color": ["palette"], "simple": ["minus"], "clear": ["sparkles"],
    "send": ["send"], "dm": ["send"], "save": ["bookmark"], "share": ["share-2"], "follow": ["user-plus"], "search": ["search"], "audit": ["clipboard-check"],
    "plan": ["map"], "strategy": ["chess-knight", "compass"], "compare": ["scale"], "versus": ["swords"], "choice": ["split"], "feature": ["list"], "features": ["list"], "nobody": ["user-x"], "pricing": ["tag"], "pay": ["credit-card"], "buy": ["shopping-cart"],
    "benefit": ["gift"], "gift": ["gift"], "house": ["house"], "roof": ["house"], "home": ["house"], "ladder": ["arrow-up-from-line"], "hole": ["circle"],
    "start": ["play"], "end": ["flag"], "growth": ["trending-up"], "layers": ["layers"], "stack": ["layers"], "lock": ["lock"], "secret": ["lock"],
    "love": ["heart"], "care": ["heart-handshake"], "team": ["users-round"], "meeting": ["presentation"], "client": ["briefcase"], "clients": ["briefcase"],
}
STOP = set("a an the and or but so if then than that this these those it its is are was were be been being to of in on at for with from by as we you your our they their i me my "
           "do does did can could will would should just not no yes more most very really also into out up down over about what when where who how which".split())


def ensure_lucide():
    icons = os.path.join(CACHE, "icons")
    if os.path.isdir(icons) and len(os.listdir(icons)) > 1000:
        return icons
    os.makedirs(CACHE, exist_ok=True)
    print("downloading Lucide icons (one time, ~5 MB)...", file=sys.stderr)
    data = urllib.request.urlopen(ZIP_URL, timeout=60).read()
    z = zipfile.ZipFile(io.BytesIO(data))
    os.makedirs(icons, exist_ok=True)
    for n in z.namelist():
        parts = n.split("/")
        if len(parts) >= 3 and parts[1] == "icons" and parts[-1].endswith((".svg", ".json")):
            open(os.path.join(icons, parts[-1]), "wb").write(z.read(n))
        elif len(parts) == 2 and parts[1] == "LICENSE":
            open(os.path.join(CACHE, "LICENSE"), "wb").write(z.read(n))
    return icons


_INDEX = None
def _index():
    global _INDEX
    if _INDEX is None:
        d = ensure_lucide(); idx = {}
        for f in os.listdir(d):
            if f.endswith(".svg"):
                name = f[:-4]; tags = []
                jp = os.path.join(d, name + ".json")
                if os.path.exists(jp):
                    try: tags = json.load(open(jp)).get("tags", [])
                    except Exception: pass
                idx[name] = tags
        _INDEX = idx
    return _INDEX


def find_icons(keywords, top=3):
    """Ranked icon names for a list of concept words. Curated vocabulary first, then exact name, tag, partial matches."""
    idx = _index(); score = {}
    for kw in keywords:
        k = kw.lower().strip()
        if k not in SYN and k.endswith("s") and k[:-1] in SYN: k = k[:-1]            # features -> feature
        for rank, n in enumerate(SYN.get(k, [])):
            if n in idx: score[n] = score.get(n, 0) + 100 - rank * 5
        if k in idx: score[k] = score.get(k, 0) + 80
        for n, tags in idx.items():
            if k in tags: score[n] = score.get(n, 0) + 40 - min(len(tags), 15)
            elif len(k) > 3 and (k in n.split("-")): score[n] = score.get(n, 0) + 30
            elif len(k) > 4 and k in n: score[n] = score.get(n, 0) + 10
    return [n for n, _ in sorted(score.items(), key=lambda kv: -kv[1])[:top]]


def keywords_from(text, top=4):
    """Crude concept words from a phrase (the agent should still choose by meaning)."""
    words = [w for w in re.findall(r"[a-zA-Z']+", text.lower()) if w not in STOP and len(w) > 2]
    known = [w for w in words if w in SYN]
    rest = sorted((w for w in words if w not in SYN), key=len, reverse=True)
    return (known + rest)[:top]


# ------------------------------------------------------------------ icon -> printed, hand-wobbled picture
def icon_png(name, color=(28, 28, 30), size=300, stroke=2.5):
    svg = open(os.path.join(ensure_lucide(), name + ".svg"), encoding="utf-8").read()
    hexc = "#%02x%02x%02x" % tuple(color)
    svg = svg.replace("currentColor", hexc)
    svg = re.sub(r'stroke-width="[^"]*"', f'stroke-width="{stroke}"', svg, count=1)
    try:
        import cairosvg
        png = cairosvg.svg2png(bytestring=svg.encode(), output_width=size, output_height=size)
    except (ImportError, OSError):
        import resvg_py
        png = bytes(resvg_py.svg_to_bytes(svg_string=svg, width=size, height=size))
    im = Image.open(io.BytesIO(png)).convert("RGBA")
    return _wobble(im)


def _wobble(im, amp=2.4):
    """Marker feel: slightly wavy lines (low-frequency displacement) instead of perfect vector curves."""
    from scipy.ndimage import map_coordinates, gaussian_filter
    a = np.array(im, float); h, w = a.shape[:2]
    dx = gaussian_filter(np.random.randn(h, w), 14) * 14 * amp; dy = gaussian_filter(np.random.randn(h, w), 14) * 14 * amp
    yy, xx = np.mgrid[0:h, 0:w]
    out = np.stack([map_coordinates(a[..., c], [yy + dy, xx + dx], order=1, mode="constant") for c in range(4)], axis=-1)
    return Image.fromarray(np.clip(out, 0, 255).astype("uint8"), "RGBA")


def icon_cutout(name, color="black", size=300, margin=18, seed=None, grade_kwargs=None):
    """Printed + scissor-cut paper cut-out of an icon (transparent PNG, no shadow). Uses printcut.make_cutout."""
    if seed is not None:
        random.seed(seed); np.random.seed(seed)
    sys.path.insert(0, HERE)
    import printcut
    cols = {"black": (28, 28, 30), "teal": (31, 78, 74), "blue": (30, 62, 188), "green": (22, 108, 70)}
    im = icon_png(name, cols.get(color, color), size)
    return printcut.make_cutout(im, "contour", margin, "", width=size + 40)


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Find and print+cut an icon for any concept.")
    ap.add_argument("cmd", choices=["search", "make"]); ap.add_argument("words", nargs="+")
    ap.add_argument("-o", "--out", default="icons_out"); ap.add_argument("--color", default="black")
    a = ap.parse_args()
    if a.cmd == "search":
        print(find_icons(a.words, 6))
    else:
        os.makedirs(a.out, exist_ok=True)
        for n in a.words:
            icon_cutout(n, a.color, seed=1).save(os.path.join(a.out, f"{n}_cut.png")); print(n)


if __name__ == "__main__":
    main()
