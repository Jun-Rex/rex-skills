"""S06 一整排停着的车，车头一沉一沉，像波浪一样从近传到远。"""
from common import *
import bird_car as B
设置 = dict(采样=5, 反弹=2)
距 = 2.25; 色 = ["#c8402f", "#e0a93a", "#3f7f8c", "#e6d9bf", "#6a8f4e", "#c96a7c", "#3d5a9e"]; 俯 = 7.2; 朝 = -112.
东 = {}
def 车位(i): return np.array([i * 距, -.22 * i, 0.])
def 前(yaw): a = math.radians(yaw); return np.array([math.cos(a), math.sin(a), 0.])
def 建():
    东.clear(); rng = np.random.default_rng(31); mats = world_mats(); mats["bulbs"] = glow("bulbs", lin("#ffd9a0"), 7.); mats["road"] = clay("road", lin("#5f5a66"), rough=.42, bump=.3, scale=5, mottle=.25, spec=.6); mats["line"] = clay("line", lin("#d6cdb8"), rough=.7, bump=.1)
    东["车"] = []
    for i in range(7):
        r, u = B.toycar(i, 色[i]); r.location = 车位(i); yaw = 朝 + [0, 2, -1.5, 1, -2, 1.5, 0][i]; r.rotation_euler = (0, 0, math.radians(yaw)); r.scale = (1, 1, [1, 1.06, .97, 1.03, .96, 1.05, 1][i])
        s = light("SPOT", (0, 0, 0), (0, 0, -1), 210 if i < 4 else 260, lin("#ffd490"), .16, 74, .7); s.parent = u; s.location = (2.90, 0, .74); s.rotation_euler = (0, math.radians(-90 + 13), 0); 东["车"].append((r, u, s, yaw))
        for q in (): pass
    b = MB(mats); b.boxes([(8, -6, -.1)], [(70, 22, .2)], "road", .02); b.boxes([(8, 3.0, .07)], [(60, 4.2, .16)], "slab", .04)
    n = 前(朝)
    for i in range(8):                                   # 车位线
        c = 车位(i - .5) + n * 1.2; b.beam([c - n * 2.2 + [0, 0, .004]], [c + n * 2.6 + [0, 0, .004]], .09, "line", .012)
    b.leaves(np.c_[rng.uniform(-5, 17, 220), rng.uniform(-7, 1.2, 220), np.full(220, .02)], .06, ["leaf4", "leaf3", "leaf4", "leaf1"], rng, True)
    xs = np.arange(-6, 20, .34)
    for j in range(2): b.boxes(np.c_[xs + (j % 2) * .17, 0 * xs + 1.75, 0 * xs + .21 + j * .125], [(.32, .22, .115)], "brick", .014)
    b.leaves(np.c_[rng.uniform(-6, 19, 1500), rng.normal(2.05, .14, 1500), rng.uniform(.36, .95, 1500)], .10, ["leaf1", "leaf2", "leaf1", "leaf4"], rng)
    for x, h in ((-3.4, 5.0), (2.6, 4.6), (7.6, 5.2), (12.4, 4.8), (17, 5.4)): tree(b, (x, 2.7, .1), h, rng, 1.5, 900, .15, ("leaf1", "leaf2", "leaf4") if x in (2.6, 12.4) else ("leaf1", "leaf2", "leaf1"), clumps=9)
    东["灯头"] = [lamp(b, (x, 1.25, .1), 4.4, .9, -1) for x in (.4, 5.4, 10.4, 15.6)]
    bike(b, (-1.2, 2.2, .15), 8, 1.05)
    b.obj("街")
    def 楼(W, D, n_, fh, s, w, loc, rz, lit=.65, lod=2, **k): o = building(mats, W, D, n_, fh, s, w, lod, lit, pg=.5, pd=.92, **k); o.obj("楼%d" % s, lambda V: place(V, loc, rz))
    楼(11, 5, 5, 1.8, 35, "w0", (-1.5, 5.2, 0), 2, .75, st=[2]); 楼(10, 5, 4, 1.8, 36, "w3", (9.8, 5.6, 0), -3, .72); 楼(8, 5, 3, 1.8, 37, "w2", (21, 8.0, 0), -14, .72, 1)
    for i in range(18): x = 14 + i * 3.6; 楼(rng.uniform(4, 7), 4, int(rng.integers(4, 9)), 1.8, 60 + i, "w%d" % rng.integers(0, 5), (x, rng.uniform(16, 52), 0), rng.uniform(-70, -30), .6, 0, side=True, roof=False)
    from city import mountains
    mountains("mount", [(150, 26, 330, [(.5, 134, 30), (.35, 230, 36)], 0), (260, 60, 520, [(.42, 210, 40), (.5, 330, 54)], 0)], 82)
    g = clay("ground", lin("#5c5654"), rough=.9, bump=0); mesh("地", [(-400, -60, -.12), (600, -60, -.12), (600, 400, -.12), (-400, 400, -.12)], [(0, 1, 2, 3)], g)
    # 飘下来的树叶
    东["叶"] = []
    for i in range(16):
        q = MB({"m": mats[["leaf4", "leaf2", "leaf3", "leaf4"][i % 4]]}); s = rng.uniform(.06, .10); q.add([(-s, 0, 0), (0, s * .55, s * .2), (s, 0, 0), (0, -s * .55, s * .2)], [(0, 1, 2, 3)], "m"); o = q.obj("叶%d" % i)
        东["叶"].append((o, rng.uniform(-3.4, 9), rng.uniform(-5.2, -.2), rng.uniform(1.0, 4.6), rng.uniform(.030, .046), rng.uniform(0, 6.3), rng.uniform(.10, .17), rng.uniform(.2, .5)))
    sky([(-.1, lin("#2a2440")), (0, lin("#ff9a4a")), (.10, lin("#e06a6a")), (.24, lin("#7a5aa8")), (.5, lin("#3450a8")), (.9, lin("#16245c"))], strength=.8, sun_dir=(1, .35, .05), sun_col=(1, .45, .16), sun_amt=1.4)
    for e in 东["灯头"]: light("POINT", tuple(e + [0, 0, -.12]), (0, 0, 0), 170, lin("#ffc480"), .14)
    light("AREA", (-7.5, -9.5, 5.5), (1.5, -2, .6), 520, lin("#ffc48c"), 1.6); light("AREA", (6, -13, 6), (6, -2, .5), 520, lin("#7f8cff"), 5)
    light("SUN", (60, 22, 14), (0, 0, 0), 1.6, lin("#ff8a4a"), 10)
    东["机"] = camera((-3, -8, 1.2), (4, -2, .9), 33.5)
