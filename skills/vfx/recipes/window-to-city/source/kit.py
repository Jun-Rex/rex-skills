"""造房子的零件箱：盒子、拱、回转体、屋顶、立面、整栋楼。全部收进批量数组，最后一次倒进网格。
局部坐标 F=(ox,oy,oz,a)：x 沿立面往右，y 往楼里，z 向上，a 是绕竖轴转角。a=0 时立面朝 -y。"""
import sys, math, numpy as np
import os; _H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,_H+'/engine'); sys.path.insert(0,_H)
from engine import *
def fr(x,y,z,a): return (float(x),float(y),float(z),float(a))
def sub(F,x,y,z,da=0.):
    c,s=math.cos(F[3]),math.sin(F[3]); return (F[0]+x*c-y*s,F[1]+x*s+y*c,F[2]+z,F[3]+da)
class Kit:
    def __init__(s): s.bc=[];s.bh=[];s.bm=[];s.br=[];s.me=Mesh();s.wc=[];s.wa=[];s.wh=[];s.wt=[];s.nb=0;s.tag=0
    def P(s,F,p):
        p=np.asarray(p,float).reshape(-1,3); c,sn=math.cos(F[3]),math.sin(F[3]); return np.stack([F[0]+p[:,0]*c-p[:,1]*sn,F[1]+p[:,0]*sn+p[:,1]*c,F[2]+p[:,2]],1)
    def box(s,F,b,mat):
        """b (N,6): x0,x1,y0,y1,z0,z1"""
        b=np.asarray(b,float).reshape(-1,6)
        if not len(b): return
        s.bc.append(s.P(F,np.stack([(b[:,0]+b[:,1])/2,(b[:,2]+b[:,3])/2,(b[:,4]+b[:,5])/2],1))); s.bh.append(np.abs(np.stack([b[:,1]-b[:,0],b[:,3]-b[:,2],b[:,5]-b[:,4]],1))/2)
        s.bm.append(np.broadcast_to(np.asarray(mat),(len(b),))); s.br.append(np.full(len(b),F[3]))
    def tri(s,F,v,f,mat,n=None): 
        v=s.P(F,v)
        if n is not None: n=np.asarray(n,float).reshape(-1,3); c,sn=math.cos(F[3]),math.sin(F[3]); n=np.stack([n[:,0]*c-n[:,1]*sn,n[:,0]*sn+n[:,1]*c,n[:,2]],1)
        s.me.add(v,f,mat,n=n)
    def quad(s,F,q,mat):
        q=np.asarray(q,float).reshape(-1,3); s.me.quads(s.P(F,q).reshape(-1,4,3),mat)
    def win(s,F,x,z,hw,hh,y,kind=0):
        """窗洞中心 (x,z)，玻璃在局部 y。kind 0 普通，1 店面大窗，2 小气窗，只当黑窗"""
        x,z,hw,hh=np.broadcast_arrays(*[np.asarray(q,float).ravel() for q in (x,z,hw,hh)])
        if not len(x): return
        s.wc.append(s.P(F,np.stack([x,np.full(len(x),y),z],1))); s.wa.append(np.full(len(x),F[3])); s.wh.append(np.stack([hw,hh],1)); s.wt.append(np.stack([np.full(len(x),kind),np.full(len(x),s.tag)],1))
    def archtop(s,F,x,z,a,e,y0,y1,mat,back=False,K=8,top=0.):
        """拱券上沿：洞口半宽 a，拱脚高 z，拱高 a*e。填满拱线和方框之间的角，加拱底面。top 是拱顶上再多填的高度"""
        x,z,a=np.broadcast_arrays(*[np.asarray(q,float).ravel() for q in (x,z,a)]); N=len(x)
        if not N: return
        th=np.linspace(math.pi,0,K+1); cx=np.cos(th); cz=np.sin(th)*e
        X=x[:,None]+a[:,None]*cx; Z=z[:,None]+a[:,None]*cz; T=np.broadcast_to((z+a*e+top)[:,None],X.shape)
        def st(x,y,z): return np.stack([x,np.broadcast_to(y,x.shape),z],-1)
        A=st(X,y0,Z); B=st(X,y0,T); C=st(X,y1,Z)
        q1=np.stack([A[:,:-1],A[:,1:],B[:,1:],B[:,:-1]],2); q2=np.stack([A[:,1:],A[:,:-1],C[:,:-1],C[:,1:]],2)
        s.quad(F,q1,mat); s.quad(F,q2,mat)
        if back: D=st(X,y1,T); s.quad(F,np.stack([C[:,1:],C[:,:-1],D[:,:-1],D[:,1:]],2),mat)
    def lathe(s,F,prof,mat,seg=16,a0=0.,smooth=True,cap=False):
        """prof [(r,z)...] 从下往上"""
        p=np.asarray(prof,float); th=a0+np.arange(seg+1)*2*math.pi/seg; c,sn=np.cos(th),np.sin(th); V=[];N=[];Fc=[];k=0
        for (r0,z0),(r1,z1) in zip(p[:-1],p[1:]):
            l=math.hypot(r1-r0,z1-z0)
            if l<1e-6: continue
            nr,nz=(z1-z0)/l,(r0-r1)/l; V+= [np.stack([r0*c,r0*sn,np.full_like(c,z0)],1),np.stack([r1*c,r1*sn,np.full_like(c,z1)],1)]; n=np.stack([nr*c,nr*sn,np.full_like(c,nz)],1); N+=[n,n]; i=np.arange(seg); m=seg+1
            Fc.append(np.concatenate([np.stack([i,i+1,i+1+m],1),np.stack([i,i+1+m,i+m],1)])+k); k+=2*m
        s.tri(F,np.concatenate(V),np.concatenate(Fc),mat,n=np.concatenate(N) if smooth else None)
    def beam(s,F,p,q,th,mat):
        """任意方向的细杆，p、q (N,3) 局部坐标，th 粗细"""
        p,q=s.P(F,p),s.P(F,q); N=len(p); d=q-p; L=np.linalg.norm(d,axis=1,keepdims=True); d=d/np.maximum(L,1e-9); up=np.where(np.abs(d[:,2:])>.9,[[1.,0,0]],[[0,0,1.]]); a=np.cross(d,up); a/=np.linalg.norm(a,axis=1,keepdims=True); b=np.cross(d,a); h=np.broadcast_to(np.asarray(th,float),(N,))[:,None]/2
        k=[(-a-b),(a-b),(a+b),(b-a)]; v=np.concatenate([np.stack([p+x*h for x in k],1),np.stack([q+x*h for x in k],1)],1); f=np.array([[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]])
        s.me.add(v.reshape(-1,3),(f[None]+np.arange(N)[:,None,None]*8).reshape(-1,3),mat)
    def cable(s,F,p,q,sag,th,mat,n=10):
        t=np.linspace(0,1,n+1)[:,None]; P=np.asarray(p)*(1-t)+np.asarray(q)*t; P=P-np.array([0,0,1.])*sag*4*t*(1-t); s.beam(F,P[:-1],P[1:],th,mat)
    def flush(s):
        s.me.boxes(np.concatenate(s.bc),np.concatenate(s.bh),np.concatenate(s.bm),rz=np.concatenate(s.br),bottom=True); return s.me
    def windows(s): return np.concatenate(s.wc),np.concatenate(s.wa),np.concatenate(s.wh),np.concatenate(s.wt)

