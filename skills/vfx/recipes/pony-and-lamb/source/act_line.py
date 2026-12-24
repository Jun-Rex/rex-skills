"""线世界的表演，396 到 911 帧。act() 建小马、小羊、灯笼、铃铛并全部烘好。
act() 返回：contacts_lamb contacts_horse [(帧,腿,x,y,z,力度)]，lamp (516,4,4) 从 396 起（原点是嘴叼的横杆，灯心在往下 .295 处），lamb_xy {帧:(x,y)}，horse lamb 两个 Rig，
  horse_objs lamb_objs lantern（灯泡是 lantern.children[0]） bells ring。物体已经全部烘好 395 到 912 帧，场景里直接用。"""
import sys, json, os, copy, time
import bpy, numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.optimize import least_squares
import lib, rig, gait, dir_c as C
from rig import LEGS, Rz
F0, F1 = 395, 912
CUTS = [(395, 450), (450, 534), (534, 582), (582, 624), (624, 684), (684, 913)]
PI = np.pi; sm = gait.sm
LX = -1.25                                                   # 灯放在地上的位置
FN = ('blinkL', 'blinkR', 'happy', 'worry', 'brave', 'smile', 'open', 'puff', 'gazex', 'gazez')
DEF = dict(x=0., y=0., z=0., pitch=0., yaw=0., roll=0., sq=1., st=1., br=1., bend=0., nk=0., nky=0., nkr=0., hd=0., hdy=0., hdr=0., e=0., s=0., droop=0., **{k: 0. for k in FN})

def seq(keys, base=None):
    """[(帧, {参数})]，没写的沿用上一个；blink 一次写两只眼。返回 f -> 参数字典。"""
    cur = dict(DEF, **(base or {})); T, V = [], []
    for f, k in keys:
        k = dict(k); b = k.pop('blink', None)
        if b is not None: cur['blinkL'] = cur['blinkR'] = b
        cur.update(k); T.append(f); V.append(dict(cur))
    if len(T) == 1: return lambda f: dict(V[0])
    P = {n: PchipInterpolator(T, [v[n] for v in V]) for n in cur}
    return lambda f: {n: float(p(np.clip(f, T[0], T[-1]))) for n, p in P.items()}

def make(R, a, feet=None, hoof=None, hyaw=None):
    p = R.pose(rot=[a['pitch'], a['yaw'], a['roll']], squash=a['sq'], stretch=a['st'], breath=a['br'], bend=a['bend'], neck=[a['nk'], a['nky'], a['nkr']], head=[a['hd'], a['hdy'], a['hdr']],
               ears=[[a['e'], a['s']], [a['e'], a['s']]], droop=a['droop'], face={k: a[k] for k in FN})
    p['pos'] = np.array([a['x'], a['y'], R.root[2] + a['z']])
    for n in LEGS:
        p['foot'][n] = np.array(feet[n], float) if feet else Rz(a['yaw']) @ np.array(R.J[n]['foot'], float) + [a['x'], a['y'], 0]
    if hoof: p['hoof'].update(hoof)
    p['hyaw'] = dict(hyaw) if hyaw else {}
    return p

def ik(R, a, target, x=0., reg=.05):
    """改脖子和头的俯仰，让嘴够到 target；x 大于 0 时身子也可以往前往后挪一点。"""
    a = dict(a); u0 = np.array([a['nk'], a['hd'], a['x']]); t = np.asarray(target, float)
    def r(u):
        b = dict(a, nk=u[0], hd=u[1], x=u[2] if x else a['x']); m = R.solve(make(R, b))['mouth'][:3, 3]
        return np.r_[(m - t)[[0, 2]] * 20, reg * (u[:2] - u0[:2]), (u[2] - u0[2]) / max(x, 1e-3) * .2 if x else 0.]
    u = least_squares(r, u0, max_nfev=60).x; a['nk'], a['hd'] = float(u[0]), float(u[1])
    if x: a['x'] = float(u[2])
    return a

def mixp(a, b, t):
    """两个姿势按 t 混，蹄子用 a 的。"""
    if t <= 0: return a
    p = copy.deepcopy(a); g = lambda u, v: np.asarray(u, float) * (1 - t) + np.asarray(v, float) * t
    for k in ('pos', 'rot', 'neck', 'head', 'ears'): p[k] = g(a[k], b[k]) if k == 'pos' else g(a[k], b[k]).tolist()
    for k in ('stretch', 'squash', 'breath', 'bend', 'droop'): p[k] = float(g(a[k], b[k]))
    p['face'] = {k: float(g(a['face'].get(k, 0.), b['face'].get(k, 0.))) for k in FN}; return p

class Feet:
    """蹄子迈步表。step(腿, 起, 落, 新位置, 抬高, 新朝向)。"""
    def __init__(s, start, yaw=0.): s.a = {n: [(-1e9, -1e9, np.array(start[n], float), 0., yaw)] for n in LEGS}
    def step(s, n, f0, f1, p, h=.05, yaw=None): s.a[n].append((f0, f1, np.array(p, float), h, s.a[n][-1][4] if yaw is None else yaw))
    def at(s, f):
        P, H, Y = {}, {}, {}
        for n in LEGS:
            L = s.a[n]; i = max(k for k in range(len(L)) if L[k][0] <= f); q = L[i]; P[n], H[n], Y[n] = q[2].copy(), 0., q[4]
            if f < q[1] and i:
                o = L[i - 1]; t = (f - q[0]) / (q[1] - q[0]); e = t * t * (3 - 2 * t); P[n] = o[2] + (q[2] - o[2]) * e + [0, 0, q[3] * np.sin(PI * t)]; H[n] = -.7 * np.sin(PI * t) * (1 - t); Y[n] = o[4] + (q[4] - o[4]) * e
        return P, H, Y
