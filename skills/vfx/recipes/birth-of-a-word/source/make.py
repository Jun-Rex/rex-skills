"""渲图 → 合成声音 → 压成片 → 检查。make.sh 会叫它。断了再跑同一条，已有的帧不重渲。
python make.py 输出文件夹 [time]，QUICK=1 出小样"""
import os,sys,re,subprocess as sp,time,shutil,threading,queue
_H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,_H);import timeline as TL
工=sys.argv[1];量=sys.argv[2:]==['time'];小=os.environ.get('QUICK')=='1';PY=sys.executable;核=str(os.cpu_count() or 4)
采={'打字':12,'放下手':12,'蹦出来':12,'手拉手':12,'回头一笑':9,'我':9,'角落':9,'跳进光里':9,'冲进去':8,'一个个暗':8,'举起来':8,'飞过人群':7,'问话成风':7}   # 每镜的采样，越大越干净越慢
根=f'{工}/小样' if 小 else 工;帧=f'{根}/帧';志=f'{根}/日志';隔=6 if 小 else 1
def 记(*a): print(time.strftime('%H:%M:%S'),*a,flush=True)
def 停(话): 记(话);sys.exit(1)
def 尾(文): return '\n'.join(open(文,encoding='utf8',errors='replace').read().splitlines()[-15:])
for d in(帧,志): os.makedirs(d,exist_ok=True)
# 换了话，旧图就不能接着用
记号=f'{帧}/这批图的设置.json';现=open(os.environ['BW_SETTINGS'],encoding='utf8').read()
if not 量:
    if os.path.exists(记号) and open(记号,encoding='utf8').read()!=现: 停(f'设置改过了，{帧} 里还是旧话的图。不要了就删掉这个文件夹再跑，还要就先改个名字')
    open(记号,'w',encoding='utf8').write(现)
def 渲(名,出,宽,采样,选,文): return sp.run([PY,_H+'/render.py',出,名,str(宽),str(采样),核,选],stdout=open(文,'a'),stderr=sp.STDOUT).returncode
def 并排(做): # 两镜一起渲
    q=queue.Queue();[q.put(m) for m in ['我','手拉手','蹦出来','跳进光里','角落','飞过人群','冲进去','打字','放下手','问话成风','一个个暗','举起来','回头一笑']]
    def 干():
        while True:
            try: 名=q.get_nowait()
            except queue.Empty: return
            做(名)
    线=[threading.Thread(target=干) for _ in range(2)];[t.start() for t in 线];[t.join() for t in 线]
长=lambda 名: TL.长度[名]+(TL.接话 if 名==TL.镜[-1][0] and not 小 else 0)
if 量: # 每镜渲两张正片大小的，第一张要搭场景，只拿第二张算
    出=f'{工}/检查/正片大小';os.makedirs(出,exist_ok=True);秒={}
    def 做(名):
        文=f'{志}/估时_{名}.log';open(文,'w').close();k=TL.长度[名]*2//3;渲(名,出,1920,采[名],f'{k},{k+1}',文);数=re.findall(rf'^{名} \d+ ([\d.]+)$',open(文,encoding='utf8').read(),re.M)
        if len(数)==2: 秒[名]=float(数[1]);记(名,'一张',数[1],'秒')
        else: 记(名,'没渲出来，原因：\n'+尾(文))
    并排(做)
    if len(秒)<len(TL.镜): 停('有几镜没渲出来，先把上面的错修好')
    记(f'整条 {TL.总帧+TL.接话} 张，大约 {sum(秒[m]*长(m) for m in 秒)/2/3600+.3:.1f} 小时。正片大小的图在 {出}');sys.exit()
def 要(名): return [f for f in range(TL.起[名],TL.起[名]+长(名)) if f%隔==0 and not os.path.exists(f'{帧}/{f:04d}.png')]
败=[]
def 做(名):
    文=f'{志}/{名}.log'
    for _ in range(3):          # 中途崩了自动接着渲
        n=len(要(名))
        if not n: break
        记('渲',名,'还差',n,'张');渲(名,帧,640 if 小 else 1920,4 if 小 else 采[名],f'每{隔}',文)
    if 要(名): 败.append(名);记(名,'没渲完，原因：\n'+尾(文))
    else: 记('完',名)
并排(做)
if 败: 停(f'这些镜头没渲完：{败}。修好以后再跑同一条命令')
记('图齐了，合成声音');文=f'{志}/声音.log'
if sp.run([PY,_H+'/sound.py',f'{工}/声音'],stdout=open(文,'w'),stderr=sp.STDOUT).returncode: 停('声音没合成出来，原因：\n'+尾(文))
A=f'{工}/声音/声音.wav';B=f'{工}/声音/声音_接话版.wav';FF=['ffmpeg','-y','-hide_banner','-loglevel','error'];VF=['-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p']
V=['-c:v','libx264','-preset','slow','-crf','13','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart']
if 小:
    sp.run(FF+['-framerate','4','-pattern_type','glob','-i',f'{帧}/*.png','-i',A]+VF+['-r','24']+V+['-c:a','aac','-b:a','192k','-shortest',f'{根}/小样.mp4'],check=True)
    sp.run(FF+['-framerate','1','-pattern_type','glob','-i',f'{帧}/*.png','-vf','select=not(mod(n\\,2)),scale=320:-2,tile=8x10','-frames:v','1',f'{根}/每半秒一格.jpg'],check=True)
    记(f'小样好了：{根}/小样.mp4，先看 {根}/每半秒一格.jpg');sys.exit()
出=f'{工}/成品';os.makedirs(出,exist_ok=True)
def 压(起,数,文,音=None,音起=0.):
    c=FF+['-framerate','24','-start_number',str(起),'-i',f'{帧}/%04d.png']+(['-ss',f'{音起:.6f}','-t',f'{数/24:.6f}','-i',音] if 音 else [])+['-frames:v',str(数)]+VF+V+(['-c:a','aac','-b:a','320k'] if 音 else ['-an'])+[f'{出}/{文}'];sp.run(c,check=True);记('出',文)
压(0,TL.总帧,'一个字的诞生_带声.mp4',A);压(0,TL.总帧,'一个字的诞生_无声.mp4');压(0,TL.总帧+TL.接话,'一个字的诞生_留3秒接话.mp4',B)
for k,(名,(a,b)) in enumerate(TL.拆段.items(),1): s=TL.起[a];n=TL.起[b]+TL.长度[b]-s;压(s,n,f'拆段{k}_{名}.mp4',A,s/24)
shutil.copy(A,f'{出}/一个字的诞生_声音.wav');os.makedirs(f'{工}/检查',exist_ok=True);sp.run([PY,_H+'/check.py',帧,出,f'{工}/检查'],check=True);记('全部完成')
