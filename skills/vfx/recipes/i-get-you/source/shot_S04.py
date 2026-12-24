"""S04 路人停步点头，狗也点头。机位锁死，和狗一样高。"""
from common import *
import luren as L, chars as K, city
from mathutils import Vector
def 动区(f):
    """走路时整幅渲，站定以后只渲人和狗这一块。"""
    return (0, 0, 1, 1) if f < 199 else (.115, .03, .90, 1)
设置 = dict(采样=5, 反弹=2, 底片帧=199, 动区=动区)
U = .19; 腰 = 2.55; 腿长 = 2.45; 狗腿 = 1.75
人终 = np.array([.50, .06]); 狗终 = np.array([-.52, -.16]); 向 = math.radians(-52); 走 = np.array([math.sin(向), -math.cos(向)]); 路程 = 1.12; 步 = .46
G = {}
S_ = post.sstep
def 布景(mats, rng):
    b = MB(mats)
    X, Y = np.meshgrid(np.arange(-9, 9.1, 1.15), np.arange(-2.6, 9, 1.15), indexing='ij'); n = X.size
    b.boxes(np.c_[X.ravel() + rng.normal(0, .01, n), Y.ravel(), -.05 + rng.normal(0, .006, n)], [(1.13, 1.13, .1)], 'slab', .02)
    for _ in range(10):
        p = np.array([rng.uniform(-3, 3), rng.uniform(-1.6, 4), .003]); a = rng.uniform(0, 6); P = [p]
        for _ in range(9): a += rng.normal(0, .6); p = p + [math.cos(a) * .13, math.sin(a) * .13, 0]; P.append(p)
        b.tube(P, np.r_[.002, np.full(8, .007), .002], 'dark', 4)
    N = 460; b.leaves(np.c_[rng.uniform(-5, 5, N), rng.uniform(-2.2, 6, N), rng.uniform(.008, .03, N)], .045, ['leaf4', 'leaf3', 'leaf4', 'leaf2'], rng, True)
    for x0, x1, y in ((-6.5, -.95, 2.5), (1.0, 6.8, 2.9)):     # 花坛
        nx = int((x1 - x0) / .25); xs = np.linspace(x0, x1, nx)
        for k in range(3): b.boxes(np.c_[xs + (k % 2) * .12, np.full(nx, y), np.full(nx, .05 + k * .09)], [(.235, .12, .08)], 'brick', .01)
        b.boxes([((x0 + x1) / 2, y, .33)], [(x1 - x0 + .3, .18, .05)], 'trim', .01); b.boxes([((x0 + x1) / 2, y + .75, .14)], [(x1 - x0, 1.4, .28)], 'soil', .02)
        for _ in range(int((x1 - x0) * 5)):
            c = np.array([rng.uniform(x0, x1), y + rng.uniform(.2, 1.2), .28]); h = rng.uniform(.10, .34)
            b.leaves(c + rng.normal(size=(30, 3)) * [.10, .09, .12 * h / .3] + [0, 0, h * .6], .055, [['leaf1', 'leaf2'], ['leaf1', 'leaf1'], ['leaf2', 'leaf3']][rng.integers(0, 3)], rng)
            if rng.random() < .4: b.leaves(c + rng.normal(size=(10, 3)) * [.08, .07, .05] + [0, 0, h], .035, [['c_red', 'c_pink'], ['c_yel', 'c_yel'], ['c_white', 'c_pink']][rng.integers(0, 3)], rng)
    return b
def 晾绳(b, x0, x1, yy, zz, rng):
    t = np.linspace(0, 1, 24); b.tube(np.c_[x0 + (x1 - x0) * t, np.full(24, yy), zz - .10 * 4 * t * (1 - t)], .008, 'frame', 5)
    for x in (x0, x1): b.tube([(x, yy, 0), (x, yy, zz + .08)], .028, 'pole', 8)
    px = x0 + .12
    while px < x1 - .35:
        cw = rng.uniform(.28, .5); tt = (px + cw / 2 - x0) / (x1 - x0); cloth(b, (px + cw / 2, yy, zz - .10 * 4 * tt * (1 - tt) - .005), cw, rng.uniform(.42, .62), CL[rng.integers(0, 7)], rng, int(rng.choice([0, 1, 1, 2]))); px += cw + rng.uniform(.03, .12)
