"""声音全部用代码合成，不用外面的素材。
用法：python sound.py 事件.json 输出.wav [总帧数]
事件.json 由两个世界的脚本写出来：{"蹄": [[帧, 谁, 力度, 地面]], "烟花": [[帧, 左右-1到1, 大小]], "铃": [[帧, 力度]], "别的": {"摔": 帧, "水花": 帧, ...}}
"""
import sys, json
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
import shots
SR = 48000; R = np.random.default_rng(20)
T = lambda d: np.arange(int(d * SR)) / SR
def bp(x, lo, hi, n=2):
    s = butter(n, [max(lo, 20) / (SR / 2), min(hi, 23000) / (SR / 2)], 'band', output='sos'); return sosfilt(s, x)
def lp(x, f, n=2): return sosfilt(butter(n, f / (SR / 2), output='sos'), x)
def noise(d): return R.normal(0, 1, int(d * SR))
def env(d, a, r): t = T(d); return np.minimum(t / a, 1) * np.exp(-np.maximum(t - a, 0) / r)
def unit(x): return x / max(np.abs(x).max(), 1e-9)

def hoof(ground, who, k):
    """一下蹄声。地面不同，声音不同。小羊的更轻更脆。"""
    up = 1.0 if who == '马' else 1.75; j = R.uniform(.92, 1.08) * up; t = T(.35)
    thump = np.sin(2 * np.pi * (62 * j * t + 26 * j * .03 * (1 - np.exp(-t / .03)))) * np.exp(-t / .055)
    knock = bp(noise(.35), 260 * j, 900 * j) * np.exp(-t / .018); out = unit(thump) * .9 + unit(knock) * .35
    if ground == '水': out = out * .5 + unit(bp(noise(.35), 700, 5200) * env(.35, .012, .07)) * .7
    if ground == '麦': out += unit(bp(noise(.35), 1800, 6500) * np.exp(-t / .04)) * .14
    if ground == '叶':
        g = np.zeros(len(t)); 
        for _ in range(14): i = R.integers(0, int(.12 * SR)); m = int(.006 * SR); g[i:i + m] += R.normal(0, 1, m) * np.exp(-np.arange(m) / (m / 4)) * R.uniform(.3, 1)
        out = out * .7 + unit(bp(g, 1500, 8000)) * .45
    if ground == '雪':
        g = noise(.35) * (R.random(len(t)) < .25) * env(.35, .03, .06); out = lp(out, 240) * .8 + unit(bp(g, 900, 4200)) * .42
    if ground == '花': out = out * .75 + unit(np.sin(2 * np.pi * R.choice([1046.5, 1174.7, 1318.5, 1568, 1760]) * t) * np.exp(-t / .12)) * .10
    return out * (.35 + .65 * k)

def jingle(k=1.):
    d = .7; t = T(d); f = 2650 * R.uniform(.985, 1.015); x = sum(a * np.sin(2 * np.pi * f * r * t + R.uniform(0, 6)) * np.exp(-t / q) for r, a, q in ((1, 1, .16), (1.504, .55, .11), (2.31, .35, .07), (3.02, .2, .04)))
    return unit(x * np.minimum(t / .001, 1)) * k

def gong():
    """远处的大钟。"""
    d = 7.; t = T(d); f = 98.
    x = sum(a * np.sin(2 * np.pi * f * r * t * (1 + .0006 * np.sin(2 * np.pi * .9 * t))) * np.exp(-t / q) for r, a, q in ((.5, .55, 3.4), (1, 1, 2.6), (1.19, .5, 1.9), (1.5, .35, 1.5), (2.0, .55, 1.3), (2.52, .3, .8), (2.98, .22, .6), (4.1, .16, .35), (5.4, .1, .2)))
    return unit(x * np.minimum(t / .004, 1) + .2 * lp(noise(d), 500) * np.exp(-t / .03))

def firework(size):
    d = 3.2; t = T(d); boom = np.sin(2 * np.pi * (52 * t + 1.6 * (1 - np.exp(-t / .05)))) * np.exp(-t / .16) + .7 * lp(noise(d), 420) * np.exp(-t / .22); cr = np.zeros(len(t))
    for _ in range(int(90 * size)):
        i = int((.25 + R.exponential(.45)) * SR); m = int(.004 * SR)
        if i + m < len(cr): cr[i:i + m] += R.normal(0, 1, m) * np.exp(-np.arange(m) / (m / 5)) * R.uniform(.2, 1) * np.exp(-(i / SR) / 1.1)
    return unit(boom) * .9 + bp(cr, 1800, 9000) * .10

