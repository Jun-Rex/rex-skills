"""主角的身体：骨架与走路、放样的衣裤、布料（风衣下摆和围巾是真的一步步算出来的布）。
坐标：x 右 y 前 z 上，米。"""
from head import *
import numpy as np, numba as nb
import beats as _J
T_STEP=_J.拍秒      # 一拍一步，速度跟着 beats.py 走
STEP=.94           # 步幅
A3=lambda *a:np.array(a,float)
def sm(x): x=np.clip(x,0,1); return x*x*(3-2*x)
def rot_to(z,xhint): # 给定 z 轴和 x 提示的正交架（列向量 x y z）
    z=norm(z); x=np.asarray(xhint,float); x=norm(x-z*(x@z)); return np.stack([x,np.cross(z,x),z],1)
class Pose: pass
SH=.198 # 肩关节半宽
def ik2(a,b,l1,l2,pole):
    d=b-a; D=np.linalg.norm(d); D2=min(D,(l1+l2)*.9985); u=d/D; c=(l1*l1+D2*D2-l2*l2)/(2*l1*D2); s=np.sqrt(max(0,1-c*c)); p=pole-u*(pole@u); p=norm(p); return a+u*l1*c+p*l1*s, a+u*D2
def assemble(P,Rp,pp,Rc,Rh,ankles,Rf,toes,arms,knee_out=(.10,.10)):
    """Rp,pp 骨盆；Rc 胸；Rh 头；ankles/Rf/toes 脚（右左）；arms: ('fk',肩角,外展,肘弯,手旋) 或 ('ik',腕点,肘朝向,手架)"""
    P.Rp,P.pp,P.Rc,P.Rh=Rp,pp,Rc,Rh; Rm=norm_rot(Rp*.5+Rc*.5); P.Rm=Rm
    P.waist=pp+Rp@A3(0,0,.125); P.chest0=P.waist; P.neck=P.waist+Rm@A3(0,0,.17)+Rc@A3(0,-.012,.315); P.head=P.neck+Rh@A3(0,.022,.150)
    P.hip=[];P.knee=[];P.ank=[];P.Rf=Rf;P.toe=toes
    for k,s in enumerate((1,-1)):
        h=pp+Rp@A3(s*.088,0,.0); pole=Rf[k]@A3(s*knee_out[k],1,.0)*.5+Rp@A3(s*knee_out[k],1,.1)*.5; kn,an=ik2(h,ankles[k],.455,.440,pole); P.hip.append(h);P.knee.append(kn);P.ank.append(ankles[k])
    P.sho=[];P.elb=[];P.wri=[];P.Rhand=[]
    for k,s in enumerate((1,-1)):
        S=P.waist+Rm@A3(0,0,.17)+Rc@A3(s*SH,-.012,.232+P.shrug[k]); a=arms[k]
        if a[0]=='fk':
            _,th,ab,el,tw=a; Ru=Rc@rx(th)@ry(-s*ab); E=S+Ru@A3(0,0,-.300); Rl=Ru@rz(s*.06)@rx(el); W=E+Rl@A3(0,0,-.265); H=Rl@rz(s*tw)
        else:
            _,W,pole,H=a; E,W=ik2(S,np.array(W,float),.300,.268,np.array(pole,float))
        P.sho.append(S);P.elb.append(E);P.wri.append(W);P.Rhand.append(H)
    return P
def norm_rot(M): u,_,v=np.linalg.svd(M); return u@v
def euler(yaw=0,pitch=0,roll=0): return rz(yaw)@rx(-pitch)@ry(roll) # pitch 正=往前俯
HEEL,BALL,ANK=.060,.130,.095
def walk_pose(t,step=STEP,look=0.):
    """t 拍数对应秒；右脚跟在 t=0 落地"""
    P=Pose(); D=np.radians; v=step/T_STEP; c=t/(2*T_STEP); ank=[];Rf=[];toe=[];phs=[]
    for k,s in enumerate((1,-1)):
        ph0=c+(0 if k==0 else .5); n=np.floor(ph0); ph=ph0-n; y0=(n+(0 if k==0 else -.5))*2*step+.50*step; x0=s*.060; phs.append(ph)
        off=.62
        def stance(ph): # 踝的位置、俯仰、趾弯
            if ph<.09: a=D(24)*(1-sm(ph/.09)); pitch=a; piv=A3(0,-HEEL,0); an=piv+rx(pitch)@A3(0,HEEL,ANK); return an,pitch,0
            if ph<.36: return A3(0,0,ANK),0,0
            u=sm((ph-.36)/(off-.36)); u=u*u*.6+u*.4; pitch=-D(56)*u; piv=A3(0,BALL,0.0); an=piv+rx(pitch)@A3(0,-BALL,ANK); return an,pitch,-pitch*.92
        if ph<off: an,pitch,tb=stance(ph); pos=A3(x0,y0,0)+an
        else:
            u=(ph-off)/(1-off); a0,p0,t0=stance(off-1e-6); a1,p1,_=stance(0); A=A3(x0,y0,0)+a0;Bq=A3(x0,y0+2*step,0)+a1; e=u*u*(3-2*u)*.65+u*.35+.05*np.sin(np.pi*u)
            pos=A+(Bq-A)*e; pos[2]=A[2]*(1-sm(u*1.5))+Bq[2]*sm(u*1.5-.2)+.045*np.sin(np.pi*min(1,u*1.05))**1.0+.03*np.sin(np.pi*u); pos[0]-=s*.022*np.sin(np.pi*u)
            pitch=np.interp(u,[0,.35,.75,1],[p0,-D(34),D(14),p1]); tb=t0*(1-sm(u*2.2))
        ank.append(pos);Rf.append(rz(-s*D(7))@rx(pitch));toe.append(tb)
    w=2*np.pi*phs[0]; b=2*w
    z=.900+.023*np.cos(b-2*np.pi*.60)-.006*np.cos(2*b-.4)
    pp=A3(.026*np.sin(w-.15),v*t+.010*np.sin(b),z)
    Rp=euler(D(10)*np.cos(w),D(5),-D(5.5)*np.sin(w-.1)); Rc=euler(-D(13)*np.cos(w-.30),D(7)+D(1.6)*np.cos(b-1.2),D(3.5)*np.sin(w-.2)); Rh=euler(look-D(2.5)*np.cos(w-.5),D(13)-D(1.5)*np.cos(b-2.0),D(1.5)*np.sin(w-.4))
    P.shrug=(.004*np.cos(b),.004*np.cos(b)); arms=[]
    for s,ww in((1,w),(-1,w+np.pi)):
        sw=-np.cos(ww-.30); fl=-np.cos(ww-.75); arms.append(('fk',D(-3)+D(25)*sw,D(14),D(18)+D(14)*fl,D(20)))
    assemble(P,Rp,pp,Rc,Rh,ank,Rf,toe,arms); P.t=t; return P
