"""高潮里的两小节人物镜头：13 抓住指针往回推，17 特写到风衣炸开。只由帧号决定。"""
from shared import *
from gears import *
from street import octa
D = np.radians
b13, b17 = B(13), B(17)
范围 = [(帧(B(13)), 帧(B(14))), (帧(B(17)), 帧(B(18)))]
轴 = A3(-172, 3, 0)
CUT = [B(13, 2), B(13, 2.5), B(13, 3), B(17, 2)]     # 机位切换点


# ------------------------------------------------ 动作
def 位(b):
    """指针在他手边沿 +y 走了多远（米）"""
    if b < B(15):
        咔 = .17 * float(snap(b - B(13, 3), 衰=4.2, 振=2.6))
        return 咔 + .50 * float(ease(np.clip((b - B(13, 3.75)) / 1.5, 0, 1)))
    u = max(0., b - B(17, 3.6)); return .17 * float(snap(b - B(17, 3), 衰=4.2, 振=2.6)) * .5 + .62 * min(u, 1.5) ** 1.5


def 推姿(t):
    b = 拍于(t * FPS); 甲 = b < B(15); b0 = b13 if 甲 else b17; Y = 位(b); 步 = B(13, 4) if 甲 else B(17, 4)
    力 = float(ease(np.clip((b - b0 + .25) / .3, 0, 1)))                    # 发力
    抖 = .0045 * 力 * (np.sin(b * 41) + .6 * np.sin(b * 67 + 1)) * (1. if b < 步 - 1 or not 甲 else .6)
    u = float(np.clip((b - 步 + .55) / .55, 0, 1)); s = float(ease(u))      # 后脚迈到前面，整拍落地
    滑 = -.10 * float(ease(np.clip((b - b0 - (.98 if 甲 else .5)) / .22, 0, 1)))
    后 = max(0., b - 步) ; 压 = float(ease(np.clip(后 / .8, 0, 1)))
    P = Pose(); P.shrug = (.035 + .012 * 力, .035 + .012 * 力)
    pp = A3(.0 + 抖 * .5, -.02 + Y * .92 + 抖 - .03 * (1 - 力), .80 - .015 * 力 + .02 * np.sin(np.pi * u))
    头 = (-30 if 甲 else -38) + 抖 * 300
    Rp = euler(D(-8 + 14 * s), D(34 + 3 * 力), D(3 - 6 * s)); Rc = euler(D(6 - 4 * s), D(50 + 2 * 力) + 抖 * 1.5, D(-3)); Rh = euler(D(头), D(4 + 3 * 力 if 甲 else -9 + 3 * 力), D(4 + 抖 * 250))
    # 右脚：先蹬在后面，再迈到前面；左脚原地，身体过去后脚跟抬起来
    角 = lerp(D(-52), 0, float(ease(u * 1.15))) - D(14) * np.sin(np.pi * u) * (1 if u < .6 else .4); Rr = rz(D(-10 + 4 * s)) @ rx(角)
    ar = A3(.10, -.58 + 滑 + (1.24 - 滑) * s, 0) + (Rr @ A3(0, -BALL, ANK)) * 1 + A3(0, BALL * s, .15 * np.sin(np.pi * u) ** .8 if 0 < u < 1 else 0)
    抬 = D(-46) * 压; Rl = rz(D(8)) @ rx(抬); al = A3(-.12, .22, 0) + rz(D(8)) @ (A3(0, BALL, 0) + rx(抬) @ A3(0, -BALL, ANK))
    toe = [D(50) * (1 - s), -抬 * .92]
    bar = A3(0, .90 + Y, 1.24); fd = norm((0, .86, .36)); bk = norm((0, -.36, .86)); arms = []
    for q in (1, -1):
        W = bar + A3(q * .24, 0, 0) - fd * .092 + bk * .036; z = -fd
        R = np.stack([bk, A3(-1, 0, 0), z], 1) if q > 0 else np.stack([-bk, A3(1, 0, 0), z], 1); arms.append(('ik', W, A3(q * .75, -.25, -.65), R))
    assemble(P, Rp, pp, Rc, Rh, [ar, al], [Rr, Rl], toe, arms, knee_out=(.05, .22)); P.t = t; return P


