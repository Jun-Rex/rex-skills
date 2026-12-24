"""那个人的窗。用法：materials(M)；static(mesh,M)；set_dynamic(build(f,M)[0],build(f,M)[1])；set_lights(lights())。细节看各函数说明。
坐标跟着 city.py 的 hero()：那个人的窗洞中心 (3.30,0,0.05)，宽 1.90 高 1.50，屋子在 y>0.22。动作 120 帧一圈，f 取模。"""
import os,sys,math,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
try: from engine import Mesh,LIGHT
except ImportError: import os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'engine')); from engine import Mesh,LIGHT
from pshape import *; import pbody,proom; from pmotion import *; from proom import RW,RO,SCR,scrR,LAMP,DT
import conf; CACHE=os.path.join(conf.TOOLS,'person.npz'); PH=0       # PH：动作整体往后挪几帧
# ── 材质 ──
def materials(M,scr=1.0):
    """scr：屏幕自己亮多少的倍率"""
    a=lambda n,*k,**w: M.add('man_'+n,*k,**w)
    a('wall',(.40,.46,.50),.85,spec=.25,tex=8,p=(3,.02)); a('ceil',(.55,.58,.60),.9,spec=.2); a('floor',(.24,.15,.095),.42,spec=.5,tex=5); a('trim',(.62,.62,.60),.5,spec=.4); a('frame',(.050,.056,.064),.40,spec=.6); a('sill',(.46,.29,.17),.38,spec=.5,coat=.25,tex=5)
    a('curtain',(.30,.40,.46),.9,spec=.15,tex=8,p=(60,.03)); a('metal',(.34,.35,.37),.34,metal=.9); a('desk',(.44,.27,.155),.36,spec=.5,coat=.25,tex=5); a('desk2',(.26,.155,.09),.45,tex=5); a('mat',(.055,.075,.10),.7,spec=.3)
    a('kbd',(.62,.62,.60),.42,spec=.5); a('key',(.70,.69,.66),.40,spec=.5,sss=.2,sssr=.003); a('keya',(.88,.36,.13),.40,spec=.5,sss=.2,sssr=.003); a('shell',(.055,.058,.064),.38,spec=.5)
    a('screen',(.01,.012,.014),.30,spec=.4,emis=np.array((.050,.40,.52))*scr); a('l0',(0,0,0),.6,emis=np.array((.62,2.5,2.8))*scr); a('l1',(0,0,0),.6,emis=np.array((.16,1.15,1.65))*scr); a('l2',(0,0,0),.6,emis=np.array((1.9,2.6,2.6))*scr); a('l3',(0,0,0),.6,emis=np.array((2.9,1.25,.42))*scr)
    a('mug',(.80,.36,.16),.33,spec=.5,coat=.5,sss=.15,sssr=.006); a('mug2',(.17,.30,.36),.4,spec=.5); a('coffee',(.03,.015,.008),.12); a('pot',(.70,.42,.29),.6,sss=.1,sssr=.005); a('leaf',(.055,.21,.095),.38,spec=.5,sss=.3,sssr=.008); a('leaf2',(.17,.36,.22),.45,sss=.4,sssr=.006); a('stem',(.10,.20,.07),.5)
    for k,c in dict(bk1=(.10,.26,.38),bk2=(.72,.33,.14),bk3=(.74,.68,.55),bk4=(.30,.10,.12),art1=(.12,.40,.50),art2=(.85,.45,.18),art3=(.08,.16,.28)).items(): a(k,c,.55,spec=.35)
    a('note',(.90,.62,.18),.7,spec=.2); a('paper',(.76,.73,.66),.8,spec=.2); a('chair',(.17,.24,.28),.75,spec=.25,tex=8,p=(70,.02)); a('chair2',(.05,.05,.055),.4); a('pants',(.070,.085,.13),.8,spec=.2,sss=.1,sssr=.01); a('sock',(.75,.36,.16),.8,spec=.2,sss=.2,sssr=.01)
    a('sheet',(.62,.64,.66),.85,spec=.15,sss=.15,sssr=.01); a('quilt',(.13,.25,.33),.85,spec=.15,sss=.15,sssr=.01); a('pillow',(.70,.70,.68),.85,spec=.15,sss=.25,sssr=.012); a('guitar',(.68,.29,.12),.33,spec=.6,coat=.6); a('neck',(.20,.105,.055),.4,coat=.3); a('dark',(.018,.017,.018),.35,spec=.6)
    a('coat',(.56,.20,.13),.75,spec=.25,sss=.12,sssr=.01); a('cap',(.62,.20,.12),.7,sss=.2,sssr=.008); a('globe',(.12,.34,.44),.36,coat=.4); a('shade',(.10,.13,.15),.4,coat=.3); a('blue',(.055,.23,.78),.36,spec=.6,coat=.35,sss=.55,sssr=.008); a('white',(.86,.85,.82),.45,sss=.4,sssr=.005)
    a('lamp',(.9,.7,.45),.5,emis=(3.6,1.75,.60))
    a('skin',(.80,.50,.35),.42,spec=.40,sss=.55,sssr=.018); a('hair',(.019,.021,.029),.35,spec=.65,coat=.25); a('gl',(.010,.010,.012),.33,spec=.8,coat=.7); a('lens',(.03,.05,.055),.05,spec=1.2); a('hood',(.80,.735,.63),.72,spec=.25,sss=.30,sssr=.010); a('nail',(.86,.60,.46),.35,sss=.5,sssr=.006)
    return M
