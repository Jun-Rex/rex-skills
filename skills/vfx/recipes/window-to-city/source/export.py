"""图齐了以后：检查 → 配音 → 合字 → 导出。render.py 渲完自动接着跑。只改字，重跑这一步就行"""
import os,sys,json,subprocess,numpy as np,cv2,conf,timeline as TL,caption
FR=conf.FRAMES; OUT=conf.OUT; POS=conf.WORK+'/窗位置.json'; HERE=conf.HERE; os.makedirs(OUT,exist_ok=True); rep=[]; bad=[]
def say(ok,s): rep.append(('通过  ' if ok else '有问题 ')+s); print(rep[-1],flush=True); bad.append(s) if not ok else None
def rd(f): return cv2.imread(f'{FR}/{f:04d}.png')
def lettered(a,f):
    """小样先放大到正片的尺寸再写字，出来字的大小位置和正片一样"""
    b=a if a.shape[1]==1920 else cv2.resize(a,(1920,1080),interpolation=cv2.INTER_CUBIC); return (np.clip(caption.draw(b[...,::-1].astype(np.float32)/255,f),0,1)*255+.5).astype(np.uint8)[...,::-1]
VF='scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+bicubic,format=yuv420p'
def enc(name,wav,rate=24,vf=VF):
    t=name[:-4]+'.tmp.mp4'; return name,t,subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-r',str(rate),'-i','-','-i',wav,'-vf',vf,'-c:v','libx264','-preset','slow','-crf','15','-maxrate','60M','-bufsize','90M','-profile:v','high','-g','24','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-c:a','aac','-b:a','320k','-movflags','+faststart','-shortest',t],stdin=subprocess.PIPE)
def close(p):
    p[2].stdin.close(); assert p[2].wait()==0,p[0]; os.replace(p[1],p[0])
def sheet(name,n): subprocess.run(['ffmpeg','-v','error','-y','-i',name,'-vf',f"select='not(mod(n,{n}))',scale=480:-1:flags=area,tile=6x8:padding=4",'-frames:v','1','-update','1',f'{OUT}/全片抽帧.png'],check=True)
subprocess.run([sys.executable,HERE+'/sound.py',conf.WORK+'/声音',POS],check=True); SND=conf.WORK+'/声音'
if conf.QUICK:
    p=enc(OUT+'/一扇窗到一座城_小样.mp4',SND+'/整段.wav',24/conf.STEP,'scale=960:540:out_color_matrix=bt709:out_range=tv,format=yuv420p')
    for f in range(0,TL.END,conf.STEP): p[2].stdin.write(np.ascontiguousarray(lettered(rd(f),f)).tobytes())
    close(p); sheet(OUT+'/一扇窗到一座城_小样.mp4',12//conf.STEP); print('全部做完：'+OUT); sys.exit()
miss=[f for f in range(TL.END) if not os.path.exists(f'{FR}/{f:04d}.png')]; assert not miss,('缺帧',miss[:9])
small=[]; full=[]
for f in range(TL.END):
    a=rd(f); assert a is not None and a.shape==(1080,1920,3),f; small.append(cv2.resize(a,(480,270),interpolation=cv2.INTER_AREA).astype(np.float32)); full.append(float(a.mean()))
S=np.stack(small); m=np.array(full); say(True,f'{TL.END} 帧齐全，都是 1920×1080'); say(m.min()>4,f'没有黑帧，最暗一帧平均亮度 {m.min():.1f}（第 {int(m.argmin())} 帧）')
d=np.abs(S[1:]-S[:-1]).mean((1,2,3)); d0=float(np.abs(S[TL.LOOP1]-S[TL.LOOP0]).mean()); lp=d[TL.LOOP0:TL.LOOP1-1]; seam=float(np.abs(S[TL.LOOP1-1]-S[TL.LOOP0]).mean())
say(d0<.05,f'熄灯段第一帧和循环段第一帧相差 {d0:.4f}'); say(seam<lp.max()*1.15,f'循环接缝那一步变化 {seam:.3f}，循环里平常一步 {np.median(lp):.3f}，最大 {lp.max():.3f}')
# 闪：先用光流把前后两帧搬到这一帧的位置，抵消镜头和人物的运动，再看有没有只在这一帧冒出来的东西
def flash(S):
    yy,xx=np.mgrid[:270,:480].astype(np.float32); G=[cv2.cvtColor(np.clip(s,0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY) for s in S]; out=[]
    def mv(a,b): q=cv2.calcOpticalFlowFarneback(G[b],G[a],None,.5,5,21,5,7,1.5,0); return cv2.remap(S[a],xx+q[...,0],yy+q[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    for f in range(1,len(S)-1):
        a,b=(S[f]-mv(f-1,f)).mean(2),(S[f]-mv(f+1,f)).mean(2); e=cv2.blur(np.where(a*b>0,np.minimum(abs(a),abs(b)),0),(9,9))[12:-12,12:-12]; k=int((e>10).sum())
        if (k>5000) if 44<=f<=62 else (e.max()>26): out.append((f,round(float(e.max()),1),k))      # 44 到 62 帧镜头退得最快，窗框来回遮挡，只看大面积的
    return out
fl=flash(S); say(len(fl)==0,f'单帧冒出来的闪块（帧，强度，面积） {fl[:12] if fl else "没有"}')
lum=S.mean((1,2,3)); say(abs(np.diff(lum[TL.LOOP0:TL.LOOP1])).max()<.35,'循环段整体亮度平稳，每帧最多变 %.3f'%abs(np.diff(lum[TL.LOOP0:TL.LOOP1])).max())
def peak(p): return float([l for l in subprocess.run(['ffmpeg','-hide_banner','-i',p,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr.splitlines() if 'Peak:' in l][-1].split()[1])
cuts={'整段':(0,TL.END),'拉开':(0,TL.LOOP0),'循环':(TL.LOOP0,TL.LOOP1),'熄灯':(TL.LOOP1,TL.END)}
for tag in ('带字','不带字'):
    P={k:enc(f'{OUT}/{k}_{tag}.mp4',f'{SND}/{k}.wav') for k in cuts}
    for f in range(TL.END):
        a=rd(f); 
        if tag=='带字': a=lettered(a,f)
        b=np.ascontiguousarray(a).tobytes()
        for k,(x,y) in cuts.items():
            if x<=f<y: P[k][2].stdin.write(b)
    for p in P.values(): close(p)
for k,(x,y) in cuts.items():
    for tag in ('带字','不带字'):
        q=json.loads(subprocess.run(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',f'{OUT}/{k}_{tag}.mp4'],capture_output=True,text=True).stdout)['streams']; v=[s for s in q if s['codec_type']=='video'][0]; au=[s for s in q if s['codec_type']=='audio']; ok=int(v['nb_read_frames'])==y-x and v['width']==1920 and v['r_frame_rate']=='24/1' and v['pix_fmt']=='yuv420p' and len(au)==1; pk=peak(f'{OUT}/{k}_{tag}.mp4'); say(ok and pk<=-1,f'{k}_{tag}.mp4 {v["nb_read_frames"]} 帧，{v["codec_name"]}，声音真实峰值 {pk} dB，{os.path.getsize(f"{OUT}/{k}_{tag}.mp4")/1e6:.0f} MB')
sheet(f'{OUT}/整段_带字.mp4',12)      # 从成片里每半秒抽一帧拼一张
open(OUT+'/检查结果.txt','w').write('\n'.join(rep)+'\n'); print('全部做完，有问题的：',bad or '没有')
