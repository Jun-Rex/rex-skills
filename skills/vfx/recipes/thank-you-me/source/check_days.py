"""查 days.csv 写得对不对，渲之前 make.sh 会自动跑。错的列出来不让渲，「提醒」只是说一声。只用标准库。"""
import csv, datetime, json, re, sys
from config import DAYS, HERE

rd = lambda p: list(csv.DictReader(open(p, encoding='utf-8-sig', newline='')))
R, R0 = rd(DAYS), rd(HERE + '/days.csv'); FACE = json.load(open(HERE + '/faces.json', encoding='utf-8')); ACT = re.findall(r'^\| ([a-z_0-9]+) \|', open(HERE + '/actions.md', encoding='utf-8').read(), re.M)
CUT = 'sweater hoodie tee jacket suit puffer coat rain'.split(); HAT = 'beanie pompom cap hard straw hood cone phones towel nightcap'.split(); EXTRA = 'pack apron badge vest bagstrap pocket suspender'.split()
HEX = '#[0-9A-Fa-f]{6}'; bad, tip = [], []
if not R or list(R[0]) != list(R0[0]): sys.exit('days.csv 第一行的列名不能改，要是：' + ','.join(R0[0]))
if len(R) != 365: sys.exit(f'days.csv 要正好 365 行，现在 {len(R)} 行')
SEASON = dict(snow_shovel=(11, 12, 1, 2), snowman=(12, 1, 2), slip_ice=(11, 12, 1, 2), swim_ring=(6, 7, 8), watermelon=(5, 6, 7, 8), icecream_drop=(5, 6, 7, 8, 9), mosquito=(5, 6, 7, 8, 9), fan_hot=(6, 7, 8), leaf_throw=(10, 11), leaf_sweep=(10, 11), kite=(3, 4, 5), sparkler=(12, 1, 2))
for i, (r, o) in enumerate(zip(R, R0)):
    d = datetime.date(2026, 1, 1) + datetime.timedelta(i); w = f"{o['日期']}（第 {i + 2} 行）"
    if None in r or None in r.values(): bad.append(f'{w}格子数不对，句子里别用英文逗号'); continue
    if r['日期'] != o['日期'] or r['序号'] != o['序号']: bad.append(f'{w}序号和日期不能动')
    if r['近景'] != o['近景']: bad.append(f'{w}「近景」那一列不能动')
    if o['近景'] and r['动作'] != o['动作']: bad.append(f"{w}是近景，镜头和声音对着它做的，动作要留着 {o['动作']}")
    if r['动作'] not in ACT: bad.append(f"{w}没有「{r['动作']}」这个动作，去 actions.md 里挑")
    if r['表情'] not in FACE: bad.append(f"{w}没有「{r['表情']}」这个表情，能用的：{'、'.join(FACE)}")
    if r['衣服'] not in CUT: bad.append(f"{w}没有「{r['衣服']}」这种衣服，能用的：{'、'.join(CUT)}")
    if r['帽子'] and r['帽子'] not in HAT: bad.append(f"{w}没有「{r['帽子']}」这种帽子，能用的：{'、'.join(HAT)}")
    if not all(re.fullmatch(HEX, r[k]) for k in ('上衣色', '裤子色')) or (r['帽子色'] and not re.fullmatch(HEX, r['帽子色'])): bad.append(f'{w}颜色要写成 #9FB4CF 这样')
    if not all(re.fullmatch('(' + '|'.join(EXTRA) + '):' + HEX, e) for e in r['带着'].split('|') if e): bad.append(f'{w}「带着」要写成 pack:#D7A23C 这样，能带的：' + '、'.join(EXTRA))
    if d.month not in SEASON.get(r['动作'], (d.month,)): tip.append(f"{w}动作 {r['动作']} 和这个季节对不上")
    if d.month in (12, 1, 2) and r['衣服'] == 'tee' or d.month in (6, 7, 8) and r['衣服'] in ('puffer', 'coat'): tip.append(f"{w}衣服 {r['衣服']} 和这个季节对不上")
for t in tip: print('提醒：' + t)
if bad: sys.exit('days.csv 要改这几处：\n' + '\n'.join(bad))
print('365 天的表没问题')
