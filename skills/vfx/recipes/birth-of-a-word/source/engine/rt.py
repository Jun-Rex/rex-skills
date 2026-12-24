"""渲染器的 Python 接口。所有画面都从这里出：摆物体 → 打光 → 渲 → 降噪。"""
import ctypes as C, numpy as np, os, sys
OBJF=72
_p=os.path.join(os.environ['BW_LIB'],'librt.'+('dylib' if sys.platform=='darwin' else 'so'))
L=C.CDLL(_p); f32=np.float32
def _f(a): return a.ctypes.data_as(C.POINTER(C.c_float))
def _i(a): return a.ctypes.data_as(C.POINTER(C.c_int))
def _b(a): return a.ctypes.data_as(C.POINTER(C.c_uint8))
def F(a): return np.ascontiguousarray(a,dtype=f32)
L.rt_render.argtypes=[C.c_int]*6+[C.POINTER(C.c_float)]*4
L.rt_camera.argtypes=[C.POINTER(C.c_float)]*2+[C.c_float]*6
_keep={}
def init(threads=0): L.rt_init(threads)
def mesh(P,N,R,T,part=None):
    P,N,R=F(P),F(N),F(R);T=np.ascontiguousarray(T,np.int32);part=np.zeros(len(T),np.uint8) if part is None else np.ascontiguousarray(part,np.uint8)
    return L.rt_mesh(len(P),_f(P),_f(N),_f(R),len(T),_i(T),_b(part))
def mesh_update(i,P,N): P,N=F(P),F(N);L.rt_mesh_update(i,_f(P),_f(N))
def proto(P,N,R,T,part,W):
    P,N,R,W=F(P),F(N),F(R),F(W);T=np.ascontiguousarray(T,np.int32);part=np.ascontiguousarray(part,np.uint8)
    return L.rt_proto(len(P),_f(P),_f(N),_f(R),len(T),_i(T),_b(part),W.shape[1],_f(W))
def skins_new(proto_id,n): return L.rt_skins_new(proto_id,n)
def skins(first,B,quality=0): B=F(B);L.rt_skins(first,len(B),_f(B),quality)
def mesh_get(i):
    n=L.rt_mesh_nv(i);P=np.empty((n,3),f32);N=np.empty((n,3),f32);L.rt_mesh_get(i,_f(P),_f(N));return P,N
def glyph_lo(a): a=np.ascontiguousarray(a,np.uint8);_keep['lo']=a;L.rt_glyph_lo(a.shape[0],a.shape[2],a.shape[1],_b(a))
def glyph_hi(a,m): a=np.ascontiguousarray(a,np.uint8);m=np.ascontiguousarray(m,np.int32);_keep['hi']=(a,m);L.rt_glyph_hi(a.shape[0],a.shape[2],a.shape[1],_b(a),_i(m))
def tex(a,i=-1): a=F(a);return L.rt_tex(i,a.shape[1],a.shape[0],_f(a))
def objects(o): o=F(o);_keep['obj']=o;L.rt_objects(len(o),_f(o))
def light(p,u,v,c,dir=(0,0,-1),cone=None,vol=0,disk=0,reach=10.):
    cO,cI=(-2,-1.9) if cone is None else (np.cos(np.radians(cone[1])),np.cos(np.radians(cone[0])))
    d=np.array(dir,float);d/=np.linalg.norm(d);return [*p,*u,*v,*c,*d,cO,cI,vol,disk,reach]
def lights(ls): a=F(ls) if len(ls) else np.zeros((0,20),f32);_keep['l']=a;L.rt_lights(len(a),_f(a))
def env(top,hor,bot,amb=1.,fogc=(0,0,0),fogd=0.,vol=0.,clampv=8.): a=F([*top,*hor,*bot,amb,*fogc,fogd,vol,clampv]);L.rt_env(_f(a))
def look(eye,at,roll=0.,up=(0,0,1)):
    e,a=np.array(eye,float),np.array(at,float);z=e-a;z/=np.linalg.norm(z);x=np.cross(up,z);x/=np.linalg.norm(x);y=np.cross(z,x)
    c,s=np.cos(roll),np.sin(roll);x,y=x*c+y*s,y*c-x*s
    return F(np.concatenate([np.stack([x,y,z],1),e[:,None]],1))
def camera(c0,w,h,mm=35.,fstop=0.,focus=10.,c1=None,shift=(0,0),unit=.02):
    """mm 按 36 毫米宽底片算；fstop=0 不虚化；unit 是一毫米等于多少场景单位（调虚化强弱）。"""
    f=mm/36*w;c1=c0 if c1 is None else c1;lens=0 if fstop<=0 else mm*unit/fstop/2
    L.rt_camera(_f(F(c0)),_f(F(c1)),f,f,w/2+shift[0]*w,h/2+shift[1]*w,lens,focus)
def render(w,h,spp=8,seed=0,gi=1,refl=1,denoise=True,quality=5):
    c,a,n=[np.empty((h,w,3),f32) for _ in range(3)];d=np.empty((h,w),f32)
    L.rt_render(w,h,spp,seed,gi,refl,_f(c),_f(a),_f(n),_f(d))
    if not denoise: return c,a,n,d
    o=np.empty_like(c);L.rt_denoise(w,h,_f(c),_f(a),_f(n),_f(o),quality);return o,a,n,d
