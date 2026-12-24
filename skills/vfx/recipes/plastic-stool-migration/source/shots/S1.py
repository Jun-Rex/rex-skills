# S1 黎明。800mm 长焦架死，远处一道缓坡，凳群翻过坡顶，一条红线慢慢变宽变厚。
import numpy as np
import rt, kit, field
try:
    import props
except Exception:
    props = kit

F0 = 0
SPP = 8
FOV = 3.0
CAM = np.array([0., 0., 0.95])
CREST = 430.0          # 坡顶离镜头多远
RISE = 2.3             # 坡顶比镜头脚下高多少
DIP = 2.3              # 中间洼地多深
EDGE = 0.085           # 前沿的弧度，越大红线越是从中间往两边长


def height(x, y):
    """坡顶前 60 米一道朝镜头的缓坡，坡后面再慢慢低下去。"""
    x = np.asarray(x, np.float32); y = np.asarray(y, np.float32)
    c = CREST + 5.0 * np.sin(y * 0.075 + 0.6) + 2.0 * np.sin(y * 0.21)
    u = np.clip((x - (c - 62.0)) / 62.0, 0, 1)
    w = np.clip((x - 55.0) / (CREST - 62.0 - 55.0), 0, 1)
    dip = -DIP * w * w * (3 - 2 * w)                      # 镜头前一片浅洼地
    up = dip + (RISE + DIP) * (u * u * (3 - 2 * u))
    v = np.clip((x - c) / 70.0, 0, 1)
    up = up - 2.2 * v * v * (3 - 2 * v)
    return up + 0.16 * np.sin(y * 0.13 + 1.3) * u + 0.05 * np.sin(x * 0.31) * np.sin(y * 0.4) * u


def _herd0():
    """打散的方阵，行距错开。前沿是一条不齐的弧，中间几把先到。"""
    rng = np.random.RandomState(101)
    dx, dy = 1.02, 0.82
    nx, ny = 150, 74
    ix, iy = np.meshgrid(np.arange(nx), np.arange(ny), indexing='ij')
    x = ix * dx + rng.uniform(-.38, .38, ix.shape)
    y = (iy - ny / 2) * dy + (ix % 2) * dy * .5 + rng.uniform(-.27, .27, ix.shape)
    x, y = x.ravel(), y.ravel()
    # 前沿：中间先到，两边慢慢跟上，再加几处探头的
    edge = EDGE * (y - 1.5) ** 2 + 2.6 * np.sin(y * .5 + .7) + 1.6 * np.sin(y * 1.3 + 2) + 1.5
    x = x + edge
    # 最前头稀，后面密
    k = rng.uniform(0, 1, x.shape) < np.clip((ix.ravel() + 2.0) / 9.0, .22, 1)
    x, y = x[k], y[k]
    n = len(x)
    return (x.astype(np.float32), y.astype(np.float32), rng.uniform(10.6, 11.8, n).astype(np.float32),
            rng.uniform(0, 6.28, n).astype(np.float32), np.arange(n) + 11000)


_H = None


def herd_at(t):
    """t 秒时的位置。整体 11.2 米每秒，每把自己快一阵慢一阵。"""
    global _H
    if _H is None:
        _H = _herd0()
    x, y, sp, ph, sd = _H
    X = CREST + 7.0 + x - 11.2 * t + .22 * np.sin(1.7 * t + ph)
    Y = y + .16 * np.sin(1.1 * t + ph * 1.7) - .35 * t * np.tanh(y / 12) * -1
    p = np.stack([X, Y, height(X, Y)], 1)
    yaw = np.pi + .05 * np.sin(1.1 * t + ph) + rngyaw(sd)
    return p.astype(np.float32), yaw.astype(np.float32), sp, sd


def rngyaw(sd):
    return .06 * np.sin(sd * 12.9898)


