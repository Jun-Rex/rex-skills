"""把 设置.json 里的字幕换成片子里的时间，出 工作/字幕/词.json 和 成品/字幕.srt 。由 render.sh 调用。
字幕写的是歌里的时间：[开始唱, 唱完, 这一句]，时间写秒数，或者 "1:05.2"。片子没用到的那几句自动跳过。
一句里的字按开始到唱完平均分，一个一个亮起来。没给歌的时候，写的就是片子里的时间。"""
import json, os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from beat import BPM, EV, FPS, TOTAL, WORK
J = json.load(open(os.path.join(WORK, 'song.json'), encoding='utf-8')); R = os.path.join(WORK, '字幕'); os.makedirs(R, exist_ok=True); W = os.path.join(R, '词.json'); SRT = os.path.join(os.environ['MV_OUT'], '成品', '字幕.srt'); SPB = 60 / BPM
def sec(v):
    if isinstance(v, (int, float)): return float(v)
    p = v.split(':'); return sum(float(x) * 60 ** i for i, x in enumerate(reversed(p)))
def cells(t):                                                           # 汉字一个一格，英文一个词一格，空格跟着前一格
    o = []
    for c in t.strip():
        if o and (c == ' ' or (c.isascii() and o[-1][-1].isascii() and o[-1][-1] != ' ')): o[-1] += c
        else: o.append(c)
    return o
if not J['字幕']:
    for f in (W, SRT):
        if os.path.exists(f): os.remove(f)
    print('没填字幕，跳过'); sys.exit()
A0, A1, B0, B1 = (EV[k] * SPB if k else 0. for k in (None, 's6.急停', 's7.出屏', 's8.关')); parts = [(J['前半段从第几秒放'], A0, A1), (J['后半段从第几秒放'], B0, B1)] if J['歌'] else [(A0, A0, A1), (B0, B0, B1)]; out = []
for s0, a, b in parts:                                                  # 歌里第 s0 秒，落在片子的 a 到 b
    for s, e, t in sorted(([sec(s), sec(e), t] for s, e, t in J['字幕']), key=lambda l: l[0]):
        s, e = s - s0 + a, e - s0 + a; c = cells(t)
        if s < a - .05 or s >= b - .3 or not c: continue
        d = (max(e, s + .3) - s) / len(c); u = [dict(c=w, a=round(s + i * d, 3), b=round(s + (i + 1) * d, 3), sung=s + i * d < b - .15) for i, w in enumerate(c)]; cut = round(b, 3) if e > b else None; out.append(dict(u=u, cut=cut, e=cut or u[-1]['b'], text=t.strip()))
if not out: sys.exit('字幕一句都没落在片子用到的那两段里，看看填的是不是歌里的秒数')
for i, l in enumerate(out):
    l['in'] = round(max(0, l['u'][0]['a'] - .22), 3); nx = out[i + 1]['u'][0]['a'] - .24 if i + 1 < len(out) else 1e9; l['out'] = round(l['cut'] or min(l['e'] + .55, max(nx, l['in'] + .3)), 3)
for n, d in ((W, out), (os.path.join(R, '拍.json'), dict(fps=FPS, total=TOTAL, era=[EV[k] * SPB for k in ('s2.穿屏', 's3.穿窗', 's4.穿窗', 's5.玻璃', 's6.急停', 's7.出屏')], wake=EV['s8.自亮'] * SPB))): json.dump(d, open(n, 'w', encoding='utf-8'), ensure_ascii=False)
T = lambda v: '%02d:%02d:%02d,%03d' % (v // 3600, v // 60 % 60, v % 60, int(v % 1 * 1000)); open(SRT, 'w', encoding='utf-8').write(''.join(f'{i + 1}\n{T(l["in"])} --> {T(l["out"])}\n{l["text"]}\n\n' for i, l in enumerate(out)))
for l in out: print(f"{l['in']:.2f} 到 {l['out']:.2f} 秒  {l['text']}" + ('（唱到一半歌停了）' if l['cut'] else ''))
