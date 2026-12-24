"""小马、小羊、灯笼、铃铛。圆润整块，柔光漆，颜色只用四样：杏橙、奶白、墨靛、朱红。

用法：
    import dir_c as C
    R = rig.Rig('马', C.horse_joints()); 马 = C.build_horse(R)      # 没建骨架会自己建，返回物体列表，直接喂给 lib.bake_faces
    r = rig.Rig('羊', C.lamb_joints());  羊 = C.build_lamb(r)
    灯 = C.build_lantern()     # 原点在嘴叼的那根横杆中间，往下 LAN_H 是灯底，能立在地上。灯泡是它的孩子
    铃 = C.build_bell()        # 原点在挂环顶上
脸上的眼皮、眼珠、睫毛、眉毛、嘴全贴着头的曲面算，形态键名字照 rig.FACE。
happy 和 blink 加起来别超过 1（两个都会合上眼皮）。
"""
import json, os
import bpy, numpy as np
import lib, rig

COAT, CREAM, INK, RED, GOLD = '#e8823c', '#fbe6c6', '#2a2558', '#d8210f', '#e8a63a'
WOOL, SKIN, BLUSH = '#fdf3e2', '#f6c19c', '#ee7a62'
_c = json.loads(os.environ.get('PONY_COLORS') or '{}')                            # 设置.json 里换过的颜色，make.py 传进来
COAT, INK, WOOL = _c.get('小马身子') or COAT, _c.get('鬃毛尾巴和蹄子') or INK, _c.get('小羊的毛') or WOOL
LAN_H = .470          # 灯笼横杆到灯底的高度
LAN_R = .158

# ---------- 小工具 ----------
def lin(c): return np.array(lib.srgb(c)) if isinstance(c, str) else np.asarray(c, float)
def nrm(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def ss(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def surf(prims, O, D, L=.5, n=72):
    """从 O 沿 D 走，找到第一次穿过融合曲面的点。"""
    O, D = np.broadcast_arrays(np.asarray(O, float), np.asarray(D, float)); T = np.linspace(0, L, n)
    f = lib.field(prims, O[..., None, :] + D[..., None, :] * T[:, None]); sg = np.sign(f)
    c = sg[..., 1:] * sg[..., :-1] <= 0; i = np.where(c.any(-1), c.argmax(-1), n - 2)
    a, b = T[i], T[i + 1]; fa = np.take_along_axis(f, i[..., None], -1)[..., 0]
    for _ in range(14):
        m = (a + b) / 2; fm = lib.field(prims, O + D * m[..., None]); s = np.sign(fm) == np.sign(fa); a = np.where(s, m, a); b = np.where(s, b, m)
    return O + D * ((a + b) / 2)[..., None]

def grad(prims, P, e=2e-3):
    P = np.asarray(P, float); return nrm(np.stack([lib.field(prims, P + np.eye(3)[i] * e) - lib.field(prims, P - np.eye(3)[i] * e) for i in range(3)], -1))

def mesh(name, V, F, mat=None, col=None, keys=None, link=True):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V).reshape(-1, 3).tolist(), [], [tuple(map(int, f)) for f in F]); me.update(); me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    if link: bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.append(mat)
    if col is not None:
        c = np.broadcast_to(np.asarray(col, float).reshape(-1, 3), (len(me.vertices), 3)); a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        a.data.foreach_set('color', np.c_[c, np.ones(len(c))].ravel())
    if keys: add_keys(o, keys)
    return o

def add_keys(o, keys):
    o.shape_key_add(name='Basis', from_mix=False)
    for k, V in keys.items(): o.shape_key_add(name=k, from_mix=False).data.foreach_set('co', np.asarray(V, float).ravel())

def grid_faces(a, b, wrap=False):
    """a 行 b 列的网格面。wrap 表示列首尾相接。"""
    return [(i * b + j, i * b + (j + 1) % b, (i + 1) * b + (j + 1) % b, (i + 1) * b + j) for i in range(a - 1) for j in range(b if wrap else b - 1)]

def tube(P, r, n=10, up=None):
    """沿折线 P 的圆管，两头收圆。返回点和面。"""
    P = np.asarray(P, float); m = len(P); r = np.broadcast_to(np.asarray(r, float), (m,)); T = nrm(np.gradient(P, axis=0))
    u = np.array([0, 0, 1.]) if up is None else np.asarray(up, float); u = np.where(np.abs(T @ u)[:, None] > .95, np.array([[1., 0, 0]]), u)
    A = nrm(np.cross(T, u)); B = np.cross(T, A); th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = (P[:, None] + r[:, None, None] * (np.cos(th)[None, :, None] * A[:, None] + np.sin(th)[None, :, None] * B[:, None])).reshape(-1, 3)
    F = grid_faces(m, n, True) + [tuple(range(n))[::-1], tuple(range((m - 1) * n, m * n))]
    return V, F

