"""实物和光。近景（0–95 帧）一个场景，远景（96 帧以后）一个场景。
用法：python scene.py 帧号列表 宽 采样 底片夹     例：python scene.py 0,9,96-180:3 640 8 试看
已经渲好的帧会跳过，断了再敲一遍就接着渲。"""
import os,sys; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'common')]
import paths,sys,os,math,time,json
import numpy as np, bpy, bmesh
from mathutils import Vector,Matrix,Quaternion
from scipy.interpolate import PchipInterpolator,CubicSpline
import timeline as T
from turns import 排队
D=paths.工作+'/收愿望'
# ---------- 小工具
class 料:
    """节点材质，写短一点"""
    def __init__(s,名): s.m=bpy.data.materials.new(名); s.m.use_nodes=True; s.t=s.m.node_tree; s.t.nodes.clear(); s.o=s.n('OutputMaterial')
    def n(s,型,连={},**属):
        k=s.t.nodes.new('ShaderNode'+型)
        for a,b in 属.items(): setattr(k,a,b)
        for a,b in 连.items():
            if isinstance(b,bpy.types.NodeSocket): s.t.links.new(b,k.inputs[a])
            else: k.inputs[a].default_value=b
        return k
    def 算(s,op,a,b=0.,c=None):
        k=s.n('Math',operation=op)
        for i,v in enumerate((a,b,c)):
            if v is None: continue
            if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,k.inputs[i])
            else: k.inputs[i].default_value=v
        return k.outputs[0]
    def 混(s,f,a,b,op='MIX'):
        k=s.n('Mix',data_type='RGBA',blend_type=op); 
        for i,v in ((0,f),(6,a),(7,b)):
            if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,k.inputs[i])
            else: k.inputs[i].default_value=v
        return k.outputs[2]
    def 映(s,x,a,b,c=0.,d=1.,平=True):
        return s.n('MapRange',{0:x,1:a,2:b,3:c,4:d},interpolation_type='SMOOTHSTEP' if 平 else 'LINEAR',clamp=True).outputs[0]
    def 出(s,sh,disp=None):
        s.t.links.new(sh,s.o.inputs[0]); return s.m
def 网(名,v,f,m=None,滑=True,集=None):
    me=bpy.data.meshes.new(名); f=np.asarray(f,np.int32); v=np.asarray(v,np.float32)
    me.vertices.add(len(v)); me.vertices.foreach_set('co',v.ravel()); k=f.shape[1]
    me.loops.add(f.size); me.loops.foreach_set('vertex_index',f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,f.size,k,dtype=np.int32))
    me.polygons.foreach_set('use_smooth',np.full(len(f),滑)); me.update(calc_edges=True); me.validate()
    if m: me.materials.append(m)
    o=bpy.data.objects.new(名,me); (集 or bpy.context.scene.collection).objects.link(o); return o
def 格(xs,ys,zs):
    r,c=xs.shape; i=np.arange(r*c).reshape(r,c)
    return np.stack([xs,ys,zs],-1).reshape(-1,3),np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4)
def 灯光(名,型,能,色,位=(0,0,0),大=.05,只照=None):
    l=bpy.data.lights.new(名,型); l.energy=能; l.color=色
    if 型=='SUN': l.angle=大
    else: l.shadow_soft_size=大
    o=bpy.data.objects.new(名,l); o.location=位; bpy.context.scene.collection.objects.link(o)
    if 只照: o.light_linking.receiver_collection=只照
    return o
