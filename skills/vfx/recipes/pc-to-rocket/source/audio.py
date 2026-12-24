"""全片音效，全部用代码合成。没有外部素材，没有音乐，只依赖 numpy 和 scipy（自查画图多用一个 Pillow）。

用法
    python audio.py --events events.json --parts 2300 --segments --check    成品：整条、四段、自查
    python audio.py --placeholder                                          没有事件表时试听，写到 audio_占位.wav
    python audio.py --verify 成片.mp4 …                                     编完量真峰值，超过 -1 dB 就报错

别的模块调用
    import audio
    x = audio.build(events, parts=2300)   # (采样数, 2) 的浮点数组
    audio.write_wav('out.wav', x)
    audio.export_segments(x, '文件夹/')
    audio.verify('成片.mp4')              # 合成编码后必须过这一关

events 是列表，每项 {frame: 坐实那一刻的浮点帧号, kind: 材质或零件名, mass: 0–1, pan: -1–1}。
也可以是 {"parts": 零件总数, "screw_start": 帧, "exit_frame": 帧, "events": [...]}。
没有事件、数量和零件对不上、有零件在最后一颗螺丝开拧以后才到，都会直接停下。
同一份输入每次算出来的声音一模一样。
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np
from scipy import signal
from scipy.ndimage import map_coordinates, minimum_filter1d, uniform_filter1d
from scipy.signal import fftconvolve

import timeline as T
from place import ROOT, TOOLS

SR = 48000
SPF = SR // T.FPS                 # 每帧采样数，正好是整数
N = T.END * SPF
CEILING_DB = -3.3                 # 真峰值上限。要求不超过 -1，压成 AAC 还会再冒高一截，先让出来
# 成品的声音统一这样编。码率低了峰值会冒过 -1；pns 是拿假噪声代替真噪声，会把爆裂的颗粒抹糊、尖峰顶高两分贝，必须关；is 是把左右并成一路，也关
AAC_ARGS = ['-c:a', 'aac', '-b:a', '320k', '-aac_pns', '0', '-aac_is', '0']
OUT = ROOT + '/声音'

# 最后一颗螺丝的动作，默认放在咔哒前 21 帧开始拧、前 5 帧停手。motion.py 要改就传 screw_start
SCREW_LEAD = 21
SCREW_GAP = 5
# 点火先嘶 5 帧，火才真正轰出来
HISS = 5
# 几段的总音量，要整体抬高压低就改这里
BLAST_DB = 0.0
ASSEMBLY_DB = (-28, -18.5)         # 拼火箭从开头到最密，响度从多少涨到多少
ENGINE_DRIVE = 1.3                # 越大越响越匀，越小颗粒越尖

SEGMENTS = {
    '炸开': (T.EXPLODE, T.HOVER),
    '悬停循环': (T.HOVER, T.HOVER + T.LOOP),
    '拼火箭': (T.ASSEMBLE, T.IGNITE),
    '点火': (T.IGNITE, T.END),
}
KINDS = ('铝', '键帽', '铜', '玻璃', '电池', '螺丝', '电路板', '小件')


# ───────────────────────── 小工具 ─────────────────────────

def db(x):
    return 10.0 ** (x / 20.0)


def to_db(x):
    return 20.0 * np.log10(np.maximum(np.abs(x), 1e-12))


def at(frame):
    """帧号换成采样位置。"""
    return int(round(frame * SPF))


def ramp(n0, n1, n=N):
    """n0 前是 0，n1 后是 1，中间用余弦过渡。"""
    x = np.clip((np.arange(n) - n0) / max(1, n1 - n0), 0, 1)
    return 0.5 - 0.5 * np.cos(np.pi * x)


def curve(points, n=N):
    """按 (秒, 值) 画一条平滑折线。"""
    t, v = np.array(points, float).T
    y = np.interp(np.arange(n) / SR, t, v)
    return uniform_filter1d(y, int(0.03 * SR), mode='nearest')


def band(x, lo=None, hi=None, order=2):
    if lo and hi:
        sos = signal.butter(order, [lo, hi], 'bandpass', fs=SR, output='sos')
    elif lo:
        sos = signal.butter(order, lo, 'highpass', fs=SR, output='sos')
    else:
        sos = signal.butter(order, hi, 'lowpass', fs=SR, output='sos')
    return signal.sosfilt(sos, x, axis=-1)


def k_weight(x):
    """BS.1770 的听感加权（48 kHz 标准系数）。"""
    x = signal.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285],
                       [1, -1.69065929318241, 0.73248077421585], x, axis=-1)
    return signal.lfilter([1, -2, 1], [1, -1.99004745483398, 0.99007225036621], x, axis=-1)


def loud10(x):
    """10 毫秒窗里最响的一刻，听感加权，单声道。"""
    k = k_weight(x)
    return np.sqrt(max(uniform_filter1d(k * k, 480, mode='constant').max(), 1e-20))


def tv_filter(x, gain):
    """随时间变化的滤波。gain(t 秒数组, f 频率数组) 返回 (频率, 时间) 的增益。"""
    f, t, z = signal.stft(x, SR, nperseg=1024, noverlap=768, axis=-1)
    z *= gain(t, f)
    return signal.istft(z, SR, nperseg=1024, noverlap=768)[1][..., :x.shape[-1]]


def lowpass_gain(fc, f, slope=2.0):
    """fc 随时间变的低通增益表，每倍频程约 6×slope 分贝。"""
    return 1.0 / np.sqrt(1.0 + (f[:, None] / fc[None, :]) ** (2 * slope))


def impulse_response(rng, rt, length, predelay=0.0, early=0):
    """合成一个房间的混响。rt 是 (频率, 衰减秒数) 列表，高频比低频先没。"""
    n = int(length * SR)
    t = np.arange(n) / SR
    ir = np.zeros((2, n))
    edges = [40, 160, 400, 1000, 2500, 6000, 14000]
    for lo, hi in zip(edges[:-1], edges[1:]):
        r = np.interp(np.sqrt(lo * hi), [p[0] for p in rt], [p[1] for p in rt])
        ir += band(rng.standard_normal((2, n)), lo, hi) * np.exp(-6.91 * t / r)
    ir *= 1 - np.exp(-t / 0.004)
    ir *= 0.5 + 0.5 * np.cos(np.pi * np.clip((t - length * 0.8) / (length * 0.2), 0, 1))
    ir /= np.sqrt((ir ** 2).sum(1, keepdims=True))
    for _ in range(early):                       # 桌面和近处墙面的几次早期反射
        k = int(rng.uniform(0.0015, 0.024) * SR)
        ir[rng.integers(2), k] += rng.choice([-1, 1]) * rng.uniform(0.10, 0.28)
    return np.pad(ir, ((0, 0), (int(predelay * SR), 0)))


class Bus:
    """一条立体声轨，附带送去混响的副本。"""

    def __init__(self, n=N, circular=False):
        self.n, self.circular = n, circular
        self.dry = np.zeros((2, n))
        self.near = np.zeros((2, n))             # 送小房间
        self.far = np.zeros((2, n))              # 送大空间

    def add(self, g, pos, pan=0.0, gain=1.0, near=0.0, far=0.0):
        a = (np.clip(pan, -1, 1) + 1) * np.pi / 4
        lag = int(round(abs(pan) * 0.00028 * SR))   # 远的那只耳朵晚到一点点
        for ch, amp in ((0, np.cos(a)), (1, np.sin(a))):
            p = pos + (lag if (ch == 0) == (pan > 0) else 0)
            s = g * (amp * 1.4142 * gain)
            if self.circular:
                idx = (p + np.arange(len(s))) % self.n
                np.add.at(self.dry[ch], idx, s)
                np.add.at(self.near[ch], idx, s * near)
                np.add.at(self.far[ch], idx, s * far)
                continue
            i0, i1 = max(p, 0), min(p + len(s), self.n)
            if i1 <= i0:
                continue
            s = s[i0 - p:i1 - p]
            self.dry[ch, i0:i1] += s
            if near:
                self.near[ch, i0:i1] += s * near
            if far:
                self.far[ch, i0:i1] += s * far

    def render(self, ir_near, ir_far):
        out = self.dry.copy()
        for send, ir in ((self.near, ir_near), (self.far, ir_far)):
            if ir is None or not send.any():
                continue
            if self.circular:                    # 混响尾巴绕回开头，循环才接得上
                h = np.zeros((2, self.n))
                for i in range(0, ir.shape[1], self.n):
                    c = ir[:, i:i + self.n]
                    h[:, :c.shape[1]] += c
                out += np.fft.irfft(np.fft.rfft(send) * np.fft.rfft(h), self.n)
            else:
                out += fftconvolve(send, ir, axes=1)[:, :self.n]
        return out


# ───────────────────────── 零件碰撞声 ─────────────────────────
# 每种材质按真实敲击来做：一次极短的接触，激起这块东西自己的一串共振，硬的亮、软的闷、大的低、金属和玻璃余音长。
# f0 是（最轻，最重）两端的基频，decay 是基频余音秒数，tc 是接触时间（毫秒，越长越闷），
# body 是沉的那一下（频率，秒数，比例），noise 是接触瞬间的沙声（低切，秒数，比例）。
PLATE = (1, 1.59, 2.14, 2.65, 2.92, 3.50, 4.06, 4.60, 5.40, 6.60, 8.20, 9.90)
TUBE = (1, 2.76, 3.31, 5.40, 6.62, 8.93, 11.0, 13.3)
GLASS = (1, 2.32, 2.71, 4.25, 4.90, 6.63, 7.40)
BLOCK = (1, 1.42, 1.93, 2.57, 3.10, 3.88, 4.70, 5.90, 7.30)
MATERIAL = {
    '铝':     dict(f0=(1500, 390), ratio=PLATE, decay=(0.050, 0.150), tc=(0.05, 0.12), tilt=0.45,
                   body=((420, 135), (0.014, 0.045), (0.25, 1.1)), noise=(2500, 0.0022, 0.55)),
    '键帽':   dict(f0=(2100, 980), ratio=BLOCK, decay=(0.0065, 0.013), tc=(0.07, 0.14), tilt=0.60,
                   body=((620, 300), (0.007, 0.014), (0.5, 0.9)), noise=(1800, 0.0016, 0.70)),
    '铜':     dict(f0=(1100, 430), ratio=TUBE, decay=(0.080, 0.260), tc=(0.10, 0.18), tilt=0.75,
                   body=((360, 150), (0.018, 0.050), (0.3, 0.9)), noise=(1500, 0.0020, 0.30)),
    '玻璃':   dict(f0=(3400, 1500), ratio=GLASS, decay=(0.060, 0.170), tc=(0.03, 0.06), tilt=0.40,
                   body=((700, 210), (0.008, 0.030), (0.15, 0.8)), noise=(4000, 0.0014, 0.45)),
    '电池':   dict(f0=(420, 210), ratio=BLOCK, decay=(0.016, 0.034), tc=(0.25, 0.45), tilt=0.95,
                   body=((230, 118), (0.024, 0.046), (0.8, 1.1)), noise=(400, 0.0070, 0.60)),
    '螺丝':   dict(f0=(4600, 2700), ratio=(1, 1.31, 1.72, 2.18, 2.66, 3.3), decay=(0.026, 0.060), tc=(0.02, 0.05),
                   tilt=0.35, body=((950, 520), (0.005, 0.010), (0.12, 0.35)), noise=(5000, 0.0010, 0.50)),
    '电路板': dict(f0=(1150, 520), ratio=PLATE, decay=(0.014, 0.034), tc=(0.06, 0.12), tilt=0.60,
                   body=((480, 220), (0.010, 0.022), (0.5, 1.0)), noise=(2800, 0.0018, 0.60)),
    '小件':   dict(f0=(3900, 1900), ratio=BLOCK, decay=(0.0045, 0.010), tc=(0.03, 0.07), tilt=0.45,
                   body=((1100, 600), (0.004, 0.008), (0.25, 0.45)), noise=(3500, 0.0010, 0.70)),
}
# motion.py 要是直接给零件名，也能认出材质。从上往下，先碰上哪个算哪个
ALIAS = tuple((w, m) for m, words in (
    ('键帽', '键帽'), ('螺丝', '螺丝'), ('铝', '键盘 托架 铝'), ('铜', '铜 热管 均热 散热 鳍片'), ('电池', '电池 电芯'),
    ('铝', '屏盖 上盖 盖 壳 框 圆角 瓦 合页 转轴 格栅 网 掌托 底座'), ('键帽', '键'),
    ('玻璃', '玻璃 触控板 导光 屏 镜'), ('电路板', '板')) for w in words.split())


def known(kind):
    return kind in MATERIAL or any(word in str(kind) for word, _ in ALIAS)


def material_of(kind):
    if kind in MATERIAL:
        return kind
    return next((m for word, m in ALIAS if word in str(kind)), '小件')


def hit(kind, mass, rng, ring=1.0, pitch=1.0, hard=1.0, weight=1.0):
    """敲一下。返回单声道，已按听感归一，最响的 10 毫秒是 1。"""
    m = MATERIAL[kind]
    mass = float(np.clip(mass, 0, 1))
    mix = lambda pair: pair[0] * (pair[1] / pair[0]) ** mass
    f0 = mix(m['f0']) * pitch * rng.uniform(0.90, 1.11)
    ratio = np.array(m['ratio']) * rng.uniform(0.965, 1.035, len(m['ratio']))
    f = f0 * ratio
    # 真零件不是乐器：形状不规整，共振多而乱，基音被夹住出不来。补一批杂的，把基音压下去，免得敲出音符
    f = np.concatenate([f, f0 * np.exp(rng.uniform(np.log(1.3), np.log(13), 16))])
    # 每个共振都成对出现、差一点点，余音里就有真实的颤
    f = np.concatenate([f, f * rng.uniform(1.006, 1.022, len(f))])
    a = (f / f0) ** -m['tilt'] * rng.lognormal(0, 0.45, len(f))
    a[f < f0 * 1.25] *= 0.38
    d = mix(m['decay']) * ring * (f0 / f) ** 0.65 * rng.uniform(0.75, 1.25, len(f))
    tc = mix(m['tc']) / hard * 1e-3
    a *= np.exp(-(f * tc) ** 2 * 3)
    keep = f < 19000
    f, a, d = f[keep], a[keep], d[keep]
    bf, bd, ba = (mix(p) for p in m['body'])
    bd *= min(1.0, ring ** 0.45)                 # 被夹住的，沉的那一下也收得快
    f, a, d = np.append(f, bf * pitch), np.append(a, ba * 2.2 * weight), np.append(d, bd)
    n = int(min(max(6.0 * d.max(), 0.02), 1.6) * SR)
    t = np.arange(n, dtype=np.float32) / SR
    wave_ = np.exp(-t[None] / d[:, None].astype(np.float32)) * np.sin(
        2 * np.pi * f[:, None].astype(np.float32) * t[None])
    g = a.astype(np.float32) @ wave_
    lo, nd, na = m['noise']
    k = min(n, int(nd * 7 * SR))
    rub = band(band(rng.standard_normal(k), lo, None, 1), None, min(18000, 0.45 / tc), 1)   # 软的接触久，沙声也闷
    g[:k] += rub * np.exp(-t[:k] / nd) * na * np.abs(a).sum() * 0.30
    g[:10] *= np.linspace(0, 1, 10) ** 2
    tail = min(n // 4, 480)
    g[-tail:] *= np.linspace(1, 0, tail) ** 2
    return g / max(loud10(g), np.abs(g).max() / 7)


def snap(kind, mass, rng, pitch=1.0, ring=1.0, hard=1.0):
    """咬合：先蹭到一下，再坐实。返回 (声音, 坐实那一刻在第几个采样)。"""
    ring *= {'铜': 0.58, '玻璃': 0.75}.get(kind, 1.0)    # 这两样本来最爱响，卡进去也得收住
    main = hit(kind, mass, rng, ring, pitch, hard, db(3.0 * mass))     # 越大块，沉的那一下越多
    touch = hit(kind, mass * 0.35, rng, 0.45, pitch * 1.22, 1.6)
    gap = int(rng.uniform(0.010, 0.020) * (0.8 + 0.7 * mass) * SR)
    out = np.zeros(max(len(main) + gap, len(touch)))
    out[:len(touch)] += touch * rng.uniform(0.35, 0.50)
    out[gap:gap + len(main)] += main
    return out, gap


def swish(rng, dur, f_lo, f_hi, peak=0.8):
    """零件飞过来的一阵风，越近越亮，到位时收住。"""
    n = int(dur * SR)
    u = np.linspace(0, 1, n)
    x = rng.standard_normal(n + 2048)
    lo = band(x, f_lo * 0.6, f_lo * 1.5, 1)[2048:]
    hi = band(x, f_hi * 0.6, f_hi * 1.5, 1)[2048:]
    env = np.where(u < peak, (u / peak) ** 2.2, np.cos((u - peak) / (1 - peak) * np.pi / 2) ** 2)
    g = (lo * (1 - u) + hi * u) * env
    return g / loud10(g)


# ───────────────────────── 事件表 ─────────────────────────

def placeholder_events(count=2200, seed=11):
    """占位的咬合事件：从每秒几下一路加到最后像下雨，没有 motion.py 的数据时用。"""
    rng = np.random.default_rng(seed)
    f0, f1 = T.ASSEMBLE + 8, T.CLICK - SCREW_LEAD - 4
    dur = (f1 - f0) / T.FPS
    r0, lo, hi = 3.2, 0.01, 6.0                  # 开头每秒 3 下，解出刚好凑够数量的加速度
    for _ in range(60):
        k = (lo + hi) / 2
        if r0 * (np.exp(k * dur) - 1) / k < count:
            lo = k
        else:
            hi = k
    i = np.arange(count) + 0.5
    t = np.log(1 + i * k / r0) / k
    t += rng.normal(0, 0.18, count) * np.gradient(t)
    share = {'铝': .03, '键帽': .04, '铜': .05, '玻璃': .01, '电池': .004, '螺丝': .10, '电路板': .02}
    kinds = rng.choice(list(share) + ['小件'], count, p=list(share.values()) + [1 - sum(share.values())])
    base = {'铝': .75, '键帽': .35, '铜': .5, '玻璃': .7, '电池': .9, '螺丝': .15, '电路板': .55, '小件': .12}
    out = []
    for n, (tt, kd) in enumerate(zip(t, kinds)):
        if n < 14:                               # 开头几下先来大件，定调
            kd = ('铜', '铝', '铜', '铝', '电池', '铝', '键帽')[n % 7]
        out.append(dict(frame=float(f0 + tt * T.FPS), kind=str(kd),
                        mass=float(np.clip(base[kd] + rng.normal(0, 0.15), 0, 1)),
                        pan=float(np.clip(rng.normal(0, 0.32) + 0.5 * np.sin(n * 2.4) * np.exp(-tt), -1, 1))))
    return out


def check_events(events, parts, screw_start):
    """开工前先对账，对不上就停。每个零件一个咬合事件，最后那颗螺丝单独做，可以给也可以不给。"""
    if not events:
        raise ValueError('没有咬合事件。成品必须传motion.py 的事件表；只想试听用 placeholder=True 或 --placeholder')
    if not parts:
        raise ValueError(f'不知道零件总数，没法核对这 {len(events)} 个事件。传 parts=零件数 或 --parts 零件数，也可以写在事件文件的 "parts" 里')
    fr = np.array([float(e['frame']) for e in events])
    if not np.isfinite(fr).all() or fr.min() < T.ASSEMBLE - 1:
        raise ValueError(f'事件的帧号不对：最早 {fr.min()}，应该不早于 {T.ASSEMBLE}')
    final = fr >= T.CLICK - 0.5
    if final.sum() > 1:
        raise ValueError(f'有 {int(final.sum())} 个事件落在咔哒那一帧或之后，那里只能有最后一颗螺丝')
    if (~final).sum() != parts - 1:
        raise ValueError(f'事件和零件对不上：除最后一颗螺丝外应有 {parts - 1} 个，实际 {int((~final).sum())} 个')
    late = fr[~final] > screw_start + 1e-6
    if late.any():
        raise ValueError(f'有 {int(late.sum())} 个零件在第 {screw_start:g} 帧开拧以后才到位，最晚第 {fr[~final].max():.2f} 帧')


def clean_events(events, rng):
    """整理事件：按时间排好、认材质；只有整数帧时在一帧内错开，免得变成一格一响的机关枪。"""
    fr = np.array([float(e['frame']) for e in events])
    kind = [material_of(e.get('kind', '小件')) for e in events]
    mass = np.clip([float(e.get('mass', 0.3)) for e in events], 0, 1)
    pan = np.clip([float(e.get('pan', 0.0)) for e in events], -1, 1)
    if len(fr) > 50 and np.allclose(fr, np.round(fr)):
        fr = fr + rng.uniform(-0.5, 0.5, len(fr))
    fr = np.maximum(fr, T.ASSEMBLE + 0.25)
    order = np.argsort(fr, kind='stable')
    return fr[order], [kind[i] for i in order], mass[order], pan[order]


# ───────────────────────── 五段声音 ─────────────────────────

def room_tone():
    """很轻的室内底噪，四秒一个周期，和悬停循环同周期，所以循环时它也接得上。"""
    rng = np.random.default_rng(101)
    n = T.LOOP * SPF
    f = np.fft.rfftfreq(n, 1 / SR)
    shape = np.where(f > 1, 1 / np.maximum(f, 40) ** 0.75, 0) / (1 + (f / 5200) ** 4) / (1 + (28 / np.maximum(f, 1)) ** 6)
    x = np.fft.irfft(np.fft.rfft(rng.standard_normal((2, n))) * shape, n)
    x += 0.7 * x[::-1]                           # 左右有些相关，不至于飘
    x *= db(-60) / np.sqrt((x ** 2).mean())
    start = T.HOVER * SPF % n
    return np.take(x, (np.arange(N) - start) % n, axis=1)


def explosion(ir_near, ir_far):
    rng = np.random.default_rng(202)
    t0 = at(T.EXPLODE)
    bus = Bus()
    # 那一声「砰」。只有低频进失真，头一下、气浪、碎裂都直接相加，尖的地方才保得住
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    nz = rng.standard_normal((2, n + 4096))
    nz = nz * 0.75 + nz[::-1] * 0.45
    layer = lambda lo, hi: (lambda y: y / y.std())(band(nz, lo, hi)[:, 4096:])
    # 低处：桌子被压了一下，主要是闷噪声，正弦只垫一点，不往下扫
    f = 44 + 60 * np.exp(-t / 0.018)
    thud = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.075) * (1 - np.exp(-t / 0.0012))
    surge = layer(32, 120) * np.exp(-t / 0.130) * (1 - np.exp(-t / 0.004))
    desk = sum(a * np.sin(2 * np.pi * fr * t) * np.exp(-t / d) for fr, a, d in
               ((118, 1, .070), (187, .7, .055), (263, .5, .045), (411, .4, .035), (655, .25, .025)))
    low = np.tanh(0.9 * (0.62 * thud + 0.42 * surge + 0.40 * desk)) / 0.9
    # 气浪和碎裂
    punch = layer(170, 900) * (0.90 * np.exp(-t / 0.045) + 0.90 * np.exp(-(t / 0.33) ** 1.7)) * (1 - np.exp(-t / 0.0020))
    crack = layer(1100, 7500) * (0.9 * np.exp(-t / 0.014) + 0.68 * np.exp(-(t / 0.27) ** 1.5)) * (1 - np.exp(-t / 0.0015))
    # 头一下：气压猛地一跳再吸回去，两毫秒就没，整段最高点在这里
    jump = np.exp(-t / 0.0005) * (1 - t / 0.0009)
    head = jump + layer(1500, 12000) * np.exp(-t / 0.0020) * 0.12
    boom = 0.36 * low + 0.130 * punch + 0.112 * crack + 0.82 * head
    boom[:, :2] *= (0.35, 0.8)
    boom *= 0.5 + 0.5 * np.cos(np.pi * np.clip((t - 0.6) / 0.3, 0, 1))
    bus.dry[:, t0:t0 + n] += boom
    bus.far[:, t0:t0 + n] += boom * 0.10
    bus.near[:, t0:t0 + n] += boom * 0.08
    # 外壳、玻璃、板子跟着一块块崩开，疏密不匀，「砰」里面才有东西在碎
    shard = Bus()
    burst = np.sort(0.012 + 0.36 * rng.beta(1.0, 1.7, 50))
    for i, w in enumerate(burst):
        kd = ('铝', '玻璃', '电路板', '键帽', '铝', '螺丝', '铜')[i % 7]
        g = band(hit(kd, rng.uniform(0.3, 0.9), rng, 0.32, rng.uniform(0.85, 1.15), 1.4), 320, None, 1)
        shard.add(g, t0 + int(w * SR), rng.uniform(-0.8, 0.8), db(-13 - 14 * w + rng.normal(0, 1.8)))
    shard = 0.19 * np.tanh(shard.dry / 0.19)     # 敲得最尖的压圆，最高点只留给头一下
    bus.dry += shard
    bus.near += shard * 0.18
    bus.far += shard * 0.04

    # 零件四散：先近后远，近的响、亮、靠两边，远的轻、闷、混响多
    count, stars = 520, 58
    kinds = rng.choice(KINDS, count, p=(.13, .22, .08, .12, .01, .20, .10, .14))
    when = np.sort(rng.beta(1.0, 3.4, count)) * 1.35 + 0.012
    # 挑几十块响的，间隔一点点拉开，听得清一块一块是什么东西，其余的铺成细碎的一片
    step = np.linspace(0.6, 1.5, stars) * rng.uniform(0.55, 1.45, stars)
    solo = 0.030 + np.cumsum(step) / step.sum() * 1.18
    solo_kind = np.resize(('玻璃', '铝', '键帽', '螺丝', '铜', '键帽', '玻璃', '螺丝', '电路板', '铝', '键帽', '螺丝'), stars)
    for i, (w, kd) in enumerate(zip(np.concatenate([when, solo]), np.concatenate([kinds, solo_kind]))):
        star = i >= count
        far = np.clip(w / 1.2, 0, 1)
        mass = float(np.clip(rng.beta(1.3, 2.6) * (1.15 - 0.6 * far), 0, 1))
        g = hit(str(kd), mass, rng, ring=rng.uniform(0.35, 0.7) * (2.6 if star and i % 5 == 0 else 1), pitch=rng.uniform(0.92, 1.12))
        g = band(g, 260 if star else 700, None, 1)       # 低处让给那声「砰」
        if far > 0.12:
            g = signal.lfilter(*signal.butter(1, 15000 * (1 - far) ** 1.2 + 2200, fs=SR), g)
        level = (-19 - 9 * far if star else -37 - 14 * far) + 3 * mass + rng.normal(0, 2.0)
        side = rng.choice([-1, 1]) * rng.uniform(0.1, 1.0) * (0.35 + 0.65 * min(1, w / 0.25))
        bus.add(g, t0 + int(w * SR), side, db(level), near=0.12 + 0.2 * far, far=0.05 + 0.40 * far)
    # 往外冲的风，越走越慢越暗
    n = int(1.5 * SR)
    t = np.arange(n) / SR
    air = tv_filter(rng.standard_normal((2, n)),
                    lambda tt, ff: lowpass_gain(500 + 6500 * np.exp(-tt / 0.22), ff) / (1 + (240 / np.maximum(ff, 1)) ** 4)[:, None])
    air *= (1 - np.exp(-t / 0.018)) * np.exp(-t / 0.30) * np.cos(np.pi / 2 * t / t[-1])
    air *= db(-19) / np.abs(air).max()
    bus.dry[:, t0:t0 + n] += air
    bus.far[:, t0:t0 + n] += air * 0.20
    # 悬停一开始就得干净，尾巴在这之前收完，循环才接得上
    return db(BLAST_DB) * bus.render(ir_near, ir_far) * (1 - ramp(at(T.HOVER) - int(0.60 * SR), at(T.HOVER) - 200))


def hover(ir_near, ir_far):
    """悬着的四秒：整段当成一个圈来算，首尾天生接得上。只有空气和零件轻碰，没有稳定的音高。"""
    rng = np.random.default_rng(303)
    n = T.LOOP * SPF
    t = np.arange(n) / SR
    period = T.LOOP / T.FPS
    cyc = lambda f: round(f * period) / period   # 频率取整到一圈正好走完
    f = np.fft.rfftfreq(n, 1 / SR)
    # 空气：几层很宽的噪声各自慢慢开合，一圈正好一个来回，听着是空间在动，不是音在响
    bed = np.zeros((2, n))
    for k, (lo, hi, level, deep) in enumerate(((90, 260, -45, 2.5), (240, 700, -42.5, 3.5), (600, 1700, -44.5, 5), (1500, 5200, -48.5, 7))):
        shape = 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4) / np.maximum(f, 40) ** 0.5
        x = np.fft.irfft(np.fft.rfft(rng.standard_normal((2, n))) * shape, n)
        x += 0.35 * x[::-1]
        for ch in (0, 1):                        # 左右错开半拍，像在身边慢慢绕
            x[ch] *= db(deep * np.sin(2 * np.pi * t / period + 1.57 * k + 0.7 * ch))
        bed += x * db(level) / np.sqrt((x ** 2).mean())
    # 最底下垫两根很低、不成音程的，只在大喇叭上觉得有东西压着
    for ch in (0, 1):
        for fr, level, ph in ((57, -49, 0.3), (83, -52, 1.4)):
            bed[ch] += db(level + 4 * np.sin(2 * np.pi * t / period + 3 * ph)) * np.sin(2 * np.pi * cyc(fr) * t + ph * (1 + ch))

    # 零件偶尔挨着蹭一下：两三下连着，越来越轻
    bus = Bus(n, circular=True)
    soft = (('玻璃', .25, .30, -.45, -25), ('螺丝', .3, .78, .62, -29), ('铝', .2, 1.21, .18, -26),
            ('铜', .3, 1.83, -.72, -26), ('键帽', .5, 2.06, .35, -30), ('玻璃', .05, 2.42, .50, -27),
            ('螺丝', .4, 2.88, -.20, -29), ('铝', .1, 3.24, .74, -28))
    for kd, mass, when, pan, level in soft:
        gap = 0.0
        for j in range(int(rng.integers(2, 4))):
            g = hit(kd, mass, rng, ring=1.3 * 0.8 ** j, pitch=1 + 0.05 * j, hard=1.0)
            g = band(g, 500, None, 1)
            bus.add(g, int((when + gap) * SR), pan, db(level - 2 - 6.5 * j), near=0.15, far=0.30)
            gap += rng.uniform(0.022, 0.058)
    pings = bus.render(ir_near, ir_far)

    a, b = at(T.HOVER), at(T.HOVER + T.LOOP)
    lay = lambda y: np.take(y, (np.arange(N) - a) % n, axis=1)
    # 循环段里两层都原样不动。前面只先放空气，轻碰从第一圈才开始；后面空气慢慢退，轻碰马上停，让给开拼
    air = lay(bed) * ramp(at(T.EXPLODE) + int(0.7 * SR), at(T.HOVER) - int(0.60 * SR))
    air *= 1 - ramp(b + int(0.6 * SR), b + int(1.8 * SR))
    return air + lay(pings) * ramp(a - int(0.25 * SR), a - 200) * (1 - ramp(b + 480, b + int(0.22 * SR)))


def assembly(events, screw_start, ir_near, ir_far):
    rng = np.random.default_rng(404)
    fr, kinds, mass, pan = clean_events(events, rng)
    pos = np.array([at(f) for f in fr])
    # 每一下周围有多密（每秒几下），密了就把声音收短、把配角放轻
    tick = np.zeros(N)
    np.add.at(tick, np.clip(pos, 0, N - 1), 1.0)
    win = signal.windows.hann(int(0.30 * SR))
    density = np.maximum(fftconvolve(tick, win / win.sum(), 'same') * SR, 0.01)
    span = (pos - pos[0]) / max(1, pos[-1] - pos[0])
    rate = density[np.clip(pos, 0, N - 1)]

    # 挑主角：每一小段时间里最有分量的那一块，声音完整、靠前。其余都响，但退到后面当雨点。
    # 间隔跟着拼装进度从 70 毫秒一路缩到 14 毫秒，不看事件有多密，所以怎么排都听得出越来越快
    space = np.where(rate < 12, 0.0, 0.110 * (0.010 / 0.110) ** (span ** .7)) * SR
    lead = np.zeros(len(pos), bool)
    weight = 0.6 * mass + rng.uniform(0, 0.6, len(pos)) + np.where(np.array(kinds) == '小件', -0.25, 0)
    i = 0
    while i < len(pos):
        j = i
        while j < len(pos) and pos[j] <= pos[i] + space[i]:
            j += 1
        lead[i + int(np.argmax(weight[i:max(j, i + 1)]))] = True
        i = max(j, i + 1)

    # 最后那颗螺丝开拧以后，别的声音让开，越靠近咔哒让得越多
    c0, c1, click = at(screw_start), at(T.CLICK - SCREW_GAP), at(T.CLICK)
    away = np.interp(pos, [c0 - 2400, c0, c1, click - 1], [0, -10, -16, -24])

    bus = Bus()
    for i, p in enumerate(pos):
        if p >= click - 480:                     # 咔哒单独做，这里不重复
            continue
        k, m = kinds[i], mass[i]
        # 越拼越快，敲击也一点点变高变紧，攒着劲
        pitch = 1.0 + 0.16 * span[i] ** 1.5
        if lead[i]:
            ring = np.interp(rate[i], [4, 40, 200, 900], [0.45, 0.38, 0.32, 0.26])     # 被夹住的零件，余音很短
            crisp = np.interp(rate[i], [10, 120, 900], [1.0, 1.4, 1.9])   # 越密越脆，雨点才立得住
            g, late = snap(k, m, rng, pitch, ring, crisp)
            if i % 4:                            # 密了以后低处只留给每四块里的一块，不然糊成一团
                g = band(g, float(np.interp(rate[i], [15, 80, 500], [40, 160, 420])), None, 1)
            level = -31 + 6.0 * m + 7.0 * span[i] + rng.normal(0, 1.8)
            wet = np.interp(rate[i], [4, 60, 400], [0.12, 0.09, 0.04])
            bus.add(g, p - late, pan[i], db(level + away[i]), near=0.18, far=wet)
            if rate[i] < 30:                     # 稀的时候听得见它飞过来
                d = float(np.clip(0.42 - rate[i] * 0.008, 0.16, 0.42))
                w = swish(rng, d, 260 + 300 * (1 - m), 900 + 1500 * (1 - m))
                bus.add(w, p - int(d * 0.93 * SR), pan[i], db(-46 + 5 * m + away[i]), far=0.05)
        else:
            g = hit(k, m * 0.8, rng, 0.40, pitch * 1.06)
            level = -35 + 6 * m - 9.2 * np.log10(max(rate[i], 40) / 40) + rng.normal(0, 3.5)
            bus.add(g, p, pan[i] * 1.15, db(level + away[i]), near=0.12)

    # 几百块一起飞的风声，跟着密度涨上来
    n0 = at(T.ASSEMBLE)
    wind = rng.standard_normal((2, N - n0))
    fly = np.zeros(N + 1); ev = [e for e in events if float(e['frame']) < T.CLICK - .5]
    for e in ev:
        z = float(e['frame']); q = .15 + float(e.get('mass', .3)); s0 = float(e.get('start', z - 24)); fly[int(np.clip(at(s0), 0, N))] += q; fly[int(np.clip(at(z), 0, N))] -= q
    fly = np.maximum(np.cumsum(fly)[:N], 0)
    up = np.clip(.42 + .58 * np.log10(np.maximum(fly[n0:], .3) / 3) / 1.9, 0, 1) * ramp(0, int(.12 * SR), N - n0)
    up = np.clip(uniform_filter1d(up, int(0.2 * SR)), 0, 1)
    tt_up = lambda tt: np.interp(tt * SR, np.arange(N - n0), up)
    wind = tv_filter(wind, lambda tt, ff: lowpass_gain(420 + 1900 * tt_up(tt) ** 1.4, ff)
                     / (1 + ((170 + 250 * tt_up(tt))[None] / np.maximum(ff, 1)[:, None]) ** 4))
    wind *= up ** 1.6 * (1 - ramp(c0 - n0 - 2400, c0 - n0 + 2400, N - n0))
    wind *= db(-39) / np.sqrt((wind[:, up > 0.5] ** 2).mean() if (up > 0.5).any() else 1)
    bus.dry[:, n0:] += wind
    x = bus.render(ir_near, ir_far)
    x[:, :n0] = 0
    x[:, n0:n0 + 480] *= np.linspace(0, 1, 480)  # 有零件一开拼就到位时，免得从半截声音切进来
    # 慢慢推的总音量：不管事件怎么排，整段都从轻一路涨到响。只补大势，一下一下的轻重不动
    last = max(int(pos[pos < c0].max()) if (pos < c0).any() else c0, n0 + SR)
    w = signal.windows.hann(int(0.9 * SR))
    now = 10 * np.log10(np.maximum(fftconvolve((k_weight(x) ** 2).sum(0), w / w.sum(), 'same'), 1e-9))
    goal = np.interp(np.arange(N), [pos[0], last - int(0.25 * SR)], ASSEMBLY_DB)
    fader = np.clip(goal - now, -6, 6)
    fader[:pos[0]], fader[last - int(0.30 * SR):] = fader[pos[0]], fader[last - int(0.30 * SR)]
    x *= db(uniform_filter1d(fader, int(0.4 * SR)))
    x = 0.30 * np.tanh(x / 0.30)                 # 个别敲得太尖的压圆一点，最响的位置留给咔哒
    # 号令：开拼那一下，低低地吸一口气，不能盖过第一块
    call = swish(rng, 0.42, 130, 420, 0.7) * db(-33)
    x[:, n0 + 300:n0 + 300 + len(call)] += call
    # 咔哒之前要留一口真空
    hush = ramp(c1, c1 + int(0.06 * SR)) * (1 - ramp(click - 60, click))
    x *= 1 - 0.97 * hush
    x[:, click:] *= np.exp(-np.arange(N - click) / (0.03 * SR)) * 0.03
    return x, dict(lead=lead, density=density, pos=pos)


def ratchet(screw_start, ir_near, ir_far):
    """最后一颗螺丝：拧四把，一把比一把慢、比一把紧，听得见一牙一牙，最后一牙最重，停手。"""
    rng = np.random.default_rng(505)
    bus = Bus()
    a, b = screw_start / T.FPS, (T.CLICK - SCREW_GAP) / T.FPS
    strokes = 4
    part = np.array([0.22, 0.23, 0.25, 0.30]) * (b - a)
    start = a + np.concatenate([[0], np.cumsum(part)[:-1]])
    for s in range(strokes):
        last = s == strokes - 1
        dur = part[s] * (0.80 if not last else 0.97)
        n = int(dur * SR)
        t = np.arange(n) / SR
        # 牙：第一把每秒约 45 下，最后一把约 22 下，间隔和音高都不匀，每一牙是一小声硬金属带一点木头似的闷
        gap = 1 / np.interp(s, [0, 3], [45, 22])
        teeth, p = [], 0.002
        while p < dur - 0.008:
            teeth.append(p)
            p += gap * rng.uniform(0.88, 1.12)
        teeth = np.array(teeth)
        clicks = np.zeros(n + 4800)
        grip = np.zeros(n)
        for i, w in enumerate(teeth):
            end = last and i == len(teeth) - 1
            tone = rng.uniform(0.90, 1.10)
            g = hit('螺丝', 0.70, rng, 0.20, 0.86 * tone, 1.3, 1.6)[:2400]
            thunk = hit('键帽', 0.55, rng, 0.8, rng.uniform(0.78, 1.16), 1.2)[:2400]
            k = int(w * SR)
            amp = db(rng.normal(0, 1.2) + 4.0 * end)
            clicks[k:k + len(g)] += g * amp
            clicks[k:k + len(thunk)] += thunk * amp * (0.26 + 0.08 * s)
            # 牙和牙之间蹭着走：刚过一牙最松，快到下一牙越蹭越紧
            nxt = int((teeth[i + 1] if i + 1 < len(teeth) else w + gap) * SR)
            if not end:
                e = min(nxt, n)
                grip[k:e] = np.linspace(0, 1, max(nxt - k, 1))[:e - k] ** 1.8 * rng.uniform(0.6, 1.0)
        # 摩擦声：沙沙的噪声激起几处不成倍数的窄共振，音高不往上走，最后一把更闷
        nz = rng.standard_normal(n + 4096)
        rough = 1 + 0.8 * band(rng.standard_normal(n + 4096), 60, 240) / 0.09
        nz = nz * np.clip(rough, 0.1, 3.0)
        scrape = np.zeros(n)
        for fc, bw, amp in ((2150, 380, 1.0), (3370, 520, 0.8), (5240, 760, 0.6), (7100, 1000, 0.45)):
            fc = fc * (0.82 if last else 1 - 0.03 * s) * rng.uniform(0.96, 1.04)
            y = band(nz, fc - bw / 2, fc + bw / 2, 1)[4096:]
            scrape += y / y.std() * amp * (0.7 if last and fc > 4000 else 1)
        scrape *= uniform_filter1d(grip, 96)
        g = clicks / loud10(clicks)
        g[:n] += scrape / loud10(scrape) * db(-9)
        bus.add(g, int(start[s] * SR), 0.06, db(-25.5 + 1.2 * s), near=0.16, far=0.03)
    x = bus.render(ir_near, ir_far)
    cut = at(T.CLICK)
    x *= 1 - ramp(at(T.CLICK - SCREW_GAP) + int(0.05 * SR), cut - 1200)
    return x


def final_click(ir_near, ir_far):
    """咔——哒。全片最要紧的一声：前一下脆，后一下沉，中间隔六十毫秒。锁扣是被卡死的，两下都收得很干。"""
    rng = np.random.default_rng(606)
    p = at(T.CLICK)
    bus = Bus()

    def tone(modes, dur, noise, nd, hp):
        n = int(dur * SR)
        t = np.arange(n) / SR
        g = sum(a * np.sin(2 * np.pi * f * t + ph) * np.exp(-t / d) for f, a, d, ph in modes)
        g += band(rng.standard_normal(n), hp, None, 1) * np.exp(-t / nd) * noise
        g[:4] *= np.linspace(0.25, 1, 4)
        return g * (0.5 + 0.5 * np.cos(np.pi * np.clip((t / dur - 0.8) / 0.2, 0, 1)))

    def cloud(count, lo, hi, d0, tilt, amp):
        """一大把散开的短共振，密到听不出固定的音，只听得出是块硬金属。"""
        f = np.exp(np.linspace(np.log(lo), np.log(hi), count) + rng.uniform(-0.5, 0.5, count) * np.log(hi / lo) / count)
        a = amp * (f / lo) ** -tilt * rng.lognormal(0, 0.30, count)
        return [(q, w, d0 * (700 / q) ** 0.45, ph) for q, w, ph in zip(f, a, rng.uniform(0, 2 * np.pi, count))]

    ka = tone(cloud(22, 1300, 12000, 0.0150, 0.05, 0.42), 0.09, 1.6, 0.0008, 2500)
    ka2 = tone(cloud(10, 2600, 9000, 0.0090, 0.2, 0.5), 0.04, 0.8, 0.0006, 3500)
    da = tone([(105, 1.50, .022, 0.2), (210, 1.50, .018, 0.1), (330, 1.35, .014, 0.0), (505, 0.70, .015, 0.4)]
              + cloud(40, 700, 9000, 0.020, 0.10, 0.62), 0.16, 2.2, 0.0014, 1200)
    ka, ka2, da = (g / np.abs(g).max() for g in (ka, ka2, da))
    da, ka = np.tanh(1.5 * da) / np.tanh(1.5), np.tanh(1.3 * ka) / np.tanh(1.3)
    bus.add(ka, p, -0.03, db(-3.6), near=0.15, far=0.02)
    bus.add(ka2, p + int(0.021 * SR), 0.03, db(-20), near=0.15)
    q = p + int(0.062 * SR)
    bus.add(da, q, 0.02, db(-1.5), near=0.10, far=0.02)
    for dt, lv in ((0.008, -14), (0.015, -14)):  # 坐实后弹两下，极小
        nudge = tone(cloud(16, 900, 9000, 0.010, 0.25, 0.6), 0.05, 1.0, 0.0006, 2000)
        bus.add(nudge / np.abs(nudge).max(), q + int(dt * SR), 0.0, db(-2.0 + lv), near=0.10)
    x = bus.render(ir_near, ir_far)
    return x * (1 - ramp(p + int(0.62 * SR), at(T.IGNITE) - 300))


def engine(exit_frame, ir_near, ir_far):
    """点火：嘶，轰，往上冲，烟盖过来闷下去。"""
    rng = np.random.default_rng(707)
    ig, lift, smoke, end = (T.seconds(f) for f in (T.IGNITE, T.LIFTOFF, T.FULL_SMOKE, T.END))
    out_ = exit_frame / T.FPS
    wh = ig + HISS / T.FPS
    t = np.arange(N) / SR
    n0 = at(T.IGNITE)
    out = np.zeros((2, N))

    # 嘶：燃气先放出来，压力往上顶，轰的那一刻被吞掉
    hiss = rng.standard_normal((2, N))
    hiss = band(hiss, 2600, 11000) + 0.55 * band(hiss, 5200, 7400) + 0.4 * band(hiss, 900, 1800)
    env = np.where(t < ig, 0, (1 - np.exp(-(t - ig).clip(0) / 0.012)) * (0.45 + 0.55 * ((t - ig) / (wh - ig)).clip(0, 1) ** 1.5))
    env *= np.where(t > wh, np.exp(-(t - wh).clip(0) / 0.10), 1)
    out += hiss * env * db(-24) / hiss.std()
    bus = Bus()
    for k, dt in enumerate((0.055, 0.100, 0.138, 0.170)):   # 电火花点了几下
        bus.add(hit('小件', 0.1, rng, 0.7, 1.35, 2), n0 + int(dt * SR), (-1) ** k * 0.2, db(-23 + k), near=0.3)

    # 第一口火：画面里点火后第一帧先喷了一小口，噗
    n = int(0.16 * SR)
    s = np.arange(n) / SR
    pf = band(rng.standard_normal((2, n + 2048)), 200, 1500)[:, 2048:] * np.exp(-s / 0.022) * (1 - np.exp(-s / 0.004))
    k = at(T.IGNITE + 1)
    out[:, k:k + n] += pf / loud10(pf.mean(0)) * db(-22)

    # 轰鸣的原料先按恒定音高做，再整体变速，音高就跟着火箭走
    m = N - n0 + SR * 2
    unit = lambda x: x / x.std()
    raw = rng.standard_normal((2, m))
    raw = raw * 0.8 + raw[::-1] * 0.45
    # 大起伏：一秒三到八次，忽强忽弱，上下四分贝
    gust = band(rng.standard_normal(m + SR), 3, 8)[SR:]
    gust = np.clip(gust / gust.std(), -1.7, 1.7)
    # 撕裂：一秒二三十次的尖峰，猛地冒出来再慢慢落，大小不一，不是平滑的抖
    tear = np.zeros(m + SR)
    p = 0
    while p < m:
        w = int(rng.uniform(0.010, 0.030) * SR)
        amp = min(rng.lognormal(0, 0.70), 4.5)
        s = np.arange(int(w * 1.6))
        tear[p:p + len(s)] += amp * (1 - np.exp(-s / 30)) * np.exp(-s / (w * 0.30))
        p += int(1 / rng.uniform(20, 60) * SR)
    tear = tear[:m] / tear[:m].mean()
    # 刚点着时火是一口气顶上去的，不忽强忽弱；离桌以后才放开了晃
    loose = np.interp(np.arange(m) / SR, [0, lift - ig, lift - ig + 0.60], [0.05, 0.12, 1.0])
    gust, tear = gust * loose, 1 + (tear - 1) * (0.35 + 0.65 * loose)

    # 火焰本身就是一大片叠在一起的小冲击波，每一粒都是猛压一下再吸回去。粒的大小差得很多，所以有颗粒，不是瀑布
    def shocks(rate, lo, hi, spread, top, gate):
        y = np.zeros((2, m + SR // 4))
        cdf = np.cumsum(gate)
        hits = np.searchsorted(cdf, rng.uniform(0, cdf[-1], int(rate * m / SR)))
        size = np.minimum(rng.lognormal(0, spread, len(hits)), top)
        for h, amp in zip(hits, size):
            d = np.exp(rng.uniform(np.log(lo), np.log(hi)))
            n = int(d * 6 * SR) + 8
            s = np.arange(n) / SR
            g = np.exp(-s / d) - 0.45 * np.exp(-s / (d * 2.2))
            g += 0.45 * rng.standard_normal(n) * np.exp(-s / (d * 0.6))
            g[0] *= 0.5
            pn = rng.uniform(-0.75, 0.75)
            y[0, h:h + n] += g * amp * np.sqrt((1 - pn) / 2)
            y[1, h:h + n] += g * amp * np.sqrt((1 + pn) / 2)
        return y[:, :m], hits, size

    blaze = db(4.0 * gust)
    grit, _, _ = shocks(900, 0.0004, 0.0035, 0.90, 6.0, blaze * tear ** 1.3)
    grit = unit(band(grit, 240, 7000, 1))
    crack, hits, size = shocks(60, 0.0004, 0.0022, 0.85, 6.0, blaze ** 1.5 * tear)
    crack = unit(band(crack, 900, 12000))
    # 每粒大爆裂冒头的时候，别的声音让三分贝，让十五毫秒
    duck = np.zeros(m + SR // 4)
    dip = np.hanning(int(0.016 * SR))
    for h in hits[size > 1.6]:
        duck[h:h + len(dip)] = np.maximum(duck[h:h + len(dip)], dip)
    duck = db(-3.0 * np.roll(duck, -int(0.004 * SR))[:m])
    # 低频过一道失真，长出中频的牙，手机小喇叭放不出低音，也能靠这层听出力气
    growl = unit(band(raw, 95, 150, 2))
    growl = unit(band(np.tanh(2.6 * growl + 0.7), 260, 3200, 1))
    rip = 0.42 + 0.58 * tear
    deep = 1.05 * unit(band(raw, 28, 80)) * db(2.0 * gust) + 0.60 * unit(band(raw, 75, 240)) * blaze * rip ** 0.6
    body = 0.34 * unit(band(raw, 240, 1300)) * blaze * rip + 0.50 * growl * blaze * rip + 1.25 * grit
    deep, body = deep * duck, body * duck

    speed = curve(((ig, .80), (wh, .82), (lift, .95), (lift + .45, 1.22), (out_, 1.30),
                   (out_ + .30, .98), (smoke, .74), (end, .62)))
    where = np.cumsum(speed[n0:]) / SR * SR
    warp = lambda x: np.stack([map_coordinates(c, [where], order=3, mode='nearest') for c in x])
    deep, body, crackle = warp(deep), warp(body), warp(crack)
    # 推力跟画面里的火焰同一条路子：轰出来先是一半，一路顶上去，离桌后那一下最猛
    tt = t[n0:]
    thrust = curve(((ig, 0), (wh - .012, 0), (wh + .035, .56), (wh + .10, .92), (wh + .17, 1.14), (lift, 1.24), (lift + .10, 1.46),
                    (lift + .35, 1.15), (out_, 1.10), (out_ + .35, .74), (smoke, .60), (end, .36)))[n0:]
    snap_in = np.clip((tt - wh) / 0.006, 0, 1)
    # 离得越高越亮越宽，冲出画面以后暗下去，再被烟盖住
    fc = curve(((ig, 4200), (wh, 4200), (lift, 6500), (lift + .5, 10000), (out_, 15000), (out_ + .30, 5200), (smoke - .12, 1900),
                (smoke + .12, 620), (end, 300)))[n0:]
    wide = curve(((ig, .45), (lift, .60), (out_ - .15, 1.45), (out_ + .3, 1.2), (end, .9)))[n0:]
    dull = lambda x: tv_filter(x, lambda a, f: lowpass_gain(np.interp(a, tt - tt[0], fc), f, 1.6))
    dens = curve(((ig, .5), (lift, .8), (lift + .35, 1.15), (out_, 1.25), (smoke, .30), (end, 0)))[n0:]
    flame = np.tanh(0.8 * 0.150 * deep * thrust * snap_in) / 0.8 + dull(0.175 * body * thrust * snap_in)
    flame += dull(crackle * 0.125 * dens * thrust * snap_in)
    mid, side = (flame[0] + flame[1]) / 2, (flame[0] - flame[1]) / 2 * wide
    flame = np.stack([mid + side, mid - side])

    # 两记闷推：火轰出来一下，离桌再一下更沉的
    def shove(frame, amp, fall, air):
        n = int(0.55 * SR)
        s = np.arange(n) / SR
        f = 40 + 45 * np.exp(-s / 0.030)
        g = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-s / fall) * (1 - np.exp(-s / 0.003))
        puff = band(rng.standard_normal((2, n + 2048)), 220, 1500)[:, 2048:] * np.exp(-s / 0.060) * (1 - np.exp(-s / 0.002))
        k = at(frame) - n0
        flame[:, k:k + n] += (0.75 * g + air * puff / puff.std() * 0.165) * amp

    shove(T.IGNITE + HISS, 0.36, 0.13, 1.0)
    shove(T.LIFTOFF, 0.45, 0.20, 0.8)

    # 从头顶掠过去的那一阵，左右拉开
    w = int(0.90 * SR)
    pas = band(rng.standard_normal((2, w)), 320, 3600)
    u = np.linspace(0, 1, w)
    pas *= np.where(u < .55, (u / .55) ** 2.5, np.cos((u - .55) / .45 * np.pi / 2) ** 2)
    p = at(exit_frame) - n0 - int(0.55 * w)
    e = min(p + w, flame.shape[1])
    flame[:, p:e] += (pas * db(-23) / pas.std())[:, :e - p]

    # 烟涌过来：厚、软、宽，把一切闷住
    fog = rng.standard_normal((2, N - n0))
    rise = curve(((ig, 0), (lift, .10), (smoke - .45, .42), (smoke - .02, 1.0), (smoke + .18, .80), (end, .55)))[n0:]
    fog_fc = curve(((ig, 500), (smoke - .3, 1100), (smoke, 850), (smoke + .2, 420), (end, 240)))[n0:]
    fog = tv_filter(fog, lambda a, f: lowpass_gain(np.interp(a, tt - tt[0], fog_fc), f, 1.7)
                    / (1 + (95 / np.maximum(f, 1)) ** 4)[:, None])
    fog *= rise * db(-16) / fog[:, at(T.FULL_SMOKE) - n0 - 4800:at(T.FULL_SMOKE) - n0].std()

    flame = np.tanh(ENGINE_DRIVE * flame) / ENGINE_DRIVE     # 只有不到百分之一的尖顶碰得到这里，压圆一点，不靠限幅硬拽
    out[:, n0:] += flame + fog
    bus.far[:, n0:] += flame * 0.16 + fog * 0.10
    bus.near[:, n0:] += flame * 0.10
    out += bus.render(ir_near, ir_far)
    # 收尾：半秒里慢慢没进烟里，最后一个采样正好归零
    return out * (1 - ramp(at(T.FULL_SMOKE) - int(0.06 * SR), N - 1)) ** 1.15


# ───────────────────────── 合成总线 ─────────────────────────

def true_peak(x):
    """四倍过采样量出来的真峰值（线性）。x 是 (2, n)。"""
    return np.abs(signal.resample_poly(x, 4, 1, axis=1, window=('kaiser', 9.0))).max()


def limiter(x, ceiling, look=0.0035, release=0.09):
    """提前看几毫秒的限幅，按真峰值算，左右一起压，不削顶。返回 (声音, 增益)。"""
    up = np.abs(signal.resample_poly(x, 4, 1, axis=1, window=('kaiser', 9.0))).max(0).reshape(-1, 4).max(1)
    up = np.maximum(up, np.roll(up, 1))
    need = np.minimum(1.0, ceiling / np.maximum(up, 1e-9))
    w = int(look * SR) | 1
    held = minimum_filter1d(need, 2 * w + 1)
    # 松手要慢：往回爬的速度有上限
    g = to_db(held)
    if g.min() < 0:
        step = np.exp(-1 / (release * SR))
        idx = np.flatnonzero(g < 0)
        lo, hi = idx[0], min(len(g), idx[-1] + int(release * 8 * SR))
        cur, seg = 0.0, g[lo:hi].tolist()
        for i, v in enumerate(seg):
            cur = min(v, cur * step)
            seg[i] = cur
        g[lo:hi] = seg
    win = signal.windows.hann(w + 2)[1:-1]
    g = fftconvolve(np.pad(db(g), w, mode='edge') - 1, win / win.sum(), 'same')[w:-w] + 1
    g[np.abs(g - 1) < 1e-9] = 1.0                # 没压到的地方一点不碰，循环段才能严丝合缝
    return x * g, g


def build(events=None, screw_start=None, exit_frame=None, detail=False, parts=None, placeholder=False):
    """做整条声音，返回 (采样数, 2)，-1 到 1，长度正好 END/FPS 秒。

    events       咬合事件，见文件开头。没有就报错，不会悄悄换成占位的
    screw_start  最后一颗螺丝从第几帧开始拧，默认 CLICK-21，拧到 CLICK-5 停手
    exit_frame   火箭喷口冲出画面上沿那一帧，默认约离桌后 1.4 秒，掠过声、音高、远近都跟着它走
    detail       True 时再返回各条分轨，自查用
    parts        零件总数，用来和事件对账。事件文件里写了 "parts" 就不用再传
    placeholder  True 时用占位事件表，只给试听用
    """
    if isinstance(events, dict):
        parts = parts or events.get('parts')
        screw_start = events.get('screw_start') if screw_start is None else screw_start
        exit_frame = events.get('exit_frame') if exit_frame is None else exit_frame
        events = events['events']
    if placeholder:
        if events:
            raise ValueError('给了事件表就别再开占位')
        events = placeholder_events()
        parts = len(events) + 1
    screw_start = T.CLICK - SCREW_LEAD if screw_start is None else float(screw_start)
    screw_start = min(max(screw_start, T.ASSEMBLE + 24), T.CLICK - SCREW_GAP - 8)
    check_events(events, parts, screw_start)
    if exit_frame is None:
        exit_frame = T.LIFTOFF + 0.68 * (T.FULL_SMOKE - T.LIFTOFF)
    exit_frame = min(max(float(exit_frame), T.LIFTOFF + 13), T.FULL_SMOKE - 10)
    rng = np.random.default_rng(1)
    room = impulse_response(rng, ((60, .42), (500, .34), (3000, .26), (10000, .16)), 0.5, 0.002, early=7)
    hall = impulse_response(rng, ((60, 1.5), (500, 1.45), (3000, 1.05), (10000, .55)), 1.9, 0.014)
    asm, info = assembly(events, screw_start, room, hall)
    stems = {
        '底噪': room_tone(),
        '炸开': explosion(room, hall),
        '悬停': hover(room, hall),
        '咬合': asm,
        '拧螺丝': ratchet(screw_start, room, hall),
        '咔哒': final_click(room, hall),
        '点火': engine(exit_frame, room, hall),
    }
    # 十二赫兹以下的漂移听不见还占余量，去掉。只处理循环段以外才出声的几轨，悬停那四秒一点不碰
    sos = signal.butter(2, 12, 'highpass', fs=SR, output='sos')
    for name in ('咬合', '咔哒', '点火'):
        stems[name] = signal.sosfilt(sos, stems[name], axis=1)
    x = sum(stems.values())
    x[:, :240] *= np.linspace(0, 1, 240)
    x[:, -480:] *= np.linspace(1, 0, 480)
    x, g = limiter(x, db(CEILING_DB - 0.05))
    peak = true_peak(x)
    if peak > db(CEILING_DB):
        x *= db(CEILING_DB) / peak
    assert x.shape == (2, N) and np.isfinite(x).all()
    if detail:
        info.update(unknown={str(e.get('kind')) for e in events if not known(e.get('kind', '小件'))}, gain=g, screw_start=screw_start, exit_frame=exit_frame, parts=parts, placeholder=placeholder)
        return x.T, stems, info
    return x.T


def write_wav(path, x):
    """写 48 kHz、24 位、立体声 wav。"""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    q = np.clip(np.round(np.asarray(x) * 8388607), -8388608, 8388607).astype('<i4')
    raw = q.reshape(-1, 1).view('u1').reshape(-1, 4)[:, :3].tobytes()
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(3)
        w.setframerate(SR)
        w.writeframes(raw)
    return path


def cut(x, start, end, fade_in=4.0, fade_out=4.0):
    """按帧切一段 [start, end)，两头各做几毫秒淡入淡出防爆音。悬停循环两头都传 0，一个采样都不动。"""
    y = np.array(x[at(start):at(end)])
    a, b = int(fade_in * SR / 1000), int(fade_out * SR / 1000)
    if a:
        y[:a] *= np.linspace(0, 1, a)[:, None]
    if b:
        y[-b:] *= np.linspace(1, 0, b)[:, None]
    return y


def export_segments(x, folder, segments=None, stem='audio'):
    """切出四段 wav，返回 {段名: 路径}。segments 可以换成 {段名: (起始帧, 结束帧)}。"""
    done = {}
    for name, (a, b) in (segments or SEGMENTS).items():
        loop = (a, b) == (T.HOVER, T.HOVER + T.LOOP)
        # 从炸开那一帧切进来时不淡入，不然「砰」的头一下就软了
        y = cut(x, a, b, 0 if loop or a == T.EXPLODE else 4.0, 0 if loop else 4.0)
        done[name] = write_wav(os.path.join(folder, f'{stem}_{name}.wav'), y)
    return done


def media_peak(path):
    """把任何带声音的文件解码回来，量真峰值（dBTP）。"""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vn', '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'],
                         check=True, capture_output=True).stdout
    return float(to_db(true_peak(np.frombuffer(raw, '<f4').reshape(-1, 2).T.astype(float))))


def verify(path, limit=-1.0):
    """成品编完必须过这一关：解码后的真峰值超过 -1 dB 就报错。"""
    peak = media_peak(path)
    if peak > limit:
        raise ValueError(f'{path} 解码后真峰值 {peak:.2f} dBTP，超过 {limit}。声音要用 audio.AAC_ARGS 编，还超就把 CEILING_DB 调低')
    return peak


def aac_peak(wav):
    """按成品的编法试编一次，返回解码后的真峰值。"""
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 'a.m4a')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, *AAC_ARGS, p], check=True)
        return media_peak(p)


# ───────────────────────── 自查 ─────────────────────────

def momentary(x, win=0.4, hop=0.01):
    """瞬时响度曲线（LUFS）。"""
    k = (k_weight(x) ** 2).sum(0)
    c = np.concatenate([[0], np.cumsum(k)])
    n = int(win * SR)
    centers = np.arange(0, x.shape[1], int(hop * SR))
    lo, hi = np.clip(centers - n // 2, 0, x.shape[1]), np.clip(centers + n // 2, 0, x.shape[1])
    return centers / SR, -0.691 + 10 * np.log10(np.maximum((c[hi] - c[lo]) / n, 1e-12))


def fall_time(y, drop):
    """从最响的地方掉下去 drop 分贝要多少毫秒。y 是 (2, n)，三毫秒窗。"""
    e = np.sqrt(np.maximum(uniform_filter1d((y ** 2).sum(0), 144), 0))
    p = e.argmax()
    return np.flatnonzero(e[p:] > e.max() * db(-drop))[-1] / SR * 1000


def check(x, stems, info, png, wavs=()):
    """量数字、画图，返回一段文字。最后一段是逐条过关的单子，有「不行」就别交。"""
    x = x.T
    lines, judged = [], []
    env5 = 10 * np.log10(uniform_filter1d((k_weight(x) ** 2).sum(0), 240) + 1e-12)
    say = lambda *a: lines.append(' '.join(str(s) for s in a))
    judge = lambda ok, text: judged.append(('行　' if ok else '不行') + ' ' + text)
    say('事件表：' + ('占位的，只能试听，不能进成品' if info['placeholder'] else f'真的，零件 {info["parts"]} 个，已对上账'))
    say(f'长度 {x.shape[1]} 采样 = {x.shape[1] / SR:.4f} 秒，应为 {T.END / T.FPS:.4f} 秒')
    say(f'真峰值 {to_db(true_peak(x)):.2f} dBTP，采样峰值 {to_db(np.abs(x).max()):.2f} dBFS，直流 {np.abs(x.mean(1)).max():.1e}')
    say(f'限幅最多压 {-to_db(info["gain"].min()):.1f} dB，压过的时间占 {(info["gain"] < 0.999).mean() * 100:.1f}%')

    phone = band(x.mean(0, keepdims=True), 300, None, 4)
    tm, lm = momentary(x)
    _, lp = momentary(np.repeat(phone, 2, 0))
    s = T.seconds
    spans = {'开头安静': (0, T.EXPLODE), '炸开': (T.EXPLODE, T.HOVER), '悬停': (T.HOVER, T.HOVER + T.LOOP),
             '拼·前段': (T.ASSEMBLE, T.ASSEMBLE + 48), '拼·最密': (info['screw_start'] - 30, info['screw_start'] - 4),
             '拧螺丝': (info['screw_start'], T.CLICK - SCREW_GAP), '咔哒前空隙': (T.CLICK - SCREW_GAP + 1.6, T.CLICK),
             '咔哒': (T.CLICK, T.CLICK + 5), '停半拍': (T.CLICK + 12, T.IGNITE), '嘶': (T.IGNITE, T.IGNITE + HISS),
             '轰鸣': (T.IGNITE + HISS, T.FULL_SMOKE), '烟': (T.FULL_SMOKE, T.END)}
    say('段落            听感RMS  手机RMS  差值  峰值   峭度  亮度(重心Hz)  起伏dB  限幅dB')
    for name, (a, b) in spans.items():
        y, q = x[:, at(a):at(b)], phone[:, at(a):at(b)]
        r = -0.691 + 10 * np.log10((k_weight(x)[:, at(a):at(b)] ** 2).sum(0).mean() + 1e-14)
        r2 = -0.691 + 10 * np.log10(2 * (k_weight(phone)[:, at(a):at(b)] ** 2).mean() + 1e-14)
        mono = y.mean(0)
        k4 = np.mean((mono - mono.mean()) ** 4) / np.mean((mono - mono.mean()) ** 2) ** 2
        sp = np.abs(np.fft.rfft(mono * np.hanning(len(mono)))) ** 2
        cen = (np.fft.rfftfreq(len(mono), 1 / SR) * sp).sum() / sp.sum()
        say(f'{name:　<7} {r:7.1f} {r2:7.1f} {r2 - r:6.1f} {to_db(np.abs(y).max()):6.1f} {k4:6.1f} {cen:7.0f} {env5[at(a):at(b)].std():9.1f} {-to_db(info["gain"][at(a):at(b)].min()):7.1f}')

    loud = lambda y, a, b: -0.691 + 10 * np.log10((k_weight(y)[:, int(a):int(b)] ** 2).sum(0).mean() + 1e-14)
    # 炸开那一下是不是被压平了
    e = at(T.EXPLODE)
    head = x[:, e:e + int(0.06 * SR)]
    crest = (to_db(np.abs(head).max(1)) - to_db(head.std(1))).min()
    top = np.abs(head).max(0).argmax() / SR * 1000
    judge(crest >= 9 and top < 5, f'炸开头 60 毫秒峰均比 {crest:.1f} dB（要 9 以上），最高点在第 {top:.1f} 毫秒（要 5 以内），前 0.3 秒 {loud(x, e, e + 0.3 * SR):.1f} LUFS')
    dip = [loud(x, p, p + 0.1 * SR) for p in np.arange(e + SR, at(T.HOVER) - 1, 0.1 * SR)]
    judge(min(dip) > -37, f'炸开收尾到悬停，每 0.1 秒最轻 {min(dip):.1f} LUFS（要高过 -37）')
    # 拼的过程是不是一路加快、一路变响
    pos, lead = info['pos'], info['lead']
    half = np.arange(pos[0], min(pos[-1], at(info['screw_start'])) - 0.4 * SR, 0.5 * SR)
    beats = [int(((pos >= p) & (pos < p + SR / 2) & lead).sum()) for p in half]
    rise = [loud(x, p, p + SR / 2) for p in half]
    say('拼火箭每半秒：主角', beats, '，响度', [round(float(v), 1) for v in rise])
    third = max(1, len(half) // 3)
    steady = max(0, max(a - b for a, b in zip(rise, rise[1:])))
    judge(np.mean(beats[-third:]) > 2 * np.mean(beats[:third]) and rise[-1] - rise[0] > 6 and steady < 1.2,
          f'越来越密越来越响：主角从每秒 {2 * np.mean(beats[:third]):.0f} 下到 {2 * np.mean(beats[-third:]):.0f} 下，响度涨 {rise[-1] - rise[0]:.1f} dB，中途最多回落 {steady:.1f} dB')
    # 哒收得干不干
    p = at(T.CLICK) + int(0.055 * SR)
    fall = fall_time(x[:, p:p + SR // 2], 20)
    judge(fall <= 70, f'「哒」掉 20 dB 用 {fall:.0f} 毫秒（要 70 以内）')
    # 轰鸣有没有颗粒，最响处在不在离桌那一下
    q = band(x.mean(0), 300, None, 4)[at(T.LIFTOFF + 2):at(T.LIFTOFF + 33)]
    grain, swing = np.mean(q ** 4) / np.mean(q ** 2) ** 2, np.sqrt(np.maximum(uniform_filter1d(q * q, 144), 1e-14))
    swing = to_db(np.quantile(swing, .95)) - to_db(np.quantile(swing, .05))
    judge(grain > 8 and swing > 14, f'轰鸣切掉 300 赫兹以下，峭度 {grain:.1f}（纯噪声是 3，要 8 以上），起伏 {swing:.1f} dB（要 14 以上）')
    burn = [loud(x, p, p + 0.1 * SR) for p in np.arange(at(T.IGNITE + HISS), at(T.LIFTOFF + 6), 0.05 * SR)]
    judge(np.argmax(burn) * 0.05 + 0.05 > (T.LIFTOFF - T.IGNITE - HISS) / T.FPS - 0.05,
          f'点火到离桌每 0.05 秒：{[round(float(v), 1) for v in burn]}，最响要在离桌那一下')

    # 循环接缝
    a, b = at(T.HOVER), at(T.HOVER + T.LOOP)
    seam = np.abs(x[:, a] - x[:, b - 1]).max()
    inner = np.abs(np.diff(x[:, a:b], axis=1))
    say(f'循环接缝跳变 {seam:.6f}，段内相邻采样变化 99.9% 不超过 {np.quantile(inner, .999):.6f}；'
        f'接着往下 5 毫秒和循环开头最大相差 {np.abs(x[:, a:a + 240] - x[:, b:b + 240]).max():.2e}')

    # 咔哒突出多少（听感加权，10 毫秒）
    k = np.sqrt(uniform_filter1d((k_weight(x) ** 2).sum(0), 480))
    kp = np.sqrt(uniform_filter1d((k_weight(np.repeat(phone, 2, 0)) ** 2).sum(0), 480))
    c = at(T.CLICK)
    rain = slice(at(info['screw_start'] - 30), at(info['screw_start'] - 2))
    for tag, v in (('全频', k), ('手机', kp)):
        top = to_db(v[c:c + 9600].max())
        say(f'咔哒（{tag}）比最密那段的平均高 {top - to_db(np.sqrt((v[rain] ** 2).mean())):.1f} dB，比那段最响一下高 {top - to_db(v[rain].max()):.1f} dB，'
            f'比拧螺丝最响高 {top - to_db(v[at(info["screw_start"]):at(T.CLICK - SCREW_GAP)].max()):.1f} dB，'
            f'比前 80 毫秒高 {top - to_db(v[c - 4320:c - 480].max()):.1f} dB，比停半拍后半高 {top - to_db(v[at(T.IGNITE) - 9600:at(T.IGNITE) - 480].max()):.1f} dB')
    # 有没有意外的爆音：分段内找孤立的采样跳变
    j = np.abs(np.diff(x, 2, axis=1)).max(0)
    for name, p in (('炸开前', at(T.EXPLODE) - 1), ('悬停起', a), ('开拼', b), ('点火', at(T.IGNITE))):
        say(f'切点 {name} 处的跳变 {j[max(p - 3, 0):p + 3].max():.5f}')
    say(f'最后 1 毫秒峰值 {to_db(np.abs(x[:, -48:]).max()):.1f} dBFS，最后 50 毫秒 {to_db(np.abs(x[:, -2400:]).max()):.1f} dBFS')
    n_late = int((info['pos'] >= at(info['screw_start'])).sum())
    say(f'事件 {len(info["pos"])} 个，主角 {int(info["lead"].sum())} 个，最密每秒 {info["density"].max():.0f} 个，'
        f'拧螺丝开始以后还有 {n_late} 个（这些会自动让轻）')
    if not info['placeholder']:
        say('没认出材质、按小件处理的零件名：', '、'.join(sorted(info['unknown'])) or '没有')
    judge(to_db(k[c:c + 9600].max()) - to_db(k[at(T.ASSEMBLE):at(info['screw_start'])].max()) > 5, '咔哒比拼的时候最响一下至少高 5 dB')
    judge(seam < 0.01, '循环首尾接得上')
    for p in wavs:
        v = aac_peak(p)
        judge(v <= -1, f'{os.path.basename(p)} 压成 AAC 再解开，真峰值 {v:.2f} dBTP（要 -1 以下）')
    judge(not info['placeholder'], '用的是真事件表')
    draw(x, phone, stems, info, tm, lm, lp, png)
    return '\n'.join(lines + ['过关单'] + judged)


def spectrogram(y, w, h, fmin=30, fmax=20000, floor=-95, t0=0, t1=None):
    """对数频率的频谱图，返回 (h, w, 3)。"""
    from PIL import Image
    seg = y[int(t0 * SR):int((t1 or len(y) / SR) * SR)]
    nper = 2048 if len(seg) > 4 * SR else 1024
    f, _, z = signal.stft(seg, SR, nperseg=nper, nfft=4096, noverlap=nper - max(24, min(nper // 4, len(seg) // w)))
    p = to_db(z)
    rows = np.geomspace(fmax, fmin, h)
    p = np.stack([p[int(np.clip(r / f[1], 0, len(f) - 1))] for r in rows])
    v = np.clip((p - floor) / (-22 - floor), 0, 1)
    v = np.asarray(Image.fromarray((v * 255).astype('u1')).resize((w, h), Image.BILINEAR)) / 255.0
    stops = np.array([[8, 8, 16], [48, 18, 92], [150, 38, 100], [230, 92, 48], [252, 200, 90], [255, 255, 235]], float)
    q = v * (len(stops) - 1)
    i = np.minimum(q.astype(int), len(stops) - 2)
    return (stops[i] + (stops[i + 1] - stops[i]) * (q - i)[..., None]).astype('u1')


def draw(x, phone, stems, info, tm, lm, lp, png):
    from PIL import Image, ImageDraw, ImageFont
    W, L, R = 1800, 70, 20
    font = ImageFont.load_default(15)
    try:
        font = ImageFont.truetype(TOOLS + '/font/nsc-500.ttf', 16)
    except OSError:
        pass
    img = Image.new('RGB', (W, 1330), (250, 250, 248))
    d = ImageDraw.Draw(img)
    w = W - L - R
    dur = N / SR
    marks = (('炸开', T.EXPLODE), ('悬停', T.HOVER), ('开拼', T.ASSEMBLE), ('拧', info['screw_start']), ('咔哒', T.CLICK),
             ('点火', T.IGNITE), ('离桌', T.LIFTOFF), ('出画', info['exit_frame']), ('满烟', T.FULL_SMOKE))

    def spec(y0, h, y, title, t0=0, t1=dur, ticks=()):
        img.paste(Image.fromarray(spectrogram(y, w, h, t0=t0, t1=t1)), (L, y0))
        for fr in (100, 300, 1000, 3000, 10000):
            yy = y0 + h * np.log(20000 / fr) / np.log(20000 / 30)
            d.text((8, yy - 9), str(fr), fill=(60, 60, 60), font=font)
            d.line((L, yy, L + 8, yy), fill=(255, 255, 255))
        d.text((L + 6, y0 - 22), title, fill=(20, 20, 20), font=font)
        for name, f in ticks:
            xx = L + (f / T.FPS - t0) / (t1 - t0) * w
            if L <= xx <= L + w:
                d.line((xx, y0, xx, y0 + h), fill=(120, 220, 255))
                d.text((xx + 3, y0 + 2 + 18 * (name in ('离桌', '咔哒', '满烟'))), name, fill=(200, 240, 255), font=font)

    source = '占位事件，只能试听' if info['placeholder'] else f'真事件，零件 {info["parts"]} 个'
    spec(30, 330, x.mean(0), f'全片频谱（赫兹）　【{source}】', ticks=marks)
    y0, h = 400, 130                             # 波形
    d.text((L + 6, y0 - 22), '波形（左、右叠在一起）', fill=(20, 20, 20), font=font)
    step = N / w
    for i in range(w):
        for ch, col in ((0, (40, 110, 200)), (1, (220, 110, 50))):
            c = x[ch, int(i * step):int((i + 1) * step)]
            d.line((L + i, y0 + h / 2 * (1 - c.max()), L + i, y0 + h / 2 * (1 - c.min())), fill=col)
    y0, h = 570, 200                             # 响度
    d.text((L + 6, y0 - 22), '瞬时响度 LUFS：蓝是全频，橙是手机小喇叭（300 赫兹以下切掉、单声道），绿是 30 毫秒窗的全频', fill=(20, 20, 20), font=font)
    ts, ls = momentary(x, 0.03, 0.005)
    yy = lambda v: y0 + h * (1 - (np.clip(v, -70, 0) + 70) / 70)
    for g in range(-60, 1, 10):
        d.line((L, yy(g), L + w, yy(g)), fill=(215, 215, 212))
        d.text((24, yy(g) - 9), str(g), fill=(60, 60, 60), font=font)
    for tt, v, col, wd in ((ts, ls, (150, 200, 150), 1), (tm, lm, (40, 110, 200), 3), (tm, lp, (220, 110, 50), 2)):
        d.line([(L + a / dur * w, yy(b)) for a, b in zip(tt, v)], fill=col, width=wd)
    for name, f in marks:
        xx = L + f / T.FPS / dur * w
        d.line((xx, y0, xx, y0 + h), fill=(150, 150, 150))
    spec(815, 220, x.mean(0), '放大：最密那段、拧螺丝、咔哒、点火', T.seconds(T.CLICK - 40), T.seconds(T.LIFTOFF + 4), marks)
    spec(1080, 220, x.mean(0), '放大：炸开一秒半', T.seconds(T.EXPLODE) - .05, T.seconds(T.EXPLODE) + 1.45, marks)
    os.makedirs(os.path.dirname(os.path.abspath(png)), exist_ok=True)
    img.save(png)


def main():
    ap = argparse.ArgumentParser(description='合成全片音效')
    ap.add_argument('--events', help='motion.py 给的咬合事件 json。成品必须给')
    ap.add_argument('--parts', type=int, help='零件总数，用来对账。事件文件里写了 "parts" 可以不给')
    ap.add_argument('--placeholder', action='store_true', help='用占位事件表，只给试听')
    ap.add_argument('--out', help='输出的 wav，默认 audio.wav，占位时默认 audio_占位.wav')
    ap.add_argument('--screw-start', type=float, help='最后一颗螺丝从第几帧开始拧')
    ap.add_argument('--exit-frame', type=float, help='火箭冲出画面上沿的那一帧')
    ap.add_argument('--segments', action='store_true', help='另外切出四段')
    ap.add_argument('--check', action='store_true', help='出自查图和数字')
    ap.add_argument('--verify', nargs='+', metavar='文件', help='只量编好的 mp4，真峰值超过 -1 dB 就报错')
    a = ap.parse_args()
    if a.verify:
        for p in a.verify:
            print(f'{p} 真峰值 {verify(p):.2f} dBTP')
        return
    if bool(a.events) == a.placeholder:
        ap.error('成品要传 --events 事件文件；只想试听就传 --placeholder。两个选一个')
    os.makedirs(OUT, exist_ok=True)
    out = a.out or os.path.join(OUT, 'audio_占位.wav' if a.placeholder else 'audio.wav')
    events = json.load(open(a.events, encoding='utf-8')) if a.events else None
    x, stems, info = build(events, a.screw_start, a.exit_frame, detail=True, parts=a.parts, placeholder=a.placeholder)
    print('写好', write_wav(out, x))
    folder, stem = os.path.dirname(os.path.abspath(out)), os.path.splitext(os.path.basename(out))[0]
    wavs = [out]
    if a.segments:
        for name, p in export_segments(x, folder, stem=stem).items():
            print('切好', name, p)
            wavs.append(p)
    if a.check:
        png = os.path.splitext(out)[0] + '_check.png'
        print(check(x, stems, info, png, wavs))
        print('自查图', png)


if __name__ == '__main__':
    try:
        main()
    except ValueError as e:
        sys.exit(f'停下：{e}')
