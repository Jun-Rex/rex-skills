"""S07 工地塔吊鞠躬：低机位仰看，占满画面高度。"""
from common import *
from bending import *
设置 = dict(采样=5, 反弹=1)
G = {}
底 = T.触底帧("塔吊")
塔位 = (13, 0, 0); 塔转 = -68
def 机(f):
    u = (f - 316) / 33.; k = 0. if f < 底 else math.exp(-(f - 底) * .25) * math.sin((f - 底) * 1.4) * .10
    return (-7.5 + 1.2 * u, -66 + 3.0 * u, 2.5 + k), (-2.4, 0, 25.6 + k * .5), 22.8
def 工人(b, p, rz, c):
    b0 = MB(b.mats)
    for sg in (-1, 1): b0.lathe([(0,0),(.11,0),(.10,.5),(.13,.82),(0,.85)], (sg*.13,0,0), 'c_blue', 10)
    b0.lathe([(0,.76),(.25,.78),(.29,1.05),(.30,1.3),(.2,1.45),(0,1.48)], (0,0,0), c, 14); b0.lathe([(0,1.42),(.12,1.45),(.18,1.6),(.17,1.72),(0,1.84)], (0,0,0), 'cu1', 14)
    b0.lathe([(0,1.92),(.12,1.90),(.2,1.80),(.21,1.72),(.27,1.71),(.27,1.69),(0,1.69)], (0,-.02,0), 'c_yel', 16)
    for sg in (-1, 1): b0.tube([(sg*.29,0,1.32),(sg*.37,.05,1.05),(sg*.33,-.06,.8)], .075, c, 8)
    for i, V in enumerate(b0.V): b0.V[i] = place(V * 1.05, p, rz)
    b.V += b0.V; b.L += [l + b.n for l in b0.L]; b.C += b0.C; b.M += b0.M; b.S += b0.S; b.n += b0.n
