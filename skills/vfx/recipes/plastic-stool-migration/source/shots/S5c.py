"""S5c 追：504–582，78 帧。横摇跟拍，转椅从高草里炸出来，之字形两次急转，它收不住横着漂出去。"""
import numpy as np
import rt, kit, field
from shots import _s5 as c

SPP = 6
START = 504
CAM = np.array([0., 0., 1.55])
rng0 = np.random.default_rng(5040)


# ---------------- 镜头 ----------------
def camera(rt, fr, f):
    def look(ff):
        t = (ff - START) / 24.
        az = c.at('cam', t)
        sy, sp = rt.shake(ff, 0.10, 54)
        D = c.at('dist', t)
        bump = np.radians(.10) * np.exp(-((t - 1.52) / .10) ** 2) * np.sin((t - 1.4) * 40)      # 急转那一下手上顿了
        az = az + sy * .8; el = (0.60 - CAM[2]) / D + np.radians(.02) + sp * .8 + bump
        return CAM + np.array([np.sin(az), np.cos(az), el]) * 50.
    t = (f - START) / 24.
    fov = np.degrees(c.at('fov', t))
    foc = c.at('dist', max(t - .10, 0)) + 1.6 * np.exp(-t / .12)
    fr.cam(CAM, look(f), fov, pos1=CAM, look1=look(f + c.SH), focus=foc, fstop=5.6, lens_mm=400,
           roll=np.radians(.5) * np.sin(t * 2.3 + .4))
    return look(f), fov


# ---------------- 草：中间踩秃的空地，出发点一丛高草，椅子冲出来压倒一溜 ----------------
_S = c.sim()
C0 = _S['cp'][0]


def grass_mask(f):
    t = (f - START) / 24.
    i = int(np.clip(t * c.HZ, 0, len(_S['t']) - 1))
    tr = np.concatenate([_S['cp'][:i + 1:36], _S['cp'][i:i + 1]])

    def m(x, y):
        x = np.asarray(x, float); y = np.asarray(y, float)
        n = .5 + .5 * np.sin(x * .9 + 1.3 * np.sin(y * .43)) * np.sin(y * .71 + 1.1 * np.sin(x * .37))
        base = .16 + .16 * n                                       # 啃短的草
        far = c.ss(60., 67., y + 1.2 * np.sin(x * .8)) * (.55 + .5 * n)                    # 后面一带高草
        d = np.hypot((x - C0[0]) / 2.6, (y - C0[1]) / 2.0)
        tuft = 1.55 * (1 - c.ss(.55, 1.15, d))
        near = c.ss(30., 22., y) * (.25 + .5 * n)
        h = np.maximum.reduce([base, far, tuft, near])
        near_tr = np.full(x.shape, 9.)
        for q in tr[::2] if len(tr) > 40 else tr:
            near_tr = np.minimum(near_tr, (x - q[0]) ** 2 + (y - q[1]) ** 2)
        return h * (1 - .72 * (1 - c.ss(.10, .30, near_tr)))
    return m


# ---------------- 尘土 ----------------
EXT = (-14., 36., 14., 70.)
GN = (136, 112)


def dust_grid(t):
    ny, nx = GN
    gx = np.linspace(EXT[0], EXT[2], nx); gy = np.linspace(EXT[1], EXT[3], ny)
    g = np.zeros((ny, nx))
    i1 = int(np.clip(t * c.HZ, 0, len(_S['t']) - 1))
    st = 16
    for key, vk, amp, r0 in (('cp', 'cv', 1., .22), ('p', None, .17, .12)):
        idx = np.arange(0, i1 + 1, st)
        age = t - idx / c.HZ
        q = _S[key][idx]
        if key == 'cp':
            sp = np.hypot(*_S['cv'][idx].T)
            e = .20 * c.ss(1., 9., sp) + .16 * np.abs(_S['slip'][idx]) + .35 * np.exp(-((idx / c.HZ - .12) / .12) ** 2)
        else:
            e = .5 * c.ss(2., 9., _S['v'][idx]) + .12 * np.abs(_S['w'][idx])
        r = r0 + .72 * np.sqrt(age + .001) + .15 * age
        a = amp * e * (1 - np.exp(-age / .05)) * np.exp(-age / 2.2) * ((r0 + .3) / (r + .12)) ** 1.5 * 1.9
        vv = _S['cv'][idx] if key == 'cp' else np.stack([np.cos(_S['h'][idx]), np.sin(_S['h'][idx])], 1) * _S['v'][idx, None]
        q = q + vv * .10 * (1 - np.exp(-age / .25))[:, None] + np.array([.55, -.12]) * age[:, None]
        for (x, y), rr, aa in zip(q, r, a):
            if aa < .004: continue
            wx = np.exp(-((gx - x) / rr) ** 2); wy = np.exp(-((gy - y) / rr) ** 2)
            g += aa * wy[:, None] * wx[None]
    return np.clip(.80 * (1 - np.exp(-g * .75)), 0, 1).astype(np.float32)


