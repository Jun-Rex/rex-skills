"""全片声音，全部用代码合成，不用外面的素材。时间只读 timeline.py。

想法：整条片子只有一个声音，就是「嗯」。大爷嗯一声，狗嗯一声，楼、桥、山、月亮都嗯一声。
同一个「嗯」越变越大：音越来越低，来得越来越慢，尾巴越来越长，再各自加上自己的材质声。
音高直接跟着 nod() 走，头往下沉，音就往下沉，所以声音和画面不会错开。

用法：
  python sound.py 放到哪个文件夹              出两条 wav：带飞字的呼啸声、不带的
  python sound.py 放到哪个文件夹 --啊 录音.wav   结尾那声「啊？」换成自己录的，从「啊」那一帧进
build() 返回 (N, 2) 的浮点数组，48 kHz。
"""
import os
for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ.setdefault(_k, "2")
import argparse, sys, wave, zlib
from functools import lru_cache
from pathlib import Path
import numpy as np
from numba import njit
from scipy import signal, fft
from scipy.ndimage import minimum_filter1d, gaussian_filter1d

这里 = Path(__file__).resolve().parent
sys.path.insert(0, str(这里))
import timeline as T

SR = 48000
每帧 = SR // T.FPS
N = T.总帧数 * 每帧
峰值上限 = -1.4          # dBTP。留一点余量，压成 AAC 以后也不超过 -1
耳机漏音 = True          # 摘下耳机时漏出一点点小曲声，不想要就改 False

# ---------- 响度表：每样东西单独听时最响 0.4 秒的 LUFS。一级一级往上走，月亮最重 ----------
响 = {
    "老李": -22.8, "老王": -22.2, "路人": -21.5, "狗": -22.0, "鸽子": -27.5, "路灯": -20.2,
    "车": -21.3, "塔吊": -19.0, "楼": -20.9, "大桥": -16.8, "山": -18.0, "月亮": -8.2,
    "地球": -20.8, "火星": -20.3, "木星": -18.8, "土星": -19.2, "天王星": -17.8, "海王星": -16.6,
    "银河": -14.8, "老王又": -21.8, "远山又": -22.5, "啊": -18.0,
}
# 点到底时的音高（Hz）。除了鸽子自己说一句短话，整条链一路往下
底音 = {
    "老李": 146.8, "老王": 130.8, "路人": 116.5, "狗": 110.0, "路灯": 98.0,
    "塔吊": 58.3, "大桥": 41.2, "月亮": 29.1,
    "地球": 293.7, "火星": 261.6, "木星": 220.0, "土星": 174.6, "天王星": 164.8, "海王星": 146.8,
    "老王又": 130.8, "远山又": 34.6,
}
鸽子音 = [392.0, 349.2, 370.0, 311.1, 349.2, 277.2, 311.1, 261.6, 233.1]
同伴 = {"车": 6., "楼": 3., "山": 2.5, "鸽子": 3.}          # 一伙里后一个到底时，前面的往下让几分贝
行星们 = ("地球", "火星", "木星", "土星", "天王星", "海王星")
鸽子重 = [1.0, .72, .82, 1.0, .72, .82, 1.0, .75, 1.15]
车音 = [87.3, 82.4, 87.3, 77.8, 82.4, 73.4, 65.4]
楼音 = [55.0, 51.9, 49.0, 49.0, 46.2, 46.2, 43.65]
山音 = [36.7, 34.6, 32.7]


# ==================== 小工具 ====================
def 种(name): return np.random.default_rng(zlib.crc32(name.encode()))
def 样(f): return int(round(f * 每帧))
def 秒(name): return (T.触底帧(name) - T.点头[name]["f0"]) / T.FPS     # 从起头到触底几秒
def 分贝(x): return 10 ** (x / 20)
def 滑(x): x = np.clip(x, 0., 1.); return x * x * (3 - 2 * x)
def 归(x): return x / (np.abs(x).max() + 1e-12)


def 跟(name, n, k=0):
    """nod（k=0）或 follow（k=1）从起头那一刻起，放大到每个采样点。"""
    tab = np.asarray(T._table(name)[k])
    return np.interp(np.arange(n) / SR * T.SR, np.arange(len(tab)), tab, right=0.)


def 速(name, n, k=0):
    v = np.abs(np.gradient(跟(name, n, k)))
    return gaussian_filter1d(v / (v.max() + 1e-12), SR * .004)


def 滤(x, lo=None, hi=None, 阶=2):
    if lo and hi: s = signal.butter(阶, [lo, hi], "band", fs=SR, output="sos")
    elif lo: s = signal.butter(阶, lo, "high", fs=SR, output="sos")
    else: s = signal.butter(阶, hi, "low", fs=SR, output="sos")
    return signal.sosfilt(s, x, axis=0)


def 噪(r, n, lo, hi, 阶=2):
    x = 滤(r.standard_normal(n + 4800), lo, hi, 阶)[4800:]
    return x / x.std()


def 慢噪(r, n, fc):
    """慢慢飘的随机量，大约在正负 1 之间。"""
    m = int(n / SR * fc * 4) + 8
    x = gaussian_filter1d(r.standard_normal(m), 1.6)
    x = signal.resample(x, m * 16); x /= np.abs(x).max()
    return np.interp(np.linspace(8, len(x) - 9, n), np.arange(len(x)), x)


def 顿(x, tb, 宽, 多):
    """触底那一刻整体重一下，重音就钉在那一帧上。"""
    g = 1 + 多 * np.exp(-((np.arange(len(x)) / SR - tb) / 宽) ** 2)
    return x * (g if x.ndim == 1 else g[:, None])


def 收尾(x, 秒数=.05):
    k = min(len(x), int(秒数 * SR)); x = x.copy()
    w = np.cos(np.linspace(0, np.pi / 2, k)) ** 2
    x[-k:] *= w if x.ndim == 1 else w[:, None]
    return x


def 摆(x, p):
    """单声道放到左右之间，-1 最左，1 最右。p 可以是一条线。"""
    a = (np.asarray(p) + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], 1) * 2 ** .5


def 折线(点, 平滑=1.5):
    """[(帧, 分贝)...] 变成整片长的音量线。"""
    f, d = zip(*点)
    x = np.interp(np.arange(T.总帧数 * 20) / 20, f, d)
    if 平滑: x = gaussian_filter1d(x, 平滑 * 20, mode="wrap")
    x = np.interp(np.arange(N) / 每帧 * 20, np.arange(len(x) + 1), np.r_[x, x[0]])
    return np.where(x < -100, 0., 分贝(x))


@njit(fastmath=True, cache=True)
def _加法(ph, G, phi, step):
    n = len(ph); out = np.zeros(n)
    for k in range(G.shape[1]):
        for i in range(n):
            j = i // step; a = (i - j * step) / step
            g = G[j, k] * (1 - a) + G[j + 1, k] * a
            if g > 1e-7: out[i] += g * np.sin((k + 1) * ph[i] + phi[k])
    return out


@njit(fastmath=True, cache=True)
def _敲(x, f, tau, a, sr):
    """一组会响的振动模式，x 是敲它的力。"""
    out = np.zeros(len(x))
    for m in range(len(f)):
        w = 2 * np.pi * f[m] / sr; r = np.exp(-1 / (tau[m] * sr))
        c = 2 * r * np.cos(w); d = r * r; g = a[m] * np.sin(w)
        y1 = y2 = 0.
        for i in range(len(x)):
            y = c * y1 - d * y2 + g * x[i]
            out[i] += y; y2 = y1; y1 = y
    return out


def 敲(x, f, tau, a=None):
    f = np.asarray(f, float); tau = np.broadcast_to(np.asarray(tau, float), f.shape).copy()
    a = np.ones(len(f)) if a is None else np.asarray(a, float)
    return _敲(np.asarray(x, float), f, tau, a, float(SR))


def 点力(n, 秒表, 力=None, 软=.0008):
    """在几个时刻各敲一下。软是敲击面有多软（秒）。"""
    x = np.zeros(n)
    for i, t in enumerate(np.atleast_1d(秒表)):
        j = int(t * SR)
        if 0 <= j < n: x[j] += 1. if 力 is None else 力[i]
    return gaussian_filter1d(x, 软 * SR, mode="constant") * 软 * SR


