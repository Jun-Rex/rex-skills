"""场1 开场 1.1–3.1：微距红秒针往回走一格；街上空雨停住，然后往天上飞，镜头俯冲到水洼边，靴子正落下来。"""
from crowd import *
from gears import gear
from beats import B, 帧, 拍于, 秒, 拍秒
import cv2
范围=(帧(B(1,1)),帧(B(3,1)))
切=帧(B(2,1)); 二=B(2,1); 飞=B(2,3); 落=B(3,1)
cl=lambda x,a=0.,b=1.:np.clip(x,a,b)
sm5=lambda x:(lambda q:q*q*q*(q*(q*6-15)+10))(cl(x))
def 震(x,w=17.,k=3.6): # 到位带余震：0 起，几帧冲过头，再抖着停下（x 以拍计）
    x=np.maximum(x,0.); return 1-np.exp(-k*x)*np.cos(w*x)
def 环(r0,r1,z0,z1,n=160,bev=.0): # 平放的圆环，外沿内沿带倒角
    a=np.arange(n)*2*np.pi/n; c,s=np.cos(a),np.sin(a); pr=[(r0,z0),(r1,z0),(r1,z1-bev),(r1-bev,z1),(r0+bev,z1),(r0,z1-bev)]; V=np.concatenate([np.c_[r*c,r*s,np.full(n,z)] for r,z in pr]); T=[]; i=np.arange(n);j=(i+1)%n;m=len(pr)
    for k in range(m): p=k*n;q=((k+1)%m)*n; T+=[np.stack([p+i,p+j,q+j],1),np.stack([p+i,q+j,q+i],1)]
    return V,np.concatenate(T)
def 针身(): # 菱形截面的长针：顶脊两侧一明一暗，下沿一道倒角。返回 (红面, 亮棱)
    ys=np.array([-2.9,-1.2,-.62,.0,.62,1.4,6.,9.4,10.25]); w=np.array([.15,.17,.30,.34,.30,.20,.13,.075,.008]); V=[];T=[]
    for y,q in zip(ys,w): V+=[(-q,y,.0),(-q,y,.10),(0,y,.10+q*.38),(q,y,.10),(q,y,.0)]
    for i in range(len(ys)-1):
        for j in range(5): a=i*5+j;b=i*5+(j+1)%5; T+=[(a,b+5,b),(a,a+5,b+5)]
    n=(len(ys)-1)*5; T+=[(0,1,2),(0,2,3),(0,3,4),(n,n+2,n+1),(n,n+3,n+2),(n,n+4,n+3)]; red=(np.array(V,float),np.array(T))
    red=merge([red,环(.50,.78,-.02,.24,96,.07),]) ; o=red[0].copy(); k=len(ys)*5; red[0][k:,1]-=3.62   # 尾部配重圆环
    red=merge([red,环(.30,.62,.0,.30,96,.06)])                                                       # 轴套
    e=[]; 
    for sg in(-1,1): e.append(tube([(sg*(q+.004),y,.10) for y,q in zip(ys,w)],.011,4))
    e.append(tube([(0,y,.10+q*.38+.002) for y,q in zip(ys[4:],w[4:])],.009,4))
    a=np.linspace(0,2*np.pi,96,endpoint=False)
    for R,cy,z in((.775,-3.62,.18),(.505,-3.62,.18),(.615,0,.25)): e.append(tube([(R*np.cos(x),cy+R*np.sin(x),z) for x in a],.010,4,True))
    return red,merge(e)
