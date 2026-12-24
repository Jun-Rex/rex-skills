"""路世界的表演，0 到 395 帧：站着、刨地、蓄力、冲出去、跑过四季、绊倒看灯、爬起来、雪里硬撑。
整段先用 gait.plan 从头走到尾（站着的时候蹄子本来就钉在地上），手工表演叠在上面，所以交界处不会跳。
act() 返回 dict(contacts, lamp=(396,4,4), res, R, 灯, 铃, poses)。"""
import bpy, json, os, sys
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
import lib, rig, gait, shots, dir_c as C

F = np.arange(-1, 397)                      # 首尾各多一帧
sm = lambda a, b, x: float(gait.sm(a, b, x))
def K(*k):
    k = np.array(k, float); g = PchipInterpolator(k[:, 0], k[:, 1]); return lambda f: float(g(np.clip(f, k[0, 0], k[-1, 0])))
def bump(f, a, b, c, d): return sm(a, b, f) * (1 - sm(c, d, f))

# ---------- 跑 ----------
def style_of(f):
    s = gait.blend(shots.season(float(shots.run_x(f)))); t = sm(326, 350, f)
    return gait.mix(s, gait.HORSE['雪'], t * .85) if t > 0 else s

class 马骨(rig.Rig):
    """腿快跟身体一条线的时候（趴下前伸、蓄力后蹬），原来的算法会让腿绕自己拧半圈。p 里有 flat（前腿）flatH（后腿）就换一个参考方向重算，平时的弯法不变。"""
    def solve(s, p):
        out = super().solve(p); fw = out['body'][:3, 0]
        if 'flat' not in p: return out
        for n in rig.LEGS:
            fo = n[0] == 'F'; ref = fw + np.array([0, 0, .95 * p['flat'] if fo else -p['flatH']]); bd = 1 if fo else -1
            top, ank = out[n + '_up'][:3, 3], out[n + '_hoof'][:3, 3]; la, lb = s.leg[n]; v = ank - top; d = np.linalg.norm(v); u = v / max(d, 1e-6); de = max(min(d, (la + lb) * .97), abs(la - lb) + 1e-3)
            ca = np.clip((la * la + de * de - lb * lb) / (2 * la * de), -1, 1); t = ref - u * (ref @ u); t /= max(np.linalg.norm(t), 1e-6); knee = top + (u * ca + t * bd * np.sqrt(1 - ca * ca)) * la * (d / de); side = np.cross(t, u)
            for b, q, now, rest in (('_up', top, knee - top, s.rest[n + '_lo'] - s.rest[n + '_up']), ('_lo', knee, ank - knee, s.rest[n + '_hoof'] - s.rest[n + '_lo'])):
                f = lambda z, y: (lambda z, x: np.stack([x, np.cross(z, x), z], -1))(z / np.linalg.norm(z), C.nrm(np.cross(y, z)))
                out[n + b] = rig.mat(f(now, side) @ f(rest, np.array([0, -1., 0]) if np.cross([1, 0, 0], rest)[1] < 0 else np.array([0, 1., 0])).T @ np.diag([1, 1, np.linalg.norm(now) / np.linalg.norm(rest)]), q)
        return out

# ---------- 开头：叠加量 ----------
PAW = [(13, 28), (28, 43)]
Z0 = K((-1, 0), (12, 0), (18, .015), (24, -.035), (30, .015), (38, -.040), (44, .02), (49, .03), (55, -.07), (59, -.085), (66, .035), (70, .025), (76, 0))
P0 = K((-1, 0), (12, 0), (18, .05), (25, -.07), (31, .05), (39, -.08), (45, .06), (50, .06), (56, .03), (60, .04), (65, .17), (70, .02), (76, 0))
X0 = K((-1, 0), (12, 0), (18, -.03), (25, .04), (31, -.03), (39, .045), (46, 0), (54, -.03), (60, -.03), (66, .04), (76, 0))
SQ = K((-1, 1), (47, 1), (50, 1.03), (57, .87), (60, .86), (65, 1.05), (70, .98), (76, 1))
ST = K((-1, 1), (47, 1), (57, .95), (60, .93), (64, 1.13), (70, 1.05), (76, 1))
BD = K((-1, 0), (48, 0), (58, .30), (60, .32), (65, -.20), (76, 0))
NK = K((-1, .06), (12, .06), (18, .10), (25, -.20), (31, .06), (39, -.22), (45, .26), (50, .24), (57, -.20), (60, -.24), (65, .08), (76, 0))
HD = K((-1, .02), (12, .02), (25, -.12), (31, .02), (39, -.12), (45, .16), (50, .14), (57, .04), (65, .06), (76, 0))
YW = K((-1, -.24), (12, -.24), (25, -.12), (39, -.12), (45, -.26), (51, -.22), (58, -.05), (70, 0))
RL = K((-1, 0), (3, .06), (12, .05), (20, -.04), (40, -.03), (46, .06), (56, 0), (70, 0))

