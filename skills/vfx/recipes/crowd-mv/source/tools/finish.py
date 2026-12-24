"""渲好的帧 + 歌 + 最后那行字 + 字幕 → 一条成片，再查一遍。由 render.sh 调用。
字幕写的是歌里的时间：[开始唱, 唱完, 这一句]，秒数或者 "1:05.2"。没给歌的时候，写的就是片子里的时间。"""
import json, os, subprocess, sys, wave, numpy as np
from PIL import Image, ImageDraw
D = os.path.dirname(os.path.abspath(__file__)); W = os.environ['MV_WORK']; OUT = os.environ['MV_OUT']; STEP = int(os.environ.get('MV_STEP') or 1); O, C, X = OUT + '/成品', OUT + '/检查', W + '/字'
for d in (O, C, X): os.makedirs(d, exist_ok=True)
P = json.load(open(W + '/params.json', encoding='utf-8')); FPS, SPB = P['fps'], 60 / P['bpm']; start = {}; b = 0
for s in P['sections']:
    for x in s['shots']: start[x[0]] = b; b += x[1]
N = int(b * SPB * FPS + .5); DUR = N / FPS; song = P['song']; FR = list(range(0, N, STEP)); png = lambda f: f'{W}/帧/{f:05d}.png'
miss = [f for f in FR if not os.path.exists(png(f))]
if miss: sys.exit(f'缺帧 {miss[:10]}，把同一条命令再跑一遍')
size = Image.open(png(0)).size; ff = lambda *a, **k: subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', *map(str, a)], check=True, **k)
# ---- 歌：从定好的那一秒放起，开头轻轻推进来，结尾收掉，太尖的地方压一下
if song:
    SR = 48000; n = int(round(DUR * SR)); x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', song['file'], '-vn', '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, '<f4').reshape(-1, 2).astype(float)
    i = int(round(song['start'] * SR)); y = x[i:i + n]; y = np.pad(y, ((0, n - len(y)), (0, 0))); y = y / (np.abs(y).max() + 1e-9) * 10 ** (-2 / 20); k = int(.25 * SR); y[:k] *= np.linspace(0, 1, k)[:, None]; k = int(1.2 * SR); y[-k:] *= (np.cos(np.linspace(0, np.pi / 2, k)) ** 2)[:, None]
    with wave.open(W + '/歌.wav', 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes())
# ---- 字：换成片子里的时间，提前 0.1 秒出，唱完多留 0.25 秒，离下一句不到 0.6 秒就留到下一句
sec = lambda v: float(v) if isinstance(v, (int, float)) else sum(float(q) * 60 ** i for i, q in enumerate(reversed(v.split(':')))); t0 = song['start'] if song else 0; L = []; tin = start[P['text']['shot']] * SPB + round(P['text']['inSec'] / SPB * 2) / 2 * SPB
for a, e, t in sorted(P['captions'], key=lambda c: sec(c[0])):
    a, e = sec(a) - t0, sec(e) - t0
    if a < -.3 or a > DUR - .3: continue
    L.append([max(0, a - .1), min(e, DUR), t.strip().replace('，', ' ').rstrip('。')])
if P['captions'] and not L: sys.exit('字幕一句都没落在片子用到的那一段里，看看填的是不是歌里的秒数')
for i, l in enumerate(L): nx = L[i + 1][0] if i + 1 < len(L) else 1e9; l[1] = nx if nx - l[1] < .6 else l[1] + .25
for l in L:
    if l[1] > tin and l[0] < tin + 5: print(f'提醒：「{l[2]}」和最后那行字同时在画面上，位置不重叠，看一眼顺不顺')
H = 140; json.dump(dict(line=P['text']['line'], offsetY=P['text']['offsetY'], h=H, captions=[l[2] for l in L]), open(X + '/字.json', 'w', encoding='utf-8'), ensure_ascii=False); subprocess.run(['node', D + '/text_images.mjs'], check=True)
IM = [np.asarray(Image.open(f'{X}/{i}.png').convert('RGBA')).astype(np.float32) for i in range(len(L))]; Z = np.zeros((H, 1920, 4), np.uint8).tobytes(); R = FPS / STEP
p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'1920x{H}', '-r', f'{FPS}/{STEP}', '-i', '-', '-c:v', 'qtrle', X + '/字幕.mov'], stdin=subprocess.PIPE)
for f in FR:
    t = f / FPS; k = next((i for i, l in enumerate(L) if l[0] <= t < l[1]), None)
    if k is None: p.stdin.write(Z); continue
    a, e, _ = L[k]; cont = k + 1 < len(L) and L[k + 1][0] == e; v = min(1, (t - a) * 8 + .33, 1 if cont else (e - t) * 6); im = IM[k].copy(); im[..., 3] *= v; p.stdin.write(im.astype(np.uint8).tobytes())
