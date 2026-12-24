"""小水獭的形体。光滑软胶整块：每帧按姿势用隐式曲面重新成形，四肢和身体连成一张皮。
静止时身高约 1，面朝 -Y，+X 是她的左手边，脚底 z=0。放进场景给 scale（桌上的她是 0.30），pos 就是米。

pose 是一个 dict，缺的键用 REST。角度都用度。
  根    pos(x,y,z) scale yaw pitch(正=往前扑) roll(正=往她左边倒)；piv 绕多高的地方翻（单位身高，0=脚底，空中用 .45）；sq 挤压(>0 压扁 <0 拉长)
  身    lean(前倾) side(正=往她左边弯) twist(正=肩朝她的左边扭)
  头    hyaw(正=转向她的左边) hpit(正=低头) hrol(正=歪向她的左边) hz(头往上抬，负=缩脖子) hsq(头自己的挤压) ear(正=耳朵往后倒)
  手    gL gR = 手掌目标点，长在胸口的坐标系里，跟着身子一起动；hL hR = 手掌目标点（根坐标系）；都不给就用 aL aR = (前后摆 正向前, 侧抬 0 垂下 90 平举, 肘弯)
  脚    fL fR = (x,y,z,pit) 脚掌相对静止位置的偏移（单位身高），pit 正=脚尖抬
  坐    sit 0–1，腿从站着变成挂在桌沿外；kick=(左,右) 小腿往前踢的角度
  尾    tail=(上下 正=翘, 左右 正=甩向她的左边, 卷)；floor 桌面在根坐标系里的高度，尾巴不许穿过去
  脸    blink 0–1 眨眼，lid 0–1 上眼皮盖下来（得意），low 0–1 下眼皮顶上来（笑弯），wide 眼睛瞪大，look(x,z) 眼珠看的方向，smile 0–1，smirk -1–1 嘴角往一边翘，open 0–1 张嘴
"""
import numpy as np
from numba import njit, prange
from math import sin, cos, radians as rad, sqrt, pi
from skimage.measure import marching_cubes

REST = dict(pos=(0, 0, 0), scale=1., yaw=0, pitch=0, roll=0, piv=0, sq=0, lean=0, side=0, twist=0, hyaw=0, hpit=0, hrol=0, hz=0, hsq=0, ear=0,
            aL=(0, 16, 10), aR=(0, 16, 10), hL=None, hR=None, gL=None, gR=None, fL=(0, 0, 0, 0), fR=(0, 0, 0, 0), sit=0, kick=(0, 0),
            tail=(0, 0, 0), floor=0., blink=0, lid=0, low=0, wide=0, look=(0, 0), smile=.6, smirk=0, open=0)

def Rx(a): a = rad(a); return np.array([[1, 0, 0], [0, cos(a), -sin(a)], [0, sin(a), cos(a)]])
def Ry(a): a = rad(a); return np.array([[cos(a), 0, sin(a)], [0, 1, 0], [-sin(a), 0, cos(a)]])
def Rz(a): a = rad(a); return np.array([[cos(a), -sin(a), 0], [sin(a), cos(a), 0], [0, 0, 1]])
def _nrm(n): return n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12)

# ---------------- 隐式曲面：几组零件，组里软软地融在一起，组和组之间只在关节处融，别处留一道干净的缝 ----------------
ELL, CAP, SUB = 0, 1, 2
躯, 头, 左手, 右手, 左腿, 右腿, 尾 = range(7); NG = 7
@njit(fastmath=True, cache=True)
def _smin(a, b, k):
    h = .5 + .5 * (b - a) / k; h = 0. if h < 0 else 1. if h > 1 else h
    return b * (1 - h) + a * h - k * h * (1 - h)
