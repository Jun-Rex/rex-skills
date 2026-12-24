"""凳子怎么动。纯 numpy，向量化，一次几十万把没问题。每个函数只由时间和种子决定。

姿势 dict：
  pos  (N,3)   根位置（站好时四脚中心的地面点）
  q    (N,4)   wxyz，把凳子自身坐标转到世界
  legs (N,4,3) 每条腿 pitch, splay, bend，正负号同 stool_pose.py（腿序 FL FR BL BR）
  comp (N,4)   腿被压弯后弦长缩短的比例（0 = 原长），可不给，mats 会当 0
做法：先定身子（重心高低、俯仰、横滚），再把脚钉在世界里反解腿角，所以支撑脚不滑。
角度约定：俯仰正 = 抬头（前沿朝上），横滚正 = 左边抬高，yaw 绕 Z 逆时针。
常用拼法：p = run_pose(...); p = place(p, pos, yaw)；转弯急停用 run_along（沿任意路线跑，脚照样钉住）。
"""
import numpy as np

HIP = np.array([[.12, .12, .425], [.12, -.12, .425], [-.12, .12, .425], [-.12, -.12, .425]])
FOOT = np.array([[.17, .17, 0], [.17, -.17, 0], [-.17, .17, 0], [-.17, -.17, 0]])
SX = np.array([1., 1., -1., -1.])
SY = np.array([1., -1., 1., -1.])
SPL = .05                       # 脚比髋往外多出来的量
HZ = .425
L0 = float(np.sqrt(2 * SPL ** 2 + HZ ** 2))
ZC = .425                       # 身子转动中心的高度
PI2 = 2 * np.pi


# ---------- 小工具 ----------
def rnd(seed, k):
    """(种子, 编号) -> 0..1，稳定的哈希随机数"""
    s = np.asarray(seed, np.float64)
    x = np.sin(s * 12.9898 + k * 78.233 + 1.2345) * 43758.5453
    x = x - np.floor(x)
    x = np.sin(x * 127.1 + k * 3.17 + s * .0137) * 9631.417
    return x - np.floor(x)


def ss(x, a=0., b=1.):
    u = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return u * u * u * (u * (6 * u - 15) + 10)


def noise(x, seed=0.):
    """一维平滑噪声，-1..1"""
    x = np.asarray(x, float)
    i = np.floor(x)
    f = x - i
    u = f * f * f * (f * (6 * f - 15) + 10)
    g = lambda j: rnd(j * 1.618 + np.asarray(seed, float) * 7.31, 5) * 2 - 1
    return g(i) * (1 - u) + g(i + 1) * u


def keys(x, xs, ys):
    """关键帧曲线，单调三次（不过冲），x 任意形状"""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    h = np.diff(xs)
    d = np.diff(ys) / h
    m = np.zeros(len(xs))
    for i in range(1, len(xs) - 1):
        if d[i - 1] * d[i] > 0:
            m[i] = 2 * d[i - 1] * d[i] / (d[i - 1] + d[i])
    x = np.clip(np.asarray(x, float), xs[0], xs[-1])
    i = np.clip(np.searchsorted(xs, x, side='right') - 1, 0, len(h) - 1)
    u = (x - xs[i]) / h[i]
    return ((2 * u ** 3 - 3 * u ** 2 + 1) * ys[i] + (u ** 3 - 2 * u ** 2 + u) * h[i] * m[i]
            + (-2 * u ** 3 + 3 * u ** 2) * ys[i + 1] + (u ** 3 - u ** 2) * h[i] * m[i + 1])


def qmul(a, b):
    aw, ax, ay, az = np.moveaxis(a, -1, 0)
    bw, bx, by, bz = np.moveaxis(b, -1, 0)
    return np.stack([aw * bw - ax * bx - ay * by - az * bz, aw * bx + ax * bw + ay * bz - az * by,
                     aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw], -1)


def qyaw(a):
    a = np.atleast_1d(np.asarray(a, float))
    z = np.zeros_like(a)
    return np.stack([np.cos(a / 2), z, z, np.sin(a / 2)], -1)


def euler(yaw, pitch, roll):
    """yaw · 俯仰（正抬头）· 横滚（正左边抬高）"""
    yaw, pitch, roll = np.broadcast_arrays(*[np.atleast_1d(np.asarray(v, float)) for v in (yaw, pitch, roll)])
    z = np.zeros_like(yaw)
    qp = np.stack([np.cos(pitch / 2), z, np.sin(-pitch / 2), z], -1)
    qr = np.stack([np.cos(roll / 2), np.sin(roll / 2), z, z], -1)
    return qmul(qyaw(yaw), qmul(qp, qr))


def qmat(q):
    w, x, y, z = np.moveaxis(np.asarray(q, float), -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1),
                     np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
                     np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def _vec(v, n):
    return np.broadcast_to(np.atleast_1d(np.asarray(v, float)), (n,)).astype(float)


def _n(*a):
    return max([np.atleast_1d(np.asarray(v)).shape[0] for v in a])


def _pos(p, n):
    p = np.zeros(3) if p is None else np.asarray(p, float)
    return np.broadcast_to(np.atleast_2d(p), (n, 3)).astype(float)


def _solve(C, q, feet, ext=.03, bend=None):
    """身子中心 C(N,3)、朝向 q、四只脚 feet(N,4,3)（都在同一坐标系，单位=原尺寸凳子）-> 姿势"""
    R = qmat(q)
    pos = C - R[:, :, 2] * ZC
    hip = pos[:, None] + np.einsum('nij,lj->nli', R, HIP)
    d = np.einsum('nji,nlj->nli', R, feet - hip)              # 凳子自身坐标里 髋->脚
    legs, comp = _legik(d, ext)
    if bend is not None:
        legs[..., 2] = bend
        legs[..., 0] -= bend / HZ                             # 弯出去的量用转角补回来，脚点不动
    return dict(pos=pos, q=q, legs=legs, comp=comp)


