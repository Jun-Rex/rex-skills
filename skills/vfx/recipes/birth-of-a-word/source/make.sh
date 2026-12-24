#!/bin/bash
# 一条命令从装工具到出成品，断了再跑同一条，渲好的不重渲。
#   bash make.sh words "句子"…   看回答能不能用
#   QUICK=1 bash make.sh          小样
#   bash make.sh time             用正片的尺寸量要多久
#   bash make.sh                  整条
# 成品放在 ~/一个字的诞生，换地方就在前面加 OUT=别的文件夹
set -eo pipefail
H="$(cd "$(dirname "$0")" && pwd)"; export BW_HOME="${BW_HOME:-$HOME/.birth-tools}" OUT="${OUT:-$HOME/一个字的诞生}" PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$OUT"; [ -s "$OUT/设置.json" ] || cp "$H/settings.json" "$OUT/设置.json"; export BW_SETTINGS="$OUT/设置.json"
bash "$H/setup.sh" "$1"
if [ "$1" = words ]; then shift; exec "$BW_HOME/venv/bin/python" "$H/words.py" "$@"; fi
exec "$BW_HOME/venv/bin/python" "$H/make.py" "$OUT" "$1"
