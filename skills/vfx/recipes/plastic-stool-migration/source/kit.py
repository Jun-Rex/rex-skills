"""凳子模型库：numpy 直接生成大排档方凳，四档精度，外加小凳子、烟头洞凳面，和百万把凳群的铺法。
转椅、折叠桌、树石头在别的文件里，文件末尾转出来，统一从 kit 取。
约定：+X 朝前，Z 朝上，腿序 FL FR BL BR，髋点 (±.12,±.12,.425)，站好时脚点 (±.17,±.17,0)。"""
import numpy as np
from scipy.spatial import Delaunay
try:
    import motion as _mo
except Exception:
    _mo = None

H = 0.46
HW = 0.145
HIP_Z = 0.425
SX = np.array([1., 1., -1., -1.])
SY = np.array([1., -1., 1., -1.])
HIPS = np.stack([.12 * SX, .12 * SY, np.full(4, HIP_Z)], -1)
RED = np.array([0.55, 0.018, 0.012])
SMALL = 0.55
F32 = np.float32


# ---------- 拼网格的小工具 ----------
class _B:
    def __init__(s):
        s.v, s.f, s.a, s.n = [], [], [], 0

    def add(s, v, f, a):
        v = np.asarray(v, float).reshape(-1, 3)
        a = np.broadcast_to(np.asarray(a, float), (len(v), 2))
        s.v.append(v); s.f.append(np.asarray(f, int).reshape(-1, 3) + s.n); s.a.append(a)
        s.n += len(v)

    def done(s):
        return np.concatenate(s.v), np.concatenate(s.f), np.concatenate(s.a)


def _grid(nu, nv, wrap):
    """nu 圈 × nv 点的四边形带。圈往 u 增、点逆时针时法线朝 du×dv。"""
    u, v = np.meshgrid(np.arange(nu - 1), np.arange(nv if wrap else nv - 1), indexing='ij')
    v1 = (v + 1) % nv
    a, b, c, d = u * nv + v, u * nv + v1, (u + 1) * nv + v1, (u + 1) * nv + v
    return np.concatenate([np.stack([a, d, c], -1).reshape(-1, 3), np.stack([a, c, b], -1).reshape(-1, 3)])


def _outline(hw, r, ns, na):
    """圆角方形，逆时针。每条直边 ns 段，每个角 na 段。返回点和单位外法线（圆角处按角度）。"""
    P, N = [], []
    for k in range(4):
        a0 = k * np.pi / 2
        a = a0 + np.linspace(0, np.pi / 2, na + 1)
        c = (hw - r) * np.array([[1, 1], [-1, 1], [-1, -1], [1, -1]][k])
        d = np.stack([np.cos(a), np.sin(a)], -1)
        P.append(c + r * d); N.append(d)
        e0 = c + r * d[-1]
        c2 = (hw - r) * np.array([[-1, 1], [-1, -1], [1, -1], [1, 1]][k])
        e1 = c2 + r * d[-1]
        t = np.linspace(0, 1, ns + 1)[1:-1, None]
        P.append(e0 + (e1 - e0) * t); N.append(np.repeat(d[-1:], ns - 1, 0))
    return np.concatenate(P), np.concatenate(N)


def _cap(outline, holes, hr, nh, grid, seed=1):
    """带孔的平面三角化。holes 每个是一圈点。返回点、面、外圈编号、每个孔的编号列表。"""
    pts = [outline]; o = len(outline); ids = []
    for h in holes:
        ids.append(np.arange(o, o + len(h))); pts.append(h); o += len(h)
    ext = np.abs(outline).max()
    g = np.arange(-ext + grid * .6, ext, grid)
    G = np.stack(np.meshgrid(g, g), -1).reshape(-1, 2)
    G += np.random.default_rng(seed).uniform(-.12, .12, G.shape) * grid
    ok = np.ones(len(G), bool)
    dmin = np.sqrt(((G[:, None] - outline[None]) ** 2).sum(-1)).min(1)
    inside = _in(G, outline)
    ok &= inside & (dmin > grid * .5)
    for h in holes:
        c = h.mean(0); r = np.linalg.norm(h - c, axis=1).max()
        ok &= np.linalg.norm(G - c, axis=1) > r + grid * .45
    pts.append(G[ok])
    P = np.concatenate(pts)
    T = Delaunay(P).simplices
    c = P[T].mean(1)
    keep = _in(c, outline)
    for h in holes:
        keep &= ~_in(c, h)
    T = T[keep]
    A = P[T]
    ar = np.cross(np.c_[A[:, 1] - A[:, 0], np.zeros(len(T))], np.c_[A[:, 2] - A[:, 0], np.zeros(len(T))])[:, 2]
    T = T[np.abs(ar) > 1e-10]; ar = ar[np.abs(ar) > 1e-10]
    T[ar < 0] = T[ar < 0][:, ::-1]
    return P, T, np.arange(len(outline)), ids


