# Style spec (measured from a reference desk reel, then adapted)

Reference: vertical 720x1280, 30 fps, 86 s (first ~77 s decodable). Measured by pulling frames; audio was not heard.
Scale to our 1080x1920 canvas with x1.5.

## Camera and desk
- Fixed top-down camera on a cutting mat, props along the top edge (sticky notes, pens, mug). Very slow handheld-style drift (8-9 px), grain (sigma ~3), tiny exposure drift (~0.6 percent).
- Plates we used: teal cutting mat on wood (flat, top-down) and a dark wooden desk with a lamp (angled; needs perspective, see LAYOUT_AND_SHADOW_RULES.md).

## Captions
| | reference (720x1280) | ours (1080x1920) |
|---|---|---|
| unit | one word at a time | one word at a time |
| look | plain white bold sans, no box | Short Stack, paper colour; one highlighted word per sentence on a paper pill with teal text |
| size | letter height ~40 px (font ~54) | letter height ~60 px (font ~88) |
| position | centred, ~77 percent down | y=1330 on the flat mat (69 percent, clear of platform UI); y=470 in the dark top area of the dark-desk plate |
| pace | median 0.3 s per word (0.2-0.75), ~120 words/min | same; first frame of a word pops at 1.07x scale |

## Hook (first ~3 s)
Two lines, size contrast is the style: small line (letter height ~31 -> 47 px) then big line (~70 -> 105 px), ratio ~2.25,
big line ~67 percent of the width, small line ~20 percent down. A subject image or printed cut-out can sit below.

## Strips and objects
- Header strips (e.g. KIDS | ADULTS): ~143-190 x 58-62 px (ref) -> 215-285 x 90.
- List strips: ~110-126 x 50-64 px (ref) -> 165-190 x 75-95. Gap 10-16 px (ref) -> 15-24.
- Two columns, centres at ~30 and ~69 percent of the width (x ~325 and ~745). Layout area ~26-47 percent down.
- Arrow strip sits between the columns on the same row.
- Handwriting: marker capitals, thin even strokes, slight size/baseline wobble. Ink colours by role: header green/teal, key concept blue, supporting words black.
- A big metaphor prop (the reference used a brain model) may sit in the middle; ours: printed cut-out pictures.
- Reset: desk clears on topic change, then a "what if?" layout.

## Stop-motion entry (replaces the hands)
Full system in `MOTION_SYSTEM.md`: arrivals from ANY direction (0-360 degrees), five styles (slide, toss, flick, drag, shuffle), uneven 12 fps steps,
arc, spin, lift, overshoot and settle; a swipe clears the desk. Objects update on twos; captions can update at 24 fps.

## Pace
- Hook within 2 s; something changes every 2-4 s; one new object per spoken phrase; end by looping into the hook or a rule card.
- Target length 30-45 s (the reference is 86 s).
