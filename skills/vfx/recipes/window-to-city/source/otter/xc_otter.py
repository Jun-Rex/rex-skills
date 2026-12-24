"""小水獭：一整块软胶，坐着敲键盘。rest() 出静止网格和蒙皮权重（缓存），pose(t) 按帧给出顶点。单位先用身高 1，最后乘 S 摆进屋里。"""
import numpy as np, os; from xc_sdf import *
HERE=os.path.dirname(os.path.abspath(__file__)); S=.95; VER=5
# ── 静止姿势：上身前倾，脸比身子多转向镜头一点 ──
LEAN,HEAD0=9.,(-13.,4.,0.)
_WR=[np.array([.112,-.335,.372]),np.array([-.112,-.335,.372])]
ARM=[((.262,-.150,.388),_WR[0],(-.16,-1,-.16),(0,-.1,1)),((-.262,-.150,.388),_WR[1],(.16,-1,-.16),(0,-.1,1))]
LEG=[((.125,-.06,.150),(.150,-.255,.105),(.22,-1,.35)),((-.125,-.06,.150),(-.150,-.255,.105),(-.22,-1,.35))]
TAIL=[(0,.17,.18),(.01,.30,.140),(.03,.415,.145),(.05,.505,.230)]
P0=Pose(lean=LEAN,head=HEAD0,arm=ARM,leg=LEG,tail=TAIL,curl=1.15)
B=dict(root=0,torso=1,head=2,earL=3,earR=4,armL=5,foreL=6,handL=7,armR=8,foreR=9,handR=10,fL=11,fR=15,tail=19); NB=23
LAB=['blue','white','ink','ear']
ss=lambda a,b,x:(lambda k:k*k*(3-2*k))(np.clip((x-a)/(b-a),0,1))
def smile(x,z):
    """嘴线：鼻下一小竖，两边翘起来的弧"""
    t=np.linspace(0,1,40); L=[np.stack([sx*.068*t,.642-.026*np.sin(np.pi*np.clip(t*1.02,0,1)**.90)+.006*t],1) for sx in (-1,1)]+[np.stack([np.zeros(12),np.linspace(.688,.642,12)],1)]; L=np.concatenate(L); d=np.full(len(x),1e3)
    m=(np.abs(x)<.1)&(np.abs(z-.65)<.07); q=np.stack([x[m],z[m]],1); d[m]=np.min(np.hypot(q[:,None,0]-L[None,:,0],q[:,None,1]-L[None,:,1]),1); return d
