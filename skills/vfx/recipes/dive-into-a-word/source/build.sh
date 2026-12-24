#!/bin/bash
# 用法：bash build.sh 工作目录
# src/rt.ispc 按每组 16 路写，--target 只能用 x16 结尾的，换成 x8 会少渲一半的行
set -e; S="$(cd "$(dirname "$0")" && pwd)"; B="$1"; R="${DIVE_TOOLS:-$HOME/.dive-tools}/env"; mkdir -p "$B/bin" "$B/data"
T=avx2-i32x16; grep -q avx512vl /proc/cpuinfo && T=avx512skx-x16; grep -q avx512_fp16 /proc/cpuinfo && T=avx512spr-x16
"$R/bin/ispc" -O3 --math-lib=fast --opt=fast-math --target=$T --pic -I"$R/include" "$S/src/rt.ispc" -o "$B/bin/rt.o" -h "$B/bin/rt_ispc.h" --woff
g++ -std=c++17 -O3 -march=native -ffast-math -w -I"$B/bin" -I"$R/include" "$S/src/main.cpp" "$B/bin/rt.o" -o "$B/bin/rt" -L"$R/lib" -lembree4 -lOpenImageDenoise -lpng16 -lz -lpthread -Wl,-rpath,"$R/lib" -Wl,-rpath-link,"$R/lib"
