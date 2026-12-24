"""高潮：贴地穿城。楼往天上拆，太阳倒着走，雪升、叶回、树缩成苗，红指针从头顶扫过去。"""
import os, sys
from shared import *
from hero import *
from street import octa
from gears import gear
from beats import B, 帧, 拍于, 拍秒, FPS
范围 = (帧(B(15)), 帧(B(17)))
D=np.radians; b0=B(15); A1=lambda *a:np.array(a,float)
sst=lambda x:(lambda u:u*u*(3-2*u))(np.clip(x,0,1))
PIV=A1(0,232,0); LEN=262.; NZ=6.2
def 镜位(b): u=b-b0; return 2.3*u+.55*u*u+4.5*np.maximum(u-3.2,0)**2
def 针角(b): # 每拍扫一下；16.1 正好过头顶
    u=np.asarray(b,float)-b0; K=[30,24,17,10,-9,-15,-19,-14,-10]; a=np.full(u.shape,36.)
    p=36.
    for i,k in enumerate(K): w=sst((u-i+.32)/.64); a=a+(k-p)*w; p=k
    return a
def 旋(axis,th): # 批量轴角
    x,y,z=axis.T; c=np.cos(th);s=np.sin(th);C_=1-c; M=np.empty((len(th),3,3))
    M[:,0,0]=c+x*x*C_;M[:,0,1]=x*y*C_-z*s;M[:,0,2]=x*z*C_+y*s;M[:,1,0]=y*x*C_+z*s;M[:,1,1]=c+y*y*C_;M[:,1,2]=y*z*C_-x*s;M[:,2,0]=z*x*C_-y*s;M[:,2,1]=z*y*C_+x*s;M[:,2,2]=c+z*z*C_; return M
def 批(p,sc,M=None):
    n=len(p); X=np.zeros((n,3,4)); X[:,:,:3]=(np.eye(3)[None] if M is None else M)*np.broadcast_to(sc,(n,3))[:,None,:]; X[:,:,3]=p; return X
def 轴(R,n): v=R.normal(size=(n,3)); return v/np.linalg.norm(v,axis=1)[:,None]
def 树(seed): # 递归分叉，硬边枝干；返回网格和叶位
    R=np.random.default_rng(seed); parts=[]; tips=[]
    def go(p,d,L,r,k):
        q=p+d*L*.55+R.normal(0,.05,3)*L; e=q+norm(d+R.normal(0,.16,3)+A1(0,0,.10))*L*.5; parts.append(tube([p,q,e],[r,r*.82,r*.62],5 if k<2 else 4))
        if k>=3: tips.extend([q,e,(q+e)/2])
        if k==5: return
        m=3 if k in(0,1,3) else 2; ph=R.uniform(0,6.28)
        for i in range(m):
            a=ph+i*2*np.pi/m+R.normal(0,.3); x=norm(np.cross(d,A1(.3,.9,.2))); y=np.cross(d,x); g=D(R.uniform(24,48)); nd=norm(d*np.cos(g)+(x*np.cos(a)+y*np.sin(a))*np.sin(g)+A1(0,0,.10)); go(e if i<2 else q,nd,L*R.uniform(.64,.82),r*.60,k+1)
    go(A1(0,0,-.2),A1(0,0,1),2.7,.17,0); v,t=merge(parts); return v,t,np.array(tips)
