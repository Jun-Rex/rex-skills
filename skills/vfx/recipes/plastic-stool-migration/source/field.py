"""草原：草丛原型、按世界格子撒草、风、地面、前景虚草。只由 (世界坐标, 固定种子, t) 决定。

grass(fr,R,cam_pos,look,fov,t,density=1,height=.5,rmax=None,mask=None,color=None,
      height_fn=None, near=.7, green=.05, wind=1.0, max_n=220000, seed=0, exclude=None)
ground(fr,R,height_fn=None, center=(0,0), color=None, extent=8000)
fg_blades(fr,R,cam_pos,look,fov,t,seed=0,n=14,cover=.45,d=None,color=None,side='both')  先 fr.cam 再调
"""
import hashlib
import numpy as np

SHUTTER = 0.5 / 24.0
WIND_DIR = np.array([0.93, 0.37])
W, H = 1920, 1080

# ---------- 随机 ----------

def _h(ix, iy, k):
    """整数格子哈希 -> [0,1)，和调用顺序无关。"""
    with np.errstate(over='ignore'):
        a = (np.asarray(ix).astype(np.int64).astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15)
             ^ np.asarray(iy).astype(np.int64).astype(np.uint64) * np.uint64(0xC2B2AE3D27D4EB4F)
             ^ np.uint64((int(k) * 0x165667B19E3779F9) & 0xFFFFFFFFFFFFFFFF))
        a ^= a >> np.uint64(30)
        a = a * np.uint64(0xBF58476D1CE4E5B9)
        a ^= a >> np.uint64(27)
        a = a * np.uint64(0x94D049BB133111EB)
        a ^= a >> np.uint64(31)
    return ((a >> np.uint64(40)).astype(np.float64) / float(1 << 24)).astype(np.float32)


def vnoise(x, y, cell, k=0):
    """平滑值噪声 0..1。"""
    gx, gy = np.asarray(x) / cell, np.asarray(y) / cell
    ix, iy = np.floor(gx), np.floor(gy)
    fx, fy = gx - ix, gy - iy
    fx = fx * fx * (3 - 2 * fx)
    fy = fy * fy * (3 - 2 * fy)
    a, b = _h(ix, iy, k), _h(ix + 1, iy, k)
    c, d = _h(ix, iy + 1, k), _h(ix + 1, iy + 1, k)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


# ---------- 叶片和草丛原型 ----------
# 原型单位：z=1 是「草高」，xy 是米（按草高 0.5 米定的）。

def _ribbon(base, az, length, lean, curl, width, segs, twist=0.0, kink=None, wtip=0.0, belly=0.25):
    """一根弯的叶片。返回 V,F,N。lean 起始倾角，curl 沿长度再弯多少（弧度），kink=(位置,角度) 折断。"""
    s = np.linspace(0, 1, segs + 1)
    ang = lean + curl * s ** 1.6
    if kink is not None:
        ang = ang + np.where(s > kink[0], kink[1], 0.0)
    dl = length / segs
    mid = 0.5 * (ang[1:] + ang[:-1])
    r = np.concatenate([[0], np.cumsum(np.sin(mid) * dl)])
    z = np.concatenate([[0], np.cumsum(np.cos(mid) * dl)])
    ca, sa = np.cos(az), np.sin(az)
    P = np.stack([base[0] + r * ca * .5, base[1] + r * sa * .5, z], 1)     # xy 是米，z 是草高倍数，草高 .5
    tw = twist * s
    side0 = np.array([-sa, ca, 0.0])
    tan = np.stack([np.sin(ang) * ca, np.sin(ang) * sa, np.cos(ang)], 1)
    nor0 = np.cross(np.broadcast_to(side0, tan.shape), tan)
    side = side0 * np.cos(tw)[:, None] + nor0 * np.sin(tw)[:, None]
    nor = np.cross(side, tan)
    w = width * (belly + (1 - belly) * np.sin(np.pi * np.clip(s * .8 + .2, 0, 1)) ** .7) * .5
    w[-1] = width * wtip * .5
    side_u = side.copy()
    side_u[:, 2] *= 2.0
    L = P - side_u * w[:, None]
    Rr = P + side_u * w[:, None]
    n1 = nor - side * .45
    n2 = nor + side * .45
    V = np.empty((2 * (segs + 1), 3)); N = np.empty_like(V)
    V[0::2], V[1::2] = L, Rr
    N[0::2], N[1::2] = n1, n2
    F = []
    for i in range(segs):
        a = 2 * i
        F += [(a, a + 1, a + 3), (a, a + 3, a + 2)]
    return V, np.array(F), N, P, tan


