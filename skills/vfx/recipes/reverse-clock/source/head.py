"""主角的头：脸是几刀切出来的硬块面，头发是一束束硬刃，黑框方眼镜。头的局部坐标 x右 y前 z上，原点在两耳之间。"""
import sys,os
import numpy as np, numba as nb
from mo import *
@nb.njit(fastmath=True,inline='always')
def smin(a,b,k):
    h=max(k-abs(a-b),0.)/k; return min(a,b)-h*h*k*.25
@nb.njit(fastmath=True,inline='always')
def smax(a,b,k): return -smin(-a,-b,k)
@nb.njit(fastmath=True,inline='always')
def ell(x,y,z,a,b,c):
    k0=np.sqrt((x/a)**2+(y/b)**2+(z/c)**2); k1=np.sqrt((x/a**2)**2+(y/b**2)**2+(z/c**2)**2); return k0*(k0-1)/(k1+1e-9)
@nb.njit(fastmath=True,inline='always')
def pl(x,y,z,nx,ny,nz,px,py,pz): # 过点 p、法线 n 的半空间
    l=1/np.sqrt(nx*nx+ny*ny+nz*nz); return ((x-px)*nx+(y-py)*ny+(z-pz)*nz)*l
@nb.njit(fastmath=True,parallel=False)
def head_sdf(X,Y,Z,grit):
    out=np.empty((len(X),len(Y),len(Z)),np.float32)
    for i in range(len(X)):
        xs=X[i]; x=abs(xs)
        for j in range(len(Y)):
            y=Y[j]
            for k in range(len(Z)):
                z=Z[k]
                sk=ell(x,y+.014,z-.040,.072,.094,.078)
                # 脸的主块
                f=pl(x,y,z,0,1,.10,0,.080,-.02)                 # 正面
                f=smax(f,pl(x,y,z,.66,.74,-.10,.043,.074,-.01),.010) # 颧骨外侧斜面
                f=smax(f,pl(x,y,z,1,.16,-.22,.0655,0,0),.012)    # 侧面
                f=smax(f,pl(x,y,z,.84,.30,-.44,.0500,.040,-.052),.012)  # 腮到下巴收
                f=smax(f,pl(x,y,z,.45,.75,-.42,.030,.0735,-.072),.008)  # 嘴角外的面
                f=smax(f,pl(x,y,z,0,-.42,-.90,0,.074,-.110),.006)       # 下颌底
                f=smax(f,pl(x,y,z,.25,.1,-.95,.0,.07,-.1115),.005)       # 下巴底
                f=smax(f,pl(x,y,z,0,-1,0,0,-.03,0),.02)
                f=smax(f,z-.075,.02)
                d=smin(sk,f,.016)
                # 下巴尖块
                c=max(max(pl(x,y,z,0,1,.18,0,.0875,-.095),pl(x,y,z,.9,.45,0,.0165,.080,-.095)),max(pl(x,y,z,0,-.3,-.95,0,.08,-.1125),max(pl(x,y,z,0,.55,.83,0,.082,-.081),.05-y)))
                d=smin(d,c,.010)
                # 眉骨
                b=max(max(pl(x,y,z,.22,1,.10,0,.0935,.030),pl(x,y,z,0,.25,1,0,.09,.043)),max(pl(x,y,z,-.10,-.15,-1,0,.09,.0235),x-.056))
                d=smin(d,max(b,-(y-.03)),.007)
                # 眼窝
                e=ell(x-.031,y-.094,z-.006,.024,.020,.0165); d=smax(d,-e,.007)
                # 颧下凹
                e=ell(x-.066,y-.070,z+.052,.020,.030,.030); d=smax(d,-e,.016)
                # 鼻
                n=pl(x,y,z,0,.90,.44,0,.0985,.0); n=max(n,pl(x,y,z,.86,.46,.22,.0052,.0985,.0))
                n=max(n,pl(x,y,z,0,.20,-1,0,.108,-.0345)); n=max(n,pl(x,y,z,0,-1,0,0,.06,0)); n=max(n,z-.034); n=max(n,pl(x,y,z,1,.15,.05,.0165,.085,-.03))
                d=smin(d,n,.0045)
                # 嘴：上唇一片、唇缝、下唇一片
                u=max(max(pl(x,y,z,.35,1,.35,0,.0895,-.0625),z+.0535),max(max(-(z+.0665),x-.024),.05-y)); d=smin(d,u,.006)
                l=max(max(pl(x,y,z,.40,1,-.35,0,.0875,-.0725),z+.0685),max(max(-(z+.0785),x-.018),.05-y)); d=smin(d,l,.006)
                mz=-.0672-.10*x-1.8*x*x+.035*xs
                g=max(max(abs(z-mz)-.0011,x-.0265),.074-y); d=max(d,-g)
                # 咬牙：把嘴咧开露出一排牙
                if grit>0:
                    m=max(max(abs(z+.0665)-.0085*grit*(1-(x/.031)**2),x-.030),.0795-y); d=smax(d,-m,.002)
                    t=max(max(abs(z+.0665)-.010,x-.029),y-(.0838-7*x*x)); gap=max(abs(((x+.00375)%.0075)-.00375)-.0004,.081-9*x*x-y); gap2=max(abs(z+.0665)-.0005,.081-9*x*x-y)
                    t=max(t,max(-gap,-gap2)); d=min(d,t)
                # 耳朵
                a=ell(x-.0745,y+.012,z-.004,.0095,.0185,.0315); a=smax(a,-ell(x-.086,y+.009,z-.006,.0085,.0115,.021),.003); d=smin(d,a,.004)
                # 脖子
                q=np.sqrt(x*x+(y+.022+.18*(z+.06))**2)-(.046+.05*max(0.,-(z+.13))); q=max(q,z+.05); d=smin(d,q,.010)
                out[i,j,k]=d
    return out