p.stdin.close(); p.wait()
T = lambda v: '%02d:%02d:%02d,%03d' % (v // 3600, v // 60 % 60, v % 60, int(v % 1 * 1000)); srt = O + '/字幕.srt'
if L: open(srt, 'w', encoding='utf-8').write(''.join(f'{i + 1}\n{T(a)} --> {T(min(e, DUR))}\n{t}\n\n' for i, (a, e, t) in enumerate(L)))
elif os.path.exists(srt): os.remove(srt)
# ---- 合成
open(W + '/帧.txt', 'w', encoding='utf-8').write(''.join(f"file '{png(f)}'\n" for f in FR)); base = ['-r', f'{FPS}/{STEP}', '-f', 'concat', '-safe', '0', '-i', W + '/帧.txt']; snd = lambda i: ['-i', W + '/歌.wav'] if song else []; bt = 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p'; w_, h_ = size; k = w_ / 1920
V = ['-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-profile:v', 'high', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart']; A = ['-c:a', 'aac', '-b:a', '320k'] if song else []
def out(name, *a): f = f'{O}/{name}'; ff(*a, '-frames:v', len(FR), f + '.part.mp4'); os.replace(f + '.part.mp4', f); return f
film = out('成片.mp4', *base, '-loop', 1, '-framerate', f'{FPS}/{STEP}', '-i', X + '/最后一行.png', '-i', X + '/字幕.mov', *snd(3), '-filter_complex', f"[1:v]format=rgba,scale={w_}:{h_},fade=t=in:st={tin:.4f}:d={SPB:.4f}:alpha=1[t];[2:v]format=rgba,scale={w_}:{round(H * k)}[s];[0:v][s]overlay=0:{round(934 * k)}:format=gbrp[c];[c][t]overlay=format=gbrp:enable='gte(t,{tin:.4f})',{bt}[v]", '-map', '[v]', *(['-map', '3:a'] if song else []), *A, *V)
out('没有字.mp4', *base, *snd(1), '-map', '0:v', *(['-map', '1:a'] if song else []), '-vf', bt, *A, *V)
# ---- 检查。「该看到什么」那张表里的画面，从成片里抽
mid = lambda s, u: start[s] + u * next(x[1] for q in P['sections'] for x in q['shots'] if x[0] == s)
KEY = [('s1_city', .3), ('s1_student', .4), ('s1_girl', .3), ('s2_phone', .5), ('s2_books', .5), ('s2_slope', .75), ('s3_egg', .6), ('s3_pick', .5), ('s3_lesson', .5), ('s3_note', .45), ('s3_read', .6), ('s3_cart', .6), ('s4_back', .72), ('s5_run', .1), ('s5_merge', .3), ('s5_sea', .15), ('s5_sea', .9), ('s6_girl', .7), ('s6_aunt', .8), ('s7_city', .85)]
raw = lambda vf, w, h, c: np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', film, '-vf', vf, '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'rgb24' if c == 3 else 'gray', '-'], capture_output=True, check=True).stdout, np.uint8).reshape(-1, h, w, c)
idx = [min(len(FR) - 1, round(mid(s, u) * SPB * FPS / STEP)) for s, u in KEY]; pick = raw("select='" + '+'.join(f'eq(n,{i})' for i in sorted(set(idx))) + "',scale=480:270", 480, 270, 3); got = dict(zip(sorted(set(idx)), pick)); im = Image.new('RGB', (480 * 5, 270 * 4))
for i, f in enumerate(idx): im.paste(Image.fromarray(got[f]), (i % 5 * 480, i // 5 * 270))
im.save(C + '/关键画面.jpg', quality=90); hs = max(1, round(FPS / STEP / 2)); ff('-i', film, '-vf', f"select='not(mod(n,{hs}))',scale=240:-2,tile=12x{-(-(len(FR) // hs + 1) // 12)}", '-frames:v', 1, C + '/每半秒一格.jpg')
if STEP > 1: print('小样好了'); sys.exit()
bad = []; Q = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-of', 'json', film], capture_output=True, text=True).stdout)['streams']; v = next(s for s in Q if s['codec_type'] == 'video')
if (v['width'], v['height'], v['r_frame_rate'], int(v['nb_read_frames'])) != (1920, 1080, '24/1', N): bad.append(f"尺寸或张数不对：{v['width']}×{v['height']} {v['r_frame_rate']} {v['nb_read_frames']} 张，应该 {N} 张")
g = raw('scale=64:36', 64, 36, 1)[..., 0].astype(float); m = g.mean((1, 2)); black = [i for i in range(N) if m[i] < 4]
if black: bad.append(f'黑帧 {black[:20]}')
d = np.abs(np.diff(g, axis=0)).mean((1, 2)); two = np.abs(g[2:] - g[:-2]).mean((1, 2)); fl = [i for i in range(1, N - 1) if min(d[i - 1], d[i]) > 5 and two[i - 1] < min(d[i - 1], d[i]) * .45]
if fl: bad.append(f'一闪而过的帧，打开 工作/帧/ 里对应的图看：{fl[:20]}')
open(C + '/结果.txt', 'w', encoding='utf-8').write('\n'.join(bad + [f'{N} 张，{DUR:.2f} 秒，「炸开」在第 {round(start["s5_run"] * SPB * FPS)} 帧', f'共 {len(bad)} 处不对']) + '\n'); print(open(C + '/结果.txt', encoding='utf-8').read())
