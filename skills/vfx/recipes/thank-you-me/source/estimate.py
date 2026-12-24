"""python estimate.py 日志1 日志2 —— 照 make.sh 试渲的 16 张，算整条大概要多久。每个进程每一段的头一张要搭场景，不算数。"""
import re, sys
from film import seg
from timing import NF
S = {}
for p in sys.argv[1:]:
    seen = set()
    for f, s in re.findall(r'^帧 (\d+) 搭 .*? 共 ([\d.]+) 秒', open(p, encoding='utf-8').read(), re.M):
        g = seg(int(f) / 24)
        if g in seen: S.setdefault(g, []).append(float(s))
        seen.add(g)
if len(S) < 4: sys.exit('没渲全，算不出来，看日志里的报错')
n = [sum(seg(f / 24) == g for f in range(NF)) for g in range(4)]; a = [sum(S[g]) / len(S[g]) for g in range(4)]
print('四段每张要', '、'.join('%.1f 秒' % x for x in a)); print('两个进程一起渲，整条大约 %.0f 分钟' % (sum(x * y for x, y in zip(n, a)) / 2 / 60))
