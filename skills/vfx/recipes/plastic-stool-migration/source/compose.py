#!/usr/bin/env python3
"""帧齐了以后：合整片、压字幕、切四段、拷 wav、自动检查、拼总览图。由 render.sh 调，也能单跑。
  compose.py --帧目录 X --声音 Y --出 Z --查 W [--只检查]
有硬伤退出码 5。"""
import os, sys, json, argparse, subprocess, re, hashlib, shutil, glob, time
import numpy as np, cv2
from encode import 视

HERE = os.path.dirname(os.path.abspath(__file__))
表 = json.load(open(os.path.join(HERE, 'timeline.json'), encoding='utf-8'))
FPS, N = 表['fps'], 表['frames']
片 = '塑料凳大迁徙'
q = argparse.ArgumentParser(); q.add_argument('--帧目录', required=True); q.add_argument('--声音', required=True)
q.add_argument('--出', required=True); q.add_argument('--查', required=True); q.add_argument('--只检查', action='store_true')
a = q.parse_args(); os.makedirs(a.出, exist_ok=True); os.makedirs(a.查, exist_ok=True)
出 = lambda n: os.path.join(a.出, n)
查 = lambda n: os.path.join(a.查, n)
硬, 软, 记 = [], [], []


def 跑(*c, 取=False):
    r = subprocess.run([str(x) for x in c], capture_output=True, text=not 取)
    if r.returncode: raise RuntimeError(' '.join(map(str, c))[:300] + '\n' + (r.stderr if not 取 else r.stderr.decode())[-1500:])
    return r


