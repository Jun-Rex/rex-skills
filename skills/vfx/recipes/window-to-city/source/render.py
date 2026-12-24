#!/usr/bin/env python3
"""一条命令从记录到成片：python3 render.py [文件夹]
文件夹里要有 记录.txt 和 设置.json，不写就用 ~/一扇窗到一座城。前面加 QUICK=1 先出小样，加 MEASURE=1 只渲六张估时间。
断了再跑同一条命令，渲好的图会跳过。只改了设置里的字，也是跑同一条，只重新合字，不重新渲。"""
import json, os, subprocess, sys, time
H=os.path.dirname(os.path.abspath(__file__))
ME=os.path.abspath(os.path.expanduser(sys.argv[1] if len(sys.argv)>1 else '~/一扇窗到一座城')); TOOLS=os.environ.get('CITY_TOOLS',os.path.expanduser('~/.city-tools'))
def log(*a): print(time.strftime('%H:%M:%S'),*a,flush=True)
def stop(s): log(s); sys.exit(1)
for n in ('记录.txt','设置.json'):
    if not os.path.exists(f'{ME}/{n}'): stop(f'{ME} 里没有 {n}，照 RECIPE.md 第 2 步准备')
try: S=json.load(open(f'{ME}/设置.json',encoding='utf-8-sig'))
except ValueError as e: stop(f'设置.json 写得不对，多半是少了引号或逗号：{e}')
for k in ('大字','第二行'):
    if not str(S.get(k,'')).strip(): stop(f'设置.json 里「{k}」是空的')
os.environ.update(CITY_DIR=ME,CITY_TOOLS=TOOLS,PYTHONDONTWRITEBYTECODE='1',NUMBA_CACHE_DIR=TOOLS+'/numba'); PY=TOOLS+'/py/bin/python'
if not os.path.exists(TOOLS+'/libcity.so'): log('第一次用，先装工具，要几分钟到十几分钟，这会儿没有新图是正常的')
if subprocess.run(['bash',H+'/setup.sh']).returncode: stop('工具没装好，原因在上面几行')
def step(what,*c):
    log(what); return subprocess.run([PY,*c]).returncode==0
if not step('看记录','%s/timeline.py'%H): stop('记录不对，原因在上面一行')
if not step('造城，数一遍窗。第一次还要捏小水獭和人，要多等几分钟',H+'/assemble.py','check'): stop('数窗没过，原因在上面几行')
if os.environ.get('MEASURE'): sys.exit(0 if step('渲六张正片大小的，量一量要多久',H+'/assemble.py','time') else 1)
for i in range(3):
    if step('开始渲' if i==0 else f'断了，第 {i+1} 次接着渲',H+'/assemble.py','render'): break
    time.sleep(3)
else: stop('渲了三次都没渲完，原因在上面几行')
if not step('检查、配音、合字、导出',H+'/export.py'): stop('导出没成，原因在上面几行')
log('检查完，都在',ME+('/小样' if os.environ.get('QUICK') else '/成品'))
