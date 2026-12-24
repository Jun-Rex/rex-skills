"""演动作的底子: 关键姿势、走路、眨眼、常用道具。每个动作是一个函数 fn(c)，见文末说明。"""
import math
import numpy as np
from core import *

ACT = {}


def act(name):
    def d(f):
        assert name not in ACT, name
        ACT[name] = f; return f
    return d


# ---------------------------------------------------------------- 缓动
def ease(k): return smooth(k)
def ease_out(k): k = min(max(k, 0), 1); return 1 - (1 - k)**3
def ease_in(k): k = min(max(k, 0), 1); return k**3
def back(k, s=1.4):   # 冲过头再回来
    k = min(max(k, 0), 1) - 1; return k * k * ((s + 1) * k + s) + 1
def bounce(k):
    k = min(max(k, 0), 1)
    return 1 - abs(math.cos(k * math.pi * 1.5)) * (1 - k)**1.4


EASE = dict(s=ease, o=ease_out, i=ease_in, b=back, l=lambda k: min(max(k, 0), 1), h=lambda k: float(k >= 1), n=bounce)


def keys(t, ks, loop=None):
    """关键姿势。ks=[(时刻, {姿势参数}, 缓动?), ...]，缓动是走到这一拍用的（默认 s）。
    参数逐个独立插值，某一拍没写的沿用上一次写的值。loop 给周期就循环（首尾自动接上）。"""
    if loop: t = t % loop
    names = {n for k in ks for n in k[1]}
    out = {}
    for n in names:
        tr = [(k[0], k[1][n], k[2] if len(k) > 2 else 's') for k in ks if n in k[1]]
        if loop:
            tr = [(tr[-1][0] - loop, tr[-1][1], 's')] + tr + [(tr[0][0] + loop, tr[0][1], tr[0][2])]
        if t <= tr[0][0]: out[n] = tr[0][1]; continue
        if t >= tr[-1][0]: out[n] = tr[-1][1]; continue
        for (a, va, _), (b, vb, e) in zip(tr, tr[1:]):
            if a <= t <= b:
                out[n] = va + (vb - va) * EASE[e]((t - a) / (b - a) if b > a else 1); break
    return out


def osc(t, period=1., phase=0., amp=1.): return amp * math.sin(2 * math.pi * (t / period + phase))
def pulse(t, period, width):  # 每 period 秒冒一次的 0..1..0
    u = (t % period) / width; return math.sin(math.pi * u)**2 if u < 1 else 0.


def noise1(t, seed=0):  # 平滑的随机晃动 -1..1
    return (math.sin(t * 1.31 + seed * 7.1) + math.sin(t * 2.17 + seed * 3.3) * .6 + math.sin(t * .73 + seed * 1.7) * .8) / 2.4


def blink(t, seed=0, every=3.1):
    """返回睁眼倍数: 平时 1，眨的时候到 0"""
    u = (t + seed * 1.37) % (every + (seed % 7) * .23); return abs(u / .09 - 1) if u < .18 else 1.


def walk(ph, cyc=.52, lift=.075, arm=.13, bob=.020, heavy=0., width=.075):
    """走路。ph=走了几个周期（= 走过的路程/cyc，这样脚不打滑），一个周期两步。heavy 0..1 越大越拖"""
    o = {}
    st = .62
    for k, sd, d in (('l', -1, 0.), ('r', 1, .5)):
        u = (ph + d) % 1
        if u < st: y = cyc * st * (.5 - u / st); z = 0; p = -8 * max(0, 1 - u / .12) + 26 * ramp(u, .45, st)
        else:
            v = (u - st) / (1 - st); y = cyc * st * (-.5 + ease(v)); z = lift * math.sin(math.pi * v)**1.0 * (1 - .75 * heavy); p = lerp(26, -8, ease(v)) * (1 - .6 * heavy)
        o['f' + k + 'x'] = sd * width; o['f' + k + 'y'] = y; o['f' + k + 'z'] = z + abs(p) * .0004; o['f' + k + 'p'] = p
    s = math.sin(2 * math.pi * ph + .6)
    o['ly'] = .02 + arm * s * (1 - .6 * heavy); o['ry'] = .02 - arm * s * (1 - .6 * heavy)
    o['lz'] = .215 + abs(s) * .035; o['rz'] = .215 + abs(s) * .035
    o['crouch'] = .018 + bob * (.5 + .5 * math.cos(4 * math.pi * (ph - .10))) + .02 * heavy
    o['hipx'] = .018 * math.sin(2 * math.pi * (ph + .05)) * (1 + heavy); o['side'] = 3.5 * math.sin(2 * math.pi * (ph + .05)) * (1 + .6 * heavy)
    o['twist'] = -6 * s * (1 - .5 * heavy); o['bend'] = 5 + 8 * heavy; o['hp'] = 2.5 * math.cos(4 * math.pi * (ph - .2))
    o['swayf'] = -.25; o['sway'] = .35 * math.sin(2 * math.pi * ph - .5)
    return o