def 真峰(p):
    e = 跑('ffmpeg', '-hide_banner', '-nostats', '-i', p, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-').stderr
    t = e[e.rfind('Summary:'):]
    num = lambda k: float(re.search(k + r':\s*(-?[\d.]+|-inf)', t).group(1))
    return num('Peak'), num('I')


def 编画面(x, y, p):
    t = p + '.tmp.mp4'
    跑('ffmpeg', '-y', '-hide_banner', '-framerate', FPS, '-start_number', x, '-i', os.path.join(a.帧目录, 'f%04d.png'),
      '-frames:v', y - x, '-an', *视, t); os.replace(t, p)


def 配声(画, wav, x, y, p, 边=0.0):
    """画面直接拷，声音按帧准切；AAC 压完真峰值超 -1 就整体压一点再来。"""
    d = (y - x) / FPS; 降 = 0.0; t = p + '.tmp.mp4'
    for _ in range(5):
        af = f'atrim=start={x/FPS:.6f}:end={y/FPS:.6f},asetpts=PTS-STARTPTS,apad=whole_dur={d:.6f},atrim=0:{d:.6f}'
        if 边: af += f',afade=t=in:d={边},afade=t=out:st={d-边:.4f}:d={边}'
        if 降: af += f',volume={降:.2f}dB'
        跑('ffmpeg', '-y', '-hide_banner', '-i', 画, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', af,
          '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', t)
        tp, _i = 真峰(t)
        if tp <= -1.0: break
        降 -= tp + 1.0 + .15
    os.replace(t, p)


def 找音(关键):
    c = [p for p in glob.glob(os.path.join(a.声音, '*.wav')) if 关键 in os.path.basename(p)]
    return max(c, key=os.path.getmtime) if c else None


三条 = {'无旁白': 出(f'{片}_无旁白.mp4'), '带旁白': 出(f'{片}_带旁白.mp4'), '完全无声': 出(f'{片}_完全无声.mp4')}
音 = {'无旁白': 找音('无旁白'), '带旁白': 找音('带旁白')}
段 = {k: 出(f'{片}_片段_{k}.mp4') for k in 表['clips']}
缺 = [f for f in range(N) if not os.path.exists(os.path.join(a.帧目录, f'f{f:04d}.png'))]
if 缺:
    print('缺帧，先补齐再合成：', 缺[:30]); sys.exit(3)

for _t in glob.glob(出('*.tmp.mp4')): os.remove(_t)
if not a.只检查:
    t0 = time.time(); 编画面(0, N, 三条['完全无声']); print(f'整片画面 {time.time()-t0:.0f} 秒', flush=True)
    for k in 音:
        if not 音[k]: 硬.append(f'没找到「{k}」的 wav，这条没出'); continue
        配声(三条['完全无声'], 音[k], 0, N, 三条[k])
        w = 出(f'{片}_声音_{k}.wav'); tp, _ = 真峰(音[k])
        if tp > -1.0: 跑('ffmpeg', '-y', '-i', 音[k], '-af', f'volume={-(tp+1.05):.2f}dB', '-c:a', 'pcm_s24le', w)
        else: shutil.copyfile(音[k], w)
    if 音['带旁白']: print(跑(sys.executable, os.path.join(HERE, 'subtitles.py'), '--帧目录', a.帧目录, '--声音', a.声音, '--出', a.出).stdout.strip(), flush=True)
    for k, (x, y) in 表['clips'].items():
        t = 出(f'.{k}.mp4'); 编画面(x, y, t)
        if 音['无旁白']: 配声(t, 音['无旁白'], x, y, 段[k], .012); os.remove(t)
        else: os.replace(t, 段[k])
    print(f'合成完 {time.time()-t0:.0f} 秒', flush=True)

# ---------- 检查 ----------
def 探(p):
    j = json.loads(跑('ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-show_format', '-of', 'json', p).stdout)
    v = next(s for s in j['streams'] if s['codec_type'] == 'video'); au = [s for s in j['streams'] if s['codec_type'] == 'audio']
    return v, au, float(j['format']['duration']), int(j['format']['size'])


def 查片(名, p, n, 有声):
    if not os.path.exists(p): 硬.append(f'{名} 不存在'); return
    v, au, d, sz = 探(p)
    好 = [int(v['nb_read_frames']) == n, (v['width'], v['height']) == (表['width'], 表['height']), v['r_frame_rate'] == f'{FPS}/1',
         v['pix_fmt'] == 'yuv420p', v.get('color_space') == 'bt709', v['profile'] == 'High', abs(d - n / FPS) < .05, bool(au) == 有声]
    话 = f"{名}：{v['nb_read_frames']} 帧，{v['width']}×{v['height']}，{d:.3f} 秒，{v['codec_name']} {v['profile']} {v['pix_fmt']} {v.get('color_space')}，{sz/1e6:.1f} MB，{sz*8/d/1e6:.1f} Mbps"
    if 有声 and au:
        tp, li = 真峰(p); 话 += f'，真峰值 {tp:.1f} dB，响度 {li:.1f} LUFS'
        if tp > -1.0: 硬.append(f'{名} 真峰值 {tp:.1f} 超过 -1')
        if li < -45: 硬.append(f'{名} 几乎没声音')
    记.append(('好  ' if all(好) else '坏  ') + 话)
    if not all(好): 硬.append(f'{名} 规格不对（帧数、尺寸、帧率、像素、色彩、档次、时长、声轨 = {好}）')


for k, p in 三条.items(): 查片(k, p, N, k != '完全无声')
if 音['带旁白']: 查片('带旁白_带字幕', 出(f'{片}_带旁白_带字幕.mp4'), N, True)
for k, p in 段.items(): 查片(k, p, 表['clips'][k][1] - 表['clips'][k][0], bool(音['无旁白']))
for k in 音:
    w = 出(f'{片}_声音_{k}.wav')
    if os.path.exists(w):
        tp, li = 真峰(w); 记.append(f'wav {k}：真峰值 {tp:.1f} dB，响度 {li:.1f} LUFS')
        if tp > -1.0: 硬.append(f'wav {k} 真峰值 {tp:.1f} 超过 -1')

切 = {s['start'] for s in 表['shots']}; 黑起 = 表['events'].get('black', N)
镜 = lambda f: next(s['id'] for s in 表['shots'] if s['start'] <= f < s['end'])
if os.path.exists(三条['完全无声']):
    e = 跑('ffmpeg', '-hide_banner', '-nostats', '-i', 三条['完全无声'], '-vf', 'blackdetect=d=0.03:pix_th=0.06:pic_th=0.97', '-f', 'null', '-').stderr
    黑 = [(float(x), float(y)) for x, y in re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', e)]
    坏黑 = [(round(x * FPS), round(y * FPS)) for x, y in 黑 if round(x * FPS) < 黑起 - 8]
    记.append(f'黑场（帧）：{[(round(x*FPS), round(y*FPS)) for x, y in 黑]}')
    if 坏黑: 硬.append(f'中间有黑帧 {坏黑}')
    raw = 跑('ffmpeg', '-v', 'error', '-i', 三条['完全无声'], '-vf', 'scale=320:180:flags=area,format=gray', '-f', 'rawvideo', '-', 取=True).stdout
    G = np.frombuffer(raw, np.uint8).reshape(-1, 180, 320).astype(np.float32)
    L = G.mean((1, 2)); D = np.abs(np.diff(G, axis=0)).mean((1, 2)); B = G.reshape(len(G), 9, 20, 16, 20).mean((2, 4))
    # 单帧闪：这帧比前后两帧的平均突然亮或暗一截。剪辑点两边不算
    内 = [f for f in range(1, len(G) - 1) if f not in 切 and f + 1 not in 切 and f < 黑起 - 1]
    变 = {f: L[f] - (L[f-1] + L[f+1]) / 2 for f in 内}
    # 真闪是整个画面一起变：九成以上的小块朝同一边走（造过真闪试，都在 97% 以上）。近处东西扫过镜头只有一片在变，归到下面让人看
    齐变 = {f: float((np.sign(变[f]) * (B[f] - (B[f-1] + B[f+1]) / 2) > .8).mean()) for f in 内}
    疑 = [(f, round(float(变[f]), 1)) for f in 内 if abs(变[f]) > 2.0]
    闪 = [x for x in 疑 if 齐变[x[0]] > .9]; 挡 = [(f, 镜(f), d, f'{齐变[f]:.0%}') for f, d in 疑 if 齐变[f] <= .9]
    if 挡: 软.append('亮度单帧变了，但只是画面的一部分在变，多半是近处东西扫过（帧, 镜, 亮度差, 同向变化的面积）：' + str(挡[:30]))
    跳 = [(f, round(float(L[f] - L[f-1]), 1)) for f in range(1, len(G)) if f not in 切 and f < 黑起 - 1 and abs(L[f] - L[f-1]) > 5]
    块 = [(f, round(float(np.abs(B[f] - (B[f-1] + B[f+1]) / 2).max()), 1)) for f in 内]
    块 = sorted([x for x in 块 if x[1] > 18], key=lambda x: -x[1])[:15]
    if 闪: 硬.append('整帧闪烁（帧, 亮度差/255）：' + str([(f, 镜(f), d) for f, d in 闪[:30]]))
    if 跳: 软.append('不在剪辑点上的亮度突跳：' + str([(f, 镜(f), d) for f, d in 跳[:30]]))
    if 块: 软.append('局部单帧突变最大的几处（快动作会有，去这几帧看一眼）：' + str([(f, 镜(f), d) for f, d in 块]))
    if not 闪 and not 跳: 记.append('好  没有整帧闪烁和突跳')
    静 = [f for f in range(1, len(G)) if D[f-1] < .12 and f < 黑起]
    if 静: 软.append(f'几乎没动的帧 {len(静)} 个：{静[:20]}')
    平 = {s['id']: round(float(L[s['start']:min(s['end'], 黑起)].mean()), 0) for s in 表['shots'] if s['start'] < min(len(L), 黑起)}
    记.append('各镜平均亮度（0–255）：' + '，'.join(f'{k} {v:.0f}' for k, v in 平.items()))
    暗 = [k for k, v in 平.items() if v < 35 or v > 215]
    if 暗: 软.append(f'太暗或太亮的镜头：{暗}')

见 = {}; 重 = []; 尺 = []
for f in range(N):
    b = open(os.path.join(a.帧目录, f'f{f:04d}.png'), 'rb').read()
    h = hashlib.md5(b).hexdigest()
    if int.from_bytes(b[16:20], 'big') != 表['width'] or int.from_bytes(b[20:24], 'big') != 表['height']: 尺.append(f)
    if h in 见 and f < 黑起: 重.append((见[h], f))
    见.setdefault(h, f)
if 重: 硬.append(f'重复帧 {重[:20]}')
if 尺: 硬.append(f'尺寸不对的帧 {尺[:20]}')
if not 重 and not 尺: 记.append(f'好  {N} 帧齐，没有重复帧，尺寸都对')

# ---------- 总览图 ----------
from PIL import Image, ImageDraw, ImageFont
def 字(s):
    for p in glob.glob('/usr/share/fonts/**/NotoSansCJK-Regular.ttc', recursive=True) + glob.glob('/usr/share/fonts/**/*CJK*', recursive=True): return ImageFont.truetype(p, s)
    return ImageFont.load_default()
def 拼(帧, 列, 宽, p):
    高 = 宽 * 9 // 16; 条 = 26; 行 = -(-len(帧) // 列)
    I = Image.new('RGB', (列 * 宽, 行 * (高 + 条)), (18, 18, 18)); dr = ImageDraw.Draw(I); ft = 字(17)
    for i, f in enumerate(帧):
        g = cv2.imread(os.path.join(a.帧目录, f'f{f:04d}.png'))[..., ::-1]
        x, y = i % 列 * 宽, i // 列 * (高 + 条)
        I.paste(Image.fromarray(cv2.resize(g, (宽, 高), interpolation=cv2.INTER_AREA)), (x, y + 条))
        dr.text((x + 6, y + 2), f'{镜(f)}  {f}  {f/FPS:.2f}s', fill=(230, 230, 230), font=ft)
    I.save(p, quality=90)
拼(list(range(0, N, FPS // 2)), 8, 480, 查('每半秒一格.jpg'))
for k, (x, y) in 表['clips'].items(): 拼(list(range(x, y, 3)), 8, 480, 查(f'连续_{k}_每3帧.jpg'))

论 = '通过' if not 硬 else '有硬伤，别直接发'
文 = [f'《{片}》自动检查  {time.strftime("%Y-%m-%d %H:%M", time.localtime())}', f'结论：{论}', '', '硬伤：' + ('无' if not 硬 else '')] + ['  - ' + x for x in 硬] \
     + ['', '要人看一眼：' + ('无' if not 软 else '')] + ['  - ' + x for x in 软] + ['', '明细：'] + ['  ' + x for x in 记] \
     + ['', '机器查不出凳子打滑、穿模、像不像实拍，这些看总览图和连续图。']
open(查('结果.txt'), 'w', encoding='utf-8').write('\n'.join(文) + '\n'); print('\n'.join(文), flush=True)
sys.exit(5 if 硬 else 0)
