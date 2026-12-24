"""小家伙：用平滑相融的距离场捏出整块软胶身体，再挂上骨头摆姿势。
休止姿态：脚底 z=0，正面朝 -y，身高约 1.35。造型全在 造型() 的参数里，换角色设计只改它。"""
import numpy as np
from skimage import measure
骨=['根','腰','头','左肩','左肘','右肩','右肘','左腿','右腿','顶']; NB=len(骨)
默认造型=dict(宽=.50,厚=.45,高=1.22,底=.10,头比=.90,腰比=1.04,臂根=(.40,-.02,.66),臂长=.34,臂粗=.085,手粗=.105,臂垂=38.,腿距=.19,腿粗=.135,脚长=.20,融=.09,芽=None)
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def cap(P,a,b,ra,rb):
    a,b=np.array(a),np.array(b);pa=P-a;ba=b-a;h=np.clip((pa@ba)/(ba@ba),0,1);return np.linalg.norm(pa-h[...,None]*ba,axis=-1)-(ra+(rb-ra)*h),h
def ell(P,c,r): q=(P-np.array(c))/np.array(r);k0=np.linalg.norm(q,axis=-1);k1=np.linalg.norm(q/np.array(r),axis=-1);return k0*(k0-1)/np.maximum(k1,1e-6)
def 关节(d):
    x,y,z=d['臂根'];a=np.radians(d['臂垂']);u=np.array([np.sin(a),-.12,-np.cos(a)]);u/=np.linalg.norm(u);L=d['臂长'];S=np.array([x,y,z]);return S,S+u*L*.5,S+u*L,np.array([d['腿距'],-.0,.20])
def 场(P,d):
    """返回距离、部件号（0 身体 1 四肢）"""
    z0,h=d['底'],d['高'];c=z0+h/2;t=np.clip((P[...,2]-z0)/h,0,1);k=d['腰比']*(1-t)+d['头比']*t
    Q=P.copy();Q[...,0]/=k;Q[...,1]/=k;b=ell(Q,(0,0,c),(d['宽'],d['厚'],h/2))*.92
    S,E,H,Lg=关节(d);D=b.copy();part=np.zeros(b.shape,np.uint8);lim=np.full(b.shape,9.)
    for s in(-1,1):
        m=np.array([s,1,1]);a1,_=cap(P,S*m,E*m,d['臂粗']*1.05,d['臂粗']);a2,_=cap(P,E*m,H*m,d['臂粗'],d['手粗']);a=smin(a1,a2,.03);D=smin(D,a,d['融']);lim=np.minimum(lim,a)
        f=ell(P,(s*d['腿距'],-.05,d['腿粗']*.72),(d['腿粗'],d['脚长'],d['腿粗']*.72));l,_=cap(P,(s*d['腿距'],0,.12),(s*d['腿距'],0,.30),d['腿粗']*.8,d['腿粗']*.8);f=smin(f,l,.05);D=smin(D,f,d['融']*.7);lim=np.minimum(lim,f)
    if d['芽']: q,_=cap(P,(0,0,z0+h-.03),(0,.02,z0+h+d['芽'][0]),d['芽'][1]*.6,d['芽'][1]);D=smin(D,q,.08)
    part[(lim<b-.02)&(b>-.02)]=1;return D,part
def 造型(res=.03,**kw):
    """返回 P,N,R,T,部件,权重。res 越小越细：主角 .012，近景 .022，中景 .045，远景 .08"""
    d={**默认造型,**kw};g=[np.arange(-1.0,1.0+res,res),np.arange(-.75,.75+res,res),np.arange(-.12,d['底']+d['高']+.35+res,res)]
    X=np.stack(np.meshgrid(*g,indexing='ij'),-1);D,_=场(X.reshape(-1,3),d);D=D.reshape(X.shape[:3]);V,T,_,_=measure.marching_cubes(D,0,spacing=(res,)*3);V+=[g[0][0],g[1][0],g[2][0]]
    e=min(res*.5,.008);
    for _ in range(2): # 贴回等值面，去掉网格棱
        G=np.stack([场(V+e*np.eye(3)[i],d)[0]-场(V-e*np.eye(3)[i],d)[0] for i in range(3)],1)/(2*e);l=np.linalg.norm(G,axis=1,keepdims=True)+1e-9;V=V-G/l**2*场(V,d)[0][:,None]
    N=G/l;a=V[T];fn=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);flip=(fn*N[T].mean(1)).sum(1).mean()<0;T=T[:,::-1] if flip else T
    pv=场(V,d)[1];part=(pv[T].sum(1)>=2).astype(np.uint8);return V,N,V.copy(),T.astype(np.int32),part,权重(V,d),d
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def 权重(V,d):
    W=np.zeros((len(V),NB));S,E,H,Lg=关节(d);z=(V[:,2]-d['底'])/d['高'];w1=ss(.08,.50,z);w2=ss(.42,.86,z);W[:,0]=1-w1;W[:,1]=w1*(1-w2);W[:,2]=w1*w2
    for i,s in((3,-1),(5,1)):
        m=np.array([s,1,1]);A,B,C=S*m,E*m,H*m;ax=(C-A)/np.linalg.norm(C-A);t=(V-A)@ax/np.linalg.norm(C-A);dist=np.linalg.norm(V-A-np.outer(np.clip((V-A)@ax,0,None),ax),axis=1)
        side=V[:,0]*s>0;arm=ss(-.10,.38,t)*ss(d['手粗']*2.3,d['手粗']*1.35,dist)*side;fo=ss(.38,.72,t);W*=(1-arm)[:,None];W[:,i]+=arm*(1-fo);W[:,i+1]+=arm*fo
    for i,s in((7,-1),(8,1)): leg=ss(.30,.12,V[:,2])*ss(-.02,.10,V[:,0]*s);W*=(1-leg)[:,None];W[:,i]+=leg
    if d['芽']: q=ss(d['底']+d['高']-.03,d['底']+d['高']+.06,V[:,2]);W*=(1-q)[:,None];W[:,9]+=q
    return W/W.sum(1,keepdims=True)
