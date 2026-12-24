"""两个大爷的戏：搭() 造场景和人，演(f) 按全片帧号摆表情和动作。S01 S02 S03 S13 共用。"""
import inspect, pickle, hashlib
from common import *
import chars, elders
from sdf import Clay
from mathutils import Matrix, Vector, Euler
G = {}
S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
def key(f, *k):
    """k=(帧,值)... 两头慢的插值"""
    if f <= k[0][0]: return k[0][1]
    for (a, u), (b, v) in zip(k, k[1:]):
        if f <= b: t = (f - a) / (b - a); t = t * t * t * (t * (6 * t - 15) + 10); return u + (v - u) * t
    return k[-1][1]
def blink(f, *cs): return max(float(np.exp(-(abs(f - c) / 1.7) ** 3)) for c in cs)
def 存着(name, fn, tag):
    p = (os.environ.get("NOD_WORK") or os.path.expanduser("~/懂你意思/工作")) + f"/cache/{name}_{hashlib.md5((tag + inspect.getsource(Clay)).encode()).hexdigest()[:10]}.pkl"; os.makedirs(os.path.dirname(p), exist_ok=True)
    if os.path.exists(p): return pickle.load(open(p, "rb"))
    r = fn(); t = p + f".{os.getpid()}"; pickle.dump(r, open(t, "wb")); os.replace(t, p); return r

# ---------- 手臂 ----------
SH, EL, WR = np.array([-.88, .06, 2.55]), np.array([-1.16, .02, 1.42]), np.array([-.80, -1.45, .98])
L1, L2 = np.linalg.norm(EL - SH), np.linalg.norm(WR - EL); TIP = .80
def 框架(u, up):
    u = u / np.linalg.norm(u); v = np.cross(up, u); v /= np.linalg.norm(v); return np.stack([u, v, np.cross(u, v)], 1)      # 列：骨头方向 侧 上
R上 = 框架(EL - SH, np.array([0, -1., 0])); R前 = 框架(WR - EL, np.array([0, 0, 1.]))
def _身体(q):
    s = inspect.getsource(chars.body_li)
    a = "s.seg2((.88,.06,2.55),(1.16,.02,1.42),.235,.185,.1).seg2((1.16,.02,1.42),(.80,-1.45,.98),.185,.125,.05).ell2((1.17,.08,1.40),(.17,.17,.17),.08)"
    assert a in s; s = s.replace(a, a.replace("seg2", "seg").replace("ell2", "ell")); assert "for sg in (1,-1):    # 手搭膝盖" in s
    s = s.replace("for sg in (1,-1):    # 手搭膝盖", "for sg in (1,):").replace("s.tint2((1.17,.1,1.4)", "s.tint((1.17,.1,1.4)")
    ns = dict(vars(chars)); exec(s, ns); return ns["body_li"](.03 / q)["skin"]
