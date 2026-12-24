"""小人和基本形体。全部用 numpy 现算网格，一帧一份，只由参数决定。
坐标: x 右, y 前, z 上（小人局部）。yaw 正 = 往左转。角度一律用度。"""
import math
import numpy as np
from config import SET
try: from numba import njit
except ImportError: njit = lambda **k: (lambda f: f)   # Blender 自带的 Python 没有 numba，慢一点，结果一样

R2 = math.pi / 180


def V(*a):
    return np.array(a, dtype=float)


def rx(a):  # 正 = 往前倾
    a *= R2; c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, s], [0, -s, c]])


def ry(a):  # 正 = 往右歪
    a *= R2; c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rz(a):  # 正 = 往左转
    a *= R2; c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def norm(v):
    return v / (np.linalg.norm(v) + 1e-9)


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    """a 到 b 之间从 0 平滑升到 1"""
    return smooth((t - a) / (b - a)) if b != a else float(t >= a)


def lerp(a, b, k):
    return a + (b - a) * k


def srgb(h):
    """'#rrggbb' -> 线性色"""
    h = h.lstrip('#'); c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


# ---------------------------------------------------------------- 网格缓冲
class Buf:
    """按材质攒网格。mat: clay 陶土 / glass 透明 / 其余见 scene.py"""

    def __init__(s):
        s.d = {}

    def add(s, P, F, col, rough=.62, emit=0.0, mat='clay'):
        d = s.d.setdefault(mat, dict(P=[], F=[], C=[], M=[], n=0))
        n = len(P)
        C = np.empty((n, 4)); C[:, :3] = col; C[:, 3] = 1
        M = np.empty((n, 3)); M[:, 0] = rough; M[:, 1] = emit; M[:, 2] = 0
        d['P'].append(P); d['F'].append(F + d['n']); d['C'].append(C); d['M'].append(M); d['n'] += n

    def pack(s):
        return {k: tuple(np.concatenate(d[c]) for c in 'PFCM') for k, d in s.d.items() if d['n']}


_FC = {}


def grid_faces(n, m, closed=True):
    k = (n, m, closed)
    if k not in _FC:
        i = np.arange(n - 1)[:, None] * m
        j = np.arange(m if closed else m - 1)[None]
        a = i + j; b = i + (j + 1) % m
        _FC[k] = np.stack([a, b, b + m, a + m], -1).reshape(-1, 4)
    return _FC[k]


def _loft(C, X, Y, m):
    a = 2 * math.pi * np.arange(m) / m; c = np.cos(a)[None, :, None]; s = np.sin(a)[None, :, None]
    return (C[:, None] + c * X[:, None] + s * Y[:, None]).reshape(-1, 3)


@njit(cache=True)
def _frames(P, hx, hy, hz):
    """沿路径的平行移动坐标架"""
    n = len(P); T = np.empty((n, 3)); X = np.empty((n, 3)); Y = np.empty((n, 3))
    for i in range(n):
        a = P[max(i - 1, 0)]; b = P[min(i + 1, n - 1)]
        d = b - a; T[i] = d / (math.sqrt((d * d).sum()) + 1e-9)
    x = np.array([hx, hy, hz]); x = x - T[0] * (x * T[0]).sum()
    l = math.sqrt((x * x).sum())
    if l < 1e-4:
        x = np.array([0.3, 0.9, 0.2]); x = x - T[0] * (x * T[0]).sum(); l = math.sqrt((x * x).sum())
    x = x / l
    for i in range(n):
        x = x - T[i] * (x * T[i]).sum(); x = x / (math.sqrt((x * x).sum()) + 1e-9)
        X[i] = x; Y[i] = np.cross(T[i], x)
    return T, X, Y


def loft(buf, C, X, Y, m, col, **k):
    """一串椭圆截面连成的面。X、Y 是带长度的截面轴"""
    P = _loft(np.ascontiguousarray(C, float), np.ascontiguousarray(X, float), np.ascontiguousarray(Y, float), m)
    if isinstance(col, np.ndarray) and col.ndim == 2:
        col = np.repeat(col, m, 0)
    buf.add(P, grid_faces(len(C), m), col, **k)
    return P


def tube(buf, path, r, col, m=10, flat=1.0, hint=(1, 0, 0), cap=3, col_fn=None, **k):
    """圆头管子。r 数字或逐点数组。flat<1 压扁（hint 方向保持宽）"""
    path = np.ascontiguousarray(path, float); n = len(path)
    r = np.broadcast_to(np.asarray(r, float), (n,)).copy()
    T, X, Y = _frames(path, *map(float, hint))
    if cap:
        a = np.linspace(0, math.pi / 2, cap + 1)[:-1]
        c0 = path[0] - T[0] * r[0] * np.cos(a)[:, None] * min(flat * 1.2, 1); r0 = np.maximum(r[0] * np.sin(a), 1e-4)
        c1 = (path[-1] + T[-1] * r[-1] * np.cos(a)[:, None] * min(flat * 1.2, 1))[::-1]; r1 = np.maximum(r[-1] * np.sin(a), 1e-4)[::-1]
        path = np.concatenate([c0, path, c1]); r = np.concatenate([r0, r, r1])
        X = np.concatenate([np.repeat(X[:1], cap, 0), X, np.repeat(X[-1:], cap, 0)])
        Y = np.concatenate([np.repeat(Y[:1], cap, 0), Y, np.repeat(Y[-1:], cap, 0)])
    if col_fn is not None:
        col = col_fn(np.linspace(0, 1, len(path)))
    return loft(buf, path, X * r[:, None], Y * r[:, None] * flat, m, col, **k)


def ell(buf, c, M, rad, col, n=9, m=14, **k):
    """椭球。M 3x3 朝向, rad 三个半轴"""
    v = np.linspace(0, math.pi, n); s = np.maximum(np.sin(v), 1e-4)[:, None]
    M = np.asarray(M, float)
    C = np.asarray(c, float) + np.cos(v)[:, None] * M[:, 2] * rad[2]
    return loft(buf, C, s * M[:, 0] * rad[0], s * M[:, 1] * rad[1], m, col, **k)


