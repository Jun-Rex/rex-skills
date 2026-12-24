# 窗里：房间、桌子、盒饭、软胶人。窗平面 y=0，屋里 y>0，z=0 是窗中心
import sys;sys.path.insert(0,__file__.rsplit('/',1)[0]);from bl import *
SILL,TOP,HW,FLOOR,CEIL=-.93,.93,1.245,-1.824,1.37;DZ=-.87;MOON=(5.,15.)
from mathutils import Quaternion
def ell(c,r,rt=None,seg=32):
    me=bpy.data.meshes.new('e');bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=seg,v_segments=seg//2,radius=1);M=Matrix.Translation(c)@(rt.to_4x4() if rt else Matrix())@Matrix.Diagonal((*r,1));bm.transform(M);bm.to_mesh(me);bm.free();return me
def blob(name,parts,m,vox=.0045,it=8,par=None,sub=0):
    bm=bmesh.new()
    for e in parts:bm.from_mesh(e)
    me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free();o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);r=o.modifiers.new('r','REMESH');r.mode='VOXEL';r.voxel_size=vox;r.use_smooth_shade=True;s=o.modifiers.new('s','SMOOTH');s.factor=.5;s.iterations=it;me.materials.append(m)
    if par:o.parent=par
    return o
def box(name,c,s,m,bev=.006,rt=None,par=None):
    me=bpy.data.meshes.new(name);bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bm.transform(Matrix.Translation(c)@(rt.to_4x4() if rt else Matrix())@Matrix.Diagonal((*s,1)));bm.to_mesh(me);bm.free();o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);me.materials.append(m)
    if bev:
        b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=3;b.harden_normals=False;me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));o.modifiers.new('w','WEIGHTED_NORMAL')
    if par:o.parent=par
    return o
def cyl(name,c,r,h,m,bev=.004,seg=48,rt=None,r2=None):
    me=bpy.data.meshes.new(name);bm=bmesh.new();bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r,radius2=r2 or r,depth=h);bm.transform(Matrix.Translation(c)@(rt.to_4x4() if rt else Matrix()));bm.to_mesh(me);bm.free();o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);me.materials.append(m)
    for p in me.polygons:p.use_smooth=len(p.vertices)==4
    b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=2;b.limit_method='ANGLE';return o
def eul(x=0,y=0,z=0):
    from mathutils import Euler
    return Euler((math.radians(x),math.radians(y),math.radians(z)),'XYZ').to_matrix()
