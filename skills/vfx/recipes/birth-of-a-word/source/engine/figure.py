"""小家伙 v2「夜灯」：平滑相融的距离场捏出整块软胶身体，再挂骨头摆姿势。
休止姿态：脚底 z=0，正面朝 -y，手臂斜着往外伸（方便上举下垂都不穿帮）。
- 换长相只改 体型 表；每种体型自带脸、字、灯、手臂、灯芯的位置。
- 手臂是「给手一个去处」：左手外/前/上 是手心相对肩膀的位置，单位是臂长（外=离开身体，前=朝脸的方向，上=往上），
  肩、肘、腕自动算（两段反解），够不着就拉长一点，软胶嘛。左肘 是手肘绕手臂轴转多少（0 朝下外，正往上抬）。
- 灯芯（头顶那截）两节骨头：芯弯 前后、芯侧 左右，耷拉或竖起来都靠它。"""
import numpy as np, os, hashlib
from skimage import measure
骨=['根','腰','头','左肩','左上','左肘','左下','左手','右肩','右上','右肘','右下','右手','左腿','右腿','芯一','芯二'];NB=len(骨)
# 身: [(圆心,三个半径),...] 相融；顶: 灯芯路径点和粗细；环: 提环(中心高,半径,粗)
体型={
 '火苗':dict(身=[((0,0,.46),(.45,.41,.40)),((0,0,.90),(.385,.355,.36))],融=.22,顶=[(0,0,1.15),(0,.02,1.34),(.04,.03,1.47),(.11,.03,1.54)],顶粗=[.15,.088,.058,.045],
   臂根=(.40,-.03,.66),臂长=.42,臂粗=.072,手粗=.098,腿距=.18,腿粗=.135,脚长=.19,眼距=.165,眼高=.93,眼径=.105,字高=.46,半高=.150,窗=(.36,.23),灯高=.46,颈=.70,腰=.30),
 '汤圆':dict(身=[((0,0,.49),(.60,.53,.41)),((0,0,.70),(.50,.45,.37))],融=.18,顶=[(0,0,1.04),(0,0,1.15),(0,0,1.19)],顶粗=[.10,.062,.082],
   臂根=(.56,-.04,.58),臂长=.36,臂粗=.085,手粗=.108,腿距=.24,腿粗=.145,脚长=.19,眼距=.205,眼高=.82,眼径=.098,字高=.40,半高=.165,窗=(.41,.225),灯高=.44,颈=.60,腰=.28),
 '蜡烛':dict(身=[((0,0,.44),(.37,.345,.38)),((0,0,.86),(.335,.31,.62)),((0,0,1.24),(.335,.31,.36))],融=.20,顶=[(0,0,1.56),(0,0,1.72),(.035,0,1.82)],顶粗=[.075,.036,.060],
   臂根=(.335,-.03,.88),臂长=.46,臂粗=.062,手粗=.088,腿距=.155,腿粗=.12,脚长=.18,眼距=.138,眼高=1.24,眼径=.095,字高=.58,半高=.125,窗=(.295,.205),灯高=.60,颈=.95,腰=.40),
 '灯泡':dict(身=[((0,0,.92),(.52,.475,.45)),((0,0,.40),(.345,.32,.31))],融=.20,顶=[(0,0,1.33),(0,0,1.44),(0,.01,1.52)],顶粗=[.13,.075,.036],
   臂根=(.365,-.03,.54),臂长=.40,臂粗=.068,手粗=.095,腿距=.155,腿粗=.12,脚长=.17,眼距=.205,眼高=.90,眼径=.120,字高=.38,半高=.120,窗=(.285,.185),灯高=.42,颈=.62,腰=.26),
 '提灯':dict(方=((0,0,.70),(.43,.385,.56),.30),身=[],融=.15,环=(1.37,.115,.036),顶=[(0,0,1.22),(0,0,1.27)],顶粗=[.15,.12],
   臂根=(.41,-.03,.70),臂长=.42,臂粗=.074,手粗=.100,腿距=.20,腿粗=.14,脚长=.19,眼距=.175,眼高=.97,眼径=.100,字高=.50,半高=.155,窗=(.355,.235),灯高=.50,颈=.74,腰=.32),
 # 主角：头大肚子小，四肢细，灯芯最长也最软
 '不是':dict(身=[((0,0,.375),(.345,.32,.315)),((0,0,.80),(.420,.39,.365))],融=.17,顶=[(0,0,1.07),(0,.01,1.24),(.02,.02,1.40),(.06,.02,1.54)],顶粗=[.15,.088,.056,.052],
   臂根=(.325,-.03,.53),臂长=.40,臂粗=.058,手粗=.090,腿距=.145,腿粗=.115,脚长=.165,眼距=.178,眼高=.785,眼径=.124,字高=.375,半高=.140,窗=(.305,.200),灯高=.39,颈=.56,腰=.25),
}
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1);return b*(1-h)+a*h-k*h*(1-h)
def cap(P,a,b,ra,rb): a,b=np.array(a,float),np.array(b,float);pa=P-a;ba=b-a;h=np.clip((pa@ba)/(ba@ba),0,1);return np.linalg.norm(pa-h[...,None]*ba,axis=-1)-(ra+(rb-ra)*h)
def ell(P,c,r): q=(P-np.array(c))/np.array(r);k0=np.linalg.norm(q,axis=-1);k1=np.linalg.norm(q/np.array(r),axis=-1);return k0*(k0-1)/np.maximum(k1,1e-6)
def rbox(P,c,b,r): q=np.abs(P-np.array(c))-(np.array(b)-r);return np.linalg.norm(np.maximum(q,0),axis=-1)+np.minimum(q.max(-1),0)-r
臂向=np.array([.92,-.13,.30]);臂向/=np.linalg.norm(臂向)
def 关节(d): S=np.array(d['臂根'],float);return S,S+臂向*d['臂长']*.5,S+臂向*d['臂长']
def 身场(P,d):
    """只有躯干和头的距离场"""
    b=None
    for c,r in d['身']: e=ell(P,c,r)*.95;b=e if b is None else smin(b,e,d['融'])
    if d.get('方'): e=rbox(P,*d['方']);b=e if b is None else smin(b,e,d['融'])
    return b
