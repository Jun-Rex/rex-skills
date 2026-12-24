"""手：用平滑相融的距离场捏出一只软胶手，挂 33 根骨头，能单独弯每一节手指。
坐标（右手，休止姿态）：手腕在原点，手指朝 +y，手背朝 +z，拇指在 -x 一侧。1 个单位 = 10 厘米。
左手 = 右手照镜子，所以所有姿势都按右手写，左手自动翻过去。

用法：
    手对=手模(res=.010)                       # 建网格并注册给渲染器（算过的会存盘）
    q=空手势(); q['食']=[屈1,展,屈2,屈3]        # 弧度，正数往掌心弯
    B=骨阵(q, 腕=(x,y,z), 朝=(偏航,俯仰,翻滚), 肘=(x,y,z))   # 右手坐标里算
    手对.放(右=B右, 左=B左)                      # 左手传「镜像后的右手」姿势
"""
import numpy as np, os, hashlib
from skimage import measure
from scipy.spatial.transform import Rotation as Rt
指=['拇','食','中','无','小']
# ---- 造型参数，换手型只改这里 ----
掌指=np.array([[-.19,.20,-.045],[-.300,.900,.020],[-.095,.955,.048],[.112,.905,.034],[.300,.785,-.012]])   # 每根手指第一个关节的位置
节长=np.array([[.41,.345,.225],[.430,.265,.165],[.470,.300,.175],[.440,.280,.170],[.345,.205,.150]])
节粗=np.array([[.155,.128,.110,.088],[.121,.106,.094,.079],[.123,.108,.096,.081],[.118,.103,.091,.078],[.106,.091,.082,.071]])
扇=np.radians([0,6,1,-4,-10])                          # 手指自然张开的扇形（绕 z，正数朝拇指侧）
绑=dict(拇=[.10,.10,.16,.16],食=[.24,.13,.36,.20],中=[.26,.03,.38,.20],无=[.27,-.09,.38,.20],小=[.26,-.21,.34,.20])   # 捏形体时就半弯着，弯和直都不容易塌
_ty=np.array([-.60,.76,-.25]);_ty/=np.linalg.norm(_ty);_tz=np.array([-.62,-.12,.77]);_tz-=_ty*(_tz@_ty);_tz/=np.linalg.norm(_tz)
拇座=np.stack([np.cross(_ty,_tz),_ty,_tz],1)               # 拇指自己的坐标架：y 沿拇指，z 是指甲朝向
NB=3+5*6                                               # 0 小臂 1 腕(半) 2 掌；每根手指 [半1,节1,半2,节2,半3,节3]
def Rx(a): c,s=np.cos(a),np.sin(a);return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def Ry(a): c,s=np.cos(a),np.sin(a);return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def Rz(a): c,s=np.cos(a),np.sin(a);return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def 空手势(): return {k:np.array(v,float) for k,v in dict(拇=[.05,0,.12,.12],食=[.25,0,.30,.18],中=[.28,0,.34,.20],无=[.32,0,.36,.20],小=[.34,0,.34,.20]).items()}
def 指链(i,q):
    """第 i 根手指在手掌坐标里的四个关节点和三节的朝向。q=[屈1,展,屈2,屈3,(滚)]"""
    R=(拇座 if i==0 else Rz(扇[i]))@Rz(q[1])@Ry(q[4] if len(q)>4 else 0.)@Rx(-q[0]);p=掌指[i];P=[p];Rs=[R]
    for j in range(3):
        p=p+R[:,1]*节长[i,j];P.append(p)
        if j<2: R=R@Rx(-q[2+j]);Rs.append(R)
    return np.array(P),np.array(Rs)
