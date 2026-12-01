#!/usr/bin/env python3
"""
motion - stop-motion entry and exit for paper strips and cut-outs, from ANY direction (0-360 degrees).

Why: a strip that just appears looks fake. A strip that is slid, tossed or dragged into place in a few
uneven "photographed" steps feels like a person put it there (without showing a hand).

Engine-agnostic: make_entry() returns plain per-frame numbers (x, y, rotation, scale, lift) at 12 fps.
Any renderer (Pillow, Remotion, canvas) can apply them. lift (0..1) tells you how high the paper is
above the desk: use it to widen/soften the shadow. The shadow DIRECTION never changes (one lamp).

  from motion import make_entry, pick_entry, entry_state, make_exit, clear_sweep, pick_angles
  m = pick_entry(final_xy=(540, 900), size=(240, 90), frame_wh=(1080, 1920), avoid_rects=[caption_rect], seed=3)
  state = entry_state(m, t_since_start)       # dict(x, y, rot, scale, lift, done)

Angles: screen angle in degrees, 0 = comes in from the right, 90 = from below, 180 = from the left, 270 = from above.
Styles: slide, toss, flick, drag, shuffle   (see STYLES)
CLI demo: python motion.py --demo plate.jpg -o motion_demo
"""
import argparse, math, os, random, subprocess, sys

FPS_OBJ = 12                      # objects move "on twos"
GOLD = 137.50776                  # golden angle: spreads successive directions around the full circle

STYLES = {
    # frames: how many jump frames; ease: fraction of the path covered at each frame (uneven on purpose)
    "slide":   dict(frames=(5, 7), ease=[.20, .42, .64, .83, .95, 1.0, 1.0], arc=(.01, .04), spin=(4, 14),  lift=1.03, over=(4, 9),  desc="paper slid along the desk"),
    "toss":    dict(frames=(4, 5), ease=[.36, .68, .92, 1.0, 1.0],            arc=(.05, .12), spin=(18, 45), lift=1.12, over=(2, 5),  desc="thrown in a low arc, lands flat"),
    "flick":   dict(frames=(3, 4), ease=[.52, .86, 1.0, 1.0],                 arc=(.00, .03), spin=(30, 70), lift=1.06, over=(5, 11), desc="fast flick with a spin"),
    "drag":    dict(frames=(7, 8), ease=[.16, .32, .46, .46, .70, .90, 1.0, 1.0], arc=(.00, .02), spin=(2, 8), lift=1.01, over=(1, 3), desc="pulled in with a stutter (a pause mid-way)"),
    "shuffle": dict(frames=(6, 6), ease=[.30, .62, .90, 1.07, 1.03, 1.0],     arc=(.01, .05), spin=(6, 20),  lift=1.04, over=(0, 0), desc="slides past the spot and is pulled back"),
}


# ------------------------------------------------------------------ small helpers
def angdiff(a, b):
    d = abs((a - b) % 360)
    return min(d, 360 - d)


def _dir(angle):
    a = math.radians(angle)
    return math.cos(a), math.sin(a)                    # y grows downward on screen


def _exit_distance(x, y, dx, dy, W, H, hw, hh, margin=30):
    """Distance along (dx,dy) from (x,y) until the item is completely outside the frame."""
    ts = []
    if dx > 1e-9: ts.append((W + hw + margin - x) / dx)
    if dx < -1e-9: ts.append((-hw - margin - x) / dx)
    if dy > 1e-9: ts.append((H + hh + margin - y) / dy)
    if dy < -1e-9: ts.append((-hh - margin - y) / dy)
    return max(0.0, min(t for t in ts if t > 0)) if ts else 0.0


