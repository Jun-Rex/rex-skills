# 把逐帧图编成交付的片子。export.py  （缺帧就报错，不出半截片）。export.py 小样：出 render.sh QUICK=1 的小样
from paths import *;from timeline import *;import sys,shutil,encode as X
from encode import ff,V
os.makedirs(DONE,exist_ok=True);os.makedirs(CHK,exist_ok=True)
def need(d,F):
    m=[f for f in F if not os.path.exists(D0+f'{d}/f{f:04d}.png')]
    if m:print('缺帧',d,len(m),m[:12]);sys.exit(2)
def mp4(name,d,a,b,wav=None,ss=0):X.mp4(DONE+name,D0+d,a,b,wav,ss)
def mov(name,d,a,b):
    t=DONE+name+'.part.mov';ff('-framerate',FPS,'-start_number',a,'-i',D0+f'{d}/f%04d.png','-frames:v',b-a,'-c:v','prores_ks','-profile:v','4444','-pix_fmt','yuva444p10le','-alpha_bits','16','-qscale:v','7','-vendor','apl0','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',t);os.replace(t,DONE+name+'.mov');print(name,round(os.path.getsize(DONE+name+'.mov')/1e6,1),'MB',flush=True)
if '小样' in sys.argv:
    from check import sheet,label;import cv2
    F=list(range(0,END,4));need('合',F);d=D0+'小样顺号/';shutil.rmtree(d,ignore_errors=True);os.makedirs(d)
    for i,f in enumerate(F):os.symlink(D0+f'合/f{f:04d}.png',d+f'f{i:04d}.png')
    t=DONE+'小样.part.mp4';ff('-framerate',FPS//4,'-i',d+'f%04d.png','-i',D0+'声.wav','-t',END/FPS,*V,'-c:a','aac','-b:a','192k',t);os.replace(t,DONE+'手搓地球_小样.mp4');shutil.rmtree(d)
    sheet([label(cv2.imread(D0+f'合/f{f:04d}.png'),'%d  %.1fs'%(f,f/FPS)) for f in F[::4]],6,CHK+'小样拼图.jpg');print('小样导出完');sys.exit()
need('合',range(END+TAIL));need('透',range(250));need('透',range(742,END));need('光',range(250));need('光',range(738,END))
A,B=D0+'声.wav',D0+'声_留白.wav'
mp4('手搓地球_有声','合',0,END,A);mp4('手搓地球_无声','合',0,END);mp4('手搓地球_结尾留白','合',0,END+TAIL,B)
mp4('分段_1成形','合',0,DIVE[0],A,0);mp4('分段_2钻下去','合',DIVE[0],DIVE[1],A,DIVE[0]/FPS);mp4('分段_3点亮月亮','合',ROOM[0],BACK[0],A,ROOM[0]/FPS);mp4('分段_4退回掌心','合',BACK[0],END,A,BACK[0]/FPS)
mov('透明_成形','透',0,240);mov('透明_收尾','透',746,END);mp4('手上的光_成形','光',0,240);mp4('手上的光_收尾','光',738,END)
shutil.copy(A,DONE+'手搓地球_声音.wav');print('导出完')
