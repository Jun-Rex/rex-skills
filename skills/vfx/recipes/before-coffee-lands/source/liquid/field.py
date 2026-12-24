# 稀疏有向距离场 + 表面网 (surface nets) 提取。单位米。
# 三类笔画：薄片(样条曲面+厚度+边缘距离+圆边半径)、拉丝(变半径折线)、水珠(椭球)；同类之间用平滑并接。
import numpy as np, numba as nb
from scipy.ndimage import spline_filter1d
from scipy.spatial import cKDTree
B=16; BIG=.02
@nb.njit(cache=True,inline='always',fastmath=True)
def smin(a,b,k):
    d=abs(a-b)
    if d>=k or k<=0: return a if a<b else b
    h=(k-d)/k; return (a if a<b else b)-h*h*h*k/6.
@nb.njit(cache=True,inline='always',fastmath=True)
def bw(t,w,d):
    u=1-t; w[0]=u*u*u/6; w[1]=(3*t*t*t-6*t*t+4)/6; w[2]=(3*u*u*u-6*u*u+4)/6; w[3]=t*t*t/6
    d[0]=-u*u/2; d[1]=(9*t*t-12*t)/6; d[2]=(-9*u*u+12*u)/6; d[3]=t*t/2
@nb.njit(cache=True,fastmath=True)
def sheet_phi(F,px,py,pz,ij,wi,di,wj,dj,V,A,Bb):
    ni,nj=F.shape[0],F.shape[1]; i,j=ij[0],ij[1]
    for it in range(5):
        i=min(max(i,1.),ni-3.); j=min(max(j,1.),nj-3.)
        i0=int(i); j0=int(j); bw(i-i0,wi,di); bw(j-j0,wj,dj)
        nc=6 if it==4 else 3
        for c in range(nc): V[c]=0
        for c in range(3): A[c]=0; Bb[c]=0
        for a in range(4):
            for b in range(4):
                w=wi[a]*wj[b]; wa=di[a]*wj[b]; wb=wi[a]*dj[b]
                f=F[i0-1+a,j0-1+b]
                for c in range(nc): V[c]+=w*f[c]
                for c in range(3): A[c]+=wa*f[c]; Bb[c]+=wb*f[c]
        rx=px-V[0]; ry=py-V[1]; rz=pz-V[2]
        if it==4: break
        aa=A[0]*A[0]+A[1]*A[1]+A[2]*A[2]; bb=Bb[0]*Bb[0]+Bb[1]*Bb[1]+Bb[2]*Bb[2]; ab=A[0]*Bb[0]+A[1]*Bb[1]+A[2]*Bb[2]
        ga=A[0]*rx+A[1]*ry+A[2]*rz; gb=Bb[0]*rx+Bb[1]*ry+Bb[2]*rz; D=aa*bb-ab*ab+1e-30
        u=(bb*ga-ab*gb)/D; v=(aa*gb-ab*ga)/D
        u=min(max(u,-6.),6.); v=min(max(v,-6.),6.); i+=u; j+=v
    ij[0]=i; ij[1]=j
    # 切面残差 = 落在参数域外的距离
    nx=A[1]*Bb[2]-A[2]*Bb[1]; ny=A[2]*Bb[0]-A[0]*Bb[2]; nz=A[0]*Bb[1]-A[1]*Bb[0]; nn=np.sqrt(nx*nx+ny*ny+nz*nz)+1e-30
    dn=(rx*nx+ry*ny+rz*nz)/nn; d2=rx*rx+ry*ry+rz*rz; tan=np.sqrt(max(d2-dn*dn,0.))
    h=V[3]; e=V[4]-tan; R=max(V[5],h*1.02); c=.85*R
    rim=np.sqrt((e-c)**2+dn*dn)-R
    if h<=0: return BIG
    film=max(abs(dn)-h,c-e)
    return smin(rim,film,1.5*R)
@nb.njit(cache=True,fastmath=True)
def pool_phi(px,py,pz,P):
    # 杯里剩的咖啡：圆柱内腔 ∩ 液面以下。P=[cx,cy,cz, 轴向(3), 半径, 半长, 液面点(3), 液面法线(3), 有无]
    rx=px-P[0]; ry=py-P[1]; rz=pz-P[2]; a=rx*P[3]+ry*P[4]+rz*P[5]
    rad=np.sqrt(max(rx*rx+ry*ry+rz*rz-a*a,0.))-P[6]; en=abs(a)-P[7]
    s=(px-P[8])*P[11]+(py-P[9])*P[12]+(pz-P[10])*P[13]
    k=.003; m=-smin(-rad,-en,k); return -smin(-m,-s,k)
