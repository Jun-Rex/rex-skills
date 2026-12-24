# Blender 公共件：手（自己做蒙皮和关节）、材质、灯、渲染设置
import bpy,bmesh,numpy as np,math,sys,os
from mathutils import Matrix,Vector
from paths import *
def reset(w,h,spp,fov,th=2,alpha=True):
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.engine='CYCLES';c=s.cycles;c.device='CPU';c.samples=spp;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.use_adaptive_sampling=True;c.adaptive_threshold=.03;c.max_bounces=6;c.transparent_max_bounces=6;c.caustics_reflective=False;c.caustics_refractive=False;c.seed=1;c.sample_clamp_indirect=4
    s.render.threads_mode='FIXED';s.render.threads=th;s.render.resolution_x=w;s.render.resolution_y=h;s.render.film_transparent=alpha;s.view_settings.view_transform='Raw';s.render.image_settings.file_format='OPEN_EXR';s.render.image_settings.color_depth='32';s.render.image_settings.color_mode='RGBA';s.render.use_persistent_data=False
    W=bpy.data.worlds.new('w');s.world=W;W.use_nodes=True;W.node_tree.nodes['Background'].inputs[0].default_value=(0,0,0,1)
    ca=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',ca);s.collection.objects.link(co);s.camera=co;ca.sensor_fit='VERTICAL';ca.angle=math.radians(fov);ca.clip_start=.001;ca.clip_end=1e5
    return s,co
def world(col,st=1):
    n=bpy.context.scene.world.node_tree.nodes['Background'];n.inputs[0].default_value=(*col,1);n.inputs[1].default_value=st
def lookat(o,p,t,up=(0,0,1),roll=0):
    p,t=Vector(p),Vector(t);f=(t-p).normalized();r=f.cross(Vector(up)).normalized();u=r.cross(f);M=Matrix((r,u,-f)).transposed().to_4x4();M.translation=p;o.matrix_world=M@Matrix.Rotation(roll,4,'Z')
def mat(name,col,rough=.5,sss=0,coat=0,emit=None,es=1,metal=0,sheen=0,spec=.5,trans=0):
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];I=b.inputs;I['Base Color'].default_value=(*col,1);I['Roughness'].default_value=rough;I['Subsurface Weight'].default_value=sss;I['Subsurface Radius'].default_value=(1,.42,.25);I['Subsurface Scale'].default_value=.012;I['Coat Weight'].default_value=coat;I['Coat Roughness'].default_value=.3;I['Metallic'].default_value=metal;I['Sheen Weight'].default_value=sheen;I['Specular IOR Level'].default_value=spec;I['Transmission Weight'].default_value=trans
    if emit: I['Emission Color'].default_value=(*emit,1);I['Emission Strength'].default_value=es
    return m
def bump(m,scale,strength,dist=.001,detail=3,stretch=(1,1,1)):
    t=m.node_tree;b=t.nodes['Principled BSDF'];n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;c=t.nodes.new('ShaderNodeTexCoord');mp=t.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=stretch;t.links.new(c.outputs['Object'],mp.inputs[0]);t.links.new(mp.outputs[0],n.inputs['Vector']);u=t.nodes.new('ShaderNodeBump');u.inputs['Strength'].default_value=strength;u.inputs['Distance'].default_value=dist;t.links.new(n.outputs[0],u.inputs['Height']);t.links.new(u.outputs[0],b.inputs['Normal']);return m
def area(p,t,size,power,col=(1,1,1),sy=None):
    l=bpy.data.lights.new('a','AREA');l.energy=power;l.color=col;l.size=size
    if sy:l.shape='RECTANGLE';l.size_y=sy
    o=bpy.data.objects.new('a',l);bpy.context.scene.collection.objects.link(o);lookat(o,p,t,up=(0,.01,1) if abs(Vector(t)[0]-Vector(p)[0])+abs(Vector(t)[1]-Vector(p)[1])>1e-4 else (0,1,0));o.visible_camera=False;return o
def obj(name,vs,fs,m=None,smooth=True,sub=0):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(v) for v in vs],[],fs);me.update();o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if m:me.materials.append(m)
    if sub:q=o.modifiers.new('s','SUBSURF');q.levels=q.render_levels=sub
    return o