def lathe(prof, n=48, rib=None):
    """绕 z 轴转一圈。prof 是 [(半径, 高度)]，rib(角度, 行)->半径倍数。"""
    prof = np.asarray(prof, float); th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    k = np.ones((len(prof), n)) if rib is None else np.array([rib(th, i / (len(prof) - 1)) for i in range(len(prof))]); R = prof[:, :1] * k
    V = np.stack([R * np.cos(th), R * np.sin(th), np.repeat(prof[:, 1:], n, 1)], -1).reshape(-1, 3); return V, grid_faces(len(prof), n, True)

def ball(c, r, n=16, m=10):
    a = np.linspace(-np.pi / 2, np.pi / 2, m); V, F = lathe(np.c_[np.cos(a), np.sin(a)], n); return V * np.asarray(r, float) + np.asarray(c, float), F

def join(name, parts):
    """[(点, 面, 材质)] 拼成一个多材质物体。"""
    V, F, mi, ms, k = [], [], [], [], 0
    for v, f, m in parts:
        if m not in ms: ms.append(m)
        V.append(v); F += [tuple(i + k for i in q) for q in f]; mi += [ms.index(m)] * len(f); k += len(v)
    o = mesh(name, np.concatenate(V), F)
    for m in ms: o.data.materials.append(m)
    o.data.polygons.foreach_set('material_index', np.array(mi, dtype=np.int32)); return o

_M = {}
def mats():
    """全套材质，同一个文件里只建一次。"""
    try: _M['漆'].name
    except (KeyError, ReferenceError):
        _M.clear()
        _M['漆'] = lib.soft('漆', vcol=True, rough=.48, coat=.20)
        _M['墨'] = lib.soft('墨', INK, .42, coat=.25)
        _M['线'] = lib.soft('线', '#1c1330', .45)
        _M['眼白'] = lib.soft('眼白', '#fbe9da', .3, coat=.5)
        _M['虹膜'] = lib.soft('虹膜', vcol=True, rough=.18, coat=1.)
        _M['亮点'] = lib.soft('亮点', '#ffffff', .3, emit=1.6)
        _M['口'] = lib.soft('口', '#5a1626', .5); _M['舌'] = lib.soft('舌', '#f0766a', .4, coat=.2)
        _M['红绳'] = lib.soft('红绳', RED, .4, coat=.3); _M['金'] = lib.soft('金', GOLD, .28, coat=.4)
        _M['金'].node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = .65
        _M['木'] = lib.soft('木', '#7a3f22', .4, coat=.3)
        for k in ('漆', '墨'): _M[k].node_tree.nodes['Principled BSDF'].inputs['Coat Roughness'].default_value = .34      # 高光散开，是柔光漆不是塑料
        for k in ('亮点',): _M[k].cycles.emission_sampling = 'NONE'
    return _M

# ---------- 脸 ----------
class Eye:
    """一只眼。局部坐标 u 往鼻子、v 往上、off 往外，全都贴着头的曲面。s=+1 是靠鼻子的眼角，s=-1 是外眼角。"""
    def __init__(s, prims, center, az, el, a, b, bulge, roll=0., side=-1):
        d = np.array([np.cos(el) * np.cos(az), side * np.cos(el) * np.sin(az), np.sin(el)]); p = surf(prims, center, d); n = nrm(grad(prims, p) * .6 + d * .4)
        x = nrm(np.array([1., 0, 0]) - n[0] * n); z = nrm(np.array([0, 0, 1.]) - n[2] * n); z = nrm(z - (z @ x) * x)
        c, q = np.cos(roll), np.sin(roll); s.x, s.z = c * x + q * z, c * z - q * x
        s.pr, s.c, s.n, s.a, s.b, s.bulge, s.side = prims, p, n, a, b, bulge, side
    def P(s, u, v, off):
        u, v, off = np.broadcast_arrays(*[np.asarray(k, float) for k in (u, v, off)])
        O = s.c + u[..., None] * s.x + v[..., None] * s.z; Q = surf(s.pr, O + s.n * .12, np.broadcast_to(-s.n, O.shape), .3)
        r2 = (u / s.a) ** 2 + (v / s.b) ** 2; h = s.bulge * np.clip(1 - r2, 0, 1) ** .75
        return Q + s.n * (h + off)[..., None]
    def disc(s, name, mat, c, r, off, col=None, keys={}, n=40, m=9):
        """椭圆片。c、r 都按眼睛半宽半高的比例写。keys={键名:(中心移动)}"""
        th = np.linspace(0, 2 * np.pi, n, endpoint=False); k = np.linspace(.0, 1, m)[:, None] + 1e-3
        f = lambda c: s.P(s.a * (c[0] + r[0] * k * np.cos(th)), s.b * (c[1] + r[1] * k * np.sin(th)), off)
        C = None if col is None else col(k * np.cos(th), k * np.sin(th)).reshape(-1, 3)
        return mesh(name, f(c), grid_faces(m, n, True), mat, C, {q: f((c[0] + d[0], c[1] + d[1])) for q, d in keys.items()})

