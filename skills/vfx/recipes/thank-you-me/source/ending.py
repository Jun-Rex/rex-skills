"""收尾 33.6-39.0 秒: 抱团里抬头 -> 推开门、光涌出来 -> 从新年那边回头看，365 个自己在身后挥手。
三个镜头，剪辑点在 timing.py 的 K['手推门'] 和 K['挥手']。只由时间算画面。"""
import math
import numpy as np
from core import *
from act import *
from act import WOOD, PAPER, METAL, CARD, DARK, WARM
from scene import *
import world as W, crowd as Q, hugpile as G
from timing import S as TS, K

TA_, TB_, TC_, TE_ = TS['收'], K['手推门'], K['挥手'], TS['完']
SNOW = srgb('#EEF3FB'); I3 = np.eye(3)
COL = dict(red=SCARF)


def kf(t, ks):
    """一串数的关键帧 [(时刻, 值, 缓动)]"""
    return keys(t, [(k[0], dict(v=k[1])) + tuple(k[2:]) for k in ks])['v']


def mixc(a, b, k): return np.asarray(a) * (1 - k) + np.asarray(b) * k


# ================================================================ 手里的东西（那一天的东西）。c 手的位置, M 列: 右 前 上
def _stick(b, c, M, L, r, col, up=.5): cyl(b, c - M[:, 2] * L * (1 - up), c + M[:, 2] * L * up, r, col, m=8)
def _phone(b, c, M, k): phone(b, c + M[:, 2] * .06, M, .7)
def _clock(b, c, M, k):
    q = c + M[:, 2] * .10; cyl(b, q - M[:, 1] * .03, q + M[:, 1] * .03, .075, srgb('#E9B949'), m=16); cyl(b, q + M[:, 1] * .028, q + M[:, 1] * .036, .060, WHITE_, m=16)
    for s in (-1, 1): ell(b, q + M[:, 0] * .05 * s + M[:, 2] * .08, M, V(.03, .03, .024), srgb('#C98F2C'), n=6, m=9)
    tube(b, [q + M[:, 1] * .040, q + M[:, 1] * .040 + M[:, 2] * .04], .005, INK, m=5); tube(b, [q + M[:, 1] * .040, q + M[:, 1] * .040 + M[:, 0] * .03], .005, INK, m=5)
WHITE_ = srgb('#F2EFE8')
def _shoe(b, c, M, k):
    q = c + M[:, 2] * .07; n = 9; u = np.linspace(-1, 1, n); w = np.sqrt(np.maximum(1 - u**4, 1e-6)) * .062; h = np.sqrt(np.maximum(1 - u**4, 1e-6)) * np.interp(u, [-1, -.1, 1], [.060, .056, .038])
    loft(b, q + (u * .10)[:, None] * M[:, 0] + (h - .04)[:, None] * M[:, 2], w[:, None] * M[:, 1], h[:, None] * M[:, 2], 12, k, rough=.45)
    loft(b, q + (u * .104)[:, None] * M[:, 0] - .036 * M[:, 2], w[:, None] * 1.05 * M[:, 1], np.full((n, 1), .013) * M[:, 2], 12, WHITE_)
def _cup(b, c, M, k): cyl(b, c - M[:, 2] * .02, c + M[:, 2] * .10, .034, WHITE_, r2=.042, m=12); cyl(b, c + M[:, 2] * .10, c + M[:, 2] * .118, .045, k, m=12)
def _mug(b, c, M, k): mug(b, c + M[:, 2] * .05, M, k)
def _pan(b, c, M, k): cyl(b, c, c + M[:, 2] * .15, .016, DARK, m=8); q = c + M[:, 2] * .27; cyl(b, q - M[:, 1] * .02, q + M[:, 1] * .02, .125, srgb('#4A4E58'), m=20, rough=.35)
def _hammer(b, c, M, k): _stick(b, c, M, .26, .013, WOOD, .75); q = c + M[:, 2] * .19; rbox(b, q, M, V(.13, .045, .045), METAL, r=.010, rough=.3)
def _dumb(b, c, M, k):
    cyl(b, c - M[:, 0] * .09, c + M[:, 0] * .09, .015, METAL, m=8)
    for s in (-1, 1): cyl(b, c + M[:, 0] * .065 * s, c + M[:, 0] * .115 * s, .052, DARK, m=14)
def _box(b, c, M, k): carton(b, c, M, V(.27, .20, .19))
def _boxplant(b, c, M, k):
    carton(b, c, M, V(.28, .21, .18), tape=False)
    for a, h in ((-.05, .16), (.02, .20), (.07, .14)): p = c + M @ V(a, 0, .09); tube(b, [p, p + M @ V(a * .5, 0, h * .6), p + M @ V(a * 1.3, .02, h)], .007, srgb('#3F7D4A'), m=5); ell(b, p + M @ V(a * 1.4, .02, h), M @ ry(a * 500), V(.030, .012, .055), srgb('#58A65E'), n=7, m=9)
def _carrot(b, c, M, k): lathe(b, c, M, [(-.03, 0), (-.03, .028), (.02, .030), (.14, .004), (.14, 0)], srgb('#F08A35'), m=10)
def _snowm(b, c, M, k): ell(b, c + M[:, 2] * .02, M, V(.07, .07, .065), SNOW, n=9, m=12); ell(b, c + M[:, 2] * .11, M, V(.05, .05, .048), SNOW, n=8, m=12); ell(b, c + M @ V(0, .055, .11), M, V(.008, .022, .008), srgb('#F08A35'), n=5, m=7); [ell(b, c + M @ V(s * .017, .045, .125), M, V(.006, .006, .006), INK, n=5, m=6) for s in (-1, 1)]
def _cloth(b, c, M, k, t=0.):
    U, Z = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 6)); s = U.ravel(); z = Z.ravel(); w = .030 * np.sin(s * 7 - t * 9 + z * 2) * s; P = c + np.outer(s * .30, M[:, 0]) + np.outer(w, M[:, 1]) + np.outer(.03 - z * .20 - s * s * .05, V(0, 0, 1)); b.add(P, grid_faces(6, 9, False), k)
