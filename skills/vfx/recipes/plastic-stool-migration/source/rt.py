"""C++ 光追的 Python 封装。接口见 api.md。"""
import ctypes as C, numpy as np, os, sys, glob, subprocess, math
HERE=os.path.dirname(os.path.abspath(__file__)); SO=os.path.join(os.environ.get('S', os.path.expanduser('~/.stool-tools')),'rt.so'); CPP=os.path.join(HERE,'engine','rt.cpp')
def _lib():
    import importlib.util as iu
    sp=iu.find_spec('bpy'); L=os.path.join(os.path.dirname(sp.origin),'lib')
    for p in sorted(glob.glob(L+'/libtbb.so*')): C.CDLL(p,C.RTLD_GLOBAL); break
    os.makedirs(os.path.dirname(SO),exist_ok=True)
    if not os.path.exists(SO) or os.path.getmtime(SO)<os.path.getmtime(CPP):
        subprocess.check_call(['g++','-O3','-march=native','-ffast-math','-fno-finite-math-only','-fopenmp','-shared','-fPIC','-o',SO+f'.{os.getpid()}',CPP,'-lembree4']); os.replace(SO+f'.{os.getpid()}',SO)
    return C.CDLL(SO), C.CDLL(L+'/libOpenImageDenoise.so.2')
f32=np.float32
def _p(a): return a.ctypes.data_as(C.c_void_p) if a is not None else None
def I(n=1): m=np.zeros((n,3,4),f32); m[:,0,0]=m[:,1,1]=m[:,2,2]=1; return m
def _z(*a): 
    a=np.broadcast_arrays(*[np.atleast_1d(np.asarray(x,f32)) for x in a]); return a,len(a[0])
def T(x,y=None,z=None):
    if y is None: x=np.atleast_2d(np.asarray(x,f32)); x,y,z=x[:,0],x[:,1],x[:,2]
    (x,y,z),n=_z(x,y,z); m=I(n); m[:,0,3]=x; m[:,1,3]=y; m[:,2,3]=z; return m
def _r(a,i,j):
    (a,),n=_z(a); m=I(n); c,s=np.cos(a),np.sin(a); m[:,i,i]=c; m[:,j,j]=c; m[:,i,j]=-s; m[:,j,i]=s; return m
def Rx(a): return _r(a,1,2)
def Ry(a): return _r(a,2,0)
def Rz(a): return _r(a,0,1)
def S(s,sy=None,sz=None):
    (x,y,z),n=_z(s,s if sy is None else sy,s if sz is None else sz); m=np.zeros((n,3,4),f32); m[:,0,0]=x; m[:,1,1]=y; m[:,2,2]=z; return m
def mul(A,B,*r):
    A=np.asarray(A,f32); B=np.asarray(B,f32); A=A if A.ndim==3 else A[None]; B=B if B.ndim==3 else B[None]
    o=np.empty((max(len(A),len(B)),3,4),f32); o[:,:,:3]=np.matmul(A[:,:,:3],B[:,:,:3]); o[:,:,3]=(np.matmul(A[:,:,:3],B[:,:,3:])[:,:,0])+A[:,:,3]
    return mul(o,*r) if r else o
def quat(q,p=None,s=1):
    q=np.atleast_2d(np.asarray(q,f32)); w,x,y,z=q.T; m=np.zeros((len(q),3,4),f32)
    m[:,0,0]=1-2*(y*y+z*z); m[:,0,1]=2*(x*y-w*z); m[:,0,2]=2*(x*z+w*y); m[:,1,0]=2*(x*y+w*z); m[:,1,1]=1-2*(x*x+z*z); m[:,1,2]=2*(y*z-w*x); m[:,2,0]=2*(x*z-w*y); m[:,2,1]=2*(y*z+w*x); m[:,2,2]=1-2*(x*x+y*y)
    m[:,:,:3]*=np.reshape(np.asarray(s,f32),(-1,1,1)); 
    if p is not None: m[:,:,3]=p
    return m
