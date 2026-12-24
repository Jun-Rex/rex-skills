"""零件清单。build_parts() → 按编号排好的 dict 列表：id, kind, mesh, home, hover, rocket, order。
同一个零件只写一次：一次给出它在电脑里、悬停时、火箭里的位姿，所以编号天然一致。"""
import numpy as np, math, random
from layout import *
import geo

# ------------------------------------------------------------------ 位姿工具
def M(x, y, z, p):
    m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, p; return m
def T(x=0, y=0, z=0): return M((1, 0, 0), (0, 1, 0), (0, 0, 1), (x, y, z))
def Rz(a): c, s = math.cos(a), math.sin(a); return M((c, s, 0), (-s, c, 0), (0, 0, 1), (0, 0, 0))
FLIP = M((-1, 0, 0), (0, 1, 0), (0, 0, -1), (0, 0, 0))            # 翻面，长边不变
LONGX = M((0, 1, 0), (-1, 0, 0), (0, 0, 1), (0, 0, 0))            # 长边从 y 转到 -x
XCYL = M((0, 1, 0), (0, 0, 1), (1, 0, 0), (0, 0, 0))              # 局部 z 轴转到世界 x
rad = math.radians
def wall(az, r, z, turn=0.):
    """贴在圆柱面上：局部 +z 朝外，+y 朝上；turn 是绕朝外轴再转的角度。"""
    c, s = math.cos(az), math.sin(az); return M((-s, c, 0), (0, 0, 1), (c, s, 0), (r * c, r * s, z)) @ Rz(turn)
def finp(az, rho, z, off, side):
    """尾翼平面：局部 +z 朝翼面法线（side=±1），+y 朝上。"""
    c, s = math.cos(az), math.sin(az); n = np.array([-s, c, 0]) * side; y = np.array([0, 0, 1.]); x = np.cross(y, n)
    return M(x, y, n, np.array([rho * c, rho * s, z]) + n * off)
def upright(az, rho, z, spin=0.):
    c, s = math.cos(az), math.sin(az); return T(rho * c, rho * s, z) @ Rz(az + spin)

# 上盖坐标系 → 世界
_a, _b = -math.cos(OPEN), math.sin(OPEN)
LID = M((1, 0, 0), (0, _a, _b), (0, -_b, _a), (0, HY, HZ + ZB))
YC = LY0 + LD / 2

# ------------------------------------------------------------------ 火箭上的高度
ZS = 8.20                       # 桶板下口
ZT = ZS + RL                    # 桶板上口 29.8
ZCU = ZT + .04                  # 铜片环
ZK = ZCU + 1.0 + .06            # 键帽最下一圈的底
ZFN = ZK + 5 * U
ZP = ZFN + .90 + .04            # 电路板环的底
ZN = ZP + 1.85 + .06            # 箭头底
NOSE_RISE, BELL_RISE = .75, .56
BELL_Z = .50
DIAG = [rad(a) for a in (-135, -45, 45, 135)]          # 四片尾翼
RHO0 = R_OUT + RT + .03 + RW + .05                      # 尾翼屏幕模块从这里往外排
STEP = 1.61
BO = R_OUT + RT + 1.60                                  # 助推器中心半径
BZ = 3.95                                               # 助推器滑轨下端
FRONT = -math.pi / 2

# ------------------------------------------------------------------ 悬停分层
EX, EY = 1.24, 1.24
LAY = dict(foot=2.4, screw=4.2, rib=6.6, wall=10.4, cell=14.2, chip=14.2, board=18.2, pipe=21.4, flex=22.9, tray=24.2, mech=25.8, deck=29.4, ring=33.0, key=36.6)
LLAY = dict(rib=-14., rim=-9.2, back=-4.4, emit=0., glass=4.4, bezel=8.8)
HLID = T(0, 31.0, 16.0) @ np.block([[LID[:3, :3], np.zeros((3, 1))], [np.zeros((1, 3)), np.ones((1, 1))]])

class B:
    def __init__(s): s.p = []
    def add(s, kind, mesh, home, rocket, hover, order): s.p.append(dict(kind=kind, mesh=mesh, home=home, rocket=rocket, hover=hover, order=order)); return s.p[-1]
    def base(s, kind, mesh, home, rocket, order, lay, dz=0., e=None, about=None):
        """机身零件。悬停：平面上按比例散开，竖直方向归到所在的层。about=跟着谁一起散（成组零件保持组形）。"""
        h = home.copy(); h[2, 3] += ZB; ex, ey = e or (EX, EY); v = h.copy(); cx, cy = about if about else (h[0, 3], h[1, 3])
        v[0, 3] = cx * ex + (h[0, 3] - cx); v[1, 3] = cy * ey + (h[1, 3] - cy); v[2, 3] = LAY[lay] + dz
        return s.add(kind, mesh, h, rocket, v, order)
    def lid(s, kind, mesh, loc, rocket, order, lay, dz=0., e=(1.24, 1.16)):
        v = loc.copy(); v[0, 3] *= e[0]; v[1, 3] = (v[1, 3] - YC) * e[1] + YC; v[2, 3] = LLAY[lay] + dz
        return s.add(kind, mesh, LID @ loc, rocket, HLID @ v, order)

