"""冲进去：贴着那句亮着的话往屏幕里冲，字从两边掠过，又追到前面领路；镜头跟着它们穿过八层机器，冷蓝一路变到蜜色，冲出圆口就是大厅。
坐标：隧道沿 +y，屏幕在 y=0，第 i 层在 y=层距*(i+1)，出口在最后。固定的机器只建一次，每帧只算字块、灯和相机。"""
from common import *
import os
import cv2, os, sys
根=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if 根+'/desk' not in sys.path: sys.path.append(根+'/desk')
from PIL import Image, ImageDraw, ImageFont
点=T.点['冲进去'];层帧=点['层'];入屏=点['入屏'];出口帧=点['出口'];长=T.长度['冲进去']
层距=17.;层Y=[层距*(i+1)+4 for i in range(8)];出口Y=层Y[-1]+22.
话=T.问话;屏宽=8.;屏高=屏宽*1640/2880
def 色(t): # 冷蓝 → 靛 → 紫红 → 蜜
    k=[0,.36,.62,.82,1.];c=np.array([[.10,.42,1.],[.26,.30,1.],[.78,.27,.72],[1.,.42,.24],[1.,.56,.17]]);return np.stack([np.interp(t,k,c[:,j]) for j in range(3)],-1)
def 层t(y): return np.clip((np.asarray(y,float)-层Y[0])/(层Y[-1]-层Y[0]),0,1)
# ---- 零件 ----
def 旋(P,闭=(True,True)):
    """网格点阵 → 网格号。法线按面积累加，朝外"""
    m,n=P.shape[:2];Q=P.reshape(-1,3);i,j=np.meshgrid(np.arange(m if 闭[0] else m-1),np.arange(n if 闭[1] else n-1),indexing='ij');i2=(i+1)%m;j2=(j+1)%n;a,b,c,d=i*n+j,i*n+j2,i2*n+j,i2*n+j2
    F=np.concatenate([np.stack([a,b,c],-1).reshape(-1,3),np.stack([b,d,c],-1).reshape(-1,3)])
    if np.einsum('ij,ij->',Q[F[:,0]],np.cross(Q[F[:,1]],Q[F[:,2]]))<0: F=F[:,::-1]
    fn=np.cross(Q[F[:,1]]-Q[F[:,0]],Q[F[:,2]]-Q[F[:,0]]);N=np.zeros_like(Q)
    for k in range(3): np.add.at(N,F[:,k],fn)
    l=np.linalg.norm(N,axis=1,keepdims=True);N=np.where(l>1e-12,N/(l+1e-12),Q/(np.linalg.norm(Q,axis=1,keepdims=True)+1e-9));return rt.mesh(Q,N,Q*.4,F)
幂=lambda x,e:np.sign(x)*np.abs(x)**e
def 环体(R,a,b,e=1.,n=128,m=22,波=None): # 主轴 y；a 径向半厚，b 轴向半厚；e 小就方
    u=np.linspace(0,2*np.pi,m,endpoint=False);v=np.linspace(0,2*np.pi,n,endpoint=False);U,V=np.meshgrid(u,v,indexing='ij');r=R+a*幂(np.cos(U),e)
    if 波: r=r+波(V)
    return 旋(np.stack([r*np.cos(V),b*幂(np.sin(U),e),r*np.sin(V)],-1))
def 块体(x,y,z,e=.3,n=28,m=16,弯=None):
    u=np.linspace(-np.pi/2+1e-3,np.pi/2-1e-3,m);v=np.linspace(0,2*np.pi,n,endpoint=False);U,V=np.meshgrid(u,v,indexing='ij');P=np.stack([x*幂(np.cos(U),e)*幂(np.cos(V),e),y*幂(np.cos(U),e)*幂(np.sin(V),e),z*幂(np.sin(U),e)],-1)
    if 弯: P=弯(P)
    return 旋(P,(False,True))
def 管(C,r,m=10): # 沿曲线的管子
    t=np.gradient(C,axis=0);t/=np.linalg.norm(t,axis=1,keepdims=True);w=C*[1,0,1];w/=np.linalg.norm(w,axis=1,keepdims=True);b=np.cross(t,w);b/=np.linalg.norm(b,axis=1,keepdims=True);w=np.cross(b,t);u=np.linspace(0,2*np.pi,m,endpoint=False);return 旋((C[:,None]+r*(np.cos(u)[None,:,None]*w[:,None]+np.sin(u)[None,:,None]*b[:,None])),(False,True))
