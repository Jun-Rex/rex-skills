"""线世界 396 到 911 帧：布景、灯、镜头、飘雪、花开、烟花。env_line.setup() 之后 env_line.fx(脚印, 灯笼, 小羊位置)。"""
import sys; sys.dont_write_bytecode = True
import bpy, json, os, numpy as np
import lib, rig, dir_c as C, dir_c_set as D
from mathutils import Vector
lin, ss, inst = C.lin, C.ss, D.inst
A0, A1, LAND = 395, 912, 652
FR = np.arange(A0, A1 + 1); LX, LY = 1.1, 0.
CUTS = [396, 450, 534, 582, 624, 684]
S0 = [(0, '#a29ce0'), (.25, '#7f7fd0'), (.5, '#4549a4'), (.8, '#22266e'), (1, '#15174a')]        # 深夜
S1 = [(0, '#ffc9a6'), (.22, '#ffa9ae'), (.42, '#c583c4'), (.70, '#6a56b0'), (1, '#33307e')]      # 泛起黎明
KR = ([652, 658, 668, 684, 720, 780, 850, 912], [0, .9, 2.2, 4.2, 9.5, 19, 30, 38])              # 化雪的半径
def radius(f): return np.interp(f, *KR)
def dawn(f): return .30 * ss(652, 672, f) + .70 * ss(684, 850, f)
def when(d): return np.interp(d, KR[1], KR[0])                                                    # 化到这么远是第几帧
ST = {}

def path0():
    """没给小羊位置时自己顶一条。"""
    k = np.array([(652, 1.1, 0), (664, 1.15, 0), (684, 2.6, .3), (740, 6.6, 2.6), (800, 10.6, 6.6), (911, 17, 15)], float)
    from scipy.interpolate import PchipInterpolator as Q
    return {int(f): (float(Q(k[:, 0], k[:, 1])(f)), float(Q(k[:, 0], k[:, 2])(f))) for f in range(652, 913)}

def key(nt_idb, path, idx, v, fr=FR, interp='LINEAR'): lib.fcurve(nt_idb, path, idx, fr, v, interp)
def math_(nt):
    def M(op, a, b=None, c=None):
        q = nt.nodes.new('ShaderNodeMath'); q.operation = op
        for i, k in enumerate((a, b, c)):
            if k is None: continue
            if isinstance(k, (int, float)): q.inputs[i].default_value = k
            else: nt.links.new(k, q.inputs[i])
        return q.outputs[0]
    return M
def val(nt, name, v):
    """一个随帧走的数。"""
    n = nt.nodes.new('ShaderNodeValue'); n.name = name; key(nt, f'nodes["{name}"].outputs[0].default_value', -1, v); return n.outputs[0]
def rgbmix(nt, fac, a, b, kind='MIX'):
    m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = kind; I = [i for i in m.inputs if i.enabled]
    for s, k in zip(I, (fac, a, b)):
        if hasattr(k, 'links'): nt.links.new(k, s)
        else: s.default_value = k if np.ndim(k) == 0 else (*k, 1)
    return [o for o in m.outputs if o.enabled][0]

# ---------- 天 ----------
def sky(Rr=135., n=64, m_=90):
    """弯的天幕，斜着看天色也是平的。"""
    t = np.linspace(0, 2.6, m_); f = lambda S: np.repeat(np.stack([np.interp(t, [q[0] for q in S], [lin(q[1])[i] for q in S]) for i in range(3)], -1)[:, None], n, 1); a = np.linspace(-1.45, 1.45, n)
    V = np.stack([np.repeat(Rr * np.sin(a)[None], m_, 0), np.repeat(Rr * np.cos(a)[None] - 5, m_, 0), np.repeat(((-8 + 34 * t) * Rr / 65)[:, None], n, 1)], -1); m = bpy.data.materials.new('夜天'); m.use_nodes = True
    o = D.quiet(C.mesh('天', V, C.grid_faces(m_, n), m, f(S0))); a = o.data.color_attributes.new('Col2', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[f(S1).reshape(-1, 3), np.ones(m_ * n)].ravel())
    nt = m.node_tree; nt.nodes.clear(); at = []
    for n in ('Col', 'Col2'): k = nt.nodes.new('ShaderNodeAttribute'); k.attribute_name = n; at.append(k.outputs['Color'])
    e = nt.nodes.new('ShaderNodeEmission'); u = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(rgbmix(nt, val(nt, '黎明', dawn(FR)), *at), e.inputs[0]); nt.links.new(e.outputs[0], u.inputs[0]); m.cycles.emission_sampling = 'NONE'

