"""S05 电线上九只鸽子挨个点头，镜头往右下摇，老路灯弯腰深深一躬。"""
from common import *
import bird_car as B
from mathutils import Matrix, Vector, Quaternion
设置 = dict(采样=5, 反弹=2)
距 = .325; 线高 = 4.0; 灯位 = np.array([3.35, .7, 0.]); 灯高 = 3.0; 躬 = np.array([-.93, -.37]); 躬 = 躬 / np.linalg.norm(躬); 弯 = 82.
东 = {}
def 灯头点():
    return np.array([0, 0, 0.]) + np.r_[躬 * .62, 灯高 - .22]
def 建():
    东.clear(); rng = np.random.default_rng(12); mats = world_mats(); mats["bulbs"] = glow("bulbs", lin("#ffd9a0"), 7.); mats["road"] = clay("road", lin("#69626a"), rough=.62, bump=.25, scale=7, mottle=.2)
    鸟 = []
    朝 = [-52, -70, -44, -78, -60, -96, -66, -112, -84]
    for i in range(9): r, h, b = B.pigeon([0, 1, 2, 0, 3, 1, 0, 2, 1][i] + 4 * i, [1.0, .94, 1.07, .98, 1.03, .92, 1.08, .97, 1.02][i] * 1.06); 鸟.append((r, h, b, 朝[i], (i - 4) * 距))
    东["鸟"] = 鸟
    b = MB(mats); t = np.linspace(-4.2, 9, 150); b.tube(np.c_[t, 0 * t, 0 * t + 线高 - .016], .0135, "dark", 8); 东["线"] = b.obj("线"); 东["线v"] = 顶点(东["线"])
    b = MB(mats)
    for dz, dy in ((.86, .25), (-.30, .3), (1.02, .5)): b.tube(np.c_[t, 0 * t + dy, 线高 + dz - .02 * (t - 2) ** 2 * .12], .010, "dark", 6)
    b.tube([(-2.25, .12, 0), (-2.22, .12, 5.6)], [.13, .10], "bark", 12); b.boxes([(-2.2, .10, 线高 - .08), (-2.2, .10, 线高 + .5)], [(.10, 1.1, .10)], "wood", .015)
    for q in ((.0, -.0), (.25, .86), (.5, 1.02)): b.lathe([(0, 0), (.035, 0), (.045, .03), (.03, .05), (.045, .075), (.02, .10), (0, .10)], (-2.2, q[0], 线高 + q[1] - .03), "c_white", 12)
    # 地、墙根、杂物
    b.boxes([(2, 6, -.1)], [(60, 24, .2)], "road", .02); b.boxes([(4, 2.45, .05)], [(12, 1.3, .12)], "slab", .03)
    xs = np.arange(-1.6, 9, .30)
    for j in range(3): b.boxes(np.c_[xs + (j % 2) * .15, 0 * xs + 1.72, 0 * xs + .07 + j * .105], [(.28, .16, .095)], "brick", .012)
    b.leaves(np.c_[rng.uniform(-1.5, 8.5, 700), rng.normal(1.98, .10, 700), rng.uniform(.28, .62, 700)], .075, ["leaf1", "leaf2", "leaf1", "leaf4"], rng); b.leaves(np.c_[rng.uniform(-3, 8, 70), rng.uniform(-3, 1.4, 70), np.full(70, .015)], .06, ["leaf4", "leaf3"], rng, True)
    bike(b, (5.15, 1.05, 0), 12); gym(b, (.75, 1.0, 0), 1, 1.); gym(b, (-.9, 1.1, 0), 0, 1.)
    b.beam([(-4.5, 4.4, 2.2)], [(1.9, 4.6, 2.35)], .012, "steel")
    for i in range(7): cloth(b, (-3.6 + i * .8, 4.45, 2.24), rng.uniform(.45, .65), rng.uniform(.6, .85), CL[i % 7], rng, [1, 0, 2, 1, 0, 1, 2][i])
    tree(b, (-3.6, 2.6, 0), 4.2, rng, 1.2, 1400, .11, clumps=9); tree(b, (8.6, 1.6, 0), 4.6, rng, 1.3, 900, .12, clumps=8)
    b.obj("杂")
    def 楼(W, D, n, fh, s, w, loc, rz, lit=.65, lod=2, **k): o = building(mats, W, D, n, fh, s, w, lod, lit, pg=.5, pd=.92, **k); o.obj("楼%d" % s, lambda V: place(V, loc, rz))
    楼(8.5, 5, 6, 1.55, 35, "w0", (6.0, 2.9, 0), -3, .72, st=[2]); 楼(7, 5, 5, 1.6, 36, "w3", (-6.2, 6.0, 0), 24, .75)
    楼(9, 5, 4, 1.7, 23, "w2", (-3.6, 17, 0), 16, .65, 1); 楼(8, 5, 3, 1.7, 24, "w1", (3.2, 21, 0), -8, .6, 1)
    for i in range(16): x = -26 + i * 3.6; 楼(rng.uniform(3.4, 5.5), 4, int(rng.integers(2, 5) + abs(x) * .10), 1.7, 60 + i, "w%d" % rng.integers(0, 5), (x, rng.uniform(34, 62), 0), rng.uniform(-22, 22), .6, 0, side=False, roof=False)
    from city import mountains
    mountains("mount", [(180, 26, 230, [(.5, 34, 20), (.35, -34, 26)], 0), (300, 60, 320, [(.42, -40, 30), (.5, 70, 44)], 0)], 82)
    g = clay("ground", lin("#5c5654"), rough=.9, bump=0); mesh("地", [(-400, -20, -.12), (400, -20, -.12), (400, 400, -.12), (-400, 400, -.12)], [(0, 1, 2, 3)], g)
    # 老路灯：杆子每帧从原样弯，灯罩另挂
    b = MB(mats); T_ = np.linspace(0, math.pi, 12); r = .31; 弧 = np.c_[躬[0] * r * (1 - np.cos(T_)), 躬[1] * r * (1 - np.cos(T_)), 灯高 - .30 + np.sin(T_) * .30]; z = np.linspace(0, 灯高 - .30, 40)
    b.tube(np.r_[np.c_[0 * z, 0 * z, z][:-1], 弧], np.r_[np.linspace(.058, .036, 39), np.full(12, .030)], "pole", 14); b.lathe([(0, 0), (.15, 0), (.15, .06), (.11, .10), (.095, .42), (.075, .48), (.06, .5)], (0, 0, 0), "pole", 20)
    for q in (1.25, 1.9): b.lathe([(.05, q), (.072, q + .02), (.072, q + .05), (.05, q + .07)], (0, 0, 0), "steel", 16)
    杆 = b.obj("灯杆"); 杆.location = 灯位; 东["杆"] = 杆; 东["杆v"] = 顶点(杆)
    b = MB(dict(搪=clay("搪瓷", lin("#2f6b5a"), rough=.25, bump=.08, scale=20, coat=.5), 里=glow("罩里", lin("#ffc680"), 2.4), bulb=mats["bulb"], pole=mats["pole"]))
    b.lathe([(0, .06), (.04, .06), (.055, .0), (.075, -.05), (.17, -.11), (.285, -.185), (.292, -.20), (.28, -.205)], (0, 0, 0), "搪", 32); b.lathe([(.28, -.203), (.16, -.125), (.06, -.07)], (0, 0, 0), "里", 32)
    a = np.linspace(0, math.pi, 10); b.lathe(np.c_[.078 * np.sin(a), -.17 - .085 * np.cos(a)], (0, 0, 0), "bulb", 18); 东["罩"] = b.obj("灯罩"); 东["罩"].rotation_mode = "QUATERNION"
    东["灯"] = light("SPOT", (0, 0, 0), (0, 0, -1), 520, lin("#ffbe74"), .10, 128, .55); 东["灯"].rotation_mode = "QUATERNION"; 东["散"] = light("POINT", (0, 0, 0), (0, 0, -1), 34, lin("#ffbe74"), .12)
    蛾 = MB(dict(m=glow("蛾", lin("#ffe2b0"), 1.1))); 蛾.add([(0, 0, 0), (.020, .034, 0), (-.018, .030, 0)], [(0, 1, 2)], "m"); 蛾.add([(0, 0, 0), (-.018, -.030, 0), (.020, -.034, 0)], [(0, 1, 2)], "m"); 东["蛾"] = [蛾.obj("蛾%d" % i) for i in range(5)]
    sky([(-.1, lin("#2a2440")), (0, lin("#ff9a4a")), (.10, lin("#e06a6a")), (.24, lin("#7a5aa8")), (.5, lin("#3450a8")), (.9, lin("#16245c"))], strength=.85)
    light("AREA", (-2.6, -3.6, 6.0), (0, 0, 4.1), 150, lin("#ffc48c"), .7); light("AREA", (3.6, -3.4, 4.2), (0, 0, 4.1), 60, lin("#6a86ff"), 1.6)       # 鸽子的主光、冷补
    light("AREA", (.8, 3.2, 5.7), (0, 0, 4.1), 150, lin("#ff8a45"), 1.0); light("AREA", (-3, 2.6, 5.2), (-.6, 0, 4.1), 80, lin("#ff7a4a"), .6)            # 逆光勾边
    light("AREA", (-1., 2.8, 1.2), (.4, 0, .3), 50, lin("#ffb060"), 1.0); light("AREA", (0, -8, 5), (3, 1, 1.5), 150, lin("#8a8cff"), 4)
    东["机"] = camera((0, -5, 4), (0, 0, 4), 45)
