"""看一句回答在词表里会被切成哪几块，再说这条片子放不放得下。用法：bash make.sh words "不会的。你还有时间。"
不带句子就核对设置里的回答，对不上会停下来。"""
import json,os,sys
from tokenizers import Tokenizer
t=Tokenizer.from_file(os.environ['BW_HOME']+'/data/tokenizer.json')
def 切(s): return [t.decode([i]) for i in t.encode(s,add_special_tokens=False).ids]
if len(sys.argv)>1:
    for s in sys.argv[1:]:
        b=切(s);行=len(b)==7 and b[2]==b[6]=='。' and all(1<=len(b[i])<=2 for i in(0,1,3,4,5)) and len(''.join(b))<=10
        print('能用' if 行 else '不能用','｜'.join(b),'　填到「回答」里：'+json.dumps(b,ensure_ascii=False) if 行 else f'　现在是 {len(b)} 块，要正好七块：两块字、句号、三块字、句号')
else:
    import timeline as T
    b=切(''.join(T.回答块))
    if tuple(b)!=T.回答块: sys.exit(f"设置里的回答是 {'｜'.join(T.回答块)}，词表真正的切法是 {'｜'.join(b)}。换一句，用 bash make.sh words \"句子\" 先试")
