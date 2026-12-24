"""把取好的手骨架摆成想要的姿势：自己算蒙皮，不靠骨架动画。单位米。"""
import os,sys; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'common')]
import paths,numpy as np
from scipy.optimize import minimize
D=paths.工作; 指=('thumb','index-finger','middle-finger','ring-finger','pinky-finger')
def 取():
    import bpy
    r={}
    for s in ('left','right'):
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=paths.手夹+f'/{s}.glb')
        o=[x for x in bpy.data.objects if x.type=='MESH' and 'hand' in x.name][0]; a=o.parent; me=o.data
        r[s+'v']=np.array([o.matrix_world@v.co for v in me.vertices]); r[s+'名']=np.array([g.name for g in o.vertex_groups]); W=np.zeros((len(me.vertices),len(o.vertex_groups)))
        for v in me.vertices:
            for g in v.groups: W[v.index,g.group]=g.weight
        r[s+'w']=W/np.maximum(W.sum(1,keepdims=True),1e-9); me.calc_loop_triangles(); r[s+'f']=np.array([t.vertices[:] for t in me.loop_triangles])
        r[s+'j']=np.array([(a.matrix_world@a.data.bones[n].head_local) for n in r[s+'名']])
    paths.整存(D+'/手.npz',lambda t: np.savez(t,**r))
def 转(轴,角):
    a=np.asarray(轴,float); a=a/np.linalg.norm(a); K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]); return np.eye(3)+np.sin(角)*K+(1-np.cos(角))*K@K
class 手:
    def __init__(s,哪):
        if not os.path.exists(D+'/手.npz'): 取()
        z=np.load(D+'/手.npz'); s.v,s.f,s.w,s.j,名=[z[哪+k] for k in 'vfwj名']; s.号={n:i for i,n in enumerate(名)}; s.哪=哪
        J=lambda n:s.j[s.号[n]]; s.腕=J('wrist'); 前=J('middle-finger-phalanx-proximal')-s.腕; 前/=np.linalg.norm(前)
        横=J('index-finger-phalanx-proximal')-J('pinky-finger-phalanx-proximal'); 横-=横@前*前; 横/=np.linalg.norm(横)   # 小指 → 食指
        n=np.cross(前,横); 掌=n if ((s.v-J('middle-finger-phalanx-proximal'))@n).mean()*0+((J('thumb-tip')-s.腕)@n)>0 else -n     # 掌心朝向
        s.前,s.横,s.掌=前,横,掌
        s.B=np.stack([横,前,掌],1)                                  # 手自己的坐标：横、前、掌心
    def 摆(s,角,外=None):
        """角：{指:(根弯,中弯,末弯,岔开)}，弧度；拇指是 (掌骨内收, 掌骨转, 近节弯, 末节弯)"""
        R=np.repeat(np.eye(3)[None],len(s.号),0); t=np.zeros((len(s.号),3))
        for g in 指:
            链=[k for k in ('metacarpal','phalanx-proximal','phalanx-intermediate','phalanx-distal','tip') if g+'-'+k in s.号]; a=角.get(g,(0,)*4)
            Rp=np.eye(3); tp=np.zeros(3)
            for k in 链:
                i=s.号[g+'-'+k]; p=s.j[i]; r=np.eye(3)
                if g=='thumb':
                    d=s.j[s.号['thumb-phalanx-distal']]-s.j[s.号['thumb-phalanx-proximal']]; d/=np.linalg.norm(d); 弯=np.cross(d,s.掌*.55-s.横*.85)
                    if k=='metacarpal': r=转(s.前,a[1]*(1 if s.哪=='right' else -1))@转(np.cross(d,s.掌),a[0])
                    if k=='phalanx-proximal': r=转(弯,a[2])
                    if k=='phalanx-distal': r=转(弯,a[3])
                else:
                    d=s.j[s.号[g+'-phalanx-intermediate']]-s.j[s.号[g+'-phalanx-proximal']]; d/=np.linalg.norm(d); 轴=np.cross(d,s.掌)
                    if k=='phalanx-proximal': r=转(s.掌,a[3]*(1 if s.哪=='right' else -1))@转(轴,a[0])
                    if k=='phalanx-intermediate': r=转(轴,a[1])
                    if k=='phalanx-distal': r=转(轴,a[2])
                R[i]=Rp@r; t[i]=Rp@p+tp-R[i]@p; Rp,tp=R[i],t[i]
        v=np.einsum('vb,bij,vj->vi',s.w,R,s.v)+s.w@t; j=np.einsum('bij,bj->bi',R,s.j)+t
        return v,j
    def 捏(s,角0,离=.012,锁=('thumb','index-finger')):
        """调拇指和食指，让两个指肚正好捏住"""
        x0=np.concatenate([角0[k] for k in 锁]); T=[s.号['thumb-tip'],s.号['index-finger-tip'],s.号['thumb-phalanx-distal'],s.号['index-finger-phalanx-distal']]
        def 角(x): a=dict(角0); [a.__setitem__(k,tuple(x[4*i:4*i+4])) for i,k in enumerate(锁)]; return a
        def e(x):
            _,j=s.摆(角(x)); a,b=j[T[0]],j[T[1]]; return 4e4*(np.linalg.norm(a-b)-离)**2+.25*((x-x0)**2).sum()
        return 角(minimize(e,x0,method='Powell',options=dict(maxiter=6)).x)