def _legik(d, ext=.03):
    ln = np.linalg.norm(d, axis=-1)
    H = np.sqrt(np.maximum(ln ** 2 - 2 * SPL ** 2, .04))
    comp = np.clip(1 - H / HZ, -ext, .22)
    H = HZ * (1 - comp)
    tl = np.sqrt(H * H + 2 * SPL ** 2)
    d = d / np.maximum(ln, 1e-9)[..., None] * tl[..., None]
    x0, y0 = SX * SPL, SY * SPL
    r = np.hypot(x0, H)
    a = np.arcsin(np.clip(d[..., 0] / r, -1, 1)) - np.arctan2(x0, H)
    zz = -np.sqrt(np.maximum(r * r - d[..., 0] ** 2, 1e-9))
    b = np.arctan2(d[..., 2], d[..., 1]) - np.arctan2(zz, y0)
    b = (b + np.pi) % PI2 - np.pi
    return np.stack([a, b * SY, np.zeros_like(a)], -1), comp


def place(p, pos=None, yaw=0., scale=1.):
    """把相对姿势放到世界：先按 scale 缩放位移，再转 yaw，再平移"""
    n = _n(p['q'], np.atleast_2d(pos) if pos is not None else 0, yaw)
    out = {k: np.broadcast_to(v, (n,) + v.shape[1:]).copy() for k, v in p.items()
           if isinstance(v, np.ndarray) and v.ndim >= 1}
    y = _vec(yaw, n)
    c, s = np.cos(y), np.sin(y)
    q = out['pos'] * np.atleast_1d(np.asarray(scale, float))[:, None]
    out['pos'] = np.stack([c * q[:, 0] - s * q[:, 1], s * q[:, 0] + c * q[:, 1], q[:, 2]], -1) + _pos(pos, n)
    out['q'] = qmul(qyaw(y), out['q'])
    return out


def feet_world(p, scale=1.):
    """四个脚点的世界坐标 (N,4,3)"""
    _, M = mats(p, scale)
    f = np.append(FOOT - HIP, np.ones((4, 1)), 1)
    return np.einsum('nlij,lj->nli', M, f)


def mats(p, scale=1.):
    """-> 凳面矩阵 (N,3,4)，四条腿矩阵 (N,4,3,4)。腿零件原点在髋点。"""
    R = qmat(p['q'])
    n = len(R)
    s = _vec(scale, n)[:, None, None]
    pos, legs = p['pos'], p['legs']
    comp = p.get('comp')
    comp = np.zeros(legs.shape[:2]) if comp is None else comp
    seat = np.concatenate([R * s, pos[:, :, None]], 2)
    a, b, bd = legs[..., 0], legs[..., 1] * SY, legs[..., 2]
    ca, sa, cb, sb = np.cos(a), np.sin(a), np.cos(b), np.sin(b)
    z = np.zeros_like(a)
    k = 1 - comp
    # 列向量：腿自身 x、y、z 轴。z 轴带弯曲的剪切和弦长缩短
    X = np.stack([ca, -sb * sa, cb * sa], -1)
    Y = np.stack([z, cb, sb], -1)
    Zr = np.stack([-sa, -sb * ca, cb * ca], -1)
    Z = Zr * k[..., None] - X * (bd / HZ)[..., None]
    A = np.stack([X, Y, Z], -1)
    RA = np.einsum('nij,nljk->nlik', R, A) * s[:, None]
    org = pos[:, None] + np.einsum('nij,lj->nli', R, HIP) * s
    return seat.astype(np.float32), np.concatenate([RA, org[..., None]], -1).astype(np.float32)


# ---------- 步态引擎 ----------
def _herm(u, p0, p1, m0, m1):
    u2, u3 = u * u, u * u * u
    return (2 * u3 - 3 * u2 + 1) * p0 + (u3 - 2 * u2 + u) * m0 + (-2 * u3 + 3 * u2) * p1 + (u3 - u2) * m1


def _place_legs(C, q, u, duty, foot_x, foot_y, clear, soft=.22):
    """u 每条腿的相位（0 着地，duty 离地）；foot_x, foot_y 脚该在的水平位置（根坐标系）。
    摆动时腿不缩，靠往外撇和往后翘离地。返回 feet(N,4,3)"""
    R = qmat(q)
    hip = (C - R[:, :, 2] * ZC)[:, None] + np.einsum('nij,lj->nli', R, HIP)
    w = np.clip((u - duty) / (1 - duty), 0, 1)
    sw = u > duty
    dx = foot_x - hip[..., 0]
    base = foot_y - hip[..., 1]                       # 髋->脚 的左右量（落地时）
    d0 = np.sqrt(dx ** 2 + base ** 2 + hip[..., 2] ** 2)
    k = ss(w, 0, soft) * ss(1 - w, 0, soft)
    ln = np.minimum(d0, L0) * (1 - k) + L0 * k
    zt = clear * np.sin(np.pi * w) ** 2
    dz = hip[..., 2] - zt
    y2 = ln ** 2 - dx ** 2 - dz ** 2
    yo = SY * np.clip(np.sqrt(np.maximum(y2, .045 ** 2)), None, .30)
    yy = base * (1 - k) + yo * k                             # 带正负，压弯时也不会突然翻边
    v = np.sqrt(np.maximum(ln ** 2 - dx ** 2 - yy ** 2, .0025))
    fz = np.where(sw, np.maximum(hip[..., 2] - v, 0), 0.)
    fyw = np.where(sw, hip[..., 1] + yy, foot_y)
    return np.stack([np.broadcast_to(foot_x, fyw.shape), fyw, fz], -1)


