"""道具：办公转椅、折叠桌、金合欢、灌木、白蚁丘、石头、土崖。全部 numpy 现造，不读外部文件。
单位米，+X 朝前，+Y 朝左，Z 朝上。

转椅  chair(fr,R,s0,s1)   状态 dict：pos(3) 地面点；yaw 坐垫朝向；base 底座的世界转角；back 椅背后仰弧度(正后仰,负前压)；
      lift 0..1；swivel(5) 每个脚轮滚动方向的世界角；roll(5) 滚动角；lean 横倾(正=往右倒)；pitch 前俯(正=前倾)。
      省心写法 chair_track(posfn,yawfn,t,...)，或 chair_state(pos,yaw,vel,dist=累计路程,...)。
折叠桌 table(fr,R,s0,s1)  状态 dict：M(3,4)，原点在桌面上表面正中，+Z 是桌面正面；legA/legB 0=贴着桌底，1.658(95度)=全张开。
"""
import numpy as np
import rt

F32 = np.float32
WR = 0.036                       # 轮半径
CR = 0.315                       # 脚轮立轴离中心
TRAIL = 0.026                    # 轮轴落后立轴
SEAT_Z = 0.418                   # 坐垫底的高度（lift=0）
LIFT = 0.075
BACK_PIVOT = np.array([-0.205, 0.0, 0.035])   # 相对坐垫底中心


# ---------- 自带的小矩阵工具（不依赖渲染器，能单独自查） ----------
def _T(x, y, z):
    M = np.zeros((3, 4)); M[:3, :3] = np.eye(3); M[:, 3] = (x, y, z); return M


def _R(ax, a):
    c, s = np.cos(a), np.sin(a); M = np.zeros((3, 4))
    i, j, k = {'x': (0, 1, 2), 'y': (1, 2, 0), 'z': (2, 0, 1)}[ax]
    M[i, i] = 1; M[j, j] = c; M[j, k] = -s; M[k, j] = s; M[k, k] = c
    return M


def _mul(*Ms):
    A = np.asarray(Ms[0], float)
    for B in Ms[1:]:
        B = np.asarray(B, float); C = np.empty((3, 4))
        C[:, :3] = A[:, :3] @ B[:, :3]; C[:, 3] = A[:, :3] @ B[:, 3] + A[:, 3]; A = C
    return A


def _hash(ix, iy, iz, seed):
    n = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + iz.astype(np.int64) * 1274126177 + int(seed) * 974711) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    n = ((n ^ (n >> 16)) * 2246822519) & 0xffffffff
    return ((n ^ (n >> 15)) & 0xffffff) / float(0xffffff)


def noise3(P, seed=0):
    """值噪声 -1..1"""
    P = np.asarray(P, float); I = np.floor(P); f = P - I; f = f * f * (3 - 2 * f); I = I.astype(np.int64)
    r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                r = r + w * _hash(I[..., 0] + dx, I[..., 1] + dy, I[..., 2] + dz, seed)
    return r * 2 - 1


def fbm(P, oct=4, seed=0):
    P = np.asarray(P, float); a = .5; r = 0
    for k in range(oct):
        r = r + a * noise3(P * 2 ** k + 17.3 * k, seed + k); a *= .5
    return r


# ---------- 拼网格 ----------
class B:
    def __init__(s): s.V, s.F, s.m, s.n = [], [], [], 0

    def add(s, V, F, mat=4, M=None):
        V = np.asarray(V, float).reshape(-1, 3); F = np.asarray(F, int).reshape(-1, 3)
        if M is not None: V = V @ M[:, :3].T + M[:, 3]
        s.V.append(V); s.F.append(F + s.n); s.m.append(np.full(len(F), mat)); s.n += len(V); return s

    def out(s):
        return np.concatenate(s.V).astype(F32), np.concatenate(s.F).astype(np.int32), np.concatenate(s.m).astype(np.int32)

    def reg(s, R, name, mat=None):
        V, F, m = s.out()
        return R.mesh(name, V, F, m if mat is None else mat)


def _grid(nu, nv, wrap=False):
    i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv if wrap else nv - 1), indexing='ij')
    i, j = i.ravel(), j.ravel(); j2 = (j + 1) % nv
    a, b, c, d = i * nv + j, i * nv + j2, (i + 1) * nv + j2, (i + 1) * nv + j
    return np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])


