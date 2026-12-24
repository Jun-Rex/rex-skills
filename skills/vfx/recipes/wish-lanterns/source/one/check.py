"""成片自动检查：帧数、尺寸、黑帧、闪烁、循环首尾、峰值。结果写进 成品/收愿望_检查.txt，有问题退出码是 1。"""
import os,sys; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'common')]
import paths,subprocess,sys,json,os,re,numpy as np
出=paths.出夹; 行=[]; 坏=0
def 记(好,话):
    global 坏; 坏+=not 好; 行.append(('好　' if 好 else '坏　')+话); print(行[-1])
def 问(f): return json.loads(subprocess.run(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',f],capture_output=True,text=True).stdout)['streams']
def 小图(f):
    b=subprocess.run(['ffmpeg','-v','error','-i',f,'-vf','scale=480:270:flags=area','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return np.frombuffer(b,np.uint8).reshape(-1,270,480,3).astype(np.float32)
图={}
for 名,帧 in (('收愿望_无字',288),('收愿望_带字',288),('收愿望_循环_无字',120),('收愿望_循环_带字',120)):
    f=f'{出}/{名}.mp4'; s=问(f); v=[x for x in s if x['codec_type']=='video'][0]; a=[x for x in s if x['codec_type']=='audio']
    记((v['width'],v['height'],v['r_frame_rate'],int(v['nb_read_frames']),v['pix_fmt'],v['codec_name'])==(1920,1080,'24/1',帧,'yuv420p','h264'),f"{名} {v['width']}×{v['height']} {v['r_frame_rate']} {v['nb_read_frames']} 帧 {os.path.getsize(f)/1e6:.1f}MB")
    记(bool(a) and abs(float(a[0]['duration'])-帧/24)<.05,f'{名} 声音 {a[0]["duration"] if a else "没有"} 秒')
    p=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',f,'-af','ebur128=peak=true:framelog=quiet','-f','null','-'],capture_output=True,text=True).stderr; k=float(re.findall(r'Peak:\s+(-?[\d.]+)',p)[-1]); 记(k<=-1,f'{名} 真峰值 {k} dB')
    图[名]=小图(f)
for 名 in ('收愿望_无字','收愿望_带字'):
    x=图[名]; 高=x.max((1,2,3)); 暗=[i for i in range(9,len(x)) if 高[i]<90]; 记(not 暗,f'{名} 火柴亮起以后没有黑帧 {暗[:9]}'); 记(高[:9].max()>8,f'{名} 头 9 帧不是全黑，最亮 {高[:9].max():.0f}')
    # 8–10 是划火；近景火苗自己在跳，逐帧看过，放宽；远景没有火，收紧
    m=x.mean((1,2,3)); 跳=[i for i in range(1,len(m)-1) if i not in (8,9,10,95,96) and abs(m[i]-.5*(m[i-1]+m[i+1]))>(2.5 if i<96 else .6)]; 记(not 跳,f'{名} 没有单帧闪 {跳[:9]}')
    # 有没有一帧和前后都不像
    d=np.abs(np.diff(x,axis=0)).mean((1,2,3)); 尖=[i for i in range(2,len(d)-2) if i not in (8,9,10,95) and d[i]>2.6*np.median(d[max(0,i-5):i+6])+.35]; 记(not 尖,f'{名} 没有突然跳变 {尖[:9]}')
for k in ('无字','带字'):
    a,b=图['收愿望_'+k],图['收愿望_循环_'+k]; 常=np.abs(np.diff(b,axis=0)).mean((1,2,3))
    记(np.abs(b[0]-b[-1]).mean()<=常.max()*1.3+.35,f'循环{k} 首尾差 {np.abs(b[0]-b[-1]).mean():.3f}，平常相邻帧差 {常.mean():.3f}')
    记(np.abs(a[-1]-b[0]).mean()<=常.max()*1.3+.35,f'片尾接循环{k} 差 {np.abs(a[-1]-b[0]).mean():.3f}')
open(f'{出}/收愿望_检查.txt','w').write('\n'.join(行)+f'\n共 {坏} 处不对\n'); sys.exit(坏>0)
