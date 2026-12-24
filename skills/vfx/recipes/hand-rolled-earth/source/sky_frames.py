# 564–647 帧的窗外：大手从云里探出来，捏住月亮，一拧，月亮亮了。
# 用法  python sky_frames.py 起 止 [th=4 spp=12 cs=2 steps=40 w=1920 h=1080 out=目录 force=1 隔=1 只=564,580]（止不含）
# 手和月亮由 Blender 渲，城市、海、云、月光由 globe 渲，手插在云中间。出 工作/天/f0564.npy，线性 RGB，不含屋里前景。
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from bl import *;import shot
from mathutils import Quaternion
CAM4=dict(p=(-.47,2.02,-.33),t=(-.33,1.02,-.215),fov=47.);MOON=(5.,12.6) # 机位和 room.py 里 K4 一致；月亮压低一点，手才露得全
DIST=7.5;MR=DIST*math.tan(math.radians(3.6)) # 距离缩小 1000 倍；月亮视半径 3.6 度
CTH=float(os.environ.get('CTH',.18)) # 云的多少，越大云越少
DIR,TILT,ROLL,PUSH=222,18,20,.004            # 手从右上往左下伸，捏的角度
PINCH={'thumb':[(10,0,0),(16,0,0),(16,0,0)],'index-finger':[(0,0,0),(40,2,0),(38,0,0),(22,0,0)],'middle-finger':[(0,0,0),(30,2,0),(32,0,0),(18,0,0)],'ring-finger':[(0,0,0),(24,3,0),(28,0,0),(16,0,0)],'pinky-finger':[(0,0,0),(16,7,0),(24,0,0),(14,0,0)]}
OPEN={'thumb':[(0,0,0),(4,0,0),(6,0,0)],'index-finger':[(0,0,0),(22,1,0),(27,0,0),(14,0,0)],'middle-finger':[(0,0,0),(20,1,0),(26,0,0),(14,0,0)],'ring-finger':[(0,0,0),(19,3,0),(25,0,0),(14,0,0)],'pinky-finger':[(0,0,0),(13,8,0),(22,0,0),(12,0,0)]}
ss=lambda a,b,x:(lambda t:t*t*t*(t*(6*t-15)+10))(min(1,max(0,(x-a)/(b-a))))
eo=lambda a,b,x:1-(1-min(1,max(0,(x-a)/(b-a))))**3
def on(f): # 灯丝慢慢热起来：咔哒后先亮一丝，再推上去，略过冲，稳住
    b=.010+.028*ss(568,594,f)
    if f<606:return b
    k=ss(605.5,620,f);return b+(1-b)*(k+.13*math.exp(-((f-620.5)/3.6)**2)+.10*math.exp(-((f-607.5)/1.1)**2))
def state(f):
    o=on(f);inn=ss(557,591,f);out=ss(626,645,f);pin=ss(588,598,f)*(1-ss(623,632,f));tw=ss(599.5,612,f)-.0*out
    return dict(on=o,off=(3.3*(1-inn)+.42*out,2.7*(1-inn)+.30*out),pin=pin,twist=35*tw-6*ss(590,599,f)*(1-tw),dep=10800-5000*ss(554,588,f)+300*out,clr=.12+1.33*ss(562,594,f),breath=math.sin((f-564)/84*6.283*1.5)*.006)
