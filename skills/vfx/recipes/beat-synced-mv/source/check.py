"""成片自查：规格、帧数、黑帧、单帧闪、卡住的帧、声画对拍，再拼总览和换年代连续帧。结果写 检查/结果.txt。小样只拼图，不算数"""
import subprocess, os, json, sys, wave, numpy as np; from PIL import Image, ImageDraw; from beat import *
R = WORK; O = os.environ['MV_OUT'] + '/成品'; C = os.environ['MV_OUT'] + '/检查'; os.makedirs(C, exist_ok=True); L = []; bad = []
def say(ok, s): L.append(('好　' if ok else '不对 ') + s); print(L[-1], flush=True); ok or bad.append(s)
ALL = frames('all')
def sheet(idx, cols, name, w=480):
    h = w * 9 // 16; im = Image.new('RGB', (cols * w, ((len(idx) + cols - 1) // cols) * h)); dr = ImageDraw.Draw(im)
    for n, i in enumerate(idx): x, y = n % cols * w, n // cols * h; im.paste(Image.open(f'{R}/成片帧/f{min(i // STEP, len(ALL) - 1) * STEP:04d}.png').convert('RGB').resize((w, h), Image.LANCZOS), (x, y)); dr.text((x + 6, y + 4), str(i), fill=(255, 255, 0))
    im.save(f'{C}/{name}.jpg', quality=88)
def sheets():
    L2 = list(range(0, TOTAL, 12)); half = 64
    for n in range(0, len(L2), half): sheet(L2[n:n + half], 8, f'总览{n // half + 1}', 240)
KEY = (1.8, 11, 14.8, 16.6, 24, 33.2, 46.2, 51.7, 61.4, 68.3, 76.6, 80.3, 90.5, 97, 121, 127.5)                 # 第几拍，和 RECIPE.md 那张表一一对应
def keys():                                                               # 从做好的 mp4 里抽，不是从单张图里抽
    f = next(p for p in (f'{O}/{n}.mp4' for n in ('整片_配歌_带字幕', '整片_带鼓点_带字幕', '整片_配歌', '整片_带鼓点')) if os.path.exists(p)); n = [round(b * 60 / BPM * FPS / STEP) for b in KEY]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f, '-vf', "select='" + '+'.join(f'eq(n,{i})' for i in n) + "',scale=480:-2,tile=4x4", '-frames:v', '1', f'{C}/关键画面.jpg'], check=True)
keys()
if STEP > 1: sheets(); print('小样的拼图好了，每格上的黄字是第几帧'); sys.exit()
def probe(f): return json.loads(subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-show_format', '-of', 'json', f], capture_output=True, text=True).stdout)
for f in ('整片_带鼓点.mp4', '整片_无声.mp4', *(['整片_配歌.mp4'] if os.path.exists(f'{O}/整片_配歌.mp4') and os.path.exists(R + '/铺歌声.wav') else [])):
    j = probe(f'{O}/{f}'); v = next(s for s in j['streams'] if s['codec_type'] == 'video'); a = [s for s in j['streams'] if s['codec_type'] == 'audio']; n = int(v['nb_read_frames'])
    say(v['codec_name'] == 'h264' and (v['width'], v['height']) == (1920, 1080) and v['r_frame_rate'] == '24/1' and v['pix_fmt'] == 'yuv420p' and n == TOTAL, f"{f} {v['width']}×{v['height']} {v['r_frame_rate']} {v['pix_fmt']} {n} 帧 {float(j['format']['duration']):.2f} 秒"); say(bool(a) == ('无声' not in f), f'{f} 声音轨 {len(a)} 条')
W, H = 240, 135; p = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{O}/整片_无声.mp4', '-vf', f'scale={W}:{H}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout; X = np.frombuffer(p, np.uint8).reshape(-1, H, W, 3); Y = X.astype(np.float32).mean((1, 2, 3)); d = np.abs(np.diff(X.astype(np.float32), axis=0)).mean((1, 2, 3))
off = ev_frame('s8.关'); black = [i for i in range(len(Y)) if Y[i] < 6 and i < off]; say(not black, f'关机以前没有黑帧 {black[:12]}'); say(Y[-6:].max() < 3, f'结尾全黑，最后几帧亮度 {Y[-6:].max():.1f}')
fl = [i for i in range(1, len(Y) - 1) if (Y[i] - Y[i - 1]) * (Y[i] - Y[i + 1]) > 0 and min(abs(Y[i] - Y[i - 1]), abs(Y[i] - Y[i + 1])) > 14]; say(not fl, f'单帧闪烁 {fl[:12]}')
s6, s7 = ev_frame('s6.急停'), ev_frame('s7.出屏'); fz = [i for i in range(1, off) if d[i - 1] < .02 and not s6 <= i <= s7]; say(len(fz) < 12, f'卡住不动的帧（静场以外）{len(fz)} 个 {fz[:12]}')
w = wave.open(R + '/垫底声.wav'); S = np.frombuffer(w.readframes(-1), '<i2').reshape(-1, 2).astype(np.float32).mean(1) / 32768; sr = w.getframerate(); r = []
for nm, br, bt, what, sfx, g, pan in TL['点']:
    f = ev_frame(nm); 
    if f < 3 or f > len(d) - 4: continue
    k = max(range(f - 3, f + 3), key=lambda i: d[i]); r.append((nm, f, k + 1 - f, d[k] / (np.median(d[max(0, f - 14):f + 14]) + .05)))
say(True, '大动作附近画面变化最大的一帧，离拍点几帧：' + '，'.join(f'{a}@{b}:{c:+d}' for a, b, c, e in r))
a, b = int((s6 / FPS + .2) * sr), int(s7 / FPS * sr) - 200; say(np.abs(S[a:b]).max() < 1e-4, '第 20 小节全静'); say(np.sqrt((S[int(s7 / FPS * sr):][:sr] ** 2).mean()) > .1, '第 21 小节第一拍炸开')
sheets()
for nm in ('s2.穿屏', 's3.穿窗', 's4.穿窗', 's5.玻璃', 's6.急停', 's7.出屏', 's8.自亮'): f = ev_frame(nm); sheet(range(f - 6, f + 14), 5, '连续_' + nm.replace('.', '_'), 384)
open(C + '/结果.txt', 'w').write('\n'.join(L) + f"\n\n共 {len(bad)} 处不对\n"); print('不对', len(bad))
