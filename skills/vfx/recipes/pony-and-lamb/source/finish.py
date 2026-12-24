"""渲完以后：合声音、剪段、导出、体检。make.py 会调它。用法：python finish.py 小样|正片 图目录 成品目录 [祝福.png]"""
import sys, os, json, subprocess
import numpy as np
import shots
MODE, RAW, OUT = sys.argv[1:4]; CAP = [sys.argv[4], 838] if len(sys.argv) > 4 else []
O = os.path.dirname(os.path.abspath(OUT)) + '/'; EV = O + '场景/'; T = O + '临时/'; os.makedirs(T, exist_ok=True); os.makedirs(OUT, exist_ok=True); PY = sys.executable
def sh(*a): subprocess.run([str(x) for x in a], check=True)
ev = {'蹄': [], '铃': [], '烟花': [], '别的': {}}
for n in ('ev_run', 'ev_line'):
    e = json.load(open(f'{EV}{n}.json'))
    for k in ('蹄', '铃'): ev[k] += e.get(k, [])
    for k, v in e.get('别的', {}).items(): ev['别的'][k] = ev['别的'].get(k, []) + v if isinstance(v, list) else v
ev['烟花'] = json.load(open(EV + 'ev_fire.json')); json.dump(ev, open(T + 'ev.json', 'w'), ensure_ascii=False)
P = RAW + '/片'; sh(PY, 'sound.py', T + 'ev.json', T + 'tail.wav', shots.TAIL)
if MODE == '小样': sh(PY, 'post.py', P, f'0:{shots.TAIL}:4', f'{OUT}/小样.mp4', T + 'tail.wav', 1, *CAP); print('小样做好了', f'{OUT}/小样.mp4'); sys.exit()
sh(PY, 'sound.py', T + 'ev.json', f'{OUT}/小马和小羊_声音.wav', shots.MAIN); main = f'{OUT}/小马和小羊_整片_有声.mp4'
sh(PY, 'post.py', P, f'0:{shots.MAIN}:1', main, f'{OUT}/小马和小羊_声音.wav'); sh('ffmpeg', '-y', '-loglevel', 'error', '-i', main, '-an', '-c:v', 'copy', '-movflags', '+faststart', f'{OUT}/小马和小羊_整片_无声.mp4')
sh(PY, 'post.py', P, f'0:{shots.TAIL}:1', f'{OUT}/小马和小羊_结尾留白3秒_有声.mp4', T + 'tail.wav')
if CAP: sh(PY, 'post.py', P, f'0:{shots.TAIL}:1', f'{OUT}/小马和小羊_带祝福.mp4', T + 'tail.wav', 1, *CAP)
SEG = {'1_跑过四季': (0, 396), '2_交灯': (396, 582), '3_跳进新年': (582, 684), '4_小马睡着': (684, 840)}
for n, (a, b) in SEG.items():
    d = (b - a) / 24; w = f'{T}{n}.wav'; sh('ffmpeg', '-y', '-loglevel', 'error', '-ss', a / 24, '-t', d, '-i', T + 'tail.wav', '-af', f'afade=t=in:d=0.04,afade=t=out:st={d - .15}:d=0.15', '-c:a', 'pcm_s24le', w)
    sh(PY, 'post.py', P, f'{a}:{b}:1', f'{OUT}/片段{n}.mp4', w)
sh(PY, 'post.py', RAW + '/循环', '0:40:1', f'{OUT}/小马跑步_无缝循环.mp4'); sh(PY, 'post.py', RAW + '/循环', '0:40:1', f'{OUT}/小马跑步_循环六遍.mp4', '-', 6)
# ---------- 体检 ----------
import cv2
CK = O + '检查'; os.makedirs(CK, exist_ok=True); bad = []; rep = []
want = {'小马和小羊_整片_有声': 840, '小马和小羊_整片_无声': 840, '小马和小羊_结尾留白3秒_有声': 912, '小马跑步_无缝循环': 40, '小马跑步_循环六遍': 240, **{'片段' + n: b - a for n, (a, b) in SEG.items()}, **({'小马和小羊_带祝福': 912} if CAP else {})}
for n, c in want.items():
    j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-of', 'json', f'{OUT}/{n}.mp4'], capture_output=True, text=True, check=True).stdout)['streams']; v = [s for s in j if s['codec_type'] == 'video'][0]; au = [s for s in j if s['codec_type'] == 'audio']
    ok = (v['width'], v['height'], v['r_frame_rate'], v['codec_name'], v['pix_fmt'], int(v['nb_read_frames'])) == (1920, 1080, '24/1', 'h264', 'yuv420p', c) and bool(au) == ('有声' in n or '祝福' in n or n.startswith('片段'))
    rep.append(f"{'过' if ok else '不过'} {n} {v['nb_read_frames']} 帧"); bad += [] if ok else [n]
cap = cv2.VideoCapture(f'{OUT}/小马和小羊_结尾留白3秒_有声.mp4'); G = []; S = []
for f in range(912):
    ok, im = cap.read(); G.append(cv2.cvtColor(cv2.resize(im, (96, 54), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(float))
    if f % 12 == 0: S.append(cv2.resize(im, (384, 216), interpolation=cv2.INTER_AREA))
G = np.array(G); m = G.mean((1, 2)); d = np.abs(np.diff(G, axis=0)).mean((1, 2)); cuts = {450, 534, 582, 624, 684, 396}
dark = [int(i) for i in np.nonzero(m < 8)[0]]; hop = [int(i + 1) for i in np.nonzero(d > np.maximum(14, 4 * np.median(d)))[0] if i + 1 not in cuts]; fl = [int(i) for i in range(1, 911) if i not in cuts and i + 1 not in cuts and (m[i] - m[i - 1]) * (m[i] - m[i + 1]) > 9]; still = [int(i + 1) for i in np.nonzero(d < 1e-3)[0]]
rep += [f'黑帧 {dark}', f'切点以外的突跳 {hop}', f'一闪一闪的帧 {fl}（652 以后是烟花照亮）', f'一动不动的帧 {still}']; bad += ['黑帧'] if dark else []
from scipy.io import wavfile
for q in (f'{OUT}/小马和小羊_声音.wav', T + 'tail.wav'): x = wavfile.read(q)[1] / 2 ** 31; pk = 20 * np.log10(np.abs(x).max()); rep.append(f'声音峰值 {pk:.2f} dB，{len(x) / 48000:.2f} 秒'); bad += ['声音太响'] if pk > -1 else []
rows = [np.hstack(S[i:i + 8] + [np.zeros_like(S[0])] * (8 - len(S[i:i + 8]))) for i in range(0, len(S), 8)]
for i in range(0, len(rows), 5): cv2.imwrite(f'{CK}/半秒一帧_{i // 5 + 1}.png', np.vstack(rows[i:i + 5]))
open(CK + '/体检.txt', 'w').write('\n'.join(rep)); print('\n'.join(rep)); sys.exit(1 if bad else 0)
