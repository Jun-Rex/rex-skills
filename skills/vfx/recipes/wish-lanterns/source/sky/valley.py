"""雪夜山谷：雪地、林子、水、小屋、月光和天。和「收愿望」是同一个地方。"""
import math,os
import numpy as np, bpy
from mathutils import Vector,Matrix
import paths; D=paths.山谷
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
    c.device='CPU'; c.samples=采样; c.use_adaptive_sampling=True; c.adaptive_threshold=.02; c.adaptive_min_samples=min(6,采样)
    c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'
    c.max_bounces=5; c.diffuse_bounces=2; c.glossy_bounces=3; c.transmission_bounces=3; c.transparent_max_bounces=8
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
    a=2*math.pi*f/120
    for 名,r in (('大',.55),('小',1.1)):
        m.node_tree.nodes['相'+名].inputs[1].default_value=(0,0,r*math.cos(a)); m.node_tree.nodes['噪'+名].inputs['W'].default_value=r*math.sin(a)
def 建山谷():
    """雪地、树、水、小屋、月光和天。三段共用"""
    z=np.load(D+'/地形.npz'); 雪=雪料(); 网('山',*格(z['xs'],z['ys'],z['zs']),雪); tm=树料(); 场=bpy.context.scene
    def 林(名,族,sel):
        c=bpy.data.collections.new(名)
        for i in range(族[1]):
            q=np.load(D+f'/{族[0]}{i}.npz'); 网(f'{名}{i}',q['v'],q['f'],tm,True,c)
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
