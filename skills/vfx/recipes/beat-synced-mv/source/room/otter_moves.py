"""小水獭的演技。每个函数吃「拍」（从 0 数的小数拍，和 beat.py 的 EV 一样），吐一个姿势字典，直接喂 otter_scene.Chuan().pose(...)。
姿势里 pos 是米（世界坐标），scale=0.30 已经写在里面，不用再在 Blender 里缩放。
  from otter_moves import act; c = Chuan(); c.pose(act(拍))              # 80–128 拍一个函数到底
  c.pose(act(拍), 后=act(拍 + d), dt=d * 60 / BPM)                  # 要运动模糊时
  act_s7(拍) 80–112，act_s8(拍) 112–128，point_dir(拍) 她这一拍指哪儿。cam=镜头位置（米），看镜头那一下的脸就对着它
改 bpm 不用动这里，全部按拍算。"""
import os, sys; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np; from math import sin, cos, pi, exp, atan2, degrees, radians
try: from beat import EV
except Exception: EV = {}
E = lambda k, d: float(EV.get(k, d))
SC, DESK, EDGE = .30, .74, -.35
T0, T落, T坐, T看, T工, T满, T高, T收 = E('s7.出屏', 80), E('s7.落地', 82), E('s7.坐下', 88), E('s7.看镜头', 90), E('s7.开工', 92), E('s7.满屋', 96), E('s7.高潮', 104), E('s8.拉开', 112)
T自亮, T招 = E('s8.自亮', 120), E('s8.招手', 122)
CAM = (0, -1.25, 1.02); OLDPC = (.66, .12, .95)

# ---- 时间工具 ----
def _e(u, m):
    if m == 's': return u * u * (3 - 2 * u)
    if m == 'o': return 1 - (1 - u) ** 3
    if m == 'i': return u ** 2.4
    if m == 'b': c = 1.9; return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2      # 冲过头再回来
    return u
def K(t, *ks):
    """关键帧：(拍, 值[, 走到这一格的走法])。值可以是一串数"""
    if t <= ks[0][0]: return _v(ks[0][1])
    for a, b in zip(ks, ks[1:]):
        if t < b[0]: u = _e((t - a[0]) / (b[0] - a[0]), b[2] if len(b) > 2 else 's'); return _v(a[1]) * (1 - u) + _v(b[1]) * u
    return _v(ks[-1][1])
def _v(x): return np.array(x, float) if isinstance(x, (tuple, list, np.ndarray)) else float(x)
def boing(t, t0, A, f=1., d=2.4): x = t - t0; return 0. if x <= 0 else A * exp(-d * x) * sin(2 * pi * f * x)
def pulse(t, w=.42):
    """每拍一下：拍点最重，半拍内弹回"""
    x = t % 1.; return exp(-((x if x < .6 else x - 1) / (w if x < .6 else .13)) ** 2)
def win(t, a, b, r=.4): return float(np.clip((t - a) / r, 0, 1) * np.clip((b - t) / r, 0, 1))
M = lambda g: (-g[0], g[1], g[2])
def _face_to(root_yaw, twist, pos, at, z=.20):
    """要让脸对着世界里的一点，头该转多少、抬多少"""
    d = np.array(at, float) - np.array(pos) - (0, 0, z); a = degrees(atan2(d[0], -d[1])); return a - root_yaw - twist, -degrees(atan2(d[2], np.hypot(d[0], d[1])))
def _fin(p, 尾=True):
    """收尾：尾巴不穿桌面"""
    p['scale'] = SC; h = (DESK - p['pos'][2]) / SC / max(.4, 1 - p.get('sq', 0)); p['floor'] = None if abs(p.get('pitch', 0)) > 25 else h; p['pos'] = tuple(float(x) for x in p['pos'])
    return p

# ---- 循环动作（原地，走多远由外面给 pos；RUN_D、WALK_D 是一个循环该走的米数，照这个走脚就不打滑） ----
RUN_D, WALK_D = 1.20 * SC, .80 * SC
def _leg(ph, st, A, lift, back):
    """脚的一圈：着地段匀速往后，腾空段收上来往前甩。→ (y, z, pit)"""
    ph %= 1.
    if ph < st: u = ph / st; return -A + 2 * A * u, 0., 16 * (1 - u / .3) if u < .3 else (-38 * ((u - .6) / .4) ** 2 if u > .6 else 0)
    u = (ph - st) / (1 - st); e = u * u * (3 - 2 * u); return A - 2 * A * e + back * sin(pi * min(1, u * 1.5)) * (u < .667), lift * sin(pi * u ** .72), -38 - 34 * sin(pi * min(1, u * 1.6)) if u < .55 else -38 + 54 * (u - .55) / .45