# ---------- 摔倒：整身换成手工姿势 ----------
WB = lambda f: sm(288, 295, f) * (1 - sm(321, 331, f))
DROP = K((286, 0), (290, .25), (295, 1), (298, .90), (301, 1), (317, 1), (321, .86), (327, .10), (331, 0))
FP = K((286, 0), (291, -.30), (296, -.60), (299, -.56), (304, -.34), (309, -.30), (318, -.30), (323, .02), (328, .04), (332, 0))
FN = K((286, -.1), (291, .10), (296, .72), (300, .62), (306, .40), (311, .30), (318, .42), (326, .10), (332, -.1))
FH = K((286, 0), (292, .12), (297, .28), (302, .16), (307, -.10), (311, -.16), (317, -.10), (320, .16), (326, .05), (332, 0))
FY = K((286, 0), (303, 0), (308, -.34), (317, -.36), (322, -.20), (330, 0))
FR_ = K((286, 0), (296, -.05), (303, 0), (308, .30), (313, .20), (317, .30), (321, .05), (330, 0))
FSQ = K((286, 1), (293, 1.04), (296, .84), (299, 1.04), (303, .97), (308, 1), (332, 1))
WF = lambda f: sm(290, 296, f) * (1 - sm(320, 326.5, f))          # 前腿往前趴
WH = lambda f: sm(292, 297, f) * (1 - sm(299, 304, f))            # 后腿被掀起来

def swing(R, P, lim=.33):
    """灯笼怎么晃。往后甩到下巴底下就软软地挡住，不穿进脸里。"""
    out = []
    for q in gait.lamp(R, P, .30):
        d = q @ [0, 0, -1.]; a = np.arctan2(-d[0], -d[2]); a = lim * np.tanh(a / lim) if a > 0 else a; h = np.hypot(d[0], d[2]); out.append(rig.turn(np.array([0, 0, -1.]), np.array([-np.sin(a) * h, d[1], -np.cos(a) * h])))
    return np.array(out)

def low(M, rest, c, r):
    """椭球在骨头姿势下的最低点。"""
    return rig.tr(M, np.subtract(c, rest))[2] - np.linalg.norm((M[:3, :3] @ np.diag(r))[2])

BLINK = [8, 33, 51, 82, 112, 141, 173, 201, 236, 266, 283, 305, 325, 345, 361, 377, 391]
def blink(f): return max(float(np.interp(f - b, [-2, 0, 1, 4], [0, 1, 1, 0])) for b in BLINK)

