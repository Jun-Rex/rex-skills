"""动作 e 组: 看书 写东西 讲方案 刷手机 找信号 自拍 颠勺 上秤 换灯泡 敲钉子 刷墙 抱枕头 坐地上 蹲着画圈 拖地"""
from act import *


# ---------------------------------------------------------------- 小工具
def _fr(z, xh):
    """z 轴朝 z、x 轴尽量朝 xh 的朝向"""
    z = norm(np.asarray(z, float)); y = norm(np.cross(z, xh)); return np.stack([np.cross(y, z), y, z], 1)


def _loc(p, *P):
    """站位坐标 -> 小人自己的坐标（小人挪了 x y z yaw 时，让手落在固定的东西上）"""
    return rz(p.get('yaw', 0.)).T @ (V(*P) - V(p.get('x', 0.), p.get('y', 0.), p.get('z', 0.)))


EASE['eb'] = lambda k: back(min(max(k, 0), 1)**1.5, 1.6)      # 冲过头再回来，但起步是软的


def _keys(t, ks, loop):
    """跟 keys 一样，但某一拍没写的参数就停在上一次的值上，不会偷偷往后面的值滑"""
    last = {}
    for k in ks: last.update(k[1])
    out = []
    for k in ks: last = {**last, **k[1]}; out.append((k[0], last) + tuple(k[2:]))
    return keys(t, out, loop)


def _fc(c, n): return c.face.get(n, POSE[n])


class _Probe(Fig):
    """只算骨架不画，先问一声头在哪、胳膊怎么走"""
    def _body(s, m): pass
    def _head(s, m): q = s.p['sq']; s.hrs = s.hr * s.sc * V(1 + q * .5, 1 + q * .5, 1 - q)
    def _arm(s, sd, path, m): s.__dict__['pL' if sd < 0 else 'pR'] = path
    def _leg(s, *a): pass
    def _scarf(s, m): pass
    def _extras(s, m): pass


def _fig(c, armL=None, armR=None, face=None, blink_=True, **k):
    """和 c.fig 一样，多一步: 胳膊碰到大头就从外面绕过去，不穿脸"""
    p = dict(POSE); p.update(c.face); p.update(k)
    if face: p.update(face)
    if blink_ and p['eo'] > .5: p['eo'] *= blink(c.t, c.i % 13)
    p['x'], p['y'], p['z'] = c.pos + c.M @ V(p['x'], p['y'], p['z']) * c.scale; p['yaw'] += c.yaw; p['scale'] = c.scale
    pr = _Probe(None, p, c.lk, c.lod, armL=armL, armR=armR, face=False, dims=c.dims); out = []
    for path in (pr.pL, pr.pR):
        path = np.array(path, float); n = len(path); r = np.interp(np.linspace(0, 1, n), [0, .15, .35, 1], [-.03, .02, .052, .050]) * c.scale; q = (path - pr.hc) @ pr.Mh; h = pr.hrs + r[:, None]; e = np.linalg.norm(q / h, axis=1)
        if (e < 1).any():
            q = q / np.minimum(e, 1)[:, None]; path = pr.hc + q @ pr.Mh.T; a = path.copy(); a[1:-1] = (path[:-2] + path[1:-1] * 2 + path[2:]) / 4; path = a
        out.append(path)
    c.f = Fig(c.buf, p, c.lk, c.lod, armL=out[0], armR=out[1], dims=c.dims); return c.f


def _puppet(k, sd, P):   # 把手的目标写进姿势
    k[sd + 'x'], k[sd + 'y'], k[sd + 'z'] = map(float, P); return k


def _pillow(b, c, M, w, h, th, col, trim, col2=None, n=13, **k):
    """枕头: 四角尖、四边收、中间鼓"""
    a = np.sin(np.linspace(-1, 1, n) * math.pi / 2); U, Z = np.meshgrid(a, a)
    X = w * U * (1 - .13 * (1 - Z * Z)); H = h * Z * (1 - .13 * (1 - U * U)); T = th * (np.maximum((1 - U**2) * (1 - Z**2), 0))**.52
    e = np.linspace(-1, 1, 9)[:-1]; f = 1 - .13 * (1 - e * e); o = np.ones(8); E = np.concatenate([np.stack([w * e, 0 * e, h * o * f], 1), np.stack([w * f, 0 * e, -h * e], 1), np.stack([-w * e, 0 * e, -h * f], 1), np.stack([-w * f, 0 * e, h * e], 1)])
    tube(b, np.concatenate([E, E[:1]]) @ np.asarray(M).T + c, .010, trim, m=6, cap=0)
    if col2 is not None: k_ = np.floor((U.ravel() + 1.2) * 3.2) % 2 == 0; col = np.where(k_[:, None], col, col2)
    for sd in (-1, 1):
        P = np.stack([X, T * sd, H], -1).reshape(-1, 3) @ np.asarray(M).T + c
        b.add(P, grid_faces(n, n, False)[:, ::sd], col, **k)


def _bird(b, p, M, peck=0., fly=0., col=srgb('#F2C14E')):
    """落在头顶的小鸟，p 是脚底"""
    Mb = M @ rx(-14 + 34 * peck); c = p + V(0, 0, .046); ell(b, c, Mb, V(.040, .054, .038), col, n=8, m=12); h = c + Mb @ V(0, .038, .036); ell(b, h, Mb, V(.030, .031, .029), col, n=7, m=11)
    cyl(b, h + Mb[:, 1] * .024, h + Mb[:, 1] * .052, .010, srgb('#E08A33'), r2=.002, m=7); tube(b, np.stack([c - Mb[:, 1] * .040 + Mb[:, 2] * .006, c - Mb[:, 1] * .092 + Mb[:, 2] * .022]), np.array([.015, .020]), col * .8, m=7, flat=.4, hint=Mb[:, 0])
    for sd in (-1, 1):
        ell(b, h + Mb @ V(sd * .022, .018, .009), Mb, V(.006, .006, .007), INK, n=5, m=6, rough=.2); ell(b, c + Mb @ V(sd * (.036 + .016 * fly), -.006, .006 + .012 * fly), Mb @ ry(-sd * 50 * fly), V(.012, .036, .024), col * .82, n=6, m=8)
        tube(b, np.stack([c + Mb @ V(sd * .014, 0, -.025), p + M @ V(sd * .015, .004, .002)]), .0045, srgb('#E08A33'), m=5)


# ---------------------------------------------------------------- 看书
@act('read_book')
def read_book(c):
    """坐在一摞书上看入了迷: 一行行扫 -> 看到要紧处一愣、越凑越近 -> 赶紧翻页 -> 满足地往后一靠"""
    b = c.buf; T = 4.4; u = c.t % T
    for i, (cl, w) in enumerate(((srgb('#4E6E8E'), .30), (srgb('#D9B25F'), .27), (srgb('#7C9A78'), .29))):
        z = .022 + i * .044; M = c.R((-8, 7, -3)[i]); rbox(b, c.W(0, -.02, z), M, V(w, .24, .040), cl, r=.008); rbox(b, c.W(0, -.02, z) + M[:, 1] * .006, M, V(w - .02, .244, .026), PAPER, r=.004)
    k = _keys(c.t, [(0, dict(bend=8, hp=10, gx=-.8, bz=.0, by=0, tilt=0, kick=0)), (.45, dict(gx=.8), 'l'), (.6, dict(gx=-.8)), (1.05, dict(gx=.7, bend=9, hp=11), 'l'),
                   (1.22, dict(bend=-13, hp=-3, gx=0, eo=1.35, bh=1.5, bz=.035, kick=1), 'o'), (1.42, dict(bend=-10, kick=.8)), (1.62, dict(kick=0, bend=-4), 'i'), (1.95, dict(bend=19, hp=6, bz=.075, by=.055, tilt=20, eo=1.3), 's'), (2.45, dict(bend=21, hp=8, gx=.6)), (2.72, dict(bend=4, hp=7, bz=-.01, by=.025, tilt=0, gx=-.6), 'o'),
                   (3.10, dict(bend=6, gx=-.6)), (3.35, dict(bend=12, hp=9, gx=.5, eo=1.2, bh=1)), (3.8, dict(bend=-4, hp=5, eo=_fc(c, 'eo'), bh=_fc(c, 'bh'), bz=.01, by=0, tilt=0, gx=0), 'eb'), (4.2, dict(bend=6, hp=9, gx=-.6))], loop=T)
    bz, by, tl, kc = k.pop('bz'), k.pop('by'), k.pop('tilt'), k.pop('kick'); pg = ramp(u, 2.68, 3.12)
    C = V(0, .315 + by, .425 + bz)     # 书脊中点
    a = 56 + tl; M = c.R() @ rx(90 - a)   # Y 朝外（封面），Z 是书的上沿
    th = 17; ph = lerp(th, 180 - th, pg); W, H = .180, .250
    ML = rx(90 - a)
    edge = lambda f, z: C + ML @ (V(math.cos(f * R2) * W, -math.sin(f * R2) * W, z))
    rh = ramp(u, 2.42, 2.68) * (1 - ramp(u, 3.12, 3.4))
    L = edge(180 - th, -.055) + V(-.012, .0, -.02); R0 = edge(th, -.055) + V(.012, 0, -.02); R1 = edge(ph, -.03) + V(.0, -.03, .035)
    _puppet(k, 'l', L); _puppet(k, 'r', lerp(R0, R1, rh))
    ft = osc(c.t, .9)
    f = _fig(c, crouch=.055, hipy=-.02, fly=.17, fry=.19, flx=-.10, frx=.10, flz=.085 * kc, flp=-22 * kc, frp=(-14 - 14 * ft) * (1 - kc) - 26 * kc, frz=.018 + .075 * kc, fla=12, fra=-14, lez=-.7, rez=-.7, gz=-.8, slump=.2, **k)
    CW = c.W(C)
    for sd in (-1, 1):
        Mh = M @ rz(-sd * th); o = Mh[:, 0] * sd
        rbox(b, CW + o * W * .5 + Mh[:, 1] * .010, Mh, V(W + .01, .014, H), c.col, r=.006)
        rbox(b, CW + o * W * .49 - Mh[:, 1] * .008, Mh, V(W - .008, .024, H - .016), PAPER, r=.006)
    if c.lod < 2:
        cyl(b, CW - M[:, 2] * H / 2 + M[:, 1] * .012, CW + M[:, 2] * H / 2 + M[:, 1] * .012, .014, c.col * .75, m=8)
        Mh = M @ rz(-th); ell(b, CW + Mh[:, 0] * W * .52 + Mh[:, 1] * .017 + Mh[:, 2] * .02, Mh, V(.036, .004, .036), WARM, n=6, m=14)
        if 0 < pg < 1:   # 正在翻的那一页，带弯
            s = np.linspace(0, 1, 7); an = (ph + 26 * math.sin(math.pi * pg) * (1 - s) - 8) * R2; dx = np.cumsum(np.cos(an)) / 7 * W; dy = -np.cumsum(np.sin(an)) / 7 * W
            z = np.array([-.5, .5])[:, None] * (H - .02); P = np.stack([np.tile(dx, (2, 1)), np.tile(dy, (2, 1)) - .018, np.repeat(z, 7, 1)], -1).reshape(-1, 3)
            b.add(P @ M.T + CW, grid_faces(2, 7, False), PAPER)


