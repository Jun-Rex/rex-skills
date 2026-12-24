"""近景：两只手、火柴、纸灯。"""
import os,sys; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'common')]
import paths,math,numpy as np,sys
import timeline as T
原=np.array([0.,.35,1.42])                # 灯底圈中心在山谷里的位置
大=.5                                     # 灯高 0.5 米
g_=lambda f:f-24
def 混(a,b,t): return np.array(a,float)*(1-t)+np.array(b,float)*t
def 火柴头(f):
    """火柴头在哪：先举在眼前，再送到灯芯下面，点着后撤走"""
    g=g_(f); a=T.缓((g-7)/17); b=T.缓((g-33)/20)
    擦=T.缓((f-2)/11); p=混((.085,-.30,-.060),(.004,-.012,.012),a)+np.array([.075,-.03,-.150])*(1-擦)+np.array([0,0,-.03*math.sin(math.pi*a)]);   # 从画面下沿猛地擦上来
    return 混(p,(.20,-.34,-.24),b)
def 光源(f):
    l=T.灯(f); p=[];i=[]
    if l['火']>.001: p.append(l['p']+[0,0,.17]); i.append(np.array([1,.45,.15])*.42*l['火'])
    if l['柴']>.01: p.append(火柴头(f)+[0,0,.02]); i.append(np.array([1,.50,.18])*.10*l['柴'])
    return np.array(p,float).reshape(-1,3),np.array(i,float).reshape(-1,3)
