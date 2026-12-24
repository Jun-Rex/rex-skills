"""叠起来的城：一座盘旋着往上摞的城，立在静水和云海里。geometry() 造城，camera(f) 是一条不剪的后退，pick.py 挑亮哪几扇。"""
from kit import *
import os, timeline as TL
from scipy.interpolate import PchipInterpolator
HERE=os.path.dirname(os.path.abspath(__file__)); D2=math.pi/180
C=np.array([1.65,80.]); AX=1.32; WZ=-60.5; SW=5.2      # 山心、横向拉宽、水面、街宽
_R=PchipInterpolator([-80,-62,-46,-30,-14,2,18,34,50,64,72,90],[126,117,104,92,80,71,62.5,54.5,47,41.5,38,30]); HX=64.   # HX 每转一圈升多高，四条街一起盘
_A=PchipInterpolator([-90,-30,10,57,90],[AX,AX,AX-.03,1.08,1.05])
def ax(z): return _A(np.clip(z,-90,90))
def zs(j,al): return -14.05+16*j+HX*np.asarray(al)/(2*math.pi)          # 四条街一起往上盘
def bump(al): al=np.asarray(al); return 6.5*np.sin(2.6*al)*np.sin(al*1.7+.0)+3.5*np.sin(5.3*al)*np.clip(np.abs(al)*2,0,1)
def pos(j,al,dr=0.):
    z=zs(j,al); r=np.maximum(_R(z)+bump(al)*np.clip((_R(z)-20)/60,0,1),6)+dr
    if j==1: r=r-5.*np.exp(-(np.asarray(al)/.17)**4)      # 英雄楼背后让开，别顶进两间屋
    return np.stack([C[0]+r*ax(z)*np.sin(al),C[1]-r*np.cos(al),z],-1)
ZT=57.
def arange(j): return max(-math.pi,(WZ-6+14.05-16*j)*2*math.pi/HX),min(math.pi,(ZT+14.05-16*j)*2*math.pi/HX)
CLEFT=21.5*D2; CW=13.   # 山上一道缝，之字形大台阶从水边一路爬到顶
def mats():
    M=Mats(); a=M.add
    a('glass',(0,0,0),.04); a('stone',(.34,.31,.27),.85,tex=1,p=(.8,.16)); a('stone2',(.27,.25,.23),.88,tex=1,p=(.6,.2)); a('pave',(.10,.095,.09),.5,tex=3,p=(.22,.02)); a('water',(.003,.006,.010),.03,tex=4,p=(.045,1.1))
    for n,c in dict(ochre=(.46,.33,.18),rose=(.42,.24,.18),cream=(.52,.46,.36),sage=(.27,.31,.26),slate=(.24,.27,.31),terra=(.40,.20,.12),ash=(.33,.32,.31),bone=(.55,.51,.44)).items(): a('w_'+n,c,.86,tex=1,p=(1.,.13))
    a('brick',(.34,.17,.11),.85,tex=2); a('brick2',(.25,.15,.12),.85,tex=2); a('trim',(.50,.46,.39),.7,tex=1,p=(1.5,.06)); a('trim2',(.30,.28,.26),.75,tex=1,p=(1.5,.06)); a('frameL',(.52,.49,.43),.5); a('frameD',(.10,.08,.06),.5); a('frameG',(.07,.15,.13),.5)
    a('tileR',(.33,.14,.08),.7,tex=6,p=(.34,)); a('tileS',(.12,.13,.155),.55,tex=6,p=(.34,)); a('copper',(.17,.30,.26),.55,tex=1,p=(1.5,.05)); a('roof',(.13,.125,.12),.9,tex=1,p=(1,.2)); a('metal',(.30,.31,.32),.45,metal=.6); a('iron',(.035,.035,.038),.5); a('wood',(.24,.14,.07),.7,tex=5); a('pot',(.42,.19,.10),.7)
    a('leaf',(.045,.085,.035),.8,tex=1,p=(4,.3)); a('shutG',(.07,.16,.13),.6); a('shutB',(.10,.17,.24),.6); a('shutR',(.27,.09,.06),.6); a('cloR',(.42,.10,.07),.8); a('cloY',(.55,.38,.12),.8); a('cloB',(.10,.17,.27),.8); a('cloW',(.55,.52,.46),.8); a('rock',(.16,.15,.145),.95,tex=1,p=(.5,.5)); a('far',(.05,.055,.07),1.)
    return M
M=mats()
def style(rng,kind=None):
    m=lambda n:M[n]; k=kind or rng.choice(['plaster','brick','stone','kow'],p=[.46,.16,.2,.18]); wall=m('w_'+rng.choice(['ochre','rose','cream','sage','slate','terra','ash','bone'],p=[.17,.13,.19,.09,.1,.12,.1,.1]))
    if k=='brick': wall=m(rng.choice(['brick','brick2']))
    if k=='stone': wall=m(rng.choice(['stone','stone2']))
    arch=bool(rng.random()<(.5 if k=='stone' else .16)); fh=rng.uniform(2.6,2.86); wh=rng.uniform(1.56,1.76); s=dict(wall=wall,wall2=wall if rng.random()<.6 else m('w_bone') if k!='stone' else m('stone'),base=m('stone2'),trim=m(rng.choice(['trim','trim2','stone'],p=[.55,.2,.25])),frame=m(rng.choice(['frameL','frameD','frameG'],p=[.5,.3,.2])),iron=m('iron'),metal=m('metal'),pot=m('pot'),leaf=m('leaf'),brick=m(rng.choice(['brick','brick2','stone2'])),roof=m('roof'),wood=m('wood'),tile=m(rng.choice(['tileR','tileS','copper'],p=[.47,.41,.12])),cloth=m(rng.choice(['cloR','cloY','cloB','cloW'])),
        shut=m(rng.choice(['shutG','shutB','shutR'])) if k=='plaster' and not arch and rng.random()<.6 else None, pitch=rng.uniform(1.66,2.0),ww=rng.uniform(1.18,1.40),wh=wh,sill=fh-wh-rng.uniform(.30,.40),fh=fh,arch=arch,cross=rng.random()<.7,hood=int(rng.integers(0,3)),band=rng.random()<.5,relief=rng.random()<.6,balc=rng.choice([0,.12,.3,.5]),ac=.16 if k=='kow' else .03,corn=rng.choice([0,.8,1.1,1.4],p=[.25,.3,.3,.15]),dent=rng.random()<.45,roofs=[.42,.2,.12,.12,.14])
    if k=='kow': s.update(corn=0,roofs=[.9,.05,.05,0,0],balc=rng.choice([.3,.55]),shut=None)
    if s['shut'] is not None: s['pitch']=max(s['pitch'],2.25)
    return s
def spire(k,F,r,h,mat,ns=8,flare=1.25):
    R=1/math.cos(math.pi/ns); k.lathe(F,[(r*flare*R,-.25),(r*flare*R,0),(r*.78*R,h*.16),(.1,h)],M[mat],ns,a0=math.pi/ns-math.pi/2,smooth=False); k.lathe(sub(F,0,0,h-.3),[(.10,0),(.28,.35),(.10,.7),(.05,.9),(.02,3.2)],M['metal'],8)