T=.24   # 外墙厚，窗子就凹进去这么多
def rail(k,F,x0,x1,y,z,mat,h=1.0,step=.16,th=.03,thin=True):
    n=max(1,int((x1-x0)/step)); x=np.linspace(x0,x1,n+1); o=np.ones(n+1)
    k.box(F,[[x0,x1,y-.035,y+.035,z+h-.06,z+h],[x0,x1,y-.02,y+.02,z+.08,z+.13]],mat); k.box(F,np.stack([x-th/2,x+th/2,o*(y-th/2),o*(y+th/2),o*z,o*(z+h-.05)],1),mat)
def balcony(k,F,x,z,hw,st,rng,lod,dep=1.0):
    x0,x1=x-hw-.35,x+hw+.35; k.box(F,[[x0,x1,-dep,.02,z-.14,z],[x0-.05,x1+.05,-dep-.05,-dep+.06,z-.16,z-.02]],st['trim']); k.box(F,[[x0+.15,x0+.32,-dep*.75,.02,z-.42,z-.14],[x1-.32,x1-.15,-dep*.75,.02,z-.42,z-.14]],st['trim'])
    m=st['iron']; s=.13 if lod>1 else .24; rail(k,F,x0,x1,-dep+.04,z,m,step=s,th=.028 if lod>1 else .05)
    for xx in (x0,x1): rail(k,sub(F,xx,-dep+.04,0,math.pi/2),0,dep-.06,0,z,m,step=s,th=.028 if lod>1 else .05)
    if lod>1 and rng.random()<.6: # 花盆
        n=rng.integers(1,4)
        for xx in rng.uniform(x0+.2,x1-.2,n): k.lathe(sub(F,xx,-dep+.28,z),[(.09,0),(.13,.24),(.12,.25)],st['pot'],8); k.lathe(sub(F,xx,-dep+.28,z+.2),[(.05,0),(.22,.12),(.24,.3),(.12,.48),(0,.55)],st['leaf'],7)