@njit(fastmath=True, cache=True)
def _prim(x, y, z, q):
    if q[0] == 1.:
        ax, ay, az = q[2], q[3], q[4]; bx, by, bz = q[5] - ax, q[6] - ay, q[7] - az
        px, py, pz = x - ax, y - ay, z - az; l = bx * bx + by * by + bz * bz + 1e-12
        h = (px * bx + py * by + pz * bz) / l; h = 0. if h < 0 else 1. if h > 1 else h
        dx, dy, dz = px - h * bx, py - h * by, pz - h * bz
        return sqrt(dx * dx + dy * dy + dz * dz) - (q[8] * (1 - h) + q[9] * h)
    px, py, pz = x - q[2], y - q[3], z - q[4]
    u = (q[8] * px + q[9] * py + q[10] * pz) / q[5]; v = (q[11] * px + q[12] * py + q[13] * pz) / q[6]; w = (q[14] * px + q[15] * py + q[16] * pz) / q[7]
    k0 = sqrt(u * u + v * v + w * w); k1 = sqrt((u / q[5]) ** 2 + (v / q[6]) ** 2 + (w / q[7]) ** 2) + 1e-9
    return k0 * (k0 - 1) / k1
@njit(fastmath=True, cache=True)
def _chain(x, y, z, P, i0):
    """一串珠子（尾巴）：先找到离哪一节最近，节和节之间软着取平均，弯的地方不起褶"""
    n = P.shape[0]; m = 1e9; far = 1e9
    for i in range(i0, n): d = (x - P[i, 2]) ** 2 + (y - P[i, 3]) ** 2 + (z - P[i, 4]) ** 2; far = min(far, d)
    far = sqrt(far) - P[i0, 5]
    if far > .12: return far
    W = X = Y = Z = R = 0.
    for ps in range(2):
        for i in range(i0, n - 1):
            a, b = P[i], P[i + 1]; bx, by, bz = b[2] - a[2], b[3] - a[3], b[4] - a[4]; h = ((x - a[2]) * bx + (y - a[3]) * by + (z - a[4]) * bz) / (bx * bx + by * by + bz * bz + 1e-12); h = 0. if h < 0 else 1. if h > 1 else h
            cx, cy, cz, r = a[2] + bx * h, a[3] + by * h, a[4] + bz * h, a[5] + (b[5] - a[5]) * h; e = sqrt((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2) - r
            if ps == 0: m = min(m, e)
            else: w = np.exp(-(e - m) / .012); W += w; X += w * cx; Y += w * cy; Z += w * cz; R += w * r
    return sqrt((x - X / W) ** 2 + (y - Y / W) ** 2 + (z - Z / W) ** 2) - R / W
@njit(fastmath=True, cache=True)
def _groups(x, y, z, P, dg):
    for g in range(NG): dg[g] = 1e9
    for i in range(P.shape[0]):
        q = P[i]; g = int(q[17])
        if q[0] == 3.: dg[g] = _chain(x, y, z, P, i); break          # 尾巴排在最后
        e = _prim(x, y, z, q)
        if q[0] == 2.: dg[g] = -_smin(-dg[g], e, q[1])
        elif dg[g] > 1e8: dg[g] = e
        else: dg[g] = _smin(dg[g], e, q[1])
@njit(fastmath=True, cache=True)
def _one(x, y, z, P, G, dg):
    _groups(x, y, z, P, dg); d = dg[0]
    for g in range(1, NG):
        if dg[g] > 1e8: continue
        q = G[g]; r = sqrt((x - q[0]) ** 2 + (y - q[1]) ** 2 + (z - q[2]) ** 2) / q[3]; t = 1 - r; t = 0. if t < 0 else t; t = t * t * (3 - 2 * t); d = _smin(d, dg[g], q[5] + (q[4] - q[5]) * t)
    return d
@njit(parallel=True, fastmath=True, cache=True)
def _grid(lo, s, nx, ny, nz, P, G, B):
    g = np.full((nx, ny, nz), np.float32(9.)); bx, by, bz = (nx + B - 1) // B, (ny + B - 1) // B, (nz + B - 1) // B; R = s * B * .87 + s
    for IJ in prange(bx * by):
        I, J = IJ // by, IJ % by; dg = np.empty(NG)
        for K in range(bz):
            c = _one(lo[0] + (I + .5) * B * s, lo[1] + (J + .5) * B * s, lo[2] + (K + .5) * B * s, P, G, dg)
            if abs(c) > R * 2.0:
                if c < 0: g[I * B:(I + 1) * B, J * B:(J + 1) * B, K * B:(K + 1) * B] = -9.
                continue
            for i in range(I * B, min(nx, I * B + B)):
                for j in range(J * B, min(ny, J * B + B)):
                    for k in range(K * B, min(nz, K * B + B)): g[i, j, k] = _one(lo[0] + i * s, lo[1] + j * s, lo[2] + k * s, P, G, dg)
    return g
@njit(parallel=True, fastmath=True, cache=True)
def _snap(V, P, G):
    """把格子点贴回真正的曲面，顺手算法线"""
    n = V.shape[0]; N = np.empty_like(V); e = 1.5e-3; C = 64
    for c in prange((n + C - 1) // C):
        dg = np.empty(NG)
        for i in range(c * C, min(n, c * C + C)):
            x, y, z = V[i, 0], V[i, 1], V[i, 2]; gx = gy = gz = 0.
            for _ in range(2):
                d = _one(x, y, z, P, G, dg); gx = (_one(x + e, y, z, P, G, dg) - _one(x - e, y, z, P, G, dg)) / (2 * e); gy = (_one(x, y + e, z, P, G, dg) - _one(x, y - e, z, P, G, dg)) / (2 * e); gz = (_one(x, y, z + e, P, G, dg) - _one(x, y, z - e, P, G, dg)) / (2 * e)
                l = gx * gx + gy * gy + gz * gz + 1e-9; x -= gx * d / l; y -= gy * d / l; z -= gz * d / l
            V[i, 0], V[i, 1], V[i, 2] = x, y, z; l = sqrt(gx * gx + gy * gy + gz * gz + 1e-9); N[i, 0], N[i, 1], N[i, 2] = gx / l, gy / l, gz / l
    return N
@njit(parallel=True, fastmath=True, cache=True)
def _gdist(V, P):
    D = np.empty((V.shape[0], NG))
    for i in prange(V.shape[0]): _groups(V[i, 0], V[i, 1], V[i, 2], P, D[i])
    return D
@njit(fastmath=True, cache=True)
def _trace(O, D, P, G, far):
    """从 O 沿 D 走到皮上，返回落点"""
    out = O.copy(); dg = np.empty(NG)
    for i in range(O.shape[0]):
        t = 0.
        for _ in range(60):
            d = _one(O[i, 0] + D[0] * t, O[i, 1] + D[1] * t, O[i, 2] + D[2] * t, P, G, dg); t += d * .85
            if abs(d) < 2e-4 or t > far: break
        out[i] = O[i] + D * t
    return out
def skin(P, G, s=.0075):
    c = P[:, 2:5]; iscap = P[:, 0] == 1; r = np.where(iscap, np.maximum(P[:, 8], P[:, 9]), P[:, 5:8].max(1))[:, None]; e = np.where(iscap[:, None], P[:, 5:8], c)
    A = P[:, 0] != 2; lo = np.minimum(c, e)[A] - r[A]; hi = np.maximum(c, e)[A] + r[A]; lo = lo.min(0) - .02; hi = hi.max(0) + .02; n = np.ceil((hi - lo) / s).astype(int) + 1
    g = _grid(lo, s, *n, P, G, 6); v, f, _, _ = marching_cubes(g, 0, spacing=(s,) * 3); v = (v + lo).astype(np.float64); N = _snap(v, P, G); return v, f.astype(np.int32), N

def ell(g, c, r, R=np.eye(3), k=.06, kind=ELL): return [kind, k, *c, *r, *R.T.ravel(), g]
def cap(g, a, b, ra, rb, k=.05): return [CAP, k, *a, *b, ra, rb] + [0] * 7 + [g]

# ---------------- 骨架 ----------------
HIPZ, NECK = .225, .505
SH = np.array([.186, -.004, .452]); L1, L2 = .116, .108          # 肩、上臂、前臂
FOOT = np.array([.132, -.030, .052])
SEAT = .052                                                        # 坐下时屁股底在根坐标系里的高度
def _cr(P, u):
    """过每个点的顺滑曲线"""
    i = np.clip(u.astype(int), 0, len(P) - 2); f = u - i; Q = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); a, b, c, d = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]
    return b + .5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)))
