"""取思源黑体（SIL OFL 1.1，可以免费商用），转成 ttf 放进工具文件夹的 font/。已经有了就跳过。
    python get_fonts.py
nsc-900 是画面上的字，nsc-500 是声音检查图上的标注。版本和校验码写死，取到的不对就停。"""
import base64, hashlib, io, os, sys, tarfile, urllib.request
from place import TOOLS as ROOT
URL = 'https://registry.npmjs.org/@fontsource/noto-sans-sc/-/noto-sans-sc-5.3.2.tgz'
SHA512 = 'xtDKISO6CeW/gY7TlhAl6DGonszf4cxSqUyqeEOev+JjnKyJBVvnGq9ldXCyypcO3np86qI48Y8EYSwQ++sj2w=='
D = os.path.join(ROOT, 'font'); WEIGHTS = (500, 900)

def main():
    todo = [w for w in WEIGHTS if not os.path.exists(f'{D}/nsc-{w}.ttf')]
    if not todo: print('字体已经有了', D); return
    from fontTools.ttLib import TTFont
    os.makedirs(D, exist_ok=True); print('取字体，约 70 MB', URL, flush=True)
    b = urllib.request.urlopen(URL, timeout=300).read()
    if base64.b64encode(hashlib.sha512(b).digest()).decode() != SHA512: sys.exit('字体包校验不对，没有用它')
    with tarfile.open(fileobj=io.BytesIO(b)) as t:
        open(f'{D}/OFL.txt', 'wb').write(t.extractfile('package/LICENSE').read())
        for w in todo:
            f = TTFont(io.BytesIO(t.extractfile(f'package/files/noto-sans-sc-chinese-simplified-{w}-normal.woff2').read()), recalcTimestamp=False)
            f.flavor = None; f.save(f'{D}/_{w}.ttf'); os.replace(f'{D}/_{w}.ttf', f'{D}/nsc-{w}.ttf')
    print('字体放好了', D)

if __name__ == '__main__': main()
