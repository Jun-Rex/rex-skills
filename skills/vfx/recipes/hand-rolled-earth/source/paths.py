# 所有路径和用户能改的颜色，只在这里。
# EARTH_TOOLS 放工具、下载的地图和整理好的底图，做几条都共用。EARTH_OUT 是这一条片子的文件夹。
import os,json
S=os.path.abspath(os.path.expanduser(os.environ.get('EARTH_TOOLS') or '~/.hand-rolled-earth')).rstrip('/')+'/'
OUT=os.path.abspath(os.path.expanduser(os.environ.get('EARTH_OUT') or '~/手搓地球/原样')).rstrip('/')+'/'
SRC=os.path.dirname(os.path.abspath(__file__))+'/'
BK=S+'bake/';GLOBE=S+'bin/globe'          # 整理好的底图、编译好的渲染器
D0=OUT+'工作/';DONE=OUT+'成品/';CHK=OUT+'检查/'
def _look():
    for p in(OUT+'设置.json',SRC+'settings.json'):   # 每条片子用自己文件夹里那份，中途改了源码里的也不会混
        if os.path.exists(p):return json.load(open(p,encoding='utf-8'))
    return {}
LOOK=_look()
def my(name,d):
    """设置里写了颜色（#RRGGBB）就换成线性颜色，空着就用原来的 d"""
    v=str(LOOK.get(name) or '').strip().lstrip('#')
    if not v:return d
    if len(v)!=6 or any(c not in '0123456789abcdefABCDEF' for c in v):raise SystemExit('settings.json 里「%s」要写成 #RRGGBB，现在是 %s'%(name,v))
    c=[int(v[i:i+2],16)/255 for i in(0,2,4)];return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c)
