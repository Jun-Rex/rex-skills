"""S2b 俯冲：114 帧一镜到底。高空的红色大河 -> 俯冲 -> 贴着凳群跟跑 -> 一把凳子擦镜头接切。
凳子用「河流坐标」(s 顺流, d 横向) 生成一次，跟着时间顺流走；土丘把流线推开，镜头近处推开一条窄道。"""
import json, os, hashlib
import numpy as np
import rt, kit
try:
    import field
except Exception:
    field = None
try:
    import motion
except Exception:
    motion = None

def SPP(f):
    fl = f - F0
    return 9 if fl < 40 else (7 if fl < 80 else 8)

_TT = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'timeline.json'), encoding='utf-8'))
F0, F1 = [(s['start'], s['end']) for s in _TT['shots'] if s['id'] == 'S2b'][0]
NHERD = int(_TT['herd_count'])
NF = F1 - F0
V = 9.0                       # 凳群速度 米/秒
S_MIN, S_MAX = -60.0, 5600.0
SUN_AZ, SUN_EL = np.radians(46.0), np.radians(12.0)
SUN = np.array([np.cos(SUN_AZ) * np.cos(SUN_EL), np.sin(SUN_AZ) * np.cos(SUN_EL), np.sin(SUN_EL)])

# ---------- 小工具 ----------
def sst(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

def _hash2(ix, iy, k):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + k * 974634777) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffffff) / float(0xffffff)

def vnoise(x, y, k=0):
    x = np.asarray(x, float); y = np.asarray(y, float)
    ix = np.floor(x); iy = np.floor(y); fx = x - ix; fy = y - iy
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    ix = ix.astype(np.int64); iy = iy.astype(np.int64)
    a = _hash2(ix, iy, k); b = _hash2(ix + 1, iy, k); c = _hash2(ix, iy + 1, k); d = _hash2(ix + 1, iy + 1, k)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

def fbm(x, y, k=0, o=3):
    r = 0; a = 0.5; n = 0
    for i in range(o):
        r = r + a * vnoise(x * 2 ** i, y * 2 ** i, k + i * 17); n += a; a *= 0.5
    return r / n

# ---------- 河道中线 ----------
_ds = 2.0
_S = np.arange(S_MIN - 100, S_MAX + 400, _ds)
def _heading(s):
    # 近处(300..620)几乎朝 +X，远处左右大弯
    far = sst(520, 1300, s)
    near = 1 - sst(60, 330, s)
    return far * (0.62 * np.sin((s - 560) / 430.0)) + near * 0.30 * np.sin((s - 330) / 150.0)
_TH = _heading(_S)
_CX = np.cumsum(np.cos(_TH)) * _ds; _CY = np.cumsum(np.sin(_TH)) * _ds
_i0 = np.argmin(np.abs(_S)); _CX -= _CX[_i0]; _CY -= _CY[_i0]

# 土丘：s, d, 沿流半径, 横向半径, 高
MOUNDS = [(300., 34., 46., 25., 13.), (560., -62., 50., 27., 12.), (900., 20., 70., 42., 24.),
          (1330., -40., 80., 40., 24.), (1900., 45., 120., 60., 36.), (2700., -20., 150., 70., 44.)]
# 支流：并入的 s，横移的起点（负 = 右侧），展开长度
BRANCH = [(0, 0, 1), (430., -210., 420.), (980., 260., 560.), (1750., -330., 760.), (2500., 420., 900.)]

def frame_at(s):
    x = np.interp(s, _S, _CX); y = np.interp(s, _S, _CY); th = np.interp(s, _S, _TH)
    return x, y, th

def warp_d(s, d, br, eg=None):
    d = np.array(d, float)
    for b in range(1, len(BRANCH)):
        m = br == b
        if m.any():
            sm, off, L = BRANCH[b]
            q = np.clip((sm - s[m]) / L, 0, 1.6)
            d[m] += off * q * q * (1.6 - 0.6 * np.minimum(q, 1)) + 0.10 * off * np.sin(q * 7.0 + b) * sst(0, 0.4, q)
    for (ms, md, rs, rd, h) in MOUNDS:
        g = np.exp(-((s - ms) / (rs * 1.25)) ** 2)
        k = g > 1e-3
        if k.any():
            e = d[k] - md
            ae = np.abs(e); rr = rd * (1.1 if eg is None else eg[k])
            d[k] = md + np.where(e >= 0, 1, -1) * (ae + rr * g[k] * np.exp(-ae / (2.1 * rd)))
    return d