HUG0,HUG1=50,98
def man(P,M):
    """P: head=(x,y,z,俯仰,偏头,转头) lid 0开1闭 gaze=(x,z) mouth -1..1 brow；臂 L/R=(肘,腕,手矩阵欧拉,姿势)"""
    E=bpy.data.objects.new('head',None);bpy.context.scene.collection.objects.link(E);hx,hy,hz,pt,rl,yw=P['head'];E.matrix_world=Matrix.Translation((hx,hy,hz))@(eul(0,0,yw)@eul(pt,0,0)@eul(0,rl,0)).to_4x4()
    sk=M['skin'];hr=M['hair'];bpy.context.view_layer.update();_b=P['body'];nb=E.matrix_world.inverted()@Vector((_b[0],_b[1]+.005,_b[2]+.115));na=Vector((0,.022,-.070)) # 脖子连着头和身子，仰头不会戳出来
    hd=blob('hd',[ell((0,0,0),(.126,.120,.136)),ell((.054,-.044,-.046),(.066,.062,.060)),ell((-.054,-.044,-.046),(.066,.062,.060)),ell((0,-.044,-.080),(.062,.056,.050)),ell((0,-.125,-.026),(.0135,.0150,.0120)),ell((.127,.012,-.012),(.018,.022,.032)),ell((-.127,.012,-.012),(.018,.022,.032)),*[ell(tuple(na.lerp(nb,u)),(.044,.044,.044)) for u in (0,.25,.5,.75,1)]],sk,.0045,16,E)
    fr=[ell((0,.026,.030),(.139,.128,.137)),ell((.0,.05,-.03),(.125,.095,.10))]
    for x,z,r,a in((-.090,.070,.040,-35),(-.046,.088,.046,-25),(.006,.094,.046,-18),(.056,.086,.044,18),(.096,.062,.036,30)):fr.append(ell((x,-.088+abs(x)*.38,z),(r*.80,.030,r*1.02),eul(-20,a,0)))
    fr+=[ell((.012,.030,.170),(.030,.052,.020),eul(18,-24,20)),ell((-.030,.052,.170),(.012,.040,.014),eul(48,-14,-30)),ell((.040,.095,.120),(.020,.05,.022),eul(-30,30,20)),ell((-.125,.03,.03),(.028,.05,.055)),ell((.125,.03,.03),(.028,.05,.055))]
    blob('hair',fr,hr,.0045,7,E)
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();he=hd.evaluated_get(dg)
    def surf(x,z,off=0):
        ok,p,n,_=he.ray_cast(Vector((x,-.5,z)),Vector((0,1,0)));return np.array(p+n*off if ok else (x,-.12,z))
    gx,gz=P.get('gaze',(0,0));lid=P.get('lid',.0)
    for sg in(-1,1):
        lk=min(1,max(0,(lid-.5)/.4));lk=lk*lk*(3-2*lk);c=Vector((sg*.047,-.0965+.0075*lk,.004));r=.0250 # 闭上时眼睛收进去一点，不鼓
        def par(o):o.parent=E;return o
        e=par(bpy.data.objects.new('eye',ell((0,0,0),(r,r,r))));e.data.materials.append(M['eye']);e.location=c;bpy.context.scene.collection.objects.link(e);e.data.polygons.foreach_set('use_smooth',[True]*len(e.data.polygons))
        R=eul(gz,0,gx)
        for nm,rad,off,mt in(('iris',.0172,.0128,M['iris']),('hl',.0036,.0,M['hl'])):
            if nm=='iris':d=R@Vector((0,-1,0));q=ell((0,0,0),(rad,.0125,rad));o=par(bpy.data.objects.new(nm,q));o.location=c+d*(r-.0117);o.rotation_euler=R.to_euler()
            else:
                k=min(1,max(0,(62-88*lid-13.5+gz+3)/12)) # 眼皮盖住时，高光跟着收掉，不透出来
                if k<.05:continue
                rad*=k;d=(R@Vector((.20,-1,.24))).normalized();q=ell((0,0,0),(rad,rad,rad));o=par(bpy.data.objects.new(nm,q));o.location=c+d*(r+.0008)
            q.materials.append(mt);q.polygons.foreach_set('use_smooth',[True]*len(q.polygons));bpy.context.scene.collection.objects.link(o)
        # 眼皮：半球壳，转下来
        for up in(1,0):
            me=ell((0,0,0),(r*1.10,)*3,seg=40);bm=bmesh.new();bm.from_mesh(me);bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z<-1e-4],context='VERTS');bm.to_mesh(me);bm.free();o=par(bpy.data.objects.new('lid',me));me.materials.append(M['lid']);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));o.location=c
            a=(18-62*(1-lid)*.0) if 0 else 0
            o.rotation_euler=((eul(-62+88*lid if up else 180+58-26*P.get('low',.2),0,0)@eul(0,sg*P.get('lidtilt',0),0)).to_euler());bpy.context.scene.collection.objects.link(o);s=o.modifiers.new('s','SOLIDIFY');s.thickness=.0022;s.offset=1
            if up and lk>.02: # 闭眼那道睫毛线
                q=tube('lash',[(r*1.165*math.cos(t),r*1.165*math.sin(t),-.0003) for t in np.radians(np.linspace(-164,-16,13))],[(.0008+.0024*math.sin(math.pi*u))*lk for u in np.linspace(.06,.94,13)],M['lash'],n=12,sub=1);q.parent=o
        # 眉毛
        b=P.get('brow',0);by=P.get('browy',0);pts=[surf(sg*x,z,.003) for x,z in[(.022,.046+by+.010*b),(.036,.052+by+.006*b),(.052,.053+by-.000*b),(.069,.047+by-.008*b)]];o=tube('brow',pts,[.0030,.0052,.0050,.0026],hr,n=16,sub=2);par(o)
        if P.get('bag',0):o=tube('bag',[surf(sg*x,z,.0004) for x,z in[(.028,-.030),(.040,-.0355),(.054,-.0345),(.066,-.028)]],[.0010,.0022,.0022,.0010],M['bag'],n=12,sub=1);par(o)
    m=P.get('mouth',-.3);wd=P.get('mw',.024);pts=[surf(x,-.066-m*.012*(1-(x/wd)**2)+m*.004,.0006) for x in np.linspace(-wd,wd,9)];o=tube('mouth',pts,[.0012]+[.0026]*7+[.0012],M['mouth'],n=12,sub=1);o.parent=E
    op=P.get('open',0)
    if op>.0008: # 张嘴
        c0=surf(0,-.066-m*.008-op*.45,.0);q=ell(tuple(c0),(max(.007,P.get('ow',.010)),.0055,op));o=bpy.data.objects.new('mo',q);q.materials.append(M['mouth']);q.polygons.foreach_set('use_smooth',[True]*len(q.polygons));bpy.context.scene.collection.objects.link(o);o.parent=E
    # 身子
    bx,by,bz=P['body'];cl=M['knit'];lean=P.get('lean',0)
    blob('body',[ell((bx,by+.03,bz-.10),(.185,.135,.26),eul(lean,0,0)),ell((bx-.135,by+.01,bz+.045),(.082,.085,.080)),ell((bx+.135,by+.01,bz+.045),(.082,.085,.080)),ell((bx,by+.0,bz+.075),(.120,.09,.060)),ell((bx,by+.05,bz-.40),(.20,.17,.20))],cl,.009,9)
    # 连帽一圈
    n=28;ring=[(bx+.092*math.cos(t),by-.004+.084*math.sin(t),bz+.140+.024*math.sin(t)) for t in np.linspace(0,2*math.pi,n+1)];hg=P.get('hug',0)
    if hg: # 头往前趴时，领口跟着脖子倒过去，不张着口
        v=(E.matrix_world@na-Vector((bx,by+.005,bz+.115))).normalized();th=v.angle(Vector((0,0,1)));u=min(1,max(0,(math.degrees(th)-HUG0)/(HUG1-HUG0)));u=u*u*(3-2*u)*hg;q=Vector((0,0,1)).rotation_difference(v);q=Quaternion().slerp(q,.86*u);pv=Vector((bx,by+.004,bz+.090));ring=[tuple(pv+q@(Vector(c)-pv)+v*.020*u) for c in ring]
    tube('hood',ring,[.030+.006*math.sin(t) for t in np.linspace(0,2*math.pi,n+1)],cl,n=24,sub=1)
    for k,sg in(('L',1),('R',-1)):
        el,wr,rt,ps=P[k];s=np.array([bx+sg*.118,by+.005,bz+.052]);el=np.array(el);wr=np.array(wr);t=np.linspace(0,1,9)[:,None]
        up=(1-t)**2*s+2*t*(1-t)*(el*1.10-(s+wr)*.05)+t*t*0
        A=[s*(1-u)+el*u for u in np.linspace(0,1,6)]+[el*(1-u)+wr*u for u in np.linspace(.18,1,7)];A=np.array(A)
        for _ in range(2):A[1:-1]=.25*A[:-2]+.5*A[1:-1]+.25*A[2:]
        r=list(np.linspace(.074,.060,6))+list(np.linspace(.058,.043,6))+[.045];tube('arm'+k,A,r,cl,folds=.035,seed=3+sg,n=36,sub=2)
        d=A[-1]-A[-2];d/=np.linalg.norm(d);tube('cuff'+k,[A[-1]-d*.012,A[-1]-d*.004,A[-1]+d*.008,A[-1]+d*.014,A[-1]+d*.010,A[-1]-d*.01],[.046,.049,.049,.045,.036,.032],cl,n=36,sub=2)
        sc=P.get('hs',1.12);H=Matrix.Translation(wr)@(rt if isinstance(rt,Matrix) else eul(*rt)).to_4x4()@Matrix.Diagonal((sc,sc,sc,1))@(Matrix.Translation((-.0375,.0085,-.048)) if sg<0 else Matrix.Translation((.0375,.0085,-.048)));mkhand('mh'+k,ps,H,sg>0,sk)
