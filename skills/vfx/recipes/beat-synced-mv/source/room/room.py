"""房间：同一张桌子、同一扇窗、同一束午后的光，1998 和 2026 两个样子。
命令行  python room.py --era 1998 --frames 0-172 --out 目录 --scale 100 --spp 8     已有的帧跳过，断了接着渲
        python room.py --export                                                      写工作文件夹里的 镜头.json
当模块用
  import room; R = room.build('2026')            # 建好整个场景，R.sc 场景、R.cam 相机
  R.at(拍)                                       # 摆好这一拍的相机、按钮、指示灯、屏幕光
  R.big('路径.png', 亮度=1.0, 光=(r,g,b), 光强=6)  # 大屏贴一张图；光 是图的平均颜色，用来照亮屋子
  R.old((r,g,b), 瓦)                             # 老电脑屏幕的光（只照亮键盘桌面，自己不可见）
  R.render(文件, 宽, 采样)
"""
import sys, os, json, math, time, argparse
D = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [D, os.path.dirname(D)]
import bpy, numpy as np
from math import radians as rad, sin, cos, pi, exp
from mathutils import Vector
import beat as B
import room_textures as T, room_props as Q
from room_camera import *
from room_props import M, srgb, box, obj, pydata, boxes, loft, rr, tube, cyl, img, empty

SUN = Vector((1, .68, -.560)).normalized()                                  # 午后低低的太阳，从左前方斜下来
WY, WZ = (-1.98, -.10), (.99, 2.42); LX = -1.5; WALL = .45                  # 窗洞、左墙、后墙
LOOK = {'1998': dict(sun=12.5, suncol=(1, .71, .41), sky=32, skycol=(.76, .85, 1), fill=.62, fillcol=(.66, .72, .84), exp=.30, bounce=14),
        '2026': dict(sun=10.5, suncol=(1, .75, .48), sky=32, skycol=(.74, .85, 1), fill=.56, fillcol=(.68, .73, .84), exp=.22, bounce=14)}

def lamp(name, kind, e, col, loc=(0, 0, 0), aim=None, size=None, par=None, **k):
    l = bpy.data.lights.new(name, kind); l.energy = e; l.color = col; o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.parent = par; o.location = loc; o.visible_camera = False
    if aim is not None: o.rotation_euler = Vector(aim).to_track_quat('-Z', 'Y').to_euler()
    if size: l.shape = 'RECTANGLE'; l.size, l.size_y = size
    for a, v in k.items(): setattr(l if hasattr(l, a) else o, a, v)
    return o
def quad(name, pts, mat, uv=None): return obj(name, pydata(name, pts, [(0, 1, 2, 3)], uv), mat, wn=False, sharp=None)

