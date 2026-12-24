"""把观众留言洗干净，分成「能上画面」「要人看」「可能有人需要帮忙」三份。

用法：python3 sort_wishes.py [愿望文件] [输出文件夹]
      不写就读 ~/愿望灯/愿望.txt，写到 ~/愿望灯/挑愿望/。
要人看.txt 里觉得可以的，整行抄进 ~/愿望灯/放行.txt，再跑一次就上画面。
词表在 words.py，只用标准库。"""
import argparse, collections, csv, functools, html, json, os, re, struct, sys, unicodedata
from statistics import mean
from types import SimpleNamespace as 条
import words as 词表
from simplify import 繁转简
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'common')); import paths

字体夹 = paths.字体夹
最长字数 = 24                           # 汉字算 1，字母数字算半个。灯上写得下，三秒读得完
放行最长 = 40                           # 你放行的可以长一点，再长灯上写不下
最长一行 = 400                          # 再长的一定上不了画面，只看有没有求助的话，其余截断
求助文件 = '先看这个-可能有人需要帮忙.txt'
组名 = ['骂人的', '写了隐私的', '带广告的', '不适合公开的', '分不清用户名的', '太长的', '灯上写不出的字', '不像愿望的', '乱码']

# ───────── 字的变形，只用来比对 ─────────
图当字 = {'➕': '加', '🐴': '马', '🐎': '马', '🐶': '狗', '🐕': '狗', '🐷': '猪', '🐔': '鸡', '🐓': '鸡', '🌿': '草', '🐧': 'q'}      # 拿表情顶字躲开检查的
class _影表(dict):
    """一个字对一个字地转成半角、小写、简体、普通数字，长度不变，这样比对到哪儿就能从原文哪儿下刀。"""
    def __missing__(表, 码):
        字 = chr(码)
        数 = unicodedata.digit(字, None)
        if 字 in 图当字: 影 = 图当字[字]
        elif 数 is not None: 影 = str(数)
        elif 0x1F150 <= 码 <= 0x1F169: 影 = chr(97 + 码 - 0x1F150)     # 🅥 这类圈字母
        elif 0x1F170 <= 码 <= 0x1F189: 影 = chr(97 + 码 - 0x1F170)
        else:
            影 = unicodedata.normalize('NFKC', 字)
            if len(影) != 1: 影 = 字
            if len(影.lower()) == 1: 影 = 影.lower()
            影 = 繁转简.get(影, 影)
        表[码] = 影
        return 影
影表 = _影表()
@functools.lru_cache(maxsize=256)          # 同一句会连着比对好多遍
def 影子(字): return 字.translate(影表)
@functools.lru_cache(maxsize=256)
def 挤(字): return re.sub(r'[\W_]+', '', 影子(字).replace('+', '加'))

class _整形表(dict):
    """全角字母数字转半角，看不见的字符去掉。标点和繁体照留，那是观众自己的写法。"""
    def __missing__(表, 码):
        字 = chr(码); 类 = unicodedata.category(字)
        if 字 in '\t\u2028\u2029\x0b\x0c\x85': 新 = ' '
        elif 类 in ('Cf', 'Cc', 'Me') or 0x300 <= 码 <= 0x36F or 0x20D0 <= 码 <= 0x20FF or 0xFE00 <= 码 <= 0xFE2F or 0xE0100 <= 码 <= 0xE01EF or 字 in '\u3164\uffa0\u115f\u1160': 新 = ''
        elif 类[0] == 'L' or 类 == 'Nd':
            新 = unicodedata.normalize('NFKC', 字)
            if len(新) != 1: 新 = 字
        elif 类 == 'Zs': 新 = ' '
        else: 新 = 字
        表[码] = 新
        return 新
整形表 = _整形表()
整形 = lambda 字: re.sub(r'</?[a-zA-Z][^<>]{0,60}>', ' ', html.unescape(unicodedata.normalize('NFC', 字))).translate(整形表)

class _符号表(dict):
    def __missing__(表, 码):
        字 = chr(码); 类 = unicodedata.category(字)
        留 = 类 not in ('So', 'Sk', 'Cn', 'Co', 'Cs') and not (类 == 'Sm' and 字 not in '+=~×÷<>|') or 字 in '℃°'
        表[码] = 字 if 留 or 字 == '\ufffd' else ' '
        return 表[码]
符号表 = _符号表()

def 字数(字): return sum(.5 if c < '\u0250' else 1 for c in 字)

def 认重(字):
    """繁简、全半角、标点、空格不同都算同一条。小数点和正负号留着，3.5 和 35 不是一回事。"""
    字 = re.sub(r'(?<=\d)\.(?=\d)', '点', 影子(字))
    return re.sub(r'[\W_]+', '', re.sub(r'(?<!\w)-(?=\d)', '负', 字))

# ───────── 读文件 ─────────
def 读(路径):
    with open(路径, 'rb') as f: return f.read()

def 解码(料):
    for 头, 码 in ((b'\xef\xbb\xbf', 'utf-8-sig'), (b'\xff\xfe', 'utf-16'), (b'\xfe\xff', 'utf-16')):
        if 料.startswith(头): return 料.decode(码, 'replace'), 码
    if 0 in 料:                             # 只有 utf-16 才会有空字节
        码 = 'utf-16-le' if 料[1::2].count(0) > 料[::2].count(0) else 'utf-16-be'
        return 料.decode(码, 'replace'), 码
    for 码 in ('utf-8', 'gb18030'):
        try: 字 = 料.decode(码)
        except UnicodeDecodeError: continue
        return 字, 码
    # 两种都有坏字，挑坏得少的，坏字所在的行会进「乱码」
    return min(((料.decode(码, 'replace'), 码) for 码 in ('utf-8', 'gb18030')), key=lambda 对: 对[0].count('\ufffd') * (1 if 对[1] == 'utf-8' else 3))

def 分行(字):
    行们 = 字.lstrip('\ufeff').replace('\r\n', '\n').replace('\r', '\n').split('\n')
    if 行们[-1] == '': 行们.pop()
    return 行们

