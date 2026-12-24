"""全片声音，从零合成（不用任何外部素材）。48k 立体声，长度 = 帧数/24。固定种子，跑几遍都一样。
用法：先 python narration.py，再 python sound.py。输出 无旁白.wav、带旁白.wav 和 分轨/*.wav"""
import json, os, sys
import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt, oaconvolve, resample_poly
from scipy.ndimage import minimum_filter1d, uniform_filter1d
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
TB = json.load(open(os.path.join(HERE, 'timeline.json'), encoding='utf-8'))
OUT = os.environ.get('SOUND_OUT', os.path.expanduser('~/塑料凳大迁徙/声音'))
SR, FPS = 48000, TB['fps']
N = int(round(TB['frames'] / FPS * SR))
T = np.arange(N) / SR
sh = {s['id']: (s['start'] / FPS, s['end'] / FPS) for s in TB['shots']}
ev = {k: v / FPS for k, v in TB['events'].items()}
rs = lambda k: np.random.default_rng(20260 + k)

# 镜头内部的动作点（秒），跟镜头文件里的动作对齐；改动作就改这里
ACT = dict(
    baby_up1=(9.87, 10.65), baby_fall=10.80, baby_up2=(11.2, 12.23), nudge=[12.75, 13.125],
    baby_steps=[10.34, 10.46, 11.69, 11.81, 12.0, 12.17, 13.0, 13.15, 13.40],
    creep=[(17.71, 18.09), (18.21, 18.63), (19.21, 19.59)], alert=20.17,
    drift=[(22.28, 22.85), (23.35, 23.95)],
    cloud=27.6, back=(29.08, 29.55), spin=(29.46, 30.45), away=(30.40, 31.0),
)


# ───────── 小工具
def bp(x, lo, hi, o=2):
    if lo and hi: s = butter(o, [lo, hi], 'bp', fs=SR, output='sos')
    elif lo: s = butter(o, lo, 'hp', fs=SR, output='sos')
    else: s = butter(o, hi, 'lp', fs=SR, output='sos')
    return sosfilt(s, x, axis=0)

def env(*pts, db=False):
    """折线包络，pts=(秒,值)。db=True 时值是分贝。"""
    t, v = zip(*pts); e = np.interp(T, t, v)
    return 10 ** (e / 20) if db else e

def bus(): return np.zeros((N, 2))

def put(b, x, t, g=1., pan=0.):
    i = int(t * SR); j0 = max(0, -i); i = max(0, i); m = min(len(x) - j0, N - i)
    if m <= 0: return
    if x.ndim == 1:
        a = (np.clip(pan, -1, 1) + 1) * np.pi / 4
        b[i:i + m, 0] += x[j0:j0 + m] * g * np.cos(a) * 1.414; b[i:i + m, 1] += x[j0:j0 + m] * g * np.sin(a) * 1.414
    else: b[i:i + m] += x[j0:j0 + m] * g

def white(k, n=N, ch=2): return rs(k).standard_normal((n, ch))

def slow(k, hz, lo=0., hi=1.):
    """慢慢起伏的随机曲线"""
    r = rs(k); n = int(T[-1] * hz) + 4
    return lo + (hi - lo) * np.interp(T * hz, np.arange(n), uniform_filter1d(r.random(n), 2))

def norm(x, p=1.): return x / (np.abs(x).max() + 1e-12) * p

def verb(x, sec, damp, k, pre=.0):
    n = int(sec * 2.2 * SR); e = np.exp(-np.arange(n) / SR / sec * 3)[:, None]
    ir = bp(white(k, n) * e, 180, damp); ir /= np.sqrt((ir ** 2).sum(0)); p = int(pre * SR)
    y = np.stack([oaconvolve(x[:, c], ir[:, c])[:N] for c in (0, 1)], 1)
    return np.concatenate([np.zeros((p, 2)), y])[:N] if p else y


# ───────── 颗粒：塑料腿、水泡、碎土
def hoof(r, size=1., thud=1.):
    """空心塑料腿砸硬土：一下尖脆 + 空腔的「哒」 + 一点土的闷"""
    n = int(.13 * SR); t = np.arange(n) / SR
    x = bp(r.standard_normal(n), 2200, 9000) * np.exp(-t / .0007) * .9
    f = r.uniform(430, 820) * size
    for m, g, d in ((1, 1., .011), (2.27, .62, .0075), (3.6, .42, .0045), (5.4, .22, .003)):
        x += g * np.sin(2 * np.pi * f * m * r.uniform(.96, 1.04) * t + r.uniform(0, 6)) * np.exp(-t / (d * r.uniform(.8, 1.3)))
    x += thud * .8 * np.sin(2 * np.pi * (95 * r.uniform(.8, 1.25)) * t * (1 + .4 * np.exp(-t / .01))) * np.exp(-t / .028)
    x += .10 * thud * bp(r.standard_normal(n), 600, 3000) * np.exp(-t / .02)
    a = min(24, n); x[:a] *= np.linspace(0, 1, a)
    return norm(x)

def bubble(r):
    f = r.uniform(350, 1700); d = r.uniform(.012, .045); n = int(d * 6 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * (t + 2.5 * t * t)) * np.exp(-t / d) * np.minimum(t / .002, 1)