def 起(宽,采样):
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles
    c.device='CPU'; c.samples=采样; c.use_adaptive_sampling=True; c.adaptive_threshold=.05; c.adaptive_min_samples=min(4,采样)
    c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.denoising_prefilter='FAST'; c.denoising_quality='BALANCED'
    c.max_bounces=3; c.diffuse_bounces=2; c.glossy_bounces=2; c.transmission_bounces=2; c.transparent_max_bounces=6
    c.caustics_reflective=False; c.caustics_refractive=False; c.sample_clamp_indirect=4.; c.seed=5
    s.render.resolution_x=宽; s.render.resolution_y=宽*9//16; s.render.use_persistent_data=True; s.render.threads_mode='AUTO'
    s.view_layers[0].use_pass_z=True
    i=s.render.image_settings
    if hasattr(i,'media_type'): i.media_type='MULTI_LAYER_IMAGE'
    i.file_format='OPEN_EXR_MULTILAYER'; i.color_depth='32'; i.exr_codec='ZIP'
    ca=bpy.data.cameras.new('机'); ca.sensor_width=36; ca.clip_end=20000; ca.clip_start=.02; co=bpy.data.objects.new('机',ca); s.collection.objects.link(co); s.camera=co
    return s
def 天(强=1.):
    w=bpy.data.worlds.new('天'); bpy.context.scene.world=w; w.use_nodes=True; t=w.node_tree; n=t.nodes; l=t.links
    g=n.new('ShaderNodeTexCoord'); x=n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Generated'],x.inputs[0])
    r=n.new('ShaderNodeValToRGB'); l.new(x.outputs[2],r.inputs[0]); e=r.color_ramp; e.interpolation='EASE'
    e.elements[0].position=0.; e.elements[0].color=(.0085,.0135,.0225,1)
    e.elements[1].position=.75; e.elements[1].color=(.0006,.0011,.0024,1)
    for p,c in ((.09,(.0060,.0098,.0170,1)),(.22,(.0022,.0040,.0080,1))): k=e.elements.new(p); k.color=c
    l.new(r.outputs[0],n['Background'].inputs[0]); n['Background'].inputs[1].default_value=强
# ---------- 材质
def 雪料(近=False):
    m=料('雪'); g=m.n('NewGeometry'); nz=m.n('SeparateXYZ',{0:g.outputs['Normal']}).outputs[2]
    p=g.outputs['Position']
    a=m.n('TexNoise',{'Vector':p,'Scale':.035,'Detail':9.,'Roughness':.62}).outputs[0]
    陡=m.算('ADD',nz,m.算('MULTIPLY',m.算('SUBTRACT',a,.5),.42))
    岩=m.混(a,(.030,.034,.042,1),(.09,.095,.11,1)); 雪=(.80,.85,.93,1)
    远=m.映(m.n('SeparateXYZ',{0:p}).outputs[1],60.,300.)
    露=m.算('MULTIPLY',m.算('SUBTRACT',1.,m.映(陡,.70,.86)),远)
    色=m.混(露,雪,岩)
    b1=m.n('TexNoise',{'Vector':p,'Scale':2.2 if not 近 else 7.,'Detail':8.,'Roughness':.6}).outputs[0]
    b2=m.n('TexNoise',{'Vector':p,'Scale':.05,'Detail':10.,'Roughness':.65}).outputs[0]
    h=m.算('ADD',m.算('MULTIPLY',b1,.035 if not 近 else .02),m.算('MULTIPLY',m.算('MULTIPLY',b2,9.),远))
    if 近: h=m.算('ADD',h,m.算('MULTIPLY',m.n('TexNoise',{'Vector':p,'Scale':160.,'Detail':3.}).outputs[0],.0012))
    bu=m.n('Bump',{'Height':h,'Strength':.8,'Distance':1.})
    return m.出(m.n('BsdfPrincipled',{'Base Color':色,'Roughness':.75,'Specular IOR Level':.25,'Normal':bu.outputs[0]}).outputs[0])
def 树料():
    m=料('树'); g=m.n('NewGeometry'); nz=m.n('SeparateXYZ',{0:g.outputs['Normal']}).outputs[2]
    a=m.n('TexNoise',{'Vector':g.outputs['Position'],'Scale':3.,'Detail':5.}).outputs[0]
    k=m.映(m.算('ADD',nz,m.算('MULTIPLY',m.算('SUBTRACT',a,.5),1.1)),.12,.55)
    return m.出(m.n('BsdfDiffuse',{'Color':m.混(k,(.012,.017,.016,1),(.74,.80,.90,1))}).outputs[0])
