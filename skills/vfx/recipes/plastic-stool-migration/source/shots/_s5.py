"""S5 三镜共用：下午逆光的天光、追逐的轨迹（固定步长积分，帧号定死结果）。"""
import numpy as np
from functools import lru_cache

SUN = (-0.52, 0.76, 0.40)


def light(rt, fr, amb=1.0):
    fr.sun(dir=SUN, color=(5.4, 4.2, 2.9), size_deg=0.7)
    fr.sky(zenith=(0.30, 0.43, 0.64), horizon=(0.66, 0.59, 0.48), glow=(1.1, 0.78, 0.45), glow_pow=9, cloud=0.25, amb=amb)


def ss(a, b, x):
    x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


HZ = 480
SH = .30          # 追逐这一镜快门开得短一点，不然甩镜时什么都糊没了
PRE = 0.0
DUR = 3.6
# ---- 小凳子：给朝向和速度的曲线，积分成路 ----
# 朝向：0 = 画面右(+x)，-90° = 朝镜头
T1, T2 = 0.98, 2.02      # 两次急转开始的时刻


def _speed(t):
    v = 9.6 * ss(-0.10, 0.62, t)
    v = v - 4.0 * ss(T1 - .16, T1 + .10, t) + 3.9 * ss(T1 + .22, T1 + .72, t)
    v = v - 4.6 * ss(T2 - .16, T2 + .10, t) + 3.4 * ss(T2 + .22, T2 + .75, t)
    return v


def _head(t):
    h = np.radians(-46.) + np.radians(5) * np.sin(3.1 * t)
    h = h + np.radians(-98.) * ss(T1, T1 + .42, t)
    h = h + np.radians(104.) * ss(T2, T2 + .42, t)
    return h


