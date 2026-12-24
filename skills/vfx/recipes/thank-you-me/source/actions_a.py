"""动作 A 组: 15 个。前六个是镜头要凑近拍的主角段落。"""
from act import *

PER = dict(desk_sleep=4.6, mirror_smile=4.6, box_out=4.8, stairs_cry=5.0, noodle_burn=4.2, first_done=4.8, bed_alarm=4.4, teeth_brush=3.0, sneeze=3.4,
           strap_doze=4.2, key_lost=3.8, coffee_spill=3.6, tie_fix=4.4, package_open=4.4, queue_wait=4.4)


# ---------------------------------------------------------------- 小工具
def merge(b, src, fP, fC=None, emit=0.):
    """把另一个缓冲里的网格变换后并进来"""
    for k, (P, F, C, M) in src.pack().items():
        d = b.d.setdefault(k, dict(P=[], F=[], C=[], M=[], n=0)); P = fP(P)
        if fC is not None: C = C.copy(); C[:, :3] = fC(C[:, :3])
        if emit: M = M.copy(); M[:, 1] += emit
        d['P'].append(P); d['F'].append(F + d['n']); d['C'].append(C); d['M'].append(M); d['n'] += len(P)


def glass(b, c, M, size, col, alpha=.3, **k):
    rbox(b, c, M, size, col, r=.004, q=1, mat='veil', **k); b.d['veil']['M'][-1][:, 2] = alpha


def steam(b, p, t, M, amp=1., h=.30, w=.050, seed=0, alpha=.55):
    """一缕软热气: 朝着 M 前方的薄带子，扭着往上飘，边上和两头都淡到没有"""
    n, m = 16, 7; v = np.linspace(0, 1, n)[:, None]; x = np.linspace(-1, 1, m)[None]; q = v * 2.3 - t * 1.15 + seed * .37
    cx = (.012 + .055 * v) * np.sin(q * 3.1 + seed) * amp; ww = w * (.45 + .95 * v) * (1 + .35 * np.sin(q * 5.3 + 1.7 * seed)) * amp
    P = p + (cx + ww * x)[..., None] * M[:, 0] + (h * amp * v + 0 * x)[..., None] * V(0, 0, 1) + (.018 * np.sin(q * 4.1 + x * 1.2))[..., None] * M[:, 1]
    b.add(P.reshape(-1, 3), grid_faces(n, m, False), (1, 1, 1), emit=.30, rough=1., mat='veil')
    fl = .72 + .28 * np.sin(q * 6.7 + 2 * seed); b.d['veil']['M'][-1][:, 2] = (alpha * (1 - x * x)**1.5 * np.sin(math.pi * np.clip(v * .93 + .05, 0, 1))**.9 * (1 - .45 * v) * fl).ravel()


def nopack(c, **k):
    """靠着椅背、台阶、床的时候把双肩包拿掉，免得插进去"""
    c.lk = dict(c.lk, extra=tuple(e for e in c.lk['extra'] if e[0] != 'pack'), **k)


def shake(t, f=5.): return math.sin(2 * math.pi * f * t)


def line(b, pts, r, col, m=7, **k): tube(b, np.array(pts, float), r, col, m=m, **k)


# ================================================================ 1 加班睡着
@act('desk_sleep')
def desk_sleep(c):
    """趴着睡，鼻涕泡越吹越大 -> 啪，惊醒 -> 闭着眼敲两下键盘 -> 一头栽回去"""
    nopack(c); b = c.buf; T = PER['desk_sleep']; u = c.t % T; far = c.lod == 2; h = .32
    table(b, c.W(0, .37, 0), c.R(), .88, .42, h, srgb('#B98A5E'))
    # 椅子
    ch = srgb('#4A5568'); rbox(b, c.W(0, -.08, .183), c.R(), V(.32, .28, .035), ch, r=.015); rbox(b, c.W(0, -.265, .42), c.R() @ rx(-6), V(.30, .035, .24), ch, r=.016)
    cyl(b, c.W(0, -.08, .03), c.W(0, -.08, .17), .022, METAL, m=8)
    if not far:
        cyl(b, c.W(0, -.235, .17), c.W(0, -.262, .36), .014, METAL, m=7)
        for i in range(5): a = i * 72 * R2; line(b, [c.W(0, -.08, .035), c.W(math.cos(a) * .15, -.08 + math.sin(a) * .15, .022)], .014, METAL)
    # 笔记本: 斜着朝他也朝外
    M = c.R(-114); p = c.W(.275, .37, h + .009); rbox(b, p, M, V(.27, .19, .016), srgb('#8D95A1'), r=.006)
    hg = p + M[:, 1] * .095 + M[:, 2] * .006; Ml = M @ rx(14); lc = hg + Ml[:, 2] * .098
    rbox(b, lc, Ml, V(.27, .012, .19), srgb('#8D95A1'), r=.006); fl = 1 + .06 * noise1(c.t * 5, 3)
    rbox(b, lc - Ml[:, 1] * .005, Ml, V(.246, .006, .166), srgb('#9FC6F0'), r=.002, emit=1.25 * fl)
    if not far:
        rbox(b, p + M[:, 2] * .007 + M[:, 1] * .022, M, V(.225, .085, .005), srgb('#3A404C'), r=.002)
        for i, (x, w, cc) in enumerate(((-.05, .11, '#FFFFFF'), (-.02, .17, '#5C86C4'), (-.045, .12, '#5C86C4'), (-.03, .15, '#F0B45A'))):
            rbox(b, lc - Ml[:, 1] * .0085 + Ml[:, 0] * x + Ml[:, 2] * (.055 - i * .036), Ml, V(w, .002, .014), srgb(cc), r=.0008, q=1, emit=.9)
    # 台灯
    lb = c.W(.36, .22, h); lg = srgb('#E0B04C'); cyl(b, lb, lb + V(0, 0, .022), .055, lg, m=14); j = c.W(.42, .16, h + .24); hd = c.W(.27, .25, h + .40)
    line(b, [lb + V(0, 0, .02), j], .010, METAL); line(b, [j, hd], .010, METAL); D = norm(c.M @ V(-.42, .10, -1.)); X = norm(np.cross(D, c.M[:, 1])); Mh = np.stack([X, np.cross(D, X), D], 1)
    lathe(b, hd - D * .03, Mh, [(0, 0), (0, .026), (.03, .034), (.085, .078), (.09, .072), (.05, .040), (.05, 0)], lg, m=16); ell(b, hd + D * .035, Mh, V(.036, .036, .030), srgb('#FFE2A8'), n=7, m=10, emit=5)
    # 杯子、摊开的纸
    if not far:
        mug(b, c.W(-.36, .50, h + .052), c.R(150), c.col, 0.)
        rbox(b, c.W(-.10, .50, h + .003), c.R(12), V(.20, .13, .005), PAPER, r=.002); rbox(b, c.W(-.06, .49, h + .008), c.R(-9), V(.19, .13, .005), WHITE, r=.002)
    br = osc(c.t, 1.45, -.2)
    S = dict(bend=48, side=11, slump=.35, hr=-64, hp=-24, hy=-14, hx=-.012, hyo=.040, hz=-.062, hipx=.03)
    k = keys(c.t, [(0, dict(**S, eo=0, mo=.42, bh=.2, lz=.375, z=0, lx=.02, ly=.40, rz=.385, crouch=0, twist=-6)),
                   (2.70, dict(**S, eo=0, mo=.45, bh=.2, z=0, lx=.02, ly=.40, lz=.375, rz=.385, crouch=0, twist=-6)),
                   (2.88, dict(bend=6, side=-2, slump=-.2, hr=5, hp=-8, hy=-6, hx=0, hyo=0, hz=0, hipx=0, eo=1.3, mo=.55, bh=1.5, z=.025, lx=-.17, ly=.33, lz=.42, rz=.46, twist=0), 'o'),
                   (3.12, dict(bend=12, hr=2, hp=4, eo=1.15, z=0, mo=.15, lz=.375, rz=.385, bh=1.1)),
                   (3.45, dict(bend=17, slump=.2, eo=.34, hp=10, hr=-8, mo=.05, bh=.7, side=2)),
                   (3.80, dict(bend=20, slump=.4, eo=0, hp=16, hr=9, side=-3, bh=.4)),
                   (4.02, dict(bend=17, eo=.25, hp=6, hr=-6, side=4, hy=-10)),
                   (4.34, dict(**S, eo=0, mo=.3, crouch=.0, lx=.02, ly=.40, lz=.375, bh=.2, twist=-6), 'i'),
                   (4.43, dict(hz=-.046, bend=46), 'o')], loop=T)
    sl = 1 - ramp(u, 2.7, 2.8) + ramp(u, 4.3, 4.5); peck = pulse(u - 3.15, 9, .16) + pulse(u - 3.42, 9, .16) + pulse(u - 3.66, 9, .16) if u > 3.15 else 0
    k['bend'] += br * 1.6 * sl; k['hz'] += br * .004 * sl; k['rz'] += peck * .035; k['mo'] += .10 * br * sl
    f = c.fig(rx=.23, ry=.345, rex=.9, rey=-.4, rez=.1, lex=-1, ley=.1, lez=.0, y=-.075, flx=-.09, fly=.13, frx=.10, fry=.10, arc=-1, mc=0, mw=.45, mx=0, ba=4, gx=.4 if u > 2.8 else 0, sway=.1 * br, blink_=False, **k)
    # 鼻涕泡
    if not far:
        g = (.018 + .010 * br + .040 * (u / 2.7)**1.5) * (u < 2.72)
        if g > .003:
            P, N = f._on(.012, -.040); ell(b, P + N[:, 1] * (g * .95 + .012), N, V(g, g, g * 1.06), srgb('#DDF1FF'), n=9, m=14, rough=.08, emit=.12)
        elif 2.72 <= u < 2.95:
            P, N = f._on(.012, -.040); v = (u - 2.72) / .23
            for i in range(6): a = i * 1.05; ell(b, P + N[:, 1] * .05 + (N[:, 0] * math.cos(a) + N[:, 2] * math.sin(a)) * (.05 + .06 * v), N, V(1, 1, 1) * .010 * (1 - v), srgb('#DDF1FF'), n=5, m=6)