def run(ph, pos=(0, 0, DESK), yaw=0, v=1.):
    """ph 0–1 一圈两步，左脚 0 着地，右脚 .5 着地。两次腾空"""
    st = .30; q = (ph * 2) % 1; fly = q > .6; up = .115 * sin(pi * (q - .6) / .4) if fly else -.02 * sin(pi * q / .6); sq = .13 * exp(-((q - .20) / .17) ** 2) - .085 * exp(-((q - .74) / .17) ** 2)
    s, c = sin(2 * pi * ph), cos(2 * pi * ph); L, R = _leg(ph, st, .18, .20, .07), _leg(ph + .5, st, .18, .20, .07); z = lambda f, ff: f[1] - (up if ff < st else up * .6)
    late = lambda d: cos(2 * pi * (ph - d)); arm = lambda k: (.31 + .02 * k, -.10 - .24 * k, .40 + .11 * k + .05 * k * k)
    p = dict(pos=np.array(pos) + (0, 0, max(0, up) * SC), yaw=yaw, pitch=9 * v, lean=9 * v + 2.5 * sin(4 * pi * ph + .6), sq=sq, twist=11 * c, side=3 * s, hyaw=-10 * c, hpit=-15 * v - 4 * sin(4 * pi * ph + .2), hrol=-2.5 * s, hz=.012 * sin(4 * pi * (ph - .22)), ear=.6 + .4 * sin(4 * pi * (ph - .2)),
             fL=(0, L[0], z(L, ph % 1), L[2]), fR=(0, R[0], z(R, (ph + .5) % 1), R[2]), gL=arm(-c), gR=M(arm(c)), tail=(14 + 13 * sin(4 * pi * (ph - .30)), 24 * late(.25), 8 + 10 * sin(4 * pi * (ph - .42))), smile=1, open=.45 + .15 * sin(4 * pi * ph), look=(0, .1))
    return _fin(p)
def walk(ph, pos=(0, 0, DESK), yaw=0):
    """神气地走。左脚 0 着地，右脚 .5"""
    st = .54; s, c = sin(2 * pi * ph), cos(2 * pi * ph); q = (ph * 2) % 1; sq = .055 * exp(-(((q + .5) % 1 - .62) / .16) ** 2) - .025 * exp(-((q - .62) / .2) ** 2); L, R = _leg(ph, st, .216, .085, 0), _leg(ph + .5, st, .216, .085, 0); up = .018 * (1 - cos(4 * pi * ph)) / 2
    arm = lambda k: (.335, -.08 - .17 * k, .30 + .07 * k * k + .03 * k)
    return _fin(dict(pos=np.array(pos) + (0, 0, up * SC), yaw=yaw, lean=2, sq=sq, side=5.5 * s, twist=9 * c, hyaw=-8 * c, hrol=-5 * s, hpit=-4 + 3 * sin(4 * pi * ph), fL=(0, L[0], L[1] - up, L[2] * .6), fR=(0, R[0], R[1] - up, R[2] * .6), gL=arm(-c), gR=M(arm(c)), tail=(8, 26 * cos(2 * pi * (ph - .24)), 6), smile=1))
def jump(t, t0=0, h=.16, d=(0, 0), pos=(0, 0, DESK), yaw=0, n=1.):
    """蹲→跳→落。t0 起跳拍，n 拍后落地，h 跳多高（米），d 往前跳多远（米）"""
    x = t - t0; u = np.clip(x / n, 0, 1); z = h * 4 * u * (1 - u); sq = K(x, (-.5, 0), (-.12, .24), (.06, -.17, 'o'), (.5 * n, -.03), (n - .02, -.12), (n + .14, .32, 'o'), (n + .45, -.09), (n + .75, .03), (n + 1, 0))
    f = K(x, (0, (0, 0, 0, 0)), (.15, (0, .06, -.02, -50)), (.55 * n, (0, -.05, .07, 0)), (n, (0, 0, 0, 0))); g = K(x, (-.5, (.32, -.06, .28)), (-.12, (.33, .16, .28)), (.12, (.37, -.20, .72), 'o'), (.6 * n, (.42, -.08, .60)), (n + .1, (.38, -.10, .30)), (n + .5, (.36, -.08, .36)), (n + 1, (.32, -.06, .28)))
    return _fin(dict(pos=np.array(pos) + (d[0] * u, d[1] * u, z), yaw=yaw, sq=sq, lean=K(x, (-.5, 0), (-.12, 16), (.1, -4), (n, 8), (n + .3, 10), (n + .8, 0)), hpit=K(x, (-.5, 0), (-.12, 6), (.15, -14), (n, 4), (n + .2, 14), (n + .6, -3), (n + 1, 0)), fL=tuple(f), fR=tuple(f), gL=g, gR=M(g), tail=(K(x, (-.12, 0), (.3, -25), (n, 30), (n + .4, -5), (n + .9, 5)), 0, 10), smile=1, open=K(x, (-.1, .1), (.1, .8), (n, .6), (n + 1, .2))))