@nb.njit(cache=True,parallel=True,fastmath=True)
def eval_blocks(org,vox,Fs,Foff,Fshape,sinit,shas,ksheet,cptr,cidx,seg,segc,ck,bptr,bidx,ball,bk,pool,phas):
    nb_=org.shape[0]; n=B+1; out=np.full((nb_,n,n,n),BIG,np.float32)
    for q in nb.prange(nb_):
        P=out[q]; ox,oy,oz=org[q]*B*vox
        wi=np.empty(4);di=np.empty(4);wj=np.empty(4);dj=np.empty(4);V=np.empty(6);A=np.empty(3);Bb=np.empty(3);ij=np.empty(2)
        for s in range(shas.shape[1]):
            if not shas[q,s]: continue
            ni,nj=Fshape[s]; F=Fs[Foff[s]:Foff[s]+ni*nj*6].reshape((ni,nj,6))
            for x in range(n):
                for y in range(n):
                    for z in range(n):
                        k=min(x//4,3)*16+min(y//4,3)*4+min(z//4,3)
                        if sinit[q,s,k,0]<-1: continue
                        ij[0]=sinit[q,s,k,0]; ij[1]=sinit[q,s,k,1]
                        f=sheet_phi(F,ox+x*vox,oy+y*vox,oz+z*vox,ij,wi,di,wj,dj,V,A,Bb)
                        P[x,y,z]=smin(P[x,y,z],f,ksheet)
        if phas[q]:
            for x in range(n):
                for y in range(n):
                    for z in range(n): P[x,y,z]=smin(P[x,y,z],pool_phi(ox+x*vox,oy+y*vox,oz+z*vox,pool),.004)
        # 拉丝：同一条里取最小，条与条之间平滑并接
        i=cptr[q]; T=np.empty((n,n,n),np.float32)
        while i<cptr[q+1]:
            c=segc[cidx[i]]; T[:]=BIG
            while i<cptr[q+1] and segc[cidx[i]]==c:
                g=seg[cidx[i]]; i+=1
                m=max(g[3],g[7])+2.5*vox+ck[c]
                x0=max(int((min(g[0],g[4])-m-ox)/vox),0);x1=min(int((max(g[0],g[4])+m-ox)/vox)+1,B)
                y0=max(int((min(g[1],g[5])-m-oy)/vox),0);y1=min(int((max(g[1],g[5])+m-oy)/vox)+1,B)
                z0=max(int((min(g[2],g[6])-m-oz)/vox),0);z1=min(int((max(g[2],g[6])+m-oz)/vox)+1,B)
                dx=g[4]-g[0];dy=g[5]-g[1];dz=g[6]-g[2];l2=dx*dx+dy*dy+dz*dz+1e-20
                for x in range(x0,x1+1):
                    for y in range(y0,y1+1):
                        for z in range(z0,z1+1):
                            rx=ox+x*vox-g[0];ry=oy+y*vox-g[1];rz=oz+z*vox-g[2]
                            t=min(max((rx*dx+ry*dy+rz*dz)/l2,0.),1.)
                            d=np.sqrt((rx-t*dx)**2+(ry-t*dy)**2+(rz-t*dz)**2)-(g[3]+t*(g[7]-g[3]))
                            if d<T[x,y,z]: T[x,y,z]=d
            for x in range(n):
                for y in range(n):
                    for z in range(n):
                        if T[x,y,z]<BIG: P[x,y,z]=smin(P[x,y,z],T[x,y,z],ck[c])
        for ii in range(bptr[q],bptr[q+1]):
            w=ball[bidx[ii]]; k=bk[bidx[ii]]   # 中心3 半径3 旋转9
            for x in range(n):
                for y in range(n):
                    for z in range(n):
                        rx=ox+x*vox-w[0];ry=oy+y*vox-w[1];rz=oz+z*vox-w[2]
                        a=rx*w[6]+ry*w[7]+rz*w[8]; b=rx*w[9]+ry*w[10]+rz*w[11]; c_=rx*w[12]+ry*w[13]+rz*w[14]
                        k0=np.sqrt((a/w[3])**2+(b/w[4])**2+(c_/w[5])**2); k1=np.sqrt((a/w[3]**2)**2+(b/w[4]**2)**2+(c_/w[5]**2)**2)+1e-12
                        P[x,y,z]=smin(P[x,y,z],k0*(k0-1)/k1 if k0>.2 else -min(w[3],w[4],w[5])*.8,k)
    return out
def csr(pairs_b,pairs_i,nb_):
    o=np.lexsort((pairs_i,pairs_b)); pairs_b=pairs_b[o]; pairs_i=pairs_i[o]
    return np.searchsorted(pairs_b,np.arange(nb_+1)).astype(np.int64),pairs_i.astype(np.int64)
def cover(lo,hi,bs):
    # 每个包围盒覆盖的块
    a=np.floor(lo/bs).astype(np.int64); b=np.floor(hi/bs).astype(np.int64); n=(b-a+1); m=n.prod(1); idx=np.repeat(np.arange(len(a)),m)
    k=np.arange(m.sum())-np.repeat(np.cumsum(m)-m,m); nn=n[idx]
    return np.stack([a[idx,0]+k//(nn[:,1]*nn[:,2]),a[idx,1]+(k//nn[:,2])%nn[:,1],a[idx,2]+k%nn[:,2]],1),idx
OFF=1<<20
def key(ijk): return ((ijk[:,0]+OFF)<<42)|((ijk[:,1]+OFF)<<21)|(ijk[:,2]+OFF)
def unkey(k): m=(1<<21)-1; return np.stack([(k>>42)-OFF,((k>>21)&m)-OFF,(k&m)-OFF],1)
@nb.njit(cache=True)
def nets(phi,org):
    nb_=phi.shape[0]; cells=[];pos=[];q0=[]
    for q in range(nb_):
        P=phi[q]; bx,by,bz=org[q]*B
        for x in range(B):
            for y in range(B):
                for z in range(B):
                    s=0
                    for c in range(8):
                        if P[x+(c&1),y+((c>>1)&1),z+(c>>2)]<0: s+=1
                    if s==0 or s==8: continue
                    sx=0.;sy=0.;sz=0.;m=0
                    for a in range(3):
                        for u in range(2):
                            for v in range(2):
                                if a==0: A=(0,u,v);C=(1,u,v)
                                elif a==1: A=(u,0,v);C=(u,1,v)
                                else: A=(u,v,0);C=(u,v,1)
                                f=P[x+A[0],y+A[1],z+A[2]];g=P[x+C[0],y+C[1],z+C[2]]
                                if (f<0)!=(g<0):
                                    t=f/(f-g); sx+=A[0]+t*(C[0]-A[0]);sy+=A[1]+t*(C[1]-A[1]);sz+=A[2]+t*(C[2]-A[2]);m+=1
                    cells.append((bx+x,by+y,bz+z)); pos.append((bx+x+sx/m,by+y+sy/m,bz+z+sz/m))
                    f=P[x,y,z]<0
                    for a in range(3):
                        g=P[x+(a==0),y+(a==1),z+(a==2)]<0
                        if f!=g: q0.append((bx+x,by+y,bz+z,a,1 if f else 0))
    return cells,pos,q0
@nb.njit(cache=True,parallel=True,fastmath=True)
def project(phi,lut,org0,dims,v,vox,maxs):
    # 用三线性插值的场把顶点拉回零面
    for i in nb.prange(v.shape[0]):
        for it in range(3):
            c=np.empty(3,np.int64); f=np.empty(3)
            for a in range(3): t=v[i,a]; c[a]=int(np.floor(t)); f[a]=t-c[a]
            bi=c//B-org0
            if (bi<0).any() or (bi>=dims).any(): break
            q=lut[bi[0],bi[1],bi[2]]
            if q<0: break
            l=c%B; P=phi[q]; s=0.;gx=0.;gy=0.;gz=0.
            for k in range(8):
                a=k&1;b=(k>>1)&1;d=k>>2; p=P[l[0]+a,l[1]+b,l[2]+d]
                wx=f[0] if a else 1-f[0];wy=f[1] if b else 1-f[1];wz=f[2] if d else 1-f[2]
                s+=p*wx*wy*wz;gx+=p*(1 if a else -1)*wy*wz;gy+=p*wx*(1 if b else -1)*wz;gz+=p*wx*wy*(1 if d else -1)
            g=gx*gx+gy*gy+gz*gz+1e-20; st=-s/g*.8
            m=np.sqrt(g)*abs(st)
            if m>maxs: st*=maxs/m
            v[i,0]+=st*gx;v[i,1]+=st*gy;v[i,2]+=st*gz
@nb.njit(cache=True)
def taubin(v,f,n,lam,mu):
    N=v.shape[0]; acc=np.empty_like(v); cnt=np.empty(N)
    for it in range(2*n):
        acc[:]=0;cnt[:]=0;l=lam if it%2==0 else mu
        for t in range(f.shape[0]):
            for a in range(3):
                i=f[t,a];j=f[t,(a+1)%3]
                for c in range(3): acc[i,c]+=v[j,c];
                cnt[i]+=1
        for i in range(N):
            if cnt[i]>0:
                for c in range(3): v[i,c]+=l*(acc[i,c]/cnt[i]-v[i,c])
def build(vox,sheets,chains,balls,pool=None,ksheet=.005,smooth=4,log=print):
    """sheets: [F(ni,nj,6)=xyz,半厚,边距,圆边半径]; chains:[(pts,r,k)]; balls:[(c,r3,rot,k)]"""
    bs=B*vox; keys=[]; pad=3*vox
    segs=[];segc=[];ck=[]
    for c,(p,r,k) in enumerate(chains):
        segs.append(np.concatenate([p[:-1],r[:-1,None],p[1:],r[1:,None]],1)); segc.append(np.full(len(p)-1,c)); ck.append(k)
    seg=np.concatenate(segs) if segs else np.zeros((0,8)); segc=np.concatenate(segc) if segs else np.zeros(0,int); ck=np.array(ck if ck else [0.])
    def boxes(lo,hi): c,i=cover(lo,hi,bs); return key(c),i
    if len(seg):
        m=np.maximum(seg[:,3],seg[:,7])+pad; m2=m+ck[segc]
        lo=np.minimum(seg[:,:3],seg[:,4:7]); hi=np.maximum(seg[:,:3],seg[:,4:7])
        keys.append(boxes(lo-m[:,None],hi+m[:,None])[0]); sk=boxes(lo-m2[:,None],hi+m2[:,None])
    ball=np.array([np.concatenate([c,r,R.ravel()]) for c,r,R,k in balls]) if balls else np.zeros((0,15)); bk=np.array([b[3] for b in balls] if balls else [0.])
    if len(ball):
        m=ball[:,3:6].max(1)+pad; keys.append(boxes(ball[:,:3]-m[:,None],ball[:,:3]+m[:,None])[0]); m2=m+bk; bk_=boxes(ball[:,:3]-m2[:,None],ball[:,:3]+m2[:,None])
    trees=[];Fl=[];Foff=[0];Fsh=[]
    for F in sheets:
        G=F.copy(); ok=F[...,4]>-1.5*F[...,5]-pad; P=F[ok]; m=np.maximum(P[:,3],P[:,5])*1.15+pad
        kk=boxes(P[:,:3]-m[:,None],P[:,:3]+m[:,None])[0]; keys.append(np.unique(kk))
        for c in range(6): G[...,c]=spline_filter1d(spline_filter1d(F[...,c],3,0,mode='mirror'),3,1,mode='mirror')
        Fl.append(G.ravel()); Foff.append(Foff[-1]+G.size); Fsh.append(F.shape[:2])
        ii,jj=np.nonzero(ok); trees.append((cKDTree(F[ok][:,:3]),ii,jj,F[ok]))
    if pool is not None:
        c=pool[:3]; r=pool[6]+pool[7]; keys.append(np.unique(boxes((c-r)[None],(c+r)[None])[0]))
    K=np.unique(np.concatenate(keys)); org=unkey(K); n=len(K)
    ns=max(len(sheets),1); shas=np.zeros((n,ns),bool); sinit=np.full((n,ns,64,2),-9.,np.float32)
    g=(np.stack(np.meshgrid(*[np.arange(4)]*3,indexing='ij'),-1).reshape(-1,3)*4+2)*vox
    for s,(tr,ii,jj,P) in enumerate(trees):
        ctr=(org*bs)+bs/2; d,_=tr.query(ctr,distance_upper_bound=.014+bs,workers=2); near=np.nonzero(np.isfinite(d))[0]
        q=(org[near]*bs)[:,None]+g[None]; d,i=tr.query(q.reshape(-1,3),workers=2,distance_upper_bound=.016); d=d.reshape(len(near),64); i=i.reshape(len(near),64)
        fin=np.isfinite(d); i2=np.where(fin,i,0); lim=np.maximum(P[i2,3],P[i2,5])*1.3+ksheet+4*vox*1.8
        ok=fin&(d<lim); v=np.stack([ii[i2],jj[i2]],-1).astype(np.float32); v[~ok]=-9; sinit[near,s]=v; shas[near,s]=ok.any(1)
    def mk(ki):
        kk,i=ki; j=np.searchsorted(K,kk); j[j>=n]=0; ok=K[j]==kk; return csr(j[ok],i[ok],n)
    cptr,cidx=mk(sk) if len(seg) else (np.zeros(n+1,np.int64),np.zeros(0,np.int64)); bptr,bidx=mk(bk_) if len(ball) else (np.zeros(n+1,np.int64),np.zeros(0,np.int64))
    phas=np.zeros(n,bool); pl=np.zeros(14)
    if pool is not None: pl=pool; phas=(np.abs(org*bs+bs/2-pool[:3])<pool[6]+pool[7]+bs).all(1)
    phi=eval_blocks(org,vox,np.concatenate(Fl) if Fl else np.zeros(1),np.array(Foff,np.int64),np.array(Fsh if Fsh else [(0,0)],np.int64),sinit,shas,ksheet,cptr,cidx,seg if len(seg) else np.zeros((1,8)),segc.astype(np.int64),ck,bptr,bidx,ball if len(ball) else np.zeros((1,15)),bk,pl,phas)
    cells,pos,q0=nets(phi,org); cells=np.array(cells,np.int64); v=np.array(pos); q0=np.array(q0,np.int64)
    ck_=key(cells); o=np.argsort(ck_); ck_=ck_[o]; v=v[o]
    # 每条穿面的棱连四个格子
    d=np.array([[[0,-1,-1],[0,0,-1],[0,0,0],[0,-1,0]],[[-1,0,-1],[-1,0,0],[0,0,0],[0,0,-1]],[[-1,-1,0],[0,-1,0],[0,0,0],[-1,0,0]]])
    c4=q0[:,None,:3]+d[q0[:,3]]; kk=key(c4.reshape(-1,3)); j=np.searchsorted(ck_,kk); j[j>=len(ck_)]=0; ok=(ck_[j]==kk).reshape(-1,4).all(1); quad=j.reshape(-1,4)
    if (~ok).sum(): log('缺角棱',(~ok).sum())
    fl=q0[:,4]==0; quad[fl]=quad[fl][:,::-1]; quad=quad[ok]
    lo=org.min(0); dims=org.max(0)-lo+1; lut=np.full(dims,-1,np.int64); lut[tuple((org-lo).T)]=np.arange(n)
    project(phi/vox,lut,lo,dims,v,vox,.5)
    # 取短对角线切三角
    a,b,c,e=[v[quad[:,i]] for i in range(4)]; sw=((a-c)**2).sum(1)<=((b-e)**2).sum(1)
    f=np.where(sw[:,None,None],np.stack([quad[:,[0,1,2]],quad[:,[0,2,3]]],1),np.stack([quad[:,[0,1,3]],quad[:,[1,2,3]]],1)).reshape(-1,3)
    if smooth: taubin(v,f,smooth,.5,-.52)
    log(f'块{n} 顶点{len(v)} 面{len(f)}'); return v*vox,f
def ply(path,v,f):
    a=np.empty(len(f),dtype=[('n','u1'),('i','<i4',(3,))]); a['n']=3; a['i']=f
    with open(path,'wb') as h:
        h.write(f'ply\nformat binary_little_endian 1.0\nelement vertex {len(v)}\nproperty float x\nproperty float y\nproperty float z\nelement face {len(f)}\nproperty list uchar int vertex_indices\nend_header\n'.encode()); h.write(v.astype('<f4').tobytes()); h.write(a.tobytes())
def closed(v,f):
    # 每条有向棱都有反向棱与之配对，即封闭
    e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); N=len(v); a=np.sort(e[:,0]*N+e[:,1]); b=np.sort(e[:,1]*N+e[:,0]); return bool((a==b).all())
