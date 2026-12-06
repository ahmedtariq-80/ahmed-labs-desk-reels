# AHMED LABS — Multi-System Video Studio

A modular, credit-free **Remotion + Python** video automation studio.  
Common infrastructure (`input/`, `out/`, `shared/`, Remotion core) stays at the root, while each video style lives cleanly inside its own folder under `systems/<name>/`.

---

## Folder Structure

```text
├── input/                 # Per-topic folders (script.txt, narration.mp3, images/, beats.json)
│   └── _template/         # Copy this to start a new video topic
├── out/                   # Final rendered MP4s (git-ignored)
├── shared/                # Common voiceover (edge-tts) & Whisper timestamp tools
├── src/                   # Common Remotion Root, Badges, and timestamp hooks
├── systems/               # Self-contained video style engines
│   ├── desk_reel/         # System 1: Top-down stop-motion desk explainer
│   └── _template/         # Copy this to create System 2 (e.g. cartoon_reel)
├── .agents/skills/        # AI agent skill instructions per system
├── pipeline.py            # Main CLI orchestrator (auto-discovers systems/*/system.json)
└── requirements.txt       # Python dependencies
```

---

## Quickstart (After Cloning)

### Prerequisites
* **Node.js** `20.19+` / `22.13+` / `24+`
* **Python** `3.11+` or `3.12+`
* **FFmpeg** installed and available on your `PATH`

### 1. Install Node & Python Dependencies
```powershell
npm install
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```
*(On macOS/Linux, activate with `source .venv/bin/activate`.)*

### 2. List Available Video Systems
```powershell
python pipeline.py --list-systems
```

### 3. Create & Render a Video
1. Copy `input/_template/` to `input/my_topic/`.
2. Add `script.txt` (and optionally your own `narration.mp3` + images in `images/`).
3. Add `beats.json` (or ask your AI assistant using the `ahmed-labs-desk-reels` skill to generate `beats.json` from `script.txt`).
4. Run the pipeline:

```powershell
# Using your own narration.mp3:
python pipeline.py input/my_topic

# Or auto-generating free neural voiceover from script.txt:
python pipeline.py input/my_topic --auto-voice
```

The final video is rendered to `out/my_topic.mp4`.

### Live Studio Preview
Stage a topic without rendering MP4, then open Remotion Studio:
```powershell
python pipeline.py input/my_topic --skip-render
npm run dev
```

---

## Adding a New Video System
1. Copy `systems/_template/` to `systems/<your_system>/`.
2. Update `systems/<your_system>/system.json` (`name`, `compositionId`, `builder`).
3. Add your Python builder in `engine/` and Remotion component in `ui/`, then register `compositionId` in `src/Root.tsx`.
4. Add an AI skill under `.agents/skills/<your-skill>/SKILL.md`.

---

## Notes on `OpenMontage/`
`OpenMontage/` is intentionally excluded via `.gitignore` because it is an independent external repository (`https://github.com/OpenMontageInc/OpenMontage.git`). The core `desk_reel` studio works standalone without it; anyone who wants OpenMontage separately can clone it directly from its own repo.
