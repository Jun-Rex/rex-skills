"""开场和结尾：桌面、键盘、屏幕、两只手。给时间，出这一帧的全部东西。
    台面=桌面()                       # 建一次网格
    帧=台面.开场(t)  或  台面.结尾(t)     # t 秒，从这一段的开头算
    图=台面.渲(帧, 宽, 高, 采样)          # 线性光；后期用 台.溢光 / 台.曲线
坐标：1 单位 = 10 厘米。桌面 z=0，键盘中心在原点，屏幕在 +y，人坐在 -y。每一帧只由 t 决定。"""
import numpy as np, os, sys
_H=os.path.dirname(os.path.abspath(__file__));
for p in(os.path.dirname(_H),_H,_H+'/engine'):
    if p not in sys.path: sys.path.insert(0,p)
import rt, stage as 台, hand as 手, screen as 屏, timeline as TL
from scipy.interpolate import PchipInterpolator
ss=手.ss
# ---- 键盘布局：键距 p，键面高 面高。不印字 ----
p=.235;面高=.205;程=.040
def 键位(): # 名字 → (x,y,半宽)
    K={}
    for r,(名,偏,y) in enumerate((('1234567890',-.11,2*p),('qwertyuiop',-.055,p),('asdfghjkl;',0,0),('zxcvbnm,./',.09,-p))):
        for c,k in enumerate(名): K[k]=((c-4.5)*p+偏,y,.5)
    K['⇧']=((-1-4.5)*p+.09+.0,-p,.5);K[' ']=(.02,-2*p,2.55);K['a1']=(-1.0,-2*p,.80);K['a2']=(-.635*1.0+.0,-2*p,.0);K['b1']=(.80,-2*p,.62);del K['a2'];K['b2']=(1.13,-2*p,.62);K['a0']=(-5.5*p,0,.5);K['a9']=(-5.5*p-.055,p,.5);K['a8']=(-5.5*p-.11,2*p,.5);K['b8']=(5.5*p-.11,2*p,.5)
    return K
键=键位();送键=(1.42,-.10,.185)
# ---- 打字表：(时刻, 键, 右/左, 第几根手指 0拇..4小)，在 timeline.py 里照设置算好 ----
词敲=TL.词敲
敲=[e for _,a,b in 词敲 for e in a+([b] if b else [])];敲.append((3.50,'⇧','左',4))
事件=[(w,[e[0] for e in a] if b else [],(b[0] if b else a[-1][0])+.015) for w,a,b in 词敲]
按下=4.62;开场长=5.0;结尾长=4.0
家={'左':[' ','f','d','s','a'],'右':[' ','j','k','l',';']}       # 每根手指歇着的键（拇指歇在空格上）
def 键点(k,边):
    x,y,_=键[k];x=x+(.17 if 边=='右' else -.17) if k==' ' else x;y=y-(.02 if k==' ' else 0);return np.array([x if 边=='右' else -x,y])     # 左手在镜子里算
def 抖(t,种,幅): return 幅*(np.sin(t*1.7+种*2.1)*.6+np.sin(t*3.1+种*5.3)*.3+np.sin(t*5.3+种*1.7)*.15)   # 活人的小晃
def 插(t,ks,vs): # 关键帧，单调平滑
    ks=np.asarray(ks,float);vs=np.asarray(vs,float);return vs[0] if t<=ks[0] else vs[-1] if t>=ks[-1] else PchipInterpolator(ks,vs,axis=0)(t)
def _指轨(边,f):
    """一根手指的关键帧：时刻、x、y、离键面高度"""
    h=键点(家[边][f],边)+[0,(0,0,.03,.02,-.045)[f]];T=[-1.];V=[[*h,.022]];ev=sorted(e for e in 敲 if e[2]==边 and e[3]==f)
    for n,(t,k,_,_) in enumerate(ev):
        q=键点(k,边);prev=ev[n-1][0] if n else -9;nxt=ev[n+1][0] if n+1<len(ev) else 99
        if t-.17>prev+.13: T.append(t-.17);V.append([*h,.024])
        T+=[t-.065,t-.004,t+.060,t+.115];V+=[[*(q*.85+h*.15),.150 if f else .07],[*q,-程*.55],[*q,-程],[*q,.018]]
        if nxt>t+.47: T.append(t+.27);V.append([*h,.024])
    T.append(20.);V.append([*h,.022]);return np.array(T),np.array(V)
