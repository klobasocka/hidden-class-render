# Nothing here may wait for ever: every command has a time limit, is tried again, and has a way round when it does not come at all.

# limit SECONDS CMD...: a program that does not end is stopped (a function of these scripts runs as it is)
limit() {
  local s="$1"; shift
  if [ "$(type -t "$1")" = file ]; then timeout -k 20 "$s" "$@"; else "$@"; fi
}

# again CMD...: runs a command up to five times with a growing pause (a network that fails for a moment must not cost an episode).
again() {
  local i
  for i in 1 2 3 4 5; do
    if limit "${HC_LIMIT:-900}" "$@"; then return 0; fi
    echo "attempt $i failed: $1 ${2:-}" >&2
    sleep $((i * i * ${HC_WAIT:-4}))
  done
  return 1
}

# alive SECONDS CMD...: runs a program; when it was killed (out of memory, a crash inside a library) or did not end in time it runs once
# more. A fault it told about is final.
alive() {
  local c=0 s="$1"; shift
  limit "$s" "$@" || c=$?
  if [ "$c" -ge 124 ] && [ "$c" -ne 126 ] && [ "$c" -ne 127 ]; then
    if [ "$c" -eq 124 ]; then echo "it did not end in $s s: once more" >&2; else echo "stopped by signal $((c - 128)): once more" >&2; fi
    sleep "${HC_WAIT:-4}"
    c=0
    limit "$s" "$@" || c=$?
  fi
  return "$c"
}

# pips PACKAGE...: the versions that are known to work together (.github/constraints.txt); the newest ones if those cannot be had.
pips() {
  local list="${GITHUB_WORKSPACE:-.}/.github/constraints.txt" i
  if [ -s "$list" ]; then
    for i in 1 2 3; do
      if limit 900 pip install -q -c "$list" "$@"; then return 0; fi
      sleep "${HC_WAIT:-4}"
    done
    echo "the known versions could not be installed, taking the newest ones" >&2
  fi
  again pip install -q "$@"
}

# apts PACKAGE...: programs of the system. The shop of the system can hang for half an hour (it did on 23 December): two minutes and a half,
# a second try with a fresh list, and then on without them - whoever needs one has a way round.
apts() {
  local o="-o DPkg::Lock::Timeout=60 -o Acquire::http::Timeout=20 -o Acquire::https::Timeout=20 -o Acquire::Retries=2"
  local run="sudo env DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=a timeout -k 10"       # (the limit runs as root: nobody else may stop a program of root)
  if $run 150 apt-get $o install -y -qq "$@" </dev/null >/dev/null 2>&1; then return 0; fi
  echo "apt: once more ($*)" >&2
  sudo pkill -9 -x apt-get >/dev/null 2>&1 || true
  $run 90 apt-get $o update -qq </dev/null >/dev/null 2>&1 || true
  $run 150 apt-get $o install -y -qq "$@" </dev/null >/dev/null 2>&1 || echo "apt: not installed: $*" >&2
  return 0
}

# films: ffmpeg and ffprobe. From the system; when it does not give them, the ffmpeg that comes with imageio, and a small ffprobe of our own.
films() {
  if ! command -v ffmpeg >/dev/null || ! command -v ffprobe >/dev/null; then apts ffmpeg; fi
  if command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null; then return 0; fi
  local bin="$HOME/hc-bin"
  mkdir -p "$bin"
  if ! command -v ffmpeg >/dev/null; then ln -sf "$(python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')" "$bin/ffmpeg"; fi
  if ! command -v ffprobe >/dev/null; then install -m 755 "$GITHUB_WORKSPACE/.github/ffprobe.py" "$bin/ffprobe"; fi
  export PATH="$bin:$PATH"
  echo "ffmpeg of our own: $(ffmpeg -version | head -1)"
}

# the draft release of this run: made once (a lost answer of GitHub must not stop the second try)
make_release() {
  gh release view "$TAG" -R "$GITHUB_REPOSITORY" >/dev/null 2>&1 ||
    gh release create "$TAG" --draft --title "$TAG" --notes "work files of one episode (removed when it is done)" -R "$GITHUB_REPOSITORY"
}
