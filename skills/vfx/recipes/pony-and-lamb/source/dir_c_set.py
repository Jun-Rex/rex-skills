"""布景零件：天、山、云、树、麦子、雪地、灯光、镜头。"""
import sys, time; sys.dont_write_bytecode = True
import bpy, numpy as np
import lib, rig, dir_c as C
from mathutils import Vector
lin, ss = C.lin, C.ss

# ---------- 布景件：全是有厚度的整块，一层一层立着 ----------
_mat = {}
def mt(k, self_=0., **a):
    """self_ 是自己带的一点亮度，让远景保住绘本那种平涂的颜色。"""
    if k not in _mat:
        m = _mat[k] = lib.soft(k, **a)
        if k == '漆景': self_ = SELF[0]
        if self_: nt = m.node_tree; b = nt.nodes['Principled BSDF']; at = [n for n in nt.nodes if n.type == 'ATTRIBUTE'][0]; nt.links.new(at.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = self_; m.cycles.emission_sampling = 'NONE'
    return _mat[k]
SELF = [0.]
def glow(name, strength=1., alpha=False):
    """自己发亮、不参与照明的面（天、太阳、月亮、光晕）。"""
    if name in _mat: return _mat[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'Col'; e = nt.nodes.new('ShaderNodeEmission'); e.inputs[1].default_value = strength; o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(a.outputs['Color'], e.inputs[0]); s = e.outputs[0]
    if alpha:
        t = nt.nodes.new('ShaderNodeBsdfTransparent'); x = nt.nodes.new('ShaderNodeAddShader'); b = nt.nodes.new('ShaderNodeAttribute'); b.attribute_name = '透'; nt.links.new(b.outputs['Fac'], e.inputs[1]); nt.links.new(t.outputs[0], x.inputs[0]); nt.links.new(s, x.inputs[1]); s = x.outputs[0]      # 加光，不遮后面的东西
    nt.links.new(s, o.inputs[0]); m.cycles.emission_sampling = 'NONE'; _mat[name] = m; return m
def quiet(o, shadow=False):
    o.visible_diffuse = o.visible_glossy = o.visible_shadow = o.visible_transmission = False; o.visible_shadow = shadow; return o

def sky(stops, y=60, w=90, z0=-8, z1=42):
    """竖着的渐变天幕。stops=[(高度比例, 颜色)]。"""
    t = np.linspace(0, 1, 60); c = np.stack([np.interp(t, [q[0] for q in stops], [lin(q[1])[i] for q in stops]) for i in range(3)], -1)
    V = np.stack([np.stack([np.full(60, x), np.full(60, y), z0 + (z1 - z0) * t], -1) for x in (-w, w)], 1); return quiet(C.mesh('天', V, C.grid_faces(60, 2), glow('亮面'), np.repeat(c[:, None], 2, 1)))
def ringed(S, x, z, r, y, col, a, z0, z1, sky_y=60, cy=-5):
    """太阳月亮外面淡淡的一圈，颜色直接按天色调好，不用透明，不出噪点。"""
    th = np.linspace(0, 2 * np.pi, 160, endpoint=False); k = np.r_[1e-3, np.linspace(.05, 1, 40)]; V = np.stack([x + r * np.outer(k, np.cos(th)), np.full((41, 160), y), z + r * np.outer(k, np.sin(th))], -1)
    zz = 1 + (V[..., 2] - 1) * (sky_y - cy) / (y - cy); t = (zz - z0) / (z1 - z0); c = np.stack([np.interp(t, [q[0] for q in S], [lin(q[1])[i] for q in S]) for i in range(3)], -1); return quiet(C.mesh('晕圈', V, C.grid_faces(41, 160, True), glow('亮面'), c + (lin(col) - c) * a))
def disc(x, z, r, y, top, bot, name='日', alpha=None, soft_edge=0.):
    th = np.linspace(0, 2 * np.pi, 128, endpoint=False); k = np.r_[1e-3, np.linspace(.1, 1, 14)]; V = np.stack([x + r * np.outer(k, np.cos(th)), np.full((15, 128), y), z + r * np.outer(k, np.sin(th))], -1)
    h = np.clip(np.outer(k, np.sin(th)) * .5 + .5, 0, 1)[..., None]; o = C.mesh(name, V, C.grid_faces(15, 128, True), glow('亮面透' if alpha is not None else '亮面', 1., alpha is not None), lin(bot) + (lin(top) - lin(bot)) * h)
    if alpha is not None:
        a = o.data.attributes.new('透', 'FLOAT', 'POINT'); f = (1 - ss(1 - soft_edge, 1, k)) if soft_edge else np.ones(15); a.data.foreach_set('value', (np.repeat(f[:, None], 128, 1) * alpha).ravel().astype(np.float32))
    return quiet(o)
def hill(y, f, top, bot, x0=-30, x1=30, n=260, thick=1.2, r=.35, zb=-3., fade=3., mat='漆景'):
    """一层山：顶上圆边，往下颜色慢慢化进雾里。"""
    x = np.linspace(x0, x1, n); z = f(x); a = np.linspace(0, np.pi, 11); rows = [(y - r, zb - z)] + [(y - r, -d) for d in (fade * 1.2, fade * .7, fade * .4, r * 1.6)] + [(y - r * np.cos(q), -r + r * np.sin(q)) for q in a] + [(y + thick, -r)]
    V = np.stack([np.stack([x, np.full(n, yy), z + np.broadcast_to(dz, n)], -1) for yy, dz in rows]); d = np.clip((z - V[..., 2]) / fade, 0, 1)[..., None]
    return C.mesh('山', V, [q[::-1] for q in C.grid_faces(len(rows), n)], mt(mat, vcol=True, rough=.6, coat=.08), lin(top) + (lin(bot) - lin(top)) * ss(.03, 1, d))
def lump(name, bs, col, voxel=.05, k=.12, paint=None, mat='漆景', smooth=4, link=True):
    """几个球揉成的云、树冠、雪堆。"""
    o = lib.blob(name, [lib.ell('b', c, r if np.ndim(r) else (r,) * 3, col, k=k) for c, r in bs], mt(mat, vcol=True, rough=.6, coat=.08), voxel=voxel, smooth=smooth, extra_col=paint); o.vertex_groups.clear(); return o
def inst(o, loc, s=1., rz=0., rx=0., ry=0.):
    q = bpy.data.objects.new(o.name + '_', o.data); q.location = loc; q.scale = (s,) * 3 if np.ndim(s) == 0 else s; q.rotation_euler = (rx, ry, rz); bpy.context.scene.collection.objects.link(q)
    for c in o.children: k = bpy.data.objects.new(c.name + '_', c.data); k.parent = q; bpy.context.scene.collection.objects.link(k)
    return q
def away(o): o.location = (0, -300, -300); return o
def light(kind, e, col, rot=None, loc=None, size=.2):
    L = bpy.data.lights.new(kind, kind); L.energy = e; L.color = col
    if kind == 'SUN': L.angle = size
    else: L.shadow_soft_size = size
    o = bpy.data.objects.new(kind, L); bpy.context.scene.collection.objects.link(o)
    if rot is not None: o.rotation_euler = Vector(rot).to_track_quat('-Z', 'Y').to_euler()             # rot 是光走的方向
    if loc is not None: o.location = loc
    return o
def world(c, s):
    w = bpy.data.worlds.new('天光'); bpy.context.scene.world = w; w.use_nodes = True; b = w.node_tree.nodes['Background'].inputs; b[0].default_value = (*lin(c), 1); b[1].default_value = s
def camera(loc, at, lens, fstop=None, focus=None):
    c = bpy.data.cameras.new('机'); c.lens = lens; o = bpy.data.objects.new('机', c); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.collection.objects.link(o); bpy.context.scene.camera = o; c.clip_end = 300
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = focus
    return o
def halo(loc, r, col, a, cam):
    """灯笼周围一团光，永远朝着镜头。摆在镜头和灯中间，缩到一半大，不会被地面切断。"""
    o = disc(0, 0, r * .5, 0, col, col, '光晕', a, 1.); v = Vector(cam) - Vector(loc); loc = Vector(loc) + v * .5; o.rotation_euler = v.to_track_quat('-Y', 'Z').to_euler(); o.location = loc; return o

def tree(seed, col, dark, snow=None, trunk='#5a3550'):
    g = np.random.default_rng(seed); bs = [((0, 0, 1.55), (.62, .55, .60))] + [((g.uniform(-.5, .5), g.uniform(-.3, .3), g.uniform(1.15, 2.1)), g.uniform(.28, .42)) for _ in range(9)]
    def paint(P, col0):
        c = lin(dark) + (lin(col) - lin(dark)) * ss(.8, 2.2, P[:, 2])[:, None]
        if snow: h = ss(.05, .16, P[:, 2] - np.interp(P[:, 0] + .08 * np.sin(P[:, 0] * 17) + .3 * P[:, 1], np.linspace(-1, 1, 9), [1.35, 1.45, 1.62, 1.78, 1.86, 1.80, 1.6, 1.42, 1.3])); c = c + (lin(snow) - c) * h[:, None]
        return c
    o = lump('树', bs, col, .055, .07, paint); V, F = C.tube([(0, 0, -.3), (.02, 0, .5), (0, 0, 1.3)], [.12, .085, .07], 10); t = C.mesh('干', V, F, mt('漆景', vcol=True, rough=.6), lin(trunk)); t.parent = o; return o

def one(R, p, wind=(0, 0, 0), n=40):
    """只摆一个姿势：让鬃毛和尾巴在风里晃一会儿再停住。"""
    P = [dict(p, foot=dict(p['foot'])) for _ in range(n)]; R.springs(P, wind=lambda i: np.array(wind) * (1 + .15 * np.sin(i * .5))); return P[-1]
def stand(R, x, y, yaw, **k):
    p = R.pose(**k); p['pos'] = np.array([x, y, p['pos'][2]]); p['rot'][1] = yaw
    for n in rig.LEGS: p['foot'][n] = rig.Rz(yaw) @ np.array(R.J[n]['foot'], float) + [x, y, 0]
    return p

# ---------- 麦子 ----------
def wheat(seed, bend=.5, h=.80):
    """一根胖麦子：弯杆加两排圆麦粒。"""
    g = np.random.default_rng(seed); t = np.linspace(0, 1, 9); P = np.c_[-bend * .55 * t ** 2.2, 0 * t, h * t * (1 - .10 * bend * t ** 2)]; a, b = lin('#eec04c'), lin('#fff0a2'); V, F = C.tube(P, .0085, 6); VV, FF, CC, n0 = [V], [tuple(f) for f in F], [np.repeat((lin('#c89a3e') + (a - lin('#c89a3e')) * t[:, None]), 6, 0)], len(V)
    d = C.nrm(P[-1] - P[-2]); s = np.cross(d, [0, 1., 0]); q = P[-1]; cur = d
    for i in range(6):
        cur = C.nrm(cur + np.array([-.10 * bend, 0, -.10 * bend])); q = q + cur * .036; sd = np.cross(cur, [0, 1., 0])
        for e in ((1, -1) if i < 5 else (0,)):
            ax = C.nrm(cur + sd * .45 * e); y = np.array([0, 1., 0]); v, f = C.ball((0, 0, 0), (.0215, .0225, .036), 9, 7); W = v @ np.stack([C.nrm(np.cross(y, ax)), y, ax]) + q + sd * .021 * e
            VV.append(W); FF += [tuple(j + n0 for j in k) for k in f]; n0 += len(W); CC.append(np.tile(a + (b - a) * (.35 + .13 * i), (len(W), 1)))
    return away(C.mesh('麦', np.concatenate(VV), FF, mt('漆麦', vcol=True, rough=.5, coat=.12), np.concatenate(CC)))

def clump(ws, seed, w=.92, n=9, name='麦丛'):
    """一小排麦子并成一个网格，摆的时候按丛摆。"""
    g = np.random.default_rng(seed); VV, FF, CC, k = [], [], [], 0
    for i in range(n):
        me = ws[g.integers(len(ws))].data; m = len(me.vertices); V = np.empty(m * 3); me.vertices.foreach_get('co', V); C4 = np.empty(m * 4); me.color_attributes['Col'].data.foreach_get('color', C4); a = g.uniform(-.5, .5); s = g.uniform(.84, 1.10)
        VV.append(V.reshape(-1, 3) @ (rig.Rz(a) @ rig.Ry(-.12 + g.uniform(-.06, .06))).T * s + [(i / (n - 1) - .5) * w + g.uniform(-.05, .05), g.uniform(-.16, .16), 0]); FF += [tuple(v + k for v in p.vertices) for p in me.polygons]; CC.append(C4.reshape(-1, 4)[:, :3]); k += m
    return away(C.mesh(name, np.concatenate(VV), FF, _mat['漆麦'], np.concatenate(CC)))

_peb = {}
def PEB():
    if 'o' not in _peb: v, f = C.ball((0, 0, 0), (1, 1, 1), 10, 7); _peb['o'] = away(C.mesh('石', v, f, mt('石', color='#f0b98a', rough=.5)))
    return _peb['o']

# ---------- 雪地 ----------
def snow_mat(line=True):
    m = lib.soft('雪', vcol=True, rough=.55, coat=.15, bump=.25, bump_scale=2.2); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    if line:                                                                         # 那道亮线直接长在雪里，两边慢慢化开
        N = nt.nodes.new; g = N('ShaderNodeNewGeometry'); s = N('ShaderNodeSeparateXYZ'); nt.links.new(g.outputs['Position'], s.inputs[0])
        def M(op, a, c=None):
            q = N('ShaderNodeMath'); q.operation = op
            for i, k in enumerate((a, c)):
                if k is None: continue
                if isinstance(k, (int, float)): q.inputs[i].default_value = k
                else: nt.links.new(k, q.inputs[i])
            return q.outputs[0]
        wob = M('MULTIPLY', M('SINE', M('MULTIPLY', s.outputs['Y'], 1.3)), .018); d = M('ABSOLUTE', M('ADD', s.outputs['X'], wob))
        core = M('MULTIPLY', M('EXPONENT', M('MULTIPLY', M('POWER', M('DIVIDE', d, .045), 2.), -1.)), 4.0); hal = M('MULTIPLY', M('EXPONENT', M('DIVIDE', d, -.20)), .55)
        nt.links.new(M('ADD', core, hal), b.inputs['Emission Strength']); b.inputs['Emission Color'].default_value = (*lin('#ffd987'), 1); m.cycles.emission_sampling = 'NONE'
    return m
