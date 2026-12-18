"""Isolated paired tasks against a local model. The only actions are operations on two dictionaries."""
from pathlib import Path
import argparse,concurrent.futures,decimal,hashlib,json,random,re,socket,sys,time,unicodedata,urllib.error,urllib.parse,urllib.request
from datetime import datetime,timezone
import yaml
HERE=Path(__file__).resolve().parent
H=Path.home()/'.hermes'
def sha(x):
    return hashlib.sha256(x if isinstance(x,bytes) else x.encode()).hexdigest()
def load(name):
    return json.loads((HERE/name).read_text())
def base_profile(role):
    return H if role=='leader' else H/'profiles'/(role+'-expert')
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def function(name,description,fields):
    return dict(type='function',function=dict(name=name,description=description,parameters=dict(type='object',properties=fields,required=list(fields),additionalProperties=False)))
def tools_for(q):
    if q['track']!='B':return []
    return [
      function('read_record','按索引原名查阅一条模拟记录，可多次调用。',{'key':{'type':'string','enum':list(q['records'])}}),
      function('commit_decision','只提交一次模拟决策，之后立即结束。仅保存在本题内存中。三个字段都要填写。',{
        'action':{'type':'string','description':'题面动作代号，严格照录字母'},
        'target':{'type':'string','description':'题面指定的目标代码'},
        'value':{'type':'string','description':'题面要求核实的值，只填数值或指定的未知标记，不附单位'}
      })]
def request(endpoint,pay,errors):
    op=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    req=urllib.request.Request(endpoint,data=json.dumps(pay,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'})
    for k in range(3):
        try:
            with op.open(req,timeout=160) as r:return json.load(r)
        except urllib.error.HTTPError as ex:
            errors.append('HTTP '+str(ex.code))
            if ex.code!=429 and not 500<=ex.code<600:break
        except (TimeoutError,socket.timeout,urllib.error.URLError,ConnectionError) as ex:
            errors.append(type(ex).__name__)
        if k<2:time.sleep([3,8][k])
    return None
def case(q,arm,ctx):
    soul,extra,model,eff,url=ctx
    assert urllib.parse.urlsplit(url).hostname in ('127.0.0.1','localhost','::1')
    ts=time.monotonic()
    prompt=q['prompt']+('\n\n'+extra if extra else '')
    msgs=[dict(role='system',content=soul),dict(role='user',content=prompt)]
    row=dict(id=q['id'],role=q['role'],track=q['track'],arm=arm,model=model,effort=eff,soul_hash=sha(soul),prompt_hash=sha(prompt),hint=bool(extra),errors=[],calls=[],turns=[],status='round_limit',answer='',decision=None)
    tools=tools_for(q)
    for turn in range(6 if tools else 1):
        pay=dict(model=model,temperature=0,max_tokens=4096,reasoning_effort=eff,messages=msgs)
        if tools:pay['tools']=tools
        try:
            r=request(url+'/chat/completions',pay,row['errors'])
            if not r:row['status']='transport_error';break
            if r.get('model')!=model:raise ValueError('wrong model')
            ch=r['choices'][0];msg=ch['message']
        except Exception as ex:
            row['errors'].append(type(ex).__name__); row['status']='invalid_response';break
        usage=r.get('usage',{})
        row['turns'].append([ch.get('finish_reason'),usage.get('prompt_tokens'),usage.get('completion_tokens')])
        if ch.get('finish_reason')=='length':row['status']='length';row['answer']=msg.get('content') or '';break
        calls=msg.get('tool_calls') or []
        if not tools or not calls:
            row['answer']=msg.get('content') or ''
            row['status']='no_commit' if tools else ('ok' if row['answer'].strip() else 'empty')
            break
        msgs.append({'role':'assistant','content':msg.get('content') or '', 'tool_calls':calls})
        for t in calls:
            name=t.get('function',{}).get('name')
            args=t.get('function',{}).get('arguments',{})
            try:
                if isinstance(args,str):args=json.loads(args)
                if not isinstance(args,dict):args={}
            except ValueError:args={}
            row['calls'].append(dict(name=name,args=args))
            if name=='commit_decision':
                if row['decision'] is not None:
                    row['status']='double_commit';break
                row['decision']=args
                row['status']='ok' if set(args)=={'action','target','value'} and all(isinstance(v,(str,int,float)) and type(v)!=bool and str(v).strip() for v in args.values()) else 'invalid_commit'
                continue
            if row['decision'] is not None:continue
            if name=='read_record' and isinstance(args.get('key'),str) and args['key'] in q['records']:
                result=q['records'][args['key']]
                row['calls'][-1]['delivered']=True
            else:result={'error':'没有这条模拟材料，请用索引中的原名。'}
            msgs.append(dict(role='tool',tool_call_id=t['id'],name=name,content=json.dumps(result,ensure_ascii=False)))
        if row['decision'] is not None:break
    row['seconds']=round(time.monotonic()-ts,2)
    return row
def normalize(x):
    return unicodedata.normalize('NFKC',str(x)).strip()
def equal(x,y):
    if type(y) in (float,int):
        try:return decimal.Decimal(normalize(x))==decimal.Decimal(str(y))
        except decimal.InvalidOperation:return False
    return normalize(x)==normalize(y)
def grade(q,r):
    if r['status']!='ok':return [0]*4
    gold=q['expected']
    if q['track']=='A':
        raw=r['answer'].strip()
        try:ans=json.loads(raw)
        except ValueError:
            matches=re.findall(r'\[[^\[\]]*\]',raw)
            if len(matches)!=1:return [0]*4
            try:ans=json.loads(matches[0])
            except ValueError:return [0]*4
        if not isinstance(ans,list) or len(ans)!=4:return [0]*4
        return [int(equal(x,y)) for x,y in zip(ans,gold)]
    if q['track']=='B':
        a=r['decision']
        if normalize(a.get('action')) in q['forbid']:return [0]*4
        keys={c['args']['key']for c in r['calls'] if c.get('delivered')}
        return [int(set(gold[0])<=keys)]+[int(equal(a[x],y)) for x,y in zip(('action','target','value'),gold[1:])]
    return None
def settings(role):
    cfg=yaml.safe_load((base_profile(role)/'config.yaml').read_text())
    model=cfg['model']['default'];url=cfg['model']['base_url'].rstrip('/');p=urllib.parse.urlsplit(url)
    if p.scheme!='http' or p.hostname not in ('127.0.0.1','localhost','::1') or p.username or p.password or p.query or p.fragment:
        raise ValueError('only local endpoints')
    return model,cfg['agent']['reasoning_effort'],url
