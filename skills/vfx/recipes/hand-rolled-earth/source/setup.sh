#!/bin/bash
# 装 Python 依赖，编译渲染器。都装在 ~/.hand-rolled-earth，不动系统。系统工具要先照 RECIPE.md 第 1 步装好，这里只检查，不代装。
set -euo pipefail
cd "$(dirname "$0")"; SRC=$PWD; T="${EARTH_TOOLS:-$HOME/.hand-rolled-earth}"; mkdir -p "$T/bin"
que=()
for c in g++ ffmpeg flock curl python3; do command -v $c >/dev/null || que+=("$c"); done
if command -v g++ >/dev/null; then
  t=$(mktemp -d); printf '#include <omp.h>\nint main(){return omp_get_max_threads()>0?0:1;}\n' > "$t/a.cpp"
  { g++ -fopenmp "$t/a.cpp" -o "$t/a" && "$t/a"; } >/dev/null 2>&1 || que+=('能用 OpenMP 的 g++（渲染器靠它同时用几个核）')
  rm -rf "$t"
fi
if [ ${#que[@]} -gt 0 ]; then echo '系统工具没装全，先照 RECIPE.md 第 1 步装。缺：'; printf '  - %s\n' "${que[@]}"; exit 1; fi
# Blender 的这一版只认 Python 3.13，用 uv 取一份放在工具文件夹里
if [ ! -x "$T/uv/bin/uv" ]; then rm -rf "$T/uv"; python3 -m venv "$T/uv"; "$T/uv/bin/pip" install -q uv==0.14.0; fi
[ -x "$T/venv/bin/python" ] || { rm -rf "$T/venv"; "$T/uv/bin/uv" venv -q -p 3.13 "$T/venv"; }
if ! cmp -s requirements.txt "$T/装好的版本.txt"; then
  echo '装 Python 依赖，Blender 那一个就有 400 多 MB，要等几分钟'
  VIRTUAL_ENV="$T/venv" "$T/uv/bin/uv" pip install -q -r requirements.txt
  "$T/venv/bin/python" -c 'import bpy,numpy,scipy,cv2,netCDF4,shapefile' || { echo 'Blender 装上了却用不了，多半是上面那行说的系统库没装，照 RECIPE.md 第 1 步补'; exit 1; }
  cp requirements.txt "$T/装好的版本.txt"
fi
if [ ! -x "$T/bin/globe" ] || [ "$SRC/globe.cpp" -nt "$T/bin/globe" ]; then
  echo '编译渲染器'; g++ -O3 -march=native -ffast-math -fopenmp -w globe.cpp -o "$T/bin/globe.tmp"; mv "$T/bin/globe.tmp" "$T/bin/globe"   # -march=native：换了机器要删掉重编
fi
echo '工具好了'