def 摆人狗():
    m = K.M(); ca = K.cached; E = {}
    def put(name, r, mt, par): o = mesh(name, *r[:2], m[mt], r[2], parent=par); return o
    # 人
    root = empty('lu', (0, 0, 0), (0, 0, 0), U); up = empty('up', (0, 0, 腰), (0, 0, 0), 1, root); E.update(root=root, up=up)
    put('torso', ca('lu_torso', L.torso_lu), 'cloth', up); put('neck', ca('lu_neck', L.neck_lu), 'skin', up); put('hips', ca('lu_hips', L.hips_lu), 'cloth', root).location.z = 腰
    bb = MB(dict(belt=clay('belt', lin('#241814'), rough=.35, bump=.1, scale=20), bk=clay('buckle', lin('#cdb27a'), rough=.25, metal=.8, bump=0))); a = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    for z in (.0, .05, .10): bb.tube(np.c_[.86 * np.cos(a), .665 * np.sin(a) - .02, 0 * a + z], .045, 'belt', 6, True)
    bb.boxes([(0, -.74, .05)], [(.22, .06, .20)], 'bk', .03); bb.obj('belt').parent = root; bpy.data.objects['belt'].location.z = 腰
    E['legs'] = []
    for sg in (-1, 1):
        hp = empty('hip', (sg * .42, .02, 腿长), (0, 0, 0), 1, root); q = []
        for nm, r, mt in (('leg', ca('lu_leg%d' % sg, L.leg_lu, sg), 'cloth'), ('shoe', ca('lu_shoe', L.shoe_lu), 'rub')): o = put(nm, r, mt, hp); q.append((o, 顶点(o)))
        E['legs'].append((sg, hp, q))
    E['arms'] = []
    for sg, kd in ((-1, 1), (1, 0)):
        e = empty('sho', (sg * .86, .04, 1.98), (0, 0, 0), 1, up); s, a_ = ca('lu_arm%d' % kd, L.arm_lu, kd); put('sleeve', s, 'cloth', e); put('arm', a_, 'skin', e); E['arms'].append(e)
    E['hand'] = empty('hand', (-.26, -1.52, -1.04), (0, 0, 0), 1, E['arms'][0]); E['bag'] = empty('bagp', (.12, -.12, -2.24), (0, 0, 0), 1, E['arms'][1]); L.bag(E['bag'])
    hd = empty('hd', (0, -.04, 2.62), (0, 0, 0), K.HS, up); hh = empty('hh', (0, -.20, .98), (0, 0, 0), 1, hd); E['hd'] = hd
    put('head', ca('lu_head', L.head_lu), 'skin', hh); put('hair', ca('lu_hair', L.hair_lu), 'hair', hh); put('stache', ca('lu_stache', L.stache), 'hair', hh); E['brow'] = []
    for sg in (-1, 1):
        r = ca('lu_brow%d' % sg, K.brow, [(sg * .08, -.74, .30), (sg * .22, -.77, .37), (sg * .38, -.69, .40), (sg * .54, -.52, .33)], [.07, .088, .08, .035], [[(sg * .08, .40), (sg * .28, .43), (sg * .48, .40)], [(sg * .10, .30), (sg * .3, .36), (sg * .52, .33)]], .013)
        o = put('brow', (r[0], r[1], r[2] * L.HAIR / K.WHITE), 'hair', hh); E['brow'].append((sg, o))
    E['lids'] = K.eyes(hh, .285, -.625, .125, .17, 24, 14, 6, -16, 0, L.SK, 1., m)
    # 狗
    dr = empty('dog', (0, 0, 0), (0, 0, 0), U * 1.02); db = empty('db', (0, 0, 0), (0, 0, 0), 1, dr); E.update(dog=dr, db=db); put('dbody', ca('dog_body', L.dog_body), 'skin', db); E['dlegs'] = []
    for x, y, rear, ph in ((-.35, -.80, 0, 0.), (.35, -.80, 0, math.pi), (-.36, .98, 1, math.pi), (.36, .98, 1, 0.)):
        hp = empty('dh', (x, y, 狗腿), (0, 0, 0), 1, dr); o = put('dleg', ca('dog_leg%d' % rear, L.dog_leg, rear), 'skin', hp); E['dlegs'].append((ph, hp, o, 顶点(o)))
    dh = empty('dhd', (0, -1.30, 2.92), (0, 0, 0), 1.06, db); E['dhd'] = dh; put('dhead', ca('dog_head', L.dog_head), 'skin', dh); put('dnose', ca('dog_nose', L.dog_nose), 'eye', dh); E['dbrow'] = []; E['ears'] = []
    for sg in (-1, 1):
        o = put('dbrow', ca('dog_brow', L.dog_brow), 'skin', dh); E['dbrow'].append((sg, o)); e = empty('ear', (sg * .40, .06, .82), (0, 0, 0), 1, dh); put('ear', ca('dog_ear%d' % sg, L.dog_ear, sg), 'skin', e); E['ears'].append((sg, e))
    E['dlids'] = K.eyes(dh, .27, -.50, .50, .145, 26, 20, 4, -8, 0, L.DOG * .8, .6, m)
    E['tail'] = empty('tail', (0, 1.38, 2.25), (0, 0, 0), 1, db); put('tail', ca('dog_tail', L.dog_tail), 'skin', E['tail'])
    cb = MB(dict(c=clay('collar', lin('#b5342c'), rough=.35, bump=.1, scale=20), t=clay('tag', lin('#d8b45a'), rough=.25, metal=.8, bump=0))); n = np.array([0, -.45, .85]); n /= np.linalg.norm(n); u = np.array([1., 0, 0]); w = np.cross(n, u); c = np.array([0, -1.19, 2.74])
    cb.tube(c + .475 * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w), .06, 'c', 8, True); cb.lathe([(0, -.03), (.10, -.03), (.10, .03), (0, .03)], (0, -1.66, 2.36), 't', 14, 'y'); cb.obj('collar').parent = db
    E['ring'] = empty('ring', tuple(c + .5 * u * .9 + .1 * n), (0, 0, 0), 1, db)
    E['rm'] = dict(r=clay('rope', lin('#7a2f2a'), rough=.5, bump=.2, scale=60)); r = MB(E['rm']); r.tube(绳形((0, 0, 0), (1, 0, 0), .1, 0), .0085, 'r', 7); E['rope'] = r.obj('rope')
    return E