# ---------------- 溅起来的土块和草屑 ----------------
def _clods():
    r = np.random.default_rng(991)
    i = np.arange(20, len(_S['t']) - 1, 3)
    e = .10 * c.ss(1, 9, np.hypot(*_S['cv'][i].T)) + .11 * np.abs(_S['slip'][i]) + .9 * np.exp(-((i / c.HZ - .1) / .08) ** 2)
    n = r.poisson(e * 2.6); i = np.repeat(i, n); N = len(i)
    a = r.uniform(0, 6.283, N)
    p0 = np.concatenate([_S['cp'][i] + np.stack([np.cos(a), np.sin(a)], 1) * .27, np.full((N, 1), .02)], 1)
    cv = _S['cv'][i]; sp = np.maximum(np.hypot(*cv.T), .1)[:, None]
    v = np.concatenate([cv * r.uniform(.0, .55, (N, 1)) + r.normal(0, .9, (N, 2)), (r.gamma(2.2, .62, N) + .4)[:, None]], 1)
    return dict(t0=i / c.HZ, p=p0, v=v, s=np.exp(r.normal(np.log(.010), .5, N)), ax=r.uniform(0, 6.283, (N, 2)), w=r.normal(0, 14, N))


CL = _clods()


def clod_mesh(R):
    r = np.random.default_rng(3)
    V = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float) * r.uniform(.6, 1.2, (6, 1))
    F = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]])
    return R.mesh('s5_clod', V.astype(np.float32), F.astype(np.int32), 8)


def clods(fr, R, t):
    def M(tt, k):
        a = np.maximum(tt - CL['t0'][k], 0)[:, None]
        p = CL['p'][k] + CL['v'][k] * a * np.exp(-a * .6); p[:, 2] = CL['p'][k][:, 2] + CL['v'][k][:, 2] * a[:, 0] - 4.9 * a[:, 0] ** 2
        g = p[:, 2] < .006; p[:, 2] = np.maximum(p[:, 2], .006)
        ang = CL['ax'][k][:, 0] + CL['w'][k] * a[:, 0]
        return rt.mul(rt.T(p[:, 0], p[:, 1], p[:, 2]), rt.mul(rt.Rz(ang), rt.mul(rt.Rx(CL['ax'][k][:, 1]), rt.S(CL['s'][k]))))
    k = np.nonzero((CL['t0'] <= t) & (t - CL['t0'] < 1.4))[0]
    if len(k):
        fr.add(clod_mesh(R), M(t, k), M(t + c.SH / 24, k), color=(.20, .125, .07))


def build(R, f):
    t = (f - START) / 24.
    fr = rt.Frame(t + 3.)
    look, fov = camera(rt, fr, f)
    c.light(rt, fr)
    fr.fog(density=.0016, height=7., glow=.7)
    fr.dust(dust_grid(t), EXT, h=.62, color=(.30, .225, .16), noise=.55, wind=(.5, -.1), sigma=.36)
    field.ground(fr, R)
    field.grass(fr, R, CAM, look, fov, t + 3., density=1., height=.5, rmax=260, mask=grass_mask(f), dt=c.SH / 24)
    c.trees(fr, R)
    c.chair_run(fr, R, t)
    c.stool_run(fr, R, t)
    clods(fr, R, t)
    return fr


def post(f):
    return dict(exposure=.88, sat=.86, warm=.0, contrast=1.12)
