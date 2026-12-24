#!/bin/bash
# 装工具，只装一次，都放在 ~/.beat-mv-tools，不动系统。系统工具和字体要先照 RECIPE.md 第 1 步装。
# 装到一半断了，再跑一次就接着装。
set -e; S="$(cd "$(dirname "$0")" && pwd)"; T="${MV_TOOLS:-$HOME/.beat-mv-tools}"; mkdir -p "$T"; cd "$T"
[ "$(uname -sm)" = "Linux x86_64" ] || { echo "这份只在 64 位英特尔、AMD 的 Linux 上跑过，这台是 $(uname -sm)"; exit 1; }
for t in curl xz ffmpeg ffprobe flock fc-list; do command -v $t >/dev/null || { echo "缺 $t，先照 RECIPE.md 第 1 步装系统工具"; exit 1; }; done
for f in "Unifont" "WenQuanYi Zen Hei" "Inter Display" "Liberation Sans"; do fc-list | grep -q "$f" || { echo "缺字体 $f，先照 RECIPE.md 第 1 步装"; exit 1; }; done
get(){ # 地址 校验码 存成什么
  [ -f "$3" ] && echo "$2  $3" | sha256sum -c --quiet 2>/dev/null && return 0
  echo "下载 $1"; curl -fL --retry 3 -sS -o "$3.part" "$1"; echo "$2  $3.part" | sha256sum -c --quiet; mv "$3.part" "$3"; }
if [ ! -x node/bin/node ]; then
  get https://nodejs.org/dist/v22.23.5/node-v22.23.5-linux-x64.tar.xz cdeb8670a0c81f51b4dc4ac61919f9b1ad917b304bf8221eb939570663d240f8 node.tar.xz
  rm -rf node.tmp; mkdir node.tmp; tar xJf node.tar.xz -C node.tmp --strip-components 1; mv node.tmp node; fi
if [ ! -x uv ]; then
  get https://github.com/astral-sh/uv/releases/download/0.14.0/uv-x86_64-unknown-linux-gnu.tar.gz 5ef099434875a9c9178db4c6d058b829f9b0619aaf9258ee38dec848acc216b9 uv.tar.gz
  tar xzf uv.tar.gz --strip-components 1; fi
export PATH="$T/node/bin:$PATH"
echo "装 Python 3.13 和 Blender 的 Python 版，四百多兆，慢一点"
[ -x venv/bin/python ] || ./uv venv -q --python 3.13 venv
./uv pip install -q --python venv/bin/python -r "$S/requirements.txt"
echo "装网页三维、字体和无界面浏览器"
mkdir -p npm; cp "$S/package.json" npm/; (cd npm && npm install --silent --no-audit --no-fund && node node_modules/playwright/cli.js install chromium)
(cd npm && node -e "require('playwright').chromium.launch().then(b=>b.close())") || { echo "浏览器开不起来，多半是系统库没装全，照 RECIPE.md 第 1 步最后一条装"; exit 1; }
venv/bin/python -c "import bpy, numba, scipy, skimage, PIL; print('Blender', bpy.app.version_string)" || { echo "Blender 开不起来，看上面缺哪个 .so，照 RECIPE.md 第 1 步补装"; exit 1; }
touch 装好了; echo "工具装好了"
