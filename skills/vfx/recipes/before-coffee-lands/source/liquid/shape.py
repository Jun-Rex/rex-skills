# 咖啡造型：所有笔画都在「停住那一刻」定形，每个点都带离开杯口后的年龄 age，可按抛物线倒推/推进。
import numpy as np, numba as nb
from scipy.interpolate import PchipInterpolator, CubicSpline, make_interp_spline
from scipy.ndimage import map_coordinates, gaussian_filter, spline_filter
from scipy.spatial import cKDTree
G=np.array([0,0,-9.81]); AGE=.24          # 最早一股离开杯口的年龄（秒）
CUP=np.array([.06,.055,.791]); RI=.036; HERO=np.array([.02,-.15,.78])
def unit(v): return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
def noise2(rng,s,y,lo,hi,n=14,stretch=1.):
    # 随机正弦叠加；lo..hi 为波长范围（米）
    o=np.zeros(np.broadcast(s,y).shape)
    for _ in range(n):
        L=np.exp(rng.uniform(np.log(lo),np.log(hi))); a=rng.uniform(0,2*np.pi); o+=np.sin(2*np.pi*(s*np.cos(a)/stretch+y*np.sin(a))/L+rng.uniform(0,2*np.pi))
    return o/np.sqrt(n/2)
@nb.njit(parallel=True)
def inside(P,Q):
    o=np.zeros(len(P),np.bool_)
    for i in nb.prange(len(P)):
        x,y=P[i]; c=False; j=len(Q)-1
        for k in range(len(Q)):
            if (Q[k,1]>y)!=(Q[j,1]>y) and x<(Q[j,0]-Q[k,0])*(y-Q[k,1])/(Q[j,1]-Q[k,1])+Q[k,0]: c=not c
            j=k
        o[i]=c
    return o
def resample(P,d):
    l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; n=max(int(l[-1]/d),3); t=np.linspace(0,l[-1],n+1); return np.stack([np.interp(t,l,P[:,c]) for c in range(P.shape[1])],1)