def face(f, w, p):
    run = sm(58, 70, f); t = f / 24; pant = .5 + .5 * np.sin(2 * np.pi * t * 2.35)
    a = dict(blinkL=0, happy=0, worry=0, brave=0, smile=0, open=0, puff=0, gazex=.35, gazez=0.)
    s, r, m, q, x = (w[k] * run for k in ('春', '雨', '麦', '秋', '雪')); x = max(x, sm(334, 352, f)); q = min(q, 1 - x)
    a['smile'] = .55 * s + 1. * m + .15 * q; a['brave'] = .35 * s + .55 * r + .25 * q; a['happy'] = .72 * m + .15 * s
    a['open'] = .30 * s + .58 * m + (.18 + .30 * pant) * q + (.22 + .38 * pant) * x + .05 * r
    a['blinkL'] = .42 * r + .12 * q + .35 * x; a['worry'] = .12 * r + .30 * x + .10 * q; a['gazez'] = -.25 * r - .25 * x
    if f < 76:                                                      # 站着神气、刨地时往下瞄一眼、蓄力咬牙
        u = 1 - sm(66, 76, f); g = bump(f, 14, 18, 38, 42); pr = bump(f, 41, 46, 50, 54); ch = bump(f, 50, 56, 62, 70)
        a['smile'] = max(a['smile'], (.5 + .35 * pr) * u); a['brave'] = max(a['brave'], (.25 * g + .35 * pr + .9 * ch) * u); a['gazez'] -= .45 * g; a['happy'] = max(a['happy'], .28 * pr); a['puff'] = .55 * ch
    k = WB(f)
    if k > 0:
        hit = bump(f, 291, 294, 301, 305); look = bump(f, 304, 307.5, 317, 319.5); ok = bump(f, 317, 319.5, 326, 332)
        z = dict(blinkL=.85 * hit, happy=.88 * ok, worry=.6 * hit + 1. * look, brave=0, smile=.95 * ok, open=.10 * hit + .22 * look + .35 * ok, puff=0, gazex=.9 * look, gazez=-1.1 * look)
        for n in a: a[n] += (z[n] - a[n]) * k
        a['wide'] = look
    b = blink(f) * (1 - bump(f, 306, 308, 316, 318)); a['blinkL'] = max(a['blinkL'], b) if a['happy'] < .5 else a['blinkL']
    a.pop('wide', None); a['blinkL'] = min(a['blinkL'], 1 - a['happy']); a['blinkR'] = a['blinkL']
    return {n: float(v) for n, v in a.items()}