def facade(k,F,w,nf,st,rng,lod=1,x0=0.,z0=0.,y=0.,balc=None,blind=.05,cols=None):
    """一面墙：墙垛、窗下墙、窗框、窗台、窗楣、百叶、阳台。返回窗的行列中心"""
    fh,wh,sill=st['fh'],st['wh'],st['sill']
    if cols is None: nc=max(1,int(round((w-.3)/st['pitch']))); bay=w/nc; cx=x0+bay*(np.arange(nc)+.5); ww=np.full(nc,min(st['ww'],bay-.36))
    else: cx=np.array([c[0] for c in cols],float); ww=np.array([c[1] for c in cols],float); nc=len(cx)
    H=nf*fh; L=np.concatenate([[x0],cx+ww/2]); R=np.concatenate([cx-ww/2,[x0+w]]); o=np.ones(nc+1); k.box(F,np.stack([L,R,o*y,o*(y+T),o*z0,o*(z0+H)],1),st['wall'])
    zf=z0+np.arange(nf)*fh; gx,gz=np.meshgrid(cx,zf); gw=np.broadcast_to(ww,gx.shape); bl=rng.random(gx.shape)<blind; s0=.035 if st['relief'] else 0.
    a=np.concatenate([np.full((1,nc),z0),gz+sill+wh]); b=np.concatenate([gz+sill,np.full((1,nc),z0+H)]); ax=np.broadcast_to(cx,a.shape).ravel(); aw=np.broadcast_to(ww,a.shape).ravel()/2; o=np.ones(ax.size)
    k.box(F,np.stack([ax-aw,ax+aw,o*(y+s0),o*(y+T),a.ravel(),b.ravel()],1),st['wall2'])
    q=bl.ravel(); X,Z,HW=gx.ravel(),gz.ravel()+sill+wh/2,gw.ravel()/2; HH=np.full(X.size,wh/2)
    if q.any(): o=np.ones(q.sum()); k.box(F,np.stack([X[q]-HW[q],X[q]+HW[q],o*(y+.12),o*(y+T),Z[q]-HH[q],Z[q]+HH[q]],1),st['wall'])
    X,Z,HW,HH=X[~q],Z[~q],HW[~q],HH[~q]; o=np.ones(X.size); t=st['trim']; yp=y+T-.03
    k.win(F,X,Z,HW,HH,yp)
    if st['arch']: k.archtop(F,X,Z+HH-HW,HW,1.,y+.02,yp-.01,st['wall2'],K=6)
    f=.055; fm=st['frame']; ff=[]   # 窗框四边加窗棂，真的凸出来
    ff+=[np.stack([X-HW,X-HW+f,o*(yp-.07),o*yp,Z-HH,Z+HH],1),np.stack([X+HW-f,X+HW,o*(yp-.07),o*yp,Z-HH,Z+HH],1),np.stack([X-HW,X+HW,o*(yp-.07),o*yp,Z-HH,Z-HH+f],1),np.stack([X-HW,X+HW,o*(yp-.07),o*yp,Z+HH-f,Z+HH],1)]
    ff+=[np.stack([X-.032,X+.032,o*(yp-.06),o*yp,Z-HH,Z+HH],1)]
    if st['cross']: ff+=[np.stack([X-HW,X+HW,o*(yp-.055),o*yp,Z+HH*.28-.028,Z+HH*.28+.028],1)]
    k.box(F,np.concatenate(ff),fm)
    k.box(F,np.stack([X-HW-.1,X+HW+.1,o*(y-.13),o*(y+T-.04),Z-HH-.10,Z-HH],1),t)                         # 窗台
    if st['hood']==1: k.box(F,np.stack([X-HW-.12,X+HW+.12,o*(y-.09),o*(y+.05),Z+HH+.02,Z+HH+.17],1),t)
    if st['hood']==2: k.box(F,np.concatenate([np.stack([X-HW-.16,X+HW+.16,o*(y-.20),o*(y+.05),Z+HH+.16,Z+HH+.25],1),np.stack([X-HW-.10,X+HW+.10,o*(y-.09),o*(y+.05),Z+HH+.03,Z+HH+.16],1)]),t)
    if st['shut'] is not None:   # 百叶窗，有的开有的掩
        g=rng.random(X.size)<.75; e=np.minimum(HW[g]*.92,(w/max(nc,1)-2*HW[g])/2-.05 if cols is None else .32); O=np.ones(g.sum())
        for sg in (-1,1): xa=X[g]+sg*(HW[g]+.03); k.box(F,np.stack([np.minimum(xa,xa+sg*e),np.maximum(xa,xa+sg*e),O*(y-.06),O*(y-.005),Z[g]-HH[g]+.02,Z[g]+HH[g]-.02],1),st['shut'])
    if st['band']: zz=zf[1:]-.02; oo=np.ones(len(zz)); k.box(F,np.stack([oo*(x0-.02),oo*(x0+w+.02),oo*(y-.07),oo*(y+.05),zz-.11,zz+.05],1),t)
    p=st['balc'] if balc is None else balc
    if p>0:
        g=np.nonzero((rng.random(X.size)<p)&(Z>z0+fh))[0]
        for i in g: balcony(k,sub(F,0,y,0),X[i],Z[i]-HH[i]-.05,HW[i],st,rng,lod)
    if lod>0:   # 空调箱、管线
        g=np.nonzero(rng.random(X.size)<st['ac'])[0]; o=np.ones(len(g)); xx=X[g]+HW[g]*.2; zz=Z[g]-HH[g]-.52
        k.box(F,np.stack([xx-.38,xx+.38,o*(y-.34),o*(y-.02),zz-.26,zz+.26],1),st['metal']); k.box(F,np.stack([xx-.3,xx+.3,o*(y-.36),o*(y-.335),zz-.19,zz+.19],1),st['iron'])
    return cx