def 弯灯(f):
    a = 弯 * nod_(f); P = lambda V: bend(V, 灯高, a, 躬, .26, .82); return a, P
def nod_(f): return T.nod("路灯", f)
def 摆(f):
    # 电线：谁点头，线就在谁脚下往下沉一点再颤
    xi = np.array([q[4] for q in 东["鸟"]]); n = np.array([T.nod(f"鸽子{i}", f) for i in range(9)]); fo = np.array([T.follow(f"鸽子{i}", f) for i in range(9)])
    def 线动(x): x = np.asarray(x, float); return -(np.exp(-((x[..., None] - xi) / .42) ** 2) * (n * .020 + fo * .030)).sum(-1) * 1.0 - .035 * np.exp(-(x / 2.2) ** 2)
    v = 东["线v"].copy(); v[:, 2] += 线动(v[:, 0]); 设顶点(东["线"], v); dz = 线动(xi)
    for i, (r, h, b, yaw, x) in enumerate(东["鸟"]):
        r.location = (x, 0, 线高 + dz[i]); r.rotation_euler = (0, math.radians(2 + 5 * n[i] + 4 * fo[i]), math.radians(yaw))
        f0 = T.点头[f"鸽子{i}"]["f0"]; q = 0.
        s = lambda a, b_: T._smooth((f - a) / (b_ - a))
        邻 = 1 if i % 2 == 0 else -1                                   # 点完，两两互相看一眼
        q = 邻 * 46 * (s(f0 + 11, f0 + 14) - s(f0 + 24, f0 + 28)); 先 = -26 * (s(f0 - 4, f0 - 2) - s(f0 - 1.5, f0 + .5)) if i else 0      # 轮到自己之前，瞄一眼左边那只
        望 = s(257 + i * .5, 263 + i * .5)                              # 点完一起扭头看路灯
        h.rotation_euler = (0, math.radians(58 * n[i] + 16 * 望 * (1 - n[i])), math.radians((q + 先) * (1 - 望) + 望 * min(72, -22 - yaw))); h.location = (.062 + .052 * max(0, n[i]), 0, .235 - .012 * n[i])
        b.scale = (1, 1, 1 - .05 * n[i])
    a, P = 弯灯(f); 设顶点(东["杆"], P(东["杆v"])); e = 灯头点(); e2 = P(np.array([e, e + [0, 0, .05]])); up = e2[1] - e2[0]; up /= np.linalg.norm(up)
    摇 = math.radians(-34 * T.follow("路灯", f)); 轴 = np.cross([0, 0, 1.], np.r_[躬, 0]); 竖 = Vector((0, 0, 1)); q = Quaternion((1, 0, 0, 0)).slerp(竖.rotation_difference(Vector(up)), .50); q = Matrix.Rotation(摇, 3, Vector(轴)).to_quaternion() @ q
    p = 灯位 + e2[0]; 罩 = 东["罩"]; 罩.location = p; 罩.rotation_quaternion = q; dn = -np.array(q @ Vector((0, 0, 1))); 东["灯"].location = p + dn * .27; 东["灯"].rotation_quaternion = q; 东["散"].location = p + dn * .32; 东["束"] = (p + dn * .16, p + dn * 2.3)
    for i, o in enumerate(东["蛾"]):
        w = .16 + .035 * i; R = .24 + .07 * i; c = p + dn * .30; o.location = c + [R * math.cos(f * w + i * 1.7), R * .8 * math.sin(f * w * 1.13 + i), .13 * math.sin(f * w * 1.9 + i * 2.2)]; o.rotation_euler = (math.sin(f * 2.1 + i) * .9, .3, f * w + i * 1.7 + 1.57)
    u = T.ramp("鸽子镜头摇到路灯", f); 慢 = (f - 228) / 56.; mix = lambda A, B_: np.array(A) * (1 - u) + np.array(B_) * u
    看位 = mix((-.50 + .25 * 慢, -3.95 + .2 * 慢, 3.98), (1.55, -9.9 + .3 * 慢, 2.3)); B.看(东["机"], 看位, mix((0. + .05 * 慢, 0, 4.20), (2.15, .7, 2.36)))
    东["焦"] = 3.9 * (1 - u) + 10.2 * u
def 后期(f, 图, 层):
    d = 东["焦"]; a, b = 东["束"]; return B.成片(f, 图, 层, 东["机"], (d - .9, d + 1.0), 远=13., 雾起=9., 雾长=70., 束=[(a, b, .16, 1.05, .30)], 曝=1.25)
