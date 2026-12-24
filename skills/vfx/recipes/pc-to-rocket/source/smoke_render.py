"""点火段的烟和火：光线步进渲染。

读 smoke_sim.py 存好的烟场，算主光、环境光、火光三种照明（都带自阴影），
再逐像素往里走，边走边补细节噪声。火柱、激波菱形、桌面上摊开的火、火花也在这里。
输出 1080p 预乘透明的线性 RGBA，颜色是场景线性值，跟 Blender 渲出来的线性图直接相加。
"""
import os, math, time
import smoke_sim as SM
import numpy as np
import cv2
from scipy.ndimage import uniform_filter1d
from numba import njit, prange
from smoke_sim import tri, wrap3, _ss, DX, O, NZ, NY, NX, BL
import timeline as TL

# ---------------------------------------------------------------- 可调的样子
LOOK = dict(
    key_dir=(-60.0, -40.0, 55.0),       # 指向主光（左前上方）
    key=(1.62, 1.46, 1.25),             # 主光照在白烟上的亮度
    sky=(0.145, 0.175, 0.24),          # 四周补光
    bounce=(0.050, 0.030, 0.018),       # 桌面反上来的一点暖
    flame_col=(1.0, 0.345, 0.075),
    flame_w=95000.0,                    # 火光功率，单位同 Blender 点光（瓦）
    ext=1.7,                            # 烟的浓度，每厘米
    erode=0.62,                         # 细节咬进去多深
    puff=(0.20, 0.72),                  # 鼓包把烟面推出去、挖进去的范围
    glow=0.6,                           # 盖满以后烟缝里透出的余火
    clear=22.0,                         # 镜头前这么深以内不留烟，主光能照到烟墙正面
    hot=(0.16, 0.48),                   # 热到这个程度烟就化掉，火柱周围是透的
    core=3.0, plume=0.62,               # 火柱亮芯、外焰亮度
    shutter=0.42,
    lone=(0.05, 0.17),                  # 九厘米见方里平均浓度低于这个数的，算散碎的小烟
)


# ---------------------------------------------------------------- 细节噪声（鼓包状，可平铺）
@njit(parallel=True, fastmath=True, cache=True)
def _worley(n, c, pts):
    """离最近种子的距离，c 个格一周期。"""
    out = np.empty((n, n, n), np.float32)
    s = c / n
    for k in prange(n):
        for j in range(n):
            for i in range(n):
                z = k * s; y = j * s; x = i * s
                kz = int(z); ky = int(y); kx = int(x); m = 9.0
                for a in range(-1, 2):
                    for b in range(-1, 2):
                        for d in range(-1, 2):
                            q = pts[(kz + a) % c, (ky + b) % c, (kx + d) % c]
                            e = (kz + a + q[0] - z) ** 2 + (ky + b + q[1] - y) ** 2 + (kx + d + q[2] - x) ** 2
                            if e < m: m = e
                out[k, j, i] = math.sqrt(m)
    return out


_NOISE = None


def noises():
    """billow：0..1，鼓包处高。flow：普通平滑噪声，给火用。"""
    global _NOISE
    if _NOISE is None:
        p = os.path.join(SM.CACHE, 'noise_v2.npz')
        if not os.path.exists(p):
            os.makedirs(SM.CACHE, exist_ok=True)
            r = np.random.default_rng(11); b = 0; n = 128
            for c, a in ((4, .52), (8, .30), (16, .18)):
                w = _worley(n, c, r.random((c, c, c, 3)).astype(np.float32))
                b = b + a * np.clip(1 - w / .95, 0, 1)
            lo, hi = np.percentile(b, [1, 99]); b = np.clip((b - lo) / (hi - lo), 0, 1)
            fl = SM.tile_noise(128, [(4, .55), (8, .55), (16, .4), (28, .25)], 23)
            np.savez(p, b=b.astype(np.float32), f=fl)
        z = np.load(p); _NOISE = (z['b'], z['f'])
    return _NOISE


# ---------------------------------------------------------------- 照明网格
@njit(parallel=True, fastmath=True, cache=True)
def _sweep(d, dx, sx, sy, up, ext, tau):
    """沿一个方向扫过去算光学厚度。sx, sy 是走一层 z 横移几格；up=1 光从上面来，-1 从下面来。"""
    nz, ny, nx = d.shape
    ds = np.float32(.5 * dx * ext * math.sqrt(1 + sx * sx + sy * sy))
    ix = math.floor(sx); fx = np.float32(sx - ix); iy = math.floor(sy); fy = np.float32(sy - iy)
    ix = int(ix); iy = int(iy)
    for kk in range(nz):
        k = nz - 1 - kk if up > 0 else kk
        kp = k + 1 if up > 0 else k - 1
        for j in prange(ny):
            if kk == 0:
                for i in range(nx): tau[k, j, i] = ds * d[k, j, i]
                continue
            j0 = j + iy; j1 = j0 + 1
            if j0 < 0 or j1 >= ny:
                for i in range(nx): tau[k, j, i] = ds * d[k, j, i]
                continue
            a = max(0, -ix); b = min(nx, nx - 1 - ix)
            for i in range(0, a): tau[k, j, i] = ds * d[k, j, i]
            for i in range(b, nx): tau[k, j, i] = ds * d[k, j, i]
            for i in range(a, b):
                q = (1 - fy) * ((1 - fx) * (tau[kp, j0, i + ix] + ds * d[kp, j0, i + ix]) + fx * (tau[kp, j0, i + ix + 1] + ds * d[kp, j0, i + ix + 1])) \
                    + fy * ((1 - fx) * (tau[kp, j1, i + ix] + ds * d[kp, j1, i + ix]) + fx * (tau[kp, j1, i + ix + 1] + ds * d[kp, j1, i + ix + 1]))
                tau[k, j, i] = q + ds * d[k, j, i]


