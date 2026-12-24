#!/bin/bash
# bash make.sh              渲整条，断了再跑一次就接着渲
# QUICK=1 bash make.sh      小样：78 张小图，拼成一秒两格的视频
# ESTIMATE=1 bash make.sh   用正片的尺寸渲 16 张，算出整条大概要多久
# 东西放在 ~/老己辛苦了，想换地方用 OUT=文件夹。那里有 settings.json、days.csv 就照那里的做
set -u -o pipefail; cd "$(dirname "$0")"; HERE="$PWD"
OUT="${OUT:-$HOME/老己辛苦了}"; mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"; export FILM_DIR="$OUT" PYTHONUNBUFFERED=1
bash "$HERE/setup.sh" || exit 1
PY="${THANKYOU_TOOLS:-$HOME/.thank-you-me-tools}/venv/bin/python"
"$PY" check_days.py || exit 1
KEY="$("$PY" config.py)" || exit 1
C=$("$PY" -c 'import os; print(os.cpu_count())'); export THR=$(( C > 8 ? C / 2 : 4 ))      # 两个进程一起渲
if [ -n "${QUICK:-}" ]; then R="$OUT/小样"; F="$R/帧_$KEY"; A="--帧 0-935 --步 12 --宽 480 --采样 3"; N=78; X=--小样     # 设置一改就换个文件夹，不会混进旧图
else R="$OUT"; F="$R/帧"; A=""; N=936; X=""; fi
mkdir -p "$F"
if [ -f "$F/来源.txt" ] && [ "$(cat "$F/来源.txt")" != "$KEY" ]; then echo "会影响画面的东西改了，旧图不能接着用。确定要照新的重渲，先删掉 $F 这个文件夹再跑"; exit 3; fi
echo "$KEY" > "$F/来源.txt"
trap 'kill $(jobs -p) 2>/dev/null; exit 130' INT TERM
both() { "$PY" render.py "$F" "$@" --份 1/2 >> "$F/日志1.log" 2>&1 & "$PY" render.py "$F" "$@" --份 2/2 >> "$F/日志2.log" 2>&1 & wait; }
count() { ls "$F" | grep -cE '^[0-9]{4}\.png$'; }
if [ -n "${ESTIMATE:-}" ]; then
  : > "$F/日志1.log"; : > "$F/日志2.log"; both --重渲 --帧 30,60,110,140,270,300,400,500,590,650,720,780,815,835,855,920
  "$PY" estimate.py "$F/日志1.log" "$F/日志2.log" || { tail -n 20 "$F/日志1.log"; exit 1; }; exit 0
fi
n=$(count)
for k in 1 2 3; do
  [ "$n" -ge "$N" ] && break; m=$n; both $A; n=$(count); echo "渲好 $n / $N"; [ "$n" = "$m" ] && break
done
[ "$n" -ge "$N" ] || { echo "还缺图。下面是最后的日志，修好再跑同一条命令："; tail -n 20 "$F/日志1.log" "$F/日志2.log"; exit 2; }
O="${R:?}/合成中"; mkdir -p "$O"; echo "图齐了，正在合成声音和视频"
"$PY" sound.py "$O/声音.tmp.wav" && "$PY" post.py "$F" "$O/声音.tmp.wav" "$O" $X || { echo "合成没成功，原因在上面。图都还在，修好再跑同一条命令"; exit 1; }
mkdir -p "$R/成品"; rm -f "${O:?}/声音.tmp.wav"; mv -f "$O"/* "$R/成品/" && rmdir "$O"; echo "检查完，都在 $R/成品"
