"""点火段的烟：三维流体模拟。

自己写的欧拉网格流体（numba 四核）：交错网格速度、MacCormack 平流、余弦/正弦变换直接解压力、
涡量补偿、热气膨胀。速度网格 0.6 厘米，烟密度网格 0.3 厘米。
时间只从 timeline.py 取；随机数全部固定种子；每一帧存一份结果，断了接着算。

坐标：1 单位 = 1 厘米，桌面 z=0，镜头在 -Y。数组下标顺序一律 [z, y, x]。
"""
import os, sys, json, time, math, hashlib
from place import ROOT, TOOLS
os.environ.setdefault('NUMBA_CACHE_DIR', TOOLS + '/numba_cache')
os.environ.setdefault('NUMBA_NUM_THREADS', str(min(4, os.cpu_count() or 4)))
import numpy as np
import scipy.fft as sfft
from numba import njit, prange
import zstandard
import timeline as TL

CACHE = TOOLS + '/smoke_cache'          # 烟和字、照片无关，算一次，每条片子都能用

# ---------------------------------------------------------------- 参数
P = dict(
    nozzle_z=4.0,      # 喷口离桌面
    nozzle_r=3.0,      # 喷口半径
    rocket_h=50.0,     # 火箭高
    cx=0.0, cy=0.0,    # 火箭中轴
    seed=7,
    # 烟场
    jet_speed=190.0,   # 喷流速度 厘米/秒
    # 热气膨胀量 厘米^3/秒，按点火后第几帧：先贴着桌面铺，火箭走远了再整片涨起来
    flux=[[0, 6e3], [3, 1.2e4], [6, 1.0e4], [12, 2.2e4], [24, 6.0e4], [36, 2.1e5], [44, 5.6e5], [56, 7.2e5], [62, 2.0e5], [74, 0.4e5]],
    swell=.62,         # 膨胀里有多少摊给整团烟（每一团自己鼓起来），其余在火边
    buoy=[[0, 20], [20, 60], [36, 160], [74, 160]],      # 热浮力
    push=[[0, 0], [14, 25], [28, 90], [40, 170], [52, 170], [60, 20], [74, 0]],   # 朝镜头推的加速度
    lift=[[0, -30], [16, -20], [28, 50], [40, 220], [54, 260], [62, 40], [74, 0]], # 整片往上涨（早期为负，压着贴地走）
    side=[[0, 0], [6, 120], [12, 330], [34, 330], [46, 60], [60, 0], [74, 0]],   # 往左右喷（像发射台的导流槽）
    notch=[[0, 0], [5, 0], [9, 1], [22, 1], [32, 0], [74, 0]],   # 火柱正前方压低烟，让镜头看得见火
    puff=[[0, .6], [1, 1], [4, .8], [7, 0], [74, 0]],    # 刚点着那一口白烟
    round=0.9,         # 把碎丝收成圆鼓鼓的团，厘米^2/秒
    drag=[[0, 0], [55, .2], [64, 5.0], [74, 6.0]],       # 盖满以后迅速慢下来，烟停在镜头前慢慢翻
    wall_y=-74.0,      # 烟墙停在这里（镜头前约 24 厘米），不撞镜头
    vort=2.5,          # 涡量补偿
    turb=700.0,        # 源头湍动
    sharpen=11.0,      # 烟边缘保持利落
    substeps=3,
)


def curve(name, frame):
    k = np.array(P[name], float)
    return float(np.interp(frame - TL.IGNITE, k[:, 0], k[:, 1]))
if os.environ.get('SMOKE_PARAMS'):
    P.update(json.loads(os.environ['SMOKE_PARAMS']))

RES = int(os.environ.get('SMOKE_RES', '1'))     # 1 = 快速预览网格，2 = 正式网格
NZ, NY, NX = 64 * RES, 128 * RES, 128 * RES
DX = 1.2 / RES
O = np.array([-76.8, -108.0, 0.0])              # x, y, z 原点
F0, F1 = TL.IGNITE, TL.END                      # 模拟帧段 [F0, F1)


# ---------------------------------------------------------------- 曲线（全片共用）
def _hash01(n, seed=0):
    x = math.sin((n * 127.1 + seed * 311.7) * 0.9898) * 43758.5453
    return x - math.floor(x)


def _vnoise(t, seed=0):
    i = math.floor(t); f = t - i; f = f * f * (3 - 2 * f)
    return (1 - f) * _hash01(i, seed) + f * _hash01(i + 1, seed)


