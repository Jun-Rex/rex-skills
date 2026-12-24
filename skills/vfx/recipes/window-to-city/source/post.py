"""后期：曝光、辉光、胶片曲线、调色、暗角、颗粒。输入渲染器给的线性图，输出 0..1 的 sRGB。只由画面和帧号决定。"""
import numpy as np, cv2
f4=np.float32
def _blur(im,s):
    """大半径的高斯：先缩小再糊再放大，快而且没有方块"""
    if s<3: return cv2.GaussianBlur(im,(0,0),s)
    k=max(1,int(s/2.5)); h,w=im.shape[:2]; W,H=max(2,w//k),max(2,h//k); a=cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA); a=cv2.GaussianBlur(a,(0,0),s*W/w,borderType=cv2.BORDER_REPLICATE); return cv2.resize(a,(w,h),interpolation=cv2.INTER_CUBIC)
def film(x):
    """肩部长、脚部略压的胶片曲线（ACES 近似，公式来自 Krzysztof Narkowicz，CC0），逐通道，高光往白走"""
    return np.clip((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0,1)
def grade(o,f=288,ev=1.0,W=None,expo=1.9,bloom=1.0,grain=1.0):
    rgb=o['rgb'].astype(f4); gl=o['glow'].astype(f4); h,w=rgb.shape[:2]; k=w/1920
    c=rgb+gl
    # 辉光：小半径的亮边、中半径的光团、大半径的空气感
    hi=np.minimum(c,14.); hi=hi*np.clip((hi.max(2,keepdims=True)-.35)/.8,0,1)
    b=_blur(hi,2.6*k)*.16+_blur(hi,9*k)*.085+_blur(hi,30*k)*.05+_blur(hi,110*k)*.032
    c=c*.94+b*bloom
    c=c*expo*ev
    # 高光压一压，留住窗里的东西和颜色
    l=c.max(2,keepdims=True); t=1.15; l2=np.where(l>t,t+(l-t)/(1+(l-t)*.42),l); c=c*(l2/np.maximum(l,1e-6))
    c=film(c*.72)
    # 调色：暗部偏靛蓝，亮部暖
    y=(c@np.array([.2126,.7152,.0722],f4))[...,None]; sh=np.clip(1-y*3.2,0,1)**2; c=c*(1-sh*np.array([.10,.03,-.10],f4)); c=c+sh*np.array([.0025,.0045,.0105],f4); c=y+(c-y)*1.10
    c=np.clip(c,0,1)**(1/2.2)
    c=c+(c-_blur(c,1.1*max(k,.5)))*.35       # 轻轻锐一下
    yy,xx=np.mgrid[0:h,0:w].astype(f4); r=np.hypot((xx/w-.5)*1.0,(yy/h-.52)*.86); c=c*(1-.42*np.clip(r-.26,0,1)**1.35*1.9)[...,None]
    if grain>0:
        g=np.random.default_rng(1000+int(f)%120).normal(0,1,(h,w)).astype(f4); g=cv2.GaussianBlur(g,(0,0),.75)*1.7; yy=c.mean(2); c=c+(g*(.0085*grain)*(1-.55*yy))[...,None]
    return np.clip(c,0,1)
def save(p,c): cv2.imwrite(p,(np.clip(c,0,1)*255+.5).astype(np.uint8)[...,::-1])
