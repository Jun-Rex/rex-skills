#!/bin/bash
# 编译渲染器，setup.sh 会叫它。RT 是装好 embree、ispc、openimagedenoise、tbb 的目录，OUT 是编好放哪。源码没变就跳过。
set -e
cd "$(dirname "$0")"
O="${OUT:?}"; mkdir -p "$O"; X=so; [ "$(uname)" = Darwin ] && X=dylib
[ "$O/librt.$X" -nt rt.ispc ] && [ "$O/librt.$X" -nt rt.cpp ] && exit 0
case "$(uname -m)" in arm64|aarch64) T=neon-i32x8;; *) T=avx2-i32x8; grep -q avx512vbmi /proc/cpuinfo 2>/dev/null && T=avx512icl-x16;; esac
"$RT/bin/ispc" rt.ispc -O3 --opt=fast-math --math-lib=fast --target=$T --addressing=64 --pic -I"$RT/include" -o "$O/rt_ispc.o" -h "$O/rt_ispc.h" --woff
c++ -std=c++17 -O3 -march=native -fPIC -shared rt.cpp "$O/rt_ispc.o" -I"$O" -I"$RT/include" -L"$RT/lib" -Wl,-rpath,"$RT/lib" -lembree4 -lOpenImageDenoise -ltbb -o "$O/new.$X"
mv "$O/new.$X" "$O/librt.$X"; echo "$(date +%H:%M:%S) 渲染器编译好了 $O/librt.$X"
