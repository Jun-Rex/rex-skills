"""S09 跨江大桥点头。岸边低机位，桥塔像脸，塔顶朝镜头低下来，桥面往下一沉再弹回。"""
from common import *
import city
设置 = dict(采样=4, 反弹=1)
L, DECK, TW, 甲, 半宽 = 330., 19., 71., (80., 250.), 9.
角 = 61.; 塔位 = np.array([-17., 128.]); _u = np.array([math.cos(math.radians(角)), math.sin(math.radians(角))]); 起点 = 塔位 - 甲[0] * _u
机 = (0., 0., 10.5); 看 = (0., 100., 28.); 焦 = 27.
Gx = {}

def _塔量(f): return T.nod("大桥", f), T.nod("大桥", f - 3.5)
def _沉(x, f):
    n = T.nod("大桥", f - 1.5); m = np.clip((x - 甲[0]) / (甲[1] - 甲[0]), 0, 1); 边 = np.clip(x / 甲[0], 0, 1) * (x < 甲[0]) + np.clip((L - x) / (L - 甲[1]), 0, 1) * (x > 甲[1])
    颤 = T.follow("大桥", f)
    return -10.5 * n * np.clip(np.sin(math.pi * m), 0, 1) ** 1.6 + 1.1 * 颤 * np.sin(2 * math.pi * m) - .8 * n * np.sin(math.pi * 边)
def _弯塔(V, a, n):
    P = V.copy(); P[:, 0] -= a; P = bend(P, TW, 40 * n, (-1, 0), z0=.30, z1=.86); P[:, 0] += a; P[:, 2] -= .6 * max(n, 0) * (V[:, 2] > DECK - 4); return P
def _桥形(V, f):
    """桥面、主缆、吊索：竖直跟着沉，越高越跟着塔顶走。"""
    x, y, z = V.T; na, nb = _塔量(f); o = V.copy(); h = np.clip((z - DECK - 4) / (TW - DECK - 4), 0, 1) ** 1.35
    for a, n, lo, hi in ((甲[0], na, 0, (甲[0] + 甲[1]) / 2), (甲[1], nb, (甲[0] + 甲[1]) / 2, L)):
        d = _弯塔(np.array([[a, 0, TW]], np.float32), a, n)[0] - [a, 0, TW]
        w = np.where(x < a, (x - lo) / (a - lo), (hi - x) / (hi - a)); w = np.clip(w, 0, 1) * (x >= lo) * (x < hi); o += (w * h)[:, None] * d
    o[:, 2] += _沉(x, f) * (1 - .55 * h)
    fl = T.follow("大桥", f); o[:, 1] += h * (1 - h) * 4 * fl * 1.6 * np.sin(x * .16 + f * .9); o[:, 2] += h * (1 - h) * 4 * fl * 1.3 * np.sin(x * .11 - f * .7)
    return o
def _世界(V): return place(V, (起点[0], 起点[1], 0), 角)
def _浪(x, y, f):
    """桥一沉，江面被压出一圈圈波纹。"""
    f0 = T.触底帧("大桥") - 5; o = .10 * np.sin(x * .21 + y * .13 + f * .11) + .07 * np.sin(-x * .12 + y * .31 + f * .16)
    for s, A, lag in (((甲[0] + 甲[1]) / 2, 1.5, 0), (甲[0], 1.5, -3), (甲[1], .8, 1)):
        c = 起点 + s * _u; t = (f - f0 - lag) / 24
        if t <= 0: continue
        r = np.hypot(x - c[0], y - c[1]); 前 = 10 + 66 * t; e = np.clip((前 - r) / 9, 0, 1) * np.exp(-np.clip(前 - r, 0, None) / 48) * min(1, t * 5) * math.exp(-t * .45)
        o = o + A * e * np.sin((r - 前) * 2 * math.pi / 17.)
    return o

