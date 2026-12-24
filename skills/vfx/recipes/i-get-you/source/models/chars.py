"""两个大爷。头：1u≈0.19m。头朝 -Y。"""
import numpy as np, math
from sdf import Clay, rot, smin, smax
from bk import *
SK_L=np.array(lin('#dcab8d')); SK_W=np.array(lin('#e0a68a')); RED=np.array(lin('#b8452f')); WHITE=np.array(lin('#e9e4d8'))

def head_li(h=.018):
    c=Clay((-1.05,-1.25,-1.45),(1.05,1.0,1.4),h)
    c.ell((0,.06,.62),(.60,.70,.62),0).ell((0,-.04,.02),(.55,.63,.75),.3).ell((0,-.16,-.70),(.37,.44,.44),.32)
    c.ell((0,-.50,-1.0),(.19,.15,.15),.2)                                  # 下巴
    c.ell2((.37,-.42,-.10),(.17,.16,.14),.2)                              # 颧骨
    c.ell2((.58,-.42,-.55),(.18,.26,.28),.28,'-')                         # 凹腮
    c.seg2((.08,-.61,.36),(.44,-.45,.33),.10,.08,.16)                     # 眉骨
    c.ell2((.25,-.74,.12),(.18,.17,.15),.12,'-')                          # 眼窝
    c.ell2((.26,-.555,-.055),(.17,.10,.075),.05,R=rot(0,12,0))              # 眼袋一
    c.ell2((.28,-.53,-.18),(.16,.085,.06),.05,R=rot(0,16,0))              # 眼袋二
    c.seg((0,-.60,.26),(0,-.84,-.16),.075,.115,.1).seg((0,-.84,-.16),(0,-.93,-.33),.115,.15,.06)   # 长鼻子
    c.ell2((.125,-.77,-.33),(.085,.11,.08),.05).ell2((.06,-.85,-.475),(.04,.06,.04),.03,'-')
    c.ell((0,-.55,-.66),(.28,.14,.16),.12)                                 # 嘴周
    c.seg((-.13,-.655,-.80),(.13,-.655,-.80),.055,.055,.07)               # 下唇
    # 耳朵：大，招风
    R=rot(0,0,28)
    c.ell2((.70,.10,.02),(.075,.23,.36),.06,R=R).ell2((.80,.03,.06),(.06,.15,.24),.05,'-',R=R)
    c.ell2((.67,.02,-.36),(.075,.10,.13),.08)
    c.ell2((.74,.0,-.02),(.05,.07,.09),.04,R=R)
    c.path([(.70,-.09,.08),(.77,-.05,.30),(.84,.14,.37),(.88,.30,.22),(.86,.29,-.05),(.78,.14,-.28)],[.03,.045,.05,.05,.045,.04],.04)
    c.path([(-.70,-.09,.08),(-.77,-.05,.30),(-.84,.14,.37),(-.88,.30,.22),(-.86,.29,-.05),(-.78,.14,-.28)],[.03,.045,.05,.05,.045,.04],.04)
    # 皱纹
    c.crease([(-.27,-.80),(-.14,-.735),(0,-.72),(.14,-.735),(.27,-.80)],.022,.075,-.1,lip=.25)  # 嘴：往下撇
    c.crease([(.15,-.24),(.27,-.42),(.34,-.62),(.33,-.80)],.04,.038,-.1,True)            # 法令
    c.crease([(.44,-.30),(.47,-.50),(.42,-.72)],.03,.03,-.1,True)
    c.crease([(-.40,.58),(-.2,.62),(0,.575),(.2,.62),(.40,.58)],.032,.036,-.1)
    c.crease([(-.42,.72),(-.18,.755),(0,.72),(.2,.76),(.42,.71)],.032,.036,-.1)
    c.crease([(-.34,.86),(-.1,.89),(.1,.865),(.34,.87)],.03,.028,-.1)
    c.crease([(.05,.30),(.045,.46)],.022,.04,-.2,True)                             # 川字
    c.crease([(.08,-.02),(.22,-.13),(.42,-.07)],.016,.035,-.1,True)
    c.crease([(.10,-.13),(.26,-.255),(.46,-.17)],.016,.035,-.1,True)
    c.crease([(.44,.16),(.56,.24)],.02,.03,-.05,True).crease([(.45,.08),(.58,.07)],.02,.03,-.05,True).crease([(.44,.0),(.55,-.08)],.02,.025,-.05,True)
    c.crease([(-.14,-.90),(0,-.875),(.14,-.90)],.045,.018,-.2)
    c.tint((0,-.95,-.32),.24,RED,.5).tint2((.42,-.45,-.15),(.22,.3,.18),RED,.32).tint2((.82,.1,.05),(.2,.35,.4),RED,.42).tint((0,-.72,-.78),(.2,.12,.09),np.array(lin('#a4503f')),.55)
    c.tint2((.27,-.6,-.08),(.2,.2,.13),np.array(lin('#9a5b50')),.45).tint((0,0,1.15),(.5,.6,.35),np.array(lin('#dba27a')),.5)
    c.tint2((.3,-.4,.72),.05,np.array(lin('#7c4a30')),.6).tint((.12,-.35,1.02),.05,np.array(lin('#7c4a30')),.6).tint((-.32,-.2,1.0),.06,np.array(lin('#7c4a30')),.5)
    c.tint((0,-.5,-1.0),(.3,.25,.2),np.array(lin('#b98a72')),.4)
    return c.mesh(SK_L,wob=.006,washk=.62,edge=.25)

