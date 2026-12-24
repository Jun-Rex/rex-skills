"""门口（0-5.2）和回头（5.2-7.0）。
雪夜，他拖着步子走到门前，搭上门把，叹一口气；身后一声踩雪，肩一僵，眼睛先过去，头再过去，身子最后。
shot(st, t) 只由 t 决定。hero(b, t) 单画主角，后面的镜头要接他 7.0 秒的样子可以直接调。"""
import math
import numpy as np
from core import *
from act import keys, noise1, ease_out, ease_in
from hug import Ghost, shoulder
from timing import K, S
import world as W
from crowd import HERO_LOOK

for _n, _c in (('br', '#e8b75a'), ('hot', '#ffb45a')):
    if not hasattr(W, _n): setattr(W, _n, srgb(_c))

SNOW = srgb('#E6EEFC'); T_ = [-.77, -.10] + list(K['脚步'])      # 每一脚落地的时刻，前两脚在画面开始以前
CUT = S['回头']
END = V(.07, -.45); YAW1 = -36.                             # 最后站的地方和朝向
GRIP = V(.352, -.212, .612)                                 # 手心握住门把的地方


# ---------------------------------------------------------------- 走过来的路。s = 离终点还有多远
def way(s): return END + V(-.93 * s, -.37 * s - .10 * s * s)
def way_yaw(s): return -math.degrees(math.atan2(.93, .37 + .20 * s))
_SV = [1.30, 1.04, .78, .52, .25, .0, .0]                   # 每一脚落在哪
_SD = [1, -1, 1, -1, 1, -1, 1]                              # 1 右脚
_YW = [way_yaw(s) for s in _SV]; _YW[5] = -50.; _YW[6] = YAW1


def _plant(k):
    """第 k 脚踩下去的位置（脚心）和朝向"""
    s, sd, yw = _SV[k], _SD[k], _YW[k]
    if k >= 5: c, a = END, YAW1
    else: c, a = way(s), yw
    n = rz(a)[:2, 0]; return c + n * sd * .083, yw + (-5 if sd > 0 else 5)


PLANT = [_plant(k) for k in range(7)]
OLD = []                                                    # 更早的脚印，一直拖到画外
for _i in range(2, 22):
    _s = 1.04 + .26 * (_i - 1); _sd = -1 if _i % 2 else 1; _a = way_yaw(_s) + 4 * math.sin(_i * 2.1); _n = rz(_a)[:2, 0]
    OLD.append((way(_s) + _n * _sd * (.083 + .012 * math.sin(_i * 1.7)), _a - 5 * _sd, _sd))


def swing(k, t):
    """第 k 脚现在在哪: 返回 (位置, 朝向, 离地, 脚跟抬多高, 踩实 0..1)。k>=2 才会在画面里动"""
    a, b = T_[k - 1] + (.17 if k < 6 else .20), T_[k]; p0, y0 = PLANT[k - 2]; p1, y1 = PLANT[k]
    if t <= a: return p0, y0, 0., 0., 0.
    if t >= b + .05: return p1, y1, 0., 0., 1.
    u = min((t - a) / (b - .045 - a), 1.)
    e = u * u * (3 - 2 * u); e = .75 * e + .25 * u**1.6             # 先粘在雪里，拖开了才快
    lift = .020 * math.sin(math.pi * min(u * 1.02, 1.)) + .014 * ramp(u, .55, .9)
    pit = 30 * ramp(u, 0, .25) * (1 - ramp(u, .30, .85)) - 7 * ramp(u, .72, .97)
    dn = ramp(t, b - .045, b + .03); lift *= 1 - dn; pit *= 1 - dn
    return p0 + (p1 - p0) * e, y0 + (y1 - y0) * ramp(u, .2, 1), lift + .030 * (1 - dn) * ramp(u, 0, .2), pit, dn


