"""总装：城 + 小水獭真屋子 + 那个人的真屋子 + 亮灯熄灯 + 后期。
一般由 render.py 来调。单独用：assemble.py look 帧,帧,.. 宽 采样 出图.png [caption]   拼一张图看
      assemble.py check 数窗核对      assemble.py render 逐帧渲，有了的跳过      assemble.py time 渲六张，估整条要多久"""
import sys,os,time; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,HERE+'/engine',HERE+'/otter',HERE+'/person']
import numpy as np, cv2, run, pick, post, timeline as TL, otter_room as XC, person as PSN, atlas, conf
from run import *
OUT=conf.FRAMES; N=TL.N
S={}
def setup():
    """城和两间真屋子放进同一个场景。0 号窗（小水獭）、1 号窗（桌前那个人）不贴假玻璃，光从屋里真的灯来"""
    orig=Mesh.panes
    def panes(me,W,first=0,mat=0):
        up=np.cross(W['n'],W['u']); a=W['u']*W['hw'][:,None]; b=up*W['hh'][:,None]; c=W['c']; q=np.stack([c-a-b,c+a-b,c+a+b,c-a+b],1); me.quads(q[2:],mat,win=np.arange(2,len(W))+first); XC.materials(M); PSN.materials(M); XC.static(me,M); PSN.static(me,M)
    Mesh.panes=panes
    try: W,order=pick.load()
    finally: Mesh.panes=orig
    old=run.L_KEEP; xl=XC.lights(); rl=PSN.lights(); set_lights(np.concatenate([old,xl,rl])); rl['col'][rl['col'][:,2]>rl['col'][:,0],0]*=.8; S.update(cy=rl['col'][:,2]>rl['col'][:,0],W=W,order=order,nx=len(xl),nr=len(rl),mats=M.arr(),no=len(old))
    nm=M.name; S['xe']=np.array([i for n,i in nm.items() if n.startswith('xc_') and S['mats'][i]['emis'].max()>0])
    S['re']=np.array([i for n,i in nm.items() if n.startswith('man_') and S['mats'][i]['emis'].max()>0])
    # 熄灯：离青色那扇越远越先灭，分成几片，最后一拍只剩小水獭那扇
    q=np.nonzero(order>=0)[0]; d=np.linalg.norm((W['c'][q]-W['c'][1])*[1,.55,1.15],axis=1); g=np.floor(W['c'][q]/[13.,13.,17.]).astype(int); hb=np.sin(g@np.array([12.9898,78.233,37.719]))*43758.5453; d=d*(1+.34*(hb-np.floor(hb)-.5)); rk=np.argsort(np.argsort(-d))/len(q); nb=len(TL.DARK_BEATS)-1; share=np.cumsum([.20,.19,.17,.15,.12,.10,.07]); band=np.searchsorted(share,rk).clip(0,nb-1); lo=np.r_[0,share[:-1]][band]; fr=(rk-lo)/(share[band]-lo)
    off=np.full(len(order),1e9); off[q]=TL.DARK0+np.array(TL.DARK_BEATS)[band]+fr*2.6; off[0]=TL.DARK0+TL.DARK_BEATS[-1]; S['off']=off
def state(f):
    """第 f 帧：每扇窗、每盏灯、材质自发光"""
    on=pick.on_at(S['order'],f,'time'); a=f-S['off']; k=np.where(a<0,1,np.where(a<1,.45,.30*np.exp(-np.maximum(a-1,0)/1.3))); k[a>9]=0; on=on*k*(.42+.58*ease(110,205,f)); x=float(k[0]); on[0]=on[1]=0
    ex=np.r_[np.ones(S['no']),np.full(S['nx'],x),np.ones(S['nr'])]; ex[0]=moon(f)*(.22+.78*ease(46,140,f)); far=ease(66,170,f); dk=ease(TL.DARK0+6,TL.DARK0+75,f); gr=1+3.6*far; gx=1+2*far+12*ease(100,205,f); ex[S['no']:S['no']+S['nx']]*=gx; cy=S['cy']; ex[S['no']+S['nx']:]*=np.where(cy,1+(7.5+2*dk)*far,1+1.*far); ex[-1]*=1+(17+9*dk)*far; ex[1]=far*(3.2+2.2*dk)
    m=S['mats'].copy(); m['emis'][S['xe']]*=x*gx; m['emis'][S['re']]=m['emis'][S['re']]*gr*(1+far*(np.array([.30,1.,1.06],np.float32)-1)); return on,ex,m,x
