"""S6a 绝路：582–612。长焦隔着虚掉的转椅肩膀，小凳子贴着土崖发抖。"""
import numpy as np
import rt
from shots import _s6 as K

F0 = 582
SPP = 8
SUN = np.array([.30, -.80, .52]); SUN = SUN/np.linalg.norm(SUN)
CAM = np.array([-19., .06, .50])


def bluff(fr, R):
    """土崖：正面一堵，右边圆着拐过去，往后退远。沿崖脚走 u 米、往上 z 米，凹凸全是噪声推出来的。"""
    import field
    h = 2.7; r = .9; y1 = 7.; yc = -.42 + r; x0 = .30
    a = y1-yc; b = r*np.pi/2
    u = np.concatenate([np.linspace(0, a-2.2, 160), np.linspace(a-2.2, a+b+2, 420)[1:], np.linspace(a+b+2, a+b+16, 160)[1:]])
    w = np.concatenate([np.linspace(-.05, .9, 130), np.linspace(.9, h, 90)[1:]])
    U, Z = np.meshgrid(u, w, indexing='ij'); th = np.clip((U-a)/r, 0, np.pi/2)
    ex = np.maximum(U-a-b, 0)
    X = x0 + r*(1-np.cos(th)) + ex; Y = np.where(U < a, y1-U, yc - r*np.sin(th))
    nx, ny = -np.cos(th), -np.sin(th)
    vn = lambda x, y, c, k: field.vnoise(x.ravel(), y.ravel(), c, k).reshape(x.shape)-.5
    q = U + .25*vn(U, Z, .7, 3)
    g1 = np.abs(vn(q, Z*.16, .55, 4))*2; g2 = np.abs(vn(q, Z*.30, .19, 5))*2
    s = np.clip(Z/h, 0, 1)
    d = .55*vn(U, Z*.5, 1.7, 1) - .30*(1-np.clip(g1*2.2, 0, 1))**1.6*(.3+.7*s) - .09*(1-np.clip(g2*2., 0, 1))**1.5
    d = d*np.clip(.35+Z*1.2, 0, 1) + .07*vn(U*.35, Z*7+.3*vn(U, Z, .5, 9), 1., 6)*np.clip(Z*4, 0, 1) + .05*vn(U, Z, .13, 7) + .022*vn(U, Z, .045, 8)
    d = d + .30*np.exp(-np.maximum(Z, 0)/.13) - .30*s
    X = X + nx*d; Y = Y + ny*d
    # 崖顶往里收平
    V = np.stack([X, Y, Z], -1); cap = np.stack([V[:, -1] + np.stack([-nx[:, -1]*k, -ny[:, -1]*k, 0*nx[:, -1]+.05*k], -1) for k in (.5, 2., 6.)], 1)
    V = np.concatenate([V, cap], 1); n, m = V.shape[:2]
    i, j = np.meshgrid(np.arange(n-1), np.arange(m-1), indexing='ij'); i, j = i.ravel(), j.ravel()
    F = np.concatenate([np.stack([i*m+j, (i+1)*m+j, (i+1)*m+j+1], -1), np.stack([i*m+j, (i+1)*m+j+1, i*m+j+1], -1)])
    V = V.reshape(-1, 3); fn = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]])
    N = np.stack([np.bincount(F.ravel(), np.repeat(fn[:, k], 3), len(V)) for k in range(3)], 1); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    if 's6_bluff' not in getattr(R, 'names', {}) or True:
        pid = R.mesh('s6_bluff', V.astype(np.float32), F.astype(np.int32), 8, N=N.astype(np.float32))
    fr.add(pid, rt.T(0, 0, 0), None, color=(.36, .215, .125))


