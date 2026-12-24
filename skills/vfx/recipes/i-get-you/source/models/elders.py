import cv2; import sys; from bk import *; from chars import *; from mini import *; import post
def props(mats,rng):
    b=MB(mats)
    # 地面水泥板 + 裂缝 + 落叶
    X,Y=np.meshgrid(np.arange(-9,9.1,1.15),np.arange(-2.6,7,1.15),indexing='ij'); n=X.size; b.boxes(np.c_[X.ravel()+rng.normal(0,.01,n),Y.ravel(),-.05+rng.normal(0,.006,n)],[(1.13,1.13,.1)],'slab',.02)
    for _ in range(9):
        p=np.array([rng.uniform(-4,4),rng.uniform(-.6,4),.003]); a=rng.uniform(0,6); P=[p]
        for _ in range(9): a+=rng.normal(0,.6); p=p+[math.cos(a)*.13,math.sin(a)*.13,0]; P.append(p)
        b.tube(P,np.r_[.002,np.full(8,.007),.002],'dark',4)
    N=420; b.leaves(np.c_[rng.uniform(-6,6,N),rng.uniform(-1.2,6,N),rng.uniform(.008,.03,N)],.05,['leaf4','leaf3','leaf4','leaf2'],rng,True)
    # 长椅
    for i,y in enumerate((-.24,-.12,0,.12)): b.boxes([(0,y,.415)],[(2.25,.10,.045)],'wood',.012)
    for i,z in enumerate((.62,.76,.90)): b.boxes([(0,.24+.03*i,z)],[(2.25,.035,.10)],'wood',.012)
    for x in (-.98,0,.98):
        b.tube([(x,-.26,0),(x,-.27,.22),(x,-.24,.38),(x,.16,.38),(x,.25,.55),(x,.33,.98)],.026,'iron',8); b.tube([(x,.26,0),(x,.20,.2),(x,.14,.38)],.026,'iron',8)
    for x in (-1.1,1.1): b.tube([(x,-.27,.4),(x,-.30,.60),(x,-.22,.68),(x,.1,.68),(x,.28,.66)],.022,'iron',8)
    # 保温杯
    p=(0,-.10,.438); b.lathe([(0,0),(.052,0),(.056,.006),(.056,.16),(.052,.172),(.045,.18)],p,'steel',28); b.lathe([(.047,.178),(.05,.182),(.05,.225),(.044,.235),(0,.237)],p,'steel',28); b.lathe([(.046,.17),(.054,.172),(.054,.182),(.046,.184)],p,'dark',28); b.lathe([(.0565,.02),(.0575,.022),(.0575,.03),(.0565,.032)],p,'dark',28)
    # 花坛
    for x0,x1,y in ((-6.5,-1.75,2.7),(1.9,6.8,3.0)):
        nx=int((x1-x0)/.25); xs=np.linspace(x0,x1,nx)
        for k in range(3): b.boxes(np.c_[xs+(k%2)*.12,np.full(nx,y),np.full(nx,.05+k*.09)],[(.235,.12,.08)],'brick',.01)
        b.boxes([((x0+x1)/2,y,.33)],[(x1-x0+.3,.18,.05)],'trim',.01); b.boxes([((x0+x1)/2,y+.75,.14)],[(x1-x0,1.4,.28)],'soil',.02)
        M_=int((x1-x0)*6)
        for _ in range(M_):
            c=np.array([rng.uniform(x0,x1),y+rng.uniform(.2,1.2),.28]); h=rng.uniform(.12,.4); b.leaves(c+rng.normal(size=(34,3))*[.10,.09,.12*h/.3]+[0,0,h*.6],.055,[['leaf1','leaf2'],['leaf1','leaf1'],['leaf2','leaf3']][rng.integers(0,3)],rng)
            if rng.random()<.35: b.leaves(c+rng.normal(size=(10,3))*[.08,.07,.05]+[0,0,h],.035,[['c_red','c_pink'],['c_yel','c_yel'],['c_white','c_pink']][rng.integers(0,3)],rng)
    return b
