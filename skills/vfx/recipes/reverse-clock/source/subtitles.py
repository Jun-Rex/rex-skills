"""歌词字幕，直接画在渲好的原图上，再压成一条无声片。唱到哪个字亮哪个字。

python subtitles.py <每个字的时间.json> <字体.ttf> <帧目录> <输出.mp4>
每个字的时间由 align.py 从用户给的歌词和歌算出来。
字体用思源宋体最粗的一档（OFL，可商用），npm 包 @fontsource/noto-serif-sc 里有。

整行先灰着出来，唱到的字变白、弹一下。唱完从最后一个字往回收，跟片子里倒着走的世界一个意思。
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import beats as J
from beats import B, 秒, 帧

字号, 边, 左, 底 = 72, 7, 112, 90      # 左下角起，躲开走在正中间的他
白, 灰, 黑 = (245, 245, 245), (150, 150, 150), (6, 6, 6)
提前 = .26                             # 比第一个字早多少秒出灰字
硬切 = 秒(B(13))                       # 副歌字幕跟画面同一帧砸下来


class 字幕:
    def __init__(s, 字时, 字体, 居中=False):
        s.f = ImageFont.truetype(字体, 字号 * 2); s.库 = {}; s.行 = []; L = json.load(open(字时, encoding="utf-8"))
        for l in L:
            x, 位, 时 = 0., [], []
            for c, t in l["字"]:
                if c == " ": x += 字号 * .5; continue
                位.append((c, x)); 时.append(t); x += 字号 * 1.05
            入 = 时[0] - 提前; 出 = l["收"]
            if abs(时[0] - 硬切) < .15: 入 = 硬切
            n = len(位); 起x = (1920 - x) / 2 if 居中 else 左
            s.行.append(dict(字=[(c, 起x + p) for c, p in 位], 时=时, 入=入, 出=出, 没=出 + (n + 1) / J.FPS))
        for a, b in zip(s.行, s.行[1:]):   # 两行挨得近就早一点收，绝不叠在一起
            b["入"] = max(b["入"], min(b["时"][0] - .04, max(b["入"], a["没"]))); a["没"] = min(a["没"], b["入"])
            a["出"] = min(a["出"], max(a["时"][-1] + .12, a["没"] - (len(a["字"]) + 1) / J.FPS))

    def 字(s, c, 色, 放):
        k = (c, 色, 放)
        if k not in s.库:
            r = 字号 * 2; im = Image.new("RGBA", (r * 2, r * 2), (*黑, 0)); ImageDraw.Draw(im).text((r, r), c, font=s.f, fill=(*色, 255), anchor="mm", stroke_width=边 * 2, stroke_fill=(*黑, 255)); w = int(round(r * 放)); s.库[k] = np.asarray(im.resize((w, w), Image.LANCZOS), np.float32) / 255
        return s.库[k]

    def 画(s, 图, f):
        t = f / J.FPS; 半 = .5 / J.FPS; 动 = False
        for l in s.行:
            if not (l["入"] - 半 <= t < l["没"] - 半): continue
            n = len(l["字"]); 留 = n if t < l["出"] else n - int((t - l["出"]) * J.FPS * n / max(1, round((l["没"] - l["出"]) * J.FPS))) - 1
            入 = min(1., (t - l["入"] + 1 / J.FPS) / .125) if l["入"] != 硬切 else 1.
            for (c, x), t0 in list(zip(l["字"], l["时"]))[:max(0, 留)]:
                过 = t + 半 - t0; g = s.字(c, 白 if 过 >= 0 else 灰, round(1 + .16 * max(0., 1 - 过 * J.FPS / 4), 3) if 过 >= 0 else 1.); h, w = g.shape[:2]
                a, b = int(round(1080 - 底 - 字号 / 2 - h / 2)), int(round(x + 字号 / 2 - w / 2)); y0 = max(0, a); x0 = max(0, b); q = g[y0 - a:1080 - a, x0 - b:]; z = 图[y0:y0 + q.shape[0], x0:x0 + q.shape[1]]; al = q[..., 3:] * 入; z[:] = np.round(z * (1 - al) + q[..., :3] * 255 * al).astype(np.uint8); 动 = True
        return 动


def 读(f): return np.array(Image.open(f"{sys.argv[3]}/{f:05d}.png").convert("RGB"))


if __name__ == "__main__":
    s = 字幕(sys.argv[1], sys.argv[2])
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", str(J.FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "slow",
                          "-crf", os.environ.get("CRF", "20"), "-profile:v", "high", "-g", "48", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-movflags", "+faststart", sys.argv[4]], stdin=subprocess.PIPE)
    for f in range(J.总帧数): g = 读(f); s.画(g, f); p.stdin.write(g.tobytes())
    p.stdin.close(); sys.exit(p.wait())
