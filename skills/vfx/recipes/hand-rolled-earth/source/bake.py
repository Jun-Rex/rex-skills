# 烘焙目标城市周围两级细节图（海岸线距离、灯光），局部等距方位投影，单位米
import numpy as np,cv2,zipfile,io,shapefile,sys
import paths;S=paths.S+'data/';O=sys.argv[1]
LAT,LON=float(sys.argv[2]),float(sys.argv[3]); R=6371000.
cv2.setNumThreads(2)
la0,lo0=np.radians(LAT),np.radians(LON)
def fwd(lo,la):
    lo=np.radians(lo)-lo0;la=np.radians(la)
    cz=np.clip(np.sin(la0)*np.sin(la)+np.cos(la0)*np.cos(la)*np.cos(lo),-1,1);th=np.arccos(cz);k=np.where(th<1e-9,1,th/np.maximum(np.sin(th),1e-12))
    return R*k*np.cos(la)*np.sin(lo),R*k*(np.cos(la0)*np.sin(la)-np.sin(la0)*np.cos(la)*np.cos(lo)),th
def inv(x,y):
    r=np.hypot(x,y);c=r/R;sc=np.where(r<1e-6,0,np.sin(c)/np.maximum(r,1e-6))
    la=np.arcsin(np.clip(np.cos(c)*np.sin(la0)+y*sc*np.cos(la0),-1,1))
    lo=lo0+np.arctan2(x*np.sin(c),r*np.cos(la0)*np.cos(c)-y*np.sin(la0)*np.sin(c)+1e-9*(r<1e-6))
    return np.degrees(lo),np.degrees(la)
def fbm(n,cell,octs,seed,gain=.5):
    o=np.zeros((n,n),np.float32);a=1.
    for i in range(octs):
        k=max(2,int(np.ceil(n/cell))+3);g=np.random.default_rng(seed+i*77).normal(size=(k,k)).astype(np.float32)
        M=np.float32([[1/cell,0,.7],[0,1/cell,.7]]);o+=a*cv2.warpAffine(g,M,(n,n),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP);a*=gain;cell/=2
        if cell<1.5:break
    return o
shp=[]
for f,v in (('a.zip',255),('b.zip',255),('c.zip',0)):
    with zipfile.ZipFile(S+'ne_land/'+f) as zf:
        b=[x[:-4] for x in zf.namelist() if x.endswith('.shp')][0]
        r=shapefile.Reader(shp=io.BytesIO(zf.read(b+'.shp')),shx=io.BytesIO(zf.read(b+'.shx')),dbf=io.BytesIO(zf.read(b+'.dbf')))
        for s in r.iterShapes():
            P=np.array(s.points)
            if len(P): shp.append((v,P,list(s.parts)+[len(P)]))
