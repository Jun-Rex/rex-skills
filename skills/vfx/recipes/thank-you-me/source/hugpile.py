"""365 个人抱成一团: 先算好最后每个人站哪、头偏到哪，再算每个人什么时候怎么走进来。
局部原点 = 主角站的地方。主角面朝 -Y，第一个来的面朝 +Y。编号 0 主角, 1 第一个, 2.. 其余按到达先后。"""
import math
import numpy as np
from core import *
from act import *
from hug import *
from timing import K

N = 366   # 主角 + 365
DP = .312   # 主角和第一个人的身体间距
SP = .68   # 其余人的间距（头刚好挨着，中间露出围巾和手臂）
C0 = V(0, -DP / 2, 0)


def _pack():
    rng = np.random.default_rng(31)
    r = np.sqrt((np.arange(N) + .5) / N) * SP * math.sqrt(N / math.pi) * 1.0; a = np.arange(N) * 2.39996 + rng.normal(0, .15, N)
    X = np.stack([r * np.cos(a), r * np.sin(a)], 1) + C0[:2]; X[0] = 0, 0; X[1] = 0, -DP
    # 第二、三个从两侧贴上来
    X[2] = -.345, -.075; X[3] = .13, .365; fix = 4
    for it in range(420):
        d = X[:, None] - X[None]; L = np.sqrt((d**2).sum(-1)) + 1e-6; si = .56 + .18 * np.clip((np.linalg.norm(X - C0[:2], axis=1) - .5) / 1.6, 0, 1); need = (si[:, None] + si[None]) / 2; need[:4, :4] = 0; need[:4, 4:] = need[4:, :4] = .555; np.fill_diagonal(need, 0)   # 里紧外松，外面露得出围巾和手臂
        o = np.clip(need - L, 0, None); X2 = X + ((d / L[..., None]) * o[..., None]).sum(1) * .32
        c = X2 - C0[:2]; X2 -= c * (.010 if it < 330 else .0015); ym = 4.35 + np.clip(np.abs(X2[:, 0]) - 1.0, 0, 9) * 1.6; X2[:, 1] = np.minimum(X2[:, 1], ym); X2[:fix] = X[:fix]; X = X2   # 门前留出一小块，不挤到门上
    o = np.argsort(np.linalg.norm(X[fix:] - C0[:2], axis=1)) + fix; X[fix:] = X[o]
    return X


def _heads(X, z):
    """头互相让开: 每个头是个球，弹簧拉在自己脖子上方"""
    c = X - C0[:2]; L = np.linalg.norm(c, axis=1, keepdims=True) + 1e-6; inw = -c / L
    rest = np.concatenate([X + inw * .075, z[:, None]], 1); rest[0] = .165, -.105, .842; rest[1] = -.165, -.215, .800
    H = rest.copy()
    for it in range(260):
        d = H[:, None] - H[None]; D = np.sqrt((d**2).sum(-1)) + 1e-6; np.fill_diagonal(D, 9); o = np.clip(.486 - D, 0, None)
        H = H + ((d / D[..., None]) * o[..., None]).sum(1) * .30 + (rest - H) * .035; H[:, 2] = np.clip(H[:, 2], .66, .98); H[:2] = rest[:2]
    return H


X = _pack(); _r = np.random.default_rng(5); RAD = np.linalg.norm(X - C0[:2], axis=1)
CR = np.clip(_r.normal(.035, .035, N), 0, .11); CR[:2] = 0; CR[2:4] = .05, .02
Z0 = .845 - CR; H = _heads(X, Z0)
Rmax = RAD.max()

# 到达时刻: 里圈先到，越外越晚，人数随时间越来越多
TA = np.zeros(N); TA[1] = K['抱住']; TA[2] = K['第二个']; TA[3] = K['第三个']
_k = (np.arange(4, N) - 4) / (N - 5); TA[4:] = K['都来'] + (K['圆满'] - .25 - K['都来']) * _k**.62 + _r.normal(0, .07, N - 4) * (.3 + _k)
SPD = _r.uniform(1.25, 2.1, N); FAR = _r.uniform(3.2, 6.6, N) + RAD * .35; PH = _r.random(N); BEND = _r.normal(0, 1, (N, 6))
YAW = np.degrees(np.arctan2(-(C0[0] - X[:, 0]), C0[1] - X[:, 1])) + _r.normal(0, 13, N); YAW[0] = 180; YAW[1] = 0

