// s3_egg / s3_pick 共用：世界坐标、光沿手臂走、手掌对准目标
import * as THREE from 'three'; import {seg,ss,clamp} from '../util.js'; import {flyLight} from '../fx.js'; import {ikArm} from '../motion.js';
export const wp=o=>{o.updateWorldMatrix(true,false);return new THREE.Vector3().setFromMatrixPosition(o.matrixWorld)};
export const toward=(p,cam,d)=>p.add(new THREE.Vector3().copy(cam.position).sub(p).normalize().multiplyScalar(d));
const v=a=>a.isVector3?a.clone():new THREE.Vector3(...a),Q=THREE.Quaternion;
// 掌心到 target，手指朝 f，掌面朝 n（都是世界方向），k 渐入
export function reach(C,S,target,{f=[0,-1,0],n=[0,0,1],pole,k=1}={}){
  k=clamp(k);if(k<=0)return;const nm=['sh'+S,'el'+S,'wr'+S],q0=nm.map(x=>C.j[x].quaternion.clone());
  const F=v(f).normalize(),N=v(n).addScaledVector(F,-v(n).dot(F)).normalize(),Xx=N.clone().multiplyScalar(S==='L'?-1:1),Yy=F.clone().negate(),Zz=new THREE.Vector3().crossVectors(Xx,Yy);
  const W=new Q().setFromRotationMatrix(new THREE.Matrix4().makeBasis(Xx,Yy,Zz));let h=[0,0,0];
  for(let i=0;i<4;i++){ikArm(C,S,target,{pole,hand:h});const q=C.j['el'+S].getWorldQuaternion(new Q()).invert().multiply(W),e=new THREE.Euler().setFromQuaternion(q);h=[e.x,e.y,e.z]}
  ikArm(C,S,target,{pole,hand:h});
  if(k<1){nm.forEach((x,i)=>{const q=C.j[x].quaternion.clone();C.j[x].quaternion.copy(q0[i]).slerp(q,k)});C.root.updateWorldMatrix(false,true)}
}
// 物件贴在掌心：离掌面 d，沿手指 e
export function inPalm(C,S,obj,d=.03,e=0){const q=C['hand'+S].getWorldQuaternion(new Q()),p=wp(C['hand'+S]);p.add(new THREE.Vector3(S==='L'?-d:d,-e,0).applyQuaternion(q));obj.position.copy(p);return q}
// 光：A 胸口 → A 手臂 → 两只手 → B 手臂 → B 胸口。b0 出发 b1 到
export function passLight(spark,cam,A,sa,B,sb,b,b0,b1,t=0,val=1,off=.085){
  if(b<=b0||b>=b1){spark.hide();return 0}
  const mid=(a,c,k)=>a.clone().lerp(c,k),a0=wp(A.glowPos),a1=wp(A.j['sh'+sa]),a2=wp(A.j['el'+sa]),a3=wp(A['hand'+sa]),c3=wp(B['hand'+sb]),c2=wp(B.j['el'+sb]),c1=wp(B.j['sh'+sb]),c0=wp(B.glowPos);
  const m=mid(a3,c3,.5),pts=[a0,mid(a0,a1,.55),a2,m,c2,mid(c1,c0,.45),c0].map((p,i)=>i&&i<6?toward(p,cam,off):p);
  const k=seg(b,b0,b1),kk=(k*k*(3-2*k))*.5+k*.5; flyLight(spark,pts,kk,val*ss(b,b0,b0+.25)*(1-ss(b,b1-.15,b1)*.6),t);return kk;
}
export const glowUp=(b,at,a,c,w=.9,bump=.35)=>a+(c-a)*ss(b,at-.15,at+w)+(b>at-.05?Math.max(0,1-(b-at)/1.8)*bump*ss(b,at-.05,at+.15):0); // 到了先一亮再稳住
export const wave=(b,arr)=>arr.reduce((s,[at,w])=>s+Math.max(0,1-Math.abs(b-at)/w),0); // 眨眼
// 按世界方向转头（弯腰蹲着也准）：lim 相对胸口最多转多少弧度
export function gaze(C,target,k=1,lim=1.25){k=clamp(k);if(k<=0)return;C.root.updateWorldMatrix(true,true);const h=wp(C.j.head);h.y+=C.dim.headR*.9;const z=v(target).sub(h).normalize(),y=new THREE.Vector3(0,1,0),x=new THREE.Vector3().crossVectors(y,z).normalize();y.crossVectors(z,x);
  const R=C.j.neck.parent.getWorldQuaternion(new Q()).invert().multiply(new Q().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x,y,z)));const I=new Q(),a=I.angleTo(R),r=a>lim?I.clone().slerp(R,lim/a):R,n=I.clone().slerp(r,.42),d=n.clone().invert().multiply(r);
  C.j.neck.quaternion.slerp(n,k);C.j.head.quaternion.slerp(d,k);C.root.updateWorldMatrix(false,true)}