def 风13(t):
    b = 拍于(t * FPS); g = 1 + 1.1 * np.exp(-3 * max(0, b - B(13, 3))) * (b >= B(13, 3)) + .8 * np.exp(-3 * max(0, b - b13)) * (b >= b13)
    return dict(wind=(-.6, -6.5 * g ** .5, 2.6), gust=(2.6, 2.4, 3.6), swind=(-3. * g, -7. * g, 11.), sgust=(1.8, 2., 2.8), puff=3.)


def 风17(t):
    b = 拍于(t * FPS); g = float(ease((b - B(17, 1.5)) / .5)); k = 1 + .5 * np.exp(-2.5 * max(0, b - B(17, 2))) * g
    return dict(wind=(1.2, -9., 3.6), gust=(3., 3., 4.), swind=(-1., -7., 10.), sgust=(1.8, 2., 2.8), puff=3.)


def 转(a):  # 整根指针绕轴心转
    M = np.eye(4); M[:3, :3] = rz(a); M[:3, 3] = 轴 - rz(a) @ 轴; return M


def 乘(M, X): X = np.asarray(X, float).reshape(-1, 3, 4); o = np.einsum('ij,njk->nik', M[:3, :3], X); o[:, :, 3] += M[:3, 3]; return o


def 批(c, s, R=None):
    n = len(c); X = np.zeros((n, 3, 4)); s = np.broadcast_to(np.asarray(s, float), (n, 3))
    X[:, :, :3] = (np.eye(3)[None] if R is None else R) * s[:, None, :]; X[:, :, 3] = c; return X


def 小转(a, b, c):  # 批量 rz rx ry
    n = len(a); o = np.zeros(n); i = np.ones(n); f = lambda *q: np.stack(q, 1).reshape(n, 3, 3)
    return f(np.cos(a), -np.sin(a), o, np.sin(a), np.cos(a), o, o, o, i) @ f(i, o, o, o, np.cos(b), -np.sin(b), o, np.sin(b), np.cos(b)) @ f(np.cos(c), o, np.sin(c), o, i, o, -np.sin(c), o, np.cos(c))


