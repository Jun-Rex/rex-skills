"""房间里的东西，全部代码建模。每个函数往场景里放一件，返回物体。不带品牌、不带可读文字。单位米。"""
import bpy, bmesh, numpy as np
from math import radians as rad, sin, cos, pi, sqrt
from mathutils import Matrix, Vector
import room_textures as T
from room_camera import SCR, GLASS, TOP

# ---------------- 材质 ----------------
def srgb(h): c = T.hexc(h) if isinstance(h, str) else np.asarray(h, float); return tuple(np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))
def img(name, a, data=False):
    """numpy (h,w,3) 或 (h,w) → Blender 图"""
    if a.ndim == 2: a = np.repeat(a[..., None], 3, 2)
    h, w = a.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=False, is_data=data); im.pixels.foreach_set(np.concatenate([a, np.ones((h, w, 1))], 2).astype(np.float32).ravel()); im.update(); im.pack(); return im
class M:
    """一个材质，附带常用的接线办法"""
    def __init__(s, name, col='#808080', rough=.5, spec=.5, coat=0, coatr=.1, metal=0, em=None, ems=0):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.nt = s.m.node_tree; s.p = s.nt.nodes['Principled BSDF']; s.set('Base Color', (*srgb(col), 1)); s.set('Roughness', rough); s.set('Specular IOR Level', spec); s.set('Metallic', metal); s.set('Coat Weight', coat); s.set('Coat Roughness', coatr)
        if em: s.set('Emission Color', (*srgb(em), 1)); s.set('Emission Strength', ems)
    def set(s, k, v): s.p.inputs[k].default_value = v; return s
    def n(s, t, **k):
        x = s.nt.nodes.new('ShaderNode' + t)
        for a, v in k.items(): setattr(x, a, v)
        return x
    def ln(s, a, b): s.nt.links.new(a, b)
    def co(s, kind='Object', scale=None, obj=None):
        t = s.n('TexCoord'); o = t.outputs[kind]
        if obj: t.object = obj
        if scale is None: return o
        mp = s.n('Mapping'); mp.inputs['Scale'].default_value = scale; s.ln(o, mp.inputs['Vector']); return mp.outputs[0]
    def noise(s, scale, detail=2, co=None): x = s.n('TexNoise'); x.inputs['Scale'].default_value = scale; x.inputs['Detail'].default_value = detail; s.ln(co or s.co(), x.inputs['Vector']); return x.outputs[0]
    def tex(s, im, co, ext='REPEAT'): x = s.n('TexImage', image=im, extension=ext); s.ln(co, x.inputs[0]); return x.outputs[0]
    def rng(s, x, a, b, c=0., d=1.): r = s.n('MapRange', interpolation_type='SMOOTHSTEP'); s.ln(x, r.inputs[0]); [setattr(r.inputs[i + 1], 'default_value', v) for i, v in enumerate((a, b, c, d))]; return r.outputs[0]
    def mixc(s, f, a, b, mode='MIX'):
        x = s.n('Mix', data_type='RGBA', blend_type=mode)
        for i, v in ((0, f), (6, a), (7, b)):
            if hasattr(v, 'links'): s.ln(v, x.inputs[i])
            else: x.inputs[i].default_value = v if i == 0 else (*srgb(v), 1)
        return x.outputs[2]
    def math(s, op, a, b=0.):
        x = s.n('Math', operation=op)
        for i, v in enumerate((a, b)):
            if hasattr(v, 'links'): s.ln(v, x.inputs[i])
            else: x.inputs[i].default_value = v
        return x.outputs[0]
    def xyz(s, v): x = s.n('SeparateXYZ'); s.ln(v, x.inputs[0]); return x.outputs
    def color(s, o): s.ln(o, s.p.inputs['Base Color']); return s
    def rough(s, o): s.ln(o, s.p.inputs['Roughness']); return s
    def bump(s, o, dist=.001, st=1.): b = s.n('Bump'); b.inputs['Strength'].default_value = st; b.inputs['Distance'].default_value = dist; s.ln(o, b.inputs['Height']); s.ln(b.outputs[0], s.p.inputs['Normal']); return s

def plastic(name, col, col2=None, rough=.42, spec=.45, dust=0, grain=1.):
    """注塑外壳：颜色不匀、泛黄，表面有细砂纹；dust>0 朝上的面落灰"""
    m = M(name, col, rough, spec); base = m.mixc(m.rng(m.noise(7, 2), .35, .68), col, col2 or col)
    if dust:
        g = m.n('NewGeometry'); up = m.rng(m.xyz(g.outputs['Normal'])[2], .35, .95); d = m.math('MULTIPLY', up, m.rng(m.noise(38, 3), .25, .75, .55 * dust, dust)); base = m.mixc(d, base, '#CFC8BA'); m.rough(m.rng(d, 0, 1, rough, .85))
    m.color(base)
    if grain: m.bump(m.noise(900, 0), .00012 * grain, .35)
    return m.m

# ---------------- 几何 ----------------
def obj(name, me, mat, par=None, loc=None, rot=None, bevel=None, wn=True, sharp=40):
    """me 已经是网格。wn：面积加权法线，倒角亮、大平面平"""
    me.shade_smooth()
    if sharp: me.set_sharp_from_angle(angle=rad(sharp))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    for x in (mat if isinstance(mat, (list, tuple)) else [mat]): me.materials.append(x)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel[0]; b.segments = bevel[1]; b.limit_method = 'ANGLE'; b.angle_limit = rad(35); b.use_clamp_overlap = True
    if wn: w = o.modifiers.new('w', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 90
    if par: o.parent = par
    if loc is not None: o.location = loc
    if rot is not None: o.rotation_euler = [rad(a) for a in rot]
    return o
def pydata(name, V, F, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F]); me.validate(); me.update()
    if uv is not None: l = me.uv_layers.new(name='uv'); idx = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', idx); l.data.foreach_set('uv', np.asarray(uv, np.float32)[idx].ravel())
    return me