def spray(r):
    d = r.uniform(.03, .16); n = int(d * 5 * SR); t = np.arange(n) / SR
    return norm(bp(r.standard_normal(n), r.uniform(500, 1500), r.uniform(4000, 10000), 1) * np.exp(-t / d) * np.minimum(t / .006, 1))

def cloud(grains, rate, gain, k, width=.9, spread=.7):
    """按每秒 rate(t) 颗随机撒颗粒，每颗大小、左右都不同。几万颗也只是一次卷积。"""
    r = rs(k); step = 240; rt = rate[::step]; cnt = r.poisson(np.maximum(rt, 0) * step / SR)
    ix = np.repeat(np.arange(len(rt)) * step, cnt) + r.integers(0, step, cnt.sum()); ix = ix[ix < N]
    g = np.exp(r.normal(0, spread, len(ix))) * gain[ix]; a = (r.uniform(-width, width, len(ix)) + 1) * np.pi / 4
    v = r.integers(0, len(grains), len(ix)); out = bus()
    for q, gr in enumerate(grains):
        s = v == q
        if not s.any(): continue
        lo, hi = ix[s].min(), ix[s].max() + 1
        for c, w in ((0, np.cos(a[s])), (1, np.sin(a[s]))):
            im = np.bincount(ix[s] - lo, g[s] * w, hi - lo); y = oaconvolve(im, gr); m = min(len(y), N - lo); out[lo:lo + m, c] += y[:m]
    return out


def gallop(b, grains, t0, t1, count, k, g=1., stride=(.36, .50), close=1.):
    """一把一把从耳边跑过去的：四条腿有先后，由远到近再到远，左右穿过"""
    r = rs(k)
    for _ in range(count):
        tc = r.uniform(t0, t1); w = r.uniform(.18, .5) / close; st = r.uniform(*stride); side = r.choice([-1, 1]); q = r.integers(0, len(grains), 4)
        ph = np.array([0, .13, .42, .57]) + r.normal(0, .015, 4); lv = np.array([1, .8, .9, .7]) * np.exp(r.normal(0, .35))
        for n in range(int(-3 * w / st) - 1, int(3 * w / st) + 2):
            for l in range(4):
                t = tc + (n + ph[l]) * st + r.normal(0, .004)
                if t0 <= t < t1:
                    u = (t - tc) / w
                    put(b, grains[q[l]], t, g * lv[l] * np.exp(-u * u) * r.uniform(.75, 1.1), np.clip(side * (.25 + .7 * np.tanh(u + .6)), -1, 1))


def herd():
    s = sh; r = rs(1)
    G = [hoof(r, r.uniform(.72, 1.35)) for _ in range(26)]
    far = bus() + cloud([bp(g, None, 420) for g in G[:14]], env((0, 200), (1.7, 1500), (3, 4200), (9.5, 5000), (9.51, 900), (13.7, 900), (13.75, 2600), (15.2, 1800), (15.3, 300), (24.2, 0), (24.4, 900), (25.5, 3800), (27.4, 3000), (28.4, 200), (28.6, 0)),
                       env((0, -44), (1.2, -34), (1.75, -27), (3, -14), (4.7, -7), (4.76, -13), (6.3, -11), (7.6, -6), (9.45, -4), (9.5, -31), (13.7, -29), (13.76, -13), (15.2, -14), (15.3, -34), (17, -40), (24.25, -40), (24.8, -24), (25.5, -10), (26.5, -13), (27.3, -20), (28.3, -40), (30, -80), db=True), 11)
    rum = bp(white(12), 24, 85) * env((0, -60), (1.7, -46), (1.9, -31), (3, -19), (4.7, -13), (4.76, -19), (6.5, -16), (8, -11), (9.47, -10), (9.5, -44), (13.7, -42), (13.76, -21), (15.2, -23), (15.4, -48), (24.2, -46), (25.5, -16), (26.6, -19), (27.3, -30), (28.4, -60), (30, -90), db=True)[:, None] * (.6 + .8 * slow(13, 7))[:, None] * 6
    mid = cloud([bp(g, 90, 3800) for g in G], env((0, 0), (2, 60), (3, 500), (4.7, 900), (4.76, 700), (6.5, 800), (9.5, 1100), (9.51, 0), (13.74, 0), (13.75, 420), (15.2, 260), (15.3, 0), (24.3, 0), (24.6, 160), (25.5, 800), (26.8, 300), (27.4, 0)),
                env((0, -60), (2, -40), (3, -21), (4.7, -13), (4.76, -25), (6.2, -22), (7.4, -14), (9.45, -11), (9.5, -60), (13.74, -60), (13.76, -19), (15.2, -20), (15.3, -60), (24.3, -40), (25.5, -15), (26.8, -22), (27.4, -60), db=True), 14)
    near = bus()
    gallop(near, G, 3.6, 4.75, 9, 15, .30)
    gallop(near, G, 6.9, 9.5, 30, 16, .34, close=1.3)
    gallop(near, G, 13.75, 14.9, 9, 17, .22)
    gallop(near, G, 24.9, 25.9, 9, 18, .26)
    return dict(far=far + rum, near=mid + near), G