# ------- 放样 -------
def ridge(x): return 1-2*np.abs(x-np.floor(x)-.5)
def folds(u,v,seed,fu,fv,sh): # 斜着挤出来的硬褶
    R=np.random.default_rng(seed); o=0
    for k in range(3):
        a,b,c,d=R.uniform(0,6.28,4); q=u*fu*(1+.6*k)+sh*(1 if k%2 else -1)*np.sin(v+a)*1.0+.35*np.sin(2*v+b)+.4*np.sin(u*9+c); r=ridge(q+d)**2.2; m=.5+.5*np.sin(v*(1+k)+u*5+b); o=o+r*m/(1+.7*k)
    return o
def loft(C,Rm,a,b,nseg=72,exp=2.2,disp=None,capa=True,capb=True,crease=0,yo=None):
    """C 中心线 (m,3)，Rm 每圈的架子 (m,3,3)（x 宽 y 深 z 沿线）"""
    m=len(C); th=np.arange(nseg)*2*np.pi/nseg; c,s=np.cos(th),np.sin(th); e=2/np.broadcast_to(exp,(m,)); a=np.broadcast_to(a,(m,));b=np.broadcast_to(b,(m,)); V=np.zeros((m,nseg,3))
    for i in range(m):
        X=np.sign(c)*np.abs(c)**e[i];Y=np.sign(s)*np.abs(s)**e[i]; k=1 if disp is None else 1+0*th; q=np.stack([a[i]*X,b[i]*Y,0*X],1)
        if crease: q[:,1]*=1+crease*np.abs(s)**14
        n=np.stack([c/a[i],s/b[i],0*c],1);n/=np.linalg.norm(n,axis=1)[:,None]
        if disp is not None: q=q+n*disp[i][:,None]
        V[i]=C[i]+q@Rm[i].T
    idx=np.arange(m*nseg).reshape(m,nseg); r=np.roll(idx,-1,1); A=idx[:-1];B_=r[:-1];Cc=r[1:];Dd=idx[1:]
    T=np.concatenate([np.stack([A,B_,Cc],-1).reshape(-1,3),np.stack([A,Cc,Dd],-1).reshape(-1,3)]); V=V.reshape(-1,3); caps=[]
    if capa: V=np.concatenate([V,[C[0]]]); caps.append(np.stack([idx[0],np.full(nseg,len(V)-1),r[0]],1)[:,[0,1,2]])
    if capb: V=np.concatenate([V,[C[-1]]]); caps.append(np.stack([idx[-1],r[-1],np.full(nseg,len(V)-1)],1))
    return V,np.concatenate([T]+caps)
def limb_curve(p0,p1,p2,n1,n2,bend_r=.05): # 三点折线，关节处走圆弧
    p0,p1,p2=map(np.asarray,(p0,p1,p2)); l1=np.linalg.norm(p1-p0);l2=np.linalg.norm(p2-p1);d1=(p1-p0)/l1;d2=(p2-p1)/l2; a=p1-d1*bend_r;b=p1+d2*bend_r
    q=[p0+(a-p0)*u for u in np.linspace(0,1,n1,endpoint=False)]+[(1-u)**2*a+2*u*(1-u)*p1+u*u*b for u in np.linspace(0,1,9,endpoint=False)]+[b+(p2-b)*u for u in np.linspace(0,1,n2)]
    q=np.array(q); s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]); return q,s/s[-1],s
def frames(C,x0): # 沿线平行搬运
    T=np.gradient(C,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]; out=[];x=np.asarray(x0,float)
    for t in T: x=norm(x-t*(x@t)); out.append(np.stack([x,np.cross(t,x),t],1))
    return np.array(out)
