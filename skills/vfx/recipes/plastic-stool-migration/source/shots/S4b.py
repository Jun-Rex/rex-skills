"""S4b 木板：366–420。贴近水面，三块旧木板漂着。399 帧中间那块翻身，408 帧两副铁腿合上，差一点夹住一把。"""
import numpy as np
import rt, kit, props
from shots.s4common import *

F0, FPS = 366, 24.
SPP = 8
CAM = np.array([.6, -27., 3.0])
FLIP, SNAP, KICK = 399., 408., 402.6

rng = np.random.default_rng(4101)
SPR = Spray(4102, fingers=30, per=22)
KIC = Spray(4103, npat=32, fingers=7, per=7)


# ---------- 水面起伏 ----------
def ring(x, y, f):
    """翻身炸出来的一圈浪，和落水、合腿的两圈小浪。"""
    z = 0.
    for cx, cy, f0, A in ((.35, .30, 400., .060), (.62, -.85, 415., .038), (.35, .58, 408., .030)):
        t = (f - f0) / FPS
        if t <= 0: continue
        d = np.hypot(x - cx, y - cy); front = .25 + 1.9 * t
        w = np.exp(-((d - front * .72) / (.22 + .55 * t)) ** 2)
        z = z + A * np.exp(-t / .9) * w * np.cos(9.5 * (d - front * .8)) * SM(t / .08)
    return z


def board(k, f):
    """→ table 状态。k 0 左前、1 正中（会翻）、2 右后。"""
    t = f / FPS
    x, y, yw, s = ((-1.08, -.95, .16, 1.3), (.33, .05, -.07, 2.9), (1.22, 2.55, -.38, 4.4))[k]
    x += .05 * (f - F0) / FPS
    z = .036 + .009 * np.sin(1.9 * t + s) + ring(np.array(x), np.array(y), f) * (k != 1)
    e = .05
    rx = .055 * (1 - (th_at(f) / np.pi if k == 1 else 0)) + .020 * np.sin(1.6 * t + s * 2) + (0 if k == 1 else float(ring(np.array(x), np.array(y + e), f) - ring(np.array(x), np.array(y - e), f)) / (2 * e) * .8)
    ry = .016 * np.sin(1.3 * t + s * 3) + .012
    la = lb = 0.
    if k == 1:
        th = th_at(f)
        rx -= th
        u = th / np.pi
        z += .14 * np.sin(np.pi * u) - .012 * u
        y += .53 * SM(u)
        op = SM((f - 400.0) / 3.8)
        c = np.clip((f - 405.6) / (SNAP - 405.6), 0, 1)
        op = op * (1 - c ** 1.8)
        a = max(f - SNAP, 0) / FPS
        op += .10 * np.exp(-a / .06) * np.abs(np.sin(a * 42)) * (f > SNAP)
        la, lb = 1.72 * op, 1.66 * op + .03 * (f > SNAP)
        jolt = np.exp(-a / .10) * np.sin(a * 40) * (f > SNAP)
        z += .025 * jolt
        k2 = SM((f - 410.5) / 15.)                       # 慢慢沉下去半截
        z -= .085 * k2
        ry += .22 * k2 + .03 * jolt
        rx += .05 * k2
    M = props._mul(props._T(x, y, z), props._R('z', yw), props._R('x', rx), props._R('y', ry))
    return dict(M=props._mul(M, np.diag([1.12, 1.12, 1.12, 1.])[:3]), legA=float(la), legB=float(lb))


def strips(k):
    """晒黑、泡旧的板面：一条条深浅不一的木纹，盖在胶合板正面。返回局部矩阵和颜色。"""
    g = np.random.default_rng(4120 + k); M, C = [], []
    n = 46; w = 2 * props.TD / n; base = np.array([(.115, .088, .062), (.105, .078, .054), (.135, .108, .080)][k])
    for j in range(n):
        cut = np.sort(np.r_[-props.TW + .002, g.uniform(-.4, .4, 3), props.TW - .002]); tone = g.uniform(.6, 1.35)
        y = -props.TD + (j + .5) * w
        for a, b in zip(cut[:-1], cut[1:]):
            m = np.zeros((3, 4)); m[0, 0] = (b - a) / 2; m[1, 1] = w * g.uniform(.44, .5); m[2, 2] = 1; m[:, 3] = ((a + b) / 2, y, .0011); M.append(m)
            edge = 1 + .5 * (abs(y) > props.TD - .03)
            C.append(base * tone * g.uniform(.8, 1.2) * edge)
    return np.array(M), np.array(C)