def flyby():
    """俯冲：风越切越尖，凳腿贴着镜头一根根擦过去，最后一根擦着切点"""
    b = bus(); a, z = sh['S2b']; w = white(21)
    b += bp(w, 160, 600) * env((a, 0), (a + .05, .10), (6.6, .22), (7.6, .30), (z - .01, .20), (z, 0))[:, None]
    b += bp(white(22), 500, 1700) * env((a, .0), (a + .05, .04), (6.4, .10), (7.2, .24), (8, .16), (z - .01, .13), (z, 0))[:, None]
    b += bp(white(23), 1700, 6500) * env((a, 0), (a + .1, .012), (6.6, .05), (7.2, .13), (7.9, .05), (z - .01, .05), (z, 0))[:, None]
    r = rs(24); t = 7.35; side = 1
    while t < z - .2:
        n = int(.30 * SR); x = np.arange(n) / SR - .15; d = r.uniform(.022, .045); y = r.standard_normal(n)
        y = bp(y, 300, 1400) * np.exp(-((x - .012) / d) ** 2) + .8 * bp(y, 1400, 5200) * np.exp(-((x + .008) / d) ** 2)
        put(b, y, t - .15, r.uniform(.35, .8), side * r.uniform(.45, .95)); side = -side if r.random() < .75 else side
        t += r.uniform(.06, .17)
    n = int(.34 * SR); x = np.arange(n) / SR; y = r.standard_normal(n); e = np.clip(x / .32, 0, 1) ** 3
    put(b, (bp(y, 200, 1200) + bp(y, 1200, 6000)) * e, z - .34, 1.0, .55)
    return b


def ambience():
    s = sh; W = white(31); G = white(32); gust = .35 + .9 * slow(33, .8); fl = .4 + .9 * slow(34, 5)
    wind = bp(W, 110, 620) * gust[:, None] + .5 * bp(W, 600, 1400, 1) * (gust ** 2)[:, None]
    lv = env((0, 0), (.25, .13), (3, .13), (3.01, .06), (4.75, .05), (9.49, .05), (9.51, .12), (13.74, .12), (13.76, .05), (17.5, .06), (17.52, .12), (20.9, .13), (21.02, .07), (24.25, .07), (26.8, .06), (27.35, .20), (28.45, .24), (28.52, .11), (31, .10), (ev['freeze'], .10), (ev['freeze'] + .5, .125), (39.1, .12), (ev['black'], .07), (ev['black'] + .22, 0))
    a = wind * lv[:, None]
    gl = env((0, 0), (.3, .035), (3, .03), (3.02, 0), (9.5, 0), (9.52, .055), (13.74, .05), (13.76, 0), (17.5, 0), (17.52, .06), (19.75, .055), (21, .03), (24.2, .02), (25.5, .0), (28.5, 0), (28.6, .022), (31, .03), (35, .032), (39.2, .036), (ev['black'], .015), (ev['black'] + .15, 0))
    a += bp(G, 2300, 7800, 1) * (gust * fl * gl)[:, None]
    # 云上：很空的高处风
    a += bp(W, 380, 900, 2) * (env((27.2, 0), (27.5, .16), (28.45, .2), (28.5, 0)) * (.6 + .6 * slow(35, 2)))[:, None]
    # 虫：清晨两只远的，夕阳一片，僵住以后只剩一只
    def bug(f, rate, chirp, t0, t1, g, pan, k):
        r = rs(k); t = t0 + r.uniform(0, chirp); L = int(.5 / rate * SR); x = np.arange(L) / SR; p = np.sin(np.pi * x / x[-1]) ** 2
        while t < t1:
            for j in range(3 if rate > 20 else 5):
                put(b, p * np.sin(2 * np.pi * f * x + .4 * np.sin(2 * np.pi * f * 2 * x)), t + j / rate, g * 2.6 * r.uniform(.8, 1), pan)
            t += chirp * r.uniform(.92, 1.12)
    b = bus()
    bug(4350, 32, .52, .2, 2.9, .010, -.6, 41); bug(3900, 28, .7, .5, 2.6, .007, .7, 42)
    for i, (f, rt, c, g, p) in enumerate(((4200, 30, .45, .013, -.7), (4680, 34, .39, .010, .5), (3820, 26, .58, .011, .15), (5150, 38, .33, .006, -.3), (4460, 31, .5, .008, .85))): bug(f, rt, c, 31.05, ev['freeze'] - .06, g, p, 43 + i)
    bug(4100, 27, .86, ev['freeze'] + .55, ev['black'] - .25, .016, .45, 60)
    return a + b * env((0, 1), (31, 1), (31.4, 1), (39.2, 1), (39.4, 0))[:, None]


