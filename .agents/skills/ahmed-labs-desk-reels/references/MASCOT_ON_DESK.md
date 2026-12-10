# Mascot on the desk (printed paper cut-out)

Decision: for the desk aesthetic the mascot is a printed, scissor-cut paper piece, like every other object. This replaces the old rule "flat corner reaction only".

## Why
Tested on the real dark-teal mat: with a paper edge he is clear and looks like a real printed cut-out; without it his black shirt vanishes. A stop-motion style also suits pose swapping, so no animation rig is needed.

## Hard rules
1. Never redraw him in code; only `scripts/mascot.py` and the cleaned poses in `assets/mascot/` (thinking, analyzing, pointing, idea, writing, thumbsup, happy).
2. Max 4 appearances per reel; hold each pose at least 0.5 s; one mascot on the desk at a time.
3. Never over strips, hook text or captions; inside the mat; nothing in the bottom 25 percent. `find_slot` enforces this for cameos; a `mascot` beat clears the desk first.
4. Colours stay his own: `grade none` (the cold grade turned his skin brown). Match paper, grain and shadow to the plate with `--bg`/`--paper-ref`.
5. The paper edge stays (margin about 22-26 px at plate size). No cartoon sticker outline, no circle, no box.
6. Palette and mascot design never change. No health claims; concept ads keep their label.

## How to use
- Reaction beat: `{"type": "mascot", "say": "...", "pose": "thinking", "text": "WHAT IF ?"}` in a storyboard plan.
- Cameo on any beat: `"cameo": {"pose": "thumbsup", "height": 300, "prefer": ["BR", "BL"]}`.
- Quick test: `python scripts/mascot.py --demo public/assets/desk.png -o out` (pose swap with and without the edge).
- Example plan: `assets/examples/plans/mascot_demo.json`.

## Props that replace removed art
The sparks (Thinking) and the lightbulb (Idea) were cut off the poses. Use `visuals.py` icons ("lightbulb") as separate printed props that pop in on the beat.

## Next ideas (not built)
Paper-doll: one body with swappable heads (from the expression sheet) for a talking feel. A standee version with a folded base. Evidence-prop beat: clear the desk, then drop a large cut-out.