def lids(E, L, skin, open_=.84, slant=.0, lash=3, lash_len=.36, thick=.0088):
    """上下眼皮、眼线、睫毛。L 是 'L' 或 'R'。闭上时两片合在一条往下弯的线上，笑的时候合在往上拱的线上。"""
    M = mats(); a, b = E.a, E.b; el = lambda s: np.sqrt(np.clip(1 - s * s, 0, 1)); T = .0125
    out = lambda s: np.clip(-s, 0, 1)                                                # 越靠外眼角越大
    up = {'': lambda s: b * (el(s) * (open_ - slant * out(s) ** 1.5)),
          'blink' + L: lambda s: -b * .50 * el(s) ** 1.25, 'happy': lambda s: b * (.42 * el(s) ** 1.1 - .12 * (1 - el(s))),
          'worry': lambda s: b * el(s) * (open_ + .10 * np.clip(s, 0, 1) - .40 * out(s) ** 1.1), 'brave': lambda s: b * el(s) * (open_ - .10 - .34 * np.clip(s + .3, 0, 1.3))}
    dn = {'': lambda s: -b * .99 * el(s), 'blink' + L: up['blink' + L], 'happy': up['happy'], 'worry': lambda s: -b * .93 * el(s), 'brave': lambda s: -b * .88 * el(s)}
    S = np.sin(np.linspace(-np.pi / 2, np.pi / 2, 29)); t = np.r_[np.linspace(0, 1, 13) ** 1.3, 1.]; objs = []
    def sheet(edge, sg, thk):
        rim = sg * b * 1.12 * el(S); e = edge(S); V = rim + (e - rim) * t[:, None]
        off = -.003 + (thk + .003) * ss(0, .16 * b, np.abs(V - rim)); off[-1] = -.002        # 最后一行往里折，眼皮有厚度
        return E.P(np.broadcast_to(a * 1.09 * S, V.shape), V, off)
    for nm, W, sg in (('上眼皮', up, 1), ('下眼皮', dn, -1)):
        k = {q: sheet(f, sg, .0135 if sg > 0 else (.006 if not q else .009)) for q, f in W.items()}; base = k.pop('')
        objs.append(mesh(nm + L, base, grid_faces(len(t), len(S)), M['漆'], skin, k))
    # 眼线：贴着上眼皮的边，外眼角挑出去一点
    s2 = np.linspace(-1.13, 1.02, 31); sc = np.clip(s2, -1, 1); wing = np.clip(-s2 - .92, 0, 1); rr = thick * np.interp(s2, [-1.13, -.9, -.2, .7, 1.02], [.25, 1.1, 1.15, .8, .2]); th = np.linspace(0, 2 * np.pi, 9)[:-1]
    def line(q):
        f = up[q]; w = {'': .55, 'worry': .1, 'happy': -.5}.get(q, .25 if q.startswith('blink') else .3)
        v = f(sc)[:, None] + b * wing[:, None] * w + rr[:, None] * np.sin(th); return E.P((a * 1.04 * s2)[:, None] + 0 * v, v, .0115 + rr[:, None] * np.cos(th) * .8)
    k = {q: line(q) for q in up}; base = k.pop(''); objs.append(mesh('眼线' + L, base, grid_faces(31, 8, True), M['线'], None, k))
    # 睫毛：外眼角三根，睁着往上翘，闭上往下垂
    if lash:
        w = np.linspace(0, 1, 6); s0 = [-.98, -.80, -.56, -.3][:lash]
        def lashes(q):
            VV, FF, n0 = [], [], 0; shut = q.startswith('blink')
            for i, s1 in enumerate(s0):
                ln = b * lash_len * (1, .92, .72, .5)[i]; ang = np.radians((150, 128, 108, 95)[i]) if not shut else np.radians((205, 228, 246, 258)[i]); ang += (.0, .35)[q == 'worry']
                cu = -.5 if not shut else .45; A = ang + cu * w * (1, .9, .8, .7)[i]
                du = np.cumsum(np.r_[0, np.cos(A[1:])]) * ln / 5; dv = np.cumsum(np.r_[0, np.sin(A[1:])]) * ln / 5
                C = E.P(a * 1.03 * s1 + du, up[q](np.array(s1)) + dv, .012 + .020 * w); v, f = tube(C, thick * 1.0 * (1 - .80 * w), 7, E.n)
                VV.append(v); FF += [tuple(j + n0 for j in g) for g in f]; n0 += len(v)
            return np.concatenate(VV), FF
        k = {q: lashes(q)[0] for q in up}; base, F = lashes(''); k.pop(''); objs.append(mesh('睫毛' + L, base, F, M['线'], None, k))
    return objs

