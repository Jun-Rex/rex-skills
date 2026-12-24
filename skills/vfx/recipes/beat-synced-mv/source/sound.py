"""用代码合成垫底声：只有鼓点和音效，没有旋律，没有采样。python sound.py 输出.wav
鼓的音色跟着年代升级。后面加「只出音效」就不带鼓，也不压响度，给 song.py 用。"""
import numpy as np, sys, wave
from scipy.signal import butter, sosfilt
from beat import TL, BPM, PER, q, TOTAL, FPS, EV
SR = 48000; SPB = 60 / BPM; N = int(TOTAL / FPS * SR) + SR // 10; rs = np.random.RandomState(1999)
mix = {'鼓': np.zeros((N, 2)), '效': np.zeros((N, 2))}
T = lambda s: np.arange(int(s * SR)) / SR
def bp(x, lo=None, hi=None, o=2):
    if lo and hi: s = butter(o, [lo, hi], 'band', fs=SR, output='sos')
    elif lo: s = butter(o, lo, 'high', fs=SR, output='sos')
    else: s = butter(o, hi, 'low', fs=SR, output='sos')
    return sosfilt(s, x)
nz = lambda t: rs.uniform(-1, 1, len(t))
def put(x, beat, g=1., pan=0., bus='效'):
    i = int(beat * SPB * SR); 
    if i < 0 or i >= N: return
    x = x[:N - i]; a = (pan + 1) * np.pi / 4; mix[bus][i:i + len(x), 0] += x * g * np.cos(a) * 1.414; mix[bus][i:i + len(x), 1] += x * g * np.sin(a) * 1.414
def fade(x, a=.002, r=.01): n, m = int(a * SR), int(r * SR); x = x.copy(); x[:n] *= np.linspace(0, 1, n); x[-m:] *= np.linspace(1, 0, m); return x
def crush(x, bits, hold): y = np.repeat(x[::hold], hold)[:len(x)]; k = 2 ** (bits - 1); return np.round(y * k) / k
sweep = lambda f, t: np.sin(2 * np.pi * np.cumsum(f) / SR)
# ── 鼓：四代音色 ──
def kick(e):
    t = T(.34 if e > 3 else .2)
    if e == 1: x = np.sign(sweep(160 * np.exp(-t * 26) + 45, t)) * np.exp(-t * 16) * .45
    elif e == 2: x = crush(sweep(210 * np.exp(-t * 34) + 52, t) * np.exp(-t * 15), 6, 5) * .8
    elif e == 3: x = np.tanh(2.2 * sweep(230 * np.exp(-t * 40) + 54, t) * np.exp(-t * 12)) * .75
    else: x = np.tanh(2.6 * sweep(260 * np.exp(-t * 42) + 46, t) * np.exp(-t * 8.5)) * .92 + bp(nz(t), 2500) * np.exp(-t * 220) * .35
    return fade(x)
def snare(e):
    t = T(.3 if e > 3 else .18)
    if e == 1: x = np.repeat(nz(t)[::9], 9)[:len(t)] * np.exp(-t * 24) * .38
    elif e == 2: x = crush(nz(t) * np.exp(-t * 22) * .7 + sweep(200 * np.exp(-t * 20) + 130, t) * np.exp(-t * 26) * .6, 6, 4) * .6
    elif e == 3: x = bp(nz(t), 900, 9000) * np.exp(-t * 19) * .9 + sweep(210 + 0 * t, t) * np.exp(-t * 28) * .45
    else: x = np.tanh(1.8 * (bp(nz(t), 700, 11000) * np.exp(-t * 13) * .9 + sweep(120 * np.exp(-t * 30) + 185, t) * np.exp(-t * 20) * .7)) * .75
    return fade(x)
def hat(e, op=0):
    t = T(.22 if op else .05); x = bp(nz(t), 7500) * np.exp(-t * (14 if op else 75))
    if e == 1: x = np.repeat(nz(t)[::4], 4)[:len(t)] * np.exp(-t * 90) * .5
    if e == 2: x = crush(x, 6, 3)
    return fade(x) * .32