# 每个人的左右手各搭在谁身上: 靠里、偏左 / 偏右最近的那个
NB = np.full((N, 2), -1)
for i in range(2, N):
    f = V(-math.sin(YAW[i] * R2), math.cos(YAW[i] * R2)); d = X - X[i]; L = np.linalg.norm(d, axis=1); L[i] = 99
    an = np.degrees(np.arctan2(f[0] * d[:, 1] - f[1] * d[:, 0], d @ f))   # 左正
    for s, (lo, hi) in enumerate(((-8, 95), (-95, 8))):
        c = np.where((an > lo) & (an < hi) & (L < .98))[0]
        if len(c): NB[i, s] = c[np.argmin(L[c] + np.abs(an[c] - (38 if s == 0 else -38)) * .004)]
NEAR = [[j for j in np.argsort(np.linalg.norm(H - H[i], axis=1))[1:9] if np.linalg.norm(H[j] - H[i]) < .56] for i in range(N)]


def breath(t, i):
    """抱住以后整团一起慢慢晃、呼吸"""
    a = ramp(t, TA[i] + .3, TA[i] + 1.4); return a * math.sin(2 * math.pi * (t / 3.4 - RAD[i] * .07)), a


def lean_pose(i, k=1., hz=1.):
    """上身怎么歪，头才会落在 H[i]。k 0..1 到位程度"""
    M = rz(YAW[i]).T; o = M @ V(*(H[i, :2] - X[i]), 0) * k; dz = (H[i, 2] - Z0[i])
    b = math.degrees(math.atan2(o[1], .52)); s = math.degrees(math.atan2(o[0], .52))
    return dict(bend=b * 1.15, side=s * 1.05, hr=s * .35, hz=dz * .5 * k, hx=o[0] * .10, hyo=o[1] * .10)


def outsider(i, t):
    """第 i 个人（2 起）在时刻 t 的姿势; 返回 (pose dict, 抱住程度 0..1)"""
    ta = TA[i]; d = X[i] - C0[:2]; u = d / (np.linalg.norm(d) + 1e-6)
    k = t - ta; v = SPD[i]
    # 走进来: 匀速走，最后 0.35 秒缓下来，撞上去时往里冲过头一点再回来
    if k < 0: s = v * (-k) - (v * .35 / 2) * (1 - (1 - min(-k / .35, 1))**2) * 1. if k > -.35 else v * (-k) - v * .175
    else: s = -.030 * math.exp(-k * 5) * math.sin(k * 13)
    F = FAR[i]; over = max(s - F, 0); s = min(max(s, -.03), F); walked = max(s, 0); go = 1 - ramp(over, 0, .25)   # 没轮到时站在远处看着
    th = math.atan2(u[0], -u[1]); th = th * (1 - .30 * ramp(s, .2, F)); r = RAD[i] + s; u2 = np.array([math.sin(th), -math.cos(th)])
    p2 = C0[:2] + u2 * r
    g = ramp(k, -.42, .22)                          # 抱住程度
    w = walk(walked / .50 + PH[i], cyc=.50, arm=.12, lift=.085, bob=.03) if walked > .004 else {}
    yw = math.degrees(math.atan2(u2[0], -u2[1])) if walked > .004 else YAW[i]   # 走路时朝着里面
    p = dict(POSE); p.update(w); mv = min(walked / .15, 1) * go
    for n in ('bend', 'side', 'twist', 'crouch', 'hipx', 'hp', 'flx', 'fly', 'flz', 'flp', 'frx', 'fry', 'frz', 'frp'): p[n] = lerp(POSE[n], p[n], mv)
    L = lean_pose(i, 1.); br, _ = breath(t, i)
    for n, x in L.items(): p[n] = lerp(p[n], x, g)
    p['side'] += br * 1.6; p['bend'] += br * .8
    p['crouch'] = lerp(p['crouch'], CR[i], g); p['x'], p['y'] = p2; dy = (yw - YAW[i] + 180) % 360 - 180; p['yaw'] = YAW[i] + dy * ramp(walked, .05, .9)
    if go < 1:
        q = 1 - go; p['side'] += q * 2.5 * noise1(t, i); p['hr'] += q * 5 * noise1(t * .8, i + 40); p['hp'] += q * 3 * noise1(t * .7, i + 80); p['hipx'] += q * .012 * noise1(t * .9, i)
    # 快到时先张开手
    op = ramp(k, -.75, -.30)
    for sd, a in ((-1, 'l'), (1, 'r')):
        p[a + 'x'] = lerp(p[a + 'x'], sd * .33, op); p[a + 'y'] = lerp(p[a + 'y'], .20, op); p[a + 'z'] = lerp(p[a + 'z'], .66, op)
        p[a + 'ex'] = sd * .9; p[a + 'ez'] = -.6
    e = ramp(k, -.15, .45); q = BEND[i]
    p.update(eo=lerp(1.05, 0 if q[1] > -.9 else .9, e), arc=-1 if q[2] < .3 else 1, mc=lerp(.6, .55 + .2 * q[3], e), mo=lerp(.35 if q[4] > 0 else 0, 0, e), ba=lerp(6, 11 + 4 * q[5], e), blush=.55, hp=p['hp'] + g * (5 if q[0] < .1 else -13), swayf=-.2 * mv)
    return p, g


