#!/usr/bin/env bash
# Gets this video's job from the Hidden Class site. GitHub's OIDC token proves to the site that this machine
# belongs to a run of this repository's render workflow; nothing secret is stored in this repository.
set -euo pipefail
: "${SITE:?}" "${VIDEO:?}"
JWT=$(curl -sS --fail-with-body -H "Authorization: bearer $ACTIONS_ID_TOKEN_REQUEST_TOKEN" "$ACTIONS_ID_TOKEN_REQUEST_URL&audience=$SITE" \
  | python3 -c 'import json,sys;print(json.load(sys.stdin)["value"])')
echo "::add-mask::$JWT"
curl -sS --fail-with-body --retry 3 -A "HiddenClassStudio/1.0 (+github)" -X POST "$SITE/api/render/job" \
  -H "authorization: Bearer $JWT" -H "content-type: application/json" -d "{\"video\":\"$VIDEO\"}" -o "$RUNNER_TEMP/run.py" \
  || { echo "the site did not give the job:"; head -c 300 "$RUNNER_TEMP/run.py"; exit 1; }
# the job's own token must never show in the public log
TOKEN=$(python3 - <<'PY'
import base64, json, os, re
src = open(os.environ["RUNNER_TEMP"] + "/run.py").read(400000)
m = re.search(r"b64decode\('([^']+)'\)", src)
print(json.loads(base64.b64decode(m.group(1)))["token"] if m else "")
PY
)
if [ -n "$TOKEN" ]; then echo "::add-mask::$TOKEN"; fi
echo "job ready ($(wc -c < "$RUNNER_TEMP/run.py") bytes)"
