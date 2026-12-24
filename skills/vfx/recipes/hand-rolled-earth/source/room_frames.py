# 窗里的戏。用法 room_frames.py 面|前|贴 起 止 [th=4 spp=.. 隔=1 w=1920 h=1080 od=目录]。帧号照 timeline.py。断了再跑会跳过已有的帧
import sys,os,glob,time;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from bl import *
import room
from room import *
from mathutils import Quaternion
CAM3=dict(p=(.0,-2.12,.10),t=(-.02,.42,-.515),fov=26.)   # 窗外看进去（372–563）
CAMF=dict(p=(.0,-2.12,.10),t=(.035,.50,-.455),fov=20.)   # 同一个机位推近看脸（648–707）
CAM4=room.CAM4
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a))))
# ---------- 手势
def fing(a,b,c,th=(6,8,8),sp=0):
    return {'thumb':[(th[0],0,0),(th[1],0,0),(th[2],0,0)],'index-finger':[(0,0,0),(a,-3*sp,0),(b,0,0),(c,0,0)],'middle-finger':[(0,0,0),(a+1,0,0),(b+2,0,0),(c,0,0)],'ring-finger':[(0,0,0),(a+3,3*sp,0),(b+3,0,0),(c,0,0)],'pinky-finger':[(0,0,0),(a+5,7*sp+2,0),(b+3,0,0),(c,0,0)]}
KEYS=fing(20,30,18);LIE=fing(10,18,10);FI=fing(66,78,38,(14,22,20));OPENH=fing(4,9,5,(-22,-6,2),1.5)
DR=(-86,-88,-14);DL=(-86,88,22)    # 手心朝下放桌上（右、左）
RUBL=(-4,184,-52);WAVE=(0,180,84)
Q=lambda e:eul(*e).to_quaternion()
def pose(**k):return k
TYPE=pose(head=(-.06,.505,-.402,16,-6,-17),lid=.52,low=.5,gaze=(-8,14),mouth=-.7,mw=.020,brow=1.8,browy=-.001,lidtilt=8,bag=1,open=0,ow=.01,body=(-.03,.62,-.655),lean=7,
  L=((.22,.50,-.80),(-.190,.395,-.822),(-86,88,44),KEYS),R=((-.40,.52,-.80),(-.375,.415,-.822),(-86,-88,16),KEYS))
def mod(P,**k):q=dict(P);q.update(k);return q
RUB0=mod(TYPE,head=(-.045,.515,-.408,14,-4,-10),lid=.86,brow=1.8,L=((.27,.42,-.80),(.075,.318,-.535),RUBL,FI))
RUB1=mod(TYPE,head=(-.045,.520,-.418,19,-9,-9),lid=1.02,low=.9,brow=1.5,browy=-.010,mouth=-.75,L=((.27,.42,-.80),(.062,.326,-.530),RUBL,FI))
SIT=mod(TYPE,head=(-.03,.52,-.395,11,-3,-6),lid=.62,low=.6,gaze=(-2,12),brow=1.8,mouth=-.7,L=((.27,.50,-.80),(.100,.360,-.822),DL,LIE),R=((-.36,.52,-.80),(-.27,.40,-.822),DR,LIE))
INH=mod(SIT,head=(-.03,.545,-.352,-3,-2,-4),lid=.80,brow=1.9,browy=.004,mouth=-.5,open=.004,body=(-.03,.645,-.618),lean=1)
EXH=mod(SIT,head=(-.02,.470,-.455,30,-5,-4),lid=.92,low=.7,brow=1.4,browy=-.008,mouth=-.9,open=.006,body=(-.02,.60,-.705),lean=14)
SLUMP=mod(SIT,head=(.085,.350,-.652,-12,66,-4),lid=1.02,low=.8,gaze=(0,6),brow=.9,browy=-.004,mouth=-.45,mw=.017,open=0,body=(-.02,.60,-.755),lean=26,lidtilt=-4,
  L=((.335,.500,-.812),(.010,.345,-.822),(-86,88,68),LIE),R=((-.34,.50,-.81),(-.17,.30,-.824),(-86,-88,-30),LIE))
WAKE=mod(SLUMP,lid=.72,brow=.2,browy=.004)
LIFT=mod(SIT,head=(.035,.470,-.480,2,20,-4),lid=.45,low=.3,gaze=(0,-4),brow=.3,browy=.006,mouth=-.2,body=(-.01,.63,-.70),lean=12)
UP=mod(SIT,head=(-.005,.575,-.372,-25,3,-3),lid=.04,low=.05,gaze=(2,-9),brow=.6,browy=.012,mouth=-.1,mw=.015,open=.0055,ow=.008,lidtilt=0,bag=1,body=(-.005,.68,-.655),lean=-3,
  L=((.29,.54,-.80),(.150,.385,-.822),DL,LIE),R=((-.31,.54,-.80),(-.20,.385,-.822),DR,LIE))
