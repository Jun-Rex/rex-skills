"""街：楼、橱窗、几何白霓虹、行人、伞、车、往天上飞的雨。全是代码搭的。"""
from hero import *
def fan(poly): n=len(poly); return [(0,i,i+1) for i in range(1,n-1)]
def prism(poly,h,axis='z'): # 凸多边形拉伸
    p=np.array(poly,float);n=len(p); V=np.concatenate([np.c_[p,np.zeros(n)],np.c_[p,np.full(n,h)]]); T=[(a,c,b) for a,b,c in fan(p)]+[(n+a,n+b,n+c) for a,b,c in fan(p)]
    for i in range(n): j=(i+1)%n; T+=[(i,j,n+j),(i,n+j,n+i)]
    V=V if axis=='z' else V[:,[2,0,1]]; return V,np.array(T)
# ---- 霓虹：在 xz 平面里画，管子 ----
def neon(kind,r=.035):
    c=lambda R,a0=0,a1=2*np.pi,n=48:[(R*np.cos(a),0,R*np.sin(a)) for a in np.linspace(a0,a1,n)]
    P=[]; t=lambda q,rr=r,cl=False:P.append(tube(q,rr,6,cl))
    if kind=='rings':
        for R in(.95,.70,.45): t(c(R)[:-1],cl=True)
    elif kind=='tri':
        for R in(1.,.62): t([(R*np.cos(a),0,R*np.sin(a)-.1) for a in(np.pi/2,np.pi*7/6,np.pi*11/6)],cl=True)
    elif kind=='bars':
        for i in range(7): t([(-.9+.3*i,0,-1+.12*i),(-.9+.3*i,0,1-.12*i)])
    elif kind=='chev':
        for i in range(5): t([(-.8,0,-1+.42*i),(0,0,-.55+.42*i),(.8,0,-1+.42*i)])
    elif kind=='zig': t([((-.5 if i%2 else .5),0,-1+.25*i) for i in range(9)],r*1.4)
    elif kind=='sq':
        for R in(.9,.6,.3): t([(-R,0,-R),(R,0,-R),(R,0,R),(-R,0,R)],cl=True)
    elif kind=='arc':
        for R in(1,.75,.5,.25): t(c(R,0,np.pi,24))
    elif kind=='diam':
        for R in(1,.6): t([(0,0,-R),(R*.6,0,0),(0,0,R),(-R*.6,0,0)],cl=True)
    elif kind=='half':
        t(c(.9,-np.pi/2,np.pi/2,28)+[(0,0,-.9)]); 
        for i in range(4): t([(-.15-.2*i,0,-.85+.1*i),(-.15-.2*i,0,.85-.1*i)])
    return merge(P)
NEON=('rings','tri','bars','chev','zig','sq','arc','diam','half')
# ---- 伞 ----
def umbrella(n=8,R=.62,h=.24):
    V=[(0,0,h)];T=[];m=7;k=n*6
    for i in range(1,m+1):
        u=i/m
        for j in range(k): a=j/k*2*np.pi; f=abs(((j/6)%1)-.5)*2; rr=R*np.sin(u*np.pi/2*.98)*(1-.045*(1-f)*u*u*(1)); z=h*np.cos(u*np.pi/2*.98)+.035*(1-f)*u**2; V.append((rr*np.cos(a),rr*np.sin(a),z))
    for j in range(k): T.append((0,1+j,1+(j+1)%k))
    for i in range(m-1):
        for j in range(k): a=1+i*k+j;b=1+i*k+(j+1)%k; T+=[(a,a+k,b+k),(a,b+k,b)]
    can=(np.array(V),np.array(T)); st=merge([tube([(0,0,h+.05),(0,0,-.62)],.007,6)]+[tube([(0,0,.02),(R*.62*np.cos(a),R*.62*np.sin(a),h*.72)],.004,4) for a in np.arange(n)*2*np.pi/n]); return merge([can,st])
