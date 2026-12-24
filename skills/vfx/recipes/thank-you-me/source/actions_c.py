"""动作 C 组: 铲雪、堆雪人、滑一跤、手持烟花、饺子、灯笼、热水、围巾、藏礼物、挥手送人、看信、两大袋菜、看天、鼓掌、扫落叶、扬落叶"""
from act import *

SNOW = srgb('#F4F7FC'); ICE = srgb('#A9CFE6'); GOLD = srgb('#F2B23C'); LEAFC = [srgb(x) for x in ('#E8912B', '#D9A521', '#B8682A', '#F0B94A', '#A9772F', '#C9852E')]
UP = V(0, 0, 1)


def MF(z, y):
    """朝向: 第三列 = z，第二列尽量靠 y"""
    z = norm(z); x = norm(np.cross(y, z)); return np.stack([x, np.cross(z, x), z], 1)


def head_at(c, k, n=13):
    """不画人先算头在哪（局部坐标），手要摸头时用。返回 头心, 朝向, 半轴"""
    p = dict(POSE); p.update(c.face); p.update(k); q = {**D, **(c.dims or {})}; n = (13, 9, 7)[c.lod]
    curl = 26 * max(p['slump'], 0) - 10 * max(-p['slump'], 0); C = V(p['hipx'], p['hipy'], q['leg'] - p['crouch'])
    for i, u in enumerate(np.linspace(0, 1, n)):
        s = smooth(u * 1.05); M = rx(p['hip']) @ rz(p['twist'] * s) @ ry(p['side'] * s) @ rx(p['bend'] * s + curl * u * u)
        if i < n - 1: C = C + M[:, 2] * q['spine'] / (n - 1)
    hr = np.array(q['head_r']); Mh = rx(p['hip'] * .35) @ rz(p['twist'] * .9) @ ry(p['side'] * .45) @ rx(p['bend'] * .4 + curl * .75) @ rz(p['hy']) @ ry(p['hr']) @ rx(p['hp'])
    return C + M[:, 2] * q['neck'] + Mh[:, 2] * hr[2] * .86 + M[:, 1] * .012 + V(p['hx'], p['hyo'], p['hz']), Mh, hr


def on_head(h, x, y, z, off=.045):
    """头表面某个方向外面 off 米的点（局部）"""
    d = norm(V(x, y, z)); return h[0] + h[1] @ (d * h[2] + d * off)


def leaf(b, p, M, r, col, curl=.25):
    a = np.linspace(-1, 1, 5); w = np.array([.04, .55, .62, .38, .03]) * r
    loft(b, p + (a * r)[:, None] * M[:, 1] + (curl * r * a * a)[:, None] * M[:, 2], w[:, None] * M[:, 0], np.array([.002, .006, .007, .006, .002])[:, None] * M[:, 2], 6, col, rough=.5)


def paper(b, p, M, w, h, col, fold=0., n=9):
    """一张纸。M: 右、法线、上。fold 折痕深浅"""
    v = np.linspace(-.5, .5, n); z = v * h; y = fold * (np.abs(((v + .5) * 3) % 2 - 1) - .5); th = np.full(n, .0035); th[0] = th[-1] = .0006
    loft(b, p + z[:, None] * M[:, 2] + y[:, None] * M[:, 1], np.repeat(M[:, 0][None] * w / 2, n, 0), th[:, None] * M[:, 1], 12, col, rough=.7)


def bow(b, p, M, r, col):
    """蝴蝶结"""
    for s in (-1, 1):
        a = np.linspace(0, 2 * math.pi, 11); q = p + (s * r * (1 - np.cos(a)) * .5)[:, None] * M[:, 0] + (np.sin(a) * r * .42 + r * .30 * (1 - np.cos(a)) * .5)[:, None] * M[:, 2]
        tube(b, q, r * .17, col, m=7, cap=0, hint=M[:, 1]); tube(b, np.stack([p, p + s * M[:, 0] * r * .55 - M[:, 2] * r * .12 + M[:, 1] * r * .5]), r * .16, col * .9, m=7, flat=.5, hint=M[:, 1])
    ell(b, p + M[:, 2] * r * .06, M, V(r, r, r) * .26, col * .92, n=6, m=9)


def vball(b, p, R, a, sz=1.):
    """半透明的一团白气"""
    ell(b, p, np.eye(3), V(R, R, R * sz), WHITE, n=8, m=11, emit=.25, mat='veil'); b.d['veil']['M'][-1][:, 2] = a


def wisp(b, p, t, h=.22, r=.022, a=.55, seed=0., lean=(0, 0)):
    """一缕热气: 扭着往上走的半透明带子，两头淡"""
    v = np.linspace(0, 1, 12); w = .020 + .030 * v; X = np.stack([w * np.sin(v * 7 - t * 3.6 + seed * 5) + lean[0] * v * v, w * .6 * np.cos(v * 6 - t * 3.1 + seed * 3) + lean[1] * v * v, h * v], 1)
    R = r * np.sin(math.pi * np.clip(v, .02, .98))**.7 * (1 + .25 * np.sin(v * 9 - t * 5 + seed)); loft(b, p + X, R[:, None] * V(1, 0, 0), R[:, None] * V(0, 1, 0), 9, WHITE, emit=.25, mat='veil')
    b.d['veil']['M'][-1][:, 2] = np.repeat(a * np.sin(math.pi * v)**.8 * (.8 + .2 * math.sin(t * 2 + seed * 9)), 9)


def breath(b, c, f, u, side=.8):
    """嘴里呼出来的一团白气，往斜前方散，不挡脸"""
    mp, mm = f.hs(0, -.10, .02); d = norm(c.M @ V(side, 1, -.12))
    for i in range(5):
        v = (u - i * .08) / .68
        if 0 < v < 1: R = (.018 + .036 * v) * math.sin(math.pi * v)**.6; vball(b, mp[0] + d * (.02 + .25 * ease_out(v)) + (c.M[:, 0] * (i % 3 - 1) + UP * (i % 2)) * .05 * v, R * 1.15, .62 * (1 - v**3))


# ---------------------------------------------------------------- 冬天
SHOVEL = [(0, dict(rx=.26, ry=.0, rz=.47, bx=-.16, by=.40, bz=.05, bend=12, crouch=.02, twist=-6, hp=6, hipy=0, side=0, hy=6, sq=0, fly=.05, fry=-.06)),
          (.32, dict(rx=.27, ry=-.07, rz=.50, bx=-.12, by=.32, bz=.10, bend=4, hipy=-.05, twist=-16, crouch=.03)),
          (.54, dict(rx=.23, ry=.13, rz=.40, bx=-.13, by=.50, bz=.01, bend=30, crouch=.09, hipy=.05, twist=6, hp=-6, sq=.03), 'i'),
          (.86, dict(ry=.12, rz=.35, bz=.03, bend=32, crouch=.115, hp=2, hipy=.02)),
          (1.20, dict(rx=.21, ry=.12, rz=.36, bx=-.16, by=.52, bz=.44, bend=0, crouch=.02, hipy=-.05, hp=0, sq=-.02), 'b'),
          (1.38, dict(twist=-20, bx=-.05, by=.56, bz=.38, crouch=.05, hy=-4, side=3)),
          (1.66, dict(twist=44, rx=.05, ry=.27, rz=.51, bx=-.52, by=.18, bz=.92, bend=-8, side=5, crouch=-.01, hy=16, hp=-8, sq=-.03), 'o'),
          (1.90, dict(twist=48, bx=-.55, by=.10, bz=.80, crouch=.02, sq=0)),
          (2.45, dict(rx=.26, ry=.0, rz=.47, bx=-.16, by=.40, bz=.09, bend=10, twist=-6, side=0, hy=6, hp=6, crouch=.03))]


def _blade(k):
    R = V(k['rx'], k['ry'], k['rz']); d = norm(V(k['bx'], k['by'], k['bz']) - R); return R, d


@act('snow_shovel')
def snow_shovel(c):
    """铲雪: 往后拉 -> 插进雪里 -> 沉一下端起来 -> 拧腰甩到身后"""
    b = c.buf; T = 2.9; u = c.t % T; G = lambda p: c.W(np.asarray(p) + V(.04, -.09, 0))
    k = keys(c.t, SHOVEL, loop=T); R, d = _blade(k); Lh = R + d * .27; pk = {n: v for n, v in k.items() if n not in ('bx', 'by', 'bz')}
    st = ramp(u, .5, .7) * (1 - ramp(u, 1.4, 1.55))   # 使劲
    f = c.fig(x=.04, y=-.09, lx=Lh[0], ly=Lh[1], lz=Lh[2], rex=.9, rey=-.7, lex=-.9, ley=.1, lez=-.3, flx=-.12, frx=.13, swayf=osc(c.t, T, .1, .3), sway=-k['twist'] / 60, eo=c.face.get('eo', 1) * (1 - .55 * st), ba=c.face.get('ba', 0) - 12 * st, **pk)
    h0, h1 = f.hR, f.hL; d = norm(h1 - h0); N = norm(UP - d * d[2]); M = np.stack([norm(np.cross(N, d)), N, d], 1)
    tube(b, np.stack([h0 - d * .05, h0 + d * .54]), .013, WOOD, m=8)
    tube(b, np.stack([h0 - d * .055 - M[:, 0] * .045, h0 - d * .055 + M[:, 0] * .045]), .015, WOOD * .8, m=7)
    bc = h0 + d * .63; col = srgb('#4E8FB8'); rbox(b, bc, M, V(.25, .018, .21), col, r=.008, rough=.35); rbox(b, bc - d * .10 + N * .022, M, V(.25, .055, .018), col * .85, r=.008, rough=.35)
    for s in (-1, 1): rbox(b, bc + s * M[:, 0] * .122 + N * .016, M, V(.012, .040, .20), col * .85, r=.005, rough=.35)
    # 铲上那坨雪，甩出去散开，落在身后的雪堆上
    if .54 < u < 1.52:
        g = ramp(u, .52, .85)
        for x, y, r in ((0, 0, .098), (-.06, .03, .070), (.06, -.02, .074), (.01, -.06, .062)): ell(b, bc + M[:, 0] * x + d * y + N * (.045 * g), M, V(r, r * .72, r) * g, SNOW, n=8, m=11)
    if 1.52 <= u < 2.35:
        R0, d0 = _blade(keys(1.52, SHOVEL, loop=T)); p0 = R0 + d0 * .64; v = u - 1.52
        for i in range(8 if c.lod < 2 else 3):
            a = i * 2.4; w = V(-.12 + .22 * math.cos(a), -.62 + .25 * math.sin(a), 1.05 + .22 * math.cos(a * 1.7)); q = p0 + V(.05 * math.cos(a), .05 * math.sin(a), .05) + w * v - V(0, 0, 3.4 * v * v); r = (.062 - .004 * i)
            if q[2] > .04: ell(b, G(q), np.eye(3), V(r, r, r) * (1 - .35 * v), SNOW, n=6, m=9)
    s = 1 + .10 * pulse(u - 2.0, T, .35); H = c.M
    ell(b, G((-.41, -.20, .0)), H, V(.17, .17, .16 * s), SNOW, n=9, m=16); ell(b, G((-.30, -.30, .0)), H, V(.13, .11, .10), SNOW, n=8, m=14)
    ell(b, G((-.18, .50, -.01)), H, V(.17, .09, .055), SNOW, n=8, m=14); ell(b, G((-.02, .51, -.01)), H, V(.10, .07, .04), SNOW, n=7, m=12)