def moon():
    """每个镜头月亮各摆各的位置，切镜时才动。"""
    E = bpy.data.objects.new('月架', None); bpy.context.scene.collection.objects.link(E)
    P = [(D.disc(0, 0, 1., 0, '#fff8e0', '#ffdcaa', '月'), 0)] + [(D.disc(0, 0, r, .02 * i, '#d9d0ff', '#d9d0ff', '月晕', a), i) for i, (r, a) in enumerate(((1.30, .055), (1.62, .040)), 1)]
    for o, _ in P: o.parent = E
    #      镜头   x     z    大小  转
    K = [(66., 7.6, 12.5, -.85), (3.2, 3.2, 9.3, 0), (1.6, 5.4, 9.0, 0), (6.5, 5.5, 8.5, -.05), (7.5, 5.4, 9.4, -.08), (37.5, 5.2, 9.6, -.50)]
    i = np.clip(np.searchsorted(CUTS, FR, 'right') - 1, 0, 5); K = np.array(K)[i]
    M = np.array([rig.mat(rig.Rz(k[3]) * k[2], (k[0], 57., k[1])) for k in K]); lib.bake_object(E, FR, M)

# ---------- 雪地，会化成草地 ----------
def gdist(X, Y):
    if 'path' not in ST: ST['path'] = np.array(list(path0().values()))[::6]
    P = ST['path']; return np.min(np.hypot(X[..., None] - P[:, 0], Y[..., None] - P[:, 1]), -1)
def gz(X, Y):
    X, Y = np.asarray(X, float), np.asarray(Y, float); far = ss(1.8, 5.5, gdist(X, Y)) * ss(1.0, 3.5, np.hypot(np.maximum(np.abs(X + 1.) - 2.6, 0), Y))
    return far * (.07 * np.sin(X * 1.1 + Y * .8) + .09 * np.sin(X * .5 - Y * .45 + 1) + .05) + .9 * ss(17, 34, Y) * ss(2, 9, gdist(X, Y))
def ground():
    x = np.r_[np.linspace(-34, -6.2, 40), np.linspace(-6, 7, 150), np.linspace(7.2, 60, 110)]; y = np.r_[np.linspace(-7, 3, 90), np.linspace(3.15, 36, 90)]; X, Y = np.meshgrid(x, y)
    m = lib.soft('雪地化', vcol=True, rough=.55, coat=.15, bump=.25, bump_scale=2.2); nt = m.node_tree; b = nt.nodes['Principled BSDF']; M = math_(nt); L = nt.links.new
    C.mesh('雪地', np.stack([X, Y, gz(X, Y)], -1), C.grid_faces(len(y), len(x)), m, lin('#e6e8ff'))
    g = nt.nodes.new('ShaderNodeNewGeometry'); s = nt.nodes.new('ShaderNodeSeparateXYZ'); L(g.outputs['Position'], s.inputs[0]); X, Y = s.outputs['X'], s.outputs['Y']
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.7; n.inputs['Detail'].default_value = 2; L(g.outputs['Position'], n.inputs['Vector']); N = M('SUBTRACT', n.outputs[0], .5)
    n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = .55; L(g.outputs['Position'], n2.inputs['Vector'])
    # 发光的线，落地后亮一下，再慢慢淡成一道暖边
    wob = M('MULTIPLY', M('SINE', M('MULTIPLY', Y, 1.3)), .018); d = M('ABSOLUTE', M('ADD', X, wob)); t = FR.astype(float)
    pw = 1 + .10 * np.sin(t * .21) + .9 * np.exp(-((t - 654) / 6.) ** 2) - .72 * ss(662, 700, t); wd = .045 + .05 * ss(652, 690, t)
    core = M('MULTIPLY', M('EXPONENT', M('MULTIPLY', M('POWER', M('DIVIDE', d, val(nt, '线宽', wd)), 2.), -1.)), 4.); hal = M('MULTIPLY', M('EXPONENT', M('DIVIDE', d, -.20)), .55); line = M('MULTIPLY', M('ADD', core, hal), val(nt, '线亮', pw))
    # 化雪：离落点多远比半径小就是草，边上有一圈光
    r = M('SQRT', M('ADD', M('POWER', M('ABSOLUTE', M('SUBTRACT', X, LX)), 2.), M('POWER', M('ABSOLUTE', Y), 2.))); e = M('SUBTRACT', val(nt, '半径', radius(t)), M('ADD', r, M('MULTIPLY', N, 1.1)))
    q = M('MULTIPLY', M('MINIMUM', M('MAXIMUM', M('DIVIDE', e, .35), 0.), 1.), M('MINIMUM', M('MAXIMUM', M('DIVIDE', M('ADD', M('ADD', X, .12), M('MULTIPLY', N, .55)), .16), 0.), 1.))
    rim = M('MULTIPLY', M('MULTIPLY', M('EXPONENT', M('MULTIPLY', M('POWER', M('ABSOLUTE', M('DIVIDE', e, .22)), 2.), -1.)), M('GREATER_THAN', X, -.1)), val(nt, '边亮', 1.3 * ss(651, 654, t) * (1 - ss(676, 730, t))))
    at = [k for k in nt.nodes if k.type == 'ATTRIBUTE'][0].outputs['Color']; grass = rgbmix(nt, n2.outputs[0], lin('#4f9a4a'), lin('#c3dc6a')); L(rgbmix(nt, q, at, grass), b.inputs['Base Color'])
    L(M('ADD', M('MULTIPLY', line, M('SUBTRACT', 1., M('MULTIPLY', q, .55))), rim), b.inputs['Emission Strength']); b.inputs['Emission Color'].default_value = (*lin('#ffd987'), 1); m.cycles.emission_sampling = 'NONE'

