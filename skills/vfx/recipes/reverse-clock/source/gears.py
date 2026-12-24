"""齿轮、指针、钢架。单位米，都是几十上百米的大件。"""
from hero import *
def gear(R,N,th=8.,rim=.80,spokes=6,hub=.20,tooth=None,detail=True,seed=0):
    """轴向 z，齿顶半径 R，齿数 N，厚 th"""
    tooth=tooth or 2.2*R*np.pi/N*.62; Ro=R;Rr=R-tooth; a=[];r=[]; p=2*np.pi/N
    for i in range(N):
        for da,rr in((-.50,Rr),(-.29,Rr),(-.17,Ro),(.17,Ro),(.29,Rr)): a.append((i+da)*p);r.append(rr)
        a.append((i+.395)*p);r.append(Rr)
    a=np.array(a);r=np.array(r);parts=[]
    def ring(ro,ri,z0,z1,ang=a):
        n=len(ang);c,s=np.cos(ang),np.sin(ang);ro=np.broadcast_to(ro,(n,));ri=np.broadcast_to(ri,(n,)); V=np.concatenate([np.c_[ro*c,ro*s,np.full(n,z)] if k==0 else np.c_[ri*c,ri*s,np.full(n,z)] for z in(z0,z1) for k in(0,1)]); T=[]; i=np.arange(n);j=(i+1)%n; q=lambda a,b,c,d:T.extend([np.stack([a,b,c],1),np.stack([a,c,d],1)])
        q(i,j,2*n+j,2*n+i); q(n+i,3*n+i,3*n+j,n+j); q(2*n+i,2*n+j,3*n+j,3*n+i); q(i,n+i,n+j,j); return V,np.concatenate(T)
    ca=np.linspace(0,2*np.pi,max(96,N*2),endpoint=False)
    parts.append(ring(r,rim*Rr,-th/2,th/2)); 
    if detail:
        parts.append(ring(Rr*.965,Rr*.945,-th/2-.05*th,th/2+.05*th,ca)); parts.append(ring(rim*Rr*1.045,rim*Rr,-th/2-.09*th,th/2+.09*th,ca)); parts.append(ring(Rr*(.5+.5*rim)+.012*R,Rr*(.5+.5*rim)-.012*R,-th/2-.03*th,th/2+.03*th,ca))
        nb=N*2 if N<50 else N; rb=Rr*(rim*.30+.70); 
        for i in range(nb): b=(i+.5)*2*np.pi/nb; parts.append(tf(xf((rb*np.cos(b),rb*np.sin(b),-th*.56),(R*.018,R*.018,th*1.12)),cyl(8)))
    H=hub*Rr; parts.append(ring(H,H*.40,-th*.75,th*.75,ca)); parts.append(ring(H*.78,H*.66,-th*.86,th*.86,ca)); parts.append(ring(H*1.35,H*.9,-th*.45,th*.45,ca)); parts.append(tf(xf((0,0,-th*1.6),(H*.8,H*.8,th*3.2)),cyl(24)))
    for i in range(spokes): # 工字梁轮辐，带减重孔的感觉：两条翼缘加腹板和斜撑
        q=rz(2*np.pi*i/spokes); L=rim*Rr-H*1.2; c0=H*1.2+L/2; w0=.115*R; 
        for sg in(1,-1): parts.append(tf(np.c_[q,q@A3(c0,sg*w0*.5,0)],tf(xf(scale=(L*1.04,w0*.22,th*.72)),box())))
        parts.append(tf(np.c_[q,q@A3(c0,0,0)],tf(xf(scale=(L*1.04,w0,th*.20)),box()))); m=max(3,int(L/w0))
        for k in range(m): x=H*1.2+L*(k+.5)/m; an=np.arctan2(w0,L/m)*(1 if k%2 else -1); parts.append(tf(np.c_[q@rz(an),q@A3(x,0,0)],tf(xf(scale=(np.hypot(L/m,w0),w0*.12,th*.55)),box())))
    return merge(parts)
def needle(L=300.,w=7.,h=3.,tail=120.):
    """指针：镂空的长刃。+y 指向针尖，走道面在 z=0；两根边梁夹着一排镂空和横筋，上面有脊，边上有短栏"""
    P=[]; W=lambda y:np.interp(y,[-tail,0,L*.12,L*.80,L*.93,L],[w*1.05,w,w*.95,w*.62,w*.40,.05])
    ys=np.concatenate([np.linspace(-tail,L*.86,90)]); 
    def strip(x0,x1,z0,z1,y): # 沿 y 的变宽梁，x 按半宽比例
        V=[];T=[];n=4
        for yy in y: q=W(yy)/2; V+=[(x0*q,yy,z0),(x1*q,yy,z0),(x1*q,yy,z1),(x0*q,yy,z1)]
        for i in range(len(y)-1):
            for j in range(4): a=i*4+j;b=i*4+(j+1)%4;T+=[(a,b,b+4),(a,b+4,a+4)]
        k=(len(y)-1)*4; T+=[(0,2,1),(0,3,2),(k,k+1,k+2),(k,k+2,k+3)]; return np.array(V),np.array(T)
    yy=np.array([-tail,0,L*.12,L*.80,L*.925]); P+=[strip(-1,-.42,-h*.55,0,yy),strip(.42,1,-h*.55,0,yy),strip(-1.0,-.86,-h*.55,.32,yy),strip(.86,1.0,-h*.55,.32,yy),strip(-.42,.42,-h*.50,-h*.42,yy)]
    for y in np.arange(-tail+3,L*.86,7.5): q=W(y); P.append(tf(xf((0,y,-h*.20),(q*.46,.9,h*.45)),box())); P.append(tf(xf((0,y+3.7,-h*.35),(q*.10,7.,h*.3),rz(.42*(1 if int(y)%2 else -1))),box()))
    tip=np.array([L*.855,L*.93,L]); V=[];T=[]
    for y in tip: q=W(y)/2; V+=[(-q,y,-h*.55*q/(w*.3)),(q,y,-h*.55*q/(w*.3)),(q,y,.0),(0,y,.35*q/(w*.3)),(-q,y,.0)]
    for i in range(2):
        for j in range(5): a=i*5+j;b=i*5+(j+1)%5;T+=[(a,b,b+5),(a,b+5,a+5)]
    T+=[(0,j+1,j) for j in range(1,4)]; P.append((np.array(V,float),np.array(T))); return merge(P)
def girder(L,w=2.,n=None): # 桁架梁，沿 z
    n=n or max(2,int(L/w));P=[];b=w*.10
    for x in(-.5,.5):
        for y in(-.5,.5): P.append(tf(xf((x*w,y*w,L/2),(b,b,L)),box()))
    for k in range(n):
        z=L*(k+.5)/n;d=np.hypot(w,L/n);an=np.arctan2(w,L/n)*(1 if k%2 else -1)
        for s in(-.5,.5): P.append(tf(xf((s*w,0,z),(b*.6,b*.6,d),rx(an)),box())); P.append(tf(xf((0,s*w,z),(b*.6,b*.6,d),ry(an)),box())); P.append(tf(xf((0,s*w,z-L/n/2),(w,b*.6,b*.6)),box())); P.append(tf(xf((s*w,0,z-L/n/2),(b*.6,w,b*.6)),box()))
    return merge(P)
def orient(z,spin=0,hint=(0,0,1.)): # 把轴 z 转到给定方向
    z=norm(z); h=np.array(hint,float); h=np.array([1.,0,0]) if abs(z@h)>.98 else h; x=norm(np.cross(h,z)); return np.stack([x,np.cross(z,x),z],1)@rz(spin)
