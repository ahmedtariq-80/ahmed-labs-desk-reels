# New Video System Template (`systems/_template/`)

Copy this folder to `systems/<your_system_name>/` when creating a new video style (for example `systems/cartoon_reel/`):

1. Update `system.json` with a unique `name`, `compositionId`, and `builder` script path.
2. Put style-specific Python generators/planners in `engine/` (must accept `--beats`, `--words`, `--out-dir`, `--rel-prefix`, `--mode`, `--seed`).
3. Put style-specific Remotion React components in `ui/` and register `compositionId` in `src/Root.tsx`.
4. Create `.agents/skills/<your-skill-name>/SKILL.md` with the creative rules for this style.
5. Run `.venv\Scripts\python.exe pipeline.py input/<topic> --system <your_system_name>` (or set `"system": "<your_system_name>"` in `input/<topic>/system.txt`).
