"""高潮大全景：整座城铺在钟面上。14 小节贴着指针扫城，18.1 到 20.1 拉到最大、收干净、黑。"""
import sys, numpy as np
from gears import *
from street import octa
from beats import B, 帧, 拍于, 秒, FPS
范围 = [(帧(B(14)), 帧(B(15))), (帧(B(18)), 帧(B(20)))]
TAU = 2*np.pi; RR = 700.  # 钟面半径
D = np.radians
cl = lambda x: np.clip(x, 0, 1)
ease = lambda x: (lambda q: q*q*(3-2*q))(cl(x))
frac = lambda x: x-np.floor(x)
A14, A18, A193, A194 = B(14), B(18), B(19, 3), B(19, 4)

# ---------- 指针的角度 ----------
def 角14(b):  # 每拍猛进一大格再滑行
    x = np.asarray(b, float)-A14; n = np.floor(x); u = x-n
    return D(20)+D(17)*(n+.74*(1-np.exp(-6.5*u))/(1-np.exp(-6.5))+.26*u)
_t = np.linspace(-1, 6.5, 1501)
_v = np.interp(_t, [-1, 0, 1, 2, 3, 4, 5, 6.5], [.12, .2, .26, .38, .55, .78, 1.0, 1.0])       # 每拍转几圈
_v = _v*(1+.45*np.exp(-frac(_t)*5)-.09)
_c = np.concatenate([[0], np.cumsum((_v[1:]+_v[:-1])/2*np.diff(_t))])
_z = np.interp(0, _t, _c)
def 角18(b): return TAU*(np.interp(np.asarray(b)-A18, _t, _c)-_z)+D(100)
_w = np.minimum(_v, .74); _d = np.concatenate([[0], np.cumsum((_w[1:]+_w[:-1])/2*np.diff(_t))]); _dz = np.interp(0, _t, _d)
def 昼18(b): return TAU*(np.interp(np.asarray(b)-A18, _t, _d)-_dz)+D(100)   # 昼夜界线追着指针跑，慢半步，不闪

def 扇(a0, a1, r, n=96):
    a = np.linspace(a0, a1, n+1); v = np.concatenate([[[0, 0, 0]], np.c_[r*np.cos(a), r*np.sin(a), 0*a]])
    return v, np.array([(0, i+1, i+2) for i in range(n)])
def 弧(r, a0, a1, w):
    n = max(3, int((a1-a0)*r/60)); a = np.linspace(a0, a1, n+1); c, s = np.cos(a), np.sin(a)
    v = np.concatenate([np.c_[(r-w)*c, (r-w)*s, 0*a], np.c_[(r+w)*c, (r+w)*s, 0*a]]); i = np.arange(n); m = n+1
    return v, np.concatenate([np.stack([i, m+i, m+i+1], 1), np.stack([i, m+i+1, i+1], 1)])
def 刃(L=655., tail=170., z0=14., z1=74.):
    """像墙一样的红指针，+x 指向针尖：上下弦、斜撑、黑腹板分两份网格"""
    P = []; W = lambda x: np.interp(x, [-tail, 0, L*.75, L*.93, L], [30, 26, 17, 10, .4]); Zt = lambda x: np.interp(x, [-tail, 0, L*.8, L], [z1, z1, z1-14, z0+9])
    xs = np.r_[np.linspace(-tail, L*.93, 34), L]
    def 梁(fy0, fy1, fz0, fz1):
        V = []; T = []
        for x in xs:
            w = W(x)/2; a, c = z0, Zt(x); V += [(x, fy0*w, a+fz0(c-a)), (x, fy1*w, a+fz0(c-a)), (x, fy1*w, a+fz1(c-a)), (x, fy0*w, a+fz1(c-a))]
        for i in range(len(xs)-1):
            for j in range(4): a = i*4+j; b = i*4+(j+1) % 4; T += [(a, b, b+4), (a, b+4, a+4)]
        k = (len(xs)-1)*4; return np.array(V), np.array(T+[(0, 2, 1), (0, 3, 2), (k, k+1, k+2), (k, k+2, k+3)])
    P += [梁(-1, 1, lambda h: h-7, lambda h: h), 梁(-1.25, 1.25, lambda h: h-1.6, lambda h: h+.6), 梁(-1, 1, lambda h: 0*h, lambda h: 6+0*h)]
    x = -tail; k = 0
    while x < L*.90:
        st = 30.; h = Zt(x+st/2)-z0-12; zc = z0+6+h/2
        for sg in (-1, 1):
            y = sg*W(x+st/2)*.44
            P.append(tf(xf((x+st/2, y, zc), (np.hypot(st, h), 2.2, 4.4), ry(np.arctan2(h, st)*(1 if k % 2 else -1))), box())); P.append(tf(xf((x, y, zc), (3.4, 2.6, h+4)), box()))
        x += st; k += 1
    web = 梁(-.5, .5, lambda h: 3+0*h, lambda h: h-3)
    return merge(P), web

