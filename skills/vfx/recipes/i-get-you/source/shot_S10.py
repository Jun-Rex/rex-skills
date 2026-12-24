"""S10 群山低头。三座主峰依次朝镜头低下山头，碎石尘土从山肩滑下来，云雾被带动，鸟群惊起绕一圈，再慢慢抬回去。"""
from common import *
import city
设置 = dict(采样=4, 反弹=1)
机 = (0., -20., 176.); 看 = (0., 700., 122.); 焦 = 30.
Gx = {}
峰 = [dict(x=-300., y=705., H=372., R=235., rz=0, a=74, 种=11, d=(.50, -.87)), dict(x=30., y=840., H=412., R=285., rz=0, a=72, 种=23, d=(-.22, -.97)), dict(x=325., y=715., H=352., R=230., rz=0, a=74, 种=37, d=(-.55, -.84))]
def _格噪(x, y, s, 种):
    """平滑的格点噪声，0~1。"""
    r = np.random.default_rng(种).random((256, 256)); u, v = x / s, y / s; i, j = np.floor(u).astype(int), np.floor(v).astype(int); a, b = u - i, v - j; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b); i &= 255; j &= 255; I, J = (i + 1) & 255, (j + 1) & 255
    return (r[i, j] * (1 - a) + r[I, j] * a) * (1 - b) + (r[i, J] * (1 - a) + r[I, J] * a) * b
def _山形(p):
    """圆柱坐标的山：尖头像头，下面有脖子和肩，一道道山脊放射下来。返回顶点、面、陡度、高度。"""
    na, nr = 380, 300; th = np.linspace(0, 2 * math.pi, na, endpoint=False); t = np.linspace(0, 1, nr) ** 1.12; TH, S = np.meshgrid(th, t, indexing='ij'); H, R = p['H'], p['R']; r = np.random.default_rng(p['种'])
    z = (1 - S)                                       # 1 顶，0 脚
    宽 = np.interp(z, [0, .18, .36, .50, .60, .70, .82, .92, .975, 1.], [1.25, .88, .64, .44, .300, .245, .225, .160, .075, 0.])     # 山脚、山肩、脖子、头
    脊 = sum(a * np.abs(np.sin(TH * m / 2 + r.uniform(0, 6) + 1.3 * np.sin(z * q + r.uniform(0, 6)))) for m, a, q in ((5, .30, 3.), (9, .19, 5.), (17, .10, 8.), (33, .045, 13.)))
    宽 = 宽 * (.80 + 脊 * np.interp(z, [0, .4, .8, 1], [1.15, 1., .62, .3])); X, Y = np.cos(TH) * 宽 * R, np.sin(TH) * 宽 * R * .82
    zz = z * H; q = lambda s, k: _格噪(X + 999 + zz * .35, Y * 1. + zz * .8 + 777, s, p['种'] + k) - .5
    粗 = q(46, 1) * 26 + q(19, 2) * 12 + q(8, 3) * 6 + q(3.6, 4) * 2.6; 粗 = 粗 * np.interp(z, [0, .5, .93, .99, 1], [1, .95, .6, .12, 0.]); 缝 = np.clip((q(19, 2) * .7 + q(8, 3) * .8 + q(3.6, 4) * .6) * 1.5 + .5, 0, 1)
    X = X + np.cos(TH) * 粗; Y = Y + np.sin(TH) * 粗 * .82; zz = zz + (q(30, 5) * 26 + q(10, 6) * 8) * np.clip((1 - z) * 6, 0, 1) - 粗 * .15
    P = np.stack([X, Y, zz], -1); i, j = np.mgrid[0:na, 0:nr - 1]; k = i * nr + j; k2 = ((i + 1) % na) * nr + j; F = np.stack([k, k + 1, k2 + 1, k2], -1).reshape(-1, 4)
    dT = np.roll(P, -1, 0) - np.roll(P, 1, 0); dS = np.gradient(P, axis=1); N = np.cross(dS, dT); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9; N *= np.sign((N[..., 0] * np.cos(TH) + N[..., 1] * np.sin(TH)).mean())
    return P.reshape(-1, 3).astype(np.float32), F, N.reshape(-1, 3), z.ravel(), (脊 / .6 * .45 + 缝 * .75).ravel()