def 字体会写(路径):
    """读字体的 cmap 表，得到它会写的全部字。"""
    料 = 读(路径)
    表们 = {料[i:i+4]: struct.unpack('>I', 料[i+8:i+12])[0] for i in range(12, 12 + 16 * struct.unpack('>H', 料[4:6])[0], 16)}
    底 = 表们[b'cmap']; 会 = set()
    for k in range(struct.unpack('>H', 料[底+2:底+4])[0]):
        p = 底 + struct.unpack('>I', 料[底+8+8*k:底+12+8*k])[0]
        式 = struct.unpack('>H', 料[p:p+2])[0]
        if 式 == 12:
            for j in range(struct.unpack('>I', 料[p+12:p+16])[0]):
                首, 尾, _ = struct.unpack('>3I', 料[p+16+12*j:p+28+12*j]); 会.update(range(首, 尾 + 1))
        elif 式 == 4:
            段 = struct.unpack('>H', 料[p+6:p+8])[0] // 2
            取 = lambda q, 符: struct.unpack(f'>{段}{符}', 料[q:q+2*段])
            尾们, 首们, 差们, 偏们 = 取(p+14, 'H'), 取(p+16+2*段, 'H'), 取(p+16+4*段, 'h'), 取(p+16+6*段, 'H')
            for j in range(段):
                for c in range(首们[j], min(尾们[j], 0xFFFE) + 1):
                    if 偏们[j]:
                        q = p + 16 + 6*段 + 2*j + 偏们[j] + 2 * (c - 首们[j]); 号 = struct.unpack('>H', 料[q:q+2])[0]
                    else: 号 = (c + 差们[j]) & 0xFFFF
                    if 号: 会.add(c)
    return 会

def 读字体(夹=字体夹):
    if not os.path.isdir(夹): return {}
    return {名[:-4]: 字体会写(os.path.join(夹, 名)) for 名 in sorted(os.listdir(夹)) if 名.endswith('.ttf')}

# ───────── 认导出格式：每行拆出留言本身 ─────────
_时刻 = r'\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?'
_日期 = r'\d{4}\s*[-/.年]\s*\d{1,2}\s*[-/.月]\s*\d{1,2}日?'
时间头 = re.compile(rf'^\s*[\[(]?{_日期}[\st]*{_时刻}[\])]?[\s,:|]*')
_强尾 = [rf'{_日期}[\st]*(?:(?:周|星期).)?\s*{_时刻}(?:z|\+\d\d:?\d\d)?', rf'(?:昨天|今天|前天|\d{{1,2}}[-/月]\d{{1,2}}日?)\s*{_时刻}', r'\d+\s*(?:秒|分钟|小时|天|周|个月)前',
        rf'(?:ip\s*(?:属地|归属地|地址)?|属地|发布于)\s*:?\s*{词表.省}', r'(?:点赞数?|获?赞数?|回复数|评论数)\s*:?\s*\d+(?:\.\d+)?[万w]?', r'\d+(?:\.\d+)?[万w]?\s*(?:点赞|赞|条回复|回复)',
        r'(?:展开|查看|共)\s*(?:全部)?\s*\d*\s*条?(?:更多)?回复', r'作者(?:赞过|回复过|置顶)', rf'[·•]\s*{词表.省}']
_弱尾 = ['回复', '分享', '删除', '举报', '刚刚', '昨天', '今天', '前天', '点赞', '赞', '展开', '作者', '首评', _日期, _时刻, r'\d{1,2}-\d{1,2}', 词表.省, r'\d+(?:\.\d+)?[万w]?']
只剩尾巴 = re.compile(rf"(?:{'|'.join([*_强尾, *_弱尾])})(?:[\s·•|,;/()\-]+(?:{'|'.join([*_强尾, *_弱尾])}))+")
_连着 = re.compile(r'(?:到|在|是|有|破|过|从|回|满|超|求|想要|要|给|约|定|于|等|个|了|离|去|的)$')

def 去尾(字, 本文件的=()):
    """去掉行尾的时间、IP 属地、点赞数、回复按钮。只有「希望 100赞」这种接着上文的不去。"""
    影 = 影子(字); 强 = '|'.join([*_强尾, *本文件的]); 弱 = '|'.join(_弱尾)
    刀 = None; 尾 = len(影)
    while True:
        段 = 影[:尾].rstrip(' ·•|,;/()-')
        m = re.search(rf'(?:^|(?=[·•])|[\s·•|,;/()\-])(?:(?P<强>{强})|(?:{弱}))$', 段)
        if not m: break
        前 = 影[:m.start()].rstrip(' ·•|,;/()-')
        if _连着.search(前): break
        尾 = len(前)
        if m['强']: 刀 = 尾
    return (字, False) if 刀 is None else (字[:刀], True)

网址 = re.compile(r"(?:https?|ftp)\s*[:/]+[\s/]*[a-z0-9\-._~:/?#\[\]@!$&'()*+,;=%]+|www[\s.。点]+[a-z0-9-]+[\s.。点]+[a-z]{2,6}(?:/[\w\-./?=&%#]*)?"
                r"|(?<![a-z0-9@])(?:[a-z0-9-]+\s?[.。点]\s?)+(?:com|cn|net|org|cc|top|xyz|vip|shop|club|site|online|info|io|tv|me|link|ltd|fun|icu|wang|app|work|asia|co|html?)(?![a-z0-9])(?::\d+)?(?:[/?][a-z0-9\-._~:/?#@!$&*+,;=%]*)?"
                r"|(?<![\d.零〇一二三四五六七八九幺])\d{1,3}(?:\.\d{1,3}){3}(?![\d.]*[\d零〇一二三四五六七八九幺])(?::\d+)?(?:/\S*)?|(?:magnet|ed2k):\S+")
邮箱 = re.compile(r'(?:(?:我的?)?(?:邮箱|email|e-mail)(?:是|:)?\s*)?[a-z0-9._%+-]+\s?[@#]\s?(?:[a-z0-9-]+\.)+[a-z]{2,6}')

