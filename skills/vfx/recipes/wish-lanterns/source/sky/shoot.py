"""「满天的灯」的底片。python shoot.py [--留言 上画面.json] [--帧 0,60,100-200:5] [--采样 4] [--夹 正式]
已经渲好的帧会跳过，断了再敲一遍就接着渲。底片是线性 EXR，带深度。"""
import argparse, hashlib, json, math, os, sys, time
import numpy as np, bpy
from mathutils import Matrix, Vector
这 = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [这, os.path.join(os.path.dirname(这), 'common')]
import paths
from turns import 排队
import play as X, paper_lantern as 纸灯, valley as 谷, handwriting as 写字
像素下限 = 4.6        # 远处的灯至少画这么高，再小就会一闪一闪；画大了多少，亮度就减多少

def 帧表(s):
    r = []
    for x in s.split(','):
        if '-' in x: a, b = x.split('-'); b, k = (b.split(':') + ['1'])[:2]; r += range(int(a), int(b) + 1, int(k))
        else: r.append(int(x))
    return r

def 后山():
    """山谷的地形只做了镜头前那一片扇面。退远以后两边和身后也看得到，补一张，边上和扇面接平。"""
    import terrain as G
    from numba import njit
    q = np.load(谷.D + '/地形.npz'); 半径 = np.hypot(q['xs'][:, 0], q['ys'][:, 0] + 170).astype(float); 左, 右 = q['zs'][:, 0].astype(float), q['zs'][:, -1].astype(float); 角 = math.radians(37)
    xs, ys = np.meshgrid(np.linspace(-8000, 8000, 900), np.linspace(-5200, 9500, 900))
    @njit
    def 铺(xs, ys, 半径, 左, 右):
        z = np.zeros_like(xs)
        for i in range(xs.shape[0]):
            for j in range(xs.shape[1]):
                x, y = xs[i, j], ys[i, j]; r = np.hypot(x, y + 170); θ = np.arctan2(x, y + 170)
                dx = x + (60 * G.叠(x / 700., y / 700., 5, 3) - 60 * np.sin(y / 520.)) * min(abs(y + 170) / 600., 1.); e = max(abs(dx) - 70 - .06 * abs(y), 0.)
                h = 260 * (1 - np.exp(-e / 620)) * (.35 + 1.05 * G.脊(x / 1300 + 3.1, y / 1300 + 7.7, 40, 7)) + 22 * (G.叠(x / 160., y / 160., 70, 4) + .35) * min(e / 120, 1.)
                own = h * min(max(-y - 60, 0.) / 300, 1.) if y < 0 else h * min(y / 260, 1.)
                own = own * min(e / 60, 1.) - 1.5
                边 = np.interp(r, 半径, 左 if x < 0 else 右); 差 = (abs(θ) - 角) * r                        # 离扇面边多少米，负的在里面
                if abs(θ) > 1.4: 差 = max(差, 300.)
                if 差 < 0 and r > 150: z[i, j] = 边 - 1 - min(max(-差 - 20, 0.) * 3, 边 + 60.)
                else: w = np.exp(-max(差, 0.) / 420) if r > 135 else 0.; z[i, j] = (边 - .6) * w + own * (1 - w) - (4 * max(1 - 差 / 50, 0.) if r > 135 else 0.)
        return z
    Z = 铺(xs, ys, 半径, 左, 右); 谷.网('后山', *谷.格(xs, ys, Z), bpy.data.materials['雪'])
    # 两张雪地的接缝上再盖一条顺滑的雪，从扇面边上原样接出去，八十米外埋进后山里，不然退远了看得见一道黑缝
    from scipy.ndimage import map_coordinates as 取
    for 边, 向 in ((0, -1), (-1, 1)):
        行 = 半径 > 140; X0, Y0, Z0 = (q[k][行, 边].astype(float) for k in ('xs', 'ys', 'zs')); t = np.linspace(0, 1, 12)[None]; X1 = X0[:, None] + 向 * math.cos(角) * 80 * t; Y1 = Y0[:, None] - math.sin(角) * 80 * t
        山 = 取(Z, [(Y1 + 5200) / 14700 * 899, (X1 + 8000) / 16000 * 899], order=1); w = t * t * (3 - 2 * t); 谷.网(f'接缝{边}', *谷.格(X1, Y1, Z0[:, None] * (1 - w) + (山 - 2 * t) * w), bpy.data.materials['雪'])
    # 这一片也得有林子，不然中间一块有树、两边光秃秃，看得出是拼的
    from scipy.ndimage import map_coordinates
    r = np.random.default_rng(5); n = 110000; x, y = r.uniform(-1700, 1700, n), r.uniform(-1250, 3200, n); 林 = np.array([G.叠(a / 260., b / 260., 11, 4) for a, b in zip(x, y)]); 地 = lambda x, y: map_coordinates(Z, [(y + 5200) / 14700 * 899, (x + 8000) / 16000 * 899], order=1)
    h = 地(x, y); 坡 = np.hypot(地(x + 12, y) - h, 地(x, y + 12) - h) / 12; 行 = ((np.abs(np.arctan2(x, y + 170)) > 角 + .01) | (y < -170)) & (林 > np.quantile(林, .35)) & (坡 < .75) & (h > 1.5) & (np.abs(x) > 75) & (h < 230); x, y, h = x[行], y[行], h[行]
    o = 谷.网('外林点', np.stack([x, y, h - .4], 1), np.zeros((0, 4), int)); me = o.data; 大 = q['树'][:, 3]
    for k, a in (('大', r.choice(大, len(x)) * 1.15), ('转', r.uniform(0, 6.28, len(x)))): me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', a.astype(np.float32))
    me.attributes.new('号', 'INT', 'POINT').data.foreach_set('value', r.integers(0, 3, len(x)).astype(np.int32)); o.modifiers.new('林', 'NODES').node_group = bpy.data.node_groups['远林']; print('外林', len(x), '棵，扇面里', len(q['树']), flush=True)


