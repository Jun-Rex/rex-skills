"""听歌、排镜头：python plan.py 片子的文件夹 ，由 render.sh 调用。
量出速度，让 arrange.mjs 按这个速度排镜头，再定从歌的第几秒放起，让「炸开」那一下正好落在副歌的头一拍上。结果写进 工作/params.json 。"""
import json, os, subprocess, sys, numpy as np, listen
D = os.path.dirname(os.path.abspath(__file__)); WORK = os.environ['MV_WORK']; P = sys.argv[1]
def stop(m): sys.exit('停：' + m)
wide = lambda s: sum(.5 if c.isascii() else 1 for c in s)                        # 英文、数字算半个字
try: u = {**json.load(open(os.path.join(D, '..', 'settings.example.json'), encoding='utf-8')), **json.load(open(os.path.join(P, '设置.json'), encoding='utf-8'))}
except ValueError as e: stop(f'设置.json 写错了：{e}')
if len(u['新闻']) != 3: stop('「新闻」要正好三行：标题、数字、来源')
if len(u['纸条']) != 4: stop('「纸条」要正好四个字')
for k, n in (('拒信', 4), ('爸爸的手机', 5), ('气泡', 11), ('最后一行字', 14)):
    if wide(u[k]) > n: stop(f'「{k}」太长，最多 {n} 个字')
for w in u['新闻']:
    if wide(w) > 12: stop(f'「新闻」里的「{w}」太长，最多 12 个字')
a = None
if u['歌']:
    f = os.path.expanduser(u['歌']); f = f if os.path.isabs(f) else os.path.join(P, f)
    if not os.path.isfile(f): stop(f'找不到歌 {f}')
    x = listen.load(f); dur = len(x) / listen.SR; a = listen.analyse(x, u['速度'], 70, 140); bpm = round(a['bpm'], 3)
else: bpm = float(u['速度'] or 96); print('没给歌，出一条没有声音的')
if not 70 <= bpm < 140: stop('速度要在 70 到 140 之间。慢歌填两倍，快歌填一半，画面照样踩得上')
if subprocess.run(['node', os.path.join(D, 'arrange.mjs'), str(bpm), os.path.join(P, '手排.json')]).returncode: stop('镜头没排成，看上面')
plan = json.load(open(os.path.join(WORK, 'plan.json'), encoding='utf-8')); spb = 60 / bpm; before, after = plan.pop('before'), plan.pop('after'); print(f'片子一共 {(before + after) * spb:.1f} 秒，「炸开」在第 {before * spb:.2f} 秒，后面还有 {after * spb:.1f} 秒')
song = None
if a:
    t0, n, db = a['t0'], a['n'], a['db']; sec = lambda i: t0 + i * spb; lv = lambda i, j: db[max(0, i):max(1, j)].mean(); up = lambda i, k: min(6, lv(i, i + k) - lv(i - k, i)) if i >= k else 0; bars = np.arange(a['head'], n - 3, 4)
    print(f"歌 {dur:.1f} 秒，速度 {bpm:.2f} 拍每分，小节的头一拍在第 {sec(a['head']):.2f} 秒")
    print(f"整首歌有 {a['hold'] * 100 if not u['速度'] else 100 - a['bad'] * 100:.0f}% 的段落踩得住这个拍子" + ('' if a['bad'] < .2 else '。提醒：有些地方踩不住，要么歌忽快忽慢，要么那几段没有鼓，小样里多听一遍，不行就换一首'))
    print('每 8 拍有多响（第几秒：分贝，越接近 0 越响）', '  '.join(f'{sec(i):.1f}:{lv(i, i + 8):.0f}' for i in bars[::2]))
    fit = [i for i in bars if i >= before - .5 and sec(i + after) <= dur + 1]
    if u['副歌从第几秒开始'] is not None:
        i = round((float(u['副歌从第几秒开始']) - t0) / spb)                                                  # 手填的挪到最近的一拍上
        if sec(i) < before * spb - .05: stop(f'副歌前面至少要有 {before * spb:.0f} 秒的歌，这里只有 {sec(i):.0f} 秒。用后面那遍副歌')
        if sec(i + after) > dur + 1: stop(f'副歌起头到歌完只剩 {dur - sec(i):.0f} 秒，要 {after * spb:.0f} 秒。用前面那遍副歌')
    elif not fit: stop(f'这首放不下：副歌前要 {before * spb:.0f} 秒，副歌后要 {after * spb:.0f} 秒，歌只有 {dur:.0f} 秒')
    else: i = max(fit, key=lambda i: lv(i, i + 32) + .7 * up(i, 8))                                             # 又响、又是突然响起来的地方，多半是副歌
    start = max(0, sec(i - before)); song = dict(file=os.path.abspath(f), start=round(start, 3)); print(f'副歌从歌里第 {sec(i):.2f} 秒起，片子从歌里第 {start:.2f} 秒放起')
plan.update(words=dict(news=u['新闻'], reject=u['拒信'], dad=u['爸爸的手机'], note=u['纸条'], bubble=u['气泡']), song=song, captions=u['字幕'], text=dict(line=u['最后一行字'], shot='s7_city', inSec=2.3, offsetY=275))
o = os.path.join(WORK, 'params.json'); json.dump(plan, open(o + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(o + '.tmp', o)