def brake(t, t0=0, d=.10, pos=(0, 0, DESK), yaw=0, 前=None):
    """急刹。t0 脚后跟顶住；d 顶住后往前滑多少米（沿她面朝的方向）；前 = 刹之前的姿势（跑），用来接上"""
    x = t - t0; r = radians(yaw); f = np.array([sin(r), -cos(r), 0]); s = d * (1 - (1 - np.clip(x / .9, 0, 1)) ** 2.6); g = K(x, (0, (.36, -.22, .52)), (.35, (.42, -.20, .66), 'o'), (.9, (.40, .02, .50)), (1.4, (.33, -.06, .29)))
    return _fin(dict(pos=np.array(pos) + f * s, yaw=yaw, pitch=K(x, (0, 4), (.22, -15, 'o'), (.75, -13), (1.05, 8), (1.4, 0)), lean=K(x, (0, 10), (.3, 13), (.8, 9), (1.1, 6), (1.5, 0)), sq=K(x, (0, .02), (.2, .16, 'o'), (.7, .10), (1.05, -.07), (1.35, .03), (1.6, 0)), twist=boing(x, 0, 14, .8, 1.6), hpit=K(x, (0, -10), (.25, 13, 'o'), (.8, -8), (1.2, 2), (1.6, 0)), hrol=boing(x, .1, 9, .8, 1.5),
        fL=K(x, (0, (.02, -.17, .02, 34)), (.75, (.02, -.13, .02, 30)), (1.1, (0, 0, 0, 0))), fR=K(x, (0, (-.02, -.10, .02, 28)), (.75, (-.02, -.08, .02, 26)), (1.1, (0, 0, 0, 0))), gL=g, gR=M(g), tail=(K(x, (0, 14), (.35, 34, 'o'), (.9, 6), (1.5, 0)), K(x, (0, 0), (.4, 42, 'o'), (.95, -26), (1.35, 12), (1.8, 0)), 14), wide=K(x, (0, 1), (.8, .7), (1.3, 0)), open=K(x, (0, .6), (.9, .3), (1.4, 0)), smile=.8, ear=K(x, (0, .6), (.35, -.6), (.9, 0))))
def lookback(t, t0=0, side=1, pos=(0, 0, DESK), yaw=0, hold=1.4):
    """回头：眼睛 → 头 → 肩 → 尾巴，一段接一段。side=1 往她左边回"""
    x = t - t0; k = lambda a, b, m='b': K(x, (a, 0), (b, 1, m), (hold + 1.0 + a, 1), (hold + 1.5 + a, 0)); h = k(.18, .62); w = k(.38, .95)
    return _fin(dict(pos=pos, yaw=yaw + side * 6 * w, twist=side * 34 * w, side=-side * 5 * w, hyaw=side * (62 * h) - side * 6 * boing(x, 0, 1, .8, 5), hpit=-6 * h + 7 * sin(pi * np.clip((x - .15) / .4, 0, 1)), hrol=-side * 7 * h, look=(side * 1.2 * K(x, (0, 0), (.14, 1, 'o'), (hold, 1), (hold + .9, 1), (hold + 1.05, -.2), (hold + 1.6, 0)), .15 * h), blink=win(x, .22, .46, .08), sq=boing(x, .3, .05, 1.2, 2.5), gL=K(x, (.4, (.32, -.06, .28)), (.95, (.35, .06, .32), 'b')), gR=K(x, (.4, (-.32, -.06, .28)), (.95, (-.31, -.16, .33), 'b')), tail=(10 * w, -side * 30 * k(.6, 1.25), 8), smile=.6 + .4 * h))
def smug(t, t0=0, pos=(0, 0, DESK), yaw=0, sit=0):
    """得意：抱手、抬下巴、眯眼、尾巴翘起来晃"""
    x = t - t0; a = K(x, (0, 0), (.5, 1, 'b')); b = K(x, (.2, 0), (.75, 1, 'b')); g = np.array
    return _fin(dict(pos=pos, yaw=yaw, sit=sit, sq=K(x, (0, 0), (.2, .07), (.55, -.05), (.9, 0)) + .012 * sin(2 * pi * x / 2), lean=-7 * a, hpit=-13 * b, hrol=7 * b, hyaw=-10 * b, gL=K(x, (0, (.32, -.06, .28)), (.5, (.06, -.36, .385), 'b')), gR=K(x, (.06, (-.32, -.06, .28)), (.56, (-.05, -.37, .345), 'b')), lid=.36 * b, smirk=b, smile=.6 + .4 * b, tail=(34 * a, 14 * sin(pi * x), 20 * a), look=(0, -.2 * b)))