@act('snowman')
def snowman(c):
    """堆雪人: 拍拍拍，雪人脑袋歪了要掉，一把扶住，长出一口气"""
    b = c.buf; T = 4.0; u = c.t % T; fx, fy, fa = .18, -.03, 30
    S0 = V(-.245, .06, 0); br = .195; hr = .140
    k = keys(c.t, [(0, dict(tl=0, crouch=.06, bend=12, twist=16, hp=8, hy=-30, hr=6, bh=0, side=-5, hipx=0)), (1.50, dict(tl=0, bend=12, hy=-30, hr=6)), (1.62, dict(tl=.12)), (1.95, dict(tl=.62, bend=6, bh=1.4, crouch=.02, hp=-6, hy=-34, eo=1.3, mo=.5, mw=.6, mc=-.3), 'i'),
                   (2.18, dict(tl=.80, bend=26, crouch=.09, twist=26, side=-9, hy=-28, hipx=-.04), 'o'), (2.60, dict(tl=-.10, bend=12, crouch=.05, twist=14, side=-3, hipx=0, bh=.8, mo=.35), 's'), (2.78, dict(tl=0)),
                   (3.05, dict(eo=1, mo=.12, mw=.6, mc=.3, bh=0, bend=8, hy=-40, hr=8)), (3.6, dict(hy=-44, hr=10, mo=0, mw=1.1, mc=.8, bend=8, eo=1)), (3.95, dict(hy=-30, hr=6, side=-5, bend=12, mc=.35))], loop=T)
    k = {n: v for n, v in k.items() if n == 'tl' or n not in ('eo', 'mo', 'mw', 'mc', 'bh') or 1.55 < u < 3.98}
    tl = k.pop('tl'); pat = (1 - ramp(u, 1.45, 1.55)) + ramp(u, 3.7, 3.95) * 1; ph = u / .5
    a1 = abs(math.sin(math.pi * ph)); a2 = abs(math.sin(math.pi * (ph + .5))); hit = max(1 - a1 * 3, 1 - a2 * 3, 0) * pat
    e = norm(V(fx, fy, 0) - S0); g = V(-e[1], e[0], 0); tdir = norm(-e * .55 + g * .85)   # 往镜头这边歪下来
    neck = S0 + V(0, 0, br * 1.62); hc = neck + (tdir * math.sin(tl) + UP * math.cos(tl)) * hr * .86 + tdir * tl * .035; sq = .07 * hit
    Mt = np.stack([norm(np.cross(tdir, UP)), tdir, UP], 1) @ rx(tl * 57) @ np.stack([norm(np.cross(tdir, UP)), tdir, UP], 1).T
    grab = ramp(u, 1.98, 2.15) * (1 - ramp(u, 2.75, 3.0))
    off = .040
    q1 = hc + norm(e * lerp(.12, .72, grab) + g * .52 + UP * lerp(.82, .30, grab)) * (hr + off + .062 * a1 * pat + .05 * ramp(u, 1.6, 1.9) * (1 - grab) * (u < 2.6))
    q2 = hc + norm(e * .30 - g * .62 + UP * lerp(.50, .45, grab)) * (hr + off + .085 * a2 * pat + .05 * ramp(u, 1.6, 1.9) * (1 - grab) * (u < 2.6))
    Q = lambda p: rz(-fa) @ (p - V(fx, fy, 0))
    q1, q2 = Q(q1), Q(q2)
    c.fig(x=fx, y=fy, yaw=fa, rx=q1[0], ry=q1[1], rz=q1[2], lx=q2[0], ly=q2[1], lz=q2[2], rex=.9, rey=-.2, rez=-.5, lex=-.9, lez=-.5, flx=-.10, frx=.10, fry=-.05, fly=.04, swayf=osc(c.t, 1., 0, .25), z=.012 * a1 * pat, **k)
    W = c.W; M = c.M
    ell(b, W(S0 + V(0, 0, br * .82)), M, V(br, br, br * .92), SNOW, n=13, m=22); Mh = M @ Mt
    H = lambda x, z, o=0.: W(hc + Mt @ (rz(8) @ (V(x, math.sqrt(max(1 - x * x - z * z, 0)), z) * (hr + o) * V(1 + sq, 1 + sq, 1 - sq * 1.5))))
    ell(b, W(hc), Mh, V(hr * (1 + sq), hr * (1 + sq), hr * (1 - sq * 1.5)), SNOW, n=12, m=20)
    for s in (-1, 1): ell(b, H(s * .34, .24), Mh, V(.017, .015, .019), INK, n=6, m=9, rough=.3)
    n0 = H(0, 0); cyl(b, n0, n0 + Mh @ rz(8) @ V(0, .105, -.012), .024, srgb('#EE8A2C'), r2=.006, m=10)
    if c.lod < 2:
        for x in (-.36, -.19, 0, .19, .36): ell(b, H(x, -.44 + .9 * x * x), Mh, V(.0095, .009, .0095), INK, n=5, m=7, rough=.3)
        for z in (.10, .20): ell(b, W(S0 + V(-.02, math.sqrt(max(br**2 - ((z - br * .82) / .92)**2, 0)), z)), M, V(.016, .013, .016), INK, n=5, m=8)
    TW = srgb('#6B4A32')
    for s in (-1, 1):
        if s > 0: a = S0 + V(.10, .14, .22); z = a + V(.07, .15, .10)
        else: a = S0 + V(-.16, .02, .22); z = a + V(-.13, .02, .13 + .02 * math.sin(c.t * 3))
        tube(b, np.stack([W(a), W((a + z) / 2 + V(0, 0, -.01)), W(z)]), .009, TW, m=6); m_ = (a + z) / 2 + (z - a) * .15; tube(b, np.stack([W(m_), W(m_ + V(.0, .02, .055))]), .007, TW, m=6)


