"""15 个动作: 伞翻 雨里跑 踩水坑 撑伞等人 闻花 拍猫 放风筝 骑车 浇花 晾衣服 搬家 外卖 拖箱子 爬山 纸飞机"""
from act import *


# ================================================================ 这个文件自己用的底子
class _B: pass


def _bones(c, k):
    """不画人，先算出脊柱、头、肩在哪（人自己的局部坐标），好让道具和手先对上"""
    p = dict(POSE); p.update(c.face); p.update(k); q = {**D, **(c.dims or {})}; o = _B()
    n = (13, 9, 7)[c.lod]; t = np.linspace(0, 1, n); ds = q['spine'] / (n - 1); curl = 26 * max(p['slump'], 0) - 10 * max(-p['slump'], 0)
    C = [V(p['hipx'], p['hipy'], q['leg'] - p['crouch'])]; Ms = []
    for i, u in enumerate(t):
        a = smooth(u * 1.05); M = rx(p['hip']) @ rz(p['twist'] * a) @ ry(p['side'] * a) @ rx(p['bend'] * a + curl * u * u); Ms.append(M)
        if i < n - 1: C.append(C[-1] + M[:, 2] * ds)
    T = Ms[-1]; o.C, o.Ms, o.t = np.array(C), np.array(Ms), t
    o.Mh = rx(p['hip'] * .35) @ rz(p['twist'] * .9) @ ry(p['side'] * .45) @ rx(p['bend'] * .4 + curl * .75) @ rz(p['hy']) @ ry(p['hr']) @ rx(p['hp'])
    o.hr = np.array(q['head_r']); o.hc = C[-1] + T[:, 2] * q['neck'] + o.Mh[:, 2] * o.hr[2] * .86 + T[:, 1] * .012 + V(p['hx'], p['hyo'], p['hz'])
    i = int(round(.80 * (n - 1))); sh = 1 - .5 * max(p['slump'], 0)
    o.S = [C[i] + Ms[i] @ V(sd * q['body'] * .70, -.008, .012 * sh + p[s + 'sh'] - .03 * max(p['slump'], 0)) for sd, s in ((-1, 'l'), (1, 'r'))]
    o.arm, o.hand = q['arm'], q['hand']
    return o


def _reach(S, G, pole, L=.41, h=.062):
    """手心要落在 G，反推手腕目标"""
    G = np.asarray(G, float); H = G.copy()
    for _ in range(3):
        d = H - S; l = np.linalg.norm(d) + 1e-9; u = d / l
        if l >= L * .999: T = u
        else: p = norm(pole - u * np.dot(pole, u)); T = norm(d / 2 - p * math.sqrt(max(L * L / 4 - l * l / 4, 0)))
        H = G - T * h * .45
    return H


def _hold(c, k, L=None, R=None, bn=None, ground=False):
    """把左右手心放到指定点（人的局部坐标；ground=True 就是站位坐标，不跟着人移动）"""
    bn = bn or _bones(c, k)
    for g, s, S in ((L, 'l', bn.S[0]), (R, 'r', bn.S[1])):
        if g is None: continue
        if ground: g = _inv(k, g)
        d = -1 if s == 'l' else 1
        k[s + 'x'], k[s + 'y'], k[s + 'z'] = _reach(S, g, V(k.get(s + 'ex', d * .8), k.get(s + 'ey', -.6), k.get(s + 'ez', -.3)), bn.arm, bn.hand)
    return k


def _inv(k, g):  # 站位坐标 -> 人的局部坐标
    return rz(-k.get('yaw', 0)) @ (np.asarray(g, float) - V(k.get('x', 0), k.get('y', 0), k.get('z', 0)))


def _wf(c, k):   # 人的局部坐标 -> 世界
    b = c.pos + c.M @ V(k.get('x', 0), k.get('y', 0), k.get('z', 0)) * c.scale; M = c.M @ rz(k.get('yaw', 0)); return lambda v: b + M @ (np.asarray(v, float) * c.scale)


def _arc(W, S, H, out, n=11):
    """绕开大脑袋往上举的手臂: 先往外撑再收到 H"""
    S = np.asarray(S, float); H = np.asarray(H, float); o = V(out, 0, 0)
    return np.array([W(a) for a in bez(S, S + o * 1.1 + V(0, 0, .10), H + o * .75 - V(0, 0, .22), H, n)])


def _mood(c, w, **v):
    """平时用表里的表情，w 越大越换成这个瞬间的表情"""
    return {n: lerp(c.face.get(n, POSE[n]), a, min(max(w, 0), 1)) for n, a in v.items()}


def _keys(t, ks, loop, lead=.6, **own):
    """keys 的顺手版: 可以随手插拍不管先后；每个参数最多提前 lead 秒才动身，之前老实停在上一拍（不然会从很早就慢慢飘过去）。
    own 单独给某个参数定提前量。再给身子和头加一点一直在的呼吸"""
    ks = sorted(ks, key=lambda k: k[0]); add = []
    for n in {n for k in ks for n in k[1]}:
        tr = [(k[0], k[1][n]) for k in ks if n in k[1]]; ld = own.get(n, lead)
        for (a, va), (b, vb) in zip(tr, tr[1:] + [(tr[0][0] + loop, tr[0][1])]):
            if va != vb and b - a > ld * 1.15 and b - ld < loop: add.append((b - ld, {n: va}))
    o = keys(t, sorted(ks + add, key=lambda k: k[0]), loop)
    if 'bend' in o: o['bend'] += .8 * math.sin(t * 2.7)
    if 'hy' in o: o['hy'] += 1.6 * noise1(t * 1.3, 3)
    return o



def _armW(c, k, bn, W, sd, G, out=.13, L=None):
    """手心到 G 的手臂（世界坐标路径）。手举过肩就绕着大脑袋的外侧走"""
    s = 'l' if sd < 0 else 'r'; S = bn.S[0 if sd < 0 else 1]; H = _reach(S, G, V(k.get(s + 'ex', sd * .8), k.get(s + 'ey', -.6), k.get(s + 'ez', -.3)), bn.arm, bn.hand)
    p = ik(S, H, bn.arm, V(k.get(s + 'ex', sd * .8), k.get(s + 'ey', -.6), k.get(s + 'ez', -.3))); a = ramp(H[2], S[2] + .12, S[2] + .36)
    if a > 0: o = V(sd * out, 0, 0); p = lerp(p, bez(S, S + o * 1.1 + V(0, 0, .10), H + o * .75 - V(0, 0, .22), H, len(p)), a)
    return np.array([W(q) for q in p])


def _pop(k, *n): return [k.pop(a) for a in n]