# ------------------------------------------------------------------ entry
def make_entry(final_xy, angle, frame_wh, size=(200, 90), style="slide", seed=0, final_rot=0.0):
    """Build the per-frame states for one object arriving from `angle` degrees. Returns a motion dict."""
    rnd = random.Random(seed)
    st = STYLES[style]
    W, H = frame_wh; fx, fy = final_xy
    dx, dy = _dir(angle)
    dist = _exit_distance(fx, fy, dx, dy, W, H, size[0] / 2, size[1] / 2)
    ox, oy = fx + dx * dist, fy + dy * dist                          # starting point, fully off-screen
    n = rnd.randint(*st["frames"])
    ease = list(st["ease"][:n])
    ease = [e + (rnd.uniform(-.03, .03) if 0 < e < 1 else 0) for e in ease]   # never the same rhythm twice
    perp = (-dy, dx)
    arc = dist * rnd.uniform(*st["arc"]) * rnd.choice([-1, 1])
    rot0 = rnd.choice([-1, 1]) * rnd.uniform(*st["spin"])
    over = rnd.uniform(*st["over"])
    mvx, mvy = -dx, -dy                                               # direction of travel
    states = []
    for k, e in enumerate(ease):
        x = ox + (fx - ox) * e + perp[0] * arc * math.sin(math.pi * min(e, 1))
        y = oy + (fy - oy) * e + perp[1] * arc * math.sin(math.pi * min(e, 1))
        prog = min(e, 1.0)
        rot = final_rot + rot0 * (1 - prog) ** 1.3 + (rnd.uniform(-1.2, 1.2) if 0 < prog < .9 else 0)
        lift = max(0.0, 1 - prog) if prog < 1 else 0.0
        scale = 1 + (st["lift"] - 1) * lift
        states.append(dict(x=x, y=y, rot=rot, scale=scale, lift=lift))
    if over > 0 and st is not STYLES["shuffle"]:                      # slides a hair too far, then is nudged back
        states.append(dict(x=fx + mvx * over, y=fy + mvy * over, rot=final_rot + rnd.uniform(-.8, .8), scale=1.0, lift=0.0))
        states.append(dict(x=fx - mvx * over * .35, y=fy - mvy * over * .35, rot=final_rot, scale=1.0, lift=0.0))
    states.append(dict(x=fx + rnd.uniform(-1.5, 1.5), y=fy + rnd.uniform(-1.5, 1.5), rot=final_rot + rnd.uniform(-.4, .4), scale=1.0, lift=0.0))
    return dict(kind="entry", style=style, angle=angle, origin=(ox, oy), final=(fx, fy), size=size, states=states,
                duration=len(states) / FPS_OBJ, seed=seed)


def entry_state(motion, t):
    """State at `t` seconds after the motion started (quantised to 12 fps; holds the final pose afterwards)."""
    k = int(max(0.0, t) * FPS_OBJ)
    done = k >= len(motion["states"]) - 1
    s = dict(motion["states"][min(k, len(motion["states"]) - 1)])
    s["done"] = done
    return s


# ------------------------------------------------------------------ exit / clear
def make_exit(start_xy, angle, frame_wh, size=(200, 90), seed=0, start_rot=0.0, delay_frames=0):
    """Paper is swept/pulled off the desk toward `angle` (accelerating, small spin)."""
    rnd = random.Random(seed)
    W, H = frame_wh; sx, sy = start_xy
    dx, dy = _dir(angle)
    dist = _exit_distance(sx, sy, dx, dy, W, H, size[0] / 2, size[1] / 2)
    perp = (-dy, dx); arc = dist * rnd.uniform(.0, .05) * rnd.choice([-1, 1])
    rot1 = rnd.choice([-1, 1]) * rnd.uniform(8, 30)
    states = [dict(x=sx, y=sy, rot=start_rot, scale=1.0, lift=0.0, hidden=False) for _ in range(delay_frames)]
    states.append(dict(x=sx - dx * 3, y=sy - dy * 3, rot=start_rot, scale=1.01, lift=.25, hidden=False))      # tiny pick-up
    for e in (.10, .26, .52, .84, 1.0):
        states.append(dict(x=sx + dx * dist * e + perp[0] * arc * math.sin(math.pi * e), y=sy + dy * dist * e + perp[1] * arc * math.sin(math.pi * e),
                           rot=start_rot + rot1 * e, scale=1.02, lift=.35, hidden=e >= 1.0))
    return dict(kind="exit", angle=angle, states=states, duration=len(states) / FPS_OBJ)


def exit_state(motion, t):
    k = int(max(0.0, t) * FPS_OBJ)
    s = dict(motion["states"][min(k, len(motion["states"]) - 1)])
    s["gone"] = k >= len(motion["states"]) - 1 or s.get("hidden", False)
    return s


def clear_sweep(items, angle=None, stagger=1, frame_wh=(1080, 1920), seed=0):
    """Clear the desk in one swipe. items = [(x, y, rot, (w, h)), ...]. All leave toward one direction (like a swipe),
    the nearest-to-the-start ones first, `stagger` frames apart. angle=None picks a random one."""
    rnd = random.Random(seed)
    angle = rnd.uniform(0, 360) if angle is None else angle
    dx, dy = _dir(angle)
    order = sorted(range(len(items)), key=lambda i: -(items[i][0] * dx + items[i][1] * dy))    # those closest to the exit side go first
    out = [None] * len(items)
    for rank, i in enumerate(order):
        x, y, rot, size = items[i]
        out[i] = make_exit((x, y), angle + rnd.uniform(-12, 12), frame_wh, size, seed + i, rot, delay_frames=rank * stagger)
    return out


