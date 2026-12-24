// 姿势、走、跑、反算手脚。全部绝对设置，只由传进来的数决定。
// 用法顺序：先 setPose / walk / run 摆好身体 → breathe / lookAt → 最后 ikArm / ikLeg。
// 约定之外多给的：
//   P(C,name,opt)  opt 见各姿势；pose 里可带 feet:{L:[x,离地,z,脚俯仰,脚外撇],R}、hands:{L:[x,y,z(,肘朝向xyz)],R}（root 局部米），setPose 会自动反算，两边都有时 mixPose 直接插值，脚不飘。
//   ikArm 目标 = 掌心（不是手腕），opt.k 0..1 从当前姿势渐入；ikLeg 目标 = 脚踝，也有 k。
//   walk 的 opt.tired 0..1（累：低头、拖步、手不甩）；run 的 opt.arms=false 不设手臂；student 的 opt.glasses 0..1 扶眼镜程度（默认随 power 放开）。
//   palm(C,'L') 掌心世界坐标；chestPos(C) 胸口光世界坐标；seatY(C) 天然坐高；plant 脚踩地。
import * as THREE from 'three';
import {clamp,lerp,smooth,ss,seg,noise1,outBack,inCubic} from './util.js';
const J=['hips','spine','chest','neck','head','shL','elL','wrL','shR','elR','wrR','hipL','knL','anL','hipR','knR','anR'];
const PI=Math.PI, V3=THREE.Vector3, Q4=THREE.Quaternion, X=new V3(1,0,0), Y=new V3(0,1,0);
const v3=(x,y,z)=>new V3(x,y,z);

// ---------- 每个人的底子 ----------
// flare 手臂外张(避开身子) toe 脚外撇 wide 两脚宽 sp/ch/nk/hd 站姿躯干
const CH={
  kid:{flare:.16,toe:-.08,wide:1,sp:.02,ch:-.02,nk:.03,hd:.0,el:-.18},
  student:{flare:.1,toe:.3,wide:1,sp:.1,ch:.2,nk:.2,hd:-.24,el:-.14},
  girl:{flare:.1,toe:.08,wide:.85,sp:-.02,ch:-.03,nk:.04,hd:0,el:-.16},
  dad:{flare:.2,toe:.24,wide:1.15,sp:-.05,ch:.1,nk:.12,hd:-.08,el:-.24},
  aunt:{flare:.3,toe:.2,wide:1.05,sp:.03,ch:.06,nk:.06,hd:-.06,el:-.34},
  _:{flare:.13,toe:.14,wide:1,sp:0,ch:.03,nk:.05,hd:-.03,el:-.2},
};
const ch=C=>CH[C.name]||CH._;
const LIKE={courier:'girl',nurse:'girl',worker:'dad',coder:'student',musician:'student',teen:'kid',elder:'aunt',office:'girl'};
const styleOf=(C,s)=>{s=s||C.name;return ['kid','student','girl','dad','aunt'].includes(s)?s:(LIKE[s]||'girl')};

function geo(C){ // 从骨架量出来的尺寸，存一次
  if(C._mo)return C._mo; const j=C.j,d=C.dim; const l1=j.knL.position.length(),l2=j.anL.position.length();
  const g=C._mo={l1,l2,Lg:l1+l2,fh:d.footH,fl:d.footL,hx:Math.abs(j.hipL.position.x),hy:j.hipL.position.y,lb:d.footL*.56,lh:d.footL*.26,
    a1:j.elL.position.length(),a2:j.wrL.position.length(),hipH:d.hipH,bum:d.bum||d.height*.062,sh:{L:j.shL.position.clone(),R:j.shR.position.clone()},back:C.back?C.back.position.clone():null};
  bagRig(C,g);
  g.stand=(g.Lg*.995+g.fh-g.hy)/g.hipH; return g; }
// 书包单独挂一根骨头（胸的子级），跑起来才颠得动；找不到就算了
function bagRig(C,g){try{const ms=C.root.children.filter(o=>o.isSkinnedMesh),v0=ms.map(m=>m.visible);C.bag(false);const a=ms.map(m=>m.visible);C.bag(true);const bag=ms.find((m,i)=>m.visible!==a[i]);ms.forEach((m,i)=>m.visible=v0[i]);if(!bag)return;
  const sk=bag.skeleton,i=sk.bones.indexOf(C.j.chest);if(i<0)return;const b=new THREE.Bone();C.j.chest.add(b);const bs=sk.bones.slice();bs[i]=b;bag.bind(new THREE.Skeleton(bs,sk.boneInverses.map(m=>m.clone())),bag.bindMatrix.clone());g.bag=b;g.bagP=(C.back?C.back.position.y:0)+C.dim.height*.07}catch(e){}}
const setBag=(g,y,r)=>{const b=g.bag;if(!b)return;b.rotation.set(r,0,0);b.position.set(0,y+g.bagP*(1-Math.cos(r)),-g.bagP*Math.sin(r))};
const basePos=C=>{const g=geo(C);C.j.shL.position.copy(g.sh.L);C.j.shR.position.copy(g.sh.R);if(g.back)C.back.position.copy(g.back);setBag(g,0,0);if(C.tail)C.tail.rotation.set(0,0,0);if(C._ran){C._ran=0;C.grip&&C.grip('both',.22)}};

