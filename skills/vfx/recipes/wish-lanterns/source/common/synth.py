"""用代码合成的声音零件，不用任何外部素材。48000 赫兹，双声道，浮点。
凡是「环」开头的都是首尾相接的一圈，循环段直接能接上。"""
import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt, resample_poly
率 = 48000

def 数(秒): return int(round(秒 * 率))
def 随机(种): return np.random.default_rng(种)
def 滤(x, 低=None, 高=None, 阶=2):
    n = 率 / 2
    if 低 and 高: s = butter(阶, [低 / n, 高 / n], 'band', output='sos')
    elif 低: s = butter(阶, 低 / n, 'high', output='sos')
    else: s = butter(阶, 高 / n, 'low', output='sos')
    return sosfilt(s, x, axis=0)

def 环噪(秒, 形, 种):
    """首尾相接的有色噪声。形(频率)给出每个频率的响度。"""
    n = 数(秒); f = np.fft.rfftfreq(n, 1 / 率); r = 随机(种)
    出 = []
    for _ in range(2):
        S = 形(f) * np.exp(2j * np.pi * r.random(len(f))); S[0] = 0
        x = np.fft.irfft(S, n); 出.append(x / (x.std() + 1e-12))
    return np.stack(出, 1)

def 环起伏(秒, 低, 高, 种, 几阶=5):
    """首尾相接的慢起伏，在 低 和 高 之间。"""
    t = np.arange(数(秒)) / 数(秒); r = 随机(种); x = 0
    for k in range(1, 几阶 + 1): x = x + np.sin(2 * np.pi * (k * t + r.random())) / k ** .7
    x = (x - x.min()) / (x.max() - x.min()); return 低 + (高 - 低) * x

def 环风(秒, 种, 沉=1.0):
    """雪夜山谷的风：低沉的一层，加一层在山口呜呜响的窄带。"""
    低层 = 环噪(秒, lambda f: 1 / (1 + (f / 140) ** 2) * (f > 28), 种)
    呜 = 0
    for i, (c, b, g) in enumerate([(310, 60, .5), (520, 90, .3), (840, 160, .16)]):
        呜 = 呜 + g * 环噪(秒, lambda f: np.exp(-((f - c) / b) ** 2), 种 + 10 + i) * 环起伏(秒, .05, 1, 种 + 20 + i)[:, None]
    气 = 环噪(秒, lambda f: np.exp(-((np.log(np.maximum(f, 1)) - np.log(2600)) / .8) ** 2), 种 + 3)
    return (低层 * 环起伏(秒, .55, 1, 种 + 5)[:, None] * 沉 + 呜 + .05 * 气 * 环起伏(秒, .3, 1, 种 + 6)[:, None]) * .1

def 环火苗(秒, 种, 每秒噼啪=2.2):
    """纸灯里的小火：很轻的扑扑声，偶尔一粒噼啪。"""
    n = 数(秒); r = 随机(种)
    扑 = 环噪(秒, lambda f: (f > 60) / (1 + (f / 420) ** 1.6), 种 + 1)
    抖 = 环噪(秒, lambda f: (f > 5) & (f < 17), 种 + 2)[:, :1]
    x = 扑 * (.45 + .55 * np.clip(.5 + .4 * 抖, 0, 1.4)) * .02
    for _ in range(int(秒 * 每秒噼啪)):
        p = r.integers(n); m = 数(r.uniform(.002, .009)); e = np.exp(-np.arange(m * 4) / m)
        c = r.standard_normal(m * 4) * e; c = 滤(c, r.uniform(900, 2200), r.uniform(4000, 9000))
        g = r.uniform(.01, .05) * r.random(); pan = r.uniform(.35, .65)
        i = (p + np.arange(m * 4)) % n; x[i, 0] += c * g * (1 - pan) * 2; x[i, 1] += c * g * pan * 2
    return x

def 环铺底(秒, 音, 种):
    """很轻的长音。频率落在能整圈接上的格子上，听不出偏差。"""
    n = 数(秒); t = np.arange(n) / 率; x = np.zeros((n, 2)); r = 随机(种)
    for f, g in 音:
        for d in (-.0018, 0, .0021):
            for 倍, 弱 in ((1, 1), (2, .22), (3, .06)):
                q = max(1, round(f * 倍 * (1 + d) * 秒)) / 秒; a = 2 * np.pi * r.random(2)
                呼 = 1 + .25 * np.sin(2 * np.pi * (t / 秒 * r.integers(1, 3) + r.random()))
                x += g * 弱 * np.stack([np.sin(2 * np.pi * q * t + a[0]), np.sin(2 * np.pi * q * t + a[1])], 1) * 呼[:, None]
    return x / (len(音) * 3)

