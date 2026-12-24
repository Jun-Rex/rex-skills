"""S6b 叠：612–684。仰拍，一把跳上一把叠成大柱子，镜头一路升过云层。"""
import numpy as np
import rt
from shots import _s6 as K

F0 = 612
SPP = 8

# 柱顶高度：速度先指数加快，封顶，再收住。按 0.05 帧积分成表，和渲染顺序无关
_g = np.arange(0, 80, .05)
_ve = .040*np.exp(.215*(_g-6)) * K.ss(4.5, 6.5, _g)
_v = _ve*17/(_ve+17)
_v = _v*(1-K.ss(43, 58, _g)) + .42*K.ss(45, 58, _g)
_H = np.cumsum(_v)*.05
def H(g): return np.interp(g, _g, _H)
_ker = np.exp(-.5*(np.arange(-60, 61)*.05/1.3)**2); _ker /= _ker.sum()
_Hs = np.convolve(np.pad(_H, 60, mode='edge'), _ker, 'valid')     # 镜头跟的是抹平过的高度
def Hs(g): return np.interp(g, _g, _Hs)
HEND = float(H(72))
CL1 = HEND + 1; CL0 = CL1 - 105                                 # 云顶、云底

DEL = K.RAD*2.0 + 2.2*K.h01(np.arange(len(K.P)), 21)
DEL = np.maximum(DEL - DEL.min() - 1.5, 0)
TAPER = .42*K.RAD**1.3 + .5*K.h01(np.arange(len(K.P)), 22)
def lagtop(g, c=slice(None)):
    lag = H(g)-H(g-DEL[c])                                      # 外圈总比中间矮一截，但最多矮三四米
    return np.maximum(0, H(g) - 2.4*np.tanh(lag/2.4) - TAPER[c]*K.ss(8, 24, g))
def tops(g): return lagtop(g)


def SHT(g): return .5 - .40*K.ss(16, 28, g)      # 冲高那段快门收短，叠着的每一把才看得清


def cam(g):
    sh = rt.shake(F0+g, .22*(1-.75*K.ss(44, 60, g)), 61)
    zc = .42 + .93*Hs(g-3.2)*1.0
    zc = zc*(1-K.ss(40, 66, g)) + (HEND-5.4+.10*(g-72))*K.ss(40, 66, g)
    D = 7.2 + 5*K.ss(8, 30, g) + 3*K.ss(30, 44, g) + 12*K.ss(46, 74, g)**1.1
    ph = np.radians(-168 + 34*K.ss(0, 72, g) )
    a = K.axis(zc+4, g/24)*.6*K.ss(20, 40, g)
    p = np.array([D*np.cos(ph)+a[0], D*np.sin(ph)+a[1], zc])
    el = np.degrees(np.arctan2(max(0., float(Hs(g))-zc), D))
    cap = 25 - 17*K.ss(27, 38, g)                               # 冲高那段把地平线留在画面底下，看得出有多高
    pit = np.radians(3.2 + cap*np.tanh(.68*el/cap)*(1-K.ss(42, 58, g)) - 4.5*K.ss(42, 63, g))
    off = np.radians(1.5 + 6*K.ss(46, 68, g))                 # 收尾柱子放在画面偏左，右边留给云海
    yaw = np.arctan2(a[1]-p[1], a[0]-p[0]) - off + sh[0]; pit = pit + sh[1]
    d = np.array([np.cos(yaw)*np.cos(pit), np.sin(yaw)*np.cos(pit), np.sin(pit)])
    return p, d, D


