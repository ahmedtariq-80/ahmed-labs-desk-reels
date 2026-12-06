"""Unified AHMED LABS Desk Reel compiler.

Connects:
  1. `story_engine.py` (arrangements, rhythm rules, S/M/L/XL caption harmony)
  2. `slipgen.py` (hand-lettered marker strips)
  3. `motion.py` (360-degree stop-motion arrivals + clear_sweep exits)

Outputs `<out_dir>/motion_plan.json` ready for Remotion `DeskReel.tsx`.
"""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import motion as mp  # noqa: E402
import slipgen as sg  # noqa: E402
import story_engine as se  # noqa: E402

FRAME_WH = (1080, 1920)
CAPTION_RECT = (220, 1250, 860, 1420)


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return s or "strip"


def load_words(words_path: Path):
    raw = json.loads(words_path.read_text(encoding="utf-8"))
    if isinstance(raw, list):
        return raw
    words = []
    for seg in raw.get("segments", []):
        words.extend(seg.get("words", []))
    return words or raw.get("words", [])


def compile_reel(
    beats_path: Path,
    words_path: Path,
    out_dir: Path,
    shape: str = None,
    mode: str = "punchy",
    seed: int = 7,
    rel_prefix: str = "assets/custom",
):
    beats = json.loads(beats_path.read_text(encoding="utf-8"))
    words = load_words(words_path)

    tl = se.build_timeline(beats, words, seed=seed, shape=shape, mode=mode)
    harmony_probs = se.check_harmony(tl)
    if harmony_probs:
        print("Harmony warnings:")
        for p in harmony_probs:
            print("  -", p)

    strips_dir = out_dir / "strips"
    strips_dir.mkdir(parents=True, exist_ok=True)

    recent_angles = []
    compiled_items = []
    styles_cycle = ["slide", "toss", "drag", "shuffle", "flick"]

    for bi, beat in enumerate(tl["beats"]):
        next_t = tl["beats"][bi + 1]["t_start"] if bi + 1 < len(tl["beats"]) else None
        exit_sec = round(next_t - 0.35, 3) if next_t is not None else None

        beat_entries = []
        sweep_inputs = []

        for si, s in enumerate(beat["strips"]):
            is_arrow = s["kind"] == "arrow"
            item_seed = seed * 100 + bi * 20 + si
            ink = s.get("ink", "black")
            if ink == "teal":
                ink = "green"

            img = sg.strip(
                "" if is_arrow else s["text"].upper(),
                ink=ink,
                cap=56,
                seed=item_seed,
                arrow=is_arrow,
            )
            fname = f"b{bi}_{si}_{'arrow' if is_arrow else slugify(s['text'])}.png"
            img_path = strips_dir / fname
            img.save(img_path, "PNG")

            target_h = int(round(90 * s.get("scale", 1.0)))
            w_scaled = int(round(img.width * (target_h / img.height)))
            size = (w_scaled, target_h)
            style = "flick" if is_arrow else styles_cycle[(bi + si) % len(styles_cycle)]

            entry = mp.pick_entry(
                final_xy=(s["x"], s["y"]),
                size=size,
                frame_wh=FRAME_WH,
                seed=item_seed,
                style=style,
                avoid_rects=[CAPTION_RECT],
                min_sep=45,
                recent=recent_angles,
                final_rot=s.get("rot", 0.0),
            )
            recent_angles.append(entry["angle"])
            beat_entries.append((f"b{bi}_s{si}", f"{rel_prefix}/strips/{fname}", size, s["land"], entry))
            sweep_inputs.append((s["x"], s["y"], s.get("rot", 0.0), size))

        exits = (
            mp.clear_sweep(
                sweep_inputs,
                angle=195 if bi % 2 == 0 else 15,
                stagger=1,
                frame_wh=FRAME_WH,
                seed=seed + bi,
            )
            if exit_sec is not None
            else [None] * len(beat_entries)
        )

        for (item_id, rel_src, size, start_sec, entry), ex in zip(beat_entries, exits):
            compiled_items.append(
                {
                    "id": item_id,
                    "src": rel_src,
                    "width": size[0],
                    "height": size[1],
                    "startSec": start_sec,
                    "exitSec": exit_sec,
                    "entry": {
                        "style": entry["style"],
                        "angle": round(entry["angle"], 2),
                        "states": [
                            {
                                "x": round(st["x"], 2),
                                "y": round(st["y"], 2),
                                "rot": round(st["rot"], 2),
                                "scale": round(st["scale"], 4),
                                "lift": round(st["lift"], 4),
                            }
                            for st in entry["states"]
                        ],
                    },
                    "exit": (
                        {
                            "angle": round(ex["angle"], 2),
                            "states": [
                                {
                                    "x": round(st["x"], 2),
                                    "y": round(st["y"], 2),
                                    "rot": round(st["rot"], 2),
                                    "scale": round(st["scale"], 4),
                                    "lift": round(st["lift"], 4),
                                    "hidden": bool(st.get("hidden", False)),
                                }
                                for st in ex["states"]
                            ],
                        }
                        if ex is not None
                        else None
                    ),
                }
            )

    out_plan = out_dir / "motion_plan.json"
    out_plan.write_text(
        json.dumps(
            {
                "fpsObj": mp.FPS_OBJ,
                "frameWidth": FRAME_WH[0],
                "frameHeight": FRAME_WH[1],
                "items": compiled_items,
                "captions": tl["captions"],
                "beats": [
                    {
                        "index": b["index"],
                        "role": b["role"],
                        "arrangement": b["arrangement"],
                        "t_start": b["t_start"],
                        "caption_zone": b["caption_zone"],
                    }
                    for b in tl["beats"]
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Compiled {len(compiled_items)} items + {len(tl['captions'])} captions -> {out_plan}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Compile story beats + words into a Remotion motion_plan.json")
    ap.add_argument("--beats", type=Path, required=True)
    ap.add_argument("--words", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--rel-prefix", default="assets/custom", help="Path relative to public/ for generated strips")
    ap.add_argument("--shape", default=None)
    ap.add_argument("--mode", default="punchy", choices=["calm", "punchy"])
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()

    compile_reel(args.beats, args.words, args.out_dir, args.shape, args.mode, args.seed, args.rel_prefix)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
