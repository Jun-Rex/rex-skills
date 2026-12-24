"""跑步。先定好每只蹄子哪一刻落在世界哪一点，再让身体去配合，所以着地的蹄子一动不动，不会打滑。

一个步周期（相位 0 到 1）按右前领先算：
  袭步  左后 0 → 右后 .14 → 左前 .33 → 右前 .49，之后四条腿收在身子底下腾空一次，再轮到左后
  慢跑  左后 0 → 右后和左前同时 .27 → 右前 .52，腾空更短
  慢步  左后 0 → 左前 .25 → 右后 .50 → 右前 .75，不腾空
后腿着地前身抬起，前腿着地前身下沉低头，腾空时背弓、身体最高，伸展时背塌、身体最低最长。

用法
  poses, contacts = gait.plan(range(72, 288), shots.run_x, lambda f: gait.HORSE['春'], 马)
  整条路：style_of = lambda f: gait.blend(shots.season(float(shots.run_x(f))))；两套之间过渡用 gait.mix(a, b, t)；小羊用 gait.lamb(0 笨拙 到 1 稳)
  灯笼怎么晃：gait.lamp(马, poses, 挂绳长)，已经压过急颠；循环用 gait.loop_lamp
  跳水坑写 jumps=[(水坑中心 x, 滞空秒数, 高度米)]，步子会提前自己凑好，后腿在坑前蹬、前腿过了坑才落
  之后照常 马.springs(poses) 再 马.bake(frames, poses)
contacts 是 [(帧, 腿名, x, y, z, 力度)]，帧带小数，力度大约 0 到 1.2，给声音和水花雪粉用。
"""
import numpy as np
from rig import LEGS

FPS = 24
SUB = 16              # 每帧切多细来找落地离地的时刻
#            左后  右后  左前  右前
ORDER = ('HL', 'HR', 'FL', 'FR')
OFF = dict(慢步=(0., .50, .25, .75), 慢跑=(0., .27, .27, .52), 袭步=(0., .14, .33, .49), 蹦=(0., .05, .15, .21))

# ---------- 风格 ----------
BASE = dict(
    freq=2.3, duty=.23,          # 每秒几个步周期；一只蹄子着地占多少
    gait=2., hop=0.,             # 0 慢步 1 慢跑 2 袭步，中间可以混；hop 往四腿一起蹦那边混
    liftF=.52, liftH=.42,        # 前后蹄抬多高（占腿长）
    reach=.42, trail=.42,        # 前腿往前够、后腿往后蹬多出来的一截（占腿长）
    bob=.055, hang=.35,          # 身体上下（半幅，米）；腾空时多停一会儿
    pitch=.135, lean=0.,         # 身体前后俯仰（半幅，弧度）；整体前倾是负
    bend=.30, bend0=0.,          # 背一弓一塌
    stretch=.085, land=.055,     # 前后拉长；落地压扁
    low=.03,                     # 整个身子放低多少米
    neck=-.12, head=-.10, nod=.13,   # 脖子和头的默认角度；点头幅度
    ears=.40, flap=.22, spread=.10,  # 耳朵往后贴多少、扇多少、外张多少
    roll=.02, yaw=.02, sway=.0,  # 左右歪、扭、整体左右晃（米）
    tired=0., stiff=0.,          # 疲惫；腿僵（抬腿时不怎么弯）
    jitter=0., stumble=0.,       # 步子乱；隔几步踉跄一下
    breath=.015, breathf=0.,     # 胸口起伏；0 是跟步子一起喘，否则每秒几次
    steady=.80,                  # 脖子替嘴抵消多少上下颠，灯才不会甩飞
    droop=0.,                    # 尾巴鬃毛往下耷拉多少，springs 会用
)
def style(**k): d = dict(BASE); d.update(k); return d
def mix(a, b, t):
    """两套风格按 t 混合，0 是 a，1 是 b。"""
    return {k: a[k] * (1 - t) + b[k] * t for k in BASE}

