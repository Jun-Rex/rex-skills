"""灯城渲染器的 Python 接口。单位米，z 向上。"""
import ctypes as C, numpy as np, os, math, time
HERE=os.path.dirname(os.path.abspath(__file__))
f4,i4=np.float32,np.int32
MAT=np.dtype([('base',f4,3),('rough',f4),('metal',f4),('spec',f4),('coat',f4),('sss',f4),('emis',f4,3),('sssr',f4),('tex',i4),('p',f4,7)])
WIN=np.dtype([('c',f4,3),('hw',f4),('n',f4,3),('hh',f4),('u',f4,3),('depth',f4),('col',f4,3),('inten',f4),('seed',f4),('mullx',f4),('mully',f4),('mullw',f4),('kind',i4),('card',i4),('cardn',i4),('curtain',i4),('px',f4),('pw',f4),('warm',f4),('pad',f4)])
LIGHT=np.dtype([('c',f4,3),('hw',f4),('n',f4,3),('hh',f4),('u',f4,3),('expo',f4),('col',f4,3),('glow',f4)])
FRAME=np.dtype([('cam0',f4,12),('cam1',f4,12),('tanx',f4),('aper',f4),('focus',f4),('blades',f4),('W',i4),('H',i4),('x0',i4),('y0',i4),('x1',i4),('y1',i4),('spp',i4),('maxb',i4),('seed',i4),('denoise',i4),('glowspp',i4),('flags',i4),
 ('time',f4),('period',f4),('clampv',f4),('pad0',f4),('zen',f4,3),('starI',f4),('hor',f4,3),('horPow',f4),('moonD',f4,3),('moonSize',f4),('moonC',f4,3),('moonI',f4),('domeC',f4,3),('cloudI',f4),
 ('fogD',f4),('fogH',f4),('fogZ',f4),('fogN',f4),('fogC',f4,3),('fogScale',f4),('wind',f4,3),('glowI',f4),('glowH',f4),('glowMax',f4),('fogMoon',f4),('fogFar',f4)])
_lib=None
def lib():
    global _lib
    if _lib is None:
        _lib=C.CDLL(os.path.join(os.environ.get('CITY_TOOLS',os.path.expanduser('~/.city-tools')),'libcity.so'))
        for k,d in enumerate((MAT,WIN,LIGHT,FRAME)): assert _lib.eng_sizes(k)==d.itemsize,(k,_lib.eng_sizes(k),d.itemsize)
    return _lib
def P(a): return None if a is None else a.ctypes.data_as(C.c_void_p)
def A(a,t): return np.ascontiguousarray(a,t)

# 材质 tex：0 纯色 1 灰泥水泥 2 砖 3 湿路面 4 水面 5 木头 6 瓦 7 雪 8 软胶漆面微起伏。p 的含义看 engine.cpp 的 surf()
class Mats:
    def __init__(s): s.l=[]; s.name={}
    def add(s,name,base,rough=.7,metal=0,spec=.5,coat=0,sss=0,sssr=.02,emis=(0,0,0),tex=0,p=()):
        m=np.zeros((),MAT); m['base']=base; m['rough']=rough; m['metal']=metal; m['spec']=spec; m['coat']=coat; m['sss']=sss; m['sssr']=sssr; m['emis']=emis; m['tex']=tex; m['p'][:len(p)]=p
        s.name[name]=len(s.l); s.l.append(m); return s.name[name]
    def __getitem__(s,k): return s.name[k]
    def arr(s): return np.array(s.l,MAT)

class Mesh:
    """攒三角面。所有 add 都收 numpy 批量数组，别一个个三角形地加。"""
    def __init__(s): s.v=[];s.n=[];s.f=[];s.m=[];s.w=[];s.k=0
    def add(s,v,f,mat,n=None,win=-1):
        v=A(v,f4).reshape(-1,3); f=A(f,np.int64).reshape(-1,3); s.v.append(v); s.n.append(np.zeros_like(v) if n is None else A(n,f4).reshape(-1,3)); s.f.append(f+s.k); s.k+=len(v)
        s.m.append(np.broadcast_to(np.asarray(mat,i4),(len(f),)).copy()); s.w.append(np.broadcast_to(np.asarray(win,i4),(len(f),)).copy())
    def boxes(s,c,h,mat,rz=0,bottom=False):
        """c (N,3) 中心，h (N,3) 半边长，rz 绕竖轴转角（弧度，标量或 N），mat 标量或 N"""
        c=A(c,f4).reshape(-1,3); h=np.broadcast_to(A(h,f4),c.shape); N=len(c); rz=np.broadcast_to(np.asarray(rz,f4),(N,)); cs,sn=np.cos(rz)[:,None],np.sin(rz)[:,None]
        g=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],f4); q=g[None]*h[:,None]; x=q[...,0]*cs-q[...,1]*sn; y=q[...,0]*sn+q[...,1]*cs
        v=np.stack([x,y,q[...,2]],-1)+c[:,None]; F=[[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7],[4,5,6],[4,6,7]]+([[0,2,1],[0,3,2]] if bottom else []); F=np.array(F)
        s.add(v.reshape(-1,3),(F[None]+np.arange(N)[:,None,None]*8).reshape(-1,3),np.repeat(np.broadcast_to(np.asarray(mat,i4),(N,)),len(F)))
    def quads(s,q,mat,win=-1):
        """q (N,4,3) 逆时针四点"""
        q=A(q,f4).reshape(-1,4,3); N=len(q); s.add(q.reshape(-1,3),(np.array([[0,1,2],[0,2,3]])[None]+np.arange(N)[:,None,None]*4).reshape(-1,3),np.repeat(np.broadcast_to(np.asarray(mat,i4),(N,)),2),win=np.repeat(np.broadcast_to(np.asarray(win,i4),(N,)),2))
    def panes(s,W,first=0,mat=0):
        """给窗表 W 里每扇窗贴一块玻璃面，win 编号从 first 起"""
        up=np.cross(W['n'],W['u']); a=W['u']*W['hw'][:,None]; b=up*W['hh'][:,None]; c=W['c']; s.quads(np.stack([c-a-b,c+a-b,c+a+b,c-a+b],1),mat,win=np.arange(len(W))+first)
    def arr(s): 
        if not s.v: return np.zeros((0,3),f4),np.zeros((0,3),f4),np.zeros((0,3),np.uint32),np.zeros(0,i4),np.zeros(0,i4)
        return np.concatenate(s.v),np.concatenate(s.n),np.concatenate(s.f).astype(np.uint32),np.concatenate(s.m),np.concatenate(s.w)
