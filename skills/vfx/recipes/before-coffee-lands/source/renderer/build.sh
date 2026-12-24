#!/bin/bash
# 编译渲染器。用法：bash build.sh 输出文件
set -e; cd "$(dirname "$0")"
g++ -std=c++20 -O3 -march=native -ffast-math -fno-finite-math-only -fopenmp -Wall -Wno-unused-variable -Wno-unused-function render.cpp -o "$1.tmp" -lembree4
mv "$1.tmp" "$1"
