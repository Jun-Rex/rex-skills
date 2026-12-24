# 全部音效用公式合成，没有外部素材，没有音乐。python sound.py 输出目录   出 整段.wav 和四段各自的 wav（48k 双声道）
import numpy as np, wave, sys, os
from scipy.signal import butter,sosfilt,sosfiltfilt
from timing import *
SR=48000; 起={};n=0
for a,k in 段: 起[a]=n; n+=k
总=n; N=int(总/FPS*SR); r=np.random.default_rng(8); out=np.zeros((N,2)); s=lambda a,k:(起[a]+k)/FPS
bp=lambda x,a,b,o=2:sosfilt(butter(o,[a,b],'band',fs=SR,output='sos'),x); lp=lambda x,a,o=2:sosfilt(butter(o,a,'low',fs=SR,output='sos'),x); hp=lambda x,a,o=2:sosfilt(butter(o,a,'high',fs=SR,output='sos'),x)
def 放(t,x,g=1.,pan=0.):
    i=int(t*SR); 
    if i<0: x=x[-i:]; i=0
    x=x[:max(N-i,0)]; a=(pan+1)*np.pi/4; out[i:i+len(x),0]+=x*g*np.cos(a)*1.414; out[i:i+len(x),1]+=x*g*np.sin(a)*1.414
T=lambda d:np.arange(int(d*SR))/SR; env=lambda t,a,d:np.minimum(t/a,1)*np.exp(-t/d)
def 磕(f,d,k=6): t=T(.30); return sum(np.sin(2*np.pi*f*m*t+r.uniform(0,6))*np.exp(-t/(d/m**.7))/m**.8 for m in (1,2.76,5.4,8.93,1.49,3.7)[:k])*np.minimum(t/.0006,1)
def 泡(f0,d,up=1.8): t=T(d*5); return np.sin(2*np.pi*np.cumsum(f0*(1+up*t/(d*5)))/SR)*env(t,.001,d)     # 小水泡/水滴
# 屋里的底噪（停住时抽空，落地后回来）
bg=np.stack([lp(r.standard_normal(N),380),lp(r.standard_normal(N),380)],1); bg/=np.abs(bg).max(); g=np.ones(N); tt=np.arange(N)/SR; t0=s('碰倒',停住帧); t1=s('落地',10)
g=np.where(tt<t0,1,np.where(tt<t1,.0,np.clip((tt-t1-1.0)/1.6,0,1)*.8)); g=np.convolve(g,np.ones(960)/960,'same'); out+=bg*g[:,None]*.030
# 一、碰倒：磕一下，瓷杯滚，咖啡甩出来
放(s('碰倒',5.2),磕(310,.03)+.6*磕(1240,.05),.13,-.1); 放(s('碰倒',11),磕(620,.02),.03)
t=T(.75); w=bp(r.standard_normal(len(t)),260,2600)*np.clip((t/.62),0,1)**2.6*np.where(t<.62+.0,1,0); w*=1+.5*np.sin(2*np.pi*np.cumsum(13+22*t)/SR); 放(s('碰倒',停住帧)-.62,w,.42)
放(s('碰倒',19.6),磕(880,.06)+.7*磕(2130,.05)+1.2*磕(190,.02),.20,.15)
for i in range(26): 放(s('碰倒',14.5+8.4*(i/26)**.7),泡(r.uniform(420,1500),r.uniform(.006,.018)),.05*r.uniform(.4,1),r.uniform(-.5,.5))
# 停住：所有声音在三帧里被抽走，只剩一口闷下去的低频
a=int(t0*SR); m=int(.018*SR); out[a:a+m]*=np.linspace(1,0,m)[:,None]**2; out[a+m:]*=0
out[a+m:]+=bg[a+m:]*g[a+m:,None]*.030
t=T(.7); 放(t0,np.linspace(1,0,len(t))**.5*np.sin(2*np.pi*np.cumsum(92*np.exp(-t/.22)+27)/SR)*env(t,.004,.26),.42)
t=T(.35); x=bp(r.standard_normal(len(t)),900,7000)*np.exp(-t/.035); 放(t0,x,.10)
# 二、停住以后：几乎没有声音。只有极轻的玻璃似的泛音，正好走完整数个周期，循环接得上
L=108/FPS; 
def 环声(t): 
    c=lambda f:round(f*L)/L; y=np.zeros((len(t),2))
    for f,a_,k in((55,.55,1),(110.2,.16,2),(1318,.030,1),(1977,.020,2),(2637,.013,3),(3951,.007,2)): e=.55+.45*np.sin(2*np.pi*k*t/L+f); y[:,0]+=a_*e*np.sin(2*np.pi*c(f)*t+f); y[:,1]+=a_*e*np.sin(2*np.pi*c(f*1.003)*t+f*1.7)
    return y
