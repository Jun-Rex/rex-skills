# 全片镜头：成形的转动、冲下去、退回来。每帧只由帧号算
from shot import *;import shot,re
from timeline import *
from scipy.interpolate import PchipInterpolator as PC
_sp=PC([0,24,40,50,66,82,94,114,130,142,158,176,192,205,760,804],[452,436,384,360,344,272,246,214,166,150,134,74,22,0,0,-9])
def spin(f):return float(_sp(f))
P['dist_R']=10.
def pr(a,f,p=1.):
    x=np.clip((f-a[0])/(a[1]-a[0]),0,1);return float((x*x*(3-2*x))**p)
def stage(f):return dict(form=1 if f<=206 else 0,mg=pr(MAGMA,f),cool=pr(COOL,f),sea=pr(SEA,f),land=pr(LAND,f),cld=pr(CLOUD,f),lit=pr(LIGHT,f)) if f<=206 else {}
_w=open(SRC+'room_frames.py').read();CAM3,CAMF=[eval(re.search(n+r'=(dict\(.*?\)) ',_w).group(1)) for n in('CAM3','CAMF')]
PLH=2.30;PLW=PLH*16/9
_o0,_f0,_u0,_fv0=cam_hand(0);D_0=np.linalg.norm(_o0-W0);D_1=np.linalg.norm(np.array(CAM3['p']))
# 冲下去：对数距离随时间走。起步慢、中段匀、城市和街道多停一会儿、最后轻轻刹住
_ds=PC([0,.05,.14,.24,.36,.47,.57,.67,.76,.85,.93,1.],np.log10([D_0,D_0*.985,D_0*.72,1.5e7*.62,1.5e6,1.9e5,2.6e4,4200,1050,240,30,D_1]))
def dcam(s,C=None):
    """s 0→1 从掌心到窗前。C 是停下时的屋里镜头，下去用 CAM3，退回来从 CAMF 出发"""
    C=C or CAM3
    d=10**float(_ds(np.clip(s,0,1)));ld=np.log10(d)
    el=np.radians(np.interp(ld,[.3,.9,1.6,2.3,3.0,3.6,4.3,5.0,5.8,6.6],[1.0,2.2,6.5,14,26,37,47,60,74,86]));az=np.radians(np.interp(ld,[.3,1.5,2.5,3.5,5],[0,1.5,9,16,8]))
    v=np.array([np.sin(az)*np.cos(el),-np.cos(az)*np.cos(el),np.sin(el)]);far=ss(np.log(1.2e6),np.log(D_0),np.log(d));v0=N(_o0-W0);v=N(v*(1-far)+v0*far);o=W0+v*d
    aim=ss(np.log(2.2e7),np.log(D_0*.98),np.log(d));f=N(N(W0-o)*(1-aim)+_f0*aim)
    f=N(f+np.array([0,0,1.])*np.interp(ld,[1.0,2.0,2.7,3.3,3.9,4.6],[0,.10,.17,.19,.12,0]));up=N(np.array([0,0,1.])*(1-ss(.4,1.,np.sin(el)))+np.array([0,1.,0])*ss(.4,1.,np.sin(el)));up=N(up*(1-aim)+_u0*aim)
    fv=np.interp(ld,[.3,.8,1.6,2.5,5.5,7.2,np.log10(D_0)],[C['fov'],C['fov']+4,46,50,44,30,_fv0])
    k=float(ss(1.35,np.log10(D_1)+.02,ld)) # 最后几米对准屋里镜头
    if k>0:
        o3=W0+np.array(C['p']);f3=N(np.array(C['t'])-np.array(C['p']));o=o*(1-k)+o3*k;f=N(f*(1-k)+f3*k);fv=fv*(1-k)+C['fov']*k;up=N(up*(1-k)+np.array([0,0,1.])*k)
    return o,f,up,fv,d
def ease(x):return x*x*(3-2*x)
def s_dive(f):return float(np.clip((f-DIVE[0])/(DIVE[1]-1-DIVE[0]),0,1))
_bk=PC([0,.10,.30,.55,.78,.92,1.],[1,.955,.70,.40,.14,.02,0])
def s_back(f):return float(_bk(np.clip((f-BACK[0])/(BACK[1]-BACK[0]),0,1)))
def moonmp():
    az,el=np.radians((5.,15.));return tuple(W0+7500*np.array([-np.sin(az)*np.cos(el),-np.cos(az)*np.cos(el),np.sin(el)]))
def line(f,out,w=W,h=H,spp=3):
    k=dict(w=w,h=h,spp=spp,out=out,t='%.5f'%(f/24));
    if f<=DIVE[0] or f>=BACK[1]:
        o,fd,u,fv=cam_hand(spin(f));k.update(look(6e7));k.update(stage(f));P['sun']=(P['cam_lon']+spin(f)-44,10.) if f<150 else (126+spin(150)-44+(224-126-spin(150)+44)*pr((150,190),f),10.)
    else:
        P['sun']=(224.,10.);dn=f<ROOM[0];o,fd,u,fv,d=dcam(*(s_dive(f),) if dn else (s_back(f),CAMF));k.update(look(o[2]));k.update(kw=round(PLW,4),kh=PLH,kz=CAM3['p'][2])
        if f<=206:k.update(stage(f))
    if f>=BACK[0]:k.update(moon=1,mp=moonmp())
    return kw(o,fd,u,fv,**k)
def zoom(f):
    """手、背景跟着球一起放大：球现在的视直径 / 起始视直径"""
    o,_,_,fv,d=dcam(*(s_dive(f),) if f<ROOM[0] else (s_back(f),CAMF));r=np.linalg.norm(o-CC);a=np.tan(np.arcsin(min(.9999,R/r)))/np.tan(np.radians(fv/2));return a/(P['globe_px']/2/540)
def proj(f,p):
    """世界点投到画面(1920×1080)像素"""
    if f<=DIVE[0] or f>=BACK[1]:o,fd,u,fv=cam_hand(spin(f))
    else:o,fd,u,fv,_=dcam(*(s_dive(f),) if f<ROOM[0] else (s_back(f),CAMF))
    fd=N(fd);rt=N(np.cross(fd,u));up=np.cross(rt,fd);q=np.asarray(p)-o;z=q@fd;s=np.tan(np.radians(fv/2));return W/2+q@rt/z/s*540,540-q@up/z/s*540
if __name__=='__main__':
    # camera.py 起 止 目录 [th] [w h spp 步]
    a=sys.argv;x,y,dr=int(a[1]),int(a[2]),a[3];th=int(a[4]) if len(a)>4 else 4;w,h,sp,st=(list(map(int,a[5:9]))+[None]*4)[:4] if len(a)>5 else (W,H,3,1)
    os.makedirs(D0+dr,exist_ok=True);os.makedirs(D0+'试',exist_ok=True);L=[line(f,D0+f'{dr}/f{f:04d}.npy',w or W,h or H,sp or 3) for f in range(x,y,st or 1) if not os.path.exists(D0+f'{dr}/f{f:04d}.npy')]
    pl=D0+('bake/plate_a.npy' if y<=ROOM[0] else 'bake/plate_b.npy')
    if L:
        fl=D0+f'试/fr_{os.getpid()}.txt';open(fl,'w').write('\n'.join(L)+'\n');subprocess.run([GLOBE,BK.rstrip('/'),str(LAT),str(LON),fl]+([pl] if os.path.exists(pl) else []),check=True,env={**os.environ,'OMP_NUM_THREADS':str(th)})