class _Bag:
    def __init__(s): s.V, s.F, s.N, s.A, s.n = [], [], [], [], 0
    def put(s, V, F, N, b=.4):
        # 每根叶片深浅不同，根部暗梢头亮（材质 1 的 attr0：亮度 = .75+.5*a）
        q = np.linspace(0, 1, len(V) // 2).repeat(2)
        s.V.append(V); s.F.append(F + s.n); s.N.append(N); s.n += len(V)
        s.A.append(np.stack([b - .55 * (1 - q) ** 2 + .15 * q, np.ones(len(V))], 1))
    def out(s):
        N = np.concatenate(s.N)
        N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6)
        return (np.concatenate(s.V).astype(np.float32), np.concatenate(s.F).astype(np.int32), N.astype(np.float32),
                np.concatenate(s.A).astype(np.float32))


def _clump(seed, blades, radius, width, segs, heads, head_lod, spread=.45, hvar=(.45, 1.0), green=False, tufts=0):
    """一丛。heads 根带穗的茎。tufts>0 时叶片聚成几小撮（远处合并用）。"""
    g = np.random.default_rng(1000 + seed)
    bag = _Bag()
    if tufts:
        ta, tr = g.uniform(0, 2 * np.pi, tufts), radius * np.sqrt(g.uniform(0, 1, tufts))
        tc = np.stack([tr * np.cos(ta), tr * np.sin(ta)], 1)
        th = g.uniform(.6, 1.0, tufts)
    for b in range(blades):
        a = g.uniform(0, 2 * np.pi)
        if tufts:
            j = b % tufts
            rr = abs(g.normal(0, .07 + radius * .08))
            base = tc[j] + rr * np.array([np.cos(a), np.sin(a)])
            hm = th[j]
        else:
            rr = radius * g.uniform(0, 1) ** .7
            base = rr * np.array([np.cos(a), np.sin(a)])
            hm = 1.0
        az = a + g.normal(0, .8)
        L = g.uniform(*hvar) * hm
        lean = abs(g.normal(.06, .16)) + spread * .55 * (rr / max(radius, 1e-3) if not tufts else g.uniform(0, 1))
        curl = g.gamma(2.0, .38)
        kink = None
        if g.uniform() < .16 and segs >= 2:
            kink = (g.uniform(.35, .75), g.uniform(.7, 1.7))
        w = width * g.uniform(.65, 1.35)
        V, F, N, P, T_ = _ribbon(base, az, L * 1.08, lean, curl, w, segs, g.uniform(-1.4, 1.4), kink)
        bag.put(V, F, N, g.uniform(-.55, .95))
    for b in range(heads):
        a = g.uniform(0, 2 * np.pi)
        if tufts:
            base = tc[g.integers(tufts)] + g.normal(0, .05 + radius * .06, 2)
        else:
            base = radius * .6 * g.uniform() * np.array([np.cos(a), np.sin(a)])
        L = g.uniform(1.0, 1.38)
        lean, curl = abs(g.normal(.05, .09)), g.uniform(.15, .75)
        az = a + g.normal(0, .8)
        V, F, N, P, T_ = _ribbon(base, az, L, lean, curl, width * .42, max(segs, 2), 0, None, wtip=.5, belly=.9)
        bag.put(V, F, N)
        tip, tn = P[-1], T_[-1]
        if head_lod == 0:                     # 穗：十来片小颖片，左右错开
            k = 11
            for i in range(k):
                q = i / k
                p = P[-1] * q + P[-2] * (1 - q) if segs >= 4 else tip - tn * (1 - q) * .16
                pa = az + (np.pi if i % 2 else 0) + g.normal(0, .7) + 1.2
                l = .075 * (1.15 - q * .6)
                V2, F2, N2, *_ = _ribbon(p[:2], pa, l, .35 + g.uniform(0, .35), .4, width * .95, 2, g.uniform(-1, 1), None)
                V2[:, 2] += p[2]
                bag.put(V2, F2, N2, .75)
        else:                                 # 穗：两片交叉的细梭形
            for i in range(2):
                V2, F2, N2, *_ = _ribbon(tip[:2] - tn[:2] * .05, az + i * 1.57, .2, .15, .5, width * 1.7, 2, 0, None, belly=.5)
                V2[:, 2] += tip[2] - .1
                bag.put(V2, F2, N2, .75)
    return bag.out()