def around(R, x, y, yaw, k=1., w=1.): return {n: Rz(yaw) @ (np.array(R.J[n]['foot'], float) * [k, w, 1]) + [x, y, 0] for n in LEGS}

# ---------- 小羊跑远的路 ----------
_s = np.linspace(-2, 30, 3201); _th = .84 * sm(.6, 5.0, _s); _dx = np.cumsum(np.cos(_th)) * .01; _dy = np.cumsum(np.sin(_th)) * .01
_i0 = int(np.argmin(np.abs(_s))); _cx, _cy = _dx - _dx[_i0] + 1.10, _dy - _dy[_i0]
def curve(s, off=0.):
    x, y, t = np.interp(s, _s, _cx), np.interp(s, _s, _cy), np.interp(s, _s, _th); return np.array([x - np.sin(t) * off, y + np.cos(t) * off]), float(t)
S_OF = PchipInterpolator([650, 664, 672, 684, 720, 780, 850, 911, 914], [0, 0, .25, .95, 2.5, 6.0, 11.1, 16.2, 16.46])

def lamb_run(R):
    fr = list(range(664, F1 + 1)); P, con = gait.plan(fr, lambda f: S_OF(np.clip(f, 650, 914)), lambda f: dict(gait.lamb((f - 664) / 156), neck=.16, head=.02), R, seed=5)
    for p in P:
        s = p['pos'][0]; (q, t) = curve(s, p['pos'][1]); p['pos'][:2] = q; p['rot'][1] += t
        for n in LEGS: f = p['foot'][n]; q, tf = curve(f[0], f[1]); p['foot'][n] = np.array([q[0], q[1], f[2]]); p['hyaw'][n] = p['hyaw'].get(n, 0.) + tf
    con = [(c[0], c[1], *map(float, curve(c[2], c[3])[0]), c[4], c[5]) for c in con]
    for f, p in zip(fr, P):
        b = max(0., 1 - abs((f - 664) % 53 - 40) / 2.); w = float(sm(690, 720, f)); p['face'] = dict(open=.45 - .1 * w, smile=.9, happy=.55 * w * (1 - b), blinkL=b - .10 * (1 - w), blinkR=b - .10 * (1 - w), gazez=.25 * (1 - w), worry=0.)
    return dict(zip(fr, P)), con