def trousers(P):
    parts=[]
    for k,s in enumerate((1,-1)):
        up=P.hip[k]+(P.hip[k]-P.knee[k])*.10; C,u,S=limb_curve(up,P.knee[k],P.ank[k]+(P.knee[k]-P.ank[k])*.02,26,30,.055)
        side=P.Rp@A3(1,0,0); R=frames(C,side); L=S[-1]; r=np.interp(u,[0,.12,.30,.52,.70,.90,1],[.084,.088,.076,.060,.058,.057,.061]); rb=np.interp(u,[0,.12,.30,.52,.70,.90,1],[.094,.097,.082,.062,.064,.064,.072])
        th=np.arange(72)*2*np.pi/72; U,V=np.meshgrid(u,th,indexing='ij'); kn=np.linalg.norm(P.hip[k]-P.ank[k])/.895; bendy=1.2+3.5*(1-kn)
        e=np.exp(-((U-.53)/.10)**2)*bendy*.9+np.exp(-((U-.96)/.10)**2)*1.5+np.exp(-((U-.10)/.14)**2)*.8+.35
        d=(folds(U,V,11+k,9,1,.45)-.45)*.0085*e; parts.append(loft(C,R,r,rb,disp=d,crease=.05,exp=2.0))
    C=np.array([P.pp+P.Rp@A3(0,0,z) for z in(-.085,-.05,.0,.06,.13)]); parts.append(loft(C,np.array([P.Rp]*5),[.06,.12,.158,.160,.15],[.05,.085,.112,.112,.10],exp=2.3)); return merge(parts)
_boot=None
def boot_static():
    """靴子：硬鞋头、厚底、分开的跟。踝架子坐标，地面 z=-ANK"""
    global _boot
    if _boot is None:
        from skimage.measure import marching_cubes
        r=.0035; X=np.arange(-.065,.065,r);Y=np.arange(-.105,.235,r);Z=np.arange(-.102,.26,r); x,y,z=np.meshgrid(X,Y,Z,indexing='ij'); Smax=lambda a,b,k:np.maximum(a,b)+np.maximum(k-np.abs(a-b),0)**2/(4*k); Smin=lambda a,b,k:-Smax(-a,-b,k)
        w=np.interp(Y,[-.09,-.05,.02,.12,.175,.215],[.026,.034,.033,.047,.040,.012])[None,:,None]; hh=np.interp(Y,[-.09,0,.05,.10,.15,.20,.22],[.10,.08,.035,-.012,-.035,-.045,-.06])[None,:,None]
        up=Smax(Smax(np.abs(x)-w,z-hh,.03),np.maximum(-(z+.075),np.maximum(-(y+.078),y-.212)),.008)
        sh=np.sqrt((x/.050)**2+((y+.022)/.058)**2)-1; sh=Smax(sh*.05,np.maximum(z-.24,-(z+.03)),.008); up=Smin(up,sh,.03)
        so=np.maximum(np.abs(x)-w-.006,np.maximum(z+.074,np.maximum(-(z+.0945),np.maximum(-(y+.084),y-.220)))); so=np.maximum(so,-np.maximum(z+.0835,np.maximum(-(y+.024),y-.055)))
        d=np.minimum(up,so); v,f,_,_=marching_cubes(d.astype(np.float32),0.,spacing=(r,)*3); _boot=(v+[X[0],Y[0],Z[0]],f[:,::-1])
    return _boot
def boots(P):
    v0,f=boot_static(); out=[]
    for k in(0,1):
        v=v0.copy(); a=P.toe[k]; y=v[:,1]; w=sm((y-(BALL-.03))/.05); q=v-[0,BALL-.004,-ANK+.012]; q2=q@rx(a).T+[0,BALL-.004,-ANK+.012]; v=v*(1-w[:,None])+q2*w[:,None]; W=P.ank[k]+v@P.Rf[k].T
        z=norm(P.knee[k]-P.ank[k]); Rs=rot_to(z,P.Rf[k]@A3(1,0,0)); w=sm((v[:,2]-.0)/.08)[:,None]; W=W*(1-w)+(P.ank[k]+v@Rs.T)*w; out.append((W,f))
    return merge(out)
# 躯干截面： h 从腰往上，半宽 半深 前后偏移 方圆指数
TORSO=np.array([[-.03,.152,.112,.0,2.3],[.02,.150,.110,.0,2.3],[.08,.156,.114,.002,2.4],[.16,.176,.124,.004,2.5],[.25,.198,.130,.002,2.6],[.33,.212,.122,-.006,2.6],[.385,.222,.106,-.012,2.6],[.420,.222,.090,-.016,2.6],[.445,.196,.078,-.018,2.4],[.470,.140,.069,-.018,2.1],[.488,.098,.066,-.018,2.0],[.505,.075,.064,-.016,2.0]])
def torso_at(P,h): # 高度 h 处的中心与架子
    k=sm((h+.0)/.30); R=norm_rot(P.Rm*(1-k)+P.Rc*k) if 0<k<1 else (P.Rm if k<=0 else P.Rc); c=P.waist+P.Rm@A3(0,0,min(h,.17))+P.Rc@A3(0,0,max(0,h-.17)); return c,R
def torso_pt(P,ang,h,off=0.):
    """躯干表面上的点，ang 从正前方起往右，弧度"""
    w,d,yo,e=[np.interp(h,TORSO[:,0],TORSO[:,i]) for i in(1,2,3,4)]; c,R=torso_at(P,h); s,co=np.sin(ang),np.cos(ang); e=2/e; X=np.sign(s)*abs(s)**e*w;Y=np.sign(co)*abs(co)**e*d; n=norm(A3(s/w,co/d,0)); return c+R@(A3(X,Y+yo,0)+n*off)
