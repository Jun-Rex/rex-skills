"""所有零件在每一帧的位置，加镜头和灯。只由帧号决定。
pose(f) → (N,4,4)；camera(f) → 位置、看向、焦距、光圈、对焦距离；events() → 每次咬合的时间、材质、轻重、左右，给声音用。"""
import numpy as np, math
from functools import lru_cache
import timeline as TL
import parts as PT

PI = math.pi
def ss(a, b, x): u = np.clip((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
def s5(a, b, x): u = np.clip((x - a) / (b - a), 0, 1); return u ** 3 * (u * (6 * u - 15) + 10)

# ------------------------------------------------------------ 四元数
def m2q(R):
    from scipy.spatial.transform import Rotation as Ro
    return Ro.from_matrix(R).as_quat()[:, [3, 0, 1, 2]]
def q2m(q):
    w, x, y, z = q.T
    return np.stack([1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y), 2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x), 2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)], -1).reshape(-1, 3, 3)
def qmul(a, b):
    w, x, y, z = a.T; W, X, Y, Z = b.T
    return np.stack([w*W-x*X-y*Y-z*Z, w*X+x*W+y*Z-z*Y, w*Y-x*Z+y*W+z*X, w*Z+x*Y-y*X+z*W], -1)
def slerp(a, b, t):
    d = (a * b).sum(-1, keepdims=True); b = np.where(d < 0, -b, b); d = np.abs(d).clip(0, 1); th = np.arccos(d); s = np.sin(th); t = t[:, None]
    r = np.where(s < 1e-5, a + (b - a) * t, (np.sin((1 - t) * th) * a + np.sin(t * th) * b) / np.maximum(s, 1e-9)); return r / np.linalg.norm(r, axis=-1, keepdims=True)
def axq(ax, ang): h = ang / 2; return np.concatenate([np.cos(h)[:, None], np.sin(h)[:, None] * ax], -1)

MASS = {'铝条': 1., '侧墙': 1., '前后墙': .9, '上盖边框': .8, '掌托面板': .7, '触摸板': .8, '面板': .5, '键盘底板': .55, '喇叭环': .6, '低音单元': .8, '电芯': .85, '散热铜管': .6, '处理器': .5, '电路板': .55,
        '导热铜板': .6, '键帽': .3, '转轴': .7, '转轴套管': .7, '转轴片': .4, '高音单元': .4, '高音环': .3, '高音面板': .4, '屏幕玻璃': .45, '发光层': .25, '屏幕背板': .4, '屏幕边框': .5, '机身圆角': .4, '上盖圆角': .4,
        '风扇架': .4, '风扇轮毂': .5, '摄像头': .3, '接口': .3, '排线': .2, '线束': .2}
SND = {'键帽': '键帽', '剪刀脚': '键帽', '硅胶帽': '橡胶', '脚垫': '橡胶', '散热铜管': '铜', '导热铜板': '铜', '散热片': '铜', '屏幕玻璃': '玻璃', '发光层': '玻璃', '电芯': '电池', '螺丝': '螺丝', '小螺丝': '螺丝', '电路板': '电路板', '处理器': '电路板', '排线': '小件', '线束': '小件'}
OPEN = [TL.ASSEMBLE + x for x in (27, 33, 38, 42.5, 46.5, 50, 53, 56, 58.5, 60.5)]      # 开头十块大件坐实的时刻
PULL = (.30, 7.)
FWD, UP = 13., 9.      # 开头几块大件先朝镜头抽出来再落，不从别的零件中间穿
SMALL = {'背光灯珠', '电容', '电阻', '电感', '电解电容', '芯片', '驱动芯片', '风扇叶'}