// ---------- 反算 ----------
const _m=new THREE.Matrix4();
function rel(C,o){const m=new THREE.Matrix4();while(o&&o!==C.root){o.updateMatrix();m.premultiply(o.matrix);o=o.parent}return m}
// 两段反算（root 局部）。sg=+1 膝（往后折），-1 肘（往前折）
function solve2(C,up,lo,l1,l2,T,pole,sg){
  const M=rel(C,up.parent),H=up.position.clone().applyMatrix4(M),Qp=new Q4().setFromRotationMatrix(_m.extractRotation(M));
  const d=T.clone().sub(H);let D=d.length();if(D<1e-5){d.set(0,-1,0);D=1e-3}else d.divideScalar(D);D=clamp(D,Math.abs(l1-l2)+.02,(l1+l2)*.9995);
  const p=pole.clone().addScaledVector(d,-pole.dot(d));if(p.lengthSq()<1e-6){p.set(0,.01,sg).addScaledVector(d,-d.z*sg)}p.normalize();
  const a=Math.acos(clamp((l1*l1+D*D-l2*l2)/(2*l1*D),-1,1)),be=PI-Math.acos(clamp((l1*l1+l2*l2-D*D)/(2*l1*l2),-1,1));
  const t1=d.clone().multiplyScalar(Math.cos(a)).addScaledVector(p,Math.sin(a));
  const ax=(sg>0?new V3().crossVectors(p,d):new V3().crossVectors(d,p)).normalize(),ay=t1.negate(),az=new V3().crossVectors(ax,ay).normalize();
  const Qu=new Q4().setFromRotationMatrix(_m.makeBasis(ax,ay,az)); up.quaternion.copy(Qp.invert().multiply(Qu)); lo.rotation.set(sg*be,0,0);
  return Qu.multiply(new Q4().setFromAxisAngle(X,sg*be)); // 下段朝向（root 局部）
}
function legLocal(C,S,ank,pitch=0,yaw=0,pole,roll=0){const j=C.j,g=geo(C),s=S==='L'?1:-1;
  const q=solve2(C,j['hip'+S],j['kn'+S],g.l1,g.l2,ank,pole||v3(Math.sin(s*Math.abs(yaw)*.8+s*.03),0.02,1),1);
  j['an'+S].quaternion.copy(q.invert().multiply(new Q4().setFromEuler(new THREE.Euler(pitch,s*yaw,s*roll,'YXZ'))))}
function armLocal(C,S,T,pole,hand,wrist){const j=C.j,g=geo(C),s=S==='L'?1:-1,wr=j['wr'+S]; if(hand)wr.rotation.set(...hand);
  const hp=wrist?v3(0,0,0):C['hand'+S].position.clone().applyQuaternion(wr.quaternion); const p=pole||v3(s*.45,-.6,-.55); let t=T.clone();
  for(let i=0;i<8;i++){const q=solve2(C,j['sh'+S],j['el'+S],g.a1,g.a2,t,p,-1);t=T.clone().sub(hp.clone().applyQuaternion(q))} }
const toLocal=(C,w)=>{C.root.updateWorldMatrix(true,false);return C.root.worldToLocal(w.isVector3?w.clone():v3(...w))};
const dirLocal=(C,d)=>{if(!d)return null;const q=C.root.getWorldQuaternion(new Q4()).invert();return v3(...(d.isVector3?d.toArray():d)).applyQuaternion(q)};
const blendQ=(C,names,k,f)=>{const q0=names.map(n=>C.j[n].quaternion.clone());f();if(k<1)names.forEach((n,i)=>{const q=C.j[n].quaternion.clone();C.j[n].quaternion.copy(q0[i]).slerp(q,k)})};
export function ikArm(C,S,world,{pole,hand,k=1,wrist=false}={}){k=clamp(k);if(k<=0)return;const T=toLocal(C,world);blendQ(C,['sh'+S,'el'+S,'wr'+S],k,()=>armLocal(C,S,T,dirLocal(C,pole),hand,wrist));C.root.updateWorldMatrix(false,true)}
export function ikLeg(C,S,world,{pole,foot=0,yaw=.1,k=1}={}){k=clamp(k);if(k<=0)return;const T=toLocal(C,world);blendQ(C,['hip'+S,'kn'+S,'an'+S],k,()=>legLocal(C,S,T,foot,yaw,dirLocal(C,pole)));C.root.updateWorldMatrix(false,true)}
export const palm=(C,S)=>C['hand'+S].getWorldPosition(new V3());
export const chestPos=C=>C.glowPos.getWorldPosition(new V3());

// ---------- 姿势 ----------
const nz=a=>a||[0,0,0];
export function resetPose(C){geo(C);basePos(C);for(const n of J)C.j[n].rotation.set(0,0,0);C.j.hips.position.set(0,C.dim.hipH,0)}
export function setPose(C,p){const g=geo(C);basePos(C);for(const n of J){const a=p[n];a?C.j[n].rotation.set(a[0]||0,a[1]||0,a[2]||0):C.j[n].rotation.set(0,0,0)}
  const o=p.off||[0,0];C.j.hips.position.set(o[0],(p.y??1)*C.dim.hipH,o[1]);
  if(p.feet)for(const S of ['L','R']){const f=p.feet[S];if(f)plantFoot(C,S,f)}
  if(p.hands)for(const S of ['L','R']){const h=p.hands[S];if(h)armLocal(C,S,v3(h[0],h[1],h[2]),h.length>5?v3(h[3],h[4],h[5]):null,null)}
  return p}