def note(f, d, a=.006, r=1.2, soft=False):
    t = T(d); x = sum(b * np.sin(2 * np.pi * f * h * t) * np.exp(-t * h / r) for h, b in (((1, 1), (2, .18), (3, .05)) if soft else ((1, 1), (2.76, .22), (5.4, .06), (2, .1))))
    return x * np.minimum(t / a, 1)

def main(ev, out, n):
    N = int(n / 24 * SR); dry = np.zeros((N + SR * 8, 2)); wet = np.zeros_like(dry)
    def put(x, frame, g=1., pan=0., rev=.15):
        i = int(frame / 24 * SR); x = np.asarray(x)[:len(dry) - i]; a = (pan + 1) * np.pi / 4; s = np.c_[x * np.cos(a), x * np.sin(a)] * g * 1.2
        dry[i:i + len(x)] += s * (1 - rev * .5); wet[i:i + len(x)] += s * rev
    fr = np.arange(N) / SR * 24; at = lambda f, v: np.interp(fr, f, v); S = shots.season(shots.run_x(np.minimum(np.arange(n + 1), 396)))
    def curve(k):                                                   # 某一季的声音开多大，镜头切走以后收掉
        v = S[k] * (np.arange(n + 1) < 396); return np.interp(fr, np.arange(n + 1), np.convolve(np.pad(v, 6, 'edge'), np.ones(13) / 13, 'valid')[:n + 1])
    bed = np.zeros((N, 2)); st = lambda lo, hi: np.stack([bp(noise(N / SR + .01)[:N], lo, hi) for _ in 'LR'], -1); norm = lambda x: x / x.std()
    gust = lambda sp, seed: .6 + .4 * np.interp(fr, np.arange(0, n + 48, sp), np.random.default_rng(seed).uniform(-1, 1, len(np.arange(0, n + 48, sp))))
    bed += norm(st(180, 700)) * (.010 + .020 * curve('雨') + .012 * curve('麦') + .026 * curve('秋') + .034 * curve('雪') + .012 * at([396, 420, 640, 660, 740, n], [0, 1, 1, .4, .8, .7]))[:, None] * gust(17, 1)[:, None]
    bed += norm(st(2400, 9000)) * (.030 * curve('雨') + .014 * curve('麦') + .010 * curve('秋'))[:, None] * gust(9, 2)[:, None]
    r = np.zeros(N); p = curve('雨'); i = R.integers(0, N - 400, 9000)
    for q in i[R.random(9000) < p[i]]: r[q:q + 300] += np.sin(2 * np.pi * R.uniform(1400, 4200) * np.arange(300) / SR) * np.exp(-np.arange(300) / 60) * R.uniform(.1, 1)
    bed += np.c_[r, np.roll(r, 977)] * .030
    for f in np.arange(4, 130, 9.):                                  # 春天远处两三声鸟叫
        if R.random() < .45: t = T(.12); put(np.sin(2 * np.pi * (R.uniform(3200, 4200) * t + 900 * np.sin(2 * np.pi * 14 * t) / 88)) * np.sin(np.pi * t / .12), f, .018, R.uniform(-.8, .8), .5)
    th = lp(noise(3.5), 110, 3) * env(3.5, .25, .9); put(unit(th), 150, .22, -.3, .4)
    for f, who, k, g in ev.get('蹄', []): put(hoof(g, who, k), f, .30 if who == '马' else .20, R.uniform(-.12, .12), .10)
    for f, k in ev.get('铃', []): put(jingle(k), f, .050, .05, .3)
    for f, pan, size in ev.get('烟花', []): put(firework(size), f, .20 * size, pan * .7, .45)
    o = ev.get('别的', {})
    if '水花' in o: t = T(.8); put(unit(bp(noise(.8), 500, 6000) * env(.8, .02, .16)), o['水花'], .26, 0, .2)
    if '摔' in o: t = T(.6); put(unit(np.sin(2 * np.pi * 48 * t) * np.exp(-t / .09) + .5 * bp(noise(.6), 900, 6000) * env(.6, .02, .14)), o['摔'], .42, 0, .15)
    for f in o.get('喘', []): d = .55; put(unit(bp(noise(d), 500, 2600) * np.sin(np.pi * np.minimum(T(d) / d, 1)) ** 2), f, .045, .1, .12)
    if '吸气' in o: d = 1.15; t = T(d); put(unit(bp(noise(d), 900, 5200) * (t / d) ** 1.6 * np.minimum((d - t) / .05, 1)), o['吸气'], .085, .1, .15)
    if '放灯' in o: put(unit(np.sin(2 * np.pi * 420 * T(.2)) * np.exp(-T(.2) / .03)), o['放灯'], .06, 0, .3)
    for i, f in enumerate([shots.MIDNIGHT, shots.MIDNIGHT + 62, shots.MIDNIGHT + 124]): put(gong(), f, (.34, .22, .13)[i], -.1, .55)
    if n > shots.LAND: t = T(2.4); put(unit(sum(note(f, 2.4, .3, 1.4, True) for f in (523.3, 659.3, 784, 1046.5))), shots.LAND - 2, .10, 0, .6)
    A = dict(C4=261.6, D4=293.7, E4=329.6, G4=392., A4=440., C5=523.3, D5=587.3, E5=659.3, G5=784., A5=880., C6=1046.5)   # 八音盒一样的几个音，跑起来密，雪里稀，最后慢慢放下
    for f, k, g in [(64, 'G4', .8), (78, 'C5', .9), (92, 'D5', .9), (106, 'E5', 1), (120, 'G5', 1), (134, 'E5', .8), (150, 'D5', .8), (166, 'A4', .8), (182, 'C5', .8), (204, 'E5', 1), (218, 'G5', 1), (232, 'A5', 1), (246, 'G5', .9), (262, 'E5', .8), (276, 'D5', .8),
                    (322, 'A4', .7), (346, 'G4', .7), (372, 'E4', .6), (404, 'A4', .6), (430, 'C5', .6), (462, 'D5', .7), (486, 'E5', .7), (510, 'G4', .7), (540, 'C5', .8), (562, 'E5', .8),
                    (656, 'C5', 1), (666, 'E5', 1), (676, 'G5', 1), (686, 'C6', 1), (704, 'A5', .8), (722, 'G5', .8), (742, 'E5', .7), (764, 'D5', .7), (790, 'G4', .6), (816, 'C5', .55), (848, 'E4', .4), (880, 'C4', .35)]:
        if f < n: put(note(A[k], 3.), f, .050 * g, R.uniform(-.25, .25), .6)
    pads = [(0, 140, (130.8, 196, 329.6)), (130, 280, (110, 164.8, 261.6)), (270, 400, (87.3, 130.8, 220)), (390, 590, (98, 146.8, 246.9)), (640, 760, (130.8, 196, 329.6)), (745, n + 24, (87.3, 174.6, 261.6))]
    for a, b, fs in pads:
        if a >= n: continue
        d = (b - a) / 24; t = T(d); w = np.minimum(np.minimum(t / 1.2, 1), np.minimum((d - t) / 1.2, 1)); put(sum(np.sin(2 * np.pi * f * t + .4 * np.sin(2 * np.pi * .2 * t)) for f in fs) * w / 3, a, .040, 0, .5)
    t = T(2.6); ir = np.stack([bp(R.normal(0, 1, len(t)), 180, 6500) * np.exp(-t / .55) for _ in 'LR'], -1); ir /= np.sqrt((ir ** 2).sum(0))
    y = dry[:N] + np.stack([fftconvolve(wet[:, c], ir[:, c])[:N] for c in (0, 1)], -1) * .9 + bed
    y *= np.minimum(1, np.minimum(np.arange(N) / (.15 * SR), (N - np.arange(N)) / (.8 * SR)))[:, None]
    rms = np.sqrt((y ** 2).mean()); y *= 10 ** (-21 / 20) / rms                                          # 整体不吵
    pk = np.abs(y).max(1); from_ = 10 ** (-1.6 / 20); g = np.minimum(1, from_ / np.maximum(np.maximum.reduceat(pk, np.arange(0, N, 240)), 1e-9)); m = np.minimum.reduce([np.roll(g, k) for k in range(-6, 7)]); m = np.convolve(np.pad(m, 6, 'edge'), np.ones(13) / 13, 'valid')
    y *= np.interp(np.arange(N), np.arange(len(m)) * 240 + 120, m)[:, None]; y = np.clip(y, -from_, from_)
    from scipy.io import wavfile
    wavfile.write(out, SR, (y * 8388607 * 256).astype(np.int32)); print('写好', out, '峰值', round(20 * np.log10(np.abs(y).max()), 2), 'dB')
if __name__ == '__main__': main(json.load(open(sys.argv[1])), sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else shots.MAIN)
