"""季节: 沿路两边的静物 dress(buf)、跟着镜头走的天气 weather(buf, t, eye, look)、每个月的天色和灯 mood(d)。
全按 world.DB 的月份边界算，路改长改短这里自动跟着变。只由时间和固定种子决定，单独算哪一帧都一样。
月份坐标 mu: 0 = 1 月 1 日 .. 12 = 12 月 31 日，1.5 就是 2 月中。"""
import importlib, math
import numpy as np
from core import *
W = importlib.import_module('world')
RNG = np.random.default_rng
_DBF = W.DB.copy(); _DBF[0] = W.D0
def mu_d(d): return 12 - np.interp(d, _DBF, np.arange(13.))      # 离门 d 米 -> 月份坐标
def d_mu(m): return np.interp(12 - np.asarray(m, float), np.arange(13.), _DBF)
def ss(x, a, b):
    x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def win(m, a0, a1, b0, b1): return ss(m, a0, a1) * (1 - ss(m, b0, b1))


# ================================================================ 成批摆放: 一个模子，几百份一次算完
class T:
    """模子。fn(b) 里 mat='t' 的部分会染上每一份自己的颜色（col 当明暗），mat='k' 的保持原色"""
    def __init__(s, fn):
        b = Buf(); fn(b); P, F, C, M, K, n = [], [], [], [], [], 0
        for m, v in b.pack().items():
            P.append(v[0]); F.append(v[1] + n); C.append(v[2][:, :3]); M.append(v[3]); K.append(np.full(len(v[0]), float(m == 't'))); n += len(v[0])
        s.P, s.F, s.C, s.M, s.K = map(np.concatenate, (P, F, C, M, K)); s.n = n


def inst(buf, tm, pos, R, S, col=None, mat='clay', drape=False, rough=None, emit=None, alpha=None):
    """pos (n,3)，R (n,3,3)，S (n,3) 或 (n,)。drape: 每个点都贴着地面起伏（pos 的 z 只当离地高度）"""
    n = len(pos)
    if not n: return 0
    S = np.asarray(S, float); S = np.repeat(S[:, None], 3, 1) if S.ndim == 1 else S
    P = np.einsum('nij,kj->nki', R * S[:, None, :], tm.P) + np.asarray(pos)[:, None]; P = P.reshape(-1, 3)
    if drape: P[:, 2] += W.hf(P[:, 0], P[:, 1])
    F = (tm.F[None] + (np.arange(n) * tm.n)[:, None, None]).reshape(-1, 4)
    C = np.repeat(tm.C[None], n, 0)
    if col is not None: C = C * (1 + (np.asarray(col)[:, None] - 1) * tm.K[None, :, None])
    M = np.repeat(tm.M[None], n, 0)
    if rough is not None: M[:, :, 0] = np.asarray(rough).reshape(-1, 1)
    if emit is not None: M[:, :, 1] = np.asarray(emit).reshape(-1, 1)
    buf.add(P, F, C.reshape(-1, 3), rough=M[:, :, 0].ravel(), emit=M[:, :, 1].ravel(), mat=mat)
    if alpha is not None: buf.d[mat]['M'][-1][:, 2] = np.repeat(alpha, tm.n)
    return n


def Rz(a):
    a = np.asarray(a, float) * R2; c, s, o, i = np.cos(a), np.sin(a), 0 * a, 0 * a + 1
    return np.stack([np.stack([c, -s, o], -1), np.stack([s, c, o], -1), np.stack([o, o, i], -1)], 1)
def Rax(ax, a):
    """绕各自的轴 ax (n,3) 转 a 度"""
    a = np.asarray(a, float) * R2; x, y, z = ax.T; c, s = np.cos(a), np.sin(a); k = 1 - c
    return np.stack([np.stack([c + x * x * k, x * y * k - z * s, x * z * k + y * s], -1), np.stack([y * x * k + z * s, c + y * y * k, y * z * k - x * s], -1), np.stack([z * x * k - y * s, z * y * k + x * s, c + z * z * k], -1)], 1)
def Rslope(x, y, yaw):
    """立在坡面上的朝向: z 轴是地面法线"""
    e = .12; hx = (W.hf(x + e, y) - W.hf(x - e, y)) / (2 * e); hy = (W.hf(x, y + e) - W.hf(x, y - e)) / (2 * e)
    n = np.stack([-hx, -hy, np.ones_like(hx)], -1); n /= np.linalg.norm(n, axis=1)[:, None]
    a = np.asarray(yaw) * R2; u = np.stack([np.cos(a), np.sin(a), 0 * a], -1); u -= n * (u * n).sum(1)[:, None]; u /= np.linalg.norm(u, axis=1)[:, None]
    return np.stack([u, np.cross(n, u), n], 2)


# ---------------------------------------------------------------- 模子
def _sheet(b, L, w, th, n=7, m=8, prof=None, fold=0., curl=0., mat='t', shade=1., tip=.0, x0=0., yaw=0., tilt=0., org=(0, 0, 0), notch=0.):
    """圆润的一片: 叶子、花瓣。沿 +Y 长 L，宽 w，厚 th，中间折 fold，往上卷 curl"""
    v = np.linspace(0, 1, n); pr = np.interp(v, *prof) if prof else np.sin(np.pi * v**.8)**.7
    pr = np.maximum(pr, .02); C = np.stack([0 * v, v * L, 0 * v], -1)
    q = Buf(); P = loft(q, C, np.stack([pr * w / 2, 0 * v, 0 * v], -1), np.stack([0 * v, 0 * v, (.35 + .65 * np.sin(np.pi * np.clip(v, .06, .94))) * th / 2], -1), m, V(1, 1, 1))
    u = P[:, 1] / L; P[:, 2] += fold * np.abs(P[:, 0]) + curl * L * u * u
    if notch: P[:, 1] -= notch * L * np.exp(-(P[:, 0] / (w * .12))**2) * (u > .6) * (u - .6) / .4
    P = P @ rx(-tilt).T @ rz(yaw).T + np.asarray(org, float); F = q.d['clay']['F'][0]
    c = np.asarray(shade, float); b.add(P, F, c if c.ndim else np.full(3, float(c)), rough=.5, mat=mat)
def _blade(b, r, h, w, lean, yaw, bend, base, shade, mat='t', m=4, n=5):
    v = np.linspace(0, 1, n); y = lean * v + bend * v**2.2; z = h * v - .45 * abs(bend) * v**3; C = np.stack([0 * v, y, z], -1)
    wd = w * np.interp(v, [0, .25, .7, 1], [.8, 1, .7, .10]); C = C @ rz(yaw).T + base
    X = np.array([rz(yaw) @ V(1, 0, 0)] * n) * wd[:, None] / 2; Yv = np.gradient(C, axis=0); Yv = np.cross(Yv, X); Yv /= np.linalg.norm(Yv, axis=1)[:, None] + 1e-9
    P = loft(q := Buf(), C, X, Yv * (wd * .26)[:, None], m, V(1, 1, 1)); sh = shade * (.72 + .36 * np.repeat(v, m)); b.add(P, q.d['clay']['F'][0], np.repeat(sh[:, None], 3, 1), rough=.55, mat=mat)
def _tuft(seed, k=9, h=.30, w=.045, spread=.07, bend=.10, dirn=None, up=.03):
    def f(b):
        r = RNG(seed)
        for i in range(k):
            a = i * 360 / k + r.normal() * 18; rr = spread * (.35 + .65 * r.random()); base = V(-math.sin(a * R2) * rr, math.cos(a * R2) * rr, -.02)
            yw = a if dirn is None else dirn + r.normal() * 28; _blade(b, r, h * (.62 + .5 * r.random()), w * (.85 + .4 * r.random()), up, yw, bend * (.6 + .9 * r.random()), base, .92 + .16 * r.random())
    return T(f)
