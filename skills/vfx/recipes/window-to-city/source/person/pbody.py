"""桌前那个人的静止造型：头（头发、脸、耳、眼镜）、身体（卫衣、帽子、袖子）、手。
自己的坐标：+Y 朝前，+X 他的右手边，+Z 上。头以颅心为原点；身体以椅面上方的躯干轴为原点，z 和世界一致。"""
import numpy as np, math
from pshape import *

# ── 头 ──
SK=np.array([.176,.190,.184])            # 颅骨半径
def head():
    rng=np.random.default_rng(11); H=.003
    # 皮肤：颅、脸颊、下巴、鼻子、耳朵、脖子
    s=Vol((-.24,-.26,-.36),(.24,.27,.22),H); s.put(ell((0,0,0),SK)); s.put(ell((0,.045,-.075),(.150,.140,.112)),.05); s.put(ell((0,.085,-.135),(.075,.070,.052)),.06); s.put(ell((-.075,.075,-.100),(.060,.062,.052)),.05); s.put(ell((.075,.075,-.100),(.060,.062,.052)),.05)
    s.put(rc((0,.185,-.030),(0,.206,-.058),.012,.019),.022); s.put(rc((0,-.035,-.13),(0,-.055,-.34),.070,.074),.04)
    s.put(ell((0,.190,-.118),(.030,.012,.007)),.012,'s')                       # 浅浅一道嘴
    for sx in (-1,1):
        R=eul(0,sx*8,-sx*22); c=np.array([sx*.178,-.012,-.050]); s.put(ell(c,(.020,.037,.050),R),.014); s.put(ell(c+(sx*.016,.004,.004),(.013,.022,.032),R),.010,'s'); s.put(ell(c+(sx*.006,.016,-.006),(.010,.010,.014),R),.012)
    # 头发：先一层贴头皮的底，再一绺绺叠上去，发旋在后上方
    h=Vol((-.32,-.34,-.27),(.32,.33,.36),H); h.put(ell((0,-.012,.010),SK+.012)); h.cut(ell((0,.170,-.085),(.150,.130,.125)),.03); h.cut(box((0,.05,-.30),(.4,.4,.185),.02,eul(-14,0,0)),.05)
    for sx in (-1,1): h.cut(ell((sx*.19,.010,-.070),(.055,.055,.072)),.02)
    ax=nrm((.05,-.40,.92)); e1=nrm(np.cross(ax,(1,0,0))); e1=nrm(np.cross((1,0,0),ax)); e1=-e1 if e1[1]<0 else e1; e2=np.cross(ax,e1); e2=-e2 if e2[0]<0 else e2          # e1 朝前，e2 朝右
    def pt(al,ph,lift): d=ax*math.cos(al)+(e1*math.cos(ph)+e2*math.sin(ph))*math.sin(al); return d*(SK+.004+lift)+np.array([0,-.012,.010]),d
    def tuft(ph,a0,a1,w,t,l0=.0,l1=.02,sw=.25,tip=.0,k=.010,gr=.0030):
        """ph 朝哪边流，a0→a1 离发旋多远，l0 l1 起止离头皮高，sw 打旋，tip 发梢往外翘"""
        P=[];U=[]
        for q in np.linspace(0,1,6): al=a0+(a1-a0)*q; p,d=pt(al,ph+sw*q**1.4,l0+(l1-l0)*q+tip*max(q-.55,0)**2/.2025+.012*math.sin(q*math.pi)); P.append(p); U.append(d)
        h.put(lock(P,[w*.55,w*.95,w,w*.88,w*.58,.011],[t*.8,t,t,t*.88,t*.66,.0095],U,gr=gr,n=44,ng=3),k)
    D=math.radians
    # 底层：一圈长的，后面盖到脖根、两边盖住耳朵上沿、前面盖住额头
    n=19
    for i in range(n):
        ph=2*math.pi*(i+.5)/n+rng.uniform(-.06,.06); c=math.cos(ph); a1=D(97 if c>.45 else (92 if c>-.30 else 112))+rng.uniform(-.05,.08); tuft(ph,D(34),a1,rng.uniform(.044,.054),rng.uniform(.021,.027),.004,.010,rng.uniform(.05,.30),rng.uniform(.004,.026) if c<-.3 else rng.uniform(.008,.030))
    # 脖根那排短的，往里收
    for ph in np.linspace(-.95,.95,8): tuft(math.pi+ph,D(80),D(121)+rng.uniform(-.06,.04)-abs(ph)*.16,.036,.017,.002,.004,rng.uniform(-.1,.12),.004,.010,.0018)
    # 中层：错开半格，更厚，发梢翘得更开
    n=14
    for i in range(n):
        ph=2*math.pi*i/n+rng.uniform(-.14,.14); c=math.cos(ph); a1=D(80 if c>.3 else 86)+rng.uniform(-.14,.12); tuft(ph,D(12),a1,rng.uniform(.044,.058),rng.uniform(.024,.032),.012,.024,rng.uniform(.10,.55),rng.uniform(.018,.050),.010)
    # 顶层：乱的，往不同方向支棱，根部都藏在发旋里
    for ph,a0,a1,w,l1,sw,tip in [(.15,.10,.98,.050,.044,.55,.026),(.95,.16,.92,.050,.046,.40,.040),(1.75,.10,1.02,.052,.042,.60,.044),(2.55,.18,1.10,.050,.040,.35,.050),(3.25,.12,1.16,.056,.040,-.45,.046),(3.95,.16,1.06,.052,.042,.50,.050),(4.65,.12,.98,.050,.044,-.40,.044),(5.35,.14,1.00,.052,.044,.55,.040),(5.95,.16,.90,.046,.050,-.45,.030)]:
        tuft(ph+rng.uniform(-.1,.1),a0,a1,w,.031,.018,l1,sw,tip,.012)
    # 发旋上几撮不服帖的，贴着翻过去
    for ph,a0,a1,w,l1,sw,tip in [(2.9,-.22,.62,.040,.050,.9,.030),(4.4,-.18,.66,.042,.054,-.8,.034),(1.3,-.20,.60,.038,.056,.8,.038),(.35,-.15,.70,.040,.060,-.7,.030),(5.4,-.10,.55,.036,.062,.9,.040)]:
        tuft(ph,a0,a1,w,.026,.030,l1,sw,tip,.012)
    for ph,al,w,L,b in [(2.7,.16,.026,.062,.8),(4.3,.34,.028,.058,-.8)]:
        p,d=pt(al,ph,.030); sd=nrm(np.cross(d,ax+.01)); fl=nrm(np.cross(sd,d)); P=[p-d*.03-fl*.03,p+d*L*.30,p+d*L*.66+fl*L*.42+sd*b*.012,p+d*L*.72+fl*L*1.05+sd*b*.034]; h.put(lock(P,[w*1.2,w,w*.74,.010],[.019,.019,.015,.009],[-fl+d*.3,-fl+d*.3,d-fl*.4,d],gr=.0018,n=36),.020)
    # 鬓角
    for sx in (-1,1): h.put(lock([(sx*.158,.075,.03),(sx*.176,.055,-.02),(sx*.170,.045,-.066),(sx*.160,.052,-.098)],[.030,.026,.018,.006],[.014,.014,.011,.008],[(sx,.3,0)]*4,gr=.0015,n=36),.012)
    return dict(skin=s.mesh(),hair=h.mesh())