def tube(P, r, n=10, r2=None, up=None, closed=False):
    """沿折线扫圆/椭圆/圆角方截面。r 是宽向半径，r2 是 up 向半径。"""
    P = np.asarray(P, float); k = len(P)
    r = np.broadcast_to(np.asarray(r, float), (k,)); r2 = r if r2 is None else np.broadcast_to(np.asarray(r2, float), (k,))
    T = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    if up is None:
        u = np.array([0, 0, 1.]) if abs(T[0, 2]) < .8 else np.array([1., 0, 0]); U = np.zeros_like(P)
        for i in range(k):
            u = u - T[i] * (u @ T[i]); u /= np.linalg.norm(u) + 1e-12; U[i] = u
    else:
        U = np.broadcast_to(np.asarray(up, float), P.shape); U = U - T * (U * T).sum(1, keepdims=True); U /= np.linalg.norm(U, axis=1, keepdims=True) + 1e-12
    W = np.cross(U, T)                     # 宽向
    a = np.arange(n) * 2 * np.pi / n
    ca, sa = np.cos(a), np.sin(a)
    if r2 is not r:                        # 扁截面做成圆角方
        p = .55; ca = np.sign(ca) * np.abs(ca) ** p; sa = np.sign(sa) * np.abs(sa) ** p
    V = P[:, None] + W[:, None] * (ca[None, :, None] * r[:, None, None]) + U[:, None] * (sa[None, :, None] * r2[:, None, None])
    V = V.reshape(-1, 3)
    if closed:
        F = _grid(k + 1, n, True) % (k * n)
    else:
        F = _grid(k, n, True); j = np.arange(n); j2 = (j + 1) % n
        V = np.concatenate([V, P[:1], P[-1:]]); c0, c1 = k * n, k * n + 1
        F = np.concatenate([F, np.stack([np.full(n, c0), j2, j], 1), np.stack([np.full(n, c1), (k - 1) * n + j, (k - 1) * n + j2], 1)])
    # 统一朝外
    C = V[F].mean(1); Nn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    seg = np.minimum(F[:, 0] // n, k - 1)
    if ((C - P[seg]) * Nn).sum() < 0: F = F[:, ::-1]
    return V, F


def lathe(prof, n=24, axis='z'):
    """prof (k,2)=(半径,轴向)"""
    prof = np.asarray(prof, float); a = np.arange(n) * 2 * np.pi / n
    V = np.stack([prof[:, 0:1] * np.cos(a), prof[:, 0:1] * np.sin(a), np.repeat(prof[:, 1:2], n, 1)], -1).reshape(-1, 3)
    F = _grid(len(prof), n, True)
    if axis == 'y': V = V[:, [0, 2, 1]] * np.array([1, 1, -1.]); V = V * np.array([1, 1, 1.])
    if axis == 'x': V = V[:, [2, 1, 0]] * np.array([1, 1, -1.])
    return V, F


def rbox(h, r, k=3):
    """圆角盒，h 半尺寸"""
    h = np.asarray(h, float); r = min(r, h.min() * .999)
    s = np.concatenate([-1 - (np.arange(k, 0, -1)) / 0 if False else [], []])
    a = np.linspace(-np.pi / 4, 0, k + 1)
    Vs, Fs, n = [], [], 0
    for ax in range(3):
        for sg in (-1, 1):
            b, c = (ax + 1) % 3, (ax + 2) % 3
            def ln(e):
                t = np.tan(np.linspace(0, np.pi / 4, k + 1)) * r
                return np.concatenate([-(e - r) - t[::-1], (e - r) + t])
            u, v = np.meshgrid(ln(h[b]), ln(h[c]), indexing='ij')
            P = np.empty(u.shape + (3,)); P[..., ax] = sg * h[ax]; P[..., b] = u; P[..., c] = v
            I = np.clip(P, -(h - r), h - r); D = P - I; D /= np.linalg.norm(D, axis=-1, keepdims=True)
            P = (I + r * D).reshape(-1, 3); F = _grid(*u.shape)
            if sg < 0: F = F[:, ::-1]
            # 核对朝向
            N0 = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])[:, ax].sum()
            if N0 * sg < 0: F = F[:, ::-1]
            Vs.append(P); Fs.append(F + n); n += len(P)
    V = np.concatenate(Vs); F = np.concatenate(Fs)
    q, inv = np.unique(np.round(V, 6), axis=0, return_inverse=True); F = inv.reshape(-1)[F]
    ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    return q, F[ok]


def spline(P, n):
    """Catmull-Rom"""
    P = np.asarray(P, float); k = len(P); Q = np.concatenate([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]])
    t = np.linspace(0, k - 1, n); i = np.minimum(t.astype(int), k - 2); f = (t - i)[:, None]
    a, b, c, d = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)


# ================= 转椅 =================
def _seat():
    b = B(); n = 72; a = np.arange(n) * 2 * np.pi / n; p = 2 / 4.2
    sx = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** p; sy = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** p
    hx, hy = .255, .258
    # 厚坐垫：(缩放, 高度)
    prof = [(0, .004), (.5, .004), (.86, .006), (.945, .014), (.985, .030), (1.0, .050), (.992, .070), (.965, .086), (.915, .0965), (.84, .102), (.72, .1035), (.55, .1015), (.38, .099), (.2, .0975), (.08, .097), (0, .097)]
    V = []
    for s, z in prof:
        x = sx * hx * s; y = sy * hy * s
        fr = np.clip((x - .10) / .155, 0, 1); zz = z - fr ** 2 * .034 * (z > .02) - .012 * fr ** 2     # 前沿往下垂
        zz = zz + (.010 * np.clip(np.abs(y) / .25, 0, 1) ** 2 * (1 - fr) if z > .08 else 0)              # 两边略翘
        V.append(np.stack([x, y, np.broadcast_to(zz, x.shape)], 1))
    V = np.concatenate(V); F = _grid(len(prof), n, True)
    nn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    if (nn * (V[F].mean(1) - [0, 0, .05])).sum() < 0: F = F[:, ::-1]
    A = np.linalg.norm(nn, axis=1) > 1e-12; b.add(V, F[A], 4)
    # 缝线滚边
    for s, z in ((.955, .0905), (.985, .028)):
        x = sx * hx * s; y = sy * hy * s; fr = np.clip((x - .10) / .155, 0, 1)
        P = np.stack([x, y, z - fr ** 2 * .046 + (.010 * np.clip(np.abs(y) / .25, 0, 1) ** 2 * (1 - fr) if z > .08 else 0)], 1)
        b.add(*tube(P * [1.004, 1.004, 1], .0042, 6, closed=True), 4)
    # 底壳和倾仰机构
    b.add(*rbox((.20, .20, .010), .008, 2), 4, _T(-.01, 0, -.004))
    b.add(*rbox((.105, .062, .026), .012, 2), 3, _T(-.02, 0, -.036))
    b.add(*rbox((.075, .040, .014), .008, 2), 3, _T(-.135, 0, -.030))
    # 调节手柄
    b.add(*tube([(0, -.05, -.036), (.0, -.17, -.036), (.012, -.235, -.030)], .0055, 8), 3)
    b.add(*tube([(.012, -.225, -.031), (.018, -.285, -.022)], .013, 8, r2=.006, up=(0, 0, 1)), 4)
    b.add(*tube([(.085, 0, -.036), (.135, 0, -.036)], .019, 12), 4)
    # 扶手
    for sg in (-1, 1):
        P = spline([(-.03, sg * .15, -.012), (-.03, sg * .245, -.014), (-.035, sg * .298, .03), (-.03, sg * .306, .12), (-.02, sg * .304, .205)], 22)
        b.add(*tube(P, np.linspace(.030, .021, 22), 12, r2=np.linspace(.011, .013, 22), up=np.gradient(P, axis=0)[:, [0, 2, 1]] * [0, -sg, sg] + [0, 0, 1e-3]), 4)
        b.add(*rbox((.024, .016, .040), .008, 2), 3, _T(-.021, sg * .304, .175))
        b.add(*rbox((.128, .043, .0145), .0135, 3), 4, _mul(_T(.004, sg * .300, .228), _R('y', .035)))
        b.add(*rbox((.055, .028, .008), .005, 2), 3, _T(-.018, sg * .302, .209))
    return b