def _mix(a, b, t): return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t
def build(pose):
    """→ dict(P, G, H 头变换, B 胯变换, T 胸变换, pose, 手L, 手R)。都在根坐标系里"""
    p = {**REST, **pose}; P = []; G = np.zeros((NG, 6)); G[:, 3:] = 1, .05, .05
    hip = np.array([0, 0, HIPZ]); Rb = Rx(p['lean']) @ Ry(p['side']); Rt = Rb @ Rz(p['twist'])
    B = lambda v: hip + Rb @ (np.asarray(v, float) - hip); T = lambda v: hip + Rt @ (np.asarray(v, float) - hip); sit = p['sit']
    # 身：梨形，肚子圆圆鼓出来，胸往上收
    P += [ell(躯, B((0, .000, .252)), (.280, .258, .208), Rb, .08), ell(躯, T((0, .004, .405)), (.234, .208, .186), Rt, .12), ell(躯, B((0, -.052, .262)), (.212, .214, .166), Rb, .08)]
    # 头：横着的大圆，腮帮子鼓，嘴巴往前拱一点
    Rh = Rt @ Rz(p['hyaw']) @ Ry(p['hrol']) @ Rx(p['hpit']); hs = p['hsq']; Dh = np.array([1 / sqrt(max(.3, 1 - hs)),] * 2 + [1 - hs]); n0 = np.array([0, 0, NECK]); neck = T(n0 + [0, 0, p['hz']])
    H = lambda v: neck + Rh @ ((np.asarray(v, float) - n0) * Dh); hh = lambda c, r, k, kind=ELL: ell(头, H(c), np.array(r) * Dh, Rh, k, kind)
    P += [hh((0, .004, .728), (.330, .284, .236), .07)] + [hh((s * .138, -.026, .652), (.196, .212, .152), .10) for s in (-1, 1)]
    P += [hh((0, -.222, .628), (.140, .098, .080), .05)] + [hh((s * .050, -.270, .622), (.068, .054, .053), .035) for s in (-1, 1)]
    e = p['ear']; ez, ey = -.022 * e, .034 * e
    P += [hh((s * .300, .030 + ey, .824 + ez), (.063, .040, .064 - .012 * e), .028) for s in (-1, 1)] + [hh((s * .306, -.018 + ey, .828 + ez), (.040, .022, .041), .020, SUB) for s in (-1, 1)]
    op = p['open']; mc = np.array([0, -.325, .590 - .018 * op]); mr = np.array([.048 * (.55 + .45 * op), .080, .036 * op + .001])
    if op > .06: P.append(hh(mc, mr, .010, SUB))
    G[头] = *H((0, 0, NECK)), 1., .085, .085
    # 腿：短短一截。站着时脚掌走目标点；坐着时大腿往前伸，小腿挂下来
    for s, k, g in ((1, 'fL', 左腿), (-1, 'fR', 右腿)):
        fx, fy, fz, pit = p[k][:4]; hj = B((s * .122, -.012, .175)); ft = FOOT * [s, 1, 1] + (fx, fy, fz + abs(sin(rad(pit))) * (.07 if pit > 0 else .10) * (1 - sit)); Rf = Rz(s * 7) @ Rx(-pit)
        d = ft - hj; L = np.linalg.norm(d); bend = max(0, .20 - L); kn = (hj + ft) / 2 + np.array([s * .012, -bend * .85 - .006, bend * .2]); ank = ft + Rf @ np.array([0, .034, .022])
        if sit > 0:
            kc = p['kick'][0 if s > 0 else 1]; h2 = B((s * .125, -.095, .160)); k2 = np.array([s * .150, -.262, .146]); Rk = Rz(s * 6) @ Rx(-kc); a2 = k2 + Rk @ np.array([0, -.004, -.112]); R2 = Rz(s * 10) @ Rx(-(kc * .8 + 12 + pit)); f2 = a2 + R2 @ np.array([0, -.036, -.018]) + (fx, fy, fz)
            hj, kn, ank, ft = _mix(hj, h2, sit), _mix(kn, k2, sit), _mix(ank, a2, sit), _mix(ft, f2, sit); q = Rf * (1 - sit) + R2 * sit; u, _, w = np.linalg.svd(q); Rf = u @ w
        P += [cap(g, hj, kn, .100, .086, .05), cap(g, kn, ank, .086, .070, .05), ell(g, ft + Rf @ np.array([0, -.030, .006]), (.082, .118, .052), Rf, .04), ell(g, ft + Rf @ np.array([0, -.082, .016]), (.074, .062, .048), Rf, .03)]
        G[g] = *hj, .20, .060, .016
    # 手臂：上臂、前臂、圆手掌加一点点拇指
    out = {}
    for s, i, g in ((1, 'L', 左手), (-1, 'R', 右手)):
        sh = T(SH * [s, 1, 1]); tg = p['h' + i]; gg = p['g' + i]
        if gg is not None: tg = T(_clear(np.asarray(gg, float), s))
        if tg is not None:
            d = np.asarray(tg, float) - sh; L = np.linalg.norm(d); d = d / (L + 1e-9); mx = (L1 + L2) * .995; Lc = min(L, mx); st = min(1.45, L / Lc)          # 够不着就把手臂拉长一点，动画片的手
            a = (L1 * L1 - L2 * L2 + Lc * Lc) / (2 * Lc); hgt = sqrt(max(0, L1 * L1 - a * a)); up = Rt @ np.array([s * .85, .30, -.55]); up -= d * (up @ d); up /= np.linalg.norm(up) + 1e-9; el = sh + (d * a + up * hgt) * st; hd = sh + d * Lc * st
        else:
            sw, ab, eb = p['a' + i]; Ra = Rt @ Rx(-sw) @ Ry(-s * ab); el = sh + Ra @ np.array([0, 0, -L1]); hd = el + Ra @ Rx(-eb) @ np.array([0, 0, -L2]); st = 1.
        dd = _nrm(hd - el); th = 1 / sqrt(st); wr = hd - dd * .010
        P += [cap(g, sh, el, .072 * th, .062 * th, .04), cap(g, el, wr, .062 * th, .055 * th, .035), ell(g, hd + dd * .014, (.066, .066, .066), k=.030)]; out['手' + i] = hd + dd * .03
        G[g] = *sh, .17, .050, .012
    # 尾巴：粗短，根粗尖圆，微微往上弯
    up, sw, cu = p['tail']; q = B((0, .150, .165)); R = Rb @ Rz(-sw * .4) @ Rx(up); pts = [q]; rr = (.118, .112, .100, .083, .060); fl = p['floor']
    for i, L in enumerate((.080, .080, .075, .068)):
        q = pts[-1] + R @ np.array([0, L, -.030 + .016 * i])
        if fl is not None: q[2] = max(q[2], fl + rr[i + 1] + .004)
        pts.append(q); R = R @ Rz(-sw * .28) @ Rx(cu * .4 + 6)
    u = np.linspace(0, 4, 10); pt = np.array(pts); q3 = np.stack([_cr(pt[:, i], u) for i in range(3)], 1); r3 = _cr(np.array(rr), u)
    if fl is not None: q3[:, 2] = np.maximum(q3[:, 2], np.where(u > .8, fl + r3 + .004, -9))
    P += [ell(尾, a, (b,) * 3, kind=3) for a, b in zip(q3, r3)]; G[尾] = *pts[0], .25, .070, .020
    out.update(P=np.array(P, np.float64), G=G, H=(Rh, Dh, neck, n0), T=(Rt, hip - Rt @ hip), B=(Rb, hip - Rb @ hip), pose=p, mc=mc, mr=mr); return out