def glasses():
    """黑框眼镜：圆角方框、鼻梁、铰链、镜腿弯到耳后；镜片是反着屏幕光的亮面"""
    fr=[];ln=[]
    cy,cz=.212,-.028; w,hh=.060,.047
    for sx in (-1,1):
        a=np.linspace(0,2*math.pi,56,False); e=.60; X=np.sign(np.cos(a))*np.abs(np.cos(a))**e*w; Z=np.sign(np.sin(a))*np.abs(np.sin(a))**e*hh; Z=Z*(1+.06*np.sign(Z)); wrap=lambda x: cy-1.7*(np.abs(x)-.03).clip(0)**2-.10*(np.abs(x)-.03).clip(0)
        xc=sx*.0715+X; C=np.stack([xc,wrap(xc),cz+Z],1); T=nrm(np.roll(C,-1,0)-np.roll(C,1,0)); N=np.array([sx*.22,1,0]); N=nrm(N); B=nrm(np.cross(T,N)); th=np.linspace(0,2*math.pi,14,False); se=lambda x:np.sign(x)*np.abs(x)**.7
        P=C[:,None]+(.0085*se(np.cos(th)))[None,:,None]*B[:,None]+(.0072*se(np.sin(th)))[None,:,None]*N[None,None]; v,f,n=surf(np.concatenate([P,P[:1]]),True); fr.append((v,f,n))
        g=np.linspace(0,1,9)[:,None]; ce=np.array([sx*.0715,wrap(sx*.0715)+.004,cz]); L=ce+(C[None]-ce)*g[...,None]; ln.append(surf(np.concatenate([L,L[:,:1]],1)))
        hx=sx*.137; hy=float(wrap(np.array(hx))); fr.append(rbox((hx,hy-.006,cz+.022),(.010,.014,.012),.006,eul(0,0,-sx*25)))
        fr.append(tube([(hx,hy-.010,cz+.022),(sx*.166,.120,cz+.020),(sx*.189,.040,cz+.016),(sx*.196,-.020,cz+.010),(sx*.190,-.052,cz-.012),(sx*.180,-.066,cz-.040)],[.0078,.0074,.0072,.0070,.0066,.0055],12,60))
    fr.append(tube([(-.020,wrap(.02)+.001,cz+.014),(-.010,.219,cz+.020),(.010,.219,cz+.020),(.020,wrap(.02)+.001,cz+.014)],.0068,12,20)); return dict(frame=join(fr),lens=join(ln))

