"""小水獭和它的屋子。接口：materials(M)、static(mesh,M)、build(f,M)、lights()。坐标是英雄楼约定：窗洞中心在原点，外墙面 y=0，屋子在 y>0.22。
模型缓存在同目录的 .npz，没有就自动重做（约一两分钟）。"""
import os,sys; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE] if HERE not in sys.path else []
import numpy as np, xc_otter as X
from xc_kit import *
from scipy.ndimage import gaussian_filter
PERIOD=120; X0,X1,Y0,Y1,Z0,Z1=-1.55,1.45,.22,3.2,-1.25,1.55; HW,HH=.85,.675      # 屋内净空、窗洞半宽半高
CAM=(.15,-2.6,.12); LOOK=(-.01,1.0,-.215); FOV=40; FOCUS=3.42; APER=.022           # 第 0 帧推荐机位
O=np.array([-.15,1.0,0]); YAW=60.; SEAT=-.88; OZ=SEAT-.036; KEYZ=OZ+.2885*X.S; DT=KEYZ-.027      # 小水獭的位置、面朝、坐高、键面高、桌面高
DY=74.; Dd=np.array([np.sin(rad(DY)),-np.cos(rad(DY)),0]); Dl=np.array([np.cos(rad(DY)),np.sin(rad(DY)),0]); RD=Rz(rad(DY-90))
def D(s,l,z=0): return O+Dd*s+Dl*l+np.array([0,0,DT+z])       # 桌面坐标：离小水獭多远、往里多少、离桌面多高
LAMP=D(1.0,.075,.545)                                         # 台灯罩子中心
NIGHT=np.array([-1.20,3.00,.085])                              # 书架上的小夜灯
hexc=lambda h:tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 if int(h[i:i+2],16)>10 else int(h[i:i+2],16)/255/12.92 for i in (1,3,5))
LM=np.zeros(0)
SHN,CUN=28,48     # 灯罩、窗帘透光的档数
def materials(M):
    a=lambda n,c,r=.7,**k: M.add('xc_'+n,hexc(c) if isinstance(c,str) else c,r,**k)
    a('blue',(.030,.200,.86),.40,spec=.55,coat=.16,sss=.45,sssr=.022); a('white',(.86,.82,.74),.44,sss=.4,sssr=.018); a('ink',(.012,.010,.012),.35); a('ear',(.045,.24,.88),.42,sss=.5,sssr=.02); a('eye',(.005,.004,.005),.05,spec=.8); a('hl',(0,0,0),.5,emis=(1.5,1.45,1.35)); a('nose',(.011,.009,.011),.20,spec=.75)
    a('plaster','#c39a72',.92,tex=8,p=(4,.035)); a('ceil','#c9ab88',.95); a('panel','#3f4a40',.55,tex=8,p=(7,.018)); a('trim','#6b4a30',.45); a('winf','#8a6a4a',.42,coat=.1); a('reveal','#bfa88c',.85,tex=8,p=(6,.05)); a('sill','#a98a66',.40,coat=.15)
    for i in range(10): t=i/9; a(f'oak{i}',tuple(np.array(hexc('#c98f56'))*(1-t)+np.array(hexc('#7d4a24'))*t),.40,coat=.22,spec=.5)
    for i in range(10): t=i/9; a(f'floor{i}',tuple(np.array(hexc('#8d6240'))*(1-t)+np.array(hexc('#4a2d1a'))*t),.42,coat=.15)
    a('oakside','#96602f',.42,coat=.2); a('walnut','#5a3823',.45,coat=.12); a('walnut2','#472b1b',.5); a('brass',(.78,.52,.22),.24,metal=1); a('steel',(.55,.54,.52),.30,metal=1); a('iron',(.05,.045,.042),.38,spec=.5)
    a('cream','#e6d9bd',.36,spec=.5,coat=.2); a('cream2','#cdbf9f',.42); a('dark','#1d1c1f',.30,spec=.6); a('keyA','#efe6d2',.45); a('keyB','#6f8f8c',.45); a('keyC','#d9793f',.45)
    a('ceramic','#e9dfcc',.18,spec=.6); a('glaze','#2f6f78',.16,spec=.6); a('terra','#b5613a',.80); a('soil','#2c1c12',.95); a('coffee','#1c0e07',.08,spec=.6); a('cork','#a87545',.92,tex=8,p=(40,.25))
    a('leafA','#3f7a3c',.42,spec=.5,sss=.3,sssr=.01); a('leafB','#2c5c38',.40,spec=.5); a('leafC','#6d9a48',.45,sss=.3,sssr=.01); a('stem','#4d6b2e',.6)
    a('paper','#efe8d8',.85); a('paper2','#e2d6bd',.88); a('noteY','#f1c645',.8); a('noteP','#ea8f7d',.8); a('noteB','#83b7c9',.8); a('noteG','#a9c278',.8); a('inkline','#3a3a48',.8); a('pinR','#cf3a2b',.25,spec=.6)
    for i,c in enumerate(['#a63d2b','#d08a35','#e4d3ad','#2f5d62','#264058','#7f8f4e','#7a2f38','#c9a15a','#4b4e63','#b9603c','#5e7f86','#ded0b8']): a(f'book{i}',c,.55,tex=8,p=(30,.02))
    for i,c in enumerate(['#b4583a','#e0c79a','#2f5a60','#8c3a2c','#d79b4a']): a(f'rug{i}',c,.95)
    a('cushA','#c26a3c',.80,tex=8,p=(22,.05)); a('cushB','#d8a545',.80,tex=8,p=(22,.05)); a('chair','#38605f',.82,tex=8,p=(20,.05)); a('chair2','#2b4a4b',.82)
    for i,c in enumerate(['#16233f','#1f3355','#2f4d74','#4b6f92','#8fa9b0','#d9c7a0','#f0e3c0','#14506b','#1f7a8c','#e8e2cf','#c65b3a','#e6b04a']): a(f'art{i}',c,.75)
    for i,(c,k) in enumerate([((.030,.055,.085),1),((.10,.42,.55),1.6),((.95,.45,.16),1.5),((.90,.78,.45),1.3),((.35,.75,.62),1.4),((.55,.62,.85),1.2),((.16,.24,.34),1.2)]): a(f'scr{i}',(0,0,0),.6,emis=tuple(np.array(c)*k*1.5))
    for i in range(SHN): t=i/(SHN-1); a(f'shade{i}',(.35,.26,.16),.8,emis=tuple(np.array([1,.52+.10*t,.20+.10*t])*(.85+2.9*t**1.4)))
    a('bulb',(0,0,0),.5,emis=(6,4.2,2.2))
    for i in range(CUN): t=i/(CUN-1); a(f'cur{i}',hexc('#b98d55'),.9,emis=tuple(np.array([1,.50,.19])*(.006+.62*t**1.8)))
    for i in range(10): t=i/9; a(f'night{i}',(.3,.2,.1),.8,emis=tuple(np.array([1,.46,.17])*(.35+1.7*t)))
