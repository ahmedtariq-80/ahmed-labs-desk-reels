# Story patterns + caption/strip harmony (for desk reels)

Use with `story_engine.py`. Every pattern below ends in two things your code can use:
a **role sequence** (what each beat is doing) and a **feel** (pace, density, where the big moment lands).
Attributions are to the commonly cited source; check originals before quoting anyone.

---

## Part 1: Story shapes (what the whole reel is doing)

| # | Shape | Source | Beats (role sequence) | Best for |
|---|---|---|---|---|
| 1 | **Story Spine** | Kenn Adams, popularised by Pixar | Once upon a time (list) / Every day (list) / Until one day (twist) / Because of that (cause_effect) / Until finally (resolution) | Any case study or "what happened" |
| 2 | **Story Circle** | Dan Harmon | You / need / go / search / find / take / return / change, drawn as a **cycle** | Transformation, process loops |
| 3 | **Hero's Journey (compressed)** | Campbell, Vogler | Ordinary world, call, trial, reward, return: 4 beats | Founder or client journeys |
| 4 | **What is / What could be** | Nancy Duarte, *Resonate* | Alternate "what is" (cluster/pile) with "what could be" (clean row), end on the new bliss | Persuasion, "why change" |
| 5 | **Problem, Agitate, Solve** | Copywriting classic (Ogilvy-era direct response) | claim, cluster (it gets worse), resolution | Ad breakdowns, fixes |
| 6 | **Before, After, Bridge** | Copywriting classic | pile, clean row, bridge | Quick transformations |
| 7 | **Answer first (Pyramid)** | Barbara Minto, *The Pyramid Principle* | claim (the answer), then 3 supports (pyramid), then restate | Authority content, strategy takes |
| 8 | **Kishotenketsu** | East Asian 4-act form | Intro, development, **twist with no conflict**, reconciliation | Gentle surprise; no villain needed |
| 9 | **Man in a Hole / Boy Meets Girl / Cinderella** | Kurt Vonnegut story shapes | Plot fortune over time: fall then rise, rise then fall, etc. Map to a staircase down then up | Emotional arcs with only 3 strips |
| 10 | **Sparkline** | Duarte | Gap between "what is" and "what could be", swung back and forth | Keynote-style persuasion |
| 11 | **Nested loops** | Vonnegut / *Cloud Atlas* style structure, used by Hollywood speakers | Open question A, open question B, close B, close A | Longer reels: two cliffhangers at once |
| 12 | **Open loop** | Zeigarnik effect (unfinished tasks are remembered) | Plant a question in the first 3 s; do not answer until the last 5 s | Retention |
| 13 | **Gap theory** | George Loewenstein, information-gap theory | Show something known, then reveal exactly what is **missing** (odd_one_out, blank strip) | Curiosity hooks |
| 14 | **Expectation gap** | Robert McKee, *Story* | Set up what the viewer expects, then deliver the opposite (twist) | Myth vs truth |
| 15 | **Rule of three + break** | Comedy and rhetoric | Three same, fourth different (the `wall` and `odd_one_out` arrangements) | Memorable lists |
| 16 | **SUCCESs** | Chip and Dan Heath, *Made to Stick* | Simple, Unexpected, Concrete, Credible, Emotional, Story. Use as a checklist per reel | QA before render |
| 17 | **Hook, Retain, Reward** | Short-form creator practice | 0-3 s hook, 3-35 s loop of small payoffs, last 5 s payoff + loop back | Reels and Shorts |
| 18 | **Inverted pyramid** | Journalism | Most important first, details later | News-style reels |
| 19 | **In medias res** | Classical narrative device | Start at the climax strip, then rewind with "but first" | Dramatic hooks |
| 20 | **Contrast pairs** | Rhetoric (antithesis), Dickens-style "best/worst" | Always two opposed strips side by side | Strategy opinions |

Shape-to-role presets already live in `SHAPES` inside `story_engine.py`.

### Cognitive rules to design strips by (Mayer, *Multimedia Learning*)
- **Coherence:** remove anything that does not serve the point. One idea per strip.
- **Signaling:** highlight the one word that matters (the pill; the teal ink).
- **Contiguity:** put the strip where the spoken word is, when it is spoken (spatial and temporal).
- **Segmenting:** clear the desk when the idea changes. Do not let the desk grow forever.
- **Redundancy:** do not show a full sentence as text *and* narrate it. Strip = 1-3 words, caption = one word at a time.

---

## Part 2: Arrangement meaning (what each layout says)

Layout choice should come from **perception rules** (Gestalt) and **data design** (Tufte, Neurath):
- **Proximity:** close strips read as one group. **Similarity:** same size/ink reads as same kind.
- **Continuity:** the eye follows lines and curves (zigzag, staircase, cycle).
- **Closure:** a gap in a pattern is noticed (the odd-one-out, wall break).
- **Figure/ground:** empty space around a strip makes it important (big_claim, spotlight).
- **Small multiples (Tufte):** the same shape repeated lets the eye compare (wall, matrix2x2).
- **Isotype (Neurath):** repeated units stand for quantity (6 POST strips = 6 posts).