def dome(k,F,r,h,mat,lantern=True):
    t=np.linspace(0,math.pi/2*.93,9); k.lathe(F,[(r*1.1,-.35),(r*1.1,0)]+[(r*math.cos(a),h*math.sin(a)) for a in t],M[mat],24)
    if lantern: G=sub(F,0,0,h*.97); q=r*.2; k.lathe(G,[(q*1.3,0),(q*1.3,.25),(q,.25),(q,1.7),(q*1.35,1.75),(q*1.35,1.95),(q*.9,2.5),(.05,3.4),(.03,5.)],M[mat],12)
def tower(k,F,s,nf,rng,roof="spire",st=None,crown=True,rh=None,below=14):
    """方塔，F 是正面左下角。四面有窗，顶上出挑一圈"""
    st=dict(st or style(rng,'stone')); st.update(corn=0,balc=.0,ac=0,shut=None); H=house(k,F,s,s,nf,st,rng,1,True,(True,True),back=False,noroof=True,below=below); c=sub(F,s/2,s/2,H)
    if crown:
        n=int(s/.8); x=(np.arange(n)+.5)*s/n
        for a in range(4): G=sub(c,0,0,0,a*math.pi/2); o=np.ones(n); k.box(G,np.stack([x-s/2-.14,x-s/2+.14,o*(-s/2-.55),o*(-s/2),o*-.75,o*0],1),st['trim'])
        e=s/2+.6; k.box(c,[[-e,e,-e,e,0,.35]],st['trim']); st2=dict(st,arch=True,ww=.95,wh=1.7,sill=.75,fh=3.,pitch=1.7); e=s/2+.45; H2=.35
        for a in range(4): 
            if a!=2: facade(k,sub(c,-e*math.cos(a*math.pi/2)+(-e)*-math.sin(a*math.pi/2),-e*math.sin(a*math.pi/2)+(-e)*math.cos(a*math.pi/2),H2,a*math.pi/2),2*e,1,st2,rng,1)
        k.box(c,[[-e+T,e-T,-e+T,e,H2,H2+3.02],[-e-.2,e+.2,-e-.2,e+.2,H2+3.,H2+3.3]],[st['wall2'],st['trim']]); c=sub(c,0,0,H2+3.3); s=2*e
    if roof=='spire': pyramid(k,c,-s/2,s/2,-s/2,s/2,0,rh or s*2.1,M['tileS'],over=.25,flare=1); k.lathe(sub(c,0,0,(rh or s*2.1)-.3),[(.12,0),(.3,.4),(.1,.8),(.04,1.),(.02,3.6)],M['metal'],8)
    elif roof=='dome': k.lathe(c,[(s*.42,0),(s*.42,1.6),(s*.46,1.7),(s*.46,1.95)],st['trim'],20); dome(k,sub(c,0,0,1.95),s*.43,s*.46,'copper')
    elif roof=='flat': rooftop(k,c,-s/2,s/2,-s/2,s/2,0,st,rng,1,2)
    elif roof=='pyr': pyramid(k,c,-s/2,s/2,-s/2,s/2,0,rh or s*.8,M['tileR'],over=.5)
    return c[2]
def rtower(k,F,r,nf,rng,ns=10,roof='spire',mat='tileS',st=None,rh=None,crown=True):
    st=dict(st or style(rng,'stone')); st.update(corn=0,balc=0,ac=0,shut=None,pitch=2.1); H=drum(k,sub(F,0,0,0),r,ns,nf,st,rng); ring(k,F,r,-.4,.5,.25,st['trim'],ns); c=sub(F,0,0,H)
    if crown: ring(k,c,r-.05,-.6,.95,.75,st['trim'],ns); st2=dict(st,arch=True,ww=.95,wh=1.7,sill=.75,fh=3.); H2=drum(k,sub(c,0,0,.35),r+.5,ns,1,st2,rng); ring(k,sub(c,0,0,.35+H2-.35),r+.5,0,.5,.3,st['trim'],ns); c=sub(c,0,0,.35+H2+.15); r=r+.5
    if roof=='spire': spire(k,c,r,rh or r*3.4,mat,ns)
    elif roof=='dome': dome(k,sub(c,0,0,.2),r*.98,r*1.05,mat)
    return c
