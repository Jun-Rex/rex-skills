#!/bin/bash
# 装工具、编引擎。做过的会跳过。放在 ~/.reverse-clock-tools。
#   bash setup.sh          渲染要的
#   bash setup.sh song     给歌找拍子、配歌要的
#   bash setup.sh lyrics   歌词字幕要的，下载约 490 MB
set -eo pipefail
H="$(cd "$(dirname "$0")" && pwd)"; W="${RC_HOME:-$HOME/.reverse-clock-tools}"; mkdir -p "$W"
say(){ echo "$(date +%H:%M:%S) $*"; }
sha(){ if command -v sha256sum >/dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -c1-64; }
que=""; for t in python3 curl tar bzip2 ffmpeg ffprobe; do command -v $t >/dev/null || que="$que $t"; done
[ -z "$que" ] || { echo "缺这些，先装好再跑：$que（Ubuntu：sudo apt-get install -y python3-venv curl bzip2 g++ ffmpeg）"; exit 1; }
python3 -c 'import sys; sys.exit(not (3,12)<=sys.version_info[:2]<=(3,14))' || { echo "python3 要 3.12 到 3.14，现在是 $(python3 -V)"; exit 1; }
# get 存到哪 校验码 网址：校验码对上了才算下完
get(){ [ -s "$1" ] && return 0; curl -fL -sS --retry 3 --connect-timeout 20 -o "$1.part" "$3" && [ "$(sha "$1.part")" = "$2" ] && { mv "$1.part" "$1"; say "下载好 $(basename "$1")"; return 0; }
  echo "下载不了 $(basename "$1")，多半是网络不通，换个网络再跑同一条命令"; exit 1; }
# pips 装到哪 说明 包…
pips(){ local v="${W:?}/${1:?}" d="$2"; shift 2; [ -f "$v/ok" ] && return 0; say "$d，要几分钟"; [ -x "$v/bin/pip" ] || python3 -m venv --clear "$v"
  "$v/bin/pip" install -q --disable-pip-version-check "$@"; touch "$v/ok"; }
# unpack 压缩包 解到哪 去掉几层外壳：没解完就没有 ok，下次重解，直接盖过去
unpack(){ local d="${W:?}/${2:?}"; [ -f "$d/ok" ] && return 0; mkdir -p "$d"; tar xf "$1" -C "$d" --strip-components="$3"; touch "$d/ok"; }
if [ "$1" = song ] || [ "$1" = lyrics ]; then
  pips song-venv "装给歌找拍子的 Python 库" numpy==2.5.5 scipy==1.18.1 soundfile==0.14.0 librosa==0.11.0
  [ "$1" = song ] && exit 0
  pips lyrics-venv "装对歌词的 Python 库" numpy==2.5.5 scipy==1.18.1 soundfile==0.14.0 librosa==0.11.0 onnxruntime==1.32.0 kaldi_native_fbank==1.24.0 sherpa-onnx-core==2.0.4 sherpa_onnx==2.0.4 pillow==13.0.0 fonttools==4.69.1 brotli==1.2.1
  R=https://github.com/k2-fsa/sherpa-onnx/releases/download; A=sherpa-onnx-spleeter-2stems-int8; B=sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17
  get "$W/$A.tar.bz2" c5dc8edfa08cc9a6d82670fcca15cfe671e446385e1a28c9da8c1816d238ea17 $R/source-separation-models/$A.tar.bz2; unpack "$W/$A.tar.bz2" $A 1
  get "$W/$B.tar.bz2" 7d1efa2138a65b0b488df37f8b89e3d91a60676e416f515b952358d83dfd347e $R/asr-models/$B.tar.bz2; unpack "$W/$B.tar.bz2" $B 1
  if [ ! -s "$W/serif900.ttf" ]; then
    get "$W/serif.tgz" 44e5a83c028dc0f532034d02eb9c7e7806364be60fdbda6b66b9d2a969536e97 https://registry.npmjs.org/@fontsource/noto-serif-sc/-/noto-serif-sc-5.3.2.tgz
    mkdir -p "$W/serif"; tar xzf "$W/serif.tgz" -C "$W/serif" package/files/noto-serif-sc-chinese-simplified-900-normal.woff2
    "$W/lyrics-venv/bin/python" -c 'import os,sys; from fontTools.ttLib import TTFont; w=sys.argv[1]; f=TTFont(w+"/serif/package/files/noto-serif-sc-chinese-simplified-900-normal.woff2"); f.flavor=None; f.save(w+"/serif.part"); os.replace(w+"/serif.part",w+"/serif900.ttf")' "$W"; say "字体好了"
  fi
  exit 0
fi
[ "$(uname -s)-$(uname -m)" = Linux-x86_64 ] || { echo "渲染只能在英特尔或 AMD 处理器的 64 位 Linux 上跑，这台是 $(uname -s) $(uname -m)"; exit 1; }
command -v g++ >/dev/null || { echo "缺 g++，先装：sudo apt-get install -y g++"; exit 1; }
pips venv "第一次用，先装 Python 库" numpy==2.5.5 scipy==1.18.1 numba==0.68.1 opencv-python-headless==5.1.0.95 scikit-image==0.26.0
get "$W/embree.tar.gz" cb3d4402537fc9165c76c3316b8953dcfea523cd1eaf588e2de7639864ee3c57 https://github.com/RenderKit/embree/releases/download/v4.4.0/embree-4.4.0.x86_64.linux.tar.gz; unpack "$W/embree.tar.gz" embree 0
if [ ! "$W/libmo.so" -nt "$H/mo.cpp" ]; then
  E="$W/embree"; g++ -O3 -march=native -ffast-math -fopenmp -shared -fPIC -std=c++17 "$H/mo.cpp" -I"$E/include" -L"$E/lib" -lembree4 -ltbb -Wl,-rpath,"$E/lib" -o "$W/libmo.new"
  mv "$W/libmo.new" "$W/libmo.so"; say "渲染器编译好了"
fi