def torso(P):
    hs=np.linspace(-.03,.505,46); C=[];R=[]
    for h in hs: c,r=torso_at(P,h); C.append(c+r@A3(0,np.interp(h,TORSO[:,0],TORSO[:,3]),0));R.append(r)
    th=np.arange(96)*2*np.pi/96; U,V=np.meshgrid(hs/.5,th,indexing='ij'); w=np.exp(-((U-.02)/.22)**2)*1.5+np.exp(-((U-.62)/.2)**2)*.7*np.abs(np.cos(V))**2+.25
    d=(folds(V/6.283*2,U*7,31,8,1,.35)-.4)*.010*w*np.clip((1.0-U)*4,0,1)+(folds(U,V,37,5,1,.6)-.45)*.007*np.clip((1.0-U)*4,0,1)
    return loft(np.array(C),np.array(R),np.interp(hs,TORSO[:,0],TORSO[:,1]),np.interp(hs,TORSO[:,0],TORSO[:,2]),nseg=96,exp=np.interp(hs,TORSO[:,0],TORSO[:,4]),disp=d)
def sleeves(P):
    parts=[]
    for k,s in enumerate((1,-1)):
        S,E,W=P.sho[k],P.elb[k],P.wri[k]; up=S+norm(S-E)*.046; C,u,L=limb_curve(up,E,W+norm(W-E)*.012,34,34,.045); R=frames(C,P.Rc@A3(1,0,0)); bend=np.arccos(np.clip(norm(E-S)@norm(W-E),-1,1))
        r=np.interp(u,[0,.03,.07,.12,.30,.50,.56,.75,.92,.93,1],[.030,.054,.067,.074,.069,.061,.060,.056,.052,.057,.056]); th=np.arange(72)*2*np.pi/72; U,V=np.meshgrid(u,th,indexing='ij')
        e=np.exp(-((U-.54)/.13)**2)*(1.0+1.8*bend)+np.exp(-((U-.20)/.09)**2)*.8+np.exp(-((U-.82)/.09)**2)*1.1+.25; e=e*np.clip((.925-U)*30,0,1)*np.clip((U-.06)*14,0,1)
        parts.append(loft(C,R,r,r*1.05,disp=(folds(U,V,51+k,5,1,.55)-.45)*.0125*e,exp=2.0))
        # 袖襻
        c=S+(W-E)*0; i=np.argmin(abs(u-.88)); parts.append(loft(np.array([C[i]-R[i][:,2]*.014,C[i]+R[i][:,2]*.014]),R[[i,i]],r[i]+.004,r[i]+.004+.003))
    return merge(parts)
def plate(P,poly,off0,off1,n=10): # 贴在躯干上的厚片：poly 是 (角度,高度) 四边形的两条边，按 (左列,右列) 给
    L,Rr=np.array(poly[0],float),np.array(poly[1],float); m=len(L); g=np.zeros((m,n,3));g2=g.copy()
    for i in range(m):
        for j in range(n): q=L[i]+(Rr[i]-L[i])*j/(n-1); o=off0 if np.isscalar(off0) else off0[i]; o1=off1 if np.isscalar(off1) else off1[i]; oo=o1*(1-.35*(j/(n-1))); g[i,j]=torso_pt(P,q[0],q[1],oo); g2[i,j]=torso_pt(P,q[0],q[1],o)
    return slab(g,g2)
def slab(g,g2): # 两张网格缝成有厚度的片；g 外面
    m,n=g.shape[:2]; V=np.concatenate([g.reshape(-1,3),g2.reshape(-1,3)]); I=np.arange(m*n).reshape(m,n);K=m*n; a,b,c,d=I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]; q=lambda a,b,c,d:[np.stack([a,b,c],-1).reshape(-1,3),np.stack([a,c,d],-1).reshape(-1,3)]
    T=q(a,b,c,d)+q(a+K,d+K,c+K,b+K); per=np.concatenate([I[0,:-1],I[:-1,-1],I[-1,:0:-1],I[:0:-1,0]]); nx=np.roll(per,-1); T+=q(per,per+K,nx+K,nx); return V,np.concatenate(T)
def coat_details(P):
    D=np.radians; parts=[]; H=[.055,.12,.20,.28,.345,.395,.44]
    for s in(1,-1): # 翻领：宽的硬片，从腰一路开到领口
        inn=[(s*D(-2),.055),(s*D(3),.12),(s*D(8),.20),(s*D(14),.28),(s*D(21),.345),(s*D(29),.395),(s*D(40),.44)]; out=[(s*D(2),.055),(s*D(19),.12),(s*D(33),.20),(s*D(45),.28),(s*D(56),.345),(s*D(54),.372),(s*D(58),.425)]
        if s>0: inn,out=out,inn
        parts.append(plate(P,(inn,out),.000,.014))
        # 肩章
        a=P.waist*0; h0,h1=.452,.400; pts=[torso_pt(P,s*D(90),h,.0) for h in(.462,.425,.385)]
    # 立领：一圈硬领，前面张开
    c,R=torso_at(P,.485); th=np.linspace(D(38),D(322),40); g=np.zeros((7,40,3));g2=g.copy()
    for i,u in enumerate(np.linspace(0,1,7)):
        fr=np.abs(np.cos(th/2))**3; r=.082+.030*u**1.4+.030*fr*u; ht=.000+(.098+.006*np.cos(th))*u-.022*fr*(1-u); X=np.sin(th)*r;Y=np.cos(th)*r*.92-.014
        g[i]=c+np.stack([X,Y,ht],1)@R.T; r2=r-.006; g2[i]=c+np.stack([np.sin(th)*r2,np.cos(th)*r2*.92-.014,ht],1)@R.T
    parts.append(slab(g[:, ::-1],g2[:, ::-1])); return merge(parts)