// f=[x,离地,z,俯仰,外撇]：俯仰>0 踮脚（脚掌着地），<0 勾脚（脚跟着地）
function plantFoot(C,S,f){const g=geo(C),r=foot2(g,f[2],f[3]||0);legLocal(C,S,v3(f[0],r.y+(f[1]||0),r.z),f[3]||0,f[4]??ch(C).toe)}
function foot2(g,za,th){const c=Math.cos(th),s=Math.sin(th);return th>=0?{y:g.fh*c+g.lb*s,z:za+g.lb+g.fh*s-g.lb*c}:{y:g.fh*c-g.lh*s,z:za-g.lh+g.fh*s+g.lh*c}}
export function snapPose(C){const p={y:C.j.hips.position.y/C.dim.hipH,off:[C.j.hips.position.x,C.j.hips.position.z]};for(const n of J){const r=C.j[n].rotation;p[n]=[r.x,r.y,r.z]}return p}
const lz=(a,b,k)=>a.map((v,i)=>lerp(v,b[i]??v,k));
const wrapTo=(a,b)=>b.map((v,i)=>{let d=v-a[i];while(d>PI)d-=2*PI;while(d<-PI)d+=2*PI;return a[i]+d});
export function mixPose(a,b,k){k=clamp(k);if(k<=0)return a;if(k>=1)return b;const p={y:lerp(a.y??1,b.y??1,k),off:lz(a.off||[0,0],b.off||[0,0],k)};
  for(const n of J)if(a[n]||b[n]){const A=nz(a[n]);p[n]=lz(A,wrapTo(A,nz(b[n])),k)}
  for(const f of ['feet','hands'])if(a[f]&&b[f]){p[f]={};for(const S of ['L','R'])if(a[f][S]&&b[f][S])p[f][S]=lz(a[f][S],b[f][S],k)}
  return p}
// b 当增量：角度 a+b*k；b.y 写相对 1 的倍率
export function addPose(a,b,k=1){const p={...a,y:(a.y??1)+((b.y??1)-1)*k,off:(a.off||[0,0]).map((v,i)=>v+(b.off?.[i]||0)*k)};for(const n of J)if(b[n]){const A=nz(a[n]);p[n]=[0,1,2].map(i=>(A[i]||0)+(b[n][i]||0)*k)}return p}

const trunk=(C,k=1)=>{const c=ch(C);return {spine:[c.sp*k,0,0],chest:[c.ch*k,0,0],neck:[c.nk*k,0,0],head:[c.hd*k,0,0]}};
const hang=(C,x=0,el)=>{const c=ch(C);return {shL:[x,-.12,c.flare],shR:[x,.12,-c.flare],elL:[el??c.el,0,0],elR:[el??c.el,0,0],wrL:[0,0,-c.flare*.4],wrR:[0,0,c.flare*.4]}};
const feetAt=(C,zl,zr,w=1,o={})=>{const g=geo(C),c=ch(C),x=g.hx*c.wide*w;return {L:[x,o.yl||0,zl,o.pl||0,o.tl??c.toe],R:[-x,o.yr||0,zr,o.pr||0,o.tr??c.toe]}};
export const seatY=C=>{const g=geo(C);return g.fh+g.l2-g.bum-g.hy+.005};
const hipSit=(C,seat)=>(seat+geo(C).bum);
function sitBase(C,o={}){const g=geo(C),c=ch(C),seat=o.seat??seatY(C),h=hipSit(C,seat),hipY=h+g.hy; // 膝高
  const lift=Math.max(0,hipY-g.l2-g.fh-.03),z=(o.legZ??0)+g.l1*(lift?.97:.99)+(lift?-.06*g.l2:.02); // 椅子高了脚就悬着
  return {seat,h,p:{y:h/g.hipH,feet:feetAt(C,z,z-(o.stagger??.03),1.05,{yl:lift,yr:lift,pl:lift?.25:0,pr:lift?.2:0,tl:c.toe*.7,tr:c.toe*.7})}}}