def table(fr, R, k, f):
    """木板面随快门走；铁腿管子细、甩得快，快门收短一点，合上那一下才看得见。"""
    col = ((.15, .10, .060), (.125, .088, .055), (.17, .12, .078))[k]
    a, z, zs = props.table_mats(board(k, f)), props.table_mats(board(k, f + .5)), props.table_mats(board(k, f + .16))
    pid = (props._p(R, 'table_top', props._board), props._p(R, 'table_legA', props._leg(props.TD - .040)), props._p(R, 'table_legB', props._leg(props.TD - .068)))
    q = R.mesh('S4b_strip', np.array([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]], np.float32), np.array([[0, 1, 2], [0, 2, 3]], np.int32), 8)
    m, c = strips(k); fr.add(q, rt.mul(a[0], m), rt.mul(z[0], m), c.astype(np.float32), wear=.2, dirt=.4, seed=k)
    fat = np.diag([1., 1., 2.0, 1.])[:3]
    for i in range(3):
        A, B1 = (a[0], z[0]) if i == 0 else (props._mul(a[i], fat), props._mul(zs[i], fat))
        fr.add(pid[i], A[None].astype(np.float32), B1[None].astype(np.float32), color=col if i == 0 else (.10, .062, .042), wear=.8 if i == 0 else .5, dirt=.8, seed=11 + k * 7)


def th_at(f):
    u = np.clip((np.asarray(f, float) - FLIP) / 5.6, 0, 1)
    v = u ** 1.5; v = v * v * (3 - 2 * v) * .35 + v * .65
    over = np.clip((np.asarray(f, float) - FLIP - 5.6) / 24, 0, None)
    return np.pi * v + .10 * np.sin(over * 22) * np.exp(-over / .12) * (over > 0)


# ---------- 凳子 ----------
#        y     x(366)  速度  相位  大小
SW = np.array([[1.50, .95, .92, .10, 1.0], [1.62, -2.35, .95, .55, 1.0], [3.35, -1.75, 1.0, .32, 1.0], [4.5, -.35, 1.05, .8, 1.0],
               [5.6, -2.9, 1.1, .2, 1.0], [-2.75, -2.55, .95, .67, 1.0], [6.6, .9, 1.0, .45, 1.0], [7.4, -1.3, 1.05, .05, 1.0]])
r0 = np.random.default_rng(4104)
nb = 150
BY = 9 + 17 * r0.random(nb); BX = -9 + 14 * r0.random(nb); BV = 1.0 + .5 * r0.random(nb)
SW = np.concatenate([SW, np.stack([BY, BX, BV, r0.random(nb), np.ones(nb)], 1)])
NS = len(SW)
COL = colors(NS + 1, np.random.default_rng(4105)); COL[NS] = (.62, .022, .014)
WEAR = r0.uniform(.2, .7, NS + 1).astype(np.float32); DIRT = r0.uniform(.1, .5, NS + 1).astype(np.float32); WEAR[NS] = .45; DIRT[NS] = .2
LAND = KICK + 12.3
VH = np.array([.62, -2.95, 2.52])


def swim_legs(ph, amp=.55):
    return amp * np.sin(2 * np.pi * (np.atleast_1d(ph)[:, None] + np.array([0, .5, .55, .05])))


def swimmers(f):
    t = (f - F0) / FPS; y, x, v, ph, _ = SW.T
    a = np.maximum((f - 400.5) / FPS - .02 * np.abs(y), 0) * (y < 9)            # 吓一跳，往外躲、加速
    fear = SM(a / .35)
    q = ph + 1.35 * t + .9 * a
    X = x + v * t + 1.1 * a ** 2 / (a + .25) + .012 * np.sin(2 * np.pi * q)
    dy = np.where(y > 0, 1., -1.) * .55 * a ** 2 / (a + .3)
    bob = .016 * np.sin(2 * np.pi * (q + .1)) + .012 * np.sin(2 * np.pi * (.6 * t + ph * 7))
    Z = -.295 + bob + ring(X, y + dy, f) * .8 + .05 * np.exp(-a / .25) * np.sin(np.minimum(a * 12, np.pi)) * (a > 0)
    pit = -.12 + .055 * np.sin(2 * np.pi * (q + .35)) - .10 * fear
    yaw = -.10 + .10 * np.sin(ph * 40) + np.where(y > 0, 1., -1.) * .45 * fear
    rol = .06 * np.sin(2 * np.pi * (q * .5 + ph))
    lg = np.zeros((NS, 4, 3)); lg[..., 0] = swim_legs(q, .55); lg[..., 1] = .08
    return pose(np.stack([X, y + dy, Z], 1), quat(yaw, pit, rol), lg), q


