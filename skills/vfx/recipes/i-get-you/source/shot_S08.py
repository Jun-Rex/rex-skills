"""S08 居民楼从腰部弯下来点头，衣服跟着甩。"""
from common import *
from bending import *
设置 = dict(采样=5, 反弹=1)
G = {}
fh = 2.95
#     x    y    rz   W   D   层  墙   弯角 谁先
楼表 = [(-29,-16,80,20,10,9,'w0',60,0),(-31,12,82,18,10,11,'w1',56,2),(-30,40,84,19,10,10,'w3',52,4),(-29,70,84,18,10,13,'w2',46,6),
      (30,-8,-80,19,10,10,'w3',60,1),(31,22,-82,18,10,9,'w2',56,3),(30,52,-84,19,10,12,'w0',48,5)]
底 = [T.触底帧(f"楼{i}") for i in range(7)]
def 机(f):
    u = (f - 350) / 53.; k = sum(math.exp(-(f - b) * .28) * math.sin((f - b) * 1.5) * .085 for b in 底 if f > b)
    y = -84 + 13 * u; return (-1.6, y, 13.2 + .8 * u + k), (1.0, y + 118, 18.6 + .8 * u + k * .6), 31.
def 震(i, f):   # 第 i 栋砸到底，这一段街面跟着一跳
    t = f - 底[i]; return 0. if t < 0 else math.exp(-t * .17) * math.sin(t * .95)
def 人(b, p, rz, c, r):
    b0 = MB(b.mats); h = r.uniform(.92, 1.08)
    b0.lathe([(0,0),(.2,0),(.24,.1),(.27,.6),(.33,1.0),(.27,1.35),(.1,1.46),(0,1.48)], (0,0,0), c, 14); b0.lathe([(0,1.42),(.13,1.45),(.2,1.6),(.19,1.75),(.1,1.86),(0,1.88)], (0,0,0), 'awn2' if r.random()<.0 else 'cu1', 14)
    b0.lathe([(0,1.9),(.12,1.88),(.205,1.76),(.21,1.7),(0,1.7)], (0,.03,0), 'dark', 12)
    for i, V in enumerate(b0.V): b0.V[i] = place(V * h * 1.12, p, rz)
    b.V += b0.V; b.L += [l + b.n for l in b0.L]; b.C += b0.C; b.M += b0.M; b.S += b0.S; b.n += b0.n