def clap(): t = T(.22); x = bp(nz(t), 900, 5000); e = sum(np.where(t >= d, np.exp(-(t - d) * (90 if d < .03 else 20)), 0) for d in (0, .011, .022, .033)); return fade(x * e * .42)
def crash(): t = T(2.4); return fade(bp(nz(t), 3800) * np.exp(-t * 2.1) * .5, .001, .3)
def tom(f): t = T(.32); return fade(np.tanh(1.8 * sweep(f * .7 * np.exp(-t * 16) + f, t) * np.exp(-t * 10)) * .7)
D = lambda x, b, g=1, p=0: put(x, b, g, p, '鼓')
def bar(b0, e, pat='k.h.s.h.k.k.s.h.', g=1.):
    for i, c in enumerate(pat):
        b = b0 + i / 4
        if 'k' in c: D(kick(e), b, g)
        if 's' in c: D(snare(e), b, g)
        if i % 2 == 0: D(hat(e), b, g * (.9 if i % 4 else .6), .15)
for br in range(1, TL['总小节'] + 1):
    b = q(br)
    if br in (3, 4):                                   # 房间里：只有秒针一样的轻点
        for i in range(8): D(hat(3), b + i / 2, .25 + .1 * (br == 4), .2)
        if br == 4:
            for i, g in enumerate((.25, .35, .5, .7)): D(snare(1), b + 3 + i / 4, g)
    elif 5 <= br <= 8: bar(b, 1, 'k...s...k.k.s...' if br < 8 else 'k...s...k.ksssss', .9)
    elif 9 <= br <= 12: bar(b, 2, 'k..k..s..k.k..s.' if 0 else ('k.k.s..k.kk.s..s' if br % 2 else 'k.k.s..k..k.s.ss'), .95)
    elif 13 <= br <= 15:
        bar(b, 3, 'k...s.k.k...s...', .95); [D(clap(), b + i, .8) for i in (1, 3)]; [D(hat(3, 1), b + i + .5, .6, -.2) for i in range(4)]
    elif br == 16:
        bar(b, 3, 'k...s...', .95); [D(snare(3), b + 2 + i / 4, .35 + .08 * i) for i in range(8)]
    elif br in (17, 18):
        for i in range(4): D(kick(4), b + i, .85); D(clap(), b + i, .5 if i % 2 else 0)
        n = 4 if br == 17 else 8
        for i in range(4 * n // 2): D(hat(3), b + i / (n / 2), .5 + .02 * i, .3 * (-1) ** i)
    elif br == 19:
        for i in range(2): D(kick(4), b + i, .9)
        for i in range(16): D(snare(3), b + i / 8, .25 + .045 * i, .2 * (-1) ** i)
    elif 21 <= br <= 28:
        bar(b, 4, 'k...s..kk.k.s...' if br % 4 else 'k...s..kk.ksssss', 1.); [D(clap(), b + i, .5) for i in (1, 3)]
        if br in (21, 25, 27): D(crash(), b, .9, .2 * (-1) ** br)
        if br >= 25: [D(hat(4, 1), b + i + .5, .75, -.25) for i in range(4)]; [D(hat(4), b + i / 4, .35, .3) for i in range(16)]
        if br in (24, 28): [D(tom(f), b + 3 + i / 4, .8, p) for i, (f, p) in enumerate(((190, -.5), (150, -.2), (118, .2), (92, .5)))]
    elif br == 29: D(crash(), b, .7); D(kick(4), b, .8); D(kick(4), b + 2, .5); [D(hat(4), b + i / 2, .35 - .03 * i, .2) for i in range(8)]
    elif br == 30: D(kick(4), b, .4); [D(hat(3), b + i, .18, .2) for i in range(4)]
# ── 音效 ──
def lp_noise(t, f): return bp(nz(t), None, f)
def sfx(name):
    if name == '按键咔': t = T(.09); x = nz(t) * np.exp(-t * 380) * .8; y = np.zeros(len(t)); k = int(.045 * SR); y[k:] = (nz(t) * np.exp(-t * 300))[:len(t) - k] * .5; return bp(x + y, 500, 7000) + sweep(140 + 0 * t, t) * np.exp(-t * 70) * .5
    if name == '显像管嗡': t = T(1.7); th = sweep(70 * np.exp(-t * 9) + 50, t) * np.exp(-t * 3.2) * .9; st = bp(nz(t), 2500, 9000) * np.exp(-t * 7) * .22 * (1 + np.sin(2 * np.pi * 100 * t)) / 2; wh = np.sin(2 * np.pi * 11800 * t) * .010 * np.clip(t * 5, 0, 1) * np.exp(-t); return fade(np.tanh(1.3 * th) + st + wh, .003, .3)
    if name == '像素冒': return blip([(420, .05), (840, .07)])
    if name == '像素招手': return blip([(900, .045), (0, .03), (900, .045)])
    if name == '像素转': return blip([(700, .03), (500, .03), (350, .04)])
    if name == '跳': t = T(.26); return fade(sweep(260 + 900 * (t / .26) ** 1.5, t) * np.exp(-t * 6) * .4 + bp(nz(t), 1500, 8000) * np.exp(-t * 12) * .25)
    if name == '落屏': t = T(.2); return fade(np.tanh(2 * sweep(320 * np.exp(-t * 30) + 90, t) * np.exp(-t * 18)) * .5 + crush(bp(nz(t), 1500, 6000) * np.exp(-t * 40), 6, 4) * .5)
    if name == '穿屏':
        t = T(1.0); r = np.clip(t / .5, 0, 1); x = np.where(t < .5, bp(nz(t), 400, 9000) * r ** 3 * .8, bp(nz(t), 1200, 12000) * np.exp(-(t - .5) * 9) * .7); x += np.where(t >= .5, sweep(200 * np.exp(-np.clip(t - .5, 0, 9) * 14) + 40, t) * np.exp(-(t - .5) * 6), 0) * .9; return fade(x)     # 提前半秒进
    if name == '滑': t = T(.24); return fade(bp(nz(t), 1200, 6000) * np.sin(np.pi * np.clip(t / .2, 0, 1)) ** 2 * .55)
    if name == '啪': t = T(.35); return fade(bp(nz(t), 800, 9000) * np.exp(-t * 55) + np.tanh(3 * sweep(260 * np.exp(-t * 40) + 55, t) * np.exp(-t * 11)) * .8 + np.sin(2 * np.pi * 3100 * t) * np.exp(-t * 26) * .12)
    if name == '急停': t = T(.12); return fade(bp(nz(t), 300, 5000) * np.exp(-t * 60) * .7 + sweep(110 * np.exp(-t * 30) + 40, t) * np.exp(-t * 34), .001, .03)
    if name == '大撞': t = T(2.2); return fade(np.tanh(2.4 * sweep(120 * np.exp(-t * 7) + 34, t) * np.exp(-t * 2.6)) * .8 + bp(nz(t), 200, 7000) * np.exp(-t * 6) * .45 + lp_noise(t, 300) * np.exp(-t * 2) * .8, .001, .5)
    if name == '落地': t = T(.3); return fade(np.tanh(2 * sweep(150 * np.exp(-t * 24) + 62, t) * np.exp(-t * 15)) * .8 + bp(nz(t), 300, 2500) * np.exp(-t * 48) * .5)
    if name == '坐': t = T(.25); return fade(sweep(130 * np.exp(-t * 16) + 75, t) * np.exp(-t * 17) * .7 + bp(nz(t), 250, 1500) * np.exp(-t * 32) * .5)
    if name == '眨眼': t = T(.12); return fade(np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 45) * .25)
    if name == '窗亮': t = T(.5); return fade(bp(nz(t), 3000, 12000) * np.clip(t / .03, 0, 1) * np.exp(-t * 9) * .35 + sum(np.sin(2 * np.pi * f * t + f) for f in (523, 1187, 2093)) * np.exp(-t * 14) * .07 + sweep(90 + 0 * t, t) * np.exp(-t * 14) * .5)
    if name == '回收': t = T(1.6); return fade(bp(nz(t), 300, 3000) * np.exp(-t * 2.4) * .4)
    if name == '关机': t = T(.5); return fade(sweep(5200 * np.exp(-t * 16) + 60, t) * np.exp(-t * 9) * .35 + bp(nz(t), 1500, 8000) * np.exp(-t * 70) * .7 + sweep(70 + 0 * t, t) * np.exp(-t * 16) * .6)
    if name == '吸': t = T(2 * SPB); r = t / t[-1]; return fade(bp(nz(t), 600, 9000) * r ** 3 * .8 + sweep(120 + 900 * r ** 3, t) * r ** 3 * .25, .01, .004)
    if name == '拨号音':                                # 自己编的七个双音，半拍一个
        o = np.zeros(int(SPB * 3 * SR)); prs = [(697, 1209), (852, 1336), (941, 1477), (770, 1209), (697, 1477), (852, 1209)]
        for i, (a, b) in enumerate(prs): t = T(.11); k = int(i * SPB / 2 * SR); o[k:k + len(t)] += fade((np.sin(2 * np.pi * a * t) + np.sin(2 * np.pi * b * t)) * .22, .004, .01)
        return bp(o, 350, 3300)
    if name == '握手声':                                # 单音 → 颤音 → 双音 → 宽噪，按拍分段；自己合成的
        L = [(2, lambda t: np.sin(2 * np.pi * 2100 * t) * (1 - 1.0 * ((t * 2.2) % 1 > .97))), (2, lambda t: np.sign(np.sin(2 * np.pi * np.where((t * 300).astype(int) % 2, 1270, 980) * t)) * .6), (2, lambda t: np.sin(2 * np.pi * 1800 * t + 3 * np.sin(2 * np.pi * 75 * t)) * .8 + .5 * nz(t)), (4, lambda t: bp(nz(t), 500, 3200) * (1.2 + .4 * np.sign(np.sin(2 * np.pi * 8 * t)))) ]
        return bp(np.concatenate([fade(f(T(n * SPB)), .005, .02) for n, f in L]), 350, 3300) * .30 * np.concatenate([np.linspace(1, .35, sum(len(T(n * SPB)) for n, _ in L))])
    if name == '房间底噪': t = T(9 * SPB); return fade(lp_noise(t, 420) * .05, .6, 1.)
    return np.zeros(8)