def 建():
    rng = np.random.default_rng(9); M = world_mats(); M['bridge'] = clay('桥漆', lin('#c4543a'), rough=.45, bump=.12, mottle=.14, scale=1.2); M['bulbs'] = glow('bulbs', lin('#ffd9a0'), 9.)
    M['road'] = clay('road', lin('#5b5860'), rough=.8, bump=0); M['bank'] = clay('bank', lin('#6f6a66'), rough=.85, bump=.4, scale=1.5); M['eye'] = glow('eye', lin('#ffe2a8'), 14.)
    # 桥面和缆
    b = MB(M); n = 120; x = np.linspace(0, L, n); z = np.full(n, DECK); seg = lambda yy, zz, w, m, h: b.beam(np.c_[x[:-1], 0 * x[1:] + yy, z[1:] + zz], np.c_[x[1:], 0 * x[1:] + yy, z[1:] + zz], w, m, h)
    seg(0, 0, 15, 'trim', 1.5); seg(0, .82, 13, 'road', .15); seg(0, -1.6, 9, 'pole', 1.4)
    for sg in (-1, 1): seg(sg * 7.2, 1.7, .3, 'bridge', .25); seg(sg * 7.55, .1, .3, 'bridge', 1.9)
    xs = np.arange(2, L - 2, 3.); 
    for sg in (-1, 1): b.beam(np.c_[xs, 0 * xs + sg * 7.2, 0 * xs + DECK + .8], np.c_[xs, 0 * xs + sg * 7.2, 0 * xs + DECK + 1.8], .18, 'bridge')
    a, c = 甲
    def 缆(x): mid = ((x - (a + c) / 2) / ((c - a) / 2)) ** 2; s = np.where(x < a, x / a, (L - x) / (L - c)); return np.where((x >= a) & (x <= c), DECK + 5 + (TW + .8 - DECK - 5) * mid, DECK + 1.5 + (TW + .8 - DECK - 1.5) * np.clip(s, 0, 1) ** 1.25)
    for sg in (-1, 1):
        yy = sg * 7.6; xx = np.linspace(0, L, 160); b.tube(np.c_[xx, 0 * xx + yy, 缆(xx)], .55, 'bridge', 8)
        xh = np.arange(5, L - 4, 5.); b.beam(np.c_[xh, 0 * xh + yy, 0 * xh + DECK + .6], np.c_[xh, 0 * xh + yy, 缆(xh)], .2, 'steel')
        xl = np.arange(6, L - 4, 10.); b.boxes(np.c_[xl, 0 * xl + yy, 0 * xl + DECK + 3.4], [(.7, .7, .7)], 'bulbs', .2); b.boxes(np.c_[xl, 0 * xl + yy, 缆(xl) + .9], [(.62, .62, .62)], 'bulbs', .2)
    o = b.obj('桥身'); Gx['桥'] = (o, 顶点(o))
    Gx['塔'] = []
    for i, tx in enumerate(甲):
        b = MB(M)
        zs = np.linspace(-4, TW, 15)
        for sg in (-1, 1):
            yy = sg * (半宽 + .9 - 1.5 * np.clip(zs / TW, 0, 1)); b.beam(np.c_[0 * zs[:-1] + tx, yy[:-1], zs[:-1]], np.c_[0 * zs[1:] + tx, yy[1:], zs[1:] + .7], 3.6, 'bridge', 3.6)
            b.boxes([(tx, sg * (半宽 - .6), TW + .6)], [(5.2, 5.0, 2.0)], 'bridge', .4); b.boxes([(tx, sg * (半宽 - .6), TW + 2.4)], [(1.3, 1.3, 1.6)], 'beacon', .3)
            b.boxes([(tx - 2.1, sg * 4.3, TW - 6.2)], [(.8, 3.4, 2.4)], 'eye', .3); b.boxes([(tx - 1.7, sg * 4.3, TW - 4.4)], [(2.4, 4.6, .8)], 'bridge', .2)       # 塔顶两盏大灯，像眼睛
        for zz, h in ((TW - 1.6, 3.4), (TW - 10.2, 3.2), (TW * .60, 2.6), (DECK - 3.2, 3.6)): 
            yy = np.linspace(-半宽, 半宽, 2); b.boxes([(tx, 0, zz)], [(3.0, 半宽 * 2 - 1, h)], 'bridge', .3)
        for q in np.linspace(-6, 6, 7): b.boxes([(tx, q, TW - 13.6)], [(1.2, .7, 4.2)], 'bridge', .1)
        b.boxes([(tx, 0, -1.)], [(13, 30, 6)], 'bank', .8); b.boxes([(tx, 0, 2.4)], [(10, 26, 1.2)], 'trim', .4)
        o = b.obj('塔%d' % i); Gx['塔'].append((o, 顶点(o), tx))
    # 车
    Gx['车'] = []
    for i in range(16):
        b = MB(M); city.car(b, (0, 0, 0), 0, ['c_red', 'c_blue', 'c_white', 'c_yel', 'c_green'][i % 5], rng); b.boxes([(2.3, .6, .7), (2.3, -.6, .7)], [(.3, .5, .4)], 'bulbs', .05); o = b.obj('车%d' % i); 向 = 1 if i % 2 else -1
        o.scale = (1.35,) * 3; Gx['车'].append((o, 向, (i * 21.7 + rng.uniform(0, 9)) % L, rng.uniform(.5, .62)))
    # 船
    Gx['船'] = []
    for i, (x, y, rz, k) in enumerate(((27, 78, 160, 1.05), (-34, 92, 20, .9), (62, 128, 172, 1.25), (112, 205, 8, 1.3), (34, 200, 175, 1.2))):
        R = MB(M); P = np.array([(-7, 1.9), (5, 1.9), (8.6, 0), (5, -1.9), (-7, -1.9)]); V = np.r_[np.c_[P * [.93, .8], np.full(5, -.6)], np.c_[P, np.full(5, 1.5)]]; j = np.arange(5)
        R.add(V, np.c_[j, (j + 4) % 5, (j + 4) % 5 + 5, j + 5], ['c_blue', 'c_red', 'c_green'][i % 3]); R.add(V, (j[::-1] + 5)[None], 'wood'); R.boxes([(-2.6, 0, 2.7)], [(5.2, 2.9, 2.4)], 'c_white', .2); R.boxes([(-2.6, 0, 4.1)], [(6, 3.4, .3)], 'wood', .1)
        for sg in (-1, 1): R.boxes([(-3.6, sg * 1.48, 2.9), (-1.6, sg * 1.48, 2.9)], [(1.2, .08, 1.)], 'l2', .02)
        R.beam([(3, 0, 1.4)], [(3, 0, 5.6)], .16, 'wood'); R.boxes([(3, 0, 5.7)], [(.55, .55, .55)], 'bulbs', .1); R.boxes([(5.6, 0, 1.8)], [(1.2, 1.2, .6)], 'awn1', .15)
        o = R.obj('船%d' % i); o.scale = (k,) * 3; Gx['船'].append((o, x, y, rz))
    # 水：近密远疏的扇形网格
    wm = clay('水', lin('#2a3a63'), rough=.10, bump=0, mottle=0, spec=1.); nt = wm.node_tree; N = nt.nodes; tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.16, .42, .2); nz = N.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'; nz.inputs['Scale'].default_value = 1.; nz.inputs['Detail'].default_value = 3; bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .30; bp.inputs['Distance'].default_value = .8
    for p, q in ((tc.outputs['Object'], mp.inputs[0]), (mp.outputs[0], nz.inputs[0]), (nz.outputs[0], bp.inputs['Height']), (bp.outputs[0], N['Principled BSDF'].inputs['Normal'])): nt.links.new(p, q)
    Gx['噪'] = nz.inputs['W']; nr, na = 330, 230; r = np.geomspace(6, 420, nr); q = np.linspace(-.92, .92, na); X = (r[:, None] * np.sin(q)[None]); Y = r[:, None] * np.cos(q)[None]; i, j = np.mgrid[0:nr - 1, 0:na - 1]; k = i * na + j
    P = np.stack([X, Y, 0 * X], -1).reshape(-1, 3); o = mesh('水面', P, np.stack([k, k + na, k + na + 1, k + 1], -1).reshape(-1, 4)[:, ::-1], wm); Gx['水'] = (o, P.astype(np.float32))
    # 对岸
    远 = 312; b = MB(M); b.boxes([(0, 远, 1.6)], [(900, 4, 6)], 'bank', .3); xs = np.arange(-330, 330, 9.); b.boxes(np.c_[xs, 0 * xs + 远 - 1, 0 * xs + 9], [(1., 1., 1.)], 'bulbs', .2); b.beam(np.c_[xs, 0 * xs + 远 - 1, 0 * xs + 4], np.c_[xs, 0 * xs + 远 - 1, 0 * xs + 8.6], .3, 'pole')
    for q in range(70): 
        tree(b, (rng.uniform(-300, 300), 远 + rng.uniform(4, 9), 4), rng.uniform(7, 12), rng, 3.4, 70, 1.5, ('leaf1', 'leaf2', 'leaf1'), clumps=5)
    b.obj('对岸'); mesh('岸地', [(-2000, 远, 3.5), (2000, 远, 3.5), (2000, 3000, 3.5), (-2000, 3000, 3.5)], [(0, 1, 2, 3)], M['bank'])
    for i in range(46):
        x = -300 + i * 13.4 + rng.uniform(-5, 5); y = 远 + 18 + rng.uniform(0, 75); n = int(rng.integers(6, 14) + (rng.random() < .28) * rng.integers(5, 12)); B = building(M, rng.uniform(14, 24), 11, n, 2.95, 400 + i, 'w%d' % rng.integers(0, 5), 0, .6, side=False, roof=False); B.obj('f%d' % i, lambda V: place(V, (x, y, 3.5), rng.uniform(-25, 25)))
    city.mountains('山影', [(620, 95, 700, [(.5, 210, 80), (.35, -240, 100)], 0), (900, 170, 1000, [(.45, -260, 105), (.3, 60, 80), (.4, 390, 120)], 0), (1300, 290, 1500, [(.45, 160, 150), (.42, -430, 170), (.4, 660, 190)], 0)])
    # 近岸：护坡石头、栏杆、芦苇、灯
    b = MB(M); 
    for i in range(150):
        x = rng.uniform(-24, 24); y = 7.5 + abs(x) * .16 + rng.uniform(0, 4.6); s = rng.uniform(.5, 1.5) * (1.1 - (y - 7) * .05); q = np.linalg.qr(rng.normal(size=(3, 3)))[0]; b.boxes([(x, y, .3 - (y - 7) * .09)], [(s * 1.5, s, s * .8)], 'bank', .22 * s, q)
    芦 = MB(M)
    for i in range(330):
        x = rng.choice([-1, 1]) * rng.uniform(4.6, 13) + .6; y = rng.uniform(8.2, 12.5); h = rng.uniform(1.8, 4.4) * min(1, (abs(x) - 2) / 6); t = rng.normal(0, .32, 2) * h * .5; 芦.beam([(x, y, .2)], [(x + t[0] * .4, y + t[1] * .4, h * .6)], .055, 'leaf3'); 芦.beam([(x + t[0] * .4, y + t[1] * .4, h * .6)], [(x + t[0], y + t[1], h)], .04, 'leaf3')
        if i % 3 == 0: 芦.beam([(x + t[0] * .9, y + t[1] * .9, h * .95)], [(x + t[0] * 1.25, y + t[1] * 1.25, h * 1.16)], .17, 'wood')
    b.obj('石头'); o = 芦.obj('芦苇'); V = 顶点(o); V[:, 2] = V[:, 2] * 1.25 + 5.2; Gx['芦'] = (o, V)
    sky([(-.1, lin('#2a2440')), (0, lin('#ff9a4a')), (.10, lin('#e06a6a')), (.24, lin('#7a5aa8')), (.5, lin('#3f5cb8')), (.9, lin('#20327a'))], strength=1.0, sun_dir=(.1, 1, .03), sun_col=(1, .45, .16), sun_amt=1.7)
    light('SUN', (120, 300, 80), (0, 100, 0), 2.2, lin('#ff8a4a'), 10); light('SUN', (-160, -200, 120), (0, 100, 0), .75, lin('#a9a8ff'), 25)
    e = _世界(np.array([[甲[0] - 16, 0, DECK + 6]], np.float32))[0]; Gx['塔灯'] = light('AREA', tuple(e), tuple(_世界(np.array([[甲[0], 0, TW * .8]], np.float32))[0]), 26000, lin('#ffb868'), 9)
    Gx['机'] = camera(机, 看, 焦)

