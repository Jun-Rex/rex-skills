"""大厅：一口越往上越陡的环形看台井，151,643 个小家伙按排站好。坐标：台心在原点，z 朝上，一格约等于一个小家伙的宽。"""
import numpy as np, re, json, os
import rt, figure as X, stage as 台, acting as 演, timeline as TL
总数=151643; 台半径=8.5; 首排=12.2; 每层排数=8
def 坡(r): return np.tan(np.radians(np.interp(r,[0,20,45,90,150,230],[0,2,17,33,48,60])))
def 排布():
    """每一排的半径、地面高、层号，和看台剖面折线。排数按总人数算够为止"""
    R=[];Z=[];Ly=[];prof=[(台半径,-.55),(台半径+.05,-.62),(首排-.6,-.62),(首排-.5,-.60)];r=首排;z=0.;n=0;k=0;层=0;进=.93
    prof[-1]=(首排-.62,-.62);prof.append((首排-.58,-.02));prof.append((首排-.52,0.))
    while n<总数*1.0008:
        R.append(r);Z.append(z);Ly.append(层);n+=int(2*np.pi*r/间);k+=1;h=坡(r)*进
        if k%每层排数==0: # 一层到头：起一道圆唇矮墙
            w=.95+坡(r)*1.5;prof+=[(r+进*.52,z),(r+进*.60,z+w-.12),(r+进*.64,z+w+.10),(r+进*.74,z+w+.20),(r+进*.88,z+w+.17),(r+进*.95,z+w)];z+=w;r+=进*1.45;层+=1
        else: prof+=[(r+进*.50,z),(r+进*.53,z+h)];z+=h;r+=进
    prof.append((r,z));return np.array(R),np.array(Z),np.array(Ly),np.array(prof)
间=.955
def 高(r): R,Z,_,_=排布();return np.interp(r,R,Z)
def 转面(prof,段=900):
    a=np.linspace(0,2*np.pi,段+1)[:-1];c,s=np.cos(a),np.sin(a);d=np.diff(prof,axis=0);P=[];N=[];T=[];o=0
    for (r0,z0),(r1,z1),(dr,dz) in zip(prof[:-1],prof[1:],d): # 每一段单独给法线，棱角利落
        l=np.hypot(dr,dz);nr,nz=-dz/l,dr/l;P.append(np.concatenate([np.stack([r0*c,r0*s,0*c+z0],1),np.stack([r1*c,r1*s,0*c+z1],1)]));n=np.stack([nr*c,nr*s,0*c+nz],1);N+=[n,n];i=np.arange(段);j=(i+1)%段;T+=[np.stack([i,j,i+段],1)+o,np.stack([j,j+段,i+段],1)+o];o+=2*段
    P=np.concatenate(P);return P,np.concatenate(N),P,np.concatenate(T)
def 圆台(r=台半径,z=.35,段=160):
    """台：一块圆软胶垫子，边是圆的。返回台面和台身两个网格号"""
    pr=[(r+.0,-.62),(r+.02,z-.25)]+[(r-.22+.24*np.cos(t),z-.24+.24*np.sin(t)) for t in np.linspace(0,np.pi/2,8)]+[(r-.8,z)];body=rt.mesh(*转面(np.array(pr)[::-1]*[1,1],段)[:4])
    a=np.linspace(0,2*np.pi,段+1)[:-1];q=r-.8;P=np.concatenate([[[0,0,z]],np.stack([q*np.cos(a),q*np.sin(a),0*a+z],1)]);T=np.stack([np.zeros(段,int),1+np.arange(段),1+(np.arange(段)+1)%段],1);return rt.mesh(P,np.tile([0,0,1.],(段+1,1)),P,T),body