B0=['xc_blue','xc_white','xc_ink','xc_ear']

# ── 屋壳 ──
def shell(me,M):
    m=lambda n:M['xc_'+n]; q=lambda P,k: me.quads([P],m(k))
    q([(X0,Y1,Z0),(X1,Y1,Z0),(X1,Y1,Z1),(X0,Y1,Z1)],'plaster'); q([(X0,Y0,Z0),(X0,Y1,Z0),(X0,Y1,Z1),(X0,Y0,Z1)],'plaster'); q([(X1,Y1,Z0),(X1,Y0,Z0),(X1,Y0,Z1),(X1,Y1,Z1)],'plaster'); q([(X0,Y0,Z1),(X1,Y0,Z1),(X1,Y1,Z1),(X0,Y1,Z1)],'ceil'); q([(X0,Y0,Z0-.01),(X1,Y0,Z0-.01),(X1,Y1,Z0-.01),(X0,Y1,Z0-.01)],'walnut2')
    for P in ([(X0,Y0,Z0),(X1,Y0,Z0),(X1,Y0,-HH),(X0,Y0,-HH)],[(X0,Y0,HH),(X1,Y0,HH),(X1,Y0,Z1),(X0,Y0,Z1)],[(X0,Y0,-HH),(-HW,Y0,-HH),(-HW,Y0,HH),(X0,Y0,HH)],[(HW,Y0,-HH),(X1,Y0,-HH),(X1,Y0,HH),(HW,Y0,HH)]): q(P,'plaster')
    for P in ([(-HW,0,-HH),(HW,0,-HH),(HW,Y0,-HH),(-HW,Y0,-HH)],[(-HW,0,HH),(HW,0,HH),(HW,Y0,HH),(-HW,Y0,HH)],[(-HW,0,-HH),(-HW,Y0,-HH),(-HW,Y0,HH),(-HW,0,HH)],[(HW,0,-HH),(HW,Y0,-HH),(HW,Y0,HH),(HW,0,HH)]): q(P,'reveal')
    # 地板一条条，条缝有倒角
    n=24; w=(X1-X0)/n; pal=[m(f'floor{i}') for i in range(10)]
    for i in range(n): put(me,rbox((w/2-.0012,(Y1-Y0)/2,.012),.0025,1),m('floor6'),t=(X0+(i+.5)*w,(Y0+Y1)/2,Z0-.0125)); woodtop(me,pal,Y1-Y0,w-.009,Rz(np.pi/2),(X0+(i+.5)*w,(Y0+Y1)/2,Z0-.0002),100+i,du=.03,dw=.004,ring=.03)
    # 护墙板、压条、踢脚线
    zt=-.46
    def wains(L,R,t):
        k=int(round(L/.105)); g=L/k
        for i in range(k): put(me,rbox((g/2-.0015,.010,(zt-Z0-.10)/2),.004,2),m('panel'),R,np.array(t)+R@np.array([-L/2+(i+.5)*g,0,(zt+Z0+.10)/2]))
        put(me,rbox((L/2,.022,.019),.008,3),m('trim'),R,np.array(t)+R@np.array([0,.010,zt+.012])); put(me,rbox((L/2,.015,.010),.005,2),m('trim'),R,np.array(t)+R@np.array([0,.006,zt-.016]))
        put(me,rbox((L/2,.016,.055),.007,3),m('trim'),R,np.array(t)+R@np.array([0,.008,Z0+.055])); put(me,rbox((L/2,.024,.012),.008,3),m('trim'),R,np.array(t)+R@np.array([0,.012,Z0+.012]))
    wains(X1-X0,Rz(np.pi),((X0+X1)/2,Y1,0)); wains(Y1-Y0,Rz(-np.pi/2),(X0,(Y0+Y1)/2,0)); wains(Y1-Y0,Rz(np.pi/2),(X1,(Y0+Y1)/2,0))
    # 顶角线
    for P,Q in (((X0,Y1),(X1,Y1)),((X0,Y0),(X0,Y1)),((X1,Y0),(X1,Y1))): put(me,tube([(*P,Z1),(*Q,Z1)],.035,16,1,False),m('ceil'))
    # 窗框：外框、上面一道横档、两根小竖档，都倒圆角
    yf=.085
    for x in (-1,1): put(me,rbox((.026,.034,HH),.008,3),m('winf'),t=(x*(HW-.026),yf,0)); put(me,rbox((.010,.022,HH-.05),.005,2),m('winf'),t=(x*(HW-.060),yf+.006,0))
    put(me,rbox((HW-.03,.034,.026),.008,3),m('winf'),t=(0,yf,HH-.026)); put(me,rbox((HW-.03,.034,.022),.008,3),m('winf'),t=(0,yf,-HH+.022)); put(me,rbox((HW-.03,.026,.016),.007,3),m('winf'),t=(0,yf,.475)); 
    for x in (-.272,.272): put(me,rbox((.011,.020,.09),.005,2),m('winf'),t=(x,yf,.565))
    put(me,rbox((HW+.05,.075,.014),.010,4),m('sill'),t=(0,.215,-HH+.004)); put(me,rbox((HW,.05,.012),.008,3),m('sill'),t=(0,.05,-HH+.002))

# ── 窗帘：亚麻布束起来，褶子透光。透光量按台灯和屏幕算好，烘进材质里 ──
def curtains(me,M):
    m=lambda n:M['xc_'+n]; put(me,tube([(-1.22,.315,.86),(1.22,.315,.86)],.013,20,1),m('brass'))
    for sx in (-1,1):
        put(me,move((lambda s:s)(lathe([(0,-.030),(.022,-.024),(.026,0),(.018,.022),(0,.028)],.008,24)),Ry(np.pi/2),(sx*1.235,.315,.86)),m('brass')); nu,nz=260,150; u=np.linspace(0,1,nu)[:,None]; z=np.linspace(.845,-1.22,nz)[None]; zt=-.30; k=np.clip((z-zt)/(.845-zt),0,1); lo=np.clip((zt-z)/(zt+1.22),0,1)
        inn=np.where(z>zt,.845-.255*k**1.9,.845-.13*lo**.7); out=np.where(z>zt,1.02+.12*k**.8,1.02+.06*lo); x=out+(inn-out)*u; tight=np.exp(-((z-zt)/.16)**2); A=(.030+.012*np.sin(z*3+sx))*(1-.45*tight); ph=2*np.pi*(6.2*u+.35*np.sin(u*5+sx*2)+.10*np.sin(z*2.6+u*3)); y=.315+A*np.sin(ph)+.010*np.sin(ph*2.1+z*4)*(1-tight)+.012*np.sin(z*7+u*9)*(1-k)*.5; G=np.stack([sx*x+0*z,y,z+0*x+.012*np.sin(ph)*tight],-1); v,f,n=sheet(G); c=v[f].mean(1); nn=n[f].mean(1); nn/=np.linalg.norm(nn,axis=1,keepdims=True); nn*=np.sign(nn[:,1:2]+1e-9); E=0
        for P,p in ((LAMP,1.),(LAMP+(-.05,0,-.13),.55),(np.array([.50,.95,-.40]),.10)): d=P-c; r2=(d**2).sum(1); E=E+p*(.25+.75*np.clip((d*nn).sum(1)/np.sqrt(r2),0,1))/(r2+.05)
        E=np.clip(E/6.5,0,1)**.55*(CUN-1); i=np.clip(np.round(E).astype(int),0,CUN-1); ids=np.array([m(f'cur{j}') for j in range(CUN)]); me.add(v,f,ids[i],n)
        # 束带
        t=np.linspace(0,2*np.pi,40); xm,xr=(.932,.105); put(me,sheet(np.stack([np.stack([sx*xm+xr*np.cos(t),.315+.046*np.sin(t),zt+w+.012*np.cos(t)*sx*-1],-1) for w in (-.024,-.016,0,.016,.024)],1)*[1,1,1]),m('cushA'))

