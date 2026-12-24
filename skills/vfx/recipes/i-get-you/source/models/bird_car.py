"""鸽子、木头漆车、老路灯，和这两个镜头共用的后期（全景天空跟着镜头转、光束、飘灰）。S05、S06 用。"""
import numpy as np, math, cv2
from mathutils import Vector, Matrix
from skimage.measure import marching_cubes
import bpy, post
from bk import lin, clay, glow, mesh, empty, light
from mini import MB, bend
from city import sky_img

def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def smax(a, b, k): return -smin(-a, -b, k)
def grid3(lo, hi, h):
    ax = [np.arange(lo[i], hi[i], h, np.float32) for i in range(3)]; return np.meshgrid(*ax, indexing="ij")
def ell(G, c, r, ry=0.):
    x, y, z = [G[i] - c[i] for i in range(3)]
    if ry: a = math.radians(ry); x, z = x * math.cos(a) - z * math.sin(a), x * math.sin(a) + z * math.cos(a)
    k0 = np.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2 + (z / r[2]) ** 2); k1 = np.sqrt((x / r[0] ** 2) ** 2 + (y / r[1] ** 2) ** 2 + (z / r[2] ** 2) ** 2) + 1e-6
    return k0 * (k0 - 1) / k1
def rbox(G, c, s, r):
    q = [np.abs(G[i] - c[i]) - s[i] / 2 + r for i in range(3)]
    return np.sqrt(sum(np.maximum(v, 0) ** 2 for v in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r
def poly(d, lo, h):
    V, F, _, _ = marching_cubes(d, 0., spacing=(h, h, h)); return V + np.array(lo), F[:, ::-1]

def pigeon(k, scale=1.):
    """圆胖陶土鸽子。朝 +X。返回 (身体物体, 头物体)。头绕脖子根转。原点在脚下的电线上。"""
    灰 = [("#7f8fb0", "#5d6b90"), ("#8e97ae", "#59627f"), ("#74849f", "#4c5a7a"), ("#a39a9c", "#6f5f68")][k % 4]
    a, b = np.array(lin(灰[0])), np.array(lin(灰[1])); 浅 = np.array(lin("#c3c9d6")); 暗 = np.array(lin("#30364c"))
    if ("鸽身%d" % (k % 4)) not in bpy.data.meshes:
        h = .0075; lo, hi = (-.30, -.17, -.0), (.20, .17, .34); G = grid3(lo, hi, h)
        d = ell(G, (.0, 0, .155), (.150, .132, .132), 18); d = smin(d, ell(G, (.055, 0, .20), (.105, .105, .115)), .06)
        d = smin(d, ell(G, (-.175, 0, .085), (.115, .05, .022), -24), .05)                     # 尾巴
        for s in (-1, 1): d = smin(d, ell(G, (-.045, s * .108, .165), (.135, .036, .082), 22), .012)   # 翅膀，留一道缝
        V, F = poly(d, lo, h); c = np.repeat(a[None], len(V), 0)
        肚 = post.sstep(.13, .05, V[:, 2]) * post.sstep(-.12, .0, V[:, 0]); c = c * (1 - .55 * 肚[:, None]) + 浅 * .55 * 肚[:, None]
        翅 = post.sstep(.100, .112, np.abs(V[:, 1])); c = c * (1 - .35 * 翅[:, None]) + b * .35 * 翅[:, None]
        u = V[:, 0] * .92 + V[:, 2] * .38
        for q in (-.055, -.015): m = 翅 * post.sstep(.013, .008, np.abs(u - q)); c = c * (1 - m[:, None]) + 暗 * m[:, None]
        m = post.sstep(-.20, -.235, V[:, 0]); c = c * (1 - m[:, None] * .8) + 暗 * .8 * m[:, None]
        m = post.sstep(.205, .26, V[:, 2])[:, None]; c = c * (1 - m) + np.array(lin("#4f8a72")) * m
        mt = clay("鸽泥", rough=.42, bump=.10, scale=60, mottle=.10, vcol=True, coat=.25)
        o = mesh("鸽身%d" % (k % 4), V, F, mt, c); me = o.data; bpy.data.objects.remove(o)
        # 头加脖子，原点在脖子根
        lo, hi = (-.12, -.12, -.09), (.16, .12, .25); G = grid3(lo, hi, h * .8)
        d = ell(G, (0, 0, .0), (.078, .082, .075)); d = smin(d, ell(G, (.012, 0, .07), (.055, .056, .07)), .05); d = smin(d, ell(G, (.028, 0, .137), (.074, .070, .066)), .035)
        d = smin(d, ell(G, (.092, 0, .137), (.022, .021, .015)), .012)
        V, F = poly(d, lo, h * .8); z = V[:, 2]; c = np.repeat(b[None], len(V), 0)
        绿, 紫 = np.array(lin("#3f9a78")), np.array(lin("#8a4a9c"))
        t = np.clip((z + .02) / .10, 0, 1)[:, None]; 环 = 绿 * (1 - post.sstep(.25, .7, t)) + 紫 * post.sstep(.25, .7, t); m = post.sstep(.092, .080, z)[:, None]; c = c * (1 - m) + 环 * m
        m = (post.sstep(.0290, .0235, np.sqrt((V[:, 0] - .110) ** 2 + (V[:, 1] * .9) ** 2 + (z - .146) ** 2)))[:, None]; c = c * (1 - m) + np.array(lin("#e9dfd2")) * m
        o = mesh("鸽头%d" % (k % 4), V, F, mt, c); bpy.data.objects.remove(o)
        b2 = MB(dict(喙=clay("喙", lin("#3a3640"), rough=.3, bump=0), 眼=clay("鸽眼", lin("#f0a03a"), rough=.12, bump=0, mottle=0, coat=.6), 瞳=clay("瞳", lin("#0c0a10"), rough=.06, bump=0, mottle=0, coat=1.), 皮=clay("眼皮%d" % (k % 4), tuple(b * .85), rough=.45, bump=0), 白=clay("鸽白", lin("#f2ead8"), rough=.12, bump=0, mottle=0, coat=.6)))
        b2.lathe([(0, .056), (.006, .052), (.013, .03), (.017, 0), (0, -.004)], (0, 0, 0), "喙", 12, "x")
        b2.V[-1] = b2.V[-1] + np.array([.098, 0, .130]) - np.array([0, 0, 1.]) * np.maximum(b2.V[-1][:, 0:1], 0) * .35
        def 球(c, r, m, n=16, cut=None, tilt=0.):
            th = np.linspace(0, math.pi if cut is None else cut, 10); P = np.stack([r * np.sin(th), r * np.cos(th)], 1); b2.lathe(P[::-1], (0, 0, 0), m, n); V = b2.V[-1]
            if tilt: q = math.radians(tilt); V = np.c_[V[:, 0] * math.cos(q) + V[:, 2] * math.sin(q), V[:, 1], -V[:, 0] * math.sin(q) + V[:, 2] * math.cos(q)]
            b2.V[-1] = (V + np.asarray(c)).astype(np.float32)
        for s in (-1, 1):
            e = np.array([.066, s * .044, .164]); out = np.array([.78, s * .62, .02]); out /= np.linalg.norm(out)
            球(e, .0320, "白"); 球(e + out * .0095, .0252, "眼"); 球(e + out * .0200, .0165, "瞳"); 球(e, .0355, "皮", 20, 1.36, 14)      # 眼皮压下来一半，庄重
        o = b2.obj("鸽脸%d" % (k % 4)); bpy.data.objects.remove(o)
        b3 = MB(dict(脚=clay("鸽脚", lin("#e8703a"), rough=.4, bump=.1)))
        for s in (-1, 1):
            b3.tube([(.0, s * .045, .07), (.004, s * .045, .012)], .0095, "脚", 8)
            for q in (-.017, 0, .017): b3.tube([(.004, s * .045 + q * .3, .016), (.022, s * .045 + q, .014), (.030, s * .045 + q * 1.2, -.004), (.022, s * .045 + q * 1.2, -.018)], .0068, "脚", 7)
            b3.tube([(.0, s * .045, .014), (-.02, s * .045, .008), (-.024, s * .045, -.010)], .0065, "脚", 7)
        o = b3.obj("鸽脚%d" % (k % 4)); bpy.data.objects.remove(o)
    col = bpy.context.scene.collection; D = bpy.data.meshes; j = k % 4
    root = empty("鸽根%d" % k, scale=scale)
    body = bpy.data.objects.new("身", D["鸽身%d" % j]); feet = bpy.data.objects.new("脚", D["鸽脚%d" % j]); hd = empty("颈%d" % k)
    head = bpy.data.objects.new("头", D["鸽头%d" % j]); face = bpy.data.objects.new("脸", D["鸽脸%d" % j])
    for o in (body, feet, head, face): col.objects.link(o)
    body.parent = feet.parent = hd.parent = root; head.parent = face.parent = hd; hd.location = (.062, 0, .235); return root, hd, body

def toycar(k, 色):
    """上了漆的木头小车，朝 +X，原点在后轴正下方的地面。返回 (车身组, 轮子物体, 车长)。"""
    c = lin(色); 漆 = clay("漆%d" % k, c, rough=.26, bump=.10, scale=9, mottle=.12, coat=.6)
    G0 = "车壳"
    if G0 not in bpy.data.meshes:
        h = .032; lo, hi = (-.95, -.92, .10), (3.05, .92, 1.62); G = grid3(lo, hi, h)
        d = rbox(G, (1.02, 0, .60), (3.55, 1.58, .60), .24); d = smin(d, ell(G, (2.15, 0, .78), (.78, .74, .30)), .14)       # 机盖鼓起来
        for s in (-1, 1):
            d = smin(d, ell(G, (2.05, s * .66, .62), (.62, .20, .38)), .10); d = smin(d, ell(G, (.0, s * .66, .62), (.62, .20, .40)), .10)   # 轮眉
        顶 = rbox(G, (.62, 0, 1.10), (1.95 , 1.30, .86), .30) + np.maximum(G[2] - .95, 0) * .22 * 0; d = smin(d, 顶, .12)
        for wx in (0., 2.05):
            for s in (-1, 1): cyl = np.maximum(np.sqrt((G[0] - wx) ** 2 + (G[2] - .36) ** 2) - .435, .50 - s * G[1]); d = smax(d, -cyl, .03)
        d = smax(d, -(rbox(G, (2.80, 0, .60), (.34, .62, .085), .040)), .02)                                         # 嘴，一条抿着的缝
        V, F = poly(d, lo, h); o = mesh(G0, V, F, 漆); bpy.data.objects.remove(o)
        g = 顶 - .012; win = np.minimum(np.minimum(rbox(G, (1.62, 0, 1.19), (.60, 1.06, .40), .09), rbox(G, (-.36, 0, 1.19), (.5, 1.02, .36), .09)), np.minimum(rbox(G, (1.02, 0, 1.19), (.66, 1.8, .38), .09), rbox(G, (.26, 0, 1.19), (.66, 1.8, .38), .09)))
        V, F = poly(np.maximum(g, win), lo, h); o = mesh("车窗", V, F, clay("车玻璃", lin("#1d2a48"), rough=.08, bump=0, mottle=0, spec=.9, coat=.5)); bpy.data.objects.remove(o)
        b = MB(dict(steel=clay("亮铁", lin("#d8dadf"), rough=.25, bump=0, mottle=0, metal=.85), l=glow("车灯芯", lin("#ffdc9c"), 3.4), dark=clay("胶", lin("#17171c"), rough=.6, bump=.1), o=glow("转向灯", lin("#ff8a2a"), 1.6), cream=clay("车牌底", lin("#d9d0bd"), rough=.5, bump=0), r=glow("尾灯", lin("#ff2a18"), 2.)))
        for s in (-1, 1):
            b.lathe([(.10, .0), (.185, .0), (.200, .04), (.185, .075), (.160, .078), (.150, .05)], (2.70, s * .52, .74), "steel", 26, "x"); b.lathe([(0, .085), (.07, .08), (.13, .062), (.155, .04)][::-1], (2.70, s * .52, .74), "l", 24, "x")
            b.boxes([(2.80, s * .62, .555)], [(.05, .16, .06)], "o", .02); b.tube([(1.50, s * .66, 1.02), (1.52, s * .84, 1.05)], .022, "steel", 7); b.boxes([(1.50, s * .90, 1.08)], [(.07, .18, .13)], "steel", .03)
        b.tube([(2.62, -.80, .42), (2.80, -.70, .42), (2.86, -.4, .42), (2.88, 0, .42), (2.86, .4, .42), (2.80, .70, .42), (2.62, .80, .42)], .062, "steel", 12)
        b.boxes([(2.945, 0, .425)], [(.02, .42, .12)], "cream", .01); b.boxes([(.62, 0, 1.56)], [(1.0, .03, .02)], "steel", .008)
        for s in (-1, 1): b.tube([(1.30, s * .1, 1.045 - .02), (1.94, s * .1 + .22, 1.03)], .010, "dark", 5) if 0 else None
        o = b.obj("车件"); bpy.data.objects.remove(o)
        b = MB(dict(dark=bpy.data.materials["胶"], cream=clay("轮毂", lin("#e6dcc4"), rough=.35, bump=.05, coat=.4), steel=bpy.data.materials["亮铁"]))
        for wx in (0., 2.05):
            for s in (-1, 1):
                b.lathe([(.18, -.10), (.31, -.10), (.355, -.05), (.355, .05), (.31, .10), (.18, .10)], (wx, s * .66, .355), "dark", 30, "y"); b.lathe([(0, .075), (.10, .075), (.19, .055), (.22, .09)][::s], (wx, s * .66, .355), "cream", 24, "y"); b.V[-1][:, 1] = s * .66 + s * np.abs(b.V[-1][:, 1] - s * .66)
        o = b.obj("车轮"); bpy.data.objects.remove(o)
        # 眼皮：盖住车灯上沿的漆木片
        b = MB(dict(p=漆)); 
        for s in (-1, 1):
            u = np.linspace(-.12, 1.12, 15) * math.pi; w = np.linspace(0, 1, 5); P = np.stack([np.stack([2.60 + w * .235, s * .52 + np.cos(q) * .222 * np.ones(5), .74 + (np.sin(q) * .150 + .075) * np.ones(5) - w * .02], -1) for q in u]); b.grid(P, "p")
            P2 = P.copy(); P2[:, :, 2] -= .035; P2[:, :, 1] = s * .52 + (P2[:, :, 1] - s * .52) * .93; b.grid(P2[::-1], "p"); b.grid(np.stack([P[:, -1], P2[:, -1]], 1), "p")
        o = b.obj("车眼皮"); bpy.data.objects.remove(o)
    col = bpy.context.scene.collection; D = bpy.data.meshes; root = empty("车根%d" % k); up = empty("车身%d" % k, parent=root)
    for n in ("车壳", "车窗", "车件", "车眼皮"):
        o = bpy.data.objects.new(n, D[n]); col.objects.link(o); o.parent = up
        if n in ("车壳", "车眼皮"): o.material_slots[0].link = "OBJECT"; o.material_slots[0].material = 漆
    o = bpy.data.objects.new("轮", D["车轮"]); col.objects.link(o); o.parent = root; return root, up

# ---------- 镜头和后期 ----------
def 看(cam, loc, tgt, roll=0.):
    cam.location = loc; q = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y"); cam.rotation_euler = q.to_euler()
def 相机阵(cam): bpy.context.view_layer.update(); return np.array(cam.matrix_world)[:3, :3], np.array(cam.matrix_world)[:3, 3]
def 辉(im, th=1., amt=.32, s=1.):
    """按亮度取光晕，不按单个通道取，暗细线贴着亮天时才不会染红。"""
    l = im @ np.array([.3, .55, .15], np.float32); b = im * (np.maximum(l - th, 0) / np.maximum(l, 1e-3))[..., None]; b = b * np.minimum(1, 6 / (b.max(-1, keepdims=True) + 1e-6)); o = 0; h, w = l.shape
    for sg, a in ((4, .5), (14, .3), (45, .2)):
        q = max(1, int(sg * s / 4)); d = cv2.resize(b.astype(np.float32), (w // q, h // q), interpolation=cv2.INTER_AREA); o = o + a * cv2.resize(cv2.GaussianBlur(d, (0, 0), sg * s / q), (w, h))
    return im + o * amt * np.array([1.05, .92, .78], np.float32) * 3
def 投(cam, P, w, h):
    R, t = 相机阵(cam); q = (np.atleast_2d(P) - t) @ R; f = cam.data.lens / 36 * w; d = np.maximum(-q[:, 2], .05); return np.c_[w / 2 + q[:, 0] / d * f, h / 2 - q[:, 1] / d * f], d
_天 = {}
def 天空(cam, w, h, seed=21, 朝=0., 开=130., 顶=46.):
    """天空画在一张大全景上，镜头转，天也跟着对。朝=正前方的方位角（度，+Y 为 0，向右为正）。"""
    key = (seed, h)
    if key not in _天: k = min(1., h / 1080 * 1.); _天[key] = sky_img(int(1300 * max(k, .5)), int(3400 * max(k, .5)), .90, seed, .5)
    S = _天[key]; H, W = S.shape[:2]; R, _ = 相机阵(cam); f = cam.data.lens / 36 * w; q = 4
    X, Y = np.meshgrid(np.arange(0, w + q, q), np.arange(0, h + q, q)); d = np.stack([(X - w / 2) / f, -(Y - h / 2) / f, -np.ones(X.shape)], -1) @ R.T
    az = np.degrees(np.arctan2(d[..., 0], d[..., 1])) - 朝; el = np.degrees(np.arctan2(d[..., 2], np.hypot(d[..., 0], d[..., 1])))
    mx = ((az / 开 + .5) * W).astype(np.float32); my = ((.90 - el / 顶 * .90) * H).astype(np.float32); big = lambda a: cv2.resize(a, (a.shape[1] * q, a.shape[0] * q), interpolation=cv2.INTER_LINEAR)[q // 2:q // 2 + h, q // 2:q // 2 + w]
    M = lambda a: cv2.warpAffine(a, np.float32([[1. / 1, 0, 0], [0, 1, 0]]), (a.shape[1], a.shape[0]))
    x = np.arange(w, dtype=np.float32) / q; y = np.arange(h, dtype=np.float32) / q; xx, yy = np.meshgrid(x, y)
    mx = cv2.remap(mx, xx, yy, cv2.INTER_LINEAR); my = cv2.remap(my, xx, yy, cv2.INTER_LINEAR); el = cv2.remap(el.astype(np.float32), xx, yy, cv2.INTER_LINEAR)
    return cv2.remap(S, mx, np.clip(my, 0, H - 1), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT), el
def 飘灰(im, f, n, seed, col, amt, rmax=4.):
    """灰尘光斑，慢慢往上飘，不跳。"""
    h, w = im.shape[:2]; k = h / 1080; r = np.random.default_rng(seed); o = np.zeros((h, w), np.float32)
    for _ in range(n):
        x, y, vx, vy, p, q, a = r.uniform(0, w), r.uniform(0, h), r.uniform(-.9, .9) * k, r.uniform(-1.1, -.1) * k, r.uniform(0, 6), r.uniform(.6, rmax) * k, r.uniform(.2, 1)
        X = (x + vx * f + 9 * k * math.sin(f * .045 + p)) % w; Y = (y + vy * f) % h; cv2.circle(o, (int(X * 16), int(Y * 16)), int(q * 16), float(a / (q / k + 1) ** .8 * (.7 + .3 * math.sin(f * .11 + p * 2))), -1, cv2.LINE_AA, 4)
    return im + cv2.GaussianBlur(o, (0, 0), 1.2 * k)[..., None] * np.array(col, np.float32) * amt
def 光束(im, z, cam, 束, col):
    """束: [(起点, 终点, 起半径, 终半径, 强度)]。按深度挡住，在画面上加一层软光。"""
    h, w = im.shape[:2]; s = 4; hh, ww = h // s, w // s; zz = cv2.resize(z, (ww, hh), interpolation=cv2.INTER_NEAREST); Y, X = np.mgrid[0:hh, 0:ww].astype(np.float32); O = np.zeros((hh, ww), np.float32); fo = cam.data.lens / 36 * ww
    for A, B, ra, rb, a in 束:
        (p, q), d = 投(cam, np.array([A, B]), ww, hh); v = q - p; L = np.hypot(*v) + 1e-3; v = v / L; t = ((X - p[0]) * v[0] + (Y - p[1]) * v[1]) / L; u = np.abs(-(X - p[0]) * v[1] + (Y - p[1]) * v[0]); tc = np.clip(t, 0, 1)
        r = (ra * fo / d[0]) * (1 - tc) + (rb * fo / d[1]) * tc; dep = d[0] * (1 - tc) + d[1] * tc
        O += a * post.sstep(1.05, .0, u / r) * post.sstep(-.02, .04, t) * (1 - tc) ** 1.3 * (zz > dep - .35)
    return im + cv2.resize(cv2.GaussianBlur(O, (0, 0), 2.2 * h / 1080 + .3), (w, h))[..., None] * np.array(col, np.float32)
def 成片(f, 图, 层, cam, 焦, 近=30., 远=12., 雾起=9., 雾长=60., 朝=0., seed=21, 束=(), 曝=1.2, 天量=.80, 顶=33., 灰=60, 移轴=10.):
    z, al = 层["深度"], 层["透明"]; h, w = z.shape; k = h / 1080; S, el = 天空(cam, w, h, seed, 朝, 顶=顶); S = S * 天量; 天 = z > 4000; m = (1 - al)[..., None]
    im = 图 + S * m; d = np.where(天, 0, z); fg = 1 - np.exp(-np.maximum(d - 雾起, 0) / 雾长); fc = post.ramp(el, [(-12, lin("#a07088")), (0, lin("#f0a070")), (6, lin("#d98078")), (16, lin("#8a68a8")), (30, lin("#4f58a4"))]) * .82
    fg = (fg[..., None] * (1 - m)) * .92; im = im * (1 - fg) + fc * fg
    if len(束): im = 光束(im, np.where(天, 1e4, z), cam, 束, lin("#ffcf8a"))
    zz = np.where(天, 1e3, z); a, b = 焦; Y = np.mgrid[0:h, 0:w][0] / h; coc = np.where(zz > b, (1 - b / zz) * 远, np.where(zz < a, (a / zz - 1) * 近, 0)); coc += np.clip(np.abs(Y - .5) - .40, 0, 1) * 移轴 * (coc > .4)
    coc = (np.clip(coc - .4, 0, 13) * k).astype(np.float32); coc = np.where(天, np.minimum(coc, 3 * k), coc).astype(np.float32)
    im = post.dof(im, coc, 13 * k); im = 飘灰(im, f, 灰, 5, (1., .62, .32), .15); im = 辉(im, 1.0, .32, k); return post.finish(post.tone(im, 曝, 1.13), f)
