"""S4a 下河：330–366。对岸长焦侧拍，凳群从土坡上一把接一把冲进河里，逆光水花，后面岸上源源不断。"""
import numpy as np
import rt, kit
from shots.s4common import *

F0, FPS = 330, 24.
SPP = 8
PH = np.radians(-35.)
U, B = np.array([np.cos(PH), np.sin(PH)]), np.array([-np.sin(PH), np.cos(PH)])   # 前进方向、沿岸方向
CAM = np.array([3., -96., 5.6])
TOP = 1.85

# ---------- 岸坡 ----------
def edge(w):                                   # 岸线前后参差
    return .55 * noise2(w * .23 + 3, w * 0 + .5, 41, 3) + .18 * noise2(w * 1.1, w * 0 + 7.5, 42, 2)


def ground(s, w):
    s = s - edge(w)
    k = SM((s + 4.3) / 5.0)
    z = TOP * (1 - k) - .75 * SM((s + .2) / 1.6)
    n = noise2(s * .8, w * .8, 43, 4)
    steep = np.exp(-((s + 1.6) / 1.5) ** 2)
    trail = np.sin(w * 2 * np.pi / .84 + 2 * noise2(s * .3, w * .3, 44, 2))   # 踩出来的沟
    return z + n * (.05 + .16 * steep) + .035 * steep * trail + .35 * noise2(s * .03, w * .03, 45, 2) * SM(-(s + 6) / 20)


# ---------- 每把凳子的一生：跑、跃、砸进水里、扑腾着游 ----------
rng = np.random.default_rng(4001)
LANE, HEAD = .43, .43
lw = np.arange(-17, 46, LANE)
kk = np.arange(-25, 44)
W, K = [a.ravel() for a in np.meshgrid(lw, kk, indexing='ij')]
N = len(W)
lane = np.repeat(np.arange(len(lw)), len(kk))
lr = rng.random((len(lw), 4))
V = 4.3 + .7 * lr[lane, 0]
VS = 1.75 + .45 * lr[lane, 1]
TE = K * HEAD + lr[lane, 2] * HEAD + rng.uniform(-.10, .10, N)
W = W + rng.uniform(-.05, .05, N)
TJ = .36 + .20 * rng.random(N) ** 1.5             # 腾空时间
SE = .35 + .5 * rng.random(N) + edge(W)
SL = SE - V * TJ                                  # 起跳点
ZL = ground(SL, W)
PHA, FRQ = rng.random(N), 2.35 + .5 * rng.random(N)
YW = rng.normal(0, .15, N)
RL = rng.normal(0, 1, N)
COL, WEAR, DIRT = kit.colors(np.arange(N) + 9000)
SCL = np.where(rng.random(N) < .05, .62, rng.uniform(.95, 1.04, N))
AMP = rng.uniform(.8, 1.15, N)
SPR = Spray(4002)
KIC = Spray(4003, npat=32, fingers=7, per=7)
KEEP = rng.random(N) > np.where(TE < -.9, 1 - .80 * np.exp((TE + .9) / 2.6), .13)
VS = VS + rng.uniform(-.16, .16, N)