def 建(灯亮=False):
    import bpy,scene as S; from hand import 手,转; from mathutils import Vector,Matrix
    场=bpy.context.scene; wm,z=S.建山谷(); S.网('近雪',*S.格(z['xn'],z['yn'],z['zn']+.012),S.雪料(True))
    瓷=S.料('手'); 瓷.出(瓷.n('BsdfPrincipled',{'Base Color':(.60,.50,.43,1),'Roughness':.42,'Specular IOR Level':.45,'Subsurface Weight':.35,'Subsurface Radius':(.012,.005,.003),'Subsurface Scale':1.}).outputs[0])
    袖=S.纯料('袖',(.030,.030,.036),.85,.2); 木=S.纯料('火柴梗',(.55,.36,.18),.7); 焦=S.纯料('火柴头',(.02,.012,.01),.9); 竹=S.纯料('竹',(.30,.19,.09),.55); 蜡=S.纯料('蜡',(.75,.62,.42),.5)
    def 做手(哪):
        h=手(哪); v,_=h.摆({}); o=S.网('手'+哪,v,h.f,瓷.m); m=o.modifiers.new('细','SUBSURF'); m.levels=m.render_levels=2
        n=40; k=26; a=np.linspace(0,2*np.pi,n,endpoint=False); t=np.linspace(0,1,k); r=.037+.022*t+.0025*np.sin(t*23)*(1-t)+.006*np.exp(-(t/.04)**2)
        L=-.018-.42*t; loc=np.stack([r[:,None]*np.cos(a)*1.1,np.repeat(L[:,None],n,1),r[:,None]*np.sin(a)*.9],-1).reshape(-1,3); i=np.arange(n*k).reshape(k,n)
        s=S.网('袖'+哪,loc,np.stack([i[:-1],np.roll(i[:-1],-1,1),np.roll(i[1:],-1,1),i[1:]],-1).reshape(-1,4),袖); s.modifiers.new('厚','SOLIDIFY').thickness=.006
        return h,o,s,loc
    def 放(件,角,腕,前,掌):
        """腕：手腕位置；前：手指指向；掌：掌心朝向"""
        h,o,s,loc=件; 前=np.array(前,float); 前/=np.linalg.norm(前); 掌=np.array(掌,float); 掌-=掌@前*前; 掌/=np.linalg.norm(掌); 横=np.cross(前,掌)*(np.sign(np.linalg.det(h.B)))
        Q=np.stack([横,前,掌],1)@h.B.T; v,j=h.摆(角); p=(v-h.腕)@Q.T+腕+原; o.data.vertices.foreach_set('co',p.ravel().astype(np.float32)); o.data.update()
        s.data.vertices.foreach_set('co',(loc@np.stack([横,前,掌],1).T+腕+原).ravel().astype(np.float32)); s.data.update(); return (j-h.腕)@Q.T+腕
    左,右=做手('left'),做手('right')
    捏势=右[0].捏({'thumb':(.25,.35,.25,.35),'index-finger':(.55,.75,.45,.0),'middle-finger':(1.05,1.35,.75,0),'ring-finger':(1.35,1.65,.95,0),'pinky-finger':(1.45,1.7,.95,-.06)},.010)
    托势={'thumb':(.05,.30,.10,.15),'index-finger':(.35,.45,.30,.10),'middle-finger':(.45,.50,.35,.0),'ring-finger':(.55,.55,.40,-.05),'pinky-finger':(.65,.55,.40,-.12)}
    松势={'thumb':(-.10,.10,.05,.05),'index-finger':(.12,.22,.15,.14),'middle-finger':(.16,.26,.18,.02),'ring-finger':(.22,.30,.20,-.08),'pinky-finger':(.28,.32,.22,-.2)}
    # 灯
    只纸=bpy.data.collections.new('只照纸'); 只外=bpy.data.collections.new('只照外'); 壳=S.灯壳('灯',S.纸料(True),(384,260)); 只纸.objects.link(壳)
    S.圈('底圈',.236,.007,竹,0,壳); S.杆('丝1',(-.236,0,0),(.236,0,0),.0018,.0018,竹,壳); S.杆('丝2',(0,-.236,0),(0,.236,0),.0018,.0018,竹,壳); S.杆('蜡块',(0,0,-.012),(0,0,.022),.05,.044,蜡,壳)
    S.网('蜡面',[(.044*math.cos(k*.4488),.044*math.sin(k*.4488),.022) for k in range(14)],[tuple(range(14))],蜡).parent=壳
    fo,v0=S.焰('灯焰',S.焰料('灯焰',10.),.23,.045,壳); fo.location=(0,0,.02); 壳.scale=(大,)*3
    柴焰,v1=S.焰('柴焰',S.焰料('柴焰料',9.),.050,.0095)
    for o in 场.collection.objects:
        if o.type=='MESH' and o is not 壳: 只外.objects.link(o)
    里=S.灯光('里光','POINT',1.,(1.,.42,.105),大=.03,只照=只纸); 外=S.灯光('外光','POINT',1.,(1.,.44,.14),大=.09,只照=只外); 柴光=S.灯光('柴光','POINT',1.,(1.,.50,.18),大=.012)
    梗=S.杆('梗',(0,0,0),(0,0,1),.0017,.0017,木); 头=S.杆('头',(0,0,0),(0,0,1),.0026,.0022,焦)
    d=场.camera.data.dof; d.use_dof=True; d.aperture_fstop=1.8
    if 灯亮: S.灯光('工作灯','POINT',8.,(1,1,1),tuple(原+[.5,-1.2,.6]),.3)
    def 摆(f):
        g=g_(f); c=T.机位(f); c['pos']=c['pos']+原; S.立(场.camera,c); l=T.灯(f); 靶=混(火柴头(f),l['p']+[0,-.10,.03],T.缓((g-12)/14))+原; d.focus_distance=float((靶-c['pos'])@-c['R'][:,2]); S.摆水(wm,f); l=T.灯(f); s=.5+.5*math.sin(g*.11)
        壳.location=l['p']+原; 壳.rotation_euler=(l['倾'][0],l['倾'][1],.35)
        亮=l['火']>.002
        for o in (fo,里,外): o.hide_render=not 亮
        if 亮: k=min(l['火']*1.3,1.)**.5; S.摆焰(fo,v0,f,.35+.65*k,0,2); 里.location=壳.location+Vector((0,0,.075)); 里.data.energy=2.3*l['火']; 外.location=壳.location+Vector((0,0,.13)); 外.data.energy=1.15*l['火']
        # 右手捏着火柴
        q=火柴头(f); 向=np.array([-.62,.42,.50]); 向/=np.linalg.norm(向); 尾=q-向*.055
        前=np.array([-.72,.50,.42]); 掌=np.array([-.45,-.30,-.55]); j=放(右,捏势,np.zeros(3),前,掌); h=右[0]
        捏点=.5*(j[h.号['thumb-tip']]+j[h.号['index-finger-tip']]); 放(右,捏势,尾+向*.008-捏点,前,掌)
        def 摆杆(o,a,b): o.location=Vector(a+原); o.rotation_euler=Vector(b-a).to_track_quat('Z','Y').to_euler(); o.scale=(1,1,float(np.linalg.norm(b-a)))
        摆杆(梗,尾-向*.012,q); 摆杆(头,q-向*.012,q+向*.002)
        有=l['柴']>.02
        for o in (柴焰,柴光): o.hide_render=not 有
        if 有: 柴焰.location=Vector(q+原-[0,0,.004]); S.摆焰(柴焰,v1,f,min(.55+.45*l['柴'],1.6),1.,2); 柴光.location=Vector(q+原+[0,0,.02]); 柴光.data.energy=.55*l['柴']
        # 左手托着底圈，灯走了慢慢松开
        o_=T.缓((g-46)/14); 角={k:tuple(混(托势[k],松势[k],o_)) for k in 托势}; 放(左,角,混((-.200,-.128,-.112),(-.222,-.156,-.135),o_),混((.80,.42,.34),(.80,.46,.42),o_),混((.12,-.25,.90),(.25,-.30,.90),o_))
    return 摆