FIST={'thumb':[(14,0,0),(22,0,0),(20,0,0)],'index-finger':[(0,0,0),(62,0,0),(78,0,0),(38,0,0)],'middle-finger':[(0,0,0),(66,0,0),(80,0,0),(40,0,0)],'ring-finger':[(0,0,0),(68,0,0),(80,0,0),(40,0,0)],'pinky-finger':[(0,0,0),(70,0,0),(80,0,0),(40,0,0)]}
FLAT={'thumb':[(0,0,0),(5,0,0),(8,0,0)],'index-finger':[(0,0,0),(18,0,0),(26,0,0),(14,0,0)],'middle-finger':[(0,0,0),(16,0,0),(28,0,0),(14,0,0)],'ring-finger':[(0,0,0),(20,0,0),(28,0,0),(14,0,0)],'pinky-finger':[(0,0,0),(24,4,0),(28,0,0),(14,0,0)]}
TIRED=dict(head=(-.03,.50,-.425,15,-15,-12),lid=.70,low=.75,gaze=(-9,13),mouth=-.8,mw=.020,brow=1.2,browy=-.006,bag=1,lidtilt=-9,body=(-.05,.62,-.67),lean=8,
  L=((.285,.40,-.815),(.150,.405,-.612),(8,188,34),FIST),R=((-.40,.50,-.80),(-.33,.285,-.825),(-86,0,-22),FLAT))
