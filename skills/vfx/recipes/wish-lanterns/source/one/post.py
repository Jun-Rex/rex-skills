"""底片 → 成片：雾、灯在雾里的光晕、飘雪、泛光、调色、颗粒、字。
用法：python post.py 底片夹 输出文件夹 [字=0/1] [帧=...]。一次出不带字和带字两套"""
import os,sys; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'common')]
import paths,sys,os,time,json
import numpy as np,cv2,OpenEXR
from numba import njit,prange
from scipy.ndimage import gaussian_filter
from PIL import Image,ImageDraw,ImageFont
import timeline as T
from terrain import 叠
D=paths.工作+'/收愿望'; 字体=paths.字体夹+'/'; 句子=paths.设置()['字'].strip()
雾色=np.array([.0050,.0082,.0142],np.float32)          # 月光下的雾
暖=np.array([1.,.47,.16],np.float32); 柴暖=np.array([1.,.52,.20],np.float32)
def 读(p):
    f=OpenEXR.File(p); r={q.name().split('.',1)[1]:list(q.channels.values())[0].pixels for q in f.parts}
    return r['Combined'][...,:3].astype(np.float32),r['Depth'].astype(np.float32)
@njit(cache=True)
def 稠(z,H): return np.exp(-max(z,0.)/H)
@njit(parallel=True,cache=True)
def 雾(rgb,dep,pos,R,fp,灯p,灯i,ρ,H,ρ灯,g,色,f,水,团):
    h,w=dep.shape; out=np.empty_like(rgb); a=2*np.pi*f/120.; nl=len(灯p)
    for y in prange(h):
        for x in range(w):
            q0=(x+.5-w/2)/fp; q1=-(y+.5-h/2)/fp; L=np.sqrt(q0*q0+q1*q1+1)
            dx=(R[0,0]*q0+R[0,1]*q1-R[0,2])/L; dy=(R[1,0]*q0+R[1,1]*q1-R[1,2])/L; dz=(R[2,0]*q0+R[2,1]*q1-R[2,2])/L
            天=dep[y,x]>1e6; t=min(dep[y,x]*L,9000.)
            # 贴着谷底的雾，越高越稀；一团一团的，慢慢挪
            hx=pos[0]+dx*t; hy=pos[1]+dy*t; hz=pos[2]+dz*t
            k=dz/H
            od=ρ*np.exp(-max(pos[2],0)/H)*((1-np.exp(-k*t))/k if abs(k)>1e-6 else t)
            m=叠(np.arctan2(dx,dy)*6.+.22*np.cos(a),dz*26.+.12*np.sin(a),301,4)
            od*=max(1+1.5*m,.15)
            tr=np.exp(-od)
            for c in range(3): out[y,x,c]=rgb[y,x,c]*(1. if 天 else tr)+色[c]*(1-tr)*(.35 if 天 else 1.)
            # 灯把周围的雾照亮：沿视线把散射加起来，被挡住的地方就没有
            for i in range(nl):
                for 镜 in range(2):
                    if 镜==0: ox,oy,oz=pos[0],pos[1],pos[2]; 长=t; lz=灯p[i,2]; 重=1.
                    else:
                        if not 水 or 天 or hz>.05 or dz>-1e-3: break
                        ox,oy,oz=hx,hy,0.; 长=300.; lz=灯p[i,2]        # 水里的那一团：把视线在水面折上去
                        co=-dz; 重=(.02+.98*(1-co)**5)*.85
                    ez=dz if 镜==0 else -dz
                    vx=灯p[i,0]-ox; vy=灯p[i,1]-oy; vz=lz-oz
                    b=vx*dx+vy*dy+vz*ez; d2=max(vx*vx+vy*vy+vz*vz-b*b,0.)
                    d=np.sqrt(d2)+.05; ta=np.arctan((0-b)/d); tb=np.arctan((长-b)/d); s=0.; n=20
                    for j in range(n):
                        u=ta+(tb-ta)*(j+.5)/n; q=b+d*np.tan(u); r2=d*d+(q-b)**2; r=np.sqrt(r2)
                        co=(q-b)/r*-1.                               # 光往前散得多
                        ph=.55*(1-g*g)/(1+g*g-2*g*co)**1.5+.45
                        s+=ph*np.exp(-ρ灯*(r+q))*(.35+.65*稠(oz+ez*q,14.))
                    s*=(tb-ta)/n/d*ρ灯/12.57*重*1.7/(1+(d/团)**1.3)
                    for c in range(3): out[y,x,c]+=s*灯i[i,c]
    return out
