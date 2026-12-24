"""合成：把 Blender 出的线性帧加上烟火，显影，加光晕、暗角、颗粒和字，存成 PNG。

    python comp.py              合全片，已经合好的跳过，断了再跑一次就接着合
    python comp.py 312 346      只合 [312, 346) 这些帧
    python comp.py --step 4     小样：每四帧合一帧
    python comp.py --lut        只烘显影查找表，并和 Blender 自己的显影对一遍
    python comp.py --textlayer  只出透明的文字层 mov（跑全片时最后会自动出）

返回 0 表示要的帧全齐了，3 表示有渲染帧还没到。
片子的文件夹用 ROCKET_ROOT 换，单个目录也能换：ROCKET_RENDER、ROCKET_CLEAN、ROCKET_TEXT、ROCKET_OUT。
"""
import os, sys, json, math, time, zlib, struct, subprocess, functools
if os.environ.get('COMP_CHILD'): os.environ['NUMBA_NUM_THREADS'] = '1'
from place import HOME, ROOT, TOOLS, SET
os.environ.setdefault('NUMBA_CACHE_DIR', TOOLS + '/numba_cache')
os.environ.setdefault('NUMBA_NUM_THREADS', str(min(4, os.cpu_count() or 4)))
import numpy as np, cv2
from numba import njit, prange
from PIL import Image, ImageDraw, ImageFont
import timeline as TL

RENDER = os.environ.get('ROCKET_RENDER', ROOT + '/render')
CLEAN = os.environ.get('ROCKET_CLEAN', ROOT + '/frames_clean')
TEXT = os.environ.get('ROCKET_TEXT', ROOT + '/frames_text')
OUT = os.environ.get('ROCKET_OUT', HOME + '/成品')
LUT = TOOLS + '/agx_mhc_97.npy'
FONT_BIG = TOOLS + '/font/nsc-900.ttf'      # 思源黑体，SIL OFL，可以免费商用
FONT_MID = TOOLS + '/font/nsc-900.ttf'
HERE = os.path.dirname(os.path.abspath(__file__))
W, H = TL.W, TL.H
WALL_Y = 200.0                             # 背景墙的位置
T1, T2 = TL.CLICK + 13, TL.CLICK + 20       # 两行字各自出现的帧
OUT0, OUT1 = TL.FULL_SMOKE - 14, TL.FULL_SMOKE - 4
ORANGE = (255, 122, 47)


# ───────────── 读线性帧 ─────────────

def read_exr(path):
    """读 EXR，返回 {通道名: (H,W) float32}。无压缩和 ZIP 自己解，别的压缩交给 ffmpeg。"""
    b = open(path, 'rb').read(); p = 8; hd = {}
    if b[:4] != b'\x76\x2f\x31\x01': raise ValueError('不是 EXR：' + path)
    multi = struct.unpack_from('<I', b, 4)[0] & 0x1000
    while b[p]:
        e = b.index(0, p); k = b[p:e].decode(); p = e + 1; p = b.index(0, p) + 1
        n = struct.unpack_from('<i', b, p)[0]; hd[k] = b[p + 4:p + 4 + n]; p += 4 + n
    p += 1; ch = []; c = hd['channels']; q = 0
    while c[q]:
        e = c.index(0, q); ch.append((c[q:e].decode(), struct.unpack_from('<i', c, e + 1)[0])); q = e + 17
    x0, y0, x1, y1 = struct.unpack('<4i', hd['dataWindow']); w, h = x1 - x0 + 1, y1 - y0 + 1; comp = hd['compression'][0]
    if comp not in (0, 2, 3) or multi: return _exr_ffmpeg(path, [n for n, _ in ch], w, h)
    step = 16 if comp == 3 else 1; nb = (h + step - 1) // step; off = struct.unpack_from('<%dQ' % nb, b, p)
    size = [2 if t == 1 else 4 for _, t in ch]; row = w * sum(size); out = {n: np.empty((h, w), np.float32) for n, _ in ch}
    for o in off:
        y, n = struct.unpack_from('<ii', b, o); y -= y0; m = min(step, h - y); d = b[o + 8:o + 8 + n]
        if comp and n < row * m:
            a = np.frombuffer(zlib.decompress(d), np.uint8).astype(np.int64); a[1:] -= 128
            a = np.cumsum(a).astype(np.uint8); r = np.empty_like(a); k = (len(a) + 1) // 2; r[0::2] = a[:k]; r[1::2] = a[k:]
        else: r = np.frombuffer(d, np.uint8)
        r = r.reshape(m, row); s = 0
        for (nm, t), z in zip(ch, size):
            out[nm][y:y + m] = r[:, s:s + w * z].copy().view({0: '<u4', 1: '<f2', 2: '<f4'}[t]); s += w * z
    return out