def _keys(b, c, M, k): torus(b, c + M[:, 2] * .06, np.stack([M[:, 0], M[:, 2], M[:, 1]], 1), .032, .006, METAL, n=14, m=5); [tube(b, [c + M[:, 2] * .09, c + M @ V(a, 0, .16)], .009, srgb(h), m=5) for a, h in ((-.03, '#D9B34A'), (.02, '#9AA3AD'))]
def _brush(b, c, M, k): _stick(b, c, M, .20, .009, k, .8); rbox(b, c + M @ V(0, .014, .14), M, V(.018, .022, .05), WHITE_, r=.004)
def _shovel(b, c, M, k): _stick(b, c, M, .75, .013, WOOD, .45); rbox(b, c + M[:, 2] * .42, M, V(.20, .03, .20), METAL, r=.02, rough=.35)
def _bag(b, c, M, k): bag(b, c, np.stack([M[:, 0], np.cross(V(0, 0, 1), M[:, 0]), V(0, 0, 1)], 1), V(.17, .09, .18), WHITE_ * .3 + k * .7)
def _tissue(b, c, M, k): ell(b, c + M[:, 2] * .05, M @ ry(20), V(.045, .012, .055), WHITE_, n=6, m=8)
def _duck(b, c, M, k): y = srgb('#F6C945'); ell(b, c + M[:, 2] * .06, M, V(.055, .07, .045), y, n=8, m=12); ell(b, c + M @ V(0, .03, .125), M, V(.036, .036, .036), y, n=8, m=12); ell(b, c + M @ V(0, .07, .12), M, V(.018, .018, .008), srgb('#EE8B2E'), n=5, m=8)
def _mirror(b, c, M, k): _stick(b, c, M, .10, .012, k * .7, .8); q = c + M[:, 2] * .16; cyl(b, q - M[:, 1] * .008, q + M[:, 1] * .008, .078, k * .7, m=20); cyl(b, q + M[:, 1] * .006, q + M[:, 1] * .012, .064, srgb('#DCEBF5'), m=20, rough=.08)
def _keyb(b, c, M, k): rbox(b, c + M[:, 2] * .05, M, V(.26, .022, .10), srgb('#D8DCE2'), r=.008); [rbox(b, c + M @ V(-.085 + .057 * x, .013, .025 + .025 * z), M, V(.046, .010, .018), srgb('#8893A2'), r=.003) for x in range(4) for z in range(3)]
def _car(b, c, M, k): rbox(b, c + M[:, 2] * .05, M, V(.15, .07, .045), srgb('#5DA7C4'), r=.018); rbox(b, c + M[:, 2] * .085, M, V(.08, .06, .04), srgb('#CFE6EF'), r=.015); [cyl(b, c + M @ V(x, -.04, .028), c + M @ V(x, .04, .028), .020, DARK, m=9) for x in (-.045, .045)]
def _pot(b, c, M, k): lathe(b, c - M[:, 2] * .05, M, [(0, 0), (0, .045), (.09, .062), (.09, 0)], srgb('#C77B4F'), m=14); [ell(b, c + M @ V(.045 * math.sin(a), .045 * math.cos(a), .09 + .02 * (a % 2)), M @ rz(-a * 57) @ rx(28), V(.022, .012, .055), srgb('#5FA95A'), n=6, m=8) for a in (0, 1.6, 3.1, 4.6)]
def _case(b, c, M, k): rbox(b, c - M[:, 2] * .22, M, V(.24, .13, .33), k * .8 + .05, r=.035); tube(b, [c + M @ V(-.05, 0, -.07), c + M @ V(-.05, 0, .0), c + M @ V(.05, 0, .0), c + M @ V(.05, 0, -.07)], .009, METAL, m=6)
def _gift(b, c, M, k): q = c + M[:, 2] * .08; rbox(b, q, M, V(.13, .13, .11), srgb('#8FC1B5'), r=.010); rbox(b, q, M, V(.133, .026, .113), srgb('#F4D27A'), r=.004); rbox(b, q, M, V(.026, .133, .113), srgb('#F4D27A'), r=.004); [ell(b, q + M @ V(s * .03, 0, .07), M @ ry(s * 40), V(.030, .012, .018), srgb('#F4D27A'), n=6, m=8) for s in (-1, 1)]
def _plate(b, c, M, k): cyl(b, c + M[:, 2] * .01, c + M[:, 2] * .025, .10, WHITE_, r2=.125, m=18); [ell(b, c + M @ V(.055 * math.cos(a), .055 * math.sin(a), .042), M @ rz(a * 57), V(.034, .020, .022), srgb('#F4E6C6'), n=6, m=9) for a in (0, 1.25, 2.5, 3.75, 5.)]
def _spark(b, c, M, k, t=0.):
    _stick(b, c, M, .22, .005, METAL, .9); q = c + M[:, 2] * .20; ell(b, q, I3, V(.016, .016, .016), V(1, .9, .6), n=5, m=7, emit=12)
    g = np.random.default_rng(int(t * 24) + 7)
    for _ in range(14): d = norm(g.normal(size=3)); r = g.uniform(.03, .11); tube(b, [q + d * r * .5, q + d * r], .0032, V(1, .78, .35), m=4, cap=1, emit=9)
def _rod(b, c, M, k): tube(b, [c - M[:, 2] * .22, c + M[:, 2] * .45, c + M[:, 2] * .85 + M[:, 0] * .06], [.012, .008, .004], srgb('#7A5A3C'), m=6); tube(b, [c + M[:, 2] * .85 + M[:, 0] * .06, c + M[:, 2] * .55 + M[:, 0] * .13], .0022, WHITE_, m=4)
def _cap(b, c, M, k): v = np.linspace(0, math.pi / 2, 7); q = c + M[:, 2] * .05; loft(b, q + (np.cos(v) * .10)[:, None] * M[:, 2], (np.sin(v) * .12 + 1e-4)[:, None] * M[:, 0], (np.sin(v) * .12 + 1e-4)[:, None] * M[:, 1], 14, k); ell(b, q + M @ V(.13, 0, 0), M, V(.07, .08, .010), k * .8, n=6, m=10)
def _lant(b, c, M, k): D3 = V(0, 0, -1.); tube(b, [c, c + D3 * .06], .004, WOOD, m=5); q = c + D3 * .14; ell(b, q, I3, V(.075, .075, .078), srgb('#FFB04A'), n=9, m=14, emit=1.5); cyl(b, q + V(0, 0, .072), q + V(0, 0, .088), .034, WOOD, m=10); cyl(b, q - V(0, 0, .088), q - V(0, 0, .072), .034, WOOD, m=10)
def _tie(b, c, M, k): tube(b, [c + M[:, 2] * .03, c + M @ V(.03, 0, -.06), c + M @ V(.06, 0, -.17), c + M @ V(.07, 0, -.25)], [.012, .020, .028, .012], srgb('#4F7FA8'), m=8, flat=.25, hint=M[:, 0])
def _kite(b, c, M, k, t=0.):
    q = c + V(.10 * math.sin(t * 1.7), 0, .95 + .05 * math.sin(t * 2.3)); X = norm(V(1, .15, .10 * math.sin(t * 2))); N = norm(V(.1, 1, -.4)); Z = np.cross(X, N)
    P = np.array([q + Z * .20, q + X * .15, q - Z * .24, q - X * .15, q + N * .02]); b.add(np.concatenate([P[:4], np.repeat(P[4:], 4, 0)]), grid_faces(2, 4), np.repeat(np.array([srgb('#F4C64B'), srgb('#6DB1C9'), srgb('#F4C64B'), srgb('#6DB1C9')]), 2, 0).reshape(8, 3)); tube(b, [c, (c + q) / 2 + V(0, 0, -.04), q - Z * .05], .0026, WHITE_, m=4); tube(b, [q - Z * .24, q - Z * .34 + X * .04 * math.sin(t * 5), q - Z * .46 - X * .03 * math.sin(t * 5)], .008, srgb('#F4C64B'), m=5)
def _pillow(b, c, M, k): ell(b, c + M[:, 1] * .02, M, V(.20, .085, .15), mixc(k, WHITE_, .55), n=11, m=18)
def _book(b, c, M, k): rbox(b, c + M[:, 2] * .08, M, V(.13, .035, .17), k * .7, r=.006); rbox(b, c + M[:, 2] * .08 + M[:, 0] * .006, M, V(.126, .026, .160), PAPER, r=.003)
def _note(b, c, M, k): rbox(b, c + M[:, 2] * .07, M, V(.12, .016, .15), PAPER, r=.005); rbox(b, c + M @ V(-.056, 0, .07), M, V(.016, .022, .15), k * .7, r=.004)
def _flower(b, c, M, k, n=3):
    for j in range(n):
        a = (j - (n - 1) / 2) * .05; q = c + M @ V(a * 1.6, .01 * j, .17 - abs(a) * .5); tube(b, [c - M[:, 2] * .04, q], .0055, srgb('#5E9B4E'), m=5); h = srgb(('#F6B8C6', '#FFE08A', '#F7F1E6', '#B9A5DE')[(j + int(k[0] * 50)) % 4])
        for x in range(5): e = x * 1.257; ell(b, q + M @ V(.022 * math.cos(e), .008, .022 * math.sin(e)), M, V(.016, .008, .016), h, n=5, m=7)
        ell(b, q + M[:, 1] * .014, M, V(.011, .008, .011), srgb('#E5A23A'), n=5, m=7)