def belt(P):
    hs=[-.034,-.032,.012,.014]; C=[];R=[]
    for h in hs: c,r=torso_at(P,h); C.append(c);R.append(r)
    v=loft(np.array(C),np.array(R),[.158,.166,.166,.158],[.118,.126,.126,.118],nseg=96,exp=2.3); c,R0=torso_at(P,-.010); b=[tf(np.c_[R0,(c+R0@A3(x,.130,z))],tf(xf(scale=sc),box())) for x,z,sc in((0,.024,(.062,.010,.008)),(0,-.024,(.062,.010,.008)),(-.029,0,(.008,.010,.056)),(.029,0,(.008,.010,.056)),(0,0,(.006,.010,.05)))]
    return v,merge(b)
def buttons(P):
    D=np.radians; o=[]
    for h in(.075,.165):
        for s in(1,-1):
            p=torso_pt(P,s*D(30 if h<.1 else 47),h,.003);_,R=torso_at(P,h); a=s*D(30 if h<.1 else 47); o.append(tf(np.c_[R@rz(-a)@rx(-np.pi/2)*.0115*2,p],cyl(12,.5,.42) if 1 else 0))
    return merge([tf(xf(),b) for b in o])
def scarf_wrap(P,t=0):
    """围巾绕脖子两圈，厚，带硬褶"""
    parts=[]; c,R=torso_at(P,.49)
    for i,(r,z,tk,h,tl,ph) in enumerate([(.074,.018,.026,.036,.10,.3),(.070,.052,.022,.032,-.13,1.9)]):
        a=np.linspace(0,2*np.pi,72,endpoint=False); ctr=np.stack([np.sin(a)*(r+.010*np.cos(a)),np.cos(a)*(r+.004)-.004,z+.022*np.cos(a+ph)*1+tl*.12*np.sin(a)-.018*np.maximum(0,np.cos(a))**2],1); C=c+ctr@R.T
        T=np.roll(C,-1,0)-np.roll(C,1,0);T/=np.linalg.norm(T,axis=1)[:,None]; n=24;V=[]
        for j in range(72):
            z_=norm(R[:,2]-T[j]*(R[:,2]@T[j]));x=np.cross(T[j],z_); f=np.arange(n)*2*np.pi/n; tw=f+.6*np.sin(a[j]*2+ph); rr=1+.16*ridge(tw/6.283*4+.25*np.sin(a[j]*3))**2+.08*np.sin(a[j]*5+f*2); V.append(C[j]+np.outer(np.cos(f)*tk*rr,x)+np.outer(np.sin(f)*h*rr,z_))
        idx=np.arange(72*n).reshape(72,n);r1=np.roll(idx,-1,1);d=np.roll(idx,-1,0);e=np.roll(r1,-1,0); parts.append((np.concatenate(V),np.concatenate([np.stack([idx,e,r1],-1).reshape(-1,3),np.stack([idx,d,e],-1).reshape(-1,3)])))
    return merge(parts)
# ------- 手 -------
_hand={}
def hand_static(kind='relax'):
    """右手，腕架子坐标：手指朝 -z，手背朝 +x（外侧），拇指朝 +y（前）。左手取镜像。"""
    if kind in _hand: return _hand[kind]
    from skimage.measure import marching_cubes
    seg=[]; D=np.radians
    cu={'relax':[(D(22),D(30),D(18)),(D(28),D(36),D(22)),(D(33),D(40),D(24)),(D(38),D(42),D(26))],'fist':[(D(78),D(95),D(55))]*4,'grip':[(D(52),D(62),D(40)),(D(54),D(64),D(42)),(D(56),D(66),D(42)),(D(58),D(68),D(44))]}[kind]
    Ls=[(.043,.026,.021),(.047,.030,.023),(.044,.028,.022),(.036,.021,.019)]; 
    for i in range(4):
        y=.031-.0205*i; p=A3(.001-.001*abs(i-1.2),y,-.092-(.004 if i in(1,2) else 0)+(.006 if i==3 else 0)); a=0; r=[.0098,.0100,.0094,.0082][i]; sp=(1.5-i)*.05
        for L,b in zip(Ls[i],cu[i]): a+=b; q=p+L*A3(-np.sin(a),np.sin(sp)*np.cos(a),-np.cos(a)); seg.append((p,q,r,r*.90)); p=q; r*=.92
    if kind=='relax': th=[((.0,.030,-.030),(-.018,.052,-.058)),((-.018,.052,-.058),(-.028,.056,-.086)),((-.028,.056,-.086),(-.033,.053,-.108))]
    elif kind=='fist': th=[((.0,.030,-.030),(-.026,.046,-.060)),((-.026,.046,-.060),(-.046,.030,-.084)),((-.046,.030,-.084),(-.050,.008,-.090))]
    else: th=[((.0,.030,-.030),(-.024,.052,-.050)),((-.024,.052,-.050),(-.050,.058,-.066)),((-.050,.058,-.066),(-.076,.054,-.070))]
    for (p,q),r in zip(th,(.0140,.0112,.0100)): seg.append((A3(*p),A3(*q),r,r*.88))
    r=.0016; X=np.arange(-.105,.035,r);Y=np.arange(-.055,.080,r);Z=np.arange(-.215,.03,r); x,y,z=np.meshgrid(X,Y,Z,indexing='ij'); d=np.full(x.shape,9.); Smin=lambda a,b,k:np.minimum(a,b)-np.maximum(k-np.abs(a-b),0)**2/(4*k)
    for p,q,ra,rb in seg:
        v=q-p;L2=v@v; t=np.clip(((x-p[0])*v[0]+(y-p[1])*v[1]+(z-p[2])*v[2])/L2,0,1); d2=np.sqrt((x-p[0]-t*v[0])**2+(y-p[1]-t*v[1])**2+(z-p[2]-t*v[2])**2)-(ra+(rb-ra)*t); d=Smin(d,d2,.0030)
    w=np.interp(Z,[-.10,-.05,-.01,.03],[.0400,.040,.028,.027]); pm=np.maximum(np.maximum(np.abs(y-.0)-w,np.abs(x)-np.interp(Z,[-.10,-.04,.03],[.0095,.0135,.019])),-(z+.098)); pm=np.maximum(pm,z-.03)+.0; pm2=pm-.003; d=Smin(d,pm2,.008)
    v,f,_,_=marching_cubes(d.astype(np.float32),0.,spacing=(r,)*3); _hand[kind]=(v+[X[0],Y[0],Z[0]],f[:,::-1]); return _hand[kind]