def mixpose(k):return {n:[tuple(np.array(a)*(1-k)+np.array(b)*k) for a,b in zip(OPEN[n],PINCH[n])] for n in PINCH}
G={}
def setup(w,h,spp,th):
    s,co=reset(w,h,spp,CAM4['fov'],th);lookat(co,CAM4['p'],CAM4['t']);bpy.context.view_layer.update();az,el=[math.radians(x) for x in MOON];d=Vector((-math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)));mp=d*DIST
    R3=co.matrix_world.to_3x3();rt,up,bk=[R3@Vector(v) for v in((1,0,0),(0,1,0),(0,0,1))]
    _,_,tp=posed(PINCH);ti,tt=tp['index-finger-tip'],tp['thumb-tip'];mid=(ti+tt)/2;gap=np.linalg.norm(ti-tt);ax=Vector((ti-tt)/gap);F=Vector((0,0,-1));F=(F-ax*F.dot(ax)).normalized();B=ax.cross(F)
    th_=math.radians(DIR);ti_=math.radians(TILT);Fw=(rt*math.cos(th_)+up*math.sin(th_))*math.cos(ti_)+bk*math.sin(ti_);pr=math.radians(ROLL);side=(up*math.cos(th_)-rt*math.sin(th_));side=(side-Fw*side.dot(Fw)).normalized();n2=Fw.cross(side);axw=-(side*math.cos(pr)+n2*math.sin(pr));Bw=axw.cross(Fw)
    Q=Matrix((axw,Fw,Bw)).transposed()@Matrix((ax,F,B));sc=2*MR*1.03/(gap-.014)
    G.update(s=s,co=co,mp=mp,rt=rt,up=up,bk=bk,Fw=Fw,sc=sc,base=(Q*sc).to_4x4()@Matrix.Translation(Vector(-(mid+np.array(F)*PUSH))))
    sk=mat('skin',my('手的肤色',(.80,.63,.52)),.45,sss=.25,coat=.08);sk.node_tree.nodes['Principled BSDF'].inputs['Subsurface Scale'].default_value=.012*sc;G['sk']=sk;G['cl']=bump(mat('cloth',my('手的袖子',(.030,.036,.055)),.85,sheen=.2),900/sc,.2,.0006*sc,2)
    # 月亮：暖白，柔和的灰斑，纹理跟着拧
    me=bpy.data.meshes.new('moon');bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=96,v_segments=48,radius=MR);bm.to_mesh(me);bm.free();mo=bpy.data.objects.new('moon',me);s.collection.objects.link(mo);mo.rotation_mode='QUATERNION';mo.location=mp;me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));m=bpy.data.materials.new('moon');m.use_nodes=True;T=m.node_tree;T.nodes.clear();N=T.nodes.new;L=T.links.new
    e=N('ShaderNodeEmission');u=N('ShaderNodeOutputMaterial');c=N('ShaderNodeTexCoord');n=N('ShaderNodeTexNoise');n.inputs['Scale'].default_value=1.05/MR;n.inputs['Detail'].default_value=6;n.inputs['Roughness'].default_value=.58;rp=N('ShaderNodeValToRGB');E=rp.color_ramp.elements;E[0].position=.41;E[0].color=(.40,.37,.33,1);E[1].position=.60;E[1].color=(1.,.97,.92,1);tint=N('ShaderNodeMix');tint.data_type='RGBA';tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1;lw=N('ShaderNodeLayerWeight');lw.inputs[0].default_value=.25;mr=N('ShaderNodeMapRange');lp=N('ShaderNodeLightPath');mx=N('ShaderNodeMath');mx.operation='MULTIPLY';mm=N('ShaderNodeMapRange');mm.inputs[3].default_value=1.;mm.inputs[4].default_value=.62
    L(c.outputs['Object'],n.inputs['Vector']);L(n.outputs[0],rp.inputs[0]);L(rp.outputs[0],tint.inputs[6]);L(tint.outputs[2],e.inputs[0]);L(lp.outputs['Is Camera Ray'],mr.inputs[0]);L(lw.outputs['Facing'],mm.inputs[0]);L(mr.outputs[0],mx.inputs[0]);L(mm.outputs[0],mx.inputs[1]);L(mx.outputs[0],e.inputs[1]);L(e.outputs[0],u.inputs[0]);me.materials.append(m);G.update(mo=mo,tint=tint,mr=mr)
    world((.012,.018,.036),1);G['under']=area(mp-up*9,mp,9,110,(1.,.55,.25));G['key']=area(mp+rt*5+up*6+bk*5,mp,6,420,(.50,.64,1.));G['glow']=area(mp-Fw*.2+bk*2.2-rt*1.2,mp-Fw*1.2,1.6,1,(1.,.60,.30))