def _臂(kind):
    h = .022; RED = chars.RED
    if kind == "上": c = Clay((-.4, -.4, -.4), (L1 + .35, .4, .4), h); c.seg((0, 0, 0), (L1, 0, 0), .235, .187, .1)
    else:
        c = Clay((-.35, -.5, -.5), (L2 + 1.05, .5, .5), h); c.seg((0, 0, 0), (L2, 0, 0), .187, .125, .05); q = L2
        if kind == "捏":
            c.ell((q + .20, 0, 0), (.27, .20, .12), .1)
            c.path([(q + .38, .12, .03), (q + .62, .14, .17), (q + .80, .06, .04)], [.07, .066, .055], .02)
            c.path([(q + .12, .16, -.03), (q + .42, .24, -.12), (q + .76, .07, -.06)], [.09, .075, .06], .03)
            for i, y in enumerate((.0, -.11, -.20)): c.path([(q + .40, y, .04), (q + .63 - .04 * i, y - .01, .15), (q + .62 - .04 * i, y, -.03), (q + .47, y, -.10)], [.07, .068, .062, .055], .02)
        else:
            t = lambda p: tuple(R前.T @ (np.array(p) - EL)); W = WR
            for k in range(6): p = W + np.array([.03, -.12 - .06 * k, .0]); c.ell(t(p), (.12, .18, .10), .1)
            for i, x in enumerate((-.17, -.06, .055, .16)):
                a = W + np.array([.03 + x, -.45, 0]); l = [.28, .35, .36, .30][i]; b = a + np.array([x * .25, -l * .75, -.10]); e = b + np.array([x * .1, -.10, -.24]); c.seg(t(a), t(b), .066, .062, .035).seg(t(b), t(e), .062, .052, .02)
            a = W + np.array([.18, -.20, -.02]); b = a + np.array([.16, -.24, -.08]); c.seg(t(a), t(b), .075, .065, .05).seg(t(b), t(b + np.array([.02, -.17, -.08])), .065, .055, .02)
        c.tint((0, 0, 0), .25, RED, .25).tint((q + .5, 0, 0), .4, RED, .28)
    return c.mesh(chars.SK_L * .97, wob=.006, seed=5)
def 臂摆(tip, hint=(-1., -.25, -.7), up=(0, .3, 1.)):
    d = tip - SH; D = np.linalg.norm(d); b = L2 + TIP; D = min(D, L1 + b - .02); u = d / np.linalg.norm(d); ca = np.clip((L1 * L1 + D * D - b * b) / (2 * L1 * D), -1, 1)
    n = np.array(hint, float); n -= u * (n @ u); n /= np.linalg.norm(n); e = SH + L1 * (ca * u + math.sqrt(1 - ca * ca) * n)
    return 框架(e - SH, np.array([0, -1., .01])), 框架(tip - e, np.array(up, float)), e

# ---------- 线 ----------
def 管(p, r, n=8):
    p = np.asarray(p, float); k = len(p); r = np.broadcast_to(r, (k,)); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9
    u = np.cross(t[0], [0, 1., .1]); V = []; a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    for i in range(k): u = u - t[i] * (u @ t[i]); u /= np.linalg.norm(u) + 1e-9; w = np.cross(t[i], u); V.append(p[i] + r[i] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
    i, j = np.meshgrid(np.arange(k - 1), np.arange(n), indexing="ij"); i = i.ravel(); j = j.ravel(); j2 = (j + 1) % n
    return np.concatenate(V), np.c_[i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j]
def 线形(a, 摘, 晃):
    from scipy.interpolate import CubicSpline
    A = np.array([a, a + [-.02, -.10, -.55], [-.34, -.52, 2.55], [-.26, -.60, 1.9], [-.42, -.66, 1.25], [-.66, -.60, .85], [-.80, -.50, .55]])
    B = np.array([a, a + [.02 + .10 * 晃, -.02, -.55], [a[0] * .72 - .10 + .16 * 晃, -1.0, 2.35], [-.62 + .12 * 晃, -.92, 1.65], [-.55, -.80, 1.15], [-.66, -.60, .85], [-.80, -.50, .55]])
    K = A * (1 - 摘) + B * 摘; u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1))]; return CubicSpline(u, K)(np.linspace(0, u[-1], 46))

# ---------- 弯 ----------
def 弯(P, A, 向, z0, z1):
    """从 z0 起慢慢弯，到 z1 弯满 A 弧度，朝 向（水平单位向量）倒。返回新点。"""
    z = np.linspace(z0, z1 + 4 * (z1 - z0), 200); 角 = A * S(z0, z1, z); dz = z[1] - z[0]
    sx = np.r_[0, np.cumsum(np.sin(角[:-1]) * dz)]; sz = z0 + np.r_[0, np.cumsum(np.cos(角[:-1]) * dz)]; P = np.asarray(P, float); h = P[:, 2]; up = h > z0
    ph = np.interp(h, z, 角); d = P[:, :2] @ 向; n = d * np.cos(ph) + np.interp(h, z, sx); Q = P.copy()
    Q[:, :2] += ((n - d) * up)[:, None] * 向; Q[:, 2] = np.where(up, np.interp(h, z, sz) - d * np.sin(ph), h); return Q