def tint():
    """布景漆的总色：夜里是原色，黎明时泛粉。"""
    m = D.mt('漆景', vcol=True); nt = m.node_tree; b = nt.nodes['Principled BSDF']; a = [n for n in nt.nodes if n.type == 'ATTRIBUTE'][0].outputs['Color']; w = dawn(FR); n = nt.nodes.new('ShaderNodeCombineColor'); n.name = '总色'
    for i, c in enumerate((1.42, .98, .94)): key(nt, f'nodes["总色"].inputs[{i}].default_value', -1, 1 + (c - 1) * w)
    o = rgbmix(nt, 1., a, n.outputs[0], 'MULTIPLY')
    for k in ('Base Color', 'Emission Color'): nt.links.new(o, b.inputs[k])

def scale_keys(o, s, f0, n=16, off=False):
    """弹出来长大。off 是反过来缩没。"""
    t = np.arange(0, n + 1); u = t / n; k = 1 - np.exp(-5.2 * u) * np.cos(9.5 * u); k = k / k[-1]
    if off: k = 1 - ss(0, .3, u)
    f0 = int(round(f0)); fr = np.r_[A0, f0, f0 + t[1:]] if f0 > A0 else f0 + t; v = np.r_[k[0], k[0], k[1:]] if f0 > A0 else k; s = np.broadcast_to(s, 3)
    for i in range(3): lib.fcurve(o, 'scale', i, fr, np.maximum(v, 1e-3) * s[i])

# ---------- 镜头 ----------
def cams():
    f = FR.astype(float); P, T, Z = np.zeros((len(f), 3)), np.zeros((len(f), 3)), np.zeros(len(f)); e = lambda a, b: ss(a, b, f)[:, None]; u = lambda a, b: np.clip((f - a) / (b - a), 0, 1)[:, None]
    mix = lambda a, b, k: np.array(a, float) + (np.array(b, float) - np.array(a, float)) * k
    def put(a, b, p, t, z): m = (f >= a) & (f < b); P[m], T[m], Z[m] = np.broadcast_to(p, P.shape)[m], np.broadcast_to(t, T.shape)[m], np.broadcast_to(z, f.shape)[m]
    put(0, 450, mix((-2.72, -2.10, .66), (-2.50, -1.92, .60), u(396, 450)), mix((-.62, .06, .50), (-.66, .04, .48), u(396, 450)), 50)
    put(450, 534, mix((-1.62, -5.1, .84), (-1.42, -4.65, .78), u(450, 534)), mix((-1.60, 0, .72), (-1.42, 0, .68), u(450, 534)), 43)
    put(534, 582, mix((-1.32, -3.55, .84), (-1.20, -3.25, .78), u(534, 582)), mix((-1.24, 0, .76), (-1.14, 0, .72), u(534, 582)), 46)
    k = e(600, 621); put(582, 624, mix((-1.30, -2.60, .55), (.18, -2.60, .46), k) + u(582, 624) * [0, .12, 0], mix((-.57, 0, .47), (-.35, 0, .52), k), 46)
    k = e(630, 654); k2 = e(653, 682); put(624, 684, mix((-.85, -5.1, .62), (-.12, -5.2, .60), k) + (np.array([.05, -.6, .22]) * k2), mix((-.80, 0, .86), (-.12, 0, .98), k) + (np.array([.05, 0, .46]) * k2), 35 - 4.5 * k2[:, 0])
    k = e(684, 760); k3 = ss(800, 916, f)[:, None]; p = mix((-1.75, -5.85, 1.36), (-1.95, -5.55, 1.52), k) + k3 * [.0, 1.15, -.24]; a = np.radians(18.5 + 5.0 * k - 4.6 * k3); el = np.radians(.9 + .5 * k - .9 * k3)
    put(684, 9999, p, p + np.c_[np.sin(a) * np.cos(el), np.cos(a) * np.cos(el), np.sin(el)], 30 + 0 * f)
    o = D.camera(P[0], T[0], 45); o.data.clip_end = 400; M = []
    for p, t in zip(P, T): z = C.nrm(p - t); x = C.nrm(np.cross([0, 0, 1.], z)); M.append(rig.mat(np.stack([x, np.cross(z, x), z], -1), p))
    lib.bake_object(o, FR, np.array(M)); key(o.data, 'lens', -1, Z); ST['cam'], ST['P'], ST['T'] = o, P, T; return o

