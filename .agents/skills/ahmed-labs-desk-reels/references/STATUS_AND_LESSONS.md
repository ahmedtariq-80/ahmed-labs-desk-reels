# Status and lessons

## Verified by looking at frames (in a sandbox)
- Silent preview reels on a teal mat plate (clean strips, then printed scissor-cut pictures entering from corners) rendered with Python + Pillow + ffmpeg.
- slipgen strips compared side by side with a reference: close match for paper, shadow, handwriting, ink colours; layout rules enforced by code.
- printcut: photo -> printed cut-out, transparent-PNG contour cut, video-frame input, optional subject cut (GrabCut is rough), grade/blend against a background.

## NOT verified
- Real voice (Kokoro/ElevenLabs), Whisper timings, audio mix, sounds: nothing with audio has been run. The sandbox cannot hear.
- The dark-desk perspective version: perspective worked, but the last scene overflowed the frame edges and it was never finished.
- The full pipeline on the user's computer (Node/Python/Chrome/ffmpeg versions, ~1 GB of models).
- Strips and cut-outs are not wired into a video engine yet (this skill describes the engine; build it in the user's stack).

## Lessons
- Look at frames after every render; overlaps and cropping were found only that way.
- Fonts: missing font files silently fall back to a tiny default font; check that fonts load.
- Do not position strips by hand; one arrow strip once came out bigger than its neighbours and crossed them.
- Warm paper on a cool scene looks cartoonish; match the real paper in the photo.
- AI image generators draw text badly: leave text out of prompts and add it in code.
- Realistic AI images/voices need a "made with AI" label.
- Instagram compression hides small artefacts; do not over-polish.
- Do not promise growth numbers. One post is noisy; repeat an experiment before concluding.

## Open items
1. Wire strips + cut-outs + captions + stop-motion into the user's engine (Remotion or Python).
2. Run voice + Whisper on the user's machine; replace estimated timing.
3. Arrow strip: make bolder and larger inside its strip.
4. Optional: build a glyph library from the user's real handwriting (A-Z, 0-9 written three times, photographed).
5. Optional: new plate with a larger empty desk area for the dark-desk look.
6. Experiment 1: carousel vs reel for the same story; reel wins if reach >= 2x and saves+shares per 1,000 reached are not lower.

## Mascot on the desk (tested as stills only)
- Verified by looking at frames: the mascot as a printed cut-out with a paper edge reads clearly on the dark teal mat; without the edge his black shirt and hair disappear. Cold colour grade turned his skin brown, so mascot cut-outs use `grade none`.
- Spark lines and the lightbulb were removed from the poses (they became bumps in the paper edge); use printed icon props instead.
- `storyboard.py` mascot beat + cameo placement ran on the real desk plate; layout ok.
- NOT verified: motion (flick swap, wobble), sound, a full render, the Remotion wiring.