@lru_cache(None)
def D():
    P = PT.build_parts(); n = len(P); d = {}
    H, V, R = (np.array([p[k] for p in P]) for k in ('home', 'hover', 'rocket')); K = np.array([p['kind'] for p in P]); o = np.array([p['order'] for p in P])
    d.update(P=P, n=n, H=H, V=V, R=R, K=K, o=o, hp=H[:, :3, 3], vp=V[:, :3, 3], rp=R[:, :3, 3], hq=m2q(H[:, :3, :3]), rq=m2q(R[:, :3, :3]))
    vp, rp = d['vp'], d['rp']; rng = np.random.default_rng(7)
    lid = vp[:, 1] > 22 + 0 * vp[:, 1]; lid &= np.abs(H[:, 2, 2]) < .8 ; d['lid'] = lid
    # ---- 让位：像光圈一样打开，中间空出来给火箭，朝镜头那面也让开
    rho, phi = np.hypot(vp[:, 0], vp[:, 1]), np.arctan2(vp[:, 0], vp[:, 1])          # phi 从正后方量，左右为 ±
    ph2 = phi * .72; rh2 = 15.5 + 1.02 * rho; w = vp.copy(); w[:, 0], w[:, 1] = rh2 * np.sin(ph2), rh2 * np.cos(ph2); w[:, 2] = 4 + vp[:, 2] * .92
    w[lid] = vp[lid] + [0, 9, 3]; d['wp'] = w; d['phi'] = phi; d['ph2'] = np.where(lid, np.arctan2(w[:, 0], w[:, 1]), ph2)
    # ---- 插入方向：外壳类沿半径往里推，套环、电芯这些从上面套下来
    ax = np.zeros((n, 3)); r = np.hypot(rp[:, 0], rp[:, 1]); ax[:, :2] = rp[:, :2] / np.maximum(r, 1e-6)[:, None]
    c = r < 1.8; ax[c] = np.stack([np.sign(rp[c, 0] + 1e-9) * .35, np.where(rp[c, 1] >= 0, 1, -1) * .94, 0 * rp[c, 0]], -1)
    boost = (np.abs(rp[:, 0]) > 6.2) & (np.abs(rp[:, 1]) < 2.2); d['boost'] = boost
    up = np.isin(K, ['喇叭环', '高音环', '高音单元', '高音面板', '电芯']) | ((K == '低音单元') & (rp[:, 2] > 20)) | ((K == '转轴套管') & boost); ax[up] = [0, 0, 1]
    bl = K == '风扇叶'; ax[bl] = R[bl, :3, 0]; rail = boost & (K == '铝条'); cx = np.sign(rp[:, 0]) * PT.BO; v = np.stack([rp[:, 0] - cx, rp[:, 1]], -1); nv = np.linalg.norm(v, axis=1); k = rail & (nv > .2); ax[k, :2] = v[k] / nv[k, None]; ax[k, 2] = 0
    d['ax'], d['up'] = ax, up
    gap = np.where(up, 6.5, 5.5); gap[np.isin(K, ['铝条'])] = 7.; gap[np.isin(K, list(SMALL) + ['背光灯珠', '剪刀脚', '硅胶帽'])] = 3.6; d['gap'] = gap
    # ---- 什么时候到：先慢后快，越来越密
    m = np.array([MASS.get(k, .08) for k in K]); d['m'] = m
    a0, a1 = TL.ASSEMBLE + 36., TL.CLICK - 46.; ix = np.argsort(o); wt = np.where(m >= .35, 1., np.where(np.isin(K, ['键帽', '散热片', '风扇叶', '螺丝']), .40, .10)); cw = np.empty(n); cw[ix] = np.cumsum(wt[ix]) / wt.sum()
    big = [i for i in ix if m[i] >= .45 and K[i] != '喇叭环'][:12]; T0 = np.array([192, 197, 201.2, 205, 208.4, 211.4, 214, 216.2, 218.2, 219.8, 221.2, 222.4]); c0 = cw[big]; a0 = 192.
    at = np.where(cw <= c0[-1], np.interp(cw, np.r_[0, c0], np.r_[190.5, T0]), T0[-1] + (a1 - T0[-1]) * ((cw - c0[-1]).clip(0) / (1 - c0[-1])) ** .80) + rng.uniform(-.7, .7, n); at[big] = T0
    # 开头：十块大件一块一块咬上，间隔越来越短，观众先看懂、听懂是在组装；其余的等它们打完头阵再按原来的先后涌上来
    lead = [i for i in ix if K[i] in ('触摸板', '键盘底板', '侧墙', '前后墙')][:len(OPEN)]; b0 = OPEN[-2]; rest = np.ones(n, bool); rest[lead] = False
    at[rest] = b0 + (at[rest] - a0 + .7) * (a1 - b0) / (a1 - a0 + .7); at[lead] = OPEN; d['lead'] = np.array(lead)
    last = np.argsort(o)[-4:]; at[last] = [TL.CLICK - 25, TL.CLICK - 24, TL.CLICK - 22.6, TL.CLICK]; d['last'] = last[-1]
    dur = np.interp(at, [a0, a1], [25., 18.]) * (1 + .12 * (m - .3)); ins = np.interp(at, [a0, a1], [7., 4.2]) + 1.5 * m; dur[last] = [20, 20, 20, 47]; ins[last] = [6, 6, 6, 21]
    # 喇叭圆盘：整盘飞来、落稳，再从里往外一圈圈拔起来，变成箭头和喷管。同心圆只滑动，不会互相碰
    grp = np.full(n, -1); base = rp[:, 2].copy(); tel = np.zeros(n); g = 0
    for kd, cnt in (('喇叭环', len(PT.geo.BIG)), ('高音环', len(PT.geo.SML))):
        ids = np.where(K == kd)[0]
        for xy in {(round(float(H[i, 0, 3]), 2), round(float(H[i, 1, 3]), 2)) for i in ids}:
            k = [i for i in ids if abs(H[i, 0, 3] - xy[0]) < .02 and abs(H[i, 1, 3] - xy[1]) < .02]; k.sort(key=lambda i: -np.linalg.norm(rp[i] * 0) + int(P[i]['mesh'][5:])); z0 = rp[k, 2].min(); nose = kd == '喇叭环' and z0 > 20
            land = TL.CLICK - 43. if nose else at[k].min(); grp[k] = g; g += 1; base[k] = z0; rise = np.array([rp[i, 2] - z0 for i in k]); rk = rise / max(rise.max(), 1e-6)
            sp = 13. if nose else 9.; tel[k] = land + 3 + rk * sp; at[k] = land; dur[k] = 34 if nose else 26; ins[k] = 7 if nose else 6
    d['grp'], d['base'], d['tel'] = grp, base, tel
    d['at'], d['dur'], d['ins'] = at, dur, ins
    d['scr'] = np.isin(K, ['螺丝', '小螺丝']); d['spin'] = np.where(d['scr'], 2 * PI * 1.5, 0.); d['spin'][last[-1]] = 2 * PI * 2.5
    rx = rng.normal(size=(n, 3)); d['rax'] = rx / np.linalg.norm(rx, axis=1)[:, None]; d['tum'] = np.where((m < .32) & (grp < 0), rng.uniform(.6, 1., n), 0.); d['ph'] = rng.uniform(0, 2 * PI, n)
    # 炸开：上层先走，下层跟着，顺序不乱，所以不互相穿
    z = vp[:, 2]; d['dly'] = np.where(lid, 0, 2.6 * (1 - np.clip((z - 2) / 35, 0, 1)))
    # 咬合时的震动，只算有分量的
    hv = np.argsort(-m * (d['K'] != '喇叭环'))[:260]; d['hv'] = hv
    return d