# ---------------------------------------------------------------- 雪地
def base_z(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    yy = np.minimum(y, 12); z = W.hf(x, yy)
    return z + .012 * np.sin(x * 3.1 + y * 1.7) + .008 * np.sin(y * 5.3 - x * 2.2) + .05 * np.exp(-((x / .80)**4 + ((y - .02) / .34)**4))


def bz(p): return float(base_z(np.array([p[0]]), np.array([p[1]]))[0])
SINK = .030


def _axes():
    def out(a, b, d0, g):   # 从 a 往 b 越来越疏
        r = [a]; d = d0; s = 1 if b > a else -1
        while (b - r[-1]) * s > 0: r.append(r[-1] + s * d); d *= g
        return r[1:]
    X = np.r_[out(-3.0, -75, .012, 1.055)[::-1], np.arange(-3.0, .75, .0115), out(.75, 75, .012, 1.06)]
    Y = np.r_[out(-2.2, -11, .012, 1.06)[::-1], np.arange(-2.2, .12, .0115), out(.12, 62, .012, 1.055)]
    return X, Y


_G = {}
def _ground0():
    if not _G:
        X, Y = _axes(); xx, yy = np.meshgrid(X, Y); x, y = xx.ravel(), yy.ravel(); z = base_z(x, y)
        far = np.clip((y - 13) / 22, 0, 1); far = far * far * (3 - 2 * far)          # 天边的雪丘
        z = z + far * (1.1 + .9 * np.sin(x * .13 + 1.0) + .5 * np.sin(x * .29 + y * .1)) - .25 * np.clip((y - 4) / 8, 0, 1) * (1 - far)
        c = np.repeat(SNOW[None], len(z), 0); _G['g'] = (X, Y, x, y, z, c, grid_faces(len(Y), len(X), False)); _G['old'] = None
    return _G['g']


def _press(x, y, z, c, X, Y, p, yaw, k=1.):
    """一个脚印: 踩下去、边上挤起一圈、脚尖前面推起一小堆"""
    if k <= 0: return
    nx = len(X); i0, i1 = np.searchsorted(X, [p[0] - .24, p[0] + .24]); j0, j1 = np.searchsorted(Y, [p[1] - .24, p[1] + .24])
    if i1 <= i0 or j1 <= j0: return
    ix = (np.arange(j0, j1)[:, None] * nx + np.arange(i0, i1)[None]).ravel(); f = rz(yaw)
    dx, dy = x[ix] - p[0], y[ix] - p[1]; u = dx * f[0, 0] + dy * f[1, 0]; v = dx * f[0, 1] + dy * f[1, 1] - .022
    r = ((np.abs(u) / .070)**3 + (np.abs(v) / .108)**3)**(1 / 3.)
    pit = 1 / (1 + np.exp(np.clip((r - 1.0) / .07, -30, 30))); rim = np.exp(-((r - 1.32) / .20)**2)
    z[ix] -= k * (.040 * pit - .011 * rim * (.7 + .5 * np.sin(u * 60 + v * 45)) - .008 * np.exp(-(((v - .145) / .035)**2 + (u / .05)**2)))
    c[ix] *= (1 - .16 * k * pit)[:, None]


def _drag(x, y, z, c, X, Y, a, b, k=1.):
    """拖出来的沟"""
    L = math.hypot(*(b - a))
    if L < .03 or k <= 0: return
    nx = len(X); lo = np.minimum(a, b) - .12; hi = np.maximum(a, b) + .12
    i0, i1 = np.searchsorted(X, [lo[0], hi[0]]); j0, j1 = np.searchsorted(Y, [lo[1], hi[1]])
    ix = (np.arange(j0, j1)[:, None] * nx + np.arange(i0, i1)[None]).ravel(); d = (b - a) / L
    dx, dy = x[ix] - a[0], y[ix] - a[1]; v = dx * d[0] + dy * d[1]; u = dx * -d[1] + dy * d[0] + .006 * np.sin(v * 31)
    e = 1 / (1 + np.exp(np.clip(-(v - .05) / .03, -30, 30))) * 1 / (1 + np.exp(np.clip((v - L) / .02, -30, 30)))
    z[ix] -= k * e * (.017 * np.exp(-(u / .043)**4) * (.8 + .2 * np.sin(v * 47)) - .007 * np.exp(-((np.abs(u) - .068) / .018)**2))
    c[ix] *= (1 - .06 * k * e * np.exp(-(u / .045)**4))[:, None]


def ground_at(t):
    X, Y, x, y, z, c, F = _ground0()
    if _G['old'] is None:
        z0, c0 = z.copy(), c.copy(); seq = [(p, a, sd) for p, a, sd in OLD[::-1]] + [(PLANT[k][0], PLANT[k][1], _SD[k]) for k in (0, 1)]
        for p, a, sd in seq: _press(x, y, z0, c0, X, Y, p, a)
        for (p, a, sd), (q, _, _) in zip(seq, seq[2:]): _drag(x, y, z0, c0, X, Y, p, q)
        _G['old'] = (z0, c0)
    z0, c0 = (a.copy() for a in _G['old'])
    for k in range(2, 7):
        p, a, lf, pit, dn = swing(k, t); q = PLANT[k - 2][0]
        _drag(x, y, z0, c0, X, Y, q, p); _press(x, y, z0, c0, X, Y, PLANT[k][0], PLANT[k][1], dn)
    return np.stack([x, y, z0], -1), F, c0


# ---------------------------------------------------------------- 主角
def _herm(t, T, P, M):
    if t <= T[0]: return P[0] + M[0] * (t - T[0])
    if t >= T[-1]: return P[-1]
    i = int(np.searchsorted(T, t, 'right')) - 1; h = T[i + 1] - T[i]; u = (t - T[i]) / h
    return (2 * u**3 - 3 * u * u + 1) * P[i] + (u**3 - 2 * u * u + u) * h * M[i] + (-2 * u**3 + 3 * u * u) * P[i + 1] + (u**3 - u * u) * h * M[i + 1]


def _hit(t, d, q=1.):
    """每一脚落地以后的一下: d 秒后到顶，慢慢回来"""
    s = 0.
    for i, a in enumerate(T_):
        u = t - a
        if 0 < u < 2: s += (u / d) * math.exp(1 - u / d) * (1 if i < 6 else .75)
    return s * q


def _spr(t, t0, f=1.5, d=3.4):
    u = t - t0; return 0. if u < 0 else math.sin(2 * math.pi * f * u) * math.exp(-d * u)


TS = K['停住']; TH = K['手搭门']; TN = K['身后响']; TR = K['回头转']


def pose_at(t):
    """主角在 t 秒的姿势（世界坐标）和右手要去的地方"""
    T5 = T_[6]; w = 1 - ramp(t, T5 - .10, T5 + .30)                     # 走路的份量
    # 身子: 落脚以后顿一下再往前挪
    s = _herm(t, T_, [1.17, .91 + .26, .91, .65, .385, .115, .012][0:0] or [1.43, 1.17, .91, .65, .385, .115, .0], [.20, .20, .20, .20, .19, .13, .0])
    p = way(max(s, 0.)); yaw = lerp(way_yaw(max(s, 0.)), YAW1, ramp(t, T_[5] - .30, T5 + .12))
    gz = bz(p) * .5 + (bz(PLANT[5][0]) + bz(PLANT[6][0])) * .25 if s < .02 else bz(p)
    Ri = rz(-yaw); o = dict(x=p[0], y=p[1], z=gz, yaw=yaw)
    for sd, nm in ((-1, 'l'), (1, 'r')):
        ks = [k for k in range(2, 7) if _SD[k] == sd]; k = next((k for k in ks if t < T_[k] + .05), ks[-1]); q, a, lf, pit, dn = swing(k, t)
        L = Ri @ V(q[0] - p[0], q[1] - p[1], 0); o['f' + nm + 'x'], o['f' + nm + 'y'] = L[0], L[1]
        o['f' + nm + 'z'] = bz(q) - gz - SINK + lf + max(pit, 0) * .0019; o['f' + nm + 'p'] = pit; o['f' + nm + 'a'] = a - yaw
    # 重心在两脚之间换，压到踩实的那只脚上
    hk = [(T_[i] + .28, dict(h=_SD[i])) for i in range(1, 6)] + [(T5 + .30, dict(h=-.35)), (TH - .1, dict(h=-.1)), (TS + .4, dict(h=-.25)), (TR + .3, dict(h=-.25)), (TR + 1.0, dict(h=.35))]
    h = keys(t, hk)['h']
    sway = _hit(t, .12)
    o.update(crouch=.040 + .024 * _hit(t, .09), hipx=.026 * h, side=3.6 * h * (.35 + .65 * w), hipy=.012 * w - .008, hip=2 + 1.5 * _hit(t, .14))
    # 上身: 塌着。脚一落地，背、头、手一个接一个跟着沉
    A = keys(t, [
        (0., dict(slump=.78, bend=8., hp=10., hy=0., hr=0., lsh=0., rsh=0., twist=0., eo=.60, gz=-.7, gx=.0, ba=20., bh=.0, mc=-.45, mw=.80, mo=0.)),
        (T5 - .25, dict(hp=10., eo=.60, gz=-.7, bend=8., slump=.78)),
        (T5 + .02, dict(gz=.3, eo=.80)),                                      # 眼睛先抬起来看门上的日期
        (T5 + .28, dict(hp=-7., hy=-25., bend=5., slump=.66, gz=.7, eo=.92, bh=.5)),
        (T5 + .42, dict(hp=-7., bend=5., gz=.6, eo=.90, bh=.45, hy=-25., slump=.66)),
        (T5 + .58, dict(gz=-.6, gx=.35, eo=.70, bh=.1)),                      # 再落到门把上
        (TH - .10, dict(hp=6., hy=-34., bend=7., slump=.70, hr=2.)),
        (TH + .06, dict(hp=7.5, hy=-35., bend=8.5, slump=.72, eo=.62)),
        (TS - .06, dict(hp=2., bend=3., slump=.42, lsh=.018, rsh=.016, eo=.66, gz=-.6, hy=-35., mc=-.45, mw=.8, mo=0.)),   # 吸一口气
        (TS + .10, dict(mo=.13, mw=.55), 'o'),
        (TS + .40, dict(hp=13., bend=9.5, slump=.92, lsh=-.012, rsh=-.008, eo=.14, bh=-.1, ba=23., hr=4.)),                 # 肩膀落下去，眼睛闭上
        (TS + .46, dict(mo=.0, mw=.8, mc=-.5)),
        (TN + .05, dict(hp=13.5, bend=9.5, slump=.92, lsh=-.012, rsh=-.008, eo=.14, bh=-.1, hr=4., gx=.35, gz=-.6, ba=23.)),
        (TN + .17, dict(hp=4., bend=3.5, slump=.30, lsh=.032, rsh=.030, eo=1.05, bh=.7, hr=0., gx=.10, gz=-.1, ba=14., mc=-.30, mw=.70, hy=-33.), 'o'),   # 一声响: 肩一僵，眼睛睁开
        (TR - .14, dict(hp=4.5, bend=3.5, slump=.32, lsh=.031, rsh=.029, gx=.10, gz=-.05, eo=1.05)),
        (TR - .02, dict(gx=1.15, gz=.15, eo=.98), 'o'),                       # 眼睛先过去
        (TR + .02, dict(hp=4.5, hy=-32., twist=0., bend=3.5, gx=1.15)),
        (TR + .16, dict(hy=-36., hp=6.)),
        (TR + .52, dict(hy=-58., hp=9., hr=-3., twist=-6., lsh=.024, rsh=.018, bend=4., slump=.34)),   # 头过去，走一道往下的弧
        (TR + .84, dict(hy=-73., hp=4., hr=1., twist=-15., gx=.95, gz=.15, bh=.6, eo=.98, bend=4., mc=-.25, mo=0., mw=.70), 'o'),
        (TR + 1.08, dict(hy=-69., hp=2., hr=2., twist=-22., gx=.55, gz=.20, eo=1.20, bh=1.1, ba=13., lsh=.014, rsh=.010, slump=.30, mc=-.12, mw=.56, mo=.10)),
        (TR + 1.20, dict(mo=.30, eo=1.30, bh=1.35, hp=0.), 'o'),
        (TR + 1.55, dict(hy=-70., hp=.5, hr=2.5, twist=-23., gx=.52, eo=1.27, bh=1.25, bend=3., mo=.26, mw=.55, slump=.28, lsh=.012, rsh=.008)),
    ])
    for n, v in A.items(): o[n] = o.get(n, 0.) + v if n in ('side',) else v
    o['bend'] += (4.5 * _hit(t, .16) + .8 * noise1(t, 3)) * (.35 + .65 * w); o['hp'] += (6.5 * _hit(t, .22) - 3.) * w; o['hr'] += -2.2 * h * w; o['hy'] += 3. * h * w; o['twist'] += -4 * h * w
    # 眨眼: 走到一半一次，转头的时候一次
    for a in (.95, 2.35, T5 + .50, TR + .30):
        u = abs(t - a - .07) / .085
        if u < 1: o['eo'] *= max(u, .0)
    o['arc'] = -1.; o['blush'] = .62
    # 手: 垂着，跟着步子晃，比身子慢半拍
    a1 = math.sin(2 * math.pi * _phase(t - .10)); dr = -.010 * _hit(t, .18)
    lz = .175 + o['crouch'] * -.35 + dr
    o.update(lx=-.218 + .010 * h, ly=.045 + .050 * a1 * w, lz=lz, rx=.218 + .010 * h, ry=.045 - .050 * a1 * w, rz=lz, lex=-.7, ley=-.7, lez=-.1, rex=.7, rey=-.7, rez=-.1)
    kk = keys(t, [(TN + .05, dict(a=0.)), (TN + .19, dict(a=1.), 'o'), (TR + .5, dict(a=.8)), (TR + 1.1, dict(a=.9))])['a']     # 僵住的时候左手也绷起来
    o['lz'] += .045 * kk; o['lx'] -= .022 * kk; o['ly'] += .02 * kk
    # 右手去够门把: 抬起来，快到的时候慢一下，再搭上
    r = keys(t, [(T5 + .20, dict(k=0., u=0.)), (T5 + .30, dict(k=-.05, u=0.)), (TH - .17, dict(k=.86, u=1.)), (TH - .09, dict(k=.89)), (TH, dict(k=1., u=0.), 'i')])
    # 围巾跟着身子晃
    o['sway'] = .10 * h * w + .10 * _spr(t, T5, 1.2, 2.2) + .05 * noise1(t * 1.6, 5) - .28 * _spr(t, TN + .08, 1.5, 3.5) + .25 * ramp(t, TR + .2, TR + .8) * (1 - ramp(t, TR + .8, TR + 1.3))
    o['swayf'] = -.10 * w + .10 * _hit(t, .22) + .12 * _spr(t, TN + .06, 1.6, 3.); o['wind'] = .10 + .06 * noise1(t * 2.1, 2)
    return o, r


def _phase(t):
    """一只脚落地到同一只脚再落地是一圈"""
    return float(np.interp(t, T_, np.arange(7) * .5 + .25))


def hero(b, t, lod=0, lk=None):
    """画主角，返回 Fig"""
    o, r = pose_at(t); lk = lk or HERO_LOOK; P = pose(**o); g = Ghost(P, lk); R = g.Rg; arm = None
    if r['k'] > .001 or r['k'] < -.001:
        Sh = shoulder(g, 1); k = r['k']
        free = g.W(V(o['rx'], o['ry'], o['rz'])); pole = R @ V(.75, -.55, -.75); G = GRIP
        tgt = free + (G - free) * k + V(0, 0, .055) * r['u'] * math.sin(math.pi * min(max(k, 0), 1)) + R @ V(.03, 0, 0) * math.sin(math.pi * min(max(k, 0), 1))
        H = tgt.copy()
        for _ in range(4):
            arm = ik(Sh, H, g.q['arm'], pole); Tn = norm(arm[-1] - arm[-2]); H = tgt - Tn * g.q['hand'] * .45 * ramp(k, .3, .9)
        arm = ik(Sh, H, g.q['arm'], pole)
    f = Fig(b, P, lk, lod, armR=arm); f.arm_reach = None if arm is None else float(np.linalg.norm(arm[-1] - arm[0])); return f


# ---------------------------------------------------------------- 雪花、光晕、哈气
def glow(b, c, X, Y, rx_, ry_, col, alpha, emit, name, p=2.2, n=12, m=40):
    """一片软边的光: 中间浓、边上化掉"""
    r = np.linspace(0, 1, n)[:, None]; a = np.linspace(0, 2 * math.pi, m, endpoint=False)[None]
    P = c + (r * np.cos(a))[..., None] * X * rx_ + (r * np.sin(a))[..., None] * Y * ry_
    al = np.broadcast_to(alpha * (1 - r)**p * (1 + 1.2 * r), (n, m)); d = b.d.setdefault(name, dict(P=[], F=[], C=[], M=[], n=0)); q = n * m
    C = np.ones((q, 4)); C[:, :3] = col; M = np.stack([np.ones(q), np.full(q, emit), al.ravel()], -1)
    d['P'].append(P.reshape(-1, 3)); d['F'].append(grid_faces(n, m) + d['n']); d['C'].append(C); d['M'].append(M); d['n'] += q


_SPH = None
def balls(b, C, R, col, emit):
    """一把小雪球，一次画完"""
    global _SPH
    if _SPH is None:
        t = Buf(); ell(t, V(0, 0, 0), np.eye(3), V(1, 1, 1), V(1, 1, 1), n=6, m=9); _SPH = (t.d['clay']['P'][0], t.d['clay']['F'][0])
    P, F = _SPH; k = R > 2e-4; C, R = C[k], R[k]; n, v = len(C), len(P)
    if n: b.add((C[:, None] + P[None] * R[:, None, None]).reshape(-1, 3), (F[None] + np.arange(n)[:, None, None] * v).reshape(-1, 4), col, emit=emit, rough=.8)


def snowfall(b, t, eye, at, face, n, seed, near, far, half, rad, hide=.34):
    """镜头前面这一锥里的雪。位置在世界里定死，只往下落、左右飘。挡脸的缩没"""
    r = np.random.default_rng(seed); d = norm(at - eye); rt = norm(np.cross(d, V(0, 0, 1))); q = r.random((n, 8))
    dep = near + (far - near) * q[:, 0]**.75; lat = (q[:, 1] * 2 - 1) * dep * half * 1.25
    c = eye + dep[:, None] * V(d[0], d[1], 0) + lat[:, None] * rt; ph = q[:, 2] * 6.28
    Hh = 1.2 + dep * half * 1.5; v = .34 + .30 * q[:, 3]
    z = (q[:, 4] * Hh - v * t) % Hh + np.maximum(at[2] - Hh * .5, -.02)
    c[:, 0] += .13 * np.sin(t * (.8 + .5 * q[:, 5]) + ph) + .10 * t; c[:, 1] += .09 * np.cos(t * .9 + ph * 1.3); c[:, 2] = z
    R = rad * (.55 + .85 * q[:, 6]**1.5)
    # 挡在脸前的: 投到脸那么远处看差多少
    e = c - eye; D = np.linalg.norm(face - eye); w = norm(face - eye); a = e @ w; off = np.linalg.norm(e - a[:, None] * w, axis=1) / np.maximum(a, .05) * D
    k = np.where(a < D + .1, np.clip((off - hide) / .12, 0, 1), 1); balls(b, c, R * k, V(.93, .96, 1.), .22)


# ---------------------------------------------------------------- 不动的东西: 门、门头的雪、远山、星星
ST = ('clay.门口', 'flat.门口', '辉光.门口')


def _glowmat(st):
    """只往上加光的薄片（光晕、哈气）。不挡东西，也不会有噪点"""
    if '辉光' in st.mats: return
    import bpy
    m = bpy.data.materials.new('辉光'); m.use_nodes = True; N = m.node_tree; n = N.nodes; n.clear()
    a = n.new('ShaderNodeAttribute'); a.attribute_name = 'Col'; r = n.new('ShaderNodeAttribute'); r.attribute_name = 'Mr'; sp = n.new('ShaderNodeSeparateXYZ'); N.links.new(r.outputs['Vector'], sp.inputs[0])
    mu = n.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; N.links.new(sp.outputs[1], mu.inputs[0]); N.links.new(sp.outputs[2], mu.inputs[1])
    e = n.new('ShaderNodeEmission'); N.links.new(a.outputs['Color'], e.inputs[0]); N.links.new(mu.outputs[0], e.inputs[1]); tr = n.new('ShaderNodeBsdfTransparent'); ad = n.new('ShaderNodeAddShader'); o = n.new('ShaderNodeOutputMaterial')
    N.links.new(e.outputs[0], ad.inputs[0]); N.links.new(tr.outputs[0], ad.inputs[1]); N.links.new(ad.outputs[0], o.inputs[0]); m.cycles.emission_sampling = 'NONE'; st.mats['辉光'] = m


def _only_camera(o): o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False


def _world(st):
    if getattr(st, '_门口', None) and all(n in st.obs for n in ST): return
    _glowmat(st); a = Buf(); W.door(a, 0., gap=1.7, glow=1.0)
    s = np.linspace(33, 147, 17) * R2; b = Buf(); b.d['clay'] = a.d['clay']
    # 门头上积的雪，沿着拱顶，两头薄
    tube(b, np.stack([.585 * np.cos(s), np.full(17, -.012), 1.74 - .56 - .03 + .585 * np.sin(s) + .055], -1), .078 * np.sin(np.linspace(.22, math.pi - .22, 17))**.55, SNOW, m=16, flat=.62, hint=(0, 1, 0), rough=.85)
    r = np.random.default_rng(12)
    for x, y, q, h in ((-.78, .06, .30, .15), (.82, .08, .34, .19), (-1.05, .22, .22, .09), (1.12, .16, .24, .10), (.70, -.14, .15, .06), (-.68, -.16, .13, .05)): ell(b, V(x, y, bz((x, y)) - .02), np.eye(3), V(q, q * .72, h), SNOW, n=14, m=24, rough=.85)
    # 天边三道远山，越远越淡
    for j, (R, hh, col) in enumerate(((33, 2.4, '#8FA6D6'), (38, 3.9, '#7F98CE'), (43, 5.6, '#7890CC'))):
        u = np.linspace(-115, 60, 260) * R2; g = np.random.default_rng(40 + j); f = np.zeros(260)
        for k in range(1, 9): f += np.abs(np.sin(u * (2.1 * k + g.random()) + g.random() * 6)) * -1. / k**1.15
        f = (f - f.min()) / (f.max() - f.min()); top = hh * (.22 + .78 * f**1.3); lv = np.array([-1.5, .0, .45, .8, .96, 1.])
        P = np.stack([np.stack([np.sin(u) * (R + 5 * (v if v > 0 else 0)), np.cos(u) * (R + 5 * (v if v > 0 else 0)), np.where(v > 0, top * v, -1.5)], -1) for v in lv])
        b.add(P.reshape(-1, 3), grid_faces(6, 260, False), srgb(col), rough=.9)
    # 星星: 大小不一，低处少
    n = 210; a_ = np.radians(-112 + 160 * r.random(n)); e = np.radians(7 + 48 * r.random(n)**.85); D = 52.
    C = np.stack([np.sin(a_) * np.cos(e), np.cos(a_) * np.cos(e), np.sin(e)], 1) * D; balls(b, C, D * .0011 * (.55 + 1.5 * r.random(n)**4), V(1, .97, .90), 14.)
    glow(b, V(0, .16, .92), V(1, 0, 0), V(0, 0, 1), 1.55, 1.50, srgb('#FF9A4A'), 1., .10, '辉光.门口', p=2.6)
    pk = b.pack(); st._upload('clay.门口', *pk['clay']); st._upload('辉光.门口', *pk['辉光.门口']); st._upload('flat.门口', *a.pack()['flat']); st.obs['flat.门口'].data.shade_flat()
    _only_camera(st.obs['辉光.门口']); st._门口 = {}


def breath(b, t, f, eye):
    """叹出来的一口白气，在门缝的光里散开"""
    t0 = TS + .02; m0 = f.hc + f.Mh @ V(0, f.hrs[1] * 1.02, -.09)
    if not hasattr(breath, 'm'):      # 从叹气那一刻的嘴边出去，之后不跟着头走
        g = Ghost(pose(**pose_at(TS + .10)[0]), HERO_LOOK); breath.m = (g.hc + g.Mh @ V(0, g.hrs[1] * 1.03, -.085), g.Mh[:, 1])
    m, d = breath.m; vw = norm(eye - m); X = norm(np.cross(vw, V(0, 0, 1))); Y = np.cross(X, vw)
    for i in range(6):
        u = (t - t0 - i * .055) / (1.05 + .07 * i)
        if 0 < u < 1:
            q = m + d * (.34 * ease_out(u) * (.75 + .08 * i)) + V(.02 * math.sin(i * 2.3), 0, .015 * math.sin(i * 1.7) + .10 * u * u); R = .035 + .13 * ease_out(u)
            glow(b, q, X, Y, R, R * .9, V(.86, .90, 1.), .34 * math.sin(math.pi * u**.55) * (1 - u * .3), .50, '辉光', p=1.6, n=7, m=18)


# ---------------------------------------------------------------- 镜头
def cam_wide(t):
    k = t / 5.2; k = .35 * k + .65 * smooth(k * .92 + .04)
    at = lerp(V(-.52, -.42, .88), V(-.17, -.40, .83), k); d = norm(V(.79, -.613, lerp(.045, .080, k))); return at + d * lerp(5.0, 3.35, k), at, 47.


def cam_close(t):
    k = smooth((t - CUT) / 2.0); a = math.radians(-134); at = V(.185, -.37, .845) + V(0, 0, .0); d = norm(V(-math.sin(a), math.cos(a), .10))
    return at + d * lerp(2.42, 2.18, k), at, 36.


MINE = ('月', '门缝', '门前', '补', '脸')


def shot(st, t):
    _world(st); wide = t < CUT; b = Buf()
    st.S.view_settings.exposure = 0.
    f = hero(b, t); face = f.hc
    eye, at, fov = (cam_wide if wide else cam_close)(t)
    if wide:
        snowfall(b, t, eye, at, face, 420, 21, 2.4, 13., .52, .0125); snowfall(b, t, eye, at, face, 20, 22, 1.1, 2.4, .50, .0110, hide=.42)
        breath(b, t, f, eye)
    else:
        snowfall(b, t, eye, at, face, 230, 31, 1.7, 9., .40, .0090, hide=.36); snowfall(b, t, eye, at, face, 10, 32, .9, 1.6, .40, .0070, hide=.45)
    pk = b.pack(); key = round(min(t, T_[6] + .06), 4); G = 'ground.门口'
    if G not in st.obs or st._门口.get('g') != key:
        P, F, c = ground_at(t); C = np.ones((len(c), 4)); C[:, :3] = c; M = np.zeros((len(c), 3)); M[:, 0] = .85; st._upload(G, P, F, C, M); st._门口['g'] = key
    keep = ST + (G,)
    st.put(pk, static=keep)
    for n in keep: st.obs[n].hide_render = False
    if '辉光' in st.obs: _only_camera(st.obs['辉光'])
    for n, o in st.lights.items():
        if n not in MINE: o.hide_render = True
    # 光: 左后方一盏冷月，把脚印照出影子；门缝漏出来的暖光打在脸上和雪上
    st.sky(srgb('#4A6AC0') * .62, srgb('#0A1440'), .95, fog=.015, fogcol=srgb('#4A6AC0') * .62, fogstr=.95)
    if wide:
        st.light('月', 'SUN', (0, 0, 9), 3.6, (.44, .64, 1), aim=(6.4, 1.6, 9 - 3.7), angle=.08)
        st.light('补', 'AREA', (3.2, -4.4, 3.2), 26, (.50, .66, 1), 3.0, aim=(-.3, -.5, .5))
        st.light('门缝', 'AREA', (.40, -.10, .92), 20, (1, .58, .24), .10, aim=(.02, -.9, .62), size_y=1.45)
        st.light('门前', 'AREA', (-.05, -.13, .50), 17, (1, .58, .25), .85, aim=(0, -1.05, 0), size_y=.55)
        st.light('脸', 'SPOT', (.80, -.33, .84), 5.0, (1, .56, .22), .05, aim=(.12, -.42, .78), spot=62, blend=.7)
        st.camera(eye, at, fov, dof=float(np.linalg.norm(face - eye)), fstop=2.8)
    else:
        st.light('月', 'SUN', (0, 0, 9), 1.5, (.55, .71, 1), aim=(-2.2, 4.4, 9 - 3.4), angle=.25)
        st.light('补', 'AREA', (-1.9, -2.3, 1.9), 16, (.45, .62, 1), 1.6, aim=(.1, -.4, .8))
        st.light('门缝', 'AREA', (.42, -.10, .92), 24, (1, .56, .22), .10, aim=(.05, -.6, .78), size_y=1.45)
        st.light('门前', 'AREA', (-.05, -.13, .50), 12, (1, .58, .25), .85, aim=(0, -1.05, 0), size_y=.55)
        st.light('脸', 'SPOT', (.80, -.33, .84), 5.5, (1, .56, .22), .05, aim=(.12, -.42, .78), spot=62, blend=.7)
        st.camera(eye, at, fov, dof=float(np.linalg.norm(face - eye)) - .16, fstop=2.4)