class 镜:
    def __init__(s, 线程=1):
        s.S = S = Scene(线程); R = np.random.default_rng(1404); s.bx = S.mesh(*box()); s.oc = S.mesh(*octa())
        # 一栋楼的位置
        r, a, w, d, h = [], [], [], [], []
        for i, rr in enumerate(np.arange(74, 622, 20.5)):
            if i % 7 == 5: continue                                  # 环路
            n = int(TAU*rr/19.5); q = (np.arange(n)+.5)/n*TAU+R.uniform(0, 1)*TAU/n
            av = np.abs(frac(q/TAU*12+.5)-.5)/12*TAU*rr; q = q[(av > 14)]; m = len(q)   # 十二条大道
            r += list(rr+R.uniform(-1.5, 1.5, m)); a += list(q % TAU); w += list(R.uniform(10, 16.5, m)); d += list(R.uniform(10, 16.5, m))
            hot = np.exp(-((rr-330)/210)**2); h += list(np.clip(R.gamma(2.6, 13, m)*(.55+1.0*hot)+12, 14, 150))
        s.r, s.a, s.w, s.d, s.h = map(np.array, (r, a, w, d, h)); N = s.N = len(s.r); s.nf = np.clip((s.h/9.5).round(), 3, 14).astype(int); s.fh = s.h/s.nf
        s.x, s.y = s.r*np.cos(s.a), s.r*np.sin(s.a)
        s.bi = np.repeat(np.arange(N), s.nf); s.k = np.concatenate([np.arange(n) for n in s.nf]); K = s.K = len(s.bi)
        s.top = (s.nf[s.bi]-1-s.k); ax = R.normal(size=(K, 3)); s.ax = ax/np.linalg.norm(ax, axis=1)[:, None]; s.sp = R.uniform(.5, 2.6, K); s.dr = R.normal(0, 1, (K, 2)); s.rj = R.uniform(.7, 1.35, K); s.dj = R.uniform(0, .10, K)
        s.jit = R.normal(0, .05, N); s.j2 = R.uniform(0, 1, N); s.grow = R.uniform(.55, .95, N)
        s.R0 = np.zeros((N, 3, 3)); c, q = np.cos(s.a), np.sin(s.a); s.R0[:, 0, 0] = c; s.R0[:, 0, 1] = -q; s.R0[:, 1, 0] = q; s.R0[:, 1, 1] = c; s.R0[:, 2, 2] = 1
        # 钢架：四角柱子加横梁，按楼高拉伸
        P = [tf(xf((x, y, .5), (.05, .05, 1)), box()) for x in (-.46, .46) for y in (-.46, .46)]
        for z in (.2, .4, .6, .8, .98): P += [tf(xf((0, y, z), (.95, .035, .02)), box()) for y in (-.46, .46)]+[tf(xf((x, 0, z), (.035, .95, .02)), box()) for x in (-.46, .46)]
        s.fr = S.mesh(*merge(P))
        # 碎屑
        M = s.M = 9000; s.mb = R.integers(0, N, M); s.mo_ = R.uniform(-1, 1, (M, 3)); s.ms = R.uniform(.6, 2.6, M)[:, None]*np.c_[np.ones(M), R.uniform(.3, 1.2, M), R.uniform(.1, .4, M)]; q = R.normal(size=(M, 3)); s.max_ = q/np.linalg.norm(q, axis=1)[:, None]; s.mv = R.uniform(.5, 1.7, M); s.mt = R.uniform(0, .5, M)
        # 刻度、环路线、大道线
        X = []; A = []; big = []
        def 加(rr, an, lr, la, z=.5, g=0): X.append(np.c_[rz(an)*[lr, la, z], [rr*np.cos(an), rr*np.sin(an), z/2]]); A.append(an % TAU); big.append(g)
        for i in range(60): g = i % 5 == 0; 加(668 if g else 677, i*TAU/60, 48 if g else 28, 17 if g else 4.5, 2.5 if g else 1.5, 1)
        for rr, wd in ((697, 3.), (640, 1.6), (74+5*20.5, 1.3), (74+12*20.5, 1.3), (74+19*20.5, 1.3), (74+26*20.5, 1.3), (62, 2.)):
            n = int(max(48, rr/2.4)); [加(rr, (i+.5)*TAU/n, wd, TAU*rr/n*1.02, .4) for i in range(n)]
        for i in range(12):
            for rr in np.arange(80, 636, 14): 加(rr, i*TAU/12, 8, 1.1, .4)
        s.lx, s.la, s.lg = np.array(X), np.array(A), np.array(big)
        s.half = S.mesh(*扇(0, np.pi, RR), crease=None)
        a_, b_ = 刃(); s.nd = S.mesh(*a_, crease=20); s.web = S.mesh(*b_, crease=20); s.hub = S.mesh(*cache('hub4b', lambda: gear(1, 36, .30, .72, 6, .30)), crease=30); s.cy = S.mesh(*cyl(48), crease=30)
        # 星轨
        P = []
        for i in range(330): rr = 760+2300*R.uniform(0, 1)**.8; a0 = R.uniform(0, TAU); P.append(弧(rr, a0, a0+R.uniform(.12, 1.1), R.uniform(.7, 3.4)*(rr/1100)))
        s.star = S.mesh(*merge(P), crease=None)
        P = []
        for i in range(260): rr = 150+3600*R.uniform(0, 1)**.8; a0 = R.uniform(0, TAU); P.append(弧(rr, a0, a0+R.uniform(.12, .9), R.uniform(1., 3.2)))
        s.star2 = S.mesh(*merge(P), crease=None)
        q = s.nr = 2600; s.rp = R.uniform(0, 1, (q, 3)); s.rl = R.uniform(.25, 1, q); s.rv = R.uniform(.8, 1.3, q)
        S.mat('b日', FACADE, tones=(.0, .15, .30, .95), ths=(.07, .16, .32), ex={10: 3.6, 11: 4.6, 12: .55, 13: .5, 14: .045, 15: .9, 16: .12, 17: 3})
        S.mat('b夜', FACADE, tones=(.0, .055, .13, .24), ths=(.02, .30, .45), ex={10: 3.6, 11: 4.6, 12: .52, 13: .50, 14: .17, 15: .95, 16: .0, 17: 3})
        S.mat('架日', tones=(0, 0, .2, .9), ths=(.05, .3, .6)); S.mat('架夜', tones=(.0, .22, .55, .85), ths=(.02, .15, .4))
        S.mat('地日', tones=(.0, .93, .93, .93), ths=(.01, .02, .03)); S.mat('地夜', tones=(0, .055, .055, .055), ths=(.01, .02, .03))
        S.mat('线日', tones=(0, .0, .0, .0)); S.mat('线夜', EMIT, tones=(0, 0, 0, .42)); S.mat('刻夜', EMIT, tones=(0, 0, 0, .95)); S.mat('星', EMIT, tones=(0, 0, 0, .55)); S.mat('雨', INVERT, ex={4: .8, 5: .8, 6: .30}); S.mat('芯', tones=(0, 0, .0, .03)); S.mat('针', REDK, red=1)
        s.末 = None
    # ---------- 楼怎么拆：bs 是每栋楼被扫到的拍子 ----------
    def 城(s, b, bs, day, cam, quick=1., 让=None):
        S = s.S; bi = s.bi; t = (b-bs[bi]-.045*s.top*quick-s.dj)/quick
        t = np.maximum(t, 0); up = (34*t+118*t**2.1)*s.rj; ang = s.sp*t*1.05
        sc = 1-ease((t-.75)/.95); spread = 7*t**1.2
        C = np.c_[s.x[bi]+s.dr[:, 0]*spread, s.y[bi]+s.dr[:, 1]*spread, (s.k+.5)*s.fh[bi]+up]
        dist = np.linalg.norm(C-cam, axis=1); sc = sc*ease((dist-30)/34)
        if 让 is not None:  # 红墙脊背上方让开，别把它挡住
            lx = C[:, 0]*np.cos(让)+C[:, 1]*np.sin(让); ly = -C[:, 0]*np.sin(让)+C[:, 1]*np.cos(让); g = np.maximum(ease((np.abs(ly+6)-20)/16), ease((58-C[:, 2])/14)*ease((ly-11)/8)); sc = np.where(lx > 40, sc*g, sc)
            kx = cam[0]*np.cos(让)+cam[1]*np.sin(让); ky = -cam[0]*np.sin(让)+cam[1]*np.cos(让); near = (ly > ky+4) & (ly < -4); m_ = -ky/np.where(near, ly-ky, 1.)     # 视线穿过碎块落在红墙上的位置：正好压住红墙的收掉
            zz = cam[2]+(C[:, 2]-cam[2])*m_; xx = kx+(lx-kx)*m_; out = np.maximum(np.maximum(24-zz, zz-86)/26, np.maximum(-60-xx, xx-690)/40); sc = np.where(near, sc*ease(out), sc)
        c, q = np.cos(ang), np.sin(ang); u = s.ax; o = 1-c; Q = np.empty((s.K, 3, 3))
        for i in range(3):
            for j in range(3): Q[:, i, j] = u[:, i]*u[:, j]*o+(c if i == j else 0)
        Q[:, 0, 1] -= u[:, 2]*q; Q[:, 1, 0] += u[:, 2]*q; Q[:, 0, 2] += u[:, 1]*q; Q[:, 2, 0] -= u[:, 1]*q; Q[:, 1, 2] -= u[:, 0]*q; Q[:, 2, 1] += u[:, 0]*q
        Q = Q@s.R0[bi]; sc = np.maximum(sc, 1e-3); C[sc < .02, 2] = -3000
        tb = cl(t*6); X = np.empty((s.K, 3, 4)); X[:, :, 0] = Q[:, :, 0]*(s.w[bi]*sc)[:, None]; X[:, :, 1] = Q[:, :, 1]*(s.d[bi]*sc)[:, None]; X[:, :, 2] = Q[:, :, 2]*(s.fh[bi]*sc*(1-.22*tb))[:, None]; X[:, :, 3] = C
        m = S.mname; dm = np.where(day[bi], m['b日'], m['b夜']); S.inst(s.bx, X, dm, lmask=2)
        # 钢架：楼层走光后还站一会，再缩回地里
        tt = (b-bs-.045*s.nf*quick)/quick; hh = s.h*(1-ease((tt-s.grow*.35)/.6))*ease((np.hypot(s.x-cam[0], s.y-cam[1])-34)/36)
        if 让 is not None: lx = s.x*np.cos(让)+s.y*np.sin(让); ly = -s.x*np.sin(让)+s.y*np.cos(让); hh = np.where(lx > 0, hh*ease((np.abs(ly)-19)/14), hh)
        if 让 is not None:  # 架子也别挡住红墙
            ky = -cam[0]*np.sin(让)+cam[1]*np.cos(让); near = (ly > ky+4) & (ly < -4); hh = np.where(near, np.minimum(hh, np.maximum(0, cam[2]+(30-cam[2])*np.where(near, ly-ky, 1)/-ky)), hh)
        v = np.nonzero((b > bs) & (hh > .5) & (np.hypot(s.x-cam[0], s.y-cam[1]) > 24))[0]
        if len(v):
            Y = np.empty((len(v), 3, 4)); Y[:, :, 0] = s.R0[v][:, :, 0]*s.w[v][:, None]; Y[:, :, 1] = s.R0[v][:, :, 1]*s.d[v][:, None]; Y[:, :, 2] = 0; Y[:, 2, 2] = hh[v]; Y[:, :, 3] = np.c_[s.x[v], s.y[v], 0*v]
            S.inst(s.fr, Y, np.where(day[v], m['架日'], m['架夜']), lmask=2)
        # 碎屑
        e = s.mb; t = (b-bs[e]-s.mt*.6)/quick; v = np.nonzero((t > 0) & (t < 1.9))[0]
        if len(v):
            e = e[v]; t = t[v]; p = np.c_[s.x[e]+s.mo_[v, 0]*(9+22*t), s.y[e]+s.mo_[v, 1]*(9+22*t), (s.mo_[v, 2]*.5+.5)*s.h[e]+(30*t+90*t*t)*s.mv[v]]; di = np.linalg.norm(p-cam, axis=1)
            k = (ease((1.9-t)/.5)*np.minimum(1, di/60))[:, None]; aa = t*6*s.mv[v]; u = s.max_[v]; x = np.cross(u, np.c_[-u[:, 1], u[:, 2], u[:, 0]]); x /= np.linalg.norm(x, axis=1)[:, None]; y = np.cross(u, x); x, y = x*np.cos(aa)[:, None]+y*np.sin(aa)[:, None], y*np.cos(aa)[:, None]-x*np.sin(aa)[:, None]
            z = s.ms[v]*k*1.1; Y = np.stack([x*z[:, :1], y*z[:, 1:2], u*z[:, 2:], p], 2); S.inst(s.bx, Y, np.where(day[e], m['架日'], m['架夜']), lmask=2)
    def 钟面(s, th0, day):  # th0：白天半圆的起角
        S = s.S; m = S.mname; S.inst(s.half, np.c_[rz(th0), A3(0, 0, 0)], '地日', lmask=2, vis=1); S.inst(s.half, np.c_[rz(th0+np.pi), A3(0, 0, 0)], '地夜', lmask=2, vis=1)
        q = day(s.la); S.inst(s.bx, s.lx, np.where(q, m['线日'], np.where(s.lg == 1, m['刻夜'], m['线夜'])), lmask=0, vis=1)
    def 指针(s, th, k, 宽=1., 高=0.):
        S = s.S; S.mat('针', REDK, red=1, ex={10: k[0], 11: k[1], 12: k[2], 13: .0, 14: 0, 15: 0}); X = np.c_[rz(th)*[1, 宽, 1], A3(0, 0, 高)]; S.inst(s.nd, X, '针', lmask=0); S.inst(s.web, X, '芯', lmask=0)
        S.inst(s.cy, xf((0, 0, 高), (64, 64, 92)), '针', lmask=0); 高 > 1 and S.inst(s.cy, xf((0, 0, 0), (40, 40, 高+4)), '架夜', lmask=2); S.inst(s.hub, xf((0, 0, 10), (56, 56, 56), rz(th)), '架夜', lmask=2)
    def 雨(s, b, cam, look, box_, sz, v=95., 几=2600):
        S = s.S; c = np.array(cam)+norm(np.array(look, float)-cam)*box_[1]*.42; bb = np.array([box_[0], box_[0], box_[2]]); p = s.rp*bb+np.c_[0*s.rv, 0*s.rv, s.rv*v*(b-A14)*1.0]; p = c+((p-c)/bb % 1-.5)*bb
        di = np.linalg.norm(p-cam, axis=1); X = np.zeros((s.nr, 3, 4)); X[:, 0, 0] = X[:, 1, 1] = sz*np.minimum(1, di/30)*(1+di/150); X[:, 2, 2] = sz*70*s.rl*(1+di/200); X[:, :, 3] = p; o = (di > 6) & (np.arange(s.nr) < 几); S.inst(s.oc, X[o], '雨', lift=np.sqrt(s.rl[o]), lmask=0, vis=4)
    # ---------- 三个段落 ----------
    def 画(s, f, w=1920, h=1080, s0=4, s1=12):
        b = float(拍于(f))+1e-6
        if b >= A194-.02 and b >= A18: return np.zeros((h, w, 3), np.uint8)
        if b >= A193-.02 and b >= A18: return s.收(f, b, w, h, s0, s1)
        S = s.S; S.clear(); S.lights = []; P = S.par; P.nvol = 0; P.fog[:] = [0]*6; P.disc[:] = [0]*8; P.sky[:] = [0, 0, 0, 3]
        if b < A18-.5: x = b-A14; th = float(角14(b)); s.远(b, x, th)
        else: s.全(b, b-A18, float(角18(b)))
        o, cv = S.render(w, h, s0, s1, frame=f, verbose=False); return grade(o, bloom=.05, grain=.02, vig=.3, seed=f)
    def 远(s, b, x, th):
        S = s.S; day = lambda a: ((th-a) % TAU) < np.pi
        g = np.linspace(A14-6, A14+5, 4000); gg = np.where(g < A14, D(20)+(g-A14)*D(17), 角14(np.maximum(g, A14)))
        bs = np.interp(th-((th-s.a+D(70)) % TAU-D(70)), gg, g, left=-99, right=99)+s.jit     # 指针前面的还没扫到
        rp, lp = lambda q: A3(*(rz(th)@np.array(q, float))), None
        u = x/4; e = ease(u); im = np.exp(-frac(x)*5)*(1 if x >= 0 else 0)
        # 指针坐标系里的机位：从高处俯冲到红墙边，再贴着它往里钻
        cx = np.interp(u, [0, .35, .7, 1], [735, 640, 560, 470]); cy_ = np.interp(u, [0, .35, .7, 1], [-150, -78, -52, -58]); cz = np.interp(u, [0, .3, .6, 1], [255, 128, 92, 128])
        k = np.array([.25, .5, .25]); sm = lambda xs, ys: sum(np.interp(np.clip(u+o, 0, 1), xs, ys) for o in np.linspace(-.12, .12, 9))/9
        cx, cy_, cz = sm([0, .35, .7, 1], [735, 640, 570, 480]), sm([0, .35, .7, 1], [-135, -62, -30, -34]), sm([0, .3, .62, 1], [255, 135, 98, 116])
        cam = rp((cx, cy_, cz)); look = rp((cx-300, cy_*.2-40-14*im, sm([0, .5, 1], [6, 38, 58]))); s.城(b, bs, day(s.a), cam, .82, th); s.钟面(th-np.pi, day)
        s.指针(th, norm(rz(th)@A3(.45, -.62, .64)))
        S.inst(s.star2, np.c_[rz(-x*.35), A3(0, 0, 900)], '星', lmask=0, vis=1)
        sd = norm(rz(th+D(-14))@A3(-1, 0, 0)*.93+A3(0, 0, .36)); sd = norm(rz(th)@A3(-.93, -.27-.04*x, .30)); S.light('dir', dir=-sd, I=1.3, mask=2, rng=3000); S.light('dir', dir=rz(th)@A3(-.75, .35, -.12), I=.155, mask=2, rng=60)
        S.par.disc[0:3] = sd; S.par.disc[3:8] = [np.cos(D(10.5)), 1, np.cos(D(14)), .12, np.cos(D(19))]
        s.雨(b, cam, look, (230, 230, 170), .05); S.camera(cam, look, 58-5*e+3*im, roll=-9*np.sin(np.pi*min(1, u*1.15))-2.5*im)
    def 全(s, b, x, th):
        S = s.S; dn = float(昼18(b)); day = lambda a: ((dn-a) % TAU) < np.pi
        # 潮水从外圈往圆心退，被指针转过去的那一刻起拆
        t0 = .75+4.1*np.maximum(0, 1-s.r/640)**.72+s.jit*2; q = 角18(A18+t0); dl = ((s.a-q) % TAU)/TAU; rate = np.interp(t0, _t, _v); bs = A18+np.minimum(t0+np.minimum(dl/rate, 1.6)*.55, 5.15)
        u = cl(x/6.); e = .62*u+.38*u**2.2; z = np.exp(np.interp(e, [0, 1], [np.log(285), np.log(1330)])); az = D(-112)+D(46)*e
        ra = 430+(800-430)*ease(u*1.15); cam = A3(ra*np.cos(az), ra*np.sin(az), z); im = np.exp(-frac(x)*5)
        look = A3(0, 0, 70*(1-ease(u*1.4)))-A3(np.cos(az), np.sin(az), 0)*90*ease(u); s.城(b, bs, day(s.a), cam, .80); s.钟面(dn-np.pi, day)
        s.指针(th, norm(A3(np.cos(az)*.45+.3*np.cos(th+1), np.sin(az)*.45+.3*np.sin(th+1), .7)), 1+.9*e, 78+37*ease((u-.05)/.45))
        S.inst(s.star, np.c_[rz(-x*.55), A3(0, 0, -260)], '星', lmask=0, vis=1); S.inst(s.star2, np.c_[rz(-x*.45), A3(0, 0, 1700)], '星', lmask=0, vis=1)
        sa = dn-D(90)+D(180)-x*D(40); sd = norm(A3(np.cos(sa), np.sin(sa), .46)); S.light('dir', dir=-sd, I=1.3, mask=2, rng=3000)
        k = z/150; s.雨(b, cam, look, (230*k**.8, 260*k**.9, 190*k**.8), .05*k**.55, 95*k**.5, 1100)
        S.camera(cam, look, 58-3*im, roll=10*np.sin(u*np.pi)*(1-u)+1.5*im)
    def 收(s, f, b, w, h, s0, s1):
        if s.末 is None: s.末 = 末景()
        return s.末.画(f, b, w, h, s0, s1)