def drift(f, d):
    """悬停的轻轻浮动，周期正好等于循环长度；相邻零件一起动，不会互相碰。"""
    a = 2 * PI * (f - TL.HOVER) / TL.LOOP; p = d['vp']; w = p[:, 0] * .10 + p[:, 1] * .13 + p[:, 2] * .05
    o = np.stack([.16 * np.sin(a + w * .7 + 1), .14 * np.cos(a + w * .8), .34 * np.sin(a + w)], -1)
    ang = np.where(d['m'] < .35, .045, .012) * np.sin(a + d['ph']); return o, ang

def burst(u):
    """炸开的进度：两帧内冲出去，冲过头一点再稳住。u 是炸开后的帧数。"""
    u = np.maximum(u, 0); e = 1 - np.exp(-u / 6.2) * (np.cos(u * .105) + .10 * np.sin(u * .105)); w = ss(26, 44, u); return e * (1 - w) + w

def pose(f):
    d = D(); n = d['n']; pos, q = d['hp'].copy(), d['hq'].copy()
    if f <= TL.EXPLODE: return build(pos, q)
    u = f - TL.EXPLODE - d['dly']; e = burst(u)[:, None]; pos = d['hp'] + (d['vp'] - d['hp']) * e
    wgt = ss(TL.EXPLODE + 10, TL.HOVER - 4, f); o, ang = drift(f, d); out = 1 - ss(TL.ASSEMBLE, TL.ASSEMBLE + 26, f)
    # 飞出去时小件翻一两下，到位前翻回原姿态
    tb = np.where(np.isin(d['K'], ['风扇叶', '风扇轮毂', '排线', '线束']), 0, d['tum']) * .55 * np.sin(np.clip(u / 30, 0, 1) * PI) ** 2 * np.sin(np.clip(u / 30, 0, 1) * PI * 1.5 + .3) * np.clip((u - 5) / 5, 0, 1)
    q = qmul(axq(d['rax'], tb + ang * wgt * out), q); pos = pos + o * wgt * out
    if f > TL.ASSEMBLE:
        lag = np.clip(np.hypot(d['vp'][:, 0], d['vp'][:, 1]) / 30, 0, 1) * 8; g = s5(0, 24, f - TL.ASSEMBLE - (8 - lag) * .5)
        # 光圈打开走弧线，不直穿中间
        rho0, ph0 = np.hypot(pos[:, 0], pos[:, 1]), np.arctan2(pos[:, 0], pos[:, 1]); ph0 = d['phi'] + (ph0 - d['phi'] + PI) % (2 * PI) - PI; w = d['wp']; rho1, ph1 = np.hypot(w[:, 0], w[:, 1]), d['ph2']
        rho = rho0 + (rho1 - rho0) * g; ph = ph0 + (ph1 - ph0) * g; hold = np.stack([rho * np.sin(ph), rho * np.cos(ph), pos[:, 2] + (w[:, 2] - pos[:, 2]) * g], -1)
        t0 = d['at'] - d['dur']; v = np.clip((f - t0) / (d['dur'] - d['ins']), 0, 1); gr = d['grp'] >= 0; rp = d['rp'].copy(); rp[:, 2] = d['base']; st = rp + d['ax'] * d['gap'][:, None]
        rs, ps = np.hypot(st[:, 0], st[:, 1]), np.arctan2(st[:, 0], st[:, 1]); ps = np.where(rs < .5, ph, ps); dp = (ps - ph + PI) % (2 * PI) - PI
        ez, ep, er = s5(0, np.where(gr, .55, .78), v), s5(.02, .9, v), s5(np.where(gr, .30, .22), 1, v)
        z = hold[:, 2] + (st[:, 2] - hold[:, 2]) * ez + 3.2 * np.sin(PI * v) * (d['m'] < .5) * ~gr; r = rho + (rs - rho) * er; p = ph + dp * ep
        fly = np.stack([r * np.sin(p), r * np.cos(p), z], -1); lv = v[d['lead']]; fly[d['lead'], 1] -= FWD * np.sin(PI * lv) ** .7; fly[d['lead'], 2] += UP * np.sin(PI * lv) ** 1.0; s = np.clip((f - (d['at'] - d['ins'])) / d['ins'], 0, 1); k = d['last']
        si = np.where(d['scr'], s, s ** 2.2); q0 = f - TL.CLICK; si[k] = .86 * np.clip((q0 + 21) / 16, 0, 1) + .14 * np.clip((q0 + 2) / 2, 0, 1) ** 2; fly = fly + (rp - st) * si[:, None]; pull = np.clip((f - d['tel'] + 3.2) / 3.2, 0, 1); pull = pull * pull * (2.2 - 1.2 * pull); lift = (d['rp'][:, 2] - d['base']) * pull * gr; fly[:, 2] += lift; pos = np.where((v > 0)[:, None], fly, hold)
        rq = qmul(d['rq'], axq(np.tile([0., 0, 1], (n, 1)), d['spin'] * (1 - si))); tw = axq(d['rax'], d['tum'] * 1.1 * np.sin(PI * v) ** 2); q = slerp(q, rq, s5(.05, .97, v)); q = qmul(tw, q)
        done = s >= 1; end = rp.copy(); end[:, 2] += lift; pos[done] = end[done]; q[done] = d['rq'][done]
        # 重的撞上去，整枚火箭跟着轻轻一颤
        h = d['hv']; tt = f - d['at'][h]; a = np.where(tt >= 0, np.exp(-tt / 1.6) * np.cos(tt * 1.9), 0) * d['m'][h] * .035; j = -(d['ax'][h] * a[:, None]).sum(0); tl = f - TL.CLICK
        if tl >= 0: j = j + np.array([0, .10, 0]) * math.exp(-tl / 1.8) * math.cos(tl * 1.7)
        j[2] = max(j[2], 0); pos[done] += np.clip(j, -.12, .12)
    if f >= TL.IGNITE:
        import smoke_sim as SM
        pos = pos + np.array([0, 0, float(SM.rocket_z(f))]) + np.r_[np.asarray(SM.rocket_shake(f), float).ravel(), 0, 0][:3] * [1, 1, 1]
    return build(pos, q)