def hand(f):
    for n in('sky','sl'):
        o=bpy.data.objects.get(n)
        if o:me=o.data;bpy.data.objects.remove(o);bpy.data.meshes.remove(me)
    S_=state(f);mp=G['mp'];sc=G['sc'];rt,up,bk,Fw=G['rt'],G['up'],G['bk'],G['Fw'];a=math.radians(S_['twist'])
    q=Quaternion(bk,math.radians(-7*S_['twist']/35))@Quaternion(Fw,a);off=(rt*S_['off'][0]+up*(S_['off'][1]+S_['breath']))*1.0
    M=Matrix.Translation(mp+off)@q.to_matrix().to_4x4()@G['base'];mkhand('sky',mixpose(S_['pin']),M,False,G['sk'])
    G['mo'].rotation_quaternion=q
    Mn=np.array(M);ww=lambda v:(Mn@np.array([*v,1]))[:3];A=ww((.0375,-.0085,.052));B2=ww((.040,-.009,.085));dd=(B2-A)/np.linalg.norm(B2-A);tube('sl',[A+dd*x*sc for x in[.004,-.004,-.002,.012]]+[A+dd*(.012+.03*(i+1))*sc for i in range(11)],[x*sc for x in[.028,.031,.0385,.0405]+[.042+.002*i for i in range(11)]],G['cl'],folds=.028,seed=6,sub=2,ell=.86)
    o=S_['on'];hot=min(1,max(0,(o-.06)/.8));lit=min(1,max(0,(o-.045)/.05))
    col=np.array([1.,.42,.13])*(1-hot)**1.3+np.array([1.,.90,.74])*(1-(1-hot)**1.3);col=col*lit+np.array([.62,.70,.95])*(1-lit);G['tint'].inputs[7].default_value=(*col,1);G['mr'].inputs[4].default_value=.016+2.75*max(0,o-.04);G['mr'].inputs[3].default_value=10.*max(0,o-.04)+.02
    G['glow'].data.energy=5+16*ss(566,592,f)*(1-.6*hot);G['key'].data.energy=300+140*hot;return S_
def clean(c,al): # 云边有颗粒，只在天上、避开手和月亮，保边磨一遍
    import cv2
    h=c.shape[0];g=np.log1p(np.maximum(c,0)*30).astype(np.float32);r=max(3,round(h/216))|1;q=cv2.bilateralFilter(g,r,.28,h/300);q=cv2.bilateralFilter(q,r,.22,h/300);q=np.expm1(q)/30
    y=np.linspace(0,1,h)[:,None];m=np.clip((.625-y)/.01,0,1)*(1-cv2.GaussianBlur(cv2.dilate((al>.003).astype(np.float32),np.ones((3,3))),(0,0),h/700));return (c*(1-m[...,None])+q*m[...,None]).astype(np.float32)
def run1(f,w,h,out,cs,steps,th):
    fn=f'{out}/f{f:04d}.npy'
    S_=hand(f);tmp=f'{out}/_手{f}.exr';render(tmp);x=exr(tmp).astype(np.float32);os.remove(tmp);ln,zn,cn=[f'{out}/_{k}{f}.npy' for k in('l','z','c')];np.save(ln,x);np.save(zn,np.full((h,w,1),S_['dep'],np.float32))
    p=np.array(CAM4['p'])+shot.W0;fw=np.array(CAM4['t'])-np.array(CAM4['p']);p[1]=shot.YH-.35;rel=np.array(G['mp'])-np.array(CAM4['p']);mp=p+rel/np.linalg.norm(rel)*7500
    k=shot.look(p[2]);k.update(steps=steps,cth=CTH,zb=1250,zt=2700,hole=0,clr=round(S_['clr'],4));shot.run([shot.kw(p,fw,np.array([0,0,1.]),CAM4['fov'],w=w,h=h,spp=cs,out=cn,force=1,t=round(f/24,5),moon=round(S_['on'],5),mp=tuple(mp),lay=ln,dep=zn,**k)],th=th,plate=False)
    c=clean(np.load(cn)[...,:3].astype(np.float32),x[...,3]);np.save(fn+'.tmp.npy',c);os.replace(fn+'.tmp.npy',fn);[os.remove(q) for q in(ln,zn,cn)]
if __name__=='__main__':
    os.makedirs(D0+'tmp',exist_ok=True)
    import time
    a=sys.argv[1:];A,Z=int(a[0]),int(a[1]);kw=dict(x.split('=') for x in a[2:]);w,h=int(kw.get('w',1920)),int(kw.get('h',1080));th=int(kw.get('th',4));out=kw.get('out',D0+'天').rstrip('/');os.makedirs(out,exist_ok=True)
    F=[int(x) for x in kw['只'].split(',')] if '只' in kw else range(A,Z,int(kw.get('隔',1)));F=[f for f in F if 'force' in kw or not os.path.exists(f'{out}/f{f:04d}.npy')]
    if F:
        setup(w,h,int(kw.get('spp',10)),th)
        for f in F:t=time.time();run1(f,w,h,out,int(kw.get('cs',2)),int(kw.get('steps',40)),th);print('天',f,'%.1fs'%(time.time()-t),flush=True)
