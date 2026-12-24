"""「今天」那段：十二扇悬浮窗口、冲出屏幕时飞出来的像素块、跟着窗口走的灯。全部只由拍子算。"""
import bpy, os, sys, numpy as np; from math import sin, cos, pi, radians as rad, exp, floor
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); import beat as B
OUT = B.WORK; E = B.EV; LASTK = int(np.ceil((B.TOTAL - B.ev_frame('s7.开工') + 2) / 2)) - 1      # 窗口内容一共几张，慢歌多、快歌少
cl = lambda x, a=0., b=1.: min(b, max(a, x))
def ss(a, b, x): x = cl((x - a) / (b - a)); return x * x * (3 - 2 * x)
def back(t, s=1.9): t = cl(t) - 1; return t * t * ((s + 1) * t + s) + 1
hit = lambda b, q, k: 0 if b < q else exp(-(b - q) * k)
W0, H0 = .40, .25
q0, qa, qh, qe = E['s7.开工'], E['s7.满屋'], E['s7.高潮'], E['s8.拉开']
# 出现的拍：前四扇跟着她的手，一拍一扇；满屋那一下起半拍一扇
ON = [q0, q0 + 1, q0 + 2, q0 + 3, qa, qa + .5, qa + 1, qa + 1.5, qa + 2, qa + 3, qa + 4, qa + 5]
LOW = {0: (-.56, .04, 1.17), 1: (.50, .12, 1.45), 4: (-.92, -.30, 1.10), 5: (1.06, -.34, 1.12)}          # 不转的四扇
RING = [2, 3, 6, 7, 8, 9, 10, 11]; BASE = {2: -38, 3: 10, 6: 52, 7: -84, 8: 96, 9: -128, 10: 141, 11: 187}
HAND = Vector((.17, -.36, 1.00))
def rounded(w, h, r, n=8):
    P = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1): a = rad(a0 + 90 * i / n); P.append((cx + r * cos(a), cy + r * sin(a)))
    return P
def 塑料(c):
    """像素块：有明暗面的小塑料方块，自己带一点点光"""
    m = bpy.data.materials.new('像素块'); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = .32; p.inputs['Emission Color'].default_value = (*c, 1); p.inputs['Emission Strength'].default_value = .35; return m
