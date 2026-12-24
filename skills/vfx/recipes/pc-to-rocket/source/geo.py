"""网格库。MESHES[键]() → bpy 网格（缓存），材质跟网格走。
局部坐标约定：平放的零件厚度在 z，朝外/朝上的一面是 +z；长条的长边在 y。"""
import bpy, math, os, warnings, numpy as np
warnings.filterwarnings('ignore', category=DeprecationWarning)
from layout import *
from place import ROOT
TEX = ROOT + '/tex'
_mat, _mesh = {}, {}

# ------------------------------------------------------------------ 材质
def _img(name, raw=False):
    im = bpy.data.images.get(name) or bpy.data.images.load(os.path.join(TEX, name))
    if raw: im.colorspace_settings.name = 'Non-Color'
    return im

def _principled(name, col, met=0., rough=.4, coat=0., brush=None, tex=None, aniso=0., spec=.5, sheen=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]; I = b.inputs
    I['Base Color'].default_value = (*col, 1); I['Metallic'].default_value = met; I['Roughness'].default_value = rough
    I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .12; I['Specular IOR Level'].default_value = spec
    if aniso: I['Anisotropic'].default_value = aniso
    if tex:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = _img(tex); nt.links.new(t.outputs[0], I['Base Color'])
    if brush:                                   # 拉丝：贴图只改粗糙度，便宜
        axis, lo, hi = brush
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); t = nt.nodes.new('ShaderNodeTexImage')
        t.image = _img('brush.png', True); t.projection = 'BOX' if axis != 'uv' else 'FLAT'
        mp.inputs['Scale'].default_value = (.35, .35, .35)
        if axis == 'y': mp.inputs['Rotation'].default_value = (0, 0, math.pi / 2)
        nt.links.new(tc.outputs['Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs[0])
        r = nt.nodes.new('ShaderNodeMapRange'); r.inputs[3].default_value = lo; r.inputs[4].default_value = hi
        nt.links.new(t.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], I['Roughness'])
    return m

def _glass():
    m = bpy.data.materials.new('glass'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); mx = nt.nodes.new('ShaderNodeMixShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .04
    tr.inputs[0].default_value = (.93, .96, .97, 1); f = nt.nodes.new('ShaderNodeFresnel'); f.inputs[0].default_value = 1.33
    geo_ = nt.nodes.new('ShaderNodeNewGeometry'); mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY_ADD'; mu.inputs[1].default_value = -1; mu.inputs[2].default_value = 1; m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'
    nt.links.new(geo_.outputs['Backfacing'], mu.inputs[0]); nt.links.new(mu.outputs[0], m2.inputs[0]); nt.links.new(f.outputs[0], m2.inputs[1])      # 只在正面算反射，免得斜看时背面全反射发黑
    for a, b in ((m2.outputs[0], mx.inputs[0]), (tr.outputs[0], mx.inputs[1]), (gl.outputs[0], mx.inputs[2]), (mx.outputs[0], o.inputs[0])): nt.links.new(a, b)
    return m

def _screen():
    m = bpy.data.materials.new('screen'); m.use_nodes = True; nt = m.node_tree
    b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]; t = nt.nodes.new('ShaderNodeTexImage'); t.image = _img('wall.png'); t.extension = 'EXTEND'
    b.inputs['Base Color'].default_value = (.01, .01, .012, 1); b.inputs['Roughness'].default_value = .35
    nt.links.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.15
    return m

_MATS = {
    'alu':   lambda: _principled('alu', (.79, .80, .82), 1, .3, brush=('y', .34, .56)),
    'blast': lambda: _principled('blast', (.70, .71, .73), 1, .42),
    'ring':  lambda: _principled('ring', (.80, .80, .815), 1, .27),
    'edge':  lambda: _principled('edge', (.92, .92, .93), 1, .12),
    'kapton': lambda: _principled('kapton', (.62, .235, .035), .1, .45, coat=.12),
    'jacket': lambda: _principled('jacket', (.022, .022, .025), 0, .34, coat=.25),
    'black': lambda: _principled('black', (.018, .018, .02), 0, .5),
    'bezel': lambda: _principled('bezel', (.03, .03, .034), .6, .38),
    'back':  lambda: _principled('back', (.17, .18, .20), 1, .38),
    'steel': lambda: _principled('steel', (.42, .42, .44), 1, .22),
    'screw': lambda: _principled('screw', (.62, .62, .64), 1, .22),
    'slot':  lambda: _principled('slot', (.05, .05, .05), 1, .5),
    'nick':  lambda: _principled('nick', (.75, .73, .69), 1, .25),
    'cu':    lambda: _principled('cu', (.90, .44, .26), 1, .2),
    'cufin': lambda: _principled('cufin', (.86, .42, .25), 1, .3),
    'gold':  lambda: _principled('gold', (.95, .68, .30), 1, .25),
    'cell':  lambda: _principled('cell', (.86, .20, .025), 0, .36, coat=.5),
    'white': lambda: _principled('white', (.72, .72, .70), 0, .45),
    'fan':   lambda: _principled('fan', (.035, .036, .04), .2, .35),
    'plast': lambda: _principled('plast', (.62, .62, .60), 0, .5),
    'silic': lambda: _principled('silic', (.55, .57, .60), 0, .35),
    'rubber':lambda: _principled('rubber', (.03, .03, .032), 0, .75),
    'mlcc':  lambda: _principled('mlcc', (.36, .22, .12), 0, .45),
    'resis': lambda: _principled('resis', (.03, .03, .035), 0, .4),
    'tin':   lambda: _principled('tin', (.78, .78, .77), 1, .3),
    'ind':   lambda: _principled('ind', (.10, .10, .11), .3, .5),
    'sub':   lambda: _principled('sub', (.03, .16, .11), 0, .35),
    'die':   lambda: _principled('die', (.20, .21, .25), .8, .1),
    'keys':  lambda: _principled('keys', (0, 0, 0), 0, .42, tex='keys.png'),
    'pcb':   lambda: _principled('pcb', (0, 0, 0), 0, .33, coat=.25, tex='pcb.png'),
    'chip':  lambda: _principled('chip', (0, 0, 0), 0, .42, tex='chip.png'),
    'pad':   lambda: _principled('pad', (.60, .61, .63), .9, .33),
    'glass': _glass, 'screen': _screen,
}
def mat(n):
    if n not in _mat: _mat[n] = _MATS[n]()
    return _mat[n]

# ------------------------------------------------------------------ 建模小工具
class G:
    """攒顶点和面。面带材质号，可选 uv 函数。"""
    def __init__(s): s.v, s.f, s.m = [], [], []
    def add(s, v, f, m=0):
        o = len(s.v); s.v += [tuple(map(float, p)) for p in v]; s.f += [tuple(i + o for i in q) for q in f]; s.m += [m] * len(f); return s
    def loft(s, loops, m=0, cap=(1, 1), closed=False, capm=None):
        """一串同点数的环，相邻环连成四边形。环逆时针看向 +方向时法线朝外。"""
        n = len(loops[0]); v = [p for L in loops for p in L]; f = []; K = len(loops)
        for a in range(K if closed else K - 1):
            b = (a + 1) % K
            for i in range(n): j = (i + 1) % n; f.append((a * n + i, a * n + j, b * n + j, b * n + i))
        mm = [m] * len(f)
        if not closed:
            if cap[0]: f.append(tuple(range(n))[::-1]); mm.append(m)
            if cap[1]: f.append(tuple((K - 1) * n + i for i in range(n))); mm.append(m if capm is None else capm)
        o = len(s.v); s.v += [tuple(map(float, p)) for p in v]; s.f += [tuple(i + o for i in q) for q in f]; s.m += mm; return s
    def move(s, d, start=0):
        s.v[start:] = [(a + d[0], b + d[1], c + d[2]) for a, b, c in s.v[start:]]; return s
    def rot(s, axis, start=0):   # 轴轮换：'x' 把 z 轴转到 x；'y' 把 z 轴转到 y
        if axis == 'x': s.v[start:] = [(c, a, b) for a, b, c in s.v[start:]]
        if axis == 'y': s.v[start:] = [(b, c, a) for a, b, c in s.v[start:]]
        return s
    def done(s, name, mats, uv=None, sharp=32):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); 
        for x in mats: me.materials.append(mat(x))
        me.polygons.foreach_set('material_index', s.m); me.polygons.foreach_set('use_smooth', [True] * len(s.f))
        if uv:
            l = me.uv_layers.new(); co = np.array(s.v)[[i for q in s.f for i in q]]; l.data.foreach_set('uv', np.asarray(uv(co), 'f').ravel())
        import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        me.update(); me.set_sharp_from_angle(angle=math.radians(sharp)); return me

