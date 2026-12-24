"""微缩世界零件：批量网格、弯腰变形、老居民楼、塔吊、树、健身器材、自行车、路灯、晾衣服。全部 numpy 顶点，弯腰=对顶点做弧线变形。"""
import numpy as np, math
from bk import bpy, lin
class MB:
    def __init__(s,mats): s.mats=mats; s.ix={k:i for i,k in enumerate(mats)}; s.V=[];s.L=[];s.C=[];s.M=[];s.S=[];s.n=0
    def add(s,V,F,m,smooth=False):
        F=np.asarray(F); s.V.append(np.asarray(V,np.float32)); s.L.append((F+s.n).ravel().astype(np.int32)); s.C.append(np.full(len(F),F.shape[1],np.int32))
        s.M.append(np.full(len(F),s.ix[m],np.int32) if isinstance(m,str) else np.asarray(m,np.int32)); s.S.append(np.full(len(F),smooth)); s.n+=len(V)
    _c=None
    def boxes(s,c,sz,m,ch=.02,R=None):
        """倒角方块，一次一批。c,sz: Nx3"""
        c=np.atleast_2d(np.asarray(c,np.float32)); sz=np.broadcast_to(np.atleast_2d(np.asarray(sz,np.float32)),c.shape)
        if MB._c is None:
            V=[];ix={}
            for a in (-1,1):
                for b in (-1,1):
                    for d in (-1,1):
                        for ax in range(3): ix[(a,b,d,ax)]=len(V); V.append((a,b,d,ax))
            Q=[];T=[]
            for ax in range(3):
                o=[i for i in range(3) if i!=ax]
                for sg in (-1,1):
                    q=[]
                    for u,v in ((-1,-1),(1,-1),(1,1),(-1,1)):
                        t=[0,0,0]; t[ax]=sg; t[o[0]]=u; t[o[1]]=v; q.append(ix[(*t,ax)])
                    Q.append(q if (sg>0)==(ax!=1) else q[::-1])
            for ax in range(3):      # 边
                o=[i for i in range(3) if i!=ax]
                for u in (-1,1):
                    for v in (-1,1):
                        q=[]
                        for w,f in ((-1,0),(1,0),(1,1),(-1,1)):
                            t=[0,0,0]; t[ax]=w; t[o[0]]=u; t[o[1]]=v; q.append(ix[(*t,o[f])])
                        Q.append(q if (u*v>0)==(ax!=1) else q[::-1])
            for a in (-1,1):
                for b in (-1,1):
                    for d in (-1,1): t=[ix[(a,b,d,k)] for k in range(3)]; T.append(t if a*b*d>0 else t[::-1])
            MB._c=(np.array(V,np.float32),np.array(Q),np.array(T))
        U,Q,T=MB._c; N=len(c); h=sz/2; chn=np.minimum(ch,h.min(1)*.45)[:,None,None]
        full=np.zeros((24,3),np.float32); full[np.arange(24),U[:,3].astype(int)]=1
        P=U[None,:,:3]*(h[:,None,:]-chn*(1-full[None]))
        if R is not None: P=np.einsum('nij,nkj->nki',np.broadcast_to(R,(N,3,3)),P)
        P=P+c[:,None,:]; off=(np.arange(N)*24)[:,None,None]
        n0=s.n; mi=m if isinstance(m,str) else None
        s.V.append(P.reshape(-1,3).astype(np.float32))
        for F in (Q,T):
            f=(F[None]+off).reshape(-1,F.shape[1]); s.L.append((f+n0).ravel().astype(np.int32)); s.C.append(np.full(len(f),F.shape[1],np.int32))
            s.M.append(np.full(len(f),s.ix[m],np.int32) if mi else np.repeat(np.array([s.ix[k] for k in m]),len(F)).astype(np.int32)); s.S.append(np.zeros(len(f),bool))
        s.n+=N*24
    def beam(s,a,b,w,m,h=None):
        """两点之间的方杆，批量"""
        a=np.atleast_2d(np.asarray(a,float)); b=np.atleast_2d(np.asarray(b,float)); d=b-a; L=np.linalg.norm(d,axis=1); z=d/L[:,None]
        up=np.where(np.abs(z[:,2:3])>.95,[[1.,0,0]],[[0,0,1.]]); x=np.cross(up,z); x/=np.linalg.norm(x,axis=1)[:,None]; y=np.cross(z,x)
        s.boxes((a+b)/2,np.c_[np.full(len(L),w),np.full(len(L),h or w),L],m,w*.2,np.stack([x,y,z],2))
    def tube(s,p,r,m,n=8,closed=False):
        p=np.asarray(p,float); k=len(p); r=np.broadcast_to(r,(k,)); t=np.gradient(p,axis=0) if not closed else np.roll(p,-1,0)-np.roll(p,1,0); t/=np.linalg.norm(t,axis=1)[:,None]+1e-9
        u=np.cross(t[0],[0,0,1.]); u=u if np.linalg.norm(u)>.2 else np.cross(t[0],[1.,0,0]); V=[]
        a=np.linspace(0,2*math.pi,n,endpoint=False)
        for i in range(k):
            u=u-t[i]*(u@t[i]); u/=np.linalg.norm(u); w=np.cross(t[i],u); V.append(p[i]+r[i]*(np.cos(a)[:,None]*u+np.sin(a)[:,None]*w))
        V=np.concatenate(V); i,j=np.meshgrid(np.arange(k if closed else k-1),np.arange(n),indexing='ij'); i=i.ravel();j=j.ravel(); i2=(i+1)%k;j2=(j+1)%n
        s.add(V,np.c_[i*n+j,i*n+j2,i2*n+j2,i2*n+j],m,True)
        if not closed:
            s.add(V[:n],np.arange(n)[None,::-1],m); s.add(V[-n:],np.arange(n)[None],m)
    def lathe(s,prof,c,m,n=24,axis='z'):
        pr=np.asarray(prof,float); a=np.linspace(0,2*math.pi,n,endpoint=False); k=len(pr)
        V=np.stack([pr[:,0:1]*np.cos(a),pr[:,0:1]*np.sin(a),np.repeat(pr[:,1:2],n,1)],-1).reshape(-1,3)
        if axis=='x': V=V[:,[2,0,1]]
        if axis=='y': V=V[:,[1,2,0]]
        i,j=np.meshgrid(np.arange(k-1),np.arange(n),indexing='ij'); i=i.ravel();j=j.ravel();j2=(j+1)%n
        s.add(V+np.asarray(c),np.c_[i*n+j,i*n+j2,(i+1)*n+j2,(i+1)*n+j],m,True)
    def grid(s,P,m,smooth=True):
        """P: nu x nv x 3"""
        a,b=P.shape[:2]; i,j=np.meshgrid(np.arange(a-1),np.arange(b-1),indexing='ij'); q=(i*b+j).ravel(); s.add(P.reshape(-1,3),np.c_[q,q+1,q+b+1,q+b],m,smooth)
    def leaves(s,c,size,mats,rng,flat=False):
        c=np.asarray(c,float); N=len(c); sz=size*rng.uniform(.6,1.3,N)[:,None]
        u=rng.normal(size=(N,3)); u[:,2]*=.25 if flat else .7; u/=np.linalg.norm(u,axis=1)[:,None]; w=np.cross(u,rng.normal(size=(N,3))*([.25,.25,1] if flat else 1)); w/=np.linalg.norm(w,axis=1)[:,None]; n=np.cross(u,w)
        P=np.stack([c-u*sz,c+w*sz*.55+n*sz*.18,c+u*sz,c-w*sz*.55+n*sz*.18],1).reshape(-1,3); o=np.arange(N)*4
        mi=rng.integers(0,len(mats),N); ids=np.array([s.ix[k] for k in mats])
        F=np.r_[np.c_[o,o+1,o+2],np.c_[o,o+2,o+3]]; s.add(P,F,np.r_[ids[mi],ids[mi]])
    def data(s): return np.concatenate(s.V),np.concatenate(s.L),np.concatenate(s.C),np.concatenate(s.M),np.concatenate(s.S)
    def obj(s,name,xf=None):
        V,L,C,M,S=s.data()
        if xf: V=xf(V)
        me=bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co',V.astype(np.float32).ravel()); me.loops.add(len(L)); me.loops.foreach_set('vertex_index',L)
        me.polygons.add(len(C)); me.polygons.foreach_set('loop_start',np.r_[0,np.cumsum(C)[:-1]].astype(np.int32))
        for m in s.mats.values(): me.materials.append(m)
        me.polygons.foreach_set('material_index',M); me.polygons.foreach_set('use_smooth',S); me.update(calc_edges=True)
        o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o

