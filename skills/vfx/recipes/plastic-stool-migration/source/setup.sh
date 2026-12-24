#!/bin/bash
# 装 Python 那边要用的东西，只装一次，放在 ~/.stool-tools，不用 sudo。系统包照 RECIPE.md 第 1 步先装好
#   bash setup.sh         渲染要用的
#   bash setup.sh 配音    另外下载电脑念话的模型，365 MB。十句旁白和喊声都自己录好了就用不着
set -e; export LC_ALL=C.UTF-8; T="${S:-$HOME/.stool-tools}"; mkdir -p "$T"
P="g++ libembree-dev ffmpeg fonts-noto-cjk curl ca-certificates bzip2 util-linux python3-venv"
for p in $P; do dpkg -s "$p" >/dev/null 2>&1 || miss="$miss $p"; done
[ -z "$miss" ] || { echo "系统工具没装全，先照 RECIPE.md 第 1 步装。缺：$miss"; exit 1; }
[ -x "$T/uv/bin/uv" ] || { rm -rf "$T/uv"; python3 -m venv "$T/uv"; "$T/uv/bin/pip" install -q uv==0.14.0; }
[ -x "$T/venv/bin/python" ] || "$T/uv/bin/uv" venv --python 3.13 "$T/venv"          # bpy 只认 3.13
# bpy 只借它带的降噪库 Open Image Denoise 和 oneTBB，不用 Blender 渲染
"$T/uv/bin/uv" pip install --python "$T/venv/bin/python" numpy==2.5.5 scipy==1.18.1 numba==0.68.1 opencv-python-headless==5.1.0.95 pillow==13.0.0 soundfile==0.14.0 bpy==5.3.1 sherpa-onnx==2.0.4
K="$T/kokoro-multi-lang-v1_1"
if [ "$1" = 配音 ] && [ ! -d "$K" ]; then
  echo "下载配音模型，365 MB"; z="$T/kokoro.tar.bz2"
  [ "$(stat -c %s "$z" 2>/dev/null)" = 364855331 ] || curl -fL --retry 4 -C - -sS -o "$z" https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/kokoro-multi-lang-v1_1.tar.bz2
  rm -rf "$T/解开"; mkdir "$T/解开"; tar -xjf "$z" -C "$T/解开"; mv "$T/解开/kokoro-multi-lang-v1_1" "$K"; rm -rf "$z" "$T/解开"     # 整个解完才挪过去
fi
cd "$(dirname "$0")"; S="$T" "$T/venv/bin/python" -c 'import scipy, numba, cv2, PIL, soundfile, sherpa_onnx, rt; rt.Renderer(); print("装好了，渲染器能打开")'
