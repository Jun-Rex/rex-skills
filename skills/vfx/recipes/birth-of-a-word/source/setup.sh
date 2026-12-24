#!/bin/bash
# 装工具、取字体和词表、编译渲染器、备字模。做过的会跳过。放在 ~/.birth-tools。
set -eo pipefail
que=""; for t in python3 curl tar bzip2 c++ ffmpeg ffprobe; do command -v $t >/dev/null || que="$que $t"; done
[ -z "$que" ] || { echo "缺这些，先装好再跑：$que（Ubuntu：sudo apt-get install -y python3-venv curl bzip2 g++ ffmpeg）"; exit 1; }
python3 -c 'import sys; sys.exit(not (3,12)<=sys.version_info[:2]<=(3,14))' || { echo "python3 要 3.12 到 3.14，现在是 $(python3 -V)"; exit 1; }
H="$(cd "$(dirname "$0")" && pwd)"; W="${BW_HOME:-$HOME/.birth-tools}"; export BW_HOME="$W"; mkdir -p "$W/fonts" "$W/data" "$W/mm" "$W/mesh"
say(){ echo "$(date +%H:%M:%S) $*"; }
sha(){ if command -v sha256sum >/dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -c1-64; }
# get 存到哪 校验码 网址…：前一个网址不通就试下一个，校验码对上了才算下完
get(){ local f="$1" h="$2"; shift 2; [ -s "$f" ] && return 0
  for u in "$@"; do curl -fL -sS --retry 3 --connect-timeout 20 -o "$f.part" "$u" && [ "$(sha "$f.part")" = "$h" ] && { mv "$f.part" "$f"; say "下载好 $(basename "$f")"; return 0; }; done
  echo "下载不了 $(basename "$f")，多半是网络不通，换个网络再跑同一条命令"; exit 1; }
if [ ! -f "$W/venv/ok" ]; then
  say "第一次用，先装 Python 库，要几分钟"
  [ -x "$W/venv/bin/pip" ] || python3 -m venv --clear "$W/venv"
  "$W/venv/bin/pip" install -q --disable-pip-version-check numpy==2.5.5 scipy==1.18.1 pillow==13.0.0 opencv-python-headless==5.1.0.95 scikit-image==0.26.0 fonttools==4.69.1 soundfile==0.14.0 tokenizers==0.23.3
  touch "$W/venv/ok"
fi
get "$W/data/tokenizer.json" c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539 https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct/resolve/989aa7980e4cf806f80c7fef2b1adb7bc71aa306/tokenizer.json https://modelscope.cn/models/Qwen/Qwen2.5-1.5B-Instruct/resolve/master/tokenizer.json
[ "$1" = words ] && exit 0
if [ ! -f "$W/mm/ok" ]; then
  say "装算光、去噪点和编译用的工具，要几分钟"
  if [ "$(uname)" = Darwin ]; then P=osx-arm64; K=9288bb5412a65b1f71ee0651292750fe53c91bd49561707a5d4d164d6afdeb6f; else P=linux-64; K=ac4e93e4e20c41525042e7c789efc6a3a615a954dfed52afebe83ddafe4199ad; fi
  get "$W/mm/micromamba.tar.bz2" $K "https://conda.anaconda.org/conda-forge/$P/micromamba-2.10.0-1.tar.bz2"
  tar xjf "$W/mm/micromamba.tar.bz2" -C "$W/mm" bin/micromamba
  rm -rf "${W:?}/mm/root/envs/rt"
  MAMBA_ROOT_PREFIX="$W/mm/root" "$W/mm/bin/micromamba" create -y -q -n rt --override-channels -c conda-forge embree=4.5 tbb-devel ispc=1.32 libopenimagedenoise=2.5
  touch "$W/mm/ok"