def 绳形(a, b, sag, sw):
    a, b = np.array(a, float), np.array(b, float); t = np.linspace(0, 1, 30)[:, None]; k = 4 * t * (1 - t); return a + (b - a) * t + k * np.array([[sw * .3, sw, -sag]])
def 建():
    rng = np.random.default_rng(14); mats = world_mats(); G['E'] = 摆人狗(); b = 布景(mats, rng)
    gym(b, (-1.75, 4.7, 0), 0, 1.0); gym(b, (2.35, 5.2, 0), 1, 1.1); bike(b, (-1.75, 1.75, 0), 10, .95)
    晾绳(b, -3.6, -1.35, 3.5, 1.72, rng); 晾绳(b, 1.15, 3.3, 3.7, 1.78, rng)
    for q, a, c in (((.62, 11.6, 0), 168, 'c_green'), ((-1.75, 12.6, 0), 14, 'c_red'), ((1.95, 7.6, 0), 160, 'c_white'), ((-.3, 17.5, 0), 175, 'c_yel')):
        t_ = MB(mats); city.car(t_, (0, 0, 0), 0, c, rng); t_.obj('car', lambda V: place(V * .56, q, a))
    tree(b, (-3.5, 4.4, .2), 4.4, rng, 1.4, 3200, .09, ('leaf1', 'leaf2', 'leaf3', 'leaf4')); tree(b, (3.7, 4.6, .2), 4.0, rng, 1.35, 2800, .09, ('leaf1', 'leaf2', 'leaf2', 'leaf3')); tree(b, (2.9, 17, 0), 4.2, rng, 1.4, 1500, .14, ('leaf1', 'leaf2')); tree(b, (-3.6, 19, 0), 4.6, rng, 1.5, 1500, .15, ('leaf1', 'leaf3'))
    c = np.array([1.12, -2.2, 1.36]); b.leaves(c + rng.normal(size=(110, 3)) * [.22, .2, .10], .045, ['leaf1', 'leaf2', 'leaf3'], rng); c = np.array([-1.10, -2.3, .10]); b.leaves(c + rng.normal(size=(130, 3)) * [.20, .2, .09], .045, ['leaf1', 'leaf2'], rng)
    L1 = lamp(b, (-1.35, 7.4, 0), 2.75, .7, 1); L2 = lamp(b, (.95, 16, 0), 3.5, .8, -1); L3 = lamp(b, (-.9, 29, 0), 3.8, .8, 1)
    for z0, yy in ((3.2, 10.), (3.4, 10.3), (3.6, 10.6)): t = np.linspace(0, 1, 40); b.tube(np.c_[-7 + 14 * t, np.full(40, yy), z0 + .3 - 1.4 * t * (1 - t)], .012, 'dark', 5)
    b.obj('props')
    def put(W_, D_, n, fh, seed, wall, loc, rz, lit, lod=2, st=None): B = building(mats, W_, D_, n, fh, seed, wall, lod, lit, pg=.55, pd=.92, st=st); B.obj('bld%d' % seed, lambda V: place(V, loc, rz))
    put(7, 4.5, 5, 1.35, 55, 'w1', (-5.0, 9.6, 0), 22, .8, 2, [3]); put(7, 4.5, 5, 1.35, 56, 'w0', (5.1, 9.2, 0), -22, .8, 2, [0])
    put(9, 4.5, 5, 1.6, 53, 'w3', (-7.2, 23, 0), 30, .6, 1); put(9, 4.5, 5, 1.6, 54, 'w2', (7.4, 24, 0), -30, .55, 1); put(8, 4, 5, 1.7, 57, 'w0', (-9.0, 38, 0), 20, .55, 0); put(8, 4, 5, 1.7, 58, 'w4', (9, 42, 0), -18, .55, 0)
    for i in range(16): x_ = -30 + i * 4.; put(rng.uniform(4, 6), 4, int(1 + rng.integers(0, 3) + min(6, abs(x_) * .3)), 1.75, 60 + i, 'w%d' % rng.integers(0, 5), (x_ + rng.uniform(-1, 1), rng.uniform(62, 105), -2.5), rng.uniform(-25, 25), .55, 0)
    city.mountains('mount', [(180, 11, 230, [(.5, -30, 20), (.35, 36, 26)], 0), (260, 24, 300, [(.42, 26, 20), (.5, -60, 34)], 0), (400, 46, 420, [(.50, -24, 20), (.36, 2, 13), (.45, 34, 18), (.3, -58, 22), (.5, 96, 40)], 0)], 92)
    mesh('ground', [(-400, -6, -.09), (400, -6, -.09), (400, 400, -.09), (-400, 400, -.09)], [(0, 1, 2, 3)], clay('ground', lin('#5c5654'), rough=.9, bump=0))
    sky([(-.1, lin('#2a2440')), (0, lin('#ff9a4a')), (.10, lin('#e06a6a')), (.24, lin('#7a5aa8')), (.5, lin('#3450a8')), (.9, lin('#16245c'))], strength=.78)
    light('AREA', (-2.3, -3.0, 2.9), (0, 0, .8), 120, lin('#ffc088'), .45); light('AREA', (3.3, -2.0, 1.4), (.1, 0, .8), 70, lin('#5f7dff'), 1.4)
    light('AREA', (1.9, 2.4, 2.6), (.3, 0, 1.0), 95, lin('#ff8a45'), .6); light('AREA', (-1.9, 2.2, 2.0), (-.5, 0, .6), 55, lin('#ff7a4a'), .5)
    for q, e in ((L1, 150), (L2, 150), (L3, 110)): light('POINT', tuple(q + [0, 0, -.12]), (0, 0, 0), e, lin('#ffc480'), .12)
    light('AREA', (-2.4, 6.3, 1.2), (-1.3, 3, .2), 38, lin('#ffb060'), .8); light('AREA', (2.9, 7.0, 1.2), (2.1, 3, .2), 38, lin('#ffb060'), .8)
    camera((0, -4.75, .60), (0, 0, .60), 56, shift_y=.052)