def _tile(seed, c, nn, mk, bright=.32):
    """一块方草皮：nn×nn 丛拼成一个网格，边长 c。光追里比几千丛互相压着快得多。"""
    g = np.random.default_rng(9000 + seed)
    Vs, Fs, Ns, As, k = [], [], [], [], 0
    d = c / nn
    for a in range(nn):
        for b in range(nn):
            if g.uniform() < .10:
                continue
            V, F, N, A = mk(int(g.integers(1 << 30)))
            x, y = (a + .5 + g.uniform(-.5, .5)) * d - c / 2, (b + .5 + g.uniform(-.5, .5)) * d - c / 2
            q, sc = g.uniform(0, 6.283), g.uniform(.55, 1.12)
            if g.uniform() < .07:
                sc *= 1.25
            R_ = np.array([[np.cos(q), -np.sin(q)], [np.sin(q), np.cos(q)]], np.float32)
            V = V.copy(); N = N.copy(); A = A.copy()
            V[:, :2] = V[:, :2] @ R_.T * (.75 + .25 * sc) + np.array([x, y], np.float32); V[:, 2] *= sc
            N[:, :2] = N[:, :2] @ R_.T
            A[:, 0] += g.normal(0, bright)
            Vs.append(V); Fs.append(F + k); Ns.append(N); As.append(A); k += len(V)
    A = np.concatenate(As); A[:, 0] = np.clip(A[:, 0], -1.05, 1.0)
    return np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ns), A


_LV = [  # 名字, 原型数, 草皮边长, 每像素米门槛 hi..lo（像素/米，越大越近）, 预算。草皮大、互相少重叠，光线才快
    dict(n='a', k=6, c=.88, hi=1e9, lo=760., b=30000),
    dict(n='b', k=6, c=1.70, hi=760., lo=170., b=30000),
    dict(n='c', k=6, c=3.4, hi=170., lo=48., b=34000),
    dict(n='d', k=6, c=8.4, hi=48., lo=13., b=38000),
    dict(n='e', k=5, c=16., hi=13., lo=1.6, b=20000),
]


