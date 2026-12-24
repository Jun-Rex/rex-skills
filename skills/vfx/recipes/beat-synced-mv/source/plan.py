"""听歌找拍子：python plan.py 设置.json ，由 render.sh 调用。
量出速度和第一拍在哪，挑出歌里要用的两段，写工作文件夹里的 timeline.json（动作表加上这首歌的速度）和 song.json（从歌里第几秒开始放）。
片子要歌里的两段：前半段 74 拍，放在 0 到第 74 拍，前 16 拍是老房间，第 17 拍撞进屏幕；接着 6 拍全静；后半段 46 拍，小水獭冲出屏幕那一下起。"""
import json, os, sys, numpy as np, listen
D = os.path.dirname(os.path.abspath(__file__)); WORK = os.environ['MV_WORK']; A_BEATS, B_BEATS = 74, 46
LIMIT = {'招牌': 5, '海报': 2, '待办': 6, '彩字': 6, '好友': 7}                                  # 最多几个字，再长画面里放不下
wide = lambda s: sum(.5 if c.isascii() else 1 for c in s)                        # 英文、数字算半个字
def stop(m): sys.exit('停：' + m)
def settings(path):
    try: s = json.load(open(path, encoding='utf-8'))
    except ValueError as e: stop(f'设置.json 写错了：{e}')
    d = json.load(open(os.path.join(D, 'settings.example.json'), encoding='utf-8')); u = {**d, **s}; u['聊天'] = {**d['聊天'], **u['聊天']}; u['主页'] = {**d['主页'], **u['主页']}
    for k, n in (('年份', 7), ('好友', 8), ('彩字', 4), ('海报', 4), ('待办', 12)):
        if len(u[k]) != n: stop(f'「{k}」要正好 {n} 个，现在 {len(u[k])} 个')
    if len(u['聊天']['几句']) != 6: stop('「聊天」里的「几句」要正好 6 句，一句对方、一句自己，轮着来')
    if len(u['主页']['几行']) != 3: stop('「主页」里的「几行」要正好 3 行')
    if not all(len(y) == 4 and y.isascii() and y.isdigit() for y in u['年份']): stop('「年份」每个要四位数字，带引号')
    for k, n in LIMIT.items():
        for w in [u[k]] if isinstance(u[k], str) else u[k]:
            if wide(w) > n: stop(f'「{k}」里的「{w}」太长，最多 {n} 个字')
    for w, n in [(w, 11) for w in u['聊天']['几句']] + [(w, 9) for w in u['主页']['几行']] + [(u['主页']['名字'], 6), (u['主页']['标题'], 6), (u['聊天']['对方'], 7)]:
        if wide(w) > n: stop(f'「{w}」太长，最多 {n} 个字')
    return u
def pick(path, u):
    x = listen.load(path); dur = len(x) / listen.SR
    if dur < 40: stop(f'这首只有 {dur:.0f} 秒，太短了，至少要四十秒')
    a = listen.analyse(x, u['速度']); t0, spb, n, db = a['t0'], a['spb'], a['n'], a['db']; bars = np.arange(a['head'], n - 3, 4); sec = lambda i: t0 + i * spb
    lv = lambda i, j: db[max(0, i):max(1, j)].mean(); up = lambda i, k: min(6, lv(i, i + k) - lv(i - k, i)) if i >= k else 0
    fitA, fitB = ([i for i in bars if sec(i + k) <= dur - .05] for k in (A_BEATS, B_BEATS))
    if not fitA: stop(f'这首只有 {dur:.0f} 秒，前半段要连着放 {A_BEATS * spb:.0f} 秒，不够')
    A = max([i for i in fitA if i <= max(bars[0], n // 3)], key=lambda i: up(i + 16, 16) - .03 * i)                    # 十六拍以后歌一下子满起来的地方，越靠前越好
    B = max([i for i in fitB if i >= A + 32] or fitB, key=lambda i: lv(i, i + 32) + .7 * up(i, 8))                      # 又响、又是突然响起来的地方，多半是副歌
    out = {}
    for k, i, m in (('前半段从第几秒放', A, A_BEATS), ('后半段从第几秒放', B, B_BEATS)):
        if u[k] is not None: i = max(0, round((float(u[k]) - t0) / spb))                                              # 手填的挪到最近的一拍上
        if sec(i + m) > dur: stop(f'「{k}」太靠后，从那里起歌只剩 {dur - sec(i):.0f} 秒，要 {m * spb:.0f} 秒')
        out[k] = round(sec(i), 3)
    print(f"歌 {dur:.1f} 秒，速度 {a['bpm']:.2f} 拍每分，小节的头一拍在第 {sec(a['head']):.2f} 秒")
    print(f"整首歌有 {a['hold'] * 100 if not u['速度'] else 100 - a['bad'] * 100:.0f}% 的段落踩得住这个拍子" + ('' if a['bad'] < .2 else '。提醒：有些地方踩不住，要么歌忽快忽慢，要么那几段没有鼓，小样里多听一遍，不行就换一首'))
    print('每 8 拍有多响（第几秒：分贝，越接近 0 越响）', '  '.join(f'{sec(i):.1f}:{lv(i, i + 8):.0f}' for i in bars[::2])); return dict(歌=os.path.abspath(path), bpm=round(a['bpm'], 3), 长=round(dur, 2), **out)
u = settings(sys.argv[1]); tl = json.load(open(os.path.join(D, 'timeline.json'), encoding='utf-8'))
if u['歌']:
    p = os.path.expanduser(u['歌']); p = p if os.path.isabs(p) else os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), p)
    if not os.path.isfile(p): stop(f'找不到歌 {p}')
    song = pick(p, u)
else: song = dict(歌='', bpm=float(u['速度'] or 128)); print('没给歌，用程序合成的鼓点')
if not 90 <= song['bpm'] < 180: stop('速度要在 90 到 180 之间。慢歌填两倍，快歌填一半，画面照样踩得上')
print(f"片子一共 {tl['总小节'] * 4 * 60 / song['bpm']:.1f} 秒")
for k in ('前半段从第几秒放', '后半段从第几秒放'):
    if k in song: print(k.replace('第几秒', f'歌里第 {song[k]:.2f} 秒'))
T = dict(设置={k: u[k] for k in ('年份', '招牌', '聊天', '主页', '好友', '彩字', '海报', '待办')}, bpm=song['bpm'], **tl); song['字幕'] = u['字幕']
old = os.path.join(WORK, 'timeline.json')
if os.path.exists(old):                                                   # 渲过的图是照老设置画的，换了就不能接着用
    o = json.load(open(old, encoding='utf-8')); G = {'网页': ('年份', '招牌', '聊天', '主页', '好友', '彩字'), '窗口 今天': ('海报', '待办')}; gone = []
    if any(o[k] != T[k] for k in ('bpm', '段', '点')): gone = ['网页', '老屏', '大屏', '窗口', '房间', '今天', '成片帧']
    else: gone = [d for g, ks in G.items() if any(o['设置'][k] != T['设置'][k] for k in ks) for d in g.split()]; gone += ['成片帧'] if gone else []
    gone = [d for d in gone if os.path.isdir(os.path.join(WORK, d))]
    if gone: stop('换了' + ('歌的速度或动作表' if '房间' in gone else '画面里的字') + '，已经渲好的旧图不能用了。要接着做，先删掉这几个再跑同一条命令；想留着旧的，就另开一个文件夹。\n' + f'cd "{WORK}" && rm -r ' + ' '.join(gone))
for n, d in (('timeline.json', T), ('song.json', song)):
    f = os.path.join(WORK, n); json.dump(d, open(f + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(f + '.tmp', f)
