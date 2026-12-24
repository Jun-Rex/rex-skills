"""估时：用正片的尺寸各渲几张，算整条要多久。由 ESTIMATE=1 bash render.sh 调用。渲出来的就是正片的帧，后面接着用，不浪费。"""
import os, re, subprocess, sys, time
from beat import WORK, TOTAL, frames, ev_frame, frame
D = os.path.dirname(os.path.abspath(__file__)); spp, scale, w, h, sub = sys.argv[1:6]; J = lambda *k: ','.join(str(x) for x in k)
web = [ev_frame('s2.握手') + 9, ev_frame('s3.跳3'), ev_frame('s4.加速') + 3, ev_frame('s5.滑3') + 3]
jobs = [('网页段', 'web', ['node', 'render.cjs', '--frames', J(*web), '--out', f'{WORK}/网页', '--w', w, '--h', h, '--sub', sub, '--v', '1'], len(frames('web')), '网页', web, r'^\d+ (\d+)$', .001),
        ('老房间', 'room', [sys.executable, 'room.py', '--era', '1998', '--frames', J(0, frame(3)), '--spp', spp, '--scale', scale, '--out', f'{WORK}/房间'], len(frames('room')), '房间', [0, frame(3)], r'^帧 .* ([\d.]+) 秒$', 1),
        ('今天', 'room', [sys.executable, 'today.py', '--frames', J(ev_frame('s7.落地'), ev_frame('s7.满屋') + 40, ev_frame('s8.自亮')), '--spp', spp, '--scale', scale, '--out', f'{WORK}/今天'], len(frames('today')), '今天', [ev_frame('s7.落地'), ev_frame('s7.满屋') + 40, ev_frame('s8.自亮')], r'^帧 .* ([\d.]+) 秒$', 1),
        ('合成', 'composite', ['node', 'composite.cjs', '--frames', J(*web), '--w', w, '--h', h, '--out', f'{WORK}/成片帧'], TOTAL, '成片帧', web, r'^帧 \d+ (\d+) ms', .001)]
total = 0
for name, cwd, cmd, n, out, fs, pat, k in jobs:
    for f in fs:                                                          # 估过一次的删掉重量
        p = f'{WORK}/{out}/f{f:04d}.png'
        if os.path.exists(p): os.remove(p)
    r = subprocess.run(cmd, cwd=os.path.join(D, cwd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); t = [float(x) * k for x in re.findall(pat, r.stdout, re.M)]
    if r.returncode or not t: sys.exit(f'{name}没跑成：\n' + r.stdout[-2000:])
    t = t[1:] or t                                                        # 头一张带着准备时间，不算
    s = sum(t) / len(t); total += s * n; print(f'{name}：每张大约 {s:.1f} 秒，一共 {n} 张，约 {s * n / 60:.0f} 分钟', flush=True)
print(f'整条大约还要 {total / 60 + 10:.0f} 分钟（多算了十分钟，用来做声音、导出、检查）')