def head_mesh(res=.0011,grit=0):
    from skimage.measure import marching_cubes
    X=np.arange(-.092,.092,res);Y=np.arange(-.125,.125,res);Z=np.arange(-.20,.13,res)
    d=head_sdf(X,Y,Z,float(grit)); v,f,_,_=marching_cubes(d,0.,spacing=(res,)*3); return v+[X[0],Y[0],Z[0]],f[:,::-1]
# ---- 一束头发：弯的硬刃，菱形截面 ----
def lock(p,d,L,w,bend=(0,0,0),side=None,th=.42,n=9,tip=1.35,twist=0):
    p=np.array(p,float);d=norm(d);bend=np.array(bend,float); s=np.linspace(0,1,n); pts=[p];dd=d.copy()
    for i in range(1,n): dd=norm(dd+bend/(n-1)); pts.append(pts[-1]+dd*L/(n-1))
    pts=np.array(pts); T=np.gradient(pts,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]
    side=np.cross(d,[0,0,1.]) if side is None else np.array(side,float); V=[]
    if np.linalg.norm(side)<1e-3: side=np.array([1.,0,0])
    prof=np.clip((1-s**tip),0,1)*(.62+.38*np.sin(np.pi*np.clip(s*1.6+.15,0,1)))*1.12
    for i in range(n):
        x=norm(side-T[i]*(side@T[i])); y=np.cross(T[i],x); a=twist*s[i]; x,y=x*np.cos(a)+y*np.sin(a),y*np.cos(a)-x*np.sin(a); q=w*prof[i]*.5+.0002
        V+=[pts[i]+x*q,pts[i]+y*q*th*1.25+x*q*.12,pts[i]-x*q,pts[i]-y*q*th*.6]
    F=[]
    for i in range(n-1):
        for j in range(4): a=4*i+j;b=4*i+(j+1)%4; F+=[(a,b,b+4),(a,b+4,a+4)]
    F+=[(0,2,1),(0,3,2)]; return np.array(V),np.array(F)
def skull(az,el,off=0.): # az 0=正前 右为正；el 仰角
    c=np.array([0,-.014,.040]);r=np.array([.072,.094,.078])+off
    n=np.array([np.sin(az)*np.cos(el),np.cos(az)*np.cos(el),np.sin(el)]); return c+n*r,norm(n/r)