def _back():
    """原点在后仰轴，竖直时顶到 +0.68。"""
    b = B()
    def cx(z):   # 侧面弧线：腰往前顶，肩往后，头枕再往前
        return np.interp(z, [0, .06, .16, .26, .40, .52, .60, .70], [-.030, -.022, .002, .006, -.022, -.056, -.074, -.080])
    zs = np.linspace(.055, .555, 60); k = np.ones(9) / 9
    zz = np.linspace(-.1, .75, 200); c = np.convolve(np.pad(cx(zz), 12, 'edge'), np.ones(25) / 25, 'valid')
    X = lambda z: np.interp(z, zz, c)
    def half(z):  # 半宽：腰窄肩宽
        t = (z - .055) / .50
        return .205 + .036 * np.sin(np.clip(t, 0, 1) * np.pi * .62) - .0 * t
    # 边框：圆角四边形环
    m = 120; a = np.arange(m) * 2 * np.pi / m; p = 2 / 5.
    u = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** p; v = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** p
    z = .305 + v * .25; y = u * half(z)
    wrap = lambda y: .034 * (np.abs(y) / .24) ** 2.2      # 两侧往前包
    P = np.stack([X(z) + wrap(y), y, z], 1)
    out = np.stack([np.ones(m) * 1., 0 * a, 0 * a], 1)
    b.add(*tube(P, .0125, 10, r2=.011, up=out, closed=True), 4)
    # 网布（张紧，中段略往后陷）
    nv, nu = 40, 28; V = []
    vv = np.linspace(-1, 1, nv); uu = np.linspace(-1, 1, nu)
    for q in vv:
        zq = .305 + q * .243; w = half(zq) * (1 - np.abs(q) ** 5) ** (1 / 5) if abs(q) < 1 else half(zq) * .35
        w = max(w, half(zq) * .35); y = uu * w * .985
        dip = -.012 * (1 - uu ** 2) * (1 - q ** 2)
        V.append(np.stack([X(zq) + wrap(y) + .003 + dip, y, np.full(nu, zq)], 1))
    b.add(np.concatenate(V), _grid(nv, nu), 5)
    # 腰托：两条软垫横过去
    for zq, w, r in ((.155, .165, .024), (.205, .150, .016)):
        y = np.linspace(-w, w, 24); P = np.stack([X(np.full(24, zq)) + wrap(y) - .030 + .006 * np.cos(y / w * 1.4), y, np.full(24, zq)], 1)
        b.add(*tube(P, r * np.sqrt(np.clip(1.03 - (y / w) ** 4, .05, 1)), 10, r2=.008, up=(1, 0, 0)), 4)
    # 背后的 Y 形骨架
    sp = spline([(-.055, 0, -.055), (-.075, 0, -.01), (-.070, 0, .08), (-.052, 0, .18), (-.056, 0, .27), (-.078, 0, .36)], 26)
    b.add(*tube(sp, np.linspace(.040, .026, 26), 12, r2=np.linspace(.013, .010, 26), up=(1, 0, 0)), 4)
    for sg in (-1, 1):
        P = spline([(-.078, sg * .004, .345), (-.092, sg * .06, .425), (-.082, sg * .145, .485), (X(np.array(.515)) + .018, sg * .222, .515)], 18)
        b.add(*tube(P, np.linspace(.019, .011, 18), 10, r2=.0085, up=(1, 0, 0)), 4)
        P = spline([(-.060, sg * .006, .17), (-.050, sg * .09, .15), (X(np.array(.14)) + .012, sg * .19, .135)], 14)
        b.add(*tube(P, np.linspace(.016, .010, 14), 10, r2=.008, up=(1, 0, 0)), 4)
    # 接坐垫底的 L 形连杆
    P = spline([(.090, 0, -.064), (.02, 0, -.068), (-.045, 0, -.062), (-.072, 0, -.02), (-.072, 0, .05)], 20)
    b.add(*tube(P, np.linspace(.036, .034, 20), 12, r2=.012, up=np.stack([-np.linspace(0, 1, 20), 0 * np.arange(20), np.linspace(1, .02, 20)], 1)), 3)
    # 头枕：立杆 + 弯的软垫（框加网）
    P = spline([(-.080, 0, .30), (-.090, 0, .42), (-.112, 0, .53), (-.108, 0, .60), (-.082, 0, .635)], 20)
    b.add(*tube(P, np.linspace(.022, .016, 20), 10, r2=.0085, up=(1, 0, 0)), 4)
    b.add(*tube([(-.092, -.028, .628), (-.092, .028, .628)], .012, 10), 3)
    m = 72; a = np.arange(m) * 2 * np.pi / m; p = 2 / 3.6
    y = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** p * .138; z = .640 + np.sign(np.sin(a)) * np.abs(np.sin(a)) ** p * .056 - .012 * (y / .138) ** 2
    hx = lambda y, z: -.062 + .050 * (np.abs(y) / .138) ** 2 - .5 * (z - .640) ** 2 / .06 + .10 * (z - .64)
    b.add(*tube(np.stack([hx(y, z), y, z], 1), .0105, 10, r2=.0095, up=out[:1], closed=True), 4)
    ring = np.linspace(0, 1, 7); V = np.concatenate([np.stack([hx(y * s, .640 + (z - .640) * s) + .004, y * s, .640 + (z - .640) * s], 1) for s in ring])
    F = _grid(7, m, True); b.add(V, F[np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) > 1e-12], 5)
    return b


def _base():
    """五爪，原点地面中心。"""
    b = B()
    hub = [(0, .070), (.040, .070), (.046, .076), (.048, .112), (.044, .122), (.036, .126), (.033, .150), (.0, .150)]
    b.add(*_out(lathe(hub, 28)), 4)
    for i in range(5):
        a = i * 2 * np.pi / 5; M = _R('z', a)
        P = spline([(.030, 0, .102), (.12, 0, .108), (.21, 0, .102), (.285, 0, .090), (.330, 0, .082)], 18)
        b.add(*tube(P, np.linspace(.030, .017, 18), 12, r2=np.linspace(.020, .0105, 18), up=(0, 0, 1)), 4, M)
        P2 = P[2:-3] + [0, 0, .0]; P2[:, 2] += np.linspace(.0195, .0125, len(P2))
        b.add(*tube(P2, np.linspace(.008, .005, len(P2)), 8, r2=.003, up=(0, 0, 1)), 4, M)          # 爪背上的筋
        b.add(*_out(lathe([(0, .060), (.0155, .060), (.0165, .066), (.0165, .090), (.012, .0965), (0, .098)], 16)), 4, _mul(M, _T(CR, 0, 0)))
    return b