def _mound(b, seed, n=8, m=22, mat='t', lump=.16, p=1.25, top=1.0, lowc=.86):
    """贴地的一堆: 半径 1、高 1，边埋进地里"""
    r = RNG(seed); u = np.linspace(0, 1, n)**.8; a = np.arange(m) * 2 * math.pi / m; ph = r.random(4) * 6.3
    e = 1 + lump * (np.sin(2 * a + ph[0]) * .6 + np.sin(3 * a + ph[1]) * .45 + np.sin(5 * a + ph[2]) * .22)
    X = u[:, None] * e * np.cos(a); Y = u[:, None] * e * np.sin(a); Z = np.clip(1 - u**2, 0, 1)[:, None]**p * (1 + .20 * u[:, None] * np.sin(3 * a + ph[3])) - .06 * u[:, None]**6
    P = np.stack([X.ravel(), Y.ravel(), Z.ravel()], -1); c = lowc + (top - lowc) * np.clip(Z.ravel() * 1.6, 0, 1); b.add(P, grid_faces(n, m), np.repeat(c[:, None], 3, 1), rough=.6, mat=mat)
def _flat(b, seed, n=6, m=26, mat='t', rough=.04, lump=.2):
    """贴地一滩水或冰: 中间略鼓，边收进地里"""
    r = RNG(seed); u = np.array([0, .45, .78, .92, .985, 1.0]); z = np.array([.016, .016, .015, .012, .002, -.02]); a = np.arange(m) * 2 * math.pi / m; ph = r.random(3) * 6.3
    e = 1 + lump * (np.sin(2 * a + ph[0]) * .7 + np.sin(3 * a + ph[1]) * .4 + np.sin(4 * a + ph[2]) * .2)
    P = np.stack([(u[:, None] * e * np.cos(a)).ravel(), (u[:, None] * e * np.sin(a)).ravel(), np.repeat(z, m)], -1); b.add(P, grid_faces(6, m), V(1, 1, 1), rough=rough, mat=mat)
def _flower(np_=5, kind=0):
    def f(b):
        g = srgb('#5FA04E'); h = 1.; tube(b, [V(0, 0, -.05), V(.03, .01, .5), V(0, 0, h)], .035, g, m=6, cap=0, mat='k')
        for a, z in ((40, .30), (215, .45)): _sheet(b, .42, .17, .035, n=4, m=5, curl=-.25, fold=.25, mat='k', shade=g * 1.05, yaw=a, tilt=38, org=(0, 0, z))
        if kind == 0:     # 摊开的五瓣
            for i in range(np_): _sheet(b, .40, .40, .085, n=5, m=6, prof=([0, .25, .65, .9, 1], [.35, .75, 1, .80, .30]), curl=.30, fold=-.0, yaw=i * 360 / np_, tilt=14, org=(0, 0, h), shade=1 - .05 * (i % 2))
            ell(b, V(0, 0, h + .055), np.eye(3), V(.13, .13, .09), srgb('#F6C445'), n=6, m=10, mat='k')
        else:             # 合拢的郁金香
            for i in range(6): _sheet(b, .40, .30, .07, n=5, m=6, prof=([0, .3, .6, .9, 1], [.5, 1, 1, .5, .1]), curl=-.12, yaw=i * 60, tilt=64 - 8 * (i % 2), org=(0, 0, h - .02), shade=1 - .07 * (i % 2))
    return T(f)
def _dandel(b):   # 蒲公英: 光滑白球上嵌一圈圈小圆点
    g = srgb('#6FA84C'); tube(b, [V(0, 0, -.05), V(.04, .0, .5), V(0, 0, 1)], .028, g, m=6, cap=0, mat='k'); c = V(0, 0, 1.12); ell(b, c, np.eye(3), V(.15, .15, .15), srgb('#F3F4EA') * .92, n=7, m=10, mat='k')
    for i in range(18):
        z = 1 - 2 * (i + .5) / 18; a = i * 2.39996; q = math.sqrt(1 - z * z); u = V(q * math.cos(a), q * math.sin(a), z); ell(b, c + u * .165, np.eye(3), V(1, 1, 1) * .046, srgb('#FFFFFF'), n=4, m=5, mat='k')
def _yellow(b):   # 开着的蒲公英
    tube(b, [V(0, 0, -.05), V(0, 0, 1)], .035, srgb('#6FA84C'), m=6, cap=0, mat='k')
    for i in range(8): _sheet(b, .24, .13, .05, n=4, m=4, yaw=i * 45, tilt=18, org=(0, 0, 1), shade=1 - .06 * (i % 2))
    ell(b, V(0, 0, 1.05), np.eye(3), V(.13, .13, .08), V(1.0, .82, .6), n=5, m=9, mat='t')
def _shroom(b):
    lathe(b, V(0, 0, -.05), np.eye(3), [(0, 0), (0, .17), (.10, .19), (.45, .13), (.72, .14), (.75, 0)], srgb('#F1E6D2'), m=10, mat='k')
    lathe(b, V(0, 0, .55), np.eye(3), [(.06, 0), (.03, .30), (0, .46), (.06, .50), (.17, .46), (.30, .33), (.38, .16), (.41, 0)], V(1, 1, 1), m=16, mat='t', rough=.35)
    for a, z, q in ((20, .24, .40), (95, .30, .32), (160, .20, .43), (235, .29, .33), (305, .22, .42), (0, .39, .02)): ell(b, V(q * math.cos(a * R2), q * math.sin(a * R2), .55 + z), np.eye(3), V(.075, .075, .045), srgb('#FBF3E3'), n=5, m=7, mat='k')
def _biglf(b):    # 夏天的大圆叶，三四片一丛
    for i, (a, h, s) in enumerate(((10, .62, 1), (125, .46, .85), (235, .54, .92), (310, .34, .7))):
        p = V(-math.sin(a * R2) * .12, math.cos(a * R2) * .12, h); tube(b, [V(0, 0, -.05), p * V(.5, .5, .6), p], .030, V(.75, .8, .75), m=6, cap=0, mat='t')
        _sheet(b, .62 * s, .56 * s, .055, n=8, m=8, prof=([0, .08, .3, .55, .8, 1], [.30, .72, 1, .92, .55, .04]), curl=-.38, fold=.24, yaw=a, tilt=24, org=p - V(-math.sin(a * R2), math.cos(a * R2), 0) * .07, shade=1 - .07 * i)
def _pumpkin(b):
    n, m = 11, 40; v = np.linspace(0, math.pi, n); a = np.arange(m) * 2 * math.pi / m; rib = 1 - .13 * np.abs(np.cos(4 * a))**3; s = np.sin(v)[:, None]
    P = np.stack([(s * rib * np.cos(a)).ravel(), (s * rib * np.sin(a)).ravel(), (.72 + (.72 * np.cos(v) - .16 * np.exp(-(v / .42)**2) + .10 * np.exp(-((math.pi - v) / .4)**2))[:, None] * np.ones(m)).ravel()], -1)
    c = np.repeat((.82 + .22 * (rib - .87) / .13)[None], n, 0).ravel(); b.add(P, grid_faces(n, m), np.repeat(c[:, None], 3, 1), rough=.42, mat='t')
    tube(b, [V(0, 0, 1.18), V(.02, .03, 1.42), V(.12, .06, 1.60)], np.array([.17, .11, .12]), srgb('#7C7A3E'), m=7, mat='k')
def _leaf(kind):
    def f(b):
        if kind == 0: _sheet(b, 1., .62, .10, n=7, m=6, prof=([0, .1, .4, .75, 1], [.12, .55, 1, .62, .04]), curl=.16, fold=.22, org=(0, -.5, 0)); tube(b, [V(0, -.5, .0), V(.03, -.72, .03)], .035, V(.7, .62, .55), m=4, cap=1, mat='t')
        else: _sheet(b, .80, 1.02, .10, n=7, m=8, prof=([0, .12, .55, .85, 1], [.06, .24, .88, 1, .62]), curl=.14, fold=.12, org=(0, -.38, 0), notch=.24); tube(b, [V(0, -.36, 0), V(-.05, -.75, .05)], .035, V(.72, .66, .5), m=4, cap=1, mat='t')
    return T(f)
