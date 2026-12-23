#!/usr/bin/env bash
# Stands in front of the real gh in the chain test: the upload of the finished video fails twice, the listing of releases once.
N="$RUNNER_TEMP/gh_calls"; REAL="${REAL_GH:-/usr/bin/gh}"
case "$*" in
  *"release upload"*final.mp4*) K=upload; LIMIT=2 ;;
  *"api --paginate"*releases*) K=list; LIMIT=1 ;;
  *) exec "$REAL" "$@" ;;
esac
C=$(($(cat "$N.$K" 2>/dev/null || echo 0) + 1)); echo "$C" > "$N.$K"
if [ "$C" -le "$LIMIT" ]; then echo "HTTP 502: Bad gateway (test, $K $C)" >&2; exit 1; fi
exec "$REAL" "$@"