def 圈(网,n,R,y,a0=0.,缩=(1,1,1),色_=(.2,.2,.4),亮=0.,灯色=None,材=0,糙=.3,漆=.3,扭=0.,胶=.8,角=None):
    """把零件绕轴摆一圈。零件本地 x 沿圆周，y 沿隧道，z 朝轴心外"""
    a=(np.arange(n)*2*np.pi/n+a0) if 角 is None else 角;n=len(a);O=台.物(n,网,材,色_,糙,漆,1.,胶);c,s=np.cos(a),np.sin(a);z=np.zeros(n);o=np.ones(n)
    X=np.stack([s,z,-c],1);Y=np.stack([z,o,z],1);Zr=np.stack([c,z,s],1);ct,st=np.cos(扭),np.sin(扭);X,Y=X*ct+Y*st,Y*ct-X*st
    q=np.broadcast_to(np.asarray(缩,float).T if np.ndim(缩)>1 else np.asarray(缩,float)[:,None],(3,n));M=np.stack([X*q[0][:,None],Y*q[1][:,None],Zr*q[2][:,None]],2);p=Zr*np.reshape(R*o,(n,1));p[:,1]=y
    O[:,:12]=np.concatenate([M,p[:,:,None]],2).reshape(n,12);O[:,15]=亮;O[:,16:19]=色(层t(y)) if 灯色 is None else 灯色;return O
def 字体网(ch,h=1.,厚=.16):
    from skimage import measure
    n=132;f=ImageFont.truetype(os.environ['BW_HOME']+'/fonts/ChironGoRoundTC700.ttf',96);im=Image.new('L',(n,n),0);ImageDraw.Draw(im).text((n/2,n/2),ch,fill=255,font=f,anchor='mm');a=(np.asarray(im)>127).astype(np.uint8);d=cv2.distanceTransform(a,2,5)-cv2.distanceTransform(1-a,2,5);d=cv2.GaussianBlur(d,(0,0),.8)
    px=h/96;m=15;yy=np.linspace(-厚*1.25,厚*1.25,m);D=-d*px;q=np.abs(yy)-厚;r=.05;D3=np.stack([np.minimum(np.maximum(D+r,k+r),0)+np.hypot(np.maximum(D+r,0),np.maximum(k+r,0))-r for k in q],0) # y,z(下),x
    V,Fc,_,_=measure.marching_cubes(D3,0,spacing=(yy[1]-yy[0],px,px));P=np.stack([V[:,2]-n/2*px,V[:,0]+yy[0],n/2*px-V[:,1]],1)
    if np.einsum('ij,ij->',P[Fc[:,0]],np.cross(P[Fc[:,1]],P[Fc[:,2]]))<0: Fc=Fc[:,::-1]
    fn=np.cross(P[Fc[:,1]]-P[Fc[:,0]],P[Fc[:,2]]-P[Fc[:,0]]);N=np.zeros_like(P)
    for k in range(3): np.add.at(N,Fc[:,k],fn)
    return rt.mesh(P,N/(np.linalg.norm(N,axis=1,keepdims=True)+1e-9),P,Fc)