def shell(era):
    """墙、窗、窗帘、地、天花板"""
    old = era == '1998'; pl = img('灰泥', T.plaster()); w = M('墙', '#EFE6D2', .85, .25); z = w.xyz(w.co())[2]; pv = w.tex(pl, w.co(scale=(.8, .8, .8))); 
    # 贴图用 (x+y, z) 铺，前后左右墙都不拉丝
    cv = w.n('CombineXYZ'); xs = w.xyz(w.co()); w.ln(w.math('ADD', xs[0], xs[1]), cv.inputs[0]); w.ln(xs[2], cv.inputs[1]); pv = w.tex(pl, cv.outputs[0]); f = w.rng(pv, .36, .64)
    if old:                                                                  # 上白下绿的老墙裙，一道深绿的线
        up = w.mixc(f, '#E9DEC4', '#F3EAD5'); dn = w.mixc(f, '#8FB59A', '#A3C5A9'); ln = 1.335; c = w.mixc(w.rng(z, ln - .0012, ln + .0012), dn, up); band = w.math('LESS_THAN', w.math('ABSOLUTE', w.math('SUBTRACT', z, ln)), .008); w.color(w.mixc(band, c, '#3F7A5C')); w.rough(w.rng(z, ln - .001, ln + .001, .38, .85))
    else: w.color(w.mixc(f, '#EDE3D3', '#F4ECDF'))
    w.bump(pv, .004 if old else .0022, .6); W = w.m; t = .16
    quad('后墙', [(LX, WALL, 0), (2.6, WALL, 0), (2.6, WALL, 2.75), (LX, WALL, 2.75)], W)
    y0, y1, z0, z1 = *WY, *WZ; obj('左墙', boxes([((LX - t / 2, (y1 + WALL) / 2, 1.375), (t, WALL - y1, 2.75)), ((LX - t / 2, (-4.6 + y0) / 2, 1.375), (t, 4.6 + y0, 2.75)), ((LX - t / 2, (y0 + y1) / 2, z0 / 2), (t, y1 - y0, z0)), ((LX - t / 2, (y0 + y1) / 2, (z1 + 2.75) / 2), (t, y1 - y0, 2.75 - z1))], 0), W, wn=False)
    quad('右墙', [(2.6, WALL, 0), (2.6, -4.6, 0), (2.6, -4.6, 2.75), (2.6, WALL, 2.75)], W); quad('顶', [(LX, WALL, 2.75), (2.6, WALL, 2.75), (2.6, -4.6, 2.75), (LX, -4.6, 2.75)], M('顶', '#EDE8DC', .9, .2).m)
    fl = M('地', '#7A4B2A' if old else '#A67B52', .45, .4); quad('地', [(LX, -4.6, 0), (2.6, -4.6, 0), (2.6, WALL, 0), (LX, WALL, 0)], fl.m); box('踢脚', (.55, WALL - .008, .05), (4.1, .016, .10), M('踢脚', '#5E3B22' if old else '#F0EBE0', .5).m, .003, 2)
    # 窗框：两扇对开 + 上面一排气窗
    fm = M('窗框', '#7FA58C' if old else '#F2EFE8', .42, .45).m; fx = LX - .085; it = []; q = .052; mid = (y0 + y1) / 2; tr = z1 - .42; th = (y1 - y0) / 3; m1, m2 = y0 + th, y1 - th
    it += [((fx, y, (z0 + z1) / 2), (.055, q, z1 - z0)) for y in (y0 + q / 2, m1, m2, y1 - q / 2)] + [((fx, mid, z), (.055, y1 - y0, q)) for z in (z0 + q / 2, tr, z1 - q / 2)]
    for a, b in ((y0 + q, m1 - q / 2), (m1 + q / 2, m2 - q / 2), (m2 + q / 2, y1 - q)): it += [((fx + .012, (a + b) / 2, z), (.034, b - a, .030)) for z in (z0 + q + .015, tr - q / 2 - .015)] + [((fx + .012, y, (z0 + tr) / 2), (.034, .030, tr - z0 - q)) for y in (a + .015, b - .015)] + [((fx + .010, (a + b) / 2, z0 + (tr - z0) * .53), (.022, b - a, .020))]
    obj('窗框', boxes(it, .003, 2), fm); box('窗台', (LX + .02, mid, z0 - .014), (.24, y1 - y0 + .12, .028), M('窗台', '#D9CDB4' if old else '#F2EFE8', .4).m, .005, 3)
    # 窗外：过曝的午后，隐约有一片绿
    o = M('窗外', '#000000', 1, 0); g = o.rng(o.noise(1.1, 3), .42, .62); hz = o.rng(o.xyz(o.co())[2], 1.0, 1.9); c = o.mixc(hz, o.mixc(g, '#D9C98A', '#A9C07E')[0:0] if False else o.mixc(g, '#E8D69A', '#B9CF92'), '#FFF1D0'); o.ln(c, o.p.inputs['Emission Color']); o.set('Emission Strength', 5.0); o.m.cycles.emission_sampling = 'NONE'
    e = quad('窗外', [(LX - 1.4, -4.4, -.5), (LX - 1.4, 3.2, -.5), (LX - 1.4, 3.2, 4.2), (LX - 1.4, -4.4, 4.2)], o.m); e.visible_shadow = e.visible_diffuse = False
    # 窗帘：打褶的布，拉到两边，透一点光
    cl = M('窗帘', '#F0E6D0', .9, .15); tx = cl.tex(img('帘布', T.cloth98() if old else T.linen()), cl.co('UV')); cl.color(tx); tl = cl.n('BsdfTranslucent'); cl.ln(tx, tl.inputs[0]); mx = cl.n('MixShader'); mx.inputs[0].default_value = .48; cl.ln(cl.p.outputs[0], mx.inputs[1]); cl.ln(tl.outputs[0], mx.inputs[2]); cl.ln(mx.outputs[0], cl.nt.nodes['Material Output'].inputs[0]); rs = np.random.RandomState(6)
    for k, (a, b, nf) in enumerate(((-.20, .34, 7.0), (-2.42, -1.86, 8))):
        nu, nv = 150, 46; u = np.linspace(0, 1, nu); ph = rs.uniform(0, 6); V, UV = [], []
        for i in range(nv + 1):
            tv = i / nv; zz = .60 + (2.55 - .60) * tv; amp = .030 * (1 - .35 * tv) + .004; pin = 1 - .13 * exp(-((tv - .36) / .16) ** 2)     # 中间用带子轻轻拢一下
            y = (a + b) / 2 + (u - .5) * (b - a) * pin; s = 2 * pi * nf * (u + .012 * np.sin(5 * u + ph + tv * 1.5)); x = -1.405 + amp * (np.sin(s) + .28 * np.sin(2 * s + ph + 1.3 * tv) + .25 * np.sin(.5 * s + 2 * tv)); V.append(np.c_[x, y + .008 * np.cos(s), np.full(nu, zz)]); UV.append(np.c_[u * (b - a) * 4.2, np.full(nu, tv * 3.6)])
        F = [(i * nu + j, i * nu + j + 1, (i + 1) * nu + j + 1, (i + 1) * nu + j) for i in range(nv) for j in range(nu - 1)]; obj('窗帘', pydata('窗帘', np.concatenate(V), F, np.concatenate(UV)), cl.m, wn=False, sharp=None)
    rod = cyl('帘杆', (-1.40, -1.04, 2.565), .012, 3.0, M('帘杆', '#5C3A20' if old else '#2B2B2D', .35).m); rod.rotation_euler = (pi / 2, 0, 0)

