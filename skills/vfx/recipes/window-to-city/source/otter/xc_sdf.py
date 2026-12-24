"""小水獭的有向距离场：单位是身高（脚底 z=0，头顶 1），面朝 -Y。同一套场给主角、也给全城的影子用，姿势全靠参数。"""
import numpy as np
from skimage.measure import marching_cubes
F=np.float32
def nrm(v): v=np.asarray(v,float); return v/max(np.linalg.norm(v),1e-12)
def Rx(a): c,s=np.cos(a),np.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def Ry(a): c,s=np.cos(a),np.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def Rz(a): c,s=np.cos(a),np.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def rad(a): return np.radians(a)
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b+(a-b)*h-k*h*(1-h)
def smax(a,b,k): return -smin(-a,-b,k)
def ell(p,c,r):
    r=np.asarray(r,F); q=(p-np.asarray(c,F))/r; k0=np.sqrt((q*q).sum(-1)); q/=r; k1=np.sqrt((q*q).sum(-1)); return k0*(k0-1)/np.maximum(k1,1e-6)
def cap(p,a,b,ra,rb):
    a,b=np.asarray(a,F),np.asarray(b,F); d=b-a; h=np.clip(((p-a)@d)/max(float(d@d),1e-9),0,1); q=p-a-h[...,None]*d; return np.sqrt((q*q).sum(-1))-(ra+(rb-ra)*h)
def ax(p): q=p.copy(); q[...,0]=np.abs(q[...,0]); return q

HIP=np.array([0,0,.20]); NECK=np.array([0,.01,.565]); EYE=(.158,.752)
def head(q):
    """头：圆、脸颊鼓，口鼻微微凸出，眼窝浅浅一凹，两只小圆耳朵"""
    a=ax(q); d=smin(ell(q,(0,0,.765),(.300,.262,.235)),ell(a,(.122,-.022,.690),(.198,.216,.165)),.10)
    m=smin(ell(q,(0,-.220,.664),(.138,.066,.074)),ell(a,(.050,-.250,.654),(.074,.050,.056)),.03); d=smin(d,m,.035)
    d=smax(d,-ell(a,(EYE[0],-.268,EYE[1]),(.040,.030,.046)),.030)
    ear=smax(ell(a,(.300,.036,.856),(.063,.042,.064)),-ell(a,(.313,-.016,.861),(.039,.030,.039)),.014); return smin(d,ear,.030)
def torso(q): return smin(ell(q,(0,.004,.375),(.240,.214,.235)),ell(q,(0,-.004,.238),(.282,.254,.195)),.09)
def chain(p,P,R,k):
    d=None
    for a,b,ra,rb in zip(P,P[1:],R,R[1:]): x=cap(p,a,b,ra,rb); d=x if d is None else smin(d,x,k)
    return d

