"""动作 d 组: 扇扇子 西瓜 冰淇淋 游泳圈 拍蚊子 吉他 跳舞 听歌走 钓鱼 投篮 跑步 哑铃 瑜伽 伸懒腰 月饼"""
from act import *

PERIOD = {}   # 每个动作一轮几秒（出表时用）
EASE.setdefault('dw', lambda k: back(min(max(k, 0), 1)**1.6))   # 慢起，冲过头再回来


# ---------------------------------------------------------------- 小工具
class _Sk:
    """按姿势先把肩膀和头算出来（小人局部坐标），好让手的目标点落准"""

    def __init__(s, c, k):
        p = {**POSE, **c.face, **k}; q = {**D, **(c.dims or {})}; s.q = q; n = (13, 9, 7)[c.lod]
        ds = q['spine'] / (n - 1); C = V(p['hipx'], p['hipy'], q['leg'] - p['crouch']); curl = 26 * max(p['slump'], 0) - 10 * max(-p['slump'], 0); I = int(round(.80 * (n - 1)))
        for i in range(n):
            t = i / (n - 1); a = smooth(t * 1.05); M = rx(p['hip']) @ rz(p['twist'] * a) @ ry(p['side'] * a) @ rx(p['bend'] * a + curl * t * t)
            if i == I: Ci, Mi = C, M
            if i < n - 1: C = C + M[:, 2] * ds
        s.Ci, s.Mi = Ci, Mi; s.S = {sd: Ci + Mi @ V(sd * q['body'] * .70, -.008, .012 * (1 - .5 * max(p['slump'], 0)) + p[a + 'sh'] - .03 * max(p['slump'], 0)) for sd, a in ((-1, 'l'), (1, 'r'))}
        s.Mh = rx(p['hip'] * .35) @ rz(p['twist'] * .9) @ ry(p['side'] * .45) @ rx(p['bend'] * .4 + curl * .75) @ rz(p['hy']) @ ry(p['hr']) @ rx(p['hp'])
        s.hc = C + M[:, 2] * q['neck'] + s.Mh[:, 2] * q['head_r'][2] * .86 + M[:, 1] * .012 + V(p['hx'], p['hyo'], p['hz']); s.hr = np.array(q['head_r'])

    def face(s, x, z, off=0.):
        """脸上 x 右 z 上（米）的点，离脸 off"""
        a, e = x / s.hr[1], z / s.hr[2]; d = V(math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)); return s.hc + s.Mh @ (d * (s.hr + off))

    def chest(s, *v):  # 跟着上身走的点（以肩膀高度的脊柱为原点）
        return s.Ci + s.Mi @ V(*v)


def _grab(k, s, sd, P, pole=None):
    """让手心正好落在 P（小人局部坐标）"""
    a = 'l' if sd < 0 else 'r'; pl = V(*(pole or (sd * .8, -.6, -.3))); H = np.asarray(P, float)
    for _ in range(3): q = ik(s.S[sd], H, s.q['arm'], pl); H = P - norm(q[-1] - q[-2]) * s.q['hand'] * .45
    k.update({a + 'x': H[0], a + 'y': H[1], a + 'z': H[2], a + 'ex': pl[0], a + 'ey': pl[1], a + 'ez': pl[2]})


def _fx(c, k, w, **o):
    """表情只借一会儿: w=0 用这一天自己的脸，w=1 用这里写的"""
    if w > 0:
        for n, v in o.items(): k[n] = lerp(k.get(n, c.face.get(n, POSE[n])), v, min(w, 1.))


def _win(u, a, b, c, d):  # a-b 升到 1，c-d 落回 0
    return ramp(u, a, b) * (1 - ramp(u, c, d))


def _fr(up, fwd):  # 朝向矩阵: 列 = 右 前 上
    z = norm(np.asarray(up, float)); x = norm(np.cross(np.asarray(fwd, float), z)); return np.stack([x, np.cross(z, x), z], 1)


def _lk(c, **o):
    c.lk = {**c.lk, **o}


def _toe(k):
    for a in 'lr':
        k['f' + a + 'z'] = max(k.get('f' + a + 'z', 0.), .108 * math.sin(max(k.get('f' + a + 'p', 0.), 0) * R2))


def _loc(c, p): return c.M.T @ (np.asarray(p) - c.pos) / c.scale


def _slab(b, c, M, xs, ws, th, col, m=26, e1=.45, e2=.75, **kw):
    """沿 M 的 x 轴的一块扁料: xs 位置, ws 半宽(z 向), th 半厚(y 向)"""
    a = np.linspace(0, 2 * math.pi, m, endpoint=False); cy, sz = np.cos(a), np.sin(a)
    y = np.sign(cy) * np.abs(cy)**e1; z = np.sign(sz) * np.abs(sz)**e2
    xs = np.asarray(xs, float); ws = np.asarray(ws, float); th = np.broadcast_to(np.asarray(th, float), xs.shape)
    P = np.stack([np.repeat(xs, m), (th[:, None] * y).ravel(), (ws[:, None] * z).ravel()], -1) @ np.asarray(M).T + c
    b.add(P, grid_faces(len(xs), m)[:, ::-1], col, **kw)


def _note(b, p, r, col, M, two=False):
    """小音符"""
    X, Z = M[:, 0], M[:, 2]; ell(b, p, M @ ry(-25), V(r, r * .6, r * .75), col, n=6, m=8, emit=.25); q = p + X * r * .85
    tube(b, np.stack([q, q + Z * r * 3.2]), r * .30, col, m=5, cap=1, emit=.25)
    if two:
        p2 = p + X * r * 2.6 + Z * r * .5; ell(b, p2, M @ ry(-25), V(r, r * .6, r * .75), col, n=6, m=8, emit=.25); q2 = p2 + X * r * .85
        tube(b, np.stack([q2, q2 + Z * r * 3.2]), r * .30, col, m=5, cap=1, emit=.25); tube(b, np.stack([q + Z * r * 3.2, q2 + Z * r * 3.2]), r * .36, col, m=6, cap=1, emit=.25)
    else: tube(b, np.stack([q + Z * r * 3.2, q + Z * r * 2.7 + X * r * .8, q + Z * r * 1.8 + X * r * 1.0]), r * .26, col, m=5, cap=1, emit=.25)


STRAW = srgb('#DDB565'); SWEAT = np.array([.72, .88, 1.])


# ---------------------------------------------------------------- 夏天
@act('fan_hot')
def fan_hot(c):
    """热得扇扇子: 叉腰仰着猛扇，扇两下抹一把汗甩掉，再接着扇"""
    b = c.buf; T = PERIOD['fan_hot'] = 3.2; u = c.t % T
    k = keys(c.t, [(0, dict(bend=-7, side=-5, hipx=.03, hp=-9, hr=8, hy=-8, crouch=.012, twist=4, slump=.15, a=1., lx=-.235, ly=.045, lz=.335, h=0)),
                   (.95, dict(hp=-12, hr=5, bend=-9)), (1.30, dict(h=0, a=1., lx=-.33, ly=.17, lz=.50, twist=3, hipx=.025, side=-4, hy=-7, crouch=.012)), (1.58, dict(h=1, a=.35, hp=8, hr=12, side=3, bend=2, hy=4, hipx=.0), 'o'),
                   (1.95, dict(h=1, lx=-.36, ly=.20, lz=.55, hr=-6, side=-1), 's'), (2.18, dict(h=0, lx=-.47, ly=.16, lz=.24, side=-9, hp=4, twist=12, crouch=.035, a=.5), 's'),
                   (2.36, dict(lx=-.44, lz=.33, side=-7), 'o'), (2.75, dict(lx=-.235, ly=.045, lz=.335, a=1.15, twist=4, crouch=.012, hp=-6, bend=-7, side=-5, hipx=.03), 's')], loop=T)
    w = math.sin(2 * math.pi * c.t / .4) * k['a']; w2 = math.sin(2 * math.pi * (c.t / .4 - .12)) * k['a']
    k['bend'] += 1.5 * w2; k['twist'] += 2.5 * w2; k['side'] += .8 * w; k['swayf'] = .15 + .25 * w2; k['sway'] = .25 * w2
    _fx(c, k, .8, mo=max(.12, .50 + .28 * math.sin(2 * math.pi * c.t / .8)) * (1 - .75 * _win(u, 1.4, 1.6, 2.0, 2.3)), mc=.0, blush=1.0)
    _fx(c, k, _win(u, 1.42, 1.56, 1.98, 2.15), eo=0, arc=-.6, ba=-12)
    s = _Sk(c, k)
    H = V(.305 - .012 * w, .20 - .02 * w, .60 + .006 * w2); _grab(k, s, 1, H, (.9, -.5, -.5))
    if k['h'] > 0:   # 手背从脑门边抹到脸颊
        v = ramp(u, 1.55, 1.95); q = s.face(lerp(-.13, -.225, v), lerp(.125, -.03, v), .040); L = lerp(V(k['lx'], k['ly'], k['lz']), q, k['h']) + V(-.09, .07, 0) * math.sin(math.pi * k['h']); _grab(k, s, -1, L, (-1, .25, -.2))
    f = c.fig(**k)
    n = norm(c.M @ V(-.80, -.52, .10)); a = (-4 + 27 * w) * R2; up0 = c.M @ V(.16, .10, 1); up0 = norm(up0 - n * up0.dot(n)); up = up0 * math.cos(a) + n * math.sin(a); M = _fr(up, -n * math.cos(a) + up0 * math.sin(a))
    g = f.hR; cyl(b, g - up * .055, g + up * .12, .013, WOOD, m=8); q = g + up * .215
    ell(b, q, M, V(.140, .013, .128), STRAW, n=11, m=20, rough=.75); torus(b, q, np.stack([M[:, 0], M[:, 2] * .915, M[:, 1]], 1), .139, .0085, STRAW * .62, n=22 if c.lod < 2 else 12, m=6)
    if c.lod < 2:
        for i in (-2, -1, 0, 1, 2):
            e = q + M[:, 2] * .10 * math.cos(i * .42) + M[:, 0] * .115 * math.sin(i * .42)
            for sd in (-1, 1): tube(b, np.stack([g + up * .10, (g + up * .10 + e) / 2, e]) + M[:, 1] * sd * np.array([[.006], [.013], [.007]]), .0036, STRAW * .66, m=5, cap=1)
        v = (u - 2.10) / .55
        if 0 < v < 1:
            for i in range(5): ell(b, c.W(-.47 - (.05 + .05 * i % .13) * v * 1.6, .17 + .03 * (i - 2) * v, .26 + (.10 + .05 * (i % 3)) * 4 * v * (1 - v) - .22 * v * v), np.eye(3), V(1, 1, 1.25) * .015 * (1 - v * .5), SWEAT, n=6, m=7, rough=.1, emit=.1)
        for i in range(2):   # 脑门上的汗珠往下滑
            v = (c.t / 1.6 + i * .5) % 1; P, Mx = f._on((-.10, .115)[i], .15 - .13 * v); ell(b, P + Mx[:, 1] * .003, Mx, V(.012, .010, .018) * min(1, v * 5, (1 - v) * 5), SWEAT, n=6, m=8, rough=.06, emit=.12)


def _half_melon(b, p, M, R, lod, dug=0.):
    """半个西瓜，切面朝 M 的上方。瓤是浅珊瑚粉（红只给围巾）"""
    n, m = (9, 32) if lod < 2 else (6, 16); v = np.linspace(math.pi / 2, math.pi, n); a = np.linspace(0, 2 * math.pi, m, endpoint=False)
    P = np.stack([(np.sin(v)[:, None] * np.cos(a)).ravel(), (np.sin(v)[:, None] * np.sin(a)).ravel(), np.repeat(np.cos(v) * .96, m)], -1) * R
    s = np.sin(a[None] * 8 + .9 * np.sin(v[:, None] * 9)) > .25; g1, g2 = srgb('#5FA052'), srgb('#23562E'); C = np.where(s.reshape(-1, 1), g2, g1)
    b.add(P @ M.T + p, grid_faces(n, m)[:, ::-1], C, rough=.35)
    F = srgb('#F58F80'); lathe(b, p, M, [(-.004, R * .985), (.007, R * .985), (.009, R * .955), (.009, R * .90), (.009, R * .865), (.005, R * .60), (-.010 * dug, R * .42), (-.055 * dug, R * .25), (-.065 * dug, 0)],
          np.array([g1, g1 * 1.3, srgb('#EAF0D0'), srgb('#F7E9D2'), F * 1.05, F, F * .97, F * .88, F * .84]), m=m, rough=.4)
    if lod < 2:
        for i in range(9): t = i * 2.4 + .3; r = R * (.60 + .16 * ((i * .618) % 1)); ell(b, p + M @ V(math.cos(t) * r, math.sin(t) * r, .009), M @ rz(t / R2), V(.0095, .006, .005), INK, n=5, m=7)


