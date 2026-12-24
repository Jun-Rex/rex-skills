"""造型工具：距离场捏形 → 三角面；圆角盒、旋转体、管子、布片。全是批量 numpy，不依赖渲染器。"""
import numpy as np, math, numba as nb
from skimage.measure import marching_cubes
f4=np.float32
def nrm(a,ax=-1): a=np.asarray(a,float); return a/np.maximum(np.linalg.norm(a,axis=ax,keepdims=True),1e-12)
def rotm(ax,ang):
    ax=nrm(ax); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+math.sin(ang)*K+(1-math.cos(ang))*K@K
def eul(rx=0,ry=0,rz=0): return rotm((0,0,1),math.radians(rz))@rotm((0,1,0),math.radians(ry))@rotm((1,0,0),math.radians(rx))

# ── 距离场 ──
class Vol:
    """一块体素。put 把一个形状融进来（k 是融合半径，米），cut 挖掉，crease 压一道缝。形状只在自己的包围盒里算。"""
    def __init__(s,lo,hi,h):
        s.lo=np.array(lo,f4); s.h=h; s.n=np.ceil((np.array(hi)-s.lo)/h).astype(int)+1; s.d=np.full(s.n,.2,f4)
        s.ax=[(s.lo[k]+h*np.arange(s.n[k])).astype(f4) for k in range(3)]
    def blk(s,lo,hi,pad):
        a=np.clip(np.floor((np.array(lo)-pad-s.lo)/s.h).astype(int),0,s.n); b=np.clip(np.ceil((np.array(hi)+pad-s.lo)/s.h).astype(int)+1,0,s.n); sl=tuple(slice(i,j) for i,j in zip(a,b))
        return sl,(s.ax[0][sl[0]][:,None,None],s.ax[1][sl[1]][None,:,None],s.ax[2][sl[2]][None,None,:])
    def put(s,sh,k=.01,op='u',pad=.03):
        f,lo,hi=sh; sl,X=s.blk(lo,hi,k+pad); a=s.d[sl]
        if a.size==0: return s
        b=np.broadcast_to(f(*X),a.shape).astype(f4)
        if op=='u': h=np.maximum(k-np.abs(a-b),0)/max(k,1e-9); s.d[sl]=np.minimum(a,b)-h*h*k*.25
        elif op=='s': b=-b; h=np.maximum(k-np.abs(a-b),0)/max(k,1e-9); s.d[sl]=np.maximum(a,b)+h*h*k*.25
        elif op=='i': h=np.maximum(k-np.abs(a-b),0)/max(k,1e-9); s.d[sl]=np.maximum(a,b)+h*h*k*.25
        return s
    def cut(s,sh,k=.01): return s.put(sh,k,'s')
    def disp(s,g,lo,hi):
        sl,X=s.blk(lo,hi,0); s.d[sl]=s.d[sl]+np.broadcast_to(g(*X),s.d[sl].shape).astype(f4); return s
    def mesh(s,smooth=4):
        d=np.pad(s.d,1,constant_values=.2); v,f,n,_=marching_cubes(d,0,spacing=(s.h,)*3,gradient_direction='ascent'); v=v+s.lo-s.h; f=f.astype(np.int64)
        v=taubin(v,f,smooth) if smooth else v
        from scipy.ndimage import map_coordinates as mc, gaussian_filter as gf; gx=np.gradient(gf(s.d,1.0),s.h)
        q=((v-s.lo)/s.h).T; n=np.stack([mc(g,q,order=1,mode='nearest') for g in gx],1); return v.astype(f4),f,nrm(n).astype(f4)
def taubin(v,f,it=4,l=.5,m=-.53):
    import scipy.sparse as sp
    n=len(v); e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); A=sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(n,n)).tocsr(); A=A+A.T; dg=np.asarray(A.sum(1)).ravel(); A=sp.diags(1/np.maximum(dg,1))@A; v=v.astype(float)
    for _ in range(it):
        for k in (l,m): v=v+k*(A@v-v)
    return v
def join(parts):
    V=[];N=[];F=[];k=0
    for v,f,n in parts: V.append(v);N.append(n);F.append(f+k);k+=len(v)
    return np.concatenate(V),np.concatenate(F),np.concatenate(N)