def hair_li(h=.018):
    c=Clay((-1.05,-.7,-.7),(1.05,1.1,1.0),h)
    for i,(p,r) in enumerate([((.60,.02,.44),(.10,.17,.13)),((.66,.24,.42),(.13,.2,.19)),((.64,.46,.30),(.15,.2,.22)),((.55,.62,.12),(.17,.17,.24)),((.44,.70,-.12),(.2,.14,.2)),((.70,.34,.55),(.10,.13,.10)),((.62,-.10,.28),(.055,.08,.16))]):
        c.ell2(p,r,.06)
    for y,z0,z1 in [(.12,.65,.22),(.28,.72,.18),(.42,.66,.05),(.54,.55,-.1)]:
        c.crease([(y-.08,z0),(y,(z0+z1)/2),(y+.10,z1)],.026,.04,plane='yz',lip=.4)
    return c.mesh(WHITE,wash=(.55,.55,.62),wob=.006,edge=.2)

def brow(pts,rs,grooves,h=.013,flat=.6):
    p=np.array(pts); lo=p.min(0)-.22; hi=p.max(0)+.22
    c=Clay(lo,hi,h); c.path(pts,rs,.05)
    for g in grooves: c.crease(g,.02,.035,9.,lip=.5)
    return c.mesh(WHITE,wash=(.5,.5,.58),edge=.15,wob=.004)

def lid(r,ang,thick=.03,low=False,n=26,m=18,wid=82):
    """眼皮：绕眼球的一片壳。ang=边缘仰角(度)，90=全开看不见。圆润的边。"""
    ph=np.radians(np.linspace(-wid,wid,n)); s=-1 if low else 1
    a=np.radians(np.linspace(150,ang,m)); P=[]
    prof=[(r,t) for t in a[::-1]][::-1]
    edge=[(r+thick*.5+thick*.5*math.cos(q),a[-1]-thick/r*.55*math.sin(q)) for q in np.linspace(math.pi/6,math.pi,7)]
    rows=[(r+thick,t) for t in a]+edge+[(r,t) for t in a[::-1][:4]]
    for R,t in rows:
        # 眼睑线中间高两边低：弧形
        x=R*np.sin(ph); q=R*np.cos(ph)
        P.append(np.c_[x,-q*math.cos(t),s*q*math.sin(t)])
    P=np.concatenate(P); k=len(rows); F=[]
    i,j=np.meshgrid(np.arange(k-1),np.arange(n-1),indexing='ij'); q=(i*n+j).ravel()
    F=np.c_[q,q+1,q+n+1,q+n]; 
    if low: F=F[:,::-1]
    return P,F