def smooth_normals(v,f):
    n=np.zeros_like(v); t=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    for k in range(3): np.add.at(n,f[:,k],t)
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)

def set_static(mesh):
    v,n,f,m,w=mesh.arr(); lib().eng_static(P(v),P(n),len(v),P(f),P(m),P(w),len(f)); return len(f)
def set_dynamic(mesh,v_next=None):
    """会动的东西每帧重设。v_next 是快门合上那一刻的顶点，给了就有运动模糊"""
    v,n,f,m,w=mesh.arr(); v1=v if v_next is None else A(v_next,f4); assert v1.shape==v.shape,(v.shape,v1.shape); lib().eng_dynamic(P(v),P(v1),P(n),len(v),P(f),P(m),P(w),len(f))
def set_mats(m): a=m.arr() if isinstance(m,Mats) else m; lib().eng_mats(P(a),len(a))
def set_windows(w): w=A(w,WIN); lib().eng_windows(P(w),len(w))
def set_lights(l): l=A(l,LIGHT); lib().eng_lights(P(l),len(l))
def set_atlas(img,cols,rows):
    """img (H,W,2) uint8：第 0 层是影子的不透明度，第 1 层是影子自己的亮度（逆光的边）"""
    a=A(img,np.uint8); lib().eng_atlas(P(a),a.shape[1],a.shape[0],a.shape[2],cols,rows)
def look(pos,at,roll=0):
    p,a=np.array(pos,float),np.array(at,float); d=a-p; d/=np.linalg.norm(d); r=np.cross(d,[0,0,1]); r/=np.linalg.norm(r); u=np.cross(r,d); c,s=math.cos(roll),math.sin(roll); return np.concatenate([p,r*c+u*s,u*c-r*s,d]).astype(f4)
def frame(cam0,cam1=None,fov=40,W=1920,H=1080,spp=16,**k):
    """fov 是横向视角（度）。其余字段用 FRAME 里的名字传"""
    F=np.zeros((),FRAME); F['cam0']=cam0; F['cam1']=cam0 if cam1 is None else cam1; F['tanx']=math.tan(math.radians(fov)/2); F['W'],F['H'],F['x1'],F['y1'],F['spp']=W,H,W,H,spp
    d=dict(maxb=2,seed=1,denoise=1,glowspp=4,time=0,period=120,clampv=12,focus=10,zen=(.0015,.003,.008),hor=(.006,.010,.020),horPow=3,moonD=(-.4,.7,.55),moonSize=.0,moonC=(.62,.76,1),moonI=.03,fogH=30,fogScale=60,fogFar=4000,fogC=(.004,.006,.011),glowI=.02,glowH=.6,glowMax=30,fogMoon=2)
    d.update(k); 
    for a,b in d.items(): F[a]=b
    m=np.array(F['moonD']); F['moonD']=m/np.linalg.norm(m); return F
def render(F,on,ex=None):
    w,h=int(F['x1']-F['x0']),int(F['y1']-F['y0']); o={k:np.zeros((h,w,3),f4) for k in ('rgb','glow','alb','nrm')}; o['z']=np.zeros((h,w),f4); o['win']=np.zeros((h,w),i4); F=np.array(F,FRAME); on=A(on,f4) if len(on) else np.zeros(1,f4); ex=None if ex is None else A(ex,f4); t=time.time()
    o['lights']=lib().eng_render(P(F),P(on),P(ex),P(o['rgb']),P(o['glow']),P(o['alb']),P(o['nrm']),P(o['z']),P(o['win'])); o['sec']=time.time()-t; return o
