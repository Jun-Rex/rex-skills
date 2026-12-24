"""摆台：物体表、脸部参数、字模、后期。"""
import numpy as np, os, json, sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import rt, figure as X
import cv2
D=os.environ['BW_HOME']+'/data'
# 物体表每行 72 格。0-11 位置矩阵，12-14 本色，15 肚里灯强度，16-18 灯色，19 粗糙，20 材质(0软胶 1哑光 2发光屏)，21 网格号，22 字号(或贴图号)，
# 23 灯芯起点高，24 漆面，25 高光，26 透光，27 灯芯光；48-50 字色，51 字自发光，52 字半高(字宽是高的两倍)，53 字中心高，54 灯高，55 灯窗强，56/57 灯窗半宽半高，58 柔光边，59 胶厚(越大光越收在肚子里)
格=72
灯,糙,材质,网格,字,芯起,漆,高光,透,芯光=15,19,20,21,22,23,24,25,26,27
脸={k:28+i for i,k in enumerate(['视x','视y','上皮','下皮','眼大','皮斜','嘴弯','嘴开','腮红','瞳','泪','眼光','眼距','眼高','眼径','眼白','嘴宽','嘴高','嘴圆','眼底'])}
脸.update(眉浓=60,眉高=61,眉斜=62,眉弯=63,眉差=64)
蜜=(1.,.56,.17)
def 物(n,网格_=0,材质_=0,色=(.5,.5,.6),糙_=.36,漆_=.10,高光_=1.,透_=.85):
    O=np.zeros((n,格),np.float32);O[:,0]=O[:,5]=O[:,10]=1;O[:,12:15]=色;O[:,16:19]=蜜;O[:,19]=糙_;O[:,20]=材质_;O[:,21]=网格_;O[:,22]=-1;O[:,24]=漆_;O[:,25]=高光_;O[:,26]=透_;O[:,58]=.8;O[:,59]=1.;return O
def 摆(O,pos,yaw=0,s=1.):
    c,q=np.cos(yaw)*s,np.sin(yaw)*s;O[:,0]=c;O[:,1]=-q;O[:,4]=q;O[:,5]=c;O[:,2]=O[:,6]=O[:,8]=O[:,9]=0;O[:,10]=s;O[:,[3,7,11]]=pos;return O
def 装(O,型,ids=None,表情=None):
    """按体型把脸、字、灯窗、灯芯的位置填好。表情: 列名→数或数组"""
    d=X.体型[型];t=dict(眼大=1,瞳=1,眼光=1,眼白=1,嘴宽=1,眉浓=.85,眼底=.5,嘴弯=.5,腮红=.45,眼距=d['眼距'],眼高=d['眼高'],眼径=d['眼径']);t.update(表情 or {})
    for k,v in t.items():
        if k in 脸: O[:,脸[k]]=v
    O[:,52]=d['半高'];O[:,53]=d['字高'];O[:,54]=d['灯高'];O[:,55]=.85;O[:,56],O[:,57]=d['窗'];O[:,48:51]=(.030,.022,.055);O[:,芯起]=d['顶'][0][2]+.04 if len(d['顶'])>2 else 9.
    if d.get('环'): O[:,芯起]=d['环'][0]-.10
    if ids is not None: O[:,字]=ids
    return O
_v=None
def 词表():
    global _v
    if _v is None:_v=json.load(open(f'{D}/vocab.json'))
    return _v
def 号(s): return 词表().index(s)
def 载字模(): rt.glyph_lo(np.load(f'{D}/glyph_lo.npy',mmap_mode='r'));rt.glyph_hi(np.load(f'{D}/glyph_hi.npy',mmap_mode='r'),np.load(f'{D}/glyph_map.npy'))
def 平板(s,z=0): P=np.array([[-s,-s,z],[s,-s,z],[s,s,z],[-s,s,z]],float);return rt.mesh(P,np.tile([0,0,1.],(4,1)),P,[[0,1,2],[0,2,3]])
# ---- 后期：线性光 → 溢光 → 胶片曲线 → 颗粒 ----
def 溢光(x,强=.12,阈=1.0,层=5):
    h,w=x.shape[:2];k=h/1080;b=np.minimum(np.maximum(x-阈,0),12);out=np.zeros_like(x);c=b
    for i in range(层): c=cv2.pyrDown(c) if min(c.shape[:2])>8 else c;g=cv2.GaussianBlur(c,(0,0),2.2*max(k,.5));out+=cv2.resize(g,(w,h),interpolation=cv2.INTER_CUBIC)*(1/层)
    return x+out*强*层
def 曲线(x,曝光=1.,暗角=.25,颗粒=.012,种=0,饱和=1.05,暗部=(0,0,0)):
    h,w=x.shape[:2];x=np.maximum(x,0)*曝光
    if 暗角: yy,xx=np.mgrid[0:h,0:w].astype(np.float32);r=((xx/w-.5)**2+((yy/h-.5)*.7)**2)/.33;x=x*(1-暗角*np.clip(r,0,1)[...,None])
    l=x@np.array([.2126,.7152,.0722],np.float32);x=l[...,None]+(x-l[...,None])*饱和
    m=x.max(-1,keepdims=True);x=x+(np.maximum(m-1.2,0)*.18)+np.array(暗部,np.float32)
    x=np.maximum(x,0);y=np.clip((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0,1)**(1/2.2)
    if 颗粒: g=np.random.default_rng(种).normal(0,1,(h,w)).astype(np.float32);g=cv2.GaussianBlur(g,(0,0),.7)*1.6;y=y+(g*颗粒)[...,None]*(1-.6*y)
    return np.clip(y,0,1)
def 存(y,f): cv2.imwrite(f,(y[...,::-1]*255+.5).astype(np.uint8))