def cornice(k,F,x0,x1,y0,z,st,rng,big=1.,ret=0.):
    t=st['trim']; k.box(F,[[x0-.10*big,x1+.10*big,y0-.12*big,y0+.3,z-.42*big,z-.22*big],[x0-.24*big,x1+.24*big,y0-.28*big,y0+.3,z-.22*big,z-.08*big],[x0-.36*big,x1+.36*big,y0-.42*big,y0+.3,z-.08*big,z+.05*big]],t)
    if st['dent']: x=np.arange(x0+.1,x1-.1,.42*big); o=np.ones(len(x)); k.box(F,np.stack([x,x+.2*big,o*(y0-.24*big),o*(y0),o*(z-.40*big),o*(z-.22*big)],1),t)
def gable(k,F,x0,x1,y0,y1,z,h,axis,mat,wall,over=.45,th=.14):
    """axis 0：屋脊沿 x（平行街面）；1：屋脊沿 y（山墙朝街）"""
    if axis==0:
        ym=(y0+y1)/2; s=h/((y1-y0)/2); a,b=y0-over,y1+over; za=z-over*s; X0,X1=x0-over*.6,x1+over*.6
        k.quad(F,[[X0,a,za+th],[X1,a,za+th],[X1,ym,z+h+th],[X0,ym,z+h+th]],mat); k.quad(F,[[X1,b,za+th],[X0,b,za+th],[X0,ym,z+h+th],[X1,ym,z+h+th]],mat)
        k.quad(F,[[X0,a,za],[X1,a,za],[X1,a,za+th],[X0,a,za+th]],wall); k.quad(F,[[X1,a,za],[X0,a,za],[X0,ym,z+h],[X1,ym,z+h]],wall)
        for X in (X0,X1): k.quad(F,[[X,a,za],[X,a,za+th],[X,ym,z+h+th],[X,ym,z+h]],wall); k.quad(F,[[X,b,za],[X,b,za+th],[X,ym,z+h+th],[X,ym,z+h]],wall)
        for X in (x0+.02,x1-.02): k.tri(F,[[X,y0,z],[X,y1,z],[X,ym,z+h]],[[0,1,2]],wall)
        k.box(F,[[X0,X1,ym-.12,ym+.12,z+h+th-.06,z+h+th+.1]],mat)
    else:
        xm=(x0+x1)/2; s=h/((x1-x0)/2); a,b=x0-over,x1+over; za=z-over*s; Y0,Y1=y0-over*.8,y1
        k.quad(F,[[a,Y1,za+th],[a,Y0,za+th],[xm,Y0,z+h+th],[xm,Y1,z+h+th]],mat); k.quad(F,[[b,Y0,za+th],[b,Y1,za+th],[xm,Y1,z+h+th],[xm,Y0,z+h+th]],mat)
        for sg,A in ((0,a),(1,b)): k.quad(F,[[A,Y0,za],[xm,Y0,z+h],[xm,Y0,z+h+th],[A,Y0,za+th]],wall); k.quad(F,[[A,Y0,za],[A,Y1,za],[xm,Y1,z+h],[xm,Y0,z+h]],wall)
        k.tri(F,[[x0,y0+.03,z],[x1,y0+.03,z],[xm,y0+.03,z+h]],[[0,1,2]],wall); k.tri(F,[[x0,y1,z],[x1,y1,z],[xm,y1,z+h]],[[0,1,2]],wall); k.box(F,[[xm-.12,xm+.12,Y0,Y1,z+h+th-.06,z+h+th+.1]],mat)
