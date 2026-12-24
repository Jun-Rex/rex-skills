#!/usr/bin/env python3
"""逐帧渲染。cwd 要在 source/。render.sh 会调它，也能单跑。
  render_frames.py --段 0-960 --出 目录            正式：已有的帧跳过，断了重跑就接着渲（区间含头不含尾）
  render_frames.py --帧 90,100 --宽 640 --采样 6 --出 目录    预览：点名的帧总是重渲（加 --续 才跳过已有的）
  --镜 S5c,S6a 只渲这几个镜头   --步 n 每 n 帧一张   --采样倍 0.5 按比例调各镜头自己的 SPP
  --照抄 和 --步 一起用，没渲的帧照抄前一张（小样用）
  --估时 每个镜头渲一张正片大小的，算出整条要多久，这几张正片接着用
主进程只管派活，真正渲的子进程每 40 帧换一个新的，内存不会涨；子进程崩了、卡死了也接着下一帧。
有缺帧时退出码 3，缺帧清单写在 目录/缺帧.txt，报错写在 目录/渲染日志.txt。"""
import sys, os, re, json, time, shutil, argparse, subprocess, importlib, traceback, signal

HERE = os.path.dirname(os.path.abspath(__file__))
表 = json.load(open(os.path.join(HERE, 'timeline.json'), encoding='utf-8'))
默认采样 = 16
每批 = 40
卡死秒 = 900


def 找镜头(f):
    for s in 表['shots']:
        if s['start'] <= f < s['end']: return s['id']
    raise ValueError(f'帧 {f} 不在时间表里')


def 名(d, f): return os.path.join(d, f'f{f:04d}.png')


def 有(d, f):
    try: return os.path.getsize(名(d, f)) > 200
    except OSError: return False


def 记(d, 话):
    话 = time.strftime('%H:%M:%S ', time.localtime()) + 话
    print(话, flush=True)
    with open(os.path.join(d, '渲染日志.txt'), 'a', encoding='utf-8') as g: g.write(话 + '\n')


def 采样数(m, f, a):
    if a.采样: return a.采样
    s = getattr(m, 'SPP', None)
    if callable(s): s = s(f)
    return max(1, int(round((s or 默认采样) * a.采样倍)))


def 工(a, 帧):
    """子进程：老老实实一帧帧渲。"""
    sys.path.insert(0, HERE); os.chdir(HERE)
    import cv2, numpy as np
    cv2.setNumThreads(int(os.environ.get('OMP_NUM_THREADS', '4')))
    import rt, post
    R = rt.Renderer()
    w = a.宽; h = int(round(w * 表['height'] / 表['width'] / 2)) * 2
    坏 = 0; 爹 = os.getppid()
    for f in 帧:
        if os.getppid() != 爹: sys.exit(0)                      # 主进程没了就别自己偷偷渲
        if 有(a.出, f): continue
        with open(os.path.join(a.出, '.正在渲'), 'w') as g: g.write(str(f))
        for 次 in (1, 2):
            try:
                t0 = time.time()
                m = importlib.import_module('shots.' + 找镜头(f))
                p = dict(m.post(f)) if hasattr(m, 'post') else {}
                if float(p.get('fade', 0)) >= 1:                   # 全黑帧不用渲
                    img = np.zeros((h, w, 3), np.uint8); t1 = t2 = time.time(); spp = 0
                else:
                    fr = m.build(R, f); t1 = time.time()
                    spp = 采样数(m, f, a)
                    rgb, dep = R.render(fr, w, h, spp, frame=f)[:2]; t2 = time.time()
                    坏点 = 1 - float(np.isfinite(rgb).all(axis=2).mean())
                    if 坏点 > .2: raise RuntimeError(f'坏像素 {坏点:.0%}')
                    img = post.apply(rgb, dep, f, **p)
                    if img.max() < 12 and float(p.get('fade', 0)) < .8: raise RuntimeError('整帧是黑的')
                tmp = 名(a.出, f)[:-4] + f'.{os.getpid()}.tmp.png'
                if not cv2.imwrite(tmp, img[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 2]): raise IOError('写图失败')
                os.replace(tmp, 名(a.出, f))
                记(a.出, f'f{f:04d} {找镜头(f)} {spp}采样 {time.time()-t0:.1f}秒（搭 {t1-t0:.1f} 渲 {t2-t1:.1f} 后期 {time.time()-t2:.1f}）')
                break
            except Exception:
                记(a.出, f'!! f{f:04d} 第{次}次出错\n' + traceback.format_exc())
                if 次 == 2: 坏 += 1
    try: os.remove(os.path.join(a.出, '.正在渲'))
    except OSError: pass
    return 坏


