"""主角总装：材质、网格、布料推进。"""
from body import *
HERO=1; WORLD=2   # 灯组位：1 主角 2 场景 4 路人 32 皮肤 64 车站的头发 128 街上的门 256 头发
def hero_mats(S,ink=(.45,.70,.55)):
    k=norm(ink); rk=lambda th:{10:k[0],11:k[1],12:k[2],13:th,14:.06}
    S.mat('skin',tones=(.0,.0,.34,.96),ths=(.02,.10,.36)); S.mat('hair',tones=(.0,.0,.18,.96),ths=(.1,.70,.90)); S.mat('frame',tones=(0,0,0,.9),ths=(.1,.3,.80))
    S.mat('lens',LENS,tones=(.02,0,0,.98),ex={10:1,11:.55,13:0,14:-.052,15:.012,16:.020,17:.027})
    S.mat('lensw',LENS,tones=(.02,0,0,.98),ex={10:1,11:.55,13:0,14:-1,15:.024,16:.030,17:1})
    S.mat('coat',tones=(.0,.0,.13,.95),ths=(.1,.42,.74)); S.mat('lining',REDK,red=1,ex=rk(-.28)); S.mat('coat_edge',tones=(0,0,.13,.95),ths=(.1,.3,.5))
    S.mat('pants',tones=(.0,.0,.10,.95),ths=(.1,.40,.70)); S.mat('boot',tones=(.0,.0,.16,.97),ths=(.1,.42,.66)); S.mat('metal',tones=(0,.2,.5,1),ths=(.1,.2,.4))
    S.mat('scarf',REDK,red=1,ex=rk(-.36))
class Hero:
    def __init__(s,S,hands=('relax','relax'),grit=0,hair_wind=(0,0,0),seed=4,ink=(.45,.70,.55)):
        s.S=S; hero_mats(S,ink); s.hd=S.mesh(*cache('head%g'%grit,lambda:head_mesh(grit=grit)),crease=60); s.hr=S.mesh(*(lambda m:((m[0]-[0,-.01,.02])*[1.10,1.08,1.16]+[0,-.01,.02],m[1]))(hair_mesh(seed,hair_wind)),crease=25); a,b=glasses(); s.gl=S.mesh(*a,crease=20); s.le=S.mesh(*b,crease=None); s.ids={}
        s.hand=[S.mesh(*cache('hand_'+h,lambda h=h:hand_static(h)),crease=50) for h in hands]; s.skirt=None
    def dyn(s,name,m,crease,tm=None): s.ids[name]=s.S.mesh(m[0],m[1],crease,tm,s.ids.get(name,-1))
    def cloth_init(s,P,tails=((-1,0,1.55),(1,1,.85)),dirv=(-.5,-.8,.1),flare=1.25,L=.78,vent=.34):
        s.P=P; s.skirt=skirt_new(P,flare=flare,L=L,vent=vent); s.tails=[scarf_new(P,L=l,side=a,which=b,dirv=dirv,W=.23 if b==0 else .18) for a,b,l in tails]; s.tcfg=tails; s.c,s.cr=caps_of(P)
    def cloth_step(s,P,t,wind,gust,swind=None,sgust=None,puff=0.,**k):
        c,_=caps_of(P); s.skirt.step(skirt_pins(s.P,s.skirt.nu),skirt_pins(P,s.skirt.nu),s.c,c,s.cr,t,np.array(wind)*.3 if swind is None else swind,np.array(gust)*.6 if sgust is None else sgust,puff=puff,cen=P.waist,**k)
        for q,(a,b,l) in zip(s.tails,s.tcfg): q.step(scarf_root(s.P,q.nu,a,b),scarf_root(P,q.nu,a,b),s.c,c,s.cr*.96,t+a,wind,np.array(gust)*1.0,**k)
        s.P,s.c=P,c
    def build(s,up=3):
        P=s.P; s.dyn('pants',trousers(P),40); s.dyn('boot',boots(P),45); s.dyn('torso',torso(P),40); s.dyn('sleeve',sleeves(P),40); s.dyn('det',coat_details(P),30); b,m=belt(P); s.dyn('belt',b,30); s.dyn('buckle',m,20); s.dyn('btn',buttons(P),30); s.dyn('wrap',scarf_wrap(P),40)
        v,t,tm=cloth_mesh(s.skirt,up,.005,(0,1,2)); a=s.S.mname; s.dyn('skirt',(v,t),50,np.array([a['coat'],a['lining'],a['coat_edge']])[tm])
        for i,q in enumerate(s.tails): v,t,_=cloth_mesh(q,2,.006); s.dyn('tail%d'%i,(v,t),50)
    def put(s,M=None,lens='lens',layer=0,lm=HERO,vis=19):
        M=np.eye(4) if M is None else np.vstack([M,[0,0,0,1]]); I=lambda m,mat,X=np.eye(4)[:3],e=0: s.S.inst(m,(M@np.vstack([X,[0,0,0,1]]))[:3],mat,layer=layer,lmask=lm|e,vis=vis)
        for n,m in(('pants','pants'),('boot','boot'),('torso','coat'),('sleeve','coat'),('det','coat'),('belt','coat'),('buckle','metal'),('btn','metal'),('wrap','scarf')): I(s.ids[n],m)
        I(s.ids['skirt'],0)
        for i in range(len(s.tails)): I(s.ids['tail%d'%i],'scarf')
        X=np.c_[s.P.Rh*1.08,s.P.head]; I(s.hd,'skin',X,32); I(s.hr,'hair',X,256); I(s.gl,'frame',X); I(s.le,lens,X)
        for k in(0,1): I(s.hand[k],'skin',hand_xf(s.P,k),32)
def warm(h,pose,t0,t1,wind,gust,fps=24,**k): # 从 t0 走到 t1，把布养顺
    P=pose(t0); h.cloth_init(P,**k.pop('init',{})); n=int(round((t1-t0)*fps))
    for i in range(1,n+1): h.cloth_step(pose(t0+i/fps),t0+i/fps,wind,gust,**k)
