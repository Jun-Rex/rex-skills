#!/bin/bash
# 一条命令从歌到成片：bash render.sh 片子的文件夹 。文件夹里要有 设置.json 。
# 断了再跑同一条命令，渲好的帧跳过，接着渲。QUICK=1 出 480×270、每秒 8 张的小样。ESTIMATE=1 只渲几张正片，估整条要多久。
S="$(cd "$(dirname "$0")" && pwd)"; [ -f "$1/设置.json" ] || { echo "用法：bash render.sh 片子的文件夹（里面要有 设置.json）"; exit 1; }
P="$(cd "$1" && pwd)"; cd "$S"; T="${MV_TOOLS:-$HOME/.beat-mv-tools}"
if [ -n "$QUICK" ]; then O="$P/小样"; W=480; H=270; SCALE=25; SPP=4; SUB=3; export MV_STEP=3; else O="$P/正片"; W=1920; H=1080; SCALE=100; SPP=8; SUB=8; export MV_STEP=1; fi
export MV_WORK="$O/工作" MV_OUT="$O" MV_NODE_MODULES="$T/npm/node_modules" NODE_PATH="$T/npm/node_modules" PATH="$T/venv/bin:$T/node/bin:$PATH" PYTHONDONTWRITEBYTECODE=1
mkdir -p "$MV_WORK" "$O/成品" "$O/检查"
command -v flock >/dev/null || { echo "缺 flock，先照 RECIPE.md 第 1 步装"; exit 1; }
exec 9>"$T.lock"; flock -n 9 || { echo "已经有一个在跑，等它跑完"; exit 1; }
[ -f "$T/装好了" ] || { echo "第一次用，先装工具，要下载一阵，这会儿没有新图是正常的"; bash "$S/setup.sh" || exit 1; }
rm -f "$O/完成" "$O/失败"
step(){ local n="$1"; shift; for i in 1 2 3; do echo "== $n 第 $i 次 $(date +%T)"; "$@" && { echo "== $n 好了 $(date +%T)"; return 0; }; sleep 3; done; echo "$n" > "$O/失败"; echo "!! $n 没成，原因在上面"; exit 1; }
part(){ (cd "$1" && shift && "$@"); }
python plan.py "$P/设置.json" || exit 1          # 听歌找拍子，写工作文件夹里的 timeline.json 和 song.json
if [ -n "$ESTIMATE" ]; then
  step 大屏内容 part web node render.cjs --kind big --out "$MV_WORK/大屏" --w $W --h $H
  step 窗口内容 part windows node render.cjs
  python estimate.py $SPP $SCALE $W $H $SUB; exit $?
fi
step 网页段 part web node render.cjs --frames "$(python beat.py web)" --out "$MV_WORK/网页" --w $W --h $H --sub $SUB
step 老屏内容 part web node render.cjs --kind crt --out "$MV_WORK/老屏"
step 大屏内容 part web node render.cjs --kind big --out "$MV_WORK/大屏" --w $W --h $H
step 窗口内容 part windows node render.cjs
step 镜头表 part room python room.py --export
step 老房间 part room python room.py --era 1998 --frames "$(python beat.py room)" --spp $SPP --scale $SCALE --out "$MV_WORK/房间"
step 今天 part room python today.py --frames "$(python beat.py today)" --spp $SPP --scale $SCALE --out "$MV_WORK/今天"
step 合成 part composite node composite.cjs --frames "$(python beat.py all)" --w $W --h $H --out "$MV_WORK/成片帧"
step 音效 python sound.py "$MV_WORK/垫底声.wav"
step 铺歌 python song.py
step 字幕 bash -c 'python subtitles/schedule.py && node subtitles/draw.cjs'
step 导出 python export.py
step 检查 python check.py
touch "$O/完成"; echo "== 全部完成 $(date +%T)"