def 抠(字, 式, 留=None):
    """按影子找，从原文上抠掉，原处留个空格。"""
    影 = 影子(字)
    if not 式.search(影): return 字, False
    块, 上, 有 = [], 0, False
    for m in 式.finditer(影):
        if m.end() == m.start() or (留 and 留(m)): continue
        块 += [字[上:m.start()], ' ']; 上 = m.end(); 有 = True
    return ''.join(块) + 字[上:], 有

冒号 = re.compile(r'^\s*(?P<前>[^:：,，。！!？?;；、…\n]{1,24}?)\s*[:：]\s*(?P<后>.*)$')
回复头 = re.compile(r'^\s*(?:[^\s:,，。]{1,20}\s+)?回复\s*@?\s*(?![我你他她])[^\s:,。]{1,24}\s*:\s*')

def 冒号前(字):
    """返回 (哪种, 冒号后面的话)。哪种：无、愿望、称呼、句子、用户名、不知道。"""
    m = 冒号.match(字)
    if not m: return '无', 字
    前, 后 = m['前'].strip(), m['后']; 影 = 影子(前)
    if re.search(r'\d$', 影) and re.match(r'\d', 影子(后)): return '无', 字            # 10:30、3:2
    if re.search(r'https?$', 影): return '无', 字
    if 词表.愿望头.fullmatch(影): return '愿望', 后
    if 词表.称呼.fullmatch(影) or re.match(r'(?:致|写给|to\s|dear)', 影): return '称呼', 后
    if 词表.用户名样.fullmatch(影) or 前.translate(符号表) != 前: return '用户名', 后
    if 词表.句子词.search(影): return '句子', 后
    return '不知道', 后

内容列名 = re.compile(r'(?:一级|二级)?(?:评论|留言|愿望|回复|用户评论)?(?:内容|文本|正文|详情)|评论|留言|愿望|content|comment|text|message|comment_?(?:text|content)')
昵称列名 = re.compile(r'(?:用户|评论者?|留言者?)?(?:昵称|用户名|名称|名字|姓名|作者)|用户|评论人|留言人|nick_?name|user(?:_?name)?|author|name')
别的列名 = re.compile(r'序号|编号|id|.*(?:时间|日期|点赞|赞数|回复数|属地|ip|地区|头像|链接|主页|id|url|uid|数量|等级|性别|楼层).*|time|date|likes?|avatar|location')
杂项格 = re.compile(rf"\s*(?:{'|'.join([*_强尾, *_弱尾])}|{网址.pattern}|\d+|[a-z0-9_\-]{{12,}}|男|女|是|否|无|-)?\s*")
列名 = lambda 格: 影子(格).strip(' "\ufeff')

def 拆列(行, 隔):
    if 行.count('"') % 2: return 行.split(隔)
    try: return next(csv.reader([行], delimiter=隔), [''])
    except csv.Error: return 行.split(隔)

def 认表格(行们):
    """看整份文件是不是一张表。返回 隔（分隔符）、列（留言在第几列）、数（一共几列）、头（表头行）、名（有没有昵称列）。"""
    非空 = [(i, 行) for i, 行 in enumerate(行们) if 行.strip()]
    if not 非空: return None
    头行, 头 = 非空[0]
    for 隔 in '\t,;|':
        格们 = [列名(格) for 格 in 拆列(头, 隔)]
        认得 = [bool(内容列名.fullmatch(格) or 昵称列名.fullmatch(格) or 别的列名.fullmatch(格)) for 格 in 格们]
        内容 = [i for i, 格 in enumerate(格们) if 内容列名.fullmatch(格)]
        if len(格们) > 1 and 内容 and sum(认得) >= max(2, len(格们) / 2):
            列 = next((i for i in 内容 if re.search('内容|文本|正文|content|text', 格们[i])), 内容[0])
            return 条(隔=隔, 列=列, 数=len(格们), 头=头行, 名=any(昵称列名.fullmatch(格) for 格 in 格们))
    if 内容列名.fullmatch(列名(头)) and len(非空) > 1: return 条(隔=None, 列=0, 数=1, 头=头行, 名=False)
    for 隔 in '\t,|':
        含 = [拆列(行, 隔) for _, 行 in 非空 if 隔 in 行]
        if len(含) < (len(非空) * .6 if 隔 == '\t' else max(5, len(非空) * .8)): continue
        数 = collections.Counter(map(len, 含)).most_common(1)[0][0]
        齐 = [格们 for 格们 in 含 if len(格们) == 数]
        列们 = [[列名(格们[k]) for 格们 in 齐] for k in range(数)]
        字列 = [k for k in range(数) if sum(bool(杂项格.fullmatch(格)) for 格 in 列们[k]) < .6 * len(齐)]
        if not 字列: continue
        长 = {k: mean(map(len, 列们[k])) for k in 字列}
        列 = max(字列, key=lambda k: 长[k])
        if 长[字列[-1]] > .77 * 长[列]: 列 = 字列[-1]           # 差不多长就取靠后的，昵称总在前面
        if 隔 != '\t' and len(字列) == 数:                      # 全是字没有时间点赞，可能只是爱打逗号
            像句子 = mean(bool(词表.句子词.search(格)) for 格 in 列们[0])
            if 数 != 2 or 长[0] > 10 or 像句子 > .1: continue
        return 条(隔=隔, 列=列, 数=数, 头=None, 名=len(字列) > 1)
    return None

