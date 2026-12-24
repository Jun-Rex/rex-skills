"""机器能查的都查：缺帧、黑帧、闪烁、规格、峰值，再拼一张每半秒一格的总览。python check.py 帧目录 成品目录 结果放哪"""
import sys, os, glob, json, subprocess as sp, numpy as np, cv2
_H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,_H);import timeline as TL
帧,出,查=sys.argv[1:4];n=TL.总帧+TL.接话;亮=[];差=[];闪=[];切={TL.起[m] for m,_,_ in TL.镜};旧=旧2=None;格=[]
for f in range(n):
    im=cv2.imread(f'{帧}/{f:04d}.png');assert im is not None and im.shape==(1080,1920,3),f'第 {f} 帧坏了，删掉 {帧}/{f:04d}.png 再跑一遍';s=cv2.resize(im,(192,108),interpolation=cv2.INTER_AREA).astype(np.float32);亮.append(s.mean())
    if 旧 is not None and 旧2 is not None and f not in 切 and f-1 not in 切:
        e=np.abs(s-旧).mean()+np.abs(旧-旧2).mean()-2*np.abs(s-旧2).mean()   # 一帧跳出去又跳回来才算闪
        if e>3.: 闪.append((f-1,round(float(e),1)))
    旧2,旧=旧,s
    if f%12==0: g=cv2.resize(im,(320,180),interpolation=cv2.INTER_AREA);cv2.putText(g,f'{f/24:.1f}s',(5,15),0,.42,(255,255,255),1,cv2.LINE_AA);格.append(g)
黑=[i for i,a in enumerate(亮) if a<4]
while len(格)%8:格.append(np.zeros_like(格[0]))
cv2.imwrite(查+'/每半秒一格.png',np.vstack([np.hstack(格[i:i+8]) for i in range(0,len(格),8)]))
R=dict(总帧=n,黑帧=黑,单帧闪烁=闪,文件={})
for v in sorted(glob.glob(出+'/*.mp4')):
    j=json.loads(sp.run(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',v],capture_output=True,text=True).stdout);s=j['streams'][0];r=dict(编码=s['codec_name'],宽高=f"{s['width']}x{s['height']}",帧率=s['r_frame_rate'],帧数=int(s['nb_read_frames']),像素=s['pix_fmt'],秒=round(float(j['format']['duration']),2),兆=round(int(j['format']['size'])/1e6,1))
    if len(j['streams'])>1:
        t=sp.run(['ffmpeg','-hide_banner','-i',v,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr.split('Summary')[-1];r['响度']=[l.split(':')[1].strip() for l in t.splitlines() if ' I:' in l][0];r['真峰值']=[l.split(':')[1].strip() for l in t.splitlines() if 'Peak:' in l][0]
    R['文件'][os.path.basename(v)]=r
json.dump(R,open(查+'/结果.json','w',encoding='utf8'),ensure_ascii=False,indent=1);print(json.dumps(R,ensure_ascii=False,indent=1))