def _out(VF, c=None):
    V, F = VF; c = V.mean(0) if c is None else c
    N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ok = np.linalg.norm(N, axis=1) > 1e-13
    if (N * (V[F].mean(1) - c)).sum() < 0: F = F[:, ::-1]
    return V, F[ok]


def _caster():
    """脚轮罩，原点在立轴正下方地面。滚动方向 +X，轮轴在 x=-TRAIL。"""
    b = B()
    b.add(*tube([(0, 0, .050), (0, 0, .068)], .0055, 10), 9)
    # 两轮之间的隔板连着盖在上半圈的罩子
    a = np.radians(np.linspace(-8, 188, 22)); r = WR + .0055
    P = np.stack([-TRAIL + r * np.cos(a), 0 * a, WR + r * np.sin(a)], 1)
    U = np.stack([np.cos(a), 0 * a, np.sin(a)], 1)
    b.add(*tube(P, .0235, 12, r2=.0032, up=U), 4)
    b.add(*rbox((.024, .0035, .022), .003, 2), 4, _T(-TRAIL + .003, 0, WR + .012))
    b.add(*rbox((.013, .012, .012), .005, 2), 4, _T(-.004, 0, .058))
    b.add(*tube([(-TRAIL, -.027, WR), (-TRAIL, .027, WR)], .0045, 10), 9)
    return b


def _wheel():
    """双轮，原点在轮心，轴是 Y。外侧五根辐条、五个透空缺口。"""
    b = B()
    for sg in (-1, 1):
        y0, y1 = .0055 * sg, .0235 * sg
        t = [(.0265, y0), (WR - .003, y0), (WR, y0 + .003 * sg), (WR, y1 - .004 * sg), (WR - .004, y1), (.0275, y1), (.0255, y1 - .003 * sg), (.0265, y0)]
        a = np.arange(30) * 2 * np.pi / 30; pr = np.array(t)
        V = np.stack([pr[:, :1] * np.cos(a), np.repeat(pr[:, 1:], 30, 1), pr[:, :1] * np.sin(a)], -1).reshape(-1, 3); F = _grid(len(t), 30, True)
        N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); C = V[F].mean(1); ri = np.hypot(C[:, 0], C[:, 2])
        rm = .031; Q = np.stack([C[:, 0] / ri * rm, 0 * ri + (y0 + y1) / 2, C[:, 2] / ri * rm], 1)
        if (N * (C - Q)).sum() < 0: F = F[:, ::-1]
        b.add(V, F, 4)
        b.add(*tube([(0, y0, 0), (0, y1 - .002 * sg, 0), (0, y1 + .001 * sg, 0)], [.0095, .0095, .007], 14), 4)
        for i in range(5):
            b.add(*rbox((.0105, .0045, .0030), .0015, 1), 3, _mul(_R('y', i * 2 * np.pi / 5), _T(.0175, y1 - .0065 * sg, 0)))
    return b


def _column():
    b = B()
    b.add(*tube([(0, 0, .13), (0, 0, .30), (0, 0, .305)], [.0265, .0265, .022], 20), 4)
    return b


def _piston():     # 原点在坐垫底，往下插
    b = B(); b.add(*tube([(0, 0, -.052), (0, 0, -.24)], .0142, 18), 9); b.add(*tube([(0, 0, -.050), (0, 0, -.072)], [.024, .020], 18), 3); return b


_pid = {}


def _p(R, name, fn):
    k = (id(R), name)
    if k not in _pid: _pid[k] = fn().reg(R, 'prop_' + name)
    return _pid[k]


CHAIR_STILL = dict(pos=(0, 0, 0), yaw=0., base=0., back=.10, lift=.6, swivel=np.zeros(5), roll=np.zeros(5), lean=0., pitch=0.)


def chair_mats(s):
    """状态 → 各部件矩阵"""
    s = {**CHAIR_STILL, **s}; p = np.asarray(s['pos'], float)
    yaw, base = float(s['yaw']), float(s['base'])
    sw = np.broadcast_to(np.asarray(s['swivel'], float), (5,)); ro = np.broadcast_to(np.asarray(s['roll'], float), (5,))
    # 横倾、俯仰都绕车身方向，支点在地面；被抬起的一侧轮子离地
    L, Pt = float(s['lean']), float(s['pitch'])
    Tilt = _mul(_T(*p), _R('z', yaw), _R('x', L), _R('y', Pt), _R('z', -yaw))
    k = np.array([np.cos(base + i * 2 * np.pi / 5) for i in range(5)]), np.array([np.sin(base + i * 2 * np.pi / 5) for i in range(5)])
    C = np.stack([k[0] * CR, k[1] * CR, 0 * k[0]], 1)
    low = min(0., float((Tilt[2, :3] @ C.T).min())); Tilt[2, 3] -= low          # 最低的脚轮正好着地
    Mb = _mul(Tilt, _R('z', base))
    zs = SEAT_Z - LIFT * .5 + LIFT * float(s['lift'])
    Ms = _mul(Tilt, _T(0, 0, zs), _R('z', yaw))
    # 底盘随椅背一点点跟着倾（同步倾仰）
    bk = float(s['back']); Ms2 = _mul(Ms, _R('y', -bk * .22))
    Mk = _mul(Ms2, _T(*BACK_PIVOT), _R('y', -bk * .78 - .10))
    cas = np.stack([_mul(Tilt, _T(*C[i]), _R('z', sw[i])) for i in range(5)])
    whl = np.stack([_mul(cas[i], _T(-TRAIL, 0, WR), _R('y', ro[i])) for i in range(5)])
    return dict(base=Mb, column=Mb, piston=Ms, seat=Ms2, back=Mk, caster=cas, wheel=whl)


_FN = dict(base=_base, column=_column, piston=_piston, seat=_seat, back=_back, caster=_caster, wheel=_wheel)


def chair(fr, R, s0, s1=None, color=(.030, .030, .033), wear=.45, dirt=.45, seed=7):
    """放一把转椅。s0/s1 = 快门开/关两刻的状态。"""
    s1 = dict(s0 if s1 is None else s1); r0 = np.broadcast_to(np.asarray(s0.get('roll', 0.), float), (5,))
    # 快门内按直线插值，转太多轮子会缩成一点，封顶约 30 度
    s1['roll'] = r0 + np.clip(np.broadcast_to(np.asarray(s1.get('roll', 0.), float), (5,)) - r0, -.5, .5)
    A = chair_mats(s0); Z = chair_mats(s1)
    for k, fn in _FN.items():
        a = A[k].reshape(-1, 3, 4).astype(F32); z = Z[k].reshape(-1, 3, 4).astype(F32); n = len(a)
        col = np.array(color) if k not in ('piston',) else np.array((.55, .55, .56))
        fr.add(_p(R, 'chair_' + k, fn), a, z, color=col.astype(F32), wear=np.full(n, wear, F32), dirt=np.full(n, dirt * (1.5 if k in ('wheel', 'caster', 'base') else 1.), F32), seed=np.full(n, seed, F32))


