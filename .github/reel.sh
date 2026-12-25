#!/usr/bin/env bash
# The story (by the free AI of the site; when that is used up, by a model on this machine), then the film.
set -euo pipefail
source "$GITHUB_WORKSPACE/.github/again.sh"
export OUT_DIR="$RUNNER_TEMP/out"
mkdir -p "$OUT_DIR"
c=0
limit 3000 python "$RUNNER_TEMP/run.py" write || c=$?
if [ "$c" = 75 ]; then
  bash "$GITHUB_WORKSPACE/.github/model.sh" || { python "$RUNNER_TEMP/run.py" sorry; exit 1; }
  c=0
  HC_MODEL=http://127.0.0.1:8080 limit 9000 python "$RUNNER_TEMP/run.py" write || c=$?
  pkill -x llama-server || true
  rm -f "$RUNNER_TEMP/model.gguf"
fi
[ "$c" = 0 ] || { [ "$c" = 1 ] || python "$RUNNER_TEMP/run.py" sorry; exit 1; }
alive 3000 python "$RUNNER_TEMP/run.py" film
