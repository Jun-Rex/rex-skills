"""Post hoc sensitivity only. Normalize answer containers, never replace a wrong value."""
import re,json
from runner import equal
def values(answer):
    s=answer.strip()
    # Final answer when explicitly marked as a correction. In other cases two answers remain ambiguous.
    if '修正：' in s:s=s.rsplit('修正：',1)[1].strip()
    s=re.sub('^```(?:json)?\\s*|\\s*```$','',s)
    try:a=json.loads(s)
    except ValueError:return None
    if not isinstance(a,list):return None
    if len(a)==1 and isinstance(a[0],dict) and len(a[0])==4:a=list(a[0].values())
    if len(a)==3 and isinstance(a[1],str) and re.fullmatch('[甲乙丙丁戊]{2}',a[1]):a=[a[0],*a[1],a[2]]
    if len(a)!=4:return None
    out=[]
    for v in a:
        if isinstance(v,dict):
            if len(v)==1:v=next(iter(v.values()))
            else:v=next((v[name] for name in ('value','上限','数值') if name in v),None)
        if isinstance(v,list) and len(v) in [1,2]:v=v[-1]
        out.append(v)
    return out
def semantic(t,resp):
    val=values(resp['answer'])
    if val is None:return [0]*4
    return [int(equal(a,b))for a,b in zip(val,t['expected'])]
def flat(resp):
    try:arr=json.loads(resp['answer'])
    except ValueError:return False
    return isinstance(arr,list)and len(arr)==4 and all(type(v)in (str,int,float)for v in arr)