@act('slip_ice')
def slip_ice(c):
    """冰上滑一跤: 两只脚乱倒腾，胳膊抡圈 -> 腾空 -> 一屁股坐下，冒星星 -> 爬起来接着滑"""
    b = c.buf; T = 3.5; u = c.t % T; w = ramp(u, 0, .15) * (1 - ramp(u, .95, 1.08)) + ramp(u, 3.35, 3.5) * 0
    k = keys(c.t, [(0, dict(z=0, crouch=.05, hipy=0, bend=8, hip=0, hp=0, fly=.05, flz=0, flp=0, fry=-.05, frz=0, frp=0, lx=-.36, ly=.10, lz=.60, rx=.36, ry=.10, rz=.60, sq=0, flx=-.09, frx=.09, hr=0, side=0)),
                   (.95, dict(crouch=.06, bend=14, hip=0, fly=.0, fry=.0)),
                   (1.14, dict(z=.15, crouch=-.02, hipy=-.06, hip=-24, bend=-16, hp=6, fly=.30, flz=.26, flp=-55, fry=.24, frz=.16, frp=-50, lx=-.38, ly=-.02, lz=.84, rx=.38, ry=-.02, rz=.80, sq=-.04), 'o'),
                   (1.24, dict(z=.13), 's'),
                   (1.40, dict(z=0, crouch=.175, hipy=-.17, hip=-6, bend=14, hp=14, fly=.17, flz=.02, flp=-62, fry=.15, frz=.02, frp=-58, lx=-.30, ly=-.22, lz=.12, rx=.30, ry=-.22, rz=.12, sq=.09, flx=-.13, frx=.13), 'i'),
                   (1.52, dict(z=.05, sq=-.02, hp=2, flz=.05, frz=.06), 'o'), (1.64, dict(z=0, sq=.03, flz=.02, frz=.02), 'i'), (1.8, dict(sq=0, bend=8, hp=4)),
                   (2.45, dict(crouch=.175, hipy=-.17, hip=-6, bend=8, fly=.17, flp=-62, fry=.15, frp=-58, lx=-.30, ly=-.22, lz=.12, rx=.30, ry=-.22, rz=.12)),
                   (2.72, dict(hip=6, bend=34, crouch=.14, hipy=-.10, fly=.06, flp=-10, flz=0, fry=-.02, frp=10, frz=0, lx=-.24, ly=.20, lz=.10, rx=.24, ry=.16, rz=.12, hp=-18)),
                   (3.15, dict(hip=0, crouch=.06, hipy=0, bend=12, fly=.05, flp=0, fry=-.05, frp=0, lx=-.36, ly=.10, lz=.56, rx=.36, ry=.10, rz=.56, hp=0, flx=-.09, frx=.09))], loop=T)
    p = 2 * math.pi * c.t * 2.7; s, s2 = math.sin(p), math.sin(p + math.pi)
    k['fly'] += w * .15 * s; k['fry'] += w * .15 * s2; k['flz'] += w * .05 * max(0, math.cos(p)); k['frz'] += w * .05 * max(0, -math.cos(p)); k['flp'] += w * 16 * s; k['frp'] += w * 16 * s2
    q = 2 * math.pi * c.t * 2.1
    k['ly'] += w * .17 * math.cos(q); k['lz'] += w * .20 * math.sin(q); k['ry'] += w * .17 * math.cos(q + 2.4); k['rz'] += w * .20 * math.sin(q + 2.4)
    k['bend'] += w * 16 * math.sin(c.t * 7.3); k['side'] += w * 9 * math.sin(c.t * 5.1); k['hipy'] += w * .03 * math.sin(c.t * 7.3 + 2); k['hr'] += w * 6 * math.sin(c.t * 6)
    daze = ramp(u, 1.5, 1.7) * (1 - ramp(u, 2.4, 2.6)); k['hr'] += daze * 10 * math.sin(c.t * 5.5); k['hy'] = daze * 9 * math.cos(c.t * 5.5)
    F = {}
    if w > .5 or 1.05 < u < 1.36: F = dict(eo=1.3, bh=1.3, mo=.8, mw=.8, mc=-.2)
    elif 1.36 <= u < 1.66: F = dict(eo=0, arc=-1, mo=.5, mw=1.1, mc=-.8, ba=14, teeth=1.5)
    elif 1.66 <= u < 2.45: F = dict(eo=.7, mo=.10, mw=.6, mc=-.5, mwob=1, ba=16, gx=math.sin(c.t * 5.5) * .8)
    f = c.fig(y=-.03, yaw=w * 7 * math.sin(c.t * 4.4) + 0, lez=.1, rez=.1, face=F, wind=.5 * ramp(u, 1.0, 1.15) * (1 - ramp(u, 1.35, 1.5)), sway=osc(c.t, .5, 0, .5 * w), **k)
    lathe(b, c.W(0, .02, .0), c.M @ np.diag([1, .92, 1]), [(0, 0), (0, .47), (.008, .48), (.013, .465), (.013, 0)], ICE, m=30, rough=.06)
    if c.lod < 2:
        for a, x, y, L in ((20, -.2, .22, .16), (-35, .22, .18, .13), (8, .05, .34, .18)): v = rz(a) @ V(L / 2, 0, 0); tube(b, np.stack([c.W(V(x, y, .013) - v), c.W(V(x, y, .013) + v)]), .004, SNOW, m=5, flat=.5)
        if 1.36 < u < 1.75:   # 屁股底下溅起的冰碴
            v = u - 1.36
            for i in range(8): a = i * .785; ell(b, c.W(V(0, -.2, .03) + V(math.cos(a) * (.18 + .7 * v), math.sin(a) * (.14 + .6 * v), 1.1 * v - 3.6 * v * v)), np.eye(3), V(1, 1, 1) * .017 * (1 - v * 2), SNOW, n=5, m=7)
    if daze > .02:
        for i in range(5): a = i * 1.257 + c.t * 4.2; star(b, f.hc + f.Mh @ V(math.cos(a) * .23, math.sin(a) * .23, .27 + .02 * math.sin(a * 2)), .046 * daze, srgb('#FFC94D'), c.M, emit=.8)


@act('sparkler')
def sparkler(c):
    """举着手持烟花画圈: 火花拖一道亮线，人跟着颠"""
    b = c.buf; T = 2.6
    def tip(t):   # 手和烟花头的位置，拖尾要用过去的时刻
        a = 2 * math.pi * t / (T / 2); g = 1 + .18 * math.sin(2 * math.pi * t / T)
        H = V(.325 + .040 * g * math.cos(a), .13 + .02 * math.sin(a), .66 + .055 * g * math.sin(a)); d = norm(V(.27 + .28 * g * math.cos(a), .08, .82 + .30 * g * math.sin(a))); return H, d
    H, d = tip(c.t); L = .27; a = 2 * math.pi * c.t / (T / 2); hop = abs(math.sin(a / 2 + .4)); land = (1 - hop)**3
    k = dict(z=.045 * hop, crouch=.035 * land + .005, sq=.03 * land - .015 * hop, side=-4 + 3 * math.cos(a), twist=-6 + 5 * math.sin(a), hipx=-.015, hy=-3 + 7 * math.cos(a), hr=-5 + 3 * math.sin(a), hp=-7 - 5 * math.sin(a), gx=.7 + .3 * math.cos(a), gz=.45 + .35 * math.sin(a), bend=-3)
    F = {} if c.face.get('mo', 0) > .1 or c.face.get('mc', .35) < .1 else dict(mo=.55 + .2 * math.sin(a), mc=1, mw=1.05)
    f = c.fig(rx=H[0], ry=H[1], rz=H[2], rex=.8, rey=-.3, rez=-.8, rsh=.02, lx=-.30 - .02 * hop, ly=.12, lz=.46 + .10 * hop, lex=-.6, ley=-.7, lez=-.5, flp=14 * hop, frp=14 * hop, sway=.3 * math.cos(a), swayf=.4 * hop, face=F, **k)
    D_ = c.M @ d; h = f.hR; e = h + D_ * L
    tube(b, np.stack([h - D_ * .07, e]), .0065, METAL, m=6); tube(b, np.stack([h + D_ * .11, e]), .0105, srgb('#6E6258'), m=7)
    off = h - c.W(H + V(0, 0, k['z'])) + V(0, 0, k['z']) * 0
    n = 16; pts = []
    for i in range(n): H2, d2 = tip(c.t - i * .038); pts.append(c.W(H2 + d2 * L) + off * (1 - i / n) + V(0, 0, k['z']) * (1 - i / n))
    tube(b, np.array(pts), np.linspace(.013, .002, n), srgb('#FFB648'), m=7, emit=5., cap=2)
    fr = int(round(c.t * 24)); r = np.random.default_rng(fr * 977 + c.i); X = r.normal(size=(16, 3)); Ln = r.random(16)
    ell(b, e, np.eye(3), V(1, 1, 1) * (.024 + .006 * Ln[0]), srgb('#FFE9B0'), n=7, m=9, emit=16)
    for i in range(14 if c.lod == 0 else 9 if c.lod == 1 else 5):
        v = norm(X[i]); l = .055 + .095 * Ln[i]; tube(b, np.stack([e + v * .02, e + v * l * .6, e + v * l - UP * .02 * Ln[i]]), np.array([.0045, .0035, .0015]) * (1 if c.lod < 2 else 1.8), srgb('#FFC860'), m=4, cap=1, emit=9)
        if c.lod == 0 and i < 7: ell(b, e + norm(X[i] + .4) * (.10 + .10 * Ln[-i - 1]) - UP * .03, np.eye(3), V(1, 1, 1) * .0055, srgb('#FFD98A'), n=4, m=5, emit=10)


def _dumpling(b, p, a, M, s=1., lod=0):
    """一只饺子: 弯月肚子加一道褶边"""
    R = M @ rz(a); t = np.linspace(-1, 1, 9 if lod < 2 else 6); A = t * 1.05; q = p + (np.sin(A) * .070 * s)[:, None] * R[:, 0] + ((1 - np.cos(A)) * -.075 * s)[:, None] * R[:, 1]
    tube(b, q + R[:, 2] * .028 * s, np.maximum(np.cos(t * 1.40), .10) * .040 * s, srgb('#F6E6C6'), m=9 if lod < 2 else 6, rough=.35, cap=2)
    if lod < 2: tube(b, q + R[:, 2] * (.030 + .040 * np.cos(t * 1.40))[:, None] * s, (.0100 + .0045 * np.abs(np.sin(t * 9))) * s, srgb('#DDBE8C'), m=6, rough=.4)


@act('dumpling')
def dumpling(c):
    """端一盘饺子: 凑近闻一口，美得闭眼，再往前一递，饺子跟着蹦一下"""
    b = c.buf; T = 3.4; u = c.t % T
    k = keys(c.t, [(0, dict(py=.30, pz=.45, bend=4, hp=0, crouch=.01, hr=0, sq=0, hy=0, hipy=0, jp=0)), (.35, dict(py=.28, pz=.50, bend=14, hp=14, crouch=.02, eo=0, arc=1)), (.95, dict(py=.28, pz=.51, bend=9, hp=4, hr=7, sq=-.02, eo=0, arc=1)),
                   (1.3, dict(py=.24, pz=.42, bend=-2, hp=2, crouch=.07, hipy=-.03, hr=0, sq=.03, eo=1, jp=0)), (1.55, dict(py=.41, pz=.50, bend=14, hp=-12, crouch=-.01, hipy=.03, sq=-.03, hr=-6, eo=1.1, jp=1), 'o'), (1.78, dict(py=.39, pz=.47, crouch=.03, sq=.02, jp=0), 'i'),
                   (2.1, dict(py=.39, pz=.49, hr=9, crouch=.005, sq=0)), (2.55, dict(py=.39, pz=.48, hr=-7, crouch=.015, bend=12, hp=-8)), (3.05, dict(py=.31, pz=.45, hr=0, bend=4, hp=0, hipy=0))], loop=T)
    py, pz, jp = k.pop('py'), k.pop('pz'), k.pop('jp'); e = k.pop('eo'); ar = k.pop('arc', 1)
    if u < 1.12 or u > 3.3: F = dict(eo=min(e, c.face.get('eo', 1)), arc=1, mc=.9, mo=0) if .15 < u < 1.12 else {}
    else: F = {} if c.face.get('mc', .35) < .1 else dict(mc=1, mo=.5, mw=1.1)
    w = osc(c.t, T / 2, 0, 1); x = .012 * w
    f = c.fig(lx=-.185 + x, ly=py - .035, lz=pz - .02, rx=.185 + x, ry=py - .035, rz=pz - .02, lex=-1, ley=-.4, lez=-.5, rex=1, rey=-.4, rez=-.5, hipx=.014 * w, side=2.5 * w, flx=-.095, frx=.095, flp=12 * max(0, -w), frp=12 * max(0, w), swayf=.35 * jp, face=F, **k)
    P = (f.hL + f.hR) / 2 + c.M @ V(0, .025, .0); xa = norm(f.hR - f.hL); M = MF(np.cross(xa, c.M[:, 1]), c.M[:, 1])
    col = srgb('#5E88B8'); wh = srgb('#F3F1EA')
    lathe(b, P, M, [(-.012, 0), (-.012, .085), (0, .10), (.022, .165), (.030, .182), (.037, .184), (.036, .172), (.022, .155), (.010, .095), (.010, 0)], np.array([wh] * 4 + [col] * 3 + [wh] * 3), m=30, rough=.25)
    n = 5 if c.lod < 2 else 4
    for i in range(n): a = i * 2 * math.pi / n + .3; hop = .05 * jp * (.6 + .4 * math.sin(i * 2.1)); _dumpling(b, P + M @ V(math.cos(a) * .096, math.sin(a) * .096, .012 + hop), a * 57.3 - 90, M, 1.0, c.lod)
    for i in range(2): _dumpling(b, P + M @ V(-.045 + .09 * i, .015 - .015 * i, .068 + .02 * i + .15 * jp * (1 if i else .7)), 172 + 16 * i + jp * 30, M, 1.0, c.lod)
    if c.lod < 2: [wisp(b, P + M @ V(x, .06 - .3 * abs(x), .055), c.t + 1.3 * j, h=.20, r=.021, a=.48, seed=j) for j, x in enumerate((-.12, .0, .12))]


