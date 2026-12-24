"""纸灯（孔明灯）的全套零件，两段都用。单位是米，灯底圈的圆心是原点，正面朝 -Y。

    import paper_lantern as 灯
    盏 = 灯.造灯(种子=1)                   # 空白灯；字图='某.png' 就把字贴在正面
    盏.根.location = (0, 0, 1)             # 挪、转、缩放都动这个空物体
    盏.到帧(帧, 点着=1.0)                  # 每帧渲之前叫一次。点着 0 没火，0.15 刚起火，1 亮透

里面的火光不靠光线去撞，是在纸的材质里按火的位置直接算出来的，所以一点噪点都没有。
照亮外面靠灯肚子里几盏「代理光」，流量和纸面发出的一样多，只有纸看不见它们。
"""
import math, os, sys
import numpy as np
import bpy
from mathutils import Vector

import paths
缓存 = paths.工作
周期 = 120                                    # 火苗每 120 帧接上自己
张宽, 张高 = 0.80, 0.45                       # 纸纹一张图盖多大（米），四片灯纸从这张上裁
火色 = np.array([1.0, 0.48, 0.115])           # 烛火，线性
透色 = np.array([0.48, 0.78, 1.35])           # 纸对红绿蓝的吸收，蓝的吃得最多，所以越厚越橙
反色 = np.array([0.66, 0.54, 0.36])           # 灯肚子里纸的反光
火强度 = 0.021                                # 一盏亮透时火的光强，纸底部大约到 1.5
蜡顶 = 0.016


# ---------- 纸纹 ----------
def _画丝(图, x, y, 角, 长, 粗, 浓, 弯, 种子):
    """把一根根弯弯的纤维叠到图上。图上下左右接得起来。"""
    import numba

    @numba.njit(cache=True)
    def 跑(图, x, y, 角, 长, 粗, 浓, 弯, 种子):
        np.random.seed(种子)
        高, 宽 = 图.shape
        for i in range(len(x)):
            px, py, a, k = x[i], y[i], 角[i], 0.0
            步 = 0.6
            n = int(长[i] / 步) + 1
            r = int(粗[i] * 2.5) + 1
            密 = 1.0
            for j in range(n):
                k = k * 0.97 + np.random.normal() * 弯[i]
                a += k * 步
                px += math.cos(a) * 步; py += math.sin(a) * 步
                密 = 密 * 0.96 + 0.04 * (1 + 1.6 * np.random.normal())
                t = j / n
                端 = min(1.0, 6 * t, 6 * (1 - t))
                w = 浓[i] * 端 * max(0.2, 密) * 步 / (2.5066 * 粗[i])
                ix, iy = int(math.floor(px)), int(math.floor(py))
                for v in range(iy - r, iy + r + 2):
                    for u in range(ix - r, ix + r + 2):
                        d2 = (u - px) ** 2 + (v - py) ** 2
                        图[v % 高, u % 宽] += w * math.exp(-d2 / (2 * 粗[i] ** 2))
    跑(图, x, y, 角, 长, 粗, 浓, 弯, 种子)


def _云(形, 尺, rng, 斜=1.0):
    """上下左右接得起来的云团噪声，尺是团的大小（像素），均值 0，方差 1。"""
    fy = np.fft.fftfreq(形[0])[:, None]; fx = np.fft.rfftfreq(形[1])[None]
    f = np.sqrt(fx * fx + fy * fy)
    谱 = np.exp(-(f * 尺) ** 2 * 斜)
    谱[0, 0] = 0
    a = np.fft.irfft2(np.fft.rfft2(rng.standard_normal(形).astype(np.float32)) * 谱, s=形)
    return ((a - a.mean()) / a.std()).astype(np.float32)


def 造纸(种子=1, 宽=4096):
    """画一张手工纸，存成 16 位图。红=薄厚（1 倍厚存成 0.4），绿=凹凸，蓝=树皮碎屑。"""
    import cv2
    路 = os.path.join(缓存, f'纸-{种子}-{宽}.png')
    if os.path.exists(路): return 路
    os.makedirs(缓存, exist_ok=True)
    rng = np.random.default_rng(种子)
    高 = int(宽 * 张高 / 张宽 / 2) * 2
    倍 = 宽 / 4096                             # 1 像素 = 0.195 毫米
    毫 = 宽 / (张宽 * 1000)
    形 = (高, 宽)

    def 撒(n, 长, 粗, 浓, 弯, 散=math.pi):
        图 = np.zeros(形, np.float32)
        n = int(n)
        _画丝(图, rng.uniform(0, 宽, n), rng.uniform(0, 高, n), rng.normal(0, 散, n) if 散 < 3 else rng.uniform(0, 2 * math.pi, n),
             rng.uniform(*长, n) * 毫, rng.uniform(*粗, n) * 毫, rng.uniform(*浓, n) * 毫 , rng.uniform(*弯, n) / 倍, int(rng.integers(1 << 30)))
        return 图
    # 细丝打底：几十万根短丝压成的毡
    底 = 撒(620000, (2.5, 9), (.08, .15), (.6, 1.4), (.002, .008))
    底 /= 底.mean()
    # 长丝：看得清的那些，弯弯绕绕
    长 = 撒(8000, (9, 34), (.08, .17), (.04, .13), (.002, .007))
    # 粗筋：少，一把几根并着走
    n = 260; x0, y0 = rng.uniform(0, 宽, n), rng.uniform(0, 高, n); a0 = rng.uniform(0, 6.28, n)
    筋 = np.zeros(形, np.float32)
    for _ in range(4):
        _画丝(筋, x0 + rng.normal(0, 1.6 * 毫, n), y0 + rng.normal(0, 1.6 * 毫, n), a0 + rng.normal(0, .10, n), rng.uniform(14, 48, n) * 毫,
             rng.uniform(.11, .24, n) * 毫, rng.uniform(.10, .26, n) * 毫, rng.uniform(.001, .004, n) / 倍, int(rng.integers(1 << 30)))
    # 絮团和薄厚不匀
    团 = .50 * _云(形, 5 * 毫, rng) + .62 * _云(形, 13 * 毫, rng) + .55 * _云(形, 38 * 毫, rng) + .22 * _云(形, 2 * 毫, rng)
    团 = np.clip(团, -2.6, 2.6)
    # 帘子印：抄纸的竹帘留下的细横纹，淡淡的
    yy = np.arange(高)[:, None] / 高
    帘 = np.sin(2 * math.pi * yy * round(张高 * 1000 / 1.35)) * (0.6 + 0.4 * _云(形, 20 * 毫, rng))
    # 树皮碎屑：零星几点
    屑 = np.clip(撒(260, (.6, 3.2), (.10, .26), (.25, .8), (.002, .02)), 0, 1)
    厚 = (0.66 + .34 * 底) * (1 + .12 * 团) + .018 * 帘 + 长 * .70 + 筋 * .75
    厚 = 厚 / 厚.mean()
    # 揉皱：几层折痕，脊是尖的
    皱 = np.zeros(形, np.float32)
    for 尺, 量 in ((26, 1.0), (12, .55), (6, .28)):
        g = _云(形, 尺 * 毫, rng); 皱 -= 量 * np.sqrt(g * g + .012)
    皱 = (皱 - 皱.mean()) / 皱.std()
    凹 = .5 + .085 * 皱 + .055 * (cv2.GaussianBlur(厚, (0, 0), .8 * 倍 + .2) - 1) + .10 * (长 + 筋)
    图 = np.stack([屑, 凹, 厚 * .4], -1)       # cv2 是蓝绿红
    paths.整存(路, lambda t: cv2.imwrite(t, (np.clip(图, 0, 1) * 65535).astype(np.uint16)))
    return 路


