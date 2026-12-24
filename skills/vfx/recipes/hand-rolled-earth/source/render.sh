#!/bin/bash
{ # 整段读进内存再跑，跑着改文件不影响
# 一条命令从头到成品：bash render.sh 名字。成片在 ~/手搓地球/名字/，断了再跑同一条，做好的会跳过。
#   QUICK=1 bash render.sh 名字    小样，480×270，每四帧渲一帧，放在 ~/手搓地球/名字_小样/
#   TIME=1  bash render.sh 名字    只用正片尺寸渲几张，量出这台机器要多久。渲好的正片会接着用
cd "$(dirname "$(readlink -f "$0")")" || exit 1
NAME="${1:-原样}"; case "$NAME" in */*|*[[:space:]]*) echo '名字里不要有空格和斜杠'; exit 1;; esac
Q="${QUICK:-}"; [ -n "$Q" ] && NAME="${NAME}_小样"
export EARTH_TOOLS="${EARTH_TOOLS:-$HOME/.hand-rolled-earth}" EARTH_OUT="${EARTH_ROOT:-$HOME/手搓地球}/$NAME"
case "$EARTH_TOOLS$EARTH_OUT" in *[[:space:]]*) echo "路径里有空格，渲染器认不了：$EARTH_OUT"; exit 1;; esac
PY="$EARTH_TOOLS/venv/bin/python"; D="$EARTH_OUT/工作"; L="$D/render.log"; TH="${TH:-$(nproc)}"
mkdir -p "$D"/{球,手,屋,前,天,合,透,光,试,tmp,bake} "$EARTH_OUT/成品" "$EARTH_OUT/检查"
say(){ echo "$(date +%T) $*"; }
command -v flock >/dev/null || { echo '缺 flock，先照 RECIPE.md 第 1 步装系统工具'; exit 1; }
exec 9>"$D/跑.锁"; flock -n 9 || { echo '这一条已经在跑'; exit 0; }
[ -f "$EARTH_OUT/设置.json" ] || cp settings.json "$EARTH_OUT/设置.json"
cmp -s settings.json "$EARTH_OUT/设置.json" || { echo "settings.json 改过了，和「$NAME」用的不一样。换个名字再跑，免得新旧画面混在一起"; exit 1; }
[ -x "$EARTH_TOOLS/bin/globe" ] && [ -f "$EARTH_TOOLS/bake/做完" ] || say '第一次用，先装工具、下载地图，要一阵子，这会儿没有新图是正常的'
bash setup.sh || exit 1; bash get_data.sh || exit 1
# 跑一步。全部输出进 render.log，错了把最后几行也打出来
step(){ local n="$1"; shift; say "$n"; for i in 1 2 3; do "$@" >> "$L" 2>&1 && return 0; say "$n 第 $i 次断了，再试"; sleep 2; done
  say "$n 没做成，下面是 $L 最后几行："; grep -vE '^$|^Saved|^ *Time|^Fra' "$L" | tail -n 20; exit 1; }
# 合成开四份一起跑
par(){ local m=$1 a=$2 b=$3 s=$(( ($3-$2+3)/4 )) r=0 k; local -a p=(); for k in 0 1 2 3; do [ $((a+k*s)) -lt $b ] || continue; OMP_NUM_THREADS=1 $PY comp.py "$m" $((a+k*s)) $(( a+(k+1)*s<b ? a+(k+1)*s : b )) & p+=($!); done; for k in "${p[@]}"; do wait "$k" || r=1; done; return $r; }
if [ -n "${TIME:-}" ]; then
  touch "$L"; T0=$(wc -l < "$L")
  # 每一种画面挑几张，先删掉旧的才量得到时间
  for f in 球/f0100 球/f0220 球/f0340 手/f0100 屋/f0420 屋/f0421 前/f0600 前/f0601 天/f0600; do rm -f "$D/$f.npy"; done
  for f in 0100 0420 0600; do rm -f "$D/合/f$f.png"; done
  for f in 100 220 340; do step "地球 $f" $PY camera.py $f $((f+1)) 球 $TH; done
  step 双手 $PY hand_frames.py 100 101 $TH 12
  step 窗里 $PY room_frames.py 面 420 421 th=$TH; step 看天 $PY room_frames.py 前 600 601 th=$TH; step 天上的手 $PY sky_frames.py 600 601 th=$TH
  for f in 100 420 600; do step "合成 $f" $PY comp.py 帧 $f $((f+1)); cp "$D/合/f0$f.png" "$EARTH_OUT/检查/正片大小_$f.png"; done
  rm -f "$D"/球/f0220.npy "$D"/球/f0340.npy   # 这两张里窗户还没有屋内画面，只拿来量时间，正片要重渲
  tail -n +$((T0+1)) "$L" | $PY estimate.py; exit
fi
if [ -n "$Q" ]; then
  W=480; H=270
  step 地球成形 $PY camera.py 0 204 球 $TH $W $H 2 4; step 收尾 $PY camera.py 760 804 球 $TH $W $H 2 4
  step 双手 $PY hand_frames.py 0 205 $TH 8 $W $H 4; step 双手收尾 $PY hand_frames.py 760 804 $TH 8 $W $H 4
  step 天上的手 $PY sky_frames.py 564 648 th=$TH 隔=4 w=$W h=$H
  step 窗户 $PY room_frames.py 贴 0 0 th=$TH w=960 h=540; step 钻下去 $PY camera.py 204 372 球 $TH $W $H 2 4
  step 窗里 $PY room_frames.py 面 372 563 th=$TH 隔=4 w=$W h=$H; step 窗里笑 $PY room_frames.py 面 648 707 th=$TH 隔=4 w=$W h=$H
  step 看天 $PY room_frames.py 前 564 647 th=$TH 隔=4 w=$W h=$H; step 退回来 $PY camera.py 708 760 球 $TH $W $H 2 4
  step 合成 $PY comp.py 帧 0 804 .25 4; [ -f "$D/声.wav" ] || step 声音 $PY sound.py
  step 导出 $PY export.py 小样; say '小样出完'; exit 0
fi
step 地球成形 $PY camera.py 0 204 球 $TH
step 收尾 $PY camera.py 760 804 球 $TH
step 双手 $PY hand_frames.py 0 205 $TH 12
step 双手收尾 $PY hand_frames.py 760 804 $TH 12
step 天上的手 $PY sky_frames.py 564 648 th=$TH
step 窗户 $PY room_frames.py 贴 0 0 th=$TH w=3840 h=2160
step 钻下去 $PY camera.py 204 372 球 $TH
step 窗里 $PY room_frames.py 面 372 563 th=$TH
step 窗里笑 $PY room_frames.py 面 648 707 th=$TH
step 看天 $PY room_frames.py 前 564 647 th=$TH
step 退回来 $PY camera.py 708 760 球 $TH
step 合成 par 帧 0 876; step 透明的地球 par 透 0 250; step 透明的收尾 par 透 742 804; step 手上的光 par 光 0 250; step 手上的光收尾 par 光 738 804
[ -f "$D/声.wav" ] && [ -f "$D/声_留白.wav" ] || step 声音 $PY sound.py
step 导出 $PY export.py
say 检查; $PY check.py > "$D/检查.log" 2>&1; sed -n '/一共\|没查出/,$p' "$EARTH_OUT/检查/结果.txt"; say 全部完成
exit 0; }