def _弯(V, p, f, i):
    n = T.nod("山%d" % i, f); P = bend(V, p['H'], p['a'] * n, p['d'], z0=.30, z1=.78); s = T.follow("山%d" % i, f); P[:, 0] += 3.2 * s * np.sin(V[:, 2] * .035 + i) * np.clip(V[:, 2] / p['H'], 0, 1); return place(P, (p['x'], p['y'], -30), p['rz'])
def _树(b, C, h, w, ms, rng, k=6, 层=2):
    """一批小松树，一次加完。"""
    n = len(C); a = np.linspace(0, 2 * math.pi, k, endpoint=False); V = []; F = []; c0 = 0
    for l in range(层):
        z0, z1, ww = .08 + l * .34, .62 + l * .40, 1 - .36 * l; ring = np.stack([np.cos(a + l) * ww, np.sin(a + l) * ww, 0 * a + z0], -1); U = np.r_[ring, [[0, 0, z1]]]; V.append(U); j = np.arange(k); F.append(np.c_[j, (j + 1) % k, 0 * j + k] + c0); c0 += k + 1
    U = np.concatenate(V); F = np.concatenate(F); P = U[None] * np.stack([w, w, h], -1)[:, None] + C[:, None]; sel = rng.integers(0, len(ms), n)
    for m in range(len(ms)):
        q = P[sel == m]; b.add(q.reshape(-1, 3), (F[None] + (np.arange(len(q)) * len(U))[:, None, None]).reshape(-1, 3), ms[m], True)

def _地高(x, y):
    n = _格噪(x + 3000, y + 500, 120, 3) * 30 + _格噪(x + 3000, y + 500, 45, 4) * 12 + _格噪(x + 3000, y, 14, 5) * 3
    左 = 118 * np.exp(-(((x + 250) / 130) ** 2 + ((y - 330) / 120) ** 2)); 右 = 100 * np.exp(-(((x - 285) / 125) ** 2 + ((y - 390) / 130) ** 2))
    近左 = 172 * np.exp(-(((x + 150) / 90) ** 2 + ((y - 110) / 70) ** 2)); 近右 = 150 * np.exp(-(((x - 165) / 85) ** 2 + ((y - 120) / 75) ** 2)); 中 = 34 * np.exp(-((x / 160) ** 2 + ((y - 560) / 90) ** 2))
    return n + 左 + 右 + 近左 + 近右 + 中 - 12, np.maximum(左, 右)