fi
G=https://fonts.gstatic.com/s
get "$W/fonts/ChironGoRoundTC700.ttf" d969e53715a93edbea3e453858061a527f356a307f93063d93497a26ead87d24 $G/chirongoroundtc/v5/tssEAopDbiwZ4xauFDX3yQ3Ywoaj6kNR0yP4oqNo8RKqix2JHA.ttf
get "$W/fonts/Nunito900.ttf" 9caa6d5464d4438c3092a05d47952099e208862cacd5f655acb64012a1a15e78 $G/nunito/v32/XRXI3I6Li01BKofiOc5wtlZ2di8HDBImRTM.ttf
get "$W/fonts/NotoSans800.ttf" e8afb13f9dbbe99ee02775c71bdf1c4a37f72f14b99fb4fa57924071b3e91000 $G/notosans/v42/o-0mIpQlx3QUlC5A4PNB6Ryti20_6n1iPHjcz6L1SoM-jCpoiyB9BN9d.ttf
get "$W/fonts/NotoSansKR800.ttf" 761a11bf938bb244de84a1411627f26ea5b7d9b8eea6b9cbd30ad37888dfd2e9 $G/notosanskr/v40/PbyxFmXiEBPT4ITbgNA5Cgms3VYcOA-vvnIzzmo1eLQ.ttf
get "$W/fonts/MPLUSRounded1c800.ttf" b239feed63f479929c584c4c297ae466253eac408d8748208bc69b9dd5ea81b6 $G/mplusrounded1c/v22/VdGBAYIAV6gnpUpoWwNkYvrugw9RuM0m4psK.ttf
get "$W/fonts/NotoSansArabic700.ttf" 195e8d8e1e723630e46c1d19fe7ec118a73e5825baa198737d6a96df8c4063b1 $G/notosansarabic/v33/nwpxtLGrOAZMl5nJ_wfgRg3DrWFZWsnVBJ_sS6tlqHHFlhQ5l3sQWIHPqzCfL2uvuw.ttf
get "$W/fonts/NotoSansHebrew800.ttf" 1d76c96c54d9b44bf5027127cb9773dc95f2ba7aa3303f7c9b70e65e0dbf1e99 $G/notosanshebrew/v50/or3HQ7v33eiDljA1IufXTtVf7V6RvEEdhQlk0LlGxCyaeNKYZC0sqk3xXGiX942tog.ttf
get "$W/fonts/NotoSansThai700.ttf" fd475b89dca5b9b2ad5f294944c6c82a1641c29b0a30bc1b771227250fb826a8 $G/notosansthai/v29/iJWnBXeUZi_OHPqn4wq6hQ2_hbJ1xyN9wd43SofNWcd1MKVQt_So_9CdU3NqpzE.ttf
get "$W/fonts/NotoSansMath.ttf" 3cbaf44af13f592bc7f7172a50edab4c73ac2f3d19af2d697a01ebd3288e322d $G/notosansmath/v19/7Aump_cpkSecTWaHRlH2hyV5UHkG.ttf
get "$W/fonts/NotoSansSymbols2.ttf" f56f4b90e7653ee69d88593c337bd9bb3cad6e4c0d1b4ef55bf0424ec8cc7c95 $G/notosanssymbols2/v25/I_uyMoGduATTei9eI8daxVHDyfisHr71ypM.ttf
get "$W/fonts/NotoSansSC900.ttf" f6a468a9a7270bbf913530a726f6762ba641bbad28183804568be92a4b6736e2 $G/notosanssc/v41/k3kCo84MPvpLmixcA63oeAL7Iqp5IZJF9bmaG3bCnYw.ttf
get "$W/fonts/NotoSansSC500.ttf" 09f17deea660cdd9cc2ba1e8b90adad18eabeca73b62b3c5f76b7ec3b61b33e0 $G/notosanssc/v41/k3kCo84MPvpLmixcA63oeAL7Iqp5IZJF9bmaG-3FnYw.ttf
RT="$W/mm/root/envs/rt" OUT="$W/lib" bash "$H/engine/build.sh"
RT="$W/mm/root/envs/rt" OUT="$W/lib-desk" bash "$H/desk/engine/build.sh"
"$W/venv/bin/python" "$H/words.py"
# 字模跟着回答走：回答里的字要有清楚的大字模
ANS="$(cd "$H" && "$W/venv/bin/python" -c 'import timeline as T;print("|".join(T.回答块))')"
if [ "$(cat "$W/data/ok" 2>/dev/null)" != "$ANS" ]; then
  say "画十五万个字的字模，要几分钟"; rm -f "$W/data/ok"
  "$W/venv/bin/python" "$H/data/make_glyphs.py" "$W/data/tokenizer.json" "$W/fonts" "$W/data"; echo "$ANS" > "$W/data/ok"
fi
say "工具都好了"
