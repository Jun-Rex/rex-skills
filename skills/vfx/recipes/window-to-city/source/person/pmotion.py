"""骨头和动作：120 帧一圈。静止网格 + 权重 → 每帧的顶点，三角面不变，所以能给运动模糊。"""
import numpy as np, math
from pshape import *; from pbody import *
def quat(R):
    m=np.asarray(R); t=np.trace(m)
    if t>0: s=math.sqrt(t+1)*2; q=[s/4,(m[2,1]-m[1,2])/s,(m[0,2]-m[2,0])/s,(m[1,0]-m[0,1])/s]
    else:
        i=int(np.argmax(np.diag(m))); j,k=(i+1)%3,(i+2)%3; s=math.sqrt(max(1+m[i,i]-m[j,j]-m[k,k],1e-9))*2; q=[(m[k,j]-m[j,k])/s,0,0,0]; q[1+i]=s/4; q[1+j]=(m[j,i]+m[i,j])/s; q[1+k]=(m[k,i]+m[i,k])/s
    return np.array(q)
def skin(v,n,W,T):
    """对偶四元数蒙皮，关节弯得狠也不塌。T 每根骨头 (R,t)：p→R p+t"""
    qr=np.stack([quat(R) for R,_ in T]); ref=qr[0]; sg=np.where(qr@ref<0,-1,1)[:,None]; qr=qr*sg; t=np.array([t for _,t in T]); w,x,y,z=qr.T; tx,ty,tz=t.T
    qd=.5*np.stack([-tx*x-ty*y-tz*z,tx*w+ty*z-tz*y,-tx*z+ty*w+tz*x,tx*y-ty*x+tz*w],1); a=W@qr.astype(f4); b=W@qd.astype(f4); l=1/np.linalg.norm(a,axis=1,keepdims=True); a=a*l; b=b*l
    w0,v0=a[:,:1],a[:,1:]; tr=2*(w0*b[:,1:]-b[:,:1]*v0+np.cross(v0,b[:,1:])); rot=lambda p: p+2*np.cross(v0,np.cross(v0,p)+w0*p); return rot(v)+tr,rot(n)
ss=lambda x: (lambda t:t*t*t*(t*(6*t-15)+10))(np.clip(x,0,1))
def bodyw(v,arm):
    """身体权重：0 骨盆 1 胸 2 左上臂 3 左前臂 4 右上臂 5 右前臂"""
    W=np.zeros((len(v),6)); cap=lambda a,b,r: (lambda t: np.linalg.norm(v-a-(b-a)*t[:,None],axis=1)-r)(np.clip((v-a)@(b-a)/((b-a)@(b-a)),0,1)); el=lambda c,r: (lambda q,q2: q*(q-1)/np.maximum(q2,1e-6))(np.linalg.norm((v-c)/r,axis=1),np.linalg.norm((v-c)/np.square(r),axis=1))
    tor_=np.minimum(np.minimum(el(np.array([0,-.040,-.60]),np.array([.205,.160,.23])),el(np.array([0,-.018,-.43]),np.array([.215,.150,.16]))),np.minimum(cap(np.array([-.15,.018,-.335]),np.array([.15,.018,-.335]),.090),el(np.array([0,-.12,-.32]),np.array([.16,.09,.14]))))
    left=np.ones(len(v)); DA={k:np.minimum(cap(arm[k][0],arm[k][1],.080),cap(arm[k][1],arm[k][2],.062)) for k in (-1,1)}
    for sd,k in ((-1,2),(1,4)):
        S,E,X=arm[sd]; u=nrm(E-S); fw=nrm(X-E); da=np.minimum(cap(S,E,.080),cap(E,X,.062)); a=ss((tor_-da+.030)/.060); a=a*ss(((v-S)@u+.045)/.100); fore=cap(E,X,.062)<cap(S,E,.080)-.02; a=np.where(fore&(v[:,0]*sd>-.02),np.maximum(a,ss((tor_-da+.02)/.03)),a); a=a*ss((DA[-sd]-DA[sd])/.03+.5); bis=nrm(u+fw); e=ss(((v-E)@bis+.052)/.104); W[:,k]=a*(1-e); W[:,k+1]=a*e; left=left-a
    left=np.clip(left,0,1); c=ss((v[:,2]+.86)/.34); W[:,0]=left*(1-c); W[:,1]=left*c; W/=W.sum(1,keepdims=True); return W.astype(f4)

# ── 关键姿势 ──
P=120
def key(f,ks,ch=None):
    """循环的关键帧。ks [(帧,值)...]，两帧之间慢起慢停。值相同就是停住"""
    f=f%P; ks=sorted(ks,key=lambda k:k[0]); T=[k[0] for k in ks]; V=[np.asarray(k[1],float) for k in ks]; T=[T[-1]-P]+T+[T[0]+P]; V=[V[-1]]+V+[V[0]]
    for a,b,x,y in zip(T,T[1:],V,V[1:]):
        if a<=f<b: return x+(y-x)*float(ss(np.array((f-a)/(b-a))))
    return V[-1]
sn=lambda f,n,ph=0: math.sin(2*math.pi*(n*f/P+ph))
FP=lambda i,m,r,l: np.radians([i,m,r,l])
def pose(name):
    g=dict(f=RESTP['f'],sp=np.zeros(4),t=RESTP['t'],to=np.zeros(2))
    if name=='type': g=dict(f=FP([26,40,20],[29,42,22],[29,42,22],[25,40,20]),sp=np.radians([-1,0,1,2.]),t=np.radians([4,12,10]),to=np.radians([6,-6]))
    if name=='air': g=dict(f=FP([20,26,14],[26,32,18],[31,36,20],[34,38,22]),sp=np.zeros(4),t=np.radians([4,14,12]),to=np.radians([6,0]))
    if name=='push': g=dict(f=FP([14,20,10],[30,48,24],[52,66,36],[60,70,40]),sp=np.radians([0,0,0,-3.]),t=np.radians([10,22,18]),to=np.radians([20,-4]))
    if name=='chin': g=dict(f=FP([20,34,22],[26,42,26],[33,50,30],[40,56,32]),sp=np.radians([2,1,-1,-3.]),t=np.radians([2,14,12]),to=np.radians([4,-10]))
    return np.concatenate([g['f'].ravel(),g['sp'],g['t'],g['to']])
def unpose(a): return dict(f=a[:12].reshape(4,3),sp=a[12:16],t=a[16:19],to=a[19:21])
def hframe(fw,up): fw=nrm(fw); x=nrm(np.cross(fw,up)); return np.stack([x,fw,np.cross(x,fw)],1)       # 手的 +Y 指向 fw，手背朝 up
HP=np.array([0,.040,-.185])         # 脖根，头绕着它转
HC=np.array([0,.082,.030])          # 颅心放哪
KEYZ=-.508                          # 键盘面高度