WATCH=dict(head=(.05,.60,-.345,-22,3,-64),lid=.06,low=.05,gaze=(-6,-10),mouth=.4,mw=.018,brow=.5,browy=.010,body=(.02,.70,-.65),lean=-3,
  L=((.30,.52,-.81),(.17,.34,-.835),(-86,0,24),FLAT),R=((-.30,.52,-.81),(-.17,.34,-.835),(-86,0,-20),FLAT))
# 镜头（屋里坐标）：K3 窗外看进去；K4 屋里看出去
CAM3=dict(p=(.0,-2.12,.10),t=(.0,.42,-.50),fov=30.);CAM4=dict(p=(-.47,2.02,-.33),t=(-.33,1.02,-.215),fov=47.)
def mats():
    M=dict(skin=mat('sk',my('人的肤色',(.80,.60,.48)),.44,sss=.25,coat=.10),lid=mat('ld',tuple(x*.96 for x in my('人的肤色',(.8125,.599,.474))),.78,sss=.25),lash=mat('ls0',(.035,.020,.016),.7),hair=mat('hr',my('头发',(.020,.017,.020)),.36,coat=.25),eye=mat('ey',(.82,.80,.76),.18,coat=.5),iris=mat('ir',(.030,.016,.010),.12,coat=1.),hl=mat('hl',(1,1,1),.3,emit=(1,1,1),es=1.6),mouth=mat('mo',(.17,.050,.040),.5),bag=mat('bg',(.50,.31,.29),.6,sss=.2),
      knit=bump(mat('kn',my('毛衣',(.34,.120,.060)),.82,sheen=.3),420,.35,.0012,3),wood=bump(mat('wd',(.17,.095,.052),.42,coat=.15),6,.12,.002,5,(1,14,14)),wall=mat('wl',(.30,.33,.36),.9),alu=mat('al',(.09,.092,.10),.38,metal=.6),ext=bump(mat('ex',(.17,.115,.09),.85),120,.3,.002),dark=mat('dk',(.022,.024,.030),.4,coat=.2),paper=mat('pp',(.75,.73,.68),.8),white=mat('wt',(.72,.71,.68),.35,coat=.3),rice=bump(mat('rc',(.80,.77,.68),.6,sss=.2),160,1.,.004,2),veg=bump(mat('vg',(.10,.17,.035),.5),130,.8,.004),meat=bump(mat('mt',(.24,.075,.022),.35,coat=.4),110,.8,.004),egg=mat('eg',(.85,.52,.10),.45,sss=.2),red=mat('rd',(.42,.050,.030),.4),leaf=mat('lf',(.045,.11,.035),.5),pot=mat('pt',(.42,.20,.12),.7),chair=mat('chr',(.10,.055,.035),.5),teal=mat('tl',(.05,.16,.17),.5))
    return M
