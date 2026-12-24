"""小马和小羊：装工具、搭场景、渲染、配音、出成片，一个命令管到底。断了重跑同一条，只补没做完的。
用法：python3 make.py 小样 | 量时间 | 正片
东西都放在 ~/小马和小羊/，换地方就在前面加 PONY_OUT=别的文件夹。这个文件只用系统自带的 Python。
"""
import sys, os, json, re, subprocess, shutil, fcntl, glob, hashlib, time
HERE = os.path.dirname(os.path.abspath(__file__)); HOME = os.path.abspath(os.environ.get('PONY_OUT') or os.path.expanduser('~/小马和小羊'))
TOOL = HOME + '/工具'; PY = TOOL + '/venv/bin/python'; SCENE = HOME + '/场景'; LOG = HOME + '/日志'
UV = '0.12.24'; LIBS = ['bpy==5.3.1', 'numpy==2.5.5', 'scipy==1.18.1', 'scikit-image==0.26.0', 'pillow==13.0.0', 'opencv-python-headless==5.1.0.95']
FONT = ('https://github.com/lxgw/LxgwWenKai/releases/download/v1.530/LXGWWenKai-Medium.ttf', 'f4b8a34d1f838fe411540cb7c97b1c384ac9738a876c4104500bc42508b2312a')
COLORS = ('小马身子', '鬃毛尾巴和蹄子', '小羊的毛')
def say(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def stop(s): say(s); sys.exit(1)
def tail(p, n=25):
    if os.path.exists(p): print(f'---- {p} 最后几行 ----\n' + '\n'.join(open(p, encoding='utf-8', errors='replace').read().splitlines()[-n:]), flush=True)

def tools():
    for t in ('ffmpeg', 'ffprobe', 'curl'):
        if not shutil.which(t): stop(f'缺 {t}，照 RECIPE.md 第 1 步先装好')
    done = TOOL + '/装好.txt'; want = ' '.join([UV] + LIBS)
    if os.path.exists(done) and open(done, encoding='utf-8').read() == want: return
    say('第一次跑，先装工具。要下几百兆，几分钟没动静是正常的'); os.makedirs(TOOL, exist_ok=True)
    env = dict(os.environ, UV_UNMANAGED_INSTALL=TOOL, UV_PYTHON_INSTALL_DIR=TOOL + '/python', UV_CACHE_DIR=TOOL + '/缓存')
    if subprocess.run(f'set -o pipefail; curl -LsSf https://astral.sh/uv/{UV}/install.sh | sh', shell=True, executable='/bin/bash', env=env).returncode: stop('uv 没装上，看上面的原因，多半是网不通')
    for c in ([TOOL + '/uv', 'venv', '--clear', '--managed-python', '--python', '3.13', TOOL + '/venv'], [TOOL + '/uv', 'pip', 'install', '--python', PY, *LIBS]):
        if subprocess.run(c, env=env).returncode: stop('工具没装上，原因在上面。网断了就再跑一遍')
    if subprocess.run([PY, '-c', 'import bpy, numpy, scipy, skimage, PIL, cv2']).returncode: stop('Blender 装上了但打不开，原因在上面。写着缺 libXXX.so 的，用系统的安装命令补上那个包')
    open(done, 'w', encoding='utf-8').write(want); shutil.rmtree(TOOL + '/缓存', ignore_errors=True); say('工具装好了')

def settings():
    p = HOME + '/设置.json'
    if not os.path.exists(p): stop(f'还没有 {p}，照 RECIPE.md 第 2 步先写好')
    try: s = json.load(open(p, encoding='utf-8'))
    except ValueError as e: stop(f'设置.json 写错了：{e}')
    col = {k: (s.get(k) or '').strip() for k in COLORS}
    for k, v in col.items():
        if v and not re.fullmatch(r'#[0-9a-fA-F]{6}', v): stop(f'{k} 要写成 #e8823c 这样，现在是 {v}')
    words = s.get('祝福') or []; words = [words] if isinstance(words, str) else words; words = [w.strip() for w in words if w.strip()]
    if len(words) > 2: stop('祝福最多两行')
    return col, words

def caption(words):
    """有祝福就取字体、画成图。字体里没有的字，现在就说，不等渲完。"""
    if not words: return []
    f = TOOL + '/LXGWWenKai-Medium.ttf'; out = SCENE + '/祝福.png'
    ok = lambda p: os.path.exists(p) and hashlib.sha256(open(p, 'rb').read()).hexdigest() == FONT[1]
    if not ok(f):
        say('下载字体，二十多兆')
        if subprocess.run(['curl', '-fsSL', '--retry', '3', '-o', f + '.tmp', FONT[0]]).returncode or not ok(f + '.tmp'): stop('字体没下好，再跑一遍')
        os.replace(f + '.tmp', f)
    if subprocess.run([PY, 'caption.py', f, out, *words], cwd=HERE).returncode: stop('祝福没画成，原因在上面')
    return [out]

def scenes(col):
    """搭三个场景。换过颜色，旧场景和旧图都不能接着用，说清楚再停，不替人删。"""
    mark = SCENE + '/颜色.json'; now = json.dumps(col, ensure_ascii=False, sort_keys=True)
    if os.path.exists(mark) and open(mark, encoding='utf-8').read() != now: stop(f'颜色和上次不一样，旧的图不能混着用。确定要换，先跑这句再重来：\nrm -rf "{SCENE}" "{HOME}/图"')
    open(mark, 'w', encoding='utf-8').write(now)
    for k in ('run', 'line', 'loop'):
        if os.path.exists(f'{SCENE}/{k}.blend'): continue
        say('搭场景', k); p = f'{LOG}/搭场景_{k}.log'
        with open(p, 'w') as f: bad = subprocess.run([PY, 'build.py', k], cwd=HERE, stdout=f, stderr=subprocess.STDOUT).returncode
        if bad or not os.path.exists(f'{SCENE}/{k}.blend'): tail(p); stop(f'搭 {k} 没成')

def render(raw, jobs, spp, w, lock):
    """jobs 是两路，每路几件活 (场景, 子文件夹, 帧)。两路从两头往中间渲，各占一半处理器。"""
    env = dict(os.environ, PONY_THREADS=str(max(1, min(8, (os.cpu_count() or 4) // 2)))); ps = []
    for i, todo in enumerate(jobs):
        cmd = ' ; '.join(' '.join(f"'{x}'" for x in (PY, 'render.py', f'{SCENE}/{b}.blend', f'{raw}/{d}', fr, spp, w)) for b, d, fr in todo)
        ps.append(subprocess.Popen(cmd, shell=True, cwd=HERE, env=env, stdout=open(f'{LOG}/渲染{i + 1}.log', 'w'), stderr=subprocess.STDOUT, pass_fds=(lock.fileno(),)))      # 锁也交给它们，窗口关了它们没停，就开不了第二份
    try: [p.wait() for p in ps]
    except KeyboardInterrupt: [p.terminate() for p in ps]; raise

def clean(raw):
    for p in glob.glob(glob.escape(raw) + '/*/*'):
        if p.endswith(('.claim', '.tmp.png')): os.remove(p)

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ''
    if mode not in ('小样', '量时间', '正片'): sys.exit(__doc__)
    for d in (TOOL, SCENE, LOG): os.makedirs(d, exist_ok=True)
    lock = open(HOME + '/.锁', 'w')
    try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: stop('已经有一个在跑，别再开')
    col, words = settings(); tools(); os.environ.update(PONY_OUT=HOME, PONY_COLORS=json.dumps(col), PYTHONDONTWRITEBYTECODE='1', PYTHONWARNINGS='ignore')
    cap = caption(words); scenes(col); raw = HOME + '/图/' + ('小样' if mode == '小样' else '正片'); clean(raw)
    if mode == '量时间':
        fs = ('60,150,240,350', '420,560,660,800'); shutil.rmtree(HOME + '/图/量时间', ignore_errors=True); raw = HOME + '/图/量时间'
        render(raw, [[('run', '片', fs[0])], [('line', '片', fs[1])]], 6, 1920, lock); t = []
        for i in (1, 2): t += [float(x) for x in re.findall(r'帧 \d+ 用 ([\d.]+) 秒', open(f'{LOG}/渲染{i}.log', encoding='utf-8', errors='replace').read())][1:]      # 第一张要先装载，不算
        if len(t) < 6: tail(LOG + '/渲染1.log'); tail(LOG + '/渲染2.log'); stop('没量成')
        s = sum(t) / len(t); say(f'平均一张 {s:.0f} 秒，两路一起渲 952 张，大约 {s * 952 / 2 / 3600:.1f} 小时。渲完合成和检查另算一刻钟左右。八张图在 {raw}/片'); return
    n = 4 if mode == '小样' else 1; spp, w = (3, 640) if mode == '小样' else (6, 1920)
    want = [('片', f) for f in range(0, 912, n)] + ([('循环', f) for f in range(40)] if n == 1 else [])
    lack = lambda: sum(not os.path.exists(f'{raw}/{d}/{f:04d}.png') for d, f in want); loop = lambda s: [('loop', '循环', s)] if n == 1 else []
    last = None
    while lack():                                                                  # 半路崩了自己接着来，一轮下来一张没多才停
        if lack() == last: tail(LOG + '/渲染1.log'); tail(LOG + '/渲染2.log'); stop(f'还缺 {last} 张，渲不动了，原因看上面')
        last = lack(); say(f'开始渲，还差 {last} 张，一共 {len(want)} 张'); clean(raw)
        render(raw, [[('run', '片', f'0:396:{n}')] + loop('0:40:1') + [('line', '片', f'396:912:{-n}')], [('line', '片', f'396:912:{n}')] + loop('0:40:-1') + [('run', '片', f'0:396:{-n}')]], spp, w, lock)
    say('图都齐了，配音、合成'); out = HOME + ('/小样' if mode == '小样' else '/成品')
    if subprocess.run([PY, 'finish.py', mode, raw, out, *cap], cwd=HERE).returncode: stop('合成或检查没过，原因在上面')
    say('全部做完', out)
if __name__ == '__main__': main()