def rrect(w, h, r, seg=4):
    p = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg); p.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return p

def plate(g, w, h, t, r=.03, b=.015, seg=2, m=0, z0=0., top=None):
    """圆角板，上下棱都倒一点边，z 从 z0 到 z0+t。"""
    L = [(b, z0), (0, z0 + b), (0, z0 + t - b), (b, z0 + t)]
    return g.loft([[(x, y, z) for x, y in rrect(w - 2 * o, h - 2 * o, max(r - o, .002), seg)] for o, z in L], m, capm=top)

def circ(r, z, n): return [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z) for i in range(n)]
def revolve(g, prof, n=48, m=0, closed=True, cap=(1, 1)):
    """prof: (r,z) 列表。closed=首尾相接的环形截面，外侧往上走再从内侧下来。"""
    return g.loft([circ(r, z, n) for r, z in prof], m, cap=cap, closed=closed)
def cyl(g, r, z0, z1, n=20, b=.02, m=0):
    return g.loft([circ(r - b, z0, n), circ(r, z0 + b, n), circ(r, z1 - b, n), circ(r - b, z1, n)], m)

def holeplate(w, h, t, R, b=.015, n=96, r=.03):
    """方板掏圆孔，外框点和孔点一一对应。"""
    g = G(); W, H = w / 2, h / 2; out, inn = [], []
    ang = [2 * math.pi * i / n for i in range(n)]
    for a in (math.atan2(H, W), math.pi - math.atan2(H, W), math.pi + math.atan2(H, W), 2 * math.pi - math.atan2(H, W)):
        ang[min(range(n), key=lambda i: abs(ang[i] - a))] = a      # 四个角一定落点
    for a in ang:
        c, s = math.cos(a), math.sin(a); k = min(W / max(abs(c), 1e-9), H / max(abs(s), 1e-9)); out.append((c * k, s * k)); inn.append((c * R, s * R))
    ins = lambda p, o: (p[0] * (W - o) / W, p[1] * (H - o) / H); ex = lambda p, o: (p[0] * (R + o) / R, p[1] * (R + o) / R)
    loops = [[(*ins(p, b), 0) for p in out], [(*p, b) for p in out], [(*p, t - b) for p in out], [(*ins(p, b), t) for p in out],
             [(*ex(p, b), t) for p in inn], [(*p, t - b) for p in inn], [(*p, b) for p in inn], [(*ex(p, b), 0) for p in inn]]
    return g.loft(loops, closed=True)