def wave(t, t0=0, n=3, side=1, pos=(0, 0, DESK), yaw=0, amp=1.):
    """招手：抬手 .5 拍，半拍一下，共 n 拍"""
    x = t - t0; a = K(x, (0, 0), (.5, 1, 'b'), (n + .5, 1), (n + 1.1, 0)); w = sin(2 * pi * (x - .5)) * win(x, .5, n + .5, .25) * amp; g = np.array((.32, -.06, .28)) * (1 - a) + np.array((.40 + .075 * w, -.12, .70 - .02 * w * w)) * a
    p = dict(pos=pos, yaw=yaw, side=-side * (4 * a), hrol=side * (7 * a + 2.5 * w), hpit=-3 * a, sq=.02 * abs(w) - .02 * a, smile=1, open=.55 * a, low=.0, tail=(12 * a, 16 * sin(2 * pi * (x - .75)) * a, 8)); o = (.32, -.06, .28); p['gL'], p['gR'] = (g, M(o)) if side > 0 else (o, M(g)); return _fin(p)

# ---- 开工：她每一拍指哪儿 ----
_DIR = [(-.80, -.48, .34), (.80, -.48, .34), (-.62, -.46, .62), (.62, -.46, .62),            # 92–95 四扇窗：左、右、左上、右上
        (-.74, -.40, .55), (.74, -.40, .55), (-.86, -.28, .26), (.86, -.28, .26), (-.46, -.30, .80), (.60, -.45, .60), (-.70, -.50, .40), (.80, -.40, .48)]   # 96 起，轮着来
def _side(b): return -1 if int(b - T工) % 2 == 0 else 1
def point_dir(t):
    """→ (单位向量, 边)。世界坐标，从她胸口往外指；边 -1=画面左（她的右手）1=画面右（她的左手）0=两只手一起往上（第 104 拍）。
    指到位正好在整拍上，整拍之前 .3 拍开始出手"""
    b = np.floor(t + .30); i = int(b - T工)
    if b >= T高 and b < T高 + 2: return np.array([0, -.25, .97]) / np.linalg.norm([0, -.25, .97]), 0
    d = np.array(_DIR[max(0, i) if i < 4 else 4 + (i - 4) % 8], float); return d / np.linalg.norm(d), _side(max(b, T工))
def point_from(t): return np.array(act(t)['pos']) + (0, 0, .45 * SC)          # 胸口在哪儿，画指过去的光可以从这儿起

REST_SIT = (.31, -.17, .27); SEATZ = DESK - .044 * SC; SITY = -.302
def _hand(t, s):
    """开工时一只手（s=1 左 -1 右）的位置，胸口坐标系，已经镜像好"""
    k0 = int(np.floor(t)); G = float(np.clip((t - T满) / 6, 0, 1)); out = np.zeros(3)
    keys = [(T工 - .75, REST_SIT)]
    for b in range(int(T工), int(T收)):
        if T高 <= b < T高 + 2:
            if b == T高: keys += [(b - .48, (.34, -.30, .24)), (b, (.54, -.14, .80), 'i'), (b + .16, (.60, -.12, .88), 'o'), (b + .6, (.58, -.13, .82)), (b + 1., (.61, -.11, .87)), (b + 1.3, (.55, -.16, .78))]
            continue
        d, sd = point_dir(b)
        if sd == s: h = np.array([s * d[0], d[1], d[2]]); a = np.array([.186, -.004, .452]) + h * (.300 + .025 * G); keys += [(b - .42, (.23, -.33, .36)), (b - .02, a, 'i'), (b + .12, a + h * .045, 'o'), (b + .42, a + (0, 0, .015))]
        else: keys += [(b - .05, (.315, -.20, .30 + .05 * G)), (b + .18, (.325, -.19, .265 + .03 * G), 'o'), (b + .45, (.315, -.21, .31 + .05 * G))]
    keys += [(T收 + .3, (.36, -.22, .50)), (T收 + 1.6, REST_SIT)]; keys.sort(key=lambda k: k[0]); g = K(t, *keys); return g if s > 0 else M(g)

def act_s7(t, cam=CAM):
    p = {}
    if t < T落 + 1.35: return _fin(_exit(t))
    if t < T坐 - 1.0: return _fin(_walk(t))
    return _fin(_sit(t, cam))