# ---------- 小羊 ----------
def lamb_act(R):
    P = {}; con = []; shiver = lambda f, k: (.005 * k * np.sin(2 * PI * f / 3 + .4), .010 * k * np.sin(2 * PI * f / 3 + 1.5))
    def run(a, b, fn, feet, k=lambda f: 0.):
        for f in range(a, b):
            q = fn(f); dx, dr = shiver(f, k(f)); q['x'] += dx * .7; q['z'] += dx * .4; q['roll'] += dr; q['hdr'] -= dr * .8; q['s'] += dr * 3
            P[f] = make(R, q, *feet.at(f))
    small = dict(z=-.055, bend=.32, sq=.96, e=.15, s=-.28, worry=1.)
    # s03 抱着自己发抖
    y0 = -PI + .32; ft = Feet(around(R, -.75, 0, y0, .62, .70), y0)
    s = seq([(395, dict(small, x=-.75, yaw=y0, pitch=-.10, nk=-.34, hd=-.30, hdy=.10, hdr=.05, blink=1.)), (406, {}), (412, dict(blinkL=.35, hd=-.24, hdy=-.05, gazex=.8, gazez=-.1)), (420, dict(gazex=.6)),
             (424, dict(blinkL=1., hd=-.36, nk=-.42, z=-.068, hdy=.14)), (431, {}), (437, dict(blinkL=.45, hd=-.24, hdy=.0, gazex=.9)), (443, {}), (447, dict(blinkL=-.05, blinkR=.10, hd=-.08, nk=-.18, z=-.045, open=.25, gazez=.2)), (450, {})])
    run(395, 450, s, ft, lambda f: 1.)
    # s04a 灯放到跟前，退一步，被拱
    y0 = -PI + .10; ft = Feet(around(R, -.70, 0, y0, .66, .75), y0); e = around(R, -.55, 0, y0, .80, .90)
    for n, a, b in (('HL', 500, 504), ('FR', 502, 506), ('HR', 505, 509), ('FL', 508, 512)): ft.step(n, a, b, e[n], .055); con.append((b, n, *e[n], .35))
    base = dict(small, x=-.70, yaw=y0)
    s = seq([(450, dict(base, pitch=-.06, nk=-.20, hd=-.22, hdy=.55, nky=.15, hdr=.08, blinkL=.25, blinkR=1., gazex=.5)), (460, dict(blinkL=1.)), (466, dict(blinkL=.35, gazex=.9, x=-.69)), (476, dict(hdy=.60, x=-.640, nk=.0)),
             (484, dict(blinkL=.1, blinkR=.5, x=-.632, nk=.10)), (494, dict(x=-.625, pitch=.10, nk=.24, hd=-.06, hdy=.62, nky=.25, open=.25)), (499, dict(blink=.05, gazez=-.6, gazex=.8)), (506, dict(x=-.58, z=-.03, pitch=.10)), (512, dict(x=-.545, z=-.055, pitch=.02, nk=.0, hd=-.14, hdy=.40, open=.1)),
             (517, dict(hdy=.24, nky=.08, blink=.95, gazez=0., gazex=0.)), (521, {}), (525, dict(x=-.505, roll=-.07, hd=.06, nk=.10, hdr=.12)), (528, dict(x=-.55, roll=.02, hd=-.04, blinkL=.45, blinkR=.6, hdr=.0)), (531, dict(x=-.525, roll=-.03, hd=.05, blink=.05, worry=.55, gazex=.5, gazez=.5, open=.2)), (534, dict(x=-.54, roll=0., blink=-.08))])
    run(450, 534, s, ft, lambda f: 1. - .7 * float(sm(520, 532, f))); LA = s
    # s04b 戴铃铛
    y0 = -PI + .10; ft = Feet(around(R, -.55, 0, y0, .92, .95), y0); base = dict(x=-.55, yaw=y0, z=-.03, bend=.12, e=.1, s=-.15)
    s = seq([(534, dict(base, worry=.5, nk=.05, hd=.06, blink=-.05, gazez=.7, gazex=.4, open=.15)), (541, dict(hd=.14, gazez=1.)), (546, dict(blink=.7, hd=-.06, nk=-.05, z=-.045, s=-.35, gazez=0.)), (551, dict(blink=1.)), (553, dict(z=-.065, sq=.95, hd=-.12)), (556, dict(z=-.02, sq=1.02, blink=.25, hd=-.10)),
             (561, dict(worry=0., blink=.05, nk=-.12, hd=-.42, gazez=-1., gazex=.3, z=-.03, sq=1., s=-.1, open=.1)), (567, dict(hdr=.14)), (570, {}), (576, dict(nk=.12, hd=.20, hdr=-.05, gazez=.7, gazex=.35, blink=-.12, smile=.9, open=.3, z=-.005, s=.25, e=-.05)), (582, dict(happy=.18, hdr=.03))])
    run(534, 582, s, ft, lambda f: .3 * float(sm(552, 545, f)) if f < 552 else 0.)
    # s05a 抬头、叼灯、转身、吸气
    ft = Feet(around(R, -.55, 0, y0, .95, .95), y0); x1 = -.80
    e = around(R, x1, 0, -PI, 1., 1.)
    for n, a, b in (('FL', 591, 595), ('HR', 592, 596), ('FR', 595, 599), ('HL', 596, 600)): ft.step(n, a, b, e[n], .05, -PI); con.append((b, n, *e[n], .3))
    x2 = -.66
    for n2, a, b, u in ((('FL', 'HR'), 604, 607, .28), (('FR', 'HL'), 607, 610, .50), (('FL', 'HR'), 610, 613, .74), (('FR', 'HL'), 613, 616, .93), (('FL', 'HR'), 616, 619, 1.), (('FR', 'HL'), 619, 622, 1.)):
        e = around(R, x1 + (x2 - x1) * u, 0, -PI * (1 - u))
        for n in n2: ft.step(n, a, b, e[n], .045, -PI * (1 - u)); con.append((b, n, *e[n], .3))
    g = ik(R, dict(DEF, x=x1, yaw=-PI, z=-.045, nk=-.30, hd=-.10, pitch=-.10), (LX, 0, C.LAN_H + .004), x=.05); low = {k: g[k] for k in ('x', 'nk', 'hd', 'pitch', 'z')}
    s = seq([(582, dict(base, z=-.01, nk=-.05, hd=-.22, gazez=-.6, blink=.05, smile=.8, happy=.2, s=0., bend=.05)), (586, {}), (590, dict(nk=.22, hd=.42, gazez=1., gazex=.2, blink=-.14, happy=0., smile=.2, open=.5, z=.01, s=.45, e=-.1)), (593, dict(x=-.58)), (599, dict(low, yaw=-PI, gazez=-.5, gazex=.4, blink=.1, open=.55, s=.05, brave=.15)), (601, dict(open=0.)),
             (606, dict(x=x1 + .02, nk=.12, hd=.10, pitch=.02, z=-.01, yaw=-PI * .86, gazez=.2, blink=-.08, brave=.1, worry=.45)), (612, dict(x=x1 + .07, yaw=-PI * .47, nk=.18, hd=.12, br=1.05, puff=.25, pitch=.05, blink=.0)), (616, dict(br=1.11, puff=.6, blink=1., brave=.15, worry=.2, z=.012, hd=.20)), (620, dict(x=x2, yaw=-.10, br=1.18, puff=1., nk=.26, hd=.28, pitch=.10, z=.026, st=.96, s=.35, e=-.1)), (624, dict(yaw=0.))])
    for f in range(582, 624): run(f, f + 1, s, ft)
    for f in range(613, 624):
        t = float(sm(613, 620, f))
        for n in LEGS:
            if P[f]['hoof'][n] == 0: P[f]['hoof'][n] = -.38 * t                 # 踮起来
    # s05b 蹲、跳、落地
    RUN, c2 = lamb_run(R); T0, T1, XL = 634, 652, 1.10; land = {n: RUN[664]['foot'][n].copy() for n in LEGS}; lyaw = dict(RUN[664]['hyaw'])
    up = around(R, x2, 0, 0.); s = seq([(624, dict(x=x2, z=.024, br=1.18, puff=1., nk=.24, hd=.24, pitch=.08, blink=1., s=.3, e=-.1, brave=0., worry=.0)), (629, dict(x=x2 - .05, z=-.115, sq=.86, st=1.06, pitch=-.06, nk=.0, hd=-.05, bend=.35, e=.35, s=-.1, br=1.14)), (631, {}), (635, dict(x=x2 + .10, z=.02, sq=1.10, st=1.0, pitch=.34, nk=.12, hd=.0, bend=-.05, e=.6, s=.2)),
             (640, dict(pitch=.18, bend=.30, sq=1.03, st=1.03, nk=.16, hd=.08, s=.95, e=.3)), (646, dict(pitch=-.04, bend=.10, s=1.1, e=.1, nk=.24, hd=.10)), (651, dict(pitch=-.16, bend=-.05, x=XL - .03, br=1.10, z=.0, s=1.0, nk=.28, hd=.14)), (652, dict(z=-.03, sq=.92, x=XL - .01)), (654, dict(z=-.095, sq=.82, st=1.09, br=1.0, pitch=-.05, puff=0., nk=.06, hd=-.02, s=-.3, bend=.2, x=XL)), (658, dict(z=.022, sq=1.07, st=.97, blink=.6, pitch=.03, s=.4, nk=.12)), (661, dict(z=-.012, sq=.99, st=1., blink=-.16, open=.55, smile=.7, hd=-.16, gazez=-.6, hdy=-.30, bend=0., s=.2, e=0.)), (664, dict(z=0., sq=1., hdy=.25, hd=-.05, gazez=-.2, happy=.15, smile=.95)), (670, dict(hdy=0.))])
    rel = {'F': ([0, .12, .42, .74, 1.], [(-.02, -.30), (-.02, -.24), (.07, -.17), (.26, -.21), (.17, -.33)]), 'H': ([0, .12, .42, .74, 1.], [(-.40, -.26), (-.36, -.24), (-.08, -.17), (.00, -.22), (-.09, -.33)])}
    RL = {k: (PchipInterpolator(t, [v[0] for v in V]), PchipInterpolator(t, [v[1] for v in V])) for k, (t, V) in rel.items()}
    for f in range(624, 664):
        a = s(f); u = (f - T0) / (T1 - T0); hoof = {}
        if 0 <= u <= 1:
            x0 = s(T0)['x']; a['x'] = x0 + (XL - .02 - x0) * u; a['z'] += .55 * 4 * u * (1 - u)
        feet = {n: (up if f <= T0 else land)[n].copy() for n in LEGS}
        if 0 <= u < 1:
            for n in LEGS:
                q = RL[n[0]]; w = np.array([a['x'] + q[0](u), up[n][1] * (1 + .15 * np.sin(PI * u)), R.root[2] + a['z'] + q[1](u)]); k0 = float(sm(.10, 0., u)) if n[0] == 'H' else float(sm(.02, 0., u)); k1 = float(sm(.80, 1., u))
                w = w + (up[n] - w) * k0; w = w + (land[n] - w) * k1; w[2] = max(w[2], .0); feet[n] = w
                hoof[n] = float(np.interp(u, [0, .1, .45, .8, 1.], [-.5, -1., -.7, .1, 0.]))
        P[f] = make(R, a, feet, hoof, lyaw if f > T0 + 9 else {n: 0. for n in LEGS})
    con += [(652, n, *land[n], 1.) for n in LEGS]
    for f in range(664, F1 + 1): P[f] = mixp(RUN[f], dict(make(R, s(f)), pos=RUN[f]['pos'] + [0, 0, s(f)['z']]), 1 - float(sm(664, 671, f)))
    return P, con + [c for c in c2 if c[0] > 664.5], LA

