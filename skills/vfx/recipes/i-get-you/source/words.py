"""月亮点头时飞过的那句话，默认是「懂你意思」。单独一层，带透明通道。

draw(f) -> (1080, 1920, 4) uint8，直通 alpha 的 RGBA。没有字的帧全透明。
命令行：
  python words.py 查                         这句话字体里有没有、放不放得下
  python words.py 拼图 输出.png 帧号 帧号 ...   叠在自己画的假夜空上，几帧拼一张，不用渲画面就能看字

样子：字是从月亮上抠下来的石头，边捏得圆圆的，上面有坑，和片子里的月亮、云一个手感，光也从月亮那边来。
节奏：第一条在月亮低到底时停在正中，像一句结论；中间越来越密；最后一条横贯全屏，停住，切。
做法：每一条都是真的立体字，有厚度、有倒角，放在同一个三维空间里，
逐像素沿视线走到字面或字的侧面，再按飞的速度做拖影，按远近做虚焦，最后沿着绕月亮的弧线弯一下。
每一帧只看帧号，随机数固定。
"""
import math, os, sys
from functools import lru_cache

工作夹 = os.environ.get("NOD_WORK") or os.path.expanduser("~/懂你意思/工作")
os.environ.setdefault("NUMBA_CACHE_DIR", 工作夹 + "/cache/numba")
os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
import cv2
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline as T

cv2.setNumThreads(1)
W, H = T.W, T.H
字体夹 = os.environ.get("NOD_FONTS") or 工作夹 + "/fonts"
字体 = ["SmileySans-Oblique.ttf", "MaShanZheng-Regular.ttf"]
句子 = os.environ.get("NOD_TEXT") or "懂你意思"

起, 止 = T.动作["字飞过"]
触底 = T.触底帧("月亮")
焦 = 1650.0            # 镜头焦距，像素
月心 = (960.0, 440.0)  # 弧线绕着它弯
边 = 0.32              # 贴图四周留白，单位是字高
厚 = 0.27              # 字的厚度，单位是字高
原宽 = 3.207         # 「懂你意思」多宽，单位是字高

def 缺字(k):
    """这一款字体里没有哪几个字。"""
    from PIL import ImageFont
    ft = ImageFont.truetype(os.path.join(字体夹, 字体[k]), 100); 样 = lambda c: (ft.getmask(c).size, bytes(ft.getmask(c))); 无 = 样("\U0010ffff")
    return [c for c in dict.fromkeys(句子) if not c.isspace() and 样(c) == 无]


def 字宽():
    """整句话有多宽，单位是字高。"""
    te = 贴图(0)[0]; return te[0].shape[1] / te[1] - 2 * 边