def set_(M,mode):
    X=5.
    box('floor',(0,2.4,FLOOR-.05),(5,4.8,.1),M['wood'],0);box('back',(0,4.0,0),(5,.1,4),M['wall'],0);box('ls',(-2.0,2,0),(.1,4.4,4),M['wall'],0);box('rs',(1.9,2,0),(.1,4.4,4),M['wall'],0);box('ce',(0,2.4,CEIL+.05),(5,4.8,.1),M['wall'],0)
    # 外墙与窗洞、窗框
    t=.24;yy=.10
    for c,s in(((-HW-1.,yy,0),(2.,t,5)),((HW+1.,yy,0),(2.,t,5)),((0,yy,TOP+1.),(2*HW+.01,t,2.)),((0,yy,SILL-1.),(2*HW+.01,t,2.))):box('wal',c,s,M['ext'],.004)
    fy=.06
    for c,s in(((-HW+.022,fy,0),(.044,.07,2*TOP)),((HW-.022,fy,0),(.044,.07,2*TOP)),((0,fy,TOP-.022),(2*HW,.07,.044)),((0,fy,SILL+.022),(2*HW,.07,.044)),((.66,fy+.01,0),(.046,.06,2*TOP))):box('fr',c,s,M['alu'],.004)
    box('sill',(0,-.05,SILL-.022),(2*HW+.12,.16,.04),M['ext'],.006)
    # 桌
    if mode=='moon':box('desk',(-.05,.56,DZ-.02),(2.15,.80,.04),M['wood'],.008);py=.48;qy=.52
    else:box('desk',(-.05,.3325,DZ-.02),(2.15,.345,.04),M['wood'],.008);py=.335;qy=.43 # 从窗外看，桌子到他身前为止，身子在桌子后面
    # 笔记本：屏幕朝他
    a=eul(0,0,-34);L=Vector((-.43,.235,DZ));lap=lambda v:L+a@Vector(v)
    box('kb',lap((0,.115,.009)),(.34,.235,.016),M['alu'],.006,a);tl=a@eul(22,0,0);box('ldd',lap((0,-.050,.126)),(.34,.009,.235),M['alu'],.004,tl)
    em=bpy.data.materials.new('scr');em.use_nodes=True;T=em.node_tree;T.nodes.clear();e=T.nodes.new('ShaderNodeEmission');o=T.nodes.new('ShaderNodeOutputMaterial');e.inputs[0].default_value=(.50,.74,1.,1);e.inputs[1].default_value=11 if mode!='moon' else 1.3;im=T.nodes.new('ShaderNodeTexImage');im.image=bpy.data.images.load(BK+'screen.png');im.image.colorspace_settings.name='Non-Color';T.links.new(im.outputs[0],e.inputs[0]);e.inputs[1].default_value*=2.2;T.links.new(e.outputs[0],o.inputs[0])
    C=lap((0,-.0432,.1285));hw,hh=.159,.106;P4=[C+tl@Vector(v) for v in((hw,0,-hh),(-hw,0,-hh),(-hw,0,hh),(hw,0,hh))];so=obj('scr',P4,[(0,1,2,3)],em,False);uv=so.data.uv_layers.new();[setattr(uv.data[i],'uv',c) for i,c in enumerate(((0,0),(1,0),(1,1),(0,1)))]
    # 盒饭：敞着，吃了几口
    bx,by=.42,.27;r=eul(0,0,14);q=lambda v:Vector((bx,by,DZ))+r@Vector(v)
    box('bb',q((0,0,.008)),(.265,.180,.014),M['white'],.005,r)
    for c,s in(((0,.088,.028),(.265,.008,.048)),((0,-.088,.028),(.265,.008,.048)),((.130,0,.028),(.008,.18,.048)),((-.130,0,.028),(.008,.18,.048)),((.012,0,.025),(.006,.17,.042)),((.070,.012,.025),(.11,.005,.040))):box('bw',q(c),s,M['white'],.003,r)
    rng=np.random.default_rng(4);blob('rice',[ell(q((-.062+rng.uniform(-.048,.048),rng.uniform(-.055,.062),.020+rng.uniform(0,.012))),(.026,.024,.017)) for _ in range(20)],M['rice'],.003,2)
    blob('veg',[ell(q((.070+rng.uniform(-.040,.040),.050+rng.uniform(-.020,.022),.022+rng.uniform(0,.012))),(.019,.010,.008),eul(rng.uniform(-40,40),rng.uniform(-40,40),rng.uniform(0,180))) for _ in range(22)],M['veg'],.0022,1)
    blob('meat',[ell(q((.070+rng.uniform(-.040,.040),-.040+rng.uniform(-.026,.028),.022+rng.uniform(0,.014))),(.018,.013,.009),eul(0,0,rng.uniform(0,180))) for _ in range(14)],M['meat'],.0022,1)
    for k in(0,1):o=cyl('ch',q((-.03+.014*k,-.03,.060)),.0033,.25,M['red'],.0008,16,r@eul(90,4*k,72))
    box('blid',(.70,.42 if mode=='moon' else .385,DZ+.012),(.27,.185,.012),M['white'],.005,eul(0,5,-20))
    # 杯、文件、纸团、笔筒、窗台小盆
    cyl('mug',(.235,.215,DZ+.045),.040,.09,M['teal'],.004);cyl('cof',(.235,.215,DZ+.0885),.034,.002,M['dark'],0)
    for k in range(9):box('pp%d'%k,(-.80+rng.uniform(-.012,.012),py+rng.uniform(-.012,.012),DZ+.004+.0062*k),(.22,.30,.005),M['paper'],.001,eul(0,0,8+rng.uniform(-6,6)))
    blob('ball1',[ell((.52+rng.uniform(-.014,.014),qy+rng.uniform(-.014,.014),DZ+.030+rng.uniform(-.012,.012)),(.024,.018,.020),eul(*rng.uniform(0,180,3))) for _ in range(8)],M['paper'],.003,1)
    cyl('pot',(-1.02,.20,DZ+.055),.055,.11,M['pot'],.006,48,None,.065)
    for k in range(11):
        an=k*2.4;le=rng.uniform(.09,.17);p0=Vector((-1.02,.20,DZ+.10));tube('lf',[p0+Vector((math.cos(an)*le*.75*u*u,math.sin(an)*le*.55*u*u,le*1.15*u*(1-.30*u))) for u in np.linspace(0,1,7)],[.004,.011,.017,.019,.016,.009,.002],M['leaf'],n=12,sub=1,ell=.25)
    # 后面：书架、椅背、门缝暖光
    for z in(-1.1,-.62,-.14,.34):box('sh',(-1.15,3.75,z),(1.3,.32,.03),M['wood'],.003)
    for z in(-1.085,-.605,-.125):
        x=-1.76
        while x<-.56:
            w=rng.uniform(.025,.06);h=rng.uniform(.22,.36)
            if rng.random()<.86:box('bk',(x+w/2,3.72,z+h/2),(w*.93,.22,h),mat('b%f'%x,tuple(np.array([(.20,.09,.06),(.07,.12,.16),(.22,.19,.14),(.05,.06,.08),(.16,.13,.05)][rng.integers(5)])),.7),.003)
            x+=w
    box('chair',(.0,.98,-.92 if mode!='moon' else -1.06),(.42,.06,.52),M['chair'],.05)
    cyl('lampp',(1.25,3.3,-1.0),.012,1.6,M['dark'],0);cyl('lampb',(1.25,3.3,-.13),.17,.24,mat('ls',(.9,.6,.3),.8,emit=(1.,.50,.18),es=.75 if mode!='moon' else .35),.004,48,None,.11)