轨={(b,f):_指轨(b,f) for b in '左右' for f in range(5)}
腕家=np.array([.855,-1.460,.580]);朝家=np.array([.085,.12,.10])
舒服=手.空手势();舒服.update(拇=np.array([.12,-.02,.22,.18,.0]),食=np.array([.32,.0,.64,.40]),中=np.array([.30,0,.86,.52]),无=np.array([.28,0,.78,.48]),小=np.array([.34,.0,.42,.26]))
def 打字手(边,t):
    """返回 (手势, 腕, 朝)，右手坐标"""
    s=1 if 边=='右' else 2;腕=腕家.copy();朝=朝家.copy()
    for (tt,k,b,f) in 敲: # 手腕跟着往要敲的键那边让一让、往下点一点
        if b!=边: continue
        d=键点(k,边)-键点(家[边][f],边);w=np.exp(-((t-tt+.03)/.13)**2);腕[:2]+=d*.50*w;w2=np.exp(-((t-tt)/.055)**2);腕[2]-=.016*w2;朝[1]-=.022*w2;朝[2]+=(f-2)*.018*w2
    腕+=[抖(t,s,.006),抖(t,s+3,.006),抖(t,s+5,.007)];朝+=[抖(t,s+7,.008),抖(t,s+9,.008),抖(t,s+11,.012)]
    tip=[]
    for f in range(5):
        T,V=轨[边,f];v=插(t,T,V);v=v+[抖(t,f+s*7,.004),抖(t,f+s*9,.004),max(0,抖(t,f+s*13,.010))*(v[2]>.01)];tip.append(v)
    # 邻指跟着动一点，不然像机器
    z=np.array([v[2] for v in tip]);
    for f in range(1,5):
        n=[g for g in(f-1,f+1) if 1<=g<=4];m=max(max(z[g] for g in n)-.024,0)*.38;d=min(min(z[g] for g in n),0)*.0
        if z[f]>-.001: tip[f]=np.array([tip[f][0],tip[f][1],tip[f][2]+m+d])
    q={k:v.copy() for k,v in 舒服.items()}
    for f in range(5): q[手.指[f]]=手.够(f,舒服[手.指[f]],腕,朝,(tip[f][0],tip[f][1],面高+tip[f][2]+手.尖径[f]))[0]
    return q,腕,朝
def 混(a,b,w): return {k:np.pad(a[k],(0,5-len(a[k])))*(1-w)+np.pad(b[k],(0,5-len(b[k])))*w for k in a}
指着=dict(拇=np.array([.30,-.12,.40,.3]),食=np.array([.33,0,.40,.22]),中=np.array([.70,0,.95,.6]),无=np.array([.84,0,1.10,.7]),小=np.array([.82,0,1.02,.62]))
def 右手(t):
    q,腕,朝=打字手('右',t);w=ss(3.70,4.16,t)
    if w<=0: return q,腕,朝
    # 抬起来，移到发送键上方；悬着，往回缩一下，再落下去
    高=插(t,[3.70,3.95,4.16,4.28,4.42,4.52,按下-.01,按下+.07,按下+.16,按下+.34],[.03,.30,.20,.17,.235,.20,-.018,-.030,-.012,.13]);退=插(t,[4.1,4.28,4.42,4.54],[0,0,.045,0])
    标=np.array([送键[0]-.0+抖(t,3,.006),送键[1]-退+抖(t,5,.004)-.02,面高+.03+高+手.尖径[1]]);颤=.004*np.sin(t*41)*ss(4.16,4.3,t)*ss(按下-.05,按下-.2,t);标[2]+=颤
    朝2=np.array([.34,.10-.16*max(高,0),-.16])+[抖(t,8,.01),0,抖(t,6,.01)];手2=混(指着,指着,0);tip0=手.指链(1,手2['食'])[0][3];腕2=标-np.array([0,0,高*.35])-手.掌向(朝2)@tip0      # 手腕只跟着抬六成多，剩下的靠食指自己翘
    腕3=腕*(1-w)+腕2*w+np.array([0,0,.10*np.sin(np.pi*w)]);朝3=朝*(1-w)+朝2*w;q3=混(q,手2,w);z0=腕+手.掌向(朝)@手.指链(1,q['食'])[0][3];goal=z0*(1-w)+标*w+np.array([0,0,.12*np.sin(np.pi*w)]);q3['食']=手.够(1,q3['食'],腕3,朝3,goal)[0]
    return q3,腕3,朝3