def state(t, m):
    te, w, v, vs, tj, sl, se, zl = (a[m] for a in (TE, W, V, VS, TJ, SL, SE, ZL))
    x = t - te
    n = len(te)
    ph = PHA[m] + FRQ[m] * t
    # 跑
    s_run = sl + v * (x + tj)
    zr = ground(s_run, w)
    e = .25
    slope = (ground(s_run + e, w) - ground(s_run - e, w)) / (2 * e)
    bob = .035 + .045 * np.sin(2 * np.pi * (ph - .02))
    p_run = -np.arctan(slope) * .85 + .11 * np.sin(2 * np.pi * (ph + .22))
    leg_run = gallop_legs(ph, .50)
    # 跃
    a = np.clip(x + tj, 0, None)
    vz = (-zl + .5 * G * tj ** 2) / tj
    zj = zl + vz * a - .5 * G * a * a
    u = np.clip(a / tj, 0, 1)
    p_jmp = -.16 + .50 * SM(u)
    leg_j = np.stack([.55 * np.sin(np.pi * np.clip(u * .8 + .1, 0, 1)) + .15, .42 * np.sin(np.pi * np.clip(u * .8 + .16, 0, 1)) + .15,
                      -.62 + .35 * u, -.50 + .30 * u], 1)
    # 水里
    y = np.clip(x, 0, None)
    s_w = se + vs * y + (v - vs) * .20 * (1 - np.exp(-y / .20))
    zf, vin = -.285, vz - G * tj
    om, dc = 6.8, .27
    A = (np.maximum(vin, -4.2) + (-zf) / dc) / om
    zw = zf + np.exp(-y / dc) * (-zf * np.cos(om * y) + A * np.sin(om * y)) + .018 * np.sin(2 * np.pi * (1.5 * y + PHA[m]))
    p_w = -.13 + np.exp(-y / .24) * (.47 * np.cos(5. * y)) + .05 * np.sin(2 * np.pi * (1.5 * y + PHA[m] + .3))
    pw = PHA[m][:, None] + 1.7 * y[:, None] + np.array([0, .5, .55, .05])[None]
    leg_w = .55 * np.sin(2 * np.pi * pw)
    r, j = x < -tj, (x >= -tj) & (x < 0)
    s = np.where(r | j, s_run, s_w)
    z = np.where(r, zr + bob, np.where(j, zj, zw))
    pit = np.where(r, p_run, np.where(j, p_jmp, p_w))
    q1 = SM((x + tj) / .10)[:, None]; q2 = SM(x / .16)[:, None]
    lg = leg_run * (1 - q1) + leg_j * q1
    lg = lg * (1 - q2) + leg_w * q2
    legs = np.zeros((n, 4, 3)); legs[..., 0] = lg * AMP[m][:, None]
    legs[..., 1] = .10 * q2
    legs[..., 2] = -.012 * np.sin(2 * np.pi * (ph[:, None] - GAIT)) * (x < -tj)[:, None]
    roll = RL[m] * (.03 + .10 * np.exp(-((x - .1) / .3) ** 2)) + .05 * np.sin(2 * np.pi * (ph * .5)) * r
    P = np.stack([U[0] * s + B[0] * w, U[1] * s + B[1] * w, z], 1)
    sc = SCL[m]; P[:, 2] = np.where(x > 0, z + (1 - sc) * .25, z)
    return pose(P, quat(PH + YW[m] * (1 + .8 * SM(x / .5)), pit, roll), legs), s, x


_st = {}


def bank(R):
    if 'pid' in _st: return _st['pid']
    a = np.r_[np.linspace(-150, -22, 60), np.arange(-21.5, -6, .28), np.arange(-6, 2.4, .07), 3., 5.]
    b = np.r_[np.linspace(-60, -16, 30), np.arange(-15.8, 18, .085), np.linspace(18.2, 45, 90), np.linspace(47, 160, 40)]
    s, w = np.meshgrid(a, b)
    V, Fc = grid_mesh(U[0] * s + B[0] * w, U[1] * s + B[1] * w, ground(s, w))
    _st['pid'] = R.mesh('S4a_bank', V, Fc, 2)
    _st['w'] = R.mesh('S4a_water', np.array([[-300, -120, 0], [300, -120, 0], [300, 200, 0], [-300, 200, 0]], np.float32),
                      np.array([[0, 1, 2], [0, 2, 3]], np.int32), 7)
    return _st['pid']


def cam_at(f):
    t = (f - F0) / FPS
    y, p = rt.shake(f, .045, 44)
    d = np.linalg.norm(CAM - np.array([0, 0, .8]))
    c = SM(t / 1.6)
    look = np.array([-.35 + .75 * c + y * d, 0, .86 - .10 * c + p * d])
    return CAM, look


