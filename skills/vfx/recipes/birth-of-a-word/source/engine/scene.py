"""把全场十五万个摆进镜头：近处每个单独蒙皮、单独动作，中景用姿势库，远景用粗网格。
布(C, 镜头, ...) 返回物体表；C 见 大厅.人群()。"""
import numpy as np
import rt, figure as X, stage as 台, acting as 演, hall as H
K=X.K
class 舞台:
    def __init__(s,种=11):
        s.C=H.人群(种);s.厅=rt.mesh(*H.转面(s.C['剖面']));s.台面,s.台身=H.圆台();s.中=None;s.远=None
        s.中=[H.姿库(t,.048,18,100+i) for i,t in enumerate(H.型名)];s.远=[H.姿库(t,.10,10,200+i) for i,t in enumerate(H.型名)]
        全推开(s.C,np.array([H.型宽[t] for t in H.型名+['不是']]));s.近网={};s.型序=np.array([H.型宽[t] for t in H.型名+['不是']])
    def 近皮(s,型,res,n,指=0):
        k=(型,res,指)
        if k not in s.近网: s.近网[k]=(rt.proto(*X.造型(型,res,指)),[])
        return rt.skins_new(s.近网[k][0],n)
def 朝(x,y,tx,ty): return np.arctan2(tx-x,-(ty-y))
def 混角(a,b,t): d=(b-a+np.pi)%(2*np.pi)-np.pi;return a+d*t
def 亲手(st,行,单):
    """把 行 里的小家伙按 单 摆好。单: [(x,y,z,体型,大小,字号,朝向或None,动作或字典,表情字典)]，写回人群表，动作记在 st.戏"""
    C=st.C;st.戏=getattr(st,'戏',{});assert len(行)>=len(单),(len(行),len(单));H.换字(C,行[:len(单)],[u[5] for u in 单])
    for i,(x,y,z,型,大,号,向,作,情) in zip(行,单): C['x'][i],C['y'][i],C['z'][i]=x,y,z;C['型'][i]=(H.型名+['不是']).index(型);C['大小'][i]=大;st.戏[int(i)]=(向,作,情)
    C['z'][行[len(单):]]-=900
