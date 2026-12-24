"""东西放在哪，和用户能改的字、照片。
ROCKET_TOOLS 放工具、字体、算好的烟，做几条都共用，默认 ~/.pc-to-rocket。
ROCKET_ROOT 是这一条片子的文件夹，默认 ~/电脑拼成火箭/原样。"""
import json, os
_p = lambda k, d: os.path.abspath(os.path.expanduser(os.environ.get(k) or d))
TOOLS = _p('ROCKET_TOOLS', '~/.pc-to-rocket')
HOME = _p('ROCKET_ROOT', '~/电脑拼成火箭/原样')
ROOT = HOME + '/工作'
HERE = os.path.dirname(os.path.abspath(__file__))


def _settings():
    for p in (HOME + '/设置.json', HERE + '/settings.json'):      # 每条片子用自己文件夹里那份，中途改了源码里的也不会混
        if os.path.exists(p):
            with open(p, encoding='utf-8') as f: return json.load(f)
    return {}


SET = _settings()