def pyramid(k,F,x0,x1,y0,y1,z,h,mat,over=.4,flare=.0):
    xm,ym=(x0+x1)/2,(y0+y1)/2; a,b,c,d=x0-over,x1+over,y0-over,y1+over
    if flare>0:
        m=.45; q=.28; A=[[a,c],[b,c],[b,d],[a,d]]; B=[[a+(xm-a)*m,c+(ym-c)*m],[b+(xm-b)*m,c+(ym-c)*m],[b+(xm-b)*m,d+(ym-d)*m],[a+(xm-a)*m,d+(ym-d)*m]]
        for i in range(4):
            j=(i+1)%4; k.quad(F,[A[i]+[z],A[j]+[z],B[j]+[z+h*q],B[i]+[z+h*q]],mat); k.tri(F,[B[i]+[z+h*q],B[j]+[z+h*q],[xm,ym,z+h]],[[0,1,2]],mat)
    else:
        v=[[a,c,z],[b,c,z],[b,d,z],[a,d,z],[xm,ym,z+h]]; k.tri(F,v,[[0,1,4],[1,2,4],[2,3,4],[3,0,4]],mat)
    k.box(F,[[a,b,c,d,z-.12,z]],mat)
def chimney(k,F,x,y,z,h,st,rng,n=2):
    w=.34*n; k.box(F,[[x-w/2,x+w/2,y-.22,y+.22,z-1.2,z+h],[x-w/2-.07,x+w/2+.07,y-.29,y+.29,z+h-.22,z+h-.05]],st['brick'])
    for i in range(n): k.lathe(sub(F,x-w/2+(i+.5)*.34,y,z+h),[(.11,-.05),(.085,.42),(.11,.45)],st['pot'],8)
def tank(k,F,x,y,z,st,rng,r=1.1,leg=1.5):
    h=r*1.9; G=sub(F,x,y,z)
    for a in (-1,1):
        for b in (-1,1): k.box(G,[[a*r*.62-.07,a*r*.62+.07,b*r*.62-.07,b*r*.62+.07,0,leg+.1]],st['iron'])
    k.box(G,[[-r*.8,r*.8,-r*.8,r*.8,leg-.06,leg+.06],[-r*.7,r*.7,-r*.64,-r*.58,leg*.45,leg*.45+.06]],st['iron']); k.lathe(G,[(r,leg),(r,leg+h)],st['wood'],14); k.lathe(G,[(r+.03,leg+h*.3),(r+.03,leg+h*.3+.05)],st['iron'],14); k.lathe(G,[(r+.03,leg+h*.7),(r+.03,leg+h*.7+.05)],st['iron'],14); k.lathe(G,[(r*1.12,leg+h),(0,leg+h+r*.75)],st['roof'],14); k.box(G,[[r+.04,r+.1,-.2,-.16,0,leg+h],[r+.04,r+.1,.16,.2,0,leg+h]],st['iron'])