def build(q=1.):
    s=reset(); rng=np.random.default_rng(11); mats=world_mats()
    li=make_li((-.50,.0,.44),q); wg=make_wang((.52,.0,.44),q); b=props(mats,rng)
    gym(b,(-2.55,4.6,0),0,1.05); gym(b,(2.75,5.4,0),1,1.15); gym(b,(-1.35,6.6,0),2,1.05)
    bike(b,(2.35,2.35,0),-14,1.0)
    tree(b,(-3.35,3.6,.2),4.6,rng,1.45,5200,.085,('leaf1','leaf2','leaf3','leaf4')); tree(b,(4.1,4.4,.2),4.2,rng,1.35,4200,.085,('leaf1','leaf2','leaf2','leaf3')); tree(b,(3.6,17,0),4.2,rng,1.4,2600,.11,('leaf1','leaf2')); tree(b,(-3.9,20,0),4.6,rng,1.5,2600,.12,('leaf1','leaf3'))
    # 前景虚叶
    c=np.array([-1.02,-1.95,1.56]); b.leaves(c+rng.normal(size=(130,3))*[.24,.2,.13],.05,['leaf1','leaf2','leaf3'],rng); c=np.array([1.0,-1.9,.50]); b.leaves(c+rng.normal(size=(150,3))*[.26,.2,.13],.05,['leaf1','leaf2'],rng)
    L1=lamp(b,(1.42,7.6,0),3.5,.75,-1); L2=lamp(b,(-1.05,17,0),3.7,.8,1); L3=lamp(b,(1.2,30,0),3.8,.8,-1)
    # 花坛前拉的晾衣绳
    for (x0,x1,yy,zz) in ((-3.35,-1.25,3.3,1.95),(1.55,3.9,3.75,2.1)):
        t=np.linspace(0,1,24); b.tube(np.c_[x0+(x1-x0)*t,np.full(24,yy),zz-.10*4*t*(1-t)],.008,'frame',5); b.tube([(x0,yy,0),(x0,yy,zz+.08)],.028,'pole',8); b.tube([(x1,yy,0),(x1,yy,zz+.08)],.028,'pole',8)
        px=x0+.12
        while px<x1-.35: cw=rng.uniform(.28,.5); tt=(px+cw/2-x0)/(x1-x0); cloth(b,(px+cw/2,yy,zz-.10*4*tt*(1-tt)-.005),cw,rng.uniform(.42,.62),CL[rng.integers(0,7)],rng,int(rng.choice([0,1,1,2]))); px+=cw+rng.uniform(.03,.12)
    # 电线
    for k,(z0,yy) in enumerate(((4.15,10.),(4.35,10.3),(4.5,10.6))): t=np.linspace(0,1,40); b.tube(np.c_[-7+14*t,np.full(40,yy),z0+.5-1.5*4*.25*t*(1-t)*1.0],.012,'dark',5)
    b.obj('props')
    # 楼：两边夹出一条看得见远山的缝
    def put(W_,D_,n,fh,seed,wall,loc,rz,lit,lod=2,st=None): B=building(mats,W_,D_,n,fh,seed,wall,lod,lit,pg=.55,pd=.92,st=st); o=B.obj('bld%d'%seed,lambda V:place(V,loc,rz)); return o
    put(7,4.5,6,1.45,35,'w0',(-5.25,8.8,0),18,.8,2,[3]); put(7,4.5,6,1.45,36,'w3',(5.75,9.4,0),-20,.8,2,[0])
    put(9,4.5,6,1.75,23,'w2',(-7.6,23,0),30,.6); put(9,4.5,6,1.75,24,'w0',(7.4,25,0),-30,.55); put(8,4,5,1.75,25,'w4',(-9.5,38,0),20,.55,1); put(8,4,6,1.75,26,'w1',(9,42,0),-18,.55,1)
    for i in range(16): x_=-30+i*4.; put(rng.uniform(4,6),4,int(1+rng.integers(0,3)+min(7,abs(x_)*.35)),1.75,40+i,'w%d'%rng.integers(0,5),(x_+rng.uniform(-1,1),rng.uniform(62,105),-2.5),rng.uniform(-25,25),.55,0)
    # 远山：一层层，不对称
    from city import mountains
    mountains('mount',[(180,11,230,[(.5,34,20),(.35,-34,26)],0),(260,24,300,[(.42,-24,20),(.5,60,34)],0),(400,48,420,[(.50,27,20),(.36,8,13),(.45,-30,18),(.3,58,22),(.5,-96,40)],0)],82)
    g=clay('ground',lin('#5c5654'),rough=.9,bump=0); mesh('ground',[(-400,-6,-.09),(400,-6,-.09),(400,400,-.09),(-400,400,-.09)],[(0,1,2,3)],g)
    # 光：天光冷，路灯暖，落日在正后方勾边
    sky([(-.1,lin('#2a2440')),(0,lin('#ff9a4a')),(.10,lin('#e06a6a')),(.24,lin('#7a5aa8')),(.5,lin('#3450a8')),(.9,lin('#16245c'))],strength=.78)
    light('AREA',(-2.1,-3.0,3.1),(0,0,1.15),115,lin('#ffc088'),.45)            # 画外路灯：主光
    light('AREA',(3.4,-1.9,1.5),(.1,0,1.1),75,lin('#5f7dff'),1.4)                # 冷补
    light('AREA',(1.35,3.2,2.9),(.0,0,1.25),95,lin('#ff8a45'),.6); light('AREA',(-2.0,2.6,2.4),(-.5,0,1.3),50,lin('#ff7a4a'),.5)       # 逆光勾边
    light('POINT',tuple(L1+[0,0,-.12]),(0,0,0),150,lin('#ffc480'),.12); light('POINT',tuple(L2+[0,0,-.12]),(0,0,0),150,lin('#ffc480'),.12); light('POINT',tuple(L3+[0,0,-.12]),(0,0,0),110,lin('#ffc480'),.15)
    light('AREA',(-2.7,6.3,1.3),(-1.5,3,.2),38,lin('#ffb060'),.8); light('AREA',(3.2,7.2,1.3),(2.4,3,.2),38,lin('#ffb060'),.8)
    camera((0,-5.05,1.04),(0,0,1.04),62,shift_y=.012); return li,wg
