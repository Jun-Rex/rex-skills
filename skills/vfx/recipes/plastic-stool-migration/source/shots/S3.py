"""S3 小凳子　全片 228–330 帧，102 帧。
400mm 长焦趴在草里拍：前景草叶糊成一片，焦点先在草上，慢半拍找到刚出生的小凳子。
它站起来、摔、再站起来；旁边有烟头烫洞的大凳子低头拱它一下。
"""
import numpy as np
import rt, kit, field, motion

START = 228
SPP = 5
CAM = np.array([0.0, -9.0, 0.35])
BABY = np.array([0.120, -0.080, 0.0])      # 小凳子站的地方
MOM = np.array([-0.123, 0.110, 0.0])     # 大凳子


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0., 1.)
    return t * t * (3 - 2 * t)


# ---------- 对焦：先在前景草，慢半拍找到，过头一点再回来 ----------
_FK = np.array([0, 6, 15, 18, 23, 27, 102], float)
_FD = np.array([2.15, 2.2, 8.4, 10.1, 8.75, 9.0, 9.0])


def focus(k):
    i = int(np.clip(np.searchsorted(_FK, k, side="right") - 1, 0, len(_FK) - 2))
    u = np.clip((k - _FK[i]) / (_FK[i + 1] - _FK[i]), 0, 1)
    u = u * u * (3 - 2 * u)
    return float(1.0 / ((1 - u) / _FD[i] + u / _FD[i + 1]))   # 在屈光度里插值，和拧对焦环一样


# ---------- 构图：先盯小的，大的要低头时慢慢摇过去、松一点焦段 ----------
def frame_at(k):
    a = ss(52, 80, k)
    lag = 0.012 * np.sin(0.09 * k + 0.6)
    look = np.array([0.085 - 0.105 * a + lag, 0.0, 0.150 + 0.050 * a])
    fov = 5.0 + 1.45 * a
    return look, fov


def cam_at(k):
    look, fov = frame_at(k)
    yaw, pit = rt.shake(START + k, 0.035, 31)
    d = 9.0
    look = look + np.array([d * float(yaw), 0, d * float(pit)])
    return look, fov


FG_LOOK = np.array([0.02, 0.0, 0.19])


# ---------- 草 ----------
def grass_mask(x, y):
    """主体周围草矮到看得见四条腿；镜头到主体之间压在视线以下；身后慢慢长高。"""
    x = np.asarray(x, float); y = np.asarray(y, float)
    d = np.clip(y + 9.0, 0, None)                        # 离镜头多远
    line = 0.35 * np.clip(1 - d / 9.0, 0, 1)             # 镜头到脚边的视线高度
    front = (0.50 * line + 0.040) / 0.5
    back = 0.10 + 0.34 * ss(0.8, 7.0, y)
    m = np.where(y < 0.0, np.minimum(front, 0.62), back)
    r = np.hypot((x - 0.0) / 1.25, y)                    # 被踩过的一小圈
    m = m * (0.55 + 0.45 * ss(0.25, 0.85, r))
    side = ss(0.75, 1.6, np.abs(x)) * ss(-3.0, -1.0, y) * 0.35
    return np.clip(m + side, 0, 1)