z=(tt-s('循环',0)); e=np.clip((tt-t0-.2)/.5,0,1)*np.clip((s('落地',9)-tt)/.12,0,1); out+=环声(z)*e[:,None]*.075
# 三、计算：每蹦一个词元，键一下，后面跟着一大群越来越密的细响，底下越压越沉
S0=s('铺满',0); 群=np.zeros((N,2))
for i,f in enumerate(蹦字帧):
    q=S0+f/FPS; k=(i+1)/len(词元); t=T(.12); 放(q,磕(1500+35*i,.012,4),.10+.05*k,(-.25+.5*(i%5)/4)); t=T(.4); 放(q,np.sin(2*np.pi*np.cumsum(120*np.exp(-t/.05)+44)/SR)*env(t,.002,.09),.20+.18*k)
    n_=int(120+420*k)
    for u in r.exponential(.16,n_): 
        L_=int(r.uniform(.002,.007)*SR); f_=np.exp(r.uniform(np.log(1200),np.log(9000))); y=np.sin(2*np.pi*f_*np.arange(L_)/SR)*np.hanning(L_); j=int((q+.015+min(u,1.2))*SR); p=r.random()
        if j+L_<N: 群[j:j+L_,0]+=y*(1-p);群[j:j+L_,1]+=y*p
t2=s('落地',0); 群*=np.where(tt<t2,1,0)[:,None]; out+=群*.030
z=np.clip((tt-S0)/(满),0,1)*(tt<t2+.45); lo=np.sin(2*np.pi*np.cumsum(36+22*z)/SR)*z**1.7*.20+lp(r.standard_normal(N),900)*z**2.4*.16*(1+.35*np.sin(2*np.pi*np.cumsum(5+9*z)/SR)); hi=bp(r.standard_normal(N),2500,9000)*z**3*.045
收=np.where(tt<t2,1,np.clip(1-(tt-t2)/.10,0,1)); out+=np.stack([lo+hi,lo+np.roll(hi,331)],1)*收[:,None]
# 四、恢复：满屋的计算倒吸回屏幕，空一下，咖啡砸地
t=T(.46); x=(t/.46)**2.6; y=bp(r.standard_normal(len(t)),300,8000)*x*.55+np.sin(2*np.pi*np.cumsum(70+900*(t/.46)**3)/SR)*x*.16; y[-240:]*=np.linspace(1,0,240); 放(t2,y,.62)
hit=s('落地',13.6); out[int((t2+.46)*SR):]*=1
放(t2+.462,磕(2400,.01,3),.05)
def 噪(d,a,b,at,de): t=T(d); return bp(r.standard_normal(len(t)),a,b)*env(t,at,de)
放(hit,噪(.5,300,5200,.0012,.030),1.35); 放(hit,噪(.9,90,520,.002,.075),1.5); t=T(.6); 放(hit,np.sin(2*np.pi*np.cumsum(105*np.exp(-t/.03)+52)/SR)*env(t,.001,.085),.95); 放(hit+.004,噪(1.2,1500,9000,.004,.11),.40,-.3); 放(hit+.030,噪(1.0,700,4200,.006,.10),.50,.3); 放(hit+.085,噪(.8,400,3000,.006,.09),.42,-.1); 放(hit+.16,噪(.8,500,3400,.01,.10),.26,.2)
for i in range(150): d=r.exponential(.26); 放(hit+.05+d,泡(np.exp(r.uniform(np.log(380),np.log(2600))),r.uniform(.004,.016)),.16*np.exp(-d/.5)*r.uniform(.2,1),r.uniform(-.8,.8))
for d,f_,g_ in((1.45,620,.10),(1.92,540,.075),(2.60,700,.05)): 放(hit+d,泡(f_,.022,.9),g_,.12)
# 小房间混响（只给落地以后）
ir=np.stack([r.standard_normal(int(.5*SR))*np.exp(-T(.5)/.085) for _ in(0,1)],1); wet=out.copy(); wet[:int((hit-.01)*SR)]=0; nf=1<<int(np.ceil(np.log2(N+len(ir)))); wet=np.fft.irfft(np.fft.rfft(wet,nf,axis=0)*np.fft.rfft(lp(ir.T,5200).T,nf,axis=0),nf,axis=0)[:N]; out+=wet*.028
out=hp(out.T,24).T; e=int(.25*SR); out[-e:]*=np.linspace(1,0,e)[:,None]
k=np.abs(out).max(); 顶=10**(-1.5/20); out=np.tanh(out/k*1.35)/np.tanh(1.35)*顶
def 存(fn,x): w=wave.open(fn,'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes()); w.close(); print(fn,len(x)/SR,'秒 峰值',round(20*np.log10(np.abs(x).max()+1e-9),2),'dB')
O=sys.argv[1]; os.makedirs(O,exist_ok=True); 存(O+'/整段.wav',out)
for a,k in 段:
    i=起[a]*SR//FPS; x=out[i:i+k*SR//FPS].copy()
    存(f'{O}/{a}.wav',x)