# ── 缓存 ──
_c=None
def cache(rebuild=False):
    global _c
    if _c is not None and not rebuild: return _c
    src=[os.path.join(HERE,n+'.py') for n in ("pshape","pbody","proom")]
    if rebuild or not os.path.exists(CACHE) or os.path.getmtime(CACHE)<max(map(os.path.getmtime,src)): make()
    z=np.load(CACHE,allow_pickle=False); _c={k:z[k] for k in z.files}; return _c
def make(parts=('head','body','hand','room')):
    d={}
    if os.path.exists(CACHE): z=np.load(CACHE); d={k:z[k] for k in z.files}
    def put(k,m,**e): d[k+'.v'],d[k+'.n']=np.asarray(m[0],f4),np.asarray(m[2],f4); d[k+'.f']=np.asarray(m[1],np.int32); d.update({f'{k}.{a}':b for a,b in e.items()})
    if 'head' in parts:
        for k,m in {**pbody.head(),**pbody.glasses()}.items(): put('h_'+k,m)
    if 'body' in parts:
        m,arm=pbody.body(); put('body',m,W=bodyw(m[0].astype(float),arm))
        for sd in arm: d[f'arm{sd}']=np.array(arm[sd])
    if 'hand' in parts: m,W=pbody.hand(); put('hand',m,W=W)
    if 'room' in parts:
        for k in [k for k in d if k.startswith('r_')]: del d[k]
        for k,m in proom.room(): put('r_'+k,m)
    conf.save(CACHE,lambda t: np.savez(t,**d))
def static(mesh,M):
    """屋里不动的全部：墙地天花、窗框窗洞、家具、摆设。窗玻璃没有放（开着窗看进去最干净）"""
    c=cache()
    for k in c:
        if k.startswith('r_') and k.endswith('.v'): q=k[:-2]; mesh.add(c[k],c[q+'.f'],M['man_'+q[2:]],c[q+'.n'])
# ── 动作 ──
def headT(f):
    """头相对身体：看主屏 → 转去看左边那块 → 转回来 → 推眼镜时微微抬 → 托着下巴歪一点"""
    yaw=key(f,[(8,-9),(22,31),(40,33),(55,-7),(66,-5),(79,-3),(90,6),(106,7),(118,-9)]); pit=key(f,[(8,-9),(15,-5),(24,-8),(40,-9),(48,-5),(57,-10),(70,-7),(76,-2.5),(90,-6),(106,-7),(118,-9)]); rol=key(f,[(8,0),(20,-3),(40,-3),(54,1.5),(70,0),(90,-9),(106,-9.5),(119,0)]); pit+=.5*sn(f,2,.1)+.25*sn(f,5,.3); yaw+=.5*sn(f,3,.2)
    return eul(0,0,yaw)@eul(0,rol,0)@eul(pit,0,0)