def bend(V,H,ang,d=(0,-1),z0=.38,z1=.78):
    """从腰部弯下来：角度沿高度平滑累积，中心线弧长不变。d=鞠躬方向（水平单位向量）。"""
    d=np.array([d[0],d[1]],float); d/=np.linalg.norm(d); a=math.radians(ang); n=400; z=np.linspace(0,H*1.6,n); t=np.clip((z/H-z0)/(z1-z0),0,1); ph=a*t*t*(3-2*t); dz=z[1]-z[0]
    X=np.r_[0,np.cumsum((np.sin(ph[1:])+np.sin(ph[:-1]))/2*dz)]; Z=np.r_[0,np.cumsum((np.cos(ph[1:])+np.cos(ph[:-1]))/2*dz)]
    v=np.array(V,float); u=v[:,:2]@d; zz=np.maximum(v[:,2],0); p=np.interp(zz,z,ph); x=np.interp(zz,z,X); h=np.interp(zz,z,Z)
    nu=x+u*np.cos(p); nz=h-u*np.sin(p); v[:,:2]+=(nu-u)[:,None]*d; v[:,2]=np.where(v[:,2]>0,nz,v[:,2]); return v
def place(V,loc,rz):
    c,s=math.cos(math.radians(rz)),math.sin(math.radians(rz)); return np.c_[V[:,0]*c-V[:,1]*s+loc[0],V[:,0]*s+V[:,1]*c+loc[1],V[:,2]+loc[2]]

