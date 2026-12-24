"""每次记录一扇窗，挑出来：先在终点机位数每扇窗露出多少像素，再看它在镜头里最早什么时候看得见，按时间一扇扇派下去"""
from run import *
import conf
N=TL.N
def visible(n):
    fs=np.r_[np.arange(44,132,4),np.arange(132,289,6)]; V=np.zeros((len(fs),n),np.int32)
    for i,f in enumerate(fs): w=look_win(f,960); V[i]=np.bincount(w[w>=0],minlength=n)
    full=np.mean([np.bincount(w[w>=0],minlength=n) for w in (look_win(288,1920,s) for s in (1,2,3))],0); return fs,V,full
def pick(W,kind,tag,fs,V,full,minpx=22):
    n=len(W); r=np.random.default_rng(1268); c,fv=camera(288); P=c[:3]; R,U,D=c[3:6],c[6:9],c[9:12]; d=W['c']-P; z=d@D; tx=math.tan(math.radians(fv/2)); sx=(d@R)/z/tx; sy=(d@U)/z/tx   # 屏幕位置，-1..1 横
    ok=(full>=minpx)&(kind!=2)&(W['c'][:,1]<400); ok[:2]=False; print('这座城里能亮的窗',int(ok.sum())+1,'扇，要亮',N,'扇'); most=int(ok.sum())+1
    if N>most: raise SystemExit(f'记录有 {N} 次，这座城最多亮 {most} 扇。改成一扇窗代表几次，或者只取最近一段')
    lf=TL.light_frames(); hs=np.hypot(sx-sx[0],(sy-sy[0])*1.15)      # 离英雄楼多远（屏幕上）
    # 先定哪些该亮：一栋楼里有热闹有冷清，成团，离英雄楼近的密
    ntag=tag.max()+1; mood=r.normal(0,1,ntag)[tag]; c3=W['c']*.035; low=np.sin(c3[:,0]*1.9+1.3)*np.sin(c3[:,2]*2.7+.4)+np.sin(c3[:,0]*.9+c3[:,2]*1.7+2.); score=.45*mood+.35*low+r.normal(0,1.,n)+.35*np.log(np.maximum(full,1)/60)+1.0*np.exp(-(hs/.15)**2); score[~ok]=-99
    first=np.full(n,999); 
    for i in range(len(fs)-1,-1,-1): first[V[i]>=6]=fs[i]
    sel=list(np.argsort(-score)[:N-1]); S=np.zeros(n,bool); S[sel]=True
    # 派时间：第 i 扇在 lf[i] 亮，那一刻必须在镜头里、没被挡
    order=np.full(n,-1); order[0]=0; left=S.copy(); key=hs*.8+r.normal(0,.13,n)+.05*r.exponential(1,n); at=np.searchsorted(fs,lf,side='right')-1; at=np.clip(at,0,len(fs)-1); swaps=0
    early=int((lf<136).sum()); lone=r.random(N)
    for i in range(1,N):
        if 6<i<early and lone[i]>.20:      # 前三十多天零零星星：大半散在全城各处，镜头退到那里时已经亮着
            c=np.nonzero(left&(V[at[i]]<6)&(first<230))[0]
            if len(c): q=c[np.argmax(r.random(len(c))*(.35+hs[c]))]; order[q]=i; left[q]=False; continue
        j=at[i]; j2=min(j+1,len(fs)-1); vis=(V[j]>=6)&(V[j2]>=6); c=np.nonzero(left&vis)[0]
        if len(c)==0:   # 镜头里不够，就从没选的里补一扇，退掉一扇最晚的
            c=np.nonzero(ok&~S&vis&(order<0))[0]
            if len(c)==0: c=np.nonzero(ok&(order<0))[0]; q=c[np.lexsort((key[c],first[c]))[0]]; print('这扇亮的时候还没进镜头：第',i,'扇，亮在',round(lf[i],1),'帧，最早看得见在',first[q],'帧')
            else: q=c[np.argmin(key[c])]
            if S[q]: left[q]=False; order[q]=i; continue
            g=np.nonzero(left)[0]; g=g[np.argmax(key[g]-score[g]*.05)]; S[g]=False; left[g]=False; S[q]=True; swaps+=1
        else: q=c[np.argmin(key[c])]
        order[q]=i; left[q]=False
    assert (order>=0).sum()==N and len(set(order[order>=0]))==N; print('换过',swaps,'扇')
    v=full[(order>=1)]; assert v.min()>=12,'有亮窗看不清'; print('亮窗像素 最少',v.min(),'中位',np.median(v),'最多',v.max()); return order,sx,sy
def load(fresh=False):
    W,kind,tag,nf=build(); h=hashlib.md5(''.join(open(os.path.join(conf.HERE,n)).read() for n in ('kit.py','city.py','pick.py','run.py')).encode()+TL.light_frames().tobytes()).hexdigest()
    if not fresh and os.path.exists(CACHE):
        q=np.load(CACHE)
        if str(q['h'])==h: return W,q['order']
    t=time.time(); fs,V,full=visible(len(W)); print('数窗',round(time.time()-t,1),'秒'); order,sx,sy=pick(W,kind,tag,fs,V,full); conf.save(CACHE,lambda t: np.savez(t,h=h,order=order,full=full)); return W,order
def on_at(order,f,mode='time'):
    """每扇窗在第 f 帧的亮度倍率。刚亮时闪一下再稳住"""
    lf=TL.light_frames(); on=np.zeros(len(order),f4); q=order>=0; a=f-lf[order[q]]
    e=np.clip(a/2.5,0,1); e=e*e*(3-2*e)*(1+.9*np.exp(-np.maximum(a,0)/5.)*np.clip((22-a)/8,0,1)); e[a<0]=0
    on[q]=e if mode=='time' else 1. if mode=='full' else 0.; on[RX]=1.; 
    if mode=='dark': on[0]=0
    return on
