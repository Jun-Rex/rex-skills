#!/bin/bash
# 一条命令从头出成品，断了再跑同一条就接着渲。
#   bash render.sh [文件夹]            不写就放 ~/咖啡落地之前，设置写在那里的 设置.json
#   QUICK=1 bash render.sh [文件夹]    出 480×270 的小样，放在 小样/ 里
#   MEASURE=1 bash render.sh [文件夹]  用正片的尺寸渲六张，估出整条要多久。这六张正片接着用
# 可改：COFFEE_TOOLS=工具装在哪，不写就是 ~/.coffee-tools
set -o pipefail; export LC_ALL=C.UTF-8 PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1
H="$(cd "$(dirname "$0")" && pwd)"; OUT="$(realpath -m "${1:-$HOME/咖啡落地之前}")"; export COFFEE_TOOLS="${COFFEE_TOOLS:-$HOME/.coffee-tools}" SETTINGS="$OUT/设置.json"; export NUMBA_CACHE_DIR="$COFFEE_TOOLS/numba"
PY="$COFFEE_TOOLS/venv/bin/python"; L="$COFFEE_TOOLS/data"; mkdir -p "$OUT" "$L/网" "$L/房间"
说(){ echo "$(date +%H:%M:%S) $*"; }; 停(){ 说 "停下了：$*"; exit 1; }
[ -f "$SETTINGS" ] || { cp "$H/settings.json" "$SETTINGS"; 说 "还没有 设置.json，先放了一份例子"; }
if [ -n "$QUICK" ]; then OUT="$OUT/小样"; export W=480 STEP=2; else export W=1920 STEP=1; fi
export WORK="$OUT/工作"; mkdir -p "$WORK"; exec 9>"$COFFEE_TOOLS/锁"; flock -n 9 || 停 "已经有一份在跑了"
rm -f "$OUT/完成"
grep -qm1 avx512f /proc/cpuinfo || 停 "这台机器的处理器没有 AVX-512，这条片子渲不了，换一台"
"$PY" -c 'import bpy,cv2,numba,scipy,PIL,trimesh' >/dev/null 2>&1 || { 说 "第一次用，先装工具，要几分钟，这会儿没有新图是正常的"; bash "$H/setup.sh" || 停 "工具没装好"; }
cd "$H"; "$PY" check_settings.py || 停 "先改好 $SETTINGS"
[ -x "$L/render" ] && [ -z "$(find renderer -newer "$L/render" \( -name '*.cpp' -o -name '*.h' \))" ] || { 说 "编译渲染器"; bash renderer/build.sh "$L/render" || 停 "编译没过"; }
[ -f "$L/字形.npy" ] || "$PY" renderer/glyphs.py "$L" || 停 "字形没做出来"
[ -f "$L/色调_中高.npy" ] || "$PY" renderer/lut.py "$L" || 停 "调色表没做出来"
[ -f "$L/数字.npz" ] || { 说 "训练一个小网络，空中的数字从它来"; "$PY" tiny_net.py "$L/数字.npz" || 停 "数字没算出来"; }
[ -f "$L/房间/光照.bin" ] || { 说 "造房间，算房间里的光"; "$PY" renderer/room.py "$L/房间" && OMP_NUM_THREADS=$(nproc) "$L/render" 烘 "$L/房间/场景.json" "$L/房间/光照.tmp" 256 2 && mv "$L/房间/光照.tmp" "$L/房间/光照.bin" || 停 "房间没做出来"; }
说 "捏咖啡的形状，做过的会跳过"
(cd liquid && "$PY" frames.py "$L/网" .0007 $(seq 0 22) && "$PY" frames.py "$L/网" .00045 23) || 停 "咖啡碰倒那段没做出来"
TS=($("$PY" -c "from timing import *;print(*[x for x in (round(咖啡时刻('落地',k),3) for k in range(1,41)) if x>0])"))
( cd liquid; p=(); for i in 0 1 2 3; do OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 "$PY" splash.py "$L/网" .0009 $(for((q=i;q<${#TS[@]};q+=4)); do echo ${TS[q]}; done) & p+=($!); done; r=0; for x in "${p[@]}"; do wait $x || r=1; done; exit $r ) || 停 "咖啡落地那段没做出来，再跑一次会接着做"
if [ -n "$MEASURE" ]; then 说 "用正片的尺寸渲六张"; "$PY" render_frames.py || 停 "没量出来"; 说 "六张在 $WORK/帧"; exit 0; fi
for n in 1 2 3 4 5; do 说 "渲染"; "$PY" render_frames.py && ok=1 && break; 说 "第 $n 次中断，接着渲"; sleep 3; done
[ -n "$ok" ] || 停 "渲了五次还缺图，看上面的报错"
说 "做声音、合成、检查"; mkdir -p "$OUT/成品"
"$PY" sound.py "$WORK/声" && "$PY" compose.py "$WORK/帧" "$WORK/声" "$OUT/成品" && "$PY" check.py "$WORK/帧" "$OUT/成品" "$OUT/检查" || 停 "合成或检查出错"
echo ok >"$OUT/完成"; 说 "检查完，成片在 $OUT/成品"