# ================================================================ 2 对着镜子练笑
@act('mirror_smile')
def mirror_smile(c):
    """手指把嘴角往上推 -> 撒手，笑僵在脸上 -> 垮掉 -> 拍拍脸 -> 自己真笑了一下，点头"""
    b = c.buf; T = PER['mirror_smile']; u = c.t % T; far = c.lod == 2; br = osc(c.t, 2.3)
    k = keys(c.t, [(0, dict(mc=-.25, mo=0, mw=.8, teeth=0, eo=1, ba=16, bh=.3, hp=6, hr=0, slump=.35, bend=4, lx=-.17, ly=.25, lz=.62, rx=.17, ry=.25, rz=.62, lsh=0, rsh=0, arc=1)),
                   (.40, dict(mc=-.3, mw=.85, lx=-.135, ly=.272, lz=.690, rx=.135, ry=.272, rz=.690, hp=2, slump=0, bend=2)),
                   (.80, dict(mc=1.15, mw=1.45, mo=.45, teeth=3, eo=1.25, ba=14, bh=1.1, lx=-.150, lz=.752, rx=.150, rz=.752, lsh=.02, rsh=.02, hp=-3, slump=-.4, bend=-2), 'b'),
                   (1.25, dict(mc=1.2, mw=1.5, lz=.756, rz=.756)),
                   (1.55, dict(lx=-.27, ly=.20, lz=.60, rx=.27, ry=.20, rz=.60, mc=1.0, mw=1.45, hr=-7, eo=1.3), 'o'),
                   (2.15, dict(mc=.8, mw=1.4, mo=.42, hr=8, bh=1.2, teeth=3, lx=-.24, lz=.42, rx=.24, rz=.42, ly=.10, ry=.10, lsh=.02, rsh=.02)),
                   (2.55, dict(mc=-.55, mw=.8, mo=0, teeth=0, eo=.6, ba=24, bh=.1, hp=13, hr=0, slump=.7, bend=6, lz=.27, rz=.27, ly=.05, ry=.05, lsh=0, rsh=0, lx=-.21, rx=.21)),
                   (2.95, dict(hp=11, eo=.6, slump=.6, bend=5)),
                   (3.20, dict(lx=-.25, ly=.22, lz=.75, rx=.25, ry=.22, rz=.75, eo=0, arc=-.7, hp=2, slump=0, bend=0, mc=-.2)),
                   (3.32, dict(lx=-.185, ly=.225, lz=.745, rx=.185, ry=.225, rz=.745, mw=.5), 'i'), (3.44, dict(lx=-.24, rx=.24)), (3.56, dict(lx=-.185, rx=.185, mw=.5, eo=0, arc=-.7), 'i'),
                   (3.85, dict(lx=-.22, ly=.10, lz=.34, rx=.22, ry=.10, rz=.34, mc=.95, mw=1.0, eo=0, arc=1, ba=5, bh=.5, slump=-.3, hp=-4, bend=-1)),
                   (4.10, dict(hp=9, mc=1.0, eo=0)), (4.35, dict(hp=-1, mc=.8, eo=.9, arc=1, mw=.95))], loop=T)
    tw = .6 * shake(c.t, 4.) * ramp(u, 1.5, 1.7) * (1 - ramp(u, 2.1, 2.4))    # 笑僵了，嘴角抽
    k['mx'] = .25 * tw; k['mc'] += .10 * tw; k['bend'] += br * .8
    com = dict(lex=-.9, ley=-.1, lez=-.5, rex=.9, rey=-.1, rez=-.5, gx=.55, gz=.05, hipx=osc(c.t, T, .1, .012), blush=.45, tear=0, tear2=0, mwob=0, eol=0, eor=0, bd=0, blink_=False)
    c.fig(x=-.215, y=-.06, yaw=-20, hy=-7, **com, **k)
    # 镜子: 框、脚、镜面、里面反着的自己（压扁成一层，框外的收进框里）
    n = norm(c.M @ V(-.60, .80, .0)); r = norm(np.cross(-n, V(0, 0, 1))); Mm = np.stack([-r, n, V(0, 0, 1)], 1) @ rx(-3); o = c.W(.355, .05, .57); W, H = .39, 1.0; fr = srgb('#9C6B43')
    rbox(b, o - Mm[:, 1] * .012, Mm, V(W + .02, .016, H + .02), srgb('#A9BDD0'), r=.004, rough=.12, emit=.10)
    for s in (-1, 1):
        rbox(b, o + Mm[:, 0] * s * (W / 2 + .018), Mm, V(.038, .052, H + .07), fr, r=.014); rbox(b, o + Mm[:, 2] * s * (H / 2 + .018), Mm, V(W + .07, .052, .038), fr, r=.014)
        if not far: line(b, [o + Mm @ V(s * W * .52, -.03, .15), np.array([*(o + Mm @ V(s * W * .52, -.24, 0))[:2], .012])], .013, fr * .8)
    tmp = Buf(); q = {**POSE, **c.face, **com, **k}; q.pop('blink_'); q.update(hy=0, twist=0, gx=0, hipx=com['hipx']); Fig(tmp, q, c.lk, max(c.lod, 1))
    sc = .80; hw, hh = W / 2 - .002, H / 2 - .002
    def fP(P):
        return o + np.clip(P[:, :1] * sc, -hw, hw) * -Mm[:, 0] + ((P[:, 1:2] * .07 + .021) * sc) * Mm[:, 1] + np.clip(P[:, 2:] * sc - hh + .02, -hh, hh) * Mm[:, 2]
    merge(b, tmp, fP, lambda C: C * V(.86, .95, 1.04), emit=.16)


# ================================================================ 3 抱着纸箱走出大楼
@act('box_out')
def box_out(c):
    """迈下一级台阶 -> 停住，回头看一眼那扇门 -> 叹口气 -> 把箱子往上颠一颠，抱紧"""
    b = c.buf; T = PER['box_out']; u = c.t % T; far = c.lod == 2; st = srgb('#A7ABB4')
    # 台阶和门口
    rbox(b, c.W(0, -.215, .07), c.R(), V(.98, .52, .14), st, r=.012); rbox(b, c.W(0, .15, .035), c.R(), V(.98, .24, .07), st * .9, r=.012)
    wl = srgb('#5C6675'); z0 = .14; H = 1.24
    for s in (-1, 1): rbox(b, c.W(s * .45, -.41, z0 + H / 2), c.R(), V(.09, .10, H), wl, r=.012)
    rbox(b, c.W(0, -.41, z0 + H + .03), c.R(), V(.99, .13, .10), wl, r=.014); rbox(b, c.W(0, -.46, z0 + H / 2), c.R(), V(.82, .01, H), srgb('#BFD0DC'), r=.003, emit=.22)
    sw = 13 * math.exp(-u * 1.1) * math.cos(u * 4.2) * ramp(u, -.4, .1) + 13 * ramp(u, 4.45, 4.8)   # 门还在晃
    for s in (-1, 1):
        Md = c.R(s * abs(sw) * (1. if s > 0 else .35)); hp_ = c.W(s * .40, -.385, z0); d = -s * Md[:, 0]; cc = hp_ + d * .20 + V(0, 0, H / 2)
        glass(b, cc, Md, V(.36, .010, H - .06), srgb('#8FB6CC'), .42); fr = srgb('#39414D')
        for e in (.012, .388): cyl(b, hp_ + d * e + V(0, 0, .01), hp_ + d * e + V(0, 0, H - .01), .012, fr, m=6)
        if not far:
            for z in (.02, H - .02): line(b, [hp_ + d * .012 + V(0, 0, z), hp_ + d * .388 + V(0, 0, z)], .012, fr, m=6)
            line(b, [cc - (-d) * .14 * 1 + Md[:, 1] * .03 + V(0, 0, z) for z in (-.16, .16)], .010, METAL)
    k = keys(c.t, [(0, dict(fry=0, frz=0, frp=0, fly=0, flp=0, flz=0, hipy=0, crouch=.0, bend=6, hp=12, hy=0, twist=0, slump=.45, eo=.85, gz=-.6, gx=0, by=0, side=0)),
                   (.42, dict(fry=.12, frz=.035, frp=-10, hipy=.03, crouch=.015, bend=9, side=-3)),
                   (.72, dict(fry=.185, frz=-.07, frp=0, hipy=.10, crouch=.055, bend=8, side=2, by=-.012, flp=10), 'i'),
                   (.95, dict(crouch=.040, by=.0, hipy=.105, flp=14, hp=10)),
                   (1.25, dict(hy=0, twist=0, gx=0, eo=.9, gz=-.4)),
                   (1.75, dict(hy=40, twist=17, gx=-.9, hp=-2, eo=1.0, gz=.25, side=-2, slump=.3, bend=3), 's'),
                   (2.55, dict(hy=42, twist=18, gx=-.9, hp=0, eo=.9, gz=.2, slump=.35)),
                   (3.00, dict(hy=0, twist=0, gx=0, hp=12, eo=.5, gz=-.9, slump=.7, bend=8, by=-.02, side=0)),
                   (3.35, dict(crouch=.065, by=-.035, hp=12, eo=.55, slump=.7, bend=9)),
                   (3.52, dict(crouch=.025, by=.045, hp=2, slump=.1, bend=0, eo=1), 'o'),
                   (3.72, dict(crouch=.045, by=0, hp=6, bend=3), 's'),
                   (4.05, dict(fry=.185, frz=-.07, frp=0, hipy=.09, flp=8, eo=.95)),
                   (4.38, dict(fry=.10, frz=.04, frp=8, hipy=.02, crouch=.02, side=-3, flp=0)), (4.68, dict(fry=0, frz=0, frp=0, hipy=0, crouch=0, side=0, by=0), 'i')], loop=T)
    by = k.pop('by'); br = osc(c.t, 2.6); tw = k['twist']; Mb = c.R(tw * .55); bc = np.array([0, k['hipy'] - .05, 0]) + rz(tw * .55) @ V(0, .305 + .0012 * max(k['bend'], 0), 0); bz = .395 - k['crouch'] + by + .003 * br
    q = lambda x, y, z: (rz(tw * .55) @ V(x, y, z) + V(bc[0], bc[1] + .05, bz))
    l, r = q(-.165, -.01, -.055), q(.165, -.01, -.055)
    c.fig(y=-.05, z=.14, lx=l[0], ly=l[1], lz=l[2], rx=r[0], ry=r[1], rz=r[2], lex=-.9, ley=-.5, lez=-.6, rex=.9, rey=-.5, rez=-.6, sway=.15 * br, **k)
    o = c.W(bc[0], bc[1], .14 + bz); s = V(.30, .22, .19)   # 箱子: 四面开口，里面露出来几样
    wall = CARD; Mt = Mb @ rx(2)
    for sx in (-1, 1): rbox(b, o + Mt[:, 0] * sx * (s[0] / 2 - .006), Mt, V(.012, s[1], s[2]), wall, r=.004)
    for sy in (-1, 1): rbox(b, o + Mt[:, 1] * sy * (s[1] / 2 - .006), Mt, V(s[0], .012, s[2]), wall * (1. if sy > 0 else .8), r=.004)
    rbox(b, o + Mt[:, 2] * -.05, Mt, V(s[0] - .01, s[1] - .01, .08), wall * .55, r=.004)
    if not far: rbox(b, o + Mt @ V(0, s[1] / 2 + .0005, -.02), Mt, V(.045, .004, .15), srgb('#E3CDA0'), r=.001)
    for sx in (-1, 1): rbox(b, o + Mt @ V(sx * (s[0] / 2 + .022), 0, s[2] / 2 - .016), Mt @ ry(sx * 58), V(.06, s[1] * .96, .008), wall * 1.06, r=.003)
    # 小盆栽、文件夹、相框、水杯
    pt = o + Mt @ V(-.085, .035, .075); lathe(b, pt, Mt, [(0, 0), (0, .030), (.055, .040), (.055, 0)], srgb('#E9DFD0'), m=12); g = srgb('#5E9B62')
    for i in range(5 if not far else 3):
        a = i * 1.3 + .4; e = pt + Mt @ V(math.cos(a) * .045, math.sin(a) * .035, .100 + .020 * (i % 2) + .004 * osc(c.t, .9, i * .2)); s0 = pt + Mt[:, 2] * .05
        tube(b, bez(s0, s0 + Mt[:, 2] * .03, e - Mt[:, 2] * .015, e, 6), np.array([.006, .014, .020, .020, .013, .004]), g * (1 + .12 * (i % 2)), m=7, flat=.5)
    rbox(b, o + Mt @ V(.04, -.055, .085), Mt @ ry(5), V(.13, .022, .15), c.col, r=.005)
    if not far:
        rbox(b, o + Mt @ V(.065, -.022, .070), Mt @ ry(-7), V(.12, .014, .13), srgb('#4F6D8F'), r=.004); rbox(b, o + Mt @ V(.07, .035, .085), Mt @ ry(9) @ rx(-10), V(.10, .012, .09), WOOD, r=.004); rbox(b, o + Mt @ V(.07, .042, .085), Mt @ ry(9) @ rx(-10), V(.076, .004, .066), PAPER, r=.001, emit=.1)


# ================================================================ 4 蹲在楼梯间偷偷哭
def sob(t):
    """一抽一抽: 三下短的吸气，一口长的抖着呼出来。返回抬肩量 0..1"""
    u = t % 1.7; s = 0
    for a, w, m in ((.0, .22, .75), (.24, .22, 1.), (.48, .26, .85)):
        v = (u - a) / w
        if 0 < v < 1: s += m * math.sin(math.pi * v**.65)**1.5
    return s + (.16 * abs(math.sin((u - .8) * 13)) * (1 - ramp(u, .8, 1.6)) if u > .8 else 0)


def _ik11(S, H, pole):
    p = ik(S, H, D['arm'], pole); u = np.linspace(0, 1, 11); v = np.linspace(0, 1, len(p)); return np.stack([np.interp(u, v, p[:, i]) for i in range(3)], -1)


