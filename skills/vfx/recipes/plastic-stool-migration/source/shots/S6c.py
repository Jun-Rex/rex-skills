"""S6c 走了：684–744。长焦，柱脚一截占右边，转椅仰头看，后退，转两圈，滚远。"""
import numpy as np
import rt
from shots import _s6 as K

F0 = 684
SPP = 8
SUN = np.array([-.62, .60, .46]); SUN = SUN/np.linalg.norm(SUN)
CC = (2.75, 0.)                                                # 柱子中心
CAM = np.array([-.35, -27., .95])


def cpos(g):
    back = K.ss(14, 30, g); away = max(0., g-43)
    return (-.55 - .85*back - .30*K.ss(24, 46, g) - .0052*away**2, .1 + .25*K.ss(24, 46, g) + .031*away**2)


def cyaw(g): return .12 + 4*np.pi*K.ss(23, 49, g) + 1.75*K.ss(44, 54, g)


def cback(g):
    """仰头，停住，慢慢低下来。"""
    look = K.ss(-6, 5, g)*(1-K.ss(17, 27, g))
    return .06 + .50*look + .015*np.sin(g*.5)*look


def small(g):
    """先探一点凳面，缩一下，再整把挪出来，抬头朝转椅走的方向看。"""
    e = .34*K.ss(30, 36, g) - .10*K.ss(37, 40, g) + .74*K.ss(42, 54, g)
    st = K.ss(30, 32, g)*(1-K.ss(34, 36, g)) + K.ss(42, 44, g)*(1-K.ss(51, 54, g))
    ph = 2*np.pi*g/6.
    L = K.shiver(g, .012, 2)
    for i, s in enumerate((0, np.pi, np.pi, 0)): L[i, 0] += st*.20*np.sin(ph+s)
    return K.pose([CC[0]-K.RCOL+.40-e, 1.32, .008*st*abs(np.sin(ph))], np.pi+.10*np.sin(g*.2)-.45*K.ss(49, 56, g),
                  pitch=.05*st*np.sin(ph*2)+.17*K.ss(50, 57, g), roll=0, legs=L)


def build(R, f):
    import kit, field
    g = float(f-F0); t = g/24
    fr = rt.Frame(t)
    def cam(gg):
        a = rt.shake(F0+gg, .04, 63)
        yaw = np.pi/2 + a[0]*.6 + .004*K.ss(16, 44, gg); pit = .005+a[1]*.6
        return CAM, CAM + 10*np.array([np.cos(yaw)*np.cos(pit), np.sin(yaw)*np.cos(pit), np.sin(pit)])
    p0, l0 = cam(g); p1, l1 = cam(g+.5)
    fr.cam(p0, l0, 10.3, pos1=p1, look1=l1, focus=26.9, fstop=5.6, lens_mm=200)
    fr.sun(tuple(SUN), K.SUNC, .6)
    fr.sky(zenith=(.17, .27, .44), horizon=(.70, .58, .42), glow=(1.3, .88, .48), glow_pow=8, cloud=.3, amb=1.0)
    fr.fog(density=.0022, height=40, glow=.7)
    field.ground(fr, R)
    def mask(x, y):
        r = np.hypot(x-CC[0], y-CC[1])
        clear = K.ss(2.1, 3.2, r) * (1-.80*np.exp(-((x+1.0)/1.7)**2-((y-.6)/2.2)**2))
        path = np.exp(-((x-.45)/.8)**2-((y+.4)/2.4)**2)          # 小凳子探出来那一块草踩倒了
        return clear*(1-.85*path)*np.where(y < -20, .55, .85)
    field.grass(fr, R, p0, l0, 12, t, density=.7, height=.24, rmax=95, mask=mask)
    pid = K.whole(R, 0 if False else 1)
    h = np.full(len(K.P), 7.)
    K.stack(fr, R, pid, h, h, t, t+.5/24, 0, 7., center=CC, face=np.array([-.25, -.97]), inner=.85)
    K.core(fr, 0, 9, 9, t, t+.5/24, center=CC, r=.95)
    # 柱脚边还没叠上去的，站着不动，都朝转椅看
    q = [(.10, -2.35), (.95, -2.75), (-.95, 2.35), (1.7, -2.5), (-1.7, 1.9)]
    for i, (dx, dy) in enumerate(q):
        yw = np.arctan2(.1-dy, -1.2-(CC[0]+dx))
        ps = lambda gg: K.pose([CC[0]+dx, dy, 0], yw+.25*(K.h01(i, 71)-.5), pitch=.06+.05*K.ss(8+i, 14+i, gg)+.01*np.sin(gg*.4+i*2), legs=None)
        K.big(fr, R, ps(g), ps(g+.5), i)
    K.small(fr, R, small(g), small(g+.5))
    K.chair(fr, R, cpos, cyaw, g, cback)
    n = 420; j = np.arange(n)
    pos = np.stack([-16+34*K.h01(j, 61), 26+80*K.h01(j, 62), 0*j], -1)
    yw = -np.pi/2 + 2.2*(K.h01(j, 63)-.5)
    kit.place(fr, R, dict(pos=pos, q=K.quat(yw, .05*np.sin(g*.11+j)), legs=np.zeros((n, 4, 3))), dict(pos=pos, q=K.quat(yw, .05*np.sin((g+.5)*.11+j)), legs=np.zeros((n, 4, 3))), lod=1, seed=j+1500)
    yy, xx = np.meshgrid(np.linspace(-30, 150, 90), np.linspace(-50, 50, 60), indexing='ij')
    gd = np.clip(.8*K.ss(6, 40, yy) + .30*np.exp(-((xx-CC[0])/4)**2-((yy-1)/4)**2), 0, 1)
    fr.dust(gd.astype(np.float32), (-50, -30, 50, 150), h=3.2, color=(.66, .50, .34), noise=4, wind=(1.2, .4), sigma=.02)
    return fr


def post(f):
    return dict(exposure=.9, warp=.12, warp_y=(.0, .5), sat=1.0, warm=.02, contrast=1.04)