def _umb(b, grip, up, col, col2, flip=0., R=.38, L=.80, spin=0., lod=0, low=.05, open_=1.):
    """能转、能翻的伞。grip 是下面那只手的位置"""
    up = norm(up); x = norm(np.cross(up, V(.1, 1, .05))); y = np.cross(up, x); s, k = math.sin(spin), math.cos(spin); x, y = x * k + y * s, y * k - x * s
    top = grip + up * L; tube(b, np.stack([grip - up * low, top + up * .045]), .010, METAL, m=7)
    a = np.linspace(0, math.pi * 1.1, 7); tube(b, grip - up * low + (np.cos(a)[:, None] - 1) * .032 * x - np.sin(a)[:, None] * .032 * up, .013, WOOD, m=7)
    nr = 9 if lod < 2 else 6; m = 32 if lod < 2 else 16; v = np.linspace(0, 1, nr); fl = min(max(flip, -.2), 1.25)
    r = R * np.sin(v * math.pi / 2 * .96) * (1 - .16 * max(fl, 0) * v) * open_; z = -(1 - np.cos(v * math.pi / 2)) * R * lerp(.58, -1.05, fl)
    ang = np.linspace(0, 2 * math.pi, m, endpoint=False); sc = 1 - (.09 + .10 * max(fl, 0)) * np.abs(np.sin(ang * 4)) * v[:, None]**2
    zz = z[:, None] + .035 * R / .38 * np.abs(np.sin(ang * 4)) * v[:, None]**2 * (1 - 2.2 * max(fl, 0))
    P = top + (r[:, None] * sc * np.cos(ang))[..., None] * x + (r[:, None] * sc * np.sin(ang))[..., None] * y + zz[..., None] * up
    kk = (np.arange(m) // (m // 8)) % 2; C = np.tile(np.where(kk[:, None] == 0, col, col2), (nr, 1)); b.add(P.reshape(-1, 3), grid_faces(nr, m), C, rough=.45)
    if lod < 2:   # 伞骨头上的小圆点
        for i in range(8): j = i * (m // 8); ell(b, P[-1, j], np.eye(3), V(.011, .011, .011), METAL, n=5, m=6)
    return top


def _pale(col, k=.55): return lerp(np.asarray(col), WHITE, k)


# ================================================================ 1 伞被风吹翻
@act('umbrella_flip')
def umbrella_flip(c):
    """顶着风走 -> 一阵大风，伞「嘭」地翻上去，人被拽得单脚蹦 -> 使劲往下一扽，翻回来 -> 若无其事"""
    b = c.buf; T = 3.4; u = c.t % T
    k = _keys(c.t, [
        (0, dict(ux=.06, uy=.06, px=.235, py=.22, pz=.50, fl=0, side=-1, bend=3, hipx=0, hp=0, hy=0, hr=0, crouch=.01, twist=-12, w=0, frx=.085, fry=0, frz=0, frp=0, flx=-.085, fla=6, sway=.2, z=0, w2=0)),
        (.50, dict(ux=-.02, px=.25, side=-5, bend=7, hp=4, crouch=.03, sway=.8, hipx=-.02)),
        (.88, dict(z=0, frz=0, frp=0, frx=.085, ux=-.05, px=.285, py=.24, pz=.46, side=-10, bend=8, crouch=.05, hp=2, sway=1.1, w=.15)),
        (1.06, dict(fl=1.1, ux=.30, uy=-.05, px=.385, py=.19, pz=.61, side=-6, bend=-5, hipx=.05, crouch=-.015, hp=-8, hy=-10, hr=-6, twist=-24, w=1, sway=1.5, frx=.16, frz=.09, frp=20, z=.03), 'b'),
        (1.40, dict(side=-16, hipx=-.05, px=.32, pz=.58, z=0, crouch=.05, bend=2, hp=-6, frx=.21, frz=.11, flx=-.10, fla=16, hr=2)),
        (1.75, dict(side=-9, hipx=.03, px=.39, pz=.60, crouch=0., frz=.04, z=.02)),
        (2.10, dict(side=-17, hipx=-.06, px=.30, pz=.57, crouch=.07, frx=.18, frz=0, frp=0, z=0, fl=1.0, w=1, ux=.32)),
        (2.34, dict(px=.22, py=.27, pz=.42, ux=.24, uy=.20, side=-7, bend=16, crouch=.11, hp=8, hy=0, hr=0, w2=1, twist=-12, hipx=0), 'i'),
        (2.46, dict(fl=0, w=.3), 'b'),
        (2.72, dict(ux=.05, uy=.05, px=.235, py=.22, pz=.53, bend=-4, side=2, crouch=-.01, hp=-3, frx=.085, w=0, w2=.4, flx=-.085, fla=6, sway=.3)),
        (3.05, dict(pz=.49, bend=4, crouch=.02, w2=0, side=-1, hp=2))], loop=T, fl=.16, w2=.22, w=.3, uy=.2, pz=.24, px=.24, hy=.3, hr=.3, twist=.3, bend=.35, py=.25, hp=.35)
    ux, uy, px, py, pz, fl, w, w2 = _pop(k, 'ux', 'uy', 'px', 'py', 'pz', 'fl', 'w', 'w2')
    e = ramp(u, 1.0, 1.12) * (1 - ramp(u, 2.15, 2.35)); g = .35 + .65 * e
    ux += osc(c.t, .21, 0, .07 * e + .012); px += osc(c.t, .29, .2, .016 * e); k['side'] += osc(c.t, .29, 0, 2.5 * e); k['sway'] += osc(c.t, .19, 0, .22 * g)
    k.update(_mood(c, w, eo=1.3, mo=.85, mc=-.25, mw=.8, bh=1.4, ba=14, gx=.5, gz=.8)); k.update({n: lerp(k.get(n, c.face.get(n, POSE[n])), v, w2) for n, v in dict(eo=0., arc=-.7, ba=-18, mc=-.5, mo=.25, teeth=1.5, bh=-.6).items()})
    G = V(px, py, pz); up = norm(V(ux, uy, 1)); k.update(lex=-.7, ley=.1, lez=-1, rex=.9, rey=-.1, rez=-.8)
    _hold(c, k, L=G, R=G + up * .115); f = c.fig(**k)
    _umb(b, f.W(G), f.Rg @ up, c.col, _pale(c.col), flip=fl, R=.37, L=.84 - .17 * min(max(fl, 0), 1), spin=.2 * e * math.sin(c.t * 9), lod=c.lod)
    if c.lod < 2 and e > 0:   # 风带过去的几点雪/叶
        for i in range(4):
            v = (c.t * 1.9 + i * .27) % 1; ell(b, c.W(-.55 + 1.15 * v, .1 * math.sin(i * 2.) + .1, .55 + .17 * i + .06 * math.sin(v * 9 + i)), c.R(), V(.050, .010, .010) * math.sin(math.pi * v) * e + 1e-4, WHITE, n=5, m=6)


# ================================================================ 2 把包顶在头上在雨里跑
@act('rain_run')
def rain_run(c):
    """包顶在头上猛跑，每一步踩出水花，隔一会儿被脖子里的雨激得一缩"""
    b = c.buf; ph = c.t * 2.35; T = 2.55; u = c.t % T; s2 = 2 * math.pi * ph
    k = walk(ph, cyc=.50, lift=.15, arm=0, bob=.05); q = math.exp(-((u - 1.3) / .16)**2)   # 冷得一缩
    hop = abs(math.sin(s2 + .5)); k.update(z=.012 + .045 * hop, bend=15 + 3 * math.sin(s2 * 2) + 5 * q, hip=7, hp=-9 + 3 * math.sin(s2 * 2 + 1) + 12 * q, hy=osc(c.t, T, .2, 9), slump=.25 + .5 * q, lsh=.045 + .02 * q, rsh=.045 + .02 * q, swayf=-.9, wind=.75 + osc(c.t, .3, 0, .12), hz=-.02 * q)
    k.update(_mood(c, .35 + .65 * q, eo=lerp(1.1, 0, q), arc=-.8, ba=10, mc=-.3, mo=.5, mw=1.1, teeth=1.2 * q))
    bn = _bones(c, k); W = _wf(c, k); Mb = bn.Mh @ rx(6) @ ry(4 * math.sin(s2 + .9)); lag = .012 * abs(math.sin(s2 + .1))
    bc = bn.hc + bn.Mh @ V(0, .02, bn.hr[2]) + V(0, 0, .045 + lag); w = .52
    HL = bc + Mb @ V(-w / 2 - .012, .05, -.035); HR = bc + Mb @ V(w / 2 + .012, .05, -.035)
    f = c.fig(armL=_arc(W, bn.S[0], HL - V(0, 0, .02), -.13), armR=_arc(W, bn.S[1], HR - V(0, 0, .02), .13), **k)
    M = f.Rg @ Mb; p = f.W(bc); col = c.col
    rbox(b, p, M, V(w, .30, .125), col, r=.050); rbox(b, p + M @ V(0, .135, -.012), M, V(w * .74, .050, .090), col * .78, r=.022)
    for sd in (-1, 1): rbox(b, p + M @ V(sd * .11, .163, -.022), M, V(.034, .014, .05), srgb('#E9C36A'), r=.006, rough=.3)
    a = np.linspace(0, 1, 9)[:, None]; tail = .05 * math.sin(s2 + .3)   # 甩在后面的包带
    tube(b, p + (1 - a) * (M @ V(-w * .42, -.12, 0)) + a * (M @ V(w * .42, -.12, 0)) - 4 * a * (1 - a) * (V(0, 0, .16) + f.Rg @ V(tail, .10, 0)), .013, col * .7, m=6, flat=.6)
    if c.lod < 2:
        W0 = c.W
        for i in range(6):   # 雨砸在包上弹开
            v = (c.t * 2.4 + i * .317) % 1; j = math.floor(c.t * 2.4 + i * .317); a0 = (i * .23 + j * .618) % 1 - .5; d = .10 * v
            ell(b, p + M @ V(a0 * w * .86 + d * (1 if a0 > 0 else -1), .11 * math.sin(i * 5 + j), .065) + V(0, 0, .30 * v * (1 - v) * 1.3), np.eye(3), V(.011, .011, .013) * (1.15 - v), V(.75, .88, 1), n=5, m=6, rough=.1)
        for sd, d in ((-1, 0.), (1, .5)):   # 落脚的水花
            v = ((ph + d) % 1) / .42
            if v < 1:
                for i in range(6): a1 = i * 1.047 + .4; r1 = .05 + .15 * v; ell(b, W0(sd * .075 + math.cos(a1) * r1, .13 - .1 * v + math.sin(a1) * r1, .015 + .46 * v * (1 - v)), np.eye(3), V(.018, .018, .024) * (1.1 - v), V(.72, .86, 1), n=5, m=6, rough=.1)


# ================================================================ 3 踩水坑
def _splash(b, c, p, v, R, H, col, seed=0, n=11, lod=0):
    """一圈往外翻的水花。v 0..1"""
    if v <= 0 or v >= 1: return
    m = 44 if lod < 2 else 22; a = np.linspace(0, 2 * math.pi, m, endpoint=False); h = H * (4 * v * (1 - v))**.8; r0 = R * (.42 + .52 * v); lean = .30 + .55 * v
    sc = .55 + .45 * np.abs(np.cos(a * n / 2 + seed))**.7; q = np.linspace(0, 1, 7); th = (1 - v)**.6
    rows = [];
    for s in q: rows.append((r0 + h * lean * s**1.6 * sc, h * s**.85 * sc * (1 - .10 * s)))
    for s in q[::-1]: rows.append((r0 + h * lean * s**1.6 * sc + .022 * th * (1.15 - s), h * s**.85 * sc * (1 - .10 * s)))
    P = np.concatenate([p + (r * np.cos(a))[:, None] * c.M[:, 0] + (r * np.sin(a) * .85)[:, None] * c.M[:, 1] + z[:, None] * V(0, 0, 1) for r, z in rows])
    b.add(P, grid_faces(len(rows), m), col, rough=.12, emit=.06)
    if lod < 2:
        for i in range(n):
            a1 = (i * math.pi - seed) * 2 / n; r1 = r0 + h * lean + R * .42 * v; z1 = H * (1.05 + .35 * math.sin(i * 2.4 + seed)) * 4 * v * (1.08 - v)
            if z1 > 0: rr = .020 * (1.1 - v) * (.7 + .5 * abs(math.sin(i * 1.7))); ell(b, p + c.M @ V(r1 * math.cos(a1), .85 * r1 * math.sin(a1), z1), np.eye(3), V(rr, rr, rr * 1.25), col, n=6, m=7, rough=.12, emit=.06)


@act('puddle_jump')
def puddle_jump(c):
    """瞄准水坑 -> 蹲 -> 跳起来收腿 -> 啪！ -> 左右再跺两脚"""
    b = c.buf; T = 2.5; u = c.t % T
    k = _keys(c.t, [
        (0, dict(z=0, crouch=.02, bend=8, hp=14, lx=-.26, ly=.06, lz=.34, rx=.26, ry=.06, rz=.34, flx=-.095, frx=.095, fly=0, fry=0, flz=0, frz=0, flp=0, frp=0, fla=8, fra=-8, side=0, w=0, sq=0, hr=0, hipx=0)),
        (.38, dict(crouch=.13, bend=26, hp=2, lx=-.27, ly=-.20, lz=.30, rx=.27, ry=-.20, rz=.30, sq=.03, w=.2)),
        (.62, dict(z=.33, crouch=.05, bend=-2, hp=-8, flz=.11, frz=.11, fly=.05, fry=.05, flx=-.14, frx=.14, flp=-14, frp=-14, w=1, sq=-.04), 'o'),
        (.68, dict(lx=-.42, ly=.05, lz=.84, rx=.42, ry=.05, rz=.84)), (.80, dict(z=.31, bend=4)),
        (.98, dict(z=0, crouch=.12, bend=16, hp=8, flz=0, frz=0, fly=.02, fry=.02, flp=0, frp=0, lx=-.44, lz=.60, rx=.44, rz=.60, sq=.06), 'i'),
        (1.22, dict(flz=0, frz=0)), (1.24, dict(crouch=-.005, bend=-4, hp=-6, lz=.74, rz=.74, sq=0, side=0), 'o'),
        (1.42, dict(flz=.13, fly=.06, flp=-10, side=7, hr=5, hipx=.03, lz=.80, rz=.58, w=1)),
        (1.56, dict(flz=0, fly=.03, flp=0, frz=0, frp=0, crouch=.05, side=2), 'i'),
        (1.74, dict(frz=.13, fry=.06, frp=-10, side=-7, hr=-5, hipx=-.03, lz=.58, rz=.80, crouch=0)),
        (1.88, dict(frz=0, fry=.03, frp=0, crouch=.05, side=-2, w=1), 'i'),
        (2.2, dict(side=0, hr=0, hipx=0, crouch=.0, bend=2, hp=4, w=.25, lx=-.30, rx=.30, lz=.42, rz=.42, fly=0, fry=0))], loop=T, hr=.2, hipx=.2, fry=.18, z=.23, w=.3, flz=.2, frz=.2, fly=.2, flp=.2, frp=.2, flx=.22, frx=.22, sq=.25)
    w, = _pop(k, 'w'); k.update(_mood(c, w, eo=0, arc=1, mo=.95, mc=1, mw=1.15, teeth=.8, bh=.7)); k.update(swayf=osc(c.t, T / 2, .1, .35), lex=-.9, ley=-.2, rex=.9, rey=-.2)
    c.fig(**k)
    wa = srgb('#7FB2DC'); p = c.W(0, .04, 0); Mw = c.M @ np.diag([1.12, .86, 1.])   # 水坑
    lathe(b, p, Mw, [(0, .0), (.004, .0), (.007, .25), (.007, .36), (.004, .395), (0, .40)], srgb('#5F8FC0'), m=30 if c.lod < 2 else 16, rough=.06)
    if c.lod < 2:
        for t0, a0 in ((.98, 1.), (1.12, .8), (1.56, .55), (1.88, .55)):
            v = (u - t0) / .7
            if 0 < v < 1: torus(b, p + V(0, 0, .008), Mw, .10 + .26 * v * a0 ** .3, .010 * (1 - v), wa, n=26, m=6, rough=.08)
    _splash(b, c, p + V(0, 0, .004), (u - .95) / .50, .33, .27, wa, c.s * 6, 11, c.lod)
    _splash(b, c, c.W(-.10, .07, .004), (u - 1.54) / .34, .20, .15, wa, 1., 7, c.lod); _splash(b, c, c.W(.10, .07, .004), (u - 1.86) / .34, .20, .15, wa, 2., 7, c.lod)


# ================================================================ 4 撑伞等人
@act('umbrella_wait')
def umbrella_wait(c):
    """踮脚往左看 -> 往右看 -> 看表 -> 叹口气肩膀一塌，脚尖踢踢地。伞一直在手里转"""
    b = c.buf; T = 4.6
    k = _keys(c.t, [   # 重心一直在两脚之间倒
        (0, dict(hy=0, hp=2, hr=0, side=0, z=0, bend=2, slump=0, hipx=0, crouch=0, twist=-6, lx=-.21, ly=.08, lz=.28, fry=0, frz=0, frp=0, flp=0, w=0, gx=0, gz=0, wt=0, px=.235, ux=-.075)),
        (.40, dict(hy=34, hr=-6, twist=14, z=.035, frp=26, flp=26, crouch=-.01, hipx=-.03, side=-4, gx=-.8, hp=-4, gz=.2), 'o'),
        (.95, dict(hy=38, z=.030)),
        (1.35, dict(hy=-26, hr=6, twist=-16, z=.035, hipx=.03, side=3, gx=.9, px=.33, ux=.02), 's'),
        (1.85, dict(hy=-30, z=.030, frp=26, flp=26, px=.335, ux=.02)),
        (2.15, dict(z=0, frp=0, flp=0, hy=8, hr=0, twist=0, hipx=0, side=0, gx=-.2, hp=14, lx=-.10, ly=.31, lz=.50, crouch=.02, gz=-.9, wt=1, bend=6, px=.235, ux=-.075)),
        (2.75, dict(hp=17, lz=.51, wt=1)),
        (3.05, dict(slump=-.4, hp=-4, bend=-3, crouch=-.01, gz=.3, w=0, lx=-.16, lz=.40, wt=0)),
        (3.45, dict(fry=0, frz=0, frp=0, slump=.8, hp=16, bend=8, crouch=.025, lx=-.19, ly=.10, lz=.28, w=1, gz=-.6, hipx=-.03, side=-3), 'o'),
        (3.75, dict(fry=.14, frz=.03, frp=-20)), (3.92, dict(fry=.05, frz=.0, frp=6)), (4.10, dict(fry=.15, frz=.03, frp=-20, w=.8)), (4.35, dict(fry=0, frz=0, frp=0, slump=.3, hp=8, w=.2, hipx=0, side=0))], loop=T, lx=.42, ly=.42, lz=.42, wt=.4, slump=.45, px=.5, ux=.5)
    w, wt, px, ux = _pop(k, 'w', 'wt', 'px', 'ux'); k['side'] += osc(c.t, 1.9, 0, 1.6); k['hipx'] += osc(c.t, 1.9, .05, .010); k['ly'] += osc(c.t, 1.3, 0, .010); k.update(_mood(c, w, mo=.18, mw=.45, mc=-.2, eo=.65, ba=10)); G = V(px, .21, .47); up = norm(V(.01 + ux + .05 * noise1(c.t, c.i), .0, 1))
    k.update(rex=.9, rey=-.3, rez=-.9, lex=-1, ley=.0, lez=-.7, swayf=osc(c.t, 2.3, 0, .12), sway=osc(c.t, 2.3, .2, .15)); G = G + V(.0, 0, -.03 * max(k['slump'], 0))
    _hold(c, k, R=G); f = c.fig(**k)
    _umb(b, f.W(G), f.Rg @ up, c.col, _pale(c.col, .7), R=.43, L=.90, spin=c.t * 1.1 + .7 * math.sin(c.t * 1.4), lod=c.lod, low=.07)
    if c.lod < 2:   # 手表
        q = f.hL - f.mL[:, 2] * .068; torus(b, q, f.mL, .046, .012, DARK, n=14, m=6); ell(b, q + (f.mL[:, 1] * -.050 if (f.mL[:, 1])[2] < 0 else f.mL[:, 1] * .050), np.stack([f.mL[:, 0], f.mL[:, 2], f.mL[:, 1]], 1), V(.030, .030, .012), srgb('#E9D9A0'), n=6, m=10, rough=.25)
        for i in range(4):   # 伞檐滴水
            v = (c.t * .8 + i * .29) % 1; a = i * 1.9 + .6; ell(b, f.W(V(.22 + .40 * math.cos(a), .22 + .40 * math.sin(a), 1.14 - 1.12 * v * v)), np.eye(3), V(.010, .010, .016) * min(1, v * 6), V(.75, .88, 1), n=5, m=6, rough=.1)


# ================================================================ 5 弯腰闻花
def _flower(b, root, tip, r, col, lean, lod=0, t=0., leaves=2, seed=0):
    """一枝大花。tip 花心在哪，lean 花面朝哪"""
    mid = (root + tip) / 2 + V(.02 * math.sin(seed), .02 * math.cos(seed * 2), 0); a = np.linspace(0, 1, 9)[:, None]; pth = (1 - a)**2 * root + 2 * a * (1 - a) * mid + a * a * tip; g = srgb('#6E9B57')
    tube(b, pth, .011, g, m=7); N = norm(lean); x = norm(np.cross(N, V(.2, .1, 1))); y = np.cross(N, x)
    n = 6 if lod < 2 else 5
    for i in range(n):
        w = 2 * math.pi * i / n + seed; d = x * math.cos(w) + y * math.sin(w); M = np.stack([np.cross(N, d), d, N], 1); ell(b, tip + d * r * .62 + N * .004, M @ rx(14), V(r * .40, r * .54, r * .17), col, n=7, m=10)
    ell(b, tip + N * .010, np.stack([x, y, N], 1), V(r * .36, r * .36, r * .24), srgb('#F2C14A'), n=6, m=10)
    if lod < 2:
        for i in range(leaves):
            q = pth[2 + 2 * i]; w = seed * 3 + i * 2.6; d = norm(V(math.cos(w), math.sin(w), .75)); M = np.stack([norm(np.cross(d, V(0, 0, 1))), d, np.cross(norm(np.cross(d, V(0, 0, 1))), d)], 1); ell(b, q + d * .045, M, V(.021, .052, .007), g * .9, n=6, m=9)


@act('flower_smell')
def flower_smell(c):
    """手背在身后弯下腰，扶住花 -> 吸两下 -> 直起来闭眼美一会儿，脚跟一颠"""
    b = c.buf; T = 3.8; u = c.t % T
    k = _keys(c.t, [
        (0, dict(bend=41, hip=21, hp=2, hy=-16, hr=8, crouch=.04, hipy=-.07, z=0, frp=0, flp=0, w=0, g=1, sq=0, side=3)),
        (.28, dict(hp=-6, sq=-.03, bend=38, w=1)), (.48, dict(hp=2, sq=.02, bend=42)), (.72, dict(hp=-7, sq=-.03, bend=38)), (.95, dict(hp=2, sq=.02, bend=42)),
        (1.32, dict(hp=-10, sq=-.045, bend=37, hip=20, w=1, g=1, z=0, frp=0, flp=0, side=3, crouch=.04)),
        (1.85, dict(bend=-9, hip=0, hp=-15, hy=8, hr=-7, crouch=-.01, hipy=.02, z=.035, frp=24, flp=24, g=0, sq=-.02, w=1, side=-4), 'o'),
        (2.30, dict(bend=-8, hp=-17, hr=6, z=.035, side=4)),
        (2.62, dict(z=0, frp=0, flp=0, crouch=.03, hp=-4, sq=.02, hr=-3, side=-2, bend=2, w=1), 'i'),
        (2.90, dict(crouch=0, sq=0, hp=2, hy=-10, w=.2, bend=6, hip=2, hipy=0)),
        (3.45, dict(bend=39, hip=20, hp=0, hy=-16, hr=8, crouch=.04, hipy=-.07, g=1, w=0))], loop=T, g=.55, hipy=.55, hy=.5, hr=.5, side=.5, frp=.3, flp=.3)
    w, g = _pop(k, 'w', 'g'); k.update(_mood(c, w, eo=0, arc=-.9, mc=.95, mo=0, mw=.85, bh=.5, ba=5, blush=.8))
    k.update(lex=-1, ley=-.7, lez=-.1, rex=1, rey=-.3, rez=-.5, swayf=.25 * g)
    sw = .012 * noise1(c.t * 1.6, 2) + .02 * (1 - g) * math.sin(c.t * 5) * math.exp(-max(u - 1.5, 0) * 1.2) * (u > 1.4)
    F = V(.13 + sw, .535, .455 + .012 * (1 - g)); root = V(.115, .47, .0); stem = root + (F - root) * .72
    bn = _bones(c, k); chest = bn.C[len(bn.C) // 2] + bn.Ms[len(bn.C) // 2] @ V(.05, .175, .06)
    _hold(c, k, L=bn.C[2] + bn.Ms[2] @ V(-.03, -.20, .05), R=lerp(chest, _inv(k, stem + V(.045, -.02, 0)), ease(g)), bn=bn); c.fig(**k)
    pal = [srgb('#F3B6C4'), srgb('#F7E3A1'), srgb('#EFEAF7'), srgb('#C9B1E6'), srgb('#F6C79B')]; j = int(c.s * 5) % 5
    M = c.M; W = c.W; up = lambda *v: M @ V(*v)
    _flower(b, W(root), W(F), .108, pal[j], up(-.10, -.05 + .55 * (1 - g), 1.), c.lod, seed=1.)
    _flower(b, W(.27, .42, 0), W(.315 - sw, .43, .335), .074, pal[(j + 2) % 5], up(.35, .5, .9), c.lod, seed=2.4)
    if c.lod < 2:
        _flower(b, W(-.01, .47, 0), W(-.055 + sw, .47, .235), .062, pal[(j + 1) % 5], up(-.3, .7, .8), c.lod, seed=.6, leaves=1)
        for i in range(7): a = i * .9; d = norm(M @ V(math.cos(a), math.sin(a) * .8, .9 + .3 * math.sin(i * 3))); x = norm(np.cross(d, V(0, 0, 1))); ell(b, W(.13 + .07 * math.cos(a), .455 + .04 * math.sin(a), .035), np.stack([x, d, np.cross(x, d)], 1), V(.024, .085, .009), srgb('#5F8A4C') * (.9 + .1 * (i % 3)), n=6, m=8)
        if g < .6:
            for i in range(3):   # 香气: 三片花瓣飘起来
                v = (u - 1.6 - .16 * i) / 1.3
                if 0 < v < 1: ell(b, W(.13 - .10 * v + .06 * math.sin(v * 7 + i * 2), .36, .52 + .42 * v), M @ rz(v * 300 + i * 90) @ rx(40), V(.022, .014, .005) * math.sin(math.pi * v)**.4, pal[j], n=6, m=8)


# ================================================================ 6 蹲下给猫拍照
def _cat(b, p, M, col, belly, hy=0., hp=0., hr=0., tail=0., lod=0, eyes=1., paw=0., sc=1., ear=0.):
    """光滑陶土猫，坐着。M 正面朝 +Y"""
    X, Y, Z = M[:, 0], M[:, 1], M[:, 2]; W = lambda *v: p + M @ (V(*v) * sc); E = lambda *v: V(*v) * sc
    lathe(b, p, M @ rx(-6), [(z * sc, r * sc) for z, r in ((0, 0), (.0, .070), (.018, .094), (.06, .098), (.11, .080), (.16, .060), (.19, .046), (.20, 0))], col, m=18 if lod < 2 else 9)
    a = np.linspace(0, 1, 10)[:, None]; w = np.linspace(-2.2, .4 + .3 * tail, 10)   # 尾巴
    tp = np.stack([.085 + .075 * np.sin(np.linspace(0, 2.6, 10)) + .05 * tail * a[:, 0]**2, -.06 - .03 * np.sin(np.linspace(0, 3, 10)), .025 + .19 * a[:, 0]**1.3], 1); tp[-3:, 0] += np.array([.008, .024, .046]) * tail
    tube(b, p + (tp * sc) @ M.T, np.linspace(.021, .017, 10) * sc, col, m=8, col_fn=None)
    H = M @ rz(hy) @ ry(hr) @ rx(hp); hc = W(0, .015, .245); h = lambda *v: hc + H @ (V(*v) * sc)
    ell(b, hc, H, E(.094, .082, .078), col, n=11 if lod < 2 else 7, m=18 if lod < 2 else 9)
    for sd in (-1, 1): lathe(b, h(sd * .056, -.004, .046), H @ ry(sd * (18 + ear)) @ np.diag([1, .55, 1]), [(0, .038 * sc), (.03 * sc, .025 * sc), (.058 * sc, .007 * sc), (.062 * sc, 0)], col, m=10)
    if lod == 2: return hc
    ell(b, W(0, .062, .085), M @ rx(-10), E(.052, .040, .072), belly, n=8, m=12)
    for sd in (-1, 1):
        up = paw if sd > 0 else 0.; q0 = W(sd * .040, .060, .120); q1 = W(sd * (.038 - .01 * up), .105 + .05 * up, .022 + .20 * up); tube(b, bez(q0, q0 + Y * .035 * sc, q1 + Z * .05 * sc * (1 - up) - Z * .03 * up, q1, 7), .021 * sc, col, m=8); ell(b, q1 + Y * .010 * sc, M, E(.025, .031, .020), belly, n=6, m=9)
        ell(b, h(sd * .056, .004, .050) + H[:, 1] * .012 * sc, H @ ry(sd * 18), E(.017, .008, .028), srgb('#EBAFA6'), n=6, m=8)
        ell(b, h(sd * .020, .072, -.024), H, E(.025, .018, .017), belly, n=6, m=9)
        if eyes > .3: ell(b, h(sd * .040, .066, .010), H @ rz(-sd * 24), E(.0125, .007, .0165 * eyes), INK, n=6, m=9, rough=.12); ell(b, h(sd * .040 - .004, .0745, .017), H, E(.0035, .002, .0035), V(1, 1, 1), n=4, m=6, emit=.7)
        else: s = np.linspace(-1, 1, 6); tube(b, hc + (np.stack([sd * .040 + s * .015, np.full(6, .074), .008 + .007 * (1 - s * s)], 1) * sc) @ H.T, .0036 * sc, INK, m=5)
        for i in (0, 1): tube(b, np.stack([h(sd * .040, .076, -.022 - .008 * i), h(sd * .098, .070, -.016 - .016 * i)]), .0018 * sc, WHITE, m=4, cap=1)
    ell(b, h(0, .088, -.013), H, E(.009, .006, .007), srgb('#D98C86'), n=5, m=8)
    return hc


@act('photo_cat')
def photo_cat(c):
    """蹲着左挪右挪找角度，刚按快门猫就把头一扭；放下手机一脸无奈，猫又转回来伸爪"""
    b = c.buf; T = 4.2; u = c.t % T
    k = _keys(c.t, [
        (0, dict(crouch=.150, bend=16, hy=22, hp=10, hr=-6, side=-5, twist=16, hipx=-.02, px=-.075, pz=.395, w=0, w2=0, z=0, ch=-10, cp=-6, cr=0, paw=0, ce=1, lk=0)),
        (.55, dict(side=8, hr=12, hipx=.03, px=-.02, pz=.41, hy=26)),
        (1.05, dict(side=-9, hr=-14, hipx=-.035, px=-.11, pz=.375, hy=18, crouch=.165)),
        (1.40, dict(side=-1, hr=0, hipx=0, px=-.075, pz=.405, crouch=.152, hy=22, w=1, ch=-10)),
        (1.52, dict(ch=88, cp=-16, cr=6, hp=12, ce=0, w=1), 'o'),
        (1.75, dict(hp=6, w=0, w2=.2)),
        (2.15, dict(px=-.05, pz=.33, hp=2, hy=4, hr=8, bend=6, crouch=.135, w2=1, twist=4, lk=1)),
        (2.75, dict(hp=6, hr=10, w2=1, lk=1, ch=84)),
        (3.02, dict(ch=-6, cp=2, cr=-10, ce=1, paw=0)),
        (3.25, dict(paw=1, hy=24, hp=8, w2=0, lk=0, w=.0), 'o'), (3.42, dict(paw=.7)), (3.58, dict(paw=1)), (3.80, dict(paw=0, cr=0, px=-.07, pz=.39, twist=16, bend=15, crouch=.150, hr=-4))], loop=T, ce=.12, ch=.16, cp=.16, cr=.2, lk=.4, w2=.3, w=.3, twist=.5)
    px, pz, w, w2, ch, cp, cr, paw, ce, lk = _pop(k, 'px', 'pz', 'w', 'w2', 'ch', 'cp', 'cr', 'paw', 'ce', 'lk')
    k['side'] += osc(c.t, 1.5, 0, 1.4); k.update(flx=-.125, frx=.125, fla=22, fra=-24, fly=.03, fry=-.02, frp=10, frz=.012, crouch=k['crouch'] + .004 * math.sin(c.t * 4), swayf=.2)
    m = _mood(c, w, eol=-1.0, mw=.6, mc=.5, mo=0, bh=.5, arc=-.4); m2 = dict(eo=.62, mc=-.15, mw=.7, mo=0, bh=.5, ba=8, gx=0, gz=0)
    for n, v in m2.items(): m[n] = lerp(m.get(n, k.get(n, c.face.get(n, POSE[n]))), v, w2)
    k.update(m); k.update(lex=-1, ley=.1, lez=-.8, rex=1, rey=.1, rez=-.8)
    bn = _bones(c, k); P = V(px, .335, pz); cat = V(-.33, .34, 0); yw = math.degrees(math.atan2(-(cat - P)[0], .20)); Mp = rz(yw * (1 - lk * .7)) @ rx(16 + 24 * lk) @ ry(90 * 0)
    Mq = Mp @ ry(90); _hold(c, k, L=P + Mp @ V(-.128, -.01, -.022), R=P + Mp @ V(.128, -.01, -.012), bn=bn)   # 横着拍
    f = c.fig(**k); phone(b, f.W(P), f.Rg @ Mq, 1., col=c.col * .55, sc=1.75)
    if c.lod < 2: ell(b, f.W(P + Mp @ V(-.075, .014, .040)), f.Rg @ Mp @ rx(90), V(.013, .013, .006), METAL, n=6, m=9)
    fl = math.exp(-((u - 1.46) / .045)**2)
    if fl > .05: ell(b, f.W(P + Mp @ V(-.035, .018, .040)), np.eye(3), V(1, 1, 1) * .045 * fl, V(1, 1, 1), n=6, m=9, emit=9 * fl)
    pal = [('#D9A05B', '#F5E6CF'), ('#6F6E76', '#ECE8E2'), ('#EFE9DF', '#FFFFFF'), ('#3A3840', '#F0ECE6'), ('#B98E6A', '#F2E2CC')][int(c.r[3] * 5) % 5]
    _cat(b, c.W(cat), c.R(-28), srgb(pal[0]), srgb(pal[1]), hy=ch, hp=cp, hr=cr, tail=math.sin(c.t * 2.2) + .4 * math.sin(c.t * 5.1), lod=c.lod, eyes=ce, paw=paw, sc=1.12, ear=8 * pulse(c.t, 1.7, .22))


# ================================================================ 7 放风筝
@act('kite')
def kite(c):
    """仰头往后倒着步子扯线，一扽风筝往上蹿，线轴在手里转"""
    b = c.buf; T = 3.2; u = c.t % T
    k = _keys(c.t, [
        (0, dict(bend=-6, hip=0, hp=-20, hy=-16, hr=4, crouch=.01, hipx=0, hipy=0, side=2, twist=-8, hx_=.34, hy_=.20, hz_=.78, fry=.05, frz=0, frp=0, fly=-.05, flz=0, flp=0, kz=0, y=0, w=0)),
        (.45, dict(hz_=.92, hx_=.34, bend=2, crouch=-.01, hipy=.03, side=4, hp=-16, kz=-.03)),
        (.75, dict(hz_=.52, hx_=.29, hy_=.16, bend=-20, crouch=.07, hipy=-.05, hp=-14, side=-5, fly=-.17, flz=0, w=1, twist=-16), 'i'),
        (.46, dict(fly=-.05, flz=0)), (.60, dict(flz=.07)), (.98, dict(kz=.17, bend=-16), 'o'),
        (1.25, dict(hz_=.76, hx_=.35, bend=-6, crouch=.01, hipy=-.02, side=3, w=.4, kz=.12)),
        (1.60, dict(hz_=.54, hx_=.30, bend=-18, crouch=.055, side=-4, fry=-.10, frz=0, twist=-15, w=1, hy=-20), 'i'), (1.28, dict(fry=.05, frz=0)), (1.45, dict(frz=.07)),
        (1.85, dict(kz=.20), 'o'),
        (2.20, dict(hz_=.80, hx_=.35, bend=-4, crouch=0, hipy=0, side=4, w=.5, hy=-12)),
        (2.65, dict(hz_=.90, hx_=.34, hy_=.22, fly=-.05, flz=0, bend=2, hp=-18, kz=.02, w=0, hipy=.03)), (2.28, dict(fly=-.17, flz=0)), (2.45, dict(flz=.05)),
        (2.95, dict(fry=.05, frz=0)), (2.64, dict(fry=-.10, frz=0)), (2.80, dict(frz=.05))], loop=T)
    k = {n: v for n, v in k.items()}; hx_, hy_, hz_, kz, w = _pop(k, 'hx_', 'hy_', 'hz_', 'kz', 'w')
    k.update(_mood(c, w, eo=1.15, mo=.8, mc=.95, mw=1.1, bh=1.1, gz=.9, gx=.5)); k.setdefault('gz', .9); k.update(sway=-.4 + osc(c.t, .7, 0, .18), rex=.9, rey=-.2, rez=-.5, lex=-.9, ley=-.2, lez=-.7)
    HR = V(hx_, hy_, hz_); HL = V(-.02 + .015 * osc(c.t, .5), .265, .45 + .02 * osc(c.t, .9, .3)); bn = _bones(c, k); HL = V(HL[0], bn.C[len(bn.C) // 2][1] + .27, HL[2]); _hold(c, k, L=HL, R=HR, bn=bn); f = c.fig(**k)
    # 风筝: 跟手慢半拍，八字晃
    sx = .16 * math.sin(c.t * 1.25) + .04 * math.sin(c.t * 3.1); K = c.W(.40 + sx, -.05 + .05 * math.cos(c.t * 1.1), 1.66 + kz + .05 * math.sin(c.t * 2.5)); roll = -22 * math.cos(c.t * 1.25) - 12
    M = c.R(8) @ rx(-24 + 8 * math.sin(c.t * 2.5)) @ ry(roll); s = .27; X, Y, Z = M[:, 0], M[:, 1], M[:, 2]; c2 = _pale(c.col, .75)
    top, bot, lf, rt = K + Z * s * .95, K - Z * s * 1.25, K - X * s * .82 - Y * .03, K + X * s * .82 - Y * .03; mid = K + Y * .035
    for tri, cc in (((top, lf, mid), c.col), ((top, rt, mid), c2), ((bot, lf, mid), c2), ((bot, rt, mid), c.col)):
        A, B_, C_ = tri; g = np.linspace(0, 1, 4); P = np.concatenate([A + (B_ - A) * q0 + ((C_ - A) - (B_ - A)) * q0 * g[:, None] for q0 in (0., .35, .7, 1.)]); b.add(P, grid_faces(4, 4, False), cc, rough=.5)
    tube(b, np.stack([top, mid, bot]), .009, WOOD, m=6); tube(b, np.stack([lf, mid, rt]), .009, WOOD, m=6)
    v = np.linspace(0, 1, 14); tail = bot + v[:, None] * V(0, 0, -.42) + (v * .16)[:, None] * c.M[:, 0] + (np.sin(v * 7 - c.t * 6) * .055 * v**.7)[:, None] * c.M[:, 0] + (np.cos(v * 6 - c.t * 5) * .04 * v)[:, None] * c.M[:, 1]
    tube(b, tail, .007, c2 * .9, m=6)
    if c.lod < 2:
        for i in (4, 8, 12):
            for sd in (-1, 1): d = norm(X * sd + Z * .25 * sd); ell(b, tail[i] + d * .030, np.stack([d, np.cross(Z, d) / (np.linalg.norm(np.cross(Z, d)) + 1e-9), Z], 1), V(.030, .010, .019), c.col if i != 8 else c2, n=6, m=8)
    a = np.linspace(0, 1, 14)[:, None]; H = f.hR + f.mR[:, 2] * .03; tube(b, H * (1 - a) + mid * a - 4 * a * (1 - a) * V(0, 0, .035 * (1 - w)), .0042 if c.lod < 2 else .006, WHITE, m=5)
    a = np.linspace(0, 1, 10)[:, None]; q = f.hL + V(0, 0, .035) + f.Rg[:, 1] * .02; tube(b, q * (1 - a) + f.hR * a - 4 * a * (1 - a) * V(0, 0, .05 * (1 - w) + .01), .0042, WHITE, m=5)
    r = f.Rg @ rx(20); x = r[:, 0]; cyl(b, q - x * .075, q + x * .075, .016, WOOD, m=9)   # 线轴
    cyl(b, q - x * .035, q + x * .035, .044, c2, m=12)
    for sd in (-1, 1): cyl(b, q + x * sd * .035, q + x * sd * .047, .056, c.col * .85, m=12)


# ================================================================ 8 骑车
@act('bike_ride')
def bike_ride(c):
    """左右摇着蹬，过个坎车一颠人一跳，车筐里的东西也跟着蹦"""
    b = c.buf; T = 3.0; u = c.t % T; w0 = 2 * math.pi * 1.15 * c.t; far = c.lod == 2
    hop = math.sin(math.pi * min(max((u - 1.95) / .34, 0), 1)); h2 = math.sin(math.pi * min(max((u - 2.05) / .40, 0), 1)); sq = math.exp(-((u - 2.52) / .10)**2)
    ln = 4.5 * math.sin(w0) * (1 - hop); st = 7 * math.sin(w0 * .5 + 1) + 4 * hop
    yw = -28 + 3 * math.sin(c.t * 1.3); Mb = rz(yw) @ ry(ln) @ rx(-7 * hop); o = V(0, 0, .055 * hop); B = lambda *v: o + Mb @ V(*v)
    R = .165; hubR, hubF, crank, seat, head = V(0, -.31, R + .018), V(0, .33, R + .018), V(0, .03, .165), V(0, -.115, .375), V(0, .245, .50)
    # 人坐在座上: 根位置跟着车歪
    lift = .05 * h2; root = B(0, -.10, .185) + V(0, 0, lift)
    k = dict(x=root[0], y=root[1], z=root[2], yaw=yw, side=ln * .9 + 3.5 * math.sin(w0 + .5), bend=14 - 8 * h2 + 8 * sq, hip=6, hp=-9 - 6 * h2 + 9 * sq, hy=14 + 7 * noise1(c.t, c.i), hr=-ln * .7, hipx=.010 * math.sin(w0), crouch=.012 * sq, slump=-.2, sq=.03 * sq - .03 * h2, wind=.85 + .15 * math.sin(c.t * 9), swayf=-.8, sway=.35 * math.sin(c.t * 7), lex=-1, ley=-.3, lez=-.2, rex=1, rey=-.3, rez=-.2)
    k.update(_mood(c, max(hop, h2), eo=1.3, mo=.9, mc=.6, bh=1.3, arc=1)); inv = lambda p: _inv(k, p)
    Rs = rz(st); G = lambda x, y, z: head + Rs @ V(x, y, z)   # 车把跟着龙头转
    for sd, s in ((-1, 'l'), (1, 'r')):
        a = w0 + (0 if sd < 0 else math.pi); pd = crank + V(sd * .088, .060 * math.sin(a), .060 * math.cos(a)); q = inv(B(*pd)); pit = 14 * math.sin(a + .6) + 4
        k['f' + s + 'x'], k['f' + s + 'y'], k['f' + s + 'z'] = q[0], q[1] - .022, q[2] + .012; k['f' + s + 'p'] = pit; k['f' + s + 'a'] = -sd * 2
    _hold(c, k, L=inv(B(*G(-.175, -.045, .055))), R=inv(B(*G(.175, -.045, .055)))); f = c.fig(**k); W = lambda *v: c.W(B(*v)); Mw = c.M @ Mb; col = c.col
    ax = np.stack([Mw[:, 1], Mw[:, 2], Mw[:, 0]], 1); Mf = Mw @ Rs; axf = np.stack([Mf[:, 1], Mf[:, 2], Mf[:, 0]], 1)
    for hub, A, Mx in ((hubR, ax, Mw), (hubF, axf, Mf)):
        p = W(*hub); torus(b, p, A, R, .019, DARK, n=26 if not far else 14, m=8 if not far else 6, rough=.5)
        if not far: torus(b, p, A, R * .87, .007, METAL, n=22, m=5, rough=.3)
        for i in range(4 if not far else 2): a = -w0 * 1.6 + i * math.pi / (4 if not far else 2); d = (A[:, 0] * math.cos(a) + A[:, 1] * math.sin(a)) * R * .9; tube(b, np.stack([p - d, p + d]), .0045 if not far else .006, METAL, m=5, cap=1)
        cyl(b, p - A[:, 2] * .028, p + A[:, 2] * .028, .020, METAL, m=10)
    top = V(0, .235, .43)
    for p0, p1, r in ((crank, V(0, -.095, .345), .018), (crank, V(0, .235, .36), .021), (V(0, -.08, .30), top, .018), (hubR, crank, .012), (hubR, V(0, -.09, .33), .012), (V(0, .222, .33), G(0, -.01, .01), .020)): tube(b, np.stack([W(*p0), W(*p1)]), r, col, m=9, rough=.35)
    for sd in (-1, 1): tube(b, np.array([W(*hubF) + Mf[:, 0] * sd * .032, W(*(V(0, .262, .30) + Rs @ V(sd * .032, 0, 0))), W(0, .235, .355)]), .011, col * .85, m=7, rough=.35)
    ell(b, W(*(seat + V(0, 0, -.012))), Mw @ rx(-3), V(.066, .105, .028), srgb('#5A3B2C'), n=8, m=12)
    tube(b, np.array([W(*G(x, y, z)) for x, y, z in ((-.20, -.075, .050), (-.15, -.035, .055), (-.07, .0, .045), (0, .005, .012), (.07, .0, .045), (.15, -.035, .055), (.20, -.075, .050))]), .013, METAL, m=8, rough=.3)
    for sd, s in ((-1, 0.), (1, math.pi)): q = W(*(crank + V(sd * .040, 0, 0))); e = W(*(crank + V(sd * .052, .060 * math.sin(w0 + s), .060 * math.cos(w0 + s)))); tube(b, np.stack([q, e]), .010, METAL, m=6); rbox(b, W(*(crank + V(sd * .092, .060 * math.sin(w0 + s), .060 * math.cos(w0 + s) - .004))), Mw, V(.075, .075, .016), DARK, r=.007)
    cyl(b, W(*(crank - V(.030, 0, 0))), W(*(crank + V(.030, 0, 0))), .036, METAL * .8, m=12)
    # 车筐
    bc = head + Rs @ V(0, .115, -.02); Q = lambda x, y, z: W(*(bc + Rs @ V(x, y, z))); wk = srgb('#C9A06A'); jb = .035 * h2
    rbox(b, Q(0, 0, -.045), Mf, V(.215, .145, .115), wk, r=.022); rbox(b, Q(0, 0, .013), Mf, V(.235, .162, .022), wk * .82, r=.010)
    j = int(c.s * 3)
    if j == 0:
        for i, (x, z, cc) in enumerate(((-.055, .05, '#F3B6C4'), (.0, .075, '#F7E3A1'), (.055, .05, '#EFEAF7'))): ell(b, Q(x, .01 * (-1)**i, z + jb), Mf, V(.040, .040, .034), srgb(cc), n=7, m=10); ell(b, Q(x, .01, z - .03 + jb), Mf, V(.045, .040, .02), srgb('#6E9B57'), n=6, m=8)
    elif j == 1:
        tube(b, np.stack([Q(-.05, 0, .0 + jb), Q(.07, .02, .17 + jb)]), .027, srgb('#D8A05A'), m=9); tube(b, np.stack([Q(.02, -.01, .0 + jb), Q(-.06, .02, .13 + jb)]), .026, srgb('#C98B49'), m=9); ell(b, Q(.06, .0, .03 + jb), Mf, V(.045, .045, .04), srgb('#8DB36A'), n=7, m=10)
    else: rbox(b, Q(0, 0, .045 + jb), Mf @ rz(12), V(.15, .11, .085), CARD, r=.012); rbox(b, Q(0, 0, .089 + jb), Mf @ rz(12), V(.152, .03, .006), srgb('#E3CDA0'), r=.002)


# ================================================================ 9 浇花
@act('plant_water')
def plant_water(c):
    """蔫巴巴的花，浇着浇着一下挺起来；人跟着一乐，凑过去看"""
    b = c.buf; T = 4.0; u = c.t % T
    k = _keys(c.t, [
        (0, dict(bend=8, side=-2, hp=8, hy=18, hr=0, twist=6, tl=6, cx=.150, cy=.29, cz=.50, d=1., crouch=.01, hipx=0, w=0, gz=-.6, gx=-.5, z=0, frp=0, flp=0, hop=0, lz=.42, sm=0)),
        (.40, dict(cz=.555, cx=.165, tl=-4, bend=3, hp=6)),
        (.75, dict(tl=52, cx=.125, cy=.315, cz=.545, bend=15, side=-7, hp=10, hr=-8, hipx=-.02, w=0)),
        (1.15, dict(cz=.565, hr=-3, side=-5)), (1.55, dict(cz=.54, hr=-9, side=-8, d=1., crouch=.02, z=0, frp=0, flp=0)),
        (1.90, dict(d=0., tl=50, w=1, bend=2, hp=0), 'b'), (1.70, dict(tl=52, bend=16)),
        (2.12, dict(tl=0, cx=.17, cz=.50, bend=-5, crouch=-.01, z=.03, frp=22, flp=22, hr=8, side=3, hipx=.02, w=1, sm=0)),
        (2.45, dict(z=0, frp=0, flp=0, crouch=.03, side=-4)),
        (2.80, dict(bend=20, side=-9, hp=8, hy=24, hr=-12, hipx=-.03, cx=.19, cz=.45, w=1, d=0, crouch=.05, tl=3, sm=1)),
        (3.30, dict(hr=6, side=-6, w=.8, d=.04, sm=1)), (3.72, dict(d=.95, w=0, bend=8, hr=0, crouch=.01, sm=0)), ], loop=T, w=.25, hipx=.5, hy=.5)
    tl, cx, cy, cz, d, w, hop, sm = _pop(k, 'tl', 'cx', 'cy', 'cz', 'd', 'w', 'hop', 'sm')
    k.update(_mood(c, w, eo=0, arc=1, mc=1.05, mo=.35, mw=1., bh=.8, ba=6, blush=.7)); k.update(rex=1, rey=-.4, rez=-.1, lex=-1, ley=-.8, lez=0, fry=-.02, fly=.03, swayf=.15)
    C = V(cx, cy, cz); Mc = rz(76) @ rx(tl); HR = C + Mc @ V(0, -.150, .040); bn = _bones(c, k); m = len(bn.C) // 3; hipL = bn.C[m] + bn.Ms[m] @ V(-.205, .045, .0); kneeL = V(-.20, .20, .30)
    _hold(c, k, L=lerp(hipL, kneeL, sm), R=HR, bn=bn); f = c.fig(**k); p = f.W(C); M = f.Rg @ Mc; Q = lambda *v: p + M @ V(*v); col = c.col
    lathe(b, p, M, [(-.075, 0), (-.075, .066), (-.068, .078), (.0, .080), (.055, .070), (.068, .072), (.070, .060), (.045, .056), (.045, 0)], col, m=20, rough=.4)
    tube(b, bez(Q(0, .070, -.035), Q(0, .14, -.02), Q(0, .15, .05), Q(0, .215, .080), 8), np.linspace(.021, .013, 8), col, m=9, rough=.4)
    dr = norm(M @ V(0, .85, .45)); tip = Q(0, .222, .084); cyl(b, tip - dr * .008, tip + dr * .022, .020, col * .85, r2=.034, m=14, rough=.4)
    tube(b, np.array([Q(0, y, z) for y, z in ((-.070, -.045), (-.120, -.035), (-.155, .010), (-.145, .065), (-.095, .100), (-.030, .098), (.010, .066))]), .012, col * .8, m=8, rough=.4)
    # 盆和花
    pot = c.W(-.205, .40, 0); tc = srgb('#C08A62'); lathe(b, pot, c.M, [(0, 0), (0, .070), (.010, .078), (.115, .100), (.118, .110), (.150, .112), (.153, .100), (.130, .094), (.128, 0)], np.array([tc] * 7 + [srgb('#6A4A38')] * 2), m=22)
    g = srgb('#6FA45A') * (1 - .15 * d); g2 = lerp(g, srgb('#B3A65A'), .55 * d); bn1 = d + .05 * math.sin(c.t * 9) * math.exp(-abs(u - 2.0) * 3) * (u > 1.8); a = np.linspace(0, 1, 9); th = a**1.3 * bn1 * 2.35 * .9 + .05 * math.sin(c.t * 1.7)
    st = .235 * (1 - .12 * d) / 8; pts = np.cumsum(np.stack([-np.sin(th) * st, .25 * np.sin(th) * st, np.cos(th) * st], 1), 0) + V(0, 0, .12); P = pot + pts @ c.M.T; tube(b, P, .012, g2, m=7)
    N = norm(P[-1] - P[-2]); fc = [srgb('#F7D774'), srgb('#F3B6C4'), srgb('#EFEAF7'), srgb('#C9B1E6')][int(c.r[2] * 4) % 4]; x = norm(np.cross(N, c.M[:, 1])); y = np.cross(N, x); Nf = norm(N + c.M[:, 1] * .9 * (1 - d)); x = norm(np.cross(Nf, V(.1, .2, 1))); y = np.cross(Nf, x)
    for i in range(7 if c.lod < 2 else 5):
        a1 = i * 2 * math.pi / (7 if c.lod < 2 else 5); e = x * math.cos(a1) + y * math.sin(a1); e = norm(e + Nf * (.1 + .8 * d)); r = .072; Mx = np.stack([norm(np.cross(Nf, e)), e, np.cross(norm(np.cross(Nf, e)), e)], 1); ell(b, P[-1] + e * r * .66, Mx, V(r * .36, r * .56, r * .16), lerp(fc, fc * srgb('#D9C9A0'), .5 * d), n=7, m=9)
    ell(b, P[-1] + Nf * .010, np.stack([x, y, Nf], 1), V(.030, .030, .022), srgb('#B9783C'), n=6, m=10)
    for i, (j, sd) in enumerate(((2, -1), (3, 1), (5, -1))):
        e = norm(c.M @ V(sd * .9, .35, lerp(.55, -.75, min(max(d, 0), 1)))); q = P[j]; x1 = norm(np.cross(e, V(0, 0, 1))); ell(b, q + e * .055, np.stack([x1, e, np.cross(x1, e)], 1), V(.030, .062, .009), g2, n=7, m=9)
    # 水
    if .72 < u < 1.95:
        s = ramp(u, .72, .85) * (1 - ramp(u, 1.82, 1.95)); q0 = tip + dr * .022
        for i in range(5 if c.lod < 2 else 2):
            a1 = i * 1.257; o = (f.Rg[:, 0] * math.cos(a1) + f.Rg[:, 1] * math.sin(a1)); s0 = q0 + o * .018; e1 = pot + V(0, 0, .135) + o * .055; v = np.linspace(0, 1, 7)[:, None]; e0 = ramp(u, .72, .90); path = s0 * (1 - v * e0) + e1 * v * e0 + V(0, 0, .055) * 4 * v * e0 * (1 - v * e0)
            tube(b, path, .0060 * s + .0005, V(.62, .82, 1), m=5, rough=.08, emit=.08)
            if c.lod < 2: vv = (c.t * 3 + i * .37) % 1; ell(b, s0 * (1 - vv) + e1 * vv + V(0, 0, .055) * 4 * vv * (1 - vv), np.eye(3), V(.010, .010, .014) * s, V(.72, .88, 1), n=5, m=6, rough=.08, emit=.08)
    if c.lod < 2 and 1.85 < u < 2.7:
        for i in range(3): v = (u - 1.85) / .85; a1 = -.7 + i * .7; star(b, P[-1] + c.M @ V(math.sin(a1) * (.08 + .10 * v), .03, math.cos(a1) * (.08 + .10 * v)), .024 * math.sin(math.pi * v)**.5 + 1e-3, srgb('#FFD873'), c.M)


# ================================================================ 10 晾衣服
def _cloth(b, top, M, w, h, col, t, sw=0., amp=.02, n=9, flat=.085):
    """挂着的一块布: 从上沿往下飘。top 上沿中点，M[:,0] 是宽的方向"""
    v = np.linspace(0, 1, n)[:, None]; p = top - V(0, 0, 1) * h * v + M[:, 1] * (sw * v**1.4 * h + amp * np.sin(v * 5 - t * 5.2) * v) + M[:, 0] * (.10 * sw * v**1.5 * h); tube(b, p, w / 2 * (1 + .03 * np.sin(v[:, 0] * 4 + 1)), col, m=14, flat=flat, hint=M[:, 0], cap=2); return p


def _tee(b, top, M, col, t, sw=0., sc=1., trim=None):
    p = _cloth(b, top - V(0, 0, .012) * sc, M, .185 * sc, .235 * sc, col, t, sw, .014, flat=.16); X = M[:, 0]
    for sd in (-1, 1): q = top - V(0, 0, .022) * sc + X * sd * .065 * sc; tube(b, np.stack([q, q + X * sd * .045 * sc - V(0, 0, .022) * sc, q + X * sd * .088 * sc - V(0, 0, .062) * sc + M[:, 1] * sw * .03]), np.array([.036, .037, .036]) * sc, col, m=10, flat=.42, hint=V(0, 0, 1), cap=2)
    if trim is not None: tube(b, bez(top + X * -.034 * sc, top + X * -.02 * sc - V(0, 0, .030) * sc + M[:, 1] * .016, top + X * .02 * sc - V(0, 0, .030) * sc + M[:, 1] * .016, top + X * .034 * sc, 7), .007 * sc, trim, m=5)


@act('laundry_hang')
def laundry_hang(c):
    """踮脚夹上去 -> 刚叉腰满意，夹子崩飞，布滑下来 -> 弯腰一把捞住 -> 抖两下再挂"""
    b = c.buf; T = 4.4; u = c.t % T; zl = 1.065
    k = _keys(c.t, [
        (0, dict(z=.045, frp=28, flp=28, bend=-3, hp=-15, hy=-12, hr=0, side=2, crouch=-.01, hipx=.01, twist=0, px=.365, py=.185, pz=zl, hl=1, on=1, lt=0, w=0, w2=0, w3=0, gx=.5, gz=.7, pg=1)),
        (.30, dict(hr=6, side=4)), (.55, dict(hr=-3, side=1, hl=1, z=.05)),
        (.80, dict(hl=1, lt=0, z=.045, frp=28, flp=28, w=0)),
        (1.10, dict(hl=0, lt=1, z=0, frp=0, flp=0, bend=-5, hp=-6, hy=0, side=-2, crouch=.0, hipx=-.02, w=1, gx=0, gz=0)),
        (1.55, dict(hr=6, side=1, hipx=.0, w=1, pg=1)),
        (1.66, dict(pz=zl, pg=0, w=.6, hl=0)),
        (1.80, dict(w=0, w2=1, hy=-22, hp=-6, gx=.8, gz=.7, bend=0, side=-6, hipx=-.03), 'o'),
        (2.02, dict(hl=0, lt=1, pz=.62, px=.38, py=.29, side=-2, hy=-24, hp=6, gz=-.3, hipx=0), 'i'),
        (2.14, dict(hl=1, lt=2, pz=.45, px=.30, py=.34, crouch=.13, bend=26, side=9, hp=6, hy=-20, hipx=.03, twist=-16, w2=1, gz=-.8), 'l'),
        (2.40, dict(pz=.40, crouch=.15, w2=.3)),
        (2.75, dict(pz=.56, px=.20, py=.36, crouch=0, bend=3, side=0, twist=-4, hy=-4, hp=4, hipx=0, w2=0, w3=1, gx=0, gz=0, hr=6)),
        (3.05, dict(w3=1, pz=.55, bend=-2)),
        (3.16, dict(pz=.66, bend=-6, hp=-2), 'o'), (3.28, dict(pz=.50, bend=10, hp=8, crouch=.03), 'i'), (3.42, dict(pz=.66, bend=-6, hp=-2, crouch=0), 'o'), (3.54, dict(pz=.50, bend=10, hp=8, crouch=.03, w3=.3, lt=2), 'i'), (3.80, dict(lt=3, px=.33, pz=.70)), (T - .001, dict(lt=4)),
        (4.05, dict(pz=zl + .02, px=.365, py=.19, z=.05, frp=28, flp=28, bend=-3, hp=-15, hy=-12, hr=0, w3=0, lt=4, crouch=-.01, gx=.5, gz=.7, pg=0)), (3.60, dict(z=0, frp=0, flp=0)), (4.2, dict(pg=0)), (4.3, dict(pg=1, pz=zl), 'o')], loop=T, w2=.14, w3=.35, crouch=.3, bend=.35, hp=.4, twist=.3, gz=.35, px=.4, py=.4)
    px, py, pz, hl, on, lt, w, w2, w3, pg = _pop(k, 'px', 'py', 'pz', 'hl', 'on', 'lt', 'w', 'w2', 'w3', 'pg')
    m = _mood(c, w, eo=0, arc=1, mc=1.05, mo=0, mw=1., bh=.5, bd=.6); base = lambda n: m.get(n, k.get(n, c.face.get(n, POSE[n])))
    for ww, ex in ((w2, dict(eo=1.3, mo=.8, mc=-.1, mw=.7, bh=1.5, ba=10, arc=0)), (w3, dict(eo=.50, mo=0, mc=-.35, mw=.7, bh=0, ba=6))):
        for n, v in ex.items(): m[n] = lerp(base(n), v, ww)
    k.update(m); k.update(rex=1, rey=-.2, rez=-.3, lex=-1, ley=-.2, lez=-.3, swayf=osc(c.t, 1.9, 0, .15))
    k['side'] += osc(c.t, .42, 0, 1.2) * hl * (1 - ramp(u, .7, .9)); bn = _bones(c, k); W = _wf(c, k); P = V(px, py, pz); i3 = len(bn.C) // 3
    hipR = bn.C[i3] + bn.Ms[i3] @ V(.205, .04, .01); hipL = bn.C[i3] + bn.Ms[i3] @ V(-.205, .04, .01); g = lambda v: _inv(k, v)
    wig = V(.008 * math.sin(c.t * 15), 0, .006 * math.sin(c.t * 19)) * (u < .75)
    GR = lerp(hipR, g(P + V(.040, .025, -.008) + wig), hl); LP = [g(V(-.300, .172, zl - .01)), hipL, g(P + V(-.105, .02, -.012)), g(V(-.37, .16, .62)), g(V(-.300, .172, zl - .01))]; j = int(min(max(lt, 0), 3.999)); GL = lerp(LP[j], LP[j + 1], ease(lt - j)); a2 = max(1 - abs(lt - 2), 0)
    f = c.fig(armL=_armW(c, k, bn, W, -1, GL), armR=_armW(c, k, bn, W, 1, GR), **k)
    # 绳子和杆
    pull = .018 * hl * (u < .8 or u > 4.0) + .012 * math.sin(c.t * 9) * math.exp(-max(u - 1.62, 0) * 4) * (u > 1.62); xs = np.linspace(-.53, .53, 13)
    zz = zl - .022 * (1 - (xs / .53)**2) - pull * np.exp(-((xs - .33) / .16)**2) - .010 * np.exp(-((xs + .30) / .14)**2); tube(b, np.stack([c.W(x, .18, z) for x, z in zip(xs, zz)]), .0060, WHITE, m=6)
    for sd in (-1, 1): cyl(b, c.W(sd * .53, .18, 0), c.W(sd * .53, .18, zl + .06), .015, WOOD, m=9); cyl(b, c.W(sd * .53, .18, .0), c.W(sd * .53, .18, .02), .055, WOOD * .8, m=12)
    wind = .10 + .14 * math.sin(c.t * 1.7) + .06 * math.sin(c.t * 3.9); X = c.R(4 * math.sin(c.t * 1.3)); _tee(b, c.W(-.405, .182, zl - .030), X, lerp(srgb('#F0E6D2'), c.col, .25), c.t, wind, 1.12, c.col * .8)
    for x in (-.445, -.365): rbox(b, c.W(x, .188, zl - .022), c.M, V(.016, .026, .050), srgb('#E3B45C'), r=.005)
    # 手里那条毛巾: 抖的时候甩开
    sh = math.exp(-((u - 3.24) / .10)**2) + math.exp(-((u - 3.50) / .10)**2); drop = ramp(u, 1.66, 1.9) * (1 - ramp(u, 2.10, 2.3)); Mt = c.R(-10 * drop - 5 * sh) @ ry(26 * drop); top = c.W(P - V(0, 0, .018))
    _cloth(b, top + V(0, 0, .0), Mt, .235, .27, c.col, c.t * (1 + 1.2 * drop), wind * .8 * (1 - a2) + 1.0 * sh - .5 * drop, .016 + .045 * sh + .03 * drop); q = top - V(0, 0, .0)
    if c.lod < 2:
        if pg > .5:
            for x in (-.07,): rbox(b, c.W(P + V(x, .010, -.004)), c.M, V(.016, .026, .050), srgb('#E3B45C'), r=.005)
        elif 1.6 < u < 2.5: v = (u - 1.62) / .55; zp = zl + .55 * v - 1.5 * v * v; rbox(b, c.W(.285 - .10 * v, .20 + .14 * v, zp), c.M @ ry(700 * v), V(.016, .026, .050), srgb('#E3B45C'), r=.005) if zp > .02 else None
        if sh > .1: drops(b, c.W(P - V(0, -.05, .22)), c.t, 6, spread=.20, up=.10, r=.013, period=.45)


# ================================================================ 11 搬家
@act('box_move')
def box_move(c):
    """背上摞三个箱子，一步一晃；走两步蹲一下往上一颠，箱子各自跳一下"""
    b = c.buf; T = 3.4; u = c.t % T; ph = 2 * min(u / 2.35, 1) if u < 2.35 else 2.0
    k = walk(ph, cyc=.34, lift=.075, arm=0, bob=.022, heavy=.75, width=.095); st = ramp(u, 2.3, 2.5) * (1 - ramp(u, 3.2, 3.4))
    e = _keys(c.t, [(0, dict(dz=0, dc=0, db=0, sq=0, hp=0, j=0, w=0)), (2.35, dict(dz=0, dc=0, db=0, w=.2)), (2.68, dict(dc=.085, db=7, sq=.02, hp=8, w=1, j=0, dz=0)), (2.86, dict(dz=.045, dc=-.01, db=-5, sq=-.02, hp=-6, j=1, w=1), 'o'), (3.02, dict(dz=0, dc=.045, db=3, sq=.02, hp=2, j=0), 'i'), (3.25, dict(dc=0, db=0, sq=0, hp=0, w=0))], loop=T, hp=.35, sq=.3, w=.5)
    sw = math.sin(2 * math.pi * (ph + .05)); k.update(z=e['dz'], crouch=k['crouch'] + .02 + e['dc'], bend=27 + e['db'], hip=7, hp=-13 + e['hp'] + k['hp'], hy=osc(c.t, T, .1, 7), hr=-3 * sw, side=5.5 * sw, hipx=.030 * sw, sq=e['sq'], slump=.15, swayf=.35 + .1 * sw)
    k.update(_mood(c, .3 + .7 * e['w'], eo=lerp(.9, .0, e['w']), arc=-.7, ba=-14, mc=-.5, mo=.35, mw=1.15, teeth=2.2, bh=-.4)); k.update(lex=-1, ley=-.5, lez=.1, rex=1, rey=-.5, rez=.1)
    bn = _bones(c, k); m = len(bn.C) // 2; Mt = bn.Ms[m]; s1 = V(.60, .32, .33); c1 = bn.C[m] + Mt @ V(0, -.175 - s1[1] / 2, .0 + .012 * e['j'])
    hd = lambda sd: c1 + Mt @ V(sd * (s1[0] / 2 + .018), .055, -s1[2] / 2 + .025); _hold(c, k, L=hd(-1), R=hd(1), bn=bn); f = c.fig(**k)
    M = f.Rg @ Mt; p = f.W(c1); carton(b, p, M, s1, col=CARD); lg = math.sin(2 * math.pi * (ph - .06)); lg2 = math.sin(2 * math.pi * (ph - .14))
    # 上面两个慢半拍晃
    M2 = M @ rx(-14) @ ry(3.5 * lg) @ rz(7); s2 = V(.54, .29, .26); q = p + M @ V(.045 + .014 * lg, .0, s1[2] / 2 + .004 + .030 * e['j']); p2 = q + M2 @ V(0, 0, s2[2] / 2); carton(b, p2, M2, s2, col=lerp(CARD, WHITE, .28))
    M3 = M2 @ rx(-6) @ ry(5 * lg2) @ rz(-16); s3 = V(.38, .25, .20); q = p2 + M2 @ V(-.055 + .020 * lg2, 0, s2[2] / 2 + .004 + .045 * e['j']); p3 = q + M3 @ V(0, 0, s3[2] / 2); carton(b, p3, M3, s3, col=c.col, tape=c.lod < 2)
    # 顶上一小盆仙人掌
    q = p3 + M3 @ V(-.03, .02, s3[2] / 2 + .05 * e['j']); M4 = M3 @ ry(6 * lg2); lathe(b, q, M4, [(0, 0), (0, .042), (.07, .056), (.075, .060), (.085, .060), (.085, 0)], srgb('#E8E2D4'), m=14); g = srgb('#6FA45A')
    ell(b, q + M4 @ V(0, 0, .135), M4, V(.046, .042, .072), g, n=9, m=12)
    if c.lod < 2:
        tube(b, np.array([q + M4 @ V(*v) for v in ((.035, 0, .115), (.078, 0, .12), (.082, 0, .165))]), .018, g, m=8); tube(b, np.array([q + M4 @ V(*v) for v in ((-.035, 0, .135), (-.070, 0, .14), (-.074, 0, .175))]), .016, g, m=8); ell(b, q + M4 @ V(.0, .005, .212), M4, V(.022, .022, .016), srgb('#F3B6C4'), n=6, m=9)
        for i in range(3): v = (c.t * 1.1 + i / 3) % 1; sd = (-1, 1, -1)[i]; ell(b, f.hc + f.Mh @ V(sd * (.20 + .12 * v), .14, .16 + .10 * v - .22 * v * v), np.eye(3), V(.013, .013, .019) * math.sin(math.pi * min(v * 1.2, 1))**.5 + 1e-4, V(.75, .88, 1), n=6, m=7, rough=.1)


# ================================================================ 12 拎着外卖
@act('takeout')
def takeout(c):
    """一路颠着小步，忍不住把袋子提起来闻一口，香得踮脚扭两下，再接着走"""
    b = c.buf; T = 4.2; u = c.t % T; n = 3; ph = n * u / 2.3 if u < 2.3 else float(n)
    k = walk(ph, cyc=.46, lift=.085, arm=.10, bob=.030); wk = 1 - ramp(u, 2.15, 2.4) + ramp(u, 4.0, 4.2)
    e = _keys(c.t, [(0, dict(up=0, w=0, hp=0, hy=0, hr=0, bend=0, side=0, z=0, sq=0, cr=0, tp=0)), (2.05, dict(up=0, w=0, hy=0, hp=0)), (2.50, dict(up=1, hy=-20, hp=13, hr=-6, bend=7, side=5, cr=.02, w=.2)), (2.72, dict(sq=-.035, hp=5, w=1, bend=4)), (2.88, dict(sq=.01, hp=12, bend=8)), (3.08, dict(sq=-.04, hp=2, w=1, up=1, bend=2, tp=0)),
                    (3.30, dict(hp=-12, hy=6, hr=9, bend=-5, side=-6, z=.035, tp=1, cr=-.01, sq=0, up=.75)), (3.50, dict(hr=-9, side=6)), (3.70, dict(hr=8, side=-5, w=1, tp=1, z=.035)), (3.95, dict(tp=0, z=0, cr=.02, up=.1, w=.3, hp=0, hy=0)), (4.1, dict(cr=0, hr=0, side=0, up=0))], loop=T, z=.3, sq=.25, bend=.45, side=.45, hr=.45)
    a = e['up']; s = math.sin(2 * math.pi * ph + .6)
    for q in ('l', 'r'): k['f' + q + 'p'] = lerp(k['f' + q + 'p'], 24, e['tp']); k['f' + q + 'y'] = lerp(k['f' + q + 'y'], 0, e['tp']); k['f' + q + 'z'] = lerp(k['f' + q + 'z'], 0, e['tp'])
    k.update(z=e['z'] + .012 * abs(s) * wk, bend=k['bend'] * wk + e['bend'], side=k['side'] * 1.3 * wk + e['side'], hp=k['hp'] + e['hp'], hy=e['hy'] + 6 * wk * math.sin(math.pi * ph), hr=e['hr'] + 5 * s * wk, crouch=k['crouch'] * wk + e['cr'], sq=e['sq'], hipx=.02 * math.sin(2 * math.pi * (ph + .05)) * wk + .02 * math.sin((u - 3.2) * 15) * e['tp'])
    k.update(_mood(c, e['w'], eo=0, arc=1, mc=1., mo=.18, mw=.9, bh=.7, blush=.85)); k.update(rex=1, rey=-.3, rez=-.35, lex=-1, ley=-.3, lez=-.4)
    HR = lerp(V(.285, .045 - .07 * s * wk, .40 + .015 * abs(s)), V(.225, .325, .635), ease(a)); HL = lerp(V(-.255, .16 + .05 * s * wk, .43), V(-.27, .20, .50), a); _hold(c, k, L=HL, R=HR); f = c.fig(**k)
    sw = 11 * math.sin(2 * math.pi * ph - .3) * wk + 5 * math.sin(c.t * 6) * (1 - wk) * .6; M = f.Rg @ rz(20 - 25 * a) @ rx(sw) @ ry(4 * math.sin(2 * math.pi * ph + 1) * wk); p = f.hR - V(0, 0, .015); sz = V(.235, .160, .205); hd = .095
    bag(b, p, M, sz, srgb('#F4F0E6'), hd); cb = p - M[:, 2] * (hd + sz[2] / 2); rbox(b, cb - M[:, 2] * .015, M, V(sz[0] * 1.012, sz[1] * 1.012, .060), c.col, r=.029)
    if c.lod < 2:
        rbox(b, cb + M[:, 2] * .100, M, V(.165, .105, .045), CARD, r=.012); rbox(b, cb + M[:, 2] * .123, M, V(.175, .115, .012), WHITE, r=.005)   # 冒头的饭盒
        for d in (-.006, .010): cyl(b, cb + M @ V(-.075, .02 + d, .04), cb + M @ V(-.11 + d, .03 + d * 2, .20), .0055, WOOD, m=6)
        puff(b, cb + M[:, 2] * .14 + f.Rg @ V(.085, .02, 0), c.t * 1.3, .75 + .5 * a, n=3, h=.20, r=.020, emit=.1)
    # 左手奶茶
    q = f.hL + f.Rg @ V(-.0, .055, .030); Mc = f.Rg @ rx(6 * s * wk) @ ry(-4); lathe(b, q, Mc, [(-.075, 0), (-.075, .034), (-.070, .038), (.045, .047), (.047, .051), (.055, .051), (.060, .044), (.075, .026), (.080, 0)], np.array([srgb('#8A5A3A')] * 3 + [srgb('#D9B48A')] + [WHITE] * 5), m=16, rough=.3)
    tube(b, np.stack([q + Mc @ V(.0, .0, .07), q + Mc @ V(.018, -.01, .150)]), .0085, c.col, m=7)


# ================================================================ 13 拖行李箱
@act('suitcase_drag')
def suitcase_drag(c):
    """拖着大箱子走，轮子卡住，人被拽得往后一仰 -> 回头瞪一眼 -> 使劲扽，扽一下、扽两下，蹦出来，踉跄两步"""
    b = c.buf; T = 4.0; u = c.t % T
    ph = np.interp(u, [0, 1.45, 2.88, 3.35, 4.0], [0, 2, 2, 3, 4])
    k = walk(ph, cyc=.44, lift=.075, arm=.12, bob=.024, heavy=.25); wk = float(1 - ramp(u, 1.38, 1.5) * (1 - ramp(u, 2.88, 3.0)))
    e = _keys(c.t, [(0, dict(b=11, side=-4, hy=6, hp=0, hr=0, y=0, cr=0, tw=0, w=0, w2=0, lx=0, sz=0, st=0)), (1.42, dict(b=12, y=0, hy=6, tw=0, w=0, cr=0)), (1.56, dict(b=-13, y=-.03, hp=8, w=1, cr=.02, side=3), 'o'), (1.85, dict(b=2, hy=-52, tw=-24, hp=6, w=.0, w2=.8, cr=.01, side=2)), (2.15, dict(hy=-50, tw=-24, w2=1, b=4, y=-.01)),
                    (2.32, dict(b=30, y=.05, hy=-8, tw=6, cr=.07, hp=-8, w2=0, w=0, st=1, side=-9), 'i'), (2.50, dict(b=14, y=.0, cr=.03)), (2.66, dict(b=33, y=.065, cr=.08, st=1, hp=-10), 'i'), (2.80, dict(b=24, y=.03, cr=.06)), (2.92, dict(b=30, y=.05, w=0, st=1, sz=0)),
                    (3.06, dict(sz=.10, b=24, y=.06, w=1, st=0, cr=0, hp=-4), 'o'), (3.24, dict(sz=0, b=-4, side=4), 'i'), (3.34, dict(sz=.03)), (3.44, dict(sz=0)), (3.75, dict(b=11, y=0, side=-4, hy=6, hp=0, w=0, tw=0))], loop=T, st=.16, hp=.16, w2=.3, w=.12, side=.18, y=.3)
    k.update(y=e['y'], bend=e['b'] + 2 * wk * math.sin(4 * math.pi * ph), hip=max(e['b'], 0) * .25, side=e['side'] + k['side'] * .6 * wk, hy=e['hy'], hp=e['hp'], twist=e['tw'] + k['twist'] * wk * .5 - 6, crouch=k['crouch'] + e['cr'], hipx=-.02 + k['hipx'] * wk)
    m = _mood(c, e['w'], eo=1.3, mo=.6, mc=-.2, bh=1.3, mw=.7); base = lambda n: m.get(n, k.get(n, c.face.get(n, POSE[n])))
    for ww, ex in ((e['w2'], dict(eo=.62, ba=-16, bh=-.5, mc=-.55, mo=0, mw=.7, gx=.6, gz=-.4)), (e['st'], dict(eo=0, arc=-.7, ba=-20, bh=-.6, mc=-.5, mo=.4, teeth=2.4, mw=1.15))):
        for n, v in ex.items(): m[n] = lerp(base(n), v, ww)
    k.update(m); k.update(rex=1, rey=-.7, rez=.1, lex=-.9, ley=-.7, lez=-.2, swayf=-.3 * wk)
    # 箱子: 轮子着地点不动，靠手牵着歪
    stuck = 1 - wk; jig = .006 * math.sin(ph * 40) * wk + .010 * math.sin(c.t * 42) * e['st']; yp = -.17; til = 33 + 4 * math.sin(4 * math.pi * ph) * wk - 5 * e['b'] / 30 * stuck; Ms = rz(3 * math.sin(2 * math.pi * ph) * wk) @ rx(til); w0 = V(.385, yp, .032 + e['sz'] + abs(jig)); L = .52
    G = w0 + Ms @ V(0, 0, L); HR = G; k['lx'] = -.25 - .05 * e['st']; _hold(c, k, R=HR, ground=True); f = c.fig(**k); W = lambda *v: c.W(w0 + Ms @ V(*v)); M = c.M @ Ms; col = c.col
    rbox(b, W(0, .0, .218), M, V(.300, .185, .360), col, r=.050, rough=.35)
    for x in (-.085, 0, .085): tube(b, np.array([W(x, -.093, z) for z in (.08, .218, .355)]), .0085, col * .82, m=6, rough=.35); tube(b, np.array([W(x, .093, z) for z in (.08, .218, .355)]), .0085, col * .82, m=6, rough=.35)
    for x in (-.060, .060): tube(b, np.array([W(x, 0, .39), W(x, 0, L)]), .0085, METAL, m=6, rough=.3)
    tube(b, np.array([W(-.066, 0, L), W(.066, 0, L)]), .017, DARK, m=8)
    for x in (-.10, .10): cyl(b, W(x - .015, .0, .0), W(x + .015, .0, .0), .032, DARK, m=12); rbox(b, W(x, .0, .032), M, V(.045, .05, .03), DARK, r=.01)
    if c.lod < 2:
        for x, z, r, cc in ((.055, .27, .038, '#F2C14A'), (-.055, .16, .032, '#EFEAF7'), (.040, .13, .026, '#8EC5D8')): cyl(b, W(x, -.090, z), W(x, -.1035, z), r, srgb(cc), m=14, bev=.05); cyl(b, W(x, .090, z), W(x, .1035, z), r, srgb(cc), m=14, bev=.05)
    ell(b, c.W(.385, yp + .10, .0), c.M, V(.085, .042, .030 * stuck + .002), srgb('#8C8F98'), n=7, m=12)   # 卡住轮子的石头
    if c.lod < 2 and e['st'] > .3: drops(b, f.hc + V(0, 0, .17), c.t, 3, spread=.24, up=.09, r=.013, period=.6)


# ================================================================ 14 爬山
@act('hike')
def hike(c):
    """拄着杖一蹬两蹬上了大石头，举杖挺胸 -> 脚下一出溜滑回来 -> 喘口气，重来"""
    b = c.buf; T = 4.8; u = c.t % T
    if not any(e[0] == 'pack' for e in c.lk['extra']): c.lk = dict(c.lk, extra=(*c.lk['extra'], ('pack', c.col)))
    H = .165; k = _keys(c.t, [
        # 根位置、两只脚、杖尖都用站位坐标
        (0, dict(y=-.15, z=0, Lx=-.095, Ly=.10, Lz=H, Lp=-6, Rx=.090, Ry=-.17, Rz=0, Rp=8, bend=24, hip=8, hp=-8, hy=0, hr=0, side=0, crouch=.055, hipx=-.01, hipy=.03, tx=.30, ty=.10, tz=0, gx_=.275, gy_=.14, gz_=.52, lh=0, w=0, w2=0, w3=0, sq=0, twist=0)),
        (.30, dict(crouch=.09, bend=29, hp=-2, sq=.015)), (.55, dict(crouch=.045, bend=21, hp=-10, sq=0)), (.85, dict(crouch=.10, bend=32, hp=-2, sq=.02, w3=1, y=-.15, z=0, Rp=8, Ry=-.17, Rz=0)),
        (1.18, dict(y=.05, z=.115, crouch=.01, bend=20, hp=-10, sq=-.02, Ry=-.10, Rz=.09, Rp=28, w3=1, hipy=.02), 's'),
        (1.48, dict(y=.10, z=H, crouch=.045, Ry=.11, Rz=H, Rp=0, bend=10, hp=-4, hipy=0, hip=0, w3=.3, Lp=0)),
        (1.62, dict(tx=.30, ty=.10, tz=0, gz_=.62, gx_=.29, gy_=.20)),
        (1.95, dict(crouch=-.015, bend=-9, hp=-10, hy=-10, gx_=.37, gy_=.12, gz_=1.10, tx=.50, ty=.16, tz=.50, w=1, w3=0, lh=1, side=3, y=.09, sq=-.015), 'b'),
        (2.35, dict(hy=12, side=-3, hr=5, gz_=1.07, w=1)), (2.70, dict(hy=-4, side=2, hr=-3, gz_=1.10, w=1, lh=1, bend=-9, y=.09, z=H, Ly=.10, Lz=H, Ry=.11, Rz=H, crouch=-.01)),
        (2.84, dict(side=-12, w=0, w2=1, Lp=-30, Ly=.17, Lz=H + .03, bend=-14, hp=6, lh=2, gx_=.42, gz_=.88, tx=.75, tz=.55, ty=.15), 'o'),
        (3.02, dict(side=11, bend=12, Rp=24, y=.03, z=.13, gz_=.95, tx=.62, tz=.40, Ry=.06)),
        (3.24, dict(y=-.17, z=0, Ry=-.17, Rz=0, Rp=0, crouch=.12, bend=30, side=0, hp=10, Ly=.10, Lz=H, Lp=-6, w2=1, sq=.05, gx_=.30, gy_=.14, gz_=.50, tx=.32, ty=.10, tz=.06, lh=3), 'i'),
        (3.34, dict(tz=0, tx=.30)), (3.55, dict(crouch=.04, bend=18, w2=0, hp=8, sq=-.01, lh=3, hip=6)), (3.85, dict(bend=26, hp=16, crouch=.07, w=0)), (4.15, dict(bend=17, hp=2, crouch=.04, lh=3)), (4.55, dict(bend=24, hp=-8, crouch=.055, y=-.15)), (T - .001, dict(lh=3))], loop=T, lh=.42, w=.4, w2=.12, w3=.35, side=.2, Lp=.14, Rp=.2, hp=.3, gx_=.35, tx=.4, tz=.4, ty=.4, gz_=.35, hr=.4, sq=.3)
    Lx, Ly, Lz, Lp, Rx, Ry, Rz, Rp, tx, ty, tz, gx_, gy_, gz_, lh, w, w2, w3 = _pop(k, 'Lx', 'Ly', 'Lz', 'Lp', 'Rx', 'Ry', 'Rz', 'Rp', 'tx', 'ty', 'tz', 'gx_', 'gy_', 'gz_', 'lh', 'w', 'w2', 'w3')
    k.update(flx=Lx, fly=Ly - k['y'], flz=Lz - k['z'], flp=Lp, frx=Rx, fry=Ry - k['y'], frz=Rz - k['z'], frp=Rp)
    m = {}; base = lambda n: m.get(n, c.face.get(n, POSE[n])); pant = .28 + .22 * math.sin(c.t * 11)
    for ww, ex in ((w3, dict(eo=0, arc=-.7, ba=-18, mc=-.4, mo=.35, teeth=2.2, bh=-.5)), (w, dict(eo=0, arc=1, mc=1, mo=.9, mw=1.15, teeth=.8, bh=.8)), (w2, dict(eo=1.3, mo=.9, mc=-.3, mw=.8, bh=1.5, ba=12)), (ramp(u, 3.5, 3.7) * (1 - ramp(u, 4.4, 4.6)), dict(eo=.8, mo=pant, mc=-.1, mw=.7, ba=12))):
        for n, v in ex.items(): m[n] = lerp(base(n), v, min(max(ww, 0), 1))
    k.update(m); k.update(rex=1, rey=-.3, rez=-.3, lex=-1, ley=-.4, lez=-.1, swayf=osc(c.t, 1.4, 0, .15))
    bn = _bones(c, k); W = _wf(c, k); i3 = len(bn.C) // 3; knee = _inv(k, V(-.125, .085, .335)); hip = bn.C[i3] + bn.Ms[i3] @ V(-.215, .03, .02); out = V(-.46, .05, .72); LP = [knee, hip, out, knee]; j = int(min(max(lh, 0), 2.999)); GL = lerp(LP[j], LP[j + 1], ease(lh - j))
    GR = _inv(k, V(gx_, gy_, gz_)); f = c.fig(armL=_armW(c, k, bn, W, -1, GL), armR=_armW(c, k, bn, W, 1, GR), **k)
    tip = c.W(tx, ty, tz); d = norm(f.hR - tip); e = tip + d * .84; tube(b, np.stack([tip, tip + d * .42, e]), np.array([.011, .014, .017]), WOOD, m=8); ell(b, e, np.eye(3), V(.024, .024, .024), WOOD * .8, n=7, m=10)
    if c.lod < 2: torus(b, f.hR + d * .055, np.stack([norm(np.cross(d, V(1, .2, 0))), np.cross(d, norm(np.cross(d, V(1, .2, 0)))), d], 1), .019, .006, c.col, n=12, m=6)
    # 石头: 顶上平的
    for x, y, r, h, s, cc in ((-.01, .19, .285, H, .4, '#8E929C'), (.33, .30, .13, .075, 1.7, '#7F838E'), (-.31, .24, .10, .055, 3.1, '#9A9EA8')):
        nr = 9; nn = 26 if c.lod < 2 else 14; a = np.linspace(0, 2 * math.pi, nn, endpoint=False); wob = 1 + .07 * np.sin(a * 2 + s) + .05 * np.sin(a * 3 + s * 2) + .02 * np.sin(a * 5 + s); v = np.linspace(0, 1, nr); pr = [(1.06 * math.cos(q * math.pi / 2)**.32 if q < 1 else 0., h * math.sin(q * math.pi / 2)**.9) for q in v]
        P = np.concatenate([np.stack([x + r * R0 * wob * np.cos(a), y + r * .86 * R0 * wob * np.sin(a), np.full(nn, z)], 1) for R0, z in pr]); b.add(c.pos + (P * c.scale) @ c.M.T, grid_faces(nr, nn), srgb(cc), rough=.7)
    if c.lod < 2:
        for i in range(4):   # 出溜时蹭起的土
            v = (u - 3.18 - .02 * i) / .5
            if 0 < v < 1: ell(b, c.W(-.12 + .08 * i, -.10 - .14 * v, .03 + .06 * v), np.eye(3), V(1, 1, .8) * .038 * math.sin(math.pi * v)**.7, srgb('#D8D2C6'), n=6, m=8)
        if .1 < u < 1.4: drops(b, f.hc + V(0, 0, .16), c.t, 2, spread=.24, up=.09, r=.013, period=.6)


# ================================================================ 15 扔纸飞机
def _plane(b, p, M, s, col, keel):
    """纸飞机。M 的 y 是机头方向"""
    q = lambda x, y, z: p + M @ (V(x, y, z) * s)
    for sd in (-1, 1):
        for pts, cc in (((q(0, .56, 0), q(sd * .40, -.42, .06), q(sd * .035, -.42, .01), q(sd * .004, .30, .0)), col), ((q(0, .56, 0), q(sd * .035, -.42, .01), q(0, -.42, -.20), q(0, .40, -.045)), keel)):
            P = np.array(pts); n = norm(np.cross(P[1] - P[0], P[2] - P[0])) * .006 * s; b.add(np.concatenate([P + n, P - n]), np.array([[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]]), cc, rough=.6)


@act('paper_plane')
def paper_plane(c):
    """眯一只眼瞄准 -> 抡圆了扔 -> 飞机绕头一圈，从后面回来扎在自己脑门顶上 -> 抬眼一看，摘下来再扔"""
    b = c.buf; T = 4.2; u = c.t % T
    k = _keys(c.t, [
        (0, dict(twist=-6, bend=0, side=0, hp=-6, hy=0, hr=6, crouch=.0, hipy=0, x_=.325, y_=.20, z_=.74, lx=-.25, ly=.12, lz=.42, fly=.05, fry=-.05, flp=0, frp=0, frz=0, flz=0, w=1, w2=0, w3=0, gx=0, gz=.2, z=0, sq=0)),
        (.25, dict(y_=.26, z_=.76)), (.45, dict(y_=.17, w=1)), (.62, dict(y_=.27, z_=.75, w=1, twist=-6)),
        (.95, dict(twist=-34, bend=-11, x_=.36, y_=-.20, z_=.84, lx=-.30, ly=.30, lz=.62, crouch=.04, hipy=-.04, hy=26, fly=.09, flz=.05, w=.4, side=5)),
        (1.14, dict(twist=26, bend=20, x_=.20, y_=.36, z_=.74, lx=-.30, ly=-.14, lz=.36, crouch=.03, hipy=.05, hy=-14, hp=-12, flz=0, fly=.12, frp=30, w=0, side=-4, w3=1)),
        (1.35, dict(x_=.05, z_=.50, twist=30, bend=16)),
        (1.62, dict(twist=8, bend=-4, x_=.26, y_=.16, z_=.44, lx=-.26, ly=.12, lz=.42, hipy=0, fly=.03, frp=0, crouch=0, hy=-34, hp=-14, w3=1)),
        (1.95, dict(hy=10, hp=-20, bend=-8)), (2.25, dict(hy=44, hp=-14, twist=16, gx=-.8)), (2.52, dict(hy=20, hp=-6, gx=0, w3=.8, sq=0, bend=-3, w2=0)),
        (2.62, dict(sq=.07, hp=16, bend=9, w2=1, w3=0, hy=4, twist=0, crouch=.04, gz=0), 'o'),
        (2.82, dict(sq=-.02, hp=-3, bend=0, hy=0, crouch=0, w2=.6)), (3.10, dict(w2=.6, gz=1.6, sq=0, hr=-5, x_=.26, y_=.16, z_=.44)),
        (3.42, dict(x_=.115, y_=.09, z_=1.125, hr=-4, hp=4, w2=.4, gz=1.6, lx=-.25)), (3.55, dict(x_=.115, y_=.09, z_=1.125, gz=1.)),
        (3.95, dict(x_=.325, y_=.21, z_=.74, w2=0, hr=6, hp=-6, w=.6, gz=.2)), ], loop=T, twist=.33, bend=.33, crouch=.33, flz=.33, fly=.33, hy=.4, lx=.35, ly=.35, lz=.35, side=.33, w3=.14, frp=.16, hipy=.33, x_=.35, y_=.35, z_=.35, w2=.12, hr=.45)
    x_, y_, z_, w, w2, w3 = _pop(k, 'x_', 'y_', 'z_', 'w', 'w2', 'w3')
    m = _mood(c, w, eol=-1.05, eor=.0, arc=.6, mc=.4, mx=.7, mw=.6, mo=0, bd=.8); base = lambda n: m.get(n, k.get(n, c.face.get(n, POSE[n])))
    for ww, ex in ((w3, dict(eo=1.2, mo=.6, mc=.9, bh=1.1, mw=1.)), (w2, dict(eo=1.05, mo=.0, mc=-.35, mw=.55, bh=.9, ba=8))):
        for n, v in ex.items(): m[n] = lerp(base(n), v, ww)
    k.update(m); k.update(rex=1, rey=-.4, rez=-.1, lex=-1, ley=-.5, lez=-.2)
    bn = _bones(c, k); W = _wf(c, k); G = V(x_, y_, z_); f = c.fig(armR=_armW(c, k, bn, W, 1, G, out=.10), **k)
    s = .37; hold = f.W(G) + f.Rg @ V(0, .035, .045); Mh = f.Rg @ rx(-8); head = f.hc + f.Mh @ V(.05, -.03, f.hrs[2] * .985 / 1.) + V(0, 0, .055); Md = f.Rg @ f.Rg.T @ f.Mh @ rz(24) @ rx(24)
    if 1.10 <= u < 2.56:   # 绕头飞一圈: 右前出去，左边绕回，从脑后扎下来
        a = np.array([[.20, .42, .82], [.44, .52, 1.02], [.30, .60, 1.36], [-.20, .52, 1.50], [-.52, .10, 1.52], [-.38, -.38, 1.56], [.02, -.44, 1.50], [.05, -.20, 1.32]]); a[0] = _w2l(c, hold); a = np.concatenate([a, _w2l(c, head)[None]])
        def fly(q):
            q = min(max(q, 0), 1) * (len(a) - 1); i = min(int(q), len(a) - 2); r = q - i; P = lambda j: a[min(max(j, 0), len(a) - 1)]
            return .5 * (2 * P(i) + (P(i + 1) - P(i - 1)) * r + (2 * P(i - 1) - 5 * P(i) + 4 * P(i + 1) - P(i + 2)) * r * r + (3 * P(i) - P(i - 1) - 3 * P(i + 1) + P(i + 2)) * r**3)
        q = (u - 1.10) / 1.46; q = q + .10 * math.sin(2 * math.pi * q) / (2 * math.pi) * 2; p0 = fly(q); d = norm(fly(q + .02) - fly(q - .02)); d2 = fly(q + .05) - 2 * p0 + fly(q - .05); sx = norm(np.cross(d, V(0, 0, 1))); bank = np.clip(np.dot(d2, sx) * 9, -1, 1) * 48
        Mp = np.stack([sx, d, np.cross(sx, d)], 1) @ ry(bank); p, M = c.W(p0), c.M @ Mp
        if c.lod < 2:
            for i in range(1, 6): r = q - .045 * i; ell(b, c.W(fly(r)), np.eye(3), V(1, 1, 1) * .011 * (1 - i / 7) * (r > .01) + 1e-4, WHITE, n=5, m=6, emit=.3)
    elif u < 1.10: p, M = hold, Mh
    else:
        g = ramp(u, 3.46, 3.62); wob = 14 * math.sin((u - 2.56) * 26) * math.exp(-(u - 2.56) * 5); p = head * (1 - g) + hold * g; M = Md @ rx(wob) if g < .5 else Mh; 
        if 0 < g < 1: M = _orth(lerp(Md, Mh, g))
    _plane(b, p, M, s, lerp(PAPER, WHITE, .6), c.col)


def _w2l(c, p): return c.M.T @ (np.asarray(p) - c.pos) / c.scale


def _orth(M):
    y = norm(M[:, 1]); x = norm(M[:, 0] - y * np.dot(M[:, 0], y)); return np.stack([x, y, np.cross(x, y)], 1)
