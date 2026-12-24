"""搭场景渲图。 python shot.py <视角> [宽 高 采样] ；视角见 VIEWS"""
import bpy, sys, os, math, time, numpy as np
from mathutils import Vector, Matrix
import geo, parts
HERE = os.path.dirname(os.path.abspath(__file__))
VIEWS = {   # 位姿, 相机, 看向, 焦距, 光圈, 输出, 灯光套
    'laptop':  ('home',   (30, -68, 37), (0.0, 1.0, 9.6), 44, .0, 'laptop', 'low'),
    'laptop_key': ('home', (15, -33, 19), (3.5, -2.5, 1.5), 48, .06, 'laptop_close', 'low'),
    'laptop_top': ('home', (6, -34, 40), (0, -2, 2), 50, .0, 'laptop_top', 'low'),
    'hover':   ('hover',  (33, -58, 57), (4.5, 8.5, 20.5), 28, .0, 'hover', 'mid'),
    'hover_in':('hover',  (24, -30, 25.0), (-6, 8, 21.5), 26, .05, 'hover_in', 'mid'),
    'rocket':  ('rocket', (22, -148, 24), (0, 0, 26.6), 46, .0, 'rocket', 'tall'),
    'rocket_close': ('rocket', (17, -44, 40), (0.3, 0, 32.0), 46, .06, 'rocket_close', 'tall'),
    'engine':  ('rocket', (15, -33, 9), (0, 0, 7.0), 45, .0, 'rocket_engine', 'tall'),
    'nose':    ('rocket', (10, -30, 52), (0, 0, 45.0), 50, .0, 'rocket_nose', 'tall'),
}
def look(o, at): o.rotation_euler = (Vector(at) - o.location).to_track_quat('-Z', 'Y').to_euler()
def area(sc, loc, at, sx, sy, e, col=(1, 1, 1), spread=180):
    l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = sx, sy; l.energy = e; l.color = col; l.spread = math.radians(spread)
    o = bpy.data.objects.new('a', l); o.location = loc; sc.collection.objects.link(o); look(o, at); return o

def setup(sc, res, spp):
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'
    sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('TH') or os.cpu_count() or 4); sc.render.resolution_x, sc.render.resolution_y = res
    c.samples = spp; c.use_adaptive_sampling = False; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 4; c.transmission_bounces = 4; c.transparent_max_bounces = 8
    c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'

def scene(pose, res=(960, 540), spp=12):
    bpy.ops.wm.read_factory_settings(use_empty=True); geo._mat.clear(); geo._mesh.clear()
    sc = bpy.context.scene; setup(sc, res, spp)
    P = parts.build_parts(); obs = []
    for p in P:
        o = bpy.data.objects.new('%04d_%s' % (p['id'], p['kind']), geo.get(p['mesh'])); o.matrix_world = Matrix(p[pose].tolist()); sc.collection.objects.link(o); obs.append(o)
    table(sc); return sc, P, obs