def 左手(t):
    q,腕,朝=打字手('左',t);w=ss(3.85,4.45,t)*(1-.25*ss(按下,按下+.2,t))
    if w<=0: return q,腕,朝
    # 另一只手不敲了，手指慢慢收拢一点，缩回来：紧张
    缩=dict(拇=np.array([.30,.0,.45,.35]),食=np.array([.55,0,.95,.6]),中=np.array([.62,0,1.02,.65]),无=np.array([.66,0,1.05,.66]),小=np.array([.62,0,.98,.6]))
    return 混(q,缩,w*.8),腕+np.array([.03,-.10,.05])*w,朝+np.array([.05,.02,-.06])*w
歇=dict(拇=np.array([.02,.08,.18,.12]),食=np.array([.12,.02,.36,.22]),中=np.array([.16,0,.42,.26]),无=np.array([.20,0,.46,.28]),小=np.array([.22,-.02,.44,.27]))
def 收手(边,t):
    """结尾：停在键上 → 慢慢抬离 → 往回落到桌上 → 手指松开"""
    s=1 if 边=='右' else 2;q,腕,朝=打字手(边,30+t*.35);d=0. if 边=='右' else .16           # 左手晚一点点
    提=ss(.55+d,1.35+d,t)*(1-ss(1.7+d,2.55+d,t));w=ss(.75+d,2.55+d,t);落=插(t,[2.2+d,2.62+d,2.80+d,3.3+d],[0,1,.86,1.])  # 落下去轻轻一沉
    终=np.array([1.02,-2.52,.215-.02*落]) if 边=='右' else np.array([.98,-2.44,.215-.02*落]);终朝=np.array([.27,-.005,.05]) if 边=='右' else np.array([.18,-.005,.02]);息=.004*np.sin(t*1.9+s)
    腕2=腕*(1-w)+终*w+np.array([0,0,.10*提+息*(1-w)]);朝2=朝*(1-w)+终朝*w+np.array([0,.05*提-.16*np.sin(np.pi*np.clip(w,0,1))*.5,0])
    松=ss(2.35+d,3.35+d,t);半=dict(拇=np.array([.12,.02,.3,.22]),食=np.array([.30,0,.62,.38]),中=np.array([.34,0,.68,.42]),无=np.array([.38,0,.70,.43]),小=np.array([.36,0,.64,.4]))
    g=混(混(q,半,ss(.7+d,1.5+d,t)),歇,松);
    for f in range(5): # 碰到桌面就停在桌面上，不穿
        k=手.指[f];pt=腕2+手.掌向(朝2)@手.指链(f,g[k])[0][3];lim=手.尖径[f]*1.02;inkb=pt[1]>-2*p-.20 and abs(pt[0])<1.35;lim+=面高+.01 if inkb else 0
        if pt[2]<lim: g[k]=手.够(f,g[k],腕2,朝2,(pt[0],pt[1],lim))[0]
        elif w>.98 and 落>.5: g[k]=手.够(f,g[k],腕2,朝2,(pt[0],pt[1],pt[2]*(1-松)+lim*松))[0]
    return g,腕2,朝2
# ---- 网格 ----
def 键帽(半宽=.5,h=.115,半长=.5,倒=.028,角=.052,缩=.014,凹=.007,n=72):
    """软胶键帽：下大上小，顶面微凹，棱都是圆的"""
    X,Y=半宽*p-.012,半长*p-.012;t=np.linspace(0,2*np.pi,n,endpoint=False);环=[]
    def ring(ins,z): a,b,r=X-ins,Y-ins,max(角-ins*.4,.012);c,s=np.cos(t),np.sin(t);q=np.stack([np.sign(c)*(a-r)+c*r,np.sign(s)*(b-r)+s*r],1);return np.c_[q,np.full(n,z)]
    for z,i in((-.02,0),(0,0),(h*.3,缩*.35),(h-倒,缩)): 环.append(ring(i,z))
    for a in np.linspace(0,np.pi/2,8)[1:]: 环.append(ring(缩+倒*(1-np.cos(a)),h-倒+倒*np.sin(a)))
    for k in np.linspace(1,0,9)[1:]: R=环[11-1].copy();R[:,:2]*=k;R[:,2]=h-凹*(1-k*k);环.append(R)
    return 旋网(np.array(环))