def to_world(s, d):
    x, y, th = frame_at(s)
    return x - np.sin(th) * d, y + np.cos(th) * d, th

_MW = []
for (ms, md, rs, rd, h) in MOUNDS:
    x, y, th = to_world(np.array([ms]), np.array([md])); _MW.append((x[0], y[0], th[0], rs, rd, h))

def height(x, y):
    z = np.zeros(np.broadcast(x, y).shape)
    for i, (mx, my, th, rs, rd, h) in enumerate(_MW):
        dx = x - mx; dy = y - my
        a = (dx * np.cos(th) + dy * np.sin(th)) / rs; b = (-dx * np.sin(th) + dy * np.cos(th)) / rd
        r = np.sqrt(a * a + b * b)
        r = r * (0.88 + 0.24 * fbm(x / 17., y / 17., 40 + i))
        z = z + h * (1 - sst(0.05, 1.0, r)) * (0.8 + 0.4 * fbm(x / 9., y / 9., 60 + i))
    return z

# ---------- 凳群（一次生成） ----------
_H = None
def half_width(s):
    return 62 + 26 * np.sin(s / 260.0 + 0.6) + 18 * np.sin(s / 97.0) + 0.045 * np.maximum(s, 0)

def herd():
    global _H
    if _H is not None: return _H
    cf = os.path.join(os.environ.get('S', os.path.expanduser('~/.stool-tools')), 's2b_herd_%s.npz' % hashlib.md5(open(__file__, 'rb').read().split(b'# ---------- \xe9\x95\x9c\xe5\xa4\xb4')[0]).hexdigest()[:10])
    try:
        z = np.load(cf); _H = {k: z[k] for k in z.files}; return _H
    except Exception: pass
    rng = np.random.default_rng(20260)
    a = 0.80
    S_, D_, B_, W_ = [], [], [], []
    # 主河
    ns = int((S_MAX - S_MIN) / a); nd = int(700 / a)
    s = (S_MIN + (np.arange(ns) + 0.5) * a)[:, None] + np.zeros((1, nd))
    d = ((np.arange(nd) + 0.5) * a - 350)[None, :] + (np.arange(ns) % 2)[:, None] * a * 0.5
    s = (s + rng.uniform(-.24, .24, s.shape)).ravel(); d = (d + rng.uniform(-.24, .24, d.shape)).ravel()
    hw = half_width(s)
    edge = 1 - sst(0.72, 1.06, np.abs(d) / hw + 0.34 * (fbm(s / 38., d / 15., 1) - 0.5))
    lump = 0.35 + 0.65 * sst(0.30, 0.56, fbm(s / 34., d / 13., 5))
    lane = 0.55 + 0.45 * sst(0.25, 0.5, vnoise(s / 90., d / 5.0, 9))
    strag = 0.011 * np.exp(-np.maximum(np.abs(d) - hw, 0) / 22.)
    rho = np.maximum(edge * lump * lane, strag) / (1 + np.maximum(s - 1500, 0) / 2200.)
    # 镜头贴地要走的那一段，把队伍填密
    rho = np.maximum(rho, 1.6 * sst(215, 265, s) * (1 - sst(395, 470, s)) * (1 - sst(16, 36, np.abs(d - 2))))
    S_.append(s); D_.append(d); B_.append(np.zeros(len(s), np.int8)); W_.append(rho)
    # 支流
    for b in range(1, len(BRANCH)):
        sm, off, L = BRANCH[b]; w = 26 if b < 3 else 40
        side = np.sign(off)
        ns = int(1.55 * L / a); nd = int(2 * w * 1.6 / a)
        s = (sm - (np.arange(ns) + 0.5) * a)[:, None] + np.zeros((1, nd))
        d = ((np.arange(nd) + 0.5) * a - w * 1.6)[None, :] + np.zeros((ns, 1))
        s = (s + rng.uniform(-.24, .24, s.shape)).ravel(); d = (d + rng.uniform(-.24, .24, d.shape)).ravel()
        ww = w * (0.55 + 0.6 * vnoise(s / 70., s * 0, 70 + b))
        rho = (1 - sst(0.6, 1.1, np.abs(d) / ww + 0.5 * (fbm(s / 22., d / 9., 30 + b) - 0.5))) * (0.3 + 0.7 * sst(.3, .55, fbm(s / 24., d / 10., 80 + b)))
        rho = np.maximum(rho, 0.01 * np.exp(-np.maximum(np.abs(d) - ww, 0) / 9.)) * (1 - sst(sm - 40, sm, s))
        S_.append(s); D_.append(d + side * 52); B_.append(np.full(len(s), b, np.int8)); W_.append(rho * 0.9)
    s = np.concatenate(S_); d = np.concatenate(D_); br = np.concatenate(B_); w = np.concatenate(W_)
    u = rng.random(len(s))
    key = w / np.maximum(u, 1e-6)
    n = min(NHERD, int((w > 0).sum()))
    pick = np.argpartition(-key, n - 1)[:n]
    pick = pick[np.argsort(s[pick], kind='stable')]
    _H = dict(s=s[pick].astype(np.float64), d=d[pick].astype(np.float64), br=br[pick],
              u=rng.random(n), ph=rng.random(n) * 2 * np.pi, w=rng.uniform(0.5, 1.1, n),
              amp=rng.uniform(0.02, 0.11, n), seed=rng.integers(1, 2 ** 30, n))
    q0 = _H['s']
    _H['eg'] = (0.72 + 0.75 * fbm(q0 / 13., _H['d'] / 40., 91)).astype(np.float32)
    tmp = cf + '.%d.npz' % os.getpid()
    try: np.savez(tmp, **_H); os.replace(tmp, cf)
    except Exception: pass
    return _H