def make_rest(s):
    fn=lambda p:P0.sdf(p); lo,hi=(-.47,-.52,-.02),(.47,.66,1.03)
    def carved(p):
        d=fn(p); q=P0.hq(p); m=(np.abs(q[...,0])<.09)&(np.abs(q[...,2]-.655)<.06)&(q[...,1]<-.2)     # 嘴线压出一道浅沟
        if m.any(): d=d.copy(); d[m]+=.0045*np.exp(-(smile(q[m][:,0].astype(float),q[m][:,2].astype(float))/.0062)**2)
        return d
    v,f,n=grid(carved,lo,hi,s); o=P0.parts(v); W=np.zeros((len(v),NB),np.float32); q=P0.hq(v); qb=(v-HIP.astype(F))@P0.Rl.astype(F)+HIP.astype(F)
    wh=ss(.505,.650,qb[:,2]); wt=ss(.10,.30,v[:,2]); ear=[ss(.250,.330,(q[:,0]*x))*ss(.80,.86,q[:,2]) for x in (1,-1)]
    W[:,0]=(1-wt); W[:,1]=wt*(1-wh); 
    for i in (0,1): W[:,3+i]=wt*wh*ear[i]
    W[:,2]=wt*wh*(1-ear[0]-ear[1])
    core=np.minimum(np.minimum(o['torso'],o['head']),np.minimum(o['leg0'],o['leg1']))
    for i in (0,1):
        h=P0.H[i]; fg=np.stack(o[f'f{i}'],1); da=np.minimum(o[f'arm{i}'],fg.min(1)); w=ss(-.032,.036,core-da); w=w*(np.linalg.norm(v-h['sh'],axis=1)<.62)*((v[:,0]>-.01) if i==0 else (v[:,0]<.01))
        u1,u2=nrm(h['el']-h['sh']),nrm(h['wr']-h['el']); bis=nrm(u1+u2); b=ss(-.045,.045,(v-h['el'])@bis); c=ss(-.022,.026,(v-h['wr'])@nrm(u2+h['fw'])); W*=(1-w)[:,None]; k=B['armL']+3*i; W[:,k]+=w*(1-b); W[:,k+1]+=w*b*(1-c); H=w*b*c
        e=np.exp(-np.maximum(fg,-.004)/.006); e/=e.sum(1,keepdims=True)+1e-9; along=np.stack([ss(-.004,.022,(v-(h['K'][j] if j<3 else h['tk']))@(h['fw'] if j<3 else nrm(h['tt']-h['tk']))) for j in range(4)],1); fw=e*along*ss(.016,.002,fg.min(1))[:,None] if False else e*along; j0=B['fL']+4*i
        W[:,j0:j0+4]+=H[:,None]*fw; W[:,k+2]+=H*(1-fw.sum(1))
    # 尾巴：一节节弯
    T=np.array(TAIL); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(T,axis=0),axis=1))]; L/=L[-1]; tt=np.linspace(0,1,60); C=np.stack([np.interp(tt,L,T[:,i]) for i in range(3)],1); idx=((v[:,None]-C[None])**2).sum(-1).argmin(1); u=tt[idx]; w=ss(-.03,.05,np.minimum(o['torso'],1)-o['tail'])*ss(.02,.16,u)*(v[:,1]>.1); W*=(1-w)[:,None]
    x=np.clip(u*4-.0,0,3.999); i0=np.minimum(x.astype(int),3); fr=x-i0; r=np.arange(len(v)); 
    W[r,B['tail']+i0]+=w*(1-fr); W[r,B['tail']+np.minimum(i0+1,3)]+=w*fr
    W/=W.sum(1,keepdims=True)
    br=np.exp(-((v[:,1]+.10)/.16)**2-((v[:,2]-.36)/.15)**2)*W[:,1]+.35*W[:,1]      # 呼吸鼓起来的地方
    A=np.concatenate([v,n,W,br[:,None].astype(np.float32),q],1).astype(np.float32); lab=np.zeros(len(f),int); q0=A.shape[1]-3
    e=lambda A:1-((A[:,q0]/.153)**2+((A[:,q0+2]-.6615)/.087)**2)-(A[:,q0+1]>-.10)*2; A,f,lab=split(A,f,e(A),lab,1)
    k=lambda A:np.where(A[:,q0+1]<-.2,.0052-smile(A[:,q0].astype(float),A[:,q0+2].astype(float)),-1.); A,f,lab=split(A,f,k(A),lab,2)
    # 肚子上的白浪，绕到侧腰收尖
    def wave(A):
        v=A[:,:3]; b=(v-HIP.astype(F))@P0.Rl.astype(F)+HIP.astype(F); az=np.arctan2(b[:,0],-(b[:,1]-.0)); zc=.318+.030*np.sin(az*3.1+.5); h=.043*np.sqrt(np.clip(1-(np.abs(az)/2.05)**2.4,0,1))-.004; body=A[:,6]+A[:,7]; return np.where((body>.55)&(np.abs(az)<2.1),h-np.abs(b[:,2]-zc),-.05)
    w=wave(A); A,f,lab=split(A,f,w,lab,1)
    def earin(A): Q=A[:,q0:]; g=(np.abs(Q[:,0])-.313)/.036; return 1-np.sqrt(g*g+((Q[:,2]-.861)/.036)**2+((Q[:,1]-.004)/.016)**2)
    A,f,lab=split(A,f,earin(A),lab,3)
    return A,f,lab
def eyes():
    """眼珠和鼻子：贴着脸面放，坐标在头的坐标系里"""
    out=[]; fn=lambda p:head(np.asarray(p,F))
    for x in (1,-1):
        c=np.array([x*EYE[0],-.40,EYE[1]]); 
        for _ in range(60): c[1]+=max(float(fn(c[None])[0]),0)*.8
        g=grad(fn,c[None].astype(F),2e-3)[0]; g=nrm(g+np.array([-x*.25,-.55,.10])); X=nrm(np.cross((0,0,1),-g)); X=nrm(np.cross(-g,(0,0,1))) ; Z=np.cross(X,-g); Z=Z*np.sign(Z[2]); X=X*np.sign(X[0]); out.append((c-g*.012,np.stack([X,-g,Z],1),(.0430,.0285,.0500)))
    return out
