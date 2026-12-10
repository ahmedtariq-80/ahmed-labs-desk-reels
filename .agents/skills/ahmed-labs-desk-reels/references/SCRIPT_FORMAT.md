# Script format (beats tied to spoken words)

Spoken text -> word timestamps -> beats. Each beat fires when a named word starts.

```json
{
  "title": "Fix It Friday - vague CTA",
  "series": "Fix It Friday",
  "voice": {"engine": "elevenlabs", "voice": "Eric", "model": "eleven_v4"},
  "text": "Looks premium. Still won't sell. Why? Here's an ad that makes one promise ...",
  "label": "Concept example. Not a real client.",
  "beats": [
    {"at": "word:looks",  "do": "hook",  "line": 1, "text": "Looks premium."},
    {"at": "word:still",  "do": "hook",  "line": 2, "text": "Still won't sell?"},
    {"at": "word:ad",     "do": "place", "item": "ad_sheet", "slot": "center"},
    {"at": "word:learn",  "do": "circle","target": "button"},
    {"at": "word:swap",   "do": "clear", "items": ["labels"]},
    {"at": "word:see",    "do": "place", "item": "strip", "text": "SEE WHAT TO ASK", "ink": "teal", "slot": "button"},
    {"at": "word:one#2",  "do": "clear", "items": "all"},
    {"at": "word:promise#2","do": "place","item":"strip","text":"ONE PROMISE","slot":"R.0"}
  ]
}
```
- `word:x#n` = the nth occurrence of word x. Beats are matched on lower-case words without punctuation.
- Actions: hook, place (strip | cutout | ad_sheet | arrow), circle (marker ink around a target), clear (list or all), caption highlight list.
- Slots: `L.0..L.3` and `R.0..R.3` (two columns), `center`, `button`, or an x,y in the layout area. Always go through `layout_columns` + `check_layout`.
- Motion: every `place` may carry `"enter": {"angle": "auto"|0-360, "style": "auto"|slide|toss|flick|drag|shuffle}`; every `clear` may carry `"exit": {"angle": ...}`. See MOTION_SYSTEM.md.
- Highlights: exactly one highlighted caption word per sentence.
- Storyboard card per ~5 s: [time] [spoken line] [what appears] [slot]. Get approval before rendering.
- Estimated timing fallback (no voice yet): word duration = 0.12 + 0.05 * letters; pause after . ? = 0.45 s, : = 0.30, , = 0.20, else 0.03; start at 0.4 s.
  Replace with real Whisper timestamps as soon as the voice exists.

## Mascot beats
- `{"at": "word:what", "do": "mascot", "pose": "thinking", "text": "WHAT IF ?"}` = reaction beat: the desk is cleared (or nearly), the cut-out lands with a flick, and swaps pose on the next mascot beat.
- `{"cameo": {"pose": "thumbsup", "height": 300}}` on any `place`/storyboard beat = a small mascot in free space only. If nothing is free it is skipped, never forced.
- Poses: thinking, analyzing, pointing, idea, writing, thumbsup, happy. Suggested use: hook/doubt -> thinking, diagnosis -> analyzing, explain -> pointing, fix -> idea, takeaway -> thumbsup, CTA -> happy.
