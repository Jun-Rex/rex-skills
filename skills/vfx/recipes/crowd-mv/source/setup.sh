#!/bin/bash
# 装工具，只装一次：Node、Python、无界面浏览器放在 ~/.crowd-mv-tools，三维库和字体放在这个文件夹的 node_modules。不动系统。
# ffmpeg 和系统库要先照 RECIPE.md 第 1 步装。装到一半断了，再跑一次就接着装。
set -e; S="$(cd "$(dirname "$0")" && pwd)"; T="${MV_TOOLS:-$HOME/.crowd-mv-tools}"; mkdir -p "$T"; cd "$T"
case "$(uname -sm)" in
  "Linux x86_64") N=linux-x64 NS=cdeb8670a0c81f51b4dc4ac61919f9b1ad917b304bf8221eb939570663d240f8 U=x86_64-unknown-linux-gnu US=5ef099434875a9c9178db4c6d058b829f9b0619aaf9258ee38dec848acc216b9;;
  "Darwin arm64") N=darwin-arm64 NS=d0c68c321161bb2c6483efea9a343010dea8e5e7f60d73c6a7eba140016d662f U=aarch64-apple-darwin US=9f29a3f22aff771cb5695eb5e3f77e359177e6d09ea0278b0aa3928ec6b63fb1;;
  *) echo "这种电脑没试过：$(uname -sm)"; exit 1;;
esac
for t in curl tar ffmpeg ffprobe; do command -v $t >/dev/null || { echo "缺 $t，先照 RECIPE.md 第 1 步装"; exit 1; }; done
ffmpeg -hide_banner -encoders 2>/dev/null | grep libx264 >/dev/null || { echo "这个 ffmpeg 出不了 mp4，照 RECIPE.md 第 1 步重装"; exit 1; }
sum(){ if command -v sha256sum >/dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1; }
get(){ [ -f "$3" ] && [ "$(sum "$3")" = "$2" ] && return 0; echo "下载 $1"; curl -fL --retry 3 -sS -o "$3.part" "$1"; [ "$(sum "$3.part")" = "$2" ] || { echo "下载的文件不对，再跑一次"; exit 1; }; mv "$3.part" "$3"; }
if [ ! -x node/bin/node ]; then
  get https://nodejs.org/dist/v22.23.5/node-v22.23.5-$N.tar.xz $NS node.tar.xz
  rm -rf node.tmp; mkdir node.tmp; tar xJf node.tar.xz -C node.tmp --strip-components 1; mv node.tmp node; fi
if [ ! -x uv ]; then get https://github.com/astral-sh/uv/releases/download/0.14.0/uv-$U.tar.gz $US uv.tar.gz; tar xzf uv.tar.gz --strip-components 1; fi
export PATH="$T/node/bin:$PATH"
echo "装 Python 和两个库"; [ -x venv/bin/python ] || ./uv venv -q --python 3.13 venv; ./uv pip install -q --python venv/bin/python -r "$S/requirements.txt"
echo "装三维库、字体和无界面浏览器"; cd "$S"; npm ci --silent --no-audit --no-fund; node node_modules/playwright/cli.js install chromium
node -e "import('playwright').then(async m=>{const b=await m.default.chromium.launch();await b.close()}).catch(e=>{console.error(String(e).slice(0,600));process.exit(1)})" || { echo "浏览器开不起来，多半是系统库没装全，照 RECIPE.md 第 1 步补装"; exit 1; }
touch "$T/装好了"; echo "工具装好了"
