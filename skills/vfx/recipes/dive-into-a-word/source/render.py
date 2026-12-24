#!/usr/bin/env python3
"""一条命令从源码到成品：python3 render.py [字] [输出目录]
不写输出目录，成片放在「用户目录/钻进一个字/字」，小样放在「用户目录/钻进一个字/字_小样」。
断了再跑同一条命令就接着渲（已有的帧跳过）。环境变量 QUICK=1 出 480×270 小样，DIVE_TOOLS 换工具安装的位置。"""
import os,sys,subprocess as sp,shutil,json,time,re
H=os.path.dirname(os.path.abspath(__file__));ch=sys.argv[1] if len(sys.argv)>1 else '你'
Q=os.environ.get('QUICK');OUT=os.path.abspath(sys.argv[2] if len(sys.argv)>2 else os.path.expanduser(f'~/钻进一个字/{ch}'+('_小样' if Q else '')))
W,Ht=(480,270) if Q else (1920,1080);B=OUT+'/工作';A=B+'/audio';D=OUT+'/成品';C=OUT+'/检查'
for d in (B+'/data',A,D,C):os.makedirs(d,exist_ok=True)
t0=time.time()
def log(*a):print(time.strftime('%H:%M:%S'),*a,flush=True)
def run(c,cwd=B):
    r=sp.run(c,cwd=cwd,stdout=sp.PIPE,stderr=sp.STDOUT,text=True)
    if r.returncode:log('出错',' '.join(map(str,c))[:200],r.stdout[-1500:]);sys.exit(1)
    return r.stdout
if not os.path.exists(os.environ.get('DIVE_TOOLS',os.path.expanduser('~/.dive-tools'))+'/env/bin/ispc') or sp.run(['python3','-c','import mapbox_earcut,fontTools,scipy,PIL'],stderr=sp.DEVNULL).returncode:
    if os.environ.get('DIVE_SETUP'):log('工具装完了还是用不了，先单独跑 bash setup.sh 看报什么错');sys.exit(1)
    log('第一次用，先装工具，要几分钟，这会儿没有新图是正常的');run(['bash',H+'/setup.sh']);os.environ['DIVE_SETUP']='1'
    os.execv(sys.executable,[sys.executable]+sys.argv)          # 刚装的库要重开一次才找得到
import numpy as np
from PIL import Image,ImageDraw
if not os.path.exists(B+'/bin/rt'):log('编译');run(['bash',H+'/build.sh',B])
if not os.path.exists(B+'/data/mesh.bin'):run(['python3',H+'/src/mkmesh.py'])
log(run(['python3',H+'/src/mkui.py',ch]).strip())
if any(not os.path.exists(f'{A}/{n}.wav') for n in ('全片','循环_1屏幕','循环_2像素','循环_3线路','循环_4芯片里','循环_5数字','循环_6拼回来')):log('声音');run(['python3',H+'/sound.py',A,ch])
# ---- 渲染。(目录, 循环号, 起, 张数, 采样)。外壳小球那段本来就全是动态模糊，采样减半
J=[('main',0,0,214,16),('main',0,214,32,8),('main',0,246,234,16)]+[(f'l{i}',i,0,96,16) for i in range(1,7)]
def ok(p):
    try:
        with open(p,'rb') as f:
            if f.read(8)!=b'\x89PNG\r\n\x1a\n':return False
            f.seek(-8,2);return f.read(4)==b'IEND'
    except OSError:return False
for d,L,a,n,s in J:
    F=f'{B}/f/{d}';os.makedirs(F,exist_ok=True)
    for go in range(3):
        for i in range(a,a+n):
            p=f'{F}/{i:04d}.png'
            if os.path.exists(p) and not ok(p):os.remove(p)
        miss=[i for i in range(a,a+n) if not os.path.exists(f'{F}/{i:04d}.png')]
        if not miss:break
        log('渲',d,f'{a}-{a+n-1} 还差 {len(miss)}')
        with open(B+'/render.log','a') as lf:
            rc=sp.run(['./bin/rt','film',F+'/%04d.png',f'f={a}',f'n={n}',f'W={W}',f'H={Ht}',f'spp={4 if Q else s}','oidnq=1','skip=1']+([f'loop={L}'] if L else []),cwd=B,stdout=lf,stderr=lf).returncode
    if miss and any(not ok(f'{F}/{i:04d}.png') for i in range(a,a+n)):log('渲染三次都没补齐',d,'，退出码',rc,'，工作/render.log 最后几行：\n'+''.join(open(B+'/render.log',errors='replace').readlines()[-20:]));sys.exit(1)
log('渲完，用时 %.0f 分'%((time.time()-t0)/60))
# ---- 合成
V=['-c:v','libx264','-preset','slow','-crf','13','-profile:v','high','-pix_fmt','yuv420p','-x264-params','aq-mode=3:keyint=24','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart']
AU=['-c:a','aac','-b:a','320k'];T={}
def mk(name,d,a,n,wav,ss=0,fade=0):
    af=['-af',f'afade=t=in:d={fade},afade=t=out:st={n/24-fade}:d={fade}'] if fade else []
    run(['ffmpeg','-y','-v','error','-framerate','24','-start_number',str(a),'-i',f'{B}/f/{d}/%04d.png','-ss',str(ss),'-i',f'{A}/{wav}','-t',str(n/24),'-frames:v',str(n)]+V+AU+af+[f'{D}/{name}.mp4']);T[name]=(d,a,n)