def blip(ns): return np.concatenate([fade(np.sign(np.sin(2 * np.pi * f * T(d))) * .22, .001, .004) if f else np.zeros(int(d * SR)) for f, d in ns])
for name, br, bt, what, s, g, pan in TL['点']:
    b = q(br, bt)
    if s == '穿屏': put(sfx(s), b - .5 / SPB, g * .8, pan)
    elif s == '像素招手': [put(sfx(s), b + i, g * .9 ** i, pan) for i in ((0, 1) if name.startswith('s1') else (0, 1))]
    elif s: put(sfx(s), b, g * .75, pan)
def key(i): t = T(.045); return fade(bp(nz(t), 900 + 300 * (i % 4), 6500) * np.exp(-t * 130) * .5 + sweep(190 + 20 * (i % 3) + 0 * t, t) * np.exp(-t * 90) * .25, .0005, .005)
for i in range(64):                                     # 网吧：键盘响成一片，十六分音符
    b = q(9, 1) + i / 4; put(key(i), b, .30 + .20 * rs.rand(), rs.uniform(-.9, .9)); put(key(i + 1), b + rs.uniform(.03, .2), .16, rs.uniform(-1, 1))
def pop(i): t = T(.09); return fade(sweep(500 + 60 * (i * 7 % 5) + 700 * t / .09, t) * np.exp(-t * 34) * .4)
pops = [q(13, 2) + i for i in range(7)] + [q(15) + i / 2 for i in range(8)] + [q(16) + i / 4 for i in range(8)]
for i, b in enumerate(pops): put(pop(i), b, .55, .7 * (-1) ** i)
for i in range(4): put(blip([(1500, .012)]), q(4, 3.5) + i * .5 / 2, .5, .1)                         # 像素脚步
for i in range(20): put(blip([(300 + 80 * (i % 2), .014)]), q(6) + i / 2, .5, .15 * (-1) ** i)        # 加载条上的脚步
for i in range(4): t = T(.12); put(fade(sweep(100 + 0 * t, t) * np.exp(-t * 40) * .6 + bp(nz(t), 300, 2000) * np.exp(-t * 70) * .4), q(22) + i, .6, .1 * (-1) ** i)   # 真脚步
def tap(): t = T(.05); return fade(bp(nz(t), 1200, 5000) * np.exp(-t * 110) * .5 + sweep(230 + 0 * t, t) * np.exp(-t * 70) * .3)
for i in range(80): put(tap(), q(24) + i / 4, .22 + .12 * rs.rand(), rs.uniform(-.3, .3))
r = T(6 * SPB); put(fade(bp(nz(r), 500, 10000) * (r / r[-1]) ** 2.5 * .55 + sweep(180 + 1500 * (r / r[-1]) ** 2, r) * (r / r[-1]) ** 3 * .12, .01, .003), q(18), .8)       # 往急停推
# 急停到下一段之间：真的全静
a, b = int(EV['s6.急停'] * SPB * SR), int(EV['s7.出屏'] * SPB * SR); tail = int(.10 * SR); env = np.ones(N); env[a + tail:b] = 0; env[a:a + tail] = np.linspace(1, 0, tail) ** 2
for k in mix: mix[k] *= env[:, None]
end = int((EV['s8.关'] * SPB + .5) * SR); mix['鼓'][end:] = 0; mix['效'][end:] = 0
if '只出音效' in sys.argv: y = mix['效'] * .35
else: y = mix['鼓'] * .62 + mix['效'] * .60; y = np.tanh(y * 1.15); y = y / np.abs(y).max() * .89
y = y[:int(round(TOTAL / FPS * SR))]
w = wave.open(sys.argv[1], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype('<i2').tobytes()); w.close(); print('声音', len(y) / SR, '秒')
