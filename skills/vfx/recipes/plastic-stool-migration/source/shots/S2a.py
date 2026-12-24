# S2a 正面。600mm，凳群正对镜头冲来，逆光，一层压一层，对焦慢半拍追上前排。
import numpy as np
import rt, kit, field

F0 = 72
SPP = 6
FOV = 5.0
CAM = np.array([0., 0., 0.72])
SPEED = 9.0
FRONT0 = 45.0          # 开镜时最前排离镜头


def height(x, y):
    """镜头前是平的，60 米往后慢慢抬起来，长焦一压就是一层压一层。"""
    x = np.asarray(x, np.float32); y = np.asarray(y, np.float32)
    u = np.clip((x - 55.0) / 330.0, 0, 1.6)
    h = 5.6 * u ** 1.35
    h = h + (.10 * np.sin(x * .11 + y * .07) + .22 * np.sin(x * .037 + 1.0) + .30 * np.sin(y * .16 + x * .012)) * np.clip((x - 50) / 90, 0, 1)
    return h


_H = None


def _herd0():
    rng = np.random.RandomState(202)
    dx, dy = 1.10, .80
    nx = 350
    xs, ys = [], []
    for i in range(nx):
        xr = i * dx
        half = (xr + FRONT0 + 4) * .0475 + 1.6
        n = int(2 * half / dy)
        y = (np.arange(n) - n / 2 + (i % 2) * .5) * dy + rng.uniform(-.24, .24, n)
        x = xr + rng.uniform(-.40, .40, n)
        keep = rng.uniform(0, 1, n) < np.clip(.42 + i * .06, 0, .93)
        xs.append(x[keep]); ys.append(y[keep])
    x = np.concatenate(xs); y = np.concatenate(ys)
    x = x + 1.5 * np.sin(y * .9 + .4) + .8 * np.sin(y * 2.1 + 2)
    n = len(x)
    return (x.astype(np.float32), y.astype(np.float32), rng.uniform(8.3, 9.7, n).astype(np.float32),
            rng.uniform(0, 6.28, n).astype(np.float32), np.arange(n) + 52000)


def herd_at(t):
    global _H
    if _H is None:
        _H = _herd0()
    x, y, sp, ph, sd = _H
    X = FRONT0 + x - SPEED * t + .20 * np.sin(1.9 * t + ph)
    Y = y + .13 * np.sin(1.3 * t + ph * 1.7)
    p = np.stack([X, Y, height(X, Y)], 1)
    yaw = np.pi + .06 * np.cos(1.3 * t + ph * 1.7) + .07 * np.sin(sd * 12.9898)
    return p.astype(np.float32), yaw.astype(np.float32), sp, sd


def cam_at(f):
    y0, p0 = rt.shake(f, .035, 21)
    y1, p1 = rt.shake(f * 2.8, .022, 22)
    yaw = y0 + y1
    pit = np.radians(-0.22) + p0 + p1 * 1.3
    d = np.array([np.cos(yaw) * np.cos(pit), np.sin(yaw) * np.cos(pit), np.sin(pit)])
    return CAM.copy(), CAM + d * 60


def focus_at(f):
    """开镜焦点还在后面 120 米，慢半拍拉到前排，过一点再回来。"""
    t = (f - F0) / 24.0
    front = FRONT0 + 2.2 - SPEED * t
    k = np.clip((f - F0 - 5) / 17.0, 0, 1)
    k = k * k * (3 - 2 * k)
    over = -.05 * np.sin(np.clip((f - F0 - 22) / 9.0, 0, 1) * np.pi)
    a = 1 / 260.0 * (1 - k) + (1 / front) * k
    return float(1 / (a * (1 - over)))


def build(R, f):
    t = (f - F0) / 24.0
    fr = rt.Frame(t)
    p0, l0 = cam_at(f); p1, l1 = cam_at(f + .5)
    fr.cam(p0, l0, FOV, p1, l1, focus=focus_at(f), fstop=13, lens_mm=600)
    el, az = np.radians(5.0), np.radians(3.4)
    fr.sun(dir=(np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)), color=(3.4, 1.95, .85), size_deg=.6)
    fr.sky(zenith=(.30, .25, .24), horizon=(.52, .30, .15), glow=(.30, .15, .05), glow_pow=600, cloud=.0, amb=1.7)
    fr.fog(density=.0006, height=10.0, glow=.6)
    fr.far(1200)
    field.ground(fr, R, height, center=(40., 0.))
    grass(fr, R, t, l0)
    pos, yaw, sp, sd = herd_at(t)
    k = np.abs(pos[:, 1]) < pos[:, 0] * .0455 + .9
    kit.herd(fr, R, pos[k], yaw[k], t, sp[k], sd[k], p0)
    dust(fr, t)
    return fr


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
    front = FRONT0 - SPEED * t
    def mask(x, y):
        near = np.interp(x, [6, 16, 26, 40], [.9, .72, .45, .4])
        run = np.clip((x - front - 1.0) / 5.0, 0, 1)         # 凳群踩过去，草就倒了
        return near * (1 - .72 * run)
    field.grass(fr, R, CAM, look, FOV, t, density=1.0, height=.42, rmax=150, mask=mask, height_fn=height,
                max_n=60000)
    _lay(fr, k0)


def dust(fr, t):
    nx, ny = 160, 48
    x0, x1, y0, y1 = 8., 460., -24., 24.
    X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny))
    front = FRONT0 - SPEED * t
    g = np.clip((X - front - 2.0) / 130.0, 0, 1) ** .8
    g = np.maximum(g, .16 * np.clip((X - front + .5) / 2.0, 0, 1))      # 前排脚边也带起一层土
    g = g * (.7 + .3 * np.sin(X * .06 + 9 * t * .06 + Y * .3))
    fr.dust(g.astype(np.float32), (x0, y0, x1, y1), h=5.0, color=(.150, .104, .070),
            noise=5.0, wind=(-4.0, 1.0), sigma=.0065)


def post(f):
    return dict(exposure=1.0, warp=.22, warp_y=(0., .6), sat=1.0, warm=.05, contrast=1.08)
