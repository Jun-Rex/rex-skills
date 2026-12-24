"""S11 云散开，月亮停死两秒，点头，一镜到底退到银河。506-709。
前半是城市和月亮的真场景，622 帧前后镜头穿过一层云，云后面换成宇宙。摆() 只看 f。"""
import math, numpy as np, cv2, bpy
from common import *
import timeline as T, post, moon as M
from city import mountains, bridge
from chars import cached
from scipy.interpolate import PchipInterpolator as PC
设置 = dict(采样=5, 反弹=1)
换 = 623                                   # 从这一帧起是宇宙
G = {}
def 同帧(f): return 524 if 524 <= f < 572 else f
def sm(a, b, x): t = min(1., max(0., (x - a) / (b - a))); return t * t * (3 - 2 * t)
def 时(f):
    """停死那两秒，时间也停。"""
    if f <= 524: return f - 524.
    if f <= 572: return 0.
    x = f - 572.; return x * x / 24 if x < 12 else x - 6
底帧 = T.触底帧("月亮")
# ---------- 摄影机 ----------
S_ = PC([623, 628, 634, 643, 650, 657, 663, 668, 678, 690, 712], np.log([165, 255, 440, 700, 930, 1210, 1500, 1800, 2700, 4200, 6900]))
A_ = PC([623, 628, 634, 645, 665, 712], [41, 26, 16, 11, 9, 7]); P_ = PC([623, 628, 634, 645, 665, 690, 712], [1, -1.6, -5, -7, -7.5, -7, -6.4]); 镜 = 40
def 机位(f):
    if f < 换:
        q = max(0., (f - 604) / (换 - 604.)) ** 2.0; n = T.nod("月亮", f); a = f - 底帧
        震 = .0016 * math.exp(-a / 7.) * math.sin(a * 1.5) if a > 0 else 0.
        return np.array([0, -120 - 640 * q, 34 + 430 * q]), math.atan(.1512 + (.035 - .1512) * q - .006 * n * (1 - q) + 震)
    s = math.exp(S_(f)); a = math.radians(A_(f)); return np.array([0, -s * math.cos(a), s * math.sin(a)]), math.radians(P_(f) + 1.5 * T.nod("银河", f))
def 投(p, f):
    """世界点 → 画面 (x 按宽, y 按高, 深度)。"""
    c, t = 机位(f); d = np.asarray(p, float) - c; z = d[..., 1] * math.cos(t) + d[..., 2] * math.sin(t); y = -d[..., 1] * math.sin(t) + d[..., 2] * math.cos(t); k = 镜 / 36
    return .5 + d[..., 0] / z * k, .5 - y / z * k * 16 / 9, z
# ---------- 行星 ----------
def noise(P, sc, s2, n=24):
    q = np.random.default_rng(s2); K = q.normal(size=(n, 3)) * sc; ph = q.uniform(0, 6.28, n); return np.cos(P @ K.T + ph).mean(1) * 2.6
