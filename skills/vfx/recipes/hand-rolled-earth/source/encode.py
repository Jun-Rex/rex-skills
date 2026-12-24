# 编码成 mp4，export.py 和 my_hands.py 共用。先写临时文件，编完才换成正式名字
import os,subprocess as sp
FPS=24
V=['-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','slow','-crf','15','-profile:v','high','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart']
def ff(*a):sp.run(['ffmpeg','-y','-v','error',*map(str,a)],check=True)
def mp4(out,d,a,b,wav=None,ss=0):
    """out 不带后缀；d 是放 f0000.png 的文件夹；第 a 帧到第 b 帧（不含）；ss 是声音从第几秒开始"""
    n=b-a;t=out+'.part.mp4';pic=['-framerate',FPS,'-start_number',a,'-i',d.rstrip('/')+'/f%04d.png']
    if wav:ff(*pic,'-ss',ss,'-t',n/FPS,'-i',wav,'-frames:v',n,*V,'-c:a','aac','-b:a','320k','-ar','48000',t)
    else:ff(*pic,'-frames:v',n,*V,'-an',t)
    os.replace(t,out+'.mp4');print(os.path.basename(out),round(os.path.getsize(out+'.mp4')/1e6,1),'MB',flush=True)