# ---------- 小马 ----------
def horse_act(R, LR, LP):
    P = {}; fr = list(range(394, 536)); X = PchipInterpolator([390, 450, 466, 473, 478, 540], [-7.05, -3.64, -2.83, -2.48, -2.37, -2.37])
    W, con = gait.plan(fr, lambda f: X(f), gait.HORSE['走'], R, seed=3); W = dict(zip(fr, W)); stand = {n: W[534]['foot'][n].copy() for n in LEGS}; hy = dict(W[534]['hyaw'])
    pant = lambda f, k, hz=1.9: k * np.sin(2 * PI * hz * f / 24)
    head = lambda f, q: LR.solve(LP[f])['head'] @ np.r_[np.array(q) - LR.rest['head'], 1.]
    tired = dict(x=-2.37, z=-.045, droop=.7, e=.45, s=.35)
    # 放灯、拱小羊
    k0 = dict(DEF, **tired, nk=-.62, hd=-.34); kl = ik(R, dict(k0, x=-2.215, nk=-.72, hd=-.78, pitch=-.07, z=-.06), (LX, 0, C.LAN_H + .002), x=.04); pick = lambda a: {k: a[k] for k in ('x', 'z', 'pitch', 'nk', 'hd')}
    lift = dict(k0, x=-2.28, nk=-.42, hd=-.42, pitch=-.02)
    nose = lambda f, d: ik(R, dict(k0, x=-2.06, z=-.06, pitch=-.08, nk=-.70, hd=-.30), head(f, (.425, 0, .700))[:3] + [d, 0, 0], x=.10)
    n1, n2, n3, n4 = nose(520, -.05), nose(524, -.005), nose(528, -.045), nose(531, -.005)
    ft = Feet(stand); st2 = {}; extra = []
    for n, a, b in (('FL', 505, 509), ('HR', 507, 511), ('FR', 510, 514), ('HL', 512, 516)): st2[n] = stand[n] + [.21, 0, 0]; ft.step(n, a, b, st2[n], .06); extra.append((b, n, *st2[n], .45))
    s = seq([(476, dict(k0, blink=.35, open=0.)), (480, dict(nk=-.56, hd=-.30, blink=.2, gazez=-.3)), (497.6, dict(pick(kl), blink=.25, gazez=-.8, gazex=.4, e=.2)), (499, dict(open=.3)), (505, dict(pick(lift), open=.55, gazez=-.1, gazex=.7, blink=.1, smile=.3, e=.1)), (511, dict(e=0.)),
             (518.5, dict(pick(n1), open=.0, smile=.6, blink=.3)), (523.5, dict(pick(n2), blink=.75, happy=.0)), (527, dict(pick(n3), blink=.3)), (530.5, dict(pick(n4), blink=.6, smile=.8)), (534, dict(pick(n3), blink=.1))])
    for f in range(395, 534):
        p = W[f]; p['face'] = dict(blinkL=.35, blinkR=.35, gazez=-.1); a = s(f); k = float(sm(478, 482, f)) * (1 - .75 * float(sm(488, 496, f) * sm(501, 498, f))) * (1 - .8 * float(sm(515, 520, f)))
        w = float(sm(475, 481, f)); a['br'] = 1 + pant(f, .055 * k); a['z'] += pant(f, .010 * k); a['open'] += .25 * k + pant(f, .2 * k) if 500 < f < 516 else 0.; P[f] = mixp(p, make(R, a), w)
        if f >= 482: P[f]['foot'] = {n: stand[n].copy() if np.linalg.norm(p['foot'][n] - stand[n]) < .004 else p['foot'][n] for n in LEGS}
        if f >= 503: F, H, _ = ft.at(f); P[f]['foot'] = F; P[f]['hoof'] = H
    con = [c for c in con if c[0] < 482] + extra; stand = st2
    # 套铃铛
    b0 = dict(DEF, x=-2.12, z=-.05, droop=.6, e=-.05, s=.2)
    m = lambda tx, tz, **q: ik(R, dict(b0, **q), (tx, 0, tz), x=.08); A = m(-1.13, .97, nk=-.30, hd=-.22); B = m(-1.10, 1.06, nk=-.2, hd=-.2); D = m(-1.10, .735, nk=-.62, hd=-.28); E = m(-1.32, .92, nk=-.38, hd=-.25, x=-2.24)
    s = seq([(534, dict(A, blink=.05, gazez=-.2, gazex=.5, smile=.3)), (540, dict(pick(B))), (548, dict(pick(D), blink=.2, gazez=-.6)), (551, dict(open=.25)), (554, dict(pick(D))), (562, dict(pick(E), open=.35, smile=.8, blink=.05, gazez=-.3)), (570, dict(smile=1., happy=.75, blink=0., hdr=.10, hdy=-.10, e=-.15)), (582, dict(hdr=.13))])
    for f in range(534, 582): a = s(f); a['br'] = 1 + pant(f, .035); a['z'] += pant(f, .006); P[f] = make(R, a, stand, None, hy)
    # 看着它吸气、跳
    far = {n: np.array(R.J[n]['foot'], float) + [-2.46, 0, 0] for n in LEGS}; s = seq([(582, dict(DEF, x=-2.46, z=-.05, droop=.5, nk=-.40, hd=-.22, smile=.8, happy=.4, s=.2, gazez=-.2, gazex=.4)), (588, {}), (593, dict(nk=-.12, hd=.10, happy=0., gazez=.7, open=.35, e=-.2, blink=-.05)), (601, dict(nk=-.36, hd=-.18, gazez=-.3, smile=.7, open=.2)), (624, dict(nk=-.34, hd=-.14, gazez=-.1)), (632, dict(nk=-.40, hd=-.14, open=.1)), (643, dict(nk=-.05, hd=.05, gazez=.5, open=.5, blink=-.08, z=-.02)),
             (652, dict(nk=-.24, hd=-.10, gazez=0.)), (657, dict(nk=-.14, hd=.0, happy=.7, blink=0., smile=1., open=.7, z=-.015, e=-.25)), (684, dict(nk=-.20))])
    for f in range(582, 684): a = s(f); a['br'] = 1 + pant(f, .035); a['z'] += pant(f, .006); P[f] = make(R, a, far)
    # 坐下、喘、笑、躺倒、睡着
    y0 = -.34; x0 = -2.0; RR = Rz(y0); w_ = lambda x, y, z=0.: RR @ np.array([x, y, z]) + [x0, 0, 0]
    ft = Feet({n: w_(*np.array(R.J[n]['foot'])[:2]) for n in LEGS}, y0)
    ft.step('FL', 688, 693, w_(.37, .13), .03); ft.step('FR', 690, 695, w_(.38, -.13), .03); ft.step('HL', 689, 699, w_(.27, .33, .045), .07, y0 + .35); ft.step('HR', 690, 700, w_(.28, -.33, .045), .07, y0 - .35)
    ft.step('FR', 772, 796, w_(.79, -.17), .0); ft.step('FL', 777, 801, w_(.77, .17), .0)
    s = seq([(684, dict(DEF, x=0., yaw=y0, z=-.06, droop=.7, nk=-.30, hd=-.16, hdy=.22, open=.6, blink=.2, smile=.2, e=.1, s=.3)), (689, dict(z=-.09, pitch=.06)), (698, dict(z=-.262, pitch=.60, nk=-.52, hd=.02)), (700, dict(z=-.272, sq=.90, nk=-.62, hd=-.18, blink=.8)), (704, dict(z=-.246, sq=1.03, pitch=.63, nk=-.42, hd=.0, blink=.3)), (709, dict(z=-.255, sq=1., nk=-.48, hd=-.06, open=.75)),
             (722, dict(nk=-.44, hd=.02, hdy=.30, blink=.15)), (734, dict(open=.6, gazex=.5)), (744, dict(smile=1., happy=.85, blink=0., open=.4, hdr=.12, hdy=.12, nk=-.38, hd=.04, e=-.1)), (752, dict(roll=.05, hdr=-.06)), (762, dict(roll=-.03, hdr=.10, happy=.80)), (769, dict(happy=.35, blink=.35, open=.2, nk=-.55, hd=-.12, roll=.0, smile=.8, e=.2)), (774, dict(nk=-.50, hd=-.05, blink=.2, happy=.3)),
             (786, dict(x=.035, z=-.285, pitch=.40, nk=-.90, hd=-.10, blink=.5, happy=.2, open=.1, s=.4)), (800, dict(x=.095, z=-.352, pitch=.03, nk=-1.30, hd=-.05, hdy=.02, hdr=.16, blink=.62, happy=.1, open=0., droop=1., e=.35)), (804, dict(z=-.366, sq=.96, hd=-.10, nk=-1.38)), (810, dict(z=-.358, sq=1., nk=-1.36, hd=-.07, blink=.70, smile=.65, happy=0.)), (817, dict(blink=1., hdr=.20, s=.55)), (823, dict(nk=-1.37))])
    for f in range(684, F1 + 1):
        a = s(f); X_ = w_(a['x'], 0); a['x'], a['y'] = X_[0], X_[1]; k = float(sm(812, 770, f)) if f > 770 else 1.; k *= 1 - .35 * float(sm(728, 744, f)); sl = float(sm(812, 826, f)); q = pant(f, 1., 2.3); z = np.sin(2 * PI * (f - 815) / 62.4)
        a['br'] = 1 + .06 * k * q + .032 * sl * z; a['z'] += .010 * k * q + .004 * sl * z; a['open'] = max(a['open'] + .16 * k * q * (f < 800), 0.); a['nk'] += .045 * k * np.sin(2 * PI * 2.3 * f / 24 - .8) + .010 * sl * z; a['e'] += -.25 * max(0., 1 - abs(f - 846) / 2.5)
        F, H, Y = ft.at(f)
        for n in ('HL', 'HR'): H[n] = .85 * float(sm(690, 699, f))                       # 坐下以后后蹄底朝前翘着
        for n in ('FL', 'FR'): H[n] = .25 * float(sm(776, 800, f)); F[n][2] += .008 * float(sm(776, 800, f))
        P[f] = make(R, a, F, H, Y)
    return P, con

