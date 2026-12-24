# 合成。comp.py 帧 起 止 [缩小到几倍 隔几帧]：出 合/f0000.png；comp.py 透 起 止：透明底；comp.py 光 起 止：照在手上的光
from camera import *;from timeline import *
import subprocess as sp
def _ez(x):x=float(np.clip(x,0,1));return x*x*x*(x*(6*x-15)+10)
exec(''.join(l for l in open(SRC+'hand_frames.py').read().split('\n__')[0].splitlines(True) if l.startswith(('def ez','def close','def size','def hole'))));import math
exec('def heatcol'+open(SRC+'hand_frames.py').read().split('def heatcol')[1].split('\ndef ball')[0])
CX,CY=960,500;SC=1.
def ld(p):
    x=np.load(p).astype(np.float32);x=np.nan_to_num(x,nan=0,posinf=50,neginf=0)
    w=int(1920*SC);return cv2.resize(x,(w,int(1080*SC)),interpolation=cv2.INTER_AREA) if x.shape[1]!=w else x
def L(d,f):return ld(D0+f'{d}/f{f:04d}.npy')
def aff(im,k,cx,cy,x,y):
    """以 (cx,cy) 为中心放大 k 倍，挪到 (x,y)。坐标按 1920×1080"""
    M=np.float32([[k,0,(x-cx*k)*SC],[0,k,(y-cy*k)*SC]]);return cv2.warpAffine(im,M,(im.shape[1],im.shape[0]),flags=cv2.INTER_LINEAR if k>.999 else cv2.INTER_AREA,borderMode=cv2.BORDER_CONSTANT,borderValue=0)
