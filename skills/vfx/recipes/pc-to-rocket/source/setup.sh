#!/bin/bash
# 装 Python 依赖和字体，都放在 ~/.pc-to-rocket，不动系统。系统工具要先照 RECIPE.md 第 1 步装好，这里只检查，不代装。
set -e
cd "$(dirname "$0")"; export ROCKET_TOOLS="${ROCKET_TOOLS:-$HOME/.pc-to-rocket}"; T=$ROCKET_TOOLS; mkdir -p "$T"
que=(); for c in ffmpeg flock python3; do command -v $c >/dev/null || que+=("$c"); done
for f in /usr/share/fonts/opentype/inter/Inter-Medium.otf /usr/share/fonts/opentype/inter/Inter-SemiBold.otf /usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf; do [ -f $f ] || que+=("字体 $f"); done
if [ ${#que[@]} -gt 0 ]; then echo '系统工具没装全，先照 RECIPE.md 第 1 步装。缺：'; printf '  - %s\n' "${que[@]}"; exit 1; fi
# Blender 的这一版只认 Python 3.13，用 uv 取一份放在工具文件夹里
if [ ! -x "$T/uv/bin/uv" ]; then rm -rf "$T/uv"; python3 -m venv "$T/uv"; "$T/uv/bin/pip" install -q uv==0.14.0; fi
[ -x "$T/venv/bin/python" ] || { rm -rf "$T/venv"; "$T/uv/bin/uv" venv -q -p 3.13 "$T/venv"; }
if ! cmp -s requirements.txt "$T/装好的版本.txt"; then
  echo '装 Python 依赖，Blender 那一个就有 400 多 MB，要等几分钟'
  VIRTUAL_ENV="$T/venv" "$T/uv/bin/uv" pip install -q -r requirements.txt
  "$T/venv/bin/python" -c 'import bpy, numba, cv2, soundfile, zstandard' || { echo 'Blender 装上了却用不了，多半是上面那行说的系统库没装，照 RECIPE.md 第 1 步补'; exit 1; }
  cp requirements.txt "$T/装好的版本.txt"
fi
"$T/venv/bin/python" get_fonts.py
echo '工具好了'
