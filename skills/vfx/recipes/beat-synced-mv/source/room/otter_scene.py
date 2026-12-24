"""把 otter_body.py 的网格放进 Blender，材质在这里。
用法：c = Chuan(); 每帧调一次 c.pose(姿势)。要运动模糊就再给下一瞬间的姿势：c.pose(姿势, 后=下一瞬的姿势, dt=隔了几秒)，场景里开 render.use_motion_blur。"""
import bpy, numpy as np, otter_body
def srgb(h): h = h.lstrip('#'); c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255; return tuple(np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))
def _mat(name, col, rough, coat=0, coatr=.2, em=0, spec=.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Roughness'].default_value = rough; p.inputs['Coat Weight'].default_value = coat; p.inputs['Coat Roughness'].default_value = coatr; p.inputs['Specular IOR Level'].default_value = spec
    if em: p.inputs['Emission Color'].default_value = (*col, 1); p.inputs['Emission Strength'].default_value = em
    return m
蓝, 白, 边光 = '#1450F0', '#F6F6F4', '#6FB0FF'
def skin_mat(scale=.3, sss=.0):
    """软胶：底子哑一点，面上一层薄清漆给柔和高光，转到边上颜色变亮变透"""
    m = _mat('软胶', srgb(蓝), .42, .35, .22); nt = m.node_tree; N = nt.nodes; L = nt.links; p = N['Principled BSDF']
    def attr(n): a = N.new('ShaderNodeAttribute'); a.attribute_name = n; r = N.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; r.inputs['From Min'].default_value = -.0011; r.inputs['From Max'].default_value = .0011; L.new(a.outputs['Fac'], r.inputs['Value']); return r.outputs[0]
    def mix(f, a, b):
        x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; L.new(f, x.inputs['Factor'])
        for i, c in ((6, a), (7, b)):
            if isinstance(c, str): x.inputs[i].default_value = (*srgb(c), 1)
            else: L.new(c, x.inputs[i])
        return x.outputs[2]
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .32; r = N.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .25; r.inputs['From Max'].default_value = 1.; r.inputs['To Max'].default_value = .5; L.new(lw.outputs['Facing'], r.inputs['Value'])
    mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L.new(attr('mz'), mx.inputs[0]); L.new(attr('wv'), mx.inputs[1])
    col = mix(attr('mo'), mix(mx.outputs[0], mix(r.outputs[0], 蓝, 边光), 白), '#5A1020'); L.new(col, p.inputs['Base Color'])
    p.inputs['Sheen Weight'].default_value = .18; p.inputs['Sheen Roughness'].default_value = .5; p.inputs['Sheen Tint'].default_value = (*srgb('#A9C8FF'), 1)
    if sss: p.inputs['Subsurface Weight'].default_value = sss; p.inputs['Subsurface Scale'].default_value = .05 * scale; p.inputs['Subsurface Radius'].default_value = (.35, .55, 1.)
    return m
def eye_mat():
    """黑豆眼：亮，下半圈透一点点深蓝，像有水光"""
    m = _mat('眼', srgb('#050609'), .06, 1, .02); nt = m.node_tree; N = nt.nodes; L = nt.links; p = N['Principled BSDF']; a = N.new('ShaderNodeAttribute'); a.attribute_name = 'ey'; r = N.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; r.inputs['From Min'].default_value = -.10; r.inputs['From Max'].default_value = -.95; r.inputs['To Max'].default_value = .30; L.new(a.outputs['Fac'], r.inputs['Value']); p.inputs['Emission Color'].default_value = (*srgb('#2F5FD8'), 1); L.new(r.outputs[0], p.inputs['Emission Strength']); return m
class Chuan:
    def __init__(s, coll=None, res=.0075, sss=.0, scale=.3):
        s.coll = coll or bpy.context.scene.collection; s.res = res; s.obs = {}
        s.m = dict(皮=skin_mat(scale, sss), 眼=eye_mat(), 鼻=_mat('鼻', srgb('#08090C'), .22, .8, .08), 嘴=_mat('嘴', srgb('#0E1017'), .45), 光=_mat('光', (1, 1, 1), .3, em=1.6), 点=_mat('点', (.75, .86, 1), .3, em=.7), 舌=_mat('舌', srgb('#F0707E'), .35, .3, .2))
    def pose(s, pose, 后=None, dt=1 / 48):
        M = otter_body.meshes(pose, s.res); vel = otter_body.velocity(pose, 后, M, dt) if 后 is not None else {}
        for k in list(s.obs):
            if k not in M: s.obs[k].hide_render = s.obs[k].hide_viewport = True
        for k, (v, f, n, at) in M.items():
            me = bpy.data.meshes.new(k); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3)); me.update(calc_edges=True); me.shade_smooth()
            if n is not None: me.normals_split_custom_set_from_vertices(n.astype(np.float32))
            for a, x in at.items(): d = me.attributes.new(a, 'FLOAT', 'POINT'); d.data.foreach_set('value', x)
            if k in vel: d = me.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT'); d.data.foreach_set('vector', vel[k].astype(np.float32).ravel())
            me.materials.append(s.m[k[0]])
            if k in s.obs: o = s.obs[k]; old = o.data; o.data = me; bpy.data.meshes.remove(old); o.hide_render = o.hide_viewport = False
            else: o = bpy.data.objects.new('川' + k, me); s.coll.objects.link(o); s.obs[k] = o
        return M