def bigarch(k,F,w,H,a,hs,dep,st,rng,top=0,nf=0):
    """巨大的拱门楼：洞宽 2a，拱脚高 hs，后面透空，上面可以再摞几层窗"""
    k.tag+=1; e=1.; zt=hs+a*e+1.2; p=(w-2*a)/2
    k.box(F,[[0,p,.02,dep,-8,zt],[w-p,w,.02,dep,-8,zt]],st['wall2']); k.archtop(F,[w/2],[hs],[a],e,.02,dep,st['wall2'],back=True,K=20,top=1.2)
    th=np.linspace(0,math.pi,22); n=len(th)-1   # 拱券石
    for i in range(n): t=(th[i]+th[i+1])/2; G=F; ca,sa=math.cos(t),math.sin(t); r0,r1=a,a+.75; q=[[w/2+r*math.cos(b),-.14,hs+r*math.sin(b)] for r,b in ((r0,th[i]+.01),(r1,th[i]+.01),(r1,th[i+1]-.01),(r0,th[i+1]-.01))]; k.quad(F,q,st['trim']); q2=[[x,.03,z] for x,_,z in q]; k.quad(F,[q[1],q[2],q2[2],q2[1]],st['trim']); k.quad(F,[q[0],q[3],q2[3],q2[0]],st['trim'])
    k.box(F,[[p-.5,p+.12,-.16,.3,hs-.35,hs],[w-p-.12,w-p+.5,-.16,.3,hs-.35,hs]],st['trim']); nn=max(1,int(zt/st['fh']))
    if p>2.2:
        for x0 in (0,w-p): facade(k,F,p-.6 if x0==0 else p-.6,nn,dict(st,balc=0,hood=0,band=False),rng,1,x0=x0+(0 if x0==0 else .6),z0=.3,y=-T+.02)
    k.box(F,[[-.2,w+.2,-.35,.3,zt-.25,zt+.05],[-.1,w+.1,-.2,.3,zt-.5,zt-.25]],st['trim'])
    facade(k,F,2*a,int((hs+a)//3.1),dict(st,balc=0,hood=0,arch=False,fh=3.1,wh=1.6,sill=.9),rng,1,x0=p,z0=.2,y=dep-.3,blind=.1); k.box(F,[[p,w-p,dep-.1,dep+.2,-2,hs+a]],st['wall2'])
    if nf: return zt+house(k,sub(F,0,0,zt),w,dep,nf,dict(st,balc=.2),rng,1,False,(True,True),below=.1)
    k.box(F,[[0,w,0,dep,zt-.1,zt+.02]],st['roof']); rooftop(k,F,0,w,0,dep,zt,st,rng,1,1.5); return zt
def skybridge(k,F,L,st,rng,nf=1,dep=2.6,e=.32,roof=True):
    """两楼之间的天桥，下面一道扁拱，上面一排窗。F 左端，沿 x 长 L，z=0 是桥面"""
    k.tag+=1; a=L/2-.35; k.archtop(F,[L/2],[-a*e-.5],[a],e,0,dep,st['wall2'],back=True,K=18,top=.5); k.box(F,[[0,.4,0,dep,-a*e-2.2,0],[L-.4,L,0,dep,-a*e-2.2,0],[-.1,L+.1,-.14,dep+.14,-.12,.08]],[st['wall2'],st['wall2'],st['trim']])
    if nf: facade(k,F,L,nf,dict(st,balc=0,ac=0,hood=0),rng,1,z0=.05,blind=0); H=nf*st['fh']; k.box(F,[[T-.05,L,T,dep,.05,H]],st['wall2']); (gable(k,F,0,L,0,dep,H,1.1,0,st['tile'],st['wall'],over=.3) if roof else k.box(F,[[-.05,L+.05,-.1,dep+.1,H-.05,H+.15]],st['trim']))
    else: rail(k,F,0,L,.05,.08,M['iron'],step=.25,th=.05); rail(k,F,0,L,dep-.05,.08,M['iron'],step=.25,th=.05)
def arcade_wall(k,j,al0,al1,rng,hgt,plain=False):
    """街沿下面的挡土墙：一排深拱，拱里有窗；上面是出挑和栏杆"""
    a=np.linspace(al0,al1,400); p=pos(j,a,SW); s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1))]); n=max(1,int(round(s[-1]/4.7))); al=np.interp(np.linspace(0,s[-1],n+1),s,a); q=pos(j,al,SW); st=dict(wall=M['stone2'],trim=M['trim2'])
    for i in range(n):
        d=q[i+1]-q[i]; L=math.hypot(d[0],d[1]); ang=math.atan2(d[1],d[0]); F=fr(q[i][0],q[i][1],min(q[i][2],q[i+1][2]),ang); mid=(al[i]+al[i+1])/2
        if plain or abs(mid)>115*D2: k.box(F,[[-.3,L+.3,0,1.6,-hgt,.05]],st['wall']); continue
        k.box(F,[[-.05,L+.05,1.15,1.7,-hgt,.05],[0,.62,0,1.2,-hgt,-.3],[L-.62,L,0,1.2,-hgt,-.3],[-.05,L+.05,-.02,1.2,-.62,.02],[-.04,L+.04,-.35,.3,-.28,.04]],[M['stone2'],M['stone'],M['stone'],M['stone'],M['trim2']]); aa=L/2-.62; k.archtop(F,[L/2],[-.62-aa],[aa],1.,.0,1.2,M['stone'],K=9)
        x=np.array([.31,L*.5,L-.31]); o=np.ones(3); k.box(F,np.stack([x-.16,x+.16,o*-.3,o*.05,o*-.75,o*-.28],1),M['trim2'])
        t=rng.random(); zt=min(q[i][2],q[i+1][2]); 
        if hgt>7 and t<.80:
            k.tag+=1; h=.85; w=.58; zc=-.62-aa-.55; xs=[L/2] if rng.random()<.4 else [L/2-.75,L/2+.75]
            for r in range(int((hgt-6)//3.2)+1 if hgt<14 else 3):
                for x in xs: k.win(F,[x],[zc-r*3.1],[w],[h],1.10); k.box(F,[[x-w-.12,x+w+.12,1.0,1.16,zc-r*3.1-h-.12,zc-r*3.1-h],[x-w-.09,x-w,1.03,1.16,zc-r*3.1-h,zc-r*3.1+h],[x+w,x+w+.09,1.03,1.16,zc-r*3.1-h,zc-r*3.1+h],[x-w-.09,x+w+.09,1.03,1.16,zc-r*3.1+h,zc-r*3.1+h+.1],[x-.03,x+.03,1.05,1.12,zc-r*3.1-h,zc-r*3.1+h]],M['trim2'])
        if abs(C[0]+0*mid)<1e9 and rng.random()<.45: k.box(F,[[-.02,L+.02,-.28,-.08,.04,.9],[-.05,L+.05,-.33,-.03,.9,1.02]],[M['stone'],M['trim2']])
        else: k.box(F,[[-.14,.14,-.32,-.04,.04,1.15],[-.18,.18,-.36,0,1.15,1.26]],M['trim2']); rail(k,F,.14,L-.14,-.18,.04,M['iron'],step=.3,th=.045)
def deck(k,j,al0,al1):
    a=np.arange(al0,al1+1e-6,1.2*D2); A=pos(j,a,SW); B=pos(j,a,-12.); q=np.stack([A[:-1],A[1:],B[1:],B[:-1]],1); k.me.quads(q,M['pave'])
    E=A.copy(); E[:,2]-=.5; k.me.quads(np.stack([E[:-1],E[1:],A[1:],A[:-1]],1),M['stone2'])
def wallwin(k,F,x,z,hw,hh,y,mat):
    """直接贴在一面大墙上的窗：窗洞用一圈凸框做出深度"""
    x,z=np.atleast_1d(np.asarray(x,float)),np.atleast_1d(np.asarray(z,float)); o=np.ones(len(x)); k.win(F,x,z,hw,hh,y-.03)
    for b in ((-hw-.13,-hw,-hh,hh),(hw,hw+.13,-hh,hh),(-hw-.13,hw+.13,hh,hh+.15),(-.035,.035,-hh,hh)): k.box(F,np.stack([x+b[0],x+b[1],o*(y-(.09 if b[1]<.05 and b[0]>-.05 else .2)),o*y,z+b[2],z+b[3]],1),mat)
    k.box(F,np.stack([x-hw-.2,x+hw+.2,o*(y-.3),o*y,z-hh-.13,z-hh],1),mat)
def zigzag(k,F,w,h,rng):
    """之字大台阶贴着挡土墙。F：墙面下沿中点，local -y 朝外。台阶肚子里也住人"""
    k.tag+=1; n=int(h/2/.24); r=h/2/n; x0,x1=-w/2+1.2,w/2-2.4; o=np.ones(n); z=(np.arange(n)+1)*r; s,S,t=M['trim'],M['stone'],M['trim2']
    def flight(xa,xb,y0,y1,zb):
        X=np.linspace(xa,xb,n+1); lo,hi=np.minimum(X[:-1],X[1:]),np.maximum(X[:-1],X[1:]); k.box(F,np.stack([lo,hi+.02,o*y0,o*y1,o*-3.,zb+z],1),s); k.box(F,np.stack([lo,hi,o*(y0-.25),o*y0,o*-3.,zb+z-.05],1),S)
        d=math.copysign(1,xb-xa); q=[[xa,y0-.12,zb+1.0],[xb,y0-.12,zb+h/2+1.0]]; k.beam(F,[q[0]],[q[1]],.20,s); k.beam(F,[[xa,y0-.18,zb-.15]],[[xb,y0-.18,zb+h/2-.15]],.34,t); p=X[::2]; m=len(p); k.box(F,np.stack([p-.06,p+.06,np.full(m,y0-.18),np.full(m,y0-.06),np.interp(p,X if d>0 else X[::-1],(zb+np.arange(n+1)*r) if d>0 else (zb+np.arange(n+1)*r)[::-1]),np.interp(p,X if d>0 else X[::-1],(zb+np.arange(n+1)*r) if d>0 else (zb+np.arange(n+1)*r)[::-1])+.98],1),s)
        for zz in np.arange(1.4,h,2.75):
            xs=np.arange(min(xa,xb)+.9,max(xa,xb)-.5,1.85); top=zb+(xs-xa)/(xb-xa)*h/2; xs=xs[(top>zz+1.75)&(zz>zb-.2-(0 if zb==0 else 1.0))]
            if len(xs): wallwin(k,F,xs,np.full(len(xs),zz),.56,.80,y0-.25,s)
    flight(x0,x1,-5.0,-2.5,0.); flight(x1,x0,-2.45,0.,h/2)
    k.box(F,[[x1,x1+2.4,-5.0,0,-3,h/2],[x1-.1,x1+2.5,-5.3,.1,h/2-.35,h/2]],[S,t]); rail(k,F,x1,x1+2.4,-5.,h/2,M['iron'],step=.25,th=.05); wallwin(k,F,[x1+1.2]*2,[1.6,4.6],.6,.85,-5.0,s)
    k.box(F,[[x0-2.2,x0,-2.45,.3,-3,h],[x0-2.3,x0+.1,-2.75,.1,h-.35,h]],[S,t]); rail(k,F,x0-2.2,x0,-2.45,h,M['iron'],step=.25,th=.05); wallwin(k,F,[x0-1.1]*5,np.arange(5)*2.9+1.6,.6,.85,-2.45,s)
def hero(k,rng):
    """英雄楼。小水獭和那个人两间屋的位置留空"""
    k.tag=1; F=fr(0,0,0,0); x0,x1,d=-5.2,8.6,8.; st=style(np.random.default_rng(5),'plaster'); st.update(wall=M['w_ochre'],wall2=M['w_ochre'],trim=M['trim'],frame=M['frameL'],shut=M['shutG'],arch=False,cross=True,hood=2,band=True,relief=True,balc=0.,ac=.0,corn=1.4,dent=True,tile=M['tileS'],fh=3.2,wh=1.62,sill=.85)
    fl=-1.25; zb=fl-3*3.2-3.5+.3; cols=[(-3.75,1.05),(-1.75,1.0),(-.02,1.0),(1.72,1.0),(3.42,1.0),(5.12,1.0),(7.0,1.05)]
    ground(k,sub(F,x0,0,-14.35),x1-x0,st,rng,3.5)
    facade(k,sub(F,0,0,0),x1-x0,3,st,rng,2,x0=x0,z0=-10.85,cols=cols,balc=.0,blind=0)     # 下面三层
    facade(k,sub(F,0,0,0),x1-x0,3,st,rng,2,x0=x0,z0=fl+3.2,cols=cols,balc=.0,blind=0)     # 上面三层
    # 这一层：两扇大窗，旁边各一扇小窗。两间屋从 -1.6 到 5.05 留空
    z0,z1=fl,fl+3.2; w=st['wall']; tr=st['trim']
    def hole(xc,zc,hw,hh): return xc-hw,xc+hw,zc-hh,zc+hh
    A=hole(0,0,.85,.675); B=hole(3.3,.05,.95,.75); S=[(-3.75,1.05),(7.0,1.05)]; zs0,zs1=z0+st['sill'],z0+st['sill']+st['wh']
    k.box(F,[[x0,-3.75-.525,0,T,z0,z1],[-3.75+.525,A[0],0,.22,z0,z1],[A[1],B[0],0,.22,z0,z1],[B[1],7-.525,0,.22,z0,z1],[7.525,x1,0,T,z0,z1],[A[0],A[1],0,.22,z0,A[2]],[A[0],A[1],0,.22,A[3],z1],[B[0],B[1],0,.22,z0,B[2]],[B[0],B[1],0,.22,B[3],z1]]+[[c-.525,c+.525,.035,T,a,b] for c,_ in S for a,b in ((z0,zs0),(zs1,z1))],w)
    for (a,b,c,e) in (A,B): k.box(F,[[a-.14,b+.14,-.16,.05,c-.13,c],[a-.13,a,-.05,.04,c,e+.13],[b,b+.13,-.05,.04,c,e+.13],[a,b,-.05,.04,e,e+.13],[a-.2,b+.2,-.22,.04,e+.13,e+.24]],tr)
    for c,_ in S: facade(k,F,1.05+.02,1,dict(st,shut=None,band=False),rng,2,x0=c-.535,z0=z0,cols=[(c,1.05)],blind=0,balc=0)
    k.box(F,[[x0-.02,x1+.02,-.07,.05,z0-.13,z0+.03],[x0-.02,x1+.02,-.07,.05,z1-.13,z1+.03]],tr)
    # 楼体，给两间屋让开
    zt=fl+4*3.2; m=st['wall2']; k.box(F,[[x0+T,x1-T,T,d,-20,z0-.25],[x0+T,x1-T,T,d,z1-.0,zt],[x0+T,-1.62,T,d,z0-.25,z1],[5.07,x1-T,T,d,z0-.25,z1],[-1.62,5.07,3.75,d,z0-.25,z1]],m); k.box(F,[[x0,x0+T,T,d,-20,zt],[x1-T,x1,T,d,-20,zt]],w)
    cornice(k,F,x0,x1,0,zt,st,rng,1.5)
    # 右上角一座小塔楼，左边孟莎顶
    H=zt; W=x1-x0; G=sub(F,x0,0,0); st2=dict(st,balc=0,corn=.8,shut=None)
    h=2.8; s=.9; A4=[[-.1,-.1],[W-4.6,-.1],[W-4.6,d],[-.1,d]]; B4=[[s,s],[W-4.6,s],[W-4.6,d-s],[s,d-s]]
    for i in range(4): j=(i+1)%4; k.quad(G,[A4[i]+[H],A4[j]+[H],B4[j]+[H+h],B4[i]+[H+h]],st['tile'])
    k.box(G,[[s-.12,W-4.6,s-.12,d-s,H+h-.05,H+h+.12]],tr)
    for x in (1.9,4.6,7.3): dormer(k,G,x,.12,H+.4,st)
    chimney(k,G,1.6,4,H+h,1.6,st,rng,4); tank(k,G,6.2,4.6,H+h,st,rng,1.15,1.6); tower(k,sub(G,W-4.6,-.05,H-3.4),4.6,1,rng,"spire",st2,rh=7.5,below=.1)
def rooms_clear(k):
    """两间屋的净空里不许有东西"""
    c=np.concatenate(k.bc); h=np.concatenate(k.bh); r=np.concatenate(k.br); e=np.abs(np.cos(r)),np.abs(np.sin(r)); ex=np.stack([h[:,0]*e[0]+h[:,1]*e[1],h[:,0]*e[1]+h[:,1]*e[0],h[:,2]],1)
    for lo,hi in (((-1.55,.23,-1.25),(1.45,3.2,1.55)),((1.85,.23,-1.45),(5.0,3.6,1.6))): bad=((c-ex<np.array(hi)-.02)&(c+ex>np.array(lo)+.02)).all(1); assert not bad.any(),(lo,c[bad][:4],h[bad][:4])
TOW=[(-1,-37,'sq',7.0,7,'flat'),(-1,49,'rd',4.2,6,'dome'),(0,-58,'sq',7.5,9,'pyr'),(0,60,'sq',6.6,8,'flat'),(1,-30,'rd',4.4,6,'dome'),(1,43,'sq',6.0,8,'pyr'),(2,-55,'sq',5.8,8,'flat'),(2,64,'rd',3.9,7,'dome'),(3,33,'sq',5.4,6,'flat'),(4,-48,'rd',3.9,6,'dome')]
def geometry(seed=7):
    k=Kit(); rng=np.random.default_rng(seed); hero(k,np.random.default_rng(11)); nh=k.tag
    for j in range(-4,8):
        lo,hi=arange(j)
        if lo>=hi: continue
        g=[]; a=np.linspace(max(lo,-112*D2),min(hi,112*D2),3000)
        if a[0]>=a[-1]: 
            arcade_wall(k,j,lo,hi,rng,18); deck(k,j,lo,hi); continue
        p=pos(j,a); s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1))]); S=lambda al:float(np.interp(al,a,s)); Ainv=lambda q:float(np.interp(q,s,a))
        occ=[(S(CLEFT)-CW/2,S(CLEFT)+CW/2)]
        if j==0: x=p[:,0]; occ.append((float(np.interp(-5.25,x,s)),float(np.interp(8.65,x,s))))
        for (tj,ta,ty,ts,tn,tr) in TOW:
            if tj==j and a[0]<ta*D2<a[-1]: w=ts if ty=='sq' else ts*2; c=S(ta*D2); occ.append((c-w/2-.2,c+w/2+.2)); al=Ainv(c); P=pos(j,al); 
            else: continue
            if P[2]<WZ+1.5: continue
            tg=pos(j,al+.01)-pos(j,al-.01); ang=math.atan2(tg[1],tg[0]); r2=np.random.default_rng(900+tj*50+ta)
            if ty=='sq': tower(k,sub(fr(*P,ang),-ts/2,-.5,0),ts,tn,r2,tr)
            else: rtower(k,sub(fr(*P,ang),0,ts*.8,0),ts,tn,r2,10,tr,'tileS' if tr=='spire' else 'copper')
        if j==1: c=S(-15.5*D2); occ.append((c-8.2,c+8.2)); al=Ainv(c); P=pos(j,al); tg=pos(j,al+.01)-pos(j,al-.01); r2=np.random.default_rng(77); bigarch(k,sub(fr(*P,math.atan2(tg[1],tg[0])),-8,0,0),16,0,4.6,6.5,7.5,style(r2,'stone'),r2,nf=2)
        occ.sort(); q=0.; i=0
        while q<s[-1]-5:
            rr=np.random.default_rng((seed,j+9,i)); i+=1; w=rr.uniform(5.6,11.5); nxt=[o for o in occ if o[1]>q+1e-3]
            if nxt and nxt[0][0]<=q+.01: q=nxt[0][1]+.05; continue
            if nxt and q+w>nxt[0][0]-.05:
                w2=nxt[0][0]-.05-q
                if w2<3.4: q=nxt[0][1]+.05; continue
                w=w2 if w2<12.5 else w2/2
            aL,aR=Ainv(q),Ainv(q+w); PL,PR=pos(j,aL),pos(j,aR); q+=w+(rr.uniform(.8,2.) if rr.random()<.16 else .02); z=min(PL[2],PR[2])
            if z<WZ+1.: continue
            d=PR-PL; ang=math.atan2(d[1],d[0]); w=math.hypot(d[0],d[1]); am=(aL+aR)/2; st=style(rr); dep=rr.uniform(7.4,9.); push=rr.choice([0,0,.5,1.,-.6]); hv=.5+.5*math.sin(am*7+j*2.1)+rr.normal(0,.35); tall=math.sin(am*5.3+j*1.7)+rr.normal(0,.5); nf=2 if tall<-1.35 else 3 if tall<-.35 else 4 if tall<1.0 else 5 if tall<1.5 else 7; stack=int(rr.random()<.42); xm=(PL[0]+PR[0])/2
            if j<0 and abs(xm)<15: nf=min(nf,3); stack=0
            house(k,sub(fr(PL[0],PL[1],z,ang),0,-push,-.15),w,dep+push,nf,st,rr,1,gnd=2 if rr.random()<.22 else 1,sides=(True,True),stack=stack,roof='flat' if stack else None)
        arcade_wall(k,j,lo,hi,rng,18); deck(k,j,lo,hi)
        if zs(j,CLEFT)>WZ-12 and zs(j+1,CLEFT)<ZT:   # 之字台阶
            P=pos(j+1,CLEFT,SW); tg=pos(j+1,CLEFT+.01)-pos(j+1,CLEFT-.01); zigzag(k,fr(P[0],P[1],float(zs(j,CLEFT)),math.atan2(tg[1],tg[0])),CW,16.,rng)
        if j in (0,1,3): 
            P=pos(j,CLEFT,-1.); tg=pos(j,CLEFT+.01)-pos(j,CLEFT-.01); r2=np.random.default_rng(40+j); skybridge(k,sub(fr(P[0],P[1],float(zs(j,CLEFT))+8.4,math.atan2(tg[1],tg[0])),-CW/2-.4,0,0),CW+.8,dict(style(r2,'stone'),arch=True),r2,nf=1)
    summit(k); base(k,rng); outskirts(k); rooms_clear(k); return k,nh
