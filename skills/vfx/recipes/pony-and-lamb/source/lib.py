"""公用件：烘关键帧、软胶材质、融合造型、出图。"""
import bpy, os, time, math
import numpy as np
from mathutils import Matrix, Quaternion

FPS = 24
OUT = os.environ.get('PONY_OUT') or os.path.expanduser('~/小马和小羊')      # 所有东西都放这里
SCENE = OUT + '/场景'

# ---------- 关键帧 ----------
def fcurve(idb, path, index, frames, values, interp='LINEAR'):
    """整条曲线一次写进去。frames、values 等长。"""
    frames = np.asarray(frames, float); values = np.asarray(values, float)
    if not idb.animation_data: idb.animation_data_create()
    act = idb.animation_data.action
    if act is None:
        act = bpy.data.actions.new(idb.name + '_动'); idb.animation_data.action = act
    fc = act.fcurve_ensure_for_datablock(idb, path, index=index)
    fc.keyframe_points.clear()
    if np.ptp(values) < 1e-9: frames, values = frames[:1], values[:1]
    n = len(frames); fc.keyframe_points.add(n)
    co = np.empty(2 * n); co[0::2] = frames; co[1::2] = values
    fc.keyframe_points.foreach_set('co', co)
    code = {'CONSTANT': 0, 'LINEAR': 1, 'BEZIER': 2}[interp]
    fc.keyframe_points.foreach_set('interpolation', np.full(n, code, dtype=np.int32))
    fc.update()
    return fc

def decompose(M):
    """(n,4,4) → 位置、连续的四元数、缩放。只认 T·R·S。"""
    M = np.asarray(M, float); loc = M[:, :3, 3]
    s = np.linalg.norm(M[:, :3, :3], axis=1); q = np.empty((len(M), 4)); last = None
    for i in range(len(M)):
        k = np.array(Matrix((M[i, :3, :3] / s[i]).tolist()).to_quaternion())
        if last is not None and np.dot(k, last) < 0: k = -k
        q[i] = last = k
    return loc, q, s

def bake_object(o, frames, M):
    """物体的世界矩阵 (n,4,4) 烘成关键帧。物体不要有父级。"""
    l, q, s = decompose(M); o.rotation_mode = 'QUATERNION'
    for i in range(3): fcurve(o, 'location', i, frames, l[:, i])
    for i in range(4): fcurve(o, 'rotation_quaternion', i, frames, q[:, i])
    for i in range(3): fcurve(o, 'scale', i, frames, s[:, i])

def bake_visible(o, frames, on):
    """按帧显示或藏起来。"""
    v = 1 - np.asarray(on, float)
    fcurve(o, 'hide_render', -1, frames, v, 'CONSTANT'); fcurve(o, 'hide_viewport', -1, frames, v, 'CONSTANT')

# ---------- 材质 ----------
def srgb(h):
    """'#aabbcc' → 线性颜色。"""
    h = h.lstrip('#'); c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255
    return tuple(np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))