def table(sc):
    me = bpy.data.meshes.new('table'); X, Y0, Y1 = 170, -120, 70
    me.from_pydata([(-X, Y0, 0), (X, Y0, 0), (X, Y1, 0), (-X, Y1, 0)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new()
    for l, q in zip(uv.data, [(-X, Y0), (X, Y0), (X, Y1), (-X, Y1)]): l.uv = (q[0] / 80 + .13, q[1] / 80 + .36)
    m = bpy.data.materials.new('wood'); m.use_nodes = True; nt = m.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = geo._img('wood.png'); r = nt.nodes.new('ShaderNodeTexImage'); r.image = geo._img('wood_r.png', True)
    nt.links.new(t.outputs[0], b.inputs['Base Color']); nt.links.new(r.outputs[0], b.inputs['Roughness']); b.inputs['Specular IOR Level'].default_value = .35
    me.materials.append(m); o = bpy.data.objects.new('table', me); sc.collection.objects.link(o)
    # 背景幕：深灰蓝，中间一团光
    bm = bpy.data.meshes.new('bg'); bm.from_pydata([(-1600, 200, -120), (1600, 200, -120), (1600, 200, 330), (-1600, 200, 330)], [], [(0, 1, 2, 3)]); u = bm.uv_layers.new()
    for l, q in zip(u.data, [(0, 0), (1, 0), (1, 1), (0, 1)]): l.uv = q
    H, W = 128, 1024; y, x = np.mgrid[0:H, 0:W]; d = np.hypot((x / W - .5) * 3200 / 190, (y / H * 450 - 120 - 40) / 105); g = np.exp(-d ** 2)
    a = np.ones((H, W, 4), 'f'); a[..., :3] = np.array([.012, .015, .022]) + g[..., None] * np.array([.088, .100, .126]); im = bpy.data.images.new('bgi', W, H, float_buffer=True); im.pixels.foreach_set(a.ravel()); im.update()
    m = bpy.data.materials.new('bg'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e = nt.nodes.new('ShaderNodeEmission'); t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; q = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(t.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], q.inputs[0]); bm.materials.append(m); sc.collection.objects.link(bpy.data.objects.new('bg', bm))

def lights(sc, kind):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.045, .052, .065, 1)
    if kind == 'low':
        area(sc, (-60, -30, 66), (0, 0, 6), 70, 50, 78000, (1, .97, .93)); area(sc, (66, 6, 50), (0, 0, 8), 30, 60, 42000, (.84, .91, 1))
        area(sc, (0, 60, 60), (0, 0, 8), 90, 24, 30000, (1, .93, .85))
    elif kind == 'mid':
        area(sc, (-96, -14, 78), (0, 6, 22), 60, 60, 120000, (1, .97, .93)); area(sc, (86, 0, 60), (0, 6, 24), 40, 80, 70000, (.82, .9, 1))
        area(sc, (-60, 110, 96), (0, 0, 16), 130, 50, 80000, (1, .94, .88)); area(sc, (30, -90, 20), (0, 0, 18), 70, 30, 22000, (.9, .95, 1))
    else:
        # 金属柱靠长条灯立体：左边大柔光、右边冷色窄条、后面轮廓光
        area(sc, (-66, -56, 52), (0, 0, 27), 30, 74, 58000, (1, .965, .92)); area(sc, (70, -14, 50), (0, 0, 27), 16, 72, 34000, (.78, .88, 1))
        area(sc, (-60, 60, 62), (0, 0, 30), 18, 60, 40000, (1, .9, .8)); area(sc, (46, 74, 60), (0, 0, 30), 18, 60, 34000, (.85, .92, 1)); area(sc, (0, -20, 112), (0, 0, 20), 60, 50, 30000)

def pull(res=(960, 540), spp=14, out=None):
    """同一只喇叭圆盘被拉开的四步：只移动，不变形。"""
    bpy.ops.wm.read_factory_settings(use_empty=True); geo._mat.clear(); geo._mesh.clear(); sc = bpy.context.scene; setup(sc, res, spp); table(sc); lights(sc, 'low')
    for q, u in enumerate((0, .22, .6, 1)):
        for i in range(len(geo.BIG)):
            o = bpy.data.objects.new('r', geo.get('ringB%d' % i)); o.location = ((q - 1.5) * 10.6, 0, i * parts.NOSE_RISE * u); sc.collection.objects.link(o)
    cd = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cd); co.location = (0, -52, 27); look(co, (0, 0, 4.6)); cd.lens = 42; sc.collection.objects.link(co); sc.camera = co
    sc.render.filepath = out or os.path.join(HERE, 'pull.png'); bpy.ops.render.render(write_still=True); print('RENDER pull')

def render(view, res=(960, 540), spp=12, out=None, border=None):
    pose, cam, at, lens, fs, name, li = VIEWS[view]; sc, P, obs = scene(pose, res, spp); lights(sc, li)
    cd = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cd); co.location = cam; look(co, at); cd.lens = lens; sc.collection.objects.link(co); sc.camera = co
    if fs: cd.dof.use_dof = True; cd.dof.focus_distance = (Vector(at) - co.location).length; cd.dof.aperture_fstop = fs
    if border: r = sc.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = border
    sc.render.filepath = out or os.path.join(HERE, name + '.png'); t = time.time(); bpy.ops.render.render(write_still=True); print('RENDER', view, len(P), round(time.time() - t, 1), 's', flush=True)

if __name__ == '__main__':
    a = sys.argv[1:]; res = (int(a[1]), int(a[2])) if len(a) > 2 else (960, 540); spp = int(a[3]) if len(a) > 3 else 12
    b = tuple(float(x) for x in a[5].split(',')) if len(a) > 5 else None
    for v in a[0].split(','): pull(res, spp) if v == 'pull' else render(v, res, spp, a[4] if len(a) > 4 and a[4] != '-' else None, b)