# ── 桌子、键盘、小电脑、台灯 ──
def desk(me,M):
    m=lambda n:M['xc_'+n]; pal=[m(f'oak{i}') for i in range(10)]; s0,s1,l0,l1=.262,1.165,-.315,.385; L,W=s1-s0,l1-l0; c=O+Dd*(s0+s1)/2+Dl*(l0+l1)/2; Q,N=rrect(L/2,W/2,.060,8); put(me,plate(Q,N,.030,.008,6),m('oakside'),RD,c+(0,0,DT-.0303)); woodtop(me,pal,L-.014,W-.014,RD,c+(0,0,DT),7,r=.053,planks=5,ring=.030)
    for a in (-1,1):
        for b in (-1,1): p=lambda k,z:c+Dd*a*(L/2-.075+k)+Dl*b*(W/2-.075+k)+(0,0,z); put(me,tube([p(0,DT-.03),p(.030,Z0+.012)],[.021,.013],20,1),m('oakside')); put(me,tube([p(.027,Z0+.055),p(.030,Z0+.004)],[.0150,.0145],20,1),m('brass'))
        put(me,rbox((L/2-.09,.009,.026),.004),m('oakside'),RD,c+Dl*a*(W/2-.075)+(0,0,DT-.056)); put(me,rbox((.009,W/2-.09,.026),.004),m('oakside'),RD,c+Dd*a*(L/2-.075)+(0,0,DT-.056))
def P(u,z): return Rz(rad(YAW))@np.array([u[0],u[1],0])*1.+O+(0,0,z)       # 小水獭面前的坐标（米）
def keyboard(me,M):
    m=lambda n:M['xc_'+n]; R=Rz(rad(YAW)); c=P((0,-.438),DT); put(me,rbox((.176,.072,.0085),.007,4),m('cream'),R,c+(0,0,.0085)); put(me,rbox((.168,.064,.002),.002,1),m('cream2'),R,c+(0,0,.0160)); g=np.random.default_rng(3); pit=.0252
    for r in range(5):
        x=-.163
        for w in {0:[1]*13,1:[1.5]+[1]*10+[1.5],2:[1.8]+[1]*9+[2.2],3:[2.3]+[1]*8+[2.7],4:[1.4,1.4,6.8,1.4,2.0]}[r]:
            W=w*pit-.0032; col='keyC' if (r,x<-.15)==(0,True) or (r==2 and w>2) else ('keyB' if w!=1 and w<6 else 'keyA'); put(me,rbox((W/2,.0110,.0052),.0034,2),m(col),R,c+R@np.array([x+w*pit/2,.0505-r*.0252,KEYZ-DT-.0052])); x+=w*pit
    put(me,tube([P((.10,-.505),DT+.008),P((.13,-.58),DT+.004),P((.23,-.62),DT+.004),P((.30,-.68),DT+.004)],.0034,10),m('dark'))
def computer(me,M):
    m=lambda n:M['xc_'+n]; R=Rz(rad(-50)); c=D(.660,.255); up=.052
    for i,(h,k,w) in enumerate(((.027,3,.155),(.024,0,.145))): z=.0 if i==0 else .054*1; put(me,rbox((w,.105,h/1.02-.0005),.004,2),m(f'book{k}'),R@Rz(.10*(i*2-1)),c+(0,0,(.027 if i==0 else .054+.024))); put(me,rbox((w-.004,.102,h-.0045),.002,1),m('paper2'),R@Rz(.10*(i*2-1)),c+R@Rz(.10*(i*2-1))@np.array([.0055,-.0035,0])+(0,0,(.027 if i==0 else .078)))
    up=.103; c=c+(0,0,up); T=lambda p:c+R@np.array(p,float)
    put(me,rbox((.095,.075,.010),.008,3),m('cream2'),R,T((0,.01,.010))); put(me,rbox((.050,.045,.014),.010,3),m('cream2'),R,T((0,.015,.026)))
    zc=.158; put(me,rbox((.168,.085,.128),.030,6),m('cream'),R,T((0,.012,zc))); put(me,rbox((.120,.070,.095),.030,5),m('cream'),R,T((0,.095,zc-.006)))
    # 屏：内凹的深色框，微微鼓起的屏面，上面只有抽象的色块和线
    Q,N=rrect(.136,.099,.022,8); RS=R@Rx(np.pi/2); put(me,plate(Q,N,.0055,.0030,5),m('dark'),RS,T((0,-.0725,zc+.008))); 
    zs=-.0785; w,h=.124,.087
    def bulge(x,z): return zs-.0035*(1-(x/w)**2)*(1-(z/h)**2)
    def patch(x0,x1,z0,z1,k,o,r=.003):
        a,b=(x1-x0)/2,(z1-z0)/2; Q,_=rrect(a,b,min(r,a*.95,b*.95),4); Q=Q+[(x0+x1)/2,(z0+z1)/2]; ce=Q.mean(0); rg=[ce+(Q-ce)*t for t in (0.02,.35,.7,1)]; V=np.array([[(x,bulge(x,z)-o,z) for x,z in r_] for r_ in rg]); mm=len(Q); put(me,fix(V.reshape(-1,3),quadidx(4,mm,True),np.tile([0,-1.,0],(4*mm,1))),m(f'scr{k}'),R,T((0,0,zc+.008)))
    patch(-w,w,-h,h,0,0,.016); g=np.random.default_rng(12); patch(-.112,-.070,-.074,.074,6,.0006,.005)
    for i in range(6): patch(-.105,-.105+.028*g.uniform(.45,1),.058-i*.021,.064-i*.021,[1,5,5,4,5,5][i],.0010,.002)
    z=.064; g=np.random.default_rng(5)
    for i in range(9):
        x=-.058+.012*[0,1,2,2,1,2,3,1,0][i]
        for k in range(g.integers(1,4)):
            l=g.uniform(.014,.050); 
            if x+l>.112: break
            patch(x,x+l,z-.0028,z+.0028,int(g.choice([1,2,3,4,5,5])),.0010,.0025); x+=l+.007
        z-=.0135
    patch(-.058,.024,-.076,-.062,6,.0006,.004); patch(-.054,-.010,-.0715,-.0665,3,.0010,.002); 
    for i,q in enumerate((.4,.75,.55,1.,.7)): patch(.040+i*.014,.049+i*.014,-.076,-.076+.034*q,[4,1,4,2,1][i],.0010,.0015)
    for i in range(7): put(me,rbox((.0035,.0012,.0040),.001,1),m('dark'),R,T((.085+i*.0095,-.0731,.052)))
    put(me,lathe([(0,0),(.0065,0),(.0055,.006),(0,.006)],.0015,20),m('keyC'),R@Rx(np.pi/2),T((-.130,-.073,.052)))
    for i,(k,a,dx) in enumerate((('noteY',.05,.075),('noteP',-.07,.035))): G=np.array([[(x,-.0745-.012*(1-(z+.022)/.044)**2*.8,z) for z in np.linspace(-.022,.022,7)] for x in np.linspace(-.021,.021,5)]); put(me,sheet(G,.0004),m(k),R@Ry(a),T((dx-.0,0,zc+.128-.006-i*.002)))