# ---- 机器 ----
暗=np.array([.10,.12,.30])
def 胶色(t,k=1.): return np.clip(.30*色(t)+暗*.9,.02,.8)*k
def 备(st):
    g=np.random.default_rng(5);A=[];加=A.append
    柱=块体(1,1,1,.55,14,9);球=块体(.4,.4,.4,1.,24,14);方=块体(1,1,1,.22,28,16);细环=环体(1,.012,.012,1.,128,8)
    # 外壳：一片片弯垫子，错落有缝，缝里漏光
    for k,y in enumerate(np.arange(5,出口Y-1,3.1)):
        t=float(层t(y));n=16;a=np.arange(n)*2*np.pi/n+(k%2)*np.pi/n;加(圈(方,n,10.2+g.uniform(-.7,.9,n),y+g.uniform(-.2,.2,n),角=a,缩=np.stack([np.full(n,1.75),np.full(n,1.32),g.uniform(.35,.8,n)],1),色_=胶色(t,.75),糙=.34,漆=.35))
        m=int(g.integers(5,9));b=g.choice(n,m,replace=False)*2*np.pi/n+(k%2)*np.pi/n+np.pi/n;加(圈(柱,m,9.7,y,角=b,缩=(.07,1.15,.07),亮=g.uniform(1.2,3.6,m),材=1)) # 缝里的光带
    # 密密的小灯柱：成簇长在壳上，朝轴心竖着
    n=5200;y=g.uniform(6,出口Y-2,n);a=np.round(g.uniform(0,2*np.pi,n)*26/np.pi/2*2)/52*2*np.pi+g.normal(0,.035,n);h=g.gamma(3.,.20,n)+.12;R=9.35-h*.5;b=(g.random(n)<.55)
    加(圈(柱,n,R,y,角=a,缩=np.stack([np.full(n,.055),np.full(n,.055),h],1),色_=(.16,.17,.38),糙=.3,漆=.4));O=圈(球,n,9.35-h*1.5-.06,y,角=a,缩=np.repeat(g.uniform(.16,.34,n)[:,None],3,1),亮=np.where(b,g.gamma(2.,1.4,n),.15),材=1);加(O)
    # 长缆：贴着壳一路往里跑，断断续续有光点
    for k in range(18):
        a0=k*2*np.pi/18+g.normal(0,.06);yy=np.linspace(4,出口Y-1,150);w=a0+.10*np.sin(yy*.09+g.uniform(0,6))+.05*np.sin(yy*.31+k);r=8.3+.35*np.sin(yy*.17+k*2.1);C=np.stack([r*np.cos(w),yy,r*np.sin(w)],1);rad=g.uniform(.07,.17);加(圈(管(C,rad),1,0,0,角=np.array([np.pi/2]),色_=(.17,.18,.42),糙=.25,漆=.6))
        j=np.arange(g.integers(0,6),150,6);加(np.concatenate([圈(球,1,r[q]-rad,yy[q],角=np.array([w[q]]),缩=(.22,.9,.22),亮=float(g.uniform(1.5,5)),材=1) for q in j]))
    # 八层，各不相同
    Y=层Y;tt=[float(层t(y)) for y in Y]
    def 光环(R,y,亮,粗=1.): O=圈(细环,1,0,y,缩=(R,R*粗,R),亮=亮,材=1);加(O)
    # 1 软胶大圈：五道胖圈往里收，圈缝一线冷光
    for j in range(5): 加(圈(环体(5.3-.32*j,.62,.52,.85),1,0,Y[0]-2.6+j*1.3,色_=胶色(0,1.5),漆=.6));光环(4.78-.32*j,Y[0]-1.95+j*1.3,5.5)
    # 2 涡轮：二十片弯叶
    叶=块体(.62,.10,1.9,.7,28,24,弯=lambda P:np.stack([P[:,:,0]*np.cos(P[:,:,2]*.45)-P[:,:,1]*np.sin(P[:,:,2]*.45)+.16*P[:,:,2]**2,P[:,:,0]*np.sin(P[:,:,2]*.45)+P[:,:,1]*np.cos(P[:,:,2]*.45),P[:,:,2]],-1))
    for q,(yo,rr) in enumerate(((-1.2,0),(1.4,.16))): 加(圈(叶,20,5.6,Y[1]+yo,rr,色_=胶色(tt[1],1.6),扭=.75*(1-2*q),漆=.7));加(圈(球,20,3.72,Y[1]+yo,rr+.03,缩=(.42,.42,.42),亮=7.,材=1))
    加(圈(环体(7.5,.35,2.4,.35),1,0,Y[1],色_=胶色(tt[1],.9),漆=.6));光环(7.1,Y[1]-2.6,5.);光环(7.1,Y[1]+2.6,5.)
    # 3 灯柱林：六圈密灯柱往轴心长
    for j in range(7):
        n=64;h=.55+.5*np.sin(np.arange(n)*2*np.pi/n*(4+j%3)+j)**2;加(圈(柱,n,6.6-h,Y[2]-2.7+j*.9,j*.049,np.stack([np.full(n,.085)]*2+[h],1),胶色(tt[2],1.4),漆=.6));加(圈(球,n,6.6-2*h-.1,Y[2]-2.7+j*.9,j*.049,(.40,.40,.40),亮=3.2+2.2*np.sin(np.arange(n)*.6+j)**2,材=1))
    加(圈(环体(7.0,.45,3.5,.3),1,0,Y[2],色_=胶色(tt[2],.9),漆=.5))
    # 4 齿块：两圈方胶块一进一出咬着，缝里是光
    for j,(yo,r) in enumerate(((-1.5,0),(1.5,np.pi/16))):
        n=16;加(圈(方,n,5.2+.55*(np.arange(n)%2),Y[3]+yo,r,(.78,.95,1.0),胶色(tt[3],1.7),漆=.5,糙=.3));加(圈(柱,n,4.9,Y[3]+yo,r+np.pi/16,(.05,.95,.42),亮=6.,材=1));加(圈(柱,n,4.16+.55*(np.arange(n)%2),Y[3]+yo,r,(.34,.07,.05),亮=4.5,材=1))
    # 5 绞缆：二十四根粗缆拧成一个收腰
    yy=np.linspace(-5.,5.,70)
    for sgn,rr0,nn in((1,4.3,14),(-1,4.95,14)):
        r=rr0+.10*yy**2;w=sgn*yy*.26;C=np.stack([r*np.cos(w),yy,r*np.sin(w)],1);mm=管(C,.21,12);l=管(C*[.952,1,.952],.045,8);a=np.arange(nn)*2*np.pi/nn
        for m_,c_,亮_,材_ in((mm,胶色(tt[4],1.7),0,0),(l,(0,0,0),6. if sgn>0 else 0,1)):
            if 材_ and sgn<0: continue
            O=台.物(nn,m_,材_,c_,.28,.6,1.,.8);c,s=np.cos(a),np.sin(a);O[:,0]=c;O[:,2]=-s;O[:,8]=s;O[:,10]=c;O[:,5]=1;O[:,7]=Y[4];O[:,15]=亮_;O[:,16:19]=色(tt[4]);加(O)
    # 6 花瓣：三重软瓣往外翻，芯子里透光
    瓣=块体(1.0,.16,1.45,.8,28,22,弯=lambda P:np.stack([P[:,:,0]*(1-.18*P[:,:,2]),P[:,:,1]+.34*(P[:,:,2]-.2)**2+.22*P[:,:,0]**2,P[:,:,2]],-1))
    for j in range(3): 加(圈(瓣,12,5.0+.55*j,Y[5]-1.5+j*1.5,j*np.pi/12,(1,1,1),胶色(tt[5],1.1),扭=.12,漆=.5));加(圈(球,24,4.1+.5*j,Y[5]-.9+j*1.5,j*.1,(.4,.4,.4),亮=4.,材=1))
    # 7 算珠：几串肚里有灯的软胶珠
    for j in range(5): n=20;加(圈(球,n,4.9+.35*abs(j-2),Y[6]-3.2+j*1.6,(j%2)*np.pi/n,(1.75,1.55,1.75),np.array([.62,.42,.40]),亮=.42+.4*np.sin(np.arange(n)*1.9+j)**2,漆=.6));光环(4.9+.35*abs(j-2)+.05,Y[6]-3.2+j*1.6,3.,2.)
    # 8 风琴管：长短不一的胶管围成喇叭口，管口亮着蜜光
    for j in range(4): n=30;h=1.05+.55*np.sin(np.arange(n)*2*np.pi/n*5+j*.9);加(圈(柱,n,7.0-h+.25*j,Y[7]-2.4+j*1.7,j*np.pi/n,np.stack([np.full(n,.30),np.full(n,.30),h],1),np.array([.55,.33,.36]),漆=.6));加(圈(球,n,7.0-2*h-.02+.25*j,Y[7]-2.4+j*1.7,j*np.pi/n,(.62,.62,.62),亮=6.,材=1))
    # 出口：一圈厚软唇
    加(圈(环体(6.6,1.35,1.5,.9),1,0,出口Y,色_=np.array([.40,.33,.62]),漆=.5));光环(5.15,出口Y-1.3,7.,1.8);光环(5.25,出口Y+1.0,6.,1.8);加(圈(环体(8.6,1.6,3.,.8),1,0,出口Y-3,色_=np.array([.22,.20,.44]),漆=.4))
    s=dict(静=np.concatenate(A),字=[字体网(c) for c in 话],环=细环);import over_crowd as 后镜;q=后镜.备(st);s['行'],s['词']=q['行'],q['词']
    # 屏幕贴图：玻璃框和发送键，字另做成立体的
    import screen as 屏;im=屏.问(5.,[],None);im=im.copy();x0,yb,x1,y1=屏.框
    im[int(屏.字中)-125:int(屏.字中)+125,int(屏.字左)+5:int(屏.字左)+60]=im[int(屏.字中),int(屏.字左)+200]
    bx,by,br=屏.钮;yy,xx=np.mgrid[0:屏.H,0:屏.W].astype(np.float32);q=np.clip(br-np.hypot(xx-bx,yy-by)+.5,0,1)[...,None];im=im*(1-q)+屏.琥珀*.62*q;m=np.zeros(im.shape[:2],np.float32);a=屏.箭头(150);m[int(by)-75:int(by)+75,int(bx)-75:int(bx)+75]=a;im=im*(1-m[...,None])+np.array([.05,.03,.02],np.float32)*m[...,None]
    s['图']=rt.tex(im.astype(np.float32));s['字宽']=屏.字号_/屏.W*屏宽;s['字x0']=(屏.字左/屏.W-.5)*屏宽;s['字z']=(.5-屏.字中/屏.H)*屏高;P,N_,_,F=H.转面(st.C['剖面']);py=(P@转角.T+移)[:,1];s['地']=rt.mesh(P,N_,P,F[(py[F]>出口Y+1.5).all(1)]);s['近']=S.沿途近集(st,[厅里(相机(f,s)[0]) for f in np.arange(63,72.6,.5)],8.5,420);return s