def core(f,w,h):
    """掌心那团发光的尘：绕着竖轴转，手一搓就收紧。返回(前半,后半)两层加光"""
    a=1-ss(MAGMA[0]+8,MAGMA[1]+4,f) if f<300 else _ez((f-782)/20)
    if a<=0:return None
    g=np.random.default_rng(11);n=5200;t=f/24 if f<300 else (f-END)/24
    r0=g.random(n)**.55*1.15;th=g.uniform(0,6.283,n);ph=np.arccos(g.uniform(-1,1,n));k=ss(10,46,f) if f<300 else 0
    sz=size(f) if f<300 else size(803);turn=(1.0*t+ (2.6*max(0,f-24)/24 if f<300 else 0))*(1.5/(.35+r0));r=r0*(1.12-.22*k)*(1+.05*np.sin(t*2+th*3));r=r*(1-k)+(.86+.16*g.random(n))*k
    x=r*np.sin(ph)*np.cos(th+turn);z=r*np.sin(ph)*np.sin(th+turn);y=r*np.cos(ph)*(1-.25*(1-k))+.05*np.sin(t*1.7+th*2);px=(CX+x*260*sz*1.0)*w/1920;py=(CY+y*260*sz)*w/1920
    br=(.35+g.pareto(1.7,n)).clip(0,7)*(.75+.25*np.sin(t*7+th*9))*a;out=[]
    col=np.stack([np.ones(n),.50+.22*g.random(n),.14+.22*g.random(n)],1)*br[:,None]
    for m in(z<0,z>=0):
        im=np.zeros((h,w,3),np.float32);X,Y=px[m],py[m];xi,yi=np.floor(X).astype(int),np.floor(Y).astype(int);fx,fy=(X-xi),(Y-yi);ok=(xi>0)&(yi>0)&(xi<w-2)&(yi<h-2)
        for dx,dy,q in((0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),(0,1,(1-fx)*fy),(1,1,fx*fy)):np.add.at(im,(yi[ok]+dy,xi[ok]+dx),(col[m]*q[:,None])[ok].astype(np.float32))
        s=w/1920;im=cv2.GaussianBlur(im,(0,0),1.0*s+.35)*5.0*s*s+cv2.GaussianBlur(im,(0,0),5*s)*9*s*s+cv2.resize(cv2.GaussianBlur(cv2.resize(im,(w//4,h//4),interpolation=cv2.INTER_AREA),(0,0),7*s),(w,h),interpolation=cv2.INTER_CUBIC).clip(0)*26*s*s;out.append(im*.62)
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32);rr=np.hypot(xx*1920/w-CX,yy*1920/w-CY)/(260*sz);gl=np.exp(-(rr*1.55)**2)[...,None]*np.array([1.05,.46,.12],np.float32)*(a*(.85+.10*math.sin(f*.9)));out[1]+=gl*.55;out[0]+=gl*.30
    return out
def spark(f,w,h):
    """那扇还亮着的窗：退远了也看得见的一点暖光"""
    if f<BACK[0]+8:return 0
    if f<BACK[1]:d=dcam(s_back(f))[4]
    else:d=D_0
    k=ss(2.2,3.6,np.log10(d))
    if k<=0:return 0
    x,y=proj(f,W0);z=size(f)*hole(f) if f>=CLOSE[0] else 1;x,y=CX+(x-CX)*z if f>=CLOSE[0] else x,CY+(y-CY)*z if f>=CLOSE[0] else y;yy,xx=np.mgrid[0:h,0:w].astype(np.float32);xx=xx*1920/w-x;yy=yy*1920/w-y;r=np.hypot(xx,yy);tw=1+.10*math.sin(f*.55);g=1+2.2*_ez((f-770)/22)
    s=9.*np.exp(-(r/(2.3*g))**2)+1.1*np.exp(-r/(7*g))+.16*np.exp(-r/(26*g))+.35*(np.exp(-np.abs(yy)/1.1-np.abs(xx)/(17*g))+np.exp(-np.abs(xx)/1.1-np.abs(yy)/(17*g)));return (s*k*tw)[...,None]*np.array([1.,.66,.27],np.float32)
def globe_layer(f):
    g=L('球',f)
    if f<=DIVE[0] or f>=CLOSE[0]:
        z=size(f)*hole(f)
        if z<.999:g=aff(g,z,CX,CY,CX,CY)
        if f>=CLOSE[0]:g=g*(1-_ez((f-788)/12))
    return g
def hold(f):return min(f,END-1)
def handframe(f):
    """掌心段：背景、手、球、尘。f 可以超过末帧（结尾留白）"""
    ff=hold(f);w,h=int(1920*SC),int(1080*SC);dive=DIVE[0]<ff<ROOM[0];back=BACK[0]<=ff<BACK[1];z=zoom(ff) if dive or back else 1.
    g=globe_layer(ff);hc=heatcol(ff if not back else 760);lum1=(hc[0]+hc[1])/2;warm=float(np.clip((lum1[0]-lum1[2])/6,0,1));cold=float(np.clip(lum1[2]/2.2,0,.45))
    bk=1-ss(1.,3.2,z);bg=backdrop(w,h,warm,cold)*bk
    if z>7:return g[...,:3]+0*bg
    x,y=(CX,CY) if z==1 else proj(ff,CC);H=L('手',ff if not(dive or back) else (204 if dive else 760))
    if z!=1:H=aff(H,z,CX,CY,x,y);bg=bg+0
    dd=dust(w,h,(f if f<300 else f-END)/24,150,3,(1.,.66,.30),.75+1.2*warm)
    if z!=1:dd=aff(dd,z,CX,CY,x,y)*bk
    co=core(ff if f<END else f-END if f-END<24 else 23-0*(f),w,h) if f<END else core_tail(f,w,h);c=bg
    if co is not None:c=c+co[1]
    if ff>=0 and f<END or g[...,3].max()>0:c=over(g,c)
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32);rr=np.hypot(xx*1920/w-x,yy*1920/w-y)/(260*z*size(ff)*hole(ff));out=np.clip((rr-.997)*120,0,1)[...,None]
    hh=H.copy()
    if f>=END:hh[...,:3]*=1+.05*math.sin((f-END)/24*2.4)
    c=over(hh,c)+g[...,:3]*out*H[...,3:4]*.55
    if co is not None:c=c+co[0]
    return c+dd
def core_tail(f,w,h):
    # 结尾留白：光团接着慢慢转，亮度轻轻呼吸
    global _tl
    o=core(END-1,w,h);g=1+.06*math.sin((f-END+1)/24*2.4);a=(f-END+1)*.35;M=np.float32(cv2.getRotationMatrix2D((CX*SC,CY*SC),a,1));return [cv2.warpAffine(q,M,(w,h))*g for q in o]
_tl=None
def expo(f):
    if f<DIVE[0]:return 1.18
    return 1.18
def comp(f):
    if f<ROOM[0] or f>=BACK[0]:
        c=zblur(handframe(f),f)
        if f>=BACK[0] and f<END:c=c+spark(f,c.shape[1],c.shape[0])*(1-_ez((f-790)/12))
        bl=.13+.03*float(np.clip((heatcol(hold(f))[0][0]-3)/6,0,1)) if f<ROOM[0] else .13
    elif SKY[0]<=f<SKY[1]:
        c=L('天',f)[...,:3];c=over(L('前',f),c);bl=.12
    else:c=L('屋',f)[...,:3];bl=.12
    return c,bl
def zblur(c,f,sh=.13):
    """冲刺时的运动模糊：按镜头真实的推进速度，绕目标点缩放，快门 0.13，进了城就关掉，远近不同不能一起糊"""
    if not(DIVE[0]+4<f<ROOM[0]-1 or BACK[0]+1<f<BACK[1]-1):return c
    s=s_dive if f<ROOM[0] else s_back
    def st(q):o,fd,u,fv,d=dcam(s(q),None if f<ROOM[0] else CAMF);fd=N(fd);rt=N(np.cross(fd,u));up=np.cross(rt,fd);v=W0-o;z=v@fd;t=np.tan(np.radians(fv/2));return np.array([W/2+v@rt/z/t*540,540-v@up/z/t*540]),1/(d*t)
    sh*=float(ss(3e4,3e5,dcam(s(f))[4]))
    if sh<.004:return c
    p0,k0=st(f);p1,k1=st(f+sh/2)
    if abs(k1/k0-1)*960<.6 and np.hypot(*(p1-p0))<.6:return c
    n=int(np.clip(abs(k1/k0-1)*2*1100*SC/1.1+np.hypot(*(p1-p0))*2*SC/1.1+2,5,96));o=np.zeros_like(c) # 每层只挪一个像素左右，拖影才连得上，不会拖成一排点
    for i in range(n):p,k=st(f+(i/(n-1)-.5)*sh);r=k/k0;M=np.float32([[r,0,(p[0]-p0[0]*r)*SC],[0,r,(p[1]-p0[1]*r)*SC]]);o+=cv2.warpAffine(c.astype(np.float32),M,(c.shape[1],c.shape[0]),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return o/n
def alpha_png(f):
    g=globe_layer(f);w,h=g.shape[1],g.shape[0];co=core(f,w,h);c=g[...,:3].copy();a=g[...,3]
    if co is not None:c=c+co[0]+co[1]*(1-a[...,None])
    if f>=BACK[0]:c=c+spark(f,w,h)*(1-_ez((f-790)/12))
    b=bloom(c,.14);b=np.maximum(b,0);y=np.clip(film(b,1.18),0,1);yy,xx=np.mgrid[0:h,0:w].astype(np.float32);ed=np.clip(np.minimum(np.minimum(xx,w-1-xx),np.minimum(yy,h-1-yy))/(150*w/1920),0,1);ed=ed*ed*(3-2*ed);ed=np.maximum(ed,np.clip(a,0,1));y=y*ed[...,None];a=np.maximum(np.clip(a,0,1),y.max(-1));a[a<.004]=0;st=np.where(a[...,None]>0,y/np.maximum(a[...,None],1e-4),0);return (np.dstack([st,a])*65535+.5).clip(0,65535).astype(np.uint16)
def light(f):
    w,h=1920,1080;l,r=heatcol(f);z=size(f);y,x=np.mgrid[0:h,0:w].astype(np.float32);x=(x-CX)/(260*z);y=(y-CY)/(260*z);rr=np.sqrt(x*x+y*y);k=np.clip(x/3.4+.5,0,1)[...,None];k=k*k*(3-2*k);E=1/(1+(rr/1.15)**2.6)*np.exp(-np.maximum(rr-2.2,0)*.9);c=(l*(1-k)+r*k)*E[...,None]*.55
    return (np.clip(film(c.astype(np.float32),1.),0,1)*255+.5).astype(np.uint8)
def main():
    global SC
    a=sys.argv;m=a[1];cv2.setNumThreads(1);x,y=int(a[2]),int(a[3]);SC=float(a[4]) if len(a)>4 else 1.;st=int(a[5]) if len(a)>5 else 1;dr=a[6] if len(a)>6 else {'帧':'合','透':'透','光':'光'}[m];os.makedirs(D0+dr,exist_ok=True);lost=0
    for f in range(x,y,st):
        o=D0+f'{dr}/f{f:04d}.png'
        if os.path.exists(o):continue
        try:
            if m=='帧':c,bl=comp(f);im=grade(c,expo(f),bl=bl,seed=f)[...,::-1]
            elif m=='透':im=alpha_png(f)[...,[2,1,0,3]]
            else:im=light(f)[...,::-1]
        except FileNotFoundError as e:print('缺',f,e,flush=True);lost=1;continue
        cv2.imwrite(o[:-4]+'.tmp.png',im,[cv2.IMWRITE_PNG_COMPRESSION,1]);os.replace(o[:-4]+'.tmp.png',o)
    if lost:sys.exit(1)
if __name__=='__main__':main()
