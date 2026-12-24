"""把场景和动作拼成 .blend，存进「场景」文件夹。make.py 会调它。
用法：python build.py run|line|loop
"""
import sys, os, time; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, lib
os.makedirs(lib.SCENE, exist_ok=True); k = sys.argv[1]; t = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 24
if k == 'run':
    import act_run, env_run; a = act_run.act(); env_run.setup(); had = set(bpy.data.objects); env_run.fx(a['contacts'], a['lamp'])
    for o in set(bpy.data.objects) - had: o.cycles.use_motion_blur = False      # 雨丝花瓣这些细东西不拖影，不然采样少会碎成点
elif k == 'line':
    import act_line, env_line; a = act_line.act(); env_line.setup(); env_line.fx(a['contacts_lamb'], a['lamp'], a['lamb_xy'])
    arm = a['horse'].arm                                                          # 吸气那一镜把小马请出画，免得左边露半截嘴
    for o in bpy.data.objects:
        if any(m.type == 'ARMATURE' and m.object == arm for m in o.modifiers) and not (o.animation_data and o.animation_data.action and any(True for _ in [o.animation_data.action.fcurve_ensure_for_datablock(o, 'hide_render')] if len(_.keyframe_points))): lib.bake_visible(o, [581, 582, 623, 624], [1, 0, 0, 1])
else:
    import loop_scene; loop_scene.build()
sc = lib.render_setup(1920, 1080, 12, 2, k != 'line'); sc.render.motion_blur_shutter = .2
sc.view_settings.view_transform = 'Khronos PBR Neutral'
tmp = f'{lib.SCENE}/{k}.tmp.blend'; bpy.ops.wm.save_as_mainfile(filepath=tmp, compress=False); os.replace(tmp, f'{lib.SCENE}/{k}.blend')      # 存完整了才改成正式的名字
print('搭好', k, len(bpy.data.objects), '个物体', round(time.time() - t, 1), '秒', flush=True)