def _exr_ffmpeg(path, names, w, h):
    comb = [n for n in names if n.endswith('Combined.R')]
    a = ['-layer', comb[0][:-2]] if comb else []
    r = subprocess.run(['ffmpeg', '-v', 'error', *a, '-i', path, '-f', 'rawvideo', '-pix_fmt', 'gbrpf32le', '-'], check=True, capture_output=True).stdout
    g = np.frombuffer(r, '<f4').reshape(3, h, w); return {'R': g[2], 'G': g[0], 'B': g[1]}


def read_rgb(path):
    d = read_exr(path); ks = list(d)
    def pick(c):
        for k in ks:
            if k == c or k.endswith('Combined.' + c): return d[k]
        for k in ks:
            if k.endswith('.' + c): return d[k]
        for k in ('Y', 'V'):
            if k in d: return d[k]
        raise ValueError('%s 里找不到画面通道：%s' % (path, ks))
    a = np.stack([pick(c) for c in 'RGB'], -1); a = np.nan_to_num(a, nan=0, posinf=1e4, neginf=0)
    return a if a.shape[:2] == (H, W) else cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA if a.shape[1] > W else cv2.INTER_LINEAR)


# ───────────── 显影 ─────────────
N3, TOP = 97, 1024.0
_SC = 1.0 / math.log2(1 + TOP * 512)       # 查表坐标 t = log2(1 + 512 x) 归一


def _agx_scene():
    import bpy
    sc = bpy.context.scene; sc.display_settings.display_device = 'sRGB'
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = 0; sc.view_settings.gamma = 1
    s = sc.render.image_settings; s.file_format = 'PNG'; s.color_mode = 'RGB'; s.color_depth = '16'; s.compression = 0
    return sc


def blender_agx(img):
    """让 Blender 自己显影一张线性图，返回 0..1。"""
    import bpy
    sc = _agx_scene(); h, w = img.shape[:2]; im = bpy.data.images.new('t', w, h, alpha=False, float_buffer=True, is_data=False)
    a = np.ones((h, w, 4), np.float32); a[..., :3] = img[::-1]; im.pixels.foreach_set(a.ravel()); im.update()
    p = '%s/_agx_%d.png' % (ROOT, os.getpid()); im.save_render(p, scene=sc); bpy.data.images.remove(im)
    r = cv2.imread(p, cv2.IMREAD_UNCHANGED)[..., ::-1].astype(np.float32) / 65535; os.remove(p); return r


def bake_lut():
    x = ((2 ** (np.arange(N3) / (N3 - 1) / _SC) - 1) / 512).astype(np.float32)
    g = np.empty((N3 * N3, N3, 3), np.float32)
    g[..., 0] = np.repeat(x, N3)[:, None]; g[..., 1] = np.tile(x, N3)[:, None]; g[..., 2] = x[None]
    l = blender_agx(g).reshape(N3, N3, N3, 3); t = LUT + '.%d.npy' % os.getpid(); np.save(t, l); os.replace(t, LUT); return l


@functools.lru_cache(1)
def lut():
    if os.path.exists(LUT): return np.ascontiguousarray(np.load(LUT))
    # bpy 单独开进程，免得和多进程缠在一起
    subprocess.run([sys.executable, os.path.abspath(__file__), '--lut'], check=True); return np.ascontiguousarray(np.load(LUT))