@act('lantern')
def lantern(c):
    """提着灯笼: 挑起来凑近看一眼火苗，笑，放下来晃一晃"""
    b = c.buf; T = 4.0; u = c.t % T
    k = keys(c.t, [(0, dict(rx=.27, ry=.17, rz=.44, side=3, hy=-4, hp=4, hr=0, bend=2, twist=0, gx=.2, gz=-.1, hipx=.02, crouch=.01, lx=-.25, ly=.02, lz=.28)), (.45, dict(rz=.41, crouch=.035, bend=6)),
                   (1.05, dict(rx=.34, ry=.15, rz=.57, side=-4, hy=-11, hr=-7, hp=-2, bend=7, twist=-7, gx=1.0, gz=.0, hipx=-.01, crouch=.0, lx=-.17, ly=.20, lz=.46)),
                   (2.1, dict(rx=.34, rz=.59, hy=-14, hr=-11, hp=2, bend=11, ly=.24, lz=.50)), (2.75, dict(rx=.30, ry=.15, rz=.43, side=5, hy=0, hr=5, hp=-3, bend=0, twist=6, gx=0, gz=.2, hipx=.03, crouch=.02, lx=-.26, ly=-.04, lz=.29)),
                   (3.35, dict(rx=.25, rz=.46, side=-5, hipx=-.03, hr=-4, twist=-4, ly=.08, crouch=.0))], loop=T)
    look_ = ramp(u, .7, 1.1) * (1 - ramp(u, 2.2, 2.6))
    F = {} if c.face.get('mc', .35) < 0 else dict(mc=lerp(c.face.get('mc', .35), 1., look_))
    f = c.fig(rex=.7, rey=-.7, rez=-.5, flx=-.095, frx=.095, flp=10 * max(0, -k['side'] - 2) / 3 * 0, sway=-k['side'] / 10, face=F, **k)
    d = c.M @ norm(V(.15, .32, .90)); h = f.hR; tp = h + d * .37
    tube(b, np.stack([h - d * .09, h + d * .2 + c.M[:, 2] * .006, tp]), np.array([.013, .011, .008]), WOOD * .8, m=8)
    a = osc(c.t, 1.45, 0, 9) + osc(c.t, T, -.2, 5); a2 = osc(c.t, 1.1, .3, 5); M = c.M @ ry(a) @ rx(a2); q = lambda z: tp - M[:, 2] * z
    tube(b, np.stack([tp, q(.055)]), .004, DARK, m=5)
    fl = 1 + .07 * noise1(c.t * 8, c.i); body = srgb('#FFB54A'); H = .20; cz = .055 + H / 2 + .015; v = np.linspace(-1, 1, 11 if c.lod < 2 else 7)
    lathe(b, q(cz), M, np.stack([v * H / 2, .058 + .056 * np.sqrt(np.maximum(1 - v**2, 0))], 1), body, m=20 if c.lod < 2 else 12, emit=1.5 * fl)
    if c.lod < 2:
        for i in range(8):
            g = i * math.pi / 4; z = np.linspace(-.92, .92, 9); r = .0585 + .056 * np.sqrt(1 - z**2); tube(b, q(cz) + (z * H / 2)[:, None] * M[:, 2] + (np.cos(g) * r)[:, None] * M[:, 0] + (np.sin(g) * r)[:, None] * M[:, 1], .0042, srgb('#D98A28'), m=5, emit=.35)
    for z in (cz - H / 2, cz + H / 2): cyl(b, q(z) - M[:, 2] * .012, q(z) + M[:, 2] * .012, .062, srgb('#5A3A22'), m=16)
    z = cz + H / 2 + .012; tube(b, np.stack([q(z), q(z + .02), q(z + .085)]), np.array([.008, .016, .021]), GOLD, m=8)


@act('hot_drink')
def hot_drink(c):
    """捧着热水哈气: 冻得一哆嗦 -> 吹 -> 抿一口 -> 哈——整个人松下来"""
    b = c.buf; T = 4.4; u = c.t % T
    k = keys(c.t, [(0, dict(py=.24, pz=.48, tl=0, bend=6, hp=8, slump=.2, lsh=.03, rsh=.03, crouch=.03, hr=0, sq=0)), (.7, dict(py=.24, pz=.50, lsh=.035, rsh=.035, hp=10)),
                   (.95, dict(pz=.515, py=.27, hp=6, bend=5, sq=-.03, lsh=.03, rsh=.03)), (1.15, dict(hp=13, bend=9, sq=.015), 's'), (1.75, dict(pz=.515, py=.27, hp=13, bend=9, sq=.0)),
                   (2.10, dict(pz=.655, py=.315, tl=-34, hp=-4, bend=2, slump=.1), 's'), (2.60, dict(pz=.665, py=.315, tl=-46, hp=-10, bend=-1)),
                   (3.0, dict(pz=.50, py=.24, tl=0, hp=-4, bend=-2, lsh=.0, rsh=.0, slump=0, crouch=.0, hr=5, sq=-.02)), (3.55, dict(hp=5, hr=9, crouch=.025, slump=.15, sq=.01, pz=.48)), (4.1, dict(hr=0, lsh=.02, rsh=.02, slump=.2, crouch=.03, hp=8, pz=.49, bend=6))], loop=T)
    py, pz, tl = k.pop('py'), k.pop('pz'), k.pop('tl'); shv = (1 - ramp(u, .6, .9)) * ramp(u, .0, .15); sx = .007 * shv * math.sin(c.t * 62)
    if .95 < u < 1.8: F = dict(mo=.22, mw=.32, mc=0, blush=.7, eo=c.face.get('eo', 1) * .75)
    elif 2.0 < u < 2.75: F = dict(eo=0, arc=-.8, mc=.1, mo=0)
    elif 2.95 < u < 3.6: F = dict(eo=0, arc=1, mo=.55 * (1 - ramp(u, 3.4, 3.6)), mw=.7, mc=.3, blush=.8)
    elif 3.6 <= u < 4.2: F = dict(eo=0, arc=1, mc=.9, mo=0, blush=.8)
    else: F = dict(mwob=1.2 * shv)
    r = .062
    f = c.fig(lx=-r - .030 + sx, ly=py - .015, lz=pz, rx=r + .030 + sx, ry=py - .015, rz=pz, lex=-1, ley=-.2, lez=-.7, rex=1, rey=-.2, rez=-.7, x=sx, flx=-.07, frx=.07, fla=-3, fra=3, hx=sx * .8, face=F, swayf=osc(c.t, T, 0, .2), **k)
    P = (f.hL + f.hR) / 2 + c.M @ V(0, .012, .008); M = c.M @ rx(-tl * -1); col = c.col * .6 + srgb('#F0E6D2') * .4
    lathe(b, P, M, [(-.075, 0), (-.075, r * .84), (-.066, r * .94), (.066, r * 1.02), (.072, r), (.070, r * .90), (.050, r * .86), (.050, 0)], np.array([col] * 6 + [srgb('#C98A4E')] * 2), m=22, rough=.25)
    if c.lod < 2:
        a = np.linspace(0, math.pi, 9); tube(b, P + M[:, 2] * (np.cos(a) * .040)[:, None] + (norm(c.M @ V(.62, .78, 0)))[None] * (r * .92 + np.sin(a) * .042)[:, None], .0115, col * .9, m=7)
        tp = P + M[:, 2] * .085
        if u < 1.95 or u > 2.85:
            blow = ramp(u, 1.05, 1.2) * (1 - ramp(u, 1.7, 1.85))
            for j, x in enumerate((-.03, .03)): e = c.M @ V(x * 1.6, .06 + .20 * blow, 0); wisp(b, tp - UP * .02 + c.M @ V(x, .01, 0), c.t + j, h=.20 - .10 * blow, r=.020, a=.6, seed=j, lean=(e[0], e[1]))
        if 3.0 < u < 3.9:   # 哈出来的一大口白气
            breath(b, c, f, (u - 3.0) / .9)