def _clear(g, s):
    """手掌不许插进肚子和腮帮子里：落在里面就推到外面"""
    for c, r in (((0, -.02, .262), (.330, .325, .262)), ((0, -.02, .690), (.385, .350, .235))):
        d = (g - c) / np.array(r); l = np.linalg.norm(d)
        if l < 1: g = np.asarray(c) + d / max(l, 1e-6) * r
    return g

def root_xf(p):
    """根变换：世界 = M·v + t"""
    sz = 1 - p['sq']; sx = 1 / sqrt(max(.2, sz)); S = np.diag([sx, sx, sz]) * p['scale']; R = Rz(p['yaw']) @ Rx(p['pitch']) @ Ry(p['roll']); pv = np.array([0, 0, p['piv'] * p['scale']]); return R @ S, np.asarray(p['pos'], float) + pv - R @ pv
def to_root(p, w): M, t = root_xf({**REST, **p}); return np.linalg.solve(M, np.asarray(w, float) - t)          # 世界坐标的一个点，在她身上是哪儿
def to_world(p, v): M, t = root_xf({**REST, **p}); return M @ np.asarray(v, float) + t

# ---------------- 贴在脸上的零件：全部顺着皮肤走，不会浮起来 ----------------
def _disc(m=8, n=36):
    V = [(0., 0.)] + [(r * cos(a), r * sin(a)) for r in np.sin(np.linspace(0, pi / 2, m + 1)[1:]) for a in np.arange(n) / n * 2 * pi]; F = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)]
    for i in range(m - 1):
        for j in range(n): a, b, c, d = 1 + i * n + j, 1 + i * n + (j + 1) % n, 1 + (i + 1) * n + (j + 1) % n, 1 + (i + 1) * n + j; F += [(a, d, c), (a, c, b)]
    return np.array(V), np.array(F, np.int32)