class 末景:
    """收干净：空的钟面，一个人，一根红指针，影子拖得很长"""
    def __init__(s):
        s.S = S = Scene(1); s.bx = S.mesh(*box()); s.H = H = Hero(S, ink=(-.6, .3, .5)); z = A3(0, 0, 0)
        pose = lambda t: walk_pose(.02, step=.42); warm(H, pose, 0, 1.6, (-2.2, -1.2, .5), (1.2, 1.0, .8), swind=(-1.2, -.8, .2), sgust=(.6, .6, .4), puff=.6); H.build(2); s.y = H.P.pp[1]
        S.mat('地', tones=(.0, .93, .93, .93), ths=(.01, .02, .03)); S.mat('刻', EMIT, tones=(0, 0, 0, .9)); S.mat('刻黑', tones=(0, 0, 0, 0)); S.mat('针2', REDK, red=1, ex={10: 0, 11: 0, 12: 1, 13: .3, 14: 0, 15: 0})
        
        o = np.array([(-13, .0), (-12, 1.0), (-4, .75), (0, 1.35), (14, 1.0), (52, .5), (64, .0)]); m = len(o); V = np.concatenate([np.c_[o[:, 1]*g, o[:, 0], np.full(m, z)] for z in (0, .9) for g in (-1, 1)]+[np.c_[0*o[:, 1], o[:, 0], .9+.35*o[:, 1]]]); i = np.arange(m-1); q = lambda a, b: np.concatenate([np.stack([a*m+i, b*m+i, b*m+i+1], 1), np.stack([a*m+i, b*m+i+1, a*m+i+1], 1)])
        T = np.concatenate([q(1, 0), q(0, 2), q(2, 4), q(4, 3), q(3, 1)]); s.nd = S.mesh(V, T[:, ::-1] if np.cross(V[T[-1, 1]]-V[T[-1, 0]], V[T[-1, 2]]-V[T[-1, 0]])[0] < 0 else T, crease=20); s.cy = S.mesh(*cyl(48), crease=30); X = []
        for i in range(60):
            a = i*TAU/60; g = i % 5 == 0; rr = 66 if g else 69; X.append(np.c_[rz(a)*[13 if g else 6, 3.2 if g else .8, .06], [rr*np.cos(a), rr*np.sin(a), .03]])
        for rr, wd in ((75, .7), (56, .25), (24, .18)):
            for i in range(240): a = i*TAU/240; X.append(np.c_[rz(a)*[wd, TAU*rr/240*1.03, .05], [rr*np.cos(a), rr*np.sin(a), .025]])
        s.X = np.array(X)
    def 画(s, f, b, w, h, s0, s1):
        S = s.S; S.clear(); S.lights = []; x = b-A193; m = A3(4.6, -6.5, 0)
        s.H.put(np.c_[rz(D(28))*1.0, m-rz(D(28))@A3(0, s.y, 0)], layer=0)
        S.inst(s.bx, xf((0, 0, -.5), (400, 400, 1)), '地', lmask=2, vis=1); S.inst(s.bx, s.X, '刻', lmask=0, vis=1)
        S.inst(s.nd, np.c_[rz(D(-38)), A3(0, 0, 2.4)], '针2', lmask=0)
        ld = norm(A3(-.80, -.60, -.185)); S.light('spot', pos=m-ld*170, dir=ld, cone=2.5, I=1.5, mask=2)
        S.light('dir', dir=ld, I=1.35, mask=1, rng=60); S.light('dir', dir=(.6, .7, -.4), I=1.2, rim=.5, mask=33, rng=4, occ=16)
        P = S.par; P.sky[:] = [0, 0, 0, 3]; e = 1-np.exp(-x*3); S.camera(A3(-5, -24, 10.8)*(1.0+.07*e), (1.2, 1.5, 0), 46, roll=0)
        o, _ = S.render(w, h, s0, s1, frame=f, verbose=False); return grade(o, bloom=.04, grain=.02, vig=.35, seed=f)