def hero(f):
    """差一点被夹住的那把。"""
    t = (f - F0) / FPS; q = .3 + 1.35 * t
    x0, y0 = .33, .66
    if f < KICK:
        d = (KICK - f) / FPS
        x = x0 - .86 * d; up = SM((f - 400.6) / (KICK - 400.6))
        z = -.295 + .016 * np.sin(2 * np.pi * q) + .27 * up
        p = np.array([x, y0 + .02 * np.sin(q * 3), z]); pit = -.12 + .055 * np.sin(2 * np.pi * (q + .35)) - .28 * up
        yaw, rol = -.04, .05 * np.sin(np.pi * q) - .22 * up
        l = swim_legs(q)[0] * (1 - up) + np.array([-.35, -.25, .45, .5]) * up; sp = .08 + .1 * up
    else:
        a = (f - KICK) / FPS; tl = (LAND - KICK) / FPS; b = min(a, tl); u = b / tl
        p = np.array([x0 + VH[0] * b, y0 + VH[1] * b, -.025 + VH[2] * b - 4.9 * b * b])
        yaw = -.04 - 1.05 * SM(u * 1.25); pit = -.40 + .95 * SM(u) ; rol = -.22 + .62 * np.sin(np.pi * u) + .1 * u
        kick = np.exp(-a / .10)
        l = np.array([.45, .62, -.75, -.60]) * (1 - kick) * (1 - .35 * u) + np.array([-.35, -.25, .45, .5]) * kick
        l = l + .22 * np.sin(2 * np.pi * (5.5 * a + np.array([0, .4, .2, .7])))
        sp = .18 + .16 * np.sin(np.pi * u)
        if a > tl:
            y = a - tl; dc, om, zf, vin = .27, 6.8, -.285, -2.6
            A = (vin + (-zf) / dc) / om
            z = zf + np.exp(-y / dc) * (-zf * np.cos(om * y) + A * np.sin(om * y))
            h = 1.5 * y + (np.hypot(*VH[:2]) - 1.5) * .15 * (1 - np.exp(-y / .15))
            p = np.array([p[0] + np.cos(yaw) * h, p[1] + np.sin(yaw) * h * .6, z]); yaw = yaw + .5 * SM(y / .5)
            pit = -.13 + np.exp(-y / .2) * .68; rol = .1 * np.exp(-y / .2) * np.cos(6 * y)
            m = SM(y / .15); l = l * (1 - m) + swim_legs(q + 1.2 * y, .7)[0] * m
    lg = np.zeros((1, 4, 3)); lg[0, :, 0] = l; lg[0, :, 1] = sp
    return pose(p, quat(yaw, pit, rol), lg)


# ---------- 翻身时板边甩起来的水 ----------
_e = np.random.default_rng(4106)
NE = 3800
EF = FLIP + 6.2 * _e.random(NE) ** .9; EX = _e.uniform(-.46, .46, NE); ES = np.where(_e.random(NE) < .72, -.30, .30) * _e.uniform(.72, 1.06, NE)
EN = _e.normal(0, 1, (NE, 3)); ER = np.clip(_e.lognormal(np.log(.0036), .5, NE), .0013, .011); EK = _e.gamma(4, .25, NE); EU = _e.random(NE)


def edge_pt(f, x, s):
    th = th_at(f); u = th / np.pi
    y = .05 + .53 * SM(u) + s * np.cos(th); z = .024 + .14 * np.sin(np.pi * u) - s * np.sin(th)
    return np.stack([.36 + x, y, z], -1)


