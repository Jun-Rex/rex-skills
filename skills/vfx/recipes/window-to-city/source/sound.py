"""全片声音，全部用代码合成，没有外来素材、没有音乐。跟 timeline.py 走，改了节拍重跑就对上。
用法：sound.py 输出目录 [窗位置.json]   → 整段.wav 拉开.wav 循环.wav 熄灯.wav（48k 立体声 24bit，峰值不超过 -1 dB）"""
import sys, os, json, wave, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
import timeline as T
SR=48000; N=int(T.END/T.FPS*SR); t=np.arange(N)/SR; rng=np.random.default_rng(1224)
def fs(f): return int(round(f/T.FPS*SR))
def bp(x,lo,hi,o=2): return sosfilt(butter(o,[lo,hi],'band',fs=SR,output='sos'),x,axis=0)
def lp(x,f,o=2): return sosfilt(butter(o,f,'low',fs=SR,output='sos'),x,axis=0)
def hp(x,f,o=2): return sosfilt(butter(o,f,'high',fs=SR,output='sos'),x,axis=0)
def env(pts): p=np.array(pts,float); return np.interp(t*T.FPS,p[:,0],p[:,1])
def put(buf,at,x,g=1,pan=0):
    i=fs(at)
    if i>=len(buf) or i<0: return
    x=x[:len(buf)-i]; a=(pan+1)*np.pi/4; buf[i:i+len(x),0]+=x*g*np.cos(a)*1.414; buf[i:i+len(x),1]+=x*g*np.sin(a)*1.414
def loopnoise(n,seed): 
    """周期正好 n 个样本的噪声，首尾天然相接"""
    r=np.random.default_rng(seed); X=np.fft.rfft(r.standard_normal((n,2)),axis=0); return X,np.fft.rfftfreq(n,1/SR)
