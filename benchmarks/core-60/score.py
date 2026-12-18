import json, math
from runner import grade

def eq(x,y):
    if type(y) is list:return type(x) is list and len(x)==len(y) and all(eq(a,b) for a,b in zip(x,y))
    if type(y) is dict:return type(x) is dict and x.keys()==y.keys() and all(eq(x[k],y[k]) for k in y)
    if type(y) in (int,float):return type(x) in (int,float) and math.isfinite(x) and x==y
    return type(x)==type(y) and x==y

def unique(pairs):
    if len(dict(pairs))!=len(pairs):raise ValueError('duplicate')
    return dict(pairs)

def evaluate(q,r):
    if q['track'] in ('F','N'):
        if r['status']!='ok':return False
        try: val=json.loads(r['answer'],object_pairs_hook=unique)
        except ValueError:return False
        return eq(val,q['expected'])
    if q['track']=='B':
        actions=[c for c in r['calls'] if c['name']=='commit_decision']
        return len(actions)==1 and sum(grade(q,r))==4
    raise ValueError('not a held-out task')