def setup():
    D.SELF[0] = .34; g = np.random.default_rng(8); w = dawn(FR); sky(); moon(); ground(); tint()
    D.world('#5a68c8', .36); b = bpy.context.scene.world.node_tree
    for i in range(3): key(b, 'nodes["Background"].inputs[0].default_value', i, lin('#5a68c8')[i] + (lin('#e0a0c0')[i] - lin('#5a68c8')[i]) * w)
    key(b, 'nodes["Background"].inputs[1].default_value', -1, .36 + .16 * w)
    v, fc = C.ball((0, 0, 0), (1, 1, 1), 8, 6); st = D.away(C.mesh('星', v, fc, D.glow('亮面'), lin('#fff2d0')))
    for i in range(170): q = D.quiet(inst(st, (g.uniform(-45, 110), 58.5, g.uniform(8, 25)), g.uniform(.05, .17)))
    cl = D.away(D.lump('云', [((x, 0, z), (r * 1.3, r * .6, r)) for x, z, r in ((-2.2, 0, .5), (-1.2, .3, .75), (0, .5, .95), (1.2, .25, .7), (2.2, 0, .45))], '#aab0ea', .10, .10, lambda P, c: lin('#6a6fc4') + (lin('#d5d3f6') - lin('#6a6fc4')) * ss(-.5, 1., P[:, 2])[:, None]))
    for i, (x, y, z, s) in enumerate(((-15, 46, 7.4, 2.0), (16.5, 43, 5.6, 1.7), (-6.5, 44, 4.2, 1.3), (30, 45, 4.6, 1.5), (62, 46, 8.0, 2.3), (47, 44, 4.4, 1.6), (4, 47, 5.2, 1.2), (80, 46, 5, 2.))): o = inst(cl, (x, y, z), s); key(o, 'location', 0, x + (FR - 396) * .0035)
    D.hill(38, lambda x: 2.6 + 1.7 * np.sin(x * .17 + 2.6) + .6 * np.sin(x * .4), '#8f93dc', '#c0b4ea', -50, 105, n=460, r=.7, fade=5)
    D.hill(31, lambda x: 1.9 + 1.1 * np.sin(x * .22 + .4) + .4 * np.sin(x * .55 + 1), '#6a72cc', '#a3a2e4', -45, 90, n=420, r=.6, fade=4)
    D.hill(25, lambda x: 1.0 + .6 * np.sin(x * .3 + 4.0) + .22 * np.sin(x * .8), '#4b56b0', '#868edc', -40, 75, n=380, r=.5, fade=3)
    ts = [D.away(D.tree(i, '#3f4a9c', '#2c2f78', '#e4e6ff', '#3a2c5c')) for i in (1, 2, 7)]; bl = [D.away(D.tree(i, a, c, None, '#5a3550')) for i, a, c in ((1, '#ffc4cf', '#e0688c'), (2, '#ffe0d6', '#ee8f9c'), (7, '#ffb0c0', '#cf5684'))]
    for x, y, s, k in ((-6.6, 15.5, 1.5, 0), (-8.8, 16, 1.9, 1), (-4.6, 16.4, 1.1, 2), (-5.6, 6.6, 1.05, 1), (-6.9, 7.4, 1.4, 2), (-12, 9, 1.6, 0), (2.1, 10.5, 1.0, 2), (3.6, 12.0, 1.45, 0), (1.1, 14.5, 1.3, 1), (6.4, 15.5, 1.5, 1), (9.4, 18.5, 1.3, 2), (12.0, 21, 1.6, 0), (12.5, 4.6, 1.3, 2), (15.2, 6.6, 1.6, 1), (18.6, 9.0, 1.5, 0), (22.5, 12.8, 1.7, 2), (19, 5.0, 1.9, 1), (26, 18, 1.9, 0), (28, 11, 2.1, 1)):
        z = float(gz(x, y)) - .05; r = g.uniform(0, 6); o = inst(ts[k], (x, y, z), s, r)
        if x > 0: f0 = when(np.hypot(x - LX, y)); scale_keys(o, s, f0, 14, True); q = inst(bl[k], (x, y, z), s, r); scale_keys(q, s, f0 + 3, 22)       # 雪树抖掉雪，开成花树
    for x, y, s in ((-3.3, 17.2, 1.1), (-5.2, 18.0, .9), (4.9, 21.5, 1.1), (7.6, 22.5, .9)):
        z = float(gz(x, y)) + .05; a = D.lump('屋', [((0, 0, .45), (.62, .5, .5)), ((0, 0, .15), (.66, .52, .4))], '#4a4490', .06, .05); b2 = D.lump('屋顶', [((0, 0, .98), (.86, .66, .34)), ((.42, 0, 1.24), (.13, .13, .22))], '#eceeff', .06, .05); D.disc(x - .05 * s, z + .42 * s, .17 * s, y - .62 * s, '#ffc25a', '#ff9a3c', '窗')
        for q in (a, b2): q.location = (x, y, z); q.scale = (s,) * 3
    pile = D.away(D.lump('雪堆', [((0, 0, 0), (1.0, .7, .62)), ((.7, .1, -.1), (.65, .5, .42)), ((-.65, -.05, -.12), (.6, .5, .38))], '#dfe3ff', .06, .2))
    for x, y, s in ((-4.7, -1.3, .55), (-4.0, 1.9, .6), (-3.0, 3.6, .5), (-1.6, 3.2, .42), (-5.4, 3.4, .8), (-2.4, 6.2, .7), (1.7, 3.0, .45), (3.0, 4.8, .6), (2.9, -1.9, .4), (5.5, -1.2, .6), (8.5, .8, .7), (6.0, 6.5, .6)):
        o = inst(pile, (x, y, float(gz(x, y)) - .03), s)
        if x > 0: scale_keys(o, s, when(np.hypot(x - LX, y)), 26, True)
    cam = cams()
    # 飘雪：绕着镜头落，落地后右边慢慢停
    fl = D.away(C.mesh('雪花', v, fc, D.mt('雪花', color='#ffffff', rough=.5, emit=.35))); P, T = ST['P'], ST['T']; t = FR - 396.
    for i in range(210):
        dy, sx, s, vz, ph = g.uniform(1.2, 13) if i > 14 else g.uniform(.9, 1.3), g.uniform(-1, 1), g.uniform(.008, .021), g.uniform(.011, .021), g.uniform(0, 6); H = 1.6 + .42 * dy; z = (g.uniform(0, H) - vz * t) % H
        d = C.nrm((T - P) * [1, 1, 0]); r = np.stack([d[:, 1], -d[:, 0], 0 * d[:, 0]], -1); c = P * [1, 1, 0] + d * dy + r * (sx * dy * .8 + .10 * np.sin(t * .05 + ph))[:, None]; o = inst(fl, (0, 0, 0), s if i > 14 else s * .5)
        i0 = np.clip(np.searchsorted(CUTS, FR, 'right') - 1, 0, 5); c = np.where((i0 == 4)[:, None], c * [0, 1, 0] + [.4 + sx * dy * .9, 0, 0], c)          # 跟拍时雪不跟着镜头走
        k = np.where((z < .03) | (c[:, 0] > .1) & (FR > 656) & (np.hypot(c[:, 0] - LX, c[:, 1]) < radius(FR)) | (FR > 700) & (i % 3 > 0), 1e-3, 1.); c[:, 2] = z
        for j in range(3): key(o, 'location', j, c[:, j]); key(o, 'scale', j, k * o.scale[0], interp='CONSTANT')
    # 线上飘起来的光点，落地后散开升上去
    sp = D.away(C.mesh('光点', v, fc, C.mats()['亮点'].copy())); sp.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (*lin('#ffd987'), 1)
    for i in range(80):
        y, x0, z0, s, ph = g.uniform(-3, 9), g.normal(0, .06), g.uniform(0, 1), g.uniform(.004, .011), g.uniform(0, 6); h = (z0 + t * g.uniform(.002, .005)) % 1; b = ss(652, 700, FR) * g.uniform(.4, 2.2)
        key(o := inst(sp, (0, y, 0), s), 'location', 0, x0 + .05 * np.sin(t * .06 + ph) + b * g.uniform(-.3, 1.)); key(o, 'location', 2, .02 + .42 * h + b * 1.2); k = s * (1 - h * .7) * (1 + .9 * np.exp(-((FR - 662) / 10.) ** 2)) * (1 - ss(700, 760, FR))
        for j in range(3): key(o, 'scale', j, np.maximum(k, 1e-5))
    # 灯：月光从背后勾边，正面一盏冷的托底，黎明慢慢变暖
    a = D.light('SUN', .85, lin('#c4ccff'), (.35, .8, -.7), size=.35); m = D.light('SUN', 2.6, lin('#fff0d0'), (-.38, -.9, -.45), size=.10)
    key(a.data, 'energy', -1, .85 + .75 * w); key(m.data, 'energy', -1, 2.6 + .5 * w)
    for i in range(3): key(a.data, 'color', i, lin('#c4ccff')[i] + (lin('#ffd2cc')[i] - lin('#c4ccff')[i]) * w); key(m.data, 'color', i, lin('#fff0d0')[i] + (lin('#ffc890')[i] - lin('#fff0d0')[i]) * w)
    return cam