@act('stairs_cry')
def stairs_cry(c):
    """缩成一团，肩膀一抽一抽 -> 抬头听听有没有人 -> 袖子擦眼睛，左一下右一下 -> 又埋回去"""
    nopack(c, sleeve=.95); b = c.buf; T = PER['stairs_cry']; u = c.t % T; far = c.lod == 2; st = srgb('#9298A4')
    for i in range(3): y1 = -.005 - i * .165; rbox(b, c.W(0, (y1 - .50) / 2, .0475 * (2 * i + 1) if 0 else (.095 * (i + 1)) / 2), c.R(), V(.92, y1 + .50, .095 * (i + 1)), st * (1 - .05 * i), r=.009)
    if not far:
        for i in range(3): y1 = -.005 - i * .165; rbox(b, c.W(0, y1 - .018, .095 * (i + 1) + .002), c.R(), V(.92, .022, .005), st * .62, r=.002)
    rl = srgb('#4D6B66'); a0, a1 = c.W(.42, -.04, .50), c.W(.42, -.47, .75)
    line(b, [a0 + c.M @ V(0, .035, -.05), a0, a1], .021, srgb('#B07A4A'), m=9)
    for i, (y, z) in enumerate(((-.06, .095), (-.25, .19), (-.44, .285))): cyl(b, c.W(.42, y, z), c.W(.42, y, .50 + (-.04 - y) / .43 * .25), .012, rl, m=7)
    k = keys(c.t, [(0, dict(bend=47, slump=.9, hp=2, hr=6, hy=0, lx=.10, ly=.300, lz=.300, rx=-.09, ry=.330, rz=.335, eo=0, gx=0, gz=0, bh=.3, mc=-1.0, wp=0, side=0, mo=0, rub=0)),
                   (2.10, dict(bend=48, hp=3, hr=7, rx=-.09, ry=.330, rz=.335, wp=0, eo=0, lx=.10, side=0)),
                   (2.50, dict(bend=34, slump=.55, hp=-16, hr=0, hy=14, eo=.8, gx=-.9, gz=.1, bh=.5, mc=-1.1, rx=-.03, ry=.29, rz=.33)),
                   (2.85, dict(bend=33, hy=16, eo=.8, gx=-.9, gz=.1, hp=-16, rx=.06, ry=.32, rz=.40, wp=0)),
                   (3.15, dict(bend=24, slump=.6, hp=2, hy=-14, hr=8, eo=0, gx=0, gz=0, rx=.10, ry=.33, rz=.50, wp=1, rub=.010, lx=.06, ly=.25, lz=.27)),
                   (3.40, dict(rub=-.050, hr=2, hp=4)), (3.62, dict(rub=.015, hr=9, hp=2)), (3.88, dict(rub=-.060, hr=1, hp=5, eo=0, wp=1, bend=24, hy=-12)),
                   (4.22, dict(rx=.06, ry=.33, rz=.40, hr=2, hy=0, eo=.45, gz=-.6, hp=-6, bend=34, wp=0, mc=-1.0, slump=.6, rub=0)),
                   (4.62, dict(bend=47, slump=.9, hp=2, hr=6, eo=0, gz=0, mc=-1.0, rx=-.09, ry=.330, rz=.335, lx=.10, ly=.300, lz=.300))], loop=T)
    wp = k.pop('wp'); rub = k.pop('rub'); s = sob(c.t) * (1 - .65 * wp) * (1 - .5 * ramp(u, 2.3, 2.6) * (1 - ramp(u, 2.9, 3.1)))
    k['bend'] -= 5.0 * s; k['hp'] -= 3.5 * s; k['mwob'] = .12 + .35 * s
    q = dict(y=-.085, crouch=.092 - .012 * s, lsh=.046 * s, rsh=.046 * s, hipy=.0, lex=-1, ley=.25, lez=-.25, rex=1, rey=.1, rez=-.35, flx=-.065, fly=.125, fla=2, frx=.065, fry=.135, fra=-2,
             arc=-.9, ba=30, mw=.85, tear=(c.t * .45) % 1 * (wp < .3), tear2=(c.t * .45 + .45) % 1 * (wp < .3), sway=.05 * s, **k); arm = None
    if wp > .01:   # 小臂横着贴在眼睛上蹭: 先算出头在哪，再让袖子顺着脸走
        g = {**POSE, **c.face, **q}; o = c.W(g['x'], g['y'], g['z']); g.update(x=o[0], y=o[1], z=o[2], yaw=g['yaw'] + c.yaw, scale=c.scale); f0 = Fig(None, g, c.lk, c.lod, draw=False); n = len(f0.Cs); a = int(round(.80 * (n - 1))); W = f0.W; S = W(f0.Cs[a] + f0.Ms[a] @ V(D['body'] * .70, -.008, .006))
        p1, p2 = (f0.hs(x + rub, z, .052)[0][0] for x, z in ((.150, -.045), (.030, .004))); S1 = S * .45 + p1 * .55 + f0.Rg @ V(.075, .010, -.045) * c.scale
        P = bez(S, S + (S1 - S) * 1.15, p1 + (p1 - p2) * .75, p2, 11); arm = lerp(np.array([W(v) for v in _ik11(f0.Rg.T @ (S - f0.base) / c.scale, V(q['rx'], q['ry'], q['rz']), V(1, .1, -.35))]), P, smooth(wp))
    c.fig(armR=arm, blink_=False, **q)
    if not far:   # 揉成团的纸巾
        for x, y, z, r in ((-.27, -.09, .118, .026), (-.21, .15, .024, .028), (-.33, .10, .020, .023)): ell(b, c.W(x, y, z), c.R(x * 300) @ rx(30), V(r, r * .82, r * .9), WHITE, n=6, m=7); ell(b, c.W(x + .012, y + .008, z + .010), c.R(40), V(r, r * .6, r * .7) * .8, WHITE * .93, n=5, m=6)


# ================================================================ 5 半夜煮面被烫到
@act('noodle_burn')
def noodle_burn(c):
    """凑近闻 -> 伸手端锅 -> 烫！弹开甩手 -> 揪耳朵单脚跳 -> 鼓着嘴吹手指，又盯着锅"""
    b = c.buf; T = PER['noodle_burn']; u = c.t % T; far = c.lod == 2; h = .27
    tc = c.W(0, .37, 0); table(b, tc, c.R(), .62, .32, h, srgb('#A9805A'))
    s0 = tc + V(0, 0, h); rbox(b, s0 + V(0, 0, .022), c.R(), V(.25, .21, .044), srgb('#3B414C'), r=.012)
    if not far:
        for i in range(8): a = i * math.pi / 4; ell(b, s0 + V(math.cos(a) * .060, math.sin(a) * .060, .056), np.eye(3), V(.010, .010, .017 * (1 + .25 * noise1(c.t * 11, i))), srgb('#5AA6FF'), n=5, m=6, emit=5)
        cyl(b, s0 + c.M @ V(.08, .10, .022), s0 + c.M @ V(.08, .118, .022), .015, METAL, m=8)
    rat = .004 * shake(c.t, 6.) ; po = s0 + V(0, 0, .066 + abs(rat) * .5); pc = srgb('#E8C36A')
    lathe(b, po, c.R(), [(0, 0), (0, .098), (.012, .112), (.090, .116), (.094, .122), (.098, .114), (.088, .106), (.080, 0)], np.array([pc] * 6 + [srgb('#C98B45')] * 2), m=22, rough=.35)
    for s in (-1, 1):
        a = np.linspace(-1, 1, 7); line(b, [po + c.M @ V(s * (.114 + .036 * (1 - x * x)), x * .034, .072) for x in a], .011, srgb('#4A3A30'))
    nd = srgb('#F4DC9A'); su = po + V(0, 0, .092)
    if not far:
        for i in range(5): torus(b, su + c.M @ V(.030 * math.cos(i * 2.2), .030 * math.sin(i * 2.2), .002 + .002 * i), c.R() @ rx(6 * math.sin(i * 3)), .058 - .008 * i, .0085, nd * (1 - .03 * i), n=16, m=6)
        ell(b, su + c.M @ V(-.045, .030, .012), c.R(), V(.040, .034, .008), WHITE, n=6, m=12); ell(b, su + c.M @ V(-.045, .030, .017), c.R(), V(.017, .017, .010), srgb('#FFB02E'), n=6, m=10)
        for i in range(4): ell(b, su + c.M @ V(.05 + .014 * math.cos(i * 2), .035 + .016 * math.sin(i * 2), .012), c.R(i * 40), V(.009, .004, .004), srgb('#6FAE5A'), n=5, m=6)
        [steam(b, su + c.M @ V(x, y, -.005), c.t, c.R(), a, h_, seed=i * 2.3) for i, (x, y, a, h_) in enumerate(((-.055, .0, 1., .34), (.045, -.02, .85, .30), (.0, .05, .75, .24)))]
        for s in (0, .016): line(b, [c.W(.24, .30 + s, h + .008), c.W(.29, .50 + s, h + .008)], .006, srgb('#7B4B2E'))   # 筷子搁在桌上
    fp = shake(c.t, 5.2); hop = abs(math.sin((u - 2.0) * math.pi * 2.6)) * ramp(u, 1.95, 2.1) * (1 - ramp(u, 2.95, 3.1)); fw = ramp(u, 1.22, 1.35) * (1 - ramp(u, 1.8, 2.0))
    k = keys(c.t, [(0, dict(bend=20, hp=6, hr=-4, eo=0, arc=-1, mc=.8, mo=0, mw=.8, bh=.6, ba=0, lx=-.19, ly=.22, lz=.44, rx=.19, ry=.22, rz=.44, y=0, z=0, crouch=.02, teeth=0, sq=0, blush=.6, slump=0)),
                   (.45, dict(bend=24, hp=0, hr=5, eo=0, mc=1.0, lx=-.20, rx=.20, lz=.46, rz=.46)),
                   (.80, dict(eo=1, bend=17, hp=10, hr=0, gz=-.6, mc=.8, lx=-.21, ly=.32, lz=.47, rx=.21, ry=.32, rz=.47)),
                   (1.05, dict(lx=-.168, ly=.375, lz=.398, rx=.168, ry=.375, rz=.398, bend=20, hp=10, eo=1, crouch=.03, mc=.7, y=0, z=0), 'i'),
                   (1.16, dict(lx=-.168, ly=.375, lz=.400, rx=.168, ry=.375, rz=.400, bend=21, eo=1.05, mo=0, z=0, crouch=.035, mw=.6, mc=.2, bh=.5)),
                   (1.30, dict(lx=-.33, ly=.16, lz=.72, rx=.33, ry=.16, rz=.72, bend=-14, hp=-12, eo=1.3, mo=1.1, mw=1.0, mc=-.5, bh=1.7, ba=14, z=.10, y=-.09, crouch=-.02, gz=0, sq=-.05), 'o'),
                   (1.50, dict(z=0, y=-.10, crouch=.05, sq=.03, bend=-6), 'i'),
                   (1.85, dict(lx=-.30, ly=.20, lz=.66, rx=.30, ry=.20, rz=.66, eo=0, arc=.75, mo=.60, teeth=3, mw=1.3, mc=-.45, ba=-26, bh=-.8, bend=0, hp=-4, crouch=.01, sq=0)),
                   (2.10, dict(lx=-.312, ly=.045, lz=.80, rx=.312, ry=.045, rz=.80, bend=2, hp=0, eo=0, arc=.75, ba=-26, bh=-.8, mo=.55, teeth=3)),
                   (2.95, dict(lx=-.312, ly=.045, lz=.80, rx=.312, ry=.045, rz=.80, eo=0, arc=.75, mo=.30, teeth=1, mw=1.0, ba=-10, bh=-.2, y=-.09)),
                   (3.25, dict(lx=-.070, ly=.34, lz=.525, rx=.070, ry=.34, rz=.525, eo=.8, gz=-.8, mo=.22, mw=.36, mc=0, teeth=0, bend=8, hp=16, ba=18, bh=.4, y=-.05)),
                   (3.75, dict(lx=-.070, ly=.34, lz=.525, rx=.070, ry=.34, rz=.525, mo=.22, mw=.36, eo=.8, gz=-.8, hp=15, bend=8, y=-.03)),
                   (4.0, dict(mo=0, gz=-.4, mc=.4, mw=.7))], loop=T)
    k['lz'] += .055 * fp * fw; k['rz'] -= .055 * fp * fw; k['lx'] += .03 * fp * fw; k['rx'] += .03 * fp * fw; side = 1 if ((u - 2.0) * 2.6) % 2 < 1 else -1
    k['z'] += .040 * hop; k['side'] = 7 * side * hop + 3 * fp * fw; k['hr'] = k['hr'] - 6 * side * hop
    f = c.fig(lex=-.9, ley=.1, lez=-.5, rex=.9, rey=.1, rez=-.5, flz=.07 * hop * (side > 0), frz=.07 * hop * (side < 0), flp=22 * hop * (side > 0), frp=22 * hop * (side < 0), mx=0, gx=0, bd=0, eol=0, eor=0, mwob=0, tear=0, tear2=0, blink_=False, **k)
    if not far and 1.14 < u < 1.55:
        v = (u - 1.14) / .41
        for s in (-1, 1):
            for i in range(3): a = (i - 1) * .7 + 1.57 - s * .5; star(b, po + c.M @ V(s * (.17 + .02 * v) + math.cos(a) * .15 * v, .04, .10 + math.sin(a) * .17 * v), .026 * math.sin(math.pi * min(v + .15, 1)) + .001, srgb('#FFB347'), c.M, emit=1.5)
    if not far and 3.2 < u < 3.9: steam(b, (f.hL + f.hR) / 2 + c.M @ V(0, .07, .03), c.t * 1.6, c.R(), .55, .20, seed=1)


