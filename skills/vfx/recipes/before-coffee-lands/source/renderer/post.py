# 线性 HDR(npy) -> PNG: 辉光 + AgX 电影曲线 + 轻颗粒。命令行: python post.py 入.npy 出.png [曝光档=0.4] [辉光=0.05] [颗粒=0.006] [曲线=中高]
import numpy as np, cv2, numba as nb, os, sys
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from timing import 库; _t={}
@nb.njit(parallel=True,fastmath=True,cache=True)
def _lut(im,T,ex):
    h,w,_=im.shape; o=np.empty_like(im); n=T.shape[0]
    for y in nb.prange(h):
        for x in range(w):
            p=np.empty(3,np.float32); q=np.empty(3,np.int64)
            for c in range(3):
                a=(np.log2(max(im[y,x,c]*ex,1e-7))+12)/19*(n-1); a=min(max(a,0.),n-1.001); q[c]=int(a); p[c]=a-q[c]
            for c in range(3):
                s=0.
                for k in range(8):
                    i,j,l=k&1,k>>1&1,k>>2; s+=T[q[2]+l,q[1]+j,q[0]+i,c]*(p[0] if i else 1-p[0])*(p[1] if j else 1-p[1])*(p[2] if l else 1-p[2])
                o[y,x,c]=s
    return o
def 辉光(im,量):
    if 量<=0: return im
    P=[im]; 
    for i in range(7): P.append(cv2.pyrDown(P[-1]))
    wt=[0,.30,.24,.18,.12,.09,.07,0]; a=np.zeros_like(P[7])
    for i in range(6,0,-1): a=cv2.pyrUp(a,dstsize=(P[i].shape[1],P[i].shape[0]))+P[i]*wt[i]
    return im*(1-量)+cv2.pyrUp(a,dstsize=(im.shape[1],im.shape[0]))*量
def 后期(im,曝光=.4,光=.05,颗粒=.006,曲线='中高',帧号=0):
    if 曲线 not in _t: _t[曲线]=np.load(f'{库}/色调_{曲线}.npy').astype(np.float32)
    im=np.nan_to_num(im.astype(np.float32),nan=0,posinf=6e4); o=_lut(辉光(im,光),_t[曲线],2.**曝光)
    if 颗粒>0: r=np.random.default_rng(1000+帧号); g=cv2.GaussianBlur(r.standard_normal(o.shape[:2],dtype=np.float32),(0,0),.7)*1.8; o=o+(g*颗粒*(.35+o.mean(2)*(1-o.mean(2))*2.6))[...,None]
    return (np.clip(o,0,1)*255+.5).astype(np.uint8)
if __name__=='__main__':
    a=sys.argv; f=lambda i,d:float(a[i]) if len(a)>i else d; cv2.imwrite(a[2],后期(np.load(a[1]),f(3,.4),f(4,.05),f(5,.006),a[6] if len(a)>6 else '中高')[...,::-1])
