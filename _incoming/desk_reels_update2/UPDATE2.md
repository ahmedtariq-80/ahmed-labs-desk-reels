# Update 2: more engaging visuals, camera and sound

Proof: `previews/before_after.png` (your test render vs the new engine at the same moment) and
`previews/real_render_stills.png` (real Remotion frames, not mock-ups).

## What changed
| Problem in the test video | Fix |
|---|---|
| Small strips on a mostly empty mat | Strips scale with how many items a beat has (1-2 items: 1.8x ... 8+ items: 1.0x) |
| Only ONE picture in the whole video | `"visual": ["button"]` on a beat drops a printed Lucide icon cut-out into the biggest free spot (checked against overlaps) |
| Static, clean, digital look | Handheld drift (~8 px), tiny rotation, ~0.6% exposure wobble, film grain, soft vignette |
| Every beat felt the same | Camera pushes in slowly on every beat; claim / twist / resolution beats punch in hard (zoom is capped so no strip is cropped) |
| Hook just appeared | Small line fades in, big lines slam in from 1.25x |
| Silent apart from voice | Paper sounds: whoosh when a strip starts moving, slap when it lands, tick (arrow), pop (?), sweep (desk clear) |

## New files
- `tools/printcut/make_sfx.py` -> `public/assets/sfx/*.wav` (synthesised, no licences)
- `tools/printcut/make_fx.py`  -> `public/assets/fx/grain_0..5.png`
- `src/components/CameraFx.tsx`, `src/components/Sfx.tsx`
- Changed: `story_plan.py`, `story_engine.py`, `Captions.tsx`, `DeskReel.tsx`, `script_beats.json`

## Setup (once)
```
pip install cairosvg scipy        # needed for the icon pictures (first run downloads Lucide, ~5 MB)
python tools/printcut/make_sfx.py
python tools/printcut/make_fx.py
python tools/printcut/story_plan.py     # writes motion_plan, captions, hook, camera.json, sfx.json
```

## Script fields added (per beat)
- `"visual": ["button"]`: icon keywords. Optional: `"visual_size": 300`, `"visual_ink": "teal"`, `"visual_at": "word"`.
- `"size": 1.4`: force the strip size multiplier for that beat.
- Pictures need room: if the planner says "no free room", use fewer/shorter items or a smaller `visual_size`.

## Verified vs NOT verified
Verified: planner passes `check_layout` on 6 seeds, same seed gives identical plan/camera/sfx/captions, `tsc` and `eslint` pass,
and real frames were rendered with Remotion (headless Chromium) and inspected.
NOT verified: how the synthesised sounds actually SOUND (judge by ear; edit numbers in make_sfx.py), a full-length
`remotion render`, audio levels against your voiceover (sfx volumes are 0.28-0.55; lower them in the planner if they fight the voice).
