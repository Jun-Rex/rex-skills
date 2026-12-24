# 空中的数字带和连线。每蹦一个词元，屏幕上那个字的位置甩出一把数字带，沿曲线冲向墙、桌、天花板和地板。
# 数字是一个小字符网络真算出来的权重×激活=乘积（数字.npz），不是大模型的数。时刻倒着走，数字带就缩回屏幕。
import numpy as np, os, sys
from timing import *
字表=[l for l in open(库+'/字形.txt',encoding='utf8').read().rstrip('\n')]; 号={c:i for i,c in enumerate(字表)}
冷=np.array([[.30,.60,1.],[.55,.85,1.],[.92,.96,1.],[.24,.48,1.]]); 暖=np.array([1.,.52,.16])
def 数字源(n=60000):
    z=np.load(库+'/数字.npz'); r=np.random.default_rng(3); W=z['W1'];X=z['x'];S=[]
    a=r.integers(0,X.shape[0],n);i=r.integers(0,W.shape[0],n);j=r.integers(0,W.shape[1],n); w=W[i,j];x=X[a,j]; k=np.abs(x)>1e-3; w=w[k];x=x[k]
    if len(w)<3000: W=z['W2'];X=z['h1']; a=r.integers(0,X.shape[0],n);i=r.integers(0,W.shape[0],n);j=r.integers(0,W.shape[1],n); w=W[i,j];x=X[a,j]; k=np.abs(x)>1e-3; w=w[k];x=x[k]
    return ''.join(f'{p:.3f}*{q:.3f}={p*q:.4f}+' for p,q in zip(w[:9000],x[:9000]))
def 屏上(i):  # 第 i 个词元在屏幕上的大致位置
    行,列,几=行列[i]; 列=列/几; return np.array([-.25+.46*列,.326,1.055-.075*行])