def 纯料(名,色,糙=.6,镜=.3,**k): m=料(名); return m.出(m.n('BsdfPrincipled',{'Base Color':(*色,1),'Roughness':糙,'Specular IOR Level':镜,**k}).outputs[0])
def 水料():
    m=料('水'); p=m.n('NewGeometry').outputs['Position']; 组=[]
    for 名,比,拉 in (('大',.55,(1,1.9,1)),('小',2.6,(1,1.6,1))):
        v=m.n('VectorMath',{0:p,1:拉},operation='MULTIPLY').outputs[0]; ad=m.n('VectorMath',{0:v},operation='ADD'); ad.name='相'+名
        n=m.n('TexNoise',{'Vector':ad.outputs[0],'Scale':比,'Detail':3.},noise_dimensions='4D'); n.name='噪'+名; 组.append(n.outputs[0])
    h=m.算('ADD',m.算('MULTIPLY',组[0],.034),m.算('MULTIPLY',组[1],.0065))
    bu=m.n('Bump',{'Height':h,'Strength':1.,'Distance':1.})
    return m.出(m.n('BsdfPrincipled',{'Base Color':(.002,.004,.006,1),'Roughness':.06,'IOR':1.333,'Normal':bu.outputs[0]}).outputs[0])
def 摆水(m,f):
    """水纹走一个圈，120 帧回到原样"""
    a=2*math.pi*f/T.P
    for 名,r in (('大',.55),('小',1.1)):
        m.node_tree.nodes['相'+名].inputs[1].default_value=(0,0,r*math.cos(a)); m.node_tree.nodes['噪'+名].inputs['W'].default_value=r*math.sin(a)
def 纸料(近):
    """纸：透光为主，带一点反光；厚薄不匀，里面有长纤维"""
    m=料('纸'); o=m.n('TexCoord').outputs['Object']; z=m.n('SeparateXYZ',{0:o}).outputs[2]
    云=m.n('TexNoise',{'Vector':o,'Scale':7.,'Detail':7.,'Roughness':.62}).outputs[0]
    厚=m.映(云,.25,.78,.70,1.)
    if 近:
        import paper_lantern as 灯                                                # 用代码画的那张手工纸：几十万根丝压成的，横着绕灯一圈接得上
        图=m.n('TexImage',{'Vector':m.n('UVMap',uv_map='纸').outputs[0]},interpolation='Cubic'); 图.image=bpy.data.images.load(灯.造纸(1)); 图.image.colorspace_settings.name='Non-Color'
        丝=m.n('SeparateColor',{0:图.outputs[0]}).outputs[0]     # 1 倍厚存成 0.4
        厚=m.算('SUBTRACT',m.算('MULTIPLY',厚,1.04),m.算('MULTIPLY',m.算('SUBTRACT',丝,.4),1.15)); 厚=m.算('MINIMUM',m.算('MAXIMUM',厚,.12),1.)
    缝=m.n('Attribute',attribute_name='缝').outputs['Fac']; 厚=m.算('MULTIPLY',厚,m.算('SUBTRACT',1.,m.算('MULTIPLY',缝,.45)))
    c=m.混(厚,(.36,.17,.055,1),(.96,.79,.55,1))
    皱=m.n('TexNoise',{'Vector':o,'Scale':5.,'Detail':6.,'Roughness':.55,'Distortion':.25}).outputs[0]
    bu=m.n('Bump',{'Height':m.算('ADD',m.算('MULTIPLY',皱,.035),m.算('MULTIPLY',厚,.004)),'Strength':.7,'Distance':1.}).outputs[0]
    t=m.n('BsdfTranslucent',{'Color':c,'Normal':bu}).outputs[0]; d=m.n('BsdfDiffuse',{'Color':m.混(.5,c,(.85,.85,.85,1)),'Normal':bu}).outputs[0]
    x=m.n('MixShader',{0:.42,1:t,2:d}).outputs[0]
    y=m.n('MixShader',{0:.065,1:x,2:m.n('BsdfTransparent').outputs[0]}).outputs[0]
    return m.出(y)
