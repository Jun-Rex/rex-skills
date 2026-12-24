"""街上那一镜的倒放道具：水花、橱窗、烟、报纸、门。全部先按时间正着算，再按「落点时刻 - 现在」倒着取。
用法：D=道具(S)；每帧 S.clear() 之后 D.put(f)；S.lights 排好之后可再调 D.灯(f)（门后那盏带影子的灯，只照地上的光带、人和街）。
D.水花(f,位置,落地帧) 自己按脚步调。D.映身(M) 给出主角在橱窗玻璃里的镜像矩阵。"""
from street import *
from beats import B as 拍, 帧, 拍于, 拍秒
G=9.81; 门灯位=128
def cl(x): return np.clip(x,0,1)
def sm5(x): x=cl(x); return x*x*x*(x*(6*x-15)+10)
def axis_rot(a,th): # a (N,3) 单位轴，th (N,)
    c,s=np.cos(th),np.sin(th); x,y,z=a.T; C=1-c
    return np.stack([np.stack([c+x*x*C,x*y*C-z*s,x*z*C+y*s],-1),np.stack([y*x*C+z*s,c+y*y*C,y*z*C-x*s],-1),np.stack([z*x*C-y*s,z*y*C+x*s,c+z*z*C],-1)],1)
def clip_half(P,n,d): # 凸多边形切半平面 n·p<=d
    s=P@n-d; out=[]
    for i in range(len(P)):
        j=(i+1)%len(P)
        if s[i]<=0: out.append(P[i])
        if s[i]*s[j]<0: out.append(P[i]+(P[j]-P[i])*s[i]/(s[i]-s[j]))
    return np.array(out)
def voronoi(pts,w,h):
    out=[]
    for i,p in enumerate(pts):
        P=np.array([(-w/2,0),(w/2,0),(w/2,h),(-w/2,h)],float); o=np.argsort(((pts-p)**2).sum(1))[1:36]
        for j in o:
            q=pts[j]; n=q-p; P=clip_half(P,n,n@(p+q)/2)
            if len(P)<3: break
        if len(P)>=3: out.append(P)
    return out
def tubes(C,Ra,Rb,n=10,sc=None): # C (K,M,3) 批量扫管，截面椭圆 Ra Rb (K,M)
    K,M,_=C.shape; d=np.gradient(C,axis=1); d[:,1:-1]=.25*d[:,:-2]+.5*d[:,1:-1]+.25*d[:,2:]; d/=np.linalg.norm(d,axis=2,keepdims=True)+1e-9; x=np.cross(d[:,0],A3(.3,.9,.2)); x/=np.linalg.norm(x,axis=1,keepdims=True)+1e-9; X=np.zeros_like(C)
    for m in range(M):
        x=x-d[:,m]*(x*d[:,m]).sum(1,keepdims=True); x/=np.linalg.norm(x,axis=1,keepdims=True)+1e-9; X[:,m]=x
    Y=np.cross(d,X); a=np.arange(n)*2*np.pi/n; ca,sa=np.cos(a),np.sin(a)
    if sc is None: sc=1
    V=C[:,:,None]+(X[:,:,None]*(ca*Ra[...,None]*sc)[...,None])+(Y[:,:,None]*(sa*Rb[...,None]*sc)[...,None]); return V.reshape(-1,3)
def tubes_t(K,M,n):
    k,m,j=np.meshgrid(np.arange(K),np.arange(M-1),np.arange(n),indexing='ij'); f=lambda m,j:(k*M*n+m*n+j%n).ravel(); a,b,c,e=f(m,j),f(m,j+1),f(m+1,j),f(m+1,j+1); return np.concatenate([np.c_[a,b,e],np.c_[a,e,c]])
def hat(X): return [tf(X@np.vstack([xf((0,-.01,.085),(.235,.265,.12)),[0,0,0,1]]),cyl(20,.5,.42)),tf(X@np.vstack([xf((0,.01,.080),(.40,.45,.012)),[0,0,0,1]]),cyl(28))]
def figure(kind): # 'smoke' 靠墙抽烟；'news' 伸手接报。面朝 +y
    D=np.radians; P=Pose(); P.shrug=(.02,.0); I=np.eye(3)
    if kind=='smoke':
        pp=A3(0,-.02,.86); Rp=euler(0,D(-9),0); Rc=euler(D(4),D(-3),0); Rh=euler(D(6),D(20),0); ank=[A3(.09,-.10,.46),A3(-.09,.30,ANK)]; Rf=[rx(D(-58)),rz(D(8))]; toe=[0,0]
        arms=[('ik',A3(.085,.315,1.33),A3(.6,-.1,-1),rx(D(128))@rz(D(70))),('ik',A3(-.20,.14,.93),A3(-.8,-.7,0),I)]
    else:
        pp=A3(0,0,.885); Rp=euler(D(-6),D(4),0); Rc=euler(D(-8),D(9),0); Rh=euler(0,D(-8),0); ank=[A3(.10,.16,ANK),A3(-.11,-.14,ANK)]; Rf=[rz(D(-8)),rz(D(14))]; toe=[0,0]
        arms=[('ik',A3(.13,.52,1.13),A3(.5,-.4,-1),rx(D(88))),('ik',A3(-.17,.50,1.10),A3(-.5,-.4,-1),rx(D(88)))]
    assemble(P,Rp,pp,Rc,Rh,ank,Rf,toe,arms); parts=[trousers(P),boots(P),torso(P),sleeves(P)]
    L=.52 if kind=='smoke' else .46; hs=np.linspace(0,1,14); C=[];R=[];a=[];b=[]
    for u in hs: C.append(P.waist+P.Rm@A3(0,0,-.01)+A3(0,.05*u,-L*u));R.append(P.Rm);r=1+.30*u;a.append(.170*r);b.append(.135*r)
    th=np.arange(72)*2*np.pi/72;U,V=np.meshgrid(hs,th,indexing='ij'); d=.016*U*np.sin(V*9+3*U); parts.append(loft(np.array(C),np.array(R),a,b,disp=d,exp=2.1,capa=False,capb=False))
    X=np.c_[P.Rh,P.head]; parts+=[tf(X,cache('head_lo',lambda:head_mesh(.004)))]+hat(X)
    for k in(0,1): h=hand_xf(P,k); h=h if len(h)==3 else h[:3]; parts.append(tf(h,cache('hand_relax',lambda:hand_static('relax'))))
    # 立领
    parts.append(tf(xf(P.neck+A3(0,-.01,-.03),(.20,.21,.13),rx(D(-8))),cyl(14,.5,.56)))
    return merge(parts),P