class 流:
    def __init__(s):
        r=np.random.default_rng(20); T=数字源(); s.T=np.array([号.get(c,0) for c in T],np.int32); s.带=[]; s.线=[]
        def 落点():
            q=r.random()
            if q<.24: return np.array([r.uniform(-1.85,1.85),1.03,r.uniform(.2,2.45)])
            if q<.44: return np.array([-1.88,r.uniform(-2.4,1.),r.uniform(.2,2.4)])
            if q<.64: return np.array([1.88,r.uniform(-2.4,1.),r.uniform(.2,2.4)])
            if q<.88: return np.array([r.uniform(-1.8,1.8),r.uniform(-2.3,.9),2.48])
            return np.array([r.uniform(-1.8,1.8),r.uniform(-2.3,.0),.02])
        t=np.linspace(0,1,260)[:,None]
        for i in range(len(词元)):
            a=屏上(i)
            for m in range(8):
                b=落点(); u=np.array([r.normal(0,.5),-1.,r.normal(.15,.5)]); u/=np.linalg.norm(u); L=np.linalg.norm(b-a); c1=a+u*L*.34; c2=b+(a-b)*.25+r.normal(0,.22,3)+[0,-.25,.1]
                if m==0: c1=np.array([r.uniform(-.16,.20),-.16+r.normal(0,.05),r.uniform(.62,1.0)]); c1=a+(c1-a)*1.5      # 有一条专门从水珠之间穿过去
                p=(1-t)**3*a+3*(1-t)**2*t*c1+3*(1-t)*t*t*c2+t**3*b; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; h=float(np.exp(r.uniform(np.log(.011),np.log(.046)))) if m else .0085; R=int(r.integers(2,8)) if m else 3
                up=np.array([0,0,1.])+r.normal(0,.45,3); w=np.gradient(p,axis=0); w/=np.linalg.norm(w,axis=1,keepdims=True); n=up-(w@up)[:,None]*w; n/=np.linalg.norm(n,axis=1,keepdims=True)
                反=float((np.cross(w,n)*(np.array([.05,-1.,.80])-p)).sum(1).mean())<0      # 从镜头这边看字要是正的
                s.带.append(dict(反=反,i=i,t0=蹦字帧[i]/FPS+.012*m,p=p,l=l,w=w,n=n,h=h,R=R,off=int(r.integers(0,len(T)-9000)),v=r.uniform(.10,.35),c=暖 if r.random()<.16 else 冷[r.integers(0,4)],I=r.uniform(.6,1.3),sp=r.uniform(.42,.7)))
            for m in range(15):
                b=落点(); mid=(a+b)/2+r.normal(0,.16,3)*[1,1,1]+[0,-.12,0]; s.线.append((i,a+r.normal(0,.03,3)*[1,0,.6],mid,b,r.uniform(.00028,.0006),暖 if r.random()<.22 else 冷[r.integers(0,3)],r.random()))
    def 出(s,T,机):
        """T: 计算流时刻（秒）。返回 发光字(N,16) 发光线(M,16)"""
        G=[];Ln=[]
        for b in s.带:
            a=(T-b['t0'])/b['sp']
            if a<=0: continue
            L=b['l'][-1]; 头=L*min(1,1-(1-min(a,1))**2.2); dx=b['h']*.62; N=int(L/dx); u=(np.arange(N)*dx+b['v']*T)%L; u=u[u<头]; 
            if len(u)==0: continue
            f=lambda q:np.stack([np.interp(u,b['l'],q[:,k]) for k in range(3)],1); c=f(b['p']);w=f(b['w']);n=f(b['n']); 序=((u-b['v']*T)/dx).round().astype(int)%N; 号向=-1 if b['反'] else 1; 序=(N-序) if b['反'] else 序
            过=T-b['t0']-(u/max(L,1e-6))*b['sp']*.6; I=b['I']*(.13+1.5*np.exp(-np.clip(过,0,None)/.16)+.5*np.exp(-((u/L-(T*1.3+b['off']*.37)%1.6)/.05)**2)); I=I*np.clip((头-u)/.02,0,1)*np.clip(u/.05,.0,1)
            近=np.linalg.norm(c-机,axis=1); I=I*np.clip((近-.09)/.16,0,1)
            挡=(c[:,1]<-.17)&(np.abs(c[:,0]-.03)<.34)&(c[:,2]>.42)&(c[:,2]<1.08); I=np.where(挡,I*(.55 if b['R']==3 and b['h']==.0085 else .10),I)      # 咖啡和镜头之间只留细细几股
            for r_ in range(b['R']):
                g=np.zeros((len(u),16),np.float32); g[:,:3]=c+n*((r_-(b['R']-1)/2)*b['h']*1.25); g[:,3:6]=w*(b['h']*.5*号向); g[:,6:9]=n*(b['h']*.5); g[:,9:12]=b['c']*I[:,None]; g[:,12]=s.T[(b['off']+序+r_*1187)%len(s.T)]; G.append(g[I>.01])
        for i,a,m,b,r,col,ph in s.线:
            t=(T-蹦字帧[i]/FPS)/.38
            if t<=0: continue
            q=np.linspace(0,1-(1-min(t,1))**2,9)[:,None]; p=(1-q)**2*a+2*(1-q)*q*m+q*q*b; I=(.05+.8*np.exp(-max(T-蹦字帧[i]/FPS-.2,0)/.18))*np.ones(9)+.8*np.exp(-((q[:,0]-(T*.9+ph)%1.3)/.07)**2)
            近=np.linalg.norm(p-机,axis=1); I=I*np.clip((近-.1)/.2,0,1); I=np.where((p[:,1]<-.15)&(np.abs(p[:,0]-.03)<.34)&(p[:,2]>.42)&(p[:,2]<1.08),I*.12,I)
            e=np.zeros((8,16),np.float32); e[:,:3]=p[:-1];e[:,3:6]=p[1:];e[:,6]=r;e[:,7:10]=col*I[:-1,None];e[:,10:13]=col*I[1:,None]; Ln.append(e)
        z=np.zeros((0,16),np.float32); return (np.concatenate(G) if G else z),(np.concatenate(Ln) if Ln else z)
面=dict(桌面=(.013,(.8,.33),.20,.46,1.1),后墙=(.030,(1.9,1.04),.45,.78,1.6),左墙=(.030,(3.0,1.04),2.5,1.55,2.6),右墙=(.030,(.65,1.04),2.4,1.55,2.6),天花板=(.036,(1.9,.7),2.0,1.15,2.2),地板=(.030,(1.9,2.9),1.6,1.05,2.2))
def 铺开(T):
    o=[]
    for n,(h,src,t0,v,pv) in 面.items():
        if T<=t0: continue
        o.append({'面':n,'时间':T,'字高':h,'亮度':.13,'闪亮':1.2,'闪亮衰减':.16,'源':list(src),'起':t0,'速度':v,'颜色':[[.25,.55,1],[.5,.85,1],[.9,.95,1],[.25,.5,1],[1,.55,.18]],'密度':.72,'连线亮度':.22,'连线格':h*6,'连线宽':h*.045,'脉冲':[f/FPS+.1 for f in 蹦字帧 if f/FPS+.1>t0],'脉冲速度':pv})
    return o