@njit(parallel=True, fastmath=True, cache=True)
def _apply(img, L, sc, out):
    n = L.shape[0] - 1; h, w, _ = img.shape
    for y in prange(h):
        for x in range(w):
            r = min(max(math.log2(1 + 512 * max(img[y, x, 0], 0.)) * sc, 0.), 1.) * n
            g = min(max(math.log2(1 + 512 * max(img[y, x, 1], 0.)) * sc, 0.), 1.) * n
            b = min(max(math.log2(1 + 512 * max(img[y, x, 2], 0.)) * sc, 0.), 1.) * n
            i = min(int(r), n - 1); j = min(int(g), n - 1); k = min(int(b), n - 1); r -= i; g -= j; b -= k
            for c in range(3):       # 四面体插值，灰阶不偏色
                a0 = L[i, j, k, c]; a7 = L[i + 1, j + 1, k + 1, c]
                if r > g:
                    if g > b: v = a0 * (1 - r) + L[i + 1, j, k, c] * (r - g) + L[i + 1, j + 1, k, c] * (g - b) + a7 * b
                    elif r > b: v = a0 * (1 - r) + L[i + 1, j, k, c] * (r - b) + L[i + 1, j, k + 1, c] * (b - g) + a7 * g
                    else: v = a0 * (1 - b) + L[i, j, k + 1, c] * (b - r) + L[i + 1, j, k + 1, c] * (r - g) + a7 * g
                else:
                    if b > g: v = a0 * (1 - b) + L[i, j, k + 1, c] * (b - g) + L[i, j + 1, k + 1, c] * (g - r) + a7 * r
                    elif b > r: v = a0 * (1 - g) + L[i, j + 1, k, c] * (g - b) + L[i, j + 1, k + 1, c] * (b - r) + a7 * r
                    else: v = a0 * (1 - g) + L[i, j + 1, k, c] * (g - r) + L[i + 1, j + 1, k, c] * (r - b) + a7 * b
                out[y, x, c] = v


def develop(img):
    o = np.empty(img.shape, np.float32); _apply(np.ascontiguousarray(img, np.float32), lut(), _SC, o); return o


# ───────────── 镜头和颗粒 ─────────────

def glare(img):
    """高光往四周柔柔地散开一点。"""
    s = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA); m = s.max(-1, keepdims=True)
    s = s * np.clip((m - .9) / np.maximum(m, 1e-6), 0, 1); s = np.minimum(s, 12)
    g = .5 * cv2.GaussianBlur(s, (0, 0), 3) + .3 * cv2.GaussianBlur(s, (0, 0), 10) + .2 * cv2.GaussianBlur(s, (0, 0), 32)
    return img + .07 * cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC).clip(0)


@functools.lru_cache(1)
def vignette():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); r2 = ((x - W / 2 + .5) ** 2 + (y - H / 2 + .5) ** 2) / (W * W / 4 + H * H / 4)
    return (1 - .24 * r2 ** 1.3)[..., None].astype(np.float32)


def grain(frame):
    """每帧固定的细颗粒。悬停循环首尾用同一张，接得上。"""
    k = (frame - TL.HOVER) % TL.LOOP if TL.HOVER <= frame <= TL.HOVER + TL.LOOP else 1000 + frame
    r = np.random.Generator(np.random.PCG64(90210 + k))
    a = r.standard_normal((H, W), np.float32); a = .65 * a + .75 * cv2.GaussianBlur(a, (0, 0), .8)
    d = r.random((H, W, 3), np.float32) - r.random((H, W, 3), np.float32)      # 三角抖动，防色带
    return a[..., None], d


# ───────────── 字 ─────────────

@functools.lru_cache(1)
def count():
    """零件数现数；造型文件没动过就用上次数的。"""
    src = [os.path.join(HERE, f) for f in ('parts.py', 'geo.py', 'layout.py')]; key = [os.path.getmtime(f) for f in src if os.path.exists(f)]
    c = ROOT + '/part_count.json'
    try:
        j = json.load(open(c))
        if j['key'] == key: return j['n']
    except Exception: pass
    r = subprocess.run([sys.executable, '-c', 'import parts; print("N=%d" % len(parts.build_parts()))'], cwd=HERE, check=True, capture_output=True, text=True).stdout
    n = int(r.rsplit('N=', 1)[1].split()[0]); t = c + '.%d' % os.getpid(); json.dump({'key': key, 'n': n}, open(t, 'w')); os.replace(t, c); return n


def _draw(runs):
    """runs: [(字, 字体, 字号, x, 基线 y, 颜色)] → 预乘 RGBA"""
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = None
    for s, f, z, px, y, col in runs:
        ft = ImageFont.truetype(f, z); x = px if px is not None else x
        d.text((x, y), s, font=ft, fill=col + (255,), anchor='ls'); x += d.textlength(s, font=ft) + z * .16
    a = np.asarray(im, np.float32) / 255; a[..., :3] *= a[..., 3:]; return a, x