def nose_sdf(q): return smin(ell(q,(0,-.291,.712),(.043,.026,.0235)),ell(q,(0,-.293,.697),(.024,.022,.022)),.02)
def rest(lod=0):
    import conf; p=os.path.join(conf.TOOLS,f'otter_v{VER}_{lod}.npz')
    if not os.path.exists(p):
        A,f,lab=make_rest((.0040,.0085)[lod]); nv,nf,nn=grid(nose_sdf,(-.07,-.34,.65),(.07,-.24,.76),.0022,B=6); conf.save(p,lambda t: np.savez(t,A=A,f=f.astype(np.int32),lab=lab.astype(np.int8),nv=nv,nf=nf,nn=nn))
    z=np.load(p); return {k:z[k] for k in z.files}
def sphere(nu=40,nv=26):
    u=np.linspace(0,2*np.pi,nu,endpoint=False); w=np.linspace(0,np.pi,nv); v=np.stack([np.outer(np.sin(w),np.cos(u)),np.outer(np.sin(w),np.sin(u)),np.outer(np.cos(w),np.ones(nu))],-1).reshape(-1,3); i,j=np.meshgrid(np.arange(nv-1),np.arange(nu),indexing='ij'); a=i*nu+j; b=i*nu+(j+1)%nu; c=a+nu; d=b+nu; return v,np.concatenate([np.stack([a,c,b],-1).reshape(-1,3),np.stack([b,c,d],-1).reshape(-1,3)])

# ── 动作：120 帧一圈 ──
from scipy.interpolate import PchipInterpolator
T_=120
def per(keys):
    """周期关键帧，两头接上，极值处自然停住"""
    k=sorted((a%T_,b) for a,b in keys); t=np.array([a for a,_ in k],float); y=np.array([b for _,b in k],float); return PchipInterpolator(np.concatenate([t-T_,t,t+T_]),np.concatenate([y]*3,0))
def rod(axis,a): x,y,z=nrm(axis); K=np.array([[0,-z,y],[z,0,-x],[-y,x,0]]); return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K
# 每一下敲键：(落键那一帧, 哪根手指, 横移, 前移)。手指 0、1、2 是三根指头
STR={1:[(2,1,0,0),(9.5,2,.016,.014),(17,0,-.022,.004),(24.5,1,.004,-.010),(33,2,.022,.010),(40.5,0,-.014,.016),(48,1,.006,0),(55.5,0,-.020,-.008),(84,1,.004,.006),(91,2,.020,-.006),(99,0,-.018,.012),(106,1,.0,.014),(113.5,2,.016,0)],
     0:[(6,1,0,.006),(13.5,0,.020,-.004),(21,2,-.018,.012),(29,1,.004,.004),(36.5,1,-.010,-.008),(44.5,2,-.020,.012),(52,0,.018,.004),(80,2,-.012,0),(87.5,1,.008,.012),(95,0,.022,0),(102.5,1,-.004,-.006),(110,2,-.018,.010),(116.5,1,.004,.008)]}
def hand_tracks(i):
    st=STR[i]; z,dx,dy,pt=[],[],[],[]; fi=[[],[],[],[]]
    for n,(t,j,x,y) in enumerate(st):
        nx=st[(n+1)%len(st)][0]; gap=(nx-t)%T_; pv=(t-st[n-1][0])%T_
        z+=[(t-1.9,.034 if pv<12 else .040),(t,.0),(t+1.2,.0015)]; pt+=[(t-2.1,.10),(t,-.05),(t+1.3,-.03)]; dx+=[(t-.6,x),(t+1.2,x)]; dy+=[(t-.6,y),(t+1.2,y)]
        for k in range(4):
            on=k==j; far=abs(k-j) if k<3 else 2; fi[k]+=[(t-2.0,.62 if on else .26/far),(t,-.16 if on else .16),(t+1.3,-.10 if on else .13)]
        if gap>12:     # 歇一口气：手轻轻搭回键盘上
            z+=[(t+5,.016),(t+gap*.55,.009)]; pt+=[(t+6,.05),(t+gap*.55,.02)]; dx+=[(t+gap*.5,.2*x)]; dy+=[(t+gap*.5,-.016)]
            for k in range(4): fi[k]+=[(t+4,.16+.05*k),(t+gap*.38,.06),(t+gap*.46+k*1.6,.20),(t+gap*.58+k*1.2,.03)]
    return [per(q) for q in (z,dx,dy,pt)],[per(q) for q in fi]
