#!/usr/bin/env bash
# Story, voice and the split of the frames between the machines.
set -euo pipefail
source "$GITHUB_WORKSPACE/.github/again.sh"
sudo apt-get install -y -qq espeak-ng >/dev/null 2>&1 || true
pips numpy pillow soundfile
mkdir -p "$RUNNER_TEMP/out"
export HC_STAGE=prepare OUT_DIR="$RUNNER_TEMP/out"
alive python "$RUNNER_TEMP/run.py"
echo "parts=$(cat "$RUNNER_TEMP/out/shards.json")" >> "$GITHUB_OUTPUT"
tar -C "$RUNNER_TEMP/out" -cf "$RUNNER_TEMP/prep.tar" state
again make_release
again gh release upload "$TAG" "$RUNNER_TEMP/prep.tar" --clobber -R "$GITHUB_REPOSITORY"
