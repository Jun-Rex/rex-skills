"""问话成风 72 帧：问话拆成一股光从左吹到右，经过谁谁就一歪、一亮；风过去，各自落回真实可能性的亮度。"""
from common import *
import cv2
K=X.K;角=np.radians(130.);A外=np.array([np.cos(角),np.sin(角),0.]);A右=np.array([A外[1],-A外[0],0.])       # 朝看台外看时，画面右手边
毫米=26
def 机位(f):
    k=float(线(f,[(0,0),(36,.55),(72,1.)]));r=20.4+.9*k;u=.10-.15*k;眼=A外*r+A右*u+[0,0,5.35-.25*k];看=A外*(r+10)+A右*(u-.02*k)+[0,0,5.0+.15*k];return 眼,看
座=[('每个人',-1.55,16,1.16),('你',.95,16,1.16),('作为一个',3.35,16,1.12),('不一定',-3.35,16,1.12)]      # 字, 横向, 第几排, 大小
def 备(st):
    C=st.C;词=[(i,w,p) for i,w,p in H.近处词()[0]];号={w:i for i,w,_ in 词};g=np.random.default_rng(8);用=[];行=[];字=[]
    def 找(u,k):
        a=角-u/R[k];q=np.flatnonzero(C['排']==k);d=np.abs((C['角'][q]-a+np.pi)%(2*np.pi)-np.pi);
        for j in q[np.argsort(d)]:
            if j not in 用: 用.append(j);return j
    for w,u,k,_ in 座: 行.append(找(u,k));字.append(号[w])
    前排=[(w,u,k) for w,u,k in [('可能',-2.45,16),('其实',-.6,16),('我',.15,16),('也许',1.9,16),('因为',2.55,16),('很多',4.4,16),('你可以',-4.4,16),('没有',-5.4,16),('或许',5.3,16),('当然',-.2,18),('有时候',-2.9,18),('我们',2.4,18)] if w in 号]
    for w,u,k in 前排: 行.append(找(u,k));字.append(号[w])
    主=[w for w,*_ in 座]+[w for w,*_ in 前排];余=[(i,w) for i,w,_ in 词[:84] if w not in 主]
    排=[24,18,24,32,24,17,40,24,32,19,24,32,40,25,24,48,32,20,24,40,33,24,56,32,48,24,40,32,64,25,48,33,40,56,32]
    for j,(i,w) in enumerate(余):
        k=排[j%len(排)];宽=(R[k]-20)*.60;u=((j*.618034+.13)%1*2-1)*宽
        if k==16: u=6.2
        行.append(找(u,k));字.append(i)
    e=机位(36)[0];d=np.hypot(C['x']-e[0],C['y']-e[1]);d[行]=1e9;序=np.argsort(d);余词=[i for i,_,_ in 词[84:]];g.shuffle(余词);喜=[号[w] for w in '没关系 担心 努力 希望 试着 大家 可以 帮助 一定 我会 相信 慢慢 加油 今天 休息 感觉 也 请 先 让 都 会 有 能 好 爱 和 我的 他们 朋友 时间 需要 为什么 但是 任何 一个 如果 生活 这个 学习 理解'.split() if w in 号 and 号[w] not in 字];坏={号[w] for w in ('性','脱','射','裸','淫','奸','屁','机器人') if w in 号};余词=喜+[i for i in 余词 if i not in 喜 and i not in 坏]
    主位=np.argsort(np.hypot(C['x']-心[0],C['y']-心[1]))[0];行.append(主位);字.append(台.号(T.主角));序=序[(序!=主位)][:len(余词)]
    近=S.沿途近集(st,[A外*r+A右*u+[0,0,4.] for r in(23,27,31) for u in(-7,-3.5,0,3.5,7)],7.5,420)
    # 每个小家伙被风头扫到的时刻（帧）
    眼,看=机位(36);v=np.stack([C['x'],C['y'],C['z']+.8],1)-眼;前=(看-眼)/np.linalg.norm(看-眼);右=np.cross(前,[0,0,1.]);右/=np.linalg.norm(右);dep=np.maximum(v@前,.5);横=np.clip((v@右)/dep/(18/毫米),-1.5,1.5)
    中=9+50*(横+1)/2+g.normal(0,.8,len(横))+np.minimum(dep*.045,6)
    # 问话的字拆成光点
    from PIL import Image,ImageDraw,ImageFont
    im=Image.new('L',(1640,220));ImageDraw.Draw(im).text((20,0),T.问话,font=ImageFont.truetype(os.environ['BW_HOME']+'/fonts/NotoSansSC500.ttf',196),fill=255);m=np.argwhere(np.asarray(im)>128);m=m[g.choice(len(m),5200,replace=False)]
    点=np.stack([m[:,1]/1640,(m[:,0]-120)/1640],1);return dict(行=行,字=字,序=序,余词=余词,近=近,中=中,点=点,乱=g.normal(0,1,(len(点),6)),相=g.random(len(C['x'])))
