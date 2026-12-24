"""墨块引擎的 Python 壳：场景、材质、灯、镜头、出图。"""
import ctypes as C, numpy as np, os, time, resource
HERE=os.path.dirname(os.path.abspath(__file__))
家=os.environ['RC_HOME']      # 编好的引擎和算过的网格、布料都放这
L=C.CDLL(os.path.join(家,'libmo.so'))
fp=C.POINTER(C.c_float); ip=C.POINTER(C.c_int); up=C.POINTER(C.c_uint32); bp=C.POINTER(C.c_uint8)
L.mo_new.restype=C.c_void_p; L.mo_render.restype=C.c_double
L.mo_mesh.argtypes=[C.c_void_p,fp,C.c_int,up,C.c_int,ip,C.c_float,C.c_int]
L.mo_inst.argtypes=[C.c_void_p,C.c_int,fp,C.c_int,ip,fp,C.c_int,C.c_int,C.c_int]
L.mo_decal.argtypes=[C.c_void_p,bp,C.c_int,C.c_int]+[C.c_float]*4
L.mo_clear.argtypes=[C.c_void_p]; L.mo_commit.argtypes=[C.c_void_p]
class Cam(C.Structure): _fields_=[('o',C.c_float*3),('r',C.c_float*3),('u',C.c_float*3),('f',C.c_float*3),('sx',C.c_float),('sy',C.c_float)]
class Par(C.Structure): _fields_=[('w',C.c_int),('h',C.c_int),('s0',C.c_int),('s1',C.c_int),('frame',C.c_int),('nvol',C.c_int),('maxb',C.c_int),('pad',C.c_int),
    ('sky',C.c_float*4),('disc',C.c_float*8),('fog',C.c_float*6),('t',C.c_float),('vs',C.c_float),('p',C.c_float*16)]
L.mo_render.argtypes=[C.c_void_p,C.POINTER(Cam),fp,C.c_int,fp,C.c_int,C.POINTER(Par),fp,fp,bp]
F=lambda a:a.ctypes.data_as(fp)
import beats as _B
RED=np.array(_B.红,float)/255
TOON,EMIT,WET,INVERT,FACADE,LENS,SMOKE,REDK=range(8)
def cpu():
    r=resource.getrusage(resource.RUSAGE_SELF); return r.ru_utime+r.ru_stime