# ================================================================ 6 第一次把一件事做成了
@act('first_done')
def first_done(c):
    """自己钉的歪凳子: 按两下试试 -> 跳上去 -> 晃 -> 没塌！ -> 举拳乐 -> 跳下来"""
    b = c.buf; T = PER['first_done']; u = c.t % T; far = c.lod == 2; h = .20; yo = .12
    k = keys(c.t, [(0, dict(y=-.17, z=0, crouch=.03, bend=30, hp=-4, hy=0, lx=-.10, ly=.27, lz=.262, rx=.10, ry=.27, rz=.262, eo=1.05, mo=0, mc=-.2, mw=.6, bh=.3, ba=14, fz=0, fp=0, sq=0, gz=-.6, teeth=0, side=0, slump=0, press=0)),
                   (.20, dict(press=1, bend=35, crouch=.06), 'i'), (.36, dict(press=0, bend=29, crouch=.03)), (.54, dict(press=1, bend=35, crouch=.06), 'i'), (.70, dict(press=0, bend=29, crouch=.03, ly=.27, lz=.262, ry=.27, rz=.262)),
                   (.98, dict(crouch=.12, bend=24, hp=-6, lx=-.27, ly=-.17, lz=.30, rx=.27, ry=-.17, rz=.30, y=-.17, z=0, sq=.04, eo=.6, gz=.0, mc=-.5, fz=0)),
                   (1.18, dict(y=-.02, z=.29, crouch=.06, bend=6, lx=-.33, ly=.06, lz=.72, rx=.33, ry=.06, rz=.72, fp=20, eo=1.2, mo=.4, sq=-.03), 'o'),
                   (1.36, dict(y=yo, z=h, crouch=.10, bend=16, fp=0, sq=.05, lx=-.42, ly=.10, lz=.52, rx=.42, ry=.10, rz=.52, eo=1.3, mo=.7, mc=-.5, mw=1.0, bh=1.4, ba=16), 'i'),
                   (1.95, dict(crouch=.05, bend=8, sq=0, mo=.6)),
                   (2.45, dict(crouch=.02, bend=5, hp=10, gz=-1, eo=1.2, mo=.2, mw=.5, bh=1.2, lx=-.40, lz=.50, rx=.40, rz=.50, mc=-.1)),
                   (2.75, dict(hp=6, gz=0, eo=1.3, mo=.25, mw=.55, mc=.3, crouch=.02, bend=2, ba=0)),
                   (2.95, dict(crouch=.09, bend=14, lx=-.24, ly=.16, lz=.42, rx=.24, ry=.16, rz=.42, eo=0, arc=1, mo=.3, mc=1, hp=8), 's'),
                   (3.12, dict(crouch=-.015, bend=-9, lx=-.27, ly=.08, lz=.985, rx=.27, ry=.08, rz=.985, hp=-12, eo=0, arc=1, mo=1.1, mc=1.05, mw=1.25, teeth=1, bh=.9, sq=-.03, slump=-.6), 'b'),
                   (3.85, dict(crouch=0, bend=-8, lx=-.27, ly=.08, lz=.985, rx=.27, ry=.08, rz=.985, hp=-11, eo=0, mo=1.05, y=yo, z=h, slump=-.6, fp=0)),
                   (4.05, dict(crouch=.09, bend=16, lx=-.28, ly=-.10, lz=.42, rx=.28, ry=-.10, rz=.42, hp=2, y=yo, z=h, slump=0)),
                   (4.25, dict(y=-.06, z=.27, crouch=.04, bend=6, fp=14, lx=-.32, lz=.62, ly=.05, rx=.32, rz=.62, ry=.05, eo=0, mo=.8), 'o'),
                   (4.44, dict(y=-.17, z=0, crouch=.10, bend=22, fp=0, eo=1, mo=.3, mc=.9, sq=.04, teeth=0, lx=-.24, ly=.12, lz=.36, rx=.24, ry=.12, rz=.36), 'i'), (4.62, dict(sq=0, eo=1.05, mo=0))], loop=T)
    w = 0.
    if 1.34 < u < 4.1: v = u - 1.34; w = (9 * math.exp(-v * 1.35) * math.sin(v * 9.5) + (2.2 * math.sin(v * 11) if 3.05 < u < 3.95 else 0))
    pr = k.pop('press'); fz = k.pop('fz'); fp = k.pop('fp'); w += 2.5 * pr * math.sin(u * 40) * .3; on = u > 1.32 and u < 4.1
    # 凳子: 板子歪，四条腿长短粗细颜色都不一样
    Ms = c.R(9) @ ry(3.5 + w) @ rx(-2); so = c.W(0, yo, h - .017 - .006 * pr); w1 = srgb('#D0A06A'); w2 = srgb('#A9744A')
    P = rbox(b, so, Ms, V(.36, .25, .034), w1, r=.008); legs = []
    for i, (sx, sy, dx, dy, r, cc) in enumerate(((-1, -1, -.030, -.02, .019, w2), (1, -1, .045, -.03, .023, w1 * .8), (-1, 1, -.045, .035, .022, w1 * .9), (1, 1, .012, .02, .018, w2 * 1.15))):
        t0 = so + Ms @ V(sx * .135, sy * .085, -.010); g = c.W(sx * .135 + dx, yo + sy * .085 + dy, .004); cyl(b, g, t0, r, cc, m=6 if i % 2 else 9); legs.append((g, t0))
    if not far:
        A = lambda i, q: legs[i][0] + (legs[i][1] - legs[i][0]) * q
        d = A(3, .35) - A(2, .55); m = (A(3, .35) + A(2, .55)) / 2 + c.M[:, 1] * .022; X = norm(d); Y = norm(np.cross(V(0, 0, 1), X)); rbox(b, m, np.stack([X, Y, np.cross(X, Y)], 1), V(.34, .012, .032), w2 * 1.2, r=.004)
        for i, (x, y, a) in enumerate(((-.14, .09, 0), (.13, .085, 26), (-.12, -.09, -15), (.14, -.08, 8), (.02, .10, 34))): n0 = so + Ms @ V(x, y, .012); nv = Ms @ ry(a) @ V(0, 0, 1); line(b, [n0, n0 + nv * .018], .004, METAL, m=5); ell(b, n0 + nv * .019, Ms @ ry(a), V(.009, .009, .003), METAL, n=5, m=8)
        # 锤子、碎木头
        hm = c.W(.37, .20, .024); Mh = c.R(35); cyl(b, hm - Mh[:, 1] * .13, hm + Mh[:, 1] * .09, .013, WOOD, m=8); cyl(b, hm + Mh @ V(-.055, .10, .006), hm + Mh @ V(.055, .10, .006), .027, srgb('#59616D'), m=10, rough=.35)
        for x, y, a, s in ((-.36, .22, 20, .07), (-.31, .33, -40, .05), (.27, .37, 70, .045)): rbox(b, c.W(x, y, .013), c.R(a), V(s, .034, .024), w1 * .95, r=.004)
    tilt = math.sin((3.5 + w) * R2) if on else 0; fl = {}
    if on: fl = dict(flz=.078 * tilt * 1.0, frz=-.078 * tilt * 1.0, x=.0)
    arm = ramp(u, 1.3, 1.45) * (1 - ramp(u, 2.6, 2.9)); jy = ramp(u, 3.1, 3.2) * (1 - ramp(u, 3.75, 3.9)); jb = abs(math.sin((u - 3.12) * math.pi * 3.2)) * jy
    k['lz'] += arm * (.10 * math.sin(u * 9.5) + w * .012); k['rz'] += arm * (.10 * math.sin(u * 9.5 + 2.6) - w * .012); k['side'] -= w * 1.1 * (u < 3); k['hr'] = w * .8 * (u < 3) + 5 * math.sin(u * 10) * jy; k['crouch'] += .035 * jb; k['lz'] -= .05 * jb; k['rz'] -= .05 * jb; k['lz'] -= .010 * pr; k['rz'] -= .010 * pr
    f = c.fig(flp=fp, frp=fp, hipx=w * .004 if on else 0, lex=-.9, ley=.1, lez=-.4, rex=.9, rey=.1, rez=-.4, gx=0, mx=0, bd=0, eol=0, eor=0, mwob=0, tear=0, tear2=0, swayf=-.3 * ramp(u, 1.0, 1.2) * (1 - ramp(u, 1.3, 1.5)), blink_=False, **fl, **k)
    if not far and 3.08 < u < 3.95:
        v = (u - 3.08) / .87
        for i in range(7): a = i * .9 + .3; star(b, f.hc + c.M @ V(math.cos(a) * (.30 + .18 * v), -.02 + .1 * (i % 2), .10 + .26 * math.sin(a) * (.5 + v) + .06), .034 * math.sin(math.pi * min(v + .08, 1))**.5 + .001, srgb('#FFC94D'), c.R(20 * math.sin(i)), emit=1.)