def 布(st,眼,看,mm,近距=15.,中距=62.,近数=360,近res=.026,W=1920,权=None,导演=None,望镜头=1.,隐=None,种=5,主res=.012,t秒=0.,近集=None,活力=1.):
    """导演(i行号, 姿势行, 表情字典, 随机) 可以改近处任何一个。返回 物体表(小家伙在前 151,643 行，后面是大厅、台面、台身)、近处行号"""
    C=st.C;n=H.总数;eye=np.array(眼,float);f=np.array(看,float)-eye;f/=np.linalg.norm(f);P=np.stack([C['x'],C['y'],C['z']+.7],1);v=P-eye;dist=np.linalg.norm(v,axis=1);dep=v@f
    right=np.cross(f,[0,0,1.]);right/=np.linalg.norm(right);up=np.cross(right,f);hx=18/mm;hy=hx*9/16;inx=(np.abs(v@right)<dep*hx+1.6)&(np.abs(v@up)<dep*hy+1.8)&(dep>-.5)
    near=np.flatnonzero(inx&(dist<近距));near=near[np.argsort(dist[near])][:近数]
    if 近集 is not None: near=np.array([a for a in 近集 if dep[a]>-2.2 and dist[a]<70],int)   # 整镜固定同一批近景，不会中途换姿势
    O=台.物(n+3);t=C['型'];g=np.random.default_rng(种);var=g.integers(0,1<<30,n);far=dist>中距;yaw=C['朝向'].copy()
    toc=朝(C['x'],C['y'],eye[0],eye[1])+g.normal(0,.30,n);k=望镜头*np.clip((40-dist)/25,0,1);yaw=混角(yaw,toc,k)
    for i,名 in enumerate(H.型名):
        for lib,sel in((st.中[i],(t==i)&~far),(st.远[i],(t==i)&far)):
            q=np.flatnonzero(sel);ids,E=lib;z=var[q]%len(ids);O[q,台.网格]=ids[z];tab=台.装(台.物(len(ids)),名)
            for j,e in enumerate(E): 台.装(tab[j:j+1],名,None,e)
            keep=O[q][:,[台.网格]];O[q]=tab[z];O[q,台.网格]=keep[:,0]
    O[:n,台.字]=C['字'];O[:n,12:15]=C['色'];s=C['大小']*(1+0*g.random(n));c,q=np.cos(yaw),np.sin(yaw);w=g.normal(1,.05,n)
    O[:n,0]=c*s*w;O[:n,1]=-q*s;O[:n,4]=q*s*w;O[:n,5]=c*s;O[:n,10]=s*g.normal(1,.05,n);O[:n,3]=C['x'];O[:n,7]=C['y'];O[:n,11]=C['z']
    呼吸(O,C,t秒);相=C['呼']*6.283*7;速=3.2+2.6*((C['呼']*13)%1);O[:n,11]+=活力*(~far)*.075*np.maximum(0,np.sin(t秒*速+相))**2
    # 近处逐个摆
    if 隐 is not None: O[隐,11]-=500
    for i,名 in enumerate(H.型名+['不是']):
        q=near[t[near]==i]
        if len(q)==0: continue
        p=X.空姿(len(q));first=st.近皮(名,近res if 名!='不是' else 主res,len(q))
        for j,a in enumerate(q):
            r=np.random.default_rng([种,int(a)]);戏=getattr(st,'戏',{}).get(int(a));作=戏[1] if 戏 else 演.抽(权 or 演.想被选,r);pp,e=演.动作(作,r) if isinstance(作,str) else (dict(作),{})
            if 戏: e.update(戏[2] or {})
            p[j,K['x']],p[j,K['y']],p[j,K['z']]=C['x'][a],C['y'][a],C['z'][a];p[j,K['朝向']]=yaw[a] if not 戏 or 戏[0] is None else 戏[0];p[j,K['大小']]=C['大小'][a]
            for u,vv in pp.items(): p[j,K[u]]=(p[j,K[u]] if u in('z','朝向','大小') else 0)+vv*(C['大小'][a] if u=='z' else 1)
            dh=np.hypot(C['x'][a]-eye[0],C['y'][a]-eye[1]);el=np.arctan2(eye[2]-C['z'][a]-.8,dh);p[j,K['点头']]-=np.clip(el*.45,-.2,.45)*望镜头;e['视y']=e.get('视y',0)+np.clip(el*.7,-.4,.8)*望镜头*.6
            if not 戏: 活(p[j],e,t秒,r,活力); O[a,11]=0
            if 导演 is not None: 导演(int(a),p[j],e,r)
            b=O[a].copy();台.装(O[a:a+1],名,C['字'][a],e);O[a,[台.灯,台.芯光]]=b[[台.灯,台.芯光]]
            if '灯' in e: O[a,台.灯]=e['灯']
            if '芯光' in e: O[a,台.芯光]=e['芯光']
        指=[(getattr(st,'戏',{}).get(int(a)) or (0,0,{}))[2] or {} for a in q];指=[e.get('指',0) for e in 指]
        if any(指): first=st.近皮(名,近res if 名!='不是' else 主res,len(q),max(指,key=abs))
        rt.skins(first,X.骨阵(p,名),1);O[q,:12]=0;O[q,0]=O[q,5]=O[q,10]=1;O[q,台.网格]=first+np.arange(len(q))
    O[n]=台.物(1,st.厅,1,(.085,.075,.19),.42,0,.8)[0];O[n+1]=台.物(1,st.台面,1,(.62,.52,.40),.35,.2,.6)[0];O[n+2]=台.物(1,st.台身,0,(.40,.36,.55),.35,.2,1.)[0];O[n+2,[55,23]]=0;O[n+2,42]=0
    return O,near
