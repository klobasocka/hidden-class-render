# again CMD...: runs a command up to five times with a growing pause (a network that fails for a moment must not cost an episode).
again() {
  local i
  for i in 1 2 3 4 5; do
    if "$@"; then return 0; fi
    echo "attempt $i failed: $1 ${2:-}" >&2
    sleep $((i * i * ${HC_WAIT:-4}))
  done
  return 1
}

# alive CMD...: runs a program; when it was killed (out of memory, a crash inside a library) it runs once more. A fault it told about is final.
alive() {
  local c=0
  "$@" || c=$?
  if [ "$c" -ge 128 ]; then
    echo "stopped by signal $((c - 128)): once more" >&2
    sleep "${HC_WAIT:-4}"
    c=0
    "$@" || c=$?
  fi
  return "$c"
}

# pips PACKAGE...: the versions that are known to work together (.github/constraints.txt); the newest ones if those cannot be had.
pips() {
  local list="${GITHUB_WORKSPACE:-.}/.github/constraints.txt" i
  if [ -s "$list" ]; then
    for i in 1 2 3; do
      if pip install -q -c "$list" "$@"; then return 0; fi
      sleep "${HC_WAIT:-4}"
    done
    echo "the known versions could not be installed, taking the newest ones" >&2
  fi
  again pip install -q "$@"
}

# the draft release of this run: made once (a lost answer of GitHub must not stop the second try)
make_release() {
  gh release view "$TAG" -R "$GITHUB_REPOSITORY" >/dev/null 2>&1 ||
    gh release create "$TAG" --draft --title "$TAG" --notes "work files of one episode (removed when it is done)" -R "$GITHUB_REPOSITORY"
}
