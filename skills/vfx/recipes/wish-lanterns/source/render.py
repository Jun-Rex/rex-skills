#!/usr/bin/env python3
"""一条命令从文字到成片。
  python3 render.py 收愿望            第一段：点一盏灯，出一句话。字在 ~/愿望灯/设置.json
  python3 render.py 满天的灯           第二段：每条愿望一盏灯。先用 wishes/sort_wishes.py 把愿望挑好
  python3 render.py 满天的灯 试片       第二段，灯上全写「测试文字」，角上打「测试版」，愿望还没收齐时看效果用
前面加 QUICK=1 出小样，加 MEASURE=1 只渲几张估时间。断了再跑同一条命令，渲好的不重渲。"""
import json, os, re, shutil, subprocess, sys, time
H = os.path.dirname(os.path.abspath(__file__)); 家 = os.environ.setdefault('LANTERN_DIR', os.path.expanduser('~/愿望灯')); 工具 = os.environ.setdefault('LANTERN_TOOLS', os.path.expanduser('~/.lantern-tools'))
os.environ.update(PYTHONDONTWRITEBYTECODE='1', NUMBA_CACHE_DIR=工具 + '/numba'); PY = 工具 + '/py/bin/python'
小样, 量 = bool(os.environ.get('QUICK')), bool(os.environ.get('MEASURE')); 段 = sys.argv[1] if len(sys.argv) > 1 else ''; 试片 = sys.argv[2:3] == ['试片']
工作, 出 = 家 + '/工作', 家 + ('/小样' if 小样 else '/成品')
def 说(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def 停(s): 说(s); sys.exit(1)
def 跑(*c, 试=1):
    for i in range(试):
        if subprocess.run([PY, *map(str, c)]).returncode == 0: return True
        if i < 试 - 1: 说(f'断了，第 {i + 2} 次接着来'); time.sleep(5)
    return False
def 要(ok, s):
    if not ok: 停(s + '，原因在上面几行')
def 编(出名, 图, 声, 张, 帧率=24, *多):
    """一串图加声音合成视频。先写到旁边，成了再改名"""
    t = 出名[:-4] + '.tmp.mp4'
    r = subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', str(帧率), '-start_number', '0', '-i', 图, '-i', 声, '-frames:v', str(张), '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', *多,
        '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', t])
    要(r.returncode == 0, '合成视频没成'); os.replace(t, 出名)
def 排(夹, 图们):
    """按顺序排成 0000、0001……，给 ffmpeg 用。只放链接，不占地方"""
    shutil.rmtree(夹, ignore_errors=True); os.makedirs(夹)
    for i, p in enumerate(图们): os.symlink(p, f'{夹}/{i:04d}.png')
    return 夹 + '/%04d.png'
def 拼图(片, 每, 列, 行): subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', 片, '-vf', f"select='not(mod(n,{每}))',scale=480:-2,tile={列}x{行}:padding=4", '-frames:v', '1', '-update', '1', 片[:-4] + '_抽帧.jpg'])
def 量速(们, 式, 份):
    """渲几张正片，按每一幕各有多少张估整条。份：[(第几帧, 这一类有几张)]"""
    秒 = {}
    for c in 们: r = subprocess.run([PY, *map(str, c)], stdout=subprocess.PIPE, text=True); print(r.stdout); 要(r.returncode == 0, '没渲成'); 秒.update((int(a), float(b)) for a, b in re.findall(式, r.stdout, re.M))
    if len(秒) < len(份): 停('有几张以前渲过，量不全，不用再量，直接渲整条就行')
    说(f'光渲图大约 {sum(秒[f] * n for f, n in 份) / 60:.0f} 分钟，调色、配音、合成还要再加一二十分钟')

if 段 not in ('收愿望', '满天的灯') or (len(sys.argv) > 2 and not 试片): sys.exit(__doc__)
try: 设 = json.load(open(家 + '/设置.json', encoding='utf-8-sig'))
except FileNotFoundError: 停(f'没有 {家}/设置.json，照 RECIPE.md 第 2 步准备')
except ValueError as e: 停(f'设置.json 写得不对，多半是少了引号或逗号：{e}')
if not str(设.get('字', '')).strip(): 停('设置.json 里「字」是空的')
if not os.path.exists(工具 + '/手/right.glb'): 说('第一次用，先装工具，要十几分钟，这会儿没有新图是正常的')
if subprocess.run(['bash', H + '/setup.sh']).returncode: 停('工具没装好，原因在上面几行')
要(跑(H + '/common/letters.py'), '有写不出的字')
if not os.path.exists(工作 + '/山谷'): 说('造山谷，几分钟，只造一次'); 要(跑(H + '/common/terrain.py'), '山谷没造成')

