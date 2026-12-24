# 镜头路径 + 调色。时间、尺寸都是参数。
import numpy as np,cv2,subprocess,os,sys
from paths import *
R=6371000.
LAT,LON=22.95,116.45; YH=-95.; HZ=33.82; W0=np.array([0,YH,HZ])
CC=np.array([0,0,-R])
P=dict(globe_px=520,globe_cy=500,dist_R=10.,cam_lon=126.,cam_lat=17.,sun=(224.,10.),dive=7.0,win_dist=2.6,win_fov=34.)
la,lo=np.radians(LAT),np.radians(LON)
eX=np.array([-np.sin(lo),np.cos(lo),0]);eZ=np.array([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)]);eY=np.cross(eZ,eX)
def ll(lon,lat):
    a,b=np.radians(lat),np.radians(lon);e=np.array([np.cos(a)*np.cos(b),np.cos(a)*np.sin(b),np.sin(a)]);return np.array([e@eX,e@eY,e@eZ])
N=lambda v:v/np.linalg.norm(v)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def fov1():return 2*np.degrees(np.arctan(540/(P['globe_px']/2)*np.tan(np.arcsin(1/P['dist_R']))))
def cam_hand(spin=0.):
    d=ll(P['cam_lon']+spin,P['cam_lat']);o=CC+d*R*P['dist_R'];up=ll(0,90);f=N(CC-o);rt=N(np.cross(f,up));u=np.cross(rt,f);off=(540-P['globe_cy'])/540*np.tan(np.radians(fov1()/2));return o,N(f-u*off),u,fov1()
def dive(s):
    """s:0→1 从手里的球到窗前"""
    o0,f0,u0,fv0=cam_hand();d0=np.linalg.norm(o0-W0);d1=P['win_dist']
    L0,L1=np.log(d0),np.log(d1);e=s+.0
    k=ss(0,.16,s)*s if s<.16 else s; tail=.10
    q=s if s<1-tail else 1-tail+(tail)*(1-(1-(s-1+tail)/tail)**2)/2*1.0
    q=q/(1-tail/2); q=q-(.05*(1-s)**6*0)
    if s<.12: q=q*(.5*(s/.12)+.5*(s/.12)**0) if s>0 else 0
    d=np.exp(L0+(L1-L0)*np.clip(q,0,1))
    ld=np.log10(d); el=np.radians(np.interp(ld,[.3,.9,1.6,2.3,3.0,3.6,4.3,5.0,5.8,6.6],[1.0,2.2,6.5,14,26,37,47,60,74,86]))
    az=np.radians(np.interp(ld,[.3,1.5,2.5,3.5,5],[0,1.5,9,16,8]))
    v=np.array([np.sin(az)*np.cos(el),-np.cos(az)*np.cos(el),np.sin(el)])
    far=ss(np.log(1.2e6),np.log(d0),np.log(d));v0=N(o0-W0);v=N(v*(1-far)+v0*far);o=W0+v*d
    aim=ss(np.log(2.2e7),np.log(d0*.98),np.log(d));f=N(N(W0-o)*(1-aim)+f0*aim)
    up=np.array([0,0,1.]);f=N(f+up*np.interp(ld,[1.0,2.0,2.7,3.3,3.9,4.6],[0,.10,.17,.19,.12,0]));up=N(np.array([0,.0,1.])*(1-ss(.4,1.,np.sin(el)))+np.array([0,1.,0])*ss(.4,1.,np.sin(el)));up=N(up*(1-aim)+u0*aim)
    fv=np.interp(ld,[.3,.8,1.6,2.5,5.5,7.2,np.log10(d0)],[P['win_fov'],P['win_fov']+2,46,50,44,30,fv0])
    return o,f,up,fv,d
def kw(o,f,u,fov,**k):
    a=['o=%.9f,%.9f,%.9f'%tuple(o),'f=%.12f,%.12f,%.12f'%tuple(f),'u=%.12f,%.12f,%.12f'%tuple(u),'fov=%.6f'%fov,'sun=%g,%g'%P['sun']]
    for q,v in k.items(): a.append(f'{q}='+(','.join(map(str,v)) if isinstance(v,(tuple,list)) else str(v)))
    return ' '.join(a)
def look(alt): # 随高度变的外观参数
    l=np.log10(max(alt,1));far=ss(5.7,7.3,l)
    return dict(**{'as':1+5*far,'cs':.0035+.006*far,'lk':float(np.interp(l,[4.5,5.5,6.5,7.6],[1.15,1.25,1.7,3.2])),'csl':1.25,'suni':2.7,'cth':.27,'steps':26 if alt<9e4 else 0})
def run(lines,th=2,plate=True):
    fl=D0+'tmp/fr_%d.txt'%os.getpid();open(fl,'w').write('\n'.join(lines)+'\n');pl=D0+'bake/plate.npy'
    subprocess.run([GLOBE,BK.rstrip('/'),str(LAT),str(LON),fl]+([pl] if plate and os.path.exists(pl) else []),check=True,env={**os.environ,'OMP_NUM_THREADS':str(th)})
