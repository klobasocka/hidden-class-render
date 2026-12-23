#!/bin/bash
set -x
sudo rm -rf /usr/share/dotnet /usr/local/lib/android /opt/ghc /usr/local/.ghcup /opt/hostedtoolcache/CodeQL & 
M="$HOME/m"; mkdir -p "$M" "$HOME/sd"; nproc; free -g | head -2; df -h / | tail -1
hf() { for k in 1 2 3; do curl -fsSL --retry 3 -o "$M/$2" "https://huggingface.co/$1" && return 0; sleep 4; done; return 1; }
( # a small ready file when somebody has made one, else the official one
python3 - > "$HOME/fw.txt" <<'PY'
import json, urllib.request
def get(u): return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"user-agent": "curl/8"}), timeout=60).read())
best = []
try:
    for m in get("https://huggingface.co/api/models?search=FastWan2.2-TI2V-5B&limit=40"):
        try: fs = get(f"https://huggingface.co/api/models/{m['id']}/tree/main?recursive=1")
        except Exception: continue
        for f in fs:
            p = f["path"].lower()
            if p.endswith(".gguf") and ("q4_0" in p or "q4_k" in p or "q5_k" in p or "q8_0" in p): best.append((0 if "q4_k_m" in p else 1 if "q4" in p else 2, f["size"], f"{m['id']}/resolve/main/{f['path']}"))
except Exception as e: pass
print(sorted(best)[0][2] if best else "")
PY
U=$(cat "$HOME/fw.txt"); echo "ready file: $U"
if [ -n "$U" ]; then hf "$U" fw.gguf; else hf FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers/resolve/main/transformer/diffusion_pytorch_model.safetensors fw.safetensors; fi ) &
hf city96/umt5-xxl-encoder-gguf/resolve/main/umt5-xxl-encoder-Q4_K_M.gguf t5.gguf &
hf Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/vae/wan2.2_vae.safetensors vae.safetensors &
curl -fsSL -o "$M/tae.safetensors" https://github.com/madebyollin/taehv/raw/main/safetensors/taew2_2.safetensors &
if [ "$(uname -m)" = x86_64 ]; then
  for t in $(gh release list -R leejet/stable-diffusion.cpp -L 6 --json tagName -q '.[].tagName'); do
    N=$(gh release view $t -R leejet/stable-diffusion.cpp --json assets -q '.assets[].name' | grep -iE 'linux|ubuntu' | grep -iE 'x86_64|x64' | grep -viE 'vulkan|cuda|rocm|sycl' | head -1)
    [ -n "$N" ] && gh release download $t -R leejet/stable-diffusion.cpp -p "$N" -D "$HOME/sd" --clobber && break
  done
  (cd "$HOME/sd" && (unzip -qo *.zip || tar xzf *.tar.gz || true))
fi
S=$(find "$HOME/sd" -type f \( -name sd-cli -o -name sd \) | head -1)
if [ -z "$S" ]; then
  (cd "$HOME" && git clone -q --depth 1 --recursive --shallow-submodules https://github.com/leejet/stable-diffusion.cpp src && cd src && cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=ON > /dev/null && cmake --build build -j"$(nproc)" --target sd-cli 2>&1 | tail -2)
  S=$(find "$HOME/src/build" -type f \( -name sd-cli -o -name sd \) | head -1)
fi
chmod +x "$S"; echo "$S" > "$HOME/sd.path"; wait; which ffmpeg || (sudo apt-get update -qq; sudo apt-get install -y -qq ffmpeg) > /dev/null 2>&1
if [ -f "$M/fw.safetensors" ]; then LD_LIBRARY_PATH=$(dirname "$S") "$S" -M convert -m "$M/fw.safetensors" -o "$M/fw.gguf" --type q4_0 2>&1 | tail -3; rm -f "$M/fw.safetensors"; fi
ls -la "$M"