def shake(f,amp_deg=.05,seed=0):
    t=f/24.; r=np.random.default_rng(seed); o=[0,0]
    for k in range(2):
        for w,a in ((.35,1.),(.9,.55),(2.1,.25),(4.7,.09)): o[k]+=a*math.sin(2*math.pi*(w*r.uniform(.8,1.25)*t+r.uniform()))
    return math.radians(amp_deg)*o[0],math.radians(amp_deg)*o[1]
def normals(V,Fc,deg=38):
    a,b,c=V[Fc[:,0]],V[Fc[:,1]],V[Fc[:,2]]; fn=np.cross(b-a,c-a).astype(np.float64); m=len(Fc)
    ln=np.linalg.norm(fn,axis=1,keepdims=True); un=fn/np.maximum(ln,1e-20)
    key=np.round(V.astype(np.float64)*2e4).astype(np.int64); _,wi=np.unique(key,axis=0,return_inverse=True); cv=wi.ravel()[Fc].ravel(); nv=cv.max()+1
    from scipy.sparse import csr_matrix
    A=csr_matrix((np.ones(3*m),(np.arange(3*m),cv)),shape=(3*m,nv)); 
    if m>150000 or np.bincount(cv).max()>200:
        s=np.zeros((nv,3)); np.add.at(s,cv,np.repeat(fn,3,0)); o=s[cv]
    else:
        G=(A@A.T).tocoo(); i,j=G.row,G.col; k=(un[i//3]*un[j//3]).sum(1)>math.cos(math.radians(deg)); o=np.zeros((3*m,3)); np.add.at(o,i[k],fn[j[k]//3])
    o/=np.maximum(np.linalg.norm(o,axis=1,keepdims=True),1e-20); bad=(o**2).sum(1)<.5; o[bad]=np.repeat(un,3,0)[bad]
    return o.astype(f32).reshape(m,9)
IDX=dict(CX0=0,CX1=3,LK0=6,LK1=9,FOV=12,FOCUS=13,LENSR=14,ROLL=15,SUN=16,SUNC=19,SUNSZ=22,ZEN=23,HOR=26,GLO=29,GPOW=32,CLOUD=33,AMB=34,FOGD=35,FOGH=36,FOGC=37,FOGG=40,DEXT=41,DH=45,DCOL=46,DNOI=49,DWX=50,DWY=51,DSIG=52,CZ0=53,CZ1=54,CCOV=55,CSIG=56,WAMP=57,WSCL=58,WFX=59,WFY=60,FEXT=61,FARD=65,TIME=66,ROLL1=67,WCOL=68)
class Frame:
    def __init__(s,t=0.):
        s.P=np.zeros(80,f32); s.b=[]; s.d=[]; s.dg=None; s.fg=None; s.set(TIME=t,FARD=3000,AMB=1,FOGH=100,FOGD=0,DH=1,DNOI=1,WCOL=(.22,.15,.075),WAMP=.02,WSCL=1.2)
        s.cam((0,0,1),(10,0,1),40); s.sun((.5,.2,.4),(2,1.8,1.5)); s.sky((.2,.35,.7),(.8,.75,.65),(.5,.35,.2))
    def set(s,**k):
        for a,v in k.items(): v=np.atleast_1d(np.asarray(v,f32)).ravel(); s.P[IDX[a]:IDX[a]+len(v)]=v
    def cam(s,pos0,look0,fov_deg,pos1=None,look1=None,focus=None,fstop=8,lens_mm=None,roll=0,roll1=None):
        pos1=pos0 if pos1 is None else pos1; look1=look0 if look1 is None else look1
        if focus is None: focus=float(np.linalg.norm(np.subtract(look0,pos0)))
        if lens_mm is None: lens_mm=18/math.tan(math.radians(fov_deg)/2)
        s.set(CX0=pos0,CX1=pos1,LK0=look0,LK1=look1,FOV=math.radians(fov_deg),FOCUS=focus,LENSR=lens_mm/1000/fstop/2,ROLL=roll,ROLL1=roll if roll1 is None else roll1); s.pos=np.asarray(pos0,f32); s.look=np.asarray(look0,f32); s.fov=fov_deg
    def sun(s,dir,color=(2,1.8,1.5),size_deg=.6): d=np.asarray(dir,float); s.set(SUN=d/np.linalg.norm(d),SUNC=color,SUNSZ=math.radians(size_deg))
    def sky(s,zenith,horizon,glow=(0,0,0),glow_pow=8,cloud=0,amb=1.): s.set(ZEN=zenith,HOR=horizon,GLO=glow,GPOW=glow_pow,CLOUD=cloud,AMB=amb)
    def fog(s,density,height=100,color=None,glow=.6): s.set(FOGD=density,FOGH=height,FOGC=(-1,-1,-1) if color is None else color,FOGG=glow)
    def dust(s,grid,ext,h=2,color=(.6,.45,.3),noise=3,wind=(0,0),sigma=.1): s.dg=np.ascontiguousarray(grid,f32); s.set(DEXT=ext,DH=h,DCOL=color,DNOI=noise,DWX=wind[0],DWY=wind[1],DSIG=sigma)
    def clouds(s,z0,z1,cover=.5,sigma=.03): s.set(CZ0=z0,CZ1=z1,CCOV=cover,CSIG=sigma)
    def water(s,foam=None,ext=(0,0,1,1),amp=.02,scale=1.2,flow=(0,0),color=(.22,.15,.075)): s.fg=None if foam is None else np.ascontiguousarray(foam,f32); s.set(FEXT=ext,WAMP=amp,WSCL=scale,WFX=flow[0],WFY=flow[1],WCOL=color)
    def far(s,m): s.set(FARD=m)
    def add(s,pid,M0,M1=None,color=(1,1,1),wear=.3,dirt=.2,seed=0):
        M0=np.asarray(M0,f32); M0=M0[None] if M0.ndim==2 else M0; n=len(M0)
        if n==0: return
        M0=np.ascontiguousarray(M0); M1=M0 if M1 is None else np.ascontiguousarray(np.asarray(M1,f32).reshape(-1,3,4)); assert len(M1)==n
        if M1 is not M0 and float(np.abs(M1[:,:,3]-M0[:,:,3]).max())<.002 and float(np.abs(M1[:,:,:3]-M0[:,:,:3]).max())<.012: M1=M0   # 快门内几乎不动就不算运动模糊，快很多
        ok=np.isfinite(M0).all((1,2))&np.isfinite(M1).all((1,2))
        g=lambda v,k:np.ascontiguousarray(np.broadcast_to(np.asarray(v,f32),(n,k) if k>1 else (n,)))
        c,w,d,sd=g(color,3),g(wear,1),g(dirt,1),g(seed,1)
        if not ok.all():
            print('警告：去掉坏矩阵',(~ok).sum(),file=sys.stderr); M0=M0[ok]; M1=M1[ok]; c,w,d,sd=[np.ascontiguousarray(v[ok]) for v in (c,w,d,sd)]
            if not ok.any(): return
        s.b.append((int(pid),M0,M1,c,w,d,sd))
    def mesh(s,V0,V1,F,mat,color=(1,1,1),attr=None,wear=.3,dirt=.2,N=None,seed=0):
        V0=np.ascontiguousarray(V0,f32); V1=None if V1 is None else np.ascontiguousarray(V1,f32); F=np.ascontiguousarray(F,np.uint32)
        s.d.append((V0,V1,F,normals(V0,F) if N is None else np.ascontiguousarray(N,f32),np.ascontiguousarray(np.broadcast_to(np.asarray(mat,np.int32),(len(F),))),np.ascontiguousarray(np.tile(f32([[0,1]]),(len(V0),1)) if attr is None else attr,f32),I(1),np.asarray(color,f32).reshape(1,3).copy(),f32([wear]),f32([dirt]),f32([seed])))
class Renderer:
    def __init__(s):
        s.L,s.O=_lib(); s.L.rt_new.restype=C.c_void_p; s.c=C.c_void_p(s.L.rt_new()); s.names={}; O=s.O
        O.oidnNewDevice.restype=C.c_void_p; O.oidnNewFilter.restype=C.c_void_p; s.dev=C.c_void_p(O.oidnNewDevice(1)); 
        O.oidnSetDeviceInt(s.dev,b'numThreads',int(os.environ.get('NTHREADS','4'))); O.oidnSetDeviceBool(s.dev,b'setAffinity',C.c_bool(False)); O.oidnCommitDevice(s.dev)
    def mesh(s,name,V,F,mat,N=None,attr=None):
        if name in s.names: return s.names[name]
        V=np.ascontiguousarray(V,f32); F=np.ascontiguousarray(F,np.uint32); mat=np.ascontiguousarray(np.broadcast_to(np.asarray(mat,np.int32),(len(F),)))
        if N is None: n=normals(V,F)
        else: N=np.asarray(N,f32); n=np.ascontiguousarray(N[F].reshape(-1,9) if N.shape==V.shape else N.reshape(-1,9))
        at=np.ascontiguousarray(np.tile(f32([[0,1]]),(len(V),1)) if attr is None else np.asarray(attr,f32)[:,:2],f32)
        p=s.L.rt_mesh(s.c,len(V),_p(V),len(F),_p(F),_p(n),_p(mat),_p(at)); s.names[name]=p; return p
    def render(s,fr,w=1920,h=1080,spp=12,frame=0,denoise=True):
        s.L.rt_begin(s.c); cnt=[]
        for b in fr.b: s.L.rt_add(s.c,b[0],*[_p(x) for x in b[1:]],len(b[1])); cnt.append(len(b[1]))
        for d in fr.d: s.L.rt_dyn(s.c,len(d[0]),_p(d[0]),_p(d[1]),len(d[2]),_p(d[2]),_p(d[3]),_p(d[4]),_p(d[5]),*[_p(x) for x in d[6:]]); cnt.append(1)
        cnt=np.array(cnt,np.int32); rgb=np.zeros((h,w,3),f32); a=np.zeros_like(rgb); n=np.zeros_like(rgb); z=np.zeros((h,w),f32); dg,fg=fr.dg,fr.fg
        e=s.L.rt_render(s.c,_p(cnt),w,h,int(spp),_p(fr.P),_p(dg),*( (dg.shape[1],dg.shape[0]) if dg is not None else (0,0)),_p(fg),*((fg.shape[1],fg.shape[0]) if fg is not None else (0,0)),int(frame),_p(rgb),_p(a),_p(n),_p(z))
        if e: raise RuntimeError(f'embree 错误 {e}')
        if denoise:
            O=s.O; q=C.c_size_t; f3=lambda f,nm,im: O.oidnSetSharedFilterImage(f,nm,_p(im),3,q(w),q(h),q(0),q(0),q(0))
            def run(ims,opts,quality):
                f=C.c_void_p(O.oidnNewFilter(s.dev,b'RT'))
                for nm,im in ims: f3(f,nm,im)
                for k in opts: O.oidnSetFilterBool(f,k,C.c_bool(True))
                O.oidnSetFilterInt(f,b'quality',quality); O.oidnCommitFilter(f); O.oidnExecuteFilter(f); m=C.c_char_p(); er=O.oidnGetDeviceError(s.dev,C.byref(m)); O.oidnReleaseFilter(f)
                if er: raise RuntimeError(f'降噪 {er} {m.value}')
            a2=np.zeros_like(a); out=np.zeros_like(rgb)
            run(((b'albedo',a),(b'output',a2)),(),4)                      # 先把辅助图洗干净，虚焦边缘才不留麻点
            run(((b'color',rgb),(b'albedo',a2),(b'output',out)),(b'hdr',b'cleanAux'),5)
            rgb=out
        return np.nan_to_num(rgb),z
