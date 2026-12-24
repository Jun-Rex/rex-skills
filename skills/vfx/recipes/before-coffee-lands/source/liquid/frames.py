# 碰倒段的逐帧网格 + 逐顶点速度。python frames.py 输出目录 体素 帧..   (帧号 0..23, 时刻=(帧-23)/24)
import sys,os,time
from motion import *; from field import *
def cup_mesh(t):
    c,up,bk,_=cup(t); R=np.stack([np.array([1.,0,0]),bk,up],1); return c,R
def vel(m,t,v):
    S,C,Bl,D=m.at(t); P=[];U=[]
    for F,(ag,P0,V) in zip(S,m.sh): k=(F[...,4]>-.002)&(ag+t>0); P.append(F[...,:3][k][::3]); U.append((V+G*np.maximum(ag+t,0)[...,None])[k][::3])
    for d in m.c.chains:
        a=d['age']+t; k=a>.004
        if k.any(): P.append((d['Q']+d['U']*a[:,None]+.5*G*a[:,None]**2)[k]); U.append((d['U']+G*a[:,None])[k])
    for d in m.c.balls+m.c.drops:
        a=d['age']+t
        if a>.004: P.append((d['Q']+d['U']*a+.5*G*a*a).reshape(1,3)); U.append((d['U']+G*a).reshape(1,3))
    # 杯里那部分跟杯子走
    c0,u0,b0,_=cup(t-.004); c1,u1,b1,_=cup(t+.004); q=m.cav[::20]; f=lambda c,u,b:c+q[:,:1]*[1,0,0]+q[:,1:2]*b+q[:,2:]*u; P.append(f(*cup(t)[:3])); U.append((f(c1,u1,b1)-f(c0,u0,b0))/.008)
    P=np.concatenate(P);U=np.concatenate(U); d,i=cKDTree(P).query(v,k=3,workers=2); w=1/(d+3e-4)**2; return (U[i]*w[...,None]).sum(1)/w.sum(1,keepdims=True)
def save(o,v,f,u):       # 面最后写，写完才改成正式名字，中途断掉不会被当成做好了
    for k,a,ty in (('_v',v,'f4'),('_u',u,'f4'),('_f',f,'i4')): np.save(o+k+'.tmp.npy',np.ascontiguousarray(a,ty)); os.replace(o+k+'.tmp.npy',o+k+'.npy')
if __name__=='__main__':
    out=sys.argv[1]; os.makedirs(out,exist_ok=True); vox=float(sys.argv[2]); ks=[k for k in map(int,sys.argv[3:]) if not os.path.exists(f'{out}/翻{k:03d}_f.npy')]
    m=Motion(design()) if ks else None
    for k in ks:
        o=f'{out}/翻{k:03d}'; t=(k-23)/24
        T=time.time(); v,f=m.mesh(t,vox,log=lambda *a:None); save(o,v,f,vel(m,t,v)); print('碰倒',k,len(f),'个面',round(time.time()-T,1),'秒',flush=True)