def helix(k,F,phi0,phi1,r0,r1,z0,z1,st,rng,open_from,hp=7.6,W=3.4):
    """通天塔的上半截：一条带拱廊的坡道盘上去，最后一段拱后面透空，露出月亮，停在没盖完的地方"""
    s=0; ph=phi0; i=0; k.tag+=1
    while ph<phi1:
        t=(ph-phi0)/(phi1-phi0); r=r0+(r1-r0)*t; dp=4.9/r; p2=ph+dp; r2=r0+(r1-r0)*(p2-phi0)/(phi1-phi0); z=z0+(z1-z0)*t; A=(r*math.sin(ph),-r*math.cos(ph)); B=(r2*math.sin(p2),-r2*math.cos(p2)); L=math.hypot(B[0]-A[0],B[1]-A[1]); ang=math.atan2(B[1]-A[1],B[0]-A[0]); G=sub(F,A[0],A[1],z,ang); op=t>open_from; m=st['wall']; back=math.cos(ph)<-.35
        aa=L/2-.62; h=hp-1.3; dep=1.5 if op else .55
        jag=op and rng.random()<.22; H=hp if not jag else hp*rng.uniform(.35,.8)
        k.box(G,[[0,.62,0,dep,-1.2,H],[L-.62,L,0,dep,-1.2,H],[.1,.52,-.28,.02,-1.2,H]],[m,m,st['trim']])
        if not jag:
            k.archtop(G,[L/2],[h-aa],[aa],1.,.02,dep,m,back=True,K=10,top=hp-h); k.box(G,[[-.03,L+.03,-.42,.2,hp-.5,hp-.12],[-.03,L+.03,-.25,.2,hp-.85,hp-.5]],st['trim'])
            k.box(G,[[-.02,L+.02,-.22,-.02,hp-.12,hp+.85],[-.04,L+.04,-.28,.04,hp+.85,hp+.98]],[m,st['trim']])
        k.box(G,[[-.05,L+.05,0,W+1.,-1.3,.02]],m)
        if not op:
            k.box(G,[[-.2,L+.2,dep+.5,dep+1.2,-1,hp]],st['wall2']); xs=[L/2-.72,L/2+.72] if L>4.2 else [L/2]
            if not back:
                for x in xs: [ (k.win(G,[x],[zc],[.58],[.92],dep+.47),k.box(G,[[x-.7,x+.7,dep+.35,dep+.52,zc-1.05,zc-.92],[x-.68,x-.58,dep+.4,dep+.52,zc-.92,zc+.92],[x+.58,x+.68,dep+.4,dep+.52,zc-.92,zc+.92],[x-.68,x+.68,dep+.4,dep+.52,zc+.92,zc+1.02],[x-.03,x+.03,dep+.4,dep+.46,zc-.92,zc+.92]],st['trim'])) for zc in (2.0,4.7)]
            k.box(G,[[-.1,L+.1,0,W+1.2,hp-.3,hp-.05]],m)
        ph=p2; i+=1
    return (A[0],A[1],z)