def _narrow(s, z, x, y, col=(255, 255, 255)):
    """逗号后面收半个字，读起来不断开。"""
    if s.count('，') != 1: return [(s, FONT_MID, z, x, y, col)]
    a, b = s.split('，'); ft = ImageFont.truetype(FONT_MID, z); w = ft.getlength(a)
    return [(a + '，', FONT_MID, z, x, y, col), (b, FONT_MID, z, x + w + z * .68, y, col)]


def _fit(s, z, w):
    """字多了自动缩小，不压到火箭，不出画面。"""
    return z if not s else min(z, int(z * w / max(ImageFont.truetype(FONT_BIG, z).getlength(s), 1)))


@functools.lru_cache(1)
def blocks():
    n = str(count()); wh = (255, 255, 255); y1, y2 = 520, 620; res = []; T = lambda k: str(SET.get(k) or '')
    z1 = _fit(T('左边第一行'), 70, 800 - 72 - ImageFont.truetype(FONT_BIG, 150).getlength(n) - 24); z2 = _fit(T('左边第二行'), 66, 724); zr = min(_fit(T('右边第一行'), 76, 600), _fit(T('右边第二行'), 76, 600))
    for runs in ([(n, FONT_BIG, 150, 72, y1, ORANGE), (T('左边第一行'), FONT_BIG, z1, None, y1, wh)] + _narrow(T('左边第二行'), z2, 76, y2),
                 [(T('右边第一行'), FONT_BIG, zr, 1272, y1, wh), (T('右边第二行'), FONT_BIG, zr, 1272, y2, wh)]):
        a, _ = _draw(runs); m = a[..., 3]
        s = np.clip(1.5 * cv2.GaussianBlur(m, (0, 0), 7), 0, 1) * .55; s = 1 - (1 - s) * (1 - np.clip(1.7 * cv2.GaussianBlur(m, (0, 0), 38), 0, 1) * .62)
        res.append((a, s.astype(np.float32)))
    return res