def 腿(o, V, 胯, 膝, 膝z):
    """从原样算：小腿绕膝盖折，整条腿绕胯转。"""
    y, z = V[:, 1], V[:, 2]; w = S_(.28, -.28, z - 膝z) * 膝; c, s = np.cos(w), np.sin(w); dz = z - 膝z; y1 = y * c - dz * s; z1 = np.where(dz < .3, 膝z + y * s + dz * c, z); w = S_(.35, -.35, z) * 胯; c, s = np.cos(w), np.sin(w)
    设顶点(o, np.c_[V[:, 0], y1 * c - z1 * s, y1 * s + z1 * c])
def 路(f):
    """走了几成：进来时已经在走，最后几帧收住。"""
    t = min(1., max(0., (f - 182) / 15)); return t * 1.35 if t < .5 else .675 + .325 * (1 - (1 - (t - .5) / .5) ** 2.07)
def 摆(f):
    E = G['E']; r = math.radians; p = 路(f); 剩 = (1 - p) * 路程; 停 = f - 196
    amp = float(S_(0, 步 * .75, 剩)); ph = math.pi * 剩 / 步
    晃 = math.exp(-max(0, 停) / 7.) * math.sin(max(0, 停) * .62) if 停 > 0 else 0.
    n, fo = T.nod("路人", f), T.follow("路人", f); d, df = T.nod("狗", f), T.follow("狗", f)
    # 人
    x, y = 人终 - 走 * 剩; a0 = r(26) * amp; th = [a0 * math.cos(ph), a0 * math.cos(ph + math.pi)]; lift = [max(0, math.sin(ph)), max(0, math.sin(ph + math.pi))]
    dip = 腿长 * (1 - math.cos(max(abs(t) for t in th))) ; E['root'].location = (x, y, -dip * U * .92); E['root'].rotation_euler = (0, r(2.2) * amp * math.sin(ph), 向)
    for (sg, hp, q), t, l in zip(E['legs'], th, lift):
        k = l * r(46) * amp
        for o, V in q: 腿(o, V, -t - k * .35, k, -1.15)
    E['up'].rotation_euler = (r(3.) * amp + r(7.5) * n - r(2.2) * 晃, r(-1.5) * amp * math.sin(ph), r(5) * amp * math.cos(ph) + r(8) * S_(192, 199, f))
    E['arms'][0].rotation_euler = (r(-4) + r(5) * amp * math.cos(ph) + r(3) * 晃 + r(4) * fo, 0, r(4)); E['arms'][1].rotation_euler = (r(15) * amp * math.cos(ph) - r(5) * 晃 - r(3) * n, r(-7), 0)
    E['bag'].rotation_euler = (r(-13) * amp * math.cos(ph + .7) + r(12) * 晃 + r(15) * fo - r(7) * n, r(7) + r(3) * 晃, r(12))
    看 = float(S_(188, 197, f)); E['hd'].rotation_euler = (r(-4) * 看 + r(37) * n, r(1.5) * n, r(4) + r(17) * 看)
    皱 = float(S_(195, 199, f)) * (1 - .3 * S_(220, 227, f))
    for sg, o in E['brow']: o.location = (0, -.015 * 皱, -.045 * 皱 - .03 * n); 
    for (sg, low), o in E['lids'].items(): o.rotation_euler.x = 0 if low else r(26) * max(0, min(1, n)) + r(5) * 皱
    # 狗
    lp = math.pi * 剩 / .23; x, y = 狗终 - 走 * 剩; b = r(20) * amp; E['dog'].location = (x, y, -.010 * amp * abs(math.cos(lp))); E['dog'].rotation_euler = (0, 0, 向 + r(4))
    for ph0, hp, o, V in E['dlegs']:
        k = max(0, math.sin(lp + ph0)) * r(42) * amp; 腿(o, V, -b * math.cos(lp + ph0) - k * .3, k, -.92)
    E['db'].rotation_euler = (r(1.2) * amp * math.sin(lp * 2) + r(2.2) * d, 0, 0)
    望 = float(S_(200, 205.5, f) * (1 - S_(208.5, 213, f)))              # 抬头看主人一眼，再转回来
    E['dhd'].rotation_euler = (r(-3) - r(33) * 望 + r(36) * d + r(3) * amp * math.sin(lp * 2), r(-7) * 望, r(12) * (1 - 望) + r(98) * 望)
    for sg, o in E['dbrow']: o.location = (sg * (.235 - .02 * d), -.535, .735 + .055 * 望 - .035 * d - .02 * S_(205, 212, f)); o.rotation_euler = (r(-18), r(sg * (-14 - 12 * 望 + 16 * d)), r(sg * 22))
    for (sg, low), o in E['dlids'].items(): o.rotation_euler.x = 0 if low else r(30) * max(0, min(1, d)) - r(6) * 望
    转 = (S_(200, 205.5, f - 2) - S_(200, 205.5, f)) - (S_(208.5, 213, f - 2) - S_(208.5, 213, f))
    for sg, e in E['ears']: e.rotation_euler = (r(-34) * df + r(10) * amp * math.sin(lp * 2 - .8), r(sg * 9) * df + r(18) * 转, r(-14) * 转)
    E['tail'].rotation_euler = (r(26) * df + r(6) * amp * math.sin(lp * 2 - 1), r(9) * amp * math.sin(lp) + r(8) * 晃 + r(14) * df, 0)
    bpy.context.view_layer.update(); a, c = E['hand'].matrix_world.translation, E['ring'].matrix_world.translation
    q = MB(E['rm']); q.tube(绳形(a, c, .13 + .03 * amp * math.cos(lp) + .05 * 晃 - .05 * d, .05 * 晃 + .09 * fo + .10 * df), .0085, 'r', 7); 设顶点(E['rope'], q.data()[0])
