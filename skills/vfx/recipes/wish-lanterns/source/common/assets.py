"""取手写字体和手的骨架模型，都从 npm 官方源下载，写死版本。字体是 SIL OFL 1.1，手是 WebXR 的 generic-hand，MIT。
字体在包里切成了很多小片，这里拼成整的 ttf，画字时直接用。"""
import glob, os, shutil, tarfile, tempfile, urllib.request
from fontTools.ttLib import TTFont
from fontTools import merge
import paths

包 = {  # 文件名: (npm 包, 版本, 包里哪些分片)
    'MaShanZheng': ('@fontsource/ma-shan-zheng', '5.3.2', 'files/*-400-normal.woff2'),
    'LongCang':    ('@fontsource/long-cang', '5.3.1', 'files/*-400-normal.woff2'),
    'ZhiMangXing': ('@fontsource/zhi-mang-xing', '5.3.1', 'files/*-400-normal.woff2'),
    'Yozai':       ('@chinese-fonts/yozai', '3.0.0', 'dist/Yozai-Regular/*.woff2'),
    'Xiaolai':     ('@chinese-fonts/xiaolai', '3.0.0', 'dist/Xiaolai/*.woff2'),
    'WenKai':      ('@chinese-fonts/lxgwwenkai', '3.0.0', 'dist/LXGWWenKai-Regular/*.woff2'),
}

def 拿(名, 版, 去):
    f = os.path.join(去, '包.tgz')
    with urllib.request.urlopen(f'https://registry.npmjs.org/{名}/-/{名.split("/")[1]}-{版}.tgz', timeout=120) as r, open(f, 'wb') as w: shutil.copyfileobj(r, w)
    with tarfile.open(f) as t: t.extractall(去, filter='data')
    return os.path.join(去, 'package')

def 拼(分片, 出):
    净 = []
    d = tempfile.mkdtemp()
    for i, p in enumerate(sorted(分片)):
        f = TTFont(p); f.flavor = None
        for t in ('GSUB', 'GPOS', 'GDEF', 'vhea', 'vmtx', 'VORG', 'BASE', 'DSIG', 'meta', 'STAT', 'fpgm', 'prep', 'cvt ', 'gasp', 'hdmx', 'VDMX', 'LTSH', 'kern'):
            if t in f: del f[t]
        if 'glyf' in f:
            for g in f['glyf'].glyphs.values():
                g.expand(f['glyf'])
                if hasattr(g, 'program'): g.program.fromBytecode(b'')
        q = os.path.join(d, f'{i}.ttf'); f.save(q); 净.append(q)
    m = merge.Merger().merge(净); paths.整存(出, m.save); shutil.rmtree(d)
    return len(m.getBestCmap())

if __name__ == '__main__':
    os.makedirs(paths.字体夹, exist_ok=True); os.makedirs(paths.手夹, exist_ok=True)
    for 名, (p, v, 样) in 包.items():
        出 = os.path.join(paths.字体夹, 名 + '.ttf')
        if os.path.exists(出): continue
        with tempfile.TemporaryDirectory() as t:
            片 = glob.glob(os.path.join(拿(p, v, t), 样))
            print('字体', 名, len(片), '片', 拼(片, 出), '字', flush=True)
    if not all(os.path.exists(f'{paths.手夹}/{s}.glb') for s in ('left', 'right')):
        with tempfile.TemporaryDirectory() as t:
            print('手的模型，包有一百兆，等一会儿', flush=True); r = 拿('@webxr-input-profiles/assets', '1.0.20', t)
            for s in ('left', 'right'): paths.整存(f'{paths.手夹}/{s}.glb', lambda q: shutil.copy(f'{r}/dist/profiles/generic-hand/{s}.glb', q))
    print('字体和手都齐了')
