"""S6 三镜共用：整把凳子的合并网格、叠起来的大柱子、手摆小凳子和转椅。"""
import numpy as np
import rt

SUN = np.array([0.42, -0.78, 0.46]); SUN = SUN / np.linalg.norm(SUN)
SUNC = (5.2, 4.3, 3.1)
PITCH_Z = 0.135          # 套叠间距
RCOL = 1.95              # 大柱子半径
CELL = 0.372             # 一根小柱子占的格子


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def h01(*k):
    """确定性哈希 → 0..1，支持广播。"""
    x = np.uint64(1469598103934665603)
    out = None
    for v in k:
        v = np.asarray(v).astype(np.int64).astype(np.uint64)
        with np.errstate(over='ignore'):
            out = (v + np.uint64(0x9E3779B97F4A7C15)) if out is None else (out ^ (v + np.uint64(0x9E3779B97F4A7C15) + (out << np.uint64(6)) + (out >> np.uint64(2))))
            out = (out ^ (out >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
            out = (out ^ (out >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
            out = out ^ (out >> np.uint64(31))
    return (out >> np.uint64(11)).astype(np.float64) / float(1 << 53)


def qmul(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    w1, x1, y1, z1 = np.moveaxis(a, -1, 0); w2, x2, y2, z2 = np.moveaxis(b, -1, 0)
    return np.stack([w1*w2-x1*x2-y1*y2-z1*z2, w1*x2+x1*w2+y1*z2-z1*y2, w1*y2-x1*z2+y1*w2+z1*x2, w1*z2+x1*y2-y1*x2+z1*w2], -1)


def qax(ax, a):
    a = np.asarray(a, float); q = np.zeros(a.shape + (4,)); q[..., 0] = np.cos(a/2); q[..., 1+ax] = np.sin(a/2); return q


def quat(yaw, pitch=0., roll=0.):
    """pitch 正 = 前沿抬起来。"""
    return qmul(qmul(qax(2, yaw), qax(1, -np.asarray(pitch, float))), qax(0, roll))


def qmat(q):
    w, x, y, z = np.moveaxis(np.asarray(q, float), -1, 0)
    return np.stack([np.stack([1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y)], -1),
                     np.stack([2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x)], -1),
                     np.stack([2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)], -1)], -2)


def mats(pos, q, s=1.0):
    m = np.empty((len(pos), 3, 4), np.float32)
    s = np.broadcast_to(np.asarray(s, float), (len(pos),))
    m[:, :, :3] = qmat(q) * s[:, None, None]; m[:, :, 3] = pos
    return m


def reds(seed):
    """每把新旧深浅不同的红，线性。"""
    a, b, c = h01(seed, 11), h01(seed, 12), h01(seed, 13)
    base = np.stack([0.50 + .16*a, 0.022 + .022*b, 0.014 + .014*b], -1)
    fade = (c > .86)[..., None] * (.35 + .4*a)[..., None]                 # 晒褪色的
    pale = np.stack([.62+0*a, .13+0*a, .09+0*a], -1)
    dark = (c < .12)[..., None]
    col = base*(1-fade) + pale*fade
    return np.where(dark, col*np.array([.62, .7, .7]), col).astype(np.float32)


_whole = {}


def whole(R, lod=1):
    """站姿整把凳子合成一个网格，叠起来的不用动腿，一把一个实例。"""
    if lod in _whole and _whole[lod][0] is R:
        return _whole[lod][1]
    V, F, A = merged(lod)
    pid = R.mesh('s6_whole%d' % lod, V, F, 0, attr=A)
    _whole[lod] = (R, pid)
    return pid


def merged(lod):
    import kit
    return kit_merged(kit, lod)


def kit_merged(kit, lod):
    parts = [kit.seat_geo(lod)] + [(v + np.asarray(kit.HIPS[i], np.float32), f, a) for i in range(4) for v, f, a in [kit.leg_geo(lod, i)]]
    V, F, A, o = [], [], [], 0
    for v, f, a in parts:
        V.append(v); F.append(f + o); A.append(a); o += len(v)
    return np.concatenate(V).astype(np.float32), np.concatenate(F).astype(np.int32), np.concatenate(A).astype(np.float32)


# ---------- 摆凳子和转椅 ----------
def small(fr, R, p0, p1, seed=5):
    import kit
    kit.place(fr, R, p0, p1, lod=0, small=True, seed=seed)


def big(fr, R, p0, p1, i, lod=0):
    import kit
    kit.place(fr, R, p0, p1, lod=lod, seed=300+int(i))


def chair(fr, R, posf, yawf, g, back, lean=0., pitch=0., lift=.6, g0=-12.):
    """posf(g)、yawf(g)、back(g) 都是镜内帧号的函数。轮子方向和滚动由 props 按路程积分。"""
    import props
    f = lambda x: props.chair_track(lambda t: posf(t*24), lambda t: float(yawf(t*24)), x/24, back=float(back(x)), lean=lean, pitch=pitch, lift=lift, t0=g0/24)
    props.chair(fr, R, f(g), f(g+.5))


# ---------- 大柱子 ----------
def cols():
    """外圈两层小柱子的格位（x,y），中心对称的方格裁成圆。"""
    n = 8
    g = np.stack(np.meshgrid(np.arange(-n, n+1), np.arange(-n, n+1), indexing='ij'), -1).reshape(-1, 2)
    p = g * CELL
    k = np.arange(len(p))
    p = p + (np.stack([h01(k, 1), h01(k, 2)], -1) - .5) * .05
    r = np.hypot(p[:, 0], p[:, 1])
    m = r < RCOL
    return p[m], r[m]


P, RAD = cols()


def axis(z, t):
    """柱子中轴的歪扭和晃动，越高越大。返回 (…,2)。"""
    z = np.asarray(z, float)
    a = np.clip(z / 320., 0, 1.5) ** 1.4
    x = .25*np.sin(z*.021+.4) * np.clip(z/30, 0, 1) + .10*np.sin(z*.11) * np.clip(z/8, 0, 1) + 1.5*a*np.sin(2*np.pi*.33*t - z*.006)
    y = .25*np.sin(z*.017+2.) * np.clip(z/30, 0, 1) + .10*np.sin(z*.093+1.) * np.clip(z/8, 0, 1) + 1.1*a*np.sin(2*np.pi*.27*t - z*.007 + 1.3)
    return np.stack([x, y], -1)


def stack(fr, R, pid, topf0, topf1, t0, t1, zlo, zhi, center=(0., 0.), face=None, inner=.85, cone=None, landf=None, wear=None):
    """把 zlo..zhi 之间已经叠上去的凳子放进画面。topf(c) 给每根小柱子的高度数组。"""
    H0, H1 = topf0, topf1
    ci, zi = [], []
    for c in range(len(P)):
        if face is not None and RAD[c] > RCOL - inner and (P[c] @ face) / RAD[c] < -.25: continue
        k0 = max(0, int(np.ceil(zlo / PITCH_Z)))
        if RAD[c] < RCOL - inner: k0 = max(k0, int((H0.min() - 5) / PITCH_Z))      # 芯子里的只在顶上露头的地方才摆
        k1 = int(min(zhi, H0[c]) / PITCH_Z)
        if k1 > k0:
            k = np.arange(k0, k1); ci.append(np.full(len(k), c)); zi.append(k)
    if not ci: return 0
    c = np.concatenate(ci); k = np.concatenate(zi)
    s = c*100003 + k
    z = k * PITCH_Z
    if cone is not None:
        m = cone(np.stack([P[c, 0]+center[0], P[c, 1]+center[1], z], -1)); c, k, s, z = c[m], k[m], s[m], z[m]
    out = P[c] / np.maximum(RAD[c], .1)[:, None]
    bul = (.055*np.sin(z*.9 + c*1.7) + .035*np.sin(z*2.3 + c*.9))[:, None] * out                      # 柱壁不是光溜的圆筒
    jit = (np.stack([h01(s, 3), h01(s, 4)], -1) - .5) * .022
    yaw = np.floor(h01(s, 5)*4) * np.pi/2 + (h01(s, 6)-.5)*.16 + .03*np.sin(z*.7+c)
    q = qmul(quat(yaw), qmul(qax(0, (h01(s, 7)-.5)*.10), qax(1, (h01(s, 8)-.5)*.10)))
    base = P[c] + bul + jit + np.asarray(center)
    p0 = np.concatenate([base + axis(z, t0), z[:, None]], -1); p1 = np.concatenate([base + axis(z, t1), z[:, None]], -1)
    M0 = mats(p0, q); M1 = M0.copy(); M1[:, :, 3] = p1
    fr.add(pid, M0, M1, reds(s)*(.55+.8*h01(s, 15))[:, None].astype(np.float32), (.2+.6*h01(s, 9)).astype(np.float32), (.1+.5*h01(s, 10)**2).astype(np.float32), h01(s, 14).astype(np.float32))
    return len(c)


def core(fr, zlo, zhi, top, t0, t1, center=(0., 0.), r=1.15):
    """中间看不见的地方塞一根暗红的芯子，挡住从缝里漏过去的光。"""
    zhi = min(zhi, top - .6)
    if zhi - zlo < .2: return
    z = np.linspace(max(zlo, 0), zhi, 40); a = np.arange(16) * 2*np.pi/16
    ring = np.stack([np.cos(a), np.sin(a)], -1) * r + np.asarray(center)
    def V(t):
        ax = axis(z, t)
        return np.concatenate([np.repeat((ring[None] + ax[:, None]), 1, 0), np.broadcast_to(z[:, None, None], (40, 16, 1))], -1).reshape(-1, 3).astype(np.float32)
    i, j = np.meshgrid(np.arange(39), np.arange(16), indexing='ij'); i, j = i.ravel(), j.ravel(); j2 = (j+1) % 16
    F = np.concatenate([np.stack([i*16+j, i*16+j2, (i+1)*16+j2], -1), np.stack([i*16+j, (i+1)*16+j2, (i+1)*16+j], -1)]).astype(np.int32)
    fr.mesh(V(t0), V(t1), F, 8, (.10, .010, .007))


# ---------- 主角姿势 ----------
def pose(pos, yaw, pitch=0., roll=0., legs=None):
    return dict(pos=np.asarray(pos, float).reshape(1, 3), q=np.asarray(quat(yaw, pitch, roll), float).reshape(1, 4),
                legs=np.zeros((1, 4, 3)) if legs is None else np.asarray(legs, float).reshape(1, 4, 3))


def shiver(fr_no, amp=.03, seed=0):
    """发抖：四条腿不同步的细颤，腿尖撑着地。返回 legs、机身小偏移。"""
    L = np.zeros((4, 3))
    for i in range(4):
        w = 2*np.pi*(fr_no/24)*(8.3 + i*.9)
        L[i, 0] = amp*np.sin(w + i*2.1 + seed); L[i, 1] = .10 + amp*.8*np.sin(w*1.13 + i*1.3 + seed)
    return L