def _swingx(u, duty, sh, amp):
    """支撑：匀速后退；摆动：先继续往后甩，再抡到前面，落地前回扒"""
    w = np.clip((u - duty) / (1 - duty), 0, 1)
    st = sh * (1 - 2 * u / duty)
    m = -2 * sh / duty * (1 - duty) * amp
    return np.where(u <= duty, st, _herm(w, -sh, sh, m, m))


def run_pose(phase, speed, seed=0, scale=1., lean=0., _feet=None):
    """奔跑里某个相位（单位：圈，可带小数累加）的姿势，相对根。lean 正 = 往左转时往左压。
    返回里另带 z、pitch、roll。步频见 run_freq。"""
    n = _n(phase, speed, seed, scale, lean)
    ph, seed, scale, lean = (_vec(v, n) for v in (phase, seed, scale, lean))
    v = _vec(speed, n) / scale
    f = run_freq(_vec(speed, n), seed, scale)
    r = lambda k: rnd(seed, k)
    gap_h, gap_f = .075 + .07 * r(1), .09 + .07 * r(2)        # 一对腿左右差多少
    lead = np.where(r(3) > .5, 1., -1.)
    fr = .40 + .05 * (r(4) - .5)
    c = np.stack([fr - lead * gap_f / 2, fr + lead * gap_f / 2, -lead * gap_h / 2, lead * gap_h / 2], -1)
    sh = np.minimum(.205 + .03 * (r(5) - .5), .5 * .42 * v / f)       # 支撑半步
    duty = np.clip(2 * sh * f / np.maximum(v, .05), .10, .42)
    g = ss(v, .8, 4.)                                          # 慢的时候幅度小
    wob = noise(ph * .43, seed) * .5
    P = PI2 * ph[:, None]
    pit = np.radians(11.5 + 3 * r(6)) * g * (1 + .18 * wob)
    pitch = pit * np.cos(P[:, 0] - PI2 * (.10 + .03 * r(7))) + np.radians(1.5) - np.radians(2.) * np.cos(2 * P[:, 0] - 1.)
    up = (.040 + .016 * r(8)) * (.35 + .65 * g) * (1 + .25 * wob)
    zc = .424 + .016 * g + up * np.cos(P[:, 0] - PI2 * .74) + .010 * g * np.cos(2 * P[:, 0] - PI2 * .50)
    roll = np.radians(2.2) * g * lead * np.cos(P[:, 0] - PI2 * .2) + np.radians(2.5) * noise(ph * .7, seed + 31.7)
    surge = .012 * g * np.sin(P[:, 0] + .6)
    sway = .012 * noise(ph * .5, seed + 9.1)
    C = np.stack([surge, sway + np.tan(lean) * .42, zc - .42 * (1 - np.cos(lean))], -1)
    q = euler(0, pitch, roll - lean)
    u = (ph[:, None] - c + duty[:, None] / 2) % 1.0
    x = _swingx(u, duty[:, None], sh[:, None], .62)
    X, Y = HIP[:, 0] + x, np.broadcast_to(HIP[:, 1] + SY * .045, x.shape)
    if _feet is not None:
        X, Y = _feet(ph, c, duty, f)
    feet = _place_legs(C, q, u, duty[:, None], X, Y, .055 * g[:, None] + .02)
    # 落地那一下腿被压弯，离地瞬间弹回来
    st = np.clip(u / duty[:, None], 0, 1)
    w = np.clip((u - duty[:, None]) / (1 - duty[:, None]), 0, 1)
    bend = np.where(u <= duty[:, None], .020 * np.sin(np.pi * st), -.016 * np.sin(PI2 * 2.5 * w) * np.exp(-5 * w)) * g[:, None]
    p = _solve(C, q, feet, bend=bend)
    p.update(z=p['pos'][:, 2], pitch=pitch, roll=roll - lean)
    return p


def run_freq(speed, seed=0, scale=1.):
    """步频（圈/秒）。大凳约 3，小凳更快"""
    sp, seed, sc = np.broadcast_arrays(*[np.atleast_1d(np.asarray(v, float)) for v in (speed, seed, scale)])
    return (2.35 + .13 * np.clip(sp / sc, 0, 9)) * (1 + .16 * (rnd(seed, 11) - .5)) / np.sqrt(sc) ** .8


def run(t, pos0=None, yaw=0., speed=5., seed=0, scale=1., lean=0.):
    n = _n(t, np.atleast_2d(pos0) if pos0 is not None else 0, yaw, speed, seed, scale)
    t, yaw, speed, seed, scale = (_vec(v, n) for v in (t, yaw, speed, seed, scale))
    ph = run_freq(speed, seed, scale) * t + rnd(seed, 12)
    p = run_pose(ph, speed, seed, scale, lean)
    P = _pos(pos0, n)
    P[:, 0] += np.cos(yaw) * speed * t
    P[:, 1] += np.sin(yaw) * speed * t
    return place(p, P, yaw, scale)