# ---------- 花 ----------
def flower(at, h, r, col, mid, lean, spin):
    """一朵胖花：五片圆花瓣一个花心一根杆。"""
    top = np.array(at) + [lean[0] * h, lean[1] * h, h]; Vt, Ft = C.tube([at, (np.array(at) + top) / 2 + [0, 0, .01], top], .0065, 5); P = [(Vt, Ft, D.mt('花杆', color='#5c9a48', rough=.55))]; T = rig.rpy(-.95 + .3 * lean[0], -np.pi / 2 + spin * .3)
    for i in range(5): v, f = C.ball((r * .62, 0, 0), (r * .52, r * .40, r * .17), 9, 6); P.append(((v @ (rig.Ry(-.30)).T @ rig.Rz(i * 1.2566 + spin).T) @ T.T + top, f, D.mt('瓣' + col, color=col, rough=.5, coat=.15, emit=.10)))
    v, f = C.ball((0, 0, r * .10), (r * .30, r * .30, r * .20), 8, 6); P.append((v @ T.T + top, f, D.mt('心' + mid, color=mid, rough=.5, emit=.12))); return P
def patch(name, seed, nf, col, w=.20, blades=8):
    g = np.random.default_rng(seed); P = []
    for i in range(blades):
        a = g.uniform(-w, w, 2); h = g.uniform(.05, .13); q = g.uniform(-.05, .05, 2); v, f = C.tube([(*a, -.01), (*(a + q * .4), h * .6), (*(a + q), h)], [.010, .008, .002], 4); P.append((v, f, D.mt('草%d' % (i % 2), color=('#6fb04c', '#a8cf5e')[i % 2], rough=.6)))
    for i in range(nf): a = g.uniform(-w, w, 2) if nf > 1 else (0, 0); P += flower((*a, 0), g.uniform(.10, .22), g.uniform(.062, .090), col[i % len(col)][0], col[i % len(col)][1], g.uniform(-.25, .25, 2), g.uniform(0, 6))
    return D.away(C.join(name, P))
