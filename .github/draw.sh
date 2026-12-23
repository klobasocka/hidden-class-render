#!/usr/bin/env bash
# draw.sh K: this machine draws part K of the frames. draw.sh missing: the parts that no machine delivered (a machine that was
# lost or broken left a hole) are drawn here, before the cut.
set -euo pipefail
source "$GITHUB_WORKSPACE/.github/again.sh"
pips pillow
mkdir -p "$RUNNER_TEMP/out"
again gh release download "$TAG" -p prep.tar -D "$RUNNER_TEMP" --clobber -R "$GITHUB_REPOSITORY"
tar -C "$RUNNER_TEMP/out" -xf "$RUNNER_TEMP/prep.tar"
export HC_STAGE=render HC_BLENDER="$HOME/blender/blender" OUT_DIR="$RUNNER_TEMP/out"
part() {
  rm -rf /tmp/frames
  HC_SHARD="$1" alive 4000 python "$RUNNER_TEMP/run.py" || return 1        # (ten to twenty minutes)
  tar -C /tmp -cf "$RUNNER_TEMP/frames-$1.tar" frames || return 1
  again gh release upload "$TAG" "$RUNNER_TEMP/frames-$1.tar" --clobber -R "$GITHUB_REPOSITORY" || return 1
  rm -f "$RUNNER_TEMP/frames-$1.tar"
}
if [ "$1" != missing ]; then
  part "$1"
  exit
fi
HAVE=$(gh release view "$TAG" --json assets -q '.assets[].name' -R "$GITHUB_REPOSITORY" || true)
for k in $(python3 -c 'import json, os; print(*json.loads(os.environ["PARTS"]))'); do
  if grep -qx "frames-$k.tar" <<< "$HAVE"; then continue; fi
  echo "part $k is missing: drawing it again"
  part "$k" || echo "part $k could not be drawn"
done
