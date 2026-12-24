# 把下载来的公开数据整理成地球要用的图。用法：python prepare_data.py 数据目录 clouds terrain land imgs lights bake
import sys,os,glob,io,zipfile,numpy as np,cv2
from concurrent.futures import ThreadPoolExecutor
D=sys.argv[1]; O=D+'/out'; W,H=8192,4096
lat=(90-(np.arange(H)+.5)*180/H); lon=(-180+(np.arange(W)+.5)*360/W)
def clouds():
    import netCDF4 as n
    fs=sorted(glob.glob(D+'/gmgsi/days/*.nc')); a=[]
    for f in fs:
        d=n.Dataset(f); a.append(np.ma.filled(d['data'][0],np.nan).astype(np.float32)); la=d['lat'][:]; lo=d['lon'][:]
    a=[np.nan_to_num(x) for x in a]; A=np.stack([cv2.resize(x,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA) for x in a]); clear=np.sort(A,axis=0)[2]; clear=cv2.resize(cv2.GaussianBlur(clear,(0,0),1.5),(a[0].shape[1],a[0].shape[0]),interpolation=cv2.INTER_CUBIC)
    best=[float(np.nanstd(x)) for x in a]; print('clouds',len(fs),A.shape,best)
    x=a[5]; c=np.clip((np.nan_to_num(x)-clear-6)/95,0,1)
    la1=np.asarray(la[:,0]); lo1=np.asarray(lo[la.shape[0]//2]); lo1=np.where(lo1>179.99,lo1-360,lo1) if lo1[0]>0 else lo1
    order=np.argsort(la1); yi=np.interp(lat,la1[order],order.astype(float)); 
    o2=np.argsort(lo1); xi=np.interp(lon,lo1[o2],o2.astype(float))
    m=cv2.remap(c.astype(np.float32),np.repeat(xi[None].astype(np.float32),H,0),np.repeat(yi[:,None].astype(np.float32),W,1),cv2.INTER_CUBIC)
    fade=np.clip((72-np.abs(lat))/6,0,1)[:,None]; m=np.clip(m,0,1)*fade
    np.save(O+'/clouds.npy',(m*255+.5).astype(np.uint8)); cv2.imwrite(O+'/clouds.png',(m*255).astype(np.uint8))
def terrain():
    def rd(p):
        x,y=p; i=cv2.imread(f'{D}/terr/z5/{x}_{y}.png')[...,::-1].astype(np.float32); return x,y,i[...,0]*256+i[...,1]+i[...,2]/256-32768
    M=np.zeros((8192,8192),np.float32)
    with ThreadPoolExecutor(4) as ex:
        for x,y,t in ex.map(rd,[(x,y) for x in range(32) for y in range(32)]): M[y*256:y*256+256,x*256:x*256+256]=t
    r=np.radians(np.clip(lat,-85.05,85.05)); my=(1-np.log(np.tan(r)+1/np.cos(r))/np.pi)/2*8192-.5
    e=cv2.remap(M,np.repeat(np.arange(W,dtype=np.float32)[None],H,0),np.repeat(my[:,None].astype(np.float32),W,1),cv2.INTER_LINEAR)
    np.save(O+'/elev_m.npy',e.astype(np.int16)); print('elev',e.min(),e.max())
def land():
    import shapefile
    m=np.zeros((H*2,W*2),np.uint8)
    def draw(z,val):
        with zipfile.ZipFile(z) as zf:
            b=[x[:-4] for x in zf.namelist() if x.endswith('.shp')][0]
            r=shapefile.Reader(shp=io.BytesIO(zf.read(b+'.shp')),shx=io.BytesIO(zf.read(b+'.shx')),dbf=io.BytesIO(zf.read(b+'.dbf')))
        for s in r.iterShapes():
            P=np.array(s.points); 
            if len(P)==0: continue
            q=np.stack([(P[:,0]+180)/360*W*2,(90-P[:,1])/180*H*2],1); parts=list(s.parts)+[len(P)]
            cv2.fillPoly(m,[np.round(q[a:b]*16).astype(np.int32) for a,b in zip(parts[:-1],parts[1:])],val,shift=4)
    draw(D+'/ne_land/a.zip',255); draw(D+'/ne_land/b.zip',255); draw(D+'/ne_land/c.zip',0)
    # signed distance in units of 8192-map pixels (+land)
    di=cv2.distanceTransform(m,cv2.DIST_L2,5); do=cv2.distanceTransform(255-m,cv2.DIST_L2,5); sd=(np.where(m>0,di-.5,-(do-.5))/2).astype(np.float32)
    sd=cv2.resize(sd,(W,H),interpolation=cv2.INTER_AREA); np.save(O+'/land_sdf_px.npy',np.clip(sd,-60,60).astype(np.float16)); cv2.imwrite(O+'/land.png',cv2.resize(m,(W,H),interpolation=cv2.INTER_AREA))
    # urban
    m[:]=0; draw(D+'/ne_urban/a.zip',255); cv2.imwrite(O+'/urban.png',cv2.resize(m,(W,H),interpolation=cv2.INTER_AREA))
    print('land',(sd>0).mean())
def imgs():
    import mpl_toolkits.basemap_data as b; d=list(b.__path__)[0]
    i=cv2.imread(d+'/bmng.jpg'); cv2.imwrite(O+'/day_5400.png',i)
    n=cv2.imread(D+'/npm_globe/package/example/img/earth-night.jpg'); cv2.imwrite(O+'/night_4096.png',n)
def lights():
    # 夜灯图去掉蓝底，只留城市灯光
    n=cv2.imread(O+'/night_4096.png').astype(np.float32); r=n[...,2]
    l=np.clip(r-10-np.clip(cv2.GaussianBlur(r,(0,0),12)-10,0,40)*.25,0,None); l=np.clip(l/200,0,1)
    la=90-(np.arange(2048)+.5)*180/2048; l[(la<-60)|(la>75)]=0; np.save(O+'/lights.npy',(l*255).astype(np.uint8))
def bake():
    # 渲染器直接读的几张底图，和电脑屏幕那张色块图（没有字）
    from paths import BK as B; os.makedirs(B,exist_ok=True)
    d=cv2.imread(O+'/day_5400.png')[...,::-1]; np.save(B+'day.npy',np.ascontiguousarray(cv2.resize(d,(4096,2048),interpolation=cv2.INTER_AREA)))
    np.save(B+'gsdf.npy',np.load(O+'/land_sdf_px.npy').astype(np.float32)); np.save(B+'gelev.npy',np.load(O+'/elev_m.npy').astype(np.float32))
    np.save(B+'gcloud.npy',np.load(O+'/clouds.npy')); np.save(B+'glight.npy',np.load(O+'/lights.npy'))
    g=np.random.default_rng(2); h,w=256,400; a=np.zeros((h,w,3),np.float32)+[.030,.045,.075]; a[:22]=[.055,.08,.12]; a[22:,:70]=[.022,.034,.058]
    for y in range(40,240,16): a[y:y+4,14:14+int(g.uniform(20,46))]=[.10,.15,.22]
    ind=0
    for y in range(36,246,11):
        ind=int(np.clip(ind+g.integers(-1,2),0,4)); x=86+ind*16
        for k in range(g.integers(1,5)):
            q=int(g.uniform(14,62)); c=[(.35,.55,.85),(.75,.62,.40),(.38,.68,.60),(.55,.60,.70)][g.integers(4)]
            if x+q<330: a[y:y+4,x:x+q]=np.array(c)*.8
            x+=q+7
    a=cv2.GaussianBlur(a,(0,0),1.1); cv2.imwrite(B+'screen.png',(np.clip(a,0,1)*255).astype(np.uint8)[...,::-1])
if __name__=='__main__':
    os.makedirs(O,exist_ok=True)
    for f in sys.argv[2:]: globals()[f]()