def lathe(buf, c, M, prof, col, m=20, **k):
    """回转体。prof: [(z, r), ...]，两头要封就让 r 到 0"""
    pr = np.asarray(prof, float); M = np.asarray(M, float)
    r = np.maximum(pr[:, 1], 1e-4)[:, None]
    return loft(buf, np.asarray(c, float) + pr[:, :1] * M[:, 2], r * M[:, 0], r * M[:, 1], m, col, **k)


def cyl(buf, a, b, r, col, r2=None, m=14, bev=.12, **k):
    a = np.asarray(a, float); b = np.asarray(b, float); d = b - a; L = np.linalg.norm(d) + 1e-9
    z = d / L; x = norm(np.cross(z, V(.13, .97, .2))); y = np.cross(z, x)
    r2 = r if r2 is None else r2; e = min(bev * max(r, r2), L * .3)
    return lathe(buf, a, np.stack([x, y, z], 1), [(0, 0), (0, max(r - e, 0)), (e * .3, r - e * .3), (e, r), (L - e, r2), (L - e * .3, r2 - e * .3), (L, max(r2 - e, 0)), (L, 0)], col, m=m, **k)


def rbox(buf, c, M, size, col, r=.02, q=3, **k):
    """圆角盒子。c 中心, size 三边全长"""
    M = np.asarray(M, float); h = np.asarray(size, float) / 2; r = min(r, h.min() * .98)
    a = np.linspace(0, math.pi / 2, q + 1)
    ang = np.concatenate([a, a + math.pi / 2, a + math.pi, a + 1.5 * math.pi])
    sx = np.repeat([1, -1, -1, 1], q + 1); sy = np.repeat([1, 1, -1, -1], q + 1)
    v = np.linspace(-math.pi / 2, math.pi / 2, 2 * (q + 1)); sz = np.repeat([-1, 1], q + 1)
    v = np.concatenate([np.linspace(-math.pi / 2, 0, q + 1), np.linspace(0, math.pi / 2, q + 1)])
    rows = []
    rows.append(np.stack([np.zeros(len(ang)), np.zeros(len(ang)), np.full(len(ang), -h[2])], -1))
    for z, s in zip(v, sz):
        cr = r * math.cos(z)
        rows.append(np.stack([sx * (h[0] - r) + cr * np.cos(ang), sy * (h[1] - r) + cr * np.sin(ang), np.full(len(ang), s * (h[2] - r) + r * math.sin(z))], -1))
    rows.append(np.stack([np.zeros(len(ang)), np.zeros(len(ang)), np.full(len(ang), h[2])], -1))
    P = np.concatenate(rows) @ M.T + np.asarray(c, float)
    buf.add(P, grid_faces(len(rows), len(ang)), col, **k)
    return P


def torus(buf, c, M, R, r, col, n=22, m=9, a0=0, a1=360, flat=1.0, **k):
    M = np.asarray(M, float); full = abs(a1 - a0) >= 360
    a = np.linspace(a0, a1, n + 1) * R2
    pts = np.asarray(c, float) + R * (np.cos(a)[:, None] * M[:, 0] + np.sin(a)[:, None] * M[:, 1])
    X = (np.cos(a)[:, None] * M[:, 0] + np.sin(a)[:, None] * M[:, 1]) * r
    Y = np.repeat(M[:, 2][None], n + 1, 0) * r * flat
    if full:
        return loft(buf, pts, X, Y, m, col, **k)
    return tube(buf, pts, r, col, m=m, flat=flat, hint=M[:, 2], **k)


def bez(p0, p1, p2, p3, n=10):
    t = np.linspace(0, 1, n)[:, None]; s = 1 - t
    return s**3 * p0 + 3 * s * s * t * p1 + 3 * s * t * t * p2 + t**3 * p3


# ---------------------------------------------------------------- 小人
SKIN = srgb('#E8B48C')
SCARF = srgb(SET['围巾'])
INK = srgb('#1B1414')

# 身材（整个人高约 1.12）
D = dict(leg=.25, spine=.36, head_r=(.262, .25, .245), neck=.03, arm=.41, body=.172, depth=.90, armr=.056, legr=.066, hand=.062, eye=1.0)

# 默认姿势。所有数都能直接插值（mix）
POSE = dict(
    x=0., y=0., z=0., yaw=0., scale=1.,
    crouch=0.,          # 胯往下降多少（米）
    hip=0.,             # 胯前倾
    hipx=0., hipy=0.,   # 胯相对脚的平移（重心）
    bend=0.,            # 上身前弯（负=后仰）
    side=0.,            # 上身侧歪，正=右
    twist=0.,           # 上身扭，正=左
    slump=0.,           # 塌肩 0..1，负=挺胸
    hp=0., hy=0., hr=0.,  # 头: 低头+, 左转+, 右歪+
    hx=0., hyo=0., hz=0.,  # 头额外平移（贴脸用）
    # 手的目标点，局部坐标，离地坐标系（跟着 yaw 转，不跟着弯腰转）
    lx=-.215, ly=.02, lz=.205, rx=.215, ry=.02, rz=.205,
    # 手肘朝向
    lex=-.8, ley=-.6, lez=-.3, rex=.8, rey=-.6, rez=-.3,
    handfollow=0.,      # 1=手的目标跟着上身一起动
    lsh=0., rsh=0.,     # 肩膀抬高
    # 脚
    flx=-.085, fly=0., flz=0., flp=0., fla=6., frx=.085, fry=0., frz=0., frp=0., fra=-6.,
    # 脸
    eo=1., eol=0., eor=0.,   # 睁眼 0..1.3，左右单独加减
    arc=0.,             # 闭眼时的弧: +1 笑眼, -1 安睡/难过
    gx=0., gz=0.,       # 眼神 -1..1
    bh=0., ba=0., bd=0.,    # 眉高, 眉角(正=八字难过, 负=生气), 左右不对称
    mc=.35, mw=1., mo=0., mx=0., mwob=0., teeth=0.,  # 嘴弯(+笑), 宽, 张开, 偏, 抖, 露牙
    blush=.35, tear=0., tear2=0.,   # 泪: 0..1 顺脸往下
    sq=0.,              # 头压扁
    sway=0., wind=0., swayf=0.,  # 围巾尾巴 左右摆 / 往后飘 / 前后
)


def mix(a, b, k):
    """两个姿势插值，b 里没写的沿用 a"""
    o = dict(a)
    for n, v in b.items():
        o[n] = lerp(a.get(n, POSE.get(n, 0.)), v, k) if isinstance(v, (int, float)) else (v if k > .5 else a.get(n, v))
    return o


