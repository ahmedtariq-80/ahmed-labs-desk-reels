# STRIPS rulebook (for any AI agent that builds AHMED LABS desk reels)

Goal: paper strips that look like real marker on hand-cut paper lying on the desk.
Never draw strips yourself. Always call the generator, so every strip is consistent.

## Make a strip
    python slipgen.py "PLAY" --ink black -o strips
    python slipgen.py --arrow --ink blue -o strips
    python slipgen.py --demo background.jpg --paper-ref X,Y -o demo     # check the look on the real background
Python: `from slipgen import strip, paste_with_shadow` ;  `spr = strip("PLAY", ink="black", seed=3)`
        `paste_with_shadow(canvas, spr, cx, cy)`

## Rules
1. Capitals only. One idea per strip, 1-3 words (max ~14 characters).
2. Ink by role: header = green or teal, the key concept = blue, supporting words = black. One new ink colour per scene at most.
3. Arrow strips connect cause and effect; use at most one arrow per scene.
4. Seeds: give every strip its own seed so no two look identical. Re-use a seed to re-create the same strip.
5. Shadow: always `paste_with_shadow`. Tight contact shadow plus a very soft spread. Never a big blurry drop shadow.
6. Paper colour: match the real paper in the background photo with `--paper-ref X,Y` (a point on real paper).
7. Layout: two columns (labels | results), 4 strips per column max, 12-24 px gaps, left column x about 30%, right about 69%.
   Keep strips inside the safe area: nothing in the bottom 25%, and nothing over caption text.
8. Entry: strips arrive from a corner in 3-4 jump frames (stop-motion, about a third of a second), settle with a tiny rotation.
9. Clear the desk when the topic changes; maximum 10 items on the desk.
10. Concept ads must carry "Concept example. Not a real client." No health claims or promised results.
11. The mascot never goes through strip or print-cut tools (no white paper margin around him).

## Layout rules are enforced by code (do not place strips by hand)
    from slipgen import layout_columns, check_layout, paste_with_shadow
    pl = layout_columns(left_items, right_items, arrows=[(row, "blue")], x_left=215, x_right=545, y0=..., height=80)
    ok, report = check_layout(pl, bounds=(0, 0, W, H))      # must print "layout ok" before rendering
- Size: every strip shares one height (+- 2 px cut jitter); width follows the text. The arrow strip uses the same height and is never wider than the gap.
- Alignment: left edges sit on the column line (+- 5 px). Vertical pitch is height + gap (+- 3 px).
- No strip may overlap another (min gap 6 px) or leave the frame. If the checker reports a problem, change the layout, not the checker.
- Shadow physics: one light from the top-left, so shadows always fall down-right; a thin paper gets a tiny tight contact shadow
  (1.5, 3 px) plus a very soft spread; a strip on top of another casts its shadow onto it (paste in stacking order, bottom first).

## Honest limits
The handwriting is a handwriting font with per-letter wobble, pen thickness and uneven pressure. It is close to real marker
but not identical. For real handwriting: write A-Z and 0-9 three times on paper, photograph the sheet, and ask for a glyph-library
upgrade (strips would then be assembled from your own letters).
