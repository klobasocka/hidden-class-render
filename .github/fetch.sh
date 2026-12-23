#!/usr/bin/env bash
# Gets this video's job from the Hidden Class site. GitHub's OIDC token proves to the site that this machine
# belongs to a run of this repository's render workflow; nothing secret is stored in this repository.
# A site or a network that is away for a few minutes is asked again (up to about a quarter of an hour).
set -euo pipefail
: "${SITE:?}" "${VIDEO:?}"
OK="" NO=0 W="${HC_WAIT:-4}"
for pause in 0 1 3 7 15 30 60 90; do
  sleep $((pause * W))
  JWT=$(curl -sS --fail-with-body --connect-timeout 20 --max-time 60 -H "Authorization: bearer $ACTIONS_ID_TOKEN_REQUEST_TOKEN" "$ACTIONS_ID_TOKEN_REQUEST_URL&audience=$SITE" \
    | python3 -c 'import json,sys;print(json.load(sys.stdin)["value"])' 2>/dev/null) || { echo "no identity token yet"; continue; }
  [ -n "$JWT" ] || continue
  echo "::add-mask::$JWT"
  rm -f "$RUNNER_TEMP/run.py"
  CODE=$(curl -sS --connect-timeout 20 --max-time 180 -A "HiddenClassStudio/1.0 (+github)" -X POST "$SITE/api/render/job" \
    -H "authorization: Bearer $JWT" -H "content-type: application/json" -d "{\"video\":\"$VIDEO\"}" -o "$RUNNER_TEMP/run.py" -w '%{http_code}') || CODE=000
  if [ "$CODE" = 200 ] && grep -q "b64decode(" "$RUNNER_TEMP/run.py"; then OK=1; break; fi
  echo "the site did not give the job ($CODE):"; head -c 300 "$RUNNER_TEMP/run.py" 2>/dev/null || true; echo
  # "no such job", "belongs to another run": the site means it - asked once more, then it is the end
  case "$CODE" in 401|403|404|409) NO=$((NO + 1)); if [ "$NO" -ge 2 ]; then exit 1; fi ;; esac
done
[ -n "$OK" ] || { echo "the job could not be fetched"; exit 1; }
# the job's own token must never show in the public log
TOKEN=$(python3 - <<'PY'
import base64, json, os, re
src = open(os.environ["RUNNER_TEMP"] + "/run.py").read(400000)
m = re.search(r"b64decode\('([^']+)'\)", src)
print(json.loads(base64.b64decode(m.group(1)))["token"] if m else "")
PY
)
if [ -n "$TOKEN" ]; then echo "::add-mask::$TOKEN"; fi
# The 3D program itself (pipeline/produce3d.py, the same file the site serves at /pipeline/produce3d.py) is taken from this
# repository when it is here, so a newer engine works even before the site is published again. The job line stays the site's.
ENGINE="$GITHUB_WORKSPACE/pipeline/produce3d.py"
if [ -f "$ENGINE" ] && grep -q "one 3D episode of a series" "$RUNNER_TEMP/run.py"; then
  python3 - "$RUNNER_TEMP/run.py" "$ENGINE" <<'PY'
import sys
run, engine = sys.argv[1], sys.argv[2]
src = open(run, encoding="utf-8").read()
cut = src.index("\n# Hidden Class studio")
open(run, "w", encoding="utf-8").write(src[:cut + 1] + open(engine, encoding="utf-8").read())
print("engine from this repository:", engine)
PY
fi
echo "job ready ($(wc -c < "$RUNNER_TEMP/run.py") bytes)"
