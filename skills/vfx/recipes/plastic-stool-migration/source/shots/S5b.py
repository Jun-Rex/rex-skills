"""S5b 落单：474–504，30 帧。小凳子一个人在空地上啃草。忽然定住，凳面抬起来，朝草丛那边转。"""
import numpy as np
import rt, kit, field
from shots import _s5 as c

SPP = 5
START = 474
CAM = np.array([0., 0., .52])
D = 15.0


def cam_look(k):
    sy, sp = rt.shake(START + k, .035, 52)
    return np.array([-.045 + .03 * c.ss(12, 28, k) + D * sy, D, .155 + .012 * c.ss(9, 16, k) + D * sp])


def mask(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    n = .5 + .5 * np.sin(x * 3.1 + 1.7 * np.sin(y * 1.1)) * np.sin(y * 1.7 + x * .8)
    base = .13 + .12 * n                                            # 啃短了的空地
    d = np.hypot((x + .02) / .34, (y - D) / .55)
    base = base * (.45 + .55 * c.ss(.6, 1.2, d))
    back = c.ss(D + 5., D + 14., y) * (.7 + .6 * n)                  # 远处就是那片高草
    near = np.where(y < 8.5, .42 * n * c.ss(5, 6, y), 0)
    return np.maximum.reduce([base, back, near])


def build(R, f):
    k = f - START
    t = k / 24.
    fr = rt.Frame(t + 2.)
    fov = 3.5
    foc = D + .25 * np.sin(k * .16) * np.exp(-k / 12.)
    fr.cam(CAM, cam_look(k), fov, pos1=CAM, look1=cam_look(k + .5), focus=foc, fstop=5.6, lens_mm=600)
    c.light(rt, fr)
    fr.fog(density=.0022, height=6., glow=.7)
    field.ground(fr, R)
    field.grass(fr, R, CAM, np.array([0, D, .16]), fov, t + 2., density=1.25, height=.5, rmax=180, mask=mask)
    c.trees(fr, R)
    c.lone(fr, R, k, D)
    return fr


def post(f):
    return dict(exposure=.96, sat=.86, warm=.0, contrast=1.12)
