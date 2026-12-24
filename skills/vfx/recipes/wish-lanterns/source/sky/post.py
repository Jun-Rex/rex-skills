"""「满天的灯」底片 → 成片画面：雾里远灯变淡变红、泛光、飘雪、调色、颗粒、总数、「测试版」。
python post.py --留言 上画面.json --夹 正式 [--帧 0,60]"""
import argparse, os, sys, time, json
import numpy as np, cv2, OpenEXR
from numba import njit
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont
这 = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [这, os.path.join(os.path.dirname(这), 'common')]
import paths, play as X
雾色 = np.array([.0050, .0082, .0142], np.float32)
def 读(p):
    with OpenEXR.File(p) as f: r = {q.name().split('.', 1)[-1]: list(q.channels.values())[0].pixels for q in f.parts}
    return r['Combined'][..., :3].astype(np.float32), r['Depth'].astype(np.float32)
@njit(cache=True)
def 点雪(img, dep, u0, v0, u1, v1, ds, rs, cs):
    h, w = dep.shape
    for i in range(len(u0)):
        d = ds[i]; r = rs[i]; 步 = int(min(max(np.hypot(u1[i] - u0[i], v1[i] - v0[i]) / max(r * .3, .5), 1), 40)); n = int(np.ceil(r + 1))
        for k in range(步):
            t = (k + .5) / 步; x = u0[i] + (u1[i] - u0[i]) * t; y = v0[i] + (v1[i] - v0[i]) * t; a0 = int(np.floor(x)); b0 = int(np.floor(y))
            for b in range(max(b0 - n, 0), min(b0 + n + 2, h)):
                for a in range(max(a0 - n, 0), min(a0 + n + 2, w)):
                    if dep[b, a] < d: continue
                    m = min(max(r + .5 - np.hypot(a - x, b - y), 0.), 1.)
                    if m > 0:
                        for c in range(3): img[b, a, c] += m * cs[i, c] / 步
def 雪(img, dep, f, 戏, 灯位, 灯亮):
    h, w = dep.shape; s = w / 1920; r = np.random.default_rng(77); cam = 戏.机(f); 淡 = float(np.interp(f, [548, 580, X.幕[4] - 1, X.幕[4]], [1, 0, 0, 1]))
    if 淡 <= 0: return
    前 = 戏.机(max(f - .25, 0)) if f - .25 >= X.幕[4] or f < X.幕[4] else cam
    fp = cam['焦'] / 36 * w; k = 戏.比 ** .5
    for L, n, 半 in ((8. * k, 900, .0036), (30. * k, 5000, .0065), (95. * k, 9000, .014)):
        p = r.random((n, 3)) * L; v = np.stack([.35 + .25 * r.normal(size=n), .1 + .2 * r.normal(size=n), -(.85 + .25 * r.random(n))], 1); 摆 = r.random((n, 3)); 亮 = .4 + .9 * r.random(n) ** 2
        位 = lambda g: p + v * g / 24 + .12 * np.sin(g / 24 * (1 + 摆) + 6.28 * 摆)
        心 = cam['位'] - cam['R'][:, 2] * L * .42; x = 位(f); 移 = np.floor((x - 心) / L + .5) * L; x = x - 移; x0 = 位(f - .25) - 移; 边 = np.clip((.5 - np.abs((x - 心) / L).max(1)) * 8, 0, 1)
        def 投(c, x): q = (x - c['位']) @ c['R']; z = np.maximum(-q[:, 2], .05); return w / 2 + fp * q[:, 0] / z, h / 2 - fp * q[:, 1] / z, -q[:, 2]
        u1, v1, z = 投(cam, x); u0, v0, _ = 投(前, x0); r0 = fp * 半 * (.6 + .8 * 摆[:, 2]) / np.maximum(z, .05); 糊径 = fp * .0024 / np.maximum(z, .3); rs = np.maximum(np.hypot(r0, 糊径), .62 * s + .12)
        色 = np.array([.034, .048, .070])[None] * np.ones((n, 1)); 好 = (z > 1.2) & (u1 > -20) & (u1 < w + 20) & (v1 > -20) & (v1 < h + 20) & (边 > 0); 号 = np.where(好)[0]
        if len(灯位) and len(号):
            d2 = ((x[号, None] - 灯位[None]) ** 2).sum(2) + .3; 色[号] += (灯亮[None] / d2).sum(1)[:, None] * np.array([1, .47, .16]) * 1.6
        色 = np.minimum(色, 1.6) * (np.minimum((r0 / rs) ** 2, 1) * 边 * 亮 * 淡)[:, None]
        点雪(img, dep, u0[号], v0[号], u1[号], v1[号], z[号], np.minimum(rs[号], 16 * s), 色[号])