def eye(prims, center, az, el, a, b, side, skin, iris, bulge=.014, roll=0., brow=None, **k):
    """整只眼：眼白、虹膜、瞳仁、两点高光、眼皮、眼线、睫毛、眉毛。"""
    M = mats(); L = 'L' if side > 0 else 'R'; E = Eye(prims, center, az, el, a, b, bulge, roll, side); top, bot = lin(iris[0]), lin(iris[1])
    g = dict(gazex=(.15, 0), gazez=(0, .13)); g2 = dict(gazex=(.17, 0), gazez=(0, .145))
    O = [E.disc('眼白' + L, M['眼白'], (0, 0), (.985, .985), -.0015)]
    ic = lambda u, v: top + (bot - top) * (ss(.15, -.85, v) * (1 - .75 * ss(.80, 1., np.hypot(u, v))))[..., None]
    O.append(E.disc('虹膜' + L, M['虹膜'], (.02, -.01), (.845, .86), .0008, ic, g))
    O.append(E.disc('瞳仁' + L, M['虹膜'], (.02, .03), (.50, .53), .0016, lambda u, v: np.broadcast_to(lin('#0a0614'), u.shape + (3,)), g2))
    O.append(E.disc('高光大' + L, M['亮点'], (.27, .33), (.29, .25), .0018, None, dict(gazex=(.05, 0), gazez=(0, .05), brave=(-.12, -.34)), 24, 4))
    O.append(E.disc('高光小' + L, M['亮点'], (-.27, -.40), (.14, .115), .0018, None, dict(gazex=(.08, 0), gazez=(0, .06)), 20, 3))
    O += lids(E, L, skin, **k)
    if brow:
        w = np.linspace(-1, 1, 13); h0, ln, r, bc = brow; rr = r * np.sqrt(np.clip(1 - (w * .97) ** 4, 0, 1))
        def bw(q):
            v = {'': .16 * (1 - w * w) + .0 * w, 'worry': .20 * w + .10 * (1 - w * w) + .13, 'brave': -.36 * w - .20, 'happy': .30 * (1 - w * w) + .12, 'blink' + L: .1 * (1 - w * w) - .06}[q]
            return tube(E.P(a * (ln * w - .08), b * (h0 + v), .004), rr, 8, E.n)
        base, F = bw(''); O.append(mesh('眉' + L, base, F, bc, None, {q: bw(q)[0] for q in ('worry', 'brave', 'happy', 'blink' + L)}))
    return O

def mouth(prims, center, dfm, width, z0, smile, drop, line=.0085, up0=.10):
    """嘴是贴着口鼻的一条线，张开就是深色的口和一片舌头。角度从口鼻中心往外量。dfm(键, 点)->点 是皮肉跟着怎么动。"""
    M = mats(); S = np.sin(np.linspace(-np.pi / 2, np.pi / 2, 33)); e = np.sqrt(np.clip(1 - S * S, 0, 1))
    def curve(q):
        w, c, lo = width, up0, line / .17 * e ** .6
        if q == 'smile': w, c = width * 1.16, up0 + smile
        if q == 'open': lo, w, c = drop * e ** .8, width * .86, up0 * .8
        if q == 'worry': c = -up0 * .9
        if q == 'puff': w, c = width * .55, up0 * .2
        return w * S, z0 + c * np.abs(S) ** 1.8 * (1, .8)[q == 'worry'], lo
    def sh(q, lo0, hi0, off):
        ph, zz, lo = curve(q); t = np.linspace(0, 1, 9)[:, None]; th = zz + line / .34 * e ** .6 - lo * (lo0 + (hi0 - lo0) * t); ph = np.broadcast_to(ph, th.shape)
        D = np.stack([np.cos(th) * np.cos(ph), np.cos(th) * np.sin(ph), np.sin(th)], -1)
        return dfm(q, surf(prims, center, D, .45)) + D * (off + (.010 * np.sin(np.pi * t) * e if q == 'open' else 0 * th))[..., None]
    ks = ('smile', 'open', 'worry', 'puff'); F = grid_faces(9, 33)
    O = [mesh('嘴', sh('', 0, 1, .0016), F, M['口'], None, {q: sh(q, 0, 1, .0032 if q in ('smile', 'open') else .0016) for q in ks})]
    O.append(mesh('舌', sh('', .3, .7, -.012), F, M['舌'], None, {q: sh(q, .52, .96, .0032) if q == 'open' else sh(q, .3, .7, -.012) for q in ks}))
    return O

def body_keys(o, dfm, ks=('open', 'puff', 'smile')):
    V = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); add_keys(o, {k: dfm(k, V) for k in ks})

def ring(prims, c, axis, r, mat, name, n=64):
    """贴着身体绕一圈的绳。"""
    ax = nrm(axis); a = nrm(np.cross(ax, [0, 1., 0])); b = np.cross(ax, a); th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    D = np.cos(th)[:, None] * a + np.sin(th)[:, None] * b; P = surf(prims, np.broadcast_to(np.asarray(c, float), D.shape), D, .5) + D * r * .35
    T = nrm(np.roll(P, -1, 0) - np.roll(P, 1, 0)); A = nrm(np.cross(T, ax)); B = np.cross(T, A); q = np.linspace(0, 2 * np.pi, 10, endpoint=False)
    V = P[:, None] + r * (np.cos(q)[None, :, None] * A[:, None] * .8 + np.sin(q)[None, :, None] * B[:, None] * 1.25)
    F = [(i * 10 + j, i * 10 + (j + 1) % 10, ((i + 1) % n) * 10 + (j + 1) % 10, ((i + 1) % n) * 10 + j) for i in range(n) for j in range(10)]
    return mesh(name, V, F, mat), P

