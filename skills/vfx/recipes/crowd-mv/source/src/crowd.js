// 成千上万人一起跑：InstancedMesh，姿势每人每帧算一次（CPU 查步态表），顶点着色器里弯腿弯胳膊。
// 步态表用两段反算做出来：脚着地时相对地面不动，个子高的步频低、小孩步频高，所以天然不整齐。
import * as THREE from 'three';
import {rng,clamp,lerp,smooth} from './util.js';

const HIP=.82,TH=.38,SH=.36,HX=.092,SHY=1.29,SHX=.2,UA=.255,FA=.235,NECK=1.345,HEAD=1.525,HR=.172,TP=.86;
const TAU=Math.PI*2;

/* ---------- 单人几何 ---------- */
class Geo{
  constructor(){this.p=[];this.n=[];this.t=[];this.i=[]}
  // rings:[[y,rx,rz,cz?,cx?]...] 从下到上；slots 每段一个色槽（或一个数）
  tube(rings,seg,bone,slots,fix){
    const m=rings.length,P=[];for(const r of rings)for(let s=0;s<seg;s++){const a=s/seg*TAU+Math.PI/seg;P.push(new THREE.Vector3((r[4]||0)+Math.sin(a)*r[1],r[0],(r[3]||0)+Math.cos(a)*r[2]))}
    if(fix)P.forEach(fix);
    const F=[];for(let k=0;k<m-1;k++)for(let s=0;s<seg;s++){const a=k*seg+s,b=k*seg+(s+1)%seg,c=a+seg,d=b+seg;const sl=Array.isArray(slots)?slots[k]:slots;if(rings[k][1]>1e-4)F.push([a,b,d,sl]);if(rings[k+1][1]>1e-4)F.push([a,d,c,sl])}
    const N=P.map(()=>new THREE.Vector3()),u=new THREE.Vector3(),v=new THREE.Vector3();
    for(const f of F){u.subVectors(P[f[1]],P[f[0]]);v.subVectors(P[f[2]],P[f[0]]);u.cross(v);N[f[0]].add(u);N[f[1]].add(u);N[f[2]].add(u)}
    for(const k of [0,m-1])if(rings[k][1]<=1e-4){const q=new THREE.Vector3();for(let s=0;s<seg;s++)q.add(N[k*seg+s]);for(let s=0;s<seg;s++)N[k*seg+s].copy(q)}
    const map=new Map();for(const f of F)for(let j=0;j<3;j++){const key=f[j]*16+f[3];if(!map.has(key)){map.set(key,this.p.length/3);const q=P[f[j]],w=N[f[j]].normalize();this.p.push(q.x,q.y,q.z);this.n.push(w.x,w.y,w.z);this.t.push(bone,f[3])}this.i.push(map.get(key))}
  }
  ball(c,rx,ry,rz,seg,st,bone,slot,{t0=0,t1=Math.PI,tilt=0,fix}={}){const R=[];for(let k=0;k<=st;k++){const t=lerp(t1,t0,k/st);const s=Math.sin(t);R.push([Math.cos(t)*ry,Math.abs(s)<1e-3?0:rx*s,Math.abs(s)<1e-3?0:rz*s])}
    const ct=Math.cos(tilt),sn=Math.sin(tilt);this.tube(R,seg,bone,slot,p=>{const y=p.y*ct-p.z*sn,z=p.y*sn+p.z*ct;p.set(p.x+c[0],y+c[1],z+c[2]);if(fix)fix(p)})}
  done(){const g=new THREE.InstancedBufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(this.p,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(this.n,3));g.setAttribute('aPart',new THREE.Float32BufferAttribute(this.t,2));g.setIndex(this.i);return g}
}
// 色槽 0皮肤 1头发 2衣身 3肩胸 4横带 5袖子 6裤子 7鞋 8包 9帽 10眼
// 骨头 0躯干 1头 2左臂 3右臂 4左腿 5右腿 6左脚 7右脚 8书包 9琴盒 10安全帽 11马尾 12长发 13帽兜
function buildPerson(L){
  const g=new Geo(),S=[[16,12,10],[9,7,6],[6,5,4]][L];
  // 躯干：下摆微张、肩圆
  const T=L===0?[[.79,.14,.11],[.765,.186,.153],[.82,.189,.156],[.92,.174,.141],[1.03,.17,.136],[1.09,.176,.138],[1.13,.18,.139],[1.2,.186,.134],[1.27,.176,.118],[1.32,.13,.094],[1.35,.07,.066]]
    :L===1?[[.765,.184,.15],[.84,.188,.154],[1.02,.171,.138],[1.08,.176,.138],[1.14,.181,.138],[1.25,.182,.122],[1.32,.125,.09],[1.35,.06,.06]]
    :[[.77,.184,.15],[1.02,.17,.136],[1.09,.178,.138],[1.24,.182,.124],[1.35,.06,.06]];
  const Ts=L===0?[2,2,2,2,4,4,3,3,3,3]:L===1?[2,2,4,4,3,3,3]:[2,4,3,3];
  g.tube(T,S[0],0,Ts);
  // 胯（裤色），藏在下摆里
  if(L<2)g.ball([0,.82,0],.15,.1,.118,S[1],L?3:6,0,6);
  // 脖子+头
  if(L<2)g.tube([[1.3,.055,.055],[1.42,.052,.052]],S[2],1,0);
  g.ball([0,HEAD,.004],HR*.96,HR*1.06,HR*.97,S[0],[12,6,4][L],1,0,{fix:p=>{if(p.y<HEAD-.05){const k=(HEAD-.05-p.y)/.13;p.x*=1-.12*k}}});
  if(L<2){for(const s of [1,-1]){g.ball([s*.058,HEAD-.012,.156],.017,.025,.014,L?5:8,L?3:6,1,10);if(!L){g.ball([s*HR*.95,HEAD-.02,-.005],.022,.036,.03,7,5,1,0);g.ball([s*.058,HEAD+.045,.155],.028,.008,.014,6,4,1,10)}}
    if(!L){g.ball([0,HEAD-.045,.172],.016,.016,.016,6,5,1,0);g.ball([0,HEAD-.092,.147],.034,.0065,.012,8,4,1,10,{fix:p=>{p.y+=p.x*p.x*13;p.z-=p.x*p.x*6}})}}
  // 头发整块
  g.ball([0,HEAD+.012,-.012],HR*[1.09,1.13,1.2][L],HR*[1.15,1.21,1.3][L],HR*[1.1,1.15,1.22][L],S[0],[8,4,3][L],1,1,{t1:1.86,tilt:-.52});
  // 胳膊、手
  for(const s of [1,-1]){const b=s>0?2:3,x=s*SHX;
    const A=L===0?[[SHY-UA-FA+.03,.036,.036],[SHY-UA-FA+.035,.05,.05],[SHY-UA-.12,.052,.052],[SHY-UA-.05,.054,.054],[SHY-UA,.056,.057],[SHY-UA+.05,.057,.057],[SHY-.12,.062,.064],[SHY-.02,.068,.074],[SHY+.035,.05,.056],[SHY+.055,0,0]]
      :L===1?[[SHY-UA-FA+.03,.05,.05],[SHY-UA-.06,.053,.053],[SHY-UA+.05,.057,.057],[SHY-.04,.067,.071],[SHY+.05,0,0]]
      :[[SHY-UA-FA,.045,.045],[SHY-UA,.055,.055],[SHY+.05,.05,.05]];
    g.tube(A.map(r=>[r[0],r[1],r[2],0,x]),S[2],b,5);
    g.ball([x,SHY-UA-FA-.025,.006],.037,.055,.044,L?5:8,L===2?2:L?3:6,b,0);if(!L)g.ball([x-s*.028,SHY-UA-FA-.005,.034],.015,.03,.015,5,4,b,0)}
  // 腿、鞋
  for(const s of [1,-1]){const b=s>0?4:5,x=s*HX;const K=HIP-TH,A=HIP-TH-SH;
    const R=L===0?[[A+.025,.05,.052],[A+.03,.066,.07],[A+.12,.067,.071],[K-.09,.072,.076],[K-.04,.075,.079],[K,.077,.082],[K+.04,.079,.083],[K+.09,.082,.086],[HIP-.12,.086,.092],[HIP-.02,.078,.09],[HIP+.05,.04,.05]]
      :L===1?[[A+.025,.066,.07],[K-.07,.073,.077],[K,.077,.082],[K+.07,.081,.085],[HIP-.06,.083,.092],[HIP+.04,.045,.055]]
      :[[A+.02,.066,.07],[K-.04,.074,.078],[K+.04,.079,.083],[HIP+.02,.075,.085]];
    g.tube(R.map(r=>[r[0],r[1],r[2],0,x]),S[2],b,6);
    g.ball([x,.046,.045],.054,.058,.13,L===0?12:L===1?7:5,L===0?8:L===1?4:2,s>0?6:7,7,{fix:p=>{p.y=Math.max(.004,p.y)}})}
  // 书包
  g.ball([0,1.08,-.205],.15,.2,.095,[12,7,5][L],[8,4,3][L],8,8,{fix:p=>{const bx=(v,r)=>Math.sign(v)*Math.pow(Math.min(1,Math.abs(v)/r),.62)*r;p.x=bx(p.x,.15);p.y=1.08+bx(p.y-1.08,.2);p.z=Math.min(-.12,-.205+bx(p.z+.205,.095))}});
  if(L<2)for(const s of [1,-1])g.tube([[1.0,.02,.012,.135,s*.1],[1.16,.022,.012,.134,s*.105],[1.3,.022,.02,.075,s*.1],[1.335,.02,.03,0,s*.095]],5,8,8);
  // 琴盒
  if(L<2)g.tube([[.62,0,0],[.65,.1,.05],[.8,.145,.06],[.98,.12,.058],[1.1,.125,.056],[1.2,.09,.05],[1.35,.055,.045],[1.68,.055,.042],[1.74,.03,.03],[1.75,0,0]].map(r=>[r[0],r[1],r[2],-.21]),L?7:14,9,8,p=>{const y=p.y-1.1,x=p.x;p.x=x*.95+y*.3;p.y=1.1+y*.95-x*.3});
  // 安全帽
  g.ball([0,HEAD+.035,-.004],HR*1.2,HR*1.12,HR*1.24,[14,8,6][L],[6,3,2][L],10,9,{t1:1.5,tilt:-.08});
  if(L<2)g.tube([[HEAD+.04,HR*1.18,HR*1.22,0],[HEAD+.03,HR*1.33,HR*1.5,.03],[HEAD+.045,HR*1.3,HR*1.46,.03],[HEAD+.07,HR*1.17,HR*1.2,0]],L?8:14,10,9);
  // 马尾 / 齐肩发 / 帽兜
  if(L<2)g.ball([0,HEAD-.075,-.235],.05,.135,.055,L?6:9,L?4:7,11,1,{tilt:.35});
  if(L<2)g.ball([0,HEAD-.06,-.055],HR*1.12,HR*1.12,HR*.86,L?8:14,L?4:8,12,1,{fix:p=>{if(p.z>.02)p.z=.02+(p.z-.02)*.35}});
  if(L<2)g.ball([0,1.335,-.095],.125,.075,.085,L?7:12,L?4:6,13,3);
  return g.done();
}

