# 造房间。用法: python room.py 输出目录   写出 场景.json 和 npy
import numpy as np, json, os, sys, math
O=sys.argv[1]; os.makedirs(O,exist_ok=True)
材=[]; 面=[]; 铺=[]; 网=[]; 光=[]
def mat(n,c,r=.6,**k): 材.append({'名':n,'颜色':list(c),'粗糙':r,**k})
def mi(n): return [m['名'] for m in 材].index(n)
def quad(o,u,v,m,tx=.02,名=None):
    o,u,v=map(lambda a:np.array(a,float),(o,u,v)); w=max(1,round(np.linalg.norm(u)/tx)); h=max(1,round(np.linalg.norm(v)/tx)); 面.append([*o,*u,*v,mi(m),w,h])
    if 名: 铺.append({'名':名,'面片':len(面)-1})
def box(c,d,m,tx=.02,faces='xXyYzZ',topm=None,顶名=None,toptx=None):
    c=np.array(c,float); d=np.array(d,float); a=c-d/2; b=c+d/2; X,Y,Z=np.diag(d)
    F={'y':((a[0],a[1],a[2]),X,Z),'Y':((b[0],b[1],a[2]),-X,Z),'x':((a[0],b[1],a[2]),-Y,Z),'X':((b[0],a[1],a[2]),Y,Z),'Z':((a[0],a[1],b[2]),X,Y),'z':((a[0],b[1],a[2]),X,-Y)}
    for f in faces: quad(*F[f],(topm if f=='Z' and topm else m),(toptx if f=='Z' and toptx else tx),顶名 if f=='Z' else None)
def mesh(名,V,F,N,m):
    np.save(f'{O}/{名}_v.npy',np.asarray(V,np.float32)); np.save(f'{O}/{名}_f.npy',np.asarray(F,np.int32)); e={'顶点':f'{名}_v.npy','面':f'{名}_f.npy','材质':m}
    if N is not None: np.save(f'{O}/{名}_n.npy',np.asarray(N,np.float32)); e['法线']=f'{名}_n.npy'
    网.append(e)
def rect(名,c,n,w,h,L,up=(0,0,1),**k):
    n=np.array(n,float); n/=np.linalg.norm(n); r=np.cross(up,n); r/=np.linalg.norm(r); u=np.cross(n,r); c=np.array(c,float)  # u x v = n
    光.append({'名':名,'形':'矩形','原点':list(c-r*w/2-u*h/2),'边u':list(r*w),'边v':list(u*h),'辐射':list(L),**k})
rng=np.random.default_rng(5)
def 木纹(名,色,seed,n=1024):
    r=np.random.default_rng(seed); y,x=np.mgrid[0:n,0:n]/n; f=np.zeros((n,n))
    for k in range(1,60):
        a=int(r.integers(1,4)); b=int(r.integers(8,150)); f+=np.sin(2*np.pi*(a*x*r.integers(0,2)+b*y)+r.uniform(0,6.28)+1.6*np.sin(2*np.pi*(x*int(r.integers(1,4)))+r.uniform(0,6.28)))/b**.45
    f=f/f.std(); g=np.exp(.33*f)[...,None]*np.array(色); q=np.ones((n,n,4),np.float16); q[...,:3]=np.clip(g,0,.9); np.save(f'{O}/{名}.npy',q)
木纹('木纹',(.085,.041,.019),1); 木纹('地纹',(.055,.030,.016),2)
mat('木',(.09,.045,.022),.33,贴图='木纹.npy',贴图尺度=1.6); mat('墙',(.15,.16,.19),.8); mat('黑',(.02,.02,.022),.4); mat('地板',(.06,.035,.02),.3,贴图='地纹.npy',贴图尺度=.9); mat('瓷',(.75,.74,.7),.15); mat('缝',(.012,.008,.005),.6)
书色=[(.20,.05,.035),(.05,.09,.15),(.22,.17,.10),(.04,.10,.075),(.28,.25,.20),(.10,.06,.12)]
for i,c in enumerate(书色): mat(f'书{i}',c,.7)
quad((-1.9,-2.6,0),(3.8,0,0),(0,3.65,0),'地板',.03,'地板'); quad((-1.9,1.05,0),(3.8,0,0),(0,0,2.5),'墙',.03,'后墙'); quad((-1.9,-2.6,0),(0,3.65,0),(0,0,2.5),'墙',.03,'左墙'); quad((1.9,1.05,0),(0,-3.65,0),(0,0,2.5),'墙',.03,'右墙'); quad((1.9,-2.6,0),(-3.8,0,0),(0,0,2.5),'墙',.04); quad((-1.9,1.05,2.5),(3.8,0,0),(0,-3.65,0),'墙',.04,'天花板')
for k in range(1,24): box((-1.9+k*.16,-.775,.0006),(.003,3.64,.0012),'缝',.06,'Z')
box((0,.35,.7325),(1.6,.7,.035),'木',.0125,顶名='桌面',toptx=.006)
for x in(-.74,.74):
    for y in(.06,.64): box((x,y,.36),(.05,.05,.71),'木',.02,'xXyY')
