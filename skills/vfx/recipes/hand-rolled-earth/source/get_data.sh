#!/bin/bash
# 下载公开的地图、卫星图、云图和手的模型，整理成渲染要的底图。下好的会跳过。出处和许可见 RECIPE.md 最后一节。先跑过 setup.sh
set -euo pipefail
cd "$(dirname "$0")"; export EARTH_TOOLS="${EARTH_TOOLS:-$HOME/.hand-rolled-earth}"; PY="$EARTH_TOOLS/venv/bin/python"; export D="$EARTH_TOOLS/data"; B="$EARTH_TOOLS/bake"
mkdir -p "$D"/{npm_globe,webxr,ne_land,ne_urban,gmgsi/days,terr/z5,out} "$B"
get(){ [ -s "$2" ] || { curl -fsS --retry 4 -o "$2.tmp" "$1" && mv "$2.tmp" "$2"; } || { echo "没下下来：$1"; return 1; }; }
if [ ! -f "$B/做完" ]; then
  echo '下载海岸线、湖、城区'
  N=https://naturalearth.s3.amazonaws.com
  get $N/10m_physical/ne_10m_land.zip "$D/ne_land/a.zip"; get $N/10m_physical/ne_10m_minor_islands.zip "$D/ne_land/b.zip"; get $N/10m_physical/ne_10m_lakes.zip "$D/ne_land/c.zip"
  get $N/10m_cultural/ne_10m_urban_areas.zip "$D/ne_urban/a.zip"
  # 夜灯那张在 three-globe 包里，白天那张在 basemap-data 包里（setup.sh 已装）
  get https://registry.npmjs.org/three-globe/-/three-globe-2.45.7.tgz "$D/npm_globe/a.tgz"; tar xzf "$D/npm_globe/a.tgz" -C "$D/npm_globe"
  echo '下载云图，14 张'
  G=https://noaa-gmgsi-pds.s3.amazonaws.com
  for d in 02 04 06 08 10 12 14 16 18 20 22 24 26 28; do
    [ -s "$D/gmgsi/days/10$d.nc" ] && continue
    k=$(curl -fsS --retry 4 "$G/?list-type=2&max-keys=2&prefix=GMGSI_LW/2026/10/$d/12/" | grep -oE 'GMGSI_LW[^<]*nc' | head -1 || true)
    [ -n "$k" ] || { echo "10 月 $d 日的云图没找到，再跑一次试试"; exit 1; }
    get "$G/$k" "$D/gmgsi/days/10$d.nc"
  done
  echo '下载地形，1024 小块'
  for x in $(seq 0 31); do for y in $(seq 0 31); do [ -s "$D/terr/z5/${x}_$y.png" ] || echo "$x $y"; done; done |
    xargs -r -P 16 -L1 bash -c 'f="$D/terr/z5/$0_$1.png"; curl -fsS --retry 4 -o "$f.tmp" "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/5/$0/$1.png" && mv "$f.tmp" "$f"'
  echo '整理底图'
  "$PY" prepare_data.py "$D" clouds terrain land imgs lights bake
  "$PY" bake.py "$B" 22.95 116.45        # 镜头落下去的地方，要和 shot.py 的 LAT、LON 一样
  touch "$B/做完"
fi
if [ ! -f "$D/webxr/做完" ]; then
  get https://registry.npmjs.org/@webxr-input-profiles/assets/-/assets-1.0.20.tgz "$D/webxr/a.tgz"
  tar xzf "$D/webxr/a.tgz" -C "$D/webxr" package/dist/profiles/generic-hand package/LICENSE.md; touch "$D/webxr/做完"
fi
echo '数据齐了'
