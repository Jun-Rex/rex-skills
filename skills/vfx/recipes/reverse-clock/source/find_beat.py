"""给一首歌找拍子：每分钟多少拍，副歌第一拍准确在第几秒，写进设置。

python find_beat.py <歌> <副歌大概从第几秒开始>
做法：先估个大概速度，再在全曲的起音强度上找最尖的那个频率，速度和拍点的位置一起出来。
"""
import json, os, subprocess, sys
import numpy as np, librosa

if len(sys.argv) != 3: sys.exit("要两样：歌文件，副歌大概从第几秒开始唱。例如 bash make.sh song ~/我的歌.mp3 62")
歌 = os.path.abspath(os.path.expanduser(sys.argv[1]))
if not os.path.isfile(歌): sys.exit(f"没有这个文件：{歌}")
try: 说 = float(sys.argv[2])
except ValueError: sys.exit("副歌的秒数写成数字，1 分 02 秒就是 62")
SR, 跳 = 22050, 128
r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", 歌, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True)
if r.returncode: sys.exit("这个文件打不开：" + r.stderr.decode(errors="replace")[-300:])
x = np.frombuffer(r.stdout, np.float32); 长 = len(x) / SR
if not 0 < 说 < 长: sys.exit(f"这首歌一共 {长:.0f} 秒，副歌的秒数不对")
强 = librosa.onset.onset_strength(y=x, sr=SR, hop_length=跳, n_fft=1024); 时 = np.arange(len(强)) * 跳 / SR
粗 = float(np.atleast_1d(librosa.beat.beat_track(onset_envelope=强, sr=SR, hop_length=跳, start_bpm=100)[0])[0]); 强 = 强 - 强.mean()
def 尖(b, 选=slice(None)): return (强[选] * np.exp(-2j * np.pi * 时[选] * b / 60)).sum()      # 在每分钟 b 拍上有多齐
for 宽, 步 in ((粗 * .04, .02), (.05, .0005)):
    试 = np.arange(粗 - 宽, 粗 + 宽, 步); 粗 = float(试[np.argmax([abs(尖(b)) for b in 试])])
while 粗 > 125: 粗 /= 2
while 粗 < 62.5: 粗 *= 2
# 再拿每一拍附近敲得最响的那一下拟合一条直线，速度和第一拍都准到毫秒
拍 = 60 / 粗; 首 = -np.angle(尖(粗)) / 2 / np.pi * 拍
for 窗 in (.06, .035, .02, .02):
    K, T, W = [], [], []
    for k in range(-2, int(长 / 拍) + 2):
        选 = np.nonzero((时 > 首 + k * 拍 - 窗) & (时 < 首 + k * 拍 + 窗))[0]
        if len(选) and 强[选].max() > 强.std(): K.append(k); T.append(时[选[np.argmax(强[选])]]); W.append(min(强[选].max(), 6 * 强.std()))
    if len(K) < 16: sys.exit("这首歌听不出清楚的鼓点，对不了拍。换一首有鼓的歌")
    拍, 首 = np.polyfit(K, T, 1, w=np.sqrt(W))
首 -= .015; 速 = 粗 = 60 / 拍      # 起音强度的峰比真的敲下去晚 15 毫秒，拿已知拍点的鼓声量出来的
# 稳不稳：切成 20 秒一段，看每段的拍点有没有越跑越远
段 = [np.angle(尖(粗, (时 >= a) & (时 < a + 20))) for a in np.arange(5, 长 - 25, 20)]; 跑 = np.ptp(np.unwrap(段)) / 2 / np.pi * 60 / 粗 * 1000 if len(段) > 1 else 0
# 副歌第一拍：在他说的那一刻前后一秒里，挑离得近又敲得响的那个半拍
格 = 首 + np.arange(-2, int(长 / (30 / 粗)) + 3) * 30 / 粗; 格 = 格[(格 > max(0, 说 - 1)) & (格 < 说 + 1)]
响 = np.array([强[(时 > g - .04) & (时 < g + .04)].max(initial=0) for g in 格]); 副 = float(格[np.argmax((响 + 1e-6) * np.exp(-((格 - 说) / .5) ** 2))])
print(f"每分钟 {速:.3f} 拍，副歌第一拍在 {副:.3f} 秒，整条片子会是 {88 * 拍:.1f} 秒")
if 跑 > 60: print(f"注意：这首歌的速度前后不稳，最多差 {跑:.0f} 毫秒，后面会对不准。换一首用鼓机做的歌更稳")
if 副 < 40 * 拍: sys.exit(f"副歌来得太早：副歌前面片子要用 {40 * 拍:.0f} 秒的歌。换后面那遍副歌的秒数再试")
p = os.environ["RC_SETTINGS"]; s = json.load(open(p, encoding="utf-8")); s.update({"速度": round(速, 3), "歌": 歌, "副歌在歌的第几秒": round(副, 3)})
open(p, "w", encoding="utf-8").write(json.dumps(s, ensure_ascii=False, indent=2) + "\n"); print("写进设置了：", p)