姿=['x','y','z','朝向','仰','歪','大小','压扁','前倾','侧弯','扭','点头','歪头','转头','左抬','左前','左弯','右抬','右前','右弯','左腿','右腿','左提','右提','芽弯','芽侧']; K={k:i for i,k in enumerate(姿)}
def 空姿(n): a=np.zeros((n,len(姿)));a[:,K['大小']]=1;a[:,K['压扁']]=1;return a
def _R(ax,a):
    c,s=np.cos(a),np.sin(a);M=np.zeros((len(a),4,4));M[:,3,3]=1;i=[(1,2),(2,0),(0,1)][ax];M[:,ax,ax]=1;M[:,i[0],i[0]]=c;M[:,i[1],i[1]]=c;M[:,i[0],i[1]]=-s;M[:,i[1],i[0]]=s;return M
def _T(v,n): M=np.tile(np.eye(4),(n,1,1));M[:,:3,3]=v;return M
def 骨阵(p,d=None,world=True):
    """p: n×姿势 → n×骨×12。角度全用弧度。
    抬: 手臂往外上举（0 垂着，2.6 举过头）；前: 手臂往身前摆；弯: 小臂往里弯；提: 抬脚高度；压扁: 竖向比例，体积守恒。"""
    d={**默认造型,**(d or {})};n=len(p);g=lambda k:p[:,K[k]];S,E,H,Lg=关节(d);mul=np.matmul
    sz=g('压扁');sx=1/np.sqrt(np.maximum(sz,.05));Sc=np.zeros((n,4,4));Sc[:,0,0]=sx;Sc[:,1,1]=sx;Sc[:,2,2]=sz;Sc[:,3,3]=1
    if world: s=g('大小');Sc[:,:3]*=s[:,None,None];root=mul(mul(_T(p[:,:3],n),_R(2,g('朝向'))),mul(mul(_R(0,g('仰')),_R(1,g('歪'))),Sc))
    else: root=Sc
    def piv(c,M): return mul(mul(_T(np.array(c),n),M),_T(-np.array(c),n))
    zw=d['底']+d['高']*.22;zc=d['底']+d['高']*.50
    waist=mul(root,piv((0,0,zw),mul(mul(_R(0,g('前倾')*.5),_R(1,g('侧弯')*.5)),_R(2,g('扭')*.5))))
    head=mul(waist,piv((0,0,zc),mul(mul(_R(0,g('前倾')*.5+g('点头')),_R(1,g('侧弯')*.5+g('歪头'))),_R(2,g('扭')*.5+g('转头')))))
    B=np.zeros((n,NB,4,4));B[:,0]=root;B[:,1]=waist;B[:,2]=head
    for j,s,A in((3,-1,'左'),(5,1,'右')):
        m=np.array([s,1,1]);sh=mul(waist,piv(S*m,mul(_R(0,-g(A+'前')),_R(1,-s*g(A+'抬')))));B[:,j]=sh;ax=(H-S)*m;B[:,j+1]=mul(sh,piv(E*m,mul(_R(0,-g(A+'弯')*.55),_R(1,-s*g(A+'弯')*.75))))
    for j,s,A in((7,-1,'左'),(8,1,'右')): B[:,j]=mul(root,mul(_T(np.stack([0*g(A+'提'),0*g(A+'提'),g(A+'提')],1),n),piv((s*d['腿距'],0,.24),_R(0,g(A+'腿')))))
    B[:,9]=mul(head,piv((0,0,d['底']+d['高']-.02),mul(_R(0,g('芽弯')),_R(1,g('芽侧')))));return B[:,:,:3,:].reshape(n,NB,12)