def 旋网(环):
    m,n=环.shape[:2];P=环.reshape(-1,3);i,j=np.meshgrid(np.arange(m-1),np.arange(n),indexing='ij');j2=(j+1)%n;a,b,c,d=i*n+j,i*n+j2,(i+1)*n+j,(i+1)*n+j2;T=np.concatenate([np.stack([a,b,c],-1).reshape(-1,3),np.stack([b,d,c],-1).reshape(-1,3)]);fn=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]);N=np.zeros_like(P)
    for k in range(3): np.add.at(N,T[:,k],fn)
    N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12;return P,N,np.ones_like(P),T,np.ones(len(T),np.uint8)
def 圆板(X,Y,h,角,倒,n=160,z0=0.,m=12):
    """圆角厚板，上下棱都倒圆"""
    t=np.linspace(0,2*np.pi,n,endpoint=False);c,s=np.cos(t),np.sin(t);r=lambda i:np.stack([np.sign(c)*(X-角)+c*(角-i),np.sign(s)*(Y-角)+s*(角-i)],1);环=[np.c_[r(倒)*0,np.full(n,z0)]]
    for a in np.linspace(0,np.pi/2,m): 环.append(np.c_[r(倒*(1-np.sin(a))),np.full(n,z0+倒*(1-np.cos(a)))])
    for a in np.linspace(0,np.pi/2,m): 环.append(np.c_[r(倒*(1-np.cos(a))),np.full(n,z0+h-倒+倒*np.sin(a))])
    环.append(np.c_[r(倒)*.0,np.full(n,z0+h)]);return 旋网(np.array(环))
def 箭头体(s=.105,h=.010,w=.021):
    from skimage import measure
    r=.0035;g=[np.arange(-s,s,r),np.arange(-s,s,r),np.arange(-.02,.03,r)];X=np.stack(np.meshgrid(*g,indexing='ij'),-1);C=lambda a,b:手.cone(X,np.array([*a,0.]),np.array([*b,0.]),w,w);k=s*.72
    D=np.minimum(np.minimum(C((0,-k*.9),(0,k*.9)),C((0,k*.9),(-k*.72,k*.18))),C((0,k*.9),(k*.72,k*.18)));V,T,N,_=measure.marching_cubes(D,0,spacing=(r,)*3);V+=[g[0][0],g[1][0],g[2][0]];V[:,2]*=.55
    if (np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])*N[T].mean(1)).sum()<0: T=T[:,::-1]
    if (N*(V-V.mean(0))).sum()<0: N=-N
    return V,N,np.ones_like(V),T,np.ones(len(T),np.uint8)
def 杯(): # 一只圆墩墩的杯子
    z=np.array([0,.01,.03,.08,.2,.5,.72,.755,.76,.74,.7,.45,.12,.10,.10]);r=np.array([0,.25,.29,.315,.33,.335,.33,.318,.305,.292,.29,.29,.26,.2,0]);k=np.linspace(0,len(z)-1,90);t=np.linspace(0,2*np.pi,96,endpoint=False);R=PchipInterpolator(np.arange(len(z)),r)(k);Z=PchipInterpolator(np.arange(len(z)),z)(k);A=旋网(np.stack([np.outer(R,np.cos(t)),np.outer(R,np.sin(t)),np.outer(Z,np.ones(96))],-1))
    a=np.linspace(-1.68,1.68,48);b=np.linspace(0,2*np.pi,24,endpoint=False);q=[[[(.345+.185*np.cos(x))+.050*np.cos(y)*np.cos(x),.075*np.sin(y),.40+.215*np.sin(x)+.050*np.cos(y)*np.sin(x)] for y in b] for x in a];B=旋网(np.array(q));B=(B[0],-B[1] if (B[1]*(B[0]-B[0].mean(0))).sum()<0 else B[1],*B[2:])
    return (np.concatenate([A[0],B[0]]),np.concatenate([A[1],B[1]]),np.concatenate([A[2],B[2]]),np.concatenate([A[3],B[3]+len(A[0])]),np.concatenate([A[4],B[4]]))
