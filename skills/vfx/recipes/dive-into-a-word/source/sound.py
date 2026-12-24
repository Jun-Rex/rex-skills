#!/usr/bin/env python3
"""钻进一个字：全部音效由代码合成，不用任何外部素材。
用法：python3 sound.py 输出目录 [字]
写出 全片.wav（20.000 秒）和 循环_1屏幕.wav … 循环_6拼回来.wav（各 4.000 秒）。
所有东西都在环形缓冲里合成：噪声、纯音、颗粒、混响的尾巴都绕回开头，所以首尾天然接得上。
随机数固定，每次跑出来一模一样。
"""
import os, sys, json
import numpy as np
from scipy.io import wavfile
from scipy.ndimage import minimum_filter1d, uniform_filter1d

SR, FPS = 48000, 24
SPF = SR // FPS                 # 每帧 2000 个采样
FRAMES = 480
N = FRAMES * SPF
LOOP = 96 * SPF
TARGET_LUFS, CEIL_DB = -18.0, -2.0
BITS = "111001001011110110100000"   # U+4F60 的 UTF-8：E4 BD A0
if len(sys.argv) > 2:               # 可选：换字
    BITS = "".join(f"{b:08b}" for b in sys.argv[2].encode("utf-8"))

db = lambda x: 10 ** (x / 20)

# ---------- 环形工具 ----------
def tl(L): return np.arange(L) / SR
def q(f, L): return max(1, round(f * L / SR)) * SR / L          # 频率取整到一圈整数个周期
def lfo(L, hz, ph=0.0): return np.sin(2 * np.pi * (q(hz, L) * tl(L) + ph))
def shape_noise(rng, L, fn, ch=2):
    f = np.fft.rfftfreq(L, 1 / SR)
    out = []
    for _ in range(ch):
        s = (rng.standard_normal(len(f)) + 1j * rng.standard_normal(len(f))) * fn(f)
        s[0] = 0
        x = np.fft.irfft(s, L)
        out.append(x / (np.sqrt(np.mean(x * x)) + 1e-12))
    return np.array(out)
def bp(f, c, w): return np.exp(-(np.log((f + 1e-3) / c) / w) ** 2)
def filt(x, fn):
    L = x.shape[-1]
    return np.fft.irfft(np.fft.rfft(x) * fn(np.fft.rfftfreq(L, 1 / SR)), L)
lp = lambda c, n=4: (lambda f: 1 / np.sqrt(1 + (f / c) ** (2 * n)))
hp = lambda c, n=4: (lambda f: 1 / np.sqrt(1 + (c / (f + 1e-6)) ** (2 * n)))
def pan(p):                       # -1 左 … 1 右，等功率
    a = (np.clip(p, -1, 1) + 1) * np.pi / 4
    return np.array([np.cos(a), np.sin(a)]) * 1.2
def put(buf, i, g):               # 绕圈叠加；g 是 (2, n)
    L = buf.shape[1]; i = int(i) % L; n = g.shape[1]
    if n > L: raise ValueError("grain too long")
    k = min(n, L - i)
    buf[:, i:i + k] += g[:, :k]
    if k < n: buf[:, :n - k] += g[:, k:]
def reverb(x, rt, bright, seed, pre=0.012):
    L = x.shape[1]; rng = np.random.default_rng(seed)
    n = int(min(rt * 1.6, 7.0) * SR); t = np.arange(n) / SR
    ir = np.zeros((2, L))
    for c, r in ((140, 1.25), (500, 1.1), (1800, .85), (5200, .5 * bright), (10000, .28 * bright)):
        nz = shape_noise(rng, n, lambda f: bp(f, c, .8))
        g = nz * np.exp(-6.9 * t / (rt * r)) * (1 - np.exp(-t / .006)) * (bright if c > 3000 else 1)
        put_wrap(ir, int(pre * SR), g)
    ir /= np.sqrt(np.sum(ir ** 2, axis=1, keepdims=True))
    cross = np.array([x[0] * .8 + x[1] * .35, x[1] * .8 + x[0] * .35])
    return np.fft.irfft(np.fft.rfft(cross) * np.fft.rfft(ir), L)
def put_wrap(buf, i, g):
    L = buf.shape[1]
    for s in range(0, g.shape[1], L): put(buf, i + s, g[:, s:s + L])
