"""搭屋子用的小零件：圆角盒、倒角板、车出来的瓶罐、弯管、布面、叶子、木纹贴面。都返回 (顶点, 面, 法线)。"""
import numpy as np
from scipy.ndimage import gaussian_filter
from xc_sdf import Rx,Ry,Rz,rad,nrm,split
def quadidx(nu,nv,wrap=False):
    i,j=np.meshgrid(np.arange(nu-1),np.arange(nv if wrap else nv-1),indexing='ij'); a=i*nv+j; b=i*nv+(j+1)%nv; c=a+nv; d=b+nv; return np.concatenate([np.stack([a,c,b],-1).reshape(-1,3),np.stack([b,c,d],-1).reshape(-1,3)])
def fix(v,f,n):
    """面的朝向和法线对齐"""
    t=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); b=(t*n[f].sum(1)).sum(1)<0; f=f.copy(); f[b]=f[b][:,::-1]; return v.astype(np.float32),f,n.astype(np.float32)
def rbox(h,r=.01,s=3):
    """圆角盒，h 半边长"""
    h=np.asarray(h,float); r=min(r,h.min()*.999); an=np.linspace(-np.pi/4,np.pi/4,2*s+1); an=np.concatenate([an[:s+1],an[s:]]); sg=np.r_[-np.ones(s+1),np.ones(s+1)]; m=len(an); T=np.tan(an); V,N,Fc=[],[],[]; q=quadidx(m,m)
    for a in range(3):
        for sa in (-1,1):
            d=np.zeros((m,m,3)); b,c=(a+1)%3,(a+2)%3; d[...,a]=sa; d[...,b]=T[:,None]; d[...,c]=T[None]; d/=np.linalg.norm(d,axis=-1,keepdims=True); S=np.zeros((m,m,3)); S[...,a]=sa; S[...,b]=sg[:,None]; S[...,c]=sg[None]; V.append((S*(h-r)+d*r).reshape(-1,3)); N.append(d.reshape(-1,3)); Fc.append(q+m*m*len(Fc))
    v,n,f=np.concatenate(V),np.concatenate(N),np.concatenate(Fc); t=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)>1e-12; return fix(v,f[t],n)
def fillet(P,r,closed=False,k=6):
    """折线倒圆角，给出点和左手边法线（逆时针轮廓时朝外的是右手边，下面自己取反）"""
    P=np.asarray(P,float); n=len(P); r=np.broadcast_to(np.asarray(r,float),(n,)); Q,N=[],[]; L=lambda d:np.array([-d[1],d[0]])
    for i in range(n):
        if not closed and i in (0,n-1): d=nrm(P[1]-P[0]) if i==0 else nrm(P[-1]-P[-2]); Q.append(P[i]); N.append(L(d)); continue
        a,b,c=P[i-1],P[i],P[(i+1)%n]; d1,d2=nrm(b-a),nrm(c-b); cr=d1[0]*d2[1]-d1[1]*d2[0]; th=np.arctan2(cr,d1@d2)
        if abs(th)<1e-4: Q.append(b); N.append(L(d1)); continue
        t=min(r[i]*np.tan(abs(th)/2),np.linalg.norm(b-a)*.499,np.linalg.norm(c-b)*.499); R=t/np.tan(abs(th)/2)
        if R<1e-6: Q+=[b,b]; N+=[L(d1),L(d2)]; continue
        s=np.sign(th); C=b-d1*t+L(d1)*R*s; m=max(2,int(np.ceil(k*abs(th)/(np.pi/2)))+1)
        for u in np.linspace(0,th,m): c_,s_=np.cos(u),np.sin(u); nn=np.array([[c_,-s_],[s_,c_]])@L(d1); Q.append(C-nn*R*s); N.append(nn)
    return np.array(Q),np.array(N)
def lathe(P,r=.004,seg=64,k=5):
    """绕 z 轴车一圈，P 是 (半径, 高) 折线，从下往上走外面"""
    Q,N=fillet(P,r,k=k); N=-N; a=np.linspace(0,2*np.pi,seg,endpoint=False); c,s=np.cos(a),np.sin(a); v=np.stack([Q[:,:1]*c,Q[:,:1]*s,np.repeat(Q[:,1:],seg,1)],-1).reshape(-1,3); n=np.stack([N[:,:1]*c,N[:,:1]*s,np.repeat(N[:,1:],seg,1)],-1).reshape(-1,3); return fix(v,quadidx(len(Q),seg,True),n)
