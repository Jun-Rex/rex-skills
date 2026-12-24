// 爸爸：停在自家楼下的车里，纸箱在副驾，啃冷包子。第 2 拍停住不嚼，咽下去，第 3 拍把手机扣过去。
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {V,mat,mesh,canvasTex,cam,handheld,kf,ss,seg,rng,lerp,smooth,outCubic,noise1,FONT} from '../util.js';
import {addLights,practical,spot} from '../look.js';
import {makeHero} from '../chars.js';
import * as M from '../motion.js';
import {makeCarCabin} from '../rooms.js';

function msgUI(g,w,h){ g.fillStyle='#1b2433';g.fillRect(0,0,w,h);g.fillStyle='#2a3548';g.fillRect(0,0,w,h*.1);g.fillStyle='#73839c';g.fillRect(w*.36,h*.045,w*.28,h*.016);
  g.fillStyle='#e8eef7';g.beginPath();g.roundRect(w*.07,h*.2,w*.82,h*.17,w*.06);g.fill();g.fillStyle='#223049';g.font=`700 ${w*.145}px ${FONT}`;g.textAlign='left';g.textBaseline='middle';g.fillText(WORDS.dad,w*.115,h*.288);
  g.fillStyle='#33415a';g.beginPath();g.roundRect(w*.07,h*.88,w*.86,h*.07,w*.05);g.fill(); }
function phone(){const g=new THREE.Group();g.add(mesh(new RoundedBoxGeometry(.078,.162,.010,3,.005),mat(0x20242d,{roughness:.35})));const sm=new THREE.MeshBasicMaterial({map:canvasTex(420,880,msgUI)});const s=new THREE.Mesh(new THREE.PlaneGeometry(.071,.152),sm);s.position.z=.0056;g.add(s);
  const lens=mesh(new RoundedBoxGeometry(.026,.03,.003,2,.0015),mat(0x11141a,{roughness:.3}),-.018,.055,-.006);g.add(lens);return{g,sm}}
function bun(){ // 咬过一口的包子
  const g=new THREE.Group(),m=mat(0xd2bf9c,{roughness:.9});const pts=[];for(let i=0;i<=14;i++){const a=i/14*Math.PI/2;pts.push(new THREE.Vector2(.047*Math.cos(a)+.0001,.036*Math.sin(a)))}pts.unshift(new THREE.Vector2(.0001,-.006),new THREE.Vector2(.04,-.006));
  const geo=new THREE.LatheGeometry(pts,28);const p=geo.attributes.position;for(let i=0;i<p.count;i++){const x=p.getX(i),y=p.getY(i),z=p.getZ(i),a=Math.atan2(z,x),k=Math.max(0,y/.036);const s=1+.05*Math.sin(a*12)*k;const c=x-.030;let nx=x*s,nz=z*s;const bx=nx-.052,by=y-.018,d=Math.hypot(bx,by,nz);if(d<.026){const q=.026/Math.max(d,.004);nx=.052+bx*q;nz*=1;nx=Math.min(nx,.052-Math.sqrt(Math.max(0,.026*.026-by*by-nz*nz)))}p.setXYZ(i,nx,y,nz)}geo.computeVertexNormals();
  g.add(mesh(geo,m));g.add(mesh(new THREE.SphereGeometry(.014,14,10),mat(0x7c4a30,{roughness:.9}),.026,.016,0));
  const bag=mesh(new THREE.SphereGeometry(.05,20,12,0,6.283,Math.PI*.5,Math.PI*.5),mat(0xdfe8ee,{roughness:.25,transparent:true,opacity:.55,side:THREE.DoubleSide}),0,.004,0);bag.scale.set(1.08,.62,1.08);g.add(bag);g.scale.setScalar(1.22);return g}

