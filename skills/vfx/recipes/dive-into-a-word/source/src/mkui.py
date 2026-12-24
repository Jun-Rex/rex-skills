# 由「字」算出全片唯一的数据源：data/glyph.bin（320×180 的 0-255 灰度，屏幕、灯阵、数字海都读它）和 data/ui.bin（同一张界面的高清版，只在离屏幕远时用）
import sys,os,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
ch=sys.argv[1] if len(sys.argv)>1 else '你'
if len(ch)!=1 or len(ch.encode())!=3:sys.exit('只支持一个常用汉字（UTF-8 三个字节）')
os.makedirs('data',exist_ok=True)
EM=72;W,H=320,180;S=8
F='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
import os
if not os.path.exists(F):F='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def draw(s,ch=ch):
    im=Image.new('L',(W*s,H*s),0);d=ImageDraw.Draw(im)
    b=[92*s,40*s,292*s,140*s];lw=max(1,round(1.1*s))
    d.rounded_rectangle(b,24*s,outline=104,width=lw)
    ft=ImageFont.truetype(F,EM*s,index=2)
    x0,y0,x1,y1=d.textbbox((0,0),ch,font=ft);d.text((W*s/2-(x0+x1)/2,H*s/2-(y0+y1)/2),ch,font=ft,fill=255)
    d.rounded_rectangle([204*s,56*s,207*s-1,124*s],1.5*s,fill=255)
    c=(262*s,90*s);r=15*s;d.ellipse([c[0]-r,c[1]-r,c[0]+r,c[1]+r],fill=150)      # 发送键：一个朝上的箭头，不是字
    a=6.5*s;w=2.6*s;d.line([(c[0],c[1]+a),(c[0],c[1]-a)],fill=0,width=int(w));d.line([(c[0]-a*.8,c[1]-a*.15),(c[0],c[1]-a),(c[0]+a*.8,c[1]-a*.15)],fill=0,width=int(w),joint='curve')
    return im
hi=draw(S*2).resize((W*S,H*S),Image.BOX);lo=draw(S).resize((W,H),Image.BOX)
np.asarray(lo).tofile('data/glyph.bin');np.asarray(hi).tofile('data/ui.bin')

g=lambda c:np.asarray(draw(S,c).resize((W,H),Image.BOX)).astype(float)
def shift(c):                                       # 镜头停在「你」单人旁左边。换字时整格平移，挪到亮暗分布最像的地方，光照和构图就都像原来那样
    A,B=g('你'),g(c);y0,y1,x0,x1=64,92,119,146;yy,xx=np.mgrid[y0:y1,x0:x1];w=np.exp(-((xx-128)**2+(yy-82)**2)/2/7.**2);best=None
    for dy in range(-34,35):
        for dx in range(-14,70):
            e=(w*(A[y0:y1,x0:x1]-B[y0+dy:y1+dy,x0+dx:x1+dx])**2).sum()/w.sum()/65025+(dx*dx+dy*dy)*1e-6
            if best is None or e<best[0]:best=(e,dx,-dy)
    return best
e,ox,oy=shift(ch);bits=''.join(f'{v:08b}' for v in ch.encode())
open('data/char.txt','w').write(f'{bits} {ox} {oy}\n')
print(ch,'U+%04X'%ord(ch),ch.encode().hex(' ').upper(),bits,'挪',ox,oy,'差异 %.3f'%e)