def flung(fr, R, f):
    a0, a1 = (f - EF) / FPS, (f + .5 - EF) / FPS
    P = edge_pt(EF, EX, ES); Vv = (edge_pt(EF + .4, EX, ES) - edge_pt(EF - .4, EX, ES)) / (.8 / FPS)
    under = P[:, 2] < 0
    Vv = Vv * (.35 + .5 * EK)[:, None] + EN * np.array([.55, .48, .75]) + np.array([0, -.25, .35])
    Vv[:, 2] = np.where(under, np.abs(Vv[:, 2]) * .8 + 1.3 * EK, Vv[:, 2])
    P[:, 2] = np.maximum(P[:, 2], 0)
    at = lambda a: P + Vv * a[:, None] - np.array([0, 0, 4.9]) * (a ** 2)[:, None]
    A, Bb = at(np.maximum(a0, 0)), at(np.maximum(a1, 0))
    m = (a1 > 0) & (A[:, 2] > -.02)
    drops(fr, R, A[m], Bb[m], ER[m], EU[m])


# 翻完以后，板沿和铁腿往下滴水
ND = 1500
DF = 402 + 18 * _e.random(ND) ** 1.6; DX = _e.uniform(-.44, .44, ND); DL = _e.random(ND); DS = _e.integers(0, 4, ND); DR = np.clip(_e.lognormal(np.log(.0038), .35, ND), .002, .008)


def drips(fr, R, f):
    m = (f + .5 > DF) & (f < DF + 11)
    if not m.any(): return
    P = np.zeros((m.sum(), 3)); V = np.zeros_like(P)
    for j, i in enumerate(np.nonzero(m)[0]):
        def pt(ff):
            A = props.table_mats(board(1, ff))
            if DS[i] < 2: L = A[1 + DS[i]]; return L[:, :3] @ np.array([-.69 * DL[i], (.24 if DX[i] > 0 else -.24), 0]) + L[:, 3]
            return A[0][:, :3] @ np.array([DX[i], .3 if DS[i] == 2 else -.3, 0]) + A[0][:, 3]
        P[j] = pt(DF[i]); V[j] = (pt(DF[i]) - pt(DF[i] - .5)) / (.5 / FPS) * .55
    V = np.clip(V, -5, 5)
    a0, a1 = np.maximum(f - DF[m], 0) / FPS, (f + .5 - DF[m]) / FPS
    at = lambda a: P + V * a[:, None] - np.array([0, 0, 4.9]) * (a ** 2)[:, None]
    A, Bb = at(a0), at(np.maximum(a1, 0)); k = A[:, 2] > -.02
    drops(fr, R, A[k], Bb[k], DR[m][k])


BURST = [  # 帧, x, y, 带着走的速度, 大小, 粗细
    (399.2, .05, -.22, 0, -.5, .75, 1.), (399.6, .60, -.24, .1, -.5, .85, 1.), (400.2, .33, .42, 0, .3, .95, 1.), (401.6, -.02, .50, -.4, .2, .9, 1.),
    (402.0, .72, .52, .5, .2, .9, 1.), (404.2, .33, .92, 0, .9, .85, 1.0), (404.6, -.05, .90, -.5, .7, .7, 1.),
    (404.6, .75, .90, .5, .7, .7, 1.), (KICK + .3, .40, .40, .5, -1.7, .72, .9),
    (SNAP, .33, .58, 0, -.3, .95, .9), (SNAP + .2, .10, .56, -.5, 0, .75, .9), (SNAP + .2, .56, .56, .5, 0, .75, .9),
    (LAND - .2, .60, -.80, .3, -.9, 1.25, 1.5), (LAND + .2, .70, -.90, .7, -.5, 1.05, 1.4), (LAND + 1.4, .74, -.98, .4, -.5, .9, 1.2)]


# ---------- 静态 ----------
_st = {}


def static(R):
    if _st: return _st
    x = np.r_[np.linspace(-60, -9, 30), np.arange(-8.8, 9, .22), np.linspace(9.2, 60, 30)]
    y = np.r_[np.arange(24, 34, .22), np.linspace(34.5, 70, 40), 120, 200]
    xg, yg = np.meshgrid(x, y)
    e = 27.4 + .10 * xg + .8 * noise2(xg * .25 + 9, xg * 0 + 1.5, 46, 3)
    z = -.5 + 2.75 * SM((yg - e + .8) / 4.6) + .16 * noise2(xg * .9, yg * .9, 47, 4) + .5 * noise2(xg * .05, yg * .05, 48, 2) * SM((yg - 33) / 12)
    V, Fc = grid_mesh(xg, yg, z)
    _st['bank'] = R.mesh('S4b_bank', V, Fc, 2)
    hr = np.random.default_rng(4107); n = 420
    _st['h'] = (hr.uniform(-9, 9, n), hr.uniform(27.5, 48, n), hr.random(n), hr.integers(0, 1 << 30, n))
    return _st