def desk():
    a, bp = T.wood(); im, bi = img('木纹', a), img('木纹凹凸', (bp - bp.min()) / (bp.max() - bp.min()), True); W = M('木桌', '#A5652F', .34, .5, coat=.35, coatr=.13); uv = W.co('UV'); mp = W.n('Mapping'); mp.inputs['Scale'].default_value = (1 / 1.84, 1 / .76, 1); W.ln(uv, mp.inputs[0]); c = W.tex(im, mp.outputs[0]); W.color(c); W.bump(W.tex(bi, mp.outputs[0]), .0006, .35); W.rough(W.rng(W.noise(9, 3), .3, .7, .28, .44)); m = W.m; h = .034
    prof = [(.35, -h), (.35, -.003), (.347, 0), (-.334, 0)] + [(-.334 - .016 * sin(t), -.016 + .016 * cos(t)) for t in np.linspace(.3, pi / 2, 5)] + [(-.350, -.022), (-.346, -.030), (-.338, -h)]
    V, UV, F = [], [], []; n = len(prof); s = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(prof), axis=0).T))]
    for x in (-.9, -.897, .897, .9):
        k = 1 if abs(x) < .899 else 0
        for (y, z), q in zip(prof, s): V.append((x, y * (1 if k else .9965), TOP + z - (0 if k else (.0025 if z > -.02 else -.0025)))); UV.append((x + .92, y + .38 + (z if y < -.33 else 0)))
    for i in range(3): F += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    F += [tuple(range(n))[::-1], tuple(range(3 * n, 4 * n))]; obj('桌面', pydata('桌面', V, F, UV), m)
    def plank(name, c, s, vert=False, r=.003, off=.1, vo=None):
        me = boxes([(c, s)], r, 2, name); l = me.uv_layers.new(name='uv')
        for lp in me.loops: v = me.vertices[lp.vertex_index].co; l.data[lp.index].uv = (v.z + off, v.x + v.y + off * 3) if vert else (v.x + .95 + off, v.z + v.y + (off * 2 if vo is None else vo))
        return obj(name, me, m)
    z = TOP - h; plank('抽屉梁', (0, -.302, z - .008), (1.70, .020, .016)); plank('抽屉下梁', (0, -.302, z - .150), (1.70, .020, .020)); plank('背板', (0, .32, z - .08), (1.7, .018, .16)); BR = M('铜', '#C79A4B', .28, .5, metal=.95).m
    for i in range(3): x = (i - 1) * .562; plank('抽屉', (x, -.304, z - .078), (.548, .022, .118), r=.005, off=(.62, .40, -.60)[i], vo=(.02, .16, .27)[i]); cyl('拉手座', (x, -.317, z - .078), .013, .004, BR, None, .001, 'y', 28); cyl('拉手', (x, -.330, z - .078), .0115, .020, BR, None, .006, 'y', 32)
    for x in (-.281, .281): plank('抽屉隔', (x, -.292, z - .078), (.030, .012, .124), True)
    for x in (-.845, .845):
        for y in (-.300, .305): plank('腿', (x, y, (z - .001) / 2), (.052, .050, z - .001), True, .005, .2 + abs(x + y) % .3)
    for x in (-.845, .845): plank('侧板', (x, 0, z - .08), (.020, .60, .16), False)