def _bottle(b, c, M, k): lathe(b, c - M[:, 2] * .04, M, [(0, 0), (0, .032), (.12, .032), (.145, .015), (.17, .015), (.17, 0)], srgb('#8CC7DE'), m=12, rough=.2); cyl(b, c + M[:, 2] * .13, c + M[:, 2] * .155, .019, k, m=9)
def _flag(b, c, M, k, t=0.): _stick(b, c, M, .28, .006, WOOD, .85); _cloth(b, c + M[:, 2] * .20, M, mixc(k, srgb('#FFD27A'), .6), t)
def _pole(b, c, M, k): _stick(b, c, M, .80, .014, WOOD, .36)
def _umbf(b, c, M, k): umbrella(b, c, M[:, 2], k * .8, 1., 1., R=.26, L=.38, n=12)
def _umb(b, c, M, k): umbrella(b, c, norm(M[:, 2] * .3 + V(0, 0, 1)), k, 1., 0., R=.40, L=.42, col2=mixc(k, WHITE_, .4))
def _spat(b, c, M, k): _stick(b, c, M, .22, .009, WOOD, .75); rbox(b, c + M[:, 2] * .20, M, V(.07, .012, .09), METAL, r=.01, rough=.3)
def _pack(b, c, M, k): rbox(b, c + M[:, 2] * .11, M, V(.20, .11, .22), k * .75, r=.045); rbox(b, c + M @ V(0, .06, .07), M, V(.14, .03, .09), k * .55, r=.015)
def _twig(b, c, M, k): tube(b, [c - M[:, 2] * .05, c + M[:, 2] * .10, c + M @ V(.03, 0, .22)], [.010, .008, .005], srgb('#6E4A38'), m=6); tube(b, [c + M[:, 2] * .11, c + M @ V(-.05, 0, .18)], .005, srgb('#6E4A38'), m=5)
def _ball(b, c, M, k): ell(b, c + M[:, 2] * .10, M, V(.105, .105, .105), srgb('#E08A3A'), n=12, m=18); torus(b, c + M[:, 2] * .10, M, .105, .0035, DARK, n=22, m=4); torus(b, c + M[:, 2] * .10, np.stack([M[:, 1], M[:, 2], M[:, 0]], 1), .105, .0035, DARK, n=22, m=4)
def _plane(b, c, M, k): q = c + M[:, 2] * .07; f = M[:, 0]; P = np.array([q + f * .14, q - f * .09 + M[:, 1] * .075, q - f * .09 + M[:, 1] * .012, q - f * .08 - M[:, 2] * .045, q - f * .09 - M[:, 1] * .012, q - f * .09 - M[:, 1] * .075]); b.add(P, np.array([[0, 1, 2, 2], [0, 2, 3, 3], [0, 3, 4, 4], [0, 4, 5, 5]]), WHITE_)
def _melon(b, c, M, k): v = np.linspace(math.pi / 2, math.pi, 8); loft(b, c + (np.cos(v) * .11 + .06)[:, None] * M[:, 2], (np.sin(v) * .125 + 1e-4)[:, None] * M[:, 0], (np.sin(v) * .125 + 1e-4)[:, None] * M[:, 1], 18, srgb('#3E8B4C')); cyl(b, c + M[:, 2] * .055, c + M[:, 2] * .066, .122, srgb('#DDEBC0'), m=18); cyl(b, c + M[:, 2] * .060, c + M[:, 2] * .072, .108, srgb('#F0846E'), m=18)
def _roller(b, c, M, k): _stick(b, c, M, .22, .009, METAL, .85); q = c + M[:, 2] * .20; cyl(b, q - M[:, 0] * .08, q + M[:, 0] * .08, .032, mixc(k, WHITE_, .3), m=12)
def _bulb(b, c, M, k): cyl(b, c, c + M[:, 2] * .05, .022, METAL, m=10); ell(b, c + M[:, 2] * .10, M, V(.050, .050, .058), srgb('#FFD98A'), n=9, m=13, emit=2.2)
def _guitar(b, c, M, k): N = M @ ry(-52); q = c + M[:, 1] * .02; ell(b, q - N[:, 2] * .09, N, V(.115, .040, .105), srgb('#D59A55'), n=10, m=16); ell(b, q + N[:, 2] * .03, N, V(.085, .038, .080), srgb('#D59A55'), n=10, m=16); cyl(b, q + N @ V(0, .036, -.05), q + N @ V(0, .042, -.05), .034, DARK, m=12); rbox(b, q + N @ V(0, .03, .24), N, V(.030, .018, .34), srgb('#6B4630'), r=.006); rbox(b, q + N @ V(0, .03, .43), N, V(.050, .020, .08), srgb('#53331F'), r=.008)
def _noodle(b, c, M, k): cyl(b, c - M[:, 2] * .05, c + M[:, 2] * .06, .115, srgb('#8D99A8'), m=18, rough=.3); cyl(b, c + M[:, 2] * .055, c + M[:, 2] * .064, .102, srgb('#F0D79A'), m=16); [torus(b, c + M @ V(x, y, .066), M, .034, .008, srgb('#F7E6B4'), n=12, m=5) for x, y in ((-.04, 0), (.03, .03), (.02, -.04))]; [cyl(b, c + M @ V(s * .11, 0, .03), c + M @ V(s * .155, 0, .03), .014, DARK, m=7) for s in (-1, 1)]
def _fan(b, c, M, k): _stick(b, c, M, .10, .009, WOOD, .8); q = c + M[:, 2] * .17; ell(b, q, M, V(.105, .008, .10), srgb('#E8D3A0'), n=9, m=18)
def _ice(b, c, M, k): lathe(b, c - M[:, 2] * .03, M, [(0, 0), (0, .008), (.11, .036), (.11, 0)], srgb('#DFAE6B'), m=12); ell(b, c + M[:, 2] * .10, M, V(.045, .045, .042), srgb('#F7E3D0'), n=8, m=12)
def _letter(b, c, M, k): rbox(b, c + M[:, 2] * .07, M, V(.17, .010, .115), PAPER, r=.004); tube(b, [c + M @ V(-.08, .008, .12), c + M @ V(0, .008, .07), c + M @ V(.08, .008, .12)], .003, srgb('#A08B66'), m=4)
def _stool(b, c, M, k):
    rbox(b, c + M[:, 2] * .14, M, V(.24, .17, .030), WOOD, r=.010)
    for x, y, l in ((-.09, -.055, .14), (.09, -.055, .16), (-.09, .055, .15), (.09, .055, .12)): cyl(b, c + M @ V(x * 1.1, y, .14 - l), c + M @ V(x, y, .14), .013, WOOD * .75, m=8)
def _moonc(b, c, M, k): q = c + M[:, 2] * .06; cyl(b, q - M[:, 1] * .02, q + M[:, 1] * .02, .056, srgb('#C98A3E'), m=16); torus(b, q + M[:, 1] * .02, np.stack([M[:, 0], M[:, 2], M[:, 1]], 1), .038, .006, srgb('#A86A2A'), n=14, m=5)
def _broom(b, c, M, k): _stick(b, c, M, .70, .012, WOOD, .35); q = c + M[:, 2] * .26; lathe(b, q, M, [(-.02, 0), (0, .022), (.16, .085), (.17, .07), (.17, 0)], srgb('#D9B25C'), m=12)
def _leaf(b, c, M, k, t=0.):
    a = np.arange(10) * math.pi / 5; r = np.where(np.arange(10) % 2 == 0, .085, .040); q = c + M[:, 2] * .11; ring = q + (np.sin(a) * r)[:, None] * M[:, 0] + (np.cos(a) * r)[:, None] * M[:, 2]; b.add(np.concatenate([np.repeat((q - M[:, 1] * .008)[None], 10, 0), ring, np.repeat((q + M[:, 1] * .008)[None], 10, 0)]), grid_faces(3, 10), srgb('#E9912D')); tube(b, [c - M[:, 2] * .02, q], .005, srgb('#8A5A2A'), m=5)
def _cake(b, c, M, k, t=0.):
    cyl(b, c - M[:, 2] * .005, c + M[:, 2] * .008, .125, WHITE_, m=20); lathe(b, c, M, [(0, 0), (0, .095), (.05, .10), (.075, .088), (.08, 0)], np.array([srgb('#F6E3C5')] * 2 + [srgb('#FBF6EC')] * 3), m=20); [ell(b, c + M @ V(.066 * math.cos(a), .066 * math.sin(a), .084), M, V(.013, .013, .012), srgb('#F3A9B0'), n=5, m=7) for a in np.arange(6) * 1.047]
    p = c + M[:, 2] * .08; cyl(b, p, p + M[:, 2] * .07, .008, srgb('#8EC5D8'), m=8); ell(b, p + M[:, 2] * .092, I3, V(.010, .010, .022 * (1 + .15 * noise1(t * 9, 3))), srgb('#FFB347'), n=6, m=8, emit=11)
def _strap(b, c, M, k): torus(b, c + M[:, 2] * .05, np.stack([M[:, 0], M[:, 2], M[:, 1]], 1), .055, .010, WHITE_, n=16, m=6); rbox(b, c + M[:, 2] * .16, M, V(.03, .010, .12), srgb('#7F8B99'), r=.004)
def _marker(b, c, M, k): _stick(b, c, M, .15, .012, WHITE_, .8); cyl(b, c + M[:, 2] * .10, c + M[:, 2] * .13, .013, srgb('#3F6FB0'), m=8)
def _cat(b, c, M, k):
    h = srgb('#E8A654') if k.sum() % .1 > .05 else srgb('#F1EDE4'); ell(b, c + M[:, 2] * .01, M, V(.075, .07, .10), h, n=9, m=14); q = c + M @ V(0, .035, .125); ell(b, q, M, V(.062, .055, .052), h, n=9, m=14)
    for s in (-1, 1): lathe(b, q + M @ V(s * .036, 0, .035), M @ ry(s * 14), [(0, 0), (0, .022), (.042, .002), (.042, 0)], h * .9, m=8); ell(b, q + M @ V(s * .023, .050, .006), M, V(.007, .005, .010), INK, n=5, m=7)
    ell(b, q + M @ V(0, .056, -.010), M, V(.007, .005, .005), srgb('#D98880'), n=5, m=6); tube(b, [c + M @ V(.05, 0, -.07), c + M @ V(.12, .02, -.04), c + M @ V(.14, .02, .05)], .016, h * .92, m=7)
