# Turning ANY script into desk scenes (how the agent decides, how the tools help)

The tools are generic; the judgement is yours. `scripts/storyboard.py --auto` is only a rough starter (it made strips like "MUST" and
"RESULT" in testing). Write the plan yourself, then let the tools find pictures, print and cut them, lay everything out and check it.

## 1. Cut the script into beats
- One beat = one idea = one scene on the desk (about 3-6 seconds of speech). A 30-45 s reel has 5-8 beats.
- First beat is always the hook (two lines, small then BIG). Last beat is the takeaway/CTA.
- Every beat gets exactly one beat type:
| the line is... | beat type | what appears |
|---|---|---|
| the hook / a question | hook | small line + BIG line + one printed picture |
| two things compared (X vs Y, features vs benefits, before/after) | columns | two header strips, matching rows, arrow, a picture under each column |
| 2-4 parallel items (reasons, mistakes, tips) | list | strips down the left, a printed picture beside each |
| steps / cause then effect | flow | strips joined by arrows (vertical chain if they do not fit across) |
| one real number or count | stat | a big printed number card + label (never invent a statistic) |
| an example or metaphor | example | one large printed picture + label strip (+ "NOT X" strip) |
| call to action | cta | DM strip + AHMED LABS strip + one picture |

## 2. Write the strip text
- 1-3 words, capitals, taken from the script's own key terms. Nouns and verbs that carry the idea: HEADLINE, THE ROOF, FIX ONE THING.
- Never filler (MUST, RESULT, THING, IT). If a strip would be filler, drop the strip.
- Ink by role: header green/teal, key concept blue, supporting words black.

## 3. Find the picture (try in this order, stop at the first that works)
1. The user's own picture, screenshot or a frame from their video -> `printcut.py` or `"picture": "path.png"` in the beat.
2. Open icon library (Lucide, ISC licence, ~2,100 icons) -> `visuals.find_icons([...keywords])` then `icon_cutout(name)`. Choose keywords by MEANING
   (concept words like "promise", "conversion", "trust"), not by the literal word. Check the chosen icon looks right in the storyboard.
3. An AI-image prompt written for the user to generate (no text in the image; palette and desk style from BRAND_LOCKS), then `printcut.py`.
4. Stock photo only if the licence allows modification + commercial use; keep the licence note.
5. Never a real brand's logo or a real person's photo without permission. Never a copyrighted character.
If no good picture exists for a beat, use a strip-only beat. A wrong picture is worse than none.

## 4. Build and check
    python scripts/storyboard.py plan.json --plate mat.png -o board
It writes one still per beat, `storyboard.png` (a contact sheet with the spoken line under each scene) and `storyboard_log.json`
(which picture was chosen, whether the layout check passed). Every beat must say "layout ok". Show the storyboard to the user and wait for approval
before rendering any video.

## 5. Plan format
See the docstring in `scripts/storyboard.py` and the two examples in `assets/examples/plans/`
(three_reasons.json: hook, list, flow, cta; features_benefits.json: hook, columns, example, cta).
Each beat also carries the spoken line (`say`) so the beat can be tied to word timestamps and to the motion system (`enter`, `exit`).

## 6. Limits to state honestly
- Picture choice is by keyword; icons are simple line drawings, not photos. They look good for concepts, weak for specific real-world things.
- The sandbox cannot judge whether a picture "means" the right thing; the user approves the storyboard.
- The first run of `visuals.py` downloads the icon set (~5 MB) and needs `cairosvg` and `scipy`.
- Storyboard stills use final positions only; arrival motion comes from `motion.py` when rendering the video.
