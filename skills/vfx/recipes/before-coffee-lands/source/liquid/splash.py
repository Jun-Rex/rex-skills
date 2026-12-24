# 落地：空中的部分照抛物线往下掉，碰到地面就没入水渍；水渍、水冠和甩丝按撞击时刻长出来。python splash.py 输出目录 体素 时刻..
import sys,os,time
from motion import *; from field import *; from frames import vel,save
from scipy.ndimage import gaussian_filter as gf
R=np.random.default_rng(77)
# 撞击点：时刻、位置、溅开半径、力度
撞=[(.155,(-.030,-.250),.105,1.),(.185,(-.055,-.285),.120,1.1),(.215,(.000,-.225),.115,1.),(.245,(-.085,-.300),.095,.9),(.275,(.075,-.265),.080,.8),(.300,(.170,-.250),.055,.55),(.262,(-.130,-.335),.060,.6)]
丝=[];珠=[]
撞=[(a,b,c*1.22,d) for a,b,c,d in 撞]
for t0,(x,y),r,f in 撞:
    n=int(30*f); az=np.sort(R.uniform(0,2*np.pi,n))
    for a in az:
        el=np.radians(R.choice([R.uniform(12,34),R.uniform(35,68)],p=[.5,.5])); v=f*np.exp(R.normal(.60,.30)); d=np.array([np.cos(a)*np.cos(el),np.sin(a)*np.cos(el),np.sin(el)])
        丝.append(dict(t0=t0+R.uniform(0,.018),c=np.array([x,y,.001])+d*[1,1,0]*r*R.uniform(.12,.42),v=d*v,du=R.uniform(.018,.040),r=R.uniform(.0015,.0042)*f**.4,br=R.uniform(.055,.12),ph=R.uniform(0,6.28),w=R.normal(0,.10,3)))
    for _ in range(int(120*f)):
        a=R.uniform(0,2*np.pi); el=np.radians(R.uniform(8,80)); v=f*np.exp(R.normal(.60,.42)); 珠.append(dict(t0=t0+R.exponential(.012),c=np.array([x,y,.002])+np.array([np.cos(a),np.sin(a),0])*r*R.uniform(.1,.6),v=v*np.array([np.cos(a)*np.cos(el),np.sin(a)*np.cos(el),np.sin(el)]),r=float(np.clip(.0005+R.gamma(1.3,.0010),.0005,.0055)),sd=int(R.integers(1<<30))))
# 水渍：随角度起伏的边 + 指头
瓣=[[(R.integers(2,7),R.uniform(0,6.28),R.normal(0,.10)) for _ in range(4)]+[(R.integers(9,24),R.uniform(0,6.28),R.normal(0,.055)) for _ in range(5)] for _ in 撞]
g=.0016; X,Y=np.meshgrid(np.arange(-.42,.44,g),np.arange(-.66,.06,g),indexing='ij')
def 水渍(t,点):
    s=np.full(X.shape,-1.)
    for (t0,(x,y),r,f),q in zip(撞,瓣):
        a=t-t0
        if a<=0: continue
        rr=r*(1-np.exp(-a/.040)); th=np.arctan2(Y-y,X-x); e=1+sum(A*np.sin(k*th+p) for k,p,A in q); d=rr*e-np.hypot(X-x,Y-y); s=np.logaddexp(s*160,d*160)/160
    for x,y,r in 点: 
        i0,i1=int((x-r*1.4+.42)/g),int((x+r*1.4+.42)/g)+2; j0,j1=int((y-r*1.4+.66)/g),int((y+r*1.4+.66)/g)+2
        if i0<0 or j0<0 or i1>=X.shape[0] or j1>=X.shape[1]: continue
        k=np.s_[i0:i1,j0:j1]; s[k]=np.maximum(s[k],r-np.hypot(X[k]-x,Y[k]-y))
    H=.0042*np.sqrt(np.clip(1-(1-np.clip(s/.0055,0,1))**2,0,1))      # 边上鼓起的圆弧，中间摊平
    波=np.zeros_like(H)
    for (t0,(x,y),r,f) in 撞:
        a=t-t0
        if a>0: d=np.hypot(X-x,Y-y); 波+=f*np.exp(-a/.17)*np.sin(2*np.pi*(d-.55*a)/.030)*np.exp(-((d-.5*a)/.05)**2)
    H=np.where(s>0,H*(1+.42*np.tanh(波))+.0002,0); H=gf(H,.8); return H