@lru_cache(None)
def sim():
    n = int(DUR * HZ) + 1
    t = np.arange(n) / HZ
    dt = 1. / HZ
    v = _speed(t); h = _head(t)
    p = np.zeros((n, 2)); p[0] = (-3.6, 58.0)
    d = np.stack([np.cos(h), np.sin(h)], 1) * v[:, None]
    p[1:] = p[0] + np.cumsum((d[1:] + d[:-1]) * .5 * dt, 0)
    w = np.gradient(h, dt)
    lean = np.clip(np.arctan2(v * w, 9.81) * .62, -.62, .62)      # 往弯里倒
    k = np.exp(-dt / .05)
    acc = np.gradient(v, dt)
    # ---- 转椅：看准了往前扑，转弯半径大，身子先转过去，轮子还在横着滑 ----
    cp = np.zeros((n, 2)); cv = np.zeros((n, 2)); cy = np.zeros(n); cw = np.zeros(n); slip = np.zeros(n); thr = np.zeros(n)
    u0 = np.array([np.cos(h[0]), np.sin(h[0])])
    cp[0] = p[0] - u0 * 5.6 + np.array([-u0[1], u0[0]]) * 1.1
    cy[0] = h[0] + .10
    for i in range(1, n):
        ti = t[i]
        lag = i - int(.10 * HZ)
        tgt = p[max(lag, 0)] + (d[max(lag, 0)] * .10)
        to = tgt - cp[i - 1]; dist = np.hypot(*to); to = to / max(dist, 1e-6)
        gap = np.hypot(*(p[i] - cp[i - 1]))
        vmax = 14.0 if gap > 2.2 else 11.5
        push = 33.0 * ss(.0, .10, ti)
        fwd = np.array([np.cos(cy[i - 1]), np.sin(cy[i - 1])])
        sp = np.hypot(*cv[i - 1]); vd = cv[i - 1] / max(sp, 1e-3)
        want = to * vmax - cv[i - 1]
        a = want * 7.0
        an = np.hypot(*a)
        lim = push * (.62 + .38 * max(0., float(fwd @ to)))
        if an > lim: a = a / max(an, 1e-6) * lim
        near = p[i] - cp[i - 1]; ng = np.hypot(*near)
        if ng < .95:                                             # 差一点就够着，永远差一点
            a = a - near / max(ng, 1e-6) * (0.95 - ng) * 260
        cv[i] = cv[i - 1] + a * dt
        cp[i] = cp[i - 1] + cv[i] * dt
        ta = np.arctan2(near[1], near[0])
        e = (ta - cy[i - 1] + np.pi) % (2 * np.pi) - np.pi
        cw[i] = cw[i - 1] + (e * 95. - cw[i - 1] * 9.5) * dt      # 欠阻尼，甩过头再回来
        cw[i] = np.clip(cw[i], -11, 11)
        cy[i] = cy[i - 1] + cw[i] * dt
        fwd = np.array([np.cos(cy[i]), np.sin(cy[i])])
        slip[i] = cv[i][1] * fwd[0] - cv[i][0] * fwd[1]            # 横着滑的速度，左为正
        thr[i] = np.hypot(*a)
    ca = np.gradient(cv, dt, axis=0)
    ker = np.hanning(int(.12 * HZ)); ker /= ker.sum()
    sm = lambda x: np.convolve(np.pad(x, (len(ker), len(ker)), 'edge'), ker, 'same')[len(ker):-len(ker)]
    ca = np.stack([sm(ca[:, 0]), sm(ca[:, 1])], 1)
    # 脚轮：拖在速度后头的欠阻尼小摆，五个各自不同
    rng = np.random.default_rng(77)
    cas = np.zeros((n, 5)); cr = np.zeros((n, 5))
    wn = rng.uniform(17, 27, 5); zt = rng.uniform(.10, .2, 5)
    cas[0] = np.arctan2(u0[1], u0[0]) - cy[0] + rng.uniform(-1, 1, 5)
    for i in range(1, n):
        sp = np.hypot(*cv[i]); g = min(sp / 3., 1.)
        va = np.arctan2(cv[i][1], cv[i][0]) - cy[i]
        e = (va - cas[i - 1] + np.pi) % (2 * np.pi) - np.pi
        cr[i] = cr[i - 1] + (e * wn ** 2 * g - 2 * zt * wn * cr[i - 1] + 60 * np.sin(t[i] * (31 + 7 * np.arange(5)) + np.arange(5) * 2.) * g) * dt
        cas[i] = cas[i - 1] + cr[i] * dt
    roll = np.cumsum(np.hypot(cv[:, 0], cv[:, 1])) * dt / .03
    # ---- 摄影师：慢半拍，过冲，拉回 ----
    gapv = np.hypot(*(p - cp).T)
    mix = np.clip(.34 + .08 * ss(1.2, 4., gapv) - .05 * ss(2.62, 2.95, t), 0, .46)[:, None]
    mid = p * (1 - mix) + cp * mix
    az = np.arctan2(mid[:, 0], mid[:, 1])
    cam = np.zeros(n); cd = 0.; cam[0] = az[0] - .003
    rate = np.gradient(az, dt)
    for i in range(1, n):
        j = max(i - int(.07 * HZ), 0)
        wn_, z_ = 12.0, .40
        cd += ((az[j] - cam[i - 1]) * wn_ ** 2 + 2 * z_ * wn_ * (rate[j] - cd)) * dt
        cam[i] = cam[i - 1] + cd * dt
    sep = np.abs(np.arctan2(p[:, 0], p[:, 1]) - np.arctan2(cp[:, 0], cp[:, 1]))
    fw = np.clip(sep / .60, np.radians(4.0), np.radians(6.8)); fov = np.zeros(n); fov[0] = np.radians(5.2)
    for i in range(1, n): fov[i] = fov[i - 1] + (fw[i] - fov[i - 1]) * dt / .15
    dist = sm(np.hypot(mid[:, 0], mid[:, 1]))
    return dict(t=t, p=p, v=v, h=h, w=w, lean=sm(lean), acc=sm(acc), cp=cp, cv=cv, cy=cy, cw=cw, slip=slip, ca=ca,
                cas=cas, roll=roll, cam=cam, dist=dist, fov=fov, gap=gapv, thr=thr, az=az, s=np.cumsum(v) * dt)


def at(key, t):
    a = sim()[key]
    x = np.clip(t * HZ, 0, len(a) - 1.001); i = int(x); f = x - i
    return a[i] * (1 - f) + a[i + 1] * f


# ---------------- 摆进画面 ----------------
SMALL = .55
BABY = 23


@lru_cache(None)
def _phase():
    import motion
    s = sim()
    return np.cumsum(motion.run_freq(s['v'], BABY, SMALL)) / HZ + .3