def cloth(b,p,w,h,m,rng,kind=0,sway=0.):
    """挂在 p（夹子中点，沿 x）的衣服。kind 0 床单 1 上衣 2 裤子"""
    nu,nv=13,10; u=np.linspace(-.5,.5,nu); v=np.linspace(0,1,nv); U,Vv=np.meshgrid(u,v,indexing='ij'); ph=rng.uniform(0,6)
    yy=(np.sin(U*11+ph)*.05+np.sin(U*23+ph*2)*.018)*w*(.35+Vv)+sway*Vv**1.5*h
    if kind==0: b.grid(np.stack([p[0]+U*w,p[1]+yy,p[2]-Vv*h],-1),m)
    elif kind==1:
        wid=np.where(Vv<.36,1.0-.15*Vv,.62+.05*Vv); b.grid(np.stack([p[0]+U*w*wid,p[1]+yy,p[2]-Vv*h-np.abs(U)*.25*h*(Vv<.36)-(np.abs(U)<.12)*(Vv<.05)*.05*h],-1),m)
    else:
        for sg in (-1,1): b.grid(np.stack([p[0]+(U*.44+sg*.2*(1+.25*Vv))*w,p[1]+yy*(1+.3*sg),p[2]-Vv*h],-1),m)
CL=['c_red','c_blue','c_white','c_yel','c_green','c_pink','c_grey']
def building(mats,W,D,n,fh,seed,wall='w0',lod=2,lit=.6,side=True,roof=True,ch=.03,pg=.52,pd=.86,st=None):
    """老居民楼。正面在 y=0 朝 -Y，x 居中。lod 2 全细节 1 中景 0 远景。返回 MB（未弯）。"""
    r=np.random.default_rng(seed); b=MB(mats); H=n*fh; nz=n*4+1; z=np.linspace(0,H,nz)
    # 墙体（按层细分，弯起来才顺）
    c=.04*fh; ring=np.array([(-W/2+c,0),(W/2-c,0),(W/2,c),(W/2,D-c),(W/2-c,D),(-W/2+c,D),(-W/2,D-c),(-W/2,c)]); k=len(ring)
    V=np.stack([np.r_[np.repeat(ring[:,0:1],nz,1).T.ravel()],np.repeat(ring[:,1:2],nz,1).T.ravel(),np.repeat(z,k)],1); i,j=np.meshgrid(np.arange(nz-1),np.arange(k),indexing='ij'); i=i.ravel();j=j.ravel();j2=(j+1)%k
    b.add(V,np.c_[i*k+j,i*k+j2,(i+1)*k+j2,(i+1)*k+j],wall); b.add(V[-k:],np.arange(k)[None],'roof')
    b.boxes(np.c_[np.zeros(n),np.full(n,D/2),(np.arange(n)+1)*fh],[(W+.05*fh,D+.05*fh,.055*fh)],'trim',.01*fh)
    b.boxes([(0,D/2,.16*fh)],[(W+.03*fh,D+.03*fh,.32*fh)],'base',.02)
    bays=max(3,int(round(W/(fh*1.15)))); bw=W/bays; stair=set([bays//2]) if bays<7 else set([bays//4,bays-1-bays//4]); stair=stair if st is None else set(st); LW=['l1','l2','l3','l4','l5']
    def pane(x,z,w,h,face,p):   # 一扇窗
        q=r.random(); m=LW[r.integers(0,5)] if q<lit else ('g1' if r.random()<.6 else 'g2')
        def bx(cx,cz,sx,sz,out,th,mm,cc=.004):
            if face==0: b.boxes([(cx,-out,cz)],[(sx,th,sz)],mm,cc*fh)
            else: b.boxes([(face*(W/2+out),D/2+cx,cz)],[(th,sx,sz)],mm,cc*fh)
        bx(x,z,w,h,.004*fh,.02*fh,m)
        if q<lit and lod>0 and r.random()<.75:      # 窗帘
            cw=w*r.uniform(.14,.3); cm=['cu1','cu2','cu3'][r.integers(0,3)]
            for sg in (-1,1): bx(x+sg*(w/2-cw/2),z,cw,h*.96,.012*fh,.02*fh,cm)
        if lod>0:
            f=.035*fh
            for sg in (-1,1): bx(x+sg*w/2,z,f,h+f,.022*fh,.06*fh,'frame'); bx(x,z+sg*h/2,w+f,f,.022*fh,.06*fh,'frame')
            bx(x,z,f*.7,h,.022*fh,.05*fh,'frame'); bx(x,z+h*.2,w,f*.7,.022*fh,.05*fh,'frame')
            bx(x,z-h/2-.05*fh,w*1.14,.05*fh,.05*fh,.14*fh,'trim')
        else:
            pass
        return q<lit
    for f in range(n):
        for i in range(bays):
            x=-W/2+(i+.5)*bw; zc=(f+.54)*fh; w=bw*(.52 if lod else .40); h=(.50 if lod else .42)*fh
            if i in stair:
                if f==0 and lod>0:   # 楼道口
                    b.boxes([(x,-.02*fh,.42*fh)],[(bw*.5,.06*fh,.84*fh)],'door_glow',.004); b.boxes([(x-bw*.27,-.05*fh,.42*fh),(x+bw*.27,-.05*fh,.42*fh)],[(bw*.07,.16*fh,.88*fh)],'trim',.01); b.boxes([(x,-.22*fh,.92*fh)],[(bw*.85,.5*fh,.06*fh)],'trim',.01)
                    b.boxes([(x+bw*.13,-.10*fh,.40*fh)],[(bw*.23,.03*fh,.76*fh)],'rust',.01)
                else:
                    pane(x,f*fh+.08*fh,w*.62,h*.55,0,0)
                continue
            on=pane(x,zc,w,h,0,0); t=r.random()
            if lod==0: 
                if t<.35: b.boxes([(x+bw*.34,-.09*fh,zc-.30*fh)],[(.26*fh,.17*fh,.18*fh)],'ac',.01*fh)
                continue
            if t<pg:     # 防盗窗
                o=.22*fh; gw=w*1.16; gh=h*1.2; y=-o; bars=9 if lod==2 else 6; th=.014*fh; gm='grille' if r.random()<.6 else 'rust'
                xs=np.linspace(-gw/2,gw/2,bars)+x; b.boxes(np.c_[xs,np.full(bars,y),np.full(bars,zc)],[(th,th,gh)],gm,.001)
                ys=np.linspace(-o*.75,-o*.25,3); 
                for sg in (-1,1): b.boxes(np.c_[np.full(3,x+sg*gw/2),ys,np.full(3,zc)],[(th,th,gh)],gm,.001)
                for zz in (-gh/2,-gh*.12,gh*.26,gh/2):
                    b.boxes([(x,y,zc+zz)],[(gw+th,th*1.6,th*1.6)],gm,.001); b.boxes([(x-gw/2,-o/2,zc+zz),(x+gw/2,-o/2,zc+zz)],[(th*1.6,o,th*1.6)],gm,.001)
                b.boxes([(x,-o/2,zc-gh/2)],[(gw,o,.02*fh)],gm,.002); b.boxes([(x,-o*.6,zc+gh/2+.04*fh)],[(gw*1.12,o*1.35,.025*fh)],['awn1','awn2','awn3'][r.integers(0,3)],.003)
                if r.random()<.7:
                    for q in range(r.integers(1,4)): px=x+r.uniform(-.4,.4)*gw; b.lathe([(.0,0),(.05*fh,0),(.065*fh,.09*fh),(.055*fh,.09*fh),(0,.08*fh)],(px,-o*.6,zc-gh/2+.02*fh),'pot',8); b.leaves(np.c_[r.normal(px,.045*fh,16),r.normal(-o*.6,.04*fh,16),r.normal(zc-gh/2+.19*fh,.05*fh,16)],.05*fh,['leaf1','leaf2'],r)
            elif t<pd:   # 晾衣杆
                o=.62*fh; zz=zc+.34*fh
                for sg in (-1,1): b.beam([(x+sg*w*.62,0,zz-.05*fh)],[(x+sg*w*.62,-o,zz)],.022*fh,'grille')
                for yy in (-o,-o*.62): b.beam([(x-w*.72,yy,zz)],[(x+w*.72,yy,zz)],.02*fh,'frame')
                for yy in (-o,-o*.62):
                    px=x-w*.6
                    while px<x+w*.5:
                        cw=r.uniform(.2,.42)*fh; kd=int(r.choice([0,1,1,2])); 
                        if r.random()<.85: cloth(b,(px+cw/2,yy,zz-.01*fh),cw,r.uniform(.34,.62)*fh,CL[r.integers(0,7)],r,kd)
                        px+=cw*1.12
            if r.random()<.55:   # 空调外机
                ax=x+bw*.38; az=zc-.33*fh; b.boxes([(ax,-.13*fh,az)],[(.33*fh,.2*fh,.24*fh)],'ac',.014*fh); b.lathe([(0,-.232*fh),(.09*fh,-.232*fh),(.092*fh,-.236*fh),(.1*fh,-.236*fh),(.1*fh,-.225*fh)],(ax-.04*fh,0,az),'dark',14,'y')
                b.beam([(ax-.13*fh,0,az-.20*fh),(ax+.13*fh,0,az-.20*fh)],[(ax-.13*fh,-.24*fh,az-.125*fh),(ax+.13*fh,-.24*fh,az-.125*fh)],.018*fh,'rust')
                b.tube([(ax+.12*fh,-.1*fh,az+.05*fh),(ax+.2*fh,-.05*fh,az+.12*fh),(ax+.2*fh,-.02*fh,az+.3*fh),(ax+.15*fh,0,az+.36*fh)],.016*fh,'frame',5)
        if side:
            sb=max(2,int(D/(fh*1.3)))
            for face in (-1,1):
                for i in range(sb): 
                    if r.random()<.75: pane(-D/2+(i+.5)*D/sb,(f+.54)*fh,D/sb*.4,.45*fh,face,0)
    for x in np.r_[-W/2+.1*fh,W/2-.1*fh,(-W/2+bw*np.arange(2,bays,3))]: b.tube(np.c_[np.full(nz,x),np.full(nz,-.06*fh),z],.028*fh,'pipe',6)
    # 雨渍、补丁
    for _ in range(int(bays*n*.5) if lod>0 else 0): b.boxes([(r.uniform(-W/2,W/2)*.92,-.001*fh,r.uniform(.4,n-.2)*fh)],[(r.uniform(.05,.3)*fh,.006*fh,r.uniform(.15,.5)*fh)],['stain','patch'][r.integers(0,2)],.001)
    if roof:
        t=.12*fh
        for (cx,cy,sx,sy) in ((0,t/2,W,t),(0,D-t/2,W,t),(-W/2+t/2,D/2,t,D),(W/2-t/2,D/2,t,D)): b.boxes([(cx,cy,H+.18*fh)],[(sx,sy,.36*fh)],'trim',.02*fh)
        for i in range(int(W/(fh*.95))):   # 太阳能热水器
            if r.random()<.78:
                x=-W/2+(i+.6)*fh*.95; y=D*r.uniform(.25,.6); a=math.radians(42); R=np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]])
                b.boxes([(x,y,H+.42*fh)],[(.62*fh,.78*fh,.03*fh)],'solar',.005*fh,R); xs=np.linspace(-.27,.27,8)*fh+x; b.boxes(np.c_[xs,np.full(8,y-.01*fh),np.full(8,H+.445*fh)],[(.03*fh,.76*fh,.03*fh)],'tubeg',.01*fh,R)
                b.lathe([(0,-.36*fh),(.1*fh,-.36*fh),(.115*fh,-.33*fh),(.115*fh,.33*fh),(.1*fh,.36*fh),(0,.36*fh)],(x,y+.32*fh,H+.74*fh),'steel',12,'x'); b.beam([(x-.25*fh,y+.33*fh,H),(x+.25*fh,y+.33*fh,H)],[(x-.25*fh,y+.33*fh,H+.68*fh),(x+.25*fh,y+.33*fh,H+.68*fh)],.025*fh,'grille')
        b.boxes([(W*.22,D*.6,H+.5*fh)],[(fh*1.1,fh*1.0,fh)],wall,.03*fh); b.boxes([(W*.22,D*.6,H+1.02*fh)],[(fh*1.25,fh*1.15,.08*fh)],'trim',.01)
        x=-W*.3; b.beam([(x,D*.5,H)],[(x,D*.5,H+1.5*fh)],.03*fh,'grille'); b.beam([(x-.3*fh,D*.5,H+a_)for a_ in (1.0*fh,1.2*fh,1.4*fh)],[(x+.3*fh,D*.5,H+a_) for a_ in (1.0*fh,1.2*fh,1.4*fh)],.018*fh,'grille')
    b.H=H; return b