def 摆(f):
    o, V = Gx['桥']; 设顶点(o, _世界(_桥形(V, f)))
    for (o, V, tx), n in zip(Gx['塔'], _塔量(f)): 设顶点(o, _世界(_弯塔(V, tx, n)))
    for o, 向, x0, v in Gx['车']:
        x = (x0 + 向 * v * (f - 404)) % L; z = DECK + .9 + float(_沉(np.array([x]), f)[0]); z2 = DECK + .9 + float(_沉(np.array([x + 2.]), f)[0]); p = _世界(np.array([[x, 向 * -3.4, z]], np.float32))[0]
        o.location = tuple(map(float, p)); from mathutils import Matrix
        o.rotation_euler = (Matrix.Rotation(math.radians(角), 3, 'Z') @ Matrix.Rotation(-math.atan2(z2 - z, 2.), 3, 'Y') @ Matrix.Rotation(0 if 向 > 0 else math.pi, 3, 'Z')).to_euler()
    for o, x, y, rz in Gx['船']:
        z = float(_浪(np.array(x), np.array(y), f)); gx = float(_浪(np.array(x + 3.), np.array(y), f)) - z; gy = float(_浪(np.array(x), np.array(y + 3.), f)) - z; o.location = (x, y, z * 1.4 + .1); o.rotation_euler = (gy / 3 * .8, -gx / 3 * .8, math.radians(rz))
    o, P = Gx['水']; V = P.copy(); V[:, 2] = _浪(P[:, 0], P[:, 1], f) * np.clip(np.hypot(P[:, 0], P[:, 1]) / 30, .25, 1); 设顶点(o, V); Gx['噪'].default_value = f * .022
    o, V = Gx['芦']; Q = V.copy(); Q[:, 0] += (np.clip(V[:, 2] - 5.2, 0, None) / 5) ** 2 * (.16 * np.sin(f * .13 + V[:, 0] * .8) + .55 * T.follow("大桥", f - 4)); 设顶点(o, Q)
    t = T._smooth((f - 404) / 42); Gx['机'].location = (机[0] + .5 * t, 机[1] + 1.6 * t, 机[2])

