#!/bin/bash
# 装工具（只装一次，装在 ~/.thank-you-me-tools，不动系统里别的东西）：uv、Python 3.13、Blender 的 Python 版、字体
set -e -o pipefail; T="${THANKYOU_TOOLS:-$HOME/.thank-you-me-tools}"; mkdir -p "$T"; cd "$T"
for c in curl ffmpeg ffprobe; do command -v $c >/dev/null || { echo "缺 $c，先照 RECIPE.md 第 1 步装系统工具"; exit 1; }; done
P="$(uname -s)-$(uname -m)"
case "$P" in
  Linux-x86_64) B=5.2.6;;    # 整条片子用这一版渲过
  Darwin-arm64) B=5.3.1;;    # 苹果芯片的 Mac 上用这一版试过几张
  *) echo "这种电脑（$P）装不了 Blender 的 Python 版，换 64 位英特尔或 AMD 的 Linux"; exit 1;;
esac
V="bpy==$B numpy==2.5.5 scipy==1.18.1 numba==0.68.1 pillow==13.0.0 soundfile==0.14.0 opencv-python-headless==5.1.0.95"
if [ "$(cat 装好了 2>/dev/null)" != "$V" ]; then
  echo "第一次用，正在下载工具，要几分钟，看着不动也别再开一份"
  export UV_PYTHON_INSTALL_DIR="$T/python"
  [ -x uv ] || { curl -fsSL https://astral.sh/uv/0.12.24/install.sh -o uv-install.sh; UV_UNMANAGED_INSTALL="$T" sh uv-install.sh; }
  ./uv venv -q --clear --managed-python --python 3.13.16 venv
  ./uv pip install -q --no-cache --python venv/bin/python $V
  venv/bin/python -c 'import bpy, numba, scipy, cv2, soundfile, PIL' || { echo 'Blender 打不开。上面写着缺哪个 lib…so，就是系统工具没装全，照 RECIPE.md 第 1 步补'; exit 1; }
  echo "$V" > 装好了; echo "工具装好了"
fi
# 霞鹜文楷 TC 粗体，简体字也全。钉死在 Google Fonts 仓库的一个版本上
F=LXGWWenKaiTC-Bold.ttf
[ -s $F ] || { curl -fsSL "https://raw.githubusercontent.com/google/fonts/1eebfb52bde9bff564f1502304a08d7f5057038e/ofl/lxgwwenkaitc/$F" -o $F.tmp; mv $F.tmp $F; }