def flow(H, idx, t, cs=None, cd=None, wlane=0.0):
    """第 idx 把在 t 秒的世界位置。cs,cd 是镜头的河流坐标，wlane 是让道半宽。"""
    d0 = H['d'][idx]; ph = H['ph'][idx]; w = H['w'][idx]
    v = V * (1 + 0.05 * np.cos(d0 / 38.0))
    s = H['s'][idx] + v * t + H['amp'][idx] * np.sin(ph + w * 2 * np.pi * t)
    d = d0 + H['amp'][idx] * 0.7 * np.sin(1.7 * ph + w * 5.1 * t)
    d = warp_d(s, d, H['br'][idx], H['eg'][idx])
    if wlane > 1e-3:
        r = s - cs
        g = np.where(r > 0, np.exp(-(r / 5.5) ** 2), np.exp(-(r / 3.0) ** 2))
        k = np.nonzero(g > 1e-3)[0]
        if len(k):
            # 往哪边让，由镜头追上它那一刻它在哪边定死，中途不换边
            tp = np.interp(H['s'][idx][k], _pass()[0], _pass()[1])
            dp = warp_d(H['s'][idx][k] + v[k] * tp, d0[k], H['br'][idx][k], H['eg'][idx][k])
            side = np.where(dp >= D_LOW, 1, -1)
            e = np.maximum((d[k] - cd) * side, 0)
            d[k] += side * wlane * g[k] * np.exp(-e / 1.6)
    x, y, th = to_world(s, d)
    return x, y, th, s, d

# ---------- 镜头路径 ----------
D_LOW = 2.5      # 贴地段镜头的横向位置
_PS = None
def _pass():
    """凳子出发位置 -> 镜头追上它的时刻"""
    global _PS
    if _PS is None:
        f = np.linspace(0, NF + 10, 500); _PS = (S_START + np.interp(f, _ft, _xt) - V * f / 24.0, f / 24.0)
    return _PS
def _key(f, ks, vs):
    """单调三次插值（两端平），密采样再轻微平滑，保证没有折点。"""
    xs = np.linspace(-20, NF + 20, 1401)
    v = np.interp(xs, ks, vs)
    g = np.exp(-(np.arange(-90, 91) / 45.0) ** 2 * 1.2); g /= g.sum()
    vv = np.convolve(np.pad(v, 90, mode='edge'), g, 'valid')
    vv = np.convolve(np.pad(vv, 90, mode='edge'), g, 'valid')
    return float(np.interp(f, xs, vv))

