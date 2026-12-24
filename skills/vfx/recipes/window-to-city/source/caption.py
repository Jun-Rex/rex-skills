"""字单独一层：每帧一张透明图（只画有字的那块）。全亮时两行大字加角落小字，亮灯时角落走日期。"""
import os,numpy as np,cv2,functools; from PIL import Image,ImageDraw,ImageFont,ImageFilter; import timeline as TL, conf
FT=conf.TOOLS+'/fonts/'; SET=conf.settings()
font=functools.lru_cache(None)(lambda n,s: ImageFont.truetype(FT+n,s))
SF,SB,SM='NotoSerifSC-Bold.otf','NotoSansSC-Bold.otf','NotoSansSC-Medium.otf'
WARM,WHITE,SOFT=(255,206,120),(250,246,238),(224,228,236)
T1,T2=TL.FULL-2,TL.FULL+9       # 两行字各在第几帧开始出来，都在 LOOP0 前站稳，循环段里字不动
OFF=TL.DARK0+TL.DARK_BEATS[0]    # 第一片灯灭的那一下，字跟着灭
DAY0=18                          # 日期什么时候出来
def sm(a,b,x): t=min(max((x-a)/(b-a),0),1); return t*t*(3-2*t)
@functools.lru_cache(64)
def line(parts,sp=0):
    """parts: ((字, 字体, 大小, 颜色),...) 同一条基线排一行，返回带柔影的 RGBA 数组和基线位置"""
    w=sum(font(n,s).getlength(t)+sp*len(t) for t,n,s,_ in parts); s=max(p[2] for p in parts); P=60; im=Image.new('L',(int(w)+2*P,int(s*1.5)+2*P),0); col=Image.new('RGB',im.size,parts[0][3]); d=ImageDraw.Draw(im); dc=ImageDraw.Draw(col); x=P; y=P+s*1.15
    for t,n,z,c in parts:
        f=font(n,z); w0=f.getlength(t)+sp*len(t); dc.rectangle([x-3,0,x+w0+40,im.size[1]],fill=c)
        for ch in t: d.text((x,y),ch,font=f,fill=255,anchor='ls'); x+=f.getlength(ch)+sp
    a=np.asarray(im,np.float32)/255; sh=np.asarray(im.filter(ImageFilter.GaussianBlur(9)),np.float32)/255*.85+np.asarray(im.filter(ImageFilter.GaussianBlur(26)),np.float32)/255*.75
    return a,np.clip(sh,0,1)*.72,np.asarray(col,np.float32)/255,P,y
def put(im,L,x,y,al):
    if al<=0: return
    a,sh,c,P,b=L; x0,y0=int(round(x-P)),int(round(y-b)); H,W=im.shape[:2]; h,w=a.shape; u0,v0=max(0,-x0),max(0,-y0); u1,v1=min(w,W-x0),min(h,H-y0); s=np.s_[v0:v1,u0:u1]; q=np.s_[y0+v0:y0+v1,x0+u0:x0+u1]; r=im[q]*(1-(sh[s]*al)[...,None]); A=(a[s]*al)[...,None]; im[q]=r*(1-A)+c[s]*A
def width(L): return L[0].shape[1]-2*L[3]
def fit(parts,sp,most):
    """太长就整行缩小，不压到月亮，也不出画面"""
    k=min(1,most/width(line(parts,sp))); return line(tuple((t,n,int(s*k),c) for t,n,s,c in parts),sp)
YEAR=TL.FIRST.year!=TL.LAST.year       # 跨了年就把年份也写上
def day(t): return (f'{t.year} 年 ' if YEAR else '')+f'{t.month} 月 {t.day} 日'
def draw(im,f):
    """im 是 0..1 的 RGB，直接改"""
    out=1-sm(OFF,OFF+3,f)
    R,B=1920-88,1080-72; wide='2028 年 12 月 28 日' if YEAR else '12 月 28 日'
    d=1-sm(TL.FULL+4,TL.FULL+12,f)
    if f>=DAY0 and d>0:
        t=TL.clock(f); al=sm(DAY0,DAY0+10,f)*d; x=R-width(line(((wide+('  12 时' if TL.CLOCK else ''),SB,46,WHITE),),1)); k=sm(TL.LATE-6,TL.LATE+6,f); put(im,line(((day(t),SB,46,WHITE),),1),x,B,al)
        if k>0: put(im,line(((f'{t.hour:02d} 时',SB,46,WARM),),1),x+width(line(((wide+'  ',SB,46,WHITE),),1)),B,al*k)
    e=sm(TL.FULL+12,TL.LOOP0-3,f)*out
    if e>0: L=fit(((f'{day(TL.FIRST)}到 {day(TL.LAST)}'+('，'+SET['来源'] if SET.get('来源') else ''),SM,32,SOFT),),1,1100); put(im,L,R-width(L),B,e)
    a=sm(T1,T1+12,f); put(im,fit(((str(TL.N),SF,104,WARM),(' '+SET['大字'],SF,76,WHITE)),2,700),88,186+(1-a)*14,a*out)
    a=sm(T2,T2+12,f); put(im,fit(((SET['第二行'],SF,40,WHITE),),1,700),92,264+(1-a)*10,a*out)
    return im
if __name__=='__main__':     # python caption.py 出图.png：在黑底上画出字，几秒就能看写得对不对
    import sys
    o=[cv2.resize((np.clip(draw(np.zeros((1080,1920,3),np.float32)+.05,f),0,1)*255).astype(np.uint8)[...,::-1],(960,540),interpolation=cv2.INTER_AREA) for f in (44,120,250,300)]; cv2.imwrite(sys.argv[1],np.vstack([np.hstack(o[:2]),np.hstack(o[2:])]))
