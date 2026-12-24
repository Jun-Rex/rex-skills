"""把城、窗表和灯交给渲染器，定每一帧的镜头和天气。"""
import sys,time,os; from city import *; import atlas,post,cv2,hashlib,conf
CACHE=os.path.join(conf.WORK,'挑窗.npz')
KEY=20.
RX=1  # 亮青光的那扇（桌前坐着人）在窗表里的编号
def build(fresh=False):
    """城和窗表。0 号小水獭，1 号桌前那个人，其余按造的顺序"""
    k,nh=geometry(); me=scene(k); wc,wa,wh,wt=k.windows(); n=len(wc)+2; W=np.zeros(n,WIN); r=np.random.default_rng(21)
    W['c'][2:]=wc; W['n'][2:]=np.stack([np.sin(wa),-np.cos(wa),wa*0],1); W['u'][2:]=np.stack([np.cos(wa),np.sin(wa),wa*0],1); W['hw'][2:]=wh[:,0]; W['hh'][2:]=wh[:,1]
    W['c'][0]=(0,.21,0); W['c'][1]=(3.3,.21,.05); W['n'][:2]=(0,-1,0); W['u'][:2]=(1,0,0); W['hw'][:2]=(.85,.95); W['hh'][:2]=(.675,.75)
    pal=np.array([[1,.50,.155],[1,.58,.22],[1,.66,.31],[1,.76,.45],[1,.41,.11],[.98,.86,.66]]); W['col']=pal[r.choice(6,n,p=[.27,.30,.20,.11,.08,.04])]*r.uniform(.92,1.08,(n,1)); W['inten']=np.clip(np.exp(r.normal(1.02,.30,n)),1.4,5.2)
    W['seed']=r.integers(1,1<<20,n); W['depth']=r.uniform(2.6,4.6,n); W['mullw']=.03; W['curtain']=r.choice([0,1,2,3],n,p=[.42,.26,.16,.16]); W['pad']=.03
    W['card']=np.where(r.random(n)<.72,r.integers(0,6,n)*4,-1); W['cardn']=4; W['px']=r.uniform(-.3,.3,n)*W['hw']; W['pw']=W['hh']*r.uniform(1.35,1.65,n); sh=np.r_[0,0,wt[:,0]]; W['card'][(W['hw']<.45)]=-1
    W['mullx'][:2]=1; W['mullw'][:2]=.035
    W['inten'][0]=4.2; W['col'][0]=(1,.60,.24); W['card'][0]=0; W['curtain'][0]=0; W['depth'][0]=3; W['px'][0]=-.1
    W['inten'][1]=7.5; W['col'][1]=(.16,.80,1.); W['card'][1]=-1; W['curtain'][1]=0; W['depth'][1]=3.4
    me.panes(W,0,M['glass']); set_mats(M); nf=set_static(me); set_windows(W); set_dynamic(Mesh()); a,c,r_=atlas.atlas(); set_atlas(a,c,r_)
    # 灯：那个人屋里的冷光打在自己外墙和窗台上
    L=np.zeros(2,LIGHT); kp=np.array([-330.,-300.,250.]); kt=np.array([0,60.,10.])-kp; kt/=np.linalg.norm(kt); L['c'][1]=kp; L['n'][1]=kt; ku=np.cross(kt,[0,0,1.]); L['u'][1]=ku/np.linalg.norm(ku); L['hw'][1]=L['hh'][1]=60; L['expo'][1]=1; L['col'][1]=np.array([.42,.62,1.])*KEY; L['c'][0]=(3.3,-1.9,-.1); L['n'][0]=(0,1,0); L['u'][0]=(-1,0,0); L['hw'][0]=.9; L['hh'][0]=.6; L['expo'][0]=1; L['col'][0]=np.array([.16,.80,1.])*1.6; L['glow']=0; global L_KEEP; L_KEEP=L[::-1].copy(); set_lights(L)
    return W,np.r_[0,0,wt[:,0]].astype(int),np.r_[1,1,wt[:,1]].astype(int),nf
LOOK=dict(maxb=2,glowspp=2,clampv=6,moonD=(.09,1,.30),moonSize=.135,moonI=.13,moonC=(.74,.84,1.),zen=(.0050,.0095,.022),hor=(.022,.038,.072),horPow=3.2,domeC=(.012,.018,.030),cloudI=.75,starI=.35,
  fogD=.0065,fogH=11,fogZ=WZ,fogN=.9,fogScale=85,fogC=(.045,.062,.095),wind=(.10,.0,.0),glowI=.0032,glowH=.5,glowMax=22,fogMoon=2.2,fogFar=1500)
def frame_at(f,wd,spp,**kw):
    c,fv=camera(f); d=dict(LOOK); d.update(kw); t=(f-TL.LOOP0)%TL.PERIOD; return frame(c,camera(f+.5)[0],fov=fv,W=wd,H=wd*9//16,spp=spp,time=float(t),period=float(TL.PERIOD),seed=int(f)%997+1,**d)
def look_win(f,wd,seed=1):
    """只看窗：每个像素看到哪扇窗"""
    c,fv=camera(f); F=frame(c,fov=fv,W=wd,H=wd*9//16,spp=1,maxb=0,denoise=0,moonI=0,fogD=0,glowI=0,seed=seed); return render(F,np.zeros(1<<20,f4))['win']