def _exit(t):
    """出屏、空中、落地、弹起、看手"""
    u = (t - T0) / 2; x = t - T落; air = x < 0
    if air: y = .31 - .47 * u + .10 * u * u if u > 0 else .31 - .47 * u; z = 1.00 + (.32 * u - .445 * u * u if u > 0 else .10 * u) - .45 * SC
    else: y = -.06; z = DESK + .030 * max(0, sin(pi * (x - .30) / .42)) * (.30 < x < .72)
    a = t - T0; hop = (z - DESK) / SC if not air else 0
    f = K(a, (0, (.02, .10, .06, -62)), (.8, (.03, .12, .09, -58)), (1.35, (.03, -.02, .05, -15)), (1.85, (.035, -.05, -.03, 14)), (2., (.03, 0, 0, 0)), (2.3, (.03, 0, 0, 0)), (2.5, (.025, 0, -.02, -30)), (2.72, (.02, 0, 0, 0)))
    f2 = K(a, (0, (-.02, .15, .02, -66)), (.8, (-.03, .06, .13, -40)), (1.35, (-.03, -.05, .07, 0)), (1.85, (-.035, -.02, -.03, 10)), (2., (-.03, 0, 0, 0)), (2.3, (-.03, 0, 0, 0)), (2.5, (-.025, 0, -.02, -30)), (2.72, (-.02, 0, 0, 0)))
    看 = K(x, (.72, 0), (1.05, 1, 'b')); tw = sin(2 * pi * (x - 1.0) * 1.1) * win(x, .95, 1.95, .2); 放 = K(x, (1.62, 0), (1.95, 1))
    g = K(a, (0, (.25, -.44, .66)), (.55, (.36, -.36, .74)), (1.1, (.47, -.02, .62)), (1.75, (.46, .02, .74)), (2.12, (.42, -.16, .22), 'i'), (2.45, (.45, -.06, .58), 'o'), (2.75, (.34, -.20, .30)), (3.08, (.165, -.430, .360), 'b'), (3.62, (.160, -.435, .365)), (3.95, (.33, -.12, .30)))
    gl, gr = np.array(g), np.array(M(g)); gl += np.array([.018, .0, .035]) * tw * 看 * (1 - 放); gr += np.array([.018, 0, -.035]) * tw * 看 * (1 - 放)
    return dict(pos=(0, y, z), piv=K(a, (1.5, .45), (2, 0)), pitch=K(a, (0, 50), (.7, 40), (1.4, 8), (1.88, -9), (2., -6), (2.12, 0)) , sq=K(a, (-.2, -.16), (.5, -.13), (1.2, -.05), (1.95, -.15), (2., -.06), (2.17, .33, 'o'), (2.52, -.15), (2.78, .10), (3.05, -.03), (3.35, 0)) + .012 * sin(2 * pi * x) * 看, lean=K(a, (0, -6), (1.2, -4), (2, 6), (2.2, 10, 'o'), (2.55, -5), (2.85, 6), (3.2, 5), (3.7, 4), (4, 0)), side=3 * tw * 看,
        hpit=K(a, (0, -40), (.8, -36), (1.5, 2), (2., 10), (2.24, 9, 'o'), (2.55, -13), (2.82, 6), (3.1, 19, 'b'), (3.6, 17), (3.92, -8, 'b'), (4.1, -4)), hrol=9 * tw * 看 * (1 - 放), hyaw=11 * tw * 看 * (1 - 放), hz=K(a, (1.9, .01), (2.18, -.045, 'o'), (2.55, .03), (2.9, 0)), ear=K(a, (0, 1), (1.4, .4), (2.2, -.8), (2.6, .5), (3, 0)), gL=gl, gR=gr, fL=f, fR=f2,
        tail=(K(a, (0, -6), (.8, -14), (1.6, 28), (2., 34), (2.35, -8, 'o'), (2.7, 24), (3.1, 6), (3.6, 14)), 12 * sin(pi * a * .9) + boing(x, .1, 14, 1, 1.4), K(a, (0, 0), (2, 22), (2.4, -4), (3, 8))),
        look=(.9 * tw * 看 * (1 - 放), K(x, (.8, 0), (.98, -1.1), (1.6, -1.1), (1.75, .2))), wide=K(a, (0, .5), (1.8, .9), (2.15, 0), (2.9, 0), (3.1, 1), (3.7, .8), (4, 0)), blink=max(win(x, .02, .34, .09), win(x, 1.60, 1.82, .07)), smile=1, open=K(a, (0, .95), (1.6, .8), (2.1, .2), (2.4, .5), (2.9, .2), (3.15, .75), (3.7, .6), (4, .35)), low=0)
_FL = [(82, -.06), (83.42, -.06), (84, -.1175), (85.42, -.1175), (86, -.2325)]; _FR = [(82, -.06), (84.42, -.06), (85, -.175), (86.42, -.175), (87, -.29)]
def _foot(t, tr, by):
    """世界里钉住的脚 → 相对身体的偏移"""
    o = T落 - 82; y = K(t - o, *[(a, b, 's') for a, b in tr]); z = 0.; pit = 0.
    for (a, ya), (b, yb) in zip(tr, tr[1:]):
        if ya != yb:
            q = (t - o - a) / (b - a)
            if 0 < q < 1: z = .10 * sin(pi * q ** .85); pit = -30 * sin(pi * min(1, q * 1.7)) if q < .59 else 26 * sin(pi * (q - .59) / .82)
            elif 1 <= q < 1.35: pit = 26 * sin(pi * .5) * (1 - (q - 1) / .35)
    return y, z, pit