@functools.lru_cache(1)
def _wipe():
    r = np.random.default_rng(7); n = sum(w * cv2.resize(r.random((a * 9 // 16 + 1, a), np.float32), (W, H), interpolation=cv2.INTER_CUBIC) for a, w in ((8, .5), (18, .3), (40, .2)))
    n = (n - n.min()) / (n.max() - n.min()); return (.6 * n + .4 * (1 - np.linspace(0, 1, H, dtype=np.float32)[:, None])).astype(np.float32)


def text_layer(frame):
    """这一帧的字，预乘 RGBA；没有字返回 None。"""
    if not T1 <= frame < OUT1: return None
    out = np.zeros((H, W, 4), np.float32); ig = np.clip((frame - TL.IGNITE) / 14, 0, 1)
    for t0, (a, s) in zip((T1, T2), blocks()):
        u = np.clip((frame - t0 + 1) / 8, 0, 1)
        if u <= 0: continue
        e = 1 - (1 - u) ** 3; dy = 22 * (1 - e)
        sh = s * (.62 + .38 * ig); l = a.copy(); l[..., 3] = a[..., 3] + (1 - a[..., 3]) * sh
        if dy > .01: l = cv2.warpAffine(l, np.float32([[1, 0, 0], [0, 1, dy]]), (W, H), flags=cv2.INTER_LINEAR)
        out += l * e                          # 左右两块不重叠，直接相加
    if frame >= OUT0:                         # 烟从下往上一团团吞掉
        k = (frame - OUT0 + 1) / (OUT1 - OUT0); th = k * 1.35; w = np.clip((_wipe() - (th - .35)) / .35, 0, 1); out *= (w * w * (3 - 2 * w))[..., None]
    return np.clip(out, 0, 1)


# ───────────── 一帧 ─────────────

def sources(f):
    """这一帧用哪张渲染帧。"""
    s = 0 if f < TL.EXPLODE else min(f, TL.FULL_SMOKE - 1); p = '%s/%04d' % (RENDER, s)
    return p, [p + '.exr'] + ([p + '_m.exr', p + '.json'] if f >= TL.IGNITE else [])


def plane_depth(cam, lens):
    """桌面 z=0 和背景墙沿镜头轴的深度，解析算。"""
    fx = lens / 36 * W; x = (np.arange(W) + .5 - W / 2) / fx; y = -(np.arange(H) + .5 - H / 2) / fx
    d = x[None, :, None] * cam[:3, 0] + y[:, None, None] * cam[:3, 1] - cam[:3, 2]; o = cam[:3, 3]      # 沿轴每走 1，世界里走 d
    with np.errstate(divide='ignore', invalid='ignore'):
        a = np.where(d[..., 2] < -1e-7, -o[2] / d[..., 2], 1e6); b = np.where(d[..., 1] > 1e-7, (WALL_Y - o[1]) / d[..., 1], 1e6)
    return np.clip(np.minimum(np.where(a > 0, a, 1e6), np.where(b > 0, b, 1e6)), 0, 1e6).astype(np.float32)


def add_smoke(img, f, p):
    import smoke
    j = json.load(open(p + '.json')); cam = np.array(j['cam'], float); lens = float(j['lens'])
    m = read_rgb(p + '_m.exr'); cov = np.clip(m[..., 0], 0, 1); bg = plane_depth(cam, lens)
    fd = np.where(cov > .02, m[..., 1] / np.maximum(m[..., 0], 1e-4) * 250., float(j['axis_depth'])).astype(np.float32)      # 零件真实的远近，喷管才挡得住管子里的火
    L = smoke.render_layer(f, cam, lens, bg, (W, H), fg=(fd, cov))
    img = img * smoke.scene_shadow(f, cam, lens, np.where(cov > .5, fd, bg), (W, H))[..., None]
    a = L[..., 3]; st = dict(烟最少=float(a.min()), 烟平均=float(a.mean()), 九成九以上=float((a > .99).mean()))
    return L[..., :3] + (1 - L[..., 3:]) * img, st


def haze(img, f):
    """烟盖满以后越来越厚：暗洞填上，停在一片柔和的亮烟里，不留黑洞。"""
    k = np.clip((f - (TL.FULL_SMOKE - 5)) / (TL.END - 1 - TL.FULL_SMOKE + 5), 0, 1); k = k * k * (3 - 2 * k)
    if k <= 0: return img
    lo = cv2.resize(cv2.GaussianBlur(cv2.resize(img.astype(np.float32), (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 7), (W, H), interpolation=cv2.INTER_CUBIC)
    white = np.array([.86, .835, .81], np.float32); soft = white + (lo - lo.mean((0, 1))) * .16 + (img - lo) * .30
    return img + (np.clip(soft, 0, 1) - img) * .92 * k


def _save(path, a):
    t = '%s.%d.tmp.png' % (path[:-4], os.getpid()); cv2.imwrite(t, a[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 1]); os.replace(t, path)


def done(f):
    a, b = '%s/%04d.png' % (CLEAN, f), '%s/%04d.png' % (TEXT, f); _, src = sources(f)
    if T1 <= f < OUT1: src = src + [os.path.join(HERE, 'parts.py')]      # 零件数变了，带字的帧要重合
    if not (os.path.exists(a) and os.path.exists(b)): return False
    return all(os.path.exists(s) for s in src) and min(os.path.getmtime(a), os.path.getmtime(b)) >= max(os.path.getmtime(s) for s in src)


def comp_frame(f):
    """合一帧，写 不带字 和 带字 两张 PNG。"""
    p, _ = sources(f); img = read_rgb(p + '.exr'); st = None
    if f >= TL.IGNITE: img, st = add_smoke(img, f, p)
    img = haze(develop(glare(img) * vignette()), f); g, d = grain(f); os.makedirs(CLEAN, exist_ok=True); os.makedirs(TEXT, exist_ok=True)
    lum = img.mean(-1, keepdims=True); img = img * 255 + g * (1.0 + 1.5 * 4 * lum * (1 - lum)) + d
    q = lambda a: np.clip(np.rint(a), 0, 255).astype(np.uint8)
    a, b = '%s/%04d.png' % (CLEAN, f), '%s/%04d.png' % (TEXT, f); c = q(img); _save(a, c); t = text_layer(f)
    if t is None:
        tmp = b[:-4] + '.%d.tmp.png' % os.getpid(); os.link(a, tmp); os.replace(tmp, b)
        if os.path.exists(tmp): os.remove(tmp)
    else: _save(b, q(t[..., :3] * 255 + (1 - t[..., 3:]) * img))
    if st:
        s = '%s/%04d.json' % (CLEAN, f); json.dump(st, open(s + '.tmp', 'w'), ensure_ascii=False); os.replace(s + '.tmp', s)


def text_mov(path=None):
    """透明底的文字层，和全片一样长。ProRes 4444，不预乘。"""
    path = path or OUT + '/文字层.mov'; os.makedirs(OUT, exist_ok=True); t = path[:-4] + '.tmp.mov'
    pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba64le', '-s', '%dx%d' % (W, H), '-r', str(TL.FPS), '-i', '-',
                           '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'prores_ks', '-profile:v', '4444', '-pix_fmt', 'yuva444p10le', '-alpha_bits', '16', '-vendor', 'apl0',
                           '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', t], stdin=subprocess.PIPE)
    blank = np.zeros((H, W, 4), np.uint16).tobytes()
    for f in range(TL.END):
        a = text_layer(f)
        if a is not None:
            a = a.copy(); a[..., :3] /= np.maximum(a[..., 3:], 1e-4); a = (np.clip(a, 0, 1) * 65535 + .5).astype('<u2').tobytes()
        pr.stdin.write(a or blank)
    pr.stdin.close()
    if pr.wait(): raise RuntimeError('文字层没编出来')
    os.replace(t, path); print('文字层', path, flush=True)


def main():
    a = sys.argv[1:]
    if a[:1] == ['--lut']:
        bake_lut(); r = np.random.default_rng(1); x = (2 ** r.uniform(-9, 5, (200, 200, 1)) * r.uniform(.15, 1, (200, 200, 3))).astype(np.float32)
        e = np.abs(develop(x) - blender_agx(x)) * 255; print('显影表误差（255 级）：平均 %.3f，99%% %.3f，最大 %.2f' % (e.mean(), np.quantile(e, .99), e.max())); return 0
    if a[:1] == ['--textlayer']: text_mov(); return 0
    if a[:1] == ['--worker']:
        cv2.setNumThreads(1)
        for f in map(int, a[1].split(',')): comp_frame(f)
        return 0
    step = int(a[1]) if a[:1] == ['--step'] else 1; full = not a; lo, hi = (0, TL.END) if full or step > 1 else (int(a[0]), int(a[1])); t0 = time.time(); lut(); blocks()
    todo = [f for f in range(lo, hi, step) if not done(f)]; miss = [f for f in todo if not all(os.path.exists(s) for s in sources(f)[1])]
    todo = [f for f in todo if f not in set(miss)]; dry = [f for f in todo if f < TL.IGNITE]; wet = [f for f in todo if f >= TL.IGNITE]
    print('要合 %d 帧（没烟 %d，有烟 %d），等渲染的 %d 帧' % (len(todo), len(dry), len(wet), len(miss)), flush=True); bad = 0
    if dry:
        n = min(4, len(dry)); env = dict(os.environ, COMP_CHILD='1', NUMBA_NUM_THREADS='1')
        ps = [subprocess.Popen([sys.executable, os.path.abspath(__file__), '--worker', ','.join(map(str, dry[i::n]))], env=env) for i in range(n)]
        bad = sum(p.wait() != 0 for p in ps); print('没烟的合完，%.0f 秒%s' % (time.time() - t0, '，有 %d 个进程出错' % bad if bad else ''), flush=True)
    if wet:
        import smoke, smoke_sim
        if any(not os.path.exists(smoke_sim.frame_path(min(f, smoke_sim.F1 - 1))) for f in wet): print('烟场没算全，先接着算', flush=True); smoke.simulate(1e9)
    for f in wet:
        t = time.time(); comp_frame(f); print('帧 %d  %.1f 秒' % (f, time.time() - t), flush=True)
    if bad: return 1
    if full and not miss: text_mov()
    if miss: print('还没渲好的帧：', miss[:20], '…' if len(miss) > 20 else ''); return 3
    print('合成完，共 %.0f 秒' % (time.time() - t0)); return 0


if __name__ == '__main__': sys.exit(main())
