# AHMED LABS — `input/` Topic Folder Guide

Create one subfolder inside `input/` for each new video topic (for example: `input/hook_psychology/`).

## Folder Structure per Video Topic

```text
input/<topic_name>/
├── narration.mp3        # Your recorded voiceover MP3 (required)
├── script.txt           # Your spoken script text (recommended)
├── desk.png             # Optional: custom desk photo (defaults to public/assets/desk.png)
├── images/              # Optional: your photos, screenshots, or internet pictures
│                        #   -> automatically turned into printed scissor-cut cutouts via printcut.py
└── generated/           # Auto-created for this topic's strips/, cutouts/, words JSON, and motion_plan.json
```

## Workflow
1. Copy `input/_template/` and rename it to your topic (e.g. `input/my_topic/`).
2. Drop your `narration.mp3`, `script.txt`, and any pictures into `images/`.
3. Tell me the topic folder name (e.g. *"Build the video from `input/my_topic`"*).
4. I will generate all `slipgen` strips + `printcut` cutouts (yours + any missing visuals) inside `input/<topic_name>/generated/`, sync everything to your MP3, and render the final vertical MP4 into `out/<topic_name>.mp4`.
