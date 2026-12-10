"""AHMED LABS — Multi-System Studio Pipeline Orchestrator.

Discovers video systems automatically from `systems/*/system.json` (ignoring
`systems/_template/`), shares common audio/timestamp/staging/rendering tools,
and routes each `input/<topic>/` folder to the chosen system.

Usage:
    .venv\\Scripts\\python.exe pipeline.py --list-systems
    .venv\\Scripts\\python.exe pipeline.py input/my_topic
    .venv\\Scripts\\python.exe pipeline.py input/my_topic --system desk_reel --mode punchy --seed 7
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def resolve_python() -> str:
    for candidate in (
        ROOT / ".venv" / "Scripts" / "python.exe",
        ROOT / ".venv" / "bin" / "python",
    ):
        if candidate.is_file():
            return str(candidate)
    return sys.executable


PY = resolve_python()
GEN_TS = str(ROOT / "shared" / "generate_timestamps.py")
GEN_VOICE = str(ROOT / "shared" / "generate_voice.py")
SYSTEMS_DIR = ROOT / "systems"
ACTIVE_DIR = ROOT / "public" / "active"
OUT_DIR = ROOT / "out"
BUILD_DIR = ROOT / "build"


def discover_systems() -> dict[str, tuple[Path, dict]]:
    found: dict[str, tuple[Path, dict]] = {}
    if not SYSTEMS_DIR.is_dir():
        return found
    for folder in sorted(SYSTEMS_DIR.iterdir()):
        if not folder.is_dir() or folder.name.startswith("_"):
            continue
        manifest_path = folder / "system.json"
        if manifest_path.is_file():
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            name = manifest.get("name", folder.name)
            found[name] = (folder, manifest)
    return found


def run(cmd, cwd=ROOT):
    print(">>", " ".join(str(c) for c in cmd))
    subprocess.run([str(c) for c in cmd], cwd=str(cwd), check=True)


def latest_mtime(folder: Path) -> float:
    if not folder.exists():
        return 0.0
    mtimes = [p.stat().st_mtime for p in folder.rglob("*") if p.is_file()]
    return max(mtimes) if mtimes else 0.0


def ensure_bundle():
    ui_mtimes = [latest_mtime(ROOT / "src")]
    if SYSTEMS_DIR.is_dir():
        for ui_dir in SYSTEMS_DIR.glob("*/ui"):
            ui_mtimes.append(latest_mtime(ui_dir))
    cfg_mtime = (ROOT / "remotion.config.ts").stat().st_mtime if (ROOT / "remotion.config.ts").exists() else 0.0
    build_mtime = latest_mtime(BUILD_DIR)
    if not BUILD_DIR.exists() or max(*ui_mtimes, cfg_mtime) > build_mtime:
        print("Rebuilding Remotion bundle (UI updated)...")
        run(["npm.cmd" if sys.platform == "win32" else "npm", "run", "build"])
    else:
        print("Using cached Remotion bundle in build/ (fast render).")


def resolve_system_name(topic_dir: Path, cli_system: str | None) -> str:
    if cli_system:
        return cli_system
    system_txt = topic_dir / "system.txt"
    if system_txt.is_file():
        val = system_txt.read_text(encoding="utf-8").strip()
        if val:
            return val
    return "desk_reel"


def main() -> int:
    systems = discover_systems()

    ap = argparse.ArgumentParser(description="Build & render an AHMED LABS reel from input/<topic>/")
    ap.add_argument("topic_dir", nargs="?", type=Path, help="Path to topic folder (e.g. input/my_topic)")
    ap.add_argument("--list-systems", action="store_true", help="List available video systems in systems/ and exit")
    ap.add_argument("--system", default=None, help="Video system name (default: input/<topic>/system.txt or desk_reel)")
    ap.add_argument("--mode", default="punchy", choices=["calm", "punchy"])
    ap.add_argument("--shape", default=None, help="Optional story shape preset (story_spine, pas, etc.)")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--auto-voice", action="store_true", help="Synthesize edge-tts voice if narration.mp3 is missing")
    ap.add_argument("--skip-render", action="store_true", help="Compile assets and stage public/active/ without rendering MP4")
    args = ap.parse_args()

    if args.list_systems:
        if not systems:
            print("No systems found in systems/.")
            return 1
        print("Available AHMED LABS video systems:")
        for name, (folder, manifest) in systems.items():
            desc = manifest.get("description", "")
            comp = manifest.get("compositionId", "?")
            print(f"  - {name:14s} [{comp}] ({folder.relative_to(ROOT)}) — {desc}")
        return 0

    if not args.topic_dir:
        ap.error("topic_dir is required unless --list-systems is passed")

    topic_dir = args.topic_dir.resolve()
    if not topic_dir.is_dir():
        print(f"Error: Topic folder not found: {topic_dir}", file=sys.stderr)
        return 1

    sys_name = resolve_system_name(topic_dir, args.system)
    if sys_name not in systems:
        print(
            f"Error: Unknown system '{sys_name}'. Available: {', '.join(systems.keys())}",
            file=sys.stderr,
        )
        return 1

    sys_dir, manifest = systems[sys_name]
    builder_script = sys_dir / manifest["builder"]
    cutout_rel = manifest.get("cutout")
    cutout_script = (sys_dir / cutout_rel) if cutout_rel else None
    comp_id = manifest["compositionId"]
    width = str(manifest.get("width", 1080))
    height = str(manifest.get("height", 1920))

    topic_name = topic_dir.name
    gen_dir = topic_dir / "generated"
    gen_dir.mkdir(parents=True, exist_ok=True)

    mp3_path = topic_dir / "narration.mp3"
    script_path = topic_dir / "script.txt"
    words_path = gen_dir / "narration.words.json"
    script_beats_path = topic_dir / "script_beats.json"
    beats_path = topic_dir / "beats.json"

    # 1. Shared Audio & Word Timestamps
    if not mp3_path.exists():
        if args.auto_voice and script_path.exists():
            run([PY, GEN_VOICE, "--text-file", script_path, "--audio", mp3_path, "--words", words_path])
        else:
            print(
                f"Error: {mp3_path} not found.\n"
                "Drop your recorded narration.mp3 in the topic folder, or pass --auto-voice with script.txt.",
                file=sys.stderr,
            )
            return 1
    elif not words_path.exists():
        run([PY, GEN_TS, "--audio", mp3_path, "--output", words_path])

    # 2. Optional System Cutout Processor (e.g., printcut.py for desk_reel)
    images_dir = topic_dir / "images"
    cutouts_dir = gen_dir / "cutouts"
    if cutout_script and cutout_script.is_file() and images_dir.is_dir():
        imgs = [p for p in images_dir.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}]
        if imgs:
            cutouts_dir.mkdir(parents=True, exist_ok=True)
            for img in imgs:
                run([PY, cutout_script, img, "--mode", "auto", "--grade", "none", "--no-preview", "-o", cutouts_dir])

    # 3. Require creative script_beats.json or beats.json
    active_beats = script_beats_path if script_beats_path.is_file() else beats_path
    if not active_beats.is_file():
        print(
            f"Ready for creative beats: {beats_path} does not exist yet.\n"
            "Craft script_beats.json or beats.json from script.txt and re-run pipeline.py.",
            file=sys.stderr,
        )
        return 1

    # 4. System Builder (story_plan.py for script_beats/dict with mascot/visuals; build_reel.py for legacy list)
    beats_data = json.loads(active_beats.read_text(encoding="utf-8"))
    story_planner = sys_dir / "engine" / "story_plan.py"
    if isinstance(beats_data, dict) and story_planner.is_file():
        desk_override = topic_dir / "desk.png"
        run([
            PY,
            story_planner,
            "--script",
            active_beats,
            "--words",
            words_path,
            "--out-dir",
            gen_dir,
            "--rel-prefix",
            "active",
            "--preview",
            gen_dir / "preview",
            "--mode",
            args.mode,
            "--seed",
            str(args.seed),
            *(["--desk", desk_override] if desk_override.is_file() else []),
        ])
    else:
        run([
            PY,
            builder_script,
            "--beats",
            active_beats,
            "--words",
            words_path,
            "--out-dir",
            gen_dir,
            "--rel-prefix",
            "active",
            "--mode",
            args.mode,
            "--seed",
            str(args.seed),
            *(["--shape", args.shape] if args.shape else []),
        ])

    # 5. Stage ONLY this topic into public/active/
    if ACTIVE_DIR.exists():
        shutil.rmtree(ACTIVE_DIR)
    ACTIVE_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(mp3_path, ACTIVE_DIR / "narration.mp3")
    shutil.copy2(words_path, ACTIVE_DIR / "narration.words.json")
    for jf in ("motion_plan.json", "captions.json", "hook.json", "camera.json", "sfx.json"):
        if (gen_dir / jf).is_file():
            shutil.copy2(gen_dir / jf, ACTIVE_DIR / jf)
    for sd in ("strips", "strips_auto"):
        if (gen_dir / sd).is_dir():
            shutil.copytree(gen_dir / sd, ACTIVE_DIR / sd)
    if cutouts_dir.is_dir():
        shutil.copytree(cutouts_dir, ACTIVE_DIR / "cutouts")

    if args.skip_render:
        print(f"Staged topic '{topic_name}' (system='{sys_name}') into {ACTIVE_DIR} (--skip-render).")
        return 0

    # 6. Smart bundle + render -> out/<topic>.mp4
    ensure_bundle()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_mp4 = OUT_DIR / f"{topic_name}.mp4"
    run([
        "npx.cmd" if sys.platform == "win32" else "npx",
        "remotion",
        "render",
        str(BUILD_DIR),
        comp_id,
        str(out_mp4),
        f"--width={width}",
        f"--height={height}",
    ])
    print(f"Rendered final reel ({sys_name}): {out_mp4}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
