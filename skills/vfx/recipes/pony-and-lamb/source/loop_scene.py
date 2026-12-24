"""小马跑步循环：40 帧，跑整 8 米，布景每 8 米重复一次，首尾接得上。麦田黄昏。"""
import sys; sys.dont_write_bytecode = True
import bpy, numpy as np
import lib, rig, gait, dir_c as C, dir_c_set as K
from mathutils import Vector
N, D = 40, 8.
def build():
    lin, ss, inst, away, mt = C.lin, C.ss, K.inst, K.away, K.mt; K.SELF[0] = .16; g = np.random.default_rng(4); w = 2 * np.pi / D
    far0 = set(bpy.data.objects)
    S = [(0, '#ffd2a0'), (.18, '#ffc09a'), (.33, '#f0949c'), (.52, '#a878c4'), (.75, '#5c58ae'), (1, '#33347e')]; K.sky(S, z0=-6, z1=22); K.world('#a99be8', .62)
    for i, (r, a) in enumerate(((15.6, .20), (12.6, .30))): K.ringed(S, 3.0, 7.0, r, 59 - i, '#ffe6bc', a, -6, 22)
    K.disc(3.0, 7.0, 9.7, 57, '#fff6cf', '#ffd894')
    cl = [K.lump('云', [((x, 0, z), (r * 1.25, r * .6, r)) for x, z, r in q], '#ffe3c6', .10, .10, lambda P, c: lin('#ff9f86') + (lin('#fff0d8') - lin('#ff9f86')) * ss(-.5, .9, P[:, 2])[:, None]) for q in ([(-2.2, 0, .55), (-1.2, .35, .8), (0, .55, 1.0), (1.2, .25, .75), (2.2, 0, .5)], [(-1.4, 0, .5), (-.4, .4, .75), (.7, .2, .6), (1.5, 0, .38)])]
    for k, x, y, z, s in ((0, -13.5, 44, 9.6, 2.3), (1, 17.5, 46, 14.2, 2.0), (0, 14.5, 40, 5.0, 2.2), (1, -9.5, 38, 4.0, 1.9)): inst(cl[k], (x, y, z), s)
    K.hill(36, lambda x: 3.0 + 1.6 * np.sin(x * .16 + 1.0) + .7 * np.sin(x * .37), '#c78cc8', '#ffc0a4', -45, 45, r=.7, fade=5)
    K.hill(27, lambda x: 2.0 + 1.3 * np.sin(x * .21 + 3.4) + .5 * np.sin(x * .5 + 1), '#8f6cc0', '#e8a0b0', -40, 40, r=.6, fade=4)
    far = [o for o in bpy.data.objects if o not in far0]; F = bpy.data.objects.new('远景', None); bpy.context.scene.collection.objects.link(F)
    for o in far: o.parent = F
    for o in cl: o.parent = None; away(o)
    K.hill(19, lambda x: 1.35 + .8 * np.sin(x * w + .6) + .25 * np.sin(x * w * 2), '#5b4ba0', '#b478b8', -24, 32, r=.5, fade=3, n=300)
    ts = [away(K.tree(i, '#6a5cb4', '#41398a')) for i in (1, 2)] + [away(K.tree(5, '#8a78cc', '#5a4ca0'))]
    for r in range(-3, 4):
        for x, y, s, k, a in ((1.5, 17.2, 1.5, 0, 1.), (3.1, 17.6, 1.15, 1, 2.), (6.4, 10.5, 1.0, 2, 3.)): inst(ts[k], (x + r * D, y, 1.0 if y > 15 else .35), s, a)
    K.hill(11.5, lambda x: .85 + .42 * np.sin(x * w + 2.2) + .12 * np.sin(x * w * 3), '#ffc850', '#d98a3a', -20, 28, r=.4, fade=2.2, n=300)
    x = np.linspace(-12, 20, 257); yy = np.r_[-4.5, -2.0, -1.25, -1.0, np.linspace(-.9, .9, 9), 1.0, 1.25, 2, 4, 8, 11]; X, Y = np.meshgrid(x, yy); e = ss(.80, 1.25, np.abs(Y + .05 * np.sin(X * w * 2))); Z = .07 * e * (1 + .5 * np.sin(X * w * 3 + Y)) + .55 * ss(1.5, 11, Y)
    C.mesh('地', np.stack([X, Y, Z], -1), C.grid_faces(len(yy), 257), mt('漆景', vcol=True, rough=.6), lin('#ffdcae') + (lin('#e8a83a') - lin('#ffdcae')) * ss(.35, .7, e)[..., None])
    def rep(o, q, *a, lo=-9.5, hi=17.5):
        for r in range(-2, 3):
            if lo <= q[0] + r * D <= hi: inst(o, (q[0] + r * D, q[1], q[2]), *a)
    for i in range(50): r = g.uniform(.012, .04); rep(K.PEB(), (g.uniform(0, D), g.uniform(-.85, .85), r * .2), (r * 1.3, r, r * .7), g.uniform(0, 3), lo=-4, hi=12.5)
    ws = [K.wheat(i, b, h) for i, (b, h) in enumerate(((.45, .80), (.75, .84), (1.0, .78), (.6, .90)))]; cs = [K.clump(ws[j:j + 2], 20 + j + 7 * k) for j in (0, 1, 2) for k in (0, 1)]
    for y in np.r_[np.arange(1.25, 3.2, .25), np.arange(3.3, 9.6, .42)]:
        hw = 3.8 + y * .52
        for a in np.arange(9) * D / 9 + g.uniform(0, .5):
            k = np.sin(a * w + y * .8); rep(cs[int(np.clip(1 + 1.2 * k + g.uniform(-.5, .5), 0, 2.99)) * 2 + g.integers(2)], (a, y, .04 + .55 * ss(1.5, 11, y)), (1, 1, 1 + .07 * k), g.uniform(-.06, .06), 0, -.05 * k, lo=-hw, hi=D + hw)
    for y, dz, s, n in ((-1.35, -.34, .70, 34), (-1.9, -.48, .90, 20)):
        for a in np.arange(n) * D / n: rep(ws[g.integers(4)], (a + g.uniform(-.06, .06), y + g.uniform(-.12, .12), dz + .10 * np.sin(a * w + y)), s * g.uniform(.85, 1.1), g.uniform(-.6, .6), 0, -.12, lo=-3.5, hi=12.5)
    v, f = C.ball((0, 0, 0), (.032, .018, .006), 10, 7); pt = [away(C.mesh('瓣', v, f, mt('瓣' + c, color=c, rough=.5))) for c in ('#fff0c8', '#ff8f6a', '#ffcf5e')]
    for i in range(60): rep(pt[i % 3], (g.uniform(0, D), g.choice([-1, 1]) * g.uniform(.7, 2.8) + .3, g.uniform(.3, 2.4)), g.uniform(.6, 1.35), *g.uniform(0, 6, 3), lo=-5, hi=13)
    R = rig.Rig('马', C.horse_joints()); H = C.build_horse(R); P, con, d = gait.loop(R, 4, N // 4, speed=D * 24 / N); fr = np.arange(-1, N + 2)
    import copy
    def at(i):
        p = copy.deepcopy(P[i % N]); s = np.array([i // N * D, 0, 0]); p['pos'] = np.asarray(p['pos'], float) + s
        for l in rig.LEGS: p['foot'][l] = np.asarray(p['foot'][l], float) + s
        b = 1. if i % N in (25, 26) else (.5 if i % N in (24, 27) else 0.); p['face'] = dict(smile=.9, gazex=.5, blinkL=b, blinkR=b); return p
    Q = [at(i) for i in fr]; res = R.bake(fr, Q); lib.bake_faces(H, fr, Q); la = C.build_lantern(20); W = gait.loop_lamp(R, P, D, .30)
    x0 = np.mean([p['pos'][0] - D * i / N for i, p in enumerate(P)]); m = np.array([r['mouth'] for r in res]); L = np.array([rig.mat(W[i % N], a[:3, 3]) for i, a in zip(fr, m)]); lib.bake_object(la, fr, L)
    be = C.build_bell(); lib.bake_object(be, fr, np.array([rig.mat(rig.Ry(.45 + .4 * np.sin(2 * np.pi * i / 10)), r['bell'][:3, 3]) for i, r in zip(fr, res)]))
    xs = x0 + D * fr / N; lib.fcurve(F, 'location', 0, fr, xs); c = K.camera((x0 + .75, -6.6, .95), (x0 + .32, 0, .98), 46); lib.fcurve(c, 'location', 0, fr, xs + .75)
    K.light('SUN', 2.1, lin('#fff2e2'), (.62, .60, -.80), size=.35); K.light('SUN', 3.8, lin('#ffd9a0'), (-.25, -.9, -.42), size=.12)