def boxes(items, r=.0008, seg=2, name='盒'):
    """一批倒角盒子合成一个网格。items: (中心, 尺寸[, 顶面缩进]) ；r 可以是 0"""
    bm = bmesh.new()
    for it in items:
        c, s = it[0], it[1]; tp = it[2] if len(it) > 2 else 0; vs = bmesh.ops.create_cube(bm, size=1)['verts']
        for v in vs:
            k = (1 - 2 * tp / s[0], 1 - 2 * tp / s[1]) if (tp and v.co.z > 0) else (1, 1); v.co = Vector((c[0] + v.co.x * s[0] * k[0], c[1] + v.co.y * s[1] * k[1], c[2] + v.co.z * s[2]))
    if r: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r, segments=seg, affect='EDGES', profile=.5, clamp_overlap=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return me
def box(name, c, s, mat, r=.002, seg=3, par=None, **k): return obj(name, boxes([(c, s)], r, seg, name), mat, par, **k)
def rr(w, h, r, nc=6, ns=8):
    """圆角矩形一圈点 (x,z)，点数固定，方便放样"""
    P = []; w2, h2 = w / 2 - r, h / 2 - r
    for i, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for j in range(nc + 1): a = pi / 2 * (i + j / nc); P.append((sx * w2 + r * cos(a), sz * h2 + r * sin(a)))
        a = np.array(P[-1]); nx = ((-1, 1), (-1, -1), (1, -1), (1, 1))[i]; b = np.array((nx[0] * w2 + r * cos(pi / 2 * (i + 1)), nx[1] * h2 + r * sin(pi / 2 * (i + 1)))); P += [tuple(a + (b - a) * k / ns) for k in range(1, ns)]
    return np.array(P)
def loft(rings, cap0=False, cap1=False, close=True, flip=False):
    n = len(rings[0]); V = np.concatenate(rings); F = []
    for i in range(len(rings) - 1):
        for j in range(n if close else n - 1): a, b, c, d = i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j; F.append((a, d, c, b) if flip else (a, b, c, d))
    if cap0: F.append(tuple(range(n)) if flip else tuple(range(n))[::-1])
    if cap1: q = tuple(range((len(rings) - 1) * n, len(rings) * n)); F.append(q[::-1] if flip else q)
    return V, F
def lathe(prof, n=56): return loft([np.array([(r * cos(a), r * sin(a), z) for a in np.arange(n) / n * 2 * pi]) for r, z in prof])
def tube(name, pts, r, mat, par=None, res=6):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 2; c.resolution_u = res; s = c.splines.new('NURBS'); s.points.add(len(pts) - 1); s.use_endpoint_u = True; s.order_u = 4
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    c.materials.append(mat); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); o.parent = par; return o
def cyl(name, c, r, h, mat, par=None, bev=.001, axis='z', n=40):
    p = [(0, -h / 2), (r - bev, -h / 2), (r - bev * .3, -h / 2 + bev * .3), (r, -h / 2 + bev), (r, h / 2 - bev), (r - bev * .3, h / 2 - bev * .3), (r - bev, h / 2), (0, h / 2)]; V, F = lathe([(max(a, 1e-5), b) for a, b in p], n); o = obj(name, pydata(name, V, F), mat, par, loc=c)
    if axis == 'y': o.rotation_euler = (pi / 2, 0, 0)
    return o
def empty(name, x=0, y=0, z=TOP, rot=0): o = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(o); o.location = (x, y, z); o.rotation_euler = (0, 0, rad(rot)); return o