def lamp(me,M):
    m=lambda n:M['xc_'+n]; b=D(1.075,.12); put(me,lathe([(0,0),(.078,0),(.078,.010),(.030,.020),(.012,.030),(.010,.040),(0,.040)],.006,56,6),m('brass'),t=b); t=LAMP+(0,0,.092); put(me,tube([b+(0,0,.03),b+(.012,.004,.22),b+(.016,.006,.42),(b+t)/2+(.020,.012,.345),t+(.022,.012,.075),t+(0,0,.038),t+(0,0,.0)],.0062,18,12),m('brass')); put(me,lathe([(0,-.014),(.017,-.010),(.017,.010),(.008,.018),(0,.018)],.005,28),m('brass'),t=t)
    # 灯罩：奶白的整片罩子，越靠灯泡越亮
    h=.080; zz=np.linspace(-1,1,60); r=.118-.052*(zz*.5+.5)-.006*np.cos(zz*np.pi/2); a=np.linspace(0,2*np.pi,97)
    G=np.stack([np.outer(r,np.cos(a)),np.outer(r,np.sin(a)),np.repeat((zz*h)[:,None],97,1)],-1); v,f,n=sheet(G,.004); c=v[f].mean(1); t_=np.exp(-((c[:,2]-.004)/.052)**2); i=np.clip((t_*(SHN-1)).round().astype(int),0,SHN-1); ids=np.array([m(f'shade{j}') for j in range(SHN)]); vv,ff,nn=move((v,f,n),Ry(rad(9)),LAMP); me.add(vv,ff,ids[i],nn)
    s=X.sphere(24,16); put(me,(s[0]*(.026,.026,.032),s[1],s[0]),m('bulb'),t=LAMP+(0,0,.012))
    for e,k in ((-1,.1185),(1,.0665)): t2=np.linspace(0,2*np.pi,72,endpoint=False); C=np.stack([k*np.cos(t2),k*np.sin(t2),0*t2+e*h],1); w=np.linspace(0,2*np.pi,9)[:-1]; V=C[:,None]+.0032*(np.cos(w)[None,:,None]*np.stack([np.cos(t2),np.sin(t2),0*t2],1)[:,None]+np.sin(w)[None,:,None]*np.array([0,0,1.])); Nn=(V-C[:,None])/.0032; I=quadidx(73,8,True)%(72*8); put(me,fix(V.reshape(-1,3),I,Nn.reshape(-1,3)),m('brass'),Ry(rad(9)),LAMP)
def mug(me,M,p,mat,r=.036,h=.082,ang=0,full=True,band=None):
    m=lambda n:M['xc_'+n]; put(me,lathe([(0,0),(r*.82,0),(r,h*.25),(r,h),(r-.0045,h),(r-.0045,h*.25),(r*.7,.006),(0,.006)],[0,.008,.02,.0021,.0021,.015,.01,0],56),m(mat),t=p); R=Rz(ang); put(me,tube([(r-.004,0,h*.80),(r+.018,0,h*.82),(r+.027,0,h*.52),(r+.014,0,h*.26),(r-.003,0,h*.24)],[.0052,.0050,.0048,.0050,.0056],14),m(mat),R,p)
    if full: v,f,n=disc(r-.005,40); put(me,(v,f,n),m('coffee'),t=np.array(p)+(0,0,h*.80))
    if band: put(me,lathe([(r+.0004,h*.52),(r+.0009,h*.53),(r+.0009,h*.70),(r+.0004,h*.71)],0,56),m(band),t=p)