_天 = {}
def 飘尘(im, f, n, 色, 量, 种=5, 大=4.):
    h, w = im.shape[:2]; r = np.random.default_rng(种); o = np.zeros((h, w), np.float32); k = h / 1080
    for _ in range(n):
        x, y, vx, vy, q, a, p = r.random(), r.random(), r.uniform(-.0006, .0016), r.uniform(-.0011, .0002), r.uniform(.6, 大) * k, r.uniform(.2, 1), r.uniform(0, 6.28)
        x = (x + vx * f) % 1.04 - .02; y = (y + vy * f) % 1.04 - .02; cv2.circle(o, (int(x * w * 8), int(y * h * 8)), max(4, int(q * 8)), float(a / (q / k + 1) ** .8 * (.75 + .25 * math.sin(f * .07 + p))), -1, cv2.LINE_AA, 3)
    return im + cv2.GaussianBlur(o, (0, 0), 1.2 * k)[..., None] * np.array(色, np.float32) * 量
def 后期(f, 图, 层):
    z, al = 层["深度"], 层["透明"]; h, w = z.shape; k = h / 1080; hor = city.horizon(机, 看, 焦)
    if (h, w) not in _天: _天[h, w] = city.sky_img(h, w, hor, 33, .60)
    y = np.mgrid[0:h, 0:w][0].astype(np.float32) / h; sk = z > 5000; m = (1 - al)[..., None]; im = 图 + _天[h, w] * m; d = np.where(sk, 0, z)
    g = 1 - np.exp(-np.maximum(d - 110, 0) / 520.); e = (hor - y) / hor; fc = post.ramp(e, [(-.8, lin('#a07088')), (0, lin('#f0a070')), (.2, lin('#d08080')), (.5, lin('#8a68a8'))]) * .85; g = g[..., None] * (1 - m); im = im * (1 - g) + fc * g
    zz = np.where(sk, 900, z); F = 122.; coc = np.where(zz > F, (1 - F / zz) * 4.2, np.minimum((F / np.maximum(zz, 3) - 1) * 1.7, 13)); coc = np.clip(coc - .7, 0, 12) * k; coc = np.where(sk, np.minimum(coc, 2.5 * k), coc).astype(np.float32)
    im = post.dof(im, coc, 12 * k); im = 飘尘(im, f, 70, (1., .6, .3), .16); im = post.bloom(im, 1., .34, k); return post.finish(post.tone(im, 1.18, 1.14), f)