def ball(r,n=40,m=24,pupil=.42,iris=.62):
    """眼球：瞳孔直接画在顶点色上，朝 -Y。"""
    t=np.r_[np.linspace(0,.8,22),np.linspace(.85,math.pi,14)]; m=len(t); p=np.linspace(0,2*math.pi,n,endpoint=False)
    T,Q=np.meshgrid(t,p,indexing='ij'); P=np.c_[(r*np.sin(T)*np.cos(Q)).ravel(),(-r*np.cos(T)).ravel(),(r*np.sin(T)*np.sin(Q)).ravel()]
    i,j=np.meshgrid(np.arange(m-1),np.arange(n),indexing='ij'); a=(i*n+j).ravel(); b=(i*n+(j+1)%n).ravel(); F=np.c_[a,b,b+n,a+n]
    T=T.ravel(); col=np.tile(np.array(lin('#efe6d6')),(len(P),1)); col[T<iris]=lin('#3b2415'); col[T<pupil]=lin('#050403'); col[(T>=iris)&(T<iris+.05)]=lin('#6b5a4a')
    return P,F,col

def eyes(parent,cx,cy,cz,r,up,lo,tilt,yaw,pitch,skin,shade,mats):
    out={}
    for sg in (-1,1):
        e=empty('eye',(sg*cx,cy,cz),(0,0,0),1,parent)
        P,F,C=ball(r); b=mesh('ball',P,F,mats['eye'],C,parent=e); b.rotation_euler=(math.radians(pitch),0,math.radians(yaw))
        for low,ang in ((False,up),(True,lo)):
            P,F=lid(r*1.07,ang,r*.2,low); 
            t=(np.linalg.norm(P,axis=1)/r-1.07)/.2
            col=np.tile(skin,(len(P),1))*(1-.35*shade)+shade*.35*np.array(lin('#8a4a3c'))
            o=mesh('lid',P,F,mats['skin'],col,parent=e); o.rotation_euler=(0,math.radians(sg*tilt*(1 if not low else -.3)),0)
            out[(sg,low)]=o
    return out

def head_wang(h=.018):
    c=Clay((-1.2,-1.35,-1.45),(1.2,1.05,1.05),h)
    c.ell((0,.05,.30),(.74,.76,.66),0).ell((0,-.06,-.25),(.84,.72,.62),.25)
    c.ell2((.52,-.30,-.46),(.34,.36,.33),.18)                              # 腮
    c.ell((0,-.30,-.86),(.62,.46,.27),.07)                                 # 双下巴
    c.ell((0,-.10,-1.12),(.66,.50,.24),.06)                                # 三下巴
    c.ell((0,-.68,-.60),(.21,.16,.15),.13)                                 # 下巴尖
    c.ell2((.43,-.60,-.10),(.26,.20,.20),.13)                              # 苹果肌
    c.seg2((.10,-.68,.36),(.50,-.52,.34),.11,.10,.15)
    c.ell2((.30,-.84,.13),(.19,.13,.10),.10,'-')
    c.ell2((.31,-.64,-.0),(.17,.09,.06),.05,R=rot(0,8,0))                  # 眼袋
    c.seg((0,-.68,.26),(0,-.84,.02),.08,.12,.1)
    c.ell((0,-.93,-.09),(.215,.20,.185),.05).ell2((.19,-.80,-.13),(.115,.125,.10),.045).ell2((.08,-.88,-.27),(.045,.06,.04),.03,'-')   # 酒糟鼻
    c.ell((.07,-1.10,-.04),(.05,.04,.05),.05).ell((-.10,-1.05,-.15),(.05,.04,.045),.05)
    c.ell((0,-.66,-.36),(.30,.15,.13),.10)
    c.seg((-.12,-.755,-.44),(.12,-.755,-.44),.05,.05,.06)
    R=rot(0,0,25); c.ell2((.86,.12,.02),(.08,.20,.27),.06,R=R).ell2((.95,.04,.04),(.06,.12,.17),.05,'-',R=R).ell2((.84,.06,-.24),(.08,.10,.10),.07)
    c.crease([(-.25,-.405),(-.12,-.385),(0,-.375),(.12,-.385),(.25,-.405)],.02,.07,-.2,lip=.25)
    c.crease([(.24,-.10),(.38,-.26),(.42,-.44),(.36,-.58)],.04,.04,-.1,True)
    c.crease([(-.42,-.62),(-.2,-.745),(0,-.765),(.2,-.745),(.42,-.62)],.03,.05,-.1)
    c.crease([(-.6,-.86),(-.3,-.97),(0,-1.0),(.3,-.97),(.6,-.86)],.03,.045,-.05)
    for a,b in [((.50,.17),(.70,.27)),((.52,.11),(.73,.11)),((.51,.05),(.70,-.04)),((.48,-.01),(.62,-.14))]: c.crease([a,((a[0]+b[0])/2,(a[1]+b[1])/2+.01),b],.024,.03,-.05,True)
    c.crease([(.12,.03),(.30,-.075),(.48,-.02)],.017,.04,-.1,True)
    c.crease([(.05,.34),(.04,.48)],.022,.04,-.2,True)
    c.tint((0,-1.0,-.09),(.3,.3,.24),np.array(lin('#b5382c')),.75).tint2((.46,-.62,-.12),(.26,.3,.22),RED,.5).tint2((.95,.1,0),(.2,.3,.35),RED,.45).tint((0,-.78,-.42),(.2,.14,.08),np.array(lin('#9c463a')),.5)
    c.tint((0,-.5,-.72),(.5,.4,.22),np.array(lin('#b98a74')),.35).tint2((.31,-.6,.08),(.24,.24,.16),np.array(lin('#a0604f')),.35)
    return c.mesh(SK_W,wob=.006,washk=.62,edge=.25)

