#!/bin/bash
# 装一次就行：Python 3.13、Blender 的 Python 包、手写字体、手的模型。都放在 ~/.lantern-tools，都从官方源拿
set -eo pipefail; H="$(cd "$(dirname "$0")" && pwd)"; T="${LANTERN_TOOLS:-$HOME/.lantern-tools}"; mkdir -p "$T"; cd "$T"
case "$(uname -sm)" in
  "Linux x86_64") U=uv-x86_64-unknown-linux-gnu;;
  "Darwin arm64") U=uv-aarch64-apple-darwin;;
  *) echo '这种电脑装不了 Blender 的 Python 包，要英特尔或 AMD 的 Linux，或者苹果芯片的 Mac'; exit 1;;
esac
for c in curl tar ffmpeg ffprobe; do command -v $c >/dev/null || { echo "缺 $c，先照 RECIPE.md 第 1 步装"; exit 1; }; done
if [ ! -e py/好了 ]; then
  # Blender 5.3 的包只认 Python 3.13，系统带的多半不是，用 uv 取一份，不动系统自带的
  [ -x uv/uv ] || { echo 下载 uv; rm -rf uv.tmp; mkdir uv.tmp; curl -sSfL --retry 3 https://github.com/astral-sh/uv/releases/download/0.14.0/$U.tar.gz | tar xz -C uv.tmp --strip-components=1; rm -rf uv; mv uv.tmp uv; }
  export UV_PYTHON_INSTALL_DIR="$T/python"
  echo '装 Python 和 Blender，要下好几百兆'
  rm -rf py; uv/uv venv -q --python 3.13 py
  uv/uv pip install -q --python py/bin/python --only-binary :all: bpy==5.3.1 numpy==2.5.5 scipy==1.18.1 pillow==13.0.0 numba==0.68.1 opencv-python-headless==5.1.0.95 OpenEXR==3.5.5 fonttools==4.69.1 brotli==1.2.1
  py/bin/python -c 'import bpy' || { echo 'Blender 打不开，多半是缺系统库，照 RECIPE.md 第 1 步装齐'; exit 1; }
  touch py/好了
fi
[ -e 手/right.glb ] || { echo '取手写字体和手的模型，要几分钟'; py/bin/python "$H/common/assets.py"; }
