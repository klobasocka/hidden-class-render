#!/usr/bin/env bash
# Blender for a machine that draws: from the cache, or downloaded from the first mirror that answers.
set -euo pipefail
: "${BLENDER_URL:?}"
source "$GITHUB_WORKSPACE/.github/again.sh"
apts libxi6 libxrender1 libxkbcommon0 libsm6 libgl1 libegl1 libxxf86vm1 libxfixes3
if ! ~/blender/blender --version >/dev/null 2>&1; then
  F="$RUNNER_TEMP/blender.tar.xz"; NAME=$(basename "$BLENDER_URL"); DIR=release/Blender5.0
  for round in 1 2 3; do
    for u in "$BLENDER_URL" "https://mirror.clarkson.edu/blender/$DIR/$NAME" "https://ftp.nluug.nl/pub/graphics/blender/$DIR/$NAME" "https://mirrors.ocf.berkeley.edu/blender/$DIR/$NAME"; do
      echo "downloading $u"
      if curl -fsSL --retry 3 --connect-timeout 20 --max-time 900 --speed-limit 50000 --speed-time 60 -o "$F" "$u" && [ "$(stat -c %s "$F")" -gt 100000000 ] && xz -t "$F"; then break 2; fi
      echo "  failed ($(stat -c %s "$F" 2>/dev/null || echo 0) bytes)"; rm -f "$F"
    done
    sleep $((round * 20))
  done
  test -f "$F" || { echo "Blender could not be downloaded"; exit 1; }
  rm -rf ~/blender && mkdir -p ~/blender && tar -xJf "$F" -C ~/blender --strip-components=1 && rm -f "$F"
  PY=$(ls ~/blender/*/python/bin/python3.* | head -1); echo "python: $PY"
  "$PY" -m ensurepip >/dev/null 2>&1 || true
  "$PY" -m pip install -q pillow
fi
~/blender/blender --version | head -1