def comps(w, h, seed, chips, n, tall):
    """在 w×h 的板上摆元件，返回 (种类, 网格, x, y, 转角)。先放大件，小电容电阻成排绕着放，不重叠。"""
    r = random.Random(seed); out, box = [], []
    def free(x, y, a, b, g=.018): return abs(x) + a / 2 < w / 2 - .05 and abs(y) + b / 2 < h / 2 - .05 and all(abs(x - X) > (a + A) / 2 + g or abs(y - Y) > (b + Bb) / 2 + g for X, Y, A, Bb in box)
    def put(kind, mesh, x, y, a, b, rot=0.): out.append((kind, mesh, x, y, rot)); box.append((x, y, a, b))
    for (mesh, a, b, x, y, kind) in chips: put(kind, mesh, x, y, a, b)
    for (mesh, a, b, cnt, kind) in tall:
        k = t = 0
        while k < cnt and t < 400:
            t += 1; x, y = r.uniform(-w / 2, w / 2), r.uniform(-h / 2, h / 2)
            if free(x, y, a, b, .05): put(kind, mesh, x, y, a, b); k += 1
    k = t = 0
    while k < n and t < 30000:
        t += 1; kind, mesh, a, b = r.choice([('电容', 'cap', .25, .14), ('电容', 'cap', .25, .14), ('电阻', 'res', .23, .13), ('电容', 'bigcap', .35, .23)][:4 if t < 4000 else 3])
        rot = r.random() < .5; A, Bb = (b, a) if rot else (a, b); x = round(r.uniform(-w / 2, w / 2) / .02) * .02; y = round(r.uniform(-h / 2, h / 2) / .02) * .02; run = r.randint(2, 6)
        for j in range(run):                       # 成排
            X, Y = (x + j * (A + .04), y) if rot else (x, y + j * (Bb + .04))
            if k < n and free(X, Y, A, Bb): put(kind, mesh, X, Y, A, Bb, math.pi / 2 if rot else 0.); k += 1
    return out