# ---------------------------------------------------------------- 写东西
@act('write_note')
def write_note(c):
    """趴桌上写两笔 -> 卡住，抬眼挠头 -> 想到了 -> 埋头狂写"""
    b = c.buf; T = 4.4; u = c.t % T; h = .33
    table(b, c.W(0, .37, 0), c.R(), .56, .32, h, srgb('#C39A6B'))
    pp = c.W(.045, .36, h + .004); Mp = c.R(12); rbox(b, pp, Mp, V(.20, .24, .007), PAPER, r=.003)
    fast = ramp(u, 3.0, 3.15) * (1 - ramp(u, 4.25, 4.4)); slow = ramp(u, 0, .15) * (1 - ramp(u, 1.05, 1.25)); w = fast + slow * .8
    ln = (u - 3.1) / 1.2 if u > 3 else u / 1.1 - 0.
    wx = lerp(-.05, .05, (ln * 2) % 1 if w > 0 else .5) * w; wj = osc(c.t, .11 if fast else .19, 0, .011) * w
    k = _keys(c.t, [(0, dict(bend=17, hp=11, hr=5, lx=-.16, ly=.31, lz=.40, gx=.25, gz=-.9, stop=0)), (1.05, dict(bend=18, hp=12, stop=0, gz=-.9)), (1.35, dict(bend=3, hp=-7, hr=-6, gx=.4, gz=.9, stop=1, lx=-.30, ly=.10, lz=.70), 's'),
                   (1.6, dict(lx=-.315, ly=.03, lz=.875, lsh=.035, hr=-11, hp=-6)), (2.65, dict(lx=-.315, ly=.03, lz=.875, lsh=.035, hr=-8, gx=-.6, hp=-8, bend=2)), (2.85, dict(eo=1.32, bh=1.4, gx=0, gz=.4, bend=-3, hp=-10, hr=0, lx=-.30, lz=.78, ly=.12), 'o'),
                   (3.12, dict(bend=24, hp=13, hr=5, eo=_fc(c, 'eo'), bh=_fc(c, 'bh'), lx=-.17, ly=.32, lz=.40, lsh=0, gz=-.9, gx=.2, stop=0), 's'), (4.1, dict(bend=23, hp=12))], loop=T)
    st = k.pop('stop'); sc = ramp(u, 1.55, 1.7) * (1 - ramp(u, 2.55, 2.75))
    k['lz'] += osc(c.t, .22, 0, .022) * sc; k['ly'] += osc(c.t, .22, .25, .014) * sc; k['hr'] += osc(c.t, .22, .1, 1.2) * sc
    tap = st * abs(math.sin(c.t * 9)) * .018 * (u < 2.6)
    f = _fig(c, crouch=.05 + .004 * wj / .011, rx=.105 + wx + wj * .3, ry=.285 + wj + .012 * (1 - w), rz=h + .064 + st * .05, rex=.9, rey=-.5, rez=-.2, side=2 + wj * 60, lex=-1, ley=-.2, **k)
    # 笔: 笔尖压在纸上，另一头从手里往右后上方翘出去
    hand = f.hR; tip = hand + c.M @ V(-.045, .045, 0); tip = V(tip[0], tip[1], (c.W(0, 0, h + .010 + st * .05 + tap))[2]); d = norm(hand + V(0, 0, .022) - tip)
    cyl(b, tip + d * .022, tip + d * .225, .0135, srgb('#F0B83C'), m=9); cyl(b, tip, tip + d * .03, .003, WOOD * 1.5, r2=.0135, m=9); cyl(b, tip + d * .218, tip + d * .245, .0145, srgb('#7FB7C9'), m=9)
    if c.lod < 2:
        for i in range(3):   # 纸上划的几道
            x = np.linspace(-.075, .075 if i < 2 else .02, 16); P = pp + (x[:, None] * Mp[:, 0]) + (.070 - i * .042 + .009 * np.sin(x * 105 + i * 2))[:, None] * Mp[:, 1] + V(0, 0, .0045); tube(b, P, .0036, srgb('#7C89A0'), m=5)
        for i, (x, y, z, r) in enumerate(((-.21, .43, h + .032, .036), (.24, .27, h + .026, .029), (.33, .40, .035, .036))):   # 揉掉的纸团
            for j in range(3): a = i * 2 + j * 2.1; ell(b, c.W(x, y, z) + V(math.cos(a), math.sin(a), math.sin(a * 2) * .5) * r * .28, c.R(a * 60) @ rx(a * 50), V(1, .8, .86) * r * .86, PAPER * (.97 - .04 * j), n=5, m=6)


# ---------------------------------------------------------------- 讲方案
@act('pitch_board')
def pitch_board(c):
    """指挥棒顺着往上走的线一路划过去 -> 啪啪点两下最高处 -> 转向大家一摊手"""
    b = c.buf; T = 3.8; u = c.t % T
    M = c.R(-10); C = c.W(-.265, -.215, .80); w, h = .47, .44; n = M[:, 1]
    rbox(b, C, M, V(w, .030, h), srgb('#8B95A3'), r=.012); rbox(b, C + n * .010, M, V(w - .035, .020, h - .035), WHITE, r=.006, rough=.3)
    for sd in (-1, 1): cyl(b, C + M[:, 0] * sd * w * .40 - M[:, 2] * h * .45 - n * .012, V(*(C + M[:, 0] * sd * w * .47 - n * .05)[:2], .0) + V(0, 0, c.pos[2]), .013, WOOD * .8, m=8)
    q = lambda x, z: C + M[:, 0] * x + M[:, 2] * z + n * .022
    pts = [(.185, -.13), (.115, -.05), (.07, -.09), (.0, .035), (-.05, .0), (-.165, .140)]   # 从观众看是左低右高
    tube(b, np.array([q(*p) for p in pts]), .0095, c.col * .9, m=7)
    if c.lod < 2:
        for i, hh in enumerate((.04, .07, .06, .13)): rbox(b, q(.150 - i * .085, -.185 + hh / 2) - n * .004, M, V(.040, .010, hh), lerp(c.col, V(1, 1, 1), .55), r=.004)
        ell(b, q(*pts[-1]), M, V(.024, .010, .024), srgb('#F2B23A'), n=6, m=12)
    s = _keys(c.t, [(0, dict(s=0.)), (.25, dict(s=0)), (1.15, dict(s=1.), 's'), (3.3, dict(s=1.)), (3.75, dict(s=0))], loop=T)['s']
    d = np.array([0, .2, .32, .55, .68, 1]); tx = np.interp(s, d, [p[0] for p in pts]); tz = np.interp(s, d, [p[1] for p in pts])
    tap = pulse(u - 1.2, 9, .22) + pulse(u - 1.45, 9, .22) if u > 1.2 else 0
    k = _keys(c.t, [(0, dict(hy=20, hp=4, hipx=-.02, side=-5, twist=13, bend=4, rx=.21, ry=.08, rz=.32, gx=-.7)), (1.15, dict(hy=22, hp=-8, side=-3, twist=13, crouch=-.012, gx=-.8)), (1.3, dict(crouch=.02)), (1.42, dict(crouch=-.01)), (1.55, dict(crouch=.02, hy=20, rx=.20, rz=.36, twist=11)),
                   (1.95, dict(hy=-6, hp=-4, gx=.1, twist=-6, side=6, hipx=.03, crouch=0, rx=.26, ry=.23, rz=.62, bh=_fc(c, 'bh') + .6), 'eb'), (2.3, dict(hp=6, rz=.56)), (2.6, dict(hp=-3, rz=.62, hy=-14)), (2.95, dict(hp=5, hy=8, rz=.57, bh=_fc(c, 'bh'))), (3.35, dict(rx=.21, ry=.10, rz=.36, twist=9, hy=18, hipx=0))], loop=T)
    hx = -.150 + tx * .45; hz = .59 + tz * .45; Pz = dict(x=.20, y=.02)
    k['twist'] += 0; k.update(lx=hx - .20, ly=.05 - .02, lz=hz)
    f = _fig(c, mo=(.10 + .32 * abs(math.sin(c.t * 6.5)) if u < 3.3 else .05), lex=-.6, ley=.1, lez=-1, rex=.9, rey=-.4, rez=-.9, flx=-.10, frx=.10, fra=-14, **Pz, **k)
    tip = q(tx, tz) + n * (.006 + .055 * tap); dd = norm(tip - f.hL)
    cyl(b, f.hL - dd * .055, tip - dd * .01, .0095, WOOD, r2=.006, m=8); ell(b, tip, M, V(1, 1, 1) * .0135, srgb('#F2B23A'), n=6, m=8)


