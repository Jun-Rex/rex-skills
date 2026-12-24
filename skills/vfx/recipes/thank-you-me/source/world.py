"""世界: 季节长路、树、云、雨雪花叶、门、天色。门在 y=0，旧的一年在 y<0，路从门口往 -Y 铺出去，越远越高，12 月最近，1 月最远。"""
import math, os
from core import *
from scene import *
from config import FONT, DOOR

RNG = np.random.default_rng
MD = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
# 1..12 月的地面色
GC = ['#EEF3FB', '#D6E4F8', '#F48FAB', '#FBBFCB', '#A6DA62', '#4FB45A', '#2A9480', '#4C6A94', '#FFC530', '#F5861C', '#C24F2C', '#E6EEFC']
GCL = np.array([srgb(c) for c in GC])

# ---------------------------------------------------------------- 路
D0, D1 = 8.6, 54.0   # 站人的路段: 离门多远开始、多远结束
FLAT = 9.0           # 门前这么远以内是平地（抱团的地方）
HUG = V(0, -5.2, 0)  # 抱团的圆心附近，主角站的地方
def px(d):
    d = np.asarray(d, float); A = 7.2 * np.clip((d - 7) / 16, 0, 1)**1.15 * (1 + .012 * np.clip(d - 20, 0, 99))
    return A * np.sin(2 * math.pi * (d - 7) / 27.)
_dd = np.linspace(-6, 90, 4000); _xx = px(_dd)
_ss = np.r_[0, np.cumsum(np.hypot(np.diff(_dd), np.diff(_xx)))]; _s0 = np.interp(D0, _dd, _ss); _s1 = np.interp(D1, _dd, _ss)
def road(s):
    """s: 0 = 12 月 31 日(门口) .. 1 = 1 月 1 日。返回中心点 x,y 和切线(往门)、右手法线"""
    d = np.interp(_s0 + np.asarray(s, float) * (_s1 - _s0), _ss, _dd); e = .02
    x = px(d); tx = px(d - e) - px(d + e); L = np.hypot(tx, 2 * e); tx = tx / L; ty = 2 * e / L
    return x, -d, tx, ty
MB = np.r_[0, np.cumsum(MD[::-1])] / 365.                         # 从门往外的月份边界（s）
DB = np.interp(_s0 + MB * (_s1 - _s0), _ss, _dd); DB[0] = -99     # 对应的 d
DBx = DB.copy(); DBx[-1] = 200
def roaddist(x, y):
    """到路中心的水平距离（近似，够用）"""
    x = np.asarray(x, float); d = -np.asarray(y, float); best = np.full(x.shape, 1e9)
    for o in np.linspace(-6, 6, 25):
        best = np.minimum(best, np.hypot(x - px(d + o), o))
    return best
def band(x, y):
    """连续月份号 0..12（0=12月，从门往外）+ 段内位置"""
    d = -np.asarray(y, float); off = np.clip((np.abs(x - px(d)) - 3) / 8, 0, 1)
    d = d + off * (1.1 * np.sin(x * .21 + 1.3) + .7 * np.sin(x * .09 + d * .05 + .4))
    k = np.clip(np.searchsorted(DBx, d, 'right') - 1, 0, 11)
    return k, d
def base_h(d):   # 越远越陡，像一张往上卷的桌布，十二条颜色才能一层层露出来
    t = np.clip(np.asarray(d, float) - FLAT, 0, None); return .054 * np.minimum(t, 50)**1.40 + .20 * np.clip(t - 50, 0, None)
_HB = base_h(np.clip(DBx, 0, 70))
def hf(x, y, rd=None):
    x = np.asarray(x, float); y = np.asarray(y, float)
    k, d = band(x, y); rd = roaddist(x, y) if rd is None else rd; off = np.clip((rd - 2.9) / 2.2, 0, 1); off = off * off * (3 - 2 * off)
    lo = np.clip(DBx[k], FLAT - 1, 62); hi = np.clip(DBx[k + 1], FLAT - 1, 78); u = np.clip((d - lo) / (hi - lo + 1e-6), 0, 1)
    st = np.clip(u / .30, 0, 1); st = st * st * (3 - 2 * st); st = .80 * st + .20 * u
    a = base_h(lo); b = base_h(hi); ter = a + (b - a) * st
    smo = base_h(-y)
    roll = off * np.clip(d / 20, 0, 1) * (.55 * np.sin(x * .17 + d * .11) + .35 * np.sin(x * .31 - d * .07 + 2)) * .8
    side = np.clip((np.abs(x) - 16) / 30, 0, 1)**1.5 * 4 * np.clip(d / 15, 0, 1)
    far = np.clip((d - 57) / 25, 0, 1)**1.3 * (1.5 + 2.2 * np.sin(x * .07 + 1) + 1.2 * np.sin(x * .19))
    berm = .10 * np.exp(-((rd - 3.3) / .28)**2) * (np.asarray(-y) > 5)
    near = .05 * np.sin(x * .9 + y * .7) * np.sin(y * .8 - x * .3) * np.clip((rd - .5) / 2, 0, 1)
    return smo * (1 - off) + ter * off + roll + side + far + berm + near
