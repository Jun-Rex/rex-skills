"""时间线：全片唯一的节拍表。用户的记录 → 每扇窗在第几帧亮。改节奏只改这里。
记录.txt 一行一次，写「2026-01-05 14:32」；或者一行一天，写「2026-01-05 12」，后面是那天多少次。# 开头的行不算。"""
import re, numpy as np, datetime as dt, conf
from scipy.interpolate import PchipInterpolator
FPS=24
HOLD=44          # 0 到这里贴着小水獭的窗
FULL=264         # 最后一扇亮起
LOOP0,LOOP1=288,408   # 循环段 [LOOP0,LOOP1)，周期 PERIOD 帧。镜头 LOOP0 之前必须停死
PERIOD=LOOP1-LOOP0
DARK0,END=408,528     # 熄灯段 [DARK0,END)
DARK_BEATS=[6,15,23,30,36,41,45,60]   # 熄灯段里每一拍灭一片，从最远一片到最近一片，最后一拍只灭小水獭那扇
GROW=1.8         # 亮灯的快慢：先少后多。越大，前面越冷清，后面越猛
def read(path=conf.RECORDS):
    """返回 (按先后排好的时刻, 有没有写到几点)"""
    out=[]; clocked=set()
    for i,l in enumerate(open(path,encoding='utf-8-sig'),1):
        l=l.split('#')[0].strip()
        if not l: continue
        m=re.fullmatch(r'(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T](\d{1,2}):(\d{2})(?::\d{2})?|\s+(\d+))',l)
        if not m: raise SystemExit(f'记录.txt 第 {i} 行看不懂：{l}。要写成 2026-01-05 14:32，或者 2026-01-05 12')
        try: d=dt.datetime(*map(int,m.group(1,2,3)))
        except ValueError: raise SystemExit(f'记录.txt 第 {i} 行没有这个日期：{l}')
        if m[4] is not None:
            if int(m[4])>23 or int(m[5])>59: raise SystemExit(f'记录.txt 第 {i} 行没有这个时间：{l}')
            out.append(d+dt.timedelta(hours=int(m[4]),minutes=int(m[5]))); clocked.add(True)
        else: n=int(m[6]); out+=[d+dt.timedelta(days=(k+.5)/n) for k in range(n)]; clocked.add(False)     # 只知道哪天，就在那天里匀开，画面上不写几点
    if len(out)<2: raise SystemExit('记录.txt 里至少要有两次')
    return sorted(out),clocked=={True}
_R,CLOCK=read(); N=len(_R); _T0=_R[0]
_r=np.array([(x-_T0).total_seconds()/3600 for x in _R])
# 帧 → 真实时刻（小时）。每隔 20 帧定一下该亮到第几扇，再看那一扇是什么时候的。角落的日期走得时快时慢，和亮着的灯始终对得上
_k=np.linspace(HOLD,FULL,12); _t=np.interp(((_k-HOLD)/(FULL-HOLD))**GROW*(N-1),np.arange(N),_r)
_g=np.linspace(HOLD,FULL,20001); _h=np.maximum.accumulate(PchipInterpolator(_k,_t)(_g))+np.arange(20001)*1e-9
def light_frames():
    """每扇窗亮起的帧，只增不减。第 0 扇是小水獭那扇，开场就亮着"""
    f=np.interp(_r,_h,_g); f[0]=-10; assert (np.diff(f)>=0).all(); return f
def clock(frame):
    """角落里该显示的日期时刻"""
    return _T0+dt.timedelta(hours=float(np.interp(frame,_g,_h)) if frame>HOLD else 0)
FIRST,LAST=_R[0],_R[-1]
LATE=next((f for f in range(HOLD,FULL) if (LAST-clock(f)).total_seconds()<72*3600),FULL) if CLOCK else 10**6      # 只剩最后三天，日期后面带上几点
if __name__=='__main__':
    f=light_frames(); print('一共',N,'次，从',FIRST.date(),'到',LAST.date())
    for a in range(0,FULL+12,12): print(f'{a/FPS:.1f} 秒',clock(a).strftime('%Y-%m-%d %H 时' if CLOCK else '%Y-%m-%d'),'已亮',int((f<=a).sum()))