class Sheet:
    """薄片：中心线 + 展宽方向 + 卷曲 + 起伏；边缘为带扇贝形缺口的多边形，缺口之间的尖角长手指。"""
    def __init__(s,ctrl,wid,beta,ctr,half,curl,seed,age,nq=720,nb=300,lam=(.012,.35),rim=(.0014,.0026),holes=(),ripple=1.,wave=1.,q0f=.28,qend=.93,fing=(.012,.55),lag=.0,thick_noise=.32):
        rng=np.random.default_rng(seed); s.rng=rng; s.age0=age
        C=np.array(ctrl,float); q=np.linspace(0,1,nq); b=np.linspace(-1,1,nb); s.q,s.b=q,b
        cs=make_interp_spline(C[:,0],C[:,1:],k=3); c=cs(q); T=unit(cs(q,1))
        w=PchipInterpolator(*np.array(wid).T)(q); be=PchipInterpolator(*np.array(beta).T)(q); cu=PchipInterpolator(*np.array(curl).T)(q); hh=np.exp(PchipInterpolator(np.array(half)[:,0],np.log(np.array(half)[:,1]))(q))
        inw=np.asarray(ctr)-c; inw=unit(inw-(inw*T).sum(1,keepdims=True)*T)
        aw=np.cross(T,inw); aw*=np.sign((aw@np.array([0,1.,0.])).mean()+1e-9)
        # 根部的展宽方向 = 杯口横向 x
        W=np.cos(be)[:,None]*aw+np.sin(be)[:,None]*inw
        rx=np.array([1.,0,0]); rx=unit(rx-(T@rx)[:,None]*T); sg=np.sign((W[nq//5]@rx[nq//5])); sg=1 if sg==0 else sg
        k=np.clip(q/.33,0,1); k=(k*k*(3-2*k))[:,None]; W=unit(rx*sg*(1-k)+W*k); W=unit(W-(W*T).sum(1,keepdims=True)*T)
        for i in range(3): W[:,i]=gaussian_filter(W[:,i],nq*.02,mode='nearest')
        N=np.cross(T,W); N*=np.sign(N[0,2]); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; s.L=L; s.w=w
        Q,Bb=np.meshgrid(q,b,indexing='ij'); S_,Y=L[:,None]*np.ones_like(Bb),Bb*w[:,None]; s.S_,s.Y=S_,Y
        amp=wave*np.clip((Q-.12)/.6,0,1)**1.3; disp=amp*(.0042*noise2(rng,S_,Y,.045,.11,8)+.0011*noise2(rng,S_,Y,.016,.035,10))
        X=c[:,None]+(Bb*w[:,None])[...,None]*W[:,None]+N[:,None]*(cu[:,None]*Bb**2*w[:,None]+disp)[...,None]-T[:,None]*(lag*Bb**2*w[:,None])[...,None]
        s.X=X; s.N=N; s.T=T; s.W=W; Lq=L[-1]
        # —— 边缘 ——
        qq=np.linspace(.015,qend,900); tip=np.clip((qq-.62)/(qend-.62),0,1); bb=.8*np.sqrt(np.clip(1-tip**3.2,0,1)); ss=np.interp(qq,q,L); ww=np.interp(qq,q,w)
        base=np.r_[np.stack([ss,-bb*ww],1),np.stack([ss,bb*ww],1)[::-1]]; base=resample(base,.0005)
        tan=unit(np.gradient(base,axis=0)); nor=np.stack([tan[:,1],-tan[:,0]],1); nor*=np.sign(((base-[Lq*.4,0])*nor).sum(1).mean())
        base=base+nor*(noise2(rng,base[:,0],base[:,1],.05,.12,6)*.004*np.clip((base[:,0]/Lq-.2)/.4,0,1))[:,None]
        tan=unit(np.gradient(base,axis=0)); nor=np.stack([tan[:,1],-tan[:,0]],1); nor*=np.sign(((base-[Lq*.4,0])*nor).sum(1).mean())
        arc=np.arange(len(base))*.0005; ok=base[:,0]>q0f*Lq; i0,i1=np.nonzero(ok)[0][[0,-1]]
        A=[arc[i0]]
        while A[-1]<arc[i1]: A.append(A[-1]+lam[0]*np.exp(rng.normal(0,lam[1]))*(1.25 if base[min(int(A[-1]/.0005),len(base)-1),0]<.5*Lq else 1))
        A=np.array(A[:-1]); inset=np.zeros(len(base)); cusp=np.zeros(len(base))
        for a,b_ in zip(A[:-1],A[1:]):
            m=(arc>=a)&(arc<=b_); x=(arc[m]-a)/(b_-a); g=np.clip((base[int(a/.0005),0]/Lq-q0f)/.25,.25,1); inset[m]=(b_-a)*rng.uniform(.16,.46)*g*(4*x*(1-x))**.85; cusp[m]=np.exp(-np.minimum(x,1-x)*(b_-a)/.0025)
        s.out=base-nor*inset[:,None]; polys=[(s.out,np.interp(base[:,0]/Lq,[.1,.9],rim)*(1+.38*cusp)*(1+.18*noise2(rng,arc,arc*0,.008,.03,8)),False)]
        for (hq,hb,r,el,an) in holes:
            th=np.linspace(0,2*np.pi,240,endpoint=False); rr=r*(1+.10*np.sin(2*th+rng.uniform(0,6))+.07*np.sin(3*th+rng.uniform(0,6))+.03*np.sin(5*th+rng.uniform(0,6)))
            p=np.stack([rr*np.cos(th)*el,rr*np.sin(th)/np.sqrt(el)],1); ca,sa=np.cos(an),np.sin(an); p=p@np.array([[ca,sa],[-sa,ca]])+[np.interp(hq,q,L),hb*np.interp(hq,q,w)]
            polys.append((p,np.full(len(p),.0007+.05*r)*(1+.2*np.sin(3*th+rng.uniform(0,6))+.12*np.sin(7*th+rng.uniform(0,6))),True))
        s.polys=polys; s.anch=A; s.arc=arc; s.nor=nor; s.base=base
        # 半厚：根厚梢薄，顺流向的条纹，随机厚薄
        s.h0=hh[:,None]*np.exp(thick_noise*np.clip(Q/.3,0,1)*(.7*noise2(rng,S_,Y,.012,.05,12,2.5)+.4*noise2(rng,S_*.12,Y,.006,.02,8)))
        s.ripple=ripple; s.rm=np.clip(.6+.6*noise2(rng,S_,Y,.02,.06,6),0,1.4)
        s.age=np.clip(age*Q**.85,1e-4,None)     # 每个点离开杯口多久
        s.P0=None; s.lip=lambda bv:np.stack([CUP[0]+np.clip(bv,-1,1)*.027,np.full(np.shape(bv),.008),CUP[2]-np.sqrt(RI**2-(np.clip(bv,-1,1)*.027)**2)+.006],-1)
        s.P0=s.lip(Bb*np.sign(W[0,0])); s.V=(X-s.P0-.5*G*s.age[...,None]**2)/s.age[...,None]
        J=np.linalg.norm(np.cross(np.gradient(X,axis=0),np.gradient(X,axis=1)),axis=-1); s.J=J
        s.finish()
    def pos(s,sy,X=None):
        X=s.X if X is None else X; co=s.__dict__.setdefault('co',{}); k=id(X)
        if k not in co:
            if len(co)>4: co.clear()
            co[k]=(X,[spline_filter(X[...,c],order=3,mode='nearest') for c in range(X.shape[-1])])
        qi=np.interp(sy[:,0],s.L,np.arange(len(s.q))); bi=(sy[:,1]/np.interp(sy[:,0],s.L,s.w)+1)/2*(len(s.b)-1)
        return np.stack([map_coordinates(f,[qi,bi],order=3,mode='nearest',prefilter=False) for f in co[k][1]],1)
    def finish(s,X=None,grow=0.,hs=1.):
        """算边距 e 与圆边半径 R。X 为当前时刻的曲面；grow 为破洞比停住时多长大的半径（米）"""
        X=s.X if X is None else X; Gd=np.stack([s.S_,s.Y],-1).reshape(-1,2); pts=[];rad=[];ins=np.ones(len(Gd),bool)
        for p,r,hole in s.polys:
            if hole:
                c=p.mean(0); d=np.linalg.norm(p-c,axis=1); k=max(1+grow/d.mean(),0)
                if k<.12: continue
                p=c+(p-c)*k; r=r*k**.5
            p=np.concatenate([p,p[:1]]); r=np.r_[r,r[0]]; rs=resample(np.c_[p,r],.0003); pts.append(s.pos(rs[:,:2],X)); rad.append(rs[:,2]); i=inside(Gd,p); ins&=(~i if hole else i)
        pts=np.concatenate(pts); rad=np.concatenate(rad); d,i=cKDTree(pts).query(X.reshape(-1,3),workers=2,k=4); wt=1/(d+2e-4)**2; R=(rad[i]*wt).sum(1)/wt.sum(1)
        sh=X.shape[:2]; e=np.where(ins,d[:,0],-d[:,0]).reshape(sh); R=gaussian_filter(R.reshape(sh),(2,1.2))
        h=s.h0*hs; ee=np.clip(e,0,None)
        h=h*(1+s.ripple*.22*s.rm*np.sin(2*np.pi*(ee/.0036)**.8)*np.exp(-ee/.006)*np.clip(ee/.003,0,1)); h=np.minimum(h,.0085)
        s.F=np.concatenate([X,h[...,None],e[...,None],np.maximum(R,h*1.05)[...,None]],-1); return s.F
class Coffee:
    def __init__(s,seed=7):
        s.rng=np.random.default_rng(seed); s.sheets=[]; s.chains=[]; s.balls=[]; s.drops=[]   # chain:(pts,r,k,P0,V,age) ball:(c,r3,rot,k,P0,V,age)
    def bal(s,X,age,P0=None):
        X=np.atleast_2d(X); P0=np.array([.06,.005,.772]) if P0 is None else P0; age=np.broadcast_to(age,len(X))[:,None]; return P0,(X-P0-.5*G*age**2)/age
    def chain(s,p,r,k,age,P0=None): P0,V=s.bal(p,age,P0); s.chains.append(dict(p=p,r=r,k=k,P0=P0,V=V,age=np.broadcast_to(age,len(p)).copy()))
    def ball(s,c,r3,R,k,age,P0=None): P0,V=s.bal(c,age,P0); s.balls.append(dict(c=c,r=np.asarray(r3,float),R=R,k=k,P0=P0,V=V[0],age=age))
    def drop(s,c,r,age,amp=None,axis=None,P0=None):
        P0,V=s.bal(c,age,P0); g=s.rng; amp=g.gamma(2.,.022) if amp is None else amp; ax=unit(g.normal(size=3)) if axis is None else unit(np.asarray(axis,float))
        s.drops.append(dict(c=np.asarray(c,float),r=r,amp=amp,ax=ax,sd=int(g.integers(1<<30)),P0=P0,V=V[0],age=age))
    def rot(s,a):
        a=unit(a); u=unit(np.cross(a,[.3,.5,.8])); return np.stack([a,u,np.cross(a,u)])
    def thread(s,p,r0,age,k=.0012,beads=1.,taper=None,brk=0.,ends=(1.,1.),P0=None,lamk=9.):
        """拉丝：沿曲线变半径，串珠间距按瑞利-普拉托 λ≈9r，大小珠交替；个别处断开成滴"""
        g=s.rng; p=resample(p,.00045); n=len(p); l=np.arange(n)*.00045; L=l[-1]; age=np.interp(np.linspace(0,1,n),np.linspace(0,1,len(np.atleast_1d(age))),np.atleast_1d(age))
        tp=np.ones(n) if taper is None else np.interp(l/L,*np.array(taper).T); r=r0*tp*(1+.16*noise2(g,l,l*0,.006,.03,6)); r=np.maximum(r,.00022)
        T=unit(np.gradient(p,axis=0)); x=g.uniform(.5,2.)*lamk*r0; bx=[]
        while x<L-2*r0 and beads>0:   # 间距围着 λ≈9r 大幅散开；有的段落光滑没有珠，有的挤着两三颗
            i=int(x/.00045); lam=lamk*r[i]*np.exp(g.normal(.25,.55)); big=r[i]*np.clip(np.exp(g.normal(.42,.38)),1.12,3.4)*beads**.3; bx.append((x,big)); x+=lam+big*1.5
            if g.random()<.22: x+=lamk*r0*g.uniform(1.5,3.5)
        for j,(x,big) in enumerate(bx):
            i=int(x/.00045); el=g.uniform(1.,1.45); s.ball(p[i],[big*el,big/el**.5,big/el**.5],s.rot(T[i]),r[i]*2.2,age[i],P0)
            if j and g.random()<.3:   # 两颗大珠之间的卫星小珠
                xm=(x+bx[j-1][0])/2; i2=int(xm/.00045); rr=r[i2]*g.uniform(1.15,1.6); s.ball(p[i2],[rr*1.1,rr,rr],s.rot(T[i2]),r[i2]*1.5,age[i2],P0)
        # 珠与珠之间抽细
        if len(bx)>1:
            X=np.array([b[0] for b in bx]); dd=np.abs(l[:,None]-X[None]).min(1); gap=np.interp(l,X[:-1]/2+X[1:]/2,np.diff(X))/2; r=r*(1-.42*np.clip(dd/gap,0,1)**1.5)
        cut=np.zeros(n,bool)
        for a,b in zip(bx[:-1],bx[1:]):
            if g.random()<brk: m=(l>a[0]+a[1]*1.3)&(l<b[0]-b[1]*1.3); cut|=m
        i=0
        while i<n:
            if cut[i]: i+=1; continue
            j=i
            while j<n and not cut[j]: j+=1
            if j-i>=3:
                rr=r[i:j].copy(); m=min(8,(j-i)//2)
                if i>0: rr[:m]*=np.linspace(.35,1,m)
                if j<n: rr[-m:]*=np.linspace(1,.35,m)
                s.chain(p[i:j],np.maximum(rr,.00018),k,age[i:j],P0)
            i=j
        for e,i,f in((ends[0],0,1),(ends[1],n-1,-1)):
            if e>0: rr=r0*tp[i]*1.7*e; s.ball(p[i],[rr*1.2,rr,rr],s.rot(T[i]),r[i]*2,age[i],P0)
        return p,T
    def fingers(s,sh,mean=.010,sd=.75,rb=1.35,push=(0,0,0),sat=1.,k=.0030,skip=.22,bias=.35,hook=.25,f0=.42):
        """边缘尖角上的小柱。三种混着来：没分出头的短锥、收腰带小头的、拉成长丝串珠的。前方沿同方向甩出越来越稀的水珠"""
        g=s.rng; Lq=sh.L[-1]
        for a in sh.anch[1:-1]:
            i=int(a/.0005); sy=sh.out[i]; pol=sh.polys[0]; R=pol[1][i]; fr=sy[0]/Lq; kind=g.random()
            if g.random()<skip+(.45 if fr<f0 else 0): continue
            d2=sh.nor[i]+[bias,0]; d2=d2/np.linalg.norm(d2)
            eps=.0015; P=sh.pos(np.array([sy,sy+d2*eps,sy-d2*R*.8])); D=unit(P[1]-P[0])
            age=float(np.interp(sy[0],sh.L,sh.age[:,0])); P0=sh.pos(sy[None],sh.P0)[0]
            typ=0 if kind<.38 else (1 if kind<.78 else 2)
            if fr<f0: typ=0
            L=mean*np.exp(g.normal(0,sd*.6))*np.clip(.3+fr,.4,1.25)*[.55,1.1,2.4][typ]; D=unit(D+g.normal(0,[.12,.2,.28][typ],3)+np.array(push)); side=unit(np.cross(D,g.normal(size=3)))
            u=np.linspace(0,1,40)[:,None]; bend=g.normal(0,.16)*L; b2=g.normal(0,.05)*L
            crv=P[2]+(P[0]-P[2]+D*L)*u+side*(bend*u*u+b2*np.sin(2*np.pi*u))+np.array([0,0,-hook*L])*u*u
            rn=R*[g.uniform(.55,.8),g.uniform(.42,.7),g.uniform(.26,.42)][typ]; p=resample(crv,.0004); l=np.arange(len(p))*.0004; T=unit(np.gradient(p,axis=0)); x=l/l[-1]
            r=rn*(1+.14*noise2(g,l,l*0,.004,.014,5))*(1-[.25,.3,.3][typ]*x)+(rb*R*g.uniform(.85,1.25)-rn)*np.exp(-(l/([2.2,1.7,1.6][typ]*R))**1.3); r=np.maximum(r,.00024)
            s.chain(p,r,k,age,P0); tips=r[-1]
            if typ==2:
                q=l[-1]-g.uniform(4,9)*rn
                while q>3.5*R: i2=int(q/.0004); rr=rn*np.exp(g.normal(.42,.3)); e=g.uniform(1.05,1.5); s.ball(p[i2],[rr*e,rr,rr],s.rot(T[i2]),rn*2.4,age,P0); q-=rn*(5+g.gamma(2.,2.6))
            rt=max(tips*[g.uniform(1.05,1.3),g.uniform(1.35,1.9),g.uniform(1.5,2.6)][typ],.0004); s.ball(p[-1],[rt*g.uniform(1.05,1.5),rt,rt],s.rot(T[-1]),tips*2.6,age,P0)
            if g.random()<[.35,.7,.85][typ]*sat:
                x=rt; c=p[-1]; dd=T[-1]
                for m in range(1+g.poisson(1.1*sat)):
                    rr=np.clip(R*.55*np.exp(g.normal(-.1,.6)),.0003,.0042); x+=rt+rr+g.exponential(.009)+.0012; q=c+dd*x+g.normal(0,.09,3)*x+np.array([0,0,-1.5])*x*x; s.drop(q,rr,age,axis=dd,P0=P0,amp=g.gamma(2,.035))
                    for _ in range(g.poisson(.8)): s.drop(q-dd*(rr+g.uniform(.0008,.005))+g.normal(0,.0009,3),max(rr*g.uniform(.12,.35),.00018),age,P0=P0)
    def claw(s,sh,fr,side,L,hook,r1=.0026,r2=.0008,out=(0,0,0),head=.0021,tail=3,k=.0035,curl=.0):
        """浪尖的爪子：粗根细梢、往下勾，头上一颗珠，再往前甩几滴"""
        g=s.rng; i=np.argmin(np.abs(sh.out[:,0]/sh.L[-1]-fr)+(sh.out[:,1]*side<0)*9); i=max(range(max(i-25,1),min(i+25,len(sh.out)-1)),key=lambda j:sh.polys[0][1][j]); sy=sh.out[i]; d2=unit(sh.nor[i]+[.7,0]); P=sh.pos(np.array([sy-d2*.004,sy,sy+d2*.0015])); D=unit(unit(P[2]-P[1])+np.array(out)); sd=unit(np.cross(D,[0,0,1.]))
        u=np.linspace(0,1,60)[:,None]; crv=P[0]+(P[1]-P[0])*np.minimum(u*6,1)+D*L*u+np.array([0,0,-hook*L])*u**2+sd*(curl*L)*u**2; p=resample(crv,.0004); l=np.arange(len(p))*.0004; x=l/l[-1]; T=unit(np.gradient(p,axis=0))
        age=float(np.interp(sy[0],sh.L,sh.age[:,0])); P0=sh.pos(sy[None],sh.P0)[0]; r=(r2+(r1-r2)*np.exp(-(l/(.30*L))**1.4))*(1+.12*noise2(g,l,l*0,.005,.018,5)); r[-6:]*=.9; s.chain(p,r,k,age,P0)
        for q in np.sort(g.uniform(.35,.9,g.integers(0,3))): i2=int(q*(len(p)-1)); rr=r[i2]*g.uniform(1.25,1.9); s.ball(p[i2],[rr*1.35,rr,rr],s.rot(T[i2]),r[i2]*2.6,age,P0)
        s.ball(p[-1],[head*1.18,head*.97,head*.97],s.rot(T[-1]),r2*3,age,P0); q=p[-1]; x=head
        for m in range(tail): rr=head*np.exp(g.normal(-.35,.5)); x+=rr*1.5+g.exponential(.008)+.002; s.drop(q+T[-1]*x+np.array([0,0,-3.])*x*x+g.normal(0,.06,3)*x,rr,age,axis=T[-1],amp=g.gamma(2,.045),P0=P0)
    def spray(s,sh,n,q=(.45,.95),dist=.02,spread=.5,push=(0,0,0),shape=.9,scale=.0007,rmax=.004,side=None):
        """碎珠：从边缘沿切向甩出去，离边越远越稀，大小按伽马分布"""
        g=s.rng; Lq=sh.L[-1]; fr=sh.out[:,0]/Lq; ok=(fr>q[0])&(fr<q[1])
        if side: ok&=(sh.out[:,1]*side>0)
        idx=np.nonzero(ok)[0]; hub=g.choice(idx,max(n//9,2))          # 成簇，不均匀撒
        for _ in range(n):
            i=int(np.clip(g.choice(hub)+g.normal(0,9),0,len(sh.out)-1)); sy=sh.out[i]; d2=unit(sh.nor[i]+[.6,0]); P=sh.pos(np.array([sy,sy+d2*.0015])); D=unit(unit(P[1]-P[0])+g.normal(0,spread,3)*.6+np.array(push))
            age=float(np.interp(sy[0],sh.L,sh.age[:,0])); P0=sh.pos(sy[None],sh.P0)[0]; r=np.clip(.0002+g.gamma(shape,scale),.0002,rmax); x=.003+r+g.exponential(dist)*(1.3-.3*min(r/.002,1.5)); s.drop(P[0]+D*x+np.array([0,0,-1.])*x*x,r,age,axis=D,P0=P0)
