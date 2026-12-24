// 炸开：20 拍 20 刀，一条街一条街横着扫过去。0~4 五个人；5~9 近的；10~14 身边的人跟着跑；15~19 每条街一群人。
import * as THREE from 'three';
import {clamp,lerp,seg,ss,smooth,outCubic,rng,hash,noise1,V,mat,mesh,canvasTex,cam} from '../util.js';
import {addLights} from '../look.js';
import {makeHero,makeExtra} from '../chars.js';
import {run,runStep,setPose,mixPose,P,lookAt,ikArm} from '../motion.js';
import {makeCrowd} from '../crowd.js';
import {makeSky,makeStreet} from '../city.js';
import {makeDust} from '../fx.js';

// 谁在哪条街。顺序 = 光传过来的顺序
const CREW=[['aunt','market','courier'],['girl','office','coder'],['student','campus','musician'],['kid','old','nurse'],['dad','site','worker']];
const Z0=9;                       // 起跑位置
const LEN=95;
// th：机位绕到身前的角度（0=正侧面，90=正前方，负=身后）；d 距离 h 机高 ty 看的高度 lead 目标往前偏
const CUTS=[
  {s:0,k:'solo',th:.42,d:3.1,h:.42,ty:.80,fov:38,roll:-.03},
  {s:1,k:'solo',th:.30,d:3.2,h:.40,ty:.84,fov:39,roll:.025},
  {s:2,k:'solo',th:.46,d:3.4,h:.36,ty:.92,fov:39,roll:-.03},
  {s:3,k:'solo',th:.34,d:2.5,h:.30,ty:.62,fov:38,roll:.03},
  {s:4,k:'solo',th:.50,d:3.2,h:.34,ty:.88,fov:40,roll:-.025},
  {s:2,k:'foot',th:.30,d:1.25,h:.13,ty:.20,fov:40,roll:.05},
  {s:1,k:'face',th:.98,d:1.12,h:1.20,ty:1.29,fov:30,roll:-.04},
  {s:3,k:'bag',th:-.22,d:1.6,h:.62,ty:.72,fov:38,roll:.04},
  {s:4,k:'arm',th:.50,d:1.62,h:.90,ty:1.13,fov:38,roll:-.05},
  {s:0,k:'fist',th:1.0,d:1.42,h:.88,ty:1.05,fov:37,roll:.03},
  {s:0,k:'join',th:.62,d:3.9,h:.45,ty:.88,fov:40,roll:-.02},
  {s:1,k:'join',th:.55,d:4.0,h:.45,ty:.92,fov:40,roll:.02},
  {s:2,k:'join',th:.66,d:4.1,h:.4,ty:.93,fov:40,roll:-.02},
  {s:3,k:'join',th:.58,d:3.8,h:.4,ty:.84,fov:40,roll:.02},
  {s:4,k:'join',th:.68,d:4.1,h:.45,ty:.9,fov:41,roll:-.02},
  {s:0,k:'mass',th:1.12,d:5.6,h:1.25,ty:1.05,fov:42,roll:.02},
  {s:1,k:'mass',th:1.06,d:6.8,h:2.2,ty:.85,fov:42,roll:-.02},
  {s:2,k:'mass',th:1.10,d:7.6,h:3.2,ty:.5,fov:43,roll:.02},
  {s:3,k:'mass',th:1.26,d:8.6,h:4.1,ty:.3,fov:44,roll:-.02},
  {s:4,k:'mass',th:1.20,d:10,h:6.2,ty:-.3,fov:45,roll:.02},
];
const SUND=[-4.6,4.6,7.5];           // 太阳在跑的前方偏机位这侧：墙面、脸、胸口都吃到金光
const COOL=new THREE.Color(0xd3cbd0),GOLD=new THREE.Color(0xffd9a8);
const V0=3.5,IN=.22,OUT=.40;       // 切点上的横扫速度（画面宽/拍），进来多久停稳，出去提前多久加速
function sweep(f,first,last){ let x=(f-.45)*.10;
  if(f<IN&&!first)x-=V0*IN/3*Math.pow(1-f/IN,3);
  if(f>1-OUT)x+=V0*OUT/3*Math.pow((f-1+OUT)/OUT,3)*(last?.5:1);
  return x }