STUN=mod(UP,head=(-.005,.560,-.366,-15,2,-2),lid=-.06,low=0,gaze=(1,-9),brow=.4,browy=.019,mouth=0,mw=.013,open=.013,ow=.0105)
SMILE=mod(STUN,head=(.0,.555,-.370,-13,7,-3),lid=.22,low=.95,brow=.0,browy=.013,mouth=1.45,mw=.034,open=0,ow=.012)
WAV=mod(SMILE,head=(-.02,.560,-.368,-15,-7,2),lid=.24,low=1.0,mouth=1.8,mw=.037,open=0,ow=.012,body=(-.02,.675,-.650),L=((.300,.500,-.640),(.262,.375,-.400),WAVE,OPENH))
WPRE=mod(SMILE,head=(.005,.560,-.376,-11,6,-3),L=((.31,.52,-.77),(.215,.360,-.740),(-60,110,40),LIE))
FACEK=[(372,TYPE),(396,mod(TYPE,head=(-.055,.505,-.412,19,-7,-16),lid=.74)),(401,mod(TYPE,head=(-.05,.512,-.398,13,-5,-13),lid=.80)),(410,RUB0),(414,RUB1),(434,RUB1),(445,SIT),(449,SIT),(457,INH),(459,INH),(468,EXH),(474,EXH),(494,mod(SLUMP,head=(.080,.352,-.640,-9,62,-4))),(499,SLUMP),(524,SLUMP),(530,WAKE),(534,WAKE),(544,LIFT),(556,UP),(563,mod(UP,head=(-.005,.572,-.366,-27,2,-2),lid=-.02,browy=.016,open=.008)),
  (648,mod(UP,head=(-.005,.570,-.372,-20,3,-2),open=.006)),(658,mod(STUN,lid=.02)),(664,STUN),(671,STUN),(682,SMILE),(686,WPRE),(695,WAV),(708,WAV)]
W4=mod(room.WATCH,open=0,ow=.01,lidtilt=0,bag=0,L=((.30,.52,-.81),(.17,.34,-.825),DL,LIE),R=((-.30,.52,-.81),(-.17,.34,-.825),DR,LIE))
B4=lambda d,h,l,**k:mod(W4,head=(.05,.60+d,-.345+h,-22+l,3,-64),body=(.02,.70+d*.6,-.65+h*.7),**k)
SKYK=[(564,B4(0,-.012,6)),(580,B4(0,-.004,-2)),(604,B4(0,0,-3)),(609,B4(.004,-.004,-1)),(615,B4(.020,.016,-7)),(622,B4(.014,.012,-6)),(640,B4(.010,.026,-9)),(648,B4(.010,.027,-9))]
def lerp(a,b,u):
    if isinstance(a,dict):return {k:lerp(a[k],b[k],u) for k in a}
    if isinstance(a,(tuple,list)):return type(a)(lerp(x,y,u) for x,y in zip(a,b))
    return a+(b-a)*u
def at(keys,f):
    for (f0,A),(f1,B) in zip(keys[:-1],keys[1:]):
        if f0<=f<=f1:
            u=(f-f0)/(f1-f0);u=u*u*(3-2*u);P={}
            for k in A:
                if k in 'LR':
                    x,y=A[k],B[k];P[k]=[lerp(x[0],y[0],u),lerp(x[1],y[1],u),Q(x[2]).slerp(Q(y[2]),u).to_matrix(),lerp(x[3],y[3],u)]
                else:P[k]=lerp(A[k],B[k],u)
            return P
    return at(keys,keys[-1][0])