def 焰料(名,强=1.):
    m=料(名); o=m.n('TexCoord').outputs['Generated']; z=m.n('SeparateXYZ',{0:o}).outputs[2]
    fw=m.n('LayerWeight',{'Blend':.35}).outputs['Facing']
    r=m.n('ValToRGB',{0:z}); e=r.color_ramp; e.elements[0].color=(.10,.22,1.,1); e.elements[0].position=.02; e.elements[1].color=(1.,.30,.05,1); e.elements[1].position=1.
    for p,c in ((.14,(.9,.42,.14,1)),(.35,(1.,.62,.24,1)),(.65,(1.,.50,.13,1))): k=e.elements.new(p); k.color=c
    亮=m.n('ValToRGB',{0:z}); e2=亮.color_ramp; e2.elements[0].color=(.10,)*3+(1,); e2.elements[1].color=(.25,)*3+(1,); k=e2.elements.new(.38); k.color=(1,1,1,1)
    em=m.n('Emission',{'Color':r.outputs[0],'Strength':m.算('MULTIPLY',亮.outputs[0],强)}); em.name='光'
    边=m.映(fw,.25,.92,0.,1.)
    return m.出(m.n('MixShader',{0:边,1:em.outputs[0],2:m.n('BsdfTransparent').outputs[0]}).outputs[0])