# ---- 出口接到大厅 ----  出口在离台心 135 处的半空，冲出来顺着看台俯冲，最后一帧正好落到「飞过人群」的起点
厅角=np.radians(8.5);出r=135.;出z=float(H.高(出r))+8.;转角=np.array([[np.cos(厅角),-np.sin(厅角),0],[np.sin(厅角),np.cos(厅角),0],[0,0,1.]]);移=np.array([0,出r+出口Y,-出z])
def 出厅(O): # 大厅坐标 → 隧道坐标
    M=O[:,:12].reshape(-1,3,4);M=np.einsum('ij,njk->nik',转角,M);M[:,:,3]+=移;O[:,:12]=M.reshape(-1,12);return O
def 厅里(p): return 转角.T@(np.asarray(p)-移)
def 厅灯(p,u,v,c,d,**k): return rt.light(tuple(转角@np.array(p)+移),tuple(转角@np.array(u)),tuple(转角@np.array(v)),c,tuple(转角@np.array(d)),**k)
def 相机y(f): return 线(f,[(-1,-6.4),(0,-6.15),(3,-5.0),(6,-2.6),(入屏,.2)]+[(a,y) for a,y in zip(层帧,层Y)]+[(出口帧,出口Y+.5),(64,出口Y+18.5),(72,出口Y+36),(74,出口Y+40.5)])
def 相机(f,s=None):
    y=float(相机y(f));w=float(ss(8,18,f)*(1-ss(52,62,f)));x=w*(.85*np.sin(f*.21)+.25*np.sin(f*.47));z=w*(.55*np.cos(f*.17+1.)+.2*np.sin(f*.39))+(1-ss(6,13,f))*s['字z']+float(线(f,[(57,0),(60,-2.),(64,float(H.高(出r-18.5))+7.5-出z),(72,float(H.高(出r-36))+2.9-出z),(74,float(H.高(出r-40.5))+2.7-出z)]))
    滚=float(线(f,[(0,0),(7,-.02),(14,.10),(22,-.13),(29,.12),(35,-.16),(40,.14),(45,-.12),(49,.10),(54,-.05),(62,.05),(72,.13)]))
    低=float(线(f,[(55,0),(63,-.36),(72,-.51)]));眼=np.array([x,y,z]);看=眼+np.array([-x*.045+w*.05*np.cos(f*.21),1.,-z*.05*w+低]);return 眼,看,滚
