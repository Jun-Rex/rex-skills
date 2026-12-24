"""合成导出: python post.py 帧目录 声音.wav 输出目录 [--小样] —— 调色、叠字、编码、拆段、检查。小样只用渲好的那些帧，拼成一秒两格的视频。"""
import sys, os, subprocess, glob, json
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from timing import S, K, NF, FPS
from config import TITLE, WORDS, FONT
src, wav, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True); W, H = 1920, 1080
TXT = dict(size=122, y=.165, col=(255, 244, 224), x=.5)


def text_layer():
    """结尾那句话。逐字按墨迹摆: 逗号句号贴着前一个字的右下角，跟简体的习惯一样"""
    s = 2; e = TXT['size'] * s; f = ImageFont.truetype(FONT, e); gap = e * .13; items = []; x = 0.
    lost = bytes(f.getmask('\U0010FFFF')); bad = [c for c in WORDS if c != ' ' and bytes(f.getmask(c)) == lost]; assert not bad, f'字体里没有这几个字，换一个写法: {bad}'
    for c in WORDS:
        if c == ' ': x += e * .35; continue
        g = Image.new('L', (e * 2, e * 2), 0); ImageDraw.Draw(g).text((e // 2, e // 2), c, font=f, fill=255); a = np.asarray(g); xs = np.flatnonzero(a.max(0) > 40); ys = np.flatnonzero(a.max(1) > 40); ink = g.crop((xs[0], ys[0], xs[-1] + 1, ys[-1] + 1))
        if c in '，。、': items.append((ink, x - gap + e * .10, e * (.80 if c == '，' else .76))); x += e * .37
        else: items.append((ink, x, ys[0] - e // 2)); x += ink.width + gap
    tw = max(p + k.width for k, p, _ in items)
    if tw > W * s * .86: TXT['size'] = int(TXT['size'] * W * s * .86 / tw); return text_layer()      # 字太多就整行缩小
    im = Image.new('L', (W * s, H * s), 0); x0 = W * s * TXT['x'] - tw / 2; y0 = H * s * TXT['y'] - e * .5
    for k, p, q in items: im.paste(k, (int(x0 + p), int(y0 + q)))
    a = np.asarray(im.resize((W, H), Image.LANCZOS)).astype('f') / 255
    g = cv2.GaussianBlur(a, (0, 0), 16) * .55 + cv2.GaussianBlur(a, (0, 0), 5) * .35; return a, np.clip(g, 0, 1)


A, GL = text_layer(); yy, xx = np.mgrid[0:H, 0:W]; VG = 1 - .16 * np.clip((((xx / W - .5) / .62)**2 + ((yy / H - .5) / .62)**2) - .35, 0, 1)[..., None].astype('f')
rng = np.random.default_rng(3); GR = [rng.normal(0, 1, (H, W, 1)).astype('f') for _ in range(6)]


def load(i):
    im = cv2.imread('%s/%04d.png' % (src, i)); assert im is not None, i
    if im.shape[1] != W: im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
    x = im.astype('f') / 255
    if CURVE: x = np.clip(x, 0, 1); x = x + CURVE * x * (1 - x) * (2 * x - 1) * 2
    m = x.mean(2, keepdims=True); x = m + (x - m) * SAT
    return x * VG + GR[i % 6] * .0045
CURVE = .24; SAT = 1.12


def with_text(x, t):
    k = np.clip((t - K['出字']) / .75, 0, 1); k = k * k * (3 - 2 * k)
    if k <= 0: return x
    c = np.array(TXT['col'][::-1], 'f') / 255; gl = np.array((120, 190, 255), 'f') / 255
    sh = np.clip(cv2.GaussianBlur(A, (0, 0), 9) * .35, 0, 1)[..., None] * k; x = x * (1 - sh * .55)
    x = x + GL[..., None] * k * .22 * gl; a = A[..., None] * k; return x * (1 - a) + c * a


def enc(path, audio):
    c = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-'] + (['-i', wav] if audio else []) + ['-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd,format=yuv420p',
        '-c:v', 'libx264', '-crf', '15', '-preset', 'slow', '-profile:v', 'high', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-g', '48', '-movflags', '+faststart'] + (['-c:a', 'aac', '-b:a', '256k', '-t', '%.4f' % (NF / FPS)] if audio else []) + [path]
    return subprocess.Popen(c, stdin=subprocess.PIPE)


def sheet(I, path):
    """[(帧号, 图)] 拼成一张，八格一行，左上角写秒数"""
    G = []
    for n, im in I:
        im = cv2.resize(im, (384, 216), interpolation=cv2.INTER_AREA)
        for c, w in (((0, 0, 0), 3), ((255, 255, 255), 1)): cv2.putText(im, '%.1f' % (n / FPS), (6, 20), 0, .6, c, w)
        G.append(im)
    while len(G) % 8: G.append(np.zeros_like(G[0]))
    cv2.imencode('.jpg', np.vstack([np.hstack(G[i:i + 8]) for i in range(0, len(G), 8)]))[1].tofile(path)


u8 = lambda z: (np.clip(z, 0, 1) * 255 + .5).astype('u1')
if '--小样' in sys.argv:
    step = 12; I = [(i, u8(with_text(load(i), i / FPS))) for i in range(0, NF, step)]; sheet(I, out + '/总览_每半秒.jpg')
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '960x540', '-r', '%g' % (FPS / step), '-i', '-', '-i', wav, '-r', str(FPS), '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-crf', '20', '-c:a', 'aac', '-t', '%.4f' % (NF / FPS), '-movflags', '+faststart', out + '/小样_' + TITLE + '.mp4'], stdin=subprocess.PIPE)
    for _, im in I: p.stdin.write(cv2.resize(im, (960, 540), interpolation=cv2.INTER_AREA).tobytes())
    p.stdin.close(); assert p.wait() == 0; sys.exit()
names = dict(字=out + f'/{TITLE}_带字带声音.mp4', 净=out + f'/{TITLE}_不带字带声音.mp4', 默=out + f'/{TITLE}_无声.mp4')
P = {k: enc(v, k != '默') for k, v in names.items()}; lum = []; small = []; I = []
for i in range(NF):
    x = load(i); t = i / FPS; n = u8(x); y = u8(with_text(x, t)) if t > K['出字'] else n
    P['净'].stdin.write(n.tobytes()); P['字'].stdin.write(y.tobytes()); P['默'].stdin.write(y.tobytes())
    q = cv2.resize(n, (96, 54), interpolation=cv2.INTER_AREA).astype('f'); small.append(q); lum.append(float(q.mean()))
    if i % 12 == 0: I.append((i, cv2.resize(y, (384, 216), interpolation=cv2.INTER_AREA)))
for p in P.values(): p.stdin.close(); assert p.wait() == 0
seg = [('1_回头看见所有人', S['回头'], S['穿过']), ('2_穿过人群', S['穿过'], S['拥抱']), ('3_拥抱升起来', S['拥抱'], S['收']), ('4_推开门', S['收'], S['完'])]
for nm, a, b in seg:
    fa, fb = int(np.ceil(a * FPS - 1e-6)), int(np.ceil(b * FPS - 1e-6)); d = (fb - fa) / FPS
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', names['净'], '-vf', 'trim=start_frame=%d:end_frame=%d,setpts=PTS-STARTPTS' % (fa, fb), '-af', 'atrim=%.5f:%.5f,asetpts=PTS-STARTPTS,afade=t=in:d=0.03,afade=t=out:st=%.4f:d=0.06' % (fa / FPS, fb / FPS, d - .06), '-c:v', 'libx264', '-crf', '15', '-preset', 'slow', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '%s/拆段%s.mp4' % (out, nm)], check=True)
subprocess.run(['cp', wav, out + f'/{TITLE}_声音.wav'], check=True)
# ---- 自动检查
lum = np.array(lum); q = np.stack(small); d1 = np.abs(np.diff(q, axis=0)).mean((1, 2, 3)); R = {'帧数': NF, '最暗帧': [int(lum.argmin()), round(float(lum.min()), 1)], '太暗的帧(<22)': np.where(lum < 22)[0].tolist()}
flick = [i for i in range(1, NF - 1) if min(d1[i - 1], d1[i]) > 6 and np.abs(q[i + 1] - q[i - 1]).mean() < .45 * min(d1[i - 1], d1[i])]; R['单帧闪'] = flick
R['剪辑点(跳变大)'] = [int(i + 1) for i in np.where(d1 > 26)[0]]; R['重复帧'] = [int(i + 1) for i in np.where(d1 < .02)[0]]
pr = subprocess.run(['ffmpeg', '-v', 'info', '-i', names['字'], '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr.splitlines(); R['响度'] = [l.strip() for l in pr if 'I:' in l or 'Peak:' in l][-2:]
for f in sorted(glob.glob(out + '/*.mp4')):
    j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-show_entries', 'stream=codec_name,width,height,r_frame_rate,nb_read_packets,duration', '-of', 'json', f], capture_output=True, text=True).stdout)['streams']; R[os.path.basename(f)] = ['%s %s' % (s['codec_name'], s.get('width', '') and '%dx%d %s帧 %s秒' % (s['width'], s['height'], s['nb_read_packets'], s['duration'][:6]) or s['duration'][:6] + '秒') for s in j] + ['%.1fMB' % (os.path.getsize(f) / 1e6)]
sheet(I, out + '/总览_每半秒.jpg')
json.dump(R, open(out + '/检查结果.json', 'w'), ensure_ascii=False, indent=1); print(json.dumps(R, ensure_ascii=False, indent=1))
