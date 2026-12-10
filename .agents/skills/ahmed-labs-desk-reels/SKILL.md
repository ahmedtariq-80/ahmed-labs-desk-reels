---
name: ahmed-labs-desk-reels
description: Build AHMED LABS short-form video (reels/shorts) in the "top-down desk, stop-motion paper strips" style - realistic desk photo, hand-lettered paper strips, printed scissor-cut pictures, word-by-word captions, AI voiceover synced to word timestamps, no hands. Use this skill whenever the user mentions desk reel, paper strips, cut-out labels, printed pictures, stop-motion explainer, Ad Autopsy, Fix It Friday, Brief to Campaign, strips on a cutting mat, caption/word timing, hook size, or asks to create, extend or fix any AHMED LABS video, even if they do not name the style. Also use it to generate strips (slipgen) or printed cut-outs (printcut), and to check layout, shadows, brand locks and compliance before rendering.
---

# AHMED LABS desk reels

Make 30-45 second vertical reels that explain one ad-strategy idea by placing paper strips and printed cut-outs on a real-looking desk, one per spoken phrase. No hands. Everything is produced by code and free tools, so a re-render costs nothing.

## Read first (in this order)
1. `references/BRAND_LOCKS.md` - palette, fonts, mascot rules. Never change these.
2. `references/COMPLIANCE_AND_LABELS.md` - concept-ad label, no health claims, AI label, licences.
3. Then only what the task needs:
   - look and measurements -> `references/STYLE_SPEC.md`
   - placing strips, spacing, shadows, perspective -> `references/LAYOUT_AND_SHADOW_RULES.md`
   - how things arrive and leave (360 degree stop-motion) -> `references/MOTION_SYSTEM.md`
   - turning ANY script into scenes and finding pictures -> `references/SCRIPT_TO_SCENES.md`
   - writing a script or beats -> `references/SCRIPT_FORMAT.md`
   - fonts, the strip alphabet, ink colours -> `references/FONTS_AND_ALPHABET.md` (and look at `assets/alphabet_specimen.png`)
   - voice, captions, timing -> `references/VOICE_AND_CAPTIONS.md`
   - what is proven and what is not -> `references/STATUS_AND_LESSONS.md`
   - the mascot as a paper cut-out (poses, beat types, motion, checks) -> `references/MASCOT_ON_DESK.md`

## Workflow
1. **Brief**: topic, series (Ad Autopsy / Fix It Friday / Brief to Campaign), one idea, one savable takeaway. Write 5 hook options, pick one.
2. **Storyboard**: cut the script into beats (one idea each), write a plan, run `scripts/storyboard.py plan.json --plate mat.png` to get one still per beat with auto-found printed pictures. Show the storyboard sheet and wait for approval before any render.
3. **Script JSON**: follow `references/SCRIPT_FORMAT.md`. One new object per spoken phrase; max 10 objects on the desk; clear the desk when the topic changes.
4. **Voice**: ElevenLabs voice and settings in `references/VOICE_AND_CAPTIONS.md` (or local Kokoro for free). Get word-level timestamps with Whisper. If voice is not available yet, use the estimated timing formula and say so.
5. **Assets**
   - desk plate (real photo or AI image the user approved, graded in code)
   - strips: `python scripts/slipgen.py "PLAY" --ink black` or the Python API (`layout_columns`, `check_layout`, `paste_with_shadow`)
   - printed pictures: `python scripts/printcut.py photo.jpg --bg plate.jpg --bg-pos X,Y --paper-ref X,Y --grade cold`
   - never draw strips or cut-outs by hand in code; always call the scripts so every one is consistent
6. **Layout check**: `check_layout` must print "layout ok" (no overlaps, inside frame) before rendering.
7. **Render** (engine-agnostic: Remotion, Python+ffmpeg, or the user's own): every object arrives from a different angle (any of 360 degrees, chosen by `scripts/motion.py`) in uneven stop-motion steps, objects update on twos (12 fps), captions one word at a time, camera drift, grain. Numbers are in `references/STYLE_SPEC.md` and `references/MOTION_SYSTEM.md`.
8. **QA frames** (always look at frames, never assume): hook readable in the first 2 s; nothing overlaps captions; nothing in the bottom 25 percent; shadows all fall the same way; strip sizes and alignment follow the rules; concept label present; no readable real brand text.
9. **Export and post**: MP4 1080x1920. Label as made with AI. Log the experiment (see `references/STATUS_AND_LESSONS.md`).

## Hard rules (short version)
- Palette: black #0F0F0F, charcoal #2E2E2E, grey #A7A7A7, paper #F5F5EF, deep teal #1F4E4A. Fonts: Short Stack, Patrick Hand, Inter.
- The mascot is never redrawn in code. On the desk he is a printed, scissor-cut paper cut-out made ONLY by `scripts/mascot.py` from the approved cleaned poses in `assets/mascot/`; the paper edge is part of the look here (the no-border rule is for flat carousels only). Max 4 appearances per reel, never over strips, hook text or captions, never in the bottom 25 percent, held at least 0.5 s per pose. See `references/MASCOT_ON_DESK.md`.
- One idea per strip, 1-3 words, capitals. One highlighted word per caption sentence.
- No health claims, no promised results. Concept ads say: "Concept example. Not a real client."
- Original work only: never copy other creators' drawings, characters, scripts or captions. The reference reels in the research were studied for structure only.

## Scripts
- `scripts/slipgen.py` - hand-lettered marker strips, arrow strips, `layout_columns`, `check_layout`, `paste_with_shadow`, `--demo` on a background.
- `scripts/storyboard.py` - beat plan -> desk scenes + storyboard sheet; `--auto` is a rough starter only.
- `scripts/visuals.py` - finds an open-licence icon for any concept (Lucide) and prints+cuts it: `find_icons`, `icon_cutout`.
- `scripts/motion.py` - 360 degree stop-motion entry/exit: `make_entry`, `pick_entry`, `pick_angles`, `entry_state`, `make_exit`, `clear_sweep`; `--demo plate.jpg` renders a test.
- `scripts/mascot.py` - the mascot cut-out: `cutout`, `find_slot` (free-space cameo placement), `--demo plate.png` pose-swap test. `storyboard.py` accepts a `mascot` beat and a `cameo` on any beat.
- `scripts/printcut.py` - turns any picture or a video frame into a printed, scissor-cut paper cut-out; `--grade cold`, `--bg`, `--paper-ref` blend it into the background; `--subject` cuts out the subject.
- Setup: `python -m pip install pillow numpy scipy cairosvg` (optional: `opencv-python-headless` for straight-cut scissor edges and `--subject`; ffmpeg for `--video`).
- Fonts live in `scripts/fonts` (licences in `scripts/fonts/licenses`). Check `assets/alphabet_specimen.png` for the target look. Run scripts from any folder; they find the fonts next to themselves.

## Be honest in every report
Say what you verified by looking at frames and what you could not check (audio, real voice timing on the user's machine, anything not run). Do not promise reach or growth numbers.