def 山模(H=17., R=30.):
    r = np.random.default_rng(5); a = np.linspace(0, 2 * math.pi, 140, endpoint=False); t = np.linspace(0, 1, 70) ** 1.1
    n1 = sum(np.cos(a * k + r.uniform(0, 6)) * w for k, w in ((2, .10), (3, .10), (5, .08), (9, .05), (14, .035)))
    T_, Aa = np.meshgrid(t, np.arange(140), indexing="ij"); q = T_ * (1 + n1[Aa] * S(0, .35, T_)); z = 1 / (1 + (q / .30) ** 2.3) - .06 + .10 * np.exp(-((T_ - .45) / .12) ** 2) * np.cos(a[Aa] * 3 + 1)
    z += .012 * np.sin(q * 60 + n1[Aa] * 20) * S(.05, .2, T_)
    P = np.stack([T_ * R * np.cos(a[Aa]), T_ * R * .8 * np.sin(a[Aa]), z * H], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(69), np.arange(140), indexing="ij"); i = i.ravel(); j = j.ravel(); j2 = (j + 1) % 140
    return P, np.c_[i * 140 + j, (i + 1) * 140 + j, (i + 1) * 140 + j2, i * 140 + j2]

def 眼(hh):
    out = {}
    for e in hh.children:
        if not e.name.startswith("eye"): continue
        sg = 1 if e.location.x > 0 else -1; b = [c for c in e.children if c.name.startswith("ball")][0]
        for l in [c for c in e.children if c.name.startswith("lid")]: out[(sg, bool(顶点(l)[:, 2].mean() < 0))] = l
        out[sg] = b
    return out
def 搭(摘=False, 质=1.3):
    G.clear(); ear = chars.earphone; chars.earphone = lambda *a: None
    try: li, wg = elders.build(质)
    finally: chars.earphone = ear
    G["li"], G["wg"] = li, wg; ch = lambda r, n: [o for o in r.children if o.name.startswith(n)]
    m = chars.M(); root = li[0]
    if 摘:
        old = ch(root, "li_skin")[0]; bpy.data.objects.remove(old); P, F, C = 存着("li_skin1", lambda: _身体(质), "v1" + inspect.getsource(chars.body_li) + str(质)); mesh("li_skin", P, F, m["skin"], C, parent=root)
        for k in ("上", "放", "捏"): P, F, C = 存着("arm" + k, lambda k=k: _臂(k), inspect.getsource(_臂)); G["臂" + k] = mesh("arm" + k, P, F, m["skin"], C, parent=root)
    G["身li"] = [(o, 顶点(o)) for n in ("li_skin", "li_vest") for o in ch(root, n)]; G["身wg"] = [(o, 顶点(o)) for n in ("wang_skin", "wang_shirt", "wang_jacket") for o in ch(wg[0], n)]
    for k, hh in (("li", li[2]), ("wg", wg[2])):
        nm = "li" if k == "li" else "wang"; h = ch(hh, nm + "_head")[0]; G["头" + k] = (h, 顶点(h)); G["眼" + k] = 眼(hh)
        G["眉" + k] = {(1 if 顶点(o)[:, 0].mean() > 0 else -1): (o, 顶点(o).mean(0)) for o in ch(hh, nm + "_brow")}
    w = clay("earwhite", lin("#f4f2ec"), rough=.25, bump=0, mottle=0, coat=.5); P, F = 管([(0, 0, .0), (0, 0, .5), (0, 0, 1)], .02); 
    b = MB(dict(w=w)); b.tube([(.06, .06, .01), (0, 0, 0), (-.06, -.04, -.02)], [.05, .078, .06], "w", 14); b.tube([(-.05, -.05, -.02), (-.04, -.07, -.12), (-.03, -.07, -.26)], [.036, .032, .022], "w", 9); G["塞"] = b.obj("bud"); G["塞"].parent = root
    P, F = 管(线形(np.array([-1., -.5, 4.3]), 0, 0), .021); G["线"] = mesh("wire", P, F, w, parent=root)
    # 老李的嘴：缝里染深
    h, V = G["头li"]; mz = 嘴缝(V[:, 0]); 内 = np.exp(-((V[:, 2] - mz) / .024) ** 2) * S(.30, .22, np.abs(V[:, 0])) * (V[:, 1] < -.45); G["嘴内"] = 内
    c = h.data.color_attributes["Col"]; buf = np.empty(len(V) * 4, np.float32); c.data.foreach_get("color", buf); buf = buf.reshape(-1, 4); k = np.clip(内 * 1.3, 0, 1)[:, None]; buf[:, :3] = buf[:, :3] * (1 - k) + np.array(lin("#2a0d0c")) * k; c.data.foreach_set("color", buf.ravel())
    # 会点头的那座山，换掉原来正中的
    if "mt2" in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects["mt2"])      # 后面那层会挡住剪影
    P, F = 山模(); o = mesh("hero_mt", P, F, clay("mt_hero", lin("#4a4170"), rough=.95, bump=0, mottle=.1, scale=1.)); o.location = (3.2, 98, -1.5); o.scale = (.80, .80, .80); G["山"] = (o, P)
