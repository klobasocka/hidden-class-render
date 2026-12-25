#!/usr/bin/env bash
# The drawing library (skia) asks for two system libraries it does not need here. From the system; when the system does not give them,
# two empty ones of our own do as well.
source "${GITHUB_WORKSPACE:-.}/.github/again.sh"
python -c "import skia" 2>/dev/null && { echo "skia: ready"; exit 0; }
apts libegl1 libgl1 libfontconfig1
python -c "import skia" 2>/dev/null && { echo "skia: ready (system libraries)"; exit 0; }
D="$HOME/hc-lib"; mkdir -p "$D"
for i in 1 2 3 4 5 6; do
  L=$(python -c "import skia" 2>&1 | grep -oE 'lib[A-Za-z0-9_+-]+\.so(\.[0-9]+)*' | head -1)
  [ -n "$L" ] || break
  echo "int hc_nothing(void) { return 0; }" > "$D/e.c" && gcc -shared -fPIC -Wl,-soname,"$L" -o "$D/$L" "$D/e.c"
  export LD_LIBRARY_PATH="$D:${LD_LIBRARY_PATH:-}"
done
python -c "import skia" && { [ -n "${GITHUB_ENV:-}" ] && echo "LD_LIBRARY_PATH=$LD_LIBRARY_PATH" >> "$GITHUB_ENV"; echo "skia: ready (libraries of our own)"; }
