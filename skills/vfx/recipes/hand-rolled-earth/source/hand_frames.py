# 捧球的双手，逐帧。hand_frames.py 起 止 [th spp w h 步 目录]。只渲 0-204 和 760-804，中间手跟着镜头放大出画
import sys;sys.path.insert(0,__file__.rsplit('/',1)[0]);import hands;from hands import *;from timeline import *
from scipy.interpolate import PchipInterpolator as PC
_k=[(-20,0)]
for a,b in RUB:_k+=[(a-9,0),(a-1,-.62),(a+10,1.),(a+17,.82),(a+27,-.12),(a+32,0)]
_k=sorted({int(x):y for x,y in _k}.items());_k+=[(900,0)];_rub=PC(*zip(*_k))
def ez(x):x=float(np.clip(x,0,1));return x*x*x*(x*(6*x-15)+10)
def close(f):return 1-ez((f-3)/(OPEN[1]+6)) if f<300 else ez((f-CLOSE[0]-3)/(CLOSE[1]-CLOSE[0]-8))
def size(f):return 1-.42*close(f)
def hole(f):return .15+.85*ez((f-19)/24) if f<300 else 1-.85*ez((f-776)/22)   # 光团阶段手不被球挖空
def rub(f):return float(_rub(f)) if f<300 else 0.
def heatcol(f):
    """球照在手上的光：左右两边各一个颜色（线性）。尘→岩浆→海→陆→夜"""
    p=lambda a:float(np.clip((f-a[0])/(a[1]-a[0]),0,1));s=lambda x:x*x*(3-2*x)
    if f>=300:L=np.array([.62,.33,.13])*1.15;Rr=np.array([.55,1.05,1.8])*1.0;k=1-.35*close(f);e=ez((f-782)/20);D=np.array([1.,.52,.16])*1.5;return L*k*(1-e)+D*e,Rr*k*(1-e)+D*e
    fl=1+.07*math.sin(f*1.7)+.05*math.sin(f*2.9+1);du=np.array([1.,.52,.16])*(1.5+1.6*s(p((0,26))))*fl;mg=np.array([1.,.31,.055])*8.5*fl;oc=np.array([.42,1.0,1.75])*1.9;la=np.array([.62,1.0,1.35])*2.0
    c=du+(mg-du)*s(p(MAGMA));hot=s(p((COOL[0],SEA[1]-10)));c=c+(oc-c)*hot;c=c+(la-c)*s(p(LAND));n=s(p(NIGHT));return c+(np.array([.62,.33,.13])*1.15-c)*n,c+(np.array([.55,1.05,1.8])*1.15-c)*n*.9
def ball(rad,L,Rr):
    me=bpy.data.meshes.new('b');bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=64,v_segments=32,radius=RB*rad*.996);bm.to_mesh(me);bm.free();b=bpy.data.objects.new('ball',me);bpy.context.scene.collection.objects.link(b);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));m=bpy.data.materials.new('b');m.use_nodes=True;t=m.node_tree;t.nodes.clear();e=t.nodes.new('ShaderNodeEmission');o=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(e.outputs[0],o.inputs[0]);g=t.nodes.new('ShaderNodeNewGeometry');s=t.nodes.new('ShaderNodeSeparateXYZ');mp=t.nodes.new('ShaderNodeMapRange');mp.inputs[1].default_value=-.55;mp.inputs[2].default_value=.55;mx=t.nodes.new('ShaderNodeMix');mx.data_type='RGBA';t.links.new(g.outputs['Normal'],s.inputs[0]);t.links.new(s.outputs[0],mp.inputs[0]);t.links.new(mp.outputs[0],mx.inputs['Factor']);ca=[q for q in mx.inputs if q.type=='RGBA'];ca[0].default_value=(*L,1);ca[1].default_value=(*Rr,1);t.links.new([q for q in mx.outputs if q.type=='RGBA'][0],e.inputs[0]);e.inputs[1].default_value=1/(rad*rad);me.materials.append(m);b.is_holdout=True;return b
