"""这一次做哪条片子：文件放哪、画多大、用户的字和记录。render.py 用环境变量告诉其他脚本。"""
import os, json, hashlib, glob
HERE=os.path.dirname(os.path.abspath(__file__))
TOOLS=os.environ.get('CITY_TOOLS',os.path.expanduser('~/.city-tools')); ME=os.environ.get('CITY_DIR',os.path.expanduser('~/一扇窗到一座城')); QUICK=bool(os.environ.get('QUICK'))
W,SPP,STEP=(640,4,2) if QUICK else (1920,14,1); H=W*9//16
RECORDS=os.path.join(ME,'记录.txt'); SETTINGS=os.path.join(ME,'设置.json')
OUT=os.path.join(ME,'小样' if QUICK else '成品'); WORK=os.path.join(ME,'工作')
def settings(): return json.load(open(SETTINGS,encoding='utf-8-sig'))
def stamp():
    """画面由哪些东西决定：记录、源码、尺寸。变了就换一个文件夹渲，旧图混不进来。字和声音是后加的，不算"""
    h=hashlib.md5(f'{W} {SPP}'.encode()); skip={'conf.py','caption.py','export.py','sound.py','count.py','render.py'}
    for p in [RECORDS]+sorted(glob.glob(HERE+'/*.py')+glob.glob(HERE+'/*/*.py')+glob.glob(HERE+'/*/*.cpp')):
        if os.path.basename(p) not in skip: h.update(open(p,'rb').read())
    return h.hexdigest()[:8]
FRAMES=os.path.join(WORK,('小样帧_' if QUICK else '帧_')+stamp()) if os.path.exists(RECORDS) else None
def save(path,write):
    """先写到旁边，写完再改名。写到一半断电，不会留下半个文件"""
    a,b=os.path.splitext(path); t=a+'.tmp'+b; os.makedirs(os.path.dirname(path),exist_ok=True); write(t); os.replace(t,path)
