"""第五场 车站：20.1 到 23.1。末班车停着，门开着，他抬脚；秒针往前走了一格；黑。每帧只由帧号算。"""
from street import *
from beats import B, 帧, 秒, 拍于, 拍秒, FPS
from shared import *
范围=(帧(B(20,1)),帧(B(23,1)))
切=帧(B(22,1)); 黑=帧(B(22,3))
CK=A3(2.55,2.2,3.02); CR=.46          # 站台钟：中心、半径，盘面朝 -y
Y0,Y1=5.20,7.95                       # 车的近侧和远侧
DW,FL,DT=.72,.24,2.42                 # 门半宽、车厢地板、门顶
步=B(21,3)
def _s(x): x=np.clip(x,0,1); return x*x*x*(x*(6*x-15)+10)
def 站姿(t):
    """站着，喘气，抬头，移重心，抬右脚停在半空。右脚是 k=0。"""
    b=t/拍秒
    P=Pose(); D=np.radians; q=b-步
    br=np.sin(2*np.pi*b/5.2); lift=_s((b-B(20,3)+.35)/1.3)          # 呼吸；抬头
    shift=_s((q+.55)/1.0)                                          # 重心先走
    peel=_s((q-.0)/.55); sw=_s((q-.32)/1.25); hang=np.clip(q-1.5,0,3)
    # 支撑脚（左）不动；右脚先掀跟再离地往前
    ank=[];Rf=[];toe=[]
    p0=A3(.105,-.05,0); pit=-D(34)*peel; piv=A3(0,BALL,0); a=p0+piv+rx(pit)@A3(0,-BALL,ANK)
    arc=np.sin(np.pi*np.clip(sw,0,1)*.62)/np.sin(np.pi*.62)
    a=a+A3(.012,.50,0)*sw+A3(0,0,.215)*arc+A3(0,.012,-.012)*_s(hang/1.0)
    pit2=pit*(1-sw)+D(9)*sw; ank.append(a);Rf.append(rz(-D(8))@rx(pit2));toe.append(-pit*.9*(1-_s(sw*2.4)))
    ank.append(A3(-.105,.045,ANK));Rf.append(rz(D(9)));toe.append(0.)
    pp=A3(-.004-.072*shift,-.012+.045*shift+.075*sw,.962+.0022*br-.004*shift+.004*sw)
    Rp=euler(D(3)+D(7)*sw,D(2)+D(1.5)*sw,D(2.6)*shift-D(1.0)*sw)
    Rc=euler(-D(2)-D(5)*sw,D(3.0)+D(.9)*br-D(1.5)*lift+D(3.5)*sw,-D(2.4)*shift)
    Rh=euler(D(-6)+D(4)*lift,D(17)-D(21)*lift+D(.6)*br+D(2)*sw,-D(1.)*shift+D(1)*(1-lift))
    sh=.004+.006*br; P.shrug=(sh-.004*shift,sh+.004*shift)
    arms=[('fk',D(1)-D(13)*sw,D(10),D(13)+D(6)*sw,D(22)),('fk',D(-1)+D(12)*sw,D(10),D(15)+D(8)*sw,D(22))]
    assemble(P,Rp,pp,Rc,Rh,ank,Rf,toe,arms); P.t=t; return P
def 风(t):
    b=t/拍秒; q=b-B(20,1); k=1. if q<.15 else float(np.exp(-((q-.15)/1.15)**1.6)); e=k+.012
    return dict(wind=(-3.9*e,-1.7*e,1.35*k),gust=(2.4*k+.05,2.0*k+.05,2.2*k),swind=(-2.2*k,-1.6*k,.9*k),sgust=(1.5*k+.03,1.4*k+.03,1.0*k),puff=2.6*k)
def 秒针角(b):
    """顺时针度数。前面一直想走走不动，22.2 走一格。"""
    a0=-24.
    q=b-B(22,2)+.045   # 拍点那一帧已经动了
    if q>=0: return a0+6*(1-np.exp(-q*9.)*np.cos(q*34.)) 
    p=b%1.0 if b<B(22,1) else (b*2)%1.0; amp=.5 if b<B(22,1) else 1.55
    return a0+amp*np.exp(-p*4.2)*np.sin(p*30.)