def build_parts():
    b = B(); I4 = np.eye(4)
    # ================================================== 上下两面铝条 68 根
    lids = [T((i - (NR - 1) / 2) * RP, YC, LS - LT + RT) @ FLIP for i in range(NR)]
    bots = [T((i - (NR - 1) / 2) * RP, 0, RT) @ FLIP for i in range(NR)]
    zc = ZS + RL / 2; slots = []
    for i in range(N_OUT): az = FRONT + (i + .5) * 2 * math.pi / N_OUT; slots.append((wall(az, R_OUT, zc), 40 + (i % 2) * .5 + i / N_OUT * 6, '桶板'))
    for i in range(N_IN): az = FRONT + i * 2 * math.pi / N_IN; slots.append((wall(az, R_IN, ZN - .02 - RL / 2), 20 + i / N_IN * 6, '内胆'))
    for az in DIAG:
        for sd in (1, -1): slots.append((finp(az, R_OUT + RT + .02 + RW / 2, zc, .001, sd), 50, '翼根'))
    for ba in (0, math.pi):
        for v in (0, 1, 2):
            a = math.pi / 2 + v * 2 * math.pi / 3; c = T(BO * math.cos(ba), 0, BZ + RL / 2) @ Rz(a)
            for sd in (0, 1):     # 背靠背两根，正面朝外 / 朝里
                r0 = .835 + RT; q = wall(0, r0 + .0005, 0) if sd else M((0, -1, 0), (0, 0, 1), (-1, 0, 0), (r0 - .0005, 0, 0)); slots.append((c @ q, 60 + v * .5, '助推滑轨'))
    # 上盖 34 根给外圈 26 + 翼根 8；底壳 34 根给内胆 22 + 助推滑轨 12
    top = slots[:26] + slots[48:56]; bot = slots[26:48] + slots[56:]
    # 相邻的条飞到相邻的位置：外圈按角度顺序取中间 26 根，两侧各 4 根做翼根
    li = list(range(4, 30)) + [0, 1, 32, 33, 2, 3, 30, 31]; 
    for (R, o, _), i in zip(top, li): b.lid('铝条', 'rib', lids[i], R, o, 'rib')
    bi = list(range(6, 28)) + [28, 29, 30, 31, 32, 33, 0, 1, 2, 3, 4, 5]
    for (R, o, _), i in zip(bot, bi): b.base('铝条', 'rib', bots[i], R, o, 'rib')

    # ================================================== 螺丝：底壳每根条两颗，火箭上还是把条板钉住
    sc = []
    for i in range(NR):
        for y in (-1, 1): sc.append(T((i - (NR - 1) / 2) * RP, y * (RL / 2 - .45), 0) @ FLIP)
    sr = []
    for i in range(N_OUT):
        az = FRONT + (i + .5) * 2 * math.pi / N_OUT
        for z in (ZS + .42, ZT - .42): sr.append((wall(az, R_OUT + RT, z), 47 + i / N_OUT))
    for az in DIAG:
        for k, z in enumerate((ZT - .5, ZT - 5.)): sr.append((finp(az, R_OUT + RT + .02 + RW / 2, z, RT, 1 if k == 0 else 1), 52))
    for ba in (0, math.pi):
        for z in (11.0, 23.2):
            for t in (-1, 1): sr.append((upright(ba, BO, z + DT) @ T(-1.35, t * 1.50, 0), 64))
    for h, (R, o) in zip(sc, sr): b.base('螺丝', 'screw', h, R, o, 'screw')
    # 上盖里面每根条也有两颗：火箭上是桶板中段的两排铆钉，剩下的钉推力板和助推器面板
    sr = []
    for i in range(N_OUT):
        az = FRONT + (i + .5) * 2 * math.pi / N_OUT
        for z in {0: (24.0, 28.7), 25: (24.0, 28.7), 12: (27.7, 28.5), 13: (27.7, 28.5)}.get(i, (ZS + 7.2, ZS + 14.4)): sr.append((wall(az, R_OUT + RT, z), 47.2 + i / N_OUT))
    DOWN = M((1, 0, 0), (0, -1, 0), (0, 0, -1), (0, 0, 0))
    for az in DIAG:
        for t in (-1, 1): sr.append((upright(az, 0, ZS - .26) @ Rz(-math.pi / 4) @ T(3.85, 0, 0) @ T(0, t * 3.0, 0) @ DOWN, 17.5))
    for ba in (0, math.pi):
        for z in (11.0, 23.2):
            for t in (-1, 1): sr.append((upright(ba, BO, z) @ T(1.35, t * 1.50, 0) @ DOWN, 64.2))
    n = 0
    for i in range(NR):
        for y in (-1, 1): b.lid('螺丝', 'screw', T((i - (NR - 1) / 2) * RP, YC + y * (RL / 2 - .45), LS - LT + RT), sr[n][0], sr[n][1], 'rib', dz=2.6); n += 1

    # ================================================== 喇叭套环：一拉变箭头 / 喷管 / 助推器头尾
    pc = [(-(IX - PALM / 2 - .02), -IY + PALM / 2 + .02), (IX - PALM / 2 - .02, -IY + PALM / 2 + .02)]; ZR = DECK - .01 - RH
    for sd in (0, 1):
        for i in range(len(BIG)):
            h = T(*pc[sd], ZR)
            if sd == 0: R = T(0, 0, ZN + i * NOSE_RISE); o = 90 + i * .5
            else: R = T(0, 0, BELL_Z + min(i, 9) * BELL_RISE); o = 6 + i * .3
            b.base('喇叭环', 'ringB%d' % i, h, R, o, 'ring')
    tw = [(sx * 13.88, y) for sx in (-1, 1) for y in (-.85, 2.35)]
    for q, (x, y) in enumerate(tw):
        ba = math.pi if x < 0 else 0.; nose = q % 2
        for i in range(len(SML)):
            R = upright(ba, BO, BZ + RL + .40 + i * .74) if nose else upright(ba, BO, .90 + min(i, 3) * .55)
            b.base('高音环', 'ringS%d' % i, T(x, y, ZR), R, (66 + i * .3) if nose else 58 + i * .1, 'ring')
        b.base('高音单元', 'tweeter', T(x, y, .36), upright(ba, BO, BZ + RL + .04) if nose else upright(ba, BO, BZ - .37), 65.8 if nose else 59, 'chip', dz=.8)
        b.base('高音面板', 'twplate', T(x, y, DECK - DT), upright(ba, BO, 23.2 if nose else 11.0) @ Rz(math.pi / 2), 63, 'deck')
    for sd in (0, 1):
        b.base('低音单元', 'woofer', T(*pc[sd], .36), T(0, 0, ZN - .5 if sd == 0 else ZS + .30), 28 if sd == 0 else 14, 'chip', dz=.8)
        b.base('掌托面板', 'palm', T(*pc[sd], DECK - DT), T(0, 0, ZS - .135 - sd * .125), 16 + sd, 'deck')

    # ================================================== 键盘：一排卷成一圈
    KY5 = -IY + PALM + .06 + .05 + U / 2; ZC = 1.45; RC = R_IN + RT + .115
    rowz = lambda r: ZK + (5 - r) * U + U / 2 if r else ZFN + .45
    ky = lambda r: KY5 + (5 - r) * U if r else KY5 + 4 * U + U / 2 + .45
    sidek = [i for i, k in enumerate(KEYS) if 'side' in k]; sl = {j: 4.5 + n for n, j in enumerate(sidek)}
    for i, k in enumerate(KEYS):
        r = k['row']
        if 'side' in k: sx, n = k['side']; x, y = sx * 13.88 + (n - .5) * U, ky(1); u = sl[i]
        else: x, y, u = -KW / 2 + k['x'] * U, ky(r), k['x']
        big = k['label'] == 'SPACE'
        az = FRONT + (u - 4.1) * 2 * math.pi / 15       # QWERTY 朝镜头
        R = wall(FRONT, R_OUT + RT + .115, ZT - .30 - k['w'] / 2, -math.pi / 2) if big else wall(az, RC, rowz(r))
        o = 88.5 if big else 70 + (5 - r) * 3 + u * .15; H = T(x, y, ZC)
        b.base('键帽', 'key%d' % i, H, R, o, 'key')
        gp = dict(about=(x, y))
        if r: b.base('剪刀脚', 'sciss', H @ T(0, 0, -.10), R @ T(0, 0, -.10), o - .3, 'mech', dz=1.0, **gp)
        b.base('剪刀脚', 'sciss2', H @ T(0, 0, -.065), R @ T(0, 0, -.065), o - .3, 'mech', dz=.5, **gp)
        b.base('硅胶帽', 'dome', H @ T(0, 0, -.10), R @ T(0, 0, -.10), o - .3, 'mech', **gp)
        nl = max(1, int(k['u'] + .01)) if not big else 4
        for j in range(nl): L = T((j - (nl - 1) / 2) * U * .98 + .24, (-.27 if r else -.16), -.10); b.base('背光灯珠', 'led', H @ L, R @ L, o - .25, 'mech', dz=-.5, **gp)
        if big: b.base('平衡杆', 'stab', H @ T(0, -.55, -.06) @ LONGX, R @ T(0, -.55, -.06) @ LONGX, o - .2, 'mech', dz=.7, **gp)

    # ================================================== 屏幕：竖条模块，错开排成后掠翼，两面都亮
    ZG = LS - .08
    for f, az in enumerate(DIAG):
        near = az < 0                                  # 朝镜头那一侧用屏幕下半截（暖色）
        for k in range(6):
            zz = .20 + (5 - k) * STEP + TH / 2; rho = RHO0 + (k + .5) * TW
            for sd in (1, -1):
                viewer = (sd * math.cos(az)) < 0       # 法线 y 分量 = cos(az)*sd
                row = 0 if viewer else 1
                # 从翼面外侧看，壁纸左右顺序不乱
                col = f * 6 + (k if sd < 0 else 5 - k)
                for lay, mesh, z0, th, off, d in (('glass', 'tglass', ZG, .06, .345, '屏幕玻璃'), ('emit', 'temit%d_%d' % (col, row), ZG - .055, .05, .290, '发光层'), ('back', 'tback', ZG - .14, .08, .205, '屏幕背板')):
                    loc = T((col - (TC - 1) / 2) * TW, YC + (row - .5) * TH, z0)
                    b.lid(d, mesh, loc, finp(az, rho, zz, .245 + (off - .205), sd), 54 + k * .5 + {'back': 0, 'emit': .1, 'glass': .2}[lay] + f * .02, lay)
                bk = T((col - (TC - 1) / 2) * TW, YC + (row - .5) * TH, ZG - .14); br = finp(az, rho, zz, .245, sd)
                for kd, mesh, x, y in (('驱动芯片', 'drvic', 0, 1.7), ('电阻', 'res', -.36, 1.55), ('电阻', 'res', .36, 1.55), ('电阻', 'res', 0, -1.7), ('电阻', 'res', 0, 1.2)):
                    L = T(x, y, -.014) @ FLIP; b.lid(kd, mesh, bk @ L, br @ L, 53.9 + k * .5, 'back', dz=-.8)
    # 边框条 → 尾翼前缘、后缘的骨；摄像头那条留在箭身里
    geo.reg('bezel', lambda: geo.barmesh(.50, .18, 11.96, 'bezel', .02)); geo.reg('bezelS', lambda: geo.barmesh(.32, .18, 10.26, 'bezel', .02)); geo.reg('bezelM', lambda: geo.barmesh(.50, .18, 7.38, 'bezel', .02))
    q = 0; ang = math.atan2(TW, STEP); span = 6 * TW
    for sy in (-1, 1):
        for sx in (-1, 1):
            az = DIAG[q]; c, s = math.cos(az), math.sin(az)
            d = np.array([c * TW, s * TW, -STEP]); d /= np.linalg.norm(d); n = np.array([-s, c, 0]); x = np.cross(d, n)
            up = np.cross(n, d) if np.cross(n, d)[2] > 0 else -np.cross(n, d)      # 前缘朝外上方
            mid = np.array([c * (RHO0 + span / 2), s * (RHO0 + span / 2), .20 + 2.5 * STEP + TH]) + up * (.5 * TW * math.cos(ang) * 1.0 - .25)
            b.lid('屏幕边框', 'bezel', T(sx * 9.72, YC + sy * (TH + .26), LS - .10) @ LONGX, M(x, d, n, mid + d * .5), 53.5, 'bezel')
            # 后缘骨：比台阶略平一点，里端钻在推力板角下面，外端落在脚垫上面
            p0, dz2 = np.array([c * 5.75, s * 5.75, 7.70]), 7.34; dr = math.sqrt(10.26 ** 2 - dz2 ** 2); d2 = np.array([c * dr, s * dr, -dz2]) / 10.26; x2 = np.cross(d2, n)
            b.lid('屏幕边框', 'bezelS', T(sx * 15.53, YC + sy * 5.15, LS - .10), M(x2, d2, n, p0 + d2 * 5.13), 53.6, 'bezel')
            q += 1
    b.lid('摄像头', 'camera', T(0, YC + TH + .26, LS - .19), wall(FRONT, .95, 14.0, math.pi / 2) , 8, 'bezel')
    b.lid('屏幕边框', 'bezelM', T(0, YC - TH - .26, LS - .10) @ LONGX, wall(FRONT, 1.1, 22.5), 8, 'bezel')

    # ================================================== 电芯 → 两侧助推器
    cells = [T((i - 4) * 1.085, -6.9, .76) for i in range(9)] + [T((i - 1) * 6.34, y, .76) @ LONGX for y in (-2.68, -1.62, -.56) for i in range(3)]
    n = 0
    for ba in (0, math.pi):
        for lev in range(3):
            for v in range(3):
                a = -math.pi / 2 + v * 2 * math.pi / 3; R = T(BO * math.cos(ba), 0, BZ + .05 + 3.16 + lev * 6.33) @ Rz(a) @ T(.6005, 0, 0) @ M((0, 1, 0), (0, 0, 1), (1, 0, 0), (0, 0, 0))
                b.base('电芯', 'cell', cells[n], R, 61 + lev + v * .1, 'cell'); n += 1

    # ================================================== 风扇 → 两级涡轮
    NB = 33
    for s, sx in enumerate((-1, 1)):
        h = T(sx * 10.9, 5.6, .36); zf = [6.60, 7.50][s]; R0 = T(0, 0, zf); ab = (sx * 10.9, 5.6)
        b.base('风扇架', 'fanframe', h @ T(0, 0, -.035), R0 @ T(0, 0, -.035), 11 + s, 'cell', dz=-1.0, about=ab)
        b.base('风扇轮毂', 'hub', h, R0, 11.2 + s, 'cell', about=ab)
        for k in range(NB): a = 2 * math.pi * k / NB; b.base('风扇叶', 'blade', h @ Rz(a), R0 @ Rz(a), 11.3 + s + k / NB * .6, 'cell', about=ab)
    # ================================================== 散热铜管 → 喷管外的冷却管
    for k in range(6):
        sx = -1 if k < 3 else 1; j = k % 3; az = rad((90, 150, 210, 270, 330, 30)[k]); t = rad(33); c, s = math.cos(t), math.sin(t)
        loc = T(4.05, 6.25, .84) @ Rz(t) @ T(0, (j - 1) * .42, 0)
        if sx < 0: loc = FLIP @ T(4.05, 6.25, -.84) @ Rz(t) @ T(0, (j - 1) * .42, 0)
        ca, sa = math.cos(az), math.sin(az); R = M((0, 0, 1), (ca, sa, 0), (-sa, ca, 0), (geo.PC[0] * ca, geo.PC[0] * sa, geo.PC[1]))   # 局部 x→上，y→径向；z = x×y
        R[:3, 2] = np.cross(R[:3, 0], R[:3, 1]); b.base('散热铜管', 'pipe', loc, R, 13 + k * .2, 'pipe', e=(1.24, 1.24))
    # ================================================== 散热铜片 → 箭身中间那道铜环
    NF = 50
    for s, sx in enumerate((-1, 1)):
        for k in range(NF):
            x = sx * (4.95 + k * .205); h = M((0, 1, 0), (0, 0, 1), (1, 0, 0), (x, 9.15, 1.35)); az = FRONT + (s * NF + k) * 2 * math.pi / (2 * NF); ca, sa = math.cos(az), math.sin(az)
            R = M((0, 0, 1), (ca, sa, 0), (-sa, ca, 0), ((R_IN + RT + .32) * ca, (R_IN + RT + .32) * sa, ZCU + .5)); R[:3, 2] = np.cross(R[:3, 0], R[:3, 1])
            b.base('散热片', 'fin', h, R, 48 + (s * NF + k) / 50, 'cell', dz=.4)

    # ================================================== 电路板 12 小块 → 仪器舱一圈；两长条 → 前后线槽
    ZPB = .34
    def board(w, h, seed, H, R, o, cs, n, tall, kind='电路板'):
        key = geo.reg('pcb_%d' % seed, lambda: geo.pcb(w, h, seed)); p = H[0, 3], H[1, 3]
        b.base(kind, key, H, R, o, 'board', about=p)
        for j, (kd, mesh, x, y, rot) in enumerate(comps(w, h, seed, cs, n, tall)):
            L = T(x, y, .10) @ Rz(rot); lift = {'芯片': 1.5, '处理器': 1.8}.get(kd, .75)
            b.base(kd, mesh, H @ L, R @ L, o + .1 + j * .004, 'board', dz=.10 + lift, about=p)
    for a, nm, w, h in (('icA', 'icA', .95, .95), ('icB', 'icB', 1.3, .62), ('icC', 'icC', .55, .55)): geo.reg(a, lambda w=w, h=h: geo.ic(w, h))
    for k in range(12):
        col, row = k % 6, k // 6; x = (-6.1, -4.3, -2.5, 2.5, 4.3, 6.1)[col]; H = T(x, 3.975 + row * 1.85, ZPB); az = FRONT + (k + .5) * 2 * math.pi / 12
        chip = [('icA', 1.0, 1.1, 0, .12, '芯片')] if k % 2 == 0 else [('icB', 1.35, .78, 0, .42, '芯片'), ('icC', .6, .7, -.45, -.42, '芯片')]
        board(1.78, 1.83, 100 + k, H, wall(az, R_IN + RT + .01, ZP + .925), 85 + k * .1, chip, 42, [('ind', .5, .5, 1, '电感')] if k % 2 else [])
    ch = [('icA', 1.0, 1.1, -5.2, 0, '芯片'), ('icB', 1.35, .78, -2.6, .35, '芯片'), ('icA', 1.0, 1.1, 0, 0, '芯片'), ('icB', 1.35, .78, 2.4, -.35, '芯片'), ('icA', 1.0, 1.1, 5.2, 0, '芯片')]
    zs = ZS + .55 + 7.02
    board(14.02, 1.83, 200, T(0, 2.125, ZPB), wall(FRONT, R_OUT + RT + .01, zs, -math.pi / 2), 49, ch, 170, [('ind', .5, .5, 6, '电感'), ('can', .36, .36, 12, '电解电容')])
    board(14.02, 1.83, 201, T(0, 7.675, ZPB), wall(-FRONT, R_OUT + RT + .01, zs, -math.pi / 2), 49.2, ch[::2], 190, [('ind', .5, .5, 8, '电感')])
    Hc, Rc = T(0, 4.9, ZPB), wall(-FRONT, R_OUT + RT + .01, zs + 7.02 + 2.2)
    board(3.18, 3.68, 202, Hc, Rc, 49.5, [('pkg', 2.45, 2.45, 0, 0, '处理器')], 60, [])
    b.base('导热铜板', 'cold', Hc @ T(0, 0, .225), Rc @ T(0, 0, .225), 49.9, 'board', dz=2.9)

    # ================================================== 转轴 → 尾翼支架
    for k in range(4):
        x = (-11.90, -9.35, 9.35, 11.90)[k]; az = DIAG[k]; zt = .2 + 5 * STEP + TH + .42
        b.base('转轴', 'barrel', T(x, HY, HZ) @ XCYL, upright(az, RHO0 + .36, zt + 1.25), 57.5, 'wall', dz=2.0, e=(1.24, 1.3))
        b.base('转轴芯', 'pin', T(x, HY, HZ) @ XCYL, upright(az, RHO0 + .36, zt + 2.45), 57.7, 'wall', dz=1.0, e=(1.24, 1.3))
        lf = geo.reg('leaf', lambda: geo.plate(geo.G(), .88, 2.38, .07, .1, .012, 3).done('leaf', ['steel']))
        RL1 = finp(az, RHO0 - .52, zt + 1.25, .222, 1); RL2 = finp(az, RHO0 - .52, zt + 1.25, .222, -1)
        H1 = T(x, 10.25, 1.44) @ LONGX; H2 = T(x, LY0 + 1.05, LS - .42) @ LONGX
        b.base('转轴片', lf, H1, RL1, 57, 'wall', dz=2.0); b.lid('转轴片', lf, H2, RL2, 57, 'rim', dz=1.4)
        for t in (-.8, .8):
            L = T(0, t, .07); b.base('小螺丝', 'screwS', H1 @ L, RL1 @ L, 57.8, 'wall', dz=2.7); b.lid('小螺丝', 'screwS', H2 @ L, RL2 @ L, 57.8, 'rim', dz=2.1)
    for sx in (-1, 1):
        b.base('转轴套管', 'spine', T(sx * 4.03, HY, HZ) @ XCYL, upright(FRONT + sx * rad(17.5), R_OUT + RT + .35, ZS + 4.6), 51, 'wall', dz=2., e=(1.24, 1.3))
        b.base('转轴套管', 'spineS', T(sx * 14.19, HY, HZ) @ XCYL, upright(0 if sx > 0 else math.pi, BO, BZ + RL - 1.05), 65, 'wall', dz=2., e=(1.24, 1.3))
    for k in range(4):
        sx, sy = ((-1, -1), (1, -1), (1, 1), (-1, 1))[k]; b.base('脚垫', 'foot', T(sx * 13.8, sy * 9.0, -ZB), upright(DIAG[k], RHO0 + 5.5 * TW, 0), 5.5, 'foot')
        # 四个圆角：推力板四角的靴子
        rz = (math.pi, -math.pi / 2, 0, math.pi / 2)[k]; az = DIAG[k]
        b.base('机身圆角', 'cornerB', T(sx * (IX - .5), sy * (IY - .5), 0) @ Rz(rz), upright(az, 4.50, ZS - .28 - DECK, -math.pi / 4), 15, 'wall')
        b.lid('上盖圆角', 'cornerL', T(sx * (IX - .5), YC + sy * (IY - .5), LS - LT) @ Rz(rz), upright(az, 4.50, ZS - .30 - DECK - LT, -math.pi / 4), 15.3, 'rim')

    # ================================================== 接口铁壳 → 姿态喷口
    for k in range(6):
        sx = (-1, 1)[k % 2]; y = (9.3, 6.2, 4.2)[k // 2]; h = T(sx * (IX - .66), y, .84) @ (M((0, sx, 0), (0, 0, 1), (sx, 0, 0), (0, 0, 0)))
        az = (DIAG + [FRONT, -FRONT])[k]; b.base('接口', 'usb', h, wall(az, 4.06, ZCU + .5), 87 + k * .1, 'wall', dz=.3)

    # ================================================== 边框、面板 → 箭身里的龙骨
    ins = lambda d, x, z, turn=0.: M((1, 0, 0), (0, 0, 1), (0, -1, 0), (x, d, z)) @ Rz(turn)     # 局部厚度朝 y，长边竖着
    Z0 = 9.0; H3 = 15.2
    pt = geo.reg('ported', lambda: geo.ported(2 * IY - 1.04, WT - .01, DECK - .03)); wl = geo.reg('wallF', lambda: geo.barmesh(WT - .01, DECK - .03, IX - .52))
    EDGE = M((0, 0, 1), (0, 1, 0), (-1, 0, 0), (0, 0, 0))      # 截面立着 → 躺平
    for sx in (-1, 1):
        h = T(sx * (IX + WT / 2), 0, DECK / 2) @ (FLIP if sx < 0 else I4); b.base('侧墙', pt, h, ins(1.12, sx * .9, Z0 + 10.4) @ EDGE, 9, 'wall')
        for q, sy in enumerate((-1, 1)):
            h = T(sx * (IX - .5) / 2, sy * (IY + WT / 2), DECK / 2) @ LONGX; b.base('前后墙', wl, h, ins(.58, sx * .9, Z0 + 7.65 + q * 15.3) @ EDGE, 9.2, 'wall')
    rl = geo.reg('rimL', lambda: geo.barmesh(WT - .01, LT - .02, IX - .52)); rs = geo.reg('rimS', lambda: geo.barmesh(WT - .01, LT - .02, 2 * IY - 1.04))
    for sx in (-1, 1):
        b.lid('上盖边框', rs, T(sx * (IX + WT / 2), YC, LS - LT / 2), ins(1.66, sx * 1.25, Z0 + 10.4) @ EDGE, 9.4, 'rim')
        for q, sy in enumerate((-1, 1)): b.lid('上盖边框', rl, T(sx * (IX - .5) / 2, YC + sy * (IY + WT / 2), LS - LT / 2) @ LONGX, ins(1.66, sx * .41, Z0 + 7.65 + q * 15.3) @ EDGE, 9.5, 'rim')
    def slab(w, l, H, R, o=9.6, kind='面板', lay='deck', mk=None): b.base(kind, geo.reg('%s_%.2f_%.2f' % ('tray' if mk else 'slab', w, l), (lambda: geo.tray(w, l)) if mk else (lambda: geo.slab(w, l))), H, R, o, lay)
    yp = -IY + PALM / 2 + .02; zd = DECK - DT; cw = 2 * (IX - PALM - .05); sw = (cw - 12.5 - .10) / 2; vb = (PALM - 6.1 - .08) / 2
    b.base('触摸板', 'touchpad', T(0, yp, DECK - .145), ins(.06, 0, Z0 + 6.4, math.pi / 2), 7, 'deck', dz=1.0)
    for q, s in enumerate((-1, 1)):
        slab(sw, PALM - .02, T(s * (cw - sw) / 2, yp, zd), ins(-.68, s * .56, Z0 + 17.2))
        slab(vb, 12.5, T(0, yp + s * (PALM - vb) / 2, zd) @ LONGX, ins(-.68, s * .56, Z0 + 6.4))
    y0, y1 = KY5 + 4 * U + U / 2 + .92, IY - .02; ya, yb = 8.58, 9.72
    for q, s in enumerate((-1, 1)):
        slab(ya - y0, IX - .05, T(s * (IX - .01) / 2, (y0 + ya) / 2, zd) @ LONGX, ins(-.36, s * 1.06, Z0 + 7.9))
        slab(y1 - yb, IX - .05, T(s * (IX - .01) / 2, (yb + y1) / 2, zd) @ LONGX, ins(-.52, s * .57, Z0 + 7.9))
        slab(yb - ya - .04, .55, T(s * (IX - .30), (ya + yb) / 2, zd) @ LONGX, ins(-.52, s * .8, Z0 + 27.0))
        slab(3.58, y0 - 5.63 - .03, T(s * 13.88, (y0 + 5.63) / 2, zd), ins(-.36, s * .5, Z0 + 26.2, math.pi / 2))
        slab(3.58, 1.62, T(s * 13.88, KY5 + 4 * U, 1.28), ins(-.36, 0, Z0 + 17.9 + q * 3.7, math.pi / 2), 9.7, '键盘底板', 'tray', 1)
    slab(yb - ya - .04, 9.55, T(0, (ya + yb) / 2, zd) @ LONGX, ins(-.52, 0, Z0 + 21.0))
    for k in range(4):
        x = (k - 1.5) * 6.02; slab(5.99, KD - .03, T(x, KY5 + 4 * U / 2 + .45, 1.28), ins((.06, .06, -.02, -.02)[k] + .02, 0, Z0 + 12.8 + 4.5 + (k % 2) * 8.95), 7.5, '键盘底板', 'tray', 1)

    # ================================================== 排线、线束 → 箭身外的走线、箭身到助推器的脐带
    for k, x in enumerate((-1.3, 1.3, 3.7, -3.7)):          # 主板 → 屏幕转轴的四条排线；火箭上贴着空格键两旁，前后各两条
        az = (FRONT, FRONT, -FRONT, -FRONT)[k] + (-1, 1, -1, 1)[k] * 2 * 2 * math.pi / N_OUT
        b.base('排线', 'flex', T(x, 5.25, 1.045), wall(az, R_OUT + RT - .015, 24.3), 52.5 + k * .1, 'flex', e=(1.24, -.86))      # 悬停时往前挪，露在键盘底板外面
    for k in range(4):                                      # 主板 → 喇叭的四束同轴线
        sx, sy = ((-1, -1), (1, -1), (1, 1), (-1, 1))[k]; A, Bq = np.array([sx * 3.77, sy * 2.01, 0]), np.array([sx * 5.55, sy * 1.55, 0])
        u = (Bq - A) / np.linalg.norm(Bq - A); y = np.array([0, 0, 1.]); R = M(u, y, np.cross(u, y), (A + Bq) / 2 + y * (23.18 - geo.COAX_H / 2))
        b.base('线束', 'coax', T(sx * 6.22, (-8.55, -5.10)[k // 2], .62), R, 64.5 + k * .08, 'flex')

    # ================================================== 压轴的四颗：前后线槽各两颗，最后一颗在正面
    for k, (x, az, zz, o) in enumerate([(-1.38, -FRONT, zs - 7.29, 97), (1.38, -FRONT, zs + 7.195, 97.5), (-.46, FRONT, zs - 7.29, 98), (.46, FRONT, zs + 7.245, 100)]):      # 拧在板子外沿的铝条接缝上，不压小元件
        b.base('螺丝', 'screw', T(x, 0, 0) @ FLIP, wall(az, R_OUT + RT + .02, zz), o, 'screw')

    # 编号按先后，order 归一到 0–1
    P = b.p; rk = sorted(range(len(P)), key=lambda i: P[i]['order'])
    for n, i in enumerate(rk): P[i]['order'] = n / (len(P) - 1)
    for i, p in enumerate(P): p['id'] = i
    return P

if __name__ == '__main__':
    from collections import Counter
    P = build_parts(); c = Counter(p['kind'] for p in P); print(len(P), dict(c)); print('ZT %.2f ZK %.2f ZP %.2f ZN %.2f top %.2f' % (ZT, ZK, ZP, ZN, ZN + 13 * NOSE_RISE + RH))