@njit(inline='always', fastmath=True)
def _ms(t):
    """多次散射近似：厚处不会死黑，边缘透光。"""
    return .62 * math.exp(-t) + .26 * math.exp(-.28 * t) + .12 * math.exp(-.08 * t)


@njit(parallel=True, fastmath=True, cache=True)
def _ms_inplace(a):
    for k in prange(a.shape[0]):
        for j in range(a.shape[1]):
            for i in range(a.shape[2]):
                a[k, j, i] = _ms(a[k, j, i])


@njit(parallel=True, fastmath=True, cache=True)
def _half(d):
    nz, ny, nx = d.shape[0] // 2, d.shape[1] // 2, d.shape[2] // 2
    o = np.empty((nz, ny, nx), np.float32)
    for k in prange(nz):
        for j in range(ny):
            for i in range(nx):
                s = np.float32(0)
                for a in range(2):
                    for b in range(2):
                        for c in range(2):
                            s += d[2 * k + a, 2 * j + b, 2 * i + c]
                o[k, j, i] = s * np.float32(.125)
    return o


@njit(parallel=True, fastmath=True, cache=True)
def _flame_grid(d, dx, ox, oy, src, ext, out):
    """每格到几个火点的透过率除以距离平方。"""
    nz, ny, nx = d.shape
    ns = src.shape[0]
    for k in prange(nz):
        for j in range(ny):
            for i in range(nx):
                x = ox + (i + .5) * dx; y = oy + (j + .5) * dx; z = (k + .5) * dx
                s = 0.0
                for q in range(ns):
                    ex = src[q, 0] - x; ey = src[q, 1] - y; ez = src[q, 2] - z
                    r2 = ex * ex + ey * ey + ez * ez; r = math.sqrt(r2)
                    m = min(40, max(4, int(r / (1.3 * dx))))
                    h = 1.0 / m; t = 0.0
                    for a in range(m):
                        f = (a + .5) * h
                        t += tri(d, k + f * ez / dx, j + f * ey / dx, i + f * ex / dx)
                    t *= ext * r * h
                    s += src[q, 3] * (.45 * math.exp(-.8 * t) + .33 * math.exp(-.22 * t) + .22 * math.exp(-.055 * t)) / (r2 + src[q, 4])
                out[k, j, i] = s


@njit(parallel=True, fastmath=True, cache=True)
def _amb(taus, wt, out):
    nd, nz, ny, nx = taus.shape
    for k in prange(nz):
        for j in range(ny):
            for i in range(nx):
                s = 0.0
                for q in range(nd):
                    s += wt[q] * (.7 * math.exp(-.55 * taus[q, k, j, i]) + .3 * math.exp(-.12 * taus[q, k, j, i]))
                out[k, j, i] = s


@njit(parallel=True, fastmath=True, cache=True)
def _carve(D, S, T, NB, qa, qb, wa, wb, dq, dxh, cx, cy, cz, ax, ay, az, clear, h0, h1, p0, p1):
    """把鼓包烘进密度（S 是抹软的密度，拿噪声当门槛去切），挖掉镜头跟前的烟，化掉火边上的烟。"""
    nz, ny, nx = D.shape
    r = D.shape[0] // T.shape[0]
    for k in prange(nz):
        z = (k + .5) * dxh
        for j in range(ny):
            y = ORY + (j + .5) * dxh
            for i in range(nx):
                d = tri(S, k * .5 - .25, j * .5 - .25, i * .5 - .25)
                if d < .06:
                    D[k, j, i] = 0; continue
                x = ORX + (i + .5) * dxh
                gx = (i + .5) * dxh / dq - .5; gy = (j + .5) * dxh / dq - .5; gz = z / dq - .5
                if d < p1 + .12:
                    n = 0.0
                    if wa > .02: n += wa * (wrap3(NB, (z + tri(qa[2], gz, gy, gx)) / 21., (y + tri(qa[1], gz, gy, gx)) / 21., (x + tri(qa[0], gz, gy, gx)) / 21.) - .5)
                    if wb > .02: n += wb * (wrap3(NB, (z + tri(qb[2], gz, gy, gx)) / 21. + .4, (y + tri(qb[1], gz, gy, gx)) / 21. + .2, (x + tri(qb[0], gz, gy, gx)) / 21.) - .5)
                    n = min(1., max(0., .5 + n / math.sqrt(wa * wa + wb * wb)))
                    c = p1 + (p0 - p1) * n
                    d = _ss(c - .14, c + .14, d)
                else: d = 1.0
                t = tri(T, (k + .5) / r - .5, (j + .5) / r - .5, (i + .5) / r - .5)
                if t > h0: d *= 1 - _ss(h0, h1, t)
                f = (x - cx) * ax + (y - cy) * ay + (z - cz) * az
                if f < clear + 16.:
                    n = wa * wrap3(NB, (z + tri(qa[2], gz, gy, gx)) / 46., (y + tri(qa[1], gz, gy, gx)) / 46., (x + tri(qa[0], gz, gy, gx)) / 46.) \
                        + wb * wrap3(NB, (z + tri(qb[2], gz, gy, gx)) / 46. + .3, (y + tri(qb[1], gz, gy, gx)) / 46., (x + tri(qb[0], gz, gy, gx)) / 46.)
                    c = clear + 13. * (1 - n)
                    d -= 1.15 * (1 - _ss(c - 1.2, c + 1.2, f))
                D[k, j, i] = max(d, np.float32(0.))