def 盘(r0,r1,a0=0,a1=2*np.pi,n=96): # 朝 -y 的平环
    a=np.linspace(a0,a1,n);V=np.concatenate([np.c_[r0*np.sin(a),0*a,r0*np.cos(a)],np.c_[r1*np.sin(a),0*a,r1*np.cos(a)]]);i=np.arange(n-1);return V,np.concatenate([np.stack([i,i+1,n+i+1],1),np.stack([i,n+i+1,n+i],1)])
def 球(n=14,m=9,tip=.0):
    V=[];T=[]
    for i in range(m+1):
        u=np.pi*i/m; 
        for j in range(n): a=2*np.pi*j/n; V.append((np.sin(u)*np.cos(a),np.sin(u)*np.sin(a),np.cos(u)+(tip*max(0,np.cos(u))**3)))
    for i in range(m):
        for j in range(n): a=i*n+j;b=i*n+(j+1)%n; T+=[(a,a+n,b+n),(a,b+n,b)]
    return np.array(V),np.array(T)
class 镜:
    def __init__(s,线程=1):
        S=s.S=Scene(线程); m=S.mat
        m('glow',EMIT,tones=(0,0,0,1)); m('lit',EMIT,tones=(0,0,0,.96)); m('lit2',EMIT,tones=(0,0,0,.72)); m('dim',EMIT,tones=(0,0,0,.30)); m('flo',EMIT,tones=(0,0,0,.42)); m('dimmer',EMIT,tones=(0,0,0,.13))
        m('ink',tones=(0,0,0,.0)); m('body',tones=(.0,.055,.13,.50),ths=(.02,.34,.80)); m('trim',tones=(.03,.16,.42,.95),ths=(.02,.25,.52)); m('iron',tones=(.0,.05,.20,.92),ths=(.03,.28,.55)); m('far',tones=(.012,.02,.035,.08),ths=(.02,.5,.95))
        m('rain',INVERT,ex={4:.9,5:.92,6:.30}); m('drop',tones=(.02,.05,.55,1.),ths=(.12,.62,.80)); m('sec',REDK,red=1,ex={10:0,11:-1,12:0,13:-2,14:0})
        m('ground',WET,tones=(.0,.03,.10,.97),ths=(.02,.10,.24),ex={10:.60,11:.055,12:.0035,13:.72,14:1.0,15:0,16:.60,17:.007,18:.97,19:.30,20:.55,21:0,22:.34})
        s.bx=S.mesh(*box()); s.cy=S.mesh(*cyl(20),crease=40); s.sp=S.mesh(*球(),crease=80); s.dr=S.mesh(*球(16,12,.5),crease=80); s.G={}; s.M=[]
        s.车(); s.站(); s.钟(); s.雨()
        s.A={k:np.array(v) for k,v in s.G.items()}
        # 安全线：一条实线加一排盲道点
        w=2048; im=np.zeros((w,w),np.uint8); x,y=np.meshgrid((np.arange(w)+.5)/w*24-14,(np.arange(w)+.5)/w*24-14); im[(y>4.02)&(y<4.17)]=255; im[(y>4.36)&(y<4.76)&((x%.115)<.06)&((y%.115)<.06)]=255; S.decal(im,-14,-14,10,10)
        s.演=演员(S,'场5站',站姿,范围[0],切,风,养=2.5,init=dict(dirv=(-.9,-.3,.0)),ink=(.35,-.62,.70)); m('hair',tones=(.0,.05,.30,.96),ths=(.06,.42,.66))
    def a(s,mat,c,z,r=None,vis=3,g=None): s.G.setdefault((g or 'bx',mat,vis),[]).append(xf(c,z,r))
    def 车(s):
        a=s.a; XL,XR=-8.2,9.; W=[]  # 窗：中心 x、宽
        x=1.75
        while x<XR-.6: W.append((x,1.02)); x+=1.36
        x=-1.75
        while x>XL+.5: W.append((x,1.02)); x-=1.36
        z0,z1,zt=1.26,2.12,2.86
        for sgn,yy in((1,Y0),(-1,Y1)):
            d=.09; yc=yy+sgn*d/2; near=sgn==1
            # 腰线以下、窗间柱、窗上
            seg=[(XL,-DW),(DW,XR)] if near else [(XL,XR)]
            for l,r in seg: a('body',((l+r)/2,yc,(z0-.75)/2),(r-l,d,z0+.75)); a('body',((l+r)/2,yc,(z1+zt)/2),(r-l,d,zt-z1))
            if near: a('body',(0,yc,(DT+zt)/2),(2*DW,d,zt-DT)); a('body',(0,yc,(FL-.75)/2),(2*DW,d,FL+.75)); a('trim',(0,yy-.16,FL-.10),(1.5,.30,.05)); a('iron',(0,yy-.05,FL-.26),(1.6,.08,.26))
            E=sorted([(c-w/2,c+w/2) for c,w in W]+([(-DW,DW)] if near else [])); p=XL
            for l,r in E+[(XR,XR)]:
                if l>p: a('body',((p+l)/2,yc,(z0+z1)/2),(l-p,d,z1-z0))
                p=r
            if not near: a('body',(0,yc,1.6),(2*DW,d,1.2))
        yy=Y0
        for c,w in W: # 窗框、窗梃、窗里的灯光
            for q in(-1,1): a('trim',(c+q*(w/2+.012),yy-.012,(z0+z1)/2),(.035,.05,z1-z0+.05))
            a('trim',(c,yy-.03,z0-.012),(w+.12,.10,.035)); a('trim',(c,yy-.015,z1+.012),(w+.05,.05,.03)); a('ink',(c,yy+.03,z0+.60),(w,.04,.035))
        for l,r in((XL,-DW-.06),(DW+.06,XR)): # 腰线、铆钉
            for z,h in((1.12,.035),(.42,.03),(2.28,.03),(2.74,.05)): a('trim',((l+r)/2,yy-.02,z),(r-l,.05,h))
            n=int((r-l)/.16); X=l+.08+np.arange(n)*.16
            for z in(1.055,.50,2.35): 
                for q in X: a('trim',(q,yy-.004,z),(.017,.017,.017),g='sp')
            for q in np.arange(l+.68,r,1.36):
                a('ink',(q,yy-.003,.78),(.012,.012,.56))
                for z in np.arange(.58,1.05,.095): a('trim',(q+.04,yy-.002,z),(.013,.013,.013),g='sp')
        # 车底：大梁、箱子、轮
        a('ink',((XL+XR)/2,(Y0+Y1)/2,-.55),(XR-XL,2.3,.8)); 
        for q in(-6.4,-4.6,5.2,7.): a('iron',(q,Y0+.45,-.62),(.86,.86,.14),rx(np.pi/2),g='cy')
        # 圆角车头（左端），窗里有光，两盏头灯
        n=17; u=np.linspace(-np.pi/2,np.pi/2,n); ex=.62; hx=XL-1.25*np.sign(np.cos(u))*np.abs(np.cos(u))**ex; hy=(Y0+Y1)/2+(Y1-Y0)/2*np.sign(np.sin(u))*np.abs(np.sin(u))**ex; P=np.c_[hx,hy]
        def wall(z0,z1,o=0.,k=slice(None)):
            p=P[k]; c=np.array([XL,(Y0+Y1)/2]); q=c+(p-c)*(1+o); m=len(q); V=np.concatenate([np.c_[q,np.full(m,z0)],np.c_[q,np.full(m,z1)]]); i=np.arange(m-1); return V,np.concatenate([np.stack([i,i+1,m+i+1],1),np.stack([i,m+i+1,m+i],1)])
        S=s.S; s.M+=[(S.mesh(*wall(-.75,2.86),crease=25),'body',3)]
        for z,h in((1.10,.035),(.42,.03),(2.26,.03),(2.72,.05)): s.M.append((S.mesh(*wall(z,z+h,.018),crease=25),'trim',1))
        for i,j in((1,5),(5,8),(8,11),(11,15)): s.M.append((S.mesh(*wall(1.28,2.10,.012,slice(i,j)),crease=25),'lit2',1))
        for i in(1,5,8,10): s.M.append((S.mesh(*tube([(XL+(P[i,0]-XL)*1.02,(Y0+Y1)/2+(P[i,1]-(Y0+Y1)/2)*1.02,z) for z in(1.24,2.14)],.03,6),crease=30),'iron',1))
        for q in(-.62,.62): a('glow',(XL-1.27,(Y0+Y1)/2+q,.78),(.13,.13,.13),g='sp',vis=1); a('trim',(XL-1.24,(Y0+Y1)/2+q,.78),(.12,.17,.17),g='sp')
        # 弧顶加气楼
        th=np.linspace(0,np.pi,19); yc=(Y0+Y1)/2; hw=(Y1-Y0)/2+.07; pr=np.c_[yc-hw*np.cos(th),2.84+.40*np.sin(th)]; 
        def roof(pr,x0,x1,cap=1.0):
            V=[];xs=[x0-cap,x0-cap*.93,x0-cap*.7,x0-cap*.3,x0,x1]; ks=[.0,.45,.78,.96,1,1]; c=np.array([yc,pr[:,1].min()])
            for x,k in zip(xs,ks): q=c+(pr-c)*[k,.35+.65*k] if k>0 else c+(pr-c)*[.0,.3]; V.append(np.c_[np.full(len(q),x),q])
            m=len(pr);V=np.concatenate(V);T=[]
            for i in range(len(xs)-1):
                j=np.arange(m-1)+i*m; T+=[np.stack([j,j+1,j+m+1],1),np.stack([j,j+m+1,j+m],1)]
            return V,np.concatenate(T)
        s.M.append((S.mesh(*roof(pr,XL,XR,1.30),crease=30),'body',3)); pr2=np.c_[yc-.62*np.cos(th),3.17+.22*np.sin(th)**.5]; s.M.append((S.mesh(*roof(pr2,XL+.8,XR,.6),crease=30),'body',3))
        a('trim',((XL+XR)/2,Y0-.085,2.86),(XR-XL,.05,.035))
        for q in np.arange(XL+1,XR,1.36): a('dim',(q,yc-.625,3.27),(.7,.02,.10),vis=1)
        # 双折门：四扇，向里折开贴在门边，圆角窗
        for q in(-1,1):
            for k,(dx,an) in enumerate(((.02,78),(.12,-74))):
                r=rz(np.radians(an*q)); c=A3(q*(DW-.04-dx),Y0-.13+.0*k,(FL+DT)/2); a('body',c,(.37,.028,DT-FL-.04),r); a('lit2',c+A3(0,0,.42),(.21,.032,.80),r); a('iron',c+A3(0,0,-.55),(.25,.036,.55),r)
            a('trim',(q*(DW+.035),Y0-.03,(FL+DT)/2),(.07,.09,DT-FL+.06)); a('trim',(q*(DW+.17),Y0-.09,1.25),(.026,.026,.95),None); 
            for z in(.80,1.70): a('trim',(q*(DW+.17),Y0-.05,z),(.026,.10,.026))
        a('trim',(0,Y0-.03,DT+.035),(2*DW+.2,.10,.07)); a('glow',(0,Y0-.10,DT+.17),(.34,.05,.06),vis=1)
        # 车厢里：地板、远墙、长椅、扶手杆、吊环、顶灯
        a('flo',((XL+XR)/2,yc,FL-.03),(XR-XL,2.55,.05),vis=1); a('lit',(-.525,Y1-.125,1.5),(2.65,.02,2.7),vis=1); a('lit2',(XL-.12,yc,1.5),(.02,2.5,2.7),vis=1); a('lit2',((XL+XR)/2,Y1-.11,1.5),(XR-XL,.02,2.7),vis=1); a('lit2',((XL+XR)/2,yc,2.80),(XR-XL,2.6,.02),vis=1)
        for q in(-.55,.55): a('glow',((XL+XR)/2,yc+q,2.70),(XR-XL,.10,.05),vis=1)
        for l,r in((XL+.3,XR-.3),): # 远侧长木椅：条板
            for i in range(4): a('ink',((l+r)/2,Y1-.60+.115*i,FL+.45),(r-l,.085,.03),vis=1)
            for i in range(4): a('ink',((l+r)/2,Y1-.22+.02*i,FL+.56+.105*i),(r-l,.02,.07),vis=1)
            for q in np.arange(l,r+.1,1.02): a('ink',(q,Y1-.40,FL+.24),(.045,.42,.48),vis=1); a('ink',(q,Y1-.42,FL+.68),(.04,.40,.035),vis=1)
        for c,w in W: [a('ink',(c+q*.43,Y1-.16,1.72),(.03,.02,.74),vis=1) for q in(-1,1)]; [a('ink',(c,Y1-.16,1.72+q*.36),(.88,.02,.03),vis=1) for q in(-1,1)]; a('lit2',(c,Y1-.14,1.72),(.84,.01,.70),vis=1)
        for q in(-3.1,-1.02,1.02,3.1,-5.2,5.2): a('ink',(q,yc+.10,(FL+2.75)/2),(.036,.036,2.5),g='cyc',vis=1)
        for yy in(yc-.45,yc+.40): 
            a('ink',((XL+XR)/2,yy,2.36),(XR-XL,.03,.03),vis=1)
            for q in np.arange(XL+.3,XR,.27): a('ink',(q,yy,2.25),(.022,.012,.22),vis=1); a('ink',(q,yy,2.075),(.075,.075,.075),g='ring',vis=1)
        s.ring=S.mesh(*tube([(np.cos(t),0,np.sin(t)) for t in np.linspace(0,2*np.pi,16,endpoint=False)],.17,6,True),crease=60); s.cyc=S.mesh(*tf(xf((0,0,-.5)),cyl(12)),crease=40)
        # 只管挡光的墙：让门里的光切成一条
        for l,r in((-70,-DW),(DW,70)): a('ink',((l+r)/2,Y0+.02,2),(r-l,.04,12),vis=16)
        a('ink',(0,Y0+.02,-1+FL/2),(3,.04,2+FL),vis=16); a('ink',(0,Y0+.02,DT+3),(3,.04,6),vis=16)
    def 站(s):
        a=s.a; S=s.S
        s.M.append((S.mesh(*tf(xf((0,-27.52,-.5),(200,65,1)),box())),'ground',1)); a('trim',(0,4.96,-.06),(120,.10,.13)); a('iron',(0,5.0,-.62),(120,.02,1.0))
        for y in(5.88,7.32): a('trim',(-30,y,-1.0),(60,.07,.12))
        for q in np.arange(-60,-8.8,.62): a('iron',(q,6.6,-1.12),(.24,2.4,.10))
        a('far',(0,12.2,-.55),(160,5,1.1)); a('trim',(0,9.68,-.02),(160,.06,.08))
        # 对面站台的黑影：矮篱、灯杆、更远的楼，几格亮窗
        for q in np.arange(-60,20,.42): a('iron',(q,13.6,.62),(.035,.035,1.25))
        for z in(.35,1.15): a('iron',(-20,13.6,z),(80,.05,.05))
        R=np.random.default_rng(12)
        for q in np.arange(-88,40,6.5): h=R.uniform(5,17); a('far',(q,46+R.uniform(0,8),h/2),(R.uniform(5,8.5),6,h)); 
        for _ in range(46): a('dim' if R.random()<.7 else 'lit2',(R.uniform(-85,-8),42.8,R.uniform(1.8,9)),(.5,.05,.75),vis=1)
        for q in(-15.5,-24.,-36.): # 架空线的杆
            a('iron',(q,9.1,2.6),(.16,.16,7.4)); a('iron',(q,7.9,5.7),(.08,2.8,.08)); a('iron',(q,8.2,5.25),(.05,2.2,.05),rx(-.42)); a('iron',(q,6.7,5.4),(.05,.05,.6))
        for z,y in((5.1,6.6),(5.9,6.6)): a('iron',(0,y,z),(160,.018,.018))
        a('lit2',(-19.5,8.9,3.4),(.16,.16,.16),g='sp',vis=1)
        # 雨棚：铁柱、斜撑、桁架
        cols=(-15.6,-10.1,-4.75,4.55,9.6); yc=2.2; zt=3.92
        for x in cols:
            a('iron',(x,yc,0),(.20,.20,zt),g='cy'); a('iron',(x,yc,0),(.38,.38,.12),g='cy'); a('iron',(x,yc,.12),(.29,.29,.30),g='cy'); a('trim',(x,yc,.42),(.25,.25,.03),g='cy'); a('trim',(x,yc,2.72),(.27,.27,.05),g='cy'); a('iron',(x,yc,2.98),(.25,.25,.04),g='cy')
            for q in(-1,1): 
                pts=[(x+q*.08,yc,2.8)]+[(x+q*(.08+1.0*(1-np.cos(t))),yc,2.8+1.05*np.sin(t)) for t in np.linspace(.15,np.pi/2,9)]; s.M.append((S.mesh(*tube(pts,.034,8),crease=40),'iron',3))
                s.M.append((S.mesh(*tube([(x+q*(.42+.17*np.cos(t)),yc,3.60+.17*np.sin(t)) for t in np.linspace(0,2*np.pi,20,endpoint=False)],.018,6,True),crease=40),'iron',3))
                a('iron',(x,yc+q*.75,3.42),(.06,1.6,.06),rx(q*.62))
        L=-17.,11.
        for y in(yc,):
            for z in(3.94,4.42): a('iron',(sum(L)/2,y,z),(L[1]-L[0],.10,.07))
            k=np.arange(L[0],L[1],.55)
            for i,q in enumerate(k): a('iron',(q+.27,y,4.18),(.035,.045,.72),ry((1 if i%2 else -1)*.86)); a('iron',(q,y,4.18),(.035,.045,.46))
        for x in np.arange(L[0],L[1],1.37): # 横向的椽子和棚边
            a('iron',(x,1.2,4.62),(.06,5.4,.09),rx(-.07)); 
        for y in(-1.5,-.3,.9,3.9): a('iron',(sum(L)/2,y,4.62-.07*(y-1.2)),(L[1]-L[0],.07,.06))
        a('trim',(sum(L)/2,3.93,4.40),(L[1]-L[0],.03,.20)); 
        q=np.arange(L[0],L[1],.20)
        for x in q: a('trim',(x,3.93,4.27),(.10,.022,.10),ry(np.pi/4))
        # 吊灯
        s.灯=A3(-2.95,2.2,3.12); g=s.灯; a('iron',(g[0],g[1],g[2]+.42),(.022,.022,.78)); a('iron',(g[0],g[1],g[2]),(.62,.62,.24),g='cone'); a('glow',(g[0],g[1],g[2]+.0),(.10,.10,.085),g='sp',vis=1); s.cone=S.mesh(*cyl(28,.5,.12,cap=False),crease=30)
        # 长椅
        for bx in(3.35,-6.9):
            for i in range(5): a('trim',(bx,1.42+.095*i,.46),(1.75,.075,.03))
            for i in range(4): a('trim',(bx,1.90+.028*i,.60+.115*i),(1.75,.024,.085),rx(-.2))
            for q in(-.78,.78):
                a('iron',(bx+q,1.44,.23),(.05,.05,.46)); a('iron',(bx+q,1.92,.48),(.05,.05,.96),rx(-.10)); a('iron',(bx+q,1.66,.42),(.05,.55,.045)); a('iron',(bx+q,1.60,.70),(.05,.50,.04)); a('iron',(bx+q,1.38,.58),(.045,.045,.25))
    def 钟(s):
        S=s.S; R=CR; F=[(盘(0,.88*R),'lit',0.0)]; T=[]
        for i in range(60):
            big=i%5==0; h=.0105 if not big else .030; l=.80 if not big else .70; T.append(盘(l*R,.86*R,2*np.pi*i/60-h/1.0*.8,2*np.pi*i/60+h*.8,3))
        s.面=S.mesh(*盘(0,.90*R),crease=None); s.刻=S.mesh(*merge(T),crease=None); s.圈=S.mesh(*盘(.865*R,.878*R),crease=None)
        prf=[(R*.90,-.004),(R*.93,-.045),(R*1.0,-.055),(R*1.06,-.03),(R*1.07,.09)]; V=[];t=[];n=96
        for r,y in prf: a=np.arange(n)*2*np.pi/n; V.append(np.c_[r*np.sin(a),0*a+y,r*np.cos(a)])
        for i in range(len(prf)-1):
            j=np.arange(n)+i*n;k=(np.arange(n)+1)%n+i*n; t+=[np.stack([j,k,k+n],1),np.stack([j,k+n,j+n],1)]
        s.壳=S.mesh(np.concatenate(V),np.concatenate(t),crease=25)
        def 针(w0,w1,l,tail,d): return prism([(-w0*.75,-tail),(w0*.75,-tail),(w0,0),(w1,l*.90),(0,l),(-w1,l*.90),(-w0,0)],d)
        rot=np.array([[1,0,0],[0,0,1],[0,1,0]],float) # (x,y,z)->(x,z,y)：在 xz 面里朝上
        mk=lambda g:S.mesh(g[0]@rot.T,g[1],crease=20)
        s.时=mk(针(.017,.010,.24,.07,.006)); s.分=mk(针(.013,.007,.355,.08,.006)); q=merge([针(.0078,.0040,.385,.02,.005),tf(xf((0,-.10,0)),prism([(-.0125,-.055),(.0125,-.055),(.0085,.10),(-.0085,.10)],.005)),tf(xf((0,0,0),(.052,.052,.009)),cyl(24))]); s.秒=mk(q)
        for q in(-.20,.20): s.a('iron',(CK[0]+q,CK[1]+.09,(CK[2]+3.95)/2+.18),(.04,.04,.95-CR+.36),vis=3)
        s.a('iron',(CK[0],CK[1]+.09,CK[2]+CR*1.07+.03),(.52,.10,.05))
    def 放钟(s,b):
        S=s.S; I=lambda m,mat,y,ang=0,vis=1:S.inst(m,xf(CK+A3(0,y,0),1,ry(np.radians(ang))),mat,lmask=2,vis=vis)
        I(s.面,'lit',0); I(s.刻,'ink',-.003); I(s.圈,'ink',-.002); I(s.壳,'iron',0,vis=3); I(s.时,'ink',-.018,-52); I(s.分,'ink',-.027,-1.2); I(s.秒,'sec',-.040,秒针角(b))
        S.inst(s.壳,xf(CK+A3(0,.18,0),1,rz(np.pi)),'iron',lmask=2,vis=3)
    def 雨(s):
        R=np.random.default_rng(77); n=2600; s.p=np.c_[R.uniform(-9,5.5,n),R.uniform(-2.6,4.9,n),R.uniform(.05,4.6,n)]; s.r=R.uniform(.0042,.0095,n)*(1+.5*(R.random(n)<.08)); s.l=R.uniform(.35,1,n)
        hy=np.abs(s.p[:,0])-DW*(12.5-s.p[:,1])/7.3; s.l=np.where(hy<0,1.,s.l*.55)             # 光带里的雨点最亮
        k=(np.hypot(s.p[:,0]-.0,s.p[:,1]-.1)>.42); s.p,s.r,s.l=s.p[k],s.r[k],s.l[k]
        n=420; u=R.random((n,3)); s.q=np.c_[CK[0]-1.0+2.0*u[:,0],CK[1]-.62+.50*u[:,1],CK[2]-.8+4.2*u[:,2]]; s.qr=R.uniform(.0035,.0095,n)
        # 钟前几颗大的，压在构图的好位置
        big=np.array([(-.20,-.50,.02,.013),(.13,-.46,-.13,.016),(.30,-.42,.13,.012),(-.34,-.44,-.17,.014),(.02,-.55,.12,.010),(.42,-.5,-.06,.013),(-.44,-.5,.12,.012)]); s.q=np.r_[s.q,CK+big[:,:3]]; s.qr=np.r_[s.qr,big[:,3]]
        c=A3(-.375,-1.05,-.285); d=s.q-CK-c; h=c+d*((-.04-c[1])/np.maximum(d[:,1],1e-3))[:,None]; an=np.radians(-21); ux=np.array([np.sin(an),np.cos(an)]); t=np.clip(h[:,[0,2]]@ux,-.16,.40)  # 静止的雨滴别挡住秒针
        k=np.hypot(h[:,0]-t*ux[0],h[:,2]-t*ux[1])>.062; s.q,s.qr=s.q[k],s.qr[k]
    def 放雨(s,p,r,l,mat,stretch=1.35,g=None):
        X=np.zeros((len(p),3,4)); X[:,0,0]=X[:,1,1]=r; X[:,2,2]=r*stretch; X[:,:,3]=p; s.S.inst(s.dr if g is None else g,X,mat,lift=l,lmask=8 if mat=='drop' else 0,vis=4 if mat=='rain' else 1)
    def 画(s,f,w=1920,h=1080,s0=4,s1=12):
        if f>=黑: return np.zeros((h,w,3),np.uint8)
        S=s.S; b=拍于(f); S.clear(); S.lights=[]; P=S.par
        me=dict(bx=s.bx,cy=s.cy,cyc=s.cyc,sp=s.sp,ring=s.ring,cone=s.cone)
        for (g,mat,vis),X in s.A.items(): S.inst(me[g],X,mat,lmask=2,vis=vis)
        for m,mat,vis in s.M: S.inst(m,None,mat,lmask=4 if mat=='ground' else 2,vis=vis)
        s.放钟(b)
        S.light('point',pos=(0,12.5,2.30),I=5.,mask=1|2|4,occ=16)                          # 门里倒出来的光
        S.light('spot',pos=s.灯-A3(0,0,.05),dir=(0,0,-1),cone=34,I=.075,mask=4)              # 吊灯，只给一小圈灰
        S.light('dir',dir=(.55,.50,-.62),I=.62,mask=2,rng=6)                             # 站台上方的冷光，勾出车身
        S.light('dir',dir=(-.35,-.8,-.5),I=1.0,rim=.5,mask=2,rng=5)
        P.sky[:]=[.0,.0,0,1]; P.fog[:]=[.004,.035,14,.03,0,6]; P.t=0; P.p[0]=0; P.p[3:6]=[0,0,0]
        if f<切:
            s.演.到(f); s.演.H.put(np.eye(4)[:3],lens='lensw')
            S.light('dir',dir=(-.72,-.62,-.22),I=1.5,rim=.50,mask=1,rng=3); S.light('dir',dir=(.80,-.52,-.24),I=1.5,rim=.58,mask=1,rng=3)
            s.放雨(s.p,s.r,s.l,'rain',2.3)
            u=(f-范围[0])/(切-范围[0]); e=u*.8+.2*u*u
            c=A3(2.55,-4.55,.92)+(A3(2.86,-3.72,1.16)-A3(2.55,-4.55,.92))*e
            look=A3(-.30,3.2,1.50)+A3(.02,0,-.05)*e; S.camera(c,look,41,roll=-1.5+.8*e)
            k=.94; X=np.c_[np.eye(3)*k,c*(1-k)]                                         # 围巾朝镜头挪一点：投影不变，只是永远压在风衣外面，不穿模
            for i in range(2): S.inst(s.演.H.ids['tail%d'%i],X,'scarf',lmask=1,vis=4)
            Q=s.演.H.P; S.inst(s.演.H.hr,np.c_[Q.Rh*1.088,Q.head],'hair',lmask=64,vis=4)                    # 头发单独吃一道背后来的轮廓光
            for dx in(.62,-.62): S.light('dir',dir=(dx,-.70,-.42),I=1.5,rim=.42,mask=64,shadow=0)
        else:
            q=(b-B(22,1)); tau=max(0.,(b-B(22,2)+.045))*拍秒; dz=.5*9.81*tau*tau; v=9.81*tau
            S.light('dir',dir=(.5,.62,-.6),I=1.,mask=8,shadow=0)
            r=s.qr; X=s.q-A3(0,0,dz); s.放雨(X,r,None,'drop',1.15+v/48/r.mean()*.20)
            s.放雨(s.p-A3(0,0,dz),s.r,s.l,'rain',2.3+v/48/.007*.5)
            kick=0 if tau==0 else .006*np.exp(-tau*14)*np.sin(tau*70)
            c=CK+A3(-.40+.05*q,-1.10+.10*q,-.30+.03*q); S.camera(c+A3(0,0,kick),CK+A3(-.08+.01*q,0,.075),39,roll=-9+1.2*q)
        o,cv=S.render(w,h,s0,s1,frame=f,verbose=False); return grade(o,cv,bloom=.05,grain=.02,vig=.34,seed=f)
