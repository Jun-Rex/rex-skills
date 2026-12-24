# 每一帧的全部输入：机位、咖啡网格、杯子、屏幕、计算流。同一帧号永远出同一张。
import numpy as np, json, os, sys, functools
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter
D=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[D,D+'/liquid',D+'/renderer']
from timing import *; import flow as 流
房=库+'/房间'; 网=库+'/网'; 临=工+'/临'
主=np.array([.013,-.150,.772]); 远=np.array([.018,-.13,.795])
def 极(az,el,d,c=主): a,e=np.radians(az),np.radians(el); return c+d*np.array([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)])
def 环(k):
    """循环机位，k 为循环段帧号（可为小数）。远处起步，绕过主角水珠近身穿过去，再退回来"""
    f=2*np.pi*k/108; w=(1-np.cos(f))/2; d=.36+.175*np.cos(f); p=极(7.6-31*np.sin(f),-20.5+5*np.sin(f),d,远*(1-w)+主*w); t=远*(1-w)+(主+[.012,.0,.007])*w
    return np.r_[p,t,45.,4.2+4.8*w,np.linalg.norm(p-主)-.004]
dv=lambda f,k:(f(k+.01)-f(k-.01))/.02
def 样条(K,V,v0,v1): return CubicSpline(K,np.array(V),bc_type=((1,v0),(1,v1)))
a0=np.r_[.46,-1.06,.86,.03,-.03,.865,39,5.6,1.12]
_翻=样条([3,42],[a0,环(0)],a0*0,dv(环,0))
def 翻(k): return a0+(_翻(k)-a0 if k>3 else 0)
b1=极(-24,-15,.27); b2=np.array([.62,-1.62,1.12]); b3=np.array([.10,-1.86,1.02])
_满=样条([0,34,84,104,138],[环(0),np.r_[b1,主+[.0,.03,.03],42,8,.27],np.r_[b2,-.05,.10,1.06,20,6,1.45],np.r_[b3,-.02,.10,1.10,20,6,1.55],环(0)],dv(环,0),dv(环,0))
def 滑(x): x=np.clip(x,0,1); return x*x*x*(x*(6*x-15)+10)
近=np.r_[.10,-.99,.235,-.025,-.22,.262,20.,6.3,.74]; 末=np.r_[.12,-1.30,.36,-.015,-.10,.442,18.5,6.3,1.06]   # 贴着地看它砸，再退开露出屏幕
def 落(k):
    s=滑((k-1.5)/12); p=滑((k-16)/44); c=环(min(k,8)*.55)*(1-s)+(近*(1-p)+末*p)*s; c[:3]+=np.array([-.04,.07,-.02])*滑((k-14)/90)*1.0
    if k>=13.5: a=.006*np.exp(-(k-13.5)/3.2); c[:3]+=a*np.array([np.sin(k*2.9),0,np.cos(k*3.7)]); c[3:6]+=a*np.array([np.sin(k*2.9+.6),0,np.cos(k*3.7+.5)])
    return c
机位={'碰倒':翻,'循环':环,'铺满':lambda k:_满(k),'落地':落}
def 杯网():
    fn=临+'/杯'
    if not os.path.exists(fn+'_f.npy'):
        os.makedirs(临,exist_ok=True); H=.046; pr=[(.0006,-H),(.015,-H),(.034,-H),(.0385,-H+.0015),(.04,-H+.005)]+[(.04,z) for z in np.linspace(-H+.012,H-.003,14)]+[(.0396,H-.0008),(.038,H),(.0364,H-.0008)]+[(.036,z) for z in np.linspace(H-.003,-H+.008,14)]+[(.034,-H+.0048),(.030,-H+.004),(.018,-H+.004),(.008,-H+.004),(.0006,-H+.004)]
        pr=np.array(pr); n=128; th=np.linspace(0,2*np.pi,n,endpoint=False); V=np.stack([pr[:,0][:,None]*np.cos(th),pr[:,0][:,None]*np.sin(th),np.repeat(pr[:,1][:,None],n,1)],-1).reshape(-1,3); m=len(pr); F=[]
        for i in range(m-1):
            for j in range(n): a,b,c,d=i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j; F+=[(a,b,c),(a,c,d)]
        u=np.linspace(-.5*np.pi-.12,.5*np.pi+.12,40); C=np.stack([.0385+.026*np.cos(u),0*u,.028*np.sin(u)],1); T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); N=np.cross(T,[0,1.,0]); v=np.linspace(0,2*np.pi,24,endpoint=False); HV=(C[:,None]+N[:,None]*(.0036*np.cos(v))[None,:,None]+np.array([0,1.,0])*(.0058*np.sin(v))[None,:,None]).reshape(-1,3); o=len(V)
        for i in range(39):
            for j in range(24): a,b,c,d=o+i*24+j,o+i*24+(j+1)%24,o+(i+1)*24+(j+1)%24,o+(i+1)*24+j; F+=[(a,c,b),(a,d,c)]
        V=np.r_[V,HV]; F=np.array(F,np.int32); 
        q=V[F]; nn=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
        np.save(fn+'_v.npy',V.astype('f4')); np.save(fn+'_f.tmp.npy',F); os.replace(fn+'_f.tmp.npy',fn+'_f.npy')
    return fn
