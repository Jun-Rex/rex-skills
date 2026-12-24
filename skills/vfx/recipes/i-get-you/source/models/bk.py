"""Blender 小工具：网格、陶土/漆面材质、天空、相机、渲染出 EXR（颜色+深度）。"""
import bpy, numpy as np, math, os, sys, time
def lin(h):
    h=h.lstrip('#'); c=np.array([int(h[i:i+2],16)/255 for i in (0,2,4)])
    return tuple(float(x) for x in np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4))
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); return bpy.context.scene
_m={}
def clay(name,col=None,rough=.55,bump=.25,scale=60.,mottle=.12,coat=0.,sss=0.,spec=.4,vcol=False,metal=0.,backs=False):
    """手作材质：底色 + 大块颜料深浅 + 细小手工起伏。vcol=True 时底色读顶点色 Col。"""
    if name in bpy.data.materials: return bpy.data.materials[name]
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; L=nt.links
    b=N['Principled BSDF']; b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    b.inputs['Specular IOR Level'].default_value=spec
    if coat: b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.25
    if sss:
        b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Radius'].default_value=(1,.35,.2); b.inputs['Subsurface Scale'].default_value=.02
    tc=N.new('ShaderNodeTexCoord'); 
    if vcol: a=N.new('ShaderNodeVertexColor'); a.layer_name='Col'; src=a.outputs['Color']
    else: a=N.new('ShaderNodeRGB'); a.outputs[0].default_value=(*col,1); src=a.outputs[0]
    if mottle:
        n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale*.12; n.inputs['Detail'].default_value=3; L.new(tc.outputs['Object'],n.inputs['Vector'])
        mr=N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value=.3; mr.inputs['From Max'].default_value=.7; mr.inputs['To Min'].default_value=1-mottle*1.6; mr.inputs['To Max'].default_value=1+mottle
        L.new(n.outputs[0],mr.inputs[0])
        mx=N.new('ShaderNodeVectorMath'); mx.operation='SCALE'; L.new(src,mx.inputs[0]); L.new(mr.outputs[0],mx.inputs['Scale']); src=mx.outputs[0]
    L.new(src,b.inputs['Base Color'])
    if bump:
        n2=N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=scale; n2.inputs['Detail'].default_value=2; L.new(tc.outputs['Object'],n2.inputs['Vector'])
        bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.6/scale; L.new(n2.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal'])
    return m
def glow(name,col,e):
    """窗灯：看得见的发光面，不参与直接光采样（省噪点），真正照明另打灯。"""
    if name in bpy.data.materials: return bpy.data.materials[name]
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    em=nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value=(*col,1); em.inputs[1].default_value=e
    o=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0],o.inputs[0])
    m.cycles.emission_sampling='NONE'; return m
