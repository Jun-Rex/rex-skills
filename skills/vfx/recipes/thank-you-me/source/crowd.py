"""365 天排在路上: 读表、定每个人站哪、朝哪、穿什么、在干什么。i 从 0（1 月 1 日）到 364（12 月 31 日）。"""
import csv, json, os, importlib, glob, math
import numpy as np
from core import *
from act import ACT, Ctx, noise1
import world as W
from config import SET, DAYS
HERE = os.path.dirname(os.path.abspath(__file__))
for f in sorted(glob.glob(HERE + '/actions_*.py')): importlib.import_module(os.path.basename(f)[:-3])
ROWS = list(csv.DictReader(open(DAYS, encoding='utf-8-sig'))); FACE = json.load(open(HERE + '/faces.json', encoding='utf-8'))
assert len(ROWS) == 365
N = 365; ACTN = [r['动作'] for r in ROWS]; MAIN = np.array([r['近景'] == '主' for r in ROWS]); BY = {a: i for i, a in enumerate(ACTN) if MAIN[i]}
SHOES = [srgb(c) for c in ('#2B2A30', '#EDE8DE', '#7A4B34', '#4A5A48', '#3F5F7F', '#C9A35E')]
HOT = set('6 7 8'.split())


def _look(i):
    r = ROWS[i]; g = np.random.default_rng(500 + i); ex = []
    for e in filter(None, r['带着'].split('|')): k, c = e.split(':'); ex.append((k, srgb(c)))
    m = int(r['日期'].split('月')[0]); tee = r['衣服'] == 'tee'
    st = None
    if r['衣服'] in ('tee', 'sweater') and g.random() < .33: st = srgb('#F6F0E2') if srgb(r['上衣色']).mean() < .55 else srgb(r['上衣色']) * .55
    return look(top=srgb(r['上衣色']), bot=srgb(r['裤子色']), cut=r['衣服'], hat=r['帽子'] or None, hatc=srgb(r['帽子色']) if r['帽子色'] else srgb('#55606E'), extra=tuple(ex), sleeve=.36 if tee else .86,
                stripe=st, shoe=SHOES[g.integers(6)], pant=.55 if tee and m in (6, 7, 8) and g.random() < .6 else 1., scarfstyle=int(g.integers(4)))


LOOKS = [_look(i) for i in range(N)]; FACES = [FACE[r['表情']] for r in ROWS]
HERO_LOOK = look(top=srgb(SET['大衣']), bot=srgb('#39415A'), cut='coat', scarfstyle=0, hat='beanie', hatc=srgb(SET['帽子']), shoe=srgb('#4A3A34'))   # 主角

