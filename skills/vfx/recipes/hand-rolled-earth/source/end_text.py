# 在结尾留白那三秒加一句话：EARTH_OUT=~/手搓地球/名字 python end_text.py "今天也辛苦了"  → 成品/手搓地球_带字.mp4
# 字从 33.7 秒淡出来，放在手的上方。最多两行，用 / 隔开
from paths import *;from timeline import *;import sys
from PIL import Image,ImageDraw,ImageFont
from encode import ff,V
FONT=os.environ.get('EARTH_FONT','/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')   # 思源黑体，index 2 是简体的写法
def main():
    if len(sys.argv)<2 or not sys.argv[1].strip():sys.exit('要写的字放在后面，用引号括起来')
    L=[x.strip() for x in sys.argv[1].split('/') if x.strip()][:2];z=72;f=lambda z:ImageFont.truetype(FONT,z,index=2 if FONT.endswith('.ttc') else 0)
    z=min(z,int(z*1600/max(f(z).getlength(x) for x in L)));ft=f(z);im=Image.new('RGBA',(W,H),(255,250,240,0));d=ImageDraw.Draw(im)
    for i,x in enumerate(L):d.text((W/2,190+(i-(len(L)-1)/2)*z*1.45),x,font=ft,fill=(255,250,240,255),anchor='mm')
    p=D0+'结尾的字.png';im.save(p);t=DONE+'带字.part.mp4';v=list(V);v[1]="[1:v]format=rgba,fade=in:st=33.7:d=0.6:alpha=1[t];[0:v][t]overlay=format=gbrp:shortest=1,"+v[1]+'[o]';v[0]='-filter_complex'
    ff('-i',DONE+'手搓地球_结尾留白.mp4','-loop',1,'-framerate',FPS,'-i',p,*v,'-map','[o]','-map','0:a','-c:a','copy','-frames:v',END+TAIL,t);os.replace(t,DONE+'手搓地球_带字.mp4');print('好了',DONE+'手搓地球_带字.mp4')
if __name__=='__main__':main()