def pose(**k):
    o = dict(POSE)
    for n in k:
        assert n in POSE, n
    o.update(k)
    return o


LOOK = dict(
    skin=SKIN, top=srgb('#6C86A8'), bot=srgb('#3B4256'), shoe=srgb('#2B2A30'), sole=srgb('#E9E2D6'),
    sleeve=.86, cut='sweater', trim=None, inner=srgb('#EDE6DA'), hat=None, hatc=srgb('#55606E'), extra=(),
    stripe=None, scarf=SCARF, scarfstyle=0, shoeL=True, shoeR=True, sock=srgb('#EDEDE8'),
    pant=1.0,  # 裤长 0..1
)


def look(**k):
    o = dict(LOOK)
    for n in k:
        assert n in LOOK, n
    o.update(k)
    return o


def ik(S, H, L, pole):
    """两节手臂，返回平滑路径"""
    d = H - S; l = np.linalg.norm(d); a = L / 2
    if l < 1e-6: d = V(0, 0, -1e-3); l = 1e-3
    u = d / l
    if l >= L * .999:
        E = S + d / 2
        return bez(S, S + d * .33, S + d * .67, H, 9)
    p = pole - u * np.dot(pole, u); p = norm(p)
    h = math.sqrt(max(a * a - l * l / 4, 0))
    E = S + d / 2 + p * h
    return bez(S, S + (E - S) * .98, H + (E - H) * .98, H, 11)