def flame_sources(frame):
    """火光拆成几个点：沿火柱几个，加桌面上摊开的一个。每行 x y z 权重 软半径平方。"""
    n = SM.nozzle(frame); q = SM.thrust(frame) * SM.flicker(frame)
    L = SM.flame_length(frame)
    rows = []
    for f, w in ((.10, .20), (.38, .30), (.72, .22)):
        z = n[2] - f * L
        rows.append((n[0], n[1], max(z, 1.2), w * q, 9.0))
    hit = float(np.clip((L * 1.05 - n[2]) / (L * .6), 0, 1))
    rows.append((n[0], n[1], 2.2, .45 * q * hit, 30.0))
    return np.array(rows, np.float64)


def flame_light(frame):
    """给 Blender 用的灯。返回列表，每个是 dict：pos 世界坐标，color 线性 RGB，energy 瓦（点光），radius 软半径。
    点火前返回空列表。亮度和烟里的火光是同一套数，抖动同步。"""
    if SM.thrust(frame) <= 0:
        return []
    out = []
    for x, y, z, w, r2 in flame_sources(frame):
        if w * LOOK['flame_w'] > 1:
            out.append(dict(pos=(float(x), float(y), float(z)), color=tuple(LOOK['flame_col']),
                            energy=float(w * LOOK['flame_w']), radius=float(max(1.5, math.sqrt(r2) * .6))))
    return out


_LIT = {}


