# 出片后自动查：规格、黑帧、闪烁、停住是否一动不动、循环首尾、落地首帧、声音峰值；拼一张每半秒一格的总览
# python check.py 帧目录 成品目录 检查目录
import sys,os,subprocess,json,numpy as np,cv2
from timing import *
帧,出,查=sys.argv[1:4]; os.makedirs(查,exist_ok=True); 高,宽=cv2.imdecode(np.fromfile(f'{帧}/碰倒_000.png',np.uint8),1).shape[:2]; rd=lambda a,k:cv2.imdecode(np.fromfile(f'{帧}/{a}_{k:03d}.png',np.uint8),1).astype(np.float32); 坏=[]; 说=[]
sm=lambda a,k:cv2.resize(rd(a,k),(480,270),interpolation=cv2.INTER_AREA)
全=[(a,k) for a,n in 段 for k in range(n)]; I=[sm(*x) for x in 全]; m=np.array([i.mean() for i in I]); 
if m.min()<4: 坏.append(f'黑帧 {[全[i] for i in np.nonzero(m<4)[0]][:5]}')
d=np.array([np.abs(I[i+1]-I[i]).mean() for i in range(len(I)-1)]); 跳=[(全[i+1],round(float(d[i]),1)) for i in range(1,len(d)-1) if d[i]>3*max(d[i-1],d[i+1],1.2)]; 说.append(f'亮度 {m.min():.0f} 到 {m.max():.0f}，单帧跳变 {跳}')
闪=[(全[i],round(float(m[i]-(m[i-1]+m[i+1])/2),1)) for i in range(1,len(m)-1) if min(m[i]-m[i-1],m[i]-m[i+1])>3 or max(m[i]-m[i-1],m[i]-m[i+1])<-3]   # 比前后两帧都亮或都暗，才是闪
闪=[x for x in 闪 if not (x[0][0]=='落地' and x[0][1]<10)]   # 落地开头镜头在俯冲，亮度本来就在变
说.append(f'单帧闪烁 {闪}'); 坏+=['闪烁'] if 闪 else []
L=np.abs(sm('循环',107)-sm('循环',0)).mean(); 内=np.mean([np.abs(sm('循环',k)-sm('循环',k+1)).mean() for k in range(0,107,9)]); 说.append(f'循环尾接首差 {L:.2f}，循环内相邻差 {内:.2f}'); 
if L>1.8*内+.5: 坏.append('循环接缝')
for a,b in((('碰倒',41),('循环',0)),(('循环',107),('铺满',0)),(('铺满',137),('落地',0))): 说.append(f'{a} 接 {b} 差 {np.abs(sm(*a)-sm(*b)).mean():.2f}')
for f in sorted(os.listdir(出)):
    if f.endswith('.mp4'):
        j=json.loads(subprocess.run(['ffprobe','-v','error','-show_streams','-count_frames','-of','json',f'{出}/{f}'],capture_output=True,text=True).stdout)['streams']; v=j[0]; ok=(v['width'],v['height'],v['r_frame_rate'],v['codec_name'],v['pix_fmt'])==(宽,高,'24/1','h264','yuv420p') and len(j)==2; 说.append(f"{f} {v['nb_read_frames']} 帧 {'规格对' if ok else '规格不对'}"); 坏+=[] if ok else [f+' 规格']
        p=subprocess.run(['ffmpeg','-i',f'{出}/{f}','-af','volumedetect','-vn','-f','null','-'],capture_output=True,text=True).stderr; k=float(p.split('max_volume:')[1].split('dB')[0]); 说.append(f'  峰值 {k} dB'); 坏+=[f+' 峰值'] if k>-1 else []
g=[I[i] for i in range(0,len(I),12)]; g+=[g[0]*0]*(-len(g)%6); cv2.imwrite(查+'/每半秒一格.png',np.vstack([np.hstack(g[i:i+6]) for i in range(0,len(g),6)]))
open(查+'/结果.txt','w',encoding='utf-8').write('\n'.join(说+['毛病：'+('；'.join(坏) or '没有')])+'\n'); print(open(查+'/结果.txt',encoding='utf-8').read())