def baby(G):
    b = bus(); r = rs(51); g = [hoof(r, r.uniform(1.7, 2.3), .25) for _ in range(10)]
    def shiver(t0, t1, a0, a1):
        t = t0
        while t < t1:
            u = (t - t0) / (t1 - t0); put(b, g[r.integers(10)], t, (a0 + (a1 - a0) * u) * r.uniform(.4, 1.1), r.uniform(-.2, .2)); t += r.uniform(.035, .085)
    A = ACT
    shiver(*A['baby_up1'], .05, .10); shiver(A['baby_up1'][1], A['baby_fall'] - .06, .10, .16)
    for d, v in ((0, .62), (.045, .42), (.11, .30), (.20, .17), (.27, .08)): put(b, g[int(d * 40) % 10], A['baby_fall'] + d, v, .05)
    n = int(.25 * SR); x = np.arange(n) / SR; put(b, bp(r.standard_normal(n), 1200, 6000) * np.exp(-x / .06), A['baby_fall'] + .02, .10)      # 压到草
    shiver(*A['baby_up2'], .09, .035)
    for i, t in enumerate(A['baby_steps']): put(b, g[i % 10], t, .20, .0)
    shiver(A['baby_up2'][1] + .1, 13.7, .03, .015)
    # 大凳子拱一下：空心凳面轻轻的「咚」
    n = int(.4 * SR); x = np.arange(n) / SR
    y = sum(q * np.sin(2 * np.pi * f * x) * np.exp(-x / d) for f, q, d in ((168, 1, .06), (331, .55, .035), (612, .25, .018), (1180, .12, .008)))
    for i, t in enumerate(A['nudge']): put(b, y, t, .28 - .06 * i, .15); put(b, G[4], t + .004, .05, .1); put(b, g[5], t + .15, .07, -.05)
    # S5b 小凳子一个人啃草：一小口一小口，忽然定住，什么声都没有，再是换脚转身的两下轻响
    t = sh['S5b'][0] + .04
    while t < A['alert'] - .1:
        n = int(.10 * SR); x = np.arange(n) / SR; put(b, bp(r.standard_normal(n), 1900, 7000, 1) * np.abs(np.sin(np.pi * x / x[-1])) ** 1.5, t, .16 * r.uniform(.7, 1), .05); t += r.uniform(.11, .15)
    for d, v in ((0, .15), (.31, .13), (.43, .10)): put(b, g[int(d * 20)], A['alert'] + d, v, .05)
    return b, g


def river(G):
    b = bus(); r = rs(61); a, z = sh['S4a'][0], sh['S4b'][1]; m = sh['S4b'][0]; fl, sn = ev['table_flip'], ev['table_snap']
    B = [bubble(r) for _ in range(24)]; P = [spray(r) for _ in range(18)]
    b += cloud(P, env((a, 0), (a + .01, 26), (a + .5, 60), (m, 48), (m + .02, 5), (fl, 4), (z, 3), (z + .01, 0)), env((a, .20), (m, .24), (m + .02, .05), (z, .05)), 62)
    b += cloud(B, env((a, 0), (a + .01, 160), (m, 260), (m + .02, 46), (fl, 40), (fl + .05, 300), (sn + .1, 200), (z, 60), (z + .01, 0)), env((a, .05), (m, .06), (m + .02, .030), (z, .035)), 63)
    b += bp(white(64), 260, 2400, 1) * (env((a - .01, 0), (a, .10), (m, .13), (m + .02, .030), (z - .01, .03), (z, 0)) * (.6 + .7 * slow(65, 6)))[:, None]
    # 折叠桌翻身：水先鼓起来，木板掀开
    n = int(.6 * SR); x = np.arange(n) / SR; w = r.standard_normal((n, 2))
    put(b, bp(w, 90, 900) * (np.minimum(x / .10, 1) * np.exp(-np.maximum(x - .10, 0) / .16))[:, None], fl - .03, .75)
    put(b, bp(w, 900, 8000, 1) * (np.minimum(x / .14, 1) ** 2 * np.exp(-np.maximum(x - .14, 0) / .20))[:, None], fl, .32)
    f = 210 + 130 * x / .3; ck = np.sign(np.sin(2 * np.pi * np.cumsum(38 + 60 * x) / SR)) * np.sin(2 * np.pi * np.cumsum(f) / SR)
    put(b, bp(ck, 180, 2600) * np.exp(-((x - .16) / .09) ** 2), fl, .16, -.1)
    # 两副铁腿啪地合上
    def clap(t0, k, g, pan):
        q = rs(k); n = int(1.1 * SR); x = np.arange(n) / SR; y = bp(q.standard_normal(n), 700, 14000, 1) * np.exp(-x / .0035) * 2.2
        for f in (233, 418, 687, 1043, 1490, 2110, 2890, 3730, 5210): y += q.uniform(.35, .8) * np.sin(2 * np.pi * f * q.uniform(.97, 1.03) * x + q.uniform(0, 6)) * np.exp(-x / (.20 * (500 / (f + 250)) ** .6 + .02))
        y += 1.8 * np.sin(2 * np.pi * 78 * x * (1 + .5 * np.exp(-x / .015))) * np.exp(-x / .07) + 1.0 * np.sin(2 * np.pi * 310 * x) * np.exp(-x / .02)
        put(b, np.tanh(y * .9), t0, g, pan)
    clap(sn, 66, 1.05, -.25); clap(sn + .042, 67, .85, .3)
    for d in (.05, .10, .19, .24): put(b, G[int(d * 100) % 26], sn + d, .32 * (1 - d * 2), .5)      # 差点被夹的那把弹开
    put(b, spray(r), sn + .13, .4, .6)
    return b


