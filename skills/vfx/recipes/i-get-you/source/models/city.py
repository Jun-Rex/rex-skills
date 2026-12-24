import sys; from bk import *; from mini import *; import post, cv2
def mountains(mats_name,layers,seed=70):
    mm=clay(mats_name,lin('#4e4a66'),rough=.95,bump=0,mottle=0)
    for k,(yy,hh,wd,pk,x0) in enumerate(layers):
        r=np.random.default_rng(seed+k); n=420; xs=np.linspace(-wd,wd,n); prof=sum(np.interp(xs,np.linspace(-wd,wd,m),r.random(m))*a for m,a in ((8,1.),(17,.5),(37,.25),(90,.10),(200,.04)))/1.85
        prof=prof*.7+sum(a*np.exp(-np.abs((xs-c)/w)**1.12) for a,c,w in pk); J=26; t=np.linspace(-1,1,J); rows=[]
        for q in t: 
            f=(1-abs(q))**1.15; nz=np.interp(xs+q*wd*.05,np.linspace(-wd,wd,150),r.random(150)); rows.append(np.stack([xs,np.full(n,yy+q*hh*1.3),hh*prof*f*(1-.28*nz*(abs(q)>.02))-2],-1))
        bb=MB(dict(m=mm)); bb.grid(np.stack(rows,1),'m'); bb.obj('mt%d'%k)
def bridge(mats,A,B_,deck=9,tw=44,nod=0.):
    """悬索桥。沿 x 造好再摆过去。nod=桥面中段和塔一起往下沉的量。"""
    A=np.array(A,float);B_=np.array(B_,float); L=np.linalg.norm(B_-A); b=MB(mats); n=90; x=np.linspace(0,L,n); dip=lambda x:-nod*np.sin(math.pi*np.clip(x/L,0,1))**2
    z=deck+3*np.sin(math.pi*x/L)+dip(x)
    for yy,hh,w,m in ((0,1.2,9,'trim'),(4.3,.9,.4,'pole'),(-4.3,.9,.4,'pole')): b.beam(np.c_[x[:-1],np.full(n-1,yy),z[:-1]+(0 if yy==0 else 1)],np.c_[x[1:],np.full(n-1,yy),z[1:]+(0 if yy==0 else 1)],w,m,hh)
    T=[L*.24,L*.76]
    for tx in T:
        for yy in (-4.6,4.6): b.beam([(tx,yy,-3)],[(tx,yy*.82,tw)],2.0,'bridge',2.0)
        for zz in (deck-1,tw*.55,tw*.8,tw-.6): b.beam([(tx,-4.6,zz)],[(tx,4.6,zz)],1.5,'bridge',1.5)
        b.boxes([(tx,-3.8,tw+1),(tx,3.8,tw+1)],[(.7,.7,.7)],'beacon',.1); b.boxes([(tx,0,-1.5)],[(8,14,4)],'trim',.5)
    for yy in (-4.2,4.2):
        def cab(x): 
            a,c=T; s=np.where(x<a,x/a,np.where(x>c,(L-x)/(L-c),0)); mid=((x-(a+c)/2)/((c-a)/2))**2; return np.where((x>=a)&(x<=c),deck+5+(tw-deck-5)*mid+dip(x)*.8,deck+2+(tw-deck-2)*s**1.25)
        xx=np.linspace(0,L,120); b.tube(np.c_[xx,np.full(120,yy),cab(xx)],.30,'bridge',6); xh=np.arange(4,L-3,3.6); b.beam(np.c_[xh,np.full(len(xh),yy),np.interp(xh,x,z)],np.c_[xh,np.full(len(xh),yy),cab(xh)+.01],.12,'steel')
        xl=np.linspace(3,L-3,26); b.boxes(np.c_[xl,np.full(26,yy*1.02),np.interp(xl,x,z)+2.6],[(.55,.55,.55)],'bulbs',.1); xl=np.linspace(4,L-4,34); b.boxes(np.c_[xl,np.full(34,yy),cab(xl)+.35],[(.34,.34,.34)],'bulbs',.1)
    a=math.degrees(math.atan2(B_[1]-A[1],B_[0]-A[0])); return b.obj('bridge',lambda V:place(V,(A[0],A[1],0),a))