def 摆(f):
    束 = []
    for i, (r, u, s, yaw) in enumerate(东["车"]):
        n = T.nod(f"车{i}", f); fo = T.follow(f"车{i}", f); a = 俯 * n; u.rotation_euler = (math.radians(1.6 * fo * (-1) ** i), math.radians(a), 0); u.location = (0, 0, .07 - .015 * max(0, n))
        d = 前(yaw); p = 车位(i); an = math.radians(a + 9); c = math.radians(a); 侧 = np.array([-d[1], d[0], 0])
        for sg in (-1, 1): q = p + d * (2.80 * math.cos(c) + .74 * math.sin(c)) + 侧 * sg * .52 + [0, 0, .07 + .74 * math.cos(c) - 2.80 * math.sin(c)]; 束.append((q, q + d * 2.1 * math.cos(an) - np.array([0, 0, 2.1 * math.sin(an)]), .10, .42, .15))
    东["束"] = 束
    for o, x, y, z, v, ph, w, A in 东["叶"]:
        t = f - 284; o.location = (x + A * math.sin(t * w + ph) + .010 * t, y + A * .6 * math.cos(t * w * .8 + ph), max(.03, z + .5 - v * t + .06 * math.cos(2 * (t * w + ph)))); o.rotation_euler = (.9 * math.sin(t * w + ph), .8 * math.cos(t * w * 1.2 + ph), ph + t * .05)
    k = (f - 284) / 32.; B.看(东["机"], (-3.4 + .30 * k, -9.6 + .22 * k, 1.42), (3.02 + .12 * k, -2.0, 1.25))
def 后期(f, 图, 层):
    return B.成片(f, 图, 层, 东["机"], (6.0, 11.5), 远=11., 近=20., 雾起=13., 雾长=75., 朝=60., seed=33, 束=东["束"], 曝=1.2)
