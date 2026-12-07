# Wiring the story engine into ahmed-labs-desk-reels

Copy these files into the repo at the same paths (they only add files, plus one edit to `DeskReel.tsx`):

| File | What it does |
|---|---|
| `tools/printcut/story_engine.py` | 23 arrangements, role pools, rhythm rules, caption typography tiers |
| `tools/printcut/story_plan.py` | **replaces the hand-typed acts in `generate_motion_plan.py`**: script beats + Whisper words -> motion_plan.json, captions.json, hook.json, preview |
| `public/assets/script_beats.json` | your script written as story beats (example: Fix It Friday, vague CTA) |
| `src/components/Captions.tsx`, `src/utils/useJson.ts` | data-driven captions + two-line hook |
| `src/compositions/DeskReel.tsx` | hardcoded hook text and the fixed 50px caption removed; uses the two components |
| `public/fonts/ShortStack-Regular.ttf` | brand font, loaded in Remotion |

## Run
```
python tools/printcut/story_plan.py                     # seed 7, calm
python tools/printcut/story_plan.py --seed 12 --mode punchy
```
Open `story_preview/storyboard.png` and approve it BEFORE rendering. Then `npx remotion render`.
`generate_motion_plan.py` is untouched; running `story_plan.py` overwrites `motion_plan.json` (git keeps the old one).

## Writing a script as beats
`{"role": "contrast", "keyword": "button", "items": [{"text": "BUTTON", "at": "button"}, "LEARN MORE", {"image": "assets/cutouts/x.png", "width": 240}]}`
- `role`: hook, claim, contrast, cause_effect, list, question, data, twist, cluster, cycle, timeline, hierarchy, resolution
- `at`: the spoken word the item lands on (`promise#2` = 2nd time it is said). Default: the item's own first word.
- `keyword`: the word that gets the caption pill (one per beat).
- Add a new look: write one function in `story_engine.py`, register it in `ARR`, `CAPACITY` and a role pool.

## New in this update
- **`columns_arrows`**: header row, then `PLAY -> WORK` rows with an arrow between the columns (the reference look). Items are split in half: left column first, then right.
- **`what_if`**: `TOP / WHAT IF + ? / BOTTOM...` (the doubt beat). The `?` is its own blue strip.
- **`"arrange": "what_if"`** on any beat forces a layout by name (the planner warns if the item count does not fit). Without it the layout is picked from the role pool.
- Timing: each strip looks up its own word, so "kids... kids... adults..." columns stay in sync. An arrow lands 0.3 s before the word it points at; a `?` lands 0.3 s after its strip.
- Try it: `python tools/printcut/story_plan.py --script examples/kids_vs_adults/kids_script.json --words examples/kids_vs_adults/kids_words.json --preview /tmp/prev` (timings there are ESTIMATED, not Whisper). Note: this overwrites `public/assets/motion_plan.json`; re-run the normal command afterwards.
- Your Fix It Friday script now has `"arrange": "scatter"` on beat 1 so the phone cut-out keeps its checked layout.

## Found in the repo while integrating (not changed by me unless noted)
1. Caption was Inter 50 px at y=1510. Your own spec says Short Stack ~88 px at y=1330, and y=1510 is in the bottom 25% where Instagram UI covers the frame. **Fixed** (Captions.tsx).
2. `SAFE_BOUNDS` ran down to y=1420, which would collide with captions at 1330. story_plan.py uses 1250.
3. Hook text and its 4.75 s timing were hardcoded to one script. **Fixed** (hook.json).
4. Strip positions and start times were typed by hand in three acts. **Replaced** by the planner.
5. `useTimestamps.ts` has `REEL_FPS = 16` while the composition runs at 24 fps. Unused now, but a trap if you reuse it.
6. Whisper confidence for "Looks" is 0.49 and "still" 0.53: check those two timings by ear once you have real audio.

## Verified vs not
Verified: planner runs on your real script + Whisper file, all seeds pass `check_layout`, same seed gives identical files, `tsc` and `eslint` pass, storyboard and mock frames inspected.
NOT verified: a real `remotion render` (needs Chrome, blocked in my sandbox), audio sync by ear, the punchy mode on a real video.