def chair():
    """办公转椅：脚轮滚土 + 轮轴吱呀 + 甩尾刮擦。v 是速度，决定一切"""
    b = bus(); A = ACT; a, z = sh['S5c']; r = rs(71)
    p = [(0, 0)]
    for s0, s1 in A['creep']: p += [(s0, 0), (s0 + .15, .16), (s1 - .1, .13), (s1, 0)]
    p += [(a - .01, 0), (a + .25, .6), (a + .6, 1), (22.1, 1), (22.5, .5), (23.0, .95), (23.35, .8), (23.75, .42), (24.1, .8), (z, .7), (z + .25, .4), (z + .6, .22), (25.35, .10), (25.6, 0), (A['back'][0], 0), (A['back'][0] + .15, .16), (A['back'][1], .2), (A['spin'][0] + .2, .42), (A['spin'][1] - .1, .34), (A['away'][0] + .1, .55), (A['away'][1], .6), (A['away'][1] + .02, 0), (40, 0)]
    v = env(*p); lv = env((0, 0), (17.5, .8), (21, 1), (24.2, 1), (25.4, .7), (25.6, 0), (28.5, 0), (28.55, .62), (A['away'][0], .55), (A['away'][1], .16), (31.02, 0)) * v ** .6
    ph = np.cumsum(v) / SR; pan = env((0, 0), (17.5, .35), (19.7, .1), (a, .5), (a + .9, -.5), (a + 1.7, .5), (a + 2.6, -.4), (z, .1), (25.5, .25), (28.5, .1), (A['spin'][0], 0), (31, .5))
    w = white(72, ch=1)[:, 0]; am = .55 + .45 * np.sin(2 * np.pi * 9 * ph) * np.sin(2 * np.pi * 14.3 * ph)
    x = (bp(w, 130, 700) * .55 + bp(w, 700, 2600, 1) * .20 * v) * am
    t = 17.5; ck = np.zeros(N); rat = v[::480]                     # 双轮的塑料碎响
    ix = np.where(r.random(len(rat)) < rat * .62)[0] * 480 + r.integers(0, 480, 1); ix = ix[ix < N]; kn = r.integers(0, 12, len(ix)); kg = [hoof(r, r.uniform(.8, 2.4), .1) for _ in range(12)]
    for q in range(12): im = np.zeros(N); im[ix[kn == q]] = r.uniform(.3, 1, (kn == q).sum()); ck += oaconvolve(im, kg[q])[:N]
    x += ck * .30
    # 吱呀：轮轴每转一圈叫一次，音高跟着速度往上顶
    f = 1150 + 900 * v + 160 * np.sin(2 * np.pi * 4.3 * ph) + 60 * np.sin(2 * np.pi * 11 * T); q = np.cumsum(f) / SR
    sq = sum(g * np.sin(2 * np.pi * m * q + 1.5 * np.sin(2 * np.pi * 47 * T)) for m, g in ((1, 1), (2, .5), (3, .32), (4.02, .15)))
    gate = np.clip(np.sin(2 * np.pi * 5.2 * ph + .7) * 1.8 - .5, 0, 1); x += sq * gate * .10 * (v > .01)
    pa = (pan + 1) * np.pi / 4; y = (x * lv)[:, None] * np.stack([np.cos(pa), np.sin(pa)], 1) * 1.3
    b += y
    # 靠背弹簧的一声：起身、仰头
    def creak(t0, d, f0, f1, g, pn):
        n = int(d * SR); x = np.arange(n) / SR; u = x / d; f = f0 + (f1 - f0) * u; pl = np.cumsum(18 + 34 * np.sin(np.pi * u)) / SR
        im = np.diff(np.floor(pl), prepend=0); y = oaconvolve(im, np.exp(-np.arange(1400) / 260) * np.sin(2 * np.pi * np.arange(1400) * (f0 + f1) / 2 / SR))[:n]
        y += .10 * np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR) ; put(b, y * np.abs(np.sin(np.pi * u)) ** .5, t0, g, pn)
    creak(18.82, .34, 420, 520, .10, .3); creak(a - .10, .22, 380, 900, .22, .5); creak(28.62, .55, 330, 560, .20, .1); creak(29.28, .2, 520, 400, .10, .1)
    # 冲出来：草被撞开
    n = int(.5 * SR); x = np.arange(n) / SR; put(b, bp(r.standard_normal((n, 2)), 900, 9000, 1) * (np.minimum(x / .03, 1) * np.exp(-x / .13))[:, None], a - .02, .5)
    # 甩尾：轮子横着刮土，尖叫 + 沙石
    for i, (s0, s1) in enumerate(A['drift']):
        n = int((s1 - s0 + .25) * SR); x = np.arange(n) / SR; d = s1 - s0; e = np.minimum(x / .05, 1) * np.exp(-np.maximum(x - d, 0) / .07) * (1 - .3 * x / x[-1]); sd = (-1) ** i
        ff = (1750 + 180 * i) - 420 * x / d + 70 * np.sin(2 * np.pi * 31 * x) + 45 * uniform_filter1d(r.standard_normal(n), 300) * 17; q = np.cumsum(ff) / SR
        sk = sum(g * np.sin(2 * np.pi * m * q) for m, g in ((1, 1), (2.01, .6), (3.03, .35))) * (.6 + .4 * np.sin(2 * np.pi * 63 * x))
        put(b, sk * e, s0, .13, sd * .5); put(b, bp(r.standard_normal((n, 2)), 420, 5200, 1) * e[:, None], s0, .34)
        put(b, bp(r.standard_normal((n, 2)), 60, 260) * e[:, None], s0, .5)
    return b


def chase_steps(g):
    """小凳子玩命跑：很碎很快，转弯时乱一下"""
    b = bus(); r = rs(81); a, z = sh['S5c']; t = a + .06; st = .235
    while t < z + .25:
        for o in (0, .12, .45, .58): put(b, g[r.integers(10)], t + o * st + r.normal(0, .004), .30 * r.uniform(.7, 1.1), .35 * np.sin((t - a) * 3.7))
        t += st * (r.uniform(.8, 1.35) if any(s0 < t < s1 for s0, s1 in ACT['drift']) else 1)
    for d in (.30, .37, .46, .60): put(b, g[int(d * 50) % 10], z + d, .16, -.2)         # 退到贴住土崖
    n = int(.5 * SR); x = np.arange(n) / SR; put(b, bp(r.standard_normal(n), 300, 4000, 1) * np.exp(-x / .16), z + .62, .06, -.2)
    return b