def dirt(R, body):
    """身上沾的泥和雪，扁圆片，跟着骨头走。"""
    g = np.random.default_rng(4); B = {'hip': [(-.30, .18, .80, 1, .040), (-.12, -.20, .82, 1, .034), (-.36, -.18, .56, 0, .036), (-.10, -.25, .50, 0, .045), (-.22, -.26, .44, 0, .028)], 'chest': [(.12, -.12, .86, 1, .042), (.24, -.25, .50, 0, .040), (.10, -.24, .46, 0, .026), (.20, .1, .87, 1, .03)],
        'head': [(.50, -.10, 1.47, 1, .040), (.62, -.20, 1.36, 1, .024), (.70, -.22, .93, 0, .020)], 'FR_lo': [(.27, -.25, .20, 0, .026)], 'HR_up': [(-.22, -.30, .38, 1, .034)], 'HR_lo': [(-.24, -.25, .17, 0, .028)], 'FR_up': [(.25, -.28, .36, 1, .028)]}
    out = []
    for kind, (nm, col) in enumerate((('泥点', '#6b4530'), ('雪点', '#eef1ff'))):
        VV, FF, own, n0 = [], [], [], 0
        for b, L in B.items():
            for x, y, z, k, r in L:
                if k != kind: continue
                ok, p, n, _ = body.closest_point_on_mesh((x, y, z)); p, n = np.array(p), np.array(n); t = C.nrm(np.cross(n, [.3, .2, .9])); vs, f = [], []
                for a, q in ((0., .78), (g.uniform(0, 2), .52), (g.uniform(2.5, 4), .42), (g.uniform(4.3, 6), .30)):
                    v, h = C.ball((0 if a == 0 else np.cos(a) * r * .8, 0 if a == 0 else np.sin(a) * r * .8, 0), (r * q, r * q * .85, r * q * .34), 12, 7); f += [tuple(i + 84 * len(vs) for i in u) for u in h]; vs.append(v)
                v = p + np.concatenate(vs) @ np.stack([t, np.cross(n, t), n])
                VV.append(v); FF += [tuple(i + n0 for i in q) for q in f]; own.append((b, n0, len(v))); n0 += len(v)
        o = C.mesh(nm, np.concatenate(VV), FF, lib.soft(nm, col, .5))
        for b, i, n in own: (o.vertex_groups.get(b) or o.vertex_groups.new(name=b)).add(list(range(i, i + n)), 1., 'REPLACE')
        out.append(lib.attach(o, R.arm))
    return out

