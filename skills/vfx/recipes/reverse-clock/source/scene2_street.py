"""二、街上：3.1 到 9.1，一镜到底。他沿 -y 走，满街的人和车倒着走，尽头那座钟楼朝他压过来。"""
from shared import *
from street import *
from crowd import Halo, zebra

范围 = (帧(B(3, 1)), 帧(B(9, 1)))
# ---------------------------------------------------------------- 位置
b0 = B(3, 1)
起Y = .47                                       # 3.1 时骨盆的 y，脚跟正好落在 y=0
def 他Y(τ): return 起Y - (τ - b0) * STEP        # τ 是走过的步数（拍）
店X = -3.7                                      # 5 小节那面橱窗的墙面
店Y = (-13.0, -5.2)
橱窗心 = (店X, -8.9, 1.55)
烟人位 = (1.45, -12.9, 0.)
报摊位 = (-2.9, -17.4, 0.)
停τ = b0 + 22.2                                  # 走到门前收住
门Y = 他Y(停τ) - .66
门心 = (0., 门Y, 0.)
门高, 门宽 = 5.2, 3.2

def 步(b):
    """走到 8.3 前收住脚：时间减速，脚印不变，脚就不滑。"""
    a = 停τ - .6; T = 1.2
    if b <= a: return b
    u = min(b - a, T); return a + u - u * u / (2 * T)

推 = B(8, 3)
def 门开(b):
    """门开的角度（弧度），8.3 发力，一把推到底。"""
    return np.radians(86) * ease5((b - 推) / 1.5) if b > 推 else 0.

def pose(t):
    b = 拍于(t * FPS); P = walk_pose(步(b) * T_STEP, look=np.radians(10) * ease((B(7) - b) / 3))
    k = float(ease((b - B(8, 1.9)) / 1.1))
    if k > 0:
        发 = float(ease((b - 推) / .5)); 蓄 = float(ease((b - 推 + .7) / .5)) * (1 - 发); D = np.radians
        身 = P.pp[1]; 门面 = 起Y - 门Y + b0 * STEP      # 门板在身体坐标里的 y
        pp = P.pp + A3(0, -.05 * 蓄 + .16 * 发, -.05 * k - .02 * 发)
        Rp = P.Rp @ rx(-D(4 * k + 9 * 发 - 5 * 蓄)); Rc = P.Rc @ rx(-D(4 * k + 14 * 发 - 6 * 蓄)); Rh = P.Rh @ rx(D(10 * k))
        arms = []; 进 = min(.30, 2.1 * np.sin(门开(b)))
        for i, s in enumerate((1, -1)):
            张 = float(ease((b - 推 - .15) / .55)); W1 = A3(s * .23, 门面 - .12 + 进, 1.36) * (1 - 张) + A3(s * .70, 身 + .16, 1.50) * 张   # 门推开，双臂往两边一甩，剪影张在光里
            W = P.wri[i] * (1 - k) + W1 * k + A3(0, .0, .10 * np.sin(np.pi * k))
            R1 = np.stack([A3(0, -s, 0), A3(-s, 0, 0), A3(0, 0, -1)], 1); R = norm_rot(P.Rhand[i] * (1 - k) + R1 * k + 1e-3 * np.eye(3))
            arms.append(('ik', W, A3(s * .55, -.35, -.75), R))
        P.shrug = (.02 * k, .02 * k); toe = list(P.toe); assemble(P, Rp, pp, Rc, Rh, [a.copy() for a in P.ank], P.Rf, toe, arms)
    P.t = t; return P

def 风(t):
    b = 拍于(t * FPS); k = float(ease((b - 推) / .4)); s = .5 + .5 * np.sin(b * np.pi / 4)
    侧 = 1 - float(ease((b - B(5, 1)) / 2.5)); 混 = lambda a, c: tuple(np.array(a) * (1 - 侧) + np.array(c) * 侧)   # 3 到 4 小节：风从侧前方横着来，正面看得见红
    return dict(wind=混((-3.2 + 1.2 * s, -4.4 - 6 * k, 1.5 + .6 * k), (-6.6 + 1.0 * s, -2.4, 1.9)), gust=(2.2, 2.0, 3.2),
                swind=混((-1.0, -1.7 - 2.5 * k, 1.1 + .6 * k), (-2.7, -.5, 1.3)), sgust=(1.6, 1.6, 1.4), puff=4. + 3 * k)