def crane(k,F,h,jib,cj,sw,mat,load=8.):
    """塔吊：桁架塔身、吊臂、拉索、吊着一间还没装上去的小屋。sw 吊臂转角"""
    e=.8; n=int(h/1.7); z=np.linspace(0,h,n+1); c=[(-e,-e),(e,-e),(e,e),(-e,e)]
    for x,y in c: k.beam(F,[[x,y,-2]],[[x,y,h]],.2,mat)
    for i in range(4):
        (xa,ya),(xb,yb)=c[i],c[(i+1)%4]; o=np.ones(n); k.beam(F,np.stack([o*xa,o*ya,z[:-1]],1),np.stack([o*xb,o*yb,z[1:]],1),.09,mat); k.beam(F,np.stack([o*xa,o*ya,z[1:]],1),np.stack([o*xb,o*yb,z[1:]],1),.09,mat)
    G=sub(F,0,0,h,sw); k.box(G,[[-1.1,1.1,-1.1,1.1,0,.5],[1.0,2.6,-1.9,-.5,-.4,1.6]],mat); top=6.5; k.beam(G,[[-.6,-.6,.5],[.6,-.6,.5],[.6,.6,.5],[-.6,.6,.5]],[[0,0,top]]*4,.16,mat)
    for L,sg in ((jib,1),(cj,-1)):
        m=int(L/1.5); x=np.linspace(0,L,m+1)*sg; o=np.ones(m+1); t=np.linspace(1.3,.7,m+1) if sg>0 else o*.9
        for y in (-.55,.55): k.beam(G,[[0,y,.8]],[[L*sg,y,.8]],.15,mat)
        k.beam(G,np.stack([x[:-1],0*x[1:],.8+t[:-1]],1),np.stack([x[1:],0*x[1:],.8+t[1:]],1),.14,mat)
        for y in (-.55,.55): xm=(x[:-1]+x[1:])/2; tm=(t[:-1]+t[1:])/2; k.beam(G,np.stack([x[:-1],o[1:]*y,o[1:]*.8],1),np.stack([xm,0*xm,.8+tm],1),.07,mat); k.beam(G,np.stack([xm,0*xm,.8+tm],1),np.stack([x[1:],o[1:]*y,o[1:]*.8],1),.07,mat)
        k.beam(G,[[0,0,top]],[[L*sg*.72,0,1.9]],.07,mat); k.beam(G,[[0,0,top]],[[L*sg*.98,0,1.6]],.06,mat)
    k.box(G,[[-cj,-cj+2.4,-.8,.8,-1.3,.8]],M['stone2']); xl=jib*.7; k.beam(G,[[xl-.25,0,.7],[xl+.25,0,.7]],[[xl-.1,0,-load],[xl+.1,0,-load]],.05,mat)
    q=1.5; k.beam(G,[[xl,0,-load]]*4,[[xl-q,-q,-load-1.8],[xl+q,-q,-load-1.8],[xl+q,q,-load-1.8],[xl-q,q,-load-1.8]],.05,mat); H=sub(G,xl,0,-load-4.4); k.box(H,[[-q,q,-q,q,0,2.6],[-q-.15,q+.15,-q-.15,q+.15,2.6,2.75]],[M['w_cream'],M['roof']]); k.box(H,[[-.5,.5,-q-.03,q+.03,.7,2.0]],M['iron'])
