"""东西放哪。用户的文字、中间文件、成片都在 ~/愿望灯，工具、字体、手的模型在 ~/.lantern-tools，源码文件夹里什么都不写。"""
import json, os, sys
这 = os.path.dirname(os.path.abspath(__file__))
家 = os.environ.get('LANTERN_DIR', os.path.expanduser('~/愿望灯')); 工具 = os.environ.get('LANTERN_TOOLS', os.path.expanduser('~/.lantern-tools'))
小样 = bool(os.environ.get('QUICK'))
字体夹, 手夹 = 工具 + '/字体', 工具 + '/手'
工作 = 家 + '/工作'; 出夹 = 家 + ('/小样' if 小样 else '/成品'); 山谷 = 工作 + '/山谷'; 设置文件 = 家 + '/设置.json'
名单 = 家 + '/挑愿望/上画面.json'            # 挑好的愿望，第二段默认用它
for p in (工作, 出夹): os.makedirs(p, exist_ok=True)
if 这 not in sys.path: sys.path.insert(0, 这)
def 设置():
    with open(设置文件, encoding='utf-8-sig') as f: return json.load(f)
def 整存(路, 写):
    """先写到旁边，写完再改名。写到一半断了，不会留下半个文件"""
    a, b = os.path.splitext(路); 写(a + '.tmp' + b); os.replace(a + '.tmp' + b, 路)
