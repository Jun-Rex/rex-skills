# 捧球的两只手。球半径 r=1 个单位对应 RB 米；光照用自发光球代替地球
import sys;sys.path.insert(0,__file__.rsplit('/',1)[0]);from bl import *
RB=.066;CAM=10*RB
RELAX={'thumb':[(-16,0,0),(-6,0,0),(4,0,0)],'index-finger':[(0,0,0),(16,-3,0),(22,0,0),(12,0,0)],'middle-finger':[(0,0,0),(19,0,0),(24,0,0),(13,0,0)],'ring-finger':[(0,0,0),(22,2,0),(27,0,0),(14,0,0)],'pinky-finger':[(0,0,0),(25,6,0),(28,0,0),(15,0,0)]}
def skin():return mat('skin',my('手的肤色',(.80,.63,.52)),.42,sss=.25,coat=.12)
def cloth():return bump(mat('cloth',my('手的袖子',(.018,.024,.045)),.78,sheen=.35),900,.25,.0006,2)
def pair(rub=0.,close=0.,m=None,cl=None,gap=0.):
    """rub: -1..1 搓动错位；close:0..1 合拢；gap: 额外张开(米)"""
    out=[]
    for side in(0,1):
        sg=-1 if side==0 else 1
        # 画左边那只：手心朝 +x、指尖朝上、拇指在里侧。mesh 先绕 y 转 180 度
        B=Matrix.Rotation(math.pi,4,'Y')
        yaw=math.radians(-30)*(1);pit=math.radians(-13+ (10*rub if side==0 else -10*rub));rl=math.radians(9)
        off=Matrix.Translation((-(RB*1.60+gap)*(1-.42*close),.012+(-.030*rub if side==0 else .030*rub),-.014))
        M=off@Matrix.Rotation(rl,4,'Y')@Matrix.Rotation(pit,4,'X')@Matrix.Rotation(yaw,4,'Z')@B@Matrix.Translation((-.036,.012,.022))
        if side==1:
            F=Matrix.Diagonal((-1,1,1,1));M=F@M@F
        p={k:[(a*(1+.9*close),b,c) for a,b,c in v] for k,v in RELAX.items()}
        o,t=mkhand('h%d'%side,p,M,side==1,m);out.append((o,t))
        # 袖子：从手腕往下往外
        Mn=np.array(M);w=lambda q:(Mn@np.array([*(np.array(q)*([-1,1,1] if side==1 else [1,1,1])),1]))[:3]
        a=w((.0375,-.0085,.052));b=w((.040,-.009,.085));d=b-a;d/=np.linalg.norm(d);e=np.array([sg*.30,.25,-.92]);e/=np.linalg.norm(e)
        q=[a+d*.004,a-d*.004,a-d*.002,a+d*.012];r=[.028,.031,.0385,.0405];pos=a+d*.012;dr=d
        for i in range(9):
            dr=dr*.72+e*.28;dr/=np.linalg.norm(dr);pos=pos+dr*.026;q.append(pos.copy());r.append(.042+.0022*i)
        tube('s%d'%side,q,r,cl,folds=.028,seed=5+side,sub=2,ell=.86)
    return out
def lights(kind,k=1.):
    # 房间：很暗的蓝底，左后右后两条轮廓光，前上一点柔光
    world((.010,.013,.022),1)
    area((-.55,.55,.45),(0,0,-.03),.35,5.5,(.55,.70,1.));area((.60,.50,.30),(0,0,-.05),.35,4.2,(1.,.72,.50));area((0,-.75,.75),(0,0,0),.6,2.2,(1.,.93,.86))
    # 球的光
    me=bpy.data.meshes.new('b');bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=48,v_segments=24,radius=RB*.995);bm.to_mesh(me);bm.free();b=bpy.data.objects.new('ball',me);bpy.context.scene.collection.objects.link(b);m=bpy.data.materials.new('b');m.use_nodes=True;t=m.node_tree;t.nodes.clear();e=t.nodes.new('ShaderNodeEmission');o=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(e.outputs[0],o.inputs[0])
    if kind=='magma':e.inputs[0].default_value=(1.,.30,.055,1);e.inputs[1].default_value=9*k
    else:
        g=t.nodes.new('ShaderNodeNewGeometry');s=t.nodes.new('ShaderNodeSeparateXYZ');r=t.nodes.new('ShaderNodeValToRGB');mp=t.nodes.new('ShaderNodeMapRange');mp.inputs[1].default_value=-1;t.links.new(g.outputs['Normal'],s.inputs[0]);t.links.new(s.outputs[0],mp.inputs[0]);t.links.new(mp.outputs[0],r.inputs[0]);R=r.color_ramp;R.elements[0].position=.0;R.elements[0].color=(.42,.20,.07,1);R.elements[1].position=1;R.elements[1].color=(.55,1.15,2.1,1)
        q=R.elements.new(.52);q.color=(.20,.15,.13,1);q=R.elements.new(.72);q.color=(.22,.50,.95,1);t.links.new(r.outputs[0],e.inputs[0]);e.inputs[1].default_value=2.6*k
    me.materials.append(m);b.visible_camera=False;return b
def camera(co,fov,cy=500):
    off=math.atan((540-cy)/540*math.tan(math.radians(fov/2)));p=(0,-CAM*math.cos(math.radians(0)),0);lookat(co,p,(0,0,-CAM*math.tan(off)))
if __name__=='__main__':
    a=sys.argv[1:];kind,out,w,h,spp=a[0],a[1],int(a[2]),int(a[3]),int(a[4]);kw=dict(x.split('=') for x in a[5:]);fov=float(kw.get('fov',23.55));cy=float(kw.get('cy',500))
    s,co=reset(w,h,spp,fov,int(kw.get('th',2)));camera(co,fov,cy);pair(float(kw.get('rub',0)),float(kw.get('close',0)),skin(),cloth());lights(kind);render(out)
    np.save(out.replace('.exr','.npy'),exr(out).astype(np.float32))