def kw(x):                        # K 计权（频域近似：高架 +4 dB 与 38 Hz 高通）
    def h(f):
        r = (f / 1500.) ** 2
        return np.sqrt((1 + r * r * 10 ** .4) / (1 + r * r)) / (1 + (38. / (f + 1e-6)) ** 2)
    return filt(x, h)
def lufs(x, seg=None):
    y = kw(x)
    if seg is not None: return -.691 + 10 * np.log10(np.mean(y[:, seg] ** 2, axis=1).sum() + 1e-12)
    e = (y ** 2).sum(0); w = int(.4 * SR); st = int(.1 * SR)
    c = np.concatenate([[0], np.cumsum(np.concatenate([e, e[:w]]))])
    b = np.array([(c[i + w] - c[i]) / w for i in range(0, x.shape[1], st)])
    l = lambda v: -.691 + 10 * np.log10(v + 1e-15)
    b = b[l(b) > -70]; b = b[l(b) > l(b.mean()) - 10]
    return l(b.mean())
def curve(pts):                   # [(帧, 值)…] 在 480 帧的圈上做平滑插值
    p = np.array(sorted(pts), float); f = np.arange(N) / SPF
    x, y = p[:, 0], p[:, 1]
    x = np.concatenate([[x[-1] - FRAMES], x, [x[0] + FRAMES]]); y = np.concatenate([[y[-1]], y, [y[0]]])
    k = np.clip(np.searchsorted(x, f, side="right") - 1, 0, len(x) - 2)
    u = (f - x[k]) / np.maximum(x[k + 1] - x[k], 1e-9)
    return y[k] + (y[k + 1] - y[k]) * (.5 - .5 * np.cos(np.pi * np.clip(u, 0, 1)))

# ---------- 颗粒 ----------
def modal(rng, freqs, decays, amps, n, att=.0006):
    t = np.arange(n) / SR; x = np.zeros(n)
    for f, d, a in zip(freqs, decays, amps):
        x += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-t / d)
    x *= 1 - np.exp(-t / att)
    x *= np.clip((n - np.arange(n)) / (.15 * n), 0, 1)
    return x / (np.abs(x).max() + 1e-9)
def glass_bank(rng, k=48):
    out = []
    for _ in range(k):
        f0 = np.exp(rng.uniform(np.log(1500), np.log(5200)))
        r = np.array([1, 2.32, 3.1, 4.25]) * rng.uniform(.97, 1.03, 4)
        fs = np.minimum(f0 * r, 17000)
        out.append(modal(rng, fs, rng.uniform(.012, .05) / np.sqrt(r), [1, .6, .35, .2], int(.16 * SR)))
    return out
def clack_bank(rng, heavy, k=16):
    out = []; n = int(.14 * SR); t = np.arange(n) / SR
    for _ in range(k):
        s = rng.uniform(.94, 1.06)
        fs = np.array([165, 420, 1150, 2300, 3900]) * s * (1 if heavy else 1.5)
        x = modal(rng, fs, [.035, .016, .010, .006, .004], [1.0 if heavy else .3, .7, .8, .55, .35], n, .0004)
        nz = shape_noise(rng, n, lambda f: bp(f, 3200, .7), 1)[0] * np.exp(-t / .0025) * (1 - np.exp(-t / .0003))
        y = x + .35 * nz
        d = int(rng.uniform(.016, .022) * SR)          # 第二下更轻，像机械到位
        y[d:] += .4 * (x + .3 * nz)[:-d]
        out.append(y / np.abs(y).max())
    return out
def events(L, win, rate, rng, grid=False):
    a, b = (0, L) if win is None else (win[0] * SPF, win[1] * SPF)
    n = max(1, round(rate * (b - a) / SR))
    return a + (np.arange(n) * (b - a) / n if grid else np.sort(rng.uniform(0, b - a, n)))

# ---------- 六站加塑封层的底子：同一个函数既给全片也给循环 ----------
def tick(rng):
    return modal(rng, [620, 1480, 2750], [.010, .006, .003], [1, .6, .25], int(.06 * SR), .0008)