_petal = T(lambda b: _sheet(b, 1., .78, .13, n=6, m=7, prof=([0, .25, .65, .9, 1], [.12, .62, 1, .80, .35]), curl=.30, fold=.22, org=(0, -.5, 0), notch=.10))
def _pine(b):   # 压着雪的矮松
    g = srgb('#5B8A8E'); cyl(b, V(0, 0, -.08), V(0, 0, .3), .08, srgb('#6E4A38'), m=7, mat='k')
    for i, (z, R, H) in enumerate(((.16, .52, .52), (.50, .38, .46), (.80, .25, .40))):
        lathe(b, V(0, 0, z), rz(i * 37), [(0, 0), (0, R * .8), (.05, R), (.12, R * .93), (H * .55, R * .5), (H, 0)], g * (.92 + .06 * i), m=14, mat='k')
        c = R * .80; M = 14; a = np.arange(M) * 2 * math.pi / M; e = 1 + .09 * np.sin(5 * a + i); rows = [(.13 + .02, .0), (.12, c), (.17, c * 1.04), (.17 + H * .25, c * .70), (.12 + H * .72, c * .30), (.16 + H * .92, .0)]
        P = np.concatenate([np.stack([rr * e * np.cos(a), rr * e * np.sin(a), np.full(M, z + zz)], -1) for zz, rr in rows]); b.add(P, grid_faces(len(rows), M), srgb('#F4F8FE'), rough=.7, mat='k')
def _twig(seed):   # 冬天的枯枝
    def f(b):
        r = RNG(seed)
        for i in range(4):
            a = i * 90 + r.random() * 50; u = V(math.cos(a * R2), math.sin(a * R2), 0); p1 = u * .10 + V(0, 0, .42); p2 = u * (.26 + .1 * r.random()) + V(0, 0, .82 + .2 * r.random())
            tube(b, [V(0, 0, -.05), p1, p2], np.array([.042, .032, .016]), V(1, 1, 1), m=6, cap=1, mat='t')
            q = p1 + (p2 - p1) * .35; w = rz(55 * (1 if i % 2 else -1)) @ u; tube(b, [q, q + w * .12 + V(0, 0, .14), q + w * .17 + V(0, 0, .28)], np.array([.024, .019, .012]), V(1, 1, 1), m=5, cap=1, mat='t')
            ell(b, p1 + V(0, 0, .02) + u * .03, np.eye(3), V(.07, .07, .035), srgb('#F6F9FF'), n=5, m=8, mat='k')
    return T(f)


# ================================================================ 静物
PUD = []      # 7-8 月的水洼 (x, y, 半径)，雨点的涟漪往这里落
_PLAN = {}
def _ground_ok(x, y, rad, big=()):
    """离每个人 0.45 米以上（带大道具的人再远些），不碰已经摆下的大件，不进抱团的圆"""
    Q = importlib.import_module('crowd'); w = np.array([Q.WIDE.get(a, .45) if m else .45 for a, m in zip(Q.ACTN, Q.MAIN)])
    x = np.asarray(x, float); y = np.asarray(y, float); ok = (np.hypot(x[:, None] - Q.POS[:, 0], y[:, None] - Q.POS[:, 1]) - w).min(1) > np.asarray(rad)
    if len(big): B = np.array(big); ok &= (np.hypot(x[:, None] - B[:, 0], y[:, None] - B[:, 1]) - B[:, 2]).min(1) > np.asarray(rad) * .8
    return ok & (np.hypot(x - W.HUG[0], y - W.HUG[1]) > 6.6 + np.asarray(rad))
_L = W._s1 - W._s0
def at(mu, lat):
    """月份坐标 + 离路中心多远（右正）-> 世界 x, y 和路的朝向(度)"""
    mu = np.asarray(mu, float); d = d_mu(mu); s = (np.interp(d, W._dd, W._ss) - W._s0) / _L; s = np.where(mu < 0, s - mu * 4 / _L, s)
    x, y, tx, ty = W.road(s); return x + ty * lat, y - tx * lat, np.degrees(np.arctan2(-tx, ty))
def scatter(r, n, m0, m1, l0, l1, rad, big=(), want_rd=None, power=1.):
    """在 m0..m1 月、离路 l0..l1 米的两侧撒 n 个能放的点。rad 是占地半径"""
    N = n * 5; mu = m0 + (m1 - m0) * r.random(N) + r.normal(0, .06, N); la = (l0 + (l1 - l0) * r.random(N)**power) * np.where(r.random(N) < .5, -1, 1); rd = np.broadcast_to(np.asarray(rad, float), (N,))
    x, y, _ = at(mu, la); ok = _ground_ok(x, y, rd, big)
    if l0 >= .9: ok &= W.roaddist(x, y) - np.minimum(rd, .3) * .6 > .86
    i = np.flatnonzero(ok)[:n]; return x[i], y[i], mu[i], la[i], i
def spots(r, n, m0, m1, l0, l1, rad, big, sep=0.):
    """大件: 一个个找空位，记进 big"""
    o = []
    for _ in range(4000):
        if len(o) >= n: break
        mu = m0 + (m1 - m0) * r.random(); la = (l0 + (l1 - l0) * r.random()) * (1 if (len(o) + int(r.random() < .25)) % 2 else -1); x, y, a = (float(v) for v in at(mu, la))
        if _ground_ok([x], [y], rad, big)[0] and all(math.hypot(x - p[0], y - p[1]) > sep for p in o): o.append((x, y, a, la, mu)); big.append((x, y, rad))
    return o
def pick(r, cols, n): c = np.array([srgb(q) for q in cols]); return c[r.integers(0, len(c), n)] * (.90 + .20 * r.random((n, 1)))
def _z(x, y, up=0.): return np.stack([x, y, W.hf(x, y) + up], -1)


