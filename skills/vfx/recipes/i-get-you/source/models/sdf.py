"""有向距离场捏泥：局部块更新，快。输出 bpy 网格，带「凹处上深、凸处提亮」的顶点色。"""
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from skimage.measure import marching_cubes

def smin(a,b,k):
    if k<=0: return np.minimum(a,b)
    h=np.maximum(k-np.abs(a-b),0)/k
    return np.minimum(a,b)-h*h*k*.25
def smax(a,b,k): return -smin(-a,-b,k)
def rot(rx=0,ry=0,rz=0):
    rx,ry,rz=np.radians([rx,ry,rz]); cx,sx,cy,sy,cz,sz=np.cos(rx),np.sin(rx),np.cos(ry),np.sin(ry),np.cos(rz),np.sin(rz)
    return (np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]])@np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])@np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]])).astype(np.float32)

class Clay:
    def __init__(s,lo,hi,h):
        s.lo=np.array(lo,np.float32); s.h=h
        s.ax=[np.arange(lo[i],hi[i],h,dtype=np.float32) for i in range(3)]
        s.d=np.full([len(a) for a in s.ax],.6,np.float32)
        s.tints=[]
    def _blk(s,lo,hi):
        sl=[]
        for i in range(3):
            a=max(0,int((lo[i]-s.lo[i])/s.h)-1); b=min(len(s.ax[i]),int((hi[i]-s.lo[i])/s.h)+2)
            if b<=a: b=a+1; a=min(a,len(s.ax[i])-1)
            sl.append(slice(a,b))
        g=np.ix_(*[s.ax[i][sl[i]] for i in range(3)])
        return tuple(sl),g
    def _op(s,sl,v,k,mode):
        c=s.d[sl]
        s.d[sl]= smin(c,v,k) if mode=='+' else (smax(c,-v,k) if mode=='-' else smax(c,v,k))
    def _ell(s,g,c,r,R):
        P=[g[i]-c[i] for i in range(3)]
        if R is not None:
            P=[P[0]*R[0,i]+P[1]*R[1,i]+P[2]*R[2,i] for i in range(3)]
        q=(P[0]/r[0])**2+(P[1]/r[1])**2+(P[2]/r[2])**2
        q2=(P[0]/r[0]**2)**2+(P[1]/r[1]**2)**2+(P[2]/r[2]**2)**2
        k0=np.sqrt(q); k1=np.sqrt(q2)+1e-6
        return k0*(k0-1)/k1
    def ell(s,c,r,k=.1,mode='+',R=None):
        if np.isscalar(r): r=(r,r,r)
        m=max(r)+k+.12 if R is not None else None
        e=[(m if m else r[i]+k+.12) for i in range(3)]
        sl,g=s._blk([c[i]-e[i] for i in range(3)],[c[i]+e[i] for i in range(3)])
        s._op(sl,s._ell(g,c,r,R),k,mode); return s
    def ell2(s,c,r,k=.1,mode='+',R=None):
        s.ell(c,r,k,mode,R); 
        R2=None if R is None else np.diag([-1,1,1]).astype(np.float32)@R@np.diag([-1,1,1]).astype(np.float32)
        s.ell((-c[0],c[1],c[2]),r,k,mode,R2); return s
    def _seg(s,g,a,b,ra,rb):
        a=np.array(a,np.float32); b=np.array(b,np.float32); ab=b-a
        P=[g[i]-a[i] for i in range(3)]
        t=np.clip((P[0]*ab[0]+P[1]*ab[1]+P[2]*ab[2])/(ab@ab+1e-9),0,1)
        return np.sqrt((P[0]-t*ab[0])**2+(P[1]-t*ab[1])**2+(P[2]-t*ab[2])**2)-(ra+(rb-ra)*t)
    def seg(s,a,b,ra,rb=None,k=.1,mode='+'):
        rb=ra if rb is None else rb; e=max(ra,rb)+k+.12
        lo=np.minimum(a,b)-e; hi=np.maximum(a,b)+e
        sl,g=s._blk(lo,hi); s._op(sl,s._seg(g,a,b,ra,rb),k,mode); return s
    def seg2(s,a,b,ra,rb=None,k=.1,mode='+'):
        s.seg(a,b,ra,rb,k,mode); f=lambda p:(-p[0],p[1],p[2]); return s.seg(f(a),f(b),ra,rb,k,mode)
    def path(s,pts,rs,k=.05,mode='+'):
        for i in range(len(pts)-1): s.seg(pts[i],pts[i+1],rs[i],rs[i+1],k,mode)
        return s
    def _curve(s,pts,n=24):
        p=np.array(pts,np.float32); 
        if len(p)<3: 
            t=np.linspace(0,1,n)[:,None]; return p[0]*(1-t)+p[1]*t
        from scipy.interpolate import CubicSpline
        u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        return CubicSpline(u,p)(np.linspace(0,u[-1],n)).astype(np.float32)
    def crease(s,pts,w,depth,ymax=0.,sym=False,lip=.35,plane='xz'):
        """正面画一道皱纹：xz 平面里的曲线，两头渐浅，旁边挤出一点肉。depth 负数是鼓起来。"""
        ii=(0,2) if plane=='xz' else ((1,2) if plane=='yz' else (0,1))
        for sg in ((1,-1) if sym else (1,)):
            P=np.array(pts,np.float32); 
            if sg<0: P=P*np.array([-1,1],np.float32)
            c=s._curve(P); e=w*4
            lo=[-9,-9,-9]; hi=[9,9,9]
            lo[ii[0]],hi[ii[0]]=c[:,0].min()-e,c[:,0].max()+e; lo[ii[1]],hi[ii[1]]=c[:,1].min()-e,c[:,1].max()+e
            if plane=='xz': hi[1]=ymax
            sl,g=s._blk(lo,hi)
            u=g[ii[0]]; v=g[ii[1]]; best=np.full(np.broadcast(u,v).shape,9,np.float32); ta=np.zeros_like(best)
            for i in range(len(c)-1):
                a,b=c[i],c[i+1]; ab=b-a
                t=np.clip(((u-a[0])*ab[0]+(v-a[1])*ab[1])/(ab@ab+1e-9),0,1)
                q=(u-a[0]-t*ab[0])**2+(v-a[1]-t*ab[1])**2
                m=q<best; best=np.where(m,q,best); ta=np.where(m,(i+t)/(len(c)-1),ta)
            f=np.clip(np.minimum(ta,1-ta)*5,0,1); f=f*f*(3-2*f)
            x=np.sqrt(best)/w
            prof=np.exp(-x*x)-lip*np.exp(-((x-1.9)/.8)**2)
            fade=1.
            if plane=='xz': fade=np.clip((ymax-g[1])/.12,0,1)
            s.d[sl]+= (depth*f*prof)*fade
        return s
    def tint(s,c,r,col,a=1.):
        s.tints.append((np.array(c,np.float32),np.array([r]*3 if np.isscalar(r) else r,np.float32),np.array(col,np.float32),a)); return s
    def tint2(s,c,r,col,a=1.): s.tint(c,r,col,a); return s.tint((-c[0],c[1],c[2]),r,col,a)
    def mesh(s,base,wash=(.25,.10,.06),washk=1.,edge=.35,sig=2.2,shade_floor=None,wob=.0,seed=0):
        d=s.d
        if wob:
            n=gaussian_filter(np.random.default_rng(seed).normal(size=[max(4,x//6) for x in d.shape]).astype(np.float32),1.2)
            from scipy.ndimage import zoom
            n=zoom(n,[d.shape[i]/n.shape[i] for i in range(3)],order=1); n/=n.std(); d=d+n*wob
        v,f,nn,_=marching_cubes(d,0.)
        c1=gaussian_filter(d,sig); c2=gaussian_filter(d,sig*2.6)
        k1=map_coordinates(c1-d,v.T,order=1)/s.h; k2=map_coordinates(c2-c1,v.T,order=1)/s.h
        P=v*s.h+s.lo
        col=np.tile(np.array(base,np.float32),(len(P),1))
        for c,r,t,a in s.tints:
            w=np.exp(-(((P-c)/r)**2).sum(1))*a; col=col*(1-w[:,None])+t*w[:,None]
        # d 小=里面。凹缝处模糊后的 d 比原来小 -> k<0
        cav=np.clip(-(k1*1.6+k2*.5)-.02,0,1)*washk; cav=np.clip(cav*1.6,0,.92)[:,None]
        col=col*(1-cav)+np.array(wash,np.float32)*col.mean(0)*2.2*cav*.55
        ed=np.clip(k1*1.2-.06,0,1)[:,None]*edge; col=col*(1-ed)+(col*.45+.55)*ed
        s.out=(P,f[:,::-1],np.clip(col,0,1)); return s.out
