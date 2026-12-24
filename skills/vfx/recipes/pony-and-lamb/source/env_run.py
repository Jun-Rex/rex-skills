"""路世界 0-395 帧的布景、灯光、镜头和飘的东西。setup() 搭景，fx(contacts, lamp) 加粒子。"""
import sys; sys.dont_write_bytecode = True
import bpy, os, numpy as np
from scipy.ndimage import gaussian_filter1d as blur
from mathutils import Matrix, Vector
import lib, rig, shots, dir_c as C, dir_c_set as S
lin, ss, inst, away = C.lin, C.ss, S.inst, S.away
F = np.arange(-1, 397); N = len(F); SE = ['春', '雨', '麦', '秋', '雪']; LENS = 46.
def se(x):                                                                          # 雪稍微提早来，结尾才有完整的雪夜
    x = np.asarray(x, float); d = shots.season(x + .45 * ss(43, 46, x)); return np.stack([np.broadcast_to(d[k], np.shape(x)) for k in SE], -1)
def mixc(w, cols): return w @ np.array([lin(c) for c in cols])

# ---------- 镜头 ----------
RX = np.array([float(shots.run_x(f)) for f in F])
_pad = np.r_[np.full(30, RX[0]), RX, RX[-1] + (RX[-1] - RX[-2]) * np.arange(1, 31)]
SX = blur(_pad, 6)[30:-30]
def cam_path():
    s = ss(56, 96, F); near = ss(286, 304, F) * (1 - ss(322, 344, F)); tail = ss(336, 396, F)
    side = np.stack([SX + .50 - .20 * near - .12 * tail, -6.45 + .85 * near + .95 * tail, 1.0 - .06 * near + 0 * F], -1)
    front = np.stack([1.12 - .10 * ss(0, 56, F), -3.72 + .14 * ss(0, 56, F), .92 + 0 * F], -1); P = front + (side - front) * s[:, None]
    A0 = np.stack([-1.02 + 0 * F, 0 * F, .84 + 0 * F], -1); A1 = np.stack([SX + .50 - .20 * near - .12 * tail, 0 * F, .92 - .06 * near], -1); q = ss(52, 84, F); return P, A0 + (A1 - A0) * q[:, None]
CP, CA = cam_path(); CX = CA[:, 0]
SW = blur(se(CX + .9), 5, axis=0, mode='nearest'); SW /= SW.sum(1, keepdims=True)
def key(idb, path, v, i=-1): lib.fcurve(idb, path, i, F, v)
def keyc(nt, sock, cols):
    p = f'nodes["{sock.node.name}"].inputs[{list(sock.node.inputs).index(sock)}].default_value'; c = mixc(SW, cols)
    for i in range(3): lib.fcurve(nt, p, i, F, c[:, i])
def keyv(nt, sock, vals): lib.fcurve(nt, f'nodes["{sock.node.name}"].inputs[{list(sock.node.inputs).index(sock)}].default_value', -1, F, SW @ np.array(vals, float))