def rig(f):
    """这一帧所有骨头。返回 (身体骨头, 头, {边:(手的R,腕,手指角度)}, 眼镜滑下多少, 呼吸)"""
    c=cache(); br=sn(f,2,-.05); lean=key(f,[(10,0),(26,1.),(42,1.),(56,-.4),(74,-.2),(90,1.8),(106,1.9),(119,0)]); tw=key(f,[(10,0),(28,3.5),(42,3.5),(57,0),(90,2.),(106,2.),(119,0)]); side=key(f,[(10,0),(70,0),(91,-2.2),(106,-2.2),(119,0)])
    C=eul(-lean-.35*br,side,tw); pv=np.array([0,-.04,-.86]); lift=np.array([0,-.0006*br,.0032*br]); chest=(C,pv-C@pv+lift); ap=lambda T,p: T[0]@p+T[1]
    Rh=C@headT(f); nk=ap(chest,HP); hT=(Rh,nk+Rh@(HC-HP)-np.zeros(3)); ap(hT,np.zeros(3))
    slide=key(f,[(0,.0022),(60,.0046),(72,.0050),(77,-.0006),(84,.0)])
    B=[(np.eye(3),np.zeros(3)),chest]; hands={}
    st=key(f,[(3,0),(57,0),(70,2),(73,2),(77,2.35),(80,2.35),(91,4),(105,4),(117,6)]); st=0 if (f%P>=117 or f%P<=57) else st
    for sd in (-1,1):
        S0,E0,W0=c[f'arm{sd}']; tap=typing(f,sd); type_=(np.array([sd*.108+tap['x'],.365+tap['y'],pbody.KEYZ if hasattr(pbody,'KEYZ') else KEYZ])+[0,0,.052+tap['z']],hframe((-sd*.16,1,-.16+tap['p']),(-sd*.10,.12,1)),pose('type')+tap['a'])
        if sd==-1 and st>0:
            hp=lambda p: hT[0]@np.array(p)+hT[1]; Bp,Jp=pbody.fk(unpose(pose('push'))); Rp=hT[0]@hframe((.42,-.06,.90),(-.62,.72,.25)); tip=Jp[0]+Bp[3][0]@np.array([0,.004,-.010]); push=(hp((-.150,.176+.004*min(max(st-2,0)/.35,1),-.086+.012*min(max(st-2,0)/.35,1)))-Rp@tip,Rp,pose('push'))
            Rc=Rh@hframe((.10,.10,1),(-1,.42,.12)); chin=(hp((-.158,.090,-.128))-Rc@np.array([-.004,.062,-.020]),Rc,pose('chin')); mid=(np.array([-.215,.375,-.36]),hframe((.15,.45,.9),(-.55,.6,.5)),pose('air')); mid2=(np.array([-.225,.36,-.36]),hframe((.10,.75,.55),(-.60,-.05,.8)),pose('air')); out=(push[0]+C@np.array([-.030,.045,-.030]),Rp@eul(8,0,0),pose('air'))
            K=[type_,mid,push,out,chin,mid2,type_]; W,Rw,fi=blend(K,st)
        else: W,Rw,fi=type_
        shr=np.array([sd*0,.012,.016])*(ss(np.array(min(st,6-st)/2)) if sd==-1 else 0); S=ap(chest,S0)+shr; po=np.array([sd*.85,-.15,-1.]) if sd==1 or st==0 else np.array([-.85,-.15,-1.])*(1-ss(np.array(min(st,6-st)/2)))+np.array([-.42,.12,-1.])*ss(np.array(min(st,6-st)/2))
        cu=W-Rw@np.array([0,.012,0]); E=elbow(S,cu,po)
        if np.linalg.norm(cu-S)>(L1+L2)*.995: cu=S+nrm(cu-S)*(L1+L2)*.995
        def fr(a,b,c_): x=nrm(b-a); z=nrm(np.cross(b-a,c_-b)); return np.stack([x,np.cross(z,x),z],1)
        F0,F1=fr(S0,E0,W0),fr(S,E,cu); R1=F1@F0.T
        G0,G1=(lambda F,a,b: np.stack([nrm(b-a),np.cross(F[:,2],nrm(b-a)),F[:,2]],1))(F0,E0,W0),(lambda F,a,b: np.stack([nrm(b-a),np.cross(F[:,2],nrm(b-a)),F[:,2]],1))(F1,E,cu); R2=G1@G0.T; B+=[(R1,S-R1@S0),(R2,E-R2@E0)]; hands[sd]=(Rw,W,fi)
    return B,hT,hands,slide,br