# ---------------------------------------------------------------- 刷手机
@act('phone_scroll')
def phone_scroll(c):
    """一下一下往上划，头越埋越低，快贴上屏幕了一激灵抬起来，接着刷"""
    b = c.buf; T = 4.2; u = c.t % T; e0 = _fc(c, 'eo')
    k = _keys(c.t, [(0, dict(bend=10, hp=11, slump=.55, crouch=.0, pz=0, eo=e0, hr=3)), (2.75, dict(bend=17, hp=15, slump=.8, crouch=.015, pz=-.055, eo=min(e0, .6), hr=9), 's'), (3.0, dict(bend=19, hp=16)), (3.16, dict(bend=1, hp=-3, slump=.2, crouch=-.005, eo=max(e0, 1.25), hr=0, pz=.03), 'o'), (3.5, dict(bend=3, hp=2, eo=max(e0, 1.2))), (3.95, dict(bend=9, hp=10, slump=.5, eo=e0, pz=0))], loop=T)
    pz = k.pop('pz'); v = (c.t % .62) / .62                      # 划一下: 快上、停、绕回来
    sw = (ease_out(v / .3) if v < .3 else 1 - ease((v - .45) / .5)); lift = 0 if v < .3 else math.sin(math.pi * min((v - .3) / .65, 1))
    if 2.95 < u < 3.6: sw, lift = .6, .8
    C = V(-.015, .335, .445 + pz); Ml = rx(40); Mw = c.R() @ Ml
    L = C + Ml @ V(-.052, -.005, -.055) + V(0, -.02, -.012); R = C + Ml @ V(.045, -.075 - .02 * lift, -.045 + .055 * sw)
    f = _fig(c, lx=L[0], ly=L[1], lz=L[2], rx=R[0], ry=R[1], rz=R[2], lez=-.9, rez=-.6, gz=-1, gx=osc(c.t, 1.24, 0, .15), hipx=.022 * math.sin(c.t * 2 * math.pi / T), side=2.5 * math.sin(c.t * 2 * math.pi / T), flx=-.075, frx=.10, fry=.045, fra=-20, frp=-10 * max(0, osc(c.t, .62)), **k)
    P = c.W(C); phone(b, P, Mw, 1.6, srgb('#39404F'), 1.45)
    if c.lod < 2:
        ell(b, P + Mw @ V(-.030, .012, .075), Mw, V(.013, .005, .013), DARK * .5, n=5, m=9); d = norm(P + Mw @ V(.005, -.012, -.02 + .07 * sw) - f.hR)
        tube(b, np.stack([f.hR + d * .02, f.hR + d * .085]), np.array([.020, .016]), c.lk['skin'], m=7)


# ---------------------------------------------------------------- 找信号
@act('phone_signal')
def phone_signal(c):
    """看一眼没信号 -> 踮脚举高 -> 单腿歪出去，姿势最丢人的时候信号来了 -> 一收回来又没了"""
    b = c.buf; T = 4.4; u = c.t % T; e0 = _fc(c, 'eo')
    dn = dict(rx=.125, ry=.30, rz=.47, lx=-.24, ly=.04, lz=.29, bend=7, hp=13, hy=0, hr=0, side=0, hipx=0, crouch=0, z=0, flx=-.085, fly=0, flz=0, flp=0, frp=0, gx=.4, gz=-.8, twist=0, eo=e0, bh=_fc(c, 'bh'), ph=1., rsh=0)
    k = _keys(c.t, [(0, dn), (.45, dict(bend=10, hp=15, crouch=.03, slump=.35)), (.62, dict(rx=.36, ry=.22, rz=.62, ph=.6, slump=.1, hp=6)), (.95, dict(rx=.385, ry=.08, rz=.97, hr=-9, lx=-.30, ly=.02, lz=.34, bend=-6, hp=-12, hy=-20, crouch=-.03, flp=30, frp=30, flz=.035, frz=.035, gx=.8, gz=.9, rsh=.03, ph=0, slump=0, side=4), 'eb'),
                   (1.3, dict(rx=.36, rz=.97, side=-2)), (1.55, dict(crouch=.05, flp=0, frp=0, flz=0, frz=0, side=2, rx=.36, rz=.90, bend=2)),
                   (2.02, dict(side=27, hipx=.075, crouch=-.02, flx=-.33, flz=.17, flp=10, rx=.50, ry=.09, rz=.90, lx=-.36, ly=.02, lz=.70, hr=-14, hy=-14, hp=-8, eo=1.3, bh=1.3, frp=22, frz=.025, bend=0), 'eb'),
                   (3.15, dict(side=25, flx=-.34, flz=.19, rx=.49, rz=.92, lz=.66)), (3.32, dict(side=8, flx=-.12, flz=.02, hipx=.02, rx=.40, ry=.24, rz=.60, lx=-.30, lz=.42, ph=.6, hp=6, hr=0, eo=e0, bh=.2), 's'), (3.55, dict(dn, crouch=.05, slump=.5, hp=15, bend=12), 's'), (4.0, dict(crouch=.0, slump=.4))], loop=T)
    ph = k.pop('ph'); w = ramp(u, 1.95, 2.1) * (1 - ramp(u, 3.1, 3.3))
    k['side'] += w * osc(c.t, .42, 0, 2.4); k['flz'] += w * osc(c.t, .42, .2, .016); k['lz'] += w * osc(c.t, .42, .4, .05); k['hipx'] += w * osc(c.t, .42, .5, .008)
    if .85 < u < 1.5: k['rx'] += osc(c.t, .3, 0, .022)
    f = _fig(c, rex=.7, rey=-.3, rez=-.6, frx=.075, **k)
    look_ = norm(f.hc - f.hR); Mu = _fr(V(0, 0, 1) + .25 * c.M[:, 0], -c.M[:, 0]) @ rz(180); Md = c.R(-6) @ rx(34); M = Mu if ph < .5 else Md
    M = _fr(lerp(Mu[:, 2], Md[:, 2], ease(ph)), c.M[:, 0]); P = f.hR + M[:, 2] * .075 + c.M[:, 1] * lerp(.0, .02, ph) - M[:, 1] * 0
    phone(b, P, M, 1.3 if w > .5 else .7, srgb('#39404F'), 1.3)
    if w > .02 and c.lod < 2:   # 信号来了
        for i in range(3):
            g = ramp(((c.t * 1.9) % 1.25), i * .25, i * .25 + .12) * w
            if g > .05: Mx = np.stack([M[:, 0], M[:, 2], -M[:, 1]], 1); torus(b, P + M[:, 2] * .085, Mx, .045 + i * .038, .0095 * g, srgb('#8FF0B4'), n=9, m=6, a0=48, a1=132, emit=1.2)