def bank_z(x, y):
    e = 27.4 + .10 * x + .8 * noise2(x * .25 + 9, x * 0 + 1.5, 46, 3)
    return -.5 + 2.75 * SM((y - e + .8) / 4.6) + .16 * noise2(x * .9, y * .9, 47, 4) + .5 * noise2(x * .05, y * .05, 48, 2) * SM((y - 33) / 12)


GX = np.r_[-200, -60, -20, np.linspace(-9, -3.1, 24), np.arange(-3, 3.4, .045), np.linspace(3.5, 9, 24), 20, 60, 200]
GY = np.r_[-60, -20, np.linspace(-14, -4, 24), np.arange(-3.9, 5, .055), np.linspace(5.1, 14, 40), np.linspace(15, 40, 26), 90]


def cam_at(f):
    y, p = rt.shake(f, .055, 47)
    a = max(f - FLIP - 2.5, 0) / FPS                         # 摄影师被吓一跳，机器跟着一抖，再稳住
    j = np.exp(-a / .16) * np.sin(a * 26) * (a > 0)
    k = SM((f - 403) / 11.)
    look = np.array([.14 + .10 * k + 27 * y + .035 * j, 0, .22 + .02 * k + 27 * p + .05 * j])
    return CAM, look


def build(R, f):
    t = (f - F0) / FPS
    fr = rt.Frame(t); st = static(R)
    c0, l0 = cam_at(f); c1, l1 = cam_at(f + .5)
    foc = 27.1 - 1.3 * np.exp(-t / .22) - .7 * SM((f - 409) / 7)
    fr.cam(c0, l0, 6.9, c1, l1, focus=foc, fstop=6.3, lens_mm=600)
    fr.sun((.34, .74, .50), (5.0, 4.3, 3.35), .6)
    fr.sky((.20, .33, .55), (.80, .74, .62), (1.5, 1.2, .8), glow_pow=6, cloud=.25, amb=1.0)
    fr.fog(.0016, 10., glow=.7)
    I = np.eye(3, 4, dtype=np.float32)[None]
    fr.add(st['bank'], I, None, (1., .93, .84), dirt=.3)
    xg, yg = np.meshgrid(GX, GY)
    V0, Fw = grid_mesh(xg, yg, ring(xg, yg, f) + 0 * xg); V1, _ = grid_mesh(xg, yg, ring(xg, yg, f + .5) + 0 * xg)
    fr.mesh(V0, V1, Fw, 7, (1, 1, 1))

    for k in range(3):
        table(fr, R, k, f)

    a, qa = swimmers(f); b, _ = swimmers(f + .5)
    for L, m in ((0, np.arange(NS) < 6), (1, (np.arange(NS) >= 6) & (np.arange(NS) < 8)), (2, np.arange(NS) >= 8)):
        i = np.nonzero(m)[0]; kit.place(fr, R, take(a, i), take(b, i), L, COL[i], WEAR[i], DIRT[i], seed=i)
    h0, h1 = hero(f), hero(f + .5)
    kit.place(fr, R, h0, h1, 0, COL[NS:], WEAR[NS:], DIRT[NS:], seed=77)

    # 远岸上还在往下冲的
    hx, hy, hp, hs = st['h']; v = 3.6 + 1.2 * hp
    d = np.array([.80, -.60]); L = 16.
    s = (hp * L + v * t) % L
    px, py = hx + d[0] * (s - L / 2), hy + d[1] * (s - L / 2)
    m = py > 27.0 + .1 * px
    kit.herd(fr, R, np.stack([px, py, bank_z(px, py)], 1)[m], np.full(m.sum(), np.arctan2(d[1], d[0])), t, v[m], hs[m], c0, look=l0, fov=6.9)

    # 水花
    if f > FLIP - 1: flung(fr, R, f)
    if f > 401.5: drips(fr, R, f)
    for j, (ff, x, y, vx, vy, pw, rs) in enumerate(BURST):
        ag = (f - ff) / FPS
        if -.02 < ag < 1.1:
            SPR.add(fr, R, np.array([[x, y, 0.]]), np.array([[vx, vy]]), [ag], [ag + .5 / FPS], np.array([j * 5 + 3]), pw, rs)
            SPR.add(fr, R, np.array([[x, y, 0.]]), np.array([[vx, vy]]), [ag - .03], [ag - .03 + .5 / FPS], np.array([j * 5 + 21]), pw * .7, rs * .7)
    n8 = np.arange(NS); near = a['pos'][:, 1] < 14
    k = n8[near]; cyc = qa[k] * 2; ag = (cyc % 1) / 2.7
    p = a['pos'][k].copy(); p[:, 0] += .15 - SW[k, 2] * ag; p[:, 2] = 0
    KIC.add(fr, R, p, np.tile([[.7, 0.]], (len(k), 1)), ag, ag + .5 / FPS, k * 3 + np.floor(cyc).astype(int) * 7, .30, .62)

    # 泡沫
    ext, res = (-5., -6., 5., 15.), .03
    g0 = np.random.default_rng(4108); X, Y, Wt = [], [], []
    H = np.r_[a['pos'][:, :2], h0['pos'][:, :2]]; sp = np.r_[SW[:, 2], .86]
    for j in range(60):                                        # 每把身后拖一道人字浪
        u = (j % 30) / 30.; sg = 1 if j < 30 else -1
        n = g0.normal(0, 1, (NS + 1, 2)) * (.018 + .05 * u)
        X.append(H[:, 0] + .13 - 1.5 * u + n[:, 0]); Y.append(H[:, 1] + sg * (.16 + .34 * u) * (1 if j % 3 else .35) + n[:, 1]); Wt.append(np.full(NS + 1, .75 * (1 - u) ** 1.6))
    if f >= KICK: X = [np.where(np.arange(NS + 1) == NS, 99, q) for q in X]
    for kb in range(3):                                        # 木板边上一圈细沫
        if kb == 1 and f > FLIP: continue
        M = board(kb, f)['M']; u = g0.random(260); sd = g0.integers(0, 4, 260); q = g0.normal(0, .010, (260, 2))
        lx = np.where(sd < 2, (u * 2 - 1) * .46, np.where(sd == 2, .46, -.46)); ly = np.where(sd < 2, np.where(sd == 0, .31, -.31), (u * 2 - 1) * .31)
        X.append(M[0, 0] * lx + M[0, 1] * ly + M[0, 3] + q[:, 0]); Y.append(M[1, 0] * lx + M[1, 1] * ly + M[1, 3] + q[:, 1]); Wt.append(np.full(260, .16))
    for (ff, x, y, vx, vy, pw, rs) in BURST:
        ag = (f - ff) / FPS
        if ag <= 0: continue
        n = 1300; an = g0.random(n) * 2 * np.pi; rr = np.sqrt(g0.random(n)) * (.16 + .55 * pw * (1 - np.exp(-ag / .35)))
        X.append(x + rr * np.cos(an) * 1.15 + vx * .1); Y.append(y + rr * np.sin(an) + vy * .12); Wt.append(np.full(n, .19 * np.exp(-ag / .9)))
    g = splat(ext, res, np.concatenate(X), np.concatenate(Y), np.concatenate(Wt))
    g = lace(1 - np.exp(-blur(g, 1.3) * 2.4), ext, res, t)
    fr.water(np.clip(g, 0, 1).astype(np.float32), ext, amp=.020, scale=.8, flow=(.35, -.08))

    # 水雾 + 远岸的土
    dx, r2 = (-14., -6., 14., 56.), .25
    ny, nx = int((dx[3] - dx[1]) / r2), int((dx[2] - dx[0]) / r2)
    yy = dx[1] + (np.arange(ny) + .5)[:, None] * r2
    D = np.broadcast_to(.75 * SM((yy - 25) / 6), (ny, nx)).copy()
    xx = dx[0] + (np.arange(nx) + .5)[None] * r2
    for (ff, x, y, vx, vy, pw, rs) in BURST:
        ag = (f - ff) / FPS
        if 0 < ag < 1.2:
            D = D + .07 * pw * np.sin(np.pi * min(ag / 1.2, 1) ** .6) * np.exp(-((xx - x - vx * ag) ** 2 + (yy - y - vy * ag - .1) ** 2) / (.35 + .7 * ag) ** 2)
    fr.dust(np.clip(D, 0, 1).astype(np.float32), dx, h=.5, color=(.92, .87, .78), noise=.8, wind=(.5, 0), sigma=.16)
    fr.far(300)
    return fr


def post(f):
    return dict(exposure=.92, sat=1.0, warm=.02, contrast=1.08)
