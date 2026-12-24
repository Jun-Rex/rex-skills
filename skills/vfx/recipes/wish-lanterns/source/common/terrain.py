"""雪夜山谷：远山先做一张被水冲过的高度图，再按镜头的扇面铺成网格。树、小屋、人影也在这里做。结果存 npz。"""
import sys,os,time,numpy as np
from numba import njit,prange
import paths, shutil
D=paths.山谷+'.tmp'
@njit(cache=True)
def 哈(ix,iy,s):
    h=(ix*374761393+iy*668265263+s*2147483647)&0xffffffff
    h=((h^(h>>13))*1274126177)&0xffffffff
    return ((h^(h>>16))&0xffffff)/16777215.*2-1
@njit(cache=True)
def 噪(x,y,s):
    ix=int(np.floor(x)); iy=int(np.floor(y)); fx=x-ix; fy=y-iy
    def g(i,j):
        a=哈(i,j,s)*np.pi; return np.cos(a)*(x-i)+np.sin(a)*(y-j)
    u=fx*fx*fx*(fx*(6*fx-15)+10); v=fy*fy*fy*(fy*(6*fy-15)+10)
    return 1.45*((g(ix,iy)*(1-u)+g(ix+1,iy)*u)*(1-v)+(g(ix,iy+1)*(1-u)+g(ix+1,iy+1)*u)*v)
@njit(cache=True)
def 叠(x,y,s,n):
    a=.5; r=0.
    for i in range(n): r+=a*噪(x,y,s+i); x=x*2.03+17.1; y=y*2.03-9.3; a*=.5
    return r
@njit(cache=True)
def 脊(x,y,s,n):
    a=.55; r=0.; w=1.
    for i in range(n):
        v=1-abs(噪(x,y,s+i)); v=v*v*w; r+=a*v; w=min(max(v*1.9,0.),1.); x=x*2.07+3.7; y=y*2.07+11.9; a*=.5
    return r
N=1400; X0,X1,Y0,Y1=-4200.,4200.,-200.,8200.
@njit(cache=True)
def 河(y): return 26+0.035*max(y,0)+38*np.sin(y/210.+.4)*min(max(y,0)/160.,1.)
@njit(parallel=True,cache=True)
def 大形():
    h=np.zeros((N,N),np.float32)
    for j in prange(N):
        y=Y0+(Y1-Y0)*j/(N-1)
        for i in range(N):
            x=X0+(X1-X0)*i/(N-1)
            dx=x+60*叠(x/700.,y/700.,5,3); c=.10*max(y,0)*0-0.02*y
            半=95+.11*max(y,0)                       # 谷底半宽
            e=max(abs(dx-c)-半,0.)
            墙=250*(1-np.exp(-e/620.))                 # 两边的山往上抬
            尾=250*(1/(1+np.exp(-(y-4300)/420.)))      # 谷的尽头
            m=脊(x/1300.+3.1,y/1300.+7.7,40,7)
            r=(墙*(.35+1.05*m)+尾*(.25+.95*m))
            r+= 22*(叠(x/160.,y/160.,70,4)+.35)*min(e/120.,1.)
            h[j,i]=r*min(max(y-20,0.)/260.,1.)
    return h
@njit(cache=True)
def 冲(h,滴,步,种):
    np.random.seed(种); n=h.shape[0]; 格=(X1-X0)/(n-1)
    for k in range(滴):
        x=np.random.random()*(n-3)+1; y=np.random.random()*(n-3)+1; dx=dy=0.; v=1.; w=1.; s=0.
        for t in range(步):
            i=int(x); j=int(y); u=x-i; q=y-j
            a,b,c,d=h[j,i],h[j,i+1],h[j+1,i],h[j+1,i+1]
            gx=(b-a)*(1-q)+(d-c)*q; gy=(c-a)*(1-u)+(d-b)*u; z=a*(1-u)*(1-q)+b*u*(1-q)+c*(1-u)*q+d*u*q
            dx=dx*.3-gx*.7; dy=dy*.3-gy*.7; l=np.hypot(dx,dy)
            if l<1e-6: break
            dx/=l; dy/=l; x+=dx; y+=dy
            if x<1 or y<1 or x>n-3 or y>n-3: break
            i2=int(x); j2=int(y); u2=x-i2; q2=y-j2
            z2=h[j2,i2]*(1-u2)*(1-q2)+h[j2,i2+1]*u2*(1-q2)+h[j2+1,i2]*(1-u2)*q2+h[j2+1,i2+1]*u2*q2
            dz=z2-z; cap=max(-dz/格,.01)*v*w*6
            if s>cap or dz>0:
                m=min(dz,s) if dz>0 else (s-cap)*.25; s-=m; e=m
            else:
                m=min((cap-s)*.35,-dz); s+=m; e=-m
            h[j,i]+=e*(1-u)*(1-q); h[j,i+1]+=e*u*(1-q); h[j+1,i]+=e*(1-u)*q; h[j+1,i+1]+=e*u*q
            v=np.sqrt(max(v*v-dz/格*2,0.05)); w*=.985
    return h
