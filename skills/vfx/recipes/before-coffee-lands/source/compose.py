# 帧 + 声音 + 字 → 整段带字、不带字各一条，四段拆开各一条，wav 一条。字是单独一层，不用重渲画面。
# python compose.py 帧目录 声音目录 成品目录   QUICK=1 只出带字的整段
import sys,os,subprocess,shutil
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from timing import *
帧,声,出=sys.argv[1:4]; os.makedirs(出,exist_ok=True)
字一,字二,小字=设['第一行字'],设['第二行字'],设['右上角小字']   # 小字在右上角空墙上，靠右
黑='/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'; 常='/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc'; 常=常 if os.path.exists(常) else 常.replace('Medium','Regular')
f1=ImageFont.truetype(黑,76,index=2); f2=ImageFont.truetype(黑,76,index=2); f3=ImageFont.truetype(常,30,index=2)
入=(40,54,60)                                             # 落地段里两行字和小字出现的帧
def 行(画,s,y,f,色,a,右=None):
    if a<=0: return 画
    d=Image.new('RGBA',画.size,(0,0,0,0)); g=ImageDraw.Draw(d); w=g.textlength(s,font=f); x=(1920-w)/2 if 右 is None else 右-w; m=Image.new('L',画.size,0); ImageDraw.Draw(m).text((x,y),s,font=f,fill=255); 影=m.filter(ImageFilter.GaussianBlur(14)).point(lambda v:min(255,int(v*1.5*a))); d.paste((0,0,0,255),(0,0),影); d.paste((*色,255),(0,0),m.point(lambda v:int(v*a))); return Image.alpha_composite(画,d)
def 字层(k):
    画=Image.new('RGBA',(1920,1080),(0,0,0,0)); e=lambda t:max(0,min(1,(k-t)/7))**.7
    画=行(画,字一,520,f1,(255,255,255),e(入[0])); 画=行(画,字二,632,f2,(255,186,96),e(入[1]))
    for i,s in enumerate(小字): 画=行(画,s,64+i*44,f3,(215,220,230),e(入[2])*.95,1856)
    return 画 if 画.size==大 else 画.resize(大,Image.LANCZOS)
大=Image.open(f'{帧}/碰倒_000.png').size; 字=出+'/.字'; shutil.rmtree(字,ignore_errors=True); os.makedirs(字)
n=0; 表=[]
for a,N in 段:
    for k in range(N): 表.append((a,k))
for a,k in 表:
    if a=='落地' and k>=入[0]:
        q=k if k<入[2]+8 else 入[2]+8; L=f'{字}/层{q}.png'
        if not os.path.exists(L): 字层(q).save(L)
        Image.alpha_composite(Image.open(f'{帧}/{a}_{k:03d}.png').convert('RGBA'),Image.open(L)).convert('RGB').save(f'{字}/{a}_{k:03d}.png',compress_level=2)
def 编(名,列,音):
    t=f'{出}/.{名}.txt'; open(t,'w',encoding='utf-8').write(''.join(f"file '{p}'\nduration {1/24:.8f}\n" for p in 列)); f=f'{出}/{名}.mp4'; 半=f'{出}/.{名}.写.mp4'
    subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-r','24','-i',t,'-i',音,'-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-r','24','-c:v','libx264','-preset','slow','-crf','13','-tune','film','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-c:a','aac','-b:a','320k','-frames:v',str(len(列)),'-movflags','+faststart',半],check=True); os.replace(半,f); os.remove(t); print(f,round(os.path.getsize(f)/1e6,1),'MB',flush=True)
素=lambda a,k:f'{帧}/{a}_{k:03d}.png'; 带=lambda a,k:(f'{字}/{a}_{k:03d}.png' if a=='落地' and k>=入[0] else 素(a,k))
编('咖啡落地之前_整段_带字',[带(*x) for x in 表],声+'/整段.wav')
if os.environ.get('QUICK'): shutil.rmtree(字); sys.exit()
编('咖啡落地之前_整段_不带字',[素(*x) for x in 表],声+'/整段.wav')
for i,(a,N) in enumerate(段): 编(f'分段{i+1}_{dict(碰倒="碰倒到停住",循环="绕着转_可循环",铺满="铺满房间",落地="落地")[a]}',[素(a,k) for k in range(N)],f'{声}/{a}.wav')
shutil.copy(声+'/整段.wav',出+'/咖啡落地之前_声音.wav'); shutil.rmtree(字)