def 杯姿(t):
    from motion import cup
    c,up,bk,_=cup(t); R=np.stack([np.array([1.,0,0]),bk,up],1); return [float(x) for r in range(3) for x in (*R[r],c[r])]
def 屏(n,新=9):
    """屏幕贴图：n 个词元已经写出来；新 = 最近一个词元出现后过了几帧（刚出来更亮）"""
    新=min(新,4); fn=f'{临}/屏{n:02d}_{新}.npy'
    if os.path.exists(fn): return fn
    from PIL import Image,ImageDraw,ImageFont
    os.makedirs(临,exist_ok=True); W,H=1200,680; 中=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',72,index=2); 小=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',40,index=2); 码=ImageFont.truetype('/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf',78)
    y,x=np.mgrid[0:H,0:W]; g=(.72+.5*np.exp(-(((x-W*.42)/700)**2+((y-H*.45)/420)**2)))[...,None]; im=g*np.array([.0105,.0145,.028]); 色={'注':(.45,.95,.62),'词':(1.,.55,.22),'数':(.45,.80,1.),'白':(.92,.96,1.)}
    def 写(s,xy,f,c,k=1.):
        m=Image.new('L',(W,H)); ImageDraw.Draw(m).text(xy,s,font=f,fill=255); a=np.asarray(m,np.float32)[...,None]/255; im[:]=im*(1-a)+a*np.array(c)*k; return f.getlength(s)
    写(设['屏幕上的问题'],(56,48),小,(.55,.66,.85),.62); im[118:121,56:W-56]=np.array([.10,.15,.25])
    X,Y=56,176
    for i in range(n):
        s=词元[i]; 换=s.endswith('\n'); s=s.rstrip('\n'); c=色['注'] if 行列[i][0]==0 and 答[0][0].startswith('#') else 色['词'] if s.strip() in('from','import','print') else 色['数'] if s.strip() and s.strip()[0].isdigit() or s=='.' else 色['白']; f=中 if any(ord(q)>127 for q in s) else 码; k=1.0+(1.6*[1,.75,.45,.2,0][新] if i==n-1 else 0); X+=写(s,(X,Y+(0 if f is 码 else 0)),f,c,k)
        if 换: X=56; Y+=150
    im[Y+12:Y+98,int(X)+8:int(X)+30]=np.array([.92,.96,1.])
    o=np.ones((H,W,4),np.float16); o[...,:3]=im; np.save(fn+'.tmp.npy',o); os.replace(fn+'.tmp.npy',fn); return fn
def 帧(段名,k,输出,宽=1920,采样=None,**kw):
    os.makedirs(临,exist_ok=True); g=机位[段名]; c0,c=g(k-.25),g(k+.25); m=g(k)
    cam=lambda c:{'位置':list(map(float,c[:3])),'看向':list(map(float,c[3:6])),'焦距':float(c[6]),'光圈':float(c[7]),'对焦距离':float(c[8])}
    t=咖啡时刻(段名,k); T=流时刻(段名,k); n=0;新=9
    if 段名=='铺满': n=sum(f<=k for f in 蹦字帧); 新=k-蹦字帧[n-1] if n else 9
    if 段名=='落地': n=len(词元)
    j={'输出':输出,'宽':宽,'高':宽*9//16,'帧号':k,'种子':{'碰倒':1,'循环':2,'铺满':3,'落地':4}[段名],'快门':.5/FPS,'字形':库+'/字形.npy','相机':cam(c0),'相机末':cam(c),'屏幕':{'贴图':屏(n,新),'强度':9}}
    t=round(t,3) if 段名=='落地' else t
    if t==0 : o=网+'/翻023'
    elif t<0: o=f'{网}/翻{k:03d}'
    else: o=f'{网}/落{round(round(t,3)*1000):04d}'
    j['咖啡']={'顶点':o+'_v.npy','面':o+'_f.npy'}
    动=t!=0 and not (段名=='落地' and k>40)
    if 动: 
        if 段名=='落地' and k<10:   # 时间刚恢复，速度按时间快慢折算
            q=np.load(o+'_u.npy'); r=(咖啡时刻(段名,k+.5)-咖啡时刻(段名,k-.5))*FPS; fn=f'{临}/速{k:03d}.npy'; np.save(fn,(q*r).astype('f4')); j['咖啡']['速度']=fn
        else: j['咖啡']['速度']=o+'_u.npy'
    b=杯网(); j['动态物体']=[{'顶点':b+'_v.npy','面':b+'_f.npy','材质':'瓷','变换':杯姿(t-(.25/FPS if t<0 else 0)),'变换末':杯姿(t+(.25/FPS if t<0 else 0))}]
    if T>0:
        global _流
        try: _流
        except NameError: _流=流.流()
        G,L=_流.出(T,m[:3]); f=f'{临}/{段名}{k:03d}'
        if len(G): np.save(f+'_字.npy',G); j['发光字']=f+'_字.npy'
        if len(L): np.save(f+'_线.npy',L); j['发光线']=f+'_线.npy'
        j['铺开']=流.铺开(T)
    j['灯']={'地面光':float(滑((k-3)/11)*1.5) if 段名=='落地' else 0.,'背光':float(滑((k-3)/11)*(1-.90*滑((k-19)/27))) if 段名=='落地' else 0.}
    j['采样']=采样 or {'基础':16,'最多':32,'阈值':.03,'深度':5,'截断':.03,'反光':1}; j.update(kw); return j