def hand_xf(P,k): # 右手原样，左手镜像 x
    R=P.Rhand[k]@np.diag([1. if k==0 else -1.,1,1])*1.10; return np.c_[R,P.wri[k]]
# ------- 布 -------
@nb.njit(fastmath=True)
def cloth_step(x,v,w,ci,cj,cl,ck,tri,area,pin,pa,pb,caps0,caps1,cr,nsub,dt,wind0,gust,t0,damp,drag,tether,tpin,ground,iters,fric,puff,cen):
    n=len(x); xp=np.empty_like(x)
    f=np.empty_like(x); wd=wind0/(np.sqrt((wind0**2).sum())+1e-6)
    for s in range(nsub):
        t=t0+s*dt; al=(s+1)/nsub; f[:]=0
        for k in range(len(tri)):
            a,b,c=tri[k]; e1=x[b]-x[a];e2=x[c]-x[a]; nx=e1[1]*e2[2]-e1[2]*e2[1];ny=e1[2]*e2[0]-e1[0]*e2[2];nz=e1[0]*e2[1]-e1[1]*e2[0]; l=np.sqrt(nx*nx+ny*ny+nz*nz)+1e-12; nx/=l;ny/=l;nz/=l
            px=(x[a,0]+x[b,0]+x[c,0])/3;py=(x[a,1]+x[b,1]+x[c,1])/3;pz=(x[a,2]+x[b,2]+x[c,2])/3
            ph=(px*wd[0]+py*wd[1]+pz*wd[2])
            g1=np.sin(9.5*ph-15.*t+1.3*pz)+.6*np.sin(17.*ph-24.*t+2.1*px+1.)+.5*np.sin(3.1*t+1.7*pz); g2=np.sin(8.3*ph-13.*t+2.+2.*pz)+.6*np.sin(15.*ph-22.*t+1.9*py)+.5*np.sin(2.3*t+1.1*px)
            ux=wind0[0]+gust[0]*g1-(v[a,0]+v[b,0]+v[c,0])/3;uy=wind0[1]+gust[1]*g2-(v[a,1]+v[b,1]+v[c,1])/3;uz=wind0[2]+gust[2]*g1-(v[a,2]+v[b,2]+v[c,2])/3
            if puff>0: rx_=px-cen[0];ry_=py-cen[1];rr=np.sqrt(rx_*rx_+ry_*ry_)+.05;h_=min(1.,max(0.,(cen[2]-pz)*1.6));ux+=puff*rx_/rr*h_;uy+=puff*ry_/rr*h_
            q=(ux*nx+uy*ny+uz*nz); sp=np.sqrt(ux*ux+uy*uy+uz*uz); q=q*drag*l*.5*(.5+.18*sp)/3
            for i in(a,b,c): f[i,0]+=q*nx+ux*drag*l*.008;f[i,1]+=q*ny+uy*drag*l*.008;f[i,2]+=q*nz+uz*drag*l*.008
        for i in range(n):
            if w[i]==0: continue
            m=w[i]
            for a in range(3):
                v[i,a]+=dt*(f[i,a]*m-(9.81 if a==2 else 0)); v[i,a]*=damp
                xp[i,a]=x[i,a]; x[i,a]+=v[i,a]*dt
        for k in range(len(pin)):
            i=pin[k]
            for a in range(3): xp[i,a]=x[i,a]; x[i,a]=pa[k,a]+(pb[k,a]-pa[k,a])*al
        for it in range(iters):
            for k in range(len(ci)):
                i=ci[k];j=cj[k];ws=w[i]+w[j]
                if ws==0: continue
                d0=x[i,0]-x[j,0];d1=x[i,1]-x[j,1];d2=x[i,2]-x[j,2];L=np.sqrt(d0*d0+d1*d1+d2*d2)+1e-12
                if ck[k]<0 and L<cl[k]: # 只抗拉不抗压
                    continue
                C=(L-cl[k])/(ws+abs(ck[k])/(dt*dt))/L
                x[i,0]-=w[i]*C*d0;x[i,1]-=w[i]*C*d1;x[i,2]-=w[i]*C*d2;x[j,0]+=w[j]*C*d0;x[j,1]+=w[j]*C*d1;x[j,2]+=w[j]*C*d2
            for i in range(n):
                if w[i]==0: continue
                if tether[i]>0:
                    p=tpin[i];d0=x[i,0]-x[p,0];d1=x[i,1]-x[p,1];d2=x[i,2]-x[p,2];L=np.sqrt(d0*d0+d1*d1+d2*d2)
                    if L>tether[i]: q=tether[i]/L;x[i,0]=x[p,0]+d0*q;x[i,1]=x[p,1]+d1*q;x[i,2]=x[p,2]+d2*q
                for c in range(len(caps0)):
                    ax=caps0[c,0]+(caps1[c,0]-caps0[c,0])*al;ay=caps0[c,1]+(caps1[c,1]-caps0[c,1])*al;az=caps0[c,2]+(caps1[c,2]-caps0[c,2])*al
                    bx=caps0[c,3]+(caps1[c,3]-caps0[c,3])*al-ax;by=caps0[c,4]+(caps1[c,4]-caps0[c,4])*al-ay;bz=caps0[c,5]+(caps1[c,5]-caps0[c,5])*al-az
                    h=((x[i,0]-ax)*bx+(x[i,1]-ay)*by+(x[i,2]-az)*bz)/(bx*bx+by*by+bz*bz+1e-12); h=min(1.,max(0.,h)); r=cr[c,0]+(cr[c,1]-cr[c,0])*h
                    d0=x[i,0]-ax-h*bx;d1=x[i,1]-ay-h*by;d2=x[i,2]-az-h*bz;L=np.sqrt(d0*d0+d1*d1+d2*d2)+1e-9
                    if L<r:
                        q=(r-L)/L;x[i,0]+=d0*q;x[i,1]+=d1*q;x[i,2]+=d2*q
                        for a in range(3): xp[i,a]+=(x[i,a]-xp[i,a])*fric
                if x[i,2]<ground: x[i,2]=ground
        for i in range(n):
            for a in range(3): v[i,a]=(x[i,a]-xp[i,a])/dt
            sp=np.sqrt(v[i,0]**2+v[i,1]**2+v[i,2]**2)
            if sp>14.:
                for a in range(3): v[i,a]*=14./sp