def deskstuff(me,M):
    m=lambda n:M['xc_'+n]; mug(me,M,D(.545,-.225),'glaze',.038,.080,-2.3,True); 
    put(me,lathe([(0,0),(.052,0),(.074,.009),(.072,.011),(.050,.0035),(0,.0035)],.002,56),m('ceramic'),t=D(.765,-.245))
    for (a,b,z,r) in ((-.016,.012,.0035,0),(.022,-.010,.0035,.5),(.0,.010,.016,1)):
        c=D(.765+a,-.245+b,z); put(me,lathe([(0,0),(.024,0),(.0265,.006),(.019,.0115),(0,.013)],.004,32),m('book7'),t=c); g=np.random.default_rng(int(r*4)+3)
        for _ in range(7): a_,q=g.uniform(0,6.28),g.uniform(.003,.019); s=X.sphere(10,7); put(me,(s[0]*.0033,s[1],s[0]),m('coffee'),t=c+(q*np.cos(a_),q*np.sin(a_),.0117))
    # 摊开的本子和铅笔
    c=D(.865,-.075); R=RD@Rz(.32)
    for s in (-1,1):
        w,h=.078,.108; x=np.linspace(0,1,16)[:,None]; y=np.linspace(-h,h,8)[None]; G=np.stack([s*w*x+0*y,y+0*x,.004+.0085*np.sin(np.pi*np.clip(x,0,1)**.55)*(1-.35*x)+0*y],-1); put(me,sheet(G),m('paper'),R,c); put(me,rbox((w/2+.003,h+.004,.0022),.002,1),m('book0'),R,c+R@np.array([s*(w/2+.001),0,.0022]))
        for i in range(8):
            if s>0 and i>4: break
            L=.052*[1,.9,1,.6,.95,1,.8,.5][i]; xx=np.linspace(.16,.16+L/w,8)[:,None]; yy=np.array([-.0008,.0008])[None]+.082-i*.021; put(me,sheet(np.stack([s*w*xx+0*yy if s>0 else -w*(1.0-xx+.02)+0*yy,yy+0*xx,.0047+.0085*np.sin(np.pi*np.clip(xx if s>0 else (1.02-xx),0,1)**.55)*(1-.35*(xx if s>0 else 1.02-xx))+0*yy],-1)),m('inkline'),R,c)
    pencil(me,M,c+R@np.array([.030,.02,.0165]),R@Rz(.75))
    # 笔筒
    c=D(1.085,.300); put(me,lathe([(0,0),(.034,0),(.034,.095),(.030,.095),(.030,.004),(0,.004)],.003,40),m('terra'),t=c)
    for i,(a,t,l) in enumerate(((.3,.20,.17),(1.7,.16,.155),(2.9,.22,.18),(4.4,.17,.15),(5.4,.12,.165))): R=Rz(a)@Ry(t); pencil(me,M,c+(0,0,.008)+R@np.array([0,0,l/2]),R@Ry(-np.pi/2),l,i)
    # 一摞纸和书，便签
    c=D(.985,.285); z=0; g=np.random.default_rng(8)
    for i in range(5): t=[.022,.016,.026,.012,.018][i]; R=RD@Rz(g.uniform(-.25,.25)); put(me,rbox((.082-.004*i,.060,t/2),.003,2),m(f'book{[4,1,6,11,3][i]}'),R,c-(0,.0,0)+Dl*.0+(0,0,z+t/2)); put(me,rbox((.082-.004*i-.0,.0585,t/2-.0028),.001,1),m('paper2'),R,c+R@np.array([.0025,-.0028,0])+(0,0,z+t/2)); z+=t
    for i,(s,l,a,k) in enumerate(((.70,-.105,.5,'noteY'),(.655,-.275,-.35,'noteB'))):
        G=np.array([[(x,y,.0008+.010*max(0,(y+.01)/.028)**2) for y in np.linspace(-.024,.024,8)] for x in np.linspace(-.024,.024,5)]); put(me,sheet(G,.0004),m(k),RD@Rz(a),D(s,l)); 
        for j in range(3): put(me,rbox((.014-.003*j,.0007,.0002),.0001,1),m('inkline'),RD@Rz(a),D(s,l,.0014)+RD@Rz(a)@np.array([-.003,-.004-j*.0065,0]))
    ball(me,M,D(.93,-.245,.019),.020,1); ball(me,M,D(.335,-.285,.016),.017,2)
def ball(me,M,p,r,seed):
    """揉成团的纸"""
    g=np.random.default_rng(seed); s=X.sphere(26,18); d=s[0]; q=sum(np.abs(np.sin(d@g.normal(0,4.5,3)+g.uniform(0,6)))*.10 for _ in range(4)); v=d*(r*(.74+q))[:,None]; v0,f=v[s[1]].reshape(-1,3),np.arange(len(s[1])*3).reshape(-1,3); me.add((v0+p).astype(np.float32),f,M['xc_paper'])
def pencil(me,M,c,R,l=.16,k=0):
    m=lambda n:M['xc_'+n]; put(me,tube([(-l/2,0,0),(l/2-.018,0,0)],.0036,6,1),m(['noteY','book0','book3','keyC','noteB'][k%5]),R,c); put(me,lathe([(.0036,0),(.0009,.017),(0,.018)],.0004,12),m('cream'),R@Ry(np.pi/2),c+R@np.array([l/2-.018,0,0])); put(me,tube([(-l/2-.008,0,0),(-l/2+.002,0,0)],.0039,12,1),m('pinR'),R,c)
def stool(me,M):
    m=lambda n:M['xc_'+n]; c=O+(0,0,0); t=SEAT; put(me,lathe([(0,-.045),(.170,-.045),(.188,-.022),(.176,-.004),(.10,.0015),(0,-.002)],[0,.018,.022,.02,.05,0],64,8),m('cushA'),t=c+(0,0,t)); put(me,lathe([(0,-.075),(.165,-.075),(.170,-.046),(0,-.046)],.008,64),m('oakside'),t=c+(0,0,t))
    for i in range(3): a=.5+i*2*np.pi/3; u=np.array([np.cos(a),np.sin(a),0]); put(me,tube([c+u*.115+(0,0,t-.07),c+u*.185+(0,0,Z0+.004)],[.019,.013],18,1),m('oakside')); b=a+2*np.pi/3; w=np.array([np.cos(b),np.sin(b),0]); put(me,tube([c+u*.165+(0,0,Z0+.10),c+w*.165+(0,0,Z0+.10)],.008,12,1),m('oakside'))

# ── 窗台上的小植物 ──
def plant(me,M,p,s=1.,kind=0,seed=1,pot='terra'):
    m=lambda n:M['xc_'+n]; p=np.array(p,float); g=np.random.default_rng(seed)
    put(me,lathe(np.array([(0,0),(.036,0),(.048,.070),(.054,.070),(.054,.088),(.047,.088),(.044,.074),(0,.074)])*s,.003,48),m(pot),t=p); v,f,n=disc(.046*s,30); put(me,(v,f,n),m('soil'),t=p+(0,0,.076*s))
    if pot=='terra': put(me,lathe(np.array([(0,0),(.052,0),(.060,.010),(.057,.011),(.050,.003),(0,.003)])*s,.002,48),m(pot),t=p-(0,0,.0))
    N=15 if kind==0 else 9
    for i in range(N):
        a=i*2.399+g.uniform(-.2,.2); q=i/N; h=s*(.045+.13*(1-q)*g.uniform(.8,1.15)); o=s*(.035+.045*q); b=p+(np.cos(a)*.012*s,np.sin(a)*.012*s,.074*s); e=b+(np.cos(a)*o,np.sin(a)*o,h); put(me,tube([b,b*.5+e*.5+(np.cos(a)*-.004,0,.012*s),e],[.0026*s,.0022*s,.0016*s],8,5),m('stem')); L=s*g.uniform(.052,.078); put(me,leaf(L,L*.36,g.uniform(.5,1.2),.22,12,9,thick=.0008),m(['leafA','leafC','leafA'][i%3]),Rz(a+g.uniform(-.3,.3))@Ry(-.55+.75*q)@Rx(g.uniform(-.3,.3)),e)
def bigplant(me,M,p):
    m=lambda n:M['xc_'+n]; p=np.array(p,float); g=np.random.default_rng(5); put(me,lathe([(0,0),(.115,0),(.145,.10),(.150,.25),(.138,.25),(.132,.21),(0,.21)],.012,64),m('ceramic'),t=p); put(me,lathe([(.1475,.150),(.1500,.152),(.1512,.185),(.1500,.187)],0,64),m('glaze'),t=p); v,f,n=disc(.133,30); put(me,(v,f,n),m('soil'),t=p+(0,0,.212))
    for i in range(13):
        a=i*2.399+.4; q=i/13; h=.42+.62*(1-q)+g.uniform(-.05,.05); o=.10+.26*q; b=p+(np.cos(a)*.03,np.sin(a)*.03,.21); e=b+(np.cos(a)*o,np.sin(a)*o,h); put(me,tube([b,b*.45+e*.55+(np.cos(a)*-.03,np.sin(a)*-.03,.08),e],[.0075,.006,.0042],10,6),m('stem')); L=g.uniform(.24,.33); put(me,leaf(L,L*.34,g.uniform(.7,1.3),.18,20,11,thick=.0014),m(['leafA','leafB','leafB'][i%3]),Rz(a+g.uniform(-.25,.25))@Ry(-.35+.7*q)@Rx(g.uniform(-.35,.35)),e)