def soft(name, color=None, rough=.45, sss=0., emit=0., coat=0., vcol=False, bump=0., bump_scale=6.):
    """软胶或陶土。vcol 用顶点颜色（属性名 Col），bump 给一点手捏的起伏。"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']; c = srgb(color) if isinstance(color, str) else (color or (.8, .8, .8))
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (.06, .03, .02)
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .15
    if emit:
        b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = emit
    if vcol:
        a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'Col'
        nt.links.new(a.outputs['Color'], b.inputs['Base Color'])
    if bump:
        t = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); k = nt.nodes.new('ShaderNodeBump')
        n.inputs['Scale'].default_value = bump_scale; n.inputs['Detail'].default_value = 3
        k.inputs['Strength'].default_value = bump; k.inputs['Distance'].default_value = .02
        nt.links.new(t.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs[0], k.inputs['Height'])
        nt.links.new(k.outputs['Normal'], b.inputs['Normal'])
    return m

# ---------- 融合造型：几个简单形体揉成一整块 ----------
def ell(bone, c, r, col, k=.06, rot=None):
    """椭球。rot 是 3x3 旋转。"""
    return dict(t='e', bone=bone, c=np.array(c, float), r=np.array(r, float), col=col, k=k, rot=rot)

def cap(bone, a, b, ra, rb, col, k=.05):
    """两头粗细不同的胶囊。"""
    return dict(t='c', bone=bone, a=np.array(a, float), b=np.array(b, float), ra=ra, rb=rb, col=col, k=k)

def dist(p, P):
    if p['t'] == 'e':
        q = P - p['c']
        if p['rot'] is not None: q = q @ np.asarray(p['rot'])
        k0 = np.linalg.norm(q / p['r'], axis=-1); k1 = np.linalg.norm(q / p['r'] ** 2, axis=-1)
        return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
    ab = p['b'] - p['a']; h = np.clip(((P - p['a']) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(P - p['a'] - h[..., None] * ab, axis=-1) - (p['ra'] + (p['rb'] - p['ra']) * h)

def field(prims, P):
    d = None
    for p in prims:
        e = dist(p, P)
        if d is None: d = e
        else:
            k = p['k']; h = np.maximum(k - np.abs(d - e), 0) / k; d = np.minimum(d, e) - h * h * k * .25
    return d

def blob(name, prims, mat, voxel=.014, wk=.045, ck=.012, smooth=6, extra_col=None):
    """把 prims 揉成一整块光滑网格，返回物体。
    每个 prim 写明跟哪根骨头走，揉在一起的地方权重自然过渡，弯起来不会折。
    wk 是权重过渡的宽度，ck 是颜色过渡的宽度，extra_col(P, col)->col 可以再改颜色。"""
    from skimage.measure import marching_cubes
    lo = np.min([(p['c'] - max(p['r'])) if p['t'] == 'e' else np.minimum(p['a'], p['b']) - max(p['ra'], p['rb']) for p in prims], 0) - .08
    hi = np.max([(p['c'] + max(p['r'])) if p['t'] == 'e' else np.maximum(p['a'], p['b']) + max(p['ra'], p['rb']) for p in prims], 0) + .08
    ax = [np.arange(lo[i], hi[i] + voxel, voxel) for i in range(3)]
    G = np.stack(np.meshgrid(*ax, indexing='ij'), -1)
    V, F, _, _ = marching_cubes(field(prims, G).astype(np.float32), 0., spacing=(voxel,) * 3); V = V + lo
    for _ in range(2):                                   # 贴回真正的曲面，去掉台阶
        e = 1e-3; f = field(prims, V)
        g = np.stack([(field(prims, V + np.eye(3)[i] * e) - f) / e for i in range(3)], -1)
        V = V - g * (f / np.maximum((g ** 2).sum(-1), 1e-6))[:, None]
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F[:, ::-1].tolist()); me.update()
    if smooth:
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me)
        for _ in range(smooth): bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=.4, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
    me.shade_smooth()
    D = np.stack([dist(p, V) for p in prims], -1); D = D - D.min(-1, keepdims=True)
    W = np.exp(-D / wk); W /= W.sum(-1, keepdims=True)
    C = np.exp(-D / ck); C /= C.sum(-1, keepdims=True)
    cols = np.array([srgb(p['col']) if isinstance(p['col'], str) else p['col'] for p in prims]); col = C @ cols
    if extra_col is not None: col = extra_col(V, col)
    a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[col, np.ones(len(V))].ravel())
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.append(mat)
    names = list(dict.fromkeys(p['bone'] for p in prims))
    B = np.stack([W[:, [i for i, p in enumerate(prims) if p['bone'] == n]].sum(-1) for n in names], -1)
    B[B < .02] = 0; B /= B.sum(-1, keepdims=True)
    for j, n in enumerate(names):
        g = o.vertex_groups.new(name=n); q = np.round(B[:, j], 2)
        for v in np.unique(q[q > 0]): g.add(np.nonzero(q == v)[0].tolist(), float(v), 'REPLACE')
    return o

def attach(o, arm, bone=None):
    """挂到骨架上。给了 bone 就整块跟着这根骨头走（眼睛、鼻子、耳朵里子都用它）。
    物体要先摆在角色站好时该在的位置，位移缩放先应用掉。"""
    if bone:
        o.vertex_groups.clear(); o.vertex_groups.new(name=bone).add(range(len(o.data.vertices)), 1., 'REPLACE')
    m = o.modifiers.new('骨架', 'ARMATURE'); m.object = arm
    return o

def bake_faces(objs, frames, poses):
    """表情。物体上的形态键叫什么名字，就去 pose['face'] 里取同名的数。"""
    for o in objs:
        k = getattr(o.data, 'shape_keys', None)
        if not k: continue
        for b in k.key_blocks[1:]:
            b.slider_min, b.slider_max = -2, 3
            fcurve(k, f'key_blocks["{b.name}"].value', -1, frames, [p['face'].get(b.name, 0.) for p in poses])

# ---------- 出图 ----------
def render_setup(w=1920, h=1080, spp=12, threads=4, blur=False, dof=None):
    """正式档。小样把 w、h 降下来。"""
    sc = bpy.context.scene; r = sc.render; r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.fps = FPS; r.use_persistent_data = True; r.threads_mode = 'FIXED'; r.threads = threads
    r.use_motion_blur = blur; r.motion_blur_shutter = .5
    r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '8'; r.image_settings.compression = 15
    y = sc.cycles; y.device = 'CPU'; y.samples = spp; y.use_adaptive_sampling = False
    y.max_bounces, y.diffuse_bounces, y.glossy_bounces, y.transmission_bounces, y.transparent_max_bounces = 4, 2, 2, 2, 16
    y.caustics_reflective = y.caustics_refractive = False
    y.sample_clamp_indirect = 4; y.seed = 7; y.use_animated_seed = False
    y.use_denoising = True; y.denoiser = 'OPENIMAGEDENOISE'; y.denoising_prefilter = 'FAST'; y.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    sc.view_settings.view_transform = 'AgX'
    return sc

def render(frame, path):
    """渲一帧。先写临时文件再改名，断了重跑不会留半张。返回秒数。"""
    sc = bpy.context.scene; os.makedirs(os.path.dirname(path), exist_ok=True)
    t = time.time(); f = math.floor(frame); sc.frame_set(f, subframe=frame - f); tmp = path[:-4] + '.tmp.png'
    sc.render.filepath = tmp; bpy.ops.render.render(write_still=True); os.replace(tmp, path)
    return time.time() - t
