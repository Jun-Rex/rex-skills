# 从停住那一刻往前倒、往后推。t=距停住的秒数。
# 倒放：每个点都记着离开杯口的年龄和初速，抛物线倒推回杯口；还没出杯的归到杯里的液面。
# 推进：同一条抛物线往前走，薄片按面积守恒变薄，破洞按泰勒-库利克速度长大，细丝按瑞利-普拉托时间断开；快落地时把体积交给 splash.py。
import sys; from design import *
TEND=-.12; TBEG=-.42
def cup(t):
    u=np.clip((np.asarray(t,float)-TBEG)/(TEND-TBEG),-1.,1.); w=np.where(u>0,.45*u+.55*u*u,.45*u+.1643*u*u); ph=np.radians(20+70*w); wob=np.where(np.asarray(t)>TEND,np.exp(-np.clip(np.asarray(t)-TEND,0,None)/.05)*np.sin(np.clip(np.asarray(t)-TEND,0,None)*70)*.03,0); ph=np.clip(ph-np.abs(wob),0.0,np.pi/2)
    k=np.clip(u,0,1); py=.010+.091*k*k*(3-2*k); up=np.stack([0*ph,-np.sin(ph),np.cos(ph)],-1); bk=np.stack([0*ph,np.cos(ph),np.sin(ph)],-1); piv=np.stack([0*ph+CUP[0],py,0*ph+.751],-1); return piv+.04*bk+.046*up,up,bk,ph
def lip(t,x): # 杯口下沿，x 为横向偏移
    c,up,bk,_=cup(t); return c+.046*up-bk*(np.sqrt(np.clip(RI**2-x*x,0,None))-.006)[...,None]+np.stack([x,0*x,0*x],-1)