def 拆记录(行们):
    """每一行变成一条：行（从 1 数）、原（原话）、字（留言本身）、类、因。类先定下来的只有空行、表头、续行、昵称行。"""
    们 = [条(行=i + 1, 原=行.strip(), 字=整形(行) if '\t' not in 行 else 行, 类=None if 行.strip() else '空行', 因=[]) for i, 行 in enumerate(行们)]
    短 = [行[:3000] for 行 in 行们]
    表 = 认表格(短)
    if 表 and 表.头 is not None: 们[表.头].类 = '表头'
    if 表 and 表.隔:
        i = 0
        while i < len(们):
            这 = 们[i]; i += 1
            if 这.类: continue
            行 = 短[这.行 - 1]
            if 行.count('"') % 2:                               # 表格里一条留言换了行，引号没合上，往下接
                for k in range(1, 20):
                    if i + k - 1 >= len(们): break
                    接 = '\n'.join(短[这.行 - 1:这.行 + k])
                    if 接.count('"') % 2 == 0:
                        格们 = next(csv.reader(接.splitlines(keepends=True), delimiter=表.隔))
                        if len(格们) == 表.数:
                            行 = None
                            for 续 in 们[i:i + k]: 续.类 = '续行'
                            这.原 = 接.replace('\n', ' / '); i += k
                        break
            if 行 is not None:
                if 表.隔 not in 行: 这.字 = 整形(行); continue
                格们 = 拆列(行, 表.隔)
            多 = len(格们) - 表.数
            if 多 < 0: 这.字 = 整形(' '.join(格们)); 这.因.append(('分不清用户名的', '这一行的列数和别的行对不上'))
            else: 这.字 = 整形(表.隔.join(格们[表.列:表.列 + 多 + 1]).replace('\n', ' '))
            这.有名列 = 表.名
    活 = [这 for 这 in 们 if not 这.类]
    for 这 in 活:
        这.字 = 这.字[:3000]
        if '\t' in 这.字:                                      # 不是表格却有制表符，去掉时间点赞那些格还剩两格以上就分不清
            格们 = [格 for 格 in 这.字.split('\t') if not 杂项格.fullmatch(影子(格))]
            这.字 = 整形(' '.join(格们))
            if len(格们) > 1: 这.因.append(('分不清用户名的', '前面像是用户名，和留言混在一起'))
        这.字 = 抠(抠(这.字, 邮箱)[0], 网址)[0].strip()
        if len(这.字) > 最长一行: 这.字 = 这.字[:最长一行]; 这.因.append(('太长的', '特别长，这里只留了开头'))
        这.有时间头 = bool(时间头.match(影子(这.字)))
        if 这.有时间头: 这.字 = 这.字[时间头.match(影子(这.字)).end():]

    # 从网页整块复制的：昵称、留言、「3小时前·广东」、分享、回复 各占一行
    纯尾 = [not 去尾(这.字)[0].strip() for 这 in 活]
    if sum(纯尾) >= 3 and sum(纯尾) >= .15 * len(活):
        块 = []
        for 这, 尾 in zip([*活, None], [*纯尾, True]):
            if not 尾 and not re.fullmatch(rf"(?:{'|'.join(_弱尾)}|\.\.\.|…)", 影子(这.字).strip()): 块.append(这); continue
            if 这 and not 尾: 这.字 = ''; continue
            if len(块) == 1 or (块 and 这 is None): [一.因.append(('分不清用户名的', '网页上复制来的，分不清是用户名还是留言')) for 一 in 块]
            elif 块: 块[0].字 = ''; 块[0].有名列 = True; [setattr(一, '有名列', True) for 一 in 块]
            块 = []

    # 整份文件多半以日期、回复收尾，那就是导出带的，不是留言
    影们 = [影子(这.字).rstrip() for 这 in 活]
    多半 = lambda 式, 比=.5: len(活) >= 5 and sum(bool(re.search(式, 影)) for 影 in 影们) >= 比 * len(活)
    本文件的 = [式 for 式 in (_日期, '回复', r'\d{1,2}-\d{1,2}', 词表.省) if 多半(rf'\s(?:{式})$')]
    有序号 = 多半(r'^\d{1,5}\s*[.、)]\s*\S', .6)
    for 这 in 活:
        if 有序号: 这.字 = re.sub(r'^\s*\d{1,5}\s*[.、)）．]\s*', '', 这.字)
        这.字, 这.有尾 = 去尾(这.字, 本文件的)
        这.字 = 这.字[len(m[0]):] if (m := 回复头.match(影子(这.字))) else 这.字

    # 昵称：内容
    待认 = [这 for 这 in 活 if 这.字.strip() and not getattr(这, '有名列', False)]
    种们 = collections.Counter(冒号前(这.字)[0] for 这 in 待认)
    带冒号 = len(待认) - 种们['无']
    全是昵称 = len(待认) >= 5 and 带冒号 >= .6 * len(待认) and 种们['用户名'] + 种们['不知道'] >= .5 * 带冒号
    首词 = lambda 这: re.match(r'(\S{1,16})\s+(\S.*)$', 这.字)
    空格的 = [这 for 这 in 待认 if 这.有尾 and 冒号前(这.字)[0] == '无']
    空格昵称 = len(空格的) >= 5 and sum(bool((m := 首词(这)) and not 词表.句子词.search(影子(m[1]))) for 这 in 空格的) >= .7 * len(空格的)
    for 这 in 待认:
        种, 后 = 冒号前(这.字)
        if 种 == '用户名' or (种 == '不知道' and (全是昵称 or 这.有时间头)): 这.字 = 后
        elif 种 == '不知道': 这.因.append(('分不清用户名的', '冒号前面分不清是用户名还是在叫谁，是用户名就删掉再抄')); 这.另 = 后
        elif 全是昵称 and 种 in ('称呼', '句子'): 这.因.append(('分不清用户名的', '别的行冒号前都是用户名，这一行像是称呼')); 这.另 = 后
        elif 种 == '无' and 这.有尾 and (m := 首词(这)) and not 词表.句子词.search(影子(m[1])):
            半截 = re.match(r'[A-Za-z]', m[1]) and re.match(r'[A-Za-z]', m[2])        # Little Cat 这种带空格的名字
            if 空格昵称 and not 半截: 这.字 = m[2]
            else: 这.因.append(('分不清用户名的', '最前面那个词像是用户名，是的话删掉再抄')); 这.另 = m[2]
    return 们