# ---------------------------------------------------------------- 主角和第一个人的戏
def hero(t):
    """返回 (主角姿势, 第一个人姿势, 主角收手 0..1, 第一个人收手 0..1)"""
    a, w0, w1, h, r, s = K['抱住'], K['擦眼睛'], K['走上来'], K['回抱'], K['第二个'], K['收紧']
    sq = ramp(t, s - .25, s + .1) - .55 * ramp(t, s + .35, s + 1.1); br = ramp(t, h + .6, h + 1.6) * math.sin(2 * math.pi * t / 3.4)
    # 第一个人离主角的距离: 迟疑的第一步，然后越走越快，撞进怀里
    u = min(max((t - w1) / (a - .10 - w1), 0), 1); D0 = 1.62; far = D0 - (D0 - .345) * (u**1.65 * (1.25 - .25 * u))
    k = t - (a - .10); d = far if k < 0 else DP + .033 * math.exp(-k * 7) * math.cos(k * 14) - .012 * sq
    walked = D0 - max(far, .345); mv = ramp(t, w1, w1 + .15) * (1 - ramp(t, a - .15, a + .05))
    A = dict(POSE); W = walk(walked / .47 + .5, cyc=.47, lift=.07, arm=.08, bob=.028)
    for n in W: A[n] = lerp(POSE[n], W[n], mv)
    wipe = keys(t, [(w0 - .5, dict(rx=.05, ry=.215, rz=.70, hp=17, hr=-4, hy=-6, bend=12, slump=.8, eo=0, arc=-1, mc=-.75, mwob=.8, ba=24, tear=.35, tear2=.4)), (w0, dict(rx=.10, hr=2, hy=4, tear=.45)), (w0 + .22, dict(rx=.0, hr=-5, hy=-8, tear2=.1)), (w0 + .46, dict(rx=.12, hr=3, hy=5, tear=.1, rz=.71)),
                    (w0 + .72, dict(rx=.20, ry=.12, rz=.42, hp=7, hr=0, hy=0, bend=7, eo=.72, tear=.0, mwob=.4, mc=-.5)), (w1 + .1, dict(rx=.215, ry=.02, rz=.21, hp=-3, bend=4, slump=.45, eo=.95, mc=-.35, tear2=0)), (w1 + .8, dict(mc=-.1, mwob=.15, eo=1.0, ba=20, slump=.2)), (a - .35, dict(bend=12, hp=-6)), (a, dict(eo=.9, bend=9)),
                    (a + .28, dict(eo=0, arc=-1, hp=6, mc=-.45, mwob=.5, ba=24)), (h + .3, dict(mc=-.1, ba=20, mwob=.15)), (h + 1.5, dict(mc=.42, ba=13, mwob=0))])
    for n, x in wipe.items(): A[n] = x if n not in ('bend', 'hp') else x + A[n] * mv * .5
    g = ramp(t, a - .22, a + .12)                   # 贴住程度
    op = ramp(t, a - .85, a - .30)                  # 张开手
    if t > w1 + .1:
        for sd, n in ((-1, 'l'), (1, 'r')): A[n + 'x'] = lerp(A[n + 'x'], sd * .31, op); A[n + 'y'] = lerp(A[n + 'y'], .24, op); A[n + 'z'] = lerp(A[n + 'z'], .58, op); A[n + 'ez'] = -.6
    A.update(x=0, y=-d, yaw=0); tuck = dict(bend=9 + 2 * sq, side=-17.5 - br * 1.4, hr=-6, hx=-.055, hz=-.03, crouch=.02 + .008 * sq)
    for n, x in tuck.items(): A[n] = lerp(A[n], x, g)
    A['lsh'] = A['rsh'] = .018 * sq + .02 * g; A['swayf'] = -.4 * mv; A['blush'] = .6
    # 主角
    P = dict(POSE); hit = math.exp(-max(t - (a - .06), 0) * 4.2) * math.sin(max(t - (a - .06), 0) * 11) if t > a - .06 else 0
    pk = keys(t, [(w0 - 1, dict(slump=.75, hp=5, ba=12, mc=-.12, eo=.95, bend=4, side=0, hr=0, hy=0, lx=-.205, ly=.02, lz=.185, rx=.205, ry=.02, rz=.185, mwob=0, mo=0, bh=0, gz=-.2, mw=.8)), (w1 + .2, dict(hr=6, hp=8)), (a - .6, dict(hr=3, eo=1.1, ba=16, bend=2, hp=6)), (a - .1, dict(eo=1.25, bh=.7, slump=.4)),
                   (a + .10, dict(eo=1.35, bh=1.1, mo=.28, mw=.55, bend=-5, hp=-4, side=-4, lx=-.37, ly=.16, lz=.47, rx=.37, ry=.16, rz=.47), 'o'), (a + .45, dict(bend=1, side=-10, hp=0, lx=-.36, rx=.36, lz=.45, rz=.45, mo=.2, hr=-2)), (a + 1.05, dict(eo=1.1, bh=.5, mo=0, mc=-.3, mwob=.7, ba=22, mw=.7, side=-12, gz=0)),
                   (h, dict(eo=.8, ba=24, mwob=.9, mc=-.35, lz=.50, rz=.50)), (h + .7, dict(eo=0, arc=-1, mwob=.4, mc=0, ba=20, side=-17.5, bend=10, hp=9, hr=-8, slump=0)), (s, dict(mc=.35, mwob=0, ba=14)), (s + 1, dict(mc=.6, ba=9, mw=.95))])
    P.update(pk); P.update(x=0, y=0 + .030 * max(hit, 0) , yaw=180, blush=.6); P['bend'] += -4 * hit; gp = ramp(t, h, h + .8)
    P['hx'] = -.055 * ramp(t, a + .2, h + .7); P['hz'] = .012 * gp; P['side'] += -br * 1.4; P['bend'] += 2 * sq; P['lsh'] = P['rsh'] = .02 * sq + .015 * gp
    P['fly'] = -.05 * ramp(t, a - .02, a + .16); P['flx'] = -.10
    return P, A, gp, ramp(t, a - .30, a + .15), g, sq