# ================================================================ 7 赖床，伸手按闹钟
@act('bed_alarm')
def bed_alarm(c):
    """闹钟狂响，脸皱成一团 -> 手伸出来乱拍，拍空两下 -> 一巴掌按灭 -> 美滋滋接着睡 -> 又响了"""
    T = PER['bed_alarm']; u = c.t % T; far = c.lod == 2; b = Buf(); I = np.eye(3); S = .90; zb = .19
    wd = srgb('#A9744A'); sh = srgb('#E9E4DA'); qc = c.col
    rbox(b, V(-.02, -.04, .055), I, V(1.10, .58, .07), wd, r=.015); rbox(b, V(-.02, -.04, .135), I, V(1.07, .54, .11), sh, r=.045); rbox(b, V(-.585, -.04, .25), I, V(.045, .60, .46), wd * .9, r=.02)
    ring = (1. if u < 1.66 or u > 3.95 else 0.); br = osc(c.t, 2.2)
    rbox(b, V(-.40, -.06, zb + .045), ry(6) @ rx(-4), V(.30, .44, .10), WHITE, r=.048)
    # 手的目标（床的坐标），再翻到躺着的人身上
    ax, ay, az = -.02, .425, .20
    k = keys(c.t, [(0, dict(ax=-.10, ay=.24, az=.36, eo=0, arc=-.6, mc=-.9, mo=0, mw=.7, ba=-16, bh=-.6, dz=0, hr=12, hp=6)),
                   (.45, dict(ax=.10, ay=.36, az=.40, hr=16)), (.68, dict(ax=.13, ay=.40, az=.265, dz=0), 'i'), (.86, dict(ax=.10, ay=.38, az=.38)), (1.06, dict(ax=-.17, ay=.42, az=.265, hr=9, hp=10), 'i'), (1.22, dict(ax=-.15, ay=.38, az=.38)),
                   (1.48, dict(ax=-.02, ay=.32, az=.56, eo=0, mc=-1, ba=-20)), (1.64, dict(ax=ax, ay=ay, az=az + .185, dz=1, mo=.0), 'i'), (1.80, dict(dz=.0, ax=ax, ay=ay, az=az + .215)),
                   (2.05, dict(eo=0, arc=-1, mc=.2, ba=4, bh=.4)), (2.5, dict(mc=.95, mw=.8, hr=6, hp=4, ax=ax, ay=ay, az=az + .215)), (3.1, dict(ax=ax + .03, ay=ay + .015, az=az + .205)),
                   (3.75, dict(ax=-.08, ay=.24, az=.33, mc=.9, eo=0, bh=.4, ba=4)), (3.98, dict(mc=.7, eo=0)), (4.10, dict(eo=1.25, mc=-.3, bh=1.1, ba=10, mw=.5), 'o'), (4.28, dict(eo=1.1))], loop=T)
    A = rx(-12) @ ry(-90); off = V(.45, -.07, zb + .155 + .004 * br); tg = V(k.pop('ax'), k.pop('ay'), k.pop('az')); dz = k.pop('dz')
    h = A.T @ (tg - off); l = A.T @ (V(-.20, .20, zb + .06) - off)
    q = {**POSE, **c.face, 'mwob': 0, 'eol': 0, 'eor': 0, 'bd': 0, 'gx': 0, 'gz': 0, **k}
    q.update(crouch=.10, bend=10, hx=.055, fly=.05, fry=.07, flx=-.07, frx=.05, lx=l[0], ly=l[1], lz=l[2], rx=h[0], ry=h[1], rz=h[2], rex=.7, rey=.3, rez=-.5, lex=-.3, ley=.5, lez=-.8, sway=-.2, side=4)
    tmp = Buf(); lk = dict(c.lk, extra=(), hat=None if c.lk['hat'] not in ('nightcap', 'beanie') else c.lk['hat']); f = Fig(tmp, q, lk, c.lod); merge(b, tmp, lambda P: P @ A.T + off)
    # 被子: 从胸口盖到脚，一呼一吸
    n, m = (18, 17) if not far else (8, 9); x = np.linspace(.0, .555, n); a = np.linspace(0, math.pi, m); t = (x - x[0]) / (x[-1] - x[0])
    hh = np.interp(t, [0, .12, .45, .8, .95, 1], [.335, .365, .365, .355, .32, .19]) * (1 + .018 * br * (1 - t)); ww = np.interp(t, [0, .2, .8, .95, 1], [.265, .285, .280, .265, .22])
    wr = 1 + .030 * np.sin(x[:, None] * 34 + 3 * a) * np.sin(a)
    P = np.stack([np.repeat(x[:, None], m, 1) + .02 * np.sin(a * 3), -.05 + ww[:, None] * np.sign(np.cos(a)) * np.abs(np.cos(a))**.72, zb - .03 + hh[:, None] * np.sin(a)**.62 * wr], -1)
    b.add(P.reshape(-1, 3), grid_faces(n, m, False), qc, rough=.7); tube(b, P[0] + V(-.004, 0, 0), .030, WHITE * .97, m=8, hint=(1, 0, 0)); tube(b, P[-1], .02, qc, m=7, hint=(1, 0, 0))
    if not far:
        for j in range(3, m - 3, 3): line(b, P[2:-1, j] + V(0, 0, .003), .006, qc * .78, m=5)
    # 小凳子和闹钟
    s0 = V(ax, ay + .01, 0); stool(b, s0, I, r=.115, h=az, col=wd); jt = ring * (1 - dz); sq = 1 - .28 * dz
    Mk = ry(9 * jt * shake(c.t, 5.6)) @ rx(-4); kc = s0 + V(.006 * jt * shake(c.t, 4.7), 0, az + .084 * sq + .012 * jt * abs(shake(c.t, 5.6))); kb = srgb('#F2B632')
    Mc = Mk @ np.stack([V(1, 0, 0), V(0, 0, 1), V(0, -1, 0)], 1) @ rz(0); D = Mk[:, 1]
    cyl(b, kc - D * .036, kc + D * .034, .074 * (1 if sq > .9 else .96), kb, m=20); cyl(b, kc + D * .030, kc + D * .038, .060, WHITE, m=18, emit=.1)
    for sd in (-1, 1):
        ell(b, kc + Mk @ V(sd * .044, 0, .075 * sq), Mk @ ry(sd * 32), V(.036, .036, .024), METAL, n=7, m=12, rough=.25); line(b, [kc + Mk @ V(sd * .036, 0, -.056), kc + Mk @ V(sd * .052, 0, -.082)], .010, METAL)
    if not far:
        line(b, [kc + D * .041, kc + D * .041 + Mk @ V(0, 0, .042)], .0055, INK, m=5); line(b, [kc + D * .041, kc + D * .041 + Mk @ V(.028, 0, .012)], .0065, INK, m=5); line(b, [kc + Mk @ V(0, 0, .068), kc + Mk @ V(.018 * jt * shake(c.t, 5.6), 0, .102 * sq)], .007, INK, m=5)
        if ring and dz < .3:
            v = .5 + .5 * shake(c.t, 2.8)
            for sd in (-1, 1):
                for i, R in enumerate((.125, .158)): torus(b, kc + D * .02 + V(0, 0, .035), np.stack([V(sd, 0, 0), V(0, 0, 1), V(0, -sd, 0)], 1), R + .012 * v, .007, srgb('#FFE08A'), n=7, m=6, a0=5, a1=48, emit=.8)
    merge(c.buf, b, lambda P: c.W(0, 0, 0) + (P * S * c.scale) @ c.M.T)


# ================================================================ 8 刷牙
@act('teeth_brush')
def teeth_brush(c):
    """左边猛刷 -> 右边猛刷 -> 刷着刷着眼皮掉下来，头一栽 -> 惊醒接着刷"""
    b = c.buf; T = PER['teeth_brush']; u = c.t % T; far = c.lod == 2
    k = keys(c.t, [(0, dict(sd=1, go=1, hr=7, hy=-8, hp=0, eo=.75, bend=2, by=0, crouch=.0)), (.95, dict(sd=1, go=1, hr=7, hy=-8)), (1.10, dict(sd=-1, go=.6, hr=-7, hy=8, eo=.7)), (1.85, dict(sd=-1, go=1, hp=2, eo=.55, crouch=.0)),
                   (2.15, dict(go=0, eo=.1, hp=7, sd=-.4)), (2.50, dict(go=0, eo=0, hp=22, hr=-10, hy=4, bend=10, crouch=.03), 'i'), (2.62, dict(hp=-7, eo=1.3, hr=0, bend=-3, crouch=0, go=0), 'o'), (2.85, dict(go=1, sd=1, eo=1.0, hp=0))], loop=T)
    sd = k.pop('sd'); go = k.pop('go'); k.pop('by'); st = shake(c.t, 4.6) * go; mx = sd * .030
    f = c.fig(rx=.232 + .030 * st + .01 * sd, ry=.305 - .0020 * k['hp'] + .003 * k['bend'], rz=.715 - .0062 * k['hp'] - .003 * k['bend'] - k['crouch'], rex=1, rey=.1, rez=-.15 + .1 * st, rsh=.02,
              lx=-.12, ly=.225, lz=.47 + .006 * osc(c.t, 1.3), lex=-1, lez=-.5, hipx=.012 * osc(c.t, .9) - .008 * sd, twist=3 * st, side=1.5 * st, mo=.42, mw=.72, mc=.1, mx=.5 * sd, teeth=1.5, arc=-.8, ba=4, sway=.12 * st, blink_=u < 1.9, **k)
    P, N = f._on(mx, -.092); mp = P + N[:, 1] * .012; hd = f.hR + f.mR[:, 2] * .01; d = norm(hd - mp); bc = srgb('#2C9CC8')
    line(b, [mp - d * .012, mp + d * .05, hd, hd + d * .06], np.array([.013, .011, .015, .014]), bc, m=8, flat=.7); rbox(b, mp + d * .014, np.stack([d, N[:, 1], np.cross(d, N[:, 1])], 1), V(.060, .032, .024), WHITE, r=.005)
    cp, cn = f._on(sd * .105, -.075); ell(b, cp - cn[:, 1] * .012, cn, V(.052, .030, .046), c.lk['skin'], n=7, m=12)   # 腮帮子被顶起来
    # 一嘴泡沫
    fo = srgb('#F7FBFF'); r = np.random.default_rng(5)
    for i in range(9 if not far else 3):
        a = i * .785 + .3; e = i > 0; x = math.cos(a) * .040 * e + mx * .3; z = -.100 + math.sin(a) * .024 * e - (.012 if i % 3 == 0 else 0); g = (.013 + .010 * r.random()) * (1 + .22 * math.sin(c.t * 9 + i * 1.7) * (.3 + .7 * go)); P, N = f._on(x, z); ell(b, P + N[:, 1] * .006, N, V(g, g * .8, g), fo, n=6, m=9, emit=.08)
    if not far:
        v = (c.t / 1.5) % 1; P, N = f._on(.022, -.125 - .030 * v); ell(b, P + N[:, 1] * .005, N, V(.010, .009, .015 + .008 * v), fo, n=6, m=8)
        for i in range(3): v = (c.t * .5 + i / 3) % 1; g = .013 * math.sin(math.pi * v)**.6; ell(b, f.hc + c.M @ V(-.30 + .04 * math.sin(v * 7 + i), .14 + .03 * i, -.10 + .34 * v), np.eye(3), V(g, g, g) + 1e-4, srgb('#DDF1FF'), n=6, m=8, rough=.08, emit=.15)
    m0 = f.hL + c.M @ V(.045, .045, .012); mug(b, m0, c.R(200), c.col)


# ================================================================ 9 打喷嚏
@act('sneeze')
def sneeze(c):
    """鼻子痒 -> 啊… -> 啊——…… -> 阿嚏！整个人弹出去 -> 懵 -> 拿纸擦鼻子"""
    b = c.buf; T = PER['sneeze']; u = c.t % T; far = c.lod == 2
    k = keys(c.t, [(0, dict(bend=2, hp=0, hr=0, hy=0, eo=.9, mo=0, mw=.6, mc=-.2, bh=.4, ba=8, lx=-.22, ly=.08, lz=.33, rx=.20, ry=.14, rz=.36, y=0, z=0, crouch=0, sq=0, wind=0, slump=0, teeth=0, flp=0, frp=0, blush=.5)),
                   (.35, dict(hp=-6, eo=.5, mo=.35, mw=.55, bh=1.0, ba=16, bend=-3, lx=-.25, ly=.16, lz=.44, rx=.25, ry=.16, rz=.44)), (.55, dict(hp=-3, eo=.7, mo=.15, bend=0)),
                   (.90, dict(hp=-14, eo=.25, mo=.7, mw=.75, bh=1.5, ba=20, bend=-9, lx=-.30, ly=.17, lz=.58, rx=.30, ry=.17, rz=.58, crouch=0)), (1.02, dict(hp=-12, bend=-7)),
                   (1.36, dict(hp=-24, eo=0, arc=.6, mo=1.05, mw=.95, bh=1.7, ba=22, bend=-16, lx=-.33, ly=.14, lz=.68, rx=.33, ry=.14, rz=.68, crouch=-.015, sq=-.05, y=-.03, slump=-.5)),
                   (1.50, dict(hp=-24, bend=-17, y=-.03, z=0, wind=0)),
                   (1.60, dict(hp=-6, eo=0, arc=.7, mo=.95, mw=1.1, mc=-.6, teeth=1.5, bh=-.8, ba=-22, bend=44, lx=-.32, ly=-.20, lz=.40, rx=.32, ry=-.20, rz=.40, crouch=.05, sq=.07, y=.02, z=.05, wind=-.7, slump=.5, blush=1), 'i'),
                   (1.74, dict(bend=47, hp=-2, z=0, y=-.06, mo=.3, mw=.7, crouch=.09, wind=.5), 'o'), (1.86, dict(eo=0, bend=30, hp=2)),
                   (2.05, dict(bend=6, hp=2, eo=1.25, mo=0, mc=-.3, mw=.5, bh=1.2, ba=8, crouch=.0, sq=0, y=-.04, wind=0, slump=0, lx=-.24, ly=.06, lz=.33, rx=.23, ry=.10, rz=.36, teeth=0, z=0), 'b'),
                   (2.30, dict(eo=1.2, hr=6, bh=1.2, rx=.17, ry=.22, rz=.48)),
                   (2.52, dict(rx=.055, ry=.330, rz=.725, eo=.3, hp=4, hr=4, bh=.2, ba=14, mc=-.5, y=-.02)), (2.66, dict(rx=.085, hr=8, eo=0, arc=-.6)), (2.80, dict(rx=.035, hr=0)), (2.94, dict(rx=.085, rz=.725, ry=.330, hr=7, eo=0)),
                   (3.18, dict(rx=.20, ry=.16, rz=.40, eo=.95, hr=0))], loop=T)
    tr = ramp(u, 1.0, 1.3) * (1 - ramp(u, 1.5, 1.55)); k['hr'] += 1.6 * tr * shake(c.t, 6.5); k['mwob'] = 0
    f = c.fig(lex=-.9, ley=-.1, lez=-.4, rex=.9, rey=-.1, rez=-.4, swayf=.4 * tr, gx=0, gz=.3 * tr, eol=0, eor=0, bd=0, blink_=False, **k)
    # 手里那团纸
    p = f.hR + f.mR[:, 2] * .045; ell(b, p, f.mR @ ry(20), V(.050, .034, .044), WHITE, n=7, m=8); ell(b, p + f.mR @ V(.02, .012, .02), f.mR @ ry(-35), V(.034, .030, .036), WHITE * .95, n=6, m=7)
    # 喷出来的一团
    v = (u - 1.585) / .62
    if 0 < v < 1 and not far:
        m_, n_ = f._on(0, -.105); mp = lerp(m_ + n_[:, 1] * .03, c.W(0, .42, .54), ramp(v, .05, .2)); d = norm(c.M @ V(0, 1, -.42)); X = c.M[:, 0]; Y = np.cross(X, d); r = np.random.default_rng(11); e = 1 - (1 - v)**2.6
        for i in range(24):   # 往外散成一个喇叭口，别糊在脸上
            a = i * 2.4 + r.random(); w = .35 + .65 * r.random(); q = mp + d * (.02 + (.10 + .28 * r.random()) * e) + (X * math.cos(a) * 1.25 + Y * math.sin(a)) * (.03 + .30 * e * w) - V(0, 0, .14) * v * v
            q[2] = max(q[2], c.pos[2] + .012); g = (.009 + .016 * r.random()) * (1 - v)**.6; ell(b, q, np.eye(3), V(g, g, g), srgb('#E4F3FF'), n=6, m=8, rough=.1, emit=.2)
    if 1.95 < u < 2.5 and not far:   # 懵: 头顶转两颗星
        for i in range(3): a = c.t * 7 + i * 2.1; star(b, f.hc + V(0, 0, .29) + c.M @ V(math.cos(a) * .17, math.sin(a) * .10, .02 * math.sin(a * 2)), .028 * math.sin(math.pi * (u - 1.95) / .55)**.5, srgb('#FFC94D'), c.M, emit=.9)