def _build():
    b = Buf(); r = RNG(2026); big = []; lv = [_leaf(0), _leaf(1)]; mat = 'x'; C = lambda x, y, u=0.: np.stack([x, y, np.full(len(x), u)], -1); add = lambda tm, *a, **k: inst(b, tm, *a, mat=mat, **k); one = lambda o: np.array([(p[0], p[1]) for p in o]).reshape(-1, 2).T
    I1 = lambda n: np.repeat(np.eye(3)[None], n, 0)
    # -------- 先放大件（占位），再撒小的
    for (x, y, a, la, mu) in spots(r, 7, 10.05, 11.75, 1.75, 5.2, .16, big, 3.2): _lamp(b, x, y, a, la, mat)                              # 路灯
    for (x, y, a, la, mu) in spots(r, 1, 10.1, 10.7, 1.7, 3.2, .22, big): _mailbox(b, x, y, a, la, mat)                                     # 邮筒
    for (x, y, a, la, mu) in spots(r, 3, 8.2, 9.9, 1.8, 5.4, .52, big, 3.): _bench(b, x, y, a, la, mat)                                      # 长椅
    _strings(b, 0., 1.95, mat); _strings(b, 10.9, 12.05, mat)                                                                              # 小灯串
    o = spots(r, 13, 0., 1.95, 1.8, 6., .30, big, .9) + spots(r, 9, 10.9, 11.9, 1.8, 6., .30, big, .9)
    x, y = one(o); n = len(x); add(T(_pine), _z(x, y, -.02), Rz(r.random(n) * 360), .50 + .22 * r.random(n))
    _edge(b, -.5, 1.95, mat); _edge(b, 10.95, 11.8, mat)
    # -------- 1-2 月、11-12 月: 雪堆、冰面
    for m0, m1, N, sc in ((-.4, 2.0, 62, 1.), (-.4, 2.0, 30, .5), (10.55, 11.95, 44, .8), (10.55, 11.95, 20, .5)):
        x, y, mu, la, i = scatter(r, N, m0, m1, .95, 6 if sc > .6 else 2.2, .26 if sc > .6 else .14, big); n = len(x); s = (.24 + .34 * r.random(n)**1.5 * np.clip(np.abs(la) / 2.5, .6, 1.2)) * sc; k = r.integers(0, 3, n)
        for q in range(3): e = k == q; add(T(lambda bb: _mound(bb, 40 + q)), C(x[e], y[e]), Rz(r.random(e.sum()) * 360), np.stack([s[e], s[e] * .8, s[e] * (.42 + .25 * r.random(e.sum()))], -1), np.repeat(srgb('#EEF4FF')[None], e.sum(), 0), drape=True)
    for m0, m1, N in ((.1, 1.9, 13), (11.1, 11.9, 5)):
        x, y, mu, la, i = scatter(r, N, m0, m1, 0, 2.2, .2, big); n = len(x)
        for q in range(2): e = np.arange(n) % 2 == q; s = .20 + .20 * r.random(e.sum()); add(T(lambda bb: _flat(bb, 50 + q, rough=.09)), C(x[e], y[e]), Rz(r.random(e.sum()) * 360), np.stack([s, s * .7, 1 + 0 * s], -1), pick(r, ('#BCDCF2', '#CBE5F5', '#AED2EE'), e.sum()), drape=True)
    # 雪球小粒，压在路边
    x, y, mu, la, i = scatter(r, 120, -.3, 1.9, .9, 5, .03, big); n = len(x); add(T(lambda bb: ell(bb, V(0, 0, .6), np.eye(3), V(1, 1, .8), V(1, 1, 1), n=6, m=9, mat='t')), _z(x, y), Rz(r.random(n) * 360), .022 + .04 * r.random(n)**2, np.repeat(srgb('#F1F6FF')[None], n, 0))
    # -------- 3-4 月: 草芽、陶土花、落地的花瓣
    tf = [_tuft(10 + q, 5, .15, .034, .035, .05) for q in range(3)]
    x, y, mu, la, i = scatter(r, 280, 1.95, 4.1, .95, 5.4, .05, big); n = len(x)
    for q in range(3): e = np.arange(n) % 3 == q; add(tf[q], _z(x[e], y[e]), Rz(r.random(e.sum()) * 360), .75 + .7 * r.random(e.sum()), pick(r, ('#8CC152', '#A3CF5E', '#74B04E'), e.sum()))
    fl = [_flower(5, 0), _flower(5, 1), _flower(6, 0)]; pal = ('#FF9EBB', '#FFFFFF', '#F7C1E0', '#FFD35C', '#C9A6EE', '#FFB08A')
    x, y, mu, la, i = scatter(r, 180, 2.0, 4.15, .98, 5.4, .10, big); n = len(x); k = r.integers(0, 3, n); sz = .15 + .17 * r.random(n) * np.clip(np.abs(la) / 2.2, .5, 1.25)
    for q in range(3): e = k == q; add(fl[q], _z(x[e], y[e]), Rz(r.random(e.sum()) * 360) @ Rax(np.repeat(V(1, 0, 0)[None], e.sum(), 0), r.normal(0, 9, e.sum())), np.stack([sz[e] * 1.12, sz[e] * 1.12, sz[e] * (.85 + .5 * r.random(e.sum()))], -1), pick(r, pal, e.sum()))
    x, y, mu, la, i = scatter(r, 620, 1.9, 4.2, 0, 5.2, .0, big, power=1.2); n = len(x); a = r.random(n) * 360; s = .055 + .035 * r.random(n)
    add(_petal, _z(x, y, .012), Rslope(x, y, a) @ Rax(np.repeat(V(1, 0, 0)[None], n, 0), r.normal(0, 7, n)), np.stack([s, s, s * .7], -1), pick(r, ('#FFC4D6', '#FFE3EA', '#FF9FBE', '#FFF4F5'), n))
    # -------- 5-6 月: 厚草、蒲公英、小石头
    tg = [_tuft(20 + q, 9, .34, .050, .085, .13) for q in range(4)]
    x, y, mu, la, i = scatter(r, 430, 3.9, 6.15, 1.0, 5.6, .09, big); n = len(x); s = (.45 + .55 * r.random(n)) * np.clip(.35 + np.abs(la) / 3.2, .6, 1.25)
    for q in range(4): e = np.arange(n) % 4 == q; add(tg[q], _z(x[e], y[e]), Rz(r.random(e.sum()) * 360), s[e], pick(r, ('#6DBB45', '#86CB4C', '#4FA64A', '#A5D65A'), e.sum()))
    x, y, mu, la, i = scatter(r, 62, 4.0, 6.1, 1.0, 4.6, .08, big); n = len(x); add(T(_dandel), _z(x, y), Rz(r.random(n) * 360) @ Rax(np.repeat(V(0, 1, 0)[None], n, 0), r.normal(0, 7, n)), .24 + .20 * r.random(n))
    x, y, mu, la, i = scatter(r, 120, 4.0, 6.1, .95, 6, .07, big); n = len(x); s = .16 + .12 * r.random(n); add(T(_yellow), _z(x, y), Rz(r.random(n) * 360), np.stack([s * 1.3, s * 1.3, s], -1), pick(r, ('#FFCB2E', '#FFD84F', '#FFFFFF'), n))
    st = T(lambda bb: _mound(bb, 61, n=7, m=14, lump=.12, p=.62, lowc=.8)); x, y, mu, la, i = scatter(r, 90, 4.0, 6.9, .92, 5.5, .08, big); n = len(x); s = .05 + .09 * r.random(n)**1.6; add(st, C(x, y), Rz(r.random(n) * 360), np.stack([s, s * .8, s * .75], -1), pick(r, ('#B9BDB6', '#A5ABA8', '#CFCBBE'), n), drape=True)
    dz = T(lambda bb: ([_sheet(bb, .5, .26, .06, n=4, m=4, yaw=i * 60, tilt=8, shade=1 - .05 * (i % 2)) for i in range(6)], ell(bb, V(0, 0, .05), np.eye(3), V(.17, .17, .09), srgb('#F9C63A'), n=5, m=8, mat='k')))
    x, y, mu, la, i = scatter(r, 150, 4.0, 6.0, 0, 1.6, .0, big, power=.7); n = len(x); a = r.random(n) * 360; s = .055 + .035 * r.random(n); add(dz, _z(x, y, .010), Rslope(x, y, a), s, pick(r, ('#FFFFFF', '#FFF6E0', '#FFE27A'), n))
    x, y, mu, la, i = scatter(r, 260, 4.0, 6.3, 0, 1.7, .0, big, power=.8); n = len(x); a = r.random(n) * 360; s = .040 + .035 * r.random(n); add(lv[0], _z(x, y, .010), Rslope(x, y, a), np.stack([s, s, s * .8], -1), pick(r, ('#7CC24A', '#98D25C', '#5DAE4C'), n))
    e_ = r.random(130); x, y, mu, la, i = scatter(r, 130, 1.95, 6.2, .93, 1.25, .05, big); n = len(x); add(tf[0], _z(x, y), Rz(r.random(n) * 360), .7 + .5 * r.random(n), pick(r, ('#7CC24A', '#98D25C', '#5DAE4C'), n))
    # -------- 7-8 月: 积水、打弯的草、蘑菇、大叶子
    x, y, mu, la, i = scatter(r, 34, 6.15, 8.1, 0, 3.2, .12, big, power=.9); n = len(x); s = .20 + .30 * r.random(n)
    keep = [j for j in range(n) if all(math.hypot(x[j] - x[p], y[j] - y[p]) > (s[j] + s[p]) * 1.05 for p in range(j))]; x, y, s = x[keep], y[keep], s[keep]; n = len(x)
    PUD.clear(); PUD.extend(zip(x, y, s))
    for q in range(3): e = np.arange(n) % 3 == q; add(T(lambda bb: _flat(bb, 70 + q, rough=.03)), C(x[e], y[e]), Rz(r.random(e.sum()) * 360), np.stack([s[e], s[e] * .78, 1 + 0 * s[e]], -1), pick(r, ('#7F9DBB', '#8FAECB'), e.sum()), drape=True)
    tb = [_tuft(30 + q, 9, .33, .052, .08, .26, dirn=-95) for q in range(3)]
    x, y, mu, la, i = scatter(r, 250, 6.05, 8.1, 1.0, 5.6, .11, big); n = len(x); s = (.5 + .5 * r.random(n)) * np.clip(.4 + np.abs(la) / 3.2, .65, 1.2)
    for q in range(3): e = np.arange(n) % 3 == q; add(tb[q], _z(x[e], y[e]), Rz(r.normal(0, 14, e.sum())), s[e], pick(r, ('#2F8F6C', '#3FA071', '#5DB277'), e.sum()), rough=np.full(e.sum(), .32))
    x, y, mu, la, i = scatter(r, 40, 6.0, 8.05, 1.35, 6, .24, big); n = len(x); add(T(_biglf), _z(x, y), Rz(r.random(n) * 360), .40 + .30 * r.random(n), pick(r, ('#3E9C72', '#57AE74', '#2E8672'), n), rough=np.full(n, .28))
    x, y, mu, la, i = scatter(r, 26, 6.3, 8.9, .98, 5.5, .12, big); xs, ys, zs = [], [], []
    for j in range(len(x)):
        for q in range(3): a = r.random() * 6.3; g = .10 * q * (.7 + .5 * r.random()); xs.append(x[j] + g * math.cos(a)); ys.append(y[j] + g * math.sin(a)); zs.append((.20, .13, .09)[q] * (.8 + .5 * r.random()))
    n = len(xs); add(T(_shroom), _z(np.array(xs), np.array(ys)), Rz(r.random(n) * 360) @ Rax(np.repeat(V(1, 0, 0)[None], n, 0), r.normal(0, 8, n)), np.array(zs), pick(r, ('#E0A24E', '#B98BD0', '#D98A54', '#F0D08A'), n))
    # -------- 9-10 月: 落叶堆、南瓜、枯草
    lc = ('#F2A71B', '#E9861C', '#FFC62E', '#C9651E', '#B8792E', '#F6B93B', '#D87A2A')
    o = spots(r, 13, 8.1, 10.35, 1.7, 5.8, .40, big, 1.0); x, y = one(o); n = len(x); s = .34 + .16 * r.random(n)
    add(T(lambda bb: _mound(bb, 81, n=8, m=22, p=1.0)), C(x, y), Rz(r.random(n) * 360), np.stack([s, s * .9, s * .62], -1), pick(r, ('#C9742A', '#B9702C'), n), drape=True)
    for j in range(n):   # 堆面上铺一层叶子
        K = 40; q = np.sqrt(r.random(K)) * 1.12; a = r.random(K) * 6.283; xx = x[j] + q * np.cos(a) * s[j]; yy = y[j] + q * np.sin(a) * s[j] * .9; zz = np.clip(1 - q**2, 0, 1) * s[j] * .62
        P = _z(xx, yy, .018) + np.stack([0 * zz, 0 * zz, zz], -1); ax = np.stack([-np.sin(a), np.cos(a), 0 * a], -1); R_ = Rax(ax, np.clip(q, 0, 1) * 34 + r.normal(0, 11, K)) @ Rz(r.random(K) * 360); sz = .13 + .06 * r.random(K); c = pick(r, lc, K)
        for w in range(2): e = np.arange(K) % 2 == w; add(lv[w], P[e], R_[e], sz[e], c[e])
    x, y, mu, la, i = scatter(r, 680, 7.95, 10.75, 0, 5.0, .0, big, power=1.2); n = len(x); a = r.random(n) * 360; s = .085 + .065 * r.random(n); R_ = Rslope(x, y, a) @ Rax(np.repeat(V(1, 0, 0)[None], n, 0), r.normal(0, 8, n)); c = pick(r, lc, n)
    for w in range(2): e = np.arange(n) % 2 == w; add(lv[w], _z(x[e], y[e], .014), R_[e], np.stack([s[e], s[e], s[e] * .7], -1), c[e])
    o = spots(r, 22, 8.3, 10.2, 1.0, 5.6, .20, big, .35); x, y = one(o); n = len(x); s = .10 + .10 * r.random(n); add(T(_pumpkin), _z(x, y, -.012), Rz(r.random(n) * 360) @ Rax(np.repeat(V(1, 0, 0)[None], n, 0), r.normal(0, 6, n)), np.stack([s * 1.12, s * 1.12, s * (.9 + .25 * r.random(n))], -1), pick(r, ('#F08A24', '#F5A033', '#E9771E', '#F3E3BE'), n))
    td = [_tuft(90 + q, 9, .40, .036, .07, .13) for q in range(3)]
    x, y, mu, la, i = scatter(r, 190, 8.0, 10.6, 1.1, 5.6, .09, big); n = len(x); s = (.5 + .55 * r.random(n)) * np.clip(.4 + np.abs(la) / 3.4, .6, 1.2)
    for q in range(3): e = np.arange(n) % 3 == q; add(td[q], _z(x[e], y[e]), Rz(r.random(e.sum()) * 360), s[e], pick(r, ('#D9B25A', '#C99A45', '#E8CB7C', '#B98C48'), e.sum()))
    # -------- 11-12 月: 薄雪片、枯枝
    x, y, mu, la, i = scatter(r, 60, 10.15, 11.4, .9, 6, .12, big); n = len(x); s = .16 + .30 * r.random(n); add(T(lambda bb: _mound(bb, 95, n=7, m=22, lump=.26, p=.55, lowc=.93)), C(x, y), Rz(r.random(n) * 360), np.stack([s, s * .7, .030 + .02 * r.random(n)], -1), np.repeat(srgb('#EAF0FC')[None], n, 0), drape=True)
    tw = [_twig(q) for q in (101, 102, 103)]; x, y, mu, la, i = scatter(r, 66, 10.0, 11.95, 1.15, 6, .20, big); n = len(x); s = .42 + .42 * r.random(n)
    for q in range(3): e = np.arange(n) % 3 == q; add(tw[q], _z(x[e], y[e]), Rz(r.random(e.sum()) * 360), s[e], pick(r, ('#7A5648', '#6A4A44', '#8C6650'), e.sum()))
    return b.pack()['x']