def chair_state(pos, yaw, vel=(0, 0), dist=None, yaw_rate=0., base=None, back=.10, lift=.6, lean=0., pitch=0., prev_dir=None, roll0=None, seed=3):
    """自动算脚轮。vel 地面速度(m/s)；dist 累计路程(米)，给了滚动角才连续；yaw_rate 底座自转角速度。
    base 默认跟着 yaw。速度几乎为零时用 prev_dir（世界角）或车身朝向。"""
    pos = np.asarray(pos, float); pos = np.append(pos, 0) if len(pos) == 2 else pos
    base = yaw if base is None else base
    rg = np.random.default_rng(seed); jit = rg.uniform(-.10, .10, 5)
    a = base + np.arange(5) * 2 * np.pi / 5; v = np.asarray(vel, float)[:2]
    vx = v[0] - yaw_rate * CR * np.sin(a); vy = v[1] + yaw_rate * CR * np.cos(a); sp = np.hypot(vx, vy)
    d0 = yaw if prev_dir is None else prev_dir
    w = np.clip(sp / .06, 0, 1); ref = np.stack([np.cos(d0 + jit * 5 * 1.2), np.sin(d0 + jit * 5 * 1.2)], 0) * .02 * (1 - w)
    sw = np.arctan2(vy + ref[1], vx + ref[0]) + jit * .4
    ro = (0. if dist is None else float(dist)) / WR + rg.uniform(0, 6.28, 5) if roll0 is None else np.asarray(roll0, float)
    return dict(pos=pos, yaw=float(yaw), base=float(base), back=float(back), lift=float(lift), swivel=sw, roll=ro, lean=float(lean), pitch=float(pitch))


def chair_track(posfn, yawfn, t, back=.10, lift=.6, lean=0., pitch=0., basefn=None, t0=0., lag=.10, seed=3):
    """posfn(t)->(x,y[,z])、yawfn(t)->弧度，自动求每个脚轮的方向（带滞后的甩尾感）和真实滚过的角度。
    从 t0 起按 1/48 秒积分，只由 t 决定，断点续渲一致。返回状态 dict。"""
    basefn = basefn or yawfn; rg = np.random.default_rng(seed); off = np.arange(5) * 2 * np.pi / 5
    n = max(2, int(np.ceil((t - t0) * 48)) + 1); ts = np.linspace(t0, max(t, t0 + 1e-4), n)
    P = np.array([np.asarray(posfn(x), float)[:2] for x in ts]); Bz = np.array([float(basefn(x)) for x in ts])
    C = P[:, None] + CR * np.stack([np.cos(Bz[:, None] + off), np.sin(Bz[:, None] + off)], -1)       # (n,5,2)
    d = np.diff(C, axis=0); dt = ts[1] - ts[0]
    h = np.array([np.cos(float(yawfn(t0)) + rg.uniform(-.7, .7, 5)), np.sin(float(yawfn(t0)) + rg.uniform(-.7, .7, 5))]).T
    h /= np.linalg.norm(h, axis=1, keepdims=True); ro = rg.uniform(0, 6.28, 5)
    for k in range(n - 1):
        s = np.linalg.norm(d[k], axis=1, keepdims=True)
        h = h + d[k] / (TRAIL * 1.6 + lag * s) ; h /= np.linalg.norm(h, axis=1, keepdims=True) + 1e-9   # 拖曳轮：走一小段路就顺过来
        ro = ro + (d[k] * h).sum(1) / WR
    p = np.asarray(posfn(t), float); p = np.append(p, 0) if len(p) == 2 else p
    return dict(pos=p, yaw=float(yawfn(t)), base=float(basefn(t)), back=float(back), lift=float(lift), swivel=np.arctan2(h[:, 1], h[:, 0]), roll=ro, lean=float(lean), pitch=float(pitch))


# ================= 折叠桌 =================
TW, TD, TH = .45, .30, .0095
LEG = .69


def _board():
    b = B()
    b.add(*rbox((TW, TD, TH), .0035, 2), 6, _T(0, 0, -TH))
    # 桌底的铁框：扁铁围一圈，两根横档
    z = -2 * TH - .011
    for sg in (-1, 1):
        b.add(*rbox((TW - .035, .0022, .0115), .0012, 1), 3, _T(0, sg * (TD - .022), z))
        b.add(*rbox((.0022, TD - .024, .0115), .0012, 1), 3, _T(sg * (TW - .034), 0, z))
        for s2 in (-1, 1):
            b.add(*rbox((.022, .0025, .018), .0015, 1), 3, _T(sg * .385, s2 * (TD - .028), z - .006))   # 铰链片
            b.add(*tube([(sg * .385, s2 * (TD - .040), z - .010), (sg * .385, s2 * (TD - .016), z - .010)], .0055, 10), 9)
    # 四角螺丝帽
    for x in (-1, 1):
        for y in (-1, 1):
            b.add(*_out(lathe([(0, .0006), (.0052, .0006), (.0060, -.0004), (.0062, -.003)], 12), np.array([0, 0, -.01])), 9, _T(x * .385, y * .262, 0))
    return b


def _leg(w):
    """U 形管，铰链轴在原点沿 Y，折叠时伸向 -X。"""
    def f():
        b = B(); r = .045; P = [(0, w, 0)]
        P += [(-x, w, 0) for x in np.linspace(.06, LEG - r, 8)]
        P += [(-(LEG - r) - r * np.sin(a), w - r + r * np.cos(a), 0) for a in np.linspace(.2, np.pi / 2, 7)]
        P = np.array(P); Q = P[::-1] * [1, -1, 1]; P = np.concatenate([P, Q[0:]])
        b.add(*tube(P, .0105, 12, up=(0, 0, 1)), 3)
        b.add(*tube([(-.20, -w, 0), (-.20, w, 0)], .0075, 10), 3)              # 横撑
        for s in (-1, 1):
            b.add(*tube([(-LEG + .006, s * (w - .105), 0), (-LEG + .006, s * (w - .065), 0)], .0135, 12), 4)     # 脚底的橡胶套
            b.add(*rbox((.013, .003, .013), .002, 1), 3, _T(0, s * (w + .0095), 0))
        return b
    return f