def tint(name, tops, bots, self_=0., flat=False, fac=None):
    """顶色底色随季节变的材质。顶点颜色只存 0..1 的渐变。flat 是自己发亮，fac 是随季节的透明度。"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'Col'; x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.name = '调'
    nt.links.new(a.outputs['Fac'], x.inputs[0]); ca, cb = [q for q in x.inputs if q.type == 'RGBA']; ca.default_value = cb.default_value = (1, 1, 1, 1); keyc(nt, ca, tops); keyc(nt, cb, bots); out = [q for q in x.outputs if q.type == 'RGBA'][0]; b = nt.nodes['Principled BSDF']
    if flat:
        e = nt.nodes.new('ShaderNodeEmission'); nt.links.new(out, e.inputs[0]); o = nt.nodes['Material Output']; s = e.outputs[0]; nt.nodes.remove(b)
        if fac is not None: t = nt.nodes.new('ShaderNodeBsdfTransparent'); k = nt.nodes.new('ShaderNodeMixShader'); keyv(nt, k.inputs[0], fac); nt.links.new(t.outputs[0], k.inputs[1]); nt.links.new(s, k.inputs[2]); s = k.outputs[0]
        nt.links.new(s, o.inputs[0])
    else: nt.links.new(out, b.inputs['Base Color']); nt.links.new(out, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = self_; b.inputs['Roughness'].default_value = .6
    m.cycles.emission_sampling = 'NONE'; S._mat[name] = m; return m

# ---------- 小件 ----------
class Bag:
    """一堆小件并成一个网格。"""
    def __init__(s): s.V, s.F, s.C, s.n = [], [], [], 0
    def add(s, v, f, c):
        v = np.asarray(v, float).reshape(-1, 3); s.V.append(v); s.F += [tuple(int(j) + s.n for j in q) for q in f]; s.C.append(np.broadcast_to(c, (len(v), 3)) + 0.); s.n += len(v)
    def make(s, name, mat='漆景'): return C.mesh(name, np.concatenate(s.V), s.F, S.mt(mat, vcol=True, rough=.6, coat=.03), np.concatenate(s.C))
BALL = C.ball((0, 0, 0), (1, 1, 1), 8, 6)
def blade(B, g, x, y, h, c0, c1, lean=.0, r=.016):
    t = np.linspace(0, 1, 5); a = g.uniform(0, 6.3); b = g.uniform(.1, .4) * h; P = np.c_[x + b * np.cos(a) * t ** 2 + lean * h * t ** 2, y + b * np.sin(a) * t ** 2 * .6, h * t * (1 - .12 * t)]; v, f = C.tube(P, r * (1.02 - t) ** .6, 5)
    B.add(v, f, lin(c0) + (lin(c1) - lin(c0)) * np.repeat(t, len(np.reshape(v, (-1, 3))) // 5)[:, None] if len(np.reshape(v, (-1, 3))) % 5 == 0 else lin(c1))
def flower(B, g, x, y, h, col, r=.05, lean=0.):
    blade(B, g, x, y, h, '#3f8f5c', '#7cc46c', lean, .010); p = B.V[-1][-5:].mean(0); a0 = g.uniform(0, 6); R = rig.rpy(g.uniform(.2, .9), g.uniform(-2.2, -.9), 0)
    for i in range(5): a = a0 + i * 1.2566; B.add((BALL[0] * [r * .62, r * .55, r * .22] @ rig.Rz(a).T + [r * .72 * np.cos(a), r * .72 * np.sin(a), 0]) @ rig.Ry(1.0).T @ rig.Rz(-1.5 + g.uniform(-.05, .05)).T + p, BALL[1], lin(col))
    B.add(BALL[0] * r * .36 + p + [0, -.012, .012], BALL[1], lin('#ffc94a'))
def patch(seed, kind, hi=1.):
    """一米宽的一片花草。"""
    g = np.random.default_rng(seed); B = Bag(); P = dict(春=('#4fa86a', '#b4e48a', 30, .20), 雨=('#1f5560', '#5fa8a0', 34, .30), 秋=('#7a3044', '#e8a050', 26, .20), 雪=('#6a62a4', '#c4c2ee', 7, .22))[kind]
    for _ in range(P[2]): blade(B, g, g.uniform(-.55, .55), g.uniform(-.24, .24), P[3] * hi * g.uniform(.6, 1.3), P[0], P[1], .35 if kind == '雨' else .08)
    if kind == '春':
        for _ in range(7): flower(B, g, g.uniform(-.5, .5), g.uniform(-.24, .2), g.uniform(.16, .34) * hi, ['#ffffff', '#ff9ec0', '#ffd0dc', '#fff0a0', '#ff7fa4'][g.integers(5)], g.uniform(.042, .062))
    if kind == '雨':
        for _ in range(3): flower(B, g, g.uniform(-.5, .5), g.uniform(-.2, .2), g.uniform(.2, .32) * hi, ['#8fb4ff', '#b8a0f0'][g.integers(2)], .042, .3)
    if kind in '秋雪':
        for _ in range(5 if kind == '秋' else 3): q = g.uniform(-.5, .5), g.uniform(-.2, .2); h = g.uniform(.12, .3) * hi; blade(B, g, *q, h, '#8a3a2a', '#c8602a', 0, .008); B.add(BALL[0] * g.uniform(.026, .042) + B.V[-1][-5:].mean(0), BALL[1], lin((['#e8402a', '#ff8a30'] if kind == '秋' else ['#d02a48', '#e8506a'])[g.integers(2)]))
        for _ in range(9 * (kind == '秋')): B.add(BALL[0] * [.055, .035, .010] @ rig.rpy(g.uniform(-.4, .4), g.uniform(0, 6), g.uniform(-.4, .4)).T + [g.uniform(-.5, .5), g.uniform(-.25, .25), .02], BALL[1], lin(['#ff7a2a', '#e8482a', '#ffc040'][g.integers(3)]))
    return away(B.make('草' + kind))
def lead(x, y): return (.16 - .08 * ss(38, 42, x)) * np.maximum(y, 0) * (np.asarray(x) > 20)      # 远处先换季
def tag(x, y, g): return SE[g.choice(5, p=(lambda w: w / w.sum())(se(x)))]

def setup():
    sc = bpy.context.scene; S.SELF[0] = .20; g = np.random.default_rng(12); sc.view_settings.view_transform = 'Khronos PBR Neutral'
    # 相机
    cam = S.camera(CP[0], CA[0], LENS); M = np.tile(np.eye(4), (N, 1, 1))
    for i in range(N): M[i, :3, :3] = np.array((Vector(CA[i]) - Vector(CP[i])).to_track_quat('-Z', 'Y').to_matrix()); M[i, :3, 3] = CP[i]
    lib.bake_object(cam, F, M)
    # 天、日月，跟着镜头转
    hub = bpy.data.objects.new('天架', None); sc.collection.objects.link(hub); d = CA - CP; yaw = np.arctan2(-d[:, 0], d[:, 1])
    key(hub, 'location', CP[:, 0], 0); key(hub, 'location', CP[:, 1], 1); key(hub, 'rotation_euler', yaw * .92, 2)
    st = [0, .18, .33, .52, .75, 1]; SKY = dict(春=['#fff3cc', '#ffdccf', '#ffc6d0', '#d8e8d4', '#9edccb', '#62bdc2'], 雨=['#b8d2d2', '#8db2bc', '#648ea8', '#446c92', '#2c4c78', '#1b3158'], 麦=['#ffd2a0', '#ffc09a', '#f0949c', '#a878c4', '#5c58ae', '#33347e'],
        秋=['#fff0b8', '#ffd890', '#ffb074', '#ec7a68', '#a84c72', '#5c2f62'], 雪=['#a29ce0', '#8c88d6', '#6769c0', '#4146a0', '#22266e', '#15174a'])
    m = bpy.data.materials.new('天色'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'Col'; r = nt.nodes.new('ShaderNodeValToRGB'); r.name = '带'; e = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(a.outputs['Fac'], r.inputs[0]); nt.links.new(r.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], o.inputs[0]); m.cycles.emission_sampling = 'NONE'
    while len(r.color_ramp.elements) < 6: r.color_ramp.elements.new(.5)
    for i, p in enumerate(st): r.color_ramp.elements[i].position = p
    for i in range(6):
        c = mixc(SW, [SKY[k][i] for k in SE])
        for j in range(3): lib.fcurve(nt, f'nodes["带"].color_ramp.elements[{i}].color', j, F, c[:, j])
    t = np.linspace(0, 1, 40); V = np.stack([np.stack([np.full(40, x), np.full(40, 66.), -5 + 23 * t], -1) for x in (-90, 90)], 1); q = S.quiet(C.mesh('天', V, C.grid_faces(40, 2), m, np.repeat(np.repeat(t[:, None, None], 2, 1), 3, 2))); q.parent = hub
    sx, sz = SW @ [5.5, 6., 5.2, 5.5, 5.4], SW @ [4.6, 8., 6.6, 4.8, 6.4]
    def sky_disc(name, r0, y, m):
        o = S.disc(0, 0, r0, y, np.zeros(3), np.ones(3), name); o.data.materials.clear(); o.data.materials.append(m); o.parent = hub; key(o, 'location', sx, 0); key(o, 'location', sz, 2); return o
    sky_disc('晕2', 14.6, 65, tint('晕2', ['#fff6dc', '#b8d4dc', '#ffe6bc', '#ffe0a0', '#d9d0ff'], ['#fff6dc', '#b8d4dc', '#ffe6bc', '#ffe0a0', '#d9d0ff'], flat=True, fac=[.28, .06, .20, .22, .10]))
    sky_disc('晕1', 11.6, 64, tint('晕1', ['#fff6dc', '#b8d4dc', '#ffe6bc', '#ffe0a0', '#d9d0ff'], ['#fff6dc', '#b8d4dc', '#ffe6bc', '#ffe0a0', '#d9d0ff'], flat=True, fac=[.36, .08, .30, .32, .17]))
    sky_disc('日', 8.8, 63, tint('日', ['#fffbe8', '#c4d8dc', '#fff6cf', '#fff0b4', '#fff8e0'], ['#ffd9b8', '#a8c4cc', '#ffd894', '#ff9c50', '#ffdcaa'], flat=True, fac=[1, .16, 1, 1, 1]))
    B = Bag(); th = np.linspace(0, 6.283, 8, endpoint=False)
    for i in range(110):
        x, z, k = g.uniform(-30, 30), g.uniform(3, 17), g.uniform(.05, .14)
        if np.hypot(x - 5.4, z - 6.4) > 9.5: B.add(np.c_[x + k * np.cos(th), 0 * th + 62, z + k * np.sin(th)], [tuple(range(8))], np.ones(3))
    o = S.quiet(B.make('星')); o.data.materials.clear(); o.data.materials.append(tint('星', ['#fff2d0'] * 5, ['#fff2d0'] * 5, flat=True, fac=[0, 0, 0, 0, 1])); o.parent = hub
    # 云、远山，颜色跟着季节慢慢换
    tint('云色', ['#fff6ee', '#8ca6b8', '#fff0d8', '#ffe2b0', '#d5d3f6'], ['#ffc0cc', '#46617e', '#ff9f86', '#ff8a5a', '#6a6fc4'], .22); gr = lambda P, c: np.repeat(ss(.9, -.5, P[:, 2])[:, None], 3, 1)
    cl = [away(S.lump('云', [((x, y, z), (r * 1.25, r * .6, r)) for x, y, z, r in q], (1, 1, 1), .10, .10, gr, '云色')) for q in ([(-2.2, 0, 0, .55), (-1.2, 0, .35, .8), (0, 0, .55, 1.0), (1.2, 0, .25, .75), (2.2, 0, 0, .5)], [(-1.4, 0, 0, .5), (-.4, 0, .4, .75), (.7, 0, .2, .6), (1.5, 0, 0, .38)])]
    for i, x in enumerate(np.arange(-70, 100, 8.5)):
        o = inst(cl[i % 2], (x, 44 + i % 3 * 2, 0), g.uniform(1.4, 2.4)); o.location[2] = [10.5, 5.4, 13.6, 7.6][i % 4]; key(o, 'location', x + F * .012 + g.uniform(-2, 2), 0)
    for i in range(7):                                                              # 暴雨时压下来的厚云
        o = inst(cl[i % 2], (0, 40, 0), (4.2, 2, 2.6)); key(o, 'location', CX + (i - 3) * 6.2 + 1.2 * np.sin(i * 2.) - F * .01, 0); key(o, 'location', 24 - 11.5 * ss(0, .8, SW[:, 1]) + 1.1 * np.sin(i * 1.7), 2)
    tint('山远', ['#a8dcc4', '#6a90a4', '#c78cc8', '#d8809c', '#8f93dc'], ['#ffe4d4', '#96b4bc', '#ffc0a4', '#ffd08c', '#c0b4ea'], .3); tint('山中', ['#86cda6', '#456f88', '#8f6cc0', '#a8547c', '#6a72cc'], ['#dcf0cc', '#7ba0ac', '#e8a0b0', '#ffa868', '#a3a2e4'], .26); tint('山近', ['#68ba84', '#2f5a72', '#5b4ba0', '#7a3a68', '#4b56b0'], ['#c0e8a8', '#5c8a98', '#b478b8', '#d07080', '#868edc'], .22)
    T, U = np.zeros(3), np.ones(3)
    S.hill(36, lambda x: 3.6 + 1.7 * np.sin(x * .16 + 1.0) + .7 * np.sin(x * .37), T, U, -75, 105, 520, r=.7, fade=5, mat='山远'); S.hill(28, lambda x: 2.5 + 1.3 * np.sin(x * .21 + 3.4) + .5 * np.sin(x * .5 + 1), T, U, -60, 95, 520, r=.6, fade=4, mat='山中'); S.hill(21, lambda x: 1.7 + .9 * np.sin(x * .27 + .6) + .3 * np.sin(x * .7), T, U, -50, 85, 520, r=.5, fade=3, mat='山近')
    # 地和路
    x = np.arange(-32, 68, .16); yy = np.r_[-5, -3.2, -2.2, -1.5, -1.2, -1.02, -.9, -.8, np.linspace(-.68, .68, 6), .8, .9, 1.02, 1.2, 1.5, 2.2, 3.2, 4.6, 6.5, 9, 12, 16, 20]; X, Y = np.meshgrid(x, yy); e = ss(.72, 1.15, np.abs(Y + .05 * np.sin(X * 1.7) * ss(.5, .8, abs(Y))))
    w = se(X + lead(X, Y - 1) + .5 * np.sin(Y * 1.9) + .3 * np.sin(X * 3 + Y * 5)); sn = w[..., 4]; Z = e * (.05 * (1 + .5 * np.sin(X * 2.3 + Y)) + sn * (.07 + .05 * np.sin(X * 1.3 + Y))) + .62 * ss(1.5, 13, Y)
    road = mixc(w, ['#ecc99c', '#66808f', '#ffdcae', '#f4c290', '#ccd1f6']); side = mixc(w, ['#74be70', '#2f6a6a', '#e8a83a', '#a8483c', '#d6dafc']); deep = mixc(w, ['#a0d488', '#467f80', '#ffc850', '#c8605a', '#b4baf0'])
    c = road + (side - road) * ss(.3, .7, e)[..., None]; c = c + (deep - c) * ss(3, 12, Y)[..., None]; c = c * (1 + .05 * np.sin(X * 1.1 + Y * 2.1) * np.sin(X * .37))[..., None]
    C.mesh('地', np.stack([X, Y, Z], -1), C.grid_faces(len(yy), len(x)), S.mt('漆地', self_=.12, vcol=True, rough=.62), c)
    gz = lambda x, y: .06 * (abs(y) > .9) + .62 * float(ss(1.5, 13, y))
    for i in range(130): x0 = g.uniform(-5, 47); r = g.uniform(.012, .038); inst(S.PEB(), (x0, g.uniform(-.8, .8), r * .2), (r * 1.3, r, r * .7), g.uniform(0, 3))
    # 树
    TR = {'春': [('#ffc2d4', '#ee86a8'), ('#ffdce4', '#f59ab4'), ('#a4dc90', '#56ac78')], '雨': [('#3f8488', '#1c4a5c'), ('#56999a', '#265a6c')], '麦': [('#6a5cb4', '#41398a'), ('#8a78cc', '#5a4ca0')], '秋': [('#ff7a34', '#b8324a'), ('#ffc648', '#e0702c'), ('#d83a44', '#7a2450')], '雪': [('#3f4a9c', '#2c2f78'), ('#4854a8', '#30357f')]}
    TK = {'春': '#8a5a50', '雨': '#24344a', '麦': '#5a3550', '秋': '#6a3030', '雪': '#3a2c5c'}
    ts = {k: [away(S.tree(3 * i + j + 1, a, b, '#e4e6ff' if k == '雪' else None, TK[k])) for j, (a, b) in enumerate(v)] for i, (k, v) in enumerate(TR.items())}
    def tree_at(x, y, s):
        k = tag(x + lead(x, y), y, g); d = np.array([-.52, .854]); q = np.array([x - 1.1, y + 3.7])
        if (k == '麦' and y < 9) or (x < 1.5 and -1.2 - .05 * y < q[0] * d[1] - q[1] * d[0] < 1.6 + .24 * (y + 3.7)): return
        o = inst(ts[k][g.integers(len(ts[k]))], (x, y, gz(x, y) - .08), s, g.uniform(-.7, .7) + 3.14 * g.integers(2) * (k != '雪')); sw = .05 if k == '雨' else .012; ph = g.uniform(0, 6); key(o, 'rotation_euler', sw * (1.1 if k == '雨' else 0) + sw * np.sin(F * (.32 if k == '雨' else .09) + ph), 1)
    for x in np.arange(-26, 66, 4.3): tree_at(x + g.uniform(-1.1, 1.1), g.uniform(3.8, 6.0), g.uniform(.72, 1.18))
    for x in np.arange(-34, 70, 2.7): tree_at(x + g.uniform(-1.1, 1.1), g.uniform(9.5, 16), g.uniform(.85, 1.6))
    # 灌木、雪堆
    bu = {k: away(S.lump('丛', [((0, 0, .1), (.5, .36, .34)), ((.4, .05, .05), (.32, .28, .24)), ((-.4, -.02, .04), (.34, .28, .26)), ((.1, -.1, .28), (.28, .24, .2))], a, .055, .05, lambda P, c, a=a, b=b: lin(b) + (lin(a) - lin(b)) * ss(-.05, .42, P[:, 2])[:, None])) for k, a, b in (('春', '#ffb4cc', '#5cb47a'), ('雨', '#4a9490', '#1c4c5c'), ('秋', '#ffa848', '#a8304c'), ('雪', '#eef0ff', '#b4baee'))}
    for y, st_, s0, s1 in ((2.4, 1.5, .5, .85), (6.8, 1.6, .9, 1.4), (-1.75, 1.7, .26, .42)):
        for x in np.arange(-20 if y > 0 else 5, 64, st_):
            x = x + g.uniform(-.5, .5); k = tag(x + lead(x, y), y, g)
            if k != '麦': q = g.uniform(s0, s1) * (1.25 if k == '雪' else 1); inst(bu[k], (x, y + g.uniform(-.3, .3), gz(x, y) - .06 * (y > 0) - (.12 if y < 0 else 0)), (q * (1.4 if k == '雪' else 1), q, q), g.uniform(-.5, .5))
    # 花草带
    pa = {k: [patch(40 + 5 * i + j, k) for j in range(3)] for i, k in enumerate(('春', '雨', '秋', '雪'))}; ws = [S.wheat(i, b, h) for i, (b, h) in enumerate(((.45, .80), (.75, .84), (1.0, .78), (.6, .90)))]; cs = [S.clump(ws[j:j + 2], 20 + j + 7 * k) for j in (0, 1, 2) for k in (0, 1)]
    ww = (F > 150) & (F < 320); Fw = F[ww]
    def wave(o, x, y, base, amp=.085): lib.fcurve(o, 'rotation_euler', 1, Fw, base + amp * np.sin(x * 1.1 + y * .8 - Fw * .19) + .02 * np.sin(Fw * .43 + x * 5))
    for y, st_, s in ((1.12, .62, .8), (1.5, .8, 1.), (2.1, .9, 1.15), (2.9, 1., 1.3), (4.0, 1.2, 1.5), (5.6, 1.6, 1.8), (-1.15, .8, .62), (-1.75, .75, .85), (-2.45, .8, 1.0)):
        for x in np.arange(-22 if y > 0 else -8, 53, st_):
            x = x + g.uniform(-.2, .2); k = tag(x, y, g)
            if (k == '雪' and g.random() < .5) or (-2 < y < 0 and abs(x - shots.PUDDLE_X) < 1.0): continue
            if k in pa: inst(pa[k][g.integers(3)], (x, y + g.uniform(-.1, .1), gz(x, y) - .03 - (.10 if y < -2 else .04 if y < -1.3 else 0)), s * g.uniform(.85, 1.15), g.uniform(-.25, .25) + 3.14 * g.integers(2) * (k != '雨'))
    for y in np.r_[np.arange(1.25, 3.2, .28), np.arange(3.4, 9.6, .55)]:
        for x in np.arange(24.6, 38.6, .90) + g.uniform(0, .5):
            if g.random() < se(x)[2] * 1.15: k = np.sin(x * 1.1 + y * .8); o = inst(cs[int(np.clip(1 + 1.2 * k + g.uniform(-.5, .5), 0, 2.99)) * 2 + g.integers(2)], (x, y + g.uniform(-.05, .05), gz(x, y) - .03), (1, 1, 1 + g.uniform(-.06, .06)), g.uniform(-.06, .06)); wave(o, x, y, .03)
    for y, dz, s, st_ in ((-1.35, -.34, .72, .16), (-1.95, -.42, .92, .2), (-2.7, -.34, 1.0, .33)):
        for x in np.arange(25, 38, st_):
            if g.random() < se(x)[2]: o = inst(ws[g.integers(4)], (x + g.uniform(-.06, .06), y + g.uniform(-.12, .12), dz + .08 * np.sin(x * 1.9 + y)), s * g.uniform(.85, 1.1), g.uniform(-.6, .6)); wave(o, x, y, -.08, .12)
    # 贴着镜头一晃而过
    big = {'春': [patch(80, '春', 1.5), patch(81, '春', 1.7)], '雨': [patch(82, '雨', 1.7)], '秋': [patch(83, '秋', 1.7)], '雪': [bu['雪']], '麦': [cs[2], cs[4]]}
    for x in np.r_[np.arange(7, 42, 2.3), np.arange(43, 54, 1.7)]:
        k = tag(x, -4, g); q = big[k][g.integers(len(big[k]))]; inst(q, (x + g.uniform(-.6, .6), -3.9, {'麦': -.52, '雪': .02}.get(k, -.12)), g.uniform(.8, 1.1) * (.55 if k == '雪' else 1), g.uniform(-.3, .3))
    # 秋天路边的落叶堆，摔倒的地方厚一点
    lf = leaves()
    for i in range(240): x = g.uniform(35.5, 48.5) if i > 90 else g.normal(44.5, .8); y = g.uniform(-1.5, 1.6); inst(lf[i % 4], (x, y, .012 + .05 * (abs(y) > .9)), g.uniform(.8, 1.4), g.uniform(0, 6), g.uniform(-.25, .25), g.uniform(-.25, .25))
    # 春天路上的花瓣
    pt = petals()
    for i in range(110): x = g.uniform(-9, 14.5); y = g.uniform(-1.1, 1.1); inst(pt[i % 3], (x, y, .012 + .05 * (abs(y) > .9)), g.uniform(.7, 1.2), g.uniform(0, 6))
    # 水坑和雨点砸的圈
    wm = lib.soft('水', '#24476a', .06, coat=.8); wb = wm.node_tree.nodes['Principled BSDF']; wb.inputs['Emission Color'].default_value = (*lin('#6fa4c4'), 1); wb.inputs['Emission Strength'].default_value = .22; wm.cycles.emission_sampling = 'NONE'
    rm = lib.soft('水圈', '#d4ecf8', .3, emit=.25); rv = C.tube(np.c_[np.cos(np.linspace(0, 6.283, 29)), np.sin(np.linspace(0, 6.283, 29)), np.zeros(29)], .035, 5, [0, 0, 1]); ro = away(C.mesh('圈', rv[0], rv[1], rm))
    pu = [(shots.PUDDLE_X, -.05, .56, .50)] + [(14.6, .35, .28, .2), (18.8, -.42, .34, .2), (20.6, .38, .42, .22), (22.6, -.36, .30, .2), (24.3, .3, .3, .18)]; th = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    for px, py, a, b in pu:
        k = 1 + .08 * np.sin(th * 3 + px) + .05 * np.sin(th * 5); V = np.stack([np.stack([px + a * k * q * np.cos(th), py + b * k * q * np.sin(th), np.full(48, z)], -1) for q, z in ((1.03, .000), (1., .007), (.93, .009), (1e-3, .009))]); C.mesh('水坑', V, [f[::-1] for f in C.grid_faces(4, 48, True)], wm)
    for i in range(46):
        k = i % len(pu) if i < 30 else -1; px, py, a, b = pu[k] if k >= 0 else (g.uniform(14, 26), g.uniform(-.7, .7), 0, 0); u = g.uniform(0, 6.28); q = g.uniform(0, .6); o = inst(ro, (px + a * q * np.cos(u), py + b * q * np.sin(u), .012), 1.); T0 = g.integers(9, 15); ph = ((F + g.integers(0, 15)) % T0) / T0; s = .02 + .13 * ph
        s = np.where(ph > .8, 1e-4, s); [key(o, 'scale', s, j) for j in (0, 1)]; key(o, 'scale', np.minimum(s, .05) * .5, 2)
    # 雪地里两三间亮窗的小屋
    a = away(S.lump('屋', [((0, 0, .45), (.62, .5, .5)), ((0, 0, .15), (.66, .52, .4))], '#4a4490', .05, .05)); b = away(S.lump('屋顶', [((0, 0, .98), (.86, .66, .34)), ((.42, 0, 1.24), (.13, .13, .22))], '#eceeff', .05, .05)); d = S.disc(0, .42, .17, 0, '#ffc25a', '#ff9a3c', '窗'); away(d)
    for x, y, s in ((50.8, 8.2, 1.15), (52.9, 9.0, 1.3), (57.5, 9.5, 1.2)):
        z = gz(x, y) - .05
        for o, dx, dy in ((a, 0, 0), (b, 0, 0), (d, -.05, -.62)): S.quiet(inst(o, (x + dx * s, y + dy * s, z), s), True) if o is d else inst(o, (x, y, z), s)
    # 光
    k = S.light('SUN', 2, (1, 1, 1), (.62, .60, -.80), size=.35); r = S.light('SUN', 3, (1, 1, 1), (-.25, -.9, -.42), size=.12)
    for o, e, cc in ((k, [2.05, 1.6, 2.1, 2.0, 1.0], ['#fff4e4', '#cfe4ff', '#fff2e2', '#ffeacc', '#c4ccff']), (r, [1.9, 1.7, 3.6, 3.0, 2.0], ['#ffe0c8', '#a8d0ff', '#ffd9a0', '#ffb464', '#fff0d0'])):
        L = o.data; key(L, 'energy', SW @ np.array(e)); c = mixc(SW, cc); [key(L, 'color', c[:, j], j) for j in range(3)]
    S.world('#a99be8', .6); nt = sc.world.node_tree; b = nt.nodes['Background']; keyc(nt, b.inputs[0], ['#d4ead8', '#7ea2c0', '#a99be8', '#c89ab4', '#5a68c8']); keyv(nt, b.inputs[1], [.62, .55, .62, .56, .40]); return cam

def _bits(kind, cols, r, mat_kw={}):
    v = BALL[0] * r; return [away(C.mesh(kind, v, BALL[1], S._mat.setdefault(kind + c, None) or S._mat.__setitem__(kind + c, lib.soft(kind + c, c, .5, **mat_kw)) or S._mat[kind + c])) for c in cols]
_c = {}
def _fresh(k, fn):
    try: _c[k][0].name
    except (KeyError, ReferenceError): _c[k] = fn()
    return _c[k]
def leaves(): return _fresh('叶', lambda: _bits('叶', ['#ff7a2a', '#e8402a', '#ffc040', '#c8502a'], [.062, .036, .008]))
def petals(): return _fresh('瓣', lambda: _bits('瓣', ['#ffb0c8', '#ffd8e4', '#ff8fb0'], [.034, .024, .006]))

def pose(o, P, s, E=None, on=None):
    """一颗粒子的位置、大小、转角烘成关键帧，只在看得见的那段打点。"""
    s = np.array(s, float); j = np.nonzero((np.linalg.norm(np.diff(P, axis=0), axis=1) > .7) & (np.maximum(s[1:], s[:-1]) > 1e-3))[0]; s[j] = 0; s[j + 1] = 0      # 换位置的前后两帧藏起来，动态模糊才不会拉出长道子
    v = np.nonzero(s > 1e-3)[0]
    if not len(v): o.hide_render = True; return
    a, b = max(v[0] - 1, 0), min(v[-1] + 2, N); f = F[a:b]
    for i in range(3): lib.fcurve(o, 'location', i, f, P[a:b, i])
    s = np.maximum(s, 1e-4)
    for i in range(3): lib.fcurve(o, 'scale', i, f, s[a:b])
    if E is not None:
        for i in range(3): lib.fcurve(o, 'rotation_euler', i, f, E[a:b, i])

def fx(contacts, lamp):
    g = np.random.default_rng(77); T = F / 24.; HX = SX
    def drift(objs, n, k, vel, y0, y1, top, size, sway=0., spin=0., tilt=None, near=.12):
        """满天飘的：自己有世界速度，出了镜头这一框就从另一头进来，只在自己的季节里看得见。"""
        for i in range(n):
            y = g.uniform(-2.6, -1.0) if g.random() < near else g.uniform(max(y0, .45), y1); hw = 3.3 + .47 * (y + 7) * .6; W = 2 * hw; H = top + .2 * max(y, 0); sp = g.uniform(.8, 1.25); ph = g.uniform(0, 6)
            x = g.uniform(0, W) + vel[0] * sp * T + sway * np.sin(T * 2.3 + ph); x = CX - hw + (x - CX) % W; z = (g.uniform(0, H) + vel[2] * sp * T) % H; w = ss(.15, .7, se(x + .9 * (k != 0))[:, k] + 0 * x) * ss(0, .06, np.abs(z)) * ss(0, .25, H - z)
            if k != 1: w = w * ss(0, .3, x - CX + hw) * ss(0, .3, CX + hw - x)
            P = np.stack([x, y + sway * .5 * np.cos(T * 1.7 + ph), z], -1); E = np.tile(tilt, (N, 1)) if tilt is not None else g.uniform(0, 6, 3) + np.outer(T * spin, g.uniform(-1, 1, 3)); o = inst(objs[i % len(objs)], (0, 0, 0)); pose(o, P, w * g.uniform(*size), E)
    drift(petals(), 80, 0, (-1.1, 0, -.55), 0, 6, 3.2, (.7, 1.3), .18, 4)
    rv, rf = C.ball((0, 0, 0), (.0055, .0055, .15), 6, 6); rm = lib.soft('雨线', '#cfe8fa', .3, emit=.35); rm.cycles.emission_sampling = 'NONE'; rain = [away(C.mesh('雨', rv, rf, rm))]
    drift(rain, 190, 1, (-3.6, 0, -9.5), -1, 6, 3.6, (.8, 1.5), 0, 0, (0, .362, 0), .2)
    drift(petals()[1:2] + _fresh('壳', lambda: _bits('壳', ['#fff0c8', '#ffcf5e'], [.030, .016, .006])), 50, 2, (-1.6, 0, -.25), 0, 5, 2.8, (.6, 1.2), .15, 4)
    drift(leaves(), 75, 3, (-1.3, 0, -.85), 0, 6, 3.4, (.8, 1.5), .28, 5)
    sm = lib.soft('雪花', '#ffffff', .5, emit=.35); sm.cycles.emission_sampling = 'NONE'; snow = _fresh('雪', lambda: [away(C.mesh('雪花', BALL[0] * .020, BALL[1], sm))])
    drift(snow, 230, 4, (-1.0, 0, -.8), 0, 8, 3.5, (.45, 1.15), .12, 0)
    # 蹄子带起来的东西：先排好每一颗的一生，再分给一小池物体
    wm = lib.soft('水珠', '#c4e4f6', .12, coat=.6, emit=.12); wm.cycles.emission_sampling = 'NONE'; drop = [away(C.mesh('水珠', BALL[0] * .022, BALL[1], wm))]; grass = _bits('草屑', ['#7cc46c', '#b4e48a'], [.030, .010, .005]); husk = _bits('麦屑', ['#ffe0a0', '#e8b85a'], [.024, .012, .006]); puff = [away(C.mesh('雪粉', BALL[0] * .028, BALL[1], sm))]
    kinds = {0: grass + petals()[:1], 1: drop, 2: husk, 3: leaves(), 4: puff}; free = {}
    def burst(f0, x, y, z, n, k, up, out, life, size=1., fwd=0.):
        for _ in range(n):
            a = g.uniform(0, 6.28); v = np.array([np.cos(a) * out * g.uniform(.3, 1) + fwd, np.sin(a) * out * .7 * g.uniform(.3, 1), up * g.uniform(.5, 1.1)]); L = int(life * g.uniform(.7, 1.15)); gr, dr = {3: (2.2, 1.8), 0: (3.5, 1.2), 4: (3.8, 2.)}.get(k, (9., .3)); f = np.arange(int(np.ceil(f0)), int(np.ceil(f0)) + L)
            t = (f - f0) / 24; q = (1 - np.exp(-dr * t)) / dr; p = np.array([x, y, z + .02]) + v * q[:, None]; p[:, 2] = np.maximum(p[:, 2] - gr * .5 * t ** 2, .012); s = size * g.uniform(.6, 1.25) * ss(0, .04, t + .02) * ss(1, .65, (f - f0) / L); e = g.uniform(0, 6, 3) + np.outer(t, g.uniform(-9, 9, 3)); pool = free.setdefault(k, [])
            for it in pool:
                if it['end'] < f[0] - 1: break
            else: it = dict(end=-99, P=np.zeros((N, 3)), s=np.zeros(N), E=np.zeros((N, 3))); pool.append(it)
            ok = (f >= -1) & (f <= 396); j = f[ok] + 1; it['P'][j], it['s'][j], it['E'][j] = p[ok], s[ok], e[ok]; it['end'] = f[-1]; it['s'][np.clip(f[-1] + 1, 0, N - 1)] = 0
    for c in contacts:
        f0, x, y, z, pw = float(c[0]), float(c[2]), float(c[3]), float(c[4]), float(np.clip(c[5] if len(c) > 5 else 1, .2, 1.6))
        if not 50 < f0 < 396: continue
        k = int(np.argmax(se(x))); wet = k == 1 and min(abs(x - p) for p in (16.5, 14.6, 18.8, 20.6, 22.6, 24.3)) < .75; n = {0: 4, 1: 5, 2: 4, 3: 4, 4: 6}[k]
        burst(f0, x, y, max(z, 0), int(n * (.6 + .5 * pw)) + (9 if wet else 0), k, (1.5 if k != 1 else 2.3 + .9 * wet) * (.7 + .3 * pw), .8 + .5 * wet, 13 if k in (1, 2) else 18, 1., -.5)
    fa = shots.FALL[0]                                                              # 摔进落叶堆
    for df, n, up in ((6, 34, 2.7), (10, 44, 3.3), (14, 26, 2.2)): burst(fa + df, float(shots.run_x(fa + df)) + .25, -.05, .05, n, 3, up, 1.7, 46, 1.25, .6)
    for k, pool in free.items():
        for i, it in enumerate(pool):
            on = np.nonzero(it['s'] > 1e-3)[0]
            if len(on): q = on[np.minimum(np.searchsorted(on, np.arange(N)), len(on) - 1)]; it['P'], it['E'] = it['P'][q], it['E'][q]      # 藏着的时候先去下一次出场的地方等
            pose(inst(kinds[k][i % len(kinds[k])], (0, 0, 0)), it['P'], it['s'], it['E'])
    # 灯笼周围一团光，永远朝着镜头
    if lamp is not None:
        L = np.asarray(lamp, float); L = np.concatenate([L[:1], L[:396], L[395:396]]); p = L[:, :3, 3] + L[:, :3, 2] * -.295; o = S.disc(0, 0, .5, 0, '#ff5a1c', '#ff5a1c', '光晕', .13, 1.)
        m = o.data.materials[0].copy(); o.data.materials[0] = m; nt = m.node_tree; e = [q for q in nt.nodes if q.type == 'EMISSION'][0]; k = e.inputs[1].links[0]; h = nt.nodes.new('ShaderNodeMath'); h.operation = 'MULTIPLY'; h.name = '晕强'; nt.links.new(k.from_socket, h.inputs[0]); nt.links.new(h.outputs[0], e.inputs[1]); keyv(nt, h.inputs[1], [.55, 1., .35, .35, 1.])      # 白天淡，雨里和夜里浓
        M = np.tile(np.eye(4), (N, 1, 1)); r = SW @ np.array([.75, .95, .75, .8, 1.05]) * (1 + .03 * np.sin(F * .9) + .02 * np.sin(F * 2.3))
        for i in range(N): v = CP[i] - p[i]; M[i, :3, :3] = np.array(Vector(v).to_track_quat('-Y', 'Z').to_matrix()) * r[i]; M[i, :3, 3] = p[i] + v * .5
        lib.bake_object(o, F, M)