SNOWC = srgb('#F3F7FF')
def _lamp(b, x, y, a, la, mat):
    c = V(x, y, W.hz(x, y) - .03); M = rz(a) @ (np.diag([1., 1, 1]) if la < 0 else rz(180)); pc = srgb('#3C4A57'); h = 1.92     # M 的 +x 朝路
    lathe(b, c, np.eye(3), [(0, 0), (0, .12), (.06, .125), (.10, .075), (.16, .045), (h, .032), (h, 0)], pc, m=12, mat=mat, rough=.4)
    p = bez(c + V(0, 0, h - .04), c + V(0, 0, h + .20), c + M @ V(.32, 0, h + .24), c + M @ V(.34, 0, h + .02), 10); tube(b, p, .026, pc, m=8, mat=mat, rough=.4); g = p[-1] - V(0, 0, .11)
    lathe(b, g + V(0, 0, .06), np.eye(3), [(0, 0), (0, .15), (.03, .155), (.09, .09), (.12, .03), (.12, 0)], pc, m=16, mat=mat, rough=.4)
    lathe(b, g + V(0, 0, .085), np.eye(3), [(0, 0), (0, .13), (.04, .14), (.085, .08), (.10, 0)], SNOWC, m=14, mat=mat)
    ell(b, g, np.eye(3), V(.105, .105, .115), srgb('#FFA23A'), n=10, m=16, mat=mat, emit=4.2)
def _mailbox(b, x, y, a, la, mat):
    c = V(x, y, W.hz(x, y) - .02); M = rz(a + 180 + (24 if la > 0 else -24)); g = srgb('#2C7A6A'); f = M @ V(0, 1, 0)       # 邮筒: 绿的，投信口朝来路
    lathe(b, c, M, [(0, 0), (0, .17), (.07, .17), (.08, .145), (.66, .145), (.68, .175), (.73, .175), (.80, .12), (.84, .04), (.85, 0)], g, m=22, mat=mat, rough=.35)
    lathe(b, c + V(0, 0, .745), M, [(0, 0), (0, .165), (.045, .15), (.10, .085), (.125, 0)], SNOWC, m=18, mat=mat)
    rbox(b, c + f * .140 + V(0, 0, .55), M, V(.17, .035, .035), srgb('#14403A'), r=.012, mat=mat); rbox(b, c + f * .136 + V(0, 0, .32), M, V(.17, .03, .20), g * 1.35, r=.014, mat=mat)