# ── 身体（静止姿势是动作的中间姿势，动起来变形最小）──
SH=np.array([.205,.030,-.315]); L1,L2=.262,.232                     # 肩、上臂长、前臂长
def armpose(side,W,pole):
    """两段骨头的反解：肩 S，手腕目标 W，肘朝 pole 那边。返回肘"""
    S=SH*[side,1,1]; return S,elbow(S,W,pole)
def elbow(S,W,pole):
    d=W-S; L=min(np.linalg.norm(d),(L1+L2)*.995); d=nrm(d); a=(L1*L1-L2*L2+L*L)/(2*L); h=math.sqrt(max(L1*L1-a*a,0)); p=pole-d*(pole@d); return S+d*a+nrm(p)*h
REST={-1:(np.array([-.135,.375,-.330]),np.array([-.75,-.05,-1.])),1:(np.array([.125,.405,-.500]),np.array([.8,-.25,-1.]))}
def body():
    H=.0036; b=Vol((-.46,-.36,-1.02),(.46,.56,-.08),H)
    b.put(ell((0,-.045,-.80),(.205,.165,.17))); b.put(ell((0,-.040,-.60),(.205,.160,.23)),.06); b.put(ell((0,-.018,-.43),(.215,.150,.16)),.08)
    b.put(rc((-.15,.018,-.335),(.15,.018,-.335),.090),.07); b.put(rc((0,-.01,-.30),(0,.035,-.20),.105,.082),.06); b.put(ell((0,.09,-.62),(.15,.10,.16)),.08)
    arm={}
    for sd in (-1,1):
        S=SH*[sd,1,1]; W,pole=REST[sd]; E=elbow(S,W,pole); arm[sd]=(S,E,W); b.put(rc(S-[sd*.03,0,0],E,.088,.068),.045); fw=nrm(W-E); b.put(rc(E,W-fw*.045,.069,.056),.020)
        up=nrm(np.cross(np.cross(E-S,W-E),fw))
        # 袖口堆起来的褶，再收进罗纹
        for t,r,q in [(.50,.0615,.0125),(.66,.061,.0140),(.80,.059,.0145)]: c=E+(W-E)*t; R=frame(fw,up+fw*.5*(1 if t<.7 else -1)); b.put(tor(c,r-.012,q,R),.020)
        b.put(rc(W-fw*.030,W+fw*.012,.0455,.0435),.010); b.cut(rc(W+fw*.004,W+fw*.05,.036),.004)
        # 肘弯里挤出来的褶
        ud=nrm(S-E); inn=nrm(ud+fw); side=nrm(np.cross(ud,fw))
        for a,q,r in [(.35,.054,.016),(-.02,.050,.018),(-.38,.053,.015)]:
            c=E+inn*.030+(ud*(.05*max(a,0)*2.4)+fw*(.05*max(-a,0)*2.4)); d=nrm(ud*max(a+.4,0)+fw*max(.4-a,0)+inn*.2); P=[c+side*s*.062-inn*(.045*abs(s)**2)+inn*q*.62 for s in (-1,-.5,0,.5,1)]; b.put(sweep(P,[.004,r*.8,r,r*.8,.004],40),.022)
        # 腋下往背上、胸前拽的褶
        for z0,z1,y1,r in [(-.435,-.50,-.150,.013),(-.475,-.585,-.140,.013),(-.52,-.68,-.10,.011)]: P=[(sd*.215,.010,z0),(sd*.200,-.085,z0-.018),(sd*.135,y1-.012,(z0+z1)/2),(sd*.055,y1-.018,z1)]; b.put(sweep(P,[.004,r,r*.9,.003],40),.030)
    # 腰上堆的横褶、罗纹下摆
    for z,a,r,x0 in [(-.655,.16,.009,-.02),(-.715,-.20,.012,.03),(-.770,.12,.010,0)]:
        th=np.linspace(-2.5,2.5,9)-math.pi/2; P=[(x0+.196*math.cos(t),-.045+.158*math.sin(t),z+a*.18*math.sin(t*1.7+x0*30)) for t in th]; b.put(sweep(P,[.003,r,r*.8,r,r*1.1,r*.9,r,r*.8,.003],60),.030)
    b.put(ell((0,-.045,-.845),(.196,.158,.050)),.012); b.cut(box((0,0,-.98),(.5,.5,.085),.01),.02)
    # 帽子：搭在背上的一兜。一圈厚帽沿从喉咙前面绕过脖子两边搭到背上，里面是空的
    b.put(ell((0,-.135,-.325),(.148,.072,.125),eul(-12,0,0)),.028); b.put(ell((0,-.162,-.415),(.088,.045,.065),eul(-10,0,0)),.035); b.put(ell((-.085,-.110,-.265),(.072,.066,.070)),.03); b.put(ell((.085,-.110,-.265),(.072,.066,.070)),.03)
    b.put(rc((0,-.02,-.30),(0,.0,-.20),.108,.100),.03); b.cut(ell((0,-.045,-.165),(.098,.120,.085),eul(8,0,0)),.02)
    rim=[(0,.100,-.292),(.078,.066,-.256),(.124,-.020,-.205),(.116,-.120,-.196),(.045,-.186,-.214),(-.045,-.186,-.214),(-.116,-.120,-.196),(-.124,-.020,-.205),(-.078,.066,-.256)]; b.put(sweep(rim[-2:]+rim+rim[:2],[.029,.029,.025,.027,.031,.033,.032,.032,.033,.031,.027,.025,.029],110),.016)
    b.cut(rc((0,.035,-.27),(0,.05,-.10),.078,.088),.014)
    for P,r in [([(-.150,-.105,-.285),(-.080,-.196,-.330),(.02,-.216,-.352),(.10,-.190,-.325),(.155,-.100,-.290)],.010),([(-.120,-.155,-.355),(-.045,-.212,-.405),(.05,-.212,-.412),(.115,-.158,-.370)],.008)]: b.put(sweep(P,[.003,r,r*.9,r,.003],40),.026)
    # 缝线：帽子中缝、插肩线、口袋不做（看不见）
    seam(b,[(0,-.200,-.262),(0,-.215,-.310),(0,-.222,-.380),(0,-.198,-.455)],.0030,.0026)
    for sd in (-1,1): seam(b,[(sd*.098,-.075,-.232),(sd*.150,-.075,-.290),(sd*.182,-.085,-.370),(sd*.196,-.070,-.450)],.0030,.0024)
    v,f,n=b.mesh(); return (v,f,n),arm