// 横扫此刻的速度（画面宽/拍），给动态模糊补缝用
function sweepV(f,first,last){ let v=.10;
  if(f<IN&&!first)v+=V0*Math.pow(1-f/IN,2);
  if(f>1-OUT)v+=V0*Math.pow((f-1+OUT)/OUT,2)*(last?.5:1);
  return Math.abs(v) }

function puffs(parent){ // 脚下的扬灰：每次落地一小团，全由拍算
  const tex=canvasTex(64,64,(g,w,h)=>{const a=g.createRadialGradient(32,32,1,32,32,31);a.addColorStop(0,'rgba(255,255,255,.85)');a.addColorStop(.5,'rgba(255,255,255,.35)');a.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=a;g.fillRect(0,0,w,h)});
  const N=18,G=new THREE.Group(),S=[],R=[]; parent.add(G);
  for(let i=0;i<N*2;i++){const m=new THREE.SpriteMaterial({map:tex,color:0xffd9a6,transparent:true,depthWrite:false,opacity:0});const s=new THREE.Sprite(m);S.push(s);G.add(s)}
  const rm=mat(0xb08a5e,{roughness:.9}),rg=new THREE.DodecahedronGeometry(.011,0);
  for(let i=0;i<16;i++){const o=new THREE.Mesh(rg,rm);R.push(o);G.add(o)}
  // at(n)->落地点；amp 大小
  return {G,set(b,at,amp=1,rocks=0){ const n0=Math.floor(b+1e-6);
    for(let e=0;e<2;e++){const n=n0-e,a=b-n,p=at(n);
      for(let i=0;i<N;i++){const s=S[e*N+i],r=k=>hash(n*31+i,k+3);const k=outCubic(a/1.5),an=r(1)*6.283;
        const rad=(.06+.52*k*(.35+r(2)))*amp; s.position.set(p.x+Math.cos(an)*rad,.03+(.05+.24*r(3))*k*amp,p.z+Math.sin(an)*rad*.8-.16*k*amp);
        const z=(.10+.46*k*(.5+r(4)*.8))*amp; s.scale.set(z,z*.75,1); s.material.opacity=clamp(a*14)*Math.pow(clamp(1-a/1.7),1.6)*.24; }}
    const a=b-n0,p=at(n0),t=a*.4167;
    R.forEach((o,i)=>{const r=k=>hash(n0*17+i,k+50);o.visible=rocks>0;const an=r(1)*6.283,v=(.5+r(2)*1.3)*rocks;const y=.02+(1.2+r(3)*1.7)*rocks*t-4.9*t*t;
      o.position.set(p.x+Math.cos(an)*v*t,Math.max(.008,y),p.z+Math.sin(an)*v*t-.3*t);o.rotation.set(r(4)*6+t*20,r(5)*6,t*15);const z=.6+r(6)*1.3;o.scale.set(z,z,z)}) }} }

