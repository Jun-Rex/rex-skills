"""第三场 钟里面：9.1 到 13.1。四个机位，每小节一个。只由帧号决定画面。"""
from shared import *
from gears import *
from street import octa

范围 = (帧(B(9, 1)), 帧(B(13, 1)))
切 = [帧(B(k, 1)) for k in (9, 10, 11, 12, 13)]
D = np.radians
抓 = B(12, 3); 静 = B(12, 4); 收步 = B(12, 2)
步9, 步 = .80, .84
秒拍 = lambda b: 秒(b)
b0_12 = B(12, 1)


def 架(R, p): return np.c_[R, np.asarray(p, float)]
def 乘(M, X):  # 刚体 (3,4) 乘 (N,3,4)
    X = np.asarray(X, float); X = X.reshape(-1, 3, 4); o = np.zeros_like(X)
    o[:, :, :3] = np.einsum('ij,njk->nik', M[:, :3], X[:, :, :3]); o[:, :, 3] = X[:, :, 3] @ M[:, :3].T + M[:, 3]; return o


# ---------------------------------------------------------------- 走到尽头，抓住
_左落 = 秒(收步)                      # 12.2 左脚落地，之后两只脚都钉死
_y0 = 步 * 收步
_杆高 = 1.25
_盆终 = .24                           # 骨盆最后停在落脚那一刻往前这么多
_杆y = _y0 + _盆终 + .70              # 他面前那根横杆的 y（他自己的坐标）


def _手架(s, fd, bk):
    z = -fd
    return np.stack([bk, A3(-1, 0, 0), z], 1) if s > 0 else np.stack([-bk, A3(1, 0, 0), z], 1)


def 抓姿(t):
    b = t / 拍秒; look = D(-4)
    if b <= 收步 + 1e-6: return 走(t, look, 步)
    W0 = 走(_左落, look, 步); x = b - 收步
    # 左脚照走路放平，右脚钉在原地，脚跟抬着
    WL = 走(min(t, _左落 + .5 * 拍秒), look, 步)
    ank = [W0.ank[0], WL.ank[1]]; Rf = [W0.Rf[0], WL.Rf[1]]; toe = [W0.toe[0], WL.toe[1]]
    u = ease(x / 1.0); hit = max(0., b - 抓); q = max(0., b - 静)
    击 = np.exp(-6 * hit) * np.sin(13 * hit) * (hit > 0)
    吸 = ease5(q / .5) * (1 - .55 * ease((q - .55) / .45)); 坐 = ease5((q - .5) / .5)
    P = Pose(); y = _盆终 * (1 - np.exp(-步 * x / _盆终))
    z = lerp(W0.pp[2], .845, u) + .012 * 吸 - .062 * 坐 - .012 * 击
    pp = A3(lerp(W0.pp[0], .0, u), _y0 + y + .030 * 击 - .085 * 坐, z)
    混 = lambda A, C: norm_rot(A * (1 - u) + C * u)
    Rp = 混(W0.Rp, euler(D(-8), D(13) + D(7) * 坐, D(2)))
    Rc = 混(W0.Rc, euler(D(4), D(22) + D(4) * 击 - D(8) * 吸 + D(7) * 坐, D(-2)))
    Rh = 混(W0.Rh, euler(D(-5), D(12) - D(7) * 吸 + D(8) * 坐, D(2)))
    sh = .004 + .022 * u + .022 * 吸; P.shrug = (sh, sh)
    # 手：先往后蓄一下，再甩上去，整拍那一刻砸在杆上
    g = np.clip((b - (抓 - .62)) / .62, 0, 1); g = g ** 2.2
    bar = A3(0, _杆y, _杆高); fd = norm((0, .90, .30)); bk = norm((0, -.30, .90)); arms = []
    for k, s in enumerate((1, -1)):
        w0 = W0.wri[k] + A3(0, y, 0); w0 = w0 + A3(0, -.10, .02) * np.sin(np.pi * np.clip(x / .75, 0, 1)) * (1 - g)
        W1 = bar + A3(s * .23, 0, 0) - fd * .092 + bk * .036
        W = w0 * (1 - g) + W1 * g + A3(s * .05, .04, .16) * np.sin(np.pi * g) * .8
        m = W0.elb[k] - (W0.sho[k] + W0.wri[k]) / 2; p0 = m / (np.linalg.norm(m) + 1e-9) if np.linalg.norm(m) > .01 else A3(s * .3, -1, 0)
        pole = p0 * (1 - g) + A3(s * .75, -.25, -.65) * g
        arms.append(('ik', W, pole, norm_rot(W0.Rhand[k] * (1 - g) + _手架(s, fd, bk) * g)))
    assemble(P, Rp, pp, Rc, Rh, ank, Rf, toe, arms, knee_out=(.07, .14)); P.t = t; return P