# ---- 距离场 ----
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1);return b*(1-h)+a*h-k*h*(1-h)
def cone(P,a,b,ra,rb): pa=P-a;ba=b-a;h=np.clip((pa@ba)/(ba@ba),0,1);return np.linalg.norm(pa-h[...,None]*ba,axis=-1)-(ra+(rb-ra)*h)
def ell(P,c,r,R=None):
    q=P-np.array(c);q=q if R is None else q@R;q=q/np.array(r);k0=np.linalg.norm(q,axis=-1);k1=np.linalg.norm(q/np.array(r),axis=-1);return k0*(k0-1)/np.maximum(k1,1e-6)
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def 指场(P,i):
    J,R=指链(i,绑[指[i]]);r=节粗[i];D=cone(P,J[0],J[1],r[0],r[1]*.965)
    D=smin(D,cone(P,J[1],J[2],r[1]*.965,r[2]*.965),.03);D=smin(D,cone(P,J[2],J[3],r[2]*.965,r[3]),.03)
    L=节长[i,2];pc=J[2]+R[2]@np.array([0,L*.72,-r[3]*.20]);D=smin(D,ell(P,pc,(r[3]*1.02,L*.62,r[3]*.98),R[2]),.03)   # 指肚
    return D
def 甲片(i,nr=16,na=72):
    """一片指甲：贴着指面往外鼓一点，边沿往皮肤里收，自然压出一道细缝"""
    J,R=指链(i,绑[指[i]]);r=节粗[i][3];L=节长[i,2];w=r*(.66 if i else .74);c=L*.80+r*.10;h=L*.40+r*.36;f=lambda V:指场(V,i)
    ph=np.linspace(0,2*np.pi,na,endpoint=False);rho=np.linspace(0,1,nr+1)[1:]**.8;e=lambda x:np.sign(x)*np.abs(x)**.78
    q=np.concatenate([[[0,0]],np.stack([np.outer(rho,e(np.cos(ph))),np.outer(rho,e(np.sin(ph)))],-1).reshape(-1,2)]);rr=np.r_[0,np.repeat(rho,na)]
    X=lambda q,t:J[2]+(np.stack([q[:,0]*w*(1-.10*np.maximum(-q[:,1],0)),c+q[:,1]*h,t],1))@R[2].T
    def 面(q,rr):
        t=np.full(len(q),r*2.0)
        for _ in range(24): t=t-np.clip(f(X(q,t)),-.05,.05)*.9
        V=X(q,t);G=np.stack([f(V+.003*k)-f(V-.003*k) for k in np.eye(3)],1);G/=np.linalg.norm(G,axis=1,keepdims=True)+1e-9;return V+G*(.0085*(1-rr**5)-.006*rr**9)[:,None]
    V=面(q,rr);T=[[0,1+k,1+(k+1)%na] for k in range(na)]
    for a in range(nr-1):
        for k in range(na): A=1+a*na+k;B=1+a*na+(k+1)%na;T+=[[A,A+na,B],[B,A+na,B+na]]
    T=np.array(T);fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
    if (fn@R[2][:,2]).sum()<0: T=T[:,::-1];fn=-fn
    N=np.zeros_like(V)
    for k in range(3): np.add.at(N,T[:,k],fn)
    return V,N/(np.linalg.norm(N,axis=1,keepdims=True)+1e-12),T,rr,q[:,1]
def 掌场(P):
    r=[None,.140,.146,.138,.126];D=None
    base=np.array([[0,0,0],[-.135,.10,-.005],[-.045,.08,.012],[.05,.08,.008],[.135,.11,-.012]])
    for i in range(1,5):
        d=cone(P,base[i],掌指[i]-np.array([0,.035,.012]),.150,r[i]);D=d if D is None else smin(D,d,.10)
    D=smin(D,ell(P,(.02,.50,-.075),(.33,.46,.115)),.09)                 # 掌心的肉
    D=smin(D,ell(P,(-.235,.40,-.105),(.145,.30,.125),Rz(.42)),.10)       # 大鱼际
    D=smin(D,ell(P,(.215,.36,-.085),(.125,.31,.115),Rz(-.12)),.10)      # 小鱼际
    return D