def 字块(s,f,眼,滚):
    """问话的每个字。先贴在屏上，镜头冲过去时往两边让，掠过镜头两侧，再从后面追上来，排成一条游动的话在前面领路"""
    O=[]
    for k in range(len(话)):
        x0=s['字x0']+s['字宽']*(k+.5);d=k-len(话)//2+.5;side=d/3.5;p屏=np.array([x0,-.10,s['字z']])
        # 让开：离镜头中线近的也要推到侧边
        a=float(ss(1.5+.25*abs(d),7.,f));推=np.array([np.sign(d)*(1.15+.42*abs(d)),0,.55*np.sin(k*2.3)]);甲=p屏*(1-a)+(np.array([眼[0],-.6-.25*abs(d),眼[2]])+推)*a
        # 领路：相对镜头，左到右还是那句话，微微成弧、像鱼一样摆
        远=float(线(f,[(8,3.),(14,6.6),(30,8.2),(52,9.5),(60,13),(72,40)]));u=f*.33-k*.62;乙=眼+np.array([d*1.02,远,.24*np.sin(f*.33-k*.5)-.12])
        b=float(ss(8.0+.55*abs(d),15.5+.4*abs(d),f));外=眼+np.array([np.sign(d)*(1.9+.3*abs(d)),1.2,.7*np.sin(k*2.3)]);c=float(ss(6.,9.5,f));p=(甲*(1-c)+外*c)*(1-b)+乙*b
        大=s['字宽']*(1+.25*a)*(1-b)+.74*b;大*=1-float(ss(58,69,f));yaw=float(-.5*side*a*(1-b)+.10*np.cos(u)*b);o=台.物(1,s['字'][k],1,(.8,.85,.95),.3,.2);台.摆(o,p,yaw,大);R=np.array([[np.cos(滚*b),0,np.sin(滚*b)],[0,1,0],[-np.sin(滚*b),0,np.cos(滚*b)]]);M=o[0,:12].reshape(3,4);M[:,:3]=R@M[:,:3]
        if b>0: q=p-眼;M[:,3]=眼+(R@q)*b+q*(1-b)
        o[:,15]=1.35+.6*np.exp(-((f-12-k*.6)/3.)**2)+.35*b;o[:,16:19]=(.74,.86,1.10);O.append(o)
    return np.concatenate(O)
