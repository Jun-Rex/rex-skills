"""核对：数量、编号集合、矩阵刚体、火箭里的互相穿插、悬停里的互相穿插。 python check.py"""
import numpy as np, sys, json, os
from collections import Counter, defaultdict
import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from scipy.spatial import cKDTree
import geo, parts
TOL = .05        # 厘米：贴合、压进去半毫米以内不算
FAST = {'螺丝', '小螺丝'}      # 螺丝本来就要拧进别的零件
SMALL = {'电容', '电阻', '电感', '电解电容', '芯片', '键帽', '接口', '背光灯珠'}      # 但不许压在小元件上

def mesh_data(key):
    me = geo.get(key); v = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); f = [tuple(p.vertices) for p in me.polygons]
    s = [v]; 
    for q in f:                     # 面中心和边中点也当采样点
        p = v[list(q)]; s.append(p.mean(0)[None])
        if len(q) == 4:
            L = max(np.linalg.norm(p[1] - p[0]), np.linalg.norm(p[2] - p[1])); n = min(24, int(L / .4))
            for t in np.linspace(0, 1, n + 2)[1:-1]:
                a, b = (p[0] * (1 - t) + p[1] * t, p[3] * (1 - t) + p[2] * t) if np.linalg.norm(p[1] - p[0]) > np.linalg.norm(p[2] - p[1]) else (p[0] * (1 - t) + p[3] * t, p[1] * (1 - t) + p[2] * t)
                s.append(np.stack([a, (a + b) / 2, b]))
    return v, np.concatenate(s), BVHTree.FromPolygons([tuple(map(float, x)) for x in v], f, epsilon=0.)

def depth(P, bv):
    """采样点扎进对方多深。"""
    d = 0.
    for p in P:
        loc, n, _, dist = bv.find_nearest(Vector(p))
        if loc is not None and dist > d and (Vector(p) - loc).dot(n) < -.5 * dist:
            h = 0; o = Vector(p); D = Vector((.3713, .5571, .7428))        # 再用射线奇偶确认真在里面
            for _ in range(40):
                l2, _, _, _ = bv.ray_cast(o, D)
                if l2 is None: break
                h += 1; o = l2 + D * 1e-4
            if h % 2: d = dist
    return d

def overlaps(P, pose, D):
    lo, hi = [], []
    for p in P:
        v = D[p['mesh']][0] @ p[pose][:3, :3].T + p[pose][:3, 3]; lo.append(v.min(0)); hi.append(v.max(0))
    lo, hi = np.array(lo), np.array(hi); out = []
    for i in range(len(P)):
        js = np.nonzero(np.all((lo[i] + TOL < hi) & (hi[i] - TOL > lo), 1))[0]
        for j in js[js > i]:
            ks = {P[i]['kind'], P[j]['kind']}
            if ks & FAST and not ks & SMALL: continue
            d = 0
            for a, b in ((i, j), (j, i)):
                Mi = np.linalg.inv(P[b][pose]) @ P[a][pose]; s = D[P[a]['mesh']][1] @ Mi[:3, :3].T + Mi[:3, 3]
                bl, bh = D[P[b]['mesh']][0].min(0), D[P[b]['mesh']][0].max(0); s = s[np.all((s > bl + TOL * .5) & (s < bh - TOL * .5), 1)]
                if len(s): d = max(d, depth(s, D[P[b]['mesh']][2]))
            if d > TOL: out.append((round(float(d), 3), i, int(j)))
    return sorted(out, reverse=True)

def jumps():
    """动作里有没有哪个零件一帧之内跳位：这一步比前后两步都大得多就算。"""
    import motion as M, timeline as TL
    X = np.stack([M.pose(f)[:, :3, 3] for f in range(TL.EXPLODE, TL.FULL_SMOKE)]); s = np.linalg.norm(np.diff(X, axis=0), axis=2)
    ij = np.argwhere(s[1:-1] > 1.8 * np.maximum(s[:-2], s[2:]) + .6); return [(int(k), str(M.D()['K'][k]), TL.EXPLODE + int(i) + 2) for i, k in ij]

def main():
    P = parts.build_parts(); n = len(P); print('零件数', n, '≥2000' if n >= 2000 else '不够'); ok = n >= 2000
    ids = {q: {p['id'] for p in P if p.get(q) is not None and np.isfinite(p[q]).all()} for q in ('home', 'hover', 'rocket')}
    same = ids['home'] == ids['hover'] == ids['rocket'] == set(range(n)); print('三种位姿编号集合一致', same); ok &= same
    worst = 0
    for p in P:
        for q in ids: R = p[q][:3, :3]; worst = max(worst, abs(R @ R.T - np.eye(3)).max(), abs(np.linalg.det(R) - 1), abs(p[q][3] - [0, 0, 0, 1]).max())
    print('刚体最大误差 %.1e' % worst); ok &= worst < 1e-9
    od = sorted(p['order'] for p in P); print('order 范围', od[0], od[-1], '最后一件', max(P, key=lambda p: p['order'])['kind'])
    D = {k: mesh_data(k) for k in {p['mesh'] for p in P}}
    for q in ('rocket', 'home', 'hover'):
        z = min((D[p['mesh']][0] @ p[q][:3, :3].T + p[q][:3, 3])[:, 2].min() for p in P); Z = max((D[p['mesh']][0] @ p[q][:3, :3].T + p[q][:3, 3])[:, 2].max() for p in P)
        o = overlaps(P, q, D); g = defaultdict(list)
        for d, i, j in o: g[tuple(sorted((P[i]['kind'], P[j]['kind'])))].append((d, i, j))
        print('--- %s  高度 %.2f–%.2f  穿插超过 %.2f 厘米的对数 %d' % (q, z, Z, TOL, len(o)))
        for k, v in sorted(g.items(), key=lambda t: -t[1][0][0])[:30]: print('   %-22s %4d 对  最深 %.2f  例 %s' % (' × '.join(k), len(v), v[0][0], v[0][1:]))
        if q == 'rocket': ok &= not o
    j = jumps(); print('飞行途中一帧之内跳位的零件 %d 个 %s' % (len(j), j[:6])); ok &= not j
    print('通过' if ok else '没过'); return ok
if __name__ == '__main__': sys.exit(0 if main() else 1)