def frame(fw,up): fw=nrm(fw); x=nrm(np.cross(up,fw)); y=np.cross(fw,x); return np.stack([x,y,fw],1)     # 局部 z 沿 fw
def seam(vol,P,r,dep):
    """在表面压一道细缝，两边微微鼓起"""
    C=spline(P,40)
    from scipy.spatial import cKDTree
    lo,hi=C.min(0)-.03,C.max(0)+.03; sl,X=vol.blk(lo,hi,0); a=vol.d[sl]; m=np.abs(a)<.012; I=np.nonzero(m); p=np.stack([X[0].ravel()[I[0]],X[1].ravel()[I[1]],X[2].ravel()[I[2]]],1); C2=spline(P,400); tr=cKDTree(C2)
    # 曲线先吸到表面
    d,_=tr.query(p); 
    dd=np.zeros_like(a); dd[m]=dep*np.exp(-(d/r)**2)*1.25-dep*.55*np.exp(-((d-r*3)/(r*1.7))**2); vol.d[sl]=a+dd

# ── 手（左手，手背朝 +Z，指尖朝 +Y，拇指在 +X；右手镜像）──
FB=np.array([[.0335,.078,.000],[.0120,.084,.004],[-.0095,.081,.003],[-.0295,.072,-.002]]); FL=np.array([[.031,.022,.018],[.034,.024,.019],[.031,.022,.018],[.025,.018,.016]]); FR=np.array([.0122,.0124,.0120,.0110]); FS=np.radians([-7,-1.5,4.5,11])   # 食中无名小：根、三节长、粗、张开角
TB=np.array([.026,.020,-.008]); TL=np.array([.036,.027,.021]); TR=np.array([.0155,.0135,.0120])
RESTP=dict(f=np.radians([[18,24,14]]*4),sp=np.zeros(4),t=np.radians([0,14,14]),to=np.radians([0,0]))
def fk(P):
    """一套手指角度 → 每节骨头的 (R,原点)。f (4,3) 弯曲，sp (4) 张开，t (3) 拇指弯曲，to (2) 拇指根部的内收、对掌"""
    B=[(np.eye(3),np.zeros(3))]; J=[]
    for i in range(4):
        R=rotm((0,0,1),FS[i]+P['sp'][i]); o=FB[i].copy()
        for k in range(3): R=R@rotm((1,0,0),-P['f'][i][k]); B.append((R,o)); o=o+R@np.array([0,FL[i][k],0])
        J.append(o)
    R=rotm((0,0,1),-math.radians(46)+P['to'][0])@rotm((0,1,0),math.radians(48)+P['to'][1])@rotm((1,0,0),-math.radians(10)); o=TB.copy()
    for k in range(3): R=R@rotm((1,0,0),-P['t'][k]); B.append((R,o)); o=o+R@np.array([0,TL[k],0])
    J.append(o); return B,J
