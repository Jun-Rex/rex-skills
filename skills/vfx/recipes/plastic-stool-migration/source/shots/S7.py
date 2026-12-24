"""S7 收：夕阳，凳群吃草，小凳子靠着大凳子。866 帧集体僵住，931–945 小凳子偷偷一抬，950 切黑。
机位架死，画面只由帧号决定。相机在 (0,0,CAMZ) 朝 +Y 看，太阳在画面里、压着地平线。"""
import json, os, functools
import numpy as np
import rt, kit, field, props
try:
    import motion
except ImportError:
    motion = None

_J = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'timeline.json'), encoding='utf-8'))
FPS = _J['fps']
START = next(s['start'] for s in _J['shots'] if s['id'] == 'S7')
EV = _J['events']
FREEZE, B0, B1, BLACK = EV['freeze'], EV['blink_start'], EV['blink_end'], EV['black']

SPP = 5
CAMZ, FOV = 0.62, 15.0
HALF = np.tan(np.radians(FOV / 2))
PITCH = np.radians(-2.35)
SUN_AZ, SUN_EL = np.radians(-2.6), np.radians(0.40)
SMALL = 0.55
RED = (0.56, 0.028, 0.018)

# (画面横坐标 -1..1, 离镜头米, 朝向度, 走一段(开始帧, 走多少米) 或 None)。朝向 0=向右 90=背对镜头 180=向左
MAIN = [
    (-0.64,  9.4, 172, None), (-0.26, 13.0,  20, None), (0.90, 12.0, 205, None),
    (-0.92, 14.5,  -8, (774, 0.55)), (0.03, 18.5, 188, None), (0.60, 16.5,  35, None),
    (-0.50, 19.0, 150, None), (0.80, 21.5, 170, (800, 0.5)), (-0.16, 24.0,  -4, (752, 0.7)),
    (0.34, 26.0, 195, None), (-0.74, 26.5,  12, None), (0.97, 27.0, 160, None),
    (-0.36, 33.0, 200, None), (0.14, 35.0,  25, None), (0.68, 33.0, 183, (786, 0.6)),
    (-0.95, 36.0, 165, None), (-0.58, 42.0,  -15, None), (0.47, 45.0, 172, None),
    (-0.06, 49.0, 185, (760, 0.8)), (0.86, 48.0,  10, None), (-0.80, 54.0, 190, None),
]
N_FAR = 46


def _u(seed, k):
    return np.random.default_rng([seed, k]).random()


@functools.lru_cache(1)
def cast():
    """演员表：位置、朝向、颜色、节奏。固定种子，与帧无关。"""
    a = []
    # 主角两把：小的在最右最前，大的在它左后，侧面挨着
    a.append(dict(x=0.500, y=5.95, yaw=np.radians(212), seed=701, small=True, lod=0, walk=None,
                  color=(0.62, 0.026, 0.016), wear=.12, dirt=.18, burn=False))
    a.append(dict(x=0.232, y=6.20, yaw=np.radians(187), seed=702, small=False, lod=0, walk=None,
                  color=(0.50, 0.032, 0.020), wear=.62, dirt=.42, burn=True))
    for i, (sx, d, yaw, wk) in enumerate(MAIN):
        s = 720 + i
        r = np.random.default_rng(s)
        fade = r.random() ** 2
        c = np.array(RED) * (0.80 + 0.35 * r.random()) + fade * np.array([.03, .060, .042])
        a.append(dict(x=sx * d * HALF, y=d, yaw=np.radians(yaw), seed=s, small=(i in (5, 15)), lod=0 if d < 16 else 1,
                      walk=wk, color=tuple(c), wear=.25 + .6 * r.random(), dirt=.2 + .4 * r.random(), burn=False))
    r = np.random.default_rng(77)
    for i in range(N_FAR):
        d = 62 * (240 / 62) ** r.random()
        sx = r.uniform(-1.1, 1.1)
        fade = r.random() ** 2
        c = np.array(RED) * (0.80 + 0.35 * r.random()) + fade * np.array([.03, .060, .042])
        a.append(dict(x=sx * d * HALF, y=d, yaw=r.uniform(0, 2 * np.pi), seed=900 + i, small=False, lod=2,
                      walk=None, color=tuple(c), wear=.4, dirt=.3, burn=False))
    return a


def _q_yaw(a):
    return np.array([np.cos(a / 2), 0, 0, np.sin(a / 2)], np.float64)


def _qmul(a, b):
    w, x, y, z = a; W, X, Y, Z = b
    return np.array([w*W - x*X - y*Y - z*Z, w*X + x*W + y*Z - z*Y, w*Y - x*Z + y*W + z*X, w*Z + x*Y - y*X + z*W])


def _smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _comp(p):
    c = p.get('comp')
    return np.zeros((1, 4)) if c is None else np.asarray(c, float).reshape(-1, 4)


def _qv(q, v):
    """四元数转向量，(N,4) × (3,)。"""
    w, u = q[:, :1], q[:, 1:]
    c = np.cross(u, v) + w * v
    return v + 2 * np.cross(u, c)