@act('scarf_fix')
def scarf_fix(c):
    """整理围巾: 抓起长长的一头 -> 甩过肩膀 -> 缩着下巴拍两下 -> 滑下来，再来"""
    b = c.buf; T = 3.8; u = c.t % T; lk = dict(c.lk); lk['scarfstyle'] = 2; c.lk = lk; red = lk['scarf']
    k = keys(c.t, [(0, dict(rx=.17, ry=.25, rz=.36, lx=-.24, ly=.06, lz=.30, bend=8, hp=16, hy=-10, twist=-4, side=0, crouch=.01, hr=0, sq=0, gz=-.6, gx=.3, o=0)),
                   (.50, dict(rx=.30, ry=.27, rz=.32, bend=4, hp=8, hy=-14, twist=-20, side=4, crouch=.05, sq=.02, o=0)),   # 往右下拉开，预备
                   (.80, dict(rx=.14, ry=.38, rz=.60, twist=6, crouch=.0, hp=-4, hy=4, gz=0, o=.30), 'i'),
                   (1.10, dict(rx=-.17, ry=.31, rz=.60, twist=28, side=-4, bend=0, hp=-8, hy=14, gx=-.6, sq=-.03, o=1), 'o'),   # 甩过肩
                   (1.30, dict(rx=-.15, ry=.27, rz=.57, twist=16, hy=4, hp=8, crouch=.02, sq=.01)),
                   (1.58, dict(rx=.09, ry=.235, rz=.545, lx=-.09, ly=.235, lz=.545, twist=0, hp=13, hy=0, side=0, gx=0, crouch=.03, hz=-.012)),
                   (2.0, dict(hr=7, hp=15, hz=-.018, crouch=.03)), (2.45, dict(hr=-6, hz=-.018, hp=12)), (2.65, dict(hr=0, hz=0, hp=4, crouch=.0, bend=-3, sq=-.02, o=1)),
                   (3.1, dict(o=0, hp=14, hy=-10, bend=5, sq=0, gz=-.6, rx=.10, ry=.25, rz=.46, lx=-.16, ly=.16, lz=.40)), (3.45, dict(rx=.17, ry=.25, rz=.36, lx=-.24, ly=.06, lz=.30))], loop=T)
    o = k.pop('o'); tuck = ramp(u, 1.5, 1.7) * (1 - ramp(u, 2.6, 2.8)); tap = tuck * abs(math.sin(c.t * 2 * math.pi * 1.9))
    k['ry'] += .035 * tap; k['ly'] += .035 * tuck * abs(math.cos(c.t * 2 * math.pi * 1.9))
    F = dict(eo=0, arc=1, mc=.9) if 1.62 < u < 2.65 else {}
    f = c.fig(rex=.8, rey=-.2, rez=-.7, lex=-.8, ley=-.3, lez=-.6, face=F, flx=-.08, **k)
    T_ = f.Mneck; n0 = f.neck - T_[:, 2] * .03; nk = lambda x, y, z: n0 + T_ @ V(x, y, z)
    # 一条长尾巴: 手抓着的样子 和 搭在肩上的样子之间换
    hold = f.hR + f.mR[:, 2] * .0; drop = V(0, 0, -1.); sw = c.M[:, 0] * .05 * math.sin(c.t * 5)
    A = [nk(.09, .10, .015), nk(.07, .165, -.03), lerp(nk(.05, .19, -.07), hold, .5) + drop * .03, hold + c.M[:, 1] * .012 + UP * .02, hold + drop * .10 + sw * .4 + c.M[:, 1] * .022, hold + drop * .20 + sw + c.M[:, 1] * .015]
    free = ramp(u, 2.72, 2.95) + (1 - ramp(u, .0, .12)) * 0
    if u > 2.0: g = nk(.055, .195, -.12); A = [A[0], A[1], nk(.055, .19, -.09), nk(.055, .195, -.18), nk(.06, .195, -.27) + sw * .5, nk(.065, .19, -.35) + sw]
    if u > 3.1: m_ = ramp(u, 3.1, 3.5); A2 = [nk(.09, .10, .015), nk(.07, .165, -.03), lerp(nk(.05, .19, -.07), hold, .5) + drop * .03, hold + c.M[:, 1] * .012 + UP * .02, hold + drop * .10 + sw * .4 + c.M[:, 1] * .022, hold + drop * .20 + sw + c.M[:, 1] * .015]; A = [lerp(p, q, m_) for p, q in zip(A, A2)]
    B = [nk(.09, .10, .015), nk(.04, .165, .0), nk(-.06, .175, .005), nk(-.155, .09, -.005), nk(-.185, -.04, -.03), nk(-.17, -.17, -.13) + sw * .3]
    K = [lerp(p, q, smooth(o * 1.35 - .07 * i)) for i, (p, q) in enumerate(zip(A, B))]; arc = math.sin(math.pi * min(max(o, 0), 1)) * (u < 1.6)
    K = np.array([p + (c.M[:, 1] * .10 + UP * .16 * (i / 5) - c.M[:, 0] * .10 * (i / 5)) * arc * (i / 5) for i, p in enumerate(K)])
    s = np.linspace(0, 5, 17); i = np.minimum(s.astype(int), 4); w = (s - i)[:, None]; P = lambda j: K[np.clip(j, 0, 5)]
    C = .5 * (2 * P(i) + (P(i + 1) - P(i - 1)) * w + (2 * P(i - 1) - 5 * P(i) + 4 * P(i + 1) - P(i + 2)) * w**2 + (3 * P(i) - P(i - 1) - 3 * P(i + 1) + P(i + 2)) * w**3)
    hint = lerp(c.M[:, 0], c.M[:, 2], smooth(o)) + 1e-3
    tube(b, C, np.interp(s, [0, 1, 5], [.030, .040, .050]), red, m=10, flat=.36, hint=hint, rough=.5)


# ---------------------------------------------------------------- 过日子
@act('gift_hide')
def gift_hide(c):
    """把礼物藏在背后: 东张西望装没事，礼物从身后露出来，赶紧换到另一边"""
    b = c.buf; T = 4.0; u = c.t % T
    k = keys(c.t, [(0, dict(bx=.12, side=-7, twist=-10, hy=12, hr=-4, gx=-.8, gz=.5, hipx=-.02, crouch=0, bend=0, hp=-6, sq=0, bh=.3)), (.55, dict(side=-9, hipx=-.03, hr=-8, hp=-8, crouch=.02)), (1.05, dict(side=-6, hr=-3, crouch=0, hp=-6)),
                   (1.35, dict(hy=-13, gx=.9, gz=-.2, hp=2, bh=1.2)), (1.60, dict(bx=.13, crouch=.04, sq=.02, twist=-14)), (1.85, dict(bx=-.12, side=7, twist=10, hipx=.02, hy=-14, gx=.8, gz=.5, crouch=0, sq=-.02, hp=-6, bh=.3), 'b'),
                   (2.4, dict(side=9, hipx=.03, hr=8, hp=-8, crouch=.02)), (2.95, dict(side=6, hr=3, crouch=0)), (3.3, dict(hy=13, gx=-.9, gz=-.2, hp=2, bh=1.2)), (3.58, dict(bx=-.13, crouch=.04, sq=.02, twist=14)), (3.85, dict(bx=.12, side=-7, twist=-10, hipx=-.02, hy=12, gx=-.8, gz=.5, crouch=0, sq=-.02, hp=-6, bh=.3), 'b')], loop=T)
    bx = k.pop('bx'); s = bx / .12; w = .35; P = V(bx * 1.15, -.285, .50); so = np.sign(s) * min(1, abs(s)); lo, ro = max(0, -so), max(0, so); tip = max(0, math.sin(c.t * 2 * math.pi / 1.05))
    oo = (.35 < u < 1.2 or 2.2 < u < 3.1); F = dict(mo=.18, mw=.30, mc=0) if oo else dict(mc=.7, mw=.9)
    f = c.fig(lx=P[0] - w / 2 + .075 * lo, ly=P[1] + .06 * lo + .02, lz=P[2] - .06 - .10 * lo, rx=P[0] + w / 2 - .075 * ro, ry=P[1] + .06 * ro + .02, rz=P[2] - .06 - .10 * ro, lex=-1, ley=-.3, lez=.1 - 1.3 * lo, rex=1, rey=-.3, rez=.1 - 1.3 * ro, flx=-.075, frx=.075, flp=16 * tip, frp=16 * tip, flz=.012 * tip, frz=.012 * tip, z=.012 * tip, face=F, sway=-s * .3, **k)
    M = c.M @ ry(5 * s) @ rz(-6 * s); q = c.W(P + V(k['hipx'] * .5, -.02, .012 * tip)); col = c.col * .55 + srgb('#7FC4C0') * .45
    rbox(b, q, M, V(w, .20, .24), col, r=.012); rbox(b, q + M[:, 2] * .125, M, V(w + .022, .222, .052), col * .82, r=.010)
    rbox(b, q + M[:, 2] * .012, M, V(.044, .228, .284), GOLD, r=.006); rbox(b, q + M[:, 2] * .012, M, V(w + .028, .044, .284), GOLD, r=.006)
    bow(b, q + M[:, 2] * .162, M, .115, GOLD)
    if c.lod < 2 and oo:   # 吹口哨的小音符
        for i in range(2):
            v = (c.t * .9 + i * .5) % 1; g = -s; p = f.hc + c.M @ V(g * (.27 + .06 * v) + .02 * math.sin(v * 9), .16, .20 + .20 * v); r = .020 * math.sin(math.pi * v)**.5
            if r > .004: ell(b, p, c.M @ ry(-25), V(r * 1.25, r * .8, r), DARK, n=6, m=9); tube(b, np.stack([p + c.M @ V(-r * 1.1, 0, 0), p + c.M @ V(-r * 1.1, 0, r * 3.6), p + c.M @ V(-r * 2.4, 0, r * 2.8)]), r * .28, DARK, m=5)