def 球(name, nu=420, nv=210):
    u = np.linspace(0, 2 * math.pi, nu, endpoint=False); v = np.linspace(.002, math.pi - .002, nv); V, U = np.meshgrid(v, u, indexing='ij'); P = np.stack([np.sin(V) * np.cos(U), np.sin(V) * np.sin(U), np.cos(V)], -1).reshape(-1, 3)
    z = P[:, 2]; n1, n2, n3 = noise(P, 2.6, 11), noise(P, 6, 12), noise(P, 15, 13); d = .006 * n2 + .003 * n3; L = lambda h: np.array(lin(h)); mix = lambda a, b, t: a * (1 - t[:, None]) + b * t[:, None]; ss = lambda a, b, x: post.sstep(a, b, x)
    if name == "地球":
        e = n1 + .55 * n2 + .22 * n3; land = ss(.10, .17, e); col = mix(L('#1d4f9c'), L('#2f7fb8'), ss(-.5, .1, e)); g = mix(L('#5f8a4a'), L('#c99a5a'), ss(.0, .7, noise(P, 3, 21))); col = mix(col, g, land); d = d * .4 + land * .014
        cap = ss(.915, .935, np.abs(z) + .03 * n2); col = mix(col, L('#f4efe6'), cap); d += cap * .012
        w = noise(P * [1, 1, 2.2], 3.2, 31) + .6 * noise(P * [1, 1, 2], 8, 32) + .25 * noise(P, 18, 33); c = ss(.24, .42, w); col = mix(col, L('#f6ece4'), c * .95); d += c * .022
    elif name == "火星":
        col = mix(L('#c4512c'), L('#e08a4c'), ss(-.5, .5, n1 + .3 * n2)); col = mix(col, L('#7c2f26'), ss(.25, .6, noise(P, 2.2, 41))); cap = ss(.86, .89, z + .03 * n2); col = mix(col, L('#f7ede0'), cap); d += cap * .02
        r = np.random.default_rng(4); C = r.normal(size=(60, 3)); C /= np.linalg.norm(C, axis=1)[:, None]
        for i in range(60): a = r.uniform(.04, .15); t = np.arccos(np.clip(P @ C[i], -1, 1)) / a; d += np.where(t < 1, -(1 - t ** 2.4) * .16 * a, 0) + np.exp(-((t - 1.05) / .2) ** 2) * .07 * a
    elif name == "木星":
        y = z + .018 * n2 + .02 * np.sin(6 * np.arctan2(P[:, 1], P[:, 0]) + 3 * n1) * .5; st = [(-1, '#8a5a48'), (-.78, '#c89a78'), (-.6, '#f0dcc0'), (-.44, '#b8653e'), (-.26, '#f3e2c8'), (-.1, '#d88a54'), (.06, '#f7ead2'), (.2, '#a8502f'), (.36, '#efcfa4'), (.52, '#c57a50'), (.68, '#ecd8bc'), (.84, '#9a6a5a'), (1, '#7a5048')]
        yy = np.digitize(y, [(st[i][0] + st[i + 1][0]) / 2 for i in range(len(st) - 1)]); col = np.array([lin(q[1]) for q in st])[yy]; d += .010 * np.where(yy % 2, 1, -.4) + .0
        c = np.array([-.25, -.90, -.30]); c /= np.linalg.norm(c); dx = P - c; t = np.sqrt((dx[:, 0] / .26) ** 2 + (dx[:, 2] / .13) ** 2 + (dx[:, 1] / .3) ** 2); col = mix(col, L('#f8e6cc'), ss(1.4, 1.2, t)); col = mix(col, L('#c23a22'), ss(1.02, .94, t)); d += .03 * ss(1.1, .6, t)
    elif name == "土星":
        y = z + .015 * n2; st = ['#a8835c', '#d8b27a', '#f0d8a4', '#d6a968', '#f3e0b4', '#c99a60', '#ecd09a', '#b98c5c', '#8a6a58']; yy = np.clip(((y + 1) / 2 * 9).astype(int), 0, 8); col = np.array([lin(q) for q in st])[yy]; d += .007 * np.where(yy % 2, 1, -.4); P = P * [1, 1, .92]
    elif name == "天王星":
        col = mix(L('#5fc4c4'), L('#a8ece0'), ss(-.4, .9, z + .1 * n1)); b = ss(.05, .03, np.abs(z - .45 + .012 * n2)) + ss(.07, .05, np.abs(z + .1 + .012 * n2)); col = mix(col, L('#e9fbf2'), np.clip(b, 0, 1)); d += .012 * b
    else:
        col = mix(L('#2440b0'), L('#4a7ae0'), ss(-.6, .6, z + .5 * n1)); b = ss(.045, .03, np.abs(z - .5 + .02 * n2)) + ss(.035, .02, np.abs(z - .02 + .03 * n1)); col = mix(col, L('#cfe0ff'), np.clip(b, 0, 1)); c = np.array([.3, -.88, .28]); c /= np.linalg.norm(c); t = np.linalg.norm((P - c) / [.26, .4, .13], axis=1); col = mix(col, L('#141f66'), ss(1.05, .95, t)); d += .012 * b - .02 * ss(1, .5, t)
    col = np.clip(col * (1 + .07 * n3[:, None]), 0, 1); i, j = np.meshgrid(np.arange(nv - 1), np.arange(nu), indexing='ij'); i = i.ravel(); j = j.ravel(); j2 = (j + 1) % nu
    return (P * (1 + d)[:, None]).astype(np.float32), np.c_[i * nu + j, (i + 1) * nu + j, (i + 1) * nu + j2, i * nu + j2], col.astype(np.float32)
def 环(nu=300):
    prof = [(1.32, 0, '#7a5f50'), (1.36, .03, '#b08a62'), (1.50, .03, '#c79c6a'), (1.53, .008, '#6a4e48'), (1.56, .04, '#efd4a0'), (1.80, .045, '#f2dcae'), (1.83, .015, '#a27a58'), (1.86, .04, '#e4bf88'), (1.98, .04, '#dcb27a'), (2.00, .004, '#3a2a38'), (2.07, .004, '#3a2a38'), (2.09, .035, '#d8b080'), (2.28, .03, '#c39a74'), (2.32, 0, '#8a6a58')]
    prof = prof + [(r, -h, c) for r, h, c in prof[-2:0:-1]]; n = len(prof); a = np.linspace(0, 2 * math.pi, nu, endpoint=False); r = np.array([p[0] for p in prof]); h = np.array([p[1] for p in prof]); w = 1 + .004 * np.sin(5 * a) + .003 * np.sin(13 * a + 1)
    P = np.stack([np.outer(w * np.cos(a), r), np.outer(w * np.sin(a), r), np.outer(np.ones(nu), h)], -1).reshape(-1, 3); C = np.tile(np.array([lin(p[2]) for p in prof]), (nu, 1)); i, j = np.meshgrid(np.arange(nu), np.arange(n), indexing='ij'); i = i.ravel(); j = j.ravel(); return P, np.c_[i * n + j, i * n + (j + 1) % n, ((i + 1) % nu) * n + (j + 1) % n, ((i + 1) % nu) * n + j], C