def cam_at(f):
    """架死的长焦，42 帧起地在抖。"""
    k = np.clip((f - 42) / 26.0, 0, 1)
    y0, p0 = rt.shake(f, 0.006, 3)
    y1, p1 = rt.shake(f * 3.1, 0.022, 5)
    yaw = np.radians(0.0) + y0 + y1 * k
    pit = np.radians(0.33) + p0 + p1 * k * 1.3
    d = np.array([np.cos(yaw) * np.cos(pit), np.sin(yaw) * np.cos(pit), np.sin(pit)])
    return CAM.copy(), CAM + d * CREST


def dust(fr, t):
    nx, ny = 96, 48
    x0, x1, y0, y1 = CREST - 70, CREST + 250, -40., 40.
    X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny))
    front = CREST + 7.0 - 11.2 * t + EDGE * (Y - 1.5) ** 2 + 3 * np.sin(Y * .5 + .7)
    g = np.clip((X - front - 5) / 45.0, 0, 1) ** 1.3
    g = g * (0.72 + .28 * np.sin(Y * .23 + X * .05))
    fr.dust(g.astype(np.float32), (x0, y0, x1, y1), h=1.6 + 1.0 * t, color=(.80, .58, .38),
            noise=5.0, wind=(-3.0, .8), sigma=.006 + .004 * t)


def build(R, f):
    t = (f - F0) / 24.0
    dt = .5 / 24
    fr = rt.Frame(t)
    p0, l0 = cam_at(f); p1, l1 = cam_at(f + .5)
    fr.cam(p0, l0, FOV, p1, l1, focus=CREST - 12, fstop=5.6, lens_mm=800)
    el, az = np.radians(0.62), np.radians(-0.52)
    fr.sun(dir=(np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)), color=(1.05, .45, .14), size_deg=.53)
    fr.sky(zenith=(.30, .20, .16), horizon=(.50, .235, .095), glow=(.16, .07, .02), glow_pow=9000, cloud=.0, amb=2.1)
    fr.fog(density=.00042, height=9.0, glow=.3)
    fr.far(2600)
    field.ground(fr, R, height, center=(CREST - 40, 0.))
    grass(fr, R, t, l0)
    pos, yaw, sp, sd = herd_at(t)
    k = (pos[:, 0] < CREST + 46) & (np.abs(pos[:, 1]) < pos[:, 0] * .0262 + 1.5)
    kit.herd(fr, R, pos[k], yaw[k], t, sp[k], sd[k], p0)
    trees(fr, R)
    dust(fr, t)
    return fr


def _mask(x, y):
    """近处高草虚成一片，坡上草短，凳子跑过的地方踩倒。"""
    m = np.interp(x, [30, 70, 140, 330, 380], [.80, .80, .62, .50, .30])
    return m


def _lay(fr, k0):
    """草皮原型是平的，按坡度切一下贴到坡上，不然坡上会出一道道台阶。"""
    for b in fr.b[k0:]:
        ms = (b[1],) if b[1] is b[2] else (b[1], b[2])
        X, Y = b[1][:, 0, 3].copy(), b[1][:, 1, 3].copy()
        gx = ((height(X + 1.6, Y) - height(X - 1.6, Y)) / 3.2)[:, None]
        gy = ((height(X, Y + 1.6) - height(X, Y - 1.6)) / 3.2)[:, None]
        for m in ms:
            m[:, 2, :3] += gx * m[:, 0, :3] + gy * m[:, 1, :3]


def grass(fr, R, t, look):
    k0 = len(fr.b)
    field.grass(fr, R, CAM, look, FOV, t, density=1.0, height=.55, rmax=CREST + 6, mask=_mask, height_fn=height,
                max_n=70000)
    _lay(fr, k0)


def trees(fr, R):
    P = np.array([[545., 8.6, 0], [640., -11.2, 0]], np.float32)
    P[:, 2] = height(P[:, 0], P[:, 1]) - .1
    props.tree(fr, R, P, scale=np.array([1.22, 1.32]), seed=4)


def post(f):
    return dict(exposure=1.0, warp=.85, warp_y=(.25, .85), sat=1.0, warm=.05, contrast=1.05)