def _mix(p, q, a, sc=1.0):
    """两个姿势插值，a=0 取 p。绕凳面中心插，脚不会乱甩。"""
    if a <= 0: return p
    if a >= 1: return q
    q0, q1 = np.asarray(p['q'], float).reshape(-1, 4), np.asarray(q['q'], float).reshape(-1, 4)
    q1 = np.where((q0 * q1).sum(1, keepdims=True) < 0, -q1, q1)
    qq = q0 * (1 - a) + q1 * a
    qq /= np.linalg.norm(qq, axis=1, keepdims=True)
    h = np.array([0, 0, .425 * sc])
    c = (np.asarray(p['pos'], float) + _qv(q0, h)) * (1 - a) + (np.asarray(q['pos'], float) + _qv(q1, h)) * a
    return dict(pos=c - _qv(qq, h), q=qq,
                legs=np.asarray(p['legs'], float).reshape(-1, 4, 3) * (1 - a) + np.asarray(q['legs'], float).reshape(-1, 4, 3) * a,
                comp=_comp(p) * (1 - a) + _comp(q) * a)


def _live(a, f):
    """没僵住之前的姿势：吃草，个别的慢慢走两步。返回世界坐标姿势。"""
    sd = a['seed']
    t = (f - START) / FPS + 40 * _u(sd, 1)
    if a['small']:
        am = 1.0
        if sd == 701:                                 # 小凳子：吃几口，抬起来，往妈妈身上一靠
            am = 1 - _smooth(786, 800, f)
        p = motion.graze(t, seed=sd, amount=am)
        if am < 1:
            k = _smooth(796, 822, f)
            br = np.sin(2 * np.pi * .42 * (f - START) / FPS)
            lean = motion._stand(1, np.array([.012, -.030 * k, .416 + .003 * br]), np.radians(1.5 + 1.2 * br - 3 * k),
                                 np.radians(6.5 * k + .5 * br), np.radians(3 * k))
            p = _mix(p, lean, 1 - am)
        return _world(p, a['x'], a['y'], a['yaw'], SMALL)
    x, y = a['x'], a['y']
    am = .72 + .28 * _u(sd, 2)
    if not a['walk']:
        return _world(motion.graze(t, seed=sd, amount=am), x, y, a['yaw'], 1.0)
    f0, dist = a['walk']; v = .42
    dur = dist / v * FPS
    k = _smooth(f0 - 9, f0 + 3, f) * (1 - _smooth(f0 + dur - 3, f0 + dur + 10, f))
    s = np.clip((f - f0) / dur, 0, 1)
    x += np.cos(a['yaw']) * (s - .5) * dist; y += np.sin(a['yaw']) * (s - .5) * dist
    p = motion.graze(t, seed=sd, amount=am * (1 - k))
    if k > 0:
        w = motion.walk(s * dur / FPS, speed=v, seed=sd, head=np.radians(-6))
        w['pos'] = np.array(w['pos'], float); w['pos'][:, 0] -= s * dist     # 往前的位移上面已经给了
        p = _mix(p, w, k)
    return _world(p, x, y, a['yaw'], 1.0)


def _world(p, x, y, yaw, sc):
    q = np.asarray(p['q'], float).reshape(-1, 4)[0]
    o = np.asarray(p['pos'], float).reshape(-1, 3)[0] * sc
    c, s = np.cos(yaw), np.sin(yaw)
    pos = np.array([x + c * o[0] - s * o[1], y + s * o[0] + c * o[1], o[2]])
    return dict(pos=pos[None], q=_qmul(_q_yaw(yaw), q)[None], legs=np.asarray(p['legs'], float).reshape(-1, 4, 3),
                comp=_comp(p))


@functools.lru_cache(256)
def _still(i):
    """僵住以后的标准站姿，位置就是 866 帧那一刻站的地方。"""
    a = cast()[i]
    d = a['walk'][1] / 2 if a['walk'] else 0.0        # 走过两步的停在终点
    return _world(motion.attention(), a['x'] + np.cos(a['yaw']) * d, a['y'] + np.sin(a['yaw']) * d, a['yaw'], 1.0)


def pose(i, f):
    a = cast()[i]
    if f <= FREEZE:
        return _live(a, f)
    st = _still(i)
    if f < FREEZE + 2:                                # 两帧之内啪地立正，前快后定
        return _mix(_live(a, FREEZE), st, 1 - (1 - (f - FREEZE) / 2) ** 2.2, SMALL if a['small'] else 1.0)
    if i == 0 and B0 <= f <= B1:
        return _world(motion.blink((f - B0) / FPS, T=(B1 - B0) / FPS, deg=13.), st['pos'][0, 0], st['pos'][0, 1], a['yaw'], SMALL)
    return st


def grass_mask(x, y):
    """草矮，主角脚边被踩过；镜头左下角留几丛高一点的虚影。"""
    m = 0.75 + 0.35 * np.sin(x * 1.7 + 1.3 * np.sin(y * .9)) * np.sin(y * 1.1 + x * .6)
    for a in cast()[:2]:
        d2 = (x - a['x']) ** 2 + ((y - a['y']) * .8) ** 2
        m = m * (1 - 0.72 * np.exp(-d2 / (2 * 0.22 ** 2)))
    lane = (np.abs(x - 0.36) < 0.42) & (y < 5.9)      # 主角到镜头之间压低，别挡腿
    return np.where(lane, m * 0.42, m)


