"""把祝福画成一张透明的图，最后三秒叠上去。用法：python caption.py 字体.ttf 输出.png 第一行 [第二行]"""
import sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ttf, out, lines = sys.argv[1], sys.argv[2], sys.argv[3:]; W, H = 1920, 1080
f0 = ImageFont.truetype(ttf, 100); shape = lambda c: (f0.getmask(c).size, bytes(f0.getmask(c))); none = shape('\U0010ffff')
bad = [c for c in dict.fromkeys(''.join(lines)) if not c.isspace() and shape(c) == none]
if bad: sys.exit(f'字体里没有这几个字：{" ".join(bad)}，换个写法')
im = Image.new('L', (W, H)); d = ImageDraw.Draw(im); y = 175
for s, size in zip(lines, (150, 84)):
    f = ImageFont.truetype(ttf, size)
    while d.textlength(s, font=f) > W * .8: size -= 4; f = ImageFont.truetype(ttf, size)      # 太长就缩小
    d.text((W / 2, y), s, font=f, fill=255, anchor='mm'); y += 150
if size < 44: sys.exit('字太多，放不下，写短一点')
a = im.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * .8))      # 底下一层深色软影，压在月亮上也看得清
o = Image.new('RGBA', (W, H), (42, 20, 80, 0)); o.putalpha(a); t = Image.new('RGBA', (W, H), (255, 240, 208, 0)); t.putalpha(im)
Image.alpha_composite(o, t).save(out + '.tmp.png'); os.replace(out + '.tmp.png', out)