def small(g):
    """倒着退四小步，退到贴住土崖，再也没处退，只剩抖。"""
    e = float(K.ss(0, 13, g)); x = -.26 + .26*e
    st = 1-K.ss(11, 15, g)
    L = K.shiver(g, .035 + .015*K.ss(12, 18, g), 1)
    ph = 2*np.pi*g/6.5
    for i, s in enumerate((0, np.pi, np.pi, 0)):
        L[i, 0] += st*.13*np.sin(ph+s); L[i, 1] += .02
        L[i, 0] += -.10*K.ss(10, 16, g)                         # 腿往前撑着，身子往后压
    bob = st*.006*abs(np.sin(ph)) + .0018*np.sin(g*2.3)
    look = .10*K.ss(17, 23, g)
    return K.pose([x + .0025*np.sin(g*2.9), -.01 + .002*np.sin(g*3.7), bob], np.pi + .07*np.sin(g*.35) + .22*K.ss(18, 25, g),
                  pitch=.10 + .10*K.ss(8, 16, g) + .012*np.sin(g*2.6), roll=.012*np.sin(g*3.1), legs=L)


def chairx(g):
    """一步，停，一步，停。"""
    return -6.10 + .30*K.ss(1, 9, g) + .34*K.ss(13, 23, g) + .06*K.ss(27, 33, g)


def build(R, f):
    import kit, props, field
    g = float(f-F0); t = g/24
    fr = rt.Frame(t)
    def cam(gg):
        a = rt.shake(F0+gg, .05, 62)
        p = CAM + np.array([.10*gg/30, -.03*gg/30, .01*np.sin(gg*.2)])
        yaw = -.0095 + a[0]*.45; pit = np.arctan2(.20-p[2], 19.)+a[1]*.6
        return p, p + 10*np.array([np.cos(yaw)*np.cos(pit), np.sin(yaw)*np.cos(pit), np.sin(pit)])
    p0, l0 = cam(g); p1, l1 = cam(g+.5)
    fr.cam(p0, l0, 4.3, pos1=p1, look1=l1, focus=18.95 - 2.2*float(1-K.ss(-4, 5, g)), fstop=5.0, lens_mm=400)
    fr.sun(tuple(SUN), K.SUNC, .6)
    fr.sky(zenith=(.17, .27, .44), horizon=(.86, .74, .56), glow=(1.6, 1.1, .6), glow_pow=8, cloud=.3, amb=1.0)
    fr.fog(density=.0022, height=40, glow=.7)
    field.ground(fr, R)
    field.grass(fr, R, p0, l0, 7, t, density=.7, height=.16, rmax=60,
                mask=lambda x, y: np.where((np.abs(y) < 1.1) & (x < 1.2), .10 + .5*K.ss(.45, 1.05, np.abs(y)), .9))
    bluff(fr, R)
    K.small(fr, R, small(g), small(g+.5))
    K.chair(fr, R, lambda q: (chairx(q), .43), lambda q: -.07+.02*np.sin(q*.12), g, lambda q: .02+.03*np.sin(q*.3))
    n = 1500; j = np.arange(n)
    x = 27 + 150*K.h01(j, 1)**.8; sp = 8 + 2.5*K.h01(j, 3); y = -.047*(x+19) - 2.5 + (.040*(x+19)+4.)*K.h01(j, 2)
    pos = np.stack([x - sp*t*1.0, y, 0*x], -1)
    kit.herd(fr, R, pos.astype(np.float32), (np.pi + .18*(K.h01(j, 4)-.5)).astype(np.float32), t, sp.astype(np.float32), j+900, p0)
    yy, xx = np.meshgrid(np.linspace(-60, 40, 60), np.linspace(-12, 260, 100), indexing='ij')
    gd = np.clip(K.ss(30-8*t, 60-8*t, xx)*.9 + .10*K.ss(-9, -4, -np.abs(xx)), 0, 1)
    fr.dust(gd.astype(np.float32), (-12, -60, 260, 40), h=4.5, color=(.66, .50, .34), noise=5, wind=(-3, .5), sigma=.045)
    return fr


def post(f):
    return dict(exposure=.93, warp=.12, warp_y=(.0, .45), sat=1.0, warm=.02, contrast=1.04)
