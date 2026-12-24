"""逐帧渲 Blender 部分。
python render.py 0-395                正式 1080p，跳过已有的帧，断了再跑同一条接着渲
python render.py 24-395 --step 6 --draft   只看动作的低清图（480×270），存 draft/
python render.py 0,24-392,395 --step 4 --small   小样用的（480×270），能接着合烟和字
python render.py 300 --w 960 --spp 10 --out /某目录   单帧
每帧存 %04d.exr（线性）、点火后另存 %04d_m.exr（零件覆盖率）、%04d.json（镜头）。"""
import sys, os, time, json, math, argparse, numpy as np
import bpy
from mathutils import Matrix, Quaternion
import timeline as TL, geo, motion as MO, shot
from place import ROOT
OUT = os.environ.get('ROCKET_RENDER', ROOT + '/render')

GLOW = float(os.environ.get('GLOW', 430000))
DEPTH = 250.       # 深度存进绿色通道时除以这个数

def cam_json(f):
    m = MO.cam_matrix(f); p, at, lens, fs, foc = MO.camera(f); v = m[:3, :3].T @ (np.array([0, 0, 26.]) - m[:3, 3])
    return dict(cam=m.tolist(), lens=lens, axis_depth=float(-v[2]))

def shutter(f):
    """炸开和点火拖影足一点，悬停和拼装时短一点，零件看得清是什么。"""
    return float(np.interp(f, [TL.EXPLODE + 10, TL.HOVER - 8, TL.ASSEMBLE, TL.ASSEMBLE + 14, TL.CLICK, TL.IGNITE], [.40, .24, .24, .22, .22, .40]))

def scene(frames, res, spp, draft):
    bpy.ops.wm.read_factory_settings(use_empty=True); geo._mat.clear(); geo._mesh.clear(); sc = bpy.context.scene; shot.setup(sc, res, spp); shot.table(sc)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    c = sc.cycles; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.adaptive_min_samples = max(4, spp // 2); c.denoising_prefilter = 'ACCURATE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.max_bounces = 5; c.glossy_bounces = 3; c.diffuse_bounces = 2; c.transmission_bounces = 4; c.transparent_max_bounces = 8; c.use_light_tree = True; c.seed = int(os.environ.get('SEED', '3')); c.use_animated_seed = False
    sc.render.use_persistent_data = True; sc.render.use_motion_blur = not draft; sc.render.motion_blur_shutter = .5; sc.render.fps = TL.FPS
    d = MO.D(); obs = []
    for p in d['P']:
        o = bpy.data.objects.new('%04d_%s' % (p['id'], p['kind']), geo.get(p['mesh'])); o.rotation_mode = 'QUATERNION'; sc.collection.objects.link(o); obs.append(o)
    need = sorted({g for f in frames for g in ((f,) if draft else (f - 1, f, f + 1))}); prev = None; last = None
    for f in need:
        X = MO.pose(max(f, 0)); q = MO.m2q(X[:, :3, :3])
        if prev is not None: q = np.where(((q * prev).sum(1) < 0)[:, None], -q, q)
        for i, o in enumerate(obs):
            o.location = X[i, :3, 3]; o.rotation_quaternion = q[i]; o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
        prev = q
    # 镜头
    cd = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cd); sc.collection.objects.link(co); sc.camera = co; co.rotation_mode = 'QUATERNION'; cd.dof.use_dof = True; cd.clip_start = .2; cd.clip_end = 3000; cq = None
    for f in need:
        m = Matrix(MO.cam_matrix(f).tolist()); _, _, lens, fs, foc = MO.camera(f); co.location = m.translation; q = m.to_quaternion(); q = q if cq is None or q.dot(cq) >= 0 else -q; cq = q; co.rotation_quaternion = q
        cd.lens, cd.dof.aperture_fstop, cd.dof.focus_distance = lens, fs, foc
        for k in ('location', 'rotation_quaternion'): co.keyframe_insert(k, frame=f)
        for k in ('lens', 'dof.aperture_fstop', 'dof.focus_distance'): cd.keyframe_insert(k, frame=f)
    # 灯：三套棚灯按比例过渡，点火时压暗；火光是跟着火柱走的点光
    import smoke_sim as SM, smoke_render as SR
    kits = []
    for k in ('low', 'mid', 'tall'):
        a = set(sc.objects); shot.lights(sc, k); kits.append([o for o in sc.objects if o not in a])
    for k, os_ in enumerate(kits):
        for o in os_:
            e0 = o.data.energy
            for f in need: o.data.energy = e0 * MO.light_w(f)[k] * float(SM.key_level(f)); o.data.keyframe_insert('energy', frame=f)
            if all(MO.light_w(f)[k] < 1e-4 for f in need): o.hide_render = True
    bg = sc.world.node_tree.nodes['Background'].inputs[1]
    for f in need: bg.default_value = .35 + .65 * float(SM.key_level(f)); bg.keyframe_insert('default_value', frame=f)
    fl = {f: SR.flame_light(f) for f in need}; nl = max(len(v) for v in fl.values())
    for i in range(nl):
        l = bpy.data.lights.new('fire', 'POINT'); o = bpy.data.objects.new('fire', l); sc.collection.objects.link(o)
        for f in need:
            v = fl[f][i] if i < len(fl[f]) else None; l.energy = v['energy'] if v else 0
            if v: o.location = v['pos']; l.color = v['color']; l.shadow_soft_size = v['radius']
            for k in ('energy', 'color', 'shadow_soft_size'): l.keyframe_insert(k, frame=f)
            o.keyframe_insert('location', frame=f)
    # 火光映亮桌面：比火柱高一点的大软灯，斜着照下来，桌面远处也亮
    l = bpy.data.lights.new('fireglow', 'POINT'); o = bpy.data.objects.new('fireglow', l); sc.collection.objects.link(o); l.color = (1., .43, .14); l.shadow_soft_size = 7
    only = bpy.data.collections.new('桌面'); only.objects.link(sc.objects['table']); o.light_linking.receiver_collection = only      # 只照桌面，箭身不被冲白
    for f in need:
        n = SM.nozzle(f); l.energy = GLOW * SM.thrust(f) * SM.flicker(f); o.location = (n[0], n[1] - 6, max(n[2] + 4, 20)); l.keyframe_insert('energy', frame=f); o.keyframe_insert('location', frame=f)
    return sc, obs

