"""旁白和远处那一声喊：有你的录音就用录音，没有就先用电脑念的垫着，按 旁白.json 里的秒数摆好。
录音放在 录音/ 里，一句一个文件，名字是 1 到 10 和「喊声」，后缀随便，比如 1.m4a、2.wav、喊声.m4a。
  python narration.py          写出 分轨/旁白.npy、分轨/喊声.npy（48k 单声道，全片长）和 摆放.json（字幕照它出）
  python narration.py 查       只查 旁白.json 写得对不对，说出哪几句还没有录音
环境变量：SCRIPT=旁白.json  VOICE_DIR=录音文件夹  SOUND_OUT=声音文件夹  KOKORO=配音模型文件夹"""
import glob, json, os, subprocess, sys, tempfile
import numpy as np
from scipy.ndimage import binary_opening
from scipy.signal import resample_poly, butter, sosfilt, sosfiltfilt, fftconvolve

HERE = os.path.dirname(os.path.abspath(__file__)); 家 = os.path.expanduser('~/塑料凳大迁徙')
TB = json.load(open(os.path.join(HERE, 'timeline.json'), encoding='utf-8'))
OUT = os.environ.get('SOUND_OUT', 家 + '/声音')
VOICE = os.environ.get('VOICE_DIR', 家 + '/录音')
MODEL = os.environ.get('KOKORO', os.path.join(os.environ.get('S', os.path.expanduser('~/.stool-tools')), 'kokoro-multi-lang-v1_1'))
SR = 48000
N = int(round(TB['frames'] / TB['fps'] * SR))
PICK = dict(voice=58, caller=98, speed=0.88)      # 模型自带的合成音色。58：低、稳、起伏小；98：亮一些，适合喊


def 读稿():
    p = os.environ.get('SCRIPT', os.path.join(HERE, 'script.json')); 坏 = []
    try: d = json.load(open(p, encoding='utf-8'))
    except json.JSONDecodeError as e: sys.exit(f'{p} 第 {e.lineno} 行写错了：{e.msg}')
    前 = 0
    for i, r in enumerate(d['旁白'], 1):
        if not 前 <= r['开始'] < r['最晚说完'] <= TB['call'][0] - .3: 坏.append(f'第 {i} 句的时间不对：要在上一句说完以后，并且在 {TB["call"][0] - .3:.1f} 秒以前说完')
        前 = r['最晚说完']
        if r['字幕'] and not r['念'].strip(): 坏.append(f'第 {i} 句有字幕，没有要念的话')
        for 字 in r['字幕']:
            if len(字) > 22: 坏.append(f'第 {i} 句的字幕「{字}」超过 22 个字，拆成两条')
    if len(d['喊声']['字幕']) > 20: 坏.append('喊声的字幕超过 20 个字')
    if 坏: sys.exit('旁白.json 要改：\n' + '\n'.join(坏))
    return d


def 录音(名):
    p = [q for q in sorted(glob.glob(glob.escape(VOICE) + f'/{名}.*')) if os.path.getsize(q) > 0]
    if len(p) > 1: sys.exit(f'录音文件夹里有两份 {名}，留一份：' + '、'.join(map(os.path.basename, p)))
    return p[0] if p else None


def tts():
    import sherpa_onnx as so
    d = MODEL
    if not os.path.exists(d + '/voices.bin'): sys.exit('还有话没有录音，也没装配音模型。补上录音，或者先跑 bash setup.sh 配音')
    lex = ','.join(p for p in (d + '/lexicon-us-en.txt', d + '/lexicon-zh.txt') if os.path.exists(p))
    k = so.OfflineTtsKokoroModelConfig(model=d + '/model.onnx', voices=d + '/voices.bin', tokens=d + '/tokens.txt',
                                       data_dir=d + '/espeak-ng-data', dict_dir=d + '/dict' if os.path.isdir(d + '/dict') else '',
                                       lexicon=lex)
    fst = ','.join(p for p in (d + '/phone-zh.fst', d + '/date-zh.fst', d + '/number-zh.fst') if os.path.exists(p))
    return so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(kokoro=k, num_threads=2), rule_fsts=fst))


def say(e, text, sid, speed):
    a = e.generate(text, sid=sid, speed=speed)
    x = resample_poly(np.asarray(a.samples, np.float64), SR, a.sample_rate)
    env = np.sqrt(np.convolve(x * x, np.ones(480) / 480, 'same'))      # 去头尾静音
    on = np.where(env > 0.02 * env.max())[0]
    x = x[max(0, on[0] - 480): on[-1] + 1200]
    f = 240; x[:f] *= np.linspace(0, 1, f); x[-960:] *= np.linspace(1, 0, 960)
    return x