# ---- 行人：只求剪影和轮廓光站得住 ----
def walker_c(kind,ph,N=32): # 一步一相，存盘
    k='wk%d_%02d'%(kind,ph); v,t=cache(k,lambda:walker(ph/N,kind,kind)[0]); W=cache(k+'w',lambda:(walker(ph/N,kind,kind)[1][None],[[0,0,0]]))[0][0]; return v,t,W
def walker(phase,kind=0,seed=0):
    """phase 0..1 步相；kind 0 长大衣 1 裙摆外套 2 短夹克加帽"""
    P=walk_pose(phase*2*T_STEP,step=.70); y=P.pp[1]
    # 举伞的右手
    S=P.waist+P.Rc@A3(SH,0,.41); W=P.waist+P.Rc@A3(.17,.26,.24); P=Pose(); Q=walk_pose(phase*2*T_STEP,step=.70); arms=[('ik',W,A3(.5,-.3,-1),np.eye(3)),('fk',np.radians(18)*np.cos(2*np.pi*phase),.18,.35,.3)]
    P.shrug=(.01,0); assemble(P,Q.Rp,Q.pp,Q.Rc,Q.Rh,Q.ank,Q.Rf,Q.toe,arms)
    parts=[trousers(P),boots(P),torso(P),sleeves(P)]
    L,fl=[(.62,.45),(.50,.95),(.20,.18)][kind]; hs=np.linspace(0,1,14); C=[];R=[];a=[];b=[]
    for u in hs: C.append(P.waist+P.Rm@A3(0,0,-.01)+A3(0,-.05*u*u,-L*u));R.append(P.Rm);r=1+fl*u;a.append(.165*r*1.0);b.append(.125*r*1.12)
    th=np.arange(72)*2*np.pi/72;U,V=np.meshgrid(hs,th,indexing='ij'); d=.018*U*np.sin(V*9+3*U+seed)+.010*U*np.sin(V*5+seed*2); parts.append(loft(np.array(C),np.array(R),a,b,disp=d,exp=2.1,capa=False,capb=False))
    X=np.c_[P.Rh,P.head]; hd=cache('head_lo',lambda:head_mesh(.004)); parts.append(tf(X,hd))
    if kind==2: parts+= [tf(X@np.vstack([xf((0,-.01,.085),(.235,.265,.10)),[0,0,0,1]]),cyl(20,.5,.42)),tf(X@np.vstack([xf((0,.0,.080),(.37,.42,.012)),[0,0,0,1]]),cyl(24))]
    else:
        e=cyl(16,.5,.5); th2=[skull(a_,b_,.012)[0] for a_ in np.linspace(0,6.28,24,endpoint=False) for b_ in np.linspace(-.2,1.5,8)]
        from scipy.spatial import ConvexHull
        q=np.array(th2); 
        if kind==1: q=np.concatenate([q,[(sx*.075,-.05,-.12) for sx in(-1,1)],[(sx*.07,-.09,-.13) for sx in(-1,1)]])
        q=q[(q[:,1]<.055)|(q[:,2]>.05)]; H=ConvexHull(q); parts.append(tf(X,(q,H.simplices)))
    v,t=merge(parts); o=A3(0,y,0); return (v-o,t),W-o
