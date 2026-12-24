"""「收愿望」的时间线：每一帧机位、焦距、灯在哪、火多亮，都只由帧号算。渲染和后期共用。"""
import numpy as np
B,C,停,总=0,96,180,288               # 近景、远景起点，停住，片尾
划=9                                  # 火柴着的那一帧
W,H=1920,1080
P=120                                 # 停住以后所有运动的周期（帧）
def 夹(x,a=0.,b=1.): return float(min(max(x,a),b))
def 缓(x): x=夹(x); return x*x*x*(x*(6*x-15)+10)
def 收(t,v0=1.0):
    """带着速度 v0 进来，最后速度和加速度都落到零"""
    t=夹(t); 
    # 五次 s(0)=0 s'(0)=v0 s''(0)=0 s(1)=1 s'(1)=0 s''(1)=0
    a3=10-6*v0; a4=-15+8*v0; a5=6-3*v0
    return v0*t+a3*t**3+a4*t**4+a5*t**5
def 闪(f,k=1.0,相=0.):
    """火苗明暗，120 帧一圈"""
    w=2*np.pi*f/P
    return 1+k*(.045*np.sin(5*w+相)+.035*np.sin(11*w+1.3+相)+.03*np.sin(17*w+2.1)+.02*np.sin(29*w+.4+相))
def 看(pos,目标,lens,滚=0.):
    pos=np.array(pos,float); d=np.array(目标,float)-pos; d/=np.linalg.norm(d)
    r=np.cross(d,[0,0,1.]); r/=np.linalg.norm(r); u=np.cross(r,d)
    return dict(pos=pos,R=np.stack([r,u,-d],1),lens=float(lens))   # R 的列 = 相机 x y z 轴
def 平视(pos,地平线,lens,偏=0.):
    """地平线：地平线落在画面高度的几分之几（0 顶 1 底）。只靠俯仰。"""
    fp=lens/36*W; a=np.arctan((地平线-.5)*H/fp)   # 往上仰 a
    return 看(pos,np.array(pos)+[np.sin(偏)*np.cos(a),np.cos(偏)*np.cos(a),np.sin(a)],lens)
def 投(cam,p):
    q=cam['R'].T@(np.array(p,float)-cam['pos']); fp=cam['lens']/36*W
    return W/2+fp*q[0]/-q[2],H/2-fp*q[1]/-q[2],-q[2]
def 反投(cam,u,v,d):
    fp=cam['lens']/36*W
    return cam['pos']+cam['R']@np.array([(u*W-W/2)/fp*d,-(v*H-H/2)/fp*d,-d])
def 段(f): return 'B' if f<C else 'C'

岸=np.array([0.,0.,.95])              # 点灯的地方，雪岸边
灯高远=1.25                           # 远景里灯的高（米），近景里是 0.5
def 机位(f):
    s=段(f)
    if s=='C':
        t=收((f-C)/(停-C),1.0)
        return 平视((0,-84+20*t,2.1-1.4*t),.50+.105*t,40)
    t=(f-B)/(C-B); e=缓(t)            # 近景，单位是米，原点在灯底圈中心附近
    return 看((.10-.10*e,-1.02-.42*e,-.10-.06*e),(0,0,.055+.17*e),42)
def 灯(f):
    """灯底圈中心的位置、倾斜、火多亮(0..1)、火柴多亮"""
    s=段(f); w=2*np.pi*f/P
    if s=='B':
        g=f-24
        柴=夹((f-划+1)/2.)*(1+2.8*np.exp(-max(f-划,0)/3.5))*闪(f*1.7,1.6)*(1-缓((g-34)/16))   # 划着那一下特别亮，再稳下来
        火=缓((g-24)/28)**1.5
        升=(夹((g-50)/22)**2.2)*.62
        return dict(p=np.array([0.004*np.sin(g*.2),0,升]),倾=(.02*np.sin(g*.13),.02*np.cos(g*.1)),火=火*闪(f),柴=max(柴,0.))
    # 灯的路线直接在画面里定：从岸边那一点匀匀地升到停住的位置，同时慢慢飘近
    t=(f-C)/(停-C); a=收(t,.55); b=收(t,.9); 相=机位(f)
    u=.5+.012*np.sin(np.pi*a)*(1-a); v=.503+(.30-.503)*a; d=np.exp(np.log(84.)+(np.log(24.)-np.log(84.))*b)
    p=反投(相,u,v,d)
    p=p+np.array([.10*np.sin(w),.05*np.cos(2*w),.085*np.sin(2*w+.6)])*缓((f-C)/40)
    return dict(p=p,倾=(.035*np.sin(w+.5),.03*np.sin(2*w)),火=1.0*闪(f),柴=0.)
if __name__=='__main__':
    for f in (0,9,23,60,95,96,110,130,150,170,180,240,299):
        c=机位(f); l=灯(f); q=投(c,l['p']); print(f,段(f),c['pos'].round(2),c['lens'],l['p'].round(2),'屏',[round(x,1) for x in q],'灯高px',round(灯高远*c['lens']/36*W/q[2],1),round(l['火'],2),round(l['柴'],2))
