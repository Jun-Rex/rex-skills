"""三段镜头，只由拍子算，不依赖 Blender，谁都能 import。
cam(拍) → dict(loc, look, lens, fstop, focus)。单位米、毫米；focus 是沿镜头轴线的对焦距离。
所有曲线都是二阶连续的样条，速度不会跳；只有第 80 拍（冲出屏幕）和第 16 拍（撞进屏幕）故意带着速度进出。"""
import numpy as np
from math import radians as rad, sin, cos, tan, exp, log
from scipy.interpolate import CubicSpline
SENSOR = 36.
# ---- 两台屏幕的位置，room.py 也从这里读 ----
TOP = .74                                                    # 桌面高
SCR = dict(w=.28, h=.21, r=.012, R=.62)                      # 老显示器可见区、圆角、玻璃弯的半径
PC98 = dict(x=0., y=.159, rot=0.); PC26 = dict(x=.63, y=.095, rot=-20.)   # 老电脑整机的落脚点和朝向
GLASS = np.array([0, -.179, .33])                            # 玻璃正中，老电脑自己的坐标
BIG = dict(c=(0., .20, 1.03), w=.60, h=.3375)                # 2026 年的大屏
SEAT = np.array([.22, -.30, TOP]); LAND = np.array([0., -.08, TOP])
def glass_pt(era): p = PC98 if era == '1998' else PC26; a = rad(p['rot']); x, y, z = GLASS; return np.array([p['x'] + x * cos(a) - y * sin(a), p['y'] + x * sin(a) + y * cos(a), TOP + z])

def ss(a, b, x): x = min(1, max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x)
def _pack(loc, look, lens, fstop, foc):
    loc, look = np.asarray(loc, float), np.asarray(look, float); ax = look - loc; ax /= np.linalg.norm(ax); return dict(loc=loc, look=look, lens=float(lens), fstop=float(fstop), focus=float((np.asarray(foc) - loc) @ ax))

# ---------------- s1：慢慢推，第 11 拍起越来越快，第 16 拍屏幕正好盖满 ----------------
D0, D1 = 2.30, .250
_b = np.linspace(-2, 18, 4001); _slow = .088 * np.array([ss(-6, 7, x) for x in _b]); _fast = np.maximum(0, (_b - 10.6) / 5.4) ** 2.6
_cum = lambda v: np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2 * np.diff(_b))])
_a, _f = _cum(_slow), _cum(_fast); _at = lambda c, x: np.interp(x, _b, c); _K = (log(D0 / D1) - (_at(_a, 16) - _at(_a, 0))) / (_at(_f, 16) - _at(_f, 0))
def _dist(b): return D0 * exp(-(_at(_a, b) - _at(_a, 0)) - _K * (_at(_f, b) - _at(_f, 0)))
def cam_s1(b):
    d = _dist(b); u = log(d / D1) / log(D0 / D1); u = max(0, u); g = glass_pt('1998'); w = u ** 1.6                       # u：1 起点 → 0 贴住屏幕
    az, el = rad(13.5 * u ** 1.25), rad(7.5 * u ** 1.1); look = g + w * np.array([-.13, .05, -.035]); loc = look + d * np.array([sin(az) * cos(el), -cos(az) * cos(el), sin(el)])
    return _pack(loc, look, 35 - 4 * w, 4 + 7 * (1 - u) ** 3, g)