def rooftop(k,F,x0,x1,y0,y1,z,st,rng,lod=1,dens=1.):
    """平屋顶上的零碎：女儿墙、楼梯间、水箱、烟囱、风管、天线、晾衣绳"""
    ph=rng.uniform(.6,1.05); w=.22; k.box(F,[[x0,x1,y0,y0+w,z,z+ph],[x0,x0+w,y0,y1,z,z+ph],[x1-w,x1,y0,y1,z,z+ph],[x0,x1,y1-w,y1,z,z+ph]],st['wall']); k.box(F,[[x0-.06,x1+.06,y0-.06,y0+w+.05,z+ph,z+ph+.1],[x0-.06,x0+w+.05,y0,y1,z+ph,z+ph+.1],[x1-w-.05,x1+.06,y0,y1,z+ph,z+ph+.1]],st['trim'])
    W=x1-x0; D=y1-y0; n=rng.poisson(.9*dens)+1
    for i in range(n):
        x,y=rng.uniform(x0+1.1,max(x0+1.2,x1-1.1)),rng.uniform(y0+1.2,max(y0+1.3,y1-1)); t=rng.random()
        if t<.26 and W>3.5: tank(k,F,x,y,z,st,rng,rng.uniform(.75,1.2),rng.uniform(1.,2.2))
        elif t<.48: chimney(k,F,x,y,z,rng.uniform(1.4,2.8),st,rng,rng.integers(1,5))
        elif t<.66: a,b,h=rng.uniform(.9,1.5),rng.uniform(.8,1.2),rng.uniform(2.1,2.6); k.box(F,[[x-a,x+a,y-b,y+b,z,z+h],[x-a-.15,x+a+.15,y-b-.15,y+b+.15,z+h,z+h+.13]],[st['wall'],st['roof']]); k.box(F,[[x-.42,x+.42,y-b-.03,y-b+.02,z,z+1.95]],st['iron'])
        elif t<.8: k.box(F,[[x-.5,x+.5,y-.4,y+.4,z,z+.75],[x-.32,x+.32,y-.41,y-.39,z+.14,z+.6]],[st['metal'],st['iron']]); k.box(F,[[x+.5,x+1.6,y-.12,y+.12,z+.25,z+.5]],st['metal'])
        else:
            h=rng.uniform(2.2,4.8); k.box(F,[[x-.03,x+.03,y-.03,y+.03,z,z+h]],st['iron']); zz=np.linspace(h*.6,h*.97,5); o=np.ones(5); l=np.linspace(.7,.3,5); k.box(F,np.stack([x-l,x+l,o*(y-.015),o*(y+.015),z+zz-.015,z+zz+.015],1),st['iron'])
def awning(k,F,x0,x1,z,st,rng,dep=1.3):
    m=st['cloth']; k.quad(F,[[x0,-dep,z-.45],[x1,-dep,z-.45],[x1,0,z+.1],[x0,0,z+.1]],m); k.quad(F,[[x1,-dep,z-.47],[x0,-dep,z-.47],[x0,0,z+.08],[x1,0,z+.08]],m); k.quad(F,[[x0,-dep,z-.68],[x1,-dep,z-.68],[x1,-dep,z-.45],[x0,-dep,z-.45]],m); k.box(F,[[x0+.05,x0+.08,-dep,0,z-.5,z-.47],[x1-.08,x1-.05,-dep,0,z-.5,z-.47]],st['iron'])
def ground(k,F,w,st,rng,h=3.5,lod=1,arc=False):
    """临街一层：店面、门、雨篷，或者拱廊"""
    n=max(1,int(round(w/2.9))); b=w/n; cx=b*(np.arange(n)+.5)
    if arc:
        a=b*.36; o=np.ones(n+1); L=np.concatenate([[0],cx+a]); R=np.concatenate([cx-a,[w]]); k.box(F,np.stack([L,R,o*0,o*.5,o*0,o*h],1),st['wall']); k.archtop(F,cx,np.full(n,h-a-.45),np.full(n,a),1.,.03,.5,st['wall2'],K=10,top=.45); k.box(F,np.stack([L-.06,R+.06,o*-.07,o*.55,o*(h-a-.6),o*(h-a-.45)],1),st['trim'])
        k.box(F,[[0,w,1.9,2.1,0,h]],st['wall2']); g=cx[::1]; k.win(F,g,np.full(n,1.65),np.full(n,.55),np.full(n,.9),1.86,1); k.box(F,np.stack([g-.65,g+.65,np.full(n,1.8),np.full(n,1.92),np.full(n,.62),np.full(n,.75)],1),st['trim']); return
    a=b/2-.28; o=np.ones(n+1); L=np.concatenate([[0],cx+a]); R=np.concatenate([cx-a,[w]]); k.box(F,np.stack([L,R,o*0,o*T,o*0,o*h],1),st['wall']); door=rng.integers(0,n)
    for i in range(n):
        c=cx[i]; top=2.55
        k.box(F,[[c-a,c+a,.05,T,top,h]],st['wall2'])
        if i==door: k.box(F,[[c-a,c-.55,.06,T,0,top],[c+.55,c+a,.06,T,0,top],[c-.55,c+.55,.15,T,0,2.1],[c-.55,c+.55,.12,.2,2.1,2.16]],[st['wall2'],st['wall2'],st['frame'],st['trim']]); k.win(F,[c],[2.35],[.5],[.17],.2,2); k.box(F,[[c-.75,c+.75,-.45,.0,0,.16],[c-.7,c+.7,-.7,.05,2.62,2.72]],st['trim'])
        else:
            hw=min(a-.08,.98); k.box(F,[[c-a,c+a,.03,T,0,.62],[c-a,c-hw,.05,T,.6,top],[c+hw,c+a,.05,T,.6,top]],[st['frame']]*3); k.win(F,[c],[(.62+top)/2],[hw],[(top-.62)/2],T-.04,1); k.box(F,[[c-hw,c+hw,T-.11,T-.03,2.02,2.08],[c-.03,c+.03,T-.11,T-.03,.62,top],[c-hw,c-hw+.06,T-.11,T-.03,.62,top],[c+hw-.06,c+hw,T-.11,T-.03,.62,top]],st['frame'])
            if rng.random()<.55: awning(k,F,c-a-.05,c+a+.05,2.95,st,rng,rng.uniform(1.0,1.7))
    k.box(F,[[-.03,w+.03,-.12,.1,h-.22,h]],st['trim'])