HORSE = dict(
    春=style(freq=2.35, duty=.22, bob=.062, pitch=.16, bend=.34, hang=.42, low=-.012, neck=-.02, head=-.08, liftF=.66, liftH=.50, ears=.25, flap=.30, land=.05),
    雨=style(freq=2.45, duty=.235, bob=.038, pitch=.11, bend=.26, low=.035, lean=-.05, neck=-.46, head=-.30, nod=.08, ears=.85, flap=.12, liftF=.48, liftH=.40, stretch=.07, tired=.12),
    麦=style(freq=2.20, duty=.215, bob=.056, pitch=.17, bend=.44, hang=.45, low=.005, neck=-.16, head=-.04, reach=.48, trail=.52, stretch=.13, liftF=.56, liftH=.50, ears=.55, flap=.25, nod=.15),
    秋=style(freq=2.25, duty=.245, gait=1.75, bob=.046, pitch=.145, bend=.27, low=.02, neck=-.32, head=-.16, nod=.17, ears=.55, flap=.20, liftF=.44, liftH=.36, tired=.42, jitter=.25, breath=.035, land=.07, droop=.3),
    雪=style(freq=1.75, duty=.38, gait=.85, bob=.034, hang=.0, pitch=.115, bend=.15, low=.035, lean=-.05, neck=-.86, head=-.42, nod=.17, ears=1.0, flap=.10, spread=.45, liftF=.30, liftH=.22,
             reach=.12, trail=.20, stretch=.04, land=.07, roll=.05, yaw=.035, sway=.02, tired=1., jitter=.6, stumble=1., breath=.055, breathf=2.4, droop=1.),
    走=style(freq=1.50, duty=.60, gait=0., bob=.012, hang=0., pitch=.03, bend=.05, low=.045, neck=-.62, head=-.34, nod=.09, ears=.75, flap=.06, spread=.35, liftF=.24, liftH=.18,
             reach=.06, trail=.08, stretch=.01, land=.02, roll=.05, yaw=.03, sway=.025, tired=.9, jitter=.3, breath=.055, breathf=1.9, droop=1.),
)
LAMB = dict(
    笨拙=style(freq=2.70, duty=.31, gait=2., hop=1., bob=.080, hang=.30, pitch=.12, bend=.08, low=.01, neck=.10, head=.02, nod=.10, ears=-.1, flap=.55, spread=.5, liftF=.34, liftH=.34,
              reach=.06, trail=.06, stretch=.05, land=.10, roll=.17, yaw=.10, sway=.06, stiff=.9, jitter=.9, stumble=.7, breath=.02),
    稳=style(freq=2.90, duty=.22, bob=.075, hang=.42, pitch=.15, bend=.30, low=.03, neck=-.05, head=-.04, liftF=.58, liftH=.48, ears=.45, flap=.40, spread=.3, land=.06),
)
def blend(w):
    """按各季占比混合，直接吃 shots.season(x) 的结果。"""
    return {k: sum(v * HORSE[n][k] for n, v in w.items()) for k in BASE}
def lamb(t): return mix(LAMB['笨拙'], LAMB['稳'], float(np.clip(t, 0, 1)))

# ---------- 小工具 ----------
def sm(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def rnd(*k):
    """固定种子的随机数，-1 到 1。"""
    return np.random.default_rng([int(abs(i) * 2 + (i < 0)) for i in k]).uniform(-1, 1)
def call(fn, a):
    if fn is None: return np.zeros(len(a))
    if np.isscalar(fn): return np.full(len(a), float(fn))
    try:
        r = np.asarray(fn(a), float)
        if r.shape == a.shape: return r
    except Exception: pass
    return np.array([float(fn(t)) for t in a])
def hermite(xs, ys, x, d0=0., d1=0.):
    """过这些点的平滑曲线，不会冲过头；两端给斜率。"""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float); h = np.diff(xs); m = np.diff(ys) / h; d = np.empty(len(xs))
    for i in range(1, len(xs) - 1):
        a, b = m[i - 1], m[i]; d[i] = 0. if a * b <= 0 else 3 * (h[i - 1] + h[i]) / ((2 * h[i] + h[i - 1]) / a + (h[i] + 2 * h[i - 1]) / b)
    d[0], d[-1] = d0, d1; i = int(np.clip(np.searchsorted(xs, x) - 1, 0, len(h) - 1)); t = (x - xs[i]) / h[i]
    return (1 + 2 * t) * (1 - t) ** 2 * ys[i] + t * (1 - t) ** 2 * h[i] * d[i] + t * t * (3 - 2 * t) * ys[i + 1] + t * t * (t - 1) * h[i] * d[i + 1]