class 台:
    def __init__(s, 戏, 采样, 夹):
        s.戏 = 戏; s.场 = sc = 谷.起(X.W, 采样); c = sc.cycles; c.max_bounces = 2; c.diffuse_bounces = 1; c.glossy_bounces = 1; c.transparent_max_bounces = 4; c.adaptive_threshold = .04; c.sample_clamp_indirect = 2.; c.denoising_quality = 'BALANCED'; c.denoising_prefilter = 'FAST'
        i = sc.render.image_settings; i.color_depth = '16'; i.exr_codec = 'ZIP'
        s.水, _ = 谷.建山谷(); 后山(); 
        谷.网('远水', [(-900, -5200, -.03), (900, -5200, -.03), (900, -185, -.03), (-900, -185, -.03)], [(0, 1, 2, 3)], s.水)
        谷.网('冰', [(-900, -5200, .06), (900, -5200, .06), (900, 60, .06), (-900, 60, .06)], [(0, 1, 2, 3)], bpy.data.materials['雪'])      # 退远那一幕湖面落满雪，不然是一块看不懂的黑
        s.写字(夹); s.建灯()
        s.光 = []
        k = min(14, 戏.N); 心 = 戏.天[1:][np.linspace(0, 戏.N - 1, k).astype(int)].copy()
        for _ in range(12):
            归 = ((戏.天[1:, None] - 心[None]) ** 2).sum(2).argmin(1)
            for j in range(k):
                if (归 == j).any(): 心[j] = 戏.天[1:][归 == j].mean(0)
        s.归 = 归
        for j in range(k): o = 谷.灯光(f'群光{j}', 'POINT', 0, (1, .46, .15), 大=3.); o.visible_glossy = False; o.visible_camera = False; s.光.append(o)
        s.头光 = [谷.灯光(f'头光{j}', 'POINT', 0, (1, .46, .15), 大=.3) for j in range(3)]
        for o in s.头光: o.visible_glossy = False; o.visible_camera = False

    def 写字(s, 夹):
        """看看谁会飞到镜头近前，给最大的 255 盏写上自己的字"""
        戏 = s.戏; 最 = np.zeros(戏.N + 1)
        for f in range(X.幕[1], X.幕[3] + 40, 8):
            p = 戏.灯(f)[0]; m = 戏.机(f); q = (p - m['位']) @ m['R']; z = np.maximum(-q[:, 2], .1); fp = m['焦'] / 36 * X.W
            见 = (-q[:, 2] > .3) & (abs(q[:, 0] / z * fp) < X.W * .55) & (abs(q[:, 1] / z * fp) < X.H * .6); 最 = np.maximum(最, 见 * 戏.大 * fp / z)
        最[戏.主] = 1e9; 最[0] = 0; 序 = [i for i in np.argsort(-最)[:写字.格数 ** 2 - 1] if 最[i] > 0]
        s.末 = 末 = 末句(戏.测试); s.格 = np.zeros((戏.N + 1, 3), 'f4')
        for n, i in enumerate(序, 1): s.格[i] = (n % 写字.格数, n // 写字.格数, 1)
        s.字图 = f'{夹}/字.png'
        with 排队(): 写字.拼大图([(末, 1, None)] + [(戏.句[i - 1], int(i), 戏.料[i - 1].get('可用字体')) for i in 序], s.字图)

    def 建灯(s):
        N = s.戏.N; 纸图 = 纸灯.造纸(1, 4096); 料 = 纸灯.群灯纸(纸图, s.字图, 写字.格数, 字宽=.150, 字高=.170, 字心=.178)
        集 = bpy.data.collections.new('灯样'); 竹 = 谷.纯料('竹圈', (.05, .025, .010), .7)
        for i in range(3):
            me = 纸灯._纸网格(i + 2, .32, .30); me.materials.append(料); 集.objects.link(bpy.data.objects.new(f'灯样{i}', me))
        me = bpy.data.meshes.new('灯点'); me.vertices.add(N + 1); s.点 = me; o = bpy.data.objects.new('灯点', me); s.场.collection.objects.link(o)
        r = np.random.default_rng(5); 定 = dict(号=('INT', (np.arange(N + 1) % 3).astype('i4')), 纸偏=('FLOAT_VECTOR', np.c_[r.random((N + 1, 2)), np.zeros(N + 1)].astype('f4')))
        for k, 型 in dict(转='FLOAT_VECTOR', 倍='FLOAT', 火强='FLOAT', 亮到='FLOAT', 火高='FLOAT', 火位='FLOAT_VECTOR', 字格='FLOAT_VECTOR', 外光='FLOAT').items(): me.attributes.new(k, 型, 'POINT')
        for k, (型, 值) in 定.items(): me.attributes.new(k, 型, 'POINT').data.foreach_set('vector' if 型 == 'FLOAT_VECTOR' else 'value', 值.ravel())
        g = bpy.data.node_groups.new('撒灯', 'GeometryNodeTree')
        for a in ('INPUT', 'OUTPUT'): g.interface.new_socket('几何', in_out=a, socket_type='NodeSocketGeometry')
        n, L = g.nodes, g.links; a, u, p, ci = n.new('NodeGroupInput'), n.new('NodeGroupOutput'), n.new('GeometryNodeInstanceOnPoints'), n.new('GeometryNodeCollectionInfo')
        ci.inputs[0].default_value = 集; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True; p.inputs['Pick Instance'].default_value = True
        def 取(k, 型): x = n.new('GeometryNodeInputNamedAttribute'); x.data_type = 型; x.inputs[0].default_value = k; return x.outputs[0]
        留 = n.new('FunctionNodeCompare'); 留.data_type = 'FLOAT'; 留.operation = 'GREATER_THAN'; 留.inputs[1].default_value = 1e-4; L.new(取('倍', 'FLOAT'), 留.inputs[0])
        L.new(a.outputs[0], p.inputs['Points']); L.new(留.outputs[0], p.inputs['Selection']); L.new(ci.outputs[0], p.inputs['Instance']); L.new(取('号', 'INT'), p.inputs['Instance Index']); L.new(取('转', 'FLOAT_VECTOR'), p.inputs['Rotation']); L.new(取('倍', 'FLOAT'), p.inputs['Scale']); L.new(p.outputs[0], u.inputs[0])
        o.modifiers.new('撒', 'NODES').node_group = g; o.visible_shadow = False; o.visible_diffuse = False
        for x in 集.objects: x.visible_shadow = False; x.visible_diffuse = False
        s.灯体 = o

    def 摆(s, f):
        戏 = s.戏; p, 转, 大, 亮 = 戏.灯(f); m = 戏.机(f); fp = m['焦'] / 36 * X.W; w = 2 * np.pi * f / 120
        深 = np.linalg.norm(p - m['位'], axis=1); 真 = 大 * fp / 深; 限 = 像素下限 * float(np.clip((1000 / 戏.N) ** .33, .85, 3.2)); 画 = np.maximum(真, 3 + (限 - 3) * float(X.缓((f - X.幕[3] - 10) / 60)) * (f < X.幕[4])); 大2 = 大 * 画 / 真; 亮2 = 亮 * (真 / 画) ** .35 * (1 + 1.6 * float(X.缓((f - X.幕[3]) / 60)) * (f < X.幕[4]))
        me = s.点; 放 = lambda k, v, n='value': me.attributes[k].data.foreach_set(n, np.asarray(v, 'f4').ravel())
        me.vertices.foreach_set('co', p.astype('f4').ravel()); 放('转', 转, 'vector'); 放('倍', np.where(亮 > .004, 大2 / .32 * np.clip(亮 * 2.5, .05, 1) ** .5, 0)); 放('火强', 纸灯.火强度 * 1.35 * np.maximum(亮2, .25 * (亮 > .004))); 放('亮到', .35 + 1.1 * np.clip(亮, 0, 1))
        a = 戏.相 * 6.283; 放('火高', .055 * (1 + .12 * np.sin(9 * w + a[:, 0]) + .07 * np.sin(17 * w + a[:, 1])))
        放('火位', np.stack([.004 * np.sin(6 * w + a[:, 0]), .004 * np.cos(5 * w + a[:, 1]), .052 + .003 * np.sin(8 * w + a[:, 2])], 1), 'vector')
        格 = s.格.copy(); 格[0] = (0, 0, 戏.字显(f) if s.末 else 0); 放('字格', 格, 'vector'); 放('外光', np.zeros(len(p))); me.update_tag(); s.灯体.update_tag()
        退 = X.幕[3] <= f < X.幕[4]
        for n, 藏 in (('水', 退), ('远水', 退), ('冰', not 退)): bpy.data.objects[n].hide_render = 藏
        成 = 戏.成河(f)
        for j, o in enumerate(s.光):
            if 退 and f >= X.幕[3] + 28:
                # 灯河底下的雪坡被照暖：光放在镜头和河影之间的半空，顺着河排开
                n = len(s.光); q0 = .10 + .72 * (j + .5) / n; u, v = 戏.弯(q0); m0 = 戏.机(f); f0 = m0['焦'] / 36 * X.W; 向 = m0['R'] @ np.array([(u - .5) * X.W / f0, -(v - .5) * X.H / f0, -1])
                远 = min((m0['位'][2] - 15) / max(-向[2], .02), 6500.) * .60; o.location = m0['位'] + 向 * 远; o.data.shadow_soft_size = 30; h = max(o.location[2] - 15, 60); o.data.energy = 14 / n * (1.4 + 6.0 * 成) * h * h * min(1., (戏.N / 1000) ** .3) * (.35 + 1.9 * q0) * float(X.缓((f - X.幕[3] - 28) / 26)); continue
            o.data.shadow_soft_size = 3
            q = s.归 == j; q2 = np.where(q)[0] + 1; b = 亮[q2]
            if b.sum() < .01: o.data.energy = 0; continue
            o.location = (p[q2] * b[:, None]).sum(0) / b.sum(); o.data.energy = 210 * 戏.大 ** 2 * b.sum() ** .72 * .75 * (1 - float(X.缓((f - X.幕[3]) / 27)) * 退)
        for j, o in enumerate(s.头光):
            if j >= len(p): continue
            o.location = p[j] + [0, 0, .4 * 大[j]]; o.data.energy = 150 * 戏.比 ** 2 * 亮[j] * (1 if j == 0 and f >= X.幕[4] else 1 - float(X.缓((f - X.幕[2] + 45) / 45)) if f < X.幕[2] else 0)
        ca = s.场.camera; M = Matrix([[*m['R'][i], m['位'][i]] for i in range(3)] + [[0, 0, 0, 1]]); ca.matrix_world = M; ca.data.lens = m['焦']; ca.data.clip_end = 30000
        末幕 = f >= X.幕[4]; ca.data.dof.use_dof = 末幕
        if 末幕: ca.data.dof.focus_distance = float(np.linalg.norm(戏.零() + [0, 0, .5 * 戏.大] - m['位'])) - .3 * 戏.大; ca.data.dof.aperture_fstop = .45 / 戏.比
        谷.摆水(s.水, f); s.场.frame_set(f)
        return int((亮[1:] > .004).sum())

def 末句(测试):
    return str(paths.设置().get('最后一盏灯上的字') or '').strip() or ('（这行字由你来写）' if 测试 else '')

def 认底片(夹, 留言, 末, 宽):
    """留言改过一个字，旧底片就全挪走重渲。只改了最后那行字，只挪最后一幕。挪走的留在旁边，不删。"""
    记 = f'{夹}/来历.json'; 印 = dict(留言=hashlib.sha1(open(留言, 'rb').read()).hexdigest(), 末=末, 宽=宽)
    旧 = json.load(open(记)) if os.path.exists(记) else None
    if 旧 and 旧 != 印:
        从 = X.幕[4] if {**旧, '末': 末} == 印 else 0; 去 = f"{夹}-旧{time.strftime('%m%d-%H%M%S')}"; os.makedirs(去)
        for 件 in os.listdir(夹):
            if not 从 or (件.endswith('.exr') and 件[:4].isdigit() and int(件[:4]) >= 从): os.replace(f'{夹}/{件}', f'{去}/{件}')
        print(f"{'留言' if not 从 else '最后那行字'}改过，旧底片挪到了 {去}，用不着就删掉", flush=True)
    json.dump(印, open(记, 'w'), ensure_ascii=False)

if __name__ == '__main__':
    q = argparse.ArgumentParser(); q.add_argument('--留言', default=paths.名单); q.add_argument('--帧', default=f'0-{X.总 - 1}'); q.add_argument('--采样', type=int, default=4); q.add_argument('--夹', default='正式'); q.add_argument('--宽', type=int, default=X.W); a = q.parse_args()
    夹 = f'{paths.工作}/满天的灯/{a.夹}'; os.makedirs(夹, exist_ok=True); 戏 = X.戏(a.留言)
    认底片(夹, a.留言, 末句(戏.测试), a.宽)
    要 = [f for f in 帧表(a.帧) if not os.path.exists(f'{夹}/{f:04d}.exr')]
    if not 要: print('底片都在，不用渲'); sys.exit()
    台子 = 台(戏, a.采样, 夹); 台子.场.render.resolution_x = a.宽; 台子.场.render.resolution_y = a.宽 * 9 // 16; 起 = time.time()
    for n, f in enumerate(要):
        数 = 台子.摆(f)
        with 排队(): t = time.time(); 台子.场.render.filepath = f'{夹}/tmp{f:04d}.exr'; bpy.ops.render.render(write_still=True)
        os.replace(f'{夹}/tmp{f:04d}.exr', f'{夹}/{f:04d}.exr')
        if f == X.数帧 or f == 要[-1]: json.dump({'帧': f, '实例': 数, '条数': 戏.N, '画面里': 戏.看得见(f)}, open(f'{夹}/灯数-{f:04d}.json', 'w'), ensure_ascii=False)
        print(f'帧 {f} 亮着 {数} 盏 {time.time() - t:.1f} 秒，还剩 {len(要) - n - 1} 帧，平均 {(time.time() - 起) / (n + 1):.1f}', flush=True)