# ---------- 小马 ----------
def horse_joints():
    J = rig.horse_joints()
    for n in ('HL', 'HR'): J[n] = {k: (v[0] + .075, *v[1:]) for k, v in J[n].items()}
    for n in ('FL', 'FR'): J[n] = {k: (v[0] - .015, *v[1:]) for k, v in J[n].items()}
    J.update(hip=(-.20, 0, .60), mouth=(1.030, 0, .985), bell=(.575, 0, .665), lock=(.50, 0, 1.43), earL=(.43, .135, 1.385), earR=(.43, -.135, 1.385),
        mane=[(.34, 0, 1.33), (.25, 0, 1.11), (.20, 0, .90)], tail=[(-.42, 0, .74), (-.55, 0, .81), (-.70, 0, .76), (-.80, 0, .61)], tail_end=(-.83, 0, .41))
    return J

def horse_head():
    """头的几个形体，贴五官也用它算。"""
    return [lib.ell('head', (.565, 0, 1.180), (.296, .280, .288), COAT, k=.12), lib.ell('head', (.71, 0, 1.06), (.205, .205, .190), COAT, k=.12),
            lib.ell('head', (.850, 0, 1.005), (.172, .182, .142), CREAM, k=.12)]

def build_horse(R):
    if not hasattr(R, 'arm'): R.build()
    M, J = mats(), R.J; H = horse_head(); mc = np.array([.850, 0, 1.005])
    pr = [lib.ell('hip', (-.175, 0, .620), (.280, .250, .262), COAT), lib.ell('chest', (.05, 0, .60), (.32, .225, .225), COAT, k=.16), lib.ell('chest', (.26, 0, .625), (.265, .235, .255), COAT, k=.16),
          lib.cap('neck', (.33, 0, .76), (.51, 0, 1.06), .172, .150, COAT, k=.14)] + H
    for n in rig.LEGS:                                                               # 大腿粗、小腿细、蹄子圆，奶白的袜子让步子看得清
        q = J[n]; t, k, a, f = (np.array(q[i], float) for i in ('top', 'knee', 'ankle', 'foot')); h = n[0] == 'H'; y = np.sign(t[1])
        pr += [lib.cap(n + '_up', t + [0, -.02 * y, .03 if h else .01], k, .142 if h else .118, .083, COAT, k=.09), lib.cap(n + '_lo', k, a + [0, 0, .015], .081, .076, COAT, k=.03),
               lib.ell(n + '_hoof', f + [.012, 0, .052], (.108, .098, .062), INK, k=.022)]
    for sd, e in ((1, 'earL'), (-1, 'earR')):
        b = np.array(J[e], float); d = nrm([-.10, .22 * sd, 1.]); rt = np.stack([nrm(np.cross([0, 1., 0], d)), nrm(np.cross(d, nrm(np.cross([0, 1., 0], d)))), d], -1)
        pr += [lib.ell(e, b + d * .085, (.052, .068, .135), COAT, k=.05, rot=rt), lib.ell(e, b + d * .088 + rt[:, 0] * .030, (.030, .042, .098), '#f3a184', k=.012, rot=rt)]
    dots = [(-.27, -.24, .75, .036), (-.15, -.25, .80, .028), (-.36, -.21, .67, .028), (-.18, -.27, .68, .023), (-.29, -.17, .84, .026), (-.07, -.24, .73, .019)]; dots += [(x, -y, z, r) for x, y, z, r in dots]
    def paint(P, C):
        C = C.copy(); w = lambda k: k[:, None]; cr, bl = lin(CREAM), lin(BLUSH)
        bz = ss(.052, .036, np.abs(P[:, 1]) / (1 + 1.2 * ss(1.15, 1.40, P[:, 2]))) * ss(.60, .66, P[:, 0]) * ss(1.0, 1.05, P[:, 2]); C += (cr - C) * w(bz)      # 额头一道白
        for n in rig.LEGS:                                                           # 袜子上沿是一圈小波浪，边要利落
            f = np.array(J[n]['foot'], float); a = np.arctan2(P[:, 1] - f[1], P[:, 0] - f[0]); on = np.linalg.norm(P[:, :2] - f[:2], axis=1) < .19; e = P[:, 2] - .262 - .011 * np.sin(a * 5 + 1); h = P[:, 2] - .098
            C += (cr - C) * w(on * ss(.006, -.006, e) * ss(-.004, .004, h))
        for x, y, z, r in dots: C += (cr - C) * w(ss(r + .006, r - .006, np.linalg.norm(P - [x, y, z], axis=1) * 1.0 - .0))                                  # 屁股上几点雪
        for s in (1, -1): C += (lin('#f2605c') - C) * w(.80 * np.exp(-(np.linalg.norm((P - [.735, .215 * s, 1.005]) / [1, 1, .75], axis=1) / .060) ** 2))                  # 腮红
        return C
    body = lib.blob('小马', pr, M['漆'], voxel=.0125, ck=.006, extra_col=paint)
    def dfm(k, P):
        P = np.asarray(P, float); sh = P.shape; P = P.reshape(-1, 3); Q = P.copy(); d = P - mc; th = np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1])); fr = ss(.60, .80, P[:, 0]) * ss(1.25, 1.12, P[:, 2])
        if k == 'open': Q += (fr * ss(-.12, -.62, th))[:, None] * np.array([-.012, 0, -.040])
        if k in ('puff', 'smile'):
            for s in (1, -1):
                c = np.array([.775, .17 * s, 1.0 if k == 'puff' else 1.045]); g = np.exp(-(np.linalg.norm(P - c, axis=1) / (.10 if k == 'puff' else .075)) ** 2); Q += g[:, None] * np.array([.0, s, .15]) * (.045 if k == 'puff' else .014)
        return Q.reshape(sh)
    body_keys(body, dfm); lib.attach(body, R.arm); O = [body]
    # 鬃毛、刘海、尾巴：一瓣一瓣的大浪花，整块
    mp = []; r3 = [(.128, .055), (.125, .052), (.108, .045)]
    for i, p in enumerate(J['mane']):
        p = np.array(p, float); a, b = r3[i]; mp += [lib.cap(f'mane{i}', p + [.05, 0, .02], p + [-.12, 0, -.035], a, b * 1.25, INK, k=.035), lib.cap(f'mane{i}', p + [-.10, 0, -.03], p + [-.195, 0, .015], b * 1.2, .022, INK, k=.05)]
    p = np.array(J['lock'], float); mp += [lib.ell('lock', p + [-.05, 0, .0], (.115, .10, .088), INK, k=.05), lib.cap('lock', p + [.02, .01, .035], p + [.185, .02, -.02], .082, .068, INK, k=.05), lib.cap('lock', p + [.185, .02, -.02], p + [.275, .0, -.125], .066, .022, INK, k=.05),
           lib.cap('lock', p + [.10, -.05, .02], p + [.185, -.10, -.075], .055, .020, INK, k=.03)]
    O.append(lib.attach(lib.blob('鬃毛', mp, M['墨'], voxel=.012), R.arm))
    t = [np.array(q, float) for q in J['tail']] + [np.array(J['tail_end'], float)]; rr = [.052, .092, .122, .105, .030]
    O.append(lib.attach(lib.blob('尾巴', [lib.cap(f'tail{i}', t[i], t[i + 1], rr[i], rr[i + 1], INK, k=.05) for i in range(4)], M['墨'], voxel=.012), R.arm))
    # 脸
    f = []
    for sd in (1, -1):
        f += eye(H, (.59, 0, 1.13), np.radians(54), np.radians(7), .084, .114, sd, lin(COAT) * .93, ('#1a0d1e', '#a5541c'), bulge=.015, roll=.10, open_=.84, slant=.06, lash=3, brow=(1.42, .44, .0125, M['墨']))
        d = nrm([.80, .42 * sd, .34]); p = surf(H, mc, d); v, F = ball((0, 0, 0), (.010, .013, .017)); x = grad(H, p); y = nrm(np.cross([0, 0, 1.], x)); f.append(mesh('鼻孔', p - x * .004 + v @ np.stack([x, y, np.cross(x, y)]), F, M['口']))
    f += mouth(H, mc, dfm, 1.18, -.30, .30, .62, up0=.16)
    for o in f: lib.attach(o, R.arm, 'head')
    O += f
    c, _ = ring(pr[:4], (.425, 0, .84), (.50, 0, .86), .017, M['红绳'], '颈绳'); O.append(lib.attach(c, R.arm, 'chest')); return O