# ---------------------------------------------------------------- 镜头：相对他的位置（世界方向），他朝 -y
机 = np.array([
    # 拍        位置 x y z          看向 x y z        视角 倾
    (b0 + 0.0, -.62, -1.32, .13,   -.02, -.42, .17,   40, -7),
    (b0 + 0.7, -.55, -1.65, .15,   -.02, -.30, .34,   44, -7),
    (b0 + 2.0,  -.85, -2.15, .27,    .02, .00, .92,    50, -6),
    (b0 + 4.0,  -.80, -2.20, .34,    .02, .00, .95,    50, -4),
    (b0 + 6.0, -1.0, -2.45, .62,    .00, .00, 1.02,   48, 3),
    (b0 + 7.2, -1.9, -2.05, .95,    .02, .00, 1.02,   46, 3),
    (b0 + 8.4, -2.75, -.55, 1.12,   .20, -.15, 1.04,  45, 1),
    (b0 + 10., -2.85, -.05, 1.18,   .30, -.25, 1.06,  45, 0),
    (b0 + 11.4, -2.75, .85, 1.35,   .15, -.65, 1.15,  45, -1),
    (b0 + 12.4, -1.75, 1.75, 1.60,  -.10, -1.3, 1.30, 46, -3),
    (b0 + 14., -.35, 2.60, 2.35,   -.10, -2.0, 1.35, 48, -4),
    (b0 + 16., .15, 4.3, 4.3,      .10, -3.2, 1.25,   50, -2),
    (b0 + 18., .55, 4.4, 4.5,       .10, -4.5, 1.70,  50, 2),
    (b0 + 20., .55, 2.9, .62,       .05, -1.2, 1.90,  54, 2),
    (b0 + 21.6, .18, 2.55, .42,     .00, -1.0, 1.75,  54, 0),
    (b0 + 23., .05, 2.05, .75,      .00, -1.0, 1.55,  52, 0),
    (b0 + 24., .00, 1.10, 1.35,     .00, -1.0, 1.60,  48, 0),
])
def 镜头(b):
    k = catmull(机[:, 0], 机[:, 1:], b); y = 他Y(步(b)); z = .018 * np.sin((b % 1) * np.pi)
    o = A3(k[0], y + k[1], max(.09, k[2] + z)); l = A3(k[3], y + k[4], k[5] + z * .5); r = k[7]
    for 起, 强 in ((b0, .5), (B(8, 1), .7), (推, 1.6)):
        q = 震(b, 起, 强 * .03, 5, int(起)); o = o + q * [1, .3, .5]; l = l + q; r += q[0] * 25
    return o, l, k[6], r

机[:, [1, 4, 8]] *= -1   # 橱窗在他 -x 那一侧
def 楼移(b): # 钟楼从街尽头压过来，8.1 顿住，正好就是他要推的门
    u = clamp01((b - B(6, 4)) / (B(8, 1) - B(6, 4))); return -46. * (1 - ease(u) ** 1.0)