/* ---------- 步态表 ---------- */
const NS=48;
function bakeGait({S,duty,h0,bob,kick,lift,walk}){ // S 每步米数（1.7 米的人）
  const T=[],tr=S*duty,z0=tr*(walk?1:.7),z1=z0-2*tr; const A=.08;
  const K=walk?[[z1,A+.09],[z1*.45,A+.13],[z0*.2,A+.09],[z0*.85,A+.075],[z0,A+.01]]:[[z1,A+.15],[z1*1.2,A+lift*.92],[z1*.3,A+lift],[z0*1.05,A+lift*.72],[z0*1.45,A+.17],[z0,A+.01]];
  const cz=new THREE.CatmullRomCurve3(K.map(k=>new THREE.Vector3(k[0],k[1],0)),false,'catmullrom',.5);
  for(let i=0;i<NS;i++){const u=i/NS;let z,y,f;const hy=h0-bob*Math.cos(TAU*(2*u-duty));
    if(u<duty){const k=u/duty;z=lerp(z0,z1,k);const r=smooth((k-.5)/.5);y=A+.01*(1-k)+r*(walk?.09:.14);f=lerp(-.18,0,clamp(k*4))+r*(walk?.55:.7)}
    else{const k=(u-duty)/(1-duty);const c=cz.getPoint(k);z=c.x;y=c.y;f=walk?lerp(.55,-.2,smooth(k*1.3)):(k<.45?lerp(.7,kick,smooth(k/.45)):lerp(kick,-.18,smooth((k-.45)/.5)))}
    const dy=hy-y,D=Math.min(TH+SH-.004,Math.hypot(z,dy)),al=Math.atan2(z,dy),be=Math.acos(clamp((TH*TH+D*D-SH*SH)/(2*TH*D),-1,1)),kn=Math.PI-Math.acos(clamp((TH*TH+SH*SH-D*D)/(2*TH*SH),-1,1));
    const hip=-(al+be);T.push([hip,kn,f-(hip+kn),hy-HIP])}
  return T;
}
const GA=stepLen=>({
  run:[{S:stepLen*.9,duty:.32,h0:.772,bob:.022,kick:1.0,lift:.3,lean:.13,arm:.62,el:1.55},{S:stepLen,duty:.29,h0:.775,bob:.032,kick:1.25,lift:.38,lean:.2,arm:.8,el:1.5},{S:stepLen*1.13,duty:.26,h0:.778,bob:.04,kick:1.45,lift:.46,lean:.27,arm:1.0,el:1.45}],
  walk:[{S:.62,duty:.62,h0:.79,bob:-.012,walk:1,lean:.03,arm:.32,el:.3},{S:.68,duty:.61,h0:.788,bob:-.014,walk:1,lean:.05,arm:.42,el:.35},{S:.58,duty:.63,h0:.79,bob:-.01,walk:1,lean:.07,arm:.24,el:.22}]});
