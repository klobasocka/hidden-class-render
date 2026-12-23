#!/bin/bash
# the program that draws (stable-diffusion.cpp) and the model
set -x
nproc; free -g | head -2; grep -m1 -E "model name|CPU part" /proc/cpuinfo
M="$HOME/m"; mkdir -p "$M" "$HOME/sd"
(
  hf() { for k in 1 2 3; do curl -fsSL --retry 3 -o "$M/$2" "https://huggingface.co/$1" && return 0; sleep 4; done; return 1; }
  hf unsloth/FLUX.2-klein-4B-GGUF/resolve/main/flux-2-klein-4b-Q4_K_M.gguf dit.gguf &
  hf unsloth/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf llm.gguf &
  hf Comfy-Org/vae-text-encorder-for-flux-klein-4b/resolve/main/split_files/vae/flux2-vae.safetensors vae.safetensors &
  hf onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx depth.onnx &
  pip install -q --break-system-packages onnxruntime numpy pillow > /dev/null 2>&1 || pip install -q onnxruntime numpy pillow &
  wait
) &
D=$!
if [ "$(uname -m)" = x86_64 ]; then
  for t in $(gh release list -R leejet/stable-diffusion.cpp -L 6 --json tagName -q '.[].tagName'); do
    N=$(gh release view $t -R leejet/stable-diffusion.cpp --json assets -q '.assets[].name' | grep -iE 'linux|ubuntu' | grep -iE 'x86_64|x64' | grep -viE 'vulkan|cuda|rocm|sycl' | head -1)
    [ -n "$N" ] && gh release download $t -R leejet/stable-diffusion.cpp -p "$N" -D "$HOME/sd" --clobber && break
  done
  cd "$HOME/sd" && ls -la && (unzip -qo *.zip || tar xzf *.tar.gz || true)
fi
S=$(find "$HOME/sd" -type f \( -name sd-cli -o -name sd \) | head -1)
if [ -z "$S" ]; then
  cd "$HOME" && git clone -q --depth 1 --recursive --shallow-submodules https://github.com/leejet/stable-diffusion.cpp src && cd src && cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=ON > /dev/null && cmake --build build -j"$(nproc)" --target sd-cli 2>&1 | tail -2
  S=$(find "$HOME/src/build" -type f \( -name sd-cli -o -name sd \) | head -1)
fi
chmod +x "$S"; echo "$S" > "$HOME/sd.path"; wait $D; ls -la "$M"