# ---------- 小羊 ----------
def lamb_joints():
    J = rig.lamb_joints(); J.update(mouth=(.462, 0, .545), bell=(.262, 0, .405), lock=(.27, 0, .80), earL=(.235, .135, .70), earR=(.235, -.135, .70), tail=[(-.235, 0, .42)], tail_end=(-.32, 0, .44)); return J

def lamb_head():
    return [lib.ell('head', (.275, 0, .640), (.168, .180, .164), SKIN, k=.07), lib.ell('head', (.395, 0, .570), (.066, .082, .056), SKIN, k=.07)]

def puffs(c, r, n, rad, seed, keep=lambda d: True):
    """椭球面上均匀撒一圈圆云。"""
    g = np.random.default_rng(seed); i = np.arange(n) + .5; z = 1 - 2 * i / n; t = np.pi * (1 + 5 ** .5) * i + g.uniform(0, 6); D = np.stack([np.sqrt(1 - z * z) * np.cos(t), np.sqrt(1 - z * z) * np.sin(t), z], -1)
    return [(np.asarray(c) + d * r, rad * g.uniform(.86, 1.14)) for d in D if keep(d)]

def build_lamb(R):
    if not hasattr(R, 'arm'): R.build()
    M, J = mats(), R.J; H = lamb_head(); mc = np.array([.385, 0, .575]); pr = list(H)
    for n in rig.LEGS:
        q = J[n]; t, k, a, f = (np.array(q[i], float) for i in ('top', 'knee', 'ankle', 'foot'))
        pr += [lib.cap(n + '_up', t, k, .056, .046, SKIN, k=.03), lib.cap(n + '_lo', k, a, .045, .043, SKIN, k=.02), lib.ell(n + '_hoof', f + [.006, 0, .031], (.060, .054, .037), INK, k=.012)]
    pr.append(lib.cap('neck', (.14, 0, .42), (.25, 0, .60), .095, .10, SKIN, k=.06))
    for sd, e in ((1, 'earL'), (-1, 'earR')):                                          # 耳朵耷拉着，像两片叶子
        b = np.array(J[e], float); d = nrm([-.10, .80 * sd, -.42]); x = nrm(np.cross(d, [0, 0, 1.]) * sd); rt = np.stack([d, x, np.cross(d, x)], -1); fw = np.array([1., 0, 0]); fw = nrm(fw - (fw @ d) * d)
        rt = np.stack([d, np.cross(fw, d), fw], -1); pr += [lib.ell(e, b + d * .085, (.108, .050, .030), SKIN, k=.03, rot=rt), lib.ell(e, b + d * .092 + fw * .016, (.074, .029, .020), '#ee8d74', k=.008, rot=rt)]
    def paint(P, C):
        C = C.copy(); bl = lin(BLUSH)
        for s in (1, -1): C += (bl - C) * (.70 * np.exp(-(np.linalg.norm((P - [.365, .125 * s, .583]) / [1, 1, .75], axis=1) / .036) ** 2))[:, None]
        C += (bl - C) * (.45 * np.exp(-(np.linalg.norm(P - [.47, 0, .605], axis=1) / .022) ** 2))[:, None]; return C                                       # 粉鼻头
    body = lib.blob('小羊', pr, M['漆'], voxel=.0085, wk=.022, ck=.004, extra_col=paint)
    def dfm(k, P):
        P = np.asarray(P, float); sh = P.shape; P = P.reshape(-1, 3); Q = P.copy(); d = P - mc; th = np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1])); fr = ss(.30, .38, P[:, 0]) * ss(.66, .60, P[:, 2])
        if k == 'open': Q += (fr * ss(-.10, -.60, th))[:, None] * np.array([-.006, 0, -.020])
        if k in ('puff', 'smile'):
            for s in (1, -1):
                c = np.array([.375, .120 * s, .545 if k == 'puff' else .585]); g = np.exp(-(np.linalg.norm(P - c, axis=1) / (.050 if k == 'puff' else .040)) ** 2); Q += g[:, None] * np.array([.12, s, .1]) * (.038 if k == 'puff' else .008)
        return Q.reshape(sh)
    body_keys(body, dfm); lib.attach(body, R.arm); O = [body]
    # 羊毛：一朵朵圆云揉成一整块，身上一团，头上一顶
    w = [lib.ell('hip', (-.09, 0, .375), (.17, .155, .145), WOOL), lib.ell('chest', (.08, 0, .385), (.16, .150, .145), WOOL, k=.08)]
    for p, r in puffs((0, 0, .372), (.190, .135, .118), 24, .098, 3, lambda d: d[2] > -.86): w.append(lib.ell('chest' if p[0] > 0 else 'hip', p, (r, r, r), WOOL, k=.012))
    w.append(lib.ell('tail0', (-.285, 0, .435), (.062, .062, .062), WOOL, k=.02))
    O.append(lib.attach(lib.blob('羊毛身', w, M['漆'], voxel=.0095, wk=.03, smooth=3), R.arm))
    c = [lib.ell('head', (.215, 0, .690), (.150, .150, .125), WOOL)]
    for p, r in puffs((.200, 0, .712), (.130, .146, .122), 20, .082, 11, lambda d: d[2] > -.55 and d[0] - .9 * d[2] < .30): c.append(lib.ell('head', p, (r, r, r), WOOL, k=.010))
    c += [lib.ell('lock', (.350, .012, .825), (.072, .074, .064), WOOL, k=.018), lib.ell('lock', (.300, -.070, .828), (.060, .058, .056), WOOL, k=.016), lib.ell('lock', (.295, .078, .836), (.060, .058, .056), WOOL, k=.016)]
    O.append(lib.attach(lib.blob('羊毛帽', c, M['漆'], voxel=.0085, wk=.025, smooth=3), R.arm)); f = []
    for sd in (1, -1): f += eye(H, (.27, 0, .625), np.radians(46), np.radians(1), .054, .070, sd, lin(SKIN) * .95, ('#150c26', '#5b4aa8'), bulge=.010, roll=.04, open_=.93, slant=.0, lash=2, lash_len=.36, thick=.0052, brow=(1.34, .40, .0082, lib.soft('羊眉', '#a8583c', .5)))
    d = nrm([1., 0, .20]); q = surf(H, mc, d); v, F = ball((0, 0, 0), (.012, .027, .017)); v[:, 1] *= .72 + .28 * ss(-.012, .010, v[:, 2]); f.append(mesh('鼻头', v + q, F, lib.soft('羊鼻', '#d9605a', .35, coat=.5)))
    f += mouth(H, mc, dfm, .72, -.36, .40, .60, line=.0085, up0=.22)
    for o in f: lib.attach(o, R.arm, 'head')
    O += f; c, _ = ring(w + pr + c, (.205, 0, .50), (.50, 0, .86), .011, M['红绳'], '羊颈绳'); O.append(lib.attach(c, R.arm, 'chest')); return O

