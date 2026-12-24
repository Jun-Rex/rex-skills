#!/bin/bash
# 装一次就行：Python 依赖、Embree、OIDN、字体，编译渲染器。都放在 ~/.city-tools，都从官方地址拿
set -eo pipefail; H="$(cd "$(dirname "$0")" && pwd)"; T="${CITY_TOOLS:-$HOME/.city-tools}"; mkdir -p "$T"; cd "$T"
[ "$(uname -sm)" = "Linux x86_64" ] || { echo '只能在英特尔或 AMD 处理器的 Linux 上跑'; exit 1; }
for c in python3 g++ curl tar gzip ffmpeg ffprobe; do command -v $c >/dev/null || { echo "缺 $c，先照 RECIPE.md 第 1 步装系统工具"; exit 1; }; done
if [ ! -e py/好了 ]; then
  rm -rf py; python3 -m venv py || { echo '建不了 Python 环境：照 RECIPE.md 第 1 步装 python3-venv，Python 要 3.12 以上'; exit 1; }
  py/bin/pip install -q --only-binary=:all: numpy==2.5.5 scipy==1.18.1 scikit-image==0.26.0 pillow==13.0.0 numba==0.68.1 opencv-python-headless==5.1.0.95
  touch py/好了
fi
# 先解到旁边，整个好了再改名，下到一半断了不会当成装好了
unpack(){ [ -d "$1" ] && return; echo "下载 $1"; rm -rf "$1.tmp"; mkdir "$1.tmp"; curl -sSfL --retry 3 "$2" | tar xz -C "$1.tmp" $3; mv "$1.tmp" "$1"; }
unpack embree https://github.com/RenderKit/embree/releases/download/v4.4.0/embree-4.4.0.x86_64.linux.tar.gz
unpack oidn https://github.com/RenderKit/oidn/releases/download/v2.3.3/oidn-2.3.3.x86_64.linux.tar.gz --strip-components=1
mkdir -p fonts
for f in Serif2.003/Serif/SubsetOTF/SC/NotoSerifSC-Bold.otf Sans2.004/Sans/SubsetOTF/SC/NotoSansSC-Medium.otf Sans2.004/Sans/SubsetOTF/SC/NotoSansSC-Bold.otf; do
  b=fonts/$(basename $f); [ -s $b ] || { curl -sSfL --retry 3 -o $b.tmp https://raw.githubusercontent.com/notofonts/noto-cjk/$f; mv $b.tmp $b; }
done
# 按这台电脑的处理器编译。换了电脑，删掉 libcity.so 重来
if [ ! -e libcity.so ] || [ "$H/engine/engine.cpp" -nt libcity.so ]; then
  echo 编译渲染器
  g++ -O3 -march=native -ffast-math -fno-finite-math-only -std=c++17 -shared -fPIC "$H/engine/engine.cpp" -Iembree/include -Ioidn/include -Lembree/lib -Loidn/lib -lembree4 -lOpenImageDenoise -Wl,-rpath,"$T/embree/lib" -Wl,-rpath,"$T/oidn/lib" -lpthread -o libcity.tmp.so
  mv libcity.tmp.so libcity.so
fi