# ---------------------------------------------------------------- 自拍
@act('selfie')
def selfie(c):
    """举着自拍杆连换三个姿势: 比耶眨眼、托脸、抬腿耍帅，每个都闪一下"""
    b = c.buf; T = 4.2; u = c.t % T; e0 = _fc(c, 'eo')
    k = _keys(c.t, [(0, dict(lx=-.26, ly=.12, lz=.42, hr=0, hp=-4, hy=-16, side=0, hipx=0, crouch=.04, fry=0, flz=0, fly=0, flp=0, bend=4, eol=0, z=0, twist=0, eo=e0, mc=.5)),
                   (.38, dict(lx=-.335, ly=.17, lz=.80, hr=13, hp=-7, side=7, hipx=.04, crouch=-.005, eol=-1.3, arc=1, mc=1.2, mo=.45, bend=-2), 'eb'), (1.05, dict(hr=12, lz=.81, side=8)),
                   (1.25, dict(crouch=.05, eol=0, hr=0, mo=0, bend=6, side=0, lx=-.24, lz=.55, ly=.22)), (1.62, dict(lx=-.135, ly=.235, lz=.565, hr=-13, hp=2, hy=-10, side=-6, hipx=-.035, crouch=.01, mw=.55, mc=.5, bh=1.2, eo=1.2, bend=6), 'eb'), (2.35, dict(hr=-14, crouch=.012)),
                   (2.6, dict(crouch=.085, hr=0, bend=12, lx=-.26, ly=.05, lz=.36, mw=1, side=0, hipx=0, eo=1, flz=0, fly=0, flp=0)), (3.02, dict(z=.05, lx=-.35, ly=.02, lz=.93, crouch=-.02, hipx=.04, side=10, fly=-.14, flz=.15, flp=62, hr=9, hp=-10, hy=-18, eo=0, arc=1, mc=1.2, mo=.8, mw=1.1, bend=-6), 'eb'), (3.24, dict(z=0), 'i'),
                   (3.7, dict(side=11, lz=.95, flz=.16)), (4.0, dict(flz=0, fly=0, flp=0, crouch=.03, eo=1, mo=.1, side=2, hipx=0))], loop=T)
    f = _fig(c, rx=.315, ry=.135, rz=.58 + .012 * math.sin(c.t * 5), rex=.8, rey=-.5, rez=-.7, frx=.08, blink_=False, **k)
    P = c.W(.465, .17, 1.05 + k['z']) + c.M @ V(.01 * math.sin(c.t * 3.1), 0, .012 * math.sin(c.t * 5 + 1)); d = norm(P - f.hR)
    cyl(b, f.hR - d * .075, P - d * .07, .0095, METAL, m=8); cyl(b, f.hR - d * .08, f.hR + d * .055, .0165, DARK, m=9)
    y = norm(norm(P - f.hc) + c.M[:, 1] * 1.1); M = np.stack([norm(np.cross(y, V(0, 0, 1))), y, np.cross(norm(np.cross(y, V(0, 0, 1))), y)], 1); phone(b, P, M, 1.2, srgb('#39404F'), 1.35)
    fl = max(pulse(u - a, 99, .20) if u > a else 0 for a in (.62, 1.92, 3.36))
    if fl > .03: ell(b, P - M[:, 1] * .02 + M[:, 2] * .055, M, V(1, 1, 1) * .042 * fl, V(1, .97, .9), n=7, m=10, emit=9 * fl)
    if c.lod < 2:
        ell(b, P + M @ V(-.028, .011, .070), M, V(.013, .005, .013), DARK * .5, n=5, m=8); g = max(ramp(u, .15, .35) * (1 - ramp(u, 1.05, 1.25)), 0)
        if g > .05:   # 比耶
            for sd in (-1, 1): dv = norm(V(0, 0, 1) + c.M[:, 0] * (sd * .30 - .10)); tube(b, np.stack([f.hL + dv * .03, f.hL + dv * (.05 + .075 * g)]), np.array([.021, .018]), c.lk['skin'], m=7)


# ---------------------------------------------------------------- 颠勺
@act('cook_pan')
def cook_pan(c):
    """颠一下、颠一下、第三下使大劲抛老高，仰头盯着，蹲身稳稳接住"""
    b = c.buf; T = 3.9; u = c.t % T; h = .27
    TS = ((.42, .46, .15), (1.32, .46, .17), (2.38, .80, .52))      # 出锅时刻、飞多久、多高
    S = c.W(.03, .385, 0); rbox(b, S + V(0, 0, h / 2), c.R(), V(.46, .27, h), srgb('#DDE3E6'), r=.02, rough=.35); rbox(b, S + V(0, 0, h + .006), c.R(), V(.44, .25, .014), DARK, r=.006, rough=.3)
    if c.lod < 2:
        for x in (-.13, -.04, .05): cyl(b, S + c.M @ V(x, .134, h * .80), S + c.M @ V(x, .150, h * .80), .021, DARK, m=10)
        rbox(b, S + c.M @ V(0, .134, h * .38), c.R(), V(.34, .012, .10), DARK * 1.6, r=.006, rough=.2)
    ks = [(0, dict(py=0, pz=0, tl=0, crouch=.03, bend=9, hp=7, gz=-.7))]
    for a, d, H in TS:
        g = 1 + H * 1.1; ks += [(a - .24, dict(py=.035 * g, pz=-.0, tl=10 * g, crouch=.035 + .05 * (g - 1), bend=11 + 6 * (g - 1), hp=8, gz=-.7)), (a, dict(py=-.045 * g, pz=.075 * g, tl=-20 * g, crouch=-.012, bend=2 - 5 * (g - 1), hp=lerp(3, -13, min(H * 2, 1)), gz=0), 'i'),
               (a + d * .5, dict(py=-.02, pz=.06, tl=-4, hp=lerp(0, -20, min(H * 2, 1)), gz=lerp(0, 1, min(H * 2, 1)))), (a + d, dict(py=0, pz=.045, tl=0, crouch=.01, hp=5, gz=-.4), 's'), (a + d + .11, dict(pz=.0, crouch=.035 + .07 * (g - 1), bend=10 + 6 * (g - 1), hp=8, gz=-.7), 'o')]
    ks[-1][1]['z'] = 0; ks += [(3.65, dict(crouch=.02, bend=5, hp=2, gz=-.3))]
    k = _keys(c.t, ks, loop=T); py, pz, tl = k.pop('py'), k.pop('pz'), k.pop('tl')
    big = ramp(u, 2.3, 2.45) * (1 - ramp(u, 3.2, 3.6)); C = V(.085, .385 + py, h + .055 + pz)   # 锅底中心
    if big > 0: k.update(eo=lerp(_fc(c, 'eo'), 1.3, big), mo=max(_fc(c, 'mo'), .55 * big))
    G = C + V(.155, -.17, .075 + .0011 * -tl)
    lz = .56 + .05 * math.sin(c.t * 2 * math.pi / T * 3)
    f = _fig(c, rx=G[0], ry=G[1], rz=G[2], rex=.9, rey=-.7, rez=.1, lx=-.31, ly=.02, lz=lz - .13 + .20 * big, lex=-.8, ley=-.6, lez=-.3 - .5 * big, y=-.02, hipx=-.01, twist=-6, **k)
    Mp = c.R() @ rx(tl * .7); CW = c.W(C); Q = Mp[:, 2]
    lathe(b, CW, Mp, [(0, 0), (0, .06), (.018, .105), (.058, .152), (.066, .150), (.056, .140), (.022, .095), (.010, .05), (.010, 0)], srgb('#3A3F4B'), m=22, rough=.35)
    rim = CW + Q * .055 + norm(f.hR - CW - Q * .055) * .145; d = norm(f.hR - rim); cyl(b, rim - d * .01, f.hR + d * .075, .0165, WOOD * .8, m=9)
    # 灶火
    for i in range(5 if c.lod < 2 else 2):
        a = i * 1.257 + .4; fl = 1 + .4 * math.sin(c.t * 17 + i * 2.1) + .7 * big * (i % 2); ell(b, c.W(.085 + .085 * math.cos(a), .385 + .075 * math.sin(a), h + .028), np.eye(3), V(.015, .015, .024 * fl), srgb('#FF9A3C') if i % 2 else srgb('#FFC75A'), n=6, m=7, emit=5)
    # 菜: 在锅里抖，出锅后各飞各的弧线
    cols = [srgb(x) for x in ('#6FAE4E', '#F29A3A', '#F4D35E', '#8CC665', '#F2E6CF', '#5E9B49', '#F0A65A', '#F4D35E')]
    for i in range(8 if c.lod < 2 else 4):
        a = i * 2.4; r = .028 + .055 * ((i * .37) % 1); base = V(r * math.cos(a), r * math.sin(a), .030 + .010 * (i % 2)); o = CW + Mp @ base; sp = 1.
        for a0, dd, H in TS:
            v = (u - a0 - .012 * i * (1 + H)) / (dd - .02 * i * .3)
            if 0 < v < 1: q0 = c.W(C + base); q0[2] = CW[2] + base[2]; o = q0 + V(0, 0, 4 * H * (.80 + .22 * ((i * .61) % 1)) * v * (1 - v)) + c.M @ V((.05 * math.cos(a) + .03) * (H * 2.2), .07 * math.sin(a) * H + .03, 0) * math.sin(math.pi * v); sp = v * 720
        Mi = rz(a * 60) @ rx(sp + a * 30)
        if i % 3 == 1: rbox(b, o, Mi, V(.050, .042, .028), cols[i], r=.011)
        else: ell(b, o, Mi, V(.033, .024, .016), cols[i], n=6, m=8)
    # 左手的铲子
    dv = norm(c.M @ V(-.55 + .2 * big, -.10, .75)); cyl(b, f.hL - dv * .06, f.hL + dv * .17, .010, WOOD, m=8); rbox(b, f.hL + dv * .205, _fr(dv, c.M[:, 0]), V(.070, .010, .085), METAL, r=.005, rough=.35)