def shelf(era):
    old = era == '1998'; W = M('架板', '#8A5B34' if old else '#B98654', .5, .4); W.color(W.mixc(W.rng(W.noise(14, 3, W.co(scale=(.25, 4, 4))), .3, .7), '#7A4C29' if old else '#A87446', '#98683C' if old else '#C2935F')); z = 1.545; box('架板', (.70, WALL - .085, z), (.86, .17, .022), W.m, .003, 3); BR = M('托架', '#2E2A26', .45, .5, metal=.6).m
    for x in (.36, 1.04): box('托架', (x, WALL - .080, z - .017), (.018, .150, .012), BR, .002, 2); box('托架2', (x, WALL - .008, z - .065), (.018, .012, .110), BR, .002, 2)
    t = z + .011
    if old: e = Q.books(.32, WALL - .095, t, [(.030, .205, .14, '#8E3B32', 0), (.022, .190, .13, '#D8A441', 0), (.036, .215, .15, '#2F5B7C', 0), (.018, .185, .13, '#C9BFA5', 0), (.026, .200, .14, '#4C7A55', 0), (.030, .180, .13, '#B65A3A', 0), (.020, .210, .14, '#3C4668', 9)]); Q.clock(.735, WALL - .10, t); Q.books(.92, WALL - .095, t, [(.040, .160, .13, '#6A4A6E', 0), (.024, .175, .13, '#D9CDAF', 0), (.030, .168, .13, '#386E72', 0)], 5)
    else: Q.books(.32, WALL - .095, t, [(.030, .205, .14, '#9A5A4E', 0), (.022, .190, .13, '#D6B26A', 0), (.036, .215, .15, '#4C7290', 0), (.018, .185, .13, '#D8D0BC', 0), (.026, .200, .14, '#6C9072', 0), (.040, .225, .15, '#E9E6DF', 0), (.034, .220, .15, '#2B2E36', 0), (.020, .210, .14, '#E0713F', 9)]); Q.clock(.79, WALL - .10, t)

