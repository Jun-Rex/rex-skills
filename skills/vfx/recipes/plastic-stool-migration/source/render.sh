#!/bin/bash
# 一条命令从头出成品，断了再跑同一条就接着渲。
#   bash render.sh [文件夹]            不写就放 ~/塑料凳大迁徙。旁白写在那里的 旁白.json，录音放在那里的 录音/
#   QUICK=1 bash render.sh [文件夹]    出小样，放在 小样/ 里
#   MEASURE=1 bash render.sh [文件夹]  每个镜头渲一张正片大小的，估出整条要多久。这几张正片接着用
#   VOICE=1 bash render.sh [文件夹]    只做声音，不渲画面。改旁白、换录音时用来听
# 可改：S=工具装在哪，不写就是 ~/.stool-tools   SPPX=0.5 光线减半，快一些，噪点多一些
set -o pipefail; export LC_ALL=C.UTF-8 PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1
H="$(cd "$(dirname "$0")" && pwd)"; OUT="$(realpath -m "${1:-$HOME/塑料凳大迁徙}")"; export S="${S:-$HOME/.stool-tools}"; export NUMBA_CACHE_DIR="$S/numba" OMP_NUM_THREADS="${OMP_NUM_THREADS:-$(nproc)}"; export NTHREADS="$OMP_NUM_THREADS"
export SCRIPT="$OUT/旁白.json" VOICE_DIR="$OUT/录音" SOUND_OUT="$OUT/声音"; PY="$S/venv/bin/python"; mkdir -p "$S" "$VOICE_DIR" "$SOUND_OUT"
说(){ echo "$(date +%H:%M:%S) $*"; }; 停(){ 说 "停下了：$*"; exit 1; }
[ -f "$SCRIPT" ] || { cp "$H/script.json" "$SCRIPT"; 说 "还没有 旁白.json，先放了一份例子"; }
[ "$(uname -m)" = x86_64 ] || 停 "这台机器的处理器是 $(uname -m)，要英特尔或 AMD 的 64 位才渲得了"
exec 9>"$S/锁"; flock -n 9 || 停 "已经有一份在跑了"
"$PY" -c 'import scipy, numba, cv2, PIL, soundfile, sherpa_onnx, importlib.util as u; assert u.find_spec("bpy")' >/dev/null 2>&1 || { 说 "第一次用，先装工具，要几分钟，这会儿没有新图是正常的"; bash "$H/setup.sh" || 停 "工具没装好"; }
cd "$H"; "$PY" narration.py 查; r=$?
[ $r = 0 ] || [ $r = 10 ] || 停 "先把旁白和录音弄好"
[ $r = 0 ] || [ -d "${KOKORO:-$S/kokoro-multi-lang-v1_1}" ] || { 说 "有话还没录音，先装电脑念话的模型"; bash "$H/setup.sh" 配音 || 停 "配音模型没装好"; }
stamp="$(cat "$SCRIPT" "$H/narration.py" "$H/sound.py" "$H/timeline.json" | md5sum; cd "$VOICE_DIR" && find . -type f -printf '%p %s %T@\n' | sort)"
if [ "$(cat "$SOUND_OUT/做过.txt" 2>/dev/null)" != "$stamp" ]; then
  说 "做声音"; "$PY" narration.py || 停 "旁白没摆好"
  "$PY" sound.py || 停 "声音没做出来"
  echo "$stamp" >"$SOUND_OUT/做过.txt"
fi
[ -z "$VOICE" ] || { 说 "声音做好了，听 $SOUND_OUT/带旁白.wav"; exit 0; }
if [ -n "$MEASURE" ]; then "$PY" render_frames.py --估时 --采样倍 "${SPPX:-1}" --出 "$OUT/工作/帧" 9>&- || 停 "没量出来，看上面的报错"; 说 "这几张在 $OUT/工作/帧"; exit 0; fi
if [ -n "$QUICK" ]; then
  Q="$OUT/小样"; 说 "渲小样"; "$PY" render_frames.py --宽 640 --步 2 --照抄 --采样倍 0.5 --出 "$Q/帧" 9>&- || 停 "小样没渲全，再跑一次会接着渲。报错在 $Q/帧/渲染日志.txt"
  "$PY" subtitles.py --帧目录 "$Q/帧" --声音 "$SOUND_OUT" --出 "$Q" || 停 "小样没合成"
  ffmpeg -v error -y -i "$Q/塑料凳大迁徙_带旁白_带字幕.mp4" -vf "select='not(mod(n,12))',scale=320:-2,tile=8x10" -frames:v 1 "$Q/每半秒一格.jpg" || 停 "拼图没做出来"
  说 "小样好了，在 $Q"; exit 0
fi
rm -f "$OUT/完成"
for n in 1 2 3; do 说 "渲染，第 $n 轮"; "$PY" render_frames.py --采样倍 "${SPPX:-1}" --出 "$OUT/工作/帧" 9>&- && ok=1 && break; sleep 2; done
[ -n "$ok" ] || 停 "三轮之后还缺图，缺哪几张看 $OUT/工作/帧/缺帧.txt，报错在同一个文件夹的 渲染日志.txt"
说 "合成、切段、检查"; "$PY" compose.py --帧目录 "$OUT/工作/帧" --声音 "$SOUND_OUT" --出 "$OUT/成品" --查 "$OUT/检查"; r=$?
[ $r = 0 ] || [ $r = 5 ] || 停 "合成没做完，看上面的报错"
echo ok >"$OUT/完成"; [ $r = 0 ] && 说 "检查完，没有硬伤，成片在 $OUT/成品" || 说 "成片出了，但检查查出了毛病，看 $OUT/检查/结果.txt"