def 吱嘎(r, n, 率, 力, f, tau, a=None):
    """一卡一滑：金属、木头受力时的吱嘎。率是每秒卡几下，力是多用劲。"""
    ph = np.cumsum(率 * (1 + .25 * 慢噪(r, n, 14))) / SR
    x = np.zeros(n); i = np.nonzero(np.diff(np.floor(ph)))[0]
    x[i] = 力[i] * r.uniform(.45, 1., len(i))
    return 敲(x, f, tau, a)


def 碎(r, n, 密, lo, hi, tau=(.004, .02), 幂=2.5):
    """碎石、火花、水泡这种零零碎碎的点。密是每秒几个（可以是一条线）。"""
    密 = np.broadcast_to(密, (n,)); i = np.nonzero(r.random(n) < 密 / SR)[0]
    组 = 14; out = np.zeros(n); g = r.integers(0, 组, len(i)); 力 = r.random(len(i)) ** 幂 + .04
    for k in range(组):
        x = np.zeros(n); x[i[g == k]] = 力[g == k]
        out += 敲(x, [np.exp(r.uniform(np.log(lo), np.log(hi)))], [r.uniform(*tau)])
    return out


# ==================== 「嗯」====================
鼻 = ((270, 75, 1.0), (1000, 170, .28), (2150, 260, .10), (3100, 350, .04))     # 频率、宽度、强弱

厚鼻 = ((270, 80, 1.0), (740, 190, .70), (1420, 300, .36), (2600, 500, .12))      # 大家伙用的，中间厚一点，小喇叭也听得出


def 共振峰(f, 体型, 峰=鼻):
    """闭着嘴的胸腔。体型越小，身子越大，共振越低。"""
    g = np.zeros(np.shape(f))
    for F, B, A in 峰:
        F = F * 体型; B = max(B * 体型, 18)
        g += A * (B / F) / np.sqrt((1 - (f / F) ** 2) ** 2 + (f * B / F / F) ** 2)
    return g + .16 / (1 + (f / (270 * 体型)) ** 4)


def 嗯(name, 底, 落差, 体型, 尾, 起=.06, 倾斜=.9, 糙=.1, 峰=鼻, 重=.35, 同=None, 错相=False, 尾形=None, 回=.4):
    """一声「嗯」。落差是起头比最低处高几个半音。音高跟着点头走，触底那一刻最重。"""
    r = 种("嗯" + (同 or name)); tb = 秒(name); 大 = T.点头[name]["size"]
    n = int((tb + 尾 * 6.5) * SR); t = np.arange(n) / SR
    nd = 跟(name, n); 顶 = nd.max(); 后 = t > tb
    音 = np.where(后, 顶 - 回 * (顶 - nd), nd)                  # 抬头时只回升一点，听着是「嗯。」不是「嗯？」
    音 = gaussian_filter1d(音, SR * .008)
    f = 底 * 2 ** (落差 * (顶 - 音) / 12) * (1 + .004 * 慢噪(r, n, 5))
    A = 滑(t / 起) * (.27 + .73 * np.clip(nd / 顶, 0, 1) ** 1.6)
    A = np.where(后, np.exp(-(t - tb) / 尾) if 尾形 is None else 尾形(t - tb), A)
    开 = np.clip(A, 0, 1)                                       # 越用力越亮。大东西起头是闷的，触底才亮，尾巴又闷回去
    A *= 1 + 重 * np.exp(-((t - tb) / (.03 + .06 * 大)) ** 2)
    A *= 1 + 糙 * np.clip(噪(r, n, 6, 45), -2, 2) * .5
    step = 240; fc = np.r_[f[::step], f[-1], f[-1]][:, None]
    K = int(min(70, 5200 / f.min())); k = np.arange(1, K + 1)[None]
    张 = 1 + .45 * (1 - 滑(np.r_[t[::step], t[-1], t[-1]] / (.95 * tb)))[:, None]                   # 嘴先松着再闭上，「呃」变「ng」，点到底正好闭上
    G = k ** -倾斜 * 共振峰(fc * k / 张, 体型, 峰) / (1 + (fc * k / 5200) ** 8)
    闷 = 底 * (3 + 5 * (1 - 大)); 截 = 闷 + (6000 - 闷) * np.r_[开[::step], 开[-1], 开[-1]][:, None] ** (1 + 1.5 * 大)
    G /= 1 + (fc * k / 截) ** 3
    弯 = 9 if 大 > .4 else 14; phi = -np.pi * np.arange(K) * (np.arange(K) + 1) / 弯        # 泛音错开，听着是闷闷一片，不是一下下的脉冲
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = _加法(ph, G, phi, step) * A
    if not 错相: return 收尾(归(x))
    q = phi.copy(); q[3:] += r.uniform(-1.1, 1.1, K - 3)        # 左右高一点的泛音错开，显得大
    return 收尾(归(np.stack([x, _加法(ph, G, q, step) * A], 1)))


@njit(fastmath=True, cache=True)
def _声带(f, 开, 气, 抖, 晃, 白, 哑):
    """一开一合的声带。每一下的长短、轻重都差一点点，开着的时候漏气。"""
    n = len(f); out = np.zeros(n); p = 1.; k = 0; T_ = SR / f[0]; a = 1.
    for i in range(n):
        if p >= 1.:
            p -= 1.; k += 1; T_ = SR / f[i] * (1 + 抖[k % len(抖)] * 哑[i]); a = 1 + 晃[k % len(晃)] * 哑[i]
        g = w = 0.
        if p < 开[i]: u = p / 开[i]; g = u * (2 - 3 * u) * a; w = u * u * (1 - u) * 6.75
        out[i] = g + 气[i] * 白[i] * (.25 + w); p += 1. / T_
    return out


@njit(fastmath=True, cache=True)
def _腔(x, F, B, 反, 步):
    """一节一节的共振腔，每 步 个采样换一次形状，中间走直线。反 为真的那节是把声音吃掉的鼻腔。"""
    y = x.copy()
    for m in range(F.shape[1]):
        s1 = s2 = 0.
        for i in range(len(x)):
            j = i // 步; q = (i - j * 步) / 步; f = F[j, m] * (1 - q) + F[j + 1, m] * q; b = B[j, m] * (1 - q) + B[j + 1, m] * q
            r = np.exp(-np.pi * b / SR); c = 2 * r * np.cos(2 * np.pi * f / SR); d = r * r; g = 1 - c + d; v = y[i]
            if 反[m]: y[i] = (v - c * s1 + d * s2) / g; s2 = s1; s1 = v
            else: y[i] = g * v + c * s1 - d * s2; s2 = s1; s1 = y[i]
    return y


def 人嗯(name, 底, 落差, 体型, 尾, 同=None):
    """喉咙里的一声「嗯」：声带、漏气、嘴先松着再闭上，气从鼻子走。点到底正好闭上，尾巴往下掉，有点哑。
    光用平滑的泛音，听着像电子琴滑音，所以人和狗走这一条。"""
    r = 种("喉" + (同 or name)); tb = 秒(name); n = int((tb + 尾 * 6) * SR); t = np.arange(n) / SR
    nd = 跟(name, n); 顶 = nd.max(); 后 = t > tb
    音 = 落差 * np.where(后, 0, (顶 - nd) / 顶) - 1.6 * np.exp(-t / .05) - 1.8 * 滑((t - tb) / .35) + .25 * 慢噪(r, n, 6) + .10 * np.sin(2 * np.pi * 5.3 * t + 1)
    f = 底 * 2 ** (音 / 12); A = 滑(t / .045) * (.32 + .68 * np.clip(nd / 顶, 0, 1) ** 1.6) * (1 + .12 * np.exp(-((t - .07) / .05) ** 2))
    A = np.where(后, np.exp(-(t - tb) / 尾), A) * (1 + .3 * np.exp(-((t - tb) / .05) ** 2)); A /= A.max()
    步 = 48; o = (1 - 滑(np.arange(0, n + 2 * 步, 步) / SR / (.95 * tb)))[:, None]                     # 1 是「呃」，0 是闭上嘴的鼻音
    F = (np.array([270, 1020, 2150, 3150, 850]) + np.array([210, 230, 250, 100, 210]) * o) * 体型
    B = (np.array([70, 170, 260, 380, 150]) + np.array([30, -40, -60, -80, 1100]) * o) * 体型 ** .7
    抖, 晃 = (gaussian_filter1d(r.standard_normal(4096), .9) * 1.6 for _ in "两样")
    x = _声带(f, .78 - .12 * A, .16 * (1.3 - .5 * A), 抖 * .020, 晃 * .12, r.standard_normal(n), 1 + 2.5 * 滑((t - tb - .05) / .2))
    x = _腔(x, F, B, np.array([False] * 4 + [True]), 步); 闷 = 滤(x, None, 1800 * 体型, 1); x = 闷 + (x - 闷) * A * .6     # 越用力越亮
    return 收尾(归(滤(x, 45, 5200) * A))