log('合成');mk('00_整段_钻进一个字','main',0,480,'全片.wav')
S=['屏幕','像素','线路','芯片里','数字','拼回来'];E=[0,80,178,268,370,433,480]
for i,s in enumerate(S):mk(f'停留{i+1}_{s}',f'l{i+1}',0,96,f'循环_{i+1}{s}.wav')
for i,s in enumerate(S):mk(f'穿越{i+1}_{s}到{S[(i+1)%6]}','main',E[i],E[i+1]-E[i],'全片.wav',E[i]/24,.002)
shutil.copy(A+'/全片.wav',D+'/声音_整段.wav')
# ---- 检查
rep={}
def load(d,n):return [np.asarray(Image.open(f'{B}/f/{d}/{i:04d}.png').convert('RGB').resize((480,270),Image.BOX),np.float32) for i in range(n)]
def dif(a,b):                                       # 相邻两张差多少。去掉变化最大的 5%，光标一闪不算接不上
    d=np.sort(np.abs(a-b).mean(2).ravel());return float(d[:int(d.size*.95)].mean())
def stat(F):
    m=[float(f.mean()) for f in F];d=[float(np.abs(F[i+1]-F[i]).mean()) for i in range(len(F)-1)]
    o={'最暗帧':[int(np.argmin(m)),round(min(m),1)],'黑帧':[i for i,v in enumerate(m) if v<4],'尾到首':round(dif(F[-1],F[0]),2),'首尾旁边两帧':[round(dif(F[0],F[1]),2),round(dif(F[-2],F[-1]),2)]}
    o['突跳']=[[i,round(d[i],1)] for i in range(len(d)) if d[i]>1.8*np.median(d[max(0,i-3):i+4])+1.5]
    o['闪']=[i for i in range(1,len(m)-1) if min(abs(m[i]-m[i-1]),abs(m[i]-m[i+1]))>12 and (m[i]-m[i-1])*(m[i]-m[i+1])>0];return o
def sheet(ims,cols,w,p,lab):
    h=w*9//16;S=Image.new('RGB',(cols*w,-(-len(ims)//cols)*h));dr=ImageDraw.Draw(S)
    for i,(im,l) in enumerate(zip(ims,lab)):S.paste(Image.open(im).convert('RGB').resize((w,h),Image.LANCZOS),(i%cols*w,i//cols*h));dr.text((i%cols*w+4,i//cols*h+2),str(l),fill=(255,220,0))
    S.save(p,quality=90)
M=load('main',480);rep['整段']=stat(M)
for i in range(6):
    F=load(f'l{i+1}',96);rep['停留%d'%(i+1)]=stat(F);rep['停留%d'%(i+1)]['和整段那一帧差']=round(float(np.abs(F[0]-M[E[i]]).mean()),2)
fr=list(range(0,480,12));sheet([f'{B}/f/main/{i:04d}.png' for i in fr],8,320,C+'/每半秒一格.jpg',fr)
lf=[(l,q) for l in range(1,7) for q in (0,24,48,72,95)];sheet([f'{B}/f/l{l}/{q:04d}.png' for l,q in lf],5,384,C+'/六段停留.jpg',[f'{l}-{q}' for l,q in lf])
g=[x+k for x in (111,133,215,341,446,476) for k in range(-1,4)];sheet([f'{B}/f/main/{i%480:04d}.png' for i in g],5,384,C+'/每道门前后.jpg',g)
bad=[]
for f in sorted(os.listdir(D)):
    p=f'{D}/{f}';j=json.loads(run(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',p]));v=[s for s in j['streams'] if s['codec_type']=='video']
    e=run(['ffmpeg','-nostats','-i',p,'-map','0:a','-af','ebur128=peak=true','-f','null','-']);pk=float(re.findall(r'Peak:\s+(-?[\d.]+|-inf) dBFS',e)[-1]);r={'秒':round(float(j['format']['duration']),3),'MB':round(int(j['format']['size'])/1e6,1),'真峰值dB':pk}
    if pk>-1:bad.append(f+' 声音超 -1 dB')
    if v:
        v=v[0];r.update({'尺寸':f"{v['width']}x{v['height']}",'帧率':v['avg_frame_rate'],'帧数':int(v['nb_read_frames']),'编码':v['codec_name']});n=T[f[:-4]][2]
        if (v['width'],v['height'],int(v['nb_read_frames']),v['avg_frame_rate'])!=(W,Ht,n,'24/1'):bad.append(f+' 规格不对')
    rep[f]=r
for k in rep:
    if '黑帧' in rep[k] and rep[k]['黑帧']:bad.append(k+' 有黑帧')
    if '尾到首' in rep[k] and rep[k]['尾到首']>1.5*max(rep[k]['首尾旁边两帧'])+.1:bad.append(k+' 首尾接不上')
    if rep[k].get('突跳'):bad.append(k+' 有突跳 '+str(rep[k]['突跳']))
look=[k+' '+str(rep[k]['闪']) for k in rep if rep[k].get('闪')]
rep['问题']=bad;rep['要人看一眼（亮度跳了一下的帧）']=look;rep['用时分']=round((time.time()-t0)/60,1);json.dump(rep,open(C+'/结果.json','w'),ensure_ascii=False,indent=1);log('检查完，问题：',bad or '没有','；要人看一眼：',look or '没有');open(OUT+'/完成','w').write('ok')
