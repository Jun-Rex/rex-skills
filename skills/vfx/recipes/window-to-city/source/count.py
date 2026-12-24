#!/usr/bin/env python3
"""数你和 AI 聊过多少次，写成 记录.txt。只取每次对话开始的时间，不抄内容，不联网。
用法：python3 count.py claude-code            这台电脑上 Claude Code 留着的对话
      python3 count.py codex                  这台电脑上 Codex 留着的对话
      python3 count.py export 导出的文件夹      ChatGPT 或 Claude 网页版导出的压缩包，解开以后的文件夹
后面都可以再加：--from 2026-01-01  --to 2026-02-01  --each 10（每 10 次算一扇窗）  --folder 对话放在别处时的文件夹  --out 写到哪"""
import argparse, datetime as dt, glob, json, os
q=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); q.add_argument('what',choices=['claude-code','codex','export']); q.add_argument('path',nargs='?')
q.add_argument('--from',dest='a'); q.add_argument('--to',dest='b'); q.add_argument('--each',type=int,default=1); q.add_argument('--folder'); q.add_argument('--out',default=os.path.expanduser('~/一扇窗到一座城/记录.txt')); A=q.parse_args()
def local(x):
    """时间换成这台电脑所在时区的"""
    t=dt.datetime.fromtimestamp(x) if isinstance(x,(int,float)) else dt.datetime.fromisoformat(str(x).replace('Z','+00:00'))
    return t.astimezone().replace(tzinfo=None) if t.tzinfo else t
def first(p):
    """一个对话文件里最早写着的时间"""
    with open(p,encoding='utf-8',errors='replace') as f:
        for l in f:
            try: t=json.loads(l).get('timestamp')
            except (ValueError,AttributeError): continue
            if t: return local(t)
T=[]
if A.what=='export':
    if not A.path: q.error('后面要写导出的文件夹')
    for p in glob.glob(os.path.join(glob.escape(A.path),'**','conversations*.json'),recursive=True):
        for c in json.load(open(p,encoding='utf-8')):
            t=c.get('create_time') or c.get('created_at')
            if t: T.append(local(t))
else:
    d=A.folder or os.path.expanduser('~/.claude/projects' if A.what=='claude-code' else '~/.codex/sessions')
    T=[t for t in map(first,glob.glob(os.path.join(glob.escape(d),'*/*.jsonl' if A.what=='claude-code' else '**/*.jsonl'),recursive=True)) if t]
day=dt.date.fromisoformat; T=sorted(t for t in T if (not A.a or t.date()>=day(A.a)) and (not A.b or t.date()<=day(A.b)))
if len(T)<2: raise SystemExit('没数到。看看文件夹对不对，或者改用手填')
K=T[A.each-1::A.each]; os.makedirs(os.path.dirname(os.path.abspath(A.out)),exist_ok=True)
if os.path.exists(A.out): os.replace(A.out,A.out+'.上一份')
open(A.out,'w',encoding='utf-8').write('\n'.join(t.strftime('%Y-%m-%d %H:%M') for t in K)+'\n')
print(f'数到 {len(T)} 次，从 {T[0].date()} 到 {T[-1].date()}，写了 {len(K)} 行：{A.out}')