# ───────── 洗 ─────────
_号名 = r'(?:微\s?信群?|wei\s?xin|q\s?q?群|威信|薇信|维信|徽信|v信|卫星|weixin|we\s?chat|vx|wx|q\s?q|扣扣|抠抠|企鹅|抖音|快手|小红书|微博|telegram|tg|whatsapp|群)'
_号 = r'(?:wxid_[a-z0-9]+|[a-z][a-z0-9_\-]{4,19}|\d(?:[\s\-]?\d){4,12}|(?:[a-z0-9][\s.]){5,}[a-z0-9])(?![a-z0-9])'
_加我 = r'(?:(?:可以|欢迎)?(?:加|联系|添加|搜|\+)?(?:一下)?(?:我|俺|本人)?的?)?'
_数 = '[0-9零〇一二三四五六七八九幺两壹贰叁肆伍陆柒捌玖ol]'
_隔 = r'[\W_一]{0,3}?'
_电话 = r'(?:(?:打|拨打|拨|联系|致电|call)?(?:我|本人|俺)?的?(?:联系)?(?:电话|手机|座机|号码|tel|phone|联系方式|☎|📞|📱)(?:号码|号)?(?:就?是|为)?[\s:]*)?'
打码号 = re.compile(_电话 + r'\d{2,}\s*[*×x]{2,}\s*\d+|(?<!\d)1[3-9]\d\D{1,3}\d{4}\D{1,3}\d{4}(?!\d)')
身份证 = re.compile(r'(?:(?:我的?)?身份证(?:号码?)?(?:是|:)?\s*)?(?<!\d)[1-9](?:[\s\-]?\d){16}[\s\-]?[\dx](?![\da-z])')
账号 = re.compile('|'.join([_加我 + _号名 + r'(?:号码?|群|id|账号)?(?:就?是|为|搜)?[\s:=>→+\-—_,.]{0,5}' + _号, r'[加+]\s*我?的?\s*(?:v|薇|微|威|溦|维)\s*[:\s]*' + _号, r'(?<![a-z])v\s*:\s*' + _号, _加我 + r'(?<![a-z])q\s*:?\s*\d{5,12}(?!\d)',
                   r'(?<![a-z0-9])[a-z][a-z0-9_\-]{5,19}\s*[(]?(?:就?是|为)?(?:我|本人)?的?(?:微信|vx|wx)号?[)]?', r'wxid_[a-z0-9]+']))
手机 = re.compile(r'(?:(?:微信|vx|wx|v)?同号[\s:]*)?' + _电话 + rf'(?<![0-9])(?:\+?\s*(?:00)?86[\W_]{{0,3}})?[1一幺壹l]{_隔}[3-9三四五六七八九叁肆伍陆柒捌玖](?:{_隔}{_数}){{9}}(?![0-9])(?:\s*[(]?(?:微信|vx|wx|v)?同号[)]?)?')
长号 = re.compile(_电话 + r'(?<![\d.])(?P<号>\+?\d(?:[ \-]?\d){6,}|[零〇一二三四五六七八九幺壹贰叁肆伍陆柒捌玖]{7,})(?!\d)')
车牌 = re.compile(r'(?:车牌号?(?:是|:)?\s*)?[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼][a-z][·•.\s\-]?(?=[a-z0-9]*\d)[a-z0-9]{5,6}(?![a-z0-9])')
艾特 = re.compile(r'@\s?(?P<名>[^\s@,.!?:;。、~…]{1,30})')
占位句 = re.compile(r'测试文字\s*\d{1,6}\s*[一二三四五六七八九十]*')

汉数 = str.maketrans('零〇一二三四五六七八九', '00123456789')
def 不是号码(m):
    """日期、整数目、520 1314 这类不算号码。"""
    号 = m['号']; 数 = re.sub(r'\D', '', 号.translate(汉数))
    if re.fullmatch(r'(?:19|20)\d\d(?:0\d|1[0-2])(?:[0-2]\d|3[01])', 数) and len(号) in (8, 10): return True
    if re.match(r'(?:19|20)\d\d[ \-]\d{1,2}[ \-]\d{1,2}(?!\d)', 号) and len(数) <= 12: return True
    if re.fullmatch(r'(?:19|20)\d\d-(?:19|20)\d\d', 号): return True
    return bool(re.fullmatch(r'[1-9]\d?0{5,}|(?:520|1314|521|666|888|999|168|886)+', 数)) or (len(set(数)) == 1 and 数)

def 洗(字):
    """去掉联系方式和＠。返回（剩下的字，去掉了哪几样，拿不准的地方）。"""
    去, 疑 = set(), []
    影 = 影子(字)
    if 占位句.fullmatch(影.strip()) or not re.search('[0-9a-z@零〇一二三四五六七八九幺壹]', 影): return 字, 去, 疑
    def 剪(名, 式, 留=None):
        nonlocal 字
        字, 有 = 抠(字, 式, 留)
        if 有: 去.add(名)
    剪('网址', 邮箱); 剪('网址', 网址)
    剪('身份证', 身份证); 剪('微信QQ', 账号); 剪('手机', 手机); 剪('微信QQ', 账号); 剪('车牌', 车牌); 剪('长号码', 长号, 不是号码); 剪('长号码', 打码号)
    def 名字分不清(m):
        接 = m.string[m.end():]
        糊 = (len(m['名']) >= 5 and 词表.句子词.search(m['名'])) or (re.fullmatch(r'[a-z0-9_]+', m['名']) and re.match(r'\s[a-z]', 接))
        if 糊: 疑.append(('分不清用户名的', '＠后面分不清哪几个字是名字，删掉名字再抄'))
        return 糊
    剪('＠别人', 艾特, 名字分不清)
    if '＠别人' in 去 and re.search(r'(?:和|跟|与|给|对|让|陪|祝|愿|爱|喜欢|想念?)\s{1,}\S|(?:和|跟|与|给|对|让|陪|祝|爱|喜欢|想|想念)\s*$', 字):
        疑.append(('分不清用户名的', '＠的人去掉后，句子缺了一块，补上「你」「我们」这样的字再抄'))
    return 字.replace('@', '').replace('＠', ''), 去, 疑