_TR={i:hand_tracks(i) for i in (0,1)}
YAW=per([(0,7),(12,10),(24,1),(31,-4),(42,5),(54,8),(64,-10),(74,-11),(86,5),(100,10),(112,8)])
PIT=per([(0,-1),(12,-3),(24,6),(32,8),(42,-1),(54,-3),(64,9),(73,11),(85,0),(100,-3),(112,0)])
ROL=per([(0,-1),(13,-3),(30,5),(43,0),(54,-2),(65,10),(75,9),(88,-3),(102,1)])
LEA=per([(0,.6),(20,1.6),(34,2.4),(50,.8),(62,-1.6),(74,-2.2),(88,.4),(104,1.3)])
BLK=per([(23,0),(25.2,1),(26.4,1),(30,0),(58,0),(60,1),(61.4,1),(65,0),(100,0)])
EAR=per([(0,0),(47,0),(49,.34),(51,-.12),(53,.20),(56,0),(80,0)])
TA=per([(0,-9),(16,-15),(40,10),(58,17),(78,2),(92,-8),(100,-3),(110,-11)]); TV=per([(0,2),(30,-5),(60,7),(84,-3),(104,5)])
def nods(t): return sum(1.0*np.exp(-((((t-a+60)%T_)-60.6)/1.5)**2) for a,_,_,_ in STR[1]+STR[0])
def mat(R,c0,c1): M=np.zeros((3,4)); M[:,:3]=R; M[:,3]=np.asarray(c1)-R@np.asarray(c0); return M
def mul(A,B): M=np.zeros((3,4)); M[:,:3]=A[:,:3]@B[:,:3]; M[:,3]=A[:,:3]@B[:,3]+A[:,3]; return M
def app(M,p): return M[:,:3]@np.asarray(p,float)+M[:,3]
def bones(t):
    I=np.eye(3); M=[None]*NB; M[0]=mat(I,(0,0,0),(0,0,0)); yaw,pit,rol=float(YAW(t%T_)),float(PIT(t%T_))+nods(t),float(ROL(t%T_)); br=np.sin(2*np.pi*t/60-.6); br=br+.18*np.sin(4*np.pi*t/60)
    M[1]=mat(Rz(rad(.16*yaw))@Rx(rad(float(LEA(t%T_))-.35*br)),HIP,HIP+(0,0,.0022*br)); R=P0.Rh@Rz(rad(.84*yaw))@Rx(rad(pit))@Ry(rad(rol))@P0.Rh.T; M[2]=mul(M[1],mat(R,P0.neck,P0.neck+np.array([0,0,.0015*br])))
    dl=2.6; dp=(float(PIT((t-dl)%T_))+nods(t-dl)-pit); dr=float(ROL((t-dl)%T_))-rol; dy=float(YAW((t-dl)%T_))-yaw
    for k,x in ((3,1),(4,-1)):
        c=P0.Rh@(np.array([x*.268,.036,.840])-NECK)+P0.neck; fl=float(EAR(t%T_))*(1 if x<0 else .25); M[k]=mul(M[2],mat(P0.Rh@Rx(rad(3.2*dp))@Rz(rad(2.2*dy)-x*fl)@Ry(rad(2.2*dr)+x*fl*.5)@P0.Rh.T,c,c))
    for i in (0,1):
        h=P0.H[i]; (z,dx,dy_,pt),fi=_TR[i]; u=t%T_; s0,e0,w0=h['sh'],h['el'],h['wr']; s1=app(M[1],s0); a=float(pt(u)); w1=w0+np.array([float(dx(u)),-float(dy_(u)),float(z(u))]); l1,l2=np.linalg.norm(e0-s0),np.linalg.norm(w0-e0); d=w1-s1; D=min(np.linalg.norm(d),(l1+l2)*.998); d=nrm(d)
        x=(l1*l1-l2*l2+D*D)/(2*D); y=np.sqrt(max(l1*l1-x*x,1e-8)); po=app(M[1],e0)-s1+np.array([0,0,-.25*float(z(u))]); po=nrm(po-d*(po@d)); e1=s1+d*x+po*y; w1=s1+d*D
        def fr(a_,b_,c_): X=nrm(b_-a_); N=nrm(np.cross(X,c_-a_)); return np.stack([X,N,np.cross(X,N)],1)
        k=B['armL']+3*i; M[k]=mat(fr(s1,e1,w1)@fr(s0,e0,w0).T,s0,s1); X0,N0=nrm(w0-e0),nrm(np.cross(e0-s0,w0-e0)); X1,N1=nrm(w1-e1),nrm(np.cross(e1-s1,w1-e1)); M[k+1]=mat(np.stack([X1,N1,np.cross(X1,N1)],1)@np.stack([X0,N0,np.cross(X0,N0)],1).T,e0,e1)
        # 头一帧拐弯处不拧：上臂前臂用同一个平面
        Rw=rod(h['lat'],a)@Rz(1.6*float(dx(u))); M[k+2]=mat(Rw,w0,w1)
        for j in range(4): c=h['K'][j] if j<3 else h['tk']; M[B['fL']+4*i+j]=mul(M[k+2],mat(rod(h['lat'],float(fi[j](u))*(1 if j<3 else .5)),c,c))
    tl=np.array(TAIL); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(tl,axis=0),axis=1))]; L/=L[-1]; M_=M[0]
    for k in range(4):
        c=np.array([np.interp(k/4,L,tl[:,q]) for q in range(3)]); u=t-4.5*k; a=float(TA(u%T_))*(.45+.22*k); b=float(TV((u-3)%T_))*(.3+.4*k); M_=mul(M_,mat(Rz(rad(a))@Rx(rad(b)),c,c)); M[B['tail']+k]=M_
    return np.array(M,np.float32),br
