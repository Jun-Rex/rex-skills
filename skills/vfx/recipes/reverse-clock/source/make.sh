#!/bin/bash
# 一条命令从装工具到出成品，断了再跑同一条，渲好的不重渲。
#   bash make.sh song 歌文件 副歌的秒数   给歌找拍子，写进设置（没有歌就跳过）
#   QUICK=1 bash make.sh                  小样
#   bash make.sh time                     用正片的尺寸量要多久
#   bash make.sh                          整条
# 成品放在 ~/倒着走的钟，换地方就在前面加 OUT=别的文件夹
set -eo pipefail
H="$(cd "$(dirname "$0")" && pwd)"; export RC_HOME="${RC_HOME:-$HOME/.reverse-clock-tools}" OUT="${OUT:-$HOME/倒着走的钟}" PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$OUT"; [ -s "$OUT/设置.json" ] || cp "$H/settings.json" "$OUT/设置.json"; export RC_SETTINGS="$OUT/设置.json"
PY="$RC_HOME/venv/bin/python"; SP="$RC_HOME/song-venv/bin/python"; LP="$RC_HOME/lyrics-venv/bin/python"
say(){ echo "$(date +%H:%M:%S) $*"; }
if [ "$1" = song ]; then shift; bash "$H/setup.sh" song; exec "$SP" "$H/find_beat.py" "$@"; fi
bash "$H/setup.sh"
"$PY" "$H/beats.py" "$OUT/每个动作在第几秒.md"
if [ "$1" = time ]; then exec "$PY" "$H/render.py" --步 60 --出 "$OUT/检查/正片大小" --估; fi
SONG="$("$PY" "$H/beats.py" 歌)"; LRC="$("$PY" "$H/beats.py" 歌词)"
if [ "$QUICK" = 1 ]; then
  D="$OUT/小样"; "$PY" "$H/render.py" --档 小样 --出 "$D/帧"; "$PY" "$H/compose.py" "$D/帧" "$D" 小样
  [ -z "$SONG" ] || { bash "$H/setup.sh" song; "$SP" "$H/song.py" "$SONG" "$D/小样_带鼓点.mp4" "$D/小样_配歌.mp4"; }
  say "小样好了，在 $D"; exit
fi
"$PY" "$H/render.py" --出 "$OUT/帧"
"$PY" "$H/compose.py" "$OUT/帧" "$OUT/成品"
"$PY" "$H/check.py" "$OUT/成品" "$OUT/检查" || say "上面列了硬伤，先别交"
if [ -n "$SONG" ]; then
  bash "$H/setup.sh" song; "$SP" "$H/song.py" "$SONG" "$OUT/成品/倒着走的钟_无声.mp4" "$OUT/成品/倒着走的钟_配歌.mp4"
  if [ -n "$LRC" ]; then
    bash "$H/setup.sh" lyrics; T="$OUT/歌词用的"; mkdir -p "$T"
    ffmpeg -nostdin -y -v error -i "$SONG" -ar 48000 -ac 2 "$T/歌.wav"
    [ "$T/人声.wav" -nt "$SONG" ] || { say "从歌里分出人声"; "$LP" "$H/split_voice.py" "$T/歌.wav" "$RC_HOME/sherpa-onnx-spleeter-2stems-int8" "$T/没分完.wav"; mv "$T/没分完.wav" "$T/人声.wav"; }
    "$LP" "$H/align.py" "$LRC" "$T/歌.wav" "$T/人声.wav" "$RC_HOME/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17" "$T/每个字的时间.json"
    say "把字幕画上去"; "$LP" "$H/subtitles.py" "$T/每个字的时间.json" "$RC_HOME/serif900.ttf" "$OUT/帧" "$T/带字.mp4"
    "$SP" "$H/song.py" "$SONG" "$T/带字.mp4" "$OUT/成品/倒着走的钟_配歌带字幕.mp4"
  fi
fi
say "全部完成，成品在 $OUT/成品"