def _bodyy(t): o = T落 - 82; return K(t - o, (83.3, -.06), (87.15, -.268, 'l')) * .5 + .5 * (K(t - o, *_FL) + K(t - o, *_FR)) / 2 - .004 * win(t - o, 83.5, 87, .5)
def _walk(t):
    o = T落 - 82; x = t - o; by = _bodyy(t); w = K(x, (83.3, 0), (83.9, 1), (86.9, 1), (87.3, 0)); c = cos(pi * (x - 84)); s = sin(pi * (x - 84)); q = x % 1; up = .020 * w * sin(pi * q) ** 2; dip = exp(-((q if q < .5 else q - 1) - .10) ** 2 / .022); prev = _exit(T落 + 1.35) if x < 83.9 else None
    arm = lambda k: np.array((.345, -.08 - .19 * k, .31 + .07 * k * k + .035 * k)); L, R = (_foot(t, F, by) for F in (_FL, _FR)); ff = lambda f, s_: (s_ * .015, (f[0] - by) / SC, f[1] - up, f[2])
    p = dict(pos=(-.010 * w * sin(pi * (x - 83.85)), by, DESK + up * SC), sq=w * (.085 * dip - .03 * sin(pi * q) ** 2), lean=4 * w, side=w * 6 * sin(pi * (x - 83.9)), twist=10 * c * w, hyaw=-9 * c * w, hrol=-5 * sin(pi * (x - 84.05)) * w, hpit=(-7 + 6 * dip) * w, fL=ff(L, 1), fR=ff(R, -1), gL=arm(-c), gR=np.array(M(arm(c))), tail=(12 + 7 * dip * w, 30 * w * cos(pi * (x - 84.45)), 9), smile=1, open=.35, look=(0, .15), hz=-.01 * dip * w, ear=.25 * dip * w)
    if prev is not None:
        e0 = _exit(t) if t < T落 + 2 else prev; b = K(x, (83.35, 0), (83.9, 1))
        for k in p:
            if k in ('pos', 'fL', 'fR'): continue
            a = e0.get(k, 0); p[k] = np.asarray(a, float) * (1 - b) + np.asarray(p[k], float) * b
        p['blink'] = e0.get('blink', 0); p['wide'] = e0['wide'] * (1 - b)
    return p