def norm(v): v=np.asarray(v,float); return v/np.linalg.norm(v)
class Scene:
    def __init__(s,threads=2):
        s.p=L.mo_new(threads); s.mats=[]; s.mname={}; s.lights=[]; s.par=Par(); s.nm=0
        P=s.par; P.sky[:]=[0,0,0,3]; P.disc[:]=[0]*8; P.fog[:]=[0]*6; P.p[:]=[0]*16; P.p[1]=1e4; P.p[2]=.03; P.maxb=1; P.nvol=0; P.t=0
    # tones 四级灰，ths 三道台阶
    def mat(s,name,kind=TOON,tones=(0,0,0,1),ths=(.1,.3,.5),red=0,back=None,ex=None):
        f=np.zeros(24,np.float32); f[0]=kind; f[1]=red; f[2:6]=np.array(tones,float)**2.2; f[6:9]=ths; f[9]=-1 if back is None else s.mname[back]
        for k,v in (ex or {}).items(): f[k]=v
        if name in s.mname: s.mats[s.mname[name]]=f
        else: s.mname[name]=len(s.mats); s.mats.append(f)
        return s.mname[name]
    def light(s,kind,pos=(0,0,0),dir=(0,0,-1),cone=0,I=1,ndl=0,rim=-1,mask=255,shadow=1,vol=0,rng=0,fall=0,nscale=0,namp=0,ref=1,occ=0):
        f=np.zeros(24,np.float32); f[0]={'dir':0,'point':1,'spot':2}[kind]; f[1:4]=pos; f[4:7]=norm(dir); f[7]=np.cos(np.radians(cone)); f[8]=I
        f[9]=ndl; f[10]=rim; f[11]=mask; f[12]=shadow; f[13]=vol; f[14]=rng; f[15]=fall; f[17]=nscale; f[18]=namp; f[19]=ref; f[20]=occ; s.lights.append(f)
    def mesh(s,v,t,crease=30,tm=None,reuse=-1):
        v=np.ascontiguousarray(v,np.float32); t=np.ascontiguousarray(t,np.uint32)
        c=2. if crease is None else float(np.cos(np.radians(crease)))
        tmp=None if tm is None else np.ascontiguousarray(tm,np.int32)
        return L.mo_mesh(s.p,F(v),len(v),t.ctypes.data_as(up),len(t),None if tmp is None else tmp.ctypes.data_as(ip),c,reuse)
    # xf: (N,3,4) 或 (3,4)；layer 覆盖率图层；lmask 吃哪些灯；vis 1看得见 2投影 4雨
    def inst(s,mesh,xf=None,mat=0,lift=None,layer=7,lmask=1,vis=3):
        xf=np.eye(4)[:3][None] if xf is None else np.asarray(xf,float); xf=xf.reshape(-1,3,4) if xf.ndim<3 else xf[:,:3,:4]
        n=len(xf); a=np.ascontiguousarray(xf.transpose(0,2,1).reshape(n,12),np.float32)
        if isinstance(mat,str): mat=s.mname[mat]
        m=np.ascontiguousarray(np.broadcast_to(mat,(n,)),np.int32).copy(); l=None if lift is None else np.ascontiguousarray(np.broadcast_to(np.asarray(lift,np.float32)**2.2,(n,)),np.float32).copy()
        L.mo_inst(s.p,mesh,F(a),n,m.ctypes.data_as(ip),None if l is None else F(l),layer,lmask,vis)
    def clear(s): L.mo_clear(s.p)
    def decal(s,img,x0,y0,x1,y1):
        img=np.ascontiguousarray(img,np.uint8); L.mo_decal(s.p,img.ctypes.data_as(bp),img.shape[1],img.shape[0],x0,y0,x1,y1)
    def camera(s,pos,look,fov=50,roll=0,shift=(0,0),aspect=16/9):
        o=np.array(pos,float); f=norm(np.array(look,float)-o); r=norm(np.cross(f,[0,0,1.])); u=np.cross(r,f); a=np.radians(roll)
        r,u=r*np.cos(a)+u*np.sin(a),u*np.cos(a)-r*np.sin(a); ty=np.tan(np.radians(fov)/2)  # fov 是竖直视角
        c=Cam(); c.o[:]=o; c.f[:]=f; c.r[:]=r*ty*aspect; c.u[:]=u*ty; c.sx,c.sy=shift; s.cam=c; return s
    def render(s,w=1920,h=1080,s0=4,s1=16,frame=0,verbose=True):
        t0=time.time(); c0=cpu(); L.mo_commit(s.p); c1=cpu()
        P=s.par; P.w,P.h,P.s0,P.s1,P.frame=w,h,s0,s1,frame
        M=np.ascontiguousarray(np.array(s.mats),np.float32); LL=np.ascontiguousarray(np.array(s.lights) if s.lights else np.zeros((1,24)),np.float32)
        out=np.zeros((h,w,4),np.float32); cov=np.zeros((h,w,4),np.float32); cnt=np.zeros((h,w),np.uint8)
        n=L.mo_render(s.p,C.byref(s.cam),F(M),len(s.mats),F(LL),len(s.lights),C.byref(P),F(out),F(cov),cnt.ctypes.data_as(bp))
        k=int(P.p[6])
        if P.nvol>0 and k>1: # 体积光半分辨率算，按深度贴边放大
            import cv2
            v=out[::k,::k,2].copy(); d=np.log(out[::k,::k,3]+1); D=np.log(out[...,3]+1); num=np.zeros((h,w),np.float32); den=num+1e-12
            k3=np.ones((5,5),np.uint8); edge=(cv2.dilate(d,k3)-cv2.erode(d,k3))>.12; b=cv2.bilateralFilter(v,5,.25,1.6); v=np.where(edge,v,b)
            for dy in(0,1):
                for dx in(0,1):
                    yy=np.minimum(np.arange(h)//k+dy,v.shape[0]-1); xx=np.minimum(np.arange(w)//k+dx,v.shape[1]-1); fy=(np.arange(h)%k)/k;fx=(np.arange(w)%k)/k
                    W=(np.outer(fy if dy else 1-fy,fx if dx else 1-fx)+1e-3)*(np.exp(-np.abs(D-d[np.ix_(yy,xx)])*30)+1e-6); num+=W*v[np.ix_(yy,xx)]; den=den+W
            out[...,2]=num/den
        s.stat=dict(commit=c1-c0,render=cpu()-c1,wall=time.time()-t0,spp=n/(w*h))
        if verbose: print('建树 %.1f  渲染 %.1f CPU秒  平均 %.1f 样本/像素  墙上 %.1f'%(s.stat['commit'],s.stat['render'],s.stat['spp'],s.stat['wall']))
        return out,cov
# ---------- 几何 ----------
def xf(pos=(0,0,0),scale=(1,1,1),rot=None):
    m=np.zeros((3,4)); m[:,:3]=(np.eye(3) if rot is None else rot)*np.broadcast_to(np.asarray(scale,float),(3,)); m[:,3]=pos; return m
def rx(a): c,s=np.cos(a),np.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def ry(a): c,s=np.cos(a),np.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def rz(a): c,s=np.cos(a),np.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def box(): # 单位方块，中心在原点
    v=np.array([[x,y,z] for x in(-.5,.5) for y in(-.5,.5) for z in(-.5,.5)])
    q=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    return v,np.array([t for a,b,c,d in q for t in((a,b,c),(a,c,d))])
def cyl(n=24,r0=.5,r1=.5,cap=True): # 单位高圆柱 z 从 0 到 1
    a=np.arange(n)*2*np.pi/n; v=np.concatenate([np.c_[r0*np.cos(a),r0*np.sin(a),0*a],np.c_[r1*np.cos(a),r1*np.sin(a),0*a+1],[[0,0,0],[0,0,1]]]); t=[]
    for i in range(n):
        j=(i+1)%n; t+=[(i,j,n+j),(i,n+j,n+i)]
        if cap: t+=[(2*n,j,i),(2*n+1,n+i,n+j)]
    return v,np.array(t)
def merge(parts):
    V=[];T=[];k=0
    for v,t in parts: V.append(np.asarray(v,float));T.append(np.asarray(t)+k);k+=len(v)
    return np.concatenate(V),np.concatenate(T)
def tf(m,g): v,t=g; m=np.asarray(m); return v@m[:3,:3].T+m[:3,3],(t if np.linalg.det(m[:3,:3])>0 else t[:,::-1])
def extrude(poly,h,holes=()): # 多边形拉伸，带洞；poly (n,2)
    import mapbox_earcut  # noqa
def tube(pts,r,n=8,closed=False): # 沿折线扫管
    pts=np.asarray(pts,float); m=len(pts); r=np.broadcast_to(r,(m,)); d=np.gradient(pts,axis=0) if not closed else np.roll(pts,-1,0)-np.roll(pts,1,0)
    d/=np.linalg.norm(d,axis=1)[:,None]+1e-12; up=np.array([0,0,1.]) if abs(d[0][2])<.9 else np.array([1.,0,0]); x=norm(np.cross(up,d[0])); V=[]
    for i in range(m):
        x=norm(x-d[i]*(x@d[i])); y=np.cross(d[i],x); a=np.arange(n)*2*np.pi/n; V.append(pts[i]+r[i]*(np.outer(np.cos(a),x)+np.outer(np.sin(a),y)))
    V=np.concatenate(V); T=[]
    for i in range(m if closed else m-1):
        for j in range(n):
            a=i*n+j;b=i*n+(j+1)%n;i2=(i+1)%m;c=i2*n+j;e=i2*n+(j+1)%n; T+=[(a,b,e),(a,e,c)]
    if not closed:
        k=len(V); V=np.concatenate([V,[pts[0],pts[-1]]])
        for j in range(n): T+=[(k,(j+1)%n,j),(k+1,(m-1)*n+j,(m-1)*n+(j+1)%n)]
    return V,np.array(T)
# ---------- 出图 ----------
def grade(out,cov=None,bloom=.0,bsig=(6,24,70),grain=.018,vig=.25,seed=0,vol=1.,black=.012,inkline=0,contrast=1.0):
    import cv2
    g=out[...,0].astype(np.float32); r=out[...,1].astype(np.float32); h,w=g.shape; k=w/1920
    v=out[...,2]*vol
    g=g+v*(1-r*.9); 
    if bloom>0:
        b=np.maximum(g-.55,0)
        for s in bsig: g=g+bloom*cv2.GaussianBlur(b,(0,0),s*k)
    if inkline>0 and cov is not None:
        pass
    g=np.clip(g,0,1)**contrast
    yy,xx=np.mgrid[0:h,0:w]; d=((xx/w-.5)**2*1.2+(yy/h-.5)**2*1.1); vg=1-vig*np.clip(d*2.2,0,1)
    g=np.clip(g*vg,0,1); s=lambda x:np.where(x<=.0031308,12.92*x,1.055*np.maximum(x,1e-9)**(1/2.4)-.055)
    rs=np.random.default_rng(seed); n=rs.standard_normal((h,w)).astype(np.float32); n=cv2.GaussianBlur(n,(0,0),.75*max(k,.6)); n/=n.std()
    G=s(g); G=black+(0.965-black)*G; G=G+grain*n*(.2+1.4*np.sqrt(np.clip(G*(1-G),0,1)))
    r=np.clip(r,0,1)[...,None]; vis=np.clip(1-r,0,1)
    img=G[...,None]*vis+(RED*(1+grain*.8*n[...,None]))*r
    img=np.clip(img+ (np.clip(g[...,None],0,1)*0.0),0,1)
    return (img*255+rs.random((h,w,1))).astype(np.uint8)
def save(path,img):
    import cv2; cv2.imwrite(path,img[...,::-1])

def cache(key,fn,ver=0): # 静态网格存盘；改了造型就删 cache 文件夹
    d=os.path.join(家,'cache'); os.makedirs(d,exist_ok=True); f=os.path.join(d,'%s_%s.npz'%(key,ver))
    if not os.path.exists(f): v,t=fn(); q='%s.%d.tmp.npz'%(f,os.getpid()); np.savez(q,v=np.asarray(v,np.float32),t=np.asarray(t,np.uint32)); os.replace(q,f)   # 写到一半断掉不会被当成做完了
    q=np.load(f); return q['v'],q['t']