def run_along(t, path, seed=0, scale=1., speed=5., lean_gain=1.):
    """沿任意路线跑，急转、加减速时支撑脚照样钉在地上，身子往弯里压。
    path(tt(M,)) -> (M,2) 世界坐标 x,y（要能取到比 t 早晚各 0.4 秒）；t 标量或 (N,)（同一把凳子的不同时刻）。
    返回世界姿势。speed 给整段的平均速度，只用来定步频，整段必须是同一个常数，不然相位会跳。朝向 = 路线切线，已平滑。"""
    t = np.atleast_1d(np.asarray(t, float))
    n = len(t)
    seed, scale = _vec(seed, n), _vec(scale, n)
    P = lambda a: np.asarray(path(np.ravel(a)), float).reshape(np.shape(a) + (2,))

    def head(a, h=.07):
        d = P(a + h) - P(a - h)
        return np.arctan2(d[..., 1], d[..., 0]), np.linalg.norm(d, axis=-1) / (2 * h)
    f0 = run_freq(speed, seed, scale)
    ph0 = rnd(seed, 12)
    y0, v0 = head(t)
    ya, _ = head(t - .06)
    yb, _ = head(t + .06)
    rate = ((yb - ya + np.pi) % PI2 - np.pi) / .12
    lean = np.clip(np.arctan(rate * v0 / 9.8) * .62 * lean_gain, -.55, .55)

    def feet(ph, c, duty, f):
        d2 = duty[:, None] / 2
        k = np.floor(ph[:, None] - c + d2)
        T = lambda p: (p - ph0[:, None]) / f0[:, None]
        tm, tn = T(k + c), T(k + 1 + c)
        lo, td = T(k + c + d2), T(k + 1 + c - d2)

        def contact(a):
            y, _ = head(a)
            hx, hy = HIP[:, 0] * scale[:, None], (HIP[:, 1] + SY * .045) * scale[:, None]
            q = P(a)
            return q + np.stack([np.cos(y) * hx - np.sin(y) * hy, np.sin(y) * hx + np.cos(y) * hy], -1)

        def rel(W, a):
            y, _ = head(a)
            d = W - P(a)
            return np.stack([np.cos(y) * d[..., 0] + np.sin(y) * d[..., 1], -np.sin(y) * d[..., 0] + np.cos(y) * d[..., 1]], -1) / scale[:, None, None]
        now = np.broadcast_to(t[:, None], k.shape)
        W0, W1 = contact(tm), contact(tn)
        st = rel(W0, now)
        a, b = rel(W0, lo), rel(W1, td)
        w = np.clip((now - lo) / (td - lo), 0, 1)
        m = -(head(lo)[1] / scale[:, None]) * (td - lo) * .62
        X = np.where(now <= lo, st[..., 0], _herm(w, a[..., 0], b[..., 0], m, m))
        Y = np.where(now <= lo, st[..., 1], a[..., 1] + (b[..., 1] - a[..., 1]) * ss(w))
        return X, Y
    p = run_pose(f0 * t + ph0, speed, seed, scale, lean, _feet=feet)
    xy = P(t)
    return place(p, np.concatenate([xy, np.zeros((n, 1))], 1), y0, scale)


def walk_pose(phase, speed, seed=0, scale=1., head=0.):
    """四拍慢走。speed 可为负（倒着走，相位也要倒着走）"""
    n = _n(phase, speed, seed, scale, head)
    ph, seed, scale, head = (_vec(v, n) for v in (phase, seed, scale, head))
    v = np.abs(_vec(speed, n)) / scale
    f = walk_freq(speed, seed, scale)
    duty = .66 + .04 * (rnd(seed, 1) - .5)
    sh = np.minimum(duty * v / f / 2, .20)
    duty = np.clip(2 * sh * f / np.maximum(v, .02), .3, .72)
    c = np.array([.25, .75, 0., .5]) + (rnd(seed, 2)[:, None] - .5) * .06 * np.array([1, 1, 0, 0])
    g = ss(v, 0., .45)
    P = PI2 * ph
    pitch = np.radians(2.6) * g * np.cos(2 * P - 1.2) + np.radians(1.2) * noise(ph * .4, seed) + head
    roll = np.radians(3.4) * g * np.cos(P - .9)
    zc = .413 + .007 * g * np.cos(2 * P + .4)
    C = np.stack([.006 * np.sin(2 * P), .016 * g * np.cos(P - .9 + np.pi), zc], -1)
    q = euler(np.radians(1.5) * g * np.sin(P), pitch, roll)
    u = (ph[:, None] - c + duty[:, None] / 2) % 1.0
    x = _swingx(u, duty[:, None], sh[:, None], .35)
    feet = _place_legs(C, q, u, duty[:, None], HIP[:, 0] + x, np.broadcast_to(HIP[:, 1] + SY * .055, x.shape), .05 * g[:, None])
    p = _solve(C, q, feet)
    p.update(z=p['pos'][:, 2], pitch=pitch, roll=roll)
    return p


def walk_freq(speed, seed=0, scale=1.):
    sp, seed, sc = np.broadcast_arrays(*[np.atleast_1d(np.asarray(v, float)) for v in (speed, seed, scale)])
    return (.95 + .65 * np.clip(np.abs(sp) / sc, 0, 1.6)) * (1 + .14 * (rnd(seed, 11) - .5)) / np.sqrt(sc)


def walk(t, pos0=None, yaw=0., speed=.7, seed=0, scale=1., head=0.):
    n = _n(t, np.atleast_2d(pos0) if pos0 is not None else 0, yaw, speed, seed, scale)
    t, yaw, speed, seed, scale = (_vec(v, n) for v in (t, yaw, speed, seed, scale))
    ph = walk_freq(speed, seed, scale) * t * np.sign(speed) + rnd(seed, 12)
    p = walk_pose(ph, speed, seed, scale, head)
    P = _pos(pos0, n)
    P[:, 0] += np.cos(yaw) * speed * t
    P[:, 1] += np.sin(yaw) * speed * t
    return place(p, P, yaw, scale)


def back_away(t, speed=.45, seed=0, pos0=None, yaw=0., scale=1.):
    """脸朝前，一步步往后退，身子压低后坐"""
    return walk(t, pos0, yaw, -np.abs(np.asarray(speed, float)), seed, scale, head=np.radians(4.))


# ---------- 站着的动作（脚钉住，身子动） ----------
def _stand(n, C, pitch=0., roll=0., yaw=0., feet=None, ext=.05):
    f = np.broadcast_to(FOOT, (n, 4, 3)).copy() if feet is None else feet
    return _solve(np.broadcast_to(C, (n, 3)).astype(float), euler(_vec(yaw, n), _vec(pitch, n), _vec(roll, n)), f, ext)