def blend(K,s):
    """在一串手的姿势之间走：位置过中间点走弧线（不停顿），朝向球面插值"""
    i=min(int(s),len(K)-2); t=s-i; P_=[k[0] for k in K]; a,b=P_[i],P_[i+1]; ma=(P_[i+1]-P_[i-1])*.5 if i%2==1 else 0*a; mb=(P_[i+2]-P_[i])*.5 if (i+1)%2==1 and i+2<len(P_) else 0*a
    if i%2==0: ma=(b-a)*.6
    else: mb=(b-a)*.6
    h=t*t*(3-2*t); p=(2*t**3-3*t*t+1)*a+(t**3-2*t*t+t)*ma+(-2*t**3+3*t*t)*b+(t**3-t*t)*mb; q0,q1=quat(K[i][1]),quat(K[i+1][1]); q1=q1 if q0@q1>0 else -q1; th=math.acos(min(q0@q1,1)); q=q0 if th<1e-4 else (math.sin((1-t)*th)*q0+math.sin(t*th)*q1)/math.sin(th); w,x,y,z=nrm(q); R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]); return p,R,K[i][2]+(K[i+1][2]-K[i][2])*h
_T={-1:[(3,1),(7,0),(10,2),(15,1),(18,3),(24,0),(27,1),(33,2),(36,0),(41,1),(44,3),(48,0),(51,2),(55,1)],1:[(1,0),(5,2),(9,1),(13,0),(16,2),(21,1),(25,3),(29,0),(34,1),(38,2),(43,0),(46,1),(50,2),(54,0),(58,1),(62,0),(84,0),(93,0),(97,1),(102,0),(108,2),(112,0),(116,1)]}
def typing(f,sd):
    """敲键：每次一根手指快下慢起，手掌跟着沉一点。时间表写死，一圈一样"""
    a=np.zeros(21); z=0; x=0; f=f%P
    for t,i in _T[sd]:
        d=(f-t+P/2)%P-P/2
        if -3<d<5: h=ss(np.array((d+3)/3)) if d<0 else 1-ss(np.array(d/5)); a[i*3]+=math.radians(17)*h; a[i*3+1]+=math.radians(5)*h; z-=.0035*h; x+=(i-1.5)*.0012*h*-sd
    return dict(a=a,z=z+.0015*sn(f,4,.2),x=x+.004*sn(f,3,.1*sd),y=.003*sn(f,2,.3*sd),p=.03*sn(f,3,.4))
def build(f,M,motion=True,lod=0):
    """第 f 帧会动的部件。返回 (Mesh, v_next)：v_next 是半帧快门合上时的顶点，直接给 set_dynamic。motion=False 时 v_next 是 None"""
    f=(f-PH)%P; me=Mesh(); vs=verts(f)
    for k,v,n,F in vs: me.add(v,F,M['man_'+k],n)
    if not motion: return me,None
    nx=verts(f+.5); ns=len(screens(f)); q=[v for _,v,_,_ in nx[:-ns]]+[v for _,v,_,_ in vs[-ns:]]      # 屏幕上滚动的行数会变，不做运动模糊
    return me,np.concatenate(q).astype(f4)