def cap_wang(h=.02):
    c=Clay((-1.2,-1.7,.1),(1.2,1.25,1.35),h)
    c.ell((0,.10,.62),(.86,.90,.36),0).ell((0,-.32,.66),(.70,.62,.25),.18)
    c.ell((0,.05,.42),(.80,.84,.18),.08)
    c.ell((0,.02,.20),(.77,.80,.32),.03,'-')
    c.ell((0,-.80,.42),(.60,.52,.055),.05,R=rot(-14,0,0))                   # 帽檐
    c.ell((0,.05,.985),(.08,.08,.05),.03)
    for x in (0,.42): c.crease([(x*.5,.7),(x,-.1),(x*1.0,-.5)],.018,.012,plane='xy',sym=x>0,lip=.8)
    c.crease([(-.74,.50),(-.3,.47),(0,.46),(.3,.47),(.74,.50)],.02,.03,.9,lip=.3)
    c.crease([(-.5,.60),(-.2,.57),(.1,.6),(.45,.57)],.05,.02,-.2,lip=.5)
    return c.mesh(np.array(lin('#5f5648')),wash=(.3,.3,.35),edge=.35,wob=.008,seed=3)

def body_li(h=.03):
    """u 单位；原点=坐垫中心。返回 皮肤/背心/短裤/拖鞋 四块。"""
    box=((-1.7,-3.1,-2.5),(1.7,1.0,3.8)); L=(.42,-.25,.42); K=(.66,-1.95,.52); A=(.70,-1.85,-1.95)
    def torso(c,o=0):
        c.ell((0,.0,.55),(.76+o,.55+o,.55+o),0).ell((0,-.06,1.15),(.70+o,.52+o,.75+o),.3).ell((0,.02,2.05),(.80+o,.50+o,.72+o),.3).ell2((.62,.08,2.58),(.32+o,.28+o,.24+o),.2)
        return c
    s=Clay(*box,h); torso(s)
    s.seg((0,.10,2.6),(0,-.02,3.55),.30,.27,.22)
    s.seg2((.12,-.20,3.3),(.07,-.24,2.72),.06,.05,.09).ell((0,-.27,3.02),(.07,.07,.09),.07)      # 脖筋 喉结
    s.seg2((.06,-.27,2.62),(.52,-.08,2.76),.05,.045,.10)                                       # 锁骨
    s.seg2((.88,.06,2.55),(1.16,.02,1.42),.235,.185,.1).seg2((1.16,.02,1.42),(.80,-1.45,.98),.185,.125,.05).ell2((1.17,.08,1.40),(.17,.17,.17),.08)
    for sg in (1,-1):    # 手搭膝盖
        W=np.array([.80*sg,-1.45,.98]); s.ell(W+(-.03*sg,-.28,.0),(.19,.27,.10),.1)
        for i,x in enumerate((-.17,-.06,.055,.16)):
            a=W+np.array([(-.03+x)*sg if False else -.03*sg+x,-.45,.0]); L1=[.30,.36,.35,.28][i if sg>0 else i]
            b=a+np.array([x*.25,-L1*.75,-.10]); e=b+np.array([x*.1,-.10,-.24]); s.seg(a,b,.066,.062,.035).seg(b,e,.062,.052,.02)
        a=W+np.array([-.18*sg,-.20,-.02]); b=a+np.array([-.16*sg,-.24,-.08]); s.seg(a,b,.075,.065,.05).seg(b,b+np.array([-.02*sg,-.17,-.08]),.065,.055,.02)
    s.seg2(L,K,.34,.27,.1).seg2(K,A,.235,.13,.08).ell2((K[0],K[1]-.10,K[2]+.0),(.22,.18,.22),.1).ell2((A[0]+.02,A[1]+.18,-.9),(.17,.2,.4),.12)
    s.ell2((A[0],A[1]-.30,-2.12),(.20,.46,.13),.12)
    for i,x in enumerate((-.12,-.02,.07,.14)): s.ell2((A[0]+x-.01,A[1]-.74+.04*i,-2.17),(.055 if i else .075,.09,.06),.03)
    s.crease([(-.4,1.0),(0,.95),(.4,1.0)],.04,.02,-.1)
    s.tint2((K[0],K[1]-.2,K[2]),.3,RED,.3).tint2((1.17,.1,1.4),.25,RED,.25).tint2((.8,-1.9,.95),(.3,.35,.25),RED,.28).tint((0,-.3,2.75),(.5,.4,.3),RED,.18)
    skin=s.mesh(SK_L*.97,wob=.008,seed=5)
    v=Clay((-1.4,-1.0,0),(1.4,.95,3.0),h*.8); torso(v,.05)
    v.ell((0,-.35,2.86),(.36,.9,.62),.06,'-').ell2((1.02,.0,2.45),(.36,.9,.66),.06,'-')
    v.ell((0,0,2.96),(.36,.9,.14),.05,'-')
    for p in ([(-.55,.9),(-.2,.72),(.2,.78),(.6,.62)],[(-.6,1.25),(-.25,1.08),(.15,1.15),(.5,1.35)],[(-.5,.5),(0,.42),(.55,.5)],[(-.70,1.62),(-.45,1.42),(-.1,1.36)]): v.crease(p,.075,.034,.0,lip=.8)
    vest=v.mesh(np.array(lin('#e6e0d0')),wash=(.5,.5,.58),edge=.15,wob=.008,seed=6)
    t=Clay((-1.4,-2.3,-.3),(1.4,.9,1.1),h); t.ell((0,.0,.42),(.84,.62,.50),0).seg2(L,(.66,-1.55,.50),.44,.40,.12).seg2((.655,-1.5,.5),(.67,-1.72,.50),.42,.42,.04)
    t.ell2((.68,-2.05,.50),(.36,.34,.36),.03,'-')
    for y in (-1.3,-.9,-.5): t.crease([(.2,y),(.5,y+.1),(.95,y-.05)],.05,.045,plane='xy',sym=True,lip=.6)
    short=t.mesh(np.array(lin('#2c3140')),wash=(.2,.2,.25),edge=.5,wob=.008,seed=7)
    p=Clay((-1.2,-3.0,-2.5),(1.2,-1.3,-1.8),h*.8); p.ell2((.70,-2.10,-2.29),(.27,.60,.075),0); p.path([(.43,-2.25,-2.25),(.52,-2.32,-2.02),(.70,-2.34,-1.96),(.88,-2.32,-2.02),(.97,-2.25,-2.25)],[.07]*5,.04).path([(-.43,-2.25,-2.25),(-.52,-2.32,-2.02),(-.70,-2.34,-1.96),(-.88,-2.32,-2.02),(-.97,-2.25,-2.25)],[.07]*5,.04)
    slip=p.mesh(np.array(lin('#3f6f8f')),edge=.4)
    return dict(skin=skin,vest=vest,shorts=short,slippers=slip)