def cf(x, y, rd=None):
    k, d = band(x, y); m = 11 - k; c = GCL[m].copy(); rd = roaddist(x, y) if rd is None else rd
    kk = np.clip(DBx[k + 1], 0, 80) - d                       # 每段靠里的边稍暗，靠门的边稍亮
    c *= (1 + .10 * np.clip(1 - (d - np.clip(DBx[k], 0, 80)) / 1.2, 0, 1))[:, None]
    r = 1 / (1 + np.exp(np.clip((rd - 1.0) / .05, -40, 40))); lt = c * .22 + np.array([.95, .90, .82]) * .78
    r = r * (-y > 1.5) * np.clip((-y - 1.5) / 2, 0, 1)
    c = c * (1 - r)[:, None] + lt * r[:, None]
    # 两边站人的地方颜色略深一点，像被踩实
    q = np.exp(-((rd - 2.0) / .9)**2) * .06; return c * (1 - q)[:, None]
def terrain(buf, y0=-95, y1=14, near=None, wx=62):
    """不等距网格: 越靠近路越密"""
    Y = np.r_[np.arange(y0, -58, .8), np.arange(-58, y1, .13)]
    u = np.linspace(-1, 1, 361); X = np.sign(u) * (np.abs(u) * 16 + np.abs(u)**5 * (wx - 16))
    XX, YY = np.meshgrid(X, Y); XX = XX.ravel(); YY = YY.ravel(); rd = roaddist(XX, YY)
    P = np.stack([XX, YY, hf(XX, YY, rd)], -1); buf.add(P, grid_faces(len(Y), len(X), False), cf(XX, YY, rd), rough=.8, mat='ground')
def hz(x, y): return float(hf(np.array([x]), np.array([y]))[0])

# ---------------------------------------------------------------- 树、云、雨、雪
WHITE = srgb('#F4F7FC')
def tree(b, x, y, m, k, r, lod=1):
    """m 月份 0..11。k 大小"""
    z = hz(x, y) - .05; c = V(x, y, z); wood = srgb('#6E4A38'); I = np.eye(3); nn, mm = ((9, 14), (7, 10))[lod]
    if m in (11, 0, 1):    # 雪松: 三层圆锥
        g = srgb('#5F8791') if m != 1 else srgb('#76A0A0')
        cyl(b, c, c + V(0, 0, .5 * k), .09 * k, wood, m=8)
        for i, (zz, R, H) in enumerate(((.32, .62, .75), (.78, .48, .65), (1.18, .33, .55))):
            lathe(b, c + V(0, 0, zz * k), rz(r.random() * 360), [(0, 0), (.0, R * k * .8), (.05 * k, R * k), (.13 * k, R * k * .93), (H * k * .55, R * k * .5), (H * k * .9, R * .16 * k), (H * k, 0)], g * .95, m=16)
            lathe(b, c + V(0, 0, (zz + .17) * k), rz(r.random() * 360), [(0, 0), (.0, R * k * .80), (.05 * k, R * k * .84), (H * k * .5, R * k * .46), (H * k * .82, R * .15 * k), (H * k * .9, 0)], WHITE, m=16)
        return
    col = {2: '#EE8FA8', 3: '#F8C6CE', 4: '#93C65C', 5: '#4F9F55', 6: '#2F7E68', 7: '#46607A', 8: '#EDB637', 9: '#E3762A', 10: '#A9452F'}[m]
    col = srgb(col); top = c + V(r.normal() * .08, r.normal() * .08, .85) * k
    tube(b, np.stack([c, c + (top - c) * .5 + V(.03, 0, 0) * k, top]), np.array([.10, .075, .06]) * k, wood, m=7)
    if m == 7:
        ell(b, c + V(0, 0, 1.15 * k), I, V(.38, .38, .95) * k, col, n=nn, m=mm); return
    for i in range(5):
        a = i * 72 + r.random() * 40; o = V(math.cos(a * R2) * .36, math.sin(a * R2) * .36, r.random() * .25 - .02) if i else V(0, 0, .32)
        ell(b, top + o * k, I, V(1, 1, .9) * k * (.40 + r.random() * .10 + (.08 if i == 0 else 0)), col * (.92 + r.random() * .16), n=nn, m=mm)