def _bench(b, x, y, a, la, mat):
    c = V(x, y, W.hz(x, y)); M = rz(a + (-90 if la < 0 else 90) + (18 if la > 0 else -18)); w = srgb('#B9793F'); d = srgb('#4A4A50')      # 坐的人面朝路
    for i, yy in enumerate((-.12, .0, .12)): rbox(b, c + M @ V(0, yy, .30), M, V(.92, .105, .045), w * (.95 + .07 * i), r=.02, mat=mat, rough=.5)
    for zz in (.44, .56): rbox(b, c + M @ V(0, -.20 - (zz - .4) * .18, zz), M @ rx(-10), V(.92, .04, .095), w, r=.018, mat=mat, rough=.5)
    for sx in (-.36, .36):
        tube(b, [c + M @ V(sx, .13, -.06), c + M @ V(sx, .13, .27)], .026, d, m=7, mat=mat); tube(b, [c + M @ V(sx, -.13, -.06), c + M @ V(sx, -.16, .28), c + M @ V(sx, -.245, .62)], .026, d, m=7, mat=mat)
def _strings(b, m0, m1, mat):
    """人群后面的小灯串: 矮杆子撑着，一路下垂的弧线，五颜六色（没有红）"""
    cols = [srgb(c) for c in ('#FFB02E', '#2FC4B0', '#4F8FFF', '#FFD98A', '#9A74FF', '#6FD04A')]; Lm = abs(float(np.interp(d_mu(m0), W._dd, W._ss) - np.interp(d_mu(m1), W._dd, W._ss))); n = max(int(round(Lm / 2.3)), 1); k = 0
    for sd in (-1, 1):
        q = []
        for mu in np.linspace(m0, m1, n + 1):
            x, y, _ = (float(v) for v in at(mu, sd * 5.75))
            if math.hypot(x - W.HUG[0], y - W.HUG[1]) < 6.8: continue
            z = W.hz(x, y); top = V(x, y, z + 1.62); tube(b, [V(x, y, z - .05), top], .030, srgb('#6E4A38'), m=7, mat=mat); ell(b, top + V(0, 0, .03), np.eye(3), V(.055, .055, .04), SNOWC, n=6, m=10, mat=mat); q.append(top)
        for p0, p1 in zip(q, q[1:]):
            v = np.linspace(0, 1, 11)[:, None]; P = p0 + (p1 - p0) * v - V(0, 0, 1) * (.34 * 4 * v * (1 - v)); tube(b, P, .008, srgb('#3A4450'), m=5, cap=0, mat=mat)
            for w in P[1:-1]: ell(b, w - V(0, 0, .055), np.eye(3), V(.040, .040, .052), cols[k % 6], n=6, m=9, mat=mat, emit=2.4); k += 1


