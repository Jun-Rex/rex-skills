# 开渲之前查设置：字放不放得下，屏幕上的字和上次渲的一不一样。python check_settings.py
import sys,os,json
from PIL import ImageFont
from timing import *
坏=[]; N='/usr/share/fonts/opentype/noto/NotoSansCJK-%s.ttc'; 宽=lambda s,p,号,i=0:ImageFont.truetype(p,号,index=i).getlength(s)
for k in ('第一行字','第二行字'):
    if 宽(设[k],N%'Black',76,2)>1800: 坏.append(f'「{k}」太长，超出画面，删短一点')
if len(设['右上角小字'])>5: 坏.append('「右上角小字」最多 5 行')
for s in 设['右上角小字']:
    if 宽(s,N%'Medium',30,2)>900: 坏.append(f'小字「{s}」太长，拆成两行')
if 宽(设['屏幕上的问题'],N%'Regular',40,2)>1088: 坏.append('「屏幕上的问题」太长，删短一点')
if not 1<=len(答)<=3 or not all(答) or not all(isinstance(s,str) and s and '\n' not in s for l in 答 for s in l): 坏.append('「屏幕上的答案」要 1 到 3 行，每行至少一块，块里不能是空的，也不能换行')
elif not 8<=len(词元)<=40: 坏.append(f'「屏幕上的答案」一共要 8 到 40 块，现在 {len(词元)} 块')
else:
    for l in 答:
        w=sum(宽(s,N%'Bold',72,2) if any(ord(q)>127 for q in s) else 宽(s,'/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf',78) for s in l)
        if w>1100: 坏.append(f'答案这一行太长，屏幕放不下：{"".join(l)}')
if 坏: sys.exit('设置要改：\n'+'\n'.join(坏))
os.makedirs(工,exist_ok=True); 记=工+'/屏幕上的字.json'; 今=[设['屏幕上的问题'],答]
if os.path.exists(记) and json.load(open(记,encoding='utf-8'))!=今:
    sys.exit(f'屏幕上的字和上次渲的不一样，旧画面不能接着用。\n要新的：删掉 {工} 再跑。\n旧的还想留：换个文件夹跑，bash render.sh 新文件夹')
json.dump(今,open(记+'.tmp','w',encoding='utf-8'),ensure_ascii=False); os.replace(记+'.tmp',记)
print(f'设置没问题，屏幕上一共蹦 {len(词元)} 块字')