def car(b,p,rz,m,rng):
    b0=MB(b.mats); sx=[(-2.1,.45),(-2.0,.85),(-1.3,.95),(-.7,1.42),(.75,1.45),(1.35,.98),(2.0,.88),(2.12,.5),(2.05,.32),(-2.05,.32)]; w=.85; k=len(sx); P=np.array(sx); V=np.r_[np.c_[P[:,0],np.full(k,-w),P[:,1]],np.c_[P[:,0],np.full(k,w),P[:,1]]]; V[:, 1]*=np.where(V[:,2]>1.2,.8,1); i=np.arange(k); b0.add(V,np.c_[i,(i+1)%k,(i+1)%k+k,i+k],m); b0.add(V,i[None,::-1],m); b0.add(V,(i+k)[None],m)
    for sg in (-1,1): b0.boxes([(0,sg*.76,1.18)],[(1.5,.05,.34)],'g1',.03)
    b0.boxes([(1.08,0,1.2),(-1.05,0,1.18)],[(.06,1.2,.4)],'g1',.02,np.array([[.8,0,.6],[0,1,0],[-.6,0,.8]])); 
    for x in (-1.3,1.3): b0.lathe([(0,-.92),(.3,-.92),(.34,-.88),(.34,.88),(.3,.92),(0,.92)],(x,0,.32),'dark',14,'y')
    b0.boxes([(2.1,.6,.62),(2.1,-.6,.62)],[(.08,.3,.16)],'l4',.02); b0.boxes([(-2.1,.6,.68),(-2.1,-.6,.68)],[(.08,.3,.14)],'beacon',.02)
    for i,V in enumerate(b0.V): b0.V[i]=place(V,p,rz)
    b.V+=b0.V; b.L+=[l+b.n for l in b0.L]; b.C+=b0.C; b.M+=b0.M; b.S+=b0.S; b.n+=b0.n
def sky_img(h,w,hor,seed=5,glow_x=.5,stars=1.,cloud=1.):
    """蓝调时刻天空：地平线橙，往上粉紫，再到深蓝。hor=地平线在画面的 y(0..1)。云底被余晖照亮。"""
    k=h/1080; Y,X=np.mgrid[0:h,0:w].astype(np.float32); x=X/w; e=(hor-Y/h)/max(hor,1e-3)
    S=post.ramp(e,[(-.2,lin('#ffb868')),(0,lin('#ffd08a')),(.13,lin('#ff9a50')),(.28,lin('#ea7672')),(.45,lin('#a264a6')),(.68,lin('#4a4fa4')),(1,lin('#1b2f7c'))])*1.1
    S+=np.exp(-(((x-glow_x)/.22)**2+(e/.24)**2))[...,None]*np.array(lin('#ffb25a'))*1.0
    n=post.fbm(h,w,seed,3.2,11); n2=post.fbm(h,w,seed+1,9,40,4); c=n*.75+n2*.25; m=post.sstep(.46,.68,c)*post.sstep(.10,.32,e)*cloud; up=np.roll(c,int(16*k),0); lit=np.clip((c-up)*9+.45,0,1)
    dark=post.ramp(e,[(0,lin('#c86a5a')),(.3,lin('#7a4a7a')),(.7,lin('#343a78')),(1,lin('#1c2658'))]); br=post.ramp(e,[(0,lin('#ffc070')),(.35,lin('#ff8a68')),(.7,lin('#d66a92')),(1,lin('#7a5aa8'))])*1.25
    S=S*(1-m[...,None]*.88)+(dark*(1-lit[...,None])+br*lit[...,None])*m[...,None]*.88
    r=np.random.default_rng(8); st=np.zeros((h,w),np.float32); N=260; px=(r.random(N)*w).astype(int); py=(r.random(N)**1.3*h*hor*.7).astype(int); st[py,px]=r.random(N)**2; st=cv2.GaussianBlur(st,(0,0),1.0*k+.15)*(7*k*k+.6); S+=(st*(1-m)*post.sstep(.4,.9,e)*stars)[...,None]*np.array([.9,.95,1.1])
    return S.astype(np.float32)