const RAW={
  stand:(C,o={})=>({y:geo(C).stand*.992,off:[.012,0],hips:[0,0,.018],...trunk(C),...hang(C,.03),feet:feetAt(C,.02,-.03)}),
  // 累：肩塌、背弯、头沉、膝盖微软
  slump:(C,o={})=>({y:geo(C).stand*.965,off:[.02,-.01],hips:[.06,0,.03],spine:[.16+ch(C).sp,0,-.02],chest:[.24+ch(C).ch*.6,0,0],neck:[.3,0,.02],head:[.18,0,.03],
    shL:[-.18,-.2,ch(C).flare*.9],shR:[-.18,.2,-ch(C).flare*.9],elL:[-.12,0,0],elR:[-.12,0,0],feet:feetAt(C,.03,-.03)}),
  // opt.seat 坐面高（离地米），不给就用脚能踩实的高度；opt.lean 前倾
  sitChair:(C,o={})=>{const {p}=sitBase(C,o),g=geo(C),l=o.lean??.08,hy=p.y*g.hipH;return {...p,hips:[-.04,0,0],spine:[l+ch(C).sp*.5,0,0],chest:[l*.8+ch(C).ch*.6,0,0],neck:[.08,0,0],head:[0,0,0],
    hands:{L:[g.hx*1.25,hy+g.bum*1.05,g.l1*.68,.7,-.2,-.7],R:[-g.hx*1.25,hy+g.bum*1.05,g.l1*.62,-.7,-.2,-.7]},wrL:[.1,0,0],wrR:[.1,0,0]}},
  // 地上屈腿坐，手搭在膝盖上；opt.one=true 一条腿伸直一点
  sitFloor:(C,o={})=>{const g=geo(C),h=g.bum,k=g.Lg;const zl=k*.6,zr=o.one?k*.86:k*.55;return {y:h/g.hipH,hips:[-.18,0,0],spine:[.28,0,0],chest:[.28,0,0],neck:[.12,0,0],head:[.04,0,0],
    feet:{L:[g.hx*1.15,0,zl,0,.12],R:[-g.hx*1.2,0,zr,o.one?-.25:0,.15]},hands:{L:[g.hx*1.0,h+g.l1*.74,k*.6,1,-.35,-.2],R:[-g.hx*.9,o.one?h+g.l1*.5:h+g.l1*.72,k*.57,-1,-.35,-.2]},wrL:[.35,0,0],wrR:[.35,0,0]}},
  // 开车坐：腿往前伸，背靠着，手搭方向盘；opt.seat, opt.wheel=[x,y,z] root 局部
  sitDrive:(C,o={})=>{const g=geo(C),seat=o.seat??.3,h=hipSit(C,seat),w=o.wheel||[0,h+.36,g.a1+g.a2*.62];const z=Math.sqrt(Math.max(.01,(g.Lg*.93)**2-(h+g.hy-g.fh)**2));
    return {y:h/g.hipH,hips:[-.24,0,0],spine:[.08,0,0],chest:[.14,0,0],neck:[.12,0,0],head:[.06,0,0],feet:{L:[g.hx*1.2,0,z*.93,-.35,.15],R:[-g.hx*.9,0,z,-.5,.05]},
    hands:{L:[w[0]+.17,w[1]+.06,w[2],.7,-.7,-.1],R:[w[0]-.17,w[1]+.04,w[2],-.7,-.7,-.1]},wrL:[-.3,0,0],wrR:[-.3,0,0]}},
  // 蹲：opt.k 0..1 蹲多深；手垂在膝前
  crouch:(C,o={})=>{const g=geo(C),k=o.k??1,low=(g.fh+g.Lg*.33)/g.hipH;return {y:lerp(g.stand,low,k),off:[0,-g.Lg*.2*k],hips:[.42*k,0,0],spine:[.32*k,0,0],chest:[.26*k,0,0],neck:[-.2*k,0,0],head:[-.18*k,0,0],
    feet:{L:[g.hx*1.3,0,.1*g.Lg*k,0,.25],R:[-g.hx*1.3,0,-.16*g.Lg*k,.75*k,.2]},shL:[-1.0*k,-.1,.22],shR:[-1.0*k,.1,-.22],elL:[-.5,0,0],elR:[-.5,0,0]}},
  // 单膝蹲着修车：右膝点地，左脚踩实
  kneelOne:(C,o={})=>{const g=geo(C),kr=g.l1*.17,h=g.l1*.97+kr-g.hy;const zk=-g.l1*.16;return {y:h/g.hipH,hips:[.16,0,0],spine:[.26,0,0],chest:[.24,0,0],neck:[.02,0,0],head:[-.02,0,0],
    feet:{L:[g.hx*1.55,0,g.l1*.92,0,.2],R:[-g.hx*1.1,0,zk-g.l2*.9,1.25,.05]},shL:[-.95,-.25,.12],shR:[-.8,.25,-.15],elL:[-.9,0,0],elR:[-1.05,0,0]}},
  // 推车：身子压上去，前腿弓后腿蹬。手一般再用 ikArm 贴到车把。opt.k 用力 0..1，opt.h 车把高
  push:(C,o={})=>{const g=geo(C),k=o.k??1,h=o.h??C.dim.hipH*1.08,y=lerp(.95,.8,k);const a=g.a1+g.a2;return {y,off:[0,-.03],hips:[.3*k+.06,0,0],spine:[.22*k,0,0],chest:[.14*k,0,0],neck:[-.2*k,0,0],head:[-.22*k,0,0],
    feet:{L:[g.hx*1.1,0,g.Lg*.2,0,.12],R:[-g.hx*1.1,0,-g.Lg*(.2+.36*k),.35+.4*k,.12]},hands:{L:[C.dim.shoulderW*.42,h,.2+a*.72+.12*k,.8,-.6,-.1],R:[-C.dim.shoulderW*.42,h,.2+a*.72+.12*k,-.8,-.6,-.1]},wrL:[-.9,0,0],wrR:[-.9,0,0]}},
  // 趴桌：opt.seat, opt.desk 桌面高；opt.k 0 直坐 → 1 趴下；opt.side 脸转向 +1左 -1右
  sleepDesk:(C,o={})=>{const {p,h}=sitBase(C,o),g=geo(C),k=o.k??1,sd=o.side??1,desk=o.desk??(h+C.dim.height*.13);return {...p,hips:[.2*k,0,0],spine:[.5*k,0,0],chest:[.42*k,0,0],neck:[.2*k,.38*sd*k,0],head:[.02*k,.85*sd*k,-.1*sd*k],
    hands:{L:[-.03,desk+.06,g.l1*.72+(g.a1+g.a2)*.6,1,-.08,0],R:[.03,desk+.06,g.l1*.6+(g.a1+g.a2)*.5,-1,-.08,0]},wrL:[0,0,0],wrR:[0,0,0]}},
  // 侧睡：root 放床面，头朝 -X，脸朝 +Z，右侧身子在下
  lie:(C,o={})=>{const g=geo(C);return {y:Math.max(C.dim.shoulderW*.42,g.hx+C.dim.height*.045)/g.hipH,hips:[.05,.06,PI/2],spine:[.16,0,-.02],chest:[.2,0,0],neck:[.2,0,-.12],head:[.12,0,-.06],
    hipL:[-1.05,0,-Math.min(.35,g.hx*1.5/g.l1)],knL:[1.35,0,0],anL:[.35,0,0],hipR:[-.7,0,-.02],knR:[1.05,0,0],anR:[.4,0,0],shL:[-1.05,-.5,-.1],elL:[-1.35,0,0],shR:[-1.25,.3,.15],elR:[-1.9,0,0],wrL:[.1,0,0],wrR:[0,0,0]}},
  // 和面：opt.b 拍数（每拍压一下，整拍压到底）；opt.h 案板面高；opt.z 面团离身子多远
  knead:(C,o={})=>{const g=geo(C),b=o.b??0,f=b-Math.floor(b),pr=f<.45?1-smooth(f/.45):smooth((f-.45)/.55),H=o.h??C.dim.hipH*1.12,z=o.z??(g.a1+g.a2)*.78;const tw=Math.sin(PI*b)*.06;
    return {y:geo(C).stand*lerp(.985,.955,pr),off:[tw*.25,-.05+.03*pr],hips:[.1+.07*pr,tw*.4,0],spine:[.16+.08*pr,0,0],chest:[.2+.1*pr,tw,0],neck:[.2,0,0],head:[.16-.06*pr,-tw,0],feet:feetAt(C,.1,-.1,1.1),
      hands:{L:[.075,H+.05+.055*(1-pr),z-.06+.08*pr,.9,-.1,-.3],R:[-.075,H+.05+.055*(1-pr),z-.06+.08*pr,-.9,-.1,-.3]},wrL:[-.75-.3*pr,0,0],wrR:[-.75-.3*pr,0,0]}},
  // 坐着看书写字：opt.seat, opt.desk
  readBook:(C,o={})=>{const {p,h}=sitBase(C,o),g=geo(C),desk=o.desk??(h+C.dim.height*.13);return {...p,hips:[.04,0,0],spine:[.18+ch(C).sp*.5,0,0],chest:[.2+ch(C).ch*.6,0,0],neck:[.2,0,0],head:[.13,0,0],
    hands:{L:[.15,desk+.05,g.l1*.98,1,-.3,-.35],R:[-.12,desk+.055,g.l1*.94,-1,-.3,-.35]},wrL:[.05,0,0],wrR:[.05,0,0]}},
};
export const POSE=RAW;
const HAS=C=>{const k=snapPose(C);return k};
// 取姿势：把脚手反算完，返回带全部角度的 pose（可放心 mix/add），不动 C 当前样子
export function P(C,name,opt){const f=typeof name==='string'?RAW[name]:name;const raw=typeof f==='function'?f(C,opt):f;const old=HAS(C);setPose(C,raw);const s=snapPose(C);if(raw.feet)s.feet=raw.feet;if(raw.hands)s.hands=raw.hands;const {feet,hands,...o}=old;setPoseRaw(C,old);return s}
function setPoseRaw(C,p){for(const n of J)C.j[n].rotation.set(...p[n]);C.j.hips.position.set(p.off[0],p.y*C.dim.hipH,p.off[1])}

