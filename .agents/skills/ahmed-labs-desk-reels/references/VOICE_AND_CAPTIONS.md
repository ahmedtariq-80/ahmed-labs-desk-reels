# Voice, captions, timing

## Chosen starting voice
ElevenLabs default voice **Eric** (friendly, conversational), model **Eleven v4** (not Turbo). Back-up: Chris (casual), George (warm British), Daniel (serious).
Settings to start with (adjust by ear): stability 40-45, similarity 75, style exaggeration 0, speaker boost on (not available on v3), speed 1.0 (1.05 if slow; range 0.7-1.2).
Generate 3 takes and pick the best (output is non-deterministic). Short sentences control pacing; commas and full stops are the pauses.

## Audio tags (v3, v4, v4 Turbo only; not SSML)
[curious], [mischievously], [whispers], [shouts], [laughs], [clears throat], [sighs], [pause], [rushed], [drawn out]; plain-language custom tags may work ([dryly] is an experiment).
At most one tag per line. No tags for Eric are documented; test them. Remove a tag if it is spoken aloud.

## Cost and licence
Free plan: ~10k credits but no commercial licence (use for tests). Starter (about $6/month at the time of checking) adds commercial use and instant cloning;
Creator (about $22) adds professional cloning. Re-check prices. Voice Design can create a unique voice from a description.
Do not clone anyone without written consent. If the user records their own voice for a clone: instant clone needs 1-2 minutes of clean audio;
professional clone needs 30+ minutes; loudness -23 to -18 dB RMS, peaks under -3 dB, MP3 192 kbps or higher.

## Free local voice
Kokoro: male voices am_adam, am_echo, am_eric, am_fenrir, am_liam, am_michael, am_onyx, am_puck, am_santa, bm_daniel, bm_fable, bm_george, bm_lewis.
Voice blending is supported (for example a 60/40 mix of two voices) and gives a less common voice. No Urdu voices known.
Audition the same 15-second line with each candidate on a phone speaker.

## Timing
Whisper (local) gives word-level timestamps; every beat and caption is keyed to them. Caption word window = word start to word end (+0.10 s when a pause follows).

## Captions
One word at a time, Short Stack, ~88 px at 1080 wide, one highlighted word per sentence on a pill. See STYLE_SPEC.md for sizes and positions.
