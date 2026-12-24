#!/bin/bash
# 装工具（只装一次，装在 ~/.dive-tools）：ISPC、Embree、OIDN 来自 conda-forge，字体来自 Ubuntu 官方源
set -e; T="${DIVE_TOOLS:-$HOME/.dive-tools}"; mkdir -p "$T"; cd "$T"
P="curl bzip2 fonts-noto-cjk fonts-inter libpng-dev g++ ffmpeg python3-pip"   # curl 和 bzip2 用来下载、解开 micromamba
dpkg -s $P >/dev/null 2>&1 || { [ "$(id -u)" = 0 ] || { echo '系统工具没装全，先照 RECIPE.md 第 1 步装'; exit 1; }; apt-get update -q; apt-get install -y -q $P; }
[ -x bin/micromamba ] || curl -sSL https://conda.anaconda.org/conda-forge/linux-64/micromamba-2.0.5-0.tar.bz2 | tar xj bin/micromamba
[ -x env/bin/ispc ] || ./bin/micromamba create -y -q -p "$T/env" -c conda-forge embree=4.5.0 openimagedenoise=2.5.1 ispc=1.32.0
python3 -m pip install -q --break-system-packages numpy scipy pillow fonttools mapbox_earcut
[ -s /usr/share/fonts/opentype/inter/InterDisplay-Bold.otf ] || { echo '缺 InterDisplay-Bold.otf：系统带的 fonts-inter 太旧，换 Ubuntu 24.04 再跑'; exit 1; }