_C={}
def data(lod=0):
    if lod not in _C:
        R=rest(lod); _C[lod]=dict(R,E=eyes(),S=sphere(),S2=sphere(20,12))
    return _C[lod]
def posed(t,lod=0):
    """第 t 帧：返回 [(顶点, 面, 法线, 标签数组或名字)]，单位身高 1"""
    D=data(lod); A=D['A']; M,br=bones(t); W=A[:,6:6+NB]; X=(W@M.reshape(NB,12)).reshape(-1,3,4); v,n=A[:,:3],A[:,3:6]; v=v+n*(A[:,6+NB]*(.0055*br))[:,None]; P=np.einsum('nij,nj->ni',X[:,:,:3],v)+X[:,:,3]; N=np.einsum('nij,nj->ni',X[:,:,:3],n); N/=np.linalg.norm(N,axis=1,keepdims=True); out=[(P,D['f'],N,D['lab'])]
    H=M[2]; Q=lambda q:(q-NECK)@P0.Rh.T+P0.neck; go=lambda q:Q(q)@H[:,:3].T+H[:,3]; gn=lambda q:q@P0.Rh.T@H[:,:3].T; b=float(np.clip(BLK(t%T_),0,1)); sv,sf=D['S']; s2,f2=D['S2']
    for (c,R,r),x in zip(D['E'],(1,-1)):
        q=sv*np.array(r); m=sv/np.array(r); k=1-.90*b; q=q*(1+.10*b,1,k)+np.stack([0*q[:,0],0*q[:,0],b*(.013*(sv[:,0]**2)-.013)],1); m=m/np.array([1,1,k]); out.append((go(q@R.T+c),sf,gn(m@R.T)/np.linalg.norm(m,axis=1)[:,None],'eye'))
        for (a,e),sz in (((-.40,.46),.0115),((.36,-.42),.0052)):     # 眼里两点高光，贴在眼珠上
            y=-np.sqrt(max(1-a*a-e*e,0)); q0=np.array([a*r[0],y*r[1],e*r[2]*k]); g=nrm(np.array([a/r[0],y/r[1],e/r[2]])); X_=nrm(np.cross((0,0,1),g)); Fm=np.stack([X_,g,np.cross(X_,g)],1); q=(s2*np.array([sz,.0016,sz*1.15*max(1-1.6*b,.02)]))@Fm.T+q0; out.append((go(q@R.T+c),f2,gn(s2@Fm.T@R.T),'hl' if b<.5 else 'eye'))
    out.append((go(D['nv']),D['nf'],gn(D['nn']),'nose')); return out