def crane(mats,H=60,J=38,w=1.9):
    """塔吊：竖直的，弯腰交给 bend。吊臂朝 -Y。"""
    b=MB(mats); n=int(H/w); z=np.linspace(0,H,n+1); c=np.array([(-1,-1),(1,-1),(1,1),(-1,1)])*w/2; m='crane'
    for k in range(4):
        a=np.c_[np.tile(c[k],(n,1)),z[:-1]]; e=np.c_[np.tile(c[k],(n,1)),z[1:]]; b.beam(a,e,.22,m)
        d=c[(k+1)%4]; b.beam(np.c_[np.tile(c[k],(n,1)),z[:-1]],np.c_[np.tile(d,(n,1)),z[1:]],.11,m); b.beam(np.c_[np.tile(c[k],(n,1)),z[1:]],np.c_[np.tile(d,(n,1)),z[1:]],.12,m)
    b.boxes([(0,0,H+.6)],[(w*1.5,w*1.5,1.2)],m,.1); b.boxes([(w*1.1,-w*.5,H+1.2)],[(1.9,2.2,2.5)],'cabin',.2); b.boxes([(w*1.1,-w*.5-1.12,H+1.4)],[(1.5,.06,1.3)],'l2',.02)
    zt=H+1.6; jn=int(J/1.8); y=-np.linspace(w,J,jn+1); A=[(-.7,0),(.7,0),(0,1.4)]
    for k in range(3):
        x,dz=A[k]; x2,dz2=A[(k+1)%3]; f=np.linspace(1,.55,jn+1); P=np.c_[x*f,y,zt+dz*f]; Q=np.c_[x2*f,y,zt+dz2*f]; b.beam(P[:-1],P[1:],.17,m); b.beam(P[:-1],Q[1:],.09,m); b.beam(P,Q,.09,m)
    b.beam([(-.6,0,zt),(.6,0,zt)],[(-.6,12,zt),(.6,12,zt)],.25,m); b.boxes([(0,11,zt-.6)],[(2.0,3.2,2.6)],'base',.15)
    b.beam([(-.5,0,zt),(.5,0,zt)],[(0,0,zt+8),(0,0,zt+8)],.2,m); ap=(0,0,zt+8)
    for e in ((0,-J*.45,zt+1.2),(0,-J*.85,zt+1.),(0,11.5,zt)): b.beam([ap],[e],.08,'dark')
    b.boxes([(0,-J,zt+1.0)],[(.3,.3,.3)],'beacon',.05); b.boxes([(0,0,zt+8.2)],[(.35,.35,.35)],'beacon',.05); b.boxes([(0,-J*.7,zt-.3)],[(1.4,1.4,.5)],m,.05)
    b.hook=(0,-J*.7,zt-.5); b.H=H; return b