# ================================================================ 10 拉着吊环打瞌睡
@act('strap_doze')
def strap_doze(c):
    """眼皮一格一格往下掉 -> 头栽下去 -> 膝盖一软整个人挂在吊环上 -> 弹起来装没事"""
    b = c.buf; T = PER['strap_doze']; u = c.t % T; far = c.lod == 2; tr = osc(c.t, 1.05, 0, 1.) + .4 * osc(c.t, .43, .2); coat = c.lk['cut'] in ('coat', 'rain')
    k = keys(c.t, [(0, dict(eo=.55, hp=2, hr=0, hy=0, crouch=.0, side=0, bend=2, mo=0, mc=-.1, bh=.7, hx_=.0, slump=.2, twist=0, sw=0)), (.45, dict(eo=.32, hp=5, slump=.35)), (.62, dict(eo=.5, hp=1)), (1.05, dict(eo=.05, hp=11, hr=6, slump=.5, bend=5)), (1.25, dict(eo=.40, hp=5, hr=3)),
                   (1.75, dict(eo=0, hp=20, hr=10, bend=9, slump=.7, crouch=.015, side=2, mo=.15)), (2.35, dict(eo=0, hp=27, hr=13, bend=12, slump=.85, crouch=.03, side=4, mo=.30, sw=.4, hx_=-.01)),
                   (2.62, dict(crouch=.055, bend=13, side=-14, hr=20, hp=22, hx_=-.055, sw=1, eo=0, mo=.4, twist=14), 'i'), (2.76, dict(crouch=.058, eo=0, side=-18, sw=1.1), 'o'),
                   (2.92, dict(crouch=-.01, side=0, bend=-5, hp=-8, hr=0, eo=1.3, mo=.3, bh=1.6, slump=-.4, hx_=0, sw=-.35, twist=0, hy=0), 'b'), (3.15, dict(crouch=0, bend=0, hp=0, sw=.2, hy=0)), (3.36, dict(hy=26, eo=1.1, mo=0, mc=.2, slump=0, bh=.8, sw=0)), (3.62, dict(hy=-22, eo=1.0, mc=.3)), (3.95, dict(hy=0, eo=.8, mc=.1))], loop=T)
    sw = k.pop('sw'); hx = k.pop('hx_'); k['crouch'] = min(k['crouch'], .03) if coat else k['crouch']; k['side'] += 1.5 * tr; H = V(.315 - .055 * sw + .010 * tr, .045 + .015 * tr, .858 - .022 * max(sw, 0))
    f = c.fig(rx=H[0], ry=H[1], rz=H[2] - .028, rex=1, rey=.1, rez=-.1, rsh=.03 * max(sw, 0), lx=-.235 - .02 * sw, ly=.03 + .03 * sw, lz=.29 - k['crouch'] * .8, lex=-.8, hipx=hx + .012 * tr, mw=.6, arc=-.9, ba=6, gx=-k['hy'] * .02, flx=-.11, frx=.11, fla=10, fra=-10, sway=.25 * tr, blink_=u > 2.95, **k)
    # 横杆、立柱、吊环（环跟着手）
    bz = 1.17; cyl(b, c.W(-.47, 0, bz), c.W(.47, 0, bz), .018, METAL, m=10, rough=.3); cyl(b, c.W(.455, 0, 0), c.W(.455, 0, bz), .018, METAL, m=10, rough=.3); cyl(b, c.W(.455, 0, 0), c.W(.455, 0, .02), .05, METAL * .8, m=14)
    g = f.hR + c.M @ V(0, .0, .008); top = c.W(.30, 0, bz); d = norm(top - g); X = norm(c.M[:, 0] - d * np.dot(c.M[:, 0], d)); Mr = np.stack([X, d, np.cross(X, d)], 1); rc = g + d * .058; sc = srgb('#F2C230')
    torus(b, rc, Mr, .058, .013, sc, n=22, m=9, rough=.35); line(b, [rc + d * .062, top - d * .012], .017, srgb('#454C59'), flat=.35, hint=X); torus(b, top, np.stack([c.M[:, 1], V(0, 0, 1), c.M[:, 0]], 1), .026, .010, srgb('#454C59'), n=12, m=7)
    if not far:   # 旁边还空着两个，跟着车晃
        for x in (-.43,): a = c.R() @ ry(9 * osc(c.t - .1, 1.05) + 2 * tr); t0 = c.W(x, -.10 if x > -.1 else 0, bz); line(b, [t0, t0 - a[:, 2] * .16], .012, srgb('#454C59'), flat=.35, hint=a[:, 0]) if x < -.1 else None; torus(b, t0 - a[:, 2] * .215, np.stack([a[:, 0], a[:, 2], a[:, 1]], 1), .048, .010, sc * .9, n=16, m=7, rough=.35) if x < -.1 else None
    bag(b, f.hL + c.M @ V(0, .01, -.02), c.R(80 + 6 * tr) @ ry(5 * tr + 10 * sw), V(.22, .085, .17), c.col, handle=.06)


# ================================================================ 11 翻包找钥匙
def key(b, p, M, s, col=None):
    """一把大钥匙: p 是圆头中心，齿朝 -z"""
    col = srgb('#F5BE3A') if col is None else col; torus(b, p, np.stack([M[:, 0], M[:, 2], M[:, 1]], 1), .026 * s, .009 * s, col, n=14, m=7, rough=.3)
    line(b, [p - M[:, 2] * .030 * s, p - M[:, 2] * .105 * s], .0085 * s, col, rough=.3)
    for z, w in ((.078, .026), (.098, .032)): rbox(b, p - M[:, 2] * z * s + M[:, 0] * w * .5 * s, M, V(w, .013, .011) * s, col, r=.003 * s, rough=.3)


@act('key_lost')
def key_lost(c):
    """整只手伸进包里掏 -> 往外扔东西 -> 停住想 -> 又掏。钥匙就叼在自己嘴里"""
    b = c.buf; T = PER['key_lost']; u = c.t % T; far = c.lod == 2
    k = keys(c.t, [(0, dict(rx=.03, ry=.30, rz=.50, hp=20, bend=14, hy=0, hr=5, eo=1, gz=-.8, gx=.2, side=0, by=0, tl=0, crouch=.02)), (.22, dict(rx=-.05, rz=.455, hr=-3, crouch=.035, tl=6)), (.42, dict(rx=.05, rz=.49, hr=5)), (.62, dict(rx=-.04, rz=.45, hr=-4, crouch=.035, tl=-7)), (.82, dict(rx=.05, rz=.48, hr=6, tl=5)), (1.05, dict(rx=0, rz=.45, crouch=.04, tl=0, bend=17)),
                   (1.28, dict(rx=.30, ry=.24, rz=.86, hp=6, bend=2, hy=-14, crouch=0, gx=.6, gz=.2), 'o'), (1.42, dict(rx=.40, ry=.16, rz=.72, hy=-10)), (1.72, dict(rx=.02, ry=.30, rz=.52, hp=20, bend=15, hy=0, gz=-.8, gx=0)), (1.95, dict(rx=.05, rz=.45, tl=-6, crouch=.04)), (2.12, dict(rx=-.05, rz=.49, hr=-5)), (2.30, dict(rx=.04, rz=.445, tl=6, hr=5, crouch=.04)),
                   (2.60, dict(rx=.0, ry=.30, rz=.50, hp=-4, bend=2, hr=0, eo=1.25, gz=.6, gx=-.9, crouch=0, tl=0, hy=10)), (2.92, dict(gx=-.9, hy=10)), (3.10, dict(gx=.9, hy=-10, hr=6)), (3.42, dict(gx=.9, hy=-10, eo=1.2)), (3.62, dict(hp=18, bend=13, gz=-.8, gx=.2, eo=1, hy=0))], loop=T)
    k.pop('by'); tl = k.pop('tl'); lift = -.6 * k['crouch']; Mb = c.R() @ ry(tl) @ rx(-9); bc = c.W(-.005, .315 + .0012 * k['bend'], .375 + lift); sz = V(.30, .17, .22)
    wob = shake(c.t, 4.) * .006 * (k['rz'] < .52)
    f = c.fig(lx=-.155, ly=.285, lz=.33 + lift, lex=-1, ley=-.2, lez=-.3, rex=1, rey=0, rez=.15, mo=.0, mc=.0, mw=.75, hipx=.01 * osc(c.t, 1.1), **{**k, 'rz': k['rz'] + lift * .5})
    # 包: 上口敞着
    bcx = c.col if c.col.sum() > .5 else srgb('#C98F4E'); o = bc + c.M @ V(wob, 0, 0); n = 7; pr = np.array([[-.11, .86], [-.10, .97], [-.02, 1.04], [.07, 1.0], [.115, .98], [.118, .92], [.06, .88], [.02, .84], [.02, .001]])
    a = np.linspace(0, 2 * math.pi, 28, endpoint=False); sx = np.sign(np.cos(a)) * np.abs(np.cos(a))**.55 * sz[0] / 2; sy = np.sign(np.sin(a)) * np.abs(np.sin(a))**.55 * sz[1] / 2
    P = o + (np.stack([(pr[:, 1:] * sx), (pr[:, 1:] * sy), np.repeat(pr[:, :1], 28, 1)], -1).reshape(-1, 3)) @ Mb.T; b.add(P, grid_faces(len(pr), 28), np.repeat(np.array([bcx] * 6 + [bcx * .35] * 3), 28, 0)); rbox(b, o - Mb[:, 2] * .104, Mb, V(sz[0] * .86, sz[1] * .84, .02), bcx * .8, r=.009)
    rbox(b, o + Mb @ V(0, sz[1] / 2 + .006, -.02), Mb, V(.17, .022, .10), bcx * .82, r=.010)
    for s in (-1, 1): t = np.linspace(0, math.pi, 9); line(b, o + (np.stack([np.cos(t) * .07, np.full(9, s * .082 + (.03 * s) * np.sin(t)), .10 - np.sin(t) * (.055 if s > 0 else .05)], -1)) @ Mb.T, .010, bcx * .6)
    if not far:   # 露头的东西
        line(b, [o + Mb @ V(-.10, .02, .06), o + Mb @ V(-.115, .03, .19)], .014, srgb('#3F6E8C')); torus(b, o + Mb @ V(-.140, .034, .195), np.stack([Mb[:, 0], Mb[:, 2], Mb[:, 1]], 1), .026, .011, srgb('#3F6E8C'), n=10, m=7, a0=0, a1=180); rbox(b, o + Mb @ V(.105, .0, .115), Mb @ ry(12), V(.05, .09, .12), srgb('#F1E9DA'), r=.006)
    # 往外扔的: 一根香蕉、一只袜子
    v = (u - 1.34) / .62
    if 0 < v < 1.9:
        w = min(v, 1); q = c.W(.40 + .10 * w, .20 + .16 * w, max(.72 + .85 * w - 1.55 * w * w, .03)); M = c.R(20) @ ry(420 * w); s = 1 - ramp(v, 1.6, 1.9)
        if s > .02: a = np.linspace(-1, 1, 7); tube(b, q + (np.stack([a * .060, 0 * a, .034 * a * a], -1) * s) @ M.T, np.array([.007, .016, .021, .022, .020, .015, .008]) * s, srgb('#F6CE3F'), m=8)
    # 嘴里叼着的钥匙
    P, N = f._on(.0, -.088); Mk = np.stack([N[:, 2], N[:, 1], -N[:, 0]], 1) @ ry(12 + 4 * shake(c.t, 2.)); key(b, P + N[:, 1] * .022 + N[:, 0] * -.070 - N[:, 2] * .012, np.stack([N[:, 2], N[:, 1], -N[:, 0] * .97 + N[:, 2] * .1], 1), 1.18)