_心 = '❤♥💕💗💖💓💞💘💙💚💛💜🧡🖤🤍🤎💝❣'
表情顶字 = re.compile(rf'(?:我们?|很|最|永远|超|都|只)[{_心}]+[\u4e00-\u9fff]')
颜文字 = re.compile(r'o?[(（][^()（）\u4e00-\u9fffa-zA-Z0-9]{1,10}[a-zA-Z]?[^()（）\u4e00-\u9fffa-zA-Z0-9]{1,10}[)）][oっノゝ/]?|\^[_ ]?\^|(?<![a-zA-Z])[tT][_][tT](?![a-zA-Z])|>_<|-_-+|=_=|~~+$')

全角标点 = str.maketrans(',!?;:', '，！？；：')
def 收拾(字):
    """去表情、表情代码、话题井号，标点收一收。返回（字，拿不准的地方）。"""
    疑 = []
    if 表情顶字.search(字): 疑.append(('分不清用户名的', '有个爱心表情像是当「爱」字用的，去掉后意思会变，补上字再抄'))
    def 代码(m):
        if len(m[1]) >= 5 and 词表.句子词.search(影子(m[1])):
            疑.append(('分不清用户名的', '方括号里分不清是表情代码还是留言')); return m[1]
        return ' '
    字 = re.sub(r'[\[［]([^\[\]［］]{1,10})[\]］]', 代码, 字)
    去题 = re.sub(r'[#＃][^\s#＃]+[#＃]?(?=\s|$|[#＃])', ' ', 字)
    字 = (去题 if re.search(r'\w', 去题) else 字).replace('#', ' ').replace('＃', ' ')
    字 = 颜文字.sub(' ', 字).translate(符号表)
    字 = re.sub(r'[(（【「《“"\']\s*[)）】」》”"\']', ' ', 字)
    字 = re.sub(r'[.。·…]{3,}|…', '……', 字); 字 = re.sub(r'(……)+', '……', 字)
    字 = re.sub(r'([!！?？~～,，、])\1{3,}', r'\1\1\1', 字)
    字 = re.sub(r'(?<=[\u3400-\u9fff！？])\s*([,!?;:]+)(?!\d)', lambda m: m[1].translate(全角标点), 字)
    字 = re.sub(r'\s+', ' ', 字)
    字 = re.sub(r'\s*([，。！？；：、])\s*', r'\1', 字)
    字 = re.sub(r'^[\s,，;；:：|/\\\-—_·•、。.!！~～+=]+|[\s,，;；:：|/\\\-_·•、@+=]+$', '', 字)
    字 = re.sub(r'^[)）】」》”]+|[(（【「《“]+$', '', 字).strip()
    if re.fullmatch(r'["“\'‘「][^"“”\'‘’「」]*["”\'’」]', 字): 字 = 字[1:-1].strip()
    return 字, 疑

def 全洗(字):
    """一直洗到再洗也不变，免得去掉一段后两头又拼出一个号码。"""
    去, 疑 = set(), []
    for _ in range(6):
        旧 = 字
        字, 去了, 疑1 = 洗(字); 字, 疑2 = 收拾(整形(字))
        去 |= 去了; 疑 += [一 for 一 in 疑1 + 疑2 if 一 not in 疑]
        if 字 == 旧: break
    return 字, 去, 疑

# ───────── 判断 ─────────
def 挑口头话(挤过的):
    return 词表.咒别人.sub('咒', 词表.口头死.sub(lambda m: m[0].replace('死', '※'), 挤过的))

def 要帮忙(原, 内容=None):
    """返回让人担心的那个词，没有就返回 None。内容不给就当整句都是内容。"""
    if len(原) > 最长一行:                                      # 长文一段段看，段和段叠着一截
        return next((词 for i in range(0, len(原), 最长一行 - 60) if (词 := 要帮忙(原[i:i + 最长一行]))), None)
    原 = 整形(原)
    挤过 = 挑口头话(挤(原))
    if m := 词表.求助挤.search(挤过): return m[0]
    if m := 词表.求助散.search(影子(原)): return m[0]
    if (m := 词表.低落.search(挤过)) and not 词表.亮的.search(挤过): return m[0]
    if '死' in (挤过 if 内容 is None else 挑口头话(挤(内容))): return '死'
    return None

def 要人看(洗前, 字, 去):
    """返回 [(哪一组, 为什么)]，按要紧的先后排。"""
    因 = []; 两份 = [(挤(洗前), 影子(洗前)), (挤(字), 影子(字))]
    def 查(组, 话, *式们, 散=False):
        for 挤过, 影 in 两份:
            for 式 in 式们:
                if m := 式.search(影 if 散 else 挤过): 因.append((组, f'{话}「{m[0].strip()}」')); return
    查('骂人的', '有', 词表.骂人挤); 查('骂人的', '有', 词表.骂人散, 散=True)
    for 名, 话 in (('身份证', '写了身份证号，号码已去掉'), ('车牌', '写了车牌，车牌已去掉'), ('长号码', '有一长串号码，已去掉，看看是不是谁的号')):
        if 名 in 去: 因.append(('写了隐私的', 话))
    查('写了隐私的', '像是具体某个人的私事', 词表.丑事挤)
    查('写了隐私的', '像是住址、班级或别人的联系方式', 词表.隐私散, 散=True)
    查('写了隐私的', '像是写了真名', 词表.真名挤)
    查('带广告的', '有', 词表.广告挤)
    if re.search(r'(?<![a-z0-9])(?=[a-z_\-]*\d)(?=\d*[a-z])(?!iphone|ipad|gpt|mate|rtx)[a-z0-9_\-]{7,20}(?![a-z0-9])', 影子(字)): 因.append(('带广告的', '有一串像账号的字'))
    查('不适合公开的', '有', 词表.不合适挤)
    return 因

def 像灌水(字):
    挤过 = 挤(字)
    if not re.search(r'[^\W\d]', 挤过): return '只有数字'
    if len(挤过) < 2: return '只有一个字'
    if 挤过 in 词表.灌水 or re.fullmatch(r'([^钱发福财爱])\1+', 挤过): return '像是随手占个楼'
    return None