// ---------- 步态公用 ----------
const her=(p0,m0,p1,m1,x,h)=>{const x2=x*x,x3=x2*x;return (2*x3-3*x2+1)*p0+(x3-2*x2+x)*h*m0+(-2*x3+3*x2)*p1+(x3-x2)*h*m1};
// G:{S步长,c支撑占几步,zL落脚点,thL落地俯仰,thO离地俯仰,flat,rise,keys:[[q,z,y,th]..](z,y 米)}  t∈[0,2) 离上次落地几步
function stance(g,G,t){const u=t/G.c;const th=u<G.flat?G.thL*(1-smooth(u/G.flat)):u>G.rise?G.thO*Math.pow((u-G.rise)/(1-G.rise),1.7):0;const f=foot2(g,G.zL-G.S*t,th);return [f.z,f.y,th]}
function footAt(g,G,t){ if(t<G.c)return [...stance(g,G,t),1];
  const T=2-G.c,q=(t-G.c)/T; if(!G._k){const e=1e-3,a=stance(g,G,G.c),a0=stance(g,G,G.c-e),b=stance(g,G,0),k=[[0,...a],...G.keys,[1,...b]];
    const m=k.map((p,i)=>i===0?[0,1,2].map(n=>(a[n]-a0[n])/e*T*[.8,.7,.6][n]):i===k.length-1?[-G.S*T*(G.pull??.55),G.vy??-.25*g.Lg,0]:[1,2,3].map(n=>(k[i+1][n]-k[i-1][n])/(k[i+1][0]-k[i-1][0])));G._k=k;G._m=m}
  const k=G._k,m=G._m;let i=0;while(i<k.length-2&&q>k[i+1][0])i++;const h=k[i+1][0]-k[i][0],x=(q-k[i][0])/h;return [0,1,2].map(n=>her(k[i][n+1],m[i][n],k[i+1][n+1],m[i+1][n],x,h)).concat(0)}
const mod=(x,m)=>((x%m)+m)%m;
const bump=(x,c,w)=>{let d=mod(x-c+.5,1)-.5;return Math.exp(-d*d/w)}; // 每拍一下，首尾接得上
// 髋最高能到多少，支撑腿才够得着：给落脚/离地的 [z,y]
const reachH=(g,z,y,r)=>y+Math.sqrt(Math.max(.02,(g.Lg*r)**2-z*z))-g.hy;
function legs(C,G,u,o){const g=geo(C),T={};let drop=0;
  for(const S of ['L','R']){const t=mod(u-(S==='L'?0:1),2),f=footAt(g,G,t),s=S==='L'?1:-1,sw=f[3]?0:Math.sin(PI*(t-G.c)/(2-G.c));T[S]={f,x:s*(g.hx*o.wide+sw*o.kick),yaw:o.toe+sw*(o.swYaw||0),st:f[3]};
    if(f[3]){const M=rel(C,C.j['hip'+S].parent),H=C.j['hip'+S].position.clone().applyMatrix4(M);const dx=H.x-T[S].x,dz=H.z-f[0];const mx=f[1]+Math.sqrt(Math.max(.01,(g.Lg*.998)**2-dx*dx-dz*dz));drop=Math.max(drop,H.y-mx)}}
  C.j.hips.position.y-=drop; for(const S of ['L','R']){const {f,x,yaw}=T[S],s=S==='L'?1:-1;legLocal(C,S,v3(x,Math.max(f[1],g.fh*.9),f[0]),f[2],yaw,v3(s*(Math.sin(Math.abs(yaw))*.6*Math.sign(yaw||1)+(o.knee||0)),.0,1))}}