def 糊(x, σ):
    k = max(int(σ / 3), 1); h, w = x.shape[:2]
    if k == 1: return cv2.GaussianBlur(x, (0, 0), σ)
    y = cv2.resize(x, (max(w // k, 2), max(h // k, 2)), interpolation=cv2.INTER_AREA); y = cv2.GaussianBlur(y, (0, 0), σ * y.shape[1] / w); return cv2.resize(y, (w, h), interpolation=cv2.INTER_CUBIC)
def 印(y, 文, 名, 号, x, yy, 亮, 色=(1., .93, .80), 靠='mm', 晕=1.):
    h, w = y.shape[:2]; s = w / 1920; m = Image.new('L', (w, h)); ImageDraw.Draw(m).text((x * w, yy * h), 文, font=ImageFont.truetype(f'{paths.字体夹}/{名}.ttf', int(号 * s)), fill=255, anchor=靠); a = np.asarray(m, np.float32) / 255 * 亮
    y = y * (1 - 糊(a, 20 * s)[..., None] * .55 * 晕) + (糊(a, 9 * s) * .20 + 糊(a, 34 * s) * .30)[..., None] * np.array([1., .56, .25], np.float32) * 晕
    return y * (1 - a[..., None]) + a[..., None] * np.array(色, np.float32)
def 一帧(f, 底, 出, 戏):
    路 = f'{出}/{f:04d}.png'
    底片 = f'{底}/{f:04d}.exr'
    if os.path.exists(路) and os.path.getmtime(路) > max(os.path.getmtime(底片), os.path.getmtime(__file__)): return f      # 底片重渲过、这份脚本改过，旧图就不算数
    x, dep = 读(f'{底}/{f:04d}.exr'); h, w = dep.shape; s = w / 1920; p, _, 大, 亮 = 戏.灯(f)
    # 雾：越远越淡，蓝光先被吃掉，所以远处的灯发红
    里 = float(np.exp(np.interp(f, [0, 540, 566, 620, X.幕[4] - 1, X.幕[4]], np.log([420, 420, 420, 6500, 6500, 420])))); 天 = dep > 1e5 if dep.dtype != np.float16 else dep > 6e4
    d = np.where(dep > 6e4, 0, dep); 透 = np.exp(-d[..., None] / 里 * np.array([.62, .95, 1.25], np.float32)); x = np.where((dep > 6e4)[..., None], x, x * 透 + 雾色 * (1 - 透) * .8)
    m = 戏.机(f); 近 = np.argsort(((p - m['位']) ** 2).sum(1))[:60]; 雪(x, dep, f, 戏, p[近], 亮[近] * 戏.比 ** 2 * .5)
    # 灯河上浮着的暖雾：每盏灯都把身边的雾照亮，叠成一条光带，越往天边越亮
    if X.幕[3] + 20 < f < X.幕[4]:
        成 = 戏.成河(f); 起 = float(np.interp(f, [X.幕[3] + 20, X.幕[3] + 60], [0, 1])); q = (p[1:] + [0, 0, 1] * 大[1:, None] * .5 - m['位']) @ m['R']; z = -q[:, 2]; fp = m['焦'] / 36 * w; u = w / 2 + fp * q[:, 0] / np.maximum(z, 1); v = h / 2 - fp * q[:, 1] / np.maximum(z, 1); 好 = (z > 20) & (u > 0) & (u < w - 1) & (v > 0) & (v < h - 1)
        带 = np.zeros((h // 2, w // 2), np.float32); np.add.at(带, ((v[好] / 2).astype(int), (u[好] / 2).astype(int)), (.5 + 2.4 * 戏.序[1:][好] ** 2.5).astype(np.float32)); 带 *= (1000 / 戏.N) ** .85
        雾带 = sum(g * 糊(带, σ * s / 2) * (σ * s / 2) ** 1.25 for σ, g in ((10, 1.), (26, .55), (80, .16))); 雾带 = cv2.resize(雾带, (w, h), interpolation=cv2.INTER_CUBIC); x = x + (雾带 * 4 * s ** .75 * 起 * (.012 + .058 * 成))[..., None] * np.array([1., .43, .13], np.float32)
    # 泛光：近的一圈是镜头，散得远的那几圈是灯把雾照亮了
    光 = np.minimum(x, 5.); 雾光 = np.interp(f, [0, 200, 560, 620, X.幕[4] - 1, X.幕[4]], [1.3, 1., 1., 1.3, 1.3, 1.])
    x = x * .90 + .060 * 糊(光, 5 * s) + 雾光 * (.040 * 糊(光, 18 * s) + .026 * 糊(光, 60 * s) + .016 * 糊(光, 190 * s)) + np.array([.030, .006, .001], np.float32) * 糊(np.maximum(光 - .5, 0), 11 * s)
    yy, xx = np.mgrid[0:h, 0:w]; r = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2) * .75); x = x * (1 - .30 * np.clip(r - .25, 0, 1) ** 1.6)[..., None].astype(np.float32)
    x = np.maximum(x, 0) @ np.array([[.92, .07, .01], [.03, .94, .03], [.01, .06, .93]], np.float32).T
    x = np.clip(x * (1 + x / 9) / (1 + x) * 1.18, 0, 1); y = np.where(x <= .0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - .055); y = np.clip(y, 0, 1); y = y * (1 - .22 * np.exp(-y / .10)); y = y + .14 * (y * y * (3 - 2 * y) - y)
    l = y.mean(2, keepdims=True); g = cv2.GaussianBlur(np.random.default_rng(9000 + f).normal(size=(h, w)).astype(np.float32), (0, 0), max(.6 * s, .35)) * 1.6; y = y + g[..., None] * (.0045 + .007 * np.sqrt(np.clip(l, 0, 1)) * (1 - l))
    y = y * 戏.幕黑(f); a = 戏.数显(f)
    if a > 0: y = 印(印(y, f'{戏.N:,}', 'LongCang', 230, .235, .86, a, 靠='rm'), '盏', 'LongCang', 175, .250, .868, a, 靠='lm')
    if 戏.测试: y = 印(y, '测试版', 'WenKai', 40, .975, .055, .80, (.88, .88, .90), 'rm', .9)
    ok = cv2.imwrite(f'{出}/tmp{f:04d}.png', (np.clip(y, 0, 1)[..., ::-1] * 255 + np.random.default_rng(f).random((h, w, 1))).clip(0, 255).astype(np.uint8)); os.replace(f'{出}/tmp{f:04d}.png', 路); return f
_戏 = None
def _起(路):
    global _戏; cv2.setNumThreads(1); _戏 = X.戏(路)
def _干(a): return 一帧(*a, _戏)
if __name__ == '__main__':
    q = argparse.ArgumentParser(); q.add_argument('--留言', default=paths.名单); q.add_argument('--夹', default='正式'); q.add_argument('--帧'); q.add_argument('--进程', type=int, default=4); a = q.parse_args()
    底 = f'{paths.工作}/满天的灯/{a.夹}'; 出 = 底 + '-画面'; os.makedirs(出, exist_ok=True); 帧 = [int(x) for x in a.帧.split(',')] if a.帧 else list(range(X.总)); 缺 = [f for f in 帧 if not os.path.exists(f'{底}/{f:04d}.exr')]
    if 缺: raise SystemExit(f'还缺 {len(缺)} 帧底片，先把 shoot.py 跑完：{缺[:8]}')
    with Pool(min(a.进程, len(帧)), _起, (a.留言,)) as P:
        for n, f in enumerate(P.imap_unordered(_干, [(f, 底, 出) for f in 帧])):
            if n % 60 == 0 or n == len(帧) - 1: print('后期', n + 1, '/', len(帧), flush=True)
