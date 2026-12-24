"""出成品：把合好的 PNG 编成 mp4，切四段，配上声音，再自检一遍。

    python deliver.py          编码 + 自检
    python deliver.py --qc     只自检已经编好的
    python deliver.py --small  把每四帧合一帧的小样编成 mp4

成品在 成品/，结果.json、结果.txt、每半秒一格.jpg 在 检查/。返回 0 全过，1 有不合格的，2 帧或声音没齐，编不了。
"""
import os, sys, json, subprocess, time, shutil, traceback
import numpy as np, cv2, soundfile as sf
import timeline as TL
from comp import CLEAN, TEXT, OUT, W, H, HERE
from place import HOME, ROOT

WAV = os.environ.get('ROCKET_WAV', ROOT + '/声音/audio.wav')
LOOP_END = TL.HOVER + TL.LOOP; CHK = HOME + '/检查'; os.makedirs(CHK, exist_ok=True)
JOBS = [   # 文件名, 帧目录, 起, 止
    ('电脑拼成火箭_带字', TEXT, 0, TL.END), ('电脑拼成火箭_不带字', CLEAN, 0, TL.END), ('1_炸开', CLEAN, 0, TL.HOVER),
    ('2_悬着循环', CLEAN, TL.HOVER, LOOP_END), ('3_拼火箭', CLEAN, TL.ASSEMBLE, TL.IGNITE), ('4_点火', CLEAN, TL.IGNITE, TL.END)]
AAC = ['-c:a', 'aac', '-b:a', '320k', '-aac_pns', '0', '-aac_is', '0', '-ar', '48000']
SW, SH = 480, 270


def run(*a): return subprocess.run(a, check=True, capture_output=True).stdout


def bad_inputs():
    """缺帧、坏帧、没声音，都在编码前说清楚。"""
    r = []
    for d in (CLEAN, TEXT):
        miss = [f for f in range(TL.END) if not os.path.exists('%s/%04d.png' % (d, f))]; broke = []
        for f in range(TL.END):
            if f in set(miss): continue
            with open('%s/%04d.png' % (d, f), 'rb') as h:
                a = h.read(24); h.seek(-12, 2); b = h.read()
            if b[4:8] != b'IEND' or (int.from_bytes(a[16:20], 'big'), int.from_bytes(a[20:24], 'big')) != (W, H): broke.append(f)
        if miss: r.append('%s 缺 %d 帧：%s' % (d, len(miss), miss[:30]))
        if broke: r.append('%s 坏 %d 帧：%s' % (d, len(broke), broke[:30]))
    if not os.path.exists(WAV): r.append('没有声音文件 ' + WAV)
    return r


def audio_cut(a, b, path):
    x, sr = sf.read(WAV, always_2d=True); assert sr == 48000, '声音不是 48k'
    n = lambda f: int(round(f * sr / TL.FPS)); need = n(TL.END)
    if len(x) < need: x = np.vstack([x, np.zeros((need - len(x), x.shape[1]))])
    y = x[n(a):n(b)].copy(); k = int(.005 * sr); u = np.linspace(0, 1, k)[:, None]
    if (a, b) != (TL.HOVER, LOOP_END):       # 循环段一个采样都不动
        if a: y[:k] *= u
        y[-k:] *= u[::-1]
    sf.write(path, y, sr, subtype='PCM_24')


def encode():
    os.makedirs(OUT, exist_ok=True)
    for name, d, a, b in JOBS:
        t = time.time(); w = '%s/_%s.wav' % (OUT, name); o = '%s/%s.mp4' % (OUT, name); tmp = '%s/_%s.mp4' % (OUT, name); audio_cut(a, b, w)
        run('ffmpeg', '-v', 'error', '-y', '-framerate', str(TL.FPS), '-start_number', str(a), '-i', d + '/%04d.png', '-i', w, '-frames:v', str(b - a),
            '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p',
            '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'slow', '-crf', '13', '-pix_fmt', 'yuv420p', '-r', str(TL.FPS),
            '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv', *AAC, '-t', '%.6f' % ((b - a) / TL.FPS), '-movflags', '+faststart', tmp)
        os.replace(tmp, o); os.remove(w); print('%s.mp4  %.0f 兆  %.0f 秒' % (name, os.path.getsize(o) / 1e6, time.time() - t), flush=True)
    shutil.copyfile(WAV, OUT + '/电脑拼成火箭_音效.wav')


