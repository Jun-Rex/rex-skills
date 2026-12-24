"""一次性算好贴图：键帽字、屏幕壁纸、木桌、电路板、拉丝。python textures.py"""
import numpy as np, os, cv2
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, zoom
from place import ROOT, TOOLS, SET
D = ROOT + '/tex'
INTER = '/usr/share/fonts/opentype/inter/'
from layout import KEYS, CELL   # 键盘表

def save(a, n): Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(os.path.join(D, n))

def keys():
    # 图集：每个键一格 256×256，按键宽高等比放字；底色分深灰和橙色
    n = len(KEYS); cols = 10; rows = -(-n // cols); S = 256
    im = Image.new('RGB', (cols * S, rows * S), (20, 20, 22)); d = ImageDraw.Draw(im)
    for i, k in enumerate(KEYS):
        x0, y0 = (i % cols) * S, (i // cols) * S
        bg = {'dark': (26, 27, 30), 'orange': (226, 78, 16), 'light': (196, 194, 188)}[k['tone']]
        fg = {'dark': (236, 236, 232), 'orange': (255, 246, 232), 'light': (40, 40, 42)}[k['tone']]
        d.rectangle([x0, y0, x0 + S - 1, y0 + S - 1], fill=bg)
        # 每厘米像素：长边铺满一格
        L = max(k['w'], k['h']); ppc = S / L
        t = k['label']
        if t == 'SPACE': t = str(SET.get('空格键上的字') or '')
        if not t: continue
        size = k['fs'] * ppc
        font = INTER + ('Inter-SemiBold.otf' if len(t) < 3 else 'Inter-Medium.otf') if t.isascii() or len(t) == 1 else TOOLS + '/font/nsc-900.ttf'      # Inter 里没有汉字
        f = ImageFont.truetype(font, max(8, int(size)))
        if d.textlength(t, font=f) > 226: f = ImageFont.truetype(font, max(8, int(size * 226 / d.textlength(t, font=f))))      # 字多就缩小，不出键帽
        b = d.textbbox((0, 0), t, font=f)
        cx, cy = x0 + S / 2, y0 + S / 2
        d.text((cx - (b[0] + b[2]) / 2, cy - (b[1] + b[3]) / 2), t, font=f, fill=fg)
    im.save(os.path.join(D, 'keys.png'))

def noise(h, w, sc, seed, wrap=False):
    r = np.random.default_rng(seed); a = np.zeros((h, w)); amp = 1; tot = 0
    for s in sc:
        g = r.standard_normal((max(2, int(h / s[0]) + 3), max(2, int(w / s[1]) + 3)))
        if wrap:      # 横向首尾相接，木纹平铺不露接缝
            g = r.standard_normal((g.shape[0], max(2, round(w / s[1])))); z = cv2.resize(np.tile(g, (1, 3)), (3 * w, h), interpolation=cv2.INTER_CUBIC)[:, w:2 * w]
        else: z = cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
        a += amp * z; tot += amp; amp *= .55
    return a / tot

def wallpaper():
    W, H = 1536, 1030
    ph = str(SET.get('屏幕照片') or '').strip()
    if ph:      # 用自己的照片：从正中间裁成屏幕的比例
        from PIL import ImageOps
        im = ImageOps.exif_transpose(Image.open(os.path.expanduser(ph))).convert('RGB'); ImageOps.fit(im, (W, H), Image.LANCZOS).save(os.path.join(D, 'wall.png')); return
    y = np.linspace(1, 0, H)[:, None]; x = np.linspace(-1, 1, W)[None]
    # 地平线是一道弧：夜空从靛蓝往下过渡到紫、玫红、橙
    hz = .02 + .07 * (1 - x ** 2)
    t = np.clip((y - hz) / (1 - hz), 0, 1) + .03 * noise(H, W, [(300, 700), (120, 400)], 3)
    t = np.clip(t, 0, 1)
    P = [0, .10, .26, .48, .75, 1]
    C = np.array([(255, 176, 92), (246, 104, 62), (190, 44, 92), (84, 34, 128), (24, 26, 92), (8, 10, 40)], float)
    img = np.stack([np.interp(t, P, C[:, c]) for c in range(3)], -1)
    below = np.clip((hz - y) / .012, 0, 1)[..., None]
    g = np.array([14, 10, 30.]) + np.array([60, 22, 26.]) * np.exp(-np.clip(hz - y, 0, 1) / .03)[..., None]
    img = img * (1 - below) + g * below
    r = np.random.default_rng(5); st = np.zeros((H, W))
    for _ in range(420):
        yy, xx = int(r.uniform(0, H * .62)), int(r.uniform(0, W)); st[yy, xx] = r.uniform(.3, 1) ** 2 * 9
    st = gaussian_filter(st, .9); img += (st[..., None] * 255 * np.array([.9, .95, 1.1])) * np.clip((y[..., None] - .4) * 3, 0, 1)
    save(img, 'wall.png')

def wood():
    H, W = 2048, 2048; out = np.zeros((H, W, 3)); pl = 6; ph = H // pl
    rng = np.random.default_rng(11)
    for p in range(pl):
        h = ph + (H - pl * ph if p == pl - 1 else 0)
        n1 = noise(h, W, [(h / 1.6, 1400), (70, 700), (30, 400)], 20 + p, True)
        v = np.linspace(0, 1, h)[:, None] * rng.uniform(5, 9) + n1 * .9 + rng.uniform(0, 9)
        ring = (np.sin(v * 6.283) * .5 + .5) ** 1.6
        fine = noise(h, W, [(3, 260), (1.6, 120)], 50 + p, True); pore = np.clip(noise(h, W, [(2.2, 46)], 80 + p, True) - 1.1, 0, 1)
        t = np.clip(.45 + .20 * ring + .11 * fine, 0, 1)
        c0, c1 = np.array([70, 46, 32.]), np.array([146, 104, 72.])
        img = c0 + (c1 - c0) * t[..., None]; img *= rng.uniform(.88, 1.1); img *= (1 - .24 * np.clip(pore * 1.6, 0, 1))[..., None]
        e = np.minimum(np.arange(h), h - 1 - np.arange(h))[:, None, None]; img *= .35 + .65 * np.clip(e / 3., 0, 1)
        out[p * ph:p * ph + h] = img
    save(out, 'wood.png')
    g = out.mean(-1); save(95 + (140 - g) * .45 + 10 * noise(H, W, [(60, 300)], 7, True), 'wood_r.png')

def pcb():
    S = 1024; im = Image.new('RGB', (S, S), (8, 58, 38)); d = ImageDraw.Draw(im); r = np.random.default_rng(9)
    for _ in range(260):   # 走线
        x, y = r.integers(0, S, 2); c = (18, 92, 60)
        k = r.integers(3, 9); L1, L2, dg = r.integers(40, 260), r.integers(30, 200), r.integers(20, 80)
        hv = r.random() < .5; sx, sy = r.choice([-1, 1], 2)
        for j in range(k):
            o = j * 7
            pts = [(x, y + o), (x + sx * L1, y + o), (x + sx * (L1 + dg), y + o + sy * dg), (x + sx * (L1 + dg + L2), y + o + sy * dg)]
            if not hv: pts = [(b, a) for a, b in pts]
            d.line(pts, fill=c, width=3)
    for _ in range(900):   # 过孔
        x, y = r.integers(4, S - 4, 2); d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(196, 160, 84)); d.ellipse([x - 1.6, y - 1.6, x + 1.6, y + 1.6], fill=(10, 20, 14))
    for _ in range(120):   # 丝印
        x, y = r.integers(4, S - 60, 2); w, h = r.integers(12, 46, 2); d.rectangle([x, y, x + w, y + h], outline=(206, 214, 206), width=1)
    im.save(os.path.join(D, 'pcb.png'))

def chip():
    S = 256; im = Image.new('RGB', (S, S), (22, 22, 24)); d = ImageDraw.Draw(im); f = ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf', 34)
    for i, t in enumerate(['X24-7A', '1024K', '26.40']): d.text((52, 66 + i * 42), t, font=f, fill=(120, 122, 120))
    d.ellipse([22, 22, 42, 42], fill=(60, 60, 62)); im.save(os.path.join(D, 'chip.png'))

def brush():
    a = noise(1024, 1024, [(1.2, 500), (3, 700), (1.1, 90)], 4); save(128 + 60 * a, 'brush.png')

if __name__ == '__main__':
    os.makedirs(D, exist_ok=True)
    keys(); wallpaper(); wood(); pcb(); chip(); brush(); open(D + '/做完', 'w').write('ok'); print('贴图好了', D)