def main():
    q = argparse.ArgumentParser(allow_abbrev=False)
    q.add_argument('--帧'); q.add_argument('--段'); q.add_argument('--镜'); q.add_argument('--步', type=int, default=1)
    q.add_argument('--宽', type=int, default=1920); q.add_argument('--采样', type=int, default=0)
    q.add_argument('--采样倍', type=float, default=1.0); q.add_argument('--出', required=True)
    q.add_argument('--续', action='store_true'); q.add_argument('--照抄', action='store_true'); q.add_argument('--估时', action='store_true'); q.add_argument('--工', help=argparse.SUPPRESS)
    a = q.parse_args()
    a.出 = os.path.abspath(a.出); os.makedirs(a.出, exist_ok=True)
    if a.工: sys.exit(4 if 工(a, [int(x) for x in a.工.split(',')]) else 0)

    if a.估时: 帧 = [(s['start'] + min(s['end'], 表['events']['black'])) // 2 for s in 表['shots']]
    elif a.帧: 帧 = [int(x) for x in a.帧.replace('，', ',').split(',') if x.strip()]
    elif a.镜:
        要 = a.镜.replace('，', ',').split(',')
        帧 = [f for s in 表['shots'] if s['id'] in 要 for f in range(s['start'], s['end'], a.步)]
    else:
        x, y = (a.段 or f"0-{表['frames']}").split('-'); 帧 = list(range(int(x), int(y), a.步))
    if a.帧 and not a.续:
        for f in 帧:
            if os.path.exists(名(a.出, f)): os.remove(名(a.出, f))
    for n in os.listdir(a.出):                                     # 上次断电留下的半张图
        if n.endswith('.tmp.png'):
            try: os.kill(int(n.split('.')[1]), 0)
            except (ProcessLookupError, ValueError): os.remove(os.path.join(a.出, n))
            except OSError: pass

    for f in 帧:                                                    # 目录里混进来的小尺寸预览不算数
        if 有(a.出, f) and int.from_bytes(open(名(a.出, f), 'rb').read(20)[16:20], 'big') != a.宽: os.remove(名(a.出, f))

    次数 = {}; t0 = time.time(); 起 = sum(有(a.出, f) for f in 帧); 子 = None
    def 停(*_):
        if 子 and 子.poll() is None: 子.kill()
        sys.exit(130)
    signal.signal(signal.SIGTERM, 停); signal.signal(signal.SIGINT, 停)
    if 起: 记(a.出, f'已有 {起}/{len(帧)} 帧，接着渲')
    while True:
        缺 = [f for f in 帧 if not 有(a.出, f) and 次数.get(f, 0) < 2]
        if not 缺: break
        批 = 缺[:每批]
        cmd = [sys.executable, os.path.abspath(__file__), '--工', ','.join(map(str, 批)), '--宽', str(a.宽),
               '--采样', str(a.采样), '--采样倍', str(a.采样倍), '--出', a.出]
        正 = os.path.join(a.出, '.正在渲')
        if os.path.exists(正): os.remove(正)
        子 = subprocess.Popen(cmd, cwd=HERE)
        动 = time.time(); 前 = None
        while 子.poll() is None:
            time.sleep(.2)
            try: 现 = open(正).read()
            except OSError: 现 = None
            if 现 != 前: 前 = 现; 动 = time.time()
            if time.time() - 动 > 卡死秒:
                记(a.出, f'!! f{前} 卡死超过 {卡死秒} 秒，杀掉换新进程'); 子.kill(); 子.wait(); break
        崩 = 子.returncode not in (0, 4)
        if 崩:                                                     # 段错误之类：只怪正在渲的那一帧
            try: f = int(open(正).read())
            except (OSError, ValueError): f = 批[0]
            次数[f] = 次数.get(f, 0) + 1
            记(a.出, f'!! 子进程退出码 {子.returncode}，当时在渲 f{f:04d}')
        else:
            for f in 批:
                if not 有(a.出, f): 次数[f] = 2                    # 进程里已经重试过一次
        好 = sum(有(a.出, f) for f in 帧); 新 = 好 - 起
        if 新 > 0 and len(帧) > 每批:
            每 = (time.time() - t0) / 新
            记(a.出, f'== {好}/{len(帧)} 帧，平均 {每:.1f} 秒，还要约 {(len(帧)-好)*每/60:.0f} 分钟')
    缺 = [f for f in 帧 if not 有(a.出, f)]
    p = os.path.join(a.出, '缺帧.txt')
    if 缺:
        open(p, 'w').write(','.join(map(str, 缺)) + '\n'); 记(a.出, f'!! 缺 {len(缺)} 帧：{缺[:20]}'); sys.exit(3)
    if os.path.exists(p): os.remove(p)
    if a.估时:
        秒 = {}                                                    # 日志里每张用了几秒，后面的盖掉前面的
        for l in open(os.path.join(a.出, '渲染日志.txt'), encoding='utf-8'):
            m = re.search(r' f(\d+) (\w+) \d+采样 ([\d.]+)秒', l)
            if m: 秒[m[2]] = float(m[3])
        余 = {s['id']: sum(not 有(a.出, f) for f in range(s['start'], s['end'])) for s in 表['shots']}
        print(f"正片还差 {sum(余.values())} 张，渲染大约还要 {sum(秒[k] * n for k, n in 余.items()) / 60:.0f} 分钟", flush=True); return
    if a.照抄:
        for f in 帧:
            for g in range(f + 1, min(f + a.步, 表['frames'])):
                if not 有(a.出, g): shutil.copy(名(a.出, f), 名(a.出, g) + '.写'); os.replace(名(a.出, g) + '.写', 名(a.出, g))
    if len(帧) > 1: 记(a.出, f'齐了 {len(帧)} 帧，用时 {(time.time()-t0)/60:.1f} 分钟')


if __name__ == '__main__': main()