# ---- 车 ----
def car():
    side=np.array([(-2.25,.42),(-2.28,.78),(-1.55,.93),(-.75,1.38),(.65,1.42),(1.45,.98),(2.15,.90),(2.25,.62),(2.2,.32),(-2.1,.32)]); V=[];n=len(side)
    pr=[]; lay=[(-.88,.0),(-.80,.06),(.80,.06),(.88,.0)]
    for x,g in[(-.90,0.),(-.86,1),(.86,1),(.90,0.)]:
        q=side.copy(); c=q.mean(0); k=1 if g else .955; q=c+(q-c)*k; top=q[:,1]>1.1; xx=np.where(top,x*.78,x); V+=[(a,b,z) for a,(b,z) in zip(xx,q)]
    T=[]; 
    for l in range(3):
        for i in range(n): j=(i+1)%n; a,b=l*n+i,l*n+j; T+=[(a,b,b+n),(a,b+n,a+n)]
    T+=[(0,i+1,i) for i in range(1,n-1)]+[(3*n,3*n+i,3*n+i+1) for i in range(1,n-1)]; body=(np.array(V,float),np.array(T)); wh=[]
    for x in(-.84,.84):
        for y in(-1.42,1.38): wh.append(tf(xf((x-.1,y,.33),(.66,.66,.2),rot=ry(np.pi/2)),cyl(20)))
    lamp=merge([tf(xf((s*.62,2.235,.70),(.36,.05,.13)),box()) for s in(-1,1)]); tail=merge([tf(xf((s*.62,-2.27,.74),(.42,.04,.07)),box()) for s in(-1,1)])
    return merge([body]+wh),lamp,tail
def octa(): # 雨丝：细长的八面体，竖直，长 1
    v=np.array([(.5,0,0),(0,.5,0),(-.5,0,0),(0,-.5,0),(0,0,-.5),(0,0,.5)],float); t=[]
    for i in range(4): j=(i+1)%4; t+=[(i,j,5),(j,i,4)]
    return v,np.array(t)