# ---------------------------------------------------------------- 字形贴图
@lru_cache(None)
def 贴图(k):
    """返回几档大小的贴图。每个点存：到笔画边的距离（里面是负的）和朝外的方向。单位是字高。"""
    from PIL import Image, ImageDraw, ImageFont
    from scipy.ndimage import distance_transform_edt as edt
    em, ss = 288, 2
    ft = ImageFont.truetype(os.path.join(字体夹, 字体[k]), em * ss)
    x0, y0, x1, y1 = ft.getbbox(句子)
    pad = int(边 * em * ss)
    w = (x1 - x0 + 2 * pad) // 8 * 8 + 8
    h = (y1 - y0 + 2 * pad) // 8 * 8 + 8
    im = Image.new("L", (w, h), 0)
    ImageDraw.Draw(im).text(((w - x1 - x0) / 2, (h - y1 - y0) / 2), 句子, font=ft, fill=255)
    m = np.asarray(im) > 127
    d = np.where(m, .5 - edt(m), edt(~m) - .5).astype(np.float32)
    ds = cv2.GaussianBlur(d, (0, 0), 6.5)          # 朝向用抹得更匀的那份算，倒角的光才不会一格一格的
    d = cv2.GaussianBlur(d, (0, 0), 2.0) / (em * ss) - (.0095, .004)[k]      # 笔画稍微加粗
    out = []
    cur = cv2.resize(d, (w // ss, h // ss), interpolation=cv2.INTER_AREA)
    sm = cv2.resize(ds, (w // ss, h // ss), interpolation=cv2.INTER_AREA)
    for lv in range(4):
        e = em / 2 ** lv
        gy, gx = np.gradient(sm)
        n = np.sqrt(gx * gx + gy * gy) + 1e-6
        out.append((np.dstack([cur, gx / n, gy / n]).astype(np.float32), float(e)))
        cur, sm = [cv2.resize(m, (m.shape[1] // 2, m.shape[0] // 2), interpolation=cv2.INTER_AREA) for m in (cur, sm)]
    return out

石宽 = 2.5               # 石纹一块多宽，单位是字高，四边接得上


@lru_cache(None)
def 石纹():
    """月亮上抠下来的石头：大小不一的坑，坑沿微微隆起，再加一层细砂。每个点存：往右、往下的坡度，深浅。几档大小和字的贴图对应。"""
    n = 720; r = np.random.default_rng(1969)
    h = np.zeros((n, n), np.float32); alb = np.zeros((n, n), np.float32)
    def 砂(格):
        q = r.standard_normal((格, 格)).astype(np.float32); q = np.tile(q, (3, 3))
        q = cv2.resize(q, (3 * n, 3 * n), interpolation=cv2.INTER_CUBIC); return q[n:2 * n, n:2 * n]
    h += 砂(18) * .0030 + 砂(60) * .0010 + 砂(200) * .00035
    alb += 砂(9) * .035 + 砂(40) * .02
    for a in np.sort(np.minimum(.011 * (r.random(230) + .004) ** -.50, .085))[::-1]:
        x, y = r.random(2) * n; k = int(a * n / 石宽 * 1.9) + 2; ix, iy = int(x), int(y)
        j, i = np.mgrid[-k:k + 1, -k:k + 1]; t = np.hypot(i - (x - ix), j - (y - iy)) / (a * n / 石宽)
        J, I = (iy + j) % n, (ix + i) % n; 深 = .17 * a
        h[J, I] = h[J, I] * np.where(t < 1, .3, 1) + np.where(t < 1, -(1 - t ** 2.4) * 深, 0) + np.exp(-((t - 1.04) / .20) ** 2) * 深 * .5
        alb[J, I] += .05 * np.exp(-((t - 1.05) / .3) ** 2) - .07 * (t < .85)
    H3 = np.pad(h, 1, mode="wrap"); 格 = 2 * 石宽 / n
    nx = (H3[1:-1, 2:] - H3[1:-1, :-2]) / 格; ny = (H3[2:, 1:-1] - H3[:-2, 1:-1]) / 格
    m = np.dstack([nx, ny, alb]).astype(np.float32); out = []
    for _ in range(4):
        out.append(m); m = cv2.resize(m, (m.shape[1] // 2, m.shape[0] // 2), interpolation=cv2.INTER_AREA)
    return out

# ---------------------------------------------------------------- 逐像素画一条
@njit(cache=True, fastmath=True, inline="always")
def _夹(x):
    return 0. if x < 0. else (1. if x > 1. else x)


@njit(cache=True, fastmath=True)
def _画一条(buf, tex, te, x0, y0, step, P, R, F, thick, bevel, soft, pal, tone, glow_r, glow_a, sh_r, sh_a, 石, su, sv, iend, 露, g, 纹):
    """buf 是 (h, w, 5)：颜色三、不透明度、字的覆盖。字的左上角在贴图里是 (0,0)。
    P 是贴图左上角在镜头空间的位置，R 的三列是字的右、下、里三个方向。"""
    h, w, _ = buf.shape
    th, tw, _ = tex.shape
    hot0, hot1, hot2 = pal[0, 0], pal[0, 1], pal[0, 2]
    mid0, mid1, mid2 = pal[1, 0], pal[1, 1], pal[1, 2]
    end0, end1, end2 = pal[2, 0], pal[2, 1], pal[2, 2]
    sid0, sid1, sid2 = pal[3, 0], pal[3, 1], pal[3, 2]
    ou = -(R[0, 0] * P[0] + R[1, 0] * P[1] + R[2, 0] * P[2])
    ov = -(R[0, 1] * P[0] + R[1, 1] * P[1] + R[2, 1] * P[2])
    ow = -(R[0, 2] * P[0] + R[1, 2] * P[1] + R[2, 2] * P[2])
    ulen = tw / te
    vlen = th / te
    reach = max(glow_r * 6., sh_r * 2.2)
    gh, gw = 露.shape
    sn = 石.shape[0]
    for j in range(h):
        dy = (y0 + (j + .5) * step - 540.) / F
        for i in range(min(w, iend)):
            dx = (x0 + (i + .5) * step - 960.) / F
            du = R[0, 0] * dx + R[1, 0] * dy + R[2, 0]
            dv = R[0, 1] * dx + R[1, 1] * dy + R[2, 1]
            dw = R[0, 2] * dx + R[1, 2] * dy + R[2, 2]
            s = -ow / dw
            u = ou + s * du
            v = ov + s * dv
            ex = thick * du / dw          # 走到背面时在字面上横移多少
            ey = thick * dv / dw
            if u < -.1 or v < -.1 or u > ulen + .1 or v > vlen + .1:
                continue
            px = s / F * step * soft      # 一个像素在字面上多宽，虚焦就更宽
            xs = int(x0 + i * step)
            bx = xs >> 3; bx = 0 if bx < 0 else (gw - 1 if bx > gw - 1 else bx)
            xg = 0 if xs < 0 else (g.shape[0] - 1 if xs > g.shape[0] - 1 else xs)
            by = int(y0 + j * step + g[xg]) >> 3
            if by < 0 or by >= gh or 露[by, bx] == 0:
                # 前面的字已经挡死了，只留个影子给尾巴用
                a = min(max(u * te, 0.), tw - 1.); b = min(max(v * te, 0.), th - 1.)
                cov = .5 - tex[int(b), int(a), 0] / px
                buf[j, i, 4] = 0. if cov < 0. else (1. if cov > 1. else cov)
                continue
            L = math.sqrt(ex * ex + ey * ey) + 1e-6
            ix, iy = ex / L, ey / L
            t = 0.; dmin = 9.; tm = 0.
            d = g1 = g2 = d0 = 0.
            last = 0
            f1 = f2 = 0.; cf = 0.             # 字面：朝外的方向、盖住多少
            for k in range(14):
                a = (u + ix * t) * te - .5
                b = (v + iy * t) * te - .5
                a = min(max(a, 0.), tw - 1.001); b = min(max(b, 0.), th - 1.001)
                ia = int(a); ib = int(b); fa = a - ia; fb = b - ib
                c11 = fa * fb; c10 = fa - c11; c01 = fb - c11; c00 = 1 - fa - fb + c11
                d = c00 * tex[ib, ia, 0] + c10 * tex[ib, ia + 1, 0] + c01 * tex[ib + 1, ia, 0] + c11 * tex[ib + 1, ia + 1, 0]
                if d < dmin:
                    dmin = d; tm = t
                    if d < px * .5:
                        g1 = c00 * tex[ib, ia, 1] + c10 * tex[ib, ia + 1, 1] + c01 * tex[ib + 1, ia, 1] + c11 * tex[ib + 1, ia + 1, 1]
                        g2 = c00 * tex[ib, ia, 2] + c10 * tex[ib, ia + 1, 2] + c01 * tex[ib + 1, ia, 2] + c11 * tex[ib + 1, ia + 1, 2]
                if k == 0:
                    d0 = d; f1 = g1; f2 = g2
                    cf = _夹(.5 - d / px)
                    if cf >= 1.: break
                if t >= L or last or d - (L - t) > reach:
                    break
                if k > 0 and d < px * .3:
                    last = 1; t = min(L, t + px * 1.3)      # 碰到侧面了，再往里探一步，侧面才是实心的
                else:
                    t = min(L, t + max(d * .97, px * .4))
            cov = _夹(.5 - dmin / px)
            if cov < cf: cov = cf
            if soft > 1.6: cov = cov * cov * (3 - 2 * cov); cf = min(cf, cov)
            uu = _夹((u - .32) / (ulen - .64))       # 这句话里从头到尾 0..1
            cr = cg = cb = 0.
            if cf > 0.:
                gl = 1. / (math.sqrt(f1 * f1 + f2 * f2) + 1e-6); f1 *= gl; f2 *= gl
                vv = _夹((v - .32) / (vlen - .64))
                q = _夹(1. + d0 / bevel); q = q * q * (3 - 2 * q)          # 0 平面，1 到边上。边捏得圆圆的，和云、月亮一个手感
                a = (u + su) * te; b = (v + sv) * te
                ia = int(a); ib = int(b); fa = a - ia; fb = b - ib
                ia %= sn; ib %= sn; ja = (ia + 1) % sn; jb = (ib + 1) % sn
                c11 = fa * fb; c10 = fa - c11; c01 = fb - c11; c00 = 1 - fa - fb + c11
                k3 = 纹 * (1. - .75 * q)
                n1 = q * f1 * 1.05 - k3 * (c00 * 石[ib, ia, 0] + c10 * 石[ib, ja, 0] + c01 * 石[jb, ia, 0] + c11 * 石[jb, ja, 0])
                n2 = q * f2 * 1.05 - k3 * (c00 * 石[ib, ia, 1] + c10 * 石[ib, ja, 1] + c01 * 石[jb, ia, 1] + c11 * 石[jb, ja, 1])
                al = 1. + 纹 * (c00 * 石[ib, ia, 2] + c10 * 石[ib, ja, 2] + c01 * 石[jb, ia, 2] + c11 * 石[jb, ja, 2])
                n1 += (uu - .5) * .10; n2 += (vv - .5) * .62                # 字面微微鼓起
                n0 = 1. / math.sqrt(n1 * n1 + n2 * n2 + 1.)
                key = max(0., (-.34 * n1 - .60 * n2 + .72) * n0)             # 月光从左上方照下来
                fil = max(0., (.55 * n1 + .62 * n2 + .30) * n0)              # 底下是落日的余晖
                rim = max(0., -n2 * .9 - n1 * .3) * n0; rim *= rim * q       # 上沿被月光勾一道
                # 亮处是本色，暗处往晚霞的紫里走，不是变黑
                sh = _夹((key - .18) / .62); sh = sh * sh * (3 - 2 * sh)
                k4 = (.24 + .86 * key) * al
                m0 = end0 + (mid0 - end0) * sh; m1 = end1 + (mid1 - end1) * sh; m2 = end2 + (mid2 - end2) * sh
                cr = cf * (m0 * k4 + .17 * fil + .62 * rim * hot0)
                cg = cf * (m1 * k4 + .055 * fil + .62 * rim * hot1)
                cb = cf * (m2 * k4 + .060 * fil + .62 * rim * hot2)
            cs = cov - cf
            if cs > .004:
                # 侧面压暗，越往里越深；朝上的面接着一点月光，朝下的面映一点晚霞
                gl = 1. / (math.sqrt(g1 * g1 + g2 * g2) + 1e-6); g1 *= gl; g2 *= gl
                deep = tm / L
                q = 1. - .70 * deep
                k3 = q * (.05 + .30 * max(0., -g2 * .85 - g1 * .35))
                k4 = q * (.55 + .5 * max(0., g2))
                cr += cs * (sid0 * k4 + k3 * (.35 * mid0 + 1.1 * end0))
                cg += cs * (sid1 * k4 + k3 * (.35 * mid1 + 1.1 * end1))
                cb += cs * (sid2 * k4 + k3 * (.35 * mid2 + 1.1 * end2))
            if cov > 0.:
                cr = tone[0] * cov + cr * tone[3]; cg = tone[1] * cov + cg * tone[3]; cb = tone[2] * cov + cb * tone[3]
                # 太亮的地方往白里收，不死白
                cr = cr / (1. + .10 * cr * cr); cg = cg / (1. + .10 * cg * cg); cb = cb / (1. + .10 * cb * cb)
            o = 1. - cov
            dd = max(0., dmin)
            ga = 0.
            if dd < glow_r * 6.:
                ga = 1. / (1. + .55 * dd / glow_r); ga *= ga; ga = glow_a * (ga * ga * 1.03 - .03) * (1.25 - .6 * uu)
                ga = min(.95, max(0., ga))
            sa = 0.
            if dd < sh_r * 2.2:
                sa = 1. - (dd / (2.2 * sh_r)) ** 2; sa = sh_a * sa * sa * sa
            # 影子带一点靛蓝，压在亮的云上才不脏
            # 离贴图边太近时收掉，免得露出方框
            ed = min(min(u, ulen - u), min(v, vlen - v)) / .12
            ed = min(1., max(0., ed)); ga *= ed; sa *= ed
            buf[j, i, 0] = cr + o * (ga * (mid0 * .7 + hot0 * .3) + (1. - ga) * sa * .020)
            buf[j, i, 1] = cg + o * (ga * (mid1 * .7 + hot1 * .3) + (1. - ga) * sa * .012)
            buf[j, i, 2] = cb + o * (ga * (mid2 * .7 + hot2 * .3) + (1. - ga) * sa * .075)
            buf[j, i, 3] = cov + o * (ga + (1. - ga) * sa)
            buf[j, i, 4] = cov


@njit(cache=True, fastmath=True)
def _拖影(buf, bl, br, L1, L2, ta, tc1, tc2, vj0, vjs, seed, iend):
    """沿着飞的方向抹开（快门），再往右拉尾巴。bl、br 是左右两头各抹多宽。"""
    h, w, _ = buf.shape
    acc = np.zeros((w + 2, 5), np.float32)
    k1 = math.exp(-1. / max(L1, .5)); k2 = math.exp(-1. / max(L2, .5))
    bm = max(bl, br)
    遍 = 2 if bm > 5. else (1 if bm > .6 else 0)
    for j in range(h):
        lo = -1; hi = 0
        for i in range(min(w, iend)):
            if buf[j, i, 3] > 1e-4 or buf[j, i, 4] > 1e-4:
                if lo < 0: lo = i
                hi = i
        if lo < 0:
            continue
        for _p in range(遍):
            pad = int(.25 * bm * (3 - 遍)) + 2
            lo = max(0, lo - pad); hi = min(w - 1, hi + pad)
            n = hi - lo + 1
            a0 = a1 = a2 = a3 = a4 = np.float32(0.)
            for i in range(n):
                a0 += buf[j, lo + i, 0]; a1 += buf[j, lo + i, 1]; a2 += buf[j, lo + i, 2]; a3 += buf[j, lo + i, 3]; a4 += buf[j, lo + i, 4]
                acc[i + 1, 0] = a0; acc[i + 1, 1] = a1; acc[i + 1, 2] = a2; acc[i + 1, 3] = a3; acc[i + 1, 4] = a4
            for i in range(n):
                r = (.25 if 遍 == 2 else .5) * (bl + (br - bl) * (lo + i) / w)
                a = max(0., i - r); b = min(float(n), i + r + 1.)
                ia = int(a); ib = min(n - 1, int(b)); fa = np.float32(a - ia); fb = np.float32(b - ib)
                q = np.float32(1. / (2 * r + 1.))
                for c in range(5):
                    p = acc[ia, c] + fa * (acc[ia + 1, c] - acc[ia, c])
                    t = acc[ib, c] + fb * (acc[ib + 1, c] - acc[ib, c])
                    buf[j, lo + i, c] = (t - p) * q
        if ta < .02: continue
        # 尾巴：一丝一丝的，跟着字走
        v = (vj0 + j * vjs) * 46. + seed
        iv = int(math.floor(v)); fv = v - iv; fv = fv * fv * (3 - 2 * fv)
        n0 = math.sin(iv * 127.1 + seed * 3.7) * 43758.5453; n0 -= math.floor(n0)
        n1 = math.sin((iv + 1) * 127.1 + seed * 3.7) * 43758.5453; n1 -= math.floor(n1)
        st = n0 + (n1 - n0) * fv
        st = .30 + 1.5 * st * st
        s1 = s2 = 0.
        for i in range(lo, w):
            c = buf[j, i, 4]
            s1 = s1 * k1 + c * (1 - k1); s2 = s2 * k2 + c * (1 - k2)
            t1 = ta * s1 * .55; t2 = ta * s2 * st * 1.15
            tt = t1 + t2
            if tt > 2e-3:
                q = 1. if tt < .92 else .92 / tt
                o = (1. - buf[j, i, 3]) * q
                buf[j, i, 0] += o * (t1 * tc1[0] + t2 * tc2[0])
                buf[j, i, 1] += o * (t1 * tc1[1] + t2 * tc2[1])
                buf[j, i, 2] += o * (t1 * tc1[2] + t2 * tc2[2])
                buf[j, i, 3] += o * tt
            elif i > hi:
                break


@njit(cache=True, fastmath=True)
def _火星(buf, pts, col):
    """从字上掉下来的火星：横着的小亮点。pts 每行是 列, 行, 长, 粗, 亮。"""
    h, w, _ = buf.shape
    for k in range(pts.shape[0]):
        x, y, a, b, e = pts[k, 0], pts[k, 1], pts[k, 2], pts[k, 3], pts[k, 4]
        for j in range(max(0, int(y - 3 * b)), min(h, int(y + 3 * b) + 2)):
            for i in range(max(0, int(x - 3 * a)), min(w, int(x + 3 * a) + 2)):
                q = ((i - x) / a) ** 2 + ((j - y) / b) ** 2
                if q > 9.: continue
                t = e * math.exp(-q)
                o = (1. - buf[j, i, 3]) * t
                for c in range(3): buf[j, i, c] += o * col[c]
                buf[j, i, 3] += o


@njit(cache=True, fastmath=True)
def _叠到底下(C, buf, x0, y0, step, g, 露):
    """从近往远叠：新的一条垫在已有的下面。g 是每一列往下弯多少。"""
    HH, WW, _ = C.shape
    h, w, _ = buf.shape
    xa = max(0, int(x0)); xb = min(WW, int(x0 + w * step) + 1)
    if xb <= xa: return
    g0 = g1 = g[xa]
    for x in range(xa, xb):
        g0 = min(g0, g[x]); g1 = max(g1, g[x])
    iv = 1. / step
    for y in range(max(0, int(y0 + g0)), min(HH, int(y0 + g1 + h * step) + 1)):
        x = xa - 1
        while x < xb - 1:
            x += 1
            if 露[y >> 3, x >> 3] == 0:
                x |= 7; continue
            A = C[y, x, 3]
            if A > .996: continue
            bx = (x + .5 - x0) * iv - .5
            by = (y + .5 - y0 - g[x]) * iv - .5
            if bx < 0. or by < 0. or bx > w - 1.001 or by > h - 1.001: continue
            ix = int(bx); fx = np.float32(bx - ix); iy = int(by); fy = np.float32(by - iy)
            c11 = fx * fy; c10 = fx - c11; c01 = fy - c11; c00 = 1 - fx - fy + c11
            a = c00 * buf[iy, ix, 3] + c10 * buf[iy, ix + 1, 3] + c01 * buf[iy + 1, ix, 3] + c11 * buf[iy + 1, ix + 1, 3]
            if a < 1e-4: continue
            o = 1. - A
            for c in range(3):
                C[y, x, c] += o * (c00 * buf[iy, ix, c] + c10 * buf[iy, ix + 1, c] + c01 * buf[iy + 1, ix, c] + c11 * buf[iy + 1, ix + 1, c])
            C[y, x, 3] = A + o * a


@njit(cache=True, fastmath=True)
def _看露(C, 露, 横):
    """8 像素一格，格子里（连同左右抹开的范围）还有没挡死的点就是 1。"""
    HH, WW, _ = C.shape
    gh, gw = 露.shape
    raw = np.zeros((gh, gw), np.uint8)
    for y in range(HH):
        for x in range(WW):
            if C[y, x, 3] <= .996: raw[y >> 3, x >> 3] = 1
    for j in range(gh):
        for i in range(gw):
            o = 0
            for jj in range(max(0, j - 1), min(gh, j + 2)):
                for ii in range(max(0, i - 横), min(gw, i + 横 + 1)):
                    if raw[jj, ii]: o = 1
            露[j, i] = o


@njit(cache=True, fastmath=True)
def _出图(C, 噪, out):
    """线性光转成屏幕颜色，直通 alpha。加一点点固定的颗粒，暗处的光晕不出台阶。"""
    HH, WW, _ = C.shape
    g = 1. / 1.95       # 比标准深一点，颜色更沉
    for y in range(HH):
        for x in range(WW):
            a = C[y, x, 3]
            if a < .0015: continue
            q = 1. / a
            n = 噪[y & 127, x & 127]
            for c in range(3):
                v = C[y, x, c] * q
                v = 0. if v < 0. else (1. if v > 1. else v)
                out[y, x, c] = int(min(255., (v ** g) * 255. + n))
            out[y, x, 3] = int(min(255., min(1., a * 1.004) * 255. + n))

# ---------------------------------------------------------------- 有哪些字，什么时候进来
# 每种颜色：白热、本色、冷下去、侧面、尾巴近、尾巴远（线性光）
色 = {
    "月石": [(1., .96, .84), (1., .885, .66), (.45, .31, .47), (.105, .040, .150), (1., .88, .66), (.55, .36, .50)],
    "灯黄": [(1., .92, .66), (.98, .60, .20), (.66, .22, .17), (.150, .030, .055), (1., .66, .30), (.70, .26, .16)],
    "晚霞": [(1., .80, .66), (.82, .27, .17), (.40, .085, .19), (.110, .014, .070), (1., .46, .30), (.55, .12, .18)],
    "云紫": [(.95, .88, 1.), (.55, .47, .80), (.20, .13, .42), (.042, .022, .130), (.66, .56, .95), (.24, .16, .52)],
}
色 = {k: np.array(v, np.float32) for k, v in 色.items()}


def 钟(f):
    """大家共用的飞行时间，后面越走越快。"""
    a = max(0., f - 636.)
    return (f - 起) + .0065 * a * a


def _停住(l, 到, 中, 走, 慢, 去):
    """庄重的走法：很快地来，第「到」帧慢下来，第「中」帧刚好在画面正中，几乎停住，第「走」帧再走。"""
    f = np.arange(起 - 20, 止 + 21, dtype=np.float64)
    滑 = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    te = 贴图(l["k"])[0]; 宽 = te[0].shape[1] / te[1] - 2 * 边
    X = 960. + .3 * l["em"]; cy, sy = math.cos(l["yaw"]), math.sin(l["yaw"])
    距 = 宽 / 2 * l["em"] - X * 焦 / (X * sy - 焦 * cy)                    # 从画面右边外走到正中有多远
    来 = 1 - 滑((f - l["t0"] - 2) / (到 - l["t0"] - 2)); 底 = 慢 + 去 * 滑((f - 走) / 22.)
    段 = lambda v: float(np.interp(中, f, np.cumsum(v)) - np.interp(l["t0"], f, np.cumsum(v)))
    l["走"] = (f, np.cumsum(底 + 来 * (距 - 段(底)) / 段(来))); return l


def _一条(t0, em, y, v, 偏=8., 仰=0., 斜=0., c="月石", k=0, 门=.22):
    """t0 帧字头进画面；em 是在画面正中时一个字多高（像素）；y 是经过正中时的高度；v 每帧走几个像素。"""
    return dict(t0=float(t0), em=float(em), y=float(y), v=float(v), yaw=math.radians(偏), pitch=math.radians(仰),
                slope=float(斜), c=c, k=k, shut=float(门), 走=None)


@lru_cache(None)
def 名单():
    rng = np.random.default_rng(20261223)
    L = []
    比 = 字宽() / 原宽; 缩 = min(1.25, max(.3, 1 / 比))              # 这句话是「懂你意思」的几倍长。正中停住的那两条按长短放大缩小，左右都放得下
    两款 = not 缺字(1)                                           # 毛笔那款缺字，就全用另一款
    # 第一条：月亮低到底的那一刻，它正好在月亮正下方停住，像一句结论。月亮抬头了它才走
    L.append(_停住(_一条(580.5, 228 * 缩, 872, 60, 偏=6, 仰=-15, c="月石", 门=.16), 606, 611, 619, 3.2, 100))
    L[-1]["点"] = ("月亮", 5, .24)
    # 接着有人附和，一条、两条，都让开月亮
    L.append(_一条(617, 112, 112, 50, 偏=-10, 仰=9, 斜=-.03, c="月石", 门=.15))
    L.append(_一条(626, 132, 985, 54, 偏=14, 仰=-8, 斜=-.02, c="灯黄", 门=.15))
    L.append(_一条(633, 88, 232, 46, 偏=6, 仰=7, 斜=.03, c="晚霞", 门=.16))
    L.append(_一条(639, 150, 790, 60, 偏=12, 仰=-6, 斜=.03, c="月石", 门=.15))
    L.append(_一条(645, 120, 60, 56, 偏=-8, 仰=10, 斜=-.02, c="灯黄", 门=.15))
    # 贴着镜头扫过去的三条
    for t0, em, y, v, c, yaw in [(654, 380, 930, 92, "灯黄", 16), (668, 450, 190, 108, "月石", 12), (678, 420, 850, 112, "晚霞", 16)]:
        L.append(_一条(t0, em, y, v, 偏=yaw, 仰=(-9 if y > 540 else 9), 斜=float(rng.uniform(-.04, .04)), c=c, 门=.16))
    # 最后一条：和第一条同一个走法，横贯全屏，在正中停住，然后一刀切走
    L.append(_停住(_一条(685, 545 * 缩, 556, 60, 偏=4, 仰=-13, c="月石", 门=.13), 702, 706, 760, 6, 0))
    L[-1]["压轴"] = True; L[-1]["点"] = ("银河", 2, .36)
    # 越来越密：远、中、近三层，各自按时间加速进场
    层 = [  # 条数, 字高范围, 每帧速度是字高的几倍, 从哪帧起, 越大越往后挤, 最后进场
        (52, (48, 82), (.60, .80), 646, 2.0, 704),
        (74, (92, 164), (.40, .54), 644, 2.2, 705),
        (20, (190, 290), (.32, .42), 655, 1.7, 703),
    ]
    名 = ["月石", "灯黄", "晚霞", "云紫"]
    for 几, (n, (a, b), (v0, v1), t0, p, t1) in enumerate(层):
        占 = []
        for i in range(n):
            u = (i + float(rng.uniform(.1, .9))) / n
            f = t0 + (t1 - t0) * u ** (1 / p)
            em = a * (b / a) ** float(rng.random())
            v = em * float(rng.uniform(v0, v1)) + 8
            # 挑一条最空的道
            best = None
            for y in np.linspace(-10, 1090, 45) + rng.uniform(-12, 12, 45):
                cost = float(rng.uniform(0, .25))
                for (f2, y2, e2, vv) in 占:
                    近 = max(0., 1 - abs(y - y2) / (.62 * (em + e2)))
                    cost += 近 * math.exp(-abs(f - f2) * vv / (4.5 * e2))
                if f < 668 and 220 < y < 720: cost += 1.5 * (668 - f) / 14     # 先给月亮和行星留着中间
                if best is None or cost < best[0]: best = (cost, float(y))
            占.append((f, best[1], em, v))
            # 远处是夜里的紫，近处是月光和灯，层次靠颜色也分得开
            c = 名[int(rng.choice(4, p=[(.14, .10, .10, .66), (.42, .22, .16, .20), (.58, .24, .16, .02)][几]))]
            L.append(_一条(f, em, best[1], v, 偏=float(rng.uniform(-14, 22)), 仰=float(rng.uniform(5, 13)) * (1 if best[1] < 500 else -1),
                          斜=float(rng.uniform(-.05, .05)), c=c, k=int(rng.random() < .12 and em > 90 and 两款),
                          门=[.12, .13, .15][几]))
    # 最后排：一行行首尾相跟，从右边像潮水一样漫过来，把缝填满
    for i in range(-2, 19):
        em = float(rng.uniform(84, 104)); v = float(rng.uniform(54, 66)); t = 669 + 12 * float(rng.random())
        y, yaw = 14 + i * 66, float(rng.uniform(-6, 10))
        while t < 709:
            c = 名[int(rng.choice(4, p=[.16, .10, .16, .58]))]
            L.append(_一条(t, em, y, v, 偏=yaw, 仰=float(rng.uniform(-8, 8)), 斜=0., c=c, 门=.14))
            L[-1]["后排"] = True
            t += em * 3.35 * 比 / v / (1 + .013 * (t - 636))
    for i, l in enumerate(L):
        l["z"] = 焦 / l["em"]; l["seed"] = i * 1.7 + .3
        l["相"] = float(rng.uniform(0, 6.28))
    L.sort(key=lambda l: l["z"] + 1000. * ("后排" in l))          # 从近到远
    return L


def _弯(l):
    """每一列往下移多少。经过月亮的弧线，离月亮越近弯得越厉害。"""
    x = np.arange(W, dtype=np.float32) + .5
    q = (x - 月心[0]) / 620.
    dy = l["y"] - 月心[1]
    B = 150. * math.tanh(dy / 160.) * math.exp(-abs(dy) / 620.)
    return (-B * (np.sqrt(q * q + 1.) - 1.) + l["slope"] * (x - 月心[0])).astype(np.float32)


def _摆(l, f):
    """这一帧字在哪。返回贴图左上角的位置、三个方向、每帧走多远。"""
    te = 贴图(l["k"])[0]
    tw, th = te[0].shape[1] / te[1], te[0].shape[0] / te[1]
    z0 = l["z"]; cy, sy = math.cos(l["yaw"]), math.sin(l["yaw"])
    V = l["v"] / l["em"]                                      # 每帧走几个字高
    X = 960. + .3 * l["em"]
    s0 = X * z0 / (X * sy - 焦 * cy)                           # 字头刚好在画面右边外
    if l["走"] is not None:
        路 = lambda x: float(np.interp(x, *l["走"])) / l["em"]
        s = s0 + 路(f) - 路(l["t0"]); ds = 路(f + .5) - 路(f - .5)
    else:
        s = s0 + V * (钟(f) - 钟(l["t0"]))
        ds = V * (钟(f + .5) - 钟(f - .5))
    沉 = T.nod("银河", f)                                        # 银河往下一沉，整面字墙跟着沉
    y = (l["y"] + 沉 * (18. + .05 * l["em"]) - 540.) / 焦 * z0 + .012 * math.sin(f * .11 + l["相"])
    head = np.array([-s * cy, y, z0 - s * sy])
    ex = np.array([cy, 0., sy])                                # 字的右
    p = l["pitch"] + .03 * math.sin(f * .07 + l["相"] * 2)
    p += .10 * 沉 if "点" not in l else l["点"][2] * T.nod(l["点"][0], f - l["点"][1])      # 停住的那两条自己也点一下头
    ez0 = np.array([-sy, 0., cy])
    ey = np.array([0., math.cos(p), 0.]) + ez0 * math.sin(p)   # 字的下
    ez = np.cross(ex, ey)
    P = head - ex * 边 - ey * th / 2
    return P, np.stack([ex, ey, ez], 1), ds, tw, th


def _投(p):
    z = max(.05, p[2]); return 960. + 焦 * p[0] / z, 540. + 焦 * p[1] / z


@lru_cache(None)
def _噪():
    return (np.random.default_rng(7).random((128, 128)) * .98).astype(np.float32)


def _碎(x):
    """一个数打散成四个 0~1 的数，固定不变。"""
    return [abs(math.sin(x * k + 1.7 * k) * 43758.5453) % 1. for k in (12.9898, 78.233, 37.719, 53.11)]


def 密(f):
    """这一帧有多挤，0 到 1。挤了以后字和字之间压一层暗影，层次才分得开。"""
    x = min(1., max(0., (f - 628.) / 60.)); return x * x * (3 - 2 * x)


def draw(f):
    out = np.zeros((H, W, 4), np.uint8)
    f = int(f)
    if not (起 <= f < 止): return out
    C = np.zeros((H, W, 4), np.float32)
    露 = np.ones(((H + 7) // 8, (W + 7) // 8), np.uint8)
    画了 = 0
    for l in 名单():
        if f < l["t0"] - 3: continue
        P, R, ds, tw, th = _摆(l, f)
        ex, ey, ez = R[:, 0], R[:, 1], R[:, 2]
        cs = [_投(P + ex * a * tw + ey * b * th + ez * c * 厚) for a in (0, 1) for b in (0, 1) for c in (0, 1)]
        zl, zr = P[2], P[2] + R[2, 0] * tw
        if min(zl, zr) < .6: continue
        xl, xr = min(c[0] for c in cs), max(c[0] for c in cs)
        ya, yb = min(c[1] for c in cs), max(c[1] for c in cs)
        em = l["em"]
        vl, vr = ds * 焦 * R[0, 0] / zl, ds * 焦 * R[0, 0] / zr   # 左右两头在画面上每帧走几个像素
        挤 = 密(f)
        尾 = (em * 1.1 + 5. * (vl + vr) * .5) * (1. - .70 * 挤) * (.45 if "后排" in l else 1.)
        if xl > W or xr + 尾 * 2.6 < 0: continue
        g = _弯(l)
        # 近的虚，画在小一半的纸上就够
        虚 = (0. if "压轴" in l else max(0., (em - 300.) / 75.)) + max(0., (70. - em) / 60.)
        step = 1. if "压轴" in l and ds * em < 40 else 2. if em > 300 else (1.6 if "后排" in l else 1.)      # 最后排也虚一点
        x0 = math.floor(max(xl - vl, -vl * 1.2 - 4)); x1 = min(xr + 尾 * 2.6, W + vr * .5 + 4)
        gx = g[int(min(W - 1, max(0, x0))):int(min(W, max(1, x1))) + 1]
        ya = max(ya, -float(gx.max()) - 4); yb = min(yb, H - float(gx.min()) + 4)
        if x1 - x0 < 4 or yb - ya < 4: continue
        y0 = math.floor(ya)
        a, b = max(0, int(ya + gx.min())) >> 3, (min(H - 1, max(0, int(yb + gx.max()))) >> 3) + 1
        if not 露[a:b, max(0, int(x0)) >> 3:(int(min(W, x1)) >> 3) + 1].any(): continue
        buf = np.zeros((int((yb - y0) / step) + 2, int((x1 - x0) / step) + 2, 5), np.float32)
        lv = 0
        texs = 贴图(l["k"])
        while lv < 3 and texs[lv + 1][1] > em / step * .95: lv += 1
        tex, te = texs[lv]
        pal = 色[l["c"]]
        远 = .72 if "后排" in l else min(1., max(0., (120. - em) / 80.))
        亮 = 1. - .62 * 远
        tone = np.array([.006 * 远, .012 * 远, .045 * 远, 亮], np.float32)
        ie = int((xr + vr * .5 - x0) / step) + 3
        画了 += 1
        if 画了 > 20 and 画了 % 12 == 0: _看露(C, 露, 2)
        _画一条(buf, tex, te, float(x0), float(y0), step, P, R, 焦, 厚, .036, 1.2 + 虚 / step,
              pal, tone, .030, .05 * (1. - 挤) * 亮, .10, (.04 + .68 * 挤 ** 2.5), 石纹()[lv], 5. + (l["seed"] * .71) % 2.5, 5. + (l["seed"] * .37) % 2.5, ie, 露, g,
              min(1., max(0., (em - 60.) / 90.)) / (1. + (l["shut"] * vl / 5.) ** 2))      # 飞得快时石纹会被抹成横条，先收掉，停下来再显出来
        if 虚 / step > 1.2:
            k = int(虚 / step) * 2 + 1
            buf = cv2.blur(buf, (k, k))
        _拖影(buf, l["shut"] * vl / step, l["shut"] * vr / step, 尾 * .30 / step, 尾 / step,
             (.34 - .16 * 挤) * 亮 * min(1., vl / 40.), pal[4], pal[5], (y0 - l["y"]) / em, step / em, l["seed"], ie)
        if em > 90 and "后排" not in l:
            pts = []
            for a in range(16):
                h1, h2, h3, h4 = _碎(l["seed"] * 31 + a)
                life = 16 + 22 * h1; age = (f + h2 * life * 3) % life
                轮 = math.floor((f + h2 * life * 3) / life)          # 每活一轮换个地方掉
                h5, h6, h7, _ = _碎(l["seed"] * 57 + a * 3.3 + 轮 * 7.7)
                q = P + ex * (边 + h5 * (tw - 2 * 边) + age * ds * .42) + ey * (边 + (h6 * 1.1 - .05) * (th - 2 * 边) + age * .006 * (h7 - .3))
                px, py = _投(q)
                大 = (.7 + 1.6 * h3 * h3) * max(1., em / 170.) / step
                pts.append(((px - x0) / step, (py - y0) / step, 大 * (1.6 + vl * .035), 大, (1 - age / life) ** 1.5 * min(1., age / 2.) * (.5 + .5 * h4) * (1 - .5 * 挤)))
            _火星(buf, np.array(pts, np.float32), pal[0] * .4 + pal[4] * .6)
        _叠到底下(C, buf, float(x0), float(y0), step, g, 露)
    _出图(C, _噪(), out)
    return out

# ---------------------------------------------------------------- 自查用的假底图
@lru_cache(None)
def _星空():
    rng = np.random.default_rng(3)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    v = y / H
    im = np.dstack([.012 + .035 * v, .022 + .045 * v, .075 + .10 * v]).astype(np.float32)
    n = cv2.resize(rng.random((9, 16)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    im *= (.25 + .5 * n)[..., None]
    st = np.zeros((H, W), np.float32)
    st[rng.integers(0, H, 1500), rng.integers(0, W, 1500)] = rng.random(1500) ** 5 * 6
    return im + cv2.GaussianBlur(st, (0, 0), .8)[..., None] * np.array([.9, .95, 1.1], np.float32)


def 假底(f):
    """自己画的夜空和月亮，只用来看字，不进成片。"""
    im = _星空().copy()
    b = T.ramp("镜头后退", f)
    r = 330. * (1 - b) + 60. * b
    n = T.nod("月亮", f)
    cx, cy = 960., 430. + n * r * .28
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    dx, dy = (x - cx) / r, (y - cy) / r
    d2 = dx * dx + dy * dy
    z = np.sqrt(np.clip(1 - d2, 0, 1))
    c, s = math.cos(n * .5), math.sin(n * .5)
    yy, zz = dy * c - z * s, dy * s + z * c
    tex = .78 + .10 * np.sin(dx * 5 + 1.3 * np.sin(yy * 4)) * np.sin(yy * 6 + 2 * dx)
    for (a, bb, rr) in [(-.3, -.25, .22), (.28, -.2, .2), (0., .32, .26), (-.45, .3, .1), (.5, .25, .12)]:
        tex -= .25 * np.exp(-(((dx - a) ** 2 + (yy - bb) ** 2) / rr ** 2) ** 2) * (zz > 0)
    li = np.clip(-.35 * dx - .45 * dy + .82 * z, 0, 1) ** .8
    al = np.clip((1 - np.sqrt(d2)) * r + .5, 0, 1)[..., None]
    halo = (.10 * np.exp(-np.clip(np.sqrt(d2) - 1, 0, None) * 2.2))[..., None]
    im = im + halo * np.array([.7, .8, 1.], np.float32)
    im = im * (1 - al) + al * (tex * li)[..., None] * np.array([.95, .90, .78], np.float32)
    return (np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)


def 叠(底, 字):
    a = 字[..., 3:].astype(np.float32) / 255
    return (底 * (1 - a) + 字[..., :3] * a + .5).astype(np.uint8)


def _主():
    if len(sys.argv) < 2: print(__doc__); return
    if sys.argv[1] == "查":
        坏 = 缺字(0)
        if 坏: sys.exit(f"字体里没有这几个字：{' '.join(坏)}，换个说法")
        if not 句子.strip() or 字宽() > 原宽 * 2.6: sys.exit("这句话太长或者是空的，二到八个字最合适")
        return
    import time
    fs = [int(x) for x in sys.argv[3:]]; 图 = []
    for f in fs:
        t = time.process_time(); d = draw(f); t = time.process_time() - t
        m = cv2.resize(叠(假底(f), d), (960, 540), interpolation=cv2.INTER_AREA)
        cv2.putText(m, str(f), (12, 30), 0, .9, (255, 255, 255), 2); 图.append(m); print(f"第 {f} 帧 {t:.1f} 秒", flush=True)
    while len(图) % 2: 图.append(np.zeros_like(图[0]))
    cv2.imwrite(sys.argv[2], np.vstack([np.hstack(图[i:i + 2]) for i in range(0, len(图), 2)])[..., ::-1])


if __name__ == "__main__": _主()