DISC = _disc()
def _vn(V, F):
    n = np.zeros_like(V); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for i in range(3): np.add.at(n, F[:, i], fn)
    return _nrm(n)
def _ico(n=3):
    t = (1 + 5 ** .5) / 2; V = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]; F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]; V = [np.array(v, float) / np.linalg.norm(v) for v in V]
    for _ in range(n):
        M = {}; G = []
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in M: m = V[a] + V[b]; V.append(m / np.linalg.norm(m)); M[k] = len(V) - 1
            return M[k]
        for a, b, c in F: x, y, z = mid(a, b), mid(b, c), mid(c, a); G += [(a, x, z), (b, y, x), (c, z, y), (x, y, z)]
        F = G
    return np.array(V), np.array(F, np.int32)
ICO = _ico(3)
def _tube(C, r, m=10):
    T = _nrm(np.gradient(C, axis=0)); u = _nrm(np.cross(T, [0, 1, .01])); w = np.cross(T, u); a = np.arange(m) / m * 2 * pi; n = len(C); r = np.broadcast_to(r, n)[:, None, None]; V = (C[:, None] + r * (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * w[:, None])).reshape(-1, 3); F = []
    for i in range(n - 1):
        for j in range(m): A, B_, D, E_ = i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j; F += [(A, B_, D), (A, D, E_)]
    V = np.vstack([V, C[:1], C[-1:]]); k = n * m
    for j in range(m): F += [(k, (j + 1) % m, j), (k + 1, (n - 1) * m + j, (n - 1) * m + (j + 1) % m)]
    return V, np.array(F, np.int32)