def 嘴缝(x): return np.interp(np.abs(x), [0, .14, .27, .5], [-.72, -.735, -.80, -.92])

def 头阵(loc, pitch, roll, yaw, sc): return Matrix.Translation(loc) @ Euler([math.radians(a) for a in (pitch, roll, yaw)]).to_matrix().to_4x4() @ Matrix.Scale(sc, 4)
def 眼摆(E, r, up, lo, gaze, gp, tilt):
    for sg in (-1, 1):
        E[sg].rotation_euler = (math.radians(gp), 0, math.radians(gaze + sg * -1.5)); u = up[sg] if isinstance(up, dict) else up
        for low, a in ((False, u), (True, lo)): P, _ = chars.lid(r * 1.07, a, r * .2, low); 设顶点(E[(sg, low)], P)
def 眉摆(B, v):
    for sg in (-1, 1):
        o, c = B[sg]; dz, rot, dy = v[sg]; R = Matrix.Rotation(math.radians(rot * sg), 3, "Y"); o.rotation_euler = R.to_euler(); o.location = Vector(c) - R @ Vector(c) + Vector((0, dy, dz))

def 演(f):
    # ================= 老李 =================
    n = T.nod("老李", f); root, hd, hh = G["li"]; 后 = f >= 700
    yaw = key(f, (17, -5), (41, 45)) if not 后 else key(f, (742, -5), (754, 47)); gz = key(f, (13, 0), (18, 26), (40, 17)) if not 后 else key(f, (740, 0), (745, 24), (755, 14))
    抬 = key(f, (75, 0), (83, 1), (92, 1), (100, .0)); 啊 = key(f, (753, 0), (757, 1), (764, .92), (771, 0)) if 后 else 0.; 懵 = key(f, (751, 0), (757, 1)) if 后 else 0.
    息 = .5 - .5 * math.cos(2 * math.pi * (f % 834) / 92.); pit = 2 + 24 * n - 5 * 啊 - 1.5 * 懵 - .5 * 息; roll = 6 * 懵; lean = math.radians(7 * n - 2.0 * 啊 - .6 * 息)
    a = math.radians(26 if yaw > 20 else 0); 向 = np.array([math.sin(a), -math.cos(a)])
    for o, P in G["身li"]: 设顶点(o, 弯(P, lean, 向, .9, 2.9))
    loc = 弯(np.array([[0, -.05, 3.30]]), lean, 向, .9, 2.9)[0]; loc[1] -= .10 * n; loc[2] -= .05 * n
    hd.location = loc; hd.rotation_euler = [math.radians(x) for x in (pit + math.degrees(lean) * .8, roll, yaw)]; M = 头阵(loc, pit + math.degrees(lean) * .8, roll, yaw, chars.HS) @ Matrix.Translation((0, -.22, 1.02))
    闭 = max(blink(f, 27, 72.5, 738, 774, 806), key(f, (99, 0), (105, 1), (115, 1), (120, 0)) if f < 200 else 0.); up = 30 + 7 * 抬 + 14 * 懵 - 3 * 息 * 0; up = {-1: up + 5 * 懵, 1: up - 3 * 懵}; lo = 26 + 3 * 懵
    眼摆(G["眼li"], .185, {s: u + (-lo * .55 - u) * 闭 for s, u in up.items()}, lo * (1 - .45 * 闭), gz, -20 * max(n, 0) * (1 - 闭) + 1, 13)
    眉摆(G["眉li"], {-1: (.075 * 抬 - .02 * n + .15 * 懵, -4 * 抬 - 8 * 懵, -.01 * 抬 - .0 * 懵), 1: (.075 * 抬 - .02 * n - .035 * 懵, -4 * 抬 + 9 * 懵, -.01)})
    h, V = G["头li"]; Q = V.copy(); x, y, z = V.T
    额 = np.exp(-((z - .62) / .30) ** 2) * S(.1, -.35, y); Q[:, 2] += 额 * (.06 * 抬 + .10 * 懵 * S(.25, -.25, x))
    if 啊 > 1e-3:
        ax = np.abs(x); mz = 嘴缝(x); δ = .016 + .42 * S(.17, .46, ax) + .5 * S(-.62, -.05, y); w = np.clip((mz - z) / δ + .5, 0, 1); w = w * w * (3 - 2 * w) * S(.35, -.25, y); t = np.radians(17 * 啊) * w
        dy, dz = y - .15, z + .30; Q[:, 1] = .15 + dy * np.cos(t) - dz * np.sin(t); Q[:, 2] += (dy * np.sin(t) + dz * np.cos(t)) - dz
        Q[:, 1] += .20 * 啊 * G["嘴内"]; Q[:, 2] += .035 * 啊 * np.exp(-((z - mz - .06) / .06) ** 2) * S(.26, .1, ax) * (y < -.4); Q[:, 0] *= 1 - .14 * 啊 * np.exp(-((z - mz + .05) / .2) ** 2) * S(-.35, -.6, y)
    设顶点(h, Q)
    # 耳机和手
    e0 = M @ Vector((-.80, -.10, .02)); 转 = M.to_3x3().normalized(); 摘 = 0.; 晃 = T.follow("老李", f) * .6
    if "臂上" in G:
        耳 = np.array(e0) if f < 744 else np.array(头阵((0, -.05, 3.30), 2, 0, -5, chars.HS) @ Matrix.Translation((0, -.22, 1.02)) @ Vector((-.80, -.10, .02)))
        休 = np.array(EL + R前 @ np.array([L2 + TIP, 0, 0])); 远 = 耳 + np.array([-.42, -.30, -.10]); 停 = np.array([-1.62, -1.05, 3.72]); u = key(f, (734, 0), (742, 1)); 中 = np.array([-1.75, -1.75, 2.7])
        tip = (1 - u) ** 2 * 休 + 2 * u * (1 - u) * 中 + u * u * 耳; tip = tip + (远 - 耳) * key(f, (743, 0), (746, 1)) + (停 - 远) * key(f, (745, 0), (752, 1)); 沉 = key(f, (766, 0), (790, 1)); tip = tip + np.array([.05, -.05, -.35]) * 沉
        Ru, Rf, e = 臂摆(tip); g = key(f, (734, 0), (739, 1))
        if g < 1:    # 从搭在膝盖上慢慢接过去
            q0 = Matrix(R上.tolist()).to_quaternion(); q1 = Matrix(Ru.tolist()).to_quaternion(); Ru = np.array(q0.slerp(q1, g).to_matrix()); e = SH + Ru @ np.array([L1, 0, 0]); q0 = Matrix(R前.tolist()).to_quaternion(); q1 = Matrix(Rf.tolist()).to_quaternion(); Rf = np.array(q0.slerp(q1, g).to_matrix())
        def 放(o, R, p): o.matrix_basis = Matrix.Translation(p) @ Matrix(R.tolist()).to_4x4()
        放(G["臂上"], Ru, SH); 放(G["臂放"], Rf, e); 放(G["臂捏"], Rf, e); 捏 = f >= 737; G["臂放"].hide_render = 捏; G["臂捏"].hide_render = not 捏
        if f >= 743: 摘 = key(f, (743, 0), (752, 1)); e0 = Vector(e + Rf @ np.array([L2 + TIP + .03, .06, -.02])); 晃 = math.exp(-max(0, f - 752) / 14) * math.sin((f - 745) * .42)
    转 = 转.to_4x4() if 摘 == 0 else Matrix.Rotation(-.5 * 摘, 4, "Y"); G["塞"].matrix_basis = Matrix.Translation(e0) @ 转; a = np.array(e0) + np.array(转.to_3x3() @ Vector((-.03, -.07, -.24))); P, _ = 管(线形(a, 摘, 晃), .021 + .006 * 摘); 设顶点(G["线"], P)
    # ================= 老王 =================
    n = max(T.nod("老王", f), T.nod("老王又", f), key=abs); root, hd, hh = G["wg"]; 近 = 70 <= f < 700; 眯 = T.ramp("老王眯眼", f) if 近 else 0.
    if 近: yaw, gz, gp = -36., key(f, (126, -14), (131, -22)), 0.
    else: yaw = -2. if f < 700 else key(f, (757, -2), (766, -9), (772, -9), (780, -2)); gz = key(f, (43, 0), (47, -36), (62, -36), (66, -30)) if f < 700 else key(f, (757, 0), (761, -36), (768, -34), (772, 10), (778, 14), (783, -12), (788, 0)); gp = 0. if f < 700 else key(f, (767, 0), (772, -27), (781, -27), (787, 0))
    想 = 0. if f < 700 else key(f, (767, 0), (773, 1), (780, 1), (787, 0)); 斜 = 0. if f < 700 else key(f, (757, 0), (761, 1), (771, 1), (776, 0))
    息 = .5 - .5 * math.cos(2 * math.pi * ((f + 30) % 834) / 104.); 掂 = key(f, (134, 0), (147, 1), (155, 1), (163, 0)) if 近 else 0.; pit = 1 + 18 * n - 5 * 掂 - 4 * 想; lean = math.radians(5 * n - .5 * 息 - .8 * 掂)
    a = math.radians(-20 if 近 else 0); 向 = np.array([math.sin(a), -math.cos(a)])
    for o, P in G["身wg"]: 设顶点(o, 弯(P, lean, 向, 1.0, 2.7))
    loc = 弯(np.array([[0, 0, 2.82]]), lean, 向, 1.0, 2.7)[0]; loc[1] -= .08 * n; hd.location = loc; hd.rotation_euler = [math.radians(x) for x in (pit + math.degrees(lean) * .8, 3 * 想 + 1.5 * 掂, yaw)]
    闭 = max(blink(f, 9, 129, 742, 788), float(S(.70, .97, n))); up = 16 - 9 * 眯 + 22 * 想 + 5 * 斜; lo = 12 - 6 * 眯 + 3 * 想
    眼摆(G["眼wg"], .165, up + (-lo * .55 - up) * 闭, lo * (1 - .45 * 闭), gz, gp - 15 * max(n, 0) * (1 - 闭), 5)
    眉摆(G["眉wg"], {-1: (-.065 * 眯 + .13 * 想 + .05 * 斜 - .02 * n, 9 * 眯 - 5 * 想, -.015), 1: (-.045 * 眯 + .02 * 想 - .02 * n, 7 * 眯 + 5 * 想, -.015)})
    h, V = G["头wg"]; Q = V.copy(); x, y, z = V.T; w = np.exp(-((z + .90) / .20) ** 2) * max(n, 0); Q[:, 0] *= 1 + .10 * w; Q[:, 1] -= .13 * w * S(.2, -.4, y); Q[:, 2] += .05 * w
    w = np.exp(-((z + .10) / .16) ** 2) * S(-.3, -.55, y) * np.exp(-((np.abs(x) - .43) / .2) ** 2); Q[:, 2] += .05 * 眯 * w; Q[:, 1] -= .03 * 眯 * w; 设顶点(h, Q)
    # ================= 远山 =================
    o, P = G["山"]; 设顶点(o, 弯(P, math.radians(112) * T.nod("远山又", f), np.array([.90, -.436]), 2.5, 16.))
    bpy.context.view_layer.update()

