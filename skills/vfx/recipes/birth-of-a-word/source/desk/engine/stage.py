"""摆台：物体表、脸部参数、字模、后期。"""
import numpy as np, os, json, sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import rt, figure as X
import cv2
D=os.environ['BW_HOME']+'/data'
# 物体表每行 64 格。0-11 位置矩阵，12-14 本色，15 体内灯强度，16-18 灯色，19 粗糙，20 材质(0软胶 1哑光 2发光屏)，21 网格号，22 字号(或贴图号)，24 漆面，25 高光，26 透光
灯,糙,材质,网格,字,漆,高光,透=15,19,20,21,22,24,25,26
脸={k:28+i for i,k in enumerate(['视x','视y','上皮','下皮','眼大','皮斜','嘴弯','嘴开','腮红','瞳','泪','眼光','眼距','眼高','眼径','眼白'])}
# 48-50 字的颜色，51 字自发光，52 字半高（字宽是它的两倍），53 字中心高
def 物(n,网格_=0,材质_=0,色=(.5,.5,.6),糙_=.35,漆_=.5,高光_=1.,透_=.8):
    O=np.zeros((n,64),np.float32);O[:,0]=O[:,5]=O[:,10]=1;O[:,12:15]=色;O[:,16:19]=(1,.62,.25);O[:,19]=糙_;O[:,20]=材质_;O[:,21]=网格_;O[:,22]=-1;O[:,24]=漆_;O[:,25]=高光_;O[:,26]=透_;return O
def 摆(O,pos,yaw=0,s=1.):
    c,q=np.cos(yaw)*s,np.sin(yaw)*s;O[:,0]=c;O[:,1]=-q;O[:,4]=q;O[:,5]=c;O[:,2]=O[:,6]=O[:,8]=O[:,9]=0;O[:,10]=s;O[:,[3,7,11]]=pos;return O
def 装脸(O,眼距=.17,眼高=.95,眼径=.105,眼白=0,**k):
    for a,b in dict(眼大=1,瞳=1,眼光=1,眼距=眼距,眼高=眼高,眼径=眼径,眼白=眼白,**k).items(): O[:,脸[a]]=b
    return O
def 装字(O,ids,色=(.1,.08,.12),亮=0.,半高=.17,中高=.50):
    O[:,22]=ids;O[:,48:51]=色;O[:,51]=亮;O[:,52]=半高;O[:,53]=中高;return O
_v=None
def 词表():
    global _v
    if _v is None:_v=json.load(open(f'{D}/vocab.json'))
    return _v
def 号(s): return 词表().index(s)
def 载字模(): rt.glyph_lo(np.load(f'{D}/glyph_lo.npy',mmap_mode='r'));rt.glyph_hi(np.load(f'{D}/glyph_hi.npy'),np.load(f'{D}/glyph_map.npy'))
def 大字号(): return np.flatnonzero(np.load(f'{D}/glyph_map.npy')>=0)
def 平板(s,z=0): P=np.array([[-s,-s,z],[s,-s,z],[s,s,z],[-s,s,z]],float);return rt.mesh(P,np.tile([0,0,1.],(4,1)),P,[[0,1,2],[0,2,3]])
# ---- 后期：线性光 → 溢光 → 胶片曲线 → 颗粒 ----
def 溢光(x,强=.12,阈=1.0,层=5):
    h,w=x.shape[:2];b=np.maximum(x-阈,0);b=np.minimum(b,12);out=np.zeros_like(x);c=b
    for i in range(层):
        c=cv2.pyrDown(c) if min(c.shape[:2])>8 else c;g=cv2.GaussianBlur(c,(0,0),2.2);out+=cv2.resize(g,(w,h),interpolation=cv2.INTER_CUBIC)*(1/层)
    return x+out*强*层
def 曲线(x,曝光=1.,暗角=.25,颗粒=.012,种=0,饱和=1.05):
    h,w=x.shape[:2];x=np.maximum(x,0)*曝光
    if 暗角: yy,xx=np.mgrid[0:h,0:w].astype(np.float32);r=((xx/w-.5)**2+((yy/h-.5)*.7)**2)/.33;x=x*(1-暗角*np.clip(r,0,1)[...,None])
    l=x@np.array([.2126,.7152,.0722],np.float32);x=l[...,None]+(x-l[...,None])*饱和
    m=x.max(-1,keepdims=True);x=x+(np.maximum(m-1.2,0)*.18)   # 过亮处往白里走
    x=np.maximum(x,0);y=np.clip((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0,1)**(1/2.2)
    if 颗粒: g=np.random.default_rng(种).normal(0,1,(h,w)).astype(np.float32);g=cv2.GaussianBlur(g,(0,0),.7)*1.6;y=y+(g*颗粒)[...,None]*(1-.6*y)
    return np.clip(y,0,1)
def 存(y,f): cv2.imwrite(f,(y[...,::-1]*255+.5).astype(np.uint8))