def ell(c,r,R=None):
    c=np.array(c,f4); r=np.array(r,f4)
    if np.ndim(r)==0: r=np.full(3,r,f4)
    e=np.abs(np.eye(3) if R is None else R)@r; Ri=None if R is None else R.T.astype(f4)
    def f(x,y,z):
        x,y,z=x-c[0],y-c[1],z-c[2]
        if Ri is not None: x,y,z=(Ri[i,0]*x+Ri[i,1]*y+Ri[i,2]*z for i in range(3))
        a,b,d=x/r[0],y/r[1],z/r[2]; k0=np.sqrt(a*a+b*b+d*d); a,b,d=a/r[0],b/r[1],d/r[2]; k1=np.sqrt(a*a+b*b+d*d); return k0*(k0-1)/np.maximum(k1,1e-6)
    return f,c-e,c+e
def rc(a,b,r1,r2=None,sq=(1,1,1)):
    """两头粗细不同的胶囊"""
    a,b=np.array(a,f4),np.array(b,f4); r2=r1 if r2 is None else r2; ab=b-a; L2=float(ab@ab)+1e-12
    def f(x,y,z):
        px,py,pz=x-a[0],y-a[1],z-a[2]; t=np.clip((px*ab[0]+py*ab[1]+pz*ab[2])/L2,0,1); return np.sqrt((px-ab[0]*t)**2+(py-ab[1]*t)**2+(pz-ab[2]*t)**2)-(r1+(r2-r1)*t*t*(3-2*t))
    m=max(r1,r2); return f,np.minimum(a,b)-m,np.maximum(a,b)+m
def box(c,h,r,R=None):
    c,h=np.array(c,f4),np.array(h,f4); e=np.abs(np.eye(3) if R is None else R)@h; Ri=None if R is None else R.T.astype(f4)
    def f(x,y,z):
        x,y,z=x-c[0],y-c[1],z-c[2]
        if Ri is not None: x,y,z=(Ri[i,0]*x+Ri[i,1]*y+Ri[i,2]*z for i in range(3))
        a,b,d=np.abs(x)-h[0]+r,np.abs(y)-h[1]+r,np.abs(z)-h[2]+r; return np.sqrt(np.maximum(a,0)**2+np.maximum(b,0)**2+np.maximum(d,0)**2)+np.minimum(np.maximum(a,np.maximum(b,d)),0)-r
    return f,c-e,c+e
def tor(c,R0,r,R=None,sx=1,sy=1):
    c=np.array(c,f4); e=np.array([R0*sx+r,R0*sy+r,r]); e=np.abs(np.eye(3) if R is None else R)@e; Ri=None if R is None else R.T.astype(f4)
    def f(x,y,z):
        x,y,z=x-c[0],y-c[1],z-c[2]
        if Ri is not None: x,y,z=(Ri[i,0]*x+Ri[i,1]*y+Ri[i,2]*z for i in range(3))
        q=np.sqrt((x/sx)**2+(y/sy)**2)-R0; return np.sqrt((q*min(sx,sy))**2+z*z)-r
    return f,c-e,c+e
def spline(P,n):
    """过点的光滑曲线（Catmull-Rom，向心）"""
    from scipy.interpolate import CubicSpline
    P=np.asarray(P,float); d=np.sqrt(np.linalg.norm(np.diff(P,axis=0),axis=1)); t=np.r_[0,np.cumsum(d)]; return CubicSpline(t,P)(np.linspace(0,t[-1],n))