# ---------------------------------------------------------------- 上秤
@act('scale_weigh')
def scale_weigh(c):
    """低头一看，吓一跳 -> 吸肚子、踮脚、抬胳膊，想把自己变轻 -> 睁一只眼偷看 -> 泄气，肚子弹回来"""
    b = c.buf; T = 4.4; u = c.t % T; e0 = _fc(c, 'eo')
    H = .06; rbox(b, c.W(0, .045, H / 2), c.R(), V(.50, .44, H), srgb('#A9C7CF'), r=.025, rough=.35); rbox(b, c.W(0, -.055, H + .002), c.R(), V(.42, .20, .008), srgb('#6F8A94'), r=.004)
    k = _keys(c.t, [(0, dict(bend=17, hp=17, gz=-1, crouch=.01, bel=1., lx=-.24, ly=-.02, lz=.30, rx=.24, ry=-.02, rz=.30, z=0, eo=e0, eol=0, nd=.62, flz=0, flp=0, frz=0, frp=0, slump=.1, side=0, bh=_fc(c, 'bh'), hipx=0, arc=1)), (.55, dict(bend=21, hp=19, nd=.70)),
                   (.78, dict(z=.055, bend=-7, hp=-3, eo=1.35, bh=1.7, mo=.7, mw=.6, mc=0, lx=-.36, ly=.08, lz=.56, rx=.36, ry=.08, rz=.56, nd=.35, gz=-.6), 'o'), (.95, dict(z=0, crouch=.03, nd=.78), 'i'), (1.25, dict(crouch=.02, bend=6, hp=12, gz=-1, mo=.5)),
                   (1.65, dict(bel=.80, bend=-9, hp=-9, slump=-1, eo=0, arc=.7, mo=0, mc=-.6, mw=.45, bh=-.6, lx=-.40, ly=.0, lz=.74, rx=.40, ry=.0, rz=.74, crouch=-.045, flp=34, frp=34, frz=.04, flz=.04, nd=.42, blush=1), 's'),
                   (2.15, dict(flz=.13, flp=20, hipx=.05, side=5, nd=.30)), (2.75, dict(flz=.14, eo=0, eol=0)), (2.95, dict(eol=1.0, gz=-1, gx=-.2, hp=3, bend=-2, hr=6)), (3.3, dict(eol=1.0, nd=.34, bel=.81)),
                   (3.62, dict(bel=1.12, crouch=.05, bend=14, slump=.9, eol=0, eo=.62, hp=17, hr=0, hipx=0, side=0, lx=-.21, ly=.05, lz=.26, rx=.21, ry=.05, rz=.26, flz=0, frz=0, flp=0, frp=0, bh=.2, ba=20, mc=-.8, mw=.7, nd=.86, blush=_fc(c, 'blush'), mo=0), 'o'), (3.85, dict(bel=1.0, nd=.66)), (4.15, dict(eo=.62, slump=.7, ba=16, nd=.62, bend=15))], loop=T)
    bl, nd = k.pop('bel'), k.pop('nd'); w = ramp(u, 1.7, 1.9) * (1 - ramp(u, 3.3, 3.45)); k['side'] += w * osc(c.t, .5, 0, 2.5); k['lz'] += w * osc(c.t, .24, 0, .022); k['rz'] += w * osc(c.t, .24, .5, .022); k['z'] += H
    d = dict(c.dims or {}); d['body'] = d.get('body', D['body']) * bl; c.dims = d
    _fig(c, y=-.065, flx=-.095, frx=.095, blink_=w < .1, **k)
    Rd = .098; Mz = c.R() @ rx(34); Pd = c.W(0, .165, H + .035); cyl(b, Pd - Mz[:, 2] * .055, Pd + Mz[:, 2] * .010, Rd, srgb('#8FB3BD'), m=24, rough=.35); cyl(b, Pd, Pd + Mz[:, 2] * .016, Rd * .92, WHITE, m=24, rough=.3); torus(b, Pd + Mz[:, 2] * .012, Mz, Rd * .97, .011, srgb('#6F8A94'), n=24, m=6)
    a = lerp(-20, 200, nd + .012 * math.sin(c.t * 21) * (1 if u < 1.4 or u > 3.4 else .3)) * R2; dn = Mz[:, 0] * math.cos(a) + Mz[:, 1] * math.sin(a); tube(b, np.stack([Pd + Mz[:, 2] * .023 - dn * .020, Pd + Mz[:, 2] * .023 + dn * .070]), np.array([.0095, .0045]), srgb('#E58A2E'), m=6)
    if c.lod < 2:
        for i in range(7): g = lerp(-20, 200, i / 6) * R2; ell(b, Pd + Mz[:, 2] * .017 + (Mz[:, 0] * math.cos(g) + Mz[:, 1] * math.sin(g)) * .074, Mz, V(.007, .007, .002), DARK, n=4, m=6)


# ---------------------------------------------------------------- 换灯泡
@act('bulb_change')
def bulb_change(c):
    """踩着凳子踮脚拧灯泡，凳子直晃 -> 闪两下亮了，晃得眯眼笑 -> 又灭了"""
    b = c.buf; T = 4.2; u = c.t % T; h = .17
    on = 0.
    for a, z in ((1.95, 2.02), (2.16, 2.20), (2.34, 3.72), (3.80, 3.88)): on = max(on, ramp(u, a, a + .03) * (1 - ramp(u, z, z + .04)))
    ok = ramp(u, 2.3, 2.5) * (1 - ramp(u, 3.7, 3.95)); tw = ramp(u, .15, .35) * (1 - ramp(u, 1.9, 2.05)); step = c.t / .42; tq = math.sin(2 * math.pi * step)
    wob = osc(c.t, .62, 0, 1.) * (.4 + .6 * tw)
    Mst = c.R() @ ry(wob * 1.6); stool(b, c.W(0, 0, 0), Mst, .145, h, srgb('#C8925A'))
    # 落地灯: 杆从右后方绕到头顶斜前
    B = V(.345, .05, 1.265)
    pth = [V(.44, -.20, .02), V(.44, -.20, .70), V(.44, -.19, 1.20), V(.44, -.15, 1.43), V(.40, -.05, 1.50), V(.345, .05, 1.44)]
    s = np.linspace(0, 5, 26); P = np.array([[np.interp(x, range(6), [p[i] for p in pth]) for i in range(3)] for x in s]); P[1:-1] = (P[:-2] + P[1:-1] * 2 + P[2:]) / 4; P[1:-1] = (P[:-2] + P[1:-1] * 2 + P[2:]) / 4
    tube(b, np.array([c.W(p) for p in P]), .0125, DARK * 1.6, m=8, rough=.35); cyl(b, c.W(.44, -.20, 0), c.W(.44, -.20, .028), .10, DARK * 1.6, m=18, rough=.35)
    lathe(b, c.W(B) + V(0, 0, .06), c.R(), [(.135, 0), (.135, .035), (.115, .055), (.015, .118), (.012, .112), (.105, .045), (.105, 0)], np.array([c.col] * 4 + [lerp(c.col, V(1, .93, .75), .6)] * 3), m=20, rough=.4)
    bc = c.W(B) + V(0, 0, .035); cyl(b, bc + V(0, 0, .040), bc + V(0, 0, .105), .021, METAL, m=10); ell(b, bc, np.eye(3), V(.045, .045, .050), lerp(srgb('#F4EEDC'), srgb('#FFE0A0'), on), n=9, m=14, rough=.12, emit=.12 + 7 * on)
    k = _keys(c.t, [(0, dict(hy=-22, hp=-12, gx=.7, gz=1, side=3, bend=-3, lx=-.31, ly=.05, lz=.50, crouch=-.030, eo=_fc(c, 'eo'), hr=-6, flz=.035, flp=28)), (.9, dict(side=6, lz=.62, flz=.075, flp=34, hr=-9)), (1.6, dict(side=2, lz=.52, flz=.035, flp=28)),
                   (1.98, dict(eo=1.3, bh=1.2)), (2.1, dict(eo=1)), (2.36, dict(eo=1.3)), (2.74, dict(eo=0, arc=1, mc=1.1, mo=.55, hp=-4, hy=-8, side=-3, lx=-.38, lz=.78, ly=.08, crouch=-.02), 'eb'), (3.1, dict(lz=.86, side=-5)), (3.6, dict(lz=.82, side=-3, mo=.4)),
                   (3.9, dict(eo=1.25, mo=.05, mc=-.2, bh=1.0, hy=-20, hp=-11, lz=.60, side=2), 'o'), (4.1, dict(lz=.52, bh=_fc(c, 'bh'), mc=_fc(c, 'mc')))], loop=T)
    R = lerp(V(.342 + .012 * tq * tw, .045, B[2] - .048 + .006 * tq * tw), V(.375, .12, .97), ok); z0 = h; bx = -.012 * wob
    AR = np.array([c.W(p) for p in bez(V(.12 + bx, -.005, z0 + .575 - .02 * ok), lerp(V(.33, .0, z0 + .60), V(.27, .02, z0 + .50), ok), lerp(V(.375, .02, z0 + .84), V(.36, .10, z0 + .60), ok), R, 13)])    # 胳膊从外侧绕过大头
    k['side'] += wob * 1.4; k['hipx'] = bx; k['side'] -= 2 * (1 - ok)
    f = _fig(c, armR=AR, z=z0, hx=-.018 * (1 - ok), frz=.035, frp=28 + 3 * wob, flx=-.062, frx=.062, fly=-.01, fry=-.01, fla=2, fra=-2, **k)
    if c.lod < 2 and on > .5:
        for i in range(6): a = i * math.pi / 5; dv = c.M[:, 0] * math.cos(a) - V(0, 0, 1) * math.sin(a) * .9; q = .085 + .012 * math.sin(c.t * 9 + i); tube(b, np.stack([bc + dv * q, bc + dv * (q + .035)]), .0055, srgb('#FFD37A'), m=6, emit=3) if i not in (3,) else None