def 建():
    rng = np.random.default_rng(14); M = world_mats(True)
    M['松1'] = clay('松1', lin('#3c5a3c'), rough=.8, bump=0, mottle=.0); M['松2'] = clay('松2', lin('#2c4a3e'), rough=.8, bump=0, mottle=0); M['松3'] = clay('松3', lin('#8a5a30'), rough=.8, bump=0, mottle=0); M['松4'] = clay('松4', lin('#54683a'), rough=.8, bump=0, mottle=0)
    M['瓦1'] = clay('瓦1', lin('#4d4654'), rough=.7, bump=0, mottle=0); M['瓦2'] = clay('瓦2', lin('#8a4a38'), rough=.7, bump=0, mottle=0); M['石'] = clay('石', lin('#8d7a72'), rough=.85, bump=0, mottle=0); 岩 = clay('岩', None, rough=.82, bump=.5, scale=.22, mottle=.22, vcol=True); Gx['山'] = []; Gx['石'] = []
    for i, p in enumerate(峰):
        P, F, N, z, 脊 = _山形(p); up = N[:, 2]; n = _格噪(P[:, 0] + 900, P[:, 1] + P[:, 2] + 900, 22, 8 + i); 绿 = np.clip((up - .12 + (n - .5) * .7 + (.55 - z) * .7) * 3, 0, 1)[:, None]
        石 = np.array(lin('#8f7468')) * (1.22 - .78 * (1 - np.clip(脊, 0, 1)))[:, None]; 层 = .5 + .5 * np.sin(P[:, 2] * .33 + n * 9); 石 = 石 * (.82 + .3 * 层)[:, None]; 草 = np.array(lin('#4a6040'))[None] * (1 - n[:, None] * .5) + np.array(lin('#9a6a34'))[None] * n[:, None] * .5
        雪 = np.clip((z - .885 + (n - .5) * .12 + (脊 - .6) * .16) * 38, 0, 1)[:, None] * np.clip(up * 3. + .7, 0, 1)[:, None]; C = (石 * (1 - 绿) + 草 * 绿) * (1 - 雪) + np.array(lin('#e9dfe6')) * 雪
        o = mesh('山%d' % i, P, F, 岩, col=C.astype(np.float32))
        b = MB(M); w = np.clip(绿[:, 0] * (z < .90) * (N[:, 1] < .45), 0, 1) * (1 - z + .15); 选 = rng.choice(len(P), 4200, p=w / w.sum()); h = rng.uniform(7, 13, len(选)) * (1 - .35 * z[选]); _树(b, P[选] - [0, 0, 1.5], h, h * .30, ['松1', '松2', '松2', '松4', '松3'], rng, 5, 1); t = b.obj('山树%d' % i); Gx['山'].append((o, P, t, 顶点(t)))
        # 滑下来的碎石：从山肩、下巴掉
        b = MB(M); K = 150; b.boxes(np.zeros((K, 3)), rng.uniform(1.6, 5.2, (K, 3)), '石', .8); s = b.obj('碎石%d' % i); fr = np.where((N[:, 1] < -.2) & (z > .42) & (z < .80))[0]; Gx['石'].append((s, 顶点(s).reshape(K, 24, 3), P[rng.choice(fr, K)], rng.uniform(0, 26, K), rng.uniform(.6, 1.2, K), rng.normal(size=(K, 3))))
    # 地：山谷、梯田、近处山脊
    nx, ny = 420, 330; x = np.linspace(-620, 620, nx); y = 30 + 720 * np.linspace(0, 1, ny) ** 1.25; X, Y = np.meshgrid(x, y, indexing='ij'); H, 坡 = _地高(X, Y); 台 = np.clip((坡 - 14) / 12, 0, 1); q = H / 6.5; fl = np.floor(q); fr = q - fl; 阶 = (fl + np.clip((fr - .78) / .22, 0, 1)) * 6.5; H2 = H * (1 - 台) + 阶 * 台
    n = _格噪(X + 2000, Y, 16, 31); C = np.array(lin('#4d6238')) * (1 - n[..., None] * .5) + np.array(lin('#8a6a3a')) * n[..., None] * .4; 田 = np.stack([lin(c) for c in ('#b8923e', '#7f8a3c', '#a56a34', '#5f7a48')])[(fl.astype(int) * 7 + (X // 70).astype(int)) % 4]; 埂 = (fr > .74)[..., None]; C = C * (1 - 台[..., None]) + (田 * ~埂 + np.array(lin('#5a4436')) * 埂) * 台[..., None]
    i, j = np.mgrid[0:nx - 1, 0:ny - 1]; k = i * ny + j; mesh('谷', np.stack([X, Y, H2], -1).reshape(-1, 3), np.stack([k, k + ny, k + ny + 1, k + 1], -1).reshape(-1, 4), clay('土', None, rough=.9, bump=.3, scale=.4, mottle=.15, vcol=True), col=C.reshape(-1, 3).astype(np.float32))
    b = MB(M); m = 26000; tx = rng.uniform(-600, 600, m); ty = 40 + 660 * rng.random(m) ** 1.3; hh, 坡 = _地高(tx, ty); 林 = _格噪(tx + 700, ty + 300, 55, 41); 村 = np.hypot((tx - 5) / 1.5, ty - 420) < 62; keep = (坡 < 12) & ~村 & ((林 > .42) | (ty < 210)); C = np.c_[tx, ty, hh - .6][keep][:9000]; 近 = C[:, 1] < 230
    h = rng.uniform(8, 15, len(C)); _树(b, C[近], h[近], h[近] * .24, ['松1', '松2', '松2', '松4', '松3'], rng, 7, 3); _树(b, C[~近], h[~近], h[~近] * .28, ['松1', '松2', '松4', '松3'], rng, 5, 1); b.obj('林')
    # 山脚小村
    b = MB(M); 灯 = []
    for q in range(120):
        a, r = rng.uniform(0, 6.28), math.sqrt(rng.random()) * 58; x, y = 5 + math.cos(a) * r * 1.6, 420 + math.sin(a) * r; z = float(_地高(np.array([x]), np.array([y]))[0][0]); w, d, h = rng.uniform(6, 10), rng.uniform(5, 7), rng.uniform(4.5, 8)
        b.boxes([(x, y, z + h / 2)], [(w, d, h + 3)], 'w%d' % rng.integers(0, 5), .2); 顶 = np.array([(-w * .6, -d * .65, 0), (w * .6, -d * .65, 0), (w * .6, d * .65, 0), (-w * .6, d * .65, 0), (-w * .55, 0, 3.2), (w * .55, 0, 3.2)]) + [x, y, z + h + 1.4]; b.add(顶, np.array([(0, 1, 5, 4), (2, 3, 4, 5)]), '瓦1' if q % 3 else '瓦2'); b.add(顶, np.array([(1, 2, 5), (3, 0, 4)]), 'w1')
        for e in (-.25, .25): b.boxes([(x + e * w, y - d / 2 - .05, z + h * .45)], [(1.7, .2, 1.9)], ['l1', 'l2', 'l3'][rng.integers(0, 3)], .03)
        if q % 4 == 0: b.boxes([(x + w, y - d, z + 5.5)], [(1.2, 1.2, 1.2)], 'bulb', .2)
    for q in range(26):       # 盘山小路的灯
        s = q / 25; x = 40 + 210 * s + 24 * math.sin(s * 11); y = 395 - 40 * s; z = float(_地高(np.array([x]), np.array([y]))[0][0]); b.boxes([(x, y, z + 6)], [(1.1, 1.1, 1.1)], 'bulb', .2); b.beam([(x, y, z)], [(x, y, z + 6)], .3, 'pole')
    b.obj('村')
    city.mountains('远山', [(1500, 330, 1700, [(.55, -620, 190), (.45, 560, 210), (.3, 40, 160)], 0), (2300, 540, 2400, [(.5, -300, 260), (.5, 880, 280), (.4, -1300, 300)], 0), (3300, 800, 3400, [(.5, 380, 420), (.5, -900, 380), (.4, 1700, 400)], 0)])
    # 鸟：整块小身子加两片翅膀，一张网格
    N_ = 170; Gx['鸟参'] = [rng.uniform(-1, 1, (N_, 3)), rng.uniform(0, 14, N_), rng.uniform(0, 6.28, N_), rng.integers(0, 3, N_)]; b = MB(M); b.mats['羽'] = clay('羽', lin('#f0e6dc'), rough=.6, bump=0, mottle=0); b.ix['羽'] = len(b.ix); j = np.arange(N_)[:, None, None] * 10
    F = np.array([(0, 2, 1), (0, 1, 3), (0, 3, 2), (4, 1, 2), (4, 3, 1), (4, 2, 3), (5, 6, 7), (5, 8, 9)]); b.add(np.zeros((N_ * 10, 3)), (F[None] + j).reshape(-1, 3), '羽'); Gx['鸟'] = b.obj('鸟')
    sky([(-.1, lin('#3a2c4c')), (0, lin('#ff9a4a')), (.10, lin('#e06a6a')), (.24, lin('#7a5aa8')), (.5, lin('#3f5cb8')), (.9, lin('#20327a'))], strength=.95, sun_dir=(-.5, 1, .05), sun_col=(1, .45, .16), sun_amt=1.7)
    light('SUN', (-900, 260, 420), (0, 500, 100), 3.6, lin('#ff8a4a'), 6); light('SUN', (500, -500, 500), (0, 700, 150), .7, lin('#a9a8ff'), 30)
    light('POINT', (5, 405, 60), (0, 0, 0), 380000, lin('#ffb060'), 14)
    c = camera(机, 看, 焦); c.data.clip_end = 9000; Gx['机'] = c

def _鸟(f):
    U, 晚, 相, 组 = Gx['鸟参']; t = (f - 464 - 晚) / 24.; 动 = np.clip(t, 0, None); 起x = np.array([-250., 40., 270.])[组]; 起y = np.array([575., 640., 590.])[组]; 向 = np.array([1., 1., -1.])[组]
    w = 向 * (.35 + 动 * 1.5 + U[:, 0] * .22 ); R = 40 + 105 * (1 - np.exp(-动 * 1.1)) + U[:, 1] * 26
    def 位(d): 
        q = np.clip(动 + d, 0, None); a = 向 * q * 1.75 + U[:, 0] * .5 + np.array([3.6, 4.2, -.6])[组]; r = 30 + 95 * (1 - np.exp(-q * 1.2)) + U[:, 1] * 24; c0 = np.array([3.6, 4.2, -.6])[组] + U[:, 0] * .5; r0 = 30 + U[:, 1] * 24
        return np.stack([起x + np.cos(a) * r * 1.35 - np.cos(c0) * r0 * 1.35 + U[:, 0] * 34 - 起x * .25 * (1 - np.exp(-q * .8)), 起y + np.sin(a) * r * .6 - np.sin(c0) * r0 * .6 - 40 * (1 - np.exp(-q)), 128 + U[:, 2] * 24 + 118 * (1 - np.exp(-q * .95)) + 7 * np.sin(q * 3 + 相)], -1)
    P, Q = 位(0), 位(.04); d = Q - P; d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-6; s = np.cross(d, [0, 0, 1.]); s /= np.linalg.norm(s, axis=1, keepdims=True) + 1e-6; u = np.cross(s, d); 扇 = np.sin(f / 24 * 2 * math.pi * 3.3 + 相) * .75 + .15; L = 6.6 * (t > 0); k = lambda a, b, c: P + (d * a + s * b + u * np.reshape(c, (-1, 1))) * L[:, None]; o = 0 * 扇
    V = np.stack([k(.62, 0, o), k(0, 0, o + .13), k(0, -.13, o - .08), k(0, .13, o - .08), k(-.75, 0, o), k(.22, 0, o + .05), k(-.25, 0, o + .05), k(-.2, 1.05, 扇), k(-.25, 0, o + .05), k(.22, 0, o + .05)], 1)
    V[:, 6] = k(-.2, 1.12, 扇); V[:, 7] = k(-.3, 0, o + .05); V[:, 8] = k(-.3, 0, o + .05); V[:, 9] = k(-.2, -1.12, 扇); return V.reshape(-1, 3)
def 摆(f):
    for i, p in enumerate(峰):
        o, P, t, V = Gx['山'][i]; 设顶点(o, _弯(P, p, f, i)); 设顶点(t, _弯(V, p, f, i))
        s, B, 位, 晚, 速, 转 = Gx['石'][i]; f0 = T._E["山%d" % i]['f0'] + 9 + 晚 * .8; q = np.clip((f - f0) / 24, 0, None); C = _弯(位.astype(np.float32), p, f, i); C2 = _弯(位.astype(np.float32), p, np.max(f0) if f > 1e9 else f, i)
        落 = q * q * 62 * 速; C[:, 2] -= 落; C[:, 1] -= q * 26 * 速 + 3; C[:, 0] += q * 转[:, 0] * 9; g = np.clip(np.minimum(q * 5, (C[:, 2] - 20) / 40), 0, 1); a = q * 3; c_, s_ = np.cos(a), np.sin(a); R = np.zeros((len(a), 3, 3)); R[:, 0, 0] = 1; R[:, 1, 1] = c_; R[:, 1, 2] = -s_; R[:, 2, 1] = s_; R[:, 2, 2] = c_
        设顶点(s, (np.einsum('nij,nkj->nki', R, B) * g[:, None, None] + C[:, None]).reshape(-1, 3))
    设顶点(Gx['鸟'], _鸟(f)); t = T._smooth((f - 446) / 60); Gx['机'].location = (机[0], 机[1] + 9 * t, 机[2] + 1.5 * t)

_天 = {}; _雾 = {}
from shot_S09 import 飘尘
def 后期(f, 图, 层):
    z, al = 层["深度"], 层["透明"]; h, w = z.shape; k = h / 1080; hor = city.horizon(机, 看, 焦); 键 = (h, w)
    if 键 not in _天:
        _天[键] = city.sky_img(h, w, hor + .03, 57, .24); _雾[键] = [post.fbm(h, w * 2, 71, 9, 9, 5), post.fbm(h, w * 2, 72, 16, 12, 4)]
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32); y = Y / h; sk = z > 8500; m = (1 - al)[..., None]; im = 图 + _天[键] * m; d = np.where(sk, 0, z)
    g = 1 - np.exp(-np.maximum(d - 260, 0) / 1500.); e = (hor - y) / hor; fc = post.ramp(e, [(-.9, lin('#7a5f92')), (-.25, lin('#b07a9c')), (.0, lin('#ee9f84')), (.25, lin('#d08090')), (.6, lin('#8a68a8'))]) * .88; g = g[..., None] * (1 - m); im = im * (1 - g) + fc * g
    # 山谷里的云雾：按每个像素的真实高度压在谷底，被山头带动
    俯 = math.atan2(看[2] - 机[2], 看[1] - 机[1]); v = (.5 - y) * h / w * 36 / 焦; 高 = 机[2] + d * (v + math.tan(俯)); 推 = sum(T.nod("山%d" % i, f - 5) for i in range(3)) / 3; 甩 = T.follow("山1", f - 6)
    sh = lambda n, a, b: cv2.remap(n, X + w * .3 + a, Y + b, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); n1 = sh(_雾[键][0], (f - 446) * 1.1 * k, 推 * 34 * k + 甩 * 20 * k); n2 = sh(_雾[键][1], -(f - 446) * .8 * k + 160 * k, 推 * 20 * k)
    q = n1 * .65 + n2 * .35; 顶 = 62 + 95 * (q - .5) + 34 * 推; 雾 = post.sstep(45, -45, 高 - 顶) * post.sstep(430, 640, d) * post.sstep(.2, .62, q) * .88 + post.sstep(30, -60, 高 - 28 - 60 * (q - .5)) * post.sstep(180, 420, d) * .30
    雾 = np.clip(雾, 0, .92)[..., None] * (1 - m); 雾色 = post.ramp(np.clip(q * 1.3 - .15, 0, 1), [(0, lin('#a884b0')), (.55, lin('#e8a896')), (1, lin('#ffd9b4'))]) * .95; im = im * (1 - 雾) + 雾色 * 雾
    # 山肩滑下来的尘土
    尘 = np.zeros((h // 4, w // 4), np.float32); fx = 焦 / 36 * (w // 4)
    for i, p in enumerate(峰):
        r = np.random.default_rng(90 + i); f1 = T.触底帧("山%d" % i) - 5
        for _ in range(120):
            t = (f - f1 - r.uniform(0, 14)) / 24; a, b, c, sp, ss, am = r.uniform(-.34, .34), r.uniform(.40, .66), r.uniform(.6, 1.1), r.uniform(-1, 1), r.uniform(5, 13), r.uniform(.2, 1)
            if t <= 0: continue
            wx, wz, wy = p['x'] + a * p['R'] + sp * 26 * t, b * p['H'] - 30 - 46 * (1 - math.exp(-t * 1.3)) * c, p['y'] - .36 * p['R']; dd = wy - 机[1]; s = (ss + 15 * (1 - math.exp(-t * 1.2))) / dd * fx; px, py = w / 8 + (wx - 机[0]) / dd * fx, h / 8 - ((wz - 机[2]) / dd - math.tan(俯)) * fx
            x0, x1, y0, y1 = [int(q) for q in (max(0, px - 3 * s), min(w // 4, px + 3 * s + 1), max(0, py - 3 * s), min(h // 4, py + 3 * s + 1))]
            if x1 <= x0 or y1 <= y0: continue
            YY, XX = np.mgrid[y0:y1, x0:x1]; 尘[y0:y1, x0:x1] += am * .19 * min(1, t * 3) * math.exp(-t * .95) * np.exp(-((XX - px) ** 2 + (YY - py) ** 2) / (2 * s * s))
    尘 = cv2.resize(尘, (w, h), interpolation=cv2.INTER_CUBIC) * (.12 + 1.75 * post.sstep(.25, .8, n2)) * post.sstep(430, 560, d); 尘 = (1 - np.exp(-np.clip(尘, 0, None) * .95))[..., None] * .72; im = im * (1 - 尘) + np.array(lin('#e2a888'), np.float32) * .95 * 尘
    zz = np.where(sk, 3000, z); F = 720.; coc = np.where(zz > F, (1 - F / zz) * 3.0, np.minimum((F / np.maximum(zz, 20) - 1) * 1.5, 9)); coc = np.clip(coc - .6, 0, 9) * k; coc = np.where(sk, np.minimum(coc, 2 * k), coc).astype(np.float32)
    im = post.dof(im, coc, 9 * k, 5); im = 飘尘(im, f, 46, (1., .6, .3), .12, 9, 3.4); im = post.bloom(im, 1., .30, k); return post.finish(post.tone(im, 1.16, 1.14), f)