# ---- 屏幕 ----
屏宽=4.25;屏高=屏宽*屏.H/屏.W;屏脚=np.array([0,1.02,.20]);屏仰=np.radians(13)
屏轴=np.stack([[1,0,0],[0,np.sin(屏仰),np.cos(屏仰)],[0,-np.cos(屏仰),np.sin(屏仰)]],1)     # 列：右、上、朝人
屏心=屏脚+屏轴[:,1]*(屏高/2+.07)
def 夜窗(): # 落地窗外的城：低处几十点没睡的灯，本来就虚
    import cv2
    h,w=540,1440;yy,xx=np.mgrid[0:h,0:w]/float(h);C=np.zeros((h,w,3),np.float32)+(np.array([.010,.019,.046])*(1.25-.7*yy[...,None]));rng=np.random.default_rng(11)
    for _ in range(95): cx,cy=rng.uniform(0,w/h),.18+.8*rng.random()**1.1;r=rng.uniform(.008,.017);col=np.array([1.,.56,.22]) if rng.random()<.68 else np.array([.45,.72,1.]);C+=ss(r,r*.8,np.hypot(xx-cx,yy-cy))[...,None]*col*(.05+.55*rng.random()**3)
    for x in(.42,1.33,2.24): C=C*(1-.93*ss(.022,.016,np.abs(xx-x)))[...,None]     # 窗框
    return cv2.GaussianBlur(C.astype(np.float32),(0,0),1.6)
机位=dict( # 时刻、眼、看哪、毫米、对焦点（世界坐标）、光圈
 开场=[(0.0,(-1.75,-4.55,2.72),(-.02,-.12,.52),35,(-.3,-.1,.5),2.8),(1.0,(-1.35,-4.42,2.48),(-.02,.0,.60),35.5,(-.2,.5,.8),2.8),(2.3,(-.72,-4.22,2.18),(.02,.10,.70),36.5,(0,1.15,1.0),2.8),(3.5,(-.05,-4.05,1.98),(.10,.15,.74),37,(0,1.15,1.0),2.6),(4.25,(.50,-3.80,1.72),(.50,.22,.68),37,(1.0,.55,.7),2.6),(4.62,(.62,-3.55,1.60),(.55,.30,.68),37.5,(1.25,.25,.55),2.6),(5.0,(.52,-3.15,1.52),(.42,.62,.76),38,(.2,1.15,1.0),2.8)],
 结尾=[(0.0,(.10,-4.75,2.30),(.02,.02,.80),34,(0,1.15,1.1),2.8),(2.0,(.04,-5.35,2.72),(.0,-.36,.64),34,(0,.9,1.),2.8),(4.0,(.0,-5.85,3.00),(.0,-.56,.58),34,(0,.6,.9),2.8)])
