"""Generate printed cutouts and `public/assets/smith/motion_plan.json` for SmithChartReel."""

import json
import subprocess
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import motion as mp  # noqa: E402
import slipgen as sg  # noqa: E402

PY = str(ROOT / ".venv" / "Scripts" / "python.exe")
PRINTCUT = str(Path(__file__).resolve().parent / "printcut.py")

SMITH_DIR = ROOT / "public" / "assets" / "smith"
CUTOUTS_DIR = SMITH_DIR / "cutouts"
CUTOUTS_DIR.mkdir(parents=True, exist_ok=True)

SMITH_SRC = Path(r"C:\Users\ahmed\.gemini\antigravity\brain\8cde5e99-651b-49bb-bd71-212de8697d6d\smith_chart_illustration_1796148638293.jpg")
ANTENNA_SRC = Path(r"C:\Users\ahmed\.gemini\antigravity\brain\8cde5e99-651b-49bb-bd71-212de8697d6d\rf_antenna_final_1796148683148.jpg")

FRAME_WH = (1080, 1920)
CAPTION_RECT = (220, 1460, 860, 1610)
SAFE_BOUNDS = (40, 340, 1040, 1420)


def make_transparent_from_white(src: Path, dst: Path):
    """Turn pure white outer background transparent so printcut --mode contour follows the shape."""
    im = Image.open(src).convert("RGBA")
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if r > 240 and g > 240 and b > 240:
                px[x, y] = (r, g, b, 0)
    im.save(dst, "PNG")


def prepare_cutouts():
    tmp_smith = CUTOUTS_DIR / "_smith_alpha.png"
    tmp_ant = CUTOUTS_DIR / "_antenna_alpha.png"
    make_transparent_from_white(SMITH_SRC, tmp_smith)
    make_transparent_from_white(ANTENNA_SRC, tmp_ant)

    subprocess.run(
        [PY, PRINTCUT, str(tmp_smith), "--mode", "contour", "--margin", "14", "--width", "380", "--grade", "none", "--no-preview", "-o", str(CUTOUTS_DIR)],
        check=True,
    )
    subprocess.run(
        [PY, PRINTCUT, str(tmp_ant), "--mode", "contour", "--margin", "14", "--width", "300", "--grade", "none", "--no-preview", "-o", str(CUTOUTS_DIR)],
        check=True,
    )
    # Rename outputs cleanly
    (CUTOUTS_DIR / "_smith_alpha_cut.png").replace(CUTOUTS_DIR / "smith_chart_cut.png")
    (CUTOUTS_DIR / "_antenna_alpha_cut.png").replace(CUTOUTS_DIR / "antenna_cut.png")
    tmp_smith.unlink(missing_ok=True)
    tmp_ant.unlink(missing_ok=True)


def scaled_size(rel_path: str, target_h: int = None, target_w: int = None):
    with Image.open(ROOT / "public" / rel_path) as im:
        w, h = im.size
    if target_h is not None:
        return (int(round(w * (target_h / h))), target_h)
    if target_w is not None:
        return (target_w, int(round(h * (target_w / w))))
    return (w, h)