def _sm(a, b, x):
    x = min(1.0, max(0.0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def thrust(frame):
    """推力 0..1。先噗两下，再顶上去，离桌时满推力。"""
    t = frame - TL.IGNITE
    if t < 0:
        return 0.0
    full = float(TL.LIFTOFF - TL.IGNITE)
    sput = 0.30 * math.exp(-((t - 1.0) / 1.3) ** 2)
    ramp = _sm(0.18 * full, 0.80 * full, t)
    return min(1.0, sput + ramp)


def flicker(frame):
    """火光抖动，均值约 1。帧间变化柔和，不频闪。"""
    t = float(frame)
    return 1.0 + 0.20 * (_vnoise(t * 0.55, 3) - .5) + 0.12 * (_vnoise(t * 1.1, 5) - .5)


def key_level(frame):
    """建议的主光亮度系数：点火时棚灯压暗，让火当主角；烟涌过来时再亮回来照烟墙。Blender 的棚灯也乘这个数。"""
    return 1.0 - .50 * _sm(TL.IGNITE, TL.LIFTOFF, frame) * (1 - _sm(TL.FULL_SMOKE - 22, TL.FULL_SMOKE - 4, frame))


def rocket_z(frame):
    """火箭离开原位的高度（厘米）。点火到离桌：只抖；之后先慢后快，约 1.5 秒喷口出画面顶。"""
    t = frame - TL.LIFTOFF
    if t <= 0:
        q = thrust(frame)
        return 0.0 if q <= 0 else 0.05 * q * (0.5 + 0.5 * math.sin(frame * 2.6))
    s = t / TL.FPS
    return 0.05 * math.exp(-3 * s) + 13.0 * s * s + 8.5 * s ** 3


def rocket_shake(frame):
    """点火后火箭的左右抖动 (dx, dy, 绕 X 倾角, 绕 Y 倾角)，单位厘米和弧度，很小。"""
    q = thrust(frame)
    if q <= 0:
        return (0.0, 0.0, 0.0, 0.0)
    s = max(0.0, (frame - TL.LIFTOFF) / TL.FPS)
    a = q * math.exp(-1.1 * s)
    n = lambda k: 2 * _vnoise(frame * 0.9 + 17 * k, 40 + k) - 1
    return (0.09 * a * n(1), 0.09 * a * n(2), 0.0022 * a * n(3), 0.0022 * a * n(4))


def nozzle(frame):
    """喷口中心世界坐标。"""
    sx, sy, _, _ = rocket_shake(frame)
    return np.array([P['cx'] + sx, P['cy'] + sy, P['nozzle_z'] + rocket_z(frame)])


def flame_length(frame):
    return (9.0 + 25.0 * _sm(0.25, 1.0, thrust(frame))) * (0.95 + 0.1 * _vnoise(frame * 0.8, 9))


# ---------------------------------------------------------------- 取样
@njit(inline='always', fastmath=True)
def tri(a, z, y, x):
    nz, ny, nx = a.shape
    z = min(max(z, 0.0), nz - 1.001); y = min(max(y, 0.0), ny - 1.001); x = min(max(x, 0.0), nx - 1.001)
    k = int(z); j = int(y); i = int(x)
    fz = np.float32(z - k); fy = np.float32(y - j); fx = np.float32(x - i)
    a00 = a[k, j, i] + fx * (a[k, j, i + 1] - a[k, j, i])
    a01 = a[k, j + 1, i] + fx * (a[k, j + 1, i + 1] - a[k, j + 1, i])
    a10 = a[k + 1, j, i] + fx * (a[k + 1, j, i + 1] - a[k + 1, j, i])
    a11 = a[k + 1, j + 1, i] + fx * (a[k + 1, j + 1, i + 1] - a[k + 1, j + 1, i])
    b0 = a00 + fy * (a01 - a00); b1 = a10 + fy * (a11 - a10)
    return b0 + fz * (b1 - b0)


@njit(inline='always', fastmath=True)
def tri_mm(a, z, y, x):
    nz, ny, nx = a.shape
    z = min(max(z, 0.0), nz - 1.001); y = min(max(y, 0.0), ny - 1.001); x = min(max(x, 0.0), nx - 1.001)
    k = int(z); j = int(y); i = int(x)
    fz = np.float32(z - k); fy = np.float32(y - j); fx = np.float32(x - i)
    c0 = a[k, j, i]; c1 = a[k, j, i + 1]; c2 = a[k, j + 1, i]; c3 = a[k, j + 1, i + 1]
    c4 = a[k + 1, j, i]; c5 = a[k + 1, j, i + 1]; c6 = a[k + 1, j + 1, i]; c7 = a[k + 1, j + 1, i + 1]
    lo = min(c0, c1, c2, c3, c4, c5, c6, c7); hi = max(c0, c1, c2, c3, c4, c5, c6, c7)
    a00 = c0 + fx * (c1 - c0); a01 = c2 + fx * (c3 - c2); a10 = c4 + fx * (c5 - c4); a11 = c6 + fx * (c7 - c6)
    b0 = a00 + fy * (a01 - a00); b1 = a10 + fy * (a11 - a10)
    return b0 + fz * (b1 - b0), lo, hi


@njit(inline='always', fastmath=True)
def vel(u, v, w, z, y, x):
    """速度，输入是以格为单位的坐标（格子中心在 .5）。"""
    return (tri(w, z, y - .5, x - .5), tri(v, z - .5, y, x - .5), tri(u, z - .5, y - .5, x))


@njit(inline='always', fastmath=True)
def back(u, v, w, z, y, x, h):
    """二阶龙格库塔回溯，h = dt/dx，正数往回走。"""
    a, b, c = vel(u, v, w, z, y, x)
    a, b, c = vel(u, v, w, z - .5 * h * a, y - .5 * h * b, x - .5 * h * c)
    return z - h * a, y - h * b, x - h * c


@njit(parallel=True, fastmath=True, cache=True)
def advect_sl(q, oz, oy, ox, u, v, w, h, out):
    nz, ny, nx = q.shape
    for k in prange(nz):
        for j in range(ny):
            for i in range(nx):
                z, y, x = back(u, v, w, k + oz, j + oy, i + ox, h)
                out[k, j, i] = tri(q, z - oz, y - oy, x - ox)


@njit(parallel=True, fastmath=True, cache=True)
def advect_mc(q, f, oz, oy, ox, u, v, w, h, out):
    """f 是一阶平流的结果；这里做 MacCormack 修正并夹住极值。"""
    nz, ny, nx = q.shape
    for k in prange(nz):
        for j in range(ny):
            for i in range(nx):
                z, y, x = back(u, v, w, k + oz, j + oy, i + ox, -h)
                e = tri(f, z - oz, y - oy, x - ox)
                z, y, x = back(u, v, w, k + oz, j + oy, i + ox, h)
                c, lo, hi = tri_mm(q, z - oz, y - oy, x - ox)
                r = f[k, j, i] + np.float32(.5) * (q[k, j, i] - e)
                out[k, j, i] = min(max(r, lo), hi)


# 密度网格比速度网格细一倍，按块跳过空的地方
BL = 8


@njit(parallel=True, cache=True)
def block_active(d, r, eps):
    nz, ny, nx = d.shape
    bz, by, bx = nz // BL, ny // BL, nx // BL
    m = np.zeros((bz, by, bx), np.uint8)
    for k in prange(bz):
        for j in range(by):
            for i in range(bx):
                s = 0
                for a in range(BL):
                    for b in range(BL):
                        for c in range(BL):
                            if d[k * BL + a, j * BL + b, i * BL + c] > eps:
                                s = 1; break
                        if s: break
                    if s: break
                m[k, j, i] = s
    o = np.zeros_like(m)
    for k in prange(bz):
        for j in range(by):
            for i in range(bx):
                s = 0
                for a in range(max(0, k - r), min(bz, k + r + 1)):
                    for b in range(max(0, j - r), min(by, j + r + 1)):
                        for c in range(max(0, i - r), min(bx, i + r + 1)):
                            s |= m[a, b, c]
                o[k, j, i] = s
    return o


@njit(parallel=True, fastmath=True, cache=True)
def dens_sl(q, u, v, w, h, act, out):
    nz, ny, nx = q.shape
    for k in prange(nz):
        for j in range(ny):
            for bi in range(nx // BL):
                if not act[k // BL, j // BL, bi]:
                    for i in range(bi * BL, bi * BL + BL):
                        out[k, j, i] = 0.0
                    continue
                for i in range(bi * BL, bi * BL + BL):
                    z, y, x = back(u, v, w, (k + .5) * .5, (j + .5) * .5, (i + .5) * .5, h)
                    out[k, j, i] = tri(q, z * 2 - .5, y * 2 - .5, x * 2 - .5)


@njit(parallel=True, fastmath=True, cache=True)
def dens_mc(q, f, u, v, w, h, act, sh, out):
    nz, ny, nx = q.shape
    for k in prange(nz):
        for j in range(ny):
            for bi in range(nx // BL):
                if not act[k // BL, j // BL, bi]:
                    for i in range(bi * BL, bi * BL + BL):
                        out[k, j, i] = 0.0
                    continue
                for i in range(bi * BL, bi * BL + BL):
                    Z = (k + .5) * .5; Y = (j + .5) * .5; X = (i + .5) * .5
                    z, y, x = back(u, v, w, Z, Y, X, -h)
                    e = tri(f, z * 2 - .5, y * 2 - .5, x * 2 - .5)
                    z, y, x = back(u, v, w, Z, Y, X, h)
                    c, lo, hi = tri_mm(q, z * 2 - .5, y * 2 - .5, x * 2 - .5)
                    r = f[k, j, i] + .5 * (q[k, j, i] - e)
                    r = min(max(r, lo), hi)
                    # 利落的边：薄的散掉，厚的补满（像蒸汽，不像雾）
                    r = r + sh * r * (1 - r) * (r - .22)
                    out[k, j, i] = min(max(r, 0.0), 1.2)


@njit(parallel=True, fastmath=True, cache=True)
def _round(q, c, act, out):
    """一步扩散。和上面的收边合起来等于让烟团表面有张力：细丝消失，团子变圆。"""
    nz, ny, nx = q.shape
    c = np.float32(min(c, .16)); m = np.float32(1 - 6 * c)
    for k in prange(nz):
        a = max(k - 1, 0); b = min(k + 1, nz - 1)
        for j in range(ny):
            e = max(j - 1, 0); f = min(j + 1, ny - 1)
            for i in range(nx): out[k, j, i] = q[k, j, i]
            if j // BL < act.shape[1]:
                for bi in range(nx // BL):
                    if not act[k // BL, j // BL, bi]: continue
                    for i in range(max(1, bi * BL), min(nx - 1, bi * BL + BL)):
                        out[k, j, i] = m * q[k, j, i] + c * (q[a, j, i] + q[b, j, i] + q[k, e, i] + q[k, f, i] + q[k, j, i - 1] + q[k, j, i + 1])


@njit(parallel=True, fastmath=True, cache=True)
def advect_disp(q, u, v, w, h, r, dxl, out):
    """纹理坐标位移场，网格比速度粗 r 倍。q 单位厘米，顺序 (分量 xyz)。"""
    nz, ny, nx = q.shape[1:]
    for k in prange(nz):
        for j in range(ny):
            for i in range(nx):
                Z = (k + .5) * r; Y = (j + .5) * r; X = (i + .5) * r
                z, y, x = back(u, v, w, Z, Y, X, h)
                a = z / r - .5; b = y / r - .5; c = x / r - .5
                out[0, k, j, i] = tri(q[0], a, b, c) + (x - X) * dxl
                out[1, k, j, i] = tri(q[1], a, b, c) + (y - Y) * dxl
                out[2, k, j, i] = tri(q[2], a, b, c) + (z - Z) * dxl


def _soft(q):
    """把位移场抹平一点：细节跟着大势走，不被小涡扯成丝。"""
    from scipy.ndimage import uniform_filter1d
    for ax in (1, 2, 3):
        q = uniform_filter1d(q, 3, axis=ax, mode='nearest')
    return q


# ---------------------------------------------------------------- 力和压力
@njit(parallel=True, fastmath=True, cache=True)
def confinement(u, v, w, T, dx, eps, dt):
    nz, ny, nx = T.shape
    om = np.zeros((nz, ny, nx, 4), np.float32)
    h = .5 / dx
    for k in prange(1, nz - 1):
        for j in range(1, ny - 1):
            for i in range(1, nx - 1):
                # 各分量在格心的平均
                dwdy = (w[k, j + 1, i] + w[k + 1, j + 1, i] - w[k, j - 1, i] - w[k + 1, j - 1, i]) * .5 * h
                dvdz = (v[k + 1, j, i] + v[k + 1, j + 1, i] - v[k - 1, j, i] - v[k - 1, j + 1, i]) * .5 * h
                dudz = (u[k + 1, j, i] + u[k + 1, j, i + 1] - u[k - 1, j, i] - u[k - 1, j, i + 1]) * .5 * h
                dwdx = (w[k, j, i + 1] + w[k + 1, j, i + 1] - w[k, j, i - 1] - w[k + 1, j, i - 1]) * .5 * h
                dvdx = (v[k, j, i + 1] + v[k, j + 1, i + 1] - v[k, j, i - 1] - v[k, j + 1, i - 1]) * .5 * h
                dudy = (u[k, j + 1, i] + u[k, j + 1, i + 1] - u[k, j - 1, i] - u[k, j - 1, i + 1]) * .5 * h
                a = dwdy - dvdz; b = dudz - dwdx; c = dvdx - dudy
                om[k, j, i, 0] = a; om[k, j, i, 1] = b; om[k, j, i, 2] = c
                om[k, j, i, 3] = math.sqrt(a * a + b * b + c * c)
    f = np.zeros((nz, ny, nx, 3), np.float32)
    for k in prange(2, nz - 2):
        for j in range(2, ny - 2):
            for i in range(2, nx - 2):
                gx = om[k, j, i + 1, 3] - om[k, j, i - 1, 3]
                gy = om[k, j + 1, i, 3] - om[k, j - 1, i, 3]
                gz = om[k + 1, j, i, 3] - om[k - 1, j, i, 3]
                l = 1.0 / (math.sqrt(gx * gx + gy * gy + gz * gz) + 1e-3)
                gx *= l; gy *= l; gz *= l
                a = om[k, j, i, 0]; b = om[k, j, i, 1]; c = om[k, j, i, 2]
                m = om[k, j, i, 3]
                s = eps * dx * dt * min(1.0, 60.0 / (m + 1e-3))   # 涡太强的地方少补，免得炸
                f[k, j, i, 0] = s * (gy * c - gz * b)
                f[k, j, i, 1] = s * (gz * a - gx * c)
                f[k, j, i, 2] = s * (gx * b - gy * a)
    for k in prange(1, nz - 1):
        for j in range(1, ny - 1):
            for i in range(1, nx - 1):
                u[k, j, i] += .5 * (f[k, j, i, 0] + f[k, j, i - 1, 0])
                v[k, j, i] += .5 * (f[k, j, i, 1] + f[k, j - 1, i, 1])
                w[k, j, i] += .5 * (f[k, j, i, 2] + f[k - 1, j, i, 2])


@njit(parallel=True, fastmath=True, cache=True)
def divergence(u, v, w, dx, S, out):
    nz, ny, nx = out.shape
    for k in prange(nz):
        for j in range(ny):
            for i in range(nx):
                out[k, j, i] = (u[k, j, i + 1] - u[k, j, i] + v[k, j + 1, i] - v[k, j, i]
                                + w[k + 1, j, i] - w[k, j, i]) / dx - S[k, j, i]


@njit(parallel=True, fastmath=True, cache=True)
def grad_sub(u, v, w, p, dx):
    nz, ny, nx = p.shape
    g = np.float32(1 / dx)
    for k in prange(nz):
        for j in range(ny):
            for i in range(1, nx):
                u[k, j, i] -= g * (p[k, j, i] - p[k, j, i - 1])
            u[k, j, 0] -= g * 2 * p[k, j, 0]
            u[k, j, nx] += g * 2 * p[k, j, nx - 1]
        for j in range(1, ny):
            for i in range(nx):
                v[k, j, i] -= g * (p[k, j, i] - p[k, j - 1, i])
        for i in range(nx):
            v[k, 0, i] -= g * 2 * p[k, 0, i]
            v[k, ny, i] += g * 2 * p[k, ny - 1, i]
    for k in prange(1, nz):
        for j in range(ny):
            for i in range(nx):
                w[k, j, i] -= g * (p[k, j, i] - p[k - 1, j, i])
    for j in prange(ny):
        for i in range(nx):
            w[0, j, i] = 0.0
            w[nz, j, i] += g * 2 * p[nz - 1, j, i]


class Poisson:
    """四周和顶敞开（压力为零），桌面封死。变换直接解，不迭代。"""
    def __init__(s, nz, ny, nx, dx):
        lx = 2 * np.cos((np.arange(nx) + 1) * np.pi / nx) - 2
        ly = 2 * np.cos((np.arange(ny) + 1) * np.pi / ny) - 2
        lz = 2 * np.cos((np.arange(nz) + .5) * np.pi / nz) - 2
        s.L = (dx * dx / (lz[:, None, None] + ly[None, :, None] + lx[None, None, :])).astype(np.float32)

    def __call__(s, d):
        kw = dict(workers=4, overwrite_x=True)
        a = sfft.dst(d, 2, axis=2, **kw); a = sfft.dst(a, 2, axis=1, **kw); a = sfft.dct(a, 4, axis=0, **kw)
        a *= s.L
        a = sfft.idct(a, 4, axis=0, **kw); a = sfft.idst(a, 2, axis=1, **kw)
        return sfft.idst(a, 2, axis=2, **kw)


# ---------------------------------------------------------------- 噪声
def tile_noise(n, freqs, seed):
    """可平铺的平滑噪声，值约 -1..1。"""
    r = np.random.default_rng(seed)
    f = np.fft.fftfreq(n, 1 / n)
    k = np.sqrt(f[:, None, None] ** 2 + f[None, :, None] ** 2 + np.abs(np.fft.rfftfreq(n, 1 / n))[None, None, :] ** 2)
    out = np.zeros((n, n, n), np.float32)
    for fr, amp in freqs:
        s = np.fft.rfftn(r.standard_normal((n, n, n)).astype(np.float32))
        b = np.fft.irfftn(s * np.exp(-((k - fr) / (.35 * fr)) ** 2), s=(n, n, n), axes=(0, 1, 2)).astype(np.float32)
        out += amp * b / b.std() * .5
    return out


@njit(inline='always', fastmath=True)
def wrap3(a, z, y, x):
    """平铺取样，坐标单位是一个周期。"""
    n = a.shape[0]
    z = (z - math.floor(z)) * n; y = (y - math.floor(y)) * n; x = (x - math.floor(x)) * n
    k = int(z); j = int(y); i = int(x)
    fz = z - k; fy = y - j; fx = x - i
    m = n - 1
    k &= m; j &= m; i &= m
    k1 = (k + 1) & m; j1 = (j + 1) & m; i1 = (i + 1) & m
    a00 = a[k, j, i] + fx * (a[k, j, i1] - a[k, j, i]); a01 = a[k, j1, i] + fx * (a[k, j1, i1] - a[k, j1, i])
    a10 = a[k1, j, i] + fx * (a[k1, j, i1] - a[k1, j, i]); a11 = a[k1, j1, i] + fx * (a[k1, j1, i1] - a[k1, j1, i])
    b0 = a00 + fy * (a01 - a00); b1 = a10 + fy * (a11 - a10)
    return b0 + fz * (b1 - b0)


@njit(parallel=True, fastmath=True, cache=True)
def sources(u, v, w, T, D, S, nz_, dx, ox, oy, noz, nr, th, jet, turb, buoy, push, lift, side, wall, notch, puff, dt, tm, N):
    """喷流、热、烟、膨胀源、浮力、推力。"""
    nz, ny, nx = T.shape
    cx, cy, zn = noz
    tot = np.zeros(nz); td = np.zeros(nz)
    Lj = 16.0
    hit = math.exp(-max(0.0, zn - 6.0) / 16.0)       # 喷口越高，打在桌上越弱
    for k in prange(nz):
        z = (k + .5) * dx
        for j in range(ny):
            y = oy + (j + .5) * dx - cy
            for i in range(nx):
                x = ox + (i + .5) * dx - cx
                r = math.sqrt(x * x + y * y)
                s = zn - z
                S[k, j, i] = 0.0
                t0 = T[k, j, i]
                if r < 26.0 and s > -1.0 and th > 0:
                    n1 = wrap3(N, z / 23. + tm * .9, y / 23., x / 23. + .3)
                    # 桌面上的热盘：打到桌面摊开的一层
                    rr = 4.0 + 6.0 * hit * th + 2.0 * n1
                    sh = 1.5 + 0.08 * r
                    g = math.exp(-(r / rr) ** 2) * math.exp(-(z / sh) ** 2) * hit * th
                    # 喷流自己
                    rj = nr * .8 + .09 * max(s, 0.)
                    ga = math.exp(-(r / rj) ** 4) * (1.0 if s < Lj else math.exp(-((s - Lj) / 8.) ** 2)) * th
                    # 喷口周围一团热气，烟在里面化掉，火才露得出来
                    dm = .8 * hit * th * math.exp(-(r / (7.5 + 2 * n1)) ** 4 - (z / (5.5 + 1.5 * n1)) ** 4)
                    h_ = max(g, ga, dm)
                    T[k, j, i] = max(t0, np.float32(h_ * (1 + .3 * n1)))
                    # 烟：主要从摊开的热盘外圈冒，喷流尾巴带一点
                    tail = math.exp(-(r / (rj * 1.5)) ** 2) * _ss(9., 20., s) * th * .9
                    a = max(g * _ss(4., 10., r) * 2.2, tail) * (.75 + .9 * n1)
                    if a > 0:
                        a = min(1.0, a * 24.0 * dt)
                        for kk in range(2):
                            for jj in range(2):
                                for ii in range(2):
                                    q = D[2 * k + kk, 2 * j + jj, 2 * i + ii]
                                    D[2 * k + kk, 2 * j + jj, 2 * i + ii] = q + a * (1 - q) if q < 1 else q
                    if ga > .01:
                        al = np.float32(min(1.0, ga * 1.2))
                        w[k, j, i] += al * (-jet * th * (1 + .15 * n1) - w[k, j, i])
                        u[k, j, i] *= 1 - .7 * al; v[k, j, i] *= 1 - .7 * al
                    # 源头搅动
                    m = g * turb * dt
                    if m > .01:
                        q1 = wrap3(N, z / 9. - tm * 1.7, y / 9. + .37, x / 9.)
                        q2 = wrap3(N, z / 9. + .61, y / 9. + tm * 1.3, x / 9. + .11)
                        u[k, j, i] += m * q1; v[k, j, i] += m * q2; w[k, j, i] += m * .8 * abs(q1 * q2 + n1 * .4)
                if puff > 0 and s > -.5 and r < 6.5:
                    # 点着那一口冷白烟：从喷口下面噗出来
                    n1 = wrap3(N, z / 11. + tm * 2., y / 11., x / 11. + .3)
                    a = math.exp(-(r / 3.4) ** 4) * (.8 + n1) * puff
                    if a > .05:
                        T[k, j, i] = max(T[k, j, i], np.float32(.10 * a))
                        a = min(1.0, a * 30.0 * dt)
                        w[k, j, i] -= np.float32(1500. * a * dt)
                        for kk in range(2):
                            for jj in range(2):
                                for ii in range(2):
                                    q = D[2 * k + kk, 2 * j + jj, 2 * i + ii]
                                    D[2 * k + kk, 2 * j + jj, 2 * i + ii] = q + a * (1 - q) if q < 1 else q
                t0 = T[k, j, i]
                if t0 > .004:
                    # 膨胀按热量分，近镜头一侧稍多
                    S[k, j, i] = t0 * (1.0 + .35 * max(-1., min(1., -y / 20.)))
                    tot[k] += S[k, j, i]
                    w[k, j, i] += np.float32(buoy * min(t0, .5) * dt)
                # 朝镜头推：只推有烟的地方
                d = D[2 * k, 2 * j, 2 * i]
                if d > .02:
                    td[k] += min(d, 1.)
                    m = dt * min(d, 1.) * _ss(6., 24., r)
                    yy = y + cy
                    v[k, j, i] -= np.float32(push * m * _ss(wall, wall + 26., yy) * (1.0 if y < 10 else .3))
                    w[k, j, i] += np.float32(lift * m * (1 - .7 * _ss(30., 55., z)))
                    u[k, j, i] += np.float32(side * m * x / (abs(x) + 7.) * (1 - _ss(24., 60., abs(x))))
                    if notch > 0 and y < 6.:
                        h0 = .5 + .09 * max(0., -y)
                        q = notch * (1 - _ss(7., 17., abs(x))) * _ss(h0, h0 + 3., z)
                        if q > .01:
                            w[k, j, i] -= np.float32(420. * q * dt)
                            q = np.float32(1 - min(.9, 16. * q * dt))
                            for kk in range(2):
                                for jj in range(2):
                                    for ii in range(2):
                                        D[2 * k + kk, 2 * j + jj, 2 * i + ii] *= q
                # 烟墙：越靠近镜头越往前走不动，只能往上和两边翻
                yy = y + cy
                if yy < wall + 14.:
                    lim = 130. * max(0., (yy - wall) / 14.) ** 1.5
                    if v[k, j, i] < -lim: v[k, j, i] += np.float32((-lim - v[k, j, i]) * .6)
    return tot.sum(), td.sum()


@njit(inline='always')
def _ss(a, b, x):
    x = min(1.0, max(0.0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- 存取
_zc = zstandard.ZstdCompressor(level=1, threads=4)
_zd = zstandard.ZstdDecompressor()


def _pack(path, arrs):
    head, blobs = {}, []
    for k, a in arrs.items():
        b = _zc.compress(np.ascontiguousarray(a).tobytes()); head[k] = (a.dtype.str, a.shape, len(b)); blobs.append(b)
    h = json.dumps(head).encode()
    with open(path + '.tmp', 'wb') as f:
        f.write(len(h).to_bytes(4, 'little')); f.write(h)
        for b in blobs: f.write(b)
    os.replace(path + '.tmp', path)


def _unpack(path, keys=None):
    out = {}
    with open(path, 'rb') as f:
        head = json.loads(f.read(int.from_bytes(f.read(4), 'little')))
        for k, (dt, sh, n) in head.items():
            if keys and k not in keys:
                f.seek(n, 1); continue
            out[k] = np.frombuffer(_zd.decompress(f.read(n)), dtype=dt).reshape(sh)
    return out


def cache_dir():
    src = open(os.path.abspath(__file__), 'rb').read()
    # 结果只跟参数、时间轴和本文件里的算法有关；算法改了请改 VERSION
    key = json.dumps([VERSION, P, RES, TL.IGNITE, TL.LIFTOFF, TL.END, TL.FPS], sort_keys=True)
    return os.path.join(CACHE, 'r%d_%s' % (RES, hashlib.md5(key.encode()).hexdigest()[:8]))


VERSION = 7


def frame_path(frame):
    return os.path.join(cache_dir(), 'f%04d.zst' % frame)


def load(frame):
    return _unpack(frame_path(frame))


UV_PERIOD = 12      # 细节纹理坐标多久换一套，两套交替淡入淡出


def uv_weights(frame):
    """两套纹理坐标各占多少。"""
    a = ((frame - F0) % UV_PERIOD) / UV_PERIOD
    wa = 1 - abs(2 * a - 1)
    return wa, 1 - wa


def simulate(max_seconds=1e9, verbose=True):
    """断点续算。算完返回 True，时间到了没算完返回 False，再调一次接着算。"""
    t_start = time.time()
    d = cache_dir(); os.makedirs(d, exist_ok=True)
    json.dump(dict(P=P, RES=RES, VERSION=VERSION), open(d + '/meta.json', 'w'))
    st = d + '/state.zst'
    N = tile_noise(64, [(2, .5), (4, .6), (8, .45)], P['seed'])
    if os.path.exists(st):
        s = {k: v.copy() for k, v in _unpack(st).items()}
        f = int(s['frame'][0]) + 1
        u, v, w, T, D, qa, qb = [s[k] for k in ('u', 'v', 'w', 'T', 'D', 'qa', 'qb')]
    else:
        f = F0
        u = np.zeros((NZ, NY, NX + 1), np.float32); v = np.zeros((NZ, NY + 1, NX), np.float32)
        w = np.zeros((NZ + 1, NY, NX), np.float32); T = np.zeros((NZ, NY, NX), np.float32)
        D = np.zeros((2 * NZ, 2 * NY, 2 * NX), np.float32)
        qa = np.zeros((3, 64, 128, 128), np.float32); qb = qa.copy()
    if f >= F1:
        return True
    solve = Poisson(NZ, NY, NX, DX)
    S = np.zeros_like(T); dv = np.zeros_like(T)
    ns = P['substeps']; dt = 1.0 / TL.FPS / ns; h = dt / DX
    D1 = np.empty_like(D); D2 = np.empty_like(D)
    # 膨胀偏向镜头这一侧和半高处，正面鼓得最起劲
    yy = O[1] + (np.arange(NY) + .5) * DX; zz = (np.arange(NZ) + .5) * DX
    SW = (.45 + 1.4 / (1 + np.exp((yy + 28) / 8.)))[None, :, None] * (.7 + .8 * np.exp(-((zz - 26) / 16.) ** 2))[:, None, None]
    SW = SW.astype(np.float32)
    t_frame = 0.0
    while f < F1:
        if time.time() - t_start + t_frame * 1.1 > max_seconds:
            break
        t0 = time.time()
        ph = (f - F0) % UV_PERIOD
        if ph == 0: qa[:] = 0
        if ph == UV_PERIOD // 2: qb[:] = 0
        for sub in range(ns):
            ff = f + (sub + .5) / ns
            tm = (ff - F0) / TL.FPS
            th = thrust(ff)
            tot, td = sources(u, v, w, T, D, S, NZ, DX, O[0], O[1], tuple(nozzle(ff)), P['nozzle_r'], th,
                          P['jet_speed'], P['turb'], curve('buoy', ff), curve('push', ff), curve('lift', ff), curve('side', ff), P['wall_y'],
                          curve('notch', ff), curve('puff', ff), dt, tm, N)
            q = curve('flux', ff); sw = P['swell'] * _sm(8, 30, ff - F0)
            S *= np.float32(q * (1 - sw) / (tot * DX ** 3 + 5e2))
            np.minimum(S, 60.0, out=S)
            S += np.float32(min(6.0, q * sw / (td * DX ** 3 + 2e3))) * np.clip(D[::2, ::2, ::2], 0, 1) * SW
            dg = np.float32(math.exp(-curve('drag', ff) * dt))
            if dg < 1: u *= dg; v *= dg; w *= dg
            confinement(u, v, w, T, DX, P['vort'] * 10, dt)
            divergence(u, v, w, DX, S, dv)
            p = solve(dv)
            grad_sub(u, v, w, p, DX)
            act = block_active(D, 2, 1e-3)
            dens_sl(D, u, v, w, h, act, D1)
            dens_mc(D, D1, u, v, w, h, act, P['sharpen'] * dt, D2)
            _round(D2, P['round'] * dt / (DX / 2) ** 2, act, D)
            a = np.empty_like(T); advect_sl(T, .5, .5, .5, u, v, w, h, a)
            T = a * np.float32(math.exp(-2.6 * dt))
            r = NZ // 64
            a = np.empty_like(qa); advect_disp(qa, u, v, w, h, r, DX, a); qa = _soft(a)
            a = np.empty_like(qb); advect_disp(qb, u, v, w, h, r, DX, a); qb = _soft(a)
            nu = []
            for q_, oz, oy, ox in ((u, .5, .5, 0.), (v, .5, 0., .5), (w, 0., .5, .5)):
                a = np.empty_like(q_); advect_sl(q_, oz, oy, ox, u, v, w, h, a)
                b = np.empty_like(q_); advect_mc(q_, a, oz, oy, ox, u, v, w, h, b); nu.append(b)
            u, v, w = nu
        r = NZ // 64
        cc = lambda a: a[:64 * r, :128 * r, :128 * r].reshape(64, r, 128, r, 128, r).mean((1, 3, 5)).astype(np.float16)
        _pack(frame_path(f), dict(
            D=(np.sqrt(np.clip(D, 0, 1)) * 255 + .5).astype(np.uint8), T=T.astype(np.float16),
            qa=qa.astype(np.float16), qb=qb.astype(np.float16),
            vel=np.stack([cc(u), cc(v), cc(w)])))
        t_frame = time.time() - t0
        if verbose:
            m = D > .3; vol = m.sum() * (DX / 2) ** 3; yy = m.any((0, 2)); zz = m.any((1, 2)); xx = m.any((0, 1))
            print('烟 %d  %.1fs  推力%.2f  最快%.0f  体积%.0f  前沿y%.0f  高%.0f  宽%.0f' % (f, t_frame, th, max(abs(u).max(), abs(v).max(), abs(w).max()), vol,
                  O[1] + yy.argmax() * DX / 2, zz.nonzero()[0].max(initial=0) * DX / 2, xx.sum() * DX / 2), flush=True)
        f += 1
    _pack(st, dict(frame=np.array([f - 1]), u=u, v=v, w=w, T=T, D=D, qa=qa, qb=qb))
    return f >= F1


if __name__ == '__main__':
    ok = simulate(float(sys.argv[1]) if len(sys.argv) > 1 else 140)
    print("完成" if ok else "还没算完，再跑一次接着算"); sys.exit(0 if ok else 3)
