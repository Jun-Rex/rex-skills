"""所有镜头共用：建场景的小工具、渲一帧、存图。模型都在 models/ 里。"""
import sys, os, math
这里 = os.path.dirname(os.path.abspath(__file__))
for p in (这里 + "/models", 这里):
    if p not in sys.path: sys.path.insert(0, p)
import numpy as np, cv2, bpy
import bk, post
from bk import *            # clay glow mesh empty light link sky camera lin load
from mini import *          # MB bend place cloth building crane tree lamp bike gym world_mats
import timeline as T
cv2.setNumThreads(2)

def 清空():
    return bk.reset()

def 渲染设置(宽, 高, 线程=4, 采样=8, 反弹=2, 连用=True, 降噪="BALANCED", **_):
    s = bpy.context.scene; s.render.engine = "CYCLES"; c = s.cycles
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 宽, 高, 100
    c.device = "CPU"; c.samples = 采样; c.use_adaptive_sampling = False
    c.max_bounces = c.diffuse_bounces = 反弹; c.glossy_bounces = min(2, 反弹); c.transmission_bounces = 2; c.transparent_max_bounces = 6
    c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.denoising_prefilter = "FAST"; c.denoising_quality = 降噪
    c.sample_clamp_indirect = 4; c.sample_clamp_direct = 0; c.blur_glossy = 1; c.caustics_reflective = c.caustics_refractive = False
    c.seed = 3; c.use_light_tree = True                       # 种子固定，静止的地方不闪
    s.render.threads_mode = "FIXED"; s.render.threads = 线程; s.render.use_persistent_data = 连用
    s.view_settings.view_transform = "Standard"; s.render.film_transparent = True
    s.view_layers[0].use_pass_z = True
    im = s.render.image_settings
    try: im.media_type = "MULTI_LAYER_IMAGE"
    except Exception: pass
    im.file_format = "OPEN_EXR_MULTILAYER"; im.color_depth = "16"; im.exr_codec = "ZIPS"

def 渲动区(f, 框, 底, 临时):
    """底片加速：机位锁死的镜头，整幅只渲一次（底），每帧只渲会动的那一块贴回去，边上羽化几个像素。"""
    s = bpy.context.scene; h, w = 底[1]["深度"].shape
    x0, y0, x1, y1 = [min(1, max(0, v)) for v in 框]
    s.render.use_border = True; s.render.use_crop_to_border = False
    s.render.border_min_x, s.render.border_max_x = x0, x1; s.render.border_min_y, s.render.border_max_y = 1 - y1, 1 - y0
    try: 图, 层 = 渲一帧(f, 临时)
    finally: s.render.use_border = False
    k = max(4, round(14 * h / 1080)); X, Y = np.arange(w), np.arange(h)
    a, b, c, d = round(x0 * w) + 1, round(x1 * w) - 1, round(y0 * h) + 1, round(y1 * h) - 1
    边 = lambda q, lo, hi, n: np.minimum(np.clip((q - lo) / k, 0, 1) if lo > 1 else (q >= 0) * 1., np.clip((hi - q) / k, 0, 1) if hi < n - 2 else (q >= 0) * 1.)
    m = (边(X, a, b, w)[None] * 边(Y, c, d, h)[:, None]).astype(np.float32)
    图 = np.where(m[..., None] > 0, 底[0] * (1 - m[..., None]) + 图 * m[..., None], 底[0]); 硬 = m > .5
    return 图, {"深度": np.where(硬, 层["深度"], 底[1]["深度"]), "透明": np.where(m > 0, 底[1]["透明"] * (1 - m) + 层["透明"] * m, 底[1]["透明"])}

def 渲一帧(f, 临时="/tmp/nod.exr"):
    """返回 线性图 (高,宽,3)、层 {深度, 透明}。天空是透明的，由各镜头的 后期 垫上。"""
    s = bpy.context.scene; s.render.filepath = 临时
    bpy.ops.render.render(write_still=True)
    rgb, z, al = load(临时)
    return rgb, {"深度": z, "透明": al}

def 顶点(o):
    v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); return v.reshape(-1, 3)
def 设顶点(o, v):
    """每帧变形用。先用 顶点(o) 存好原样，再每帧从原样算，不要累加。"""
    o.data.vertices.foreach_set("co", np.asarray(v, np.float32).ravel()); o.data.update()

def 存(图, 路径, f=0):
    """图是 uint8 或 0~1 浮点，RGB。先写临时名再改名，中断不会留半张。"""
    if 图.dtype != np.uint8: 图 = (np.clip(图, 0, 1) * 255 + .5).astype(np.uint8)
    os.makedirs(os.path.dirname(路径), exist_ok=True)
    t = 路径[:-4] + f".{os.getpid()}.tmp.png"; cv2.imwrite(t, 图[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 3]); os.replace(t, 路径)

def 后期默认(f, 图, 层):
    return post.finish(post.tone(图), f)