@nb.njit(parallel=True,fastmath=True,cache=True)
def _lock(X,Y,Z,C,T,Wd,Nd,rw,rh,gr,ng,out):
    K=len(C)
    for i in nb.prange(len(X)):
        for j in range(len(Y)):
            for k in range(len(Z)):
                px,py,pz=X[i],Y[j],Z[k]; best=1e9
                for s in range(K-1):
                    ax,ay,az=C[s]; bx,by,bz=C[s+1,0]-ax,C[s+1,1]-ay,C[s+1,2]-az; qx,qy,qz=px-ax,py-ay,pz-az; L=bx*bx+by*by+bz*bz; t=(qx*bx+qy*by+qz*bz)/L; t=0. if t<0 else (1. if t>1 else t)
                    qx-=bx*t; qy-=by*t; qz-=bz*t; u=1-t
                    a=qx*(Wd[s,0]*u+Wd[s+1,0]*t)+qy*(Wd[s,1]*u+Wd[s+1,1]*t)+qz*(Wd[s,2]*u+Wd[s+1,2]*t); b=qx*(Nd[s,0]*u+Nd[s+1,0]*t)+qy*(Nd[s,1]*u+Nd[s+1,1]*t)+qz*(Nd[s,2]*u+Nd[s+1,2]*t); e=qx*(T[s,0]*u+T[s+1,0]*t)+qy*(T[s,1]*u+T[s+1,1]*t)+qz*(T[s,2]*u+T[s+1,2]*t)
                    w=rw[s]*u+rw[s+1]*t; h=rh[s]*u+rh[s+1]*t; A,B,E=a/w,b/h,e/h; k0=math.sqrt(A*A+B*B+E*E); A2,B2,E2=A/w,B/h,E/h; k1=math.sqrt(A2*A2+B2*B2+E2*E2); d=k0*(k0-1)/max(k1,1e-6) if k0>1e-4 else -h
                    if gr>0:
                        d+=gr*(.5-.5*math.cos(A*math.pi*ng))*(1-abs(A) if abs(A)<1 else 0)*min(1.,w/.03)
                    if d<best: best=d
                out[i,j,k]=best
def lock(P,rw,rh,up,gr=0,ng=2,n=18):
    """一绺：沿曲线 P 扫一个扁椭圆，rw 半宽、rh 半厚随长度变（给几个控制值），up 是每个控制点的外法线"""
    C=spline(P,n); t=np.linspace(0,1,n); I=lambda a: np.interp(t,np.linspace(0,1,len(a)),a) if np.ndim(a) else np.full(n,a)
    from scipy.interpolate import PchipInterpolator as PI
    J=lambda a: PI(np.linspace(0,1,len(a)),a)(t) if np.ndim(a) else np.full(n,float(a))
    w,h=J(rw),J(rh); T=nrm(np.gradient(C,axis=0)); up=np.asarray(up,float); U=np.stack([I(up[:,k]) for k in range(3)],1); W=nrm(np.cross(T,U)); N=np.cross(W,T); m=np.max(np.maximum(w,h)); a=[x.astype(np.float64) for x in (C,T,W,N,w,h)]
    def f(x,y,z): o=np.empty((x.shape[0],y.shape[1],z.shape[2]),np.float64); _lock(x.ravel().astype(float),y.ravel().astype(float),z.ravel().astype(float),*a,gr,ng,o); return o
    return f,C.min(0)-m,C.max(0)+m
def sweep(P,r,n=40): 
    P=np.asarray(P,float); return lock(P,r,r,np.tile([[.31,.17,.93]],(len(P),1)),n=n)

# ── 直接出面 ──
def rbox(c,h,r,R=None,n=3):
    """圆角盒 (v,f,n)。c (3)，h 半边长，r 圆角"""
    c,h=np.array(c,float),np.array(h,float); r=min(r,h.min()*.999); a=np.tan(np.linspace(-1,0,n+1)*math.pi/4); u=np.r_[a,-a[::-1]]; sg=np.r_[-np.ones(n+1),np.ones(n+1)]; m=len(u); U,V=np.meshgrid(u,u,indexing='ij'); SU,SV=np.meshgrid(sg,sg,indexing='ij'); Vs=[];Ns=[];Fs=[];k=0
    i,j=np.meshgrid(np.arange(m-1),np.arange(m-1),indexing='ij'); q=(i*m+j).ravel(); F=np.concatenate([np.stack([q,q+m,q+m+1],1),np.stack([q,q+m+1,q+1],1)])
    for ax in range(3):
        for s in (-1,1):
            d=np.zeros((m,m,3)); cn=np.zeros((m,m,3)); b,e=(ax+1)%3,(ax+2)%3; d[...,ax]=s; d[...,b]=U; d[...,e]=V; cn[...,ax]=s; cn[...,b]=SU; cn[...,e]=SV; d=nrm(d); p=cn*(h-r)+d*r; Vs.append(p.reshape(-1,3)); Ns.append(d.reshape(-1,3)); Fs.append((F if s>0 else F[:,::-1])+k); k+=m*m
    v,nn,f=np.concatenate(Vs),np.concatenate(Ns),np.concatenate(Fs)
    if R is not None: v,nn=v@R.T,nn@R.T
    return (v+c).astype(f4),f,nn.astype(f4)
