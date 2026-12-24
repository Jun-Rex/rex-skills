"""能换的东西都从这里读：设置和 365 天的表。环境变量 FILM_DIR 那个文件夹里有就用那里的，没有就用源码自带的。
python config.py 打印一串指纹，会影响画面的文件一改它就变，make.sh 靠它发现旧图过期了。"""
import glob, hashlib, json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))


def find(name):
    p = os.path.join(os.environ.get('FILM_DIR', ''), name)
    return p if os.environ.get('FILM_DIR') and os.path.isfile(p) else os.path.join(HERE, name)


SET = json.load(open(os.path.join(HERE, 'settings.json'), encoding='utf-8')); SET.update(json.load(open(find('settings.json'), encoding='utf-8-sig')))
for _k in ('帽子', '大衣', '围巾'): assert re.fullmatch('#[0-9A-Fa-f]{6}', SET[_k]), f'settings.json 里「{_k}」要写成 #E2B04A 这样的颜色，现在是 {SET[_k]}'
for _k in ('片名', '结尾的字', '门上的字'): assert SET[_k].strip(), f'settings.json 里「{_k}」不能空着'
TITLE = re.sub(r'[\\/:*?"<>|\s]+', '_', SET['片名'].strip()); WORDS = SET['结尾的字'].strip(); DOOR = SET['门上的字'].strip()
DAYS = find('days.csv'); FONT = os.path.join(os.environ.get('THANKYOU_TOOLS') or os.path.expanduser('~/.thank-you-me-tools'), 'LXGWWenKaiTC-Bold.ttf')

if __name__ == '__main__':
    h = hashlib.sha256(json.dumps([DOOR, SET['帽子'], SET['大衣'], SET['围巾']]).encode())
    for f in sorted(glob.glob(HERE + '/*.py')) + [HERE + '/faces.json', DAYS]:
        if os.path.basename(f) not in ('config.py', 'post.py', 'sound.py', 'check_days.py', 'estimate.py'): h.update(open(f, 'rb').read())
    print(h.hexdigest()[:16])
