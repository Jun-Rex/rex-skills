"""「角落」和「我」共用的墙根：同一批邻居、同一个老位置。备场() 只跑一次，帧里只改位置和戏。"""
from common import *
K=X.K
# (右, 后, 体型, 大小, 字, 朝向, 平时的动作, 被选中时的动作, 被选中时表情)
邻=[(.74,.00,'提灯',1.12,'当然',.10,'举双手','惊',dict(视x=-.9,视y=-.5)),(-.80,.04,'火苗',1.16,'每个人',-.10,'举手选我','看邻居',dict(视x=.9,视y=-.6)),
 (1.64,-.18,'蜡烛',1.10,'不一定',.05,'举手选我','惊',dict(视x=-.9,视y=-.5)),(-1.77,-.12,'汤圆',1.12,'你',-.05,'举双手','着急',dict(视x=.9,视y=-.2)),
 (2.62,.0,'灯泡',1.08,'作为',.1,'举双手','看邻居',dict(视x=-.9)),(-2.77,.02,'提灯',1.08,'如果你',.0,'挥手','惊',dict(视x=.9)),
 (1.55,-1.35,'汤圆',.98,'没有',.15,'举手选我','看邻居',{}),(-1.62,-1.42,'灯泡',.98,'我们',-.2,'举双手','看邻居',{}),(3.4,-.9,'火苗',1.05,'可能',.1,'举双手','惊',dict(视x=-.9)),(-3.5,-.8,'蜡烛',1.0,'不要',.1,'踮脚','着急',dict(视x=.9))]
hr=R[墙排]
def 备场(st,机位,mm):
    旧={k:(v.copy() if hasattr(v,'copy') else v) for k,v in st.C.items()};戏=dict(getattr(st,'戏',{}));C=st.C
    词,_=H.近处词();号={w:i for i,w,_ in 词};号[T.主角]=台.号(T.主角)
    行=np.flatnonzero((np.abs(C['x'])<4.3)&(C['y']>hr-7.5)&(C['y']<hr+.5));单=[(0,心[1],心[2],'不是',.70,号[T.主角],0,{},{})]
    for u,v,型,大,w,向,作,作2,情2 in 邻: y=心[1]+v;单.append((u,y,H.高(y),型,大,号[w],向,作,{}))
    S.亲手(st,行,单);d=np.hypot(C['x'],C['y']-hr)+np.where(C['z']<-100,1e4,0);用=set(u[5] for u in 单);idx=[i for i,_,_ in 词 if i not in 用];序=np.argsort(d);序=序[~np.isin(序,行)][:len(idx)];H.换字(C,序,idx)
    P=np.stack([C['x'],C['y'],C['z']+.7],1);近=np.zeros(len(P),bool);dm=np.full(len(P),1e9)
    for 眼,看 in 机位:                                  # 一路上看得见的都算近景，整镜不变
        f=看-眼;f=f/np.linalg.norm(f);v=P-眼;ds=np.linalg.norm(v,axis=1);dep=v@f;r=np.cross(f,[0,0,1.]);r/=np.linalg.norm(r);u=np.cross(r,f);hx=18/mm
        近|=(np.abs(v@r)<dep*hx+1.6)&(np.abs(v@u)<dep*hx*9/16+1.8)&(dep>-.5)&(ds<17);dm=np.minimum(dm,ds)
    q=np.flatnonzero(近);q=q[np.argsort(dm[q])][:270];q=np.union1d(q,行[:len(单)]);新={k:(v.copy() if hasattr(v,'copy') else v) for k,v in C.items()};st.C.update(旧);st.戏=戏
    # 邻居两套姿势先定死
    g=[np.random.default_rng([77,i]) for i in range(len(邻))];甲=[演.动作(n[6],r,False) for n,r in zip(邻,g)];乙=[演.动作(n[7],r,n[0]>0 if n[7]=='看邻居' else False) for n,r in zip(邻,g)]
    for i,n in enumerate(邻): 乙[i][1].update(n[8])
    return dict(C=新,行=行[:len(单)],近=q,甲=甲,乙=乙)
def 皮(st,W):
    for n in H.型名: st.近皮(n,近细(W),1)
    for 指 in (0,1): st.近皮('不是',主细(W),1,指)
def 近细(W): return .016 if W>=1500 else .022
def 主细(W): return .010 if W>=1500 else .016
def 上场(st,s,位,戏们):
    """位: [(x偏,y偏)]，戏们: [(朝向,姿势,表情)]，第 0 个是主角"""
    st.C.update({k:(v.copy() if hasattr(v,'copy') else v) for k,v in s['C'].items()});st.戏={}
    for i,(dx,dy),w in zip(s['行'],位,戏们): st.C['x'][i]+=dx;st.C['y'][i]+=dy;st.戏[int(i)]=w
def 列(f,表):
    """表: 名=[(帧,值),...] → 这一帧的字典"""
    return {k:float(线(f,v)) if isinstance(v,list) else v for k,v in 表.items()}
def 眨(f,中,半=2.): return max(0.,1-abs(f-中)/半)**.6