def mesh(name,P,F,mats,col=None,midx=None,smooth=True,parent=None):
    me=bpy.data.meshes.new(name); P=np.asarray(P,np.float32); 
    if isinstance(F,np.ndarray):
        n,k=F.shape; me.vertices.add(len(P)); me.vertices.foreach_set('co',P.ravel()); me.loops.add(n*k); me.loops.foreach_set('vertex_index',F.astype(np.int32).ravel())
        me.polygons.add(n); me.polygons.foreach_set('loop_start',np.arange(0,n*k,k,dtype=np.int32)); 
    else: me.from_pydata(P.tolist(),[],F)
    for m in (mats if isinstance(mats,(list,tuple)) else [mats]): me.materials.append(m)
    if midx is not None: me.polygons.foreach_set('material_index',np.asarray(midx,np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth',np.full(len(me.polygons),smooth))
    if col is not None:
        a=me.color_attributes.new('Col','FLOAT_COLOR','POINT'); a.data.foreach_set('color',np.c_[col,np.ones(len(col))].astype(np.float32).ravel())
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    if parent: o.parent=parent
    return o
def empty(name,loc=(0,0,0),rot=(0,0,0),scale=1,parent=None):
    o=bpy.data.objects.new(name,None); bpy.context.scene.collection.objects.link(o); o.location=loc; o.rotation_euler=[math.radians(a) for a in rot]; o.scale=(scale,)*3
    if parent: o.parent=parent
    return o
def light(kind,loc,target,e,col,size=.5,spot=60,blend=.6,vis=False):
    l=bpy.data.lights.new('L',kind); l.energy=e; l.color=col
    if kind=='AREA': l.size=size
    elif kind=='SUN': l.angle=math.radians(size)
    else: l.shadow_soft_size=size
    if kind=='SPOT': l.spot_size=math.radians(spot); l.spot_blend=blend
    o=bpy.data.objects.new('L',l); bpy.context.scene.collection.objects.link(o); o.location=loc
    from mathutils import Vector
    o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=vis; o.visible_glossy=True
    return o
def link(o,objs,name):
    """这盏灯只照这几样东西。"""
    c=bpy.data.collections.new(name)
    for x in objs: c.objects.link(x)
    o.light_linking.receiver_collection=c
def sky(stops,az_col=None,strength=1.,sun_dir=None,sun_col=(1,.4,.12),sun_amt=1.,camera_only_stops=None):
    """按仰角的渐变天空 + 落日方向的一团余晖。stops: [(sin仰角, rgb)]"""
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; nt=w.node_tree; N=nt.nodes; L=nt.links
    bg=N['Background']; bg.inputs[1].default_value=strength
    tc=N.new('ShaderNodeTexCoord'); sx=N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'],sx.inputs[0])
    mr=N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value=-.1; mr.inputs['From Max'].default_value=.9; L.new(sx.outputs['Z'],mr.inputs[0])
    cr=N.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation='B_SPLINE'; L.new(mr.outputs[0],cr.inputs[0]); e=cr.color_ramp.elements
    while len(e)<len(stops): e.new(.5)
    for i,(p,c) in enumerate(stops): e[i].position=(p+.1)/1.; e[i].color=(*c,1)
    out=cr.outputs[0]
    if sun_dir is not None:
        d=N.new('ShaderNodeVectorMath'); d.operation='DOT_PRODUCT'; sd=np.array(sun_dir,float); sd/=np.linalg.norm(sd); d.inputs[1].default_value=sd; L.new(tc.outputs['Generated'],d.inputs[0])
        p=N.new('ShaderNodeMapRange'); p.inputs['From Min'].default_value=.55; p.inputs['From Max'].default_value=1.; p.interpolation_type='SMOOTHERSTEP'; L.new(d.outputs['Value'],p.inputs[0])
        z=N.new('ShaderNodeMapRange'); z.inputs['From Min'].default_value=.42; z.inputs['From Max'].default_value=-.02; z.interpolation_type='SMOOTHERSTEP'; L.new(sx.outputs['Z'],z.inputs[0])
        mu=N.new('ShaderNodeMath'); mu.operation='MULTIPLY'; L.new(p.outputs[0],mu.inputs[0]); L.new(z.outputs[0],mu.inputs[1])
        sc=N.new('ShaderNodeVectorMath'); sc.operation='SCALE'; sc.inputs[0].default_value=tuple(np.array(sun_col)*sun_amt); L.new(mu.outputs[0],sc.inputs['Scale'])
        ad=N.new('ShaderNodeVectorMath'); L.new(out,ad.inputs[0]); L.new(sc.outputs[0],ad.inputs[1]); out=ad.outputs[0]
    L.new(out,bg.inputs[0]); w.cycles.sampling_method='MANUAL'; w.cycles.sample_map_resolution=256
    return w
def camera(loc,target,lens,shift_y=0.,roll=0):
    from mathutils import Vector
    c=bpy.data.cameras.new('c'); c.lens=lens; c.shift_y=shift_y; c.clip_end=5000; c.clip_start=.05
    o=bpy.data.objects.new('c',c); bpy.context.scene.collection.objects.link(o); o.location=loc
    o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); bpy.context.scene.camera=o; return o
def render(path,w=640,h=360,spp=8,bounces=2,threads=2,denoise=True):
    s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles; s.render.resolution_x=w; s.render.resolution_y=h; s.render.resolution_percentage=100
    c.device='CPU'; c.samples=spp; c.use_adaptive_sampling=False; c.max_bounces=bounces; c.diffuse_bounces=bounces; c.glossy_bounces=min(2,bounces); c.transmission_bounces=2; c.transparent_max_bounces=6
    c.use_denoising=denoise; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.denoising_prefilter='FAST'; c.denoising_quality='BALANCED'
    c.sample_clamp_indirect=4; c.sample_clamp_direct=0; c.blur_glossy=1; c.caustics_reflective=False; c.caustics_refractive=False; c.seed=3
    c.use_light_tree=True; c.debug_use_spatial_splits=False
    s.render.threads_mode='FIXED'; s.render.threads=threads; s.render.use_persistent_data=False
    s.view_settings.view_transform='Raw' if False else 'Standard'
    s.view_layers[0].use_pass_z=True; s.render.film_transparent=True
    im=s.render.image_settings
    try: im.media_type='MULTI_LAYER_IMAGE'
    except Exception: pass
    im.file_format='OPEN_EXR_MULTILAYER'; im.color_depth='16'; im.exr_codec='ZIP'
    s.render.filepath=path; t=time.time(); bpy.ops.render.render(write_still=True); t=time.time()-t; print('RENDER',path,round(t,1),'s',flush=True); return t
def load(path):
    import OpenEXR
    with OpenEXR.File(path) as f:
        rgb=z=None
        for p in f.parts:
            for n,c in p.channels.items():
                if 'Combined' in n: rgb=c.pixels
                elif 'Depth' in n or n in 'ZV': z=c.pixels
        if rgb is None: raise RuntimeError(path)
        al=np.clip(np.array(rgb[...,3],np.float32),0,1); rgb=np.array(rgb[...,:3],np.float32); z=np.array(z,np.float32)
        if z.ndim==3: z=z[...,0]
    return rgb,z,al