_sky = {}
def 光斑(im, f):
    h, w = im.shape[:2]; k = h / 1080; r = np.random.default_rng(3); o = np.zeros((h, w), np.float32); t = f / 24
    for _ in range(80):
        x, y, q, a, vx, vy, p = r.uniform(0, 1), r.uniform(0, 1), r.uniform(.6, 4.6) * k, r.uniform(.2, 1), r.uniform(-.012, .016), r.uniform(-.014, .004), r.uniform(0, 6)
        X = ((x + vx * t + .004 * math.sin(t * .9 + p)) % 1) * w; Y = ((y + vy * t) % 1) * h; cv2.circle(o, (int(X * 16), int(Y * 16)), int(q * 16), float(a * (.75 + .25 * math.sin(t * 1.3 + p)) / (q / k + 1) ** .8), -1, cv2.LINE_AA, 4)
    return im + cv2.GaussianBlur(o, (0, 0), 1.2 * k)[..., None] * np.array((1., .62, .32), np.float32) * .16
def 后期(f, 图, 层):
    z, al = 层["深度"], 层["透明"]; h, w = z.shape; k = h / 1080; y = np.mgrid[0:h, 0:w][0].astype(np.float32) / h
    if (h, w) not in _sky: _sky[(h, w)] = city.sky_img(h, w, .60, 15, .47, .8)
    天 = z > 5000; m = (1 - al)[..., None]; im = 图 + _sky[(h, w)] * m
    d = np.where(天, 0, z); fg_ = 1 - np.exp(-np.maximum(d - 7, 0) / 75.); fc = post.ramp(y, [(0, lin('#5a5aa8')), (.25, lin('#9a6aa4')), (.45, lin('#d9806f')), (.58, lin('#f0a070')), (1, lin('#c08070'))]) * .8; q = fg_[..., None] * (1 - m) * .92; im = im * (1 - q) + fc * q
    zz = np.where(天, 1e4, z); coc = (np.where(zz > 5.5, np.clip((1 - 5.5 / zz) * 14, 0, 11), 0) * k).astype(np.float32); im = post.dof(im, coc, 11 * k, 5)
    fg = (zz < 3.4).astype(np.float32)
    if fg.any():
        r = 22 * k; g = lambda a: cv2.GaussianBlur(a, (0, 0), r * .55); a = np.clip(g(fg) * 1.15, 0, 1)[..., None]; wb = cv2.GaussianBlur(1 - fg, (0, 0), r * .8)[..., None]; bg = cv2.GaussianBlur(im * (1 - fg)[..., None], (0, 0), r * .8) / np.maximum(wb, .02); im = np.where(fg[..., None] > 0, bg, im) * (1 - a) + g(图 * fg[..., None])
    im = post.辉(光斑(im.astype(np.float32), f), 1., .30, k); return post.finish(post.tone(im, 1.2, 1.12), f)
