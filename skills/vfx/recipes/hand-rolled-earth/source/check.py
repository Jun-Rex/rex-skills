# 成品自动检查。用法：
#   python check.py                    查 成品/ 里全部片子
#   python check.py 片.mp4 [期望帧数]    只查一条，并出总览图
# 结果写进 检查/结果.txt。有要看的地方退出码为 1
import numpy as np,cv2,subprocess,sys,os,json,glob
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from paths import *
from timeline import *
OUT=DONE;os.makedirs(CHK,exist_ok=True);bad=[];log=[]
def say(*a):
    s=' '.join(map(str,a));print(s,flush=True);log.append(s)
def err(*a):s='【有问题】'+' '.join(map(str,a));bad.append(s);say(s)
def probe(p):return json.loads(subprocess.run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',p],capture_output=True,text=True).stdout or '{}')
def frames(p,w,h,pix='bgr24',n=3,scale=True):
    vf=['-vf',f'scale={w}:{h}:flags=area'] if scale else []
    q=subprocess.Popen(['ffmpeg','-v','error','-i',p,*vf,'-f','rawvideo','-pix_fmt',pix,'-'],stdout=subprocess.PIPE);k=w*h*n*(2 if '64' in pix else 1)
    while True:
        b=q.stdout.read(k)
        if len(b)<k:break
        yield np.frombuffer(b,np.uint16 if '64' in pix else np.uint8).reshape(h,w,n)
    q.wait()
def peak(p):
    r=subprocess.run(['ffmpeg','-hide_banner','-i',p,'-vn','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr
    f=lambda k:next((float(l.split()[1]) for l in reversed(r.splitlines()) if l.strip().startswith(k)),None);return f('Peak:'),f('I:')
def sheet(ims,cols,p):
    while len(ims)%cols:ims.append(np.zeros_like(ims[0]))
    cv2.imwrite(p,np.vstack([np.hstack(ims[i:i+cols]) for i in range(0,len(ims),cols)]),[cv2.IMWRITE_JPEG_QUALITY,90])
def label(im,s):
    im=im.copy();cv2.putText(im,s,(6,18),0,.5,(0,0,0),3,cv2.LINE_AA);cv2.putText(im,s,(6,18),0,.5,(255,255,255),1,cv2.LINE_AA);return im

def film(p,want=None,off=0,cuts=(SKY[0],FACE[0]),sheets=False,audio=None,loop=False,dark=1.2):
    """off：这一段第 0 帧是全片第几帧"""
    say('\n==',os.path.basename(p))
    if not os.path.exists(p):err('文件没有',p);return
    j=probe(p);v=[s for s in j.get('streams',[]) if s['codec_type']=='video'];a=[s for s in j.get('streams',[]) if s['codec_type']=='audio']
    if not v:err('没有画面');return
    v=v[0];say('  编码',v['codec_name'],v['pix_fmt'],f"{v['width']}x{v['height']}",v['r_frame_rate'],'大小 %.1f MB'%(os.path.getsize(p)/1e6))
    if (v['width'],v['height'])!=(W,H):err('尺寸不是 1920×1080')
    if v['r_frame_rate']!=f'{FPS}/1':err('不是 24 帧',v['r_frame_rate'])
    S0=[];ov=[];dv=[]
    for i,f in enumerate(frames(p,480,270)):
        S0.append(f.copy())
    n=len(S0);say('  帧数',n,'时长 %.2f 秒'%(n/FPS))
    if want and n!=want:err('帧数不对，应该是',want)
    if n<3:err('画面太短');return
    G=np.stack([cv2.cvtColor(f,cv2.COLOR_BGR2GRAY) for f in S0]).astype(np.float32);lu=G.mean((1,2))
    # 黑帧：窗里本来就暗，只抓真黑
    bl=[i+off for i in range(n) if lu[i]<dark and G[i].max()<40]
    if bl:err('黑帧',bl[:20],'共',len(bl))
    fl=[i+off for i in range(n) if G[i].std()<.6]
    if fl:err('整张一个颜色的坏帧',fl[:20])
    # 坏块：32×32 小块全黑或全白，前后两帧却不是
    B=G[:,:256,:].reshape(n,8,32,15,32).mean((2,4));C=set(c-off for c in cuts)
    for i in range(1,n-1):
        if C&{i,i+1}:continue
        d1=B[i]-B[i-1];d2=B[i]-B[i+1];m=(np.minimum(abs(d1),abs(d2))>9)&(d1*d2>0)
        fast=dark>0 and (DIVE[0]+20<i+off<DIVE[1] or BACK[0]<i+off<BACK[1]+2) # 镜头飞得快，大楼和云本来就一帧一个样，只看整屏
        if m.sum()>=1 and not fast and np.minimum(abs(d1),abs(d2)).max()>14:err('单帧跳块（前后都对不上）在第',i+off,'帧，',int(m.sum()),'块，最大差 %.0f'%np.minimum(abs(d1),abs(d2)).max())
        q=np.r_[lu[i]-lu[i-1],lu[i]-lu[i+1]]
        if q[0]*q[1]>0 and min(abs(q))>max(1.2,(.13 if fast else .06)*lu[i]):err('整屏单帧闪烁在第',i+off,'帧 %.1f %.1f %.1f'%(lu[i-1],lu[i],lu[i+1]))
    df=np.abs(np.diff(G,axis=0)).mean((1,2))
    dup=[i+1+off for i in range(n-1) if df[i]<.02]
    if dup:(err if len(dup)>6 and dark>0 else say)('  几乎一样的相邻帧（卡帧）',dup[:24],'共',len(dup))
    med=np.array([np.median(df[max(0,i-6):i+7]) for i in range(n-1)]);jump=[(i+1+off,round(float(df[i]),1)) for i in range(n-1) if df[i]>max(3.5,4.5*med[i]) and (i+1) not in C]
    if jump:err('突然跳变（不是剪辑点）',jump[:12])
    say('  平均亮度 最暗 %.1f 最亮 %.1f'%(lu.min(),lu.max()))
    if loop:
        d=np.abs(S0[0].astype(float)-S0[-1]).mean();say('  首尾帧平均差 %.2f（0–255）'%d)
        if d>4:err('首尾接不上，差 %.1f'%d)
    if a:
        la=float(a[0].get('duration',j['format']['duration']));pk,I=peak(p);say('  声音 %.3f 秒，真峰值 %s dB，整体响度 %s LUFS'%(la,pk,I))
        if abs(la-n/FPS)>.06:err('音画不一样长，差 %.3f 秒'%(la-n/FPS))
        if pk is None or pk>-1.:err('峰值超过 -1 dB')
    if audio is True and not a:err('应该有声音，却没有')
    if audio is False and a:err('应该无声，却带着声音')
    if sheets:
        sheet([label(S0[i],'%d  %.1fs'%(i+off,(i+off)/FPS)) for i in range(0,n,FPS//2)],6,CHK+'每半秒一格.jpg');sheet([label(S0[i],str(i+off)) for i in range(DIVE[0]-off,min(n,DIVE[1]+off+1),4)],6,CHK+'冲下去.jpg')
        sheet([label(S0[i],str(i)) for i in range(BACK[0]-4,min(n,END),3)],6,CHK+'退回来.jpg');say('  拼图：检查/每半秒一格.jpg、冲下去.jpg、退回来.jpg')

def alpha(p,want=None):
    """透明素材：要有透明通道、直通道（颜色没乘过透明度）、四边干净、没有黑边"""
    say('\n==',os.path.basename(p))
    if not os.path.exists(p):err('文件没有',p);return
    v=[s for s in probe(p)['streams'] if s['codec_type']=='video'][0];say('  编码',v['codec_name'],v.get('profile'),v['pix_fmt'],f"{v['width']}x{v['height']}",v['r_frame_rate'],'大小 %.0f MB'%(os.path.getsize(p)/1e6))
    if 'a' not in v['pix_fmt'].replace('gray',''):err('没有透明通道')
    n=0;edge=0;ed=[];full=0;ims=[]
    for f in frames(p,W//2,H//2,'rgba64le',4,True):
        a=f[...,3]/65535.;c=f[...,:3]/65535.;q=np.r_[a[0],a[-1],a[:,0],a[:,-1]];full=max(full,a.max());edge=max(edge,q.max() if q.max()<.9 else 0) # 球撑满画面时四边本来就实
        if n%12==0:
            m=(a>.08)&(a<.6);inn=a>.97
            if m.sum()>200 and inn.sum()>200: # 预乘过的边会发黑：半透明处颜色亮度和 alpha 成正比
                y=c.max(-1);ed.append((np.median(y[m]),np.corrcoef(y[m],a[m])[0,1]))
            g=np.full_like(c,.18);g[::, ::]=np.where(((np.add.outer(np.arange(c.shape[0])//24,np.arange(c.shape[1])//24))%2)[...,None],.55,.75);ims.append(cv2.resize((np.clip(c*a[...,None]+g*(1-a[...,None]),0,1)*255).astype(np.uint8)[...,::-1],(480,270),interpolation=cv2.INTER_AREA))
        n+=1
    say('  帧数',n,'最实处 alpha %.2f，画面四边 alpha 最大 %.3f'%(full,edge))
    if want and n!=want:err('帧数不对，应该是',want)
    if full<.95:err('球不够实，后面会透出来')
    if edge>.02:err('画面四边不干净，叠上去会看到方框')
    if ed:
        e=np.array(ed);say('  半透明边缘 亮度中位 %.2f，和透明度的相关 %.2f'%(np.median(e[:,0]),np.nanmedian(e[:,1])))
        if np.median(e[:,0])<.35 and np.nanmedian(e[:,1])>.93:err('边缘发黑，像是颜色已经乘过透明度')
    if ims:q='透明-'+os.path.basename(p).split('.')[0]+'.jpg';sheet(ims,6,CHK+q);say('  叠在格子上的样子：检查/'+q)

def raw():
    """逐帧结果：缺帧、NaN、整张空"""
    say('\n== 逐帧图')
    for d in('球','手','屋','前','天'):
        fs=sorted(glob.glob(D0+d+'/*.npy'))
        if not fs:continue
        w=[]
        for f in fs:
            try:x=np.load(f,mmap_mode='r');y=np.asarray(x[::9,::9],np.float32)
            except Exception as e:w.append((os.path.basename(f),'读不开'));continue
            if not np.isfinite(y).all():w.append((os.path.basename(f),'有 NaN'))
            elif np.abs(y).max()<=0 and not(d=='球' and int(os.path.basename(f)[1:5])<28):w.append((os.path.basename(f),'全空'))   # 开头 28 帧球还没长出来，空的才对
        say('  ',d,len(fs),'张')
        if w:err(d,w[:10],'共',len(w))

if __name__=='__main__':
    if len(sys.argv)>1:film(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else None,sheets=True,loop=True)
    else:
        raw();L=lambda a:a[1]-a[0]
        for fn,a in((film,(OUT+'手搓地球_有声.mp4',END,0,(SKY[0],FACE[0]),True,True,True)),(film,(OUT+'手搓地球_无声.mp4',END,0,(SKY[0],FACE[0]),False,False,True)),(film,(OUT+'手搓地球_结尾留白.mp4',END+TAIL,0)),
            (film,(OUT+'分段_1成形.mp4',DIVE[0],0)),(film,(OUT+'分段_2钻下去.mp4',L(DIVE),DIVE[0])),(film,(OUT+'分段_3点亮月亮.mp4',None,ROOM[0])),(film,(OUT+'分段_4退回掌心.mp4',END-BACK[0],BACK[0])),
            (alpha,(OUT+'透明_成形.mov',)),(alpha,(OUT+'透明_收尾.mov',)),(film,(OUT+'手上的光_成形.mp4',None,0,(),False,None,False,-1)),(film,(OUT+'手上的光_收尾.mp4',None,CLOSE[0],(),False,None,False,-1))):
            try:fn(*a)
            except Exception as e:err(os.path.basename(a[0]),'没查成：',repr(e)[:200])
        p=OUT+'手搓地球_声音.wav'
        if os.path.exists(p):
            pk,I=peak(p);say('\n== 手搓地球_声音.wav  %.2f 秒，真峰值 %s dB，响度 %s LUFS'%(float(probe(p)['format']['duration']),pk,I))
            if pk is None or pk>-1:err('声音峰值超过 -1 dB')
        else:err('声音文件没有')
    say('\n'+('没查出毛病' if not bad else '一共 %d 处要看：'%len(bad)));[say(' ',b) for b in bad]
    open(CHK+'结果.txt','w').write('\n'.join(log)+'\n');sys.exit(1 if bad else 0)