class Cloth:
    def __init__(s,X,grids,extra=(),comp=(1e-7,4e-6,5e-4),bend_far=None,mass=.45,w_edge=None):
        """X 静止形状；grids 列表，每个是 (m,n) 的点号表，第 0 行固定"""
        s.x=X.copy(); s.v=np.zeros_like(X); I=[];J=[];K=[];T=[]
        def ed(a,b,k): I.append(a.ravel());J.append(b.ravel());K.append(np.full(a.size,k))
        for g in grids:
            ed(g[1:],g[:-1],comp[0]);ed(g[:,1:],g[:,:-1],comp[0]);ed(g[1:,1:],g[:-1,:-1],comp[1]);ed(g[1:,:-1],g[:-1,1:],comp[1]);ed(g[2:],g[:-2],comp[2]);ed(g[:,2:],g[:,:-2],comp[2]); 
            if g.shape[1]>8: ed(g[:,4:],g[:,:-4],comp[2]*3); ed(g[4:],g[:-4],comp[2]*3)
            a,b,c,d=g[:-1,:-1].ravel(),g[:-1,1:].ravel(),g[1:,1:].ravel(),g[1:,:-1].ravel(); T+=[np.stack([a,b,c],1),np.stack([a,c,d],1)]
        s.i=np.concatenate(I);s.j=np.concatenate(J);s.k=np.concatenate(K);s.l=np.linalg.norm(X[s.i]-X[s.j],axis=1)
        for a,b in extra: s.i=np.append(s.i,a);s.j=np.append(s.j,b);s.k=np.append(s.k,1e-8);s.l=np.append(s.l,0.)
        o=np.random.default_rng(0).permutation(len(s.i)); s.i,s.j,s.k,s.l=s.i[o],s.j[o],s.k[o],s.l[o]
        s.tri=np.concatenate(T); n=len(X); A=np.zeros(n); e=np.linalg.norm(np.cross(X[s.tri[:,1]]-X[s.tri[:,0]],X[s.tri[:,2]]-X[s.tri[:,0]]),axis=1)/2
        for c in range(3): np.add.at(A,s.tri[:,c],e/3)
        s.w=1/(A*mass+1e-9); s.pin=np.concatenate([g[0] for g in grids]); s.w[s.pin]=0; s.tp=np.zeros(n,int);s.th=np.zeros(n)
        for g in grids:
            L=np.cumsum(np.linalg.norm(np.diff(X[g],axis=0),axis=2),axis=0); s.tp[g[1:]]=g[0][None]; s.th[g[1:]]=L*1.02
        s.grids=grids; s.area=A
    def step(s,pa,pb,c0,c1,cr,t,wind,gust,nsub=22,fps=24.,damp=.9985,drag=1.2,iters=2,ground=.012,fric=.25,puff=0.,cen=(0,0,0)):
        cloth_step(s.x,s.v,s.w,s.i,s.j,s.l,s.k,s.tri,s.area,s.pin,pa,pb,c0,c1,cr,nsub,1/fps/nsub,np.array(wind,float),np.array(gust,float),t,damp,drag,s.th,s.tp,ground,iters,fric,puff,np.array(cen,float))