class 桌面:
    def __init__(s,手res=.010,键色=(.36,.40,.50),壳色=(.050,.058,.085)):
        s.手=手.手模(手res);R=[];s.键号={}
        def 加(mesh,mat,col,pos=(0,0,0),rough=.35,coat=.4,spec=1.,sss=.3,rot=None): o=台.物(1,mesh,mat,col,rough,coat,spec,sss);o[0,[3,7,11]]=pos;(o.__setitem__((0,[0,1,2,4,5,6,8,9,10]),rot.ravel()) if rot is not None else None);R.append(o);return len(R)-1
        帽={}
        rng=np.random.default_rng(4);kc=np.array(键色)
        for k,(x,y,hw) in 键.items():
            if hw not in 帽: 帽[hw]=rt.mesh(*键帽(hw))
            深=k in('⇧',' ','a0','a1','a8','a9','b1','b2','b8');s.键号[k]=加(帽[hw],0,(kc*(.42 if 深 and k!=' ' else 1.))*rng.uniform(.95,1.05),(x,y,面高-.115+.007),.46,.12,.8,.45)
        s.送=加(rt.mesh(*圆板(送键[2],送键[2],.135,送键[2],.040,96)),0,(.86,.34,.10),(送键[0],送键[1],面高-.10),.38,.45,1.,.6);s.箭=加(rt.mesh(*箭头体()),1,(.95,.88,.78),(送键[0],送键[1],面高+.036),.4)
        加(rt.mesh(*圆板(1.62,.70,.135,.20,.05)),1,壳色,(.10,0,.0),.42,.35,.9,.2)                       # 键盘壳
        k=rt.mesh(*圆板(送键[2]+.045,送键[2]+.045,.03,送键[2]+.045,.012,96));加(k,1,np.array(壳色)*.4,(送键[0],送键[1],.118),.5)
        rot=np.stack([屏轴[:,0],屏轴[:,1],屏轴[:,2]],1);加(rt.mesh(*圆板(屏宽/2+.095,屏高/2+.095,.17,.24,.06,240)),1,(.040,.046,.066),屏心-屏轴[:,2]*.185,.32,.55,1.,.2,rot)
        s.屏=加(s._屏网(),2,(0,0,0),屏心,rot=rot);加(rt.mesh(*圆板(.62,.34,.10,.32,.045)),1,(.040,.046,.066),(0,1.36,0),.35,.5)
        加(rt.mesh(*圆板(6.0,4.6,.22,.5,.05,200)),1,(.062,.050,.050),(0,-2.0,-.22),.36,.42,1.,.0)                      # 桌面，前沿在 y=2.6
        加(rt.mesh(*杯()),0,(.10,.26,.27),(-1.98,.55,0),.25,.8,1.,.3,手.Rz(2.5))
        P=np.array([[-14,0,-8.],[14,0,-8.],[14,0,2.5],[-14,0,2.5]],float);夜=rt.mesh(P,np.tile([0,-1.,0],(4,1)),[[0,0,0],[1,0,0],[1,1,0],[0,1,0]],[[0,1,2],[0,2,3]]);s.夜=加(夜,2,(0,0,0),(0,15,0))
        s.底=np.concatenate(R);s.屏图=rt.tex(np.zeros((屏.H,屏.W,3),np.float32));s.夜图=rt.tex(夜窗());s.底[s.屏,22]=s.屏图;s.底[s.屏,15]=1;s.底[s.屏,27]=.70;s.底[s.夜,22]=s.夜图;s.底[s.夜,15]=1.
        s.袖=[手.袖形(种=1),手.袖形(种=2)];s.袖号=[]
        for P,N,U,T,D in s.袖: s.袖号.append(rt.mesh(P,N,U,T,D))
    def _屏网(s):
        n=160;t=np.linspace(0,2*np.pi,n,endpoint=False);c,q=np.cos(t),np.sin(t);r=.17;X,Y=屏宽/2,屏高/2;P=np.c_[np.sign(c)*(X-r)+c*r,np.sign(q)*(Y-r)+q*r,np.zeros(n)];P=np.r_[[[0,0,0]],P];U=np.c_[P[:,0]/屏宽+.5,P[:,1]/屏高+.5,P[:,2]];return rt.mesh(P,np.tile([0,0,1.],(n+1,1)),U,[[0,1+k,1+(k+1)%n] for k in range(n)])
    def _放手(s,右,左,肘右=(1.75,-4.9,.10),肘左=(1.70,-4.9,.10)):
        B=[手.骨阵(*右,肘右),手.骨阵(*左,肘左)];O=s.手.放(*B)[:4].copy()
        for i in(0,1): # 袖子：按小臂的朝向摆，碰到桌面就摊开，不穿下去
            P,N,U,T,D=s.袖[i];M=B[i][1];V=P@M[:3,:3].T+M[:3,3];lo=.012;d=np.maximum(lo+.05-V[:,2],0);V[:,2]=np.where(V[:,2]<lo+.05,lo+.05*np.exp(-d/.05),V[:,2]);V[:,0]+=(V[:,0]-(M[:3,3]+0)[0])*.10*np.minimum(d/.1,1)
            fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);n=np.stack([np.bincount(T.ravel(),np.repeat(fn[:,k],3),len(V)) for k in range(3)],1);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12;n*=np.sign((n*(N@M[:3,:3].T)).sum())
            if i: V=V*[-1,1,1];n=n*[-1,1,1]
            rt.mesh_update(s.袖号[i],V,n);O[2+i,:12]=[1,0,0,0,0,1,0,0,0,0,1,0];O[2+i,21]=s.袖号[i]
        return O
    def _合(s,右,左,图,机,t,暖=0.,送亮=.0,**k):
        O=np.concatenate([s.底,s._放手(右,左,**k)])
        # 键被手指压下去：指尖球压到多深，键就沉多深
        for 边,(q,腕,朝) in(('右',右),('左',左)):
            tip=手.指尖(q,腕,朝)
            for f in range(5):
                x,y,z=tip[f];x=x if 边=='右' else -x;b=z-手.尖径[f]
                for name,(kx,ky,hw) in 键.items():
                    if abs(x-kx)<hw*p+.01 and abs(y-ky)<p*.5+.01: O[s.键号[name],11]=min(O[s.键号[name],11],s.底[s.键号[name],11]+max(-程*1.3,min(0,b-面高-.0)))
                if np.hypot(x-送键[0],y-送键[1])<送键[2]: d=max(-.055,min(0,b-(面高+.035)));O[[s.送,s.箭],11]=s.底[[s.送,s.箭],11]+d
        O[s.送,16:19]=(1.,.42,.10);O[s.送,15]=.10+送亮;O[s.箭,16:19]=(1.,.80,.55);O[s.箭,15]=.05+送亮*.5
        # 灯：屏幕同大小的面光，颜色跟画面走；窗外一点冷边光
        m=图[::16,::16].reshape(-1,3).mean(0);W=图[屏.H//2::16,::16].reshape(-1,3).mean(0);c=(m*.4+W*.6);c=c*.45+c.mean()*.55*np.array([.90,1.,1.16]) if 暖==0 else c*.6+c.mean()*.4;n=屏轴[:,2]   # 灯色往白里收一点，手才留得住暖色
        L=[rt.light(屏心+n*.03-屏轴[:,1]*屏高*.12,屏轴[:,0]*屏宽*.42,屏轴[:,1]*屏高*.34,c*30.,-屏轴[:,2],reach=2.2),rt.light((-5.2,3.6,3.4),(0,.9,0),(0,0,1.1),(.28,.50,1.10),(1,-.6,-.45),reach=9),
           rt.light((送键[0],送键[1],面高+.075),(送键[2]*.8,0,0),(0,送键[2]*.8,0),np.array([1.,.42,.10])*(6.5*送亮+.0),(0,0,1),cone=(60,88),disk=1,reach=.42)]
        return dict(物=O,灯=L,图=图,机=机,t=t,暖=暖)
    def 相机(s,段,t):
        A=机位[段];T=[a[0] for a in A];g=lambda i:np.asarray(插(t,T,[a[i] for a in A]),float);return g(1),g(2),float(g(3)),g(4),float(g(5))
    def 开场(s,t):
        图=屏.问(t,事件,按下);送=ss(事件[0][2],事件[0][2]+.4,t)*.16*(1+.35*np.sin(t*4.2))+1.5*np.exp(-max(0,t-按下)/.25)*ss(按下-.02,按下+.03,t);return s._合(右手(t),左手(t),图,s.相机('开场',t),t,送亮=送)
    def 结尾(s,t):
        暖=ss(.4,3.4,t);return s._合(收手('右',t),收手('左',t),屏.答(暖=暖),s.相机('结尾',t),t,暖,送亮=.05)
    def 渲(s,f,w=960,h=540,spp=8,种=None,**k):
        rt.tex(f['图'],s.屏图);rt.objects(f['物']);rt.lights(f['灯']);q=f['暖'];rt.env((.006+.004*q,.009+.002*q,.020),(.010+.006*q,.014+.004*q,.030),(.004,.004,.007),1.,(.01,.015,.03),.0,0.)
        eye,at,mm,fo,fst=f['机'];c=rt.look(eye,at);z=np.asarray(eye)-np.asarray(at);z/=np.linalg.norm(z);fd=float((np.asarray(eye)-fo)@z);rt.camera(c,w,h,mm,fst,fd,unit=.0085);return rt.render(w,h,spp,int(round(f['t']*24)) if 种 is None else 种,**k)
def 出图(x,种=0): return 台.曲线(台.溢光(x,.13,.9),曝光=1.,暗角=.30,颗粒=.007,种=种,饱和=1.04)
