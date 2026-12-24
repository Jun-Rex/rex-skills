"""后期：线性 HDR + 深度 -> 8 位成片帧。只由 f 决定，同一帧重跑逐像素一样。

apply(rgb, depth, f, **参数) -> uint8 (h,w,3) RGB
参数（镜头模块的 post(f) 给）：
  exposure 曝光倍数       warp 0..1 热浪强度      warp_y (上,下) 热浪所在的画面高度比例
  sat 饱和  warm -1..1 暖 contrast 反差  fade 0..1 黑
  bloom 辉光倍数 grain 颗粒倍数 vignette 暗角倍数 ca 色散倍数 lift 黑位
  warp_near/warp_far 米，热浪从多远开始、到多远满
  mist 0..1 穿云时扑到镜头上的云气   mist_col 云气颜色（线性）   mist_v 云气每帧往下流多少像素
"""
import numpy as np, cv2

LUMA = np.array([.2126, .7152, .0722], np.float32)
默认 = dict(exposure=1.0, warp=0.0, warp_y=(0.0, 1.0), sat=1.0, warm=0.0, contrast=1.0, fade=0.0,
          bloom=1.0, grain=1.0, vignette=1.0, ca=1.0, lift=0.016, warp_near=60.0, warp_far=350.0,
          mist=0.0, mist_col=(.7, .66, .6), mist_v=420.0)