# ---------------------------------------------------------------- 一天的上下文
class Ctx:
    """c.t 时间（秒，已经加了这一天自己的错位）; c.s 0..1 的固定随机数; c.fig(**姿势) 画人"""

    def __init__(s, buf, t, i=1, pos=(0, 0, 0), yaw=180., lk=None, face=None, lod=0, scale=1., rowcol=None, dims=None):
        s.buf, s.i, s.lod, s.lk, s.face = buf, i, lod, lk or LOOK, face or {}
        r = np.random.default_rng(1000 + i); s.s = r.random(); s.r = r.random(8)
        s.t = t * (.92 + .16 * s.r[0]) + s.s * 10; s.T = t
        s.pos = V(*pos); s.yaw = yaw; s.scale = scale; s.M = rz(yaw); s.dims = dims
        s.col = srgb('#8FB0A0') if rowcol is None else rowcol   # 道具可用的点缀色

    def fig(s, armL=None, armR=None, face=None, blink_=True, **k):
        """姿势 + 这一天的表情。face={...} 可以在动作里临时改表情。x y z yaw 是相对这个位置的"""
        p = dict(POSE); p.update(s.face); p.update({a: b for a, b in k.items()})
        if face: p.update(face)
        if blink_ and p['eo'] > .5: p['eo'] *= blink(s.t, s.i % 13)
        q = s.pos + s.M @ V(p['x'], p['y'], p['z']) * s.scale
        p['x'], p['y'], p['z'] = q; p['yaw'] += s.yaw; p['scale'] = s.scale
        s.f = Fig(s.buf, p, s.lk, s.lod, armL=armL, armR=armR, dims=s.dims); return s.f

    def W(s, *v):  # 这个人站的地方的局部坐标 -> 世界（不随身体动，放桌子之类）
        return s.pos + s.M @ (np.asarray(v[0] if len(v) == 1 else v, float) * s.scale)

    def R(s, yaw=0): return s.M @ rz(yaw)


# ---------------------------------------------------------------- 常用道具。M 是朝向（列: 右 前 上），尺寸米
WOOD = srgb('#B07A4A'); PAPER = srgb('#F1E9DA'); METAL = srgb('#9AA3AD'); CARD = srgb('#C2935E'); DARK = srgb('#2C2F38'); WHITE = srgb('#F2EFE8'); WARM = srgb('#FFC36B')


def phone(b, p, M, lit=1., col=DARK, sc=1.):
    """手机。M 的 y 轴朝屏幕背面，屏幕朝 -y"""
    rbox(b, p, M, V(.075, .014, .145) * sc, col, r=.007 * sc, rough=.3)
    rbox(b, p - M[:, 1] * .0055 * sc, M, V(.064, .006, .128) * sc, srgb('#BFD8F2'), r=.003 * sc, emit=.9 * lit)


def mug(b, p, M, col, steam=0., t=0.):
    cyl(b, p - M[:, 2] * .05, p + M[:, 2] * .05, .042, col, m=14); torus(b, p + M[:, 0] * .048, np.stack([M[:, 0], M[:, 2], M[:, 1]], 1), .026, .008, col, n=12, m=6)
    if steam: puff(b, p + M[:, 2] * .07, t, steam)


def puff(b, p, t, amp=1., n=3, h=.22, col=(1, 1, 1), r=.022, seed=0, emit=.15):
    """一缕热气: 几个小球升上去变大再变小"""
    for i in range(n):
        u = (t * .55 + i / n + seed * .13) % 1; R = r * amp * math.sin(math.pi * u)**.7
        if R > .002: ell(b, p + V(.022 * math.sin(u * 7 + i * 2), .015 * math.cos(u * 6 + i), h * u), np.eye(3), V(R, R, R * 1.2), col, n=6, m=8, emit=emit)


def carton(b, c, M, size, tape=True, col=CARD):
    rbox(b, c, M, size, col, r=.012)
    if tape: rbox(b, c + M[:, 2] * size[2] * .5, M, V(size[0] * 1.004, .045, .006), srgb('#E3CDA0'), r=.002); rbox(b, c - M[:, 1] * (size[1] * .5), M, V(.045, .006, size[2] * .6), srgb('#E3CDA0'), r=.002)