def _in(p, poly):
    x, y = p[:, 0:1], p[:, 1:2]
    a, b = poly, np.roll(poly, -1, 0)
    c = (a[None, :, 1] > y) != (b[None, :, 1] > y)
    d = b[:, 1] - a[:, 1]; d = np.where(np.abs(d) < 1e-12, 1e-12, d)
    xi = (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / d + a[:, 0]
    return (c & (x < xi)).sum(1) % 2 == 1


def _circle(c, r, n, wob=None):
    a = np.arange(n) * 2 * np.pi / n
    rr = r if wob is None else r * (1 + wob(a))
    return np.asarray(c) + np.stack([np.cos(a), np.sin(a)], -1) * np.reshape(rr, (-1, 1) if np.ndim(rr) else ())


def _box(b, c, ax, L, w, z0, z1, att):
    """竖直薄板，沿 ax 方向长 L，厚 w，加强筋用。"""
    ax = np.asarray(ax, float); n = np.array([-ax[1], ax[0]])
    q = [np.asarray(c) + ax * s * L / 2 + n * k * w / 2 for s, k in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    v = [[*p, z0] for p in q] + [[*p, z1] for p in q]
    f = [[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7]]
    for i in range(4):
        j = (i + 1) % 4
        f += [[i, j, j + 4], [i, j + 4, i + 4]]
    v = np.array(v)
    for t in np.array(f).reshape(-1, 3):                       # 面单独给点，边才硬
        b.add(v[t], [[0, 1, 2]], att)


# ---------- 凳面 ----------
BURN_C = np.array([.052, -.068]); BURN_R = .0105


def _burn_wob(a):
    return .13 * np.sin(2 * a + .6) + .09 * np.sin(3 * a + 2.) + .06 * np.sin(5 * a + 1.)


def _skirt_z(P, hw, zc, zk):
    """裙边下沿的高度：中间高、靠近腿的角上低，像拱。"""
    m = np.minimum(np.abs(P[:, 0]), np.abs(P[:, 1])) / hw       # 0 边中间 → 1 角
    s = np.clip((m - .30) / .38, 0, 1); s = s * s * (3 - 2 * s)
    return zc + (zk - zc) * s


def _seat(lod, small=False, burn=False):
    b = _B()
    th = .0032 if small else .0026
    hole = .025 if small else .021
    r = .034
    TR = .62
    if lod == 0:
        ns, na, nh, nc = 18, 9, 14, 36
        O, N = _outline(HW, r, ns, na)
        Pin = O - N * .010                                       # 顶面平的部分到这里为止，外面是倒圆
        # 小孔：绕中孔一圈，再沿方形走一圈
        k = 12
        holes = [_circle((0, 0), hole + .0012, nc)]
        for a in (np.arange(k) + .5) * 2 * np.pi / k:
            holes.append(_circle((.056 * np.cos(a), .056 * np.sin(a)), .0062, nh))
        for sx in (-1, 1):
            for sy in (-1, 1):
                holes.append(_circle((.088 * sx, .088 * sy), .0062, nh))
        if burn:
            d = [np.linalg.norm(h.mean(0) - BURN_C) for h in holes]
            holes = [h for h, q in zip(holes, d) if q > BURN_R + .011]
            holes.append(_circle(BURN_C, BURN_R, 30, _burn_wob))
        P, T, oi, hi = _cap(Pin, holes, 0, 0, .0125)

        def zt(p):
            """凳面不是死平：外沿一圈台阶高 1.1 毫米，中间往下凹 2.4 毫米。"""
            q = (np.abs(p[:, 0]) ** 6 + np.abs(p[:, 1]) ** 6) ** (1 / 6)
            s = np.clip((q - .108) / .006, 0, 1); s = s * s * (3 - 2 * s)
            z = H - .0011 * (1 - s) - .0024 * np.clip(1 - (q / .115) ** 2, 0, 1)
            if burn:
                d = np.linalg.norm(p - BURN_C, axis=1) / BURN_R
                z = z - .0016 * np.exp(-((d - 1.) / .5) ** 2) - .0011 * np.exp(-((d - 1.8) / .8) ** 2)
            return z
        z = zt(P)
        wear = np.full(len(P), .05)
        q = (np.abs(P[:, 0]) ** 6 + np.abs(P[:, 1]) ** 6) ** (1 / 6)
        wear += .45 * np.exp(-((q - .117) / .006) ** 2)          # 台阶上沿磨亮
        for h in hi:
            wear[h] = .7
        wear[oi] = .45
        b.add(np.c_[P, z], T, np.c_[wear, np.full(len(P), TR)])
        b.add(np.c_[P, z - th], T[:, ::-1], np.c_[np.zeros(len(P)), np.full(len(P), TR)])
        for h in hi:                                             # 孔壁，上沿带小倒角
            c = P[h].mean(0); d = P[h] - c
            R = np.linalg.norm(d, axis=1, keepdims=True); u = d / R
            zz = z[h]
            rings = [(R, zz), (R - .0006, zz - .0003), (R - .0010, zz - .0010), (R - .0010, zz - th)]
            V = np.concatenate([np.c_[c + u * rr, z2] for rr, z2 in rings])
            f = _grid(len(rings), len(h), True)[:, ::-1]
            w = np.repeat([.7, .75, .3, 0], len(h))
            b.add(V, f, np.c_[w, np.full(len(V), TR * .8)])
        # 倒圆、裙边、下沿、内壁
        n = len(O)
        zs = _skirt_z(O, HW, .4085, .384)
        prof = [(-.010, H, .45)]
        for a in np.linspace(0, np.pi / 2, 7)[1:]:
            prof.append((-.010 + .010 * np.sin(a), H - .010 * (1 - np.cos(a)), .8 if .4 < a < 1.3 else .5))
        V, A = [], []
        for o, zz, w in prof:
            V.append(np.c_[Pin + N * (o + .010), np.full(n, zz)]); A.append(np.full(n, w))
        z1 = H - .010
        for s, w in ((.15, .18), (.4, .08), (.7, .08), (.93, .15)):
            V.append(np.c_[O + N * .0022 * s, z1 + (zs - z1) * s]); A.append(np.full(n, w))
        V.append(np.c_[O + N * .0030, zs + .0016]); A.append(np.full(n, .55))         # 下沿外翻一点
        V.append(np.c_[O + N * .0024, zs]); A.append(np.full(n, .6))
        V.append(np.c_[O + N * (.0022 - th), zs]); A.append(np.full(n, .3))
        for s in (.6, .2):
            V.append(np.c_[O + N * (.0022 * s - th), z1 + (zs - z1) * s]); A.append(np.zeros(n))
        V.append(np.c_[O - N * (th + .002), np.full(n, H - .006)]); A.append(np.zeros(n))
        V.append(np.c_[Pin, np.full(n, H - th)]); A.append(np.zeros(n))
        b.add(np.concatenate(V), _grid(len(V), n, True),
              np.c_[np.concatenate(A), np.full(n * len(V), TR)])
        # 底下：中孔的翻边、四根斜筋、四根正筋、注塑口圆点
        zu = H - th - .0030
        for k in range(4):
            a = np.pi / 4 + k * np.pi / 2; d = np.array([np.cos(a), np.sin(a)])
            _box(b, d * .086, d, .118, .0018, H - .016, zu + .0008, (0, .35))
        for k in range(4):
            a = k * np.pi / 2; d = np.array([np.cos(a), np.sin(a)])
            _box(b, d * .086, d, .112, .0018, H - .013, zu + .0008, (0, .35))
        c0 = _circle((0, 0), hole + .0045, 32); c1 = _circle((0, 0), hole + .0025, 32)
        V = np.concatenate([np.c_[c0, np.full(32, zu + .001)], np.c_[c0, np.full(32, H - .013)],
                            np.c_[c1, np.full(32, H - .013)], np.c_[c1, np.full(32, zu + .001)]])
        b.add(V, _grid(4, 32, True), (.1, .35))
        g = _circle((.034, .0), .0042, 16)
        V = np.concatenate([np.c_[g, np.full(16, zu + .001)], np.c_[g, np.full(16, H - .0085)],
                            np.tile([[.034, 0, H - .0078]], (16, 1))])
        b.add(V, _grid(3, 16, True), (.2, .2))
    elif lod == 1:
        O, N = _outline(HW, r, 1, 3)
        n = len(O)
        a = np.unwrap(np.arctan2(O[:, 1], O[:, 0]))
        a = a.mean() + (np.arange(n) - (n - 1) / 2) * 2 * np.pi / n        # 中孔均匀分，圆才圆
        C = np.stack([np.cos(a), np.sin(a)], -1) * hole
        Q = (np.abs(O[:, :1]) ** 6 + np.abs(O[:, 1:]) ** 6) ** (1 / 6)
        zs = _skirt_z(O, HW, .4085, .384)
        full = lambda z: np.full(n, z)
        V = [np.c_[C, full(H - .006)], np.c_[C, full(H - .0033)], np.c_[(O - N * .034), full(H - .0011)],
             np.c_[O - N * .009, full(H)], np.c_[O - N * .0022, full(H - .003)], np.c_[O, full(H - .010)],
             np.c_[O + N * .003, zs], np.c_[O - N * .001, zs], np.c_[O - N * .005, full(H - .006)],
             np.c_[C, full(H - .006)]]
        A = [.3, .6, .1, .45, .75, .3, .5, .2, 0, 0]
        b.add(np.concatenate(V), _grid(len(V), n, True), np.c_[np.repeat(A, n), np.full(n * len(V), TR)])
    else:
        O, N = _outline(HW, r, 1, 1)
        n = len(O); full = lambda z: np.full(n, z)
        V = np.concatenate([[[0, 0, H - .003]], np.c_[O - N * .004, full(H)], np.c_[O + N * .001, full(H - .008)],
                            np.c_[O + N * .002, _skirt_z(O, HW, .4085, .390)]])
        i = np.arange(n); j = (i + 1) % n
        f = np.concatenate([np.stack([0 * i, 1 + i, 1 + j], -1), _grid(3, n, True) + 1])
        b.add(V, f, np.c_[np.r_[.1, full(.5), full(.3), full(.3)], np.full(len(V), TR)])
        u = np.c_[O * .97, full(H - .008)]
        b.add(np.r_[[[0, 0, H - .008]], u], np.stack([0 * i, 1 + j, 1 + i], -1), (0, TR))
    return b.done()


# ---------- 腿 ----------
def _leg_c(z):
    """L 形外角到凳子中线的距离：上面跟裙边齐，下面到脚。"""
    s = np.clip((.40 - z) / .40, -.2, 1)
    return .1474 + (.1805 - .1474) * s


def _leg(lod, i, small=False):
    """第 i 条腿，原点在髋点。L 形截面，上宽下窄，外角圆，脚端有小垫。先做 +x+y 那条，再镜像。"""
    th = .0042 if small else .0032
    wt, wb = (.082, .054) if small else (.074, .036)
    TR = .62
    b = _B()

    def width(z):
        s = np.clip((.40 - z) / .40, 0, 1)
        return wb + (wt - wb) * (1 - s) ** 1.15 + .010 * np.clip((z - .33) / .07, 0, 1) ** 2     # 靠近裙边再宽一点，接成弧
    if lod >= 2:
        lv = [.425, .19, 0.] if lod == 2 else [.42, 0.]
        V = []
        for z in lv:
            c = _leg_c(z); w = width(z)
            V += [[c, c - w, z], [c, c, z], [c - w, c, z]]
        V = np.array(V, float)
        b.add(V, _grid(len(lv), 3, False), (.25, TR))
        V2 = V.copy(); V2[:, :2] -= .003
        b.add(V2, _grid(len(lv), 3, False)[:, ::-1], (.1, TR))
    else:
        if lod == 0:
            lv = np.r_[.436, .425, np.linspace(.405, .045, 9), .017, .0145, .012, .002, 0.]
            na, ns = 8, 4
        else:
            lv = np.array([.43, .30, .15, .014, 0.]); na, ns = 2, 1
        V, A = [], []
        for z in lv:
            c = _leg_c(z); w = width(z); k = np.clip((.40 - z) / .40, 0, 1)
            r = .032 * (1 - k) + .011 * k
            pad = (.0016 if z < .013 else 0.) if lod == 0 else 0.
            if z < .001 and lod == 0:
                pad = .0004
            c = c + pad; t = th + 2 * pad
            if z > .41:
                c -= .0006 + (z - .41) * .06                     # 腿根收进裙边里
            # 外轮廓：x 面 → 圆角 → y 面
            y0 = np.linspace(c - w, c - r, ns + 1)[:-1]
            a = np.linspace(0, np.pi / 2, na + 1)
            rr = np.full(na + 1, r)
            if lod == 0:
                rr[na // 2] += .00045                            # 模具接缝的凸线
            out = np.r_[np.c_[np.full(ns, c), y0], np.c_[c - r + rr * np.cos(a), c - r + rr * np.sin(a)],
                        np.c_[y0[::-1], np.full(ns, c)]]
            ri = max(r - t, .002)
            y1 = np.linspace(c - w, c - t - ri, ns + 1)[:-1]
            inn = np.r_[np.c_[np.full(ns, c - t), y1], np.c_[c - t - ri + ri * np.cos(a), c - t - ri + ri * np.sin(a)],
                        np.c_[y1[::-1], np.full(ns, c - t)]]
            if lod == 0:                                         # 腿边往里卷一道小棱，真凳子靠它撑硬
                lip = .0030 * np.clip((.41 - z) / .03, 0, 1)
                inn[0, 0] -= lip; inn[-1, 1] -= lip
                inn[1, 0] -= lip * .15; inn[-2, 1] -= lip * .15
                e0 = np.array([[c - .0008, c - w - .0008], [c - t - lip + .0008, c - w - .0008]])
                e1 = e0[:, ::-1]
                loop = np.r_[out, e1, inn[::-1], e0[::-1]]
                wa = np.r_[np.full(len(out), .10), .5, .3, np.full(len(inn), .0), .3, .5]
                wa[0] = wa[len(out) - 1] = .55
                wa[ns:ns + na + 1] = .22; wa[ns + na // 2] = .5
            else:
                loop = np.r_[out, inn[::-1]]
                wa = np.r_[np.full(len(out), .2), np.zeros(len(inn))]
                wa[0] = wa[len(out) - 1] = .4
            if z < .02:
                wa = np.maximum(wa, .6)
            elif z < .08:
                wa = np.maximum(wa, .25)
            V.append(np.c_[loop, np.full(len(loop), z)]); A.append(wa)
        m = len(V[0])
        b.add(np.concatenate(V), _grid(len(V), m, True), np.c_[np.concatenate(A), np.full(m * len(V), TR)])
        # 脚底封口：外圈和内圈一一配对
        k = m // 2; L = V[-1]; o = L[:k]; q = L[k:][::-1]
        if lod == 0:
            o = np.r_[L[-1:], L[:k - 1]]; q = L[k - 1:-1][::-1]
        b.add(np.r_[o, q], _grid(2, len(o), False)[:, ::-1], (.7, .3))
    v, f, a = b.done()
    v = v - np.array([.12, .12, HIP_Z])
    v[:, 0] *= SX[i]; v[:, 1] *= SY[i]
    if SX[i] * SY[i] < 0:
        f = f[:, ::-1]
    return v, f, a


def _fix(v, f):
    """去掉零面积面。"""
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    return f[np.linalg.norm(n, axis=1) > 1e-12]


_geo = {}


def seat_geo(lod, small=False, burn=False):
    k = ('seat', lod, small, burn)
    if k not in _geo:
        v, f, a = _seat(lod, small, burn); _geo[k] = (v.astype(F32), _fix(v, f).astype(np.int32), a.astype(F32))
    return _geo[k]


def leg_geo(lod, i, small=False):
    k = ('leg', lod, i, small)
    if k not in _geo:
        v, f, a = _leg(lod, i, small); _geo[k] = (v.astype(F32), _fix(v, f).astype(np.int32), a.astype(F32))
    return _geo[k]


def _burnrim_geo():
    """烟头洞的熔边：往上卷的一圈黑渣，外面一圈焦痕薄片贴着凳面。"""
    n = 40; a = np.arange(n) * 2 * np.pi / n
    rng = np.random.default_rng(5)
    w = _burn_wob(a); j = np.convolve(np.tile(rng.normal(0, 1, n), 3), np.ones(4) / 4, 'same')[n:2 * n]
    z0 = H - .0028
    V, R = [], []
    for rr, zz in ((.80, -.0024), (.76, -.0004), (.86, .0012), (1.02, .0019), (1.20, .0011), (1.34, -.0004)):
        r = BURN_R * rr * (1 + w + .05 * j)
        V.append(np.c_[BURN_C + np.stack([np.cos(a), np.sin(a)], -1) * r[:, None],
                       z0 + zz * (1 + .45 * j) + (0.0004 if rr > 1.3 else 0)])
    V = np.concatenate(V)
    return V.astype(F32), _grid(6, n, True).astype(np.int32), np.tile([.05, 0.], (len(V), 1)).astype(F32)


# ---------- 注册 ----------
def stool(R, lod=1, small=False, burn=False):
    """→ (凳面 pid, [四条腿 pid])。lod 3 没有分件，用 far_pids。"""
    lod = int(min(lod, 2)); t = ('_s' if small else '')
    v, f, a = seat_geo(lod, small, burn and lod == 0)
    seat = R.mesh(f'stool_seat{lod}{t}{"_b" if burn and lod == 0 else ""}', v, f, 0, attr=a)
    legs = []
    for i in range(4):
        v, f, a = leg_geo(lod, i, small)
        legs.append(R.mesh(f'stool_leg{lod}{t}_{i}', v, f, 0, attr=a))
    return seat, legs


NPH = 12


def _gallop(ph, amp=1.):
    """motion.run 不在时的备用步态，也给最远一档预烘。角马的跑：后腿先后蹬、前腿先后落，一拍腾空。
    ph 0..1，返回 (抬高, 俯仰, 侧滚, pitch(4), splay(4), bend(4))。抬高按最低那只脚贴地算，再加腾空。"""
    ph = np.asarray(ph, float)[..., None]; amp = np.asarray(amp, float)
    off = np.array([.52, .64, .0, .11])
    u = (ph + off) % 1.
    st = .34
    sw = (u - st) / (1 - st)
    p = np.where(u < st, .50 - 1.0 * u / st, -.50 + 1.0 * (sw * sw * (3 - 2 * sw))) * amp[..., None]
    lift = np.where(u < st, 0, np.sin(np.pi * np.clip(sw, 0, 1)))
    w = 2 * np.pi * ph[..., 0]
    bp, br = .13 * np.sin(w + 2.3) * amp, .04 * np.sin(w + .5) * amp
    s, bd = .08 * lift, .014 * lift * np.sign(.5 - u)
    fz = np.cos(s) * (-.05 * np.sin(p) - HIP_Z * np.cos(p)) + HIP_Z
    fz = fz - (.17 * SX + (HIP_Z + .05) * np.sin(p)) * np.sin(bp)[..., None] + .17 * SY * np.sin(br)[..., None]
    fly = np.clip(np.sin(w * 1. + .75) - .45, 0, 1) * .11 * amp           # 腾空那一拍
    return -fz.min(-1) + fly, bp, br, p, s, bd


def _leg_R(pitch, splay, bend, side):
    """(...,) → (...,3,3)。跟 stool_pose._rot 一致；弯曲用剪切近似。"""
    a, b = pitch, splay * side
    ca, sa, cb, sb = np.cos(a), np.sin(a), np.cos(b), np.sin(b)
    k = -bend / HIP_Z
    M = np.empty(np.shape(a) + (3, 3), F32)
    M[..., 0, 0] = ca; M[..., 0, 1] = 0; M[..., 0, 2] = -sa + ca * k
    M[..., 1, 0] = -sb * sa; M[..., 1, 1] = cb; M[..., 1, 2] = -sb * ca - sb * sa * k
    M[..., 2, 0] = cb * sa; M[..., 2, 1] = sb; M[..., 2, 2] = cb * ca + cb * sa * k
    return M


def _qmat(q):
    q = np.asarray(q, float); q = q / np.maximum(np.linalg.norm(q, axis=-1, keepdims=True), 1e-9)
    w, x, y, z = np.moveaxis(q, -1, 0)
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y),
                     2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x),
                     2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1).reshape(q.shape[:-1] + (3, 3))


def norm_pose(p):
    """姿势整理成带批量的 (pos(N,3), q(N,4), legs(N,4,3))。"""
    pos = np.atleast_2d(np.asarray(p['pos'], float)); q = np.atleast_2d(np.asarray(p['q'], float))
    legs = np.asarray(p['legs'], float)
    if legs.ndim == 2:
        legs = legs[None]
    n = max(len(pos), len(q), len(legs))
    return np.broadcast_to(pos, (n, 3)), np.broadcast_to(q, (n, 4)), np.broadcast_to(legs, (n, 4, 3))


def _comp(p, n):
    c = p.get('comp')
    return np.zeros((n, 4)) if c is None else np.broadcast_to(np.atleast_2d(np.asarray(c, float)), (n, 4))


def mats(pose, scale=1.):
    """姿势 → (凳面 (N,3,4), 四条腿 (N,4,3,4))。"""
    pos, q, legs = norm_pose(pose); n = len(pos)
    if _mo is not None:
        return _mo.mats(dict(pos=pos, q=q, legs=legs, comp=_comp(pose, n)), scale)
    s = np.broadcast_to(np.asarray(scale, float), (n,))[:, None, None]
    Rb = _qmat(q) * s
    Mb = np.concatenate([Rb, pos[..., None]], -1).astype(F32)
    RL = np.einsum('nij,nkjl->nkil', Rb, _leg_R(legs[..., 0], legs[..., 1], legs[..., 2], SY))
    tl = np.einsum('nij,kj->nki', Rb, HIPS) + pos[:, None]
    return Mb, np.concatenate([RL, tl[..., None]], -1).astype(F32)


# ---------- 颜色 ----------
def _h(seed, k):
    """每把凳子自己的 0..1 随机数，只由编号决定。"""
    s = np.asarray(seed).astype(np.uint64) + np.uint64(k * 0x9E3779B9 + 1)
    s = (s ^ (s >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
    s = (s ^ (s >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
    s = s ^ (s >> np.uint64(31))
    return ((s >> np.uint64(40)).astype(F32)) / F32(1 << 24)


def colors(seed, base=RED):
    """新旧深浅：大多数正红，一部分晒褪成发白的橙粉，少数深暗的老红。返回 color, wear, dirt。"""
    a, b, c, d, e = (_h(seed, k) for k in range(11, 16))
    fade = np.clip((a - .45) / .55, 0, 1) ** 2.2                       # 0 新 1 晒透
    old = np.clip((b - .75) / .25, 0, 1)
    col = np.asarray(base, F32) * (.80 + .38 * c)[:, None]
    col[:, 0] *= 1 - .30 * old
    sun = np.array([.62, .125, .075], F32)
    col = col + (sun - col) * (fade * .75)[:, None]
    col[:, 1] *= .75 + .8 * d; col[:, 2] *= .75 + .7 * e
    wear = .12 + .55 * np.maximum(fade, old * .8) + .18 * d
    dirt = .10 + .55 * e ** 1.6
    return col.astype(F32), wear.astype(F32), dirt.astype(F32)


# ---------- 放主角 ----------
W0, W1 = .005, -.055                                                   # 腿根掰弯的过渡区，相对髋点


def _bend_leg(v, leg, i, comp=0.):
    z = v[:, 2]
    t = np.clip((z - W0) / (W1 - W0), 0, 1); w = t * t * (3 - 2 * t)
    s = np.clip(-z / HIP_Z, 0, None)
    z = z * (1 - comp * w)
    x = v[:, 0] + leg[2] * s * s; a = w * leg[0]; b = w * leg[1] * SY[i]
    ca, sa, cb, sb = np.cos(a), np.sin(a), np.cos(b), np.sin(b)
    X = ca * x - sa * z; Z = sa * x + ca * z
    return np.stack([X, cb * v[:, 1] - sb * Z, sb * v[:, 1] + cb * Z], -1)


def place(fr, R, pose0, pose1=None, lod=0, color=None, wear=None, dirt=None, burn=False, small=False,
          scale=None, seed=0, bend=None):
    """放一把或 N 把凳子。lod 0 的腿逐顶点掰弯，跟裙边连着不脱开；其余用刚性件。
    small=True 用小凳子模型，scale 不给就是 0.55。"""
    if pose1 is None:
        pose1 = pose0
    if scale is None:
        scale = SMALL if small else 1.
    B0, L0 = mats(pose0, scale); B1, L1 = mats(pose1, scale); n = len(B0)
    sd = np.broadcast_to(np.asarray(seed), (n,)) if np.ndim(seed) else np.arange(n) + seed
    c, w, d = colors(sd)
    if color is not None:
        c = np.broadcast_to(np.asarray(color, F32), (n, 3)).copy()
    elif small:
        c = (np.array([.60, .016, .012]) * (.9 + .2 * _h(sd, 3))[:, None]).astype(F32); w = w * .3; d = d * .4
    if wear is not None:
        w = np.broadcast_to(np.asarray(wear, F32), (n,)).copy()
    if dirt is not None:
        d = np.broadcast_to(np.asarray(dirt, F32), (n,)).copy()
    sf = (_h(sd, 7) * 97.).astype(F32)
    seat, legs = stool(R, lod, small, burn)
    fr.add(seat, B0, B1, color=c, wear=w, dirt=d, seed=sf)
    if burn and lod == 0:
        v, f, a = _burnrim_geo()
        rim = R.mesh('stool_burnrim', v, f, 8, attr=a)
        fr.add(rim, B0, B1, color=np.tile(np.array([[.016, .011, .009]], F32), (n, 1)), wear=0 * w, dirt=0 * d, seed=sf)
    if bend is None:
        bend = lod == 0 and n <= 12
    if not bend:
        for i in range(4):
            fr.add(legs[i], L0[:, i], L1[:, i], color=c, wear=w, dirt=d, seed=sf)
        return
    p0, p1 = norm_pose(pose0)[2], norm_pose(pose1)[2]
    p0, p1 = np.broadcast_to(p0, (n, 4, 3)), np.broadcast_to(p1, (n, 4, 3)); q0, q1 = _comp(pose0, n), _comp(pose1, n)
    for k in range(n):
        V0, V1, F, A, o = [], [], [], [], 0
        for i in range(4):
            v, f, a = leg_geo(lod, i, small); v = v.astype(float)
            V0.append((_bend_leg(v, p0[k, i], i, q0[k, i]) + HIPS[i]) @ B0[k, :, :3].T + B0[k, :, 3])
            V1.append((_bend_leg(v, p1[k, i], i, q1[k, i]) + HIPS[i]) @ B1[k, :, :3].T + B1[k, :, 3])
            F.append(f + o); A.append(a); o += len(v)
        fr.mesh(np.concatenate(V0).astype(F32), np.concatenate(V1).astype(F32), np.concatenate(F).astype(np.int32), 0,
                c[k], attr=np.concatenate(A), wear=float(w[k]), dirt=float(d[k]))


# ---------- 大群 ----------
def far_geo(k):
    """几百米外的一体低模，烘好第 k 个跑步相位。凳面 10 个面，腿 8 片 16 个面。"""
    if _mo is not None:
        q = _mo.run_pose(np.array([k / NPH]), 9., seed=3)
        Mb, Ml = mats(q); Mb, M = Mb[0], Ml[0]
    else:
        h, bp, br, p, s, bd = _gallop(np.array(k / NPH))
        cb, sb = np.cos(bp), np.sin(bp)
        Mb = np.c_[[[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]], [0, 0, float(h)]]
        M = np.concatenate([Mb[None, :, :3] @ _leg_R(p, s, bd, SY), (HIPS @ Mb[:, :3].T + Mb[:, 3])[..., None]], -1)
    x = HW + .001
    v = np.array([[sx * x, sy * x, z] for z in (H, .400) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
    f = [[0, 1, 2], [0, 2, 3]]
    for i in range(4):
        j = (i + 1) % 4
        f += [[i, i + 4, j + 4], [i, j + 4, j]]
    V, F, A, o = [v @ Mb[:, :3].T + Mb[:, 3]], [np.array(f)], [np.tile([.3, .6], (8, 1))], 8
    for i in range(4):
        lv, lf, la = leg_geo(3, i)
        m = len(lv) // 2; lf = lf[(lf < m).all(1)]; lv = lv[:m]; la = la[:m]
        V.append(lv @ M[i, :, :3].T + M[i, :, 3]); F.append(lf + o); A.append(la); o += m
    V = np.concatenate(V)
    V[:, 2] -= min(0, V[:, 2].min())
    return V.astype(F32), np.concatenate(F).astype(np.int32), np.concatenate(A).astype(F32)


def far_pids(R):
    return [R.mesh(f'stool_far{k}', *far_geo(k)[:2], 0, attr=far_geo(k)[2]) for k in range(NPH)]


def _get(fr, names):
    for n in names:
        v = getattr(fr, n, None)
        if v is not None and not callable(v):
            return v
    return None


def _view(fr, cam_pos, look, fov):
    """找相机朝向和视角，找不到就不裁。"""
    look = look if look is not None else _get(fr, ('look0', 'look', 'cam_look', 'tgt', 'target'))
    fov = fov if fov is not None else _get(fr, ('fov', 'fov_deg', 'cam_fov'))
    c = _get(fr, ('camera', 'cam_info', 'c', '_cam'))
    if isinstance(c, dict):
        look = look if look is not None else c.get('look0', c.get('look'))
        fov = fov if fov is not None else c.get('fov', c.get('fov_deg'))
    return look, fov


def herd(fr, R, pos, yaw, t, speed, seed, cam_pos, scale=1., look=None, fov=None, dt=.5 / 24, lod_bias=1., stats=False,
         gait='run'):
    """大群。pos 是 t 时刻的位置（脚下地面），运动模糊往 yaw 方向按 speed 推。
    先按视锥裁，再按画面上的像素高度分档：等效广角下 25、90、250 米换档，长焦自动往后推。"""
    pos = np.asarray(pos, F32).reshape(-1, 3); N = len(pos)
    yaw = np.broadcast_to(np.asarray(yaw, F32), (N,)); speed = np.broadcast_to(np.asarray(speed, F32), (N,))
    seed = np.broadcast_to(np.asarray(seed), (N,)); scale = np.broadcast_to(np.asarray(scale, F32), (N,))
    cam = np.asarray(cam_pos, F32)
    rel = pos - cam
    look, fov = _view(fr, cam, look, fov)
    if look is not None and fov is not None:
        d = np.asarray(look, float) - cam; d /= np.linalg.norm(d)
        r = np.cross(d, [0, 0, 1.]); r /= max(np.linalg.norm(r), 1e-6); u = np.cross(r, d)
        z = rel @ d.astype(F32); x = np.abs(rel @ r.astype(F32)); y = np.abs(rel @ u.astype(F32))
        th = np.tan(np.radians(float(fov)) / 2) * 1.08
        idx = np.flatnonzero((z > -4) & (x < np.maximum(z, 0) * th + 5.) & (y < np.maximum(z, 0) * th * .60 + 5.))
        rel = rel[idx]
        fpx = .57735 / np.tan(np.radians(float(fov)) / 2)
    else:
        idx = np.arange(N); fpx = 1.
    dist = np.sqrt((rel * rel).sum(1)) / (fpx * lod_bias)              # 换算成 60 度镜头下的等效距离
    P, Y, S, sd = pos[idx], yaw[idx], speed[idx], seed[idx]
    sc = scale[idx] * (.93 + .13 * _h(sd, 21))
    col, wr, dr = colors(sd)
    sf = _h(sd, 7) * F32(97)
    cnt = {}
    near = np.flatnonzero(dist < 250)
    if len(near):
        P0, P1 = _run_pose(P[near], Y[near], t, S[near], sd[near], dt, sc[near], gait)
        B0, L0 = mats(P0, sc[near]); B1, L1 = mats(P1, sc[near])
        for lod, lo, hi in ((0, 0, 6.), (1, 6., 90.), (2, 90., 250.)):
            m = np.flatnonzero((dist[near] >= lo) & (dist[near] < hi)); cnt[lod] = len(m)
            if not len(m):
                continue
            g = near[m]; seat, legs = stool(R, lod)
            kw = dict(color=col[g], wear=wr[g], dirt=dr[g], seed=sf[g])
            fr.add(seat, B0[m], B1[m], **kw)
            for i in range(4):
                fr.add(legs[i], L0[m, i], L1[m, i], **kw)
    far = np.flatnonzero(dist >= 250); cnt[3] = len(far)
    if len(far):
        pids = far_pids(R)
        ph = _phase(t, S[far], sd[far])
        k = np.floor(ph * NPH).astype(int) % NPH
        c, s = np.cos(Y[far]) * sc[far], np.sin(Y[far]) * sc[far]
        M = np.zeros((len(far), 3, 4), F32)
        M[:, 0, 0] = c; M[:, 0, 1] = -s; M[:, 1, 0] = s; M[:, 1, 1] = c; M[:, 2, 2] = sc[far]; M[:, :, 3] = P[far]
        M1 = M.copy(); q = S[far] * dt
        M1[:, 0, 3] += np.cos(Y[far]) * q; M1[:, 1, 3] += np.sin(Y[far]) * q
        order = np.argsort(k, kind='stable'); e = np.searchsorted(k[order], np.arange(NPH + 1))
        for j in range(NPH):
            m = order[e[j]:e[j + 1]]
            if len(m):
                g = far[m]
                fr.add(pids[j], M[m], M1[m], color=col[g], wear=wr[g], dirt=dr[g], seed=sf[g])
    if stats:
        print('herd', N, '→', len(idx), cnt)
    return cnt


def _phase(t, speed, seed):
    if _mo is not None:
        return (_mo.run_freq(speed, seed) * t + _mo.rnd(seed, 12)) % 1.
    f = 1.75 + .11 * np.asarray(speed) + .35 * (_h(seed, 31) - .5)
    return (_h(seed, 32) + t * f) % 1.


def _run_pose(P, Y, t, S, sd, dt, sc, gait):
    return _own_run(P, Y, t, S, sd, 0., sc), _own_run(P, Y, t + dt, S, sd, dt, sc)


def _own_run(P, Y, t, S, sd, adv, sc=1.):
    if _mo is not None:                                                # 真步态在 motion.py：脚钉地、有腾空、每把不一样
        P = np.asarray(P, float).copy(); P[:, 0] += np.cos(Y) * S * adv; P[:, 1] += np.sin(Y) * S * adv
        ph = _mo.run_freq(S, sd) * t + _mo.rnd(sd, 12)
        return _mo.place(_mo.run_pose(ph, S, sd), P, Y, sc)
    ph = _phase(t, S, sd); a = .8 + .4 * _h(sd, 33)
    h, bp, br, p, s, bd = _gallop(ph, a)
    pos = P.astype(float).copy()
    pos[:, 0] += np.cos(Y) * S * adv; pos[:, 1] += np.sin(Y) * S * adv; pos[:, 2] += h * sc
    cy, sy, cp, sp, cr, sr = np.cos(Y / 2), np.sin(Y / 2), np.cos(bp / 2), np.sin(bp / 2), np.cos(br / 2), np.sin(br / 2)
    q = np.stack([cy * cp * cr + sy * sp * sr, cy * cp * sr - sy * sp * cr, cy * sp * cr + sy * cp * sr,
                  sy * cp * cr - cy * sp * sr], -1)
    return dict(pos=pos, q=q, legs=np.stack([p, s, bd], -1))


STAND = dict(pos=np.zeros((1, 3)), q=np.array([[1., 0, 0, 0]]), legs=np.zeros((1, 4, 3)))

# 转椅、折叠桌、树、石头在 props.py 里，这里转出来
for _m in ('props',):
    try:
        _x = __import__(_m)
        for _n in dir(_x):
            if not _n.startswith('_') and _n not in globals():
                globals()[_n] = getattr(_x, _n)
    except ImportError:
        pass
