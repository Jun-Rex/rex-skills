"""后期：天空、空气透视、景深、辉光、调色、颗粒。全 numpy/opencv，线性空间。"""
import numpy as np, cv2, math
def fbm(h,w,seed,sx,sy,oct=5):
    r=np.random.default_rng(seed); o=np.zeros((h,w),np.float32); a=1.
    for i in range(oct):
        n=r.random((max(2,int(sy*2**i))+3,max(2,int(sx*2**i))+3)).astype(np.float32); o+=a*cv2.resize(n,(w,h),interpolation=cv2.INTER_CUBIC); a*=.5
    return (o-o.min())/(o.max()-o.min())
def ramp(t,stops):
    p=[s[0] for s in stops]; c=np.array([s[1] for s in stops],np.float32); return np.stack([np.interp(t,p,c[:,i]) for i in range(3)],-1).astype(np.float32)
def sstep(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def dof(img,coc,maxr,layers=6):
    """按模糊半径分层，亮点成光斑。coc: 每像素半径(px)，前后景都行。"""
    big=img.shape[0]>800; e=max(3,int(round(maxr/11*3))|1) if big else 3; hard=coc.astype(np.float32); sg=1.5 if big else .8
    coc=cv2.GaussianBlur(cv2.erode(hard,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(e+2,e+2)) if big else np.ones((e,e),np.uint8)),(0,0),sg)   # 轮廓留住抗锯齿
    # 前后景交界的锯齿：只在深度跳变那一圈轻轻抹平
    k3=np.ones((3,3),np.uint8); jump=cv2.dilate(hard,k3)-cv2.erode(hard,k3); ring=np.clip(cv2.GaussianBlur((jump>maxr*.25).astype(np.float32),(0,0),1.)*1.3,0,1)[...,None]
    img=img*(1-ring)+cv2.GaussianBlur(np.minimum(img,4.),(0,0),1.05 if big else .6)*ring; out=img.copy()
    for i in range(1,layers+1):
        r=maxr*i/layers; k=int(math.ceil(r))*2+1; y,x=np.mgrid[-(k//2):k//2+1,-(k//2):k//2+1]; ker=np.clip(r+.5-np.sqrt(x*x+y*y),0,1).astype(np.float32); ker/=ker.sum()
        lo=maxr*(i-1)/layers; m=np.clip((coc-lo*.6)/(r-lo*.6+1e-6),0,1).astype(np.float32); m0=(coc>=lo*.55).astype(np.float32)
        num=cv2.filter2D(img*m0[...,None],-1,ker,borderType=cv2.BORDER_REPLICATE); den=cv2.filter2D(m0,-1,ker,borderType=cv2.BORDER_REPLICATE)
        a=sstep(lo,r,coc)[...,None] if i>1 else sstep(0,r,coc)[...,None]; out=out*(1-a)+a*num/np.maximum(den,1e-3)[...,None]
    return out
def bloom(img,th=1.,amt=.35,s=1.):
    b=np.maximum(img-th,0); b=b*np.minimum(1,6/(b.max(-1,keepdims=True)+1e-6)*1.) ; o=0
    for sg,w in ((4,.5),(14,.3),(45,.2)):
        q=max(1,int(sg*s/4)); d=cv2.resize(b,(img.shape[1]//q,img.shape[0]//q),interpolation=cv2.INTER_AREA); o=o+w*cv2.resize(cv2.GaussianBlur(d,(0,0),sg*s/q),(img.shape[1],img.shape[0]))
    return img+o*amt*np.array([1.05,.92,.78],np.float32)*3
# 下面这条曲线是 Krzysztof Narkowicz 的 ACES 近似（2016，作者写明可以按 CC0 或 MIT 用）：https://knarkowicz.wordpress.com/2016/01/06/aces-filmic-tone-mapping-curve/
def tone(x,exp=1.,sat=1.1,lift=(.012,.010,.022)):
    x=np.maximum(x*exp,0); y=(x*(2.51*x+.03))/(x*(2.43*x+.59)+.14); y=np.clip(y,0,1); l=(y*[.2126,.7152,.0722]).sum(-1,keepdims=True); y=np.clip(l+(y-l)*sat,0,1); y=y*(1-np.array(lift))+np.array(lift); return np.where(y<=.0031308,12.92*y,1.055*y**(1/2.4)-.055)
def finish(y,seed=0,vig=.38,grain=.008):
    h,w=y.shape[:2]; Y,X=np.mgrid[0:h,0:w]; r=np.sqrt(((X-w/2)/(w/2))**2*.8+((Y-h/2)/(h/2))**2*.55); y=y*(1-vig*sstep(.45,1.35,r))[...,None]
    n=np.random.default_rng(seed).normal(0,1,(h,w)).astype(np.float32); n=cv2.GaussianBlur(n,(0,0),.7*h/1080+.2); n/=n.std(); return (np.clip(y+n[...,None]*grain*(.4+.6*(1-y)),0,1)*255+.5).astype(np.uint8)
def motes(img,seed,n,col,amt,rmax=6.):
    h,w=img.shape[:2]; r=np.random.default_rng(seed); o=np.zeros((h,w),np.float32)
    for _ in range(n): x,y=r.uniform(0,w),r.uniform(0,h); q=r.uniform(.6,rmax)*h/1080; cv2.circle(o,(int(x*8),int(y*8)),int(q*8),float(r.uniform(.2,1)/(q+1)**.8),-1,cv2.LINE_AA,3)
    return img+cv2.GaussianBlur(o,(0,0),1.2*h/1080)[...,None]*np.array(col,np.float32)*amt
def 辉(im, th=1., amt=.32, s=1.):
    """按亮度取光晕，不按单个通道取，暗细线贴着亮天时才不会染红。"""
    l = im @ np.array([.3, .55, .15], np.float32); b = im * (np.maximum(l - th, 0) / np.maximum(l, 1e-3))[..., None]; b = b * np.minimum(1, 6 / (b.max(-1, keepdims=True) + 1e-6)); o = 0; h, w = l.shape
    for sg, a in ((4, .5), (14, .3), (45, .2)):
        q = max(1, int(sg * s / 4)); d = cv2.resize(b.astype(np.float32), (w // q, h // q), interpolation=cv2.INTER_AREA); o = o + a * cv2.resize(cv2.GaussianBlur(d, (0, 0), sg * s / q), (w, h))
    return im + o * amt * np.array([1.05, .92, .78], np.float32) * 3