def build(R, f):
    fr = rt.Frame((f - START) / FPS)
    cam = np.array([0.0, 0.0, CAMZ])
    def look(ff):
        a, b = rt.shake(ff, 0.010, 71)                # 三脚架，只剩一点点风
        return cam + np.array([np.sin(a), np.cos(a), np.tan(PITCH + b)])
    fr.cam(cam, look(f), FOV, look1=look(f + .5), focus=6.00, fstop=16, lens_mm=300)
    d = np.array([np.sin(SUN_AZ) * np.cos(SUN_EL), np.cos(SUN_AZ) * np.cos(SUN_EL), np.sin(SUN_EL)])
    fr.sun(dir=tuple(d), color=(9.0, 4.3, 1.55), size_deg=1.1)
    fr.sky(zenith=(.15, .17, .25), horizon=(.52, .27, .125), glow=(.80, .34, .09), glow_pow=14, cloud=.35, amb=1.0)
    fr.fog(density=0.0011, height=18, glow=.6)
    fr.far(1500)
    world(fr, R, f, cam, look(f))
    for i, a in enumerate(cast()):
        kit.place(fr, R, pose(i, f), pose(i, f + .5), a['lod'], a['color'], a['wear'], a['dirt'],
                  burn=a['burn'], small=a['small'], scale=None, seed=a['seed'])
    return fr


@functools.lru_cache(1)
def _acacia():
    """平顶金合欢的剪影，高约 6.8 米：压扁的树冠团加几根斜枝。"""
    r = np.random.default_rng(12); V, F, o = [], [], 0
    u, w = np.meshgrid(np.linspace(0, np.pi, 9), np.linspace(0, 2 * np.pi, 15)[:-1], indexing='ij')
    ball = np.stack([np.sin(u) * np.cos(w), np.sin(u) * np.sin(w), np.cos(u)], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(8), np.arange(14), indexing='ij'); k = (j + 1) % 14
    bf = np.concatenate([np.stack([i*14+j, i*14+14+j, i*14+14+k], -1).reshape(-1, 3), np.stack([i*14+j, i*14+14+k, i*14+k], -1).reshape(-1, 3)])
    def tube(p, q, a, b):
        n = np.linspace(0, 1, 6)[:, None]; c = p + (q - p) * n + np.array([0, 0, 1.]) * (-.35 * np.sin(np.pi * n))
        g = np.linspace(0, 2 * np.pi, 9)[:-1]; R_ = (a + (b - a) * n)[:, :, None]
        P = c[:, None] + R_ * np.stack([np.cos(g), np.sin(g), 0 * g], -1)[None]
        ii, jj = np.meshgrid(np.arange(5), np.arange(8), indexing='ij'); kk = (jj + 1) % 8
        return P.reshape(-1, 3), np.concatenate([np.stack([ii*8+jj, ii*8+kk, ii*8+8+kk], -1).reshape(-1, 3), np.stack([ii*8+jj, ii*8+8+kk, ii*8+8+jj], -1).reshape(-1, 3)])
    fork = np.array([.2, 0, 2.2]); parts = [tube(np.array([0, 0, -.2]), fork, .30, .20)]
    for x in np.linspace(-4.6, 4.9, 15):
        c = np.array([x + r.uniform(-.2, .2), r.uniform(-2, 2), 6.0 + r.uniform(-.28, .30) - .018 * x * x])
        parts.append((c + ball * np.array([r.uniform(.8, 1.35), 1.3, r.uniform(.26, .46)]), bf))
        if r.random() < .55: parts.append(tube(fork, c, .13, .05))
    for v, f in parts:
        V.append(v); F.append(f + o); o += len(v)
    return np.concatenate(V).astype(np.float32), np.concatenate(F).astype(np.int32)


def world(fr, R, f, cam, look):
    t = (f - START) / FPS
    field.ground(fr, R)
    field.grass(fr, R, cam, look, FOV, t, density=1, height=.17, rmax=600, mask=grass_mask, color=(.42, .30, .12))
    field.fg_blades(fr, R, cam, look, FOV, t, seed=7, n=8, cover=.20, d=(.6, 1.1), side='left', color=(.20, .13, .05))
    d = 330.                                          # 远处一棵金合欢，半挡着太阳边上
    v, F = _acacia()                                  # 实心剪影：碎叶子在虚焦里会起麻点
    M = rt.T(-0.52 * d * HALF, d, 0.)
    fr.add(R.mesh('s7_acacia', v, F, 8), M, M, color=(.035, .032, .014), wear=0, dirt=0)


def post(f):
    return dict(exposure=1.0, warp=.25, warp_y=(.18, .30), sat=1.0, warm=.10, contrast=1.05,
                fade=1.0 if f >= BLACK else 0.0)
