# 字符级小网络: 前 16 个字符 -> 下一个字符。numpy 手写训练，导出前向时真实的权重、激活、乘积。
# 用法: python tiny_net.py 输出文件.npz。这是一个约 6 万参数的玩具网络，不是大模型。
import numpy as np, glob, os, sys, sysconfig, time
出=sys.argv[1]; lib=sysconfig.get_paths()['stdlib']; txt=''
for f in ['heapq','bisect','statistics','textwrap','queue','copy','functools','random','fractions','calendar','colorsys','csv','sched','shelve','string/__init__','string','contextlib','graphlib','dataclasses','json/encoder','json/decoder','collections/__init__']:
    p=f'{lib}/{f}.py'
    if os.path.exists(p): txt+=open(p,encoding='utf8').read()
txt=''.join(c for c in txt if c=='\n' or 32<=ord(c)<127)
chars=sorted(set(txt)); V=len(chars); ix={c:i for i,c in enumerate(chars)}; D=np.array([ix[c] for c in txt],np.int32)
print('语料字符',len(D),'字符种类',V)
C,E,H=16,16,128; r=np.random.default_rng(7)
P={'emb':r.normal(0,.5,(V,E)),'W1':r.normal(0,1/np.sqrt(C*E),(H,C*E)),'b1':np.zeros(H),'W2':r.normal(0,1/np.sqrt(H),(H,H)),'b2':np.zeros(H),'W3':r.normal(0,1/np.sqrt(H),(V,H)),'b3':np.zeros(V)}
P={k:v.astype(np.float32) for k,v in P.items()}; M={k:np.zeros_like(v) for k,v in P.items()}; S={k:np.zeros_like(v) for k,v in P.items()}
B=256; N=14000; t0=time.time(); ntr=int(len(D)*.95)
def fwd(P,X):
    x=P['emb'][X].reshape(len(X),-1); h1=np.tanh(x@P['W1'].T+P['b1']); h2=np.tanh(h1@P['W2'].T+P['b2']); z=h2@P['W3'].T+P['b3']; return x,h1,h2,z
def loss(z,y): z=z-z.max(1,keepdims=True); p=np.exp(z); p/=p.sum(1,keepdims=True); return p,-np.log(p[np.arange(len(y)),y]+1e-12).mean()
for it in range(N):
    i=r.integers(0,ntr-C-1,B); X=D[i[:,None]+np.arange(C)]; y=D[i+C]; x,h1,h2,z=fwd(P,X); p,l=loss(z,y); g=p; g[np.arange(B),y]-=1; g/=B; G={}
    G['W3']=g.T@h2; G['b3']=g.sum(0); d=(g@P['W3'])*(1-h2**2); G['W2']=d.T@h1; G['b2']=d.sum(0); d=(d@P['W2'])*(1-h1**2); G['W1']=d.T@x; G['b1']=d.sum(0); dx=(d@P['W1']).reshape(B*C,E); ge=np.zeros_like(P['emb']); np.add.at(ge,X.ravel(),dx); G['emb']=ge
    lr=3e-3*min(1,it/200)*(.02+.98*.5*(1+np.cos(np.pi*it/N)))
    for k in P: M[k]=.9*M[k]+.1*G[k]; S[k]=.999*S[k]+.001*G[k]**2; P[k]=(P[k]-lr*(M[k]/(1-.9**(it+1)))/(np.sqrt(S[k]/(1-.999**(it+1)))+1e-8)).astype(np.float32)
    if it%2000==0 or it==N-1:
        i=np.arange(ntr,len(D)-C-1,7); print(it,'训练',round(float(l),3),'留出',round(float(loss(fwd(P,D[i[:,None]+np.arange(C)])[3],D[i+C])[1]),3),round(time.time()-t0,1),'秒',flush=True)
# 权重和激活都四舍五入到两位小数再算，画面上的 a×b=c 逐位成立（乘积是精确的四位小数）
Q={k:np.round(v.astype(np.float64),2) for k,v in P.items()}; q=lambda a:np.round(a,2)
i=np.arange(ntr,len(D)-C-1,7); x=Q['emb'][D[i[:,None]+np.arange(C)]].reshape(len(i),-1); h=q(np.tanh(x@Q['W1'].T+Q['b1'])); h=q(np.tanh(h@Q['W2'].T+Q['b2'])); print('两位小数版 留出',round(float(loss(h@Q['W3'].T+Q['b3'],D[i+C])[1]),3))
def gen(seed,ctx,T=.45,n=48):
    rr=np.random.default_rng(seed); s=ctx; rec=[]
    for t in range(n):
        X=np.array([ix[c] for c in s[-C:]]); x=Q['emb'][X].ravel(); h1=q(np.tanh(Q['W1']@x+Q['b1'])); h2=q(np.tanh(Q['W2']@h1+Q['b2'])); z=Q['W3']@h2+Q['b3']; p=np.exp((z-z.max())/T); p/=p.sum(); c=int(rr.choice(V,p=p)); rec.append((x,h1,h2,z,c)); s+=chars[c]
    return s,rec
ctx='\n\nclass Heap:\n    def '
for sd in range(6): print(sd,repr(gen(sd,ctx)[0][len(ctx):]))
s,rec=gen(0,ctx); a1,h1,h2,z,tok=[np.array(v) for v in zip(*rec)]
np.savez_compressed(出+'.tmp.npz',说明=np.array('字符级小网络(16字符上下文,两层128,tanh)前向时的真实数。权重和激活四舍五入到两位小数后再算,乘积=权重×激活,精确四位小数。不是大模型。'),
 字符表=np.array(chars),生成文本=np.array(s[len(ctx):]),词元=tok.astype(np.int16),W1=Q['W1'].astype(np.float32),W2=Q['W2'].astype(np.float32),W3=Q['W3'].astype(np.float32),b1=Q['b1'].astype(np.float32),b2=Q['b2'].astype(np.float32),b3=Q['b3'].astype(np.float32),
 x=a1.astype(np.float32),h1=h1.astype(np.float32),h2=h2.astype(np.float32),logits=z.astype(np.float32),
 乘积1=(Q['W1'][None]*a1[:,None,:]).astype(np.float32),乘积2=(Q['W2'][None]*h1[:,None,:]).astype(np.float32),乘积3=(Q['W3'][None]*h2[:,None,:]).astype(np.float32))
os.replace(出+'.tmp.npz',出); print('每吐一个字符的乘法次数',Q['W1'].size+Q['W2'].size+Q['W3'].size,'参数量',sum(v.size for v in P.values()))