# ---------------- 老电脑 ----------------
def old_pc(era, pose):
    """卧式主机 + 15 寸弧面显示器。返回 dict：root、glass、power(按钮)、leds"""
    old = era == '2026'; R = empty('老电脑', pose['x'], pose['y'], TOP, pose['rot']); du = .75 if old else 0
    A = plastic('米白壳', '#D2C3A0' if not old else '#D6C69E', '#C6B388' if not old else '#C9B585', .40, dust=du); B = plastic('米白框', '#D6C8A6' if not old else '#D9CAA4', '#CBB98F' if not old else '#CDBB90', .36, dust=du); K = plastic('灰键', '#BDB59F', '#B3AA92', .40, dust=du * .6); D = M('缝', '#0C0B0A', .8, .1).m; G = plastic('深灰', '#4A4843', None, .5, grain=0); W = plastic('铁壳', '#C9BB98' if not old else '#CDBD96', '#C0AF88' if not old else '#C4B187', .5, dust=du)
    leds = {}
    def led(k, c, s, col, rnd=True):
        m = M('灯' + k, '#1E2A1E' if col == 'g' else '#33240F', .25, .5, em={'g': '#46FF6A', 'a': '#FFB02E'}[col], ems=0); leds[k] = m.p.inputs['Emission Strength']; return box('灯' + k, c, s, m.m, min(s) * .3, 2, R)
    # --- 主机 ---
    w, d, z0, z1 = .41, .38, .009, .116; yf = -d / 2; h = z1 - z0; zc = (z0 + z1) / 2
    box('主机铁壳', (0, .014, zc), (w - .006, d - .028, h - .003), W, .0025, 3, R); box('主机缝', (0, yf + .030, zc), (w - .010, .004, h - .007), D, 0, 1, R)
    V, F = loft([np.c_[p[:, 0], np.full(len(p), y), p[:, 1] + zc] for p, y in ((rr(w, h, .006), yf + .028), (rr(w, h, .006), yf + .007), (rr(w - .002, h - .002, .006), yf + .0032), (rr(w - .007, h - .007, .005), yf + .0008), (rr(w - .013, h - .013, .004), yf))], cap0=True, cap1=True, flip=False); obj('主机面板', pydata('主机面板', V, F), B, R)
    for x in (-.17, .17):
        for y in (-.15, .15): cyl('脚', (x, y, .0045), .012, .009, G, R)
    # 面板上的东西：一圈黑缝 + 里面一块板，看着就是嵌进去的
    def slot(x, z, sw, sh, mat, out=.0010, gap=.0011, r=.0012): box('缝框', (x, yf + .001, z), (sw + gap * 2, .003, sh + gap * 2), D, .0004, 1, R); return box('嵌板', (x, yf + .004 - out, z), (sw, .008, sh), mat, r, 3, R)
    slot(.112, .0905, .148, .0405, B); slot(.112, .0415, .148, .0405, B)                                     # 上光驱，下空挡板
    box('光驱托盘', (.112, yf - .0012, .0965), (.130, .003, .0135), B, .0014, 3, R); box('托盘缝', (.112, yf - .0004, .0965), (.1322, .0016, .0157), D, .0003, 1, R)
    box('光驱键', (.170, yf - .0018, .0795), (.0125, .004, .0048), K, .0009, 2, R); led('光驱', (.150, yf - .0010, .0795), (.0045, .002, .0022), 'g'); cyl('耳机孔', (.047, yf - .0012, .0795), .0032, .003, D, R, .0004, 'y', 20); box('音量轮', (.062, yf - .0016, .0795), (.013, .004, .0046), G, .0012, 2, R)
    for i in range(12): box('轮齿', (.0565 + i * .001, yf - .0037, .0795), (.0004, .0006, .0040), D, 0, 1, R)
    slot(-.030, .0895, .1015, .0265, B); box('软驱口', (-.030, yf - .0006, .0930), (.0915, .0016, .0044), D, .0004, 1, R); box('软驱凹', (-.030, yf - .0005, .0930), (.030, .0014, .0115), D, .002, 2, R); box('软驱凹板', (-.030, yf - .00068, .0930), (.0288, .0012, .0103), K, .0018, 2, R); box('软驱口2', (-.030, yf - .0010, .0930), (.0915, .0014, .0030), D, .0003, 1, R)
    box('软驱键', (.0095, yf - .0026, .0818), (.0125, .005, .0062), K, .0010, 2, R); led('软驱', (-.070, yf - .0010, .0818), (.0050, .002, .0024), 'g')
    slot(-.030, .0555, .1015, .0265, B)
    for i in range(6): box('横槽', (-.030, yf + .0002, .0205 + i * .0032), (.1015, .0014, .0011), D, .0003, 1, R)
    # 电源大按钮
    px, pz = -.148, .080; cyl('电源圈', (px, yf - .0004, pz), .0172, .003, K, R, .0010, 'y', 56); cyl('电源缝', (px, yf - .0014, pz), .0142, .0016, D, R, .0003, 'y', 48); pw = cyl('电源键', (px, yf - .0036, pz), .0132, .0072, B, R, .0018, 'y', 56); pw['静止'] = pw.location.y
    cyl('重启孔', (-.112, yf - .0008, .080), .0058, .0022, D, R, .0004, 'y', 28); cyl('重启键', (-.112, yf - .0014, .080), .0047, .0030, K, R, .0008, 'y', 28)
    led('电源', (-.162, yf - .0010, .0490), (.0110, .0026, .0036), 'g'); led('硬盘', (-.144, yf - .0010, .0490), (.0110, .0026, .0036), 'a')
    for i in range(5): box('竖槽', (-.182 + i * .0165, yf + .0002, .0285), (.0105, .0014, .0014), D, .0003, 1, R)
    # --- 底座 ---
    V, F = lathe([(.001, .116), (.128, .116), (.131, .118), (.131, .124), (.128, .127), (.112, .129), (.100, .133), (.092, .140), (.092, .152), (.001, .152)], 72); obj('转盘', pydata('转盘', V, F), B, R)
    # --- 显示器 ---
    cw, ch, cz, yb = .366, .336, .3185, -.185; gx, gy, gz = GLASS; Rg = SCR['R']; sag = lambda p: (p[:, 0] ** 2 + p[:, 1] ** 2) / (2 * Rg)
    O = lambda e, y, r=.024: (lambda p: np.c_[p[:, 0], np.full(len(p), y), p[:, 1] + cz])(rr(cw - 2 * e, ch - 2 * e, max(.004, r - e), 7, 10))
    I = lambda e, f, r=SCR['r']: (lambda p: np.c_[p[:, 0], f(p), p[:, 1] + gz])(rr(SCR['w'] + .002 + 2 * e, SCR['h'] + .002 + 2 * e, r + e, 7, 10))
    lip = lambda t: (lambda p: (yb + .0015) * (1 - t) + (gy + sag(p) + .0025) * t)
    V, F = loft([O(0, yb + .062), O(0, yb + .014), O(.0006, yb + .0085), O(.003, yb + .0036), O(.0070, yb + .0010), O(.0125, yb), I(.0175, lambda p: np.full(len(p), yb + .0004)), I(.0145, lambda p: np.full(len(p), yb + .0010)), I(.0120, lip(.10)), I(.0055, lip(.55)), I(.0010, lip(.92)), I(-.0006, lip(1.0))]); obj('显示器前框', pydata('前框', V, F), B, R, sharp=60)
    V, F = loft([O(.0035, yb + .058), O(.0035, yb + .066)]); obj('框缝', pydata('框缝', V, F), D, R)
    def sec(y, w, h, z, r): p = rr(w, h, r, 7, 10); return np.c_[p[:, 0], np.full(len(p), y), p[:, 1] + z]
    V, F = loft([sec(yb + .372, .236, .214, .308, .022), sec(yb + .366, .246, .224, .308, .026), sec(yb + .300, .262, .244, .310, .030), sec(yb + .205, .330, .306, .316, .030), sec(yb + .190, .350, .324, .3175, .026), sec(yb + .176, cw - .002, ch - .002, cz, .024), sec(yb + .0655, cw - .002, ch - .002, cz, .024), sec(yb + .0640, cw - .005, ch - .005, cz, .022)], cap0=True, cap1=False); obj('显示器后壳', pydata('后壳', V, F), A, R, sharp=50)
    # 顶上、两侧的散热缝：真的一条条，边上有凸起的小筋
    zt = cz + (ch - .002) / 2; it, ir = [], []
    for b in (-1, 1):
        for i in range(17): x = b * .082 + (i - 8) * .0082; it.append(((x, yb + .121, zt - .0006), (.0040, .070, .0018))); ir.append(((x + .0041, yb + .121, zt + .0002), (.0022, .072, .0016)))
    for s in (-1, 1):
        for i in range(11): y = yb + .088 + i * .0076; it.append(((s * (cw / 2 - .0012), y, .235), (.0016, .0038, .060)))
    obj('散热缝', boxes(it, .0006, 1), D, R); obj('散热筋', boxes(ir, .0006, 2), A, R)
    # 下沿：四个小按钮、电源、绿灯、一条小盖板缝
    zb = .1745
    box('钮槽', (.012, yb + .0009, zb), (.0980, .003, .0112), D, .0012, 2, R)
    for i in range(4): box('小钮', (-.0245 + i * .0243, yb - .0006, zb), (.0222, .005, .0088), K, .0013, 3, R)
    box('显示器电源槽', (.133, yb + .0009, zb), (.0205, .003, .0145), D, .0018, 2, R); box('显示器电源', (.133, yb - .0012, zb), (.0182, .006, .0122), B, .0020, 3, R); led('屏', (.110, yb - .0004, zb), (.0060, .003, .0034), 'g')
    box('盖板缝', (-.105, yb + .0004, zb), (.0700, .0020, .0150), D, .0010, 2, R); box('盖板', (-.105, yb - .0002, zb), (.0684, .0030, .0134), B, .0012, 2, R)
    # --- 玻璃：前面一层亮玻璃，后面深灰的荧光粉 ---
    nx, nz = 48, 36; u, v = np.meshgrid(np.linspace(-.5, .5, nx + 1), np.linspace(-.5, .5, nz + 1)); X, Z = u * (SCR['w'] + .010), v * (SCR['h'] + .010); V = np.stack([X, gy + (X * X + Z * Z) / (2 * Rg), Z + gz], -1).reshape(-1, 3); i = np.arange(nz * (nx + 1)).reshape(nz, nx + 1)[:, :-1].ravel(); F = np.stack([i, i + 1, i + nx + 2, i + nx + 1], 1); uv = np.stack([X / SCR['w'] + .5, Z / SCR['h'] + .5], -1).reshape(-1, 2)
    g = M('屏幕玻璃', '#23272A' if not old else '#2A2C2B', .06, .55, coat=.0); g.set('IOR', 1.52)
    if old: g.rough(g.rng(g.noise(30, 3), .3, .75, .07, .20))
    glass = obj('屏幕玻璃', pydata('玻璃', V, F, uv), g.m, R, wn=False, sharp=None)
    # 后面拖出去的线
    C = M('线', '#CFC7B2', .5).m; tube('显示器线', [(.03, .185, .30), (.05, .235, .28), (.07, .23, .12), (.03, .22, .03)], .0038, C, R)
    return dict(root=R, glass=glass, power=pw, leds=leds)