def _done(p, pos0, yaw, scale):
    return p if (pos0 is None and np.all(np.asarray(yaw) == 0) and np.all(np.asarray(scale) == 1)) \
        else place(p, pos0, yaw, scale)


def attention(n=1, pos0=None, yaw=0., scale=1.):
    """标准站姿，全零，就是一把普通塑料凳"""
    n = max(n, _n(np.atleast_2d(pos0) if pos0 is not None else 0, yaw))
    p = dict(pos=np.zeros((n, 3)), q=np.tile([1., 0, 0, 0], (n, 1)), legs=np.zeros((n, 4, 3)), comp=np.zeros((n, 4)))
    return _done(p, pos0, yaw, scale)


def blink(t, T=14 / 24, pos0=None, yaw=0., scale=1., deg=6.):
    """凳面前沿轻轻抬起又放下，四脚不动"""
    n = _n(t, np.atleast_2d(pos0) if pos0 is not None else 0)
    s = np.clip(_vec(t, n) / T, 0, 1)
    e = ss(s, 0, .38) * (1 - ss(s, .55, 1.))
    a = np.radians(deg) * e
    C = np.stack([-.004 * e, 0 * e, ZC - .003 * e], -1)
    p = _stand(n, C, a, ext=.06)
    z = e <= 1e-9
    p['legs'][z] = 0
    p['comp'][z] = 0
    return _done(p, pos0, yaw, scale)


def idle(t, seed=0, pos0=None, yaw=0., scale=1.):
    n = _n(t, seed, np.atleast_2d(pos0) if pos0 is not None else 0)
    t, seed = _vec(t, n), _vec(seed, n)
    br = np.sin(PI2 * (.33 + .1 * rnd(seed, 1)) * t + 9 * rnd(seed, 2))
    pitch = np.radians(1.1 * br + 3.5 * noise(t * .55, seed))
    roll = np.radians(1.8 * noise(t * .4, seed + 3.3))
    yw = np.radians(5) * noise(t * .5, seed + 5.5)
    C = np.stack([.012 * noise(t * .5, seed + 7), .016 * noise(t * .37, seed + 8), .418 + .003 * br], -1)
    return _done(_stand(n, C, pitch, roll, yw), pos0, yaw, scale)


def graze(t, seed=0, pos0=None, yaw=0., scale=1., amount=1.):
    """前腿撇开，凳面前沿探到草里，啃两下，抬一抬。amount 0..1 从站着到低头"""
    n = _n(t, seed, amount, np.atleast_2d(pos0) if pos0 is not None else 0)
    t, seed, am = _vec(t, n), _vec(seed, n), _vec(amount, n)
    T = 3.6 + 2.2 * rnd(seed, 1)
    s = (t / T + rnd(seed, 2)) % 1.0
    # 一轮：低头啃两口（各带一下往回扯），抬起来嚼一会，再下去
    lift = keys(s, [0, .10, .17, .30, .37, .52, .62, .80, .93, 1.],
                [0, .0, .16, .0, .20, .02, .55, .60, .06, 0])
    chew = ss(s, .60, .66) * (1 - ss(s, .78, .86)) * np.sin(PI2 * 2.1 * t + 6 * rnd(seed, 3)) * np.radians(1.6)
    deep = np.radians(47 + 6 * rnd(seed, 4))
    down = am * (1 - lift)
    pitch = -deep * down + chew + np.radians(1.2) * noise(t * .8, seed)
    side = np.where(rnd(seed, 5) > .5, 1., -1.)
    yw = np.radians(3) * noise(t * .35, seed + 4) * am
    roll = np.radians(2.5) * side * down
    st = am * (.92 + .12 * rnd(seed, 6))
    ex, ey = .10 * st, .165 * st                             # 前脚往前、往外撇多少
    hb = .413 - .010 * am
    hf = hb + .24 * np.sin(pitch)
    dy = SPL + ey
    dx = np.sqrt(np.maximum(L0 ** 2 - hf ** 2 - dy ** 2, 4e-4))
    cx = (.17 + ex - dx - .12 * np.cos(pitch)) * am          # 低头时重心往后让，抬头时压回前腿上
    C = np.stack([cx, .010 * noise(t * .4, seed + 6), hb + .12 * np.sin(pitch)], -1)
    feet = np.broadcast_to(FOOT, (n, 4, 3)).copy()
    tr = .03 * np.sin(np.pi * am)
    feet[:, 0, 0] += ex + .03 * side * st
    feet[:, 1, 0] += ex - .03 * side * st
    feet[:, 0, 1] += ey
    feet[:, 1, 1] -= ey
    feet[:, 2, 0] -= .05 * st
    feet[:, 3, 0] -= .02 * st
    feet[:, :2, 2] += tr[:, None]
    p = _stand(n, C, pitch, roll, yw, feet)
    return _done(p, pos0, yaw, scale)


def blend(a, b, k):
    """两个姿势之间过渡，k 0..1"""
    n = _n(a['q'], b['q'], k)
    k = _vec(k, n)
    sg = np.where(np.sum(a['q'] * b['q'], -1, keepdims=True) < 0, -1., 1.)
    q = a['q'] * (1 - k[:, None]) + b['q'] * sg * k[:, None]
    g = lambda p, key: p.get(key, np.zeros(p['legs'].shape[:2]))
    return dict(pos=a['pos'] + (b['pos'] - a['pos']) * k[:, None], q=q / np.linalg.norm(q, axis=1, keepdims=True),
                legs=a['legs'] + (b['legs'] - a['legs']) * k[:, None, None],
                comp=g(a, 'comp') + (g(b, 'comp') - g(a, 'comp')) * k[:, None])


