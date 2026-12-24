#!/bin/bash
# 装 Python 那边要用的东西，只装一次，放在 ~/.coffee-tools，不用 sudo。系统包照 RECIPE.md 第 1 步先装好
set -e; T="${COFFEE_TOOLS:-$HOME/.coffee-tools}"; mkdir -p "$T"
P="g++ libembree-dev ffmpeg python3-venv ca-certificates fonts-noto-cjk fonts-noto-cjk-extra fonts-jetbrains-mono libgl1 libegl1 libx11-6 libxext6 libxi6 libxrender1 libxfixes3 libxkbcommon0 libsm6 libice6"
for p in $P; do dpkg -s "$p" >/dev/null 2>&1 || miss="$miss $p"; done
[ -z "$miss" ] || { echo "系统工具没装全，先照 RECIPE.md 第 1 步装。缺：$miss"; exit 1; }
[ -x "$T/uv/bin/uv" ] || { rm -rf "$T/uv"; python3 -m venv "$T/uv"; "$T/uv/bin/pip" install -q uv==0.14.0; }
# 空中的数字是拿 Python 自带的代码训练小网络算出来的，bpy 也只认 3.13，所以版本写死
[ -x "$T/venv/bin/python" ] || "$T/uv/bin/uv" venv --python 3.13 "$T/venv"
"$T/uv/bin/uv" pip install --python "$T/venv/bin/python" bpy==5.3.1 numpy==2.5.5 scipy==1.18.1 numba==0.68.1 opencv-python-headless==5.1.0.95 pillow==13.0.0 trimesh==5.2.6
"$T/venv/bin/python" -c "import bpy,cv2,numba,scipy,PIL,trimesh; print('装好了')"