# ---------------- s7 + s8：一条接到底 ----------------
# 每行：拍, 机位, 看向, 焦距, 光圈, 对焦点
_P = lambda ang, r, z, c=(.13, -.22): (c[0] + r * sin(rad(ang)), c[1] - r * cos(rad(ang)), z)
SX = .0        # 她坐下的横向位置，和 otter_moves.py 对齐
KEY = [
    (82.0, (-.21, -1.24, 1.00), (.00, -.06, .945), 35, 4.0, (0, -.12, .90)),
    (84.0, (-.23, -1.22, .985), (.05, -.13, .925), 35, 4.0, (.05, -.17, .90)),
    (86.0, (-.10, -1.20, .975), (.02, -.18, .910), 35, 4.0, (.10, -.22, .90)),
    (88.0, (.03, -1.18, .970), (SX - .01, -.27, .900), 36, 3.6, (SX, -.33, .92)),
    (90.0, (SX - .07, -.98, .965), (SX + .03, -.30, .925), 40, 3.2, (SX, -.38, .95)),
    (91.4, (SX - .05, -.93, .968), (SX + .03, -.30, .932), 41, 3.2, (SX, -.38, .95)),
    (92.7, (SX - .10, -1.36, 1.06), (.05, -.22, 1.035), 33, 3.8, (SX, -.34, .93)),
    (94.2, _P(-7, 1.42, 1.13), (.05, -.16, 1.085), 30, 4.0, (SX, -.32, .92)),
    (96.0, _P(-11, 1.52, 1.19), (.05, -.12, 1.115), 29, 4.2, (SX, -.32, .92)),
    (99.0, _P(-18, 1.62, 1.28), (.08, -.08, 1.125), 27.5, 4.5, (.18, -.25, .95)),
    (102., _P(-13, 1.70, 1.36), (.08, -.06, 1.135), 27, 4.8, (.18, -.25, .95)),
    (105., _P(0, 1.70, 1.37), (.09, -.07, 1.130), 27, 4.8, (.18, -.25, .95)),
    (108., _P(15, 1.55, 1.30), (.11, -.12, 1.095), 28.5, 4.5, (SX, -.28, .94)),
    (110., _P(23, 1.32, 1.20), (.13, -.17, 1.045), 30.5, 4.0, (SX, -.32, .93)),
    (112., _P(27, 1.04, 1.095), (.15, -.21, .975), 33, 3.8, (SX, -.34, .93)),
    (114., (.545, -1.08, 1.065), (.195, -.20, .945), 35, 4.0, (.24, -.28, .94)),
    (117., (.475, -1.19, 1.095), (.285, -.10, .965), 35, 4.6, (.38, -.18, .96)),
    (120., (.395, -1.245, 1.125), (.335, -.045, .978), 35, 5.6, (.50, -.10, 1.0)),
    (123., (.355, -1.255, 1.135), (.345, -.030, .982), 35, 5.6, (.53, -.08, 1.0)),
    (128., (.345, -1.235, 1.135), (.352, -.028, .984), 35, 5.6, (.54, -.08, 1.0)),
]
_t = np.array([k[0] for k in KEY]); _v = np.array([[*k[1], *k[2], k[3], k[4], *k[5]] for k in KEY], float)
_V0 = np.array([0, BIG['c'][1] - .578, 1.03, 0, .20, 1.03, 35, 8, 0, .20, 1.03])                                  # 第 80 拍：大屏刚好盖满
_n = _v.shape[1]; _ve = (_v[-1] - _v[-2]) / 5 * .5
_sp = CubicSpline(np.r_[80, 80.55, 81.1, _t], np.vstack([_V0, _V0 + (_v[0] - _V0) * .40, _V0 + (_v[0] - _V0) * .80, _v]), bc_type=((1, (_v[0] - _V0) * .55), (1, _ve)))
def cam_s7(b): v = _sp(min(128, max(80, b))); return _pack(v[0:3], v[3:6], v[6], v[7], v[8:11])
cam_s8 = cam_s7
def cam(b): return cam_s1(b) if b < 40 else cam_s7(b)

def matrix(c):
    """相机的 4×4 世界矩阵（列：右、上、后、位置）。Blender 和 three.js 的相机都朝 -Z 看、+Y 朝上，可以直接用，世界还是 z 朝上"""
    z = c['loc'] - c['look']; z /= np.linalg.norm(z); x = np.cross((0, 0, 1), z); x /= np.linalg.norm(x); y = np.cross(z, x); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, c['loc']; return M
def fovy(c, asp=16 / 9): return float(np.degrees(2 * np.arctan(SENSOR / asp / 2 / c['lens'])))
def project(c, p, asp=16 / 9):
    """世界点 → 画面坐标，左下 (0,0) 右上 (1,1)，第三个是距离"""
    M = matrix(c); q = (np.asarray(p, float) - M[:3, 3]) @ M[:3, :3]; k = c['lens'] / SENSOR; d = -q[..., 2]; return np.stack([.5 + q[..., 0] / d * k, .5 + q[..., 1] / d * k * asp, d], -1)
def glass_mesh(era, nx=28, ny=21, lift=0.):
    """老电脑屏幕玻璃：弧面网格（世界坐标）+ uv（0–1，v 朝上）+ 三角面"""
    p = PC98 if era == '1998' else PC26; u, v = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1)); x, z = (u - .5) * SCR['w'], (v - .5) * SCR['h']; y = (x * x + z * z) / (2 * SCR['R']) - lift; L = np.stack([x, y, z], -1).reshape(-1, 3) + GLASS; a = rad(p['rot']); W = np.stack([p['x'] + L[:, 0] * cos(a) - L[:, 1] * sin(a), p['y'] + L[:, 0] * sin(a) + L[:, 1] * cos(a), TOP + L[:, 2]], -1)
    i = np.arange(ny * (nx + 1)).reshape(ny, nx + 1)[:, :-1].ravel(); n = nx + 1; F = np.concatenate([np.stack([i, i + 1, i + n + 1], 1), np.stack([i, i + n + 1, i + n], 1)]); return W, np.stack([u.ravel(), v.ravel()], 1), F
if __name__ == '__main__':
    for b in list(range(0, 17, 2)) + [15.9] + [80, 80.25, 80.5, 81] + list(range(82, 129, 2)):
        c = cam(b); era = '1998' if b < 40 else '2026'; q = project(c, glass_mesh(era)[0]); s = project(c, SEAT + [0, 0, .13]); print(f"{b:6.2f} loc {np.round(c['loc'],3)} lens {c['lens']:.1f} 对焦 {c['focus']:.2f} 老屏 x {q[:,0].min():.2f}–{q[:,0].max():.2f} y {q[:,1].min():.2f}–{q[:,1].max():.2f}  坐处 {np.round(s,2)}")
