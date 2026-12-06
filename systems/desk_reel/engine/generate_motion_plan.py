"""Generate `public/assets/motion_plan.json` using `motion.py` and `slipgen.py`.

Computes 360-degree stop-motion arrivals (slide, toss, flick, drag, shuffle),
`clear_sweep` desk exits between acts, and verifies zero overlaps via `check_layout`.
"""

import json
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import motion as mp  # noqa: E402
import slipgen as sg  # noqa: E402

FRAME_WH = (1080, 1920)
CAPTION_RECT = (220, 1460, 860, 1610)
SAFE_BOUNDS = (40, 340, 1040, 1420)  # Inside green cutting mat, above bottom 25%


def scaled_size(rel_path: str, target_h: int = None, target_w: int = None):
    with Image.open(ROOT / "public" / rel_path) as im:
        w, h = im.size
    if target_h is not None:
        return (int(round(w * (target_h / h))), target_h)
    if target_w is not None:
        return (target_w, int(round(h * (target_w / w))))
    return (w, h)


def build_plan():
    # Define items per act: (id, rel_src, final_xy, size, start_sec, style, seed, final_rot)
    # Act 1 (0.0s .. 4.75s): Hook phone cutout + WHY? strip
    act1_specs = [
        ("phone_cutout", "assets/cutouts_graded/phone_cutout_cut.png", (430, 880), scaled_size("assets/cutouts_graded/phone_cutout_cut.png", target_w=270), 0.25, "toss", 101, -2.1),
        ("hook_why", "assets/strips/why.png", (710, 880), scaled_size("assets/strips/why.png", target_h=92), 3.98, "flick", 102, 1.4),
    ]

    # Act 2 (5.0s .. 22.3s): Top promise/attributes + 2-column comparison + blue arrow
    act2_specs = [
        ("one_promise", "assets/strips/one_promise.png", (330, 490), scaled_size("assets/strips/one_promise.png", target_h=82), 6.38, "slide", 201, -1.0),
        ("your_numbers", "assets/strips/your_numbers.png", (720, 490), scaled_size("assets/strips/your_numbers.png", target_h=82), 7.54, "slide", 202, 0.9),
        ("clear", "assets/strips/clear.png", (345, 600), scaled_size("assets/strips/clear.png", target_h=78), 10.12, "toss", 203, -0.8),
        ("calm", "assets/strips/calm.png", (535, 600), scaled_size("assets/strips/calm.png", target_h=78), 10.92, "slide", 204, 0.7),
        ("nice", "assets/strips/nice.png", (705, 600), scaled_size("assets/strips/nice.png", target_h=78), 11.62, "toss", 205, -1.1),
        # Left column (x ≈ 265)
        ("button", "assets/strips/button.png", (265, 790), scaled_size("assets/strips/button.png", target_h=80), 12.58, "drag", 206, -0.9),
        ("learn_more", "assets/strips/learn_more.png", (265, 900), scaled_size("assets/strips/learn_more.png", target_h=80), 13.48, "shuffle", 207, 1.1),
        ("zero_dir", "assets/strips/zero_dir.png", (265, 1010), scaled_size("assets/strips/zero_dir.png", target_h=80), 16.18, "slide", 208, -0.7),
        # Center arrow
        ("arrow_blue", "assets/strips/arrow_blue.png", (520, 900), scaled_size("assets/strips/arrow_blue.png", target_h=78), 17.50, "flick", 209, -0.5),
        # Right column (x ≈ 795)
        ("swap_to", "assets/strips/swap_to.png", (795, 790), scaled_size("assets/strips/swap_to.png", target_h=80), 17.65, "slide", 210, 0.8),
        ("see_what_to_ask", "assets/strips/see_what_to_ask.png", (795, 900), scaled_size("assets/strips/see_what_to_ask.png", target_h=74), 18.30, "drag", 211, -0.9),
        ("clear_next", "assets/strips/clear_next.png", (795, 1010), scaled_size("assets/strips/clear_next.png", target_h=80), 20.50, "slide", 212, 1.0),
    ]

    # Act 3 (22.72s .. 31.9s): 3-step formula + printed target + action strips
    act3_specs = [
        ("step_1", "assets/strips/step_1.png", (540, 470), scaled_size("assets/strips/step_1.png", target_h=82), 22.72, "slide", 301, -0.8),
        ("step_2", "assets/strips/step_2.png", (540, 575), scaled_size("assets/strips/step_2.png", target_h=82), 23.74, "shuffle", 302, 0.9),
        ("step_3", "assets/strips/step_3.png", (540, 680), scaled_size("assets/strips/step_3.png", target_h=82), 24.74, "drag", 303, -0.7),
        ("target_cutout", "assets/cutouts_graded/target_cutout_cut.png", (540, 930), scaled_size("assets/cutouts_graded/target_cutout_cut.png", target_w=275), 25.10, "toss", 304, 1.5),
        ("save_that", "assets/strips/save_that.png", (245, 1185), scaled_size("assets/strips/save_that.png", target_h=80), 26.56, "flick", 305, -1.1),
        ("try_next_ad", "assets/strips/try_next_ad.png", (555, 1185), scaled_size("assets/strips/try_next_ad.png", target_h=80), 27.32, "slide", 306, 0.8),
        ("send_it", "assets/strips/send_it.png", (845, 1185), scaled_size("assets/strips/send_it.png", target_h=80), 29.90, "toss", 307, -0.9),
    ]

    # Verify layout bounds & non-overlap per act using slipgen.check_layout
    for act_name, specs in [("Act 1", act1_specs), ("Act 2", act2_specs), ("Act 3", act3_specs)]:
        placements = []
        for idx, (item_id, _src, (cx, cy), (w, h), _start, _style, _seed, _rot) in enumerate(specs):
            dummy = Image.new("RGBA", (w, h))
            placements.append((dummy, cx, cy, f"{item_id}"))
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

    compile_act(act1_specs, exit_sec=4.55, sweep_angle=195, sweep_seed=501)
    compile_act(act2_specs, exit_sec=22.15, sweep_angle=15, sweep_seed=502)
    compile_act(act3_specs, exit_sec=None)

    out_path = ROOT / "public" / "assets" / "motion_plan.json"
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
    build_plan()