def s_screen(L, win=None):
    rng = np.random.default_rng(11); x = np.zeros((2, L))
    x += .9 * shape_noise(rng, L, lambda f: (f > 25) / (1 + (f / 130) ** 1.25)) * (1 + .12 * lfo(L, .25))
    x += .10 * shape_noise(rng, L, lambda f: bp(f, 5200, .7))
    for k, a in ((1, .30), (2, .34), (3, .12), (4, .17), (6, .10), (8, .06), (12, .035)):
        for c in (0, 1): x[c] += a * np.sin(2 * np.pi * (q(100 * k, L) * tl(L) + rng.random())) * (1 + .15 * lfo(L, .5, rng.random()))
    x += .35 * reverb(x * .3, 1.2, .6, 12)
    for fr in range(0, L // SPF, 24):
        g = tick(rng); put(x, fr * SPF, np.outer(pan(.12), g) * 5.0)
    return x

def s_pixel(L, win=None):
    rng = np.random.default_rng(21); t = tl(L); x = np.zeros((2, L))
    for f0, side in ((311, -.75), (437, 0.05), (587, .75)):              # 三组灯各占一边
        for r, a in ((1, .5), (2.76, .42), (5.40, .26), (8.93, .13)):
            for d in (-.9, 0, 1.15):
                f = q(f0 * r + d * (1 + r * .35), L); am = .62 + .38 * lfo(L, rng.choice([.25, .5, .75, 1.0]), rng.random())
                x += np.outer(pan(side + rng.uniform(-.25, .25)), np.ones(1)) * (a * np.sin(2 * np.pi * (f * t + rng.random())) * am)
    bz = np.zeros((2, L)); f0 = q(120, L)                                 # 感电
    for k in range(1, 46):
        for c in (0, 1): bz[c] += k ** -.55 * np.sin(2 * np.pi * (f0 * k * t + rng.random()))
    fl = shape_noise(rng, L, lambda f: (f < 14) * 1.0)
    bz = filt(bz, lambda f: bp(f, 1900, 1.0) + .5 * bp(f, 240, .5)) * np.clip(.55 + .45 * fl, .08, 2)
    x += .42 * bz
    sp = shape_noise(rng, L, lambda f: bp(f, 8200, .45)) * np.clip(shape_noise(rng, L, lambda f: (f < 30) * 1.0) - .5, 0, 3) ** 1.5
    x += .30 * sp
    low = np.sin(2 * np.pi * q(55, L) * t) + .6 * np.sin(2 * np.pi * q(82.5, L) * t + 1)
    x += .8 * low * (1 + .25 * lfo(L, .5))
    return x + .55 * reverb(x, 2.2, 1.0, 22)

def passby(rng, dur, f0, side, w):
    n = int(dur * SR); t = (np.arange(n) - n * .55) / SR
    r = 1 - .28 * np.tanh(t / w); ph = 2 * np.pi * np.cumsum(f0 * r) / SR
    tone = np.sin(ph) + .5 * np.sin(2.01 * ph) + .25 * np.sin(3.98 * ph)
    lo = shape_noise(rng, n, lambda f: bp(f, 700, .7), 1)[0]; hi = shape_noise(rng, n, lambda f: bp(f, 3600, .7), 1)[0]
    near = 1 / (1 + (t / w) ** 2)
    x = (.35 * tone + .55 * lo + .8 * hi * near) * near * np.hanning(n) ** .5
    a = (np.clip(side * (.15 + .85 * (.5 + .5 * np.tanh(t / w))), -1, 1) + 1) * np.pi / 4
    return np.array([np.cos(a), np.sin(a)]) * x

def s_line(L, win=None):
    rng = np.random.default_rng(31); t = tl(L); x = np.zeros((2, L))
    for k, a in ((1, 1.0), (2, .95), (3, .5), (4, .42), (5, .22), (6, .24), (8, .14), (10, .09), (14, .05)):
        for c in (0, 1): x[c] += a * np.sin(2 * np.pi * (q(50 * k, L) * t + (.13 * c if k > 1 else 0) + k * .21)) * (1 + .2 * lfo(L, .25 * (1 + k % 3), .3 * c))
    x = np.tanh(x * .7) * 1.1
    x += .35 * shape_noise(rng, L, lambda f: bp(f, 320, .9)) * (1 + .3 * lfo(L, .5))
    p = np.zeros((2, L))
    for j, i in enumerate(events(L, win, 5.0, rng, True)):
        far = rng.random() < .4
        g = passby(rng, rng.uniform(.45, .8), rng.uniform(170, 520), (-1) ** j * rng.uniform(.6, 1), .035 if not far else .09)
        put(p, i + rng.uniform(-.03, .03) * SR, g * (.55 if far else 1.35))
    return x + 1.3 * p + .55 * reverb(p + .15 * x, 2.0, .8, 32)

def s_glass(L, win=None):
    rng = np.random.default_rng(41); x = np.zeros((2, L)); bank = glass_bank(rng)
    for i in events(L, win, 420, rng):
        d = rng.random() ** 2                       # 近的少、远的多
        put(x, i, np.outer(pan(rng.uniform(-1, 1)), bank[rng.integers(len(bank))]) * (.12 + .9 * d ** 2))
    x += .25 * shape_noise(rng, L, lambda f: bp(f, 190, .7))
    return x + .5 * reverb(x, 1.1, 1.0, 42)

def s_chip(L, win=None):
    rng = np.random.default_rng(51); t = tl(L); x = np.zeros((2, L))
    for f, a in ((41, .8), (61.7, .75), (97.3, .55), (146, .36), (223, .3), (341, .2), (517, .13), (803, .07)):
        for c in (0, 1):
            for d in (-.4, .45): x[c] += .6 * a * np.sin(2 * np.pi * (q(f + d, L) * t + rng.random())) * (1 + .4 * lfo(L, rng.choice([.25, .5, .75]), rng.random()))
    x += .3 * shape_noise(rng, L, lambda f: bp(f, 260, .8))
    near, far = np.zeros((2, L)), np.zeros((2, L)); n = int(.09 * SR); tt = np.arange(n) / SR
    for i in events(L, win, 6.5, rng):               # 一串一串的信号，串内等距，边走边换边
        dist = rng.random(); f = rng.choice([740, 1130, 1690, 2410, 3370, 4550]) * rng.uniform(.97, 1.03)
        m = rng.integers(3, 9); step = rng.choice([1500, 2000, 3000]); p0, p1 = rng.uniform(-1, 1, 2)
        g = np.sin(2 * np.pi * f * tt + 2.2 * np.exp(-tt / .008) * np.sin(2 * np.pi * f * 1.41 * tt)) * np.exp(-tt / rng.uniform(.006, .022)) * (1 - np.exp(-tt / .0006)) * np.clip((n - np.arange(n)) / 600, 0, 1)
        for j in range(m):
            v = (.7 + .3 * (j % 2 == 0))
            put(near if dist < .4 else far, i + j * step, np.outer(pan(p0 + (p1 - p0) * j / m), g) * v * (.8 if dist < .4 else .5))
    for i in events(L, win, 1.5, rng, True):         # 远处金属梁的闷响
        f = rng.uniform(130, 260)
        g = modal(rng, f * np.array([1, 2.76, 5.4, 8.9]), [.5, .3, .16, .08], [.5, .5, .35, .2], int(1.3 * SR), .004)
        put(far, i, np.outer(pan(rng.uniform(-.9, .9)), g) * .3)
    return .62 * x + 3.0 * near + .9 * far + 1.9 * reverb(.6 * near + far + .04 * x, 4.2, .9, 52, .03)

def s_switch(L, win=None, ramp=False):
    rng = np.random.default_rng(61); x = np.zeros((2, L)); hv, lt = clack_bank(rng, True), clack_bank(rng, False)
    a = 0 if win is None else win[0]; nfr = L // SPF if win is None else win[1] - win[0]
    for s in range(nfr // 4):                         # 每 4 帧一位，24 位正好 96 帧；1 重 0 轻
        b = BITS[s % len(BITS)] == "1"; p = -.7 + 1.4 * ((s % 24) / 23)
        put(x, (a + 4 * s) * SPF, np.outer(pan(p), (hv if b else lt)[s % 16]) * (1.15 if b else .5))
    fr = 0.0
    while fr < nfr - 1e-6:                            # 细密阵列：整齐的格子，全片里由疏到密
        u = fr / nfr; step = .5 if not ramp else (2.0 if u < .2 else 1.0 if u < .4 else .5 if u < .75 else .25)
        for row in range(3):
            jit = rng.normal(0, .0012) * SR + row * 260
            put(x, (a + fr) * SPF + jit, np.outer(pan(np.sin(fr * .9 + row * 2.1) * .95), lt[rng.integers(16)]) * rng.uniform(.10, .24) / (1 + row * .4))
        fr += step
    t = tl(L)
    x += .10 * np.sin(2 * np.pi * q(48, L) * t) * (1 + .3 * lfo(L, .5)) + .07 * shape_noise(rng, L, lambda f: bp(f, 160, .7))
    return x + .5 * reverb(x, 1.5, .8, 62)

def s_sea(L, win=None):
    rng = np.random.default_rng(71); x = np.zeros((2, L))
    sw = np.array([(.55 + .45 * lfo(L, .25, .1 + .22 * c)) * (.8 + .2 * lfo(L, .75, .4 * c)) for c in (0, 1)])
    x += 1.5 * shape_noise(rng, L, lambda f: (f > 24) * (bp(f, 62, .75) + .35 * bp(f, 180, .6))) * sw
    x += .55 * shape_noise(rng, L, lambda f: bp(f, 700, .9)) * sw ** 2
    x += .16 * shape_noise(rng, L, lambda f: bp(f, 5200, .7)) * sw[::-1] ** 3
    n = int(.022 * SR); tt = np.arange(n) / SR; bank = []
    for _ in range(60):                               # 数字翻动：很短的纸片声
        c = np.exp(rng.uniform(np.log(1800), np.log(6500)))
        g = shape_noise(rng, n, lambda f: bp(f, c, .35), 1)[0] * np.exp(-tt / rng.uniform(.002, .006)) * (1 - np.exp(-tt / .0006)) * np.clip((n - np.arange(n)) / 200, 0, 1)
        bank.append(g / np.abs(g).max())
    s = np.zeros((2, L))
    for i in events(L, win, 520, rng):
        v = sw[0, int(i) % L]; p = np.clip(rng.normal(np.sin(2 * np.pi * i / LOOP) * .5, .5), -1, 1)
        put(s, i, np.outer(pan(p), bank[rng.integers(60)]) * (.15 + .7 * rng.random() ** 3) * (.45 + .75 * v))
    return .8 * x + 1.7 * s + .5 * reverb(.4 * x + 1.4 * s, 3.0, .8, 72)

def s_back(L, win=None):
    """拼回来：颗粒从散到齐、从两边往中间收，越来越安静。循环里是已经收齐的样子。"""
    rng = np.random.default_rng(81); x = np.zeros((2, L)); t = tl(L); lt = clack_bank(rng, False); gb = glass_bank(rng)
    a, b = (0, L // SPF) if win is None else win
    for fr in np.arange(a, b, 1.0):
        u = 1.0 if win is None else float(np.clip((fr - 388) / 38, 0, 1))
        for r in range(int(round(2 + 9 * (1 - u)))):
            grid = round(fr / 4) * 4 if u >= .98 else fr
            if u >= .98 and (fr % 4 != 0 or r > 1): continue
            i = (grid + (1 - u) * rng.uniform(-1, 1)) * SPF + r * 90
            g = lt[rng.integers(16)] if r % 2 == 0 else gb[rng.integers(48)][:int(.14 * SR)]
            put(x, i, np.outer(pan(rng.uniform(-1, 1) * (.18 + .8 * (1 - u))), g) * (.75 + .1 * (1 - u)) * (1 if r % 2 == 0 else .4))
    dr = sum(k_a * np.sin(2 * np.pi * (q(f, L) * t + k_a)) for f, k_a in ((50, .5), (100, .42), (150, .15), (200, .2), (300, .1)))
    x += .33 * dr * (1 + .1 * lfo(L, .5)) + .3 * shape_noise(rng, L, lambda f: bp(f, 150, .9)) * (1 + .3 * lfo(L, .25))
    x += .05 * shape_noise(rng, L, lambda f: bp(f, 3400, .8)) * (1 + .4 * lfo(L, .25, .3))
    return x + .6 * reverb(x, 2.4, .7, 82)

LEVEL = dict(screen=-30, pixel=-20.5, line=-19, glass=-18, chip=-18.5, switch=-13.5, sea=-17.5, back=-24)
def bed(name, fn, L, win=None, ref=None, **k):
    x = fn(L, win, **k)
    seg = None if ref is None else slice(ref[0] * SPF, ref[1] * SPF)
    return x * db(LEVEL[name] - lufs(x, seg if seg is not None else slice(None)))

# ---------- 全片的冲刺、下潜和门 ----------
def film():
    mix = np.zeros((2, N)); rng = np.random.default_rng(99); f = np.arange(N) / SPF
    E = dict(
        screen=[(0, 1), (30, 1), (56, .8), (64, 0), (440, 0), (470, .9)],
        pixel=[(40, 0), (62, 1), (98, 1), (108, 1.1), (118, .5), (136, 0)],
        line=[(106, 0), (117, .95), (134, 1.15), (160, 1), (196, 1), (212, .8), (218, 0)],
        glass=[(212, 0), (217, 1.15), (236, 1), (246, 0)],
        chip=[(232, 0), (242, 1), (286, 1), (300, .75), (310, .15), (322, 0)],
        switch=[(284, 0), (292, .75), (306, 1), (332, 1), (339, 1.05), (346, 0)],
        sea=[(334, 0), (343, 1.05), (388, 1), (408, .7), (430, .12), (446, 0)],
        back=[(386, 0), (398, 1.3), (420, 1.1), (430, 1), (446, .95), (468, .18), (478, 0)])
    B = [("screen", s_screen, None, (0, 24), {}), ("pixel", s_pixel, None, (62, 98), {}),
         ("line", s_line, (104, 222), (160, 196), {}), ("glass", s_glass, (212, 246), (218, 236), {}),
         ("chip", s_chip, (228, 316), (250, 286), {}), ("switch", s_switch, (286, 346), (306, 332), dict(ramp=True)),
         ("sea", s_sea, (332, 448), (352, 388), {}), ("back", s_back, (388, 476), (426, 446), {})]
    for name, fn, win, ref, k in B: mix += bed(name, fn, N, win, ref, **k) * curve(E[name])

    # 呼啸：一排固定频带的噪声，亮度沿时间扫，等于会动的滤波器
    cs = np.geomspace(70, 11000, 15); bands = [shape_noise(rng, N, lambda q_: bp(q_, c, .26)) for c in cs]
    wh = np.zeros((2, N))
    #      起   到   收   低频  高频   强度  左右走向
    for a, p, z, f0, f1, g, s in ((30, 61, 66, 130, 3800, 1.0, .5), (97, 107, 118, 220, 5200, .75, -.6), (116, 133, 138, 260, 3200, .85, .6),
            (138, 151, 172, 900, 260, .75, -.7), (195, 215, 219, 140, 4200, 1.1, .4), (217, 238, 243, 300, 6000, .55, -.5),
            (284, 304, 311, 160, 3000, 1.1, .7), (330, 340, 346, 240, 6500, 1.15, -.4), (386, 404, 424, 4200, 260, .75, .6), (444, 454, 474, 1500, 200, .20, -.3)):
        up = np.clip((f - a) / (p - a), 0, 1); dn = np.clip((z - f) / (z - p), 0, 1)
        env = np.where(f <= p, up ** 2.6, dn ** 1.7) * g
        fc = np.exp(np.log(f0) + (np.log(f1) - np.log(f0)) * np.clip((f - a) / (p - a), 0, 1.0) ** 1.3)
        on = env > 0; pn = s * np.sin(np.pi * np.clip((f - a) / (z - a), 0, 1) * 1.6)
        lr = np.array([1 - .55 * pn, 1 + .55 * pn])
        fl = 1 + .22 * np.sin(2 * np.pi * np.cumsum(5 + 16 * up) / SR)   # 越来越快的抖动，像贴着东西飞
        for c, b in zip(cs, bands):
            wgt = np.exp(-(np.log(c / fc[on]) / .75) ** 2) * (c / 500) ** -.18
            wh[:, on] += b[:, on] * wgt * env[on] * lr[:, on] * fl[on]
    mix += .115 * wh + .055 * reverb(wh, 2.4, .8, 101)

    # 下潜：低音一路往下滑，叠一点泛音，小喇叭也听得出
    dv = np.zeros(N)
    for a, z, f0, f1, g in ((36, 64, 118, 36, .8), (98, 118, 105, 42, .6), (122, 140, 100, 38, .6), (196, 218, 125, 33, .95),
                            (286, 310, 130, 32, 1.0), (331, 343, 120, 36, .8), (388, 422, 38, 84, .55), (446, 472, 80, 42, .10)):
        i0, i1 = a * SPF, z * SPF; u = np.arange(i1 - i0) / (i1 - i0)
        ph = 2 * np.pi * np.cumsum(f0 * (f1 / f0) ** u) / SR
        dv[i0:i1] += np.tanh(1.8 * np.sin(ph)) * np.sin(np.pi * u ** 1.4) ** 1.3 * g
    dv = filt(dv, lp(420, 2)); mix += .135 * dv

    # 门：厚重的低频一击，每道门材质不同
    im = np.zeros((2, N)); deb = np.zeros((2, N)); gb = glass_bank(rng)
    for fr, g, kind in ((62, .75, "glass"), (107, .7, "glass"), (134, .9, "board"), (216, 1.15, "metal"), (240, .7, "metal"),
                        (306, .95, "metal"), (337, 1.15, "air"), (388, .5, "air"), (446, .20, "soft")):
        n = int(1.5 * SR); t = np.arange(n) / SR
        fq = 36 + 80 * np.exp(-t / .055); ph = 2 * np.pi * np.cumsum(fq) / SR
        x = np.tanh(2.2 * np.sin(ph) * np.exp(-t / .36)) * (1 - np.exp(-t / .004)) * np.clip((n - np.arange(n)) / 9000, 0, 1)
        th = shape_noise(rng, n, lambda q_: bp(q_, 170, .8)) * np.exp(-t / .07) * (1 - np.exp(-t / .003)) * .5
        put(im, fr * SPF, (x + th) * g)
        if kind == "metal":
            m = modal(rng, [171, 263, 447, 722, 1180, 1790], [.7, .6, .4, .28, .17, .1], [.8, .7, .55, .4, .25, .14], n, .003)
            put(deb, fr * SPF, np.array([m, np.roll(m, 37)]) * .5 * g)
        if kind == "glass":
            for _ in range(46): put(deb, (fr + rng.exponential(3.5)) * SPF, np.outer(pan(rng.uniform(-1, 1)), gb[rng.integers(48)]) * rng.uniform(.03, .2) * g)
    mix += .36 * filt(im, lp(900, 1)) + .16 * deb + .30 * reverb(im * .5 + deb * .4, 2.8, .7, 103)
    return mix

# ---------- 出片 ----------
def up4(x):                       # 环形 4 倍过采样
    L = x.shape[1]; S = np.fft.rfft(x); P = np.zeros((2, 2 * L + 1), complex); P[:, :S.shape[1]] = S
    return np.fft.irfft(P, 4 * L) * 4
def tp(x): return 20 * np.log10(np.abs(up4(x)).max() + 1e-12)
def limit(x):
    c = db(CEIL_DB)
    for _ in range(3):
        pk = np.abs(up4(x)).max(0).reshape(-1, 4).max(1); w = int(.006 * SR)
        pk = np.maximum(pk, np.roll(pk, -1))
        g = uniform_filter1d(minimum_filter1d(np.minimum(1, c / (pk + 1e-9)), 2 * w + 1, mode="wrap"), w, mode="wrap")
        x = x * g
        if tp(x) <= CEIL_DB + .05: break
    return x
def clean(x): return filt(x, lambda f: hp(24, 3)(f) * lp(17500, 6)(f))
def write(path, x):
    d = np.random.default_rng(5).uniform(-.5, .5, x.shape) + np.random.default_rng(6).uniform(-.5, .5, x.shape)
    wavfile.write(path, SR, np.clip(np.round(x * 32767 + d * .5), -32768, 32767).astype(np.int16).T)

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "."; os.makedirs(out, exist_ok=True)
    m = clean(film()); g = db(TARGET_LUFS - lufs(m)); y = limit(m * g)
    g2 = db(TARGET_LUFS - lufs(y)); y = limit(m * g * g2); g *= g2
    rep = {}
    def one(name, y):
        write(os.path.join(out, name + ".wav"), y)
        e = np.abs(y[:, 0] - y[:, -1]).max()
        rep[name] = dict(秒=y.shape[1] / SR, 响度=round(float(lufs(y)), 2), 真峰值dB=round(float(tp(y)), 2),
                         首尾差=round(float(e), 5), 相邻采样最大差=round(float(np.abs(np.diff(y)).max()), 4))
        print(name, json.dumps(rep[name], ensure_ascii=False), flush=True)
    one("全片", y)
    for name, key, fn in (("循环_1屏幕", "screen", s_screen), ("循环_2像素", "pixel", s_pixel), ("循环_3线路", "line", s_line),
                          ("循环_4芯片里", "chip", s_chip), ("循环_5数字", "sea", s_sea), ("循环_6拼回来", "back", s_back)):
        one(name, limit(clean(bed(key, fn, LOOP)) * g))

if __name__ == "__main__":
    main()