def 推出(P,d,隙,轮=5):
    """把手或手肘推到身体外面，贴着但不穿进去"""
    P=P.copy()
    for _ in range(轮):
        f=身场(P,d);G=np.stack([身场(P+.01*np.eye(3)[i],d)-身场(P-.01*np.eye(3)[i],d) for i in range(3)],1);G/=np.linalg.norm(G,axis=1,keepdims=True)+1e-9;P+=G*np.clip(隙-f,0,.2)[:,None]
    return P
def 场(P,d,指=0):
    """返回距离、部件号（0 身体 1 四肢）。指: 1 右手伸出食指，-1 左手，0 没有"""
    b=身场(P,d)
    for i in range(len(d['顶'])-1): b=smin(b,cap(P,d['顶'][i],d['顶'][i+1],d['顶粗'][i],d['顶粗'][i+1]),.09 if i==0 else .03)
    if d.get('环'): z,R,r=d['环'];q=np.sqrt(P[...,0]**2+(P[...,2]-z)**2)-R;b=smin(b,np.sqrt(q*q+P[...,1]**2)-r,.05)
    S,E,H=关节(d);D=b.copy();part=np.zeros(b.shape,np.uint8);lim=np.full(b.shape,9.);w,hr=d['臂粗'],d['手粗']
    for s in(-1,1):
        m=np.array([s,1,1]);u=臂向*m;a=smin(cap(P,S*m-u*.10,E*m,w*1.30,w*1.05),cap(P,E*m,H*m,w*1.05,w*1.0),.03)
        f=np.array([0,-1.,0]);f=f-u*(f@u);f/=np.linalg.norm(f)             # 手掌朝前的方向
        up=np.cross(f,u)*(-s);up=up if up[2]>0 else -up
        hand=ell(P,H*m,(hr*1.12,hr*.88,hr*1.02));a=smin(a,hand,.06)
        a=smin(a,cap(P,H*m+up*hr*.35,H*m+up*hr*1.02+u*hr*.10+f*hr*.30,hr*.40,hr*.33),.045)  # 拇指
        if 指==s: a=smin(a,cap(P,H*m+u*hr*.5,H*m+u*hr*2.35,hr*.46,hr*.38),.035)
        D=smin(D,a,.07);lim=np.minimum(lim,a);lw=d['腿粗']
        f=ell(P,(s*d['腿距'],-.055,lw*.70),(lw,d['脚长'],lw*.70));l=cap(P,(s*d['腿距'],0,.12),(s*d['腿距'],0,.30),lw*.78,lw*.85);f=smin(f,l,.06);D=smin(D,f,.06);lim=np.minimum(lim,f)
    part[(lim<b-.02)&(b>-.02)]=1;return D,part
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def 权重(V,d):
    W=np.zeros((len(V),NB));S,E,H=关节(d);z=V[:,2];w1=ss(d['腰']-.20,d['腰']+.16,z);w2=ss(d['颈']-.16,d['颈']+.20,z);W[:,0]=1-w1;W[:,1]=w1*(1-w2);W[:,2]=w1*w2
    hr,wr=d['手粗'],d['臂粗']
    for i,s in((3,-1),(8,1)):
        m=np.array([s,1,1]);A=S*m;u=臂向*m;L=d['臂长'];t=(V-A)@u/L;dist=np.linalg.norm(V-A-np.outer(np.clip((V-A)@u,0,None),u),axis=1);side=V[:,0]*s>0
        rr=wr*1.6+(hr*1.9-wr*1.6)*ss(.5,.85,t);rad=ss(rr*1.75,rr,dist);arm=ss(-.16,.30,t)*rad*side;W*=(1-arm)[:,None]
        c1,c2,c3,c4=ss(.02,.32,t),ss(.34,.50,t),ss(.50,.66,t),ss(.76,.92,t)
        for j,w in enumerate([1-c1,c1*(1-c2),c2*(1-c3),c3*(1-c4),c4]): W[:,i+j]+=arm*w
    for i,s in((13,-1),(14,1)): leg=ss(.30,.13,z)*ss(-.02,.08,V[:,0]*s);W*=(1-leg)[:,None];W[:,i]+=leg
    t=np.array(d['顶']);z0,z1=t[0][2],t[-1][2]
    if z1-z0>.09: q=ss(z0-.02,z0+.35*(z1-z0),z)*(np.abs(V[:,0])<.3);q2=ss(z0+.35*(z1-z0),z0+.75*(z1-z0),z);W*=(1-q)[:,None];W[:,15]+=q*(1-q2);W[:,16]+=q*q2
    return W/W.sum(1,keepdims=True)
