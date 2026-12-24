"""开渲之前先看：设置.json 里的字，手写字体里都有没有。没有的会画成方框，早点停下来换字。"""
import paths, sys
from fontTools.ttLib import TTFont
设 = paths.设置(); 缺 = []
for 哪, 名 in (('字', 'LongCang'), ('最后一盏灯上的字', 'Yozai')):
    会 = TTFont(f'{paths.字体夹}/{名}.ttf').getBestCmap(); 少 = [c for c in dict.fromkeys(str(设.get(哪) or '')) if ord(c) not in 会 and c != ' ']
    if 少: 缺.append(f'「{哪}」里的「' + '」「'.join(少) + '」')
if 缺: print('手写字体里没有：' + '；'.join(缺) + '。换个字再跑'); sys.exit(1)