def lighting(frame, cam):
    """读烟场、算照明。同一帧同一镜头只算一次。"""
    ck = (frame, np.asarray(cam, np.float32).tobytes())
    if ck in _LIT:
        return _LIT[ck]
    _LIT.clear()
    if frame < SM.F0:
        _LIT[ck] = None
        return None
    s = SM.load(min(frame, SM.F1 - 1))
    lut = (np.arange(256, dtype=np.float32) / 255) ** 2
    D = lut[s['D']]
    T = s['T'].astype(np.float32); wa, wb = SM.uv_weights(min(frame, SM.F1 - 1))
    qa = s['qa'].astype(np.float32); qb = s['qb'].astype(np.float32); c = np.asarray(cam, float)
    S = _half(D)
    for ax in (0, 1, 2):
        for _ in range(2): S = uniform_filter1d(S, 3 if SM.RES == 2 else 2, axis=ax, mode='nearest')
    _carve(D, S, T, noises()[0], qa, qb, wa, wb, SM.DX * (NZ // 64), DX / 2, c[0, 3], c[1, 3], c[2, 3], -c[0, 2], -c[1, 2], -c[2, 2],
           LOOK['clear'], *LOOK['hot'], *LOOK['puff'])
    lx, ly, lz = np.array(LOOK['key_dir'], float) / np.linalg.norm(LOOK['key_dir'])
    # 离开大烟团的小碎块渐渐隐掉，不会一帧之内冒出来
    q = D
    for ax in (0, 1, 2): q = uniform_filter1d(q, max(3, int(round(9. / (DX / 2)))), axis=ax, mode='nearest')
    q = np.clip((q - LOOK['lone'][0]) / (LOOK['lone'][1] - LOOK['lone'][0]), 0, 1); D *= q * q * (3 - 2 * q)
    e = LOOK['ext']
    K = np.empty_like(D); _sweep(D, DX / 2, lx / lz, ly / lz, 1, e, K); _ms_inplace(K)
    d1 = _half(D); d2 = d1 if SM.RES == 1 else _half(d1)
    dx2 = DX if SM.RES == 1 else DX * 2
    dirs = [(0, 0, 1), (1.3, 0, 1), (-1.3, 0, 1), (0, -1.6, 1), (0, 1.3, 1)]
    taus = np.empty((6,) + d2.shape, np.float32)
    for i, (a, b, u) in enumerate(dirs): _sweep(d2, dx2, float(a), float(b), 1, e, taus[i])
    _sweep(d2, dx2, 0.0, 0.0, -1, e, taus[5])
    A = np.empty(d2.shape, np.float32); _amb(taus[:5], np.array([.26, .15, .19, .28, .12]), A)
    B = np.empty(d2.shape, np.float32); _amb(taus[5:], np.array([1.0]), B)
    src = flame_sources(frame); src[:, 2] = np.minimum(src[:, 2], 60.0)      # 火箭出画以后，顶上还留着一片暖光
    gl = LOOK['glow'] * SM._sm(TL.FULL_SMOKE - 14, TL.FULL_SMOKE - 2, frame) * (1 - .55 * SM._sm(TL.FULL_SMOKE, TL.END, frame)) * SM.flicker(frame)
    if gl > 0:                                      # 余火藏在烟墙后面一点，跟着镜头摆位
        p = c[:3, 3] - c[:3, 2] * (LOOK['clear'] + 24) + c[:3, 1] * 5 + c[:3, 0] * 7
        src = np.vstack([src, [p[0], p[1], p[2], gl, 40.0]])
    F = np.empty(d2.shape, np.float32)
    _flame_grid(d2, dx2, O[0], O[1], src, e, F)
    F *= LOOK['flame_w'] / (4 * math.pi) / math.pi
    blk = SM.block_active(D, 1, 4e-3)
    G = np.stack([A, B, F], -1)
    _LIT[ck] = dict(D=D, K=K, G=G, dx2=dx2, blk=blk, T=T, qa=qa, qb=qb,
                       vel=s['vel'].astype(np.float32), dq=SM.DX * (NZ // 64), d1=d1)
    return _LIT[ck]


# ---------------------------------------------------------------- 火
@njit(inline='always', fastmath=True)
def _flame(x, y, z, nzx, nzy, nzz, L, th, tm, core, plume, N):
    """火柱加桌面火的发光（每厘米），返回线性 RGB。"""
    x -= nzx; y -= nzy
    r = math.sqrt(x * x + y * y)
    s = nzz - z
    R = G = B = 0.0
    if s > -.3 and s < L * 1.35 and r < 9.0:
        f = s / L
        n1 = wrap3(N, z / 34. + tm * 7.5, y / 15., x / 15.)
        n2 = wrap3(N, z / 13. + tm * 15., y / 6. + .4, x / 6. + .7)
        fade_in = _ss(-.3, .2, s)
        # 外焰：越往下越宽越散，边缘被湍流撕开
        ro = 2.55 + .035 * s + 1.15 * _ss(.15, 1.0, f)
        e = r / ro + (.30 * n1 + .22 * n2) * (.25 + 1.0 * f)
        o = math.exp(-1.6 * e * e * e * e) * fade_in * (1 - _ss(.45, 1.12, f + .22 * n1 + .10 * n2))
        a = plume * o * th
        hot = max(0., 1 - r / (ro * .95)) * (1 - .75 * f)
        R += a * 1.0; G += a * (.30 + .38 * hot); B += a * (.045 + .22 * hot * hot)
        # 亮芯：细长，带激波菱形
        cell = 4.6 + .035 * s
        ph = s / cell
        pinch = .5 + .5 * math.cos(6.2832 * (ph - .12))
        rc = (1.05 * (1 - .60 * f) + .10 * n2) * (.80 + .20 * pinch)
        c = math.exp(-(r / max(rc, .15)) ** 2 * 1.3) * fade_in * (1 - _ss(.50, .92, f + .08 * n1))
        dec = math.exp(-1.3 * f)
        # 菱形：两头尖中间鼓的亮块
        q = abs(ph - .62 - round(ph - .62)) * cell            # 离菱形中心的纵向距离
        dia = 1 - (q / 1.7 + r / 1.15)
        dia = max(0., dia); dia = dia * dia * (3 - 2 * dia) * dec * (1 if s > 1.0 else 0)
        b = core * th * (c * (.34 + .18 * pinch) * (.55 + .45 * dec) + 2.4 * dia)
        R += b * 1.0; G += b * (.74 + .10 * dia); B += b * (.42 + .34 * dia)
    # 打到桌面摊开的火
    reach = L * 1.1 - nzz
    if reach > 0 and z < 8.0 and r < 24.0:
        k = min(1., reach / (L * .55)) * th
        ir = 1 / (r + .3)
        # 一条条往外窜的火舌：绕圈方向粗，径向拉长，贴着桌面往外跑
        n1 = wrap3(N, (r - tm * 120.) / 60., y * ir * .19 + .3, x * ir * .19 + .6)
        n2 = wrap3(N, z / 16. - tm * 1.2, y / 21. - y * ir * tm * 4.5, x / 21. - x * ir * tm * 4.5)
        rr = 12.5 + 5.0 * n1 + 3.0 * n2
        h = 1.2 + .24 * r + (.6 + .16 * r) * n2 * _ss(2., 8., r)
        g = 1 - _ss(.35, 1.05, r / max(rr, 2.) + .35 * (z / max(h, .4)) ** 2)
        g *= math.exp(-(z / max(h, .4)) ** 2) * k * max(0., .8 + .45 * n2)
        hot = math.exp(-r / 4.0) * math.exp(-z / 2.)
        a = plume * 1.7 * g * (.35 + .65 * math.exp(-r / 8.))
        R += a; G += a * (.29 + .42 * hot); B += a * (.04 + .22 * hot * hot)
    return R, G, B


@njit(inline='always', fastmath=True)
def _detail(d, x, y, z, t, L, qa, qb, dq, wa, wb, NB, er, pix):
    """把鼓包细节咬进密度边缘。纹理坐标跟着烟走，所以不会在原地闪。"""
    gx = (x - ORX) / dq - .5; gy = (y - ORY) / dq - .5; gz = z / dq - .5
    n = 0.0
    fine = 1 - _ss(.045, .13, pix)
    if wa > .02:
        ax = x + tri(qa[0], gz, gy, gx); ay = y + tri(qa[1], gz, gy, gx); az = z + tri(qa[2], gz, gy, gx)
        m = wrap3(NB, az / 14., ay / 14., ax / 14.)
        m2 = wrap3(NB, az / 4.7 + .3, ay / 4.7, ax / 4.7)
        m = .62 * m + .38 * m2
        if fine > .01: m += .22 * fine * (wrap3(NB, az / 1.45, ay / 1.45 + .4, ax / 1.45) - .5)
        n += wa * m
    if wb > .02:
        ax = x + tri(qb[0], gz, gy, gx); ay = y + tri(qb[1], gz, gy, gx); az = z + tri(qb[2], gz, gy, gx)
        m = wrap3(NB, az / 14. + .5, ay / 14. + .3, ax / 14.)
        m2 = wrap3(NB, az / 4.7, ay / 4.7, ax / 4.7 + .6)
        m = .62 * m + .38 * m2
        if fine > .01: m += .22 * fine * (wrap3(NB, az / 1.45, ay / 1.45, ax / 1.45 + .4) - .5)
        n += wb * m
    c = er * (1 - n)
    return min(1.0, max(0.0, (d - c) / (1 - c) * 1.25)), n


ORX, ORY = float(O[0]), float(O[1])


@njit(parallel=True, fastmath=True, cache=True)
def _march(W, H, cam, fx, depth, depth2, cover, two, D, K, G, blk, T, qa, qb, vel, dxh, dx2, dxl, dq, wa, wb, NB, NF,
           key, sky, bounce, fcol, kd, ext, er, noz, L, th, tm, core, plume, jit, has):
    """逐像素往里走。cam 4x4；depth 是沿视线轴的深度。返回颜色、透过率、运动矢量用的深度。"""
    out = np.zeros((H, W, 4), np.float32)
    mid = np.zeros((H, W), np.float32)
    cx, cy, cz = cam[0, 3], cam[1, 3], cam[2, 3]
    nz, ny, nx = D.shape
    bx1 = ORX + nx * dxh; by1 = ORY + ny * dxh; bz1 = nz * dxh
    bs = BL * dxh
    for py in prange(H):
        for px in range(W):
            a = (px + .5 - W * .5) / fx; b = -(py + .5 - H * .5) / fx
            dxr = cam[0, 0] * a + cam[0, 1] * b - cam[0, 2]
            dyr = cam[1, 0] * a + cam[1, 1] * b - cam[1, 2]
            dzr = cam[2, 0] * a + cam[2, 1] * b - cam[2, 2]
            il = 1 / math.sqrt(dxr * dxr + dyr * dyr + dzr * dzr)
            dxr *= il; dyr *= il; dzr *= il
            zd = 1 / il                                 # 轴向深度换算到视线距离
            t_end = depth[py, px] * zd
            t_fg = depth2[py, px] * zd if two else 1e9
            if dzr < -1e-6: t_end = min(t_end, -cz / dzr)
            t_end = min(t_end, 400.0)
            # 烟盒子
            t0 = 0.0; t1 = t_end
            for o_, d_, lo, hi in ((cx, dxr, ORX, bx1), (cy, dyr, ORY, by1), (cz, dzr, 0.0, bz1)):
                if abs(d_) < 1e-9: d_ = 1e-9
                u0 = (lo - o_) / d_; u1 = (hi - o_) / d_
                if u0 > u1: u0, u1 = u1, u0
                t0 = max(t0, u0); t1 = min(t1, u1)
            # 火盒子（竖直圆柱）
            f0 = 1e9; f1 = -1e9
            if th > 0:
                ox_ = cx - noz[0]; oy_ = cy - noz[1]
                A = dxr * dxr + dyr * dyr + 1e-12
                for R_, zl, zh in ((9.0, 0.0, noz[2] + .3), (24.0, 0.0, 8.0 if L * 1.1 > noz[2] else -1.0)):
                    Bq = ox_ * dxr + oy_ * dyr; C = ox_ * ox_ + oy_ * oy_ - R_ * R_
                    q = Bq * Bq - A * C
                    if q <= 0 or zh < 0: continue
                    q = math.sqrt(q); u0 = (-Bq - q) / A; u1 = (-Bq + q) / A
                    dz_ = dzr if abs(dzr) > 1e-9 else 1e-9
                    w0 = (zl - cz) / dz_; w1 = (zh - cz) / dz_
                    if w0 > w1: w0, w1 = w1, w0
                    u0 = max(u0, w0, 0.0); u1 = min(u1, w1, t_end)
                    if u0 < u1: f0 = min(f0, u0); f1 = max(f1, u1)
            t = min(t0, f0) if t0 < t1 else f0
            te = max(t1 if t0 < t1 else -1.0, f1)
            Tr = 1.0; R = Gc = Bc = 0.0
            sR = sG = sB = 0.0; sT = 1.0; hit = False
            # 交错抖动，把分层打散成细颗粒
            jt = 52.9829189 * ((.06711056 * (px + 5.588238 * jit) + .00583715 * (py + 5.588238 * jit)) % 1.0); jt -= math.floor(jt)
            first = True
            tmid = te
            while t < te:
                if two and not hit and t >= t_fg:
                    hit = True; sR = R; sG = Gc; sB = Bc; sT = Tr
                inf = t >= f0 - 1e-4 and t < f1
                h = min(max(.0050 * t, .10), .85 * dxh * 1.6)
                if inf: h = min(h, .30)
                x = cx + dxr * t; y = cy + dyr * t; z = cz + dzr * t
                ins = has and t >= t0 and t < t1
                emp = True
                if ins:
                    bi = int((x - ORX) / bs); bj = int((y - ORY) / bs); bk = int(z / bs)
                    if bi >= 0 and bj >= 0 and bk >= 0 and bk < blk.shape[0] and bj < blk.shape[1] and bi < blk.shape[2]:
                        emp = blk[bk, bj, bi] == 0
                if emp and not inf:
                    # 跳到这一块的出口或火的入口
                    if not ins:
                        if t < t0 and has: t = min(t0, f0 if t < f0 else t0) + 1e-3
                        else: t = f0 + 1e-3 if t < f0 else te
                        first = True; continue
                    q = 1e9
                    for p_, d_, o_ in ((x - ORX, dxr, 0), (y - ORY, dyr, 0), (z, dzr, 0)):
                        if d_ > 1e-9: q = min(q, ((math.floor(p_ / bs) + 1) * bs - p_) / d_)
                        elif d_ < -1e-9: q = min(q, (math.floor(p_ / bs) * bs - p_) / d_)
                    nt = t + max(q, 1e-3) + 1e-3
                    if t < f0 and nt > f0: nt = f0 + 1e-3
                    t = nt; first = True; continue
                if first:
                    first = False
                    h = h * (jt + .02)                  # 第一步长短错开
                h = min(h, te - t + 1e-4)
                x += dxr * h * .5; y += dyr * h * .5; z += dzr * h * .5
                eR = eG = eB = 0.0
                if inf:
                    eR, eG, eB = _flame(x, y, z, noz[0], noz[1], noz[2], L, th, tm, core, plume, NF)
                al = 0.0
                if not emp:
                    d = tri(D, z / dxh - .5, (y - ORY) / dxh - .5, (x - ORX) / dxh - .5)
                    tc = t + h * .5
                    if d > .02:
                        pix = tc / fx * (W / 1920.0)
                        d2, n = _detail(d, x, y, z, tc, L, qa, qb, dq, wa, wb, NB, er, pix)
                        if d2 > .002:
                            sg = ext * d2
                            al = 1 - math.exp(-sg * h)
                            # 细处自阴影：往主光方向再探一点
                            q = min(1.1, .35 + .010 * tc)
                            dl = tri(D, (z + kd[2] * q) / dxh - .5, (y + kd[1] * q - ORY) / dxh - .5, (x + kd[0] * q - ORX) / dxh - .5)
                            if dl > .02: dl, _n = _detail(dl, x + kd[0] * q, y + kd[1] * q, z + kd[2] * q, tc, L, qa, qb, dq, wa, wb, NB, er, 1.0)
                            else: dl = 0.0
                            fs = .30 + .70 * math.exp(-ext * .85 * dl * q)
                            k_ = tri(K, z / dxh - .5, (y - ORY) / dxh - .5, (x - ORX) / dxh - .5) * fs
                            gz = z / dx2 - .5; gy = (y - ORY) / dx2 - .5; gx = (x - ORX) / dx2 - .5
                            am = tri(G[:, :, :, 0], gz, gy, gx) * (.55 + .45 * fs)
                            bo = tri(G[:, :, :, 1], gz, gy, gx)
                            fl = tri(G[:, :, :, 2], gz, gy, gx) * (.55 + .75 * (1 - d2)) * (.55 + .45 * fs)
                            fl = fl / (1 + .30 * fl)       # 贴着火也只到橙黄，不冲成白
                            # 贴着火的热烟自己也发红
                            eR += 0.0
                            cr = key[0] * k_ + sky[0] * am + bounce[0] * bo + fcol[0] * fl
                            cg = key[1] * k_ + sky[1] * am + bounce[1] * bo + fcol[1] * fl
                            cb = key[2] * k_ + sky[2] * am + bounce[2] * bo + fcol[2] * fl
                            R += Tr * al * cr; Gc += Tr * al * cg; Bc += Tr * al * cb
                e_ = Tr * h * (1 - .5 * al)
                R += e_ * eR; Gc += e_ * eG; Bc += e_ * eB
                T2 = Tr * (1 - al)
                if Tr > .5 and T2 <= .5: tmid = t
                Tr = T2
                t += h
                if Tr < .004:
                    Tr = 0.0; break
            if two:
                if not hit: sR = R; sG = Gc; sB = Bc; sT = Tr
                c = cover[py, px]
                R = c * sR + (1 - c) * R; Gc = c * sG + (1 - c) * Gc; Bc = c * sB + (1 - c) * Bc; Tr = c * sT + (1 - c) * Tr
            out[py, px, 0] = R; out[py, px, 1] = Gc; out[py, px, 2] = Bc; out[py, px, 3] = 1 - Tr
            mid[py, px] = tmid
    return out, mid


# ---------------------------------------------------------------- 火花
def _spark_table():
    """点火时蹦出来的火花，编号固定，位置只由时间算。"""
    r = np.random.default_rng(5); n = 700
    t0 = np.concatenate([r.uniform(-1.0, 4.5, 380), r.uniform(2, 34, n - 380)]) + TL.IGNITE
    a = r.uniform(0, 2 * np.pi, n); el = np.abs(r.normal(0, .55, n)) - .25
    sp = (25 + 190 * r.random(n) ** 1.7) * np.where(np.arange(n) < 380, 1.0, 1.2)
    v = np.stack([np.cos(a) * np.cos(el) * sp, np.sin(a) * np.cos(el) * sp, np.sin(el) * sp], 1)
    return t0, v, r.uniform(.15, .70, n), .12 + 2.2 * r.random(n) ** 3, r.uniform(0, 1, (n, 2))


_SP = None


def spark_pos(i, frame):
    """第 i 粒火花在某时刻的位置；没出生或熄了返回 None。"""
    global _SP
    if _SP is None: _SP = _spark_table()
    t0, v, life, _, jx = _SP
    s = (frame - t0[i]) / TL.FPS
    if s < 0 or s > life[i]: return None
    n = SM.nozzle(t0[i]); drag = 2.2
    e = (1 - math.exp(-drag * s)) / drag
    z0 = max(.4, min(n[2] - .4, 14.0 if t0[i] > TL.LIFTOFF else 9.0))
    p = np.array([n[0] + (jx[i, 0] - .5) * 4, n[1] + (jx[i, 1] - .5) * 4, z0]) + v[i] * e
    p[2] -= .5 * 420 * s * s * .55
    # 落到桌面弹一下
    zb = p[2]
    if zb < .15: p[2] = .15 + min(3.0, (-(zb - .15)) * .28) * math.exp(-2 * s)
    return p


@njit(fastmath=True, cache=True)
def _streak(img, x0, y0, x1, y1, rad, r, g, b):
    H, W, _ = img.shape
    m = rad * 3 + 1
    ax = max(0, int(min(x0, x1) - m)); bx = min(W - 1, int(max(x0, x1) + m))
    ay = max(0, int(min(y0, y1) - m)); by = min(H - 1, int(max(y0, y1) + m))
    dx = x1 - x0; dy = y1 - y0; l2 = dx * dx + dy * dy + 1e-6
    k = rad / math.sqrt(l2 + rad * rad)
    for y in range(ay, by + 1):
        for x in range(ax, bx + 1):
            t = min(1., max(0., ((x + .5 - x0) * dx + (y + .5 - y0) * dy) / l2))
            ex = x + .5 - x0 - t * dx; ey = y + .5 - y0 - t * dy
            e = math.exp(-(ex * ex + ey * ey) / (rad * rad)) * (.30 + .70 * k) * (.15 + .85 * t)   # 头亮尾淡
            img[y, x, 0] += r * e; img[y, x, 1] += g * e; img[y, x, 2] += b * e


def _sparks(frame, cam, fx, W, H, depth, lit):
    img = np.zeros((H, W, 3), np.float32)
    if SM.thrust(frame) <= 0 and frame < TL.IGNITE - 1: return img
    inv = np.linalg.inv(cam); global _SP
    if _SP is None: _SP = _spark_table()
    t0, v, life, br, _ = _SP
    for i in range(len(t0)):
        a = spark_pos(i, frame - .25); b = spark_pos(i, frame + .25)
        if a is None or b is None: continue
        q = [inv[:3, :3] @ p + inv[:3, 3] for p in (a, b)]
        if min(-q[0][2], -q[1][2]) < 5: continue
        s = [(W / 2 + fx * c[0] / -c[2], H / 2 - fx * c[1] / -c[2]) for c in q]
        mx, my = int((s[0][0] + s[1][0]) / 2), int((s[0][1] + s[1][1]) / 2)
        if not (0 <= mx < W and 0 <= my < H): continue
        zc = -(q[0][2] + q[1][2]) / 2
        if depth is not None and depth[my, mx] < zc - .2: continue
        tr = 1.0
        if lit is not None:
            p = (a + b) / 2; c = cam[:3, 3]; dist = np.linalg.norm(p - c); m = 80
            f = (np.arange(m) + .5) / m
            pp = c[None] + (p - c)[None] * f[:, None]
            d1 = lit['d1']; ix = ((pp - np.array([ORX, ORY, 0])) / DX).astype(int)
            ok = np.all((ix >= 0) & (ix < np.array([d1.shape[2], d1.shape[1], d1.shape[0]])), 1); ix = ix[ok]
            tr = math.exp(-LOOK['ext'] * d1[ix[:, 2], ix[:, 1], ix[:, 0]].sum() * dist / m)
        if tr < .01: continue
        age = (frame - t0[i]) / TL.FPS / life[i]
        e = 30 * br[i] * (1 - age) ** 1.3 * tr
        rad = max(.62 * W / 1920 + .1, .020 * fx / zc * (.7 + .5 * br[i] ** .5))
        _streak(img, s[0][0], s[0][1], s[1][0], s[1][1], rad, e, e * (.62 - .32 * age), e * (.28 - .22 * age))
    return img


# ---------------------------------------------------------------- 后处理
@njit(parallel=True, fastmath=True, cache=True)
def _vblur(img, mv, n, out):
    H, W, C = img.shape
    for y in prange(H):
        for x in range(W):
            vx = mv[y, x, 0]; vy = mv[y, x, 1]
            if vx * vx + vy * vy < .36:
                for c in range(C): out[y, x, c] = img[y, x, c]
                continue
            s0 = s1 = s2 = s3 = 0.0
            for i in range(n):
                f = (i + .5) / n - .5
                a = min(max(x + vx * f, 0.), W - 1.001); b = min(max(y + vy * f, 0.), H - 1.001)
                i0 = int(a); j0 = int(b); fa = a - i0; fb = b - j0
                w0 = (1 - fa) * (1 - fb); w1 = fa * (1 - fb); w2 = (1 - fa) * fb; w3 = fa * fb
                s0 += w0 * img[j0, i0, 0] + w1 * img[j0, i0 + 1, 0] + w2 * img[j0 + 1, i0, 0] + w3 * img[j0 + 1, i0 + 1, 0]
                s1 += w0 * img[j0, i0, 1] + w1 * img[j0, i0 + 1, 1] + w2 * img[j0 + 1, i0, 1] + w3 * img[j0 + 1, i0 + 1, 1]
                s2 += w0 * img[j0, i0, 2] + w1 * img[j0, i0 + 1, 2] + w2 * img[j0 + 1, i0, 2] + w3 * img[j0 + 1, i0 + 1, 2]
                s3 += w0 * img[j0, i0, 3] + w1 * img[j0, i0 + 1, 3] + w2 * img[j0 + 1, i0, 3] + w3 * img[j0 + 1, i0 + 1, 3]
            out[y, x, 0] = s0 / n; out[y, x, 1] = s1 / n; out[y, x, 2] = s2 / n; out[y, x, 3] = s3 / n


def _motion(mid, cam, fx, W, H, lit, shutter):
    """烟的运动矢量（像素），低清算完再放大，烟是软的够用。"""
    s = 8; h, w = H // s, W // s
    m = cv2.resize(mid, (w, h), interpolation=cv2.INTER_AREA)
    px = (np.arange(w) + .5) * s; py = (np.arange(h) + .5) * s
    a = (px[None] - W / 2) / fx; b = -(py[:, None] - H / 2) / fx
    d = np.stack(np.broadcast_arrays(a, b, np.full((1, 1), -1.0)), -1); d = d / np.linalg.norm(d, axis=-1, keepdims=True)
    pc = d * m[..., None]; R = cam[:3, :3]
    pw = pc @ R.T + cam[:3, 3]
    v = lit['vel']; g = (pw - np.array([ORX, ORY, 0])) / 1.2 - .5
    ix = np.clip(np.round(g).astype(int), 0, np.array([v.shape[3], v.shape[2], v.shape[1]]) - 1)
    vw = v[:, ix[..., 2], ix[..., 1], ix[..., 0]]; vw = np.moveaxis(vw, 0, -1)
    vc = vw @ R * (shutter / TL.FPS)
    q = pc + vc
    z = np.minimum(q[..., 2], -4.0)
    mv = np.stack([fx * (q[..., 0] / -z - pc[..., 0] / -pc[..., 2]), -fx * (q[..., 1] / -z - pc[..., 1] / -pc[..., 2])], -1).astype(np.float32)
    mv = cv2.GaussianBlur(mv, (0, 0), 2.0)
    l = np.linalg.norm(mv, axis=-1, keepdims=True); lim = W * .024
    mv = mv * np.minimum(1, lim / np.maximum(l, 1e-6))
    return cv2.resize(mv, (W, H), interpolation=cv2.INTER_LINEAR)


def _bloom(rgb, W):
    """亮处的镜头光晕，只加不减。"""
    s = 4; h, w = rgb.shape[:2]
    lo = cv2.resize(np.maximum(np.minimum(rgb, 40) - 1.6, 0), (w // s, h // s), interpolation=cv2.INTER_AREA)
    k = W / 1920 / s
    g = .050 * cv2.GaussianBlur(lo, (0, 0), 9 * k) + .030 * cv2.GaussianBlur(lo, (0, 0), 30 * k) + .018 * cv2.GaussianBlur(lo, (0, 0), 95 * k)
    return cv2.resize(g, (w, h), interpolation=cv2.INTER_LINEAR)


# ---------------------------------------------------------------- 对外接口
def render_layer(frame, cam_matrix, lens_mm, depth=None, size=(1920, 1080), sensor_mm=36.0, fg=None, blur=True, bloom=True):
    """渲一帧烟火层。

    frame       全片帧号，可以是小数。
    cam_matrix  4x4 世界矩阵，Blender 相机约定（看向自己的 -Z，上是 +Y）。
    lens_mm     焦距；sensor_mm 传感器宽。
    depth       (H,W) 沿镜头轴的深度，就是 Cycles 的 Depth 通道；没有东西的地方给很大的数。None 表示只有桌面。
    fg          可选 (depth_fg, cover)：火箭单独一层的深度和覆盖率（0..1，含抗锯齿和运动模糊），
                给了它，火箭边缘不会有锯齿或白边；这时 depth 传火箭后面的背景深度。
    返回 (H,W,4) float32，预乘透明，线性。合成：out = layer[...,:3] + (1 - layer[...,3:]) * scene
    """
    W, H = size
    cam = np.asarray(cam_matrix, np.float64); fx = lens_mm / sensor_mm * W
    fi = int(math.floor(frame + 1e-6))
    if depth is None: depth = np.full((H, W), 1e6, np.float32)
    depth = np.minimum(np.nan_to_num(np.asarray(depth, np.float32), nan=1e6, posinf=1e6), 1e6)
    if fi < TL.IGNITE - 1:
        return np.zeros((H, W, 4), np.float32)
    lit = lighting(fi, cam)
    NB, NF = noises(); kl = SM.key_level(frame)
    noz = SM.nozzle(frame); L = SM.flame_length(frame); th = SM.thrust(frame) * SM.flicker(frame)
    wa, wb = SM.uv_weights(fi)
    if lit is None:
        z = np.zeros((16, 16, 16), np.float32); q = np.zeros((3, 4, 4, 4), np.float32)
        lit = dict(D=z, K=z, G=np.zeros((4, 4, 4, 3), np.float32), dx2=1., blk=np.zeros((2, 2, 2), np.uint8), T=z, qa=q, qb=q, vel=q, dq=1., d1=z)
        has = False
    else:
        has = True
    kd = np.array(LOOK['key_dir'], float); kd /= np.linalg.norm(kd)
    two = fg is not None
    d2, cv = (np.asarray(fg[0], np.float32), np.asarray(fg[1], np.float32)) if two else (depth[:1, :1], depth[:1, :1])
    arr = lambda k: np.array(LOOK[k], np.float64)
    out, mid = _march(W, H, cam, fx, depth, d2, cv, two, lit['D'], lit['K'], lit['G'], lit['blk'], lit['T'], lit['qa'], lit['qb'], lit['vel'],
                      DX / 2, lit['dx2'], DX, lit['dq'], wa, wb, NB, NF, arr('key') * kl, arr('sky') * (.4 + .6 * kl), arr('bounce'), arr('flame_col'), kd,
                      LOOK['ext'], LOOK['erode'], noz, L, th, frame / TL.FPS, LOOK['core'], LOOK['plume'], fi % 64, has)
    if blur and has:
        mv = _motion(mid, cam, fx, W, H, lit, LOOK['shutter'])
        o = np.empty_like(out); _vblur(out, mv, 14, o); out = o
    out[..., :3] += _sparks(frame, cam, fx, W, H, depth if not two else np.where(cv > .5, d2, depth), lit if has else None)
    if bloom: out[..., :3] += _bloom(out[..., :3], W)
    return out


@njit(parallel=True, fastmath=True, cache=True)
def _shade(W, H, cam, fx, depth, K, dxh, out):
    nz, ny, nx = K.shape
    for py in prange(H):
        for px in range(W):
            z_ = depth[py, px]
            a = (px + .5 - W * .5) / fx * z_; b = -(py + .5 - H * .5) / fx * z_
            x = cam[0, 0] * a + cam[0, 1] * b - cam[0, 2] * z_ + cam[0, 3]
            y = cam[1, 0] * a + cam[1, 1] * b - cam[1, 2] * z_ + cam[1, 3]
            z = cam[2, 0] * a + cam[2, 1] * b - cam[2, 2] * z_ + cam[2, 3]
            i = (x - ORX) / dxh - .5; j = (y - ORY) / dxh - .5; k = z / dxh + .5
            if i < 1 or j < 1 or k < -2 or i > nx - 2 or j > ny - 2 or k > nz - 2: out[py, px] = 1.0
            else: out[py, px] = min(1., tri(K, max(k, 0.), j, i))


def scene_shadow(frame, cam_matrix, lens_mm, depth, size=(1920, 1080), sensor_mm=36.0, strength=.7):
    """烟挡住主光后落在桌面和火箭上的影子。(H,W) 乘数，乘到 Blender 图上（最好只乘主光那部分；整张乘就用默认 0.7）。"""
    W, H = size; fi = int(math.floor(frame + 1e-6)); out = np.ones((H, W), np.float32)
    lit = lighting(fi, cam_matrix) if fi >= SM.F0 else None
    if lit is None: return out
    _shade(W, H, np.asarray(cam_matrix, np.float64), lens_mm / sensor_mm * W, np.minimum(np.asarray(depth, np.float32), 1e4), lit['K'], DX / 2, out)
    return 1 - strength * (1 - out)