def _protos(R, lv):
    have = getattr(R, '_field_protos', None)
    if have is None:
        have = {}
        try:
            R._field_protos = have
        except AttributeError:
            pass
    if lv in have:
        return have[lv]
    out = []
    L = _LV[lv]
    import os, zipfile
    cd = os.path.join(os.environ.get('S', os.path.expanduser('~/.stool-tools')), '草皮缓存'); os.makedirs(cd, exist_ok=True)
    for i in range(L['k']):
        c = L['c']
        cf = os.path.join(cd, f'v4_{L["n"]}{i}.npz')      # 草皮拼起来要半分钟，存一份，断点重开就快
        try:
            z = np.load(cf); v = [z[k] for k in 'abcd']
        except (OSError, ValueError, KeyError, EOFError, zipfile.BadZipFile):
            v = None
        if v is None:
            if lv == 0:
                v = _tile(i, c, 4, lambda q: _clump(q, 36 + q % 18, .12, .0056, 4, (q // 7) % 5, 0))
            elif lv == 1:
                v = _tile(20 + i, c, 6, lambda q: _clump(q, 27 + q % 9, .16, .0064, 3, (q // 7) % 5, 1))
            elif lv == 2:
                v = _tile(40 + i, c, 10, lambda q: _clump(q, 15, .2, .0125, 2, (q // 7) % 4, 1))
            elif lv == 3:
                v = _tile(60 + i, c, 18, lambda q: _clump(q, 9, .28, .040, 1, (q // 7) % 2, 1), .4)
            else:
                v = _tile(80 + i, c, 19, lambda q: _clump(q, 7, .45, .11, 1, 0, 1), .5)
            tmp = cf + f'.{os.getpid()}.npz'
            np.savez(tmp, a=v[0], b=v[1], c=v[2], d=v[3]); os.replace(tmp, cf)
        out.append(R.mesh(f'grass_{L["n"]}{i}', v[0], v[1], 1, N=v[2], attr=v[3]))
    have[lv] = out
    return out


def _green_proto(R):
    out = []
    for i in range(3):
        v = _clump(200 + i, 9, .07, .0062, 4, 0, 0, spread=.5, hvar=(.35, .8))
        out.append(R.mesh(f'grass_g{i}', v[0], v[1], 1, N=v[2], attr=v[3]))
    return out


# ---------- 视锥 ----------

def _cam(cam_pos, look, fov):
    c = np.asarray(cam_pos, float); l = np.asarray(look, float)
    f = l - c; f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0])
    r = r / max(np.linalg.norm(r), 1e-6)
    u = np.cross(r, f)
    return c, f, r, u, np.tan(np.radians(float(fov)) / 2)


def _footprint(cam, rmax, zlo, zhi, pad=1.12):
    """视锥截到 zlo..zhi 这层厚度后的俯视凸多边形点集。"""
    c, f, r, u, th = cam
    tv = th * H / W
    d = rmax
    P = [c + d * (f + sx * pad * th * r + sy * (pad * tv + .004) * u) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    E = [(c, p) for p in P] + [(P[i], P[(i + 1) % 4]) for i in range(4)]
    pts = []
    for a, b in E:
        dz = b[2] - a[2]
        t0, t1 = 0.0, 1.0
        if abs(dz) < 1e-9:
            if a[2] < zlo or a[2] > zhi:
                continue
        else:
            ta, tb = (zlo - a[2]) / dz, (zhi - a[2]) / dz
            t0, t1 = max(0., min(ta, tb)), min(1., max(ta, tb))
            if t0 > t1:
                continue
        pts += [a + t0 * (b - a), a + t1 * (b - a)]
    if len(pts) < 3:
        return None
    return np.array(pts)[:, :2]


def _hull(p):
    p = np.unique(np.round(p, 4), axis=0)
    if len(p) < 3:
        return p
    p = p[np.lexsort((p[:, 1], p[:, 0]))]
    def half(q):
        o = []
        for a in q:
            while len(o) > 1 and (o[-1][0] - o[-2][0]) * (a[1] - o[-2][1]) - (o[-1][1] - o[-2][1]) * (a[0] - o[-2][0]) <= 0:
                o.pop()
            o.append(a)
        return o
    lo, up = half(p), half(p[::-1])
    return np.array(lo[:-1] + up[:-1])


def _cells(poly, c, pad):
    """凸多边形盖到的格子编号。"""
    y0, y1 = poly[:, 1].min() - pad, poly[:, 1].max() + pad
    iy = np.arange(int(np.floor(y0 / c)), int(np.ceil(y1 / c)) + 1)
    lo = np.full(len(iy), np.inf); hi = np.full(len(iy), -np.inf)
    yb0, yb1 = iy * c - pad, (iy + 1) * c + pad
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        e0, e1 = min(a[1], b[1]), max(a[1], b[1])
        ok = (yb1 >= e0) & (yb0 <= e1)
        for yb in (yb0, yb1):
            y = np.clip(yb, e0, e1)
            x = a[0] + (b[0] - a[0]) * ((y - a[1]) / (b[1] - a[1]) if abs(b[1] - a[1]) > 1e-9 else 0)
            lo = np.where(ok, np.minimum(lo, x), lo); hi = np.where(ok, np.maximum(hi, x), hi)
        if abs(b[1] - a[1]) <= 1e-9:
            lo = np.where(ok, np.minimum(lo, min(a[0], b[0])), lo); hi = np.where(ok, np.maximum(hi, max(a[0], b[0])), hi)
    ok = hi >= lo
    iy, lo, hi = iy[ok], lo[ok] - pad, hi[ok] + pad
    i0 = np.floor(lo / c).astype(np.int64); i1 = np.ceil(hi / c).astype(np.int64)
    cnt = i1 - i0 + 1
    if cnt.sum() > 12_000_000:
        raise RuntimeError('草格子太多')
    off = np.repeat(np.cumsum(cnt) - cnt, cnt)
    ix = np.repeat(i0, cnt) + (np.arange(cnt.sum()) - off)
    return ix, np.repeat(iy, cnt).astype(np.int64)


# ---------- 风 ----------

def wind_shear(x, y, t, rnd, strength=1.0):
    """每丛的倾斜（世界 xy，每米高偏多少米）。沿风向走的行波，加阵风和细抖。"""
    s = x * WIND_DIR[0] + y * WIND_DIR[1]
    q = -x * WIND_DIR[1] + y * WIND_DIR[0]
    wob = 2.2 * vnoise(q, s * .3, 7.0, 91)
    gust = vnoise(s - 6.0 * t, q, 16.0, 92)
    a = .10 + .16 * gust + (.055 + .11 * gust) * np.sin(2 * np.pi * (s - 5.0 * t) / 8.5 + wob)
    a = a + .028 * np.sin(2 * np.pi * (1.7 + 1.3 * rnd) * t + rnd * 40)
    b = .045 * np.sin(2 * np.pi * (.9 + .8 * rnd) * t + rnd * 71) + .05 * np.sin(2 * np.pi * (q - 2 * t) / 5.3 + wob)
    a, b = a * strength, b * strength
    return a * WIND_DIR[0] - b * WIND_DIR[1], a * WIND_DIR[1] + b * WIND_DIR[0]


_PAL = np.array([[.56, .40, .165], [.64, .50, .25], [.47, .30, .115], [.36, .235, .115], [.60, .42, .15], [.50, .39, .21]], np.float32)
_MEAN = _PAL.mean(0)
_GREEN = np.array([[.20, .235, .07], [.27, .28, .10], [.15, .19, .055]], np.float32)


def _color(x, y, u1, u2, color, fine=True):
    if fine:
        big = vnoise(x, y, 31., 11) * .45 + vnoise(x, y, 7.5, 12) * .3 + vnoise(x, y, 1.9, 13) * .25
    else:
        big = vnoise(x, y, 60., 11) * .5 + vnoise(x, y, 31., 14) * .2 + .15
    big = np.clip((big - .5) * (1.7 if fine else 1.) + .5, 0, 1)
    k = np.clip((big * .75 + u1 * .42 - .08) * len(_PAL), 0, len(_PAL) - 1e-3)
    order = np.array([3, 2, 0, 4, 5, 1])
    i = k.astype(int); j = np.minimum(i + 1, len(_PAL) - 1); w = (k - i)[:, None]
    c = _PAL[order[i]] * (1 - w) + _PAL[order[j]] * w
    c = c * ((.72 + .36 * u2) * (.80 + .36 * big))[:, None]
    if color is not None:
        c = c * (np.asarray(color, np.float32) / _MEAN)
    return np.clip(c, 0, .9).astype(np.float32)


def _mats(x, y, z, yaw, sx, sz, shx, shy):
    M = np.zeros((len(x), 3, 4), np.float32)
    c, s = np.cos(yaw), np.sin(yaw)
    M[:, 0, 0], M[:, 0, 1], M[:, 0, 2], M[:, 0, 3] = c * sx, -s * sx, shx * sz, x
    M[:, 1, 0], M[:, 1, 1], M[:, 1, 2], M[:, 1, 3] = s * sx, c * sx, shy * sz, y
    M[:, 2, 2], M[:, 2, 3] = sz, z
    return M


def _smooth(a, b, x):
    q = np.clip((x - a) / (b - a), 0, 1)
    return q * q * (3 - 2 * q)


def grass(fr, R, cam_pos, look, fov, t, density=1, height=.5, rmax=None, mask=None, color=None,
          height_fn=None, near=.7, green=.05, wind=1.0, max_n=220000, seed=0, exclude=None, dt=SHUTTER):
    cam = _cam(cam_pos, look, fov)
    c0, f, r, u, th = cam
    tv = th * H / W
    rmax = 6000. if rmax is None else float(rmax)
    if fov < 12:
        near = max(near, 4.)                # 长焦贴脸的草只剩噪点，前景虚草交给 fg_blades
    if height_fn is None:
        zlo, zhi = 0., 0.
    else:
        g = np.linspace(.02, 1, 40)[:, None, None] ** 2 * min(rmax, 3000)
        a = np.linspace(-1.1, 1.1, 9)[None, :, None] * th
        P = c0[:2] + g * (f[:2] + a * r[:2])
        zz = np.asarray(height_fn(P[..., 0].ravel(), P[..., 1].ravel()))
        zlo, zhi = float(zz.min()) - .5, float(zz.max()) + .5
    pxm = W / (2 * th)                      # 1 米外 1 米多少像素
    scale_b = max_n / sum(l['b'] for l in _LV)
    total = 0
    for li, L in enumerate(_LV):
        r1 = min(rmax, pxm / L['lo'] * 1.2)
        r0 = 0. if li == 0 else pxm / L['hi'] / 1.2
        if r0 >= rmax:
            break
        c = L['c']
        poly = _footprint(cam, r1 * 1.02, zlo, zhi + height * 1.3)
        if poly is None:
            continue
        poly = _hull(poly)
        if len(poly) < 3:
            continue
        ix, iy = _cells(poly, c, .3 * c + .15)
        k = 100 * li + 7 * seed
        x = (ix + .5 + (_h(ix, iy, k + 1) - .5) * .2) * c
        y = (iy + .5 + (_h(ix, iy, k + 2) - .5) * .2) * c
        dx, dy = x - c0[0], y - c0[1]
        z = np.zeros_like(x) if height_fn is None else np.asarray(height_fn(x, y), float)
        dz = z - c0[2]
        dep = dx * f[0] + dy * f[1] + dz * f[2]
        dist = np.sqrt(dx * dx + dy * dy + dz * dz)
        rad = c * .75 + height * .5
        hx = np.abs(dx * r[0] + dy * r[1])
        vy = dx * u[0] + dy * u[1] + dz * u[2]
        ok = (dep > -.3) & (dist < r1) & (dist > r0) & (hx < dep * th * 1.06 + rad) \
            & (vy < dep * tv * 1.06 + rad) & (vy + height * 1.45 > -dep * tv * 1.06 - rad * .3)
        # 近处别挡镜头
        ok &= (np.hypot(dx, dy) > near) | (np.abs(dz) > height * 1.6 + .2)
        ix, iy, x, y, z, dist = (q[ok] for q in (ix, iy, x, y, z, dist))
        if not len(x):
            continue
        # 预算只看镜头张角，不看位置，镜头走的时候疏密不跳
        ri1 = min(rmax, pxm / L['lo'])
        n_full = th * max(ri1 ** 2 - (r0 * 1.2) ** 2, 0) / c ** 2
        keep = min(1.0, L['b'] * scale_b / max(n_full, 1)) * min(density, 1.)
        fat = min(1.35, (keep / max(min(density, 1.), 1e-3)) ** -.4)
        # 相邻两档互相淡入淡出，靠长高和变矮，不会啪地冒出来
        pp = pxm / dist
        fade = np.ones_like(x)
        if li > 0:
            fade *= 1 - _smooth(np.log(L['hi'] / 1.18), np.log(L['hi'] * 1.18), np.log(pp))
        fade *= _smooth(np.log(L['lo'] / 1.18), np.log(L['lo'] * 1.18), np.log(pp))
        q = _h(ix, iy, k + 3)
        bare = vnoise(x, y, 3.1, 31) * .6 + vnoise(x, y, 1.1, 32) * .4    # 疏密成片，露一点土
        dens = keep * fade * 1.0001
        grow = np.clip((dens - q) / .10 + (.3 if li else 1), 0, 1)
        ok = (q < dens)
        ix, iy, x, y, z, grow, bare = (v[ok] for v in (ix, iy, x, y, z, grow, bare))
        env = dict(fr=fr, R=R, t=t, dt=dt, wind=wind, height=height, green=green, color=color, fat=fat, k=k, li=li)
        if mask is None and exclude is None:
            total += _emit(ix, iy, x, y, z, np.ones_like(x), grow, bare, _protos(R, li), **env)
            continue

        def hfun(px, py):
            m = np.ones_like(px) if mask is None else np.clip(np.asarray(mask(px, py), float) * np.ones_like(px), 0, 3)
            return m if exclude is None else np.where(np.asarray(exclude(px, py), bool), 0., m)
        # 高度倍率在一块草皮里不均匀的（凳子脚边、踩出来的路），换成一丛一丛单放，边界才细
        gx = np.linspace(-.5, .5, 5) * c
        hs = np.stack([hfun(x + p, y + q_) for p in gx for q_ in gx])
        mix = ((hs.max(0) - hs.min(0)) > .10) & (li <= 3)
        w = ~mix & (hs[12] > .035)
        total += _emit(*(v[w] for v in (ix, iy, x, y, z, hs[12], grow, bare)), _protos(R, li), **env)
        if mix.any():
            sc = (.23, .30, .42, .8)[li]
            m = int(round(c / sc))
            if mix.sum() * m * m > 90000:
                m = max(2, int((90000 / mix.sum()) ** .5))
            i, j = [v.ravel() for v in np.meshgrid(np.arange(m), np.arange(m))]
            sx_, sy_ = (ix[mix][:, None] * m + i).ravel(), (iy[mix][:, None] * m + j).ravel()
            xs = (sx_ + .5 + (_h(sx_, sy_, k + 41) - .5) * .95) * c / m
            ys = (sy_ + .5 + (_h(sx_, sy_, k + 42) - .5) * .95) * c / m
            hh = hfun(xs, ys)
            w = hh > .035
            sx_, sy_, xs, ys, hh = (v[w] for v in (sx_, sy_, xs, ys, hh))
            zs = np.zeros_like(xs) if height_fn is None else np.asarray(height_fn(xs, ys), float)
            env['k'] = k + 50
            total += _emit(sx_, sy_, xs, ys, zs, hh, np.repeat(grow[mix], m * m)[w], np.repeat(bare[mix], m * m)[w],
                           _singles(R, li), one=True, **env)
    return total


def _singles(R, lv):
    """单丛原型，只在高度倍率变化的边界上用。"""
    P = [(45, .12, .0056, 4, 0), (31, .16, .0064, 3, 1), (22, .24, .0125, 2, 1), (20, .5, .040, 1, 1)][lv]
    out = []
    for i in range(8):
        v = _clump(300 + 20 * lv + i, P[0], P[1], P[2], P[3], i % 4, P[4])
        out.append(R.mesh(f'grass_s{lv}{i}', v[0], v[1], 1, N=v[2], attr=v[3]))
    return out


def _emit(ix, iy, x, y, z, hm, grow, bare, pr, fr, R, t, dt, wind, height, green, color, fat, k, li, one=False):
    n = total = len(x)
    if not n:
        return 0
    u1, u2, u3, u4, u5 = (_h(ix, iy, k + 10 + j) for j in range(5))
    tall = .62 + .42 * vnoise(x, y, 13., 41) + .40 * vnoise(x, y, 2.3, 42) + .16 * (u1 - .5)
    tall = np.where(u5 > .955, tall * 1.2, tall) * (1 - .5 * _smooth(.60, .80, bare))
    if li >= 3:                                     # 草皮大，整块一个高度会看出方块，压平
        tall = .86 + .22 * (vnoise(x, y, 45., 43) - .5) + .04 * (u1 - .5)
    sz = height * tall * hm * (.35 + .65 * grow)
    sx = (1.04 + .14 * u2) * fat
    lay = np.clip(1 - hm, 0, 1)                     # 被踩过的往两边倒
    la = u3 * 2 * np.pi
    lx, ly = lay * 1.6 * np.cos(la), lay * 1.6 * np.sin(la)
    st = (u4 - .5) * .3
    a0 = wind_shear(x, y, t, u4, wind)
    a1 = wind_shear(x, y, t + dt, u4, wind)
    yaw = np.floor(u5 * 4) * (np.pi / 2) + (u2 - .5) * .3
    if one:
        yaw = u5 * 6.2832
        sz = sz * (.55 + .6 * u2)
    M0 = _mats(x, y, z - .015, yaw, sx, sz, a0[0] + lx + st, a0[1] + ly)
    M1 = _mats(x, y, z - .015, yaw, sx, sz, a1[0] + lx + st, a1[1] + ly)
    amp = 1. if one else (.8, .6, .4, .15, .12)[li]        # 越大的草皮整块色差越小，不然高空看是棋盘
    col = _color(x, y, .5 + (u3 - .5) * amp, .5 + (u2 - .5) * amp, color, one or li < 2) * (.72 + .28 * np.minimum(hm, 1))[:, None]
    pick = np.minimum((_h(ix, iy, k + 20) * len(pr)).astype(int), len(pr) - 1)
    if li == 2 and green:
        g = _h(ix, iy, k + 22) < green * .8
        col[g] = col[g] * .55 + _GREEN[1] * .45
    for i, pid in enumerate(pr):
        s = pick == i
        if s.any():
            fr.add(pid, M0[s], M1[s], color=col[s], wear=np.zeros(s.sum(), np.float32),
                   dirt=np.zeros(s.sum(), np.float32), seed=u1[s])
    if li < 2 and green:
        g = np.where(_h(ix, iy, k + 22) < green * 6)[0]
        if len(g):
            gp = _green_proto(R)
            gi = np.minimum((u2[g] * 3).astype(int), 2)
            for i, pid in enumerate(gp):
                s = g[gi == i]
                if len(s):
                    m0, m1 = M0[s].copy(), M1[s].copy()
                    m0[:, 0, 3] += .06; m1[:, 0, 3] += .06
                    fr.add(pid, m0, m1, color=_GREEN[i] * (.8 + .5 * u3[s])[:, None], wear=np.zeros(len(s), np.float32),
                           dirt=np.zeros(len(s), np.float32), seed=u1[s])
            total += len(g)
    return total


# ---------- 地面 ----------
_grid = {}


def _axis(n, extent, a):
    s = np.linspace(-1, 1, n)
    return a * np.sinh(np.arcsinh(extent / a) * s)


def ground(fr, R, height_fn=None, center=(0., 0.), color=None, extent=8000., n=None, fine=14.):
    """近细远粗的地面。center 一镜里要固定，别跟着镜头走。"""
    n = n or (81 if height_fn is None else 441)
    key = (n, extent, fine)
    if key not in _grid:
        ax = _axis(n, extent, fine)
        X, Y = np.meshgrid(ax, ax)
        i = np.arange(n * n).reshape(n, n)
        a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
        _grid[key] = (X.ravel(), Y.ravel(), np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)]).astype(np.int32))
    X, Y, F = _grid[key]
    X, Y = X + center[0], Y + center[1]
    if height_fn is None:
        Z = np.zeros_like(X)
    else:
        Z = np.asarray(height_fn(X, Y), float) * np.ones_like(X)
    V = np.stack([X, Y, Z], 1).astype(np.float32)
    # 顶点法线自己算，坡面顺
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.stack([np.bincount(F.ravel(), np.repeat(fn[:, k], 3), len(V)) for k in range(3)], 1)
    N = (N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)).astype(np.float32)
    name = 'ground_' + hashlib.md5(V.tobytes()).hexdigest()[:12]
    pid = R.mesh(name, V, F, 2, N=N)
    if color is None:                       # 从高处往下看，草遮不严土，土色往草色靠，免得一片褐
        try:
            w = float(_smooth(6., 45., float(fr.pos[2]) - (0. if height_fn is None else float(np.asarray(height_fn(np.array([float(fr.pos[0])]), np.array([float(fr.pos[1])]))).ravel()[0]))))
        except Exception:
            w = 0.
        color = (1 + .62 * w, 1 + .74 * w, 1 + .40 * w)
    I = np.zeros((1, 3, 4), np.float32); I[0, 0, 0] = I[0, 1, 1] = I[0, 2, 2] = 1
    fr.add(pid, I, I, color=color, wear=0., dirt=0., seed=0.)
    return pid


# ---------- 前景虚草 ----------

def fg_blades(fr, R, cam_pos, look, fov, t, seed=0, n=14, cover=.45, d=None, color=None, side='both', dt=SHUTTER, wind=1.0):
    """离镜头半米到两米的几片大草叶。cover 是叶尖平均伸到画面多高（0 底 1 顶）。
    side: both 两边多中间少，left/right 只一边，all 铺满。镜头要动就把起始机位传进来，草钉在世界里。"""
    c, f, r, u, th = _cam(cam_pos, look, fov)
    tv = th * H / W
    g = np.random.default_rng(5000 + seed)
    if d is None:
        d = (1.2, 3.2) if fov < 12 else (.5, 2.)
    try:                                   # 光圈半径：长焦虚化圈比叶片宽十几倍，叶片得并成一束才糊得出形，不然只剩噪点
        lens = float(fr.P[14])
    except Exception:
        lens = 0.
    Vs0, Vs1, Fs, cols, k = [], [], [], [], 0
    for i in range(n):
        dd = d[0] * (d[1] / d[0]) ** g.uniform()
        if side == 'all':
            sx = g.uniform(-1.05, 1.05)
        else:
            e = g.beta(1.2, 2.6)
            sg = {'left': -1, 'right': 1}.get(side) or (1 if g.uniform() < .5 else -1)
            sx = sg * (1.05 - e * .95)
        edge = abs(sx)
        top = cover * g.uniform(.45, 1.35) * (.45 + .65 * edge if side != 'all' else 1)
        fh, fw = 2 * tv * dd, 2 * th * dd
        L = fh * (top + .35)
        P0 = c + f * dd + r * sx * fw / 2 - u * (fh / 2 + .35 * fh)
        s = np.linspace(0, 1, 15)
        bend = g.normal(0, .33) + (-.12 * np.sign(sx))
        droop = g.uniform(.0, .5)
        ph = g.uniform(0, 6.28)
        wd = np.clip(g.uniform(.0035, .0075), 0, fw * .12) * 1.0
        wd = max(wd, min(lens * g.uniform(.8, 1.5), fw * .2))
        prof = (.35 + .65 * np.sin(np.pi * np.clip(.18 + .82 * s, 0, 1)) ** .7) * wd * .5
        prof[-1] = 0
        az = g.uniform(-.9, .9)
        sd = r * np.cos(az) + f * np.sin(az)
        def bl(tt):
            sway = wind * .05 * (np.sin(2 * np.pi * .55 * tt + ph) + .5 * np.sin(2 * np.pi * 1.4 * tt + 2 * ph))
            off = (bend + sway) * L * s ** 2
            up = L * (s - droop * .35 * s ** 3)
            C = P0 + u * up[:, None] + r * off[:, None]
            V = np.empty((30, 3)); V[0::2] = C - sd * prof[:, None]; V[1::2] = C + sd * prof[:, None]
            return V
        Vs0.append(bl(t)); Vs1.append(bl(t + dt))
        q = np.arange(14) * 2
        Fs.append(np.concatenate([np.stack([q, q + 1, q + 3], 1), np.stack([q, q + 3, q + 2], 1)]))
        base = _PAL[g.integers(len(_PAL))] if g.uniform() > .12 else _GREEN[1]
        if color is not None:
            base = base * np.asarray(color, np.float32) / _MEAN
        cols.append(base * g.uniform(.8, 1.2))
    for a, b, F, cc in zip(Vs0, Vs1, Fs, cols):
        fr.mesh(a.astype(np.float32), b.astype(np.float32), F.astype(np.int32), 1, tuple(float(v) for v in cc))
    return n
