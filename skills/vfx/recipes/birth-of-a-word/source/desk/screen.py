"""屏幕里的画面：自己设计的输入框。返回线性光的浮点图（可以大于 1，后期会溢光）。
问(t, …) 是打字那一段，答(…) 是回答那一段。词一块一块落下来：敲键时光标后面鼓起一颗小胶囊，按空格，胶囊变成一个词。"""
import numpy as np, cv2, os, sys
from PIL import Image, ImageDraw, ImageFont
W,H=2880,1640
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))));import timeline as TL
字体=os.environ['BW_HOME']+'/fonts/ChironGoRoundTC700.ttf'
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def 弹(x,k=9.,w=17.): return 0. if x<=0 else 1-np.exp(-k*x)*np.cos(w*x)     # 从 0 弹到 1，过冲一点
_c={}
def _圆角(x0,y0,x1,y1,r):
    """圆角矩形的有符号距离（像素）"""
    k=('r',x0,y0,x1,y1,r)
    if k not in _c: yy,xx=np.mgrid[0:H,0:W].astype(np.float32);qx=np.abs(xx-(x0+x1)/2)-(x1-x0)/2+r;qy=np.abs(yy-(y0+y1)/2)-(y1-y0)/2+r;_c[k]=np.hypot(np.maximum(qx,0),np.maximum(qy,0))+np.minimum(np.maximum(qx,qy),0)-r
    return _c[k]
def _宽(f,c,px): return f.getlength(c)-(px*.36 if c=='。' else px*.10 if c=='？' else 0)   # 这套字体的句号居中，挪到左下角才是大陆写法
def 字块(s,px):
    """一段字的遮罩和宽度，四边留白 px*.5"""
    k=(s,px)
    if k not in _c:
        f=ImageFont.truetype(字体,px);m=px//2;w=int(sum(_宽(f,c,px) for c in s));im=Image.new('L',(w+2*m,px*2),0);d=ImageDraw.Draw(im);x=m
        for c in s: d.text((x-(px*.20 if c=='。' else px*.06 if c=='？' else 0),px*(1.27 if c=='。' else 1.)),c,fill=255,font=f,anchor='lm');x+=_宽(f,c,px)
        _c[k]=(np.asarray(im,np.float32)/255,w)
    return _c[k]
def 贴(C,m,cx,cy,sc,col,a=1.):
    """把遮罩 m 以中心 (cx,cy)、缩放 sc 叠上去"""
    if a<=0 or sc<=0: return
    h,w=m.shape;x0,y0=int(cx-w*sc/2)-2,int(cy-h*sc/2)-2;x1,y1=int(cx+w*sc/2)+3,int(cy+h*sc/2)+3;X0,Y0,X1,Y1=max(x0,0),max(y0,0),min(x1,W),min(y1,H)
    if X1<=X0 or Y1<=Y0: return
    M=np.float32([[sc,0,cx-w*sc/2-X0],[0,sc,cy-h*sc/2-Y0]]);q=cv2.warpAffine(m,M,(X1-X0,Y1-Y0),flags=cv2.INTER_AREA if sc<.7 else cv2.INTER_LINEAR)[...,None]*a;C[Y0:Y1,X0:X1]=C[Y0:Y1,X0:X1]*(1-q)+np.asarray(col,np.float32)*q
def 胶囊(C,x0,y0,x1,y1,col,a=1.):
    if a<=0 or x1-x0<2: return
    r=(y1-y0)/2;X0,Y0,X1,Y1=[int(v) for v in(max(x0-4,0),max(y0-4,0),min(x1+5,W),min(y1+5,H))];yy,xx=np.mgrid[Y0:Y1,X0:X1].astype(np.float32);r=min(r,(x1-x0)/2);qx=np.abs(xx-(x0+x1)/2)-(x1-x0)/2+r;qy=np.abs(yy-(y0+y1)/2)-(y1-y0)/2+r
    d=np.hypot(np.maximum(qx,0),np.maximum(qy,0))+np.minimum(np.maximum(qx,qy),0)-r;q=np.clip(.5-d,0,1)[...,None]*a;C[Y0:Y1,X0:X1]=C[Y0:Y1,X0:X1]*(1-q)+np.asarray(col,np.float32)*q