# ── 书架 ──
def books(me,M,x0,x1,y,z,seed,hmax=.25,back=.0,lean=True):
    m=lambda n:M['xc_'+n]; g=np.random.default_rng(seed); x=x0; prev=-1
    while True:
        w=g.uniform(.016,.044); h=hmax*g.uniform(.68,.98); d=g.uniform(.13,.18)
        if x+w>x1: break
        k=int(g.integers(12)); k=k if k!=prev else (k+5)%12; prev=k; tl=0
        if lean and x+w+.05>x1: tl=-.16; x+=.018
        R=Ry(tl); c=np.array([x+w/2,y-.135+d/2+g.uniform(0,.018),z+h/2+abs(tl)*w/2]); put(me,rbox((w/2-.0005,d/2,h/2),min(.0045,w*.2),2),m(f'book{k}'),R,c)
        q=g.random(); lab='book2' if k not in (2,11) else 'book0'
        if q<.45: 
            for e in ((.30,.33) if q<.2 else (.36,)): put(me,rbox((w/2+.0002,.004,.0035),.001,1),m('brass' if q<.1 else lab),R,c+R@np.array([0,-d/2+.0036,h*e]))
        elif q<.75: put(me,rbox((w/2*.62,.002,h*.11),.0012,1),m(lab),R,c+R@np.array([0,-d/2-.0002,h*.20]))
        x+=w
    return x
def shelf(me,M):
    m=lambda n:M['xc_'+n]; x0,x1,yb,yf=-1.52,-.52,3.185,2.88; zs=[-1.17,-.83,-.50,-.17,.15,.46]; yc,hy=(yb+yf)/2,(yb-yf)/2
    for x in (x0,x1): put(me,rbox((.014,hy,(.475-Z0)/2),.004,2),m('walnut'),t=(x,yc,(.475+Z0)/2))
    for i,z in enumerate(zs): put(me,rbox(((x1-x0)/2+(.018 if i==5 else -.012),hy+(.012 if i==5 else -.004),.013),.005,2),m('walnut'),t=((x0+x1)/2,yc-(.006 if i==5 else 0),z-.013))
    put(me,rbox(((x1-x0)/2,.005,(.46-Z0)/2),.002,1),m('walnut2'),t=((x0+x1)/2,yb-.004,(.46+Z0)/2)); put(me,rbox(((x1-x0)/2,.010,.035),.004),m('walnut'),t=((x0+x1)/2,yf+.02,Z0+.04)); yy=2.98; g=np.random.default_rng(2)
    books(me,M,-.97,-.56,yy,zs[4],21,.24); books(me,M,-1.49,-1.36,yy,zs[4],22,.23,lean=False)
    books(me,M,-1.49,-1.02,yy,zs[3],23,.27); books(me,M,-1.49,-1.10,yy,zs[2],25,.28); books(me,M,-.80,-.56,yy,zs[2],26,.25); books(me,M,-1.49,-.95,yy,zs[1],27,.27); books(me,M,-1.2,-.56,yy,zs[0],28,.28)
    # 横着摞的书、罐子、盒子、地球仪
    z=zs[3]
    for i in range(6): t=g.uniform(.016,.034); put(me,rbox((.105-.004*i,.075,t/2),.004,2),m(f'book{[8,1,5,0,10,7][i]}'),Rz(g.uniform(-.12,.12)),(-.80,2.985,z+t/2)); z+=t
    mug(me,M,(-.80,2.98,z),'ceramic',.034,.070,-.6,False); put(me,rbox((.075,.09,.075),.012,3),m('book1'),Rz(.06),(-.96,3.0,zs[2]+.075)); put(me,rbox((.078,.093,.014),.007,3),m('book2'),Rz(.06),(-.96,3.0,zs[2]+.158))
    c=np.array([-.72,2.985,zs[1]]); put(me,lathe([(0,0),(.055,0),(.05,.012),(.010,.022),(.008,.05),(0,.05)],.005,40),m('brass'),t=c); s=X.sphere(48,32); put(me,(s[0]*.085,s[1],s[0]),m('art8'),t=c+(0,0,.14)); a=np.linspace(-1.9,1.9,24); put(me,tube(np.stack([.096*np.cos(a),0*a,.096*np.sin(a)],1),.004,10,1),m('brass'),Rz(.5)@Ry(.4),c+(0,0,.14))
    # 顶上：盒子、陶瓶、垂下来的绿植、卷着的图纸
    zt=.462; put(me,rbox((.13,.10,.055),.008,3),m('cushB'),Rz(.05),(-1.33,3.03,zt+.055)); put(me,rbox((.105,.085,.045),.008,3),m('book3'),Rz(-.10),(-1.32,3.03,zt+.156)); put(me,lathe([(0,0),(.042,0),(.066,.055),(.050,.125),(.020,.165),(.026,.205),(.020,.205),(.014,.165),(0,.16)],[0,.01,.05,.05,.02,.003,.003,.01,0],56,8),m('glaze'),t=(-1.03,3.0,zt)); plant(me,M,(-.70,2.99,zt),1.35,0,9,'ceramic')
    for i in range(9):
        a=g.uniform(-2.7,-.4); L=g.uniform(.16,.44); b=np.array([-.70+.05*np.cos(a),2.99+.05*np.sin(a),zt+.115]); e=b+np.array([np.cos(a)*.09,min(np.sin(a)*.10,-.06),-L]); mid=b+np.array([np.cos(a)*.085,min(np.sin(a)*.11,-.055)-.02,.0]); put(me,tube([b,mid,mid*.5+e*.5+(0,-.01,0),e],.0022,7,7),m('stem'))
        for j in range(int(L/.034)): t=(j+.6)/(L/.034); q=mid*(1-t)+e*t+(0,-.010,0); l_=g.uniform(.034,.050); put(me,leaf(l_,l_*.42,.6,.2,8,7),m(['leafA','leafC','leafB'][j%3]),Rz(a+(1 if j%2 else -1)*g.uniform(.5,1.3))@Ry(.5+.4*g.random()),q)
    # 小夜灯：纸灯笼一样的小圆灯
    c=NIGHT; s=X.sphere(40,28); v,f=s; k=np.clip((9*(.25+.75*np.exp(-((v[f].mean(1)[:,2]+.1)/.62)**2))).round().astype(int),0,9); me.add((v*(.052,.052,.050)+c+(0,0,.0)).astype(np.float32),f,np.array([m(f'night{i}') for i in range(10)])[k],v); put(me,lathe([(0,0),(.034,0),(.030,.012),(.018,.018),(0,.018)],.004,36),m('walnut2'),t=(c[0],c[1],zs[3])) if False else None