class 道具:
    def __init__(s,S,门心=(0,-22,0),橱窗心=(-3.6,-8.5,0),烟人位=(1.6,-13,0),报摊位=(-2.0,-17,0),门灯=False,背板=True):
        s.S=S; s.门,s.窗,s.烟人,s.摊=[np.array(q,float) for q in(门心,橱窗心,烟人位,报摊位)]; s.门灯=门灯; s.背板=背板
        S.mat('j黑',tones=(0,0,.03,.16),ths=(.05,.35,.7)); S.mat('j框',tones=(.05,.10,.26,.80),ths=(.03,.30,.62)); S.mat('j铁',tones=(.09,.17,.34,.82),ths=(.03,.30,.70)); S.mat('j人',tones=(0,0,.10,.95),ths=(.1,.45,.62))
        S.mat('j白',EMIT,tones=(0,0,0,1)); S.mat('j灯',EMIT,tones=(0,0,0,.90)); S.mat('j灰',EMIT,tones=(0,0,0,.42)); S.mat('j暗',EMIT,tones=(0,0,0,.16)); S.mat('j物',tones=(.10,.36,.62,.95),ths=(.04,.3,.6))
        s.g=[S.mat('j玻%d'%i,INVERT,ex={4:.02+.06*i,5:q,6:.45}) for i,q in enumerate((.012,.035,.09,.24,.80))]; S.mat('j棱',INVERT,ex={4:.80,5:.90,6:.42})
        S.mat('j水',EMIT,tones=(0,0,0,.95)); S.mat('j波',EMIT,tones=(0,0,0,.62)); S.mat('j膜',INVERT,ex={4:.22,5:.035,6:.45}); S.mat('j光',INVERT,ex={4:0,5:.9,6:5.}); S.mat('j映',INVERT,ex={4:0,5:.07,6:5.})
        S.mat('j烟',tones=(.30,.30,.66,.95),ths=(.02,.10,.34)); S.mat('j烟暗',tones=(.16,.16,.42,.80),ths=(.02,.14,.42))
        S.mat('j纸',tones=(.50,.62,.86,.96),ths=(.02,.15,.4)); S.mat('j墨',tones=(.04,.10,.16,.20),ths=(.02,.15,.4)); S.mat('j字',tones=(.22,.32,.46,.52),ths=(.02,.15,.4)); S.mat('j地光',tones=(.02,.02,.95,.97),ths=(.001,.002,.6))
        s.box=S.mesh(*box()); s.oct=S.mesh(*octa()); s.id={}; s.B={}; s.静=[]
        s.建窗(); s.建烟(); s.建报(); s.建门(); s.建水()
        s.B={k:np.array(v) for k,v in s.B.items()}
    def add(s,m,c,z,r=None): s.B.setdefault(m,[]).append(xf(c,z,r))
    def dyn(s,k,v,t,tm=None,crease=None): s.id[k]=s.S.mesh(v,t,crease,tm,s.id.get(k,-1)); return s.id[k]
    # ------------------------------------------------ 橱窗
    def 建窗(s,W=4.5,H=3.0,z0=.38):
        s.W,s.H,s.z0=W,H,z0; c=s.窗; a=lambda m,x,y,z,sz,r=None:s.add(m,(c[0]+x,c[1]+y,z),sz,r); R=np.random.default_rng(21)
        a('j框',-.75,0,z0/2-.03,(1.7,W+.5,z0-.06)); a('j灯',-1.42,0,z0+H/2,(.04,W,H)); a('j黑',-1.6,0,2.2,(.3,W+.5,4.4)); a('j黑',-.72,0,z0+H+.42,(1.7,W+.5,.75)); a('j框',.10,0,z0+H+.09,(.30,W+.44,.14)); a('j框',.55,0,z0+H+.62,(1.5,W+.7,.07),ry(-.10)); a('j黑',1.28,0,z0+H+.42,(.05,W+.7,.40))
        for q in(-1,1): a('j黑',-.72,q*(W/2+.16),z0+H/2,(1.7,.22,H+.2)); a('j框',.06,q*(W/2+.06),z0+H/2,(.18,.12,H+.1))
        a('j框',.06,0,z0-.04,(.22,W+.2,.10)); a('j灰',-1.39,0,z0+.35,(.05,W,.7))
        for y in np.linspace(-W/2,W/2,10)[1:-1]: a('j黑',-1.38,y,z0+H/2,(.03,.025,H)) # 背板细格
        for z in(.95,1.75): a('j黑',-1.0,-W/2+.85,z0+z,(.5,1.6,.05)); a('j黑',-1.0,W/2-.62,z0+z+.25,(.5,1.15,.05))
        for y,z,k in((-1.95,.97,0),(-1.45,.97,1),(-.98,.97,2),(-1.75,1.77,2),(-1.15,1.77,0),(1.25,1.22,1),(1.80,1.22,0),(1.45,2.02,2),(1.9,2.02,1)):
            if k==0: a('j物',-1.0,y,z0+z+.17,(.26,.26,.30),rz(.6))
            elif k==1: s.静.append((s.S.mesh(*tf(xf((c[0]-1.0,c[1]+y,z0+z+.02),(.32,.32,.46)),cyl(4,.5,.0)),crease=20),'j黑'))
            else: 
                r=np.linspace(0,np.pi,9); s.静.append((s.S.mesh(*tf(xf((c[0]-1.0,c[1]+y,z0+z+.02),(1,1,1)),loft_rev([(0.001+.17*np.sin(q),.17-.17*np.cos(q)) for q in r])),crease=40),'j黑'))
        # 人台：两具，硬朗的旋转体加细杆
        prof=[(.001,0),(.13,0),(.13,.02),(.018,.03),(.018,.62),(.10,.64),(.165,.78),(.175,.90),(.115,1.10),(.150,1.30),(.195,1.46),(.17,1.55),(.06,1.62),(.05,1.72),(.055,1.75),(.001,1.76)]
        for y,sc in((-.12,1.22),(.52,1.10)):
            v,t=loft_rev(prof,20); s.静.append((s.S.mesh(*tf(xf((c[0]-.72,c[1]+y,z0),(.62*sc,sc,sc),rz(.35 if y>0 else -.3)),(v,t)),crease=30),'j黑'))
        a('j物',-.72,.2,z0+.05,(.8,1.6,.10)) 
        for y in(-1.6,0,1.6): a('j白',-.6,y,z0+H-.05,(.5,.9,.04))
        # 碎片：放射环加随机
        ip=A3(.35,1.35,0)[:2]; pts=[ip]
        for k,(r,n) in enumerate(((.13,7),(.30,11),(.55,15),(.88,19),(1.28,22),(1.75,26),(2.3,30),(2.95,34))):
            for i in range(n): th=2*np.pi*(i+.5*(k%2)+R.uniform(-.28,.28))/n; q=ip+r*R.uniform(.86,1.14)*A3(np.cos(th),np.sin(th),0)[:2]; pts.append(q)
        pts=np.array(pts); pts=pts[(abs(pts[:,0])<W/2)&(pts[:,1]>0)&(pts[:,1]<H)]; pts=np.concatenate([pts,np.c_[R.uniform(-W/2,W/2,34),R.uniform(0,H,34)]]); cells=voronoi(pts,W,H)
        s.n=n=len(cells); V=[];T=[];I=[];E=[];k=0; cen=np.array([p.mean(0) for p in cells])
        for i,p in enumerate(cells):
            m=len(p); q=p-cen[i]; V+=[np.c_[np.full(m,.004),q],np.c_[np.full(m,-.004),q]]; t=[(k,k+j,k+j+1) for j in range(1,m-1)]+[(k+m,k+m+j+1,k+m+j) for j in range(1,m-1)]; e=[]
            for j in range(m): l=(j+1)%m; e+=[(k+j,k+m+j,k+m+l),(k+j,k+m+l,k+l)]
            T+=t+e; I+=[i]*(2*m); E+=[(i,0)]*len(t)+[(i,1)]*len(e); k+=2*m
        s.gv,s.gt,s.gi,s.ge=np.concatenate(V),np.array(T),np.array(I),np.array(E); s.gc=c+np.c_[np.zeros(n),cen[:,0],cen[:,1]+z0]
        d=cen-ip; r=np.hypot(*d.T); rel=cl(r/2.9); s.de=np.where(r<.06,0,.05+.62*rel**1.25+R.uniform(0,.09,n)); s.de-=s.de.min()
        u=d/(r[:,None]+.12); f=1/(1+1.3*r); s.vel=np.c_[R.uniform(.7,1.5,n)+2.1*f*R.uniform(.5,1.1,n),u[:,0]*(.5+1.7*f)+R.normal(0,.25,n),u[:,1]*(.4+1.5*f)+R.uniform(.2,1.4,n)]
        nz=np.where(R.random(n)<.5,1,-1); yaw=R.uniform(0,2*np.pi,n); ez=np.c_[0*yaw,0*yaw,nz]; ex=np.c_[np.cos(yaw),np.sin(yaw),0*yaw]; ey=np.cross(ez,ex); F=np.stack([ez,ex,ey],2)
        th=np.arccos(np.clip((np.trace(F,axis1=1,axis2=2)-1)/2,-1,1)); ax=np.c_[F[:,2,1]-F[:,1,2],F[:,0,2]-F[:,2,0],F[:,1,0]-F[:,0,1]]; s.ax=ax/(np.linalg.norm(ax,axis=1,keepdims=True)+1e-9); s.th=th+2*np.pi*R.integers(0,3,n)*(R.random(n)<.8)
        z=s.gc[:,2]; s.t1=(s.vel[:,2]+np.sqrt(s.vel[:,2]**2+2*G*(z-.012)))/G; s.v2=.22*(G*s.t1-s.vel[:,2]); s.t2=2*s.v2/G; s.mu=5.5
        # 斜光带：完整玻璃上的淡反光
        s.flv=lambda y,w,x=.012,sl=.62:np.array([(c[0]+x,c[1]+np.clip(y+a+sl*(zz-H/2),-W/2,W/2),z0+zz) for zz in np.linspace(0.02,H-.02,13) for a in(-w/2,w/2)])
        s.flt=np.array([t for i in range(12) for t in((2*i,2*i+1,2*i+3),(2*i,2*i+3,2*i+2))]); s.静光=[s.S.mesh(s.flv(y,w),s.flt,None) for y,w in((-1.25,.62),(-.62,.16),(1.35,.34))]
    def 玻璃(s,f):
        b=拍于(f); S=s.S; tau=(拍(5,4)-b)*拍秒; f0=帧(拍(5,4))
        if f>=f0:
            S.inst(s.box,xf(s.窗+[0,0,s.z0+s.H/2],(.008,s.W,s.H)),s.g[1],vis=1,layer=7,lmask=2,lift=1)
            for m in s.静光: S.inst(m,None,'j映',lift=1,vis=1,layer=7,lmask=0)
            u=(b-拍(5,4)+.10)/.85
            if u<1:
                y=s.W*(1.05*(u*(2-u))-.62)*1.35; w=.95*(1-u)**.6
                for dy,ww in((0,w),(w*.5+.16,.10)): S.inst(s.dyn('闪%d'%(dy>0),s.flv(y+dy,ww,.02),s.flt),None,'j光',lift=1,vis=1,layer=7,lmask=0)
            return
        t=np.clip(tau-s.de,0,None); a=np.minimum(t,s.t1); t2=np.clip(t-s.t1,0,s.t2); ts=np.clip(t-s.t1,0,None); p=s.gc+s.vel*a[:,None]; p[:,2]-=.5*G*a*a; p[:,2]+=s.v2*t2-.5*G*t2*t2
        vh=s.vel[:,:2]*.55; sp=np.linalg.norm(vh,axis=1)+1e-6; q=np.minimum(ts,sp/s.mu); p[:,:2]+=vh/sp[:,None]*(sp*q-.5*s.mu*q*q)[:,None]
        te=s.t1+s.t2; k=.93; ang=s.th*np.where(t<s.t1,k*t/s.t1,k+(1-k)*np.sin(np.pi/2*cl((t-s.t1)/s.t2))); M=axis_rot(s.ax,ang); v=np.einsum('nij,nj->ni',M[s.gi],s.gv); mn=np.full(s.n,9.); np.minimum.at(mn,s.gi,v[:,2]); p[:,2]=np.maximum(p[:,2],.006-mn+.0004*(np.arange(s.n)%17)); v+=p[s.gi]
        n=M[:,:,0]; L=norm(A3(.55,.75,.35)); g=np.abs(n@L); lv=np.digitize(g,(.35,.62,.86,.955)); lv=np.where(t<=0,1,lv); lv=np.where(t>te,np.where(np.arange(s.n)%4==0,3,1),lv); tm=np.where(s.ge[:,1]==1,S.mname['j棱'],np.array(s.g)[lv[s.ge[:,0]]])
        S.inst(s.dyn('玻',v,s.gt,tm),None,0,lift=1,vis=1,layer=7,lmask=2)
    def 映身(s,M): # 主角矩阵 (3,4) 关于玻璃面的镜像，放进橱窗里就是倒影
        M=np.array(M,float)[:3].copy(); M[0]*=-1; M[0,3]+=2*s.窗[0]; return M
    # ------------------------------------------------ 烟
    def 建烟(s,K=72,M=120,n=12):
        (v,t),P=figure('smoke'); o=s.烟人; s.烟网=s.S.mesh(v,t,40); s.烟M=np.c_[rz(np.pi/2),o]; h=P.wri[0]; d=norm(A3(-.10,.70,.35)); c0=h+A3(-.01,.055,.085); c1=c0+d*.085; w=s.烟M; s.tip=w[:,:3]@c1+w[:,3]; s.杆=s.S.mesh(*tf(w,tube([c0,c1],.0052,8)),40)
        a=lambda m,x,y,z,sz,r=None:s.add(m,(o[0]+x,o[1]+y,z),sz,r)
        a('j框',.44,0,2.1,(.36,1.5,4.2)); a('j黑',.62,-.3,2.6,(.5,3.4,5.2)); a('j框',-.05,-.2,3.02,(1.7,3.1,.08),ry(.10)); a('j黑',-.88,-.2,2.88,(.05,3.1,.34)); a('j白',.1,-.2,2.90,(.10,2.2,.04)); 
        for q in(-.62,.62): a('j框',.24,q,1.5,(.08,.09,3.0))
        if s.背板: # 身后一块竖着的磨砂亮板，黑剪影全靠它
            a('j灯',-.12,-1.45,1.52,(1.02,.05,2.55)); a('j黑',-.12,-1.50,1.52,(1.16,.05,2.72))
            for x in(-.63,.39,-.12): a('j黑',x,-1.41,1.52,(.045,.05,2.7))
            for z in(.22,1.95,2.80): a('j黑',-.12,-1.41,z,(1.06,.05,.05))
        R=np.random.default_rng(77); s.K,s.M,s.N=K,M,n; s.ph=R.uniform(0,2*np.pi,(K,6)); 
        th=np.linspace(-.35,np.pi+.75,K)+R.normal(0,.15,K); s.dir=np.c_[-.55-.85*np.sin(th)*R.uniform(.6,1.25,K),.65+1.35*np.cos(th*.6)*R.uniform(.5,1.2,K),.75+.70*R.random(K)]; s.dir[:,0]=np.minimum(s.dir[:,0],-.12); s.dir[::4]*=[1.5,-.45,.9]; s.dir[:3]*=.45; s.sz=R.uniform(.55,1.2,K); s.cur=R.choice([-1,1],K)*R.uniform(1.1,1.8,K); s.rr=R.uniform(.50,1.0,K); s.st=tubes_t(K,M,n); s.fl=R.random(K)<.30; s.g0=np.r_[0,0,0,.05+.62*(np.arange(K-3)/(K-4))**.9]; s.ln=R.uniform(.75,1.15,K); s.ln[:3]=(1.0,.8,.62)
        s.sm=np.repeat((R.random(K)<.36),(M-1)*n); s.sm=np.concatenate([s.sm,s.sm])
    def 烟(s,f):
        S=s.S; b=拍于(f); S.inst(s.烟网,s.烟M,'j人',layer=2,lmask=4|2); S.inst(s.杆,None,'j灯',lmask=2)
        S.inst(s.oct,xf(s.tip,(.026,.026,.026)),'j白',vis=1)
        tau=(拍(6,3)-b)*拍秒; full=3*拍秒
        if tau<=0:
            u=(b-拍(6,3))/.6 # 收进去那一下，烟头一星白光
            if u<1: r=.10*(1-u)**2+.02; S.inst(s.oct,np.array([xf(s.tip,(r*.25,r*.25,r*3.2)),xf(s.tip,(r*.25,r*.25,r*3.2),rx(np.pi/2)),xf(s.tip,(r*.25,r*.25,r*2.4),ry(np.pi/2))]),'j白',vis=1)
            return
        # 越往外散得越慢（正着看先冲后飘），倒过来就是越收越快
        A=(1-np.exp(-1.35*tau/full))/(1-np.exp(-1.35))*4.1; A=A+max(0,tau-full)*.12
        u=np.linspace(0,1,s.M)[None]; q=s.ph; K=s.K; g0=s.g0[:,None]; g=(g0+(1-g0)*s.ln[:,None]*u)*A; e=(1-g0)*s.ln[:,None]*u*A # g 沿主干的年龄，e 离开主干以后的长度
        tw=lambda g:np.stack([-.40*g+(.05+.12*g)*(np.sin(g*3.4+tau*.8)-np.sin(tau*.8)),.34*g+(.05+.13*g)*(np.sin(g*2.7+1+tau*.6)-np.sin(1+tau*.6)),.72*g+.05*np.sin(g*5)],-1)
        gt=g0*A+(1-np.exp(-1.1*e))/1.1; C=tw(gt)+s.dir[:,None]*(.98*e**1.45/(1+.22*e))[...,None]; w=(e**1.2)[...,None]; fr=np.array([2.0,1.7,2.4])
        C=C+.30*w*np.stack([np.sin(e*fr[i]*1.4+q[:,i:i+1]+tau*.5)-np.sin(q[:,i:i+1]+tau*.5) for i in range(3)],-1)*[1,1,.6]
        # 末端打卷
        v=cl((u-.40)/.60); ang=s.cur[:,None]*2*np.pi*v**1.05*1.85; rad=s.rr[:,None]*A/2.35*.31*(1-.86*v); e1=s.dir/np.linalg.norm(s.dir,axis=1,keepdims=True); e2=np.cross(e1,A3(.35,.25,.9)); e2=np.cross(e2,e1); e2/=np.linalg.norm(e2,axis=1,keepdims=True)
        r0=s.rr[:,None]*A/2.35*.31; sg=np.sign(s.cur)[:,None]; i0=np.argmax(u[0]>.40); base=C[:,i0:i0+1]; roll=base+e1[:,None]*(rad*np.sin(np.abs(ang)))[...,None]+(e2[:,None]*((r0-rad*np.cos(ang))*sg)[...,None]); k=sm5((u-.38)/.12)[...,None]; C=C*(1-k)+(roll+(C-base)*.16)*k
        lob=.50+.50*np.abs(np.sin(u*(19+7*s.sz[:,None])+q[:,3:4]))**.7; en=np.sqrt(cl((1-u)/np.where(s.fl[:,None],.40,.10)))*cl(u/np.where(s.fl[:,None],.30,.12))**.7
        fl=s.fl[:,None]; R0=(.006+.013*g+.078*s.sz[:,None]*(e/2.35)**.80*(1-.35*v))*en; Ra=R0*np.where(fl,1.25*(.72+.28*np.sin(u*9+q[:,4:5])),lob*1.35); Rb=R0*np.where(fl,.15,lob*.80); C=C+s.tip; C[...,2]=np.maximum(C[...,2],.25)
        a=np.arange(s.N)*2*np.pi/s.N; sc=1+np.where(fl[...,None],0,.20)*np.abs(np.sin(a*2.5+u[...,None]*21)); V=tubes(C,Ra,Rb,s.N,sc); tm=np.where(s.sm,S.mname['j烟暗'],S.mname['j烟'])
        S.inst(s.dyn('烟',V,s.st,tm,65),None,0,layer=7,lmask=2|4,vis=1)
    # ------------------------------------------------ 报纸
    def 建报(s,K=28):
        (v,t),P=figure('news'); o=s.摊; s.报网=s.S.mesh(v,t,40); s.报M=np.c_[rz(-np.pi/2),o]; h=(P.wri[0]+P.wri[1])/2+A3(0,.12,.045); s.手=s.报M[:,:3]@h+s.报M[:,3]; a=lambda m,x,y,z,sz,r=None:s.add(m,(o[0]+x,o[1]+y,z),sz,r)
        # 摊：后墙、柜面、斜顶、挂着的一排
        a('j黑',-.95,0,1.5,(.12,3.0,3.0)); a('j框',-.55,-1.05,.45,(.75,.85,.9)); a('j框',-.55,1.05,.45,(.75,.85,.9)); a('j框',-.35,0,2.85,(1.7,3.3,.07),ry(.14)); a('j黑',.48,0,2.62,(.05,3.3,.30)); a('j灯',-.86,0,2.45,(.05,2.7,.35)); a('j暗',-.87,0,1.45,(.03,2.7,1.5))
        a('j灯',-.12,-1.62,1.55,(1.10,.04,2.1)); a('j黑',-.12,-1.66,1.5,(1.3,.04,2.5))
        for z in np.arange(.62,2.6,.24): a('j黑',-.12,-1.58,z,(1.12,.05,.045))
        for x in(-.68,.44): a('j黑',x,-1.58,1.5,(.05,.05,2.3))
        for q in(-1.5,1.5): a('j框',.38,q,1.4,(.06,.06,2.8))
        for y in(-1.05,1.05):
            for i in range(9): a('j纸' if i%2 else 'j灰',-.50,y+.015*((i*7)%5-2),.92+.022*i,(.40,.56,.018))
            for i in range(3): a('j纸',-.83,y*(.45+.33*i),1.55,(.02,.30,.46)); a('j墨',-.815,y*(.45+.33*i),1.70,(.02,.24,.08)); a('j字',-.815,y*(.45+.33*i),1.50,(.02,.24,.20))
        for i,y in enumerate((-1.2,-.4,.4,1.2)): a('j纸',.40,y,2.36,(.012,.36,.42)); a('j墨',.41,y,2.47,(.012,.29,.07)); a('j字',.41,y+.075,2.29,(.012,.13,.20)); a('j灰',.41,y-.08,2.29,(.012,.13,.20))
        nu,nv=13,19; s.K2=K; U,V=np.meshgrid(np.linspace(-.5,.5,nu),np.linspace(-.5,.5,nv),indexing='ij'); s.pu,s.pv=U.ravel()*.40,V.ravel()*.58
        i,j=np.meshgrid(np.arange(nu-1),np.arange(nv-1),indexing='ij'); i=i.ravel();j=j.ravel(); a_=i*nv+j; t=np.concatenate([np.c_[a_,a_+nv,a_+nv+1],np.c_[a_,a_+nv+1,a_+1]])
        c=np.zeros((nu-1,nv-1),int); c[1:-1,14:16]=1; c[1:6,8:13]=1
        for r in(1,3,5,): c[1:-1,r]=2
        for r in(8,10,12): c[7:-1,r]=2
        c=c.ravel(); c=np.concatenate([c,c]); mm=np.array([s.S.mname[k] for k in('j纸','j墨','j字')]); s.pt=(t[None]+np.arange(K)[:,None,None]*nu*nv).reshape(-1,3); s.pm=np.tile(mm[c],K); R=np.random.default_rng(9)
        s.到=拍(7,1)+.55+(4-.55)*(np.arange(K)/(K-1))**.85; s.pr=R.uniform(0,2*np.pi,(K,5)); s.pV=np.c_[R.uniform(-.5,1.5,K),R.uniform(.5,3.0,K),R.uniform(.55,1.7,K)]; s.pV[::5,1]*=-.7; s.pw=R.normal(0,1,(K,3)); s.pw=s.pw/np.linalg.norm(s.pw,axis=1,keepdims=True); s.pom=R.uniform(2.2,4.6,K)*R.choice([-1,1],K); s.pR=R.uniform(.35,.95,K)
    def 报(s,f):
        S=s.S; b=拍于(f); S.inst(s.报网,s.报M,'j人',layer=2,lmask=4|2); a=np.clip((s.到-b)*拍秒,0,None); K=s.K2; n=len(s.pu); ar=cl(a/.45); q=s.pr
        sw=s.pR*sm5(a/.9); th=q[:,0]+a*2.6; p=s.pV*(a*(.35+.65*ar)*1.12)[:,None]+np.c_[sw*(np.cos(th)-np.cos(q[:,0])*0),sw*np.sin(th),.28*sm5(a/.6)*np.sin(a*3.1+q[:,2])+.18*ar]
        p=p+s.手; low=.30+.25*np.sin(q[:,3])**2; p[:,2]=np.maximum(p[:,2],low); p[:,2]+=np.where(a<=0,.0035*np.arange(K),.0035*np.arange(K)); 
        M=axis_rot(s.pw,s.pom*a*(.3+.7*ar)); k=ar[:,None]; u,v=s.pu[None],s.pv[None]; z=k*(.055*np.sin(v*9+a[:,None]*11+q[:,1:2])+.05*np.sin(u*8-a[:,None]*8+q[:,2:3])*(1+v)+(.55*np.sin(q[:,4:5]))*v*v)+ (1-k)*(-.10*v*v)
        L=np.stack([np.broadcast_to(u,(K,n)),np.broadcast_to(v,(K,n)),z],-1); V=np.einsum('kij,knj->kni',M,L)+p[:,None]; S.inst(s.dyn('报',V.reshape(-1,3),s.pt,s.pm,60),None,0,layer=7,lmask=2|4,vis=3)
    # ------------------------------------------------ 门
    def 建门(s,hw=2.4,hr=6.6):
        s.hw,s.hr=hw,hr; o=s.门; S=s.S; a=np.linspace(0,np.pi/2,15); leaf=[]; # 右扇：铰链在 x=0，往 -x 伸 hw（闭合时到门中线）
        def lf(w,r,y0,d,zb=0,cx=0): # 四分之一拱外形的厚片
            p=[(-w-cx,zb),(-cx,zb),(-cx,hr)]+[(-w-cx+(r)*np.cos(q),hr+r*np.sin(q)) for q in a[1:]]; v,t=prism(p,d); return v[:,[0,2,1]]*[1,1,1]+[0,y0,0],t[:,::-1]
        g=.028; leaf.append(lf(hw-g,hw-g,-.20,.20)); bx=lambda c,z,r=None:leaf.append(tf(xf(c,z,r),box())); iron=[]
        ib=lambda c,z,r=None:iron.append(tf(xf(c,z,r),box()))
        for z in(.35,1.75,3.15,4.55,5.95,hr+.55): w=hw-g if z<hr else np.sqrt(hw**2-.75**2)-.05; ib((-hw+w/2+g-.0,.035,z),(w-.05,.11,.26))
        for x,h in((-.16,hr-.1),(-hw+.17,hr+hw-.45),(-hw/2,hr+1.7)): ib((x,.022,h/2+.05),(.20,.075,h))
        # 铆钉、门环把手
        for z in(.35,1.75,3.15,4.55,5.95): 
            for x in np.linspace(-hw+.17,-.16,9): iron.append(tf(xf((x,.08,z),(.10,.10,.06),rx(-np.pi/2)),cyl(8,.5,.28)))
        for z in np.arange(.8,hr,.35):
            for x in(-.16,-hw+.17): iron.append(tf(xf((x,.05,z),(.07,.07,.05),rx(-np.pi/2)),cyl(8,.5,.28)))
        th=np.linspace(0,2*np.pi,25)[:-1]; iron.append(tube([(-hw+.42+.17*np.cos(q),.16,1.28+.17*np.sin(q)) for q in th],.026,8,True)); ib((-hw+.42,.10,1.45),(.16,.12,.16)); ib((-hw+.20,.14,1.35),(.07,.14,1.3))
        mir=lambda m:(m[0]*[-1,1,1],m[1][:,::-1]); L,I=merge(leaf),merge(iron); s.扇=[(S.mesh(*L,crease=25),S.mesh(*I,crease=25)),(S.mesh(*mir(L),crease=25),S.mesh(*mir(I),crease=25))]
        # 门洞墙
        def strip(r0,out,y): # 拱内沿到外框
            q=np.linspace(0,np.pi,33); I=[(r0,0),(r0,hr)]+[(r0*np.cos(k),hr+r0*np.sin(k)) for k in q[1:-1]]+[(-r0,hr),(-r0,0)]; O=[]
            for x,z in I: 
                if out is None: O.append((x*1.0,z)); continue
                if isinstance(out,tuple): 
                    X,Z=out
                    if z<=hr+1e-6: O.append((np.sign(x)*X,z))
                    else: dx,dz=x,z-hr; k=min(X/max(abs(dx),1e-6),(Z-hr)/max(dz,1e-6)); O.append((dx*k,hr+dz*k))
                else: k=out/r0; O.append((x*k,z if z<=hr+1e-6 else hr+(z-hr)*k))
            return np.array(I),np.array(O)
        def solid(I,O,y0,y1): # 正面 + 内外侧面
            n=len(I); V=np.concatenate([np.c_[I[:,0],np.full(n,y1),I[:,1]],np.c_[O[:,0],np.full(n,y1),O[:,1]],np.c_[I[:,0],np.full(n,y0),I[:,1]],np.c_[O[:,0],np.full(n,y0),O[:,1]]]); T=[]
            for i in range(n-1): j=i+1; T+=[(i,n+i,n+j),(i,n+j,j),(2*n+i,i,j),(2*n+i,j,2*n+j),(n+i,3*n+i,3*n+j),(n+i,3*n+j,n+j)]
            return V,np.array(T)
        wl=solid(*strip(hw+.02,(11.,17.),0),-.55,-.05); s.静.append((S.mesh(*tf(xf(o),wl),crease=20),'j黑'))
        for r0,r1,y1 in((hw+.02,hw+.42,.22),(hw+.55,hw+.70,.10)): s.静.append((S.mesh(*tf(xf(o),solid(*strip(r0,r1,0),-.1,y1)),crease=20),'j框'))
        A=lambda m,x,y,z,sz,r=None:s.add(m,o+[x,y,z],sz,r)
        for q in np.linspace(0,np.pi,13): A('j铁',(hw+.24)*np.cos(q),.20,hr+(hw+.24)*np.sin(q),(.50,.16,.10),ry(-q)) # 拱石
        for x in(-1,1):
            A('j框',x*4.3,.25,8,(.9,.7,16)); A('j铁',x*4.3,.62,4,(.30,.08,8)); A('j框',x*7.6,.15,8,(.7,.5,16))
            for z in(1.2,9.6,13.2): A('j框',x*4.3,.35,z,(1.2,.8,.25))
        A('j框',0,.25,11.0,(22,.6,.35)); A('j框',0,.05,14.0,(22,.3,.25))
        for i in range(14): A('j铁',-6.5+i,.12,12.5,(.10,.12,2.4))
        s.白=S.mesh(*box())
    def 开(s,f): # 开门角（弧度）
        b=拍于(f); u=(b-拍(8,3))/2.0; 
        if u<=0: return .012*sm5((b-拍(8,1))/.5)*(1+.5*np.sin((b-拍(8,1))*np.pi))
        return .012+np.radians(80)*(sm5(min(1,u*.92+.06))**.9*.96+.04*cl(u))
    def 门开(s,f):
        S=s.S; o=s.门; a=s.开(f); hw,hr=s.hw,s.hr
        for k,(l,i) in enumerate(s.扇):
            sg=1 if k==0 else -1; M=np.c_[rz(sg*a),o+[sg*hw,0,0]]; S.inst(l,M,'j黑',layer=7,lmask=2); S.inst(i,M,'j铁',layer=7,lmask=2)
        S.inst(s.box,np.array([xf(o+[0,-4.2,14],(22,.1,30))]),'j白',layer=7,lmask=0,vis=1)
        x1=s.缝(f); y0=o[1]+.02; L=2.0+15*cl(拍于(f)-拍(8,1))*.4+9*cl((拍于(f)-拍(8,3))/1.2); k=(4.0+L)/4.0; x2=x1*k+.02
        v=np.array([(o[0]-x1,y0,.007),(o[0]+x1,y0,.007),(o[0]+x2,y0+L,.007),(o[0]-x2,y0+L,.007)]); S.inst(s.dyn('地光',v,np.array([(0,1,2),(0,2,3)])),None,'j地光' if s.门灯 else 'j灯',layer=7,lmask=门灯位,vis=1)
    def 缝(s,f): return s.hw-(s.hw-.028)*np.cos(s.开(f)) # 门缝半宽
    def 灯(s,f): # 门后那盏硬影子的灯，排完 S.lights 后调；要地上光带吃到人影就 道具(...,门灯=True)
        if s.开(f)>0: s.S.light('point',pos=s.门+[0,-4.0,2.6],I=1.6,mask=门灯位|2|4,ref=1)
    # ------------------------------------------------ 水花
    def 建水(s,N=420):
        R=np.random.default_rng(31); s.wN=N; th=R.uniform(0,2*np.pi,N); lob=np.round(th/(2*np.pi)*15)*2*np.pi/15; th=np.where(R.random(N)<.7,lob+R.normal(0,.05,N),th); s.wt=th; vr=R.uniform(.5,1.9,N); vz=R.uniform(1.0,3.3,N)*(1.1-.22*vr); s.wv=np.c_[np.cos(th)*vr,np.sin(th)*vr*.95,vz]; s.w0=R.uniform(0,.05,N); s.wr=R.uniform(.12,.17,N); s.ws=np.exp(R.normal(np.log(.0075),.5,N)).clip(.003,.021)
        n,m=90,9; s.wm=(n,m); i,j=np.meshgrid(np.arange(n),np.arange(m-1),indexing='ij'); k=(i+1)%n; a,b=i*m+j,k*m+j; s.wT=np.concatenate([np.c_[a.ravel(),b.ravel(),(b+1).ravel()],np.c_[a.ravel(),(b+1).ravel(),(a+1).ravel()]])
        q=np.linspace(0,2*np.pi,73)[:-1]; V=np.concatenate([np.c_[r*np.cos(q),r*np.sin(q),0*q] for r in(.5,.488)]); t=[]
        for i in [i for i in range(72) if (i*7)%72>9 and i%24 not in(3,4,5,17)]: j=(i+1)%72; t+=[(i,j,72+j),(i,72+j,72+i)]
        s.圈=s.S.mesh(V,np.array(t),None); s.珠=s.S.mesh(*loft_rev([(.001,-1),(.7,-.7),(1,0),(.7,.75),(.001,1.35)],8),crease=80)
    def 水花(s,f,位置,落地帧,力=1.):
        S=s.S; tau=(落地帧-f)/24.; o=np.array(位置,float) if len(位置)==3 else np.array([*位置,0.]); 
        if tau>.85 or tau<-.75: return
        rg=[] # 波纹：一直往里缩
        for k in range(4):
            r=(.30+.30*k)+(tau+.1)*1.25
            if .05<r<1.7 and tau<.62: rg.append(xf(o+[0,0,.009+.001*k],(2*r,2*r*.97,1),rz(k*2.1)))
        if rg: S.inst(s.圈,np.array(rg),'j波',vis=1,lmask=0)
        if tau<=0: return
        t=tau-s.w0; p=np.c_[np.cos(s.wt)*s.wr,np.sin(s.wt)*s.wr,0*t]+s.wv*力*t[:,None]; p[:,2]-=.5*G*t*t; ok=(t>0)&(p[:,2]>0)
        if ok.any():
            v=s.wv[ok]*力-np.c_[0*t[ok],0*t[ok],G*t[ok]]; sp=np.linalg.norm(v,axis=1); d=v/sp[:,None]; x=np.cross(d,[.3,.2,.93]); x/=np.linalg.norm(x,axis=1,keepdims=True); y=np.cross(d,x); r=s.ws[ok]; st=1+.55*sp
            S.inst(s.珠,np.stack([x*r[:,None],y*r[:,None],d*(r*st)[:,None],p[ok]+o],2),'j水',layer=7,vis=1,lmask=0)
        T=.50
        if tau<T: # 皇冠水膜
            n,m=s.wm; th=np.arange(n)*2*np.pi/n; u=np.linspace(0,1,m); H=.34*力*np.sin(np.pi*(tau/T)**.72)*(1+.42*np.maximum(0,np.cos(th*15))**3+.10*np.sin(th*4+1)); r0=.13+.62*tau**.8; hh=u[None]*H[:,None]; rr=r0*(1+.10*np.sin(th*3))[:,None]+(.55*H[:,None])*u[None]**2
            V=o+np.stack([np.cos(th)[:,None]*rr,np.sin(th)[:,None]*rr,hh+.004],-1); S.inst(s.dyn('膜',V.reshape(-1,3),s.wT,crease=60),None,'j膜',lift=1,lmask=0,vis=1)
            q=V[:,-1]; q2=np.roll(q,-1,0); d=q2-q; L=np.linalg.norm(d,axis=1); d/=L[:,None]; x=np.cross(d,[.1,.2,.97]); x/=np.linalg.norm(x,axis=1,keepdims=True); y=np.cross(d,x); r=.0065*(1+1.2*np.maximum(0,np.cos(th*15))**4)*(1-.5*tau/T); S.inst(s.oct,np.stack([x*2*r[:,None],y*2*r[:,None],d*(L*1.9)[:,None],(q+q2)/2],2),'j水',lmask=0,vis=1)
            i=np.arange(0,n,2); a,b=V[i,0],V[i,-1]; d=b-a; L=np.linalg.norm(d,axis=1)+1e-6; d/=L[:,None]; x=np.cross(d,[.9,.2,.1]); x/=np.linalg.norm(x,axis=1,keepdims=True); y=np.cross(d,x); S.inst(s.oct,np.stack([x*.007,y*.007,d*L[:,None],(a+b)/2],2),'j水',lmask=0,vis=1)
    def put(s,f):
        S=s.S
        for k,v in s.B.items(): S.inst(s.box,v,k,lmask=2,layer=7,vis=1 if k in('j白','j灯','j灰','j暗') else 3)
        for m,k in s.静: S.inst(m,None,k,lmask=2,layer=7)
        s.玻璃(f); s.烟(f); s.报(f); s.门开(f)
def loft_rev(prof,n=16): # 旋转体 (r,z)
    p=np.array(prof,float); a=np.arange(n)*2*np.pi/n; m=len(p); V=np.stack([np.outer(p[:,0],np.cos(a)),np.outer(p[:,0],np.sin(a)),np.repeat(p[:,1:2],n,1)],-1).reshape(-1,3); T=[]
    for i in range(m-1):
        for j in range(n): k=(j+1)%n; T+=[(i*n+j,i*n+k,i*n+n+k),(i*n+j,i*n+n+k,i*n+n+j)]
    return V,np.array(T)