def mask_pass(sc, obs, f, path):
    """红是零件覆盖率，绿是覆盖率乘深度。同一镜头同样的运动模糊，几个采样就够。"""
    vl = sc.view_layers[0]; w = bpy.data.materials.get('_w')
    if w is None:
        w = bpy.data.materials.new('_w'); w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); e = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0])
        cd = nt.nodes.new('ShaderNodeCameraData'); dv = nt.nodes.new('ShaderNodeMath'); dv.operation = 'DIVIDE'; dv.inputs[1].default_value = DEPTH; cc = nt.nodes.new('ShaderNodeCombineColor'); cc.inputs[0].default_value = 1
        nt.links.new(cd.outputs['View Z Depth'], dv.inputs[0]); nt.links.new(dv.outputs[0], cc.inputs[1]); nt.links.new(cc.outputs[0], e.inputs[0])
    hid = [(o, o.hide_render) for o in sc.objects if o.name in ('table', 'bg') or o.type == 'LIGHT']
    for o, _ in hid: o.hide_render = True
    c = sc.cycles; old = c.samples, c.use_denoising, c.use_adaptive_sampling, sc.render.film_transparent, sc.world.node_tree.nodes['Background'].inputs[1].default_value
    vl.material_override = w; c.samples, c.use_denoising, c.use_adaptive_sampling = 6, False, False; bs = sc.world; sc.world = None
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    vl.material_override = None; sc.world = bs; c.samples, c.use_denoising, c.use_adaptive_sampling = old[:3]
    for o, h in hid: o.hide_render = h

def main():
    a = argparse.ArgumentParser(); a.add_argument('range'); a.add_argument('--step', type=int, default=1); a.add_argument('--draft', action='store_true'); a.add_argument('--small', action='store_true'); a.add_argument('--w', type=int, default=1920); a.add_argument('--spp', type=int, default=16); a.add_argument('--out'); a.add_argument('--chunk', type=int, default=24); a = a.parse_args()
    fr = []
    for r in a.range.split(','): p = [int(x) for x in r.split('-')]; fr += list(range(p[0], p[-1] + 1, a.step))
    if a.draft or a.small: a.w, a.spp, a.chunk = 480, 6, 400
    out = a.out or (OUT if not a.draft else ROOT + '/draft'); os.makedirs(out, exist_ok=True); res = (a.w, a.w * 9 // 16); png = a.w < 1920 and not a.small      # --small 的小图也存 exr，才能接着合烟和字
    # 静止的开头只渲第 0 帧
    if not png: fr = [f for f in fr if f == 0 or f >= TL.EXPLODE]
    ext = '.png' if png else '.exr'
    def ok(f): return os.path.exists('%s/%04d.json' % (out, f)) and os.path.exists('%s/%04d%s' % (out, f, ext)) and not a.draft and not a.out
    todo = [f for f in fr if not ok(f)]
    if not todo: print('都有了'); return
    todo = todo[:a.chunk]; t0 = time.time(); sc, obs = scene(todo, res, a.spp, a.draft or a.small); im = sc.render.image_settings
    if png: im.file_format = 'PNG'
    else: im.file_format = 'OPEN_EXR'; im.color_depth = '16'; im.exr_codec = 'ZIP'
    print('搭场景 %.1fs' % (time.time() - t0), flush=True)
    for f in todo:
        t = time.time(); sc.render.motion_blur_shutter = shutter(f); sc.cycles.samples = a.spp if png or a.small else int(np.interp(f, [180, 200, 296, 304], [16, 18, 18, 28])); sc.frame_set(f); tmp = '%s/tmp_%04d%s' % (out, f, ext); sc.render.filepath = tmp; bpy.ops.render.render(write_still=True)
        if not png and f >= TL.IGNITE: tm = '%s/tmp_%04d_m.exr' % (out, f); mask_pass(sc, obs, f, tm); os.replace(tm, '%s/%04d_m.exr' % (out, f))
        os.replace(tmp, '%s/%04d%s' % (out, f, ext)); json.dump(cam_json(f), open('%s/%04d.json' % (out, f), 'w')); print('帧 %d %.1fs' % (f, time.time() - t), flush=True)
if __name__ == '__main__': main()