def overlay(R, i, f, p):
    root = R.root; w = shots.season(float(shots.run_x(f)))
    if f < 76:
        k = 1 - sm(62, 76, f)
        p['pos'] = p['pos'] + [X0(f), 0, Z0(f)]; p['rot'][0] += P0(f); p['stretch'] *= ST(f); p['squash'] *= SQ(f); p['bend'] += BD(f)
        p['neck'][0] += NK(f); p['head'][0] += HD(f); p['head'][1] += YW(f); p['neck'][1] += .35 * YW(f); p['head'][2] += RL(f); p['breath'] += .022 * np.sin(2 * np.pi * f / 26) * k
        e = .55 * bump(f, 3, 4.5, 5.5, 8) * np.cos(f * 1.6) + .45 * bump(f, 20, 22, 23, 26); p['ears'][1][0] += e - .30 * k + .75 * bump(f, 50, 56, 63, 70); p['ears'][0][0] += .35 * bump(f, 6, 8, 9, 12) - .30 * k + .75 * bump(f, 50, 56, 63, 70)
        for a, b in PAW:                                             # 抬起往前，落下，往后扒
            s = (f - a) / (b - a)
            if 0 < s < 1:
                last = b == PAW[-1][1]; end = 0. if last else -.05
                dx = float(np.interp(s, [0, .30, .42, .78, 1], [0 if a == PAW[0][0] else -.05, .20, .17, -.17, end])); dz = K((0, 0 if a == PAW[0][0] else .05), (.24, .19), (.42, 0), (.76, 0), (.88, .07), (1, 0 if last else .05))(s)
                p['foot']['FR'] = p['foot']['FR'] + [dx, 0, dz]; p['hoof']['FR'] += K((0, -.2), (.22, -.75), (.42, .15), (.55, -.30), (.78, -.55), (1, 0 if last else -.2))(s)
                p['rot'][2] -= .045 * np.sin(np.pi * s); p['pos'] = p['pos'] + [0, .02 * np.sin(np.pi * s), 0]
    k = WB(f)
    if k > 0:
        L = lambda a, b: a + (b - a) * k
        p['rot'] = [L(p['rot'][0], FP(f)), L(p['rot'][1], -.05), L(p['rot'][2], .03 * np.sin(f * .5))]; p['squash'] = L(p['squash'], FSQ(f)); p['stretch'] = L(p['stretch'], 2 - FSQ(f)); p['bend'] = L(p['bend'], -.10 * DROP(f))
        p['neck'] = [L(p['neck'][0], FN(f)), L(p['neck'][1], .4 * FY(f)), L(p['neck'][2], 0)]; p['head'] = [L(p['head'][0], FH(f)), L(p['head'][1], FY(f)), L(p['head'][2], FR_(f))]
        p['breath'] = L(p['breath'], 1 + .045 * np.sin(2 * np.pi * (f - 306) / 9) * sm(302, 308, f)); perk = bump(f, 304, 307, 318, 322)
        for e in (0, 1): p['ears'][e] = [L(p['ears'][e][0], .9 * (1 - perk) - .35 * perk), L(p['ears'][e][1], .25)]
        q = dict(p, pos=np.array([p['pos'][0], 0, root[2]])); o = R.solve(q)
        zc = root[2] - min(low(o['chest'], R.rest['chest'], (.26, 0, .625), (.265, .235, .255)), low(o['chest'], R.rest['chest'], (.05, 0, .60), (.32, .225, .225)), low(o['hip'], R.rest['hip'], (-.175, 0, .62), (.28, .25, .262))) - .008
        p['pos'] = np.array([p['pos'][0], p['pos'][1], L(p['pos'][2], root[2] + (min(zc, root[2]) - root[2]) * DROP(f))])
    a = WF(f); bx = p['pos'][0]; p['flat'], p['flatH'] = max(a, .35), .4
    if a > 0:
        for n, dx, y in (('FL', .79, .29), ('FR', .74, -.31)):
            arc = .10 * np.sin(np.pi * np.clip((f - 320) / 6.5, 0, 1)) * (1 if n == 'FR' else .8)
            t = np.array([bx + dx, y, .030]); p['foot'][n] = p['foot'][n] * (1 - a) + t * a + [0, 0, arc]; p['hoof'][n] = p['hoof'][n] * (1 - a) + 1.15 * a
    a = WH(f)
    if a > 0:
        for n, dx, y in (('HL', -.62, .16), ('HR', -.68, -.17)):
            p['foot'][n] = p['foot'][n] * (1 - a) + np.array([bx + dx, y, .19]) * a; p['hoof'][n] = p['hoof'][n] * (1 - a) - 1.0 * a
    a = bump(f, 322, 325, 330, 336)                                  # 抖一抖，把土甩掉
    if a > 0:
        s = np.sin(2 * np.pi * (f - 322) / 4.4); s2 = np.sin(2 * np.pi * (f - 323) / 4.4)
        p['rot'][2] += .13 * a * s; p['head'][2] -= .20 * a * s2; p['neck'][2] -= .08 * a * s; p['ears'][0][1] += .5 * a * abs(s2); p['ears'][1][1] += .5 * a * abs(s)
    a = max(w['雪'], sm(336, 356, f)) if f > 330 else 0.
    if a > 0: p['head'][1] -= .16 * a; p['neck'][1] -= .06 * a; p['head'][0] += .10 * a                # 雪里脸稍微偏向镜头，看得见它累
    if 76 <= f < 288:
        a = sm(76, 90, f) * (1 - sm(278, 288, f)); p['head'][1] -= .14 * a * (1 - .3 * w['雨']); p['head'][2] += .05 * a * w['麦'] * np.sin(f * .13)
    p['face'] = face(f, w, p); return p