def body_wang(h=.03):
    box=((-1.9,-3.1,-2.5),(1.9,1.1,3.4)); L=(.50,-.35,.45); K=(.82,-1.80,.50); A=(.80,-1.75,-1.95)
    def torso(c,o=0):
        c.ell((0,.0,.6),(1.02+o,.72+o,.62+o),0).ell((0,-.36,1.18),(1.10+o,.98+o,.98+o),.25).ell((0,.02,1.95),(1.0+o,.70+o,.72+o),.3).ell2((.84,.08,2.30),(.40+o,.36+o,.32+o),.25); return c
    u=Clay((-1.4,-1.6,0),(1.4,1.0,3.0),h); torso(u); u.ell((0,-.15,2.75),(.50,.6,.30),.06,'-')
    for p in ([(-.7,1.3),(-.3,1.55),(.1,1.5)],[(.7,1.25),(.35,1.6),(.05,1.72)],[(-.5,.62),(0,.52),(.5,.62)],[(-.5,2.05),(-.2,1.9),(.2,1.9),(.5,2.05)]): u.crease(p,.08,.034,.0,lip=.8)
    u.crease([(-.05,1.02),(.06,1.0)],.05,.07,-.5)
    shirt=u.mesh(np.array(lin('#d9cfb4')),wash=(.5,.45,.45),edge=.15,wob=.01,seed=8)
    j=Clay((-1.9,-2.2,0),(1.9,1.1,3.2),h); torso(j,.10); j.ell((0,.10,2.62),(.62,.52,.26),.1)
    j.ell((0,-.95,1.1),(.60,1.2,1.35),.08,'-').ell((0,-.75,2.35),(.42,.7,.75),.10,'-').ell((0,-.05,2.95),(.50,.55,.40),.05,'-')
    j.path([(.40,-.38,2.72),(.55,-.62,2.45),(.60,-.86,2.0),(.66,-1.06,1.5)],[.11,.13,.10,.06],.05); j.path([(-.40,-.38,2.72),(-.55,-.62,2.45),(-.60,-.86,2.0),(-.66,-1.06,1.5)],[.11,.13,.10,.06],.05)
    j.seg2((1.08,.05,2.25),(1.42,-.05,1.30),.36,.32,.12).seg2((1.42,-.05,1.30),(1.0,-1.25,.98),.32,.25,.08).seg2((1.03,-1.18,.99),(.98,-1.34,.97),.275,.275,.03)
    for p in ([(1.02,1.98),(1.25,1.80),(1.62,1.86)],[(1.1,1.42),(1.35,1.30),(1.7,1.44)],[(.95,1.75),(1.12,1.35),(1.06,.95)],[(.80,1.35),(.93,.95),(.88,.6)]): j.crease(p,.085,.06,.3,True,lip=.5)
    jacket=j.mesh(np.array(lin('#26406b')),wash=(.2,.2,.3),edge=.12,wob=.012,seed=9)
    s=Clay(*box,h); s.seg((0,.08,2.3),(0,-.02,3.0),.48,.46,.15)
    for sg in (1,-1):
        W=np.array([.98*sg,-1.36,.97]); s.ell(W+(-.04*sg,-.24,.0),(.23,.27,.13),.1)
        for i,x in enumerate((-.20,-.07,.065,.19)):
            a=W+np.array([-.04*sg+x,-.42,.0]); b=a+np.array([x*.25,-.22,-.09]); e=b+np.array([x*.1,-.08,-.20]); s.seg(a,b,.083,.08,.035).seg(b,e,.08,.068,.02)
        a=W+np.array([-.22*sg,-.16,.0]); b=a+np.array([-.15*sg,-.22,-.05]); s.seg(a,b,.09,.08,.05).seg(b,b+np.array([.0,-.14,-.07]),.08,.07,.02)
    s.tint2((1,-1.9,.95),(.35,.35,.25),RED,.3); skin=s.mesh(SK_W,wob=.008,seed=10)
    t=Clay((-1.6,-2.4,-2.2),(1.6,.9,1.1),h); t.ell((0,.0,.42),(1.05,.72,.52),0).seg2(L,K,.50,.42,.12).seg2(K,(A[0],A[1],-1.85),.40,.30,.10)
    for p in ([(.52,-1.25),(.78,-1.42),(1.14,-1.2)],[(.46,-.45),(.80,-.70),(1.16,-.42)],[(.95,.05),(1.02,-.4),(.98,-.95)]): t.crease(p,.09,.05,-1.0,True,lip=.5)
    pants=t.mesh(np.array(lin('#5b5650')),wash=(.25,.25,.3),edge=.12,wob=.01,seed=11)
    p=Clay((-1.4,-3.0,-2.5),(1.4,-1.2,-1.6),h*.8); p.ell2((A[0],-2.05,-2.13),(.27,.58,.20),0).ell2((A[0],-1.85,-1.78),(.24,.28,.14),.05,'-'); p.d=smax(p.d,(-2.36-p.ax[2])[None,None,:],.03)
    shoe=p.mesh(np.array(lin('#1d1c20')),edge=.5)
    return dict(skin=skin,shirt=shirt,jacket=jacket,pants=pants,shoes=shoe)