const look1=(T,u,o)=>{u=(u-Math.floor(u))*NS;const i=Math.floor(u)%NS,k=u-Math.floor(u),a=T[i],b=T[(i+1)%NS];for(let j=0;j<4;j++)o[j]=a[j]+(b[j]-a[j])*k};

/* ---------- 衣服 ---------- */
const SKIN=['#f3cbab','#ecbf9d','#f8d6ba','#e6b896','#f0c6a5'],HAIR=['#1d1819','#241c1a','#2b211c','#19171b','#33261f'],DARK=['#3a3f4b','#465063','#565c66','#33435f','#655d55'];
const F={bag:1,cas:2,hel:4,pony:8,bob:16,hood:32};
const KIND={
  kid(r,k){return{s:lerp(.7,.8,r()),top:'#2f62b5',yoke:'#eef1f4',band:'#eef1f4',slv:r()<.5?'#2f62b5':'#eef1f4',pant:'#3a5f9e',shoe:'#e9e9ea',bag:k(['#f0862a','#e2574c','#3f9a78','#8d6cc0']),f:F.bag|(r()<.4?F.pony:0)}},
  teen(r,k){const b=k(['#2f62b5','#2b55a0','#3b74c4']);return{s:lerp(.92,1.02,r()),top:b,yoke:'#eef1f4',band:r()<.5?'#eef1f4':b,slv:b,pant:'#38568f',shoe:'#eeeeee',bag:k(['#39424f','#5b6c84','#a14b43','#3f6d5c']),f:(r()<.75?F.bag:0)|(r()<.45?F.pony:0)}},
  courier(r){const y=r()<.55;const c=y?'#f2b81c':'#2487d8';return{s:lerp(.98,1.06,r()),top:c,yoke:c,band:y?'#2a2b2e':'#e6edf2',slv:r()<.6?c:'#2a2b2e',pant:'#26282d',shoe:'#3a3a3c',hel:c,f:F.hel}},
  nurse(r){const c=r()<.65?'#a9d3e6':'#f1f4f6';return{s:lerp(.92,1,r()),top:c,yoke:c,band:c,slv:c,pant:c,shoe:'#f4f4f4',f:r()<.55?F.pony:F.bob}},
  worker(r,k){return{s:lerp(.96,1.05,r()),top:'#f26a1b',yoke:'#f26a1b',band:'#e9e6a4',slv:k(['#3a4a63','#5a5e63','#3f5648']),pant:k(['#3a4a63','#4a4a48','#3c4438']),shoe:'#4a3626',hel:k(['#f3c21d','#f3c21d','#e9ecef','#d8452e']),f:F.hel}},
  office(r,k){const c=k(['#262b38','#3a3f4c','#4c4a48','#2a3a55','#6b6258']);return{s:lerp(.94,1.06,r()),top:c,yoke:r()<.5?c:'#eceff2',band:c,slv:c,pant:k(['#23262f','#2c3342','#3a3734']),shoe:'#1d1b1b',bag:'#33302e',f:(r()<.3?F.bag:0)|(r()<.4?(r()<.5?F.pony:F.bob):0)}},
  puffer(r,k){const c=k(['#c0392f','#2f5d56','#d98a2b','#3b4f7a','#e6ddcd','#7a4a63','#1f2329','#8fa9b8','#b9573d','#53683f']);return{s:lerp(.92,1.05,r()),fat:lerp(1.12,1.28,r()),top:c,yoke:c,band:c,slv:c,pant:k(DARK),shoe:k(['#e8e4dc','#2a2a2c','#8a5a3a']),f:(r()<.5?F.hood:0)|(r()<.45?(r()<.5?F.pony:F.bob):0)}},
  casual(r,k){const c=k(['#6d8b74','#c9b79a','#8c3f3a','#44566e','#d7d9dc','#a86b45','#59506e','#cda34a','#38616b','#b8696b']);return{s:lerp(.92,1.06,r()),top:c,yoke:c,band:r()<.25?'#eceae4':c,slv:r()<.2?'#eceae4':c,pant:k(['#4a6286','#6480a3','#3d4049','#8a7f6f','#6b5e52']),shoe:k(['#efefef','#c9c4ba','#2a2a2c','#b5503c']),bag:k(['#39424f','#8a6d4a','#5e6b58']),f:(r()<.35?F.bag:0)|(r()<.5?F.hood:0)|(r()<.42?(r()<.5?F.pony:F.bob):0)}},
  musician(r,k){return{...KIND.casual(r,k),bag:k(['#23211f','#4a2f22','#2c3a4a']),f:F.cas|(r()<.5?F.pony:0)}},
  coder(r,k){const c=k(['#5a6472','#3d4148','#7a3b3b','#4d6a86']);return{s:lerp(.96,1.05,r()),fat:lerp(1,1.12,r()),top:c,yoke:c,band:c,slv:k([c,'#2d3038']),pant:'#33435c',shoe:'#d9d9d9',bag:'#2a2d33',f:F.bag|F.hood}},
  elder(r,k){const c=k(['#7a2f35','#4a5a4c','#6a5b4a','#3f4a63']);return{s:lerp(.88,.98,r()),fat:lerp(1.05,1.2,r()),top:c,yoke:c,band:c,slv:c,pant:'#3a3836',shoe:'#2b2928',hair:k(['#8d8a88','#a9a6a3','#5f5b59']),f:r()<.4?F.bob:0}},
};
KIND.student=KIND.teen;
const MIX=[['puffer',.22],['casual',.255],['office',.13],['teen',.13],['kid',.06],['courier',.06],['nurse',.05],['worker',.055],['musician',.015],['coder',.025],['elder',.03]];
const pick=r=>{let x=r();for(const [k,w] of MIX){if((x-=w)<0)return k}return'casual'};
const pk=h=>{const c=new THREE.Color().setStyle(h,THREE.LinearSRGBColorSpace);return Math.round(c.r*255)*65536+Math.round(c.g*255)*256+Math.round(c.b*255)};