def tree(b,p,h,rng,rad=1.,n=2500,ls=.06,mats=('leaf1','leaf2','leaf3'),lean=(0,0),clumps=11):
    p=np.asarray(p,float); top=p+[lean[0],lean[1],h*.62]; q=p+(top-p)*.5+rng.normal(0,.05*h,3)*[1,1,0]
    t=np.linspace(0,1,9)[:,None]; P=(1-t)**2*p+2*t*(1-t)*q+t*t*top; b.tube(P,np.linspace(.055*h,.03*h,9),'bark',9)
    C=[]
    for i in range(clumps):
        a=i*2.4; e=top+np.array([math.cos(a)*rad*rng.uniform(.35,.95),math.sin(a)*rad*rng.uniform(.35,.95),h*rng.uniform(-.02,.34)]); s=P[rng.integers(5,9)]; m_=(s+e)/2+rng.normal(0,.06*h,3); T=np.linspace(0,1,6)[:,None]
        b.tube((1-T)**2*s+2*T*(1-T)*m_+T*T*e,np.linspace(.022*h,.007*h,6),'bark',6); C.append(e)
    C=np.array(C); k=rng.integers(0,len(C),n); d=rng.normal(size=(n,3)); d/=np.linalg.norm(d,axis=1)[:,None]; b.leaves(C[k]+d*(rng.uniform(.45,1,n)**.5)[:,None]*rad*[.46,.46,.34],ls,list(mats),rng)