# ---------------------------------------------------------------- 敲钉子
@act('hammer')
def hammer(c):
    """咚、咚，第三下砸手上了 -> 蹦起来甩手、呼呼吹 -> 不服，把钉子扶正接着来"""
    b = c.buf; T = 4.4; u = c.t % T; h = .27; e0 = _fc(c, 'eo')
    cyl(b, c.W(.0, .36, 0), c.W(.0, .36, h - .03), .135, WOOD * .85, r2=.125, m=18); rbox(b, c.W(0, .36, h - .013), c.R(6), V(.36, .15, .034), srgb('#D9AE78'), r=.008)
    N = V(.02, .36, h); nh = _keys(c.t, [(0, dict(n=.105)), (.60, dict(n=.105)), (.62, dict(n=.074)), (1.33, dict(n=.074)), (1.35, dict(n=.045)), (3.75, dict(n=.045)), (4.1, dict(n=.105))], loop=T)['n']
    n0 = c.W(N); cyl(b, n0 - V(0, 0, .01), n0 + V(0, 0, nh), .0105, METAL * 1.1, m=8, rough=.3); cyl(b, n0 + V(0, 0, nh - .006), n0 + V(0, 0, nh + .004), .027, METAL * 1.1, m=10, rough=.3)
    up = dict(rx=.345, ry=.05, rz=.80, ax=.25, ay=-.45, az=.85, sx=-.4, sy=.8, sz=.2, bend=-5, hp=4, crouch=-.01, k=0, twist=-10, rsh=.03)
    hit = dict(rx=.205, ry=.27, rz=.435, ax=-.8, ay=.4, az=-.1, sx=0, sy=0, sz=-1, bend=17, hp=10, crouch=.035, k=1, twist=8, rsh=0)
    rec = dict(rx=.25, ry=.26, rz=.49, ax=-.7, ay=.55, az=.12, sx=0, sy=0, sz=-1, k=0, bend=13)
    mid = dict(rx=.325, ry=.20, rz=.60, ax=-.02, ay=.70, az=.70, sx=-.1, sy=.7, sz=-.7, k=0)     # 锤头从身侧绕，不扫脸
    hold = dict(lx=-.075, ly=.325, lz=h + .058)
    k = _keys(c.t, [(0, dict(hold, **rec, gz=-.8, eo=e0, mo=0, z=0, hy=0, hr=0, flz=0, flx=-.085, ba=_fc(c, 'ba'), side=0)), (.20, mid, 'i'), (.42, up, 'o'), (.53, mid, 'i'), (.60, hit, 'l'), (.70, rec, 'o'), (.92, mid, 'i'), (1.15, up, 'o'), (1.26, mid, 'i'), (1.33, hit, 'l'), (1.43, rec, 'o'), (1.62, mid, 'i'), (1.87, dict(up, rz=.86, bend=-9), 'o'), (1.98, mid, 'i'),
                   (2.05, dict(hit, k=2), 'l'), (2.10, dict(z=0, eo=1.35, bh=1.6, mo=.3, mw=.5, bend=15, lx=-.075, ly=.325, lz=h + .058), 'o'), (2.36, dict(z=.09, bend=-8, hp=-10, lx=-.33, ly=.16, lz=.74, eo=0, arc=.8, mo=.9, mc=-.7, mw=1.1, ba=-20, bh=-.6, rx=.27, ry=.05, rz=.33, ax=.2, ay=.5, az=-.8, sx=0, sy=1, sz=.2, k=0, twist=0, crouch=0, flz=.07, side=-4, rsh=0), 'o'),
                   (2.52, dict(z=0, crouch=.04, flz=0), 'i'), (2.62, dict(z=.03, crouch=0, side=5), 'o'), (2.75, dict(z=0, crouch=.03), 'i'), (3.0, dict(bend=9, hp=8, hy=12, lx=-.145, ly=.285, lz=.625, mo=.24, mw=.35, mc=0, eo=.8, ba=16, bh=.2, side=-3, gz=-.8, gx=-.6)), (3.50, dict(mo=.26, bend=10, lx=-.145, ly=.285, lz=.625)),
                   (3.75, dict(mo=0, mw=_fc(c, 'mw'), mc=_fc(c, 'mc'), ba=-14, bh=-.3, eo=e0, hy=0, gx=0, side=0, **{**mid, **hold, 'rz': .52, 'az': .25})), (4.1, dict(lz=h + .085, bend=13, hp=10))], loop=T)
    a = V(k.pop('ax'), k.pop('ay'), k.pop('az')); s = V(k.pop('sx'), k.pop('sy'), k.pop('sz')); kk = k.pop('k')
    if 2.2 < u < 2.95: g = 1 - ramp(u, 2.7, 2.95); k['lx'] += osc(c.t, .13, 0, .035) * g; k['lz'] += osc(c.t, .13, .25, .02) * g
    if u > 3.7: g = ramp(u, 3.75, 3.9) * (1 - ramp(u, 4.25, 4.4)); k['rz'] += osc(c.t, .3, 0, .022) * g; k['hr'] += osc(c.t, .6, 0, 3) * g     # 比划一下瞄准
    f = _fig(c, rex=.9, rey=-.5, rez=-.2, lex=-.9, ley=-.3, lez=-.4, **k)
    a = c.M @ norm(a); tgt = (f.hL + V(0, 0, .055) if u > 1.7 and u < 2.3 else n0 + V(0, 0, nh + .004)) + V(0, 0, .040); hc = f.hR + a * .235; hc = lerp(hc, tgt, min(kk, 1.)); a = norm(hc - f.hR)
    s = c.M @ s; s = norm(s - a * np.dot(s, a)); cyl(b, f.hR - a * .055, hc + a * .012, .0135, WOOD, m=9); cyl(b, hc - s * .052, hc + s * .040, .030, METAL * .75, m=12, rough=.3); cyl(b, hc + s * .018, hc + s * .040, .034, METAL * .75, m=12, rough=.3)
    if c.lod < 2:
        for t0, q in ((.60, n0 + V(0, 0, nh)), (1.33, n0 + V(0, 0, nh)), (2.05, None)):
            v = (u - t0) / (.22 if q is not None else 1.0)
            if 0 < v < 1:
                if q is None:   # 疼: 手边冒星星
                    for i in range(4): an = i * 1.6 + 1; star(b, f.hL + c.M @ V(math.cos(an) * (.08 + .10 * v), .02, math.sin(an) * (.08 + .10 * v) + .02), .026 * math.sin(math.pi * v)**.5 + .001, srgb('#FFC94D'), c.M)
                else:
                    for i in range(5): an = i * 1.257; dv = c.M @ V(math.cos(an), math.sin(an) * .6, .5); tube(b, np.stack([q + dv * (.03 + .05 * v), q + dv * (.045 + .075 * v)]), .005 * (1 - v) + .001, srgb('#FFD98A'), m=5, emit=1.5)
        if 3.0 < u < 3.6: puff(b, f.hL + V(0, 0, .02), c.t * 2, .5, n=2, h=.10, r=.016)