#        位置                半径 初始歪 点头角 下沉(半径的几倍)
行星 = {"地球": ((0, 0, 0), 100, 8, 34, .42), "火星": ((-172, -310, 72), 56, -14, 38, .60), "木星": ((345, -330, 95), 150, 10, 34, .45), "土星": ((-425, -550, 25), 112, -17, 34, .60), "天王星": ((425, -720, -12), 88, 20, 38, .60), "海王星": ((-500, -950, 345), 88, -12, 38, .60)}
月B, 月BR = np.array([0, 400., 150.]), 60.
# ---------- 云：方位, 仰角, 距离, 大小, 哪一朵, 歪 ----------
K = [(-20.5, 15.5, 1500, 78, 0, 6), (-15.6, 11.4, 1650, 56, 1, -4), (-19.5, 7.6, 1400, 74, 2, 4), (-12.4, 7.0, 1900, 58, 3, 3), (20.6, 16.4, 1550, 76, 4, -7), (15.8, 12.6, 1700, 54, 5, 4), (19.6, 8.6, 1450, 74, 0, -4), (12.6, 7.4, 1880, 58, 2, -3), (-4.6, 4.4, 1950, 62, 4, 2), (4.4, 4.1, 1980, 60, 1, -2), (-13.4, 17.8, 1720, 48, 5, 3), (13.6, 18.6, 1760, 46, 3, -3), (-22, 3.9, 1900, 80, 1, 0), (22, 4.0, 1900, 80, 5, 0), (-14.5, 3.2, 2000, 70, 0, 0), (13.6, 3.3, 2000, 72, 3, 0), (-.4, 2.6, 2060, 60, 2, 0), (-9.0, 2.4, 2060, 50, 5, 0), (8.6, 2.3, 2060, 54, 0, 0),
     (-27, 12.5, 1620, 80, 3, 5), (27, 13.0, 1640, 80, 1, -5), (-28, 18.5, 1700, 72, 4, 5), (28, 19, 1700, 72, 2, -5)]      # 最后四朵盖住月亮，让开以后只在边上露一点
def 云位(i, f):
    az, e, dist, sc, k, rl = K[i]; o = T.ramp("云散开", f); n = T.nod("月亮", f); low = e < 5.5; a0 = az * (.86 if low else .36 if i < 19 else .16)
    if not low and i < 19: e = e * o + (e * .72 + 1.5) * (1 - o)
    az = a0 + (az - a0) * o; e0 = e; r = abs(az)
    az *= 1 + (.13 if low else .06) * max(n, 0) * math.exp(-((e - 4.6) / 4) ** 2); e -= 1.25 * n * math.exp(-(r / 7.5) ** 2) * (1 if low else .25)
    t = f - (底帧 - 7)                                            # 一圈涟漪往外推
    if t > 0: q = (r - t * .85) / 3.2; w = math.exp(-q * q) * math.exp(-t / 26.) * min(1, t / 6.) * (1 if low else .5); e += 1.15 * w; az += math.copysign(.9 * w, az)
    m = math.radians; return (dist * math.sin(m(az)), -120 + dist * math.cos(m(az)), 34 + dist * math.tan(m(e))), (0, m(rl + 5 * (e - e0)), m(-az))
