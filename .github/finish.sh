#!/usr/bin/env bash
# The frames of all machines become the episode: cut, sound, check, stored in the draft release of this run.
set -euo pipefail
source "$GITHUB_WORKSPACE/.github/again.sh"
pips numpy pillow soundfile imageio imageio-ffmpeg opencv-python-headless
films
mkdir -p "$RUNNER_TEMP/out" "$RUNNER_TEMP/dl"
again gh release download "$TAG" -p 'prep.tar' -p 'frames-*.tar' -D "$RUNNER_TEMP/dl" --clobber -R "$GITHUB_REPOSITORY"
tar -C "$RUNNER_TEMP/out" -xf "$RUNNER_TEMP/dl/prep.tar"
for f in "$RUNNER_TEMP"/dl/frames-*.tar; do tar -C /tmp -xf "$f" || echo "broken: $f"; done
rm -rf "$RUNNER_TEMP/dl"
export HC_STAGE=finish OUT_DIR="$RUNNER_TEMP/out"
alive 2100 python "$RUNNER_TEMP/run.py"       # (it takes two or three minutes)
