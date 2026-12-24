"""尺寸总表和键盘表（单位厘米）。电脑和火箭都从这里取数，改一处两边一起变。"""
import math
U = 1.60            # 键距
CELL = 256
FN_H = .80          # 功能键那排的键高
CAPG = .15          # 键缝
def _k(label, u, row, x, tone='dark', fs=None, h=None):
    w = u * U - CAPG; h = h or (U - CAPG)
    if fs is None: fs = .62 if len(label) == 1 else (.40 if len(label) < 4 else .34)
    return dict(label=label, u=u, row=row, x=x, w=w, h=h, tone=tone, fs=fs)
KEYS = []
def _row(row, items, h=None):
    x = 0
    for it in items:
        label, u = it[0], it[1]; tone = it[2] if len(it) > 2 else 'dark'; fs = it[3] if len(it) > 3 else None
        KEYS.append(_k(label, u, row, x + u / 2, tone, fs, h)); x += u
    assert abs(x - 15) < 1e-6, (row, x)
# 行号 0=功能键排 … 5=空格排。每一排都正好 15 格宽，火箭上一排卷成一圈
_row(0, [('esc', 1, 'orange', .30)] + [('F%d' % i, 1, 'dark', .32) for i in range(1, 13)] + [('ins', 1, 'dark', .30), ('del', 1, 'dark', .30)], FN_H - .10)
_row(1, [(c, 1) for c in '`1234567890-='] + [('back', 2, 'light')])
_row(2, [('tab', 1.5, 'light')] + [(c, 1) for c in 'QWERTYUIOP[]'] + [('\\', 1.5, 'light')])
_row(3, [('caps', 2, 'light')] + [(c, 1) for c in "ASDFGHJKL;'"] + [('enter', 2, 'orange')])
_row(4, [('shift', 2, 'light')] + [(c, 1) for c in 'ZXCVBNM,./'] + [('↑', 1), ('shift', 2, 'light')])
_row(5, [('ctrl', 1, 'light', .36), ('fn', 1, 'light', .40), ('opt', 1, 'light', .36), ('alt', 1, 'light', .38), ('SPACE', 4, 'orange', .92),
         ('alt', 1, 'light', .38), ('opt', 1, 'light', .36), ('ctrl', 1, 'light', .36), ('←', 1), ('↓', 1), ('→', 1), ('end', 1, 'light', .36)])
for i, (t, sx, k) in enumerate([('mic', -1, 0), ('mute', -1, 1), ('lock', 1, 0), ('on', 1, 1)]):   # 键盘两侧各两颗
    d = _k(t, 1, 5, 0, 'orange' if t == 'on' else 'light', .34); d['side'] = (sx, k); KEYS.append(d)

# ---- 电脑 ----
ZB = .20                                   # 脚垫高度
NR = 34; RP = .92; RW = .85; RT = .22; RL = 21.60       # 铝条：每面 34 根，条距、宽、厚、长
IX, IY = NR * RP / 2 + .06, RL / 2 + .02   # 机身内框半宽、半深
WT = .5                                    # 边框厚
PALM = 8.30                                # 掌托方板边长
KW, KD = 15 * U, 5 * U + .90
DECK = 1.72; DT = .12                      # C 面高度、板厚
OPEN = math.radians(107)
HY, HZ, HR = IY + WT + .37, 1.40, .33      # 转轴中心和半径
LT = .80; LS = -(DECK + .04 - HZ)          # 上盖厚、屏幕面在上盖坐标里的 z
LY0 = .42                                  # 上盖下沿离转轴
LD = 2 * IY + 2 * WT
TW, TH, TC, TR = 1.28, 10.30, 24, 2        # 屏幕模块：宽、高、列、行

# ---- 喇叭套环 ----
def rings(R, n, tip, t, s0):
    """n 个环（最后一个是实心尖）。返回每环 (下口外半径, 上口外半径)。上一环的下口外径 = 下一层上口内径，正好卡住。"""
    tot = R - tip - (n - 1) * t; m = n - 1
    k = (tot - m * s0) / (m * (m - 1) / 2); out = []; r = R
    for i in range(m):
        s = s0 + k * i; out.append((r, r - s)); r = r - s - t
    out.append((r, 0)); return out
RH = .95                                   # 环高，也就是平放时圆盘的厚度
BIG = rings(3.95, 14, .42, .095, .085)
SML = rings(1.35, 7, .26, .075, .075)
BIG_T, SML_T = .095, .075

# ---- 火箭 ----
N_OUT, N_IN = 26, 22
def poly_r(n, pitch): return pitch / 2 / math.tan(math.pi / n)
R_OUT = poly_r(N_OUT, RP)                  # 外圈条板的内切半径
R_IN = poly_r(N_IN, RP)
