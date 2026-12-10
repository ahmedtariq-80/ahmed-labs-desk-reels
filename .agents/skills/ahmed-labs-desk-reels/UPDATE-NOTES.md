# Update: mascot on the desk

Replace the folder `.agents/skills/ahmed-labs-desk-reels/` in your repo with this folder (or copy the changed files).
Changed: SKILL.md, scripts/storyboard.py, references/BRAND_LOCKS.md, SCRIPT_FORMAT.md, MOTION_SYSTEM.md, STATUS_AND_LESSONS.md.
New: scripts/mascot.py, references/MASCOT_ON_DESK.md, assets/mascot/*.png (7 cleaned poses), assets/examples/plans/mascot_demo.json.
Test: `python scripts/storyboard.py assets/examples/plans/mascot_demo.json --plate public/assets/desk.png -o board` then open `board/storyboard.png`.
Note: thinking.png and analyzing.png come from an earlier batch; replace assets/mascot/thinking.png and analyzing.png with your fixed poses (cleaned, transparent).
