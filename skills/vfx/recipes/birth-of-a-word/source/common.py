"""各镜头共用的东西：同一座大厅、主角的老位置、真实可能性换成的亮度、镜头曲线。"""
import os, sys, numpy as np, json
_H=os.path.dirname(os.path.abspath(__file__))
for p in(_H,_H+'/engine',_H+'/shots'):
    if p not in sys.path: sys.path.insert(0,p)
import rt, stage as 台, figure as X, hall as H, scene as S, acting as 演, timeline as T
FPS=24
R,Z,_,_=H.排布()
墙排=15; 心=np.array([0.,R[墙排]+.02,Z[墙排]])   # 主角的老位置：第二层最后一排，背后是矮墙，朝 -y 看台
台心=np.array([0.,0.,.35])                       # 圆台中心，半径 H.台半径
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def 弹(x,k=6.,w=14.): x=np.maximum(x,0);return 1-np.exp(-k*x)*np.cos(w*x)     # x 秒，0→1 带一点过冲
def 线(f,点):
    """关键帧平滑曲线。点=[(帧,值或数组),...]，单调不乱甩"""
    from scipy.interpolate import PchipInterpolator as P
    k=np.array([a for a,_ in 点],float);v=np.array([np.asarray(b,float) for _,b in 点]);return P(k,v,axis=0)(np.clip(f,k[0],k[-1]))
def 混姿(a,b,t):
    """两个动作字典之间过渡"""
    return {k:a.get(k,_d(k))*(1-t)+b.get(k,_d(k))*t for k in set(a)|set(b)}
def _d(k): return 1. if k in('压扁','大小','眼大','瞳','眼光','眼白','嘴宽') else .85 if k=='眉浓' else .5 if k in('眼底','嘴弯') else .45 if k=='腮红' else 0.
def 手(边,外,前,上,肘=0,腕=0): return {边+'手外':外,边+'手前':前,边+'手上':上,边+'肘':肘,边+'腕':腕}
def 真概率():
    """每个字号的真实可能性（第一步）。前 3000 名之外当 0"""
    p=np.zeros(H.总数)
    for i,_,q in json.load(open(_H+'/data/probability.json'))['steps'][0]['top']:
        if i<H.总数: p[i]=q
    return p
def 亮度(p): return (np.clip(p,0,None)/.16)**.42*1.0*(p>3e-5)      # 可能性 → 肚里灯强度，最亮的那个=1