class 镜:
    def __init__(s,线程=1):
        S=s.S=Scene(线程); R=np.random.default_rng(154); s.bx=S.mesh(*box()); s.oc=S.mesh(*octa())
        # 主角：每半拍一步往前跑
        s.y0=8.6; s.pose=lambda t:walk_pose(2*(t-b0*拍秒),step=1.0); s.hf1=帧(b0+4.2)
        s.演=演员(S,'场4c跑',s.pose,范围[0],s.hf1,lambda t:dict(wind=(-12,2.,1.0),gust=(3.,1.8,2.2),swind=(-2.0,-2.6,.2),sgust=(1.6,1.4,1.0),puff=2.5),养=2.0,init=dict(L=.95,flare=1.35,dirv=(-1,.1,.1)),ink=(.2,-.8,-.3),hair_wind=(0,-.5,.25))
        # 背对镜头跑，围巾往左横着吹，别盖住后脑勺；头发吃一盏自己的边光，不然黑头发贴在黑楼上看不见
        S.mat('hair',tones=(.0,.11,.26,.96),ths=(.04,.50,.66))
        # 楼
        T=[]
        for y in np.arange(-22,300,15.5):
            for sd in(-1,1):
                T.append((sd*(18+R.uniform(0,1.2)),y+R.uniform(-1,1),13.5,R.uniform(11,14),R.integers(7,17)))
                T.append((sd*(38+R.uniform(0,5)),y+6+R.uniform(-2,2),R.uniform(12,17),R.uniform(11,14),R.integers(16,38)))
                if R.random()<.55: T.append((sd*(66+R.uniform(0,16)),y+R.uniform(-4,4),16,15,R.integers(20,50)))
        T=np.array(T); T=T[~((T[:,1]>205)&(np.abs(T[:,0])<30))]; s.T=T; g=np.linspace(b0-3,b0+9,1200); ang=针角(g); ba=np.degrees(np.arctan2(T[:,0],PIV[1]-T[:,1])); ba=np.where(T[:,1]>PIV[1],99,ba)
        tn=np.array([g[np.argmax(ang<=a+11)] if a<25 else b0+1 for a in ba]); far=(T[:,1]>PIV[1]-4); tn[far]=b0+4+R.uniform(0,3,far.sum())
        cy=镜位(g); tc=np.interp(T[:,1]-52-.25*np.abs(T[:,0]),cy,g); s.tb=np.minimum(tn-.15,tc)+R.uniform(-.45,.35,len(T)); s.tb=np.maximum(s.tb,b0-.7+R.uniform(-.3,.5,len(T)))
        n=T[:,4].astype(int); i=np.repeat(np.arange(len(T)),n); k=np.concatenate([np.arange(q) for q in n]); s.fi,s.fk=i,k; m=len(i); s.fax=轴(R,m)*[.4,.4,1]; s.fax/=np.linalg.norm(s.fax,axis=1)[:,None]; s.fr=R.uniform(-1,1,m); s.fd=R.normal(0,1,(m,3)); s.fdl=(n[i]-1-k)*(1.1/n[i])+R.uniform(0,.06,m); s.fh=3.6
        s.fc=np.array([(x,y) for x in(-.45,0,.45) for y in(-.45,.45)])
        # 拆下来的碎块
        m2=4200; s.ei=R.integers(0,m,m2); s.eo=R.uniform(-.6,.6,(m2,3))*[14,13,5]; s.es=R.uniform(.12,.9,(m2,1))*np.c_[np.ones(m2),R.uniform(.3,1.2,m2),R.uniform(.1,.4,m2)]; s.ea=轴(R,m2); s.ev=R.uniform(-5,5,m2)
        S.mat('slab',tones=(.0,.07,.24,.97),ths=(.02,.12,.34)); S.mat('steel',tones=(0,.05,.22,.95),ths=(.02,.14,.36)); S.mat('snow',tones=(.24,.50,.78,1.),ths=(.015,.05,.12)); S.mat('bark',tones=(0,.03,.12,.95),ths=(.05,.3,.62)); S.mat('leafw',tones=(.05,.18,.5,.98),ths=(.02,.08,.2)); S.mat('leafk',tones=(0,.04,.12,.7),ths=(.05,.2,.5)); S.mat('lamp',EMIT,tones=(0,0,0,1)); S.mat('air',EMIT,tones=(0,0,0,.95))
        k_=norm((-.25,-.62,-.62)); S.mat('hand',REDK,red=1,ex={10:k_[0],11:k_[1],12:k_[2],13:-.10,14:0,15:0})
        # 指针：沿 -y 伸出去的桁架梁，带尖
        P=[]; bb=lambda x0,x1,y0_,y1,z0,z1:P.append(tf(xf(((x0+x1)/2,(y0_+y1)/2,(z0+z1)/2),(x1-x0,y1-y0_,z1-z0)),box()))
        W_,H_=3.4,4.6
        for x in(-W_,W_-.9):
            for z in(0,H_-.9): bb(x,x+.9,-LEN,26,z,z+.9)
        for i_,y in enumerate(np.arange(-LEN,26,5.2)):
            bb(-W_,W_,y,y+.55,0,.55); bb(-W_,W_,y,y+.55,H_-.55,H_)
            for x in(-W_+.45,W_-.45): bb(x-.3,x+.3,y,y+.6,0,H_); P.append(tf(xf((x,y+2.6,H_/2),(.4,.5,7.0),rx(D(48)*(1 if i_%2 else -1))),box()))
            P.append(tf(xf((0,y+2.6,.35),(.5,8.4,.35),rz(D(52)*(1 if i_%2 else -1))),box()))
        P.append((np.array([(-W_,-LEN,0),(W_,-LEN,0),(-W_,-LEN,H_),(W_,-LEN,H_),(0,-LEN-26,H_/2)],float),np.array([(0,1,4),(1,3,4),(3,2,4),(2,0,4),(0,2,1),(1,2,3)])))
        s.nd=S.mesh(*merge(P),crease=20); s.gr=S.mesh(*gear(9,24,8.,1.4,4),crease=30)
        # 塔吊
        P=[]; tw=[]
        for z in np.arange(0,62,3.): 
            for a in(0,1,2,3): c=rz(a*np.pi/2)@A1(1,1,0); tw.append(tf(xf((c[0],c[1],z+1.5),(.28,.28,3)),box())); q=rz(a*np.pi/2)@A1(1,0,0); tw.append(tf(xf((q[0],q[1],z+1.5),(.16,3.6,.16),rz(a*np.pi/2)@rx(D(56))),box()))
        for x,z in((-.7,0),(.7,0),(0,1.7)): P.append(tf(xf((x,14,z),(.26,60,.26)),box()))
        for y in np.arange(-16,44,2.): 
            for x in(-.35,.35): P.append(tf(xf((x,y,.85),(.13,2.7,.13),rx(D(40)*(1 if int(y)%4 else -1))),box()))
        P.append(tf(xf((0,-13,-1.4),(2.2,4,2.6)),box())); P.append(tf(xf((0,0,3),(.4,.4,6)),box())); P.append(tf(xf((0,18,3.6),(.12,37,.12),rx(-.13)),box()))
        s.tw=S.mesh(*merge(tw),crease=20); s.jb=S.mesh(*merge(P),crease=20); s.cr=[(-27,58,0.6,0),(28,96,2.6,1),(-29,140,1.2,2),(30,176,4.,3),(-52,214,3.,4)]
        # 树
        s.tm=[]
        for q in range(3): v,t,tp=树(40+q); s.tm.append((S.mesh(v,t,crease=20),tp))
        s.tr=[(sd*8.6+R.uniform(-.3,.3),y+R.uniform(-.8,.8),int(R.integers(0,3)),R.uniform(0,6.28),R.uniform(.9,1.25)) for y in np.arange(9,226,9.5) for sd in(-1,1)]
        nl=900; s.lv=[]
        for j,(x,y,q,a,sc) in enumerate(s.tr):
            tp=s.tm[q][1]; r=R.integers(0,len(tp),nl); o=tp[r]+R.normal(0,.27,(nl,3)); s.lv.append((o,R.uniform(0,1,nl),np.c_[R.uniform(-7,7,nl),R.uniform(-14,6,nl)],轴(R,nl),R.uniform(0,6.28,nl),R.uniform(.15,.36,nl)*(1+.5*(R.random(nl)<.2)),R.random(nl)<.62))
        v=np.array([(0,-.6,0),(.36,0,.08),(0,.6,0),(-.36,0,.08)],float); s.lf=S.mesh(v,np.array([(0,1,2),(0,2,3)]),crease=None)
        # 雪片
        m=15000; s.sp=np.c_[R.uniform(-11,11,m),R.uniform(4,125,m),np.zeros(m)]; e=np.abs(s.sp[:,0]); keep=(e>4.4+np.sin(s.sp[:,1]*.7)*.8)|(R.random(m)<.16); keep&=~((np.abs(s.sp[:,0]-.55)<.75)&(s.sp[:,1]<19)); s.sp=s.sp[keep]; m=len(s.sp); s.ss=.07+.24*R.random(m)**2; s.sa=轴(R,m); s.sr=R.uniform(-5,5,m); s.sy=R.uniform(0,3.14,m); s.st=R.uniform(0,1,m)
        a=np.arange(6)*np.pi/3; rr=A1(.5,.42,.55,.4,.52,.46); v=np.r_[np.c_[rr*np.cos(a),rr*np.sin(a),0*a],np.c_[.8*rr*np.cos(a),0.8*rr*np.sin(a),0*a+.03]]; t=[(6,6+i_,7+i_) for i_ in range(1,5)]+[(0,i_+1,i_) for i_ in range(1,5)]
        for i_ in range(6): j=(i_+1)%6; t+=[(i_,j,6+j),(i_,6+j,6+i_)]
        s.sn=S.mesh(v,np.array(t),crease=20); s.fp_=R.random((3600,3)); s.fsz=R.uniform(.012,.05,3600)
        # 路面标线
        hh,ww=7200,560; im=np.zeros((hh,ww),np.uint8); Y=(np.arange(hh)+.5)/hh*360-30; X=(np.arange(ww)+.5)/ww*28-14; im[np.ix_((Y%6)<3,np.abs(X)<.10)]=255; im[:,np.abs(np.abs(X)-5.6)<.09]=255
        for y in(27,88,150,205): im[np.ix_((Y>y)&(Y<y+4),((X%1.15)<.6)&(np.abs(X)<5.4))]=255
        S.decal(im,-14,-30,14,330); S.mat('ground',WET,tones=(.0,.05,.20,.86),ths=(.02,.06,.13),ex={10:.60,11:.045,12:.004,13:.80,14:1.0,15:.0,16:0,17:.0,18:.95,19:.10,20:.30,21:0,22:.30}); S.mat('curb',tones=(.02,.08,.3,.95),ths=(.02,.06,.13))
        P=[tf(xf((0,0,3.4),(.13,.13,6.8)),box()),tf(xf((.9,0,6.75),(1.9,.10,.10)),box()),tf(xf((0,0,.4),(.3,.3,.8)),box())]; s.lp=S.mesh(*merge(P),crease=20); s.ly=np.arange(4,240,19.)
        S.par.sky[:]=[0,0,0,3]; S.par.fog[:]=[.0022,.05,50,.008,0,10]
    def 画(s,f,w=1920,h=1080,s0=4,s1=12):
        S=s.S; b=拍于(f); u=b-b0; S.clear(); cy=float(镜位(b)); R=np.random.default_rng(7); I=S.inst
        # 昼夜：两拍一天，明暗各走 9 帧，太阳从右边升、往左边退
        v=(u*.5+.15)%1; q=(v-.02)/.96; up=float(sst(v/.30)*sst((1-v)/.30)); qq=np.clip(1-2*q,-1.15,1.15); sx=.22*qq+.60*qq**7; sd=norm((sx,1.35,-.12+.56*np.sin(np.pi*np.clip(q,0,1))**.55 if 0<q<1 else -.12)); night=1-up
        end=float(sst((u-6.75)/1.05))
        # 主角
        if f<s.hf1:
            s.演.到(f); M=np.eye(4)[:3]; M[1,2]=.20; M[:,3]=(.55,s.y0-.16,0); s.演.H.put(M,lens='lensw')
        # 楼
        S.mat('bld',FACADE,tones=(.0,.05,.17,.95),ths=(.02,.14,.40),ex={10:2.7,11:3.6,12:.62,13:.60,14:.04+.40*night,15:.35+.6*night,16:.0,17:3})
        T=s.T; i,k=s.fi,s.fk; tau=b-s.tb[i]-s.fdl; tp=np.maximum(tau,0); z=k*s.fh+s.fh/2+13*tp+24*tp**2; ok=(z<230)&(T[i,1]>cy-45); a=np.nonzero(ok)[0]; ii=i[a]; tt=tp[a]
        c=np.c_[T[ii,0],T[ii,1],z[a]]+s.fd[a]*[1.8,1.8,1.2]*tt[:,None]; Mr=旋(s.fax[a],s.fr[a]*.75*tt); wd=T[ii,2:4]; op=(tt>.25)&(s.fr[a]>-.1); no=~op
        I(s.bx,批(c[no],np.c_[wd[no],np.full(no.sum(),s.fh*.97)],Mr[no]),'bld',lmask=2); cs=c+Mr[:,:,2]*s.fh*.5; I(s.bx,批(cs,np.c_[wd+.6,np.full(len(a),.36)],Mr),'slab',lmask=2)
        o=np.nonzero(op)[0]
        for (ex,ey) in s.fc: I(s.bx,批(c[o]+Mr[o][:,:,0]*(ex*wd[o,0])[:,None]+Mr[o][:,:,1]*(ey*wd[o,1])[:,None],(.32,.32,3.4),Mr[o]),'steel',lmask=2)
        # 钢架：楼层抽走以后露出来，再自己矮下去
        n=T[:,4]; g=b-s.tb; j=np.nonzero((g>0)&(g<3.4)&(T[:,1]>cy-30))[0]; hh=n[j]*s.fh*(1-sst((g[j]-.7)/2.5))
        for ex,ey in s.fc: I(s.bx,批(np.c_[T[j,0]+ex*T[j,2],T[j,1]+ey*T[j,3],hh/2],np.c_[0*hh+.42,0*hh+.42,hh+.01]),'steel',lmask=2)
        J=[]
        for q_,h_ in zip(j,hh):
            for zz in np.arange(s.fh,h_,s.fh): J+=[(T[q_,0],T[q_,1]+e*T[q_,3],zz,T[q_,2],.3,.3) for e in(-.45,.45)]+[(T[q_,0]+e*T[q_,2],T[q_,1],zz,.3,T[q_,3],.3) for e in(-.45,.45)]
        if J: J=np.array(J); I(s.bx,批(J[:,:3],J[:,3:]),'steel',lmask=2)
        t=tau[s.ei]; e=np.nonzero((t>0)&(t<2.6))[0]; q_=s.ei[e]; tt=t[e]; c=np.c_[T[i[q_],0],T[i[q_],1],k[q_]*s.fh]+s.eo[e]*(1+.7*tt[:,None]); c[:,2]+=9*tt+20*tt**2; I(s.bx,批(c,s.es[e],旋(s.ea[e],s.ev[e]*tt)),'slab',lmask=2)
        # 塔吊：吊臂反着转，每拍一顿，把楼板吊走
        for x,y,ph,m in s.cr:
            if y<cy-30: continue
            hz=1-.0*u; a=ph+D(38)*(np.floor(u)+float(sst(((u%1)+.0)/.55))); Rj=rz(a); top=A1(x,y,62); dn=float(sst((u-6.0-m*.2)/1.6))*66; I(s.tw,xf((x,y,-dn)),'steel',lmask=2); I(s.jb,np.c_[Rj,top-A1(0,0,dn)],'steel',lmask=2)
            hk=top+Rj@A1(0,30,0); L=22-((u*7+m*5)%16); I(s.bx,xf(hk-A1(0,0,L/2+dn),(.10,.10,L)),'steel',lmask=2); I(s.bx,xf(hk-A1(0,0,L+dn),(7,5,.5),Rj@ry(.12*np.sin(u*3+m))),'slab',lmask=2)
        # 指针；最后一拍竖起来指向天
        N=np.c_[rz(D(float(针角(b))))@rx(-D(74)*end),PIV+A1(0,0,NZ)]; I(s.nd,N,'hand',lmask=0,vis=3)
        # 地、路缘、路灯
        I(s.bx,xf((0,130,-.5),(900,900,1)),'ground',lmask=4,vis=1)
        for sg in(-1,1): I(s.bx,xf((sg*6.6,130,.06),(.3,380,.16)),'curb',lmask=4)
        ly=s.ly[(s.ly>cy-8)]; ld=1-sst((b-b0-5.4-(ly-cy)/90)/1.2); 
        for sg in(-1,1): X=批(np.c_[0*ly+sg*7.0,ly,-7.5*(1-ld)],(1,1,1),np.repeat((rz(0) if sg<0 else rz(np.pi))[None],len(ly),0)); I(s.lp,X,'steel',lmask=2); I(s.bx,批(np.c_[0*ly+sg*5.4,ly,6.64-7.5*(1-ld)],(.8,.30,.10)),'lamp',lift=.15+.85*night,lmask=0,vis=1)
        # 雪：贴地的一片片，15.3 起一阵阵揭起来
        t=u-1.75-(s.sp[:,1]-cy)*.010-s.st*.9; t=np.maximum(t,0); ok=(s.sp[:,1]>cy-3)&(t<2.6)&(s.sp[:,1]<cy+85); e=np.nonzero(ok)[0]; tt=t[e]; p=s.sp[e].copy(); p[:,2]=.012+1.1*tt+3.2*tt**2; p[:,0]+=.7*np.sin(tt*3+s.sy[e]*4)*tt; p[:,1]+=1.2*tt; near=np.linalg.norm(p-[0,cy,1],axis=1)>1.6
        Mr=旋(s.sa[e],s.sr[e]*tt)@旋(np.tile(A1(0,0,1),(len(e),1)),s.sy[e]); I(s.sn,批(p,s.ss[e][:,None]*(1-.62*sst(tt/.35)[:,None]),Mr)[near],'snow',lmask=2)
        am=float(sst((u-1.6)/.9)*(1-sst((u-5.)/1.2)))
        if am>.01: m=int(3600*am); p=s.fp_[:m].copy(); p[:,0]=p[:,0]*34-17; p[:,1]=cy+1.5+((p[:,1]*50-cy)%50); p[:,2]=(p[:,2]*18+u*5.)%18; I(s.oc,批(p,s.fsz[:m,None]*(1+(p[:,1:2]-cy)*.03)),'air',lift=.45+.5*up,lmask=0,vis=1)
        # 树：光秃 → 叶子飞回来 → 缩成苗，缩进土里
        for (x,y,q_,a,sc),(o,r,gd,ax,an,sz,wh) in zip(s.tr,s.lv):
            if y<cy-6 or y>cy+135: continue
            dl=np.clip((y-cy)/75,0,1.3); g=float(1-sst((u-5.75-.75*dl)/1.0)); 
            if g<.02: continue
            g=max(g,.0); Rz=rz(a); st=sc*g*1.05; I(s.tm[q_][0],xf((x,y,0),(st*g**.25,st*g**.25,st),Rz),'bark',lmask=2)
            c=sst((u-3.45-.35*dl-r*1.0)/.95); e=np.nonzero((c>0)|(u>3.1))[0]
            if y-cy>70: e=e[::2]
            c=c[e]; hm=o[e]*st@Rz.T+[x,y,0]; w_=(1-c); gp=np.c_[x+gd[e],.03+0*c]; gp=np.c_[x+gd[e,0]*.9,y+gd[e,1],.03+0*c]
            p=hm*c[:,None]+gp*w_[:,None]; sw=np.sin(np.pi*c); p[:,2]+=sw*(.6+1.6*r[e]); an_=an[e]+w_*7; p[:,0]+=sw*1.5*np.cos(an_); p[:,1]+=sw*1.5*np.sin(an_)
            szz=sz[e]*(.35+.65*g)*(1 if y-cy<70 else 1.4)*sst((u-3.1)/.3); ok=np.linalg.norm(p-[0,cy,1.3],axis=1)>1.3; Mr=旋(ax[e],an[e]+w_*9); X=批(p,szz[:,None]*[1,1,1],Mr)
            for mk,n_ in((wh[e],'leafw'),(~wh[e],'leafk')): k_=mk&ok; I(s.lf,X[k_],n_,lmask=2)
        # 灯
        S.lights=[]; S.light('dir',dir=-sd,I=1.35*up+.001,mask=7,rng=600)
        S.light('dir',dir=norm((.75,-.22,-.45)),I=.42*night+.10,mask=2,shadow=0); S.light('dir',dir=norm((-.62,.50,.60)),I=.66*end+.0001,mask=2,shadow=0); S.light('dir',dir=(.75,-.55,-.3),I=1.4,rim=.42,mask=1,rng=2.5); S.light('dir',dir=(-.85,-.4,-.25),I=1.4,rim=.45,mask=1,rng=2.5)
        S.light('dir',dir=(.85,-.10,-.45),I=1.0,mask=256,rng=2.5)
        if night>.02:
            for y in ly[(ly>cy+3)][:3]:
                for sg in(-1,1): S.light('spot',pos=(sg*5.4,y,6.5),dir=(0,0,-1),cone=25,I=1.5*night,mask=5,rng=12)
        P=S.par; P.t=u; P.sky[:]=[.012*up,.20*up,0,3.0]; P.disc[0:3]=sd; P.disc[3:8]=[np.cos(D(17)),.98*float(sst(up*1.4)) if up>.02 else 1e-4,np.cos(D(23)),.16*up,np.cos(D(32))]
        # 镜头
        hit=max(0,1-abs(u-4.05)/.35); sh=.05*hit; x=np.interp(u,[0,1.6,3.0,4.1,5.2,6.5,8],[-.9,-.8,-.85,-.75,.9,-.6,0]); z=.62+.35*float(sst((u-2.8)/1))+.9*float(sst((u-4.4)/1.5))+3.5*end+.03*np.sin(u*9); pos=A1(x+sh*np.sin(f*2.3),cy,z+sh*np.cos(f*3.1))
        pit=D(7+5*float(sst((u-3.3)/.6))-3*float(sst((u-4.4)/.8))+50*end); yw=D(-1.5+4*np.sin(u*.8)); lk=pos+A1(np.sin(yw)*np.cos(pit),np.cos(yw)*np.cos(pit),np.sin(pit))
        S.camera(pos,lk,58+8*float(sst((u-3)/2)),roll=-5+9*float(sst((u-3.7)/.7))-12*end+3*np.sin(u*.9)); out,cv=S.render(w,h,s0,s1,frame=f,verbose=False); return grade(out,bloom=.04,grain=.02,vig=.3,seed=f)