def snap(p, t, T=.13, pos0=None, yaw=0., scale=1.):
    """从任意姿势 p 瞬间立正：t=0 起 T 秒内弹到 attention，带一点点过冲，之后纹丝不动"""
    n = _n(p['q'], t)
    s = np.clip(_vec(t, n) / T, 0, 1)
    k = np.where(s >= 1, 1., ss(s) + .10 * np.sin(np.pi * s) * s)
    return blend(p, attention(n, pos0, yaw, scale), k)


def alert(t, turn=.0, pos0=None, yaw=0., scale=1., seed=0, delay=.42):
    """0 秒猛地定住，抬头，隔一拍朝 turn（弧度）那边转。大于 0.35 的转向会带着小碎步整个转过去"""
    n = _n(t, turn, seed, np.atleast_2d(pos0) if pos0 is not None else 0)
    t, turn, seed = _vec(t, n), _vec(turn, n), _vec(seed, n)
    tt = np.maximum(t, 0)
    up = 1 - np.exp(-tt * 20) * (np.cos(23 * tt) + .85 * np.sin(23 * tt))
    pitch = np.radians(13.) * up + np.radians(.35) * noise(tt * 9, seed)
    k = ss(tt, delay, delay + .30)
    body = np.clip(turn, -.30, .30) * k
    rest = (turn - np.clip(turn, -.30, .30)) * ss(tt, delay + .12, delay + .55)
    C = np.stack([-.028 * up, 0 * up, .417 + .004 * up], -1)
    feet = np.broadcast_to(FOOT, (n, 4, 3)).copy()
    big = np.abs(turn) > .30
    for i, o in enumerate((0., .5, .5, 0.)):                 # 对角换步
        w = np.clip((tt - delay - .12) / .43 * 2 - o * 2, 0, 1)
        feet[:, i, 2] += np.where(big, .035 * np.sin(np.pi * w), 0)
    p = _stand(n, C, pitch, np.radians(1.5) * np.sign(turn) * k, body, feet)
    p = place(p, None, rest)
    return _done(p, pos0, yaw, scale)


def startle(t, seed=0, pos0=None, yaw=0., scale=1.):
    """吓一跳：四脚一撑离地十来厘米，落下时叉开腿压低，绷住"""
    n = _n(t, seed, np.atleast_2d(pos0) if pos0 is not None else 0)
    t, seed = _vec(t, n), _vec(seed, n)
    a = np.clip(t / .30, 0, 1)
    air = 4 * a * (1 - a)
    land = np.maximum(t - .30, 0)
    osc = np.exp(-9 * land) * np.sin(24 * land)
    spread = ss(t, .02, .26)
    C = np.stack([-.03 * spread, 0 * t, .423 + .11 * air - .032 * spread - .03 * osc], -1)
    pitch = np.radians(12) * np.sin(np.pi * np.clip(t / .34, 0, 1)) + np.radians(5) * spread + np.radians(4) * osc
    roll = np.radians(4) * (rnd(seed, 3) - .5) * air * 2
    feet = np.broadcast_to(FOOT, (n, 4, 3)).copy()
    feet[..., 0] += SX * .055 * spread[:, None]
    feet[..., 1] += SY * .06 * spread[:, None]
    for i in range(4):
        d = .02 * rnd(seed, 20 + i)
        b = np.clip((t - d) / (.30 - d), 0, 1)
        feet[:, i, 2] = .10 * 4 * b * (1 - b) * (.85 + .3 * rnd(seed, 30 + i))
    return _done(_stand(n, C, pitch, roll, 0, feet), pos0, yaw, scale)


def jump(t, T=.8, h=.35, pos0=None, yaw=0., dist=0., scale=1.):
    """蹲、蹬、腾空、落地压一下、站稳。空中段占 T 的 22%~72%；dist 往前跳多远"""
    n = _n(t, np.atleast_2d(pos0) if pos0 is not None else 0, dist, h)
    s = np.clip(_vec(t, n) / T, 0, 1)
    a = np.clip((s - .22) / .50, 0, 1)
    air = 4 * a * (1 - a)
    land = np.maximum(s - .72, 0)
    osc = np.exp(-13 * land) * np.sin(26 * land)
    crouch = ss(s, 0, .15) * (1 - ss(s, .15, .24))
    C = np.stack([_vec(dist, n) * a, 0 * s, .423 - .05 * crouch - .055 * osc + _vec(h, n) * air], -1)
    pitch = np.radians(-5) * crouch + np.radians(15) * np.sin(PI2 * np.clip((s - .15) / .62, 0, 1)) + np.radians(5) * osc
    feet = np.broadcast_to(FOOT, (n, 4, 3)).copy()
    back = np.sin(PI2 * a)
    feet[..., 0] += (_vec(dist, n) * a)[:, None] - .11 * back[:, None]
    feet[..., 1] += SY * .035 * np.maximum(crouch, air)[:, None]
    lagf = np.clip((s - .20) / .52, 0, 1)
    lagb = np.clip((s - .24) / .47, 0, 1)
    feet[:, :2, 2] = (_vec(h, n) * 4 * lagf * (1 - lagf))[:, None]
    feet[:, 2:, 2] = (_vec(h, n) * 4 * lagb * (1 - lagb))[:, None]
    return _done(_stand(n, C, pitch, 0, 0, feet), pos0, yaw, scale)