π=np.pi
人群=[(1.75,3.6,0,π),(-2.1,4.8,1,.2),(3.1,6.2,2,π+.2),(-3.6,7.6,1,π),(1.0,10,2,π),(-1.3,12.5,1,0),(2.5,14.5,2,π),(-4.5,13,1,π),(4.7,11.5,0,0),(-2.7,18,0,π),(1.6,20,2,0),(4.1,23,2,π),(-.6,27,1,π),(-4.7,25,2,0),(3.1,31,0,π),(-6.2,9,0,π),(6.3,17,1,π),(-5.9,20,2,0),(.6,36,0,π),(-2.6,34,1,0),(5.6,34,2,π)]
class 镜:
    def __init__(s,线程=1):
        s.n=线程; s._微距(); s._街()
    # ================= 一、微距
    def _微距(s):
        S=s.A=Scene(s.n); R=np.random.default_rng(11)
        S.mat('red',REDK,red=1,ex={10:.74,11:-.38,12:.55,13:.44,14:.0}); S.mat('edge',EMIT,tones=(0,0,0,.97))
        S.mat('face',tones=(.0,.030,.075,.30),ths=(.10,.42,.75)); S.mat('groove',tones=(.0,.05,.30,.95),ths=(.12,.42,.66)); S.mat('steel',tones=(.0,.14,.62,.97),ths=(.10,.28,.46)); S.mat('tick',tones=(.03,.45,.80,.97),ths=(.05,.2,.35)); S.mat('gear',tones=(.0,.06,.24,.82),ths=(.08,.35,.56)); S.mat('dust',INVERT,ex={4:.6,5:.9,6:9.})
        a,b=针身(); s.red,s.edge=S.mesh(*a,crease=20),S.mesh(*b,crease=60)
        # 表盘：外圈是实的，里头镂空，看得见底下的齿轮
        s.face=S.mesh(*merge([环(6.4,13.5,-.5,-.42,256,.05),环(5.95,6.22,-.62,-.30,256,.05),环(1.15,1.75,-.62,-.34,160,.06)]+[tf(xf(((1.7+6.2)/2*np.cos(q),(1.7+6.2)/2*np.sin(q),-.52),(4.6,.34,.16),rz(q)),box()) for q in np.radians([20,140,260])]),crease=25)
        s.gro=S.mesh(*merge([环(r,r+.022,-.43,-.395,256,.006) for r in np.arange(6.75,8.3,.155)]+[环(r,r+.03,-.43,-.385,256,.01) for r in(10.55,10.68,12.2)]+[环(r,r+.018,.28,.325,96,.006) for r in(.36,.41,.46,.51,.56)]),crease=25)
        T=[]
        for i in range(60):
            q=2*np.pi*i/60; big=i%5==0; r0,r1,w=(8.75,10.4,.23) if big else (9.55,10.4,.075); T.append(tf(np.c_[rz(q),rz(q)@A3((r0+r1)/2,0,-.36)],tf(xf(scale=(r1-r0,w,.13)),box())))
            if not big or 1: T.append(tf(np.c_[rz(q),rz(q)@A3(11.3,0,-.38)],tf(xf(scale=(.9 if big else .30,.04,.07)),box())))
            for k in range(1,5): u=q+2*np.pi/300*k; T.append(tf(np.c_[rz(u),rz(u)@A3(10.24,0,-.38)],tf(xf(scale=(.30,.022,.06)),box())))
        s.tick=S.mesh(*merge(T),crease=20)
        # 针轴螺丝：圆帽、一字槽、垫圈
        sc=[环(.001,.27,.28,.44,64,.05)]; s.screw=S.mesh(*merge(sc),crease=25); s.box=S.mesh(*box())
        s.g=[S.mesh(*cache('场1轮%d'%i,lambda N=N,i=i:gear(1,N,.16,rim=.8,spokes=5,seed=i)),crease=30) for i,N in enumerate((40,24,60))]
        s.oct=S.mesh(*octa())
        n=s.nd=3200; q=R.uniform(0,2*np.pi,n); rr=np.where(R.random(n)<.65,R.uniform(.3,9.8,n),R.uniform(6,11,n)); near=R.random(n)<.65
        s.dq=np.where(near,s.角(3.)+np.pi/2+R.normal(0,.05,n),q); s.dr=rr; s.dv=np.c_[R.normal(0,1.3,n),R.normal(0,1.3,n),np.abs(R.normal(0,2.1,n))+.3]; s.ds=.005+.017*R.random(n)**3; s.dk=R.uniform(2.2,4.5,n)
        s.hang=np.c_[R.uniform(-9,9,260),R.uniform(-6,11,260),R.uniform(.4,5,260)]; s.hs=R.uniform(.005,.014,260)
    def 角(s,b): # 俯看顺时针是往前。1.1 先跳一格亮相，1.3 往前弹半格，1.4 猛地往回一格半
        st=np.radians(6); f=lambda x,**k:震(x,**k) if x>0 else 0.
        return np.radians(-38)+st*.35*(1-f(b+.0,w=20,k=6))-st*.5*f(b-2,w=22,k=6)+st*1.65*f(b-3,w=20,k=5.2)
    def _残影(s,b,a): # 猛退那几帧，扫过的扇面里留几道白色速度线
        if not 3<b<3.5: return
        for d in(.03,.06,.09,.12):
            q=s.角(b-d) if b-d>3 else s.角(3.)
            if abs(q-a)>.022: S=s.A; S.inst(s.edge,np.c_[rz(q),A3(0,0,-.05)],'edge',vis=1,lmask=0)
    def _画一(s,f,w,h,s0,s1):
        S=s.A; b=拍于(f); S.clear(); a=s.角(b); M=np.c_[rz(a),A3(0,0,0)]
        S.inst(s.red,M,'red',lmask=1); S.inst(s.edge,M,'edge',vis=1); s._残影(b,a); S.inst(s.face,None,'face'); S.inst(s.gro,None,'groove'); S.inst(s.tick,None,'tick'); S.inst(s.screw,M,'steel')
        S.inst(s.box,np.c_[rz(a+.7)*[.50,.055,.05],A3(0,0,.435)],'gear')
        back=sum(震(b-k,14,5) for k in range(4) if b>k) # 底下的轮子每拍一格，1.4 起反着咬
        g=2*np.pi/40*(back if b<3 else 3*1.-2.2*震(b-3,14,4))
        for m,p,r,q,c in((0,(2.6,2.4,-2.2),3.6,g,'gear'),(1,(-2.55,3.3,-2.0),2.05,-g*40/24+.1,'gear'),(2,(-1.5,-3.6,-3.0),4.4,-g*40/60,'gear'),(1,(5.4,-1.5,-2.6),1.9,-g*40/24,'gear')): S.inst(s.g[m],np.c_[rz(q)*r,A3(*p)],c)
        # 细尘：一直悬着几粒，1.4 被震得腾起来
        t=max(0.,b-3)*拍秒; n=s.nd
        X=np.zeros((260,3,4)); 
        for i in range(3): X[:,i,i]=s.hs*2
        X[:,:,3]=s.hang+A3(.12,.05,.06)*b; S.inst(s.oct,X,'dust',lift=.75,lmask=0,vis=4)
        if t>0:
            p=np.c_[s.dr*np.cos(s.dq),s.dr*np.sin(s.dq),np.full(n,-.35)]+s.dv*((1-np.exp(-s.dk*t))/s.dk)[:,None]*2.2; rad=p*[1,1,0]; p+=rad*(.05*(1-np.exp(-5*t)))
            X=np.zeros((n,3,4)); 
            for i in range(3): X[:,i,i]=s.ds*1.35
            X[:,:,3]=p; S.inst(s.oct,X,'dust',lift=.95*np.exp(-t*.5),lmask=0,vis=4)
        S.lights=[]; S.light('dir',dir=(.80,.34,-.44),I=1.05,rng=14); S.light('dir',dir=(-.55,.62,-.30),I=.75,rim=.35,rng=8)
        S.par.sky[:]=[0,0,0,1]; S.par.fog[:]=[0]*6
        u=b/4; k=sm5((b-2.9)/.25)*.35
        nn,ss=A3(.616,.788,0),A3(.788,-.616,0); o=nn*(-1.5+.9*u)+ss*(3.7-.55*u)+A3(0,0,2.75-.5*u); L=nn*(3.0+.7*u)+ss*(.25-.1*u)+A3(0,0,-.1)
        if b>=3: t=(b-3); e=np.exp(-5.5*t); o=o+A3(.16*np.sin(31*t),.10*np.cos(37*t),.22*np.cos(27*t))*e; L=L+A3(.18*np.cos(33*t),0,.26*np.sin(29*t+1))*e
        fov=46-3*u-4.*(np.exp(-6*(b-3)) if b>=3 else 0); S.camera(o,L,fov,roll=-13+3*u+(1.6*np.exp(-5*(b-3))*np.sin(24*(b-3)) if b>=3 else 0),aspect=w/h)
        o_,cv=S.render(w,h,s0,s1,frame=f,verbose=False)
        # 世界坐标：光从针尾扫到针尖
        P,D=s._射线(S,w,h,o_[...,3]); far=D
        al=P[...,0]*np.cos(np.radians(52))+P[...,1]*np.sin(np.radians(52)); front=-.6+13.5*cl(b/1.05)**1.1 if b>0 else -99; m=cl((front-al)/.35)
        if b<=0: m=m*0
        base=.0 if b<.02 else 1
        o_[...,0]*=m*base; o_[...,1]*=m*base
        # 扫光的前沿更亮一道
        hot=np.exp(-((front-al)/.55)**2)*(b<1.3); o_[...,0]=np.where(o_[...,0]>.002,np.minimum(1,o_[...,0]*(1+3*hot)),o_[...,0])
        s._景深(o_,D,5.6,w)
        return grade(o_,bloom=.07,grain=.02,vig=.55,seed=f)
    def _射线(s,S,w,h,t):
        c=S.cam; x=((np.arange(w)+.5)/w*2-1)[None,:,None]; y=(1-(np.arange(h)+.5)/h*2)[:,None,None]; d=np.array(c.f)+x*np.array(c.r)+y*np.array(c.u); d/=np.linalg.norm(d,axis=2,keepdims=True); t=np.minimum(t,1e3)
        return np.array(c.o)+d*t[...,None],t
    def _景深(s,o,D,foc,w): # 微距的虚：按离焦量在几档模糊里取
        co=np.abs(1/np.maximum(D,.1)-1/foc)*foc; co=cl(co-.30)*21*w/1920; co=cv2.GaussianBlur(co.astype(np.float32),(0,0),3*w/1920+.3); a=o[...,:2].copy(); L=[a]+[cv2.GaussianBlur(a,(0,0),q*w/1920) for q in(3.,7.,15.)]; lv=np.array([0,3.,7.,15.])*w/1920
        res=a.copy()
        for i in range(3): k=cl((co-lv[i])/(lv[i+1]-lv[i]))[...,None]; res=np.where(co[...,None]>=lv[i],L[i]*(1-k)+L[i+1]*k,res)
        o[...,:2]=res
    # ================= 二、街上空
    def _街(s):
        S=s.C=Scene(s.n); s.st=build(S); s.H=None; s.cm,s.um=crowd_meshes(S); s.halo=Halo(S); s.car=[S.mesh(*m,crease=25) for m in car()]
        from shared import 演员,走
        i=dict(tails=((-1,0,1.55),(1,1,.85)))
        s.act=演员(S,'场1',lambda t:走(t,look=0),切,范围[1]+1,lambda t:dict(wind=(-2.6,-3.4,1.6),gust=(2.2,2.0,2.8),swind=(-.8,-1.8,1.0),sgust=(1.4,1.5,1.3),puff=3.5))
        R=np.random.default_rng(21)
        # 远处的雨
        n=s.nr=16000; s.p0=np.c_[R.uniform(-8,8,n),R.uniform(-55,16,n),R.uniform(0,30,n)]; s.rs=R.uniform(.008,.020,n); s.rl=np.sqrt(R.uniform(.35,1,n)); s.r0=R.beta(1.3,2.2,n)*1.1; s.rv=R.uniform(.85,1.2,n)
        # 贴着镜头的大水珠：先在开场机位的画面里排构图，再放回三维
        o,L,fv,_=s.机位(二); fw=norm(L-o); r=norm(np.cross(fw,[0,0,1.])); u=np.cross(r,fw); ty=np.tan(np.radians(fv/2)); D=[]
        for x,y,d,q in((-.60,-.18,.62,.108),(.70,.40,.8,.085),(.30,-.66,.75,.075),(-.17,.62,1.1,.066),(-.90,.66,1.0,.075),(.93,-.35,1.2,.075),(-.36,-.80,1.3,.06),(.10,.14,2.4,.050),(.50,-.12,2.2,.055),(-.30,.22,2.6,.05),(.42,.82,1.9,.05),(-.76,.24,2.2,.05)): D.append(np.r_[o+fw*d+r*x*d*ty*16/9+u*y*d*ty,q])
        for i in range(150): d=R.uniform(1.6,7); x,y=R.uniform(-1.05,1.05),R.uniform(-1.1,1.1); D.append(np.r_[o+fw*d+r*x*d*ty*16/9+u*y*d*ty,R.uniform(.020,.055)])
        for i in range(190): # 俯冲一路上擦过去的
            e=R.uniform(.15,1.); c=s.机位(飞+e*1.9)[0]; q=R.uniform(0,6.28); d=R.uniform(.7,3.2); D.append(np.r_[c+A3(d*np.cos(q),-abs(d*np.sin(q))-.4,-R.uniform(.5,9)),R.uniform(.014,.036)])
        s.D=np.array(D); s.D0=R.uniform(0,.75,len(D)); s.D0[:12]=np.linspace(0,.45,12)[R.permutation(12)]; s.Dv=R.uniform(.85,1.2,len(D)); s.Dj=R.uniform(-.10,.10,(len(D),2))
        im=np.zeros((2048,2048),np.uint8); y,x=np.mgrid[0:2048,0:2048]; X=(x+.5)/2048*40-20;Y=(y+.5)/2048*40-20; im[(np.abs(((Y+.35)%1.05)-.525)<.26)&(np.abs(X)<5.2)&(np.abs(Y+1.5)<7.5)]=255; S.decal(im,-20,-20,20,20)
        # 水珠里倒着的整条街：超广角先拍一张
        s._摆街(二,False); S.camera(o,o+norm(fw+A3(0,0,-.1)),112,aspect=1); e,_=S.render(900,900,2,6,frame=1,verbose=False); s.env=np.clip(e[...,0],0,1).astype(np.float32)
    def 机位(s,b): # 定住时几乎不动；2.3 起一头扎下去，拐平，停在水洼边
        q=(b-二)/2; O0=A3(-1.6,13.5,13.6)+A3(.05,-.07,-.03)*q; L0=A3(.9,-26,10.6)
        O1=A3(-.625,.852,.131); L1=A3(-.025,-.043,.175) # 跟街上那场 3.1 的机位对死，接过去不跳
        k=cl((b-飞)/(落-飞-.05)); e=k**2.3*(1+1.3*(1-k)); e=sm5(k**1.15)*.75+e*.25; ey=sm5(k**1.5)
        o=np.array([O0[0]+(O1[0]-O0[0])*e,O0[1]+(O1[1]-O0[1])*ey,O0[2]+(O1[2]-O0[2])*e]); 
        g=np.sin(np.pi*k)**1.5; d0=norm(L0-O0);d1=norm(L1-O1); d=norm(d0*(1-e)+d1*e+A3(0,.10,-.62)*g); fv=50-10*e+14*g
        return o,o+d*10,fv,-4*(1-e)+7*e-4*g
    def _升(s,b,d0,v): # 正着算是落到终速再停住；倒过来就是从静止被吸上去，越来越快
        t=np.maximum(0,(b-飞-d0))*拍秒; vm=15.*v; a=26.*v; tk=vm/a; return np.where(t<tk,.5*a*t*t,.5*a*tk*tk+vm*(t-tk)),np.minimum(vm,a*t)
    def _摆街(s,b,主=True):
        S=s.C; S.clear(); s.st.put(); s.halo.put((4.,-62,33),18.5)
        if 主: s.act.H.put(np.c_[np.eye(3),A3(0,-落*STEP-.5*STEP,0)])
        for n,(x,y,k,yw) in enumerate(人群): # 跟街上那场 3.1 时的站位一样，人先定住
            put_person(S,s.cm,s.um,k+3*(n%3),(-x,-(y+1.4*np.cos(yw)),0),yw+np.pi,.97+.05*np.sin(n*7),'umb',(.12*np.sin(n*3.1),.12*np.cos(n*5.3)))
        for x,y,yw in((-5.3,-15.8,np.pi),(5.6,-27.2,np.pi),(-5.4,5.6,.05),(5.5,-8.6,.04)):
            for m,k in zip(s.car,('carb','glow','dim')): S.inst(m,np.c_[rz(yw),A3(x,y,0)],k,layer=2,lmask=4)
        S.lights=[]; S.light('point',pos=(4.,-60,33),I=2.3,mask=2|4); S.light('dir',dir=(-.93,-.16,-.34),I=1.08,mask=1,rng=3.); S.light('dir',dir=(.80,.62,-.20),I=1.5,rim=.42,mask=1,rng=3.); S.light('dir',dir=(-.75,.66,-.30),I=1.5,rim=.55,mask=1|4,rng=3.); S.light('dir',dir=(.75,-.2,-.62),I=.55,mask=2,shadow=0)
        S.par.sky[:]=[0,0,0,1]; S.par.fog[:]=[.006,.05,8,.02,0,8]; S.par.t=.4+(max(b,飞))*拍秒; S.par.p[3:6]=[.0,.05,.75]
    def _画二(s,f,w,h,s0,s1):
        S=s.C; b=拍于(f); s.act.到(f); s._摆街(b)
        o,L,fv,ro=s.机位(b); up,v=s._升(b,s.r0,s.rv); X=np.zeros((s.nr,3,4)); p=s.p0.copy(); p[:,2]=(p[:,2]+up)%30; ln=s.rs*2.6+v*.075; th=s.rs*(1-.66*cl(v/7)); d=np.linalg.norm(p-o,axis=1); th=np.maximum(th,d*.00075); ln=np.maximum(ln,th*1.6)
        X[:,0,0]=X[:,1,1]=th; X[:,2,2]=ln; X[:,:,3]=p; ok=(d>1.)&((d<34)|(b<飞+.3))&((np.arange(s.nr)%2==0)|(d<22)|(b<飞+.3)); S.inst(s.oct_() ,X[ok],'rain',lift=s.rl[ok],layer=7,lmask=0,vis=4)
        S.camera(o,L,fv,roll=ro,aspect=w/h); s1=s1 if b<飞+.3 else max(s0,int(s1*.6)); O,cv=S.render(w,h,s0,s1,frame=f,verbose=False); s._水珠(O,b,w,h); return grade(O,bloom=.05,grain=.02,vig=.4,seed=f)
    def oct_(s): return s.st.oct
    def _水珠(s,O,b,w,h): # 一颗颗按透镜算：里头是上下颠倒的街，外圈黑，边上一道白
        c=s.C.cam; o,fw,r,u=(np.array(q) for q in(c.o,c.f,c.r,c.u)); up,v=s._升(b,s.D0,s.Dv); P=s.D[:,:3]+np.c_[0*up,0*up,up]-o; z=P@fw; x=P@r/(r@r)/np.maximum(z,1e-3); y=P@u/(u@u)/np.maximum(z,1e-3); ro=np.arctan2(r[2],np.linalg.norm(r)); 
        cz=(s.机位(b)[0][2]-s.机位(b-.08)[0][2])/(.08*拍秒); rel=np.abs(v-cz*.7)*.011; E=s.env; n=E.shape[0]
        for i in np.argsort(-z):
            if z[i]<.42: continue
            R=s.D[i,3]/z[i]/np.linalg.norm(u)*h/2; cx,cy=(x[i]+1)*w/2,(1-y[i])*h/2; k=min(1+rel[i]/s.D[i,3]*.55,3.2); a=R/k**.35; bb=R*k**.8*(.94 if k<1.02 else 1); m=int(max(a,bb))+3
            if R<1.2 or R>h*.55 or cx+m<0 or cx-m>w or cy+m<0 or cy-m>h: continue
            x0,x1,y0,y1=max(0,int(cx-m)),min(w,int(cx+m)+1),max(0,int(cy-m)),min(h,int(cy+m)+1)
            if x1<=x0 or y1<=y0: continue
            Y,X=np.mgrid[y0:y1,x0:x1]; X=X+.5-cx;Y=Y+.5-cy; q=X*np.cos(ro)-Y*np.sin(ro);Y=X*np.sin(ro)+Y*np.cos(ro);X=q; X=X/a;Y=Y/bb
            q=np.sqrt(X*X+Y*Y); al=cl((1-q)*min(a,bb)+.5); g=q/np.sqrt(np.maximum(1.18-q*q,.05))*.40; uu=.5-X/np.maximum(q,1e-4)*g+s.Dj[i,0]*.4; vv=.52-Y/np.maximum(q,1e-4)*g+s.Dj[i,1]*.4
            I=cv2.remap(E,(uu*n).astype(np.float32),(vv*n).astype(np.float32),cv2.INTER_AREA if 0 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
            I=np.where(q>.90,0,I); an=np.arctan2(Y,X); aa=max(2./R,.02)
            I=np.maximum(I,.95*cl((q-.925)/aa)*cl((.985-q)/aa+.5)*((an>-2.9)&(an<-.55)|(an>.5)&(an<1.7)))        # 白亮边，断开成两段弧
            hl=((X+.42)/.17)**2+((Y+.52)/.085)**2; I=np.maximum(I,.97*(hl<1))                                  # 高光窗
            I=np.maximum(I,.012); O[y0:y1,x0:x1,0]=O[y0:y1,x0:x1,0]*(1-al)+I*al; O[y0:y1,x0:x1,1]*=1-al
    def 画(s,f,w=1920,h=1080,s0=4,s1=12): return (s._画一 if f<切 else s._画二)(f,w,h,s0,s1)
