"""7.0-24.0 秒: 从他肩膀上翻过去，看见 365 个自己；灯从近到远亮起来；飞到 1 月，掉头落下，一镜到底穿回门口。"""
import math, importlib
import numpy as np
from curves import PchipInterpolator as PI
from core import *
from act import *
from timing import S, K
W = importlib.import_module('world'); Q = importlib.import_module('crowd')
SE = importlib.import_module('seasons')
L = W._s1 - W._s0
T0, T1 = S['那一下'], S['拥抱']
PP = V(.10, -1.20, 0)   # 主角这时站的地方

# ---------------------------------------------------------------- 镜头路线
HT = K['主角']; HI = [Q.BY[a] for a, _ in HT]; HTT = np.array([t for _, t in HT]); HU = np.array([Q.S[i] * L for i in HI]); HL = np.array([Q.LAT[i] for i in HI])
BACK = np.array([K.get('退', {}).get(a, 1.75) for a, _ in HT])           # 经过每个主角时镜头还差几米到他
_t = np.r_[K['落进人群'] - .55, K['落进人群'], HTT, T1 + .001]; _u = np.r_[L + 3.6, L + 2.9, HU + BACK, HU[-1] + 1.15]
CU = PI(_t, _u)
def bell(t, c, a, b): return ramp(t, c - a, c) * (1 - ramp(t, c, c + b))


def travel(t):
    """穿人群时镜头的位置、朝向（yaw, pitch 度）"""
    u = float(CU(t)); x, y, tx, ty = (float(v) for v in W.road(u / L)); x2, y2, *_ = (float(v) for v in W.road((u - 3.2) / L))
    ax, ay = x2 - x, y2 - y; yaw = math.degrees(math.atan2(-ax, ay)); lat = 0.; dp = 0.
    for j, c in enumerate(HTT):
        k = bell(t, c, .74, .50)
        if k <= 0: continue
        p = Q.POS[HI[j]]; sd = np.sign(HL[j]); lat -= sd * .22 * k
        a = math.degrees(math.atan2(-(p[0] - x), p[1] - y)); d = (a - yaw + 180) % 360 - 180; yaw += max(min(d * .70, 35), -35) * k; dp += k * -1.5
    h = .98 + .05 * math.sin(t * 1.7); ex, ey = x + ty * lat, y - tx * lat
    gz = np.mean([W.hz(*[float(v) for v in W.road((u + o) / L)[:2]]) for o in (-1.2, -.4, .4, 1.2)]); gz2 = W.hz(x2, y2)
    pit = math.degrees(math.atan2(gz2 - gz, 3.2)) * .8 - 4.5 + dp
    return V(ex + .012 * noise1(t * 1.4, 3), ey, gz + h + .010 * noise1(t * 1.7, 8)), yaw, pit


_e0, _y0, _p0 = travel(K['落进人群'])
def _uw(a, b): return b + 360 * round((a - b) / 360)
def fly(t):
    """翻肩 -> 停住看 -> 起飞 -> 掉头"""
    a, b, c, d, e = T0, K['亮开'], K['起飞'], K['掉头'], K['落进人群']
    dU = L + 5.0; xe, ye = (float(v) for v in W.road(dU / L)[:2]); m = lambda q: tuple(float(v) for v in W.road(q)[:2])
    P = [(a, (.66, -.42, 1.02)), (a + .5, (.60, -.52, 1.16)), (b, (.34, -.95, 1.66)), (c, (.20, -1.35, 2.08)), (lerp(c, d, .42), (*m(.18), 4.4)), (lerp(c, d, .72), (*m(.62), W.hz(*m(.62)) + 3.4)), (d, (*m(1.02), W.hz(*m(1.02)) + 2.6)), (d + .25, (_e0[0] * .4 + xe * .6, _e0[1] - 1.2, _e0[2] + .75)), (e, tuple(_e0))]
    ts = [p[0] for p in P]; E = np.array([p[1] for p in P]); eye = PI(ts, E, axis=0)(t)
    dx, _, _, _ = W.road(np.array([.3])); y1 = _uw(180 + 200, _y0)
    Yk = [(a, 168), (a + .45, 172), (b, 179), (c, 180), (lerp(c, d, .5), 176), (d - .12, 186), (d + .22, 180 + (((_y0 - 180) % 360)) * .62), (e, 180 + ((_y0 - 180) % 360))]
    Pk = [(a, -1), (a + .45, -4), (b, .5), (c, 1.5), (lerp(c, d, .4), -9), (d - .1, -12), (d + .2, -16), (e, _p0)]
    f = lambda k: float(PI([q[0] for q in k], [q[1] for q in k])(t)); roll = 9 * bell(t, d + .1, .35, .4)
    return eye, f(Yk), f(Pk), roll