def stack():
    """咔、咔、咔咔咔咔……一声比一声高、越来越快，穿过云以后变空"""
    r = rs(91); dry = bus(); far = bus(); t = ev['stack_start']; z = sh['S6b'][1]; cl = ACT['cloud']; i = 0
    while t < z - .02:
        u = (t - ev['stack_start']) / (z - ev['stack_start']); size = 2 ** (1.75 * u) * r.uniform(.84, 1.18)
        n = int(.16 * SR); x = np.arange(n) / SR; y = bp(r.standard_normal(n), 1800, 11000, 1) * np.exp(-x / .0011) * 1.3
        for f, g, d in ((520, 1., .016), (1210, .8, .010), (2050, .55, .006), (3300, .3, .004)): y += g * np.sin(2 * np.pi * f * size * x + r.uniform(0, 6)) * np.exp(-x / d)
        y += np.exp(-u * 4) * 1.0 * np.sin(2 * np.pi * 120 * x) * np.exp(-x / .035)
        y2 = np.zeros(n); k = int(.011 * SR); y2[k:] = y[:-k] * .55; y = norm(y + y2)                       # 套进去再坐实，两下
        hi = 1 / (1 + np.exp((t - cl) * 14)); g = .62 * (1 - .40 * u) * r.uniform(.6, 1.05) * (1 if t < cl else 1 - .75 * (t - cl) / (z - cl))
        put(dry, y, t, g * (.10 + .90 * hi), r.uniform(-.25, .25)); put(far, y, t, g * (1 - hi) * .75 + g * .10, r.uniform(-.5, .5))
        t += max(.024, .30 * np.exp(-3.4 * u)) * r.uniform(.92, 1.08); i += 1
    return dry + bp(far, 500, 6000, 1) * .30 + verb(far, 1.5, 5200, 92) * .9, i


def sunset(g, G):
    """啃草：一口一口扯，夹一点塑料腿换脚的轻响。僵住那一帧全部切断"""
    b = bus(); r = rs(101); a = sh['S7'][0]; fz = ev['freeze']
    for q in range(9):
        t = a + r.uniform(0, .7); p = r.uniform(-.9, .9); lv = r.uniform(.25, 1) ** 1.5; per = r.uniform(.55, .8)
        while t < fz:
            n = int(.16 * SR); x = np.arange(n) / SR; y = bp(r.standard_normal(n), r.uniform(1100, 1900), r.uniform(4500, 7500), 1) * np.abs(np.sin(np.pi * x / x[-1])) ** 1.5 * (.4 + .6 * (np.sin(2 * np.pi * r.uniform(45, 80) * x) > 0))
            put(b, y, t, .13 * lv * r.uniform(.6, 1), p)
            if r.random() < .28: put(b, G[r.integers(26)], t + .3, .035 * lv, p)
            t += per * r.uniform(.85, 1.2) + (r.uniform(.5, 1.3) if r.random() < .2 else 0)
    b += cloud([bp(x, 200, 2500) for x in G[:8]], env((a - .01, 0), (a, 5), (fz, 5), (fz + .001, 0)), env((a, .02), (fz, .02)), 102)
    c = int(fz * SR); f = 96; b[c - f:c] *= np.linspace(1, 0, f)[:, None]; b[c:] = 0          # 一刀切断
    put(b, G[6], fz - .012, .20, -.3); put(b, G[11], fz - .009, .16, .4); put(b, g[2], fz - .006, .13, .1); b[c + 1900:] = 0   # 立正那一下，几条腿同时落稳
    put(b, bp(g[4], 700, 7000), ev['blink_end'] - .035, .11, .55)                              # 眨完放下来，极小的一声哒
    return b


# ───────── 音乐：低音弦乐和低鼓，只托着，不抢
NOTE = dict(C=0, Db=1, D=2, Eb=3, E=4, F=5, Gb=6, G=7, Ab=8, A=9, Bb=10, B=11)
hz = lambda s: 440 * 2 ** ((NOTE[s[:-1]] + 12 * int(s[-1]) - 57) / 12)

def strings(b, notes, t0, t1, g, at=.35, rl=.5, bright=6., k=0, swell=None):
    r = rs(200 + k + int(t0 * 100)); n = int((t1 - t0 + rl) * SR); x = np.arange(n) / SR; L = 4096
    e = np.minimum(x / at, 1) ** 1.5 * np.where(x < t1 - t0, 1, np.clip(1 - (x - (t1 - t0)) / rl, 0, 1) ** 2)
    if swell: e = e * np.interp(x, [0, t1 - t0, n / SR], [swell[0], swell[1], swell[1]])
    for nt in notes:
        f = hz(nt); h = np.arange(1, 25); tb = sum(np.sin(2 * np.pi * m * np.arange(L + 1) / L) / m * np.exp(-m * (f / 110) ** .7 / bright) for m in h)
        for _ in range(5):
            d = 2 ** (r.normal(0, 7) / 1200); vib = 1 + .0025 * np.sin(2 * np.pi * r.uniform(4.6, 5.8) * x + r.uniform(0, 6)) * np.minimum(x / .6, 1)
            ph = (np.cumsum(f * d * vib) / SR + r.random()) % 1; put(b, np.interp(ph * L, np.arange(L + 1), tb) * e, t0, g / 5, r.uniform(-.75, .75))