def 提中(x, 倍, 界=170):
    """低音不动，把上半截提起来。手机喇叭放不出低音，全靠这一截。"""
    低 = signal.sosfiltfilt(signal.butter(2, 界, "low", fs=SR, output="sos"), x, axis=0); return 低 + 倍 * (x - 低)


def 沉(n, t0, f1, f2, 滑秒, 尾, 起=.004):
    """触底那一沉：从 f1 滑到 f2 的低音。"""
    t = np.arange(n) / SR - t0; u = np.maximum(t, 0)
    f = f2 + (f1 - f2) * np.exp(-u / 滑秒)
    return np.where(t > 0, np.sin(2 * np.pi * np.cumsum(np.where(t > 0, f, 0)) / SR) * 滑(u / 起) * np.exp(-u / 尾), 0)


# ==================== 量响度 ====================
_K1 = ([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585])
_K2 = ([1., -2., 1.], [1, -1.99004745483398, .99007225036621])


def K权(x): return signal.lfilter(*_K2, signal.lfilter(*_K1, x, axis=0), axis=0)


def 瞬响(x, 窗=.4):
    """每 10 毫秒一个 LUFS，窗长 0.4 秒。返回的第 i 个对应窗尾在 i*10 毫秒。"""
    k = int(窗 * SR); y = np.pad(K权(np.pad(x, ((0, k), (0, 0)))), ((k, 0), (0, 0)))
    c = np.cumsum(np.r_[0., (y ** 2).sum(1)])
    i = np.arange(k, len(c), SR // 100)
    return -.691 + 10 * np.log10((c[i] - c[i - k]) / k + 1e-14)


def 真峰(x):
    y = signal.resample_poly(np.pad(x, ((64, 64), (0, 0)), mode="wrap"), 4, 1, axis=0)
    return 20 * np.log10(np.abs(y).max() + 1e-12)


# ==================== 每样东西 ====================
_件 = []


def 加(name, 起帧, x, 层, 送=None, 目标=None):
    """登记一个声音。层：人间、天上、收。送：送多少去哪个回声。"""
    if 目标 is not None: x = x * 分贝(目标 - 瞬响(x).max())
    _件.append(dict(名=name, 起=样(起帧), x=x.astype(np.float32), 层=层, 送=送 or {}))


def _叠(*层们):
    n = max(len(a) for a, _ in 层们); out = np.zeros((n, 2))
    for a, g in 层们: out[:len(a)] += (a if a.ndim == 2 else a[:, None]) * g
    return out


def 做人和狗():
    f0 = {k: e["f0"] for k, e in T.点头.items()}
    布 = lambda n_, n, g: 噪(种("布" + n_), n, 500, 2600) * 速(n_, n) ** 2 * g
    for 名, 体, 落, 尾, 位, 层, 同 in [("老李", 1.0, 3, .22, -.28, "人间", None), ("老王", .90, 4, .26, .28, "人间", None),
                                  ("路人", .95, 4, .16, -.12, "人间", None), ("老王又", .90, 4, .26, .28, "收", "老王")]:
        x = 人嗯(名, 底音[名], 落, 体, 尾, 同); n = len(x)
        y = _叠((x, 1.), (沉(n, 秒(名) - .02, 95, 62, .05, .10, .02), .22), (布(名, n, 1), .008))
        加(名, f0[名], 摆(y[:, 0], 位), 层, {"巷": .16}, 响[名])
    # 狗：低低的鼻音，脖子上的小牌子叮一下
    r = 种("狗"); x = 人嗯("狗", 底音["狗"], 3, .85, .10); n = len(x) + SR // 3; tb = 秒("狗")
    t = np.arange(n) / SR; 气 = 噪(r, n, 500, 1700) * np.exp(-((t - tb) / .045) ** 2)
    牌 = 敲(点力(n, [tb + .01, tb + .075, tb + .21], [1, .5, .3], .0002), [2790, 4130, 5870, 7240], [.10, .08, .05, .03], [1, .7, .4, .2])
    y = _叠((x, 1.), (归(气), .16), (归(牌), .05)); 加("狗", f0["狗"], 摆(y[:, 0], .2), "人间", {"巷": .16}, 响["狗"])


def 做鸽子():
    """咕。喉咙里一抖一抖，一半是气。只用干净的音，九只连着滑下来就成了电子琴。"""
    for i, (音, 重) in enumerate(zip(鸽子音, 鸽子重)):
        名 = f"鸽子{i}"; r = 种(名); tb = 秒(名); 尾 = .055 if i < 8 else .15
        n = int((tb + 尾 * 6) * SR); t = np.arange(n) / SR; nd = 跟(名, n); 咕 = 2 * np.pi * 24 * t
        f = 音 * 2 ** (.8 * (1 - np.clip(nd, 0, 1.1)) / 12) * (1 + .018 * np.sin(咕)) * (1 + .012 * 慢噪(r, n, 40))
        A = np.where(t < tb, 滑(t / .02) * (.35 + .65 * np.clip(t / tb, 0, 1) ** 2), np.exp(-(t - tb) / 尾))
        A = A * (1 - .9 * (.5 + .5 * np.sin(咕 + r.uniform(0, 6)))); ph = 2 * np.pi * np.cumsum(f) / SR
        x = (np.sin(ph) + .1 * np.sin(2 * ph + 1) + .5 * 噪(r, n, 音 * .85, 音 * 1.5) + .18 * 噪(r, n, 900, 2600)) * A
        x = 收尾(归(x), .02); x *= 分贝(响["鸽子"] - 瞬响(摆(x, 0)).max()) * 重
        加(名, T.点头[名]["f0"], 摆(x, -.6 + 1.2 * i / 8), "人间", {"街": .22})


def 做路灯():
    名 = "路灯"; r = 种(名); tb = 秒(名); n = int(2.1 * SR); t = np.arange(n) / SR; v = 速(名, n)
    x = 人嗯(名, 底音[名], 4, .85, .22)[:n]
    嘎 = 吱嘎(r, n, 11 + 70 * v, v ** 1.2 * 滑(t / .03), [262, 611, 1043, 1720, 2540, 3480], [.05, .04, .03, .02, .012, .008], [1, .8, .9, .6, .35, .2])
    当 = 敲(点力(n, [tb], 软=.0012), [98, 201, 311, 566, 873, 1290], [.5, .42, .3, .2, .13, .08], [1, .8, .6, .5, .3, .2])
    电 = sum(np.sin(2 * np.pi * 100 * k * t + k) / k for k in (1, 2, 3, 5, 7, 9)) * np.exp(-((t - tb) / .28) ** 2)
    y = _叠((x, 1.), (归(嘎), .30), (归(当), .20), (归(电), .03))
    加(名, T.点头[名]["f0"], 摆(收尾(提中(y[:, 0], 1.4)), .25), "人间", {"街": .22}, 响[名])


def 做车():
    for i, 音 in enumerate(车音):
        名 = f"车{i}"; r = 种(名); tb = 秒(名); 尾 = .10 if i < 6 else .34
        x = 嗯(名, 音, 4, .58, 尾, 起=.03, 倾斜=.8, 糙=.15); n = len(x) + SR // 4; t = np.arange(n) / SR; v = 速(名, n)
        身 = 敲(点力(n, [tb - .01], 软=.0022), [71, 118, 163, 236, 331, 447, 610, 860], [.14, .11, .09, .06, .05, .04, .03, .022], [.9, .9, .9, .9, .8, .6, .45, .3])   # 车头盖子闷闷地一响
        气 = 噪(r, n, 420, 1900) * v ** 1.6 * np.where(t < tb, 1, .5)                     # 避震器往下压那口气
        簧 = 吱嘎(r, n, 60 + 160 * v, v ** 2 * (t > tb), [720 + 37 * i, 1310 + 60 * i], [.02, .012])
        y = _叠((x, 1.), (沉(n, tb - .015, 128, 音 * .8, .03, .11), .6), (归(身), .75), (归(气), .07), (归(簧), .04))
        重 = [1, .75, .85, 1, .75, .85, 1.2][i]
        y = 顿(收尾(提中(y[:, 0], 2.4)), tb, .03, .6); y = 摆(y, -.55 + 1.1 * i / 6)
        加(名, T.点头[名]["f0"], y * 分贝(响["车"] - 瞬响(y).max()) * 重, "人间", {"街": .16})


def 做塔吊():
    名 = "塔吊"; r = 种(名); tb = 秒(名); n = int(4.2 * SR); t = np.arange(n) / SR; v = 速(名, n); nd = 跟(名, n)
    x = 嗯(名, 底音[名], 6, .50, .52, 起=.10, 倾斜=.75, 糙=.25)
    呻 = 吱嘎(r, n, 8 + 34 * v, v ** 1.1 * 滑(t / .05), [139, 187, 263, 381, 527, 749, 1093, 1571], [.35, .3, .26, .2, .14, .09, .05, .03], [1, 1, .9, .8, .6, .5, .3, .15])
    基 = 2 * np.pi * np.cumsum(233 * 2 ** (-nd * 6 / 12)) / SR
    鸣 = np.sin(基 + 1.6 * np.sin(1.414 * 基) * v) * v ** .8                             # 整根钢臂在唱
    当 = 敲(点力(n, [tb, tb + .012], [1, .6], .002), [58, 117, 181, 269, 402, 655], [.65, .6, .5, .4, .3, .2], [1, .9, .8, .6, .4, .25])
    链 = 敲(点力(n, tb + np.array([.16, .27, .41, .60]), [1, .7, .5, .3], .0003), [1630, 2470, 3390], [.12, .09, .05])
    y = _叠((x, 1.), (归(呻), .42), (归(鸣), .13), (归(当), .55), (归(链), .03))
    加(名, T.点头[名]["f0"], 摆(顿(收尾(提中(y[:, 0], 1.7), .4), tb, .04, .3), -.15), "人间", {"城": .30}, 响[名])


def 做楼():
    for i, 音 in enumerate(楼音):
        名 = f"楼{i}"; r = 种(名); tb = 秒(名); n = int(3.6 * SR); t = np.arange(n) / SR; v = 速(名, n); fv = 速(名, n, 1)
        x = 嗯(名, 音, 5, .45, .74, 起=.10, 倾斜=.6, 糙=.3, 峰=厚鼻)
        磨 = 噪(r, n, 65, 330) * v * (1 + .7 * 慢噪(r, n, 22)) + .5 * 归(碎(r, n, 90 * v, 150, 900, (.004, .012))) * 3
        后 = np.where(t > tb, np.exp(-np.maximum(t - tb, 0) / .5), 0)
        玻 = 碎(r, n, 55 * 后, 2500, 6800, (.03, .09), 1.5)                              # 防盗窗里的玻璃轻轻颤
        衣架时 = tb + np.sort(r.uniform(.12, 1.5, 6)); 力 = np.exp(-(衣架时 - tb) / .7) * r.uniform(.4, 1, 6)
        叮 = 敲(点力(n, 衣架时, 力, .0002), np.array([1870, 2960, 4310, 5230]) * r.uniform(.9, 1.12), [.10, .08, .06, .03], [1, .8, .5, .3])
        布 = 噪(r, n, 180, 900) * fv ** 2 * np.where(t > tb * .7, 1, 0)
        咚 = 敲(点力(n, [tb - .008], 软=.0018), np.array([92, 148, 231, 342, 505, 720]) * (1.22, 1.08, 1.0, 1.14, .92, 1.03, .82)[i], [.16, .13, .10, .07, .05, .035], [1, .9, .9, .8, .6, .4])
        y = _叠((x, 1.2), (归(咚), .45), (沉(n, tb - .02, 88, 音, .06, .24, .012), .6), (归(磨), .12), (归(玻), .028), (归(叮), .035), (归(布), .06))
        加(名, T.点头[名]["f0"], 摆(顿(收尾(提中(y[:, 0], 1.6), .4), tb, .05, .5), [-.1, .3, -.4, .5, -.6, .15, .65][i]), "人间", {"城": .26}, 响["楼"])


def 做大桥():
    名 = "大桥"; r = 种(名); tb = 秒(名); n = int(5. * SR); t = np.arange(n) / SR; fo = 跟(名, n, 1)
    # 先像弓慢慢压上低音弦，触底时缆索从低到高被拨了一把
    弓 = 嗯(名, 底音[名], 5, .42, .85, 起=.14, 倾斜=.55, 糙=.2, 重=.2, 峰=((270, 90, 1.), (520, 110, .8), (1040, 220, .35), (2000, 500, .12)))
    y = np.zeros((n, 2)); 弓 = 弓[:n]; y[:len(弓)] += 摆(弓, 0) * .85
    抖 = 2 ** (.35 * fo / 12)
    for i, f in enumerate([41.2, 61.7, 82.4, 123.5, 164.8, 196.0, 246.9]):
        t0 = tb - .012 + i * .013; u = np.maximum(t - t0, 0); s = np.zeros(n)
        ph = 2 * np.pi * np.cumsum(f * 抖) / SR
        for k in range(1, 19):
            a = np.sin(np.pi * k * .19) / k ** .95; 尾 = (2.1 - .16 * i) / (1 + .30 * k)
            s += a * np.sin(ph * k * (1 + .00035 * k * k) ** .5) * np.exp(-u / 尾)
        s *= 滑(u / .004) * (t > t0)
        y += 摆(s, -.6 + .2 * i) * .40 * .88 ** i
    水起 = tb + .16; u = np.maximum(t - 水起, 0); 水形 = 滑(u / .22) * np.exp(-u / .75)
    for c, p in ((0, "左"), (1, "右")):
        q = 种("水" + p); y[:, c] += 噪(q, n, 260, 1900) * 水形 * (1 + .5 * 慢噪(q, n, 5)) * .050
        y[:, c] += 归(碎(q, n, 70 * 水形, 380, 1500, (.01, .035), 2)) * .07
    y[:, :] += 沉(n, tb - .02, 80, 41, .08, .3, .015)[:, None] * .45
    加(名, T.点头[名]["f0"], 顿(收尾(提中(y, 1.5), .6), tb, .05, .6), "人间", {"城": .24}, 响[名])


def _滚(r, n, 形, 远=False):
    """地底滚过来的轰隆：低频一坨一坨，中频给手机听，再撒碎石。"""
    坨 = np.clip(.55 + .75 * 慢噪(r, n, 7), .05, 2)
    低 = 噪(r, n, 24, 95, 2) * 坨; 中 = 噪(r, n, 100, 380, 2) * np.clip(.4 + .9 * 慢噪(r, n, 11), .03, 2)
    石 = 0 if 远 else 归(碎(r, n, 10 + 75 * 形, 260, 2400, (.004, .02), 3)) * 1.1
    return (低 * .95 + 中 * (1.1 if 远 else .42) + 石) * 形


def 做山():
    for i, 音 in enumerate(山音):
        名 = f"山{i}"; r = 种(名); tb = 秒(名); n = int(5.2 * SR); t = np.arange(n) / SR; nd = 跟(名, n); v = 速(名, n)
        x = 嗯(名, 音, 6, .34, 1.25, 起=.12, 倾斜=.5, 糙=.3, 错相=True, 峰=厚鼻)
        形 = np.where(t < tb, 滑(t / .1) * (.16 + .84 * np.clip(nd / nd.max(), 0, 1) ** 1.4), np.exp(-(t - tb) / 1.15)) + .18 * v
        滚 = np.stack([_滚(种(名 + "左"), n, 形), _滚(种(名 + "右"), n, 形)], 1); 滚 /= np.abs(滚).max()
        y = 提中(_叠((x, 1.9), (滚, .36), (沉(n, tb - .03, 70, 音, .10, .45, .02), .7)), 1.4)
        p = (-.35, .35, 0)[i]; y *= np.array([1 - max(p, 0) * .5, 1 + min(p, 0) * .5])
        加(名, T.点头[名]["f0"], 顿(收尾(y, .8), tb, .08, .45), "人间", {"谷": .20}, 响["山"])


def 做鸟():
    """一群鸟慢慢扑起来。每一下翅膀都是软的，先稀后密再远去。扑得太脆太齐，跟山叠在一起会像爆炸。"""
    a, b = T.动作["鸟群惊起"]; n = 样(b - a) + SR // 2; out = np.zeros((n, 2)); r = 种("鸟")
    for i in range(24):
        t0 = r.uniform(0, 1) ** .8 * .95; 率 = r.uniform(6.5, 10.5); 长 = r.uniform(.7, 1.2); 位 = r.uniform(-.8, .8); m = int(长 * 率)
        tt = t0 + np.arange(m) / 率 + r.normal(0, .008, m); g = r.uniform(.3, 1) ** 1.5; fc = r.uniform(420, 1100)
        for j, s in enumerate(tt):
            w = int(r.uniform(.07, .11) * SR); k = max(0, int(s * SR))
            if k + w > n: break
            x = 噪(r, w, fc, fc * 1.9, 1) * np.hanning(w) * g * np.sin(np.pi * (j + .7) / (m + .4))
            out[k:k + w] += 摆(x, 位 * (1 + .3 * j / 率))
    out = 滤(out, 300, 3200, 1) * 滑(np.arange(n) / SR / .5)[:, None]
    加("鸟群", a, 收尾(out, .4), "人间", {"谷": .16}, -36.)


def 做月亮():
    """全片最重的一下。真空里先冒出一点低音，沉到底时胸口发麻，手机上靠 90 到 500 Hz 的泛音撑住。"""
    名 = "月亮"; r = 种(名); tb = 秒(名); n = int(6.2 * SR); t = np.arange(n) / SR; nd = 跟(名, n)
    尾形 = lambda u: .42 * np.exp(-np.maximum(u, 0) / .6) + .58 * np.exp(-np.maximum(u, 0) / 2.8)
    x = 嗯(名, 底音[名], 9, .30, 1.0, 起=.09, 倾斜=.50, 糙=.30, 重=.30, 错相=True, 尾形=尾形, 回=.25,
          峰=((170, 90, 1.25), (640, 190, 1.05), (1080, 300, .85), (1800, 520, .42)))
    底 = 沉(n, tb - .045, 74, 30, .16, .50, .030)
    # 低音过载一点，长出二三四五倍的泛音，小喇叭也听得出是「很大的东西」
    胸 = np.tanh(2.6 * 底 + .35) - np.tanh(.35); 胸 = 滤(滤(胸, 60), None, 420)
    形 = np.where(t < tb, 滑(t / .5) * np.clip(nd / nd.max(), 0, 1) ** 2, np.exp(-np.maximum(t - tb, 0) / .45))
    石 = np.stack([噪(种("月" + c), n, 85, 420) * (1 + .6 * 慢噪(种("月慢" + c), n, 13)) for c in "左右"], 1) * 形[:, None]
    心 = 沉(n, tb - .02, 190, 88, .05, .16, .012)                                       # 触底那一刻的「咚」
    y = _叠((x, 1.), (底, .80), (归(胸), .45), (石 / np.abs(石).max(), .50), (心, .55))
    y = 提中(y, 1.5, 150); y = 顿(np.tanh(3. * 顿(y / np.abs(y).max(), tb, .10, .7)), tb, .07, .45)      # 整个压厚，不靠最后的限幅去按它
    # 低音和上半截分开管。混着压，手机上最重的那一刻反而会被低音压下去一截
    低 = signal.sosfiltfilt(signal.butter(2, 150, "low", fs=SR, output="sos"), y, axis=0); 高 = y - 低; u = np.arange(len(y)) / SR - tb
    高 *= (1 - .5 * 滑(-u / .22) + .8 * 滑((u + .035) / .035) * np.exp(-np.maximum(u, 0) / .16))[:, None]      # 到底前先收着，到底那一下才全放出来
    y = np.tanh(1.8 * 低 / np.abs(低).max()) * .5 + 高 / 高.std() * .06
    y = np.tanh(2.6 * y / np.abs(y).max())
    加(名, T.点头[名]["f0"], 收尾(y, 1.), "天上", {"宇": .24}, 响[名])


def 做行星():
    位 = {"地球": -.2, "火星": .3, "木星": -.4, "土星": .42, "天王星": -.5, "海王星": .5}
    for 名, p in 位.items():
        r = 种(名); 音 = 底音[名]; tb = 秒(名); n = int(4. * SR); t = np.arange(n) / SR; nd = 跟(名, n); 顶 = nd.max()
        大 = 名 in ("木星", "土星")
        f = 音 * 2 ** (3 * (顶 - nd) / 12 * np.where(t > tb, .4, 1) + 0); f = gaussian_filter1d(f, SR * .01)
        A = np.where(t < tb, 滑(t / .07) * (.24 + .76 * np.clip(nd / 顶, 0, 1) ** 1.5), np.exp(-(t - tb) / (.85 if 大 else .6)))
        A *= 1 + .3 * np.exp(-((t - tb) / .05) ** 2); ph = 2 * np.pi * np.cumsum(f) / SR
        y = np.zeros((n, 2))
        for c, d in ((0, -.35), (1, .35)):                                              # 像敲一只很大的碗，左右差一点点，会慢慢晃
            for q, a, s in ((1, 1, 1), (2.004, .34, .7), (2.98, .2, .5), (4.21, .10, .35), (5.6, .05, .22)):
                y[:, c] += a * np.sin(ph * q + 2 * np.pi * d * q * t + q) * np.exp(-np.maximum(t - tb, 0) * (1 / s - 1))
        y *= A[:, None]; y /= np.abs(y).max()
        身 = 嗯(名, 音 / (4 if 大 else 2), 3, .5 if 大 else .62, .7 if 大 else .45, 倾斜=.8, 糙=.1)
        y = _叠((y, .40), (身, .85))
        if 名 == "土星":
            环 = 归(碎(r, n, 160 * A, 2600, 7200, (.05, .16), 2)); y[:len(环)] += 摆(环, .2) * .05   # 光环沙沙响
        g = np.array([1 - max(p, 0) * .55, 1 + min(p, 0) * .55])
        加(名, T.点头[名]["f0"], 收尾(y * g, .6), "天上", {"宇": .22}, 响[名])


def 做银河():
    """一整片往下沉的和声，沉到底就被 710 帧那一刀切掉。"""
    名 = "银河"; r = 种(名); n = int(3.2 * SR); t = np.arange(n) / SR; nd = 跟(名, n); 顶 = nd.max()
    落 = 2 ** (5 * (顶 - nd) / 12); A = 滑(t / .12) * (.17 + .83 * np.clip(nd / 顶, 0, 1) ** 1.5); y = np.zeros((n, 2))
    for f, g in ((36.7, .9), (73.4, 1.), (110, .9), (146.8, .8), (174.6, .62), (220, .6), (261.6, .42), (329.6, .36), (440, .26), (587.3, .16)):
        for d in (-1.6, -.6, .5, 1.5):
            ff = f * 落 * 2 ** (d * 4.5 / 1200) * (1 + .0012 * 慢噪(r, n, 3)); ph = 2 * np.pi * np.cumsum(ff) / SR + r.uniform(0, 6.28)
            s = sum(np.sin(k * ph + k) * k ** -.9 * 共振峰(np.array([f * k]), .95)[0] for k in range(1, 9))
            y += 摆(s, d / 1.7 * min(1, f / 150)) * g
    A *= np.where(t > 秒(名), np.exp(-(t - 秒(名)) / 1.6), 1) * (1 + .22 * np.exp(-((t - 秒(名)) / .06) ** 2))
    y *= A[:, None]; y /= np.abs(y).max()
    星 = np.stack([归(碎(种("星" + c), n, 90 * A, 2600, 6500, (.04, .15), 2)) for c in "左右"], 1) * A[:, None]
    加(名, T.点头[名]["f0"], y + 星 * .045, "天上", {"宇": .30}, 响[名])


def 做收():
    """远山又开始了。片尾刚压到底就黑，第 0 帧接着滚完。整片首尾相接，所以这里直接绕回开头。"""
    名 = "远山又"; tb = 秒(名); n = int(4.6 * SR); t = np.arange(n) / SR; nd = 跟(名, n)
    尾形 = lambda u: .60 * np.exp(-np.maximum(u, 0) / .22) + .40 * np.exp(-np.maximum(u, 0) / .85)
    x = 嗯(名, 底音[名], 6, .36, .75, 起=.2, 倾斜=.55, 糙=.4, 错相=True, 尾形=尾形)
    形 = np.where(t < tb, 滑(t / .12) * (.22 + .78 * np.clip(nd / nd.max(), 0, 1) ** 1.2), 尾形(t - tb))
    滚 = np.stack([_滚(种(名 + c), n, 形, True) for c in "左右"], 1); 滚 /= np.abs(滚).max()
    y = 滤(_叠((x, 1.), (滚, .9), (沉(n, tb - .06, 66, 35, .1, .3, .03), .4)), None, 900, 1)
    加(名, T.点头[名]["f0"], 收尾(y, .8), "收", {"谷": .38}, 响[名])


# ==================== 小动静 ====================
def 做小动静():
    r = 种("小"); a, b = T.动作["老李转头"]; n = 样(b - a); t = np.arange(n) / n
    颈 = 吱嘎(r, n, 9 + 26 * np.sin(np.pi * t) ** 2, np.sin(np.pi * t) ** 1.5, [410, 830, 1370, 2100], [.012, .009, .006, .004])
    加("脖子", a, 摆(归(颈), -.28), "人间", {"巷": .2}, -44.)
    # 路人走进来，三步，停。停下来那一下最轻
    a, b = T.动作["路人走进来"]
    for i, (f, g) in enumerate(((a + 2, 1.), (a + 8, .9), (b - 1, .6))):
        q = 种(f"步{i}"); m = SR // 4; u = np.arange(m) / SR
        s = 沉(m, .002, 120, 66, .015, .035) + 归(噪(q, m, 300, 2600) * np.exp(-u / .018) * 滑(u / .004)) * .35
        加(f"步{i}", f, 摆(s, -.35 + .12 * i) * .028 * g, "人间", {"街": .3})
    q = 种("爪"); m = 样(b - a); s = 敲(点力(m, np.arange(.03, m / SR, .098) + q.normal(0, .006, len(np.arange(.03, m / SR, .098))), 软=.0003), [1900, 3100, 4600], [.006, .004, .003])
    加("狗爪", a, 摆(归(s), .15), "人间", {"街": .3}, -46.)
    # 摘耳机：啵的一下，线轻轻擦过衣服
    a, b = T.动作["老李摘耳机"]; m = SR; u = np.arange(m) / SR; k = .40
    啵 = 沉(m, k, 300, 620, .02, .012, .002) + .25 * 归(噪(种("啵"), m, 900, 4000) * np.exp(-np.maximum(u - k, 0) / .01) * (u > k))
    擦 = 噪(种("线"), m, 1500, 6000) * np.exp(-((u - .30) / .13) ** 2)
    加("摘耳机", a, 摆(归(啵) + .12 * 归(擦), -.3), "收", {"巷": .2}, -37.)
    if 耳机漏音:
        # 他一直在听曲子，所以什么都没懂。自己编的小调，只剩一点尖尖的声音
        a = a + 10; m = 样(T.点头["老王又"]["f0"] - 2 - a); u = np.arange(m) / SR; 拍 = .172; x = np.zeros(m)
        调 = [0, 4, 7, 9, 7, 4, 7, None, 9, 12, 9, 7, 4, 2, 4, None, 7, 9, 7, 4, 2, 0]
        for i, 度 in enumerate(调):
            j = int(i * 拍 * SR); w = np.arange(int(拍 * .95 * SR)) / SR
            if j + len(w) > m: break
            if 度 is not None: x[j:j + len(w)] += signal.square(2 * np.pi * 1046.5 * 2 ** (度 / 12) * w) * np.exp(-w / .09) * .5
            x[j:j + len(w)] += 噪(种(f"嚓{i}"), len(w), 5000, 11000) * np.exp(-w / (.03 if i % 2 else .012)) * .22
        x = 滤(滤(x, 1400), None, 6500) * 滑(u / .06) * 滑((m / SR - u) / .35)
        加("耳机漏音", a, 摆(归(x), -.3), "收", {"巷": .12}, -45.)


def 做啊():
    """电脑合成的「啊？」。跟「嗯」用同一副声带，只是嘴张开了：先顿一下、往下掉、最后往上挑。"""
    r = 种("啊"); n = int(.62 * SR); u = np.arange(n) / n; t = np.arange(n) / SR; 步 = 48
    f = gaussian_filter1d(np.interp(u, [0, .10, .42, .62, .86, 1], [190, 196, 158, 160, 215, 250]), SR * .02)
    f *= 1 + .006 * 慢噪(r, n, 7) + .004 * np.sin(2 * np.pi * 5.2 * t)
    A = gaussian_filter1d(np.interp(u, [0, .06, .2, .45, .78, .92, 1], [0, .7, 1, .78, .95, .4, 0]), SR * .01)
    o = 滑(np.arange(0, n + 2 * 步, 步) / SR / .05)[:, None]
    F = np.array([600, 1200, 2450, 3400, 4300]) + np.array([120, -50, 50, 0, 0]) * o; B = np.array([110, 120, 180, 260, 350]) * np.ones_like(o)
    抖, 晃 = (gaussian_filter1d(r.standard_normal(4096), .9) * 1.6 for _ in "两样")
    x = _声带(f, .82 - .12 * A, .18 * (1.4 - .6 * A), 抖 * .05, 晃 * .28, r.standard_normal(n), 1 + 1.2 * (1 - A))
    x = _腔(x, F, B, np.zeros(5, bool), 步); 闷 = 滤(x, None, 1800, 1); x = 闷 + (x - 闷) * A * .55
    x = 归(收尾(滤(x, 70, 6500) * A, .03)) * .7
    return x


# ==================== 环境 ====================
def 圆噪(name, lo, hi, 斜=0.):
    """整片长、首尾相接的噪声。lo 到 hi 是主要频段，斜是每倍频往下掉多少（0.5 约等于 3 分贝）。"""
    r = 种(name); f = np.fft.rfftfreq(N, 1 / SR); f[0] = f[1]
    s = (r.standard_normal(len(f)) + 1j * r.standard_normal(len(f))) * f ** -斜 / np.sqrt(1 + (lo / f) ** 6) / np.sqrt(1 + (f / hi) ** 6)
    s[0] = 0; x = fft.irfft(s, N); return (x / x.std()).astype(np.float32)


def 圆慢(name, fc):
    m = 2 ** int(np.ceil(np.log2(N / SR * fc * 12))); f = np.fft.rfftfreq(m, N / SR / m); r = 种(name)
    s = (r.standard_normal(len(f)) + 1j * r.standard_normal(len(f))) * np.exp(-(f / fc) ** 2); s[0] = 0
    x = np.fft.irfft(s, m); x /= np.abs(x).max()
    return np.interp(np.arange(N) * m / N, np.arange(m + 1), np.r_[x, x[0]])


def 双(name, *a): return np.stack([圆噪(name + "左", *a), 圆噪(name + "右", *a)], 1)
def 整(f): return round(f * N / SR) / (N / SR)      # 让周期的东西首尾正好接上


def 让路():
    """每次大东西点头之前，周围先静一下。这个停顿比声音本身还要紧。"""
    d = np.zeros(T.总帧数)
    for 名, 深, 前 in (("老李", 7, 14), ("老王", 6, 10), ("路人", 4, 3), ("路灯", 4, 4), ("车0", 3, 4), ("塔吊", 6, 6), ("楼0", 7, 8), ("大桥", 7, 7), ("山0", 9, 10)):
        f0 = T.点头[名]["f0"]; f = np.arange(T.总帧数)
        d = np.maximum(d, 深 * 滑((f - f0 + 前) / 4) * 滑((T.触底帧(名) - f) / 6))
    return np.interp(np.arange(N) / 每帧, np.arange(T.总帧数), 分贝(-gaussian_filter1d(d, 1.)))[:, None]


def 做环境():
    """返回 (人间, 收和开头, 天上) 三条环境声。人间会被 506 帧那阵风带走。"""
    镜 = T.镜头; 静 = -140; 人 = np.zeros((N, 2)); 家 = np.zeros((N, 2)); 天 = np.zeros((N, 2)); t = np.arange(N) / SR
    s4, s7, s9, s10, s11, s13, 黑, 末 = (镜[k][0] for k in ("S04", "S07", "S09", "S10", "S11", "S13", "BLK", "S13")); 末 = T.总帧数
    s3 = 镜["S03"][0]; 转 = T.动作["老李转头"][1]
    阵 = (1 + .55 * 圆慢("阵", .5))[:, None]
    # 老小区傍晚：开头到路人出现，和最后一镜。切回来那一刻几乎没有，慢慢才回来
    回 = [(s13, -17), (s13 + 24, -15), (s13 + 60, -8), (末 - 12, 0), (末, 0)]
    小区 = lambda *前: 折线([(0, 0), *前, (s4 - 1, 0), (s4 + 2, 静), (s13 - .1, 静), *回], .8)[:, None]
    家 += 双("傍晚风", 90, 520, .6) * 阵 * 小区() * 分贝(-44)
    # 蝉：老李转过头以后，蝉也不叫了。等到大家点完头，它才敢在最后回来
    蝉 = np.zeros((N, 2))
    for c, 名, lo, hi, 率, 位 in ((0, "蝉一", 4300, 4900, 88, -.6), (1, "蝉二", 5200, 5800, 117, .7)):
        颤 = .5 + .5 * np.sin(2 * np.pi * 整(率) * t); 涌 = .6 + .4 * np.sin(2 * np.pi * 整(.9 + .4 * c) * t + 2 * c)
        蝉 += 摆(圆噪(名, lo, hi) * 颤 * 涌, 位)
    家 += 蝉 * 折线([(0, 0), (转 + 14, 0), (转 + 22, 静), (末 - 44, 静), (末 - 30, -14), (末 - 8, 0), (末, 0)], .8)[:, None] * 分贝(-46)
    # 隔壁炒菜：油锅滋啦，铲子碰两下锅
    炸 = 双("油", 2200, 7000, .3) * (.55 + .45 * 圆慢("油慢", 9))[:, None]
    家 += 炸 * 小区((转 + 24, -3), (s3, -10)) * 分贝(-52)
    for i, (f, g) in enumerate(((22, 1.), (26, .7), (31, .9), (s3 - 8, .5), (s3 - 4, .7))):
        m = SR // 2; x = 敲(点力(m, [.002], 软=.0004), np.array([940, 1530, 2380, 3170]) * (1 + .03 * i), [.07, .05, .04, .02], [1, .7, .5, .3])
        _绕(家, 样(f), 摆(归(x), .55) * g * 分贝(-46))
    # 远处过去一辆车
    f = np.arange(N) / 每帧; 近 = np.exp(-((f - 46) / 17) ** 2)
    家 += 摆(圆噪("远车", 90, 620, .5) * 近, np.clip((f - 46) / 30, -1, 1) * .7) * 分贝(-45)
    # 街上
    人 += 双("街", 70, 800, .6) * 阵 * 折线([(s4 - 3, 静), (s4, 0), (s7 - 1, 1), (s7 + 2, 静), (末, 静)], .6)[:, None] * 分贝(-45)
    # 高处的城市：低低一片，加高空风
    人 += (双("城", 45, 260, .5) * 1. + 双("高风", 260, 1500, .5) * .45 * 阵) * 折线([(s7 - 3, 静), (s7, 0), (s9 - 1, 1), (s9 + 2, 静), (末, 静)], .6)[:, None] * 分贝(-42)
    # 江面：水一下一下拍
    拍 = (.5 + .5 * 圆慢("拍", 2.2))[:, None]
    人 += (双("江", 260, 2400, .5) * 拍 + 双("江风", 90, 420, .5) * .6) * 折线([(s9 - 3, 静), (s9, 0), (s10 - 1, 0), (s10 + 3, 静), (末, 静)], .6)[:, None] * 分贝(-42)
    # 山风，带一点哨音
    哨 = 双("哨一", 330, 380) * (.5 + .5 * 圆慢("哨慢一", .8))[:, None] * .4 + 双("哨二", 560, 620) * (.5 + .5 * 圆慢("哨慢二", 1.1))[:, None] * .25
    人 += (双("山风", 120, 900, .5) * 阵 + 哨) * 折线([(s10 - 4, 静), (s10, 0), (s11 + 18, 2), (末, 静)], .6)[:, None] * 分贝(-41)
    # 一阵风把人间的声音全带走，停死前收干净
    停, 起 = T.动作["月亮停死"]
    形 = 折线([(s11 - 12, 静), (s11 - 9, -34), (s11 + 6, 0), (停 - 5, -4), (停 - 1, -40), (停, 静), (末, 静)], .7)[:, None]
    高 = 折线([(s11 - 12, 静), (s11 - 9, -30), (s11 + 4, 0), (停 - 8, -10), (停 - 3, -45), (停 - 1, 静), (末, 静)], .7)[:, None]
    风 = (双("带走低", 160, 900, .5) * 形 + 双("带走高", 1100, 5200, .5) * 高 * .55) * 分贝(-25)
    # 低音持续音：从街上开始，一点点变厚，被同一阵风带走
    厚 = np.clip((f - s4) / (s11 - s4), 0, 1); 底线 = np.zeros((N, 2))
    for k, a in ((1, 1.), (1.5, .55), (2, .5), (3, .30), (4, .20), (4.5, .12), (6, .08)):
        for d, p in ((-.11, -.5), (.13, .5)): 底线 += 摆(np.sin(2 * np.pi * (73.4 * k + d * k) * t + k), p) * (a * 厚 ** (.35 + .5 * k))[:, None]
    人 += 底线 * 折线([(s4, -20), (s7, -9), (s10, -2), (s11, 1), (s11 + 6, 1), (末, 静)], 2)[:, None] * 滑((f - s4) / 20)[:, None] * 分贝(-41)
    # 真空：只剩一点点空气，几乎听不见
    天 += 双("真空", 140, 2600, .5) * 折线([(停 - 8, 静), (停, 0), (起, 0), (起 + 20, 静), (末, 静)], .8)[:, None] * 分贝(-69)
    # 镜头后退时太空自己的底子，很轻地涨上来
    退 = T.动作["镜头后退"][0]; 太 = np.zeros((N, 2))
    for k, a in ((1, 1.), (1.5, .6), (2, .5), (3, .25), (4.02, .12)):
        for d, p in ((-.17, -.6), (.2, .6)): 太 += 摆(np.sin(2 * np.pi * (73.4 * k + d) * t + 3 * k), p) * a
    天 += 太 * 折线([(退, 静), (退 + 6, -26), (T.点头["银河"]["f0"], 0), (末, 0)], 2)[:, None] * 分贝(-37)
    return 人 * 让路(), 家 * 让路(), 天, 风


@njit(fastmath=True, cache=True)
def _飞(n, 起, 长, f1, f2, 力, 白, out):
    """一行字飞过去的一声「咻」。从右到左，频率从高到低，来的时候快。"""
    for e in range(len(起)):
        lo = bp = 0.; L = 长[e]
        for j in range(L):
            i = 起[e] + j
            if i >= n: break
            u = j / L; fc = f1[e] * (f2[e] / f1[e]) ** u; g = 2 * np.sin(np.pi * fc / 48000.)
            hp = 白[(i * 7 + e * 9973) % len(白)] - lo - .55 * bp; bp += g * hp; lo += g * bp
            w = np.sin(np.pi * u ** .8) ** 2; s = bp * w * 力[e]; a = (.92 - 1.84 * u + 1) * np.pi / 4
            out[i, 0] += s * np.cos(a); out[i, 1] += s * np.sin(a)


@lru_cache(None)
def 飞字():
    a, b = T.动作["字飞过"]; r = 种("字"); n = 样(b - a); u = np.linspace(0, 1, n)
    密 = 2.5 + 30 * u ** 1.6; i = np.nonzero(r.random(n) < 密 / SR)[0]; m = len(i); 进 = i / n
    长 = (r.uniform(.16, .42, m) * (1.2 - .5 * 进) * SR).astype(np.int64)
    out = np.zeros((n, 2)); f1 = r.uniform(900, 3000, m)          # 是一阵一阵的风，不是砂纸
    _飞(n, i, 长, f1, f1 * r.uniform(.4, .65, m), .25 + r.random(m) ** 2.5, r.standard_normal(1 << 18), out)
    out = 滤(out, 420, 4200); 包 = np.interp(u, [0, .25, .6, .9, 1], [.9, .75, .65, .55, .55])[:, None]
    out *= 包; out *= 分贝(-26.5 - 瞬响(out)[-60:].max())
    return out, 样(a)


# ==================== 回声 ====================
@lru_cache(None)
def 回声(名):
    长, 预, 亮, 层 = {"巷": (.45, .004, 4200, ((.007, .5), (.013, .4), (.021, .3))), "街": (.9, .012, 3600, ((.019, .4), (.034, .3))),
                    "城": (1.9, .030, 2600, ((.075, .35), (.13, .25), (.21, .2))), "谷": (3.0, .050, 1500, ((.17, .4), (.33, .3), (.52, .2))),
                    "宇": (3.4, .025, 2200, ())}[名]
    n = int((长 * 1.15 + 预) * SR); t = np.arange(n) / SR; h = np.zeros((n, 2))
    for c in (0, 1):
        r = 种("回声" + 名 + str(c))
        for lo, hi, 倍 in ((50, 250, 1.), (250, 1000, .9), (1000, 亮, .62)):
            h[:, c] += 噪(r, n, lo, hi, 1) * 10 ** (-3 * t / (长 * 倍)) * (hi - lo) ** .25
        h[:, c] *= 滑(t / .006); h[:, c] = np.roll(h[:, c], int(预 * SR)); h[:int(预 * SR), c] = 0
        for d, g in 层: h[int((d + .003 * c) * SR), c] += g * np.abs(h).max() * 6
    h = 收尾(h, .1); return fft.rfft(h / np.sqrt((h ** 2).sum(0).mean()), N, axis=0)


def _绕(buf, s, x):
    """把 x 放到 buf 的 s 处，超出结尾的绕回开头。整片是个圈。"""
    i = 0
    while i < len(x):
        p = (s + i) % len(buf); k = min(len(x) - i, len(buf) - p); buf[p:p + k] += x[i:i + k]; i += k


# ==================== 合在一起 ====================
@lru_cache(None)
def _所有件():
    _件.clear()
    for f in (做人和狗, 做鸽子, 做路灯, 做车, 做塔吊, 做楼, 做大桥, 做山, 做鸟, 做月亮, 做行星, 做银河, 做收, 做小动静): f()
    return tuple(_件)


def _混层(层, 只要=None, 不要=()):
    干 = np.zeros((N, 2)); 送 = {}
    领 = sorted(T.点头[k]["f0"] for k in ("老王", "路人", "鸽子0", "路灯", "车0", "塔吊", "楼0", "大桥", "山0")) if 层 == "人间" else ()
    for e in _所有件():
        if e["层"] != 层 or e["名"] in 不要 or (只要 and e["名"] not in 只要): continue
        x = e["x"]; f = (e["起"] + np.arange(len(x))) / 每帧; 让 = np.zeros(len(x))
        for f0 in 领:
            if f0 > e["起"] / 每帧 + 1: 让 += 10 * 滑((f - f0 + 8) / 8)           # 下一样要点头了，上一样的尾巴收一收，留出那个停顿
        for 群, 深 in 同伴.items():                                    # 一伙里后一个到底，前面的往下让，一下是一下，不糊
            if e["名"].startswith(群):
                for k in T.点头:
                    if k.startswith(群) and k != e["名"] and T.触底帧(k) > T.触底帧(e["名"]): 让 += 深 * 滑((f - T.触底帧(k) + 2.2) / 2)
        if 层 == "天上":
            for k in (*行星们, "银河"):
                if k in T.点头 and k not in 不要 and T.点头[k]["f0"] > e["起"] / 每帧 + 1: 让 += 3. * 滑((f - T.触底帧(k) + 5) / 5)
            让 = np.minimum(让, 11)
        x = x * 分贝(-让)[:, None]
        _绕(干, e["起"], x)
        for k, g in e["送"].items(): _绕(送.setdefault(k, np.zeros((N, 2))), e["起"], x * g)
    for k, b in 送.items(): 干 += fft.irfft(fft.rfft(b, axis=0) * 回声(k), N, axis=0)
    return 干


def 去直流(x):
    s = signal.butter(2, 19, "high", fs=SR, output="sos"); k = SR * 2       # 前面垫两秒片尾，开头不会抖一下
    return signal.sosfilt(s, np.r_[x[-k:], x], axis=0)[k:]


@lru_cache(None)
def _环境(): return 做环境()


def _压(x, 圈=True):
    """只在快超的地方轻轻按下去。先看 4 倍采样的峰，慢慢降，慢慢回。"""
    c = 分贝(峰值上限); 模 = "wrap" if 圈 else "nearest"
    y = np.abs(signal.resample_poly(np.pad(x, ((64, 64), (0, 0)), mode="wrap" if 圈 else "constant"), 4, 1, axis=0)).max(1)[256:-256]
    p = y[:len(x) * 4].reshape(-1, 4).max(1); g = np.minimum(1, c / np.maximum(p, 1e-9)); w = int(.045 * SR)
    g = minimum_filter1d(g, 2 * w + 1, mode=模); h = np.hanning(2 * w + 1); h /= h.sum()
    g = signal.fftconvolve(np.pad(g, w, mode="wrap" if 圈 else "edge"), h, "valid")
    return x * np.minimum(g, 1)[:, None], 20 * np.log10(np.minimum(g, 1))


def _三层(字=True):
    人环, 家环, 天环, 风 = _环境(); f = np.arange(N) / 每帧; s11 = T.镜头["S11"][0]; 停 = T.动作["月亮停死"][0]; 切 = T.动作["字飞过"][1]
    带走 = (1 - 滑((f - s11 - 1) / (停 - s11 - 6)))[:, None] ** 1.5
    人 = 去直流(_混层("人间") + 人环); 人[:样(停)] *= 带走[:样(停)]; 人[样(停):] = 0
    天 = _混层("天上") + 天环
    if 字: x, s = 飞字(); _绕(天, s, x)
    天 = 去直流(天); 刀 = 样(切); k = int(.006 * SR); 天[刀:] = 0; 天[刀 - k:刀] *= (np.cos(np.linspace(0, np.pi / 2, k)) ** 2)[:, None]
    天[:样(s11)] = 0
    收 = 去直流(_混层("收") + 家环)
    return 人, 天, 收, 风


def build(with_ah=True, 字=True):
    """整片声音。with_ah：True 带合成的「啊」，False 留空，也可以给一个录音文件的路径。"""
    人, 天, 收, 风 = _三层(字); x = 人 + 天 + 收 + 风
    if with_ah:
        if with_ah is True: a = 做啊(); a = np.stack([a, a], 1)
        else: a = 读(with_ah)
        a = a * 分贝(响["啊"] - 瞬响(a).max()) * np.array([1.08, .92])
        b = np.zeros((N, 2)); _绕(b, 样(T.动作["啊"][0]), a)
        x = x + b + fft.irfft(fft.rfft(b * .14, axis=0) * 回声("巷"), N, axis=0)
    return _压(x)[0]


# ==================== 读写 ====================
def 写(p, x):
    """24 位 wav。"""
    d = np.clip(np.round(x * 8388607), -8388608, 8388607).astype("<i4")
    with wave.open(str(p), "wb") as w:
        w.setnchannels(2); w.setsampwidth(3); w.setframerate(SR)
        w.writeframes(d.reshape(-1, 1).view(np.uint8).reshape(-1, 4)[:, :3].tobytes())


def 读(p):
    """读任意录音，转成 48 kHz 双声道，掐掉两头没声音的地方。"""
    import subprocess
    d = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(d, np.float32).reshape(-1, 2).astype(float); 有 = np.nonzero(np.abs(x).max(1) > .03 * np.abs(x).max())[0] if len(x) else []
    if not len(有): raise SystemExit(f"{p} 里没有声音")
    x = x[有[0]:有[-1] + 1]
    if len(x) > 1.6 * SR: raise SystemExit(f"「啊？」录得太长，有 {len(x) / SR:.1f} 秒，一秒左右就够，只留那一声")
    return x


if __name__ == "__main__":
    q = argparse.ArgumentParser(); q.add_argument("放哪"); q.add_argument("--啊"); a = q.parse_args()
    出 = Path(a.放哪); 出.mkdir(parents=True, exist_ok=True)
    for 名, 字 in (("声音_带字", True), ("声音_不带字", False)):
        x = build(a.啊 or True, 字=字); t = 出 / f".{名}.tmp.wav"; 写(t, x); os.replace(t, 出 / f"{名}.wav")      # 写完整了才改成正式的名字
    print(f"声音好了：{len(x) / SR:.3f} 秒，真峰值 {真峰(x):.2f} dBTP")