function homeReflect(g,w,h){ // 挡风玻璃上的倒影：自家亮着的窗，孩子还趴在灯下
  g.fillStyle='#000';g.fillRect(0,0,w,h);g.filter='blur(4px)';
  for(const [x,y,c] of [[.06,.10,'#1b2a40'],[.74,.10,'#2a3a52'],[.06,.62,'#33435a'],[.74,.62,'#16233a']]){g.fillStyle=c;g.fillRect(w*x,h*y,w*.2,h*.3)}
  const X=w*.33,Y=h*.3,W=w*.34,H=h*.42;const q=g.createRadialGradient(X+W*.62,Y+H*.45,4,X+W*.5,Y+H*.5,W*.8);q.addColorStop(0,'#ffe3a6');q.addColorStop(1,'#d98a34');g.fillStyle=q;g.fillRect(X,Y,W,H);
  g.fillStyle='#4a2a14';g.beginPath();g.ellipse(X+W*.36,Y+H*.62,W*.13,H*.125,0,0,7);g.fill();g.beginPath();g.ellipse(X+W*.34,Y+H*.92,W*.2,H*.2,0,Math.PI,0);g.fill();g.fillRect(X,Y+H*.9,W,H*.1);
  g.strokeStyle='#4a2a14';g.lineWidth=5;g.beginPath();g.moveTo(X+W*.8,Y+H*.9);g.lineTo(X+W*.76,Y+H*.55);g.lineTo(X+W*.62,Y+H*.48);g.stroke();
  g.strokeStyle='#1a1208';g.lineWidth=3;for(let i=0;i<=6;i++){g.beginPath();g.moveTo(X+W*i/6,Y);g.lineTo(X+W*i/6,Y+H);g.stroke()}for(const k of[0,.33,1]){g.beginPath();g.moveTo(X,Y+H*k);g.lineTo(X+W,Y+H*k);g.stroke()} }