def bar(w, h, L, b=.03, m=0, g=None):
    """长条，截面 w(x)×h(z)，沿 y，中心在原点。"""
    g = g or G(); s = len(g.v)
    sec = lambda o: [(x, z) for x, z in rrect(w - 2 * o, h - 2 * o, max(b - o, .002), 2)]
    g.loft([[(z, x, y) for x, z in sec(o)] for o, y in ((b * .7, -L / 2), (0, -L / 2 + b * .7), (0, L / 2 - b * .7), (b * .7, L / 2))], m)   # 局部 (z,x) 逆时针 → 法线朝外
    g.v[s:] = [(b_, c, a) for a, b_, c in g.v[s:]]; return g

# ------------------------------------------------------------------ 各种零件
def rib():
    """行李箱竖棱：底平，正面鼓起，两头收圆。"""
    w, t, L = RW, RT, RL; e = .07; N = 9
    top = [(w / 2 * math.cos(math.pi * i / N), e + (t - e) * math.sin(math.pi * i / N) ** .8) for i in range(N + 1)]
    sec = [(-w / 2 + .012, 0), (w / 2 - .012, 0), (w / 2, .012)] + top + [(-w / 2, .012)]
    def lp(k, y): return [(x * (1 - (1 - k) * .10), max(0, z) * (k if z > .02 else 1), y) for x, z in sec]
    g = G(); ys = [(.30, -L / 2), (.72, -L / 2 + .04), (.93, -L / 2 + .10), (1, -L / 2 + .2), (1, L / 2 - .2), (.93, L / 2 - .10), (.72, L / 2 - .04), (.30, L / 2)]
    g.loft([lp(k, y)[::-1] for k, y in ys]); g.v = [(x, y, z) for x, z, y in g.v]; return g.done('rib', ['alu'], sharp=40)