def bloom(c,amt=.10,sc=1.):
    h=c.shape[0];b=np.zeros_like(c);q=np.minimum(c,40.);w=0
    for i,(r,a) in enumerate([(h*.0035,.42),(h*.012,.28),(h*.04,.18),(h*.11,.12)]):
        f=max(1,int(r/3));s=cv2.resize(q,(max(2,c.shape[1]//f),max(2,h//f)),interpolation=cv2.INTER_AREA);s=cv2.GaussianBlur(s,(0,0),r/f*sc);b+=a*cv2.resize(s,(c.shape[1],h),interpolation=cv2.INTER_LINEAR)
    return c*(1-amt)+b*amt
def film(x,ex=1.):
    x=np.maximum(x*ex,0);lu=x@np.array([.25,.65,.10],x.dtype);  # 亮处往白里走，不死黄
    k=np.clip((lu-1.2)/7,0,1)[...,None]**.8;x=x*(1-.55*k)+lu[...,None]*.55*k
    y=(x*(2.51*x*.6+.03))/(x*.6*(2.43*x+.59)+.14) if False else 1-np.exp(-x*(1+.25*x)/(1+.25*x*.6))
    return np.where(y<=.0031308,12.92*y,1.055*np.maximum(y,1e-6)**(1/2.4)-.055)
def grade(c,ex=1.,bl=.12,vig=.12,sat=1.06,seed=0,grain=.006):
    c=bloom(c.astype(np.float32),bl);h,w=c.shape[:2];y,x=np.mgrid[0:h,0:w].astype(np.float32);r=((x/w-.5)**2+(y/h-.5)**2*.6);c=c*(1-vig*2.2*r)[...,None]
    y=film(c,ex);g=y@np.array([.3,.59,.11],y.dtype);y=g[...,None]+(y-g[...,None])*sat;y+=np.random.default_rng(seed).normal(0,grain,(h,w,1));return (np.clip(y,0,1)*255+.5).astype(np.uint8)
def save(p,rgb):cv2.imwrite(p,rgb[...,::-1])

def backdrop(w,h,warm=0.,cold=0.):
    y,x=np.mgrid[0:h,0:w].astype(np.float32);x=(x/w-.5)*w/h;y=y/h-.5;r=np.sqrt(x*x+(y+.02)**2)
    b=np.array([.0075,.0095,.0165],np.float32)*(1.25-.9*np.clip(r,0,1.1))[...,None]+np.array([.0045,.0075,.0150],np.float32)*(np.exp(-((x+.62)**2+(y+.30)**2)*5))[...,None]+np.array([.0095,.0060,.0032],np.float32)*(np.exp(-((x-.66)**2+(y+.22)**2)*6))[...,None]
    return b+(np.array([.060,.017,.004],np.float32)*warm+np.array([.006,.012,.022],np.float32)*cold)*np.exp(-r*r*9)[...,None]
def dust(w,h,t,n=150,seed=3,col=(1.,.66,.28),amt=1.,cy=.463):
    g=np.random.default_rng(seed);im=np.zeros((h,w,3),np.float32);rr=g.uniform(.30,.95,n)**1.;ph=g.uniform(0,6.283,n)+t*g.uniform(.05,.25,n);yy=g.normal(0,.22,n);z=g.uniform(-1,1,n);br=g.pareto(1.8,n)+.25
    for i in range(n):
        x=w/2+rr[i]*np.cos(ph[i])*h*.72;y=h*cy+(yy[i]+.05*np.sin(ph[i]*2+i))*h;df=abs(np.sin(ph[i]))*.9;s=(.0009+.0042*df*df*(g.random()+.2))*h;q=int(s*3)+2;xi,yi=int(x),int(y)
        if xi-q<0 or yi-q<0 or xi+q+1>w or yi+q+1>h:continue
        Y,X=np.mgrid[yi-q:yi+q+1,xi-q:xi+q+1];d=np.hypot(X-x,Y-y);a=np.clip((s-d)/max(1.,s*.25)+.5,0,1)*min(br[i],5)*.20/(1+(s/h*1000)**1.35*.55);im[yi-q:yi+q+1,xi-q:xi+q+1]+=(a[...,None]*np.array(col)*amt).astype(np.float32)
    return im
def over(a,b):return a[...,:3]+b*(1-np.clip(a[...,3:4],0,1))

def k1comp(globe,hands,kind,t=0.,ex=1.):
    h,w=globe.shape[:2];bg=backdrop(w,h,warm=1. if kind=='magma' else .10,cold=.35 if kind!='magma' else 0)
    d=dust(w,h,t,170,3,(1.,.46,.14) if kind=='magma' else (1.,.74,.42),1.5 if kind=='magma' else .55)
    c=over(hands,bg);c=over(globe,c)+d;return grade(c,ex,bl=.16 if kind=='magma' else .13)