def _edge(b, m0, m1, mat):
    """贴着雪、沿路两边的一串彩灯"""
    cols = [srgb(c) for c in ('#FFB02E', '#2FC4B0', '#FFD98A', '#4F8FFF', '#FFB02E', '#9A74FF')]; Lm = abs(float(np.interp(d_mu(max(m0, 0)), W._dd, W._ss) - np.interp(d_mu(m1), W._dd, W._ss))) + (4 * -m0 if m0 < 0 else 0); n = int(Lm / .15)
    for sd in (-1, 1):
        mu = np.linspace(m0, m1, n); la = sd * (.90 + .035 * np.sin(np.arange(n) * .55 + sd)); x, y, _ = at(mu, la); ok = _ground_ok(x, y, 0.); P = _z(x, y, .012); j = 0
        while j < n:      # 碰到人就断开，绕过去再接
            e = j
            while e < n and ok[e]: e += 1
            if e - j <= 6: j = e + 1; continue
            tube(b, P[j:e], .009, srgb('#2F4A46'), m=5, cap=1, mat=mat)
            for q in range(j + 2, e - 1, 3): c = P[q] + V(0, 0, .030); ell(b, c, np.eye(3), V(.032, .032, .038), cols[(q // 3) % 6], n=6, m=9, mat=mat, emit=2.6)
            j = e + 1


def dress(buf):
    """一次性铺进世界的静物，放在 'clay.dress'"""
    if 'v' not in _PLAN: _PLAN['v'] = _build()
    P, F, C, M = _PLAN['v']; buf.add(P, F, C[:, :3], rough=M[:, 0], emit=M[:, 1], mat='clay.dress'); return len(P)


# ================================================================ 天气
def snow_w(m): return np.maximum(1 - ss(m, 1.55, 2.15), ss(m, 10.15, 11.0))
def petal_w(m): return win(m, 1.75, 2.25, 3.75, 4.35)
def seed_w(m): return win(m, 3.95, 4.5, 5.85, 6.3)
def rain_w(m): return win(m, 6.05, 6.55, 7.75, 8.15)
def leaf_w(m): return win(m, 7.95, 8.45, 10.2, 10.9)

_ball = T(lambda b: ell(b, V(0, 0, 0), np.eye(3), V(1, 1, 1), V(1, 1, 1), n=7, m=11, mat='t'))
_drop = T(lambda b: tube(b, [V(0, 0, -.5), V(0, 0, 0), V(0, 0, .5)], np.array([1., .8, .35]), V(1, 1, 1), m=5, cap=1, mat='t'))
def _seedf(b):   # 飘着的蒲公英: 一颗籽、一根杆、五片小圆瓣撑成伞
    ell(b, V(0, 0, -.62), np.eye(3), V(.09, .09, .17), srgb('#8A6A3E'), n=5, m=6, mat='k'); tube(b, [V(0, 0, -.5), V(0, 0, .28)], .028, srgb('#F2EEDD'), m=5, cap=0, mat='k')
    for i in range(9):
        a = i * 40 * R2; u = V(math.cos(a), math.sin(a), 0); q = u * .56 + V(0, 0, .26 + .34); tube(b, [V(0, 0, .26), u * .30 + V(0, 0, .40), q], .020, srgb('#FFFFFF'), m=4, cap=0, mat='k'); ell(b, q, np.eye(3), V(.085, .085, .06), srgb('#FFFFFF'), n=4, m=6, mat='k')
_seed = T(_seedf); _lv = [_leaf(0), _leaf(1)]
def _crownf(b):   # 溅起的水: 中间一根小水柱，周围几颗蹦开的水珠
    tube(b, [V(0, 0, 0), V(0, 0, .45), V(0, 0, .80)], np.array([.30, .12, .17]), V(1, 1, 1), m=6, cap=1, mat='t')
    for i in range(6): a = (i * 60 + 17 * (i % 2)) * R2; q = 1 - .3 * (i % 2); ell(b, V(math.cos(a) * q, math.sin(a) * q, .55 + .40 * (i % 3) / 2), np.eye(3), V(.17, .17, .13), V(1, 1, 1), n=4, m=6, mat='t')
_crown = T(_crownf); _ring = T(lambda b: torus(b, V(0, 0, 0), np.eye(3), 1., .05, V(1, 1, 1), n=18, m=4, flat=.6, mat='t'))

NP = 26000; TOP = 4.6; WX = 8.5; SLANT = .26
def _seeds():
    if 'w' in _PLAN: return _PLAN['w']
    r = RNG(77); d = -5 + (W.D1 + 5 + 7) * np.arange(NP) / NP      # 按离门远近排好，取镜头附近一段就行
    _PLAN['w'] = w = dict(d=d, x=W.px(d) + (r.random(NP) * 2 - 1) * WX, h=r.random(NP) * TOP, v=r.random(NP), ph=r.random(NP) * 6.2832, rank=r.random(NP), k=r.random(NP), sz=r.random(NP), ax=(lambda a: a / np.linalg.norm(a, axis=1)[:, None])(r.normal(size=(NP, 3))), mu=mu_d(d))
    return w
def _faces():
    if 'f' not in _PLAN: Q = importlib.import_module('crowd'); _PLAN['f'] = Q.POS + np.stack([0 * Q.SCL, 0 * Q.SCL, .80 * Q.SCL], -1)
    return _PLAN['f']
def flash(t):
    """闪电: 一下亮、紧跟一下弱的。每 1.3 秒一次，一强一弱；下不下雨由 weather 按镜头在哪个月来管"""
    o = 0.; n = math.floor((t - FL0) / 1.3)
    for a, p in ((FL0 + 1.3 * m, 1. if m % 2 == 0 else .7) for m in (n, n + 1)):
        for dt, k, q in ((0, 1., .07), (.17, .5, .16)):
            u = t - a - dt
            if u > -.03: o = max(o, p * k * (math.exp(-u / q) if u > 0 else 1 + u / .03))
    return o
FL0 = 15.95


def weather(buf, t, eye, look, fov=58, n_max=480, dens=1.):
    """look: 镜头朝向（单位向量）或看向的点都行。粒子住在世界里，镜头只是从中间穿过去。返回 dict(light=闪电 0..1)"""
    eye = np.asarray(eye, float); f = np.asarray(look, float); f = norm(f if abs(np.linalg.norm(f) - 1) < 2e-3 else f - eye); q = _seeds(); de = -eye[1]
    R = norm(np.cross(f, V(0, 0, 1))); U = np.cross(R, f); th = math.tan(math.radians(fov / 2)) * 1.12; tv = th * 9 / 16 * 1.10; cnt = 0
    a, b = np.searchsorted(q['d'], [de - 14.5, de + 14.5]); I = np.arange(a, b); I = I[np.hypot(q['x'][I] - eye[0], -q['d'][I] - eye[1]) < 14.5]
    I = I[((np.stack([q['x'][I], -q['d'][I]], -1) - eye[:2]) @ f[:2]) > -.5]
    mu = q['mu'][I]; pick_ = q['k'][I]; W5 = np.stack([snow_w(mu), petal_w(mu) * 1.15, seed_w(mu) * .42, rain_w(mu) * 1.25, leaf_w(mu) * .70], 1)
    kind = np.full(len(I), -1); tot = W5.sum(1); cs = np.cumsum(W5, 1) / np.maximum(tot, 1e-6)[:, None]; kind = (pick_[:, None] > cs).sum(1).clip(0, 4); amount = np.take_along_axis(W5, kind[:, None], 1)[:, 0]; amount = np.where(tot > 0, tot, 0)
    base = np.stack([q['x'][I], -q['d'][I]], -1); g = W.base_h(q['d'][I]); v, ph, rk = q['v'][I], q['ph'][I], q['rank'][I]; H = q['h'][I]; ks = np.arange(5)
    fall = np.choose(kind, [.42 + .34 * v, .36 + .26 * v, .05 + .07 * v, 9.0 + 1.5 * v, .55 + .40 * v]); z = (H - t * fall) % TOP; x = base[:, 0].copy(); y = base[:, 1].copy()
    # 飘的样子: 雪左右晃，花瓣摆，蒲公英慢慢横着走，叶子打旋
    sw = np.choose(kind, [.14, .26, .22, 0, .30]); wv = np.choose(kind, [1.1, 1.5, .7, 0, 2.3]) * (.8 + .5 * v); x += sw * np.sin(t * wv + ph); y += sw * np.choose(kind, [.6, .7, .8, 0, 1.]) * np.cos(t * wv * np.where(kind == 4, 1, .83) + ph); z = z + np.where(kind == 4, .06 * np.sin(2 * (t * wv + ph)), 0)
    x = np.where(kind == 3, x + SLANT * (z - 1.), x)
    P = np.stack([x, y, g + z], -1); d = P - eye; zc = d @ f; ok = (zc > .3) & (np.abs(d @ R) < zc * th + .35) & (np.abs(d @ U) < zc * tv + .35)
    dist = np.linalg.norm(d, axis=1); near = np.choose(kind, [.65, .85, .8, .9, 1.0])
    want = np.interp(dist, [.5, 2, 4, 7, 10, 14], [1., 1., .52, .20, .10, .05]) * amount * dens; ok &= (dist > np.where(kind == 0, 1.15, .6)) & (dist < 14) & (rk < want)
    j = np.flatnonzero(ok); P, kind, dist, rk, want, near = P[j], kind[j], dist[j], rk[j], want[j], near[j]; I = I[j]; z = z[j]; v = v[j]; ph = ph[j]
    P[:, 2] += W.hf(P[:, 0], P[:, 1]) - g[j]; d = P - eye; dist = np.linalg.norm(d, axis=1)
    # 大小的淡入淡出: 太近、太远、刚从天上生出来、落到地上，都缩没，不突然冒出来
    s = ss(dist, near * .75, near * 1.25) * (1 - ss(dist, 11.5, 14)) * ss(want / np.maximum(rk, 1e-4), 1., 1.25) * (1 - ss(z, TOP - .5, TOP - .05)); s *= np.where(kind == 3, 1, ss(z, -.01, .10))
    # 不挡脸: 挡在镜头和近处人脸之间的让开
    Fc = _faces(); df = Fc - eye; Lf = np.linalg.norm(df, axis=1); m = (Lf < 7.5) & (df @ f > .3)
    if m.any() and len(P):
        u = df[m] / Lf[m][:, None]; c = np.clip((d / dist[:, None]) @ u.T, -1, 1); an = np.arccos(c); rf = np.arctan(.30 / Lf[m]); cov = ss(an / rf, .75, 1.25); cov[(dist[:, None] > Lf[m] - .28)] = 1; s = s * cov.min(1)
    e = np.flatnonzero(s > .04); e = e[np.argsort(dist[e], kind='stable')[:n_max - 90]]; e = np.sort(e); P, kind, dist, s, I, z, v, ph = P[e], kind[e], dist[e], s[e], I[e], z[e], v[e], ph[e]; sz = q['sz'][I]; ax = q['ax'][I]; tint = q['k'][I] * 7919 % 1
    eyec = lambda n: np.repeat(np.eye(3)[None], n, 0); C = lambda cols, u: np.array([srgb(c) for c in cols])[(u * len(cols)).astype(int) % len(cols)]
    for k in range(5):
        w = kind == k; n = int(w.sum())
        if not n: continue
        S, p, uu = s[w], P[w], tint[w]
        if k == 0: rr = (.012 + .020 * sz[w]**2.2) * S; inst(buf, _ball, p, eyec(n), rr, np.repeat(srgb('#F6F9FF')[None], n, 0), emit=np.full(n, .28))
        elif k == 1: inst(buf, _petal, p, Rax(ax[w], ph[w] * 57 + t * (110 + 90 * v[w])) @ Rz(ph[w] * 57), (.050 + .042 * sz[w]) * S, C(('#FFB7CD', '#FFD9E3', '#FF9DBC', '#FFF0F3'), uu), emit=np.full(n, .35))
        elif k == 2:
            fire = uu < .34; e2 = ~fire; T_ = np.stack([.35 * np.sin(t * .9 + ph[w]), .35 * np.cos(t * .7 + ph[w] * 2), 1 + 0 * ph[w]], -1); T_ /= np.linalg.norm(T_, axis=1)[:, None]; X_ = np.cross(np.repeat(V(0, 1, 0)[None], n, 0), T_); X_ /= np.linalg.norm(X_, axis=1)[:, None]; M_ = np.stack([X_, np.cross(T_, X_), T_], 2) @ Rz(ph[w] * 57 + t * 25)
            inst(buf, _seed, p[e2], M_[e2], (.075 + .035 * sz[w][e2]) * S[e2], np.repeat(srgb('#FFFFFF')[None], e2.sum(), 0), emit=np.full(e2.sum(), .30)); inst(buf, _ball, p[fire], eyec(fire.sum()), (.013 + .010 * sz[w][fire]) * S[fire], np.repeat(srgb('#FFD873')[None], fire.sum(), 0), emit=1.2 + 1.3 * (.5 + .5 * np.sin(t * 3 + ph[w][fire] * 5)))
        elif k == 3:
            T_ = norm(V(SLANT, 0, 1)); X_ = norm(np.cross(V(0, 1, 0), T_)); M_ = np.repeat(np.stack([X_, np.cross(T_, X_), T_], 1)[None], n, 0); dw = dist[w]; rr = np.minimum(.0056, .0017 * dw) * S; S3 = np.stack([rr, rr, (.26 + .24 * sz[w]) * np.minimum(1, .30 + dw * .17)], -1); far = dw > 4.5; nr = ~far; rc = srgb('#CFE2F8')
            inst(buf, _drop, p[far], M_[far], S3[far], np.repeat(rc[None], far.sum(), 0), emit=np.full(far.sum(), .35), rough=np.full(far.sum(), .2)); inst(buf, _drop, p[nr], M_[nr], S3[nr], np.repeat(rc[None], nr.sum(), 0), emit=np.full(nr.sum(), .45), rough=np.full(nr.sum(), .2), mat='veil', alpha=.30 + .10 * dw[nr])
        else:
            sp = t * (150 + 130 * v[w]) * np.where(sz[w] > .5, 1, -1) + ph[w] * 57; M_ = Rz(sp) @ Rax(np.repeat(V(1, 0, 0)[None], n, 0), 38 * np.sin(t * (2.4 + v[w]) + ph[w] * 3) + 24) ; S2 = (.085 + .060 * sz[w]) * S; c = C(('#F2A71B', '#E9861C', '#FFC62E', '#C9651E', '#F6B93B'), uu)
            for l in range(2): e3 = (I[w] % 2) == l; inst(buf, _lv[l], p[e3], M_[e3], S2[e3], c[e3], emit=np.full(e3.sum(), .22))
        cnt += n
    cnt += _splash(buf, t, eye, f, R, th)
    L_ = float(rain_w(mu_d(de - 2.))); weather.count = cnt; return dict(light=flash(t) * L_, rain=L_)


def _splash(buf, t, eye, f, R, th):
    """雨点落地溅起的小水花 + 水洼里的涟漪"""
    c = eye[:2] + norm(f[:2]) * 3.2; n = 150; T0 = .34; r = _PLAN.setdefault('s', RNG(5).random((4096, 4))); i = np.arange(n); ph = r[i, 3]; cyc = np.floor(t / T0 + ph).astype(int); u = t / T0 + ph - cyc; h = r[(i * 131 + cyc * 977) % 4096]
    # 落点按世界格子取: 每个水花管一小格，格子跟世界走，不跟镜头滑
    G = 6.4; o = np.floor((c[None] - (np.stack([h[:, 0], h[:, 1]], -1) * G)) / G + .5) * G + np.stack([h[:, 0], h[:, 1]], -1) * G; x, y = o.T
    pu = np.array(PUD) if PUD else np.zeros((0, 3)); on = np.zeros(n, bool)
    if len(pu):   # 四成落进附近的水洼
        nr = np.flatnonzero(np.hypot(pu[:, 0] - eye[0], pu[:, 1] - eye[1]) < 9)
        if len(nr): on = h[:, 2] < .4; pk = pu[(np.floor(h[:, 2] / .4 * 4095).astype(int) * 7) % len(pu)]; a = h[:, 0] * 6.283; rr = pk[:, 2] * .62 * np.sqrt(h[:, 1]); x = np.where(on, pk[:, 0] + rr * np.cos(a), x); y = np.where(on, pk[:, 1] + rr * np.sin(a) * .78, y)
    d = np.stack([x, y], -1) - eye[:2]; zc = d @ norm(f[:2]); k = rain_w(mu_d(-y)); ok = (zc > .8) & (zc < 7) & (np.abs(d @ norm(R[:2])) < zc * th + .3) & (h[:, 3] < k)
    e = np.flatnonzero(ok); 
    if not len(e): return 0
    x, y, u, on = x[e], y[e], u[e], on[e]; P = np.stack([x, y, W.hf(x, y) + np.where(on, .016, .004)], -1); up = np.sin(np.pi * np.clip(u * 1.25, 0, 1))**.8; w = .018 + .040 * u; m = len(e); col = np.repeat(srgb('#D3E4F7')[None], m, 0); I = np.repeat(np.eye(3)[None], m, 0); g = up > .05
    inst(buf, _crown, P[g], I[g], np.stack([w, w, .055 * up + .002], -1)[g], col[g], emit=np.full(g.sum(), .28), rough=np.full(g.sum(), .2)); a = .02 + .13 * u; q = on; inst(buf, _ring, P[q] + V(0, 0, .003), I[q], np.stack([a, a, .10 * (1 - u) + .004], -1)[q], col[q], emit=np.full(q.sum(), .10), rough=np.full(q.sum(), .1))
    return int(g.sum() + q.sum())


# ================================================================ 天色和灯
_c = lambda h, k=1.: srgb(h) * k
_MOOD = [  # 月份坐标, 地平线, 天顶, 天光, 雾, 雾色, 雾亮, 日光色, 日光强, 日光方向, 曝光
    (0.3, _c('#74B6FC'), _c('#2874E4'), 1.70, .008, _c('#98C8FA'), 1.55, (1., .97, .94), 6.0, (.66, .68, -.58), .72),
    (1.6, _c('#A8CBFA'), _c('#4C90E8'), 1.70, .008, _c('#B4D2FA'), 1.55, (1., .94, .90), 5.8, (.60, .70, -.62), .72),
    (2.6, _c('#FF97B4'), _c('#7C9EFA'), 1.70, .009, _c('#FFA9C0'), 1.55, (1., .88, .78), 5.6, (.45, .76, -.68), .72),
    (3.6, _c('#FFB4B0'), _c('#62A6F6'), 1.70, .008, _c('#FFBDBA'), 1.55, (1., .90, .76), 5.8, (.15, .80, -.76), .70),
    (4.8, _c('#7FD0F4'), _c('#1F80EA'), 1.65, .006, _c('#90D6EE'), 1.45, (1., .94, .76), 7.0, (-.40, .70, -.84), .62),
    (5.6, _c('#78C4EE'), _c('#2076DC'), 1.60, .007, _c('#86CCE4'), 1.40, (1., .94, .76), 6.6, (-.50, .70, -.80), .62),
    (6.7, _c('#5D88B8'), _c('#274878'), 1.45, .013, _c('#5C84B2'), 1.15, (.86, .92, 1.), 3.5, (-.38, .82, -.72), .64),
    (7.5, _c('#5078AA'), _c('#203E70'), 1.38, .015, _c('#50749F'), 1.10, (.84, .91, 1.), 3.2, (.10, .85, -.74), .68),
    (8.4, _c('#FFB468'), _c('#5C8CD6'), 1.70, .009, _c('#FFB270'), 1.40, (1., .76, .46), 5.4, (.70, .60, -.50), .60),
    (9.3, _c('#FFB052'), _c('#6E8AD6'), 1.75, .008, _c('#FFB462'), 1.45, (1., .70, .36), 6.8, (.84, .54, -.42), .54),
    (10.2, _c('#FF9466'), _c('#5454B8'), 1.55, .009, _c('#F6946E'), 1.25, (1., .66, .44), 5.0, (.82, .54, -.42), .54),
    (10.9, _c('#D67A9A'), _c('#30389A'), 1.38, .010, _c('#B070A4'), 1.05, (.96, .76, .80), 3.4, (.68, .62, -.48), .54),
    (11.6, _c('#4F6CCE'), _c('#142A80'), 1.25, .010, _c('#4460BC'), .95, (.74, .83, 1.), 3.0, (.52, .70, -.58), .50),
    (12., _c('#4460C4'), _c('#10226E'), 1.20, .010, _c('#3C56B0'), .90, (.70, .80, 1.), 2.8, (.46, .70, -.60), .50)]
_mk = ('horizon', 'zenith', 'sky', 'fog', 'fogcol', 'fogstr', 'sun_col', 'sun_e', 'sun_dir', 'exposure')
_mx = np.array([m[0] for m in _MOOD]); _mv = [np.array([np.atleast_1d(np.asarray(m[i + 1], float)) for m in _MOOD]) for i in range(10)]
def mood(d, ahead=2.6):
    """镜头离门 d 米时的天色和灯。看的是镜头前面 ahead 米那块地方的月份"""
    m = float(mu_d(d - ahead)); i = int(np.clip(np.searchsorted(_mx, m) - 1, 0, len(_mx) - 2)); k = float(ss(m, _mx[i], _mx[i + 1])); o = {}
    for n, v in zip(_mk, _mv): a = v[i] + (v[i + 1] - v[i]) * k; o[n] = a if len(a) > 1 else float(a[0])
    o['sun_dir'] = norm(o['sun_dir']); return o