def add(t,*d):return tuple(a+b for a,b in zip(t,d))
def act(f):
    P=at(FACEK,f) if not 564<=f<648 else at(SKYK,f);w=lambda a,b,s=3:ss(a-s,a,f)*(1-ss(b,b+s,f))
    br=math.sin(f*2*math.pi/62);P['body']=add(P['body'],0,0,.0035*br);P['head']=add(P['head'],0,0,.0030*br,.4*br,0,0)
    if f<400: # 敲键盘，越敲越慢
        k=1-ss(388,398,f);ph=f*1.15-.010*(f-372)**2
        for s,o in(('R',0),('L',2.1)):P[s][1]=add(P[s][1],.004*math.sin(ph*.45+o),0,.007*k*max(0,math.sin(ph+o)));P[s][3]={q:[(a+(9*k*math.sin(ph*1.3+i*1.7+o) if j==1 and q!='thumb' else 0),b,c) for j,(a,b,c) in enumerate(v)] for i,(q,v) in enumerate(P[s][3].items())}
        P['lid']=min(1.02,P['lid']+.45*math.exp(-((f-384)/2.6)**2))
    if 408<=f<=440: # 揉两圈
        k=w(413,434);t=(f-412)/11*2*math.pi;P['L'][1]=add(P['L'][1],.013*k*math.cos(t),0,.011*k*math.sin(t));P['L'][0]=add(P['L'][0],.008*k*math.cos(t),0,0);P['head']=add(P['head'],.004*k*math.cos(t),0,.003*k*math.sin(t),1.5*k*math.sin(t),2.5*k*math.cos(t),0)
    if 494<=f<=528:P['body']=add(P['body'],0,0,.006*math.sin((f-494)*2*math.pi/30));P['head']=add(P['head'],0,0,.0025*math.sin((f-496)*2*math.pi/30),0,0,0)
    for b in(526,541,549,667):P['lid']=max(P['lid'],1.02*math.exp(-((f-b)/1.5)**2) if abs(f-b)<4 else 0) # 眨眼
    if f>=690:
        k=ss(690,696,f);t=(f-692)/10.5*2*math.pi;P['L'][2]=P['L'][2]@eul(17*k*math.sin(t),0,0);P['L'][1]=add(P['L'][1],.020*k*math.sin(t-.5),0,0);P['head']=add(P['head'],0,0,0,0,2*k*math.sin(t-.8),0)
    P['hug']=1. if 440<=f<564 else 0.   # 只有趴下前后领口跟着倒
    return P
# ---------- 场景
class Set:
    def __init__(s,mode,w,h,th):
        s.mode=mode;s.w,s.h=w,h;s.sc,s.co=reset(w,h,16,26,th,alpha=mode=='moon');s.sc.render.use_persistent_data=True;s.sc.cycles.sample_clamp_indirect=3;c=s.sc.cycles;c.adaptive_threshold=.08;c.adaptive_min_samples=4;c.max_bounces=3;c.diffuse_bounces=2;c.glossy_bounces=1;c.transmission_bounces=0;c.denoising_quality='BALANCED';s.M=mats();set_(s.M,mode);s.man=[]
        L=s.L={}
        if mode=='tired':
            world((.010,.014,.026),1)
            area((-.38,.33,-.67),(-.05,.55,-.45),.30,1.75,(.55,.77,1.),.20);area((0,-1.6,-1.5),(0,.3,-.5),1.6,1.9,(1.,.55,.24));area((1.2,3.2,-.1),(.2,.8,-.4),.25,3.6,(1.,.52,.22));area((.9,1.6,.9),(-.05,.6,-.4),.8,3.0,(.40,.52,1.))
            az,el=math.radians(-16),math.radians(20);d=Vector((-math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)));L['fill']=(area((-.1,-1.2,.75),(0,.55,-.5),1.5,1,(1.,.84,.66)),9.);sun=4.7
            # 挡光板：月光从桌沿往上爬到脸
            b=s.board=obj('board',[(-3,-.35,0),(3,-.35,0),(3,-.35,4),(-3,-.35,4)],[(0,1,2,3)],s.M['dark'],False);b.visible_camera=False;b.visible_diffuse=False;b.visible_glossy=False;b.location.z=8
        else:
            world((.010,.015,.030),1);az,el=[math.radians(x) for x in MOON];d=Vector((-math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)));L['fill']=(area((-.2,-1.0,.5),(0,.6,-.5),1.6,1,(1.,.84,.66)),9.);area((-.40,.33,-.67),(0,.55,-.40),.30,.7,(.52,.76,1.),.20);sun=6.5
        q=bpy.data.lights.new('m','SUN');q.color=(1.,.84,.62);q.angle=math.radians(5);o=bpy.data.objects.new('m',q);s.sc.collection.objects.link(o);lookat(o,d*10,(0,0,0));L['sun']=(o,sun);s.on(0)
    def on(s,k,edge=8):
        for o,e in s.L.values():o.data.energy=e*k;o.hide_render=k<=1e-5
        if s.mode=='tired':s.board.location.z=edge
    def pose(s,P):
        for o in s.man:
            d=o.data;bpy.data.objects.remove(o)
            if d and d.users==0:bpy.data.meshes.remove(d)
        a=set(bpy.data.objects);man(P,s.M);s.man=[o for o in bpy.data.objects if o not in a]
    def cam(s,C):lookat(s.co,C['p'],C['t']);s.co.data.angle=math.radians(C['fov'])
    def shoot(s,spp,box=None):
        r=s.sc.render;s.sc.cycles.samples=spp;r.use_border=box is not None;r.use_crop_to_border=False
        if box:r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=box[0],box[1],1-box[3],1-box[2]
        os.makedirs(D0+'试',exist_ok=True);p=D0+'试/屋_%d.exr'%os.getpid();render(p);x=exr(p);os.remove(p);return x