def build_plan():
    # Act 1 (0.10s .. 3.15s): Smith Chart cutout + WHY?
    act1_specs = [
        ("smith_cutout", "assets/smith/cutouts/smith_chart_cut.png", (420, 900), scaled_size("assets/smith/cutouts/smith_chart_cut.png", target_w=380), 0.30, "toss", 401, -1.8),
        ("hook_why", "assets/smith/strips/why.png", (760, 900), scaled_size("assets/smith/strips/why.png", target_h=92), 2.55, "flick", 402, 1.5),
    ]

    # Act 2 (3.38s .. 14.10s): RF problem & Smith Chart comparison
    act2_specs = [
        ("high_freq", "assets/smith/strips/high_freq.png", (330, 480), scaled_size("assets/smith/strips/high_freq.png", target_h=80), 3.55, "slide", 501, -0.9),
        ("complex_math", "assets/smith/strips/complex_math.png", (740, 480), scaled_size("assets/smith/strips/complex_math.png", target_h=80), 4.55, "slide", 502, 0.8),
        ("reflections", "assets/smith/strips/reflections.png", (350, 590), scaled_size("assets/smith/strips/reflections.png", target_h=78), 5.75, "toss", 503, -0.7),
        ("power_loss", "assets/smith/strips/power_loss.png", (710, 590), scaled_size("assets/smith/strips/power_loss.png", target_h=78), 6.50, "toss", 504, 0.9),
        # Left column
        ("raw_eq", "assets/smith/strips/raw_eq.png", (255, 780), scaled_size("assets/smith/strips/raw_eq.png", target_h=78), 7.65, "drag", 505, -0.8),
        ("hard_to_see", "assets/smith/strips/hard_to_see.png", (255, 890), scaled_size("assets/smith/strips/hard_to_see.png", target_h=78), 8.65, "shuffle", 506, 1.0),
        ("slow_tuning", "assets/smith/strips/slow_tuning.png", (255, 1000), scaled_size("assets/smith/strips/slow_tuning.png", target_h=78), 9.80, "slide", 507, -0.6),
        # Center arrow
        ("arrow_blue", "assets/smith/strips/arrow_blue.png", (520, 890), scaled_size("assets/smith/strips/arrow_blue.png", target_h=76), 11.00, "flick", 508, -0.5),
        # Right column
        ("smith_chart", "assets/smith/strips/smith_chart.png", (800, 780), scaled_size("assets/smith/strips/smith_chart.png", target_h=78), 11.25, "slide", 509, 0.7),
        ("match_z", "assets/smith/strips/match_z.png", (800, 890), scaled_size("assets/smith/strips/match_z.png", target_h=74), 11.90, "drag", 510, -0.9),
        ("zero_refl", "assets/smith/strips/zero_refl.png", (800, 1000), scaled_size("assets/smith/strips/zero_refl.png", target_h=74), 13.08, "slide", 511, 0.8),
    ]

    # Act 3 (14.46s .. 21.30s): 3-step engineering takeaway + antenna cutout
    act3_specs = [
        ("step_1", "assets/smith/strips/step_1.png", (540, 460), scaled_size("assets/smith/strips/step_1.png", target_h=82), 14.45, "slide", 601, -0.8),
        ("step_2", "assets/smith/strips/step_2.png", (540, 565), scaled_size("assets/smith/strips/step_2.png", target_h=82), 16.15, "shuffle", 602, 0.9),
        ("step_3", "assets/smith/strips/step_3.png", (540, 670), scaled_size("assets/smith/strips/step_3.png", target_h=82), 17.60, "drag", 603, -0.7),
        ("antenna_cutout", "assets/smith/cutouts/antenna_cut.png", (540, 930), scaled_size("assets/smith/cutouts/antenna_cut.png", target_w=270), 18.00, "toss", 604, 1.2),
        ("no_guessing", "assets/smith/strips/no_guessing.png", (335, 1185), scaled_size("assets/smith/strips/no_guessing.png", target_h=80), 18.85, "flick", 605, -1.0),
        ("5g_radar", "assets/smith/strips/5g_radar.png", (735, 1185), scaled_size("assets/smith/strips/5g_radar.png", target_h=80), 19.65, "toss", 606, 0.9),
    ]

    for act_name, specs in [("Act 1", act1_specs), ("Act 2", act2_specs), ("Act 3", act3_specs)]:
        placements = [(Image.new("RGBA", size), cx, cy, item_id) for (item_id, _src, (cx, cy), size, *_rest) in specs]
        ok, report = sg.check_layout(placements, bounds=SAFE_BOUNDS, min_gap=6)
        print(f"{act_name} layout:", "layout ok" if ok else f"PROBLEMS: {report}")
        if not ok:
            raise RuntimeError(f"{act_name} failed check_layout: {report}")

    recent_angles = []
    all_items = []

    def compile_act(specs, exit_sec=None, sweep_angle=None, sweep_seed=99):
        act_entries = []
        sweep_inputs = []
        for (item_id, src, final_xy, size, start_sec, style, seed, final_rot) in specs:
            entry = mp.pick_entry(
                final_xy=final_xy,
                size=size,
                frame_wh=FRAME_WH,
                seed=seed,
                style=style,
                avoid_rects=[CAPTION_RECT],
                min_sep=45,
                recent=recent_angles,
                final_rot=final_rot,
            )
            recent_angles.append(entry["angle"])
            act_entries.append((item_id, src, size, start_sec, entry))
            sweep_inputs.append((final_xy[0], final_xy[1], final_rot, size))

        exits = (
            mp.clear_sweep(sweep_inputs, angle=sweep_angle, stagger=1, frame_wh=FRAME_WH, seed=sweep_seed)
            if exit_sec is not None
            else [None] * len(specs)
        )

        for (item_id, src, size, start_sec, entry), ex in zip(act_entries, exits):
            all_items.append(
                {
                    "id": item_id,
                    "src": src,
                    "width": size[0],
                    "height": size[1],
                    "startSec": start_sec,
                    "exitSec": exit_sec,
                    "entry": {
                        "style": entry["style"],
                        "angle": round(entry["angle"], 2),
                        "states": [
                            {
                                "x": round(s["x"], 2),
                                "y": round(s["y"], 2),
                                "rot": round(s["rot"], 2),
                                "scale": round(s["scale"], 4),
                                "lift": round(s["lift"], 4),
                            }
                            for s in entry["states"]
                        ],
                    },
                    "exit": (
                        {
                            "angle": round(ex["angle"], 2),
                            "states": [
                                {
                                    "x": round(s["x"], 2),
                                    "y": round(s["y"], 2),
                                    "rot": round(s["rot"], 2),
                                    "scale": round(s["scale"], 4),
                                    "lift": round(s["lift"], 4),
                                    "hidden": bool(s.get("hidden", False)),
                                }
                                for s in ex["states"]
                            ],
                        }
                        if ex is not None
                        else None
                    ),
                }
            )

    compile_act(act1_specs, exit_sec=3.05, sweep_angle=195, sweep_seed=701)
    compile_act(act2_specs, exit_sec=14.05, sweep_angle=15, sweep_seed=702)
    compile_act(act3_specs, exit_sec=None)

    out_path = SMITH_DIR / "motion_plan.json"
    out_path.write_text(
        json.dumps(
            {
                "fpsObj": mp.FPS_OBJ,
                "frameWidth": FRAME_WH[0],
                "frameHeight": FRAME_WH[1],
                "items": all_items,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Wrote {len(all_items)} items to {out_path}")


if __name__ == "__main__":
    prepare_cutouts()
    build_plan()
