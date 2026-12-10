# Motion system: stop-motion arrivals from any direction (0-360 degrees)

Goal: strips, arrows and cut-outs never just "appear". They are slid, tossed, flicked or dragged into place from any angle
around the frame, in a few uneven photographed steps, as if a person did it (no hand shown).
Code: `scripts/motion.py` (engine-agnostic numbers; `--demo plate.jpg` renders a test video and a paths picture).

## Directions
- Angle in screen degrees: 0 = arrives from the right, 90 = from below, 180 = from the left, 270 = from above. Any value 0-360 is allowed.
- `pick_angles(n)` spreads directions with the golden angle (137.5 degrees) plus jitter, so a run of arrivals covers the whole circle.
- `pick_entry(...)` chooses a direction + style for one object and rejects directions that:
  - repeat either of the last two directions (min 45 degrees apart),
  - fly across a protected rectangle (caption box, text you want readable), including between jump frames,
  - sit in a forbidden sector you pass in `avoid_angles`.
- The start point is always fully outside the frame, so the arrival is visible.

## Styles (all quantised to 12 fps, objects update "on twos")
| style | frames | feel | use for |
|---|---|---|---|
| slide | 5-7 | slid along the desk, slight arc, small overshoot then nudged back | strips (default) |
| toss | 4-5 | low arc, bigger spin, lifted then lands flat | printed pictures / cut-outs, the hook subject |
| flick | 3-4 | very fast, big spin, overshoot | arrows, circles of emphasis |
| drag | 7-8 | pulled in with a mid-way stutter (a pause) | a key strip, the takeaway |
| shuffle | 6 | slides past the spot and is pulled back | playful beats, corrections |
Rules: never use the same style three times in a row; the rhythm is jittered every time (+-3 percent per step), so no two arrivals match.

## Anatomy of one arrival
1. Path from the off-screen start to the spot, uneven step sizes (for example 20, 42, 64, 83, 95 percent of the way), with a sideways arc (1-12 percent of the distance).
2. Rotation: starts +-4..70 degrees off (by style) and straightens to the final tilt, with +-1.2 degree wobble mid-flight.
3. Lift: scale up to 1.12 (toss) while in the air, back to 1.0 on landing. `lift` (0..1) drives the shadow.
4. Overshoot: slides 4-11 px past the spot, then is nudged back ~35 percent, then settles with +-1.5 px and +-0.4 degree jitter.
5. Hold. Total time 0.3-0.7 s depending on style.

## Shadow while moving
One lamp, so the shadow direction NEVER changes with the motion direction (always down-right). Lift only makes it longer, softer and a bit lighter:
- wide shadow: offset (5, 9) -> (21, 35) px, blur 8 -> 20, opacity .14 -> .24
- tight contact shadow: offset (1.5, 3) -> (4.5, 9), opacity .40 -> .18
- on landing the tight contact shadow returns.

## Clearing the desk
`clear_sweep(items, angle=None, stagger=1)`: every object leaves toward one direction (a swipe), +-12 degrees each, nearest-to-the-exit first, 1 frame apart,
with a tiny pick-up first and accelerating steps (10, 26, 52, 84, 100 percent). Use one sweep per topic change. Do not clear with a plain cut.

## In the script JSON
```json
{"at": "word:promise", "do": "place", "item": "strip", "text": "ONE PROMISE", "slot": "R.0",
 "enter": {"angle": "auto", "style": "slide"}}
{"at": "word:swap", "do": "clear", "items": "all", "exit": {"angle": 200}}
```
`angle: "auto"` means call `pick_entry`. Give an explicit angle only when a direction tells the story (for example the fix arrives from the right).

## Checks (look at frames)
- Over a 30-45 s reel, arrivals should come from at least 5 different directions; no two in a row from the same side.
- Nothing crosses the caption area mid-flight; nothing arrives from the platform-UI zone and stops there.
- Shadows always fall the same way; no object is still moving when its caption word ends.
- Total arrivals per second: at most 2. If it feels busy, drop an object, not the stop-motion.

## Verified
Demo rendered and checked by frames on the teal mat plate: seven objects arrived from different angles with different styles, the layout check passed,
and a sweep cleared the desk. Not verified: in a real engine, or with a real voice.

## Mascot motion
- Enter like any cut-out (`motion.pick_entry`), then hold the pose at least 0.5 s. Swap to another pose on twos (12 fps) with a short paper flick sound; between swaps a tiny shift (1-3 px) and rotation (+-1 degree) so it feels hand-moved.
- Appear on key beats only (hook doubt, the fix, the takeaway, the call to action); at most 4 appearances. Exit with `clear_sweep` or slide off the nearest edge.
- Never let him cross a strip or caption while moving: compute the swept path against the layout.