def rrect(w,d,r,k=6): return fillet([(-w,-d),(w,-d),(w,d),(-w,d)],r,True,k)
def plate(Q,N,h,b=.004,k=4):
    """凸轮廓拉起来，上下边都倒圆。Q 逆时针，N 左手法线；z 从 0 到 h"""
    N=-N; b=min(b,h*.499); th=np.linspace(-np.pi/2,0,k); L=[(b*(1-np.cos(t)),b*(1+np.sin(t)),np.cos(t),np.sin(t)) for t in th]+[(b*(1-np.cos(t)),h-b+b*np.sin(t),np.cos(t),np.sin(t)) for t in -th[::-1]]; m=len(Q); V=[np.c_[Q-N*i,np.full(m,z)] for i,z,_,_ in L]; NN=[np.c_[N*c,np.full(m,s)] for _,_,c,s in L]; v=np.concatenate(V); n=np.concatenate(NN); f=quadidx(len(L),m,True); a=len(v); c=Q.mean(0); v=np.concatenate([v,[[*c,0],[*c,h]]]); n=np.concatenate([n,[[0,0,-1],[0,0,1]]]); i=np.arange(m); f=np.concatenate([f,np.stack([np.full(m,a),(i+1)%m,i],1),np.stack([np.full(m,a+1),a-m+i,a-m+(i+1)%m],1)]); return fix(v,f,n)
def tube(P,r,seg=20,smooth=8,cap=True):
    """弯管。P 控制点，r 半径（标量或每个控制点一个）"""
    P=np.asarray(P,float); r=np.broadcast_to(np.asarray(r,float),(len(P),)); 
    if smooth>1 and len(P)>2:
        from scipy.interpolate import CubicSpline
        t=np.r_[0,np.cumsum(np.sqrt(np.linalg.norm(np.diff(P,axis=0),axis=1)))]; u=np.linspace(0,t[-1],smooth*(len(P)-1)+1); r=np.interp(u,t,r); P=CubicSpline(t,P)(u)
    T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); k=np.array([0,0,1.]) if abs(T[0,2])<.9 else np.array([1.,0,0]); U=[]
    for i in range(len(P)): k=k-T[i]*(k@T[i]); k/=np.linalg.norm(k); U.append(k)
    U=np.array(U); W=np.cross(T,U); a=np.linspace(0,2*np.pi,seg,endpoint=False); D=np.cos(a)[None,:,None]*U[:,None]+np.sin(a)[None,:,None]*W[:,None]; V=P[:,None]+D*r[:,None,None]; N=D
    if cap:
        th=np.linspace(np.pi/2,0,5)[:-1]; A=[(P[0]-T[0]*r[0]*np.sin(t)+D[0]*r[0]*max(np.cos(t),1e-3),D[0]*np.cos(t)-T[0]*np.sin(t)) for t in th]; Z=[(P[-1]+T[-1]*r[-1]*np.sin(t)+D[-1]*r[-1]*max(np.cos(t),1e-3),D[-1]*np.cos(t)+T[-1]*np.sin(t)) for t in th[::-1]]; V=np.concatenate([[a for a,_ in A],V,[a for a,_ in Z]]); N=np.concatenate([[b for _,b in A],N,[b for _,b in Z]])
    return fix(V.reshape(-1,3),quadidx(len(V),seg,True),N.reshape(-1,3))
def sheet(G,thick=0):
    """任意曲面网格 G (nu,nv,3)，给厚度就两面都有"""
    G=np.asarray(G,float); n=np.cross(np.gradient(G,axis=0),np.gradient(G,axis=1)); n/=np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-12); a,b=G.shape[:2]; f=quadidx(a,b)
    if not thick: return fix(G.reshape(-1,3),f,n.reshape(-1,3))
    v=np.concatenate([(G+n*thick/2).reshape(-1,3),(G-n*thick/2).reshape(-1,3)]); m=np.concatenate([n.reshape(-1,3),-n.reshape(-1,3)]); I=np.arange(a*b).reshape(a,b); e=np.concatenate([I[0],I[1:,-1],I[-1,-2::-1],I[-2:0:-1,0]]); j=np.roll(e,-1); return fix(v,np.concatenate([f,f+a*b,np.stack([e,j,e+a*b],1),np.stack([j,j+a*b,e+a*b],1)]),m)