def 箭头(px):
    k=('a',px)
    if k not in _c:
        s=4;n=px*s;im=Image.new('L',(n,n),0);d=ImageDraw.Draw(im);w=int(n*.125);p=lambda x,y:(x*n,y*n)
        for a,b in((p(.5,.80),p(.5,.24)),(p(.5,.22),p(.26,.46)),(p(.5,.22),p(.74,.46))):
            d.line([a,b],fill=255,width=w)
            for q in(a,b): d.ellipse([q[0]-w/2,q[1]-w/2,q[0]+w/2,q[1]+w/2],fill=255)
        _c[k]=np.asarray(im.resize((px,px),Image.LANCZOS),np.float32)/255
    return _c[k]
def 底(暖=0.):
    """空屏：中间发亮、四周沉下去的一片光。暖 0 冷白，1 暖一点"""
    if '底' not in _c:
        yy,xx=np.mgrid[0:H:8,0:W:8].astype(np.float32);u,v=xx/W-.5,yy/H-.5
        g=np.exp(-((u*1.55)**2+((v-.16)*1.75)**2)*2.6);g2=np.exp(-(((u+.30)*2.6)**2+((v+.42)*2.2)**2));g3=np.exp(-(((u-.36)*2.4)**2+((v+.30)*2.4)**2));_c['底']=[cv2.resize(a,(W,H),interpolation=cv2.INTER_CUBIC)[...,None] for a in(g,g2,g3)]
    g,g2,g3=_c['底'];mix=lambda a,b:np.array(a,np.float32)*(1-暖)+np.array(b,np.float32)*暖
    return mix((.010,.018,.048),(.017,.017,.030))+mix((.070,.150,.300),(.330,.175,.070))*g+mix((.010,.050,.095),(.030,.040,.055))*g2+mix((.004,.030,.090),(.040,.028,.050))*g3
