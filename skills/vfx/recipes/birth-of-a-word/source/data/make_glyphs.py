"""把词表里 151,643 个候选逐个画成字模。小字模全都有，大字模给镜头前认得清的那批。
用法：python make_glyphs.py tokenizer.json 字体目录 输出目录"""
import sys, json, os, numpy as np, re
from multiprocessing import Pool
from PIL import Image,ImageDraw,ImageFont
from fontTools.ttLib import TTFont
from scipy import ndimage as ndi
TOKJ,FD,OUT=sys.argv[1:4]; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.dirname(HERE)); import timeline as TL
FONTS=['ChironGoRoundTC700','Nunito900','NotoSans800','NotoSansKR800','MPLUSRounded1c800','NotoSansArabic700','NotoSansHebrew800','NotoSansThai700','NotoSansMath','NotoSansSymbols2','NotoSansSC900']
CM=[set(TTFont(f'{FD}/{f}.ttf',lazy=True).getBestCmap()) for f in FONTS]; _c={}
def font(i,s):
    if (i,s) not in _c:_c[i,s]=ImageFont.truetype(f'{FD}/{FONTS[i]}.ttf',s)
    return _c[i,s]
def label(s):
    k=s.strip()
    if '\ufffd' in s: return '··'   # 半个字的碎块，本来就认不出
    if not k: return '␣' if s.strip('\n') else '↵'
    return k if len(k)<=12 else k[:11]+'…'
def draw(s,W,H):
    """字尽量填满 W×H，返回覆盖率 0..1"""
    s=label(s); cs=[ord(c) for c in s]; fi=next((i for i,m in enumerate(CM) if all(c in m for c in cs)),0)
    f=font(fi,100); b=f.getbbox(s); w,h=max(1,b[2]-b[0]),max(1,b[3]-b[1])
    han=bool(re.search(r'[\u3040-\u9fff]',s)); punct=len(s)==1 and not s.isalnum() and not han
    k=min(W*.92/w,H*(.92 if han else .74)/max(h,46 if not han else 1)); 
    if punct: k=min(k,H*.0100)
    sz=int(min(max(6,100*k),H*1.3)); f=font(fi,sz); b=f.getbbox(s); im=Image.new('L',(W,H)); d=ImageDraw.Draw(im); d.text(((W-(b[2]-b[0]))/2-b[0],(H-(b[3]-b[1]))/2-b[1]),s,font=f,fill=255); return np.asarray(im,np.float32)/255
def safe(s,W,H):
    try: return draw(s,W,H)
    except OSError: return draw('\ufffd',W,H)   # 个别字体画不出的怪符号
def lo(a):
    i0,ss=a; r=np.zeros((len(ss),32,64),np.uint8)
    for i,s in enumerate(ss): r[i]=(safe(s,192,96).reshape(32,3,64,3).mean((1,3))*255).astype(np.uint8)
    return i0,r
def hi(s):
    a=safe(s,768,384)>.5; d=ndi.distance_transform_edt(a)-ndi.distance_transform_edt(~a); d=d.reshape(192,2,384,2).mean((1,3)); return np.clip(127.5+d*127.5/28,0,255).astype(np.uint8)
if __name__=='__main__':
    from tokenizers import Tokenizer
    t=Tokenizer.from_file(TOKJ); n=t.get_vocab_size(False); S=t.decode_batch([[i] for i in range(n)],skip_special_tokens=False); os.makedirs(OUT,exist_ok=True)
    json.dump(S,open(f'{OUT}/vocab.json','w'),ensure_ascii=False)
    J=json.load(open(f'{HERE}/probability.json')); want=[]
    for st in J['steps']: want+= [x[0] for x in st['top'][:60]]
    want+=[x[0] for x in J['steps'][0]['top'][:600]]+J['answer_ids']+[S.index(w) for w in TL.回答块]
    H=[i for i in range(n) if re.fullmatch(r'[\u4e00-\u9fff]{1,2}',S[i])]; rng=np.random.default_rng(7); order=H[:1500]+list(rng.choice(H[1500:],700,False)); asc=[i for i in range(n) if re.fullmatch(r' ?[A-Za-z]{2,7}',S[i])][:900]; want=list(dict.fromkeys(want+order+list(rng.choice(asc,250,False))+[i for i in range(n) if S[i].strip() in list('。，！？…、；：')]))
    with Pool(4) as p:
        L=np.zeros((n,32,64),np.uint8)
        for i0,r in p.imap_unordered(lo,[(i,S[i:i+1500]) for i in range(0,n,1500)]): L[i0:i0+len(r)]=r
        Hh=np.stack(p.map(hi,[S[i] for i in want],chunksize=20))
    m=np.full(n,-1,np.int32); m[want]=np.arange(len(want)); np.save(f'{OUT}/glyph_lo.npy',L); np.save(f'{OUT}/glyph_hi.npy',Hh); np.save(f'{OUT}/glyph_map.npy',m); print(n,L.nbytes>>20,Hh.shape,Hh.nbytes>>20)