# ---------- 灯
_轮=CubicSpline([0,.10,.30,.52,.70,.84,.93,.985,1.0],[.235,.262,.318,.368,.388,.352,.262,.105,.002])
def 灯壳(名,m,细=(168,110),集=None):
    na,nz=细; u=np.linspace(0,1,nz); z=np.sin(u*np.pi/2)**.9; z[0]=0; a=np.linspace(0,2*np.pi,na,endpoint=False)
    A_,Z=np.meshgrid(a,z); R=np.maximum(_轮(Z),.002); s=np.abs(np.cos(2*A_)); 缝=np.clip((s-.985)/.015,0,1)          # 四道糊缝
    鼓=1+.020*(1-s**6)-.012; 皱=.010*np.sin(7*A_+5*np.sin(4*Z)+2)*np.sin(3+9*Z)+.006*np.sin(13*A_-11*Z)+.005*np.sin(23*A_+17*Z+np.sin(5*A_))
    R=R*鼓*(1+皱*np.clip(1.15-Z,.15,1)*np.clip(Z*6,.1,1)); v=np.stack([R*np.cos(A_),R*np.sin(A_),Z],-1).reshape(-1,3)
    i=np.arange(na*nz).reshape(nz,na); f=np.stack([i[:-1],np.roll(i[:-1],-1,1),np.roll(i[1:],-1,1),i[1:]],-1).reshape(-1,4)
    o=网(名,v,f,m,集=集); uv=o.data.uv_layers.new(name='纸'); 角=np.tile([0,1,1,0],len(f))+np.repeat(np.tile(np.arange(na),nz-1),4)   # 绕一圈正好用一张纸宽
    uv.data.foreach_set('uv',np.stack([角/na,z[(f//na)].ravel()*1.05],1).ravel().astype(np.float32)); at=o.data.attributes.new('缝','FLOAT','POINT'); at.data.foreach_set('value',(缝*np.ones_like(Z)).ravel().astype(np.float32))
    o.visible_shadow=False; return o
def 圈(名,r,粗,m,z=0.,父=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=粗,major_segments=96,minor_segments=10,location=(0,0,z)); o=bpy.context.object; o.name=名
    o.data.materials.append(m); [setattr(p,'use_smooth',True) for p in o.data.polygons]; o.parent=父; return o
def 杆(名,p,q,r0,r1,m,父=None,段=14):
    p,q=Vector(p),Vector(q); d=q-p; e=d.orthogonal().normalized(); g=d.normalized().cross(e); v=[];f=[]
    for c,r in ((p,r0),(q,r1)): v+=[c+(e*math.cos(k*2*math.pi/段)+g*math.sin(k*2*math.pi/段))*r for k in range(段)]
    f=[(k,(k+1)%段,段+(k+1)%段,段+k) for k in range(段)]; o=网(名,[tuple(x) for x in v],f,m); o.parent=父; return o
def 焰(名,m,高,粗,父=None):
    """火苗：水滴形，顶点每帧重摆"""
    na,nz=28,30; u=np.linspace(0,1,nz); r=np.sin(np.pi*u**.62)**.9*(1-u**2.2*.25); r[0]=r[-1]=.01
    a=np.linspace(0,2*np.pi,na,endpoint=False); v=np.stack([r[:,None]*np.cos(a)[None]*粗,r[:,None]*np.sin(a)[None]*粗,np.repeat(u[:,None]*高,na,1)],-1).reshape(-1,3)
    i=np.arange(na*nz).reshape(nz,na); f=np.stack([i[:-1],np.roll(i[:-1],-1,1),np.roll(i[1:],-1,1),i[1:]],-1).reshape(-1,4)
    o=网(名,v,f,m); o['底']=0; o.parent=父; o.visible_shadow=False; o.visible_diffuse=False; return o,v.copy()
def 摆焰(o,v0,f,量=1.,相=0.,快=1):
    """往上越飘越歪，120 帧一圈"""
    w=2*np.pi*f/T.P*快; H=v0[:,2].max(); t=v0[:,2]/H; v=v0.copy(); 摇=H*.16*t**1.7
    v[:,0]+=摇*(np.sin(6*w-3*t+相)+.6*np.sin(13*w-5*t+1+相)); v[:,1]+=摇*(np.cos(5*w-3*t+相)+.5*np.sin(16*w-4*t+2)); v[:,2]*=1+.10*np.sin(9*w+相)*t+.06*np.sin(19*w)*t
    v[:,:2]*=(1+.07*np.sin(11*w-6*t+相))[:,None]; o.data.vertices.foreach_set('co',(v*量).ravel().astype(np.float32)); o.data.update()
def 立(o,cam):
    M=Matrix([[*cam['R'][i],cam['pos'][i]] for i in range(3)]+[[0,0,0,1]]); o.matrix_world=M; o.data.lens=cam['lens']
# ---------- 远景
def 建山谷():
    """雪地、树、水、小屋、月光和天。三段共用"""
    z=np.load(paths.山谷+'/地形.npz'); 雪=雪料(); 网('山',*格(z['xs'],z['ys'],z['zs']),雪); tm=树料(); 场=bpy.context.scene
    def 林(名,族,sel):
        c=bpy.data.collections.new(名)
        for i in range(族[1]):
            q=np.load(paths.山谷+f'/{族[0]}{i}.npz'); 网(f'{名}{i}',q['v'],q['f'],tm,True,c)
        t=z['树'][sel]; o=网(名+'点',t[:,:3],np.zeros((0,4),int)); me=o.data
        for k,j in (('大',3),('转',4)): me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',t[:,j])
        me.attributes.new('号','INT','POINT').data.foreach_set('value',(t[:,5].astype(np.int32)%族[1]))
        g=bpy.data.node_groups.new(名,'GeometryNodeTree'); g.interface.new_socket('几何',in_out='INPUT',socket_type='NodeSocketGeometry'); g.interface.new_socket('几何',in_out='OUTPUT',socket_type='NodeSocketGeometry')
        N=g.nodes; L=g.links; i=N.new('NodeGroupInput'); u=N.new('NodeGroupOutput'); p=N.new('GeometryNodeInstanceOnPoints'); ci=N.new('GeometryNodeCollectionInfo')
        ci.inputs[0].default_value=c; ci.inputs['Separate Children'].default_value=True; ci.inputs['Reset Children'].default_value=True
        def 取(k,型): a=N.new('GeometryNodeInputNamedAttribute'); a.data_type=型; a.inputs[0].default_value=k; return a.outputs[0]
        xyz=N.new('ShaderNodeCombineXYZ'); L.new(取('转','FLOAT'),xyz.inputs[2]); L.new(i.outputs[0],p.inputs['Points']); L.new(ci.outputs[0],p.inputs['Instance']); p.inputs['Pick Instance'].default_value=True
        L.new(取('号','INT'),p.inputs['Instance Index']); L.new(xyz.outputs[0],p.inputs['Rotation']); L.new(取('大','FLOAT'),p.inputs['Scale']); L.new(p.outputs[0],u.inputs[0])
        o.modifiers.new('林','NODES').node_group=g
    ty=z['树'][:,1]; 林('近林',('树',5),ty<260); 林('远林',('远树',3),ty>=260)
    # 水
    wm=水料(); 网('水',[(-400,-190,0),(400,-190,0),(400,1500,0),(-400,1500,0)],[(0,1,2,3)],wm)
    # 小屋，屋顶压着厚雪，没有灯
    木=纯料('木',(.018,.014,.012),.9); 白=纯料('厚雪',(.8,.85,.93),.8)
    def 屋(x,y,转,大):
        i=np.argmin((z['xs']-x)**2+(z['ys']-y)**2); g=z['zs'].ravel()[i]-.25; M=Matrix.Translation((x,y,g))@Matrix.Rotation(转,4,'Z')@Matrix.Scale(大,4)
        w,d,h,p=2.6,3.6,2.3,1.9
        v=[(-w,-d,0),(w,-d,0),(w,d,0),(-w,d,0),(-w,-d,h),(w,-d,h),(w,d,h),(-w,d,h),(0,-d,h+p),(0,d,h+p)]
        me=bpy.data.meshes.new('屋'); me.from_pydata(v,[],[(0,1,5,8,4),(2,3,7,9,6),(1,2,6,5),(3,0,4,7),(4,8,9,7),(5,6,9,8)]); me.materials.append(木); o=bpy.data.objects.new('屋',me); 场.collection.objects.link(o); o.matrix_world=M
        # 屋顶的雪：一张鼓起来的厚被子
        n=26; xs=np.linspace(-1.22,1.22,n); ys=np.linspace(-1.12,1.12,n); X,Y=np.meshgrid(xs*w,ys*d); ab=np.abs(X)/w; 顶=h+p*(1-ab)+.02
        圆=np.sqrt(np.clip(1-np.abs(xs/1.23)**8,0,1))[None]*np.sqrt(np.clip(1-np.abs(ys/1.13)**8,0,1))[:,None]
        Z=np.minimum(顶,h+p-.16+0*顶)+.52*圆+.05*np.sin(X*2.1+Y*1.3); s,f=格(X,Y,Z); s2,_=格(X,Y,顶-.05); k=len(s)
        o2=网('屋雪',np.concatenate([s,s2]),np.concatenate([f,f[:,::-1]+k]),白); o2.matrix_world=M
        o3=网('烟囱',[(x_,y_,z_) for z_ in (h,h+p+.9) for x_,y_ in ((.9,.6),(1.5,.6),(1.5,1.2),(.9,1.2))],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],木,False); o3.matrix_world=M
    屋(21,17,.5,1.); 屋(31,27,-.35,.8)
    月=灯光('月','SUN',.085,(.52,.70,1.),大=.06); 月.rotation_euler=Vector((-.80,.42,.36)).to_track_quat('Z','Y').to_euler(); 天()
    return wm,z
def 建远景():
    wm,z=建山谷(); 场=bpy.context.scene
    # 岸边的人：一件拖到地的斗篷、一顶风帽，只看得见背影
    暗=纯料('斗篷',(.035,.032,.034),.8); n=40; a=np.linspace(0,2*np.pi,n,endpoint=False)
    zz=np.array([0,.1,.5,.9,1.2,1.34,1.42,1.5,1.6,1.70,1.76,1.78]); rr=np.array([.36,.35,.29,.245,.215,.16,.125,.135,.14,.115,.06,.002]); t=np.linspace(0,1.78,60); R=PchipInterpolator(zz,rr)(t)
    A_,Z=np.meshgrid(a,t); RR=R[:,None]*(1+.05*np.sin(5*A_+2*Z)*np.clip(1.2-Z,0,1)); v=np.stack([RR*np.cos(A_),.8*RR*np.sin(A_),Z],-1).reshape(-1,3)
    i=np.arange(n*60).reshape(60,n); f=np.stack([i[:-1],np.roll(i[:-1],-1,1),np.roll(i[1:],-1,1),i[1:]],-1).reshape(-1,4)
    人=网('人',v,f,暗); 人.location=(-.55,.9,.66); 
    # 灯
    只纸=bpy.data.collections.new('只照纸'); 只外=bpy.data.collections.new('只照外')
    壳=灯壳('灯',纸料(False)); 只纸.objects.link(壳)
    for o in 场.collection.objects:
        if o.type=='MESH' and o is not 壳: 只外.objects.link(o)
    for c in bpy.data.collections:
        if c.name in ('近林','远林'):
            for o in c.objects: 只外.objects.link(o)
    竹=纯料('竹',(.25,.16,.08),.6); 圈('底圈',.236,.008,竹,0,壳); em=焰料('灯焰',9.); fo,v0=焰('灯焰',em,.24,.055,壳); fo.location=(0,0,.03)
    里=灯光('里光','POINT',1.,(1.,.40,.095),大=.05,只照=只纸); 里.parent=壳; 里.location=(0,0,.13)
    外=灯光('外光','POINT',1.,(1.,.46,.15),大=.25,只照=只外)
    柴焰,v1=焰('柴焰',焰料('柴焰料',30.),.17,.05); 柴光=灯光('柴光','POINT',1.,(1.,.50,.18),大=.04)
    壳.scale=(T.灯高远,)*3
    def 摆(f):
        立(场.camera,T.机位(f)); l=T.灯(f); 摆水(wm,f); 亮=l['火']>0
        for o in (壳,fo,里,外): o.hide_render=not 亮
        for o in 壳.children: o.hide_render=not 亮
        柴=l['柴']>0
        for o in (柴焰,柴光): o.hide_render=not 柴
        if 亮:
            壳.location=l['p']; 壳.rotation_euler=(l['倾'][0],l['倾'][1],.4); 摆焰(fo,v0,f)
            里.data.energy=15*l['火']; 外.location=l['p']+np.array([0,0,.35]); 外.data.energy=210*l['火']
        if 柴:
            柴焰.location=l['p']+np.array([.12,-.15,.15]); 摆焰(柴焰,v1,f,1.5*l['柴']**.5,1.,1); 柴光.location=柴焰.location+Vector((0,0,.05)); 柴光.data.energy=330*l['柴']
    return 摆
def 帧表(s):
    r=[]
    for x in s.split(','):
        if '-' in x: a,b=x.split('-'); b,k=(b.split(':')+['1'])[:2]; r+=range(int(a),int(b)+1,int(k))
        else: r.append(int(x))
    return r
def 渲(帧,宽,采样,夹):
    out=f'{D}/底片/{夹}'; os.makedirs(out,exist_ok=True); 帧=[f for f in 帧 if not os.path.exists(f'{out}/{f:04d}.exr')]
    for 组,sel in (('远',[f for f in 帧 if T.段(f)!='B']),('近',[f for f in 帧 if T.段(f)=='B'])):
        if not sel: continue
        if 组=='近' and not os.path.exists(paths.工作+'/手.npz'): import hand; hand.取()          # 取手会清空场景，要赶在搭场景前面
        s=起(宽,采样)
        if 组=='远': 摆=建远景()
        else:
            import closeup as 近景; 摆=近景.建()
        for f in sel:
            摆(f); s.render.filepath=f'{out}/tmp{f:04d}.exr'
            with 排队(): t=time.time(); bpy.ops.render.render(write_still=True)
            os.rename(s.render.filepath,f'{out}/{f:04d}.exr'); print('渲',f,宽,采样,round(time.time()-t,1),flush=True)
if __name__=='__main__': 渲(帧表(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),sys.argv[4])