def house(k,F,w,d,nf,st,rng,lod=1,gnd=True,sides=(True,True),roof=None,stack=0,back=False,ghost=None,noroof=False,below=6.):
    """一整栋。F 是左前下角。below 是往下伸进地里的深度。返回屋顶高度"""
    k.tag+=1; gh=3.5 if gnd else 0.; H=gh+nf*st['fh']; k.box(F,[[T,w-T,T,d-(T if back else 0),-below,H-.02],[0,w,0,d,-below,0.02]],[st['wall2'],st['base']])
    if gnd: ground(k,F,w,st,rng,gh,lod,arc=gnd==2); k.box(F,[[0,T,T,d,0,gh],[w-T,w,T,d,0,gh]],st['wall'])
    facade(k,F,w,nf,st,rng,lod,z0=gh)
    for s,on in zip((0,1),sides):
        G=sub(F,0,d,0,-math.pi/2) if s==0 else sub(F,w,0,0,math.pi/2)
        if on: facade(k,G,d,nf,st,rng,lod,z0=gh,balc=st['balc']*.3,blind=.3)
        else: k.box(F,[[0,T,0,d,gh,H] if s==0 else [w-T,w,0,d,gh,H]],st['wall'])
    if back: facade(k,sub(F,w,d,0,math.pi),w,nf,st,rng,0,z0=gh,balc=0,blind=.4)
    if st['corn']: cornice(k,F,0,w,0,H,st,rng,big=st['corn'])
    else: k.box(F,[[-.08,w+.08,-.1,.2,H-.18,H]],st['trim'])
    if lod>0: # 落水管
        for x in ([.12] if rng.random()<.5 else [.12,w-.12]): k.box(F,[[x-.05,x+.05,-.13,-.03,.1,H-.3]],st['metal']); z=np.arange(1.,H-.5,2.4); o=np.ones(len(z)); k.box(F,np.stack([o*(x-.09),o*(x+.09),o*-.15,o*0.,z,z+.07],1),st['metal'])
    if noroof: return H
    r=roof or rng.choice(['flat','gable','front','hip','mans'],p=st['roofs'])
    k.box(F,[[0,w,0,d,H-.1,H+.02]],st['roof'])
    if r=='flat':
        if stack>0 and w>5.2:
            sw=w*rng.uniform(.5,.8); sd=max(3.2,d*rng.uniform(.5,.72)); sx=rng.uniform(0,w-sw); sy=d-sd; rooftop(k,F,0,w,0,d,H,st,rng,lod,.35); return house(k,sub(F,sx,sy,H),sw,sd,int(rng.integers(1,3 if stack<2 else 4)),dict(st,corn=st['corn']*.7,balc=st['balc']*.7),rng,lod,False,(True,True),None if stack>1 else rng.choice(['gable','front','hip','flat']),stack-1,below=.1)+H
        rooftop(k,F,0,w,0,d,H,st,rng,lod); return H+1
    if r=='gable': h=d*rng.uniform(.34,.5); gable(k,F,0,w,0,d,H,h,0,st['tile'],st['wall']); chimney(k,F,rng.uniform(.8,w-.8),d*.5+.3,H+h*.9,rng.uniform(.9,1.9),st,rng,rng.integers(1,4)); dormers(k,F,w,d,H,h,st,rng); return H+h
    if r=='front': h=w*rng.uniform(.42,.62); gable(k,F,0,w,0,d,H,h,1,st['tile'],st['wall']); k.win(F,[w/2],[H+h*.34],[.42],[.55],-.02+.03,0); k.box(F,[[w/2-.55,w/2+.55,-.12,.1,H+h*.34-.66,H+h*.34-.55],[w/2-.5,w/2-.42,-.05,.08,H+h*.34-.55,H+h*.34+.6],[w/2+.42,w/2+.5,-.05,.08,H+h*.34-.55,H+h*.34+.6],[w/2-.5,w/2+.5,-.05,.08,H+h*.34+.55,H+h*.34+.65],[w/2-.03,w/2+.03,-.03,.08,H+h*.34-.55,H+h*.34+.6]],st['trim']); chimney(k,F,w*.25,d*.6,H+h*.55,rng.uniform(1.,2.),st,rng,rng.integers(1,3)); return H+h
    if r=='hip': h=min(w,d)*rng.uniform(.4,.75); pyramid(k,F,0,w,0,d,H,h,st['tile']); k.lathe(sub(F,w/2,d/2,H+h-.15),[(.12,0),(.06,.3),(.16,.45),(.05,.62),(.0,1.3)],st['metal'],8); chimney(k,F,w*.75,d*.6,H+h*.4,rng.uniform(1.,1.8),st,rng,2); return H+h
    # 孟莎顶：陡坡一圈带老虎窗，上面平
    h=2.7; s=.85; A=[[-.1,-.1],[w+.1,-.1],[w+.1,d],[-.1,d]]; B=[[s,s],[w-s,s],[w-s,d-s],[s,d-s]]
    for i in range(4): j=(i+1)%4; k.quad(F,[A[i]+[H],A[j]+[H],B[j]+[H+h],B[i]+[H+h]],st['tile'])
    k.box(F,[[s-.12,w-s+.12,s-.12,d-s,H+h-.05,H+h+.12]],st['trim']); n=max(1,int(w/2.6)); 
    for x in w/n*(np.arange(n)+.5): dormer(k,F,x,.12,H+.35,st)
    chimney(k,F,rng.uniform(1,w-1),d*.55,H+h,rng.uniform(1.,2.),st,rng,rng.integers(2,5)); return H+h
