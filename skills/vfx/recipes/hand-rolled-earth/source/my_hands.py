# 把用户自己拍的手换进去。先用 render.sh 渲完整条，再跑：
#   EARTH_OUT=~/手搓地球/名字 python my_hands.py 我的设置.json 试    只出几张拼图，看球和手对没对上
#   EARTH_OUT=~/手搓地球/名字 python my_hands.py 我的设置.json       出 成品/手搓地球_我的手.mp4
# 设置照 my_hands.json 填。位置和宽度量的是转正以后视频里的像素。手别挡在球前面，这里不会把手指放到球前面去。
from camera import *;from timeline import *
import json,shutil,cv2
CX,CY=960,500;GAP=560                  # 片子里球心的位置、两只手掌隔多宽
IN,BACK_IN=250,743                      # 0 到 249、743 到 803 用真手，中间手早出画了，接原来的画面
def main():
    c=json.load(open(os.path.expanduser(sys.argv[1]),encoding='utf-8'));t=c['几秒'];v=os.path.abspath(os.path.expanduser(c['视频']));trial='试' in sys.argv[2:]
    if not os.path.exists(v):sys.exit('没找到视频 '+v)
    k=[('开始打开',0),('搓一开始',RUB[0][0]),('搓一结束',RUB[0][1]),('搓二开始',RUB[1][0]),('搓二结束',RUB[1][1]),('搓三开始',RUB[2][0]),('搓三结束',RUB[2][1])];T=[t[n] for n,_ in k]+[t['开始合拢'],t['合拢']]
    if any(b<=a for a,b in zip(T,T[1:])):sys.exit('「几秒」要从早到晚，一个比一个大')
    def when(f):
        """片子第 f 帧用视频里的第几秒。搓和合拢对齐，中间捧着不动的地方照原速"""
        if f<=RUB[2][1]:return float(np.interp(f,[b for _,b in k],T[:7]))
        if f<IN:return min(T[6]+(f-RUB[2][1])/FPS,T[7]-.05)
        if f<CLOSE[0]:return max(T[7]-(CLOSE[0]-f)/FPS,T[6])
        return float(np.interp(f,[CLOSE[0],END-1],T[7:]))
    F=[0,12,36,78,126,190,226,240,746,752,780,803] if trial else [*range(IN),*range(BACK_IN,END)]
    m=[f for f in F for d in('透','光') if not os.path.exists(D0+f'{d}/f{f:04d}.png')]
    if m:sys.exit('缺透明的地球或手上的光：%s。先把整条渲完'%m[:8])
    src=D0+'真手原片/';shutil.rmtree(src,ignore_errors=True);os.makedirs(src);dst=D0+('真手试/' if trial else '真手/');shutil.rmtree(dst,ignore_errors=True);os.makedirs(dst);R0=max(0,T[0]-.2)
    subprocess.run(['ffmpeg','-v','error','-ss',str(R0),'-i',v,'-t',str(T[-1]-R0+.5),'-vf','fps=48','-q:v','2',src+'%05d.jpg'],check=True);n=len(os.listdir(src))
    if not n:sys.exit('视频里没取到画面，「几秒」是不是超出视频长度了')
    s0=GAP/float(c['两手隔多宽']);px,py=c['两手正中间'];lk=float(c.get('光照到手上',1));a=cv2.imread(src+'00001.jpg');h,w=a.shape[:2]
    if px*s0<CX or (w-px)*s0<W-CX or py*s0<CY or (h-py)*s0<H-CY:print('提醒：放到这个大小盖不满画面，边上会用最外面一圈颜色补。拍的时候退远一点就好')
    def warp(im,k,x,y,cx,cy,b):return cv2.warpAffine(im,np.float32([[k,0,x-cx*k],[0,k,y-cy*k]]),(W,H),flags=cv2.INTER_LINEAR,borderMode=b)
    out=[]
    for f in F:
        z,(x,y)=(zoom(f),proj(f,CC)) if DIVE[0]<f<ROOM[0] or BACK[0]<=f<BACK[1] else (1.,(CX,CY))
        i=min(n,max(1,int(round((when(f)-R0)*48))+1));p=warp(cv2.imread(src+'%05d.jpg'%i),s0*z,x,y,px,py,cv2.BORDER_REPLICATE).astype(np.float32)/255
        g=cv2.imread(D0+f'光/f{f:04d}.png').astype(np.float32)/255
        if z>1:g=warp(g,z,x,y,CX,CY,cv2.BORDER_CONSTANT)
        lum=cv2.GaussianBlur(p.max(-1),(0,0),6);p=1-(1-p)*(1-np.clip(g*lk*np.clip((lum-.04)/.25,0,1)[...,None],0,1))   # 只照亮手和袖子，黑的背景不沾光
        p=p*float(1-ss(1.,3.2,z));e=cv2.imread(D0+f'透/f{f:04d}.png',cv2.IMREAD_UNCHANGED).astype(np.float32)/65535
        q=(np.clip(e[...,:3]*e[...,3:]+p*(1-e[...,3:]),0,1)*255+.5).astype(np.uint8);cv2.imwrite(dst+f'f{f:04d}.png',q,[cv2.IMWRITE_PNG_COMPRESSION,1])
        if trial:out.append(q)
    os.makedirs(CHK,exist_ok=True);shutil.rmtree(src)
    if trial:
        from check import sheet,label
        sheet([label(cv2.resize(q,(640,360),interpolation=cv2.INTER_AREA),str(f)) for f,q in zip(F,out)],4,CHK+'真手试.jpg');print('看 '+CHK+'真手试.jpg');return
    for f in range(IN,BACK_IN):os.symlink(D0+f'合/f{f:04d}.png',dst+f'f{f:04d}.png')
    import encode as X
    X.mp4(DONE+'手搓地球_我的手',dst,0,END,D0+'声.wav');shutil.rmtree(dst)
if __name__=='__main__':main()