def people(buf, t, looks, lod_fn, first=0, only=None):
    """把整团人画进 buf。looks[i] 第 i 个人的衣服; lod_fn(i, 世界点)->0/1/2/None(不画)。返回 {i: Fig}"""
    P, A, gp, ga, g1, sq = hero(t); ps = {0: P, 1: A}; gs = {0: gp, 1: ga}
    for i in range(2, N):
        if t > TA[i] - 9: ps[i], gs[i] = outsider(i, t)
    # 有人扑上来的时候，里面的人被轻轻推一下
    for j in (2, 3):
        k = t - TA[j]
        if k > 0: e = math.exp(-k * 4) * math.sin(k * 10) * 2.6; sx = -1 if j == 2 else 1; P['side'] += sx * e; A['side'] -= sx * e
    lods = {i: lod_fn(i, V(ps[i]['x'], ps[i]['y'], .5)) for i in ps}
    G = {i: Ghost(p, looks[i]) for i, p in ps.items() if lods[i] is not None}; F = {}
    for i, gh in G.items():
        lod = lods[i]; p = ps[i]; arm = [None, None]
        if i < 2 and gs[i] > .01:
            o = G[1 - i]; L = .53
            u1, u2 = (.60, .74) if i == 0 else (.40, .53)
            c = gs[i]
            for s, (sd, u, a1) in enumerate(((-1, u1, -72), (1, u2, 252))):
                Wp = wrap(shoulder(gh, sd), o, u, a1, L=L, close=c, gap=.0 - .004 * sq, ar=.047)
                arm[s] = keep_out(blend_path(free_arm(gh, sd, p), Wp, ramp(c, 0, .75)), o, .046) if c < 1 else Wp
            if i == 0: pass
        elif i < 2 and i == 0 and t > K['抱住'] - .1:   # 主角还没回抱，手悬着，但别插进对方身体
            arm = [keep_out(free_arm(gh, sd, p), G[1], .050) for sd in (-1, 1)]
        elif i >= 2 and gs[i] > .02 and lod is not None:
            for s, sd in enumerate((-1, 1)):
                j = NB[i, s]
                if j < 0 or j not in G: continue
                o = G[j]; di = X[i] - X[j]; wa = math.degrees(math.atan2(di[1], di[0])) - YAW[j]   # 对方身上朝着我的那一侧
                Wp = wrap(shoulder(gh, sd), o, .66 if s == 0 else .56, wa + (-72 if sd < 0 else 72), L=.45, close=gs[i], ar=.047, n=12)
                arm[s] = blend_path(free_arm(gh, sd, p), Wp, gs[i])
        F[i] = Fig(buf, p, looks[i], lod, armL=arm[0], armR=arm[1])
    # 贴合: 近处的才做
    if 1 in F and 0 in F and g1 > .3:
        press_bodies(F[1], F[0]); press_heads(F[1], F[0])
        for a, b in ((0, 1), (1, 0)): push_head_from_body(F[a], F[b])
    done = set()
    for i in F:
        if lods[i] == 2: continue
        for j in NEAR[i]:
            if j in F and (j, i) not in done and {i, j} != {0, 1}:
                done.add((i, j)); press_heads(F[i], F[j])
                if np.linalg.norm(X[i] - X[j]) < .40: press_bodies(F[i], F[j])
    return F