# ---------- 后期 ----------
_缓 = {}
def 天(h, w, 云种=5):
    if (h, w, 云种) in _缓: return _缓[(h, w, 云种)]
    k = h / 1080; Y, X = np.mgrid[0:h, 0:w].astype(np.float32); x = X / w; y = Y / h
    Sk = post.ramp(y, [(0, lin('#1b2f7c')), (.08, lin('#4a4fa4')), (.17, lin('#a264a6')), (.26, lin('#ea7672')), (.36, lin('#ff9a50')), (.47, lin('#ffd08a')), (1, lin('#ffb060'))]) * 1.05
    n = post.fbm(h, w, 云种, 5, 16); cl = post.sstep(.50, .72, n) * post.sstep(.55, .12, y); Sk = Sk * (1 - cl[..., None] * .75) + cl[..., None] * post.ramp(y, [(0, lin('#4a4a8c')), (.25, lin('#c8688a')), (.4, lin('#ffa066'))]) * .95
    Sk += np.exp(-(((x - .5) / .16) ** 2 + ((y - .42) / .14) ** 2))[..., None] * np.array(lin('#ffb25a')) * .9
    r = np.random.default_rng(8)
    for _ in range(34): cv2.circle(Sk, (int(r.uniform(0, w) * 8), int(r.uniform(0, h * .2) * 8)), int(max(.7, 1.1 * k) * 8), tuple(float(c) for c in np.array([1., .95, 1.]) * r.uniform(.5, 1.9) * (1.1 * k / max(.7, 1.1 * k)) ** 2), -1, cv2.LINE_AA, 3)
    fc = post.ramp(y, [(0, lin('#5a5aa8')), (.25, lin('#9a6aa4')), (.42, lin('#d9806f')), (.52, lin('#f0a070')), (1, lin('#c08070'))]) * .8
    _缓[(h, w, 云种)] = r_ = (Sk.astype(np.float32), fc.astype(np.float32), post.fbm(h, w, 9, 30, 9, 4)); return r_