def ease(a,b,f): t=min(max((f-a)/(b-a),0),1); return t*t*t*(t*(6*t-15)+10)
def moon(f): return 1-.74*ease(TL.DARK0+4,TL.DARK0+TL.DARK_BEATS[-1]+8,f)      # 灯一片片灭，月亮也沉进云里，最后只看得见青色那扇
def camf(f):
    """镜头时间：全亮以后停死；熄灯时极慢地往青色那扇推一点，最后两秒停住"""
    return min(f,288) if f<TL.DARK0 else 288-84*ease(TL.DARK0+12,TL.END-32,f)
def shot(f,W=1920,spp=14,**kw):
    on,ex,m,x=state(f); set_mats(m); near=f<130; me,v1=XC.build(f,M,lod=0 if f<150 else 1); me2,v2=PSN.build(f,M); 
    for a,b,c,d,e in [(v,n,g,q,w) for v,n,g,q,w in zip(me2.v,me2.n,me2.f,me2.m,me2.w)]: me.v.append(a); me.n.append(b); me.f.append(c+me.k); me.m.append(d); me.w.append(e)
    set_dynamic(me,np.concatenate([v1,v2])); c0,fv=camera(camf(f)); c1,_=camera(camf(f+.5)); k=moon(f); d=dict(LOOK); d['moonI']=LOOK['moonI']*k; d['fogC']=tuple(np.array(LOOK['fogC'])*(.25+.75*k)); d['zen']=tuple(np.array(LOOK['zen'])*(.45+.55*k)); d['hor']=tuple(np.array(LOOK['hor'])*(.4+.6*k)); d['cloudI']=LOOK['cloudI']+(1-k)*.4
    n=ease(40,120,f); d['maxb']=3 if f<96 else 2; d['aper']=.018*(1-ease(30,90,f)); d['focus']=float(np.linalg.norm(c0[:3]-np.array([-.05,.95,-.2]))); d['wind']=(.24,0,0); d['fogD']=.0088*(.13+.87*n); d['glowI']=LOOK['glowI']*(.35+.65*n); d.update(kw); t=(f-TL.LOOP0)%TL.PERIOD
    F=frame(c0,c1,fov=fv,W=W,H=W*9//16,spp=spp,time=float(t),period=float(TL.PERIOD),seed=1224,**d); o=render(F,on,ex); o['on']=int((on>0).sum())+int(x>.01); return o
def ev(f): return 1.0
def haze(o):
    """远处海面收进天边的雾里：海平线不硬切，远海的噪点也一起化掉"""
    r=o['rgb']; w,z=o['win'],o['z']; h=r.shape[0]; sky=(w==-2)&(z>9e4); far=np.clip((z-420)/900,0,1)*(z<9e4)*(w==-1)
    if far.max()<=0 or not sky.any(): return r
    rows=np.nonzero((far>.5).sum(1)>r.shape[1]*.05)[0]
    if len(rows)==0: return r
    y=rows[0]; b=np.s_[max(0,y-h//30):y-1]; m=sky[b]
    if m.sum()<50: return r
    c=np.median(r[b][m],0); far=far*far*(3-2*far); far[:max(y-1,0)]=0; r=r+(c-r)*(far*.93)[...,None]
    yy=np.arange(h)[:,None]; g=np.exp(-((yy-y)/(h*.022))**2)*((w==-2)|(far>0)); return (r+(c*.09)*g[...,None]).astype(np.float32)
def positions():
    """每扇窗的左右和远近，给声音定位用"""
    import json; W,od=S['W'],S['order']; c,fv=camera(288); d=W['c']-c[:3]; x=(d@c[3:6])/(d@c[9:12])/np.tan(np.radians(fv/2)); h=np.linalg.norm((W['c']-W['c'][1])*[1,.6,1.1],axis=1); q=np.nonzero(od>=0)[0]; q=q[np.argsort(od[q])]; json.dump([[round(float(np.clip(x[i]*1.4,-1,1)),3),round(float(np.clip(h[i]/110,0,1)),3)] for i in q],open(os.path.join(conf.WORK,'窗位置.json'),'w'))
def final(f,W=1920,spp=14,**kw): o=shot(f,W,spp,**kw); o['rgb']=haze(o); return post.grade(o,f,ev=ev(f)),o
if __name__=='__main__':
    t=time.time(); setup(); positions(); print('装好',round(time.time()-t,1),'秒',flush=True)
    if sys.argv[1]=='check':
        od=S['order']; ids=np.nonzero(od>=1)[0]; on,ex,m,x=state(300); lit=np.nonzero(on>0)[0]; assert len(ids)==N-1 and set(lit)==set(ids) and x==1; print('全亮时：程序小屋',len(lit),'扇 + 小水獭真屋子 1 扇 =',len(lit)+1,'扇；那个人的青色窗另算')
        ws=[look_win(288,1920,s) for s in (1,2,3,4)]; px=np.mean([np.bincount(w[w>=0],minlength=len(on)) for w in ws],0); v=px[ids]; assert (v>=12).all(); print('终点画面里每扇露出的像素：最少',v.min(),'中位',np.median(v))
        c,fv=camera(288); F=frame(c,fov=fv,W=1920,H=1080,spp=1,maxb=0,denoise=0,moonI=0,fogD=0,glowI=0); o=render(F,np.zeros(1<<20,np.float32)); T=np.tan(np.radians(fv/2))
        for n,p in (('小水獭',(0,.1,0)),('桌前那个人',(3.3,.1,.05))): d=np.array(p)-c[:3]; q=d@c[9:12]; u=int((d@c[3:6]/q/T+1)*960); w=int(540-d@c[6:9]/q/T*960); zz=o['z'][w-1:w+2,u-1:u+2]; assert (zz>np.linalg.norm(d)-.5).all(); print(n,'那扇在画面',(u,w),'没被挡住')
        lf=TL.light_frames(); cnt=[len(np.nonzero(state(f)[0]>0)[0])+1 for f in range(0,300,4)]; assert all(a<=b for a,b in zip(cnt,cnt[1:])) and cnt[0]==1; e=state(TL.END-1); assert (e[0]>0).sum()==0 and e[3]<1e-6; print('只增不减，开场 1 扇，收尾 0 扇，只剩青色那扇')
        a=final(TL.LOOP0,480,4)[0]; b=final(TL.LOOP1,480,4)[0]; e=float(np.abs(a-b).max()); assert e<.02,e; print('熄灯第一帧和循环第一帧最大相差',round(e,5)); sys.exit()
    if sys.argv[1]=='look':
        fs=[float(x) for x in sys.argv[2].split(',')]; wd,spp=int(sys.argv[3]),int(sys.argv[4]); im=[]
        for f in fs: c,o=final(f,wd,spp); print(f,'秒',round(o['sec'],1),'亮着',o['on'],flush=True); im.append((c*255+.5).astype(np.uint8)[...,::-1])
        if len(sys.argv)>6:
            import importlib; Zi=importlib.import_module('caption'); big=[cv2.resize(x,(1920,1080),interpolation=cv2.INTER_CUBIC)[...,::-1].astype(np.float32)/255 for x in im]; im=[cv2.resize((np.clip(Zi.draw(b,f),0,1)*255).astype(np.uint8)[...,::-1],(wd,wd*9//16),interpolation=cv2.INTER_AREA) for b,f in zip(big,fs)]
        n=1 if len(im)==1 else 2 if len(im)<5 else 4 if len(im)<20 else 6; im+=[im[-1]*0]*(-len(im)%n); cv2.imwrite(sys.argv[5],np.vstack([np.hstack(im[i:i+n]) for i in range(0,len(im),n)]))
    else:
        a,b=(int(sys.argv[2]),int(sys.argv[3])) if len(sys.argv)>3 else (0,TL.END); os.makedirs(OUT,exist_ok=True); fs=[f for f in range(a,b,conf.STEP) if not os.path.exists(f'{OUT}/{f:04d}.png')]; t=time.time()
        if sys.argv[1]=='time': fs=[f for f in (20,90,160,230,300,470) if f in fs]      # 量速度的这几张就是正片，留着用
        for i,f in enumerate(fs):
            c,o=final(f,conf.W,conf.SPP); p=f'{OUT}/{f:04d}'; cv2.imwrite(p+'.tmp.png',(c*255+.5).astype(np.uint8)[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,2]); os.replace(p+'.tmp.png',p+'.png'); el=time.time()-t; print(f'{f} 亮着 {o["on"]} 渲 {o["sec"]:.1f} 秒，还剩 {(len(fs)-i-1)*el/(i+1)/60:.0f} 分钟',flush=True)
        if sys.argv[1]=='time': print(f'整条大约 {el/len(fs)*TL.END/60+10:.0f} 分钟' if fs else '这几张渲过了，不用再量')
