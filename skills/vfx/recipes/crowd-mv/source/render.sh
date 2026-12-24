#!/bin/bash
# 一条命令从歌到成片：bash render.sh 片子的文件夹 。文件夹里要有 设置.json 。
# 断了再跑同一条命令，渲好的帧跳过，接着渲。QUICK=1 出 480×270、每秒 6 张的小样。ESTIMATE=1 只渲几张正片，估整条要多久。
# WORKERS=3 开几个浏览器一起渲，不写就是核数的一半。
S="$(cd "$(dirname "$0")" && pwd)"; [ -f "$1/设置.json" ] || { echo "用法：bash render.sh 片子的文件夹（里面要有 设置.json）"; exit 1; }
P="$(cd "$1" && pwd)"; cd "$S"; T="${MV_TOOLS:-$HOME/.crowd-mv-tools}"
if [ -n "$QUICK" ]; then O="$P/小样"; A="--size 480x270 --q draft --step 4 --timeout 600"; export MV_STEP=4; else O="$P/正片"; A="--timeout 1200"; export MV_STEP=1; fi
export MV_WORK="$O/工作" MV_OUT="$O" PATH="$T/venv/bin:$T/node/bin:$PATH" PYTHONDONTWRITEBYTECODE=1; mkdir -p "$MV_WORK" "$O/成品" "$O/检查" "$T"
C=$(getconf _NPROCESSORS_ONLN); W=${WORKERS:-$((C / 2 > 0 ? C / 2 : 1))}
LOCK="$T/在跑"; if [ -f "$LOCK" ] && kill -0 "$(cat "$LOCK")" 2>/dev/null; then echo "已经有一个在跑，等它跑完"; exit 1; fi; echo $$ > "$LOCK"; trap 'rm -f "$LOCK"' EXIT
[ -f "$T/装好了" ] && [ -d node_modules/three ] || { echo "第一次用，先装工具，要下载一阵，这会儿没有新图是正常的"; bash setup.sh || exit 1; }
rm -f "$O/完成" "$O/失败"; no(){ echo "$1" > "$O/失败"; echo "!! $1 没成，原因在上面"; exit 1; }
echo "== 听歌、排镜头 $(date +%T)"; python tools/plan.py "$P" || no 听歌
if [ -n "$ESTIMATE" ]; then node tools/render.mjs $A --workers "$W" --estimate; exit $?; fi
ok=; for i in 1 2 3; do echo "== 渲染 第 $i 次 $(date +%T)"; node tools/render.mjs $A --workers "$W" && { ok=1; break; }; sleep 5; done; [ -n "$ok" ] || no 渲染
echo "== 配歌、加字、检查 $(date +%T)"; python tools/finish.py || no 合成
touch "$O/完成"; echo "== 全部完成 $(date +%T)"