HLOW = 0.37
_ft = np.linspace(-10, NF + 10, 2689)
def _vel(f):     # 顺流速度 米/秒
    return 20 + 128 * sst(4, 40, f) * (1 - sst(44, 88, f)) - 4.5 * sst(84, 98, f)
_xt = np.concatenate([[0], np.cumsum(0.5 * (_vel(_ft[1:]) + _vel(_ft[:-1])) * np.diff(_ft) / 24.0)])
_xt -= np.interp(0, _ft, _xt)
S_START = 40.0

def cam(fl):
    """fl 本镜内帧号（可带小数）-> 位置、朝向、横滚、视角、河流坐标"""
    s = S_START + float(np.interp(fl, _ft, _xt))
    g = 1 - np.clip((fl + 4) / 90.0, 0, 1)
    q = 1 - g; q = q * q * q * (q * (6 * q - 15) + 10)
    h = HLOW + 180.0 * (1 - q) ** 1.75
    d = _key(fl, [0, 20, 44, 64, 114], [-74, -66, -32, D_LOW, D_LOW])
    x, y, th = to_world(np.array([s]), np.array([d]))
    x = x[0]; y = y[0]; th = th[0]
    pitch = _key(fl, [0, 18, 44, 66, 84, 114], [-15.6, -19, -28.5, -17, -2.6, 0.6])
    yaw = _key(fl, [0, 22, 50, 80, 114], [15, 13, 3, 0, 4.5])
    roll = _key(fl, [0, 24, 46, 70, 90, 114], [-3.5, -6.5, -9, 5.0, 1.5, -1.8])
    fov = _key(fl, [0, 40, 80, 114], [60, 64, 74, 76])
    # 无人机细微漂移
    t = fl / 24.0
    pitch += 0.22 * np.sin(2 * np.pi * 0.9 * t + 1) + 0.10 * np.sin(2 * np.pi * 2.3 * t)
    yaw += 0.30 * np.sin(2 * np.pi * 0.7 * t) + 0.12 * np.sin(2 * np.pi * 1.9 * t + 2)
    roll += 0.45 * np.sin(2 * np.pi * 0.6 * t + 0.5) + 0.25 * np.sin(2 * np.pi * 1.7 * t)
    low = sst(74, 90, fl)       # 贴地以后气流更颠
    h += low * (0.035 * np.sin(2 * np.pi * 1.6 * t) + 0.018 * np.sin(2 * np.pi * 3.7 * t + 1))
    pitch += low * 0.35 * np.sin(2 * np.pi * 3.3 * t + .4)
    zg = float(height(np.array([x]), np.array([y]))[0])
    a = np.radians(np.degrees(th) + yaw); p = np.radians(pitch)
    pos = np.array([x, y, max(h, zg + 0.37)])
    dirv = np.array([np.cos(a) * np.cos(p), np.sin(a) * np.cos(p), np.sin(p)])
    return pos, dirv, np.radians(roll), fov, s, d, h

# ---------- 静态布景 ----------
_G = {}
def scatter(name, n, seed, clear=1.0):
    """河外的草丛、灌木、树的固定位置（世界坐标），避开凳河。"""
    if name in _G: return _G[name]
    rng = np.random.default_rng(seed)
    # 沿镜头前方的扇形按距离撒：近密远疏
    r = 60 + 2600 * rng.random(n) ** (1.7 if name == 'tuft' else 1.1)
    a = rng.uniform(-0.95, 0.95, n) + 0.05
    x = -20 + r * np.cos(a); y = -70 + r * np.sin(a)
    k = river_mask(x, y) < 0.18
    if name == 'tuft': k &= fbm(x / 60., y / 60., 3) + 0.25 * rng.random(n) > 0.42
    else: k &= height(x, y) < 1e9
    _G[name] = (x[k], y[k], rng.random(k.sum()), rng.random(k.sum()))
    return _G[name]