# ------------------------------------------------------------------ choosing directions
def pick_angles(n, seed=0, min_sep=45, avoid=()):
    """n entry angles spread around the whole circle. `avoid` = [(from_deg, to_deg), ...] sectors never used.
    Consecutive angles differ by at least `min_sep` degrees so two items never arrive from the same side in a row."""
    rnd = random.Random(seed)
    angles, a0 = [], rnd.uniform(0, 360)
    in_sector = lambda a, s: ((a - s[0]) % 360) <= ((s[1] - s[0]) % 360)
    for i in range(n):
        cand = rnd.uniform(0, 360)
        for tries in range(80):
            cand = (a0 + GOLD * (i + 1) + rnd.uniform(-35, 35)) % 360 if tries < 40 else rnd.uniform(0, 360)
            if all(angdiff(cand, x) >= min_sep for x in angles[-2:]) and not any(in_sector(cand, s) for s in avoid):
                break
        angles.append(cand)
    return angles


def path_hits(motion, rects, margin=8):
    """True if the moving item (a box of motion['size']) overlaps any rect (x0,y0,x1,y1) on its way in
    (sampled between the jump frames too, because the eye connects the dots)."""
    w, h = motion["size"]; pts = []
    st = motion["states"]
    for a, b in zip(st[:-1], st[1:]):
        for i in range(6):
            t = i / 6; pts.append((a["x"] + (b["x"] - a["x"]) * t, a["y"] + (b["y"] - a["y"]) * t))
    pts.append((st[-1]["x"], st[-1]["y"]))
    for (x, y) in pts:
        bx0, by0, bx1, by1 = x - w / 2 - margin, y - h / 2 - margin, x + w / 2 + margin, y + h / 2 + margin
        for (rx0, ry0, rx1, ry1) in rects:
            if bx0 < rx1 and rx0 < bx1 and by0 < ry1 and ry0 < by1:
                return True
    return False


def pick_entry(final_xy, size, frame_wh, seed=0, style=None, avoid_rects=(), avoid_angles=(), min_sep=45, recent=(), final_rot=0.0):
    """Choose a direction (full 360) and style for one object. Rejects directions whose flight path would cross
    `avoid_rects` (caption box, objects already on the desk that must stay readable) or repeats a recent direction."""
    rnd = random.Random(seed)
    in_sector = lambda a, s: ((a - s[0]) % 360) <= ((s[1] - s[0]) % 360)
    style = style or rnd.choice(list(STYLES))
    best = None
    for tries in range(120):
        a = rnd.uniform(0, 360)
        if any(angdiff(a, r) < min_sep for r in recent[-2:]) or any(in_sector(a, s) for s in avoid_angles):
            continue
        m = make_entry(final_xy, a, frame_wh, size, style, seed * 100 + tries, final_rot)
        if not path_hits(m, [r for r in avoid_rects if not _inside(final_xy, r)]):      # the final spot may sit inside a rect we only fly around
            return m
        best = best or m
    return best


def _inside(p, r):
    return r[0] <= p[0] <= r[2] and r[1] <= p[1] <= r[3]


# ------------------------------------------------------------------ demo (needs Pillow, numpy, ffmpeg and slipgen.py next to this file)
def _lifted_paste(canvas, spr, st, base_shadow):
    from PIL import Image, ImageFilter
    lift = st["lift"]
    sp = spr.rotate(st["rot"], resample=Image.BICUBIC, expand=True)
    if abs(st["scale"] - 1) > 1e-3:
        sp = sp.resize((int(sp.width * st["scale"]), int(sp.height * st["scale"])), Image.LANCZOS)
    a = sp.split()[3]
    # one lamp: the shadow ALWAYS falls down-right; lift only makes it longer, softer and a little lighter
    for (ox, oy, bl, op) in ((5 + 16 * lift, 9 + 26 * lift, 8 + 12 * lift, .14 + .10 * lift), (1.5 + 3 * lift, 3 + 6 * lift, 2.2 + 3 * lift, .40 - .22 * lift)):
        pad = int(bl * 3) + 2
        big = Image.new("L", (a.width + 2 * pad, a.height + 2 * pad), 0); big.paste(a, (pad, pad))
        big = big.filter(ImageFilter.GaussianBlur(bl)).point(lambda v: int(v * op))
        s = Image.new("RGBA", big.size, (0, 0, 0, 0)); s.putalpha(big)
        canvas.paste(s, (int(st["x"] - s.width / 2 + ox), int(st["y"] - s.height / 2 + oy)), s)
    canvas.paste(sp, (int(st["x"] - sp.width / 2), int(st["y"] - sp.height / 2)), sp)


