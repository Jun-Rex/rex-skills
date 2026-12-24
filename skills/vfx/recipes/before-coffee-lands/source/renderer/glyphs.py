# 生成字形图集。用法: python glyphs.py 输出目录   写出 字形.txt 和 字形.npy (字数,64,64) uint8 透明度。0-9 在最前, 后面是代码符号和字母
import numpy as np, os, sys
from PIL import Image, ImageDraw, ImageFont
D=sys.argv[1]; C="0123456789.-+=<>/*(){}[];:_#&|%$!?,\"'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
f=ImageFont.truetype('/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf',52*4); A=[]
for c in C:
    im=Image.new('L',(256,256)); d=ImageDraw.Draw(im); w=d.textlength(c,font=f); d.text(((256-w)/2,128),c,font=f,fill=255,anchor='lm' if c not in '._,' else 'lm'); A.append(np.asarray(im.resize((64,64),Image.LANCZOS)))
A=np.stack(A); open(D+'/字形.txt','w').write(C); np.save(D+'/字形.tmp.npy',A); os.replace(D+'/字形.tmp.npy',D+'/字形.npy'); print(A.shape,A[:10].mean()/255)