# ── 墙上的画、软木板、彩旗 ──
def frameit(me,M,c,w,h,mat='walnut',mt=.028):
    m=lambda n:M['xc_'+n]; c=np.array(c,float); b=.016
    for s in (-1,1): put(me,rbox((w+b,.014,b),.005,3),m(mat),t=c+(0,-.012,s*h)); put(me,rbox((b,.014,h+b),.005,3),m(mat),t=c+(s*w,-.012,0))
    me.quads([[c+(-w,-.004,-h),c+(w,-.004,-h),c+(w,-.004,h),c+(-w,-.004,h)]],m('paper'))
    def T(P,k,o): v,f,n=poly(P); put(me,(v,f,n),m(k),Rx(np.pi/2),c+(0,-.0045-o*.0006,0))
    def dsc(x,z,r,k,o,sq=1.): v,f,n=disc(r,48,sq); put(me,(v,f,n),m(k),Rx(np.pi/2),c+(x,-.0045-o*.0006,z))
    return w-mt,h-mt,T,dsc
def pictures(me,M):
    m=lambda n:M['xc_'+n]; ln=lambda x,z:np.stack([x,0*x+z],1); yw=Y1-.004
    # 大画：月亮、远山、一层层海浪
    w,h,T,dsc=frameit(me,M,(.36,yw,.36),.27,.21); x=np.linspace(-w,w,90)
    for i in range(5): a=h-2*h*.62*i/5; T((ln(x,a),ln(x,a-2*h*.62/5-.002)),f'art{i}',i*.2)
    dsc(.085,.060,.036,'art6',2); T((np.stack([x,-.035+.045*np.exp(-((x+.12)/.07)**2)+.03*np.exp(-((x-.02)/.05)**2)+.006*np.sin(x*60)],1),ln(x,-h*.40)),'art1',3)
    for i,k in enumerate(('art3','art8','art7','art0')): zz=-.045-.034*i; T((np.stack([x,zz+.010*np.sin(x*(38-5*i)+i*1.7)+.004*np.sin(x*90+i)],1),ln(x,-h)),k,4+i); T((np.stack([x,zz+.010*np.sin(x*(38-5*i)+i*1.7)+.004*np.sin(x*90+i)],1),np.stack([x,zz-.0035*(1+np.sin(x*20+i*2))+.010*np.sin(x*(38-5*i)+i*1.7)+.004*np.sin(x*90+i)],1)),'art9',4.5+i)
    # 小画：一只圆耳朵的小家伙
    w,h,T,dsc=frameit(me,M,(.88,yw,.50),.105,.130,'brass'); x=np.linspace(-w,w,40); T((ln(x,h),ln(x,-h)),'art5',0)
    for s in (-1,1): dsc(s*.044,.030,.016,'art2',1)
    dsc(0,0,.054,'art2',2,.88); dsc(0,-.016,.026,'art9',3,.62); dsc(0,-.007,.008,'art0',4,.7); [dsc(s*.024,.010,.0052,'art0',4) for s in (-1,1)]; T((np.stack([x,-h*.62+.012*np.sin(x*55)],1),ln(x,-h)),'art8',3)
    # 小画：几个圆和线
    w,h,T,dsc=frameit(me,M,(.88,yw,.155),.115,.105,'walnut'); x=np.linspace(-w,w,20); T((ln(x,h),ln(x,-h)),'art9',0); dsc(-.022,.012,.042,'art10',1); dsc(.030,-.018,.030,'art11',2); T((ln(x*.8,-.042),ln(x*.8,-.047)),'art0',3); T((ln(x*.5,-.054),ln(x*.5,-.058)),'art0',3)
    # 软木板和便签
    c=np.array([.36,yw,-.155]); W,H=.30,.185; me.quads([[c+(-W,-.006,-H),c+(W,-.006,-H),c+(W,-.006,H),c+(-W,-.006,H)]],m('cork')); 
    for s in (-1,1): put(me,rbox((W+.012,.012,.012),.004,2),m('oakside'),t=c+(0,-.010,s*H)); put(me,rbox((.012,.012,H+.012),.004,2),m('oakside'),t=c+(s*W,-.010,0))
    g=np.random.default_rng(11); L=[(-.23,.10,'noteY',.036),(-.145,.115,'noteP',.034),(-.235,.005,'paper',.042),(-.13,.02,'noteB',.036),(-.045,.09,'paper2',.050),(.055,.12,'noteY',.034),(.14,.10,'noteG',.036),(.235,.105,'noteP',.036),(-.03,-.035,'noteY',.036),(.06,.02,'paper',.044),(.165,.0,'noteB',.040),(.245,.01,'noteY',.034),(-.22,-.105,'noteG',.036),(-.12,-.09,'paper',.046),(.05,-.105,'noteP',.036),(.145,-.10,'paper2',.046),(.24,-.095,'noteB',.034)]
    for x_,z_,k,s in L:
        a=g.uniform(-.16,.16); G=np.array([[(x,-.0015-.010*max(0,(s*.6-z)/(2*s))**2,z) for z in np.linspace(-s*1.05,s*1.05,7)] for x in np.linspace(-s,s,4)]); R=Ry(a); p=c+(x_,-.007,z_); put(me,sheet(G),m(k),R,p); s2=X.sphere(12,8); put(me,(s2[0]*.0058,s2[1],s2[0]),m(['pinR','brass','book3'][g.integers(3)]),t=p+R@np.array([0,-.005,s*.8]))
        for j in range(3): l=s*g.uniform(.35,.72); put(me,rbox((l,.0003,.0014),.0002,1),m('inkline'),R,p+R@np.array([-s*.76+l,-.0035-.0025*j,s*.42-j*s*.42]))
    # 彩旗
    P=[(X0,Y1-.03,1.02),(-.75,Y1-.05,.80),(.05,Y1-.05,.90),(.75,Y1-.05,.76),(X1,Y1-.03,.98)]; from scipy.interpolate import CubicSpline; cs=CubicSpline(np.linspace(0,1,5),P); put(me,tube(cs(np.linspace(0,1,60)),.0028,8,1),m('cream2'))
    for i in range(19): t=(i+.5)/19; p=cs(t); d=nrm(cs(t+.01)-p); w_,h_=.058,.105; G=np.array([[(-w_+2*w_*u*(1-v)+w_*v,-.004*np.sin(v*3+i)-.012*v*np.sin(i*1.9),-h_*v) for v in np.linspace(0,1,8)] for u in np.linspace(0,1,5)]); put(me,sheet(G),m(['book0','book1','book2','book3','cushA','art8'][i%6]),np.stack([d,[0,1,0],[0,0,1]],1),p)
    # 左墙的小架子和右墙的钩子
    put(me,rbox((.075,.22,.011),.005),m('walnut'),t=(X0+.075,2.55,.02)); 
    for y,kd in ((2.42,1),(2.70,4)): plant(me,M,(X0+.080,y,.031),.85,0,kd,'ceramic' if kd==1 else 'terra')
    mug(me,M,(X0+.07,2.56,.031),'glaze',.033,.072,.8,False)