# ---------- 身上的泥和雪 ----------
def patches(R, objs, F):
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    V, T, W = [], [], []; base = 0
    for o in objs[:3]:
        v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', v); V.append(v.reshape(-1, 3)); T += [[i + base for i in q.vertices] for q in o.data.polygons]; base += len(o.data.vertices)
        nm = [g.name for g in o.vertex_groups]; W += [[(nm[g.group], g.weight) for g in q.groups] for q in o.data.vertices]
    V = np.concatenate(V); bvh = BVHTree.FromPolygons([Vector(v) for v in V], T)
    def make(name, spots, mat, thick):
        g = np.random.default_rng(5); vs, ks, fs, ws, own = [], [], [], [], []; n, m = 24, 5; at = 0
        for j, (o, d, r, fr) in enumerate(spots):
            h = bvh.ray_cast(Vector(o), Vector(d).normalized())
            if h[0] is None: continue
            c, N = np.array(h[0]), np.array(h[1]); N = N if N @ np.array(d) < 0 else -N; X = C.nrm(np.cross(N, [.3, .2, .9])); Y = np.cross(N, X); a0, a1 = g.uniform(0, 6.28, 2); pts = [(0., 0.)] + [(i / m, k / n * 2 * np.pi) for i in range(1, m + 1) for k in range(n)]
            for u, t in pts:
                rr = r * u * (1 + .17 * np.sin(2 * t + a0) + .11 * np.sin(3 * t + a1) + .05 * np.sin(5 * t + a0)); q = bvh.find_nearest(Vector(c + (X * np.cos(t) + Y * np.sin(t)) * rr)); P, M = np.array(q[0]), np.array(q[1]); M = M if M @ N > 0 else -M
                full = P + M * (thick * r * np.sqrt(max(1 - u ** 2.4, 0)) + (.0015 if u < .99 else -.002)); vs.append(c - N * .012 + (P - c) * .02); ks.append(full); own.append(j)
                ws.append(W[min(T[h[2]], key=lambda i: ((V[i] - c) ** 2).sum())])
            fs += [[at, at + 1 + k, at + 1 + (k + 1) % n] for k in range(n)] + [[at + 1 + (i - 1) * n + k, at + 1 + i * n + k, at + 1 + i * n + (k + 1) % n, at + 1 + (i - 1) * n + (k + 1) % n] for i in range(1, m) for k in range(n)]; at += len(pts)
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in vs], [], fs); me.shade_smooth(); me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
        import bmesh
        ks = np.array(ks); vs = np.array(vs); own = np.array(own); o.shape_key_add(name='基'); grp = {}
        for j, s in enumerate(spots):
            if not (own == j).any(): continue
            k = o.shape_key_add(name=f'{j}'); co = vs.copy(); co[own == j] = ks[own == j]; k.data.foreach_set('co', co.ravel()); k.slider_max = 2
            t = np.clip((F - s[3]) / 5, 0, 1); lib.fcurve(me.shape_keys, f'key_blocks["{j}"].value', -1, F, t * t * (3 - 2 * t) + .22 * np.sin(np.pi * t) * (t < 1))
        for i, q in enumerate(ws):
            for b, x in q: grp.setdefault(b, []).append((i, x))
        for b, q in grp.items():
            vg = o.vertex_groups.new(name=b)
            for i, x in q: vg.add([i], x, 'REPLACE')
        lib.attach(o, R.arm); return o
    J = R.J; y = -1.2; S = lambda x, z, r, f: ((x, y, z), (0, 1, 0), r, f); fx, hx = J['FR']['foot'][0], J['HR']['foot'][0]
    mud = [S(hx, .17, .040, 160), S(fx + .02, .20, .033, 163), S(-.08, .43, .056, 167), S(fx, .33, .036, 171), S(-.29, .47, .048, 176), S(.14, .41, .042, 184), S(hx - .03, .31, .026, 192),
           S(-.01, .50, .016, 168), S(-.17, .49, .014, 169), S(.21, .47, .015, 186), S(-.22, .54, .013, 178), S(.07, .47, .012, 188), S(fx - .04, .27, .012, 172), S(hx + .05, .25, .013, 162),
           ((fx, 0, .22), (0, 1, 0), .034, 166), ((hx, 0, .20), (0, 1, 0), .034, 170),
           S(.40, .50, .060, 296), S(.27, .56, .040, 297), S(.45, .60, .018, 297), S(.80, .93, .026, 297), S(.74, .90, .011, 298), S(.62, 1.00, .018, 298), S(fx + .03, .26, .034, 297), S(.33, .66, .015, 299)]
    D = lambda x, yy, r, f: ((x, yy, 2.2), (0, 0, -1), r, f)
    snow = [D(-.20, -.06, .098, 350), D(.03, -.05, .080, 355), D(-.33, -.03, .068, 361), D(-.08, -.14, .056, 366), D(.12, -.10, .042, 372), D(-.25, -.16, .042, 380), D(.50, -.03, .060, 353), D(.60, -.05, .046, 363), D(.41, -.02, .048, 374), D(.76, -.01, .036, 358), D(.86, -.03, .030, 369), S(-.28, .70, .030, 385)]
    return [make('身上的泥', mud, lib.soft('泥', '#6b4631', .5), .30), make('身上的雪', snow, lib.soft('身上雪', '#f4f7ff', .6, emit=.06), .62)]

