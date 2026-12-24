"""把愿望写成墨迹，拼成一张大图，每盏灯取自己那一格。不同的人用不同的字体、大小、歪斜。"""
import os
import numpy as np, cv2, paths
from PIL import Image, ImageDraw, ImageFont
字体 = ['LongCang', 'Yozai', 'ZhiMangXing', 'WenKai', 'MaShanZheng', 'Xiaolai']
粗补 = {'WenKai': 2, 'Yozai': 2, 'LongCang': 1}      # 细的字体描粗一点，手机上才看得清
格数, 格宽, 格高 = 16, 512, 580                      # 一格写一句，和灯上 15×17 厘米那块一样的长宽比

def 折(句, 每):
    """按每行几个字折开。数字和字母不拆开，标点不放行首。"""
    块, i = [], 0
    while i < len(句):
        j = i + 1
        if 句[i].isascii() and 句[i] != ' ':
            while j < len(句) and 句[j].isascii() and 句[j] != ' ': j += 1
        块.append(句[i:j]); i = j
    行, 长 = [''], 0
    for b in 块:
        n = sum(.55 if c.isascii() else 1 for c in b)
        if 长 + n > 每 + .01 and 行[-1] and b not in '，。！？、；：）': 行.append(''); 长 = 0
        if b == ' ' and not 行[-1]: continue
        行[-1] += b; 长 += n
    return [x.strip() for x in 行 if x.strip()]

def 一格(句, 种, 可用=None):
    r = np.random.default_rng(种 * 7919 + 13); 能 = [x for x in 字体 if not 可用 or x in 可用] or ['WenKai']; 名 = 能[种 % len(能)]
    好 = None
    for 每 in (3, 4, 5, 6, 7):
        行 = 折(句, 每); 宽 = max(sum(.55 if c.isascii() else 1 for c in x) for x in 行); 号 = min(格宽 * .93 / max(宽, 2.2) / 1.02, 格高 * .93 / len(行) / 1.16, 150)
        分 = 号 * (.72 if len(行) > 1 and any(len(x) == 1 for x in 行) else 1)      # 一个字单独掉一行不好看
        if 好 is None or 分 > 好[0] * 1.03: 好 = (分, 号, 行)
    _, 号, 行 = 好; F = ImageFont.truetype(f'{paths.字体夹}/{名}.ttf', int(号)); 图 = Image.new('L', (格宽, 格高), 0)
    y = (格高 - len(行) * 号 * 1.16) / 2 + 号 * .06; 斜 = r.normal(0, .012)
    for 句子 in 行:
        总宽 = sum(F.getlength(c) for c in 句子); x = (格宽 - 总宽) / 2 + r.normal(0, 号 * .04)
        for c in 句子:
            q = int(号 * 1.7); 小 = Image.new('L', (q, q), 0); ImageDraw.Draw(小).text((q * .2, q * .14), c, font=F, fill=255, stroke_width=粗补.get(名, 0), stroke_fill=255)
            小 = 小.rotate(float(r.normal(0, 1.6)), resample=Image.BICUBIC, center=(q / 2, q / 2))
            图.paste(255, (int(x - q * .2), int(y - q * .14 + (x - 格宽 / 2) * 斜 + r.normal(0, 号 * .018))), 小); x += F.getlength(c) * (1 + r.normal(0, .012))
        y += 号 * 1.16
    a = np.asarray(图, np.float32) / 255; 浓 = cv2.GaussianBlur(r.random((格高 // 8, 格宽 // 8)).astype('f4'), (0, 0), 2.); 浓 = cv2.resize((浓 - 浓.min()) / np.ptp(浓), (格宽, 格高))
    return np.clip(cv2.GaussianBlur(a, (0, 0), 1.0) * .86 + cv2.GaussianBlur(a, (0, 0), 4.) * .16, 0, 1) * (.82 + .18 * 浓)      # 墨往纸里洇开一点

def 拼大图(句们, 出):
    """句们：[(句, 种, 可用字体)]，第 0 格留给最后那盏灯"""
    大 = np.zeros((格数 * 格高, 格数 * 格宽), np.uint8)
    for i, (句, 种, 可) in enumerate(句们):
        if 句: c, h = i % 格数, i // 格数; 大[大.shape[0] - (h + 1) * 格高:大.shape[0] - h * 格高, c * 格宽:(c + 1) * 格宽] = (一格(句, 种, 可) * 255).astype(np.uint8)
    cv2.imwrite(出, 大)
