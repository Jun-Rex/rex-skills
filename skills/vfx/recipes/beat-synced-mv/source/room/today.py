"""第 7、8 段：2026 年的房间 + 真实小水獭 + 悬浮窗口。由 render.sh 调用
已有的帧跳过，断了再跑接着渲。"""
import sys, os, time, argparse; D = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [D, os.path.join(D, '..')]
import bpy, numpy as np, beat as B
from room import build, frames_of
from otter_scene import Chuan
from floating_windows import Windows, ss, hit, OUT, LASTK
import otter_moves as A
from PIL import Image
a = argparse.ArgumentParser(); a.add_argument('--frames', default=f'{B.frame(21, 1)}-{B.TOTAL - 1}'); a.add_argument('--out', default='.'); a.add_argument('--scale', type=int, default=100); a.add_argument('--spp', type=int, default=12); a = a.parse_args(); os.makedirs(a.out, exist_ok=True)
E = B.EV; W = round(1920 * a.scale / 100); todo = [f for f in frames_of(a.frames) if not os.path.exists(f'{a.out}/f{f:04d}.png')]; print('要渲', len(todo), '帧', flush=True)
if not todo: sys.exit()
t0 = time.time(); R = build('2026'); C = Chuan(res=.0075 if a.scale >= 60 else .011); WN = Windows(); print('建好', round(time.time() - t0, 1), '秒', flush=True)
black = Image.new('RGB', (W, W * 9 // 16)); S6 = f'{OUT}/大屏/s6.png'
def act(b, cam):
    p = dict(A.act(b, cam)); p['sq'] = min(.24, p.get('sq', 0)); return p
for f in todo:
    t = time.time(); b = B.at(f); p = f'{a.out}/f{f:04d}.png'
    if b > E['s8.关'] + 1.15: black.save(p + '.tmp', 'PNG'); os.replace(p + '.tmp', p); continue                                        # 关机以后全黑
    k = max(0, min(LASTK, (f - B.ev_frame('s7.开工') + 2) // 2)); cam = R.at(b); q = E['s7.满屋']; img = S6 if b < q else f'{OUT}/窗口/w02/{k:04d}.png'
    lum = 1.3 * (1 - ss(80, 82.5, b)) + 1.25; glow = 5 + 16 * hit(b, E['s7.出屏'], 1.1) + 5 * ss(q - .1, q + .1, b)
    dim = 1 - .75 * ss(E['s8.拉开'] + 5, E['s8.自亮'] - .5, b)                                  # 大屏慢慢睡过去，把安静留给老电脑
    R.big(img if os.path.exists(img) else None, lum * dim, (.85, .92, 1), glow * dim)
    if hasattr(R, '燃'): getattr(R, '燃')(ss(q - .05, q + .25, b) * (.7 + .3 * ss(q + 6, q + 8, b)) * (1 - .8 * ss(E['s8.拉开'], E['s8.拉开'] + 6, b)))
    C.pose(act(b, tuple(np.array(cam['loc'])))); WN.update(b, np.array(cam['loc'])); R.render(p, W, a.spp); print('帧', f, '拍', round(b, 2), round(time.time() - t, 1), '秒', flush=True)