def grade(rgb,z,alpha,seed=0,steam=0.):
    h,w=z.shape; k=h/1080; Y,X=np.mgrid[0:h,0:w].astype(np.float32); x=X/w;y=Y/h
    S=post.ramp(y,[(0,lin('#1b2f7c')),(.08,lin('#4a4fa4')),(.17,lin('#a264a6')),(.26,lin('#ea7672')),(.36,lin('#ff9a50')),(.47,lin('#ffd08a')),(1,lin('#ffb060'))])*1.05
    n=post.fbm(h,w,5,5,16); cl=post.sstep(.50,.72,n)*post.sstep(.55,.12,y); S=S*(1-cl[...,None]*.75)+cl[...,None]*post.ramp(y,[(0,lin('#4a4a8c')),(.25,lin('#c8688a')),(.4,lin('#ffa066'))])*.95
    S+=np.exp(-(((x-.5)/.16)**2+((y-.42)/.14)**2))[...,None]*np.array(lin('#ffb25a'))*.9
    st=np.random.default_rng(8).random((h,w))>1-.00022/k**.0; S+=(cv2.GaussianBlur(st.astype(np.float32),(0,0),.8*k+.2)*post.sstep(.22,.0,y))[...,None]*1.6
    sky_=z>5000; m=(1-alpha)[...,None]; im=rgb+S*m
    d=np.where(sky_,0,z); f=1-np.exp(-np.maximum(d-7,0)/75.); fc=post.ramp(y,[(0,lin('#5a5aa8')),(.25,lin('#9a6aa4')),(.42,lin('#d9806f')),(.52,lin('#f0a070')),(1,lin('#c08070'))])*.8; im=im*(1-f[...,None]*(1-m)*.92)+fc*f[...,None]*(1-m)*.92
    zz=np.where(sky_,1e4,z); coc=np.where(zz>5.2,np.clip((1-5.2/zz)*14,0,11),np.clip((4.3/zz-1)*34,0,26))*k; coc=coc.astype(np.float32)
    fg=(zz<4.2).astype(np.float32); im=post.dof(im,np.where(zz>5.2,coc,0),11*k)
    if fg.any():     # 前景虚叶，柔边盖上去
        r=22*k; g=lambda a:cv2.GaussianBlur(a,(0,0),r*.55); al=np.clip(g(fg)*1.15,0,1)[...,None]; wb=cv2.GaussianBlur(1-fg,(0,0),r*.8)[...,None]; bgf=cv2.GaussianBlur(im*(1-fg)[...,None],(0,0),r*.8)/np.maximum(wb,.02); im=np.where(fg[...,None]>0,bgf,im); im=im*(1-al)+g(rgb*fg[...,None])
    if steam is not None:
        cx,cy=.5*w,.742*h; t=(cy-Y)/(190*k); wob=np.sin(t*3.2+steam)*14*k*np.clip(t,0,1)+np.sin(t*7+steam*2)*5*k*t; wd=(6+26*np.clip(t,0,1.2))*k; a=np.exp(-((X-cx-wob)/wd)**2)*post.sstep(0,.12,t)*post.sstep(1.1,.35,t); a2=np.exp(-((X-cx+wob*1.3-6*k)/(wd*.55))**2)*post.sstep(.1,.35,t)*post.sstep(1.0,.4,t); a=a*.55+a2*.6; a*=post.sstep(.30,.75,post.fbm(h,w,9,30,9,4)); im+=a[...,None]*np.array([1.,.86,.74],np.float32)*.34
    im=post.motes(im,3,70,(1.,.62,.32),.16,4.5); im=post.bloom(im,1.,.30,k); return post.finish(post.tone(im,1.2,1.12),seed)
