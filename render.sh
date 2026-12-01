#!/usr/bin/env bash
set -euo pipefail

mkdir -p out
npx remotion render src/index.ts DeskReel out/ahmed_labs_reel.mp4 --width=1080 --height=1920

