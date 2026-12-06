# Story patterns + caption/strip harmony (for desk reels)

Use with `story_engine.py`. Every pattern ends in a **role sequence** (what each beat is doing) and a **feel** (pace, density, where the big moment lands).

## Story shapes (`SHAPES` in `story_engine.py`)
- `before_after`: question -> cluster -> resolution
- `myth_truth`: claim -> twist -> resolution
- `problem_cause_fix`: cause_effect -> hierarchy -> resolution
- `question_build_answer`: question -> cluster -> claim
- `compare_twist`: contrast -> twist -> resolution
- `story_spine`: list -> cause_effect -> twist -> cause_effect -> resolution
- `pas`: claim -> cluster -> resolution
- `nested_loops`: question -> contrast -> question -> resolution

## Rhythm & Harmony Rules
1. Never repeat the same arrangement twice in a row; alternate dense and sparse (`SPARSE` set).
2. Strip lands `0.05s` before its keyword is spoken; strip text & highlighted pill word match.
3. Pill color matches strip ink; strip pulses (`1.04x` for 2 frames at 12 fps) on its pill.
4. Captions stay in `CAPTION_BAND` (default `y=1330`, `high=262` for `big_claim`/`spotlight`).
5. Tiers (`punchy` mode): `S` (`47px`), `M` (`60px`), `L` (`105px`), `XL` (`150px` once at climax).