def _ss(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


# ---------- 热浪 ----------
_噪 = {}
def _tile(seed, n=256, cut=10):
    """可无缝平铺的低频噪声，频域造，均值 0 方差 1。"""
    if (seed, cut) not in _噪:
        r = np.random.default_rng(9000 + seed)
        k = np.fft.fftfreq(n) * n
        kr = np.hypot(k[:, None], k[None, :])
        a = np.fft.fft2(r.standard_normal((n, n))) * np.exp(-(kr / cut) ** 2) * (kr > .5)
        g = np.fft.ifft2(a).real
        g = (g / g.std()).astype(np.float32)
        _噪[(seed, cut)] = np.pad(g, ((0, 1), (0, 1)), mode='wrap')
    return _噪[(seed, cut)]


def _flow(h, w, f, seed, cell_x, cell_y, vx, vy, cut):
    """噪声贴图按像素速度连续流动；cell 是一整张噪声铺多大（按 1080p 像素）。"""
    s = w / 1920.0
    g = _tile(seed, cut=cut)
    hh, ww = h // 4 + 1, w // 4 + 1                       # 四分之一分辨率算，再放大
    X = ((np.arange(ww, dtype=np.float32) * 4 / s + vx * f) / cell_x * 256) % 256
    Y = ((np.arange(hh, dtype=np.float32) * 4 / s + vy * f) / cell_y * 256) % 256
    mx = np.broadcast_to(X[None, :], (hh, ww)).astype(np.float32)
    my = np.broadcast_to(Y[:, None], (hh, ww)).astype(np.float32)
    n = cv2.remap(g, mx, my, cv2.INTER_LINEAR)
    return cv2.resize(n, (ww * 4, hh * 4), interpolation=cv2.INTER_CUBIC)[:h, :w]


def _warp(depth, f, p):
    h, w = depth.shape
    s = w / 1920.0
    d = np.where(np.isfinite(depth) & (depth > 0), depth, 1e6).astype(np.float32)
    m = _ss(p['warp_near'], p['warp_far'], d).astype(np.float32)
    k = max(3, int(9 * s) | 1)
    m = cv2.GaussianBlur(cv2.erode(m, np.ones((k, k), np.uint8)), (0, 0), 3 * s + .5)   # 近处主体的边不被拖出来
    y = (np.arange(h, dtype=np.float32) + .5) / h
    a, b = p['warp_y']
    e = max(.015, (b - a) * .25)
    band = _ss(a - e * .5, a + e, y) * (1 - _ss(b - e, b + e * .5, y))
    m *= band[:, None]
    # 横条状气层往上升：横向长、竖向短；两层速度不同，叠出「抖」
    n1 = _flow(h, w, f, 1, 1500, 520, 2.1, 7.5, 10)
    n2 = _flow(h, w, f, 2, 760, 250, -3.3, 12.0, 11)
    n3 = _flow(h, w, f, 3, 1300, 460, 1.4, 6.3, 10)
    amp = 4.0 * s * float(p['warp']) * m
    dx = np.clip(.42 * n1 + .28 * n2, -1.4, 1.4) * amp * .8
    dy = np.clip(.40 * n3 + .30 * n2, -1.4, 1.4) * amp
    return dx, dy, m


# ---------- 颗粒 ----------
def _grain(h, w, f):
    r = np.random.default_rng(777000 + int(f))
    s = w / 1920.0
    g = r.standard_normal((h, w), dtype=np.float32)
    if s > .7:
        g = cv2.GaussianBlur(g, (0, 0), .62); g *= 1 / max(float(g.std()), 1e-6)
    c = r.standard_normal((h // 2 + 1, w // 2 + 1, 2), dtype=np.float32)
    c = cv2.resize(c, (w, h), interpolation=cv2.INTER_LINEAR)
    return g, c, r


_缓 = {}
def _grid(h, w):
    if (h, w) not in _缓:
        _缓.clear()
        x = np.arange(w, dtype=np.float32); y = np.arange(h, dtype=np.float32)
        X, Y = np.meshgrid(x, y)
        cx, cy = (w - 1) / 2, (h - 1) / 2
        r2 = ((X - cx) ** 2 + (Y - cy) ** 2) / (cx * cx + cy * cy)
        _缓[(h, w)] = (X, Y, X - cx, Y - cy, r2)
    return _缓[(h, w)]


def curve(x, contrast=1.0, lift=.016):
    """胶片感：以中灰 0.18 为轴的对数 S 曲线，肩部长、脚部软，黑位略抬。返回显示码值 0..1。"""
    st = np.log2(np.maximum(x, 1e-5) * (1 / .18))
    k = .72 * contrast
    y = 1 / (1 + np.exp(-(k * st - .36)))                 # 0.18 -> 约 0.41
    lo = 1 / (1 + np.exp(-(k * -7.0 - .36)))
    y = np.clip((y - lo) / (.985 - lo), 0, None)           # 高光收得到接近纸白
    y = np.where(y > .9, .9 + .1 * (1 - np.exp(-(y - .9) / .1)), y)
    return lift + (1 - lift) * y


def apply(rgb, depth=None, f=0, **kw):
    p = dict(默认); p.update({k: v for k, v in kw.items() if v is not None})
    x = np.asarray(rgb, np.float32)
    if x.ndim == 3 and x.shape[2] > 3: x = x[..., :3]
    h, w = x.shape[:2]
    s = w / 1920.0
    bad = ~np.isfinite(x).all(axis=2)
    x = np.clip(np.nan_to_num(x, nan=0., posinf=60., neginf=0.), 0, 60)
    if bad.any() and bad.mean() < .2:
        x = np.where(bad[..., None], cv2.medianBlur(x, 5), x)
    # 单个萤火虫像素：比 3x3 中值亮十倍以上的压下来
    med = cv2.medianBlur(x, 3)
    x = np.minimum(x, med * 8 + .6)

    X, Y, DX, DY, r2 = _grid(h, w)
    mx, my = X, Y
    if p['warp'] > 1e-3 and depth is not None:
        dx, dy, m = _warp(np.asarray(depth, np.float32).reshape(h, w), f, p)
        mx, my = X + dx, Y + dy
        # 气层里还带一点点糊
        b = cv2.GaussianBlur(x, (0, 0), 1.1 * s + .1)
        a = (m * min(1., float(p['warp'])) * .55)[..., None]
        x = x * (1 - a) + b * a
    ca = .00055 * p['ca']                                    # 边角红蓝各错开约半个像素
    if ca > 0 or mx is not X:
        out = np.empty_like(x)
        for c, k in ((0, ca), (1, 0.), (2, -ca)):
            q = k * r2
            out[..., c] = cv2.remap(x[..., c], (mx + DX * q).astype(np.float32), (my + DY * q).astype(np.float32),
                                    cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        x = np.maximum(out, 0)

    if p['mist'] > 1e-3:
        n = .75 * _flow(h, w, f, 41, 6400, 15000, 0, -p['mist_v'], 6) + .25 * _flow(h, w, f, 42, 3600, 13000, 60, -1.3 * p['mist_v'], 8)
        k = float(p['mist']); a = np.clip(k + .45 * min(k, 1 - k) * n, 0, 1)
        if depth is not None: a = a * (1 - .28 * (1 - _ss(15., 60., np.asarray(depth, np.float32).reshape(h, w))))   # 柱子离得近，云薄一点
        a = np.clip(a, 0, 1).astype(np.float32)[..., None]
        x = x * (1 - a) + np.array(p['mist_col'], np.float32) * (1 + .07 * n[..., None]) * a
    x = x * float(p['exposure'])
    if p['bloom'] > 0:
        z = cv2.resize(np.minimum(x, 14.), (max(8, w // 4), max(8, h // 4)), interpolation=cv2.INTER_AREA)
        L = (z @ LUMA)[..., None]
        z = z * (.12 + .88 * _ss(.45, 2.2, L)).astype(np.float32)   # 主要亮处溢光，暗处只有一点纱
        g = 0
        for sig, wt in ((2.2, .45), (7., .32), (22., .23)):
            q = z if sig < 10 else cv2.resize(z, (z.shape[1] // 4, z.shape[0] // 4), interpolation=cv2.INTER_AREA)
            q = cv2.GaussianBlur(q, (0, 0), max(.3, sig * s * (1 if sig < 10 else .25) * 1.6), borderType=cv2.BORDER_REPLICATE)
            if sig >= 10: q = cv2.resize(q, (z.shape[1], z.shape[0]), interpolation=cv2.INTER_CUBIC)
            g = g + wt * q
        x = x + .10 * float(p['bloom']) * np.maximum(cv2.resize(g, (w, h), interpolation=cv2.INTER_LINEAR), 0)

    wm = float(p['warm'])
    if wm: x = x * np.array([1 + .14 * wm, 1 + .01 * wm, 1 - .17 * wm], np.float32)
    x = x * (1 - .20 * float(p['vignette']) * r2 ** 1.3)[..., None].astype(np.float32)

    # 曲线：分通道走一遍胶片味，再掺回一些保色相的，红凳子不会冲成橘粉
    L = np.maximum(x @ LUMA, 1e-6)
    y = curve(x, p['contrast'], p['lift']).astype(np.float32)
    yl = curve(L, p['contrast'], p['lift']).astype(np.float32)
    keep = (yl / np.power(L, 1 / 2.2))[..., None] * np.power(x, 1 / 2.2)
    y = .72 * y + .28 * np.minimum(keep, 1)      # 两边都连续，天空才不会断出一圈色阶
    Ld = (y @ LUMA)[..., None]
    sat = float(p['sat']) * (1 - .25 * _ss(.80, 1.0, Ld)) * (1 - .30 * (1 - _ss(.0, .12, Ld)))
    y = Ld + (y - Ld) * sat

    g, c, r = _grain(h, w, f)
    lum = np.clip(Ld[..., 0], 0, 1)
    amp = (.0035 + .0125 * np.sqrt(np.maximum(lum * (1 - lum), 0)) * (1.25 - .75 * lum)) * float(p['grain']) * .85
    y = y + (g * amp)[..., None]
    y[..., 0] += c[..., 0] * amp * .28
    y[..., 2] += c[..., 1] * amp * .34

    fd = float(np.clip(p['fade'], 0, 1))
    if fd > 0: y = y * (1 - fd)
    if fd >= 1: return np.zeros((h, w, 3), np.uint8)
    dit = r.random((h, w), dtype=np.float32) + r.random((h, w), dtype=np.float32) - 1.0   # 三角抖动，去色带
    return np.clip(y * 255 + dit[..., None] * .75 + .5, 0, 255).astype(np.uint8)