# ---------------------------------------------------------------- 站位: 沿路 + 横向，互相推开，日期顺序基本不变
WIDE = {'box_out': .80, 'stairs_cry': .80, 'desk_sleep': .72, 'mirror_smile': .72, 'cake_alone': .62, 'first_done': .60, 'bike_ride': .75, 'laundry_hang': .75, 'fishing': .7, 'bed_alarm': .7, 'pitch_board': .7, 'guitar': .55, 'kite': .55, 'noodle_burn': .62}
from timing import K
LEAD = {a for a, _ in K['主角']}
def _layout():
    g = np.random.default_rng(77); L = W._s1 - W._s0; u0 = (1 - (np.arange(N) + .5) / N) * L; u = u0.copy(); lat = np.empty(N); km = ko = 0
    for i in range(N - 1, -1, -1):
        if MAIN[i]: sd = 1 if km % 2 else -1; km += 1; lat[i] = sd * (1.55 if ACTN[i] in WIDE else 1.32)
        else: sd = 1 if ko % 2 else -1; lat[i] = sd * (2.45 + .92 * (ko // 2 % 3) + g.normal() * .10); ko += 1
    R = np.array([WIDE.get(a, .50) if MAIN[i] else .43 for i, a in enumerate(ACTN)]); l0 = lat.copy()
    for it in range(400):
        du = u[:, None] - u[None]; dl = lat[:, None] - lat[None]; D = np.hypot(du, dl) + 1e-6; np.fill_diagonal(D, 9); o = np.clip(R[:, None] + R[None] - D, 0, None)
        w = R[None] / (R[:, None] + R[None])
        u += (du / D * o * w).sum(1) * .45 + (u0 - u) * .012; lat += (dl / D * o * w).sum(1) * .30 + (l0 - lat) * .03
        lat = np.sign(l0) * np.clip(np.abs(lat), np.where(MAIN, np.abs(l0) - .06, 2.2), 5.2); u = np.clip(u, .2, L)
    # 正好挡在主角前面的人，往外让一让
    for i in np.flatnonzero(MAIN):
        for j in range(N):
            if j != i and np.sign(lat[j]) == np.sign(lat[i]) and .3 < u[j] - u[i] < 1.6 and abs(lat[j]) < 2.1 and ACTN[i] in LEAD and ACTN[j] not in LEAD: lat[j] += np.sign(lat[j]) * .75
    lead = np.array([a in LEAD for a in ACTN]); lo = np.abs(lat) - .06
    for it in range(900):       # 让开以后再互相推匀，十一个主角不动
        du = u[:, None] - u[None]; dl = lat[:, None] - lat[None]; dl = dl + 1e-3 * np.sign(np.arange(N)[:, None] - np.arange(N)[None]); D = np.hypot(du, dl) + 1e-6; np.fill_diagonal(D, 9); o = np.clip(R[:, None] + R[None] - D, 0, None); mv = ~lead
        u += (du / D * o).sum(1) * .10 * mv; lat += (dl / D * o).sum(1) * .10 * mv; lat = np.sign(l0) * np.clip(np.abs(lat), lo, 6.); u = np.clip(u, .2, L)
    s = u / L; x, y, tx, ty = W.road(s); X = x + ty * lat; Y = y - tx * lat
    # 弯道内侧会挤到一起: 在真实地面上再推开一次，主角和近景不动
    Z = np.stack([X, Y], 1); mv = np.where(MAIN, 0., 1.); jit = np.random.default_rng(5).normal(0, .02, (N, 2))
    Z += jit * mv[:, None]; side = np.stack([ty, -tx], 1); a0 = np.abs(lat)
    for it in range(700):
        d = Z[:, None] - Z[None]; D = np.linalg.norm(d, axis=-1) + 1e-6; np.fill_diagonal(D, 9); o = np.clip(np.minimum(R[:, None] + R[None], .84) - D, 0, None)
        Z += (d / D[..., None] * o[..., None]).sum(1) * .16 * mv[:, None]
        rx_, ry_ = X - side[:, 0] * lat, Y - side[:, 1] * lat; q = (Z[:, 0] - rx_) * side[:, 0] + (Z[:, 1] - ry_) * side[:, 1]; bad = np.abs(q) < np.minimum(a0, 2.0); Z[bad] += (side * ((np.sign(lat) * np.minimum(a0, 2.0) - q))[:, None])[bad] * mv[bad][:, None]
    X, Y = Z.T; D = np.linalg.norm(Z[:, None] - Z[None], axis=-1); np.fill_diagonal(D, 9)
    return s, lat, np.stack([X, Y, W.hf(X, Y)], 1), np.stack([tx, ty], 1), D.min()


S, LAT, POS, TAN, DMIN = _layout()
def _yaw(dx, dy): return np.degrees(np.arctan2(-dx, dy))
_g = np.random.default_rng(9); _j = _g.normal(0, 1, (N, 3))
SCL = .95 + .10 * _g.random(N)
# 朝门: 回头那一下所有人看着他。朝来路: 镜头从 1 月往门口走时看得见脸
YAW_DOOR = _yaw(TAN[:, 0] * 1.0 + (W.HUG[0] - POS[:, 0]) * .02, TAN[:, 1]) + _j[:, 0] * 9
_cx, _cy, _, _ = W.road(np.clip(S + (np.where(MAIN, 1.9, 2.4)) / (W._s1 - W._s0), 0, 1.06)); YAW_ROAD = _yaw(_cx - POS[:, 0], _cy - POS[:, 1]) + _j[:, 1] * 7


YAW_ROAD[BY['phone_home']] += 44      # 侧过来一点，看得见贴在耳朵上的手机
def day(buf, i, t, yaw, lod, pos=None, look_=None, **k):
    p = POS[i] if pos is None else pos
    c = Ctx(buf, t, i + 1, p, yaw, look_ or LOOKS[i], FACES[i], lod, SCL[i], rowcol=LOOKS[i]['top']); ACT.get(ACTN[i], ACT['phone_home'])(c); return c