def 臂场(P):
    Q=P.copy();Q[...,2]=Q[...,2]*1.34+.01;c1=cone(Q,np.array([0,.12,0.]),np.array([0,-.35,0.]),.212,.225);c2=cone(Q,np.array([0,-.30,0.]),np.array([0,-1.3,0.]),.222,.27);return smin(c1,c2,.08)*.87
def 场(P,细=True):
    d0=掌场(P);da=臂场(P);D=smin(d0,da,.16);ds=[]
    for i in range(5): ds.append(指场(P,i))
    F=ds[1]
    for i in(2,3,4): F=smin(F,ds[i],.040)                                  # 指缝：捏形体时手指张开着，根部融成一个小 U 形，弯起来不会撕开
    D=smin(D,F,.075);D=smin(D,ds[0],.13)                                 # 拇指根部要有虎口的弧
    if 细:
        for i in range(1,5): D=smin(D,ell(P,掌指[i]+np.array([0,-.03,.042]),(.070,.15,.075)),.10)   # 手背上四个指根的小包
    return D,d0,da,ds
def _法线(V,e=.004): return np.stack([场(V+e*np.eye(3)[k])[0]-场(V-e*np.eye(3)[k])[0] for k in range(3)],1)/(2*e)
def 手形(res=.010):
    key=hashlib.md5((open(__file__,encoding='utf8').read().split('# ---- 骨架')[0]+str(res)).encode()).hexdigest()[:10];d=os.environ['BW_HOME']+'/mesh';os.makedirs(d,exist_ok=True)
    fn=f'{d}/hand-{key}.npz'
    if os.path.exists(fn): z=np.load(fn);return [z[k] for k in 'PNRTDW']
    g=[np.arange(-.95,.72,res),np.arange(-1.0,1.95,res),np.arange(-.62,.34,res)];n=[len(a) for a in g];D=np.empty(n,np.float32)
    for x in range(0,n[0],8): X=np.stack(np.meshgrid(g[0][x:x+8],g[1],g[2],indexing='ij'),-1);D[x:x+8]=场(X.reshape(-1,3))[0].reshape(X.shape[:3])
    V,T,_,_=measure.marching_cubes(D,0,spacing=(res,)*3);V=V+[g[0][0],g[1][0],g[2][0]]
    A=_邻(V,T)
    for k in range(5): # 先贴回等值面，再沿表面摊匀，三角形就不会挤成褶子
        G=_法线(V);l=np.linalg.norm(G,axis=1,keepdims=True)+1e-9;V=V-np.clip(G/l**2*场(V)[0][:,None],-res*.7,res*.7)
        if k<3: L=A@V-V;n=G/l;V=V+.6*(L-n*(L*n).sum(1,keepdims=True))
    G=_法线(V);N=G/(np.linalg.norm(G,axis=1,keepdims=True)+1e-9);a=V[T];fnm=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);T=T[:,::-1] if (fnm*N[T].mean(1)).sum()<0 else T
    # 染色：指尖、指节偏粉，指甲偏亮。存进 R，材质 3 会拿它乘本色
    tint=np.ones((len(V),3));粉=np.array([1.10,.80,.76])
    def 抹(c,r,k): nonlocal tint;w=k*np.exp(-(np.linalg.norm(V-c,axis=1)/r)**2);tint=tint*(1-w[:,None])+粉*tint*w[:,None]
    for i in range(5):
        J,R=指链(i,绑[指[i]]);r=节粗[i];抹(J[3],r[3]*1.9,.8)
        for j in(1,2): 抹(J[j]+R[j][:,2]*r[j]*.8,r[j]*1.3,.25)
        if i: 抹(掌指[i]+np.array([0,0,.10]),.17,.32)
    part=np.zeros(len(T),np.uint8);W=权重(V,T);from scipy.spatial import cKDTree
    kd=cKDTree(V);n0=len(V);Vs,Ns,Rs,Ts,Ps,Ws=[V],[N],[tint],[T],[part],[W];o=n0
    for i in range(5):
        v,n,t,rr,q=甲片(i);d,ix=kd.query(v,4);w=1/(d+1e-4);w/=w.sum(1,keepdims=True);Ws.append((W[ix]*w[...,None]).sum(1).astype(np.float32))
        c=np.array([1.13,1.00,.97])*(1-.16*ss(.80,1.,rr)[:,None]*[.3,1,1])+np.array([.05,.08,.09])*ss(.55,.8,q)[:,None];Vs.append(v);Ns.append(n);Rs.append(c);Ts.append(t+o);Ps.append(np.full(len(t),2,np.uint8));o+=len(v)
    V,N,tint,T,part,W=[np.concatenate(x) for x in(Vs,Ns,Rs,Ts,Ps,Ws)]
    tmp=f'{fn}.{os.getpid()}.tmp.npz';np.savez(tmp,P=V,N=N,R=tint,T=T.astype(np.int32),D=part,W=W);os.replace(tmp,fn);return V,N,tint,T.astype(np.int32),part,W