def act(build=True):
    fr = list(range(F0, F1 + 1)); R = rig.Rig('马', C.horse_joints()); S = rig.Rig('羊', C.lamb_joints()); LP, con, _ = lamb_act(S); HP, hcon = horse_act(R, S, LP)
    for a, b in CUTS:
        R.springs([HP[f] for f in range(a, b)]); S.springs([LP[f] for f in range(a, b)], stiff=180.)
    H, L = [HP[f] for f in fr], [LP[f] for f in fr]; hr, lr = [R.solve(p) for p in H], [S.solve(p) for p in L]; ix = {f: i for i, f in enumerate(fr)}; at = lambda A, k: np.array([m[k][:3, 3] for m in A])
    hm, lm = at(hr, 'mouth'), at(lr, 'mouth'); n = len(fr); LAN = np.zeros((n, 4, 4)); LAN[:, 3, 3] = 1; swing = .27
    # 灯笼
    a, b, c = ix[450], ix[498], ix[600]; rot = np.concatenate([gait.lamp(R, H[:a], swing), gait.lamp(R, H[a:b + 1], swing, calm=.30, damp=3.5)])
    for i in range(n):
        f = fr[i]; Q = np.eye(3); k = 1.
        if f <= 498: t = float(sm(486, 497, f)); w = rot[i]; ax = rig.turn(np.array([0, 0, -1.]), w @ [0, 0, -1.] * (1 - t) + np.array([0, 0, -1.]) * t); Q, p = ax, hm[i].copy(); p[2] = max(p[2], C.LAN_H + .001); 
        elif f < 600: p = np.array([LX, 0, C.LAN_H + .001]) if f > 499 else hm[b] * [1, 1, 0] + [0, 0, C.LAN_H + .001]
        else: p = lm[i].copy(); k = 1 - .38 * float(sm(600, 607, f))
        LAN[i, :3, :3], LAN[i, :3, 3] = Q * k, p
    LAN[ix[499], :3, 3] = [LX, 0, C.LAN_H + .001]; j = [ix[600], ix[624], ix[684], n]
    for q0, q1 in zip(j[:-1], j[1:]):
        w = gait.lamp(S, L[q0:q1], .17, calm=.40, damp=3.2)
        for i in range(q0, q1):
            h = L[i]['rot'][1] + .6 * L[i]['head'][1]; d = Rz(-h) @ w[i - q0] @ [0, 0, -1.]; u, v = np.arctan2(d[0], -d[2]), np.arctan2(d[1], -d[2]); u = .50 * np.tanh(u / .50) if u > 0 else .10 * np.tanh(u / .10); v = .35 * np.tanh(v / .35)
            w[i - q0] = rig.turn(np.array([0, 0, -1.]), Rz(h) @ np.array([np.tan(u), np.tan(v), -1.]))
        for i in range(q0, q1):
            yaw = L[i]['rot'][1]; LAN[i, :3, :3] = w[i - q0] @ Rz(yaw + PI) * np.linalg.norm(LAN[i, :3, 0]); t = float(sm(600, 604, fr[i]))
            if t < 1: Q = rig.turn(np.array([0, 0, -1.]), w[i - q0] @ [0, 0, -1.] * t + np.array([0, 0, -1.]) * (1 - t)); LAN[i, :3, :3] = Q @ Rz(yaw + PI * 1) * np.linalg.norm(LAN[i, :3, 0])
            low = LAN[i, 2, 3] - C.LAN_H * np.linalg.norm(LAN[i, :3, 0])
            if low < .002: LAN[i, 2, 3] -= low - .002
    # 铃铛和颈绳
    def swingbell(A, J, i0, i1, kick=None):
        m = at(A[i0:i1], 'bell'); from scipy.ndimage import gaussian_filter1d; q = gaussian_filter1d(m, 1.2, axis=0, mode='nearest'); w = rig.pendulum(q, .07, damp=5.); M = np.zeros((i1 - i0, 4, 4)); M[:, 3, 3] = 1
        for i in range(i1 - i0): M[i, :3, :3] = w[i] @ Rz(J[i0 + i]['rot'][1]); M[i, :3, 3] = m[i]
        return M
    B1 = np.concatenate([swingbell(hr, H, ix[u], min(ix[min(v, F1)] + (v > F1), n)) for u, v in CUTS])
    B2 = np.concatenate([swingbell(lr, L, ix[u], min(ix[min(v, F1)] + (v > F1), n)) for u, v in CUTS]); RG = np.zeros((n, 4, 4)); RG[:, 3, 3] = 1; RG[:, :3, :3] = np.eye(3) * .15
    ce = np.array([.205, 0, .50]); r1 = .165
    for i in range(ix[534], ix[556]):
        f = fr[i]; t = float(sm(535, 542, f)); u = float(sm(548, 552, f)); r = .235; an = -1.25 * (1 - t); d = np.array([np.cos(an), 0, np.sin(an)]); cen = hm[i] + [.01, 0, -.012] + d * r
        Ch = lr[i]['chest'] @ np.diag([1, 1, 1, 1.]); gc = (Ch @ np.r_[ce - S.rest['chest'], 1.])[:3]; yw = L[i]['rot'][1]; tilt = Rz(yw) @ rig.Ry(.52)
        Q0 = rig.Ry(-an); rr = float(np.interp(f, [543, 544, 545, 546, 547, 548, 549, 550, 551, 552, 553], [.235, .245, .262, .278, .29, .30, .345, .355, .25, .158, r1])); cen = cen + d * (min(rr, .30) - r)      # 像松紧绳，撑大了才套得过头和耳朵，到脖子再收住
        Q = Q0 if u <= 0 else (rig.turn(Q0[:, 2], Q0[:, 2] * (1 - u) + tilt[:, 2] * u) @ Q0); RG[i, :3, :3] = Q * rr; RG[i, :3, 3] = cen * (1 - u) + gc * u
        w = float(sm(550, 552, f)); hang = RG[i, :3, 3] - Q[:, 0] * rr + [.002, 0, -.006]; bp = B2[i, :3, 3]; B2[i, :3, 3] = hang * (1 - w) + bp * w
        if u < 1:
            q = float(sm(552, 548, f)); sw = .25 * np.sin(2 * PI * (f - 534) / 13) * q; B2[i, :3, :3] = rig.Ry(sw)
    w0 = ix[552]
    for i in range(w0, ix[582]): e = i - w0; B2[i, :3, :3] = rig.Ry(.75 * np.exp(-e / 9.) * np.sin(2 * PI * e / 9.)) @ B2[i, :3, :3]
    B2[:, :3, :3] *= .80
    ev = dict(蹄=[[round(float(c[0]), 2), '马', round(float(c[5]) if len(c) > 5 else .5, 3), '雪'] for c in hcon if c[0] > 446] + [[round(float(c[0]), 2), '羊', round(float(c[5]), 3), '花' if c[0] >= 652 else '雪'] for c in con],
              铃=[[523, .25], [535, .35], [541, .3], [552, .9], [557, .5], [562, .3], [590, .4], [606, .3], [612, .25], [634, .5], [652, 1.], [656, .5]] + [[round(float(c[0]), 2), round(.30 * max(1 - (c[0] - 664) / 300, .15), 3)] for c in con if c[0] > 664 and c[1] == 'FL'],
              别的={'喘': [482, 494, 506, 513, 562, 574, 690, 700, 710, 721, 732, 744, 757, 770, 786, 802], '吸气': 604, '放灯': 498, '坐下': 699, '趴下': 802})
    os.makedirs(lib.SCENE, exist_ok=True); json.dump(ev, open(lib.SCENE + '/ev_line.json', 'w'), ensure_ascii=False)
    out = dict(contacts_lamb=con, contacts_horse=hcon, lamb_xy={f: (float(p['pos'][0]), float(p['pos'][1])) for f, p in zip(fr, L)}, horse=R, lamb=S, lamp=LAN[ix[396]:ix[911] + 1], lamb_mouth={f: lm[i] for f, i in ix.items()}, frames=fr, H=H, L=L, hr=hr, lr=lr, LAN=LAN)
    if not build: return out
    HO, LO = C.build_horse(R), C.build_lamb(S); D = dirt(R, HO[0]); R.bake(fr, H); S.bake(fr, L); lib.bake_faces(HO, fr, H); lib.bake_faces(LO, fr, L); arr = np.array(fr)
    la = C.build_lantern(); lib.bake_object(la, fr, LAN); e = la.children[0].data; F = np.array(fr, float); lib.fcurve(e, 'energy', -1, fr, e.energy * np.where(F < 624, 1 - .74 * sm(599, 606, F), 1.), 'CONSTANT');      # 特写里灯贴着小羊下巴，调暗，下巴才不会照成一块死白
    b1 = C.build_bell('铃铛马'); lib.bake_object(b1, fr, B1); b2 = C.build_bell('铃铛羊'); lib.bake_object(b2, fr, B2)
    th = np.linspace(0, 2 * PI, 49)[:-1]; q = np.linspace(0, 2 * PI, 11)[:-1]; V = np.stack([np.outer(np.cos(th), 1 + .062 * np.cos(q)), np.outer(np.sin(th), 1 + .062 * np.cos(q)), np.outer(np.ones(48), .085 * np.sin(q))], -1).reshape(-1, 3)
    rg = C.mesh('小颈绳', V, [(i * 10 + j, (i + 1) % 48 * 10 + j, (i + 1) % 48 * 10 + (j + 1) % 10, i * 10 + (j + 1) % 10) for i in range(48) for j in range(10)], C.mats()['红绳']); lib.bake_object(rg, fr, RG)
    vis = lambda o, on: lib.bake_visible(o, fr, on)
    vis(b1, arr <= 533); vis(b2, arr >= 534); vis(rg, (arr >= 534) & (arr < 552))
    for o in HO:
        if o.name.startswith('颈绳'): vis(o, arr <= 533)
    for o in LO:
        if o.name.startswith('羊颈绳'): vis(o, arr >= 552)
    out.update(horse_objs=HO + D, lamb_objs=LO, lantern=la, bells=(b1, b2), ring=rg); return out