# ---------------------------------------------------------------- 风
def 风走(t): return dict(wind=(-2.4, -3.6, 1.6), gust=(2.4, 2., 2.6), swind=(-1.2, -2.4, .9), sgust=(1.5, 1.5, 1.2), puff=2.5)
def 风10(t): return dict(wind=(1.6, -4.4, 1.5), gust=(2.2, 2., 2.8), swind=(.8, -2.6, .9), sgust=(1.5, 1.5, 1.3), puff=3.)
def 风12(t):
    b = t / 拍秒; k = 1 - .93 * ease((b - 静 + .05) / .35)
    j = 1 + .7 * np.exp(-5 * max(0., b - 抓)) * (b > 抓)
    v = lambda *a: tuple(np.array(a) * k * j)
    return dict(wind=v(-3.4, -3.2, 1.7), gust=v(2.2, 2., 2.8), swind=v(-1.4, -2.4, 1.), sgust=v(1.6, 1.6, 1.4), puff=3. * k)


class 镜:
    def __init__(s, 线程=1):
        S = s.S = Scene(线程); R = np.random.default_rng(2)
        a, z = 切[0], 切[4]; ink = (-.3, -.75, .55); s.ink = ink
        s.演 = [演员(S, 's3a', lambda t: 走(t, 0., 步9), 切[0], 切[1], 风走, ink=ink),
               演员(S, 's3b', lambda t: 走(t, D(3), 步), 切[1], 切[2], 风10, ink=ink),
               演员(S, 's3c', lambda t: 走(t, 0., 步), 切[2], 切[3], 风走, ink=ink),
               演员(S, 's3d', 抓姿, 切[3], 切[4], 风12, ink=ink)]
        H = s.演[3].H; s.松手 = list(H.hand); g = S.mesh(*cache('hand_grip', lambda: hand_static('grip')), crease=50); s.抓手 = [g, g]
        # 材质
        S.mat('iron', tones=(.0, .045, .17, .93), ths=(.02, .20, .52)); S.mat('iron2', tones=(.0, .04, .10, .40), ths=(.02, .25, .6)); S.mat('fore', tones=(0, 0, .06, .97), ths=(.05, .35, .62))
        S.mat('ink', tones=(0, 0, 0, .0)); S.mat('rain', INVERT, ex={4: .7, 5: .8, 6: .30}); S.mat('face', tones=(0, .05, .30, .97), ths=(.02, .15, .45)); S.mat('face2', tones=(0, .012, .05, .20), ths=(.02, .15, .45))
        s.红('needle', (-.55, -.45, .7), 60); s.红('bar', (.5, -.75, .45), 0); s.红('beam', (.5, -.75, .45), 12)
        # 齿轮：种类，齿数
        s.齿数 = [44, 28, 72, 18]
        s.kinds = [S.mesh(*cache('gearA', lambda: gear(1, 44, .085, .80, 6)), crease=30), S.mesh(*cache('gearB', lambda: gear(1, 28, .13, .76, 5, .24)), crease=30),
                   S.mesh(*cache('gearC', lambda: gear(1, 72, .06, .86, 8, .14)), crease=30), S.mesh(*cache('gearD', lambda: gear(1, 18, .24, .70, 4, .30)), crease=30)]
        # (种类, 位置, 半径, 轴架, 起始相位, 转向, 材质, 抬灰)
        G = []
        def 主(kd, p, r, ax, ph, d, m, l=0): G.append((kd, A3(*p), r, orient(ax), ph, d, m, l)); return len(G) - 1
        def 咬(i, kd, ang, m, l=0):  # 和第 i 只在同一平面咬合：半径按齿数比，间距、相位都算准
            k0, c0, r0, Q, ph0, d0, *_ = G[i]; n0, n1 = s.齿数[k0], s.齿数[kd]; r1 = r0 * n1 / n0; h = 2.2 * r0 * np.pi / n0 * .62; e = D(ang)
            u = (e - ph0) * n0 / (2 * np.pi); ph1 = e + np.pi - (.5 - u) * 2 * np.pi / n1
            G.append((kd, c0 + Q @ A3(np.cos(e), np.sin(e), 0) * (r0 + r1 - h * .90), r1, Q, ph1, -d0, m, l)); return len(G) - 1
        大 = 主(0, (74, 205, 46), 92, (-.25, -1, .10), .05, 1, 'iron')
        咬(大, 1, 148, 'iron'); 咬(大, 3, 24, 'iron'); 咬(大, 1, -52, 'iron')
        后 = 主(2, (-60, 340, 10), 150, (.05, -1, .02), 0, -1, 'iron2', .10)
        s.前景号 = [主(3, (44, 44, -31), 27, (-.75, -.75, .35), .2, -1, 'fore')]
        主(1, (-46, 70, -44), 36, (.35, -.35, 1), 0, 1, 'iron'); 主(0, (20, 150, -92), 78, (.1, -.25, 1), .1, -1, 'iron'); 主(2, (-20, 210, -190), 170, (0, -.1, 1), 0, 1, 'iron2', .05)
        s.前景号.append(主(3, (-52, 62, 46), 24, (.8, -.55, .1), .15, 1, 'fore')); 主(0, (-150, 230, -20), 80, (.6, -.8, .1), .1, 1, 'iron2')
        s.G = G
        # 静止的架子、横梁、轴、链条
        gi = S.mesh(*cache('girder', lambda: girder(400, 9.)), crease=30); gs = S.mesh(*cache('girder2', lambda: girder(260, 3.2)), crease=30); s.bx = S.mesh(*box()); cy = S.mesh(*cyl(24), crease=30); s.cy = cy
        s.静 = [(gi, xf((x, yy, -250), (1, 1, 1.6)), m) for x, yy, m in ((-118, 175, 'iron'), (118, 185, 'iron'), (28, 300, 'iron2'), (-60, 320, 'iron2'), (-20, 160, 'iron2'))]
        s.静 += [(gs, np.c_[orient(b), A3(*a)], m) for a, b, m in (((-130, 165, 28), (1, .1, .0), 'iron'), ((-140, 215, 118), (1, -.1, .03), 'iron'), ((-60, 130, -60), (1, .35, .06), 'iron'))]
        s.静 += [(cy, np.c_[orient(ax) * [2 * r, 2 * r, L], A3(*p)], 'iron') for p, ax, r, L in (((74, 215, 46), (0, 1, 0), 7, 160), ((-46, 70, -160), (0, 0, 1), 5, 120), ((20, 150, -260), (0, 0, 1), 10, 180))]
        s.gi, s.gs = gi, gs
        lk = S.mesh(*merge([tube([(.5 * np.cos(a), 0, .85 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 14, endpoint=False)], .13, 6, True)]), crease=60); C = []
        for x, yy, z0, z1, k in ((-22, 66, 70, -150, 1.6), (31, 95, 90, -150, 2.2), (-66, 120, 120, -200, 2.4), (52, 130, 120, -60, 2.0), (12, 58, 60, 34, 1.3)):
            for i, z in enumerate(np.arange(z1, z0, 1.42 * k)): C.append(xf((x, yy, z), (k, k, k), rz(np.pi / 2 * (i % 2))))
        s.lk = lk; s.链 = np.array(C); s.静.append((lk, s.链, 'iron'))
        # 悬着的水珠，慢慢往上走
        n = 1500; s.珠 = np.c_[R.uniform(-60, 60, n), R.uniform(12, 140, n), R.uniform(0, 1, n)]; s.珠r = R.uniform(.02, .07, n) * (1 + s.珠[:, 1] / 60); s.珠亮 = np.sqrt(R.uniform(.2, 1, n)); s.珠v = R.uniform(.6, 1.6, n); s.oc = S.mesh(*octa())
        n = 900; s.近珠 = np.c_[R.uniform(-9, 9, n), R.uniform(-9, 9, n), R.uniform(0, 1, n)]; s.近珠r = R.uniform(.004, .013, n); s.近珠亮 = np.sqrt(R.uniform(.2, 1, n)); s.近珠v = R.uniform(.5, 1.4, n)
        # 指针
        s.nd = S.mesh(*needle(196, 7.5, 3.2, 120), crease=None)
        s._走道(); s._钟面(); s._横梁()

    def 红(s, 名, 光, 影, 挡=0, 阈=.05):
        k = norm(光); s.S.mat(名, REDK, red=1, ex={10: k[0], 11: k[1], 12: k[2], 13: 阈, 14: 0, 15: 影, 16: 挡})

    def _走道(s):  # 近看用的指针：中间镂空露黑，两侧挂红桁架
        W = lambda y: np.interp(y, [-120, 0, 23.5, 156.8, 182, 196], [7.875, 7.5, 7.125, 4.65, 3., .05]); K = []; T = []; ys = np.arange(-117, 160, 7.5)
        for y in ys: q = W(y + 3.7); K.append(xf((0, y + 3.75, -1.30), (q * .42, 6.6, .12)))
        s.黑板 = np.array(K); st = 2.4
        for sx in (1, -1):
            for i, y in enumerate(np.arange(-40, 150, st)):
                x = sx * (W(y + st / 2) / 2 + .10); a = np.arctan2(1.9, st)
                T += [xf((x, y + st / 2, -.10), (.22, st * 1.02, .26)), xf((x, y + st / 2, -2.15), (.22, st * 1.02, .20)), xf((x, y, -1.1), (.16, .16, 2.0)), xf((x, y + st / 2, -1.12), (.13, np.hypot(st, 1.9), .20), rx(a if i % 2 else -a))]
        s.侧架 = np.array(T); s.侧黑 = np.array([xf((sx * (W(60) / 2 - .02), 50, -1.0), (.05, 190, 2.1), rz(sx * .0106)) for sx in (1, -1)])
        s.板 = np.array([xf((1.84, y, .0), (1.12, .56, .05)) for y in np.arange(60, 130, .62)])

    def 指针(s, 侧='needle', 面='needle'):
        S = s.S; I = 架(np.eye(3), (0, 0, 0)); S.inst(s.nd, I, 面, lmask=16); S.inst(s.bx, s.黑板, 'ink', lmask=0); S.inst(s.bx, s.侧黑, 'ink', lmask=0); S.inst(s.bx, s.侧架, 侧, lmask=16)

    def _钟面(s):
        S = s.S
        def 环(ro, ri, z=0, h=1., n=240):
            a = np.arange(n) * 2 * np.pi / n; c, q = np.cos(a), np.sin(a); V = np.concatenate([np.c_[r * c, r * q, np.full(n, zz)] for r in (ro, ri) for zz in (z, z - h)]); i = np.arange(n); j = (i + 1) % n; T = []
            for A, B_, C, E in ((0, 1, 3, 2), (2, 3, 1, 0)):
                pass
            f = lambda a, b, c, d: T.extend([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
            f(i, j, 2 * n + j, 2 * n + i); f(i, n + i, n + j, j); f(2 * n + i, 2 * n + j, 3 * n + j, 3 * n + i); f(n + i, 3 * n + i, 3 * n + j, n + j)
            T = np.concatenate(T); return V, T
        P = [环(78, 75.5, 0, 2), 环(74.6, 74.2, 0, 1), 环(63, 62.4, 0, 1), 环(47, 45.6, 0, 2), 环(44.8, 44.5, 0, 1), 环(26, 25.4, 0, 1), 环(12, 9, 0, 3), 环(100, 97, -4, 3), 环(96, 95.4, -4, 1)]
        for i in range(60):
            a = 2 * np.pi * i / 60; 大 = i % 5 == 0; r0, r1, w = (50, 73, 3.0) if 大 else (66, 73, .9)
            P.append(tf(架(rz(a), (0, 0, 0)) , tf(xf(((r0 + r1) / 2, 0, -.5), (r1 - r0, w, 1.)), box())))
            if 大: P.append(tf(架(rz(a), (0, 0, 0)), tf(xf((54, 0, -1.6), (96, 1.2, 1.)), box())))
        for i in range(120): P.append(tf(架(rz(2 * np.pi * (i + .5) / 120), (0, 0, 0)), tf(xf((86.5, 0, -4.5), (16 if i % 2 else 9, .7, 1.)), box())))
        s.fm = S.mesh(*merge(P), crease=20)

    def _横梁(s):  # 横在他面前那根更粗的红指针；原点在横杆正下方的走道面上，沿 x
        I = []; J_ = []; y0 = .13; L0, L1 = 7., -150.; zt, zb, t = 1.66, .60, .22
        def b_(x0, x1, ya, yb, za, zb_, 出=I): 出.append(xf(((x0 + x1) / 2, (ya + yb) / 2, (za + zb_) / 2), (abs(x1 - x0), yb - ya, zb_ - za)))
        b_(L0, L1, y0, y0 + .55, zt - t, zt); b_(L0, L1, y0, y0 + .55, zb, zb + t * .8); b_(L0, L1, y0 + 2.6, y0 + 3.1, zb, zt); b_(L0, L1, y0 + .1, y0 + 3.0, zt - .30, zt - .22)
        st = 1.7; hh = zt - zb - t * 1.8
        for i, x in enumerate(np.arange(L0 - .3, L1, -st)):
            I.append(xf((x, y0 + .16, (zt + zb) / 2), (.13, .30, hh + .1))); I.append(xf((x - st / 2, y0 + .14, (zt + zb) / 2), (np.hypot(st, hh), .20, .085), ry(np.arctan2(hh, st) * (1 if i % 2 else -1)))); b_(x - .10, x + .10, y0 + .2, y0 + 2.8, zt - .24, zt + .06)
            for q in (-.5, .5): I.append(xf((x + q, y0 - .01, zt - t / 2), (.05, .05, .05)))
        for x in np.arange(L0 - .1, -30, -1.15): J_.append(xf((x, .07, _杆高), (.05, .16, .05)))
        s.梁 = np.array(I); s.扣 = np.array(J_); s.杆 = s.S.mesh(*tube([(L0, 0, _杆高), (-60, 0, _杆高)], .030, 10), crease=60)
        s.梁背 = xf(((L0 + L1) / 2, y0 + .52, (zt + zb) / 2), (L0 - L1, .04, zt - zb - .1))

    # ------------------------------------------------ 每帧
    def 转(s, b): return -float(齿格(min(b, 静)))      # 12.4 起全停，反着转

    def 布景(s, M, b, 前景=True, 珠=True, 链=True):
        S = s.S; g = s.转(b)
        for i, (kd, p, r, Q, ph, d, m, l) in enumerate(s.G):
            if not 前景 and i in s.前景号: continue
            S.inst(s.kinds[kd], 乘(M, np.c_[Q @ rz(ph + d * g * 2 * np.pi / s.齿数[kd]) * r, p]), m, lift=l, lmask=2)
        for me, X, m in s.静:
            if me == s.lk and not 链: continue
            S.inst(me, 乘(M, X), m, lmask=2)
        if 珠:
            n = len(s.珠); X = np.zeros((n, 3, 4)); r = s.珠r; X[:, 0, 0] = r; X[:, 1, 1] = r; X[:, 2, 2] = 3 * r; p = s.珠.copy(); p[:, 2] = -50 + (p[:, 2] * 110 + s.珠v * 秒(min(b, 静))) % 110; X[:, :, 3] = p @ M[:, :3].T + M[:, 3]
            S.inst(s.oc, X, 'rain', lift=s.珠亮, lmask=0, vis=4)

    def 近雨(s, c, b, H=9.):
        n = len(s.近珠); X = np.zeros((n, 3, 4)); r = s.近珠r; X[:, 0, 0] = r; X[:, 1, 1] = r; X[:, 2, 2] = 3.5 * r; p = s.近珠.copy(); p[:, 2] = -3 + (p[:, 2] * H + s.近珠v * 秒(min(b, 静))) % H; X[:, :, 3] = p + c
        s.S.inst(s.oc, X, 'rain', lift=s.近珠亮, lmask=0, vis=4)

    def 光柱(s, M, 强=1., 粗=1., 只=None):
        S = s.S; bd = norm((.52, -.22, -.82)); T = lambda p: M[:, :3] @ A3(*p) + M[:, 3]
        for i, ((x, yy, z), cn, vv) in enumerate((((-1, 88, 6), 3.5, .034), ((-52, 120, -20), 2.0, .030), ((34, 120, -24), 1.1, .034), ((86, 170, -10), 1.5, .022))):
            if 只 is not None and i not in 只: continue
            S.light('spot', pos=T(A3(x, yy, z) - bd * 230), dir=M[:, :3] @ bd, cone=cn * 粗, I=2.2 if i == 0 else 1.5, mask=2, vol=vv * 强, ref=260, fall=1.0)
        sp = A3(-215, 0, 185); S.light('spot', pos=T(sp), dir=M[:, :3] @ (A3(84, 205, 40) - sp), cone=14.5, I=1.7, mask=2, vol=.0001)

    def 画(s, f, w=1920, h=1080, s0=4, s1=12):
        S = s.S; b = 拍于(f); S.clear(); S.lights = []; P = S.par; P.nvol = 40; P.p[6] = 2; P.p[1] = 420; P.t = 秒(b); P.sky[:] = [0, 0, 0, 1]; P.fog[:] = [.0030, .012, 120, 0, 0, 0]; P.p[7] = 26; P.p[8] = -4
        k = int(np.clip(np.searchsorted(切, f, side='right') - 1, 0, 3)); vig = .3
        vig = (s.机9, s.机10, s.机11, s.机12)[k](f, b) or vig
        o, cv = S.render(w, h, s0, s1, frame=f, verbose=False); im = grade(o, bloom=.05, grain=.02, vig=vig, seed=f)
        x = f - 切[0]
        if x < 6: a = max(x, 1e-3) / 6; 红 = (im[..., :1].astype(int) - im[..., 1:2] > 80); im = np.where(红, im, np.clip(im * min(1 / a ** 1.5, 4.) + 246 * (1 - a) ** 3.2, 0, 246)).astype(np.uint8) if x else np.full_like(im, 246)
        return im

    # 9：极大全景
    def 机9(s, f, b):
        S = s.S; u = (b - B(9, 1)) / 4; M = np.eye(4)[:3]; hero_mats(S, s.ink); s.红('needle', (-.55, -.45, .7), 60)
        s.布景(M, b); d = norm((.50, .70, .40)); Q = A3(-5, 52, 1.0); r = norm(np.cross(d, [0, 0, 1.])); Rn = np.stack([r, d, np.cross(r, d)], 1); S.inst(s.nd, 架(Rn, Q), 'needle', lmask=16, layer=1)
        E = s.演[0]; Po = E.到(f, 1); fw = norm((d[0], d[1], 0)); Mh = np.stack([A3(fw[1], -fw[0], 0), fw, A3(0, 0, 1)], 1); sc = 1.75
        top = Q + Rn @ A3(-2.75, -3.2 + 步9 * sc * (b - B(9, 1)), .30); E.H.put(架(Mh * sc, top - Mh * sc @ A3(0, Po.pp[1], 0)), lens='lensw')
        s.光柱(M); S.light('dir', dir=(.55, -.45, -.7), I=1.2, mask=1, rng=30); S.light('dir', dir=(-.7, -.5, -.35), I=1.3, rim=.4, mask=1, rng=8)
        v = 1 - (1 - u) ** 1.7; 震_ = 震(b, B(9, 1), .25, 2.2)
        S.camera(A3(-9, -34, -9) * (1 - v) + A3(1.5, 9, 1.5) * v + 震_ * .3, A3(4, 60, 13) * (1 - v) + A3(-.5, 60, 6) * v, 60 * (1 - v) + 50 * v, roll=-7 * (1 - v) + 1.5 * v)

    # 10：贴着指针走
    def 机10(s, f, b):
        S = s.S; x = b - B(10, 1); u = x / 4; ink = (.75, -.25, .5); hero_mats(S, ink); s.红('needle', (.62, -.40, .55), 0); s.红('deck', (-.25, -.45, .80), 30, 16, .2)
        E = s.演[1]; Po = E.到(f); y = 60 + 步 * x; hx = 2.05; O = A3(hx, 60 - 步 * B(10, 1), 0); E.H.put(架(np.eye(3), O), lens='lensw'); hp = A3(hx, y, 0)
        s.指针(面='deck')
        cam = hp + A3(3.5 - .5 * u, -2.3 + 2.3 * u, .30 + .15 * u); 目 = hp + A3(-.55, .75 - .3 * u, 1.18); vd = norm((目 - cam) * [1, 1, 0]); yaw = np.arctan2(-vd[0], vd[1])
        c0 = A3(hx, 61.7, 0); yaw0 = D(56); M = 架(rz(yaw0), c0 + rz(yaw0) @ A3(-10, -58, -2)); s.布景(M, b, 前景=False)
        g = s.转(b); s.近雨(A3(hx, 61.5, 0), b)
        # 从镜头前轰过去的齿：黑，占住画面上沿和右前
        q = orient(A3(-.80, .50, .22)); S.inst(s.kinds[0], np.c_[q @ rz(.1 + g * 2 * np.pi / 44) * 17., A3(hx + 1.0, 64.5, 20.3)], 'fore', lmask=1)
        q = orient(A3(-.95, .15, .1)); S.inst(s.kinds[1], np.c_[q @ rz(.2 - g * 2 * np.pi / 28) * 15., A3(-13, 74, -11.5)], 'fore', lmask=2)
        # 光源前面那只看不见的齿：每拍一格，把打在他身上的光切断一下
        kd = norm((-.72, .30, -.62)); q = orient(kd); c = hp + A3(0, 0, 1.0) - kd * 16; g2 = -(np.floor(b) + ease((b - np.floor(b)) / .62)); S.inst(s.kinds[1], np.c_[q @ rz(.055 + g2 * 2 * np.pi / 28) * 14., c - q @ A3(13.2, 0, 0)], 'fore', lmask=0, vis=2)
        s.光柱(M, .72); S.light('dir', dir=kd, I=1.25, mask=1, rng=30); S.light('dir', dir=(.75, -.45, -.35), I=1.4, rim=.45, mask=1, rng=3, occ=16)
        s_ = 震(b, np.floor(b), .012, 7, int(b)); S.camera(cam + s_, 目 + s_, 47, roll=-13 + 5 * u); return .35

    # 11：正俯视
    def 机11(s, f, b):
        S = s.S; x = b - B(11, 1); u = x / 4; L = norm((.0, .90, .44)); hero_mats(S, (.2, .5, .75)); s.红('needle', L, 40, 16, .02)
        E = s.演[2]; E.到(f); y0 = 44.; hx = 2.1; y = y0 + 步 * x; E.H.put(架(np.eye(3), A3(hx, y0 - 步 * B(11, 1), 0)), lens='lensw'); s.指针()
        X = np.array([xf((2.05, yy, .0), (1.86, .56, .05)) for yy in np.arange(8, 100, .62)]); S.inst(s.bx, X, 'face', lmask=8); S.light('dir', dir=-L, I=1.9, mask=8, rng=40, occ=16)
        g = s.转(b); z = -46.
        S.inst(s.fm, 架(rz(g * D(6)), (0, 0, z)), 'face', lmask=4)
        for kd, p, r, ph, d in ((0, (52, 70, -92), 58, .0, 1), (1, (-46, 34, -84), 40, .2, -1), (2, (0, 20, -150), 150, .1, 1), (3, (-62, 92, -78), 24, .1, 1)): S.inst(s.kinds[kd], np.c_[rz(ph + d * g * 2 * np.pi / s.齿数[kd]) * r, A3(*p)], 'face2', lmask=4)
        for px, py, k, zt in ((-9, 52, .5, -6), (15, 40, .8, -14), (-19, 36, 1., -20)):
            zz = np.arange(-120, zt, 1.42 * k); S.inst(s.lk, np.array([xf((px, py, q), (k,) * 3, rz(np.pi / 2 * (i % 2))) for i, q in enumerate(zz)]), 'iron', lmask=4)
        S.inst(s.gs, np.c_[orient((1, .25, 0)), A3(-130, 18, -22)], 'iron2', lmask=4); s.近雨(A3(hx, y0 + 1.5, 2), b, 12.)
        S.light('dir', dir=(.42, -.30, -.85), I=1.15, mask=4)
        bd = norm((.62, .10, -.78)); S.light('spot', pos=A3(4, 52, -20) - bd * 150, dir=bd, cone=3.4, I=.01, mask=0, vol=.016, ref=200, fall=1.)
        bd = norm((.55, .22, -.8)); S.light('spot', pos=A3(-24, 34, -20) - bd * 150, dir=bd, cone=2.0, I=.01, mask=0, vol=.012, ref=200, fall=1.)
        S.light('dir', dir=-L, I=1.25, mask=1, rng=4, occ=16); S.light('dir', dir=(.8, -.2, -.5), I=1.3, rim=.35, mask=1, rng=3, occ=16); S.par.p[7] = 60; S.par.p[8] = -40
        v = ease(u) * .5 + u * .5; H = 11.0 * (1 - v) + 5.4 * v; a = D(-38) + D(52) * v; c = A3(hx - .5 * (1 - v), y - .95, 0)
        # 正俯视的镜头架：自己给上方向
        cam = S.camera(c + A3(0, -.01 * H, H), c, 50).cam; up = A3(np.sin(a), np.cos(a), 0); fw = A3(0, .0, -1.); r = np.cross(fw, up); ty = np.tan(D(25)); cam.f[:] = fw; cam.r[:] = r * ty * 16 / 9; cam.u[:] = up * ty; return .35

    # 12：抓住
    def 机12(s, f, b):
        S = s.S; x = b - B(12, 1); hero_mats(S, (.55, .25, .55)); H = s.演[3].H; H.hand = s.抓手 if b > 抓 - .16 else s.松手; Po = s.演[3].到(f)
        hx = 1.84; Oy = 100.; O = A3(hx, Oy - _杆y, 0); H.put(架(np.eye(3), O), lens='lensw')
        hit = max(0., b - 抓); 颤 = .012 * np.exp(-7 * hit) * np.sin(30 * hit)
        s.红('needle', (.75, -.60, .10), 0, 0, .3); s.红('deck', (-.55, .50, .55), 30, 16, .2); s.红('beam', (.50, -.75, .45), 8, 8, .10); s.红('bar', (.5, -.75, .45), 0, 0, -.15)
        s.指针(面='deck'); S.inst(s.bx, s.板, 'face', lmask=8, vis=11); S.light('dir', dir=(-.45, .62, -.42), I=1.5, mask=8, rng=40, occ=24); T = 架(np.eye(3), (hx, Oy, 颤)); S.inst(s.bx, 乘(T, s.梁), 'beam', lmask=16, vis=11); S.inst(s.bx, 乘(T, s.扣), 'bar', lmask=16, vis=11); S.inst(s.杆, 架(np.eye(3), (hx, Oy, 0)), 'bar', lmask=16, vis=11); S.inst(s.bx, 乘(T, s.梁背), 'ink', lmask=0)
        yaw = D(97); M = 架(rz(yaw), A3(hx, Oy, 0) + rz(yaw) @ A3(-8, -56, -4)); s.布景(M, b, 前景=False); s.近雨(A3(hx, Oy - 1, 0), b)
        s.光柱(M, .72); S.light('dir', dir=(-.55, .35, -.62), I=1.15, mask=1, rng=3, occ=16); S.light('dir', dir=(.80, .50, -.30), I=1.5, rim=.42, mask=1, rng=3, occ=16); S.light('dir', dir=(-.80, -.25, .05), I=.9, mask=32, rng=1, occ=16)
        a = ease5(x / 2.0); q = max(0., b - 静); c0, l0 = A3(3.5, -.35, .50), A3(-.3, -1.15, 1.08); c1, l1 = A3(2.35, -.12, .80), A3(-.12, -.50, 1.20)
        a2 = a + .10 * max(0., x - 2) ; C_ = c0 + (c1 - c0) * min(a, 1) ; L_ = l0 + (l1 - l0) * min(a, 1); C_ = C_ + (L_ - C_) * (.05 * max(0., x - 2)); 震_ = 震(b, 抓, .05, 5, 3)
        S.camera(A3(hx, Oy, 0) + C_ + 震_, A3(hx, Oy, 0) + L_ + 震_ * .5, 50 - 4 * a - 4 * (1 - np.exp(-7 * hit)), roll=5 - 3 * a + 1.5 * (1 - np.exp(-7 * hit))); return .35