def build(t=1.):
    s=reset(); rng=np.random.default_rng(4); mats=world_mats(); mats['bridge']=clay('bridgem',lin('#b5523c'),rough=.5,bump=0,mottle=.1,scale=2); mats['bulbs']=glow('bulbs',lin('#ffd9a0'),9.); mats['road']=clay('road',lin('#5b5860'),rough=.8,bump=.2,scale=6); mats['line']=clay('line',lin('#cfc8b6'),rough=.7,bump=0); mats['bank']=clay('bank',lin('#6f6a66'),rough=.8,bump=.2,scale=4)
    fh=2.95
    #            x    y    rz  W   D  n  墙  弯角
    H=[(-30,-14,80,20,10,9,'w0',60),(-32,14,82,18,10,11,'w1',54),(-31,42,84,19,10,10,'w3',46),(-30,74,84,18,10,13,'w2',34),
       (31,-6,-80,19,10,10,'w3',60),(32,24,-82,18,10,9,'w2',52),(31,54,-84,19,10,12,'w0',42)]
    for i,(x,y,rz,w_,d_,n,wl,a) in enumerate(H):
        B=building(mats,w_,d_,n,fh,100+i,wl,1 if i in(3,6) else 2,.62,pg=.42,pd=.94); B.obj('hero%d'%i,lambda V:place(bend(V,B.H,a*t,z0=.30,z1=.70),(x,y,0),rz))
    # 塔吊
    C=crane(mats,H=58,J=36,w=2.6); xf=lambda V:place(bend(V,C.H,46*t,z0=.42,z1=.92),(27,100,0),-78); hk=xf(np.array([C.hook]))[0]; bend_top=C.obj('crane',xf)
    b=MB(mats); b.beam([hk],[hk-[0,0,11]],.09,'dark'); b.beam([hk+[.6,0,0]],[hk+[.6,0,-11]],.09,'dark'); b.boxes([hk-[-.3,0,11.8]],[(1.2,1.0,1.6)],'crane',.2); b.boxes([hk-[-.3,0,15]],[(5,1.6,.5)],'steel',.1); b.beam([hk-[2.0,0,14.8],hk+[2.6,0,-14.8]],[hk-[-.2,0,12.6]]*2,.06,'dark')
    # 街道
    b.boxes([(0,30,-.12)],[(22,220,.24)],'road',.02); yy=np.arange(-60,130,6.); b.boxes(np.c_[0*yy,yy,0*yy+.01],[(.28,2.6,.03)],'line',.005)
    for sg in (-1,1): b.boxes([(sg*13.2,30,.1)],[(4.4,220,.4)],'slab',.05); b.boxes([(sg*27,30,-.06)],[(24,220,.2)],'bank',.05)
    for y in np.arange(-52,125,2.7):    # 停着一排车
        if rng.random()<.8: car(b,(9.4,y*1.9 if y*1.9<125 else y,0),90,['c_red','c_blue','c_white','c_grey','c_green','c_yel'][rng.integers(0,6)],rng) if y*1.9<125 else None
        if rng.random()<.6: car(b,(-9.4,y*1.9+2,0),-90,['c_red','c_blue','c_white','c_grey','c_green','c_yel'][rng.integers(0,6)],rng) if y*1.9<120 else None
    LP=[]
    for y in np.arange(-38,125,19): 
        for sg in (-1,1):
            e=lamp0(b,(sg*11.6,y+sg*4,.2),9.,-sg); LP.append(e)
    for y in np.arange(-47,125,9.5):
        for sg in (-1,1): 
            if rng.random()<.85: tree(b,(sg*(14.4+rng.uniform(-.4,.8)),y+rng.uniform(-2,2),.2),rng.uniform(5.5,8.5),rng,2.6,650 if y<40 else 300,.34 if y<40 else .5,('leaf1','leaf2','leaf3','leaf4') if rng.random()<.3 else ('leaf1','leaf2','leaf1'),clumps=8)
    # 街边矮房、棚子、水塔
    for i in range(46):
        sg=rng.choice([-1,1]); x=sg*rng.uniform(19,27); y=rng.uniform(-44,122)
        if any(abs(y-h_[1])<13 and sg*h_[0]>0 for h_ in H): continue
        w_,d_,h_=rng.uniform(4,8),rng.uniform(4,7),rng.uniform(2.8,5.5); b.boxes([(x,y,h_/2)],[(w_,d_,h_)],'w%d'%rng.integers(0,5),.15); b.boxes([(x,y,h_+.15)],[(w_+.8,d_+.8,.3)],['awn1','awn2','awn3','trim'][rng.integers(0,4)],.08); b.boxes([(x-sg*w_/2,y-1,1.6)],[(.1,1.6,1.3)],['l1','l2','l4'][rng.integers(0,3)],.02); b.boxes([(x,y-d_/2,1.7)],[(1.8,.1,1.2)],['l1','l2','l3'][rng.integers(0,3)],.02)
    for y0 in (128,238): b.boxes([(0,y0,1.0)],[(700,2.2,5)],'bank',.1); b.boxes([(0,y0,4.)],[(700,.5,.25)],'pole',.02); xs=np.arange(-240,240,13.); b.boxes(np.c_[xs,0*xs+y0,0*xs+6.6],[(.7,.7,.7)],'bulbs',.1); b.beam(np.c_[xs,0*xs+y0,0*xs+3.4],np.c_[xs,0*xs+y0,0*xs+6.4],.2,'pole')
    # 船
    for (x,y,rz) in ((-34,170,12),(-78,205,170),(96,160,5)): R0=MB(mats); R0.boxes([(0,0,.6)],[(15,4,1.8)],'c_blue',.6); R0.boxes([(-3,0,2.4)],[(5,3,2.2)],'c_white',.2); R0.boxes([(-3,-1.52,2.6)],[(4,.06,.9)],'l2',.02); R0.boxes([(5,0,2.6)],[(.4,.4,.4)],'bulbs',.05); R0.obj('boat',lambda V:place(V,(x,y,-1.6),rz))
    b.obj('street')
    # 外侧中景楼、对岸远景楼
    for i in range(26):
        sg=-1 if i%2 else 1; y=-20+ (i//2)*12+rng.uniform(-3,3); x=sg*(62+rng.uniform(0,16)+(i%4)*12); n=int(rng.integers(6,15)); B=building(mats,rng.uniform(16,24),10,n,fh,200+i,'w%d'%rng.integers(0,5),0 if y>40 else 1,.55); B.obj('m%d'%i,lambda V:place(bend(V,B.H,t*rng.uniform(26,46),z0=.32,z1=.76),(x,y,0),-sg*rng.uniform(55,80)))
    for i in range(80):
        x=rng.uniform(-330,330); y=rng.uniform(246,400); n=int(rng.integers(5,14)+(rng.random()<.25)*rng.integers(4,12)); B=building(mats,rng.uniform(12,26),11,n,fh,300+i,'w%d'%rng.integers(0,5),0,.55,side=False,roof=False); B.obj('f%d'%i,lambda V:place(bend(V,B.H,t*rng.uniform(0,22),(rng.choice([-1,1]),-.3),z0=.35,z1=.8),(x,y,0),rng.uniform(-30,30)))
    bridge(mats,(14,126),(82,240),9,46)
    mountains('mount',[(560,58,620,[(.5,150,70),(.35,-190,90)],0),(800,125,900,[(.45,-150,95),(.3,-20,70),(.4,330,110)],0),(1150,235,1300,[(.45,90,130),(.42,-330,150),(.3,-90,80),(.4,560,170)],0)])
    # 水、地
    wm=clay('water',lin('#27365c'),rough=.13,bump=0,mottle=0,spec=.9); nt=wm.node_tree; N=nt.nodes; tc=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.10,.34,.2); nz=N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=1.; nz.inputs['Detail'].default_value=3; bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.35; bp.inputs['Distance'].default_value=1.; nt.links.new(tc.outputs['Object'],mp.inputs[0]); nt.links.new(mp.outputs[0],nz.inputs[0]); nt.links.new(nz.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs[0],N['Principled BSDF'].inputs['Normal'])
    mesh('water',[(-900,120,-2),(900,120,-2),(900,250,-2),(-900,250,-2)],[(0,1,2,3)],wm); g=clay('ground',lin('#55525a'),rough=.9,bump=0); mesh('g1',[(-900,-200,-.3),(900,-200,-.3),(900,128,-.3),(-900,128,-.3)],[(0,1,2,3)],g); mesh('g2',[(-3000,239,-.3),(3000,239,-.3),(3000,4000,-.3),(-3000,4000,-.3)],[(0,1,2,3)],g)
    sky([(-.1,lin('#2a2440')),(0,lin('#ff9a4a')),(.10,lin('#e06a6a')),(.24,lin('#7a5aa8')),(.5,lin('#3f5cb8')),(.9,lin('#20327a'))],strength=1.0,sun_dir=(0,1,.03),sun_col=(1,.45,.16),sun_amt=1.6)
    light('SUN',(-60,300,75),(0,0,0),1.7,lin('#ff8a4a'),14)          # 落日余晖，逆光
    for e in LP[::2]+LP[1::2]: light('POINT',tuple(e-[0,0,.6]),(0,0,0),2300,lin('#ffb868'),.5)
    light('AREA',(-10,-70,30),(0,20,12),7000,lin('#b9b4ff'),24)
    camera((-2,-78,17),(1,40,20.5),33); return b