def _sit(t, cam):
    """跳坐下、晃腿、看镜头得意、开工、收"""
    o = T坐 - 88; x = t - o; w0 = _walk(T坐 - 1.0 + 0.); n = pulse(x); G = K(x, (91.5, 0), (92.5, .55), (96, .7), (103, 1), (111, 1), (113.5, 0)); beat = int(np.floor(x + .3)); alt = cos(pi * x)
    # 位置：87 蹲，87.32 起跳，88 屁股着桌，再弹一小下
    j = np.clip((x - 87.32) / .68, 0, 1); z = K(x, (87, DESK), (87.32, DESK), (88, SEATZ, 'l')) + .046 * 4 * j * (1 - j) * (x < 88) + .022 * max(0, sin(pi * (x - 88.2) / .42)) * (88.2 < x < 88.62)
    y = K(x, (87, w0['pos'][1]), (87.32, w0['pos'][1] - .004), (88, SITY, 'l')); sit = K(x, (87.36, 0), (87.9, 1))
    feet = lambda k: tuple(K(x, (87, w0[k]), (87.32, w0[k]), (87.6, (0, .02, .03, -20)), (87.95, (0, 0, 0, 0))))
    sq = K(x, (87, float(w0['sq'])), (87.24, .24), (87.45, -.14, 'o'), (87.95, -.06), (88.16, .27, 'o'), (88.44, -.11), (88.72, .08), (89.0, -.02), (89.3, 0))
    kk = K(x, (87.5, 0), (87.95, 35), (88.18, 52, 'o'), (88.55, 8), (88.85, 34), (89.2, 14)); sw = K(x, (88.9, 0), (89.6, 1)); amp = 15 + 9 * G; kick = (kk + sw * (4 + amp * sin(pi * x)), kk + sw * (4 - amp * sin(pi * x)))
    # 88.6–89.7 往画面右边张望，低头看晃着的脚；90 眼、头、肩依次转向镜头；90.9 得意；91.6 甩回去开工
    pos = np.array([0, y, z]); yaw = K(x, (87.9, 0), (88.7, 9), (90.15, 10), (90.7, 2, 'b'), (91.5, 2), (92, 0)); tw = K(x, (88.2, 0), (88.9, 15), (90.12, 16), (90.62, -5, 'b'), (91.5, -6), (91.95, 0)) + w0['twist'] * K(x, (87, 1), (87.4, 0)); hc, pc = _face_to(yaw, tw, pos, cam)
    see = K(x, (89.84, 0), (90.36, 1.07), (90.66, 1), (91.45, 1), (91.9, 0)); hy = K(x, (87, w0['hyaw']), (87.3, 0), (88.6, 6), (89.1, 34), (89.9, 36), (90.6, 0)) * (1 - see) + hc * see; hy *= 1; hp = K(x, (87, -5), (87.3, 12), (87.6, -14), (88.2, 7, 'o'), (88.5, -9), (88.9, 16), (89.7, 14), (90.6, 3)) * (1 - see) + (pc - 3) * see
    sm = K(x, (90.72, 0), (91.1, 1, 'b'), (91.5, 1), (91.72, 0)); hp += -8 * sm + 9 * sin(pi * np.clip((x - 89.86) / .42, 0, 1)); hr = K(x, (88.8, 0), (89.3, 5), (90, 5), (90.45, -4)) * (x < 91.45) + 9 * sm
    look = np.array([K(x, (87, 0), (88.6, .2), (89, .9), (89.72, .9), (89.88, -1.2, 'o'), (90.35, 0), (91.5, 0)), K(x, (87, .15), (87.3, -.3), (88.6, -.6), (89.7, -.8), (89.9, .1), (90.5, .1))])
    side = 0.; lean = K(x, (87, 4), (87.3, 20), (87.6, -8), (88, -6), (88.2, 5, 'o'), (88.55, -5), (88.9, 5), (90, 4), (90.6, 0)) - 6 * sm
    gL = K(x, (87, w0['gL']), (87.28, (.37, .14, .30)), (87.55, (.42, -.12, .74), 'o'), (87.98, (.46, -.06, .66)), (88.24, (.37, -.12, .20)), (88.55, (.42, -.12, .42)), (88.95, REST_SIT), (90.8, REST_SIT), (91.15, (.26, -.26, .30), 'b')); gR = K(x, (87, w0['gR']), (87.28, (-.37, .14, .30)), (87.55, (-.42, -.12, .74), 'o'), (87.98, (-.46, -.06, .66)), (88.24, (-.37, -.12, .20)), (88.55, (-.42, -.12, .42)), (88.95, M(REST_SIT)), (90.8, M(REST_SIT)), (91.15, (-.26, -.26, .30), 'b'))
    if x > 91.2:                                   # 开工
        b = K(x, (91.25, 0), (91.6, 1)); gL = gL * (1 - b) + np.array(_hand(t, 1)) * b; gR = gR * (1 - b) + np.array(_hand(t, -1)) * b
        def aim(q): d, s_ = point_dir(q); return np.array([d[0], d[2]]) * (1 if s_ else 0) + (0 if s_ else 1) * np.array([0, .95])
        def soft(dl, w):                           # 眼先到、头跟上、肩再跟
            c = t + .30 + dl; b_ = np.floor(c); u_ = _e(min(1, (c - b_) / w), 's'); return aim(max(T工, b_ - 1)) * (1 - u_) + aim(max(T工, b_)) * u_
        eo, ho, bo = soft(.18, .30), soft(.05, .55), soft(-.05, .70); k = K(x, (91.45, 0), (92, 1), (111.6, 1), (113, 0)); g2 = K(x, (92, .7), (104, 1.)); up = K(x, (103.7, 0), (104.05, 1, 'b'), (105.4, 1), (105.9, 0))
        look = look * (1 - k) + k * np.array([1.15 * eo[0], .9 * (eo[1] - .35)]); hy += k * 34 * ho[0] * g2; hp += k * (-13 * (ho[1] - .2) + (7 + 7 * G) * (n - .45) * (1 - .6 * up)) - 10 * up; hr += k * (4 * bo[0] * g2 - 4 * alt * G); tw += k * 19 * bo[0] * g2; yaw += k * 4 * bo[0]; side += k * (6 * bo[0] + 3.5 * alt * G); lean += k * (3 + 5 * G * (n - .5)) - 9 * up
        ant = K(x, (103.3, 0), (103.62, 1), (103.95, 0)); sq += k * (.035 + .05 * G) * (n - .45) + .17 * ant - .13 * K(x, (103.85, 0), (104.12, 1, 'o'), (104.6, .25), (105.2, .4), (105.8, 0)); lean += 13 * ant; hp += 14 * ant
        z += SC * .05 * max(0, sin(pi * (x - 103.95) / .5)) * (103.95 < x < 104.45) + SC * .03 * k * G * max(0, sin(pi * ((x % 1) - .52) / .46)) * ((x % 1) > .52) * (x > 106) * (x < 111.5); pos[2] = z
        kick = tuple(q + 45 * K(x, (103.9, 0), (104.15, 1, 'o'), (104.7, .2), (105, 0)) for q in kick)
    exc = K(x, (91.6, 0), (92.3, .35), (96, .6), (103.8, .6), (104.1, 1), (106, .85), (111.5, .7), (113.5, .15)); op = max(K(x, (87, .35), (87.6, .8), (88.1, .3), (88.5, .6), (89.2, .15), (90, .1), (90.5, .3), (90.8, 0)) * (x < 91.4), exc * (.55 + .4 * n * G))
    bl = max(win(x, 88.02, 88.34, .09), win(x, 89.92, 90.14, .07), win(x, 90.56, 90.80, .08), win(x, 98.7, 98.92, .07), win(x, 101.3, 101.52, .07), win(x, 107.6, 107.82, .07), win(x, 110.4, 110.62, .07))
    tl = (K(x, (87, 12), (87.6, -20), (88.1, 28), (88.5, 4), (89.2, 18), (91, 24)) + 8 * n * G, 17 * sin(pi * (x - .35)) * K(x, (88.4, .3), (89.5, 1)) * (.8 + .5 * G) - 16 * boing(x, 90.2, 1, .9, 1.5), 12)
    pos[2] += .046 * SC * sq * sit
    return dict(pos=pos, yaw=yaw, sit=sit, kick=kick, fL=feet('fL'), fR=feet('fR'), sq=sq, lean=lean, side=side, twist=tw, hyaw=hy, hpit=hp, hrol=hr, hz=K(x, (87.9, 0), (88.17, -.04, 'o'), (88.5, .025), (88.9, 0)) - .012 * G * (n - .4), ear=boing(x, 88.05, -.8, 1.1, 2) + .25 * G * n, gL=gL, gR=gR, tail=tl, look=look, blink=bl, lid=.34 * sm, smirk=sm, low=.75 * K(x, (103.9, 0), (104.2, 1), (105.3, 1), (105.7, 0)), wide=K(x, (87.4, .7), (88.1, 0), (89.95, 0), (90.2, .5), (90.55, 0)), smile=1, open=op)