def meshes(pose, s=.0075):
    """→ {'皮': (v,f,n,attrs), '眼L','眼R','光L','光R','点L','点R','鼻','嘴'(,'舌')}，已经在世界坐标。
    皮的 attrs：mz 口鼻白、wv 肚皮白浪、mo 嘴里（正=是，边缘用着色器卡）"""
    b = build(pose); p, P, G = b['pose'], b['P'], b['G']; v, f, n = skin(P, G, s); M, t = root_xf(p); Mi = np.linalg.inv(M).T; out = {}
    R, D, nk, n0 = b['H']; dg = _gdist(v, P)
    # 口鼻白：头的坐标系里一块椭圆，只在前脸
    q = ((v - nk) @ R) / D + n0; ex, ez = q[:, 0] / .150, (q[:, 2] - .610) / .086; e = 1 - (np.abs(ex) ** 2.25 + np.abs(ez) ** 2.25) ** (1 / 2.25); mz = np.where((q[:, 1] < -.10) & (dg[:, 头] < dg[:, 躯] + .02), e * .1, -.1); lim = np.minimum(np.minimum(dg[:, 左手], dg[:, 右手]) - dg[:, 头], .1); mz = np.minimum(mz, lim * .5)
    mo = -np.linalg.norm((q - b['mc']) / b['mr'], axis=1) + 1.04 if p['open'] > .06 else np.full(len(v), -1.); mo = np.where(q[:, 1] < -.2, mo * .03, -.1)
    # 肚皮白浪：绕着肚子的一条波浪，正面最宽，过了侧腰收成一个尖
    Rb, o = b['B']; q = (v - o) @ Rb; th = np.arctan2(q[:, 0], -q[:, 1] - .01); a = np.abs(th) / 1.76; zc = .284 + .031 * np.sin(th * 3.05 + .55) + .012 * a ** 2; w = .038 * np.clip(1 - np.clip(a, 0, 1) ** 3.0, 0, 1) - .004 * (a > .98); wv = w - np.abs(q[:, 2] - zc)
    oth = np.min(np.delete(dg, 躯, 1), axis=1); wv = np.minimum(wv, (oth - dg[:, 躯]) * .7)                            # 手脚压在上面的地方不沾白，正好断在缝里
    out['皮'] = (v @ M.T + t, f, _nrm(n @ Mi.T), dict(mz=mz.astype(np.float32), wv=wv.astype(np.float32), mo=mo.astype(np.float32)))
    out.update(_face(b, M, t)); return out