def stool_pose(t):
    import motion
    x = np.clip(t * HZ, 0, len(sim()['t']) - 2); i = int(x); u = x - i
    ph = _phase(); ph = ph[i] * (1 - u) + ph[i + 1] * u
    q = at('p', t)
    p = motion.run_pose(ph, max(at('v', t), .6), BABY, SMALL, float(at('lean', t)))
    yaw = float(at('h', t) + .10 * np.clip(at('w', t) * .3, -1, 1))
    return motion.place(p, np.array([[q[0], q[1], 0.]]), yaw, SMALL)


def stool_run(fr, R, t):
    import kit
    kit.place(fr, R, stool_pose(t), stool_pose(t + SH / 24), lod=0, small=True, seed=BABY)


def chase_state(t):
    q = at('cp', t); y = float(at('cy', t)); a = at('ca', t)
    f = np.array([np.cos(y), np.sin(y)]); af = float(a @ f); al = float(a[1] * f[0] - a[0] * f[1])
    sl = float(at('slip', t)); sp = float(np.hypot(*at('cv', t)))
    back = -.14 - .46 * float(ss(0, 6, sp)) + .010 * np.clip(-af, 0, 30) + .03 * np.sin(t * 41)
    lean = np.clip(al * .0115, -.24, .24) + .018 * np.sin(t * 47 + 1) * min(sp / 6, 1)
    pitch = np.clip(-af * .0045, -.10, .10) + .012 * np.sin(t * 53)
    base = y - .07 * float(at('cw', t)) + .15 * sl * .1
    return dict(pos=np.array([q[0], q[1], .012 * abs(np.sin(t * 37)) * min(sp / 8, 1)]), yaw=y, base=base, back=float(back), lift=.35,
                swivel=y + at('cas', t), roll=np.full(5, float(at('roll', t))) + np.arange(5) * 1.3, lean=float(lean), pitch=float(pitch))


def chair_run(fr, R, t):
    import props
    props.chair(fr, R, chase_state(t), chase_state(t + SH / 24))


def put_chair(fr, R, a, b):
    import props
    def st(s):
        return dict(pos=np.array([s['p'][0], s['p'][1], -.0]), yaw=s['yaw'] + s['swivel'], base=s['yaw'] + .3, back=-s['tilt'], lift=.05,
                    swivel=s['yaw'] + s['cas'], roll=np.full(5, s['roll']) + np.arange(5) * 1.3, lean=0., pitch=0.)
    props.chair(fr, R, st(a), st(b))


def trees(fr, R):
    import props
    P = np.array([[-34., 300., 0], [-9., 420., 0], [15., 330., 0], [38., 380., 0], [-62., 440., 0], [60., 460., 0], [3., 620., 0]])
    props.tree(fr, R, P, scale=np.array([1., 1.15, .85, 1.05, 1.2, 1.1, 1.3]), seed=5)
    r = np.random.default_rng(58)
    y = r.uniform(74, 210, 46); x = y * r.uniform(-.17, .17, 46)
    props.bush(fr, R, np.stack([x, y, 0 * x], 1), scale=r.uniform(.6, 1.5, 46), seed=6)


def lone(fr, R, k, D):
    """啃草 → 定住抬头 → 朝草丛（画面左后方）转过去。"""
    import kit, motion
    P = np.array([[0., D, 0.]]); yaw = np.radians(-28.)
    def pose(kk):
        t = kk / 24.
        g = motion.graze(t + 1.15, BABY, P, yaw, SMALL, 1.)
        a = motion.alert((kk - 10) / 24., np.radians(125.), P, yaw, SMALL, BABY, delay=.30)
        u = float(ss(9.0, 12.2, kk))
        q0, q1 = g['q'], a['q']
        q1 = np.where((q0 * q1).sum(-1, keepdims=True) < 0, -q1, q1)
        q = q0 * (1 - u) + q1 * u; q = q / np.linalg.norm(q, axis=-1, keepdims=True)
        return dict(pos=g['pos'] * (1 - u) + a['pos'] * u, q=q, legs=g['legs'] * (1 - u) + a['legs'] * u)
    kit.place(fr, R, pose(k), pose(k + .5), lod=0, small=True, seed=BABY)
