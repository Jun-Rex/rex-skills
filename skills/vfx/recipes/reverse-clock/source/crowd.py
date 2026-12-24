from street import *
import sys
def build(S,seed=3,half=9.5):
    st=Street(S,seed,half=half); st.signs(); return st
def crowd_meshes(S):
    out=[]; um=S.mesh(*umbrella(),crease=35)
    for i in range(9): v,t=cache('walk%d'%i,lambda i=i:walker(i/9,i%3,i)[0]); W=cache('walkw%d'%i,lambda i=i:(walker(i/9,i%3,i)[1][None],[[0,0,0]]))[0][0]; out.append((S.mesh(v,t,40),W))
    return out,um
def put_person(S,c,um,i,pos,yaw,sc=1.,umb='umb',tilt=(0,0),layer=2,lm=4,mat='crowd'):
    m,W=c[i%len(c)]; M=np.eye(4);M[:3,:3]=rz(yaw)*sc;M[:3,3]=pos; S.inst(m,M[:3],mat,layer=layer,lmask=lm)
    if umb:
        U=np.eye(4);U[:3,:3]=rx(tilt[0])@ry(tilt[1])*1.05; U[:3,3]=W+U[:3,:3]@A3(0,0,.62); S.inst(um,(M@U)[:3],umb,layer=layer,lmask=lm)
def zebra(w=2048,ext=20.):
    """斑马线（白漆），以主角为中心的贴图坐标"""
    im=np.zeros((w,w),np.uint8); y,x=np.mgrid[0:w,0:w]; X=(x+.5)/w*2*ext-ext;Y=(y+.5)/w*2*ext-ext; return im,X,Y
class Halo: # 街尽头悬在空中的巨大白霓虹盘
    def __init__(s,S,kind='sun'):
        s.S=S; P=[]
        n=60; 
        def ring(r0,r1,a0=0,a1=2*np.pi,n=96):
            a=np.linspace(a0,a1,n);V=np.concatenate([np.c_[r0*np.cos(a),0*a,r0*np.sin(a)],np.c_[r1*np.cos(a),0*a,r1*np.sin(a)]]);T=[]
            for i in range(n-1): T+=[(i,i+1,n+i+1),(i,n+i+1,n+i)]
            return V,np.array(T)
        P.append(ring(.0,.74)); P.append(ring(.93,1.0)); 
        for i in range(60):
            a=2*np.pi*i/60; big=i%5==0; h=.007 if not big else .021; P.append(ring(.735,.90 if not big else .80,a+h,a+2*np.pi/60-(.021 if (i+1)%5==0 else .007),3)); P.append(ring(.80,.90,a+h,a+2*np.pi/60-(.021 if (i+1)%5==0 else .007),3))
        s.m=S.mesh(*merge(P),crease=None)
    def put(s,pos,R): s.S.inst(s.m,xf(pos,(R,R,R)),'glow',layer=7,vis=1)