def winter(looks, keep=16, p=.74, seed=77):
    """除夕夜的雪里抱成一团: 后来的人大多戴上了帽子，从高处看才不是一片光头。1 是最难过的那天，光着头好认。
    2 到 keep 是先围上来的那一圈，镜头往后拉时正好背对着挤在一起，都给戴上，颜色避开主角的黄"""
    r = np.random.default_rng(seed); cols = ['#2F6F73', '#D9A441', '#44649C', '#E6DCC8', '#6E7F4A', '#8C74B0', '#C98A5A', '#3E4F7A', '#7FB0BC', '#B7C08A', '#F1E9DB', '#5C5F78', '#D98E9B', '#3F8C6E']; out = list(looks)
    for i in range(1, len(out)):
        u, k, c, c2 = r.random(), r.random(), r.integers(len(cols)), r.integers(len(cols))
        if 1 < i < keep and out[i]['hat'] in (None, 'phones'):
            out[i] = dict(out[i], hat='pompom' if i % 3 else 'beanie', hatc=srgb(('#2F6F73', '#E6DCC8', '#44649C', '#8C74B0', '#6E7F4A', '#D98E9B', '#7FB0BC')[i % 7]), inner=srgb('#F3ECDF')); continue
        if i < keep or out[i]['hat'] is not None or u > p: continue
        h = 'pompom' if k < .42 else 'beanie' if k < .70 else 'hood' if k < .80 else 'phones' if k < .92 else 'nightcap'
        out[i] = dict(out[i], hat=h, hatc=out[i]['top'] if h == 'hood' else srgb(cols[c]), inner=out[i]['inner'] if h != 'pompom' else srgb(cols[c2] if k < .2 else '#F3ECDF'))
    return out