def cached(name,fn,*a):
    import os,pickle,inspect,hashlib
    k=hashlib.md5((inspect.getsource(fn)+inspect.getsource(Clay)+repr(a)).encode()).hexdigest()[:10]; f=(os.environ.get('NOD_WORK') or os.path.expanduser('~/懂你意思/工作'))+f'/cache/{name}_{k}.pkl'; os.makedirs(os.path.dirname(f),exist_ok=True)
    if os.path.exists(f): return pickle.load(open(f,'rb'))
    r=fn(*a); t=f+'.%d'%os.getpid(); pickle.dump(r,open(t,'wb')); os.replace(t,f); return r

def M():
    return dict(skin=clay('skin',vcol=True,rough=.5,bump=.22,scale=16,mottle=.07,sss=0,spec=.45),cloth=clay('cloth',vcol=True,rough=.8,bump=.2,scale=30,mottle=.10,spec=.2),
        hair=clay('hair',vcol=True,rough=.6,bump=.3,scale=14,mottle=.05),eye=clay('eye',vcol=True,rough=.08,bump=0,mottle=0,coat=1.,spec=.6),rub=clay('rub',vcol=True,rough=.35,bump=.1,scale=20,mottle=.05))
U=.19; HS=1.24
def earphone(root,hh,m):
    """白色有线耳机：塞在朝镜头这边的耳朵里，线垂到兜里。"""
    from mini import MB
    from mathutils import Matrix
    w=clay('earwhite',lin('#f4f2ec'),rough=.25,bump=0,mottle=0,coat=.5); b=MB(dict(w=w)); bpy.context.view_layer.update()
    def pt(p): v=root.matrix_world.inverted()@hh.matrix_world@__import__('mathutils').Vector(p); return np.array(v)
    e=pt((-.80,-.10,.02)); f=pt((-.84,-.17,-.10)); b.tube([pt((-.74,-.04,.03)),e,pt((-.86,-.14,.0))],[.05,.075,.06],'w',12); b.tube([pt((-.85,-.15,.0)),f,pt((-.83,-.17,-.22))],[.035,.03,.022],'w',8)
    a=pt((-.83,-.17,-.22)); from scipy.interpolate import CubicSpline
    K=np.array([a,a+[-.02,-.10,-.55],[-.34,-.52,2.55],[-.26,-.60,1.9],[-.42,-.66,1.25],[-.66,-.60,.85],[-.80,-.50,.55]]); u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(K,axis=0),axis=1))]; b.tube(CubicSpline(u,K)(np.linspace(0,u[-1],46)),.021,'w',7)
    o=b.obj('earphone'); o.parent=root; return o