def drum(b, t, g, f=52):
    n = int(.9 * SR); x = np.arange(n) / SR; y = np.sin(2 * np.pi * f * (x + .012 * (1 - np.exp(-x / .02)) * 2)) * np.exp(-x / .20) + .18 * bp(rs(int(t * 1000)).standard_normal(n), 120, 900) * np.exp(-x / .03)
    put(b, y * np.minimum(x / .0015, 1), t, g)

def music():
    b = bus(); ST = strings
    ST(b, ['D2', 'A2'], .5, 3.0, .030, 1.2, .4, 3, swell=(.4, 1.1)); ST(b, ['D1'], 1.7, 4.75, .05, 1.0, .3, 4)
    ST(b, ['D2', 'A2', 'D3', 'F3'], 3.0, 4.75, .075, .25, .3, 7, 1, (.7, 1.25)); drum(b, 3.0, .32); drum(b, 4.75, .42)
    ST(b, ['Bb1', 'F2', 'Bb2', 'D3', 'F3'], 4.75, 7.1, .070, .15, .25, 7, 2, (.75, 1.0)); ST(b, ['F1', 'C2', 'A2', 'C3', 'F3'], 7.1, 8.3, .080, .12, .2, 8, 3); ST(b, ['C2', 'G2', 'E3', 'G3', 'C4'], 8.3, 9.48, .085, .10, .06, 9, 4, (1, 1.25))
    for t, g in ((5.9, .18), (7.1, .34), (7.7, .18), (8.3, .34), (8.6, .16), (8.9, .22), (9.2, .28)): drum(b, t, g)
    ST(b, ['F2', 'C3', 'A3'], 9.8, 11.3, .022, .8, .3, 3, 5); ST(b, ['D2', 'A2', 'F3'], 11.4, 12.9, .020, .5, .5, 3, 6); ST(b, ['Bb1', 'F2', 'D3', 'A3'], 12.9, 13.7, .028, .4, .4, 3, 7)
    ST(b, ['D2', 'A2'], 13.75, 15.2, .045, .2, .3, 5, 8); ST(b, ['D1', 'Eb2'], 15.3, 16.6, .030, .9, .1, 4, 9); drum(b, ev['table_snap'], .30, 46)
    ST(b, ['D1', 'D2'], 17.6, 20.95, .034, 1.0, .05, 3, 10, (.5, 1.2)); ST(b, ['Eb2', 'Ab2'], 18.6, 20.95, .022, 1.2, .05, 4, 11, (.3, 1.3))
    for t in (18.2, 19.0, 19.7, 20.25, 20.62): drum(b, t, .13); drum(b, t + .17, .07)
    # 追：低音弦乐断弓，十六分音符
    a, z = sh['S5c']; st = 60 / 152 / 4 * 2 / 2; seq = ['D2', 'D2', 'A1', 'D2', 'F2', 'D2', 'Eb2', 'D2']; i = 0; t = a
    while t < z:
        ST(b, [seq[i % 8], seq[i % 8][:-1] + str(int(seq[i % 8][-1]) + 1)], t, t + .05, .10 if i % 4 == 0 else .065, .008, .07, 9, 300 + i)
        if i % 8 in (0, 3, 6): drum(b, t, .32 if i % 8 == 0 else .18)
        t += st; i += 1
    # 绝路 → 叠：一步一步往上推，穿云后只剩高处
    ST(b, ['D1', 'D2', 'Ab2'], z, 25.5, .055, .1, .15, 5, 12, (1, .8)); drum(b, z, .34)
    c = ACT['cloud']; ST(b, ['Bb1', 'F2', 'D3'], 25.5, 26.15, .075, .08, .1, 7, 13); ST(b, ['C2', 'G2', 'E3'], 26.15, 26.75, .082, .08, .1, 8, 14); ST(b, ['D2', 'A2', 'F3', 'A3'], 26.75, c, .092, .08, .12, 9, 15)
    for j, t in enumerate(np.concatenate([np.arange(25.5, 26.7, .3), np.arange(26.7, c, .15)])): drum(b, t, .22 + .012 * j)
    ST(b, ['D3', 'A3', 'D4', 'Gb4'], c, 28.42, .042, .12, .25, 6, 16, (1, 1.1)); drum(b, 28.5, .16)
    # 走了：几乎没有。夕阳：暖一下，那一嗓子之前自己收住
    ST(b, ['D2'], 28.6, 30.6, .022, .6, .5, 3, 17)
    ST(b, ['G1', 'D2', 'B2', 'D3'], 31.0, 32.8, .036, .8, .5, 4, 18); ST(b, ['D2', 'A2', 'Gb3'], 32.8, ev['call'] - .55, .034, .6, .55, 4, 19)
    b = b + verb(b, 1.6, 3000, 210) * .22
    c = int(ev['freeze'] * SR); b[c - 480:c] *= np.linspace(1, 0, 480)[:, None]; b[c:] = 0
    return b