if 段 == '收愿望':
    W = 工作 + '/收愿望'; 名 = '小样' if 小样 else '正片'; 图 = f'{W}/图_{名}'; 步 = 2 if 小样 else 1
    if 量: 量速([(H + '/one/scene.py', '20,70', 1920, 8, 名), (H + '/one/scene.py', '140,240', 1920, 6, 名)], r'^渲 (\d+) \d+ \d+ ([\d.]+)', [(20, 48), (70, 48), (140, 84), (240, 120)]); sys.exit()
    说('渲图'); 要(all(跑(H + '/one/scene.py', a, *b, 名, 试=5) for a, b in ((f'0-95:{步}', (640, 4) if 小样 else (1920, 8)), (f'96-299:{步}', (640, 4) if 小样 else (1920, 6)))), '渲图没成')
    说('加雾、雪、字，调色'); 要(跑(H + '/one/post.py', 名, 图), '调色没成')
    说('配音'); 要(跑(H + '/one/sound.py'), '配音没成'); 片 = lambda k, f: f'{图}/{k}/{f:04d}.png'
    for k in ('带字',) if 小样 else ('无字', '带字'):
        编(f'{出}/收愿望_{k}.mp4', 排(f'{W}/排_{k}', [片(k, f) for f in range(0, 288, 步)]), W + '/声音.wav', 288 // 步, 24 // 步, '-tune', 'grain')
        if not 小样: 编(f'{出}/收愿望_循环_{k}.mp4', 排(f'{W}/排_循环_{k}', [片(k, f) for f in [*range(288, 300), *range(180, 288)]]), W + '/循环_声音.wav', 120, 24, '-tune', 'grain')      # 片尾停在 287，循环从 288 接着走
    拼图(出 + '/收愿望_带字.mp4', 12 // 步, 6, 4); 好 = 小样 or 跑(H + '/one/check.py')
else:
    if 试片: 单 = 家 + '/试片/上画面.json'; os.path.exists(单) or 要(跑(H + '/wishes/placeholder.py', 1000), '占位的字没做成')
    else:
        单 = 家 + '/挑愿望/上画面.json'; 料 = [p for p in (家 + '/愿望.txt', 家 + '/放行.txt') if os.path.exists(p)]
        if not os.path.exists(单) or any(os.path.getmtime(p) > os.path.getmtime(单) for p in 料): 停('愿望还没挑，或者挑完又改过。先跑 wishes/sort_wishes.py，看过结果再来')
    测 = json.load(open(单, encoding='utf-8'))['测试']; 名 = ('试片' if 测 else '正式') + ('_小样' if 小样 else ''); W = 工作 + '/满天的灯'; 步 = 2 if 小样 else 1; 帧 = list(range(0, 792, 步)); 底 = ('--留言', 单, '--夹', 名)
    if 量: 量速([(H + '/sky/shoot.py', *底, '--帧', '60,200,420,600,672,740')], r'^帧 (\d+) .*? ([\d.]+) 秒', [(60, 120), (200, 180), (420, 240), (600, 80), (672, 76), (740, 96)]); sys.exit()
    说('渲图'); 要(跑(H + '/sky/shoot.py', *底, '--帧', f'0-791:{步}', *(('--宽', 640, '--采样', 2) if 小样 else ()), 试=3), '渲图没成')
    说('加雾、雪、数字，调色'); 要(跑(H + '/sky/post.py', *底, '--帧', ','.join(map(str, 帧))), '调色没成')
    说('配音'); 声 = W + '/声音.wav'; 要(跑(H + '/sky/sound.py', '--留言', 单, '--出', 声), '配音没成')
    终 = 出 + ('/满天的灯_测试版.mp4' if 测 else '/满天的灯.mp4'); 编(终, 排(f'{W}/排_{名}', [f'{W}/{名}-画面/{f:04d}.png' for f in 帧]), 声, len(帧), 24 // 步); 拼图(终, 12 // 步, 6, 11)
    好 = 小样 or 跑(H + '/sky/check.py', 终, 单, f'{W}/{名}')
说('检查完，都在 ' + 出 if 好 else f'做完了，但检查有不对的，看 {出}/{段}_检查.txt。片子在 {出}')