class 城:
    """每层楼一块，拆的进度随拍子走，全是数组"""
    def __init__(s, S):
        S.mat('bld', FACADE, tones=(.0, .05, .16, .93), ths=(.02, .18, .50), ex={10: 2.6, 11: 3.6, 12: .62, 13: .60, 14: .055, 15: .9, 16: .0, 17: 3}); S.mat('slab', tones=(.0, .06, .22, .97), ths=(.02, .16, .42)); S.mat('steel', tones=(0, .04, .2, .9), ths=(.02, .2, .5))
        R = np.random.default_rng(11); T = []; s.S = S
        for i in range(24):
            for j in range(-34, 34):
                x = -104 - i * 15.5 + R.uniform(-1.5, 1.5); y = j * 15.5 + R.uniform(-1.5, 1.5) + 4; az = np.degrees(np.arctan2(y + 1, -x - 3)); far = np.hypot(x, y)
                if -8 < y < 13 or i % 4 == 3 or j % 5 == 2 or R.random() < .10: continue
                w, d = R.uniform(8, 13, 2)
                if -29 < az < 13:
                    if far < 250: continue
                    T.append((x, y, w, d, int(R.integers(4, 13)), .1, 1)); continue
                if -36 < az < -29 and far < 170: continue
                if far < 210 and R.random() < .45: continue
                T.append((x, y, w, d, int(np.clip(R.gamma(3.2, 5.5), 6, .46 * far / 3.6 + 2)), np.clip(1.10 - abs(np.radians(az + 2)) * 1.15 + R.normal(0, .20), .15, 1.15), 1))
        for az, r, w, d, n, p, g in ((-20.5, 104, 13, 12, 30, .84, 1.35), (-27, 150, 15, 13, 34, .66, 1.2), (-9.3, 235, 13, 12, 40, .80, 1.25), (5.0, 128, 11, 11, 26, .84, 1.35), (-14.6, 330, 15, 13, 44, .55, 1.1), (13.5, 175, 15, 13, 34, .75, 1.2)):
            T.append((-3 - r * np.cos(D(az)), -1 + r * np.sin(D(az)), w, d, n, p, g))
        T = np.array(T); s.T = T; n = T[:, 4].astype(int); s.id = np.repeat(np.arange(len(T)), n); s.k = np.concatenate([np.arange(i) for i in n]).astype(float); s.r = R.normal(0, 1, (len(s.k), 5)); s.u = R.random((len(s.k), 2)); s.bx = S.mesh(*box()); s.h = R.integers(1, 5, (len(T), 9))
    def 放(s, 倍, 加, 飞):
        """倍、加：拆的比例；飞：已经往上抽走的量"""
        S = s.S; T = s.T[s.id]; fh = 3.6; p = np.clip(T[:, 5] * 倍 + 加, 0, 1.2); keep = T[:, 4] * np.clip(1 - p, 0, 1); q = np.maximum(s.k - keep + 1, 0); q = np.where(s.k < keep, 0, q); m = np.clip(q, 0, 1)
        z = s.k * fh + (2.4 * q + .16 * q ** 1.9) * T[:, 6] * (1 + 飞) + s.u[:, 0] * 1.2 * m; ok = z < 260
        g = np.minimum(q, 30); dr = .06 * g ** 1.15; ro = 小转(s.r[:, 0] * .018 * g * (1 + 飞), s.r[:, 1] * .011 * g, s.r[:, 2] * .011 * g); c = np.c_[T[:, 0] + s.r[:, 3] * dr, T[:, 1] + s.r[:, 4] * dr, z + fh / 2]
        空 = s.u[:, 1] > .55; hh = np.where(空, 1 - np.clip(q / 1.5, 0, 1), 1 - .17 * m) * .96 * fh; f = ok & (hh > .1)
        S.inst(s.bx, 批(c, np.c_[T[:, 2], T[:, 3], np.maximum(hh, .01)], ro)[f], 'bld', lmask=2)
        cs = c + ro @ A3(0, 0, fh * .46); S.inst(s.bx, 批(cs, np.c_[T[:, 2] + .5, T[:, 3] + .5, np.full(len(c), .42)], ro)[ok], 'slab', lmask=2)
        e = ok & 空 & (q > .2); L = []
        for sx in (-.42, .42):
            for sy in (-.42, .42): L.append(批(c[e] + np.einsum('nij,nj->ni', ro[e], np.c_[sx * T[e, 2], sy * T[e, 3], np.zeros(e.sum())]), (.35, .35, 3.4), ro[e]))
        G = s.T; ke = G[:, 4] * np.clip(1 - np.clip(G[:, 5] * 倍 + 加, 0, 1.2), 0, 1); i = 0
        for sx in (-.45, 0, .45):
            for sy in (-.45, 0, .45):
                h = np.minimum(ke + s.h[:, i], G[:, 4]) * fh * (1 - .5 * np.clip(加, 0, 1)); i += 1; L.append(批(np.c_[G[:, 0] + sx * G[:, 2], G[:, 1] + sy * G[:, 3], h / 2], np.c_[np.full(len(G), .4), np.full(len(G), .4), h]))
        S.inst(s.bx, np.concatenate(L), 'steel', lmask=2)