# ───────── 混音与响度
def kw(x):
    """ITU BS.1770 K 加权（48k 系数）"""
    a = np.array([[1.53512485958697, -2.69169618940638, 1.19839281085285, 1, -1.69065929318241, .73248077421585], [1, -2, 1, 1, -1.99004745483398, .99007225036621]])
    return sosfilt(a, x, axis=0)

def lufs(x):
    y = (kw(x) ** 2).sum(1); c = np.concatenate([[0], np.cumsum(y)]); h = int(.1 * SR); w = int(.4 * SR); i = np.arange(0, len(y) - w, h)
    p = (c[i + w] - c[i]) / w + 1e-12; L = -.691 + 10 * np.log10(p); s = L > -70; g = -.691 + 10 * np.log10(p[s].mean()) - 10; s &= L > g
    return -.691 + 10 * np.log10(p[s].mean())

def tpeak(x): return max(np.abs(resample_poly(x[:, c], 4, 1)).max() for c in range(x.shape[1]))

def limit(x, ceil):
    up = np.stack([resample_poly(x[:, c], 4, 1) for c in (0, 1)], 1); pk = np.abs(up).max(1).reshape(-1, 4).max(1)
    g = np.minimum(1, ceil / np.maximum(pk, 1e-9)); w = int(.004 * SR); g = minimum_filter1d(g, 2 * w + 1)
    r = g.copy(); lg = np.log(r); k = np.exp(-1 / (.09 * SR)); from scipy.signal import lfilter
    s = lfilter([1 - k], [1, -k], lg); lg = np.minimum(lg, s)                                  # 快压慢放
    return x * np.exp(uniform_filter1d(lg, w))[:, None]

def master(x, target=-16., ceil=-1.45):
    c = 10 ** (ceil / 20); g = 10 ** ((target - lufs(x)) / 20)
    for _ in range(5):
        y = limit(x * g, c); d = target - lufs(y)
        if abs(d) < .1: break
        g *= 10 ** (d / 20)
    p = tpeak(y); return y * min(1, c / p)

def duck(bed, vo, head=9.5, most=-15):
    """自动让位：按两边 K 加权的实际大小算，只让够用的那么多；尖峰不管"""
    w = int(.30 * SR); lb = 10 * np.log10(uniform_filter1d((kw(bed) ** 2).sum(1), w) + 1e-9)
    v = (kw(vo) ** 2).sum(1); act = uniform_filter1d((v > 1e-6).astype(float), int(.05 * SR)) > .2
    lvv = 10 * np.log10(v[v > 1e-5].mean()); need = np.clip(lvv - lb - head, most, 0) * act
    need = minimum_filter1d(need, int(.34 * SR)); g = uniform_filter1d(uniform_filter1d(need, int(.12 * SR)), int(.12 * SR))
    for h in (ev['table_snap'], ev['chair_burst'], ev['stack_start']):                         # 该吓人的那几下不许被压
        g *= np.interp(T, [h - .10, h - .03, h + .09, h + .17], [1, 0, 0, 1])
    return 10 ** (g / 20)


def main():
    os.makedirs(OUT + '/分轨', exist_ok=True); st = {}
    h, G = herd(); st['凳群远'] = h['far'] * .27; st['凳群近'] = h['near'] * 1.0; st['俯冲擦耳'] = flyby() * 1.0
    st['风草虫'] = ambience() * 2.0; by, g = baby(G); st['小凳子'] = by * 1.7 + chase_steps(g) * 1.5; st['河与折叠桌'] = river(G) * .9; st['转椅'] = chair() * 2.0
    sk, cnt = stack(); st['叠'] = sk * 2.1; st['啃草与眨眼'] = sunset(g, G) * 2.2; st['音乐'] = music() * 1.45
    call = np.load(OUT + '/分轨/喊声.npy').astype(float); vo = np.load(OUT + '/分轨/旁白.npy').astype(float)
    st['喊声'] = np.stack([call * 1.6, call * 2.3], 1)                                         # 从右后方远处来
    tail = env((0, 1), (ev['black'], 1), (ev['black'] + .32, 0)); bed = sum(st.values()) * tail[:, None]; bed = bp(bed, 22, None)
    for k, v in st.items(): assert np.isfinite(v).all(), k
    print('叠了', cnt, '声；底', round(lufs(bed), 1), 'LUFS')
    for k, v in st.items(): sf.write(f'{OUT}/分轨/{k}.wav', (v * .5).astype(np.float32), SR, subtype='FLOAT')
    A = master(bed); sf.write(OUT + '/无旁白.wav', A, SR, subtype='PCM_24')
    # 旁白版：先把底做成和无旁白一样的响度，再让位，再合
    v2 = np.stack([vo, vo], 1)
    if vo.any(): v2 = limit(v2 * 10 ** ((-15.0 - lufs(v2)) / 20), 10 ** (-3 / 20)); dg = duck(A, v2, 11.5, -17)
    else: dg = np.ones(N)                                                                     # 一句旁白都没写
    B = master(A * dg[:, None] + v2); sf.write(OUT + '/带旁白.wav', B, SR, subtype='PCM_24')
    sf.write(OUT + '/分轨/旁白.wav', v2.astype(np.float32), SR, subtype='FLOAT')
    for n, x in (('无旁白', A), ('带旁白', B)): print(n, '%.1f LUFS 真峰值 %.2f dBTP 长 %d 样本 = %.4f 秒' % (lufs(x), 20 * np.log10(tpeak(x)), len(x), len(x) / SR))


if __name__ == '__main__': main()