# ---------- 形 ----------
def 轮廓(高=.32, 段=200):
    """灯的侧影：下口收着，肚子往上鼓，顶是圆的。返回半径、高度、沿纸走的长度。"""
    from scipy.interpolate import CubicSpline
    p = np.array([(.236, 0), (.264, .10), (.300, .24), (.334, .41), (.357, .57), (.361, .69), (.338, .81), (.276, .905), (.160, .972), (0, .998)])
    弦 = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    线 = CubicSpline(弦, p, bc_type=((1, (.25, 1)), (1, (-1, 0))))
    q = 线(np.linspace(0, 弦[-1], 4000))
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    等 = np.linspace(0, s[-1], 段)
    r, z = np.interp(等, s, q[:, 0]), np.interp(等, s, q[:, 1])
    r[-1] = 0
    return r * 高, z * 高, 等 * 高


def _内光(高):
    """灯肚子里的光来回反弹，按圈解出来。返回每一圈（对应 轮廓 的 80 段）的反弹光，红绿蓝。火光强为 1。"""
    r, z, s = 轮廓(高, 80)
    N = 48; a = np.linspace(0, 2 * math.pi, N, endpoint=False)
    dr, dz = np.gradient(r, s), np.gradient(z, s)
    n = np.stack([-dz, 0 * dz, dr], -1)                       # 朝里的法线，在 a=0 那一条上
    p = np.stack([r, 0 * r, z], -1)
    ca, sa = np.cos(a), np.sin(a)
    q = np.stack([r[:, None] * ca, r[:, None] * sa, np.broadcast_to(z[:, None], (80, N))], -1)
    m = np.stack([-dz[:, None] * ca, -dz[:, None] * sa, np.broadcast_to(dr[:, None], (80, N))], -1)
    面 = (2 * math.pi * r * np.gradient(s) / N)[:, None]
    d = q[None] - p[:, None, None]
    L2 = (d ** 2).sum(-1) + (.012 * 高 / .32) ** 2
    c1 = np.clip((d * n[:, None, None]).sum(-1), 0, None); c2 = np.clip(-(d * m[None]).sum(-1), 0, None)
    F = (c1 * c2 / (math.pi * L2 ** 2) * 面[None]).sum(-1)
    F /= np.maximum(1, F.sum(1, keepdims=True))
    f = np.array([0, 0, 蜡顶 + .030]); v = f - p; D = np.linalg.norm(v, axis=1)
    E = np.clip((v * n).sum(1), 0, None) / D ** 3
    反 = []
    for c in range(3):
        B = np.linalg.solve(np.eye(80) - 反色[c] * F, 反色[c] * E)
        反.append(F @ B)
    return s, np.stack(反, -1), E, r


def _纸面(种子, 高, 精细):
    """算出灯纸的顶点。四片拼起来，片中间鼓、拼缝处收，再加皱。"""
    rng = np.random.default_rng(种子 * 7919 + 5)
    列, 行 = int(160 * 精细) * 4, int(400 * 精细)
    r, z, s = 轮廓(高, 行)
    a = np.linspace(0, 2 * math.pi, 列, endpoint=False)
    A, V = np.meshgrid(a, s / s[-1])                          # V 是从下口到顶的 0–1
    R, Z = r[:, None], z[:, None]
    φ = (A + math.pi / 4) % (math.pi / 2) - math.pi / 4       # 离这片正中的角度。片中心在 0、90、180、270 度
    近 = 1 - np.abs(φ) / (math.pi / 4)                        # 拼缝处 0，片中间 1
    片 = (np.round(A / (math.pi / 2)) % 4).astype(int)

    def 波(n, 频u, 频v, 相=None):
        """绕一圈接得上的噪声：几条斜波叠起来"""
        w = 0
        for _ in range(n):
            k = rng.integers(频u[0], 频u[1] + 1) * rng.choice([-1, 1]); f = rng.uniform(*频v)
            w = w + np.cos(k * A + f * 2 * math.pi * V + rng.uniform(0, 6.28))
        return w / math.sqrt(n / 2)
    平 = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
    离口, 离顶 = 平(V, 0, .16), 1 - 平(V, .86, 1.0)
    g = 高 / .32
    # 鼓：下口是圆竹圈，往上四片各自鼓起来
    方 = .085 * rng.uniform(.75, 1.3, 4)[片] * 离口
    角 = 1 - (np.sqrt(近 ** 2 + .10 ** 2) - .10) / (math.sqrt(1.01) - .10)   # 缝上不留尖棱
    形 = R * (1 - 方 * 角 ** 2.4 + 方 * .22)
    # 整盏的歪：每盏不一样
    形 += R * .010 * 波(4, (1, 3), (.2, 1.1)) * 离口
    # 拼缝两边的小褶子，斜着往片里跑
    缝皱 = np.zeros_like(A)
    for i in range(4):
        for 边 in (-1, 1):
            本 = np.exp(-(np.where((片 == i) & (np.sign(φ) == 边), np.maximum(0, 近), 9) / .30) ** 2)
            f, 相 = rng.uniform(13, 19), rng.uniform(0, 6.28)
            缝皱 += 本 * np.sin(2 * math.pi * f * V + 相 + 近 * rng.uniform(2, 5) + 1.6 * np.sin(2 * math.pi * rng.uniform(2, 4) * V + 相))
    形 += g * .0008 * 缝皱 * (.45 + .55 * 波(5, (1, 4), (1, 4)) ** 2 / 1.5).clip(0, 1.6) * 离口 * 离顶
    # 下口收在竹圈上的竖褶，顶上往尖里收的褶
    形 += g * .0006 * 波(12, (20, 90), (0, .7)) * np.exp(-(V / .09) ** 2) * 平(V, .012, .05)
    形 += R * .011 * 波(7, (8, 26), (0, .4)) * 平(V, .80, .93) * 离顶
    # 纸软软的起伏
    形 += g * .0007 * 波(9, (3, 11), (1, 4.5)) * 离口 * 离顶
    脊 = 波(8, (4, 12), (2, 7)); 形 -= g * .0007 * np.sqrt(脊 ** 2 + .02) * 离口 * 离顶
    # 折叠时压出来的横竖折痕
    for h in (.30, .58): 形 += g * .0004 * np.exp(-((V - h - .004 * 波(2, (1, 3), (0, .1))) / .006) ** 2)
    歪 = R * 0; x = 形 * np.cos(A) + 歪; y = 形 * np.sin(A)
    Zz = Z + g * .0010 * 波(4, (1, 4), (0, .6)) * 平(V, .1, .5)
    if 1:                                                     # 顶上收成一个软软的小窝
        Zz = Zz - .010 * g * np.exp(-(R / (.030 * g)) ** 2)
    P = np.stack([x, y, Zz], -1).astype(np.float32)
    return P, A, V, φ, 近, 片, r, s


