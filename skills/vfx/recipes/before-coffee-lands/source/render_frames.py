# 按批渲。每帧一张 PNG，已有的跳过，所以随时能断。
# 环境变量：W=画面宽  STEP=2 每两帧渲一张、另一张照抄（小样用）  MEASURE=1 只渲六张最要紧的，估出要多久
import sys,json,subprocess,os,time,glob,shutil,numpy as np,cv2
from camera import *; from post import 后期; from denoise import 降噪,轻重
O=工+'/帧'; os.makedirs(O,exist_ok=True); os.makedirs(临,exist_ok=True); 宽=int(os.environ.get('W','1920')); 步长=int(os.environ.get('STEP','1')); 量=os.environ.get('MEASURE'); 核=str(os.cpu_count())
全=[(a,k) for a,n in 段 for k in range(n)]; 名=lambda a,k:f'{O}/{a}_{k:03d}.png'
# 先渲最要紧的几张，再按顺序；最费时的先量
先=[('循环',0),('循环',54),('铺满',90),('落地',0),('落地',16),('落地',60)]; 要=[x for x in 先+[y for y in 全 if y not in 先] if x[1]%步长==0 and not os.path.exists(名(*x))]
if 量: 要=要[:6]
t0=time.time(); 做=0
for i in range(0,len(要),6):
    B=要[i:i+6]; J=[]
    for a,k in B: o=f'{临}/渲_{a}{k:03d}'; json.dump(帧(a,k,o+'.npy',宽),open(o+'.json','w',encoding='utf-8'),ensure_ascii=False); J.append(o+'.json')
    r=subprocess.run([库+'/render','渲',房+'/场景.json',房+'/光照.bin',*J],capture_output=True,text=True,env={**os.environ,'OMP_NUM_THREADS':核})
    if r.returncode: print('渲染程序出错，退出码',r.returncode,'\n'+r.stderr[-1500:],flush=True)
    for a,k in B:
        o=f'{临}/渲_{a}{k:03d}'
        if not os.path.exists(o+'.npy'): print('缺',a,k,flush=True); continue
        h=np.load(o+'.npy').astype(np.float32); w=轻重(a,机位[a](k)[8]); h=h if w<=0 else 降噪(h)*w+h*(1-w)
        x=后期(h,曝光=曝光(a,k),光=.07,帧号=k); t=名(a,k)[:-4]+'.写.png'
        if not cv2.imwrite(t,x[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,3]): sys.exit('写不了图，看看硬盘是不是满了')
        for j in range(步长-1,0,-1):
            if (a,k+j) in 全: shutil.copy(t,名(a,k+j)+'.写'); os.replace(名(a,k+j)+'.写',名(a,k+j))
        os.replace(t,名(a,k)); 做+=1
        for f in glob.glob(o+'.*')+glob.glob(f'{临}/{a}{k:03d}_*.npy'): os.remove(f)
    s=(time.time()-t0)/max(做,1)
    if 量: 剩=sum(not os.path.exists(名(*x)) for x in 全); print(f'一张大约 {s:.1f} 秒，还差 {剩} 张，渲染大约还要 {s*剩/60:.0f} 分钟' if 做 else '一张都没渲出来，看上面的报错',flush=True); sys.exit(0 if 做 else 1)
    print(f'{B[-1]} {做}/{len(要)} 每帧 {s:.1f} 秒 还要 {s*(len(要)-做)/60:.0f} 分',flush=True)
sys.exit(0 if all(os.path.exists(名(*x)) for x in 全) else 1)