def _face(b, M, t):
    p, P, G = b['pose'], b['P'][b['P'][:, 17] <= 头], b['G']; R, D, nk, n0 = b['H']; toH = lambda x: ((x - nk) @ R) / D + n0; fromH = lambda x: ((x - n0) * D) @ R.T + nk; out = {}
    def put(k, V, F, at=None): W = V @ M.T + t; out[k] = (W, F, _vn(W, F), at or {})
    # 眼：两颗黑豆，鼓在皮上。眼皮是把豆子从上（下）往里压
    dv, df = DISC; lid = 1 - (1 - p['lid']) * (1 - p['blink']); low = p['low'] * (1 - p['blink']); lx, lz = np.clip(p['look'], -1.4, 1.4); wd = 1 + .16 * p['wide']
    for s_, k in ((1, 'L'), (-1, 'R')):
        c0 = np.array([s_ * .136 + lx * .020, -.45, .716 + lz * .015]); c = _trace(fromH(c0[None]), R @ [0, 1., 0], P, G, .5)[0]; nn = R @ _nrm(np.array([s_ * .50 + lx * .06, -1, .10])); tz = _nrm(R[:, 2] - nn * (R[:, 2] @ nn)); tx = np.cross(-nn, tz); rx, rz = .0410 * wd * D[0], .0525 * wd * D[2]
        cu = np.sqrt(np.clip(1 - dv[:, 0] ** 2, 0, 1)); hi = cu * (1 - 2 * lid) + .20 * lid * (cu > .05) - s_ * dv[:, 0] * .30 * p['lid'] * (1 - p['blink']); lo = -cu * (1 - 2 * low) - .20 * low * (cu > .05); w = lo + (hi - lo) * (np.where(cu > 1e-3, dv[:, 1] / np.maximum(cu, 1e-3), 0) + 1) / 2; r2 = (dv ** 2).sum(1); bul = .0165 * np.sqrt(np.clip(1 - r2, 0, 1)) - .003 * (r2 > .999)
        def on(u, w_, h): O = c + np.outer(u * rx, tx) + np.outer(w_ * rz, tz) + nn * .06; return _trace(O, -nn, P, G, .14) + nn * h[:, None]
        put('眼' + k, on(dv[:, 0] * (1 - .06 * lid), w, bul), df, dict(ey=w.astype(np.float32)))
        op_ = np.clip(1 - 1.5 * max(lid, low), 0, 1)
        for nm, (cx, cz, r0) in (('光', (-.30 - lx * .10, .36 - .80 * lid, .245)), ('点', (.30 - lx * .10, -.40 + .5 * low, .105))):
            if op_ > .02: u, w_ = cx + dv[:, 0] * r0 * op_ * 1.05, cz + dv[:, 1] * r0 * op_ * .95; rr = u ** 2 + w_ ** 2; put(nm + k, on(u, w_, .0165 * np.sqrt(np.clip(1 - rr, 0, 1)) + .0012 * np.sqrt(np.clip(1 - r2, 0, 1)) + .0002), df)
    # 鼻：宽宽的倒三角，圆角，亮
    iv, jf = ICO; V = iv.copy(); zz = V[:, 2].copy(); V[:, 0] *= 1 - .30 * np.clip(-zz, 0, 1) ** 1.2; V[:, 2] = np.where(zz > 0, zz * .78, zz * 1.02); c = _trace(fromH(np.array([[0, -.5, .664]])), R @ [0, 1., 0], P, G, .5)[0]; c = toH(c[None])[0]; put('鼻', fromH(V * [.050, .030, .033] + c + [0, -.004, 0]), jf)
    # 嘴：ω 形一笔，嵌在口鼻上；smirk 让一边嘴角翘得更高
    m, sk = p['smile'], p['smirk']; u = np.linspace(-1, 1, 37); x = u * (.060 + .006 * m); dip = .014 + .012 * m; cor = (.012 * m + .012 * sk * u) * np.abs(u) ** 2.5; z = .606 - dip * np.abs(np.sin(pi * np.clip(np.abs(u) * 1.02, 0, 1))) ** .9 + cor
    O = np.stack([x, np.full(37, -.5), z], 1); C = _trace(fromH(O), R @ [0, 1., 0], P, G, .5)
    put('嘴', *_tube(C, .0056 * (1 - .35 * np.abs(u) ** 4)))
    if p['open'] > .12: k = p['open']; put('舌', fromH(iv * [.032 * (.5 + .5 * k), .036, .015 * k] + b['mc'] + [0, .052, -.017 * k]), jf)
    return out