def disc(r,seg=40,sq=1.): a=np.linspace(0,2*np.pi,seg,endpoint=False); v=np.concatenate([[[0,0,0]],np.stack([np.cos(a)*r,np.sin(a)*r*sq,0*a],1)]); i=np.arange(seg); return v,np.stack([0*i,i+1,(i+1)%seg+1],1),np.tile([0,0,1.],(seg+1,1))
def poly(P):
    """平面多边形（带状可凹）：P 是 (上沿, 下沿) 两条同长的线"""
    a,b=P; a,b=np.asarray(a,float),np.asarray(b,float); m=len(a); v=np.concatenate([np.c_[a,0*a[:,0]],np.c_[b,0*b[:,0]]]); i=np.arange(m-1); f=np.concatenate([np.stack([i,i+m,i+1],1),np.stack([i+1,i+m,i+m+1],1)]); return fix(v,f,np.tile([0,0,1.],(2*m,1)))
def leaf(L,W,bend=.5,cup=.35,nu=14,nv=9,tip=1.3,thick=0):
    """一片叶子，根在原点，朝 +x 长，往下弯"""
    u=np.linspace(0,1,nu)[:,None]; w=np.linspace(-1,1,nv)[None]; h=W*np.sin(np.pi*u**(.75))**.9*(1-u**6*.2); ang=-bend*u; x=L*u*np.cos(ang*.6); z=L*u*np.sin(ang)*.8+L*.0; y=h*w; z=z+cup*np.abs(y)-.06*np.abs(y)*np.cos(u*9); return sheet(np.stack([x+0*y,y,z+0*y],-1),thick)
def move(m,R=None,t=(0,0,0)):
    v,f,n=m; R=np.eye(3) if R is None else np.asarray(R); return (np.asarray(v)@R.T+np.asarray(t,float)).astype(np.float32),f,(np.asarray(n)@R.T).astype(np.float32)
def put(me,m,mat,R=None,t=(0,0,0)): v,f,n=move(m,R,t); me.add(v,f,mat,n)
# ── 木纹：顺纹方向 u、横纹方向 w（米），给每个格子一个 0 到 1 的深浅 ──
def grain(nu,nv,du,dw,seed,ring=.022):
    r=np.random.default_rng(seed); g=lambda a,b:(lambda x:(x-x.mean())/x.std())(gaussian_filter(r.random((nu,nv)),(a/du,b/dw),mode='nearest')); w=np.arange(nv)*dw; k=w/ring+1.25*g(.30,.030)+.25*g(.12,.008); s=k-np.floor(k); s=np.where(s<.78,s/.78*.75,.75+.25*np.sin((s-.78)/.22*np.pi)); return np.clip(.10+.62*s+.10*g(.10,.0016)+.08*g(.5,.05),0,1)
def woodtop(me,pal,L,W,R,t,seed,du=.012,dw=.0019,ring=.022,r=0,planks=1):
    """木纹贴面：长 L（顺纹，x）宽 W。pal 是从浅到深的材质编号"""
    nu,nv=int(L/du),int(W/dw); G=np.concatenate([grain(nu,b-a,du,dw,seed+i,ring)*.86+.10*np.random.default_rng(seed+i).random() for i,(a,b) in enumerate(zip(np.linspace(0,nv,planks+1).astype(int),np.linspace(0,nv,planks+1).astype(int)[1:]))],1); x=np.linspace(-L/2,L/2,nu+1); y=np.linspace(-W/2,W/2,nv+1); v=np.stack([*np.meshgrid(x,y,indexing='ij'),np.zeros((nu+1,nv+1))],-1).reshape(-1,3); f=quadidx(nu+1,nv+1); lab=np.clip((G*len(pal)).astype(int),0,len(pal)-1).ravel(); lab=np.r_[lab,lab]; v,f,n=fix(v,f,np.tile([0,0,1.],(len(v),1)))
    if r>0:
        q=np.abs(v[:,:2])-np.array([L/2-r,W/2-r]); s=np.linalg.norm(np.maximum(q,0),axis=1)+np.minimum(q.max(1),0)-r; A,f,l=split(v,f,s+1e-5,lab+1,0); f=f[l>0]; lab=l[l>0]-1; v=A; n=np.tile([0,0,1.],(len(v),1))
    v,f,n=move((v,f,n),R,t); me.add(v,f,np.asarray(pal)[lab],n)