// ---------- 跑 ----------
// S 步长/腿长  c 着地占一拍  sq 着地压缩  fl 腾空高  lean 前倾  arm 摆臂 el 肘弯  fl2 臂外张  kd 提膝  hk 后踢  tw 扭转
const RUN={
  kid:    {S:1.66,c:.55,sq:.085,fl:.085,lean:.3,arm:.95,el:-1.15,out:.42,kd:1.0,hk:1.1,tw:.2,roll:.07,sway:.02,wide:.75,toe:-.06,kick:.05,swYaw:.25,knee:.05,head:.05,land:-.05,flop:.5},
  student:{S:1.62,c:.54,sq:.075,fl:.07,lean:.32,arm:.8,el:-1.35,out:.26,kd:1.05,hk:1.0,tw:.17,roll:.055,sway:.015,wide:.8,toe:.32,kick:.07,swYaw:.18,knee:.16,head:.04,land:-.22,flop:.3},
  girl:   {S:1.6,c:.52,sq:.05,fl:.055,lean:.34,arm:.92,el:-1.62,out:.12,kd:1.08,hk:1.12,tw:.15,roll:.035,sway:.008,wide:.42,toe:.03,kick:0,swYaw:0,knee:0,head:.012,land:.05,flop:.12},
  dad:    {S:1.42,c:.63,sq:.105,fl:.035,lean:.38,arm:.74,el:-1.48,out:.3,kd:.86,hk:.8,tw:.2,roll:.085,sway:.034,wide:1.05,toe:.2,kick:.015,swYaw:.05,knee:.1,head:.03,land:-.12,flop:.06},
  aunt:   {S:1.3,c:.6,sq:.075,fl:.045,lean:.21,arm:.55,el:-1.55,out:.62,kd:.8,hk:.78,tw:.3,roll:.12,sway:.036,wide:.95,toe:.22,kick:.05,swYaw:.12,knee:.1,head:.05,land:-.03,flop:.18},
};
export const runStep=(C,style)=>RUN[styleOf(C,style)].S*geo(C).Lg;
export const stepLen=(C,kind='walk',style)=>kind==='run'?runStep(C,style):WALK[styleOf(C,style)].S*geo(C).Lg;
export function run(C,beats,{style,stepLen:SL,power=.85,arms=true,glasses,seed=0}={}){
  const g=geo(C),R=RUN[styleOf(C,style)],nm=styleOf(C,style),L=g.Lg,S=SL||R.S*L,p=clamp(power),u=beats,pw=lerp(.72,1.08,p);
  const c=clamp(Math.min(R.c,.9*L/S),.38,.72), zL=S*c*lerp(.4,.34,p);
  const G={S,c,zL,thL:R.land,thO:lerp(.75,1.0,p),flat:.22,rise:.42,pull:.6};
  const kd=R.kd*pw,hk=R.hk*lerp(.78,1.05,p);
  G.keys=[[.25,-.56*L,.40*L*hk,1.25],[.49,-.1*L,.45*L*hk*.96+.02*L,.72],[.71,.36*L*kd,.27*L*kd,.12],[.9,zL+.09*L,.065*L,Math.min(0,R.land)-.04]].map(k=>[k[0],k[1],k[2]+g.fh,k[3]]);
  // 骨盆高度：落地→压到底→蹬起→腾空
  const f0=stance(g,G,0),f1=stance(g,G,c),hS=g.stand*g.hipH;const h0=Math.min(reachH(g,f0[0],f0[1],.965),hS*.96),h1=Math.min(reachH(g,f1[0],f1[1],.992),hS*.985);
  const sq=R.sq*L*lerp(.8,1.15,p),fl=R.fl*L*lerp(.7,1.15,p),hm=Math.min(h0,h1)-sq,x=mod(u,1),v=4*fl/(1-c),m=c*.4,vL=-v+(h0-h1)/(1-c),vO=v+(h0-h1)/(1-c);
  const Hf=x=>x<m?her(h0,vL,hm,0,x/m,m):x<c?her(hm,0,h1,vO,(x-m)/(c-m),c-m):lerp(h1,h0,(x-c)/(1-c))+fl*4*((x-c)/(1-c))*(1-(x-c)/(1-c)),H=Hf(x);
  { // 落地前腿别绷直弹一下：脚跟着髋一起往下落
    const T=2-c;G.vy=Math.min(-.2*L,vL*T*.85);for(const qk of [2,3]){const K=G.keys[qk],hh=Hf(mod(c+K[0]*T,1))+g.hy;K[2]=Math.max(K[2],hh-Math.sqrt(Math.max(.01,(.95*L)**2-K[1]*K[1])))}}
  const mh=(hm+(h0+h1)/2)/2,bob=(H-mh)/Math.max(.02,sq+fl); // 约 -.6..+.8
  const cs=Math.cos(PI*u),cm=Math.cos(PI*(u-.3)),lag=Math.cos(PI*(u-.1)); // cs=+1：左脚落地
  const lean=R.lean*lerp(.55,1.1,p),hit=bump(x,.16,.012),ns=(f,s)=>noise1(u*f+17,s+seed*7);
  const tw=R.tw*pw,rl=R.roll,j=C.j; basePos(C); for(const n of J)j[n].rotation.set(0,0,0);
  j.hips.position.set(R.sway*L*2*cm,H,0);
  j.hips.rotation.set(lean*.4,-tw*.75*cs,rl*cm);
  const chY=tw*1.05*lag;
  j.spine.rotation.set(lean*.35+hit*.05*(1+R.sq*4),(chY+tw*.75*cs)*.5,-rl*1.0*cm);
  j.chest.rotation.set(lean*.35+ch(C).ch*.25+hit*.04,(chY+tw*.75*cs)*.5,-rl*.55*cm);
  const tot=lean*1.1+ch(C).ch*.25+hit*.09;
  j.neck.rotation.set(-tot*.4+R.head*hit*1.2,-chY*.5,rl*.3*cm);
  j.head.rotation.set(-tot*.5+R.head*(hit*.8-.3)+.02*ns(.7,3),-chY*.5+.05*ns(.4,4)*R.flop,rl*.25*cm+R.head*.6*cm);
  legs(C,G,u,{wide:R.wide,kick:R.kick*L,toe:R.toe,swYaw:R.swYaw,knee:R.knee});
  // 肩膀上下颠，书包慢半拍
  const jig=Math.cos(2*PI*(u-.33));j.shL.position.y+=.012*L*jig*(1+R.flop);j.shR.position.y+=.012*L*jig*(1+R.flop);
  if(g.back)C.back.position.set(g.back.x+.012*L*Math.sin(PI*(u-.2))*(1+R.flop),g.back.y+.05*L*Math.cos(2*PI*(u-.45))*(.4+R.flop),g.back.z);
  {const w=.5+.5*Math.cos(2*PI*(u-.92)),f=(.35+R.flop*1.3)*p;setBag(g,(w*.05-.012)*L*f,(.03+.2*Math.pow(w,1.5))*f)}
  if(arms)for(const Sd of ['L','R']){const s=Sd==='L'?1:-1,a=-s*Math.cos(PI*(u-.05)),a2=-s*Math.cos(PI*(u-.17)); // a=+1 手在最前
    const A=R.arm*lerp(.6,1.1,p),fl1=R.flop,wob=ns(.9,s+9)*fl1;
    let sx=.22*A-(A*.86)*a-(a>0?.12*a*a:0),out=R.out+.12*fl1*Math.cos(2*PI*(u-.4))+wob*.35-(a>0?.03*a:0),inn=.04+.1*Math.max(0,a);
    let el=R.el-.34*a2*(1-fl1*.4)+(fl1>.4?.45*Math.cos(2*PI*(u-.55)+s):0)-.06*hit;
    if(nm==='aunt'){sx=.1-.62*a*A/.6*.8;inn=.4+.06*a;el=-1.5-.16*a2}
    if(nm==='dad'){inn+=.06;el-=.06*(a>0?a:0)}
    if(nm==='kid'){sx-=.25;inn=-.15+.3*Math.max(0,a)}
    j['sh'+Sd].rotation.set(sx,-s*inn,s*out);j['el'+Sd].rotation.set(clamp(el,-2.3,-.1),0,0);j['wr'+Sd].rotation.set(.12*a2+fl1*.45*Math.cos(2*PI*(u-.62)+s),0,-s*.1)}
  if(arms&&nm==='student'){const k=glasses??(1-ss(p,.55,.9));if(k>0){const M=rel(C,j.head),hr=C.dim.headR;const e=v3(-hr*1.0,hr*(C.dim.eyeY??.95)-hr*.14,hr*.74).applyMatrix4(M);blendQ(C,['shR','elR','wrR'],smooth(k),()=>armLocal(C,'R',e,v3(-.8,-.5,.25),[-.35,0,.2]))}}
  if(C.grip)C.grip('both',nm==='kid'?.35:nm==='dad'?.95:.75);C._ran=1;
  if(C.tail)C.tail.rotation.set(.35*lerp(.6,1.1,p)+.32*Math.cos(2*PI*(u-.52)),0,.3*Math.cos(PI*(u-.35)));
  return snapPose(C)}