def screw(R=.17, H=.24, b=.0):
    """沉头梅花螺丝：头朝 +z，杆朝下。"""
    g = G(); n = 24
    g.loft([circ(min(.07, R * .5), -H, 24), circ(min(.075, R * .55), -.09, 24), circ(R * .9, -.03, 24), circ(R, 0, 24), circ(R, .03, 24), circ(R - .025, .05, 24), circ(.58 * R, .05, 24)], 0, cap=(1, 0))
    star = [((.5 if i % 4 < 2 else .36) * R * math.cos(2 * math.pi * i / n), (.5 if i % 4 < 2 else .36) * R * math.sin(2 * math.pi * i / n)) for i in range(n)]
    g.loft([circ(.58 * R, .05, 24), [(x, y, .05) for x, y in star], [(x, y, -.01) for x, y in star]], 1, cap=(0, 1)); return g.done('screw', ['screw', 'slot'])

def ring_mesh(R, i):
    tab, t, n = (BIG, BIG_T, 96) if R == 'B' else (SML, SML_T, 56); r0, r1 = tab[i]; h = RH; b = .02
    g = G()
    if r1 == 0:     # 中心相位锥
        pr = [(r0 - b, 0), (r0, b), (r0, .12)] + [(r0 * math.cos(math.pi / 2 * k / 8) ** .85, .12 + (h - .12) * (math.sin(math.pi / 2 * k / 8)) ** 1.25) for k in range(1, 8)] + [(r0 * .03, h)]
        return revolve(g, pr, 40, closed=False).done('plug' + R, ['edge'])
    f = lambda z: r0 + (r1 - r0) * z / h
    pr = [(r0 - b, 0), (r0, b), (f(h - .09), h - .09), (r1 + .006, h - .05), (r1, h - b), (r1 - b, h), (r1 - t + b, h), (r1 - t, h - b), (r0 - t, b), (r0 - t + b, 0)]
    revolve(g, pr, n); g.m = [1 if q // n in (3, 4, 5, 6) else 0 for q in range(len(g.f))]
    return g.done('ring%s%d' % (R, i), ['ring', 'edge'], sharp=28)

def key(i):
    k = KEYS[i]; w, h = k['w'], k['h']; t = .30; g = G()
    L = [(.02, 0), (.0, .03), (.02, t - .07), (.045, t - .025), (.085, t - .003), (.13, t)]
    loops = [[(x, y, z) for x, y in rrect(w - 2 * o, h - 2 * o, max(.16 - o * .6, .02), 5)] for o, z in L]
    n = len(loops[0])
    for o, dz in ((.35, -.012), ):     # 顶面微凹
        loops.append([(x * (1 - 2 * o / 1.45), y * (1 - 2 * o / 1.45), t + dz) for x, y, z in loops[5]])
    g.loft(loops); cols = 10; rows = -(-len(KEYS) // cols); lm = max(w, h)
    def uv(co):
        u = np.clip(co[:, 0] / lm, -.49, .49) + .5; v = np.clip(co[:, 1] / lm, -.49, .49) + .5
        return np.stack([(i % cols + u) / cols, 1 - (i // cols + 1 - v) / rows], -1)
    return g.done('key%d' % i, ['keys'], uv, sharp=50)

def tile(col, row, layer):
    w, h = TW - .005, TH - .005
    if layer == 'glass': return plate(G(), w, h, .06, .006, .003, 1).done('tglass', ['glass'])
    if layer == 'back':
        g = plate(G(), w, h, .08, .02, .01, 1)
        for y in (-3.4, 0, 3.4): plate(g, .5, 1.6, .012, .04, .004, 2, 1, z0=-.012 + .0)
        return g.done('tback', ['back', 'bezel'])
    uv = lambda co: np.stack([(col + .5 + co[:, 0] / TW) / TC, (row + .5 + co[:, 1] / TH) / TR], -1)
    return plate(G(), w, h, .05, .004, .002, 1).done('temit%d_%d' % (col, row), ['screen'], uv)

def cell():
    g = G(); r, L = .52, 6.30; n = 32       # 沿 z 建，再转到 y
    g.loft([circ(r - .10, 0, n), circ(r - .05, 0, n), circ(r, .05, n), circ(r, L - .12, n), circ(r - .03, L - .07, n), circ(r - .10, L - .06, n)], 0, cap=(1, 0))
    g.loft([circ(r - .10, L - .06, n), circ(.21, L - .06, n), circ(.21, L - .02, n), circ(.18, L, n)], 1, cap=(0, 1))
    a = len(g.v); g.loft([circ(r + .004, 1.0, n), circ(r + .004, 1.5, n)], 2, cap=(0, 0))      # 白色腰线
    g.loft([circ(r + .004, 1.62, n), circ(r + .004, 1.70, n)], 2, cap=(0, 0))
    g.move((0, 0, -L / 2)); g.v = [(x, z, -y) for x, y, z in g.v]; return g.done('cell', ['cell', 'nick', 'white'])

def hub():
    g = G(); cyl(g, 1.05, 0, .78, 40, .05); revolve(g, [(.8, .775), (.8, .80), (.45, .80), (.45, .775)], 40, 1); return g.done('hub', ['fan', 'nick'])
def blade():
    """离心扇叶：薄弧片，竖立，根在 r=1.05，梢在 r=2.70。"""
    g = G(); N = 8; top, bot = [], []
    for z in (0.03, .76):
        a, b = [], []
        for i in range(N + 1):
            u = i / N; r = 1.07 + 1.63 * u; th = .55 * u ** 1.4; h = .030 * (1 - .5 * u)
            c, s = math.cos(th), math.sin(th); a.append((r * c - h * s, r * s + h * c, z)); b.append((r * c + h * s, r * s - h * c, z))
        top.append(b + a[::-1])
    g.loft(top); return g.done('blade', ['fan'], sharp=60)
def fanframe():
    g = G(); revolve(g, [(2.95, 0), (2.95, .06), (2.80, .06), (2.80, 0)], 72)
    revolve(g, [(.75, -.02), (.75, .015), (.02, .015), (.02, -.02)], 32)
    for k in range(3):
        s = len(g.v); plate(g, 2.2, .16, .03, .02, .005, 1, z0=-.02); g.move((1.78, 0, 0), s); a = 2 * math.pi * k / 3
        g.v[s:] = [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z) for x, y, z in g.v[s:]]
    return g.done('fanframe', ['nick'])

PIPE = [(3.32, 8.3), (3.31, 7.4), (3.24, 6.6), (2.94, 5.5), (2.86, 4.5), (3.32, 3.3), (3.77, 2.2), (4.13, 1.3), (4.27, .85)]   # 沿喷管外壁的 (半径, 高)
PC = (3.4, 4.6)
def pipe():
    """扁一点的铜管，躺在 xy 平面里：x=沿长，y=弯。"""
    P = np.array(PIPE); from_t = np.linspace(0, 1, len(P)); t = np.linspace(0, 1, 34)
    from scipy.interpolate import CubicSpline
    c = CubicSpline(from_t, P)(t); d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; g = G(); n = 14; loops = []
    for j, (p, q) in enumerate(zip(c, d)):
        e = min(j, len(c) - 1 - j); k = (.45, .85, 1)[min(e, 2)]
        nrm = np.array([-q[1], q[0]]); L = []
        for i in range(n):
            a = 2 * math.pi * i / n; u, z = .18 * k * math.cos(a), .14 * k * math.sin(a)
            w = p + nrm * u; L.append((w[1] - PC[1], w[0] - PC[0], z))
        loops.append(L)
    g.loft(loops); return g.done('pipe', ['cu'], sharp=60)

def fin(): return plate(G(), 1.0, .62, .030, .02, .004, 1).done('fin', ['cufin'])     # 薄铜片，厚在 z

def pcb(w, h, seed):
    r = np.random.default_rng(seed); u0, v0 = r.uniform(0, .5, 2)
    return plate(G(), w, h, .10, .04, .008, 1, top=0).done('pcb', ['pcb'], lambda co: np.stack([u0 + (co[:, 0] + w / 2) / 9, v0 + (co[:, 1] + h / 2) / 9], -1))
def ic(w, h, t=.11):
    g = plate(G(), w, h, t, .02, .012, 1); 
    for k in range(int(w / .16)):       # 两侧小脚
        for sy in (-1, 1):
            s = len(g.v); plate(g, .06, .07, .03, .005, .003, 1, 1); g.move(((k - (int(w / .16) - 1) / 2) * .16, sy * (h / 2 + .03), .0), s)
    return g.done('ic', ['chip', 'tin'], lambda co: np.stack([co[:, 0] / max(w, h) + .5, co[:, 1] / max(w, h) + .5], -1))
def smd(kind):
    w, h, t = {'cap': (.24, .13, .12), 'res': (.22, .12, .06), 'big': (.34, .22, .17)}[kind]; g = G()
    g.add(*_box(w * .56, h, t, 0, 0, 0), 0)
    for s in (-1, 1): g.add(*_box(w * .22, h + .008, t + .008, s * w * .39, 0, 0), 1)
    return g.done('smd' + kind, ['resis' if kind == 'res' else 'mlcc', 'tin'])
def _box(w, h, t, x, y, z):
    v = [(x + sx * w / 2, y + sy * h / 2, z + sz * t) for sz in (0, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
def led(): g = G(); g.add(*_box(.20, .12, .05, 0, 0, 0)); g.add(*_box(.12, .08, .055, 0, 0, 0), 1); return g.done('led', ['tin', 'white'])
def inductor(): g = plate(G(), .46, .46, .22, .08, .03, 3); return g.done('ind', ['ind'])
def can(): g = G(); cyl(g, .17, 0, .30, 18, .03); return g.done('can', ['nick'])
def package(): g = plate(G(), 2.3, 2.3, .07, .05, .01, 2); plate(g, 1.25, 1.05, .05, .02, .008, 1, 1, z0=.07); return g.done('pkg', ['sub', 'die'])
def coldplate(): return plate(G(), 2.5, 2.5, .12, .12, .02, 3).done('cold', ['cu'])
def usb():
    """接口铁壳：开口朝 +z。"""
    g = G(); o = rrect(.92, .36, .15, 5); i = rrect(.84, .28, .11, 5)
    g.loft([[(x, y, 0) for x, y in o], [(x, y, .62) for x, y in o], [(x, y, .62) for x, y in i], [(x, y, .10) for x, y in i]], 0, cap=(1, 1), capm=1)
    plate(g, .56, .07, .40, .01, .005, 1, 2, z0=.10); return g.done('usb', ['nick', 'black', 'black'])
def driver(R):
    g = G(); revolve(g, [(R - .02, 0), (R, .02), (R, .30), (R - .03, .33), (R * .86, .33), (R * .80, .30), (R * .3, .14), (.02, .14)], 56, closed=False); return g.done('drv', ['black'], sharp=25)
def scissor():
    g = G()
    for s in (-1, 1): st = len(g.v); plate(g, .09, .86, .03, .02, .004, 1); g.move((s * .40, 0, 0), st)
    for s in (-1, 1): st = len(g.v); plate(g, .72, .08, .03, .01, .004, 1); g.move((0, s * .36, 0), st)
    return g.done('sciss', ['plast'])
def scissor2():
    g = G()
    for s in (-1, 1): st = len(g.v); plate(g, .08, .60, .03, .02, .004, 1); g.move((s * .31, 0, 0), st)
    for s in (-1, 1): st = len(g.v); plate(g, .54, .08, .03, .01, .004, 1); g.move((0, s * .25, 0), st)
    return g.done('sciss2', ['plast'])
def dome(): g = G(); revolve(g, [(.17, 0), (.17, .02), (.11, .065), (.06, .07)], 18, closed=False); return g.done('dome', ['silic'])
def tray(w, h): return plate(G(), w, h, .06, .05, .012, 2).done('tray', ['black'])
def slab(w, h, m='blast'): return plate(G(), w, h, DT, .03, .015, 2).done('slab', [m])
def touchpad(): return plate(G(), 12.5, 6.10, .13, .22, .02, 6).done('pad', ['pad'])
def corner(h):
    """机身圆角：外侧四分之一圆，内侧直角。"""
    g = G(); R, b = 1.0, .03; pts = [(R * math.cos(math.radians(a)), R * math.sin(math.radians(a))) for a in np.linspace(0, 90, 11)] + [(0, .5), (.5, .5), (.5, 0)]
    def shr(p):
        r = math.hypot(*p)
        if r > .9: return (p[0] * (R - b) / R, p[1] * (R - b) / R)
        return p
    g.loft([[(*shr(p), 0) for p in pts], [(*p, b) for p in pts], [(*p, h - b) for p in pts], [(*shr(p), h) for p in pts]]); return g.done('corner', ['blast'], sharp=30)
def ported(L, w, h):
    """侧墙：一条铝边，外侧面上有几个接口凹窗。外侧 = +x。"""
    g = bar(w, h, L, .035)
    for k, (y, a, b) in enumerate([(9.3, .92, .36), (6.2, .92, .36), (4.2, .92, .36), (-7.6, .42, .42)]):
        s = len(g.v); plate(g, b, a, .004, .14, .001, 4, 1); g.v[s:] = [(w / 2 + z, y + yy, -xx) for xx, yy, z in g.v[s:]]
    return g.done('ported', ['blast', 'black'])
def barmesh(w, h, L, m='blast', b=.035): return bar(w, h, L, b).done('bar', [m])
def camera():
    g = plate(G(), 7.4, .50, .18, .03, .015, 2); s = len(g.v); cyl(g, .15, .175, .19, 20, .004, 1); s = len(g.v); cyl(g, .05, .175, .185, 12, .002, 1); g.move((.7, 0, 0), s); return g.done('camera', ['bezel', 'glass'])
def tube(R, L, m, b=.05): g = G(); cyl(g, R, -L / 2, L / 2, 32, b); return g.done('tube', [m])      # 沿 z
def barrel():
    g = G(); L = 2.5; revolve(g, [(.30, -L / 2), (.33, -L / 2 + .03), (.33, -.45), (.30, -.42), (.30, .42), (.33, .45), (.33, L / 2 - .03), (.30, L / 2), (.17, L / 2), (.16, L / 2 - .02), (.16, -L / 2 + .02), (.17, -L / 2)], 32); return g.done('barrel', ['steel'])
def flex():
    """聚酰亚胺软排线，预弯成形：沿 y，一头拱起一道应力弯，面上走铜线，两头补强片加金手指。"""
    L, w, t = 9.7, .62, .035; ys = np.concatenate([[-L / 2], np.linspace(-L / 2 + .6, 1.6, 6), np.linspace(1.75, 3.45, 15), [L / 2 - .6, L / 2]])
    lift = lambda y: .12 * math.sin(math.pi * min(1, max(0, (y - 1.75) / 1.7))) ** 2; g = G()
    def strip(x0, x1, z0, z1, Y, m): g.loft([[(x0, y, lift(y) + z0), (x1, y, lift(y) + z0), (x1, y, lift(y) + z1), (x0, y, lift(y) + z1)] for y in Y], m)
    strip(-w / 2, w / 2, 0, t, ys, 0)
    for k in range(5): x = (k - 2) * .112; strip(x - .030, x + .030, t - .004, t + .007, ys[1:-1], 1)
    for s in (-1, 1):
        n = len(g.v); plate(g, .74, .56, .07, .05, .010, 2, 2); g.move((0, s * (L / 2 - .28), 0), n)
        for k in range(7): n = len(g.v); plate(g, .062, .36, .014, .008, .003, 1, 3, z0=.066); g.move(((k - 3) * .094, s * (L / 2 - .24), 0), n)
    return g.done('flex', ['kapton', 'cu', 'black', 'gold'], sharp=40)
COAX_W, COAX_H = 1.93, 3.2
def coax():
    """细同轴线束：三根黑线并成一个 U 弯，两头金属插头。躺在 xy 平面，插头朝 +y。"""
    g = G(); R = COAX_W / 2; yt, yb = COAX_H / 2 - .40, -COAX_H / 2 + R + .16; n = 10
    for k in range(3):
        r = R + (k - 1) * .135; pts = [(-r, yt, 0, -1)] + [(r * math.cos(a), yb + r * math.sin(a), -math.sin(a), math.cos(a)) for a in np.linspace(math.pi, 2 * math.pi, 25)] + [(r, yt, 0, 1)]
        g.loft([[(x + dy * .066 * math.cos(q), y - dx * .066 * math.cos(q), .066 * math.sin(q)) for q in [2 * math.pi * i / n for i in range(n)]] for x, y, dx, dy in pts], 0)
    for s in (-1, 1):
        n0 = len(g.v); plate(g, .46, .34, .20, .04, .015, 2, 1, z0=-.10); g.move((s * R, yt + .15, 0), n0)
        n0 = len(g.v); plate(g, .36, .12, .12, .03, .010, 2, 2, z0=-.06); g.move((s * R, yt + .34, 0), n0)
        n0 = len(g.v); plate(g, .43, .10, .17, .03, .010, 2, 2, z0=-.085); g.move((s * R, yb + .15, 0), n0)     # 扎线箍
    return g.done('coax', ['jacket', 'nick', 'gold'], sharp=40)
def foot(): g = G(); cyl(g, .72, 0, ZB, 36, .05); return g.done('foot', ['rubber'])

MESHES = {
    'rib': rib, 'screw': screw, 'cell': cell, 'hub': hub, 'blade': blade, 'fanframe': fanframe, 'pipe': pipe, 'fin': fin,
    'cap': lambda: smd('cap'), 'res': lambda: smd('res'), 'bigcap': lambda: smd('big'), 'ind': inductor, 'can': can, 'pkg': package, 'cold': coldplate,
    'usb': usb, 'woofer': lambda: driver(3.05), 'tweeter': lambda: driver(1.18), 'sciss': scissor, 'sciss2': scissor2, 'dome': dome,
    'touchpad': touchpad, 'camera': camera, 'foot': foot, 'flex': flex, 'coax': coax, 'tglass': lambda: tile(0, 0, 'glass'), 'tback': lambda: tile(0, 0, 'back'),
    'led': led, 'drvic': lambda: ic(.52, .52, .07), 'barrel': barrel, 'pin': lambda: tube(.145, 2.44, 'gold', .03), 'spine': lambda: tube(.33, 8.02, 'alu'), 'spineS': lambda: tube(.33, 1.98, 'alu'), 'screwS': lambda: screw(.10, .12),
    'stab': lambda: barmesh(.09, .07, 5.0, 'steel', .02),
    'palm': lambda: holeplate(PALM, PALM, DT, 3.98).done('palm', ['blast']), 'twplate': lambda: holeplate(3.58, 3.18, DT, 1.41, n=64).done('twplate', ['blast']),
    'cornerB': lambda: corner(DECK - .0), 'cornerL': lambda: corner(LT),
}
for i in range(len(KEYS)): MESHES['key%d' % i] = (lambda i=i: key(i))
for i in range(len(BIG)): MESHES['ringB%d' % i] = (lambda i=i: ring_mesh('B', i))
for i in range(len(SML)): MESHES['ringS%d' % i] = (lambda i=i: ring_mesh('S', i))
for c in range(TC):
    for r in range(TR): MESHES['temit%d_%d' % (c, r)] = (lambda c=c, r=r: tile(c, r, 'emit'))

def reg(key, fn):
    """parts.py 里带尺寸的零件（板、边框、电路板）按需登记。"""
    if key not in MESHES: MESHES[key] = fn
    return key
def get(key):
    if key not in _mesh: _mesh[key] = MESHES[key](); _mesh[key].name = key
    return _mesh[key]