export const shots={ s5_run:{
  mb:b=>{const n=Math.floor(b+1e-6),f=b-n,k=n>14?.75:1;return Math.round((f>.85||(f<.08&&n>0)?14:f>.75||(f<.15&&n>0)?8:4)*(f>.75||f<.15?k:1))+(f>=.15&&f<=.75?(n>=5&&n<=9?11:n>=10&&n<=14?5:0):0)}, // 横扫的几帧多采样，免得一格一格的重影,
  cues:[{b:0,what:'光炸开，阿姨在早市里跑起来',sfx:'impact',cut:true},{b:1,what:'女生跑过写字楼街',sfx:'step',cut:true},{b:2,what:'大学生跑过校园路',sfx:'step',cut:true},{b:3,what:'孩子跑过老小区',sfx:'step',cut:true},{b:4,what:'爸爸跑过工地边',sfx:'step',cut:true},
    {b:5,what:'脚砸地，扬灰',sfx:'thud',cut:true},{b:6,what:'咬牙的脸',sfx:'whoosh',cut:true},{b:7,what:'书包甩起来',sfx:'cloth',cut:true},{b:8,what:'挽起袖子的胳膊摆过来',sfx:'whoosh',cut:true},{b:9,what:'握紧拳头，胸口的光',sfx:'sparkle',cut:true},
    {b:10,what:'外卖员跟着跑',sfx:'step',cut:true},{b:11,what:'加班的程序员跟着跑',sfx:'step',cut:true},{b:12,what:'背琴的学生跟着跑',sfx:'step',cut:true},{b:13,what:'护士跟着跑',sfx:'step',cut:true},{b:14,what:'工地的工人跟着跑',sfx:'step',cut:true},
    {b:15,what:'早市一群人',sfx:'step',cut:true},{b:16,what:'写字楼街一群人',sfx:'step',cut:true},{b:17,what:'校园一群人',sfx:'step',cut:true},{b:18,what:'老小区一群人',sfx:'step',cut:true},{b:19,what:'工地街一群人',sfx:'riser',cut:true}],
  build(ctx){ const {scene}=ctx;
    const L=addLights(scene,'sunrise',{target:[0,1,Z0],size:9,dir:SUND,key:1.25,hemi:1.3});
    makeSky(scene,{time:'sunrise',sunDir:[-2.2,1.2,8]});
    const fill=new THREE.DirectionalLight(0xffc27a,2.2);fill.position.set(-6,3,4);scene.add(fill,fill.target);
    const glow=new THREE.PointLight(0xffb45a,1.6,3.2,1.8);scene.add(glow);
    const S=CREW.map(([who,kind,ex],i)=>{ const G=new THREE.Group();scene.add(G);
      const str=makeStreet({kind,len:LEN,seed:51+i*7,time:'sunrise'});G.add(str.group);
      const H=makeHero(who,{light:false,rolled:who==='dad'}),E=makeExtra(ex,11+i);G.add(H.root,E.root);H.setGlow(1.1);E.setGlow(.1);
      const E2=makeExtra(['teen','office','elder','teen','courier'][i],31+i),E3=makeExtra(['office','nurse','teen','elder','coder'][i],41+i);G.add(E2.root,E3.root);
      const hw=Math.min(4.6,(str.roadW||7)/2-.35),r=rng(900+i),taken=[];
      const place=n=>(j,rnd)=>{ for(let t=0;t<30;t++){const x=(rnd()*2-1)*hw,side=n>40&&Math.abs(x-.4)>1.7,z=-(side?.3:2)-Math.pow(rnd(),n>40?1.15:.8)*(n>40?36:16);if(taken.every(p=>Math.hypot((p[0]-x)*1.25,p[1]-z)>.75)){taken.push([x,z]);return {x,z,ry:(rnd()-.5)*.12,speed:.94+rnd()*.12}}} return null };
      const few=makeCrowd({n:14,seed:70+i,place:place(14),stepLen:1.2,glow:.9}); taken.length=0;
      const many=makeCrowd({n:[120,150,165,170,200][i],seed:170+i,place:place(99),stepLen:1.2,glow:1.1});G.add(few.group,many.group);
      let hy=0,hz=0;const hv=V(0,0,0);for(let t=0;t<16;t++){run(H,t/8,{power:1});H.root.position.z=0;H.root.updateWorldMatrix(true,true);H.j.head.getWorldPosition(hv);hy+=hv.y/16;hz+=hv.z/16}
      if(i===4){const gd=new THREE.Mesh(new THREE.PlaneGeometry(90,LEN+60),mat(0x7a5f45,{roughness:1}));gd.rotation.x=-Math.PI/2;gd.position.set(0,-.06,LEN/2-10);G.add(gd)}
      const dust=makeDust(G,{box:[9,3,26],n:150,seed:33+i,size:.025});
      return {G,str,H,E,E2,E3,few,many,dust,hy,hz,step:runStep(H),puff:puffs(G),x:who==='kid'?.3:.4} });
    return {look:L.look,L,S,glow,fill,sun:V(...SUND).normalize()} },
  update(st,b,ctx){ const n=clamp(Math.floor(b+1e-6),0,19),f=b-n,c=CUTS[n],s=st.S[c.s],H=s.H;
    st.S.forEach((q,i)=>{q.G.visible=i===c.s});
    const first=n===0,last=n===19,tS=b*ctx.spb;
    // 一刀里跑几步：按真实时长算，约每分钟 184 步；ph0 是连着数下来的步数，切点上永远是整数，所以落脚在拍上
    const cum=[0];for(let i=0;i<20;i++)cum.push(cum[i]+Math.max(1,Math.round(ctx.cutSec(i,i+1)*184/60)));const c0=cum[n],K=cum[n+1]-c0,ph0=c0+K*f;
    // 主角：每条街里位置接着往前跑，落脚永远在整拍
    const zb=k=>Z0+(k-c0)*s.step+[0,1,2,3][Math.floor(n/5)]*7; const z=zb(ph0);
    run(H,ph0,{power:1}); if(H.name==='dad'){H.j.shR.rotation.z-=.13;H.j.shL.rotation.z+=.13} H.root.position.set(s.x,H.root.position.y,z); H.root.rotation.y=0;
    H.face({blink:0,brow:0,det:.35,grit:0,smile:.15,mouth:.35,lookX:0,lookY:.1});H.grip('both',.85); H.setGlow((c.k==='face'?.55:1.05)+.25*Math.pow(1-f,2));
    const landing=k=>({x:s.x+(((k%2)+2)%2===0?1:-1)*.09,z:zb(k)+.12});
    s.puff.set(ph0,landing,c.k==='foot'?1:c.k==='solo'?1.25:1.1,c.k==='foot'?1:c.k==='solo'?.7:0);
    [s.E,s.E2,s.E3].forEach(e=>e.root.visible=false); s.few.group.visible=c.k==='join'; s.many.group.visible=c.k==='mass';
    let ax=s.x,ay=0,az=z,look=0;
    if(c.k==='join'){ // 身边的人：站着看见 → 半拍里起跑
      const E=s.E;E.root.visible=true; const es=runStep(E),k=ss(f,.02,.42),I=f<.02?0:f>.42?(f-.22):(()=>{let a=0;const m=12,d=(f-.02)/m;for(let i=0;i<m;i++)a+=ss(.02+(i+.5)*d,.02,.42)*d;return a})();
      const ph=c0+K*(.22+I); const pr=run(E,ph,{power:1}); setPose(E,mixPose(P(E,'stand'),pr,k)); if(k<1)lookAt(E,V(s.x,1.1,z),(1-k)*.8);
      E.root.position.set(s.x-.4,E.root.position.y,zb(c0)+2.35+I*K*es); E.setGlow(lerp(.12,1.1,outCubic(seg(f,.05,.4)))); E.root.rotation.y=(1-k)*-.35;
      E.face({brow:.2,smile:lerp(-.1,.35,k),mouth:.3*k,lookX:0});
      ax=s.x-.15;az=z+1.12;
      s.few.group.position.set(0,0,zb(c0));s.few.update(f*K,{advance:1,glow:.9,warm:st.look.warm}); }
    if(c.k==='mass'){ [[s.E,-1.05,-.55,.0],[s.E2,1.0,-.75,.0],[s.E3,-.15,-1.45,.0]].forEach(([e,x,dz],i)=>{e.root.visible=true;run(e,ph0+(i===1?1:0)+[.06,-.05,.03][i],{power:.95});e.root.position.set(s.x+x,e.root.position.y,zb(c0)+dz+f*K*runStep(e));e.root.rotation.y=0;e.setGlow(1.1);e.face({smile:.35,mouth:.4,brow:.2})});
      s.many.group.position.set(0,0,zb(c0));s.many.update(f*K,{advance:1,glow:.85,warm:st.look.warm}); az=z-lerp(1.2,4.6,(n-15)/4); ax=s.x-lerp(.35,.6,(n-15)/4); }
    s.dust.update(tS);
    // 近的几刀
    if(c.k==='foot'){const p=landing(c0);ax=p.x;az=p.z+.10+f*.55}
    if(c.k==='face'){H.face({brow:0,det:1,grit:1,smile:.05,mouth:.3+.1*Math.sin(f*6.28),lookX:-.05,lookY:.05});H.root.updateWorldMatrix(true,true);const hp=H.j.head.getWorldPosition(V(0,0,0));ay=(hp.y-s.hy)*.82;az=z+.12+(hp.z-z-s.hz)*.82}
    if(c.k==='bag')az=z-.02;
    swingBag(H,ph0,c.k==='bag'?.8:.5);
    if(c.k==='arm'){H.root.updateWorldMatrix(true,true);const hp=H.j.head.getWorldPosition(V(0,0,0));ay=(hp.y-s.hy)*.5;az=z+.16}
    if(c.k==='fist'){ az=z+.12; H.grip('both',1); H.root.updateWorldMatrix(true,true); const g0=H.glowPos.getWorldPosition(V(0,0,0)),k=ss(f,0,.42),beat=.02*Math.sin(f*6.283); ikArm(H,'R',[g0.x-.10,g0.y-.10+beat+.16*(1-k)*0,g0.z+.17+.10*(1-k)],{pole:[-1,-.7,-.2],hand:[-.2,0,.1],k:.35+.65*k}); H.face({det:.45,smile:.6,mouth:.25,grit:0}) }
    H.root.updateWorldMatrix(true,true);const gp=H.glowPos.getWorldPosition(V(0,0,0));st.glow.position.set(gp.x-.3,gp.y-.05,gp.z+.55);st.glow.intensity=(c.k==='face'||c.k==='fist'||c.k==='arm'?.22:.9)*(1+.8*Math.pow(1-f,2));
    // 机位：一直往画面右边横移，切点前后最快
    const W=2*c.d*Math.tan(c.fov*Math.PI/360)*ctx.camera.aspect,o=sweep(f,first,last)*W; const ct=Math.cos(c.th),sn=Math.sin(c.th);
    const rx=sn,rz=ct,push=1-(first?.12*outCubic(f*1.6):.05*f); const D=c.d*push,up=c.k==='mass'?.5*f*(n-13)*.4:0;
    const bob=Math.sin(ph0*6.283-1.2)*.012*(c.k==='solo'||c.k==='join'?1:.4)-(c.k==='foot'?.022:.010)*Math.exp(-f*8)*Math.cos(f*40);
    const tk=.62*o,yw=.38*o; const px=ax-ct*D+rx*tk,pz=az+sn*D+rz*tk;
    cam(ctx.camera,[px,c.h+up+bob+ay,pz],[ax+rx*(tk+yw),c.ty+ay+bob*.5,az+rz*(tk+yw)],c.fov,c.roll*(1-f*.8));
    ctx.camera.near=.05;
    st.L.setTarget(ax,1,az-(c.k==='mass'?4:0));
    st.fill.position.set(ax+5,3.2,az-4.5);st.fill.target.position.set(ax,1,az); // 背后勾边
    {const d=st.sun,t=st.L.key.target.position;st.L.key.position.copy(t).addScaledVector(d,c.k==='mass'?17:8.5)}
    // 调色：第一拍爆亮，之后越来越满
    st.L.hemi.color.copy(COOL).lerp(GOLD,smooth(b/18));
    {const v=sweepV(f,first,last);st.look.whip=v>.16?v*2.4/ctx.fpb:0}
    const w=lerp(.7,1,b/19),hit=Math.pow(1-clamp(f/.45),2);
    st.look.warm=w; st.look.exposure=(first?1.12+2.4*Math.pow(1-clamp(f/.6),2.4):1.12+.12*hit)+.12*(b/20); st.look.exposure*=c.k==='face'?.78:c.k==='fist'?.93:n===13?.9:c.k==='mass'?.9:1; st.look.bloom=(first?.6+1.6*Math.pow(1-clamp(f/.7),2):.5+.12*hit)+.25*(b/20); st.look.sat=1.1; st.look.vig=.28;
  }}};