PINK, MILK, YEL = ('#ff8fa6', '#ffd666'), ('#fff1dc', '#ffb43c'), ('#ffc63e', '#d9721e')

def nums(c):
    if isinstance(c, dict): c = [c.get('frame', c.get('f', c.get('帧', 0))), c.get('p', c.get('pos', c.get('xy', (c.get('x', 0), c.get('y', 0)))))]
    out = []
    for k in c:
        if isinstance(k, str): continue
        if np.ndim(k): out += [float(a) for a in np.ravel(k)]
        else: out.append(float(k))
    return out

def fx(contacts_lamb=None, lamp=None, lamb_xy=None):
    g = np.random.default_rng(21); xy = {int(k): (float(v[0]), float(v[1])) for k, v in (lamb_xy or path0()).items() if int(k) >= LAND}; F = np.array(sorted(xy)); Q = np.array([xy[f] for f in F]); con = [nums(c) for c in (contacts_lamb or [])]
    if not con: con = [(f, *xy[f]) for f in F[::4]]
    con = [c for c in con if c[0] >= LAND - 1 and c[1] > .25]
    one = [patch('花%d' % i, 30 + i, 1, [c], .05, 3) for i, c in enumerate((PINK, MILK, YEL))]; many = [patch('花丛%d' % i, 40 + i, n, c) for i, (n, c) in enumerate(((4, (PINK, MILK)), (5, (PINK, PINK, YEL)), (4, (MILK, YEL)), (3, (PINK,)), (0, (PINK,))))]
    def put(o, x, y, s, f0): s = s * low(x, y); q = inst(o, (x, y, float(gz(x, y))), s, g.uniform(-.7, .7)); scale_keys(q, s, max(f0, LAND + 1), 18)
    def low(x, y): return 1 - .42 * ss(.0, .8, np.interp(x, Q[:, 0], Q[:, 1]) - y) * (1 - ss(18, 22, x))
    for i, c in enumerate(con):                                                      # 每个蹄印开一朵，旁边再冒几朵
        f, x, y = c[:3]; put(one[i % 3], x, y, .75 + .35 * ss(652, 700, f), f + 5)
        for j in range(2 if f < 672 else 1): a, r = g.uniform(0, 6.28), g.uniform(.16, .40); put(one[g.integers(3)], x + r * np.cos(a), max(y + r * np.sin(a), y - .3), g.uniform(.6, .95), f + 6 + r * 16)
    T = np.gradient(Q, axis=0); T = np.array([np.convolve(np.pad(T[:, i], 8, 'edge'), np.ones(17) / 17, 'valid') for i in (0, 1)]).T; T = C.nrm(T + 1e-9 * np.array([1, 0]))
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]; s = .3
    while s < L[-1] + 5:                                                             # 沿路两侧成片开出去，路中间留给它跑
        i = min(np.searchsorted(L, s), len(F) - 1); p = Q[i] + T[i] * max(s - L[-1], 0); n = np.array([-T[i][1], T[i][0]]); dn = 1 if s < 10 else 1.6
        for sd in (1, -1):
            for lo, hi in ((.38, .8), (.7, 1.5), (1.4, 2.9)):
                o = g.uniform(lo, hi); x, y = p + n * sd * o + g.uniform(-.15, .15, 2)
                if x > .30 + .15 * abs(np.sin(y * 3)) and (sd > 0 or lo < 1 or g.random() < .62): put(many[g.choice(5, p=(.29, .16, .30, .10, .15))], x, y, g.uniform(.8, 1.25) * (1 + .35 * ss(6, 18, s)), F[i] + 3 + o * 9 + (14 if s > L[-1] else 0))
        s += .30 * dn
    k = 0
    while k < 260:                                                                   # 整片草地上零星的花和草
        x, y = g.uniform(.2, 24), g.uniform(-3.4, 20)
        if y < x * 1.6 + 9 and y > x * .55 - 6.5 and np.min(np.hypot(Q[:, 0] - x, Q[:, 1] - y)) > .8: put(many[g.choice(5, p=(.14, .12, .14, .15, .45))], x, y, g.uniform(.75, 1.2) * (1 + .4 * ss(6, 18, y)), when(np.hypot(x - LX, y)) + g.uniform(2, 10)); k += 1
    for k in range(26):                                                              # 线边上贴着雪长出来的一排
        y = g.uniform(-3.2, 8); put(many[g.integers(5)], .30 + .25 * g.random() + .1 * np.sin(y * 2), y, g.uniform(.6, .95), when(np.hypot(LX, y)) + 6)
    fire(g)
    if isinstance(lamp, (np.ndarray, list)) and np.ndim(lamp) == 3:                    # 给的是每帧的位置
        q = np.asarray(lamp, float); E = bpy.data.objects.new('灯位', None); bpy.context.scene.collection.objects.link(E); c = q[:, :3, 3] + q[:, :3, :3] @ np.array([0, 0, -.295]); lamp = E
        for i in range(3): key(E, 'location', i, c[:, i], 396 + np.arange(len(c)))
    if lamp is not None and hasattr(lamp, 'matrix_world'):                            # 灯笼周围一团光，朝着镜头，跑远了也看得见
        b = next((c for c in lamp.children if c.type == 'LIGHT'), lamp); o = D.disc(0, 0, .42, 0, '#ff5a1c', '#ff5a1c', '光晕', .15, 1.); cam = ST['cam']
        for t, n in ((b, 1.), (cam, .5)): c = o.constraints.new('COPY_LOCATION'); c.target = t; c.influence = n
        c = o.constraints.new('TRACK_TO'); c.target = cam; c.track_axis = 'TRACK_NEGATIVE_Y'; c.up_axis = 'UP_Z'
        for i in range(3): key(o, 'scale', i, 1 + 3.6 * ss(684, 840, FR))
        z = D.disc(0, 0, .15, 0, '#ffb04a', '#ff8a2a', '灯火', 2.0, 1.)                  # 跑远以后那一粒灯火，隔着花也看得见
        for t, n in ((b, 1.), (cam, .5)): c = z.constraints.new('COPY_LOCATION'); c.target = t; c.influence = n
        c = z.constraints.new('TRACK_TO'); c.target = cam; c.track_axis = 'TRACK_NEGATIVE_Y'; c.up_axis = 'UP_Z'
        for i in range(3): key(z, 'scale', i, .001 + 1.7 * ss(700, 780, FR))