def lamp(b,p,h=3.2,arm=.7,dirx=1):
    x,y,z=p; T=np.linspace(0,math.pi/2,8); P=np.r_[[(x,y,z)],[(x,y,z+h*.5)],np.c_[x+dirx*arm*(1-np.cos(T)),np.full(8,y),z+h-arm*.6+np.sin(T)*arm*.6]]; b.tube(P,np.r_[.05,.042,np.full(8,.032)],'pole',10); b.lathe([(0,0),(.09,0),(.075,.1),(.06,.45),(.05,.5)],(x,y,z),'pole',12)
    e=P[-1]; b.lathe([(0,.10),(.05,.10),(.07,.06),(.17,-.03),(.175,-.05),(.16,-.05)],e+[dirx*.05,0,0],'pole',20); b.lathe([(0,-.12),(.05,-.115),(.09,-.08),(.10,-.04),(.09,-.02)],e+[dirx*.05,0,0],'bulb',16); return e+np.array([dirx*.05,0,-.1])
def bike(b,p,rz=0,s=1.):
    b0=MB(b.mats); R=.34
    def tor(cx,r,t,m,n=28): a=np.linspace(0,2*math.pi,n,endpoint=False); b0.tube(np.c_[cx+r*np.cos(a),0*a,R+r*np.sin(a)],t,m,6,True)
    for cx in (-.55,.55):
        tor(cx,R,.02,'dark'); tor(cx,R*.93,.009,'steel'); a=np.linspace(0,2*math.pi,20,endpoint=False); b0.beam(np.c_[np.full(20,cx),np.full(20,.0),np.full(20,R)],np.c_[cx+R*.92*np.cos(a),0*a,R+R*.92*np.sin(a)],.004,'steel'); T=np.linspace(.1*math.pi,.98*math.pi,12); b0.tube(np.c_[cx+(R+.035)*np.cos(T),0*T,R+(R+.035)*np.sin(T)],.014,'bikef',5)
    bb=(-.08,0,.30); st=(-.22,0,.82); hd=(.40,0,.86); f='bikef'
    for a,c in ((bb,st),(st,hd),((-.2,0,.74),(.42,0,.76)),(bb,(.44,0,.72)),(bb,(-.55,0,R)),((-.2,0,.76),(-.55,0,R)),((.38,0,.96),(.55,0,R))): b0.tube([a,c],.017,f,7)
    b0.tube([(.25,-.26,.93),(.36,-.24,1.02),(.40,0,1.02),(.36,.24,1.02),(.25,.26,.93)],.012,'steel',6); b0.tube([(-.22,0,.8),(-.24,0,.93)],.012,'steel',6); b0.lathe([(0,.0),(.06,.0),(.09,.03),(.07,.06),(0,.065)],(-.27,0,.92),'dark',12); b0.boxes([(-.27,0,.955),(-.14,0,.95)],[(.24,.15,.05),(.14,.07,.045)],'dark',.02)
    b0.boxes([(-.62,0,.74)],[(.42,.15,.02)],'steel',.005); b0.beam([(-.8,.07,.74),(-.8,-.07,.74)],[(-.56,.05,R),(-.56,-.05,R)],.012,'steel'); b0.boxes([(-.28,-.03,.33)],[(.62,.02,.13)],f,.01); b0.beam([(-.08,-.06,.30)],[(.03,-.09,.17)],.02,'steel'); b0.boxes([(.04,-.13,.16)],[(.08,.09,.02)],'dark',.004); b0.beam([(-.5,-.08,R)],[(-.40,-.24,.0)],.014,'steel')
    a=math.radians(8); R_=np.array([[1,0,0],[0,math.cos(a),math.sin(a)],[0,-math.sin(a),math.cos(a)]])
    for i,V in enumerate(b0.V): b0.V[i]=place(V@R_.T*s,p,rz)
    b.V+=b0.V; b.L+=[l+b.n for l in b0.L]; b.C+=b0.C; b.M+=b0.M; b.S+=b0.S; b.n+=b0.n
