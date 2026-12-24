# 全片时间表和用户的设置。所有帧号、剪辑点都只在这里定。24 帧每秒
import os,json
库=os.path.join(os.environ.get('COFFEE_TOOLS',os.path.expanduser('~/.coffee-tools')),'data')    # 换字也不用重做的东西：咖啡的形状、房间的光、数字
工=os.environ.get('WORK',os.path.expanduser('~/咖啡落地之前/工作'))                                # 这一条自己的帧和临时文件
设=json.load(open(os.environ.get('SETTINGS',os.path.join(os.path.dirname(os.path.abspath(__file__)),'settings.json')),encoding='utf-8'))
FPS=24
段=[('碰倒',42),('循环',108),('铺满',138),('落地',96)]        # 名字, 帧数；整段依次相接，共 384 帧 16.0 秒
停住帧=23                                                       # 「碰倒」段第 23 帧（从 0 数）起咖啡完全不动
答=设['屏幕上的答案']
词元=[s+('\n' if j==len(l)-1 and i<len(答)-1 else '') for i,l in enumerate(答) for j,s in enumerate(l)]    # 屏幕上一小块一小块蹦出来的字
行列=[(i,j,len(l)) for i,l in enumerate(答) for j in range(len(l))]                                         # 每一块在第几行、第几个、这行一共几个
步=5.1 if len(词元)==23 else 112.2/max(len(词元)-1,1)            # 不管几块，都在同一段时间里蹦完
蹦字帧=[5+round(步*i) for i in range(len(词元))]                 # 「铺满」段里每一块出现的帧
满=138/24                                                        # 铺满时的计算流时刻（秒）
def 咖啡时刻(段名,k):
    if 段名=='碰倒': return min(k-停住帧,0)/FPS
    if 段名=='落地': return .015*(k/10)**3 if k<=10 else min(.015+(k-10)/FPS,落定)
    return 0.
落定=.015+30/FPS                                                  # 落地段第 40 帧以后水面不再动
def 流时刻(段名,k):
    if 段名=='铺满': return k/FPS
    if 段名=='落地': return 满*(1-min(k/11,1)**1.5)               # 11 帧收回屏幕
    return 0.
def 曝光(段名,k):
    x=min(流时刻(段名,k)/3,1); return .4-.35*x*x*(3-2*x)
