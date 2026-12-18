"""Fetch normalized SOUL hashes and public test-time hook fragments. Do not copy history or memory."""
from pathlib import Path
import json,hashlib,yaml
from agent.subagents.routes import delegated_profile_scope
from hermes_cli.plugins import discover_plugins,invoke_hook
from agent.prompt_builder import load_soul_md
from agent.turn_context import compose_user_api_content
base=Path.home()/'.hermes'
here=Path(__file__).resolve().parent
suite=json.loads((here/'data/original.json').read_text())+json.loads((here/'data/fresh.json').read_text())
out={}
for role in sorted(set(q['role'] for q in suite)):
    home=base if role=='leader' else base/'profiles'/(role+'-expert')
    cfg=yaml.safe_load((home/'config.yaml').read_text())
    model=cfg['model']['default']
    with delegated_profile_scope(home):
        discover_plugins()
        a=load_soul_md(context_length=cfg['model']['context_length'],home_override=home)
        assert a==(home/'SOUL.md').read_text().strip()
        for q in [x for x in suite if x['role']==role]:
            msgs=[{'role':'user','content':q['prompt']}]
            res=invoke_hook('pre_llm_call',session_id='isolated-dry-run',task_id='qa',turn_id=q['id'],user_message=q['prompt'],conversation_history=msgs,is_first_turn=True,model=model,platform='cli' if role=='leader' else 'subagent',parent_session_id='',sender_id='')
            contexts=[d['context'] for d in res if isinstance(d,dict) and d.get('context') and d['context'].startswith(('【本轮核对','【可复用的方法'))]
            ctx='\n'.join(contexts)
            wired=compose_user_api_content(q['prompt'],'',ctx) or q['prompt']
            assert wired==q['prompt']+('\n\n'+ctx if ctx else '')
            out[q['id']]={'soul':hashlib.sha256(a.encode()).hexdigest(),'context':ctx}
assert len(out)==len(suite)
Path(destination).write_text(json.dumps(out,ensure_ascii=False))