def 洞屏(s,f): # 屏幕：中间化开一个圆洞，洞口亮一圈
    h=float(线(f,[(0,.001),(2.5,.02),(4.5,.75),(6.5,2.3),(8,4.2)]));n=96;m=5;a=np.linspace(0,2*np.pi,n,endpoint=False);X,Y=屏宽*.95,屏高*1.25;外=np.stack([X*幂(np.cos(a),.35),Y*幂(np.sin(a),.35)],1);内=np.stack([h*np.cos(a),h*np.sin(a)+s['字z']],1);t=np.linspace(0,1,m)[:,None,None]**1.5;Q=内[None]*(1-t)+外[None]*t;P=np.concatenate([Q[...,:1],.35*np.exp(-(np.hypot(Q[...,:1],Q[...,1:]-s['字z'])-h)/.35),Q[...,1:]],-1).reshape(-1,3)
    U=np.stack([np.clip(P[:,0]/屏宽+.5,0,1),np.clip(P[:,2]/屏高+.5,0,1),0*P[:,0]],1);i,j=np.meshgrid(np.arange(m-1),np.arange(n),indexing='ij');j2=(j+1)%n;A,B,C_,D=i*n+j,i*n+j2,(i+1)*n+j,(i+1)*n+j2;F=np.concatenate([np.stack([A,B,C_],-1).reshape(-1,3),np.stack([B,D,C_],-1).reshape(-1,3)])
    o=台.物(2,rt.mesh(P,np.tile([0,-1.,0],(len(P),1)),U,F),2);o[:,15]=1.;o[:,22]=s['图'];o[1,21]=s['环'];o[1,20]=1;o[1,[0,5,10]]=h;o[1,5]=h*1.5;o[1,3]=0;o[1,7]=.30;o[1,11]=s['字z'];o[1,15]=2.6*ss(2.,4.,f);o[1,16:19]=(.45,.72,1.2);return o
