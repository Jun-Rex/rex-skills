# 全片声音，全部现算，没有外部素材。用法：python sound.py  → 工作/声.wav、工作/声_留白.wav（48k 立体声 24bit）
import numpy as np,os,sys,wave
from numpy.fft import rfft,irfft,rfftfreq
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from paths import *
from timeline import *
SR=48000;T0=END/FPS;TT=(END+TAIL)/FPS;N=int(round(TT*SR));PEAK=10**(-1.8/20)
g=np.random.default_rng(20261224)
sec=lambda f:f/FPS
t=np.arange(N)/SR
dry=np.zeros((N,2));wet=np.zeros((N,2))     # 干声、送混响
def put(x,at,pan=0.,vol=1.,rev=.3):
    """x 单声道或立体声，at 秒，pan -1 左 1 右"""
    i=int(round(at*SR));x=np.asarray(x,float)
    if x.ndim==1:
        a=(pan+1)*np.pi/4;x=np.stack([x*np.cos(a),x*np.sin(a)],1)*1.2
    if i<0:x=x[-i:];i=0
    n=min(len(x),N-i)
    if n<=0:return
    dry[i:i+n]+=x[:n]*vol;wet[i:i+n]+=x[:n]*vol*rev
def ss(a,b,x):q=np.clip((x-a)/(b-a),0,1);return q*q*(3-2*q)
def env(pts,n=None,dur=None):
    """折线包络，点是（秒，值），平滑"""
    n=n or int(dur*SR);x=np.arange(n)/SR;xs,ys=zip(*pts);return np.interp(x,xs,ys)
def noise(n,lo,hi,tilt=0.,seed=None):
    """带通噪声，tilt 每倍频程衰减 dB（负数越高越弱）"""
    r=np.random.default_rng(seed) if seed is not None else g
    X=rfft(r.normal(size=n));f=rfftfreq(n,1/SR);f1=np.maximum(f,1)
    H=1/(1+(lo/f1)**6)**.5/(1+(f1/hi)**6)**.5*10**(tilt*np.log2(f1/500)/20);y=irfft(X*H,n);return y/(np.std(y)+1e-9)*.2
def st(n,lo,hi,tilt=0.,w=.6):
    """左右有点不一样的立体声噪声"""
    a,b,c=noise(n,lo,hi,tilt),noise(n,lo,hi,tilt),noise(n,lo,hi,tilt);return np.stack([a+(b-a)*w,a+(c-a)*w],1)