_RM = None
RM_EXT = (-400., -1500., 4600., 1500.); RM_C = 5.0
def _river_grid():
    """把凳群密度累到 5 米网格上：尘土和草的避让都用它。"""
    global _RM
    if _RM is None:
        H = herd()
        nx = int((RM_EXT[2] - RM_EXT[0]) / RM_C); ny = int((RM_EXT[3] - RM_EXT[1]) / RM_C)
        x, y, *_ = flow(H, slice(None), 2.0)
        g, _, _ = np.histogram2d(y, x, bins=(ny, nx), range=((RM_EXT[1], RM_EXT[3]), (RM_EXT[0], RM_EXT[2])))
        g = np.clip(g / (RM_C ** 2 * 1.1), 0, 1)
        def blur(a, n):
            for _ in range(n):
                a = (np.pad(a, 1, mode='edge')[1:-1, :-2] + 2 * a + np.pad(a, 1, mode='edge')[1:-1, 2:]) / 4
                a = (np.pad(a, 1, mode='edge')[:-2, 1:-1] + 2 * a + np.pad(a, 1, mode='edge')[2:, 1:-1]) / 4
            return a
        _RM = (blur(g, 2).astype(np.float32), blur(g, 14).astype(np.float32))
    return _RM

def river_mask(x, y):
    g = _river_grid()[0]
    i = np.clip(((np.asarray(x) - RM_EXT[0]) / RM_C).astype(int), 0, g.shape[1] - 1)
    j = np.clip(((np.asarray(y) - RM_EXT[1]) / RM_C).astype(int), 0, g.shape[0] - 1)
    return g[j, i]

def tuft_mesh(R):
    """一丛枯草：20 片弯叶，直径约 1.6 米，高 0.5。"""
    rng = np.random.default_rng(5); Vv = []; Ff = []
    for i in range(26):
        a = rng.uniform(0, 2 * np.pi); r = 0.75 * np.sqrt(rng.random()); b = rng.uniform(0, 2 * np.pi)
        o = np.array([r * np.cos(a), r * np.sin(a), 0]); w = np.array([-np.sin(b), np.cos(b), 0]) * rng.uniform(.05, .11)
        l = np.array([np.cos(b), np.sin(b), 0]) * rng.uniform(.08, .3); h = rng.uniform(.28, .56)
        k = len(Vv)
        Vv += [o - w, o + w, o + l * .4 + w * .7 + [0, 0, h * .6], o + l * .4 - w * .7 + [0, 0, h * .6], o + l + [0, 0, h]]
        Ff += [[k, k + 1, k + 2], [k, k + 2, k + 3], [k + 3, k + 2, k + 4]]
    return R.mesh('s2b_tuft', np.array(Vv, np.float32), np.array(Ff, np.int32), 1)

def ground(R):
    """地面 + 土丘：近密远疏的大网格。"""
    if 'gm' in _G: return _G['gm']
    out = []
    n = 2
    x = np.array([-3000., 12000.]); y = np.array([-9000., 9000.])
    X, Y = np.meshgrid(x, y); Vv = np.stack([X, Y, X * 0], -1).reshape(-1, 3)
    out.append((R.mesh('s2b_flat', Vv.astype(np.float32), np.array([[0, 1, 3], [0, 3, 2]], np.int32), 2), None))
    for i, (mx, my, th, rs, rd, h) in enumerate(_MW):
        m = 121; u = np.linspace(-1.35, 1.35, m)
        A, B = np.meshgrid(u * rs, u * rd)
        X = mx + A * np.cos(th) - B * np.sin(th); Y = my + A * np.sin(th) + B * np.cos(th)
        Z = height(X, Y) - 0.02
        Vv = np.stack([X, Y, Z], -1).reshape(-1, 3)
        j, k = np.meshgrid(np.arange(m - 1), np.arange(m - 1)); q = (k * m + j).ravel()
        Ff = np.concatenate([np.stack([q, q + 1, q + m + 1], 1), np.stack([q, q + m + 1, q + m], 1)])
        out.append((R.mesh('s2b_mound%d' % i, Vv.astype(np.float32), Ff.astype(np.int32), 2), None))
    _G['gm'] = out
    return out

def _mats(x, y, z, yaw, sc, sz=None):
    c = np.cos(yaw) * sc; s = np.sin(yaw) * sc; M = np.zeros((len(x), 3, 4), np.float32)
    M[:, 0, 0] = c; M[:, 0, 1] = -s; M[:, 1, 0] = s; M[:, 1, 1] = c; M[:, 2, 2] = sc if sz is None else sz
    M[:, 0, 3] = x; M[:, 1, 3] = y; M[:, 2, 3] = z
    return M