def 建():
    rng = np.random.default_rng(4); mats = world_mats(); mats['bridge']=clay('bridgem',lin('#b5523c'),rough=.5,bump=0,mottle=.1,scale=2); mats['bulbs']=glow('bulbs',lin('#ffd9a0'),9.); mats['road']=clay('road',lin('#4c4a54'),rough=.55,bump=.2,scale=6); mats['line']=clay('line',lin('#cfc8b6'),rough=.7,bump=0); mats['bank']=clay('bank',lin('#6f6a66'),rough=.8,bump=.2,scale=4)
    G['楼'] = []
    for i,(x,y,rz,w_,d_,n,wl,a,k) in enumerate(楼表):
        B = building(mats,w_,d_,n,fh,100+i,wl,2 if y<30 else 1,.62,pg=.30,pd=.96); G['楼'].append(楼(mats,B,(x,y,0),rz,f"楼{k}",a,seed=i))
    G['塔'] = 塔吊(mats,(30,104,0),-78,H=52,J=34)
    b = MB(mats); b.boxes([(0,30,-.12)],[(22,240,.24)],'road',.02); yy=np.arange(-80,130,6.); b.boxes(np.c_[0*yy,yy,0*yy+.01],[(.28,2.6,.03)],'line',.005)
    for sg in (-1,1): b.boxes([(sg*13.2,30,.1)],[(4.4,240,.4)],'slab',.05); b.boxes([(sg*27,30,-.06)],[(24,240,.2)],'bank',.05)
    # 会跳的：按离哪栋楼近分七组
    组 = [MB(mats) for _ in 楼表]
    def 谁(x,y): return min(range(7), key=lambda i: abs(楼表[i][1]-y)+(0 if 楼表[i][0]*x>0 else 1e3))
    车色 = ['c_red','c_blue','c_white','c_grey','c_green','c_yel']
    for sg in (-1,1):
        y=-66.
        while y<120:
            if rng.random()<.72: city.car(组[谁(sg,y)],(sg*9.4,y,0),90*sg,车色[rng.integers(0,6)],rng)
            y+=5.3+rng.uniform(0,.8)
    LP=[]
    for y in np.arange(-57,125,19):
        for sg in (-1,1): LP.append(city.lamp0(组[谁(sg,y)],(sg*11.6,y+sg*4,.2),9.,-sg))
    for y in np.arange(-56,125,9.5):
        for sg in (-1,1):
            if rng.random()<.8: tree(组[谁(sg,y)],(sg*(14.6+rng.uniform(-.4,.8)),y+rng.uniform(-2,2),.2),rng.uniform(5.,7.4),rng,2.4,620 if y<30 else 260,.32 if y<30 else .5,('leaf1','leaf2','leaf3','leaf4') if rng.random()<.35 else ('leaf1','leaf2','leaf1'),clumps=8)
    for i in range(16):
        sg=rng.choice([-1,1]); 人(组[谁(sg,-60+i*7)],(sg*rng.uniform(12.2,13.6),-58+i*7.+rng.uniform(-2,2),.3),rng.uniform(0,360),['c_red','c_blue','c_white','c_grey','c_green','c_yel','c_pink'][i%7],rng)
    G['组']=[]
    for i,g in enumerate(组):
        if g.n: o=g.obj('grp%d'%i); e=empty('e%d'%i); o.parent=e; G['组'].append((o,楼表[i][8],1 if 楼表[i][0]<0 else -1))
    for i in range(40):     # 街边矮房
        sg=rng.choice([-1,1]); x=sg*rng.uniform(18.5,25); y=rng.uniform(-62,122)
        if any(abs(y-h_[1])<14 and sg*h_[0]>0 for h_ in 楼表): continue
        w_,d_,h_=rng.uniform(4,7),rng.uniform(4,7),rng.uniform(2.8,5.); b.boxes([(x,y,h_/2)],[(w_,d_,h_)],'w%d'%rng.integers(0,5),.15); b.boxes([(x,y,h_+.15)],[(w_+.8,d_+.8,.3)],['awn1','awn2','awn3','trim'][rng.integers(0,4)],.08); b.boxes([(x-sg*w_/2,y-1,1.6)],[(.1,1.6,1.3)],['l1','l2','l4'][rng.integers(0,3)],.02); b.boxes([(x,y-d_/2,1.7)],[(1.8,.1,1.2)],['l1','l2','l3'][rng.integers(0,3)],.02)
    for y0 in (128,238): b.boxes([(0,y0,1.0)],[(700,2.2,5)],'bank',.1); xs=np.arange(-240,240,13.); b.boxes(np.c_[xs,0*xs+y0,0*xs+6.6],[(.7,.7,.7)],'bulbs',.1); b.beam(np.c_[xs,0*xs+y0,0*xs+3.4],np.c_[xs,0*xs+y0,0*xs+6.4],.2,'pole')
    远 = b
    for i in range(70):
        x=rng.uniform(-300,300); y=rng.uniform(246,400); n=int(rng.integers(5,14)+(rng.random()<.25)*rng.integers(4,12)); B=building(mats,rng.uniform(12,26),11,n,fh,300+i,'w%d'%rng.integers(0,5),0,.55,side=False,roof=False); rz=rng.uniform(-30,30)
        for v in B.V: 远.V.append(place(v,(x,y,0),rz).astype(np.float32))
        远.L+=[l+远.n for l in B.L]; 远.C+=B.C; 远.M+=B.M; 远.S+=B.S; 远.n+=B.n
    b.obj('street')
    # 后排的楼，晚一点跟着点
    for i in range(14):
        sg=-1 if i%2 else 1; y=-6+(i//2)*18+rng.uniform(-3,3); x=sg*(56+(i%4)*9+rng.uniform(0,6)); n=int(rng.integers(12,18)); B=building(mats,rng.uniform(16,22),10,n,fh,200+i,'w%d'%rng.integers(0,5),0,.55); G['楼'].append(楼(mats,B,(x,y,0),-sg*rng.uniform(55,80),f"楼{(i//2)%7}",float(rng.uniform(18,30)),z0=.35,z1=.8,晚=7.+(i%3)*1.5))
    city.bridge(mats,(14,126),(82,240),9,46)
    city.mountains('mount',[(560,58,620,[(.5,150,70),(.35,-190,90)],0),(800,125,900,[(.45,-150,95),(.3,-20,70),(.4,330,110)],0),(1150,235,1300,[(.45,90,130),(.42,-330,150),(.3,-90,80),(.4,560,170)],0)])
    wm=clay('water',lin('#27365c'),rough=.13,bump=.3,scale=.3,mottle=0,spec=.9)
    mesh('water',[(-900,120,-2),(900,120,-2),(900,250,-2),(-900,250,-2)],[(0,1,2,3)],wm); g=clay('ground',lin('#55525a'),rough=.9,bump=0); mesh('g1',[(-900,-200,-.3),(900,-200,-.3),(900,128,-.3),(-900,128,-.3)],[(0,1,2,3)],g); mesh('g2',[(-3000,239,-.3),(3000,239,-.3),(3000,4000,-.3),(-3000,4000,-.3)],[(0,1,2,3)],g)
    sky([(-.1,lin('#2a2440')),(0,lin('#ff9a4a')),(.10,lin('#e06a6a')),(.24,lin('#7a5aa8')),(.5,lin('#3f5cb8')),(.9,lin('#20327a'))],strength=1.0,sun_dir=(0,1,.03),sun_col=(1,.45,.16),sun_amt=1.6)
    light('SUN',(-60,300,75),(0,0,0),1.7,lin('#ff8a4a'),14)
    for e in LP[:14]: light('POINT',tuple(e-[0,0,.6]),(0,0,0),2300,lin('#ffb868'),.5)
    light('AREA',(-10,-80,30),(0,20,12),7600,lin('#b9b4ff'),24)
    rest(); G['机']=camera(*机(350)); 
def 摆(f):
    from mathutils import Matrix
    for q in G['楼']: q.摆(f)
    G['塔'].摆(f)
    for o,k,sg in G['组']:
        s=震(k,f); M=Matrix.Identity(4); M[0][2]=.035*s*sg; M[1][2]=.012*s; M[2][3]=.26*abs(s) if f>底[k] else 0.; o.matrix_parent_inverse=M
    看(G['机'],*机(f))
def 灰团(f):
    P=[];R=[];A=[]
    for (x,y,rz,w,d,n,wl,a,k) in 楼表:
        t=f-底[k]+1.5
        if t<=0: continue
        r=np.random.default_rng(900+k); N=46; u=r.uniform(-.62,.62,N)*w; sp=r.uniform(.5,1.4,N); go=1-math.exp(-t*.13); sg=-1 if x<0 else 1
        L=np.c_[u*(1+.25*go),-1.2-7.5*go*sp-r.uniform(0,1.5,N),.5+3.4*go*sp*r.uniform(.2,1.,N)]; P.append(place(L,(x,y,0),rz)); R.append((.9+3.0*go)*r.uniform(.7,1.4,N)); A.append(.34*min(1,t/2.)*math.exp(-t*.07)*r.uniform(.4,1,N))
    return (np.concatenate(P),np.concatenate(R),np.concatenate(A)) if P else None
def 碎(im,z,f,cam):     # 楼腰和楼顶抖下来的细灰、碎屑，落得慢
    h,w=z.shape; o=np.zeros((h,w),np.float32)
    for i,(x,y,rz,w_,d,n,wl,a,k) in enumerate(楼表):
        r=np.random.default_rng(700+k); N=70; t=(f-(底[k]-5)-r.uniform(0,9,N))/24.; H=n*fh; u=np.c_[r.uniform(-.5,.5,N)*w_,0*t-.3,r.uniform(.45,1.,N)*H]
        Q=place(bend(u,H,a*T.nod(f"楼{k}",min(f,底[k])),z0=.3,z1=.7),(x,y,0),rz); Q[:,2]-=np.maximum(t,0)**2*3.6+np.maximum(t,0)*1.; Q[:,0]+=r.normal(0,.5,N)*np.maximum(t,0); X,Y,D,K=投影(Q,*cam,w,h); s=r.uniform(.03,.075,N)
        for j in np.where((t>0)&(Q[:,2]>.2)&(D>8)&(X>2)&(X<w-3)&(Y>2)&(Y<h-3))[0]:
            if z[int(Y[j]),int(X[j])]>D[j]-1.5: cv2.circle(o,(int(X[j]*8),int(Y[j]*8)),max(3,int(s[j]*K[j]*8)),float(r.uniform(.4,.9)),-1,cv2.LINE_AA,3)
    o=cv2.GaussianBlur(o,(0,0),.8*h/1080+.2)[...,None]; return im*(1-o*.6)+np.array([.62,.36,.20],np.float32)*o*.6
def 后期(f, 图, 层):
    z,al=层['深度'],层['透明']; h,w=z.shape; k=h/1080; cam=机(f); loc,ta,lens=cam; hor=.5+(ta[2]-loc[2])/118.*lens/36*16/9
    hor=round(.5+5.4/118.*lens/36*16/9,4); im,sk,y=垫天雾(图,z,al,天(h,w,hor,21,.42),hor)
    g=灰团(f)
    if g: im=灰(im,z,*g,(.66,.40,.27),cam)
    im=碎(im,z,f,cam)
    zz=np.where(sk,900,z); F=88.; coc=np.where(zz>F,(1-F/zz)*5.,(F/np.maximum(zz,1)-1)*6.5); coc+=np.clip(np.abs(y-.50)-.38,0,1)*20; coc=np.clip(coc-.7,0,10)*k; coc=np.where(sk,np.minimum(coc,3*k),coc).astype(np.float32)
    im=post.dof(im,coc,10*k,5); im=飘尘(im,f,70,(1.,.6,.3),.14); im=post.bloom(im,1.,.32,k); return post.finish(post.tone(im,1.15,1.14),f)
