"""出图。断了重跑同一条命令，只补没有的帧。可以同时开两个，自动分活，不会撞。make.py 会调它。
用法：python render.py 场景.blend 输出目录 帧 采样 宽      帧写 起:止(不含):步长，步长负数从后往前；或者写 60,150,240
"""
import sys, os, time, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, shots
blend, out, want, spp, w = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
if ':' in want: a, b, step = map(int, want.split(':')); fs = list(range(a, b, abs(step))); fs = fs[::-1] if step < 0 else fs
else: fs = [int(f) for f in want.split(',')]
os.makedirs(out, exist_ok=True); fs = [f for f in fs if not os.path.exists(f'{out}/{f:04d}.png')]
if not fs: sys.exit()
bpy.ops.wm.open_mainfile(filepath=blend); sc = bpy.context.scene
blur, exposure = sc.render.use_motion_blur, sc.view_settings.exposure
look = sc.view_settings.look; vt = sc.view_settings.view_transform
lib.render_setup(w, w * 9 // 16, spp, int(os.environ.get('PONY_THREADS', '2')), blur); sc.render.motion_blur_shutter = .2
sc.view_settings.view_transform = vt; sc.view_settings.look = look; sc.view_settings.exposure = exposure
sc.render.image_settings.color_depth = '16' if w > 1000 else '8'
t0 = time.time(); n = 0
for f in fs:
    p = f'{out}/{f:04d}.png'
    if os.path.exists(p): continue
    try: os.close(os.open(p + '.claim', os.O_CREAT | os.O_EXCL))      # 占住这一帧。开跑前由 make.py 清掉旧的占位
    except FileExistsError: continue
    if os.path.basename(blend) == 'run.blend': sc.render.motion_blur_shutter = .2 * (1 - .8 * float(shots.season(float(shots.run_x(f)))['雨']))      # 雨里几乎不拖影，雨丝才利落
    s = lib.render(f, p); os.remove(p + '.claim'); n += 1
    print(f'帧 {f} 用 {s:.1f} 秒，这一路平均 {(time.time() - t0) / n:.1f} 秒', flush=True)
print('这一路渲完', want, flush=True)