def in_view(x, y, z, pos, dirv, fov, margin=1.12):
    r = np.array([dirv[1], -dirv[0], 0]); r /= np.linalg.norm(r); up = np.cross(r, dirv)
    dx = x - pos[0]; dy = y - pos[1]; dz = z - pos[2]
    w = dx * dirv[0] + dy * dirv[1] + dz * dirv[2]
    a = dx * r[0] + dy * r[1]; b = dx * up[0] + dy * up[1] + dz * up[2]
    T = np.tan(np.radians(fov / 2)) * margin
    diag = np.hypot(a, b) < (w * T * 1.16 + 3.0)
    return (w > -1.5) & diag & (np.abs(a) < w * T * 1.08 + 3.5)

D_FULL = 420.0      # 这个距离以内一把不少；更远的按固定抽签减量、个头相应补大
LO = np.float32

def stools(fr, R, fl, C0):
    H = herd()
    pos, dirv, roll, fov, cs, cd, h = C0
    t = fl / 24.0; dt = 0.5 / 24.0
    # 先按顺流坐标粗裁，再抽签减量
    s_now = H['s'] + V * t
    dist = np.sqrt((s_now - cs) ** 2 + h * h)
    keep = (s_now > cs - 14 - 0.1 * h) & (H['u'] < (D_FULL / np.maximum(dist, D_FULL)) ** 1.7)
    if h < 3: keep &= (dist < 260) | (H['u'] < 0.25 * (260 / dist) ** 1.4)
    idx = np.nonzero(keep)[0]
    wl = 0.42 * float(1 - sst(0.6, 1.6, h))
    x, y, th, s, d = flow(H, idx, t, cs, cd, wl)
    if h > 3:
        k = in_view(x, y, 0.2, pos, dirv, fov)
    else:
        near = np.hypot(x - pos[0], y - pos[1]) < 7
        k = in_view(x, y, 0.2, pos, dirv, fov, 1.25) | near
        r = s - cs; e = np.abs(d - cd)
        k &= ~((np.abs(r) < 0.34) & (e < 0.30))        # 镜头体积内的不要
    idx = idx[k]; x = x[k]; y = y[k]; th = th[k]
    c1 = cam(fl + 0.5)
    x1, y1, th1, s1, d1 = flow(H, idx, t + dt, c1[4], c1[5], wl)
    yaw = np.arctan2(y1 - y, x1 - x)
    sp = np.clip(np.hypot(x1 - x, y1 - y) / dt, 6.0, 13.0)
    yaw = np.where(np.abs((yaw - th + np.pi) % (2 * np.pi) - np.pi) < 0.6, yaw, th)
    dd = np.sqrt((x - pos[0]) ** 2 + (y - pos[1]) ** 2 + pos[2] ** 2)
    p = np.minimum((D_FULL / np.maximum(dd, D_FULL)) ** 1.7, 1)
    if h < 3: p = np.where(dd < 260, 1, np.minimum(p, 0.25 * (260 / np.maximum(dd, 260)) ** 1.4))
    sc = np.minimum(p ** -0.42, 3.2) * (1 + 0.65 * sst(45, 230, dd))
    z = height(x, y) if h > 1.0 else height(x, y)
    P = np.stack([x, y, z], 1).astype(LO)
    return P, yaw.astype(LO), sp.astype(LO), H['seed'][idx], sc.astype(LO), dd