class Pose:
    """lean 上身前倾（度），head=(左右转, 低头, 歪头) 度，arm=[(肘, 腕, 手指朝向, 手背朝向)]，leg=[(胯, 踝, 脚尖朝向)]，tail 四个点。0 号是它的左手（+x）"""
    def __init__(s,lean=0,head=(0,0,0),arm=None,leg=None,tail=None,side=0,turn=0,flat=False,curl=1.):
        s.Rl=Rz(rad(turn))@Ry(rad(side))@Rx(rad(lean)); s.neck=s.Rl@(NECK-HIP)+HIP; s.Rh=Rz(rad(head[0]))@Rx(rad(head[1]))@Ry(rad(head[2]))
        s.sh=[s.Rl@(np.array([x*.212,-.018,.470])-HIP)+HIP for x in (1,-1)]; s.curl=curl; s.flat=flat
        s.arm=arm or [((x*.275,-.02,.36),(x*.285,-.05,.255),(0,-.2,-1),(x,0,0)) for x in (1,-1)]
        s.leg=leg or [((x*.125,0,.17),(x*.128,-.004,.065),(x*.12,-1,0)) for x in (1,-1)]
        s.tail=tail or [(0,.17,.17),(0,.30,.13),(0,.41,.14),(0,.49,.22)]
        s.H=[]
        for i,(el,wr,fw,up) in enumerate(s.arm):
            sx=(1,-1)[i]; fw=nrm(fw); up=np.asarray(up,float); up=nrm(up-fw*(up@fw)); lat=np.cross(fw,up)      # 手的坐标：往前、手背、横向
            wr=np.asarray(wr,float); th=lat*(-1 if (lat[0]*sx)>0 else 1)      # 拇指朝身体中线
            K=[wr+fw*.074+lat*o+up*.004*(1-abs(o)/.03) for o in (-.036,0,.036)]; c=s.curl; T1=[k+fw*.028-up*.008*c for k in K]; T2=[t+fw*.016*(2-c)-up*.024*c for t in T1]
            s.H.append(dict(wr=wr,fw=fw,up=up,lat=lat,th=th,K=K,T1=T1,T2=T2,tk=wr+fw*.030+th*.042-up*.004,tt=wr+fw*.066+th*.060-up*.022*c,el=np.asarray(el,float),sh=s.sh[i]))
    def body(s,p): return torso((p-HIP.astype(F))@s.Rl.astype(F)+HIP.astype(F))
    def hq(s,p): return (p-s.neck.astype(F))@s.Rh.astype(F)+NECK.astype(F)
    def armd(s,p,i):
        h=s.H[i]; d=smin(cap(p,h['sh'],h['el'],.084,.071),cap(p,h['el'],h['wr'],.071,.056),.060); q=(p-(h['wr']+h['fw']*.040).astype(F))@np.stack([h['fw'],h['lat'],h['up']],1).astype(F)
        return smin(d,ell(q,(0,0,0),(.058,.058,.040)),.034)
    def fing(s,p,i):
        h=s.H[i]; return [smin(cap(p,h['K'][j],h['T1'][j],.0215,.0210),cap(p,h['T1'][j],h['T2'][j],.0210,.0190),.012) for j in range(3)]+[cap(p,h['tk'],h['tt'],.0220,.0185)]
    def legd(s,p,i):
        hp,an,fd=s.leg[i]; an=np.asarray(an,float); fd=nrm(fd); d=smin(cap(p,hp,an,.098,.082),ell((p-(an+fd*.045).astype(F))@s._fr(fd),(0,0,-.012),(.104,.082,.052)),.05); l=np.cross(fd,(0,0,1)); l=nrm(l); u=np.cross(l,fd)
        for o in (-.050,0,.050): d=smin(d,ell((p-(an+fd*(.135-abs(o)*.35)+l*o-u*.018).astype(F))@s._fr(fd),(0,0,0),(.034,.028,.031)),.014)
        return d
    @staticmethod
    def _fr(fd): l=nrm(np.cross(fd,(0,0,1))); u=np.cross(l,fd); return np.stack([fd,l,u],1).astype(F)
    def taild(s,p): return chain(p,s.tail,(.112,.104,.088,.064),.05)
    def parts(s,p):
        o=dict(torso=s.body(p),head=head(s.hq(p)),tail=s.taild(p))
        for i in (0,1): o[f'arm{i}']=s.armd(p,i); o[f'f{i}']=s.fing(p,i); o[f'leg{i}']=s.legd(p,i)
        return o
    def sdf(s,p,parts=None):
        o=parts or s.parts(p); d=smin(o['torso'],o['head'],.10); d=smin(d,o['tail'],.055)
        for i in (0,1):
            d=smin(d,o[f'leg{i}'],.045); a=o[f'arm{i}']
            for f in o[f'f{i}']: a=smin(a,f,.010)
            r=np.linalg.norm(p-s.sh[i].astype(F),axis=-1); k=.010+.060*np.clip(1-(r-.03)/.13,0,1); d=smin(d,a,k)
        return d