def emis(name, img=None, col=(1, 1, 1), k=1.):
    """只给镜头和反光看见，不当灯用（灯另外放），省噪点"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links; N.clear(); o = N.new('ShaderNodeOutputMaterial'); e = N.new('ShaderNodeEmission'); lp = N.new('ShaderNodeLightPath'); mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); L.new(lp.outputs['Is Glossy Ray'], mx.inputs[1]); mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = k; L.new(mx.outputs[0], mu.inputs[0]); L.new(mu.outputs[0], e.inputs['Strength']); L.new(e.outputs[0], o.inputs['Surface']); e.inputs['Color'].default_value = (*col, 1)
    t = None
    if img is not None: t = N.new('ShaderNodeTexImage'); t.image = img; t.extension = 'EXTEND'; L.new(t.outputs['Color'], e.inputs['Color'])
    m.cycles.emission_sampling = 'NONE'; return m, mu.inputs[1], t
class Windows:
    def __init__(s):
        s.w = []; sc = bpy.context.scene; P = rounded(W0, H0, .020); n = len(P)
        rim = bpy.data.materials.new('窗边'); rim.use_nodes = True; p = rim.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (.86, .90, .97, 1); p.inputs['Roughness'].default_value = .16; p.inputs['Coat Weight'].default_value = .6; p.inputs['Emission Color'].default_value = (.75, .87, 1, 1); p.inputs['Emission Strength'].default_value = .55; rim.cycles.emission_sampling = 'NONE'
        for i in range(12):
            im = bpy.data.images.new(f'窗{i}', 8, 8); m, k, t = emis(f'窗{i}', im); me = bpy.data.meshes.new(f'窗{i}'); me.from_pydata([(x, -.0035, y) for x, y in P], [], [tuple(range(n))]); uv = me.uv_layers.new(); [setattr(uv.data[j], 'uv', (P[j][0] / W0 + .5, P[j][1] / H0 + .5)) for j in range(n)]; me.materials.append(m); o = bpy.data.objects.new(f'窗{i}', me); sc.collection.objects.link(o)
            Q = rounded(W0 + .014, H0 + .014, .026); V = [(x, y0, y) for y0 in (-.003, .005) for x, y in Q]; F = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(j, (j + 1) % n, n + (j + 1) % n, n + j)[::-1] for j in range(n)]; mr = bpy.data.meshes.new('窗边'); mr.from_pydata(V, [], F); mr.materials.append(rim); r = bpy.data.objects.new(f'窗边{i}', mr); r.parent = o; sc.collection.objects.link(r); s.w.append((o, r, k, t)); s.last = [None] * 12
        s.lamps = []
        for loc, col, sz in (((-1.0, -.55, 1.45), (.55, .72, 1), .8), ((1.15, -.55, 1.45), (1, .62, .80), .8), ((.10, -.75, 1.75), (.80, .92, 1), .9)):
            l = bpy.data.lights.new('窗灯', 'AREA'); l.size = sz; l.color = col; l.energy = 0; o = bpy.data.objects.new('窗灯', l); o.location = loc; o.rotation_euler = (Vector((.15, -.1, .85)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; o.visible_glossy = False; sc.collection.objects.link(o); s.lamps.append(l)
        # 冲出来时飞散的像素块
        s.px = [bpy.data.objects.new('像素块' + str(j), bpy.data.meshes.new('像素块')) for j in range(3)]; cols = ((.012, .075, .75), (.10, .32, 1), (.02, .62, .16)); s.pm = []
        for o, c in zip(s.px, cols): m = 塑料(c); s.pm.append(m); sc.collection.objects.link(o)
        rs = np.random.RandomState(98); n = 210; s.p0 = np.c_[rs.uniform(-.17, .17, n), np.full(n, .19), 1.03 + rs.uniform(-.13, .13, n)]; s.v0 = np.c_[rs.normal(0, .42, n), -rs.uniform(.25, 1.35, n), rs.uniform(-.05, .75, n)]; s.sz = rs.choice([.006, .009, .013, .018], n, p=[.35, .35, .2, .1]); r = np.hypot(s.p0[:, 0], s.p0[:, 2] - 1.03) + 1e-6; s.v0[:, [0, 2]] += (s.p0[:, [0, 2]] - (0, 1.03)) / r[:, None] * np.clip(.20 - r, 0, 1)[:, None] * 6; s.p0[:, [0, 2]] = (0, 1.03) + (s.p0[:, [0, 2]] - (0, 1.03)) * np.maximum(1, .125 / r)[:, None]; s.sp = rs.uniform(-7, 7, (n, 3)); s.ci = rs.choice(3, n, p=[.62, .28, .10])
    def place(s, i, b):
        """→ 位置，朝镜头的程度"""
        t = b - ON[i]
        if i in LOW: P = Vector(LOW[i]); P.z += .012 * sin(b * .9 + i * 2)
        else:
            u = max(0, b - ON[2]); rot = 1.4 * u + 170 * ss(qa + 4, qe, b) + 5 * sum(hit(b, qh + j, 5) - 0 for j in range(8) if b >= qh + j) * 0; f = rad(BASE[i] + rot); P = Vector((.10 + .90 * sin(f), -.10 + .24 * cos(f), 1.52 + .09 * sin(2 * f + i * 1.7) + .012 * sin(b * .8 + i)))
        k = 1 - (1 - cl(t / 1.1)) ** 3; src = HAND + Vector((.10 * (-1) ** i, 0, .05)); P = src.lerp(P, k); P.z += .10 * sin(pi * k) * (1 - k); return P
    def update(s, b, camloc):
        k_ = max(0, min(LASTK, int(floor((B._r(b * 60 / B.BPM * B.FPS) - B.ev_frame('s7.开工') + 2) / 2)))); lit = 0; cam = Vector(camloc)
        for i, (o, r, stg, tex) in enumerate(s.w):
            off = E['s8.拉开'] + 1 + i * .5; sc = back((b - ON[i]) / .7) if b >= ON[i] else 0; sc *= 1 - ss(off, off + .8, b) ** 1.5; vis = sc > .02; o.hide_render = r.hide_render = not vis
            if not vis: continue
            lit += sc; f = f'{OUT}/窗口/w{i:02d}/{k_:04d}.png'
            if s.last[i] != f and os.path.exists(f):
                old = tex.image; tex.image = bpy.data.images.load(f); bpy.data.images.remove(old); s.last[i] = f
            P = s.place(i, b); d = (cam - P); d.z *= .55; d.normalize(); y = -d; x = y.cross(Vector((0, 0, 1))).normalized(); z = x.cross(y); pop = 1 + .035 * hit(b, floor(b), 6) * (b >= qa)
            if b > E['s8.拉开'] + 1: P = P.lerp(Vector((P.x, P.y + .1, P.z + .5)), ss(off, off + .8, b))
            M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = P; o.matrix_world = M @ Matrix.Scale(sc * pop, 4); stg.default_value = 1.35 * (1 + .9 * hit(b, ON[i], 3.2)) * (1 + .22 * hit(b, floor(b), 4) * (b >= qa)) * (1 + .5 * hit(b, qh, 1.5))
        e = lit / 12
        for j, l in enumerate(s.lamps): l.energy = (9 if j < 2 else 6) * e * (1 + .35 * hit(b, floor(b), 3) * (b >= qa)) * (1 + .6 * hit(b, qh, 1.2))
        s.burst((b - E['s7.出屏']) * 60 / B.BPM); return lit
    def burst(s, t):
        if t < 0 or t > 2.0: [setattr(o, 'hide_render', True) for o in s.px]; return
        g = 2.6; P = s.p0 + s.v0 * (1 - np.exp(-t * 1.1)) / 1.1 * 1.0; P[:, 2] -= .5 * g * t * t; fl = .742 + s.sz / 2; on = (P[:, 1] > -.36) & (np.abs(P[:, 0]) < .9); P[:, 2] = np.where(on, np.maximum(P[:, 2], fl), P[:, 2]); sz = s.sz * (1 - ss(1.1, 2.0, t)) * ss(0, .04, t + .02); c = np.array([(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]); F0 = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        for j, o in enumerate(s.px):
            V, F = [], []
            for i in np.nonzero(s.ci == j)[0]:
                a = s.sp[i] * min(t, .9); R = np.array(Matrix.Rotation(a[2], 3, 'Z') @ Matrix.Rotation(a[0], 3, 'X')); F += (F0 + len(V)).tolist(); V += ((c * sz[i]) @ R.T + P[i]).tolist()
            me = bpy.data.meshes.new('像素块'); me.from_pydata(V, [], F); me.materials.append(s.pm[j]); old = o.data; o.data = me; bpy.data.meshes.remove(old); o.hide_render = False