def build(R, f):
    t = (f - F0) / FPS; t1 = t + .5 / FPS
    fr = rt.Frame(t)
    c0, l0 = cam_at(f); c1, l1 = cam_at(f + .5)
    foc = 95.5 + 3.5 * np.exp(-t / .18)
    fr.cam(c0, l0, 4.25, c1, l1, focus=foc, fstop=5.6, lens_mm=500)
    fr.sun((-.52, .72, .46), (5.6, 4.75, 3.6), .6)
    fr.sky((.20, .33, .55), (.78, .72, .60), (1.6, 1.25, .8), glow_pow=6, cloud=.25, amb=.8)
    fr.fog(.0011, 14., glow=.7)
    I = np.eye(3, 4, dtype=np.float32)[None]
    fr.add(bank(R), I, None, (1., .93, .84), dirt=.3); fr.add(_st['w'], I)

    # 只留画面里的
    x = t - TE
    s = np.where(x < 0, SL + V * (x + TJ), SE + VS * x + .5)
    px, py = U[0] * s + B[0] * W, U[1] * s + B[1] * W
    m = KEEP & (np.abs(px - l0[0]) < 4.6 + (py + 5) * .04) & (s > -75) & (s < 24) & (py > -17)
    idx = np.nonzero(m)[0]
    p0, sw, xx = state(t, idx); p1, _, _ = state(t1, idx)
    lod = np.where(np.abs(p0['pos'][:, 1]) < 9, 1, 2)
    for L in (1, 2):
        k = np.nonzero(lod == L)[0]
        if len(k): put(fr, R, take(p0, k), take(p1, k), L, idx[k])

    # 入水炸开的水花
    a = (xx > -.02) & (xx < 1.25)
    ii = idx[a]
    pe = np.stack([U[0] * SE[ii] + B[0] * W[ii], U[1] * SE[ii] + B[1] * W[ii], np.zeros(len(ii))], 1)
    vel = U[None] * (V[ii] * .42)[:, None]
    pw = np.clip(.80 + .75 * np.random.default_rng(4010).random(N)[ii] ** 1.6 + (TJ[ii] - .4) * 1.4, .7, 1.75)
    SPR.add(fr, R, pe, vel, xx[a], xx[a] + .5 / FPS, ii, pw, 1.5)
    SPR.add(fr, R, pe + np.r_[U * .12, 0], vel * 1.25, xx[a] - .04, xx[a] + .5 / FPS - .04, ii + 29, pw * .85, 1.25)
    # 第二下：后腿砸下来
    SPR.add(fr, R, pe - np.r_[U * .1, 0], vel * .8, xx[a] - .10, xx[a] + .5 / FPS - .10, ii + 17, pw * .7, 1.35, keep=.8)
    # 游着扑腾，一下一下带起小水花
    k = np.nonzero(xx > .3)[0]
    if len(k):
        cyc = (xx[k] + PHA[idx[k]]) * 1.7; ag = (cyc % 1) / 1.7
        q = p0['pos'][k].copy(); q[:, :2] += U * (.16 - VS[idx[k]][:, None] * ag[:, None]); q[:, 2] = 0
        KIC.add(fr, R, q, U[None] * 1.2 * np.ones((len(k), 1)), ag, ag + .5 / FPS, idx[k] + np.floor(cyc).astype(int) * 7, .50, .8)

    # 泡沫：入水处一片白，身后拖一道
    ext, res = (-7., -18., 7., 15.), .05
    G0 = np.random.default_rng(4011)
    wi = idx[xx > 0]; xw = xx[xx > 0]
    gx, gy, gw = [], [], []
    for j in range(16):
        ta = xw * j / 15.
        ss = SE[wi] + VS[wi] * ta + (V[wi] - VS[wi]) * .2 * (1 - np.exp(-ta / .2))
        o = G0.normal(0, 1, (N, 2))[wi] * (.05 + .10 * np.sqrt(np.maximum(xw - ta, 0)))[:, None]
        gx.append(U[0] * ss + B[0] * W[wi] + o[:, 0]); gy.append(U[1] * ss + B[1] * W[wi] + o[:, 1])
        gw.append(np.exp(-(xw - ta) / .9) * .5)
    for j in range(26):
        o = G0.normal(0, 1, (N, 2))[wi] * (.14 + .30 * np.sqrt(np.minimum(xw, 1.5)))[:, None]
        gx.append(U[0] * (SE[wi] + .2) + B[0] * W[wi] + o[:, 0]); gy.append(U[1] * (SE[wi] + .2) + B[1] * W[wi] + o[:, 1])
        gw.append(np.exp(-xw / 1.1) * .6)
    if len(wi):
        g = splat(ext, res, np.concatenate(gx), np.concatenate(gy), np.concatenate(gw))
        g = lace(1 - np.exp(-blur(g, 1.6) * 2.4), ext, res, t)
    else:
        g = np.zeros((660, 280))
    fr.water(np.clip(g, 0, 1).astype(np.float32), ext, amp=.05, scale=.9, flow=(.5, -.1))

    # 空气：岸上是扬起来的黄土，水边是水雾
    dx = (-14., -14., 14., 90.); r2 = .5
    yy, xg = np.mgrid[dx[1] + r2 / 2:dx[3]:r2, dx[0] + r2 / 2:dx[2]:r2]
    sg, wg = xg * U[0] + yy * U[1], xg * B[0] + yy * B[1]
    D = .50 * SM(-(sg + 4.5) / 6.) + .05 * SM(-(sg + 1.) / 3)
    y0 = idx[(xx > 0) & (xx < .8)]; xa = xx[(xx > 0) & (xx < .8)]
    mist = splat(dx, r2, U[0] * (SE[y0] + .6 * xa + .3) + B[0] * W[y0], U[1] * (SE[y0] + .6 * xa + .3) + B[1] * W[y0],
                 np.sin(np.pi * np.clip(xa / .8, 0, 1) ** .7) * .55)
    D = np.clip(D + blur(mist, .9), 0, 1)
    fr.dust(D.astype(np.float32), dx, h=2.1, color=(.90, .80, .66), noise=1.5, wind=(1.3, -.4), sigma=.085)
    fr.far(500)
    return fr


def put(fr, R, a, b, lod, ids):
    kit.place(fr, R, a, b, lod, COL[ids], WEAR[ids], DIRT[ids])


def post(f):
    return dict(exposure=.82, sat=1.0, warm=.02, contrast=1.10)