def 呼吸(O,C,t=0.,底=.12,峰=1.5):
    """没被问到时的呼吸光：灯芯一点火种，肚里极弱的灯，像一阵阵慢浪走过看台"""
    n=H.总数;r,a=C['r'],C['角'];w=.5+.5*np.sin(a*4+r*.10-t*1.1+2.2*np.sin(a*2+r*.045+t*.3));w=w**4*(.15+.85*C['呼']**2)+.55*C['呼']**14
    O[:n,台.芯光]=.05+峰*w;O[:n,台.灯]=.004+底*w+.9*C['呼']**40
def 清场(C,眼,半径):
    """镜头脚下清出一圈（挪到看不见的井底外面去），返回挪走的行号，正好拿来当亲手摆的角色"""
    q=np.flatnonzero((np.hypot(C['x']-眼[0],C['y']-眼[1])<半径)&(np.abs(C['z']-眼[2])<6));return q

def 活(p,e,t,r,力=1.):
    """近处没有戏的小家伙一直在动：颠、晃、挥、眨眼，每个的快慢和相位都不同"""
    w,f=r.uniform(3.,7.5),r.uniform(0,6.28);a=np.sin(t*w+f);b=np.sin(t*w*.53+f*1.7);类=r.random();k=力
    p[K['侧弯']]+=.07*b*k;p[K['点头']]+=.035*a*k;p[K['歪头']]+=.06*np.sin(t*w*.41+f*2.3)*k;p[K['芯侧']]+=.28*np.sin(t*w*.9+f+1.)*k;p[K['芯弯']]+=.14*np.cos(t*w*.9+f)*k
    if 类<.45: h=max(0,a)**1.5;p[K['z']]+=.16*h*k;p[K['压扁']]*=1+(.07*h-.06*max(0,-a)**2)*k                       # 一蹦一蹦
    elif 类<.75: p[K['x']]+=.05*b*k;p[K['歪']]+=.05*b*k                                                         # 左右挤
    p[K['左手上']]+=.13*np.sin(t*w*1.3+f)*k;p[K['右手上']]+=.13*np.sin(t*w*1.3+f+1.2)*k;p[K['左手外']]+=.10*b*k;p[K['右手外']]+=.12*a*k
    q=(t+r.uniform(0,4))%r.uniform(2.2,4.2)
    if q<.17: e['上皮']=max(e.get('上皮',0),np.sin(np.pi*q/.17))
    e['视x']=np.clip(e.get('视x',0)+.35*np.sign(np.sin(t*w*.23+f*3))*(r.random()<.5),-1,1)
def 全推开(C,宽,轮=30,强=.45,锚=.05):
    """开场前把全场一次推开，挤但不穿；之后每帧位置不变"""
    from scipy.spatial import cKDTree
    q=np.c_[C['x'],C['y'],C['z']*2.];pr=cKDTree(q).query_pairs(1.45,output_type='ndarray');i,j=pr[:,0],pr[:,1];rad=宽[C['型']]*C['大小']*.96;x,y=C['x'].copy(),C['y'].copy();x0,y0=x.copy(),y.copy();n=len(x)
    for _ in range(轮):
        dx,dy=x[i]-x[j],y[i]-y[j];d=np.hypot(dx,dy)+1e-6;o=np.clip(rad[i]+rad[j]-d,0,None)*强*.5/d
        x+=np.bincount(i,o*dx,n)-np.bincount(j,o*dx,n)+(x0-x)*锚;y+=np.bincount(i,o*dy,n)-np.bincount(j,o*dy,n)+(y0-y)*锚
    C['x'],C['y']=x,y
def 沿途近集(st,眼们,半径=13.,最多=700):
    """镜头一路经过的眼位 → 整镜固定的近景名单（离路线最近的那些）"""
    P=np.stack([st.C['x'],st.C['y'],st.C['z']+.7],1);d=np.full(len(P),1e9)
    for e in 眼们: d=np.minimum(d,np.linalg.norm(P-np.asarray(e),axis=1))
    k=np.argsort(d)[:最多];return k[d[k]<半径]