def main():
    a=sys.argv[1:];mode,out,w,h,spp=a[0],a[1],int(a[2]),int(a[3]),int(a[4]);kw=dict(x.split('=') for x in a[5:])
    s,co=reset(w,h,spp,CAM3['fov'] if mode=='tired' else CAM4['fov'],int(kw.get('th',2)),alpha=(mode=='moon'));M=mats();set_(M,mode)
    if mode=='tired':
        man(TIRED,M);lookat(co,CAM3['p'],CAM3['t']);world((.010,.014,.026),1)
        area((-.38,.33,-.67),(-.05,.55,-.45),.30,1.05,(.55,.77,1.),.20);area((0,-1.6,-1.5),(0,.3,-.5),1.6,2.6,(1.,.55,.24));area((1.2,3.2,-.1),(.2,.8,-.4),.25,4.5,(1.,.52,.22));area((.9,1.6,.9),(-.05,.6,-.4),.8,3.4,(.40,.52,1.))
    else:
        man(WATCH,M);lookat(co,CAM4['p'],CAM4['t']);world((.010,.015,.030),1);az,el=math.radians(MOON[0]),math.radians(MOON[1]);d=Vector((-math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)));q=bpy.data.lights.new('m','SUN');q.energy=6.5;q.color=(1.,.84,.62);q.angle=math.radians(5);o=bpy.data.objects.new('m',q);s.collection.objects.link(o);lookat(o,d*10,(0,0,0));area((-.2,-1.0,.5),(0,.6,-.5),1.6,9.,(1.,.84,.66));area((-.40,.33,-.67),(0,.55,-.40),.30,.7,(.52,.76,1.),.20)
    if 'crop' in kw:
        x0,x1,y0,y1=map(float,kw['crop'].split(','));s.render.use_border=True;s.render.border_min_x,s.render.border_max_x,s.render.border_min_y,s.render.border_max_y=x0,x1,y0,y1
    s.cycles.sample_clamp_indirect=3;render(out);np.save(out.replace('.exr','.npy'),exr(out).astype(np.float32))
if __name__=='__main__':main()