# ---------- 全部 ----------
def act():
    R = 马骨('马', C.horse_joints()); objs = C.build_horse(R); lan = C.build_lantern(); bell = C.build_bell()
    P, con = gait.plan(F, shots.run_x, style_of, R, jumps=[(shots.PUDDLE_X, .40, .30)])
    P = [overlay(R, i, float(f), p) for i, (f, p) in enumerate(zip(F, P))]
    # 灯笼：离地太近就把脖子抬一点，抬多少先抹平，免得一抽一抽
    down = np.array([0, 0, -C.LAN_H])
    for _ in range(3):
        rot = swing(R, P); m = np.array([R.solve(p)['mouth'][:3, 3] for p in P]); bot = m[:, 2] + (rot @ down)[:, 2]; d = np.maximum(.10 - bot, 0)
        if d.max() < .004: break
        d = gaussian_filter1d(maximum_filter1d(d, 9), 3.)
        for p, e in zip(P, d): p['neck'][0] += float(e) / .75; p['head'][0] += .15 * float(e)
    R.springs(P, wind=lambda j: (lambda w: np.array([-(9 * w['雨'] + 6 * w['雪']) * (1 + .35 * np.sin(j * .7)), 0, 0]))(shots.season(float(shots.run_x(F[j])))))
    res = R.bake(F, P); lib.bake_faces(objs, F, P)
    rot = swing(R, P); L = np.tile(np.eye(4), (len(F), 1, 1)); L[:, :3, :3] = rot; L[:, :3, 3] = [r['mouth'][:3, 3] for r in res]; lib.bake_object(lan, F, L)
    b = np.array([r['bell'] for r in res]); m = b[:, :3, 3]; q = gaussian_filter1d(m, 4., axis=0, mode='nearest'); br = rig.pendulum(q * [.2, .2, 1] + (m - q) * .4, .16, damp=3.5); B = b.copy()
    for i in range(len(F)):
        c = b[i, :3, :3]; e = c.T @ (br[i] @ [0, 0, -1.]); e[0] = max(e[0], -.03); e /= np.linalg.norm(e)
        for _ in range(40):                                          # 趴下的时候铃铛别插进地里
            if b[i, 2, 3] + (c @ e)[2] * .07 > .06: break
            e = e + [.08, 0, .03]; e /= np.linalg.norm(e)
        B[i, :3, 3] += c[:, 0] * .014; B[i, :3, :3] = c @ rig.turn(np.array([0, 0, -1.]), e)
    lib.bake_object(bell, F, B); patches(R, objs, F)
    # 声音要的点
    gnd = dict(春='草', 雨='水', 麦='麦', 秋='叶', 雪='雪'); g = lambda x: gnd[max(shots.season(x).items(), key=lambda t: t[1])[0]]
    con = [c for c in con if c[0] >= 0 and not (291 < c[0] < 322) and c[0] > 44]; hop = min([c[0] for c in con if c[1][0] == 'F' and c[2] > shots.PUDDLE_X + .2], default=170.)
    ev = [[round(c[0], 2), '马', round(c[5], 3), g(c[2])] for c in con] + [[round(a + .42 * (e - a), 2), '马', .45, '草'] for a, e in PAW] + [[325., '马', .5, '叶'], [326.5, '马', .5, '叶']]
    ring = [[e[0], round(min(.25 + .6 * e[2], 1), 3)] for e in ev if e[2] > .4] + [[295., .9], [299., .5]] + [[322 + 2.2 * i, .7 - .07 * i] for i in range(6)]
    os.makedirs(lib.SCENE, exist_ok=True)
    json.dump({'蹄': sorted(ev), '铃': sorted(ring), '别的': {'水花': round(hop, 2), '摔': 295, '喘': [308, 317] + list(range(342, 396, 10))}}, open(lib.SCENE + '/ev_run.json', 'w'), ensure_ascii=False)
    return dict(contacts=con, slide=(295, 304), lamp=L[1:397], res=res[1:397], R=R, 灯=lan, 铃=bell, poses=P[1:397], horse=objs)