// ---------- 走 ----------
const WALK={
  kid:    {S:.8,c:1.2,bob:.03,lift:.13,lean:.04,arm:.55,el:-.35,out:.2,tw:.1,roll:.05,sway:.02,wide:.8,toe:-.06,thL:-.28,head:.02},
  student:{S:.75,c:1.24,bob:.03,lift:.11,lean:.09,arm:.3,el:-.25,out:.1,tw:.08,roll:.035,sway:.018,wide:.85,toe:.34,thL:-.3,head:.05},
  girl:   {S:.78,c:1.2,bob:.022,lift:.1,lean:.05,arm:.46,el:-.3,out:.09,tw:.12,roll:.05,sway:.014,wide:.4,toe:.05,thL:-.32,head:.01},
  dad:    {S:.7,c:1.26,bob:.026,lift:.085,lean:.08,arm:.34,el:-.35,out:.22,tw:.11,roll:.07,sway:.034,wide:1.1,toe:.26,thL:-.24,head:.02},
  aunt:   {S:.68,c:1.22,bob:.03,lift:.1,lean:.06,arm:.42,el:-.62,out:.36,tw:.16,roll:.11,sway:.04,wide:1,toe:.24,thL:-.18,head:.03},
};
export function walk(C,dist,{style,amp=1,tired=0,arms=true,stepLen:SL}={}){
  const g=geo(C),W=WALK[styleOf(C,style)],L=g.Lg,S=SL||W.S*L,u=dist/S,c=W.c,q=clamp(tired),A=amp*(1-.55*q),cc=ch(C);
  const G={S,c,zL:S*c*.455,thL:W.thL*(1-.6*q),thO:.85-.25*q,flat:.2,rise:.52,pull:.5,vy:-.1*L};const lf=W.lift*L*(1-.5*q)*Math.min(1.3,.5+.5*amp);
  const a0=stance(g,G,c);G.keys=[[.3,a0[0]*.62,a0[1]+lf*.55,.62],[.58,.1*L,g.fh+lf*.75,.12],[.85,G.zL*.95,g.fh+lf*.55,G.thL*1.1]];
  const f0=stance(g,G,0),hS=g.stand*g.hipH,h0=Math.min(reachH(g,f0[0],f0[1],.99),hS*.985)-.02*L*q,up=Math.max(W.bob*L,(hS*.992-h0)*.82);
  const x=u,cs=Math.cos(PI*u),cm=Math.cos(PI*(u-.45)),H=h0+up*(1-.35*q)*(.5-.5*Math.cos(2*PI*(x-.06))),hit=bump(x,.14,.014)*A;
  const j=C.j;basePos(C);for(const n of J)j[n].rotation.set(0,0,0);j.hips.position.set(W.sway*L*1.6*cm,Math.min(H,g.stand*g.hipH),0);
  const tw=W.tw*A,rl=W.roll*lerp(.5,1,A),ln=W.lean,chY=tw*Math.cos(PI*(u-.08));
  j.hips.rotation.set(ln*.4,-tw*.8*cs,rl*cm);j.spine.rotation.set(ln*.4+cc.sp+.14*q,(chY+tw*.8*cs)*.5,-rl*.9*cm);j.chest.rotation.set(ln*.2+cc.ch+.2*q+hit*.015,(chY+tw*.8*cs)*.5,-rl*.5*cm);
  j.neck.rotation.set(cc.nk-ln*.4+.24*q+W.head*hit,-chY*.5,rl*.25*cm);j.head.rotation.set(cc.hd-ln*.4+.2*q+W.head*hit*.6,-chY*.5,rl*.2*cm+(W.roll>.1?.03*cm:0));
  legs(C,G,u,{wide:W.wide,kick:0,toe:W.toe,knee:.03+Math.max(0,W.toe)*.25});
  if(arms)for(const Sd of ['L','R']){const s=Sd==='L'?1:-1,a=-s*Math.cos(PI*(u-.06)),a2=-s*Math.cos(PI*(u-.22));
    j['sh'+Sd].rotation.set(.06-W.arm*A*a-.12*q,-s*(.12+.12*Math.max(0,a)+.1*q),s*(Math.max(W.out,cc.flare*.9)));j['el'+Sd].rotation.set(W.el*(1-.4*q)-.24*A*(a2+.4),0,0);j['wr'+Sd].rotation.set(.1*a2*A,0,-s*W.out*.3)}
  if(g.back)C.back.position.y=g.back.y+.012*L*A*Math.cos(2*PI*(u-.35));
  setBag(g,.006*L*A*(1+Math.cos(2*PI*(u-.8))),.03*A*(.5+.5*Math.cos(2*PI*(u-.8))));
  if(C.tail)C.tail.rotation.set(.06*Math.cos(2*PI*(u-.4))*A,0,.12*A*Math.cos(PI*(u-.6)));
  return snapPose(C)}