@njit(cache=True)
def 点雪(img,dep,u0,v0,u1,v1,ds,rs,cs):
    h,w=dep.shape
    for i in range(len(u0)):
        d=ds[i]; 步=int(min(max(np.hypot(u1[i]-u0[i],v1[i]-v0[i])/max(rs[i]*.3,.5),1),60)); r=rs[i]; n=int(np.ceil(r+1))
        for k in range(步):
            t=(k+.5)/步; x=u0[i]+(u1[i]-u0[i])*t; y=v0[i]+(v1[i]-v0[i])*t; a0=int(np.floor(x)); b0=int(np.floor(y))
            for b in range(b0-n,b0+n+2):
                if b<0 or b>=h: continue
                for a in range(a0-n,a0+n+2):
                    if a<0 or a>=w or dep[b,a]<d: continue
                    e=np.hypot(a-x,b-y); m=min(max(r+.5-e,0.),1.)*(.65+.35*min((e/r)**2,1.))
                    if m>0:
                        for c in range(3): img[b,a,c]+=m*cs[i,c]/步
def 雪(img,dep,f,s,光p,光i):
    """三层雪。每片活 120 帧，淡入淡出，所以一圈正好接上"""
    h,w=dep.shape; r=np.random.default_rng(77); 近景=T.段(f)=='B'
    层=[(3.2,900,.0016),(1.6,700,.0016)] if 近景 else [(9.,1500,.0034),(34.,9000,.0060),(110.,16000,.013)]
    c0,c1=T.机位(max(f-.13,T.B if 近景 else T.C)),T.机位(min(f+.13,T.C-.01) if 近景 else f+.13); cam=T.机位(f); fp=cam['lens']/36*w
    for L,n,半 in 层:
        p=r.random((n,3))*L; 相=r.random(n); v=np.stack([.35+.25*r.normal(size=n),.10+.2*r.normal(size=n),-(.85+.25*r.random(n))],1)*(.55 if 近景 else 1.)
        摆=r.random((n,4)); k=r.integers(1,4,n); 亮=.4+.9*r.random(n)**2
        def 位(ff):
            q=(ff/T.P+相)%1.; w_=2*np.pi*(k*ff/T.P)
            x=p+v*(q[:,None]-.5)*5.; x[:,0]+=.12*np.sin(w_+6.28*摆[:,0]); x[:,1]+=.12*np.cos(w_+6.28*摆[:,1]); return x
        窗=np.clip(np.sin(np.pi*((f/T.P+相)%1.))*2.2,0,1); 前=-cam['R'][:,2]; 心=cam['pos']+前*L*.42
        x=位(f); 移=np.floor((x-心)/L+.5)*L; x=x-移; x0=位(f-.13)-移; x1=位(f+.13)-移
        坏=np.abs(((f-.13)/T.P+相)//1-((f+.13)/T.P+相)//1)>0; x0[坏]=x[坏]; x1[坏]=x[坏]
        边=np.clip((.5-np.abs((x-心)/L).max(1))*8,0,1)
        def 投(c,x):
            q=(x-c['pos'])@c['R']; z=-q[:,2]; zz=np.maximum(z,.05); return w/2+fp*q[:,0]/zz,h/2-fp*q[:,1]/zz,z
        u0,v0,_=投(c0,x0); u1,v1,_=投(c1,x1); _,_,z=投(cam,x)
        焦=1.25 if 近景 else 1e9; 圈=(fp*.0085*np.abs(1/np.maximum(z,.05)-1/焦) if 近景 else fp*.0030/np.maximum(z,.3))      # 虚焦
        r0=fp*半*(.6+.8*摆[:,2])/np.maximum(z,.05); rr=np.sqrt(np.maximum(r0,.05)**2+圈**2); rs=np.maximum(rr,.62*s+.12)
        面=(r0/rs)**2; 色=np.array([.034,.048,.070])[None]*np.ones((n,1))
        for lp,li in zip(光p,光i):
            dv=x-lp; d2=(dv**2).sum(1)+.02; vd=x-cam['pos']; vd/=np.linalg.norm(vd,axis=1)[:,None]; co=(dv/np.sqrt(d2)[:,None]*-vd).sum(1)
            色=色+li[None]*(.10*(1+1.6*np.clip(co,0,1)**3)/d2)[:,None]
        色=np.minimum(色,2.5)*(面*窗*边*亮)[:,None]
        好=(z>(.25 if 近景 else 1.3))&(np.maximum(u0,u1)>-40)&(np.minimum(u0,u1)<w+40)&(np.maximum(v0,v1)>-40)&(np.minimum(v0,v1)<h+40)&(色.max(1)>2e-4)
        点雪(img,dep,u0[好],v0[好],u1[好],v1[好],z[好],np.minimum(rs[好],40*s),色[好])
    return img
def 糊(x,σ):
    k=max(int(σ/3),1); h,w=x.shape[:2]
    if k==1: return cv2.GaussianBlur(x,(0,0),σ)
    y=cv2.resize(x,(max(w//k,2),max(h//k,2)),interpolation=cv2.INTER_AREA); y=cv2.GaussianBlur(y,(0,0),σ*y.shape[1]/w); return cv2.resize(y,(w,h),interpolation=cv2.INTER_CUBIC)
def 调(x,f,s,曝=1.):
    h,w=x.shape[:2]
    # 镜头里的泛光：一圈紧的一圈散的，再一点点胶片的红晕
    光=np.minimum(x,6.)
    x=x*.90+.055*糊(光,5*s)+.030*糊(光,18*s)+.012*糊(光,60*s)+.004*糊(光,190*s)+np.array([.030,.006,.001],np.float32)*糊(np.maximum(光-.5,0),11*s)
    yy,xx=np.mgrid[0:h,0:w]; r=np.hypot((xx-w/2)/(w/2),(yy-h/2)/(h/2)*.75); x=x*(1-.30*np.clip(r-.25,0,1)**1.6)[...,None].astype(np.float32)
    x=np.maximum(x*曝,0)
    M=np.array([[.92,.07,.01],[.03,.94,.03],[.01,.06,.93]],np.float32); x=x@M.T                    # 太亮的地方往白里走
    x=x*(1+x/9)/(1+x)*1.18                                                                          # 肩
    x=np.clip(x,0,1); y=np.where(x<=.0031308,12.92*x,1.055*x**(1/2.4)-.055)
    y=np.clip(y,0,1); y=y*(1-.22*np.exp(-y/.10)); y=y+.14*(y*y*(3-2*y)-y)                                                      # 一点反差
    l=y.mean(2,keepdims=True); y=y+(1-l)**3*np.array([-.004,.000,.006],np.float32)
    g=np.random.default_rng(9000+(f if f<T.停 else T.停+(f-T.停)%T.P)).normal(size=(h,w)).astype(np.float32); g=cv2.GaussianBlur(g,(0,0),max(.6*s,.35))*1.6
    return y+(g[...,None]*(.0045+.007*np.sqrt(np.clip(l,0,1))*(1-l)))
def 字层(y,f,s):
    """设置.json 里的「字」，一个字一个字亮起来"""
    句=句子; h,w=y.shape[:2]; F=ImageFont.truetype(字体+字体名,int(字号*s)); 距=字距*s; 长=F.getlength(句)+距*1.35*len(句)
    if 长>w*.88: k=w*.88/长; F=ImageFont.truetype(字体+字体名,int(字号*s*k)); 距*=k          # 太长就整行缩小
    框=[F.getbbox(c,anchor='ls') for c in 句]; 宽=[(q[2]-q[0]) for q in 框]; 隔=[距*(1. if i<len(句)-1 and 句[i+1] in '，。' else 1.9 if 句[i]=='，' else 1.35) for i in range(len(句))]
    x=(w-sum(宽)-sum(隔[:-1]))/2+28*s; 盖=np.zeros((h,w),np.float32)          # 按墨迹实际宽窄排，标点才不会离得老远
    for i,c in enumerate(句):
        a=T.缓((f-(185+i*1.9))/17)
        if a>0:
            m=Image.new('L',(w,h)); ImageDraw.Draw(m).text((x-框[i][0],字高*h+(1-a)*5*s),c,font=F,fill=255,anchor='ls'); 盖=np.maximum(盖,np.asarray(m,np.float32)/255*a)
        x+=宽[i]+隔[i]
    if 盖.max()==0: return y
    影=糊(盖,14*s)*.35; 晕=糊(盖,9*s); 晕2=糊(盖,34*s)
    y=y*(1-影[...,None]); y=y+(晕*.20+晕2*.30)[...,None]*np.array([1.,.56,.25],np.float32)
    return y*(1-盖[...,None])+盖[...,None]*np.array([1.,.945,.85],np.float32)
字体名,字号,字距,字高='LongCang.ttf',100,13,.80
def 光源(f):
    l=T.灯(f); p=[];i=[]; 近=T.段(f)=='B'
    if 近:
        import closeup as 近景; return 近景.光源(f)
    if l['火']>0: p.append(l['p']+[0,0,.45*T.灯高远]); i.append(暖*20*l['火'])
    if l['柴']>0: p.append(l['p']+[.12,-.15,.22]); i.append(柴暖*45*l['柴'])
    return np.array(p,float).reshape(-1,3),np.array(i,float).reshape(-1,3)
def 火星(img,dep,f,s):
    """火柴擦着那一下溅出来的火星：从火柴头飞出去，越飞越慢，往下掉，暗下去"""
    import closeup as 近景
    k=f-T.划
    if not -1<=k<22: return img
    r=np.random.default_rng(4242); n=90; 生=r.exponential(1.3,n)-1; 命=3+r.gamma(2.,3.,n); 向=r.normal(size=(n,3))+[-.5,-.3,.9]; 向/=np.linalg.norm(向,axis=1)[:,None]; 速=向*(.016+.066*r.random(n)**2)[:,None]
    头=np.array([近景.火柴头(T.划+a) for a in 生]); 粗=.0003+.0006*r.random(n)**3; h,w=dep.shape; cam=T.机位(f); fp=cam['lens']/36*w
    def 位(t): a=np.clip(t-生,0,None)[:,None]; return 头+速*(1-np.exp(-a*.16))/.16+np.array([0,0,-.00085])*a*a
    def 投(x): q=(x-cam['pos'])@cam['R']; z=np.maximum(-q[:,2],.05); return w/2+fp*q[:,0]/z,h/2-fp*q[:,1]/z,z
    活=np.clip(1-(k-生)/命,0,1)*(k>=生); u0,v0,_=投(位(k-.4)); u1,v1,z=投(位(k+.1)); 色=np.stack([活**.5,.34*活**1.2,.055*活**2.2],1)*(1.2+4.5*r.random(n)**2)[:,None]; m=活>0
    r_=np.maximum(fp*粗/z,.55*s); 点雪(img,np.full_like(dep,1e9),u0[m],v0[m],u1[m],v1[m],z[m],r_[m],色[m].astype(np.float64)); return img
def 一帧(f,底,出):
    """底片夹里一张线性图 → 出/无字、出/带字 各一张"""
    a,b=(f'{出}/{k}/{f:04d}.png' for k in ('无字','带字'))
    新=max(os.path.getmtime(f'{底}/{f:04d}.exr'),os.path.getmtime(__file__),os.path.getmtime(paths.设置文件))      # 底片重渲过、这份脚本或者字改过，旧图就不算数
    if all(os.path.exists(x) and os.path.getmtime(x)>新 for x in (a,b)): return
    rgb,dep=读(f'{底}/{f:04d}.exr'); h,w=dep.shape; s=w/1920; cam=T.机位(f); fp=cam['lens']/36*w; p,i=光源(f); 近=T.段(f)=='B'
    ρ,H,ρ灯=(.00065,42.,.020) if not 近 else (.0004,40.,.075)
    x=雾(rgb,dep,cam['pos'],cam['R'],fp,p,i,ρ,H,ρ灯,.72,雾色,float(f),not 近,.30 if 近 else 2.2)
    x=雪(x.astype(np.float32),dep,f,s,p,i)
    if 近: x=火星(x,dep,f,s)
    y=调(x,f,s); 抖=np.random.default_rng(f if f<T.停 else T.停+(f-T.停)%T.P).random((h,w,1))
    for q,字 in ((a,0),(b,1)):
        os.makedirs(os.path.dirname(q),exist_ok=True); z=字层(y,f,s) if 字 else y
        cv2.imwrite(q+'.tmp.png',(np.clip(z,0,1)[...,::-1]*255+抖).clip(0,255).astype(np.uint8),[cv2.IMWRITE_PNG_COMPRESSION,1]); os.replace(q+'.tmp.png',q)
if __name__=='__main__':
    底=D+'/底片/'+sys.argv[1]; 出=sys.argv[2]; kw=dict(a.split('=') for a in sys.argv[3:])
    帧=[int(a) for a in kw['帧'].split(',')] if '帧' in kw else sorted(int(n[:4]) for n in os.listdir(底) if n.endswith('.exr') and n[0]!='t')
    for f in 帧: t=time.time(); 一帧(f,底,出); print('后期',f,round(time.time()-t,2),flush=True)
