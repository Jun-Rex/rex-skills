"""逐帧渲染，断了接着跑。
python render.py 输出目录 [--帧 0-935] [--步 1] [--宽 1920] [--采样 8] [--重渲]
已经有的图会跳过。多开几个进程用 --份 1/4 这种写法分帧。"""
import sys, os, time, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
a = argparse.ArgumentParser(); a.add_argument('out'); a.add_argument('--帧', default=''); a.add_argument('--步', type=int, default=1); a.add_argument('--宽', type=int, default=1920); a.add_argument('--采样', type=int, default=8); a.add_argument('--重渲', action='store_true'); a.add_argument('--份', default='1/1')
z = a.parse_args()
from world import Set as Stage
import film
from timing import NF
fr = []
for p in (z.帧 or '0-%d' % (NF - 1)).split(','):
    x = p.split('-'); fr += list(range(int(x[0]), int(x[-1]) + 1, z.步 if len(x) > 1 else 1))
i, n = map(int, z.份.split('/')); fr = fr[i - 1::n]; os.makedirs(z.out, exist_ok=True)
st = None; sg = -1; t0 = time.time(); done = 0
for f in fr:
    p = os.path.join(z.out, '%04d.png' % f)
    if os.path.exists(p) and os.path.getsize(p) > 1000 and not z.重渲: continue
    t = time.time()
    if film.seg(f / 24) != sg: sg = film.seg(f / 24); st = Stage(z.宽, round(z.宽 * 9 / 16 / 2) * 2, z.采样 if sg < 2 else (z.采样 + 1) // 2)   # 后两镜减半，看不出差别，省一半时间
    film.frame(st, f / 24); b = time.time() - t; st.render(p + '.tmp.png'); os.replace(p + '.tmp.png', p); done += 1
    print('帧 %d 搭 %.1f 秒 共 %.1f 秒' % (f, b, time.time() - t), flush=True)
print('完成 %d 张, %.1f 秒' % (done, time.time() - t0))