def _邻(V,T):
    import scipy.sparse as sp
    nv=len(V);e=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]);A=sp.coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(nv,nv)).tocsr();A.data[:]=1;return sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
def 权重(V,T):
    """二次样条蒙皮：每个关节除了前后两根骨头，还有一根只转一半的骨头，弯到 90 度也不会瘪"""
    _,d0,da,ds=场(V,False);nv=len(V);W=np.zeros((nv,NB))
    tau=.030;g=np.stack([d0-.0]+[ds[i] for i in range(5)],1);g=np.exp(-np.maximum(g,0)/tau);g/=g.sum(1,keepdims=True)
    W[:,2]=g[:,0]
    for i in range(5):
        J,R=指链(i,绑[指[i]]);r=节粗[i];up=g[:,i+1].copy();par=2
        for j in range(3):
            n=(R[j][:,1]+(R[j-1][:,1] if j else (R[0][:,1] if i==0 else np.array([0,1.,0]))));n/=np.linalg.norm(n);k=r[j]*(1.05 if j else 1.25);a=ss(-k,k,(V-J[j])@n)
            W[:,par]+=up*(1-a)**2;W[:,3+i*6+j*2]+=up*2*a*(1-a);up=up*a*a;par=3+i*6+j*2+1
        W[:,par]+=up
    a=ss(-.24,.16,V[:,1]);palm=W.copy();W*=(a*a)[:,None];W[:,1]+=2*a*(1-a);W[:,0]+=(1-a)**2
    # 沿网格抹匀，去掉权重的硬边
    A=_邻(V,T)
    for _ in range(6): W=.5*W+.5*(A@W)
    W[W<1e-3]=0;return (W/W.sum(1,keepdims=True)).astype(np.float32)
# ---- 骨架 ----
def _M(R,p): M=np.eye(4);M[:3,:3]=R;M[:3,3]=p;return M
def _half(Ra,Rb): return Rt.from_rotvec(Rt.from_matrix(Rb@Ra.T).as_rotvec()*.5).as_matrix()@Ra
def _绕(R,p绑,p): return _M(R,p-R@p绑)                        # 把休止姿态里 p绑 这一点搬到 p，朝向 R
绑链=[指链(i,绑[指[i]]) for i in range(5)]
def 掌向(朝): y,p,r=朝;return Rz(y)@Rx(p)@Ry(r)                  # 偏航（正数朝左）、俯仰（正数指尖抬起）、翻滚（正数往小指侧倒）
def 骨阵(q,腕,朝=(0,0,0),肘=(.3,-3,0.)):
    """返回 NB×12 的骨骼矩阵。腕、肘是世界坐标，朝是手掌的朝向"""
    腕=np.array(腕,float);肘=np.array(肘,float);Rp=掌向(朝);y=腕-肘;y/=np.linalg.norm(y);z=Rp[:,2]*.5+np.array([0,0,.5]);z-=y*(z@y);z/=np.linalg.norm(z);Ra=np.stack([np.cross(y,z),y,z],1)
    B=np.zeros((NB,4,4));o=np.zeros(3);B[0]=_绕(Ra,o,腕);B[2]=_绕(Rp,o,腕);B[1]=_绕(_half(Ra,Rp),o,腕)
    for i in range(5):
        P,R=指链(i,q[指[i]]);P0,R0=绑链[i];pr=Rp
        for j in range(3):
            Rj=Rp@R[j]@R0[j].T;p=腕+Rp@P[j];B[3+i*6+j*2+1]=_绕(Rj,P0[j],p);B[3+i*6+j*2]=_绕(_half(pr,Rj),P0[j],p);pr=Rj
    return B[:,:3].reshape(NB,12),_M(Ra,腕)
