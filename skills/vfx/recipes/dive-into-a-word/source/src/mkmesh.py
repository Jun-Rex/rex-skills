# 生成网格：圆柱、灯体、0-9 立体数字。输出 data/mesh.bin: int nmesh; 每个: int ntri; float P[ntri][3][3]; float N[ntri][3][3]
import numpy as np, mapbox_earcut as ec
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
out=[]
def add(P,N): out.append((np.asarray(P,np.float32),np.asarray(N,np.float32)))
def quad(P,N,a,b,c,d,na,nb,nc,nd):
    P+= [[a,b,c],[a,c,d]]; N+=[[na,nb,nc],[na,nc,nd]]
def nrm(v): v=np.asarray(v,float); return v/np.linalg.norm(v)
# --- 圆柱: 半径1 半高1, 顶部倒角
def cyl(n=28,b=0.14):
    P=[];N=[]
    prof=[(1,-1,1,0),(1,1-b,1,0)]
    for k in range(1,5):
        t=k/4*np.pi/2; prof.append((1-b+b*np.cos(t),1-b+b*np.sin(t),np.cos(t),np.sin(t)))
    prof.append((0,1,0,1))
    for i in range(n):
        a0=2*np.pi*i/n;a1=2*np.pi*(i+1)/n
        c0,s0,c1,s1=np.cos(a0),np.sin(a0),np.cos(a1),np.sin(a1)
        for (r0,z0,nr0,nz0),(r1,z1,nr1,nz1) in zip(prof[:-1],prof[1:]):
            quad(P,N,[r0*c0,r0*s0,z0],[r0*c1,r0*s1,z0],[r1*c1,r1*s1,z1],[r1*c0,r1*s0,z1],
                 [nr0*c0,nr0*s0,nz0],[nr0*c1,nr0*s1,nz0],[nr1*c1,nr1*s1,nz1],[nr1*c0,nr1*s0,nz1])
    add(P,N)
# --- 灯体: 体育场形外轮廓 + 超椭圆穹顶
HX,HY,HZ=0.090,0.335,0.115
def lamp(hx=HX,hy=HY,hz=HZ,m=20,p=3.0):
    P=[];N=[];cy=hy-hx
    ang=[];
    pts=[]
    for i in range(m+1): a=np.pi*i/m; pts.append((np.cos(a),np.sin(a),cy))
    for i in range(m+1): a=np.pi+np.pi*i/m; pts.append((np.cos(a),np.sin(a),-cy))
    n=len(pts)
    ds=np.sin(np.linspace(0,1,12)*np.pi/2)[::-1]   # 1..0
    def ring(d):
        z=hz*max(0,1-d**p)**(1/p)
        R=[]
        for (cx,sy,oy) in pts:
            nn=nrm([cx*d**(p-1)/hx,sy*d**(p-1)/hx,(z/hz)**(p-1)/hz]) if d>0 else np.array([0,0,1.])
            R.append(([cx*d*hx,oy+sy*d*hx,z],nn))
        return R
    rings=[[([cx*hx,oy+sy*hx,-hz],np.array([cx,sy,0.])) for (cx,sy,oy) in pts]]+[ring(d) for d in ds]
    for A,B in zip(rings[:-1],rings[1:]):
        for i in range(n):
            j=(i+1)%n
            quad(P,N,A[i][0],A[j][0],B[j][0],B[i][0],A[i][1],A[j][1],B[j][1],B[i][1])
    add(P,N)
# --- 数字
FONT='/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'
def digit(ch,f,gs,cap,th=0.30,b=0.05):
    pen=DecomposingRecordingPen(gs); gs[f.getBestCmap()[ord(ch)]].draw(pen)
    cs=[];cur=[]
    for op,a in pen.value:
        if op=='moveTo': cur=[a[0]]
        elif op=='lineTo': cur.append(a[0])
        elif op=='curveTo':
            p0=np.array(cur[-1],float);p1,p2,p3=[np.array(q,float) for q in a]
            for t in np.linspace(0,1,9)[1:]: cur.append(tuple((1-t)**3*p0+3*(1-t)**2*t*p1+3*(1-t)*t*t*p2+t**3*p3))
        elif op in('closePath','endPath'):
            c=[np.array(cur[0],float)]
            for q in cur[1:]:
                if np.linalg.norm(np.array(q)-c[-1])>1: c.append(np.array(q,float))
            if np.linalg.norm(c[0]-c[-1])<1: c.pop()
            cs.append(np.array(c))
    allp=np.vstack(cs); cx=(allp[:,0].min()+allp[:,0].max())/2
    cs=[(c-[cx,cap/2])/cap for c in cs]
    # 朝向: 外轮廓逆时针, 内孔顺时针
    area=[0.5*np.sum(c[:,0]*np.roll(c[:,1],-1)-c[:,1]*np.roll(c[:,0],-1)) for c in cs]
    big=np.argmax(np.abs(area))
    if area[big]<0: cs=[c[::-1] for c in cs]
    P=[];N=[];inner=[];
    K=5
    for c in cs:
        n=len(c);e=np.roll(c,-1,0)-c;e/=np.linalg.norm(e,axis=1)[:,None]
        en=np.stack([e[:,1],-e[:,0]],1)  # 外法线
        pn=np.roll(en,1,0)
        m=en+pn;m/=np.linalg.norm(m,axis=1)[:,None]
        ml=1/np.clip(np.sum(m*en,1),0.5,1)
        off=m*ml[:,None]
        sharp=np.sum(en*pn,1)<0.8
        nA=np.where(sharp[:,None],en,m)               # 边起点法线
        nB=np.roll(np.where(sharp[:,None],pn,m),-1,0) # 边终点法线
        lev=[(0,0,0.0)]+[(b*(1-np.cos(t)),0,t) for t in np.linspace(0,np.pi/2,K)]
        zs=[-th/2]+[th/2-b+b*np.sin(t) for t in np.linspace(0,np.pi/2,K)]
        for l in range(len(lev)-1):
            i0,i1=lev[l][0],lev[l+1][0];t0,t1=lev[l][2],lev[l+1][2];z0,z1=zs[l],zs[l+1]
            A=c-off*i0;B=c-off*i1
            for i in range(n):
                j=(i+1)%n
                f3=lambda q,z:[q[0],q[1],z]
                g=lambda q,t:[q[0]*np.cos(t),q[1]*np.cos(t),np.sin(t)]
                quad(P,N,f3(A[i],z0),f3(A[j],z0),f3(B[j],z1),f3(B[i],z1),g(nA[i],t0),g(nB[i],t0),g(nB[i],t1),g(nA[i],t1))
        inner.append(c-off*b)
    order=np.argsort([-abs(a) for a in area]);V=np.vstack([inner[i] for i in order]);ends=np.cumsum([len(inner[i]) for i in order]).astype(np.uint32)
    T=ec.triangulate_float64(V,ends).reshape(-1,3)
    for t in T:
        P.append([[V[k][0],V[k][1],th/2] for k in t]);N.append([[0,0,1]]*3)
        P.append([[V[k][0],V[k][1],-th/2] for k in t]);N.append([[0,0,-1]]*3)
    add(P,N)
cyl();lamp()
f=TTFont(FONT);gs=f.getGlyphSet();cap=f['OS/2'].sCapHeight
for ch in '0123456789': digit(ch,f,gs,cap)
with open('data/mesh.bin','wb') as fo:
    np.array([len(out)],np.int32).tofile(fo)
    for P,N in out:
        np.array([len(P)],np.int32).tofile(fo);P.tofile(fo);N.tofile(fo);print(len(P),P.min((0,1)),P.max((0,1)))
