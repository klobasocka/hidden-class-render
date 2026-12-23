#!/usr/bin/env bash
# Story, voice and the split of the frames between the machines.
set -euo pipefail
source "$GITHUB_WORKSPACE/.github/again.sh"
apts espeak-ng
pips numpy pillow soundfile
mkdir -p "$RUNNER_TEMP/out"
export HC_STAGE=prepare OUT_DIR="$RUNNER_TEMP/out"
alive 2700 python "$RUNNER_TEMP/run.py"       # the story, the editor and the voices: about ten minutes, longer when the AI of the site is slow
echo "parts=$(cat "$RUNNER_TEMP/out/shards.json")" >> "$GITHUB_OUTPUT"
tar -C "$RUNNER_TEMP/out" -cf "$RUNNER_TEMP/prep.tar" state
again make_release
again gh release upload "$TAG" "$RUNNER_TEMP/prep.tar" --clobber -R "$GITHUB_REPOSITORY"