class Fig:
    """画一个小人。画完可以从这里取手、头、胸口的位置来挂道具"""

    def __init__(s, buf, p, lk=None, lod=0, armL=None, armR=None, face=True, dims=None, draw=True):
        """armL/armR: 直接给世界坐标的手臂路径 (n,3)，抱人时用。lod 0 近 1 中 2 远"""
        lk = lk or LOOK; q = {**D, **(dims or {})}
        s.buf, s.p, s.lk, s.lod, s.q = buf, p, lk, lod, q
        m = (28, 14, 9)[lod]
        sc = p['scale']; base = V(p['x'], p['y'], p['z'])
        Ry = rz(p['yaw']); s.Rg = Ry; s.base = base; s.sc = sc
        W = lambda v: base + Ry @ (np.asarray(v, float) * sc)   # 局部->世界
        s.W = W
        # ---- 脊柱
        hipz = q['leg'] - p['crouch']
        c = V(p['hipx'], p['hipy'], hipz)
        n = 13 if lod == 0 else (9 if lod == 1 else 7)
        t = np.linspace(0, 1, n); ds = q['spine'] / (n - 1)
        curl = 26 * max(p['slump'], 0) - 10 * max(-p['slump'], 0)
        Cs = [c]; Ms = []
        for i, u in enumerate(t):
            k = smooth(u * 1.05)
            M = rx(p['hip']) @ rz(p['twist'] * k) @ ry(p['side'] * k) @ rx(p['bend'] * k + curl * u * u)
            Ms.append(M)
            if i < n - 1: Cs.append(Cs[-1] + M[:, 2] * ds)
        Cs = np.array(Cs); Ms = np.array(Ms); s.Cs, s.Ms, s.t = Cs, Ms, t
        cut = lk['cut']
        s.rad = lambda u: q['body'] * np.interp(u, [0, .12, .35, .62, .82, .93, 1], [.86, .98, 1.02, .93, .78, .58, .42]) * (1 - .05 * max(p['slump'], 0) * np.asarray(u))
        if draw: s._body(m)
        # ---- 头
        T = Ms[-1]; hr = q['head_r']; s.hr = np.array(hr)
        Mh = rx(p['hip'] * .35) @ rz(p['twist'] * .9) @ ry(p['side'] * .45) @ rx(p['bend'] * .4 + curl * .75) @ rz(p['hy']) @ ry(p['hr']) @ rx(p['hp'])
        neck = Cs[-1] + T[:, 2] * q['neck']
        s.neck = W(neck); s.Mneck = Ry @ T
        hc = neck + Mh[:, 2] * hr[2] * .86 + T[:, 1] * .012 + V(p['hx'], p['hyo'], p['hz'])
        s.hc = W(hc); s.Mh = Ry @ Mh
        s.hrs = s.hr * sc * V(1 + p['sq'] * .5, 1 + p['sq'] * .5, 1 - p['sq'])
        if not draw: return
        s._head(m)
        if face: s._face()
        # ---- 手脚
        sh = 1 - .5 * max(p['slump'], 0)
        for sd, k in ((-1, 'l'), (1, 'r')):
            i = int(round(.80 * (n - 1)))
            S = Cs[i] + Ms[i] @ V(sd * q['body'] * .70, -.008, .012 * sh + p[k + 'sh'] - .03 * max(p['slump'], 0))
            H = V(p[k + 'x'], p[k + 'y'], p[k + 'z'])
            if p['handfollow']:
                H2 = Cs[i] + Ms[i] @ (H - V(0, 0, q['leg'] + q['spine'] * .8)); H = lerp(H, H2, p['handfollow'])
            path = armL if sd < 0 else armR
            if path is None:
                path = np.array([W(a) for a in ik(S, H, q['arm'], V(p[k + 'ex'], p[k + 'ey'], p[k + 'ez']))])
            s._arm(sd, np.asarray(path, float), m)
            Hp = Cs[0] + Ms[0] @ V(sd * .078, 0, .0)
            F = V(p['f' + k + 'x'], p['f' + k + 'y'], p['f' + k + 'z'])
            s._leg(sd, Hp, F, p['f' + k + 'a'], p['f' + k + 'p'], m)
        s._scarf(m)
        s._extras(m)

    # -------------------------------- 身体
    def bodypt(s, u, a, off=0.):
        """身体表面上的点。u 0 胯 ..1 脖子, a 角度(0=右, 90=前, 180=左)"""
        u = np.atleast_1d(np.asarray(u, float)); a = np.atleast_1d(np.asarray(a, float)) * R2
        C = np.stack([np.interp(u, s.t, s.Cs[:, i]) for i in range(3)], -1)
        M = np.stack([np.interp(u, s.t, s.Ms[:, i, j]) for i in range(3) for j in range(3)], -1).reshape(-1, 3, 3)
        r = s._rr(u) + off
        P = C + M[:, :, 0] * (np.cos(a) * r)[:, None] + M[:, :, 1] * (np.sin(a) * r * s.q['depth'])[:, None]
        return s.base + (P * s.sc) @ s.Rg.T

    def _rr(s, u):
        r = s.rad(u); cut = s.lk['cut']; u = np.asarray(u, float)
        if cut == 'puffer': r = r * 1.10 + .012 * np.abs(np.sin(u * math.pi * 4.2)) * (u < .9)
        elif cut in ('coat', 'rain'): r = r * 1.07 + .035 * np.clip(.35 - u, 0, 1)
        elif cut in ('hoodie', 'jacket', 'suit'): r = r * 1.045
        elif cut == 'tee': r = r * 1.0
        return r

    def _body(s, m):
        lk = s.lk; n = (28, 14, 8)[s.lod]
        lo = -.0
        u = np.linspace(0, 1, n)
        C = np.stack([np.interp(u, s.t, s.Cs[:, i]) for i in range(3)], -1)
        M = np.stack([np.interp(u, s.t, s.Ms[:, i, j]) for i in range(3) for j in range(3)], -1).reshape(-1, 3, 3)
        r = s._rr(u)
        col = np.repeat(lk['top'][None], n, 0)
        if lk['stripe'] is not None:
            k = (np.floor(u * 9) % 2 == 1) & (u < .86); col[k] = lk['stripe']
        # 底下收口
        z = M[0][:, 2]
        cap = np.array([[1e-3, -.055], [.55, -.050], [.86, -.030]])
        hem = 0.
        if s.lk['cut'] in ('coat', 'rain'):
            cap = np.array([[1e-3, -.06], [.97, -.06], [1.10, -.125], [1.07, -.07]]); 
        C2 = np.concatenate([C[0] + z * cap[:, 1:], C]); r2 = np.concatenate([r[0] * cap[:, 0], r])
        M2 = np.concatenate([np.repeat(M[:1], len(cap), 0), M])
        bc = np.repeat((lk['bot'] if lk['cut'] not in ('coat', 'rain') else lk['top'])[None], len(cap), 0)
        col = np.concatenate([bc, col])
        # 顶上收口
        C2 = np.concatenate([C2, C2[-1:] + M[-1][:, 2] * .01]); r2 = np.append(r2, 1e-3); M2 = np.concatenate([M2, M2[-1:]]); col = np.concatenate([col, col[-1:]])
        sc = s.sc
        s.kbody = len(s.buf.d.get('clay', {'P': []})['P'])
        loft(s.buf, s.base + (C2 * sc) @ s.Rg.T, (M2[:, :, 0] * (r2 * sc)[:, None]) @ s.Rg.T, (M2[:, :, 1] * (r2 * sc * s.q['depth'])[:, None]) @ s.Rg.T, m, col)
        if s.lod == 2: return
        cut = lk['cut']; tr = lk['trim'] if lk['trim'] is not None else lk['top'] * .72
        if cut in ('sweater', 'hoodie', 'tee', 'jacket'):   # 下摆一圈
            a = np.linspace(0, 360, 25)
            tube(s.buf, s.bodypt(np.full(25, .045), a, .003), .017 * sc, tr, m=7, cap=0, hint=s.Rg[:, 2])
        if cut in ('jacket', 'puffer', 'coat', 'rain'):
            tube(s.buf, s.bodypt(np.linspace(.02 if cut != 'coat' else -.0, .86, 12), np.full(12, 90.), .003), .008 * sc, tr, m=6, hint=s.Rg[:, 0])
        if cut in ('coat',):
            for u_ in (.2, .42, .64): ell(s.buf, s.bodypt(u_, 74, .008)[0], s.Rg, V(.016, .012, .016) * sc, tr * .5, n=6, m=8)
        if cut == 'hoodie':
            s.patch(.14, .40, 58, 122, .011, tr)
            for a in (80, 100): tube(s.buf, s.bodypt(np.linspace(.60, .84, 5), np.full(5, float(a)), .008), .007 * sc, lk['inner'], m=5)
        if cut in ('hoodie', 'rain'):   # 脖子后面的帽兜
            if not (lk['hat'] == 'hood'):
                T = s.Ms[-1]; c = s.Cs[-1] + T @ V(0, -.112, -.045)
                ell(s.buf, s.W(c), s.Rg @ T @ rx(-28), V(.135, .066, .085) * sc, lk['top'] * .93, m=m)
        if cut == 'suit':
            s.patch(.40, .92, 78, 102, .006, lk['inner'])
            tube(s.buf, s.bodypt(np.linspace(.36, .88, 8), np.full(8, 90.), .014), np.array([.016, .024, .023, .021, .019, .017, .015, .013]) * sc, tr, m=8, flat=.45, hint=s.Rg[:, 0])
            for sd in (-1, 1):
                tube(s.buf, s.bodypt(np.linspace(.36, .90, 7), 90 + sd * np.array([4, 9, 15, 20, 24, 27, 30.]), .010), .020 * sc, lk['top'] * .80, m=7, flat=.4, hint=s.Rg[:, 0])
            for u_ in (.12, .25): ell(s.buf, s.bodypt(u_, 90, .008)[0], s.Rg, V(.012, .010, .012) * sc, tr * .6, n=5, m=7)

    def patch(s, u0, u1, a0, a1, off, col, nu=6, na=7, **k):
        """贴在身上的一块布（口袋、围裙、名牌）"""
        U, A = np.meshgrid(np.linspace(u0, u1, nu + 2), np.linspace(a0, a1, na + 2), indexing='ij')
        o = np.full(U.shape, off); o[0] = o[-1] = -.004; o[:, 0] = o[:, -1] = -.004
        U = U.copy(); A = A.copy(); U[0] = U[1]; U[-1] = U[-2]; A[:, 0] = A[:, 1]; A[:, -1] = A[:, -2]
        P = s.bodypt(U.ravel(), A.ravel(), o.ravel())
        s.buf.add(P, grid_faces(nu + 2, na + 2, False)[:, ::-1], col, **k)

    # -------------------------------- 头和脸
    def _head(s, m):
        lk = s.lk; n = (30, 11, 8)[s.lod]; m = int(m * (1.72 if s.lod == 0 else 1.3))
        v = np.linspace(0, math.pi, n); z = np.cos(v); r = np.maximum(np.sin(v), 1e-4)
        r = r * (1 + .035 * np.clip(-z, 0, 1) * (1 + z) * 4 * .8)      # 腮帮子略鼓
        q = s.p['sq']; hr = s.hr * s.sc * V(1 + q * .5, 1 + q * .5, 1 - q)
        s.hrs = hr
        s.khead = len(s.buf.d['clay']['P'])
        loft(s.buf, s.hc + (z * hr[2])[:, None] * s.Mh[:, 2], (r * hr[0])[:, None] * s.Mh[:, 0], (r * hr[1])[:, None] * s.Mh[:, 1], m, lk['skin'])

    def hs(s, x, z, off=0.):
        """脸上的点。x 右 z 上（米，沿脸面），0,0 是正脸中心"""
        x = np.atleast_1d(np.asarray(x, float)); z = np.atleast_1d(np.asarray(z, float))
        x, z = np.broadcast_arrays(x, z)
        a = x / s.hr[1]; e = z / s.hr[2]
        d = np.stack([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)], -1)
        bul = 1 + .035 * np.clip(-d[:, 2], 0, 1) * (1 + d[:, 2]) * 3.2
        P = d * s.hrs * np.stack([bul, bul, np.ones_like(bul)], -1); nn = d / s.hrs; nn /= np.linalg.norm(nn, axis=1, keepdims=True)
        return s.hc + (P + nn * np.asarray(off)[..., None] * s.sc) @ s.Mh.T, nn @ s.Mh.T

    def _on(s, x, z):
        """脸上某点的坐标架（右、外、上）"""
        P, N = s.hs(x, z); N = N[0]; r = norm(np.cross(N, s.Mh[:, 2])); return P[0], np.stack([r, N, np.cross(r, N)], 1)

    def _face(s):
        p, sc, b = s.p, s.sc, s.buf; far = s.lod == 2
        ez, ex = .005 + .0, .088; E = s.q['eye']
        # 鼻子
        if not far:
            P, M = s._on(0, -.028); ell(b, P, M, V(.024, .022, .019) * sc, s.lk['skin'] * V(.97, .80, .74), n=7, m=10)
        # 腮红
        if p['blush'] > .02 and not far:
            for sd in (-1, 1):
                P, M = s._on(sd * .138, -.052)
                ell(b, P - M[:, 1] * .0015 * sc, M, V(.036, .0050, .026) * sc, lerp(s.lk['skin'], srgb('#E4604E'), min(p['blush'], 1.) * .75), n=7, m=12)
        for sd, k in ((-1, 'eol'), (1, 'eor')):
            o = max(p['eo'] + p[k], 0.)
            x0 = sd * ex + p['gx'] * .020; z0 = ez + p['gz'] * .016
            if o > .22:
                P, M = s._on(x0, z0)
                w = .0265 * E * (1 + .10 * max(o - 1, 0)); h = .040 * E * o
                ell(b, P - M[:, 1] * .003 * sc, M, V(w, .013, h) * sc, INK, n=9 if not far else 6, m=12 if not far else 7, rough=.16)
                if not far:
                    P2, M2 = s._on(x0 - .009 * E + 0, z0 + h * .42)
                    ell(b, P2 + M[:, 1] * .0085 * sc, M, V(.0075, .004, .0085) * sc * E * min(1, o), V(1, 1, 1), n=5, m=8, emit=.7)
            else:   # 闭眼: 一道弧
                a = np.linspace(-1, 1, 9); cv = p['arc'] if abs(p['arc']) > .05 else -.35
                P, _ = s.hs(x0 + a * .034 * E, z0 - .004 + cv * .026 * (1 - a * a) - cv * .010, .001)
                tube(b, P, .0068 * sc * E, INK, m=6, rough=.4)
            # 眉毛
            if not far:
                a = np.linspace(-1, 1, 7); ang = p['ba'] + sd * 0
                bz = ez + .074 + p['bh'] * .024 + (p['bd'] * .018 * sd) + (o - 1) * .012
                zz = bz - sd * a * math.tan(ang * R2) * .030 + .007 * (1 - a * a)
                P, _ = s.hs(sd * ex * 1.02 + a * .031, zz, .002)
                tube(b, P, np.interp(a, [-1, 0, 1], [.0062, .0085, .0062]) * sc, srgb('#4A2E22'), m=6, rough=.6)
        # 嘴
        a = np.linspace(-1, 1, 15); w = .050 * p['mw']; mz = -.088 + .0 * p['mc']
        base = mz + p['mc'] * .026 * (a * a - .45) + p['mwob'] * .0046 * np.sin(a * 5.6 + p['mwob'] * 2)
        xs = a * w + p['mx'] * .03
        if p['mo'] > .04:
            o = p['mo']; e = np.sqrt(np.maximum(1 - a * a, 0)); H = .060 * o * e
            up = base + H * (.35 if p['mc'] < .1 else .12) ; lo = base - H * (.85 if p['mc'] < .1 else 1.0)
            k = np.linspace(0, 1, 6)[:, None]; Z = lo * (1 - k) + up * k; X = np.repeat(xs[None], 6, 0)
            P, _ = s.hs(X.ravel(), Z.ravel(), .0035); b.add(P, grid_faces(6, 15, False), srgb('#4C1414'), rough=.5)
            if not far:
                xt = np.linspace(-.62, .62, 11) * w + p['mx'] * .03; l2 = np.interp(xt, xs, lo); u2 = np.interp(xt, xs, up)
                th = (.50 * np.sqrt(np.maximum(1 - np.linspace(-1, 1, 11)**2, 0)))[None]
                Z = l2 + (u2 - l2) * (th * np.linspace(0, 1, 4)[:, None]) + .003 * o
                P, _ = s.hs(np.repeat(xt[None], 4, 0).ravel(), Z.ravel(), .0050); b.add(P, grid_faces(4, 11, False), srgb('#D9685F'), rough=.5)
                if p['teeth'] > .05:
                    k3 = np.linspace(1 - .30 * p['teeth'], 1, 3)[:, None]; Z = lo * (1 - k3) + up * k3; P, _ = s.hs(np.repeat(xs[None] * .93, 3, 0).ravel(), Z.ravel(), .0050); b.add(P, grid_faces(3, 15, False), V(.93, .91, .86), rough=.35)
                P, _ = s.hs(np.r_[xs, xs[::-1][1:]], np.r_[up, lo[::-1][1:]], .003); tube(b, P, .0042 * sc, s.lk['skin'] * V(.80, .58, .50), m=5, cap=0)
        else:
            P, _ = s.hs(xs, base, .002); tube(b, P, np.interp(np.abs(a), [0, 1], [.0062, .0044]) * sc, srgb('#7A2E24'), m=6, rough=.5)
        for sd, k in ((-1, 'tear'), (1, 'tear2')):
            if p[k] > .02 and not far:
                u = p[k]; P, M = s._on(sd * (ex + .012 + .012 * u), ez - .040 - u * .085)
                ell(b, P + M[:, 1] * .003 * sc, M, V(.0115, .010, .0165) * sc * min(1, u * 5), srgb('#BFE3FF'), n=7, m=10, rough=.05, emit=.12)

    # -------------------------------- 手臂和腿
    def _arm(s, sd, path, m):
        lk = s.lk; sc = s.sc; n = len(path); t = np.linspace(0, 1, n); r0 = s.q['armr'] * sc
        m = max(int(m * .7), 7); sl = lk['sleeve']; puff = 1.18 if lk['cut'] == 'puffer' else (1.08 if lk['cut'] in ('coat', 'rain', 'jacket', 'hoodie', 'suit') else 1.0)
        # 内层手臂
        rr = r0 * np.interp(t, [0, .25, 1], [1.05, .95, .78])
        if sl < .97: tube(s.buf, path, rr * .94, lk['skin'], m=m, hint=s.Rg[:, 2])
        # 袖子
        k = max(int(math.ceil(sl * (n - 1))), 2)
        ts = np.linspace(0, sl, k + 1); pp = np.stack([np.interp(ts, t, path[:, i]) for i in range(3)], -1)
        rs = np.interp(ts, t, rr) * puff * (1 + (.10 * np.abs(np.sin(ts * 14)) if lk['cut'] == 'puffer' else 0))
        tube(s.buf, pp, rs, lk['top'], m=m, hint=s.Rg[:, 2], cap=2)
        if s.lod < 2:
            T = norm(pp[-1] - pp[-2]); x = norm(np.cross(T, V(.2, .3, .9))); Mx = np.stack([x, np.cross(T, x), T], 1)
            torus(s.buf, pp[-1] - T * .004 * sc, Mx, rs[-1] * .92, .011 * sc, lk['trim'] if lk['trim'] is not None else lk['top'] * .72, n=12, m=6)
        # 手
        T = norm(path[-1] - path[-2]); up = s.Rg[:, 2]; x = np.cross(T, up)
        if np.linalg.norm(x) < .2: x = s.Rg[:, 0] * sd
        x = norm(x); M = np.stack([x, np.cross(T, x), T], 1); h = s.q['hand'] * sc
        c = path[-1] + T * h * .45
        glove = lk['skin']
        ell(s.buf, c, M, V(h * .92, h * .74, h * 1.08), glove, n=8, m=m)
        if s.lod < 2:   # 拇指朝前上
            th = norm(M[:, 0] * (-sd) * .8 + T * .55 + M[:, 1] * -.1)
            tube(s.buf, np.stack([c, c + th * h * .85]), h * np.array([.36, .30]), glove, m=7)
        if sd < 0: s.hL, s.mL = c, M
        else: s.hR, s.mR = c, M

    def _undercoat(s, path):
        """大衣里的腿不许顶出来: 膝盖抬高时，下摆以上那段收回衣服里面，下摆以下慢慢放开"""
        M, dep = s.Ms[0], s.q['depth']; d = (path - s.Cs[0]) @ M; h = d[:, 2]
        R = s._rr(np.clip(h / s.q['spine'], 0, 1)) * (1 + .10 * np.clip(-h / .12, 0, 1)); r = s.q['legr'] * np.interp(np.linspace(0, 1, len(path)), [0, .5, 1], [1.12, .98, .90])
        lim = np.maximum(R - r / dep - .010, .02) + np.clip(-.125 - h, 0, 1) * 1.6; e = np.hypot(d[:, 0], d[:, 1] / dep); k = np.minimum(1, lim / np.maximum(e, 1e-6))
        k = 1 - (1 - k) * smooth((.27 - e[-1]) / .06) * smooth((.12 - s.p['crouch']) / .05)      # 坐着、蹲着的腿本来就要从衣服前面伸出来，不管
        d[:, :2] *= k[:, None]; return s.Cs[0] + d @ M.T

    def _leg(s, sd, Hp, F, ang, pit, m):
        lk = s.lk; sc = s.sc; m = max(int(m * .7), 7)
        Rf = rz(ang) @ rx(pit); ank = F + Rf @ V(0, -.018, .062)
        path = np.array(ik(Hp, ank, s.q['leg'] * .92, V(sd * .12, 1, .1)))
        if lk['cut'] in ('coat', 'rain'): path = s._undercoat(path)
        path = np.array([s.W(a) for a in path])
        t = np.linspace(0, 1, len(path)); r0 = s.q['legr'] * sc
        rr = r0 * np.interp(t, [0, .5, 1], [1.12, .98, .90])
        pl = lk['pant']
        if pl < .97: tube(s.buf, path, rr * .80, lk['skin'], m=m)
        ts = np.linspace(0, pl, max(int(len(path) * pl), 3)); pp = np.stack([np.interp(ts, t, path[:, i]) for i in range(3)], -1)
        tube(s.buf, pp, np.interp(ts, t, rr), lk['bot'], m=m)
        has = lk['shoeL'] if sd < 0 else lk['shoeR']; M = s.Rg @ Rf
        c = s.W(F + Rf @ V(0, .022, .040)); col = lk['shoe'] if has else lk['sock']
        k = 1.0 if has else .86
        # 鞋: 前圆后圆，底是平的
        n = 9; u = np.linspace(-1, 1, n); w = np.sqrt(np.maximum(1 - u**4, 1e-6)) * .062 * k; h = np.sqrt(np.maximum(1 - u**4, 1e-6)) * np.interp(u, [-1, -.1, 1], [.060, .056, .038]) * k
        C = c + sc * ((u * .098 * k)[:, None] * M[:, 1] + (h - .040)[:, None] * M[:, 2])
        loft(s.buf, C, (w * sc)[:, None] * M[:, 0], (h * sc)[:, None] * -M[:, 2], m, col, rough=.45 if has else .7)
        if has and s.lod < 2:
            C = c + sc * ((u * .103)[:, None] * M[:, 1] + (-.031) * M[:, 2])
            loft(s.buf, C, (w * 1.05 * sc)[:, None] * M[:, 0], (np.sqrt(np.maximum(1 - u**8, 1e-6)) * -.013 * sc)[:, None] * M[:, 2], m, lk['sole'])
        if sd < 0: s.fL = c
        else: s.fR = c

    # -------------------------------- 围巾（一直在）
    def _scarf(s, m):
        lk = s.lk; sc = s.sc; T = s.Mneck; c = s.neck - T[:, 2] * .020 * sc; p = s.p; col = lk['scarf']
        n = (40, 18, 11)[s.lod]; a = np.linspace(0, 2 * math.pi, n)
        R = .112 * sc; r = .047 * sc * (1 + .10 * np.sin(a * 3 + .5))
        fr = np.sin(a) * .5 + .5
        pts = c + (np.cos(a) * R * 1.05)[:, None] * T[:, 0] + (np.sin(a) * R * .98)[:, None] * T[:, 1] + ((-.018 * fr + .006 * np.sin(a * 2 + 1)) * sc)[:, None] * T[:, 2]
        rad = np.cos(a)[:, None] * T[:, 0] + np.sin(a)[:, None] * T[:, 1]
        loft(s.buf, pts, rad * r[:, None], np.repeat(T[:, 2][None], n, 0) * (r * .92)[:, None], max(m // 2, 7), col, rough=.5)
        # 结和尾巴
        st = lk['scarfstyle'] % 4; ka = (66, 112, 250, 78)[st] * R2
        kp = c + (math.cos(ka) * R * 1.25) * T[:, 0] + (math.sin(ka) * R * 1.32) * T[:, 1] - T[:, 2] * .026 * sc
        if s.lod < 2: ell(s.buf, kp, T, V(.046, .040, .043) * sc, col * .93, n=7, m=10, rough=.5)
        L = (.23, .20, .25, .16)[st]; g = V(0, 0, -1.)
        out = math.cos(ka) * T[:, 0] + math.sin(ka) * T[:, 1]
        for i, (dx, ln) in enumerate(((-.030, 1.), (.030, .78))):
            if s.lod == 2 and i: break
            nn = 8; u = np.linspace(0, 1, nn)[:, None]
            side = norm(np.cross(g, out)); w = p['wind']; sw = p['sway']; sf = p['swayf']
            d = g * (1 - .55 * min(abs(w), 1.2)) - s.Rg[:, 1] * w * .9 + s.Rg[:, 0] * (sw * .55 + .0) + s.Rg[:, 1] * sf * .5
            d2 = d + s.Rg[:, 0] * sw * .4 * (1 if i else .7) - s.Rg[:, 1] * w * .3
            path = kp + side * dx * sc + out * .012 * sc + (u * d + u * u * .5 * (d2 - d)) * L * ln * sc
            path = s.pushout(path, .030 * sc)
            tube(s.buf, path, np.interp(u[:, 0], [0, .3, 1], [.024, .034, .040]) * sc, col * (1. if i else .96), m=8 if s.lod else 10, flat=.42, hint=side, rough=.5)

    def pushout(s, pts, off):
        """把点推到身体外面（围巾尾巴、带子不穿进身子）"""
        L = ((pts - s.base) @ s.Rg) / s.sc
        d = np.linalg.norm(L[:, None] - s.Cs[None], axis=2); i = d.argmin(1)
        for k in range(len(L)):
            c = s.Cs[i[k]]; M = s.Ms[i[k]]; q = M.T @ (L[k] - c); r = float(s._rr(s.t[i[k]])) + off / s.sc
            e = math.hypot(q[0] / r, q[1] / (r * s.q['depth']))
            if e < 1 and e > 1e-6: q[0] /= e; q[1] /= e; L[k] = c + M @ q
        return s.base + (L * s.sc) @ s.Rg.T

    # -------------------------------- 帽子和身上带的
    def _extras(s, m):
        lk = s.lk; b = s.buf; sc = s.sc; H, c, hr = s.Mh, s.hc, s.hrs; hat = lk['hat']; hc = lk['hatc']
        def dome(z0, k, col, **kw):   # 扣在头上的半球
            v = np.linspace(0, math.acos(max(min(z0, 1), -1)), 9 if s.lod else 18); z = np.cos(v); r = np.maximum(np.sin(v), 1e-4)
            loft(b, c + (z * hr[2] * k)[:, None] * H[:, 2], (r * hr[0] * k)[:, None] * H[:, 0], (r * hr[1] * k)[:, None] * H[:, 1], int(m * (1.3 if s.lod else 1.8)), col, **kw)
        def band(z0, k, w, col, **kw):   # 帽檐一圈。首尾是同一批点，不会有缝
            r = math.sqrt(1 - z0 * z0); j, mm = (26, 8) if s.lod else (52, 16); a = np.arange(j) * 2 * math.pi / j; x, y = np.cos(a)[:, None], np.sin(a)[:, None]
            o = x * hr[1] * H[:, 0] + y * hr[0] * H[:, 1]; o /= np.linalg.norm(o, axis=1, keepdims=True)
            P = _loft(c + H[:, 2] * z0 * hr[2] * k + r * k * (x * hr[0] * H[:, 0] + y * hr[1] * H[:, 1]), o * w * sc, np.repeat(H[:, 2][None], j, 0) * w * sc, mm)
            b.add(P, grid_faces(j + 1, mm) % (j * mm), col, **kw)
        if hat in ('beanie', 'pompom'):
            dome(.38, 1.05, hc); band(.40, 1.03, .026, hc * .82)
            if hat == 'pompom': ell(b, c + H[:, 2] * hr[2] * 1.18, H, V(.055, .055, .055) * sc, lk['inner'])
        elif hat == 'cap':
            dome(.34, 1.05, hc); a = np.linspace(0, 1, 6)
            tube(b, c + H[:, 2] * hr[2] * .40 + H[:, 1] * (hr[1] * (.80 + .62 * a))[:, None] - H[:, 2] * (a * a * .035 * sc)[:, None], np.array([.13, .135, .13, .12, .10, .07]) * sc, hc * .85, m=12, flat=.10, hint=H[:, 0])
        elif hat == 'hard':
            dome(.30, 1.10, hc, rough=.3); torus(b, c + H[:, 2] * hr[2] * .33, H @ np.diag([1, 1.12, 1]), hr[0] * 1.09, .020 * sc, hc * .9, flat=.6, rough=.3)
            tube(b, c + (np.cos(np.linspace(-1.2, 1.2, 9)) * hr[2] * 1.12)[:, None] * H[:, 2] + (np.sin(np.linspace(-1.2, 1.2, 9)) * hr[1] * 1.12)[:, None] * H[:, 1], .022 * sc, hc, m=7, rough=.3)
        elif hat == 'straw':
            dome(.42, 1.08, hc); torus(b, c + H[:, 2] * hr[2] * .44, H, hr[0] * 1.24, .085 * sc, hc * .95, flat=.12); band(.47, 1.10, .020, SCARF * .5)
        elif hat == 'hood':
            v = np.linspace(.0, 1, 11); 
            a = np.linspace(-1, 1, 11) * 128 * R2
            for i, k in enumerate((1.0,)):
                th = np.linspace(-118, 118, 15) * R2; ph = np.linspace(38, 178, 9) * R2
                TH, PH = np.meshgrid(th, ph)
                dd = np.stack([np.sin(PH) * np.sin(TH), np.cos(PH), np.sin(PH) * np.cos(TH)], -1).reshape(-1, 3) * hr * 1.10
                b.add(c + dd @ H.T, grid_faces(9, 15, False), lk['top'])
                e = dd[:15]; tube(b, c + e @ H.T, .022 * sc, lk['trim'] if lk['trim'] is not None else lk['top'] * .8, m=7)
        elif hat == 'cone':   # 生日帽
            t = c + H @ (V(.10, -.02, .93) * hr); Mx = H @ ry(8)
            lathe(b, t, Mx, [(0, .105 * sc), (.10 * sc, .062 * sc), (.20 * sc, .004), (.20 * sc, 0)], np.array([hc, hc, lk['inner'], lk['inner']]), m=16 if s.lod else 32)
            ell(b, t + Mx[:, 2] * .205 * sc, H, V(.026, .026, .026) * sc, lk['inner'])
        elif hat == 'phones':
            a = np.linspace(-92, 92, 15) * R2
            tube(b, c + (np.sin(a) * hr[0] * 1.10)[:, None] * H[:, 0] + (np.cos(a) * hr[2] * 1.12)[:, None] * H[:, 2], .017 * sc, hc, m=8)
            for sd in (-1, 1): ell(b, c + H[:, 0] * sd * hr[0] * 1.05, H, V(.038, .068, .072) * sc, hc * .8)
        elif hat == 'towel':
            dome(.30, 1.08, hc); band(.33, 1.09, .036, hc * .95); ell(b, c + H @ (V(.1, -.25, 1.12) * hr), H @ ry(30), V(.10, .08, .07) * sc, hc)
        elif hat == 'nightcap':
            dome(.40, 1.06, hc); band(.42, 1.06, .030, lk['inner'])
            u = np.linspace(0, 1, 8)[:, None]; pth = c + H @ V(0, 0, hr[2] * .95) + (u * H[:, 0] * .30 - u * u * H[:, 2] * .22 + u * H[:, 2] * .10) * sc
            tube(b, pth, np.linspace(.11, .02, 8) * sc, hc, m=12); ell(b, pth[-1], H, V(.038, .038, .038) * sc, lk['inner'])
        for e in lk['extra']:
            kind, col = e[0], (e[1] if len(e) > 1 else None)
            T = s.Rg @ s.Ms[len(s.Ms) * 5 // 8]
            if kind == 'pack':       # 双肩包
                bc = s.W(s.Cs[len(s.Cs) // 2]) - T[:, 1] * (.172 * sc + .055 * sc)
                rbox(b, bc + T[:, 2] * .02 * sc, T, V(.24, .13, .28) * sc, col, r=.05 * sc); rbox(b, bc - T[:, 1] * .065 * sc - T[:, 2] * .04 * sc, T, V(.17, .05, .12) * sc, col * .8, r=.022 * sc)
                for sd in (-1, 1): tube(b, s.bodypt(np.r_[np.linspace(.30, .84, 6), .90, .84], 90 - sd * np.r_[np.linspace(48, 36, 6), 75, 110], .008), .016 * sc, col * .75, m=7, flat=.6, hint=T[:, 0])
            elif kind == 'apron':
                s.patch(-.0, .56, 40, 140, .010, col, na=11); s.patch(.52, .84, 66, 114, .010, col)
                a = np.linspace(0, 360, 25); tube(b, s.bodypt(np.full(25, .40), a, .006), .010 * sc, col * .8, m=6, cap=0, hint=T[:, 2])
            elif kind == 'badge':
                s.patch(.42, .56, 78, 102, .016, col); tube(b, np.concatenate([s.bodypt(np.linspace(.88, .56, 5), np.linspace(125, 92, 5), .010)]), .005 * sc, col * .5, m=5)
            elif kind == 'vest':     # 反光背心
                for u0, u1 in ((.18, .27), (.42, .51)):
                    a = np.linspace(0, 360, 33); tube(b, s.bodypt(np.full(33, (u0 + u1) / 2), a, .008), .017 * sc, col, m=6, cap=0, flat=.4, hint=T[:, 2], emit=.15)
            elif kind == 'bagstrap':  # 斜挎包
                a = np.linspace(0, 1, 14); tube(b, s.bodypt(np.r_[np.linspace(.20, .88, 14), np.linspace(.88, .20, 14)[1:]], np.r_[np.linspace(170, 40, 14), np.linspace(-20, -190, 14)[1:]], .010), .012 * sc, col * .8, m=6)
                P = s.bodypt(.16, 178, .05)[0]; rbox(b, P, T @ rz(0), V(.075, .20, .16) * sc, col, r=.025 * sc)
            elif kind == 'pocket':
                s.patch(.50, .66, 110, 140, .010, col)
            elif kind == 'suspender':
                for sd in (-1, 1): tube(b, s.bodypt(np.linspace(.05, .88, 8), np.full(8, 90. + sd * 26), .007), .013 * sc, col, m=6, flat=.5, hint=T[:, 0])