def probe(p):
    j = json.loads(run('ffprobe', '-v', 'error', '-count_packets', '-show_streams', '-show_format', '-of', 'json', p)); v = [s for s in j['streams'] if s['codec_type'] == 'video'][0]
    a = ([s for s in j['streams'] if s['codec_type'] == 'audio'] or [{}])[0]
    return dict(帧数=int(v['nb_read_packets']), 时长=round(float(j['format']['duration']), 3), 尺寸='%dx%d' % (v['width'], v['height']), 编码='%s %s %s' % (v['codec_name'], v.get('profile'), v['pix_fmt']),
                帧率=v['r_frame_rate'], 色彩=v.get('color_space'), 声音='%s %s' % (a.get('codec_name'), a.get('sample_rate')), 兆=round(int(j['format']['size']) / 1e6, 1))


def small(p):
    r = run('ffmpeg', '-v', 'error', '-i', p, '-vf', 'scale=%d:%d:flags=area' % (SW, SH), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'); return np.frombuffer(r, np.uint8).reshape(-1, SH, SW, 3)


def true_peak(x):
    from scipy.signal import resample_poly
    return float(20 * np.log10(max(np.abs(resample_poly(x, 4, 1, axis=0)).max(), np.abs(x).max(), 1e-9)))


def decoded_peak(p): return true_peak(np.frombuffer(run('ffmpeg', '-v', 'error', '-i', p, '-vn', '-ac', '2', '-ar', '48000', '-f', 'f32le', '-'), '<f4').reshape(-1, 2).astype(float))


def qc():
    R = []; info = {}

    def item(name, fn):
        """每一项单独跑，自己报错也算不合格，不会漏掉。"""
        try: ok, msg = fn()
        except Exception as e: ok, msg = False, '检查自己出错：%s' % (e if str(e) else traceback.format_exc(limit=1))
        R.append(dict(项=name, 合格=bool(ok), 说明=msg)); print('%s  %s  %s' % ('合格  ' if ok else '不合格', name, msg), flush=True)

    def spec(name, n):
        def f():
            p = probe('%s/%s.mp4' % (OUT, name)); info[name] = p; pk = decoded_peak('%s/%s.mp4' % (OUT, name)); p['真峰值'] = round(pk, 2)
            ok = p['帧数'] == n and abs(p['时长'] - n / TL.FPS) < .03 and p['尺寸'] == '%dx%d' % (W, H) and p['编码'] == 'h264 High yuv420p' and p['帧率'] == '24/1' and p['色彩'] == 'bt709' and p['声音'] == 'aac 48000' and pk <= -1
            return ok, '%s，应有 %d 帧、真峰值不超过 -1' % ('，'.join('%s %s' % t for t in p.items()), n)
        return f
    for name, _, a, b in JOBS: item('规格 ' + name, spec(name, b - a))
    S = {}

    def load(k):
        if k not in S: S[k] = small('%s/%s.mp4' % (OUT, k))
        return S[k]
    for k in ('电脑拼成火箭_不带字', '电脑拼成火箭_带字'):
        def black():
            m = load(k).mean((1, 2, 3)); b = np.flatnonzero(m < 8); info[k + '_亮度'] = [round(float(v), 1) for v in m]
            return not len(b), '最暗 %.1f（第 %d 帧）%s' % (m.min(), m.argmin(), '，黑帧 %s' % b.tolist() if len(b) else '')
        item('黑帧 ' + k, black)

        def flick():
            m = load(k).astype(np.float32).mean((1, 2, 3)); s = np.zeros(len(m)); s[1:-1] = np.where((m[1:-1] - m[:-2]) * (m[1:-1] - m[2:]) > 0, np.minimum(abs(m[1:-1] - m[:-2]), abs(m[1:-1] - m[2:])), 0)
            lim = np.where(np.arange(len(m)) < TL.IGNITE - 1, 1.5, 7.0); skip = (np.arange(len(m)) >= TL.IGNITE - 1) & (np.arange(len(m)) < TL.IGNITE + 6); b = np.flatnonzero((s > lim) & ~skip)
            d = abs(np.diff(m)); i = int(d.argmax())
            return not len(b), '单帧突亮突暗最大 %.2f（第 %d 帧），相邻帧最大变化 %.1f（第 %d 帧）%s' % (s.max(), s.argmax(), d[i], i + 1, '，闪的帧 %s' % b.tolist() if len(b) else '')
        item('闪烁 ' + k, flick)

    def dup():
        v = load('电脑拼成火箭_不带字').astype(np.int16); d = np.array([abs(v[i] - v[i - 1]).mean() for i in range(1, len(v))]); info['相邻帧差'] = [round(float(x), 3) for x in d]
        mov = [i for i in range(1, len(v)) if TL.EXPLODE + 1 < i < TL.CLICK - 8 or i > TL.IGNITE + 1]; b = [i for i in mov if d[i - 1] < .12]
        jump = [i for i in range(TL.HOVER + 1, LOOP_END + 1) if d[i - 1] > 3 * np.median(d[TL.HOVER:LOOP_END])]
        return not b and not jump, '该动的地方相邻帧差最小 %.2f%s%s' % (min(d[i - 1] for i in mov), '，疑似重复 %s' % b if b else '，没有重复帧', '，悬停里疑似跳帧 %s' % jump if jump else '')
    item('重复帧和跳帧', dup)
    item('源帧齐全', lambda: (lambda r: (not r, '；'.join(r) or '两套各 %d 帧都在、都完整' % TL.END))(bad_inputs()))

    def loop():
        g = lambda f: cv2.imread('%s/%04d.png' % (CLEAN, f)).astype(np.int16); h0, h1, e0, e = g(TL.HOVER), g(TL.HOVER + 1), g(LOOP_END - 1), g(LOOP_END)
        a, n1, n0 = abs(e - h0).mean(), abs(h1 - h0).mean(), abs(h0 - e0).mean(); r = n0 / max(n1, 1e-6)
        return a < .6 * n1 and .6 < r < 1.6, '尾帧和首帧差 %.2f，正常相邻帧差 %.2f，接缝那一步 %.2f（是正常一步的 %.2f 倍）' % (a, n1, n0, r)
    item('循环首尾', loop)

    def wav():
        x, sr = sf.read(OUT + '/电脑拼成火箭_音效.wav', always_2d=True); p = true_peak(x)
        return p <= -1 and sr == 48000 and abs(len(x) / sr - TL.END / TL.FPS) < .05, '真峰值 %.2f dB，%d Hz，%.3f 秒' % (p, sr, len(x) / sr)
    item('音效 wav', wav)

    def smoke():
        s = {f: json.load(open('%s/%04d.json' % (CLEAN, f))) for f in range(TL.FULL_SMOKE, TL.END)}; l = s[TL.END - 1]; w = min(s, key=lambda f: s[f]['烟最少'])
        return l['烟最少'] > .98 and s[w]['烟最少'] > .95, '最后一帧烟最薄处盖住 %.1f%%，平均 %.1f%%；第 %d 帧起最薄的是第 %d 帧 %.1f%%' % (l['烟最少'] * 100, l['烟平均'] * 100, TL.FULL_SMOKE, w, s[w]['烟最少'] * 100)
    item('烟盖满', smoke)

    def text():
        from comp import T1, OUT1, count
        a, b = load('电脑拼成火箭_带字').astype(np.int16), load('电脑拼成火箭_不带字').astype(np.int16); d = np.array([(abs(x - y).max(-1) > 40).mean() for x, y in zip(a, b)]); on = np.flatnonzero(d > .001); info['零件数'] = count()
        return len(on) and on[0] >= T1 - 1 and on[-1] < OUT1 + 1, '字写的零件数 %d，第 %s 到 %s 帧看得见字，两版别处一样' % (count(), on[0] if len(on) else '无', on[-1] if len(on) else '无')
    item('字', text)

    def parts():
        r = subprocess.run([sys.executable, '-c', 'import check,sys; sys.exit(0 if check.main() else 1)'], cwd=HERE, capture_output=True, text=True); t = [l for l in r.stdout.splitlines() if l.strip()]; info['零件核对'] = t + r.stderr.splitlines()[-5:]
        return r.returncode == 0, '；'.join([l for l in t if not l.startswith('   ')][:8] or r.stderr.splitlines()[-2:])
    item('零件核对', parts)

    def sheet():
        v = load('电脑拼成火箭_带字'); fs = list(range(0, len(v), 12)); fs += [len(v) - 1] * (fs[-1] != len(v) - 1); c = []
        for f in fs:
            i = v[f].copy(); s = '%d  %.1fs' % (f, f / TL.FPS); cv2.putText(i, s, (9, 23), 0, .62, (0, 0, 0), 4, cv2.LINE_AA); cv2.putText(i, s, (9, 23), 0, .62, (255, 255, 255), 1, cv2.LINE_AA); c.append(i)
        c += [np.zeros_like(c[0])] * (-len(c) % 6); g = np.vstack([np.hstack(c[i:i + 6]) for i in range(0, len(c), 6)])
        ok, b = cv2.imencode('.jpg', g[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92]); b.tofile(CHK + '/每半秒一格.jpg'); return ok, '%d 张，%s/每半秒一格.jpg' % (len(fs), CHK)
    item('总览图', sheet)
    bad = [r for r in R if not r['合格']]; head = '全部合格，共 %d 项' % len(R) if not bad else '有 %d 项不合格：%s' % (len(bad), '、'.join(r['项'] for r in bad))
    json.dump(dict(结论=head, 全过=not bad, 项目=R, 明细=info), open(CHK + '/结果.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    open(CHK + '/结果.txt', 'w', encoding='utf-8').write('\n'.join([head, ''] + ['[%s] %s\n    %s' % ('合格' if r['合格'] else '不合格', r['项'], r['说明']) for r in R]) + '\n')
    print(head); return 0 if not bad else 1


def small_cut(step=4):
    """小样：每四帧一张，声音照全长，缩成 960×540。"""
    fs = list(range(0, TL.END, step)); miss = [f for f in fs if not os.path.exists('%s/%04d.png' % (TEXT, f))]
    if miss: print('小样缺 %d 帧：%s' % (len(miss), miss[:20])); return 2
    d = ROOT + '/小样顺号'; shutil.rmtree(d, ignore_errors=True); os.makedirs(d); os.makedirs(OUT, exist_ok=True)
    for i, f in enumerate(fs): os.symlink('%s/%04d.png' % (TEXT, f), '%s/%04d.png' % (d, i))
    o = OUT + '/电脑拼成火箭_小样.mp4'; t = OUT + '/_小样.mp4'
    try: run('ffmpeg', '-v', 'error', '-y', '-framerate', str(TL.FPS // step), '-i', d + '/%04d.png', '-i', WAV, '-vf', 'scale=960:540', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', *AAC, '-t', '%.6f' % (TL.END / TL.FPS), t)
    except subprocess.CalledProcessError as e: print('编码出错：' + (e.stderr or b'').decode(errors='replace')[-2000:]); return 2
    os.replace(t, o); shutil.rmtree(d); c = []
    for f in fs[::4]:
        i = cv2.resize(cv2.imread('%s/%04d.png' % (TEXT, f)), (SW, SH), interpolation=cv2.INTER_AREA); cv2.putText(i, '%d  %.1fs' % (f, f / TL.FPS), (9, 23), 0, .62, (255, 255, 255), 2, cv2.LINE_AA); c.append(i)
    c += [np.zeros_like(c[0])] * (-len(c) % 6); cv2.imencode('.jpg', np.vstack([np.hstack(c[i:i + 6]) for i in range(0, len(c), 6)]))[1].tofile(CHK + '/小样拼图.jpg'); print('小样好了', o); return 0


def main():
    if '--small' in sys.argv: return small_cut()
    if '--qc' not in sys.argv:
        b = bad_inputs()
        if b:
            os.makedirs(OUT, exist_ok=True); s = '没编成，东西没齐：\n' + '\n'.join(b); print(s); open(CHK + '/结果.txt', 'w', encoding='utf-8').write(s + '\n')
            json.dump(dict(结论='东西没齐', 全过=False, 项目=b), open(CHK + '/结果.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1); return 2
        try: encode()
        except subprocess.CalledProcessError as e:
            s = '编码出错：' + (e.stderr or b'').decode(errors='replace')[-2000:]; print(s); open(CHK + '/结果.txt', 'w', encoding='utf-8').write(s + '\n'); return 2
    return qc()


if __name__ == '__main__': sys.exit(main())