// ---------- 小动作 ----------
export function lookAt(C,world,k=1){k=clamp(k);if(k<=0)return;const j=C.j;C.root.updateWorldMatrix(true,true);const w=world.isVector3?world.clone():v3(...world),par=j.neck.parent;
  const h=j.head.getWorldPosition(new V3());par.worldToLocal(h);const t=par.worldToLocal(w).sub(h);const yaw=clamp(Math.atan2(t.x,t.z),-1.25,1.25),pit=clamp(-Math.atan2(t.y,Math.hypot(t.x,t.z)),-.75,.8);
  const mixr=(o,x,y,z)=>o.rotation.set(lerp(o.rotation.x,x,k),lerp(o.rotation.y,y,k),lerp(o.rotation.z,z,k));mixr(j.neck,pit*.42,yaw*.4,0);mixr(j.head,pit*.58,yaw*.6,yaw*.06);C.root.updateWorldMatrix(false,true)}
// t 秒。amp 1 平静，2 喘
export function breathe(C,t,amp=1){const w=2*PI*(.24+.1*Math.max(0,amp-1)),s=Math.sin(t*w),s2=Math.sin(t*w-.5),j=C.j,g=geo(C);j.chest.rotation.x-=.018*amp*s;j.spine.rotation.x-=.008*amp*s2;j.neck.rotation.x+=.016*amp*s2;
  j.shL.position.y=g.sh.L.y+.008*amp*s*C.dim.height/1.6;j.shR.position.y=g.sh.R.y+.008*amp*s*C.dim.height/1.6;j.shL.rotation.z+=.012*amp*s;j.shR.rotation.z-=.012*amp*s;j.head.rotation.y+=.02*noise1(t*.4,5);j.head.rotation.z+=.014*noise1(t*.33,6)}
// 打瞌睡：每 period 拍一轮，在第 hit 拍（整拍）磕到底=1，惊一下弹回。只返回曲线，不动 C
export function nodOff(C,b,{period=4,hit=3}={}){const f=mod(b,period);if(f<hit){const x=f/hit;return clamp(.1*smooth(x*3)+.22*smooth(seg(x,.25,.5))-.1*smooth(seg(x,.52,.62))+.78*inCubic(seg(x,.58,1)),0,1)}const e=(f-hit)/(period-hit);return e<.12?1-.1*Math.sin(e/.12*PI):lerp(1,0,clamp(outBack(seg(e,.12,.62),1.2),0,1.06))}
