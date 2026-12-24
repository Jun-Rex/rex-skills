"""「老己，辛苦了」全片声音，全部用代码合成，不用任何外部素材。

用法:
    python sound.py 出.wav                 整条，48k 立体声 24bit
    python sound.py 出.wav --分轨 文件夹    另存 氛围/音效/音乐 三条（和整条同一增益，加起来就是整条的限幅前）

时间只认 timing.py，那边改了这里重跑就对上。每个声音有自己的固定种子，单独改一个不会动到别的。
"""
import os, sys, zlib, time
for _k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(_k, '1')
import numpy as np
import soundfile as sf
from scipy import signal
from scipy.fft import next_fast_len
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import minimum_filter1d, uniform_filter1d
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timing import S, K, END
from config import DAYS

SR = 48000
N = int(round(END * SR))
PAD = SR * 4                      # 尾巴留 4 秒，最后裁掉
TARGET_LUFS, TP_MAX = -16.0, -1.8  # 成品响度、真峰值上限（要求 -1.5，再留一点给转码）
主角 = {n: t for n, t in K['主角']}
# 主角在镜头哪一侧（-1 左，1 右），平时直接问 crowd.py，读不到才用这份
主角左右 = dict(run_train=-1, mirror_smile=1, jump_news=-1, noodle_burn=-1, rain_run=-1, first_done=-1, cake_alone=-1, box_out=-1, desk_sleep=1, phone_home=1, stairs_cry=1)


# ───────────────────────── 基本工具 ─────────────────────────
def rng(name):
    return np.random.default_rng(zlib.crc32(name.encode()) + 2026)

def db(x):
    return 10 ** (x / 20)

def ns(t):
    return int(round(t * SR))

def tax(T):
    return np.arange(ns(T)) / SR

def ramp(t, a, b):
    """a→b 之间从 0 平滑走到 1"""
    u = np.clip((np.asarray(t, float) - a) / max(b - a, 1e-6), 0, 1)
    return u * u * (3 - 2 * u)

def bump(t, a, b, up=.3, down=.4):
    return ramp(t, a, a + up) * (1 - ramp(t, b - down, b))

def curve(pts):
    """[(时刻, 分贝), ...] → 平滑音量曲线函数"""
    pts = sorted(pts)
    x = np.array([p[0] for p in pts], float); y = np.array([p[1] for p in pts], float)
    x = np.maximum.accumulate(x + np.arange(len(x)) * 1e-4)
    f = PchipInterpolator(x, y)
    return lambda t: db(f(np.clip(t, x[0], x[-1])))

def slow(name, T, hz, lo=0., hi=1.):
    """慢慢起伏的随机曲线，返回函数"""
    r = rng(name); n = int(T * hz) + 6
    kn = (np.arange(n) - 2) / hz + r.uniform(-.3, .3, n) / hz
    f = PchipInterpolator(kn, r.uniform(lo, hi, n))
    return lambda t: f(np.clip(t, kn[0], kn[-1]))

def level(x, dbv, kind='rms'):
    """把一段声音定到想要的电平。rms = 最响的 50 毫秒的均方根"""
    if kind == 'peak':
        m = np.abs(x).max()
    else:
        w = min(ns(.05), x.shape[-1])
        p = x ** 2 if x.ndim == 1 else (x ** 2).mean(0)
        m = np.sqrt(max(uniform_filter1d(p, w, mode='constant').max(), 1e-20))
    return x * (db(dbv) / max(m, 1e-9))

def tame(x, k=3.2, win=.012):
    """把一堆碎响里个别扎耳朵的尖压圆：超过周围 k 倍的部分软软地折下去"""
    s = np.sqrt(np.maximum(uniform_filter1d(x ** 2, max(ns(win), 3), axis=-1), 0)) * k + 1e-7
    return s * np.tanh(x / s)

def filt(x, kind, fc, order=2):
    return signal.sosfilt(signal.butter(order, fc, kind, fs=SR, output='sos'), x)

def lp(x, fc, o=2): return filt(x, 'lowpass', fc, o)
def hp(x, fc, o=2): return filt(x, 'highpass', fc, o)
def bpf(x, a, b, o=2): return filt(x, 'bandpass', (a, b), o)

def oct_(f, fc, w):
    """以 fc 为中心、宽 w 个八度的钟形"""
    return np.exp(-.5 * (np.log2(np.maximum(f, 5) / fc) / w) ** 2)