def squeeze(x, room, least=.17):
    """先收停顿，不赶字：句中的空白按比例缩短，最短留 least 秒"""
    over = len(x) - int(room * SR)
    if over <= 0: return x
    e = np.sqrt(np.convolve(x * x, np.ones(720) / 720, 'same')) < .025 * np.sqrt((x * x).max())
    d = np.flatnonzero(np.diff(np.r_[0, e.astype(int), 0])); g = [(p, q) for p, q in zip(d[::2], d[1::2]) if q - p > least * SR and p > 0 and q < len(x)]
    can = sum(q - p - int(least * SR) for p, q in g)
    if not can: return x
    k = min(1., over / can * 1.01); out = []; i = 0
    for p, q in g:
        c = int((q - p - int(least * SR)) * k); m = (p + q - c) // 2; f = min(240, m - p)
        w = np.linspace(0, 1, f) if f > 0 else np.ones(0); l = x[i:m].copy(); r = x[m + c - f:m + c] * w
        if f > 0: l[-f:] = l[-f:] * (1 - w) + r
        out.append(l); i = m + c
    return np.concatenate(out + [x[i:]])


def fit(e, text, sid, speed, room):
    """电脑念的：放得下就用慢速；放不下先收停顿，再不够才一点点加快。"""
    while True:
        x = squeeze(say(e, text, sid, speed), room)
        if len(x) / SR <= room or speed > 1.7: return x
        speed *= max(1.03, min(1.25, len(x) / SR / room))


def 过(x, af):
    """拿 ffmpeg 的滤镜处理一段声音"""
    import soundfile as sf
    with tempfile.TemporaryDirectory() as d:
        sf.write(d + '/a.wav', x, SR, subtype='FLOAT')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', d + '/a.wav', '-af', af, '-c:a', 'pcm_f32le', d + '/b.wav'], check=True)
        return sf.read(d + '/b.wav')[0]


