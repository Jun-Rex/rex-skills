#!/bin/bash
{ # 整段读进内存再跑，跑着改文件不影响
# 一条命令从头到成品：bash render.sh 名字。成片在 ~/电脑拼成火箭/名字/，断了再跑同一条，做好的会跳过。
#   QUICK=1 bash render.sh 名字    小样，每四帧做一帧，画面 480×270 放大，有字、有烟、有声音，放在 ~/电脑拼成火箭/名字_小样/
#   TIME=1  bash render.sh 名字    用正片尺寸渲四张，量出这台机器要多久。渲好的正片会接着用
cd "$(dirname "$(readlink -f "$0")")" || exit 1
NAME="${1:-原样}"; case "$NAME" in */*|*[[:space:]]*) echo '名字里不要有空格和斜杠'; exit 1;; esac
Q="${QUICK:-}"; [ -n "$Q" ] && NAME="${NAME}_小样"
export ROCKET_TOOLS="${ROCKET_TOOLS:-$HOME/.pc-to-rocket}" ROCKET_ROOT="${ROCKET_HOME:-$HOME/电脑拼成火箭}/$NAME" SMOKE_RES=1
PY="$ROCKET_TOOLS/venv/bin/python"; R="$ROCKET_ROOT"; D="$R/工作"; L="$D/render.log"; mkdir -p "$D/render" "$D/声音" "$R/成品" "$R/检查"
say(){ echo "$(date +%T) $*"; }
command -v flock >/dev/null || { echo '缺 flock，先照 RECIPE.md 第 1 步装系统工具'; exit 1; }
exec 9>"$D/跑.锁"; flock -n 9 || { echo '这一条已经在跑'; exit 0; }
[ -f "$R/设置.json" ] || cp settings.json "$R/设置.json"
cmp -s settings.json "$R/设置.json" || { echo "settings.json 改过了，和「$NAME」用的不一样。换个名字再跑，免得新旧画面混在一起"; exit 1; }
[ -x "$PY" ] || say '第一次用，先装工具和字体，要几分钟，这会儿没有新图是正常的'
bash setup.sh || exit 1
fail(){ say "$1 没做成，下面是 $L 最后几行："; tail -n 25 "$L"; exit 1; }
step(){ local n="$1"; shift; say "$n"; "$@" >> "$L" 2>&1 || fail "$n"; }
[ -f "$D/tex/做完" ] || step 贴图 "$PY" textures.py
# 渲染：一次 24 张，渲完一批再开一批，内存不会越占越多。连着三批一张都没多出来才算失败
draw(){ local n=0 a b o c; say "渲染 $1"
  while :; do
    a=$(ls "$D/render" | grep -c '^[0-9]*\.json$'); o=$("$PY" render.py "$@" 2>&1); c=$?; echo "$o" >> "$L"
    echo "$o" | grep -q '^都有了' && break
    b=$(ls "$D/render" | grep -c '^[0-9]*\.json$'); say "已经渲了 $b 张"
    if [ "$b" -gt "$a" ]; then n=0; else n=$((n+1)); [ $c -ne 0 ] && say '这一批出错了，再试'; [ $n -ge 3 ] && fail 渲染; sleep 2; fi
  done; }
sound(){ "$PY" -c "import json,motion as M; from place import ROOT; json.dump(M.events(),open(ROOT+'/events.json','w'))" && "$PY" audio.py --events "$D/events.json" --segments --check; }
smoke(){ local c; while :; do "$PY" smoke.py sim; c=$?; [ $c -eq 0 ] && return 0; [ $c -eq 3 ] || return 1; done; }
if [ -n "${TIME:-}" ]; then
  for f in 0031 0120 0312 0340; do rm -f "$D/render/$f.json"; done; touch "$L"; T0=$(wc -l < "$L"); draw 31,120,312,340
  tail -n +$((T0+1)) "$L" | awk '/^帧 [0-9]+ [0-9.]+s/{sub(/s$/,"",$3);s+=$3;n++}END{if(n)printf "一张平均 %.0f 秒，373 张，光渲染大约 %.1f 小时。烟、合成、检查另算，留一个小时。\n",s/n,s/n*373/3600}'
  exit 0
fi
if [ -n "$Q" ]; then
  step '算烟，第一次要十几分钟，算好了每条都能用' smoke
  draw 0,24-392,395 --step 4 --small
  [ -f "$D/声音/audio.wav" ] || step 声音 sound
  step 合成 "$PY" comp.py --step 4; step 导出 "$PY" deliver.py --small; say '小样出完'; exit 0
fi
step 核对零件 "$PY" check.py
step '算烟，第一次要十几分钟' smoke
draw 31,120,312,340,0,24-395
step 声音 sound
for i in 1 2 3; do say 合成; "$PY" comp.py >> "$L" 2>&1 && break; [ $i = 3 ] && fail 合成; done
say 导出和检查; "$PY" deliver.py >> "$L" 2>&1; c=$?; [ $c -ge 2 ] && fail 导出
cp "$D/声音/"audio_*.wav "$R/成品/" 2>/dev/null; head -n 1 "$R/检查/结果.txt"; say 全部完成
exit 0; }