框=(330,900,2550,1330);字号_=206;字左=框[0]+150;字中=(框[1]+框[3])/2;钮=(框[2]-212,字中,128)
白=np.array([2.05,2.30,2.75],np.float32);琥珀=np.array([2.3,.86,.17],np.float32)
def 问(t,事件,送=None,亮=1.):
    """事件: [(词,[每一下敲键的时刻…],落字时刻)]；送: 按下发送的时刻"""
    C=None if '框' in _c else 底(0.);ds=0. if 送 is None else max(0.,t-送);on=送 is not None and t>=送
    脉=np.exp(-ds/.22)*ss(0,.03,ds) if on else 0.
    # 输入框：一块暗玻璃，边是亮的
    if '框' not in _c: # 静的部分只算一次
        d=_圆角(*框,215);内=np.clip(.5-d,0,1)[...,None];边=np.exp(-(d/4.5)**2)[...,None]+(.16*np.exp(-np.abs(d)/44.))[...,None]
        _c['框']=(C*(1-.85*内)+np.array([.007,.014,.036],np.float32)*内,(边*np.array([.30,.55,1.0],np.float32)+内*np.array([.02,.05,.12],np.float32)).astype(np.float32))
    C=_c['框'][0]+_c['框'][1]*np.float32(.80+1.8*脉)
    x=float(字左);落了=False;cur=x
    for 词,键,落 in 事件:
        m,w=字块(词,字号_);sc_=0.
        if 落 is not None and t>=落: # 已经落下的词
            落了=True;a=t-落;sc=.72+.28*弹(a,11,20);fl=np.exp(-a/.16);胶囊(C,x-26,字中-150,x+w+26,字中+150,np.array([.22,.46,1.05])*.9,.60*np.exp(-a/.17));贴(C,m,x+w/2,字中-抬(on,ds),sc,白*(1+1.1*fl+1.0*脉),ss(0,.04,a));x+=w;cur=x
        elif 键 and t>=键[0]: # 正在敲：胶囊一下一下鼓起来
            n=len(键);k=sum(弹(t-q,16,22) for q in 键 if t>=q)/n;ww=max(46.,w*k*.92);胶囊(C,x+8,字中-62,x+8+ww,字中+62,np.array([.30,.62,1.35])*.95,.9);cur=x+ww+18;break
        else: break
    # 光标：打字时常亮，停下来才闪
    近=[q for _,ks,l in 事件 for q in list(ks)+([l] if l else []) if q<=t];上=max(近) if 近 else -1.;ph=(t-上);闪=1. if ph<.42 else ss(-.25,.25,np.cos((ph-.42)*2*np.pi/.92));闪*=1-ss(0,.10,ds)*(1 if on else 0)
    胶囊(C,cur+20,字中-112,cur+34,字中+112,白*1.15,闪)
    # 发送键：没字时灰着，有字就亮
    bx,by,br=钮;act=ss(0,.25,t-next((l for _,_,l in 事件 if l),1e9));呼=.5+.5*np.sin(t*2*np.pi/1.5);s=1-.10*np.exp(-((ds-.04)/.05)**2)*(1 if on else 0)+.10*(np.exp(-ds/.25)*ss(.06,.14,ds) if on else 0)
    块区=(slice(int(max(by-br*5.6,0)),int(min(by+br*5.6,H))),slice(int(max(bx-br*5.6,0)),int(min(bx+br*5.6,W))));yy,xx=np.mgrid[块区].astype(np.float32);dd=np.hypot(xx-bx,yy-by);S=C[块区]
    col=np.array([.10,.15,.28])*(1-act)+琥珀*.55*act*(1+1.6*脉);q=np.clip(br*s-dd+.5,0,1)[...,None];S[:]=S*(1-q)+np.asarray(col,np.float32)*(1-.18*np.clip((yy-by)/br,-1,1))[...,None]*q
    S+=np.exp(-np.maximum(dd-br*s,0)/46.)[...,None]*(1-q)*琥珀*(.10+.05*呼+.6*脉)*act
    if on: rr=br*(1+4.2*(1-np.exp(-ds/.30)));e=np.exp(-((dd-rr)/9.)**2)*np.exp(-ds/.22);S+=e[...,None]*琥珀*.9
    贴(C,箭头(int(br*1.42)),bx,by,s,np.array([2.6,2.5,2.4])*(.35+.65*act)*(1+脉),.95)
    return np.maximum(C*亮,0).astype(np.float32)
def 抬(on,ds): return 26*ss(0,.35,ds) if on else 0.
def 答(词表=TL.回答块,几个=99.,暖=0.,亮=1.,问话=TL.问话):
    """回答落在屏幕中间。几个：已经落下几个词（可带小数，小数部分是正在落的那个的进度）"""
    C=底(暖).copy();m,w=字块(问话,112);x1=W-230;y=640;胶囊(C,x1-w-150,y-112,x1,y+112,np.array([.075,.13,.28])*(1-暖)+np.array([.20,.12,.085])*暖,.80);贴(C,m,x1-75-w/2,y,1.,(np.array([.80,.95,1.2])*(1-暖)+np.array([1.1,.92,.72])*暖),.9)
    f=262;tot=sum(字块(s,f)[1] for s in 词表);x=(W-tot)/2;cy=1090;col=白*(1-暖)+np.array([2.75,2.15,1.45])*暖
    for k,s in enumerate(词表):
        p=np.clip(几个-k,0,1);m,w=字块(s,f)
        if p>0: 贴(C,m,x+w/2,cy,.55+.45*弹(p*.6,11,18),col*(1+1.2*np.exp(-p*6)),ss(0,.12,p))
        x+=w
    return np.maximum(C*亮,0).astype(np.float32)