@act('watermelon')
def watermelon(c):
    """抱着半个西瓜坐地上: 一勺挖下去，塞进嘴，美得晃脑袋蹬脚"""
    b = c.buf; T = PERIOD['watermelon'] = 3.4; u = c.t % T; _lk(c, scarfstyle=2)
    k = keys(c.t, [(0, dict(bend=15, hp=13, side=2, hr=0, hy=0, twist=0, tx=.03, ty=.335, tz=.335, gx_=.155, gy=.36, gz_=.47, sq=0)), (.26, dict(tz=.268, ty=.33, gz_=.40, bend=20, hp=17, side=4, sq=.015), 'i'), (.50, dict(tx=.0, ty=.345, tz=.275, gx_=.17, gz_=.39, side=5)),
                   (.80, dict(tx=.005, ty=.37, tz=.47, gx_=.17, gy=.36, gz_=.45, bend=10, hp=4, side=0), 's'), (1.02, dict(tx=.004, ty=.31, tz=.60, gx_=.165, gy=.355, gz_=.52, bend=12, hp=2, hy=-4), 's'), (1.20, dict(hr=0, side=0, tx=.004, ty=.302, tz=.605, gx_=.165, gy=.355, gz_=.52, bend=10, hp=0)),
                   (1.46, dict(tx=.20, ty=.345, tz=.61, gx_=.245, gy=.265, gz_=.455, bend=-2, hp=-10, side=-5, hr=-9, hy=0), 'dw'), (1.75, dict(side=5, hr=9, hp=-7)), (2.10, dict(side=-5, hr=-9, hp=-9)), (2.45, dict(side=4, hr=7, hp=-4, tx=.19, tz=.585)), (2.85, dict(bend=8, hp=10, side=1, hr=0, tx=.06, ty=.36, tz=.45, gx_=.18, gy=.36, gz_=.53))], loop=T)
    J = _win(u, 1.25, 1.45, 2.45, 2.8); ch = math.sin(2 * math.pi * c.t / .34)
    k.update(crouch=.165 + .004 * J * ch, hipy=-.05, flx=-.15, frx=.15, fly=.22, fry=.22, flz=.022 + .035 * J * max(0, math.sin(2 * math.pi * c.t / .7)), frz=.022 + .035 * J * max(0, -math.sin(2 * math.pi * c.t / .7)), flp=-62 + 10 * J * ch, frp=-62 - 10 * J * ch, fla=22, fra=-22)
    _fx(c, k, _win(u, .82, .98, 1.14, 1.26), mo=.95, mc=.3, mw=.95, eo=.9, gz=-.4); _fx(c, k, _win(u, 1.18, 1.30, 2.45, 2.75), mo=0, mc=1.0, mw=.62 + .12 * ch, mx=.35 * math.sin(2 * math.pi * c.t / .68), blush=1.0); _fx(c, k, _win(u, 1.30, 1.42, 2.3, 2.5), eo=0, arc=1, bh=.6)
    k['sq'] += .018 * J * ch
    s = _Sk(c, k); p = V(-.012, .318, .292 + .004 * J * ch); Mm = rx(13) @ ry(-4 + k['side'] * .5); R = .158
    _grab(k, s, -1, p + Mm @ (norm(V(-.93, .10, -.33)) * (R + .038)), (-1, -.25, -.15)); H = V(k['gx_'], k['gy'], k['gz_']); _grab(k, s, 1, H, (1, -.35, -.25))
    f = c.fig(**k); dug = 1 if .5 < u else 1.
    _half_melon(b, c.W(p), c.M @ Mm, R, c.lod, dug)
    tip = c.W(k['tx'], k['ty'], k['tz']); d = norm(tip - f.hR); Ms = _fr(c.M @ V(0, .25, 1) if u > .7 else c.M @ V(0, 1, .4), d); Ms = _fr(np.cross(np.cross(d, Ms[:, 2]), d), d); sc = srgb('#D5DAE0')
    tube(b, np.stack([f.hR - d * .055, f.hR + (tip - f.hR) * .5, tip - d * .02]), .0095, sc, m=7, rough=.25); ell(b, tip, Ms, V(.030, .041, .012), sc, n=7, m=12, rough=.25)
    if .42 < u < 1.18: ell(b, tip + Ms[:, 2] * .018, Ms, V(.027, .031, .024) * min(1, (u - .42) / .08), srgb('#F58F80'), n=7, m=10, rough=.35)


@act('icecream_drop')
def icecream_drop(c):
    """冰淇淋掉了: 正要舔 -> 球滑下去 -> 愣住 -> 看看空筒 -> 左右瞄一眼，捡起来放回去 -> 又要舔"""
    b = c.buf; T = PERIOD['icecream_drop'] = 4.5; u = c.t % T; W = _win
    k = keys(c.t, [(0, dict(bend=0, hp=0, hy=-6, hr=-4, side=0, twist=0, crouch=.0, hx_=.20, hy_=.29, hz_=.53, tl=0, tf=4, lx=-.27, ly=.12, lz=.42, sq=0, gx=.4, hipx=0, hipy=0)),
                   (.42, dict(bend=7, hp=6, hy=-12, hr=-10, side=3, hx_=.145, hy_=.315, hz_=.555, tl=-10, tf=-2, lx=-.30, ly=.02, lz=.40)), (.62, dict(tl=20, tf=30, hp=10, bend=9)),
                   (.80, dict(tl=28, tf=38, hp=-5, bend=-3, hr=0, hx_=.21, hy_=.31, hz_=.52, lx=-.36, ly=.20, lz=.62, sq=-.03, hy=-5), 'o'), (1.04, dict(hp=20, bend=3, hy=4, tl=22, tf=16, lx=-.37, ly=.22, lz=.60, hx_=.30, hy_=.28, hz_=.47, crouch=.02, sq=0), 's'), (1.12, dict(crouch=.03)), (1.2, dict(crouch=0)),
                   (2.0, dict(hp=22, lx=-.31, ly=.18, lz=.48, bend=4, hx_=.30, hz_=.46, tl=20, tf=15, slump=0, hr=0, hy=5)), (2.22, dict(hp=4, hy=-16, tl=0, tf=6, bend=2, slump=.5, hr=-6, hx_=.25, hz_=.54)), (2.55, dict(hp=8, hy=-14, slump=.6, lz=.34, ly=.08, lx=-.25)), (2.66, dict(hy=30, hp=2, slump=.1, gx=-1), 'o'), (2.86, dict(hy=30, gx=-1)), (3.0, dict(hy=-28, gx=1), 'o'), (3.14, dict(hy=-28, gx=1, crouch=.0, bend=3, twist=0, hipy=0, hr=-3, tl=0, tf=6, hx_=.25, hz_=.53, hy_=.28)),
                   (3.42, dict(bend=47, crouch=.115, hipy=-.07, twist=-22, hp=-12, hy=6, hr=0, gx=0, hx_=.40, hy_=.20, hz_=.42), 's'), (3.52, dict(bend=48, crouch=.12)), (3.86, dict(bend=3, crouch=0, hipy=0, twist=0, hp=4, hy=-8, slump=0, hx_=.20, hy_=.31, hz_=.47, tl=0, tf=0), 'dw'), (4.12, dict(hz_=.455, hp=6, sq=.02)), (4.28, dict(hz_=.52, hp=-2, sq=0, gx=.4))], loop=T)
    fz = W(u, 1.12, 1.25, 2.0, 2.2); k['hr'] += 9 * ramp(u, 1.3, 1.95) * (1 - ramp(u, 2.0, 2.2)); k['lx'] += .008 * fz * math.sin(c.t * 41); k['lz'] += (.010 * math.sin(c.t * 36) - .03 * pulse(u - 1.45, 9, .3)) * fz; k['hz_'] += .007 * fz * math.sin(c.t * 38); k['bend'] += .7 * fz * math.sin(c.t * 33); k['crouch'] += .022 * pulse(u - 1.42, 9, .34); k['side'] += 3 * fz * math.sin((u - 1.2) * 3.6)
    k['swayf'] = osc(c.t, 1.1, 0, .15); G = V(.115, .395, .030); ub = c.lk
    _fx(c, k, W(u, .28, .42, .60, .72), mo=.55, mc=.9, mw=.7); _fx(c, k, W(u, .66, .78, 1.95, 2.2), eo=1.32, bh=1.7, ba=10, mc=-.3, mw=.45, mo=.85, gz=-.9, blush=.15); _fx(c, k, W(u, 2.05, 2.2, 2.52, 2.62), eo=.85, ba=28, bh=.3, mc=-1.1, mw=.7, mo=0, gz=-.1)
    _fx(c, k, W(u, 2.58, 2.66, 3.75, 3.9), eo=.95, ba=6, mc=.1, mw=.45, mo=0, gz=0); _fx(c, k, W(u, 3.86, 4.0, 4.4, 4.5), eo=.6, mc=1.2, mw=.75, mx=.5, mo=0)
    s = _Sk(c, k); P = V(k['hx_'], k['hy_'], k['hz_']); _grab(k, s, 1, P, (1, -.4, -.5)); A = rx(k['tf']) @ ry(k['tl']); up = A[:, 2]; r = .066; top = P + up * .118
    # 冰淇淋球在哪儿
    tG = 1.10; sl = V(.0, 1, 0)
    if u < .62 or u >= 4.02: S, sq, held = top, 0., 0
    elif u < .80: v = ease_in((u - .62) / .18); S, sq, held = top + (A @ V(-.01, .075, -.02)) * v, 0., 0
    elif u < tG: v = (u - .80) / (tG - .80); S0 = V(.13, .42, .66); S = V(lerp(S0[0], G[0], v), lerp(S0[1], G[1], v), lerp(S0[2], G[2], v * v)); sq, held = 0., 0
    elif u < 3.47: S = G * 1.; v = (u - tG) / .30; sq, held = (.50 - .20 * math.exp(-3 * v) * math.cos(v * 9)) if v < 3 else .50, 0
    else: S, sq, held = None, .50 * (1 - ramp(u, 3.47, 3.7)), 1
    if 3.16 < u < 4.22:   # 左手去捡、放回去
        g0 = G + V(-.035, -.01, .052); v = ramp(u, 3.52, 3.98); Lp = lerp(V(-.27, .10, .40), g0, ramp(u, 3.16, 3.46)) if u < 3.52 else bez(g0, g0 + V(-.05, .06, .25), top + V(-.20, .05, .16), top + V(-.062, .0, .062), 2 if v in (0, 1) else 3)[0 if v == 0 else -1] if v in (0, 1) else (lambda a, p0, p1, p2, p3: (1 - a)**3 * p0 + 3 * (1 - a)**2 * a * p1 + 3 * (1 - a) * a * a * p2 + a**3 * p3)(v, g0, g0 + V(-.05, .06, .25), top + V(-.20, .05, .16), top + V(-.062, .0, .062))
        if u > 4.02: Lp = lerp(Lp, V(-.27, .12, .42), ramp(u, 4.02, 4.22) * .8)
        _grab(k, s, -1, Lp, (-1, -.3, .1))
        if held and S is None: S = Lp + lerp(V(.035, .012, -.040), V(.062, .0, -.062), v)
    f = c.fig(**k); M = c.M @ A
    lathe(b, f.hR - M[:, 2] * .075, M, [(0, 0), (.0, .010), (.150, .050), (.160, .056), (.172, .055), (.172, .040), (.150, 0)], np.array([srgb('#C98B45')] * 2 + [srgb('#DDA65E')] * 3 + [srgb('#B97C3C')] * 2), m=16)
    if c.lod == 0:
        for i in range(4): a = i * math.pi / 2; h = np.linspace(.03, .148, 6); rr = .010 + h / .150 * .0405; tube(b, f.hR - M[:, 2] * .075 + h[:, None] * M[:, 2] + (np.cos(a + h * 9) * rr)[:, None] * M[:, 0] + (np.sin(a + h * 9) * rr)[:, None] * M[:, 1], .0026, srgb('#B0733A'), m=5)
    ice = lerp(c.col, V(1, .95, .88), .35); I = M if u < .62 or u > 4.02 else c.M
    ell(b, c.W(S) if held or sq == 0 else c.W(G + V(0, 0, r * (1 - sq) - .030)), I, V(r * (1 + sq * .75), r * (1 + sq * .75), r * (1 - sq)), ice, n=10, m=16, rough=.4)
    if c.lod < 2:
        if sq == 0: torus(b, c.W(S - (up if I is M else V(0, 0, 1)) * r * .45), I, r * .90, .015, ice * .97, n=16, m=6, rough=.4)
        w = W(u, tG, tG + .12, 3.40, 3.55)
        if w > 0:
            n = 26; a = np.linspace(0, 2 * math.pi, n, endpoint=False); rr = (.118 + .016 * np.sin(a * 3 + .7) + .012 * np.sin(a * 5 + 2) + .008 * np.sin(a * 2)) * w; h = np.array([[.0, 1.], [.010, .98], [.015, .90], [.018, .72], [.022, .40], [.024, .01]])
            b.add(np.concatenate([c.W(G - V(0, 0, .030)) + np.stack([np.cos(a) * rr * q, np.sin(a) * rr * q * .92, np.full(n, z)], 1) @ c.M.T for z, q in h]), grid_faces(6, n), ice * .93, rough=.25)
            for i, (x, y, q) in enumerate(((.135, .055, .017), (-.10, .10, .012), (.02, -.135, .013))): ell(b, c.W(G + V(x, y, -.027)), c.M, V(q * 1.2, q, q * .5) * w, ice * .95, n=5, m=8, rough=.3)
        v = (u - tG) / .38
        if 0 < v < 1:
            for i in range(6): a = i * 1.05; ell(b, c.W(G + V(math.cos(a) * .22 * v, math.sin(a) * .22 * v, .50 * v * (1 - v))), np.eye(3), V(1, 1, 1) * .015 * (1 - v), ice, n=5, m=7)