class Motion:
    def __init__(s,c):
        s.c=c; s.sh=[]
        for A in c.sheets:
            qL=.10; Q=np.repeat(A.q[:,None],len(A.b),1); T=A.age0; age=np.where(Q>qL,T*((Q-qL)/(1-qL)).clip(0)**.85,-(qL-Q)*T*1.2); sx=np.clip(A.b,-1,1)[None]*.027*np.sign(A.W[0,0])*np.ones_like(Q); P0=lip(-age,sx)
            V=(A.X-P0-.5*G*np.maximum(age,0)[...,None]**2)/np.maximum(age,1e-3)[...,None]; i=np.searchsorted(age[:,0],.035); V[:i]=V[i]; 
            for a in range(3): V[...,a]=gaussian_filter(V[...,a],(6,2))
            P0=A.X-V*age[...,None]-.5*G*np.maximum(age,0)[...,None]**2; s.sh.append((age,P0,V))
        def reb(X,age,P0): # 笔画/水珠：换成翻倒中杯口的位置再求初速
            age=np.maximum(np.asarray(age,float),.03); q=lip(-age,np.full(np.shape(age),0.)+np.clip(P0[0]-CUP[0],-.027,.027)); return q,(X-q-.5*G*age[...,None]**2)/age[...,None]
        for d in c.chains+c.balls+c.drops: X=d['p'] if 'p' in d else d['c']; d['Q'],d['U']=reb(X,d['age'],np.asarray(d['P0']))
        r=np.random.default_rng(1); p=r.uniform(-1,1,(60000,3)); p=p[(p[:,0]**2+p[:,1]**2<1)]; s.cav=p*[RI-.0003,RI-.0003,.0425]; s.vol=np.pi*(RI-.0003)**2*.085
        s.v0=s.level_vol(POOL[8:11],POOL[11:14],0.); s.out0=s.outvol(0.)
    def cavw(s,t): c,up,bk,_=cup(t); return c+s.cav[:,:1]*[1,0,0]+s.cav[:,1:2]*bk+s.cav[:,2:]*up+.001*up
    def level_vol(s,p,n,t): return ((s.cavw(t)-p)@n<0).mean()*s.vol
    def outvol(s,t): return sum(float((2*A.h0*A.J*(A.F[...,4]>0)*(ag+t>0)).sum()) for A,(ag,_,_) in zip(s.c.sheets,s.sh))
    def pool(s,t):
        k=np.clip((t-TBEG)/(TEND-TBEG),0,1); n=unit(np.array([0,.30*(1-k)*np.cos(6*k)-.10*k,1.])); 满=np.clip((-.15-t)/.09,0,1); 满=满*满*(3-2*满);   # 没倒之前杯里是满的，歪过来能看见液面
        v=min(s.v0+s.out0-s.outvol(t),165e-6)*(1-满)+.84*s.vol*满 if t<=0 else max(s.v0-(s.outvol(t)-s.out0),0)
        w=s.cavw(t)@n; f=v/s.vol; c,up,_,_=cup(t)
        if f<.01: return None
        return np.array([*(c+.001*up),*up,RI-.0003,.0425,*(np.quantile(w,min(f,.999))*n),*n])
    def at(s,t):
        S=[];C=[];Bl=[];D=[]
        for A,(ag,P0,V) in zip(s.c.sheets,s.sh):
            a=ag+t
            if a.max()<.012: continue
            X=P0+V*a[...,None]+.5*G*np.maximum(a,0)[...,None]**2; J=np.linalg.norm(np.cross(np.gradient(X,axis=0),np.gradient(X,axis=1)),axis=-1); hs=np.clip(A.J/np.maximum(J,1e-12),.3,6)
            F=A.finish(X,grow=.27*t,hs=hs); sp=np.linalg.norm(V,axis=-1); F[...,4]=np.minimum(F[...,4],np.maximum(a,-.02)*np.minimum(sp,2.)+.012 if t<0 else 9); S.append(F)
        for d in s.c.chains:
            a=d['age']+t; m=a>.004
            if m.sum()<4 or not m.all(): continue
            p=d['Q']+d['U']*a[:,None]+.5*G*a[:,None]**2; l0=np.linalg.norm(np.diff(d['p'],axis=0),axis=1).sum(); l=np.linalg.norm(np.diff(p,axis=0),axis=1).sum(); r=d['r']*np.clip((l0/max(l,1e-9))**.5,.5,1.8)
            if t>0: tb=2.6*2.9*np.sqrt(1000*np.maximum(d['r'],2e-4)**3/.055); r=r*np.sqrt(np.clip(1-t/tb,0,1)); 
            ok=r>.00016; i=0
            while i<len(p):
                if not ok[i]: i+=1; continue
                j=i
                while j<len(p) and ok[j]: j+=1
                if j-i>3: C.append((p[i:j],r[i:j],d['k']))
                i=j
        for d in s.c.balls:
            a=d['age']+t
            if a>.004: gr=(1+.25*min(t/.05,1)) if t>0 else np.clip(a/d['age'],0,1)**.3; Bl.append((d['Q']+d['U']*a+.5*G*a*a,d['r']*gr,d['R'],d['k']*(1 if t<=0 else max(1-t/.04,.05))))
        for d in s.c.drops:
            a=d['age']+t
            if a>.02: om=np.sqrt(8*.055/(1000*d['r']**3)); D.append((d,d['Q']+d['U']*a+.5*G*a*a,d['r']*np.clip(a/d['age'],0,1)**.5,om*t))
        return S,C,Bl,D
    def mesh(s,t,vox,log=print):
        from field import build
        S,C,Bl,D=s.at(t); v,f=build(vox,S,C,Bl,pool=s.pool(t),log=log); V=[v];F=[f];n=len(v)
        for d,c,r,ph in D:
            if c[2]-r<0: continue
            a,b=drop_mesh(d,c,r,vox,ph); V.append(a);F.append(b+n);n+=len(a)
        return np.concatenate(V),np.concatenate(F)
if __name__=='__main__':
    from field import *; import time
    m=Motion(design()); print('杯里剩',m.v0*1e6,'ml  片里',m.out0*1e6,'ml'); vox=float(sys.argv[1])
    for t in map(float,sys.argv[3:]): T=time.time(); v,f=m.mesh(t,vox); ply(f'{sys.argv[2]}_{round(t*1000):+04d}.ply',v,f); print(t,len(f),round(time.time()-T,1),'秒',flush=True)