def 风头(f): return -1.+2*(f-9)/50.
def 帧(st,s,f,n,W):
    C=st.C;N=H.总数;t=T.秒('问话成风',f);眼,看=机位(f);H.换字(C,s['行']+list(s['序']),s['字']+s['余词']);亮=亮度(真概率())[C['字']];远倍=np.where(C['排']>17,1.55,1.);q=(f-s['中'])/24
    g=np.random.default_rng(6);b=S.朝(C['x'],C['y'],*机位(36)[0][:2]);C['朝向']=S.混角(C['朝向'],b,.55)
    for (w,u,k,大),i in zip(座,s['行']): C['大小'][i]=大;C['朝向'][i]=b[i]+.06*np.sign(u)
    闪=np.where(q>0,np.exp(-np.maximum(q,0)*4.6),np.exp(np.minimum(q,0)*16));歪=np.where(q>-.06,.46*ss(-.06,.09,q)*np.exp(-np.maximum(q,0)*3.1)*np.cos(np.maximum(q-.05,0)*9.5),0)
    主行={int(i):w for (w,*_),i in zip(座,s['行'])}
    def 导演(i,p,e,r):
        a=歪[i]*r.uniform(.75,1.2);Q=float(q[i]);L=亮[i];p[K['歪']]+=a*.45;p[K['侧弯']]+=a*.9;p[K['歪头']]+=.4*歪[i];p[K['芯侧']]+=a*4.;p[K['压扁']]*=1-.10*float(闪[i])*(Q>0)
        后=float(ss(.25,.85,Q))
        if Q>-.1: e['眼大']=e.get('眼大',1)*(1+.12*float(闪[i]));e['眉高']=e.get('眉高',0)+.25*float(闪[i])
        if Q>0 and Q<.3: e['上皮']=max(e.get('上皮',0),float(np.sin(np.pi*Q/.3))*.75)
        if L>.16:    # 亮了：站直、弹一下、举手
            j=float(弹(max(Q-.18,0),6,13));p[K['压扁']]+=(1.09-p[K['压扁']])*min(j,1.25);p[K['点头']]+=(-.12-p[K['点头']])*后
            w=主行.get(i,'')
            手=dict(每个人=(.30,.12,1.05,.30,.10,1.02),你=(.75,.15,.62,-.2,.72,.30),作为一个=(.18,.28,-.55,.22,.10,1.08),不一定=(.55,.35,.15,.60,.35,.12)).get(w,(.35,.15,.9,.45,.1,-.6))
            for k,z in zip(('左手外','左手前','左手上','右手外','右手前','右手上'),手): p[K[k]]+=(z-p[K[k]])*min(j,1.15)
            e.update(嘴弯=e.get('嘴弯',.5)*(1-后)+.85*后,嘴开=e.get('嘴开',0)*(1-后)+(.75 if w in('每个人','你') else .4)*后,上皮=e.get('上皮',0)*(1-.8*后),嘴圆=e.get('嘴圆',0)*(1-后),眉斜=e.get('眉斜',0)*(1-后))
        else:        # 没亮：手慢慢落下来，低头看看自己的肚子
            h=float(ss(.35,1.15,Q))*r.uniform(.55,1.)
            for k,z in(('左手上',-.72),('右手上',-.72),('左手外',.35),('右手外',.35),('左手前',.3),('右手前',.3)): p[K[k]]+=(z-p[K[k]])*h
            p[K['点头']]+=.16*h;p[K['芯弯']]+=.7*h;p[K['压扁']]*=1-.03*h;e['嘴弯']=e.get('嘴弯',.5)*(1-h)-.35*h;e['嘴开']=e.get('嘴开',0)*(1-h);e['视y']=e.get('视y',0)*(1-h)-.35*h;e['眉斜']=e.get('眉斜',0)*(1-h)-.28*h
    O,near=S.布(st,眼,看,毫米,中距=400.,W=W,近集=s['近'],近res=.026 if W<1500 else .018,望镜头=0.,导演=导演,t秒=t,活力=.8)
    中=np.ones(N,bool);中[near]=False;k=歪*中*.75;O[:N,2]+=k*A右[0]*O[:N,10];O[:N,6]+=k*A右[1]*O[:N,10]
    落=ss(.02,.55,q);颤=1+.05*np.sin(t*9+s['相']*40);前光=1-ss(-.1,.1,q)
    O[:N,台.芯光]=O[:N,台.芯光]*.45*前光+1.25*闪+1.15*亮**.8*落*颤*远倍+.02;O[:N,台.灯]=O[:N,台.灯]*.35*前光+.46*闪+.95*亮*落*颤*(亮>.03)*远倍
    x=风头(f);前=(看-眼)/np.linalg.norm(看-眼);右=np.cross(前,[0,0,1.]);右/=np.linalg.norm(右);强=float(ss(-1.5,-1.,x)*ss(1.5,1.05,x));P=眼+前*8.5+右*(x*18/毫米*8.5)+[0,0,2.6]
    暗=1-.55*float(ss(14,64,f))
    灯=[rt.light(tuple(眼+A右*-6+[0,0,6]),(2.2,0,0),(0,2.2,0),tuple(np.array((.42,.56,1.5))*暗),tuple(A外*.7+A右*.5+[0,0,-.6]),reach=10),rt.light(tuple(A外*44+A右*10+[0,0,22]),(6,0,0),(0,6,0),tuple(np.array((.26,.36,1.3))*暗),tuple(-A外*.7+[0,0,-.7]),reach=30),rt.light((30,40,170),(50,0,0),(0,50,0),(.10,.17,.66),(0,0,-1),disk=1,reach=400)]
    if 强>.01: 灯.append(rt.light(tuple(P),(.9,0,0),(0,.9,0),tuple(np.array((5.2,3.2,1.25))*强),(0,0,-1),disk=1,reach=6))
    for (w,u,k_,大),i in zip(座,s['行']):   # 四盏最亮的，把旁边人的脸也照暖
        L=float(亮[i]*落[i])
        if L>.02: 灯.append(rt.light((C['x'][i]-A外[0]*.95,C['y'][i]-A外[1]*.95,C['z'][i]+.75),(.25,0,0),(0,0,.25),tuple(np.array((3.2,1.75,.6))*L),tuple(A外),reach=2.2))
    def 叠(o):
        h,w=o.shape[:2];buf=np.zeros((h,w),np.float32);p=s['点'];z=s['乱']
        for v,ff in enumerate(np.linspace(f,f+.5,5)):
            散=float(ss(24,60,ff))*.8;X0=风头(ff)+.16-(1-p[:,0])*(1.05+.5*散)-np.abs(z[:,0])*.30*散;Y0=-.17+p[:,1]*1.05*(1-.45*散)*16/9+.10*np.sin(X0*3.2+ff*.11)*(.35+散)+z[:,1]*.13*散+.05*散*np.sin(ff*.25*(1+.3*z[:,2])+z[:,3]*3);X0=X0+.012*z[:,4]*(.15+散*3)
            ix=((X0+1)*.5*w).astype(int);iy=((Y0+1)*.5*h).astype(int);ok=(ix>=0)&(ix<w)&(iy>=0)&(iy<h);亮点=(.35+.65*np.abs(np.sin(ff*.35+z[:,5]*9)))*(1-.35*散);np.add.at(buf,(iy[ok],ix[ok]),亮点[ok]/5)
        k=h/1080;a=cv2.GaussianBlur(buf,(0,0),max(2.0*k,.7))*(k*k)*3.3;c=cv2.GaussianBlur(buf,(0,0),14*k)*(k*k)*18
        return o+(a[...,None]*np.array([1.,.60,.20],np.float32)*1.5+c[...,None]*np.array([1.,.55,.20],np.float32)*.30)*(强 if 强<1 else 1.)
    return dict(O=O,灯=灯,环=((.008,.010,.045),(.013,.014,.060),(.005,.005,.018),1,(.007,.008,.036),.008,1.),眼=眼,看=看,mm=毫米,光圈=5.6,焦=float(np.linalg.norm(A外*R[16]-眼*[1,1,0])),后=dict(曝光=1.3),叠=叠)