def table_mats(s):
    M = np.asarray(s['M'], float).reshape(3, 4); z = -2 * TH - .021
    A = _mul(M, _T(.385, 0, z - .001), _R('y', -float(s.get('legA', 0.))))
    Bm = _mul(M, _T(-.385, 0, z - .001), _R('z', np.pi), _R('y', -float(s.get('legB', 0.))))
    return M, A, Bm


def table(fr, R, s0, s1=None, color=(.42, .30, .18), wear=.7, dirt=.6, seed=11):
    a = table_mats(s0); z = table_mats(s1 if s1 is not None else s0)
    pid = (_p(R, 'table_top', _board), _p(R, 'table_legA', _leg(TD - .040)), _p(R, 'table_legB', _leg(TD - .068)))
    for i in range(3):
        fr.add(pid[i], a[i][None].astype(F32), z[i][None].astype(F32), color=np.array(color if i == 0 else (1.05, .86, .74), F32), wear=np.full(1, wear, F32), dirt=np.full(1, dirt, F32), seed=np.full(1, seed, F32))


# ================= 树 =================
def _tree(seed, quality=1.0):
    """平顶金合欢，高约 6 米，冠幅约 10 米。返回 (树干B, 树冠B)"""
    rg = np.random.default_rng(1000 + seed); w = B(); tips = []
    lean = rg.uniform(-.5, .5, 2); hf = rg.uniform(1.3, 1.9)
    top = 5.2
    P = spline([(0, 0, -.2), (lean[0] * .30, lean[1] * .30, hf * .45), (lean[0] * .55, lean[1] * .55, hf)], 9)
    w.add(*tube(P, np.array([.36, .26, .215, .20, .195, .19, .185, .16, .11]), 10), 8)
    f = P[6]; nl = rg.integers(3, 5); a0 = rg.uniform(0, 6.28)
    def limb(p, ang, rad0, z1, reach, r0, r1, wob):
        e = np.array([p[0] + np.cos(ang) * reach, p[1] + np.sin(ang) * reach, z1]); m1 = p + (e - p) * [.28, .28, .45] + rg.normal(0, wob, 3); m2 = p + (e - p) * [.62, .62, .80] + rg.normal(0, wob, 3)
        Q = spline([p, m1, m2, e], 11); w.add(*tube(Q, np.linspace(r0, r1, 11), 7), 8); return Q
    for i in range(nl):
        ang = a0 + i * 2 * np.pi / nl + rg.uniform(-.35, .35)
        Q = limb(f, ang, 0, rg.uniform(3.3, 4.0), rg.uniform(1.4, 2.3), .150, .040, .15)
        for j in range(rg.integers(3, 5)):
            p = Q[10 if j == 0 else rg.integers(5, 10)]; an = ang + rg.uniform(-1.0, 1.0)
            Q2 = limb(p, an, 0, top - rg.uniform(.35, .75), rg.uniform(1.1, 2.4), .046, .012, .08)
            for l in range(rg.integers(4, 6)):
                p2 = Q2[10 if l == 0 else rg.integers(4, 10)]; Q3 = limb(p2, an + rg.uniform(-1.3, 1.3), 0, top - rg.uniform(.05, .3), rg.uniform(.5, 1.3), .022, .007, .05)
                tips.append(Q3[-1])
    tips = np.array(tips)
    for i, V in enumerate(w.V): w.V[i] = V + (.05 * fbm(V * [2.2, 2.2, .8], 3, seed + 40))[:, None] * np.array([1., -.8, .3])
    # 树冠：每个梢头撑一片扁的叶云，底平顶微拱，边上参差
    c = B(); L = []; per = int(880 * quality)
    for t in tips:
        rr = rg.uniform(.55, 1.05); n = int(per * rr ** 2 / .64)
        r = rr * np.sqrt(rg.random(n)); a = rg.uniform(0, 6.283, n); u = rg.random(n)
        hh = .34 * np.sqrt(np.clip(1 - (r / rr) ** 2, 0, 1)) + .05
        z = t[2] - .10 + hh * u ** .75 * rg.uniform(.8, 1.2) - .05 * (r / rr) ** 2
        # 成簇
        q = np.stack([t[0] + r * np.cos(a), t[1] + r * np.sin(a), z], 1); L.append(q)
    L = np.concatenate(L)
    keep = noise3(L * [1.9, 1.9, 3.5], seed) + .55 * noise3(L * 4.6, seed + 5) > -.22; L = L[keep]
    # 小枝簇：叶片从簇心往外伸，羽状复叶用细长叶片
    n = len(L); an = rg.uniform(0, 6.283, n); el = rg.uniform(-.25, .75, n); ln = rg.uniform(.07, .16, n); wd = ln * rg.uniform(.20, .34, n)
    D = np.stack([np.cos(an) * np.cos(el), np.sin(an) * np.cos(el), np.sin(el)], 1); S = np.cross(D, rg.normal(size=(n, 3)) * .5 + [0, 0, 1.]); S /= np.linalg.norm(S, axis=1, keepdims=True)
    a, b2, c2, d = L, L + D * ln[:, None] * .5 + S * wd[:, None], L + D * ln[:, None], L + D * ln[:, None] * .5 - S * wd[:, None]
    V = np.stack([a, b2, c2, d], 1).reshape(-1, 3); k = np.arange(n)[:, None] * 4; F = np.concatenate([k + [0, 1, 2], k + [0, 2, 3]])
    c.add(V, F, 1)
    return w, c


def _inst(pos, yaw, scale):
    pos = np.atleast_2d(np.asarray(pos, float)); n = len(pos)
    if pos.shape[1] == 2: pos = np.concatenate([pos, np.zeros((n, 1))], 1)
    yaw = np.broadcast_to(np.asarray(yaw, float), (n,)); sc = np.asarray(scale, float)
    sc = np.broadcast_to(sc if sc.ndim == 2 else np.broadcast_to(sc, (n,))[:, None], (n, 3))
    M = np.zeros((n, 3, 4)); c, s = np.cos(yaw), np.sin(yaw)
    M[:, 0, 0] = c * sc[:, 0]; M[:, 0, 1] = -s * sc[:, 1]; M[:, 1, 0] = s * sc[:, 0]; M[:, 1, 1] = c * sc[:, 1]; M[:, 2, 2] = sc[:, 2]; M[:, :, 3] = pos
    return M.astype(F32)