def jumpers(fr, R, pid, g):
    """往上蹿的：每把有自己的落点时刻，从下面柱壁或地上起跳，划一道弧落在顶上。"""
    L = 7.5
    n = 330; j = np.arange(n)
    arr = 7 + 70*np.sort(K.h01(j, 31))**.62                     # 落点时刻
    c = (K.h01(j, 32)*len(K.P)).astype(int)
    m = (g > arr-L) & (g < arr)
    if not m.any(): return
    j, arr, c = j[m], arr[m], c[m]
    def st(gg):
        u = np.clip((gg-arr)/L+1, 0, 1)
        e = lagtop(arr, c)
        hop = 3.2 + 3.*K.h01(j, 33)
        zs = np.maximum(0, H(gg) - hop - 2.5) if g > 24 else np.zeros(len(j))
        ze = lagtop(gg, c) if g > 24 else e
        an = 2*np.pi*K.h01(j, 34); r0 = 2.3 + 1.7*K.h01(j, 35)
        w = u
        x = (1-w)*r0*np.cos(an) + w*K.P[c, 0]; y = (1-w)*r0*np.sin(an) + w*K.P[c, 1]
        z = zs*(1-u) + ze*u + 4*u*(1-u)*(1.0+.9*K.h01(j, 36))*np.minimum(1, .38+ze/3.) + .0
        ax = K.axis(z, gg/24)
        yaw = an + np.pi + .5*(K.h01(j, 37)-.5)
        return np.stack([x+ax[:, 0], y+ax[:, 1], z], -1), K.quat(yaw, .75*(1-u)-.55*u*(1-u)*2-.1, .5*(K.h01(j, 38)-.5)*4*u*(1-u))
    p0, q0 = st(g); p1, q1 = st(g+SHT(g))
    fr.add(pid, K.mats(p0, q0), K.mats(p1, q1), K.reds(j+7000), .4, .3, K.h01(j, 39).astype(np.float32))


def climbers(fr, R, pid, g, zc, zlo, zhi):
    """顺着柱壁一蹬一蹬往上跳的。"""
    k = np.arange(int(max(0, zlo-8)/.62), int(max(0, zhi)/.62)+1)
    if len(k) == 0: return
    per = 9 + 4*K.h01(k, 41); ph = K.h01(k, 42); hop = 1.0 + .9*K.h01(k, 43)
    an0 = 2*np.pi*K.h01(k, 44)
    def st(gg):
        u = gg/per + ph; n = np.floor(u); w = u-n
        fl = np.clip((w-.28)/.72, 0, 1)                         # 前 28% 蹲在壁上，其余在空中
        z = k*.62 + (n + fl*(2-fl))*hop - 72/per*hop*.5
        r = K.RCOL + .10 + .62*4*fl*(1-fl)*(.6+.6*K.h01(k, 45))
        an = an0 + .10*np.sin(n*2.4+k) + .1*fl
        ax = K.axis(z, gg/24)
        pt = .95 - .5*np.sin(np.pi*fl)
        return np.stack([r*np.cos(an)+ax[:, 0], r*np.sin(an)+ax[:, 1], z], -1), K.quat(an+np.pi, pt, .35*np.sin(n*3.1+k)), z
    p0, q0, z0 = st(g); p1, q1, _ = st(g+SHT(g))
    m = (z0 > .3) & (z0 < H(g)-1.2) & (H(g) > 3)
    if m.any():
        fr.add(pid, K.mats(p0[m], q0[m]), K.mats(p1[m], q1[m]), K.reds(k[m]+9000), .4, .3, K.h01(k[m], 46).astype(np.float32))


def rushers(fr, R, g, pc):
    """四面八方冲回来的凳群，冲到柱脚就跳上去。"""
    import kit
    n = 3400; j = np.arange(n)
    an = 2*np.pi*K.h01(j, 51); sp = 6.2 + 2.6*K.h01(j, 52)
    r = 2.6 + 75*K.h01(j, 53)**1.15                             # 越近越密
    r = r - sp*g/24
    m = r > 2.7 + .8*K.h01(j, 54)
    a2 = an + .25*np.sin(r*.12+j)
    pos = np.stack([r*np.cos(a2), r*np.sin(a2), 0*r], -1)
    m &= np.hypot(pos[:, 0]-pc[0], pos[:, 1]-pc[1]) > 1.5
    # 镜头跟前那条缝留出来，别让人家把镜头撞了
    kit.herd(fr, R, pos[m].astype(np.float32), (a2+np.pi)[m].astype(np.float32), g/24, sp[m].astype(np.float32), (j[m]+400).astype(np.int64), pc)


