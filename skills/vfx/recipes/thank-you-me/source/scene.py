"""把 numpy 网格送进 Blender 渲染。一个进程可以连渲很多帧。"""
import os, math, time
import numpy as np
import bpy
from core import V, Buf, norm


class Stage:
    def __init__(s, w=1920, h=1080, spp=8, threads=int(os.environ.get('THR', 4)), view='AgX', look='AgX - Medium High Contrast', exposure=0.0):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        S = s.S = bpy.context.scene
        S.render.engine = 'CYCLES'; c = S.cycles
        c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = False
        c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_prefilter = 'FAST'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        c.max_bounces = 3; c.diffuse_bounces = 1; c.glossy_bounces = 1; c.transmission_bounces = 2; c.use_light_tree = False; c.transparent_max_bounces = 8
        c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 4; c.sample_clamp_direct = 20
        c.seed = 7; c.use_animated_seed = False
        S.render.resolution_x, S.render.resolution_y = w, h; S.render.resolution_percentage = 100
        S.render.threads_mode = 'FIXED'; S.render.threads = threads
        S.render.fps = 24; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.compression = 20
        S.render.use_persistent_data = False
        S.view_settings.view_transform = view
        try: S.view_settings.look = look
        except Exception: pass
        S.view_settings.exposure = exposure
        S.render.film_transparent = False
        s.mats = {}; s.obs = {}; s.fogn = []; s.lights = {}
        s._world(); s._mats()
        cam = bpy.data.cameras.new('cam'); s.cam = bpy.data.objects.new('cam', cam); S.collection.objects.link(s.cam); S.camera = s.cam
        cam.sensor_width = 36; cam.clip_end = 900; cam.clip_start = .02

    # ---- 天: 上下两色渐变
    def _world(s):
        w = bpy.data.worlds.new('w'); s.S.world = w; w.use_nodes = True; w.cycles.sampling_method = 'NONE'; N = w.node_tree; n = N.nodes
        bg = n['Background']; tc = n.new('ShaderNodeTexCoord'); sx = n.new('ShaderNodeSeparateXYZ'); mr = n.new('ShaderNodeMapRange'); mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        N.links.new(tc.outputs['Generated'], sx.inputs[0]); N.links.new(sx.outputs['Z'], mr.inputs['Value'])
        mr.inputs['From Min'].default_value = -.02; mr.inputs['From Max'].default_value = .55; mr.interpolation_type = 'SMOOTHSTEP'
        N.links.new(mr.outputs[0], mx.inputs[0]); N.links.new(mx.outputs[2], bg.inputs[0]); s.wmix, s.wbg = mx, bg

    def _mat(s, name):
        m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree; n = N.nodes; b = n['Principled BSDF']; out = n['Material Output']
        a = n.new('ShaderNodeAttribute'); a.attribute_name = 'Col'; r = n.new('ShaderNodeAttribute'); r.attribute_name = 'Mr'
        sp = n.new('ShaderNodeSeparateXYZ'); N.links.new(r.outputs['Vector'], sp.inputs[0])
        N.links.new(a.outputs['Color'], b.inputs['Base Color']); N.links.new(sp.outputs[0], b.inputs['Roughness'])
        N.links.new(a.outputs['Color'], b.inputs['Emission Color']); N.links.new(sp.outputs[1], b.inputs['Emission Strength'])
        # 雾: 离镜头越远越融进天色，只作用于镜头直接看到的
        cd = n.new('ShaderNodeCameraData'); mu = n.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; ex = n.new('ShaderNodeMath'); ex.operation = 'EXPONENT'; om = n.new('ShaderNodeMath'); om.operation = 'SUBTRACT'; om.inputs[0].default_value = 1
        N.links.new(cd.outputs['View Distance'], mu.inputs[0]); mu.inputs[1].default_value = -.01; N.links.new(mu.outputs[0], ex.inputs[0]); N.links.new(ex.outputs[0], om.inputs[1])
        lp = n.new('ShaderNodeLightPath'); m2 = n.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; N.links.new(om.outputs[0], m2.inputs[0]); N.links.new(lp.outputs['Is Camera Ray'], m2.inputs[1])
        em = n.new('ShaderNodeEmission'); ms = n.new('ShaderNodeMixShader'); N.links.new(m2.outputs[0], ms.inputs[0]); N.links.new(b.outputs[0], ms.inputs[1]); N.links.new(em.outputs[0], ms.inputs[2]); N.links.new(ms.outputs[0], out.inputs[0])
        s.fogn.append((mu, em)); s.mats[name] = m; m.cycles.emission_sampling = 'NONE'   # 自发光不当灯采样，不然每个三角都算一盏灯，又慢又脏
        return m, b, N

    def _mats(s):
        m, b, N = s._mat('clay')
        b.inputs['Specular IOR Level'].default_value = .38
        m, b, N = s._mat('ground')
        b.inputs['Specular IOR Level'].default_value = .2
        # 半透明薄片（雨丝、热气）: 用颜色的透明度
        m, b, N = s._mat('veil'); 
        at = N.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'Mr'; sp = N.nodes.new('ShaderNodeSeparateXYZ'); N.links.new(at.outputs['Vector'], sp.inputs[0])
        N.links.new(sp.outputs[2], b.inputs['Alpha'])

    def _upload(s, name, P, F, C, M):
        ob = s.obs.get(name)
        if ob is None:
            me = bpy.data.meshes.new(name); ob = s.obs[name] = bpy.data.objects.new(name, me); s.S.collection.objects.link(ob)
            me.materials.append(s.mats[name.split('.')[0]])
        me = ob.data; me.clear_geometry(); ob.hide_render = False
        me.vertices.add(len(P)); me.vertices.foreach_set('co', P.astype('f').ravel())
        me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype('i').ravel())
        me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype='i'))
        me.update(calc_edges=False); me.shade_smooth()
        a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', C.astype('f').ravel())
        a = me.attributes.new('Mr', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', M.astype('f').ravel())

    def put(s, buf, static=()):
        """buf 里的全部换上；没出现的旧物体藏起来。static 名单里的不动"""
        pk = buf.pack() if isinstance(buf, Buf) else buf
        for k, o in s.obs.items():
            if k not in pk and k not in static: o.hide_render = True
        for k, v in pk.items(): s._upload(k, *v)

    def sky(s, horizon, zenith, strength=1., fog=.01, fogcol=None, fogstr=None):
        s.wmix.inputs[6].default_value = (*horizon, 1); s.wmix.inputs[7].default_value = (*zenith, 1); s.wbg.inputs[1].default_value = strength
        for mu, em in s.fogn:
            mu.inputs[1].default_value = -fog; em.inputs[0].default_value = (*(horizon if fogcol is None else fogcol), 1); em.inputs[1].default_value = strength if fogstr is None else fogstr

    def light(s, name, kind, loc=(0, 0, 0), energy=1., col=(1, 1, 1), size=1., aim=None, size_y=None, angle=.1, spot=60, blend=.5):
        o = s.lights.get(name)
        if o is None:
            l = bpy.data.lights.new(name, kind); o = s.lights[name] = bpy.data.objects.new(name, l); s.S.collection.objects.link(o)
        l = o.data; l.energy = energy; l.color = col; o.location = loc; o.hide_render = energy <= 0
        if kind == 'AREA':
            l.size = size
            if size_y: l.shape = 'RECTANGLE'; l.size_y = size_y
        elif kind == 'SUN': l.angle = angle
        else: l.shadow_soft_size = size
        if kind == 'SPOT': l.spot_size = math.radians(spot); l.spot_blend = blend
        if aim is not None: o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = look_quat(V(*loc), V(*aim))
        return o

    def camera(s, eye, at, fov=40, roll=0., dof=None, fstop=4., prev=None, nxt=None):
        """fov 水平视角。prev/nxt=(eye,at) 给了就有镜头运动模糊"""
        c = s.cam; c.data.angle = math.radians(fov); c.rotation_mode = 'QUATERNION'
        c.animation_data_clear(); f = 10; s.S.frame_set(f)
        c.location = eye; c.rotation_quaternion = look_quat(V(*eye), V(*at), roll)
        c.data.dof.use_dof = dof is not None
        if dof is not None: c.data.dof.focus_distance = dof; c.data.dof.aperture_fstop = fstop
        s.S.render.use_motion_blur = False
        if prev is not None and nxt is not None:
            q0 = None
            for ff, (e, a) in ((f - 1, prev), (f, (eye, at)), (f + 1, nxt)):
                q = look_quat(V(*e), V(*a), roll)
                if q0 is not None and q0.dot(q) < 0: q.negate()
                q0 = q; c.location = e; c.rotation_quaternion = q
                c.keyframe_insert('location', frame=ff); c.keyframe_insert('rotation_quaternion', frame=ff)
            s.S.render.use_motion_blur = True; s.S.render.motion_blur_shutter = .19
            for o in s.obs.values(): o.cycles.use_motion_blur = False
            s.S.frame_set(f)

    def render(s, path):
        t = time.time(); s.S.render.filepath = path; bpy.ops.render.render(write_still=True); return time.time() - t


def look_quat(eye, at, roll=0.):
    from mathutils import Matrix
    d = norm(at - eye); up = V(0, 0, 1) if abs(d[2]) < .995 else V(0, 1, 0)
    r = norm(np.cross(d, up)); u = np.cross(r, d)
    if roll:
        a = math.radians(roll); r, u = r * math.cos(a) + u * math.sin(a), u * math.cos(a) - r * math.sin(a)
    return Matrix(((r[0], u[0], -d[0]), (r[1], u[1], -d[1]), (r[2], u[2], -d[2]))).to_quaternion()


def ground(buf, hf, cf, x0, x1, y0, y1, nx, ny, name='ground'):
    """地面: hf(x,y)->高, cf(x,y)->颜色(n,3)"""
    from core import grid_faces
    X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny))
    P = np.stack([X.ravel(), Y.ravel(), hf(X.ravel(), Y.ravel())], -1)
    buf.add(P, grid_faces(ny, nx, False), cf(X.ravel(), Y.ravel()), rough=.85, mat=name)