def 网格(H):
    k=H>.00012; id=-np.ones(H.shape,int); id[k]=np.arange(k.sum()); a,b,c,d=id[:-1,:-1],id[1:,:-1],id[1:,1:],id[:-1,1:]; m=(a>=0)&(b>=0)&(c>=0)&(d>=0); f=np.concatenate([np.stack([a[m],b[m],c[m]],1),np.stack([a[m],c[m],d[m]],1)]); v=np.stack([X[k],Y[k],H[k]+.0003],1); n=len(v)
    e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1); o=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); _,i,c_=np.unique(e,axis=0,return_index=True,return_counts=True); o=o[i[c_==1]]
    lo=v.copy(); lo[:,2]=.0002; return np.r_[v,lo],np.r_[f,f[:,::-1]+n,np.c_[o[:,1],o[:,0],o[:,0]+n],np.c_[o[:,1],o[:,0]+n,o[:,1]+n]]
# 每次撞击掀起一圈薄薄的水冠，边上起齿，越长越破
冠齿=[[(int(k),R.uniform(0,6.28),A) for k,A in zip([2,3,5,8,13,17,23],[.10,.08,.10,.12,.14,.12,.08])] for _ in 撞]; 冠洞=[[(int(R.integers(3,26)),R.uniform(4,16),R.uniform(0,6.28)) for _ in range(9)] for _ in 撞]
def 冠(t):
    出=[]
    for (t0,(x,y),r,f),齿,洞 in zip(撞,冠齿,冠洞):
        a=t-t0
        if f<.75 or not .006<a<.135: continue
        th,s=np.meshgrid(np.linspace(-.12,2*np.pi+.12,260),np.linspace(0,1,34),indexing='ij'); w=sum(A*np.sin(k*th+p) for k,p,A in 齿); vz=1.12*f**.7; H=(vz*a-4.9*a*a)*(1+.75*w); Rb=r*.52*(1-np.exp(-a/.030)); q=Rb*(1+.35*w)+s**1.5*H*.62; F=np.zeros(th.shape+(6,))
        F[...,0]=x+q*np.cos(th);F[...,1]=y+q*np.sin(th);F[...,2]=.0012+H*s; n=sum(np.sin(k*th+l*s+p) for k,l,p in 洞)/2.1; c=2.6-3.3*np.clip((a-.040)/.075,0,1); F[...,3]=.0010*(1-.25*s); F[...,4]=np.minimum((1-s)*H,(c-n)*.0045); F[...,5]=.0017; 出.append(F)
    return 出
def 破(A,F,t):   # 往下掉的薄片：后沿收圆，破洞随时间张开，最后只剩筋
    if not hasattr(A,'噪'): r=np.random.default_rng(5); K=r.normal(size=(14,3)); K=K/np.linalg.norm(K,axis=1,keepdims=True)*(2*np.pi/r.uniform(.012,.034,14))[:,None]; A.噪=sum(np.sin(A.X@k+p) for k,p in zip(K,r.uniform(0,6.28,14)))/2.6
    sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1)); d=np.linalg.norm(np.diff(F[...,:3],axis=0),axis=-1); d=np.concatenate([np.zeros((1,)+d.shape[1:]),np.cumsum(d,0)]); F[...,4]=np.minimum(F[...,4],d-.012*sm(t/.06)*(1+A.噪)+.06*(1-sm(t/.04))); c=2.8-3.9*sm((t-.02)/.25); F[...,4]=np.minimum(F[...,4],(c-A.噪)*.0048*(1+3*t)); F[...,5]=np.maximum(F[...,5],.0012+.0022*sm(t/.2)); return F