def 帧(st,s,f,n,W):
    眼,看,滚=相机(f,s);眼2,看2,滚2=相机(f+float(线(f,[(0,.36),(58,.42),(71,.16)])),s);y=眼[1];O=[s['静']];字O=字块(s,f,眼,滚)
    if f<=入屏+1: O.append(洞屏(s,f))
    灯=[];出=float(ss(48,58,f));入=float(ss(3,9,f))
    if f<14: 灯.append(rt.light((眼[0],y-1.5,眼[2]+3.),(2,0,0),(0,0,1.2),np.array([.5,.8,1.8])*.10*(1-ss(9,14,f)),(0,1,-.2),reach=8))
    for q,i in ((0,0),(1,1),(2,2)): # 每层的灯挂在层背后，回头照过来，圈圈都有轮廓光；走近了淡掉，别闪
        下=[Y for Y in 层Y+[出口Y] if Y+5>y];
        if i<len(下): Y=下[i];远=Y+5-y;c=色(float(层t(Y)));c=c*.75+.25*c.max();灯.append(rt.light((0,Y+4.5,0),(3.4,0,0),(0,0,3.4),c*[4.2,2.8,1.6][q]*(.30 if Y>层Y[-1]+1 else .5 if Y==层Y[0] else .55 if Y in(层Y[4],层Y[5]) else 1.)*ss(0,9,远)*(1-ss(38,55,远))*入,(0,-1,0),disk=1,reach=9,vol=.006))
    c=色(float(层t(y)));灯.append(rt.light((眼[0]*.3,y+3.5,眼[2]+.6),(1.6,0,0),(0,0,1.6),(c*.7+.3*c.max())*.55*入*(1-出),(0,1,.05),disk=1,reach=7))
    if f>=40: 灯+=[厅灯((0,0,95),(3,0,0),(0,3,0),(9.5,7.,3.9),(0,0,-1),cone=(3.4,5.4),vol=.045,disk=1,reach=80),厅灯((0,0,2.6),(8,0,0),(0,8,0),(5.6,3.3,1.35),(0,0,-1),disk=1,reach=19),厅灯((30,40,170),(50,0,0),(0,50,0),(.12,.20,.78),(0,0,-1),disk=1,reach=400)]
    if f>=57: q=float(ss(57,66,f));灯+=[rt.light(tuple(眼+[-5,2,5]),(2.,0,0),(0,2.,0),tuple(np.array((.85,1.05,2.3))*q*.62),(.55,.55,-.75),reach=10),rt.light(tuple(眼+[5,7,2.5]),(1.2,0,0),(0,1.2,0),tuple(np.array((2.3,1.3,.5))*q*.9),(-.6,0,-.7),reach=7)]
    雾=np.array([.004,.007,.030])*(1-出)+色(float(层t(y+34)))*.014*(1-出)*入+np.array([.007,.008,.036])*出
    mm=float(线(f,[(0,30),(8,24),(14,21),(56,19),(72,19)]))
    if f>=40:
        C=st.C;H.换字(C,s['行'],s['词']);a,b=厅里(眼),厅里(看);Q=出厅(S.布(st,a,b,mm,W=W,近集=s['近'] if f>=58 else s['近'][:0],近res=.026 if W<1500 else .020,望镜头=0.,t秒=T.秒('冲进去',f))[0]);Q[H.总数,台.网格]=s['地'];q=Q[:H.总数];O+=[q[q[:,7]>出口Y+3.],Q[H.总数:]]   # 出口背后的山坡切掉，不然会穿进管子
    O=np.concatenate(O)
    def 叠(图): # 字单独渲：掠过两侧时快门拉长成光带；领路时跟着镜头跑，不拖影。字后面压一圈暗，亮底上也看得清
        h,w=图.shape[:2];rt.objects(字O);rt.lights([rt.light(tuple(眼+[0,1,4]),(2,0,0),(0,2,0),(.5,.6,1.),(0,.6,-1),reach=9)]);rt.env((0,0,0),(0,0,0),(0,0,0),0.,(0,0,0),0.,1.);c=rt.look(眼,看,滚);c1=c
        if 1<=f<14: d=np.array([0,1.,0])*.95*float(相机y(f+1)-相机y(f))*float(1-ss(8.5,14,f));c1=rt.look(眼+d,看+d,滚)
        rt.camera(c,w,h,mm,0,8.,c1);c,_,_,d=rt.render(w,h,(20 if f<14 else 8) if w>960 else (40 if f<14 else 12),f);a=np.clip((1e4-d)/(1e4-20),0,1)[...,None]
        if f<14: a=cv2.GaussianBlur(a,(0,0),max(.5,w/1400))[...,None]
        k=float(ss(12,18,f))*.72;影=np.clip(cv2.GaussianBlur(a[...,0],(0,0),w*.020)*2.2,0,1)[...,None];return 图*(1-k*影)*(1-a)+c
    return dict(叠=叠,O=O,灯=灯,环=((.008,.010,.045),(.013+.015*(1-出),.014+.006*(1-出),.060),(.005,.005,.018),1.,tuple(雾),.017*(1-出)+.0055*出,1.),眼=眼,看=看,眼2=眼2,看2=看2,滚=滚,滚2=滚2,mm=mm,光圈=0,焦=8.,后=dict(溢强=.09,阈=.8,曝光=1.3,暗角=.30,饱和=1.08))