# ================================================================ 12 咖啡洒身上
@act('coffee_spill')
def coffee_spill(c):
    """端起来美美要喝 -> 手一滑，泼一胸口 -> 架着胳膊僵住 -> 低头看 -> 揪起湿衣服，抬头委屈"""
    b = c.buf; T = PER['coffee_spill']; u = c.t % T; far = c.lod == 2; cf = srgb('#6B3A1E')
    k = keys(c.t, [(0, dict(rx=.17, ry=.25, rz=.52, lx=-.21, ly=.10, lz=.31, bend=2, hp=0, hr=0, eo=.75, mo=0, mc=-.4, mw=.7, ba=14, bh=.2, tl=0, tw=0, z=0, y=0, crouch=0, slump=0, sq=0, gz=0)),
                   (.45, dict(rx=.135, ry=.335, rz=.665, hp=-6, eo=0, arc=-1, mc=.9, ba=0, tl=-14, tw=0, mo=0, bend=-1)), (.72, dict(rx=.13, ry=.335, rz=.680, eo=0, tl=-18, mo=.2, mw=.45, mc=.6)),
                   (.88, dict(tl=60, tw=20, rz=.70, ry=.34, rx=.15, eo=1.3, mo=.4, bh=1.6), 'i'), (1.10, dict(rx=.34, ry=.20, rz=.62, lx=-.36, ly=.18, lz=.60, tl=25, tw=-35, bend=-16, hp=2, eo=1.3, mo=1., mw=.7, mc=-.4, z=.03, y=-.06, crouch=0, sq=-.04), 'o'),
                   (1.24, dict(z=0, crouch=.045), 'i'), (1.62, dict(rx=.36, ry=.17, rz=.56, lx=-.38, ly=.16, lz=.55, tl=5, tw=-20, bend=-9, crouch=.01, mo=.85, sq=0, eo=1.3)),
                   (1.95, dict(hp=24, bend=2, gz=-1, eo=1, mo=.4, bh=1, ba=14)), (2.30, dict(lx=-.06, ly=.27, lz=.46, hp=24, slump=.4, rx=.33, rz=.45, mo=0, mc=-.9, ba=24, eo=.9)), (2.55, dict(lx=-.05, ly=.325, lz=.47)), (2.72, dict(lx=-.06, ly=.275, lz=.455)), (2.88, dict(lx=-.05, ly=.325, lz=.47, hp=22, gz=-1)),
                   (3.12, dict(hp=-2, gz=.4, eo=1.15, mc=-1.2, mw=.6, ba=30, bh=.5, slump=.6, bend=4, lx=-.06, ly=.28, lz=.45, hr=8)), (3.36, dict(hp=-2, eo=1.15, hr=8, mc=-1.2, ba=28, rx=.30, ry=.18, rz=.44))], loop=T)
    tl = k.pop('tl'); tw = k.pop('tw'); c.lk = dict(c.lk, scarfstyle=2)
    f = c.fig(lex=-.9, ley=-.1, lez=-.3, rex=1, rey=-.1, rez=-.3, gx=0, mx=0, bd=0, eol=0, eor=0, mwob=0, blink_=u < .3 or u > 3.0, **k)
    # 胸口那滩
    g = 1 + .22 * (pulse(u - 1.0, 9, .5) if u > 1.0 else 0); wet = lambda uu, aa, r1, r2: ell(b, f.bodypt(uu, aa, .010)[0], _bf(f, uu, aa), V(r1, .010, r2) * g, cf, n=7, m=12, rough=.25)
    wet(.56, 88, .080, .064); wet(.46, 104, .054, .058); wet(.62, 64, .042, .040); wet(.50, 66, .040, .044)
    if not far:
        wet(.40, 74, .030, .030); wet(.66, 100, .022, .020)
        for i, (aa, sp) in enumerate(((78, .0), (96, .45), (66, .7))): v = (c.t * .55 + sp) % 1; uu = .42 - .34 * v; ell(b, f.bodypt(uu, aa, .010)[0], _bf(f, uu, aa), V(.010, .009, .018) * (1 - .5 * v), cf, n=6, m=8, rough=.15)
    m0 = f.hR + c.M @ V(-.050, .030, .015); Mm = c.R() @ rz(tw) @ rx(-tl * .8 if tl < 0 else tl * .2) @ ry(-tl * .9 if tl > 0 else 0); mug(b, m0, Mm @ rz(0), WHITE, 0); cyl(b, m0 + Mm[:, 2] * .040, m0 + Mm[:, 2] * .0515, .034, cf, m=12)
    # 飞出来的咖啡
    v = (u - .84) / .30
    if 0 < v < 1:
        p0 = c.W(.08, .40, .74); p1 = f.bodypt(.56, 86, .03)[0]
        for i in range(7 if not far else 3): w = min(max(v * 1.25 - i * .05, 0), 1); q = p0 * (1 - w) + p1 * w + V(0, 0, .26 * w * (1 - w)) + c.M @ V(.035 * math.sin(i * 2.4), .03 * math.cos(i * 1.7), 0) * 1.2; s = .030 - .0028 * i; ell(b, q, np.eye(3), V(s, s, s * 1.25), cf, n=7, m=9, rough=.15)
    v = (u - 1.12) / .45
    if 0 < v < 1 and not far:
        for i in range(8): a = i * .8; p1 = f.bodypt(.55, 85, .03)[0]; ell(b, p1 + c.M @ V(math.cos(a) * .20 * v, .16 * v + .02, math.sin(a) * .16 * v - .25 * v * v + .05 * v), np.eye(3), V(1, 1, 1.2) * .013 * (1 - v), cf, n=6, m=7, rough=.15)


def _bf(f, u, a):
    """身体表面某点的坐标架（沿面、朝外、朝上）"""
    p = f.bodypt([u, u, min(u + .02, 1)], [a - 3, a + 3, a]); x = norm(p[0] - p[1]); z = norm(p[2] - (p[0] + p[1]) / 2); y = norm(np.cross(z, x)); return np.stack([x, y, np.cross(x, y)], 1)


# ================================================================ 13 系领带
@act('tie_fix')
def tie_fix(c):
    """一手扶结一手拽 -> 往上一推，勒着了 -> 赶紧松开喘口气 -> 左右正一正 -> 下巴一抬，挺满意"""
    b = c.buf; T = PER['tie_fix']; u = c.t % T; far = c.lod == 2
    k = keys(c.t, [(0, dict(kz=-.045, lz=.40, hp=15, hr=0, eo=.75, gz=-.8, mo=0, mc=-.1, mw=.5, mx=.5, bh=0, ba=-8, bend=4, slump=0, sq=0, rx=.045, kx=0, tail=0, blush=.35, pat=0, crouch=0)), (.40, dict(lz=.36, hr=5, kz=-.040)), (.62, dict(lz=.40, hr=-4)),
                   (.95, dict(kz=-.055, lz=.38, hp=10, crouch=.02, eo=.6, mc=-.4)), (1.14, dict(kz=.012, lz=.315, hp=-7, eo=1.3, bh=1.6, ba=10, mo=0, mc=-.7, mw=.4, mx=0, blush=1.3, sq=-.03, bend=-3, crouch=-.01, gz=0), 'o'), (1.70, dict(kz=.012, lz=.315, eo=1.3, blush=1.4, hp=-6, sq=-.03)),
                   (1.95, dict(kz=-.050, lz=.39, hp=8, eo=0, arc=-.8, mo=.55, mw=.6, mc=0, blush=.7, slump=.7, bend=7, bh=.5, ba=14, sq=.02, crouch=.02)), (2.30, dict(mo=.2, slump=.4, eo=0)),
                   (2.55, dict(kz=-.018, lz=.40, hp=9, hr=-9, eo=.9, gz=-.7, mo=0, mc=.1, slump=0, bend=2, kx=-.012, ba=-6, crouch=0, blush=.4)), (2.85, dict(kx=.012, hr=9)), (3.10, dict(kx=0, hr=0, lz=.40)),
                   (3.40, dict(hp=-9, bend=-7, slump=-.8, mc=1., mw=.85, eo=.62, bh=.8, ba=-6, gz=0, mx=.4, kz=-.015, lz=.40, pat=1, rx=.05)), (3.95, dict(hp=-9, bend=-7, slump=-.8, mc=1., eo=.62, pat=1, mx=.4)), (4.15, dict(pat=0))], loop=T)
    kz = k.pop('kz'); kx = k.pop('kx'); k.pop('tail'); pat = k.pop('pat'); lk = dict(c.lk, scarfstyle=2); c.lk = lk; gag = ramp(u, 1.12, 1.2) * (1 - ramp(u, 1.7, 1.8)); k['hr'] += 3 * gag * shake(c.t, 5.); pt = pat * max(0, shake(c.t, 2.6)) * .03
    by = .0032 * k['bend'] + .02 * max(k['slump'], 0)
    lh = V(lerp(-.030, -.055, pat), lerp(.250, .205, pat) + by * .6 + pt, lerp(k.pop('lz') - .055, .40, pat)); rh = V(k.pop('rx') + kx, .205 + by, .520 + kz - k['crouch'])
    if pat > .3: rh = lerp(rh, V(.30, .02, .40), smooth((pat - .3) / .7))
    f = c.fig(lx=lh[0], ly=lh[1], lz=lh[2], rx=rh[0], ry=rh[1], rz=rh[2], lex=-1, ley=-.1, lez=-.25, rex=1, rey=-.1, rez=-.15, gx=0, bd=0, eol=0, eor=0, teeth=0, mwob=0, hipx=.01 * osc(c.t, 2.2), blink_=False, **k)
    # 领带: 贴着胸口垂下来，被手拽着的地方跟着手走
    tc = srgb('#2B6C8F') if c.lk['top'][0] > c.lk['top'][2] or c.lk['top'].sum() > .9 else srgb('#E0A93A'); ku = .80 + kz * 2.2; uu = np.linspace(ku, .06, 11); aa = 90 - kx * 380 * np.linspace(1, .3, 11); P = f.bodypt(uu, aa, .026)
    pull = (1 - pat); q = f.hL - f.mL[:, 2] * .0 + c.M @ V(.028, .010, 0)
    for i in range(len(P)): w = math.exp(-((P[i][2] - q[2]) / .07)**2) * pull; P[i] = P[i] * (1 - w) + (P[i] * V(0, 0, 1) + q * V(1, 1, 0)) * w
    tube(b, P, np.array([.018, .024, .030, .035, .039, .043, .046, .049, .051, .048, .014]) * 1.05, tc, m=10, flat=.28, hint=c.M[:, 0], rough=.4)
    kp = f.bodypt(ku + .035, 90 - kx * 380, .032)[0]; ell(b, kp, f.Mneck, V(.038, .028, .034), tc * .85, n=8, m=12, rough=.4)
    if not far:
        for i in (3, 5, 7): d = norm(P[i + 1] - P[i]); line(b, [P[i] + c.M @ V(-.032, .012, .012), P[i] + c.M @ V(.032, .012, -.014)], .0065, WHITE, m=5)
        for sd in (-1, 1): line(b, f.bodypt([.955, .90, .84], [90 + sd * 4, 90 + sd * 20, 90 + sd * 13], .034), np.array([.018, .026, .010]), WHITE, m=8, flat=.3, hint=c.M[:, 0])