class 镜:
    def __init__(s, 线程=1):
        S = s.S = Scene(线程); s.演 = 演员(S, '街上', pose, *范围, 风, 养=2.0); H = s.演.H
        for 名, 阈 in (('scarf', -.80), ('lining', -.70)): S.mat(名, REDK, red=1, ex={10: .451, 11: .701, 12: .551, 13: 阈, 14: .06})   # 逆风横飞时背光面也要红
        # 街：样片那条街转半圈，他背后是街，尽头是大钟盘
        st = s.st = Street(S, 3, ylen=(-86, 62), half=9.5); st.signs(n=34, yr=(-80, 56)); R = np.random.default_rng(11)
        Z = np.vstack([np.c_[rz(np.pi), [0, 0, 0]], [0, 0, 0, 1]]); H4 = lambda A: np.concatenate([A, np.broadcast_to([0, 0, 0, 1.], (len(A), 1, 4))], 1)
        s.静 = []
        for k, v in st.B.items():
            if v: s.静.append((st.box, (Z @ H4(np.array(v)))[:, :3], k, 1 if k in ('lit', 'dim') else 3))
        for k, v in st.neon.items():
            if v:
                A = (Z @ H4(np.array(v)))[:, :3]; A2 = A.copy(); A2[:, 1, 3] += .24; s.静.append((st.nm[k], np.concatenate([A, A2]), 'glow', 1))
        s.店面(); s.钟楼()
        s.halo = Halo(S); s.伞 = S.mesh(*umbrella(), crease=35); s.车 = [S.mesh(*m, crease=25) for m in car()]; N = s.N = 32
        s.人 = [[(lambda q: (S.mesh(q[0], q[1], 40), q[2]))(walker_c(k, p, N)) for p in range(N)] for k in range(3)]
        im, X, Y = zebra(); im[(np.abs(((Y + .35) % 1.05) - .525) < .26) & (np.abs(X) < 5.2) & (((Y > -4.6) & (Y < 9)) | ((Y < -14.2) & (Y > -19.6)))] = 255; S.decal(im, -20, -20, 20, 20)
        # 路人：(x, 参考拍时的 y, 款, 脸朝向, 参考拍)。脸朝哪就往反方向退
        P = []; F, Bk = np.pi, 0.  # F 跟他同向（所以倒着往 +y 退），Bk 迎面（往 -y 退）
        for x, y, k, yw in [(1.75, 3.6, 0, F), (-2.1, 4.8, 1, .2), (3.1, 6.2, 2, F + .2), (-3.6, 7.6, 1, F), (1.0, 10, 2, F), (-1.3, 12.5, 1, 0), (2.5, 14.5, 2, F), (-4.5, 13, 1, F), (4.7, 11.5, 0, 0), (-2.7, 18, 0, F), (1.6, 20, 2, 0), (4.1, 23, 2, F), (-.6, 27, 1, F), (-4.7, 25, 2, 0), (3.1, 31, 0, F), (-6.2, 9, 0, F), (6.3, 17, 1, F), (-5.9, 20, 2, 0), (.6, 36, 0, F), (-2.6, 34, 1, 0), (5.6, 34, 2, F)]:
            P.append((x, y, k, yw, b0 + 2))
        # 4 小节：一拍一个，贴着镜头擦过去
        for n, (dx, k) in enumerate([(1.02, 0), (-1.18, 1), (1.12, 2), (-1.02, 0), (1.25, 1)]):
            bb = b0 + 3.75 + n; o, *_ = 镜头(bb); P.append((max(1.12, o[0] + dx) if dx > 0 else min(-1.12, o[0] + dx), o[1] + .75, k, F + .05 * dx, bb))
        # 7 小节：从高处看，整条街倒着流
        for n in range(44):
            x = R.uniform(-6.6, 6.6)
            if abs(x) < 1.25: x = np.sign(x + 1e-6) * (1.25 + abs(x))
            P.append((x, -11.5 - 38 * ((n + R.uniform(0, .8)) / 44) ** 1.15, int(R.integers(0, 3)), F if R.random() < .75 else Bk, B(7, 2)))
        # 5 小节：橱窗前剪影
        P += [(-2.2, -6.2, 1, F, B(5, 1)), (-2.1, -13.2, 0, F, B(5, 4)), (4.6, -13, 0, F, B(6, 2)), (3.4, -17, 1, F, B(6, 2)), (-1.7, -17.5, 0, F, B(6, 1))]
        s.众 = [(p, (R.uniform(.92, 1.04), int(R.integers(0, N)), R.normal(0, .10), R.normal(0, .10), R.random() < .84)) for p in P]
        # 车：(x, y, 朝向, 参考拍, 每拍倒退几米)
        s.车位 = [(5.3, 12., 0., b0 + 2, 1.9), (-5.6, 24., 0., b0 + 2, 1.6), (-5.3, -21., np.pi, B(7, 2), 1.7), (5.5, -30., np.pi, B(7, 2), 1.9), (-5.5, -36, np.pi, B(7, 2), 1.3)]
        s.道 = None
        try:
            import props as 街道具; s.道 = 街道具.道具(S, 门心, 橱窗心, 烟人位, 报摊位)
        except ModuleNotFoundError: pass

    def 店面(s):
        """橱窗两边和上头补成一整栋黑楼"""
        y0, y1 = 店Y; cy = 橱窗心[1]; B_ = {k: [] for k in ('wall', 'trim', 'dark')}; hw = 2.5; X = 店X; T = 7.4; 底 = -9.6
        add = lambda m, a, b: B_[m].append(xf(tuple((np.array(a, float) + b) / 2), np.abs(np.subtract(b, a))))
        add('dark', (底, y0, 0), (X, cy - hw, T)); add('dark', (底, cy + hw, 0), (X, y1, T)); add('dark', (底, cy - hw, 4.3), (X, cy + hw, T))
        for z in (T, 4.45, 5.9): add('trim', (X - .05, y0 - .1, z), (X + .28, y1 + .1, z + .10))
        for a in np.arange(y0 + .4, y1, 1.3): add('trim', (X, a, 4.75), (X + .05, a + .9, 4.80)); add('trim', (X, a, 5.6), (X + .05, a + .9, 5.65)); add('trim', (X, a + .42, 4.8), (X + .04, a + .47, 5.6)); add('trim', (X, a, 6.2), (X + .05, a + .9, 6.25)); add('trim', (X, a, 7.1), (X + .05, a + .9, 7.15))
        for q0, q1 in ((y0 + .12, cy - hw - .1), (cy + hw + .1, y1 - .1)):
            for q in np.arange(q0, q1, .17): add('trim', (X, q, .1), (X + .05, q + .045, 3.5))
        s.静 += [(s.st.box, np.array(v), k, 3) for k, v in B_.items() if v]

    def 钟楼(s):
        """门墙是道具那边的，这里往上接钟楼"""
        B_ = {k: [] for k in ('trim', 'dark')}; add = lambda m, a, b: B_[m].append(xf(tuple((np.array(a, float) + b) / 2), np.abs(np.subtract(b, a))))
        add('dark', (-10.8, -.3, 16.9), (10.8, -6, 44)); add('dark', (-10.8, -4.5, 0), (10.8, -6, 17))
        for q in np.arange(-10.4, 10.5, 1.3): add('trim', (q, -.3, 18.4), (q + .12, .0, 44))
        for z in (17, 18.2, 26, 34): add('trim', (-11, -.3, z), (11, .35, z + .3))
        s.楼 = [(s.st.box, np.array(v), k) for k, v in B_.items()]

    def 摆道具(s, f, lift):
        """门还在街尽头往这边压的时候，把门那一组整体挪过去"""
        D = s.道
        if not hasattr(D, '原'): D.原 = ({k: v.copy() for k, v in D.B.items()}, D.门.copy(), list(D.静))
        B0, o, 静 = D.原; D.门 = o + [0, lift, 0]; D.B = {}
        for k, v in B0.items(): v = v.copy(); v[v[:, 1, 3] < 门Y + 1.0, 1, 3] += lift; D.B[k] = v
        D.静 = 静[:-3]
        for m, k in 静[-3:]: s.S.inst(m, xf((0, lift, 0)), k, layer=7, lmask=WORLD)
        D.put(f); D.B, D.门, D.静 = B0, o, 静

    def 画(s, f, w=1920, h=1080, s0=4, s1=12):
        b = 拍于(f); S = s.S; P = s.演.到(f); τ = 步(b); y = 他Y(τ); S.clear(); H = s.演.H
        H.put(np.c_[rz(np.pi), A3(0, 起Y + b0 * STEP, 0)], lens='lensw' if b < B(8) else 'lens')
        lift = 楼移(b); st = s.st; o, l, fov, roll = 镜头(b); 开 = 门开(b)
        for m, X, k, v in s.静: S.inst(m, X, k, lmask=WORLD, layer=7, vis=v)
        S.inst(st.box, xf((0, 0, -.5), (300, 400, 1)), 'ground', lmask=WORLD | 1, layer=7, vis=1)
        if b > B(5, 3):
            for m, X, k in s.楼: X = X.copy(); X[:, 1, 3] += 门Y + lift; S.inst(m, X, k, lmask=WORLD, layer=7, vis=3)
            s.halo.put((0, 门Y + lift + .85, 13.6), 3.9)
        if b < B(7): s.halo.put((-9.0, 62 - 4.2 + 起Y - 3.76, 33), 18.5)
        for (x, y0, k, yw, br), (sc, p0, tx, ty, u) in s.众:
            db = b - br; d = rz(yw) @ A3(0, -.70 * sc * db, 0); pos = A3(x, y0, 0) + d; bb = B(5, 3)
            if b > bb and pos[1] < 门Y + lift + .8: continue
            if np.linalg.norm(pos[:2] - o[:2]) < .42 or pos[1] > 75: continue
            if 店Y[0] - .4 < pos[1] < 店Y[1] + .4 and pos[0] < 店X + 1.3: continue
            if np.hypot(pos[0], pos[1] - y) < .85: continue
            if np.hypot(pos[0] - 烟人位[0], pos[1] - 烟人位[1]) < .8 or np.hypot(pos[0] - 报摊位[0], pos[1] - 报摊位[1]) < 1.5: continue
            if b > B(6, 3) and abs(pos[0] - o[0]) < .8 and -1.0 < o[1] - pos[1] < 1.0 and o[2] < 3: continue
            p = int(np.floor(p0 - db / 2 * s.N)) % s.N; m, Wr = s.人[k][p]; M = np.eye(4); M[:3, :3] = rz(yw) * sc; M[:3, 3] = pos; S.inst(m, M[:3], 'crowd', layer=2, lmask=4)
            if u: U = np.eye(4); U[:3, :3] = rx(tx) @ ry(ty) * 1.05; U[:3, 3] = Wr + U[:3, :3] @ A3(0, 0, .62); S.inst(s.伞, (M @ U)[:3], 'umb', layer=2, lmask=4)
        for x, y0, yw, br, v in s.车位:
            Y = y0 - np.cos(yw) * v * (b - br)
            if b > B(5, 3) and Y < 门Y + lift + 3: continue
            if x < 0 and 店Y[0] - 3 < Y < 店Y[1] + 3: continue
            for m, k in zip(s.车, ('carb', 'glow', 'dim')): S.inst(m, np.c_[rz(yw), A3(x, Y, 0)], k, layer=2, lmask=4)
        后 = float(ease((b - B(6, 1)) / 4)); ry0, ry1 = (y - 9, y + 24) if b < B(5) else (y - 17, y + 13)
        st.rain(5200, (-7, ry0, -.2), (7, ry1, 9), t=.3 + f / FPS)
        s.摆道具(f, lift)
        for q in (b0, b0 + 1, b0 + 2): s.道.水花(f, (0.06 if q % 2 == 0 else -.06, -(q - b0) * STEP, 0), 帧(q), 1. if q == b0 else .55)
        # 灯
        S.lights = []; 近 = float(ease((b - B(7, 3)) / 2.5)); 侧 = float(ease((b - B(4, 3)) / 2)) * (1 - 后)
        if 后 < 1: S.light('point', pos=(-9.0, 58, 33), I=2.3 * (1 - 后), mask=2 | 4)
        if 后 > 0: S.light('point', pos=(0, 门Y + lift + 2.2, 13.6), I=2.3 * 后, mask=2 | 4)
        S.light('dir', dir=(.93, .16, -.34), I=1.08 * (1 - .75 * 后), mask=1, rng=3.)
        S.light('dir', dir=(-.80, -.62, -.20), I=1.5, rim=.42, mask=1, rng=3.)
        S.light('dir', dir=(.75, -.66, -.30), I=1.5 * (1 - 后), rim=.55, mask=1 | 4, rng=3.)
        if 后 > 0: S.light('dir', dir=(.55, .75, -.35), I=1.6 * 后, rim=.50, mask=1 | 4, rng=3.); S.light('dir', dir=(-.55, .80, -.25), I=1.6 * 后, rim=.50, mask=1 | 4, rng=3.)
        S.light('dir', dir=(-.75, .2, -.62), I=.55, mask=2, shadow=0)
        if 后 > 0: S.light('dir', dir=(.35, -.75, -.5), I=.42 * 后, mask=2, shadow=0)
        S.par.sky[:] = [0, 0, 0, 1]; S.par.fog[:] = [.006, .05, 8, .02, 0, 8]; S.par.t = .4 + f / FPS; S.par.p[3:6] = [0, -.05, .75]
        S.camera(o, l, fov, roll=roll); out, cv = S.render(w, h, s0, s1, frame=f, verbose=False)
        白 = float(ease5((b - 推 - .12) / 1.60)); img = grade(out, bloom=.05 + .06 * 白, grain=.02, vig=.35 * (1 - 白), seed=f)
        if 白 > 0: # 光从门缝往外长，硬边吃过来
            import cv2
            V = np.array([0, 门Y, 1.7]) - o; c = S.cam; fz = V @ np.array(c.f[:]); r_ = np.array(c.r[:]); px = w / 2 * (1 + V @ r_ / (r_ @ r_) / max(fz, .3)); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); vy = np.abs(yy / h - .52)
            前 = lambda k: np.clip((k - np.abs(xx - px) / w / (.30 + 1.15 * vy)) * w / 6, 0, 1)
            条 = np.zeros((h, w), np.float32); an = (np.arctan2(yy - h * .52, xx - px) / np.pi * 11 + .25 * b)
            条[(an % 1) < .10 + .75 * 白] = 1; 条 = cv2.GaussianBlur(条, (0, 0), w / 1600); 近身 = cv2.GaussianBlur((out[..., 3] < np.linalg.norm(A3(0, y, 1.1) - o) + .42 + .75 * clamp01((b - 推 - .55) / .15)).astype(np.float32), (0, 0), w / 2400)
            q = np.maximum(前(白 * 2.2), 条 * 前(白 * 3.4)) * (1 - 近身); 末 = (b - 推 - 1.74) / .20            # 他的黑影一直留在光里，最后四帧才被吞掉，不留空白画面
            q = np.maximum(q, 前(末 * 2.6))[..., None] if 末 > 0 else q[..., None]
            img = (img * (1 - q) + 247 * q).astype(np.uint8)
        return img