def armchair(me,M,p,a):
    m=lambda n:M['xc_'+n]; R=Rz(a); p=np.array(p,float); T=lambda *q:p+R@np.array(q,float); put(me,rbox((.30,.28,.09),.060,6),m('chair'),R,T(0,0,.27)); put(me,rbox((.245,.24,.055),.050,6),m('chair'),R,T(0,-.03,.385)); put(me,rbox((.29,.075,.30),.072,7),m('chair'),R@Rx(-.16),T(0,.27,.56)); 
    for s in (-1,1): put(me,rbox((.070,.27,.155),.065,7),m('chair'),R,T(s*.315,-.01,.36)); [put(me,tube([T(s*.24,k*.20,.20),T(s*.26,k*.23,.003)],[.018,.012],16,1),m('oakside')) for k in (-1,1)]
    s=X.sphere(48,32); d=s[0]; v=np.sign(d)*np.abs(d)**.62*np.array([.165,.055,.150]); v[:,1]*=1-.25*(np.abs(v[:,0]/.165)**2+np.abs(v[:,2]/.150)**2)*.8; put(me,(v,s[1],X_n(v,s[1])),m('cushB'),R@Rx(-.32)@Ry(.35),T(-.06,.115,.545))
def X_n(v,f):
    n=np.zeros_like(v); t=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); [np.add.at(n,f[:,k],t) for k in range(3)]; n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12); return n*np.sign((n*v).sum(1).mean())
def floorstuff(me,M):
    m=lambda n:M['xc_'+n]; c=np.array([.05,1.75,Z0])
    for i,(r,k) in enumerate(((1.02,0),(.93,1),(.89,2),(.72,1),(.68,0),(.50,4),(.45,3),(.25,1))): Q,N=rrect(r*1.12,r*.82,r*.80,14); put(me,plate(Q,N,.008+.0010*i,.004,4),m(f'rug{k}'),t=c)
    armchair(me,M,(.93,2.42,Z0),-.55); bigplant(me,M,(1.18,2.93,Z0)); g=np.random.default_rng(4); z=Z0
    for i in range(9): t=g.uniform(.02,.04); put(me,rbox((.12-.003*i,.085,t/2),.004,2),m(f'book{[4,0,2,3,9,1,6,5,8][i]}'),Rz(g.uniform(-.25,.25)),(.18,2.98,z+t/2)); z+=t
    put(me,rbox((.17,.14,.11),.006),m('book7'),Rz(.12),(-.20,3.0,Z0+.11)); put(me,rbox((.025,.142,.1105),.004),m('paper2'),Rz(.12),(-.20,3.0,Z0+.1105))
    for i,(x,y) in enumerate(((-.62,2.35),(-.42,2.62),(.42,2.72),(.18,2.5))): ball(me,M,(x,y,Z0+.035),.032,20+i)
    c=np.array([-.62,2.10,Z0]); put(me,lathe([(0,.0),(.095,0),(.125,.26),(.120,.26),(.092,.006),(0,.006)],.004,56),m('iron'),t=c); [ball(me,M,c+(.05*np.cos(i*2.1),.05*np.sin(i*2.1),.21+.03*(i%2)),.042,30+i) for i in range(5)]
def static(mesh,M):
    """屋里不动的全部"""
    for fn in (shell,curtains,desk,keyboard,computer,lamp,deskstuff,stool,shelf,pictures,floorstuff): fn(mesh,M)
    plant(mesh,M,(-.545,.115,-HH+.014),1.25,0,3); mug(mesh,M,(.600,.13,-HH+.014),'ceramic',.034,.074,-2.6,False,'glaze')

# ── 会动的：小水獭 ──
R0=Rz(rad(YAW))
def _w(v): return (v*X.S)@R0.T+np.array([O[0],O[1],OZ])
def build(f,M,shutter=.5,lod=0):
    """第 f 帧的小水獭，返回 (Mesh, 快门合上时的顶点)。lod=1 是远处用的省面版"""
    from engine import Mesh
    me=Mesh(); T=np.array([M[k] for k in B0]); nx=[]; a=X.posed(f%PERIOD,lod); b=X.posed((f+shutter)%PERIOD,lod)
    for (v,fc,n,l),(v2,_,_,_) in zip(a,b): me.add(_w(v),fc,T[l] if isinstance(l,np.ndarray) else M['xc_'+l],n@R0.T); nx.append(_w(v2))
    return me,np.concatenate(nx).astype(np.float32)

# ── 灯 ──
def lights():
    from engine import LIGHT
    L=[]
    def add(c,n,hw,hh,col,expo=1,glow=0): l=np.zeros((),LIGHT); n=nrm(n); u=np.cross(n,(0,0,1)); u=nrm(u) if np.linalg.norm(u)>1e-3 else np.array([1.,0,0]); l['c'],l['n'],l['u'],l['hw'],l['hh'],l['col'],l['expo'],l['glow']=c,n,u,hw,hh,col,expo,glow; L.append(l)
    warm=np.array([1,.60,.28]); face=O+(.10,-.06,OZ+.70*X.S)
    add(LAMP+(0,0,-.088),(-.18,.02,-1),.070,.070,warm*62,1.2)                      # 灯罩下口：桌面、手、键盘
    k=nrm(face-LAMP); add(LAMP+k*.125,k,.085,.070,warm*30,1.)                       # 罩子朝它这一面：脸
    add(LAMP+(0,.125,0),(0,1,.05),.09,.07,warm*13); add(LAMP+(.125,-.02,0),(1,-.1,0),.09,.07,warm*9); add(LAMP+(-.05,-.125,0),(-.35,-1,0),.09,.07,warm*7); add(LAMP+(0,0,.092),(0,0,1),.045,.045,warm*30)
    R=Rz(rad(-50)); s=D(.660,.255,.103+.166)+R@np.array([0,-.090,0]); add(s,R@np.array([0,-1,.10]),.118,.082,np.array([.36,.72,1.])*13,1.3)       # 屏幕光
    for n in ((1,-.6,.1),(-.8,-.6,.1),(0,-.3,1),(.2,-.4,-1)): add(NIGHT+nrm(n)*.058,n,.035,.035,warm*np.array([1,.86,.7])*11)                       # 小夜灯
    add((-1.15,2.0,1.15),(.52,-.55,-.72),.16,.16,np.array([.50,.66,1.])*10,3)      # 它背后一点冷轮廓光
    add((0,-.03,0),(0,-1,0),.78,.60,warm*1.5,1,1)                                  # 漏到窗外去的光
    return np.array(L,LIGHT)