def lamp0(b,p,h,dirx):
    x,y,z=p; T=np.linspace(0,math.pi/2,7); a=2.2; P=np.r_[[(x,y,z)],[(x,y,z+h*.5)],np.c_[x+dirx*a*(1-np.cos(T)),np.full(7,y),z+h-1.4+np.sin(T)*1.4]]; b.tube(P,np.r_[.16,.13,np.full(7,.09)],'pole',7); e=P[-1]; b.boxes([e+[dirx*.5,0,.02]],[(1.5,.5,.2)],'pole',.06); b.boxes([e+[dirx*.5,0,-.12]],[(1.2,.4,.14)],'bulb',.05); return e+np.array([dirx*.5,0,-.2])
def horizon(co,ta,lens): p=(ta[2]-co[2])/math.hypot(ta[0]-co[0],ta[1]-co[1]); return .5+p*lens/36*16/9
def grade(rgb,z,alpha,seed=0,hor=horizon((-2,-78,17),(1,40,20.5),33)):
    h,w=z.shape; k=h/1080; Y,X=np.mgrid[0:h,0:w].astype(np.float32); y=Y/h
    S=sky_img(h,w,hor,21,.42); sk=z>5000; m=(1-alpha)[...,None]; im=rgb+S*m; d=np.where(sk,0,z)
    f=1-np.exp(-np.maximum(d-120,0)/520.); e=(hor-y)/hor; fc=post.ramp(e,[(-.8,lin('#a07088')),(0,lin('#f0a070')),(.2,lin('#d08080')),(.5,lin('#8a68a8'))])*.85; f=f[...,None]*(1-m); im=im*(1-f)+fc*f
    zz=np.where(sk,900,z); F=92.; coc=np.where(zz>F,(1-F/zz)*5.5,(F/zz-1)*9); coc+=np.clip(np.abs(y-.52)-.36,0,1)*24; coc=np.clip(coc-.5,0,12)*k; coc=np.where(sk,np.minimum(coc,3*k),coc).astype(np.float32)
    im=post.dof(im,coc,12*k); im=post.motes(im,5,60,(1.,.6,.3),.14,4); im=post.bloom(im,1.,.34,k); return post.finish(post.tone(im,1.15,1.14),seed)