def gym(b,p,kind,s=1.):
    """褪色蓝黄健身器材"""
    x,y,z=p; q=lambda P:np.asarray(P,float)*s+[x,y,z]; B,Y='gblue','gyel'
    if kind==0:   # 漫步机
        for yy in (-.35,.35): b.tube(q([(-.75,yy,0),(-.62,yy,1.25),(-.5,yy,1.38),(.5,yy,1.38),(.62,yy,1.25),(.75,yy,0)]),.036*s,B,10)
        b.tube(q([(0,-.4,1.38),(0,.4,1.38)]),.034*s,B,10); b.tube(q([(-.55,-.35,.95),(.55,-.35,.95)]),.026*s,Y,8)
        for yy,a in ((-.17,.28),(.17,-.22)): e=(math.sin(a)*1.15,yy,1.38-math.cos(a)*1.15); b.tube(q([(0,yy,1.38),e]),.026*s,Y,8); b.boxes(q([e]),[(.36*s,.15*s,.05*s)],'dark',.012)
    elif kind==1: # 太极推手大转盘
        b.tube(q([(0,0,0),(0,0,1.45)]),.05*s,B,10); b.lathe([(0,1.45*s),(.06*s,1.45*s),(.04*s,1.5*s),(0,1.52*s)],(x,y,z),Y,10)
        for sg in (-1,1):
            c=q([(sg*.36,-.12,1.08)])[0]; b.tube(q([(0,0,1.08),(sg*.36,-.08,1.08)]),.03*s,B,8); a=np.linspace(0,2*math.pi,28,endpoint=False); b.tube(np.c_[c[0]+.29*s*np.cos(a),0*a+c[1],c[2]+.29*s*np.sin(a)],.026*s,Y,8,True); b.lathe([(0,-.03*s),(.09*s,-.03*s),(.09*s,.02*s),(0,.02*s)],c,Y,14,'y')
            for t in np.arange(3)*2.094+.4: b.tube([c,c+[.29*s*math.cos(t),0,.29*s*math.sin(t)]],.018*s,Y,6)
            b.tube([c+[.2*s,-.02,0],c+[.2*s,-.14*s,0]],.022*s,'dark',8)
    else:         # 扭腰器
        b.tube(q([(0,0,0),(0,0,1.2)]),.05*s,B,10); a=np.linspace(0,2*math.pi,24,endpoint=False); b.tube(q(np.c_[.38*np.cos(a),.38*np.sin(a),0*a+1.18]),.026*s,Y,8,True)
        for t in np.arange(3)*2.094+.3: b.tube(q([(0,0,1.18),(.38*math.cos(t),.38*math.sin(t),1.18)]),.022*s,B,6); b.lathe(np.array([(0,.02),(.17,.02),(.19,.05),(.19,.08),(.17,.10),(0,.10)])*s,q([(.46*math.cos(t),.46*math.sin(t),0)])[0],Y,16); b.tube(q([(0,0,.12),(.46*math.cos(t),.46*math.sin(t),.05)]),.025*s,B,6)