def build(p, q): M = np.tile(np.eye(4), (len(p), 1, 1)); M[:, :3, :3] = q2m(q); M[:, :3, 3] = p; return M

# ------------------------------------------------------------ 镜头。整段一个镜头不切
def loop_cam(f):
    a = 2 * PI * (f - TL.HOVER) / TL.LOOP
    return np.array([4 + 16 * math.sin(a), -44 - 7 * math.cos(a), 47.5 + 4.5 * math.cos(a)]), np.array([.5 + 3.5 * math.sin(a + .4), 7.5, 22.5 - 2 * math.cos(a)]), 29., .09
def key(f, ks):
    """逐段 s5 过渡的关键帧。"""
    if f <= ks[0][0]: return np.array(ks[0][1], float)
    for (a, x), (b, y) in zip(ks, ks[1:]):
        if f <= b: return np.array(x, float) + (np.array(y, float) - np.array(x, float)) * float(s5(a, b, f))
    return np.array(ks[-1][1], float)
STILL_CAM = np.array([17, -76, 34.5, 0, .5, 10.2, 44, .10])
def screw_at(f):
    """最后那颗螺丝此刻在哪，特写时焦点跟着它走。"""
    return pose(f)[D()["last"], :3, 3]
def camera(f):
    C = TL.CLICK
    lp = np.r_[loop_cam(f)[0], loop_cam(f)[1], 29., .075]
    wide = lambda f: np.r_[111 * math.sin(math.radians(ang(f))), -111 * math.cos(math.radians(ang(f))), 47, 0, 0, 25.0, 39, .12]
    ang = lambda f: float(np.interp(f, [TL.ASSEMBLE, C - 20], [-26, 20]))
    if f <= TL.HOVER:
        c = STILL_CAM + (lp - STILL_CAM) * float(s5(TL.EXPLODE - 2, TL.HOVER, f)); w = float(s5(TL.EXPLODE - 1, TL.EXPLODE + 11, f) * (1 - s5(TL.EXPLODE + 20, TL.HOVER, f)))
        c[5] += PULL[1] * w; c[:3] = c[3:6] + (c[:3] - c[3:6]) * (1 + PULL[0] * w)      # 炸开时镜头往后让，最上面一层键帽也留在画面里
    elif f <= TL.HOVER + TL.LOOP: c = lp
    else:
        c = lp + (wide(f) - lp) * float(s5(TL.ASSEMBLE, TL.ASSEMBLE + 44, f))
        near = np.array([4.6, -13.6, 24.9, .02, -4.3, 22.96, 78, .13]); end = np.array([7, -119, 21, 0, 0, 27.2, 38, .16])
        g = float(s5(TL.LIFTOFF - 6, TL.FULL_SMOKE - 3, f)); end = end + (np.array([0, -95, 24, 0, 0, 24, 37, .16]) - end) * g
        c = c + (near - c) * float(s5(C - 28, C - 8, f)); c = c + (end - c) * float(s5(C + 2, C + 21, f))
        c[5] += 3.5 * float(s5(TL.LIFTOFF + 2, TL.LIFTOFF + 22, f) * (1 - s5(TL.LIFTOFF + 24, TL.FULL_SMOKE - 3, f)))
    foc = np.linalg.norm(c[:3] - c[3:6]) if f <= TL.EXPLODE else None
    p, at = c[:3], c[3:6]
    tgt = np.linalg.norm(p - at); s = float(s5(C - 26, C - 10, f) * (1 - s5(C + 3, C + 20, f))); tgt += (((screw_at(f) - p) @ (at - p) / np.linalg.norm(at - p) if s > 0 else tgt) - tgt) * s
    lp_w = float(s5(TL.EXPLODE, TL.HOVER, f) * (1 - s5(TL.ASSEMBLE, TL.ASSEMBLE + 40, f))); tgt += (tgt * .93 - tgt) * lp_w
    u = f - TL.EXPLODE           # 炸开那一下镜头被震退
    if 0 < u < 30: a = .55 * math.exp(-u / 5) * min(u, 1); p = p + a * np.array([math.sin(u * 2.1), -1.6, math.sin(u * 2.7 + 1)]); at = at + a * .5 * np.array([math.sin(u * 2.4 + 2), 0, math.sin(u * 1.9)])
    # 点火时镜头跟着抖
    if f >= TL.IGNITE:
        a = .16 * math.exp(-(max(0, f - TL.LIFTOFF)) / 40); p = p + a * np.array([math.sin(f * 2.3), math.sin(f * 1.7 + 1), math.sin(f * 2.9 + 2)]); at = at + a * .6 * np.array([math.sin(f * 2.1 + 3), 0, math.sin(f * 2.6)])
    return p, at, float(c[6]), float(c[7]), float(tgt)