def 划火柴(种=7, 擦=.24):
    """擦过火柴盒的沙沙颗粒，接一下呼的爆燃，再落成小火苗。返回（声音，点着那一刻的秒数）。"""
    r = 随机(种); n = 数(1.9); t = np.arange(n) / 率; x = np.zeros((n, 2))
    m = 数(擦); e = (np.linspace(.35, 1, m) ** 1.5) * np.minimum(1, np.arange(m) / 数(.006))
    粒 = np.repeat(r.random(m // 40 + 1) ** 2.2, 40)[:m]
    沙 = 滤(r.standard_normal((m, 2)), 1700, 9500) * (粒 * e)[:, None]
    木 = 滤(r.standard_normal((m, 2)), 350, 1100) * (粒 * e)[:, None]
    x[:m] += .55 * 沙 + .35 * 木
    k = 数(擦 * .86); u = np.arange(n - k) / 率
    起 = 1 - np.exp(-u / .012)
    白 = r.standard_normal((n - k, 2))
    嘶 = 滤(白, 2400, 11000) * (起 * (.62 * np.exp(-u / .09) + .16 * np.exp(-u / .42)))[:, None]
    呼 = 滤(白, 160, 900) * (起 * (1.25 * np.exp(-u / .13) + .3 * np.exp(-u / .5)))[:, None]
    沉 = np.sin(2 * np.pi * np.cumsum(62 + 70 * np.exp(-u / .05)) / 率) * np.exp(-u / .14) * .5 * 起
    x[k:] += .6 * 嘶 + .8 * 呼 + 沉[:, None]
    for _ in range(26):
        p = k + 数(abs(r.normal(0, .22))); m = 数(r.uniform(.001, .005)); L = min(m * 5, n - p)
        if L <= 0: continue
        c = r.standard_normal(L) * np.exp(-np.arange(L) / m); pan = r.uniform(.3, .7); g = r.uniform(.1, .5)
        x[p:p + L, 0] += c * g * (1 - pan); x[p:p + L, 1] += c * g * pan
    return x * .5, 擦 * .86

def 火接上(种=9):
    """火舔到灯芯，纸灯里鼓起一口热气。"""
    r = 随机(种); n = 数(1.6); t = np.arange(n) / 率
    包 = np.exp(-((t - .28) / .16) ** 2) + .35 * np.exp(-((t - .62) / .3) ** 2)
    x = 滤(r.standard_normal((n, 2)), 70, 460) * 包[:, None] * .9
    x += (np.sin(2 * np.pi * np.cumsum(48 + 26 * t) / 率) * np.exp(-((t - .3) / .15) ** 2) * .3)[:, None]
    return x * .4

def 纸响(种=11, 秒=.8):
    """薄纸被热气撑开、手松开时的窸窣。"""
    r = 随机(种); n = 数(秒); x = np.zeros((n, 2)); 包 = np.sin(np.pi * np.arange(n) / n) ** 1.3
    for _ in range(int(150 * 秒)):
        p = r.integers(n); m = 数(r.uniform(.001, .006)); L = min(m * 4, n - p)
        c = r.standard_normal(L) * np.exp(-np.arange(L) / m) * r.random() ** 3; pan = r.uniform(.3, .7)
        x[p:p + L, 0] += c * (1 - pan); x[p:p + L, 1] += c * pan
    return 滤(x, 900, 6500) * 包[:, None] * .3

def 升起(秒, 种=13):
    """灯离手，空气往上走的一口长气。"""
    r = 随机(种); n = 数(秒); t = np.arange(n) / n; w = r.standard_normal((n, 2)); x = np.zeros((n, 2))
    for i, c in enumerate(np.linspace(260, 1300, 7)):
        x += 滤(w, c * .75, c * 1.33) * np.exp(-((t - .12 - .11 * i) / .13) ** 2)[:, None] / (1 + .25 * i)
    return x * np.sin(np.pi * np.clip(t, 0, 1)) [:, None] ** .7 * .16

def 铃(f, 秒=4.5, 亮=.5):
    """一声远远的玻璃铃。"""
    n = 数(秒); t = np.arange(n) / 率; x = np.zeros((n, 2))
    for 倍, g, d in ((1, 1, 1.5), (2.001, .35 * 亮, .9), (2.76, .22 * 亮, .55), (5.4, .1 * 亮, .22)):
        x[:, 0] += g * np.sin(2 * np.pi * f * 倍 * t) * np.exp(-t / d)
        x[:, 1] += g * np.sin(2 * np.pi * f * 倍 * 1.0007 * t + .4) * np.exp(-t / d)
    return x * np.minimum(1, t / .006)[:, None] * .12

def 山谷回响(秒=3.2, 种=17, 暗=3200):
    r = 随机(种); n = 数(秒); t = np.arange(n) / 率
    h = 滤(r.standard_normal((n, 2)), 180, 暗) * np.exp(-t / (秒 * .24))[:, None] * np.minimum(1, t / .03)[:, None]
    return h / np.sqrt((h ** 2).sum(0))

def 混响(x, h, 湿, 环=False):
    n = len(x) if 环 else len(x) + len(h); m = np.zeros((n, 2))
    if 环 and len(h) > n:
        g = np.zeros((n, 2))
        for i in range(0, len(h), n): g[:len(h[i:i + n])] += h[i:i + n]
        h = g
    m = np.fft.irfft(np.fft.rfft(x, n, axis=0) * np.fft.rfft(h, n, axis=0), n, axis=0)[:len(x)]
    return x + 湿 * m

def 放(轨, x, 秒, 量=1.0):
    i = 数(秒); a = max(0, -i); L = min(len(x) - a, len(轨) - max(i, 0))
    if L > 0: 轨[max(i, 0):max(i, 0) + L] += x[a:a + L] * 量

def 真峰(x): return np.abs(resample_poly(x, 4, 1, axis=0)).max()
def 存(路, x):
    from scipy.io import wavfile
    wavfile.write(路, 率, np.round(np.clip(x, -1, 1) * 8388607).astype(np.int32) << 8)
