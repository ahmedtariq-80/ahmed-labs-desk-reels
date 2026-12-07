You are working in my Remotion project (ahmed-labs-desk-reels). Update 1 (story_engine, story_plan, Captions, DeskReel) is already applied
on branch `story-engine`; some files live in my own folder layout (e.g. `systems/desk_reel/engine/`, `systems/desk_reel/ui/`).
I added `_incoming/desk_reels_update2/`. Apply it to the matching places in MY layout. Read `UPDATE2.md` first.

STEP 1. Map and copy (keep my folder layout, do not move my existing files):
- story_engine.py, story_plan.py, make_sfx.py, make_fx.py -> where my existing story_engine.py / story_plan.py live
- src/components/CameraFx.tsx, Sfx.tsx, Captions.tsx, src/compositions/DeskReel.tsx, src/utils/useJson.ts -> same relative src paths
- public/assets/script_beats.json -> only if I have not edited mine; otherwise merge only the new "visual" fields
For DeskReel.tsx: diff against my current one and MERGE. The new parts are: imports of CameraFx/Sfx/useJson, the camera block (punch + drift + exposure),
<Sfx />, <Vignette />, <Grain frame={frame} />. Keep everything else of mine.

STEP 2. Fix paths created by the move. These scripts compute the project root from their own location:
make_sfx.py must write to <project>/public/assets/sfx, make_fx.py to <project>/public/assets/fx, story_plan.py must find slipgen, motion, visuals,
fonts and public/assets. Change the `parents[N]` depth if the files sit deeper than tools/printcut/. Show me the resolved paths.

STEP 3. Install: `pip install cairosvg scipy` and `npm i`. Then run in this order and paste the real output:
`python <path>/make_sfx.py`, `python <path>/make_fx.py`, `python <path>/story_plan.py`. Expected last planner line: `problems: none`.

STEP 4. Verify, with real output:
- `npx tsc --noEmit` and `npx eslint src` pass.
- Planner with `--seed 7` twice gives identical checksums for motion_plan.json, camera.json, sfx.json, captions.json.
- Planner with seeds 12, 21, 33 says `problems: none`.
- public/assets/sfx has 9 .wav files; public/assets/fx has 6 grain png files.

STEP 5. Render real stills and LOOK at them (24 fps, frame = seconds x 24): frames 36, 120, 230, 470, 740:
`npx remotion still src/index.ts DeskReel out/f_120.png --frame=120`
Check: strips are large, a printed picture sits in free space on beats that have `visual`, hook is two lines, nothing is cut off at the frame edge,
slight grain and vignette visible. Then render the full video to out/test2.mp4.

RULES: do not add features I did not ask for; keep Short Stack for captions and hook; fix only real bugs you can show with output or a screenshot
and list each one; if a command fails, report the exact error and what you tried; one git commit per step on branch `story-engine`.

REPORT: files changed, real command outputs, anything that differed from UPDATE2.md, and what I should check by ear (the sound effects are synthesised and unheard).