def build(R, f):
    fl = float(f - F0)
    t = fl / 24.0
    fr = rt.Frame(t)
    C0 = cam(fl); C1 = cam(fl + 0.5)
    pos, dirv, roll, fov, cs, cd, h = C0
    near = float(1 - sst(2.0, 40.0, h))
    focus = 60.0 if h > 30 else max(2.6, 2.6 + 57 * float(sst(0.4, 30, h)))
    fr.cam(pos, pos + dirv * 10, fov, pos1=C1[0], look1=C1[0] + C1[1] * 10, focus=focus, fstop=5.6, lens_mm=28, roll=roll, roll1=C1[2])
    fr.sun(dir=tuple(SUN), color=(5.2, 3.7, 2.2), size_deg=0.8)
    fr.sky(zenith=(0.20, 0.30, 0.46), horizon=(0.62, 0.50, 0.38), glow=(1.0, 0.62, 0.32), glow_pow=10, cloud=0.35, amb=1.0)
    fr.fog(density=0.00024, height=160.0, glow=0.7)
    fr.far(5000 if h > 3 else 1500)

    # 地面、土丘
    I = rt.T(0, 0, 0)
    I = np.asarray(I, LO).reshape(1, 3, 4)
    for pid, _ in ground(R):
        fr.add(pid, I, I, color=(0.98, 0.90, 0.68))

    # 凳群
    P, yaw, sp, seed, sc, dd = stools(fr, R, fl, C0)
    herd_draw(fr, R, P, yaw, t, sp, seed, pos, sc, dd)
    # 最后几帧擦过镜头的那一把
    if fl > NF - 26: hero(fr, R, fl, C0, C1)

    # 草、树
    trees(fr, R, pos, dirv, fov, h)
    low_grass(fr, R, C0, t)

    # 尘土：群里浓、边上淡，成团。高空时尘层要厚过体积雾的切片，不然会出横条
    g2 = _river_grid()[1]
    hi = float(sst(2, 70, h))
    fr.dust(np.clip(g2 * 1.4, 0, 1).astype(LO), RM_EXT, h=2.4 + 19.0 * hi, color=(0.70, 0.52, 0.35),
            noise=15.0, wind=(3.0, 1.6), sigma=1.0 / (130.0 * (1 - hi) + 3200.0 * hi))
    return fr

def herd_draw(fr, R, P, yaw, t, sp, seed, pos, sc, dd):
    kit.herd(fr, R, P, yaw, t, sp, seed, pos, scale=sc, lod_bias=0.36)

def hero(fr, R, fl, C0, C1):
    """最后几帧从镜头左前方掠过、几乎贴着镜头的一把。位置跟着镜头定，步子照跑。"""
    def P(f, c):
        q = (NF - 1 - f)
        a = 0.30 + 0.30 * q + 0.004 * q * q; b = 0.12 + 0.050 * q * (1 - 0.012 * q)
        pos, dv = c[0], c[1]; n = np.hypot(dv[0], dv[1]); fx, fy = dv[0] / n, dv[1] / n
        return pos[0] + fx * a - fy * b, pos[1] + fy * a + fx * b, np.arctan2(fy, fx)
    x0, y0, a0 = P(fl, C0); x1, y1, a1 = P(fl + 0.5, C1)
    dt = 0.5 / 24
    t = fl / 24.0
    P0 = kit._own_run(np.array([[x0, y0, 0.]]), np.array([a0 - 0.05]), t, np.array([V]), np.array([77]), 0.)
    P1 = kit._own_run(np.array([[x1, y1, 0.]]), np.array([a1 - 0.05]), t + dt, np.array([V]), np.array([77]), 0.)
    kit.place(fr, R, P0, P1, lod=0)

def trees(fr, R, pos, dirv, fov, h):
    x, y, u1, u2 = scatter('tree', 2300, 23)
    k = in_view(x, y, 3., pos, dirv, fov, 1.2) & (np.hypot(x - pos[0], y - pos[1]) > 45)
    m = k & (u1 < 0.42)
    if m.any(): kit.tree(fr, R, np.stack([x[m], y[m], height(x[m], y[m])], 1), scale=0.8 + 0.7 * u2[m], seed=5)
    m = k & (u1 >= 0.42)
    if m.any(): kit.bush(fr, R, np.stack([x[m], y[m], height(x[m], y[m])], 1), scale=1.6 + 1.6 * u2[m], seed=6)

def low_grass(fr, R, C0, t):
    """河外的枯草；凳群脚下只剩踩倒的草茬。"""
    if field is None: return
    def mask(x, y):
        x = np.asarray(x); y = np.asarray(y)
        m = river_mask(x, y)
        return np.clip(1.05 - 2.6 * m, 0.0, 1.0) + 0.34 * sst(0.45, 0.7, fbm(x / 2.3, y / 2.3, 55, 2)) * np.minimum(m * 3, 1)
    pos, dirv, fov, h = C0[0], C0[1], C0[3], C0[6]
    field.grass(fr, R, pos, pos + dirv * 10, fov, t, density=1.0, height=0.5, rmax=1800. if h > 3 else 400., mask=mask,
                max_n=110000, height_fn=height if h > 3 else None)

def post(f):
    fl = f - F0
    return dict(exposure=1.0 - 0.10 * float(sst(56, 80, fl)), warp=0.0, sat=1.04, warm=0.0, contrast=1.06)
