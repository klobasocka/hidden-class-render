#!/usr/bin/env bash
# What the drawing needs: the drawing library, sound, the voices (Kokoro, Apache 2.0) and ffmpeg.
set -euo pipefail
source "$GITHUB_WORKSPACE/.github/again.sh"
pips numpy scipy skia-python opencv-python-headless kokoro-onnx praat-parselmouth soundfile
bash "$GITHUB_WORKSPACE/.github/skia.sh"
films
V="${HC_VOICES:-$HOME/hc-voices}"
mkdir -p "$V"
for f in kokoro-v1.0.onnx voices-v1.0.bin; do
  [ -s "$V/$f" ] && continue
  again curl -fsSL --connect-timeout 20 --max-time 600 -o "$V/$f.part" "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f"
  mv "$V/$f.part" "$V/$f"
done
{ echo "HC_VOICES=$V"; [ -d "$HOME/hc-lib" ] && echo "LD_LIBRARY_PATH=$HOME/hc-lib"; [ -d "$HOME/hc-bin" ] && echo "PATH=$HOME/hc-bin:$PATH"; true; } >> "$GITHUB_ENV"
echo "the machine is ready: $(nproc) processors"