def 灰(im, f, n=70, amt=.16, rmax=4.5, seed=3):
    h, w = im.shape[:2]; r = np.random.default_rng(seed); o = np.zeros((h, w), np.float32); s = f / 24
    for _ in range(n):
        x, y, q, vx, vy, ph, a = r.uniform(0, 1), r.uniform(0, 1), r.uniform(.6, rmax) * h / 1080, r.uniform(-.004, .010), r.uniform(-.012, .002), r.uniform(0, 6.3), r.uniform(.2, 1)
        x = (x + vx * s + .006 * math.sin(s * .7 + ph) + .05) % 1.1 - .05; y = (y + vy * s + .004 * math.sin(s * .9 + ph * 2) + .05) % 1.1 - .05; a *= .75 + .25 * math.sin(s * 1.3 + ph * 3)
        cv2.circle(o, (int(x * w * 8), int(y * h * 8)), int(q * 8), float(a / (q + 1) ** .8), -1, cv2.LINE_AA, 3)
    return im + cv2.GaussianBlur(o, (0, 0), 1.2 * h / 1080)[..., None] * np.array((1., .62, .32), np.float32) * amt
def 调(f, rgb, 层, 焦=(4.3, 5.2), 虚=14., 上限=11., 杯=True, 推=1., 心=(.5, .4), 肩=None):
    z, al = 层["深度"], 层["透明"]; h, w = z.shape; k = h / 1080; Sk, fc, nz = 天(h, w); 空 = z > 5000; m = (1 - al)[..., None]; im = rgb + Sk * m
    d = np.where(空, 0, z); g = (1 - np.exp(-np.maximum(d - 7, 0) / 75.))[..., None] * (1 - m) * .92; im = im * (1 - g) + fc * g; zz = np.where(空, 1e4, z).astype(np.float32); 近, 远 = 焦
    coc = (np.where(zz > 远, np.clip((1 - 远 / zz) * 虚, 0, 上限), 0) * k).astype(np.float32); im = post.dof(im.astype(np.float32), coc, 上限 * k, 6 if 上限 < 14 else 7); fg = (zz < 近 - .1).astype(np.float32)
    if 肩: xs = (np.arange(w) + .5) / w; e = 2 * max(1, round(4 * k)) + 1; fg = np.maximum(fg, cv2.dilate(((zz < 肩[2]) & ((xs > 肩[0]) & (xs < 肩[1]))[None]).astype(np.float32), np.ones((e, e), np.uint8)))
    if fg.any():
        r = 22 * k; G_ = lambda a, s=.55: cv2.GaussianBlur(a, (0, 0), r * s); A = np.clip(G_(fg) * 1.15, 0, 1)[..., None]; wb = G_(1 - fg, .8)[..., None]; bg = G_(im * (1 - fg)[..., None], .8) / np.maximum(wb, .02); 软 = np.clip(G_(fg) * 2, 0, 1)[..., None]; im = bg * 软 + im * (1 - 软); im = im * (1 - A) + G_((rgb * fg[..., None]).astype(np.float32))
    if 杯:
        Y, X = np.mgrid[0:h, 0:w].astype(np.float32); s = f * .09; cx, cy = .5 * w, .742 * h; t = (cy - Y) / (190 * k); wob = np.sin(t * 3.2 - s) * 14 * k * np.clip(t, 0, 1) + np.sin(t * 7 - s * 1.7) * 5 * k * t; wd = (6 + 26 * np.clip(t, 0, 1.2)) * k
        a = np.exp(-((X - cx - wob) / wd) ** 2) * post.sstep(0, .12, t) * post.sstep(1.1, .35, t) * .55 + np.exp(-((X - cx + wob * 1.3 - 6 * k) / (wd * .55)) ** 2) * post.sstep(.1, .35, t) * post.sstep(1.0, .4, t) * .6; im = im + (a * (.55 + .45 * np.sin(t * 5 - s * 1.3)))[..., None] * np.array([1., .86, .74], np.float32) * .30
    im = post.辉(灰(im.astype(np.float32), f), 1., .30, k); im = post.tone(im, 1.2, 1.12)
    if 推 != 1: A = np.float32([[推, 0, (1 - 推) * 心[0] * w], [0, 推, (1 - 推) * 心[1] * h]]); im = cv2.warpAffine(im.astype(np.float32), A, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return post.finish(im, f)