def 读录音(p, room):
    """只剪头尾和句中的空、轻降噪、拉匀音量，放不下最多提速 1.15 倍（不变调），不改音色。"""
    import soundfile as sf
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p, '-vn', '-ac', '1', '-ar', str(SR), '-c:a', 'pcm_f32le', d + '/c.wav'], capture_output=True, text=True)
        if r.returncode: sys.exit(f'{os.path.basename(p)} 打不开：{r.stderr[-300:]}')
        x = sf.read(d + '/c.wav')[0].astype(np.float64)
    if len(x) < .1 * SR or np.abs(x).max() < 1e-3: sys.exit(f'{os.path.basename(p)} 里没有声音，重录一下')
    x = 过(x / np.abs(x).max() * .5, 'highpass=f=70:p=2,afftdn=nr=9:tn=1,equalizer=f=280:t=q:w=1:g=-1.5,equalizer=f=3600:t=q:w=.9:g=2')
    x = x / loud(x) * .1
    x = 过(x, 'acompressor=threshold=-22dB:ratio=2.2:attack=8:release=160:knee=6,deesser=i=.25')
    env = np.sqrt(np.convolve(x * x, np.ones(480) / 480, 'same')); on = binary_opening(env > .05 * env.max(), np.ones(int(.06 * SR)))    # 短于 0.06 秒的咔哒不算说话
    on = np.flatnonzero(on)
    if not len(on): sys.exit(f'{os.path.basename(p)} 里没听到说话，重录一下')
    x = x[max(0, on[0] - int(.06 * SR)): on[-1] + int(.14 * SR)].copy()                    # 头尾多带一点，气声和字尾才不会被切秃
    n1, n2 = min(int(.03 * SR), len(x) // 4), min(int(.08 * SR), len(x) // 4)
    x[:n1] *= np.sin(np.linspace(0, np.pi / 2, n1)) ** 2; x[-n2:] *= np.cos(np.linspace(0, np.pi / 2, n2)) ** 2
    x = squeeze(x, room); k = len(x) / SR / room
    if k > 1: x = 过(x, f'rubberband=tempo={min(k * 1.005, 1.15):.4f}:pitchq=quality:formant=preserved:window=short')
    return x


def loud(x):
    b = x[np.abs(x) > 0.02 * np.abs(x).max()]
    return np.sqrt((b * b).mean())


def 分(x, 条):
    """一句话的字幕拆成几条，在句中最长的几个停顿处换。停顿不够就按字数分。返回每条的 (起, 止) 秒"""
    n = len(条); T = len(x) / SR
    if n < 2: return [(0, T)] * n
    e = np.sqrt(np.convolve(x * x, np.ones(960) / 960, 'same')) < .05 * np.sqrt((x * x).max())
    d = np.flatnonzero(np.diff(np.r_[0, e.astype(int), 0])); g = [(p / SR, q / SR) for p, q in zip(d[::2], d[1::2]) if q - p > .10 * SR and p > .15 * SR and q < len(x) - .15 * SR]
    g = sorted(sorted(g, key=lambda v: v[0] - v[1])[:n - 1])
    if len(g) < n - 1:
        c = np.cumsum([len(s.replace(' ', '')) for s in 条]); g = [(T * v / c[-1],) * 2 for v in c[:-1]]
    return list(zip([0] + [q for _, q in g], [p for p, _ in g] + [T]))


def main():
    稿 = 读稿(); 件 = [(str(i), r) for i, r in enumerate(稿['旁白'], 1) if r['念'].strip() or 录音(str(i))]; 喊 = 稿['喊声']
    没录 = [n for n, _ in 件 if not 录音(n)] + (['喊声'] if 喊['念'].strip() and not 录音('喊声') else [])
    if 没录: print('这几句还没有录音，先用电脑念的垫着：' + '、'.join(没录), flush=True)
    if '查' in sys.argv: sys.exit(10 if 没录 else 0)
    os.makedirs(OUT + '/分轨', exist_ok=True); e = tts() if 没录 else None
    vo = np.zeros(N); 摆 = []
    for n, r in 件:
        a, b = r['开始'], r['最晚说完']; p = 录音(n)
        if p: x = 读录音(p, b - a)
        else:
            x = fit(e, r['念'], PICK['voice'], PICK['speed'], b - a - .02)
            x = sosfiltfilt(butter(2, 70, 'hp', fs=SR, output='sos'), x)
            x += 0.35 * sosfilt(butter(1, [120, 260], 'bp', fs=SR, output='sos'), x)      # 胸腔一点点厚度
        t = len(x) / SR
        if t > b - a + .05: sys.exit(f'第 {n} 句太长：要 {t:.1f} 秒，画面只留了 {b - a:.1f} 秒。' + ('重录短一点，或者把字删短' if p else '把字删短'))
        x = x / loud(x) * 0.115; x = np.tanh(x * 1.6) / 1.6
        i = int(a * SR); vo[i:i + len(x)] += x[:N - i]
        摆 += [dict(字=字, 起=a + u, 止=a + v, 谁='解说') for 字, (u, v) in zip(r['字幕'], 分(x, r['字幕']))]
        print(f'第 {n} 句 {a:.2f} 到 {a + t:.2f} 秒，{"你的录音" if p else "电脑念的"}', flush=True)
    # 喊声：百米外。喊得长一点、亮度被空气吃掉、草原上只有很弱的一次回声
    ca = np.zeros(N); a, b = TB['call']; p = 录音('喊声')
    if p or 喊['念'].strip():
        x = 读录音(p, 1.5) if p else fit(e, 喊['念'], PICK['caller'], 0.98, b - a - 0.05); t = len(x) / SR
        if t > 1.6: sys.exit(f'喊声太长：{t:.1f} 秒，要在一秒半以内')
        x = np.tanh(x / loud(x) * 0.5)
        x = sosfilt(butter(2, 260, 'hp', fs=SR, output='sos'), x)
        x = sosfilt(butter(2, 2600, 'lp', fs=SR, output='sos'), x)
        rng = np.random.default_rng(77); ir = np.zeros(int(1.1 * SR)); ir[0] = 1
        for d, g in ((.021, .35), (.047, .22), (.31, .16), (.36, .10), (.58, .05)): ir[int(d * SR)] += g
        ir += rng.standard_normal(len(ir)) * np.exp(-np.arange(len(ir)) / SR / .22) * .011
        y = fftconvolve(x, ir); y = y / loud(y) * 0.075
        i = int(a * SR); m = min(len(y), N - i); ca[i:i + m] = y[:m]
        if 喊['字幕']: 摆.append(dict(字=喊['字幕'], 起=a, 止=a + max(t, 1.2), 谁='喊话'))
        print(f'喊声 {a:.2f} 到 {a + t:.2f} 秒，{"你的录音" if p else "电脑念的"}')
    np.save(OUT + '/分轨/旁白.npy', vo.astype(np.float32)); np.save(OUT + '/分轨/喊声.npy', ca.astype(np.float32))
    json.dump(摆, open(OUT + '/摆放.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__': main()