# ---------------------------------------------------------------- 刷墙
@act('paint_wall')
def paint_wall(c):
    """滚筒一道上、一道下、一道上，下到底蹲、上到顶踮脚 -> 退半步歪头看，满意。下一轮又换个颜色重刷"""
    b = c.buf; T = 4.4; u = c.t % T; par = int(c.t // T) % 2
    A = [lerp(c.col, V(1, 1, 1), .62), c.col * .92]; old, new = A[par], A[1 - par]
    Mw = c.R(-23); C = V(-.265, -.125, 0); t3 = rz(-23) @ V(1, 0, 0); n3 = rz(-23) @ V(0, 1, 0); w, z0, z1 = .50, .10, 1.06
    CW = c.W(C); n = Mw[:, 1]; rbox(b, CW + V(0, 0, .56), Mw, V(w + .03, .040, 1.10), srgb('#CFC8BC'), r=.012); rbox(b, CW + V(0, 0, (z0 + z1) / 2) + n * .010, Mw, V(w, .028, z1 - z0), old, r=.006)
    cw = w / 3; TS = ((.05, .85, 1), (1.05, 1.75, -1), (1.95, 2.75, 1)); lo, hi = z0 + .055, z1 - .055
    for i, (a, d, g) in enumerate(TS):
        v = ease((u - a) / (d - a)); s = (i - 1) * cw * -1
        if v > .001:
            p, q = (lo - .055, lerp(lo, hi, v)) if g > 0 else (lerp(hi, lo, v), hi + .055)
            q = z1 if v > .999 else q; p = z0 if v > .999 else p
            rbox(b, CW + Mw[:, 0] * s + V(0, 0, (p + q) / 2) + n * .013, Mw, V(cw + .004, .028, max(q - p, .02)), new, r=.006, rough=.35)
    r = _keys(c.t, [(0, dict(z=lo, s=cw, o=0)), (.05, dict(z=lo)), (.85, dict(z=hi, s=cw)), (1.05, dict(s=0, z=hi)), (1.75, dict(z=lo, s=0)), (1.95, dict(s=-cw, z=lo)), (2.75, dict(z=hi, s=-cw, o=0)), (3.18, dict(o=1, z=.60)), (3.90, dict(o=1, z=.52, s=-cw)), (4.35, dict(o=0, z=lo, s=cw))], loop=T)
    g = ramp((r['z'] - lo) / (hi - lo), 0, 1); o = ease(r['o'])
    X = C + t3 * r['s'] + n3 * (.024 + .034); X[2] = r['z']; X = lerp(X, V(-.10, .28, .56), o)      # 滚筒中心
    H = X + n3 * .085 * (1 - o) + lerp(V(.035, 0, -.15 + .10 * (1 - g)), V(.03, -.03, -.17), o)       # 握把
    p = dict(x=.20 + .03 * o + .045 * max(r['s'] / cw, 0) * g * (1 - o), y=.03 + .02 * o, yaw=lerp(26, 8, o)); L = _loc(p, *H); w1 = 1 - o
    f = _fig(c, lx=L[0], ly=L[1], lz=L[2], lex=-.4, ley=-.5, lez=-.9, rx=.205, ry=.03, rz=.36, rex=1, rey=-.6, rez=.1, crouch=lerp(.075, -.03, g) * w1 + .005 * o, bend=lerp(15, -7, g) * w1 - 3 * o, hp=lerp(3, -13, g) * w1 + (-2 + 5 * pulse(u - 3.25, 9, .7)) * o, side=-5 * w1 + 6 * o, hy=3 * w1 + 16 * o, hr=13 * o, gx=-.5, gz=lerp(-.6, .8, g) * w1,
              flp=26 * g * w1, frp=26 * g * w1, flz=.03 * g * w1, frz=.03 * g * w1, fly=-.05, fry=.05, lsh=.03 * g * w1, twist=5 * w1, **p)
    ax = lerp(Mw[:, 0], c.M[:, 0], o); ax = norm(ax); XW = c.W(X); cyl(b, XW - ax * .078, XW + ax * .078, .036, new, m=14, rough=.35)
    e = XW + ax * .094; q = lerp(XW + ax * .094, f.hL, .45) + ax * .012; tube(b, np.stack([XW + ax * .07, e, e + (q - e) * .15, q, f.hL]), .0075, METAL, m=7); d = norm(f.hL - q); cyl(b, f.hL - d * .055, f.hL + d * .065, .0165, srgb('#E9B44C'), m=9)
    # 漆桶
    K = c.W(.16, .36, 0); cyl(b, K, K + V(0, 0, .135), .075, METAL, r2=.082, m=18, rough=.35); cyl(b, K + V(0, 0, .128), K + V(0, 0, .139), .070, new, m=16, rough=.2)
    if c.lod < 2:
        P, M = f._on(.145, .125); ell(b, P, M, V(.030, .005, .017), c.col, n=6, m=10); P, M = f._on(-.165, -.085); ell(b, P, M, V(.012, .004, .012), c.col, n=5, m=8)
        a = np.linspace(0, math.pi, 9); tube(b, K + V(0, 0, .13) + np.cos(a)[:, None] * .082 * c.M[:, 0] + np.sin(a)[:, None] * (c.M[:, 1] * .085 + V(0, 0, .015)), .0045, METAL, m=5)


# ---------------------------------------------------------------- 抱枕头
@act('pillow_hug')
def pillow_hug(c):
    """坐地上抱着枕头发愣，慢慢晃 -> 一把勒紧、脸埋进去 -> 露出眼睛，叹口气"""
    b = c.buf; T = 4.6; u = c.t % T; e0 = _fc(c, 'eo')
    k = _keys(c.t, [(0, dict(bend=9, hp=3, hr=5, sq=0, slump=.45, eo=e0, q=0, pz=0, gx=-.5, gz=.1)), (1.2, dict(bend=8, hp=1, hr=8, gx=-.6)), (1.75, dict(bend=3, hp=-4, slump=.2, q=-.25, hr=5)), (2.15, dict(bend=17, hp=16, hr=-3, slump=.8, eo=0, arc=-1, q=1, pz=.015, sq=.02), 's'), (2.95, dict(bend=18, hp=17, q=1.05, hr=-6, pz=.015)),
                   (3.45, dict(bend=8, hp=1, hr=-6, slump=.35, eo=e0 * .8, q=.1, pz=0, gx=.4, sq=0), 's'), (3.85, dict(bend=12, hp=6, slump=.7, eo=e0 * .7, q=0)), (4.4, dict(eo=e0, slump=.5, hr=2, gx=-.2))], loop=T)
    q, pz = k.pop('q'), k.pop('pz'); sw = math.sin(2 * math.pi * c.t / 2.3); br = math.sin(2 * math.pi * c.t / T * 2)
    th = .118 - .024 * q; C = V(.006 * sw, .262 - .016 * q, .275 + pz); fy = C[1] + th
    up = lambda s: np.array([c.W(p) for p in bez(V(s * .118, -.01, .335), V(s * (.30 + .006 * br), .07, .33 + .02 * q), V(s * (.285 - .02 * q), fy + .055, .27 + .015 * q), V(s * .035 - .006 * q * s, fy + .030, .272 + pz - .035 * q + s * .034), 13)])
    tw = osc(c.t, .75)
    # 手臂跟着身子歪
    f = _fig(c, crouch=.19, side=3.2 * sw, hipx=.008 * sw, armL=up(-1), armR=up(1), flx=-.115, frx=.115, fly=.31, fry=.315, flz=.078, frz=.078, flp=-66 + 6 * tw, frp=-66 - 6 * tw, fla=16 + 4 * tw, fra=-16 + 4 * tw, **k)
    M = c.R() @ ry(3 * sw) @ rx(6 + 5 * q); _pillow(b, c.W(C), M, .245 + .012 * q, .205, th, c.col * .80, c.col * .55, lerp(c.col, V(1, 1, 1), .45), n=19 if c.lod == 0 else 9)


# ---------------------------------------------------------------- 坐地上发呆
@act('sit_ground')
def sit_ground(c):
    """两手撑在身后，腿伸直，脚尖左右摆，头跟着慢慢歪；脚停下，长长叹一口气，肩膀塌了，再接着摆"""
    b = c.buf; T = 4.6; u = c.t % T; go = 1 - ramp(u, 2.7, 2.95) * (1 - ramp(u, 4.0, 4.4)); m = math.sin(2 * math.pi * c.t / (T / 4)); e0 = _fc(c, 'eo')
    k = _keys(c.t, [(0, dict(bend=-19, hp=-6, hr=-8, hy=8, gx=-.4, gz=.7, slump=.05, lsh=.03, rsh=.03)), (1.15, dict(hr=9, hy=-8, gx=.4)), (2.3, dict(hr=-7, hy=6, gx=-.3)), (2.75, dict(bend=-25, hp=-14, hr=0, hy=0, slump=-.4, lsh=.05, rsh=.05, gz=.9)), (3.3, dict(bend=-8, hp=14, slump=.95, lsh=0, rsh=0, gz=-.6, eo=e0 * .7), 's'), (3.95, dict(bend=-9, hp=15, eo=e0 * .7)), (4.45, dict(bend=-18, hp=-4, slump=.1, eo=e0))], loop=T)
    a = 19 * m * go; cr = .19 + .004 * abs(m) * go
    f = _fig(c, crouch=cr, side=1.6 * m * go, lx=-.235, ly=-.235, lz=.05, rx=.235, ry=-.235, rz=.05, lex=-.9, ley=-.5, lez=.3, rex=.9, rey=-.5, rez=.3, flx=-.095, frx=.095, fly=.315, fry=.315, flz=.078, frz=.078, flp=-68, frp=-68, fla=8 + a, fra=-8 + a, swayf=.25, **k)
    if c.lod < 2 and c.lk.get('hat') not in ('cone', 'pompom', 'nightcap', 'towel', 'straw'):   # 坐太久，头顶落了只小鸟，他没发觉
        v = (u - 1.0) % 2.3 / .34; hop = math.sin(math.pi * v) * .035 if v < 1 else 0.; pk = pulse(u + .3, 2.3, .3); Mb = c.R(40 - 80 * (ramp(u, 1.0, 1.34) - ramp(u, 3.3, 3.64)))
        _bird(b, f.hc + f.Mh[:, 2] * f.hrs[2] * (1.09 if c.lk.get('hat') else 1.0) + V(0, 0, hop - .004), Mb, pk, hop / .035)


# ---------------------------------------------------------------- 蹲着画圈
@act('squat_draw')
def squat_draw(c):
    """蹲成一团，拿根小棍在地上一圈一圈画 -> 停下来戳两下 -> 叹气，接着画"""
    b = c.buf; T = 4.8; u = c.t % T; e0 = _fc(c, 'eo')
    a = keys(c.t % T, [(0, dict(a=0.)), (3.05, dict(a=2.), 'l'), (3.9, dict(a=2.)), (4.8, dict(a=3.), 'i')])['a'] * 2 * math.pi + .6; pk = ramp(u, 3.05, 3.2) * (1 - ramp(u, 3.95, 4.1)); jab = pulse(u - 3.25, 9, .24) + pulse(u - 3.55, 9, .24) if u > 3.25 else 0
    O = V(.155, .415, 0); r = .078; tip = O + V(math.cos(a), math.sin(a) * .92, 0) * r * (1 - pk); tip[2] = .006 + .05 * pk * (1 - jab)
    ring = srgb('#7E7468'); torus(b, c.W(O) + V(0, 0, .003), c.R(), r, .013, ring, n=26, m=6, flat=.42)
    if c.lod < 2:
        torus(b, c.W(-.075, .47, .003), c.R(), .055, .011, ring, n=20, m=6, flat=.42); torus(b, c.W(-.075, .47, .003), c.R(), .026, .009, ring, n=14, m=6, flat=.42); torus(b, c.W(.345, .27, .003), c.R(), .047, .011, ring, n=18, m=6, flat=.42)
    k = _keys(c.t, [(0, dict(bend=20, hp=1, hr=8, slump=.7, eo=e0)), (1.5, dict(hr=11, bend=23, hp=3)), (3.0, dict(hr=7, bend=21)), (3.3, dict(hp=7, hr=2, bend=24)), (3.85, dict(hp=-3, bend=13, slump=.2, hr=-3, lsh=.03, rsh=.03)), (4.25, dict(hp=8, bend=25, slump=1., eo=e0 * .7, hr=6, lsh=0, rsh=0)), (4.7, dict(eo=e0, slump=.75))], loop=T)
    H = V(.175, .305, .205) + (tip - O) * V(.55, .55, .8)
    f = _fig(c, crouch=.155, hipy=-.075, hipx=.012 * math.cos(a) * (1 - pk), side=3 + 2 * math.cos(a) * (1 - pk), rx=H[0], ry=H[1], rz=H[2], rex=1, rey=-.3, rez=.2, lx=.02, ly=.235, lz=.20, lex=-1, ley=.2, lez=.1, flx=-.115, frx=.110, fly=.10, fry=.075, fla=20, fra=-20, gx=.4 + .25 * math.cos(a) * (1 - pk), gz=-1, **k)
    tw = c.W(tip); d = norm(f.hR - tw); L = np.linalg.norm(f.hR - tw) + .13; s = np.linspace(0, 1, 6)[:, None]; tube(b, tw + d * L * s + c.M[:, 0] * .005 * np.sin(s * 5), np.linspace(.009, .014, 6), srgb('#8A6240'), m=8)
    if c.lod < 2: q = tw + d * L; ell(b, q + d * .030 + c.M @ V(.020, 0, .006), _fr(d + .7 * c.M[:, 0], c.M[:, 1]), V(.020, .008, .042), srgb('#7FA35A'), n=6, m=8)


# ---------------------------------------------------------------- 拖地
@act('mop_floor')
def mop_floor(c):
    """弓步推出去、拉回来，来回两趟 -> 拄着拖把直起腰，抬胳膊擦汗"""
    b = c.buf; T = 3.8; u = c.t % T
    ks = [(0, dict(my=.33, mx=-.12, bend=8, hipy=-.03, crouch=.01, hp=5, fry=-.08, fly=.10, rx=.27, ry=.17, rz=.57, frp=0, rest=0, twist=6))]
    fw = dict(my=.53, bend=21, hipy=.055, crouch=.05, hp=1, rx=.305, ry=.26, rz=.47, frp=26, twist=16); bk = dict(my=.27, bend=5, hipy=-.05, crouch=.02, hp=6, rx=.27, ry=.15, rz=.58, frp=0, twist=-4)
    ks += [(.50, dict(fw, mx=-.17), 's'), (1.05, dict(bk, mx=-.05), 's'), (1.55, dict(fw, mx=.0), 's'), (2.05, dict(bk, mx=-.10, my=.30), 's'),
           (2.52, dict(rest=1, bend=-7, hp=-7, hipy=0, crouch=0, twist=0, fry=0, fly=.02, rx=.285, ry=.17, rz=.60, my=.33, mx=.06, eo=0, arc=-.6, mo=.35, mw=.6, hr=-8), 's'), (3.05, dict(rest=1, eo=0, hr=-10, bend=-5)), (3.45, dict(rest=0, eo=_fc(c, 'eo'), mo=0, mw=_fc(c, 'mw'), hr=0, bend=4, hp=4))]
    k = _keys(c.t, ks, loop=T); my, mx, rs = k.pop('my'), k.pop('mx'), k.pop('rest'); hd = V(mx, my, .0)
    G = V(k['rx'], k['ry'], k['rz']); Lp = G + (hd + V(0, 0, .05) - G) * .42; wipe = V(-.285, .135 + osc(c.t, .5, 0, .035), .885 + osc(c.t, .5, .1, .015)); w = rs; L = lerp(Lp, wipe, w) + V(-.20, .05, 0) * math.sin(math.pi * w)
    f = _fig(c, lx=L[0], ly=L[1], lz=L[2], lex=-1, ley=-.3, lez=lerp(-.4, .2, w), rex=.9, rey=-.6, rez=-.3, flx=-.095, frx=.095, swayf=.3 * math.cos(2 * math.pi * u / 1.05) * (1 - w), **k)
    F = c.W(hd); top = f.hR; d = norm(top - F - V(0, 0, .05)); cyl(b, F + V(0, 0, .05), top + d * .105, .0135, srgb('#5E9BB0'), m=9); ell(b, top + d * .11, np.eye(3), V(1, 1, 1) * .016, srgb('#5E9BB0'), n=5, m=8)
    vel = (_keys(c.t + .04, ks, loop=T)['my'] - _keys(c.t - .04, ks, loop=T)['my']) / .08; dg = max(min(-vel * .10, .075), -.075)
    rbox(b, F + V(0, 0, .052), c.R(), V(.15, .05, .030), srgb('#4C7F92'), r=.012); N = 11 if c.lod < 2 else 5
    for i in range(N):   # 拖把布条，拖在后面
        x = (i / (N - 1) - .5); j = (i % 2) * 2 - 1; p0 = F + c.M @ V(x * .13, j * .012, .045); p1 = F + c.M @ V(x * .20, j * .040 + dg * .5, .024); p2 = F + c.M @ V(x * .25 + .008 * math.sin(i * 2 + c.t * 6), j * .062 + dg, .013)
        tube(b, np.stack([p0, p1, p2]), np.array([.017, .018, .015]), WHITE * (.96 if i % 2 else .86), m=7, cap=2)
    # 拖过的地方亮一块；水桶
    ell(b, c.W(-.06, .40, .0), c.R(), V(.24, .19, .0045), srgb('#9DB4C6'), n=7, m=24, rough=.06)
    K = c.W(-.36, .10, 0); cyl(b, K, K + V(0, 0, .15), .075, c.col, r2=.092, m=18); cyl(b, K + V(0, 0, .138), K + V(0, 0, .154), .080, srgb('#A9CBD6'), m=16, rough=.1)
    if c.lod < 2:
        a = np.linspace(0, math.pi, 9); tube(b, K + V(0, 0, .148) + np.cos(a)[:, None] * .092 * c.M[:, 0] + np.sin(a)[:, None] * (c.M[:, 1] * .085 - V(0, 0, .03)), .005, METAL, m=5)
        if w > .5: drops(b, f.hc + c.M @ V(-.20, .10, .20), c.t, 2, spread=.12, up=.06, r=.012)