def pose(f,m,cl):
    c=close(f);r=rub(f);br=.0012*math.sin(f/24*2*math.pi*.35);G=.10*max(0,1-abs(f-34)/14)*RB if f<60 else 0
    for side in(0,1):
        sg=-1 if side==0 else 1;s1=r if side==0 else -r;B=Matrix.Rotation(math.pi,4,'Y')
        yaw=math.radians(-30-34*c);pit=math.radians(-13+11*s1+6*c);rl=math.radians(9+9*c)
        off=Matrix.Translation((-(RB*1.60-G+br)*(1-.36*c),.012-.036*s1-.030*c,-.014+.004*c+br))
        M=off@Matrix.Rotation(rl,4,'Y')@Matrix.Rotation(pit,4,'X')@Matrix.Rotation(yaw,4,'Z')@B@Matrix.Translation((-.036,.012,.022))
        if side==1:F=Matrix.Diagonal((-1,1,1,1));M=F@M@F
        p={k:[(a*(1+1.05*c)+2.5*math.sin(f/24*1.7+i+side)*(1-c)+(6*abs(s1) if i else 0)*.6,b,cc) for i,(a,b,cc) in enumerate(v)] for k,v in RELAX.items()}
        mkhand('h%d'%side,p,M,side==1,m)
        Mn=np.array(M);w=lambda q:(Mn@np.array([*(np.array(q)*([-1,1,1] if side==1 else [1,1,1])),1]))[:3];a=w((.0375,-.0085,.052));b=w((.040,-.009,.085));d=b-a;d/=np.linalg.norm(d);e=np.array([sg*.30,.25,-.92]);e/=np.linalg.norm(e)
        q=[a+d*.004,a-d*.004,a-d*.002,a+d*.012];rr=[.028,.031,.0385,.0405];pos=a+d*.012;dr=d
        for i in range(9):dr=dr*.72+e*.28;dr/=np.linalg.norm(dr);pos=pos+dr*.026;q.append(pos.copy());rr.append(.042+.0022*i)
        tube('s%d'%side,q,rr,cl,folds=.028,seed=5+side,sub=2,ell=.86)
if __name__=='__main__':
    a=list(map(str,sys.argv[1:]));x,y=int(a[0]),int(a[1]);th,spp,w,h,st=[int(a[i]) if len(a)>i else d for i,d in((2,4),(3,20),(4,1920),(5,1080),(6,1))];dr=a[7] if len(a)>7 else '手';os.makedirs(D0+dr,exist_ok=True)
    s,co=reset(w,h,spp,23.55,th);s.cycles.max_bounces=4;s.cycles.adaptive_threshold=.05;camera(co,23.5497,500);m,cl=skin(),cloth()
    world((.010,.013,.022),1);area((-.55,.55,.45),(0,0,-.03),.35,5.5,(.55,.70,1.));area((.60,.50,.30),(0,0,-.05),.35,4.2,(1.,.72,.50));area((0,-.75,.75),(0,0,0),.6,2.2,(1.,.93,.86));keep=set(bpy.data.objects)
    import time
    for f in ([int(q) for q in os.environ['FR'].split(',')] if 'FR' in os.environ else range(x,y,st)):
        out=D0+f'{dr}/f{f:04d}.npy'
        if os.path.exists(out):continue
        t=time.time()
        for o in list(bpy.data.objects):
            if o not in keep:
                md=o.data;bpy.data.objects.remove(o)
                if md and md.users==0:bpy.data.meshes.remove(md)
        for mm in [mm for mm in bpy.data.materials if mm.users==0 and mm not in (m,cl)]:bpy.data.materials.remove(mm)
        pose(f,m,cl);_h=hole(f);ball(size(f)*_h,*[c/_h**.62 for c in heatcol(f)]);tp=D0+f'{dr}/_{os.getpid()}.exr';render(tp);z=exr(tp).astype(np.float16);np.save(out+'.tmp.npy',z);os.replace(out+'.tmp.npy',out);os.remove(tp);print('手',f,round(time.time()-t,1),flush=True)