def _phones(b, c, M, k): a = np.linspace(-95, 95, 13) * R2; q = c + M[:, 2] * .08; tube(b, q + (np.sin(a) * .075)[:, None] * M[:, 0] + (np.cos(a) * .085)[:, None] * M[:, 2], .010, DARK, m=6); [ell(b, q + M[:, 0] * s * .075, M, V(.020, .034, .038), k, n=7, m=10) for s in (-1, 1)]


# 动作 -> (w 挥在手里 / h 抱在另一只手里 / g 立在地上另一只手扶着, 画法)
PROP = dict(bed_alarm=('w', _clock), selfie=('w', _phone), phone_home=('w', _phone), phone_signal=('w', _phone), phone_scroll=('w', _phone), jump_news=('w', _phone), photo_cat=('h', _cat), strap_doze=('w', _strap), write_note=('w', _note), run_train=('w', _shoe), hot_drink=('h', _mug),
    slip_ice=('w', _carrot), mop_floor=('g', _pole), cook_pan=('w', _pan), pitch_board=('w', _marker), hammer=('w', _hammer), dumbbell=('w', _dumb), music_walk=('w', _phones), box_move=('h', _box), box_out=('h', _boxplant), snowman=('h', _snowm), laundry_hang=('w', _cloth), key_lost=('w', _keys), teeth_brush=('w', _brush), snow_shovel=('g', _shovel),
    takeout=('w', _bag), shopping_bags=('w', _bag), sneeze=('w', _tissue), package_open=('w', _duck), mirror_smile=('w', _mirror), desk_sleep=('w', _keyb), sit_ground=('w', _car), plant_water=('h', _pot), suitcase_drag=('g', _case), gift_hide=('w', _gift), dumpling=('h', _plate), sparkler=('w', _spark), fishing=('g', _rod), coffee_spill=('w', _cup),
    bike_ride=('w', _cap), lantern=('w', _lant), tie_fix=('w', _tie), kite=('w', _kite), pillow_hug=('h', _pillow), read_book=('w', _book), flower_smell=('w', _flower), jog=('w', _bottle), clap=('w', _flag), hike=('g', _pole), umbrella_flip=('w', _umbf), umbrella_wait=('w', _umb), dance=('w', _spat), rain_run=('w', _pack), squat_draw=('w', _twig), basket_shot=('h', _ball),
    paper_plane=('w', _plane), watermelon=('h', _melon), paint_wall=('w', _roller), bulb_change=('w', _bulb), guitar=('h', _guitar), noodle_burn=('h', _noodle), fan_hot=('w', _fan), icecream_drop=('w', _ice), letter_read=('w', _letter), first_done=('w', _stool), mooncake=('w', _moonc), leaf_sweep=('g', _broom), leaf_throw=('w', _leaf), cake_alone=('h', _cake))
TIMED = {_cloth, _spark, _kite, _flag, _leaf, _cake}


# ================================================================ 挥手: 每个人的挥法由序号定，互不相同
def style(i):
    """第 i 天（0 起）怎么挥。所有数都是这个人自己的"""
    g = np.random.default_rng(4000 + i); r = g.random(24); a = Q.ACTN[i]; kind = PROP.get(a, (None, None))[0]
    if a == 'jump_news': m = 'jump'
    elif a == 'stairs_cry': m = 'wipe'
    elif kind in ('h', 'g'): m = g.choice(['big', 'small', 'big', 'tip', 'jump'], p=[.36, .22, .2, .14, .08])
    elif kind == 'w': m = g.choice(['big', 'both', 'tip', 'jump', 'wipe', 'heart', 'small'], p=[.30, .20, .12, .13, .08, .10, .07])
    else: m = g.choice(['big', 'both', 'cross', 'jump', 'wipe', 'shout', 'small', 'heart'], p=[.18, .20, .12, .14, .10, .12, .07, .07])
    return dict(r=r, m=str(m), kind=kind, sd=1 if r[0] < .56 else -1, f=lerp(1.05, 2.25, r[1]) * (.8 if m in ('both', 'jump') else 1), ph=r[2], amp=lerp(13, 32, r[3]), mid=lerp(26, 48, r[4]), L=lerp(.35, .44, r[5]), start=.30 * r[6])


STY = [style(i) for i in range(365)]