def 处理(文本, 放行文本='', 字体=None, 来源=''):
    """从一整份文本到三份名单。不碰硬盘，测试也走这里。字体：{名字: 会写的字的集合}，不给就不查生僻字。"""
    行们 = 分行(文本); 们 = 拆记录(行们)
    会写 = set().union(*字体.values()) if 字体 else None
    写不出 = lambda 字: [c for c in dict.fromkeys(字) if ord(c) not in 会写 and c != ' '] if 会写 else []

    for 这 in 们:
        if 这.类: continue
        if 词 := 要帮忙(这.原, 这.字): 这.类, 这.因 = '求助', [词]; continue
        洗前 = 这.字; 这.字, 去, 疑 = 全洗(这.字)
        if 词 := 要帮忙(这.字): 这.类, 这.因 = '求助', [词]; continue
        if not re.search(r'\w', 这.字) or 只剩尾巴.fullmatch(影子(这.字)): 这.类 = '洗空'; continue
        if '\ufffd' in 这.字 or re.search(r'锟斤拷|烫烫烫', 这.字): 这.因.append(('乱码', '有认不出的字，去原评论看一眼'))
        这.因 = 要人看(洗前, 这.字, 去) + 这.因 + 疑
        if 缺 := 写不出(这.字): 这.因.append(('灯上写不出的字', '手写字体里没有「' + '」「'.join(缺) + '」'))
        if 字数(这.字) > 最长字数: 这.因.append(('太长的', f'{字数(这.字):g} 个字，最多 {最长字数}'))
        if 话 := 像灌水(这.字): 这.因.append(('不像愿望的', 话))
        这.因.sort(key=lambda 因: 组名.index(因[0]))
        这.类 = '要人看' if 这.因 else '上画面'

    # 放行：只能放「要人看」里真有的留言，凭空加的不算，保证一盏灯对应一条真留言
    没用上 = []; 看 = [这 for 这 in 们 if 这.类 == '要人看']
    按行 = {这.行: 这 for 这 in 看}; 按字 = {}
    for 这 in 看:
        for 字 in (这.字, 全洗(这.另)[0] if hasattr(这, '另') else ''):
            if 认重(字): 按字.setdefault(认重(字), 这)
    急行 = {这.行 for 这 in 们 if 这.类 == '求助'}
    for 句 in 分行(放行文本) if 放行文本 else []:
        句 = 整形(句).strip()
        if not 句 or 句.startswith(('#', '【', '原因')): continue
        m = re.match(r'第\s*(\d+)\s*行\s*[|｜:：,，、]?\s*', 句); 号 = int(m[1]) if m else None
        原句 = 句[m.end():] if m else 句
        字, _, _ = 全洗(原句); 键 = 认重(字)
        if not 键: 没用上.append((句, '洗完没剩下字')); continue
        if 要帮忙(原句) or 号 in 急行: 没用上.append((句, '在「可能有人需要帮忙」里的不上画面')); continue
        这 = 按行.get(号)
        if 这 and not 是删改(键, 这.原): 这 = None
        这 = 这 or 按字.get(键) or (len(键) >= 4 and next((一 for 一 in 看 if 一.类 == '要人看' and 键 in 认重(一.字)), None))
        if not 这:
            已上 = any(认重(一.字) == 键 for 一 in 们 if 一.类 == '上画面')
            if not 已上: 没用上.append((句, '在这次的「要人看」里找不到；改过字的，前面要带上「第几行」'))
        elif 缺 := 写不出(字): 没用上.append((句, '手写字体里没有「' + '」「'.join(缺) + '」，换个字再放'))
        elif 字数(字) > 放行最长: 没用上.append((句, f'太长，灯上写不下，删到 {放行最长} 个字以内'))
        else: 这.类, 这.字, 这.放行 = '上画面', 字, True

    # 去重。求助的不去重：两个人写了同一句，就是两个人
    见过 = {'上画面': set(), '要人看': set()}
    for 这 in 们:
        if 这.类 in 见过:
            键 = 认重(这.字)
            if 键 in 见过[这.类]: 这.类 = '重复'
            else: 见过[这.类].add(键)

    上 = [这 for 这 in 们 if 这.类 == '上画面']
    果 = 条(来源=来源, 测试='测试文字' in 挤(文本) or '测试文字' in 挤(放行文本 or ''), 没用上=没用上,
        上画面=[{'编号': i + 1, '文字': 这.字, '行': 这.行, '字数': 字数(这.字), '近看': 字数(这.字) >= 3 and bool(词表.像愿望.search(影子(这.字))), **({'可用字体': [名 for 名, 会 in 字体.items() if all(ord(c) in 会 or c == ' ' for c in 这.字)]} if 字体 else {})} for i, 这 in enumerate(上)],
        要人看={组: [这 for 这 in 们 if 这.类 == '要人看' and 这.因[0][0] == 组] for 组 in 组名},
        求助=[这 for 这 in 们 if 这.类 == '求助'],
        原始=len(行们), 类数=collections.Counter(这.类 for 这 in 们), 放行数=sum(hasattr(这, '放行') for 这 in 上))
    核对(果)
    return 果