/* ---------- 着色器 ---------- */
const GL_V=`
attribute vec2 aPart;attribute vec4 aL,aR,aA,aT,aC1,aC2,aC3;varying vec3 vCol;varying float vG;uniform float uGlow;
vec3 upk(float f){vec3 c=vec3(floor(f/65536.),mod(floor(f/256.),256.),mod(f,256.))/255.;return c*c*(c*.305+.695);}
vec3 rX(vec3 p,float a){float s=sin(a),c=cos(a);return vec3(p.x,p.y*c-p.z*s,p.y*s+p.z*c);}
vec3 rY(vec3 p,float a){float s=sin(a),c=cos(a);return vec3(p.x*c+p.z*s,p.y,p.z*c-p.x*s);}
vec3 rZ(vec3 p,float a){float s=sin(a),c=cos(a);return vec3(p.x*c-p.y*s,p.x*s+p.y*c,p.z);}
bool flg(float k){return mod(floor(aC3.z/k),2.)>.5;}
void crowdPose(inout vec3 p,inout vec3 n){
  float b=aPart.x,fat=aC3.w;bool off=false;
  if(b>7.5)off=b<8.5?!flg(1.):b<9.5?!flg(2.):b<10.5?!flg(4.):b<11.5?!flg(8.):b<12.5?!flg(16.):!flg(32.);
  if(off){p=vec3(0.,1.,0.);return;}
  if(b<.5){p.xz*=vec2(mix(1.,fat,.8),fat);}
  if(b>3.5&&b<7.5){ // 腿
    float s=(b<4.5||(b>5.5&&b<6.5))?1.:-1.;vec4 g=s>0.?aL:aR;vec3 J=vec3(s*${HX},${HIP.toFixed(3)},0.),K=vec3(0.,-${TH},0.),A=vec3(0.,-${(TH+SH).toFixed(3)},0.);vec3 q=p-J;
    if(b>5.5){q=rX(q-A,g.z)+A;n=rX(n,g.z);q=rX(q-K,g.y)+K;n=rX(n,g.y);}
    else{q.xz*=mix(1.,fat,.45);float w=smoothstep(-${TH}+.075,-${TH}-.075,q.y);float a=g.y*w;q=rX(q-K,a)+K;q.z+=sin(w*3.1416)*.018*clamp(g.y,0.,2.);n=rX(n,a);}
    q=rX(q,g.x);n=rX(n,g.x);float hy=aT.y*-.35;p=rY(q+vec3(J.x,0.,0.),hy)+vec3(aR.w,J.y+aL.w,0.);n=rY(n,hy);return;}
  if(b>1.5&&b<3.5){ // 胳膊
    float s=b<2.5?1.:-1.;vec2 g=s>0.?aA.xy:aA.zw;vec3 J=vec3(s*${SHX},${SHY},0.),E=vec3(0.,-${UA},0.);vec3 q=p-J;q.xz*=mix(1.,fat,.7);
    float w=smoothstep(-${UA}+.055,-${UA}-.055,q.y);float a=g.y*w;q=rX(q-E,a)+E;n=rX(n,a);
    float iw=-s*.35*w;q=rY(q,iw);n=rY(n,iw);
    q=rX(q,g.x);n=rX(n,g.x);float o=s*(.16+(fat-1.)*.5);q=rZ(q,o);n=rZ(n,o);p=q+J+vec3(s*(fat-1.)*.12,0.,0.);}
  if(b>.5&&b<1.5&&aPart.y>.5&&aPart.y<1.5&&flg(64.)){vec3 h=vec3(0.,${HEAD},-.01);p=rX(p-h,-.3)+h;n=rX(n,-.3);}
  if(b>.5&&b<1.5&&aPart.y>.5&&aPart.y<1.5&&flg(4.)){vec3 h=vec3(0.,${HEAD},0.);p=(p-h)*.89+h;}
  if(b>.5&&b<1.5||b>9.5&&b<12.5){vec3 J=vec3(0.,${NECK},0.);if(b>10.5&&b<11.5){float k=smoothstep(${(HEAD-.02).toFixed(3)},${(HEAD-.2).toFixed(3)},p.y);p.z-=k*(.05+.04*sin(aA.x*2.));p.x+=k*.07*aT.y*4.;}
    vec3 q=rX(p-J,aT.z);n=rX(n,aT.z);q=rY(q,aT.w);n=rY(n,aT.w);p=q+J;}
  if(b>7.5&&b<9.5){p.z-=(fat-1.)*.1;p.y+=aL.w*-.25;}
  float w=b<.5?smoothstep(.84,1.16,p.y):1.;vec3 H=vec3(0.,${TP},0.);vec3 q=p-H;float tw=aT.y*(w*1.35-.35);q=rY(q,tw);n=rY(n,tw);float l=aT.x*(.25+.75*w);q=rX(q,l);n=rX(n,l);
  p=q+H+vec3(aR.w,aL.w,0.);
}
vec3 crowdCol(){float s=aPart.y;return s<.5?upk(aC1.x):s<1.5?upk(aC1.y):s<2.5?upk(aC1.z):s<3.5?upk(aC1.w):s<4.5?upk(aC2.x):s<5.5?upk(aC2.y):s<6.5?upk(aC2.z):s<7.5?upk(aC2.w):s<8.5?upk(aC3.x):s<9.5?upk(aC3.y):vec3(.012,.01,.012);}
`;
function mats(U){
  const m=new THREE.MeshStandardMaterial({roughness:.68,metalness:0});
  m.onBeforeCompile=s=>{Object.assign(s.uniforms,U);
    s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\n'+GL_V).replace('#include <beginnormal_vertex>',`vec3 cP=position,objectNormal=normal;vec3 gd=position-vec3(0.,1.17,.16);vG=uGlow*exp(-dot(gd,gd)*34.)*smoothstep(-.2,.6,normal.z)*(aPart.x<1.5||aPart.x>7.5?1.:.6);crowdPose(cP,objectNormal);vCol=crowdCol();`).replace('#include <begin_vertex>','vec3 transformed=cP;');
    s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 vCol;varying float vG;uniform float uWarm;uniform vec3 uGC;').replace('#include <color_fragment>','diffuseColor.rgb*=vCol;')
      .replace('#include <emissivemap_fragment>',`float rim=pow(1.-clamp(dot(normal,normalize(vViewPosition)),0.,1.),3.);totalEmissiveRadiance+=uGC*vG*(.25+vCol)*1.3+vec3(1.,.62,.28)*rim*uWarm*(.25+vCol*.6)+vCol*vec3(1.,.8,.58)*uWarm*.22;`)};
  m.customProgramCacheKey=()=>'crowd1';
  const d=new THREE.MeshDepthMaterial({depthPacking:THREE.RGBADepthPacking});
  d.onBeforeCompile=s=>{Object.assign(s.uniforms,U);s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\n'+GL_V).replace('#include <begin_vertex>','vec3 transformed=position,cN=normal;vG=0.;vCol=vec3(0.);crowdPose(transformed,cN);')};
  d.customProgramCacheKey=()=>'crowdD1';return{m,d};
}
const GLOW_V=`attribute vec3 aDir;attribute float aS;uniform float uH,uGlow,uSize,uMin;varying float vA;varying float vC;varying float vF;
void main(){vec4 mv=modelViewMatrix*vec4(position,1.);vec3 v=normalize(-mv.xyz);float f=dot(normalize((viewMatrix*vec4(aDir,0.)).xyz),v);float z=-mv.z;
 float px=uSize*(1.35-.35*smoothstep(-.2,.45,f))*aS*uH*projectionMatrix[1][1]*.5/max(z,.1);float q=max(px,uMin*uH/1080.);vF=smoothstep(-.2,.45,f);vA=uGlow*mix(1.15,1.,vF)*pow(px/q,.75);vC=smoothstep(3.,14.,px);
 mv.xyz+=v*min(.62-.32*vF,z*.2);gl_PointSize=min(q,900.);gl_Position=projectionMatrix*mv;}`;
const GLOW_F=`uniform vec3 uGC;varying float vA;varying float vC;varying float vF;void main(){vec2 p=gl_PointCoord*2.-1.;float r=length(p);if(r>1.)discard;float h=pow(1.-r,2.6);float c=smoothstep(.2,.04,r)*vF;
 vec3 col=uGC*(h*.55+c*1.6)+vec3(1.,.86,.62)*c*2.2;gl_FragColor=vec4(col*vA,1.);}`;

// makeCrowd({n,seed,place,stepLen,glow, 可选: near:[x,z] 机位附近(近处用细模，远处用粗模), detail:0细|1中|2粗 强制, gait:'run'|'walk', shadow:true, glowSize:.62})
export function makeCrowd({n=500,seed=1,place,stepLen=1.15,glow=1,near=null,detail=null,gait='run',shadow=true,glowSize=.62,spread=.035}={}){
  const R=rng(seed*7919+11),group=new THREE.Group(),P=[];
  place=place||((i,r)=>({x:(r()-.5)*14,z:-i*.12-r()*2,ry:0}));
  for(let i=0;i<n;i++){const r=rng(Math.imul(seed*7919+i+1,2654435761)>>>0);r();r();const o=place(i,R);if(!o)continue;
    const kind=o.kind&&KIND[o.kind]?o.kind:pick(r),k=a=>a[Math.floor(r()*a.length)%a.length],d=KIND[kind](r,k);
    const s=(d.s||1)*(o.scale||1),fat=(d.fat||1)*lerp(.92,1.12,r()*r()),lod=detail??(near?((q=>q<13?0:q<46?1:2)(Math.hypot(o.x-near[0],o.z-near[1]))):n<=260?0:n<=2600?1:2);
    P.push({x:o.x,y:o.y||0,z:o.z,ry:o.ry||0,s,fat,lod,kind,d,f:(d.f||0)+(!((d.f||0)&(F.pony|F.bob))&&r()<.7?64:0),skin:k(SKIN),hair:d.hair||k(HAIR),st:Math.floor(r()*3),ph:r(),sp:(o.speed||1)*(1+(r()-.5)*2*spread),
      am:lerp(.8,1.2,r()),el:(r()-.5)*.5,le:(r()-.5)*.1,hy:(r()-.5)*.5,hx:(r()-.5)*.16,wob:r()*6.28,tw:lerp(.16,.32,r()),g:lerp(.75,1.25,r())})}
  const N=P.length,U={uGlow:{value:glow},uWarm:{value:0},uGC:{value:new THREE.Color(0xffa63f)}},M=mats(U),G=GA(stepLen)[gait==='walk'?'walk':'run'],LT=G.map(bakeGait);
  const lods=[0,1,2].map(l=>{const L=P.filter(p=>p.lod===l);if(!L.length)return null;const g=buildPerson(l),A={};
    for(const k of ['aL','aR','aA','aT','aC1','aC2','aC3']){const a=new THREE.InstancedBufferAttribute(new Float32Array(L.length*4),4);if(k[1]!=='C')a.setUsage(THREE.DynamicDrawUsage);g.setAttribute(k,a);A[k]=a.array}
    const im=new THREE.InstancedMesh(g,M.m,L.length);im.customDepthMaterial=M.d;im.castShadow=l<2;im.receiveShadow=l<2;im.frustumCulled=false;im.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    const O=new THREE.Object3D();L.forEach((p,i)=>{O.position.set(p.x,p.y,p.z);O.rotation.set(0,p.ry,0);O.scale.setScalar(p.s);O.updateMatrix();im.setMatrixAt(i,O.matrix);const d=p.d;
      A.aC1.set([p.skin,p.hair,d.top,d.yoke].map(pk),i*4);A.aC2.set([d.band,d.slv,d.pant,d.shoe].map(pk),i*4);A.aC3.set([pk(d.bag||'#39424f'),pk(d.hel||'#f3c21d'),p.f,p.fat],i*4)});
    group.add(im);return{L,g,im,A}}).filter(Boolean);
  // 胸口的光
  const gp=new THREE.BufferGeometry(),pos=new THREE.BufferAttribute(new Float32Array(N*3),3).setUsage(THREE.DynamicDrawUsage);gp.setAttribute('position',pos);
  gp.setAttribute('aDir',new THREE.BufferAttribute(new Float32Array(N*3),3));gp.setAttribute('aS',new THREE.BufferAttribute(new Float32Array(N),1));
  const gm=new THREE.ShaderMaterial({uniforms:{uH:{value:1080},uGlow:U.uGlow,uSize:{value:glowSize},uMin:{value:5},uGC:U.uGC},vertexShader:GLOW_V,fragmentShader:GLOW_F,transparent:true,depthWrite:false,blending:THREE.CustomBlending,blendSrc:THREE.OneFactor,blendDst:THREE.OneFactor,toneMapped:false,fog:false});
  const pts=new THREE.Points(gp,gm);pts.frustumCulled=false;pts.renderOrder=5;const _v=new THREE.Vector4();pts.onBeforeRender=r=>{r.getCurrentViewport(_v);gm.uniforms.uH.value=_v.w;gm.uniformsNeedUpdate=true};group.add(pts);
  // 脚下软影（远处没有投影也不飘）
  let blob=null;if(shadow){const bg=new THREE.PlaneGeometry(1,1).rotateX(-Math.PI/2);const bm=new THREE.ShaderMaterial({transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2,uniforms:{uK:{value:.5}},vertexShader:`varying vec2 u;void main(){u=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.);}`,fragmentShader:`varying vec2 u;uniform float uK;void main(){float r=dot(u,u);if(r>1.)discard;gl_FragColor=vec4(.03,.025,.04,uK*(1.-r)*(1.-r));}`});
    blob=new THREE.InstancedMesh(bg,bm,N);blob.frustumCulled=false;blob.renderOrder=1;blob.instanceMatrix.setUsage(THREE.DynamicDrawUsage);const O=new THREE.Object3D();P.forEach((p,i)=>{O.position.set(p.x,p.y+.015,p.z);O.rotation.y=p.ry;O.scale.set(.75*p.s*p.fat,1,1.05*p.s);O.updateMatrix();blob.setMatrixAt(i,O.matrix)});group.add(blob)}
  P.forEach((p,i)=>{gp.attributes.aDir.array.set([Math.sin(p.ry),0,Math.cos(p.ry)],i*3);gp.attributes.aS.array[i]=p.s*p.g;p.i=i});
  const l=[0,0,0,0],r=[0,0,0,0];
  function update(beats,{advance=1,glow:gl,warm}={}){
    if(gl!=null)U.uGlow.value=gl;if(warm!=null)U.uWarm.value=warm*.55;
    for(const Q of lods){const {A,im}=Q,E=im.instanceMatrix.array;for(let i=0;i<Q.L.length;i++){const p=Q.L[i],g=G[p.st],T=LT[p.st],sl=g.S*p.s;
        const dist=beats*stepLen*p.sp*(gait==='walk'?.55:1),u=dist/(2*sl)+p.ph; look1(T,u,l);look1(T,u+.5,r);
        const c=Math.cos(TAU*(u+.07)),j=i*4,am=g.arm*p.am,wb=Math.sin(beats*.37+p.wob);
        const bob=(l[3]+r[3])*.5,sx=.016*Math.cos(TAU*(u-g.duty*.5));
        A.aL[j]=l[0];A.aL[j+1]=l[1];A.aL[j+2]=l[2];A.aL[j+3]=bob;A.aR[j]=r[0];A.aR[j+1]=r[1];A.aR[j+2]=r[2];A.aR[j+3]=sx;
        A.aA[j]=am*c*.8+.12;A.aA[j+1]=-(g.el+p.el)+.32*c;A.aA[j+2]=-am*c*.8+.12;A.aA[j+3]=-(g.el+p.el)-.32*c;
        const le=g.lean+p.le,tw=p.tw*c*(gait==='walk'?.4:1);A.aT[j]=le+.02*Math.cos(TAU*2*u);A.aT[j+1]=tw;A.aT[j+2]=-le*.75+p.hx+.05*Math.cos(TAU*(2*u-.12));A.aT[j+3]=-tw*.8+p.hy*wb;
        const D=dist*advance,x=p.x+Math.sin(p.ry)*D,z=p.z+Math.cos(p.ry)*D,m=i*16;E[m+12]=x;E[m+14]=z;
        // 光点：胸前
        const hy=TP+(1.17-TP)*Math.cos(le)-.15*Math.sin(le)+bob,hz=((1.17-TP)*Math.sin(le)+.165*p.fat)*p.s,q=p.i*3,lx=(Math.sin(tw)*.15+sx)*p.s,cy=Math.cos(p.ry),sy=Math.sin(p.ry);
        pos.array[q]=x+sy*hz+cy*lx;pos.array[q+1]=p.y+hy*p.s;pos.array[q+2]=z+cy*hz-sy*lx;
        if(blob){const e=blob.instanceMatrix.array,w=p.i*16;e[w+12]=x;e[w+13]=p.y+.015;e[w+14]=z}
        gp.attributes.aDir.array[q]=sy;gp.attributes.aDir.array[q+2]=cy;const M0=cy*p.s,M2=sy*p.s;E[m]=M0;E[m+2]=-M2;E[m+8]=M2;E[m+10]=M0;E[m+13]=p.y}
      im.instanceMatrix.needsUpdate=true;for(const k of ['aL','aR','aA','aT'])Q.g.attributes[k].needsUpdate=true}
    pos.needsUpdate=gp.attributes.aDir.needsUpdate=true;if(blob)blob.instanceMatrix.needsUpdate=true;
  }
  update(0,{glow});
  return {group,update,count:N,people:P,lods,uniforms:U,setBlob(k){if(blob)blob.material.uniforms.uK.value=k}};
}