box((0,.345,1.04),(.62,.02,.36),'黑',.01); box((0,.38,.84),(.05,.03,.2),'黑',.01,'xXyY'); box((0,.38,.757),(.22,.16,.012),'黑',.006,'xXyYZ')
box((-.10,.15,.757),(.36,.12,.012),'黑',.01,'xXyYZ')
for r in range(4):
    for c in range(13): box((-.10-.162+c*.027,.108+r*.028,.766),(.023,.023,.007),'黑',.012,'xXyYZ')
# 后墙两层搁板和书，右边一摞
for z in(1.62,1.98):
    box((-1.05,.95,z),(1.1,.2,.024),'木',.025); x=-1.57
    while x<-.56:
        w=rng.uniform(.018,.045); h=rng.uniform(.17,.27); 
        if rng.random()<.86: box((x+w/2,.96,z+.012+h/2),(w-.002,.15,h),f'书{rng.integers(0,6)}',.03,'xXyZ')
        x+=w
box((.62,.50,.775),(.24,.17,.03),'书1',.02,'xXyYZ'); box((.63,.50,.802),(.21,.16,.024),'书2',.02,'xXyYZ'); box((.61,.51,.827),(.22,.15,.026),'书0',.02,'xXyYZ')
# 窗框
for y in(-.1,-.5,-.9): box((1.875,y,1.45),(.03,.03,1.13),'黑',.03,'xyY')
for z in(.89,1.45,2.01): box((1.875,-.5,z),(.03,.83,.03),'黑',.03,'xzZ')
光.append({'名':'屏幕','形':'矩形','原点':[-.3,.33,.87],'边u':[.6,0,0],'边v':[0,0,.34],'贴图':True,'分格':[6,4]})
def aim(p,t): return np.array(t,float)-np.array(p,float)
A=lambda e,s,c:[e/(math.pi*s*s)*x for x in c]
rect('屏补',(0,.31,1.04),aim((0,.31,1.04),(0,-1,.8)),.34,.34,A(3.2,.34,(.55,.75,1)),相机可见=False); rect('顶逆',(.5,.9,2.2),aim((.5,.9,2.2),(0,-.15,.6)),.5,.5,A(6,.5,(.75,.85,1)),相机可见=False,次级可见=False)
rect('背光',(-.03,.93,.33),(0,-1,0),1.7,.62,(.62,.74,.95),相机可见=False,柔边=True)
rect('地面光',(-.75,-1.25,2.42),aim((-.75,-1.25,2.42),(0,-.28,0)),.55,.55,A(26,.55,(.78,.88,1)),相机可见=False)
光.append({'名':'暖灯','形':'球','心':[-1.45,.55,1.25],'半径':.09,'辐射':[34,34*.52,34*.2]}); box((-1.45,.55,.58),(.022,.022,1.16),'黑',.03,'xXyY'); 光.append({'名':'夜窗','形':'矩形','原点':[1.885,-.1,.9],'边u':[0,-.8,0],'边v':[0,0,1.1],'辐射':[.10*1.6,.22*1.6,.55*1.6],'双面':True})
np.save(f'{O}/面片.npy',np.array(面,np.float32)); json.dump({'材质':材,'面片':'面片.npy','铺开面':铺,'静态网格':网,'发光体':光},open(f'{O}/场景.json','w',encoding='utf-8'),ensure_ascii=False,indent=1); print(O,'面片',len(面),'光照点',int(sum(f[10]*f[11] for f in 面)))