# ---------------- 键盘 ----------------
def kb98(x, y, rot=0):
    R = empty('老键盘', x, y, TOP, rot); B = plastic('键盘壳', '#D2C5A4', '#C8B88F', .42); K1 = plastic('键帽白', '#E6DFCB', '#DED5BC', .38, grain=0); K2 = plastic('键帽灰', '#B7AF9B', '#ACA38C', .40, grain=0); D = M('键底', '#2A2824', .8, .2).m; I = M('键上小记号', '#3B3A3C', .6).m
    w, d = .456, .166; t = rad(5.5); prof = [(-d / 2, .004), (-d / 2 + .001, .013), (-d / 2 + .006, .0165), (d / 2 - .020, .0165 + .1385 * np.tan(t)), (d / 2 - .010, .0318), (d / 2, .0290), (d / 2, .006), (d / 2 - .004, .002), (-d / 2 + .004, .002)]
    V, F = loft([np.array([(xx * k, yy, zz) for yy, zz in prof]) for xx, k in ((-w / 2, 1), (w / 2, 1))], cap0=True, cap1=True, flip=True); obj('键盘壳', pydata('壳', V, F), B, R, bevel=(.0030, 3))
    P = bpy.data.objects.new('键面', None); bpy.context.scene.collection.objects.link(P); P.parent = R; P.location = (0, -d / 2 + .006, .0165); P.rotation_euler = (t, 0, 0); U = .0189; x0 = -.2125; rows = [.1205, .0965, .0776, .0587, .0398, .0209]; k1, k2, dk = [], [], []
    def key(c, r, u=1., v=1., g=0): cx, cy = x0 + (c + u / 2) * U, rows[r] - (v - 1) * U / 2; (k2 if g else k1).append(((cx, cy, .0052), (u * U - .0012, v * U - .0012, .0092), .0021)); dk.append(((cx - u * U / 2 + .0058, cy + (v - 1) * U / 2 + .0026, .00985), (.0022 + .0016 * ((c * 7 + r * 3) % 1.3), .0018, .0002)))
    key(0, 0, g=1); [key(2 + i + .5 * (i // 4), 0, g=(i // 4) % 2) for i in range(12)]; [key(15.25 + i, 0, g=1) for i in range(3)]
    [key(i, 1) for i in range(13)]; key(13, 1, 2, g=1); key(0, 2, 1.5, g=1); [key(1.5 + i, 2) for i in range(12)]; key(13.5, 2, 1.5, g=1); key(0, 3, 1.75, g=1); [key(1.75 + i, 3) for i in range(11)]; key(12.75, 3, 2.25, g=1); key(0, 4, 2.25, g=1); [key(2.25 + i, 4) for i in range(10)]; key(12.25, 4, 2.75, g=1)
    key(0, 5, 1.5, g=1); key(2.5, 5, 1.5, g=1); key(4, 5, 7); key(11, 5, 1.5, g=1); key(13.5, 5, 1.5, g=1)
    for r in (1, 2): [key(15.25 + i, r, g=1) for i in range(3)]
    key(16.25, 4, g=1); [key(15.25 + i, 5, g=1) for i in range(3)]; [key(18.5 + i, 1, g=1) for i in range(4)]
    for r in (2, 3, 4): [key(18.5 + i, r) for i in range(3)]
    key(18.5, 5, 2); key(20.5, 5); key(21.5, 2, 1, 2, g=1); key(21.5, 4, 1, 2, g=1)
    wells = [((-.0708, .0587, -.0002), (.2862, .0975, .003)), ((.1041, .0870, -.0002), (.0588, .0400, .003)), ((.1041, .0304, -.0002), (.0588, .0400, .003)), ((.1750, .0587, -.0002), (.0780, .0975, .003)), ((-.0708, .1205, -.0002), (.2862, .0205, .003)), ((.1041, .1205, -.0002), (.0588, .0205, .003))]
    obj('键底', boxes(wells, .0005, 1), D, P); obj('键白', boxes(k1, .0012, 2), K1, P); obj('键灰', boxes(k2, .0012, 2), K2, P); obj('记号', boxes(dk, 0), I, P, wn=False)
    L = M('键盘灯', '#224422', .3, em='#4CFF70', ems=6).m; L0 = M('键盘灯灭', '#25301F', .3).m
    for i in range(3): box('键盘灯', (.1580 + i * .017, .1220, .0012), (.0055, .0026, .0014), L if i == 0 else L0, .0005, 2, P)
    C = M('键盘线', '#CFC6AE', .5).m; tube('键盘线', [(.06, d / 2, .012), (.065, d / 2 + .03, .006), (.13, d / 2 + .035, .004), (.215, d / 2 + .055, .004), (.250, d / 2 + .12, .004), (.236, d / 2 + .28, .004), (.20, d / 2 + .42, .005)], .0024, C, R)
    return R
def kb26(x, y, rot=0):
    R = empty('薄键盘', x, y, TOP, rot); A = M('铝壳', '#D5D8DC', .32, .5, metal=.85).m; K1 = M('白键', '#F1F2F4', .42, .45).m; K2 = M('灰键26', '#C6CBD3', .42, .45).m; K3 = M('蓝键', '#2A66E8', .40, .5).m; w, d = .318, .120; t = rad(2.2); D = M('键底26', '#9DA2AA', .5).m
    P = bpy.data.objects.new('键面26', None); bpy.context.scene.collection.objects.link(P); P.parent = R; P.location = (0, 0, .0062); P.rotation_euler = (t, 0, 0); obj('铝壳', boxes([((0, 0, 0), (w, d, .0062))], .0026, 4), A, P); U = .0190; x0 = -w / 2 + .0065; k1, k2, k3 = [], [], []; rows = [.0470 - i * .0188 for i in range(6)]
    def key(c, r, u=1., g=0): [k1, k2, k3][g].append(((x0 + (c + u / 2) * U, rows[r], .0040), (u * U - .0024, U * .98 - .0024, .0026), .0004))
    key(0, 0, 1, 2); [key(1 + i, 0, 1, 1) for i in range(15)]; [key(i, 1) for i in range(13)]; key(13, 1, 2, 1); key(15, 1, 1, 1); key(0, 2, 1.5, 1); [key(1.5 + i, 2) for i in range(12)]; key(13.5, 2, 1.5, 1); key(15, 2, 1, 1); key(0, 3, 1.75, 1); [key(1.75 + i, 3) for i in range(11)]; key(12.75, 3, 2.25, 2); key(15, 3, 1, 1); key(0, 4, 2.25, 1); [key(2.25 + i, 4) for i in range(10)]; key(12.25, 4, 1.75, 1); key(14, 4, 1, 1); key(15, 4, 1, 1); [key(i * 1.25, 5, 1.25, 1) for i in range(3)]; key(3.75, 5, 6.25); [key(10 + i, 5, 1, 1) for i in range(6)]
    [obj('薄键', boxes(k, .0007, 2), m, P) for k, m in ((k1, K1), (k2, K2), (k3, K3))]; return R

# ---------------- 鼠标 ----------------
def mouse(x, y, rot, era):
    R = empty('鼠标', x, y, TOP, rot); L, W, H = (.112, .064, .037) if era == '1998' else (.112, .062, .033); old = era == '1998'
    A = plastic('鼠标壳', '#E2DAC4', '#DAD0B5', .36) if old else M('鼠标26', '#ECEEF1', .30, .5, coat=.2).m; D = M('鼠标缝', '#1A1918', .7).m; nu, nv = 40, 44
    def surf(k): 
        V = np.zeros((nv + 1, nu + 1, 3))
        for i in range(nv + 1):
            t = -1 + 2 * i / nv; e = max(1e-4, 1 - abs(t) ** 2.7) ** (1 / 2.7); hump = 1 - .30 * max(0, -t) ** 1.6 - .16 * max(0, t) ** 2
            for j in range(nu + 1): a = pi * j / nu; ca, sa = cos(a), sin(a); V[i, j] = (W / 2 * e * np.sign(ca) * abs(ca) ** .72 * k, L / 2 * t * k * -1, .001 + H * hump * e ** .62 * sa ** .74 * k)
        return V
    V = surf(1); idx = lambda i, j: i * (nu + 1) + j; F0 = []
    for i in range(nv):
        for j in range(nu):
            c = V[i:i + 2, j:j + 2].reshape(-1, 3).mean(0); front = c[1] < .0 if False else c[1]
            seam = old and ((i == 26 and 5 < j < nu - 6) or (i >= 26 and j in (nu // 2 - 1, nu // 2) and True)) or (not old and i >= 27 and j in (nu // 2 - 1, nu // 2) and i < nv - 3)
            if not seam: F0.append((idx(i, j), idx(i, j + 1), idx(i + 1, j + 1), idx(i + 1, j)))
    obj('鼠标', pydata('鼠标', V.reshape(-1, 3), F0), A, R, wn=False, sharp=50); obj('鼠标里', pydata('鼠标里', surf(.982).reshape(-1, 3), [(idx(i, j), idx(i, j + 1), idx(i + 1, j + 1), idx(i + 1, j)) for i in range(nv) for j in range(nu)]), D, R, wn=False, sharp=None)
    if not old: cyl('滚轮', (0, .026, .0245), .0080, .0055, M('滚轮', '#2A2C30', .5).m, R, .0015).rotation_euler = (0, pi / 2, 0)
    return R
def pad98(x, y, rot):
    R = empty('鼠标垫', x, y, TOP, rot); m = M('垫布', '#2F6E8E', .92, .2); m.color(m.mixc(m.rng(m.noise(700, 0), .3, .7), '#2C6A8C', '#3F82A2')); box('垫面', (0, 0, .0042), (.225, .190, .0016), m.m, .0008, 2, R); box('垫底', (0, 0, .0018), (.2246, .1896, .0034), M('垫胶', '#1C1B1A', .9, .2).m, .0008, 2, R); return R

# ---------------- 小东西 ----------------
def floppy(x, y, z, rot, col, lab, par=None):
    R = empty('软盘', x, y, TOP + z, rot); A = M('盘壳' + col, col, .42, .45).m; S = M('铁片', '#C9CBCC', .30, .5, metal=.9).m; L = M('标签' + lab, lab, .7, .3).m; W = M('标签白', '#F1ECDF', .75, .3).m
    box('盘身', (0, 0, .0017), (.090, .094, .0032), A, .0009, 2, R); box('滑片', (.006, .0325, .0017), (.044, .0300, .0037), S, .0004, 2, R); box('滑片孔', (.016, .0325, .0036), (.010, .024, .0002), M('孔', '#15151A', .6).m, 0, 1, R); box('滑片道', (.006, .0325, .0033), (.060, .0305, .0002), M('道' + col, tuple(np.array(T.hexc(col)) * .72), .5).m, 0, 1, R)
    box('签', (0, -.0200, .0034), (.070, .052, .0003), W, 0, 1, R); box('签条', (0, .0010, .00352), (.070, .0100, .0003), L, 0, 1, R)
    for i in range(4): box('签线', (0, -.0125 - i * .0085, .00356), (.060, .0004, .00025), M('线条', '#9DB0C4', .8).m, 0, 1, R)
    return R
def mug(x, y, rot, wear=1.):
    R = empty('搪瓷杯', x, y, TOP, rot); r, h = .041, .080; n = 72; im = img('杯花', T.mug(wear=wear)); m = M('搪瓷', '#F2F0E6', .16, .5, coat=.5, coatr=.06); m.color(m.tex(im, m.co('UV'))); a = np.arange(n + 1) / n * 2 * pi; Z = [.003, .010, .03, .05, .07, h - .002]; V = np.array([[(r * cos(t), r * sin(t), z) for t in a] for z in Z]).reshape(-1, 3); UV = np.array([[(t / 2 / pi, (z - .003) / (h - .005)) for t in a] for z in Z]).reshape(-1, 2); F = [(i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j) for i in range(len(Z) - 1) for j in range(n)]
    obj('杯壁', pydata('杯壁', V, F, UV), m.m, R, wn=False, sharp=None, rot=(0, 0, 90)); I = M('搪瓷白', '#EFEDE3', .18, .5, coat=.5, coatr=.06).m; E = M('杯口蓝', '#1F3C78', .18, .5, coat=.5, coatr=.06).m
    V, F = lathe([(.001, .0015), (r - .003, .0005), (r - .0005, .0015), (r, .0032)], n); obj('杯底', pydata('杯底', V, F), E, R); V, F = lathe([(r, h - .0022), (r + .0014, h - .0010), (r + .0015, h + .0004), (r + .0004, h + .0013), (r - .0010, h + .0004), (r - .0014, h - .003)], n); obj('杯沿', pydata('杯沿', V, F), E, R); V, F = lathe([(r - .0014, h - .003), (r - .0016, .02), (r - .004, .004), (.001, .003)], n); obj('杯里', pydata('杯里', V, F), I, R)
    V, F = lathe([(r - .0016, .058), (.001, .058)], n); obj('茶', pydata('茶', V, F), M('茶水', '#7A4A1C', .05, .5).m, R)
    H = np.array([(r - .002, 0, .066), (r + .016, 0, .069), (r + .029, 0, .058), (r + .030, 0, .040), (r + .020, 0, .025), (r - .002, 0, .019)]); tube('杯把', H, .0042, E, R, 10); return R
def leaf_mesh(L=.10, W=.045, nx=6, ny=10, cup=.16, droop=.35, tip=1.6, wave=.0):
    """一片叶子：沿 +Y 长，中脉折一下，叶尖往下垂"""
    V, uv = [], []
    for i in range(ny + 1):
        t = i / ny; w = W * (sin(pi * min(1, t ** .78)) ** .85) * (1 - .22 * t) + .0006
        for j in range(-nx // 2, nx // 2 + 1): s = 2 * j / nx; y = L * (t - .10 * droop * t * t); V.append((s * w / 1, y, abs(s) * w * cup * 2 - L * droop * t ** 2 * .55 + wave * W * sin(9 * t + 2 * s) * abs(s))); uv.append((s * .5 + .5, t))
    n = nx // 2 * 2 + 1; return np.array(V), [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(ny) for j in range(n - 1)], np.array(uv)
def leaf_mat(name, a, b, vein, trans=.32):
    m = M(name, a, .34, .5); uv = m.xyz(m.co('UV')); mid = m.math('ABSOLUTE', m.math('SUBTRACT', uv[0], .5)); w = m.n('TexWave', wave_type='BANDS', bands_direction='Y', wave_profile='SIN'); w.inputs['Scale'].default_value = 3.2; mp = m.n('CombineXYZ'); m.ln(uv[0], mp.inputs[0]); m.ln(m.math('SUBTRACT', uv[1], m.math('MULTIPLY', mid, .55)), mp.inputs[1]); m.ln(mp.outputs[0], w.inputs['Vector']); side = m.rng(w.outputs[1], .90, 1., 0, .45); v = m.math('MAXIMUM', m.rng(mid, .035, .012), side); oi = m.n('ObjectInfo'); base = m.mixc(oi.outputs['Random'], a, b); c = m.mixc(v, base, vein); m.color(c)
    out = m.nt.nodes['Material Output']; tr = m.n('BsdfTranslucent'); m.ln(m.mixc(.0, m.mixc(.55, base, '#C8E04A'), '#000000'), tr.inputs[0]); mx = m.n('MixShader'); mx.inputs[0].default_value = trans; m.ln(m.p.outputs[0], mx.inputs[1]); m.ln(tr.outputs[0], mx.inputs[2]); m.ln(mx.outputs[0], out.inputs[0]); return m.m
def plant(x, y, era, seed=11):
    """1998 是刚冒四片叶子的小苗，2026 同一盆长成了一大丛"""
    rs = np.random.RandomState(seed); big = era == '2026'; R = empty('盆栽', x, y, TOP); k = 1.0 if not big else 1.75; r, h = .044 * k, .074 * k
    P = M('陶盆', '#B5633B', .72, .3); P.color(P.mixc(P.rng(P.noise(26, 3), .35, .7), '#B9683F', '#A2552F' if not big else '#9C6A4C')); V, F = lathe([(.001, 0), (r * .70, 0), (r * .73, .002), (r * .93, h * .76), (r * .945, h * .775), (r * 1.06, h * .775), (r * 1.08, h * .79), (r * 1.10, h * .985), (r * 1.08, h), (r * 1.0, h), (r * .98, h * .985), (r * .955, h * .86), (.001, h * .86)], 56); mats = P.m; o = obj('盆', pydata('盆', V, F), mats, R); V, F = lathe([(r * .957, h * .885), (r * .5, h * .905), (.001, h * .915)], 40); S = M('土', '#3A2618', .95, .2); S.bump(S.noise(240, 2), .003, 1.); S.color(S.mixc(S.rng(S.noise(120, 2), .3, .7), '#2A1B11', '#52382499'[:7])); obj('土', pydata('土', V, F), S.m, R)
    V, F = lathe([(.001, .0005), (r * 1.0, .0005), (r * 1.12, .009 * k), (r * 1.15, .009 * k), (r * 1.13, .006 * k), (r * 1.03, -.0002), (.001, -.0002)], 56); obj('托盘', pydata('托盘', V, F), P.m, R, loc=(0, 0, .0006))
    LM = leaf_mat('叶', '#4E9A3C' if not big else '#2F7434', '#6DB148' if not big else '#4B9440', '#B7D98A'); SM = M('茎', '#6E9A45', .5).m; meshes = []
    for i in range(1 if not big else 4): V, F, uv = leaf_mesh(1, .30 + .05 * rs.rand(), 6, 9, .15 + .06 * rs.rand(), .25 + .35 * rs.rand(), wave=.05); me = pydata(f'叶{i}', V, F, uv); me.shade_smooth(); me.materials.append(LM); meshes.append(me)
    def put(p, d, L, roll=0):
        o = bpy.data.objects.new('叶', meshes[rs.randint(len(meshes))]); bpy.context.scene.collection.objects.link(o); d = Vector(d).normalized(); q = d.to_track_quat('Y', 'Z').to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Y'); o.parent = R; o.matrix_local = Matrix.Translation(p) @ q @ Matrix.Diagonal((L, L, L, 1)); return o
    if not big:
        top = h * .9
        for a, el, L, z in ((.3, 38, .052, .042), (2.4, 30, .047, .036), (4.3, 45, .040, .050), (5.6, 62, .028, .060)):
            q = Vector((.004 * cos(a), .004 * sin(a), top + z)); tube('梗', [(0, 0, top - .004), (.001, 0, top + z * .5), tuple(q)], .0014, SM, R); put(q, (cos(a) * cos(rad(el)), sin(a) * cos(rad(el)), sin(rad(el))), L, rs.uniform(-.3, .3))
        return R
    ST = M('老枝', '#6B5A3C', .8).m; top = h * .88
    for s in range(7):
        a = s * 2.4 + .5; H = rs.uniform(.30, .60); ln = rs.uniform(.08, .20); p = [Vector((.022 * cos(a), .022 * sin(a), top - .01)), Vector((.03 * cos(a), .03 * sin(a), top + H * .35)), Vector(((.03 + ln * .5) * cos(a), (.03 + ln * .5) * sin(a) * .8, top + H * .7)), Vector(((.03 + ln) * cos(a) + .02, (.03 + ln) * sin(a) * .7 - .01, top + H))]; tube('枝', [tuple(q) for q in p], .0042 - .0002 * s, ST if s < 4 else SM, R)
        m = int(H / .040)
        for i in range(m):
            t = .22 + .78 * i / (m - 1); c = p[0] * (1 - t) ** 3 + 3 * p[1] * t * (1 - t) ** 2 + 3 * p[2] * t * t * (1 - t) + p[3] * t ** 3; b = i * 2.4 + a + rs.uniform(-.3, .3); el = rad(15 + 45 * t + rs.uniform(-12, 12)); L = rs.uniform(.085, .135) * (1.08 - .40 * t); put(c, (cos(b) * cos(el), sin(b) * cos(el) * .85, sin(el)), L, rs.uniform(-.35, .35))
        put(p[3], (cos(a) * .3, sin(a) * .3, 1), .06)
    return R
def speaker(x, y, rot, knob):
    R = empty('音箱', x, y, TOP, rot); A = plastic('音箱壳', '#CFC1A0', '#C2B188', .42); B = plastic('音箱面', '#D3C5A3', '#C8B68D', .38); G = M('网布', '#3A3834', .95, .15); G.bump(G.noise(1500, 0), .0004, .6); w, d, h = .084, .100, .178
    box('箱体', (0, .008, h / 2 + .003), (w, d - .016, h), A, .004, 4, R); V, F = loft([np.c_[p[:, 0], np.full(len(p), y0), p[:, 1] + h / 2 + .003] for p, y0 in ((rr(w, h, .009), -.034), (rr(w, h, .009), -.046), (rr(w - .003, h - .003, .009), -.0485), (rr(w - .010, h - .010, .007), -.0500))], cap0=True, cap1=True); obj('箱面', pydata('箱面', V, F), B, R)
    V, F = loft([np.c_[p[:, 0], np.full(len(p), y0), p[:, 1] + .108] for p, y0 in ((rr(.068, .120, .012), -.0498), (rr(.068, .120, .012), -.0520), (rr(.064, .116, .011), -.0532))], cap1=True); obj('网', pydata('网', V, F), G.m, R)
    if knob: cyl('旋钮', (0, -.054, .026), .0090, .010, plastic('旋钮', '#B9B19C', None, .4), R, .0015, 'y', 32); box('旋钮线', (.003, -.0593, .031), (.0010, .0006, .0052), M('黑线', '#26241F', .6).m, 0, 1, R); box('音箱灯', (.026, -.0504, .026), (.0036, .002, .0036), M('音箱灯', '#2A2A20', .3, em='#FF5A3A', ems=5).m, .0008, 2, R)
    return R
def books(x, y, z, items, seed=2):
    """竖着的一排书：(厚, 高, 深, 颜色, 倾角)。书脊上只有色带，没有字"""
    rs = np.random.RandomState(seed); pg = M('书页', '#E9DFC6', .85, .2).m; o = []; cx = x
    for i, (t, h, d, col, tilt) in enumerate(items):
        R = bpy.data.objects.new('书', None); bpy.context.scene.collection.objects.link(R); R.location = (cx, y, z); R.rotation_euler = (0, rad(tilt), 0); C = M('书皮' + col, col, .55, .35).m; L = M('色带' + col, '#EADFC0' if rs.rand() < .6 else '#D9B25A', .6, .3).m
        box('封', (t / 2, 0, h / 2), (t, d, h), C, .0016, 2, R); box('页', (t / 2, .003, h / 2 + .0004), (t - .005, d - .002, h - .004), pg, 0, 1, R); [box('带', (t / 2, -d / 2 - .0001, h * f), (t - .0008, .0005, q), L, 0, 1, R) for f, q in ((.84, .004), (.80, .0016), (.16, .010))]; cx += t / cos(rad(tilt)) + .0012 + h * abs(sin(rad(tilt))) * (1 if tilt else 0); o.append(R)
    return cx
def clock(x, y, z):
    """双铃小闹钟，盘面只有刻度"""
    R = empty('闹钟', x, y, z); C = M('钟壳', '#2F6F63', .30, .5, coat=.5).m; S = M('钟铁', '#C8C4B8', .25, .5, metal=.9).m; F0 = M('钟面', '#F4EFDF', .5).m; K = M('钟针', '#201E1C', .5).m; zc = .062
    cyl('钟身', (0, 0, zc), .045, .038, C, R, .006, 'y', 56); cyl('钟圈', (0, -.0185, zc), .0445, .006, S, R, .002, 'y', 56); cyl('钟面', (0, -.0205, zc), .0395, .003, F0, R, .0005, 'y', 56)
    for i in range(12): a = i * pi / 6; b = box('刻', (0, 0, 0), (.0022 if i % 3 == 0 else .0011, .0006, .0065 if i % 3 == 0 else .0042), K, 0, 1, R, loc=(.0335 * sin(a), -.0222, zc + .0335 * cos(a))); b.rotation_euler = (0, a, 0)
    for a, l, w in ((-1.05, .020, .0024), (.62, .029, .0017)): b = box('针', (0, 0, l / 2 - .003), (w, .0007, l), K, 0, 1, R, loc=(0, -.0228, zc)); b.rotation_euler = (0, a, 0)
    for s in (-1, 1): V, F = lathe([(.001, .015), (.008, .0135), (.0145, .008), (.0165, .001), (.0155, .0006), (.001, .0006)], 32); q = obj('铃', pydata('铃', V, F), S, R, loc=(s * .024, 0, zc + .041), rot=(0, s * 32, 0)); cyl('钟脚', (s * .026, 0, .0095), .0035, .020, S, R, .001).rotation_euler = (0, -s * .45, 0)
    tube('提手', [(-.024, 0, zc + .052), (-.018, 0, zc + .074), (.018, 0, zc + .074), (.024, 0, zc + .052)], .0018, S, R); return R
def monitor26():
    """27 寸窄边大屏，屏面单独一块，能贴图片序列。返回屏面物体和材质接口"""
    from room_camera import BIG
    cx, cy, cz = BIG['c']; w, h = BIG['w'], BIG['h']; R = empty('大屏', cx, cy, cz); K = M('屏边', '#17181B', .32, .5).m; A = M('铝', '#C9CDD2', .30, .5, metal=.9).m; b = .0052
    V, F = loft([np.c_[p[:, 0], np.full(len(p), y), p[:, 1]] for p, y in ((rr(w + 2 * b - .010, h + 2 * b - .010, .006), .020), (rr(w + 2 * b, h + 2 * b, .008), .016), (rr(w + 2 * b, h + 2 * b, .008), .0012), (rr(w + 2 * b - .0014, h + 2 * b - .0014, .0075), .0000))], cap0=True, cap1=True); obj('大屏壳', pydata('大屏壳', V, F), [A], R)
    box('黑边', (0, .0006, 0), (w + 2 * b - .0016, .0016, h + 2 * b - .0016), K, .0004, 1, R); box('背包', (0, .040, -.02), (.26, .042, .20), A, .012, 4, R); box('支臂', (0, .060, -.150), (.055, .010, .280), A, .003, 3, R); box('底板', (0, .012, -(cz - TOP) + .0035), (.215, .170, .0070), A, .0030, 4, R)
    me = pydata('屏面', [(-w / 2, -.0009, -h / 2), (w / 2, -.0009, -h / 2), (w / 2, -.0009, h / 2), (-w / 2, -.0009, h / 2)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)]); m = M('屏面', '#050608', .22, .35); im = m.n('TexImage', extension='EXTEND', interpolation='Cubic'); m.ln(m.co('UV'), im.inputs[0]); mx = m.n('Mix', data_type='RGBA'); mx.inputs[0].default_value = 0.; mx.inputs[6].default_value = (.9, .95, 1, 1); m.ln(im.outputs[0], mx.inputs[7]); m.ln(mx.outputs[2], m.p.inputs['Emission Color']); m.set('Emission Strength', 0.)
    m.m.cycles.emission_sampling = 'NONE'; o = obj('屏面', me, m.m, R, wn=False, sharp=None); return dict(obj=o, tex=im, mix=mx.inputs[0], flat=mx.inputs[6], strength=m.p.inputs['Emission Strength'], root=R)