def 指尖(q,腕,朝): # 五个指尖球心，世界坐标
    Rp=掌向(朝);return np.array([np.array(腕)+Rp@指链(i,q[指[i]])[0][3] for i in range(5)])
尖径=节粗[:,3]*1.0
def 够(i,q0,腕,朝,点):
    """逆解（直接算，不迭代，所以一帧一帧之间不会跳）：让第 i 根手指的指尖球心落到世界坐标 点。
    先侧摆对准方向，再弯后两节凑够距离，最后转指根。够不着就伸直朝着它。"""
    d=(拇座 if i==0 else Rz(扇[i])).T@(掌向(朝).T@(np.array(点,float)-np.array(腕,float))-掌指[i]);k=.8 if i==0 else .62;lim=.75 if i==0 else .40
    s=lim*np.tanh(-np.arctan2(d[0],max(d[1],.12))/lim);r=d[1]*np.cos(s)-d[0]*np.sin(s);h=d[2];D=np.hypot(r,h);L=节长[i]
    f=lambda p:L[0]+L[1]*np.exp(-1j*p)+L[2]*np.exp(-1j*p*(1+k))
    a,b=.10,1.9
    for _ in range(26): m=(a+b)/2;a,b=(m,b) if abs(f(m))>D else (a,m)
    p=(a+b)/2;return np.array([np.clip(np.angle(f(p))-np.arctan2(h,r),-.75,1.6),s,p,p*k,0.]),max(0.,float(D-abs(f(.10))))
