"""S5a 潜伏：420–474，54 帧。高草里的黑色转椅，椅背压得很低，挪两下，停。焦点先在前景草叶，再慢慢找到它。"""
import numpy as np
import rt, kit, field
from shots import _s5 as c

SPP = 5
START = 420
CAM = np.array([0., 0., .82])
D = 21.0
YAW = np.radians(-90 + 62)           # 大致横着，偏朝镜头，压低的椅背才看得出来


def creep(k):
    """往前蹭了多少米：两下，每下起得慢、收得更慢，停住时一点不动。"""
    a = .17 * c.ss(5, 14, k) + .15 * c.ss(17, 27, k)
    b = .10 * c.ss(41, 50, k)
    return a + b


def chair_state(k):
    s = creep(k)
    v = (creep(k + .5) - creep(k - .5)) * 24
    u = np.array([np.cos(YAW), np.sin(YAW)])
    p = np.array([-.12, D]) + u * (s - .16)
    low = .80 + .10 * c.ss(0, 30, k) - .16 * v                                  # 越走越低，动的时候背再沉一点
    swivel = np.radians(9) * c.ss(24, 54, k) - np.radians(4)               # 停着的时候只有椅背极慢地转
    return dict(p=p, yaw=YAW, tilt=low * np.radians(50), swivel=swivel, roll=s / .03, cas=np.radians([4, -9, 12, -6, 7]) + .5 * np.exp(-s / .05) * np.array([1, -.7, .4, .9, -1.1]), sink=.055)


def camera(k):
    def look(kk):
        sy, sp = rt.shake(START + kk, .035, 51)
        s = creep(max(kk - 5, 0))
        return np.array([.02 + .30 * s + D * sy, D, .585 - .02 * s + D * sp])
    return look(k), look(k + .5)


def focus(k):
    # 屈光度里拧：近处草叶 → 过头一点 → 拉回来咬住
    q = np.interp(k, [0, 6, 9, 13, 17, 20, 23, 27, 60], [1 / 7.4, 1 / 7.6, 1 / 8.8, 1 / 13., 1 / 21.5, 1 / 24.5, 1 / 23., 1 / (D - .1), 1 / (D - .1)])
    return 1. / q


def mask(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    n = .5 + .5 * np.sin(x * 2.1 + 1.7 * np.sin(y * .9)) * np.sin(y * 1.3 + x * .6)
    behind = c.ss(D + .5, D + 1.6, y) * (.95 + .5 * n)
    # 椅子跟前草分开一道缝，只到坐垫底下
    d = np.hypot((x + .05) / .75, (y - D + .3) / .8)
    front = (1.02 + .42 * n) * (y > D - 4.5) * (1 - c.ss(D + .3, D + .9, y))
    gap = .62 + .38 * c.ss(.25, 1.0, np.abs(x - .02))
    mid = .30 * c.ss(9., 13., y) * (y <= D - 4.5)
    near = np.where(y < 9, 1.16 * (.55 + .45 * n) * c.ss(5., 6., y), 0)
    near = near * (.52 + .48 * c.ss(.05, .28, np.abs(x - .02) / np.maximum(y / 21., .1) * .9))
    under = 1 - .30 * (1 - c.ss(.5, .9, d))
    return np.maximum.reduce([behind, front * gap * under, mid, near])


def build(R, f):
    k = f - START
    t = k / 24.
    fr = rt.Frame(t)
    l0, l1 = camera(k)
    fov = 5.3
    fr.cam(CAM, l0, fov, pos1=CAM, look1=l1, focus=focus(k), fstop=4., lens_mm=500)
    c.light(rt, fr)
    fr.fog(density=.0022, height=6., glow=.7)
    field.ground(fr, R)
    field.grass(fr, R, CAM, np.array([0, D, .47]), fov, t, density=1.25, height=.62, rmax=160, mask=mask)
    c.trees(fr, R)
    c.put_chair(fr, R, chair_state(k), chair_state(k + .5))
    return fr


def post(f):
    return dict(exposure=.88, sat=.86, warm=.0, contrast=1.12)