# ---------- 灯笼 ----------
def build_lantern(power=26., name='灯笼'):
    M = mats(); m = bpy.data.materials.get('灯纸')
    if m is None:                                                                    # 中间透出暖黄，边上是朱红
        m = lib.soft('灯纸', '#7a0a06', .55); m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .2; nt = m.node_tree; b = nt.nodes['Principled BSDF']; w = nt.nodes.new('ShaderNodeLayerWeight'); w.inputs['Blend'].default_value = .42; r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
        e[0].position, e[0].color = .0, (*lib.srgb('#ffa23e'), 1); e[1].position, e[1].color = .95, (*lib.srgb('#8c0605'), 1)
        for t, c in ((.20, '#ff5216'), (.50, '#e01607')): x = e.new(t); x.color = (*lib.srgb(c), 1)
        nt.links.new(w.outputs['Facing'], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .84; m.cycles.emission_sampling = 'NONE'
    zc, hh = -.295, .118; a = np.linspace(-1, 1, 27); pf = np.c_[LAN_R * np.clip(1 - np.abs(a) ** 2.6, 0, 1) ** .5 * .62 + LAN_R * .38 * np.sqrt(np.clip(1 - a * a * .82, 0, 1)), zc + hh * a]
    P = [(*lathe(pf, 84, lambda t, i: 1 - .055 * np.abs(np.cos(t * 6)) ** 6 * np.sin(np.pi * i) ** .5), m)]
    cp = lambda z0, z1, r: np.array([(0, z0), (r * .8, z0), (r, z0 + (z1 - z0) * .2), (r, z0 + (z1 - z0) * .8), (r * .8, z1), (0, z1)])
    P += [(*lathe(cp(zc + hh - .012, zc + hh + .022, .075), 40), M['金']), (*lathe(cp(zc - hh - .018, zc - hh + .012, .078), 40), M['金'])]
    t = np.linspace(0, np.pi, 25); top = zc + hh + .012; P.append((*tube(np.c_[0 * t, .084 * np.cos(t) * (1 + .35 * np.sin(t)), top + (-top) * np.sin(t) ** .55], .0068, 8, [1, 0, 0]), M['金']))    # 提梁
    y = np.linspace(-.105, .105, 13); P.append((*tube(np.c_[0 * y, y, 0 * y], .0205 * (1 - (np.abs(y) / .112) ** 6), 14), M['木']))
    P.append((*lathe(np.array([(.046, -LAN_H + .050), (.052, -LAN_H + .046), (.058, -LAN_H + .02), (.064, -LAN_H), (0, -LAN_H)]), 72, lambda t, i: 1 - .10 * np.abs(np.cos(t * 9)) * ss(0, .4, i)), M['红绳']))      # 灯底一圈短穗
    o = join(name, P); o.visible_shadow = False                                       # 灯泡在里面，灯壳不挡自己的光
    L = bpy.data.lights.new(name + '光', 'POINT'); L.energy = power; L.color = (1., .52, .17); L.shadow_soft_size = .11; q = bpy.data.objects.new(name + '光', L); bpy.context.scene.collection.objects.link(q); q.parent = o; q.location = (0, 0, zc)
    c = bpy.data.collections.new(name + '不受灯'); c.objects.link(o); q.light_linking.receiver_collection = c; c.collection_objects[0].light_linking.link_state = 'EXCLUDE'      # 灯泡不照自己的壳，红才不会发白
    return o

def build_bell(name='铃铛', r=.052):
    M = mats(); a = np.linspace(-np.pi / 2, np.pi / 2, 19); z = -r * 1.32; P = [(*lathe(np.c_[np.cos(a) * r, np.sin(a) * r + z], 40), M['金'])]
    P.append((*lathe(np.array([(r * .98, z - r * .10), (r * 1.10, z - r * .07), (r * 1.10, z + r * .07), (r * .98, z + r * .10)]), 40), M['金']))
    t = np.linspace(-1, 1, 15); P.append((*tube(np.c_[0 * t, np.sin(t * 1.0) * r, z - np.cos(t * 1.0) * r], r * .10 * np.sqrt(1.02 - t * t), 8), M['线']))       # 底下一道缝
    t = np.linspace(0, np.pi * 2, 21); P.append((*tube(np.c_[0 * t, np.sin(t) * r * .26, -r * .24 + np.cos(t) * r * .24], r * .085, 8, [1, 0, 0]), M['金']))
    return join(name, P)
