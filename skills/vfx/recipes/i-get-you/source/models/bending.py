"""S07 S08 共用：会弯腰的楼（衣服单独甩）、会鞠躬的塔吊、投影、灰团、飘着的光尘、调色。都只由帧号决定。"""
import numpy as np, math, cv2, time
import bk, mini, post, city
from bk import *
from mini import *
import timeline as T
_o=mini.cloth
def _rec(b,p,w,h,m,rng,kind=0,sway=0.):
    n0=b.n; _o(b,p,w,h,m,rng,kind,sway); b.__dict__.setdefault('rec',[]).append((n0,b.n,p[1],p[2],h))
mini.cloth=_rec
def split(mats,name,D,mask):
    """按面拆成一个物体，返回 物体, 用到的原顶点号"""
    V,L,C,M,S=D; lm=np.repeat(mask,C); l=L[lm]; u,inv=np.unique(l,return_inverse=True); c=C[mask]
    me=bpy.data.meshes.new(name); me.vertices.add(len(u)); me.vertices.foreach_set('co',V[u].astype(np.float32).ravel()); me.loops.add(len(l)); me.loops.foreach_set('vertex_index',inv.astype(np.int32).ravel())
    me.polygons.add(len(c)); me.polygons.foreach_set('loop_start',np.r_[0,np.cumsum(c)[:-1]].astype(np.int32))
    for m in mats.values(): me.materials.append(m)
    me.polygons.foreach_set('material_index',M[mask]); me.polygons.foreach_set('use_smooth',S[mask]); me.update(calc_edges=True)
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o,u
def setv(o,v): o.data.vertices.foreach_set('co',np.asarray(v,np.float32).ravel()); o.data.update()
def rest():
    """花纹钉在物体上：每个物体记住原始位置，弯的时候花纹跟着走，不游动。"""
    for o in bpy.data.objects:
        if o.type!='MESH' or 'rest' in o.data.attributes: continue
        n=len(o.data.vertices); v=np.empty(n*3,np.float32); o.data.vertices.foreach_get('co',v); a=o.data.attributes.new('rest','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',v)
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        nt=m.node_tree
        for tc in [n for n in nt.nodes if n.type=='TEX_COORD']:
            a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_name='rest'
            for lk in list(tc.outputs['Object'].links): to=lk.to_socket; nt.links.new(a.outputs['Vector'],to)
class 楼:
    def __init__(s,mats,B,loc,rz,名,角,z0=.30,z1=.70,seed=0,晚=0.):
        s.H=B.H; s.loc=loc; s.rz=rz; s.名=名; s.角=角; s.z0=z0; s.z1=z1; s.晚=晚; D=B.data(); V,L,C=D[0],D[1],D[2]
        st=np.r_[0,np.cumsum(C)[:-1]]; mz=np.maximum.reduceat(V[L,2],st); dyn=mz>z0*B.H*.97
        D2=(place(V,loc,rz),)+D[1:]; split(mats,'st',D2,~dyn); s.o,u=split(mats,'dy',D2,dyn); s.V=V[u].astype(np.float64); s.k=None
        rec=getattr(B,'rec',[]); r=np.random.default_rng(seed)
        if rec:
            q=np.full(len(V),-1,np.int64)
            for i,(a,b,*_) in enumerate(rec): q[a:b]=i
            q=q[u]; s.k=np.where(q>=0)[0]; R=np.array([x[2:] for x in rec])[q[s.k]]; s.py,s.pz,h=R.T; t=np.clip((s.pz/s.H-z0)/(z1-z0),0,1); s.ph=t*t*(3-2*t)
            s.vv=np.clip((s.pz-s.V[s.k,2])/h,0,1.2); s.K=r.uniform(1.5,2.5,len(rec))[q[s.k]]*np.clip(s.pz/s.H*1.5,.35,1); s.dl=r.uniform(0,2.2,len(rec))[q[s.k]]; s.dy=s.V[s.k,1]-s.py; s.dz=s.V[s.k,2]-s.pz
    def 摆(s,f):
        f=f-s.晚; a=T.nod(s.名,f)*s.角; v=s.V.copy()
        if s.k is not None:
            g=np.arange(0,7); fo=np.array([T.follow(s.名,f-x) for x in g]); an=np.array([T.nod(s.名,f-x) for x in g])*math.radians(s.角)
            d=s.dl+s.vv*2.2; th=np.interp(d,g,an)*s.ph-s.K*np.interp(d,g,fo); wob=.05*np.sin(f*.21+s.K*40)      # 平时也有一点晚风
            th=np.where(th<0,-.55*np.tanh(-th/.55),1.9*np.tanh(th/1.9))+wob; c,q=np.cos(th),np.sin(th); v[s.k,1]=s.py+s.dy*c+s.dz*q; v[s.k,2]=s.pz-s.dy*q+s.dz*c
        setv(s.o,place(bend(v,s.H,a,z0=s.z0,z1=s.z1),s.loc,s.rz))