def skirt_new(P,nu=150,nv=52,L=.78,flare=1.35,vent=.34):
    """风衣下摆：左右两片，前面敞口，后面开衩"""
    D=np.radians; X=[];G=[];ex=[];k=0; n2=nu//2+1
    for s in(1,-1):
        th=np.linspace(D(4),D(180),n2)*s; g=np.zeros((nv,n2),int)
        for i in range(nv):
            u=i/(nv-1); r=1+flare*u*(.85+.15*u); q=np.stack([np.sin(th)*.160*r,np.cos(th)*.120*r-.03*u,np.full(n2,-.02-L*np.sqrt(max(0,1-(flare*.14*u)**2*0))*u)],1); X.append(P.waist+q@P.Rm.T); g[i]=np.arange(n2)+k; k+=n2
        G.append(g)
    X=np.concatenate(X); cut=int(vent*nv)
    for i in range(1,cut): ex.append((G[0][i,-1],G[1][i,-1]))
    c=Cloth(X,G,ex,mass=.95); c.nu=n2; return c
def skirt_pins(P,nu=76):
    D=np.radians; o=[]
    for s in(1,-1): th=np.linspace(D(4),D(180),nu)*s; o.append(P.waist+np.stack([np.sin(th)*.160,np.cos(th)*.120,np.full(nu,-.02)],1)@P.Rm.T)
    return np.concatenate(o)
def caps_of(P,coat=True):
    c=[];r=[]
    for k in(0,1):
        h,kn,an=P.hip[k],P.knee[k],P.ank[k]; c+=[np.r_[h,kn],np.r_[kn,an],np.r_[an+P.Rf[k]@A3(0,-.03,-.05),an+P.Rf[k]@A3(0,.13,-.06)]]; r+=[(.112,.080),(.080,.078),(.055,.05)]
    c.append(np.r_[P.pp+P.Rp@A3(-.06,0,.02),P.pp+P.Rp@A3(.06,0,.02)]); r.append((.118,.118)); c.append(np.r_[P.waist,P.waist+P.Rm@A3(0,0,.17)+P.Rc@A3(0,0,.14)]); r.append((.125,.155))
    c.append(np.r_[P.waist+P.Rm@A3(0,0,.17)+P.Rc@A3(-.13,0,.19),P.waist+P.Rm@A3(0,0,.17)+P.Rc@A3(.13,0,.19)]); r.append((.10,.10)); c.append(np.r_[P.neck,P.head+P.Rh@A3(0,-.01,.05)]); r.append((.085,.11))
    for k in(0,1): c+=[np.r_[P.sho[k],P.elb[k]],np.r_[P.elb[k],P.wri[k]]]; r+=[(.085,.070),(.068,.065)]
    return np.array(c),np.array(r,float)
def scarf_root(P,n,side=-1,which=0):
    c,R=torso_at(P,.49); a=np.linspace(-1,1,n); base=A3(side*.050,-.088,.030) if which==0 else A3(side*-.02,-.095,.020); ax=norm(A3(.55*side,.10,.75)) if which==0 else norm(A3(.8*side,-.1,.6)); w=.040
    zig=.010*np.where(np.arange(n)%2==0,1,-1); return c+(base+np.outer(a*w,ax)+np.outer(zig,[side*.3,-.9,0]))@R.T
def scarf_new(P,L=1.45,W=.23,nv=84,nu=13,side=-1,which=0,dirv=(-.5,-.8,.1)):
    r=scarf_root(P,nu,side,which); d=norm(dirv); X=[]; ax=norm(np.cross(d,[0,0,1.])); ax=norm(np.cross(ax,d)); c=r.mean(0)
    for i in range(nv):
        u=i/(nv-1); q=np.linspace(-.5,.5,nu)*W; k=sm(u*6); X.append(r*(1-k)+(c+np.outer(q,ax))*k+d*L*u)
    X=np.concatenate(X); g=np.arange(nv*nu).reshape(nv,nu); c=Cloth(X,[g],mass=.26,comp=(1e-7,6e-6,3e-3)); 
    # 静止长度按平铺算
    P0=np.stack([np.tile(np.linspace(-.5,.5,nu)*W,nv),np.repeat(np.arange(nv)/(nv-1)*L,nu),np.zeros(nv*nu)],1); c.l=np.linalg.norm(P0[c.i]-P0[c.j],axis=1); c.th=np.where(c.th>0,np.repeat(np.arange(nv)/(nv-1)*L,nu)*1.02+.02,0); c.nu=nu; return c
def cloth_mesh(c,up=3,thick=.004,mats=(0,1,0)):
    """布网格平滑加密，缝成有厚度的片：外面一种材质，里子一种"""
    from scipy.ndimage import zoom
    V=[];T=[];M=[];k=0
    for gi,g in enumerate(c.grids):
        X=c.x[g]; m,n=g.shape; f=np.stack([zoom(X[...,a],((m*up-up+1)/m,(n*up-up+1)/n),order=3,mode='nearest',grid_mode=False) for a in range(3)],-1); f[0]=np.stack([np.interp(np.linspace(0,n-1,f.shape[1]),np.arange(n),X[0,:,a]) for a in range(3)],1)
        du=np.gradient(f,axis=1);dv=np.gradient(f,axis=0); N=np.cross(du,dv); N/=np.linalg.norm(N,axis=2)[...,None]+1e-9; s=1 if gi==0 else -1; N=N*s*c.osign if hasattr(c,'osign') else N*s
        o=f+N*thick/2;i=f-N*thick/2; mm,nn=f.shape[:2]; a,b=(o,i); v,t=slab(a,b); K=2*(mm-1)*(nn-1); mt=np.concatenate([np.full(K,mats[0]),np.full(K,mats[1]),np.full(len(t)-2*K,mats[2])]); V.append(v);T.append(t+k);M.append(mt);k+=len(v)
    return np.concatenate(V),np.concatenate(T),np.concatenate(M)