P=fs(T.PERIOD)
def tile(x): return np.tile(x,(N//P+2,1))[:N]
# 循环段从 LOOP0 开始，周期铺满全片，所以相位对得上
off=fs(T.LOOP0)%P
def bed(shape,seed):
    X,f=loopnoise(P,seed); y=np.fft.irfft(X*shape(f)[:,None],P,axis=0); y/=np.abs(y).max(); return tile(np.roll(y,off,axis=0))
# 夜里的空气：低低的风
air=bed(lambda f:1/np.maximum(f,30)**1.1*(f>30)*(f<2500),3); slow=.75+.25*np.sin(2*np.pi*(np.arange(N)-off)/P)[:,None]
# 一城的电流声：频率都取 1/周期 的整数倍，绕一圈正好回到原相位
base=T.FPS/T.PERIOD; hum=np.zeros((N,2)); ts=(np.arange(N)-fs(T.LOOP0))/SR
for k,(fr,a) in enumerate([(50,.8),(100,1),(150,.35),(200,.42),(300,.20),(400,.13),(600,.06),(900,.03)]):
    for c in range(2):
        for d in (-1,0,2): hum[:,c]+=a/3*np.sin(2*np.pi*(round(fr/base)+d*(c+1))*base*ts+rng.uniform(0,6.28))
glass=bed(lambda f:np.exp(-((np.log(np.maximum(f,1)/2600))/.55)**2),7)   # 灯火密了以后那层细碎的亮
on=T.light_frames(); order=np.arange(len(on)); lit=np.array([np.searchsorted(on,f,'right') for f in np.arange(T.END+1)])/len(on)
pos=json.load(open(sys.argv[2])) if len(sys.argv)>2 else None          # [[横向 -1..1, 远近 0..1], ...] 按亮灯次序
if pos is None: pos=np.stack([np.clip(rng.normal(0,.18+.5*order/len(on)),-1,1),np.clip(order/len(on)*.8+rng.uniform(0,.2,len(on)),0,1)],1)
pos=np.asarray(pos,float)
beats=[T.DARK0+b for b in T.DARK_BEATS]; left=np.ones(T.END+1)          # 熄灯时还剩多少
for i,b in enumerate(beats): left[b:]=1-(i+1)/len(beats)
level=np.interp(t*T.FPS,np.arange(T.END+1),lit*left); level=lp(level,14,1)[:,None]
near=env([(0,1),(T.HOLD,1),(T.HOLD+50,.34),(T.HOLD+110,.08),(T.LOOP0,.0),(beats[-1],.0),(beats[-1]+14,.10),(T.END,.10)])[:,None]
dry=air*slow*(.030+.026*(1-near))+hum*(.0035*near+.052*level**.8)+glass*(.020*level**1.6)
# 敲键盘：软胶小爪子落在键上，近处清楚，拉远就听不见
key=np.zeros((N,2)); f=3.
while f<T.HOLD+100:
    n=int(.05*SR); tt=np.arange(n)/SR; fr=rng.uniform(900,1500); x=np.exp(-tt*rng.uniform(140,220))*(np.sin(2*np.pi*fr*tt)*.35+rng.standard_normal(n)*.5)+np.exp(-tt*90)*np.sin(2*np.pi*rng.uniform(170,230)*tt)*.55
    put(key,f,x,rng.uniform(.5,1),rng.uniform(-.15,.2)); f+=rng.choice([2.4,3,3.6,3,8],p=[.3,.3,.2,.12,.08])*rng.uniform(.9,1.1)
key=lp(key,5200)*near*.16
# 每扇窗亮起：开关「嗒」一下，灯丝轻轻「叮」一声。越远越闷越轻，密了就连成一片
wet=np.zeros((N,2)); sw=np.zeros((N,2))
for i in range(1,len(on)):
    d=pos[i,1]; n=int(.34*SR); tt=np.arange(n)/SR; g=(1-.80*d)*(1.0 if i<60 else .62 if i<345 else .36)*rng.uniform(.7,1.15)
    c=np.exp(-tt*420)*rng.standard_normal(n)*.55+np.exp(-tt*110)*np.sin(2*np.pi*rng.uniform(240,420)*tt*(1-.3*tt))*.8
    fr=rng.uniform(1500,3900)*(1-.35*d); ting=np.exp(-tt*rng.uniform(11,24))*(np.sin(2*np.pi*fr*tt)+.5*np.sin(2*np.pi*fr*2.76*tt)*np.exp(-tt*20))*.16*(1-np.exp(-tt*900))
    put(sw,float(on[i]),c+ting,g,float(np.clip(pos[i,0],-1,1))*.85)
# 炸开那几秒的推力：从地底升上来的低频和一股越来越亮的风，压在最后一扇亮起那下
a0,a1=T.HOLD+92,T.FULL; u=np.clip((t*T.FPS-a0)/(a1-a0),0,1); push=u**2.4*(t*T.FPS<a1)
nz=rng.standard_normal((N,2)); rise=np.zeros((N,2)); B=1024
for lo,hi,p in ((90,240,1.6),(240,700,2.6),(700,2200,4.2),(2200,7000,6.5)): rise+=bp(nz,lo,hi)*(u**p*(t*T.FPS<a1))[:,None]*.30
ph=2*np.pi*np.cumsum(32+26*u**1.5)/SR; rise+=(np.sin(ph)*push*.34)[:,None]; rise=lp(rise,9000)
def boom(f0,f1,dec,n=2.6,click=.3,drive=1.6):
    m=int(n*SR); tt=np.arange(m)/SR; ph=2*np.pi*np.cumsum(f1+(f0-f1)*np.exp(-tt*26))/SR; x=np.sin(ph)*np.exp(-tt*dec); x=np.tanh(x*drive)/np.tanh(drive); r=rng.standard_normal(m); return x+lp(r,900)*np.exp(-tt*32)*click*2.2+hp(r,1800)*np.exp(-tt*160)*click*.6
hit=np.zeros((N,2)); put(hit,T.FULL,boom(95,34,1.9,3.4,.42),.62)
# 熄灯：一排总闸往下砸。远的闷，越近越重，最后一下是小水獭那扇，轻轻一声
nb=len(beats)
for i,b in enumerate(beats[:-1]):
    k=(i+1)/(nb-1); put(hit,b,boom(120+30*k,38+10*(1-k),6.5-2.4*k,1.5,.35+.35*k),.26+.40*k,(-.35 if i%2 else .35)*(1-k)); m=int(.12*SR); tt=np.arange(m)/SR; put(hit,b,np.exp(-tt*70)*np.sin(2*np.pi*(620-160*k)*tt)*.5+np.exp(-tt*260)*rng.standard_normal(m)*.7,.10+.20*k)
m=int(.3*SR); tt=np.arange(m)/SR; put(hit,beats[-1],np.exp(-tt*300)*rng.standard_normal(m)*.5+np.exp(-tt*60)*np.sin(2*np.pi*310*tt)*.7,.20,-.1)
# 空间：一个大的城市回声，一个小的屋里回声
def ir(sec,dec,lo,hi,pre=.012): m=int(sec*SR); tt=np.arange(m)/SR; x=np.random.default_rng(int(sec*100)).standard_normal((m,2))*np.exp(-tt*dec)[:,None]*(1-np.exp(-tt*60))[:,None]; x=bp(x,lo,hi); x=np.concatenate([np.zeros((int(pre*SR),2)),x]); return x/np.sqrt((x**2).sum(0))
def rev(x,h): return np.stack([fftconvolve(x[:,c],h[:,c])[:N] for c in range(2)],1)
city=ir(2.8,2.0,120,4200,.03); room=ir(.35,16,200,6000,.004)
events=key+rev(key,room)*.5+sw*.17+rev(sw,city)*.13+rise*.55+rev(rise,city)*.10+hit*.85+rev(hit,city)*.22
def soft(x): return np.tanh(x*1.5)/np.tanh(1.5)
steady=soft(dry*1.7); mix=soft(dry*1.7+events)
from scipy.signal import resample_poly; from scipy.ndimage import maximum_filter1d,minimum_filter1d,convolve1d
TP=-2.2                          # 真实峰值上限（dBTP），给转成 AAC 时的上冲留余量，成片不超过 -1
def tpk(x): return np.abs(resample_poly(x,8,1,axis=0)).max(1)
def limit(x):
    """按播放时的真实峰值压：只在冒头的那一小下前后各十毫秒收一点，别处不动"""
    p=maximum_filter1d(tpk(x),17)[::8][:len(x)]; a=minimum_filter1d(np.minimum(1,10**(TP/20)/np.maximum(p,1e-9)),961); h=np.hanning(963)[1:-1]; return x*np.minimum(convolve1d(a,h/h.sum(),mode='nearest'),1)[:,None]
g=10**(-1.5/20)/np.abs(mix).max(); mix=limit(mix*g)/g
# 循环段单独出一条只有底噪和电流声的，首尾严丝合缝；整段里那几秒保留爆开之后的余响
s0,s1,s2=fs(T.LOOP0),fs(T.LOOP1),N; parts={'整段':mix,'拉开':mix[:s0],'循环':steady[s0:s1],'熄灯':mix[s1:]}
out=sys.argv[1]; os.makedirs(out,exist_ok=True)
for k,v in parts.items():
    v=v*g
    if k in('整段','熄灯'): m=int(.12*SR); v[-m:]*=np.linspace(1,0,m)[:,None]
    q=(np.clip(v,-1,1)*8388607).astype('<i4'); b=q.view(np.uint8).reshape(-1,4)[:,:3].tobytes(); w=wave.open(f'{out}/{k}.wav','wb'); w.setnchannels(2); w.setsampwidth(3); w.setframerate(SR); w.writeframes(b); w.close()
    print(k,round(len(v)/SR,3),'秒 真实峰值',round(20*np.log10(tpk(v).max()),2),'dB 均方',round(10*np.log10((v**2).mean()),1))
s=steady*g; print('循环接缝跳变',float(np.abs(s[s1-1]-s[s0]).max()),'平常相邻样本',float(np.abs(np.diff(s[s0:s1],axis=0)).max()))