def dormer(k,F,x,y,z,st,hw=.5,hh=.68):
    k.box(F,[[x-hw-.16,x-hw,y,y+1.6,z,z+2*hh+.12],[x+hw,x+hw+.16,y,y+1.6,z,z+2*hh+.12],[x-hw-.16,x+hw+.16,y+.12,y+1.6,z-.2,z+.02],[x-hw,x+hw,y+.16,y+1.6,z,z+2*hh+.12]],[st['wall'],st['wall'],st['trim'],st['wall2']])
    k.win(F,[x],[z+hh+.02],[hw],[hh],y+.13,0); k.box(F,[[x-.03,x+.03,y+.07,y+.13,z,z+2*hh],[x-hw,x+hw,y+.07,y+.13,z+hh*1.3,z+hh*1.3+.06]],st['frame']); gable(k,F,x-hw-.16,x+hw+.16,y,y+1.7,z+2*hh+.12,.5,1,st['tile'],st['wall'],over=.12,th=.07)
def dormers(k,F,w,d,H,h,st,rng):
    n=int((w-1)/2.7); s=h/(d/2); y=.55
    if n<1 or rng.random()<.25: return
    for x in w/n*(np.arange(n)+.5): dormer(k,F,x,y,H+y*s-.05,st)
def drum(k,F,r,ns,nf,st,rng,lod=1,z0=0.,arch=False):
    """N 边形的塔身，每面一片立面。F 是塔心底。返回高"""
    k.tag+=1; s=2*r*math.tan(math.pi/ns); H=nf*st['fh']
    for i in range(ns):
        a=2*math.pi*i/ns; nx,ny=math.sin(a),-math.cos(a)
        if math.cos(a+F[3])<-.45: k.box(sub(F,nx*r-math.cos(a)*s/2,ny*r-math.sin(a)*s/2,z0,a),[[0,s,0,T,0,H]],st['wall']); continue
        facade(k,sub(F,nx*r-math.cos(a)*s/2,ny*r-math.sin(a)*s/2,z0,a),s,nf,st,rng,lod)
    k.lathe(sub(F,0,0,z0),[((r-T)/math.cos(math.pi/ns),-3),((r-T)/math.cos(math.pi/ns),H),(0,H)],st['wall2'],ns,a0=math.pi/ns-math.pi/2,smooth=False); return H
def ring(k,F,r,z,h,out,mat,ns,cren=False):
    R=1/math.cos(math.pi/ns); a0=math.pi/ns-math.pi/2; k.lathe(sub(F,0,0,z),[(r*R,0),((r+out*.5)*R,h*.35),((r+out)*R,h*.6),((r+out)*R,h),(0,h)],mat,ns,a0=a0,smooth=False)
