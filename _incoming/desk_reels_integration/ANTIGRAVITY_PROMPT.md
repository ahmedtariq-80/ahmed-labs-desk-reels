You are working in my Remotion project `ahmed-labs-desk-reels` (Remotion 4 + Python tools in `tools/printcut`).
I added a folder `_incoming/desk_reels_integration/` to the project root. It holds a tested update. Apply it as described. Do not redesign anything.

GOAL
Replace the hand-typed motion plan and the fixed caption with a script-driven planner (`story_plan.py` + `story_engine.py`) and data-driven captions + hook in Remotion.

STEP 1. Read `_incoming/desk_reels_integration/INTEGRATION.md` fully before touching anything.

STEP 2. Copy these files to the SAME relative paths in the project:
- tools/printcut/story_engine.py
- tools/printcut/story_plan.py
- src/components/Captions.tsx
- src/utils/useJson.ts
- public/fonts/ShortStack-Regular.ttf
- public/assets/script_beats.json
- src/compositions/DeskReel.tsx  (see the rule below)
- examples/kids_vs_adults/  (reference example only)
Do NOT modify: generate_motion_plan.py, slipgen.py, motion.py, printcut.py, anything in public/assets/strips or cutouts, narration.mp3, narration.words.json, desk.png.
DeskReel.tsx rule: diff the incoming file against my current one first. The ONLY intended changes are: remove the hardcoded hook block and the fixed caption block, import and use <HookTitle tSec={tSec}/> and <Captions tSec={tSec}/>, and remove the useTimestamps usage. If I changed anything else, keep my changes and merge.

STEP 3. Install dependencies if missing: `pip install -r tools/printcut/requirements.txt` and `npm i`. Use whichever of `python` / `py` works on this machine.

STEP 4. Run `python tools/printcut/story_plan.py`. Expected last line: `problems: none`.
It writes public/assets/motion_plan.json, captions.json, hook.json, strips_auto/*.png and story_preview/storyboard.png.
(Do NOT copy the incoming motion_plan.json / captions.json / hook.json. Generate them here so the strip PNGs exist.)

STEP 5. Verify, and paste the real output:
- `npx tsc --noEmit` and `npx eslint src` must pass.
- Run the planner twice with `--seed 7` and compare checksums of motion_plan.json and captions.json: they must be identical.
- Run `--seed 12` and `--seed 21`: both must say `problems: none`.

STEP 6. Open story_preview/storyboard.png and check: every script line is present, nothing overlaps, nothing sits in the bottom 25% of the frame, the phone cut-out does not touch the hook text.

STEP 7. Render stills at 1s, 4s, 7s, 13s, 24s (24 fps, so frame = seconds x 24):
`npx remotion still src/index.ts DeskReel out/frame_96.png --frame=96` (repeat for each frame). Look at them. Check: captions are Short Stack at about y=1330, the keyword sits on a paper pill, the hook is two lines (small over big).

STEP 8. Render the full video to out/test.mp4.

RULES
- Do not add features I did not ask for. Do not change the brand fonts (Short Stack for captions and hook).
- Fix only real bugs you can show with output or a screenshot, and list each one.
- If a command fails, report the exact error and what you tried. Do not silently rewrite my code.
- Work on a new git branch `story-engine`. Make one commit per step.

REPORT BACK
1) files changed or added, 2) the real command outputs, 3) anything that differed from INTEGRATION.md, 4) anything I should check by ear once I hear the audio.