def cam(t):
    """返回 eye, at, fov, roll"""
    if t < K['落进人群']: e, y, p, r = fly(t); fov = lerp(50, 62, ramp(t, T0 + .3, K['亮开'])); fov = lerp(fov, 58, ramp(t, K['掉头'], K['落进人群']))
    else: e, y, p = travel(t); r = 0; fov = lerp(58, 50, ramp(t, 17.5, 23))
    d = V(-math.sin(y * R2) * math.cos(p * R2), math.cos(y * R2) * math.cos(p * R2), math.sin(p * R2)); return e, e + d, fov, r


# ---------------------------------------------------------------- 灯亮到哪了（离门几米）
def front(t):
    a = K['亮开'] - .55
    return 1.5 + 98 * ramp(t, a, K['起飞'] - .35)**1.5 if t < K['起飞'] - .35 else 999.


_W = {}
def world(st, t):
    """不动的东西只搭一次；灯在亮的那一秒多要重传"""
    fr = front(t); key = 999 if fr > 95 else fr
    if '_b' not in _W:
        b = Buf(); W.terrain(b); W.trees(b); g = Buf(); g.d['clay.world'] = b.d['clay']; g.d['ground'] = b.d['ground']
        if SE: SE.dress(g)
        s = Buf(); W.storm(s, 0, dens=0); g.d['clay.cloud'] = s.d['clay']; W.stars(g_ := Buf()); g.d['clay.star'] = g_.d['clay']; _W['_b'] = g
    if st.__dict__.get('_wk') != ('穿过', key):
        g = _W['_b']
        if key != 999:
            h = Buf(); h.d = {m: dict(P=d['P'], F=d['F'], C=[c.copy() for c in d['C']], M=[c.copy() for c in d['M']], n=d['n']) for m, d in g.d.items()}; W.light_up(h, fr, mats=[m for m in h.d if m != 'clay.star']); g = h
        for k, v in g.pack().items(): st._upload(k, *v)
        st._wk = ('穿过', key); st._wn = tuple(g.d)
    return st._wn


def mood(t, eye):
    """天色和灯"""
    D = max(-eye[1], 6); n = dict(horizon=srgb('#FFC2A8') * 1.1, zenith=srgb('#2C55C8') * .7, sky=1.4, fog=.0085, fogcol=srgb('#C9A9CC'), fogstr=1.0, sun_col=(.86, .82, 1.), sun_e=2.9, sun_dir=(.60, -.62, -.52), exposure=.3)
    if t < K['落进人群'] + .3:
        k = ramp(t, K['亮开'] - .4, K['起飞'] + .2); d = dict(horizon=srgb('#5A6FA8') * .8, zenith=srgb('#101B40') * .8, sky=.9, fog=.012, fogcol=srgb('#2A3A66') * .8, fogstr=.9, sun_col=(.6, .74, 1.), sun_e=1.3, sun_dir=(.45, -.75, -.6), exposure=.3)
        n = {q: lerp(np.asarray(d[q], float), np.asarray(n[q], float), k) for q in n}
    if SE and t > K['掉头'] - .5:
        k = ramp(t, K['掉头'] - .5, K['落进人群'] - .1); s = dict(SE.mood(D)); s['fog'] = s['fog'] * .75; n = {q: lerp(np.asarray(n[q], float), np.asarray(s[q], float), k) for q in n}
    return n