# 穿过去的云：相对镜头，(横, 高低差, 距离, 大小, 哪朵)
穿 = [(-3.6, 5.6, 17, 2.3, 0), (4.2, 3.4, 15, 2.2, 2), (-3.0, 1.0, 13, 2.2, 4), (3.6, -1.2, 12, 2.0, 1), (-2.6, -3.6, 11, 2.0, 3), (3.4, 7.6, 19, 2.6, 5), (-4.4, 9.6, 21, 2.7, 1), (3.8, -5.6, 10, 1.9, 0)]
def 大块(P, F, C):
    """只留最大的一块，零碎的小云团丢掉。"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    F = np.asarray(F); a = np.concatenate([F[:, i] for i in range(F.shape[1])]); b = np.concatenate([np.roll(F, -1, 1)[:, i] for i in range(F.shape[1])]); n = len(P)
    _, l = connected_components(coo_matrix((np.ones(len(a)), (a, b)), (n, n)), False); keep = l == np.bincount(l).argmax(); return P, F[keep[F[:, 0]]], C
def 建():
    s = bpy.context.scene; rng = np.random.default_rng(6); mats = world_mats(True); mats['bridge'] = clay('bridgem', lin('#8a4436'), rough=.5, bump=0, mottle=0); mats['bulbs'] = glow('bulbs', lin('#ffd9a0'), 7.); mats['bank'] = clay('bank', lin('#4f4b52'), rough=.8, bump=0)
    D = 2600.; Rm = D * math.tan(math.radians(8.4)); piv = np.array([0, -120 + D, 34 + D * math.tan(math.radians(12.8))]); G.update(D=D, Rm=Rm)
    P, F, C = cached('moon', M.moon_mesh, 1.); mm = clay('moonm', vcol=True, rough=.85, bump=.25, scale=60, mottle=.05, spec=.15); b_ = mm.node_tree.nodes['Principled BSDF']; b_.inputs['Emission Strength'].default_value = .07; b_.inputs['Emission Color'].default_value = (*lin('#c9b8e0'), 1); mo = mesh('moon', P * Rm, F, mm, C); G['moon'] = mo
    cm = clay('cloudm', vcol=True, rough=.9, bump=0, mottle=.05, scale=1., spec=.1); ce = cm.node_tree.nodes['Principled BSDF']; ce.inputs['Emission Strength'].default_value = .05; ce.inputs['Emission Color'].default_value = (*lin('#5560b0'), 1)
    S = [cached('cloud', M.cloud_mesh, i) for i in range(6)]; CLD = []; NEAR = []
    for i, (az, e, dist, sc, k, rl) in enumerate(K): P, F, C = S[k]; o = mesh('cl%d' % i, P, F, cm, C); o.scale = (sc * dist / 2000 * (1 if i % 2 else -1), sc * dist / 2000, sc * dist / 2000); CLD.append(o)
    for i, (x, y, d, sc, k) in enumerate(穿): P, F, C = 大块(*S[k]); o = mesh('nc%d' % i, P, F, cm, C); o.scale = (sc,) * 3; NEAR.append(o)
    # 城
    fh = 2.95; b = MB(mats); A = []
    for i in range(20):
        sg = -1 if i % 2 else 1; x = sg * (22 + (i // 2) * 10 + rng.uniform(-3, 3)); y = rng.uniform(-20, 40) + (i // 2) * 4; n = int(rng.integers(6, 10) + (i // 2) * .35); B = building(mats, rng.uniform(15, 20), 10, n, fh, 500 + i, 'w%d' % rng.integers(0, 5), 1, .42, pg=.3, pd=.6); r_ = rng.uniform(-28, 28); A.append(B.obj('n%d' % i, lambda V: place(V, (x, y, 0), r_)))
    for i in range(90):
        x = rng.uniform(-330, 330); y = rng.uniform(250, 420); n = int(rng.integers(3, 8) + (rng.random() < .2) * rng.integers(2, 6)); B = building(mats, rng.uniform(12, 24), 11, n, fh, 600 + i, 'w%d' % rng.integers(0, 5), 0, .34, side=False, roof=False); r_ = rng.uniform(-30, 30); A.append(B.obj('f%d' % i, lambda V: place(V, (x, y, 0), r_)))
    C_ = crane(mats, H=44, J=30, w=2.2); A.append(C_.obj('crane', lambda V: place(V, (-46, 96, 0), 62))); A.append(bridge(mats, (-10, 128), (86, 242), 9, 40))
    for y0 in (124, 242): b.boxes([(0, y0, 1.0)], [(900, 2.2, 5)], 'bank', .1); xs = np.arange(-300, 300, 13.); b.boxes(np.c_[xs, 0 * xs + y0, 0 * xs + 6.6], [(.7, .7, .7)], 'bulbs', .1); b.beam(np.c_[xs, 0 * xs + y0, 0 * xs + 3.4], np.c_[xs, 0 * xs + y0, 0 * xs + 6.4], .2, 'pole')
    for i in range(16): tree(b, (rng.uniform(-60, 60), rng.uniform(60, 116), 0), rng.uniform(6, 9), rng, 2.8, 260, .6, ('leaf1', 'leaf2'), clumps=6)
    A.append(b.obj('street')); mountains('mount', [(560, 46, 620, [(.5, 150, 70), (.4, -170, 90)], 0), (800, 92, 900, [(.5, -210, 95), (.45, 290, 110)], 0), (1150, 150, 1300, [(.5, 330, 130), (.5, -370, 150), (.4, 560, 170)], 0)]); G['mt'] = [bpy.data.objects['mt%d' % i] for i in range(3)]; A += G['mt']
    wm = clay('water', lin('#1c2850'), rough=.16, bump=0, mottle=0, spec=.9); A.append(mesh('water', [(-900, 120, -2), (900, 120, -2), (900, 250, -2), (-900, 250, -2)], [(0, 1, 2, 3)], wm)); g = clay('ground', lin('#3c3a46'), rough=.9, bump=0); A.append(mesh('g1', [(-900, -900, -.3), (900, -900, -.3), (900, 124, -.3), (-900, 124, -.3)], [(0, 1, 2, 3)], g)); A.append(mesh('g2', [(-3000, 242, -.3), (3000, 242, -.3), (3000, 6000, -.3), (-3000, 6000, -.3)], [(0, 1, 2, 3)], g))
    sky([(-.1, lin('#1a1838')), (0, lin('#e8806a')), (.08, lin('#9a5a96')), (.2, lin('#4a4aa0')), (.5, lin('#25358a')), (.9, lin('#131d58'))], strength=.5)
    # 宇宙
    pm = clay('planetm', vcol=True, rough=.55, bump=.30, scale=26, mottle=.10, coat=.25, spec=.35); pe = pm.node_tree.nodes['Principled BSDF']; pe.inputs['Emission Strength'].default_value = .035; pe.inputs['Emission Color'].default_value = (*lin('#6a5ac0'), 1); G['p'] = {}; Bs = []
    for n in 行星: P, F, C = 球(n, *((900, 450) if n == "地球" else (480, 240))); o = mesh('P_' + n, P, F, pm, C); o.scale = (行星[n][1],) * 3; G['p'][n] = o; Bs.append(o)
    P, F, C = 环(); o = mesh('ring', P, F, pm, C); o.scale = (行星["土星"][1],) * 3; G['ring'] = o; Bs.append(o)
    # 地球上还亮着的城市灯
    r = np.random.default_rng(12); V, Q, N_ = [], [], 0; PE, _, CE = 球("地球", 300, 150)
    cand = np.flatnonzero((CE[:, 0] > CE[:, 2] * 1.1) & (PE[:, 1] < .5)); 
    for c in r.choice(cand, 34):
        for _ in range(16):
            q = PE[c] + r.normal(size=3) * .028; q = q / np.linalg.norm(q) * 1.025; t1 = np.cross(q, [0, 0, 1]); t1 /= np.linalg.norm(t1) + 1e-9; t2 = np.cross(q, t1); e = r.uniform(.0014, .0032); V += [q - t1 * e - t2 * e, q + t1 * e - t2 * e, q + t1 * e + t2 * e, q - t1 * e + t2 * e]; Q.append([N_, N_ + 1, N_ + 2, N_ + 3]); N_ += 4
    o = mesh('cityl', np.array(V), np.array(Q), glow('cityl', lin('#ffc070'), 5.)); o.scale = (100,) * 3; G['cl'] = o; Bs.append(o)
    LA = []; a = light('SUN', tuple(piv + np.array([-1000, -620, 760])), tuple(piv), 3.3, lin('#ffe6bd'), 2); a2 = light('SUN', tuple(piv + np.array([900, -700, -700])), tuple(piv), .9, lin('#ff9a7a'), 10); link(a, [mo], 'onlymoon'); link(a2, [mo], 'onlymoon2')
    c1 = light('POINT', tuple(piv + np.array([0, -520, 0])), (0, 0, 0), 3.4e7, lin('#ffe6bc'), 260); link(c1, CLD, 'clouds'); G['c1'] = c1; c2 = light('SUN', (0, -1000, -420), (0, 1500, 300), .55, lin('#ff7a5a'), 25); link(c2, CLD, 'clouds2'); c3 = light('SUN', tuple(piv), (0, 0, 0), .55, lin('#d8dcff'), 6); link(c3, A, 'cityonly'); G['c3'] = c3; LA += [c1, c2, c3]
    n1 = light('SUN', (-500, 300, 900), (0, 0, 0), 1.7, lin('#ffe2c0'), 12); n2 = light('SUN', (300, -800, -500), (0, 0, 0), .55, lin('#ff8a6a'), 30); link(n1, NEAR, 'near1'); link(n2, NEAR, 'near2')
    p1 = light('SUN', (-1000, -900, 760), (0, 0, 0), 3.4, lin('#ffe0b4'), 3); p2 = light('SUN', (1000, 300, -500), (0, 0, 0), 1.5, lin('#ff7a6a'), 14); p3 = light('SUN', (900, 500, 700), (0, 0, 0), .9, lin('#6a7cff'), 14); 土 = [G['p']["土星"], G['ring']]; p1.data.use_shadow = False; link(p1, [o for o in Bs if o not in 土], 'pl1')      # 行星之间不互相投影，不然火星和地球会突然黑一块
    p4 = light('SUN', (-1000, -900, 760), (0, 0, 0), 3.4, lin('#ffe0b4'), 3); link(p4, 土, 'pl4'); q = bpy.data.collections.new('pl4b'); [q.objects.link(o) for o in 土]; p4.light_linking.blocker_collection = q
    link(p2, Bs, 'pl2'); link(p3, Bs, 'pl3')
    G.update(CLD=CLD, NEAR=NEAR, NL=[n1, n2], A=A + CLD + LA, B=Bs + [p1, p2, p3, p4]); G['em'] = []
    for m in bpy.data.materials:
        if m.name in ('cityl',) or not m.node_tree: continue
        for q in m.node_tree.nodes:
            if q.type == 'EMISSION': G['em'].append((q, q.inputs[1].default_value))
    c = camera((0, -120, 34), (0, 1000, 200), 镜); c.data.clip_end = 60000; c.data.clip_start = .5; G['cam'] = c
def 月A(f):
    n = T.nod("月亮", f); return np.array([0, -120 + G['D'] - 60 * n, 34 + G['D'] * math.tan(math.radians(12.8 - 3.5 * n))])
def 摆(f):
    r = math.radians; n = T.nod("月亮", f); c, t = 机位(f); cam = G['cam']; cam.location = c; cam.rotation_euler = (math.pi / 2 + t, 0, 0); A = f < 换; mo = G['moon']
    cy = bpy.context.scene.cycles; G.setdefault('spp', cy.samples); cy.samples = G['spp'] if A else G['spp'] * 2      # 宇宙那半段很轻，多采一倍，球边更干净
    for o in G['A']: o.hide_render = not A
    for o in G['B']: o.hide_render = A
    mo.rotation_euler = (r(6 + 36 * n), r(-9), 0)
    if A:
        mo.location = 月A(f); mo.scale = (1,) * 3; G['c1'].location = mo.location + type(mo.location)((0, -520, 0))
        厚 = 1 - T.ramp("云散开", f)
        for i, o in enumerate(G['CLD']):
            o.location, o.rotation_euler = 云位(i, f); q = K[i][3] * K[i][2] / 2000 * (1 + (.45 * 厚 if K[i][1] > 5.5 else 0)); o.scale = (q if i % 2 else -q, q, q)
        a = f - 底帧; 灯 = 1 - .72 * sm(0, 1, n) * sm(0, 10, f - 580) + (.55 * math.exp(-((f - 底帧 - 24) / 9) ** 2))
        for q, e in G['em']: q.inputs[1].default_value = e * 灯
        G['c3'].data.energy = .55 * (1 - .45 * n)
        for i, o in enumerate(G['mt']): o.location = (0, 0, -3.5 * (i + 1) * n + (2.4 * (i + 1) * math.exp(-a / 8.) * math.sin(a * 1.25 - i * .7) if a > 0 else 0))
    else:
        mo.location = 月B - np.array([0, 0, 月BR * .5 * n]); mo.scale = (月BR / G['Rm'],) * 3
        for k, (p, R, tl, an, dz) in 行星.items():
            q = T.nod(k, f); fo = T.follow(k, f); o = G['p'][k]; o.location = (p[0], p[1] - R * .15 * q, p[2] - R * dz * q); o.rotation_euler = (r(6 + an * q), r(tl), 0)
            if k == "土星": G['ring'].location = o.location; G['ring'].rotation_euler = (r(6 + an * q - 8 * fo), r(tl + 6 * fo), 0)
            if k == "地球": G['cl'].location = o.location; G['cl'].rotation_euler = o.rotation_euler
    # 穿云：云从上往下扫过镜头
    u = (f - 换) / 9.; on = 609 <= f <= 640
    for o in G['NEAR'] + G['NL']: o.hide_render = not on
    if on:
        for i, (o, (x, y, d, sc, k)) in enumerate(zip(G['NEAR'], 穿)):
            yy = y - 2.0 - 9.5 * u * (1 + .10 * (i % 3)) - 3.0 * u * abs(u); dd = d * (1 + .25 * max(0, u)); xx = x * (1 + .15 * u); o.location = (c[0] + xx, c[1] + dd * math.cos(t) - yy * math.sin(t), c[2] + dd * math.sin(t) + yy * math.cos(t)); o.rotation_euler = (t, r((-1) ** i * 5), 0)
# ---------- 后期 ----------
_c = {}
def 银河图(n=1700):
    """一张银河盘：旋臂、尘埃带、粉色星云团、星点。"""
    if 'gal' in _c: return _c['gal']
    Y, X = np.mgrid[0:n, 0:n].astype(np.float32); X = X / n * 2 - 1; Y = Y / n * 2 - 1; R = np.hypot(X, Y) + 1e-4; th = np.arctan2(Y, X); fb = post.fbm(n, n, 51, 6, 6, 6); f2 = post.fbm(n, n, 52, 18, 18, 5); ph = th - np.log(R + .03) * 3.1 + (fb - .5) * 1.7
    arm = np.exp((np.cos(2 * ph) - 1) * 2.3) + .42 * np.exp((np.cos(2 * ph + 2.6) - 1) * 3.5); dust = np.exp((np.cos(2 * ph + .85) - 1) * 6) * post.sstep(.34, .56, f2) * post.sstep(.05, .16, R); fall = np.exp(-(R / .43) ** 1.7) * post.sstep(1., .80, R); I = (arm * (.45 + 1.1 * f2) + .10) * fall
    col = post.ramp(R, [(0, lin('#ffd49a')), (.14, lin('#ffb27c')), (.30, lin('#e07ab0')), (.5, lin('#7f78ec')), (.75, lin('#4a78e8')), (1, lin('#3050b0'))]); out = col * (I * 1.35)[..., None]; out *= (1 - .93 * dust)[..., None]; out += (np.exp(-(R / .075) ** 1.3) * 2.0)[..., None] * np.array(lin('#ffcf92')) + (np.exp(-(R / .24) ** 1.5) * .42)[..., None] * np.array(lin('#ff9a68'))
    r = np.random.default_rng(61); N = 260; kn = np.zeros((n, n), np.float32); rr = r.uniform(.14, .8, N); q = (r.integers(0, 2, N) * math.pi) + np.log(rr + .03) * 3.1 + r.normal(0, .16, N)
    for x, y, s in zip(rr * np.cos(q), rr * np.sin(q), r.uniform(1.5, 6, N)): cv2.circle(kn, (int((x + 1) * n / 2), int((y + 1) * n / 2)), int(s), float(r.uniform(.3, 1)), -1)
    out += cv2.GaussianBlur(kn, (0, 0), 3.5)[..., None] * np.array(lin('#ff6a9a')) * 1.6 * fall[..., None] ** .5
    N = 60000; rr = r.gamma(2.0, .17, N); q = r.integers(0, 2, N) * math.pi + np.log(rr + .03) * 3.1 + r.normal(0, .42, N); hz = r.normal(0, .016, N) * (1 + 3 * np.exp(-(rr / .12) ** 2)); b = r.random(N) ** 9 * 2.4 + .07; warm = np.exp(-rr / .25)[:, None]; sc = np.array([1.1, .78, .5]) * warm + np.array([.72, .85, 1.3]) * (1 - warm)
    _c['gal'] = (out.astype(np.float32), np.c_[rr * np.cos(q), rr * np.sin(q), hz], (sc * b[:, None]).astype(np.float32)); return _c['gal']
def 星空(h, w, f):
    """宇宙底：橙紫蓝的星云，星星往中间收，像一直在退。"""
    k = h / 1080
    if ('neb', h) not in _c:
        H, W_ = int(h * 1.5), int(w * 1.5); a = post.fbm(H, W_, 71, 5, 3, 7); b = post.fbm(H, W_, 72, 7, 4, 7); c = post.fbm(H, W_, 73, 11, 7, 7); y = np.linspace(0, 1, H)[:, None]
        N = np.zeros((H, W_, 3), np.float32) + np.array(lin('#0c1040')) * (.8 + .5 * y)[..., None]; N += (post.sstep(.42, .95, a) * .30)[..., None] * np.array(lin('#6a3aa8')); N += (post.sstep(.46, .9, b) * (.15 + .8 * y) * .34)[..., None] * np.array(lin('#e0605a')); N += (post.sstep(.5, .85, c) * post.sstep(.45, .8, b) * .30)[..., None] * np.array(lin('#ffa050')); N += (post.sstep(.5, .95, 1 - a) * .20)[..., None] * np.array(lin('#2a5ac8')); N *= (1 - .55 * post.sstep(.55, .75, c))[..., None]; _c[('neb', h)] = N.astype(np.float32)
    N = _c[('neb', h)]; H, W_ = N.shape[:2]; z = math.log(math.exp(S_(f)) / 165) / 3.8; s = 1.75 - .85 * z; s = max(s, .72); c, t = 机位(f); dy = (T.nod("银河", f)) * .03 * h; S = cv2.warpAffine(N, np.array([[s, 0, w / 2 - s * W_ / 2], [0, s, h / 2 - s * H / 2 + dy]], np.float32), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    r = np.random.default_rng(81); n = 2600; u = (r.random(n) + z * .85) % 1.; rad = .95 * np.exp(-2.5 * u) * 1.05; an = r.uniform(0, 6.283, n); br = r.random(n) ** 4 * np.clip(rad / .55, 0, 1) ** 2 * np.clip(u / .06, 0, 1) * np.clip((1 - u) / .2, 0, 1); px = w / 2 + rad * np.cos(an) * w * .62; py = h * .48 + rad * np.sin(an) * w * .62 + dy; st = 点画(h, w, px, py, (br[:, None] * np.array([[1., .92, .82], [.8, .9, 1.25]])[r.integers(0, 2, n)]).astype(np.float32)); return S + cv2.GaussianBlur(st, (0, 0), 1.05 * k + .15) * (13 * k * k + .5)
def 点画(h, w, px, py, col):
    """亚像素撒点，慢慢移动时不跳。"""
    o = np.zeros((h * w, 3), np.float32); x0 = np.floor(px).astype(int); y0 = np.floor(py).astype(int); fx = px - x0; fy = py - y0
    for dx, dy, wt in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
        X, Y = x0 + dx, y0 + dy; m = (X >= 0) & (X < w) & (Y >= 0) & (Y < h); i = Y[m] * w + X[m]
        for c in range(3): o[:, c] += np.bincount(i, col[m, c] * wt[m], h * w)
    return o.reshape(h, w, 3)
GS_ = PC([650, 664, 678, 692, 712], np.log([4.2, 2.1, 1.10, .80, .62])); GY_ = PC([650, 678, 712], [.30, .40, .42])
def 银河(h, w, f):
    a = sm(651, 684, f)
    if a <= 0: return 0.
    tex, P, C = 银河图(); n = tex.shape[0]; q = T.nod("银河", f); S = math.exp(GS_(f)) * w; inc = math.radians(71 - 25 * q); ro = math.radians(-13 + 5 * q); sp = math.radians(-(f - 650) * .28 + 25); cx, cy = w * .5, h * (GY_(f) + .125 * q); per = .32
    def pj(p):
        x = p[:, 0] * math.cos(sp) - p[:, 1] * math.sin(sp); y = p[:, 0] * math.sin(sp) + p[:, 1] * math.cos(sp); z = p[:, 2]; Yy = y * math.cos(inc) + z * math.sin(inc); d = 1 + per * (y * math.sin(inc) - z * math.cos(inc)); X = x / d; Yy = Yy / d; return cx + S * (X * math.cos(ro) - Yy * math.sin(ro)), cy - S * (X * math.sin(ro) + Yy * math.cos(ro))
    u = np.array([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]], float); X, Y = pj(u); H = cv2.getPerspectiveTransform(np.array([[0, 0], [n, 0], [n, n], [0, n]], np.float32), np.c_[X, Y].astype(np.float32)); O = cv2.warpPerspective(tex, H, (w, h), flags=cv2.INTER_AREA if S < n else cv2.INTER_LINEAR); X, Y = pj(P); k = h / 1080; O += cv2.GaussianBlur(点画(h, w, X, Y, C), (0, 0), .75 * k + .15) * (3.4 * k * k + .25)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); rr = ((xx - cx) / (S * .17)) ** 2 + ((yy - cy) / (S * .105)) ** 2; O += (np.exp(-np.sqrt(rr) * 1.7) * .55)[..., None] * np.array(lin('#ffc284'), np.float32); return O * a * .66
def 尘(im, f, n=50, amt=.10):
    h, w = im.shape[:2]; r = np.random.default_rng(5); o = np.zeros((h, w), np.float32); t = 时(f)
    for _ in range(n): x, y, q, vx, vy, b, p = r.uniform(0, 1), r.uniform(0, 1), r.uniform(.6, 4), r.uniform(-.0006, .0010), r.uniform(-.0011, .0002), r.uniform(.2, 1), r.uniform(0, 6); x = (x + vx * t + .004 * math.sin(t * .05 + p)) % 1.; y = (y + vy * t) % 1.; q *= h / 1080; cv2.circle(o, (int(x * w * 8), int(y * h * 8)), max(1, int(q * 8)), float(b / (q + 1) ** .8 * min(1, 12 * min(x, y, 1 - x, 1 - y))), -1, cv2.LINE_AA, 3)
    return im + cv2.GaussianBlur(o, (0, 0), 1.2 * h / 1080)[..., None] * np.array((1., .7, .45), np.float32) * amt
def 雾幕(im, f):
    """穿云时最密的几帧，补上云缝里的白。"""
    a = math.exp(-((f - 换 + .5) / 3.6) ** 2) * 1.06
    if a < .02: return im
    h, w = im.shape[:2]; Y = np.linspace(0, 1, h)[:, None]; n = post.fbm(h, w, 91, 3, 2, 4); m = np.clip(a * (.72 + .5 * n), 0, .97); c = post.ramp(Y + (n - .5) * .5, [(0, lin('#cdb4dc')), (.5, lin('#e6bcc4')), (1, lin('#d88a90'))]) * .80; return im * (1 - m[..., None]) + c * m[..., None]
def 后期(f, 图, 层):
    z, alpha = 层["深度"], 层["透明"]; h, w = z.shape; k = h / 1080; m = (1 - alpha)[..., None]; Y, X = np.mgrid[0:h, 0:w].astype(np.float32); y = Y / h; x = X / w; c, t = 机位(f)
    if f < 换:
        hor = .5 + math.tan(t) * 镜 / 36 * 16 / 9; back = -120 - c[1]; e = (hor - y) / hor
        S = post.ramp(e, [(-.2, lin('#ff9a60')), (0, lin('#ffa060')), (.09, lin('#e0686a')), (.22, lin('#94509a')), (.42, lin('#40409a')), (.7, lin('#1f2a78')), (1, lin('#121a54'))]) * .8
        r = np.random.default_rng(8); N = 520; px, py = r.random(N) * w, r.random(N) * h * .68; st = 点画(h, w, px, py, np.repeat((r.random(N) ** 2.5)[:, None], 3, 1).astype(np.float32)); S += cv2.GaussianBlur(st, (0, 0), 1.0 * k + .15) * (9 * k * k + .6) * post.sstep(.25, .6, e)[..., None] * np.array([.9, .95, 1.1])
        p = 月A(f); mx, my, md = 投(p, f); mr = G['Rm'] / md * 镜 / 36 * 16 / 9; rr = np.hypot((x - mx) * w / h, y - my); g = np.maximum(rr - mr, 0); S += (np.exp(-g / .10) * .26 + np.exp(-g / .28) * .12)[..., None] * np.array([1., .80, .56], np.float32)
        # near 里：614 帧起山全在地平线下，地平线以上的都是云，不按近景上雾
        sk = z > 40000; im = 图 + S.astype(np.float32) * m; d = np.where(sk, 0, z - back); near = (d < 1240) & ((f < 614) | (e < -.05 - .04 * (f - 614))); fo = np.where(near, 1 - np.exp(-np.maximum(d - 130, 0) / 620.), 0); fc = post.ramp(e, [(-.5, lin('#50406a')), (0, lin('#b86a78')), (.12, lin('#9a5c86')), (.4, lin('#5a4a96'))]) * .62; cl = z < 60; fo = np.where(cl, 0, fo)[..., None] * (1 - m); im = im * (1 - fo) + fc * fo
        f2 = np.where(~near & ~cl, .10 + .55 * post.sstep(.30, .02, e) + .35 * post.sstep(.11, .0, e), 0)[..., None]; 物 = im - S * m; im = S * m + 物 * (1 - f2) + S * (1 - m) * f2 * (.9 + .1 * post.sstep(.11, .0, e))[..., None]      # 贴着地平线全化进霞光，天和地之间不留硬线
        lz = np.log(np.maximum(np.where(sk, 60000, z), 1)).astype(np.float32); K3 = np.ones((3, 3), np.uint8); nr = near.astype(np.uint8); j = (((cv2.dilate(lz, K3) - cv2.erode(lz, K3)) > .06) | (cv2.dilate(nr, K3) != cv2.erode(nr, K3))).astype(np.float32); j = np.clip(cv2.GaussianBlur(j, (0, 0), .8 * k + .1) * 1.5, 0, 1)[..., None]; im = im.astype(np.float32); im = im * (1 - j) + cv2.GaussianBlur(im, (0, 0), .85 * k + .1) * j      # 前后景交界处的小台阶抹平
        zz = np.where(sk, 2600, d); coc = np.where(zz < 1000, np.clip((420 / np.maximum(zz, 1) - 1) * 2.2, 0, 9) + np.where(zz < 230, 2., .6), 0.) * k; coc = np.where(z < 60, 7 * k, coc); im = post.dof(im, coc.astype(np.float32), 9 * k); im = 尘(im, f); ex, la, th, ba = 1.12, (.008, .009, .026), 1.05, .26
    else:
        S = 星空(h, w, f); g = 银河(h, w, f); S = S * (1 - .35 * sm(655, 690, f)) + g
        # 大气：每个像素的视线离地心最近多远
        v = -(y - .5) / (镜 / 36 * 16 / 9); u = (x - .5) / (镜 / 36); dx, dy, dz = u, math.cos(t) - v * math.sin(t), math.sin(t) + v * math.cos(t); L = np.sqrt(dx * dx + dy * dy + dz * dz); E = np.array(G['p']["地球"].location) - c; tc = (dx * E[0] + dy * E[1] + dz * E[2]) / L; b = np.sqrt(np.maximum(E @ E - tc * tc, 0)) / 101.; sun = np.clip(.62 - .5 * u / .45 * min(1, 400 / np.linalg.norm(E)) + .0, .25, 1.1)
        o_ = np.maximum(b - 1, 0); air = (np.exp(-o_ / .025) * .62 + np.exp(-o_ / .09) * .30) * sun; S = S * (1 - np.clip(air * .5, 0, .8))[..., None] + air[..., None] * np.array([.22, .52, 1.25], np.float32) + (np.exp(-o_ / .012) * .35 * sun)[..., None] * np.array([1., .75, .6], np.float32)
        im = 图 + S.astype(np.float32) * m; hit = (np.abs(z * L * 0 + z - (tc - 0)) < 140) & (b < 1.03) & (z > 40); ri = np.where(hit, np.clip(b, 0, 1) ** 9 * .75 * sun, 0) * (1 - m[..., 0]); im = im * (1 - ri * .5)[..., None] + ri[..., None] * np.array([.20, .46, 1.05], np.float32)
        mx, my, md = 投(np.array(G['moon'].location), f); mr = 月BR / md * 镜 / 36 * 16 / 9; rr = np.hypot((x - mx) * w / h, y - my); g = np.maximum(rr - mr, 0); im += ((np.exp(-g / (mr * .4)) * .20) * (rr > mr) )[..., None] * np.array([1., .80, .56], np.float32) * m
        if f < 642: im = post.dof(im, np.where(z < 40, 7 * k, 0).astype(np.float32), 9 * k)
        ex, la, th, ba = 1.12, (.008, .009, .026), 1.05, .30
    im = 雾幕(im, f); im = post.bloom(im.astype(np.float32), th, ba, k); return post.finish(post.tone(im, ex, 1.12, la), f)