def trees(b, seed=5, n=230, keep=None, dmin=5, dmax=70, xmax=34):
    r = RNG(seed); pts = []
    for _ in range(9000):
        if len(pts) >= n: break
        d = dmin + (dmax - dmin) * r.random(); x = (r.random() * 2 - 1) * min(xmax, 9 + d * .62)
        rd = float(roaddist(np.array([x]), np.array([-d]))[0])
        if rd < 4.3 or any((x - a)**2 + (d - e)**2 < 2.2 for a, e in pts): continue
        k = (.75 + r.random() * .75) * (1 if rd > 5.5 else .7)
        inner = abs(x) < abs(px(d)) + 2
        if inner and r.random() < .55: continue
        if inner: k *= .75
        if keep is not None and not keep(x, -d): continue
        pts.append((x, d)); m = 11 - int(band(np.array([x]), np.array([-d]))[0][0]); tree(b, x, -d, m, k, r)
def cloud(b, c, s, col, r, n=7, mat='clay', nn=9, mm=14):
    for i in range(n):
        o = V((i / (n - 1) - .5) * 2.2, r.normal() * .22, r.random() * .28); R = (.62 - .32 * abs(i / (n - 1) - .5) * 2) * (.85 + r.random() * .35)
        ell(b, c + o * s, np.eye(3), V(1.05, .9, .78) * R * s, col * (.93 + .12 * r.random()), n=nn, m=mm, mat=mat, rough=.75)
def storm(b, t=0., seed=3, dens=1., lo=7, zc=5.6):
    """8 月头顶一溜陶土雨云 + 斜雨丝"""
    r = RNG(seed); d0, d1 = DB[4], DB[5]; col = srgb('#6B7F9C')
    for x, k in ((-13, 1.2), (-9.2, 1.9), (-5.2, 1.5), (-1.4, 2.1), (2.8, 1.6), (6.2, 2.0), (10.4, 1.4)):
        d = (d0 + d1) / 2 + r.normal() * .8; cloud(b, V(x, -d, base_h(d) + zc + r.random() * .5 + k * .25), k, col * (.9 + .25 * r.random()), r, n=6)
    rain(b, t, r, int(800 * dens), -13, 11, -d1 - .3, -d0 + .3, zc)
def rain(b, t, r, n, x0, x1, y0, y1, H, rad=.011, L=.55, col=(.62, .75, .92)):
    P = r.random((n, 3)); sp = 9.
    x = x0 + (x1 - x0) * P[:, 0]; y = y0 + (y1 - y0) * P[:, 1]; z = (P[:, 2] * H - t * sp) % H; g = hf(x, y)
    for i in range(n):
        a = V(x[i], y[i], g[i] + z[i]); tube(b, np.stack([a, a + V(.10, 0, 1) * L * .5, a + V(.10, 0, 1) * L]), rad, V(*col), m=4, cap=1, rough=.2, emit=.35)
EYE = None
def flakes(b, n, box, seed=1, t=0., rad=.016, col=(.95, .97, 1), emit=.25):
    """飘着的小雪球。box=(x0,x1,y0,y1,z0,z1)"""
    r = RNG(seed); x0, x1, y0, y1, z0, z1 = box
    for i in range(n):
        p = r.random(3); v = .35 + r.random() * .3; ph = r.random() * 6.3
        z = z0 + (p[2] * (z1 - z0) - v * t) % (z1 - z0); c = V(x0 + (x1 - x0) * p[0] + .12 * math.sin(t * 1.1 + ph), y0 + (y1 - y0) * p[1] + .1 * math.cos(t * .9 + ph), z)
        k = .6 + r.random() * .8
        if EYE is not None and np.linalg.norm(c - EYE) < 1.1: continue      # 贴着镜头的雪不画
        ell(b, c, np.eye(3), V(1, 1, 1) * rad * k, V(*col), n=7, m=10, emit=emit)
