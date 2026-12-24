"""S4a / S4b 共用：凳子姿势拼装、水珠、水面泡沫。只由帧号和固定种子决定。"""
import numpy as np
import rt

G = 9.8
SM = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


def quat(yaw, pitch=0., roll=0.):
    """yaw 绕 Z，pitch 正 = 低头，roll 绕前进轴。返回 (N,4) wxyz。q = Rz * Ry * Rx"""
    yaw, pitch, roll = np.broadcast_arrays(np.atleast_1d(np.asarray(yaw, float)), pitch, roll)
    cy, sy = np.cos(yaw / 2), np.sin(yaw / 2)
    cp, sp = np.cos(pitch / 2), np.sin(pitch / 2)
    cr, sr = np.cos(roll / 2), np.sin(roll / 2)
    return np.stack([cy * cp * cr + sy * sp * sr, cy * cp * sr - sy * sp * cr,
                     cy * sp * cr + sy * cp * sr, sy * cp * cr - cy * sp * sr], -1)


def qmat(q):
    w, x, y, z = np.moveaxis(np.asarray(q, float), -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], -1),
                     np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], -1),
                     np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1)], -2)


def pose(pos, q, legs):
    return dict(pos=np.asarray(pos, float).reshape(-1, 3), q=np.asarray(q, float).reshape(-1, 4),
                legs=np.asarray(legs, float).reshape(-1, 4, 3))


def take(p, m):
    return dict(pos=p['pos'][m], q=p['q'][m], legs=p['legs'][m])


GAIT = np.array([.50, .60, .0, .11])          # 奔跑四蹄落地先后 FL FR BL BR


def gallop_legs(ph, amp=.52, duty=.26):
    """ph (N,) 周期数。支撑相脚往后匀速蹬，腾空相划回来。返回 (N,4) 前后摆角。"""
    x = (ph[:, None] - GAIT[None]) % 1.
    st = x < duty
    sw = (x - duty) / (1 - duty)
    return np.where(st, amp * (1 - 2 * x / duty), amp * (-1 + 2 * SM(sw)) + .10 * np.sin(sw * np.pi) * (sw > 0))


def colors(n, rng):
    """新旧深浅各不相同的红，少数晒褪色。"""
    k = rng.random(n)
    base = np.array([.60, .024, .016])[None] * (.72 + .5 * rng.random((n, 1)))
    fade = np.where(k > .8, (k - .8) * 2.2, 0)[:, None]
    c = base * (1 - fade) + np.array([.66, .17, .11])[None] * fade
    dark = (k < .14)[:, None]
    return np.where(dark, base * .62, c).astype(np.float32)


_drop = {}


def drop_pid(R):
    """水珠原型：细分一次的八面体，半径 1。"""
    V = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
    F = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]])
    vs, fs, mid = [tuple(v) for v in V], [], {}
    def m(a, b):
        k = (min(a, b), max(a, b))
        if k not in mid:
            p = np.array(vs[a]) + np.array(vs[b]); vs.append(tuple(p / np.linalg.norm(p))); mid[k] = len(vs) - 1
        return mid[k]
    for a, b, c in F:
        x, y, z = m(a, b), m(b, c), m(c, a)
        fs += [[a, x, z], [x, b, y], [z, y, c], [x, y, z]]
    V = np.array(vs, np.float32)
    return R.mesh('S4_drop', V, np.array(fs, np.int32), 10, V)


class Spray:
    """水花图样：一炸出来是一圈水舌，每条水舌串着十几颗大小不一的水珠，散开、落回水里。"""
    def __init__(s, seed, npat=48, fingers=26, per=19):
        r = np.random.default_rng(seed); K = fingers * per
        s.K, s.n = K, npat
        al = r.random((npat, fingers, 1)) * 2 * np.pi
        lean = r.beta(1.6, 1.5, (npat, fingers, 1))                 # 0 平着炸开，1 竖着冲天
        pw = r.gamma(5, .2, (npat, fingers, 1))
        along = np.sort(r.random((npat, fingers, per)), -1) * .75 + .35
        sp = pw * along
        s.az = (al + r.normal(0, .10, (npat, fingers, per))).reshape(npat, K)
        s.vr = ((2.3 - 1.7 * lean) * sp + r.normal(0, .10, (npat, fingers, per))).reshape(npat, K)
        s.vz = ((1.5 + 2.7 * lean) * sp + r.normal(0, .12, (npat, fingers, per))).reshape(npat, K)
        s.dl = (r.random((npat, fingers, 1)) * .09 + r.random((npat, fingers, per)) * .02).reshape(npat, K)
        s.r = np.clip(r.lognormal(np.log(.0036), .52, (npat, K)), .0013, .0125)
        s.r0 = r.random((npat, K)) * .10 + .12

    def add(s, fr, R, p, vel, age0, age1, pid, power=1., rs=1., keep=1.):
        """p (N,3) 入水点，vel (N,2) 水花被带着往前走的速度，age 入水后多久（秒），power 每朵大小。"""
        N = len(p)
        if N == 0: return 0
        power = np.broadcast_to(np.asarray(power, float), (N,))[:, None]
        k = np.arange(N) if pid is None else np.asarray(pid)
        i = k % s.n; rot = (k * 2.399963)[:, None]
        n = int(s.K * keep)
        az, vr, vz, dl, r, r0 = (a[i][:, :n] for a in (s.az, s.vr, s.vz, s.dl, s.r, s.r0))
        c, sn = np.cos(az + rot), np.sin(az + rot)
        def at(age):
            a = np.maximum(age[:, None] - dl, 0)
            h = (1 - np.exp(-1.3 * a)) / 1.3
            x = p[:, None, 0] + c * (r0 + vr * power * h) + vel[:, None, 0] * h
            y = p[:, None, 1] + sn * (r0 + vr * power * h) + vel[:, None, 1] * h
            z = p[:, None, 2] + vz * power * a - .5 * G * a * a
            return np.stack([x, y, z], -1), a
        P0, a0 = at(np.asarray(age0, float)); P1, a1 = at(np.asarray(age1, float))
        m = (a1 > 0) & (P0[..., 2] > -.02) & (P1[..., 2] > -.05)
        P0, P1 = P0[m], P1[m]
        rad = (r * rs * np.minimum(1, .55 + a1 * 6))[m]
        drops(fr, R, P0, P1, rad, ((r0 - .12) * 10)[m])
        return len(P0)