class Street:
    def __init__(s,S,seed=3,ylen=(-150,30),half=8.0):
        s.S=S; R=s.R=np.random.default_rng(seed); s.half=half
        S.mat('wall',tones=(.0,.0,.07,.62),ths=(.02,.30,.75)); S.mat('wall2',tones=(.0,.0,.05,.45),ths=(.02,.3,.8)); S.mat('trim',tones=(.0,.08,.36,.92),ths=(.02,.20,.50)); S.mat('dark',tones=(0,0,.03,.12),ths=(.05,.3,.7))
        S.mat('glow',EMIT,tones=(0,0,0,1)); S.mat('lit',EMIT,tones=(0,0,0,.93)); S.mat('dim',EMIT,tones=(0,0,0,.20)); S.mat('crowd',tones=(0,0,.10,.95),ths=(.1,.45,.62)); S.mat('carb',tones=(0,.0,.10,.9),ths=(.06,.8,1.6)); S.mat('umb',tones=(0,.0,.12,.95),ths=(.06,.4,.60)); S.mat('umbw',tones=(.10,.32,.7,.95),ths=(.05,.2,.5))
        S.mat('rain',INVERT,ex={4:.75,5:.80,6:.30}); S.mat('ground',WET,tones=(.0,.02,.06,.30),ths=(.06,.30,.8),ex={10:.555,11:.070,12:.0045,13:.80,14:1.0,15:.34,16:0,17:.0,18:.95,19:.07,20:.42,21:0,22:.36})
        s.box=S.mesh(*box()); s.cyl=S.mesh(*cyl(20)); s.oct=S.mesh(*octa()); s.st=[] # 静态实例 (mesh,xf,mat,layer)
        B={k:[] for k in('wall','wall2','trim','dark','lit','dim','glow')}; add=lambda m,c,z,r=None:B[m].append(xf(c,z,r)); s.B=B
        for sd in(1,-1):
            y=ylen[1]
            while y>ylen[0]:
                w=R.uniform(7,13);h=R.choice([13,17,21,26,32,40]);x0=sd*(half+R.choice([0,0,.6,1.2])); d=14; add('wall' if R.random()<.6 else 'wall2',(x0+sd*d/2,y-w/2,h/2),(d,w-.12,h)); s.facade(sd,x0,y,w,h); y-=w
        # 街尽头一排高楼
        for x in np.arange(-70,71,13): 
            if abs(x)<9: continue
            h=R.uniform(25,60); add('wall2',(x,ylen[0]-10,h/2),(12,8,h))
        for sd in(1,-1): add('trim',(sd*(half-2.7),(ylen[0]+ylen[1])/2,.07),(.16,ylen[1]-ylen[0],.16))
    def facade(s,sd,x0,y1,w,h):
        R=s.R;B=s.B;add=lambda m,c,z,r=None:B[m].append(xf(c,z,r)); fh=R.uniform(3.0,3.5); st=R.integers(0,4); g=4.0
        # 底层橱窗：白光大片，黑窗梃
        kind=R.random()
        if kind<.70:
            hh=R.uniform(2.3,2.9); q=R.integers(0,4); add('lit' if R.random()<.7 else 'dim',(x0-sd*.02,y1-w/2,.45+hh/2),(.05,w*.80,hh)); n=R.integers(3,7); W0=y1-w*.1; Wd=w*.8
            for i in range(n+1): add('dark',(x0-sd*.10,W0-Wd*i/n,.45+hh/2),(.14,.09,hh))
            add('dark',(x0-sd*.10,y1-w/2,.45+hh*.70),(.12,Wd,.07))
            if q==0: # 百叶
                for i in range(int(hh/.13)): add('dark',(x0-sd*.07,y1-w/2,.5+i*.13),(.03,Wd,.052))
            elif q==1: # 假人与展台
                for i in range(n): 
                    yy=W0-Wd*(i+.5)/n; add('dark',(x0-sd*.16,yy,.62),(.1,Wd/n*.55,.34)); add('dark',(x0-sd*.16,yy,1.22),(.1,.20,.95)); add('dark',(x0-sd*.16,yy,1.55),(.1,.40,.42)); add('dark',(x0-sd*.16,yy+.02,1.90),(.1,.15,.24))
            elif q==2: # 斜撑
                for i in range(n): add('dark',(x0-sd*.09,W0-Wd*(i+.5)/n,.45+hh/2),(.05,.07,np.hypot(hh,Wd/n)),rx(np.arctan2(Wd/n,hh)*(1 if i%2 else -1)))
            else:
                for j in range(1,5): add('dark',(x0-sd*.08,y1-w/2,.45+hh*j/5),(.08,Wd,.05))
                for i in range(n*3): add('dark',(x0-sd*.08,W0-Wd*i/(n*3),.45+hh/2),(.08,.04,hh))
        else:
            for i in range(int(w/.35)): add('trim',(x0-sd*.04,y1-.2-i*.35,1.6),(.05,.05,2.9))
        add('trim',(x0-sd*.75,y1-w/2,3.55),(1.5,w*.92,.10),None); add('dark',(x0-sd*1.48,y1-w/2,3.35),(.05,w*.92,.42)); add('trim',(x0-sd*.15,y1-w/2,h),(.6,w,.35)); add('trim',(x0-sd*.12,y1-w/2,h-.9),(.35,w,.12))
        nf=int((h-g-1)/fh); nw=max(2,int(w/1.9)); ww=w/nw
        for f in range(nf):
            z=g+fh*(f+.5)
            if st==0: add('trim',(x0-sd*.10,y1-w/2,g+fh*f+.05),(.28,w*.98,.12))
            if st==2 and f%1==0: # 阳台
                add('wall',(x0-sd*.55,y1-w/2,g+fh*f+.05),(1.1,w*.86,.14)); add('trim',(x0-sd*1.06,y1-w/2,g+fh*f+1.05),(.05,w*.86,.06)); 
                for i in range(int(w*.86/.30)): add('dark',(x0-sd*1.06,y1-w*.07-.15-i*.30,g+fh*f+.58),(.03,.03,.9))
            for i in range(nw):
                yy=y1-ww*(i+.5); q=R.random(); m='lit' if q<.085 else 'dim' if q<.17 else 'dark'; wx,hz=(ww*.62,fh*.56) if st!=3 else (ww*.86,fh*.42)
                add(m,(x0-sd*.01,yy,z),(.06,wx,hz)); add('trim',(x0-sd*.09,yy,z-hz/2-.05),(.24,wx+.16,.09)); add('trim',(x0-sd*.07,yy,z+hz/2+.05),(.18,wx+.1,.07)); add('trim',(x0-sd*.05,yy,z),(.08,.05,hz)); 
                if st in(1,3): add('trim',(x0-sd*.05,yy,z+hz*.1),(.08,wx,.05))
                if R.random()<.16: add('trim',(x0-sd*.32,yy+.1,z-hz/2-.38),(.5,.72,.5))
            if st==1: 
                for i in range(nw+1): add('wall',(x0-sd*.16,y1-ww*i,z),(.32,.26,fh))
        if st==3 and h>18: # 外挂铁梯
            yb=y1-w*.5
            for f in range(nf-1):
                z=g+fh*f+.3; add('trim',(x0-sd*.75,yb,z),(1.4,3.6,.06)); add('trim',(x0-sd*1.42,yb,z+.95),(.05,3.6,.05)); add('trim',(x0-sd*1.42,yb,z+.5),(.03,3.6,.03)); a=np.arctan2(fh,2.6)*(1 if f%2 else -1); add('trim',(x0-sd*1.0,yb,z+fh/2),(.5,np.hypot(fh,2.6),.06),rx(a))
                for q in(-1.8,1.8): add('trim',(x0-sd*1.42,yb+q,z+.5),(.05,.05,1.0))
    def signs(s,n=26,yr=(-95,2),seed=8,z=(4.6,15)):
        S=s.S;R=np.random.default_rng(seed); s.nm={k:S.mesh(*neon(k),crease=60) for k in NEON}; out={k:[] for k in NEON}
        for i in range(n):
            sd=1 if i%2 else -1; y=yr[1]+(yr[0]-yr[1])*(i+R.uniform(.2,.8))/n; k=NEON[(i*5+R.integers(0,2))%len(NEON)]; sc=R.uniform(.8,1.5); zz=R.uniform(*z)+ -y*.05; x=sd*(s.half-1.25-R.uniform(0,.8)); out[k].append(xf((x,y,zz),(sc,sc,sc)))
            s.B['dark'].append(xf((x,y-.10,zz),(sc*2.25,.10,sc*2.3))); s.B['dark'].append(xf((sd*(s.half-.3),y-.1,zz+sc*.7),(1.8,.08,.08))); s.B['dark'].append(xf((sd*(s.half-.3),y-.1,zz-sc*.7),(1.8,.08,.08)))
        s.neon=out
    def put(s,lm=WORLD):
        S=s.S
        for k,v in s.B.items():
            if v: S.inst(s.box,np.array(v),k,lmask=lm,layer=7,vis=1 if k in('lit','dim') else 3)
        for k,v in getattr(s,'neon',{}).items():
            if v: S.inst(s.nm[k],np.array(v),'glow',layer=7,vis=1)
        S.inst(s.box,xf((0,-60,-.5),(260,320,1)),'ground',lmask=WORLD|1,layer=7,vis=1)
    def rain(s,n,box0,box1,seed=1,t=0,vz=7.,L=(.18,.5),w=(.0016,.0040),slant=(.06,.03),lift=(.35,1.)):
        R=np.random.default_rng(seed); a,b=np.array(box0,float),np.array(box1,float); p=a+(b-a)*R.random((n,3)); sp=R.uniform(.8,1.25,n)*vz; H=b[2]-a[2]; p[:,2]=a[2]+(p[:,2]-a[2]+sp*t)%H; p[:,0]+=slant[0]*(p[:,2]-1.5); ln=R.uniform(*L,n); th=R.uniform(*w,n); X=np.zeros((n,3,4)); d=norm(A3(slant[0],slant[1],1)); M=rot_to(d,[1,0,0]); X[:,:,0]=M[:,0]*th[:,None]; X[:,:,1]=M[:,1]*th[:,None]; X[:,:,2]=M[:,2]*ln[:,None]; X[:,:,3]=p; s.S.inst(s.oct,X,'rain',lift=np.sqrt(R.uniform(*lift,n)),layer=7,lmask=0,vis=4)