def petals(b, n, box, cols, seed=2, t=0., s=.045):
    """花瓣/落叶: 压扁的小椭球"""
    r = RNG(seed); x0, x1, y0, y1, z0, z1 = box
    for i in range(n):
        p = r.random(3); v = .3 + r.random() * .4; ph = r.random() * 6.3
        z = z0 + (p[2] * (z1 - z0) - v * t) % (z1 - z0); c = V(x0 + (x1 - x0) * p[0] + .25 * math.sin(t * 1.3 + ph), y0 + (y1 - y0) * p[1] + .2 * math.cos(t + ph), z)
        k = s * (.7 + r.random() * .7); ell(b, c, rz(ph * 57 + t * 60) @ rx(ph * 90 + t * 90), V(1, .62, .16) * k, cols[i % len(cols)], n=6, m=8)
def ground_bits(b, n, x0, x1, y0, y1, cols, seed=4, s=.05, avoid=0.):
    r = RNG(seed); x = x0 + (x1 - x0) * r.random(n); y = y0 + (y1 - y0) * r.random(n); z = hf(x, y)
    for i in range(n):
        k = s * (.7 + r.random() * .7); ell(b, V(x[i], y[i], z[i] + k * .16), rz(r.random() * 360) @ rx(r.normal() * 12), V(1, .62, .18) * k, cols[i % len(cols)], n=6, m=8)
def stars(b, n=170, seed=8, R=300, yaw=(-60, 60), el=(9, 50), face=-1):
    r = RNG(seed)
    for i in range(n):
        a = (yaw[0] + (yaw[1] - yaw[0]) * r.random()) * R2; e = (el[0] + (el[1] - el[0]) * r.random()) * R2
        ell(b, V(math.sin(a) * math.cos(e), face * math.cos(a) * math.cos(e), math.sin(e)) * R, np.eye(3), V(1, 1, 1) * R * .0011 * (.6 + r.random()**3 * 1.6), V(1, .95, .85), n=5, m=6, emit=3.5)


# ---------------------------------------------------------------- 门
_TXT = {}
def textmesh(txt, size, font=FONT, ext=.012, bev=.006):
    import bpy
    k = (txt, size)
    if k not in _TXT:
        cu = bpy.data.curves.new('t', 'FONT'); cu.body = txt; cu.font = bpy.data.fonts.load(font); cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = ext; cu.bevel_depth = bev; cu.bevel_resolution = 2; cu.resolution_u = 4; cu.offset = .0
        ob = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(ob); dg = bpy.context.evaluated_depsgraph_get(); me = ob.evaluated_get(dg).to_mesh()
        P = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3); F = []
        for p in me.polygons:
            v = list(p.vertices)
            for i in range(1, len(v) - 1): F.append([v[0], v[i], v[i + 1], v[i + 1]])
        bpy.data.objects.remove(ob); _TXT[k] = (P, np.array(F))
    return _TXT[k]
def text(b, txt, c, M, size, col, **k):
    """M 的三列: 字的右、上、朝外"""
    P, F = textmesh(txt, size); b.add(P @ np.asarray(M).T + c, F, col, mat='flat', **k)