def verts(f):
    c=cache(); B,hT,hands,sl,br=rig(f); O=[]; w=lambda v,n: ((v@RW.T+RO).astype(f4),(n@RW.T).astype(f4))
    def out(k,v,n,q): O.append((k,*w(v,n),c[q+'.f'].astype(np.int64)))
    v,n=c['body.v'],c['body.n']; W=c['body.W']; v=v+n*(W[:,1:2]*.0016*br); v,n=skin(v,n,W,B); out('hood',v,n,'body')
    for k,m in (('h_skin','skin'),('h_hair','hair'),('h_frame','gl'),('h_lens','lens')):
        v,n=c[k+'.v'],c[k+'.n']; v=v+np.array([0,.5*sl,-sl],f4) if m in('gl','lens') else v; out(m,v@hT[0].T+hT[1],n@hT[0].T,k)
    B0,_=pbody.fk(pbody.RESTP)
    for sd in (-1,1):
        R,p,a=hands[sd]; B1,_=pbody.fk(unpose(a)); T=[(r1@r0.T,o1-r1@r0.T@o0) for (r0,o0),(r1,o1) in zip(B0,B1)]; v,n=skin(c['hand.v'],c['hand.n'],c['hand.W'],T); mi=np.array([-sd,1,1.],f4); out('skin',(v*mi)@R.T+p,(n*mi)@R.T,'hand')
    for k,v,n,F in screens(f): O.append((k,v,n,F))
    return O
# ── 屏幕里的内容：只有抽象线条 ──
_S=np.random.default_rng(3); _ROWS=[]
for _ in range(24):
    x=.02+.055*int(_S.integers(0,4)); r=[]
    for _ in range(int(_S.integers(1,5))): L=float(_S.uniform(.05,.26)); r.append((x,min(L,.92-x),int(_S.choice([0,1,1,1,2,3],p=[.24,.18,.18,.18,.16,.06])))); x+=L+.025; 
    _ROWS.append([q for q in r if q[0]<.86 and q[1]>.03])
def pill(x,z,L,h,n=5):
    """一根圆头短线，(x,z) 左端，L 长，h 半粗。平面，朝 -Y"""
    a=np.linspace(math.pi/2,3*math.pi/2,n+1); P_=np.concatenate([np.stack([x+h+h*np.cos(a),z+h*np.sin(a)],1),np.stack([x+max(L-h,h)-h*np.cos(a),z-h*np.sin(a)],1)]); v=np.stack([P_[:,0],0*P_[:,0],P_[:,1]],1); m=len(v); return v,np.array([[0,i,i+1] for i in range(1,m-1)]),np.tile([[0,-1.,0]],(m,1))
def screens(f):
    f=f%P; G={k:[] for k in ('l0','l1','l2','l3')}; pu=lambda s,k,m: G[k].append(xf(xf(m,scrR(SCR[s]),SCR[s]['c']+scrR(SCR[s])@np.array([0,-.0035,0])),RW,RO)); K=['l0','l1','l2','l3']
    # 主屏：一行行长短线往上滚，正好滚一圈；左边一条细栏
    w,h=SCR[0]['w'],SCR[0]['h']; N=len(_ROWS); st=.0245; H=N*st; off=(f/P)*H*.5*2
    for i,r in enumerate(_ROWS):
        z=h-.030-((i*st-off)%H)
        if z<-h+.022 or z>h-.034: continue
        for x,L,c in r: pu(0,K[c],pill(-w+.085+x*(2*w-.11),z,L*(2*w-.11),.0042))
    for i in range(7): pu(0,'l1',pill(-w+.020,h-.040-i*.030,.034 if i%3 else .044,.0032))
    pu(0,'l3',pill(-w+.020,-h+.030,.030+.016*(.5+.5*sn(f,2)),.0042)); pu(0,'l1',pill(-w+.02,h-.0145,.09,.0036)); pu(0,'l1',pill(w-.12,h-.0145,.10,.0036))
    # 副屏：两条慢慢起伏的曲线、一圈转着的弧、几根柱子
    w,h=SCR[1]['w'],SCR[1]['h']; x=np.linspace(-w+.03,w-.03,70)
    for k,a,p,z0,th in (('l0',.030,0,.055,.0032),('l1',.020,.35,.035,.0026)):
        z=z0+a*np.sin(x*22+2*math.pi*(f/P+p))+a*.45*np.sin(x*41-4*math.pi*(f/P)+p*9); Q=np.stack([np.stack([x,0*x,z+th],1),np.stack([x,0*x,z-th],1)],1); pu(1,k,(Q.reshape(-1,3),grid_faces(70,2),np.tile([[0,-1.,0]],(140,1))))
    for r,k,a0,L,sp in ((.040,'l2',0,4.2,1),(.028,'l3',2,2.4,-1),(.052,'l1',4,5.2,1)):
        t=np.linspace(0,L,50)+a0+sp*2*math.pi*f/P; Q=np.stack([np.stack([.125+q*np.cos(t),0*t,-.070+q*np.sin(t)],1) for q in (r-.0032,r+.0032)],1); pu(1,k,(Q.reshape(-1,3),grid_faces(50,2),np.tile([[0,-1.,0]],(100,1))))
    for i in range(9): q=.018+.050*(.5+.5*math.sin(i*1.7+2*math.pi*(f/P*(1+i%2)+i*.13))); pu(1,K[[1,0,1,2,1,0,1,1,0][i]],xf(pill(0,0,q,.0055),np.array([[0,0,-1.],[0,1,0],[1,0,0]]).T@np.eye(3) if 0 else np.array([[0,0,1.],[0,1,0],[-1,0,0]]).T,(-w+.045+i*.022,0,-h+.028)))
    out=[]
    for k,l in G.items(): v,F,n=join(l); out.append(('%s'%k,v.astype(f4),F,n.astype(f4)))
    return [(k,v,n,F) for k,v,F,n in out]