def offsets(st):
    """四条腿的落地相位，顺序同 ORDER。st 里可以是数组。"""
    g, h = np.clip(st['gait'], 0, 2), st['hop']; out = []
    for i in range(4):
        w, c, r = OFF['慢步'][i], OFF['慢跑'][i], OFF['袭步'][i]
        o = np.where(g < 1, w + (c - w) * g, c + (r - c) * (g - 1)); out.append(o * (1 - h) + OFF['蹦'][i] * h)
    return out

# ---------- 主体 ----------
def plan(frames, x_of, style_of, rig, ground=None, y=0., jumps=(), phase0=None, seed=1, periodic=0):
    """frames 帧号；x_of(f) 身体中心的 x；style_of(f) 风格字典；ground(x) 地面高度；y 数或函数。
    phase0 开头在步周期的哪里，不写就自己定：站着起步从 .16 开始（前腿先抬、后腿蹬出去），跑着接入从 .9（腾空）开始。
    periodic 给循环用，随机数每这么多个步周期重复一次。"""
    fr = np.asarray(list(frames), float); f0, f1 = fr[0], fr[-1]; J = rig.J; root = np.array(J['root'], float); ORG = {n: np.array(J[n]['foot'], float) - root for n in LEGS}
    leg = J['FL']['top'][2] - J['FL']['foot'][2]; U = leg / .50                     # 小羊按腿长缩小
    PAD = 60; G = np.arange((f1 - f0 + 2 * PAD) * SUB + 1) / SUB + f0 - PAD; ins = (G >= f0) & (G <= f1)
    X = np.interp(G, G[ins], call(x_of, G[ins])); a = float(call(x_of, np.array([f0 + 1.]))[0] - call(x_of, np.array([f0]))[0]) if f1 > f0 else 0.
    b = float(call(x_of, np.array([f1]))[0] - call(x_of, np.array([f1 - 1.]))[0]) if f1 > f0 else 0.
    X = np.where(G < f0, X + a * (G - f0), np.where(G > f1, X + b * (G - f1), X))    # 段外照头尾的速度接着跑，剪在哪都不会突然刹住
    Y = call(y, np.clip(G, f0, f1)); v = np.gradient(X, G) * FPS
    raw = [style_of(f) if callable(style_of) else style_of for f in fr]; S = {k: np.interp(G, fr, [r.get(k, BASE[k]) for r in raw]) for k in BASE}
    go = sm(.05 * U, .55 * U, v)                                                     # 停下来步子也停
    # 跑得比这套风格该有的速度慢，身体就颠得小一点（下面 am 里用）
    phi = np.concatenate([[0], np.cumsum(((S['freq'] * go)[1:] + (S['freq'] * go)[:-1]) / 2 / SUB / FPS)]); phi += (phase0 if phase0 is not None else (.16 if np.interp(f0, G, go) < .05 else .9)) - np.interp(f0, G, phi)
    off = offsets(S); at = lambda t, A: np.interp(t, G, A)

    # 跳跃：在「后腿刚蹬完、前腿还没落」那一刻插进一段滞空
    holds = []; prev = G[0]
    for x0, sec, H in sorted(jumps):
        tm = float(np.interp(x0, np.maximum.accumulate(X), G)); d = sec * at(tm, S['freq']); t0 = tm - sec * FPS / 2
        p = float(at(tm, off[1]) + at(tm, S['duty'])); want = p; now = at(t0, phi) - sum(h[1] for h in holds)
        K = round(now - want); dl = K + want - now; w0 = max(prev, t0 - 2.6 * FPS / at(tm, S['freq'])); phi = phi + dl * sm(w0, t0, G)
        holds.append((K + p, d, H, t0, t0 + sec * FPS)); prev = t0 + sec * FPS
    chi = phi.copy(); base = 0.
    for p, d, H, t0, t1 in holds:                                                     # 滞空那段身体几乎停在舒展的姿势上
        q = phi - base; chi = np.where(q < p, chi, np.where(q < p + d, p + (q - p) / d * .03, q - d + .03)); base += d - .03
    KN = range(int(np.floor(chi[0])) - 2, int(np.ceil(chi[-1])) + 2); kk = lambda k: k % periodic if periodic else k

    # 每条腿的 [落地, 离地, 落点]
    hmax = .52 * leg; ev = {}; track = 1 - .10 * np.clip(S['gait'], 0, 1)
    ramp = np.arange(len(G)) * 1e-9; open_ = max(.62 * U - (ORG['FL'][0] - ORG['HL'][0]), 0) / 2     # 身子短的，跑起来前后腿各往外让一点，收腿时不打架
    for i, n in enumerate(ORDER):
        u = np.maximum.accumulate(chi - off[i]) + ramp; ud = np.maximum.accumulate(chi - off[i] - S['duty']) + ramp; L = []
        def put(L, t, lo, r):
            g = np.linspace(t, lo, max(25, int((lo - t) * 4))); xs = at(g, X); c = float(np.median(xs)) if lo - t > 24 else xs.mean(); far = g[xs - c > hmax]
            if len(far): lo = max(float(far[0]), t + 1.2); xs = at(np.linspace(t, lo, 60), X); c = float(np.median(xs)) if lo - t > 24 else xs.mean()   # 身体走远了就提前抬脚
            c = min(c, at(t, X) + hmax); j = at(t, S['jitter']); sh = (.03 * U - open_ if n[0] == 'H' else open_) * at(t, np.clip(S['gait'], 0, 1)) * at(t, go)
            px = c + ORG[n][0] + sh + r[2] * .05 * j * U; py = at(t, Y) + ORG[n][1] * (1 + at((t + min(lo, t + 24)) / 2, go) * (at(t, track) * (.89 if n[0] == 'F' else 1.11) - 1)) + r[3] * .035 * j * U
            dy = (at(t + 2, Y) - at(t - 2, Y)) / max(at(t + 2, X) - at(t - 2, X), .05); L.append([t, lo, px, py, float(call(ground, np.array([px]))[0]), float(np.arctan(np.clip(dy, -1, 1)))])
        for k in KN:
            r = [rnd(seed, kk(k), i, j) for j in range(4)]; est = float(np.interp(k, u, G)); j = at(est, S['jitter'])
            e = k + r[0] * .055 * j * (1 if i else .4); l = e + r[1] * .02 * j
            for p, *_ in holds:                                                       # 起跳那一步，后腿必须先离地，前腿必须后落地
                o = at(est, off[i]); D = at(est, S['duty'])
                if n[0] == 'H' and e + o < p < l + o + D + .02: l = min(l, p - o - D - .004)
                if n[0] == 'F' and e + o < p + .03 < e + o + D: l += p + .034 - o - e; e = p + .034 - o
            t = float(np.interp(e, u, G)); lo = float(np.interp(l, ud, G)); lo = max(lo, t + 1.2)
            if L and t < L[-1][1] + 2: L[-1][1] = t - 2.
            if L and t - L[-1][1] > 17 and not any(a0 < t and b0 > L[-1][1] for *_, a0, b0 in holds):               # 停过步：悬着的腿先放下站好，要走了再抬
                put(L, L[-1][1] + 9, t - 6.5, r)
            put(L, t, lo, r)
        ev[n] = L

    # 身体
    poses = []; mean = {n: off[i] for i, n in enumerate(ORDER)}
    mid = (off[0] + off[1] + off[2] + off[3]) / 4 + S['duty'] / 2                     # 前后腿着地的正中间，身体最低最长的那一刻
    hits = sorted((q[0], n, q) for n in ORDER for q in ev[n] if q[1] - q[0] < 40)
    def force(t, n):
        w = np.clip(at(t, S['gait']), 0, 1); s = {'HL': 1., 'HR': .75, 'FL': .85, 'FR': .95}[n]
        w = (.32 + .68 * w) * s * (.75 + .25 * at(t, S['bob']) / .055) * (1 + .15 * at(t, S['tired'])) * float(sm(.05, .8 * U, at(t, v)))
        return w * (1 + .5 * sum(1. for *_, t1 in holds if n[0] == 'F' and -1 < t - t1 < 6))
    for f in fr:
        st = {k: float(at(f, S[k])) for k in BASE}; am = float(at(f, go) * (.6 + .4 * np.clip(at(f, v) * st['duty'] / (st['freq'] * .88 * leg), 0, 1))); ph = float(at(f, chi)); g = np.clip(st['gait'], 0, 1); T = st['tired']
        ps = ph - float(at(f, mid)); h = st['hang']; warp = lambda q: q + h * np.sin(2 * np.pi * q) / (2 * np.pi)
        c1, s1 = np.cos(2 * np.pi * warp(ps)), np.sin(2 * np.pi * warp(ps)); lag = lambda d: np.sin(2 * np.pi * warp(ps - d))
        w2 = np.cos(4 * np.pi * (ph + .02)); w2l = np.cos(4 * np.pi * (ph - .06)); w1 = np.sin(2 * np.pi * (ph - .15))   # 慢步每个步周期起伏两次
        k = int(np.floor(ps)); vary = 1 + .16 * st['jitter'] * rnd(seed, 91, kk(k)); vary2 = 1 + .16 * st['jitter'] * rnd(seed, 91, kk(k + 1)); vary += (vary2 - vary) * sm(.6, 1, ps - k)
        imp = sum(force(t, n) * float(np.where(f < t, 0, sm(0, 1.1, f - t) * np.exp(-max(f - t - 1.1, 0) / 2.4))) for t, n, _ in hits if -1 < f - t < 14); imp = 1.5 * (1 - np.exp(-imp / 1.5))
        z = am * vary * (st['bob'] * U * (-c1 * g + .35 * w2 * (1 - g))) - st['low'] * U - imp * st['land'] * U * .28
        pit = am * vary * st['pitch'] * (-s1 * g + .8 * w2l * (1 - g)) + st['lean'] * am
        hop = st['hop']; rock = np.sin(np.pi * (ps + .15))                                  # 蹦的时候一步歪左一步歪右
        rol = am * (st['roll'] * ((np.cos(2 * np.pi * (ps - .1)) * (1 - hop) + 1.25 * rock * hop) * g + w1 * (1 - g)) + st['jitter'] * .05 * (rnd(seed, 92, kk(k)) * (1 - sm(.5, 1, ps - k)) + rnd(seed, 92, kk(k + 1)) * sm(.5, 1, ps - k)))
        yw = am * st['yaw'] * np.sin(2 * np.pi * ps + .6); sy = am * st['sway'] * U * (np.sin(2 * np.pi * (ph - .18)) * (1 - hop) - 1.2 * rock * hop)
        bd = am * vary * st['bend'] * (-c1 * g + .3 * w2 * (1 - g)) + st['bend0'] + .05 * T
        se = am * st['stretch'] * c1 * g; sq = 1 - .55 * se - imp * st['land'] * .9; stc = 1 + se + imp * st['land'] * .45
        # 踉跄：每三步一次，落前腿时膝盖一软
        tr = 0.
        if st['stumble'] > 0:
            for q in (k - 1, k, k + 1):
                if q % 3 == 1: e = ps - q - .16; tr += st['stumble'] * am * float(sm(-.16, .06, e) * (1 - sm(.12, .62, e)))
        side = 1 if (k // 3) % 2 else -1
        z -= .075 * U * tr; pit -= .13 * tr; rol += .09 * tr * side; sy += .035 * U * tr * side
        # 跳跃：身体划一道弧，起跳抬头，落地低头
        jz = 0.; jp = 0.; jn = 0.
        for p, d, H, t0, t1 in holds:
            m = (t1 - t0); e = (f - t0 + .22 * m) / (1.44 * m)
            if 0 < e < 1: jz += H * U * np.sin(np.pi * e) ** 1.25; jp += .20 * np.cos(np.pi * e) * np.sin(np.pi * e) ** .5; jn += np.sin(np.pi * e)
            e = (f - t0 + .22 * m); jz -= .05 * U * float(sm(-3.5, -1., e) * (1 - sm(-1., 1.2, e)))                                    # 起跳前先蹲一下
        z += jz; pit = pit * (1 - .5 * jn) + jp; gz = call(ground, at(f, X) + root[0] + np.linspace(-.35, .35, 8) * U); slope = np.polyfit(np.linspace(-.35, .35, 8) * U, gz, 1)[0]
        dy = (at(f + .5, Y) - at(f - .5, Y)) / max(at(f + .5, X) - at(f - .5, X), .02); yw += float(np.arctan(np.clip(dy, -1, 1)) * am)
        # 头和脖子：嘴里叼着灯，幅度收着，点头比身体慢半拍；下巴略收
        nk = st['neck'] + am * vary * st['nod'] * (-lag(.05) * g + .9 * np.cos(4 * np.pi * (ph - .10)) * (1 - g)) - .16 * tr - .10 * imp * st['land'] * 4 + .10 * jn
        hd = st['head'] + am * st['nod'] * (.42 * lag(.14) * g - .4 * np.cos(4 * np.pi * (ph - .16)) * (1 - g)) - .10 * tr + .04 * jn
        nk = np.clip(nk, -1.15, .5); hd = np.clip(hd, -.9, .5)
        flap = am * st['flap'] * (lag(.20) * g + .5 * w2l * (1 - g)); fl2 = am * st['flap'] * (lag(.26) * g + .5 * w1 * (1 - g))
        br = 1 + st['breath'] * ((np.sin(2 * np.pi * st['breathf'] * f / FPS) if st['breathf'] > .2 else np.sin(2 * np.pi * ps + .5)))
        p = rig.pose(pos=np.array([at(f, X) + root[0] + am * .02 * U * s1 * g, at(f, Y) + root[1] + sy, root[2] + gz.mean() + z]), rot=[float(pit + np.arctan(slope)), float(yw), float(rol)],
                     stretch=float(stc), squash=float(sq), breath=float(br), bend=float(bd), neck=[float(nk), float(-.5 * yw), float(-.5 * rol)], head=[float(hd), float(-.8 * yw), float(-.35 * rol - .05 * tr * side)],
                     ears=[[float(st['ears'] + flap + .3 * jn), float(st['spread'] + .3 * abs(fl2))], [float(st['ears'] + fl2 + .3 * jn), float(st['spread'] + .3 * abs(flap))]])
        still = rig.pose(pos=[p['pos'][0], p['pos'][1], root[2] + gz.mean() - st['low'] * U + .8 * jz], rot=[st['lean'] + float(np.arctan(slope)), 0., 0.], neck=[st['neck'], 0., 0.], head=[st['head'], 0., 0.])
        want = rig.solve(still)['mouth'][2, 3] - .06 * U * tr
        for _ in range(3):
            o = rig.solve(p); e = (want - o['mouth'][2, 3]) * st['steady']                 # 只补一部分，留一点点头
            if _ == 0: goal = max(o['mouth'][2, 3] + e, gz.mean() + .60 * U)                    # 嘴别太低，灯笼要离地
            p['neck'][0] = float(np.clip(p['neck'][0] + (goal - o['mouth'][2, 3]) / max(o['mouth'][0, 3] - o['neck'][0, 3], .2 * U), -1.25, .7))
        o = rig.solve(p); p['droop'] = st['droop']; air = []
        for i, n in enumerate(ORDER):
            fore = n[0] == 'F'; L = ev[n]; j = max(int(np.searchsorted([q[0] for q in L], f, 'right')) - 1, 0); t, lo, px, py, pz = L[j][:5]; p['hyaw'][n] = L[j][5]
            if j + 1 < len(L) and L[j + 1][0] - f < .15: t, lo, px, py, pz = L[j + 1][:5]; p['hyaw'][n] = L[j + 1][5]          # 差一点点就落地，直接算落地
            if f <= lo + .2 or j + 1 >= len(L):                                       # 着地：落点一动不动，最后才踮起蹄尖
                q = np.clip((f - t) / max(lo - t, 1e-6), 0, 1); p['foot'][n] = np.array([px, py, pz]); long = lo - t > 24
                p['hoof'][n] = -float((.42 + .15 * g) * (1 - .4 * st['stiff']) * sm(.60, 1., q)) if not long else -float(.5 * sm(lo - 3, lo, f)); continue
            t1, _, qx, qy, qz, hy = L[j + 1]; s = (f - lo) / (t1 - lo); p['hyaw'][n] += (hy - L[j][5]) * s; hx = ORG[n][0]; r0 = px - at(lo, X) - hx; r1 = qx - at(t1, X) - hx
            rc, tl = st['reach'] * leg, st['trail'] * leg; sf = st['stiff']; drag = 1 - .35 * T; vT = (at(t1, X) - at(lo, X)) * .45
            if fore:                                                                    # 前腿：折起来从肚子下带过，再往前够
                rel = hermite([0, .15, .42, .74, .90, 1], [r0, r0 - .10 * tl, -.06 * leg * (1 - sf) + .3 * r0 * sf, r1 + .85 * rc, r1 + .62 * rc, r1], s, -min(vT, .3 * leg), -min(vT, .8 * leg))
                zz = hermite([0, .15, .40, .72, .90, 1], np.array([0, .60, 1, .72 + .1 * g, .26, 0]) * st['liftF'] * leg, s, 0., -.1 * leg)
                hf = hermite([0, .14, .42, .74, .90, 1], np.array([-.57, -1.15 * drag, -1.25 * drag, -.30, .24, 0.]) * (1 - .55 * sf), s)
            else:                                                                       # 后腿：先往后甩，再收到肚子底下
                rel = hermite([0, .16, .44, .76, .90, 1], [r0, r0 - tl, -.12 * leg * (1 - sf) + .3 * r0 * sf, r1 + .08 * leg * g, r1 + .07 * leg * g, r1], s, -min(vT, .6 * leg), -min(vT, .6 * leg))
                zz = hermite([0, .16, .42, .74, .90, 1], np.array([0, .36, 1, .62, .24, 0]) * st['liftH'] * leg, s, 0., -.1 * leg)
                hf = hermite([0, .14, .42, .74, .90, 1], np.array([-.57, -1.12 * drag, -1.10 * drag, -.25, .20, 0.]) * (1 - .5 * sf), s)
            top = o[n + '_up'][:3, 3]; rest = np.array(J[n]['top'], float) - root; ww = float(sm(0, .25, s) * (1 - sm(.75, 1, s)))
            jw = float(sm(0, .12, s) * (1 - sm(.88, 1, s))); body = np.array([at(f, X) + root[0], at(f, Y), gz.mean() + root[2]])
            dt = top - body - rest; x = at(f, X) + root[0] - root[0] + hx + rel + ww * .6 * dt[0]; e = s * s * (3 - 2 * s)
            zf = pz + (qz - pz) * e + zz + ww * .75 * (dt[2] - jz) + jw * jz; gr = float(call(ground, np.array([x]))[0])
            zf = max(zf, gr + .012 * U * float(sm(0, .1, s) * (1 - sm(.9, 1, s))))
            hh = J[n]['ankle'][2] - J[n]['foot'][2]; dz = zf + hh - top[2]; far = sum(rig.leg[n]) * (1.12 + .2 * float(sm(.86, 1, s)) + .2 * (1 - float(sm(0, .12, s))))   # 够不着的地方就少够一点，腿别拉成面条
            lim = np.sqrt(max(far ** 2 - dz ** 2, .01)); x = top[0] + float(np.clip(x - top[0], -lim, lim))
            near = sum(rig.leg[n]) * .66 * float(sm(0, .15, s) * (1 - sm(.85, 1, s))); dx = x - top[0]                   # 也别折得太死，短胖腿折过头会瘪
            if near > abs(dx): room = top[2] - hh - np.sqrt(near ** 2 - dx ** 2); zf = max(room - .02 * leg * np.log1p(np.exp(np.clip((room - zf) / (.02 * leg), -50, 50))), gr + .012 * U * float(sm(0, .1, s) * (1 - sm(.9, 1, s))))
            p['foot'][n] = np.array([x, py + (qy - py) * e + sy * ww + (-.022 if fore else .022) * U * np.sign(ORG[n][1]) * np.sin(np.pi * s) * g, zf]); p['hoof'][n] = float(hf); air.append(n)
        if air: o = rig.solve(p)
        for n in air:                                                                   # 蹄子和小腿别拧成死弯，那样会瘪成爪子
            d = o[n + '_hoof'][:3, 3] - o[n + '_lo'][:3, 3]; a = float(np.arctan2(d[0], -d[2])); e = p['hoof'][n] - a; h = p['hoof'][n] = float(a + .70 * np.tanh(e / .70))
            dip = np.sqrt((.115 * np.sin(h)) ** 2 + (.06 * np.cos(h)) ** 2) - .055 * abs(np.sin(h)) - .06 * np.cos(h)                      # 蹄尖朝下时会往下探，垫高一点别插进地里
            q = p['foot'][n]; q[2] = max(q[2], float(call(ground, q[:1])[0]) + max(dip, 0) * U)
        poses.append(p)
    con = [(float(t), n, float(q[2]), float(q[3]), float(q[4]), float(force(t, n))) for t, n, q in hits if f0 - .5 <= t <= f1 + .5]
    return poses, con

# ---------- 无缝循环 ----------
def loop(rig, n_strides=4, frames_per_stride=10, st=None, speed=None, laps=6, spring=None):
    """小马原地无限跑的一段。返回 (poses, contacts, 往前走了多远)。
    最后一帧的下一帧就是第一帧往前挪这么远，场景按这个距离重复就接得上（想要整 8 米就传 speed=8*24/总帧数）。鬃毛尾巴先跑好几圈，甩稳了再取。"""
    st = dict(st or HORSE['春']); st['freq'] = FPS / frames_per_stride; st['jitter'] = st['stumble'] = 0.; v = speed or 4.7 * rig.J['FL']['top'][2] / .5
    if st['breathf'] > .2: st['breathf'] = round(st['breathf'] * n_strides * frames_per_stride / FPS) * FPS / (n_strides * frames_per_stride)
    N = n_strides * frames_per_stride; D = v * N / FPS
    P, C = plan(range(-N * (laps - 1), N), lambda f: v * np.asarray(f, float) / FPS, st, rig, periodic=n_strides, phase0=.9)
    rig.springs(P, **(spring or {})); return P[-N:], [c for c in C if -1e-6 <= c[0] < N - 1e-6], D

def lamp(rig, poses, length, calm=.45, damp=2.6, drag=.25, **k):
    """跑起来灯笼怎么晃，返回 (n,3,3)。真按嘴的颠簸算，灯会甩得翻过来，所以把挂点的急加速收一收再算；挂的位置还用真的嘴。
    drag 是迎面风把灯往后带多少，跑稳了大约往后斜 15 度。"""
    from rig import pendulum
    from scipy.ndimage import gaussian_filter1d
    m = np.array([rig.solve(p)['mouth'][:3, 3] for p in poses]); q = gaussian_filter1d(m, 4., axis=0, mode='nearest')
    return pendulum(q * [drag, drag, 1] + (m - q) * calm, length, damp=damp, **k)

def loop_lamp(rig, poses, D, length, laps=8, calm=.45, damp=2.6, drag=.25, **k):
    """循环里灯笼怎么晃，首尾也接得上。返回 (n,3,3)。"""
    from rig import pendulum
    m = np.array([rig.solve(p)['mouth'][:3, 3] for p in poses]); n = len(m); t = np.arange(n * laps + 1); m = m[t % n] + np.outer(t // n * D, [1, 0, 0])
    q = np.array([0, 0, 1]) * m[:n].mean(0) + np.outer(t * D / n + (m[:n, 0] - np.arange(n) * D / n).mean(), [1, 0, 0]) + [0, m[:n, 1].mean(), 0]
    return pendulum(q * [drag, drag, 1] + (m - q) * calm, length, damp=damp, **k)[n * (laps - 1):n * laps]