def world_mats(far=False):
    P=dict(w0='#b9a58c',w1='#a9896f',w2='#8fa09a',w3='#b58b78',w4='#9b96a0',roof='#5d5a5c',trim='#c7b9a2',base='#7b746c',frame='#d8d2c4',rust='#8a5236',grille='#a9b0b4',pipe='#d2cbbb',ac='#d9d4c8',dark='#1b1b20',stain='#7d7062',patch='#cabca6',awn1='#3f7d8a',awn2='#a5493a',awn3='#5f7f55',solar='#1f2b52',steel='#d5d9de',tubeg='#28324f',cu1='#c98a5a',cu2='#a65a4a',cu3='#8fa888',pot='#a4532f',leaf1='#4f6b34',leaf2='#6d7f35',leaf3='#8b7a32',leaf4='#b5762b',bark='#54433a',c_red='#b83a34',c_blue='#3a68a8',c_white='#e2ddd2',c_yel='#d8a23a',c_green='#4f8a68',c_pink='#d38a92',c_grey='#6b6f7a',crane='#d8962a',cabin='#dcd7cb',pole='#39464a',bikef='#1f3a33',gblue='#4a7f9e',gyel='#d3a63e',slab='#857f7a',brick='#9a5a44',soil='#4a3a30',wood='#8d4f35',iron='#2e3a38')
    M={}
    for k,c in P.items():
        kw=dict(rough=.62,bump=0 if far else .3,scale=1.2 if far else 22.,mottle=.22 if k[0] in 'w' and len(k)==2 or k in('slab','trim','base') else .12)
        if k in ('steel',): kw.update(metal=.75,rough=.34,bump=.05)
        if k in ('solar','tubeg','dark'): kw.update(rough=.2,bump=0)
        if k in ('gblue','gyel','bikef','crane','wood','pole'): kw.update(rough=.42,coat=.0)
        M[k]=clay_(k,lin(c),**kw)
    g=M
    from bk import glow, clay
    for k,c,e in (('l1','#ffb45a',2.6),('l2','#ffcf86',3.0),('l3','#ff9a3e',2.0),('l4','#ffe2b0',2.4),('l5','#cfe6d8',1.5),('door_glow','#ffc070',1.6),('bulb','#ffd79a',26.),('beacon','#ff3018',10.)): g[k]=glow(k,lin(c),e)
    g['g1']=clay('g1',lin('#2a3550'),rough=.1,bump=0,mottle=0,spec=.8); g['g2']=clay('g2',lin('#39405a'),rough=.12,bump=0,mottle=0,spec=.8)
    return g
def clay_(k,c,**kw):
    from bk import clay
    return clay(k,c,**kw)