_c={}
def handrest():
    if _c:return _c
    bpy.ops.import_scene.gltf(filepath=S+'data/webxr/package/dist/profiles/generic-hand/right.glb')
    ar=[o for o in bpy.data.objects if o.type=='ARMATURE'][0];me=[o for o in bpy.data.objects if o.type=='MESH' and 'hand' in o.name][0]
    J={b.name:np.array(b.matrix_local.translation) for b in ar.data.bones}
    # 焊接重复点
    v=np.array([x.co for x in me.data.vertices]);key={};mp=[];uv=[]
    for i,p in enumerate(v):
        k=tuple(np.round(p*20000).astype(int))
        if k not in key:key[k]=len(uv);uv.append(i)
        mp.append(key[k])
    fs=[]
    for p in me.data.polygons:
        q=[];[q.append(mp[i]) for i in p.vertices if mp[i] not in q]
        if len(q)>2:fs.append(q)
    gn=[g.name for g in me.vertex_groups];W=np.zeros((len(uv),len(gn)))
    for a,i in enumerate(uv):
        for g in me.data.vertices[i].groups:W[a,g.group]=g.weight
    W/=W.sum(1,keepdims=True)
    for o in list(bpy.data.objects):
        if o.type in('ARMATURE','MESH') and (o in (ar,me) or o.name.startswith('Icosphere')):bpy.data.objects.remove(o)
    _c.update(J=J,v=v[uv],f=fs,W=W,g=gn);return _c
FN=['thumb','index-finger','middle-finger','ring-finger','pinky-finger'];SEG=['metacarpal','phalanx-proximal','phalanx-intermediate','phalanx-distal','tip']
def rot(ax,deg):return np.array(Matrix.Rotation(math.radians(deg),3,Vector(ax)))
def posed(pose):
    """pose: {finger:[(弯,张开,拧) x 每节]}，手掌朝 -x，指尖朝 -z，拇指侧 +y"""
    c=handrest();J=c['J'];X=np.zeros((len(c['g']),3,4));X[:,:,:3]=np.eye(3);tips={}
    for f in FN:
        seg=[s for s in SEG if f'{f}-{s}' in J];Rm=np.eye(3);t=np.zeros(3);A=pose.get(f,[])
        for k,s in enumerate(seg):
            n=f'{f}-{s}';p=J[n];a=A[k] if k<len(A) else (0,0,0)
            if f=='thumb':
                d=J['thumb-tip']-J['thumb-phalanx-proximal'];d/=np.linalg.norm(d);ax=np.cross(d,np.array([-1,0,-.15]));ax/=np.linalg.norm(ax);r=rot(ax,a[0])@rot((1,0,0),a[1])@rot(d,a[2])
            else: r=rot((0,-1,0),-a[0])@rot((1,0,0),a[1])@rot((0,0,1),a[2])
            pw=Rm@p+t;Rn=Rm@r;t=pw-Rn@p;Rm=Rn
            if n in c['g']:X[c['g'].index(n)]=np.c_[Rm,t]
            tips[n]=Rm@p+t
    v=np.einsum('vg,gij,vj->vi',c['W'],X,np.c_[c['v'],np.ones(len(c['v']))]);return v,c['f'],tips
def mkhand(name,pose,M,mirror=False,m=None,sub=2,fat=.0012):
    v,f,tips=posed(pose);
    if mirror:v=v*[-1,1,1];f=[q[::-1] for q in f];tips={k:p*[-1,1,1] for k,p in tips.items()}
    M=np.array(M);v=v@M[:3,:3].T+M[:3,3];tips={k:M[:3,:3]@p+M[:3,3] for k,p in tips.items()};o=obj(name,v,f,m,sub=0);sc=np.linalg.norm(M[:3,0])
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    for _ in range(2):bmesh.ops.smooth_vert(bm,verts=[x for x in bm.verts if not x.is_boundary],factor=.5,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    bm.normal_update()
    for x in bm.verts:x.co+=x.normal*fat*sc
    bm.to_mesh(o.data);bm.free();o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons));q=o.modifiers.new('s','SUBSURF');q.levels=q.render_levels=sub;return o,tips
def tube(name,pts,rad,m,n=48,folds=0,seed=0,sub=1,cap=True,ell=1.):
    pts=np.array(pts,float);vs=[];fs=[];rng=np.random.default_rng(seed);ph=rng.uniform(0,6.28,(4,));T=np.gradient(pts,axis=0);up=np.array([0,1.,0])
    for i,(p,t,r) in enumerate(zip(pts,T,rad)):
        t=t/np.linalg.norm(t);a=np.cross(t,up);a/=np.linalg.norm(a);b=np.cross(t,a)
        for k in range(n):
            th=2*np.pi*k/n;w=1+folds*(np.sin(3*th+i*.9+ph[0])*.5+np.sin(5*th-i*1.3+ph[1])*.3+np.sin(2*th+i*2.1+ph[2])*.5);vs.append(p+r*w*(a*np.cos(th)+b*np.sin(th)*ell))
    for i in range(len(pts)-1):
        for k in range(n):fs.append((i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k))
    return obj(name,vs,fs,m,sub=sub)
def exr(p):
    im=bpy.data.images.load(p);w,h=im.size;a=np.empty(w*h*4,np.float32);im.pixels.foreach_get(a);bpy.data.images.remove(im);return a.reshape(h,w,4)[::-1].copy()
def render(path):
    s=bpy.context.scene;s.render.filepath=path;bpy.ops.render.render(write_still=True)