class 镜:
    def __init__(s, 线程=1):
        S = s.S = Scene(线程); kw = dict(hands=('grip', 'grip'), grit=1, ink=(.75, -.15, .5))
        s.A = 演员(S, '推13', 推姿, *范围[0], 风13, 养=1.6, init=dict(dirv=(-.1, -1, .2), L=1.0, vent=.08), hair_wind=(0, -.5, .25), **kw)
        s.C = 演员(S, '推17', 推姿, *范围[1], 风17, 养=1.6, init=dict(dirv=(-.1, -1, .3), L=1.0, vent=.03), hair_wind=(0, -1.6, .45), **kw)
        k = norm((.50, -.75, .45)); 红 = {10: k[0], 11: k[1], 12: k[2]}
        S.mat('hand', REDK, red=1, ex={**红, 13: .12, 14: 0, 15: 12, 16: 8}); S.mat('bar', tones=(0, 0, .12, .95), ths=(.1, .5, .8)); S.mat('frame', tones=(0, 0, 0, 0)); S.mat('skin', tones=(.0, .0, .30, .96), ths=(.05, .22, .50)); S.mat('web', tones=(0, 0, 0, .05))
        s.城 = 城(S); bx = s.bx = S.mesh(*box()); I = []; y0 = 1.02; L0, L1 = 6., -172.
        def G(x0, x1, ya, yb, za, zb): I.append(xf(((x0 + x1) / 2, (ya + yb) / 2, (za + zb) / 2), (abs(x1 - x0), yb - ya, zb - za)))
        zt, zb, t = 1.62, .62, .20
        G(L0, L1, y0, y0 + .55, zt - t, zt); G(L0, L1, y0, y0 + .55, zb, zb + t * .8); G(L0, L1, y0 + 3.2, y0 + 3.7, zb, zt); G(L0, L1, y0 + .1, y0 + 3.6, zt - .30, zt - .22)
        s.腹 = xf(((L0 + L1) / 2, y0 + .52, (zt + zb) / 2), (L0 - L1, .04, zt - zb - .1)); st = 1.7; hh = zt - zb - t * 1.8
        for i, x in enumerate(np.arange(L0, L1, -st)):
            I.append(xf((x, y0 + .16, (zt + zb) / 2), (.13, .30, hh + .1))); I.append(xf((x - st / 2, y0 + .14, (zt + zb) / 2), (np.hypot(st, hh), .24, .13), ry(np.arctan2(hh, st) * (1 if i % 2 else -1)))); G(x - .10, x + .10, y0 + .2, y0 + 3.4, zt - .24, zt + .06)
            for q in (-.5, .5): I.append(xf((x + q, y0 - .01, zt - t / 2), (.05, .05, .05)))
        s.梁 = np.array(I); s.杆 = S.mesh(*tube([(L0, .90, 1.24), (-30, .90, 1.24)], .030, 10), crease=60); s.托 = np.array([xf((x, .97, 1.24), (.05, .16, .05)) for x in np.arange(L0, -30, -1.6)])
        s.轮 = S.mesh(*gear(9, 20, 3., .7, 5), crease=30)
        # 地上的钟面
        m = 4096; ext = 230.; yy, xx = np.mgrid[0:m, 0:m].astype(np.float32); X = (xx + .5) / m * 2 * ext - ext; Y = (yy + .5) / m * 2 * ext - ext; r = np.hypot(X, Y); a = np.arctan2(Y, X); im = np.zeros((m, m), np.uint8)
        for rr, ww in ((172, .5), (180, .35), (151, .25), (120, .25), (80, .2), (186, 1.2)): im[np.abs(r - rr) < ww] = 255
        tk = np.abs(((a / (2 * np.pi) * 60) + .5) % 1 - .5) * 2 * np.pi / 60 * r; im[(tk < .26) & (r > 164.5) & (r < 170.5)] = 255; tk = np.abs(((a / (2 * np.pi) * 12) + .5) % 1 - .5) * 2 * np.pi / 12 * r; im[(tk < .95) & (r > 152) & (r < 170.5)] = 255
        S.decal(im, -172 - ext, 3 - ext, -172 + ext, 3 + ext)
        S.mat('ground', WET, tones=(.0, .03, .10, .40), ths=(.03, .14, .8), ex={10: .60, 11: .045, 12: .004, 13: .80, 14: 1.0, 15: .0, 16: 0, 17: .0, 18: .95, 19: .10, 20: .30, 21: 0, 22: .30})
        S.mat('rain', INVERT, ex={4: .8, 5: .85, 6: .30}); S.mat('bit', tones=(0, 0, .3, .97), ths=(.05, .2, .4)); S.mat('白', EMIT, tones=(0, 0, 0, .96)); S.mat('黑片', EMIT, tones=(0, 0, 0, 0)); s.oct = S.mesh(*octa())
        R = np.random.default_rng(12); q = 4000; s.雨 = np.c_[R.uniform(-70, 1.5, q), R.uniform(-45, 40, q), R.uniform(0, 45, q)]; s.雨长 = R.uniform(.15, .7, q); s.雨速 = R.uniform(9, 14, q); s.雨亮 = np.sqrt(R.uniform(.25, 1, q))
        q = 460; d = R.uniform(2, 40, q); s.屑 = np.c_[-d + 2.5, R.uniform(-14, 12, q) * (.3 + d / 20), R.uniform(0, 1, q) * (3 + d * .5)]; s.屑高 = 3 + d * .5; s.屑大 = R.uniform(.02, .10, q) * (1 + d / 14); s.屑形 = R.uniform(.3, 1, q); s.屑转 = R.uniform(-3, 3, (q, 3)); s.屑速 = R.uniform(.6, 2.2, q)
        q = 900; s.环 = np.c_[R.uniform(0, 2 * np.pi, q), R.normal(0, 1, q), R.uniform(0, 1, q), R.uniform(0, 1, q)]
        q = 260; s.迸 = np.c_[R.uniform(-3.5, 2.5, q), R.uniform(-4.5, -.4, q), R.uniform(1.5, 7, q), R.uniform(.008, .04, q)]; s.迸转 = R.uniform(-9, 9, (q, 3))
        s.R窗 = R.uniform(0, 1, (400, 3))
    # -------------------------------------------- 机位
    def 机(s, b, P):
        头 = P.head; 手 = (P.wri[0] + P.wri[1]) / 2
        抖 = 震(b, b13, .05, 3.5, 1) + 震(b, B(13, 3), .085, 3.2, 2) + 震(b, B(13, 4), .03, 5, 3) + 震(b, B(17, 1), .012, 4, 4) + 震(b, B(17, 2), .05, 3.5, 5) + 震(b, B(17, 4), .06, 3.5, 6)
        力 = .0035 * np.array([np.sin(b * 37), np.sin(b * 49 + 1), np.sin(b * 43 + 2)])
        if b < CUT[0]:
            u = b - b13; g = 1 - np.exp(-5 * u); p = lerp(A3(3.9, -.7, .30), A3(2.95, .02, .40), g) + A3(-.28, .06, 0) * u; return p + 抖, A3(0, .02, 1.05) + 抖 * .4 + 力, 50, lerp(11, 3, g) - 2 * u, -7
        if b < CUT[1]:
            u = (b - CUT[0]) / .5; return A3(1.0 - .10 * u, -1.35 + .05 * u, .14) + 抖 * .3 + 力, A3(.02, -.55, .34), 46, -7 + 3 * u, -20
        if b < CUT[2]:
            u = (b - CUT[1]) / .5; return A3(1.10 - .1 * u, .62 + .04 * u, 1.40) + 力, (头 + 手) / 2 + A3(0, -.02, .015) + 力, 33 - 2 * u, 7 - 3 * u, -13
        if b < B(15):
            u = b - CUT[2]; g = 1 - np.exp(-3.2 * u); p = lerp(A3(2.15, -.85, .42), A3(2.45, -1.05, .30), g) + A3(-.12, .34, .04) * max(0, u - .9); return p + 抖, A3(-.1, .10 + .6 * 位(b), 1.12) + 抖 * .5, 42, -9 * np.exp(-3 * u) + 3 * u, -9
        if b < CUT[3]:
            u = b - b17; g = 1 - np.exp(-4 * u); p = 头 + lerp(A3(.92, .10, -.10), A3(.66, .10, -.12), g * .8 + u * .2); return p + 抖 * .5, 头 + A3(0, .0, -.02) + 力 * .5, 34, 9 - 6 * g + 2 * u, -24
        # 绕到侧后，低着看风衣炸开；17.4 被甩出去
        u = b - CUT[3]; g = float(ease5(np.clip(u / 1.7, 0, 1))); w = float(np.clip((b - B(17, 4)) / 1., 0, 1)) ** 2.; th = lerp(D(-20), D(-37), g); r = lerp(1.95, 2.10, g) + 2.2 * w
        p = A3(r * np.cos(th), -.25 + r * np.sin(th), lerp(.55, .62, g) + 2.0 * w); q = P.head - p; return p + 抖, A3(-.05 - 2 * w, -.06 + .5 * w, lerp(1.16, 1.24, g) + .1 * w) + 抖 * .4, 52 + 8 * w, -6 + 10 * g + 14 * w, np.degrees(np.arctan2(q[1], -q[0])) - 3

    def 摆(s, A, f, b, 甲):
        g = 0 if 甲 else float(np.clip((b - B(17, 1.8)) / .45, 0, 1)); 原 = A.H.build
        if g <= 0: return A.到(f)
        def 建(up=3):                                       # 风衣炸开：两片大翼，根还钉在腰上，面上有往外跑的波
            K = A.H.skirt; P = A.H.P; nv, n2 = K.grids[0].shape; v = np.linspace(0, 1, nv)[:, None]; h = np.linspace(0, 1, n2)[None, :]; x = b - B(17, 1.8)
            张 = float(ease(g)) * (1 + .16 * np.exp(-2.2 * x) * np.sin(x * 9)); 气 = 1 + .06 * np.sin(b * 5.1)
            for q, G in zip((1, -1), K.grids):
                a = h ** .85 * (np.pi / 2); d = np.stack([q * ((.92 if q < 0 else .30) * np.cos(a) * 气 + .16), (-.45 if q < 0 else -.80) - .62 * np.sin(a), (1.02 if q < 0 else .62) * np.cos(a) - .10 + .10 * np.sin(b * 4 + q)], -1); d = d / np.linalg.norm(d, axis=-1, keepdims=True)
                L = (1.72 + .22 * np.sin(h * 9 + q) - .30 * h) * 张; X0 = K.x[G]; 根 = X0[:1]; s_ = v[..., None]; 相 = 7.5 * v - b * 8.5 + h * 7 + q * .7; 波 = (.085 * np.sin(相) + .05 * np.sin(相 * 1.9 + h * 11)) * v ** .8
                X = 根 + d * (L[..., None] * s_); X = X + np.stack([q * 波 * .55, 波 * .4 - .28 * v ** 2, 波 + .16 * np.sin(np.pi * v)], -1) * 张
                X[..., 2] = np.maximum(X[..., 2], .05); K.x[G] = X0 * (1 - 张 if 张 < 1 else 0) + X * min(张, 1) if 张 < 1 else X
            原(up)
        A.H.build = 建
        try: return A.到(f)
        finally: A.H.build = 原

    def 画(s, f, w=1920, h=1080, s0=4, s1=12):
        S = s.S; b = 拍于(f); b镜 = 拍于(f + .501); t = f / FPS; 甲 = b < B(15); A = s.A if 甲 else s.C; S.clear(); P = s.摆(A, f, b, 甲); A.H.put(lens='lensw'); bx = s.bx; Y = 位(b)
        M = 转(Y / 172.)
        S.inst(bx, 乘(M, s.腹), 'web', lmask=0); S.inst(bx, 乘(M, s.梁), 'hand', lmask=16, vis=11); S.inst(s.杆, M[:3], 'bar', lmask=16, vis=11); S.inst(bx, 乘(M, s.托), 'bar', lmask=16, vis=11); S.inst(s.轮, 乘(M, np.c_[np.eye(3), A3(-172, 3, 3)]), 'hand', lmask=16)
        c = b镜 - B(13, 3)                                      # 冲击波
        if 甲:
            拆 = float(ease5(np.clip((c - .1) / 1.6, 0, 1))); s.城.放(.72 + .45 * 拆, 0, 1.3 * 拆 + .04 * (b - b13))
        else: v = b - b17; s.城.放(1.05, .06 * v, .5 + .5 * v)
        S.inst(bx, xf((-200, 0, -.5), (700, 900, 1)), 'ground', lmask=3, vis=1)
        # 雨往上走，冲击波把它推弯
        p = s.雨.copy(); p[:, 2] = (p[:, 2] + s.雨速 * t) % 45; ln = s.雨长 * (1 + (-p[:, 0]) / 22); th = .0022 * (1 + (-p[:, 0]) / 9); X = 批(p, np.c_[th, th, ln])
        if 甲 and c > 0:
            d = p[:, :2] - A3(0, .9); r = np.hypot(*d.T) + .01; rr = 17 * (1 - np.exp(-1.15 * c)) + .5; e = np.exp(-((r - rr) / 3.) ** 2) * np.exp(-.9 * c); n = d / r[:, None]; X[:, :2, 3] += n * (e * 1.8)[:, None]; X[:, :2, 2] += n * (e * ln * 1.6)[:, None]
        S.inst(s.oct, X, 'rain', lift=s.雨亮, lmask=0, vis=4)
        a = s.屑转 * (t % 100); q = s.屑.copy(); q[:, 2] = (q[:, 2] + s.屑速 * (t + (1.2 * max(c, 0) if 甲 else 2.5 * (b - b17)))) % s.屑高 + .1; k = s.屑大
        if 甲 and c > 0: q[:, :2] += (q[:, :2] - A3(0, .9)) * .25 * (1 - np.exp(-3 * c))
        S.inst(bx, 批(q, np.c_[k, k * s.屑形, k * .25], 小转(*a.T)), 'bit', lmask=2)
        if 甲 and c > 0 and c < 1.6:                             # 水面白环 + 溅起的碎水
            rr = 17 * (1 - np.exp(-1.15 * c)) + .5; 粗 = (.13 + .022 * rr) * np.exp(-.8 * c)
            for j, (比, g) in enumerate(((1., 1.), (.80, .45), (.62, .25))):
                E = s.环[j * 300:(j + 1) * 300] if j else s.环[:420]; n = len(E); an = np.arange(n) / n * 2 * np.pi; r = rr * 比 * (1 + .012 * E[:, 1]); L = rr * 比 * 2 * np.pi / n * (1.1 + 2.2 * E[:, 2]) * (1 if j == 0 else .7); o = np.zeros(n)
                S.inst(bx, 批(np.c_[r * np.cos(an), .9 + r * np.sin(an), o + .012], np.c_[粗 * g * (.25 + E[:, 3] * 1.3), L, o + .006], 小转(an, o, o)), '白', lmask=0, vis=1)
            n = 900; E = s.环; r = rr * (1 + .02 * E[:, 1]); hh = (.12 + .75 * E[:, 2] ** 3) * np.exp(-1.4 * c) * (.25 + .11 * rr); v = E[:, 3] ** 2 * hh * 1.2
            S.inst(s.oct, 批(np.c_[r * np.cos(E[:, 0]), .9 + r * np.sin(E[:, 0]), v + hh * .4], np.c_[.005 + .0030 * rr + 0 * r, .005 + .0030 * rr + 0 * r, hh], 小转(E[:, 0], 0 * r, 0 * r + .5)), '白', lmask=0, vis=1)
            J = s.迸; d = J[:, :2] - A3(0, .9); d /= np.hypot(*d.T)[:, None]; g = (1 - np.exp(-2.2 * c)) / 2.2; q = np.c_[J[:, :2] + d * (J[:, 2] * g)[:, None], .05 + J[:, 2] * .9 * g + .02]; S.inst(bx, 批(q, np.c_[J[:, 3], J[:, 3] * .6, J[:, 3] * .3], 小转(*(s.迸转 * c).T)), 'bit', lmask=2)
        if not 甲 or CUT[1] <= b镜 < CUT[2]: s.镜片(P, b)
        pos, look, fov, roll, 日 = s.机(b镜, P); S.camera(pos, look, fov, roll)
        k = norm((.75, -.15, .5)); th = -.28                       # 里子的墨影：炸开以后跟着镜头走，整片都是红，只剩深褶是黑的
        if b镜 >= CUT[3]: k = norm(norm(pos - P.waist) + A3(.15, -.1, .25)); th = .10
        S.mat('lining', REDK, red=1, ex={10: k[0], 11: k[1], 12: k[2], 13: th, 14: .06})
        S.lights = []; el = .37; sd = norm((-np.cos(D(日)), np.sin(D(日)), el))
        S.light('dir', dir=-sd + A3(0, 0, -.02), I=1.35, mask=3, rng=600)
        S.light('dir', dir=(-.60, -.50, -.62), I=1.06, mask=1, rng=4, occ=16); S.light('dir', dir=(.55, .62, -.35), I=1.5, rim=.42, mask=1, rng=2.5, occ=16); S.light('dir', dir=(-.95, -.10, .10), I=.95, mask=32, rng=1, occ=16); S.light('dir', dir=(.75, -.55, -.2), I=1.4, rim=.5, mask=1, rng=2.5, occ=16)
        S.par.sky[:] = [.0, .0, 0, 8]; S.par.disc[0:3] = sd; S.par.disc[3:8] = [np.cos(D(22.5)), 1, np.cos(D(29)), .10, np.cos(D(38))]; S.par.fog[:] = [.0016, .035, 60, .006, 0, 10]
        o, cv = S.render(w, h, s0, s1, frame=f, verbose=False); return grade(o, bloom=.04, grain=.02, vig=.3, seed=f)

    def 镜片(s, P, b):
        """镜片里的城：黑楼带亮窗，飞快地倒着扫过去；一道昼夜的光带反着划"""
        X = np.c_[P.Rh * 1.08, P.head]; 黑_, 白_ = [], []; 扫 = (b * 2.1) % 1000
        for q in (-1, 1):
            Z = np.eye(4); Z[:3, :3] = rz(-q * .10) @ rx(.07); Z[:3, 3] = (q * .0350, .1035, .0085); N = np.vstack([X, [0, 0, 0, 1]]) @ Z
            def 贴(L, x0, x1, z0, z1, y):
                x0, x1 = max(x0, -.0246), min(x1, .0246); z0, z1 = max(z0, -.0160), min(z1, .0160)
                if x1 - x0 > .0003 and z1 - z0 > .0003: L.append((N @ np.vstack([xf(((x0 + x1) / 2, y, (z0 + z1) / 2), (x1 - x0, .0002, z1 - z0)), [0, 0, 0, 1]]))[:3])
            格 = .0092; i0 = int(np.floor(扫 / 1. - 4))
            for i in range(i0, i0 + 9):
                r = s.R窗[(i * 7 + (q > 0) * 3) % 400]; x = (i - 扫) * 格 + (.0092 if q > 0 else 0); wd = 格 * (.55 + .4 * r[0]); top = -.016 + .030 * (.25 + .75 * r[1]); 层 = .0036
                n = int((top + .016) / 层)
                for k in range(n + 1):
                    拆 = max(0, k - n * .5) * .0009 * (1 + (b * 3 + r[2]) % 1); z = -.016 + k * 层 + 拆; 贴(黑_, x, x + wd, z, z + 层 * (.97 if 拆 == 0 else .72), .0012)
                    for c in range(3):
                        if s.R窗[(i * 31 + k * 11 + c * 5) % 400, 0] < .42: 贴(白_, x + wd * (.14 + .28 * c), x + wd * (.30 + .28 * c), z + 层 * .25, z + 层 * .62, .0018)
        N = np.vstack([X, [0, 0, 0, 1]])                          # 咬紧的牙：上下两道黑边、牙缝；压下来的眉
        def 线(p, q_, 粗):
            p, q_ = np.array(p, float), np.array(q_, float); d = q_ - p; l = np.linalg.norm(d); ex = d / l; ez = norm(np.cross(ex, [0, 1., 0])); K = np.eye(4); K[:3, :3] = np.stack([ex * l * 1.06, np.cross(ez, ex) * .0006, ez * 粗], 1); K[:3, 3] = (p + q_) / 2; 黑_.append((N @ K)[:3])
        牙 = lambda x, k: (x, .0896 - 9 * x * x, -.0660 - 6.5 * x * x + k * .0078 * (1 - (x / .0275) ** 2) ** .5)
        xs = np.linspace(-.0262, .0262, 11)                          # 只露一线白，抿死了
        for k in (-.42, .42):
            for i in range(10): 线(牙(xs[i], k), 牙(xs[i + 1], k), .0034 - .0016 * abs(i - 4.5) / 4.5)
        for L, m in ((黑_, '黑片'), (白_, '白')):
            if L: s.S.inst(s.bx, np.array(L), m, lmask=0, vis=1)
