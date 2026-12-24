"""抱人: 手臂贴着对方身体走、身体和头挤在一起的地方压平、谁也不穿过谁。"""
import math
import numpy as np
from core import *


def spine_at(f, z):
    """f 的脊柱在世界高度 z 处的点和半径"""
    C = f.base + (f.Cs * f.sc) @ f.Rg.T; zs = C[:, 2]
    if zs[-1] < zs[0] + .05: i = 0; return C[len(C) // 2], float(f._rr(.5)) * f.sc
    z = np.clip(z, zs[0], zs[-1]); return np.stack([np.interp(z, zs, C[:, i]) for i in range(3)], -1), f._rr(np.interp(z, zs, f.t)) * f.sc


def press_bodies(a, b, eps=.001):
    """两个身体互相压平到中间那个面（各让一半）"""
    for p, q in ((a, b), (b, a)):
        P = p.buf.d['clay']['P'][p.kbody]
        cp, rp = spine_at(p, P[:, 2]); cq, rq = spine_at(q, P[:, 2]); d = cq - cp; d[:, 2] = 0; L = np.linalg.norm(d, axis=1) + 1e-9; n = d / L[:, None]
        m = (L + rp - rq) / 2 - eps     # 半径不同时分界面靠近小的一方
        s = ((P - cp) * n).sum(1) - m; k = (s > 0) & (L < rp + rq)
        P[k] -= n[k] * s[k, None]


SOFT = 0.   # 头挤头的地方，压平的边缘圆多宽（米）。0 是硬边


def press_heads(a, b, eps=.001):
    for p, q in ((a, b), (b, a)):
        P = p.buf.d['clay']['P'][p.khead]; d = q.hc - p.hc; L = np.linalg.norm(d); n = d / L; rp, rq = p.hrs.mean(), q.hrs.mean()
        if L >= rp + rq + .02: continue
        s = (P - p.hc) @ n - (L + rp - rq) / 2 + eps; w = SOFT
        if w: s = np.where(s > w, s, np.clip(s + w, 0, None)**2 / (4 * w))     # 边上圆着过去，不留硬棱
        k = s > 0; P[k] -= n * s[k, None]


def push_head_from_body(h, b, r=.150):
    """头压在别人肩膀、脖子上时，头那一侧压平一点"""
    P = h.buf.d['clay']['P'][h.khead]; c, rb = spine_at(b, P[:, 2]); d = P - c; d[:, 2] = 0; L = np.linalg.norm(d, axis=1) + 1e-9; top = b.neck[2] + .03
    k = (L < rb) & (P[:, 2] < top); P[k] += d[k] / L[k, None] * (rb[k] - L[k])[:, None]


def shoulder(f, sd):
    n = len(f.t); i = int(round(.80 * (n - 1))); p = f.p; k = 'l' if sd < 0 else 'r'; sh = 1 - .5 * max(p['slump'], 0)
    return f.W(f.Cs[i] + f.Ms[i] @ V(sd * f.q['body'] * .70, -.008, .012 * sh + p[k + 'sh'] - .03 * max(p['slump'], 0)))


def wrap(S, tgt, u1, a1, L=.50, close=1., gap=.0, ar=.050, n=16, lift=0.):
    """手臂从肩膀 S 出发，绕着 tgt 的身体走。u1 落在对方身体多高(0胯 1脖), a1 绕到对方身上哪个角度(度, 0右 90前 180左 270后)。
    close 0 张开 .. 1 贴紧。L 手臂长，绕不到就停在够得着的地方。"""
    s = tgt.Rg.T @ (S - tgt.base) / tgt.sc; i = np.abs(tgt.Cs[:, 2] - s[2]).argmin(); u0 = tgt.t[i]; c = tgt.Cs[i]
    a0 = math.degrees(math.atan2(s[1] - c[1], s[0] - c[0])); d0 = math.hypot(s[0] - c[0], s[1] - c[1])
    while a1 - a0 > 200: a0 += 360
    while a0 - a1 > 200: a0 -= 360
    k = np.linspace(0, 1, 40); a = a0 + (a1 - a0) * k * lerp(.45, 1, close); e = np.clip(k / .55, 0, 1); e = e * e * (3 - 2 * e)
    u = u0 + (u1 - u0) * e; z0 = s[2] - np.interp(u0, tgt.t, tgt.Cs[:, 2])
    C = np.stack([np.interp(u, tgt.t, tgt.Cs[:, j]) for j in range(3)], -1)
    ca, sa = np.cos(a * R2), np.sin(a * R2); dep = tgt.q['depth']; sf = 1 / np.sqrt(ca**2 + (sa / dep)**2)
    r = tgt._rr(u) * sf + ar + gap + (1 - close) * .16 * np.sin(np.clip(k * 1.2, 0, 1) * math.pi * .6)
    d = np.maximum(d0 + (r - d0) * e, np.minimum(r, d0 + 1e-3 + k * .3))
    P = C + np.stack([ca * d, sa * d, z0 * (1 - e) + lift * np.sin(k * math.pi)], -1)
    W = tgt.base + (P * tgt.sc) @ tgt.Rg.T; W[0] = S
    # 按手臂长度截断、匀开
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(W, axis=0), axis=1))]; T = np.linspace(0, min(L, seg[-1]), n)
    return np.stack([np.interp(T, seg, W[:, j]) for j in range(3)], -1)


def resample(P, n=16):
    P = np.asarray(P, float); seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; T = np.linspace(0, seg[-1], n)
    return np.stack([np.interp(T, seg, P[:, j]) for j in range(3)], -1)


def blend_path(A, B, k): return resample(A) * (1 - k) + resample(B) * k


def free_arm(f, sd, p):
    """按姿势里的手目标点算出来的普通手臂路径（世界坐标）"""
    k = 'l' if sd < 0 else 'r'; S = shoulder(f, sd); Sl = f.Rg.T @ (S - f.base) / f.sc
    return np.array([f.W(a) for a in ik(Sl, V(p[k + 'x'], p[k + 'y'], p[k + 'z']), f.q['arm'], V(p[k + 'ex'], p[k + 'ey'], p[k + 'ez']))])


def keep_out(P, tgt, ar=.050):
    """把路径上的点推到 tgt 身体外"""
    c, r = spine_at(tgt, P[:, 2]); top = tgt.neck[2]; d = P - c; d[:, 2] = 0; L = np.linalg.norm(d, axis=1) + 1e-9; k = (L < r + ar) & (P[:, 2] < top); Q = P.copy()
    Q[k] += (d[k] / L[k, None]) * (r[k] + ar - L[k])[:, None]; Q[0] = P[0]; return Q


class Ghost(Fig):
    """只算骨架不画，用来先知道对方身体在哪"""

    def __init__(s, p, lk, **k): super().__init__(None, p, lk, lod=1, draw=False, **k)