def grid_faces(a,b,wrap=False):
    i,j=np.meshgrid(np.arange(a-1),np.arange(b if wrap else b-1),indexing='ij'); i,j=i.ravel(),j.ravel(); j1=(j+1)%b; return np.concatenate([np.stack([i*b+j,i*b+b+j,i*b+b+j1],1),np.stack([i*b+j,i*b+b+j1,i*b+j1],1)])
def surf(P,wrap=False):
    """(a,b,3) 的网格面，法线按差分算"""
    a,b=P.shape[:2]; du=np.gradient(P,axis=0); dv=(np.roll(P,-1,1)-np.roll(P,1,1))*.5 if wrap else np.gradient(P,axis=1); n=nrm(np.cross(du,dv)); bad=np.linalg.norm(np.cross(du,dv),axis=-1)<1e-12
    if bad.any(): n[0][bad[0]]=n[1][bad[0]]; n[-1][bad[-1]]=n[-2][bad[-1]]
    return P.reshape(-1,3).astype(f4),grid_faces(a,b,wrap),n.reshape(-1,3).astype(f4)
def lathe(prof,c=(0,0,0),n=48,R=None,ns=40):
    """prof [(半径,高)...] 过点光滑旋转体。同一点写两遍就是折角"""
    p=np.array(prof,float); out=[]; seg=[0]+[i for i in range(1,len(p)) if np.allclose(p[i],p[i-1])]+[len(p)]
    for a,b in zip(seg,seg[1:]):
        q=p[a:b]
        if len(q)<2: continue
        q=spline(q,ns) if len(q)>2 else np.linspace(q[0],q[1],4); t=np.linspace(0,2*math.pi,n,False); P=np.stack([q[:,0:1]*np.cos(t),q[:,0:1]*np.sin(t),np.repeat(q[:,1:2],n,1)],-1); out.append(surf(P,True))
    v,f,nn=join(out)
    if R is not None: v,nn=v@R.T,nn@R.T
    return (v+np.array(c)).astype(f4),f,nn.astype(f4)
def tube(P,r,n=12,ns=60,cap=True):
    C=spline(P,ns) if ns else np.asarray(P,float); m=len(C); t=np.linspace(0,1,m); rr=np.interp(t,np.linspace(0,1,len(r)),r) if np.ndim(r) else np.full(m,float(r)); T=nrm(np.gradient(C,axis=0)); u=np.array([0,0,1.]) if abs(T[0][2])<.9 else np.array([1.,0,0]); U=[]
    for k in range(m): u=nrm(u-T[k]*(u@T[k])); U.append(u)
    U=np.array(U); W=np.cross(T,U)
    if cap:
        a=np.linspace(0,math.pi/2,6)[:-1]; C=np.concatenate([C[:1]-T[:1]*rr[0]*np.cos(a)[:,None],C,C[-1:]+T[-1:]*rr[-1]*np.cos(a[::-1])[:,None]]); rr=np.r_[rr[0]*np.sin(a),rr,rr[-1]*np.sin(a[::-1])]; U=np.concatenate([np.repeat(U[:1],5,0),U,np.repeat(U[-1:],5,0)]); W=np.concatenate([np.repeat(W[:1],5,0),W,np.repeat(W[-1:],5,0)])
        rr=np.maximum(rr,1e-6)
    th=np.linspace(0,2*math.pi,n,False); return surf(C[:,None]+rr[:,None,None]*(np.cos(th)[None,:,None]*U[:,None]+np.sin(th)[None,:,None]*W[:,None]),True)
def xf(m,R=np.eye(3),t=(0,0,0)): v,f,n=m; R=np.asarray(R); return (v@R.T+np.array(t)).astype(f4),f,(n@R.T).astype(f4)