def _做网格(名, P, 面, 平滑=True):
    me = bpy.data.meshes.new(名)
    me.vertices.add(len(P)); me.vertices.foreach_set('co', np.asarray(P, np.float32).ravel())
    面 = np.asarray(面, np.int32)
    me.loops.add(面.size); me.loops.foreach_set('vertex_index', 面.ravel())
    me.polygons.add(len(面)); me.polygons.foreach_set('loop_start', np.arange(0, 面.size, 面.shape[1], dtype=np.int32))
    me.update(calc_edges=True)
    if 平滑: me.shade_smooth()
    return me


def _纸网格(种子, 高, 精细):
    P, A, V, φ, 近, 片, r, s = _纸面(种子, 高, 精细)
    行, 列 = A.shape
    i, j = np.meshgrid(np.arange(行 - 1), np.arange(列), indexing='ij')
    k = (j + 1) % 列
    面 = np.stack([i * 列 + j, i * 列 + k, (i + 1) * 列 + k, (i + 1) * 列 + j], -1).reshape(-1, 4)
    me = _做网格('灯纸', P.reshape(-1, 3), 面)
    # 每片纸平铺在纸纹上：横着是离片中心的弧长，竖着是沿纸的长度，纤维不会被拉歪
    半 = 列 // 8
    jj = np.stack([j, j + 1, j + 1, j], -1)                    # 不取模，拼缝两边各算各的
    ii = np.stack([i, i, i + 1, i + 1], -1)
    片号 = ((j + 半) // (列 // 4))
    差 = (jj + 半) - 片号[..., None] * (列 // 4) - 半
    弧 = 差 * 2 * math.pi / 列 * r[ii]
    沿 = s[ii]
    u = ((片号 % 4)[..., None] + .5) / 4 + 弧 / 张宽
    纸 = me.uv_layers.new(name='纸'); 纸.data.foreach_set('uv', np.stack([u, 沿 / 张高], -1).astype(np.float32).ravel())
    整 = me.uv_layers.new(name='整'); 整.data.foreach_set('uv', np.stack([(jj / 列), 沿 / s[-1]], -1).astype(np.float32).ravel())
    # 正面那片（朝 -Y，270 度）的平面坐标，单位米，写字用。别的片推到很远
    正 = (片号 % 4) == 3
    字 = np.stack([弧, 沿], -1); 字[~正] = 9
    me.uv_layers.new(name='字').data.foreach_set('uv', 字.astype(np.float32).ravel())
    # 每个点存：反弹光、离拼缝多远（米）
    ss, 反, E, rr = _内光(高)
    内 = np.stack([np.interp(s, ss, 反[:, c]) for c in range(3)], -1)
    内 = np.broadcast_to(内[:, None], (行, 列, 3))
    缝距 = (近 * math.pi / 4 * r[:, None])
    色 = np.concatenate([内, 缝距[..., None]], -1).astype(np.float32)
    at = me.attributes.new('内光', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', 色.ravel())
    return me


# ---------- 材质 ----------
class 式:
    """让着色器能像写算式一样写。向 = 是不是三个数的。"""
    def __init__(s, 树, 口, 向=False): s.树, s.口, s.向 = 树, 口, 向
    def _做(s, 法, *数, 向=None):
        向 = s.向 if 向 is None else 向
        n = s.树.nodes.new('ShaderNodeVectorMath' if 向 else 'ShaderNodeMath'); n.operation = 法
        for i, v in enumerate(数):
            if isinstance(v, 式): s.树.links.new(v.口, n.inputs[i])
            else: n.inputs[i].default_value = (v if np.ndim(v) else (v,) * 3) if 向 else v
        return n
    def _二(s, 法, b):
        向 = s.向 or (b.向 if isinstance(b, 式) else np.ndim(b) > 0)
        return 式(s.树, s._做(法, s, b, 向=向).outputs[0], 向)
    def __add__(s, b): return s._二('ADD', b)
    def __sub__(s, b): return s._二('SUBTRACT', b)
    def __mul__(s, b): return s._二('MULTIPLY', b)
    def __truediv__(s, b): return s._二('DIVIDE', b)
    __radd__, __rmul__ = __add__, __mul__
    def __rsub__(s, b): return s * -1 + b
    def __pow__(s, b): return 式(s.树, s._做('POWER', s, b).outputs[0], s.向)
    def 大(s, b): return s._二('MAXIMUM', b)
    def 小(s, b): return s._二('MINIMUM', b)
    def 点乘(s, b): return 式(s.树, s._做('DOT_PRODUCT', s, b, 向=True).outputs['Value'])
    def 长(s): return 式(s.树, s._做('LENGTH', s, 向=True).outputs['Value'])
    def 单位(s): return 式(s.树, s._做('NORMALIZE', s, 向=True).outputs[0], True)
    def 指数(s):
        if not s.向: return 式(s.树, s._做('EXPONENT', s).outputs[0])
        return 拼(s.树, *[x.指数() for x in s.拆()])
    def 绝对(s): return 式(s.树, s._做('ABSOLUTE', s).outputs[0], s.向)
    def 拆(s):
        n = s.树.nodes.new('ShaderNodeSeparateXYZ'); s.树.links.new(s.口, n.inputs[0])
        return [式(s.树, o) for o in n.outputs]
    def 缓(s, a, b):
        n = s.树.nodes.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; s.树.links.new(s.口, n.inputs[0])
        n.inputs[1].default_value, n.inputs[2].default_value = a, b
        return 式(s.树, n.outputs[0])
    def 混(s, a, b):
        """s=0 取 a，s=1 取 b"""
        return a + (b - a) * s if isinstance(b, 式) else (s * -1 + 1) * a + s * b


def 拼(树, x, y, z):
    n = 树.nodes.new('ShaderNodeCombineXYZ')
    for i, v in enumerate((x, y, z)):
        if isinstance(v, 式): 树.links.new(v.口, n.inputs[i])
        else: n.inputs[i].default_value = v
    return 式(树, n.outputs[0], True)


def _节(树, 类, 出=0, 向=False, 入=None, **属):
    n = 树.nodes.new(类)
    for k, v in 属.items(): setattr(n, k, v)
    for k, v in (入 or {}).items():
        if isinstance(v, 式): 树.links.new(v.口, n.inputs[k])
        else: n.inputs[k].default_value = v
    return 式(树, n.outputs[出], 向)


def _新材质(名):
    m = bpy.data.materials.new(名); m.use_nodes = True; m.node_tree.nodes.clear()
    return m, m.node_tree


def _读图(路, 色彩='Non-Color', 包='REPEAT'):
    im = bpy.data.images.load(os.path.abspath(路), check_existing=True); im.colorspace_settings.name = 色彩
    return im


def _洇墨(图路, 种子=0):
    """字图（透明底，或白底黑字）变成墨：芯是实的，边上顺着纸丝洇开一点。存成灰度图。"""
    import cv2
    出 = os.path.join(缓存, '墨-' + os.path.splitext(os.path.basename(图路))[0] + '.png')
    if os.path.exists(出) and os.path.getmtime(出) > os.path.getmtime(图路): return 出
    os.makedirs(缓存, exist_ok=True)
    g = cv2.imdecode(np.fromfile(图路, np.uint8), cv2.IMREAD_UNCHANGED).astype(np.float32)
    g /= 65535 if g.max() > 255 else 255
    a = g[..., 3] if g.ndim == 3 and g.shape[2] == 4 else 1 - (g if g.ndim == 2 else g.mean(-1))
    rng = np.random.default_rng(种子); k = max(a.shape) / 1024
    a = np.pad(a, int(12 * k))
    毛 = cv2.GaussianBlur(rng.standard_normal(a.shape).astype(np.float32), (0, 0), 1.3 * k + .3); 毛 /= 毛.std()
    团 = cv2.GaussianBlur(rng.standard_normal(a.shape).astype(np.float32), (0, 0), 14 * k); 团 /= 团.std()
    芯 = np.clip((cv2.GaussianBlur(a, (0, 0), 1.2 * k) + .07 * 毛 - .38) / .30, 0, 1)
    晕 = np.clip(cv2.GaussianBlur(a, (0, 0), 4.5 * k) * (1 + .30 * 毛 + .25 * 团), 0, 1) ** 1.3
    墨 = np.clip(芯 * (.86 + .09 * 团).clip(.6, 1) + .30 * 晕 * (1 - 芯), 0, 1)
    ok, b = cv2.imencode('.png', (墨 * 65535).astype(np.uint16)); b.tofile(出)
    return 出


def 纸材质(纸图, 墨图=None, 字宽=.115, 字心=.235):
    """灯纸。火的位置、光强、点亮到多高，从物体的自定义属性里读，所以很多盏可以共用一个材质。
    字宽、字心：字图的宽度和正中离下口多远（沿纸走，米）。"""
    m, t = _新材质('灯纸'); m.use_nodes = True
    属 = lambda 名, 向=False: _节(t, 'ShaderNodeAttribute', 1 if 向 else 2, 向, attribute_type='OBJECT', attribute_name=名)
    UV = lambda 名: _节(t, 'ShaderNodeUVMap', 0, True, uv_map=名)
    火位, 火强, 亮到, 偏 = 属('火位', True), 属('火强'), 属('亮到'), 属('纸偏', True)
    # 纸纹
    图 = _节(t, 'ShaderNodeTexImage', 0, True, {'Vector': UV('纸') + 偏}, image=_读图(纸图), interpolation='Cubic')
    厚, 凹, 屑 = 图.拆(); 厚 = 厚 * 2.5
    内 = _节(t, 'ShaderNodeAttribute', 0, True, attribute_type='GEOMETRY', attribute_name='内光')
    缝距 = _节(t, 'ShaderNodeAttribute', 3, attribute_type='GEOMETRY', attribute_name='内光')
    _, 竖, _ = UV('整').拆()
    # 拼缝：两层纸叠着，一条窄窄的深带，边上不太齐
    毛边 = (厚 - 1) * .0004
    叠 = 1 - (缝距 + 毛边).缓(.0029, .0033)
    底折 = 1 - (竖 + (厚 - 1) * .001).缓(.0245, .0265)            # 下口卷在竹圈上，也是两层
    层 = 1 + (叠 * .72).大(底折 * .72)
    高低 = 凹 + 叠 * .06 + 底折 * .05
    bn = t.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = .7; bn.inputs['Distance'].default_value = .004
    t.links.new(高低.口, bn.inputs['Height'])
    法世 = 式(t, bn.outputs[0], True)
    法 = _节(t, 'ShaderNodeVectorTransform', 0, True, {'Vector': 法世}, vector_type='NORMAL', convert_from='WORLD', convert_to='OBJECT').单位()
    P = _节(t, 'ShaderNodeTexCoord', 3, True)
    背 = _节(t, 'ShaderNodeNewGeometry', 6)
    # 法线总朝着看的人。看外面时光从背后来，看里面时光从前面来，取绝对值就都对
    v = 火位 - P; D = v.长()
    直 = v.单位().点乘(法).绝对() / (D * D + .0006)
    Eb = 内 * .8 + 直 * 1.15
    前沿 = _节(t, 'ShaderNodeMapRange', 0, False, {0: 竖, 1: 亮到 - .42, 2: 亮到 + .10, 3: 1.0, 4: 0.0}, interpolation_type='SMOOTHSTEP')
    E = Eb * tuple(火色) * 火强 * 前沿
    # 斜着看纸，光走的路更长，更暗更红，灯的边就转红
    看 = _节(t, 'ShaderNodeNewGeometry', 4, True)
    看 = _节(t, 'ShaderNodeVectorTransform', 0, True, {'Vector': 看}, vector_type='VECTOR', convert_from='WORLD', convert_to='OBJECT').单位()
    几 = _节(t, 'ShaderNodeNewGeometry', 1, True)
    几 = _节(t, 'ShaderNodeVectorTransform', 0, True, {'Vector': 几}, vector_type='NORMAL', convert_from='WORLD', convert_to='OBJECT').单位()
    斜 = 1 - 几.点乘(看).绝对()
    路 = 1 + 斜 ** 2.4 * 1.35
    墨 = None
    if 墨图:
        im = _读图(墨图); 比 = im.size[1] / im.size[0]
        uv = UV('字') * (1 / 字宽, 1 / (字宽 * 比), 1) + (.5, .5 - 字心 / (字宽 * 比), 0)
        墨 = _节(t, 'ShaderNodeTexImage', 0, True, {'Vector': uv}, image=im, extension='CLIP', interpolation='Cubic').拆()[0]
    # 丝比毡更挡光，拉开一点反差
    浓 = (1 + (厚 - 1) * 1.25).大(.25) * 层 * 路 + 屑 * 1.6
    if 墨: 浓 = 浓 + 墨 * (3.6 + 厚 * .8)
    透 = (浓 * tuple(-透色)).指数()
    # 纸不是全散的，有一小股光直着穿过来，所以看得见里面软软的火苗
    到 = (火位 - P).点乘(看 * -1)
    Q = P + 看 * -1 * 到 - 火位
    qx, qy, qz = Q.拆()
    火高 = 属('火高')
    h = (qx * qx + qy * qy) ** .5
    y = qz / 火高                                               # 火心处 0，上下约 ±0.5
    肥 = (.0082 + .0045 * (y * -1 + .5).缓(0, 1.1)) * 1
    影 = ((h / 肥) ** 2 * -1).指数() * y.缓(-.85, -.35) * (1 - y.缓(.05, 1.05))
    晕 = ((h * h + qz * qz * .55) * (-1 / .034 ** 2)).指数()
    直穿 = (影 * 3.2 + 晕 * .42) * 属('火强') * 前沿 / (到 * 0 + 1)
    直穿 = 直穿 * tuple(火色 * np.array([1, 1.15, 1.35])) * 28
    外 = (E * (1 / math.pi) + 直穿) * 透
    里 = E * tuple(反色 / math.pi)
    发 = 外 + (里 - 外) * 背
    em = t.nodes.new('ShaderNodeEmission'); t.links.new(发.口, em.inputs['Color'])
    # 外面来的光（月光、别的灯、手上反过来的光）按真材质走：一半反、一半透
    面色 = (厚 - 1) * .10 * tuple(np.ones(3)) + (.74, .69, .60)
    面色 = 面色 - 屑 * .3 * tuple(np.ones(3))
    if 墨: 面色 = 面色 * (1 - 墨 * .93)
    d = t.nodes.new('ShaderNodeBsdfDiffuse'); tr = t.nodes.new('ShaderNodeBsdfTranslucent')
    外光 = 属('外光')
    t.links.new((面色 * 外光).口, d.inputs[0]); t.links.new(((浓 * tuple(-透色 * .4)).指数() * 外光).口, tr.inputs[0])
    for x in (d, tr): t.links.new(bn.outputs[0], x.inputs['Normal'])
    mx = t.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .48
    t.links.new(d.outputs[0], mx.inputs[1]); t.links.new(tr.outputs[0], mx.inputs[2])
    ad = t.nodes.new('ShaderNodeAddShader'); t.links.new(mx.outputs[0], ad.inputs[0]); t.links.new(em.outputs[0], ad.inputs[1])
    # 漫反射光线看过来时换成一张素纸，不发光。照亮别人已经交给代理光，别算两遍，也省得白算纸纹
    素d, 素t, 素 = t.nodes.new('ShaderNodeBsdfDiffuse'), t.nodes.new('ShaderNodeBsdfTranslucent'), t.nodes.new('ShaderNodeMixShader')
    素d.inputs[0].default_value = (.74, .69, .60, 1); 素t.inputs[0].default_value = (.82, .73, .58, 1); 素.inputs[0].default_value = .48
    t.links.new(素d.outputs[0], 素.inputs[1]); t.links.new(素t.outputs[0], 素.inputs[2])
    选 = t.nodes.new('ShaderNodeMixShader'); t.links.new(t.nodes.new('ShaderNodeLightPath').outputs['Is Diffuse Ray'], 选.inputs[0])
    省 = t.nodes.new('ShaderNodeMixShader')                     # 外光=0 时整段跳过，快三倍
    t.links.new((外光 * 1e6).小(1).口, 省.inputs[0]); t.links.new(em.outputs[0], 省.inputs[1]); t.links.new(ad.outputs[0], 省.inputs[2])
    t.links.new(省.outputs[0], 选.inputs[1]); t.links.new(素.outputs[0], 选.inputs[2])
    o = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(选.outputs[0], o.inputs[0])
    m.cycles.emission_sampling = 'NONE'
    return m



# 「满天的灯」专用：几万盏灯共用一个材质，每盏的火、纸纹、字都从实例属性里取
def 群灯纸(纸图, 墨图, 格数, 字宽=.150, 字高=.170, 字心=.185):
    """灯纸。火的位置、光强、点亮到多高，从物体的自定义属性里读，所以很多盏可以共用一个材质。
    字宽、字心：字图的宽度和正中离下口多远（沿纸走，米）。"""
    m, t = _新材质('群灯纸'); m.use_nodes = True
    属 = lambda 名, 向=False: _节(t, 'ShaderNodeAttribute', 1 if 向 else 2, 向, attribute_type='INSTANCER', attribute_name=名)
    UV = lambda 名: _节(t, 'ShaderNodeUVMap', 0, True, uv_map=名)
    火位, 火强, 亮到, 偏 = 属('火位', True), 属('火强'), 属('亮到'), 属('纸偏', True)
    # 纸纹
    图 = _节(t, 'ShaderNodeTexImage', 0, True, {'Vector': UV('纸') + 偏}, image=_读图(纸图), interpolation='Cubic')
    厚, 凹, 屑 = 图.拆(); 厚 = 厚 * 2.5
    内 = _节(t, 'ShaderNodeAttribute', 0, True, attribute_type='GEOMETRY', attribute_name='内光')
    缝距 = _节(t, 'ShaderNodeAttribute', 3, attribute_type='GEOMETRY', attribute_name='内光')
    _, 竖, _ = UV('整').拆()
    # 拼缝：两层纸叠着，一条窄窄的深带，边上不太齐
    毛边 = (厚 - 1) * .0004
    叠 = 1 - (缝距 + 毛边).缓(.0029, .0033)
    底折 = 1 - (竖 + (厚 - 1) * .001).缓(.0245, .0265)            # 下口卷在竹圈上，也是两层
    层 = 1 + (叠 * .72).大(底折 * .72)
    高低 = 凹 + 叠 * .06 + 底折 * .05
    bn = t.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = .7; bn.inputs['Distance'].default_value = .004
    t.links.new(高低.口, bn.inputs['Height'])
    法世 = 式(t, bn.outputs[0], True)
    法 = _节(t, 'ShaderNodeVectorTransform', 0, True, {'Vector': 法世}, vector_type='NORMAL', convert_from='WORLD', convert_to='OBJECT').单位()
    P = _节(t, 'ShaderNodeTexCoord', 3, True)
    背 = _节(t, 'ShaderNodeNewGeometry', 6)
    # 法线总朝着看的人。看外面时光从背后来，看里面时光从前面来，取绝对值就都对
    v = 火位 - P; D = v.长()
    直 = v.单位().点乘(法).绝对() / (D * D + .0006)
    Eb = 内 * .8 + 直 * 1.15
    前沿 = _节(t, 'ShaderNodeMapRange', 0, False, {0: 竖, 1: 亮到 - .42, 2: 亮到 + .10, 3: 1.0, 4: 0.0}, interpolation_type='SMOOTHSTEP')
    E = Eb * tuple(火色) * 火强 * 前沿
    # 斜着看纸，光走的路更长，更暗更红，灯的边就转红
    看 = _节(t, 'ShaderNodeNewGeometry', 4, True)
    看 = _节(t, 'ShaderNodeVectorTransform', 0, True, {'Vector': 看}, vector_type='VECTOR', convert_from='WORLD', convert_to='OBJECT').单位()
    几 = _节(t, 'ShaderNodeNewGeometry', 1, True)
    几 = _节(t, 'ShaderNodeVectorTransform', 0, True, {'Vector': 几}, vector_type='NORMAL', convert_from='WORLD', convert_to='OBJECT').单位()
    斜 = 1 - 几.点乘(看).绝对()
    路 = 1 + 斜 ** 2.4 * 1.35
    墨 = None
    if 墨图:
        im = _读图(墨图)                        # 所有愿望拼在一张大图上，每盏灯只取自己那一格
        格 = 属('字格', True); gx, gy, 显 = 格.拆()
        ux, uy, _ = UV('字').拆()
        ux = ux * (1 / 字宽) + .5; uy = uy * (1 / 字高) + (.5 - 字心 / 字高)
        框 = ux.缓(0, .01) * (1 - ux.缓(.99, 1)) * uy.缓(0, .01) * (1 - uy.缓(.99, 1))
        夹 = lambda x: x.大(.004).小(.996)
        uv = 拼(t, (夹(ux) + gx) / 格数, (夹(uy) + gy) / 格数, 0)
        墨 = _节(t, 'ShaderNodeTexImage', 0, True, {'Vector': uv}, image=im, extension='EXTEND', interpolation='Linear').拆()[0] * 框 * 显
    # 丝比毡更挡光，拉开一点反差
    浓 = (1 + (厚 - 1) * 1.25).大(.25) * 层 * 路 + 屑 * 1.6
    if 墨: 浓 = 浓 + 墨 * (3.6 + 厚 * .8)
    透 = (浓 * tuple(-透色)).指数()
    # 纸不是全散的，有一小股光直着穿过来，所以看得见里面软软的火苗
    到 = (火位 - P).点乘(看 * -1)
    Q = P + 看 * -1 * 到 - 火位
    qx, qy, qz = Q.拆()
    火高 = 属('火高')
    h = (qx * qx + qy * qy) ** .5
    y = qz / 火高                                               # 火心处 0，上下约 ±0.5
    肥 = (.0082 + .0045 * (y * -1 + .5).缓(0, 1.1)) * 1
    影 = ((h / 肥) ** 2 * -1).指数() * y.缓(-.85, -.35) * (1 - y.缓(.05, 1.05))
    晕 = ((h * h + qz * qz * .55) * (-1 / .034 ** 2)).指数()
    直穿 = (影 * 3.2 + 晕 * .42) * 属('火强') * 前沿 / (到 * 0 + 1)
    直穿 = 直穿 * tuple(火色 * np.array([1, 1.15, 1.35])) * 28
    外 = (E * (1 / math.pi) + 直穿) * 透
    里 = E * tuple(反色 / math.pi)
    发 = 外 + (里 - 外) * 背
    em = t.nodes.new('ShaderNodeEmission'); t.links.new(发.口, em.inputs['Color'])
    # 外面来的光（月光、别的灯、手上反过来的光）按真材质走：一半反、一半透
    面色 = (厚 - 1) * .10 * tuple(np.ones(3)) + (.74, .69, .60)
    面色 = 面色 - 屑 * .3 * tuple(np.ones(3))
    if 墨: 面色 = 面色 * (1 - 墨 * .93)
    d = t.nodes.new('ShaderNodeBsdfDiffuse'); tr = t.nodes.new('ShaderNodeBsdfTranslucent')
    外光 = 属('外光')
    t.links.new((面色 * 外光).口, d.inputs[0]); t.links.new(((浓 * tuple(-透色 * .4)).指数() * 外光).口, tr.inputs[0])
    for x in (d, tr): t.links.new(bn.outputs[0], x.inputs['Normal'])
    mx = t.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .48
    t.links.new(d.outputs[0], mx.inputs[1]); t.links.new(tr.outputs[0], mx.inputs[2])
    ad = t.nodes.new('ShaderNodeAddShader'); t.links.new(mx.outputs[0], ad.inputs[0]); t.links.new(em.outputs[0], ad.inputs[1])
    # 漫反射光线看过来时换成一张素纸，不发光。照亮别人已经交给代理光，别算两遍，也省得白算纸纹
    素d, 素t, 素 = t.nodes.new('ShaderNodeBsdfDiffuse'), t.nodes.new('ShaderNodeBsdfTranslucent'), t.nodes.new('ShaderNodeMixShader')
    素d.inputs[0].default_value = (.74, .69, .60, 1); 素t.inputs[0].default_value = (.82, .73, .58, 1); 素.inputs[0].default_value = .48
    t.links.new(素d.outputs[0], 素.inputs[1]); t.links.new(素t.outputs[0], 素.inputs[2])
    选 = t.nodes.new('ShaderNodeMixShader'); t.links.new(t.nodes.new('ShaderNodeLightPath').outputs['Is Diffuse Ray'], 选.inputs[0])
    省 = t.nodes.new('ShaderNodeMixShader')                     # 外光=0 时整段跳过，快三倍
    t.links.new((外光 * 1e6).小(1).口, 省.inputs[0]); t.links.new(em.outputs[0], 省.inputs[1]); t.links.new(ad.outputs[0], 省.inputs[2])
    t.links.new(省.outputs[0], 选.inputs[1]); t.links.new(素.outputs[0], 选.inputs[2])
    o = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(选.outputs[0], o.inputs[0])
    m.cycles.emission_sampling = 'NONE'
    return m


def _火材质():
    """火苗：越靠中间越厚越亮，边是软的。根上蓝，肚子黄白，尖上橙。"""
    m, t = _新材质('火苗')
    w = t.nodes.new('ShaderNodeLayerWeight'); w.inputs[0].default_value = .5
    面 = 1 - 式(t, w.outputs['Facing'])
    h = _节(t, 'ShaderNodeAttribute', 2, attribute_type='GEOMETRY', attribute_name='火上')
    r = t.nodes.new('ShaderNodeValToRGB'); t.links.new(h.口, r.inputs[0]); e = r.color_ramp.elements
    点 = [(0, (.03, .07, .30)), (.10, (.05, .07, .20)), (.24, (.55, .20, .04)), (.42, (1.0, .50, .13)), (.70, (1.0, .52, .15)), (1, (.9, .26, .04))]
    while len(e) < len(点): e.new(.5)
    for q, (p, c) in zip(e, 点): q.position = p; q.color = (*c, 1)
    色 = 式(t, r.outputs[0], True)
    强 = _节(t, 'ShaderNodeAttribute', 2, attribute_type='OBJECT', attribute_name='火亮')
    em = t.nodes.new('ShaderNodeEmission'); t.links.new((色 * (面 ** 1.7) * 强).口, em.inputs[0])
    tp = t.nodes.new('ShaderNodeBsdfTransparent'); ad = t.nodes.new('ShaderNodeAddShader')
    o = t.nodes.new('ShaderNodeOutputMaterial')
    t.links.new(em.outputs[0], ad.inputs[0]); t.links.new(tp.outputs[0], ad.inputs[1]); t.links.new(ad.outputs[0], o.inputs[0])
    m.cycles.emission_sampling = 'NONE'
    return m


def _实材质(名, 色, 糙=.5, 透蜡=0, 金属=0):
    m, t = _新材质(名)
    b = t.nodes.new('ShaderNodeBsdfPrincipled'); o = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(b.outputs[0], o.inputs[0])
    b.inputs['Base Color'].default_value = (*色, 1); b.inputs['Roughness'].default_value = 糙; b.inputs['Metallic'].default_value = 金属
    if 透蜡:
        b.inputs['Subsurface Weight'].default_value = 透蜡; b.inputs['Subsurface Radius'].default_value = (1, .5, .25); b.inputs['Subsurface Scale'].default_value = .006
    return m, t, b


def _竹材质():
    m, t, b = _实材质('竹圈', (.42, .27, .12), .45)
    n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 60; n.inputs['Detail'].default_value = 5
    r = t.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (.23, .13, .05, 1); r.color_ramp.elements[1].color = (.55, .38, .18, 1)
    t.links.new(n.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], b.inputs['Base Color'])
    return m


# ---------- 骨架 ----------
def _管(点, 粗, 圈=10, 合=False):
    """沿一串点拉出一根管子"""
    点 = np.asarray(点, float); n = len(点)
    切 = np.roll(点, -1, 0) - np.roll(点, 1, 0) if 合 else np.gradient(点, axis=0)
    切 /= np.linalg.norm(切, axis=1, keepdims=True)
    上 = np.array([0, 0, 1.0]); 侧 = np.cross(切, 上); 侧 /= np.linalg.norm(侧, axis=1, keepdims=True); 上 = np.cross(侧, 切)
    b = np.linspace(0, 2 * math.pi, 圈, endpoint=False)
    粗 = np.broadcast_to(粗, n)[:, None, None]
    P = 点[:, None] + 粗 * (侧[:, None] * np.cos(b)[None, :, None] + 上[:, None] * np.sin(b)[None, :, None])
    i, j = np.meshgrid(np.arange(n if 合 else n - 1), np.arange(圈), indexing='ij')
    k, i2 = (j + 1) % 圈, (i + 1) % n
    return P.reshape(-1, 3), np.stack([i * 圈 + j, i * 圈 + k, i2 * 圈 + k, i2 * 圈 + j], -1).reshape(-1, 4)


def _合(*件):
    P, F, n = [], [], 0
    for p, f in 件: P.append(p); F.append(f + n); n += len(p)
    return np.concatenate(P), np.concatenate(F)


def _火形(帧, 种子, 大, 风=(0, 0)):
    """这一帧火苗的顶点、火心位置、亮度。只由帧号算出，120 帧接上。"""
    rng = np.random.default_rng(种子 * 104729 + 11)
    t = 2 * math.pi * (帧 % 周期) / 周期
    def 抖(谐, 力):
        相 = rng.uniform(0, 6.28, len(谐)); 量 = rng.uniform(.5, 1, len(谐)) * np.array(力)
        return float((量 * np.sin(np.array(谐) * t + 相)).sum())
    摆x, 摆y = 抖((2, 5, 9, 14), (.4, .5, .35, .22)), 抖((3, 4, 8, 13), (.4, .5, .35, .22))
    跳 = 抖((2, 7, 11, 17, 23), (.28, .38, .34, .30, .22))
    亮 = 1 + .055 * 跳 + .03 * 抖((1, 3, 6), (.6, .6, .5))
    高 = .050 * 大 * (1 + .085 * 跳)
    肥 = .0092 * (.35 + .65 * 大) * (1 - .035 * 跳)
    风 = np.asarray(风, float)
    n, m = 28, 20
    h = np.linspace(0, 1, n); a = np.linspace(0, 2 * math.pi, m, endpoint=False)
    # 水滴形：根收一点，肚子在三成高，尖拉长
    w = 肥 * (h + .02) ** .48 * (1 - h) ** .82 * 1.95
    弯x = (.0030 * 摆x + 风[0]) * 大 * h ** 1.7 + .0009 * 大 * np.sin(h * 5 - t * 6) * h
    弯y = (.0030 * 摆y + 风[1]) * 大 * h ** 1.7
    P = np.stack([弯x[:, None] + w[:, None] * np.cos(a), 弯y[:, None] + w[:, None] * np.sin(a), np.broadcast_to((蜡顶 + .004 + h * 高)[:, None], (n, m))], -1)
    k = n // 2
    心 = (弯x[k], 弯y[k], 蜡顶 + .004 + 高 * .5)
    return P.reshape(-1, 3), 心, 亮, 高, np.repeat(h, m)


class 盏灯:
    def __init__(s, 根, 纸, 火, 光, 代理, 流, 种子, 高): s.根, s.纸, s.火, s.光, s.代理, s.流, s.种子, s.高 = 根, 纸, 火, 光, 代理, 流, 种子, 高

    def 到帧(s, 帧, 点着=1.0, 亮=1.0, 风=(0, 0), 外光=None):
        """摆到这一帧。点着：0 没火，0.15 火刚起只照亮下沿，1 亮透。亮：整盏明暗。风：火尖往哪边倒（米）。
        外光：纸面理不理会月光、手的反光（0–1）。不给就自动，亮透后自己的光盖过一切，淡到 0，渲得快。"""
        点着 = float(min(1, max(0, 点着))); 有 = 点着 > 0
        大 = .30 + .70 * min(1, 点着 / .55) ** .7 if 有 else .01
        P, 心, 抖, 火高, _ = _火形(帧, s.种子, 大, 风)
        s.火.data.vertices.foreach_set('co', P.astype(np.float32).ravel()); s.火.data.update()
        强 = 点着 ** 1.35 * 抖 * 亮 * (s.高 / .32) ** 2
        s.纸['火位'] = [float(x) for x in 心]; s.纸['火强'] = 火强度 * 强; s.纸['火高'] = max(.01, 火高)
        s.纸['外光'] = float(np.clip((.95 - 点着) / .25, 0, 1)) if 外光 is None else float(外光)
        s.纸['亮到'] = .22 + 1.55 * 点着 ** .8
        s.火['火亮'] = 9.0 * 亮 * (.55 + .45 * 点着) * 抖 if 有 else 0.0
        for o in (s.纸, s.火): o.update_tag()
        for o in (s.火, s.光, *s.代理): o.hide_render = not 有
        s.光.location = 心; s.光.data.energy = 4 * math.pi * 火强度 * 强 * 1.0
        for k, o in enumerate(s.代理):
            份 = float(np.clip((s.纸['亮到'] + .10 - (k + .5) / len(s.代理)) / .52, 0, 1))
            o.data.energy = float(s.流[k].max()) * 火强度 * 强 * 份 ** 2 * (3 - 2 * 份)

    def 藏(s, 藏=True):
        for o in s.根.children_recursive: o.hide_render = 藏


_共用 = {}


def 造灯(名='灯', 种子=1, 高=.32, 字图=None, 精细=1.0, 代理数=4, 集合=None, 字宽=.115, 字心=.235, 纸宽=4096):
    集合 = 集合 or bpy.context.scene.collection
    if _共用.get('场') != bpy.context.scene.as_pointer() or not _共用.get('纸材质'): _共用.clear(); _共用['场'] = bpy.context.scene.as_pointer()
    def 用(k, f):
        if k not in _共用: _共用[k] = f()
        return _共用[k]
    纸图 = 造纸(1, 纸宽)
    白 = 用('纸材质', lambda: 纸材质(纸图))
    根 = bpy.data.objects.new(名, None); 集合.objects.link(根); 根.empty_display_size = .1
    def 加(n, d, m=None):
        o = bpy.data.objects.new(f'{名}-{n}', d); 集合.objects.link(o); o.parent = 根
        if m: d.materials.append(m)
        return o
    纸 = 加('纸', _纸网格(种子, 高, 精细), 纸材质(纸图, _洇墨(字图, 种子), 字宽, 字心) if 字图 else 白)
    rng = np.random.default_rng(种子 + 99); 纸['纸偏'] = [float(x) for x in (*rng.uniform(0, 1, 2), 0)]
    # 竹圈、铁丝、蜡
    r0 = .236 * 高 - .0012; g = 高 / .32
    a = np.linspace(0, 2 * math.pi, 120, endpoint=False)
    粗 = .0017 * g * (1 + .10 * np.sin(3 * a + 种子) + .30 * np.exp(-((a - 1.3) / .03) ** 2) + .30 * np.exp(-((a - 4.1) / .03) ** 2))
    圈 = 加('竹圈', _做网格('竹圈', *_管(np.stack([r0 * np.cos(a), r0 * np.sin(a), .0008 + .0008 * np.sin(2 * a + 种子)], -1), 粗, 10, True)), 用('竹', _竹材质))
    丝 = []
    for 角 in (.62, .62 + math.pi / 2):
        x = np.linspace(-1, 1, 60); 垂 = .0055 * (1 - np.abs(x) ** 1.6)
        丝.append(_管(np.stack([x * r0 * math.cos(角), x * r0 * math.sin(角), .0015 + 0 * x + 垂 * .4 + .0004 * np.sin(x * 9 + 角)], -1), .00042 * g, 8))
    铁 = 加('铁丝', _做网格('铁丝', *_合(*丝)), 用('铁', lambda: _实材质('铁丝', (.20, .19, .18), .35, 金属=1)[0]))
    # 蜡：一小块圆角的方蜡，中间一根黑芯
    n, m = 26, 40; v = np.linspace(-math.pi / 2, math.pi / 2, n); b = np.linspace(0, 2 * math.pi, m, endpoint=False)
    幂 = lambda x, p: np.sign(x) * np.abs(x) ** p
    X = .0115 * 幂(np.cos(v), .35)[:, None] * 幂(np.cos(b), .55); Y = .0115 * 幂(np.cos(v), .35)[:, None] * 幂(np.sin(b), .55)
    Zc = np.broadcast_to((.0095 + .0062 * 幂(np.sin(v), .35))[:, None], X.shape) - .0016 * np.exp(-(X ** 2 + Y ** 2) / .004 ** 2) * (v[:, None] > 0)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing='ij'); k = (j + 1) % m
    蜡 = 加('蜡', _做网格('蜡', np.stack([X, Y, Zc], -1).reshape(-1, 3), np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).reshape(-1, 4)),
           用('蜡', lambda: _实材质('蜡', (.80, .66, .46), .38, .8)[0]))
    q = np.linspace(0, 1, 8); 芯 = 加('芯', _做网格('芯', *_管(np.stack([.0012 * q ** 2, 0 * q, .0125 + .0085 * q], -1), .0008, 8)), 用('芯', lambda: _实材质('芯', (.02, .015, .012), .9)[0]))
    # 火苗
    P, 心, _, _, h = _火形(0, 种子, 1)
    n, m = 28, 20; i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing='ij'); k = (j + 1) % m
    me = _做网格('火', P, np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).reshape(-1, 4))
    me.attributes.new('火上', 'FLOAT', 'POINT').data.foreach_set('value', h.astype(np.float32))
    火 = 加('火', me, 用('火', _火材质)); 火.visible_diffuse = False; 火.visible_shadow = False; 火['火亮'] = 9.0
    # 火的真光：照蜡、竹圈，还有从下口漏出去的那束
    li = bpy.data.lights.new('火光', 'POINT'); li.color = tuple(火色); li.shadow_soft_size = .010
    光 = 加('火光', li)
    # 代理光：替纸去照外面
    不照 = bpy.data.collections.new(f'{名}-不照纸')
    for o in (纸, 圈, 铁, 蜡, 芯): 不照.objects.link(o)
    for c in 不照.collection_objects: c.light_linking.link_state = 'EXCLUDE'
    ss, 反, E, rr = _内光(高)
    T = np.exp(-透色 * 1.12)
    流量 = ((反 * .8 + E[:, None] * 1.15) * 火色 * T) * (2 * math.pi * rr * np.gradient(ss))[:, None]
    只纸 = bpy.data.collections.new(f'{名}-只纸'); 只纸.objects.link(纸); 只纸.collection_objects[0].light_linking.link_state = 'EXCLUDE'
    光.light_linking.receiver_collection = 只纸
    代理, 流 = [], []
    _, zz, _ = 轮廓(高, 80)
    for k in range(代理数):
        取 = (np.arange(80) * 代理数 // 80) == k
        w = 流量[取].sum(1); f = 流量[取].sum(0); 流.append(f)
        li = bpy.data.lights.new('代理光', 'POINT'); li.color = tuple(f / f.max()); li.shadow_soft_size = float((rr[取] * w).sum() / w.sum()) * .72
        o = 加(f'代理{k}', li); o.location = (0, 0, float((zz[取] * w).sum() / w.sum())); 代理.append(o)
        o.visible_glossy = False; o.visible_camera = False
        o.light_linking.receiver_collection = 不照; o.light_linking.blocker_collection = 不照
    光.visible_glossy = False; 光.visible_camera = False
    灯 = 盏灯(根, 纸, 火, 光, 代理, 流, 种子, 高); 灯.到帧(0)
    return 灯