class Room:
    def __init__(s, era):
        s.era = era = str(era); bpy.ops.wm.read_factory_settings(use_empty=True); s.sc = sc = bpy.context.scene; L = LOOK[era]; old = era == '1998'
        shell(era); desk(); shelf(era)
        s.pc = Q.old_pc(era, PC98 if old else PC26); Q.plant(-.655 if old else -.745, .13 if old else .17, era); Q.mug(-.475, -.06, -50, 1. if old else 1.35); C = M('鼠标线', '#CFC6AE', .5).m
        if old:
            Q.kb98(-.005, -.232, 0); Q.pad98(.395, -.205, -6); Q.mouse(.385, -.195, 188 + 4, '1998'); tube('鼠标尾线', [(.395, -.135, TOP + .012), (.402, -.105, TOP + .006), (.440, -.05, TOP + .0035), (.400, .05, TOP + .0035), (.415, .17, TOP + .0035), (.33, .33, TOP + .004)], .0022, C)
            Q.speaker(-.315, .045, 8, True); Q.speaker(.330, .060, -8, False); tube('音箱线', [(-.31, .10, TOP + .04), (-.31, .17, TOP + .01), (-.27, .26, TOP + .004), (-.2, .33, TOP + .004)], .002, M('黑线2', '#2B2926', .5).m)
            Q.floppy(-.375, -.215, 0, 14, '#2D4F93', '#E8B23C'); Q.floppy(-.392, -.222, .0036, 31, '#26262A', '#D8503C'); Q.floppy(-.520, -.245, 0, -22, '#B9402F', '#5AA0C8')
            bk = empty('本子', .690, -.05, TOP, -9); box('本子皮', (0, 0, .0065), (.186, .258, .013), M('本子皮', '#33527A', .6, .35).m, .0015, 2, bk); box('本子页', (.0015, -.0015, .0065), (.184, .257, .0100), M('纸', '#EFE6CF', .85, .2).m, 0, 1, bk); b2 = empty('本子2', .685, -.045, TOP + .013, 5); box('本子皮2', (0, 0, .005), (.148, .210, .010), M('本子皮2', '#B4472F', .6, .35).m, .0015, 2, b2); box('本子页2', (.0015, -.0015, .005), (.146, .209, .0076), M('纸2', '#F2EBD8', .85, .2).m, 0, 1, b2); s.pencil(.66, -.06, TOP + .0265, 38)
        else:
            Q.kb26(-.265, -.205, 3); Q.mouse(.455, -.235, 184, '2026'); s.scr = Q.monitor26(); tube('屏线', [(.02, .262, .95), (.02, .30, .85), (.05, .315, TOP + .03), (.12, .33, TOP + .004), (.2, .345, TOP + .003)], .003, M('线26', '#E3E3E3', .5).m)
            bk = empty('本子', -.62, -.17, TOP, 12); box('本子皮', (0, 0, .006), (.150, .212, .012), M('本子皮', '#23262E', .6, .35).m, .003, 3, bk); box('本子页', (.0015, -.0012, .006), (.1485, .2115, .0092), M('纸', '#F4EFE4', .85, .2).m, 0, 1, bk); s.pencil(-.625, -.17, TOP + .0125, 62)
        # ---- 光 ----
        su = lamp('太阳', 'SUN', L['sun'], L['suncol'], aim=SUN); su.data.angle = rad(.8); s.sun = su; s._bigw = 0.
        s.sky = lamp('天光', 'AREA', L['sky'], L['skycol'], (LX + .03, sum(WY) / 2, sum(WZ) / 2), (1, .12, -.12), (WY[1] - WY[0], WZ[1] - WZ[0])); s.sky.data.spread = rad(150); s.sky.visible_glossy = False
        s.bounce = lamp('墙上弹回来的光', 'AREA', L['bounce'], (1, .80, .58), (2.3, -1.2, 1.1), (-1, .45, .05), (2.4, 1.6)); s.bounce.visible_glossy = False
        # 「燃」用的两盏：从桌子后面、左右两边往后墙上刷，左金右蓝
        s.warm = lamp('墙暖', 'AREA', 0, (1, .46, .14), (-.95, .05, .60), (.25, .75, 1.0), (.9, .20)); s.cool = lamp('墙冷', 'AREA', 0, (.16, .36, 1), (1.25, -.10, .62), (-.18, .85, 1.0), (.9, .20)); s.warm.visible_glossy = s.cool.visible_glossy = False; s.warm.hide_render = s.cool.hide_render = True
        # 只在反光里看得见的两扇窗：玻璃、釉面、小水獭身上那道漂亮的窗户光
        for k, (y, x, e) in enumerate(((-2.75, LX + .02, 7.0),)):
            r = M('反光窗', '#000000', 1, 0, em='#FFEFD2', ems=e); r.m.cycles.emission_sampling = 'NONE'; pts, F = [], []
            for a in range(2):
                for b in range(3): i = len(pts); y0 = y + (a - 1) * .58; z0 = 1.02 + b * .46; pts += [(x, y0, z0), (x, y0 + .53, z0), (x, y0 + .53, z0 + .41), (x, y0, z0 + .41)]; F.append((i, i + 1, i + 2, i + 3))
            o = obj('反光窗', pydata('反光窗', pts, F), r.m, wn=False, sharp=None); o.visible_camera = o.visible_diffuse = o.visible_shadow = False
        w = bpy.data.worlds.new('天'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; lp = nt.nodes.new('ShaderNodeLightPath'); g = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(g.outputs['Generated'], sp.inputs[0]); rp = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(sp.outputs[2], rp.inputs[0]); rp.inputs[1].default_value, rp.inputs[2].default_value = -.5, .7; mg = nt.nodes.new('ShaderNodeMix'); mg.data_type = 'RGBA'; nt.links.new(rp.outputs[0], mg.inputs[0]); mg.inputs[6].default_value = (.055, .038, .028, 1); mg.inputs[7].default_value = (.30, .27, .24, 1); mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(lp.outputs['Is Glossy Ray'], mx.inputs[0]); mx.inputs[6].default_value = (*(np.array(L['fillcol']) * L['fill']), 1); nt.links.new(mg.outputs[2], mx.inputs[7]); nt.links.new(mx.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = 1.; s.fillsock = mx.inputs[6]; s.fill0 = np.array(L['fillcol']) * L['fill']
        # 老屏幕的光：贴着玻璃外面，朝外照，自己看不见
        s.oldlamp = lamp('老屏光', 'AREA', 0, (.6, .75, 1), (0, GLASS[1] - .004, GLASS[2]), (0, -1, 0), (SCR['w'] * .96, SCR['h'] * .96), s.pc['root'])
        if not old: s.biglamp = lamp('大屏光', 'AREA', 0, (.8, .9, 1), (BIG['c'][0], BIG['c'][1] - .006, BIG['c'][2]), (0, -1, 0), (BIG['w'], BIG['h'])); s.biglamp.visible_glossy = False
        for m in bpy.data.materials: m.cycles.emission_sampling = 'NONE'      # 小灯不当光源采样，省时间也少噪点
        cd = bpy.data.cameras.new('相机'); s.cam = bpy.data.objects.new('相机', cd); sc.collection.objects.link(s.cam); sc.camera = s.cam; cd.sensor_width = SENSOR; cd.dof.use_dof = True; cd.dof.aperture_blades = 7; cd.clip_start = .01
        r = sc.render; r.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .06; cy.adaptive_min_samples = 4; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_quality = 'BALANCED'; cy.denoising_prefilter = 'ACCURATE'; cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; cy.max_bounces = 5; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transmission_bounces = 2; cy.transparent_max_bounces = 4; cy.caustics_reflective = cy.caustics_refractive = False; cy.sample_clamp_indirect = 2.5; cy.sample_clamp_direct = 12; cy.blur_glossy = 1.; cy.use_fast_gi = True; cy.fast_gi_method = 'REPLACE'; cy.ao_bounces_render = 1; w.light_settings.distance = 1.6; w.light_settings.ao_factor = 1.; cy.use_light_tree = False; cy.seed = 7
        r.use_persistent_data = True; r.threads_mode = 'FIXED'; r.threads = os.cpu_count() or 4; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = L['exp']; r.image_settings.file_format = 'PNG'; r.image_settings.compression = 20
    def pencil(s, x, y, z, rot):
        R = empty('铅笔', x, y, z + .0036, rot); c = cyl('笔杆', (0, 0, 0), .0036, .150, M('笔杆', '#E0A12E', .35, .5, coat=.4).m, R, .0004, 'z', 6); c.rotation_euler = (0, pi / 2, 0); V, F = Q.lathe([(.0036, 0), (.0010, .013)], 12); t = obj('笔木', pydata('笔木', V, F), M('笔木', '#DDB98A', .8).m, R, loc=(.075, 0, 0), rot=(0, 90, 0)); V, F = Q.lathe([(.0010, .013), (.0001, .0175)], 12); obj('笔芯', pydata('笔芯', V, F), M('笔芯', '#2A2A2C', .4).m, R, loc=(.075, 0, 0), rot=(0, 90, 0)); e = cyl('橡皮', (-.080, 0, 0), .0036, .010, M('橡皮', '#D77F78', .8).m, R, .001, 'z', 16); e.rotation_euler = (0, pi / 2, 0); e = cyl('箍', (-.0725, 0, 0), .0038, .008, M('箍', '#C9C2A8', .3, metal=.9).m, R, .0004, 'z', 16); e.rotation_euler = (0, pi / 2, 0)
    # ---------------- 每帧 ----------------
    def old(s, col, watt): s.oldlamp.data.energy = watt; s.oldlamp.data.color = col[:3]; s.oldlamp.hide_render = watt <= 0
    def big(s, path=None, 亮度=1., 光=(.85, .92, 1), 光强=5.):
        """path=None 就是一块纯色（光 这个颜色）；给图就贴图。光、光强 是照到屋子里的平均颜色和瓦数"""
        q = s.scr
        if path:
            if getattr(s, '_im', None) and s._im.name in bpy.data.images: s._im.filepath = os.path.abspath(path); s._im.reload()
            else: s._im = bpy.data.images.load(os.path.abspath(path))
            q['tex'].image = s._im
        q['mix'].default_value = 1. if path else 0.; q['flat'].default_value = (*光[:3], 1); q['strength'].default_value = 亮度; s._bigw = 光强; s.biglamp.data.energy = 光强; s.biglamp.data.color = 光[:3]; s.biglamp.hide_render = 光强 <= 0
    def 燃(s, k):
        """0–1 灯光总控：窗光更金更强，大屏的光更强，后墙多一层左暖右冷的光，整间屋亮满。要在 big() 之后调（会乘上大屏的光强）"""
        k = max(0., min(1., float(k))); L = LOOK[s.era]; m = lambda a, b: tuple(x * (1 - k) + y * k for x, y in zip(a, b))
        s.sun.data.energy = L['sun'] * (1 + .60 * k); s.sun.data.color = m(L['suncol'], (1, .60, .24)); s.sky.data.energy = L['sky'] * (1 - .30 * k); s.bounce.data.energy = L['bounce'] * (1 + .8 * k); s.fill(1 - .35 * k)
        s.warm.data.energy = 26 * k; s.cool.data.energy = 21 * k; s.warm.hide_render = s.cool.hide_render = k < .002
        if s.era == '2026': s.biglamp.data.energy = s._bigw * (1 + 1.1 * k)
    def fill(s, k=1., col=None): v = np.array(col) if col is not None else s.fill0; s.fillsock.default_value = (*(v * k), 1)
    def look(s, c):
        o = s.cam; o.matrix_world = __import__('mathutils').Matrix(matrix(c).tolist()); d = o.data; d.lens = c['lens']; d.dof.focus_distance = max(.05, c['focus']); d.dof.aperture_fstop = c['fstop']
    def at(s, b, cam_too=True):
        """这一拍该是什么样。返回相机"""
        E = B.EV; hit = lambda q, k: 0 if b < q else exp(-(b - q) * k); on = lambda q, w=.1: ss(q, q + w, b); led = s.pc['leds']; fl = lambda k: .5 + .5 * math.sin(b * k) * math.sin(b * k * .37 + 1.3)
        if s.era == '1998':
            q = E['s1.开机']; press = ss(q - .45, q, b) * (1 - ss(q + .12, q + .55, b)); s.pc['power'].location.y = s.pc['power']['静止'] + .0036 * press; p = on(q, .05); a = E['s1.亮屏']; led['电源'].default_value = 7 * p; led['屏'].default_value = 7 * p; led['硬盘'].default_value = 8 * p * (fl(31) > .55 and b < 14); led['光驱'].default_value = 7 * p * (q + .3 < b < q + 1.6); led['软驱'].default_value = 7 * p * (q + 1.8 < b < q + 3.0)
            w = 0 if b < a else 9. * hit(a + .12, 2.4) * ss(a, a + .12, b) + 2.4 * ss(a, a + 1.0, b) * (1 + .02 * math.sin(b * 50)); s.old((.62, .78, 1), w)
        else:
            a = E['s8.自亮']; off = E['s8.关']; p = on(a, .05) * (1 - on(off, .1)); led['电源'].default_value = 7 * p; led['屏'].default_value = 7 * p; led['硬盘'].default_value = 8 * p * (fl(31) > .5); led['光驱'].default_value = led['软驱'].default_value = 0; s.old((.62, .78, 1), p * (7. * hit(a + .1, 2.4) + 2.6 * ss(a, a + 1, b)))
            s.big(None, .9, (.80, .89, 1), 5.); s.燃(ss(E['s7.开工'], E['s7.满屋'] + .4, b) * .55 + ss(E['s7.高潮'] - .3, E['s7.高潮'] + .4, b) * .45 - .55 * ss(E['s8.拉开'] + 2, E['s8.自亮'], b))
        c = cam(b)
        if cam_too: s.look(c)
        return c
    def render(s, path, width=1920, spp=8):
        r = s.sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = width, round(width * 9 / 16), 100; s.sc.cycles.samples = spp; tmp = os.path.abspath(path)[:-4] + '.正在写.png'; r.filepath = tmp; bpy.ops.render.render(write_still=True); os.replace(tmp, path)
def build(era): return Room(era)

def frames_of(t):
    o = []
    for x in t.split(','): a, _, b = x.partition('-'); a = int(a); b, _, st = b.partition(':'); o += list(range(a, int(b or a) + 1, int(st or 1)))
    return o
def export_cam(frames=None, path=os.path.join(B.WORK, '镜头.json')):
    """每帧相机的 4×4 世界矩阵（一行一行存）、竖直视场角、对焦，加两个年代老屏幕玻璃的弧面网格。世界 z 朝上，相机朝自己的 -Z 看，three.js 直接能用"""
    f7 = B.frame(21, 1); frames = frames or list(range(0, B.frame(5, 1) + 1)) + list(range(f7, B.TOTAL)); R6 = lambda a, n=6: [round(float(x), n) for x in np.ravel(a)]; out = dict(说明='世界 z 朝上，单位米。帧[号].m 是相机 4×4 世界矩阵，按行存；fovy 竖直视场角（度）；玻璃的 v 是顶点 xyz，uv 0–1 且 v 朝上，f 是三角面；圆角 是屏幕圆角占屏宽的比例', bpm=B.BPM, fps=B.FPS, 帧={}, 玻璃={}, 大屏=dict(中心=BIG['c'], 宽=BIG['w'], 高=BIG['h']), 圆角=SCR['r'] / SCR['w'], 坐处=list(SEAT), 落点=list(LAND))
    for f in frames: b = B.at(f); c = cam(b); out['帧'][str(f)] = dict(b=round(b, 4), m=R6(matrix(c)), fovy=round(fovy(c), 5), lens=round(c['lens'], 4), focus=round(c['focus'], 4), fstop=round(c['fstop'], 3))
    for e in ('1998', '2026'): v, uv, F = glass_mesh(e); out['玻璃'][e] = dict(v=R6(v), uv=R6(uv), f=F.ravel().tolist())
    json.dump(out, open(path + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); os.replace(path + '.tmp', path); print('写好', path, len(frames), '帧', os.path.getsize(path) // 1024, 'KB')

if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--era', default='1998'); a.add_argument('--frames'); a.add_argument('--out', default='.'); a.add_argument('--scale', type=int, default=100); a.add_argument('--spp', type=int, default=8); a.add_argument('--export', action='store_true'); a = a.parse_args()
    if a.export: export_cam(); sys.exit()
    os.makedirs(a.out, exist_ok=True); todo = [f for f in frames_of(a.frames) if not os.path.exists(f'{a.out}/f{f:04d}.png')]; print('要渲', len(todo), '帧')
    if todo:
        t = time.time(); R = build(a.era)
        print('建好', round(time.time() - t, 1), '秒', '面数', sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'), flush=True)
        for f in todo: t = time.time(); R.at(B.at(f)); R.render(f'{a.out}/f{f:04d}.png', round(1920 * a.scale / 100), a.spp); print('帧', f, round(time.time() - t, 2), '秒', flush=True)
