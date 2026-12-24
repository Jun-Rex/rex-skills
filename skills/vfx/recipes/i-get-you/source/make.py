"""懂你意思：装工具、渲染、配音、飞字、出成片，一个命令管到底。断了重跑同一条，只补没做完的。
用法：python3 make.py 看字 | 小样 | 量时间 | 正片
东西都放在 ~/懂你意思/，换地方就在前面加 NOD_HOME=别的文件夹。这个文件只用系统自带的 Python。
"""
import sys, os, json, re, subprocess, shutil, fcntl, hashlib, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); HOME = os.path.abspath(os.environ.get('NOD_HOME') or os.path.expanduser('~/懂你意思'))
TOOL = HOME + '/工具'; PY = TOOL + '/venv/bin/python'; WORK = HOME + '/工作'; LOG = HOME + '/日志'; FONTS = TOOL + '/字体'
UV = '0.12.24'; LIBS = ['bpy==5.3.1', 'numpy==2.5.5', 'scipy==1.18.1', 'scikit-image==0.26.0', 'pillow==13.0.0', 'opencv-python-headless==5.1.0.95', 'numba==0.68.1', 'OpenEXR==3.5.5']
SMILEY = ('https://github.com/atelier-anchor/smiley-sans/releases/download/v2.0.1/smiley-sans-v2.0.1.zip', 'SmileySans-Oblique.ttf', 'b447d7e781f08bc95c4c9f23ba71ed2b8ebb639aa7184485c71c4ca5afcd25c4')
MASHAN = ('https://raw.githubusercontent.com/google/fonts/406197b91ff39a93061c2c2eeaee67ddf2ae1f0d/ofl/mashanzheng/MaShanZheng-Regular.ttf', 'MaShanZheng-Regular.ttf', '6d2546bb189c732a8ca29af9e22457b152387d158aa459e4ac2ce1e51788b7fb')
SHOTS = {'S01': 70, 'S02': 56, 'S03': 56, 'S04': 46, 'S05': 56, 'S06': 32, 'S07': 34, 'S08': 54, 'S09': 42, 'S10': 60, 'S11': 157, 'S13': 116}      # 每个镜头要渲几张。S11 有 47 张一模一样，直接复制
FRAMES = 826      # 最后 8 帧是黑的，不用渲
def say(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def stop(s): say(s); sys.exit(1)
def tail(p, n=25):
    if os.path.exists(p): print(f'---- {p} 最后几行 ----\n' + '\n'.join(open(p, encoding='utf-8', errors='replace').read().splitlines()[-n:]), flush=True)
def run(*a, why):
    if subprocess.run([PY, *map(str, a)], cwd=HERE).returncode: stop(why + '，原因在上面')

def tools():
    for t in ('ffmpeg', 'ffprobe', 'curl'):
        if not shutil.which(t): stop(f'缺 {t}，照 RECIPE.md 第 1 步先装好')
    done = TOOL + '/装好.txt'; want = ' '.join([UV] + LIBS)
    if not os.path.exists(done) or open(done, encoding='utf-8').read() != want:
        say('第一次跑，先装工具。要下几百兆，几分钟没动静是正常的')
        env = dict(os.environ, UV_UNMANAGED_INSTALL=TOOL, UV_PYTHON_INSTALL_DIR=TOOL + '/python', UV_CACHE_DIR=TOOL + '/缓存')
        if subprocess.run(f'set -o pipefail; curl -LsSf https://astral.sh/uv/{UV}/install.sh | sh', shell=True, executable='/bin/bash', env=env).returncode: stop('uv 没装上，看上面的原因，多半是网不通')
        for c in ([TOOL + '/uv', 'venv', '--clear', '--managed-python', '--python', '3.13', TOOL + '/venv'], [TOOL + '/uv', 'pip', 'install', '--python', PY, *LIBS]):
            if subprocess.run(c, env=env).returncode: stop('工具没装上，原因在上面。网断了就再跑一遍')
        if subprocess.run([PY, '-c', 'import bpy, numpy, scipy, skimage, PIL, cv2, numba, OpenEXR']).returncode: stop('Blender 装上了但打不开，原因在上面。写着缺 libXXX.so 的，用系统的安装命令补上那个包')
        open(done, 'w', encoding='utf-8').write(want); shutil.rmtree(TOOL + '/缓存', ignore_errors=True); say('工具装好了')
    for url, name, sha in (SMILEY, MASHAN):
        f = f'{FONTS}/{name}'; ok = lambda p: os.path.exists(p) and hashlib.sha256(open(p, 'rb').read()).hexdigest() == sha
        if ok(f): continue
        say('下载字体', name); t = f + '.tmp'
        if subprocess.run(['curl', '-fsSL', '--retry', '3', '-o', t, url]).returncode: stop('字体没下好，再跑一遍')
        if url.endswith('.zip'):
            with zipfile.ZipFile(t) as z: b = z.read(name)
            open(t, 'wb').write(b)
        if not ok(t): stop(f'{name} 和作者用的不是同一份，先别用')
        os.replace(t, f)

def settings():
    p = HOME + '/设置.json'
    if not os.path.exists(p): stop(f'还没有 {p}，照 RECIPE.md 第 2 步先写好')
    try: s = json.load(open(p, encoding='utf-8'))
    except ValueError as e: stop(f'设置.json 写错了：{e}')
    text = (s.get('这句话') or '').strip(); ah = os.path.expanduser((s.get('啊的录音') or '').strip())
    if not text: stop('设置.json 里「这句话」是空的')
    if ah and not os.path.exists(ah): stop(f'找不到录音 {ah}')
    return text, ah

def sound(ah):
    """每次都先看设置、录音和声音的代码变没变，没变就不重做。"""
    key = hashlib.md5((ah + (str(os.path.getmtime(ah)) if ah else '')).encode() + open(HERE + '/sound.py', 'rb').read() + open(HERE + '/timeline.py', 'rb').read()).hexdigest()
    d = WORK + '/声音'; mark = d + '/做好.txt'
    if not (os.path.exists(mark) and open(mark).read() == key):
        say('做声音'); run('sound.py', d, *(['--啊', ah] if ah else []), why='声音没做成'); open(mark, 'w').write(key)
    os.makedirs(os.environ['NOD_OUT'], exist_ok=True)
    for n in ('声音_带字.wav', '声音_不带字.wav'): shutil.copy(f'{d}/{n}', os.environ['NOD_OUT'])

def pair(lock, *args):
    """同一件活两个进程分着做，各占一半处理器。"""
    ps = [subprocess.Popen([PY, *map(str, args), '--分', f'{i}/2', '--线程', str(max(1, min(8, (os.cpu_count() or 4) * 3 // 4)))], cwd=HERE, stdout=open(f'{LOG}/渲染{i + 1}.log', 'w'), stderr=subprocess.STDOUT, pass_fds=(lock.fileno(),)) for i in (0, 1)]      # 锁也交给它们，窗口关了它们没停，就开不了第二份
    try: [p.wait() for p in ps]
    except KeyboardInterrupt: [p.terminate() for p in ps]; raise
def logs(): return ''.join(open(f'{LOG}/渲染{i}.log', encoding='utf-8', errors='replace').read() for i in (1, 2))

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ''
    if mode not in ('看字', '小样', '量时间', '正片'): sys.exit(__doc__)
    for d in (FONTS, WORK, LOG): os.makedirs(d, exist_ok=True)
    lock = open(HOME + '/.锁', 'w')
    try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: stop('已经有一个在跑，别再开')
    text, ah = settings(); tools()
    os.environ.update(NOD_WORK=WORK, NOD_FONTS=FONTS, NOD_TEXT=text, NOD_OUT=HOME + ('/成品' if mode == '正片' else '/小样'), NUMBA_CACHE_DIR=WORK + '/cache/numba', PYTHONDONTWRITEBYTECODE='1', PYTHONWARNINGS='ignore')
    run('words.py', '查', why='这句话用不了')
    if mode == '看字':
        os.makedirs(HOME + '/小样', exist_ok=True); p = HOME + '/小样/看字.png'; run('words.py', '拼图', p, 611, 650, 690, 708, why='字没画成'); say('画好了', p); return
    if mode == '量时间':
        say('每个镜头渲四张，渲出来的正片接着用'); shutil.rmtree(WORK + '/frames/量时间', ignore_errors=True); pair(lock, 'render.py', '全部', '--取', 4, '--根', WORK + '/frames/量时间'); s = logs(); total = 0
        for k, n in SHOTS.items():
            t = [float(a) + float(b) for a, b in re.findall(rf'^{k} \d+ 渲([\d.]+)s 后期([\d.]+)s', s, re.M)]; b = [float(x) for x in re.findall(rf'^{k} 搭好 ([\d.]+)s', s, re.M)]
            if len(t) < 3 or not b: tail(LOG + '/渲染1.log'); tail(LOG + '/渲染2.log'); stop(f'{k} 没量成')
            total += sum(t) / len(t) * n / 2 + max(b)
        for f in os.listdir(WORK + '/frames/量时间/正式'):
            os.makedirs(WORK + '/frames/正式', exist_ok=True)
            if f.endswith('.png') and not f.endswith('.tmp.png'): os.replace(f'{WORK}/frames/量时间/正式/{f}', f'{WORK}/frames/正式/{f}')
        say(f'整条画面大约要渲 {total / 3600:.1f} 小时，做声音、飞字、合成和检查另算二十分钟左右'); return
    small = mode == '小样'; d = WORK + '/frames/' + ('小样' if small else '正式'); want = range(0, FRAMES, 4 if small else 1); last = None
    sound(ah)                                                                      # 先做声音，录音有毛病早点知道
    lack = lambda: sum(not os.path.exists(f'{d}/{f:04d}.png') for f in want)
    while lack():                                                                  # 半路崩了自己接着来，一轮下来一张没多才停
        if lack() == last: tail(LOG + '/渲染1.log'); tail(LOG + '/渲染2.log'); stop(f'还缺 {last} 张，渲不动了，原因看上面')
        last = lack(); say(f'开始渲，还差 {last} 张，一共 {len(want)} 张'); pair(lock, 'render.py', '全部', *(['--档', '小样', '--每', 4] if small else []))
    if small: say('拼小样'); run('compose.py', '小样', why='小样没拼成'); say('全部做完', HOME + '/小样'); return
    say('画飞过的字'); ps = [subprocess.Popen([PY, 'compose.py', '字', f'{i}/2'], cwd=HERE) for i in (0, 1)]
    if any([p.wait() for p in ps]): stop('字没画成，原因在上面')
    say('合成'); run('compose.py', why='合成或检查没过'); say('全部做完', HOME + '/成品')
if __name__ == '__main__': main()