def _scatter(fr, R, kind, nvar, make, pos, scale, seed, cols, dirt=.3, yaw=None):
    pos = np.atleast_2d(np.asarray(pos, float)); n = len(pos); rg = np.random.default_rng(int(seed) * 7919 + 13)
    y = rg.uniform(0, 6.283, n) if yaw is None else np.broadcast_to(np.asarray(yaw, float), (n,)); v = (np.arange(n) + int(seed)) % nvar; M = _inst(pos, y, scale); sh = rg.uniform(.82, 1.14, (n, 1))
    for k in range(nvar):
        i = np.where(v == k)[0]
        if not len(i): continue
        key = (id(R), kind, k)
        if key not in _pid:
            bs = make(k); bs = bs if isinstance(bs, tuple) else (bs,)
            _pid[key] = [b.reg(R, f'prop_{kind}{k}_{q}') for q, b in enumerate(bs)]
        for q, p in enumerate(_pid[key]):
            fr.add(p, M[i], None, color=(np.array(cols[q]) * sh[i]).astype(F32), wear=np.full(len(i), .3, F32), dirt=np.full(len(i), dirt, F32), seed=(i + seed * 17).astype(F32))


def tree(fr, R, pos, scale=1., seed=0, color=(.115, .135, .038), bark=(.150, .115, .085), yaw=None):
    """平顶金合欢，scale=1 高约 5.6 米、冠幅约 9 米。"""
    _scatter(fr, R, 'tree', 3, _tree, pos, scale, seed, (bark, color), yaw=yaw)


def _bush(k):
    rg = np.random.default_rng(300 + k); w = B(); L = []
    for i in range(16):
        a = rg.uniform(0, 6.283); r = rg.uniform(.15, .62); h = rg.uniform(.35, .95)
        P = spline([(0, 0, -.03), (np.cos(a) * r * .35, np.sin(a) * r * .35, h * .55), (np.cos(a) * r, np.sin(a) * r, h)], 6)
        w.add(*tube(P, np.linspace(.011, .003, 6), 5), 8)
        m = rg.integers(150, 260); t = rg.beta(2.4, 1., m) * 5; j = np.minimum(t.astype(int), 4); L.append(P[j] + (P[j + 1] - P[j]) * (t - j)[:, None] + rg.normal(0, .075, (m, 3)))
    L = np.concatenate(L); L[:, 2] = np.maximum(L[:, 2], .03); n = len(L); D = rg.normal(size=(n, 3)) + [0, 0, .5]; D /= np.linalg.norm(D, axis=1, keepdims=True); S = np.cross(D, rg.normal(size=(n, 3))); S /= np.linalg.norm(S, axis=1, keepdims=True)
    ln = rg.uniform(.03, .07, n)[:, None]; V = np.stack([L, L + D * ln * .5 + S * ln * .28, L + D * ln, L + D * ln * .5 - S * ln * .28], 1).reshape(-1, 3); q = np.arange(n)[:, None] * 4
    c = B(); c.add(V, np.concatenate([q + [0, 1, 2], q + [0, 2, 3]]), 1); return w, c


def bush(fr, R, pos, scale=1., seed=0, color=(.150, .150, .055)):
    """干旱的矮灌木，约 1 米高。"""
    _scatter(fr, R, 'bush', 3, _bush, pos, scale, seed, ((.16, .12, .085), color))


def _mound(k):
    """白蚁丘：主塔加两三根歪尖塔，表面粗砾。约 2.2 米。"""
    rg = np.random.default_rng(500 + k); b = B()
    sp = [(0, 0, 2.2, .62)] + [(rg.uniform(-.5, .5), rg.uniform(-.5, .5), rg.uniform(.9, 1.6), rg.uniform(.28, .42)) for _ in range(3)] + [(0, 0, .55, 1.15)]
    for q, (x, y, h, r) in enumerate(sp):
        nz, na = 70, 72; t = np.linspace(0, 1, nz)[:, None]; a = np.arange(na) * 2 * np.pi / na
        rad = r * (np.sqrt(np.clip(1 - t ** 3.2, 0, 1)) * (.76 - .42 * t) + .24 * (1 - t) ** 3)
        lx, ly = rg.uniform(-.18, .18, 2) * h
        P = np.stack([x + lx * t ** 1.6 + rad * np.cos(a), y + ly * t ** 1.6 + rad * np.sin(a), np.repeat(t * h - .05, na, 1)], -1)
        d = np.stack([np.cos(a) * np.ones_like(t), np.sin(a) * np.ones_like(t), np.zeros((nz, na))], -1)
        dv = .34 * fbm(P * [2.2, 2.2, .9] + q * 9, 3, k * 10 + q) + .16 * fbm(P * [7, 7, 4], 3, k * 10 + 5) + .05 * noise3(P * 26, 3)
        P = P + d * (dv * np.sqrt(np.clip(rad, 0.02, 1)) * .75)[..., None]
        b.add(*_out((P.reshape(-1, 3), _grid(nz, na, True)), np.array([x, y, h * .3])), 8)
    return b


def mound(fr, R, pos, scale=1., seed=0, color=(.300, .165, .095)):
    _scatter(fr, R, 'mound', 3, _mound, pos, scale, seed, (color,))


def _rock(k):
    b = B(); V, F = rbox((1, 1, 1), .75, 12); V /= np.linalg.norm(V, axis=1, keepdims=True)
    # 切几刀，出棱
    rg = np.random.default_rng(700 + k); V = V * (1 + .30 * fbm(V * 1.3 + k * 7, 3, k))[:, None]
    for _ in range(9):
        n = rg.normal(size=3); n /= np.linalg.norm(n); e = V @ n - rg.uniform(.58, .88); V = V - n * (np.clip(e, 0, None) * .88)[:, None]
    V = V * [.52, .42, .34] * (1 + .16 * fbm(V * 4.2, 4, k + 9) + .03 * noise3(V * 17, 2))[:, None]; V[:, 2] += .13
    b.add(*_out((V, F)), 8); return b


def rocks(fr, R, pos, scale=1., seed=0, color=(.245, .205, .165)):
    """石头，scale=1 约 1 米长，已半埋。"""
    _scatter(fr, R, 'rock', 5, _rock, pos, scale, seed, (color,))