def hand():
    v=Vol((-.07,-.06,-.09),(.11,.20,.05),.0017); B,J=fk(RESTP)
    v.put(ell((0,.045,-.002),(.043,.046,.0205))); v.put(box((.001,.050,-.001),(.041,.036,.0165),.016),.012); v.put(rc((0,-.05,-.001),(0,.02,-.001),.0265,.027),.018); v.put(ell((.026,.032,-.012),(.021,.030,.018),eul(0,0,-20)),.012); v.put(ell((-.026,.036,-.010),(.017,.032,.015)),.012)
    seg=[]
    for i in range(4):
        f=Vol((-.07,-.06,-.09),(.11,.20,.05),.0017)
        for k in range(3):
            R,o=B[1+i*3+k]; e=o+R@np.array([0,FL[i][k],0]); r0,r1=FR[i]*[1.04,.98,.95][k],FR[i]*[.98,.95,.86][k]; f.put(rc(o,e,r0,r1),.004); seg.append((1+i*3+k,o,e))
        f.put(ell(o+R@np.array([0,FL[i][2]*.92,FR[i]*.62]),(FR[i]*.62,FR[i]*.66,FR[i]*.30),R),.0015)       # 指甲，薄薄一片
        h=np.maximum(.007-np.abs(v.d-f.d),0)/.007; v.d=np.minimum(v.d,f.d)-h*h*.007*.25
        v.put(ell(FB[i]+[0,-.002,.008],(.0105,.012,.007)),.010)                                       # 指节
    for k in range(3): R,o=B[13+k]; e=o+R@np.array([0,TL[k],0]); v.put(rc(o,e,TR[k],TR[min(k+1,2)]*(.96 if k==2 else 1)),.010 if k==0 else .004); seg.append((13+k,o,e))
    v.put(ell(o+R@np.array([0,TL[2]*.80,TR[2]*.62]),(TR[2]*.62,TR[2]*.70,TR[2]*.30),R),.0015)
    m=v.mesh(3); return m,handw(m[0],B)
def handw(v,B):
    """每个顶点跟哪节骨头走：先认手指，再沿指头方向在关节处渐变"""
    n=len(v); W=np.zeros((n,16)); best=np.full(n,9.); fi=np.full(n,-1)
    ch=[[1+i*3+k for k in range(3)] for i in range(4)]+[[13,14,15]]; ln=[*FL,TL]
    D=[]
    for c,l in zip(ch,ln):
        d=np.full(n,9.)
        for k,b in enumerate(c): R,o=B[b]; q=(v-o)@R; t=np.clip(q[:,1],0,l[k]); d=np.minimum(d,np.sqrt(q[:,0]**2+(q[:,1]-t)**2+q[:,2]**2))
        D.append(d)
    D=np.stack(D,1); fi=D.argmin(1)
    ss=lambda x: (lambda t:t*t*(3-2*t))(np.clip(x,0,1))
    for i,(c,l) in enumerate(zip(ch,ln)):
        m=fi==i; w=.0085; q=[((v[m]-B[b][1])@B[b][0])[:,1] for b in c]; a=ss((q[0]+w*1.3)/(2.6*w)); b_=ss((q[1]+w)/(2*w)); c_=ss((q[2]+w)/(2*w)); W[m,0]=1-a; W[m,c[0]]=a*(1-b_); W[m,c[1]]=a*b_*(1-c_); W[m,c[2]]=a*b_*c_
    return W.astype(f4)
