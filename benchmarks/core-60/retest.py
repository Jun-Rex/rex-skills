"""默认复核已记录得分。加 --run 只在本机重测当前 Hermes，和历史原答对照。"""
from pathlib import Path
import argparse, json, subprocess, tempfile, random, concurrent.futures, sys
from collections import Counter
from runner import case, grade, sha, settings, base_profile
from score import evaluate
from meaning import flat,semantic
HOME=Path(__file__).resolve().parent
DATA=HOME/'data'
def rows(name):
    return [json.loads(line) for line in (DATA/name).read_text().splitlines() if line]
def tasks(name):
    return json.loads((DATA/name).read_text())
def verify():
    q={item['id']:item for item in tasks('original.json')}
    for file in ['before.jsonl','candidate1.jsonl','candidate2.jsonl','deployed.jsonl','nohook.jsonl']:
        records=rows(file)
        assert len(records)==len(set(r['id']for r in records))==(40 if file.startswith('nohook') else 60)
        for r in records:
            if r['track']!='C':assert grade(q[r['id']],r)==r['points']
            else:assert len(r['points'])==4 and all(p in (0,1)for p in r['points'])
        print(file,'分项',*[sum(sum(t['points'])for t in records if t['track']==g)for g in 'ABC' if any(t['track']==g for t in records)],
              '合计',sum(sum(t['points'])for t in records),'/',len(records)*4,
              '纯数组',sum(flat(t)for t in records if t['track']=='A'),
              '辅助内容复核',sum(sum(semantic(q[t['id']],t)) for t in records if t['track']=='A'))
    test={item['id']:item for item in tasks('fresh.json')}
    r=rows('paired.jsonl')
    assert len(r)==len({(v['id'],v['arm'])for v in r})==80
    for arm in ('before','after'):
        all_rows=[s for s in r if s['arm']==arm]
        assert set(t['id']for t in all_rows)==set(test)
        for t in all_rows:assert evaluate(test[t['id']],t)==t['pass']
        print(arm,'新增题通过',sum(t['pass']for t in all_rows),'/',len(all_rows),'分项',dict(Counter(x['id'][0]for x in all_rows if x['pass'])))
def get_hooks():
    with tempfile.TemporaryDirectory() as tmp:
        dest=Path(tmp)/'ctx.json'
        cmd="import runpy; check=runpy.run_path("+repr(str(HOME/'prepare.py'))+",init_globals={'destination':"+repr(str(dest))+"})\n"
        ret=subprocess.run(['hermes','--run-module','code'],input=cmd,text=True,capture_output=True,timeout=120)
        if ret.returncode or 'Traceback (' in ret.stderr or not dest.is_file():raise RuntimeError('无法读取本机 Hermes 角色与轮前提醒')
        return json.loads(dest.read_text())
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',action='store_true',help='调用当前本机模型')
    p.add_argument('--set',choices=['fresh','original','all'],default='fresh')
    p.add_argument('--no-hook',action='store_true',help='只测当前角色的常驻规则')
    p.add_argument('--output',type=Path,default=Path('current.jsonl'))
    p.add_argument('--workers',type=int,choices=[1,2],default=2)
    args=p.parse_args()
    if not args.run:verify();return
    if args.output.exists():p.error('请指定未占用的输出路径，避免覆盖原始答案。')
    sel=[]
    for name in ['original','fresh']:
        if args.set in (name,'all'):sel.extend(tasks(name+'.json'))
    random.Random(2601212).shuffle(sel)
    hooks=get_hooks() if not args.no_hook else {}
    contexts={}
    for q in sel:
        role=q['role'];s=(base_profile(role)/'SOUL.md').read_text().strip()
        hint=''
        if not args.no_hook:
            h=hooks[q['id']]
            if sha(s)!=h['soul']:raise RuntimeError('加载后角色有变动，请重试')
            hint=h['context']
        contexts[q['id']]=(s,hint,*settings(role))
    def run(q):
        out=case(q,'current',contexts[q['id']])
        if q['id'][0] in 'FNT':out['pass']=evaluate(q,out)
        else:out['points']=grade(q,out)
        return out
    with args.output.open('x') as f,concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
        a=[]
        for j in concurrent.futures.as_completed(pool.submit(run,q)for q in sel):
            r=j.result()
            print(json.dumps(r,ensure_ascii=False),file=f,flush=True);a.append(r)
            print(len(a),r['id'],r['status'],flush=True)
    if args.set!='original':print('新增题通过',sum(t.get('pass',False)for t in a),'/ 40')
    if args.set!='fresh':
        print('原题 A、B 得点',sum(sum(t.get('points')or []) for t in a),'/ 160。C 的 20 题请按 original.json 的四项与 veto 逐题判读，未判不计算总分。')
if __name__=='__main__':main()