def build(R, f):
    g = float(f-F0); t = g/24
    fr = rt.Frame(t)
    p0, d0, D = cam(g); p1, d1, _ = cam(g+float(SHT(g)))
    fr.cam(p0, p0+d0*10, 54, pos1=p1, look1=p1+d1*10, focus=float(D), fstop=5.6, lens_mm=35)
    hi = float(K.ss(24, 48, g))
    fr.sun(tuple(K.SUN), K.SUNC, .6)
    fr.sky(zenith=(.16*(1-.35*hi), .27*(1-.25*hi), .46), horizon=(.66+.14*hi, .58+.20*hi, .46+.31*hi), glow=(1.5, 1.05, .6), glow_pow=9, cloud=.5, amb=1.0)
    zc = p0[2]
    fr.fog(density=.0016, height=60, glow=.6)
    fr.clouds(CL0, CL1, .46, .05)
    if hasattr(fr, 'far'): fr.far(9000 if g > 40 else 3000)
    if zc < 150:
        import field
        field.ground(fr, R)
        if zc < 14:
            look = p0+d0*10
            field.grass(fr, R, p0, look, 54, t, density=.6, height=.32, rmax=45, mask=lambda x, y: K.ss(3.0, 9, np.hypot(x, y))*.9+.05)
        if zc < 60: rushers(fr, R, g, p0)
        ny = nx = 96; e = 60.
        yy, xx = np.meshgrid(np.linspace(-e, e, ny), np.linspace(-e, e, nx), indexing='ij'); rr = np.hypot(xx, yy)
        gd = np.clip(.75*np.exp(-((rr-4)/7)**2) + .55*K.ss(6, 30, rr), 0, 1) * K.ss(1.5, 5, np.hypot(xx-p0[0], yy-p0[1]))
        fr.dust(gd.astype(np.float32), (-e, -e, e, e), h=2.6, color=(.62, .47, .32), noise=2.2, wind=(1.2, .6), sigma=.065)
    pid = K.whole(R, 1 if D < 16 else 2)
    h0 = tops(g); Ht = float(H(g))
    zlo, zhi = max(0, zc-120), min(Ht, zc+150)
    cs = np.cos(np.radians(34)); fc = -np.array([d0[0], d0[1]])/np.hypot(d0[0], d0[1])
    def cone(X):
        a = X-p0; b = X-p1
        return ((a@d0) > cs*np.linalg.norm(a, axis=1)-.6) | ((b@d1) > cs*np.linalg.norm(b, axis=1)-.6)
    if Ht > .02:
        K.stack(fr, R, pid, h0, h0, t, t+.5/24, zlo, zhi, face=fc, cone=cone)
        K.core(fr, zlo, zhi, float(h0.min())-.2, t, t+.5/24, r=.95)
    jumpers(fr, R, pid, g)
    climbers(fr, R, pid, g, zc, zc-60, min(Ht, zc+80))
    return fr


MIST = (.86, .76, .64)      # 量第 660 帧云里的颜色得来


def post(f):
    g = f-F0
    # 穿云本身只有一帧，上下两种天会硬跳。前后各补几帧扑面的云气，淡进淡出
    mist = np.interp(f, [655, 656, 657, 658, 659, 660, 661, 662, 663, 664, 665], [0, .10, .26, .50, .78, .62, .72, .46, .25, .10, 0])
    return dict(exposure=float(1.0-.30*K.ss(40, 54, g)), sat=1.0, warm=.02, contrast=1.04, mist=float(mist), mist_col=MIST)