def demo(plate_path, out_dir, seed=5):
    import numpy as np
    from PIL import Image, ImageDraw
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import slipgen as sg
    os.makedirs(out_dir, exist_ok=True)
    bg = Image.open(plate_path).convert("RGB"); bg = bg.crop((0, 0, bg.width // 2 * 2, bg.height // 2 * 2))
    W, H = bg.size
    left = [("KIDS", "green"), ("PLAY", "black"), ("IDEAS", "black"), ("MAKING", "black")]
    right = [("ADULTS", "blue"), ("WORK", "black")]
    pl = sg.layout_columns(left, right, arrows=[(1, "blue")], x_left=215, x_right=545, y0=930, height=86, seed=seed)
    ok, rep = sg.check_layout(pl, bounds=(0, 0, W, H)); print("layout ok" if ok else rep)
    caption_rect = (60, int(H * .77) - 60, W - 60, int(H * .77) + 60)
    t0 = 0.5; motions = []; recent = []
    for i, (spr, cx, cy, name) in enumerate(pl):
        m = pick_entry((cx, cy), spr.size, (W, H), seed=seed + i, avoid_rects=[caption_rect], recent=recent)
        recent.append(m["angle"]); motions.append((spr, m, t0 + i * 0.9)); print(f"{name:10s} from {m['angle']:5.0f} deg  style={m['style']}")
    t_clear = t0 + len(pl) * 0.9 + 1.2
    clr = clear_sweep([(m["final"][0], m["final"][1], 0, spr.size) for spr, m, _ in motions], angle=None, stagger=1, frame_wh=(W, H), seed=seed)
    total = t_clear + 1.6
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "24", "-i", "-",
                           "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", os.path.join(out_dir, "motion_demo.mp4")], stdin=subprocess.PIPE)
    last_k, frame = None, None
    for f in range(int(total * 24)):
        t = f / 24; k = int(t * FPS_OBJ)
        if k != last_k:
            frame = bg.convert("RGBA")
            for (spr, m, ts), ex in zip(motions, clr):
                if t < ts: continue
                if t >= t_clear:
                    s = exit_state(ex, t - t_clear)
                    if s["gone"]: continue
                    _lifted_paste(frame, spr, dict(s, rot=s["rot"]), None)
                else:
                    s = entry_state(m, t - ts)
                    _lifted_paste(frame, spr, s, None)
            last_k = k
        ff.stdin.write(frame.convert("RGB").tobytes())
    ff.stdin.close(); ff.wait()
    # paths picture: ghost frames of one strip arriving from 12 evenly spread angles
    sheet = bg.convert("RGBA")
    spr = sg.strip("WORK", "black", cap=40, seed=3, height=80)
    for j, ang in enumerate(range(0, 360, 30)):
        m = make_entry((W / 2, H / 2), ang, (W, H), spr.size, ["slide", "toss", "flick", "drag", "shuffle"][j % 5], seed=j)
        ghost = Image.new("RGBA", sheet.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(ghost)
        for q, st in enumerate(m["states"]):
            if -200 < st["x"] < W + 200 and -200 < st["y"] < H + 200:
                gd.ellipse([st["x"] - 7, st["y"] - 7, st["x"] + 7, st["y"] + 7], fill=(255, 200, 40, 255))
        pts = [(s["x"], s["y"]) for s in m["states"]]
        gd.line(pts, fill=(255, 200, 40, 110), width=2)
        sheet.alpha_composite(ghost)
    sg.paste_with_shadow(sheet, spr, W / 2, H / 2)
    sheet.convert("RGB").save(os.path.join(out_dir, "motion_paths.png"))
    print("demo done", total)


def main():
    ap = argparse.ArgumentParser(description="Stop-motion 360-degree entry/exit for strips and cut-outs.")
    ap.add_argument("--demo", help="background image for a demo video + paths picture"); ap.add_argument("-o", "--out", default="motion_demo")
    ap.add_argument("--seed", type=int, default=5); ap.add_argument("--list-styles", action="store_true")
    a = ap.parse_args()
    if a.list_styles:
        for k, v in STYLES.items(): print(f"{k:8s} {v['desc']}")
        return
    if a.demo: demo(a.demo, a.out, a.seed)
    else: ap.print_help()


if __name__ == "__main__":
    main()