@act('swim_ring')
def swim_ring(c):
    """套着鸭子游泳圈在岸上练蛙泳: 划一下，蹬一下腿，仰头换气"""
    b = c.buf; T0 = 1.55; T = PERIOD['swim_ring'] = T0 * 2; u = c.t % T0; odd = int((c.t + T0 - 1.0) % T // T0)   # 两脚都着地时才换腿
    def K(t): return keys(t, [(0, dict(a=0, bend=17, hp=-16, crouch=-.004, hipy=.03, z=.012, up=1, sq=-.02)), (.34, dict(a=.06, bend=15, hp=-15, up=.92, z=.004)), (.72, dict(a=.55, bend=3, hp=-22, crouch=.02, hipy=0, up=.15, z=0, sq=0)), (.80, dict(up=0)), (1.02, dict(a=.80, bend=8, hp=-4, crouch=.065, hipy=-.02, sq=.035)), (1.16, dict(a=.86, crouch=.072, bend=11)), (1.40, dict(a=1.0, bend=17, hp=-15, crouch=-.004, hipy=.03, up=1, z=.02, sq=-.03), 'o')], loop=T0)
    k = K(c.t); k['a'] = 0. if u >= 1.40 else k['a']
    # 蛙泳划手: 前伸 -> 往两边划 -> 收到胸口 -> 前伸
    pts = [(0, (.150, .435, .635)), (.06, (.155, .43, .635)), (.30, (.40, .33, .625)), (.55, (.455, .11, .575)), (.72, (.31, .13, .52)), (.86, (.165, .235, .555)), (1.0, (.150, .435, .635))]
    v = k['a']; A = [np.interp(v, [q[0] for q in pts], [q[1][i] for q in pts]) for i in range(3)]
    kick = k['up']; sd, S = ('l', -1) if odd else ('r', 1); o = 'r' if odd else 'l'
    k.update({'f' + sd + 'x': S * lerp(.085, .11, kick), 'f' + sd + 'y': -.25 * kick, 'f' + sd + 'z': .115 * kick + .03 * math.sin(math.pi * min(kick, 1)), 'f' + sd + 'p': 58 * kick, 'f' + o + 'x': -S * lerp(.085, .035, kick), 'f' + o + 'p': 6 * kick})
    k['hipx'] = -S * .035 * kick; k['side'] = S * 4 * kick; k['hr'] = -S * 5 * kick; k['hy'] = S * 7 * kick * math.sin(2 * math.pi * u / T0 + .6); k['wind'] = .10 + .30 * kick; k['swayf'] = .3 * (1 - kick)
    _fx(c, k, _win(u, .42, .62, .82, 1.0), mo=.85, mc=.1, mw=.75, eo=1.15, bh=.9); _fx(c, k, _win(u, .92, 1.08, 1.28, 1.4) + _win(u, 0, .1, .3, .42), mo=0, mw=.5, mc=-.1, blush=1.)
    s = _Sk(c, k); _grab(k, s, -1, V(-A[0], A[1], A[2]), (-1, -.3, -.25)); _grab(k, s, 1, V(*A), (1, -.3, -.25)); f = c.fig(**k)
    k2 = K(c.t - .09); zl = -(k2['crouch'] - k['crouch']) * .8; n = f.lod   # 圈慢半拍
    C = f.Cs[len(f.Cs) // 3]; Mb = f.Rg @ rx(k2['bend'] * .7) @ ry(k['side'] * .5); p = f.W(C + V(0, .004, .005 + zl)); Y = srgb('#F6C945'); nn, mm = (30, 12) if n < 2 else (14, 7)
    aa = np.linspace(0, 2 * math.pi, nn + 1); st = (np.floor(np.arange(nn + 1) / (nn + 1) * 10) % 2)[:, None]; cc = np.repeat(np.where(st > 0, lerp(Y, V(1, 1, 1), .72), Y), mm, 0)
    X = (np.cos(aa)[:, None] * Mb[:, 0] + np.sin(aa)[:, None] * Mb[:, 1]); P = p + X * .240; Pm = (P[:, None] + np.cos(np.linspace(0, 2 * math.pi, mm, endpoint=False))[None, :, None] * X[:, None] * .078 + np.sin(np.linspace(0, 2 * math.pi, mm, endpoint=False))[None, :, None] * Mb[:, 2] * .074).reshape(-1, 3)
    b.add(Pm, grid_faces(nn + 1, mm)[:, ::-1], cc, rough=.28)
    wob = rx(-10 * (k2['bend'] - k['bend']) * .12) ; Md = Mb @ wob @ rx(-k['bend'] * .5); q = p + Mb @ V(0, .285, .035); hd = q + Md @ V(0, .045, .125)
    tube(b, np.stack([q - Mb[:, 2] * .04, q + Md @ V(0, .012, .04), q + Md @ V(0, .025, .085), hd]), np.array([.062, .046, .040, .045]), Y, m=12, rough=.28); ell(b, hd, Md, V(.060, .064, .057), Y, n=9, m=14, rough=.28)
    ell(b, hd + Md @ V(0, .066, -.010), Md, V(.034, .040, .012), srgb('#F08A2E'), n=7, m=12, rough=.3)
    if n < 2:
        for e in (-1, 1): ell(b, hd + Md @ V(e * .036, .046, .018), Md, V(.0095, .009, .012), INK, n=6, m=8, rough=.15)
        ell(b, p - Mb[:, 1] * .305 + Mb[:, 2] * .045, Mb @ rx(35), V(.05, .025, .055), Y, n=7, m=10, rough=.28)


@act('mosquito')
def mosquito(c):
    """拍蚊子: 眼珠跟着转 -> 啪一下拍空 -> 摊手看 -> 蚊子落在脸上 -> 给自己一巴掌"""
    b = c.buf; T = PERIOD['mosquito'] = 4.2; u = c.t % T; W = _win
    k = keys(c.t, [(0, dict(bend=4, hp=2, hy=0, hr=0, side=0, twist=0, crouch=.03, op=.21, cy=.31, cz=.56, tilt=0, sl=0, sq=0, hipx=0)), (.90, dict(crouch=.05, bend=6, op=.30, cy=.29, cz=.60)), (1.02, dict(op=.34, bend=1, crouch=.055, z=0, sq=0)),
                   (1.12, dict(op=.044, cy=.345, cz=.64, bend=11, crouch=.02, z=.035, sq=.02, hp=6), 'i'), (1.20, dict(z=0, op=.040, sq=0)), (1.65, dict(op=.041, bend=10, hp=10, crouch=.03, cz=.60, cy=.33)), (1.90, dict(op=.095, cz=.53, cy=.34, hp=20, bend=8, tilt=1), 's'), (2.45, dict(op=.10, hp=19, bend=8, tilt=1)),
                   (2.62, dict(hp=0, bend=0, hr=-5, hy=0, sl=0, side=0, twist=0, crouch=.02, hipx=0, sq=0, op=.17, cy=.28, cz=.50, tilt=.3)), (2.95, dict(sl=0, hr=-7, hy=6, twist=-10)), (3.12, dict(sl=1, hr=13, hy=9, side=5, twist=12, sq=.05, crouch=.035, hipx=.02), 'i'), (3.24, dict(hr=10, sq=0, side=3)), (3.55, dict(sl=1, hr=6, side=2)), (3.90, dict(z=0, sl=0, hr=0, hy=0, hp=0, side=0, twist=0, tilt=0, crouch=.03, hipx=0))], loop=T)
    k.setdefault('z', 0)
    s0 = _Sk(c, k); cheek = _loc(c, c.W(s0.face(.165, -.045, .012)))
    # 蚊子飞到哪
    def fly(t): return V(.17 * math.sin(t * 5.1) + .04 * math.sin(t * 13), .345 + .035 * math.cos(t * 7.3), .72 + .09 * math.sin(t * 3.7 + .5) + .02 * math.sin(t * 17))
    if u < 1.05: B = fly(u - .1)
    elif u < 2.35: v = ease_out((u - 1.05) / .22); w = ramp(u, 1.3, 2.35); th = 1.2 + 5.2 * w; B = lerp(fly(.95), V(.02, .30, 1.20), v); O = V(.36 * math.sin(th), .30 * math.cos(th) + .02, 1.17 - .33 * w); B = lerp(B, O, ramp(u, 1.3, 1.5)); B = lerp(B, cheek, ramp(u, 2.12, 2.35))
    elif u < 3.10: B = cheek
    else: B = lerp(cheek + V(.05, .03, .05), fly(-.1), ramp(u, 3.35, 4.2)); B = B + V(.10, .03, .30) * math.sin(math.pi * min((u - 3.10) / 1.1, 1))**.8 * 1.0
    d = B - s0.hc; look_ = s0.Mh.T @ d; e = W(u, 3.86, 4.0, 5, 6) + (1 - ramp(u, 1.1, 1.3))
    if e > 0: k['gx'] = 1.3 * e * np.clip(look_[0] / .20, -1, 1); k['gz'] = 1.1 * e * np.clip((look_[2] + .05) / .16, -1, 1); k['hy'] += -34 * e * B[0]; k['hr'] += 18 * e * B[0]; k['hp'] += -40 * e * (B[2] - .72)
    _fx(c, k, W(u, 1.04, 1.12, 1.2, 1.4), eo=0, arc=-.6, ba=-18, mc=-.2, mw=1.1, mo=.25, teeth=1.5); _fx(c, k, W(u, 1.55, 1.8, 2.35, 2.5), eo=1.0, gz=-1, gx=0, bd=1.0, mc=-.3, mw=.5, mo=0)
    _fx(c, k, W(u, 2.42, 2.54, 2.98, 3.08), eo=1.25, gx=1.25, gz=-.55, bh=1.2, mc=0, mw=.4, mo=.3); _fx(c, k, W(u, 3.06, 3.12, 3.55, 3.75), eo=0, arc=.7, ba=-22, bh=-.5, mc=-.8, mw=1.0, mo=.45, teeth=1.6, blush=1.2)
    s = _Sk(c, k); L = V(-k['op'], k['cy'], k['cz']); R = V(k['op'], k['cy'], k['cz']); ta = k['tilt']
    if k['sl'] > 0 or u > 2.7:
        v = k['sl']; hit = s.face(.200, -.055, .036); wind = V(.44, .26, .80); pre = ramp(u, 2.66, 2.94) * (1 - ramp(u, 3.6, 3.9)); R = lerp(R, wind, pre); R = lerp(R, hit, v)
        L = lerp(L, V(-.30, .06, .38), pre)
    _grab(k, s, -1, L, (-1, -.3, -.5 + .2 * ta)); _grab(k, s, 1, R, (1, -.1, -.45))
    k['sway'] = osc(c.t, .9, 0, .15); f = c.fig(**k)
    if .0 <= u - 1.12 < .22 or .0 <= u - 3.12 < .24:   # 拍的一下冒几道短线
        v = (u - (1.12 if u < 2 else 3.12)) / .23; q = (f.hL + f.hR) / 2 if u < 2 else f.hR
        if c.lod < 2:
            for i in range(7): a = i / 6 * math.pi * 1.1 - .05 * math.pi; dr = c.M @ V(math.cos(a), .15, math.sin(a)); r0, r1 = .085 + .10 * ease_out(v), .085 + .17 * ease_out(min(v * 1.5, 1)); tube(b, np.stack([q + dr * r0, q + dr * max(r1, r0 + .004)]), .0085 * (1 - v), srgb('#FFF1C4'), m=6, emit=.8)
    # 蚊子（画大一点才看得见）
    p = c.W(B + V(0, 0, k['z'])); dv = V(math.cos(u * 6), .3, .1) if u < 2.3 or u > 3.1 else V(-.6, -.2, 1); Mb = c.M @ _fr(V(-dv[2], 0, 1.01), dv); g = srgb('#26242C')
    ell(b, p, Mb, V(.0125, .024, .0125), g, n=6, m=8); ell(b, p + Mb[:, 1] * .026, Mb, V(.011, .011, .011), g, n=6, m=8)
    if c.lod < 2:
        tube(b, np.stack([p + Mb[:, 1] * .03, p + Mb[:, 1] * .056 - Mb[:, 2] * .012]), .0028, g, m=5)
        fl = 35 * math.sin(u * 95) if u < 2.35 or u > 3.1 else 38
        for sd in (-1, 1): Mw = Mb @ ry(-sd * fl); ell(b, p + Mw @ V(sd * .028, -.006, .012), Mw, V(.028, .013, .0025), srgb('#DDE8F4'), n=5, m=8, rough=.2, emit=.15)
        for sd in (-1, 1):
            for j in (-1, 1): tube(b, np.stack([p, p + Mb @ V(sd * .018, j * .012, -.004), p + Mb @ V(sd * .026, j * .020, -.026)]), .0021, g, m=4, cap=1)


# ---------------------------------------------------------------- 玩
_MIR = {'lx': ('rx', -1), 'ly': ('ry', 1), 'lz': ('rz', 1), 'lex': ('rex', -1), 'ley': ('rey', 1), 'lez': ('rez', 1), 'lsh': ('rsh', 1), 'flx': ('frx', -1), 'fly': ('fry', 1), 'flz': ('frz', 1), 'flp': ('frp', 1), 'fla': ('fra', -1)}
_MIR.update({b: (a, s) for a, (b, s) in list(_MIR.items())}); _MIR.update({n: (n, -1) for n in ('hipx', 'side', 'hr', 'hy', 'twist', 'gx', 'sway', 'mx')})


def _mir(d): return {_MIR.get(n, (n, 1))[0]: v * _MIR.get(n, (n, 1))[1] for n, v in d.items()}


GTR = 1.16   # 吉他整体放大


def _guitar(b, p, M, lod, body=srgb('#C9853F')):
    """木吉他。M: x 琴颈方向, y 琴面朝外, z 往上。p 是琴身中心"""
    p0, M0 = p, M; p, M = np.zeros(3), np.eye(3); b0, b = b, Buf(); dk = srgb('#5A3320'); xs = np.array([-.172, -.168, -.150, -.115, -.070, -.030, .000, .030, .070, .105, .130, .142, .145]); ws = np.array([.002, .045, .082, .108, .112, .096, .084, .083, .090, .083, .060, .030, .002])
    _slab(b, p, M, xs, ws, np.interp(ws, [0, .03, .06], [.014, .030, .036]), dk, m=26 if lod < 2 else 12, rough=.3); _slab(b, p + M[:, 1] * .009, M, xs * .955, ws * .93, np.interp(ws, [0, .03, .06], [.010, .026, .0315]), body, m=26 if lod < 2 else 12, rough=.3)
    q = p + M @ V(.012, .0405, 0); ell(b, q, M, V(.036, .0035, .036), srgb('#23150F'), n=6, m=16); 
    rbox(b, p + M @ V(.255, .030, 0), M, V(.27, .022, .034), dk, r=.008, rough=.35); rbox(b, p + M @ V(.425, .022, 0), M @ rx(0), V(.085, .020, .052), dk * 1.1, r=.008, rough=.35)
    if lod < 2:
        torus(b, q - M[:, 1] * .001, np.stack([M[:, 0], M[:, 2], M[:, 1]], 1), .042, .004, srgb('#F3E3BE'), n=20, m=5); rbox(b, p + M @ V(-.088, .043, 0), M, V(.018, .012, .070), dk, r=.004)
        for sd in (-1, 1):
            for i in (0, 1): ell(b, p + M @ V(.405 + .036 * i, .022, sd * .034), M, V(.008, .007, .011), srgb('#EFE6D2'), n=5, m=7)
        for i in range(4): z = (i - 1.5) * .0085; tube(b, np.stack([p + M @ V(-.088, .050, z), p + M @ V(.39, .043, z)]), .0014, srgb('#EFE9DA'), m=4, cap=0)
        for i in range(5): rbox(b, p + M @ V(.17 + .042 * i, .0415, 0), M, V(.0035, .003, .033), METAL, r=.001, q=1)
    d = b.d['clay']; b0.add((np.concatenate(d['P']) * GTR) @ M0.T + p0, np.concatenate(d['F']), np.concatenate(d['C'])[:, :3], rough=.32)


@act('guitar')
def guitar(c):
    """弹吉他: 跟着拍子扫弦、换把位，最后抡一个大圈砸下去"""
    b = c.buf; T = PERIOD['guitar'] = 2.4; u = c.t % T; _lk(c, scarfstyle=2); B = .6
    k = keys(c.t, [(0, dict(sl=.0, big=0, hr=-7, hipx=.02, side=2, bend=3, hp=9, crouch=.02, hy=16)), (.24, dict(hp=0, crouch=.0)), (.6, dict(sl=.0, hr=6, hipx=-.02, side=-3, hp=9, crouch=.02)), (.72, dict(sl=1)), (.84, dict(hp=0, crouch=0)), (1.2, dict(sl=1, hr=-7, hipx=.02, side=3, hp=9, crouch=.02, hy=16)), (1.32, dict(sl=.45)),
                   (1.42, dict(hp=0, crouch=0, big=0, bend=3, frp=0, frz=0)), (1.66, dict(big=1, bend=-9, hp=-14, hr=8, hy=4, side=-5, hipx=-.03, crouch=-.004, frz=.05, frp=-24), 's'), (1.90, dict(big=0, bend=13, hp=17, hr=-2, crouch=.05, side=3, hipx=.02, sl=.45, frz=0, frp=0, hy=12), 's'), (2.10, dict(bend=8, hp=11, crouch=.03, hr=-6)), (2.28, dict(sl=.0))], loop=T)
    k['flz'] = 0; tap = max(0, math.sin(2 * math.pi * (c.t / B + .25))); k['flp'] = -16 * tap; k['fla'] = 12; k['sway'] = osc(c.t, 1.2, 0, .3); k['twist'] = -6 + 2 * osc(c.t, 1.2)
    sing = max(0, math.sin(2 * math.pi * c.t / B)) ; _fx(c, k, .85 * (1 if u < 1.5 or u > 2.2 else 1 - _win(u, 1.5, 1.6, 2.1, 2.2)), mo=.15 + .55 * sing, mw=.75, mc=.5); _fx(c, k, _win(u, 1.5, 1.7, 2.05, 2.25), eo=0, arc=1, mo=.9, mc=.9, mw=1.0)
    s = _Sk(c, k); p = s.Ci + s.Mi @ V(.050, .222, -.155); X = norm(s.Mi @ V(-.93, .13, .34)); Yv = s.Mi @ V(.0, 1, .10); Z = norm(np.cross(X, Yv)); Yv = np.cross(Z, X); Z = Z if Z[2] > 0 else -Z; M = np.stack([X, Yv, Z], 1)
    nk = p + M @ V(lerp(.265, .365, k['sl']), .002 + .012 * abs(math.sin(math.pi * ramp(u, .6, .72))), -.012); _grab(k, s, -1, nk, (-.7, -.2, -1))
    st = math.cos(2 * math.pi * c.t / .3); H = p + M @ V(.012 + .01 * st, .094, .055 * st); G = V(.40, .24, .86); H = lerp(H, G, k['big']) + V(.10, .05, 0) * math.sin(math.pi * k['big']); _grab(k, s, 1, H, (1, -.15, .15))
    f = c.fig(**k); _guitar(b, c.W(p), c.M @ M, c.lod)
    if c.lod < 2:
        for i in range(3):
            v = (c.t / 1.8 + i / 3) % 1; q = c.W(-.36 - .10 * v + .03 * math.sin(v * 9 + i), .16, .62 + .52 * v); _note(b, q, .027 * math.sin(math.pi * v)**.6 + .0005, srgb('#FFD774') if i % 2 else lerp(c.col, V(1, 1, 1), .4), c.R(8 * math.sin(v * 8)), i == 1)


@act('dance')
def dance(c):
    """一个人跳舞: 顶胯指天，指地，再指天，收手转一圈，换一边"""
    T = PERIOD['dance'] = 4.0; u = c.t % T
    A = dict(rx=.40, ry=.10, rz=.865, rex=.6, rey=-.6, rez=-.6, lx=-.215, ly=.045, lz=.35, lex=-1, ley=-.5, lez=.1, hipx=-.055, side=13, twist=6, hr=9, hy=-16, hp=-8, crouch=.012, bend=-2, frx=.165, fry=.05, frp=28, frz=.05, flx=-.075, fly=0, flp=0, flz=0, sway=-.7, z=0, sq=0, mo=0.)
    A2 = dict(rx=-.10, ry=.33, rz=.34, rex=.9, rey=-.1, rez=.2, lx=-.235, ly=.03, lz=.37, lex=-1, ley=-.6, lez=.1, hipx=.045, side=-9, twist=24, hr=-7, hy=10, hp=10, crouch=.055, bend=11, frx=.12, fry=.03, frp=0, frz=0, sway=.5, sq=.02)
    G = dict(rx=.115, ry=.225, rz=.50, lx=-.115, ly=.225, lz=.46, rex=1, rey=.1, rez=-.2, lex=-1, ley=.1, lez=-.2, hipx=0, side=0, twist=-16, hr=0, hy=0, hp=2, crouch=.075, bend=6, frx=.07, fry=0, frp=0, frz=0, flx=-.07, fly=0, flp=0, flz=0, sway=0)
    S1 = dict(crouch=-.012, twist=8, bend=0, hp=-4, flp=30, frp=20, frz=.075, fry=-.05, frx=.03, flx=-.02, sway=.9, z=.02, sq=-.02)
    half = [(0., A, 'dw'), (.12, dict(crouch=.004, rz=.875)), (.42, A2, 's'), (.54, dict(crouch=.045)), (.86, A, 'dw'), (1.0, dict(crouch=.012)), (1.26, G, 's'), (1.48, S1, 'o'), (1.72, dict(crouch=0, sway=1.0))]
    ks = half + [(t + 2, _mir(d), *e) for t, d, *e in half]; k = keys(c.t, ks, loop=T); h = u % 2; sg = 1 if u < 2 else -1
    k['yaw'] = sg * 360 * smooth((h - 1.26) / .60); k['wind'] = .25 * _win(h, 1.35, 1.5, 1.75, 1.9); bt = abs(math.sin(math.pi * c.t / .5)); k['z'] = max(k['z'], 0)
    ar = 'r' if u < 2 else 'l'; w = max([math.sin(math.pi * min(max((h - a) / (b_ - a), 0), 1)) for a, b_ in ((.12, .42), (.54, .86))]); k[ar + 'y'] += .13 * w; k[ar + 'x'] += sg * .10 * w
    _toe(k); _fx(c, k, _win(h, 1.2, 1.35, 1.7, 1.9), eo=0, arc=1, mo=.2, mc=.9); _fx(c, k, _win(h, .80, .9, 1.1, 1.25) + _win(h, 1.92, 1.99, 3, 4) + (1 - ramp(h, .15, .3)), mo=.55, mc=.95, mw=.95, bh=.6)
    f = c.fig(**k)
    if c.lod < 2:
        for t0 in (.0, .86, 2.0, 2.86):
            v = (u - t0) / .40
            if 0 < v < 1:
                q = c.W((.40 if u < 2 else -.40), .10, .90)
                for i in range(3): a = math.radians(50 + 40 * i); star(c.buf, q + c.M @ V(math.cos(a) * (.06 + .11 * v) , 0, .05 + math.sin(a) * (.05 + .10 * v)), .024 * math.sin(math.pi * v)**.6 + .001, srgb('#FFD25E'), c.M @ ry(40 * v))


@act('music_walk')
def music_walk(c):
    """戴着耳机晃着走: 大摇大摆往前几步，按着耳机倒着退几步"""
    b = c.buf; T = PERIOD['music_walk'] = 4.0; u = c.t % T; cyc = .30; hc = lerp(c.col, V(.02, .02, .03), .15); _lk(c, hat='phones', hatc=hc)
    x = abs(((u / 2) % 2) - 1); x = 1 - x; x = x + .045 * math.sin(2 * math.pi * x) * -1; x = smooth(x) * .35 + x * .65; ph = 1.5 * x; back_ = ramp(u, 1.8, 2.15) * (1 - ramp(u, 3.62, 4.0))
    w = walk(ph + .30, cyc=cyc, lift=.085, arm=.17, bob=.030, width=.075); bt = math.cos(2 * math.pi * c.t / .5); b2 = math.sin(2 * math.pi * c.t / 1.)
    k = dict(w); k.update(y=cyc * 1.5 * (x - .5), bend=lerp(3, -9, back_), hp=6.5 * bt - 2 - 4 * back_, hr=9 * b2, side=w['side'] * 1.6 + 4 * b2 * back_, twist=w['twist'] * 2.6 + 6 * b2 * back_, crouch=w['crouch'] + .010 + .012 * bt, hipx=w['hipx'] * 2.0, sway=.45 * b2, swayf=.1 * bt, hy=w['twist'] * -1.2)
    k['lx'] = -.27 - .03 * abs(b2); k['rx'] = .27 + .03 * abs(b2); k['lz'] += .05; k['rz'] += .05
    s = _Sk(c, k)
    if back_ > 0:
        cup = s.hc + s.Mh @ V(s.hr[0] * 1.05 + .066, .012, -.030); _grab(k, s, 1, lerp(V(k['rx'], k['ry'], k['rz']), cup, back_) + V(.07, .06, 0) * math.sin(math.pi * back_), (1, -.35, -.35))
        sn = pulse(c.t + .1, .5, .22); _grab(k, s, -1, lerp(V(k['lx'], k['ly'], k['lz']), V(-.36, .20, .55 + .035 * b2 + .03 * sn), back_), (-1, -.4, -.6))
    _toe(k); _fx(c, k, .7 * back_, eo=0, arc=-1, mc=1.0, bh=.7); f = c.fig(**k)
    if c.lod < 2:
        for sd in (-1, 1): torus(b, f.hc + f.Mh[:, 0] * sd * (f.hrs[0] * 1.05 + .034), np.stack([f.Mh[:, 1], f.Mh[:, 2], f.Mh[:, 0]], 1), .036, .007, lerp(hc, V(1, 1, 1), .55), n=16, m=6)
        for i in range(4):
            v = (c.t / 1.7 + i / 4) % 1; sd = -1 if i % 2 else 1; q = f.hc + c.M @ V(sd * (.33 + .10 * v + .02 * math.sin(v * 10)), .02, .10 + .36 * v); _note(b, q, .028 * math.sin(math.pi * v)**.6 + .0005, lerp(c.col, V(1, 1, 1), .45) if i % 2 else srgb('#FFD774'), c.R(10 * math.sin(v * 7 + i)), i == 2)


def _fish(b, p, M, L, t, lod, col=srgb('#7FA6C4')):
    """小鱼。M 的 z 朝嘴（挂着的时候朝上）"""
    fl = .35 * math.sin(t * 26); n = 9; v = np.linspace(-1, 1, n); r = np.sqrt(np.maximum(1 - v**2, 1e-5)) * L * .34; cx = fl * L * .35 * np.minimum(v, 0)**2
    C = p + (v * L * .62)[:, None] * M[:, 2] + cx[:, None] * M[:, 1]; loft(b, C, r[:, None] * M[:, 0], (r * .55)[:, None] * M[:, 1], 12, col, rough=.25)
    q = C[0] + M[:, 1] * fl * L * .1; T_ = M @ rx(-20 * fl)
    for sd in (-1, 1): tube(b, np.stack([q + T_[:, 2] * L * .06, q - T_[:, 2] * L * .20 + T_[:, 0] * sd * L * .16, q - T_[:, 2] * L * .34 + T_[:, 0] * sd * L * .26]), np.array([.07, .10, .06]) * L, col * .75, m=7, flat=.35, hint=T_[:, 0], rough=.3)
    if lod < 2:
        for sd in (-1, 1): ell(b, p + M @ V(L * .10, sd * L * .165, L * .34), M, V(.10, .04, .10) * L, WHITE, n=5, m=8); ell(b, p + M @ V(L * .10, sd * L * .20, L * .35), M, V(.055, .03, .06) * L, INK, n=5, m=7)


@act('fishing')
def fishing(c):
    """钓鱼: 坐着打瞌睡 -> 漂一沉，惊醒猛拽，竿子弯成弓 -> 拽上来一条小不点 -> 对着它发愣 -> 小鱼挣脱跳回水里"""
    b = c.buf; T = PERIOD['fishing'] = 4.5; u = c.t % T; ox = .13; W = _win; pl = V(-.36, .38, .0)
    k = keys(c.t, [(0, dict(bend=9, hp=6, hy=8, hr=4, side=0, twist=8, el=33, az=164, rb=.0, gx_=.05, gy=.27, gz_=.33, hipy=0, flp=-8, z=0, sq=0)), (.95, dict(hp=24, hr=13, side=5, bend=15, el=29)), (1.16, dict(hp=20, hr=10, bend=13, el=30)),
                   (1.34, dict(hp=2, hr=0, bend=-2, side=0, el=33, rb=0, sq=-.03, z=.012), 'o'), (1.48, dict(bend=8, hp=8, z=0, sq=0, rb=.10, el=36, hy=9, twist=8, flp=-8, gx_=.05, gy=.28, gz_=.33, az=164)), (1.80, dict(bend=-20, hp=4, side=6, twist=2, el=60, az=170, rb=.30, gz_=.40, gy=.25, gx_=.07, hipy=-.02, flp=-30, hy=14), 'o'),
                   (2.05, dict(bend=-13, el=52, rb=.26, side=3)), (2.35, dict(bend=-26, el=66, rb=.34, side=7, gz_=.43, flp=-36, hp=8)), (2.50, dict(bend=-30, el=63, az=177, rb=-.10, hp=-6, gz_=.41, gx_=.01), 'o'), (2.78, dict(bend=4, el=43, rb=.05, side=0, gz_=.33, gy=.29, gx_=.0, flp=-8, hipy=0, hp=2, hy=17, twist=12), 's'), (3.02, dict(bend=8, hp=9, el=42, rb=.03, hr=0)), (3.45, dict(hr=-14, hp=10, hy=20, bend=9)),
                   (3.72, dict(rb=.05, hr=-13, hy=20, hp=10, el=41, bend=9)), (3.80, dict(rb=-.04, el=46, hr=0, hp=0), 'o'), (3.98, dict(rb=0, hp=22, hy=22, bend=14, slump=0)), (4.24, dict(slump=.4, bend=14, hp=14, el=36, hy=10, az=164, gx_=.05, gy=.27, gz_=.33, twist=8)), (4.45, dict(slump=0, bend=9, hp=6))], loop=T)
    pull = W(u, 1.5, 1.7, 2.38, 2.48); sh = math.sin(c.t * 62) * pull; k['bend'] += 1.2 * sh; k['el'] += 1.6 * math.sin(c.t * 49) * pull; k['hr'] += 2 * sh
    k.update(crouch=.090, fly=.17, fry=.15, flx=-.12, frx=.12, frp=k['flp'], x=ox, flz=.004, frz=.004, swayf=.2, wind=.2 * pull)
    _fx(c, k, W(u, .25, .7, 1.2, 1.3), eo=.10, arc=-1, mo=.22, mw=.5, mc=.1, bh=.4); _fx(c, k, W(u, 1.27, 1.34, 1.5, 1.6), eo=1.32, bh=1.6, mo=.6, mw=.5, mc=0); _fx(c, k, pull, eo=0, arc=-.7, ba=-22, bh=-.6, mc=-.4, mw=1.2, mo=.5, teeth=2.4, blush=1.2)
    _fx(c, k, W(u, 2.5, 2.6, 2.85, 3.0), eo=1.2, bh=1.2, mo=.6, mw=.7, mc=.5); _fx(c, k, W(u, 2.95, 3.1, 3.76, 3.82), eo=.50, gx=-1.2, gz=.1, bd=-1.2, mc=-.1, mw=1.1, mo=0); _fx(c, k, W(u, 3.80, 3.88, 4.1, 4.25), eo=1.2, bh=1.2, gz=-1, gx=-.6, mo=.4, mw=.5, mc=-.2)
    s = _Sk(c, k); el, az = k['el'] * R2, k['az'] * R2; d = V(math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)); P = V(k['gx_'], k['gy'], k['gz_']); _grab(k, s, 1, P, (1, -.5, -.4)); _grab(k, s, -1, P + d * .13 , (-1, -.3, -.5))
    st = c.W(ox, -.01, 0); stool(b, st, c.M, r=.125, h=.125, col=srgb('#8E7A62')); f = c.fig(**k)
    g = (f.hR); dw = norm(f.hL - f.hR); L = .66; tip0 = g + dw * L; dn = V(0, 0, -1.); tip = tip0 + (dn * .75 + norm(c.W(pl) - tip0) * .4) * k['rb']
    v = np.linspace(0, 1, 11)[:, None]; mid = g + dw * L * .62; path = (1 - v)**2 * (g - dw * .07) + 2 * v * (1 - v) * mid + v * v * tip; tube(b, path, np.linspace(.0155, .0065, 11), srgb('#A9793F'), m=8, rough=.4); tube(b, np.stack([g - dw * .08, g + dw * .04]), .017, srgb('#3A2C26'), m=8)
    # 水面、漂、线、小鱼
    wc = c.W(pl); lathe(b, wc, c.M, [(0, .150), (.016, .146), (.020, .132), (.010, .120), (.010, 0)], np.array([srgb('#8B8F96')] * 3 + [srgb('#3F7FA6')] * 2), m=26 if c.lod < 2 else 12, rough=.12)
    if c.lod < 2:
        a = (c.t / 1.1) % 1
        for r_, w_ in ((.03 + .08 * a, 1 - a),): torus(b, wc + V(0, 0, .010), np.eye(3), r_, .004 * w_ + .0004, srgb('#BFE0EE'), n=18, m=5)
    out = 2.46 < u < 3.80; nib = -.022 * pulse(u - 1.10, 9, .12) - .055 * ramp(u, 1.26, 1.34) * (1 - ramp(u, 4.0, 4.3)); bob = wc + V(0, 0, .024 + .006 * math.sin(c.t * 3.1) + nib)
    if out or u >= 3.80:
        fw = (u - 2.46); hang = lerp(.16, .27, ramp(fw, 0, .25)); sw = .5 * math.exp(-1.6 * fw) * math.sin(fw * 8.5) + .05 * math.sin(c.t * 5); e0 = lerp(wc, tip + V(0, 0, -.02), ramp(fw, 0, .10)); fp = tip + rz(c.yaw) @ V(math.sin(sw) * hang, .05 * math.sin(fw * 6), -math.cos(sw) * hang); fp = lerp(e0, fp, ramp(fw, .02, .22))
    if out: end = fp + V(0, 0, .045); _fish(b, fp - V(0, 0, .010), c.R(25 + 60 * math.sin(c.t * 2.2)) @ ry(12 * math.sin(c.t * 9)), .125, c.t, c.lod); ell(b, lerp(tip, end, .55), np.eye(3), V(.013, .013, .016), WHITE, n=6, m=8)
    elif u >= 3.80: end = lerp(lerp(tip, fp, .8), bob, ramp(u, 4.0, 4.35))
    else: end = bob
    tube(b, np.stack([tip, end]), .0030, srgb('#E9EEF2'), m=4, cap=0, emit=.15)
    if not out:
        for h, cc in ((0, srgb('#F2F0E8')), (.011, srgb('#F29A38'))): ell(b, end + V(0, 0, h), np.eye(3), V(.021, .021, .019), cc, n=7, m=10, rough=.3)
        cyl(b, end + V(0, 0, .02), end + V(0, 0, .055), .005, srgb('#F29A38'), m=6)
    if 3.80 <= u < 4.12:   # 小鱼翻个身跳回去
        v = (u - 3.80) / .30; p0 = tip + V(0, 0, -.27); q = lerp(p0, wc, min(v, 1)) + V(0, 0, .42 * v * (1 - v)); 
        if v < 1: _fish(b, q, c.R(40) @ ry(-60 - 170 * v), .125, c.t, c.lod)
    if c.lod < 2:
        for t0, am in ((1.34, .7), (2.46, 1.), (4.08, 1.)):
            v = (u - t0) / .42
            if 0 < v < 1:
                for i in range(7): a = i * .9; ell(b, wc + V(math.cos(a) * .12 * v, math.sin(a) * .12 * v, .02 + am * .9 * v * (1 - v)), np.eye(3), V(1, 1, 1.3) * .014 * (1 - v * .7), srgb('#CFE9F5'), n=5, m=7, rough=.1)


@act('basket_shot')
def basket_shot(c):
    """投篮: 拍两下，蹲，跳投，球空心进，落地握拳，球弹回手里"""
    b = c.buf; T = PERIOD['basket_shot'] = 3.4; u = c.t % T; W = _win; rb = .088; hp_ = V(-.405, .10, 1.36); tr, th, tf_, tc = 1.60, 2.16, 2.50, 2.92
    k = keys(c.t, [(0, dict(bend=8, hp=4, hy=0, hr=0, crouch=.03, z=0, twist=0, side=0, two=1, sho=0, flp=0, frp=0, flz=0, frz=0, sq=0, rx=.10, ry=.33, rz=.46, lx=-.10, ly=.33, lz=.46, fist=0, hipx=0)), (.18, dict(two=0, crouch=.045, bend=14, hp=12, hy=-14, twist=-8)), (.55, dict(crouch=.05)), (.95, dict(crouch=.05, bend=14, hp=12, hy=-12, two=0, twist=-8, lx=-.26, ly=.22, lz=.44)),
                   (1.18, dict(two=1, crouch=.035, bend=8, hp=2, hy=6, twist=0)), (1.36, dict(crouch=.115, bend=24, hp=-10, hy=14, sq=.03, two=1, z=0, flp=0, frp=0, flz=0, frz=0, sho=0, side=0, hr=0, lx=-.10, ly=.33, lz=.46)), (1.56, dict(sho=1, two=0, crouch=-.015, z=.14, bend=-4, hp=-12, hy=20, hr=-4, flp=42, frp=42, flz=.03, frz=.03, sq=-.03, lx=-.24, ly=.28, lz=.70, side=-3), 'o'), (1.68, dict(z=.155)), (1.86, dict(z=0, crouch=.05, flp=0, frp=0, flz=0, frz=0, sq=.02, lx=-.31, ly=.18, lz=.52, sho=1), 'i'), (2.02, dict(crouch=.01, sq=0, hp=-16, hy=24)), (2.18, dict(sho=1, crouch=.02, hp=-10)),
                   (2.34, dict(sho=0, fist=0, two=0, lx=-.33, ly=.20, lz=.58, crouch=.075, bend=16, hp=10, hy=10, side=4, twist=0, hr=0)), (2.48, dict(fist=1, crouch=.0, bend=-4, hp=-6, side=-4, twist=10, hy=12, hr=-6), 'dw'), (2.66, dict(fist=.6, crouch=.03, hp=4, hr=0)), (2.86, dict(fist=0, two=1, crouch=.045, bend=13, hp=10, hy=0, twist=0, side=0, lx=-.10, ly=.34, lz=.44)), (3.02, dict(crouch=.06))], loop=T)
    k['swayf'] = osc(c.t, .7, 0, .2); s = _Sk(c, k); z = k['z']
    # 球在哪（局部）
    def drib(v): return V(.235, .30, rb + (.46 - rb) * (1 - (1 - abs(2 * v - 1))**1.7))
    hold = V(0, .345, .47 - .5 * (k['crouch'] - .03)); over = V(.265, .235, 1.085 + z)
    if u < .18: Bp = lerp(hold, drib(0), ramp(u, .02, .18))
    elif u < 1.02: Bp = drib(((u - .18) / .42) % 1)
    elif u < 1.20: Bp = lerp(drib(1), hold, ramp(u, 1.02, 1.20))
    elif u < 1.37: Bp = lerp(hold, V(.05, .34, .40), ramp(u, 1.2, 1.37))
    elif u < tr: v = ((u - 1.37) / (tr - 1.37))**1.25; Bp = (1 - v)**2 * V(.05, .34, .40) + 2 * v * (1 - v) * V(.30, .44, .72) + v * v * over
    elif u < th: v = u - tr; q0 = V(.265, .235, 1.085 + .152); vz = (hp_[2] + .06 - q0[2] + 4.9 * (th - tr)**2) / (th - tr); w = v / (th - tr); Bp = V(lerp(q0[0], hp_[0], w), lerp(q0[1], hp_[1], w), q0[2] + vz * v - 4.9 * v * v)
    elif u < tf_: v = (u - th) / (tf_ - th); Bp = V(hp_[0], hp_[1], lerp(hp_[2] + .06, rb, v * .55 + v * v * .45))
    elif u < tc: v = (u - tf_) / (tc - tf_); Bp = V(lerp(hp_[0], hold[0], v), lerp(hp_[1] + .06 * math.sin(math.pi * v), hold[1], v), lerp(rb, hold[2], v) + .95 * v * (1 - v))
    else: Bp = hold + V(0, 0, -.03 * pulse(u - tc, 9, .24))
    two, sho = k['two'], k['sho']; R = V(.10, .33, .46); hr_ = rb + .036
    if u < 1.02 and two < .9: q = drib(0); hz = max(Bp[2] + hr_, .47) if Bp[2] > .30 else .50 - .06 * W(u, 0, .1, .2, .3); R = V(.235, .295, hz)
    sideR = Bp + V(hr_ * .88, -.03, -.045); under = Bp + norm(V(.10, -.35, -1)) * hr_
    if .9 < u < tc + 9 or two > .5: R = lerp(R, sideR, two) if u < 1.36 or u > 2.8 else R
    if 1.36 <= u < tr: R = lerp(sideR, under, ramp(u, 1.36, 1.50))
    if tr <= u < 2.34: R = V(.285, .29, .985 + z - .025 * ramp(u, tr, tr + .15)); R = lerp(R, V(.30, .22, .55), ramp(u, 2.12, 2.34))
    if 2.30 <= u < 2.95: R = lerp(V(.30, .22, .55), V(.33, .20, .74), k['fist']); R = lerp(R, sideR, ramp(u, 2.72, tc))
    Lh = lerp(V(k['lx'], k['ly'], k['lz']), Bp + V(-hr_ * .88, -.03, -.045), two)
    if tr > u >= 1.36: Lh = lerp(Bp + V(-hr_ * .88, -.03, -.045), V(-.24, .28, .70), ramp(u, 1.40, 1.50))
    fo = W(u, tr - .1, tr + .05, 2.5, 2.7); k['gz'] = c.face.get('gz', 0) * (1 - fo) + fo * np.clip((Bp[2] - .95) / .35, -1, 1.1); k['gx'] = c.face.get('gx', 0) * (1 - fo) - fo * .8
    _fx(c, k, W(u, 1.2, 1.4, 2.10, 2.2), eo=1.1, ba=-10, mc=.0, mw=.5, mo=.12); _fx(c, k, W(u, 2.16, 2.28, 2.7, 2.9), eo=0, arc=1, mo=.8, mc=1, mw=1.0, bh=.6)
    zz = V(0, 0, z); _grab(k, s, 1, R - zz, (1, -.2, -.35)); _grab(k, s, -1, Lh - zz, (-1, -.2, -.35)); f = c.fig(**k)
    O = srgb('#E08A3A'); ball = c.W(Bp); a = (c.t * 300 if u < tr else (u - tr) * -520); Mb = c.M @ rz(20) @ rx(a if not (1.0 < u < tr or u > tc) else 30); ell(b, ball, Mb, V(rb, rb, rb), O, n=13 if c.lod < 2 else 8, m=20 if c.lod < 2 else 10, rough=.5)
    if c.lod < 2:
        dk = srgb('#4A2A18')
        for Mt in (Mb, Mb @ rx(90), Mb @ ry(90)): torus(b, ball, Mt, rb * .985, .0042, dk, n=24, m=5)
    # 篮筐
    H = c.W(hp_); n = c.lod; wh = srgb('#EDEFF2'); bx = c.W(hp_ + V(-.145, 0, .10)); rbox(b, bx, c.M, V(.018, .30, .24), wh, r=.007); rbox(b, bx + c.M[:, 0] * .006, c.M, V(.016, .13, .10), lerp(c.col, V(0, 0, 0), .1), r=.004); rbox(b, bx + c.M[:, 0] * .009, c.M, V(.016, .105, .076), wh, r=.004)
    cyl(b, c.W(hp_[0] - .165, hp_[1], 0), c.W(hp_[0] - .165, hp_[1], hp_[2] + .06), .017, srgb('#5C6672'), m=9); cyl(b, c.W(hp_[0] - .165, hp_[1], 0), c.W(hp_[0] - .165, hp_[1], .03), .075, srgb('#5C6672'), m=16)
    torus(b, H, c.M, .112, .0085, srgb('#F0A53C'), n=26 if n < 2 else 12, m=7); cyl(b, H - c.M[:, 0] * .112, H - c.M[:, 0] * .150, .010, srgb('#F0A53C'), m=6)
    if n < 2:
        sw = W(u, th - .02, th + .05, th + .12, th + .4); wb = sw * math.sin((u - th) * 28); ln = .135 + .03 * wb; rn = .070 + .022 * sw * (1 - (u - th) * 2 if u > th else 1)
        for i in range(8):
            for sd in (-1, 1): a0 = i * math.pi / 4; tube(b, H + np.array([[math.cos(a0 + sd * j * .39) * lerp(.108, rn, j / 2), math.sin(a0 + sd * j * .39) * lerp(.108, rn, j / 2), -ln * j / 2] for j in range(3)]) @ c.M.T, .0030, WHITE, m=4, cap=0)


# ---------------------------------------------------------------- 运动
def _loopcurve(pts, n=96):
    """闭合的平滑曲线查找表。pts=[(相位0..1, 值...), ...]"""
    a = np.array(pts, float); t = np.r_[a[-2:, 0] - 1, a[:, 0], a[:2, 0] + 1]; v = np.concatenate([a[-2:, 1:], a[:, 1:], a[:2, 1:]]); m = np.gradient(v, t, axis=0); q = np.linspace(0, 1, n + 1); i = np.clip(np.searchsorted(t, q, 'right') - 1, 0, len(t) - 2)
    h = (t[i + 1] - t[i])[:, None]; x = ((q - t[i])[:, None]) / h; return (2 * x**3 - 3 * x**2 + 1) * v[i] + (x**3 - 2 * x**2 + x) * h * m[i] + (-2 * x**3 + 3 * x**2) * v[i + 1] + (x**3 - x**2) * h * m[i + 1]


_RUN = _loopcurve([(0, .105, 0, -10), (.18, -.01, 0, 2), (.36, -.125, .005, 34), (.54, -.165, .150, 68), (.72, -.02, .150, 34), (.88, .13, .075, -4)])   # 相位, y, z, 脚尖


def _runleg(q): x = (q % 1) * 96; i = int(x); return lerp(_RUN[i], _RUN[i + 1], x - i)


@act('jog')
def jog(c):
    """跑步: 跑着跑着蔫了，胳膊耷拉、仰着头喘，甩甩脑袋又来劲"""
    b = c.buf; P = .56; T = PERIOD['jog'] = P * 7; u = c.t % T; ph = c.t / P; e = _win(u, 1.55, 2.15, 2.75, 3.02); g = _win(u, 2.80, 3.05, 3.5, 3.9); s2 = math.sin(2 * math.pi * ph); hop = math.cos(4 * math.pi * (ph - .43))
    k = dict(bend=lerp(10, -3, e) + 3 * g, hp=lerp(-4, -17, e) + 4 * hop, hr=lerp(2.5, 9, e) * math.sin(2 * math.pi * ph + .4), side=lerp(3, 7, e) * math.sin(2 * math.pi * ph + .2), twist=lerp(-13, -7, e) * math.sin(2 * math.pi * ph + .3), hy=lerp(5, 3, e) * s2 + 26 * _win(u, 2.72, 2.82, 3.0, 3.12) * math.sin((u - 2.72) * 24), hipx=.016 * math.sin(2 * math.pi * ph), slump=.55 * e)
    z = lerp(.040, .014, e) * max(0, hop) ; k['z'] = z; k['crouch'] = lerp(.022, .045, e) - lerp(.030, .012, e) * hop; k['sq'] = -.018 * hop
    for a, sd, d in (('l', -1, 0.), ('r', 1, .5)):
        q = _runleg(ph + d); st = 1 if (ph + d) % 1 < .37 else 0; am = lerp(1, .62, e) + .15 * g
        k.update({'f' + a + 'x': sd * .072, 'f' + a + 'y': q[0] * lerp(1, .8, e), 'f' + a + 'z': max(q[1] * am, .108 * math.sin(max(q[2] * am, 0) * R2)) - z * st, 'f' + a + 'p': q[2] * am})
        sw = -math.sin(2 * math.pi * (ph + d) + 1.0) * -sd * (1 if d == 0 else -1) * -1; sw = math.sin(2 * math.pi * (ph + d) - .75)
        up = V(sd * (.235 - .03 * sw), .115 + .135 * sw, .485 + .065 * sw); dn_ = V(sd * (.265 + .02 * s2), .04 + .06 * sw, .285 + .02 * abs(sw)); H = lerp(up, dn_, e); k.update({a + 'x': H[0], a + 'y': H[1], a + 'z': H[2] + z, a + 'ex': sd * .7, a + 'ey': -1., a + 'ez': -.25})
    k.update(wind=lerp(.42, .10, e) + .10 * hop, sway=.3 * s2, swayf=-.2)
    br = max(0, math.sin(2 * math.pi * ph / 2)); _fx(c, k, .7 * (1 - e) * (1 - g), mo=.10 + .32 * br, mw=.7, blush=.9); _fx(c, k, e, eo=.34, ba=20, bh=.6, mc=-.2, mw=.95, mo=.6 + .4 * br, blush=1.2); _fx(c, k, g, eo=1.1, ba=-16, mc=.6, mo=.0, mw=.8)
    f = c.fig(**k); H, hc, hr = f.Mh, f.hc, f.hrs
    if not c.lk['hat']:
        z0 = .52; r = math.sqrt(1 - z0 * z0); a = np.linspace(0, 2 * math.pi, 27 if c.lod < 2 else 13); col = lerp(c.col, V(1, 1, 1), .35)
        for dz, cc in ((0, col), (.055, WHITE), (-.055, WHITE)):
            rr = math.sqrt(1 - (z0 + dz * 1.0)**2); tube(b, hc + H[:, 2] * (z0 + dz) * hr[2] + (np.cos(a) * rr * hr[0] * 1.012)[:, None] * H[:, 0] + (np.sin(a) * rr * hr[1] * 1.012)[:, None] * H[:, 1], .019 if dz == 0 else .009, cc, m=8, cap=0, hint=H[:, 2])
            if c.lod == 2: break
    if c.lod < 2:
        for i in range(4):
            v = (c.t / .62 + i / 4) % 1; sd = 1 if i % 2 else -1; ell(b, hc + H @ V(sd * (.20 + .17 * v), -.06 - .08 * v, .20 + .35 * v * (1 - v) - .10 * v), np.eye(3), V(1, 1, 1.3) * .0145 * (1 - v * .7), SWEAT, n=6, m=7, rough=.1, emit=.1)
        for i in range(3):   # 脚后跟带起来的小灰
            v = (ph + i / 3) % 1; ell(b, c.W((-1)**i * .075, -.20 - .16 * v, .02 + .05 * v), np.eye(3), V(1, 1, .8) * .034 * math.sin(math.pi * v) + 1e-4, WHITE, n=6, m=8)


def _dumb(b, p, X, col, lod):
    X = norm(X); m = 18 if lod < 2 else 9; cyl(b, p - X * .10, p + X * .10, .013, METAL, m=8, rough=.3)
    for sd in (-1, 1):
        cyl(b, p + X * sd * .058, p + X * sd * .088, .086, col, m=m, bev=.10, rough=.35); cyl(b, p + X * sd * .088, p + X * sd * .112, .064, col * .75, m=m, bev=.12, rough=.35)


@act('dumbbell')
def dumbbell(c):
    """举哑铃: 蹲一下提到肩上，咬牙往上顶，两只手一高一低直哆嗦，撑不住砸下来，喘"""
    b = c.buf; T = PERIOD['dumbbell'] = 3.8; u = c.t % T; W = _win
    k = keys(c.t, [(0, dict(bend=4, hp=4, crouch=.01, ax=80, lx=-.305, ly=.05, lz=.30, rx=.305, ry=.05, rz=.30, side=0, hr=0, z=0, sq=0, hipx=0, slump=.2, hy=0)), (.30, dict(bend=17, hp=2, crouch=.075, lx=-.30, ly=.10, lz=.205, rx=.30, ry=.10, rz=.205, ax=70, slump=0, sq=.02)),
                   (.58, dict(bend=-6, hp=-5, crouch=-.005, lx=-.355, ly=.17, lz=.60, rx=.355, ry=.17, rz=.62, ax=0, sq=-.02), 'dw'), (.88, dict(crouch=.075, bend=2, lz=.555, rz=.565, sq=.03, hp=2, side=0, hr=0)), (1.22, dict(crouch=.02, bend=-5, rx=.40, ry=.07, rz=.86, lx=-.385, ly=.13, lz=.72, side=-6, hr=-6, hp=-4, sq=0), 'o'),
                   (1.75, dict(rz=.935, lx=-.40, ly=.07, lz=.86, side=-3, crouch=.0, hp=-9, hipx=.02)), (2.15, dict(rz=.91, lz=.935, side=4, hr=6, hipx=-.02, bend=-7)), (2.42, dict(rz=.935, lz=.925, side=0, hr=0, hipx=0, crouch=-.01, hp=-10)), (2.64, dict(rx=.375, ry=.18, rz=.56, lx=-.375, ly=.18, lz=.56, crouch=.06, bend=4, hp=6, ax=0, slump=0, sq=0), 'i'),
                   (2.86, dict(rx=.32, ry=.09, rz=.215, lx=-.32, ly=.09, lz=.215, crouch=.10, bend=20, hp=12, ax=65, sq=.03), 'i'), (3.02, dict(crouch=.055, sq=0, rz=.26, lz=.26)), (3.18, dict(bend=17, slump=.7, hp=14, crouch=.05, ax=78, rx=.305, lx=-.305)), (3.42, dict(bend=11, slump=.4, hp=6, crouch=.03)), (3.62, dict(bend=13, slump=.6, hp=12))], loop=T)
    st = W(u, 1.0, 1.4, 2.42, 2.55); q = lambda f_, p=0.: math.sin(c.t * f_ + p) * st
    k['rx'] += .007 * q(71); k['lx'] += .007 * q(64, 1); k['rz'] += .011 * q(58); k['lz'] += .011 * q(67, 2); k['bend'] += 1.0 * q(73); k['hr'] += 1.6 * q(61); k['crouch'] += .005 * q(55)
    k.update(flx=-.125, frx=.125, fla=16, fra=-16, swayf=.2 + .3 * W(u, 2.5, 2.8, 2.9, 3.2), lex=-1, ley=-.2, lez=-.5, rex=1, rey=-.2, rez=-.5); k['fla'] += 5 * q(52); k['fra'] += 5 * q(49)
    _fx(c, k, W(u, .75, 1.0, 2.45, 2.6), eo=0, arc=-.7, ba=-24, bh=-.6, mc=-.5, mw=1.25, mo=.5, teeth=2.6, mwob=.8, blush=1.4); _fx(c, k, W(u, 2.55, 2.68, 2.8, 2.95), eo=1.2, bh=1, mo=.5, mw=.5, mc=0); br = max(0, math.sin((u - 2.95) * 2 * math.pi / .5)); _fx(c, k, W(u, 2.9, 3.05, 3.6, 3.75), eo=.5, ba=18, mc=-.1, mw=.8, mo=.35 + .5 * br, blush=1.2)
    f = c.fig(**k); col = lerp(c.col, srgb('#30343C'), .55); a = k['ax'] * R2
    for h, sd in ((f.hL, -1), (f.hR, 1)): _dumb(b, h, c.M @ V(sd * math.cos(a), math.sin(a), .0), col, c.lod)
    if c.lod < 2:
        for i in range(4):
            v = (c.t / .6 + i / 4) % 1; am = max(st, 0); sd = 1 if i % 2 else -1
            if am > .05: ell(b, f.hc + f.Mh @ V(sd * (.14 + .14 * v), .03, .25 + .28 * v * (1 - v) - .02 * v), np.eye(3), V(1, 1, 1.3) * .0145 * am * (1 - v * .6), SWEAT, n=6, m=7, rough=.1, emit=.1)


@act('yoga')
def yoga(c):
    """单脚站: 闭眼合十稳稳的 -> 两臂展开 -> 脚腕打晃 -> 抡胳膊蹦两下 -> 站住了，装没事接着闭眼"""
    b = c.buf; T = PERIOD['yoga'] = 4.5; u = c.t % T; W = _win
    P0 = dict(lx=-.050, ly=.215, lz=.50, rx=.050, ry=.215, rz=.50); UP = dict(lx=-.40, ly=.05, lz=.84, rx=.40, ry=.05, rz=.84)
    k = keys(c.t, [(0, dict(**P0, pr=1, side=0, bend=0, hipx=-.045, hp=3, hr=0, hy=0, twist=0, frx=.055, fry=.13, frz=.135, frp=22, z=0, crouch=-.004, sx=0, flx=-.045, flp=0, flz=0)), (.45, dict(**P0, pr=1, hp=5)), (1.05, dict(**UP, pr=0, hp=-4, bend=-3, crouch=-.012, frz=.15)), (1.45, dict(**UP, side=2, hipx=-.045, hr=0, bend=-2, crouch=-.012, frx=.055)),
                   (1.70, dict(side=8, hipx=-.02, hr=-6, rx=.44, rz=.66, lx=-.38, lz=.90, frx=.08)), (1.92, dict(side=-13, hipx=-.075, hr=9, rx=.40, rz=.94, lx=-.46, lz=.50, frx=.12, frz=.17, bend=4), 's'), (2.14, dict(side=17, hipx=.0, hr=-11, rx=.47, rz=.42, lx=-.36, lz=.96, frx=.17, frz=.12, bend=-5, z=0, crouch=.02, sx=0)),
                   (2.30, dict(z=.055, sx=.035, crouch=-.01), 'o'), (2.42, dict(z=0, side=-15, hipx=-.08, hr=10, rx=.38, rz=.96, lx=-.47, lz=.40, bend=10, crouch=.045, frx=.13, frz=.18), 's'), (2.58, dict(z=.045, sx=.0, crouch=0), 'o'), (2.70, dict(z=0, side=11, hipx=-.02, hr=-7, rx=.47, rz=.50, lx=-.38, lz=.86, bend=-3, crouch=.05), 'i'),
                   (2.95, dict(side=-5, hipx=-.055, hr=3, rx=.44, rz=.66, lx=-.45, lz=.58, bend=3, crouch=.02, frx=.08, frz=.15)), (3.2, dict(side=1, hipx=-.045, hr=0, rx=.44, rz=.60, lx=-.44, lz=.60, bend=0, crouch=.0, hp=2, hy=0)), (3.42, dict(rx=.44, rz=.60, lx=-.44, lz=.60, ly=.05, ry=.05, hy=16, pr=0)), (3.62, dict(hy=-14)), (3.95, dict(**P0, pr=1, hy=0, hp=2, crouch=-.004, frx=.055, fry=.13, frz=.135, bend=0, side=0))], loop=T)
    wb = W(u, 1.35, 1.75, 2.8, 3.2); k['fla'] = 6 + 9 * wb * math.sin(c.t * 24); k['side'] += .9 * math.sin(c.t * 2.9) + 1.5 * wb * math.sin(c.t * 21); k['bend'] += .7 * math.sin(c.t * 1.9); k['x'] = k['sx']; k['frp'] += 8 * math.sin(c.t * 2.3); k['fra'] = -8; k['sway'] = -k['side'] * .05; k['hipx'] += .004 * math.sin(c.t * 3.3)
    calm = 1 - W(u, 1.42, 1.62, 3.78, 4.0); _fx(c, k, calm, eo=0, arc=-1, mc=.7, mo=0, bh=.5, ba=0); _fx(c, k, W(u, 1.48, 1.68, 2.8, 3.05), eo=1.3, bh=1.4, ba=14, mc=-.2, mo=.65, mw=.7, blush=.3); _fx(c, k, W(u, 3.2, 3.35, 3.7, 3.85), eo=.9, bh=.3, mc=.3, mw=.45, mo=0); k['gx'] = lerp(k.get('gx', c.face.get('gx', 0)), -k['hy'] / 14, W(u, 3.2, 3.38, 3.65, 3.8))
    s = _Sk(c, k); pr = k['pr']
    for a, sd in (('l', -1), ('r', 1)): k[a + 'ex'] = sd * lerp(.8, .55, pr); k[a + 'ey'] = lerp(-.6, .1, pr); k[a + 'ez'] = lerp(-.3, -1., pr)
    f = c.fig(**k); mat = lerp(c.col, V(1, 1, 1), .18); rbox(b, c.W(0, .02, .006), c.M, V(.50, .74, .013), mat, r=.006, rough=.8)
    if c.lod < 2:
        for sd in (-1, 1): rbox(b, c.W(0, .02 + sd * .33, .0085), c.M, V(.47, .012, .012), mat * .8, r=.004, q=1)
        for t0 in (2.42, 2.70):
            v = (u - t0) / .3
            if 0 < v < 1:
                for i in range(4): a = i * 1.57 + .7; ell(b, c.W(-.045 + math.cos(a) * (.08 + .10 * v), .02 + math.sin(a) * (.10 + .08 * v), .03 + .03 * v), np.eye(3), V(1, 1, .7) * .026 * (1 - v), WHITE, n=5, m=7)


@act('stretch')
def stretch(c):
    """伸懒腰: 蔫着 -> 缩一下 -> 踮脚往上够，打个大哈欠直哆嗦 -> 左右抻 -> 一下松掉 -> 揉眼睛"""
    T = PERIOD['stretch'] = 4.3; u = c.t % T; W = _win
    k = keys(c.t, [(0, dict(slump=.55, bend=9, hp=13, hr=5, side=2, crouch=.03, lx=-.245, ly=.04, lz=.265, rx=.245, ry=.04, rz=.265, hipx=.015, hy=0, tp=0, sq=0, ru=0, twist=0)), (.48, dict(slump=.4, bend=16, hp=16, hr=0, side=0, crouch=.055, lx=-.17, ly=.235, lz=.47, rx=.17, ry=.235, rz=.47, sq=.03, hipx=0, tp=0)),
                   (1.02, dict(slump=-.5, bend=-15, hp=-15, crouch=-.02, lx=-.375, ly=.0, lz=.92, rx=.375, ry=.0, rz=.92, tp=26, sq=-.035, side=0, twist=0), 'o'), (1.30, dict(side=0, bend=-17, hr=0, hipx=0, twist=0)), (1.66, dict(side=17, hr=8, twist=-8, hipx=-.04, rx=.49, rz=.72, lx=-.22, lz=1.0, ly=-.02, tp=20)), (1.86, dict(side=18, hr=9)), (2.22, dict(side=-17, hr=-8, twist=8, hipx=.04, rx=.22, rz=1.0, ry=-.02, lx=-.49, lz=.72, tp=24, bend=-12)), (2.44, dict(side=-18, hr=-9, tp=26, rx=.24, lx=-.49, slump=-.5, hp=-16, crouch=-.02, sq=-.035)),
                   (2.72, dict(side=0, hr=0, twist=0, hipx=0, slump=.6, bend=13, hp=12, crouch=.07, lx=-.37, ly=.10, lz=.37, rx=.37, ry=.10, rz=.37, tp=0, sq=.03), 'i'), (2.92, dict(lx=-.23, ly=.06, lz=.27, rx=.25, ry=.08, rz=.30, crouch=.02, sq=0, slump=.5, bend=7, hp=8), 'o'), (3.02, dict(ru=0)), (3.24, dict(ru=1, hr=8, hp=9, hy=6, side=3)), (3.80, dict(ru=1, hr=10, hp=10, hy=5, side=3)), (4.06, dict(ru=0, hy=0))], loop=T)
    tr = W(u, .85, 1.1, 2.42, 2.6); q = lambda f_: math.sin(c.t * f_) * tr
    k['lx'] += .006 * q(62); k['rx'] += .006 * q(57); k['lz'] += .008 * q(53); k['rz'] += .008 * q(66); k['hr'] += 1.2 * q(59); k['bend'] += .9 * q(48)
    k['flp'] = k['frp'] = k['tp']; _toe(k); k['z'] = k['flz'] * .55; k['flz'] -= k['z']; k['frz'] -= k['z']; k.update(lex=-1, ley=-.5, lez=-.35, rex=1, rey=-.5, rez=-.35, sway=k['side'] * .03, swayf=-.2 * tr)
    _fx(c, k, 1 - W(u, .5, .8, 2.7, 3.0), eo=.42, ba=6, bh=.2, mc=-.05, mw=.6, mo=0); _fx(c, k, W(u, .55, .95, 2.05, 2.55), eo=0, arc=.6, ba=16, bh=.9, mo=1.05, mc=.0, mw=.72, blush=.8); _fx(c, k, W(u, 2.55, 2.75, 3.0, 3.2), eo=0, arc=-1, mc=.6, mo=.12, mw=.5, ba=8)
    s = _Sk(c, k)
    if k['ru'] > 0:
        a = (u - 3.2) * 2 * math.pi / .24; p = s.face(.100 + .016 * math.cos(a), .000 + .014 * math.sin(a), .036); H = V(k['rx'], k['ry'], k['rz']); w = k['ru']; _grab(k, s, 1, lerp(H, p, w) + V(.10, .10, 0) * math.sin(math.pi * w), (1, .05, -.5)); _fx(c, k, w, eol=-.15, eor=-1.1, arc=-.8, mc=-.05)
    f = c.fig(**k)


# ---------------------------------------------------------------- 中秋
def _mooncake(b, p, M, r, lod, bite=0.):
    """月饼，立着给人看。M 的 y 朝外（花纹面），bite 0..1 咬掉的一口在 M 的 z 正上方"""
    n = 60 if lod < 2 else 24; a = np.linspace(0, 2 * math.pi, n, endpoint=False); R = r * (1 + .055 * np.abs(np.cos(a * 6))**.6 - .03)
    if bite > 0:   # 边上挖掉一个带牙印的圆
        cb, rb = r * 1.12, r * .62 * bite; dd = np.sin(a) * cb; di = dd * dd - (cb * cb - rb * rb * (1 + .10 * np.cos(a * 22)))
        R = np.where((di > 0) & (np.sin(a) > 0), np.minimum(R, dd - np.sqrt(np.maximum(di, 0))), R)
    O = np.stack([np.cos(a), np.zeros(n), np.sin(a)], 1) @ M.T; h = r * .30; g, g2 = srgb('#C9853A'), srgb('#E3AE5E')
    rows = [(-h, 1e-3, g), (-h, .84, g), (-h * .8, .97, g), (-h * .3, 1., g * .92), (h * .3, 1., g * .92), (h * .8, .97, g), (h, .86, g2), (h * .86, .80, g * .85), (h * .86, .74, g), (h * .95, .70, g2), (h * .95, 1e-3, g2)]
    P = np.concatenate([p + M[:, 1] * y + O * (R * k)[:, None] for y, k, _ in rows]); C = np.concatenate([np.repeat(q[None], n, 0) for _, _, q in rows]); b.add(P, grid_faces(len(rows), n), C, rough=.42)
    if lod < 2:   # 花瓣纹，被咬掉的那几瓣不画
        for i in range(8):
            t = i * math.pi / 4 + .39; q = V(math.cos(t), 0, math.sin(t)) * r * .44
            if bite > 0 and math.hypot(q[0], q[2] - r * 1.12) < r * .62 * bite + r * .16: continue
            for sd in ((1, -1) if lod == 0 else (1,)): ell(b, p + M @ (q + V(0, sd * h * .96, 0)), M @ ry(90 - t / R2), V(r * .085, r * .07, r * .19), g if sd > 0 else g * .9, n=6, m=8, rough=.4)
        ell(b, p + M @ V(0, h * .97, 0), M, V(r * .15, r * .07, r * .15), g, n=6, m=10, rough=.4)
        if bite > .5: x = np.linspace(-1, 1, 7) * .42; tube(b, p + np.stack([x * r, np.zeros(7), r * (1.115 - np.sqrt(.62**2 - x**2))], 1) @ M.T, h * .66, srgb('#6B3F24'), m=8, cap=2, rough=.6)   # 咬开露出来的馅


@act('mooncake')
def mooncake(c):
    """举着月饼看月亮: 闭一只眼把月饼比到月亮底下 -> 啊呜一口 -> 再举上去，缺了一口也挺像月亮"""
    b = c.buf; T = PERIOD['mooncake'] = 4.4; u = c.t % T; W = _win; mo_ = V(-.40, .06, 1.37); R = .088
    k = keys(c.t, [(0, dict(px=-.405, py=.085, pz=.925, hp=-15, hy=20, hr=-6, bend=-6, side=-5, hipx=.02, crouch=.0, sp=0, twist=6, rx=.17, ry=.20, rz=.345, sq=0)), (.55, dict(px=-.415, pz=.965, hr=-13, side=-8, hy=22, crouch=-.012)), (.95, dict(px=-.39, pz=.945, hr=-3)), (1.35, dict(px=-.41, py=.085, pz=.96, hr=-10, side=-6, hp=-16, hy=21, bend=-7, crouch=-.008, twist=6)),
                   (1.74, dict(px=-.085, py=.375, pz=.735, hp=-6, hy=4, hr=0, side=0, bend=-3, crouch=.015, hipx=0, twist=0)), (1.90, dict(px=-.012, py=.318, pz=.715, hp=9, bend=9, hy=0, sq=.02), 'i'), (2.02, dict(px=-.012, py=.320, pz=.712, hp=10)), (2.20, dict(px=-.10, py=.37, pz=.66, hp=-8, bend=-5, hy=6, sq=0, crouch=0), 'o'), (2.70, dict(px=-.20, py=.33, pz=.66, hp=-4, side=4, hr=6, hy=8)),
                   (3.10, dict(px=-.415, py=.085, pz=.96, hp=-16, hy=21, hr=-11, side=-7, bend=-7, crouch=-.012, twist=6, hipx=.02, sp=0)), (3.62, dict(px=-.395, pz=.935, hr=-5, sp=0)), (4.10, dict(sp=180, px=-.40, py=.085, pz=.915, crouch=.01))], loop=T)
    ch = math.sin(2 * math.pi * c.t / .36); cw = W(u, 2.12, 2.25, 3.3, 3.6); k['sq'] += .016 * cw * ch; k['swayf'] = osc(c.t, 2.2, 0, .2); k['fla'] = 10; k['fra'] = -10
    _fx(c, k, 1 - ramp(u, 1.35, 1.6) + ramp(u, 2.9, 3.15), gz=.9, gx=-.6, bh=.5); _fx(c, k, W(u, .30, .42, 1.25, 1.4), eor=-1.2, arc=.6, mc=.7, mw=.7, mx=-.3)
    _fx(c, k, W(u, 1.62, 1.80, 1.90, 1.98), mo=1.05, mc=.2, mw=1.0, eo=.9, gz=-.6, gx=0); _fx(c, k, W(u, 1.93, 1.99, 2.55, 2.7), eo=0, arc=1); _fx(c, k, cw, mo=0, mc=.95, mw=.62 + .12 * ch, mx=.4 * math.sin(2 * math.pi * c.t / .72), blush=1.)
    s = _Sk(c, k); rr = .076; P = V(k['px'], k['py'], k['pz'])
    # 手托着月饼下沿
    near = W(u, 1.5, 1.85, 2.1, 2.7); dn = norm(lerp(V(.16, -.02, -1), V(-.55, .42, -.62), near)); _grab(k, s, -1, P + dn * (rr + .026), (-1, -.3, -.35))
    pat = W(u, 2.2, 2.4, 3.2, 3.5); k['rz'] += .03 * pat * math.sin(c.t * 8.7); _grab(k, s, 1, V(k['rx'] - .03 * pat, k['ry'] + .008, k['rz']), (1, -.35, -.1))
    f = c.fig(**k); g = f.hL; dw = norm(c.W(P) - g); ctr = g + dw * (rr + .020)
    fw = c.M @ norm(lerp(V(.15, 1, .10), V(-.85, .45, .35), near * .8)); up = lerp(V(0, 0, 1.), c.M @ V(.35, -1, .25), near); M = _fr(up - fw * np.dot(up, fw), fw) @ ry(k['sp']); _mooncake(b, ctr, M, rr, c.lod, 1. if u >= 1.95 else 0.)
    # 小月亮，浮在他头顶斜上方
    m = c.W(mo_ + V(0, 0, .012 * math.sin(c.t * 1.4))); ell(b, m, c.M, V(R, R, R), srgb('#FFE7A6'), n=13 if c.lod < 2 else 8, m=20 if c.lod < 2 else 10, emit=1.15 + .12 * math.sin(c.t * 1.9))
    if c.lod < 2:
        for a_, e_, q in ((-.35, .35, .018), (.30, .05, .024), (-.10, -.45, .015), (.45, .55, .011)): d = V(math.sin(a_) * math.cos(e_), math.cos(a_) * math.cos(e_), math.sin(e_)); ell(b, m + c.M @ (d * R * .985), c.M @ _fr(V(0, 0, 1), d), V(q, .003, q), srgb('#F2C978'), n=6, m=10, emit=.8)
