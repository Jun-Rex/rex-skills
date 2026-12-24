import sys; from bk import *; from mini import *; from city import *; from sdf import Clay; import post, cv2
CAM=((0,-120,34),(0,1000,34+1120*math.tan(math.radians(8.6))),40)
def moon_mesh(R,nu=1300,nv=650,seed=5):
    """石膏月亮：环形山（碗+隆起的边）+ 月海深浅。头顶（+Z 附近）有一个带放射纹的大坑，低头时它转过来冲着人。"""
    from scipy.spatial import cKDTree
    r=np.random.default_rng(seed); u=np.linspace(0,2*math.pi,nu,endpoint=False); v=np.linspace(.0008,math.pi-.0008,nv); V,U=np.meshgrid(v,u,indexing='ij'); P=np.stack([np.sin(V)*np.cos(U),np.sin(V)*np.sin(U),np.cos(V)],-1).reshape(-1,3); T=cKDTree(P); d=np.zeros(len(P)); alb=np.ones(len(P))
    def noise(sc,s2): 
        q=np.random.default_rng(s2); K=q.normal(size=(26,3))*sc; ph=q.uniform(0,6.28,26); return np.cos(P@K.T+ph).mean(1)*2.6
    n1=noise(2.4,1)+.45*noise(6,2)+.2*noise(14,3); mar=np.clip((n1-.12)/.5,0,1); mar=mar*mar*(3-2*mar); d-=mar*.012; d+=noise(9,4)*.0035+noise(26,6)*.0014
    N=1500; C=r.normal(size=(N,3)); C/=np.linalg.norm(C,axis=1)[:,None]; A=.0095*(r.random(N)+1e-3)**-.52; A=np.clip(A,.010,.17); A[0]=.17; C[0]=[.12,-.42,.9]; A[1]=.13; C[1]=[-.55,-.62,.45]; A[2]=.11; C[2]=[.62,-.70,.25]; A[3]=.12; C[3]=[-.2,-.9,-.2]; A[4]=.09; C[4]=[.2,-.72,.55]
    C[:5]/=np.linalg.norm(C[:5],axis=1)[:,None]
    for i in np.argsort(-A):
        ix=np.array(T.query_ball_point(C[i],A[i]*1.75)); 
        if not len(ix): continue
        t=np.linalg.norm(P[ix]-C[i],axis=1)/A[i]; dep=.30*A[i]**.82*.62; rim=np.exp(-((t-1.02)/.17)**2)*dep*.50; bowl=np.where(t<1,-(1-t**2.6)*dep,0); keep=np.where(t<1,.25,1-.75*np.exp(-((t-1)/.35)**2)); d[ix]=d[ix]*keep+bowl+rim+ (np.exp(-(t/.16)**2)*dep*.45 if A[i]>.08 else 0)
        alb[ix]*=1+.10*np.exp(-((t-1.05)/.3)**2)-.14*(t<.85)
    c0=C[0]; ang=np.arccos(np.clip(P@c0,-1,1)); e1=np.cross(c0,[1,0,0]); e1/=np.linalg.norm(e1); e2=np.cross(c0,e1); az=np.arctan2(P@e2,P@e1); ray=np.zeros(len(P))
    for k in range(13): a0=r.uniform(-3.14,3.14); w=r.uniform(.03,.08); L=r.uniform(.5,1.2); dd=np.abs((az-a0+3.14159)%6.28318-3.14159); ray+=np.exp(-(dd/w)**2)*np.clip(1-ang/L,0,1)*(ang>.16)
    a=np.array(lin('#efe2c4'))*1.0; b=np.array(lin('#837784')); col=a*(1-mar[:,None]*.95)+b*mar[:,None]*.95; col=np.clip(col*alb[:,None]*(1+.22*np.clip(ray,0,1.3))[:,None],0,1)
    i,j=np.meshgrid(np.arange(nv-1),np.arange(nu),indexing='ij'); i=i.ravel();j=j.ravel();j2=(j+1)%nu; F=np.c_[i*nu+j,(i+1)*nu+j,(i+1)*nu+j2,i*nu+j2]
    return (P*(1+d)[:,None]*R).astype(np.float32),F,col.astype(np.float32)
def cloud_mesh(seed,L=3.2,h=.045):
    """整块捏出来的云：平底，一团团鼓包。"""
    r=np.random.default_rng(seed); c=Clay((-L-1.2,-1.5,-.8),(L+1.2,1.5,2.4),h)
    for i in range(20): t=(i+.5)/10-1+r.uniform(-.06,.06); env=max(1-t*t,.03)**.6; q=r.uniform(.30,.58)*(.45+.75*env); c.ell((t*L,r.uniform(-.5,.5)*env,q*.45+r.uniform(0,.85)*env),(q*1.35,q,q*.95),.16)
    for i in range(22): t=r.uniform(-.92,.92); env=max(1-t*t,.03)**.6; q=r.uniform(.20,.34)*(.6+.4*env); c.ell((t*L*.9,r.uniform(-.55,.0)*env,q*.5+r.uniform(.05,.62)*env),q,.14)
    c.ell((0,0,.06),(L*.80,.50,.20),.35); return c.mesh((.86,.80,.84),wash=(.35,.28,.45),washk=.5,edge=.2)