def act_s8(t, cam=CAM, pc=OLDPC):
    """慢下来，喘口气，转头看桌角的老电脑，它亮了，里面的她招手，她也轻轻招回去"""
    o = T收 - 112; x = t - o; p = _sit(t, cam) if x < 114 else _sit(T收 + 2.0, cam); pos = np.array(p['pos']) if x < 114 else np.array([0, SITY, SEATZ]); r = K(x, (112, 0), (113.8, 1)); br = sin(2 * pi * (x - 112) / 4)
    e, h, b = K(x, (115.6, 0), (115.9, 1, 'o')), K(x, (115.8, 0), (116.9, 1, 'b')), K(x, (116.2, 0), (117.6, 1)); yaw = 10 * b; tw = 21 * b; a, pz = _face_to(yaw, tw, pos, pc); a = min(a, 76 - yaw - tw)
    see = K(x, (T自亮 - o - .05, 0), (T自亮 - o + .3, 1, 'b')); wv = K(x, (122.7, 0), (123.3, 1, 'b'), (125.7, 1), (126.5, 0)); w = sin(2 * pi * (x - 123.2)) * win(x, 123.2, 125.8, .35); g = np.array(REST_SIT) * (1 - wv) + np.array((.47 + .05 * w, -.10, .60 + .035 * w)) * wv
    q = dict(pos=pos, sit=1, yaw=yaw, twist=tw, side=-2 * b - 3 * wv + 1.5 * sin(pi * x / 4), lean=3 - 5 * b + 1.2 * br - 3 * see, sq=.012 * br - .03 * boing(x, 120, 1, .8, 2) , kick=(6 + 13 * sin(pi * x / 2), 6 - 13 * sin(pi * x / 2)), hyaw=a * h, hpit=K(x, (112, 6), (114, 9), (115.7, 5), (116.9, pz + 3)) - 4 * see + 5 * sin(pi * np.clip((x - 115.8) / .8, 0, 1)), hrol=K(x, (116.4, 0), (117.6, 6)) + 5 * wv + 1.5 * w, gL=g, gR=M(REST_SIT), tail=(16 + 14 * wv, 13 * sin(pi * (x - .4) / 2) * (1 + .5 * wv), 12),
             look=(1.1 * e, .1 * e), blink=max(win(x, 113.6, 113.95, .12), win(x, 115.75, 116.05, .1), win(x, 118.9, 119.2, .1), win(x, 126.7, 127.05, .12)), wide=.9 * K(x, (119.9, 0), (120.25, 1), (121.6, .4), (122.6, 0)), low=.55 * K(x, (122.8, 0), (123.4, 1), (126.2, 1), (127, .5)), smile=1, open=K(x, (112, .3), (114, .12), (119.9, .1), (120.4, .6), (121.6, .3), (123.2, .5), (126, .4), (127.4, .15)), ear=-.5 * boing(x, 120, 1, 1, 2), hz=.01 * see)
    if r < 1:
        for k in q:
            if k == 'pos': continue
            q[k] = np.asarray(p.get(k, 0), float) * (1 - r) + np.asarray(q[k], float) * r
        q['sit'] = 1; q['lid'] = q['smirk'] = 0
    return _fin(q)
def act(t, cam=CAM, pc=OLDPC): return act_s7(t, cam) if t < T收 else act_s8(t, cam, pc)