def stack_jump(t, T, p0, p1, seed=0, yaw=0., yaw1=None, scale=1., apex=None):
    """从 p0 起跳，抛物线落到 p1（落好后的根位置），坐实压一下，带着柱子轻轻晃停。落地在 0.8T"""
    n = _n(t, T, np.atleast_2d(p0), np.atleast_2d(p1), seed)
    t, T, seed = _vec(t, n), _vec(T, n), _vec(seed, n)
    p0, p1 = _pos(p0, n), _pos(p1, n)
    s = np.maximum(t / T, 0)
    a = np.clip((s - .14) / .66, 0, 1)
    dz = p1[:, 2] - p0[:, 2]
    top = np.maximum(dz, 0) + (.30 + .15 * rnd(seed, 1) if apex is None else apex)     # 顶点高出起点多少
    # 抛物线：过起点、顶点 top、终点 dz
    b = 2 * top + 2 * np.sqrt(np.maximum(top * (top - dz), 0))
    zz = b * a - (b - dz) * a * a
    crouch = ss(s, 0, .10) * (1 - ss(s, .10, .18))
    land = np.maximum(s - .80, 0) * T
    osc = np.exp(-11 * land) * np.sin(38 * land)
    air = 4 * a * (1 - a)
    up = np.cos(np.pi * a) * np.sin(np.pi * np.clip(a * 1.0, 0, 1)) ** .6
    pitch = np.radians(20) * up * (s > .14) - np.radians(5) * crouch
    tilt = np.exp(-5 * land) * np.sin(17 * land + 0) * (land > 0)
    ang = PI2 * rnd(seed, 2)
    pitch = pitch + np.radians(3.2) * tilt * np.cos(ang)
    roll = np.radians(9) * (rnd(seed, 3) - .5) * air + np.radians(3.2) * tilt * np.sin(ang)
    y1 = _vec(yaw if yaw1 is None else yaw1, n)
    yw = _vec(yaw, n) + (y1 - _vec(yaw, n)) * ss(a)
    R = euler(yw, pitch, roll)
    pos = p0 + (p1 - p0) * a[:, None]
    pos[:, 2] = p0[:, 2] + zz - .035 * crouch * np.asarray(scale) + np.maximum(-.4 * osc, 0) * .03
    legs = np.zeros((n, 4, 3))
    tuck = ss(a, 0, .12) * (1 - ss(a, .72, .96))
    lag = np.sin(PI2 * np.clip(a, 0, 1))
    legs[..., 0] = (np.radians(-26) * lag * (1 - ss(a, .8, 1)))[:, None] * (1 + .25 * (SX < 0))
    legs[..., 1] = np.radians(9) * tuck[:, None] + (np.radians(4) * np.maximum(osc, 0) + np.radians(5) * crouch)[:, None]
    comp = np.zeros((n, 4)) + (.10 * crouch)[:, None]
    p = dict(pos=pos, q=R, legs=legs, comp=comp)
    return p


def swim(t, seed=0, pos0=None, yaw=0., speed=0., scale=1., depth=.27):
    """只露出凳面和一截腿，四条腿对角划水，身子随水一沉一浮。pos0 的 z 是水面"""
    n = _n(t, seed, np.atleast_2d(pos0) if pos0 is not None else 0, speed, yaw)
    t, seed, speed, yaw = (_vec(v, n) for v in (t, seed, speed, yaw))
    f = 1.7 + .5 * rnd(seed, 1)
    P = PI2 * (f * t + rnd(seed, 2))
    pitch = np.radians(9 + 3 * noise(t * .8, seed)) + np.radians(3) * np.sin(2 * P + .6)
    roll = np.radians(4.5) * np.sin(P) + np.radians(3) * noise(t * .6, seed + 4)
    legs = np.zeros((n, 4, 3))
    ofs = np.array([0, np.pi, np.pi * .9, -.1 * np.pi])
    legs[..., 0] = np.radians(30) * np.sin(P[:, None] + ofs) + np.radians(-8)
    legs[..., 1] = np.radians(7) + np.radians(8) * np.maximum(np.cos(P[:, None] + ofs), 0)
    legs[..., 2] = -.018 * np.cos(P[:, None] + ofs)
    z = -depth + .022 * np.sin(2 * P) + .02 * noise(t * .9, seed + 2)
    p = dict(pos=np.stack([.02 * np.sin(2 * P + 1), 0 * z, z], -1), q=euler(0, pitch, roll), legs=legs, comp=np.zeros((n, 4)))
    Q = _pos(pos0, n)
    Q[:, 0] += np.cos(yaw) * speed * t
    Q[:, 1] += np.sin(yaw) * speed * t
    return place(p, Q, yaw, scale)