def fan(root):
    """蒲扇：老王右手(画面右)按着，搁在膝盖上。"""
    from mini import MB
    b=MB(dict(f=clay('fan',lin('#c9a25c'),rough=.6,bump=.3,scale=30,mottle=.15),e=clay('fanedge',lin('#8d5f34'),rough=.6)))
    n=61; a=np.linspace(-2.62,2.62,n); r=np.linspace(.0,1,9); A,Rr=np.meshgrid(a,r,indexing='ij'); rad=.80*(1+.05*np.cos(A*2))*np.where(np.abs(A)>2.2,1-.35*(np.abs(A)-2.2)/.42,1)
    x=np.sin(A)*rad*Rr; z=np.cos(A)*rad*Rr*.95; y=.035*np.sign(np.sin(A*17))*np.abs(np.sin(A*17))**.6*Rr+.10*Rr**2
    P=np.stack([x,y,z],-1); b.grid(P,'f'); b.tube(P[:,-1],.028,'e',7); b.tube([(0,.0,.05),(0,-.02,-.75),(0,-.03,-1.35)],[.035,.05,.055],'e',9)
    b.tube([(-.30,.02,-.55),(0,-.04,-.42),(.30,.02,-.55)],.03,'e',6)
    o=b.obj('fan'); o.parent=root; o.location=(1.32,-2.02,1.62); o.rotation_euler=(math.radians(-14),math.radians(24),math.radians(-6)); return o