def aqueduct(k,F,L,n,zb,rng,w=2.6,tiers=2,st=None):
    """高架引水桥，两层细高的拱，全透空。F 左端桥面，zb 是脚下的深度（负）"""
    k.tag+=1; m=M['stone']; t=M['trim2']; p=L/n; a=p/2-.75; h1=zb*.42; x=np.arange(n+1)*p; o=np.ones(n+1)
    k.box(F,np.stack([x-.75,x+.75,o*0,o*w,o*(zb-4),o*-.2],1),m); k.box(F,np.stack([x-1.,x+1.,o*-.35,o*(w+.35),o*(zb-4),o*(h1-1.)],1),m)
    c=x[:-1]+p/2; k.archtop(F,c,np.full(n,-1.1-a),np.full(n,a),1.,0,w,m,back=True,K=12,top=.9); 
    if tiers>1: a2=a-.25; k.archtop(F,c,np.full(n,h1-1.-a2),np.full(n,a2),1.,-.2,w+.2,m,back=True,K=12,top=1.); k.box(F,np.stack([c-a,c+a,o[1:]*-.3,o[1:]*(w+.3),o[1:]*(h1-.2),o[1:]*(h1+.15)],1),t)
    k.box(F,[[-.8,L+.8,-.25,w+.25,-.35,.05],[-.8,L+.8,-.1,.12,.05,.95],[-.8,L+.8,w-.12,w+.1,.05,.95]],[t,m,m])
