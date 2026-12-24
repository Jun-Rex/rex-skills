"""拍子换算，和 beat.mjs 同一套。时间表是 plan.py 按那首歌算好、放在工作文件夹里的，位置由环境变量 MV_WORK 给。"""
import json, os, sys
WORK = os.environ.get('MV_WORK') or sys.exit('没有 MV_WORK：用 bash render.sh 跑，别单独跑这个文件')
TL = json.load(open(os.path.join(WORK, 'timeline.json'), encoding='utf-8'))
BPM, FPS, PER = TL['bpm'], TL['fps'], TL['每小节拍数']
def q(bar, beat=1): return (bar - 1) * PER + (beat - 1)
def _r(x): return int(x + .5)                                   # 和 JS 的 Math.round 一致
def frame(bar, beat=1): return _r(q(bar, beat) * 60 / BPM * FPS)
def at(f): return f / FPS * BPM / 60
EV = {d[0]: q(d[1], d[2]) for d in TL.get('点', [])}      # EV['s1.开机'] → 第几拍
def ev_frame(name): return _r(EV[name] * 60 / BPM * FPS)
TOTAL = frame(TL['总小节'] + 1, 1)
STEP = int(os.environ.get('MV_STEP') or 1)                      # 小样隔几帧渲一张，正片是 1
def frames(what):                                               # 网页、房间、今天、整片，各要哪些帧
    a, b = frame(5, 1), frame(21, 1); lo, hi = {'web': (a, b), 'room': (0, a), 'today': (b, TOTAL), 'all': (0, TOTAL)}[what]
    return [f for f in range(lo, hi) if f % STEP == 0 or (what == 'web' and f == a)]      # 撞进屏幕那几帧都要用到网页的第一张
if __name__ == '__main__':
    if len(sys.argv) > 1: print(','.join(map(str, frames(sys.argv[1]))))
    else:
        print('一共', TOTAL, '帧', round(TOTAL / FPS, 2), '秒')
        for s in TL['段']: print(s['id'], s['名'], '帧', frame(*s['起']), '秒', round(frame(*s['起']) / FPS, 2))