_缓=os.environ['BW_HOME']+'/mesh'
def 造型(名,res=.03,指=0):
    """返回 P,N,R,T,部件,权重。res 越小越细：主角特写 .010，近景 .020，中景 .042，远景 .085。算过的存盘"""
    d=体型[名];k=hashlib.md5((repr(sorted(d.items()))+f'{res}{指}{NB}v10').encode()).hexdigest()[:12];f=f'{_缓}/{k}.npz'
    if os.path.exists(f): z=np.load(f);return z['V'],z['N'],z['V'].copy(),z['T'],z['p'],z['W']
    tp=max(p[2] for p in d['顶'])+.12;tp=max(tp,d['环'][0]+.2 if d.get('环') else 0)
    g=[np.arange(-1.12,1.12+res,res),np.arange(-.66,.66+res,res),np.arange(-.08,tp+res,res)];X=np.stack(np.meshgrid(*g,indexing='ij'),-1).astype(np.float32);sh=X.shape[:3]
    D=np.concatenate([场(c,d,指)[0] for c in np.array_split(X.reshape(-1,3),max(1,X.size//3000000))]).reshape(sh);V,T,_,_=measure.marching_cubes(D,0,spacing=(res,)*3);V=V.astype(float)+[g[0][0],g[1][0],g[2][0]];e=min(res*.4,.005)
    for _ in range(2): G=np.stack([场(V+e*np.eye(3)[i],d,指)[0]-场(V-e*np.eye(3)[i],d,指)[0] for i in range(3)],1)/(2*e);l=np.linalg.norm(G,axis=1,keepdims=True)+1e-9;V=V-np.clip(场(V,d,指)[0][:,None]/l**2,-res,res)*G
    N=G/l;a=V[T];fn=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);T=T[:,::-1] if (fn*N[T].mean(1)).sum(1).mean()<0 else T
    pv=场(V,d,指)[1];part=(pv[T].sum(1)>=2).astype(np.uint8);W=权重(V,d);T=np.ascontiguousarray(T,np.int32);os.makedirs(_缓,exist_ok=True);tmp=f'{f}.{os.getpid()}.tmp.npz';np.savez(tmp,V=V.astype(np.float32),N=N.astype(np.float32),T=T,p=part,W=W.astype(np.float32));os.replace(tmp,f);return V,N,V.copy(),T,part,W
姿=['x','y','z','朝向','仰','歪','大小','压扁','前倾','侧弯','扭','点头','歪头','转头','左手外','左手前','左手上','左肘','左腕','右手外','右手前','右手上','右肘','右腕','左腿','右腿','左提','右提','左迈','右迈','芯弯','芯侧'];K={k:i for i,k in enumerate(姿)}
def 空姿(n):
    a=np.zeros((n,len(姿)));a[:,K['大小']]=1;a[:,K['压扁']]=1
    for s in'左右':a[:,K[s+'手外']]=.36;a[:,K[s+'手前']]=.12;a[:,K[s+'手上']]=-.90
    return a
def _R(ax,a):
    c,s=np.cos(a),np.sin(a);M=np.zeros((len(a),4,4));M[:,3,3]=1;i=[(1,2),(2,0),(0,1)][ax];M[:,ax,ax]=1;M[:,i[0],i[0]]=c;M[:,i[1],i[1]]=c;M[:,i[0],i[1]]=-s;M[:,i[1],i[0]]=s;return M
def _T(v,n): M=np.tile(np.eye(4),(n,1,1));M[:,:3,3]=v;return M
def _nr(v): return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
def _转(a,b):
    """把单位向量 a 转到 b 的最小旋转，n×3×3"""
    v=np.cross(a,b);c=np.sum(a*b,-1);k=1/np.maximum(1+c,.02);Z=np.zeros_like(c);S=np.stack([np.stack([Z,-v[:,2],v[:,1]],-1),np.stack([v[:,2],Z,-v[:,0]],-1),np.stack([-v[:,1],v[:,0],Z],-1)],1);return np.eye(3)+S+np.matmul(S,S)*k[:,None,None]
def _轴转(ax,a): Z=np.zeros(len(a));S=np.stack([np.stack([Z,-ax[:,2],ax[:,1]],-1),np.stack([ax[:,2],Z,-ax[:,0]],-1),np.stack([-ax[:,1],ax[:,0],Z],-1)],1);s,c=np.sin(a)[:,None,None],np.cos(a)[:,None,None];return np.eye(3)+S*s+np.matmul(S,S)*(1-c)
def 骨阵(p,d,world=True):
    """p: n×姿势 → n×骨×12。角度全用弧度。转头、扭、朝向 正 = 从上往下看逆时针；点头、前倾、芯弯 正 = 往前低。压扁: 竖向比例，体积守恒。"""
    d=体型[d] if isinstance(d,str) else d;n=len(p);g=lambda k:p[:,K[k]];S,E,H=关节(d);mul=np.matmul
    sz=g('压扁');sx=1/np.sqrt(np.maximum(sz,.05));Sc=np.zeros((n,4,4));Sc[:,0,0]=sx;Sc[:,1,1]=sx;Sc[:,2,2]=sz;Sc[:,3,3]=1
    if world: s=g('大小');Sc[:,:3]*=s[:,None,None];root=mul(mul(_T(p[:,:3],n),_R(2,g('朝向'))),mul(mul(_R(0,g('仰')),_R(1,g('歪'))),Sc))
    else: root=Sc
    piv=lambda c,M:mul(mul(_T(np.array(c),n),M),_T(-np.array(c),n))
    waist=mul(root,piv((0,0,d['腰']),mul(mul(_R(0,g('前倾')*.55),_R(1,g('侧弯')*.55)),_R(2,g('扭')*.5))))
    head=mul(waist,piv((0,0,d['颈']),mul(mul(_R(2,g('扭')*.5+g('转头')),_R(0,g('前倾')*.45+g('点头'))),_R(1,g('侧弯')*.45+g('歪头')))))
    B=np.zeros((n,NB,4,4));B[:,0]=root;B[:,1]=waist;B[:,2]=head;L=d['臂长']
    for j,s,A in((3,-1,'左'),(8,1,'右')):
        m=np.array([s,1,1]);u=np.tile(臂向*m,(n,1));sh=S*m;tg=np.stack([s*g(A+'手外'),-g(A+'手前'),g(A+'手上')],1);lift=ss(.0,.9,tg[:,2])[:,None]*np.array([s*.03,0,.05]);tg=(推出(sh+lift+tg*L,d,d['手粗']*.86)-sh-lift)/L;dist=np.linalg.norm(tg,axis=1);dist=np.maximum(dist,.12);dv=tg/dist[:,None];st=np.maximum(1.,dist/.995);r=np.minimum(dist/st,.995)
        S2=sh+lift                    # 手举高时肩膀跟着往外往上提，别穿进头里
        cosA=np.clip(r,0,.999);sinA=np.sqrt(1-cosA**2)                                        # 两段等长 .5：肩处夹角 cos = r
        pole=np.tile(np.array([s*.75,.25,-.65]),(n,1));pole=pole-dv*np.sum(pole*dv,1,keepdims=True);pole=_nr(pole);ax=dv*s;pole=np.einsum('nij,nj->ni',_轴转(ax,g(A+'肘')),pole)
        d1=_nr(dv*cosA[:,None]+pole*sinA[:,None]);el=推出(S2+d1*(.5*L*st)[:,None],d,d['臂粗']*.55,3);ha=S2+dv*(dist*L)[:,None];d1=_nr(el-S2);st1=np.linalg.norm(el-S2,axis=1)/(.5*L);st2=np.linalg.norm(ha-el,axis=1)/(.5*L);d2=_nr(ha-el)
        R1=_转(u,d1);Rh=_转(u,_nr(u+d1));Rb=mul(_转(d1,_nr(d1+d2)),R1);R2=mul(_转(d1,d2),R1);R3=mul(_轴转(d2,g(A+'腕')*s),R2)
        def bone(R,pos,rest,stre):
            M=np.zeros((n,4,4));M[:,3,3]=1;U=np.einsum('ni,nj->nij',u,u);Sx=np.eye(3)+U*(stre-1)[:,None,None];R=mul(R,Sx);M[:,:3,:3]=R;M[:,:3,3]=pos-np.einsum('nij,j->ni',R,rest);return mul(waist,M)
        o=np.ones(n);mE=(关节(d)[1])*m;mH=(关节(d)[2])*m
        B[:,j]=bone(Rh,S2*1.,sh,o);B[:,j+1]=bone(R1,S2,sh,st1);B[:,j+2]=bone(Rb,el,mE,o);B[:,j+3]=bone(R2,el,mE,st2);B[:,j+4]=bone(R3,ha,mH,o)
    for j,s,A in((13,-1,'左'),(14,1,'右')): B[:,j]=mul(root,mul(_T(np.stack([0*sz,-g(A+'迈'),g(A+'提')],1),n),piv((s*d['腿距'],0,.24),_R(0,-g(A+'腿')))))
    t=np.array(d['顶']);z0,z1=t[0][2],t[-1][2];B[:,15]=mul(head,piv((0,0,z0-.02),mul(_R(0,g('芯弯')*.5),_R(1,g('芯侧')*.5))));c2=(0,.01,z0+.5*(z1-z0));B[:,16]=mul(B[:,15],piv(c2,mul(_R(0,g('芯弯')*.6),_R(1,g('芯侧')*.6))));return B[:,:,:3,:].reshape(n,NB,12)