class 塔吊:
    def __init__(s,mats,loc,rz,H=58,J=36,w=2.6,角=46,z0=.42,z1=.92,灯=True):
        C=crane(mats,H=H,J=J,w=w); zt=H+1.6
        if 灯:
            y=-np.linspace(3,J-1,17); C.boxes(np.c_[0*y,y,zt+.28+1.4*np.interp(-y,[w,J],[1,.55])],[(.34,.34,.34)],'bulbs',.1); z=np.arange(6,H,6.); C.boxes(np.c_[0*z-w/2-.2,0*z-w/2-.2,z],[(.3,.3,.3)],'bulbs',.1)
        s.H=H; s.a=(角,z0,z1); s.loc=loc; s.rz=rz; s.hook=np.array(C.hook,float); s.V=None; s.o=C.obj('crane'); n=len(s.o.data.vertices); v=np.empty(n*3,np.float32); s.o.data.vertices.foreach_get('co',v); s.V=v.reshape(-1,3).astype(float)
    def xf(s,V,f,n=None): return place(bend(V,s.H,s.a[0]*(T.nod('塔吊',f) if n is None else n),z0=s.a[1],z1=s.a[2]),s.loc,s.rz)
    def 摆(s,f): setv(s.o,s.xf(s.V,f)); return s.xf(s.hook[None],f)[0]
def 看(cam,loc,ta,lens):
    from mathutils import Vector
    cam.location=loc; cam.rotation_euler=(Vector(ta)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=lens
def 投影(P,loc,ta,lens,w,h):
    P=np.atleast_2d(np.asarray(P,float)); l=np.array(loc,float); fw=np.array(ta,float)-l; fw/=np.linalg.norm(fw); r=np.cross(fw,[0,0,1.]); r/=np.linalg.norm(r); u=np.cross(r,fw); d=P-l; z=d@fw; k=lens/36*w/np.maximum(z,.1); return w/2+(d@r)*k,h/2-(d@u)*k,z,k
_c={}
def 天(h,w,hor,seed,gx,**kw):
    k=(h,w,round(hor,4),seed,gx)
    if k not in _c: _c[k]=city.sky_img(h,w,hor,seed,gx,**kw)
    return _c[k]
def 灰(im,z,P,R,A,col,cam,near=6.,soft=5.):
    """灰团：P 世界坐标，R 半径米，A 浓度。四分之一分辨率画，按深度挡住。"""
    h,w=z.shape; q=4 if h>700 else 2; hh,ww=h//q,w//q; keep=A>.004
    if not keep.any(): return im
    P,R,A=P[keep],R[keep],A[keep]; x,y,d,k=投影(P,*cam,w,h); zz=cv2.resize(np.minimum(z,6000),(ww,hh),interpolation=cv2.INTER_AREA); o=np.zeros((hh,ww),np.float32)
    for i in range(len(P)):
        if d[i]<near: continue
        r=R[i]*k[i]/q; cx,cy=x[i]/q,y[i]/q; a,b,c,e=[int(v) for v in (max(0,cx-r*2.2),min(ww,cx+r*2.2+1),max(0,cy-r*2.2),min(hh,cy+r*2.2+1))]
        if b<=a or e<=c: continue
        Y,X=np.mgrid[c:e,a:b]; g=np.exp(-((X-cx)**2+(Y-cy)**2)/(r*r)*1.3)*A[i]*np.clip((zz[c:e,a:b]-d[i]+R[i])/soft,0,1); o[c:e,a:b]=1-(1-o[c:e,a:b])*(1-g)
    n=_c.setdefault(('n',hh,ww),post.fbm(hh,ww,77,14,9)); o=np.clip(o*(.55+.9*n),0,.8); o=cv2.resize(cv2.GaussianBlur(o,(0,0),1.),(w,h),interpolation=cv2.INTER_CUBIC)[...,None]
    return im*(1-o)+np.array(col,np.float32)*o
def 飘尘(im,f,n,col,amt,seed=5,rmax=4.):
    h,w=im.shape[:2]; r=np.random.default_rng(seed); o=np.zeros((h,w),np.float32); u=r.random((n,7))
    for a in u:
        q=(.6+a[2]*(rmax-.6))*h/1080; x=((a[0]+(a[3]-.35)*.0011*f+.004*math.sin(f*.05+a[4]*6))%1.04-.02)*w; y=((a[1]-(.0003+a[5]*.0006)*f+.004*math.sin(f*.037+a[6]*6))%1.04-.02)*h; tw=.7+.3*math.sin(f*.09+a[4]*20)
        cv2.circle(o,(int(x*8),int(y*8)),max(3,int(q*8)),float(tw*(.2+.8*a[6])/(q+1)**.8),-1,cv2.LINE_AA,3)
    return im+cv2.GaussianBlur(o,(0,0),1.2*h/1080)[...,None]*np.array(col,np.float32)*amt
def 垫天雾(rgb,z,al,S,hor,d0=120.,ds=520.,am=.85):
    h,w=z.shape; y=(np.arange(h)/h).astype(np.float32)[:,None]*np.ones((1,w),np.float32); sk=z>5000; m=(1-al)[...,None]; im=rgb+S*m; d=np.where(sk,0,z); f=1-np.exp(-np.maximum(d-d0,0)/ds); e=(hor-y)/hor
    fc=post.ramp(e,[(-.8,lin('#a07088')),(0,lin('#f0a070')),(.2,lin('#d08080')),(.5,lin('#8a68a8'))])*am; f=f[...,None]*(1-m); return im*(1-f)+fc*f,sk,y