@njit(cache=True)
def 岸线(x): return -2.5+5*叠(x/34.,.3,90,3)*min(abs(x)/14.,1.)-.0011*x*x
@njit(cache=True)
def 高(x,y,dem):
    n=dem.shape[0]
    a=(x-X0)/(X1-X0)*(n-1); b=(y-Y0)/(Y1-Y0)*(n-1); a=min(max(a,1.),n-3.); b=min(max(b,1.),n-3.)
    i=int(a); j=int(b); u=a-i; v=b-j; r=0.                 # 双三次
    for q in range(4):
        wq=(-.5*v**3+v*v-.5*v, 1.5*v**3-2.5*v*v+1, -1.5*v**3+2*v*v+.5*v, .5*v**3-.5*v*v)[q]
        for p in range(4):
            wp=(-.5*u**3+u*u-.5*u, 1.5*u**3-2.5*u*u+1, -1.5*u**3+2*u*u+.5*u, .5*u**3-.5*u*u)[p]
            r+=wq*wp*dem[j-1+q,i-1+p]
    d=y-岸线(x)                                            # 离水多远
    if d<0: 底=-1.2*(1-np.exp(d/1.5))-.02
    else:
        底=.62*(1-np.exp(-d/.9))+.075*min(d,46.)+.012*d+min(d/12.,1.)*(.8*叠(x/19.,y/19.,20,3)+.16*叠(x/3.1,y/3.1,31,3))
        # 岸边那个人站的地方压平一点
        g=np.exp(-(x*x+(y-.8)**2)/9.); 底=底*(1-g)+.72*g
    远=min(max((y-300)/900.,0.),1.)
    r+=远*(9*叠(x/45.,y/45.,120,4))                        # 远山上的碎棱
    z=底+r
    if False:                                              # 一条河往谷里去
        o=abs(x-河(y)); wd=5+.004*y
        k=min(max((o-wd)/(4+.01*y),0.),1.); k=k*k*(3-2*k); q0=min(max((y-260)/260.,0.),1.); k=max(k,q0*q0*(3-2*q0)); z=z*k+(-.9)*(1-k)
    return z
@njit(parallel=True,cache=True)
def 铺(xs,ys,dem):
    o=np.empty(xs.shape,np.float32); f=o.ravel(); a=xs.ravel(); b=ys.ravel()
    for i in prange(a.size): f[i]=高(a[i],b[i],dem)
    return o