def door(buf, op=0., gap=1., text=True, glow=1.):
    """站在雪里的一扇门。op 开门角度（往里 +Y 推开），铰链在左边(-x)"""
    I = np.eye(3); W, H = .92, 1.62; fr = srgb('#8a5a3c'); dc = srgb('#1F5A63'); dk = srgb('#17474F'); br = srgb('#e8b75a'); hot = srgb('#ffb45a')
    ar = lambda w, h, n=15: np.array([[-w, 0]] + [[-w * math.cos(a), h - w + w * math.sin(a)] for a in np.linspace(0, math.pi, n)] + [[w, 0]])
    o = ar(W / 2 + .10, H + .12, 21); tube(buf, np.stack([o[:, 0], np.zeros(len(o)), o[:, 1] - .03], -1), .085, fr, m=12, hint=(0, 1, 0))
    rbox(buf, (0, -.02, .02), I, V(W + .46, .46, .09), srgb('#a9b4c8'), r=.03)
    # 门里的光（门后一片发光的面）
    p = ar(W / 2 + .05, H + .05, 21); P = np.stack([p[:, 0], np.full(len(p), .06), p[:, 1]], -1); c = P.mean(0)
    n = len(P); Q = np.concatenate([P, np.repeat(c[None], n, 0)]); buf.add(Q, grid_faces(2, n, True), hot, emit=11. * glow)
    # 门板
    M = rz(op); hinge = V(-W / 2 + .015, -.01, 0); th = .06
    q = ar(W / 2 - .022 * gap, H - .022 * gap, 21); q[:, 1] = np.maximum(q[:, 1], .10 + .012 * gap); q[:, 0] += W / 2 - .015
    def pl(pp, y0, y1, col, bev=.02, **k):
        cc = pp.mean(0); rows = []
        for yy, s in ((y0, 0), (y0, 1 - bev / .45), (y0 + bev * .6, 1), (y1, 1), (y1, 0)):
            r2 = cc + (pp - cc) * s; rows.append(np.stack([r2[:, 0], np.full(len(pp), yy), r2[:, 1]], -1))
        buf.add(np.concatenate(rows) @ M.T + hinge, grid_faces(5, len(pp), True), col, **k)
    pl(q, -.05, .02, dc)
    for (x0, x1, z0, z1) in ((.10, .40, .22, .70), (.49, .79, .22, .70)):
        rbox(buf, hinge + M @ V((x0 + x1) / 2, -.052, (z0 + z1) / 2), M, V(x1 - x0, .03, z1 - z0), dk, r=.014)
    hd = hinge + M @ V(.80, -.05, .60); cyl(buf, hd, hd + M @ V(0, -.075, 0), .017, br, rough=.25); ell(buf, hd + M @ V(0, -.095, 0), M, V(.043, .034, .043), br, rough=.22, n=10, m=16)
    if text:
        P, F = textmesh(DOOR, .185); P = P * min(1, .60 / np.ptp(P[:, 0])); c = hinge + M @ V(.445, -.060, 1.13); R = np.stack([M[:, 0], V(0, 0, 1), -M[:, 1]], 1)
        buf.add(P @ R.T + c, F, srgb('#FFE9C2'), emit=.45, mat='flat')
    return hd + M @ V(0, -.10, 0), hinge, M

def footprints(paths):
    """脚印: [(x,y,yaw)]，返回给 terrain 用的压痕函数"""
    F = np.array(paths)
    def f(x, y, z, c):
        for fx, fy, a in F:
            dx, dy = x - fx, y - fy; i = dx * dx + dy * dy < .04
            if i.any():
                ca, sa = math.cos(a * R2), math.sin(a * R2); u = dx[i] * ca + dy[i] * sa; v = -dx[i] * sa + dy[i] * ca
                g = np.exp(-((u / .055) ** 4 + (v / .10) ** 4)); z[i] -= .035 * g; c[i] *= (1 - .35 * g)[:, None]
        return z, c
    return f

# ---------------------------------------------------------------- 舞台: 关掉发光面当灯，省时间
class Set(Stage):
    def __init__(s, *a, **k):
        k.setdefault('look', 'AgX - Punchy'); super().__init__(*a, **k)
    def _mats(s):
        super()._mats(); m, b, N = s._mat('flat'); b.inputs['Specular IOR Level'].default_value = .3
        for m in s.mats.values(): m.cycles.emission_sampling = 'NONE'
        s.mats['ground'].node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .12
    def _upload(s, name, *a):
        super()._upload(name, *a)
        if name == 'flat': s.obs[name].data.shade_flat()


# ---------------------------------------------------------------- 灯从门口往远处一段段亮起来
def light_up(buf, front, soft=2.2, dark=.10, tint=(.55, .75, 1.25), mats=None):
    """离门 front 米以内是亮的，外面压暗。直接改顶点颜色，不加灯"""
    if front > 95: return
    for m, d in buf.d.items():
        if mats and m not in mats: continue
        for P, C, M in zip(d['P'], d['C'], d['M']):
            k = np.clip((front + P[:, 1]) / soft + 1, 0, 1); k = k * k * (3 - 2 * k); t = np.array(tint) * dark
            C[:, :3] *= t + (1 - t) * k[:, None]; M[:, 1] *= .05 + .95 * k
