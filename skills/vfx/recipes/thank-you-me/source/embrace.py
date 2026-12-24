"""24.0-33.6 秒: 最难过的那个擦擦眼睛走上来抱住他，所有人围过来，镜头升上去，一个越来越大的暖的圆。"""
import math, importlib
import numpy as np
from curves import PchipInterpolator as PI
from core import *
from act import *
from timing import S, K
W = importlib.import_module('world'); Q = importlib.import_module('crowd'); G = importlib.import_module('hugpile')
O = W.HUG + V(0, 0, W.hz(W.HUG[0], W.HUG[1]))

# 谁先到: 1 是哭过的那个；接着是镜头里见过的几个，观众认得出
FIRST = ['stairs_cry', 'phone_home', 'run_train', 'desk_sleep', 'cake_alone', 'box_out', 'mirror_smile', 'noodle_burn', 'jump_news', 'first_done', 'rain_run', 'hot_drink', 'letter_read', 'umbrella_flip', 'selfie']
_f = [Q.BY[a] for a in FIRST]; _rest = [i for i in np.random.default_rng(12).permutation(365) if i not in set(_f)]
DAY = [None] + _f + [int(i) for i in _rest]; assert len(DAY) == 366 and len(set(DAY[1:])) == 365
LOOKS = G.winter([Q.HERO_LOOK] + [Q.LOOKS[i] for i in DAY[1:]])

# 镜头: 从第一个人侧后方看主角的脸 -> 慢慢绕到侧面 -> 升起来俯看
CK = [  # 时刻, 绕角(度, 0=从 -Y 看), 距离, 高, 看的点高, 视角
    (24.0, 104, 4.1, 1.0, .60, 37), (24.9, 96, 3.9, 1.0, .60, 37), (26.0, 72, 3.2, 1.02, .64, 36), (27.0, 52, 2.5, 1.06, .69, 34), (28.5, 40, 2.05, 1.16, .74, 33), (29.2, 34, 2.45, 1.62, .74, 34), (29.8, 28, 3.5, 2.35, .68, 36), (30.7, 20, 6.4, 3.9, .55, 41), (31.8, 13, 10.4, 5.9, .45, 45), (33.0, 8, 13.6, 7.6, .35, 48), (33.6, 6, 14.3, 8.0, .35, 48), (34.2, 5, 14.5, 8.1, .35, 48)]
_ck = PI([c[0] for c in CK], np.array([c[1:] for c in CK], float), axis=0)
def cam(t):
    a, d, h, az, fov = _ck(t); c = O + V(0, -.16, 0); lead = V(0, -.60, 0) * (1 - ramp(t, 25.0, 26.9)) + V(0, .1, 0) * ramp(t, 30, 32.5)
    e = c + lead * .8 + V(d * math.sin(a * R2), -d * math.cos(a * R2), h); return e + V(.010 * noise1(t * 1.2, 2), .010 * noise1(t * 1.1, 5), .008 * noise1(t * 1.3, 9)), c + lead + V(0, 0, az), fov


def world(st):
    if st.__dict__.get('_wk') != '抱':
        b = Buf(); W.terrain(b); W.trees(b, keep=lambda x, y: math.hypot(x - O[0], y - O[1]) > 7.6); g = Buf(); g.d['clay.world'] = b.d['clay']; g.d['ground'] = b.d['ground']
        q = Buf(); W.stars(q, yaw=(-180, 180)); g.d['clay.star'] = q.d['clay']; W.door(b2 := Buf(), 0, gap=1.4, glow=1.); g.d['clay.door'] = b2.d['clay']; g.d['flat'] = b2.d['flat']
        for k, v in g.pack().items(): st._upload(k, *v)
        st._wk = '抱'; st._wn = tuple(g.d)
    return st._wn


def warm(t): return ramp(t, K['抱住'] - .2, K['圆满'])


def shot(st, t):
    names = world(st); b = Buf(); eye, at, fov = cam(t); f = norm(at - eye); r = norm(np.cross(f, V(0, 0, 1))); half = math.radians(fov / 2) + .12
    b0 = Buf()
    def lod(i, p):
        q = p + O; d = q - eye; D = np.linalg.norm(d); z = d @ f
        if i > 1 and D < .95 and eye[2] < 2.2: return None      # 贴着镜头挡脸的不画
        if z < -1.5 or (D > 3 and abs(math.atan2(d @ r, max(z, 1e-3))) > half + 1. / D): return None
        return 0 if D < 4.2 else (1 if D < 11 else 2)
    F = G.people(b0, t, LOOKS, lod)
    for m, d in b0.d.items():       # 整体挪到门前空地，踩在地面上
        for P in d['P']: P += O
        b.d[m] = d
    W.EYE = eye
    W.flakes(b, 170, (-6, 6, -11, 3, 0, 6.5), seed=6, t=t, rad=.016)
    st.put(b, static=names); k = warm(t)
    st.sky(lerp(srgb('#7C86C4') * .85, srgb('#A58CC4') * .8, k), lerp(srgb('#1B2C66') * .8, srgb('#3A4C9C') * .75, k), lerp(.80, .46, k), fog=lerp(.006, .003, k), fogcol=lerp(srgb('#5E6BA6') * .8, srgb('#D9A6A8') * .8, k), fogstr=.9); st.S.view_settings.exposure = lerp(.85, .62, k)
    st.light('sun', 'SUN', (0, 0, 0), lerp(2.3, .85, k), tuple(lerp(V(.70, .80, 1.), V(.62, .70, 1.), k)), aim=(-.55, .55, -.62), angle=.3)
    st.light('door', 'AREA', (0, -.12, .95), 95, (1, .58, .26), .75, aim=(0, -6, .5), size_y=1.4)
    # 暖的圆: 头顶一盏聚光，罩住的范围跟着人数长大
    n = np.sum(G.TA[1:] < t); R = 1.0 + .285 * math.sqrt(max(n, 1)) ; H = 9.; sp = 2 * math.degrees(math.atan((R + .9) / H)); st.light('ring', 'SPOT', tuple(O + V(0, -.16, H)), 8200 * k**.8 + 260 * ramp(t, 26.4, 27.6), (1, .66, .36), .35, aim=tuple(O + V(0, -.16, 0)), spot=sp, blend=.45)
    st.light('face', 'AREA', tuple(eye + V(0, 0, .9) - r * .8), 26 * (1 - ramp(t, 29.8, 30.8)), (1, .88, .76), 1.0, aim=tuple(at))
    dt = 1 / 48; a = cam(t - dt); c = cam(t + dt); st.camera(eye, at, fov, prev=a[:2], nxt=c[:2]); st.info = len(F)