# ---------- 有戏的两段 ----------
def newborn(t, T=4.25, seed=0, pos0=None, yaw=0., scale=1.):
    """趴着 → 后腿先撑起来 → 前腿抖着起来 → 左前腿一软栽下去 → 缓一缓 → 再来一次，站住，还在抖。
    T 是整段长度；站稳大约在 0.88T"""
    n = _n(t, np.atleast_2d(pos0) if pos0 is not None else 0)
    t = _vec(t, n)
    s = np.clip(t / T, 0, 1)
    K = lambda xs, ys: keys(s, xs, ys)
    # 后髋、前髋离地高度
    hb = K([0, .05, .13, .19, .26, .36, .405, .44, .50, .56, .64, .70, .80, .90, 1.],
           [.075, .075, .10, .33, .375, .395, .35, .20, .115, .12, .375, .392, .41, .417, .419])
    hf = K([0, .06, .13, .20, .25, .30, .355, .385, .425, .455, .49, .57, .64, .70, .74, .80, .88, 1.],
           [.07, .07, .085, .12, .27, .345, .385, .35, .075, .115, .085, .09, .15, .33, .30, .395, .416, .42])
    roll = np.radians(K([0, .08, .17, .24, .31, .36, .425, .47, .55, .64, .72, .78, .86, 1.],
                        [-13, -12, 6, -6, 7, -6, -20, -12, -13, 6, -8, 6, -1.5, 0]))
    sh = lambda k: noise(t * 11.5, seed + k) * .6 + noise(t * 19., seed + k + 50) * .4
    # 抖的强弱：使劲的时候抖得厉害，趴着几乎不抖，站稳后越来越小，但隔一会又来一阵
    q = K([0, .06, .12, .20, .30, .37, .42, .47, .55, .61, .70, .80, .88, .94, 1.],
          [.05, .25, .5, .9, .8, 1.15, .4, .15, .3, .8, 1.2, .8, .4, .5, .22]) * (.75 + .5 * (noise(t * 2.3, seed + 77) * .5 + .5))
    pitch0 = np.arcsin(np.clip((hf - hb) / .24, -.95, .95))
    roll0, hc0 = roll, (hf + hb) / 2
    hf = hf + .0065 * q * sh(1)
    hb = hb + .0055 * q * sh(2)
    roll = roll + np.radians(2.2) * q * sh(3)
    pitch = np.arcsin(np.clip((hf - hb) / .24, -.95, .95))
    # 站稳以后抬一下头，看看妈妈
    look = ss(s, .90, .97)
    pitch = pitch + np.radians(6) * look
    yw = np.radians(K([0, .2, .36, .43, .55, .75, .9, 1.], [0, 3, -4, 9, 8, -3, 0, 4]))
    yw0, yw = yw, yw + np.radians(1.4) * q * sh(4)
    hc = (hf + hb) / 2
    cx = K([0, .13, .20, .34, .43, .55, .66, .80, 1.], [0, -.01, .035, .0, .075, .07, .055, .01, 0])
    cy = K([0, .2, .35, .43, .55, .8, 1.], [0, .01, -.01, .045, .04, -.008, 0])
    C0 = np.stack([cx, cy, hc0], -1)
    C = np.stack([cx + .003 * q * sh(10), cy + .005 * q * sh(5), hc], -1)
    Q = euler(yw, pitch, roll)
    R = qmat(euler(yw0, pitch0, roll0))                      # 脚按没抖的身子放，抖的是身子不是脚
    hip = (C0 - R[:, :, 2] * ZC)[:, None] + np.einsum('nij,lj->nli', R, HIP)
    # 每条腿往哪边叉：前腿往前外，后腿往后外；左前腿软下去时往外滑
    ang = np.stack([K([0, .3, .37, .425, .55, .72, 1.], [38, 45, 50, 72, 66, 42, 45]),
                    K([0, .3, .42, .55, .72, 1.], [-30, -45, -22, -20, -52, -45]),
                    K([0, .2, .42, .7, 1.], [128, 140, 150, 138, 135]),
                    K([0, .2, .42, .7, 1.], [-122, -138, -118, -140, -135])], -1)
    ang = np.radians(ang)
    hz = np.clip(hip[..., 2], .02, L0 * .9985)
    r = np.sqrt(L0 ** 2 - hz ** 2)
    keep = np.stack([ss(s, .82, .90)] * 4, -1)               # 站稳后脚钉在标准位置
    fx, fy = hip[..., 0] + r * np.cos(ang), hip[..., 1] + r * np.sin(ang)
    fx = fx * (1 - keep) + FOOT[:, 0] * keep
    fy = fy * (1 - keep) + FOOT[:, 1] * keep
    # 起身途中两次小碎步：哪只脚、什么时候、抬多高
    fz = np.zeros((n, 4))
    for i, s0, w, h in ((1, .235, .035, .05), (0, .275, .035, .045), (0, .672, .035, .06), (1, .715, .03, .05), (3, .775, .03, .035), (0, .83, .03, .03)):
        fz[:, i] += h * np.sin(np.pi * np.clip((s - s0) / w, 0, 1)) ** 2
    p = _solve(C, Q, np.stack([fx, fy, fz], -1), .02)
    p['legs'][..., 2] += .006 * q[:, None] * np.stack([sh(6), sh(7), sh(8), sh(9)], -1)
    return _done(p, pos0, yaw, scale)


def nudge(t, T=2.6, seed=0, pos0=None, yaw=0., scale=1.):
    """大凳子低头，用凳面前沿轻轻拱两下，停住看，再收回来。前沿最低约 0.24 米、伸出去约 0.33 米"""
    n = _n(t, np.atleast_2d(pos0) if pos0 is not None else 0)
    t = _vec(t, n)
    s = np.clip(t / T, 0, 1)
    K = lambda xs, ys: keys(s, xs, ys)
    pd = np.radians(K([0, .10, .30, .38, .45, .52, .60, .67, .80, 1.], [0, 3, -33, -36, -20, -35, -18, -25, -24, -2])
                    + .8 * noise(t * 1.1, seed))
    fwd = K([0, .10, .30, .38, .45, .52, .60, .80, 1.], [0, -.015, .035, .040, .115, .040, .120, .055, 0])
    roll = np.radians(K([0, .3, .45, .6, .8, 1.], [0, 3, -2, 3.5, 4, 0]))
    yw = np.radians(K([0, .3, .5, .7, 1.], [0, 3, -1, 3, 0]))
    hb = .415 - .012 * ss(s, .1, .3) * (1 - ss(s, .82, 1.))
    C = np.stack([fwd, 0 * s, hb + .12 * np.sin(pd)], -1)
    st = ss(s, .84, .98)
    feet = np.broadcast_to(FOOT, (n, 4, 3)).copy()
    for i, a, dx, dy in ((0, .10, .21, .15), (1, .17, .17, .15)):
        o = ss(s, a, a + .09)
        b = ss(s, .82 + (i * .06), .91 + (i * .06))
        feet[:, i, 0] += dx * o * (1 - b)
        feet[:, i, 1] += SY[i] * dy * o * (1 - b)
        feet[:, i, 2] += .035 * np.sin(np.pi * o) + .03 * np.sin(np.pi * b)
    return _done(_stand(n, C, pd, roll, yw, feet), pos0, yaw, scale)