// 书包是单独一张蒙皮网格：脱开绑定，绕肩膀整块上下颠、左右甩，比身子慢半拍
const _q=new THREE.Quaternion(),_e=new THREE.Euler(),_p=new THREE.Vector3();
function swingBag(H,b,k){ if(H._bagM===undefined){const l=H.root.children.filter(o=>o.isSkinnedMesh&&o!==H.mesh&&o.visible);H._bagM=(H.name==='kid'||H.name==='student'||H.name==='girl')&&l.length?l[0]:null;if(H._bagM){const M=H._bagM;M.frustumCulled=false;M.updateMatrixWorld=function(f){THREE.Mesh.prototype.updateMatrixWorld.call(this,f);this.bindMatrixInverse.copy(this.parent.matrixWorld).invert()}}}
  const m=H._bagM;if(!m)return;const y=H.dim.shoulderY*.93,p=_p.set(0,y,-.02);_e.set((.05+.10*Math.sin(b*6.283-1.1))*k,.10*Math.sin(b*Math.PI-.7)*k,.13*Math.sin(b*Math.PI-.5)*k);_q.setFromEuler(_e);
  m.quaternion.copy(_q);m.position.copy(p).sub(p.clone().applyQuaternion(_q));m.position.y+=.022*Math.sin(b*6.283-.9)*k;m.position.z-=.012*k }