# ================================================================ 14 拆快递
@act('package_open')
def package_open(c):
    """抠胶带往上拽，拽，再拽 -> 啪开了，人往后一仰 -> 扒着看，眼睛亮了 -> 捧出一只小黄鸭贴脸 -> 又放回去盖好"""
    b = c.buf; T = PER['package_open']; u = c.t % T; far = c.lod == 2; h = .13
    rbox(b, c.W(0, .29, h / 2), c.R(), V(.50, .34, h), srgb('#8E6B4D'), r=.02); k = keys(c.t, [
        (0, dict(rx=.03, ry=.315, rz=.375, lx=-.13, ly=.27, lz=.385, bend=24, hp=12, y=-.10, crouch=.04, fa=0, eo=.8, gz=-.8, mo=0, mc=.2, mw=.6, bh=0, ba=-8, hr=0, z=0, dk=0, sq=0, teeth=0, slump=0)),
        (.30, dict(rx=.045, ry=.33, rz=.44, bend=20)), (.44, dict(rx=.09, ry=.25, rz=.58, bend=4, eo=0, arc=.6, ba=-24, bh=-.6, mc=-.6, mo=.4, teeth=3, mw=1.1, crouch=.06, hr=6)), (.62, dict(rx=.07, rz=.53, bend=9, hr=2)), (.76, dict(rx=.11, ry=.22, rz=.64, bend=-3, crouch=.07, hr=-6)), (.92, dict(rx=.09, rz=.59, bend=2, hr=2)), (1.12, dict(rx=.14, ry=.19, rz=.70, bend=-9, crouch=.08, hr=8, fa=0, lx=-.13, ly=.27, lz=.385, y=-.10)),
        (1.28, dict(rx=.33, ry=.02, rz=.93, lx=-.34, ly=.12, lz=.62, bend=-19, fa=1.15, eo=1.3, arc=1, ba=8, bh=1.6, mo=.7, mc=0, mw=.6, teeth=0, y=-.17, z=.02, crouch=.0, hr=0, hp=0), 'o'), (1.46, dict(fa=.95, z=0, crouch=.05), 'i'),
        (1.80, dict(rx=.165, ry=.29, rz=.44, lx=-.165, ly=.29, lz=.44, bend=26, hp=14, y=-.10, eo=1.3, gz=-1, mo=.5, mc=.6, mw=.7, fa=1, crouch=.02, bh=1.2, dk=0)), (2.10, dict(bend=29, hp=14, eo=1.3, dk=0)),
        (2.30, dict(rx=.075, ry=.30, rz=.32, lx=-.075, ly=.30, lz=.32, bend=32, dk=0, mc=.9)), (2.70, dict(rx=.075, ry=.295, rz=.565, lx=-.075, ly=.295, lz=.565, bend=4, hp=6, dk=1, gz=-.5, mc=1.1, mo=.6, mw=1.1, eo=1.2), 'b'), (2.95, dict(dk=1, eo=1.2, hr=0, rz=.56, lz=.56)),
        (3.15, dict(rx=.185, ry=.265, rz=.66, lx=.05, ly=.285, lz=.60, hr=13, hp=2, eo=0, arc=1, mo=.0, mc=1.2, mw=1., dk=1, ba=6)), (3.55, dict(rx=.185, ry=.265, rz=.66, lx=.05, ly=.285, lz=.60, hr=15, eo=0, dk=1, bend=2)),
        (3.88, dict(rx=.075, ry=.30, rz=.32, lx=-.075, ly=.30, lz=.32, bend=31, hr=0, hp=12, eo=1, mo=0, mc=.8, dk=0, fa=1)), (4.05, dict(rx=.11, ry=.33, rz=.46, lx=-.12, ly=.26, lz=.46, bend=24, fa=.6)), (4.22, dict(rx=.06, ry=.33, rz=.385, lx=-.13, ly=.27, lz=.385, fa=0), 'i')], loop=T)
    fa = k.pop('fa'); dk = k.pop('dk'); o = c.W(0, .29, h); s = V(.36, .26, .21); wall = CARD
    f = c.fig(lex=-1, ley=-.2, lez=.1, rex=1, rey=-.2, rez=.1, gx=0, mx=0, bd=0, eol=0, eor=0, mwob=0, blush=.6, blink_=False, **k)
    # 箱子四壁 + 两扇盖
    for sx in (-1, 1): rbox(b, o + c.M @ V(sx * (s[0] / 2 - .006), 0, s[2] / 2), c.R(), V(.012, s[1], s[2]), wall, r=.004)
    for sy in (-1, 1): rbox(b, o + c.M @ V(0, sy * (s[1] / 2 - .006), s[2] / 2), c.R(), V(s[0], .012, s[2]), wall * (1 if sy > 0 else .85), r=.004)
    rbox(b, o + c.M @ V(0, 0, .06), c.R(), V(s[0] - .02, s[1] - .02, .10), wall * .5, r=.004); rbox(b, o + c.M @ V(0, s[1] / 2 + .001, .13), c.R(), V(.045, .005, .15), srgb('#E3CDA0'), r=.001)
    for sy in (-1, 1):
        ang = fa * (128 if sy > 0 else 118); Mf = c.M @ rx(sy * ang); hg = o + c.M @ V(0, sy * s[1] / 2, s[2] - .002); rbox(b, hg - Mf[:, 1] * sy * s[1] * .25 + Mf[:, 2] * .004, Mf, V(s[0] * .99, s[1] * .5 - .002, .009), wall * 1.05, r=.003)
    tcol = srgb('#E9D9AE')
    if u < 1.2 or u > 4.1:   # 胶带: 一头粘在箱子上一头在手里
        p0 = o + c.M @ V(0, .02, s[2] + .008); hd = f.hR + f.mR[:, 2] * .03; w = ramp(u, .2, .42) * (u < 1.2); p1 = lerp(o + c.M @ V(.10, .03, s[2] + .008), hd, w)
        rbox(b, o + c.M @ V(-.07, 0, s[2] + .007), c.R(), V(.20, .042, .004), tcol, r=.001)
        if w > .02: tube(b, bez(p0, p0 + c.M @ V(.05, .0, .01), p1 - V(0, 0, .06), p1, 9), .020, tcol, m=8, flat=.12, hint=c.M[:, 1])
        else: rbox(b, o + c.M @ V(.08, 0, s[2] + .007), c.R(), V(.12, .042, .004), tcol, r=.001)
    elif not far and u < 1.75: hd = f.hR + f.mR[:, 2] * .03; w = 3 * shake(c.t, 3.); tube(b, bez(hd, hd + c.M @ V(.04, .02, .05), hd + c.M @ V(.10, .03, -.02 + .01 * w), hd + c.M @ V(.13, .02, -.10), 8), .020, tcol, m=8, flat=.12, hint=c.M[:, 1])
    # 缓冲泡沫粒
    fo = srgb('#F6EFE2'); r = np.random.default_rng(9)
    if fa > .15 and not far:
        for i in range(12): x, y = (r.random(2) - .5) * V(.30, .20); ell(b, o + c.M @ V(x, y, .135 + .03 * r.random()), rx(r.random() * 90) @ rz(i * 50), V(.024, .015, .015), fo, n=6, m=7)
    v = (u - 1.16) / .85
    if 0 < v < 1:
        for i in range(11 if not far else 4):
            a = r.random() * 6.28; sp = .10 + .26 * r.random(); up = .55 + .55 * r.random(); q = o + c.M @ V(math.cos(a) * sp * v, math.sin(a) * sp * v * .8, .20 + up * 1.9 * v - 2.1 * v * v); z = max(q[2], c.pos[2] + .02); ell(b, V(q[0], q[1], z), rx(v * 700 + i * 40) @ rz(i * 50), V(.024, .015, .015) * (1 - ramp(v, .85, 1)) + 1e-4, fo, n=6, m=7)
    # 小黄鸭（陶土的）
    if dk > .02:
        g = (f.hL + f.hR) / 2 if u < 3.0 or u > 3.62 else f.hR * .62 + f.hL * .38; w = ramp(u, 2.95, 3.12) * (1 - ramp(u, 3.58, 3.75)); d0 = (f.hL + f.hR) / 2 + c.M @ V(0, .035, .045); Md = c.R(0) @ ry(-10 * w); y = srgb('#F7C531')
        ell(b, d0, Md, V(.062, .070, .046), y, n=9, m=14); ell(b, d0 + Md @ V(0, .035, .066), Md, V(.041, .041, .040), y, n=9, m=14); ell(b, d0 + Md @ V(0, .080, .060), Md, V(.021, .020, .009), srgb('#EF7F2A'), n=6, m=10); ell(b, d0 + Md @ V(0, -.068, .018), Md @ rx(-35), V(.026, .030, .014), y * .95, n=6, m=9)
        for s_ in (-1, 1): ell(b, d0 + Md @ V(s_ * .022, .068, .078), Md, V(.006, .005, .008), INK, n=5, m=7, rough=.15); ell(b, d0 + Md @ V(s_ * .056, -.008, .004), Md, V(.014, .038, .024), y * .9, n=6, m=9)


# ================================================================ 15 排队看表
@act('queue_wait')
def queue_wait(c):
    """抬手看表 -> 脚尖一直点地 -> 踮脚歪出去看前面还有多少人 -> 泄气 -> 又看一眼表"""
    b = c.buf; T = PER['queue_wait']; u = c.t % T; far = c.lod == 2
    W0 = dict(lx=.035, ly=.275, lz=.560, hp=16, hr=-4, gz=-.8, gx=.2, bend=6, twist=-6)
    k = keys(c.t, [(0, dict(**W0, side=0, hipx=0, eo=.8, bh=.2, mc=-.4, mo=0, slump=.1, tip=0, tap=1, rx=.23, ry=.10, rz=.33, hy=0, crouch=0)), (.50, dict(**W0, lsh=0)), (.62, dict(lz=.585, hp=13)), (.76, dict(lz=.555, hp=17)), (1.0, dict(**W0, tap=1)),
                   (1.30, dict(lx=-.24, ly=.06, lz=.33, hp=0, gz=.1, gx=0, bend=2, twist=0, hr=0, tap=.4, crouch=.03, eo=1)),
                   (1.62, dict(side=21, hipx=.045, hy=-14, hr=6, tip=1, tap=0, eo=1.2, gx=.7, gz=.6, bh=1.1, crouch=-.012, lx=-.36, ly=.02, lz=.44, rx=.31, rz=.36, mo=.12, mw=.5), 'b'), (2.15, dict(side=23, tip=1, hipx=.045, hy=-14, eo=1.25, gx=.7, gz=.6)), (2.32, dict(side=17, tip=.5)), (2.48, dict(side=24, tip=1.1)),
                   (2.85, dict(side=0, hipx=0, tip=0, hy=0, hr=0, hp=11, eo=.45, gx=0, gz=-.3, bh=-.3, slump=1., crouch=.03, bend=11, mo=.35, mw=.6, mc=-.3, lx=-.22, ly=.06, lz=.27, rx=.23, rz=.28, tap=0)), (3.25, dict(mo=.05, slump=.95, hp=13, bend=11, mc=-.5)),
                   (3.55, dict(slump=.3, hp=0, bend=2, eo=.40, gx=-.9, gz=0, mo=0, mw=.9, mc=-.35, crouch=0, tap=0)), (3.90, dict(gx=-.9, eo=.40, hp=0, tap=1)), (4.12, dict(rx=.23, ry=.10, rz=.33))], loop=T)
    tip = k.pop('tip'); tap = k.pop('tap'); tp = max(0, shake(c.t, 2.8)) * tap
    f = c.fig(lex=-1, ley=-.1, lez=-.1, rex=.9, rey=-.4, rez=-.3, z=.028 * tip, flp=16 * tip, frp=16 * tip - 20 * tp, flz=-.004 * tip, frz=-.004 * tip + .010 * tp, fra=-14, frx=.095, mx=0, sway=.25 * tip, ba=4, blink_=u > 1.1 and u < 2.8, **k)
    # 手表
    w = f.hL - f.mL[:, 2] * .066; Mw = f.mL; r0 = .050; torus(b, w, Mw, r0, .015, srgb('#33383F'), n=16, m=7); d = norm(V(0, 0, 1) * .8 + c.M[:, 1] * .55); d = norm(d - Mw[:, 2] * np.dot(d, Mw[:, 2])); cyl(b, w + d * .048, w + d * .068, .042, srgb('#F0B93A'), m=16, rough=.3); cyl(b, w + d * .062, w + d * .072, .034, WHITE, m=14, emit=.35)
    if not far: e = np.cross(d, Mw[:, 2]); line(b, [w + d * .075, w + d * .075 + e * .024], .004, INK, m=5); line(b, [w + d * .075, w + d * .075 + Mw[:, 2] * .017], .0045, INK, m=5)
    # 排队的隔离带
    for s in (-1, 1):
        p = c.W(s * .43, .25, 0); cyl(b, p, p + V(0, 0, .022), .075, srgb('#3E444F'), m=18); cyl(b, p, p + V(0, 0, .43), .018, METAL, m=10, rough=.3); ell(b, p + V(0, 0, .445), np.eye(3), V(.030, .030, .026), METAL, n=8, m=12, rough=.3)
    a = np.linspace(-1, 1, 13); P = np.stack([c.W(x * .42, .25 + .012 * (1 - x * x) * osc(c.t, 1.7), .385 - .055 * (1 - x * x)) for x in a]); tube(b, P, .028, c.col, m=8, flat=.22, hint=(0, 0, 1))
    # 手里捏着的号
    tk = f.hR + f.mR[:, 2] * .05; rbox(b, tk, np.stack([c.M[:, 0], c.M[:, 1], V(0, 0, 1)], 1) @ rx(20) @ ry(-12), V(.055, .005, .080), WHITE, r=.002, emit=.05)