def soft(box,w,h,k=.018):
    y,x=np.mgrid[0:h,0:w].astype(np.float32);x=(x+.5)/w;y=(y+.5)/h;e=k;f=lambda a,b,q:np.clip((q-a)/e if a>0 else 1,0,1)*np.clip((b-q)/e if b<1 else 1,0,1);m=f(box[0],box[1],x)*f(box[2],box[3],y);return (m*m*(3-2*m))[...,None]
def put(p,a):
    os.makedirs(os.path.dirname(p),exist_ok=True);np.save(p+'.tmp.npy',a);os.replace(p+'.tmp.npy',p)
def onof(f):
    """月光强度、挡光板下沿"""
    if f<564:return (.012*ss(519,529,f)+.013*ss(532,560,f))*(1+.18*math.sin(f*.55)),8
    if f<648:return ss(605,622,f)*(1+.12*math.exp(-((f-612)/4)**2)),8
    return 1.,-.76+1.9*((f-648)/19)**1.5 if f<667 else 8
def main():
    a=sys.argv[1:];kind,f0,f1=a[0],int(a[1]),int(a[2]);kw=dict(x.split('=') for x in a[3:]);w,h,th=int(kw.get('w',1920)),int(kw.get('h',1080)),int(kw.get('th',4));spp=int(kw.get('spp',14));od=kw.get('od',D0)
    fr=list(map(int,kw['fr'].split(','))) if 'fr' in kw else range(f0,f1+1,int(kw.get('隔',1)))
    if kind=='贴':
        S=Set('tired',w,h,th);C=dict(p=CAM3['p'],t=(CAM3['p'][0],0,CAM3['p'][2]),fov=2*math.degrees(math.atan(1.15/2.12)))
        for n,f in(('a',372),('b',707)):
            p=od+'bake/plate_%s.npy'%n
            if os.path.exists(p):continue
            S.cam(C);S.on(*((0,8) if n=='a' else (1,8)));S.pose(act(f));put(p,S.shoot(int(kw.get('spp',24)))[...,:3].astype(np.float32));print(p,flush=True)
        return
    sub='屋' if kind=='面' else '前';rng=(372,564) if kind=='面' else (564,648);todo=[f for f in fr if (rng[0]<=f<rng[1] or (kind=='面' and 648<=f<708)) and not os.path.exists(od+sub+'/f%04d.npy'%f)]
    if not todo:return
    S=Set('tired' if kind=='面' else 'moon',w,h,th);bs=int(kw.get('bspp',40));tag='%dx%d_%d'%(w,h,bs)
    BOX={'屋':(.29,.67,.20,.93),'脸':(.23,.74,.15,1.),'前':(.10,.52,.40,1.)}
    def base(g): # 底图：两种灯各渲一次，存盘共用
        C,f=dict(屋=(CAM3,372),脸=(CAMF,684),前=(CAM4,600))[g];p=[D0+'bake/底_%s_%s_%s.npy'%(g,k,tag) for k in 'DM'];S.cam(C)
        if not all(map(os.path.exists,p)):
            S.pose(act(f));S.on(0);D=S.shoot(bs);S.on(1);T=S.shoot(bs);put(p[0],D);put(p[1],T)
        D,T=map(np.load,p);return D,np.concatenate([T[...,:3]-D[...,:3],T[...,3:]*0],-1)
    cur=None
    for f in todo:
        t=time.time();g='前' if kind=='前' else '屋' if f<564 else '脸'
        if g!=cur:D,Mo=base(g);cur=g;S.cam(dict(屋=CAM3,脸=CAMF,前=CAM4)[g]);m=soft(BOX[g],w,h)
        k,e=onof(f);S.pose(act(f));S.on(k,e);full=g=='脸' and f<667
        x=S.shoot(spp,None if full else BOX[g])
        if not full:x=x*m+(D+Mo*k)*(1-m)
        put(od+sub+'/f%04d.npy'%f,(np.maximum(x,0) if g=='前' else np.maximum(x[...,:3],0)).astype(np.float16));print('%s %d %.1fs'%(sub,f,time.time()-t),flush=True)
if __name__=='__main__':main()