def hero(b, t):
    """主角的背影: 慢慢站直了一点，头跟着灯往远处抬"""
    k = ramp(t, K['亮开'] - .5, K['起飞']); br = math.sin(t * 2.2) * .004
    Fig(b, pose(x=PP[0], y=PP[1], z=W.hz(PP[0], PP[1]) + .0, yaw=180, slump=lerp(.7, .35, k), hy=lerp(-7, 4, k), hr=lerp(-5, 2, k), hp=lerp(8, -7, k), bend=lerp(5, 0, k), hz=br, eo=1.25, sway=.25 + .1 * math.sin(t * 1.9), swayf=-.1, wind=.1), Q.HERO_LOOK, 0)


def standing(b, t, i, eye_p):
    pass


def shot(st, t, res=None):
    names = world(st, t); eye, at, fov, roll = cam(t); f = norm(at - eye); b = Buf()
    r = norm(np.cross(f, V(0, 0, 1))); half = math.radians(fov / 2) + .10
    if t < K['起飞'] + .5: hero(b, t)
    if t > K['落进人群'] + 6: end_hero(b, t)
    # 人: 看得见的才画；镜头飞过去以后（人在镜头背后）转身朝来路
    up = t < K['掉头'] - .05; stats = [0, 0, 0]
    for i in range(365):
        p = Q.POS[i] + V(0, 0, .6); d = p - eye; D = np.linalg.norm(d); z = d @ f
        if D > 3.2 and (z < -.5 or abs(math.atan2(d @ r, max(z, 1e-3))) > half + .9 / D): continue
        if z < -3.2 or D < .30: continue
        lod = 0 if D < 6.5 else (1 if D < 15 else 2); stats[lod] += 1
        Q.day(b, i, t, Q.YAW_DOOR[i] if up else Q.YAW_ROAD[i], lod)
    fl = 0.
    if SE:
        w = SE.weather(b, t, eye, f); fl = (w or {}).get('light', 0.)
    if t < K['落进人群'] + 5.5: W.storm(s := Buf(), t, dens=.9 if t < K['掉头'] else .6); b.d.setdefault('clay', s.d['clay']) if 'clay' not in b.d else [b.add(P, F - 0, C[:, :3], rough=.2, emit=.35) for P, F, C in ()]
    fr = front(t)
    if fr < 95: W.light_up(b, max(fr, 1.6))
    st.put(b, static=names); m = mood(t, eye)
    st.sky(m['horizon'], m['zenith'], float(m['sky']) + fl * 1.5, fog=float(m['fog']), fogcol=m['fogcol'], fogstr=float(m['fogstr'])); st.S.view_settings.exposure = float(m['exposure'])
    st.light('sun', 'SUN', (0, 0, 0), float(m['sun_e']) + fl * 3, tuple(np.asarray(m['sun_col'], float)), aim=tuple(np.asarray(m['sun_dir'], float)), angle=.25)
    st.light('door', 'AREA', (0, .25, .95), 26 if t < K['落进人群'] else 90, (1, .56, .24), .8, aim=(0, -6, .4), size_y=1.4)
    # 跟着镜头的一盏柔光，保证近处的脸看得清
    rr = norm(np.cross(f, V(0, 0, 1))); st.light('face', 'AREA', tuple(eye + V(0, 0, .75) - rr * .5 - f * .2), 13 * ramp(t, K['掉头'], K['落进人群'] + .3), (1, .90, .78), 1.0, aim=tuple(eye + f * 2.4 - V(0, 0, .2)))
    dt = 1 / 48; a = cam(max(t - dt, T0)); c = cam(min(t + dt, T1 - 1e-4)); st.camera(eye, at, fov, roll, prev=a[:2], nxt=c[:2])
    st.info = stats


def end_hero(b, t):
    """路尽头，主角已经从门前走下来，站在平地上等着"""
    k = ramp(t, 21.5, 23.5)
    Fig(b, pose(x=W.HUG[0], y=W.HUG[1], z=W.hz(W.HUG[0], W.HUG[1]), yaw=180, slump=.6, hp=4, ba=14, mc=-.1, mw=.8, eo=1., side=1.5 * math.sin(t), sway=.2 * math.sin(t * 1.3)), Q.HERO_LOOK, 1 if t < 21 else 0)
    W.door(b, 0, gap=1.4, glow=1.)