@act('wave_bye')
def wave_bye(c):
    """挥手送人: 踮着脚使劲挥 -> 慢下来 -> 手停在半空，笑收住 -> 又补一个大的"""
    T = 4.4; u = c.t % T
    k = keys(c.t, [(0, dict(A=1, rx=.37, rz=.88, ry=.08, z=.035, tp=1, side=-7, bend=-3, hp=-9, hr=-5, lx=-.26, ly=.02, lz=.30, gz=.2, crouch=-.01, slump=0)), (1.6, dict(A=1, rx=.37, rz=.88, z=.035, tp=1, side=-7, hp=-9)),
                   (2.15, dict(A=.35, rx=.35, rz=.80, z=0, tp=0, side=-2, hp=-2, bend=0, hr=0, crouch=.01)), (2.7, dict(A=0, rx=.31, rz=.70, ry=.14, hp=5, slump=.15, gz=0)), (3.25, dict(A=0, rx=.25, rz=.50, ry=.20, hp=13, bend=5, slump=.45, crouch=.025, gz=-.5, lx=-.15, ly=.19, lz=.40)),
                   (3.60, dict(crouch=.055, bend=9, rx=.27, rz=.42, hp=10)), (3.95, dict(A=1, rx=.38, rz=.92, ry=.06, z=.05, tp=1, side=-9, bend=-5, hp=-12, slump=-.2, crouch=-.02, lx=-.28, ly=.0, lz=.34, gz=.3, hr=-7), 'b')], loop=T)
    A, tp = k.pop('A'), k.pop('tp'); a = 2 * math.pi * c.t / .55 if True else 0; s = math.sin(a) * A
    k['rx'] += .10 * s; k['rz'] -= .06 * s * s - .02 ; k['side'] += 4.5 * s; k['hr'] += 3 * math.sin(a - .7) * A; k['z'] += .014 * abs(math.cos(a)) * A * tp; k['hipx'] = -.02 * tp - .012 * s
    sad = ramp(u, 2.3, 3.0) * (1 - ramp(u, 3.6, 3.85)); m0 = c.face.get('mc', .35)
    F = dict(mc=lerp(max(m0, .8), -.25, sad), mo=max(c.face.get('mo', 0), .55) * (1 - ramp(u, 1.8, 2.2) + ramp(u, 3.75, 3.95)), ba=lerp(c.face.get('ba', 0), 20, sad), bh=lerp(.5, 0, sad))
    c.fig(rex=1, rey=-.3, rez=-.75, rsh=.035 * A, flp=26 * tp, frp=26 * tp, sway=.35 * s, swayf=.2 * tp, face=F, **k)


@act('letter_read')
def letter_read(c):
    """看一封信: 一行行看下去 -> 停住 -> 贴在胸口，仰头笑一下"""
    b = c.buf; T = 5.0; u = c.t % T
    k = keys(c.t, [(0, dict(py=.33, pz=.455, a=-24, sp=.145, hp=15, hy=0, hr=0, bend=5, crouch=.01, sq=0, gz=-.5, slump=.1)), (2.0, dict(hp=17, gz=-1, bend=7, pz=.45)), (2.45, dict(py=.33, a=-24, sp=.145, hp=17, bend=7, crouch=.01, bh=0)), (2.75, dict(hp=17, bh=.9, sq=-.015, crouch=0)),
                   (3.35, dict(py=.235, pz=.475, a=2, sp=.075, hp=-6, hr=8, bend=-4, crouch=.02, sq=.02, slump=0, bh=.5), 's'), (3.75, dict(hp=-9, hr=9, crouch=.0, sq=-.01)), (4.3, dict(py=.235, pz=.48, a=2, sp=.075, hp=-7, hr=-6, crouch=.015, bend=-4)), (4.8, dict(py=.33, pz=.455, a=-24, sp=.145, hp=15, hr=0, bend=5, bh=0, gz=-.5))], loop=T)
    py, pz, a, sp = k.pop('py'), k.pop('pz'), k.pop('a'), k.pop('sp'); hug = ramp(u, 2.9, 3.3) * (1 - ramp(u, 4.35, 4.7))
    ln = (u / .62) % 1; read = (1 - ramp(u, 2.0, 2.3)) if u < 4.7 else 0; sc = lerp(-1, 1, min(ln / .8, 1)) if ln < .8 else lerp(1, -1, ease((ln - .8) / .2))
    k['hy'] += read * -5 * sc; gx = read * .9 * sc; tr = .003 * ramp(u, 2.2, 2.5) * (1 - ramp(u, 3.0, 3.2)) * math.sin(c.t * 40)
    F = dict(eo=0, arc=1, mc=.9, blush=.7, mo=0) if 3.12 < u < 4.5 else (dict(eo=min(c.face.get('eo', 1), .8) if c.face.get('eo', 1) > .3 else .8, mc=lerp(.1, .55, ramp(u, 2.0, 2.9)), mo=.12 * ramp(u, 2.2, 2.5), mw=.8))
    up = c.M @ rx(-a * 1.0 * -1) @ V(0, 0, 1)
    f = c.fig(lx=-sp, ly=py - .02, lz=pz - .015 + tr, rx=sp, ry=py - .02 + .03 * hug, rz=pz - .015 + tr + .03 * hug, lex=-1, ley=-.3, lez=-.6, rex=1, rey=-.3, rez=-.6, gx=gx, face=F, side=osc(c.t, T, 0, 2), hipx=osc(c.t, T, 0, .012), **k)
    mid = (f.hL + f.hR) / 2; M = MF(c.M @ rx(-a) @ V(0, 0, 1), c.M[:, 1]); p = mid + M[:, 2] * .035 + M[:, 1] * lerp(.005, -.045, hug)
    paper(b, p, M, .28, .30, srgb('#FBF6EA'), fold=.022 * (1 - .8 * hug))
    # 信封夹在信纸外面: 看的人一眼认出是信
    q = p + M[:, 1] * lerp(.020, .016, hug) - M[:, 2] * .055; rbox(b, q, M, V(.225, .010, .150), srgb('#E3C08C'), r=.004)
    e = q + M[:, 1] * .007; tube(b, np.stack([e + M @ V(-.108, 0, .070), e + M @ V(0, .001, -.008), e + M @ V(.108, 0, .070)]), .0042, srgb('#A9834F'), m=5)
    if c.lod < 2: ell(b, e + M @ V(0, .001, -.008), M, V(.020, .006, .020), GOLD, n=6, m=12)


@act('shopping_bags')
def shopping_bags(c):
    """拎两大袋菜: 左一步右一步地挪，放下歇口气，又咬牙拎起来"""
    b = c.buf; T = 3.6; u = c.t % T
    k = keys(c.t, [(0, dict(w=1, dn=0, bend=8, crouch=.03, hp=-4, slump=.3, sq=0)), (1.75, dict(w=1, dn=0, bend=8, crouch=.03, hp=-4)), (2.0, dict(w=0, dn=1, bend=14, crouch=.075, hp=6, sq=.02), 'i'), (2.30, dict(bend=-6, crouch=.045, hp=-14, slump=0, sq=-.02)), (2.65, dict(bend=2, crouch=.07, hp=8, slump=.4, sq=.01)),
                   (2.95, dict(dn=1, w=0, bend=16, crouch=.10, hp=2, slump=.3, sq=.04)), (3.3, dict(dn=-.25, w=.3, bend=-2, crouch=.0, hp=-10, sq=-.03), 'b'), (3.55, dict(dn=0, w=1))], loop=T)
    w, dn = k.pop('w'), k.pop('dn'); a = 2 * math.pi * u / .9; s = math.sin(a) * w; cz = math.cos(a)
    ez = .300 - .020 * dn; l = max(0, s); r = max(0, -s)
    str_ = ramp(u, 2.8, 2.95) * (1 - ramp(u, 3.3, 3.5)); rest = 2.1 < u < 2.8
    F = dict(eo=0, arc=-.6, ba=-18, mc=-.5, mo=.35, teeth=2.6, mw=1.1) if str_ > .5 else (dict(mo=.45, mw=.6, mc=.0, eo=0, arc=-1) if rest else dict(ba=c.face.get('ba', 0) + 8))
    sw = 6 * math.sin(a - .9) * w
    f = c.fig(lx=-.315 + .012 * s, ly=.03, lz=ez + .035 * s, rx=.315 + .012 * s, ry=.03, rz=ez - .035 * s, lex=-.25, ley=-1, lez=0, rex=.25, rey=-1, rez=0, lsh=-.02, rsh=-.02, side=10 * s, hipx=.035 * s, hr=-7 * s, twist=-5 * cz * w, flz=.055 * l, frz=.055 * r, flx=-.105, frx=.105, flp=-14 * l, frp=-14 * r, z=0, face=F, sway=-.6 * s, **k)
    cols = (srgb('#E9E4D8'), c.col * .6 + srgb('#6FAE8E') * .4); G1, G2, OR, BR = srgb('#5E9E45'), srgb('#8CBF5A'), srgb('#EE8A2C'), srgb('#D99A55')
    for i, (h, sd) in enumerate(((f.hL, -1), (f.hR, 1))):
        M = c.M @ ry(sw * (1 - max(dn, 0))) @ rx(4 * math.cos(a) * w) @ rz(sd * -14); S = V(.22, .25, .20); hd = .078; p = h - M[:, 2] * .012; bt = p - M[:, 2] * (hd + S[2]); lift = max(0, .012 - bt[2] + c.pos[2]); p = p + UP * lift; tp = p - M[:, 2] * (hd + .01)
        bag(b, p, M, S, cols[i], handle=hd)
        at = lambda x, y, z: tp + M @ V(x, y, z)
        if i == 0:   # 大葱和胡萝卜
            for j in range(3): x = -.05 + .04 * j; tube(b, np.stack([at(x * .6, .05, -.04), at(x, .075, .08), at(x * 1.6 - .01, .115 + .012 * j, .19 + .02 * (j % 2))]), np.array([.015, .014, .010]), np.array([srgb('#EFF2DC'), G2, G1])[[0, 0, 0, 0, 1, 2, 2, 2, 2]], m=7)
            if c.lod < 2:
                for j in range(2): q = at(.045, -.02 - .06 * j, .0); cyl(b, q - M[:, 2] * .02, q + M @ V(.015, 0, .055), .018, OR, r2=.026, m=9); tube(b, np.stack([q + M @ V(.015, 0, .055), q + M @ V(.03, .01, .12)]), .010, G1, m=6)
        else:        # 长面包和白菜
            tube(b, np.stack([at(-.045, .04, -.05), at(-.055, .07, .09), at(-.06, .09, .21)]), np.array([.030, .033, .024]), BR, m=10)
            for j in range(3 if c.lod < 2 else 0): q = at(-.054 - .002 * j, .066 + .012 * j, .05 + .055 * j); tube(b, np.stack([q + M @ V(-.018, .029, -.012), q + M @ V(.0, .035, .0), q + M @ V(.020, .027, .014)]), .0065, srgb('#F3DDB0'), m=5)
            for j in range(4 if c.lod < 2 else 2): g = j * 1.57; ell(b, at(.045 + .022 * math.cos(g), -.02 + .03 * math.sin(g), .035), M @ rz(g * 57.3) @ ry(18), V(.022, .045, .062), G2 if j % 2 else srgb('#CFE3A0'), n=7, m=9)
    if c.lod < 2 and rest: breath(b, c, f, (u - 2.12) / .75)
    if c.lod < 2: drops(b, f.hc + UP * .20, c.t, 4, spread=.34, up=.06, r=.018, period=.9)