# ---------- 烟花 ----------
def fire(g):
    m = bpy.data.materials.new('烟花'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); i = nt.nodes.new('ShaderNodeObjectInfo'); e = nt.nodes.new('ShaderNodeEmission'); u = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(i.outputs['Color'], e.inputs[0]); nt.links.new(e.outputs[0], u.inputs[0]); m.cycles.emission_sampling = 'NONE'
    RED, GOLD, PK, WH = lin('#ff3a2a'), lin('#ffc24a'), lin('#ff8fb0'), lin('#fff0d8'); cols = (GOLD, RED, PK, WH)
    ev = [(652, -.10, 1.25, .60), (655, .55, .9, .42), (658, -.62, .95, .50), (663, .22, .8, .80), (668, -.30, 1.05, .72), (673, .72, 1.0, .66), (678, .02, .9, .46)]
    ev += [(684, .30, 1.15, .62), (689, -.28, .85, .74), (694, .72, 1.0, .58), (700, .02, .95, .82), (706, .50, 1.2, .76), (713, -.55, .9, .60), (719, .82, .9, .78), (726, .22, 1.0, .64), (734, .60, .85, .60), (742, -.15, 1.0, .74), (751, .40, 1.1, .78), (761, .78, .8, .62), (772, .10, .85, .66), (785, .55, .9, .70), (800, .30, .6, .58), (818, .70, .5, .52), (838, .12, .34, .36), (866, .80, .30, .34), (890, .30, .24, .30)]
    glow, gc = np.zeros(len(FR)), np.zeros((len(FR), 3)); bv, bf = C.ball((0, 0, 0), (1, 1, 1), 6, 5); P, T = ST['P'], ST['T']
    for n, (f0, lr, sz, up) in enumerate(ev):
        j = min((676 if f0 < 684 else 760), 912) - A0; d = C.nrm(T[j] - P[j]); r = C.nrm(np.cross(d, [0, 0, 1.])); w = .56 if f0 < 684 else .60; v = C.nrm(d * [1, 1, 0]) + r * lr * w * .92 + np.array([0, 0, .03 + (.36 if f0 < 684 else .27) * up]); c = P[j] + v * ((50 - P[j][1]) / v[1]); R = 5.2 * sz * (1 if f0 < 684 else 1.12)
        N = int(46 + 26 * min(sz, 1)); q = np.arange(N) + .5; ph = np.arccos(1 - 2 * q / N); th = np.pi * (1 + 5 ** .5) * q; dr = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], -1) * g.uniform(.80, 1.05, (N, 1)); dr[::4] *= .55
        rr = (.105 + .055 * min(sz, 1)) * g.uniform(.75, 1.2, (N, 1, 1)); B = bv[None] * rr; tail = np.clip(-np.einsum('kj,ij->ik', bv, C.nrm(dr)), 0, 1)[..., None]; E = dr[:, None] * R * (1 - .26 * tail); m1 = len(bv)
        o = D.quiet(C.mesh('烟花%d' % n, B.reshape(-1, 3), [tuple(a + k * m1 for a in t) for k in range(N) for t in bf], m, keys=dict(E=(B + E).reshape(-1, 3), G=(B + [0, 0, -R]).reshape(-1, 3), S=(B * 1e-3).reshape(-1, 3)))); o.location = c
        life = 34 + 10 * min(sz, 1); t = np.arange(0, life + 1); fr = f0 + t; u = t / life; K = o.data.shape_keys
        for nm, val_ in (('E', 1 - np.exp(-t / 5.2)), ('G', .42 * u ** 2), ('S', ss(.45, 1, u))): lib.fcurve(K, f'key_blocks["{nm}"].value', -1, fr, val_)
        c1 = cols[n % 4]; hot = np.exp(-t / 4.)[:, None]; br = (1 - .75 * ss(.4, 1, u))[:, None]; col = (c1 * (1 - hot * .7) + lin('#fff6e0') * hot * .7) * br * (2.0 + 1.6 * hot)
        for a in range(3): lib.fcurve(o, 'color', a, fr, col[:, a])
        lib.bake_visible(o, [A0, f0, f0 + life], [0, 1, 0]); gl = np.where(FR >= f0, np.exp(-np.maximum(FR - f0, 0) / 7.) * np.minimum((FR - f0 + 1) / 2., 1), 0) * sz ** 1.5; glow += gl; gc += gl[:, None] * c1
    L = D.light('SUN', 0., (1, 1, 1), (-.25, .35, -.9), size=.5); key(L.data, 'energy', -1, 1.25 * np.minimum(glow, 1.7)); gc = (gc + 1e-4) / (glow[:, None] + 1e-4); gc = gc / gc.max(1, keepdims=True) * .75 + .25
    for i in range(3): key(L.data, 'color', i, gc[:, i])
    os.makedirs(lib.SCENE, exist_ok=True); json.dump([[a, b, c] for a, b, c, _ in ev], open(lib.SCENE + '/ev_fire.json', 'w'))
