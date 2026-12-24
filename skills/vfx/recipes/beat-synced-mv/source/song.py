"""把歌剪好铺上，音效垫在底下，出 工作/铺歌声.wav 。没给歌就跳过。由 render.sh 调用。
前半段接到急停为止，静 6 拍，后半段从小水獭冲出屏幕那一下起。最后老电脑自己亮，歌缩进它的小喇叭，屏幕一灭就断。"""
import json, numpy as np, os, subprocess, sys, wave
from scipy.signal import butter, sosfilt
from beat import BPM, TOTAL, FPS, EV, WORK
J = json.load(open(os.path.join(WORK, 'song.json'), encoding='utf-8')); D = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(WORK, '铺歌声.wav')
if not J['歌']:
    if os.path.exists(OUT): os.remove(OUT)
    print('没给歌，跳过'); sys.exit()
SR = 48000; N = int(round(TOTAL / FPS * SR)); SPB = 60 / BPM; at = lambda b: int(round(b * SPB * SR))
x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', J['歌'], '-vn', '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, '<f4').reshape(-1, 2).astype(float); x /= np.abs(x).max() + 1e-9
STOP, OUTB, SELF, OFF = EV['s6.急停'], EV['s7.出屏'], EV['s8.自亮'], EV['s8.关']
def cut(b0, b1, sec, fi, fo):                                          # 片子第 b0 到 b1 拍，放歌的第 sec 秒起
    a, b = at(b0), at(b1); s = int(round(sec * SR)); pre = min(int(fi * SR), s); n = b - a + pre; y = x[s - pre:s - pre + n].copy(); y = np.pad(y, ((0, n - len(y)), (0, 0)))
    if pre: y[:pre] *= np.linspace(0, 1, pre)[:, None]
    m = int(fo * SR); y[-m:] *= np.linspace(1, 0, m)[:, None] ** 1.5; lo = a - pre; out = np.zeros((N, 2)); k = max(0, -lo); out[lo + k:lo + len(y)] = y[k:]; return out
v = cut(0, STOP, J['前半段从第几秒放'], .004, .05) + cut(OUTB, OFF, J['后半段从第几秒放'], .004, .012)
# 收尾：整首歌缩进老电脑的小喇叭
t = np.arange(N) / SR / SPB; w = np.clip((t - (SELF - .5)) / .5, 0, 1); w = (w * w * (3 - 2 * w))[:, None]
small = np.tanh(sosfilt(butter(2, [420, 3000], 'band', fs=SR, output='sos'), v.mean(1)) * 2.2) * .42; v = (v * (1 - w) + small[:, None] * w) * 10 ** (-3.5 / 20)
# 音效：开头放得出来，歌满了就让开，冲出屏幕那一下给足
tmp = os.path.join(WORK, '只有音效.wav'); subprocess.run([sys.executable, os.path.join(D, 'sound.py'), tmp, '只出音效'], check=True)
with wave.open(tmp) as f: e = np.frombuffer(f.readframes(f.getnframes()), '<i2').reshape(-1, 2) / 32767.
os.remove(tmp); e = np.pad(e, ((0, max(0, N - len(e))), (0, 0)))[:N]
y = v + e * np.interp(t, [0, 15.8, 16.6, 73.8, 74, 80, 81.5, 82.5, 119.3, 120, 128], [.75, 1.1, .32, .32, 1.1, 1.5, 1.5, .34, .34, .85, 1.])[:, None]
c = 10 ** (-1.5 / 20); k = .72; a = np.abs(y); y = np.where(a > k, np.sign(y) * (k + (c - k) * np.tanh((a - k) / (c - k))), y)      # 太尖的地方软压一下
with wave.open(OUT + '.tmp', 'wb') as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((y * 32767).astype('<i2').tobytes())
os.replace(OUT + '.tmp', OUT); print('铺歌声', round(N / SR, 2), '秒')