def _cliff_face(y, t, h, w, seed):
    """崖面形状。y 横向米，t 0..1 从脚到顶。返回 (x 往前凸出, z)"""
    P = np.stack([y, 0 * y, t * h], -1)
    top = h * (1 + .10 * fbm(np.stack([y * .35, 0 * y, 0 * y], -1), 3, seed))
    big = .75 * fbm(np.stack([y * .30, 0 * y + 3, t * .25], -1), 3, seed + 1)                            # 大的凹凸
    wob = .22 * noise3(np.stack([y * .5, 0 * y, t * h * .8], -1), seed + 2)
    g1 = np.abs(noise3(np.stack([(y + wob) * 1.15, 0 * y, t * h * .16], -1), seed + 3))                   # 竖向冲沟：尖谷
    g2 = np.abs(noise3(np.stack([(y + wob) * 3.1, 0 * y, t * h * .35], -1), seed + 4))
    gul = -.50 * (1 - np.clip(g1 * 2.4, 0, 1)) ** 1.5 * (.35 + .65 * t) - .17 * (1 - np.clip(g2 * 2.2, 0, 1)) ** 1.4
    lay = .055 * noise3(np.stack([y * .4, 0 * y, t * h * 6.5], -1), seed + 5)                             # 土层
    clod = fbm(P * [2.6, 1, 3.4] + 5, 4, seed + 6); fine = .13 * clod + .050 * np.abs(noise3(P * 9.5, seed + 7)) + .026 * noise3(P * 23, seed + 10)
    fine = fine + .07 * np.clip(noise3(P * [3.3, 1, 5.2], seed + 11) - .25, 0, 1) * (t < .5)                                     # 崖脚散的土块
    slope = (1 - t) ** 2.6 * .85 - t * .22 + .10 * np.clip((t - .93) / .07, 0, 1) + .50 * np.exp(-t * 16)                         # 脚下堆土，顶上略探
    talus = np.exp(-t * 7) * (.28 * np.clip(fbm(np.stack([y * 1.1, 0 * y, 0 * y], -1), 3, seed + 8) + .3, 0, 1))
    return big + gul * np.clip(t * 5, 0, 1) + lay + fine + slope + talus, t * top


def _cliff_mesh(h, w, seed, mat):
    def f():
        b = B(); nt, ny = 110, int(w * 28); y = np.linspace(-w / 2, w / 2, ny); t = np.linspace(-.04, 1, nt)
        T, Y = np.meshgrid(t, y, indexing='ij'); X, Z = _cliff_face(Y, np.clip(T, 0, 1), h, w, seed); Z = Z + np.minimum(T, 0) * h; X = X + np.clip(-T, 0, 1) * 4
        V = np.stack([X, Y, Z], -1).reshape(-1, 3); F = _grid(nt, ny); N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        if N[:, 0].sum() < 0: F = F[:, ::-1]
        b.add(V, F, mat)
        # 崖顶往后铺 9 米
        nb = 26; s = np.linspace(0, 1, nb)[:, None] ** 1.6; Xt, Zt = X[-1], Z[-1]; Xb = Xt * (1 - s) + (-9.) * s
        Zb = Zt * (1 - s) + h * s + .05 * noise3(np.stack([Xb * 1.7, np.broadcast_to(y, Xb.shape), 0 * Xb], -1), seed + 9) * np.clip(s * 12, 0, 1)
        V = np.stack([Xb, np.broadcast_to(y, Xb.shape), Zb], -1).reshape(-1, 3); F = _grid(nb, ny); N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        if N[:, 2].sum() < 0: F = F[:, ::-1]
        b.add(V, F, mat); return b
    return f


def _cliff_fringe(h, w, seed):
    """崖顶探头的干草和垂下来的草根"""
    def f():
        rg = np.random.default_rng(900 + seed); b = B(); n = int(w * 420); y = rg.uniform(-w / 2, w / 2, n); keep = (noise3(np.stack([y * 1.4, 0 * y, 0 * y], 1), seed) + .6 * noise3(np.stack([y * 4.5, 0 * y, 0 * y], 1), seed + 1) + rg.normal(0, .25, n)) > .12; y = y[keep]; n = len(y)
        X, Z = _cliff_face(y, np.ones(n), h, w, seed); back = rg.exponential(.35, n); hang = rg.random(n) < .12
        P = np.stack([X - np.where(hang, 0, back), y, Z - .02], 1); ln = np.where(hang, rg.uniform(.10, .40, n), rg.uniform(.16, .52, n))
        a = rg.uniform(0, 6.283, n); D = np.stack([np.cos(a) * .35 + .15, np.sin(a) * .35, np.where(hang, .15, 1.)], 1); G = np.stack([np.where(hang, .10, .30 * np.cos(a)), .30 * np.sin(a), np.where(hang, -1., -.25)], 1)
        s = np.array([0, .35, .7, 1.])[None, :, None]; C = P[:, None] + ln[:, None, None] * (D[:, None] * s * (1 - .5 * s * hang[:, None, None]) + G[:, None] * s ** 2)
        W = np.stack([-np.sin(a), np.cos(a), 0 * a], 1)[:, None] * (np.array([1, .85, .55, .08])[None, :, None] * .0035)
        V = np.stack([C - W, C + W], 2).reshape(-1, 3); q = np.arange(n)[:, None] * 8
        F = np.concatenate([q + [2 * j + o for o in tri] for j in range(3) for tri in ((0, 1, 3), (0, 3, 2))]); b.add(V, F, 1); return b
    return f


def cliff(fr, R, pos=(0, 0, 0), yaw=0., h=2.5, w=14., seed=0, color=(.270, .168, .098), mat=8, grass=(.42, .33, .16)):
    """陡土崖。崖面朝自身 +X，原点在崖脚正中，崖体往 -X 铺 9 米。想让凳子贴住崖面，用 cliff_x 查崖面位置。"""
    nm = f'cliff_{h:.2f}_{w:.1f}_{seed}_{mat}'; M = _inst(pos, yaw, 1.)
    fr.add(_p(R, nm, _cliff_mesh(h, w, seed, mat)), M, None, color=np.array(color, F32), dirt=np.full(1, .4, F32))
    if grass is not None: fr.add(_p(R, nm + 'g', _cliff_fringe(h, w, seed)), M, None, color=np.array(grass, F32))


def cliff_x(y, z=.3, h=2.5, w=14., seed=0):
    """崖面在自身坐标 (y,z) 处的 x，贴近它放东西用。"""
    y = np.atleast_1d(np.asarray(y, float)); X, _ = _cliff_face(y, np.full(y.shape, z / h), h, w, seed); return X