def build(nod=1.):
    """nod 0=抬着 1=低到底。"""
    s=reset(); rng=np.random.default_rng(6); mats=world_mats(True); mats['bridge']=clay('bridgem',lin('#8a4436'),rough=.5,bump=0,mottle=0); mats['bulbs']=glow('bulbs',lin('#ffd9a0'),7.); mats['bank']=clay('bank',lin('#4f4b52'),rough=.8,bump=0)
    from chars import cached
    D=2600.; Rm=D*math.tan(math.radians(8.4)); el=math.radians(12.8-2.1*nod); piv=np.array([0,-120+D,34+D*math.tan(el)])
    P,F,C=cached('moon',moon_mesh,1.); mm=clay('moonm',vcol=True,rough=.85,bump=.25,scale=60,mottle=.05,spec=.15); b_=mm.node_tree.nodes['Principled BSDF']; b_.inputs['Emission Strength'].default_value=.07; b_.inputs['Emission Color'].default_value=(*lin('#c9b8e0'),1)
    mo=mesh('moon',P*Rm,F,mm,C); mo.location=piv; mo.rotation_euler=(math.radians(8+34*nod),math.radians(-9),0)
    # 云：往两边让开，底下被压出一个窝
    cm=clay('cloudm',vcol=True,rough=.9,bump=0,mottle=.05,scale=1.,spec=.1); ce=cm.node_tree.nodes['Principled BSDF']; ce.inputs['Emission Strength'].default_value=.05; ce.inputs['Emission Color'].default_value=(*lin('#5560b0'),1)
    S=[cached('cloud',cloud_mesh,i) for i in range(6)]
    K=[(-20.5,15.5,1500,78,0,6),(-15.6,11.4,1650,56,1,-4),(-19.5,7.6,1400,74,2,4),(-12.4,7.0,1900,58,3,3),(20.6,16.4,1550,76,4,-7),(15.8,12.6,1700,54,5,4),(19.6,8.6,1450,74,0,-4),(12.6,7.4,1880,58,2,-3),(-4.6,4.4,2050,62,4,2),(4.4,4.1,2080,60,1,-2),(-13.4,17.8,3300,56,5,3),(13.6,18.6,3300,52,3,-3),(-22,3.9,1900,80,1,0),(22,4.0,1900,80,5,0),(-14.5,3.2,2300,70,0,0),(13.6,3.3,2300,72,3,0),(-.4,2.6,2600,60,2,0),(-9.0,2.4,2500,50,5,0),(8.6,2.3,2500,54,0,0)]
    CLD=[]
    for i,(az,e,dist,sc,k,rl) in enumerate(K):
        push=1+.10*nod*math.exp(-((e-5.6)/3)**2); a=math.radians(az*push); P,F,C=S[k]; o=mesh('cl%d'%i,P,F,cm,C); CLD.append(o); o.location=(dist*math.sin(a),-120+dist*math.cos(a),34+dist*math.tan(math.radians(e-.5*nod*math.exp(-(az/7)**2)))); o.scale=(sc*dist/2000*(1 if i%2 else -1),sc*dist/2000,sc*dist/2000); o.rotation_euler=(0,math.radians(rl),math.radians(-az))
    # 城：近处暗，窗亮
    fh=2.95; b=MB(mats)
    for i in range(20):
        sg=-1 if i%2 else 1; x=sg*(22+(i//2)*10+rng.uniform(-3,3)); y=rng.uniform(-20,40)+(i//2)*4; n=int(rng.integers(6,10)+(i//2)*.35); B=building(mats,rng.uniform(15,20),10,n,fh,500+i,'w%d'%rng.integers(0,5),1,.42,pg=.3,pd=.6); B.obj('n%d'%i,lambda V:place(V,(x,y,0),rng.uniform(-28,28)))
    for i in range(90):
        x=rng.uniform(-330,330); y=rng.uniform(250,420); n=int(rng.integers(3,8)+(rng.random()<.2)*rng.integers(2,6)); B=building(mats,rng.uniform(12,24),11,n,fh,600+i,'w%d'%rng.integers(0,5),0,.34,side=False,roof=False); B.obj('f%d'%i,lambda V:place(V,(x,y,0),rng.uniform(-30,30)))
    C_=crane(mats,H=44,J=30,w=2.2); C_.obj('crane',lambda V:place(V,(-46,96,0),62)); bridge(mats,(-10,128),(86,242),9,40)
    for y0 in (124,242): b.boxes([(0,y0,1.0)],[(900,2.2,5)],'bank',.1); xs=np.arange(-300,300,13.); b.boxes(np.c_[xs,0*xs+y0,0*xs+6.6],[(.7,.7,.7)],'bulbs',.1); b.beam(np.c_[xs,0*xs+y0,0*xs+3.4],np.c_[xs,0*xs+y0,0*xs+6.4],.2,'pole')
    for i in range(16): tree(b,(rng.uniform(-60,60),rng.uniform(60,116),0),rng.uniform(6,9),rng,2.8,260,.6,('leaf1','leaf2'),clumps=6)
    b.obj('street'); mountains('mount',[(560,46,620,[(.5,150,70),(.4,-170,90)],0),(800,92,900,[(.5,-210,95),(.45,290,110)],0),(1150,150,1300,[(.5,330,130),(.5,-370,150),(.4,560,170)],0)])
    wm=clay('water',lin('#1c2850'),rough=.16,bump=0,mottle=0,spec=.9); mesh('water',[(-900,120,-2),(900,120,-2),(900,250,-2),(-900,250,-2)],[(0,1,2,3)],wm); g=clay('ground',lin('#3c3a46'),rough=.9,bump=0); mesh('g1',[(-900,-200,-.3),(900,-200,-.3),(900,124,-.3),(-900,124,-.3)],[(0,1,2,3)],g); mesh('g2',[(-3000,242,-.3),(3000,242,-.3),(3000,6000,-.3),(-3000,6000,-.3)],[(0,1,2,3)],g)
    sky([(-.1,lin('#1a1838')),(0,lin('#e8806a')),(.08,lin('#9a5a96')),(.2,lin('#4a4aa0')),(.5,lin('#25358a')),(.9,lin('#131d58'))],strength=.5)
    a=light('SUN',tuple(piv+np.array([-1000,-620,760])),tuple(piv),3.3,lin('#ffe6bd'),2); a2=light('SUN',tuple(piv+np.array([900,-700,-700])),tuple(piv),.9,lin('#ff9a7a'),10); link(a,[mo],'onlymoon'); link(a2,[mo],'onlymoon2')
    c1=light('POINT',tuple(piv+np.array([0,-520,0])),(0,0,0),3.4e7,lin('#ffe6bc'),260); link(c1,CLD,'clouds')        # 月光照亮云朝月亮的一面
    c2=light('SUN',(0,-1000,-420),(0,1500,300),.55,lin('#ff7a5a'),25); link(c2,CLD,'clouds2')                      # 地平线余晖托着云底
    light('SUN',tuple(piv),(0,0,0),.55,lin('#d8dcff'),6)           # 月光落到城里，逆光勾边
    camera(CAM[0],CAM[1],CAM[2]); return mo
def grade(rgb,z,alpha,seed=0,nod=1.):
    h,w=z.shape; k=h/1080; hor=horizon(*CAM); Y,X=np.mgrid[0:h,0:w].astype(np.float32); y=Y/h; x=X/w; e=(hor-y)/hor
    S=post.ramp(e,[(-.2,lin('#ff9a60')),(0,lin('#ffa060')),(.09,lin('#e0686a')),(.22,lin('#94509a')),(.42,lin('#40409a')),(.7,lin('#1f2a78')),(1,lin('#121a54'))])*.8
    r=np.random.default_rng(8); st=np.zeros((h,w),np.float32); N=520; px=(r.random(N)*w).astype(int); py=(r.random(N)*h*hor*.85).astype(int); st[py,px]=r.random(N)**2.5; S+=(cv2.GaussianBlur(st,(0,0),1.0*k+.15)*(9*k*k+.6)*post.sstep(.25,.6,e))[...,None]*np.array([.9,.95,1.1])
    tp=math.tan(math.radians(8.6)); el=math.radians(12.8-2.1*nod); cy=(.5-(math.tan(el)-tp)*CAM[2]/36*16/9)*h; rr=np.hypot(X-w/2,Y-cy)/h; S+=(np.exp(-(np.maximum(rr-.29,0)/.10))*.26+np.exp(-(np.maximum(rr-.29,0)/.28))*.12)[...,None]*np.array([1.,.80,.56],np.float32)
    sk=z>12000; m=(1-alpha)[...,None]; im=rgb+S.astype(np.float32)*m; d=np.where(sk,0,z)
    near=(d<1300); f=np.where(near,1-np.exp(-np.maximum(d-130,0)/620.),0); fc=post.ramp(e,[(-.5,lin('#50406a')),(0,lin('#b86a78')),(.12,lin('#9a5c86')),(.4,lin('#5a4a96'))])*.62; f=f[...,None]*(1-m); im=im*(1-f)+fc*f
    f2=np.where(~near,.10+.55*post.sstep(.30,.02,e),0)[...,None]*(1-m); im=im*(1-f2)+S*f2*.9
    zz=np.where(sk,2600,z); coc=np.where(zz<1000,np.clip((420/zz-1)*2.2,0,9)+np.where(zz<230,2.,0.6),0.)*k; im=post.dof(im,coc.astype(np.float32),9*k)
    im=post.motes(im,5,50,(1.,.7,.45),.10,4); im=post.bloom(im,1.05,.26,k); return post.finish(post.tone(im,1.12,1.12,(.008,.009,.026)),seed)