# ---------------- 运动模糊用的速度 ----------------
@njit(parallel=True, fastmath=True, cache=True)
def _advect(V, A, B):
    """皮上每个点跟着离它最近的几块零件走到下一瞬间"""
    O = np.empty_like(V); n = A.shape[0]
    for i in prange(V.shape[0]):
        x, y, z = V[i, 0], V[i, 1], V[i, 2]; W = X = Y = Z = 0.; E = np.empty(n); m = 1e9
        for j in range(n): E[j] = _prim(x, y, z, A[j]); m = min(m, E[j])
        for j in range(n):
            w = np.exp(-(E[j] - m) / .02)
            if w < 1e-3: continue
            a, b = A[j], B[j]
            if a[0] == 1.:
                bx, by, bz = a[5] - a[2], a[6] - a[3], a[7] - a[4]; h = ((x - a[2]) * bx + (y - a[3]) * by + (z - a[4]) * bz) / (bx * bx + by * by + bz * bz + 1e-12); h = min(1., max(0., h)); nx = x + (1 - h) * (b[2] - a[2]) + h * (b[5] - a[5]); ny = y + (1 - h) * (b[3] - a[3]) + h * (b[6] - a[6]); nz = z + (1 - h) * (b[4] - a[4]) + h * (b[7] - a[7])
            else:
                px, py, pz = x - a[2], y - a[3], z - a[4]; u = (a[8] * px + a[9] * py + a[10] * pz) / a[5] * b[5]; v = (a[11] * px + a[12] * py + a[13] * pz) / a[6] * b[6]; q = (a[14] * px + a[15] * py + a[16] * pz) / a[7] * b[7]
                nx = b[2] + b[8] * u + b[11] * v + b[14] * q; ny = b[3] + b[9] * u + b[12] * v + b[15] * q; nz = b[4] + b[10] * u + b[13] * v + b[16] * q
            W += w; X += w * nx; Y += w * ny; Z += w * nz
        O[i, 0], O[i, 1], O[i, 2] = X / W, Y / W, Z / W
    return O
def velocity(p1, p2, M1, dt):
    """→ {零件名: 每个点的速度（米每秒）}。M1 是 meshes(p1) 的结果"""
    a, b = build(p1), build(p2); (Ma, ta), (Mb, tb) = root_xf(a['pose']), root_xf(b['pose']); A, B = (q['P'][q['P'][:, 0] != 2] for q in (a, b)); v = M1['皮'][0]; w = _advect((v - ta) @ np.linalg.inv(Ma).T, A, B) @ Mb.T + tb; out = {'皮': (w - v) / dt}; F = _face(b, Mb, tb)
    for k, q in M1.items():
        if k != '皮' and k in F and len(F[k][0]) == len(q[0]): out[k] = (F[k][0] - q[0]) / dt
    return out