def 是删改(键, 原):
    """放行时改过的字，得是从那条原话里删出来的（最多改一两个字），不能换成另一句。"""
    原键, 位, 中 = 认重(原), 0, 0
    for c in 键:
        在 = 原键.find(c, 位)
        if 在 >= 0: 位 = 在 + 1; 中 += 1
    return len(键) - 中 <= max(1, len(键) // 5)

def 核对(果):
    """每一行都得有去处，一行不多一行不少；上画面的再查一遍有没有漏网的。对不上就停。"""
    错 = []
    分 = {'空行', '表头', '续行', '洗空', '重复', '要人看', '求助', '上画面'}
    if sum(果.类数.values()) != 果.原始 or set(果.类数) - 分: 错.append(f'一共 {果.原始} 行，分出去 {dict(果.类数)}')
    if len(果.上画面) != 果.类数['上画面']: 错.append('上画面的条数对不上')
    if sum(map(len, 果.要人看.values())) != 果.类数['要人看']: 错.append('要人看的条数对不上')
    if len(果.求助) != 果.类数['求助']: 错.append('可能需要帮忙的条数对不上')
    if [一['编号'] for 一 in 果.上画面] != list(range(1, len(果.上画面) + 1)): 错.append('编号断了')
    if len({认重(一['文字']) for 一 in 果.上画面}) != len(果.上画面): 错.append('上画面里还有重复')
    for 一 in 果.上画面:
        if 要帮忙(一['文字']): 错.append(f"第 {一['行']} 行不该上画面")
        if 全洗(一['文字'])[0] != 一['文字']: 错.append(f"第 {一['行']} 行没洗干净")
    if 错: raise SystemExit('数目对不上，先别出片：\n  ' + '\n  '.join(错[:20]))

# ───────── 写出去 ─────────
def 汇总(果):
    数 = 果.类数; 行 = []
    急 = 数['求助']
    行.append(f'！！先看「{求助文件}」：有 {急} 条留言提到轻生、自伤这类的话，可能有人真的需要帮忙。' if 急 else '没发现提到轻生、自伤的留言。这是机器认的，难免有漏，翻评论时也留意一下。')
    行 += ['', f"能点成灯的：{数['上画面']} 盏" + (f'（其中你放行的 {果.放行数} 盏）' if 果.放行数 else ''), f"其中看不出是愿望的 {sum(not 一['近看'] for 一 in 果.上画面)} 盏，照样点亮，只放远处，不给近镜头", '', f'原始 {果.原始} 行，去向：', f"  上画面        {数['上画面']}", f"  可能需要帮忙  {急}", f"  要人看        {数['要人看']}"]
    行 += [f'      {组} {len(们)}' for 组, 们 in 果.要人看.items() if 们]
    行 += [f"  重复          {数['重复']}", f"  洗完没剩字    {数['洗空']}（只有表情、＠、链接、用户名）", f"  空行          {数['空行']}"]
    if 数['表头']: 行.append(f"  表头          {数['表头']}")
    if 数['续行']: 行.append(f"  接上一行的    {数['续行']}")
    行.append(f'  加起来        {sum(数.values())}，对得上')
    if 果.没用上: 行 += ['', f'放行.txt 里有 {len(果.没用上)} 条没用上：'] + [f'  {句}　（{话}）' for 句, 话 in 果.没用上]
    if 果.测试: 行 += ['', '里面有「测试文字」，出片会打上「测试版」。']
    return '\n'.join(行) + '\n'

def 写出(果, 夹):
    os.makedirs(夹, exist_ok=True)
    def 写(名, 字):
        with open(os.path.join(夹, 名 + '.半成'), 'w', encoding='utf-8') as f: f.write(字)
        os.replace(os.path.join(夹, 名 + '.半成'), os.path.join(夹, 名))
    if 果.求助:
        写(求助文件, '下面这些留言提到了轻生、自伤，或者像是正在受伤害。都没有上画面。\n'
          '机器宁可多挑，里面会有说着玩的，请你自己看一眼。真像出了事的，尽快回他一句，\n'
          '告诉他可以打 12356（全国心理援助热线），情况紧急打 110 或 120，也可以在评论后台举报「自杀自残」让平台去联系人。\n\n'
          + '\n'.join(f'第 {这.行} 行　{这.原}\n    因为有「{这.因[0]}」\n' for 这 in 果.求助))
    elif os.path.exists(os.path.join(夹, 求助文件)): os.remove(os.path.join(夹, 求助文件))      # 上一次的，留着会误会
    文 = ['这些没有自动上画面，你看一眼。觉得可以的，整行抄进 放行.txt（没有就新建一个），再跑一次就上画面。',
         '想删几个字也行，前面的「第几行」要留着。手机号、微信号、网址已经替你去掉了。', '']
    for 组, 们 in 果.要人看.items():
        if 们: 文 += [f'【{组}】{len(们)} 条', *(f'第 {这.行} 行　{这.字}\n    原因：' + '；'.join(dict.fromkeys(话 for _, 话 in 这.因)) for 这 in 们), '']
    if not 果.类数['要人看']: 文.append('这次一条都没有。')
    写('要人看.txt', '\n'.join(文) + '\n')
    写('汇总.txt', 汇总(果))
    包 = lambda 物: json.dumps(物, ensure_ascii=False)
    写('上画面.json', f'{{"测试": {包(果.测试)}, "总数": {len(果.上画面)}, "来源": {包(果.来源)}, "留言": [\n' + ',\n'.join(map(包, 果.上画面)) + '\n]}\n')
    回读 = json.loads(读(os.path.join(夹, '上画面.json')))
    if not 回读['总数'] == len(回读['留言']) == 果.类数['上画面']: raise SystemExit('写出去的条数对不上，先别出片')

def 跑(留言, 夹, 放行=None):
    旧 = os.path.join(夹, '上画面.json')
    if os.path.exists(旧): os.remove(旧)          # 先拿掉上一次的，中途出错也不会拿旧名单去出片
    if not os.path.exists(留言): raise SystemExit(f'找不到 {留言}。把收来的愿望存成这个文件，一行一条，再跑一次。')
    文本, 码 = 解码(读(留言))
    放行 = 放行 or os.path.join(os.path.dirname(os.path.abspath(留言)), '放行.txt')
    放行文本 = 解码(读(放行))[0] if os.path.exists(放行) else ''
    字体 = 读字体()
    果 = 处理(文本, 放行文本, 字体, os.path.basename(留言)); 写出(果, 夹)
    print(汇总(果) + f'\n读的是 {留言}（{码}），结果在 {夹}')
    if not 字体: print('字体还没装，这次没查生僻字。先跑 setup.sh 再跑一遍。')
    if not 果.上画面: raise SystemExit('一条能上画面的都没有，先别出片。')
    return 果

if __name__ == '__main__':
    问 = argparse.ArgumentParser(description='处理观众留言')
    问.add_argument('留言', nargs='?', default=paths.家 + '/愿望.txt')
    问.add_argument('输出', nargs='?', default=paths.家 + '/挑愿望')
    问.add_argument('--放行', help='默认是留言文件旁边的 放行.txt')
    参 = 问.parse_args(); 跑(参.留言, 参.输出, 参.放行)