def umbrella(b, grip, up, col, open_=1., flip=0., R=.42, L=.62, col2=None, n=16):
    """伞。grip 握把, up 杆的方向, open_ 张开 0..1, flip 1=被风吹翻"""
    up = norm(up); x = norm(np.cross(up, V(.1, 1, .05))); M = np.stack([x, np.cross(up, x), up], 1); top = grip + up * L
    tube(b, np.stack([grip - up * .06, top + up * .04]), .009, METAL, m=7)
    a = np.linspace(0, math.pi * 1.1, 8); tube(b, grip - up * .06 + (np.cos(a)[:, None] - 1) * .03 * x - np.sin(a)[:, None] * .03 * up, .012, WOOD, m=7)
    v = np.linspace(0, 1, 8); r = R * np.sin(v * math.pi / 2 * .96) * (.12 + .88 * open_); z = -(1 - np.cos(v * math.pi / 2)) * R * lerp(.55, -.75, flip) * open_ - (1 - open_) * v * R * 1.05
    m = n * 2; ang = np.linspace(0, 2 * math.pi, m, endpoint=False); sc = 1 - .07 * np.abs(np.sin(ang * n / 4)) * v[:, None]**2
    P = top + (r[:, None] * sc * np.cos(ang))[..., None] * M[:, 0] + (r[:, None] * sc * np.sin(ang))[..., None] * M[:, 1] + (z[:, None] + 0 * ang)[..., None] * M[:, 2]
    k = (np.arange(m) // (m // 8)) % 2; C = np.where(k[:, None] == 0, col, col if col2 is None else col2); C = np.tile(C, (8, 1))
    b.add(P.reshape(-1, 3), grid_faces(8, m), C, rough=.5); return top


def bag(b, p, M, size, col, handle=.10):
    """手提袋，p 是提手的地方，袋子挂在下面"""
    c = p - M[:, 2] * (handle + size[2] / 2); rbox(b, c, M, size, col, r=min(size) * .22)
    for s in (-1, 1): a = np.linspace(0, math.pi, 9); tube(b, c + M[:, 2] * (size[2] * .48) + np.cos(a)[:, None] * size[0] * .26 * M[:, 0] + np.sin(a)[:, None] * handle * M[:, 2] + M[:, 1] * s * size[1] * .3, .007, col * .7, m=6)


def table(b, c, M, w, d, h, col=WOOD, leg=.022):
    """桌子，c 是地面中心"""
    rbox(b, c + M[:, 2] * (h - .016), M, V(w, d, .034), col, r=.012)
    for sx in (-1, 1):
        for sy in (-1, 1): q = c + M[:, 0] * sx * (w / 2 - .045) + M[:, 1] * sy * (d / 2 - .045); cyl(b, q, q + M[:, 2] * (h - .02), leg, col * .75, m=9)


def stool(b, c, M, r=.13, h=.20, col=WOOD):
    cyl(b, c + M[:, 2] * (h - .035), c + M[:, 2] * h, r, col, m=18)
    for i in range(3): a = i * 2.1 + .5; q = c + (M[:, 0] * math.cos(a) + M[:, 1] * math.sin(a)) * r * .75; cyl(b, q + (q - c) * .25, q * 1 + M[:, 2] * (h - .03), .016, col * .75, m=8)


def drops(b, p, t, n=4, col=(.75, .88, 1), spread=.12, up=.18, r=.012, period=.7, seed=0):
    """溅出来的小水滴"""
    for i in range(n):
        u = (t / period + i * .37 + seed) % 1; a = i * 2.4 + seed
        ell(b, p + V(math.cos(a) * spread * u, math.sin(a) * spread * u, up * 4 * u * (1 - u)), np.eye(3), V(r, r, r * 1.2) * (1 - u * .5), np.array(col), n=6, m=7, rough=.1)


def star(b, p, r, col, M=None, emit=.6):
    """小五角星（高兴的时候冒出来）"""
    M = np.eye(3) if M is None else M; a = np.arange(10) * math.pi / 5 + math.pi / 2; k = np.where(np.arange(10) % 2 == 0, 1, .48) * r
    ring = p + (np.cos(a) * k)[:, None] * M[:, 0] + (np.sin(a) * k)[:, None] * M[:, 2]; d = M[:, 1] * r * .22
    P = np.concatenate([np.repeat((p - d)[None], 10, 0), ring - d * .5, ring + d * .5, np.repeat((p + d)[None], 10, 0)]); b.add(P, grid_faces(4, 10), col, emit=emit)


# ---------------------------------------------------------------- 样板动作（照这个水准写）
@act('jump_news')
def jump_news(c):
    """拿到好消息跳起来: 看手机 -> 愣 -> 蹲一下 -> 跳 -> 落地弹两下"""
    T = 2.4; u = c.t % T
    up = dict(lx=-.30, lz=.98, ly=.06, rx=.32, rz=1.04, ry=.04)
    k = keys(c.t, [
        (0, dict(crouch=.0, bend=8, hp=14, rx=.10, ry=.26, rz=.62, lx=-.20, ly=.10, lz=.32, z=0, eo=1, mo=0, mc=.2, bh=0, arc=1, fly=0, fry=0, flp=0, frp=0, flz=0, frz=0, sq=0)),
        (.42, dict(eo=1.3, bh=1.2, mo=.5, mc=.3, hp=6, bend=2), 'o'),
        (.72, dict(crouch=.12, bend=22, hp=-6, lx=-.28, ly=-.16, lz=.30, rx=.28, ry=-.14, rz=.32, z=0, sq=.03, eo=1.2), 's'),
        (.95, dict(z=.30, crouch=-.02, bend=-8, hp=-14, **up, eo=0, mo=1, mc=1, fly=-.10, flp=40, fry=.05, frp=-8, flz=.07, frz=.0, sq=-.04), 'o'),
        (1.18, dict(z=.27, bend=-9), 's'),
        (1.40, dict(z=0, crouch=.09, bend=10, hp=0, fly=.0, flp=0, fry=.0, frp=0, flz=0, lz=.80, rz=.86, sq=.05), 'i'),
        (1.60, dict(z=.07, crouch=0, bend=0, lz=.98, rz=1.02, sq=0), 'o'),
        (1.78, dict(z=0, crouch=.05), 'i'),
        (2.05, dict(crouch=0, eo=0, mo=.8, mc=1, bend=0), 's')], loop=T)
    f = c.fig(**k, rex=.8, rey=.3, swayf=osc(c.t, T / 2, 0, .4))
    phone(c.buf, f.hR + f.mR[:, 2] * .04 + c.M[:, 1] * .03, c.M @ rz(180) @ rx(-10), 1.)
    if .95 < u < 1.8:
        for i in range(5):
            v = (u - .95) / .85; a = i * 1.26 + 1; star(c.buf, f.hc + V(0, 0, .22) + c.M @ V(math.cos(a) * (.25 + .30 * v), 0, .12 + .25 * math.sin(a + 1) * v + .1 * v), .030 * math.sin(math.pi * v)**.5 + .001, srgb('#FFC94D'), c.M)


@act('phone_home')
def phone_home(c):
    """给家里打电话说「挺好的」: 嘴上笑，手在抠衣角，说完那一下笑收住"""
    T = 4.0; u = c.t % T
    k = keys(c.t, [(0, dict(mc=.75, mo=.35, eo=1.0, hr=9, hp=2, ba=6, gz=.2)), (.35, dict(mo=.05)), (.6, dict(mo=.4)), (.85, dict(mo=.08)), (1.1, dict(mo=.35, hp=-3)), (1.4, dict(mo=0, mc=.8)),
                   (2.2, dict(mc=.5, hp=3, ba=9)), (2.9, dict(mc=-.12, hp=12, eo=.62, ba=18, gz=-.7, bend=5)), (3.5, dict(mc=-.05, hp=11, eo=.66, bend=5)), (3.85, dict(mc=.7, hp=2, eo=1, ba=6, gz=.2, bend=0))], loop=T)
    f = c.fig(rx=.205, ry=.05, rz=.80, rex=.9, rey=.2, rez=-.6, rsh=.02, lx=-.09 + osc(c.t, .5, 0, .006), ly=.185, lz=.40 + osc(c.t, .5, .25, .008), lex=-1, hipx=.02 + osc(c.t, 3.6, 0, .012), side=3 + osc(c.t, 3.6, 0, 1.5), flx=-.10, fly=.03, fla=14, **k)
    M = f.Mh @ rz(82) @ rx(-10); phone(c.buf, f.hc + f.Mh @ V(f.hrs[0] * 1.05 + .012, .040, -.05), f.Mh @ rz(-90) @ ry(12), .6)


@act('cake_alone')
def cake_alone(c):
    """一个人吃生日蛋糕: 闭眼许愿 -> 吹 -> 蜡烛灭又偷着笑一下"""
    b = c.buf; T = 4.6; u = c.t % T
    tc = c.W(0, .36, 0); table(b, tc, c.R(), .56, .36, .34, srgb('#C98E5C'))
    cc = tc + V(0, 0, .34); lathe(b, cc, c.R(), [(0, 0), (0, .115), (.03, .125), (.085, .122), (.10, .108), (.10, 0)], np.array([srgb('#F6E3C5')] * 3 + [srgb('#F7F1E6')] * 3), m=22)
    for i in range(7): a = i * .9; ell(b, cc + c.M @ V(math.cos(a) * .085, math.sin(a) * .085, .108), np.eye(3), V(.017, .017, .015), srgb('#F3A9B0'), n=6, m=8)
    cd = cc + V(0, 0, .10); cyl(b, cd, cd + V(0, 0, .085), .009, srgb('#8EC5D8'), m=8)
    lit = 1. if u < 2.25 or u > 4.3 else 0.; fl = 1 + .15 * noise1(c.t * 9, c.i)
    if lit: ell(b, cd + V(0, 0, .112), np.eye(3), V(.011, .011, .024 * fl), srgb('#FFB347'), n=7, m=8, emit=14)
    else: puff(b, cd + V(0, 0, .09), c.t, .6, n=2, h=.16, r=.014)
    k = keys(c.t, [(0, dict(eo=0, arc=-1, mc=.4, mo=0, mw=.8, bend=10, hp=12, hyo=0, sq=0)), (1.5, dict(eo=0, hp=12, bend=10)), (1.85, dict(eo=1, bend=2, hp=-4, mo=.25, mw=.5, mc=0, sq=-.02), 'o'), (2.2, dict(bend=20, hp=8, mo=.22, mw=.34, eo=.35, sq=.02), 'i'),
                   (2.6, dict(bend=18, hp=8, mo=.18)), (3.0, dict(bend=8, hp=4, eo=1, mo=0, mw=.9, mc=.7, ba=8)), (3.7, dict(mc=.35, ba=14, eo=.8, hp=10)), (4.4, dict(eo=0, arc=-1, mc=.4, ba=4, mw=.8, bend=10, hp=12))], loop=T)
    pr = ramp(u, 0, .2) * (1 - ramp(u, 1.5, 1.8)) + ramp(u, 4.2, 4.5)   # 合十许愿
    c.fig(lx=lerp(-.16, -.040, pr), ly=lerp(.24, .185, pr), lz=lerp(.40, .56, pr), rx=lerp(.16, .040, pr), ry=lerp(.24, .185, pr), rz=lerp(.40, .56, pr), rez=-.9, lez=-.9, **k)


@act('run_train')
def run_train(c):
    """赶地铁跑掉一只鞋: 前倾猛跑，一只脚只剩袜子，回头够鞋，单脚蹦"""
    b = c.buf; T = 1.9; ph = c.t * 2.3; u = c.t % T
    w = walk(ph, cyc=.55, lift=.14, arm=.24, bob=.045); lk = dict(c.lk); lk['shoeR'] = False; c.lk = lk
    w.update(bend=20 + osc(c.t, T, 0, 3), hip=8, hp=-10, lz=.46, rz=.50, z=.03 + .05 * abs(math.sin(2 * math.pi * ph)), swayf=-1.0, wind=.8 + osc(c.t, .3, 0, .12), hy=osc(c.t, T, .1, 24), mo=.75, mc=-.2, eo=1.25, bh=1, gx=osc(c.t, T, .1, .6))
    f = c.fig(**w)
    # 掉在后面的鞋，还在弹
    q = c.W(.24, -.36, .05 + .10 * abs(math.sin(c.t * 5.2)) * (1 - (u / T))); M = c.R(40) @ rx(30 * math.sin(c.t * 5.2))
    n = 9; a = np.linspace(-1, 1, n); ww = np.sqrt(np.maximum(1 - a**4, 1e-6)) * .062; h = np.sqrt(np.maximum(1 - a**4, 1e-6)) * np.interp(a, [-1, -.1, 1], [.055, .052, .036])
    loft(b, q + (a * .098)[:, None] * M[:, 1] + (h - .04)[:, None] * M[:, 2], ww[:, None] * M[:, 0], -h[:, None] * M[:, 2], 12, c.lk['shoe'], rough=.45)
    for i in range(3): v = (c.t * 2.6 + i / 3) % 1; ell(b, c.W(-.10 + .1 * i, -.18 - .22 * v, .03 + .05 * v), np.eye(3), V(1, 1, .8) * .035 * math.sin(math.pi * v), WHITE, n=6, m=8)
    drops(b, f.hc + V(0, 0, .16), c.t, 3, spread=.22, up=.10, r=.013)