def paint(T, amp, name, nfft=2048, ch=1, mono_below=0.):
    """画出来的噪声。amp(f, t) 给出每一刻每个频率的幅度，风、气流、水汽都从这里来"""
    r = rng(name); hop = nfft // 4; nt = ns(T) // hop + 6
    f = np.fft.rfftfreq(nfft, 1 / SR)[None, :]; t = (np.arange(nt) * hop / SR)[:, None]
    out = np.zeros((ch, (nt + 8) * hop)); w = signal.windows.hann(nfft, False) * np.sqrt(nfft / 1.5)
    lowmask = 1 / (1 + (f / max(mono_below, 1e-3)) ** 4) if mono_below else 0
    base = None
    for c in range(ch):
        A = amp(f, t, c) if ch > 1 else amp(f, t)
        G = (r.normal(size=(nt, nfft // 2 + 1)) + 1j * r.normal(size=(nt, nfft // 2 + 1))) / np.sqrt(2)
        if mono_below:
            if base is None: base = G
            G = np.sqrt(lowmask) * base + np.sqrt(1 - lowmask) * G
        fr = np.fft.irfft(G * A, nfft, axis=1) * w
        for k in range(4):
            seg = fr[k::4]; o = k * hop
            out[c, o:o + seg.size] += seg.ravel()
    out = out[:, nfft // 2:nfft // 2 + ns(T)]
    return out if ch > 1 else out[0]

def conv(x, h):
    n = x.shape[-1] + h.shape[-1] - 1; m = next_fast_len(n, True)
    return np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(h, m), m)[..., :n]

def modal(freqs, t60s, amps, T, hit=.0006, r=None):
    """敲击：一组各自衰减的振动，用接触时间 hit 的力脉冲去激发，越软的东西 hit 越长、高频越少"""
    t = tax(T); y = np.zeros(len(t))
    for i, (f, d, a) in enumerate(zip(freqs, t60s, amps)):
        if r is not None: f = f * (1 + r.normal() * .012); a = a * r.uniform(.7, 1.3)
        y += a * np.sin(2 * np.pi * f * t) * np.exp(-6.91 * t / d)
    m = max(ns(hit), 3); p = np.hanning(m + 2)[1:-1]
    return conv(y, p / p.sum())[:len(t)]

def kernels(r, k, f_lo, f_hi, d_lo, d_hi, q=1.):
    """一批很短的碎响，做雪粒、雨点、枯叶、油花用"""
    out = []; L = ns(.03)
    t = np.arange(L) / SR
    for _ in range(k):
        f = np.exp(r.uniform(np.log(f_lo), np.log(f_hi))); d = np.exp(r.uniform(np.log(d_lo), np.log(d_hi)))
        s = np.sin(2 * np.pi * f * t + r.uniform(0, 6.28)) * q + r.normal(size=L) * .5
        s = s * np.exp(-t / d) * np.minimum(1, t / .0003)
        out.append(s / np.sqrt((s ** 2).sum()))
    return out

def grains(T, rate, r, kern, heavy=2.2, stereo=False):
    """泊松散布的碎响。rate 是每秒多少颗（数组），heavy 越小，偶尔的大颗粒越突出"""
    n = ns(T); rate = np.broadcast_to(rate, n)
    hit = np.nonzero(r.random(n) < rate / SR)[0]
    a = np.minimum(r.pareto(heavy, len(hit)) + .25, 4) * r.choice([-1, 1], len(hit))
    ki = r.integers(0, len(kern), len(hit)); out = np.zeros((2 if stereo else 1, n))
    for k, h in enumerate(kern):
        m = ki == k
        if not m.any(): continue
        x = np.zeros(n); np.add.at(x, hit[m], a[m]); y = conv(x, h)[:n]
        if stereo:
            p = r.uniform(-1, 1); out[0] += y * np.cos((p + 1) * np.pi / 4); out[1] += y * np.sin((p + 1) * np.pi / 4)
        else: out[0] += y
    return out if stereo else out[0]

def stickslip(T, f0, res, r, jit=.12, ajit=.35):
    """一粘一滑的摩擦声：雪咯吱、木头吱呀、门轴、指头蹭玻璃都是它，差别在快慢和共振"""
    t = tax(T); f = np.broadcast_to(f0, len(t)).astype(float)
    ph = np.cumsum(f * (1 + jit * .5 * np.interp(t, np.arange(0, T + .01, .004), r.normal(size=len(np.arange(0, T + .01, .004)))))) / SR
    idx = np.nonzero(np.diff(np.floor(ph)) > 0)[0]
    x = np.zeros(len(t)); x[idx] = 1 + ajit * r.normal(size=len(idx))
    L = ns(.05); tt = np.arange(L) / SR; h = np.zeros(L)
    for fr, q, a in res:
        h += a * np.sin(2 * np.pi * fr * tt) * np.exp(-np.pi * fr / q * tt)
    return conv(x, h)[:len(t)]

def add_at(dst, src, t):
    """把 src 从 t 秒起加进 dst（两边都可以是单声道或立体声）"""
    i = ns(t); n = src.shape[-1]; a = max(0, -i); b = min(n, dst.shape[-1] - i)
    if b > a: dst[..., i + a:i + b] += src[..., a:b]


# ───────────────────────── 混音台 ─────────────────────────
class Desk:
    """三条轨，各有干声和几个空间的送出"""
    空间 = ('雪地', '厅', '楼梯间', '隧道')
    def __init__(s):
        s.dry = {k: np.zeros((2, N + PAD)) for k in ('氛围', '音效', '音乐')}
        s.wet = {k: {sp: np.zeros((2, N + PAD)) for sp in s.空间} for k in s.dry}
        s.log = []

    def place(s, bus, x, t, pan=0., wet=None, name=None):
        """单声道放进声场。pan 可以是数，也可以是跟 x 一样长的轨迹；远耳略迟、略暗"""
        assert np.isfinite(x).all(), name
        n = len(x); p = np.clip(np.broadcast_to(pan, n), -1, 1); x = np.array(x, float); m = min(ns(.012), n // 2)
        x[n - m:] *= np.cos(np.linspace(0, np.pi / 2, m)) ** 2          # 收边，免得断口啪一声
        gl, gr = np.cos((p + 1) * np.pi / 4), np.sin((p + 1) * np.pi / 4)
        i = np.arange(n); d = .00028 * SR
        dl, dr = np.maximum(p, 0) * d, np.maximum(-p, 0) * d
        dark = lp(x, 3200, 1)
        L = np.interp(i - dl, i, x) * (1 - .5 * np.maximum(p, 0)) + dark * .5 * np.maximum(p, 0)
        R = np.interp(i - dr, i, x) * (1 - .5 * np.maximum(-p, 0)) + dark * .5 * np.maximum(-p, 0)
        s.stereo(bus, np.stack([L * gl, R * gr]) * 1.2, t, wet, name)

    def stereo(s, bus, y, t, wet=None, name=None):
        add_at(s.dry[bus], y, t)
        for sp, g in (wet or {}).items(): add_at(s.wet[bus][sp], y * db(g), t)
        if name: s.log.append((round(t, 3), name))

    def fly(s, bus, x, t0, t_pass, side, d=2.2, v=7., wet=None, name=None):
        """路边的声音：镜头迎面开过去，从前方中间靠近，到身边最响，再甩到身后"""
        t = t0 + np.arange(len(x)) / SR; z = v * (t_pass - t)
        dist = np.sqrt(d * d + z * z); pan = side * np.minimum(1, d / dist * 1.05)
        g = d / dist * np.where(z < 0, .8, 1.)
        s.place(bus, x * g, t0, pan, wet, name)


# ───────────────────────── 空间 ─────────────────────────
def make_ir(name, T, t60_lo, t60_hi, pre, early, bright=6000):
    """自己生成的脉冲响应：几下早期反射加一条越高频收得越快的尾巴"""
    r = rng('ir' + name); f_knee = 2500.
    def amp(f, t, c):
        t60 = t60_hi + (t60_lo - t60_hi) / (1 + (f / f_knee) ** 1.3)
        return np.exp(-6.91 * t / t60) * (1 / (1 + (f / bright) ** 2)) * np.minimum(1, (f / 180) ** 1.2)
    tail = paint(T, amp, 'irn' + name, 1024, 2) * ramp(tax(T), 0, .03)
    h = np.zeros((2, ns(T + pre) + 1)); add_at(h, tail, pre)
    e = np.sqrt((h ** 2).sum() / 2); h /= e
    for tm, g, p in early:
        k = lp(np.r_[1., np.zeros(200)], 4200, 1)
        add_at(h, np.stack([k * np.cos((p + 1) * np.pi / 4), k * np.sin((p + 1) * np.pi / 4)]) * g, tm * r.uniform(.95, 1.05))
    return h

def spaces():
    return {
        '雪地': make_ir('snow', .9, .55, .2, .008, [(.013, .35, -.6), (.021, .25, .7)], 2600),   # 雪吸音，短而暗
        '厅': make_ir('hall', 3.4, 2.9, .9, .022, [(.017, .22, -.7), (.026, .2, .6), (.041, .14, -.2)], 5200),
        '楼梯间': make_ir('stair', 2.2, 1.7, .8, .009, [(.011, .6, .5), (.024, .5, -.5), (.037, .4, .3), (.052, .32, -.4)], 5200),
        '隧道': make_ir('tunnel', 1.2, .9, .4, .014, [(.019, .5, -.5), (.035, .35, .6)], 3600),
    }


# ───────────────────────── 音效零件 ─────────────────────────
PRE = .4   # 踩雪、布料这类带前摇的声音，落点统一在第 .4 秒

def snow_step(r, weight=1., drag=0., squeak=1., hard=0.):
    """一脚踩进雪里：先拖过来，脚跟压碎雪壳，脚掌再碾一下，雪咯吱，身体的重量落下去"""
    T = PRE + .62; t = tax(T) - PRE; n = len(t)
    roll = r.uniform(.12, .19)
    heel = np.where(t > 0, np.minimum(t / .008, 1) * np.exp(-np.maximum(t, 0) / r.uniform(.035, .055)), 0)
    toe = .75 * ramp(t, roll - .06, roll) * np.exp(-np.maximum(t - roll, 0) / r.uniform(.05, .08))
    press = heel + toe
    kern = kernels(r, 14, 450, 4200, .0006, .004, 1.)
    crunch = lp(tame(grains(T, 7500 * press ** 1.3 + 40 * (t > 0) * np.exp(-np.maximum(t, 0) / .2), r, kern, 2.4), 2.6) * (.25 + press), 6500)
    pk = lambda f, tt: oct_(f, 900, 1.2) * np.interp(tt, t + PRE, press)
    body = paint(T, pk, f'雪体{r.integers(1 << 30)}', 512)
    c = level(crunch, -16) + level(body, -17.5)
    if squeak > 0:   # 冷雪的咯吱
        f0 = r.uniform(170, 260) * (1 + .8 * ramp(t, 0, .22)); w = ramp(t, .015, .05) * (1 - ramp(t, roll, roll + .13))
        sq = stickslip(T, f0, [(r.uniform(620, 900), 5, 1), (r.uniform(1300, 1900), 6, .7), (r.uniform(2300, 2900), 7, .25)], r, .5, .6) * w
        c = c + level(sq, -24 + 4 * (squeak - 1))
    tt = np.maximum(t, 0)
    thud = np.sin(2 * np.pi * (62 * tt + 38 * .03 * (1 - np.exp(-tt / .03)))) * np.exp(-tt / .055) * np.minimum(1, tt / .006) * (t > 0)
    c = c + thud * db(-15) * weight + level(paint(T, lambda f, x: oct_(f, 170, .6) * np.interp(x, t + PRE, heel), f'雪重{r.integers(1 << 30)}', 512), -20) * weight
    if drag > 0:     # 拖着走：鞋底在雪面上犁过来
        d = r.uniform(.24, .34); e = ramp(t, -d, -d * .35) * (1 - ramp(t, -.05, .02))
        e = e * (.55 + .45 * np.interp(t, np.linspace(-.4, .7, 60), r.random(60)))
        dg = paint(T, lambda f, x: (oct_(f, 1100, 1.1) + .25 * oct_(f, 4200, .8)) * np.interp(x, t + PRE, e), f'拖{r.integers(1 << 30)}', 512)
        c = c + level(dg + .5 * level(grains(T, 1500 * e, r, kern, 2.4) * e, -20), -22) * drag
        after = ramp(t, .2, .3) * (1 - ramp(t, .34, .6))
        c = c + level(paint(T, lambda f, x: oct_(f, 800, 1.) * np.interp(x, t + PRE, after), f'拖后{r.integers(1 << 30)}', 512), -31) * drag
    return hp(c, 35) * (1 - ramp(t, .48, .62))

def cloth(r, T, soft=1., fc=1900):
    """衣服蹭衣服：不是一片平的沙沙，是一下一下的纤维带过去"""
    t = tax(T); k = int(T * 34) + 5
    rub = np.interp(t, np.linspace(0, T, k), r.beta(1.2, 2.2, k)) * np.sin(np.pi * np.clip(t / T, 0, 1)) ** .8
    y = paint(T, lambda f, x: (oct_(f, fc, 1.1) + .35 * oct_(f, fc * .32, .8)) * np.interp(x, t, rub), f'布{r.integers(1 << 30)}', 512)
    g = grains(T, 900 * rub, r, kernels(r, 8, fc * .7, fc * 2.6, .0003, .0014, .3), 2.6) * rub
    return lp(level(y, -20) + level(g, -27), 6500 * soft + 1500)

def soft_thump(r, size=1.):
    """两团身体贴上：低低的一声闷，夹着衣服里的空气被挤出来"""
    T = .8; t = tax(T)
    f0 = 88 / size ** .4
    low = np.sin(2 * np.pi * (f0 * .72 * t + f0 * .5 * .035 * (1 - np.exp(-t / .035)))) * np.exp(-t / (.085 * size)) * ramp(t, 0, .012)
    mid = (np.sin(2 * np.pi * f0 * 1.93 * t + .4) * np.exp(-t / .045) + .45 * np.sin(2 * np.pi * f0 * 2.9 * t) * np.exp(-t / .03)) * ramp(t, 0, .009) * .5
    puff = paint(T, lambda f, x: oct_(f, 330, .9) * np.minimum(x / .018, 1) * np.exp(-x / .07), f'扑{r.integers(1 << 30)}', 512)
    return low * .5 + mid * .5 + level(puff, -17)

def breath(r, T, inhale=False, form=((620, .5, 1.), (1500, .4, .45), (2700, .35, .2)), shape=(.35, .65)):
    """气声：口腔共振上的一口气"""
    t = tax(T); up, dn = shape[0] * T, shape[1] * T
    e = np.where(t < up, np.sin(np.pi / 2 * np.clip(t / up, 0, 1)), np.sin(np.pi / 2 * np.clip((T - t) / dn, 0, 1))) ** 1.4
    def A(f, x):
        k = 1 + (.22 if inhale else -.12) * (x / T)
        return sum(a * oct_(f, c * k, w) for c, w, a in form) * np.interp(x, t, e)
    return paint(T, A, f'气{r.integers(1 << 30)}', 512)

def bubbles(T, rate, r, f_lo, f_hi, rise=.25):
    """水泡和水滴：气泡缩小时音高往上走"""
    n = ns(T); y = np.zeros(n); rate = np.broadcast_to(rate, n)
    for i in np.nonzero(r.random(n) < rate / SR)[0]:
        f = np.exp(r.uniform(np.log(f_lo), np.log(f_hi))); d = r.uniform(5, 14) / f; m = min(int(d * 7 * SR), n - i)
        t = np.arange(m) / SR
        y[i:i + m] += np.sin(2 * np.pi * f * (t + rise * t * t / (d * 7))) * np.exp(-t / d) * np.minimum(1, t / .0006) * r.uniform(.2, 1) ** 2
    return y

def mix(T, *parts):
    """(时刻, 声音) 叠成一段"""
    y = np.zeros(ns(T))
    for t, x in parts: add_at(y, x, t)
    return y


# ───────────────────────── 1 氛围 ─────────────────────────
def ambience(D):
    s, k = S, K
    # 风：几层不同高低的气流各自慢慢起伏。身后响之前收一下，让那一脚听得见
    vol = curve([(0, -40), (k['脚步'][1], -38), (k['脚步'][-1], -39), (k['停住'], -41.5), (k['身后响'] - .1, -48), (k['回头转'], -46), (k['翻肩'], -42), (k['看见'] + .5, -39.5),
                 (k['起飞'], -38.5), (k['落进人群'], -42), (k['季节'][1][1], -45), (k['季节'][3][1], -45), (k['季节'][3][2], -43), (k['季节'][5][1], -46), (k['主角'][-1][1], -50),
                 (s['拥抱'], -45), (k['走上来'], -43), (k['抱住'] - .2, -47), (k['回抱'], -47), (k['都来'], -44), (k['圆满'], -40), (k['抬头'], -44), (k['门开'], -44), (k['光满'], -46), (END, -52)])
    g = [[slow(f'阵{c}{b}', END, .45 + .15 * b, .35, 1.) for b in range(4)] for c in range(2)]
    fc = [slow(f'风高{c}', END, .3, -.5, .5) for c in range(2)]
    def wind(f, t, c):
        m = 2 ** fc[c](t)
        A = 1.0 * g[0][0](t) * oct_(f, 150, .9) + .55 * g[c][1](t) * oct_(f, 420 * m, .55) + .2 * g[c][2](t) ** 2 * oct_(f, 900 * m, .28)
        A = A + .07 * g[c][3](t) * oct_(f, 5200, .8)                   # 雪粒的细沙沙
        return A * np.minimum(1, (f / 70) ** 2)
    w = paint(END, wind, '风', 4096, 2, 140)
    w /= np.sqrt((w ** 2).mean())
    D.stereo('氛围', w * vol(tax(END)), 0, {'雪地': -12}, '风雪')
    # 雪粒打在门上和围巾上，稀稀落落
    r = rng('雪粒'); t = tax(END)
    snowy = np.maximum(bump(t, -.5, k['季节'][0][2], .5, 1.2), ramp(t, k['季节'][5][1], k['季节'][5][1] + 1.5) * (1 - .5 * ramp(t, k['光满'], END)))
    D.stereo('氛围', level(lp(grains(END, 55 * snowy, r, kernels(r, 12, 2500, 7500, .0002, .0008, .3), 2.4, True), 8000), -47), 0, None, '雪粒')

    sea = {n + str(i): (a, b) for i, (n, a, b) in enumerate(k['季节'])}
    # 花：鸟在路边树上，镜头开过去
    a, b = sea['花1']
    for i, (u, side, kind) in enumerate([(-.02, 1, 'a'), (.17, -1, 'b'), (.36, 1, 'c'), (.5, -1, 'a'), (.68, 1, 'b'), (.88, -1, 'c')]):
        x = bird(rng(f'鸟{i}'), kind); t0 = a + u * (b - a)
        D.fly('氛围', level(x, -37.5), t0, t0 + len(x) / SR * .55, side * .9, 4., 6., {'雪地': -4, '厅': -14}, '鸟' + kind)
    cu = np.zeros(ns(.9))
    for dt, fr in ((0, 739.99), (.27, 587.33)):                       # 远处的布谷，落在曲子的调里
        q = tax(.24); e = ramp(q, 0, .04) * (1 - ramp(q, .13, .24))
        z = (np.sin(2 * np.pi * fr * (q - .004 * np.exp(-q / .03))) + .12 * np.sin(4 * np.pi * fr * q)) * e
        add_at(cu, z + level(paint(.24, lambda f, x: oct_(f, fr, .15) * np.interp(x, q, e), f'谷{fr}', 512), -22), dt)
    D.place('氛围', level(lp(cu, 1500), -40), a + .55, .5, {'雪地': 0, '厅': -5}, '布谷')
    br = paint(b - a + .8, lambda f, x, c: (oct_(f, 700, .9) + .5 * oct_(f, 2600, .9)) * bump(x, 0, b - a + .8, .5, .6) * (.4 + .6 * g[c][1](x * 3)), '春风', 2048, 2, 150)
    D.stereo('氛围', level(br, -43), a - .4, {'雪地': -10}, '春风')
    # 夏：两只蝉，一左一右，先后甩过去
    a, b = sea['夏2']
    for i, (u, side, fr, rate) in enumerate([(.2, -1, 4300, 128), (.72, 1, 5300, 156)]):
        T = b - a + .5; q = tax(T); r = rng(f'蝉{i}')
        sw = .35 + .65 * (.5 + .5 * np.sin(2 * np.pi * (q * 2.3 + i * .4))) ** 1.5
        x = stickslip(T, rate * (1 + .04 * np.sin(2 * np.pi * 2.3 * q)), [(fr, 9, 1), (fr * 1.31, 9, .5), (fr * .74, 7, .3)], r, .06, .3) * sw * bump(q, 0, T, .35, .3)
        D.fly('氛围', level(lp(x, 7000), -41), a - .3, a + u * (b - a), side, 4.5, 6., {'雪地': -6}, '蝉')
    x = stickslip(b - a, 31 + 0 * tax(b - a), [(3700, 22, 1), (3720 * 2, 20, .1)], rng('蟋'), .05, .2) * (np.sin(2 * np.pi * 3.1 * tax(b - a)) > -.1)
    D.place('氛围', level(lp(x * bump(tax(b - a), 0, b - a, .3, .3), 6000), -46), a, np.linspace(.2, .9, len(x)), {'雪地': -6}, '虫')
    # 暴雨：密的一层，加看得见的大雨点、积水里的水泡，远处一声雷
    a, b = sea['暴雨3']; T = b - a + .75; q = tax(T); r = rng('雨'); e = ramp(q, .0, .45) * (1 - ramp(q, T - .7, T))
    bed = paint(T, lambda f, x, c: (oct_(f, 1500, 1.5) + .35 * oct_(f, 6000, .8)) * np.interp(x, q, e) * (.8 + .2 * g[c][2](x * 4)), '雨幕', 1024, 2, 100)
    drops = tame(lp(grains(T, 1500 * e, r, kernels(r, 26, 600, 5200, .0004, .003, .8), 1.9, True), 7000), 3.4)
    sway = np.stack([1 + .3 * np.sin(q * 2.4), 1 - .3 * np.sin(q * 2.4)])
    D.stereo('氛围', (level(bed, -37.5) + level(drops, -37.5)) * sway, a - .15, {'雪地': -9}, '暴雨')
    for side in (-1, 1):
        D.place('氛围', level(bubbles(T, 22 * e, r, 600, 2300) * e, -40), a - .15, side * np.linspace(.2, 1, ns(T)), {'雪地': -8})
    T = 2.7; lump = rng('雷').random(9)
    def boom(f, x):
        e = sum((.45 + .55 * lump[i]) * np.exp(-np.maximum(x - .24 * i * (.7 + .5 * lump[-i - 1]), 0) / (.14 + .03 * i)) * (x > .24 * i * (.7 + .5 * lump[-i - 1])) * .74 ** i for i in range(8))
        return e * (oct_(f, 75, .8) + .5 * oct_(f, 210, .6) * np.exp(-x / .8)) * np.minimum(1, x / .05) * (1 - ramp(x, 1.5, 2.7))
    D.stereo('氛围', level(np.stack([paint(T, boom, '雷L'), paint(T, boom, '雷L')]) * .8 + np.stack([paint(T, boom, '雷a'), paint(T, boom, '雷b')]) * .4, -27.5), a + .12, {'厅': -9}, '远雷')
    # 落叶：一片一片地刮过去，不是一层平的沙沙
    a, b = sea['落叶4']; r = rng('叶'); kern = kernels(r, 16, 1400, 6500, .0003, .0016, .35)
    for i in range(15):
        t0 = a - .1 + (b - a - .3) * (i + r.uniform(0, .9)) / 15; T = r.uniform(.25, .7); q = tax(T); u = r.uniform(5, 13)
        e = np.sin(np.pi * q / T) ** 1.2 * (.3 + .7 * (np.interp(q, np.linspace(0, T, int(u * T) + 4), r.random(int(u * T) + 4)) > .4))
        x = tame(lp(grains(T, 420 * uniform_filter1d(e, 300), r, kern, 1.8), 6500), 3.4); p = r.choice([-1, 1])
        D.place('氛围', level(x, r.uniform(-44, -36)), t0, p * np.linspace(-.15, 1, len(x)), {'雪地': -8}, '落叶' if i % 4 == 0 else None)
    lw = paint(b - a + 1, lambda f, x, c: (oct_(f, 480, .6) + .3 * oct_(f, 2400, .8)) * bump(x, 0, b - a + 1, .6, 1.) * (.25 + .75 * g[c][2](x * 2.2 + 3)), '秋风', 2048, 2, 150)
    D.stereo('氛围', level(lw, -40), a - .3, {'雪地': -10}, '秋风')

def bird(r, kind):
    def syl(T, pts, a=1.):
        q = tax(T); u = q / T; f = np.interp(u, np.linspace(0, 1, len(pts)), pts); f = uniform_filter1d(f, ns(T / 6) + 1, mode='nearest')
        ph = 2 * np.pi * np.cumsum(f * (1 + .006 * np.sin(2 * np.pi * 38 * q))) / SR
        return (np.sin(ph) + .1 * np.sin(2 * ph + 1)) * np.sin(np.pi * u) ** 1.3 * a
    y = np.zeros(ns(.95)); j = lambda: r.uniform(.96, 1.04)
    if kind == 'a':     # 山雀：两个音来回
        for i in range(3):
            add_at(y, syl(.1, [3500 * j(), 3350]), .24 * i); add_at(y, syl(.12, [2650 * j(), 2560], .9), .24 * i + .115)
    elif kind == 'b':   # 柳莺：一串往下滑，尾巴一挑
        for i in range(5): add_at(y, syl(.07, [3900 - 230 * i, 3000 - 160 * i], .6 + .1 * i), .085 * i * j())
        add_at(y, syl(.16, [2200, 2500, 3100]), .46)
    else:               # 小麻雀：短短两三声
        for i, d in enumerate((0, .17, .29)): add_at(y, syl(.06, [2700 * j(), 3500, 2900 * j()], .8), d)
    return y


# ───────────────────────── 2 音效 ─────────────────────────
def effects(D):
    k = K; P = lambda n, x, t, pan=0., wet=None: D.place('音效', x, t, pan, wet or {'雪地': -9}, n)
    # 门口：五脚，一脚比一脚沉，拖得一脚比一脚长
    for i, t0 in enumerate(k['脚步']):
        r = rng(f'脚{i}'); u = i / max(len(k['脚步']) - 1, 1)
        x = snow_step(r, .9 + .35 * u, .75 + .5 * u, r.uniform(.7, 1.4))
        P(f'拖步{i + 1}', level(x, -28.5 + r.uniform(-1.2, 1.) + 1.5 * u), t0 - PRE, -.28 + .26 * u + (.07 if i % 2 else -.07))
    # 手搭上门把：陶土手碰到铜把手，门板跟着轻轻应一下
    r = rng('门把')
    wood = modal([118, 196, 305, 470, 760], [.16, .13, .09, .06, .04], [1, .8, .55, .3, .15], .4, .004, r)
    brass = modal([1130, 1840, 2790, 3950], [.22, .16, .1, .06], [.5, .4, .2, .1], .4, .0012, r)
    P('手碰门把', level(mix(.7, (0, level(wood, -20)), (0, level(brass, -33)), (.055, level(brass, -39)), (.02, level(cloth(r, .3), -36))), -25), k['手搭门'], .06)
    P('叹气', level(breath(r, .62, form=((520, .5, 1), (1300, .45, .35))), -40), k['停住'] - .02, .02)
    # 门缝里的嗡鸣：光在里面，暖的，和曲子同一个调
    hum = curve([(0, -58), (k['脚步'][1], -49), (k['手搭门'], -43), (k['回头转'], -46), (k['翻肩'], -52), (k['起飞'], -75), (k['都来'], -75), (k['抬头'], -56), (k['手推门'], -44), (k['门开'], -42), (k['光满'], -40), (k['出字'], -46), (END, -60)])
    A = lambda f, x, c: sum(a * oct_(f, fr, .012) for fr, a in ((110, 1), (146.83, .8), (220, .5), (293.66, .3), (440, .16), (587.3, .08))) + .012 * oct_(f, 260, .7)
    h = paint(END, A, '嗡', 16384, 2, 180); h /= np.sqrt((h ** 2).mean())
    D.stereo('音效', h * hum(tax(END)), 0, {'厅': -10}, '门缝嗡鸣')
    # 身后一声踩雪：在后面，闷一点，偏一侧
    r = rng('身后'); x = snow_step(r, .8, 0, 1.5)
    P('身后踩雪', level(lp(x, 2800, 1), -29.5), k['身后响'] - PRE, -.42, {'雪地': -3, '厅': -13})
    P('回头衣服', level(cloth(rng('回头'), .55), -33), k['回头转'] - .08, np.linspace(.1, -.25, ns(.55)))
    P('鞋碾雪', level(snow_step(rng('碾'), .3, .3, .8), -34), k['回头转'] + .28 - PRE, .05)
    # 翻肩：一股气流从右耳擦过去到左边，低处有一下失重
    a, b = k['翻肩'], k['亮开']; T = b - a + .7; q = tax(T); pk = (k['看见'] - a + .12) / T
    e = lambda x: np.where(x / T < pk, (x / T / pk) ** 2.2, np.exp(-np.maximum(x / T - pk, 0) * 5)) * (1 - ramp(x, T - .3, T))
    x = paint(T, lambda f, x: e(x) * (oct_(f, 260 + 520 * e(x), .7) + .3 * oct_(f, 1900, .8) * e(x)), '翻', 1024)
    P('翻肩气流', level(x, -28.5), a - .1, .75 * np.cos(np.pi * np.clip(q / (T * .75), 0, 1)), {'雪地': -6, '厅': -14})
    P('围巾一抖', level(cloth(rng('抖'), .3, 1, 1500), -34), k['看见'] - .1, -.3)
    # 飞：速度多大风多大，掉头那一下风停半拍，再俯冲
    a, b, c_ = k['起飞'], k['掉头'], k['落进人群']; T = c_ - a + 1.0; r = rng('飞')
    sp = PchipInterpolator([0, .35, (b - a) * .7, b - a, (b + c_) / 2 - a + .05, c_ - a, T], [0, .35, 1, .32, .95, .55, 0])
    fl = [slow(f'飞抖{i}', T, 9, .65, 1) for i in range(2)]
    x = paint(T, lambda f, x, c: (sp(x) ** 1.4 * fl[c](x)) * (oct_(f, 170 + 420 * sp(x), .75) + .22 * sp(x) * oct_(f, 1700, .9)), '飞风', 1024, 2, 160)
    pan = np.sin(np.pi * np.clip((tax(T) - (b - a) + .45) / .9, 0, 1)) * .45
    D.stereo('音效', level(x, -29.5) * np.stack([1 - pan, 1 + pan]), a, {'雪地': -8, '厅': -18}, '飞行的风')
    # 穿过人群：身边的人一个个擦过去，很轻
    r = rng('擦肩'); h = [t for _, t in k['主角']]
    for i, t0 in enumerate(np.arange(c_ + .25, h[8], .47)):
        t0 += r.uniform(-.1, .1); T = r.uniform(.28, .4)
        x = paint(T, lambda f, x: oct_(f, r_f, .8) * np.sin(np.pi * np.minimum(x / T, 1)) ** 2, f'擦{i}', 512) if (r_f := r.uniform(350, 700)) else None
        D.fly('音效', level(x, -36), t0 - T / 2, t0, (-1) ** i * .95, 1.2, 7., {'雪地': -10})
    heroes(D)
    hug(D)
    door(D)

def stage():
    """问 crowd.py：每个主角站在路的哪边、镜头经过时他的动作演到第几秒。动作改了、换了位置，声音跟着走"""
    out = {n: (t, 主角左右.get(n, .4), 1., None) for n, t in K['主角']}
    try:
        import importlib
        Q = importlib.import_module('crowd')
        for a in Q.ACT: Q.ACT[a] = lambda c: None          # 只要时间，不画人
        for n, t in K['主角']:
            i = Q.BY[n]; c1, c0 = (float(Q.day(None, i, t - d, 0, 2).t) for d in (0, 1))
            out[n] = (t, float(np.sign(Q.LAT[i])), c1 - c0, c1)
    except Exception as e:
        print('crowd.py 这会儿读不进来，改从 days.csv 按 act.Ctx 的算法推动作时刻：', repr(e)[:90])
        import csv
        with open(DAYS, encoding='utf-8-sig') as fi:
            by = {q['动作']: i for i, q in enumerate(csv.DictReader(fi)) if q['近景'] == '主'}
        for n, t in K['主角']:
            if n in by:
                g = np.random.default_rng(1001 + by[n]); s0 = g.random(); v = .92 + .16 * g.random(8)[0]; out[n] = (t, 主角左右.get(n, .4), v, t * v + s0 * 10)
    return out

def heroes(D):
    ST = {n: (t, sd, v, c if c is not None else None) for n, (t, sd, v, c) in stage().items()}
    near = lambda d: db(np.interp(d, [-1.5, -.9, -.3, 0, .25, .7], [-12, -6, -1, 0, -2, -10]))       # 离镜头多远
    side = lambda d: np.interp(d, [-1.5, -.6, 0, .3, .7], [.1, .28, .5, .8, .95])
    def P(n, x, t, who, wet=None):
        t0, sd, _, _ = ST[who]; d = t - t0 + np.arange(len(x)) / SR
        D.place('音效', x * near(d) * db(1.5), t, sd * side(d), wet or {'雪地': -8}, n)
    def when(who, T, u, lo=-1.3, hi=.4):
        """动作循环 T 秒，第 u 秒那一下，在镜头经过前后落在片子的哪几个时刻"""
        t0, _, v, c = ST[who]
        if c is None: return []
        k = np.arange(np.floor((c + v * lo - u) / T), np.ceil((c + v * hi - u) / T) + 1); t = t0 + (k * T + u - c) / v
        return [float(x) for x in t if t0 + lo <= x <= t0 + hi]
    def ev(n, who, T, u, x, wet=None, main=False, lo=-1.3, hi=.4):
        """把声音钉在动作的那一下上。main: 这一下没赶上镜头，就放在经过的时刻，保证每个人都有自己的声音"""
        ts = when(who, T, u, lo, hi) or ([ST[who][0] - .12] if main else [])
        for t in ts: P(n, x, t, who, wet)
        return ts
    def seg(who, lo=-1.3, hi=.6):
        t0, _, v, c = ST[who]; d = np.arange(ns(lo), ns(hi)) / SR; return t0 + lo, (c if c is not None else 0.) + v * d, d
    has = lambda n: n in ST

    if has('run_train'):      # 赶地铁：一脚鞋一脚袜子，啪、噗、啪、噗；掉了的鞋在后面一下下弹；车门泄气
        w = 'run_train'; r = rng('地铁')
        slap = lambda h=.0011: modal([210, 385, 640, 1120, 1900], [.05, .045, .04, .03, .02], [1, .8, .6, .35, .2], .16, h, r)
        for u in (0., .5): ev('跑步', w, 1 / 2.3, u / 2.3, level(slap(), -34) if u == 0 else level(modal([150, 260, 430], [.05, .04, .03], [1, .6, .3], .16, .004, r), -34), {'隧道': -5})
        for t in when(w, np.pi / 5.2, 0., -1.2, .35):
            a = 1 - ((ST[w][3] + (t - ST[w][0]) * ST[w][2]) % 1.9) / 1.9; P('鞋掉地', level(slap(.0007), -25.5 + 14 * np.log10(max(a, .12))), t, w, {'隧道': -6})
        if ST[w][3] is None: P('鞋掉地', level(mix(.6, (0, slap(.0007)), (.115, slap(.0009) * .55), (.195, slap(.0012) * .3)), -25), ST[w][0], w, {'隧道': -6})
        hiss = paint(.6, lambda f, x: oct_(f, 2600 - 1300 * x, .9) * np.minimum(x / .015, 1) * np.exp(-x / .13), '车门', 512)
        P('车门泄气', level(mix(.9, (0, level(hiss, -20)), (.42, level(modal([72, 118, 190], [.16, .12, .08], [1, .7, .4], .3, .012), -21))), -34), ST[w][0] - .5, w, {'隧道': -3})
    if has('mirror_smile'):   # 练笑：指头把嘴角往上推，吱一声；拍两下脸；真笑出来，玻璃上轻轻一亮
        w = 'mirror_smile'; r = rng('镜子'); T = 4.6
        q = tax(.3); x = stickslip(.3, np.interp(q, [0, .12, .3], [430, 700, 820]), [(780, 4, 1), (1450, 5, .8), (2300, 5, .3)], r, .06, .2) * np.sin(np.pi * q / .3) ** .7
        a = ev('推嘴角', w, T, .46, level(lp(x, 3000), -33), {'楼梯间': -14})
        pat = lambda: modal([340, 610, 980, 1650], [.035, .03, .02, .012], [1, .8, .5, .25], .12, .0022, r) + level(paint(.12, lambda f, x: oct_(f, 1300, .9) * np.exp(-x / .012), f'拍{r.integers(1 << 30)}', 256), -24)
        for u in (3.31, 3.55): a += ev('拍脸', w, T, u, level(pat(), -30.5), {'楼梯间': -13})
        a += ev('镜子一亮', w, T, 3.88, level(modal([1318, 2070, 3010], [.2, .13, .08], [1, .4, .15], .4, .0016, r), -37), {'楼梯间': -9})
        if not a: P('推嘴角', level(lp(x, 3000), -33), ST[w][0] - .15, w, {'楼梯间': -14})
    if has('jump_news'):      # 好消息：手机嗡嗡两下，蹦起来，落地弹一下
        w = 'jump_news'; r = rng('好消息'); T = 2.4; q = tax(.32)
        bz = stickslip(.32, 158 + 6 * np.sin(q * 60), [(160, 9, 1), (330, 7, .7), (690, 6, .35), (1300, 5, .12)], r, .04, .25) * (bump(q, 0, .12, .02, .03) + bump(q, .165, .31, .02, .04))
        ev('手机震', w, T, .10, level(bz, -31))
        up = paint(.42, lambda f, x: oct_(f, 420 * 2 ** (2.2 * x / .42), .6) * np.sin(np.pi * np.minimum(x / .42, 1)) ** 1.5, '跳', 512)
        ev('跳起', w, T, .76, level(up, -30) + level(cloth(r, .42, 1, 1300), -34), lo=-1.6)
        land = lambda: mix(.6, (0, soft_thump(r, .7)), (.03, soft_thump(r, .6) * .8), (0, level(modal([240, 430, 720], [.04, .03, .02], [1, .6, .3], .15, .002, r), -20)), (.01, level(cloth(r, .25), -26)))
        ev('落地', w, T, 1.39, level(land(), -24), main=True, lo=-1.6); ev('又弹一下', w, T, 1.77, level(land(), -29))
    if has('noodle_burn'):    # 煮面：锅里咕嘟，手一碰滋啦，锅耳朵磕回去，倒吸气，单脚蹦
        w = 'noodle_burn'; r = rng('煮面'); T = 4.2; t0, ct, d = seg(w); n = len(d)
        P('锅咕嘟', level(bubbles(n / SR, 60 * bump(d, -1.2, .6, .5, .5), r, 260, 850, .35)[:n], -34), t0, w)
        e = lambda x: np.minimum(x / .01, 1) * (np.exp(-x / .09) + .35 * np.exp(-x / .3)) * (1 - ramp(x, .6, .8)); q = tax(.8)
        sz = paint(.8, lambda f, x: e(x) * (oct_(f, 3300, .8) + .5 * oct_(f, 1300, .8)), '滋', 512)
        sz = level(sz, -20) + level(grains(.8, 1100 * e(q), r, kernels(r, 14, 1300, 6000, .0002, .0014, .4), 1.7) * e(q) ** .5, -21)
        ts = ev('滋啦', w, T, 1.12, level(lp(sz, 6500), -27), main=True)
        for t in ts:
            P('锅磕一声', level(modal([540, 905, 1370, 2210, 3300], [.3, .26, .2, .13, .08], [.8, 1, .7, .4, .18], .5, .0012, r), -32), t + .14, w)
            P('倒吸气', level(breath(r, .26, True, ((1900, .4, .8), (4000, .45, .7)), (.8, .2)), -35), t + .42, w)
        for k_ in (1, 2): ev('单脚蹦', w, T, 2.0 + k_ / 2.6, level(modal([165, 290, 470], [.05, .04, .03], [1, .6, .3], .16, .003, r), -32))
    if has('rain_run'):       # 雨里猛跑：一步一个水花，雨点敲在头顶的包上
        w = 'rain_run'; r = rng('雨里跑'); T = 1 / 4.7
        for t in when(w, T, (-.5 / (2 * np.pi * 2.35)) % T, -1.25, .45):
            sp = paint(.3, lambda f, x: oct_(f, 900 + 1500 * x / .3, 1.) * np.minimum(x / .008, 1) * np.exp(-x / .05), f'水{r.integers(1 << 30)}', 512)
            P('踩水', level(level(sp, -20) + level(bubbles(.3, 90 * np.exp(-tax(.3) / .1), r, 500, 1700), -25) + level(np.pad(modal([130, 230, 390], [.05, .04, .03], [1, .7, .4], .15, .004, r), (0, ns(.15))), -23), -29 + r.uniform(-2, 1)), t, w)
        kb = [modal([f, f * 1.62, f * 2.5], [.028, .02, .013], [1, .6, .3], .06, .0012) for f in (240, 310, 390, 480)]; t0, ct, d = seg(w)
        P('雨敲包', level(grains(len(d) / SR, 65 * bump(d, -1.2, .6, .5, .4), r, kb, 2.4), -33), t0, w)
    if has('first_done'):     # 歪凳子：跳上去一声笃，吱呀吱呀晃，越晃越小——没塌
        w = 'first_done'; r = rng('凳子'); T = 4.8
        knock = lambda h=.0012: modal([172, 335, 610, 1040, 1720], [.09, .075, .055, .035, .02], [.8, 1, .7, .4, .2], .22, h, r)
        def creak(up, L=.17):
            q = tax(L); f0 = np.interp(q / L, [0, .4, 1], [70, 118, 150] if up else [140, 105, 66])
            return lp(stickslip(L, f0, [(410, 9, 1), (735, 11, .9), (1240, 12, .6), (1980, 10, .2)], r, .22, .5) * np.sin(np.pi * np.minimum(q / L, 1)) ** .6, 3400)
        a = ev('站上去', w, T, 1.36, level(knock(.003), -24), {'雪地': -6})
        for i in range(4):
            v = .10 + .33 * i; a += ev('吱呀', w, T, 1.36 + v, level(creak(i % 2 == 0), -28 - 3.4 * i), {'雪地': -6})
        for u in (.17, .51): ev('按两下', w, T, u, level(creak(True, .12), -33), {'雪地': -6})
        for i in range(3): a += ev('凳子上蹦', w, T, 3.12 + (i + 1) / 3.2, level(np.pad(knock(.003), (0, ns(.02))) + level(np.pad(creak(i % 2 == 0, .13), (0, ns(.22 + .02) - ns(.13))), -13), -28), {'雪地': -6})
        ev('跳下来', w, T, 4.44, level(soft_thump(r, .7), -28))
        if not a:
            t = ST[w][0] - .2; P('站上去', level(knock(.003), -24), t, w); P('吱呀', level(creak(True), -28), t + .1, w); P('吱呀', level(creak(False), -31), t + .42, w)
    if has('cake_alone'):     # 一个人的蛋糕：烛火晃着，吸口气，呼——灭了，烛芯最后一丝响
        w = 'cake_alone'; r = rng('蛋糕'); T = 4.6; t0, ct, d = seg(w); fl = slow('烛', len(d) / SR, 14, 0, 1); L = .5
        lit = np.where((ct % T < 2.2) | (ct % T > 4.3), 1., 0.); lit = uniform_filter1d(lit, ns(.03)) * bump(d, -1.2, .6, .4, .3)
        P('烛火', level(paint(len(d) / SR, lambda f, x: oct_(f, 210, .7) * fl(x) ** 2 * np.interp(x, d - d[0], lit), '烛', 512), -41) if lit.max() > .05 else np.zeros(ns(.1)), t0, w)
        bl = paint(L, lambda f, x: np.minimum(x / .05, 1) ** 1.5 * (1 - ramp(x, .24, L)) * (oct_(f, 520, .8) + .4 * oct_(f, 1700, .7)) * (.75 + .25 * fl(x * 2)), '吹', 512)
        for t in ev('吹蜡烛', w, T, 2.10, level(bl, -31.5), main=True):
            P('吸口气', level(breath(r, .3, True, ((800, .45, 1), (1900, .4, .4)), (.7, .3)), -38), t - .42, w)
            P('烛芯', level(lp(grains(.35, 260 * np.exp(-tax(.35) / .12), r, kernels(r, 8, 1800, 5000, .0002, .0008, .3), 2.), 5500), -42), t + .3, w)
    if has('box_out'):        # 抱纸箱：叹口气，往上一颠，里面的杯子和笔碰着响，再往下走一级
        w = 'box_out'; r = rng('纸箱'); T = 4.8
        box = modal([92, 148, 236, 372, 560], [.1, .085, .06, .045, .03], [1, .9, .6, .35, .2], .35, .005, r)
        mug = lambda: modal([1490, 2380, 3550], [.13, .09, .05], [1, .4, .15], .2, .0009, r); pen = lambda: modal([690, 1260, 2150], [.04, .03, .02], [1, .7, .35], .1, .0006, r)
        cr = stickslip(.3, 46 + 40 * tax(.3), [(520, 4, 1), (980, 4, .6)], r, .5, .8) * np.sin(np.pi * tax(.3) / .3)
        jig = mix(.9, (0, level(box, -18)), (.03, level(pen(), -30)), (.06, level(mug(), -31)), (.115, level(pen(), -33)), (.15, level(mug(), -36)), (.05, level(cr, -31)))
        shoe = lambda: modal([125, 215, 380, 690, 1150], [.08, .06, .045, .03, .018], [1, .8, .5, .3, .15], .2, .0025, r)
        rat = mix(.5, (0, level(shoe(), -20)), (.05, level(pen(), -33)), (.09, level(mug(), -37)))
        a = ev('纸箱颠一下', w, T, 3.50, level(jig, -24)); b = ev('下台阶', w, T, .70, level(rat, -28)); b += ev('下台阶', w, T, 4.04, level(rat, -28))
        ev('叹口气', w, T, 2.62, level(breath(r, .5, form=((520, .5, 1), (1300, .45, .35))), -35))
        if not a: P('纸箱里轻响', level(jig, -26), ST[w][0] - .1, w)
    if has('desk_sleep'):     # 加班睡着：轻轻的鼾，鼻涕泡啪地破了，惊醒，敲两下键盘，一头栽回去；墙上的钟一直走
        w = 'desk_sleep'; r = rng('睡'); T = 4.6; asleep = lambda t: (lambda u: u < 2.68 or u > 4.4)((ST[w][3] + (t - ST[w][0]) * ST[w][2]) % T) if ST[w][3] is not None else True
        L = .62; q = tax(L); sn = breath(r, L, True, ((330, .45, 1), (820, .45, .5), (1900, .4, .12)), (.6, .4)) * (.35 + .65 * (.5 + .5 * np.sin(2 * np.pi * np.cumsum(27 + 6 * q) / SR)) ** 1.6)
        n_ = 0
        for t in when(w, 1.45, .66) or [ST[w][0] - .3]:
            if asleep(t + .3): P('轻鼾', level(sn, -30), t, w, {'隧道': -10}); n_ += 1
        for t in when(w, 1.45, 1.38):
            if asleep(t + .3): P('呼气', level(breath(r, .55, form=((480, .5, 1), (1150, .4, .3))), -36), t, w, {'隧道': -10})
        pop = modal([620, 1180], [.02, .012], [1, .5], .06, .0009) + level(paint(.06, lambda f, x: oct_(f, 1800, .8) * np.exp(-x / .006), '泡', 256), -20)
        for t in ev('泡破了', w, T, 2.71, level(pop, -31)): P('惊醒', level(breath(r, .2, True, ((900, .4, 1), (2100, .4, .5)), (.7, .3)), -35), t + .06, w); P('椅子一响', level(cloth(r, .3, 1, 1200), -35), t + .05, w)
        for u in (3.21, 3.48, 3.72): ev('敲键盘', w, T, u, level(modal([310, 820, 1900, 2900], [.018, .014, .01, .006], [.8, 1, .6, .2], .06, .0007, r), -33), {'隧道': -10})
        ev('栽回去', w, T, 4.35, level(modal([105, 176, 290, 470, 800], [.13, .1, .07, .045, .03], [1, .9, .6, .35, .18], .4, .005, r), -26), {'隧道': -8})
        for i in range(4): P('钟', level(modal([890, 1710, 2900], [.03, .022, .012], [1, .6, .25], .07, .0007, r), -40 - (i % 2) * 2), ST[w][0] - 1.05 + .5 * i, w, {'隧道': -6})
    if has('phone_home'):     # 给家里打电话：听筒里那头很小很小的说话声，听不出字
        w = 'phone_home'; r = rng('电话')
        ev('那头说话', w, 4., 1.42, level(murmur(r), -40), main=True, lo=-1.35, hi=.1)
        ev('笑收住', w, 4., 2.75, level(breath(r, .5, form=((500, .5, 1), (1250, .4, .3))), -38))
    if has('stairs_cry'):     # 楼梯间：三下短的吸气，一口抖着的呼出来，跟着肩膀走。别的声音都让开
        w = 'stairs_cry'; r = rng('楼梯'); G = 0
        sniff = lambda L, s: breath(r, L, True, ((950, .4, 1), (2100, .35, .6), (3400, .4, .2)), s)
        for u, L, g in ((.0, .15, -32), (.24, .16, -29), (.48, .22, -30)):
            G += len(ev('吸鼻子', w, 1.7, u, level(sniff(L, (.7, .3)), g), {'楼梯间': -5}, lo=-1.0, hi=.7))
        L = .75; q = tax(L); sh = breath(r, L, False, ((560, .5, 1), (1400, .4, .3)), (.2, .8)) * (.55 + .45 * np.abs(np.sin(13 * q)))
        ev('抖着呼气', w, 1.7, .8, level(sh, -37), {'楼梯间': -4}, lo=-1.0, hi=.8)
        if not G: P('吸鼻子', level(mix(.6, (0, sniff(.13, (.7, .3))), (.2, sniff(.24, (.75, .25)))), -30), ST[w][0], w, {'楼梯间': -5})

def murmur(r):
    """电话那头：有声调起伏、有元音变化，但听不出说什么"""
    T = .78; q = tax(T)
    f0 = np.interp(q, [0, .1, .2, .3, .42, .55, .7, T], [205, 238, 214, 226, 262, 236, 196, 180])
    e = uniform_filter1d(np.interp(q, [0, .03, .13, .17, .2, .33, .37, .41, .62, T], [0, .9, .8, .2, .8, .75, .25, 1, .7, 0]), ns(.012))
    ph = np.cumsum(f0) / SR; saw = 2 * (ph % 1) - 1; y = np.zeros(len(q)); hop = ns(.01)
    F1 = np.interp(q, [0, .15, .3, .5, T], [420, 640, 480, 700, 430]); F2 = np.interp(q, [0, .15, .3, .5, T], [1700, 1250, 1900, 1200, 1050])
    w = np.hanning(2 * hop); L = 2 * hop
    for i in range(0, len(q) - L, hop):      # 逐小段换共振
        X = np.fft.rfft(saw[i:i + L] * w, 2048); f = np.fft.rfftfreq(2048, 1 / SR)
        h = np.fft.irfft(X * (oct_(f, F1[i], .22) + .4 * oct_(f, F2[i], .14) + .1 * oct_(f, 2700, .2)), 2048)[:L]
        y[i:i + L] += h
    return bpf(y * e, 380, 2600)

def hug(D):
    k = K; P = lambda n, x, t, pan=0., wet=None: D.place('音效', x, t, pan, wet or {'雪地': -9}, n)
    r = rng('擦眼睛')
    P('袖子擦眼睛', level(mix(.8, (0, level(cloth(r, .3), -22)), (.33, level(cloth(r, .24), -25))), -34), k['擦眼睛'], .12)
    P('吸一下鼻子', level(breath(r, .2, True, ((1000, .4, 1), (2200, .35, .5)), (.75, .25)), -36), (k['擦眼睛'] + k['走上来']) / 2 + .1, .12)
    # 走上来：第一步犹豫，后面越走越快，越走越近
    a, b = k['走上来'], k['抱住']; u = np.array([.03, .33, .57, .77, .93])
    for i, x in enumerate(u):
        P(f'走上来{i + 1}', level(snow_step(rng(f'上{i}'), .5 + .1 * i, .35 if i == 0 else 0, 1.), -34.5 + 1.5 * i), a + x * (b - a) - PRE, .3 * (1 - x) + (.05 if i % 2 else -.05))
    # 抱住：软软一声闷，衣服贴上，被撞出来的一口气
    r = rng('抱住')
    P('抱住', level(soft_thump(r, 1.25), -19.5), b, 0, {'雪地': -8, '厅': -16})
    P('衣服贴上', level(cloth(r, .75, 1, 1500), -30), b - .03, np.linspace(-.12, .15, ns(.75)))
    P('一口气', level(breath(r, .4, form=((600, .5, 1), (1450, .4, .35)), shape=(.15, .85)), -37), b + .07, -.05)
    # 愣一下，慢慢回抱
    P('回抱衣服', level(cloth(r, 1.0, 1, 1300), -31), k['回抱'] - .1, np.linspace(.15, -.15, ns(1.0)))
    P('手落到背上', level(soft_thump(r, .75), -26), k['回抱'] + .5, -.08)
    P('第二个', level(soft_thump(r, 1.), -23) + level(np.pad(cloth(r, .5), (0, ns(.3))), -34), k['第二个'], .4)
    P('第三个', level(soft_thump(r, 1.), -23.5) + level(np.pad(cloth(r, .5), (0, ns(.3))), -34), k['第三个'], -.42)
    c0, c1 = k['都来'], k['圆满']
    for i in range(13):
        t0 = c0 + (c1 - c0 - .5) * ((i + r.random()) / 13) ** .9
        P('又一个' if i == 0 else None, level(soft_thump(r, r.uniform(.8, 1.2)), r.uniform(-31, -26)), t0, r.uniform(-.8, .8))
        P(None, level(cloth(r, r.uniform(.4, .8), 1, r.uniform(1100, 2000)), r.uniform(-41, -36)), t0 - .05, r.uniform(-.8, .8))
    P('收紧', level(cloth(r, 1.1, .7, 900), -31), k['收紧'] - .1); P(None, level(soft_thump(r, 1.6), -23), k['收紧'] + .1)
    # 365 双脚围过来：由疏到密，由远到近，最后停下
    r = rng('人潮'); pool = [snow_step(rng(f'池{i}'), .5, .25 * (i % 3 == 0), 1.) for i in range(22)]
    pool = [level(p, -20) for p in pool]; far = [lp(p, 1500, 1) for p in pool]
    a, b = k['回抱'] - .35, k['圆满'] - .15
    u = r.beta(2.5, 1.9, 365); u.sort()
    for i, v in enumerate(u):
        near = r.random(); j = r.integers(len(pool)); x = (pool if near > .55 else far)[j]
        if r.random() < .6: x = np.interp(np.arange(0, len(x), s_ := r.uniform(.86, 1.18)), np.arange(len(x)), x)
        off = PRE / s_ if len(x) != len(pool[j]) else PRE
        g = -29.5 + 9 * near - 5 * abs(v - .55) - (7 if v < .2 else 0)
        D.place('音效', x * db(g), a + v * (b - a) - off, r.uniform(-1, 1), {'雪地': -10 + 5 * (1 - near)}, '人潮脚步' if i % 60 == 0 else None)
    # 心跳：抱住才有，两声一组，越来越安稳，圆满之后淡掉
    t0, n = k['抱住'] + .62, 0
    while t0 < k['圆满'] + .7:
        g = .55 + .45 * ramp(t0, k['抱住'], k['都来']); g *= 1 - .8 * ramp(t0, k['圆满'] - .3, k['圆满'] + .8)
        for dt, a_, f in ((0, 1., 52), (.29, .6, 61)):
            q = tax(.3); y = (np.sin(2 * np.pi * (f * q + 14 * .02 * (1 - np.exp(-q / .02)))) + .32 * np.sin(2 * np.pi * f * 2.02 * q + .5) + .14 * np.sin(2 * np.pi * f * 3.1 * q)) * np.exp(-q / .06) * ramp(q, 0, .016)
            D.place('音效', y * db(-21.5) * a_ * g, t0 + dt, 0, {'雪地': -14}, '心跳' if dt == 0 else None)
        n += 1; t0 += .88 + .025 * n

def door(D):
    k = K; P = lambda n, x, t, pan=0., wet=None: D.place('音效', x, t, pan, wet or {'雪地': -9}, n)
    r = rng('推门')
    P('抬头衣服', level(cloth(r, .5), -36), k['抬头'], 0)
    P('深吸一口', level(breath(r, .75, True, ((700, .5, 1), (1700, .4, .4)), (.7, .3)), -36), k['抬头'] + .3)
    lat = lambda h: modal([640, 1210, 1960, 2940], [.07, .06, .045, .03], [.7, 1, .5, .2], .2, h, r)
    wood = modal([96, 158, 246, 395, 640], [.2, .16, .11, .07, .045], [1, .85, .6, .35, .2], .5, .005, r)
    P('门锁', level(mix(.7, (0, level(lat(.0011), -25)), (.105, level(lat(.0016), -28)), (.11, level(wood, -20))), -24), k['手推门'], .03)
    T = min(.62, k['光满'] - k['门开']); q = tax(T); f0 = 38 + 34 * np.sin(np.pi * q / T * .8) ** 1.5
    x = stickslip(T, f0, [(330, 8, 1), (610, 10, .8), (1050, 10, .35), (1700, 9, .1)], r, .3, .5) * np.interp(q, [0, .06, .3, T], [0, 1, .55, 0])
    P('门轴', level(lp(x, 2400), -33), k['门开'], np.linspace(0, .15, len(x)), {'厅': -10})
    # 光涌出来：先是门缝里往外挤的气，满了之后长长地松开
    a, m = k['门开'], k['光满']; T = END - a; up = m - a
    e = lambda x: np.where(x < up, (np.maximum(x, 0) / up) ** 2.4, np.exp(-np.maximum(x - up, 0) / .55)) * (1 - ramp(x, T - .6, T))
    fl = [slow(f'光抖{c}', T, 5, .75, 1.) for c in range(2)]
    x = paint(T, lambda f, x, c: e(x) * fl[c](x) * (oct_(f, 240 + 520 * e(x), .75) + .4 * oct_(f, 1250, .5) * e(x) + .12 * oct_(f, 4200, .8) * e(x) ** 1.5), '光', 1024, 2, 150)
    D.stereo('音效', level(x, -27.5), a, {'厅': -7}, '光涌出来')
    q = tax(1.9); y = np.sin(2 * np.pi * (43 * q + 16 * .08 * (1 - np.exp(-q / .08)))) * np.exp(-q / .28) * ramp(q, 0, .05)
    P('光到的那一下', level(y, -26), m - .02, 0, {'厅': -10})
    # 很远的钟和烟花
    f = 146.83; q = tax(END - m + 1); r = rng('钟声')
    b_ = sum(a_ * np.sin(2 * np.pi * f * h * (1 + r.normal() * .0006) * q + r.uniform(0, 6)) * np.exp(-6.91 * q / d) for h, a_, d in ((.5, .5, 7), (1, 1, 5), (1.25, .45, 3.2), (1.5, .3, 2.6), (2, .6, 2.2), (2.003, .5, 2.), (3.01, .2, 1.1), (4.1, .1, .6)))
    P('远钟', level(lp(b_ * ramp(q, 0, .02), 900), -33), m, .25, {'厅': -2})
    for i, (dt, p, g) in enumerate(((.42, -.55, 0), (.95, .6, -2), (1.38, -.2, -5))):
        r = rng(f'花{i}'); T = 1.5
        bm = paint(T, lambda f, x: np.minimum(x / .006, 1) * np.exp(-x / .11) * (oct_(f, 95, .8) + .4 * oct_(f, 260, .6)), f'嘭{i}', 512)
        e = bump(tax(T), .12, 1.1, .1, .8); ck = bpf(grains(T, 70 * e, r, kernels(r, 8, 900, 2800, .0008, .003, .5), 1.8), 700, 2600)
        P('远烟花', level(level(bm, -20) + level(np.r_[np.zeros(ns(.31)), bm[:-ns(.31)]], -30) + level(ck, -35), -34 + g), m + dt, p, {'厅': -5, '雪地': -4})


# ───────────────────────── 3 音乐 ─────────────────────────
A4 = 440.
_deg = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def hz(n):
    s = _deg[n[0]] + (1 if '#' in n else 0); o = int(n[-1])
    return A4 * 2 ** ((s - 9) / 12 + (o - 4))

def body_ir():
    """木头箱体的共鸣，给八音盒和拨弦用"""
    r = rng('箱'); L = ns(.09); t = np.arange(L) / SR; h = np.zeros(L)
    for f in (188, 262, 395, 540, 730, 1010, 1380): h += np.sin(2 * np.pi * f * t + r.uniform(0, 1)) * np.exp(-t / r.uniform(.008, .02)) * r.uniform(.5, 1)
    h = h / np.sqrt((h ** 2).sum()) * .55; h[0] += 1
    return h
BODY = body_ir()

def partials(f, spec, T, r, det=.0004):
    """spec: [(倍数, 幅度, 衰减到 -60dB 的秒数)]，每个泛音两根略微不齐的弦。先粗后细两级指数相乘，快"""
    sk, ak = [], []
    for h, a, d in spec:
        fr = f * h
        if fr > 9000 or a < 1e-4: continue
        ph = r.uniform(-.4, .4)
        for g, w in ((.6, det * r.normal()), (.4, -det * r.uniform(.5, 1.5))):
            sk.append(-6.91 / d + 2j * np.pi * fr * (1 + w)); ak.append(a * g * np.exp(1j * ph))
    sk, ak = np.array(sk)[:, None] / SR, np.array(ak)[:, None]; B = 1024; m = -(-ns(T) // B)
    E1 = (ak * np.exp(sk * B * np.arange(m))).T; E2 = np.exp(sk * np.arange(B))
    y = (E1.real @ E2.imag + E1.imag @ E2.real).ravel()[:ns(T)]
    return y * (1 - ramp(tax(T), T * .8, T))

def felt(note, v=.5, T=4.5, r=None):
    """毡琴：琴槌裹着毡，起音软，先快后慢两段衰减，能听到一点槌子落下的布声"""
    f = hz(note); B = .00012 * (f / 220) ** 1.3; cut = 520 + 1500 * v + f * .8; sp = []
    d0 = 7.5 * (220 / f) ** .55
    for n in range(1, 26):
        h = n * np.sqrt(1 + B * n * n); a = abs(np.sin(np.pi * n * .117)) / n ** .75 * np.exp(-(f * h / cut) ** 1.25)
        d = d0 / (1 + (f * h / 1500) ** .9)
        sp += [(h, a * .72, max(d * .32, .12)), (h, a * .28, max(d, .2))]
    y = partials(f, sp, T, r); t = tax(T); at = .004 + .006 * (1 - v)
    y *= ramp(t, 0, at); y /= np.abs(y[:ns(.3)]).max()
    q = tax(.12)
    th = paint(.12, lambda F, x: (oct_(F, 190, .7) + .35 * oct_(F, 620, .7)) * np.minimum(x / .004, 1) * np.exp(-x / .022), f'槌{r.integers(1 << 30)}', 256)
    y[:len(q)] += level(th, -25)
    return y * (.25 + .75 * v)

def mbox(note, v=.5, T=3.2, r=None):
    """八音盒：钢片被拨一下，主音圆、上面一点很快就没的金属亮，再过一层木箱"""
    f = hz(note); d = 2.6 * (587 / f) ** .5
    y = partials(f, [(1, 1, d), (2.002, .12, d * .5), (3.01, .045, d * .28), (5.42, .05, .16), (6.27, .10 * min(1, 700 / f), .11)], T, r, .0007)
    y *= ramp(tax(T), 0, .0022)
    q = tax(.02); tk = bpf(r.normal(size=len(q)) * np.exp(-q / .0025), 900, 3800); y[:len(q)] += level(tk, -26, 'peak')
    y = conv(y, BODY)[:len(y)]
    return y / np.abs(y[:ns(.2)]).max() * (.3 + .7 * v)

def pizz(note, v=.5, r=None):
    """拨弦：短、圆、有木头味，托着节奏"""
    f = hz(note); T = 1.1
    sp = [(n * (1 + 4e-5 * n * n), abs(np.sin(np.pi * n * .19)) / n ** 1.15 * np.exp(-(f * n / (900 + 900 * v)) ** 1.1), .75 * (147 / f) ** .3 / (1 + .3 * (n - 1))) for n in range(1, 18)]
    y = partials(f, sp, T, r) * ramp(tax(T), 0, .003); y = conv(y, BODY)[:len(y)]
    return y / np.abs(y).max() * (.3 + .7 * v)

def pad(note, T, env, bright, r, voices=6):
    """弦乐一样的暖垫：六把琴，各有各的揉弦、音准和呼吸，亮度跟着起伏走"""
    f = hz(note); t = tax(T); M = 4096; ph0 = np.arange(M) / M; out = np.zeros((2, len(t))); n = np.arange(1, int(min(40, 9000 / f)) + 1)
    def table(cut):
        a = 1 / n ** 1.05 * np.exp(-(n * f / cut) ** 1.1) * (1 + .5 * oct_(n * f, 480, .35) + .35 * oct_(n * f, 1150, .3))
        x = (a[:, None] * np.sin(2 * np.pi * n[:, None] * ph0[None] + (n * 1.7 % 1)[:, None])).sum(0); x /= np.sqrt((x ** 2).mean()); return np.r_[x, x[0]]
    dark, lite = table(420 + .6 * f), table(1500 + 1.0 * f)
    e, b = env(t), np.clip(bright(t), 0, 1)
    for v in range(voices):
        vr, vd = r.uniform(4.6, 5.8), r.uniform(.0012, .0028); g = slow(f'弓{note}{v}{r.integers(1 << 30)}', T, 1.1, .55, 1.)(t)
        fm = f * (1 + r.normal() * .0016 + vd * np.sin(2 * np.pi * vr * t + r.uniform(0, 6.28)) * ramp(t, .3, 1.4))
        p = (np.cumsum(fm) / SR + r.random()) % 1 * M; i = p.astype(np.int32); q = p - i
        x = (dark[i] * (1 - q) + dark[i + 1] * q) * (1 - b) + (lite[i] * (1 - q) + lite[i + 1] * q) * b
        pn = (-1) ** v * r.uniform(.15, .85) * min(1, f / 200); x = x * g
        out[0] += x * np.cos((pn + 1) * np.pi / 4); out[1] += x * np.sin((pn + 1) * np.pi / 4)
    return out * e / voices ** .5

# 动机（自己写的）：sol la mi' | re' ti sol | la —— 一小步、跳上去、再一级级落回来，停在没说完的地方。
# 全片只在推门那一下，最后的 la 才换成 do'，说完。
动机 = ['A4', 'B4', 'F#5', 'E5', 'C#5', 'A4', 'B4']

def music(D):
    k = K; r = rng('琴'); h = [t for _, t in k['主角']]; rain = next(a for n, a, _ in k['季节'] if n == '暴雨')
    HALL = {'厅': -7}
    def note(inst, n, t, v, g=-20, pan=0., wet=None, human=.011, off=None):
        """off: 到这一刻松开琴键，弦被毡子按住"""
        t = t + r.normal() * human; pan = np.clip(pan, -.8, .8); y = inst(n, float(np.clip(v + r.normal() * .03, .05, 1)), r=r) * db(g)
        if off: y = y * (1 - ramp(tax(len(y) / SR), off - t - .05, off - t + .3))
        D.place('音乐', y, t, pan, wet or HALL, f'{inst.__name__} {n}')
    def chord(inst, ns_, t, v, g=-22, roll=.022, spread=.35, off=None):
        for i, n in enumerate(ns_): note(inst, n, t + i * roll, v * (1 - .04 * i), g, (i / max(len(ns_) - 1, 1) - .5) * 2 * spread, None, .004, off)
    def pads(ns_, t0, t1, g, env, bright, wet=-7):
        y = 0
        for i, n in enumerate(ns_): y = y + pad(n, t1 - t0, env, bright, r) * (1. if i else 1.1)
        D.stereo('音乐', y / len(ns_) ** .5 * db(g), t0, {'厅': wet}, '弦 ' + ' '.join(ns_))

    # 门口：动机只露出头三个音，隔得很远，踩在脚步的空当里
    st = k['脚步']; far = {'厅': -3}
    note(felt, 'A4', (st[1] + st[2]) / 2, .28, -20, -.1, far); note(felt, 'B4', (st[3] + st[4]) / 2, .26, -20, .1, far)
    note(felt, 'F#5', k['停住'], .24, -20.5, .0, far); note(mbox, 'F#5', k['停住'] + .01, .2, -30, .1, far)
    # 回头：低处一个空五度慢慢浮上来，不说破
    a, b = k['回头转'], k['看见'] + .5
    pads(['D3', 'A3'], a, b + .8, -36, lambda t: ramp(t, 0, k['看见'] - a) * (1 - ramp(t, b - a, b - a + .8)), lambda t: .15 + .3 * ramp(t, 0, b - a))
    # 看见所有人：和弦铺开，动机第一次完整
    a, m, c = k['看见'], k['亮开'], k['起飞']
    chord(felt, ['G2', 'D3', 'B3', 'F#4'], a, .4, -20, .035); chord(felt, ['F#2', 'D3', 'A3', 'D4'], m, .45, -20, .03)
    mt = [a + .04, a + .42 * (m - a), m, m + .5 * (c - m), m + .76 * (c - m), c, c + .33 * (k['掉头'] - c)]
    for i, (n, t) in enumerate(zip(动机, mt)):
        note(mbox, n[:-1] + str(int(n[-1]) + 1), t, .34, -27, .25); note(felt, n, t + .008, .42, -19, -.05)
    pads(['G2', 'D3', 'A3', 'B3', 'F#4'], a - .25, m + .7, -29, lambda t: ramp(t, 0, .8) * (1 - ramp(t, m - a + .1, m - a + .95)), lambda t: .3 + .3 * ramp(t, 0, .9))
    pads(['F#2', 'D3', 'A3', 'D4', 'F#4'], m - .1, c + .8, -28, lambda t: ramp(t, 0, .5) * (1 - ramp(t, c - m, c - m + .9)), lambda t: .45 + .25 * ramp(t, 0, .8))
    # 飞：一串往上走的琴音，越走越密，掉头时停在最高处，再滑下来
    top = k['掉头']; run = ['E3', 'B3', 'E4', 'G4', 'B4', 'D5', 'F#5', 'A5', 'C#6', 'E6']; u = np.linspace(0, 1, len(run) + 1)[:-1] ** .86
    for i, n in enumerate(run): note(felt if i < 5 else mbox, n, c + .05 + u[i] * (top - c - .05), .28 + .02 * i, -22 if i < 5 else -28, -.5 + i * .1)
    note(mbox, 'F#6', top, .4, -27, .3)
    for i, n in enumerate(['E6', 'C#6', 'A5', 'E5']): note(mbox, n, top + (.2 + .27 * i ** .9 * .55) * (k['落进人群'] - top) / .5, .22, -30, .4 - .25 * i)
    pads(['E3', 'B3', 'G4'], c - .1, k['落进人群'] + .7, -31, lambda t: ramp(t, 0, .7) * (1 - ramp(t, top - c + .1, top - c + 1.1)), lambda t: .4 + .3 * ramp(t, 0, 1.))
    # 穿过人群：匀速的三拍子，一小节约 1.2 秒，从第一个主角起、到暴雨前最后一个主角止，差不多一人一小节。
    # 第二拍略抢一点，走起来是颠着的
    a = h[0]; b = max([t for t in h if t < rain + .2] or [rain]); nb = max(2, round((b - a) / 1.2)); bar = (b - a) / nb
    beat = lambda i, q: a + bar * (i + np.interp(q, [0, 1, 2, 3], [0, .322, .662, 1]))
    note(pizz, 'A2', beat(-1, 1), .4, -22, -.15); note(pizz, 'E4', beat(-1, 2), .35, -23, .2)
    um = [('D3', ('A3', 'F#4')), ('C#3', ('A3', 'E4')), ('B2', ('A3', 'D4')), ('G2', ('B3', 'D4'))]
    mel = [[(0, 'A4'), (1, 'B4'), (2, 'F#5')], [(0, 'E5'), (1.5, 'C#5'), (2, 'A4')], [(0, 'B4'), (2, 'D5'), (2.5, 'E5')], [(0, 'B4'), (1, 'D5'), (2, 'A5')]]
    order = [0, 1, 2, 3][:nb] if nb <= 4 else [0, 1, 2, 3] + [i % 4 for i in range(nb - 4)]
    um = [um[i] for i in order] + [('F#2', ('A3', 'D4'))]; mel = [mel[i] for i in order] + [[(0, 'F#5'), (.5, 'A5'), (1, 'D6')]]     # 最后一小节往上一蹿，被雨打断
    for i in range(nb + 1):
        note(pizz, um[i][0], beat(i, 0), .62, -19, -.12, None, .006); note(felt, um[i][0], beat(i, 0), .3, -26, -.1, None, .006, beat(i + 1, 0))
        for q in ((1, 2) if i < nb else (1,)):
            for j, n in enumerate(um[i][1]): note(pizz, n, beat(i, q) + .012 * j, 0.42 - .06 * (q == 2), -23.5, .2 + .15 * j)
        for q, n in mel[i]:
            v = .55 if q == 0 else .44
            note(mbox, n, beat(i, q), v, -23.5, .12, None, .008 if q else .004); note(felt, n[:-1] + str(int(n[-1]) - 1), beat(i, q) + .006, v * .7, -26.5, -.1, None, .01, beat(i, q) + 1.3)
    m = beat(max(nb - 2, 1), 0)
    pads(['D3', 'A3', 'F#4'], a - .3, m + .5, -36, lambda t: bump(t, 0, m - a + .8, .8, .8), lambda t: .4 + 0 * t)
    pads(['G2', 'D3', 'B3'], m - .2, b + .9, -35, lambda t: bump(t, 0, b - m + 1.1, .8, .7), lambda t: .4 + .2 * ramp(t, 0, 2))
    # 暴雨起：拨弦停了，往低处沉，一个人只剩一两个音，越往后越空
    late = [t for t in h if t > b + .1]; home, last = (late[-2], late[-1]) if len(late) > 1 else (S['拥抱'] - 2, S['拥抱'] - .8); mid = [t for t in late if t < home - .1]
    low = [(['B2', 'F#3', 'D4'], 'F#4', .38), (['G2', 'D3', 'B3'], 'D5', .33), (['E3', 'B3'], 'F#5', .29), (['F#3', 'A3'], None, .25)]
    for i, t in enumerate(mid):
        cs, up, v = low[min(i, 3)]; nx = (mid + [home])[i + 1]; chord(felt, cs, t, v, -20.5, .03, .2, nx + .1)
        if up: note(felt if i < 2 else mbox, up, t + .56 * (nx - t), v * .8, -21.5 if i < 2 else -26, .12, far)
    if mid: pads(['B2', 'F#3'], rain - .1, mid[-1], -33, lambda t: bump(t, 0, mid[-1] - rain, .9, 1.1), lambda t: .15 + 0 * t)
    # 打电话：动机想起个头，sol、la……第三个音没跳上去，掉到了楼梯间，只剩它一个
    note(felt, 'D3', home, .24, -23, -.1, None, .01, last - .1); note(felt, 'A4', home + .02, .27, -20.5, 0, far, .01, last - .05); note(felt, 'B4', home + .42 * (last - home), .24, -21, .05, far, .01, last - .05)
    note(felt, 'F#4', last + .06, .24, -23.5, 0, {'厅': 1})
    # 走上来：几乎听不见的一根低弦
    a, g0 = k['走上来'], k['抱住']; b = k['回抱']
    pads(['D3'], a - .2, g0 + .6, -36, lambda t: ramp(t, 0, g0 - a) ** 1.5 * (1 - ramp(t, g0 - a + .1, g0 - a + .8)), lambda t: .1 + 0 * t)
    # 抱住：和弦铺开，暖垫从这里开始长，一直长到圆满
    f, q_, full = k['都来'], k['收紧'], k['圆满']; e1, e2 = q_ + .23 * (full - q_), q_ + .58 * (full - q_)
    chord(felt, ['G2', 'D3', 'A3', 'B3'], g0 + .02, .4, -18.5, .05, .3); note(felt, 'D4', g0 + .9 * (b - g0) * .55, .28, -20, .1)
    chord(felt, ['F#2', 'D3', 'A3', 'F#4'], b, .42, -18.5, .045, .3)
    seq = [(['G2', 'D3', 'A3', 'B3'], g0, b, -29, .15, .22), (['F#2', 'D3', 'A3', 'D4', 'F#4'], b, f, -26.5, .22, .34), (['B2', 'F#3', 'A3', 'D4', 'F#4'], f, e1, -24.5, .34, .5),
           (['E2', 'B2', 'G3', 'B3', 'D4', 'F#4'], e1, e2, -23.5, .5, .72), (['A2', 'E3', 'A3', 'C#4', 'E4', 'A4'], e2, full, -22.6, .72, .95), (['G2', 'D3', 'B3', 'D4', 'F#4', 'B4', 'D5'], full, k['抬头'], -21.6, 1., .5)]
    for i, (cs, t0, t1, g, b0, b1) in enumerate(seq):
        up, dn = (.9 if i < 2 else .5), (.75 if i < 5 else 1.0); gn = seq[i + 1][3] if i + 1 < len(seq) else g - 7; T = t1 - t0
        pads(cs, t0 - .12, t1 + dn, g, lambda t, up=up, T=T, dn=dn, d=(gn - g): ramp(t, 0, up) * db(np.clip((t - .12) / T, 0, 1) * d * .85) * (1 - ramp(t, T + .05, T + .12 + dn)), lambda t, b0=b0, b1=b1, T=T: b0 + (b1 - b0) * np.clip(t / T, 0, 1))
    for t0, cs in ((f, ['B2', 'F#3', 'D4']), (e1, ['E2', 'B2', 'G3', 'D4']), (e2, ['A2', 'E3', 'C#4']), (full, ['G2', 'D3', 'B3', 'F#4'])):
        chord(felt, cs, t0, .5 + .12 * (t0 == full), -18 if t0 == full else -20, .03, .35)
    mt = [f, q_, e1, e2, q_ + .73 * (full - q_), q_ + .865 * (full - q_), full]
    for i, (n, t) in enumerate(zip(动机, mt)):
        v = .46 + .035 * i; note(felt, n, t + .01, v, -18, 0); note(mbox, n[:-1] + str(int(n[-1]) + 1), t, v * .8, -27, .3)
        if i > 1: note(felt, n[:-1] + str(int(n[-1]) + 1), t + .02, v * .7, -23, .15)
    # 抬头：退到只剩琴，悬着
    a, p, o, l = k['抬头'], k['手推门'], k['门开'], k['光满']
    pads(['A2', 'E3', 'G3', 'D4'], a - .1, l + .35, -28, lambda t: ramp(t, 0, .9) * (.6 + .9 * ramp(t, o - a, l - a) ** 1.5) * (1 - ramp(t, l - a, l - a + .45)), lambda t: .25 + .6 * ramp(t, o - a, l - a))
    note(felt, 'A2', a + .02, .3, -22, -.1); note(felt, 'A2', o, .36, -21, -.1)
    # 推门：动机最后走一遍，光满的时候落在 do，大调打开
    fin = ['A4', 'B4', 'F#5', 'E5', 'C#5', 'D5']
    for i, (n, t) in enumerate(zip(fin, [a + .03, a + .5 * (p - a), p, o + .02, o + .5 * (l - o), l])):
        note(felt, n, t, .36 + .04 * i, -18.5, 0, None, .005)
        if i > 1: note(mbox, n[:-1] + str(int(n[-1]) + 1), t + .006, .3 + .04 * i, -27, .25, None, .004)
    chord(felt, ['D2', 'A2', 'F#3', 'A3', 'D4', 'F#4'], l, .56, -20.5, .02, .4)
    T = END - l + .1
    pads(['D2', 'A2', 'F#3', 'A3', 'D4', 'F#4', 'A4', 'D5'], l - .1, END, -21., lambda t: ramp(t, 0, .3) * (.18 + .82 * np.exp(-np.maximum(t - .35, 0) / .75)) * (1 - ramp(t, T * .55, T * .97)), lambda t: .85 - .6 * ramp(t, .4, 1.8))
    # 出字以后把位置让出来，只留两个很轻的音
    c = k['出字']; note(mbox, 'A5', c + .03, .3, -28, .15, far); note(mbox, 'F#6', c + .3 * (END - c), .22, -31, .3, far)


# ───────────────────────── 出片 ─────────────────────────
def lufs(x, parts=False):
    """BS.1770-4：K 计权、400 毫秒一块、两道门限"""
    y = signal.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], x)
    y = signal.lfilter([1., -2., 1.], [1, -1.99004745483398, .99007225036621], y)
    c = np.cumsum(np.pad((y ** 2).sum(0), (1, 0))); w, h = ns(.4), ns(.1)
    i = np.arange(0, x.shape[1] - w + 1, h); p = (c[i + w] - c[i]) / w; l = -.691 + 10 * np.log10(np.maximum(p, 1e-12))
    if parts: return i / SR, l
    g = p[l > -70]; th = -.691 + 10 * np.log10(g.mean()) - 10; g = p[(l > -70) & (l > th)]
    return -.691 + 10 * np.log10(g.mean())

def true_peak(x):
    """4 倍过采样后每个采样点附近的真峰值"""
    u = np.abs(signal.resample_poly(x, 4, 1, axis=1)).max(0)
    return u.reshape(-1, 4).max(1)[:x.shape[1]]

def limit(x, ceil_db):
    """提前看 3 毫秒的限幅，只压冒头的那几下"""
    g = np.minimum(1, db(ceil_db) / np.maximum(true_peak(x), 1e-9)); w = ns(.003)
    g = minimum_filter1d(g, 2 * w + 1); rel = np.ones(1)
    k = np.hanning(2 * w + 1); k /= k.sum(); g = signal.fftconvolve(np.pad(g, w, mode='edge'), k, 'valid')
    return x * np.minimum(g, 1), float(20 * np.log10(g.min()))

def finish(x):
    """去掉听不见的超低频，低音收到中间，头尾淡入淡出"""
    x = signal.sosfilt(signal.butter(2, 30, 'highpass', fs=SR, output='sos'), x, axis=1)
    side = (x[0] - x[1]) / 2; mid = (x[0] + x[1]) / 2; side = hp(side, 110)
    x = np.stack([mid + side, mid - side])[:, :N]; t = tax(END)
    return x * ramp(t, 0, .35) * (1 - ramp(t, END - 1.4, END - .05))

def eq(x, gain):
    n = next_fast_len(x.shape[1] + SR // 2, True); f = np.fft.rfftfreq(n, 1 / SR)
    return np.fft.irfft(np.fft.rfft(x, n) * db(gain(f)), n)[:, :x.shape[1]]

def build():
    D = Desk(); irs = spaces(); tm = [time.time()]
    for fn in (ambience, effects, music): fn(D); tm.append(time.time())
    out = {}
    for b in D.dry:
        y = D.dry[b]
        for sp, h in irs.items():
            w = D.wet[b][sp]
            if w.any(): y = y + np.stack([conv(w[c], h[c])[:N + PAD] for c in range(2)])
        out[b] = finish(y)
    out['音乐'] = eq(out['音乐'], lambda f: -3. * oct_(f, 165, .8) + 2. * oct_(f, 1900, .9))      # 低中频让开一点，免得浑
    print('用时 氛围 %.1f 音效 %.1f 音乐 %.1f 混响 %.1f 秒' % (*np.diff(tm), time.time() - tm[-1]))
    return out, D.log

BAL = dict(氛围=0., 音效=0., 音乐=0.)   # 三条轨的总平衡（分贝）

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else '声音.wav'
    st, log = build(); k = K
    # 总推子：抱团到顶和光满这两处往回收一点，满而不吵
    ride = curve([(0, 0), (k['回抱'], 0), (k['都来'], -1.4), (k['圆满'], -2.4), (k['抬头'], -.4), (k['门开'], -.4), (k['光满'], -3.), (k['出字'], -2.), (k['出字'] + 1, 0), (END, 0)])(tax(END))
    st = {b: x * db(BAL[b]) * ride for b, x in st.items()}
    x = sum(st.values()); g = 1.
    for _ in range(3):
        y, gr = limit(x * g, TP_MAX); g *= db(TARGET_LUFS - lufs(y))
    y, gr = limit(x * g, TP_MAX)
    r = rng('抖动'); q = 2 ** -23
    fade = 1 - ramp(tax(END), END - .06, END - .01); y = (y + (r.random(y.shape) - r.random(y.shape)) * q) * fade
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    sf.write(path, y.T, SR, subtype='PCM_24')
    print(f'{path}  {y.shape[1] / SR:.3f} 秒  响度 {lufs(y):.2f} LUFS  真峰值 {20 * np.log10(true_peak(y).max()):.2f} dBTP  限幅最多压 {gr:.1f} dB  整体增益 {20 * np.log10(g):.1f} dB')
    if '--分轨' in sys.argv:
        d = sys.argv[sys.argv.index('--分轨') + 1]; os.makedirs(d, exist_ok=True)
        for b, v in st.items(): sf.write(os.path.join(d, b + '.wav'), (v * g).T, SR, subtype='FLOAT')
        with open(os.path.join(d, '声音落点.txt'), 'w') as fo:
            for t, n in sorted(log): fo.write(f'{t:7.3f}\t{n}\n')

if __name__ == '__main__':
    main()