镜=np.diag([-1.,1,1,1])
def 翻(B): return (镜@np.concatenate([B.reshape(-1,3,4),np.tile([[[0,0,0,1.]]],(len(B),1,1))],1)@镜)[:,:3].reshape(-1,12)
# ---- 袖子：一整块宽松的软布，袖口往里翻一道厚边，靠近手腕堆着几道大褶 ----
def 袖形(nu=220,ns=420,种=0,长=3.4,口=.355,厚=.045):
    rng=np.random.default_rng(100+种);th=np.linspace(0,2*np.pi,nu,endpoint=False);s=np.linspace(0,1,ns)
    # 剖面：从手肘沿外面走到袖口，绕过厚边，再往里走一段
    def 半径(d): return 口+.10*ss(0,.55,d)+.13*ss(.4,3.2,d)-.030*np.exp(-((d-.10)/.075)**2)   # d 是离袖口的距离；袖口后面收一道
    Lo,Lr,Li=长,np.pi*厚,.62;L=Lo+Lr+Li;u=np.concatenate([np.linspace(0,Lo-.9,ns//4,endpoint=False),np.linspace(Lo-.9,Lo,ns//3*1,endpoint=False),np.linspace(Lo,Lo+Lr,40,endpoint=False),np.linspace(Lo+Lr,L,ns//8)])
    褶=[(rng.uniform(.16,.95),rng.uniform(0,6.28),rng.uniform(.6,1.1),rng.uniform(-.16,.16),rng.uniform(.045,.075)) for _ in range(11)]+[(rng.uniform(1.0,2.6),rng.uniform(0,6.28),rng.uniform(.6,1.2),rng.uniform(-.3,.3),rng.uniform(.10,.16)) for _ in range(7)]
    def 面(U,Th):
        d=np.where(U<Lo,Lo-U,0);r=半径(d);y=-d.copy();
        a=np.clip((U-Lo)/厚,0,np.pi);r=np.where(U>=Lo,半径(np.zeros_like(U))-厚*(1-np.cos(a)),r);y=np.where(U>=Lo,厚*np.sin(a),y);inn=U>Lo+Lr;y=np.where(inn,-(U-Lo-Lr),y);r=np.where(inn,半径(np.zeros_like(U))-2*厚,r)
        f=np.zeros_like(U)
        for y0,t0,wd,sl,h in 褶:
            dt=np.angle(np.exp(1j*(Th-t0)));m=np.exp(-(dt/wd)**2);q=(d-(y0+sl*np.sin(dt)))/(h*1.25);f+=h*.62*m*(np.exp(-q*q)-.42*np.exp(-((q-1.7)/1.1)**2)-.42*np.exp(-((q+1.7)/1.1)**2))
        r=r+np.where(U<Lo,f*ss(.02,.22,d),0)+.012*np.sin(2*Th+1.)+.010*np.sin(3*Th+种);sag=.055*ss(.0,.5,d)+.02
        return np.stack([r*np.cos(Th)*1.06,y-.20,r*np.sin(Th)*.92-sag-np.where(np.sin(Th)<0,.05*np.abs(np.sin(Th))*ss(.05,.5,d),0)],-1)
    U,Th=np.meshgrid(u,th,indexing='ij');P=面(U,Th);e=2e-3;N=np.cross(面(U,Th+e)-面(U,Th-e),面(U+e,Th)-面(U-e,Th));N/=np.linalg.norm(N,axis=-1,keepdims=True)+1e-12
    n=len(u);i,j=np.meshgrid(np.arange(n-1),np.arange(nu),indexing='ij');j2=(j+1)%nu;a=i*nu+j;b=i*nu+j2;c=(i+1)*nu+j;d=(i+1)*nu+j2;T=np.concatenate([np.stack([a,b,c],-1).reshape(-1,3),np.stack([b,d,c],-1).reshape(-1,3)])
    P=P.reshape(-1,3);N=N.reshape(-1,3);rad=P*[1,0,1];mid=len(P)//3
    if (N[:nu]*rad[:nu]).sum()<0: N=-N
    return P,N,np.ones_like(P),T.astype(np.int32),np.zeros(len(T),np.uint8)
class 手模:
    """两只手两只袖子。放() 之后 物 是 4 行物体：右手 左手 右袖 左袖"""
    def __init__(s,res=.010,肤=(.86,.52,.37),袖=(.60,.36,.13)):
        import rt, stage as 台;s.rt=rt;P,N,R,T,D,W=手形(res);s.r=rt.skins_new(rt.proto(P,N,R,T,D,W),1);m=np.array([-1,1,1]);s.l=rt.skins_new(rt.proto(P*m,N*m,R,T[:,::-1],D,W),1);s.P=P;s.N=N;s.W=W
        A=袖形(种=1);C=袖形(种=2);sr=rt.mesh(*A);sl=rt.mesh(C[0]*m,C[1]*m,C[2],C[3][:,::-1],C[4]);O=台.物(4,0,3,肤,.40,.35,.9,.62);O[:2,21]=[s.r,s.l];O[2:,21]=[sr,sl];O[2:,12:15]=袖;O[2:,19]=.75;O[2:,24]=.0;O[2:,25]=.35;O[2:,26]=.35;s.物=O
    def 放(s,右,左):
        """右、左都是 骨阵() 的返回值（左手传镜像世界里算的）"""
        s.rt.skins(s.r,右[0][None]);s.rt.skins(s.l,翻(左[0])[None]);s.物[2,:12]=右[1][:3].ravel();s.物[3,:12]=(镜@左[1]@镜)[:3].ravel();return s.物