def waver(b, i, t, pos, yaw, lod, on=1.):
    """第 i 天的自己站在 pos 挥手。on 0..1 抬手的程度（0 = 站着看）"""
    s = STY[i]; r = s['r']; m = s['m']; sd = s['sd']; lk = dict(Q.LOOKS[i]); act_ = Q.ACTN[i]; a, o = ('r', 'l') if sd > 0 else ('l', 'r')
    if act_ == 'run_train': lk['shoeR'] = False
    if act_ == 'bike_ride': lk['hat'] = None
    p = dict(POSE); w = 2 * math.pi * (s['f'] * t + s['ph']); sn = math.sin(w); sn = sn * (1.18 - .18 * sn * sn)
    slow = math.sin(2 * math.pi * (t / lerp(1.7, 3.1, r[7]) + r[8]))
    # 站姿: 每个人不一样
    p.update(flx=-.085 - .03 * r[9], frx=.085 + .03 * r[10], fla=6 + 14 * r[11], fra=-6 - 14 * r[12], fly=.05 * (r[13] - .5), fry=-.05 * (r[13] - .5), hipx=.014 * slow, side=3.2 * slow + sd * -3 * on, bend=-2 + 5 * (r[14] - .5), hr=7 * (r[15] - .5) * 2 - sd * 2 + 2.5 * math.sin(w + 1), hp=-3 - 5 * r[16], twist=3 * math.sin(w + .4), crouch=.012 + .012 * math.cos(w * 2) * on)
    # 脸: 都在笑，笑法不一样
    e = r[17]; p.update(blush=.45 + .4 * r[18], mc=.75 + .5 * r[19], mw=.85 + .4 * r[20], bh=.2 + .5 * r[21], ba=4 * r[22])
    if e < .42: p.update(eo=0, arc=1)
    else: p.update(eo=(1.02 + .16 * r[21]) * blink(t + 10, i % 13))
    if r[23] < .55: p.update(mo=.25 + .6 * r[19], teeth=.8 if r[22] < .5 else 0)
    if act_ == 'mirror_smile': p.update(eo=0, arc=1, mo=.6, teeth=1., mc=1.15)
    # 举手
    def arm(k, sg, th, L, y=.10, up=0.):
        th *= R2; q = (sg * (.12 + L * math.sin(th)), y, .545 + up + L * math.cos(th))
        for n, v in zip('xyz', q): p[k + n] = lerp(POSE[k + n], v, on)
        p[k + 'ex'] = sg * .9; p[k + 'ey'] = -.2; p[k + 'ez'] = -.45; p[k + 'sh'] = .03 * on
    z = 0.
    if m == 'small':   # 小小地挥
        for n, v in zip('xyz', (sd * (.29 + .055 * sn), .17, .70 + .012 * math.cos(w))): p[a + n] = lerp(POSE[a + n], v, on)
        p[a + 'ex'] = sd; p[a + 'ez'] = -1.
    else: arm(a, sd, s['mid'] + s['amp'] * sn, s['L'])
    if m == 'both': arm(o, -sd, s['mid'] + s['amp'] * math.sin(w + (0 if r[9] < .5 else math.pi)), s['L']); p['side'] = 6 * sn * (.4 + .6 * r[10])
    elif m == 'cross': arm(o, -sd, 24 + 20 * sn, s['L']); arm(a, sd, 24 + 20 * sn, s['L'])
    elif m == 'shout': p.update({o + 'x': -sd * .13, o + 'y': .27, o + 'z': .80, o + 'ex': -sd * 1., o + 'ez': -.8}); p.update(mo=.55 + .35 * abs(math.sin(w * .5)), mc=.5, bend=5, hp=-9)
    elif m == 'heart': p.update({o + 'x': -sd * .02, o + 'y': .185, o + 'z': .50, o + 'ex': -sd, o + 'ez': -.6})
    elif m == 'wipe':   # 抹着眼睛挥
        q = 2 * math.pi * (t * .9 + r[8]); p.update({o + 'x': -sd * (.105 + .030 * math.sin(q)), o + 'y': .262, o + 'z': .815 + .008 * math.cos(q), o + 'ex': -sd, o + 'ez': -.9}); p.update(eo=0, arc=1 if r[9] < .6 else -1, mo=0, mc=1., mw=1., ba=15, hr=-sd * 6 + 2 * math.sin(q), hp=3, blush=.9, **{'tear' if sd < 0 else 'tear2': 0., ('tear' if sd > 0 else 'tear2'): 0., })
    elif m == 'tip':   # 踮着脚
        u = .5 + .5 * math.sin(w * .5); z = .035 * u; p.update(flp=-0., frp=0.); p['crouch'] = -.02 * u; p.update(flp=24 * u, frp=24 * u, flz=-z + .012 * u, frz=-z + .012 * u)
    elif m == 'jump':
        T = lerp(.72, 1.0, r[7]); u = (t / T + r[8]) % 1; h = lerp(.10, .24, r[14])
        if u < .60: v = u / .60; z = h * 4 * v * (1 - v); p.update(crouch=-.02, flz=.03 * math.sin(math.pi * v), frz=.05 * math.sin(math.pi * v), flp=26 * math.sin(math.pi * v), frp=18 * math.sin(math.pi * v))
        else: v = (u - .60) / .40; p.update(crouch=.075 * math.sin(math.pi * v), bend=6 * math.sin(math.pi * v))
        if s['kind'] not in ('h', 'g'): arm(o, -sd, s['mid'] - 12 + 14 * math.sin(w * .5), .42)
        p.update(mo=max(p['mo'], .55), hp=-8)
    # 另一只手的东西
    if s['kind'] == 'h': p.update({o + 'x': -sd * .085, o + 'y': .235, o + 'z': .40 + z * .15, o + 'ex': -sd * .9, o + 'ey': -.5, o + 'ez': -.7})
    if s['kind'] == 'g': p.update({o + 'x': -sd * .30, o + 'y': .10, o + 'z': .43, o + 'ex': -sd * .9, o + 'ez': -.9}); 
    if on < 1 and m not in ('wipe',): p['mo'] *= on; p['mc'] = lerp(.45, p['mc'], on)
    sc = Q.SCL[i]; p['x'], p['y'], p['z'] = pos[0], pos[1], pos[2] + z * sc; p['yaw'] = yaw; p['scale'] = sc
    p['swayf'] = -.15 + .2 * slow; p['sway'] = .3 * slow + .25 * math.sin(w * .5)
    f = Fig(b, p, lk, lod)
    if act_ == 'swim_ring':
        c, rr = f.W(f.Cs[len(f.Cs) // 3]), .235 * sc; torus(b, c, f.Rg, rr, .062 * sc, srgb('#7CC5D8'), n=24, m=10); 
        for j in range(4): torus(b, c, f.Rg, rr, .0635 * sc, WHITE_, n=5, m=10, a0=j * 90, a1=j * 90 + 32)
    if act_ in PROP:
        kd, fn = PROP[act_]; k = Q.LOOKS[i]['hatc'] if Q.LOOKS[i]['hat'] else srgb(('#6FA7B8', '#E0B04A', '#8C7FB5', '#6FA287', '#C98F5A')[i % 5])
        if fn is _shoe: k = Q.LOOKS[i]['shoe']
        if kd == 'w':
            h, Mh = (f.hR, f.mR) if sd > 0 else (f.hL, f.mL); U = norm(Mh[:, 2] * .75 + V(0, 0, .35)); X = norm(np.cross(f.Rg[:, 1], U)); M = np.stack([X, np.cross(U, X), U], 1); c = h + U * .015
        elif kd == 'h': h, Mh = (f.hL, f.mL) if sd > 0 else (f.hR, f.mR); M = f.Rg; c = f.bodypt(.62, 90, .115)[0] + V(0, 0, -.01)
        else: h, Mh = (f.hL, f.mL) if sd > 0 else (f.hR, f.mR); M = f.Rg @ ry(-sd * 5); c = h
        if fn in TIMED: fn(b, c, M, k, t=t + i * .13)
        else: fn(b, c, M, k)
    return f


# ================================================================ 站位: 从最后那个机位看出去，365 张脸一层层都露得出来
CAM_C = (V(.58, 4.20, 1.38), V(-.10, -1.0, 1.47), 58.)   # 最后停住的机位: 眼睛, 看哪, 水平视角
HX = -.02                                                  # 主角从门中间出来的横向位置


def _view(P, cam=CAM_C):
    """世界点 -> 画面坐标（以画面宽的一半为 1，y 向上）和深度"""
    e, a, fov = cam; d = norm(a - e); r = norm(np.cross(d, V(0, 0, 1))); u = np.cross(r, d); q = np.atleast_2d(P) - e; z = q @ d; k = math.tan(fov * R2 / 2)
    return (q @ r) / z / k, (q @ u) / z / k, z, k


TREES = []


def hf(x, y, rd=None, _f=W.hf):
    """这一段的地: 后面的坡压低一半，天空空出来放字"""
    return _f(x, y, rd) * .50


def _keep(x, y):
    d = -y
    if d < 9 or (d < 27 and abs(x - W.px(d)) < 5.5 + d * .30): return False
    TREES.append((x, d)); return True


def _layout():
    g = np.random.default_rng(12); got = []
    head = np.zeros((0, 3)); wp = np.zeros((0, 2)); tr = np.array(TREES) if TREES else np.zeros((0, 2))
    d = 1.15; c = .86
    while len(got) < 365 and d < 60:
        half = (d + 4.20) * math.tan(29 * R2) * 1.06; xs = np.arange(-half, half, .10) + g.uniform(0, .1); xs = g.permutation(xs)
        zz = hf(xs, np.full(len(xs), -d))
        for x, z in zip(xs, zz):
            if len(got) >= 365: break
            if d < 2.2 and abs(x) < .75: continue                        # 门口正后面留空，别挤着主角
            if len(wp) and (np.hypot(wp[:, 0] - x, wp[:, 1] - d) < .66).any(): continue
            if len(tr) and (np.hypot(tr[:, 0] - x, tr[:, 1] - d) < 1.0).any(): continue
            sx, sy, dep, k = _view(V(x, -d, z + .86)); sx, sy = sx[0], sy[0]; r = .275 / dep[0] / k
            if abs(sx) > 1.0 - r * .3: continue
            # 别藏在门框和门板后面
            jx = [_view(V(j, 0, .9))[0][0] for j in (-.56, .56)]
            if any(abs(sx - j) < .055 + r * .4 for j in jx): continue
            q0 = _view(V(-.47, .06, .9))[0][0]; q1 = _view(V(-.60, .90, .9))[0][0]
            if min(q0, q1) - r * .3 < sx < max(q0, q1) + r * .3: continue
            hx = _view(V(HX, .75, .9))[0][0]
            if abs(sx - hx) < .10 + r * .2: continue
            if len(head) and (np.hypot(head[:, 0] - sx, head[:, 1] - sy) < c * (head[:, 2] + r)).any(): continue
            head = np.vstack([head, [sx, sy, r]]); wp = np.vstack([wp, [x, d]]); got.append((x, -d, z))
        d += .16 + d * .012
    return np.array(got)


TEN = ['stairs_cry', 'cake_alone', 'run_train', 'box_out', 'noodle_burn', 'first_done', 'jump_news', 'phone_home', 'mirror_smile', 'desk_sleep']
_C = {}


def _spots():
    """返回 {第几天: (位置)}，近处先给十个主角和各月的「主」"""
    if 'pos' in _C: return _C['pos']
    P = _layout(); assert len(P) == 365, len(P); g = np.random.default_rng(21)
    key = (364 - np.arange(365)) + g.normal(0, 26, 365); key[Q.MAIN] -= 170
    for j, a in enumerate(TEN): key[Q.BY[a]] = -1000 + j * .01
    order = np.argsort(key); idx = np.arange(365)
    first = order[:10]; order[:10] = [Q.BY[a] for a in ('stairs_cry', 'cake_alone', 'run_train', 'first_done', 'box_out', 'jump_news', 'noodle_burn', 'phone_home', 'mirror_smile', 'desk_sleep')]
    for a in range(10, 365, 12): order[a:a + 12] = g.permutation(order[a:a + 12])
    _C['pos'] = {int(o): P[j] for j, o in enumerate(order)}; return _C['pos']


# ================================================================ 不动的东西: 地、树，只搭一次
STATIC = ('ground.收', 'clay.收树')


def _static(st):
    if not getattr(st, '_收', False):
        b = Buf(); TREES.clear(); old = W.hf; W.hf = hf
        try: W.terrain(b); W.trees(b, n=210, keep=_keep)
        finally: W.hf = old
        st._收 = b
    b = st._收
    if any(n not in st.obs for n in STATIC):
        d = b.d; return {STATIC[0]: d['ground'], STATIC[1]: d['clay']}
    for n in STATIC: st.obs[n].hide_render = False
    return {}


def _put(st, b, wall=False):
    for n, d in _static(st).items(): b.d[n] = d
    st.put(b, static=STATIC)
    ob = st.obs.get('clay.挡光')
    if ob: ob.visible_camera = ob.visible_diffuse = ob.visible_glossy = ob.visible_transmission = False


def _lights(st, L):
    """L: {名字: (种类, 参数)}，没写的灯关掉"""
    for n, o in st.lights.items():
        if n not in L: o.hide_render = True
    for n, (kind, k) in L.items(): o = st.light(n, kind, **k); o.visible_camera = False


# ================================================================ 门: 光从里面来
def door(b, op, glow, eye, gap=1.):
    """门板 + 门洞里的光。光面只铺在从镜头看过去正好是门洞的那一块，所以从侧面看也不露馅"""
    n0 = len(b.d.get('clay', dict(P=[]))['P']); r = W.door(b, op, gap=gap, glow=0); d = b.d['clay']
    d['P'][n0 + 2] = d['P'][n0 + 2] * 0 + V(0, 0, -3)      # 原来那块平的发光面收起来
    if eye is not None and glow > 0:
        n = 25; w, h = .52, 1.70; a = np.linspace(0, math.pi, n); O = np.concatenate([[[-w, .04]], np.stack([-w * np.cos(a), h - w + w * np.sin(a)], 1), [[w, .04]]]); m = len(O)
        cen = np.array([0., .80]); rows = []; col = []; em = []; Y = 1.5
        for s, c, e in ((1e-3, '#FFF6DC', 5.2), (.35, '#FFEFC4', 4.4), (.7, '#FFDC98', 3.2), (1., '#FFC06A', 2.2)):
            q = cen + (O - cen) * s; p = np.stack([q[:, 0], np.zeros(m), q[:, 1]], 1); k = (Y - eye[1]) / (p[:, 1] - eye[1]); rows.append(eye + (p - eye) * k[:, None]); col.append(np.repeat(srgb(c)[None], m, 0)); em.append(np.full(m, e * glow))
        P = np.concatenate(rows); b.add(P, grid_faces(4, m, False), np.concatenate(col), mat='flat'); b.d['flat']['M'][-1][:, 1] = np.concatenate(em)
    return r


def wall(b):
    """看不见的挡光墙，中间一个门洞，光只能从门里出来"""
    n = 21; w, h = .47, 1.63; a = np.linspace(0, math.pi, n); O = np.concatenate([[[-w, -.3]], np.stack([-w * np.cos(a), h - w + w * np.sin(a)], 1), [[w, -.3]]]); m = len(O)
    big = np.concatenate([[[-9, -.3]], np.stack([-9 * np.cos(a), .0 + 9 * np.sin(a)], 1), [[9, -.3]]]); P = np.concatenate([np.stack([q[:, 0], np.full(m, .02), q[:, 1]], 1) for q in (O, big)]); b.add(P, grid_faces(2, m, False), V(.5, .5, .5), mat='clay.挡光')


def halo(b, c, eye, R, a0, col, e=1., n=7, m=28, sq=1.):
    """对着镜头的一圈柔光，中间亮、边上化掉"""
    d = norm(eye - c); r = norm(np.cross(V(0, 0, 1), d)); u = np.cross(d, r); s = np.linspace(0, 1, n); a = np.linspace(0, 2 * math.pi, m, endpoint=False)
    P = c + (np.outer(s, np.cos(a)).ravel() * R)[:, None] * r + (np.outer(s, np.sin(a)).ravel() * R * sq)[:, None] * u; b.add(P, grid_faces(n, m), col, emit=e, mat='veil', rough=1.)
    b.d['veil']['M'][-1][:, 2] = np.repeat(a0 * (1 - s)**2.6, m); b.d['veil']['C'][-1][:, :3] = col


# ================================================================ 镜头一: 抱团里抬起头
# 抱团编号 -> 哪一天。1 是最难过的那天，其余按到达先后
def _hugdays():
    o = [Q.BY['stairs_cry']] + [Q.BY[a] for a in ('cake_alone', 'desk_sleep', 'box_out', 'jump_news', 'mirror_smile', 'first_done', 'noodle_burn', 'run_train', 'phone_home')]; g = np.random.default_rng(3)
    rest = list(g.permutation([i for i in range(365) if i not in o])); rank = lambda i: {None: 0, 'beanie': 1, 'pompom': 1, 'phones': 1}.get(Q.LOOKS[i]['hat'], 2); near = [i for i in rest if rank(i) == 0][:14]; mid = [i for i in rest if rank(i) < 2 and i not in near]; near += mid[:90]; far = [i for i in rest if i not in near]; return [None] + o + near + far


HUGDAY = _hugdays()


def _front():
    o = set()
    for e in (V(1.12, -2.55, 1.42), V(.98, -2.24, 1.30)):
        for tgt in (V(.10, -.08, .90), V(.10, -.08, .74)):
            d = tgt - e; L = np.linalg.norm(d); d = d / L; q = G.H - e; z = q @ d; off = np.linalg.norm(q - z[:, None] * d, axis=1); o |= set(np.flatnonzero((z < L - .12) & (z > 0) & (off < .40)).tolist())
    return o - {0, 1}
FRONT = _front()   # 站在镜头和主角中间的

TURN = {5: (0, 0)}
def _rehand():
    """手本来搭在让开的人身上的，改搭旁边的人"""
    nb = G.NB.copy(); lost = {}
    for i in range(2, G.N):
        for s_ in (0, 1):
            if nb[i, s_] in FRONT:
                f = V(-math.sin(G.YAW[i] * R2), math.cos(G.YAW[i] * R2)); d = G.X - G.X[i]; L = np.linalg.norm(d, axis=1); L[i] = 99; L[list(FRONT)] = 99; an = np.degrees(np.arctan2(f[0] * d[:, 1] - f[1] * d[:, 0], d @ f)); lo, hi = ((-20, 100), (-100, 20))[s_]; c = np.where((an > lo) & (an < hi) & (L < .98))[0]
                nb[i, s_] = c[np.argmin(L[c])] if len(c) else -1
                if not len(c): lost.setdefault(i, set()).add(s_)
    return nb, lost
NB, LOST = _rehand()


def shotA(st, t):
    u = t - TA_; b = Buf()
    def hero(tt, _h=G.hero):
        P, A, gp, ga, g1, sq = _h(tt); P = dict(P); A = dict(A)
        for n, ks in dict(
            side=[(0, P['side']), (.22, P['side'] - 1.5), (.78, -8.), (1.0, -9.), (1.4, -8.)],
            bend=[(0, P['bend']), (.22, P['bend'] + 3), (.80, -5.5, 'b'), (1.12, -8.5), (1.4, -7)],
            hp=[(0, P['hp']), (.22, P['hp'] + 4), (.82, -9., 'b'), (1.12, -13), (1.4, -9)],
            hr=[(0, P['hr']), (.8, 1.), (1.4, 3.)],
            hy=[(0, P['hy']), (.30, P['hy']), (.85, 14.), (1.05, 15.), (1.4, 25.)],
            hz=[(0, P['hz']), (.8, .035), (1.10, .050), (1.4, .045)],
            hx=[(0, P['hx']), (.8, -.045), (1.4, -.045)],
            eo=[(0, 0.), (.50, 0.), (.66, .62, 'o'), (.78, .45), (.95, 1.10, 'o'), (1.4, 1.04)],
            gx=[(0, 0.), (.95, 0.), (1.08, .9, 'o'), (1.4, .9)], gz=[(0, -.3), (.6, -.3), (.95, .5), (1.4, .4)],
            bh=[(0, 0.), (.5, .25), (.95, .75), (1.4, .55)], ba=[(0, P['ba']), (.6, 12.), (1.2, 6.)],
            mc=[(0, P['mc']), (.6, .45), (.85, .35), (1.05, .75), (1.4, 1.2)], mw=[(0, .95), (.85, .82), (1.4, 1.12)], mo=[(0, 0.), (.72, 0.), (.92, .22, 'o'), (1.14, .16), (1.24, .0)],
            slump=[(0, .12), (.25, .16), (1.05, -.55, 'b'), (1.4, -.5)], crouch=[(0, .015), (.25, .025), (1.05, -.012, 'b'), (1.4, -.008)],
            lsh=[(0, P['lsh']), (.75, P['lsh']), (1.08, .040), (1.4, .018)]).items(): P[n] = kf(u, ks)
        P['rsh'] = P['lsh']; P['arc'] = -1; P['blush'] = .7
        A['crouch'] = A['crouch'] + .050; A['side'] = -19.5; A['hr'] = -9; A['bend'] = A['bend'] + 2 + .8 * math.sin(u * 2.2); A['hp'] = 10
        return P, A, gp, ga, g1, sq
    k = ease(min(u / 1.4, 1)); eye = mixc(V(1.12, -2.55, 1.42), V(.98, -2.24, 1.30), k) + W.HUG; at = mixc(V(.03, -.05, .775), V(.03, -.05, .855), kf(u, [(0, 0.), (.2, 0.), (1.05, 1.)])) + W.HUG; fov = 31.
    ey = eye - W.HUG; vd = norm((at - eye))
    def lod(i, p):
        if i == 0: return 0
        q = p + V(0, 0, .3) - ey; z = q @ vd
        if z < .2: return None
        off = np.linalg.norm(q - vd * z) / z
        if off > .55: return None
        if i in FRONT: return None      # 挡脸的让开
        return 0 if z < 3.2 and off < .42 else (1 if z < 4.6 else 2)
    def outsider(i, tt, _o=G.outsider):
        p, g_ = _o(i, tt)
        for s_, n in enumerate('lr'):
            if i in LOST and s_ in LOST[i]: p[n + 'x'] = (-1, 1)[s_] * .19; p[n + 'y'] = .10; p[n + 'z'] = .30     # 本来搭着的人让开了，手放下来
        if i in TURN: p['hy'] += TURN[i][0]; p['hr'] += TURN[i][1]; p['arc'] = 1; p['eo'] = 0; p['mc'] = 1.
        return p, g_
    looks = G.winter([Q.HERO_LOOK] + [Q.LOOKS[d] for d in HUGDAY[1:]]); old = G.hero, G.outsider, G.NB; G.hero, G.outsider, G.NB = hero, outsider, NB
    import hug; hug.SOFT = .022
    try: F = G.people(b, t, looks, lod)
    finally: G.hero, G.outsider, G.NB = old; hug.SOFT = 0.
    for d in b.d.values():
        for P in d['P']: P += W.HUG
    W.flakes(b, 70, (eye[0] - 2, eye[0] + 1.4, eye[1] + .7, eye[1] + 4, .2, 2.6), seed=5, t=t, rad=.010)
    _put(st, b)
    st.sky(srgb('#D9A58F') * .9, srgb('#5A6AA6') * .9, .85, .010)
    w = ramp(u, .55, 1.4)   # 门那边的光越来越亮
    _lights(st, dict(key=('AREA', dict(loc=tuple(W.HUG + V(1.9, -1.5, 2.1)), energy=175, col=(1, .78, .56), size=1.3, aim=tuple(W.HUG + V(0, 0, .75)))),
                     rim=('AREA', dict(loc=(.9, -1.0, 2.0), energy=150 + 170 * w, col=(1, .66, .34), size=1.4, aim=tuple(W.HUG + V(0, 0, .8)))),
                     fill=('SUN', dict(loc=(0, 0, 9), energy=1.3, col=(.80, .80, 1.), aim=(3.5, 7, 3), angle=.6))))
    st.camera(tuple(eye), tuple(at), fov); return F


# ================================================================ 镜头二: 推门
def op_at(t):
    """门开多少度"""
    return keys(t, [(TB_ + .16, dict(o=0.)), (TB_ + .40, dict(o=5.5), 's'), (TB_ + .95, dict(o=66.), 's'), (TB_ + 1.55, dict(o=99.), 'o')])['o']


def shotB(st, t):
    u = t - TB_; b = Buf(); op = op_at(t); eye = mixc(V(2.55, -2.05, .98), V(2.25, -1.92, .92), ease(u / 1.4)); at = mixc(V(-.10, -.42, .80), V(-.12, -.30, .84), ease(u / 1.4)); g = op / 99.
    hd, hinge, M = door(b, op, .30 + 1.0 * ramp(op, 0, 45), eye, gap=1.4); wall(b)
    # 身体: 吸气往后坐一点 -> 顶上去 -> 门松动 -> 一步跨上门槛
    k = keys(u, [
        (0.0, dict(y=-.60, bend=-3., hp=-3., slump=-.45, crouch=.004, hipy=-.01, fly=.02, flz=0., flp=0., fry=-.03, frz=0., frp=0., z=0., wind=.10, eo=1.02, bh=.2, ba=5., mc=.45, mo=0., side=0., twist=6., hy=-6., gz=.1, mw=.95, lx=-.225, ly=.0, lz=.20, sq=0.)),
        (.16, dict(bend=-6., hipy=-.028, hp=-5., slump=-.6, crouch=.0, twist=10.)),
        (.40, dict(y=-.58, bend=13., hipy=.035, hp=-9., slump=-.35, crouch=.022, twist=-9., mc=.25, eo=.85, ba=-2., ly=-.10, lz=.25), 's'),
        (.58, dict(bend=11., eo=.40, mc=.7, wind=.45, bh=.1, ba=6.), 'o'),
        (.62, dict(fly=.02, flz=0.)), (.80, dict(fly=.24, flz=.115, flp=-6., bend=5., hipy=.10), 's'), (.95, dict(fly=.40, flz=.066, flp=0., y=-.52, hipy=.17, eo=.62, wind=.95), 's'),
        (.98, dict(fry=-.03, frz=0., frp=14.)), (1.06, dict(bend=-3., hp=-8., slump=-.6, twist=0., mc=1.1, mw=1.1, eo=1.15, bh=.75), 's'), (1.10, dict(frp=26., mo=.12)),
        (1.30, dict(hipy=.33, crouch=.012, fry=.12, frz=.12, frp=18., ly=.05, lz=.24), 's'), (1.45, dict(fry=.34, frz=.066, frp=0., hipy=.38, bend=-4., mo=.28, wind=.8), 's')])
    fl = .10 * math.sin(t * 21) + .06 * math.sin(t * 33 + 1); k['wind'] = k['wind'] * (1 + fl * 1.6); k['sway'] = .5 * k['wind'] * math.sin(t * 17)
    p = pose(x=.045, yaw=-4., gx=.15, blush=.6, **k); p['z'] = 0.
    p['hipz'] = 0; p.pop('hipz'); p['crouch'] -= .066 * ramp(u, .95, 1.35)      # 踩上门槛，胯跟着升
    # 右手: 掌心贴在门板上，门走远了才松开
    gh = G.Ghost(p, Q.HERO_LOOK); S = G.shoulder(gh, 1); T = hinge + M @ V(.705, -.050 - .046, .735); T0 = hinge + V(.705, -.050 - .046, .735); rel = ramp(u, .60, .98)
    free = gh.W(V(.24, .34, .56 + .03 * math.sin(u * 5)) + V(0, k['hipy'], 0)); H = T * (1 - rel) + free * rel
    ap = ramp(u, -.12, .05); H = H + (1 - ap) * V(.03, -.10, .02); d = H - S; L = np.linalg.norm(d); H = S + d * min(1, .435 / L)
    wr = norm(H - S); H2 = H - norm(H - S) * .0; arm = ik(S, H2, .41, V(.8, -.35, -.75)); f = Fig(b, p, Q.HERO_LOOK, 0, armR=arm)
    # 看着他的人: 站在左后方
    P = _spots(); vd = norm(at - eye); r = norm(np.cross(vd, V(0, 0, 1)))
    for i, q in P.items():
        q = V(*q); v = q + V(0, 0, .6) - eye; z = v @ vd
        if z < 4.0 or abs(v @ r) / z > .50 or q[1] > -1.0 or q[0] > -1.2: continue
        yaw = math.degrees(math.atan2(q[0], .1 - q[1])); waver(b, i, t, q, yaw + 5 * (STY[i]['r'][3] - .5), 1 if z < 9 else 2, on=0.)
    # 从门缝里吹出来的光点
    gg = np.random.default_rng(17)
    for j in range(90):
        r0 = gg.random(6); s0 = .22 + r0[0] * 1.35; a = u - s0
        if a < 0: continue
        v = 1.5 + 2.6 * r0[1]; go = v * (1 - math.exp(-a * 1.6)) / 1.6; xg = -.445 + .90 * lerp(.92, r0[2], min(op_at(TB_ + s0) / 60, 1)); c = V(xg + (r0[3] - .4) * go * .55, .08 - go, .25 + 1.15 * r0[4] + .12 * math.sin(a * 3 + r0[5] * 6) + .05 * a)
        ell(b, c, I3, V(1, 1, 1) * (.006 + .009 * r0[5]) * min(1, a * 6), V(1, .80, .45), n=5, m=7, emit=6)
    W.flakes(b, 160, (-6, 2.2, -3.5, 3, 0, 3), seed=6, t=t, rad=.011)
    e = ramp(op, .5, 60); cc = V(-.05 + .40 * (1 - g), .0, .85); halo(b, cc + (eye - cc) * .10, eye, .50 + .95 * e, .03 + .22 * e, V(1, .70, .36), 1.0)
    _put(st, b)
    st.sky(mixc(srgb('#B98E9C'), srgb('#F2B795'), e) * .85, mixc(srgb('#3F4F8E'), srgb('#5E78B4'), e) * .9, .85, .012)
    _lights(st, dict(door=('AREA', dict(loc=(.15, 1.75, 1.25), energy=30 + 330 * e, col=(1, .70, .38), size=.95, size_y=1.3, aim=(.0, -1.2, .35))),
                     bounce=('AREA', dict(loc=(.55, -.28, .60), energy=2.0 + 9 * e, col=(1, .72, .42), size=.7, aim=(.0, -.75, .75))),
                     moon=('SUN', dict(loc=(0, 0, 9), energy=1.15, col=(.66, .74, 1.), aim=(-4.5, 5.5, 2.2), angle=.35)),
                     back=('SUN', dict(loc=(0, 0, 9), energy=.5 + .5 * e, col=(1, .68, .5), aim=(5, 4, 5), angle=.5))))
    st.camera(tuple(eye), tuple(at), 40.); return f


# ================================================================ 镜头三: 从新年这边回头看，365 个自己在挥手
def shotC(st, t):
    u = t - TC_; b = Buf(); q = kf(u, [(0, 0.), (1.45, 1., 's')])
    eye = mixc(V(.98, 3.55, 1.20), CAM_C[0], q); at = mixc(V(.02, -.6, 1.02), CAM_C[1], q); fov = lerp(47., CAM_C[2], q)
    door(b, 110. + 1.2 * math.exp(-u * 1.5) * math.sin(u * 5), 0, None, gap=1.4)
    zs = .066   # 门槛高
    k = keys(u, [
        (0.0, dict(twist=-28., hy=-54., hr=-4., hp=-2., gx=-.9, eo=0., arc=1., mc=1.0, mw=1.05, mo=0., bend=-1., side=-3., hipy=0., fly=.02, flz=zs, flp=0., fry=.0, frz=zs, frp=0., crouch=-zs, y=.02, slump=-.35, bh=.3, wind=.10, rx=.235, ry=-.03, rz=.27, lx=-.23, ly=.05, lz=.27, ba=4.)),
        (.18, dict(hp=-3.)), (.36, dict(hp=8., bend=2.), 's'), (.52, dict(hp=-3., bend=-1.), 's'),          # 朝他们点一下头
        (.56, dict(gx=-.9, eo=0.)), (.66, dict(gx=.6, eo=.9), 'o'), (.62, dict(hy=-54.)), (.70, dict(twist=-28.)),
        (.98, dict(hy=6., hr=3., gx=.2, hp=2.), 's'), (1.06, dict(twist=5., side=0.), 's'), (1.12, dict(hy=2., eo=1.05, hp=-3.), 's'), (1.24, dict(twist=0.)),
        (.86, dict(fry=0., frz=zs, hipx=0.)), (.92, dict(hipx=-.030, side=-4.)), (1.06, dict(fry=.18, frz=.13, frp=-6., hipy=.10, bend=4.), 's'), (1.20, dict(fry=.40, frz=0., frp=0., hipy=.22, crouch=.022, hipx=.0), 's'),
        (1.24, dict(fly=.02, flz=zs, flp=10.)), (1.38, dict(fly=.24, flz=.10, flp=16., hipy=.36, bend=2., side=3.), 's'), (1.52, dict(fly=.46, flz=0., flp=0., hipy=.43, crouch=.030, side=0., hipx=0.), 's'), (1.72, dict(crouch=.0, bend=-3.), 's'),
        (1.00, dict(mc=1.0)), (1.40, dict(mc=1.25, mw=1.2, mo=.10, bh=.5)), (1.62, dict(eo=1.05, mo=.34)), (1.80, dict(eo=0., arc=1., mo=.42, bh=.65, mw=1.25), 'o'), (2.6, dict(mo=.34)),
        (1.20, dict(ry=-.10, ly=.12)), (1.5, dict(ry=.08, ly=-.04, rx=.225, lx=-.225)), (1.8, dict(ry=.02, ly=.02, rz=.225, lz=.225))])
    br = math.sin(2 * math.pi * (u - 1.7) / 2.2) * ramp(u, 1.6, 2.1); k['bend'] -= 1.2 * br; k['hp'] -= 1.5 * br; k['hr'] += 1.5 * math.sin(u * 1.4) * ramp(u, 1.5, 2.1)
    k['wind'] = .28 + .10 * math.sin(t * 5.1); k['sway'] = .35 * math.sin(t * 4.3); k['swayf'] = -.2
    p = pose(x=HX, yaw=0., blush=.75, teeth=.6, **k); f = Fig(b, p, Q.HERO_LOOK, 0)
    P = _spots(); n = 0
    for i, q_ in P.items():
        q_ = V(*q_); z = np.linalg.norm(q_ - CAM_C[0]); yaw = math.degrees(math.atan2(-(CAM_C[0][0] * .45 - q_[0]), 1.6 - q_[1])) + 12 * (STY[i]['r'][3] - .5)
        waver(b, i, t, q_, yaw, 0 if z < 8.0 else (1 if z < 15 else 2), on=1.); n += 1
    assert n == 365
    W.flakes(b, 220, (-9, 9, -14, 3.0, 0, 6), seed=9, t=t, rad=.013, col=(1, .93, .82), emit=.5)
    gg = np.random.default_rng(23)
    for j in range(60):   # 光点往他们那边飘
        r0 = gg.random(6); a = (t * .28 + r0[0]) % 1; c = V(-3.2 + 6.4 * r0[1], 2.2 - 7 * a, .3 + 2.0 * r0[2] + .15 * math.sin(t * 1.3 + r0[3] * 6)); ell(b, c, I3, V(1, 1, 1) * (.006 + .008 * r0[4]) * math.sin(math.pi * a), V(1, .82, .5), n=5, m=7, emit=5)
    _put(st, b)
    st.sky(srgb('#FFD3A2'), srgb('#7FA9DE'), 1.30, .008, fogcol=srgb('#FFCFA6'), fogstr=1.25)
    _lights(st, dict(sun=('SUN', dict(loc=(0, 0, 9), energy=6.4, col=(1, .75, .45), aim=(-5.2, -8.5, 4.2), angle=.12)),
                     key=('AREA', dict(loc=(2.4, 3.6, 2.5), energy=120, col=(1, .74, .46), size=1.8, aim=(0, .3, .8))),
                     back=('SUN', dict(loc=(0, 0, 9), energy=1.0, col=(1, .72, .62), aim=(4, 6, 3.5), angle=.5))))
    st.camera(tuple(eye), tuple(at), fov); return f


def shot(st, t):
    if t < TB_ - 1e-4: return shotA(st, t)
    if t < TC_ - 1e-4: return shotB(st, t)
    return shotC(st, t)