def grid(fn,lo,hi,s,B=10,safe=1.9):
    """只在表面附近细算的 marching cubes，再往真曲面上贴两步，返回 顶点、面、法线"""
    lo,hi=np.asarray(lo,float),np.asarray(hi,float); N=np.ceil((hi-lo)/s/B).astype(int); ax_=[lo[k]+(np.arange(N[k])+.5)*B*s for k in range(3)]; C=np.stack(np.meshgrid(*ax_,indexing='ij'),-1).astype(F); d=fn(C.reshape(-1,3)).reshape(N); rad_=B*s*.87*safe
    V=np.repeat(np.repeat(np.repeat(d.astype(F),B,0),B,1),B,2); I=np.argwhere(np.abs(d)<rad_); g=np.stack(np.meshgrid(*[(np.arange(B))*s]*3,indexing='ij'),-1).reshape(-1,3)
    for a in range(0,len(I),256):
        J=I[a:a+256]; P=(lo+J*B*s)[:,None]+g[None]; w=fn(P.reshape(-1,3).astype(F)).reshape(-1,B,B,B)
        for j,x in zip(J,w): V[j[0]*B:(j[0]+1)*B,j[1]*B:(j[1]+1)*B,j[2]*B:(j[2]+1)*B]=x
    v,f,_,_=marching_cubes(V,0,spacing=(s,)*3); v=(v+lo).astype(F); f=f[:,::-1]
    G=None
    for k in range(3): 
        G=grad(fn,v)
        if k<2: v=(v-G*(fn(v)/np.maximum((G**2).sum(-1),1e-6)).clip(-s,s)[:,None]).astype(F)
    n=G/np.maximum(np.linalg.norm(G,axis=1,keepdims=True),1e-9); t=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); 
    if (t*n[f[:,0]]).sum()<0: f=f[:,::-1]
    return v,f.astype(np.int64),n.astype(F)
def grad(fn,v,e=1.2e-3):
    G=np.zeros_like(v)
    for i in range(3): o=np.zeros(3,F); o[i]=e; G[:,i]=(fn(v+o)-fn(v-o))/(2*e)
    return G
def split(A,f,s,lab,new):
    """沿 s=0 把三角形切开，s>0 那边的标签改成 new。A 是每个顶点的全部属性，切口上线性插值，花纹边界就不会锯齿"""
    s=np.where(np.abs(s)<1e-7,1e-7,s); S=s[f]; pos=S>0; c=pos.sum(1); lab=lab.copy(); lab[c==3]=new; k=np.where((c==1)|(c==2))[0]
    if len(k)==0: return A,f,lab
    T=f[k]; P=pos[k]; one=c[k]==1; odd=np.where(one,P.argmax(1),(~P).argmax(1)); r=np.arange(len(k)); a,b,d=T[r,odd],T[r,(odd+1)%3],T[r,(odd+2)%3]
    E=np.concatenate([np.stack([a,b],1),np.stack([a,d],1)]); Es=np.sort(E,1); U,inv=np.unique(Es,axis=0,return_inverse=True); inv=inv.ravel(); t=(s[U[:,0]]/(s[U[:,0]]-s[U[:,1]])); t=np.clip(t,.02,.98)[:,None]; A2=np.concatenate([A,(A[U[:,0]]*(1-t)+A[U[:,1]]*t).astype(A.dtype)]); ab=inv[:len(k)]+len(A); ad=inv[len(k):]+len(A)
    lt=np.where(one,new,lab[k]); lq=np.where(one,lab[k],new); keep=np.ones(len(f),bool); keep[k]=False
    return A2,np.concatenate([f[keep],np.stack([a,ab,ad],1),np.stack([ab,b,d],1),np.stack([ab,d,ad],1)]),np.concatenate([lab[keep],lt,lq,lq])