def 树(种,细=1):
    """压着雪的冷杉：一层层往下垂的枝，每枝一片鼓起来的厚片，枝上再出小枝"""
    r=np.random.default_rng(种); V=[];F=[]
    层=20 if 细 else 8
    def 枝(p,方,长,宽,垂,厚,段):
        n=len(V); 侧=np.array([-方[1],方[0],0])
        for i in range(段+1):
            t=i/段; c=p+方*长*t*(1-.12*t)+np.array([0,0,-垂*长*t**1.6+.06*长*np.sin(t*3.1)])
            w=宽*np.sin(np.pi*min(.12+.88*t,.97))**.8*(1-.55*t)*(1+.25*r.normal())
            h=厚*(1-.7*t)*(1+.3*r.normal())
            V.extend([c-侧*w-np.array([0,0,.5*h]),c+np.array([0,0,h]),c+侧*w-np.array([0,0,.5*h]),c-np.array([0,0,.6*h])])
        for i in range(段):
            for k in range(4): a=n+i*4+k; b=n+i*4+(k+1)%4; F.append((a,b,b+4,a+4))
    for k in range(层):
        z=.10+.88*(k/(层-1))**.92; R=.235*(1-z)**.8+.012; m=(10 if 细 else 6) if z<.8 else 6
        a0=r.random()*6.28
        for j in range(m):
            a=a0+j*6.283/m+r.normal()*.18; L=R*(1+.22*r.normal()); 方=np.array([np.cos(a),np.sin(a),0])
            p=np.array([0,0,z+.012*r.normal()]); 垂=.42+.25*(1-z)+.12*r.normal()
            枝(p,方,L,L*.17,垂,.011+.05*L,5 if 细 else 2)
            if 细:
                for q in range(6):
                    t=.28+.6*q/5; 向=1 if q%2 else -1; b=a+向*(.75+.2*r.normal())
                    c=p+方*L*t*(1-.12*t)+np.array([0,0,-垂*L*t**1.6+.06*L*np.sin(t*3.1)])
                    枝(c,np.array([np.cos(b),np.sin(b),0]),L*.42*(1-.5*t),L*.07,垂*1.2,.006+.02*L,2)
    枝(np.array([0,0,.93]),np.array([.02,0,0]),.3,.008,-3.2,.01,2)
    n=len(V)                                               # 树干
    for z,rr in ((-.03,.016),(1.0,.002)):
        for j in range(6): V.append(np.array([rr*np.cos(j*1.047),rr*np.sin(j*1.047),z]))
    for j in range(6): F.append((n+j,n+(j+1)%6,n+6+(j+1)%6,n+6+j))
    return np.array(V,np.float32),np.array(F,np.int32)
def 种树(dem):
    r=np.random.default_rng(7); 出=[]
    def 撒(n,y0,y1,幅,近):
        y=y0+(y1-y0)*r.random(n)**.8; x=(r.random(n)*2-1)*(幅*(y+170)+10)
        for a,b in zip(x,y):
            d=b-岸线(a)
            if d<3: continue
            密=叠(a/70.,b/70.,200,3)+.5
            谷=abs(a-河(b))
            if 谷<(9+.02*b): continue
            if 近:
                # 岸边正中留空，两侧成丛
                if abs(a)<13+max(0,(40-b))*.15 and b<60: continue
                if 密<.60+.10*np.exp(-b/60): continue
            else:
                坡=max(abs(a)-60-.07*b,0)/140.
                if r.random()>min(max((密-.36)*2.2+坡*.5,0),1): continue
            z=高(a,b,dem)
            if z>250+60*叠(a/90.,b/90.,230,2): continue
            s=(5+6.5*r.random()**1.4) if 近 else (7+7*r.random())
            出.append((a,b,z-.1,s,r.random()*6.28,r.integers(0,5)))
    撒(2600,2,150,.72,True); 撒(16000,110,900,.75,False); 撒(42000,800,3000,.72,False)
    return np.array(出,np.float32)
if __name__=='__main__':
    shutil.rmtree(D,ignore_errors=True); os.makedirs(D)          # 先写到旁边，全写完再改名
    t=time.time(); dem=大形(); dem=冲(dem,700000,70,3); print('山',round(time.time()-t,1),dem.max())
    # 扇面网格，顶点在远景机位后面，越远格子越大，屏幕上疏密一样
    m,n=2100,1150; th=np.radians(np.linspace(-37,37,m)); rr=np.exp(np.linspace(np.log(135),np.log(7600),n))
    xs=np.sin(th)[None]*rr[:,None]; ys=np.cos(th)[None]*rr[:,None]-170
    zs=铺(xs,ys,dem); print('铺',round(time.time()-t,1),zs.min(),zs.max())
    # 近景：灯脚下那一小块雪，另铺细的
    q=700; a=np.linspace(-9,9,q); b=np.linspace(-6,22,q); xn,yn=np.meshgrid(a,b); zn=铺(xn,yn,dem)
    tr=种树(dem); print('树',len(tr),round(time.time()-t,1))
    np.savez(D+'/地形.npz',xs=xs.astype('f4'),ys=ys.astype('f4'),zs=zs,xn=xn.astype('f4'),yn=yn.astype('f4'),zn=zn,树=tr)
    for i in range(5): v,f=树(11+i,1); np.savez(D+f'/树{i}.npz',v=v,f=f)
    for i in range(3): v,f=树(51+i,0); np.savez(D+f'/远树{i}.npz',v=v,f=f)
    os.rename(D,paths.山谷); print(len(v),len(f),'完',round(time.time()-t,1))