def sweep(n,cf,q=1.2,seed=0,hop=512):
    """中心频率随时间走的噪声（风、呼啸）：短时谱上做带通，叠加还原"""
    r=np.random.default_rng(seed);L=2048;w=np.hanning(L+1)[:L];x=r.normal(size=n+2*L);y=np.zeros(n+2*L);f=np.maximum(rfftfreq(L,1/SR),1)
    for i in range(0,n+L,hop):
        c=cf[min(max(i,0),n-1)];H=np.exp(-(np.log2(f/c)*q)**2);y[i:i+L]+=irfft(rfft(x[i:i+L]*w)*H,L)*w/np.sqrt((H**2).mean()+1e-6)
    y=y[L//2:L//2+n];return y/(np.std(y)+1e-9)*.2
def sweep2(n,cf,q=1.2,seed=0):return np.stack([sweep(n,cf,q,seed),sweep(n,cf*1.03,q,seed+1)],1)
def bell(f,dur,parts=((1,1,1),(2.0,.35,.6),(2.76,.22,.38),(5.4,.08,.18)),att=.004,dec=1.):
    n=int(dur*SR);x=np.arange(n)/SR;y=sum(a*np.sin(2*np.pi*f*p*x+k)*np.exp(-x/(dec*d*dur*.32)) for k,(p,a,d) in enumerate(parts));return y*np.minimum(1,x/att)*ss(0,.08*dur,dur-x)
def note(f,n,seed=0,bright=.0,vib=.12):
    """柔和的垫：几个略微走音的正弦叠起来，左右分开"""
    r=np.random.default_rng(seed);x=np.arange(n)/SR;o=np.zeros((n,2))
    for k,(m,a) in enumerate(((1,1),(2,.22+bright*.25),(3,.06+bright*.16),(4,.02+bright*.08))):
        for d in(-1.6,.4,1.9):
            fr=f*m*2**(d*(1+.3*r.random())/1200);ph=r.uniform(0,6.28);v=.0016*vib*np.sin(2*np.pi*(.13+.11*r.random())*x+ph)
            s=np.sin(2*np.pi*fr*x+fr*v*8+ph)*a*(.75+.25*np.sin(2*np.pi*(.06+.09*r.random())*x+ph*2));p=.5+.42*r.uniform(-1,1);o[:,0]+=s*np.sqrt(1-p);o[:,1]+=s*np.sqrt(p)
    return o/3
HZ=lambda m:440*2**((m-69)/12)
def pad(notes,a,b,fi,fo,vol,bright=0.,rev=.5,seed=0):
    n=int((b-a)*SR);x=np.arange(n)/SR;e=ss(0,fi,x)*ss(0,fo,(b-a)-x);y=sum(note(HZ(m),n,seed+i*7,bright)*v for i,(m,v) in enumerate(notes));put(y*e[:,None],a,vol=vol*.11,rev=rev)

# ===== 氛围垫：前半空（只有根音和五度），窗里几乎没有，月亮亮后转暖成大和弦
a,b=sec(ROOM[0]),sec(CLICK)
pad([(38,1.),(45,.7),(50,.35)],-.01,a+.15,.05,.35,.55,0,seed=1)            # D 空五度，开头直接在，和尾巴接上
pad([(57,.35),(64,.22)],sec(SEA[0]),a+.1,2.2,.35,.55,.1,seed=2)            # 海出来，加高一点的 A、E
pad([(62,.30),(69,.24),(76,.12)],sec(LAND[0]),a+.05,2.,.3,.55,.2,seed=3)
pad([(38,.8),(45,.5),(53,.30)],a+1.6,b+.1,2.6,.5,.20,0,seed=4)             # 屋里：很轻的小三和弦，闷
pad([(43,.9),(50,.7),(59,.55),(62,.5),(66,.30),(69,.25)],b+.04,sec(BACK[0])+1.,1.3,2.0,.62,.25,.6,seed=5) # G 大七，暖
pad([(38,1.),(45,.75),(54,.5),(57,.45),(62,.4),(66,.3)],sec(FACE[0])+1.4,sec(END)+.2,2.0,2.2,.62,.22,.6,seed=7) # 回到 D 大
pad([(38,1.),(45,.7),(50,.35)],sec(CLOSE[0]),TT+3,1.6,.01,.55,0,seed=1)    # 尾巴回到开头那个空五度

# ===== 开头：双手打开，漏出一点光
put(st(int(1.1*SR),180,2600,-3)*env([(0,0),(.25,.5),(.55,.35),(1.1,0)],dur=1.1)[:,None],0.0,vol=.16,rev=.5)
def sparkle(a,b,n,lo,hi,vol,seed,dec=.7,grow=0):
    r=np.random.default_rng(seed);sc=np.array([0,2,4,7,9])
    for i in range(n):
        u=r.random()**(1/(1+grow));m=int(r.integers(lo,hi));m=62+12*((m-62)//12)+sc[np.argmin(abs(sc-(m-62)%12))]
        put(bell(HZ(m)*(1+r.normal(0,.0012)),.5+r.random()*dec),a+(b-a)*u,r.uniform(-.85,.85),vol*(.35+.65*r.random()**2),.75)
sparkle(.1,sec(MAGMA[1]),16,86,104,.018,11)                                 # 发光的尘

# ===== 三次搓：沙沙加一下低频推力
for k,(p,q) in enumerate(RUB):
    d=sec(q-p);n=int((d+.35)*SR);x=np.arange(n)/SR;e=np.sin(np.pi*np.clip(x/(d*1.02),0,1))**1.5
    gr=1+.75*np.sin(2*np.pi*(17+5*np.sin(x*3))*x+k)*.5+.5*noise(n,8,45,0,300+k)/.2*.5 # 掌纹的颗粒
    s=sweep2(n,1300+1500*np.sin(np.pi*np.clip(x/d,0,1)),.8,40+k*3);pan=np.stack([.75+.25*np.cos(np.pi*x/d),.75-.25*np.cos(np.pi*x/d)],1)
    put(s*pan*(e*np.clip(gr,.15,2.4))[:,None],sec(p),vol=.34,rev=.35)
    lo=np.sin(2*np.pi*np.cumsum(46+34*e)/SR)*e**2;put(lo,sec(p),0,.24+.03*k,.15)
def boom(at,f0,f1,dur,vol,rev=.4):
    n=int(dur*SR);x=np.arange(n)/SR;f=f1+(f0-f1)*np.exp(-x/.06);put(np.tanh(1.6*np.sin(2*np.pi*np.cumsum(f)/SR))*np.exp(-x/(dur*.28))*np.minimum(1,x/.004)*ss(0,.1,dur-x),at,0,vol,rev)

# ===== 岩浆：低吼加噼啪，冷下来就没了
p,q=sec(MAGMA[0]),sec(COOL[1])+.6;n=int((q-p)*SR);x=np.arange(n)/SR;e=ss(0,.9,x)*ss(0,1.1,(q-p)-x)
rr=st(n,32,190,-4,.4);put(rr*(e*(1+.45*np.sin(2*np.pi*3.1*x)*np.sin(2*np.pi*.7*x)))[:,None],p,vol=.62,rev=.2)
put(st(n,250,1400,-6,.7)*e[:,None],p,vol=.13,rev=.3)
boom(sec(MAGMA[1])-.06,120,42,1.3,.42)
r=np.random.default_rng(5)
for i in range(95):
    u=p+(q-p-.4)*r.beta(1.6,1.5);m=int(r.uniform(.003,.030)*SR);c=noise(m,700+2500*r.random(),6500,0,1000+i)*np.exp(-np.arange(m)/(m*.22));put(c,u,r.uniform(-.7,.7),r.uniform(.1,.75)**1.6*.9,.25)
# ===== 冷却的嘶声、水涌上来
p=sec(COOL[0]);d=1.9;n=int(d*SR);x=np.arange(n)/SR;put(sweep2(n,6500*np.exp(-x*.75)+900,.75,60)*(np.minimum(1,x/.12)*np.exp(-x/.62)*ss(0,.4,d-x))[:,None],p,vol=.42,rev=.45)
p=sec(SEA[0]);d=3.0;n=int(d*SR);x=np.arange(n)/SR;put(sweep2(n,320+900*ss(0,1.2,x)-520*ss(1.2,3,x),.62,64)*((ss(0,1.0,x)*ss(0,1.7,d-x))*(1+.25*np.sin(2*np.pi*1.3*x)))[:,None],p,vol=.55,rev=.4)
r=np.random.default_rng(6)
for i in range(40): # 水泡
    f=r.uniform(260,900);dd=r.uniform(.03,.09);m=int(dd*SR);y=np.arange(m)/SR;put(np.sin(2*np.pi*(f*y+f*3.2*y*y))*np.sin(np.pi*y/dd)**1.4,p+.15+2.0*r.random(),r.uniform(-.7,.7),r.uniform(.02,.075),.45)
# ===== 陆地隆起，云转起来
p=sec(LAND[0]);d=2.3;n=int(d*SR);x=np.arange(n)/SR;e=ss(0,.55,x)*ss(0,1.2,d-x);put(st(n,24,110,-3,.35)*(e*(1+.5*noise(n,2,11,0,71)/.2*.4))[:,None],p,vol=.62,rev=.2);put(st(n,130,700,-5,.7)*e[:,None],p,vol=.17,rev=.3)
boom(p+.35,85,34,1.6,.42)
p=sec(CLOUD[0]);d=sec(DIVE[0])-p+.6;n=int(d*SR);x=np.arange(n)/SR;put(sweep2(n,620+260*np.sin(2*np.pi*.33*x)+120*np.sin(2*np.pi*.9*x),1.1,74)*(ss(0,1.,x)*ss(0,1.2,d-x))[:,None],p,vol=.20,rev=.6)
# ===== 灯一片片亮
sparkle(sec(LIGHT[0])-.1,sec(LIGHT[1])+.55,46,81,105,.030,21,.6,.6)
for k,m in enumerate((74,81,78,86,90)):put(bell(HZ(m),1.5),sec(LIGHT[0])+.05+k*.27,(-.5,.4,-.2,.6,0)[k],.045,.8)

# ===== 冲下去：风由低到高，穿云一呼，越近城市嗡声越清楚，停住时猛地安静
p,q=sec(DIVE[0]),sec(DIVE[1]);d=q-p;n=int((d+.10)*SR);x=np.arange(n)/SR;u=np.clip(x/d,0,1);cut=ss(0,.16,(d+.05)-x)
put(sweep2(n,170*2**(3.4*u**1.25),.95,80)*((.05+.95*u**1.35)*ss(0,1.,x)*cut*(1-.35*ss(.86,1,u)))[:,None],p-.05,vol=.95,rev=.16)
put(sweep2(n,60+70*u,1.2,84)*((.2+.8*u)*ss(0,.8,x)*cut)[:,None],p-.05,vol=.75,rev=.1)
put(np.sin(2*np.pi*np.cumsum(38+34*u*u)/SR)*(ss(0,1.,x)*u**.8*cut),p-.05,0,.26,.1)
for c,v in((.50,.75),(.58,.42)): # 穿云
    dd=.85;m=int(dd*SR);y=np.arange(m)/SR;put(st(m,130,1500,-4,.8)*(np.exp(-((y-.36)/.15)**2))[:,None],p+c*d-.36,vol=v,rev=.4)
e=ss(.60,.86,u)*cut;hum=sum(np.sin(2*np.pi*f*x+i)*a for i,(f,a) in enumerate(((50.,.5),(100.3,.35),(149.6,.2),(201.,.12))));put(hum*e,p-.05,0,.05,.2);put(st(n,180,900,-6,.8)*e[:,None],p-.05,vol=.26,rev=.3)
r=np.random.default_rng(9)
for i in range(7): # 掠过的车和楼
    m=int(.42*SR);y=np.arange(m)/SR;put(sweep(m,900*2**(-1.6*y/.42)+120,1.3,500+i)*np.exp(-((y-.16)/.07)**2),p+d*(.70+.036*i),(-1)**i*.75,.34+.04*i,.2)
boom(q-.05,75,40,.7,.26,.5)

# ===== 窗里：只剩电脑风扇
p,q2=sec(ROOM[0]),sec(BACK[0])+.25;n=int((q2-p)*SR);x=np.arange(n)/SR;e=ss(0,.35,x)*ss(0,.5,(q2-p)-x)*(1-.45*ss(sec(CLICK)-p,sec(CLICK)-p+2,x))
put(st(n,140,1500,-5,.35)*e[:,None],p,vol=.060,rev=.1);put((np.sin(2*np.pi*117*x)*.5+np.sin(2*np.pi*234.4*x)*.25)*e,p,.1,.010,.1)
r=np.random.default_rng(12)
def key(at,v):
    m=int(.05*SR);y=np.arange(m)/SR;put(noise(m,1500,7000,-2,int(at*1e4))*np.exp(-y/.0035)+.5*np.sin(2*np.pi*(190+r.uniform(-25,25))*y)*np.exp(-y/.012)*.25,at,-.18+r.uniform(-.08,.08),v,.22)
    put(noise(m,2200,8000,0,int(at*1e4)+1)*np.exp(-y/.002),at+.055,-.18,v*.35,.2)
for f,v in((374,.42),(376.6,.36),(378.4,.44),(382.6,.36),(384.6,.40),(390,.30),(395.5,.24)):key(sec(f),v)
def cloth(at,dur,vol,pan=0,seed=0):
    m=int(dur*SR);y=np.arange(m)/SR;put(noise(m,500,5200,-4,700+seed)*np.abs(noise(m,3,14,0,701+seed)/.2)*.8*np.sin(np.pi*y/dur)**.8,at,pan,vol,.25)
cloth(sec(399),.38,.22,.1,1)
for k in range(4):cloth(sec(406)+k*.36,.30,.13,.12+.05*(-1)**k,3+k)       # 揉眼
def breath(at,dur,vol,out=True,seed=0):
    """像人的气声：两个共振峰的噪声，呼气往下滑"""
    m=int(dur*SR);y=np.arange(m)/SR;u=y/dur
    if out:e=np.minimum(1,u/.10)*(1-u)**1.5;f1=720-260*u;f2=1750-500*u
    else:e=np.sin(np.pi*np.clip(u,0,1)**1.4)**1.3;f1=900+300*u;f2=2300+500*u
    y2=sweep(m,f1,2.6,800+seed)+.55*sweep(m,f2,2.8,801+seed)+.16*sweep(m,np.full(m,5200.),1.5,802+seed);v=0
    if out:v=.14*sum(np.sin(2*np.pi*np.cumsum(118-26*u)*h/SR)/h**1.6 for h in range(1,9))*np.exp(-((u-.18)/.16)**2) # 一点点嗓音
    put(y2*e+v*.5,at,.02,vol,.22)
breath(sec(441),.62,.26,False,1);breath(sec(456),1.35,.55,True,2)            # 吸一口、叹出来
cloth(sec(471),.75,.26,.05,20)
p=sec(496);m=int(.35*SR);y=np.arange(m)/SR;put(np.sin(2*np.pi*(88*y-60*y*y))*np.exp(-y/.055)*.8+noise(m,90,700,-4,33)*np.exp(-y/.03)*.9,p,0,.36,.25) # 趴下闷响
cloth(sec(529),.7,.20,.05,30)                                                # 抬头
# ===== 天上：光变，很低的一口气，手穿过云
p=sec(516);d=sec(CLICK)-p;n=int(d*SR);x=np.arange(n)/SR;put(sweep2(n,150+130*x/d,1.3,90)*(ss(0,2.4,x)*ss(0,.28,d-x))[:,None],p,vol=.28,rev=.6)
put(st(int(1.9*SR),120,1100,-5,.9)*np.sin(np.pi*np.arange(int(1.9*SR))/(1.9*SR))[:,None]**1.6,sec(SKY[0])-.15,vol=.26,rev=.6)
# ===== 拧亮：木头小旋钮「咔」「哒」，再暖暖地亮起来
def wood(at,f,v,seed):
    m=int(.22*SR);y=np.arange(m)/SR;s=sum(a*np.sin(2*np.pi*f*k*y)*np.exp(-y/dc) for k,a,dc in((1,1,.030),(2.42,.5,.014),(4.1,.22,.007)));s+=noise(m,1100,4200,-3,seed)*np.exp(-y/.0022)*.9;put(s*np.minimum(1,y/.0006),at,.12,v,.42)
for k in range(5):wood(sec(600)+k*.047,900+40*k,.035,900+k)                  # 拧的时候很细的齿感
wood(sec(CLICK)-.052,560,.20,910);wood(sec(CLICK),390,.30,911);boom(sec(CLICK),130,82,.6,.10,.5)
c=sec(CLICK)
for k,(m,dt,v,pn) in enumerate(((67,.02,.115,0),(74,.06,.09,-.35),(79,.13,.075,.35),(83,.24,.06,-.2),(86,.38,.052,.3),(90,.55,.038,-.45),(95,.76,.026,.45),(98,1.02,.018,0))):
    put(bell(HZ(m),4.2-.2*k,((1,1,1),(2.0,.30,.55),(3.0,.10,.35),(4.2,.05,.2)),att=.018+.012*k,dec=1.05),c+dt,pn,v*.72,.9)
n=int(2.6*SR);x=np.arange(n)/SR;put(sweep2(n,420+1500*ss(0,.9,x),1.0,96)*(ss(0,.55,x)*np.exp(-x/.9)*ss(0,.5,2.6-x))[:,None],c,vol=.17,rev=.8) # 光漫开
sparkle(c+.35,c+2.3,14,86,100,.014,31,.9)
# ===== 愣住、笑、摆手
breath(sec(653),.40,.17,False,5);breath(sec(671),.45,.15,True,6)
for k in range(4):cloth(sec(686)+k*.27,.24,.085,.12*(-1)**k,50+k)
for k,(m,f) in enumerate(((69,651),(74,663),(78,676),(81,689),(78,701))):put(bell(HZ(m),2.4,((1,1,1),(2,.25,.4),(3,.06,.25)),att=.012),sec(f),(-.2,.15,-.1,.2,0)[k],.060,.75) # 几个很轻的琴音
# ===== 退回掌心：反向的呼啸，轻
p,q=sec(BACK[0]),sec(BACK[1]);d=q-p+.5;n=int(d*SR);x=np.arange(n)/SR;u=np.clip(x/(q-p),0,1);put(sweep2(n,1500*2**(-3.3*u),.95,120)*(ss(0,.5,x)*(1-.75*u)*ss(0,.7,d-x))[:,None],p,vol=.46,rev=.45)
put(st(int(.8*SR),130,1300,-4,.8)*np.exp(-((np.arange(int(.8*SR))/SR-.34)/.15)**2)[:,None],p+.42*(q-p)-.3,vol=.34,rev=.5)
sparkle(p+.9,q+1.0,18,84,102,.017,41,.8)
# ===== 合拢：软软一声，漏出的那点光还在
cloth(sec(764),1.15,.17,-.1,60);cloth(sec(770),1.1,.15,.12,61)
m=int(.5*SR);y=np.arange(m)/SR;put(np.sin(2*np.pi*(74*y-30*y*y))*np.exp(-y/.09)*np.minimum(1,y/.01),sec(792),0,.17,.35)
put(bell(HZ(86),1.8),sec(793),.1,.032,.9)
sparkle(sec(END)-.2,TT-.4,7,86,100,.010,51,.9)

# ===== 混响：指数衰减的噪声，高频先没
def reverb(x,rt=2.6,pre=.018,seed=2):
    n=int(rt*1.25*SR);y=np.arange(n)/SR;r=np.random.default_rng(seed);L=N+n;o=np.zeros((N,2));f=np.maximum(rfftfreq(n,1/SR),1)
    for c in(0,1):
        w=r.normal(size=n);X=rfft(w);h=irfft(X/(1+(f/1500)**2)**.5/(1+(140/f)**4)**.5,n)*np.exp(-6.9*y/rt)+.35*irfft(X/(1+(1500/f)**2)**.5/(1+(f/6500)**4)**.5,n)*np.exp(-6.9*y/(rt*.42));h=np.r_[np.zeros(int(pre*SR)),h[:n-int(pre*SR)]];h/=np.sqrt((h**2).sum())
        nf=1<<int(np.ceil(np.log2(L)));o[:,c]=irfft(rfft(x[:,c],nf)*rfft(h,nf),nf)[:N]
    return o
# 屋里混响小：进屋那段把送量压住，月亮亮起来再放开
room=1-.62*ss(sec(ROOM[0])-.02,sec(ROOM[0])+.12,t)+.62*ss(sec(CLICK)-.02,sec(CLICK)+.1,t)
tail=1-.72*ss(sec(ROOM[0])-.02,sec(ROOM[0])+.25,t)+.72*ss(sec(CLICK)-.05,sec(CLICK)+.1,t)
mix=dry+reverb(wet*room[:,None])*tail[:,None]*.85
X=rfft(mix,axis=0);f=rfftfreq(N,1/SR);mix=irfft(X*(1/(1+(24/np.maximum(f,.1))**4)**.5)[:,None],N,axis=0)
def true_peak(x):
    m=0.
    for i in range(0,len(x),SR*4):
        q=x[max(0,i-64):i+SR*4+64];n=len(q);m=max(m,abs(irfft(np.concatenate([rfft(q,axis=0),np.zeros((n*2-n//2-1+1,2))]),n*4,axis=0)*4)[64:-64].max())
    return m
def limit(x,th):
    """先软压，再看前 3 毫秒的限幅"""
    from scipy.ndimage import maximum_filter1d,uniform_filter1d
    p=abs(x).max(1);w=int(.006*SR);k=np.minimum(1,th/np.maximum(maximum_filter1d(p,w),1e-9));return x*uniform_filter1d(k,w)[:,None]
mix/=np.percentile(abs(mix),99.93);mix=np.tanh(mix*.86)/.86*PEAK*.86;mix=limit(mix,PEAK*.97)
tp=true_peak(mix);mix*=min(1,PEAK/tp)
def out(p,x):
    x=np.nan_to_num(x);q=np.clip(np.round(x*8388607),-8388608,8388607).astype('<i4');b=q.reshape(-1,1).view(np.uint8).reshape(-1,4)[:,:3].tobytes()
    with wave.open(p+'.tmp','wb') as w:w.setnchannels(2);w.setsampwidth(3);w.setframerate(SR);w.writeframes(b)
    os.replace(p+'.tmp',p)
n0=int(round(T0*SR));fi=np.minimum(1,t/.02);a=mix*fi[:,None]
s=a[:n0].copy();s[-int(.03*SR):]*=np.linspace(1,0,int(.03*SR))[:,None];out(D0+'声.wav',s)
l=a.copy();l[-int(1.0*SR):]*=(np.cos(np.linspace(0,np.pi,int(1.0*SR)))*.5+.5)[:,None];out(D0+'声_留白.wav',l)
print('真峰值 dB',round(20*np.log10(true_peak(s)),2),'长',len(s)/SR,len(l)/SR)