def 溅(t):
    C=[];B=[];D=[];P=[];U=[];点=[]
    for q in 丝:
        a=t-q['t0']
        if a<=.004: continue
        s=np.linspace(0,1,36); ag=a-s*q['du']; k=ag>0
        if k.sum()<5: continue
        s=s[k];ag=ag[k]; v=q['v'][None]*(1-.55*s[:,None])+q['w'][None]*np.sin(5*s+q['ph'])[:,None]; p=q['c']+v*ag[:,None]+.5*G*ag[:,None]**2; L=np.linalg.norm(p[0]-p[-1]); r=q['r']*np.clip((.03/max(L,.004))**.35,.55,1.3)*(.55+.45*s)*(1+.22*np.sin(17*s+q['ph'])+.12*np.sin(41*s+q['ph']*2)); up=p[:,2]>.0015
        if a<q['br']:
            if up.sum()>5: C.append((p[up],np.maximum(r[up],.0004),.0022)); P.append(p[up]);U.append((v+G*ag[:,None])[up])
            if up[0]: h=r[0]*2.1; B.append((p[0],np.array([h*1.2,h,h]),np.eye(3),.0016))
        else:
            for i in range(0,len(p),5):   # 断成一串珠
                rr=float(q['r']*(1.15+.7*np.sin(i*2.3+q['ph'])**2))
                if p[i,2]>rr: D.append((dict(ax=unit(v[i]),amp=.10,sd=i+int(q['ph']*1e4),r=rr),p[i],rr,a*60)); P.append(p[i:i+1]);U.append((v+G*ag[:,None])[i:i+1])
                else: 点.append((*落点(q['c'],v[i]),rr*1.9))
    for q in 珠:
        a=t-q['t0']
        if a<=.003: continue
        p=q['c']+q['v']*a+.5*G*a*a
        if p[2]>q['r']: D.append((dict(ax=unit(q['v']),amp=.09,sd=q['sd'],r=q['r']),p,q['r'],a*50)); P.append(p[None]);U.append((q['v']+G*a)[None])
        else: 点.append((*落点(q['c'],q['v']),q['r']*1.9))
    return C,B,D,点,P,U
def 落点(c,v): h=(v[2]+np.sqrt(v[2]**2+2*9.81*max(c[2],0)))/9.81; return c[0]+v[0]*h,c[1]+v[1]*h
if __name__=='__main__':
    out,vox=sys.argv[1],float(sys.argv[2]); sys.argv[3:]=[x for x in sys.argv[3:] if not os.path.exists(f'{out}/落{round(float(x)*1000):04d}_f.npy')]
    if len(sys.argv)<4: sys.exit()
    m=Motion(design())
    for t in map(float,sys.argv[3:]):
        T=time.time(); S,C,Bl,D=m.at(t); S2=[]
        片=[A for A,(ag,_,_) in zip(m.c.sheets,m.sh) if (ag+t).max()>=.012]; S=[破(A,F,t) for A,F in zip(片,S)]
        for F in S:
            F[...,4]=np.minimum(F[...,4],(F[...,2]-.002)*.8)
            if (F[...,4]>0).sum()>50 and t<.42: S2.append(F)
        C=[(p[p[:,2]>.003],r[p[:,2]>.003],k) for p,r,k in C]; C=[c for c in C if len(c[0])>5]; Bl=[b for b in Bl if b[0][2]>.004]; D=[d for d in D if d[1][2]>d[2]]
        S2+=冠(t); c2,b2,d2,点,P,U=溅(t); V=[];Fc=[];n=0
        for d in m.c.drops+m.c.balls:
            a=d['age']+t; p=d['Q']+d['U']*a+.5*G*a*a; r=float(np.mean(d['r']))
            if p[2]<r: b=d['U'][2]; h=(b+np.sqrt(b*b+2*9.81*d['Q'][2]))/9.81; 点.append((d['Q'][0]+d['U'][0]*h,d['Q'][1]+d['U'][1]*h,r*1.9))
        def add(v,f):
            global n
            V.append(v);Fc.append(f+n);n+=len(v)
        if S2 or C or c2: add(*build(vox,S2,C+c2,Bl+b2,pool=m.pool(t),log=lambda *a:None))
        for d,c,r,ph in D+d2: add(*drop_mesh(d,c,r,vox,ph))
        nair=n; H=水渍(t,点)
        if (H>.00012).any(): add(*网格(H))
        v=np.concatenate(V);f=np.concatenate(Fc); u=np.zeros_like(v); ua=vel(m,t,v[:nair])
        if P:
            P=np.concatenate(P);U=np.concatenate(U); d,i=cKDTree(P).query(v[:nair],workers=2); near=d<.006; ua[near]=U[i[near]]
        ua=np.clip(ua,-6,6); u[:nair]=ua; save(f'{out}/落{round(t*1000):04d}',v,f,u); print('落地',t,len(f),'个面',round(time.time()-T,1),'秒',flush=True)