def summit(k):
    r=np.random.default_rng(3); st=dict(style(r,'stone'),wall=M['stone'],wall2=M['stone'],trim=M['trim'],arch=True,balc=0,ac=0,shut=None,corn=0,fh=3.2,wh=1.8,sill=.8,ww=1.15,hood=1,band=True)
    F=fr(C[0]+2,C[1],0,0); Rp=float(_R(ZT))+SW+.6; helix(k,F,-math.pi,math.pi-.02,Rp,Rp,ZT-7.55,ZT-7.55,st,r,9.); k.lathe(F,[(Rp-2,ZT-22),(Rp-2,ZT-7),(Rp+.0,ZT-7),(Rp+.0,ZT+.04),(4,ZT+.04)],M['stone'],72)
    p0,p1=-1.6,2*math.pi*4.08; R0,R1,Z0,Z1=37.5,17.,ZT-1.5,ZT+8.4*4.33
    e=helix(k,F,p0,p1,R0,R1,Z0,Z1,st,r,.70)
    # 塔心，跟着坡道收
    n=30; t=np.linspace(0,1,n); prof=[]
    for i in range(6): z=ZT+8.4*i; tt=(z-Z0)/(Z1-Z0); prof+=[(R0+(R1-R0)*tt-3.4,z-4),(R0+(R1-R0)*tt-3.4,z+4.)]
    prof=prof[:7]; prof.append((0,prof[-1][1])); k.lathe(F,prof,M['stone2'],40)
    zt=prof[-1][1]
    # 塔心顶上还在盖的几截墙、脚手架
    for i,(ang,h) in enumerate(((-.9,6.),(-.2,9.),(.6,4.5),(1.3,7.5))): G=sub(F,9*math.sin(ang),-9*math.cos(ang),zt,ang); house(k,sub(G,-3,0,-.1),6.4,5,int(h//3),dict(st,balc=0),r,1,False,(True,True),'flat',0,below=.1)
    crane(k,sub(F,-7,2,zt-2),27,27,9,.12,M['iron'],8.); crane(k,sub(F,9,5,zt-3),17,19,7,2.75,M['iron'],5.)
def n1(x,s): 
    """一维平滑噪声，固定种子"""
    r=np.random.default_rng(s).uniform(-1,1,512); i=np.floor(x).astype(int); f=x-i; f=f*f*(3-2*f); return r[i%512]*(1-f)+r[(i+1)%512]*f
def boat(k,x,y,a,L=6.,mast=False):
    F=fr(x,y,WZ,a); t=np.linspace(-1,1,9); w=.22*L*np.sqrt(np.clip(1-np.abs(t)**2.6,0,1)); X=t*L/2; zt=.55+.5*np.abs(t)**3; A=np.stack([X,w,zt],1); B=np.stack([X*.86,w*.45,np.full(9,-.3)],1); C_=B*[1,-1,1]; D=A*[1,-1,1]
    for p,q in ((A,B),(C_,D)): k.quad(F,np.stack([p[:-1],p[1:],q[1:],q[:-1]],1),M['wood'])
    k.quad(F,np.stack([A[:-1]-[0,0,.2],D[:-1]-[0,0,.2],D[1:]-[0,0,.2],A[1:]-[0,0,.2]],1),M['wood']); k.box(F,[[-L*.18,L*.12,-.55,.55,.3,1.5],[-L*.2,L*.14,-.65,.65,1.5,1.6]],[M['w_sage'],M['roof']])
    if mast: k.beam(F,[[L*.2,0,0]],[[L*.2,0,L*1.05]],.12,M['wood']); k.beam(F,[[L*.2,0,L*1.0]]*2,[[-L*.45,0,.8],[L*.49,0,.9]],.03,M['iron']); k.beam(F,[[L*.18,0,L*.25]],[[-L*.32,0,L*.32]],.1,M['wood'])
def base(k,rng):
    a=np.linspace(-math.pi,math.pi,721); rq=_R(WZ+3)+bump(a)+SW+2+5.*n1(a*7+40,3)+2.2*n1(a*19+90,4)+4.*(n1(a*13+7,8)>.45)
    def el(r,z,al=a): return np.stack([C[0]+r*AX*np.sin(al),C[1]-r*np.cos(al),np.full(al.shape,z)],-1)
    A=el(rq,WZ+1.7); B=el(60,WZ+1.7); k.me.quads(np.stack([A[:-1],A[1:],B[1:],B[:-1]],1),M['pave']); E=A.copy(); E[:,2]=WZ-2; k.me.quads(np.stack([E[:-1],E[1:],A[1:],A[:-1]],1),M['stone2'])
    d=np.diff(A,axis=0); L=np.hypot(d[:,0],d[:,1]); m=(A[:-1]+A[1:])/2; g=np.abs(a[:-1])<2.; ang=np.arctan2(d[:,1],d[:,0]); k.bc.append(m[g]+[0,0,.06]); k.bh.append(np.stack([L[g]/2+.1,np.full(g.sum(),.32),np.full(g.sum(),.26)],1)); k.bm.append(np.full(g.sum(),M['trim2'])); k.br.append(ang[g])
    # 礁石：岸边一圈乱石
    r=np.random.default_rng(66); al=r.uniform(-1.9,1.9,420); al=np.r_[al,r.normal(-1.25,.12,60),r.normal(1.3,.12,60)]
    for x in al:
        R=np.interp(x,a,rq)+r.uniform(-.5,5.5)**1.0; P=el(R,WZ,np.array([x]))[0]; s=r.uniform(.6,2.6); v=r.normal(0,1,(14,3)); v/=np.linalg.norm(v,axis=1,keepdims=True); v*=r.uniform(.7,1.15,(14,1))*np.array([s*1.3,s,s*.75])
        from scipy.spatial import ConvexHull; k.tri(fr(P[0],P[1],P[2]+r.uniform(-.5,.3),r.uniform(0,6)),v,ConvexHull(v).simplices,M['rock'])
    # 靠水的一排房子
    s=np.concatenate([[0],np.cumsum(L)]); q=0; i=0
    while q<s[-1]:
        rr=np.random.default_rng((5,i)); i+=1; w=rr.uniform(6,11.5); al=float(np.interp(q+w/2,s,a)); q+=w+(.05 if rr.random()<.8 else rr.uniform(1,3))
        if abs(al)>105*D2 or abs(al-GATE)<4.2*D2: continue
        r0=float(_R(WZ+3)+bump(al))+SW+1.; P0,P1=el(np.array([r0]),WZ+1.7,np.array([al]))[0],el(np.array([r0]),WZ+1.7,np.array([al+.01]))[0]; an=math.atan2(*(P1-P0)[[1,0]]); st=style(rr); house(k,sub(fr(*P0,an),-w/2,rr.uniform(-1.5,.5),-.1),w,9,int(rr.integers(2,5)),st,rr,1,gnd=1 if rr.random()<.7 else 2,stack=int(rr.random()<.4),roof=None if rr.random()<.6 else 'flat')
    # 栈桥和船
    for x,Lp in ((-62,17),(-33,12),(6,15),(37,20),(58,13),(-80,14)):
        P=el(np.interp(x*D2,a,rq)-1,WZ,np.array([x*D2]))[0]; G=fr(P[0],P[1],WZ,x*D2*.75); n=int(Lp/2.6); y=-np.arange(1,n+1)*2.6; o=np.ones(n); k.box(G,[[-1.3,1.3,-Lp,1,.95,1.15]],M['wood'])
        for sx in (-1.2,1.2): k.box(G,np.stack([o*sx-.13,o*sx+.13,y-.13,y+.13,o*-3,o*1.75],1),M['wood'])
    for x,y,an,L_,ms in ((-70,-98,.4,8,True),(-18,-88,2.7,6,False),(28,-104,-.3,9.5,True),(60,-72,.9,6,False),(8,-128,.15,5,False),(-105,-60,1.4,7,True),(92,-52,-.6,8,True),(-44,-132,-.25,5.5,False)): boat(k,x,y,an,L_,ms)
GATE=-13*D2
def outskirts(k):
    """山外面的东西：左边高架拱桥连着海里的一座塔，正面一条长堤通到城门，右边两座小岛"""
    r=np.random.default_rng(81); st=dict(style(r,'stone'),wall=M['stone'],wall2=M['stone'])
    # 城门和长堤
    a=np.array([GATE]); P=np.array([C[0]+(_R(WZ+3)+SW+4.5)*AX*math.sin(GATE),C[1]-(_R(WZ+3)+SW+4.5)*math.cos(GATE)]); G=fr(P[0],P[1],WZ+1.6,GATE*.8); bigarch(k,sub(G,-7.5,-1,0),15,0,3.6,6.0,8.5,st,r,nf=2)
    p0=np.array([-112.,-168.]); p1=P-np.array([1.,1.5]); d=p1-p0; L=math.hypot(*d); an=math.atan2(d[1],d[0]); F=fr(p0[0],p0[1],WZ+7.5,an); aqueduct(k,sub(F,0,-3.2,0),L,15,-7.5,r,w=6.4,tiers=1)
    for t,w,nf in ((.30,8.5,3),(.66,7.5,2)): house(k,sub(F,L*t-w/2,-2.6,0),w,5.2,nf,style(np.random.default_rng(int(t*100)),'plaster'),r,1,gnd=2,back=False,roof='hip' if t<.5 else 'gable',below=5)
    # 高架拱桥
    al=-74*D2; P=pos(-1,al); q0=np.array([-176.,30.]); q1=np.array([P[0]+3,P[1]-2]); d=q1-q0; L=math.hypot(*d); an=math.atan2(d[1],d[0]); zd=float(P[2])+3; aqueduct(k,fr(q0[0],q0[1],zd,an),L,max(5,int(L/8.2)),-(zd-WZ),r,w=3.2,tiers=2)
    rtower(k,fr(q0[0]-3,q0[1]+1.5,WZ,0),6.0,int((zd-WZ)/2.8)+3,np.random.default_rng(4),10,'dome','copper'); 
    # 右边小岛
    for cx,cy,h,sd in ((158,22,9,1),(136,-52,5,2)):
        rr=np.random.default_rng(sd+300)
        for i in range(26): v=rr.normal(0,1,(16,3)); v/=np.linalg.norm(v,axis=1,keepdims=True); s=rr.uniform(2,5); v*=np.array([s*1.5,s*1.2,s*.9]); from scipy.spatial import ConvexHull; b=rr.uniform(0,6.28); R=rr.uniform(0,h*1.2); k.tri(fr(cx+R*1.3*math.cos(b),cy+R*math.sin(b),WZ+rr.uniform(-1.5,h*.22),b),v,ConvexHull(v).simplices,M['rock'])
        n=5 if sd==1 else 3
        for i in range(n): w=rr.uniform(5,7.5); house(k,fr(cx-h*1.4+i*h*2.6/n+rr.uniform(-1,1),cy-4+rr.uniform(-2,3),WZ+h*.28+rr.uniform(0,2),rr.uniform(-.25,.25)),w,6.5,int(rr.integers(2,4)),style(rr),rr,1,stack=int(sd==1),below=8)
        if sd==1: tower(k,fr(cx-2,cy+4,WZ+4,.1),5.2,10,rr,'pyr')
def scene(k):
    me=k.flush(); me.quads([[(-2200,-900,WZ),(2200,-900,WZ),(2200,2600,WZ),(-2200,2600,WZ)]],M['water']); return me
# ── 镜头：一直往后退，44 帧之前贴着窗，288 帧停死 ──
KF=np.array([ # 帧, 距离(到 y=0), x, z, 看点x, 看点y, 看点z, 视角
 [0,2.6,.15,.12,.05,1.2,-.02,40],[44,2.6,.15,.12,.05,1.2,-.02,40],[50,2.65,.16,.12,.06,1.2,-.02,40],[62,7.0,1.2,.2,1.55,1,0,48],[70,14.5,1.6,.3,1.7,1,-.2,55],[76,22,1.4,.4,1.75,1,-.5,57],[86,36,-.5,.5,1.8,2,-1.,59],[98,55,-3,0,2.0,4,-1.0,60],[110,73,-6,-1.,2.5,8,-.5,60],[122,90,-9,-2.5,2.6,12,0,60],[134,110,-12,-4.5,2.2,18,0,60],[168,160,-18,-10,0,30,2,60],[204,211,-22,-15,-4,40,1.5,60],[240,250,-24,-18.5,-9,46,1,60],[270,275,-25,-20,-12,48,3,60],[279,276,-25,-20,-12,48,3,60],[300,276,-25,-20,-12,48,3,60]],float)
# 重排退的快慢：路线不变（不会撞墙），前面贴着小水獭和那个人多停一会儿，炸开的时候才让整座山露出来
SPEED=np.array([[0,2.50],[44,2.60],[52,2.85],[62,5.2],[71,7.4],[81,9.8],[93,15.5],[107,25],[121,37],[136,54],[150,76],[166,106],[184,143],[206,185],[232,226],[258,262],[277,276],[300,276]],float)
def _warp(k):
    q=PchipInterpolator(np.log(KF[1:-2,1][1:]),KF[1:-2,2:][1:],axis=0); d=SPEED[:,1]; v=q(np.log(np.clip(d,2.65,275))); return np.c_[SPEED[:,0],d,v]
KF=_warp(KF)
def _bake():
    f=np.arange(-40,340,.25); P=[]
    for c in range(1,8): v=np.log(KF[:,c]) if c==1 else KF[:,c]; P.append(PchipInterpolator(KF[:,0],v)(np.clip(f,0,300)))
    from scipy.ndimage import gaussian_filter1d; P=np.stack([gaussian_filter1d(p,4.*3.0) for p in P],1); P[:,0]=np.exp(P[:,0]); return f,P
_CF,_CP=_bake(); _h=np.interp(44,_CF,np.arange(len(_CF)))
def cam_raw(f):
    f=min(max(f,0),288); v=np.array([np.interp(f,_CF,_CP[:,i]) for i in range(7)]); return v
def camera(f):
    """返回 (机位12, 视角)。f 可以是小数"""
    v=cam_raw(f); return look((v[1],-v[0],v[2]),(v[3],v[4],v[5])),float(v[6])
