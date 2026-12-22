# again CMD...: runs a command up to five times with a growing pause (a network that fails for a moment must not cost an episode).
again() {
  local i
  for i in 1 2 3 4 5; do
    if "$@"; then return 0; fi
    echo "attempt $i failed: $1 $2" >&2
    sleep $((i * i * 4))
  done
  return 1
}