# ── 灯 ──
CY=np.array((.10,.80,1.0))
def L(c,n,hw,hh,col,expo=1,glow=0,up=(0,0,1)):
    l=np.zeros((),LIGHT); n=nrm(n); u=np.cross(up,n); u=nrm(u) if np.linalg.norm(u)>1e-3 else np.array([1.,0,0]); l['c'],l['n'],l['u'],l['hw'],l['hh'],l['expo'],l['col'],l['glow']=c,n,u,hw,hh,expo,col,glow; return l
def lights(gain=1.0):
    """主光是两块屏的青光；屏后一道光把后墙洗亮，人的剪影才出得来；顶上一片很暗的蓝；窗台小圆灯一点暖金。最后一条是漏到窗外的弱光（glow=1）"""
    o=[]
    for s,k,c in ((SCR[0],19,(.24,.86,1.)),(SCR[1],16,(.14,.66,1.))): R=RW@scrR(s); o.append(L(RW@s['c']+RO+R@np.array([0,-.012,0]),R@np.array([0,-1,0]),s['w'],s['h'],np.array(c)*k,1.3))
    bc=RW@np.array([-.16,.99,-.30])+RO; o.append(L(bc,(-.22,1,.10),.36,.04,np.array((.07,.66,1.))*30,1.))
    o.append(L((2.02,2.9,-1.0),(.35,.2,1),.08,.08,np.array((.06,.75,.85))*15,1.))                            # 大叶子盆后面往上打
    o.append(L((3.6,1.9,1.55),(0,0,-1),1.2,1.3,np.array((.10,.26,.60))*.09,1.))                               # 顶上的暗蓝
    o.append(L((4.90,1.75,1.30),(-1,-.22,-.62),.05,.40,np.array((.16,.40,1.))*16,2.))                          # 右上往下的蓝轮廓光，勾头发和肩
    p=LAMP
    for n,k in (((-.35,1,.45),26),((-1,.10,.15),20),((-.2,-1,.35),14),((.9,.5,.3),12)): n=nrm(n); o.append(L(p+n*.046,n,.030,.030,np.array((1,.50,.17))*k,1.))
    n=nrm(RO+[0,0,-.22]-p); o.append(L(p+n*.05+[0,0,.03],n,.05,.05,np.array((1,.47,.17))*52,6.))             # 小圆灯朝他背上补的一把暖光，聚着，不洗到别处
    o.append(L((3.30,-.035,.05),(0,-1,0),.90,.70,np.array((.16,.80,1.))*.25,1.,1.))
    a=np.array(o,LIGHT); a['col']*=gain; return a
if __name__=='__main__':
    import time; t=time.time(); make(tuple(sys.argv[1:]) or ('head','body','hand','room')); print('缓存好了',round(time.time()-t,1),'秒',os.path.getsize(CACHE)>>20,'MB')