def hair_mesh(seed=4,wind=(0,0,0)):
    R=np.random.default_rng(seed);P=[];D=np.radians;wind=np.array(wind,float)
    def add(az,el,L,w,flow,lift=.35,bend=None,j=.10,th=.6,tip=2.2,off=-.006):
        p,n=skull(D(az),D(el),off); fl=norm(flow); fl=norm(fl-n*(fl@n)); d=norm(fl+n*lift+R.normal(0,j,3)); b=np.array(bend if bend is not None else -n*.5)+wind
        P.append(lock(p,d,L*R.uniform(.93,1.07),w,b+R.normal(0,.12,3),side=np.cross(n,d),th=th,tip=tip,twist=R.uniform(-.3,.3)))
    # 底层：贴头皮的大片，把头包黑、垫出体积
    for el in(72,50,28,6,-12):
        for az in np.arange(0,360,360/max(6,int(11*np.cos(D(el))))):
            a=(az+el*1.7+180)%360-180
            if abs(a)<64 and el<45: continue
            if abs(a)<98 and el<14: continue
            if el<0 and abs(a)<120: continue
            n=skull(D(a),D(el))[1]; add(a,el,.074,.092,(n[0]*.7+.15,n[1]*.7-.2,-.75),.30,None,.06,.75,1.8)
    # 头顶：大块往上往后翻的发束，三层，前高后低，整体偏一侧
    for az,el,L,w,fl,li,b in[
        (-30,58,.082,.062,(-.55,.55,.5),1.0,(-.3,0,-.7)),(2,60,.098,.066,(.15,.55,.8),1.25,(.5,-.3,-.5)),(30,58,.092,.064,(.75,.35,.6),1.05,(.4,-.2,-.6)),
        (-62,56,.080,.060,(-.95,.1,.35),.85,(-.1,-.2,-.9)),(66,54,.084,.060,(1,-.05,.35),.85,(0,-.3,-.8)),
        (-20,78,.092,.064,(-.45,.1,1),1.5,(-.5,-.3,-.4)),(35,80,.100,.066,(.5,-.1,1),1.5,(.6,-.4,-.4)),(-80,74,.086,.062,(-.8,-.3,.6),1.2,(-.3,-.3,-.7)),(95,74,.088,.062,(.8,-.5,.6),1.15,(.2,-.4,-.7)),
        (175,76,.094,.066,(.05,-1,.7),1.2,(.1,-.4,-.6)),(-130,64,.088,.064,(-.7,-.8,.35),.95,(0,-.2,-.8)),(135,62,.090,.064,(.7,-.8,.35),.95,(0,-.2,-.8)),
        (180,52,.088,.066,(0,-1,.1),.85,(0,.1,-.8)),(-155,40,.080,.060,(-.4,-1,-.2),.75,(0,.1,-.8)),(155,40,.080,.060,(.4,-1,-.2),.75,(0,.1,-.8)),
        # 几根翘起来的
        (12,82,.120,.036,(.25,.25,1),1.8,(.9,-.2,-.5)),(-48,68,.105,.032,(-.7,.35,.8),1.2,(-.5,.2,-.2)),(110,66,.105,.034,(.9,-.6,.7),1.1,(.3,-.3,.1))]:
        add(az,el,L,w,fl,li,b,.05,.62,2.0)
    # 刘海：几大块往一侧扫，尖端压到镜框上沿
    for az,el,L,w,fl,li,b in[
        (-40,44,.074,.050,(-.50,.5,-.7),.55,(.05,-.35,-1.0)),(-22,48,.088,.054,(-.22,.7,-.62),.70,(.10,-.45,-1.25)),(-3,50,.100,.058,(.10,.75,-.60),.75,(.30,-.5,-1.3)),
        (17,50,.098,.058,(.42,.65,-.58),.72,(.35,-.5,-1.2)),(36,46,.084,.054,(.70,.45,-.6),.6,(.15,-.4,-1.1)),(50,42,.080,.046,(.75,.3,-.7),.5,(-.1,-.3,-.9)),
        (-12,56,.094,.040,(-.25,.95,.0),1.0,(-.15,-.3,-1.7)),(9,58,.108,.042,(.35,.95,.1),1.05,(.35,-.2,-1.7))]:
        add(az,el,L,w,fl,li,b,.03,.6,1.9)
    # 两侧
    for s in(-1,1):
        for az,el,L,w,fl,li in[(60,36,.076,.050,(.55,.25,-1),.45),(76,26,.074,.050,(.5,.05,-1),.45),(95,22,.074,.052,(.6,-.3,-1),.55),(116,18,.078,.054,(.6,-.6,-.8),.6),(68,8,.044,.020,(.08,.15,-1),.03)]:
            add(s*az,el,L,w,(fl[0]*s,fl[1],fl[2]),li,(-.35*s,0,-.4),.05,.65,1.9)
    for az in(135,158,180,202,225):
        a=(az+180)%360-180
        add(a,16,.080,.056,(np.sin(D(a))*.6,-.8,-.7),.6,(0,.15,-.5),.08,.65); add(a,-10,.070,.048,(np.sin(D(a))*.6,-.45,-1),.45,(0,-.25,-.1),.08,.6)
    return merge(P)
# ---- 眼镜 ----
def rrect(w,h,c): # 切角方框
    return np.array([(w-c,h),(w,h-c),(w,-h+c*1.6),(w-c*1.6,-h),(-w+c*1.6,-h),(-w,-h+c*1.6),(-w,h-c),(-w+c,h)])
def glasses():
    P=[];Ls=[]; y0=.1035;z0=.0085;tilt=rx(.07)
    for s in(-1,1):
        o=rrect(.0315,.0225,.006);i=rrect(.0252,.0166,.0042);n=len(o);V=[];T=[]
        for y in(.0036,-.0036):
            for q in(o,i): V+=[(a,y,b) for a,b in q]
        for k in range(n):
            j=(k+1)%n; q=lambda a,b,c,d:T.extend([(a,b,c),(a,c,d)])
            q(k,j,n+j,n+k); q(2*n+k,3*n+k,3*n+j,2*n+j); q(k,2*n+k,2*n+j,j); q(n+k,n+j,3*n+j,3*n+k)
        yaw=rz(-s*.10); X=yaw@tilt; off=np.array([s*.0350,y0,z0])
        P.append((np.array(V)@X.T+off,np.array(T)))
        ln=[(a,.0,b) for a,b in rrect(.0256,.0170,.0042)]; Ls.append((np.array(ln+[(0,0,0)])@X.T+off,np.array([(k,(k+1)%n,n) for k in range(n)])))
        P.append(tf(xf((s*.0668,y0-.004,z0+.0125),(.006,.010,.0085)),box()))
        P.append(tube([(s*.0690,y0-.003,z0+.0125),(s*.0745,y0-.03,z0+.0125),(s*.0770,.020,z0+.012),(s*.0775,-.012,z0+.010),(s*.0760,-.030,z0-.008)],.0033,6))
    P.append(tube([(-.0060,y0+.0005,z0+.006),(0,y0+.0025,z0+.0085),(.0060,y0+.0005,z0+.006)],.0034,6))
    return merge(P),merge(Ls)
