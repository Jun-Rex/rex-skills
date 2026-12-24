"""把成片帧编成 mp4。由 render.sh 调用。有歌出配歌那条，填了字幕再出带字幕那条，都另有带鼓点、无声两条。正片再单独剪两段。"""
import glob, os, subprocess
from PIL import Image
from beat import TOTAL, FPS, STEP, BPM, WORK, q, _r, frames
O = os.path.join(os.environ['MV_OUT'], '成品'); os.makedirs(O, exist_ok=True); F = os.path.join(WORK, '成片帧'); G = os.path.join(WORK, '字幕', '帧')
def seq(d, fs):                                                        # 小样隔几帧才有一张，写成清单喂给 ffmpeg
    miss = [f for f in fs if not os.path.exists(f'{d}/f{f:04d}.png')]
    if miss: raise SystemExit(f'缺帧 {miss[:10]}，把同一条命令再跑一遍')
    p = os.path.join(WORK, os.path.basename(d) + '.txt'); open(p, 'w', encoding='utf-8').write(''.join(f"file '{d}/f{f:04d}.png'\n" for f in fs)); return ['-r', f'{FPS}/{STEP}', '-f', 'concat', '-safe', '0', '-i', p]
TAG = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart']; YUV = 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p'
V = ['-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-profile:v', 'high', *TAG]; A = ['-c:a', 'aac', '-b:a', '320k']; T = ['-t', TOTAL / FPS]
def run(name, *c): p = os.path.join(O, name); subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', *map(str, c), p + '.part.mp4'], check=True); os.replace(p + '.part.mp4', p); return p
beat, song = (os.path.join(WORK, n) for n in ('垫底声.wav', '铺歌声.wav')); has = os.path.exists(song); allf = seq(F, frames('all'))
mute = run('整片_无声.mp4', *allf, '-vf', YUV, *V, '-an'); lay = lambda name, wav: run(name, '-i', mute, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', *A, '-movflags', '+faststart', *T)
lay('整片_带鼓点.mp4', beat)
if has: lay('整片_配歌.mp4', song)
if os.path.exists(os.path.join(WORK, '字幕', '词.json')):
    w = Image.open(f'{F}/f0000.png').width
    run('整片_配歌_带字幕.mp4' if has else '整片_带鼓点_带字幕.mp4', *allf, *seq(G, frames('all')), '-i', song if has else beat, '-filter_complex', f'[0:v]format=gbrp[a];[1:v]format=gbrap,scale={w}:{round(w * 230 / 1920)}[b];[a][b]overlay=0:H-h:format=gbrp,{YUV}[o]', '-map', '[o]', '-map', '2:a', *V, *A, *T)
if STEP == 1:
    fr = lambda b: _r(b * 60 / BPM * FPS)
    for name, b0, b1 in (('钻进老电脑', q(2), q(6)), ('走出屏幕', q(19), q(23))):
        a, b = fr(b0), fr(b1); run(f'单段_{name}.mp4', *seq(F, range(a, b)), '-ss', a / FPS, '-t', (b - a) / FPS, '-i', song if has else beat, '-map', '0:v', '-map', '1:a', '-vf', YUV, *V, *A); seq(F, frames('all'))
for f in sorted(glob.glob(O + '/*.mp4')): print(os.path.basename(f), round(os.path.getsize(f) / 1e6, 1), 'MB')