def make_li(loc,q=1.,yaw=50,pitch=0,up=30,lo=26,gaze=16):
    m=M(); root=empty('li',loc,(0,0,6),U)
    for k,(P,F,C) in cached('li_body',body_li,.03/q).items(): mesh('li_'+k,P,F,m['skin'] if k=='skin' else (m['rub'] if k=='slippers' else m['cloth']),C,parent=root)
    hd=empty('li_head',(0,-.05,3.30),(pitch,0,yaw-6),HS,root); hh=empty('li_h',(0,-.22,1.02),(0,0,0),1,hd)
    for k,fn,mt in (('head',head_li,'skin'),('hair',hair_li,'hair')): P,F,C=cached('li_'+k,fn,.018/q); mesh('li_'+k,P,F,m[mt],C,parent=hh)
    for sg in (-1,1):   # 八字垂眉
        pts=[(sg*.09,-.69,.40),(sg*.22,-.70,.415),(sg*.38,-.62,.33),(sg*.50,-.50,.17),(sg*.545,-.44,.02)]
        P,F,C=cached('li_brow%d'%sg,brow,pts,[.045,.078,.082,.066,.03],[[(sg*.12,.42),(sg*.3,.40),(sg*.46,.22)],[(sg*.15,.375),(sg*.33,.31),(sg*.49,.10)]],.012/q); mesh('li_brow',P,F,m['hair'],C,parent=hh)
    eyes(hh,.25,-.53,.135,.185,up,lo,13,gaze,0,SK_L,1.,m)
    earphone(root,hh,m)
    return root,hd,hh
def make_wang(loc,q=1.,yaw=-16,pitch=0,up=16,lo=12,gaze=-22):
    m=M(); root=empty('wang',loc,(0,0,-5),U)
    for k,(P,F,C) in cached('wang_body',body_wang,.03/q).items(): mesh('wang_'+k,P,F,m['skin'] if k=='skin' else (m['rub'] if k=='shoes' else m['cloth']),C,parent=root)
    hd=empty('wang_head',(0,-.0,2.82),(pitch,0,yaw+5),HS*.97,root); hh=empty('wang_h',(0,-.20,.92),(0,0,0),1,hd)
    for k,fn,mt,hq in (('head',head_wang,'skin',.018),('cap',cap_wang,'cloth',.02)): P,F,C=cached('wang_'+k,fn,hq/q); o=mesh('wang_'+k,P,F,m[mt],C,parent=hh); o.location.z=.09 if k=='cap' else 0; o.rotation_euler.x=-.06 if k=='cap' else 0
    for sg in (-1,1):   # 粗浓眉压眼
        pts=[(sg*.09,-.88,.33),(sg*.24,-.93,.385),(sg*.44,-.84,.37),(sg*.64,-.62,.23)]
        P,F,C=cached('wang_brow%d'%sg,brow,pts,[.095,.15,.145,.075],[[(sg*.07,.40),(sg*.28,.475),(sg*.54,.40)],[(sg*.08,.335),(sg*.3,.40),(sg*.60,.29)],[(sg*.11,.275),(sg*.3,.315),(sg*.56,.24)]],.012/q); mesh('wang_brow',P,F,m['hair'],C,parent=hh)
    eyes(hh,.30,-.665,.125,.165,up,lo,5,gaze,0,SK_W,1.,m)
    fan(root)
    return root,hd,hh