def 毛坯(b, x, y, rz, nx, n, rng):   # 没盖完的楼：楼板、柱子、脚手架、钢筋头、临时灯
    b0 = MB(b.mats); s = 4.; fh = 3.1; W = nx * s; D = 2 * s
    for k in range(n + 1): b0.boxes([(0, 0, k * fh)], [(W + 1, D + 1, .32)], 'slab', .04)
    X, Y = np.meshgrid(np.arange(nx + 1) * s - W / 2, np.arange(3) * s - D / 2); X = X.ravel(); Y = Y.ravel()
    for k in range(n): b0.boxes(np.c_[X, Y, 0 * X + (k + .5) * fh], [(.5, .5, fh)], 'slab', .04)
    for q in range(4): b0.beam(np.c_[X + (q % 2 - .5) * .3, Y + (q // 2 - .5) * .3, 0 * X + n * fh], np.c_[X + (q % 2 - .5) * .3, Y + (q // 2 - .5) * .3, 0 * X + n * fh + rng.uniform(1.1, 1.9, len(X))], .06, 'rust')
    xs = np.arange(-W / 2 - 1, W / 2 + 1.1, 1.9); H = n * fh + 1.4
    for yy in (-D / 2 - 1.1, -D / 2 - 2.0): b0.beam(np.c_[xs, 0 * xs + yy, 0 * xs], np.c_[xs, 0 * xs + yy, 0 * xs + H], .09, 'gyel')
    for k in np.arange(1.2, H, 1.75): b0.beam([(-W / 2 - 1.2, -D / 2 - 2.0, k)], [(W / 2 + 1.2, -D / 2 - 2.0, k)], .08, 'gyel'); b0.boxes([(0, -D / 2 - 1.55, k + .08)], [(W + 2.2, .8, .07)], 'wood', .01)
    for i in range(int(nx * n * .55)): k = rng.integers(0, n); i0 = rng.integers(0, nx); b0.boxes([((i0 + .5) * s - W / 2, D / 2 - .4, (k + .5) * fh)], [(s - .5, .2, fh - .3)], ['brick', 'brick', 'slab'][rng.integers(0, 3)], .02)
    for i in range(int(nx * n * .30)): k = rng.integers(0, n); i0 = rng.integers(0, nx); b0.boxes([((i0 + .5) * s - W / 2, -D / 2 - 2.1, (k + .55) * fh)], [(s * .9, .05, fh * .95)], ['awn3', 'awn1', 'awn3'][rng.integers(0, 3)], .01)
    灯 = np.array([((rng.integers(0, nx) + .5) * s - W / 2, rng.uniform(-2, 1), (rng.integers(0, n) + .86) * fh) for _ in range(int(nx * n * .35))]); b0.boxes(灯, [(.34, .34, .34)], 'bulbs', .1)
    for i, V in enumerate(b0.V): b0.V[i] = place(V, (x, y, 0), rz)
    b.V += b0.V; b.L += [l + b.n for l in b0.L]; b.C += b0.C; b.M += b0.M; b.S += b0.S; b.n += b0.n
    return place(灯, (x, y, 0), rz)
def 建():
    rng = np.random.default_rng(11); mats = world_mats(); mats['bulbs']=glow('bulbs',lin('#ffd9a0'),9.); mats['bank']=clay('bank',lin('#6a5a50'),rough=.85,bump=.4,scale=2.5,mottle=.25); mats['bridge']=clay('bridgem',lin('#b5523c'),rough=.5,bump=0,mottle=.1,scale=2)
    G['塔'] = 塔吊(mats, 塔位, 塔转, H=45, J=33, w=3.4, 角=52, z0=.40, z1=.94)
    b = MB(mats)
    b.boxes([(*塔位[:2], .5)], [(7, 7, 1.2)], 'slab', .1)
    灯 = np.r_[毛坯(b, 40, 14, -14, 6, 7, rng), 毛坯(b, -47, 26, 16, 6, 5, rng)]
    # 围挡、工棚、料堆
    for x in np.arange(-70, 74, 3.05): b.boxes([(x, 9 + .0 * x, 1.25)], [(3.0, .12, 2.3)], 'gblue' if int(x / 3.05) % 5 else 'c_white', .03); b.boxes([(x + 1.5, 8.9, 1.3)], [(.16, .2, 2.6)], 'steel', .02)
    xs = np.arange(-70, 74, 6.1); b.boxes(np.c_[xs, 0 * xs + 8.8, 0 * xs + 2.85], [(.34, .34, .34)], 'bulbs', .1)
    for x, y, rz in ((-22, 1, 8), (-31, 3, 8)):
        R0 = MB(mats); R0.boxes([(0,0,1.4),(0,0,4.1)], [(8,3.4,2.6)], 'c_white', .08); R0.boxes([(0,0,2.75),(0,0,5.5)], [(8.4,3.9,.18)], 'gblue', .03)
        for zz in (1.55, 4.25): R0.boxes([(-2.6,-1.72,zz),(0,-1.72,zz)], [(1.4,.08,1.1)], ['l1','l2'], .02); R0.boxes([(2.5,-1.72,zz-.35)], [(1.0,.08,2.0)], 'gblue', .02)
        R0.beam([(-4,-2.4,3.7)], [(4,-2.4,3.7)], .07, 'gyel'); R0.beam([(4.1,-2.2,2.8)], [(6.6,-2.2,0)], .7, 'gyel', .1)
        for i, V in enumerate(R0.V): b.V.append(place(V, (x, y, 0), rz).astype(np.float32))
        b.L += [l + b.n for l in R0.L]; b.C += R0.C; b.M += R0.M; b.S += R0.S; b.n += R0.n
    for i in range(5):       # 砖垛、钢管、水泥袋
        x, y = [(-3, -26), (2.4, -29), (22, -20), (-15, -17), (26, -15)][i]
        for a in range(6):
            for q in range(4): b.boxes(np.c_[np.full(5, x) + np.arange(5) * .62 + rng.uniform(-.03,.03,5), np.full(5, y + q * .62), np.full(5, .22 + a * .32)], [(.58, .58, .29)], ['brick','brick','c_grey','brick','brick'][i], .03) if a < 4 + (q % 3) else None
    for k in range(16): b.lathe([(0,-4),(.16,-4),(.16,4),(0,4)], (12.5 + (k % 6) * .34 + (k // 6) * .17, -24, .2 + (k // 6) * .3), 'rust', 9, 'y')
    for i, (x, y, r) in enumerate(((-19,-24,3.2),(31,-26,3.8),(5,-13,2.5))): P = np.stack([np.stack([x + r*t*np.cos(np.linspace(0,2*math.pi,26)), y + r*t*np.sin(np.linspace(0,2*math.pi,26)), 1.7*r/3*(1-t)**1.0*(1+.12*np.sin(np.linspace(0,2*math.pi,26)*3+i))], -1) for t in np.linspace(.001, 1, 9)]); b.grid(P, 'bank')
    工人(b, (-13.2, -33, 0), 200, 'c_yel'); 工人(b, (-11.8, -32.2, 0), 170, 'c_red'); 工人(b, (4.6, -26, 0), 180, 'c_yel'); 工人(b, (-19, -30, 0), 150, 'c_red')
    for x, y, hh in ((-17.5,-44,5),(-15.6,-44.4,3),(1.5,-45,4),(3.4,-44.6,2)):      # 近景砖垛
        for a in range(hh): b.boxes(np.c_[np.tile(np.arange(4)*.42,3)+x+rng.uniform(-.02,.02,12), np.repeat(np.arange(3)*.45,4)+y, np.full(12,.16+a*.24)], [(.40,.42,.22)], 'brick', .025)
    b.boxes([(-1.6,-41,.9)], [(1.5,.9,.1)], 'wood', .02); b.beam([(-2.2,-41,0),(-1.,-41,0)], [(-2.2,-41,.9),(-1.,-41,.9)], .1, 'wood'); b.lathe([(0,.95),(.12,.95),(.12,1.3),(.07,1.36),(0,1.36)], (-1.8,-41,0), 'steel', 14); b.lathe([(0,.95),(.09,.95),(.11,1.15),(0,1.12)], (-1.3,-41.1,0), 'c_white', 12)
    LP = [city.lamp0(b, (-24, -12, 0), 9., 1), city.lamp0(b, (27, -8, 0), 9., -1)]
    for x, y in ((-33,-20),(-38,-6),(41,-14),(45,-2),(-60,0),(62,2)): tree(b, (x, y, 0), rng.uniform(6.5, 9), rng, 2.8, 800, .32, ('leaf1','leaf2','leaf4'), clumps=9)
    # 层层的楼
    for i, (x, y, n, w_, rz) in enumerate(((-74,58,15,20,14),(-50,74,12,22,8),(-26,86,16,18,5),(-3,92,11,22,0),(22,86,14,20,-4),(47,78,17,18,-8),(72,66,13,22,-14),(96,60,16,20,-18),(-98,56,13,22,18))):
        B = building(mats, w_, 10, n, 2.95, 60 + i, 'w%d' % (i % 5), 1 if n < 15 else 0, .6)
        b.V += [place(v, (x, y, 0), rz).astype(np.float32) for v in B.V]; b.L += [l + b.n for l in B.L]; b.C += B.C; b.M += B.M; b.S += B.S; b.n += B.n
    for i in range(60):
        x = rng.uniform(-330, 330); y = rng.uniform(170, 330); n = int(rng.integers(12, 24)); B = building(mats, rng.uniform(14, 26), 11, n, 2.95, 300 + i, 'w%d' % rng.integers(0, 5), 0, .5, side=False, roof=False); rz = rng.uniform(-30, 30)
        b.V += [place(v, (x, y, 0), rz).astype(np.float32) for v in B.V]; b.L += [l + b.n for l in B.L]; b.C += B.C; b.M += B.M; b.S += B.S; b.n += B.n
    b.obj('site')
    city.mountains('mount', [(560,150,620,[(.5,190,70),(.45,-230,90)],0),(800,270,900,[(.45,-120,95),(.3,-20,70),(.4,330,110)],0),(1150,460,1300,[(.45,90,130),(.42,-330,150),(.3,-90,80),(.4,560,170)],0)])
    # 吊钩、钢缆、货：每帧重摆
    h = MB(mats); h.boxes([(0,0,-.5)], [(1.0,.8,1.3)], 'crane', .16); h.tube([(0,0,-1.1),(.0,0,-1.5),(.25,0,-1.75),(.12,0,-2.05),(-.18,0,-2.0)], .11, 'steel', 7)
    for sx in (-1,1):
        for sy in (-1,1): h.beam([(0,0,-1.9)], [(sx*2.3,sy*.55,-4.9)], .08, 'dark')
    for k in range(7): h.lathe([(0,-3.6),(.2,-3.6),(.2,3.6),(0,3.6)], (0, -.6 + (k % 4) * .4 + (k // 4) * .2, -5.1 - (k // 4) * -.34), 'rust' if k % 3 else 'c_red', 10, 'x')
    for sx in (-1,1): h.boxes([(sx*2.3,0,-5.0)], [(.16,1.8,.95)], 'gyel', .03)
    G['钩'] = h.obj('hook'); n = len(G['钩'].data.vertices); G['钩v'] = 顶点(G['钩']).astype(float)
    c = MB(mats); z = np.linspace(0, 1, 15)
    for sg in (-1,1): c.tube(np.c_[0*z + sg*.4, 0*z, z], .075, 'dark', 6)
    G['缆'] = c.obj('cable'); G['缆v'] = 顶点(G['缆']).astype(float)
    g=clay('ground',lin('#5a4d48'),rough=.75,bump=.35,scale=1.2,mottle=.3); mesh('g1',[(-900,-200,0),(900,-200,0),(900,3000,0),(-900,3000,0)],[(0,1,2,3)],g)
    sky([(-.1,lin('#2a2440')),(0,lin('#ff9a4a')),(.10,lin('#e06a6a')),(.24,lin('#7a5aa8')),(.5,lin('#3f5cb8')),(.9,lin('#20327a'))],strength=1.0,sun_dir=(-.3,1,.03),sun_col=(1,.45,.16),sun_amt=1.7)
    light('SUN',(-150,300,80),(0,0,0),2.3,lin('#ff8a4a'),10)
    for e in LP: light('POINT',tuple(e-[0,0,.6]),(0,0,0),2600,lin('#ffb868'),.5)
    for i in range(0, len(灯), 3): light('POINT',tuple(灯[i]-[0,1.5,.4]),(0,0,0),420,lin('#ffb060'),.4)
    light('SPOT',(-14,-32,1.2),(13,0,30),42000,lin('#ffcf90'),.8,58,.8)       # 工地的灯从下往上打在塔身上
    light('AREA',(-20,-70,26),(8,0,22),6500,lin('#b9b4ff'),22)
    rest(); G['机']=camera(*机(316)); G['灯']=[m for m in (mats['bulbs'],mats['beacon'])]
def 闪(f):   # 触底那一下灯暗两下再亮
    t = f - 底; return 1. if t < 0 or t > 9 else [.25, .9, .35, .15, .8, 1.25, .7, 1.1, 1.05, 1.][int(t)]
def 摆(f):
    p = G['塔'].摆(f); sw = -math.radians(30) * T.follow('塔吊', f) + .02 * math.sin(f * .13); d = math.radians(塔转); ax = np.array([math.sin(d), -math.cos(d), 0])     # 沿弯的方向荡
    v = T.nod('塔吊', f + 1) - T.nod('塔吊', f - 1); 松 = max(0., v) * 3.4; L = 9.5 - .5 * min(1, max(0, -v) * 6)
    down = np.array([0, 0, -1.]) * math.cos(sw) + ax * math.sin(sw); side = np.cross(ax, [0, 0, 1.]); e = p + down * L
    q = G['缆v']; z = q[:, 2:3]; bow = np.sin(z * math.pi) * 松 * np.sign(q[:, :1])
    设顶点(G['缆'], p + down * (z * L) + side * (q[:, :1] * (1 - .25 * z) + bow * .55) + ax * (q[:, 1:2] + np.sin(z * 2 * math.pi) * 松 * .8))
    u = G['钩v']; s2 = sw * 1.5; dn = np.array([0,0,-1.]) * math.cos(s2) + ax * math.sin(s2); fw = ax * math.cos(s2) + np.array([0,0,1.]) * math.sin(s2); yaw = .35 + .25 * math.sin((f - 316) * .06) ; X = u[:, :1] * math.cos(yaw) - u[:, 1:2] * math.sin(yaw); Y = u[:, :1] * math.sin(yaw) + u[:, 1:2] * math.cos(yaw)
    设顶点(G['钩'], e + fw * X + side * Y - dn * u[:, 2:3])
    for m, e0 in zip(G['灯'], (9., 10.)):
        for n in m.node_tree.nodes:
            if n.type == 'EMISSION': n.inputs[1].default_value = e0 * 闪(f)
    看(G['机'], *机(f))
def 锈(im, z, f, cam):      # 塔身抖下来的锈灰和小铁屑
    h, w = z.shape; o = np.zeros((h, w), np.float32); r = np.random.default_rng(31); N = 260; t0 = 底 - 5 + r.uniform(0, 1, N)**1.6 * 16; t = (f - t0) / 24.
    H = 45.; on = r.random(N) < .55; u = np.where(on[:, None], np.c_[r.uniform(-1.3,1.3,N), r.uniform(-1.3,1.3,N), r.uniform(.42,1.,N)*H], np.c_[r.uniform(-.7,.7,N), -r.uniform(2,31,N), np.full(N, H + 1.6)])
    Q = np.array([G['塔'].xf(u[i:i+1], min(f, t0[i]))[0] for i in range(N) if 0 < t[i]] or [[0,0,-9]]); s = np.where(t > 0)[0]
    if not len(s): return im
    tt = t[s]; Q[:, 2] -= tt**2 * 3.4 + tt * .6; Q[:, 0] += tt * (r.normal(0,.5,N)[s] - .5); X, Y, D, K = 投影(Q, *cam, w, h); sz = r.uniform(.02, .055, N)[s]; am = r.uniform(.4, .9, N)[s] * np.exp(-tt * .5)
    for j in range(len(s)):
        if Q[j,2] > .1 and 2 < X[j] < w-3 and 2 < Y[j] < h-3 and z[int(Y[j]), int(X[j])] > D[j] - 1.5: cv2.circle(o, (int(X[j]*8), int(Y[j]*8)), max(3, int(sz[j]*K[j]*8)), float(am[j]), -1, cv2.LINE_AA, 3)
    o = cv2.GaussianBlur(o, (0,0), .8*h/1080+.2)[..., None]; return im * (1 - o*.7) + np.array([.42,.17,.07], np.float32) * o * .8
def 灰团(f):
    t = f - 底 + 1
    if t <= 0: return None
    r = np.random.default_rng(41); N = 70; go = 1 - math.exp(-t*.10); a = r.uniform(0, 2*math.pi, N); d = 2.5 + 13*go*r.uniform(.4,1.3,N)
    P = np.c_[塔位[0]+np.cos(a)*d, 塔位[1]+np.sin(a)*d*.8, .5+2.6*go*r.uniform(.2,1.1,N)]; R = (.8+2.4*go)*r.uniform(.7,1.4,N); A = .17*min(1,t/2.)*math.exp(-t*.05)*r.uniform(.4,1,N)
    M = 34; u = np.c_[r.uniform(-1.2,1.2,M), r.uniform(-1.2,1.2,M), r.uniform(.45,.98,M)*45]; q = G['塔'].xf(u, min(f, 底)); q[:,2] -= t*.16*r.uniform(.5,1.4,M); q[:,0] -= t*.05     # 塔身周围一层细锈雾
    return np.r_[P, q], np.r_[R, (.7+1.5*go)*r.uniform(.7,1.4,M)], np.r_[A, .08*min(1,t/2.)*math.exp(-t*.10)*r.uniform(.4,1,M)]
def 后期(f, 图, 层):
    z, al = 层['深度'], 层['透明']; h, w = z.shape; k = h/1080; cam = 机(f); hor = .84
    im, sk, y = 垫天雾(图, z, al, 天(h, w, hor, 33, .30, stars=.8), hor, 95., 420.)
    g = 灰团(f)
    if g: im = 灰(im, z, *g, (.55,.33,.23), cam, 6., 9.)
    im = 锈(im, z, f, cam)
    zz = np.where(sk, 900, z); F = 66.; coc = np.where(zz > F, (1-F/zz)*7., (F/np.maximum(zz,1)-1)*5.); coc = np.clip(coc-.8, 0, 10)*k; coc = np.where(sk, np.minimum(coc, 3*k), coc).astype(np.float32)
    im = post.dof(im, coc, 10*k, 5); im = 飘尘(im, f, 70, (1.,.6,.3), .15, 9); im = post.bloom(im, 1., .32, k); return post.finish(post.tone(im, 1.15, 1.14), f)