本色=np.array([[.33,.41,.80],[.42,.37,.80],[.54,.45,.80],[.66,.44,.66],[.28,.50,.72],[.25,.33,.70],[.60,.62,.84],[.38,.31,.70]]);色权=np.array([.22,.19,.12,.07,.14,.14,.05,.07])
禁=set('知乎 微信 小米 腾讯 百度 华为 阿里 淘宝 京东 苹果 微博 抖音 诽 互联网 中国 在中国 傻 死 杀 智商 减肥 抑郁症 阿里巴巴 谷歌 特斯拉 支付宝 快手 美团 滴滴 拼多多 网易 搜狐 新浪 腾讯云 优酷 爱奇艺 哔哩 李 梁 明星 批评 儿子 称呼 扪 坦 亲 诚'.split())
def 近处词(): # 近景看得清的字：第一步真实前 3000 名里的中文词，去掉牌子和不合适的
    J=json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'data','probability.json')));t=J['steps'][0]['top'];hi=np.load(f'{台.D}/glyph_map.npy')
    return [(i,w,p) for i,w,p in t if re.fullmatch(r'[\u4e00-\u9fff]{1,4}',w) and w not in 禁 and hi[i]>=0 and w!=TL.主角],t
型名=['火苗','汤圆','蜡烛','灯泡','提灯'];型权=np.array([.36,.17,.16,.17,.14]);型宽=dict(火苗=.47,汤圆=.60,蜡烛=.39,灯泡=.53,提灯=.45,不是=.43)
def 人群(种=11):
    """全场的站位：位置、朝向(朝台心)、体型、大小、本色、字号。返回字典，全是数组"""
    g=np.random.default_rng(种);R,Z,Ly,prof=排布();ps=[];zs=[];th=[];ly=[];row=[]
    for i,(r,z,l) in enumerate(zip(R,Z,Ly)): m=int(2*np.pi*r/间);a=(np.arange(m)+g.uniform(0,1)+g.normal(0,.10,m))*2*np.pi/m;ps.append(r+g.normal(0,.07,m));zs.append(np.full(m,z));th.append(a);ly.append(np.full(m,l));row.append(np.full(m,i))
    r=np.concatenate(ps)[:总数];z=np.concatenate(zs)[:总数];a=np.concatenate(th)[:总数];n=len(r);assert n==总数,n
    t=g.choice(5,n,p=型权);s=np.clip(g.normal(.88,.095,n),.68,1.16)*np.array([1,.84,.97,.92,.98])[t];c=本色[g.choice(8,n,p=色权/色权.sum())];c=np.clip(c*g.normal(1,.09,(n,1))+g.normal(0,.03,(n,3)),.05,.86)
    x,y=r*np.cos(a),r*np.sin(a);yaw=np.arctan2(-x,y)+g.normal(0,.33,n);ids=g.permutation(总数)
    return dict(x=x,y=y,z=z,r=r,角=a,层=np.concatenate(ly)[:总数],排=np.concatenate(row)[:总数],型=t,大小=s,色=c,朝向=yaw,字=ids,剖面=prof,呼=g.random(n))
def 换字(C,行,词号):
    """把某些行的字换成指定编号，用交换，保证 151,643 个候选一个不多一个不少"""
    pos=np.empty(总数,int);pos[C['字']]=np.arange(总数)
    for i,w in zip(行,词号): j=pos[w];a=C['字'][i];C['字'][i],C['字'][j]=w,a;pos[w],pos[a]=i,j
def 推开(x,y,rad,轮=40,强=.5,锚=.06):
    """近处的互相推开一点，挤但不穿"""
    x,y=x.copy(),y.copy();x0,y0=x.copy(),y.copy()
    for _ in range(轮):
        dx=x[:,None]-x;dy=y[:,None]-y;d=np.sqrt(dx*dx+dy*dy)+np.eye(len(x))*9+1e-6;o=np.clip(rad[:,None]+rad-d,0,None);x+=(o*dx/d).sum(1)*强*.5+(x0-x)*锚;y+=(o*dy/d).sum(1)*强*.5+(y0-y)*锚
    return x,y
def 姿库(型,res,每型,种,权=None):
    """烘一批固定姿势给中景远景用。返回 (网格号[每型], 表情字典列表)"""
    g=np.random.default_rng(种);pr=rt.proto(*X.造型(型,res));p=X.空姿(每型);E=[]
    for i in range(每型):
        q,e=演.动作(演.抽(权 or 演.想被选,g),g);E.append(e)
        for k,v in q.items(): p[i,X.K[k]]=v
    m=rt.skins_new(pr,每型);rt.skins(m,X.骨阵(p,型),2);return m+np.arange(每型),E
