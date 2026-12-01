# Layout, size, alignment, shadow and perspective rules

Enforced in code by `slipgen.layout_columns` + `check_layout`. Do not place strips by hand.

## Size and alignment
- One height for every strip in a column (+- 2 px cut jitter); width follows the text. Arrow strip: same height, never wider than the gap.
- Left edges sit on the column line (+- 5 px). Vertical pitch = height + gap (+- 3 px).
- No overlaps (min gap 6 px), nothing outside the frame, nothing in the bottom 25 percent, nothing under caption text.
- Max 4 strips per column, max 10 objects on the desk. Clear and reset when the topic changes.
- `check_layout` must report "layout ok" before rendering. If it fails, fix the layout, not the checker.

## Shadow physics
- One light from the top-left, so every shadow falls down and to the right, at the same angle everywhere.
- Thin paper: a tight contact shadow (offset ~1.5, 3 px, blur ~2) plus a very soft spread (offset ~5, 9, blur ~8, low opacity). Never a big blurry drop shadow.
- A strip lying on another strip casts its shadow onto it: paste in stacking order, bottom first.
- While an object is lifted (entry frames) use a wider, softer, offset shadow; once placed, the tight shadow.
- In a dark scene, shadows and paper are darker: match the lamp pool (brighter centre, falling off to the corners).

## Colour and lighting match
- Match paper colour to real paper in the photo: `--paper-ref X,Y` (a point on real paper). If none, `--grade cold` (cooler, dimmer).
- Edge treatment: faint darkening at the cut edge, thin highlight on the lamp side, 10 percent colour bounce from the desk, same grain and softness as the photo.
- Avoid warm cream paper on a cool scene; it reads as cartoon.

## Perspective (angled plates only)
Flat top-down plates need none. For an angled desk photo, project each sprite onto the desk plane (homography), do not just squash it.
Pinhole model fitted by eye to the dark-desk plate (unverified; refit for any new plate):
  camera pitch 22 degrees, focal length 1000 px (canvas 1080x1920, principal point 540,960), camera height 0.537 (units), 0.00052 m per sprite pixel.
  Ground point (X,Z) -> screen: D = h*sin(t) + Z*cos(t); u = cx + f*X/D; v = cy + f*(h*cos(t) - Z*sin(t))/D.
  Inverse for placement: dv = v - cy; Z = (f*h*cos(t) - dv*h*sin(t)) / (dv*cos(t) + f*sin(t)); X = (u - cx)*D/f.
Place cut-outs only in the clear wood area; on that plate the usable band was ~40 percent of the frame and sat low, partly inside the
platform-UI zone, so a new plate with a larger empty desk area (about 35-70 percent down) is better.

## Safe zones (1080x1920)
Top 200 px and bottom 25 percent (y > ~1440) belong to platform UI. Captions: y=1330 (flat mat) or in the dark upper area (dark plate).