@act('look_up')
def look_up(c):
    """抬头看天: 手搭凉棚，从左看到右，越仰越后，差点仰过去"""
    T = 4.6; u = c.t % T
    k = keys(c.t, [(0, dict(bend=-8, hp=-20, hy=20, hr=5, hipy=.03, hipx=-.015, crouch=.01, z=0, fly=.03, fry=-.03, frz=0, frp=0, lx=-.21, ly=-.10, lz=.36, side=2, v=1, sq=0)), (1.5, dict(hy=-16, hr=-6, hipx=.02, hp=-24, bend=-10, side=-2)), (2.4, dict(hy=-10, hp=-29, bend=-17, hipy=.05, side=0, v=1, z=0)),
                   (2.70, dict(bend=-26, hp=-22, hipy=.05, v=.0, lx=-.42, ly=.08, lz=.66, frz=.08, fry=-.02, frp=-10, side=-5, sq=-.02, hy=0), 'i'), (2.95, dict(fry=-.17, frz=0, frp=12, bend=-14, crouch=.05, lz=.56, ly=.18, sq=.03, hipy=-.05), 'o'), (3.25, dict(bend=6, hp=0, crouch=.03, hipy=-.01, side=2, sq=0, lz=.44)),
                   (3.75, dict(fry=-.03, frp=0, frz=0, bend=-2, hp=-8, hipy=.0, crouch=.01, v=.6, lx=-.21, ly=-.10, lz=.36, side=0)), (4.2, dict(v=1, hp=-18, bend=-7, hy=14, hipy=.03))], loop=T)
    v = min(max(k.pop('v'), 0), 1); h = head_at(c, k); q = on_head(h, .74, .62, .40, .048); fl = V(.42, .10, .62) + V(.0, .06, .10) * math.sin(u * 16) * (2.5 < u < 3.1)
    R = lerp(fl, q, ease(v)) + V(.10, .06, 0) * math.sin(math.pi * v)
    F = dict(eo=1.3, bh=1.4, mo=.75, mw=.7, mc=-.2) if 2.5 < u < 3.15 else (dict(mc=.8, mo=.2, eo=1) if 3.15 <= u < 3.8 else dict(mo=max(c.face.get('mo', 0), .30), mw=.75, gz=.9, bh=max(c.face.get('bh', 0), .6)))
    f = c.fig(rx=R[0], ry=R[1], rz=R[2], rex=1, rey=-.1, rez=-.6, rsh=.03, lex=-1, ley=-.7, lez=.1, flx=-.10, frx=.10, face=F, swayf=-.3, sway=osc(c.t, 2.3, 0, .3), wind=.15, **k)
    if v > .8:   # 摊平的手掌，像帽檐
        p1 = f.hc + f.Mh @ (norm(V(.30, .84, .47)) * (f.hrs + .040)); s = (v - .8) / .2; e = p1 - f.hR; x = norm(e); z = norm(UP - x * x[2]); ell(c.buf, f.hR + e * .62 * s, np.stack([x, np.cross(z, x), z], 1), V(.085 * s + .02, .052, .024), c.lk['skin'], n=8, m=12)


@act('clap')
def clap(c):
    """鼓掌: 越拍越快越拍越高，左边拍拍右边拍拍，最后两手一张"""
    T = 2.8; u = c.t % T; ts = [.0, .36, .72, 1.04, 1.32, 1.58, 1.82, T]; b = c.buf
    j = max(i for i in range(len(ts) - 1) if ts[i] <= u + 1e-9); g = ts[j + 1] - ts[j]; v = (u - ts[j]) / g; last = j == len(ts) - 2; w_ = min(max((v * g - .030) / (g - .050), 0), 1)   # 合上时贴住一小会儿，24 帧也拍得实
    op = math.sin(math.pi * w_**.75) if not last else math.sin(math.pi * w_)**.7   # 0 合上 1 张开
    wide = 1.12 if not last else 1.7; near = max(0, 1 - min(v, 1 - v) * g / .07)
    k = keys(c.t, [(0, dict(cx=0, z_=.50, twist=0, side=0, hr=0, hp=0)), (.36, dict(cx=-.05, twist=12, side=-4, hr=-6, z_=.51)), (.72, dict(cx=-.05, hr=-4, z_=.52)), (1.04, dict(cx=.05, twist=-12, side=4, hr=6, z_=.53)), (1.32, dict(cx=.05, hr=4, z_=.545)), (1.58, dict(cx=0, twist=0, side=0, hr=0, z_=.555, hp=-5)), (1.82, dict(z_=.565, hp=-8)), (2.30, dict(z_=.60, hp=-12)), (2.7, dict(z_=.51, hp=2))], loop=T)
    cx, z_ = k.pop('cx'), k.pop('z_'); x = .050 + .185 * op * wide; hopz = (.075 * math.sin(math.pi * v)**1 if last else .018 * math.sin(math.pi * v))
    F = {} if c.face.get('mc', .35) < .1 or c.face.get('mo', 0) > .1 else dict(mc=1, mo=.35 + .4 * op * last, mw=1.1)
    f = c.fig(face=F, lx=cx - x, rx=cx + x, ly=.275 - .07 * op * wide, ry=.275 - .07 * op * wide, lz=z_ - .015 * op + (.16 * op if last else 0), rz=z_ + .02 * op + (.16 * op if last else 0), lex=-1, ley=-.3, lez=-.6, rex=1, rey=-.3, rez=-.6, z=hopz, crouch=.030 * near + .004, sq=.022 * near - (.02 if last else .0) * op, bend=3 + 4 * near, hipx=cx * .4, flx=-.09, frx=.09, flp=22 * op * last, frp=22 * op * last, swayf=.4 * op, sway=osc(c.t, T, 0, .3), **k)
    if c.lod < 2 and v * g < .085:   # 拍响那一下的小短线
        w = v * g / .085; m = (f.hL + f.hR) / 2
        for i in range(5): a = math.radians(20 + 35 * i); d = c.M @ V(math.cos(a), .25, math.sin(a)); tube(b, np.stack([m + d * (.085 + .05 * w), m + d * (.115 + .085 * w)]), .0075 * (1 - w) + .001, GOLD, m=6, emit=.6)


