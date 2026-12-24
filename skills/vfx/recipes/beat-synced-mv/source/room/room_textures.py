"""房间用的贴图，全部拿 numpy 现算（随机数固定），不进仓库。返回 (高, 宽, 3) 的 0–1 sRGB 数组，第 0 行在下面（Blender 的习惯）。"""
import numpy as np
from scipy.ndimage import gaussian_filter as G, gaussian_filter1d as G1, map_coordinates

def hexc(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255
def mix(a, b, t): t = np.clip(t, 0, 1)[..., None]; return a * (1 - t) + b * t
def step(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def fbm(rs, h, w, s, n=4):
    """s = 最大一团的像素大小 (y, x)"""
    o = np.zeros((h, w), np.float32); a = 1
    for i in range(n):
        sy, sx = max(1, s[0] / 2 ** i), max(1, s[1] / 2 ** i); gh, gw = int(h / sy) + 4, int(w / sx) + 4; g = rs.randn(gh, gw).astype(np.float32)
        yy, xx = np.meshgrid(np.arange(h) / sy + 1, np.arange(w) / sx + 1, indexing='ij'); o += a * map_coordinates(g, [yy, xx], order=2, mode='nearest'); a *= .5
    return o / o.std()

def wood(W=1.84, D=.76, px=2600, seed=3, light='#CF9C66', mid='#B0753F', dark='#6B3E1F', planks=5):
    """上过清漆的老木桌：几块板拼的，山形纹、毛孔、木节的深浅都有。W 沿木纹方向（米）"""
    rs = np.random.RandomState(seed); k = px / W; h, w = int(D * k), px; u = np.arange(w) / k; v = np.arange(h) / k; out = np.zeros((h, w, 3), np.float32); bump = np.zeros((h, w), np.float32); edges = np.linspace(0, D, planks + 1) + np.r_[0, rs.uniform(-.018, .018, planks - 1), 0]
    pore = G(rs.randn(h, w).astype(np.float32), (.55, 22)); pore /= pore.std(); fine = G(rs.randn(h, w).astype(np.float32), (1.3, 90)); fine /= fine.std()
    for i in range(planks):
        m = (v >= edges[i]) & (v < edges[i + 1] + 1e-6); vv = v[m][:, None]; uu = u[None, :]; c = (edges[i] + edges[i + 1]) / 2 + rs.uniform(-.05, .05); wob = G1(rs.randn(w), 260) * 26; wob2 = G1(rs.randn(w), 90) * 9
        n = fbm(rs, m.sum(), w, (150, 900), 3); d0 = .035 + rs.uniform(0, .03) + .010 * wob + rs.choice([-1, 1]) * .045 * (uu - W / 2) / W * 2
        r = np.sqrt((vv - c - .010 * wob2) ** 2 + d0 ** 2) + n * .0028; ph = r * rs.uniform(95, 125) + rs.rand(); f = ph - np.floor(ph); ring = np.where(f < .78, f / .78, (1 - f) / .22) ** 2.2
        t = .20 + .52 * ring + .10 * fine[m] + .07 * n; tone = rs.uniform(-.10, .10); a, b, d = hexc(light), hexc(mid), hexc(dark); x = np.clip(t + tone, 0, 1); col = mix(a, b, step(0, .6, x)); col = mix(col, d, step(.55, 1.15, x) * .85); col = mix(col, d, np.clip((pore[m] - 1.5) * .35, 0, .55)); out[m] = col; bump[m] = -.5 * ring - .5 * np.clip(pore[m] - 1.2, 0, 2)
        j = min(h - 1, int(edges[i] * k))
        if i: out[max(0, j - 1):j + 1] *= .42; bump[max(0, j - 1):j + 1] -= 3
    blot = fbm(rs, h, w, (420, 700), 3); out *= (1 + .05 * blot)[..., None]
    return np.clip(out, 0, 1), bump

def plaster(n=1024, seed=5, amp=.03):
    rs = np.random.RandomState(seed); a = fbm(rs, n, n, (300, 300), 4); b = G(rs.randn(n, n).astype(np.float32), 1.2, mode='wrap'); b /= b.std(); return np.clip(.5 + amp * a + amp * .35 * b, 0, 1)

def cloth98(n=1024, seed=8):
    """九十年代的印花窗帘：米黄底，小碎花和叶子排成斜格"""
    rs = np.random.RandomState(seed); yy, xx = np.mgrid[0:n, 0:n] / n; img = np.ones((n, n, 3)) * hexc('#F3E6C4'); img *= (1 + .02 * np.sin(xx * n * 1.57) + .02 * np.sin(yy * n * 1.57))[..., None]; N = 5
    for i in range(N * 2):
        for j in range(N):
            cx, cy = (j + (.5 if i % 2 else 0) + .25) / N, (i + .5) / (N * 2); dx = (xx - cx + .5) % 1 - .5; dy = (yy - cy + .5) % 1 - .5; a0 = rs.rand() * 6; r = np.hypot(dx, dy) * N; th = np.arctan2(dy, dx) + a0; c = [hexc('#D9705A'), hexc('#5F8FC2'), hexc('#E0A23C')][(i + j) % 3]
            img = mix(img, c, (r < .15 + .055 * np.cos(5 * th)) * .85); img = mix(img, hexc('#F7D978'), (r < .05) * 1.)
            for s in (-1, 1): p = th - a0 + .8 * s + (i % 2) * 1.2; q = (r - .27) / .09; img = mix(img, hexc('#6FA06A'), ((q ** 2 + (np.angle(np.exp(1j * p)) / .24) ** 2) < 1) * .8)
    return np.clip(img, 0, 1).astype(np.float32)

def linen(n=512, seed=9):
    rs = np.random.RandomState(seed); a = G1(rs.randn(n, n), 14, axis=0, mode='wrap'); b = G1(rs.randn(n, n), 14, axis=1, mode='wrap'); t = a / a.std() + b / b.std(); return np.clip(hexc('#EFE9DD') * (1 + .035 * t[..., None]), 0, 1).astype(np.float32)

def mug(w=1024, h=360, seed=4, wear=1.):
    """搪瓷杯外壁：白底、口沿一圈蓝、一枝红花，磕掉几块瓷露出黑铁"""
    rs = np.random.RandomState(seed); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); img = np.ones((h, w, 3), np.float32) * hexc('#F2F0E6'); img = mix(img, hexc('#22407E'), step(h * .945, h * .952, yy)); img = mix(img, hexc('#22407E'), (np.abs(yy - h * .06) < 3) * .9)
    cx, cy = w * .5, h * .55
    for a, l in ((-.9, 100), (.7, 92), (-2.3, 88), (2.5, 80)): px, py = cx + np.cos(a - 1.2) * l * .75, cy - 30 + np.sin(a - 1.2) * l * .75; d = (xx - px) * np.cos(a - 1.2) + (yy - py) * np.sin(a - 1.2); e = -(xx - px) * np.sin(a - 1.2) + (yy - py) * np.cos(a - 1.2); img = mix(img, hexc('#2F7D4E'), step(1.05, .9, (d / 40) ** 2 + (e / 15) ** 2))
    for k, c in ((74, '#C8283A'), (52, '#DE4350'), (30, '#F07A78')):
        r = np.hypot(xx - cx, yy - cy); th = np.arctan2(yy - cy, xx - cx) + k; img = mix(img, hexc(c), step(1.02, .96, r / (k * (1 + .13 * np.cos(6 * th)))))
    img = mix(img, hexc('#F6C24A'), step(13, 11, np.hypot(xx - cx, yy - cy)))
    for _ in range(int(7 * wear)):
        x, y, r = rs.rand() * w, rs.choice([h * .97, h * .03, rs.rand() * h]), rs.uniform(5, 15) * wear; n = np.hypot((xx - x), (yy - y) * 1.2) + 3 * np.sin(np.arctan2(yy - y, xx - x) * 3 + x); img = mix(img, hexc('#5A5550'), step(r + 2, r + .5, n)); img = mix(img, hexc('#1B1A1C'), step(r - 1, r - 3, n))
    return np.clip(img, 0, 1)