| Arrangement | Says | Role |
|---|---|---|
| columns | A vs B | contrast |
| columns_arrows | A becomes B, row by row | contrast, cause_effect |
| what_if | doubt: top, "WHAT IF ?", bottom | question |
| split_diag | two worlds, far apart | contrast |
| matrix2x2 | four types, two axes | contrast |
| seesaw | one side outweighs | contrast |
| domino | chain reaction | cause_effect |
| arrow_chain | A leads to B leads to C | cause_effect |
| funnel | many to one | hierarchy, cause_effect |
| zigzag | a journey with turns | cause_effect, timeline |
| receipt | costs and a total | list, data |
| staircase / staircase_up | levels, decline or growth | list, data |
| ladder | climbing steps | list, timeline |
| pyramid | importance order | list, hierarchy |
| big_claim | THE point | hook, claim, resolution |
| spotlight | focus by exclusion | claim, hierarchy |
| orbit | a core with parts | claim, cluster |
| scatter | doubt, thinking | question, cluster |
| pile | mess (last strip = clean answer) | question, cluster |
| odd_one_out | the exception | question, twist |
| wall | repetition then break | data, twist |
| bridge | connecting two things | twist, resolution |
| fork | a choice | twist |
| timeline | time passing | timeline |
| cycle | a loop | cycle |

### Rhythm rules (enforced in code)
1. Never repeat the same arrangement twice in a row.
2. Alternate dense and sparse (`SPARSE` set): busy beat, then quiet beat.
3. An arrangement must **fit** the item count without dropping any strip (`CAPACITY`).
4. Max 10 strips on the desk (arrows and "?" marks are decoration and do not count); nothing in the caption band or the bottom 25%.
5. Save `big_claim` and the swipe-clear for the single most important line.
6. Put the resolution on the opposite side from the setup.
7. Change layout when the **thought** changes, not when the object count changes.

---

## Part 3: Captions + strips in harmony

Measured from the reference reel (720x1280, scaled x1.5 to 1080x1920):

**Two caption modes**
- **Hook (0-3 s):** two lines, small over big, size ratio about 2.25. Rounded heavy sans in the reference; small line near 20% down, big line about 67% of the width. A subject image sits below. In our brand, keep **Short Stack** (brand lock).
- **Body:** one word at a time, plain white, about 77% down in the reference. Ours: y=1330, 88 px.

**Seven harmony rules (the system that makes strips, captions, and voice feel like one thing)**
1. **Strip lands just before its word is spoken** (0.05 s early), so the eye arrives as the ear does.
2. **The strip text and the highlighted caption word are the same word.** One spoken, one written, one placed.
3. **Colour links them:** pill colour = ink colour of the strip it belongs to (teal header, blue key concept, black support).
4. **The strip pulses once** (about 1.04x for two frames at 12 fps) when its pill appears.
5. **One new strip per spoken phrase.** Two landing under 0.18 s apart reads as noise (checked in code).
6. **Captions never share space with strips:** strips live above y=1230, captions at 1250-1420, nothing below y=1440.
7. **Clear on a pause, not mid-phrase:** swipe the desk during a gap over 0.35 s. Use `sweep` for ordinary changes and `swipe` for twist/resolution.

**Caption timing:** window = word start to word end (+0.10 s if a pause follows); minimum 0.12 s on screen; pop 1.07x on the first two frames.

---

## Part 3b: Typography: when text is big, normal, small, where, and what colour

Four size tiers (letter height in px at 1080 wide; font px is about 1.47x). Measured from the reference reel:

| Tier | Letter h | Used for |
|---|---|---|
| S | 47 | connectors (of, the, and), the small hook line |
| M | 60 | normal body words (the "breath") |
| L | 105 | keyword on a pill, negations, numbers, the big hook line |
| XL | 150 | ONE climax word per reel (pops in from 1.3x) |

Two modes (`--mode`):
- **calm** (reference look): every body word M, keyword on a pill. Safe default.
- **punchy**: keyword L, negation L (alert colour), number L, connectors S, one XL at the final keyword.

Rules (checked in code):
1. Max 2 big words in a row (3 is the hard limit in `check_harmony`). Emphasis only works against calm.
2. XL appears once. Save it for the line the whole reel exists for.
3. A pill word is never S.
4. Position changes only at a beat change, never mid-phrase. `low` = y 1330 (default). `high` = y 262 (between the top UI and the desk), used for sparse layouts (`big_claim`, `spotlight`) so the caption sits opposite the heavy strip.
5. Colour: white text on the mat (auto white or black by contrast, warning below 4.5:1); pill = paper background with teal text; negations in an alert red; the pill colour matches the strip's ink.
6. Every line is shrunk to fit 90% of the width (it never runs off the frame).
7. Hook: `fit_hook(small, big, font_path)` measures the real font so the big line fills about 67% of the width and the small line is big / 2.25.

Pop strength by tier: S 1.05x, M 1.07x, L 1.12x, XL 1.30x (settles over 3 frames).

---

## Part 4: Using it

```
python story_engine.py --demo                       # preview all 23 arrangements
python story_engine.py --plan beats.json --words words.json --out timeline.json --shape story_spine --seed 7 --mode punchy
```
`beats.json`: `[{"role":"contrast","items":["KIDS","PLAY","ADULTS","WORK"],"keyword":"kids"}, ...]`
`words.json`: Whisper word timestamps: `[{"w":"kids","start":0.0,"end":0.3}, ...]`
`timeline.json`: per beat the arrangement, strip positions/rotation/ink/land time, clear style, plus caption events. Hand it to slipgen (look), motion (entries) and your renderer.

Change `--seed` for a different arrangement of the same script. Add your own arrangement by writing one function `f(items, rng) -> [Strip]`, registering it in `ARR`, `CAPACITY`, and a role pool.