def near_mask(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    r = np.hypot(x / 1.1, y - 0.1)
    return (0.10 + 0.16 * ss(0.30, 0.9, r)) * ss(-0.75, -0.35, y) * (1 - ss(0.9, 1.6, y))


# ---------- 远处吃草的凳子 ----------
_BG = np.array([            # x, y(离主体), yaw, seed
    [0.86, 13.5, 0.5, 3], [0.18, 23.0, 2.6, 5], [-1.02, 17.0, -0.4, 8], [1.40, 29.0, 3.4, 11],
    [2.35, 45.0, 0.9, 14], [-0.55, 38.0, 2.2, 17], [1.02, 58.0, -0.2, 21], [-3.0, 62.0, 1.7, 25],
    [3.55, 74.0, 2.9, 28], [-1.6, 88.0, 0.2, 31]])


def build(R, f):
    k = f - START
    k1 = k + 0.5
    t = k / 24.0
    fr = rt.Frame(t)
    l0, v0 = cam_at(k); l1, v1 = cam_at(k1)
    fr.cam(CAM, l0, v0, pos1=CAM, look1=l1, focus=focus(k), fstop=5.6, lens_mm=400)
    # 上午偏左后方的太阳，侧逆光
    s = np.array([-0.62, 0.60, 0.52]); s = s / np.linalg.norm(s)
    fr.sun(dir=tuple(s), color=(5.2, 4.25, 3.05), size_deg=0.7)
    fr.sky(zenith=(0.24, 0.36, 0.56), horizon=(0.72, 0.68, 0.60), glow=(0.8, 0.58, 0.34), glow_pow=6, cloud=0.25, amb=0.82)
    fr.fog(density=0.0022, height=9.0, glow=0.7)
    fr.far(260)
    field.ground(fr, R)
    look, fov = frame_at(k)
    field.grass(fr, R, CAM, look, fov, t, density=1.0, height=0.5, rmax=160, mask=grass_mask, color=(.47, .345, .205))
    # 主体脚边再补一层清楚的短草
    field.grass(fr, R, CAM, look, fov, t, density=1.0, height=0.5, rmax=12, mask=near_mask, color=(.52, .39, .235), seed=1)
    field.fg_blades(fr, R, CAM, FG_LOOK, 6.0, t, seed=3, n=5, cover=.20, d=(1.0, 2.6))
    near_blades(fr, t)                                      # 开头对着的就是这几根
    actors(fr, R, k, k1)
    background(fr, R, k, k1)
    return fr


# ---------- 大凳子：先站着看，再低头拱两下（动作同 motion.nudge，多一点朝镜头这侧的倾，让烟头洞看得见） ----------
MOM_YAW = np.radians(-38.)
NB_T = 3.1                      # 小凳子整段动作的长度，0.88 处站稳 = 第 65 帧
ND_T, ND_0 = 2.6, 50.           # 低头从第 50 帧开始，第 78、87 帧拱到


def mom_pose(k):
    t = np.array([k / 24.0])
    s = np.clip((t - ND_0 / 24.) / ND_T, 0, 1)
    K = lambda xs, ys: motion.keys(s, xs, ys)
    w = 1 - ss(ND_0 - 6, ND_0 + 8, k)
    br = np.sin(2 * np.pi * .37 * t + .8)
    # 小的摔下去时，大的凳面跟着沉一下，像看见了
    see = ss(30, 36, k) * (1 - ss(46, 52, k))
    pd = np.radians(K([0, .10, .30, .38, .45, .52, .60, .67, .80, 1.], [0, 2.5, -33, -36, -32, -36.5, -32, -30, -29, -6])
                    + .8 * motion.noise(t * 1.1, 4) + w * (1.0 * br + 2.4 * motion.noise(t * .6, 9)) - 5.5 * see)
    fwd = K([0, .10, .30, .38, .45, .52, .60, .80, 1.], [0, -.012, .06, .062, .098, .055, .092, .06, 0]) + .012 * see
    roll = np.radians(K([0, .3, .45, .6, .8, 1.], [0, 8, 5, 9, 9.5, 2]) + 1.5 * w * motion.noise(t * .45, 3) + 3.0)
    yw = np.radians(K([0, .3, .5, .7, 1.], [0, 3, -1, 3, 0]) + 3 * w * motion.noise(t * .5, 5))
    hb = .417 + .002 * br - .012 * motion.ss(s, .1, .3)
    C = np.stack([fwd, .006 * motion.noise(t * .5, 8), hb + .12 * np.sin(pd)], -1)
    feet = np.broadcast_to(motion.FOOT, (1, 4, 3)).copy()
    for i, a, dx, dy in ((0, .12, .15, .17), (1, .19, .13, .17)):
        o = motion.ss(s, a, a + .09)
        feet[:, i, 0] += dx * o
        feet[:, i, 1] += motion.SY[i] * dy * o
        feet[:, i, 2] += .035 * np.sin(np.pi * o)
    p = motion._stand(1, C, pd, roll, yw, feet)
    return motion.place(p, MOM, MOM_YAW, 1.)


# ---------- 小凳子：newborn 演到站稳，之后被拱，晃一下，挪半步，站住 ----------
BABY_YAW = np.radians(202.)
SM = kit.SMALL


def _push(k):
    """被拱开多少（米，按原尺寸凳子算）"""
    def one(k0, a):
        x = k - k0
        up = ss(-3.5, 1.5, x)
        return a * up * np.where(x < 1.5, 1.0, np.exp(-(x - 1.5) / 5.5) * np.cos((x - 1.5) * .52))
    return float(one(78, .057) + one(87, .038))


def baby_pose(k):
    t = np.array([k / 24.0])
    p = motion.newborn(t, T=NB_T, seed=2)
    if k > 68:
        R_ = motion.qmat(p['q'])
        C = p['pos'] + R_[:, :, 2] * motion.ZC
        a = MOM_YAW - BABY_YAW
        d = np.array([np.cos(a), np.sin(a)])
        x = _push(k)
        x_prev = _push(k - 1.2)                            # 凳面的歪比身子慢一点点
        C = C + np.array([[d[0] * x, d[1] * x, -.35 * abs(x) * .3]])
        lean = np.radians(165.) * x_prev
        dq = motion.euler(0., -d[0] * lean, -d[1] * lean)
        feet = np.broadcast_to(motion.FOOT, (1, 4, 3)).copy()
        for i, k0, st in ((2, 79.5, .045), (0, 83.0, .035), (3, 89.0, .030)):   # 赶紧挪半步稳住
            o = ss(k0, k0 + 4.5, k)
            feet[:, i, 0] += d[0] * st * o
            feet[:, i, 1] += d[1] * st * o
            feet[:, i, 2] += .032 * np.sin(np.pi * o)
        settle = ss(80, 94, k)
        C = C + np.array([[d[0] * .024 * settle, d[1] * .024 * settle, 0.]])
        C[:, 2] = np.minimum(C[:, 2], .422)
        p = motion._solve(C, motion.qmul(p['q'], dq), feet, .03)
    return motion.place(p, BABY, BABY_YAW, SM)


def near_blades(fr, t):
    """镜头前两米多的一小撮细草：开头焦点在它们身上，之后化成一层很薄的纱。"""
    g = np.random.default_rng(331)
    for i in range(24):
        d = g.uniform(2.05, 2.45)
        side = -1 if i % 5 < 3 else 1
        x = 0.022 + side * g.uniform(0.006, 0.100)
        L = g.uniform(0.055, 0.125) * (0.75 + 3.0 * abs(x))
        w = g.uniform(0.0011, 0.0021)
        lean, curl = g.normal(0, .22), g.normal(0, .75)
        ph, az = g.uniform(0, 6.28), g.uniform(-1.0, 1.0)
        z0 = 0.35 - 0.048 * d - 0.006
        u = np.linspace(0, 1, 22)
        col = field._PAL[g.integers(len(field._PAL))] * np.array([1.0, .95, 1.05]) * g.uniform(.9, 1.25)

        def bl(tt):
            a = lean + curl * u ** 1.5 + .07 * u * np.sin(3.3 * tt + ph) + .03 * u * np.sin(8.1 * tt + 2 * ph)
            dl = L / 21
            px = np.concatenate([[0], np.cumsum(np.sin(a[1:]) * dl)])
            pz = np.concatenate([[0], np.cumsum(np.cos(a[1:]) * dl)])
            C = np.stack([x + px, CAM[1] + d + .15 * px, z0 + pz], 1)
            hw = w * (1 - u ** 2.2) ** .8 + 1e-5
            sd = np.array([np.cos(az), np.sin(az), 0])
            V = np.empty((44, 3)); V[0::2] = C - sd * hw[:, None]; V[1::2] = C + sd * hw[:, None]
            return V.astype(np.float32)
        q = np.arange(21) * 2
        F = np.concatenate([np.stack([q, q + 1, q + 3], 1), np.stack([q, q + 3, q + 2], 1)]).astype(np.int32)
        fr.mesh(bl(t), bl(t + .5 / 24), F, 1, tuple(float(v) for v in col))


def actors(fr, R, k, k1):
    kit.place(fr, R, mom_pose(k), mom_pose(k1), lod=0, color=(.50, .020, .014), wear=.62, dirt=.42, burn=True, seed=12)
    kit.place(fr, R, baby_pose(k), baby_pose(k1), lod=0, color=(.66, .020, .013), wear=.06, dirt=.10, small=True, seed=5)


def background(fr, R, k, k1):
    P = np.stack([_BG[:, 0], _BG[:, 1], 0 * _BG[:, 0]], 1)
    n = len(P)
    a = motion.graze(np.full(n, 5 + k / 24.), _BG[:, 3], P, _BG[:, 2])
    b = motion.graze(np.full(n, 5 + k1 / 24.), _BG[:, 3], P, _BG[:, 2])
    kit.place(fr, R, a, b, lod=1, seed=40, bend=False)


def post(f):
    return dict(exposure=1.0, warp=0.0, sat=0.95, warm=0.0, contrast=1.18)