def drops(fr, R, P0, P1, rad, u=None):
    """水珠顺着飞的方向拉长，长短不一。u 每颗自己的随机数 0..1。"""
    n = len(P0)
    if n == 0: return
    u = np.full(n, .35) if u is None else np.asarray(u, float)
    d = P1 - P0; sp = np.linalg.norm(d, axis=1, keepdims=True); d = d / np.maximum(sp, 1e-6)
    k = 1 + (.15 + 2.1 * u ** 2.2) * np.minimum(1, sp[:, 0] / .03)
    q = k ** -.45
    L = d[:, :, None] * d[:, None, :]
    M0 = np.zeros((n, 3, 4), np.float32)
    M0[:, :, :3] = (rad * q)[:, None, None] * np.eye(3)[None] + (rad * (k - q))[:, None, None] * L
    M1 = M0.copy(); M0[:, :, 3], M1[:, :, 3] = P0, P1
    fr.add(drop_pid(R), M0, M1, (.93, .95, .96))


def blur(g, s):
    """可分离高斯，格子为单位。"""
    r = max(1, int(3 * s)); k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); k /= k.sum()
    g = np.apply_along_axis(np.convolve, 0, g, k, 'same') if min(g.shape) > 2 * r else g
    return np.apply_along_axis(np.convolve, 1, g, k, 'same') if min(g.shape) > 2 * r else g


def splat(ext, res, x, y, w):
    x0, y0, x1, y1 = ext
    nx, ny = int(round((x1 - x0) / res)), int(round((y1 - y0) / res))
    g = np.zeros((ny, nx))
    i, j = ((y - y0) / res).astype(int), ((x - x0) / res).astype(int)
    m = (i >= 0) & (i < ny) & (j >= 0) & (j < nx)
    np.add.at(g, (i[m], j[m]), np.broadcast_to(w, x.shape)[m])
    return g


_n = {}


def noise2(x, y, seed, oct=4):
    """小型值噪声叠加，-1..1。"""
    if seed not in _n: _n[seed] = np.random.default_rng(seed).random((256, 256)) * 2 - 1
    T = _n[seed]; o = np.zeros(np.broadcast(x, y).shape); a, t = 1., 0.
    for k in range(oct):
        xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
        fx, fy = SM(x - xi), SM(y - yi)
        g = lambda i, j: T[(xi + i) & 255, (yi + j) & 255]
        o = o + a * ((g(0, 0) * (1 - fx) + g(1, 0) * fx) * (1 - fy) + (g(0, 1) * (1 - fx) + g(1, 1) * fx) * fy)
        t += a; a *= .5; x, y = x * 2.03 + 17.1, y * 2.03 + 5.3
    return o / t


def grid_mesh(x, y, z):
    ny, nx = z.shape
    V = np.stack([x, y, z], -1).reshape(-1, 3).astype(np.float32)
    i = np.arange(ny * nx).reshape(ny, nx)
    a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
    return V, np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)]).astype(np.int32)


def lace(g, ext, res, t=0.):
    """泡沫不是一张白纸：破成网，浓的地方连成片，淡的地方只剩丝。"""
    ny, nx = g.shape
    y, x = np.mgrid[:ny, :nx] * res
    a = noise2((x - .3 * t) * 5.5, y * 3.2, 61, 3); b = noise2((x - .3 * t) * 13. + 5, y * 8., 62, 2)
    web = 1 - np.minimum(1, np.abs(a + .35 * b) * 3.2)            # 一丝丝的边
    return g * np.clip(.16 + .75 * web + 1.1 * (g - .62), .05, 1)
