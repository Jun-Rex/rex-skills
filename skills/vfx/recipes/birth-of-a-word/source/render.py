"""渲一镜或全片。每帧只由帧号决定，已有的帧跳过，断了再跑同一条就接上。
python render.py 出图目录 镜名,镜名|全部 [宽 1920] [采样 24] [线程 4] [镜内帧号,帧号… 或 每6]"""
文件={'冲进去':'rush_in','飞过人群':'over_crowd','角落':'corner','问话成风':'wind','一个个暗':'dimming','我':'me','举起来':'lifted','跳进光里':'into_light','蹦出来':'pop_out','手拉手':'hand_in_hand','回头一笑':'smile'}
import os, sys, time, importlib, numpy as np
_H=os.path.dirname(os.path.abspath(__file__));出,名单=sys.argv[1:3];W=int(sys.argv[3]) if len(sys.argv)>3 else 1920;spp=int(sys.argv[4]) if len(sys.argv)>4 else 24;th=int(sys.argv[5]) if len(sys.argv)>5 else 4;选=sys.argv[6] if len(sys.argv)>6 else '每1';隔=int(选[1:]) if 选[0]=='每' else 1;单=None if 选[0]=='每' else [int(x) for x in 选.split(',')]
HH=W*9//16;os.makedirs(出,exist_ok=True);sys.path.insert(0,_H)
import timeline as TL
桌=('打字','放下手');名单=[m for m,_,_ in TL.镜] if 名单=='全部' else 名单.split(',');手组=名单[0] in 桌
os.environ['BW_LIB']=os.environ['BW_HOME']+('/lib-desk' if 手组 else '/lib')
if 手组: sys.path[:0]=[_H+'/desk',_H+'/desk/engine']
else: sys.path[:0]=[_H+'/shots',_H+'/engine']
import rt, stage as 台;rt.init(th)
def 写(y,f): 台.存(y,f+'.tmp.png');os.replace(f+'.tmp.png',f)
if 手组:
    import opening as 开场;D=开场.桌面(.010 if W>960 else .014)
    def 帧图(名,f,n,g):
        t=f/24 if 名=='打字' else f/24*(4.0/(n/24))*.92;d=D.开场(t) if 名=='打字' else D.结尾(t);o=D.渲(d,W,HH,spp,种=g)[0];return 开场.出图(o,g)
else:
    import common as 共, scene as 场景;台.载字模();st=场景.舞台();基=None;模={}
    def 帧图(名,f,n,g):
        global 基
        if 名 not in 模: m=importlib.import_module(文件[名]);模[名]=(m,m.备(st) if hasattr(m,'备') else None);基=None
        m,s=模[名]
        if 基 is None: m.帧(st,s,0,n,W);基=rt.L.rt_mesh_count()     # 先摆一次，把固定网格建好
        k0=rt.L.rt_mesh_count();备份={k:(v.copy() if hasattr(v,'copy') else v) for k,v in st.C.items()};戏=dict(getattr(st,'戏',{}));d=m.帧(st,s,f,n,W);st.C.update(备份);st.戏=戏;rt.objects(d['O']);rt.lights(d['灯']);rt.env(*d['环'])
        c0=rt.look(d['眼'],d['看'],d.get('滚',0));c1=rt.look(d['眼2'],d['看2'],d.get('滚2',d.get('滚',0))) if '眼2' in d else None
        rt.camera(c0,W,HH,d.get('mm',35),d.get('光圈',4),d.get('焦',5),c1,unit=d.get('单位',.012));o=rt.render(W,HH,spp,g)[0]
        if '叠' in d: o=d['叠'](o)
        q=dict(溢强=.06,阈=.8,曝光=1.25,暗角=.25,饱和=1.05);q.update(d.get('后',{}));y=台.曲线(台.溢光(o,q['溢强'],q['阈']),q['曝光'],暗角=q['暗角'],种=g,饱和=q['饱和'],颗粒=.009)
        rt.L.rt_mesh_trim(k0);return y
for 名 in 名单:
    n=TL.长度.get(名,48);fs=单 if 单 else range(n+(TL.接话 if 名==TL.镜[-1][0] else 0))
    for f in fs:
        p=f'{出}/{TL.起.get(名,9000)+f:04d}.png'
        if not 单 and ((TL.起.get(名,9000)+f)%隔 or os.path.exists(p)): continue
        t=time.time();写(帧图(名,f,n,TL.起.get(名,9000)+f),p);print(名,f,round(time.time()-t,2),flush=True)