def cam_matrix(f):
    p, at, *_ = camera(f); z = p - at; z /= np.linalg.norm(z); x = np.cross([0, 0, 1], z); x /= np.linalg.norm(x); y = np.cross(z, x); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, p; return m
def light_w(f):
    """三套灯的比例：电脑、悬停、火箭。"""
    a, b = float(ss(TL.EXPLODE, TL.EXPLODE + 30, f)), float(ss(TL.ASSEMBLE + 4, TL.ASSEMBLE + 60, f)); return 1 - a, a * (1 - b), b

def exit_frame():
    """喷口第一次越过画面上沿的那一帧。镜头和火箭速度改了，它自己跟着变。"""
    import smoke_sim as SM
    for f in range(TL.LIFTOFF, TL.END):
        q = np.linalg.inv(cam_matrix(f)) @ np.r_[SM.nozzle(f), 1]
        if -q[2] > 0 and q[1] / -q[2] * camera(f)[2] / 36 * TL.W / TL.H > .5: return f
    return TL.FULL_SMOKE
def events():
    """给声音用的事件表。每项：frame 坐实，start 起飞，land 停止飞行（喇叭圆盘先整盘落下再一圈圈拔起，拔起不算飞），kind、mass、pan。最后一颗螺丝不在里面。"""
    d = D(); c = d['rp']; out = []
    for i in range(d['n']):
        if i == d['last']: continue
        rise = d['grp'][i] >= 0 and c[i][2] - d['base'][i] > .02; land = float(d['at'][i]); f = float(d['tel'][i]) if rise else land; m = cam_matrix(f); q = np.linalg.inv(m) @ np.r_[c[i], 1]; k = str(d['K'][i]); ms = float(d['m'][i])
        if d['grp'][i] >= 0: ms = min(1., ms + .25) if not rise else ms * (1.1 - .6 * min((c[i][2] - d['base'][i]) / 11., 1))      # 圆盘落下是一整摞，沉；往上拔的圈越来越小，越来越脆
        out.append(dict(frame=f, start=land - float(d['dur'][i]), land=land, kind=SND.get(k, '小件' if d['m'][i] < .15 else '铝'), mass=ms, pan=float(np.clip(q[0] / max(-q[2], 1) * 2.0, -.9, .9))))
    return dict(parts=int(d['n']), screw_start=TL.CLICK - 21, exit_frame=exit_frame(), events=sorted(out, key=lambda e: e['frame']))
