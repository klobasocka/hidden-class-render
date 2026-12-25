#!/usr/bin/env bash
# A free open model (gpt-oss-20b, Apache 2.0) on this very machine: it writes when the free AI of the site is used up for today or
# when the member has no account of his own. Slow (about seven words a second), but without any limit.
set -uo pipefail
source "$GITHUB_WORKSPACE/.github/again.sh"
sudo rm -rf /usr/share/dotnet /usr/local/lib/android /opt/ghc /usr/local/.ghcup /opt/hostedtoolcache/CodeQL || true
df -h / | tail -1; free -g | head -2
cd "$RUNNER_TEMP" && mkdir -p ll
# the names of the files change now and then: the plain x64 build for Linux, whatever it is called today
for t in "" $(gh release list -R ggml-org/llama.cpp -L 8 --json tagName -q '.[].tagName'); do
  NAMES=$(gh release view $t -R ggml-org/llama.cpp --json assets -q '.assets[].name' || true)
  N=$(echo "$NAMES" | grep -iE 'ubuntu|linux' | grep -iE 'x64|x86_64|amd64' | grep -viE 'vulkan|cuda|sycl|rocm|hip|openvino|opencl|kompute|cann|musa|arm|aarch' | head -1)
  if [ -n "$N" ]; then gh release download $t -R ggml-org/llama.cpp -p "$N" -D ll --clobber && break; fi
done
( cd ll; for f in *.tar.gz *.tgz; do [ -f "$f" ] && tar xzf "$f"; done; for f in *.tar.xz; do [ -f "$f" ] && tar xJf "$f"; done; for f in *.tar.zst; do [ -f "$f" ] && tar --zstd -xf "$f"; done; for f in *.zip; do [ -f "$f" ] && unzip -q "$f"; done; true )
S=$(find "$PWD/ll" -name llama-server -type f | head -1); echo "server: $S"; [ -n "$S" ] || exit 1; chmod +x "$S"
python3 - > "$RUNNER_TEMP/url.txt" <<'PY'
import json, sys, urllib.request
for repo in ("ggml-org/gpt-oss-20b-GGUF", "unsloth/gpt-oss-20b-GGUF"):
    try:
        fs = json.loads(urllib.request.urlopen(f"https://huggingface.co/api/models/{repo}/tree/main", timeout=60).read())
        fs = sorted((f["size"], f["path"]) for f in fs if f["path"].endswith(".gguf") and f["size"] > 9e9)
        if fs:
            print(f"https://huggingface.co/{repo}/resolve/main/{fs[0][1]}"); break
    except Exception as e:
        print(repo, repr(e)[:200], file=sys.stderr)
PY
U=$(cat "$RUNNER_TEMP/url.txt"); echo "model: $U"; [ -n "$U" ] || exit 1
for i in 1 2 3 4; do curl -fsSL --retry 5 -C - -o "$RUNNER_TEMP/model.gguf" "$U" && break; sleep 10; done; ls -la "$RUNNER_TEMP/model.gguf"
LD_LIBRARY_PATH="$(dirname "$S")" nohup "$S" -m "$RUNNER_TEMP/model.gguf" -c 26000 -np 1 -t "$(nproc)" --jinja --host 127.0.0.1 --port 8080 > "$RUNNER_TEMP/server.txt" 2>&1 &
for i in $(seq 1 90); do sleep 5; if curl -fsS http://127.0.0.1:8080/health; then echo " ready after $((i * 5)) s"; exit 0; fi; done
tail -40 "$RUNNER_TEMP/server.txt"; exit 1
