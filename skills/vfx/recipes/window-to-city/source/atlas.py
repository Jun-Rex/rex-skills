"""屋里的影子：圆耳朵小水獭在干活。6 种活 × 4 个姿势，第 0 层不透明度，第 1 层逆光边"""
import numpy as np, cv2, math
S=192; Q=4
def cell(kind,p):
    n=S*Q; a=np.zeros((n,n),np.uint8); s=math.sin(2*math.pi*p/4); c=math.cos(2*math.pi*p/4)
    def el(x,y,rx,ry,an=0): cv2.ellipse(a,(int(x*n),int((1-y)*n)),(int(rx*n),int(ry*n)),an,0,360,255,-1,cv2.LINE_AA)
    def bx(x0,x1,y0,y1): cv2.rectangle(a,(int(x0*n),int((1-y1)*n)),(int(x1*n),int((1-y0)*n)),255,-1)
    def ln(x0,y0,x1,y1,w): cv2.line(a,(int(x0*n),int((1-y0)*n)),(int(x1*n),int((1-y1)*n)),255,int(w*n),cv2.LINE_AA)
    def otter(x,y,k=1,tilt=0,look=0):   # x 身体中线，y 脚底
        el(x,y+.24*k,.165*k,.25*k); hx,hy=x+.03*tilt*k+look*.02,y+.56*k; el(hx,hy,.155*k,.135*k); el(hx-.115*k,hy+.105*k,.045*k,.045*k); el(hx+.115*k,hy+.105*k,.045*k,.045*k); el(hx+look*.10*k,hy-.03*k,.075*k,.055*k); return hx,hy
    if kind==0:   # 坐在桌前敲键盘，侧着
        bx(.0,1.,0,.20); otter(.36,.02,1,.6*s,1); ln(.44,.36,.60,.26+.03*c,.07); bx(.70,.93,.27,.52); bx(.79,.84,.18,.3)
    elif kind==1: # 正对桌子，屏幕挡着半个身子
        otter(.5,.05,1.05,.8*s); bx(0,1,0,.16); bx(.30,.70,.16,.40)
    elif kind==2: # 站着翻看一张大图
        otter(.40,-.02,1.08,.5*s,1); ln(.5,.34,.68,.44+.05*s,.07); bx(.66,.96,.30,.72)
    elif kind==3: # 抱着箱子走
        x=.5+.10*s; otter(x,.0+.012*abs(c),1.05,0,1); bx(x+.08,x+.32,.22,.44); 
    elif kind==4: # 端着杯子靠窗
        otter(.55,-.03,1.15,.5*s,-1); ln(.47,.33,.33,.42+.04*max(c,0),.07); bx(.26,.34,.40,.50)
    else:         # 两只凑在一张桌上
        otter(.27,.02,.92,.5*s,1); otter(.75,.02,.86,-.5*c,-1); bx(0,1,0,.17); bx(.43,.60,.17,.33)
    a=cv2.resize(a,(S,S),interpolation=cv2.INTER_AREA); b=cv2.GaussianBlur(a.astype(np.float32),(0,0),5)/255; rim=np.clip((1-b)*2.2-.35,0,1)*(a/255.); return np.stack([a,(rim*150).astype(np.uint8)],-1)
def atlas(): return np.concatenate([np.concatenate([cell(k,p) for p in range(4)],1) for k in range(6)],0),4,6
if __name__=='__main__': im,_,_=atlas(); cv2.imwrite('atlas.png',np.concatenate([im[...,0],im[...,1]],1))