# ---------------------------------------------------------------- 秋天
@act('leaf_sweep')
def leaf_sweep(c):
    """扫落叶: 左一下右一下扫成堆，刚直起腰，一片叶子又落在头顶"""
    b = c.buf; T = 4.2; u = c.t % T; W = c.W
    k = keys(c.t, [(0, dict(bx=.22, by=.36, bz=.03, rx=.18, ry=.27, rz=.51, twist=-14, bend=14, crouch=.03, hp=10, hy=-6, side=4, hipx=.025, gz=-.5, gx=.2, sq=0, bh=0, eo=1)), (.42, dict(bx=-.26, by=.40, bz=.012, rx=.08, twist=18, side=-5, hipx=-.025, hy=12, crouch=.05, gx=-.4), 'i'), (.60, dict(bx=-.33, by=.36, bz=.07, twist=22), 'o'),
                   (1.0, dict(bx=.24, by=.34, bz=.07, rx=.17, twist=-16, side=4, hipx=.025, hy=-6, crouch=.03, gx=.2)), (1.12, dict(bz=.03)), (1.50, dict(bx=-.26, by=.40, bz=.012, rx=.08, twist=18, side=-5, hipx=-.025, hy=12, crouch=.05, gx=-.4), 'i'), (1.68, dict(bx=-.32, by=.36, bz=.06, twist=22, bend=14, hp=10), 'o'),
                   (2.2, dict(bx=-.02, by=.36, bz=.015, rx=.11, ry=.26, rz=.53, twist=0, side=0, hipx=0, hy=0, bend=-4, hp=-6, crouch=0, gz=0, gx=0, sq=-.015)), (2.88, dict(bend=-2, hp=-4, eo=1)), (2.98, dict(hp=3, crouch=.02, sq=.025, bh=0), 'o'), (3.15, dict(hp=0, gz=1, gx=0, bh=1.1, crouch=.0, sq=0)), (3.45, dict(gz=1, eo=.55, bh=-.2, hr=0)), (3.75, dict(gz=0, eo=.55, hp=4, bend=4)), (4.1, dict(bx=.22, by=.35, bz=.06, rx=.18, ry=.27, rz=.51, twist=-14, bend=14, eo=1))], loop=T)
    B = V(k.pop('bx'), k.pop('by'), k.pop('bz')); R = V(k['rx'], k['ry'], k['rz']); d = norm(B - R); Lh = R + d * .21; e = k.pop('eo')
    F = dict(eo=min(e, c.face.get('eo', 1))) if u > 2.9 else {}
    if 3.1 < u < 3.95: F.update(mc=-.25, mw=.8, mo=0)
    f = c.fig(y=-.04, lx=Lh[0] - .015, ly=Lh[1], lz=Lh[2], lex=-.9, ley=-.1, lez=-.4, rex=.9, rey=-.4, rez=-.5, flx=-.10, frx=.10, fly=.03, fry=-.03, face=F, sway=-k['twist'] / 40, **k)
    h0, h1 = f.hR, f.hL; d = norm(h1 - h0); o = V(0, 0, 0); vel = -k['twist'] / 40; tp = c.W(B + V(0, -.04, 0)); L = np.linalg.norm(tp - h0)
    d = norm(tp - h0) if u > 9 else d; L = (h0[2] - c.pos[2] - .015 - B[2]) / max(-d[2], .2); L = min(L, .72)
    e0 = h0 + d * (L - .17); e1 = h0 + d * L; tube(b, np.stack([h0 - d * .065, e0]), .0125, WOOD, m=8)
    S = norm(np.cross(d, c.M[:, 1])); N = np.cross(S, d); v = np.linspace(0, 1, 7); lag = c.M[:, 0] * np.clip(vel, -1, 1) * .05
    C = e0 + (v * .19)[:, None] * d + (v**2)[:, None] * lag; ww = np.interp(v, [0, .15, .5, 1], [.022, .042, .090, .135]); tt = np.interp(v, [0, .15, 1], [.022, .030, .042])
    C = np.concatenate([C, C[-1:] + d * .002]); ww = np.append(ww, .001); tt = np.append(tt, .001); straw = srgb('#D9B45C'); loft(b, C, S * ww[:, None], N * tt[:, None], 14, np.array([straw * .75, straw * .8] + [straw] * 6))
    if c.lod < 2:
        torus(b, e0 + d * .035, np.stack([S, N, d], 1) @ np.diag([1.25, .85, 1]), .042, .008, srgb('#4E8FB8'), n=14, m=6)
        for x in (-.6, -.3, 0, .3, .6): tube(b, np.stack([e0 + d * .06 + S * x * .05 + N * .034, C[5] + S * x * .12 + N * .043]), .0035, straw * .6, m=4)
    # 叶子: 一堆 + 被扫起来的 + 最后飘到头顶那片
    rg = np.random.default_rng(7100 + c.i); q = rg.random((22, 6)); npl = 13 if c.lod < 2 else 7
    for i in range(npl): a = q[i, 0] * 6.28; r = .13 * q[i, 1]**.5; leaf(b, W(-.36 + r * math.cos(a), .30 + r * .8 * math.sin(a), .018 + .065 * (1 - r / .13) * q[i, 2]), c.M @ rz(q[i, 3] * 360) @ rx(-25 + 50 * q[i, 4]) @ ry(-20 + 40 * q[i, 5]), .046 + .014 * q[i, 5], LEAFC[i % 6])
    for i in range(9 if c.lod < 2 else 4):
        w0 = 0 if i % 2 == 0 else 1.08; x0 = .20 - .30 * q[i + 13, 0]; y0 = .30 + .14 * q[i + 13, 1]; t0 = w0 + lerp(.30, .44, (x0 - .20) / -.30); s = min(max((u - t0) / .45, 0), 1); s = ease_out(s)
        gone = ramp(u, 3.7, 4.15); x = lerp(x0, -.36 + .10 * (q[i + 13, 2] - .5), s); z = .014 + .16 * math.sin(math.pi * s) * q[i + 13, 3]; sc = 1.
        if gone > 0 and u > 3.7: x = lerp(x, x0, 1); z = .014 + .35 * (1 - ease_in(gone)); sc = min(1, gone * 4)   # 新的又落下来
        leaf(b, W(x, y0, z), c.M @ rz(q[i + 13, 4] * 360 + 300 * s + 90 * (1 - gone) * (u > 3.7)) @ rx(-15 + 200 * math.sin(math.pi * s) * q[i + 13, 5]), .050 * sc, LEAFC[(i + 2) % 6])
    top = f.hc + f.Mh @ (norm(V(.10, .52, .85)) * f.hrs * 1.03); s = ramp(u, 1.7, 2.92) if u > 1.7 else 0; s = (u - 1.7) / 1.22
    if 0 < s < 1: g = 1 - s; leaf(b, top + c.M @ V(.16 * math.sin(s * 9) * g, .05 * math.cos(s * 7) * g, .48 * g), c.M @ ry(35 * math.cos(s * 9) * g) @ rx(-31 * s) @ rz(20 + 42 * s), .080 * min(1, s * 6), LEAFC[0])
    elif u >= 2.92 or u < .42:   # 停在头顶，下一轮一扭身掉下去
        if u >= 2.92: leaf(b, top + f.Mh[:, 2] * .006, f.Mh @ rx(-31) @ rz(62), .080, LEAFC[0], curl=-.16)
        else: g = u / .42; leaf(b, top + c.M @ V(.38 * ease_out(g * 1.3), .04 * g, -.75 * g * g), c.M @ rx(-31) @ rz(62 + 200 * g) @ rx(160 * g), .080 * (1 - .5 * g), LEAFC[0])


@act('leaf_throw')
def leaf_throw(c):
    """把落叶扬起来: 蹲下搂一大把 -> 一跳往上扬 -> 张着胳膊淋叶子雨"""
    b = c.buf; T = 3.6; u = c.t % T; W = c.W; t0 = .94
    k = keys(c.t, [(0, dict(crouch=.10, bend=30, hp=-6, lx=-.22, ly=.30, lz=.14, rx=.22, ry=.30, rz=.14, z=0, hipy=-.04, sq=0, side=0, fp=0, hr=0, lsh=0, rsh=0)), (.40, dict(crouch=.14, bend=44, hp=-16, lx=-.12, ly=.33, lz=.10, rx=.12, ry=.33, rz=.10, hipy=-.08, sq=.02)), (.62, dict(crouch=.13, bend=34, lx=-.10, ly=.30, lz=.20, rx=.10, ry=.30, rz=.20)), (.80, dict(crouch=.15, bend=38, lz=.14, rz=.14, sq=.03)),
                   (1.02, dict(z=.13, crouch=-.02, bend=-9, hp=-18, lx=-.30, ly=.16, lz=.90, rx=.30, ry=.16, rz=.90, hipy=0, sq=-.04, fp=1, lsh=.04, rsh=.04), 'o'), (1.16, dict(z=.12, lx=-.37, ly=.08, lz=.88, rx=.37, ry=.08, rz=.88)), (1.38, dict(z=0, crouch=.06, sq=.04, fp=0, lz=.72, rz=.72), 'i'), (1.60, dict(z=.0, crouch=.0, sq=0, bend=-10, hp=-20, lx=-.41, ly=.10, lz=.70, rx=.41, ry=.10, rz=.70, side=-6, hr=-7)),
                   (2.15, dict(side=7, hr=8, crouch=.02, lz=.62, rz=.76)), (2.70, dict(side=-6, hr=-7, crouch=.0, lz=.74, rz=.62, hp=-16, bend=-7, lsh=.02, rsh=.02)), (3.15, dict(side=0, hr=0, bend=6, hp=0, lx=-.34, ly=.18, lz=.44, rx=.34, ry=.18, rz=.44, crouch=.04, lsh=0, rsh=0))], loop=T)
    fp = k.pop('fp'); F = {} if c.face.get('mc', .35) < 0 else (dict(eo=0, arc=1, mo=.9, mc=1, mw=1.15) if .95 < u < 2.9 else dict(mc=.8))
    f = c.fig(y=-.05, flp=30 * fp, frp=22 * fp, flx=-.11, frx=.11, lex=-.9, ley=-.4, lez=-.3, rex=.9, rey=-.4, rez=-.3, face=F, swayf=.5 * fp, sway=-k['side'] / 9, **k)
    m = (f.hL + f.hR) / 2; n = 30 if c.lod == 0 else 20 if c.lod == 1 else 12; q = np.random.default_rng(7300 + c.i).random((n, 8)); g0 = ramp(u, .15, .55)
    p0 = c.W(0, .10, .92)
    for i in range(n):
        a = q[i, 0] * 6.283; rr = .16 + .33 * q[i, 1]**.6; land = c.pos + c.M @ V(rr * math.cos(a), .06 + rr * .95 * math.sin(a), .012 + .02 * q[i, 2]); M0 = rz(q[i, 3] * 360) @ rx(-14 + 28 * q[i, 4])
        if u < t0:   # 地上 -> 搂进手里
            a2 = q[i, 5] * 6.28; own = m + c.M @ V(.075 * math.cos(a2) * q[i, 6], .055 * math.sin(a2) + .03, .03 + .085 * q[i, 7])
            s = ease(min(max((u - .10 - .25 * q[i, 6]) / .32, 0), 1)) if i % 5 else 0; p = lerp(land, own, s) + UP * .05 * math.sin(math.pi * s); M = c.M @ M0 @ rx(70 * s * (q[i, 2] - .3))
        elif i % 5 == 0: p = land; M = c.M @ M0
        else:
            v = u - t0; rise = .16 + .34 * q[i, 2]; tr = .22 + .06 * q[i, 4]; tf = 1.15 + 1.0 * q[i, 5]; top = p0 + c.M @ V(rr * 1.0 * math.cos(a), .02 + rr * math.sin(a), rise)
            own = m
            if v < tr: s = ease_out(v / tr); p = lerp(p0 + c.M @ V(.10 * math.cos(a), .08 * math.sin(a), 0) - UP * .10, top, s)
            else:
                s = min((v - tr) / tf, 1); s2 = s * (.55 + .45 * s); fl = math.sin(math.pi * min(s, 1)); p = lerp(top, land, s2) + c.M @ V(.07 * math.sin(v * 5 + a * 3), .05 * math.cos(v * 4.3 + a * 2), 0) * fl
                r2 = (c.M.T @ (p - c.pos))   # 别从头和身子里穿过去
                e = math.hypot(r2[0], r2[1] + .06); lim = .33 if r2[2] < 1.12 else .33 * max(0, 1 - (r2[2] - 1.12) / .12)
                if e < lim: k2 = lim / max(e, 1e-3); p = c.pos + c.M @ V(r2[0] * k2, (r2[1] + .06) * k2 - .06, r2[2])
            sp = (1 if v < tr + tf else 0); s = min(v / (tr + tf), 1); M = c.M @ rz(q[i, 3] * 360 + 420 * (1 - s) * (q[i, 6] - .5)) @ rx(lerp(-14 + 28 * q[i, 4], 260 * (q[i, 7] - .5) + 60 * math.sin(v * 6 + a), min(1, (1 - s) * 5)))
        leaf(b, p, M, .050 + .016 * q[i, 6], LEAFC[i % 6])
