# 从 render.log 里读那几张样张用了多久，算整条大概多久。render.sh 的 TIME=1 会调它
import re,sys
t=sys.stdin.read();one=lambda p:[float(x) for x in re.findall(p,t)]
globe={int(a):float(b) for a,b in re.findall(r'球/f(\d+)\.npy (\d+\.?\d*)s',t)}
hand,room,front,sky=(one(p) for p in(r'(?m)^手 \d+ ([\d.]+)',r'(?m)^屋 \d+ ([\d.]+)s',r'(?m)^前 \d+ ([\d.]+)s',r'(?m)^天 \d+ ([\d.]+)s'))
if len(globe)<3 or not(hand and room and front and sky):sys.exit('没量全，看 工作/render.log 里哪一步没成')
s=globe[100]*248+(globe[220]+globe[340])/2*220+hand[-1]*249+room[-1]*252+front[-1]*84+sky[-1]*84
print('光渲染大约 %.1f 小时。合成、声音、导出、检查另算，留半小时到一小时。'%(s/3600))
print('四张样张的时间：地球 %.0f 秒，双手 %.0f 秒，窗里 %.0f 秒，天上的手 %.0f 秒'%(globe[100],hand[-1],room[-1],sky[-1]))