L=np.load(S+'out/lights.npy').astype(np.float32)/255; L=np.clip(L-.03,0,1)
def level(name,half,n,sea):
    px=2*half/n;m=np.zeros((n*2,n*2),np.uint8)
    for v,P,parts in shp:
        rings=[]
        for a,b in zip(parts[:-1],parts[1:]):
            Q=P[a:b];x,y,th=fwd(Q[:,0],Q[:,1])
            if th.min()>half*1.45/R+.02: continue
            x=np.clip(x,-half*30,half*30);y=np.clip(y,-half*30,half*30);rings.append(np.round(np.stack([(x+half)/px*2,(half-y)/px*2],1)*4).astype(np.int32))
        if rings: cv2.fillPoly(m,rings,v,shift=2)
    d=(cv2.distanceTransform(m,cv2.DIST_L2,5)-cv2.distanceTransform(255-m,cv2.DIST_L2,5))/2*px
    d=cv2.resize(d.astype(np.float32),(n,n),interpolation=cv2.INTER_AREA)
    d+=fbm(n,3000/px,5,5)*220*min(1,300/px)      # 数据分辨率以下的海岸细节
    ax=(np.arange(n)+.5)*px-half;X,Y=np.meshgrid(ax,-ax);lo,la=inv(X,Y)
    mx=((lo+180)/360*4096-.5).astype(np.float32);my=((90-la)/180*2048-.5).astype(np.float32)
    T=cv2.remap(L,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP);T=np.clip(T,0,1);T=cv2.GaussianBlur(T,(0,0),6000/px)
    if half<3e5: T=T+.05*np.exp(-((X/6e4)**2+(Y/5e4)**2))      # 虚构城市周围的郊镇
    T*=(d>0)
    rng=np.random.default_rng(11);out=np.zeros((n,n),np.float32)
    # 城镇：按灯光密度撒点，大小服从长尾
    N=int(9000 if half>1e6 else 2600);p=(T**.8).ravel();p/=p.sum();idx=rng.choice(n*n,N*1,p=p);yy,xx=np.divmod(idx,n)
    size=(rng.pareto(1.6,N)+.45)*(1500 if half>1e6 else 620);size=np.minimum(size,9000)/px
    pts=np.stack([xx,yy],1).astype(np.float32);w=np.sqrt(T[yy,xx])
    from scipy.spatial import cKDTree
    kt=cKDTree(pts);road=np.zeros((n,n),np.float32)
    big=np.argsort(-size)
    dd,ii=kt.query(pts,k=5)
    for i in range(N):
        for j,dj in zip(ii[i,1:4],dd[i,1:4]):
            if j<=i and i in ii[j,1:4]: continue
            if dj*px>(6e4 if half>1e6 else 2.2e4) or dj<2: continue
            k=max(3,int(dj/8));s=np.linspace(0,1,k);q=pts[i]*(1-s)[:,None]+pts[j]*s[:,None];nn=np.array([pts[j][1]-pts[i][1],pts[i][0]-pts[j][0]])
            q+=nn*(np.sin(s*np.pi)*rng.normal(0,.10)+np.sin(2*s*np.pi)*rng.normal(0,.06))[:,None]
            br=float(.10+.35*min(w[i],w[j]))
            cv2.polylines(road,[np.round(q*16).astype(np.int32)],False,br,1,cv2.LINE_AA,shift=4)
    tex=fbm(n,2200/px if px<300 else 6,4,21,.7);fil=np.clip(1-np.abs(fbm(n,1500/px if px<300 else 5,3,31,.6))*1.6,0,1)
    for i in big:
        s=size[i];r=int(s*3)+2;x,y=xx[i],yy[i];x0,x1,y0,y1=max(0,x-r),min(n,x+r+1),max(0,y-r),min(n,y+r+1)
        gx,gy=np.meshgrid(np.arange(x0,x1)-x,np.arange(y0,y1)-y);e=rng.uniform(.6,1);a=rng.uniform(0,3.14);u=gx*np.cos(a)+gy*np.sin(a);v=(-gx*np.sin(a)+gy*np.cos(a))/e
        out[y0:y1,x0:x1]+=w[i]*np.exp(-np.sqrt(u*u+v*v+.2)/(s*.62)-.0)*(.55+.9*rng.random())
    out=out/(1+out*.55)*np.clip(.25+fil*1.25+.35*tex,.05,2.4)
    lx=np.clip(out+road*.9,0,3)*(d>40)
    # 海上零星渔船
    M=60 if half<3e5 else 500;q=rng.integers(0,n,(M*6,2));k=0
    for x,y in q:
        if -9e4<d[y,x]<-3000 and k<M: lx[y,x]=.35*rng.random()+.1;k+=1
    np.save(f'{O}/sdf{name}.npy',np.clip(d,-3e5,3e5).astype(np.float32));np.save(f'{O}/lit{name}.npy',lx.astype(np.float32))
    v=np.stack([np.where(d>0,45,12)]*3,-1)+np.stack([lx*90,lx*170,lx*255],-1);cv2.imwrite(f'{O}/look{name}.png',cv2.resize(np.clip(v,0,255).astype(np.uint8),(1600,1600),interpolation=cv2.INTER_AREA));print(name,px,lx.mean(),lx.max())
level('B',200e3,4096,0);level('A',1500e3,4096,0)
