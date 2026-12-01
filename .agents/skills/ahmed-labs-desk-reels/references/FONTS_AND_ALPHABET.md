# Fonts and the strip alphabet

Look at `assets/alphabet_specimen.png` (A-Z, 0-9 and a few marks) and `assets/ink_roles.png` (the four inks) before making any strip.
Every strip must look like that specimen: capitals only, thin even marker strokes, slightly uneven letters.

## Strip handwriting (the font behind the reference look)
- **Font**: Shadows Into Light Two (Google Fonts, SIL Open Font License; file in `scripts/fonts`, licence in `scripts/fonts/licenses`).
  Chosen after comparing 9 handwriting fonts against the reference strips (tall, thin, slightly irregular capitals).
  Close alternatives if it is ever missing: Handlee, Gaegu, Architects Daughter. Patrick Hand and Short Stack were too round or too bold.
- **Marker rendering (done by `slipgen.marker_text`, do not redo it by hand)**:
  - capitals only; every letter drawn separately at 3x then shrunk, so edges look natural
  - pen thickness: stroke width ~4.5 percent of the capital height
  - per letter: rotation +-3.2 degrees, size +-6 percent, baseline wobble +-5 percent, spacing jitter; tracking 14 percent of cap height
  - soft ink edge, uneven pressure (alpha 84-100 percent across the word)
  - capital height is locked to the requested size: 46 px for a normal strip at 1080 wide (the specimen uses 64 px)
  - text sits slightly off-centre on the strip (+- 12 percent of cap height horizontally, +- 8 percent vertically)
- **Inks**: black (26,26,28), blue (30,62,188), green (22,108,70), teal (31,78,74), red (186,40,40). Roles: header green or teal, key concept blue, supporting words black.
- **Characters**: A-Z, 0-9, ? ! : ' work. The "&" glyph renders badly: write AND. Avoid long punctuation and lower case.

## Other fonts in the system
- Short Stack: headlines and big on-screen hook/caption text (mixed case). Captions: one word at a time at ~88 px on a 1080 canvas.
- Patrick Hand: small labels, concept footnotes ("Concept example. Not a real client."), speech bubbles.
- Inter: body copy and the AHMED LABS lockup in flat/carousel work (not bundled here).
- The reference video's own caption font (a bold white sans) was not identified. Do not guess a name; use Short Stack.

## Checks
- A missing font file silently falls back to a tiny default font and strips come out as dots. After any setup, run
  `python scripts/slipgen.py "TEST" -o /tmp/t` and open the PNG.
- Brand-font limit is 3 (Short Stack, Patrick Hand, Inter); the strip handwriting is a rendering style, not a fourth text font.