export const shots={ s1_dad:{ mb:1,
  cues:[{b:0,what:'爸爸在车里啃冷包子',sfx:'cloth'},{b:1,what:'抬眼看楼上亮着的窗',sfx:'none'},{b:2,what:'停住，不嚼了（切正面）',sfx:'none',cut:true},{b:3,what:'手机扣过去',sfx:'thud'}],
  build(ctx){ const S=ctx.scene; const car=makeCarCabin(); S.add(car.group); const a=car.a,seat=a.seat.clone(),box=a.box.clone();
    const L=addLights(S,'night_in',{target:[seat.x*.5,1,seat.z+.2],size:2.2,dir:[-2.2,4,3.6],key:.9,hemi:1.1});
    const C=makeHero('dad'); S.add(C.root); const ph=phone();S.add(ph.g);const bn=bun();S.add(bn);
    const top=(a.boxTop?a.boxTop.y:seat.y+.3); const env=mesh(new RoundedBoxGeometry(.25,.012,.18,2,.004),mat(0xc9a36a,{roughness:.9}),box.x+.09,top+.012,box.z+.10);env.rotation.y=.2;S.add(env);const layY=top+.026;
    const pl=practical(S,[seat.x-.2,seat.y+.5,seat.z+.4],0x9fc0ff,.1,1.4);
    const street=spot(S,[seat.x-1.6,seat.y+2.3,seat.z+2.4],[seat.x,seat.y+.6,seat.z],0xffc48a,7,.5,.9,6);
    const rim=spot(S,[seat.x+1.3,seat.y+1.3,seat.z-1.0],[seat.x,seat.y+.7,seat.z],0x7fa2dd,7,.7,.8,5);
    const rf=new THREE.Mesh(new THREE.PlaneGeometry(.52,.52),new THREE.MeshBasicMaterial({map:canvasTex(640,640,homeReflect),transparent:true,opacity:.6,blending:THREE.AdditiveBlending,depthWrite:false,depthTest:false,fog:false}));rf.renderOrder=20;S.add(rf);
    return {look:{...L.look,vig:.42,bloom:.45,exposure:1.2},layY,rf,C,car,seat,box,ph,bn,pl,street}; },
  update(st,b,ctx){ const {C,seat,box,ph,bn}=st,t=b*ctx.spb;
    const chew=(b<2?1:0)*ss(b,.45,.6); const cw=Math.sin((b-.5)*Math.PI*2*1.5); const up=ss(b,.95,1.35)*(1-ss(b,2.35,2.8)); const dn=ss(b,2.35,2.95);
    const swl=Math.exp(-Math.pow((b-2.45)/.12,2)); const sag=ss(b,2.5,3.3);
    const base=M.P(C,'sitDrive'); const p={...base}; 
    p.spine=[-.10+.10*sag,0,0];p.chest=[.10+.07*sag+.015*Math.sin(t*2.2),0,0];p.neck=[.10-.06*up+.10*dn,-.0,0];p.head=[.12-.34*up+.24*dn+.035*cw*chew+.09*swl,-.16*up-.22*dn,.02*cw*chew];
    M.setPose(C,p); C.root.position.set(seat.x,0,seat.z);C.root.position.y=seat.y+.115-C.j.hips.position.y*C.root.scale.y; const hx=C.j.hips.position; C.root.position.x-=hx.x;C.root.position.z-=hx.z; C.root.updateWorldMatrix(true,true);
    const w=(x,y,z)=>V(seat.x+x,seat.y+y,seat.z+z);
    // 左手拿包子：第 0 拍在嘴边咬 → 0.6 放到胸前 → 一直停在那儿
    const hp=C.j.head.getWorldPosition(V(0,0,0)); const mouth=V(hp.x+.03,hp.y-.012,hp.z+C.dim.headR*1.02+.052); const chest=w(.10,.47,.33);
    const bk=ss(b,.45,.95); const bp=mouth.clone().lerp(chest,bk); bp.y+=.0-.05*ss(b,2.4,3.2); 
    M.ikArm(C,'L',bp,{pole:[1,-.7,-.1],hand:[-.35,0,0]}); C.j.shL.updateWorldMatrix(true,true); 
    const hl=C.handL.getWorldPosition(V(0,0,0)); bn.position.copy(hl).add(V(0,.058,lerp(-.052,.035,bk))); bn.rotation.set(-.35+.2*bk,Math.PI/2+.35,.12);
    // 右手拿手机：亮着 → 第 3 拍扣在纸箱盖上
    const hold=w(-.17,.40,.33), lay=V(box.x+.10,st.layY,box.z+.10); const f=smooth(seg(b,2.55,3)); const pp=hold.clone().lerp(lay,f); pp.y+=.09*Math.sin(Math.PI*f);
    const flip=smooth(seg(b,2.6,2.98)); ph.g.position.copy(pp); ph.g.rotation.order='YXZ'; ph.g.rotation.set(lerp(-.75,-Math.PI/2+.0,f),lerp(Math.PI-.25,Math.PI-.5,f),0); ph.g.rotateY(Math.PI*flip);
    const lum=1-ss(b,2.8,3.0); ph.sm.color.setScalar(1.25*lum+.02); st.pl.position.copy(pp).lerp(hp,.42).add(V(-.06,0,.14)); st.pl.intensity=.028*lum;
    M.ikArm(C,'R',pp.clone().add(V(.02,lerp(-.03,.035,f),lerp(-.02,-.03,f))),{pole:[-.7,-.7,-.3],hand:[lerp(-.5,.25,f),0,0]});
    const bl=Math.max(b>1.55&&b<1.75?1-Math.abs(b-1.65)/.1:0, .95*ss(b,2.42,2.6)*(1-ss(b,2.72,2.9)), .42*ss(b,2.7,2.9));
    C.face({blink:bl,lookX:-.15*up-.55*ss(b,2.6,2.85)*(1-ss(b,3.2,3.6)),lookY:.75*up-.6*dn,brow:-.4-.3*up,smile:-.25-.15*sag,mouth:b<.35?.75*(1-seg(b,.12,.32)):(.14+.14*cw)*chew});
    C.setGlow(.24-.07*sag+.018*noise1(t*7,9));
    if(b<2){const k=b/2; cam(ctx.camera,[seat.x-1.0+.05*k,seat.y+.86,seat.z+.40-.03*k],[seat.x+.05,seat.y+.66,seat.z+.24],44); }
    else {const k=(b-2)/2; cam(ctx.camera,[seat.x-.45+.02*k,seat.y+1.0,seat.z+1.55-.10*outCubic(k)],[seat.x-.24,seat.y+.62,seat.z+.06],34);}
    st.rf.visible=b>=2; if(b>=2){st.rf.position.set(seat.x-.60,seat.y+.93,seat.z+.62);st.rf.quaternion.copy(ctx.camera.quaternion);st.rf.material.opacity=.5}
    handheld(ctx.camera,t,.006,4); }
}};
