"""把用户自己的歌铺到片子上。

python song.py <歌> <片子.mp4> <输出.mp4>
歌的速度和副歌第一拍由 find_beat.py 量好，写在设置里。片子照歌的速度渲，所以歌不用拉长缩短。

歌怎么铺（小节.拍）：
  1.1–2.4   从 3.1 开始的那两小节，倒着放，越来越响，正好接上 3.1
  3.1–12.3  副歌前面十小节，一路不剪
  12.4      音乐全停一拍
  13.1      副歌第一拍，对着他发力推指针
  19.4      画面黑，音乐收掉
  20.1–22.3 歌接着放，隔得很远，慢慢没了。秒针往前走一格，黑
"""
import re, subprocess, sys, tempfile
import numpy as np
from scipy.io import wavfile
import beats as J, drums as S
from beats import B, 秒

SR = 48000; N = int(round(J.总秒数 * SR)); 副 = float(J.设.get("副歌在歌的第几秒") or 0)
if not 副: sys.exit("设置里没有副歌的秒数，先跑 bash make.sh song 歌文件 副歌的秒数")
r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", sys.argv[1], "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True)
if r.returncode: sys.exit("歌打不开：" + r.stderr.decode(errors="replace")[-300:])
歌 = np.frombuffer(r.stdout, np.float32).reshape(-1, 2).T.astype(float); 歌 = 歌 / max(np.percentile(np.abs(歌), 99.9), 1e-6) * .5; 出 = np.zeros((2, N))
歌时 = lambda b: 副 + 秒(b - B(13))        # 片子的拍 → 歌里第几秒
if 歌时(B(3)) < 0: sys.exit("副歌前面不够长，换后面那遍副歌")


def 取(a, z):      # 歌里 a 到 z 秒，不够长就补静音
    i, k = int(round(a * SR)), int(round((z - a) * SR)); q = 歌[:, i:i + k]; return np.pad(q, ((0, 0), (0, k - q.shape[1])))


def 贴(x, 片秒, 进=.004, 退=.004, 量=1.):
    s = int(round(片秒 * SR)); x = x[:, :N - s].copy(); i, o = max(1, int(进 * SR)), max(1, int(退 * SR))
    x[:, :i] *= np.sin(np.linspace(0, np.pi / 2, i)); x[:, -o:] *= np.cos(np.linspace(0, np.pi / 2, o)); 出[:, s:s + x.shape[1]] += x * 量


def 响(x, b, 量):  # 单声道音效
    s = int(round(秒(b) * SR)); n = min(len(x), N - s); 出[:, s:s + n] += x[:n] * 量


头 = 取(歌时(B(3)), 歌时(B(5)))[:, ::-1].copy(); 头 *= np.linspace(0, 1, 头.shape[1]) ** 1.5; 贴(头, 0, 退=.002)
贴(取(歌时(B(3)), 歌时(B(12, 4))), 秒(B(3)), 进=.002, 退=.035)
贴(取(歌时(B(13)) - .008, 歌时(B(19, 4)) + .15), 秒(B(13)) - .008, 进=.006, 退=.15)
尾 = 取(歌时(B(20)), 歌时(B(22, 3))); 尾 = np.stack([S.滤(c, "lowpass", 1100) for c in 尾]); 贴(尾, 秒(B(20)), 进=.4, 退=秒(8), 量=.45)
# 秒针声、站台灯的电流声、副歌落下时垫一口低频
响(S.滴(1.0), B(1, 1), .10); 响(S.滴(.8), B(1, 3), .10); 响(S.滴(.7), B(1, 4), .16); 响(S.金属(.9, 260, 8, 7, 1), B(1, 4), .018)
响(S.滤(S.轰(1.6, 3), "lowpass", 110, 4), B(13), .16)
d = 秒(B(22, 3) - B(20)); t = np.arange(int(d * SR)) / SR; h = sum(np.sin(2 * np.pi * 100 * k * t + k) / k for k in (1, 2, 3, 5, 8)); 响(S.收尾(h, 1.2, .004), B(20), .0022)
响(S.滴(1.0), B(22, 2), .13); 响(S.滴(.8), B(22, 3), .09)
with tempfile.TemporaryDirectory() as 夹:
    w = f"{夹}/混.wav"; wavfile.write(w, SR, 出.T.astype(np.float32))
    量 = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", w, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[-1]
    I = float(re.search(r"I:\s*(-?[\d.]+) LUFS", 量)[1])      # 推到约 -14 LUFS，峰值压住，画面原样拷过去不重压
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", sys.argv[2], "-i", w, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", f"volume={-14 - I:.2f}dB,aresample=192000,alimiter=limit=0.78:attack=3:release=60:level=false,aresample=48000",
                    "-c:a", "aac", "-b:a", "320k", "-t", f"{J.总秒数:.6f}", "-movflags", "+faststart", sys.argv[3]], check=True)
print("配好歌了", sys.argv[3])
