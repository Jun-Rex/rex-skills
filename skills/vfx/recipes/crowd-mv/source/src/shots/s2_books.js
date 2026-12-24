// 第 2 段 大学生：抱着高过脸的书出图书馆，最后一级台阶踩空，书一本本砸地。
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {kf,seg,ss,outCubic,outBack,lerp,clamp,smooth,cam,handheld,mat,mesh,canvasTex,FONT,V,noise1,rng,hash} from '../util.js';
import {addLights,practical,spot} from '../look.js';
import {makeHero} from '../chars.js';
import {P,setPose,addPose,mixPose,ikArm,ikLeg,breathe} from '../motion.js';
import {makeTree,makeLamp,makeBike} from '../city.js';

const COL=[0x8c3b34,0x2f5d7c,0xc9a24a,0x3f6b4f,0x6b4a7a,0xb8693a,0x27496b,0xa8b0a2,0x7a2f3e,0x4a7f8a];
function book(i){ // 一本真的书：封皮、书脊、纸芯，平放，长边沿 X
  const G=new THREE.Group(),r=rng(i*31+7);const w=.27+r()*.05,d=.19+r()*.03,h=.034+r()*.026;const cm=mat(COL[i%COL.length],{roughness:.55});
  G.add(mesh(new RoundedBoxGeometry(w,.005,d,2,.002),cm,0,h/2,0),mesh(new RoundedBoxGeometry(w,.005,d,2,.002),cm,0,-h/2,0),mesh(new RoundedBoxGeometry(w,h+.005,.007,2,.003),cm,0,0,d/2),mesh(new THREE.BoxGeometry(w-.014,h-.005,d-.012),mat(0xe9e2d0,{roughness:.9}),0,0,-.004));
  G.add(mesh(new THREE.BoxGeometry(w*.5,.0008,d*.34),mat(0xe8e0cc),0,h/2+.0028,-.01,false),mesh(new THREE.BoxGeometry(.03,h*.7,.0012),mat(0xe8e0cc),w*.3,0,d/2+.0038,false));
  G.userData={h:h+.006,w,d};return G}
function openBook(i){ // 摊开朝上的书
  const G=new THREE.Group();const cm=mat(COL[i%COL.length],{roughness:.55}),pm=mat(0xefe8d6,{roughness:.95,side:2});
  for(const s of[-1,1]){const g=new THREE.PlaneGeometry(.2,.27,10,1).rotateX(-Math.PI/2);const p=g.attributes.position;for(let k=0;k<p.count;k++){const u=(p.getX(k)+.1)/.2;p.setX(k,s*(u*.2));p.setY(k,.012+.028*Math.sin(Math.PI*Math.min(1,u*1.15))*(1-u*.5))}if(s<0){const ix=g.index.array;for(let k=0;k<ix.length;k+=3){const a=ix[k];ix[k]=ix[k+1];ix[k+1]=a}}g.computeVertexNormals();G.add(mesh(g,pm));G.add(mesh(new THREE.BoxGeometry(.205,.006,.28),cm,s*.104,.004,0));for(let l=0;l<9;l++)G.add(mesh(new THREE.BoxGeometry(.13,.0006,.004),mat(0xa9a698),s*.105,.034-.0,-.1+l*.025,false))}
  G.userData={h:.03,w:.41,d:.28};return G}
// 每本：离手拍、落地拍、落点 x z、朝向、翻转圈数
const DROP=[ // 从最上面一本往下
 {off:.72,hit:1.5,x:.52,z:1.62,yaw:.5,fx:-1,fz:.5},{off:.80,hit:1.62,x:-.28,z:1.95,yaw:-.7,fx:1,fz:0},
 {off:1.00,hit:2,x:-.62,z:1.18,yaw:1.0,fx:0,fz:1},{off:1.04,hit:2.07,x:.18,z:2.20,yaw:.15,fx:1,fz:-.5},{off:1.10,hit:2.15,x:.95,z:1.55,yaw:-.9,fx:0,fz:-1},
 {off:1.36,hit:2.5,x:.98,z:1.05,yaw:-.4,fx:1,fz:0},{off:1.42,hit:2.57,x:-.95,z:1.66,yaw:-1.3,fx:0,fz:-1},{off:1.48,hit:2.64,x:-.05,z:1.52,yaw:.9,fx:1,fz:0},
 {off:1.80,hit:3,x:.36,z:1.02,yaw:1.25,fx:0,fz:1},{off:1.86,hit:3.07,x:-.22,z:1.06,yaw:.3,fx:1,fz:0},{off:1.92,hit:3.14,x:.62,z:2.14,yaw:-.25,fx:1,fz:0}];
const KEEP=2; const PLAT=.15;
export const shots={s2_books:{
  mb:b=>b>.7&&b<3.2?5:1,
  cues:[{b:1,what:'踩空一级，书塔一歪',sfx:'whoosh'},{b:1.5,what:'第一本书砸地',sfx:'books'},{b:2,what:'书砸地',sfx:'books'},{b:2.5,what:'书砸地',sfx:'books'},{b:3,what:'最后几本砸地',sfx:'books'}],
  build(ctx){
    const S=ctx.scene;const L=addLights(S,'night_out',{target:[0,.8,.6],size:5,dir:[-5,8,6],key:.85,hemi:.9});L.look={...L.look,exposure:1.3,bloom:.42,sat:.9,vig:.42};
    const r=rng(5);
    // 广场砖
    const tile=canvasTex(1024,1024,(g,w,h)=>{g.fillStyle='#5b626c';g.fillRect(0,0,w,h);const n=8,c=w/n;for(let i=0;i<n;i++)for(let j=0;j<n;j++){const v=82+Math.floor(hash(i*17+j,4)*26);g.fillStyle=`rgb(${v},${v+6},${v+15})`;g.fillRect(i*c+3,j*c+3,c-6,c-6);for(let k=0;k<26;k++){g.fillStyle=`rgba(20,24,32,${hash(k+i*50+j*500,2)*.13})`;g.fillRect(i*c+hash(k,i+j*9)*c,j*c+hash(k,i*7+j+90)*c,3+hash(k,3)*8,3)}}});
    tile.wrapS=tile.wrapT=THREE.RepeatWrapping;tile.repeat.set(9,9);const gm=new THREE.MeshStandardMaterial({map:tile,roughness:.62});const gr=mesh(new THREE.PlaneGeometry(36,36).rotateX(-Math.PI/2),gm,0,0,18,false);S.add(gr);
    // 台阶：最下一级边缘在 z=0
    const st0=mat(0x8a919c,{roughness:.8}),st1=mat(0x6d747f,{roughness:.8});
    for(let i=0;i<7;i++){const z=i?-1.5-(i-1)*.36:0;const y=PLAT*(i+1);const len=20;const m=mesh(new RoundedBoxGeometry(14,PLAT,len,2,.012),i%2?st1:st0,0,y-PLAT/2,z-len/2);S.add(m);S.add(mesh(new THREE.BoxGeometry(14,.004,.045),mat(0x474d58),0,y+.002,z-.07,false))}
    const topY=PLAT*7,fz=-6.2;
    // 图书馆门面：柱子、大玻璃门、里面的书架
    const wall=mat(0x5d6470,{roughness:.9}),col=mat(0x8f95a0,{roughness:.75});
    for(let i=-3;i<=3;i++){if(i===0)continue;S.add(mesh(new THREE.CylinderGeometry(.26,.29,4.6,28),col,i*1.9-.95*Math.sign(i)+0,topY+2.3,fz+1.2));S.add(mesh(new RoundedBoxGeometry(.78,.18,.78,3,.03),col,i*1.9-.95*Math.sign(i),topY+.09,fz+1.2))}
    S.add(mesh(new THREE.BoxGeometry(14.5,1.1,2.6),wall,0,topY+5.1,fz+.4));S.add(mesh(new THREE.BoxGeometry(14.9,.16,2.9),col,0,topY+4.6,fz+.45));
    const sign=canvasTex(1024,200,(g,w,h)=>{g.clearRect(0,0,w,h);g.font=`700 138px ${FONT}`;g.textAlign='center';g.textBaseline='middle';g.fillStyle='#dfe8f6';const s='图书馆';[...s].forEach((c,i)=>g.fillText(c,w/2+(i-1)*250,h/2))});
    const sg=new THREE.Mesh(new THREE.PlaneGeometry(3.6,.70),new THREE.MeshBasicMaterial({map:sign,transparent:true}));sg.position.set(0,topY+5.12,fz+1.73);S.add(sg);
    // 室内：亮着的只剩几格
    const inn=canvasTex(1400,460,(g,w,h)=>{g.fillStyle='#223044';g.fillRect(0,0,w,h);const G=g.createLinearGradient(0,0,0,h);G.addColorStop(0,'#c5b98c');G.addColorStop(.25,'#8a8767');G.addColorStop(1,'#3b4148');g.fillStyle=G;g.fillRect(420,0,520,h);for(let s=0;s<14;s++){const x=s*102+12;const lit=x>380&&x<950;g.fillStyle=lit?'#4d3f30':'#1a2431';g.fillRect(x,110,78,h);for(let y=0;y<6;y++)for(let k=0;k<9;k++){const v=hash(s*100+y*10+k,8);g.fillStyle=lit?['#a5563f','#5f7f88','#c79f55','#6d7f58','#b9a98a'][Math.floor(v*5)]:['#2c3b4c','#253341','#334252'][Math.floor(v*3)];g.fillRect(x+4+k*8,122+y*56+v*10,7,44-v*10)}}for(let k=0;k<5;k++){g.fillStyle='#fff3c9';g.fillRect(450+k*100,26,70,10)}});
    const iw=new THREE.Mesh(new THREE.PlaneGeometry(13.6,4.5),new THREE.MeshBasicMaterial({map:inn,color:0x5d6570}));iw.position.set(0,topY+2.25,fz-.9);S.add(iw);
    const fm=mat(0x2b313b,{roughness:.5,metalness:.3});for(let i=-7;i<=7;i++)S.add(mesh(new THREE.BoxGeometry(.07,4.5,.09),fm,i*.95,topY+2.25,fz));S.add(mesh(new THREE.BoxGeometry(13.6,.09,.1),fm,0,topY+2.5,fz));
    for(const s of[-1,1])S.add(mesh(new THREE.CylinderGeometry(.018,.018,1.1,10),mat(0xc9ced6,{roughness:.3,metalness:.6}),s*.13,topY+1.2,fz+.08));
    // 栏杆扶手
    for(const s of[-1,1]){const rm=mat(0x9aa2ae,{roughness:.35,metalness:.6});const x=s*2.7;const a=V(x,PLAT+.85,-1.1),z2=V(x,topY+.85,-3.7);const tube=mesh(new THREE.CylinderGeometry(.03,.03,a.distanceTo(z2),12),rm);tube.position.copy(a).add(z2).multiplyScalar(.5);tube.quaternion.setFromUnitVectors(V(0,1,0),z2.clone().sub(a).normalize());S.add(tube);for(let i=0;i<=3;i++){const p=a.clone().lerp(z2,i/3);S.add(mesh(new THREE.CylinderGeometry(.022,.022,.9,10),rm,p.x,p.y-.45,p.z))}}
    // 两边：树、路灯、单车
    const add=(o,x,z,ry=0,y=0)=>{const g=o.group||o;g.position.set(x,y,z);g.rotation.y=ry;S.add(g);return o};
    add(makeTree(3),-4.6,-.2);add(makeTree(8),5.0,-1.4);add(makeTree(12),-6.6,2.6);add(makeLamp('night'),3.4,.9,-.4);add(makeLamp('night'),-3.9,-1.0,.4);
    [[0x3f7f8c,-3.4,.9],[0xd0902f,-3.0,1.1],[0x4c8a63,-2.6,.85],[0xc7cdd6,3.6,-.2]].forEach(([c,x,z],i)=>add(makeBike(c),x,z,-.5+i*.06));
    practical(S,[3.3,3.2,1.2],0xffcf96,8,9);practical(S,[0,topY+2.6,fz+1.6],0xffd9a0,2.2,8);
    spot(S,[2.6,3.6,3.4],[0,.9,.4],0xcfe0ff,34,.55,.7,9);spot(S,[1.1,1.0,3.3],[.05,1.38,.3],0xc2d5fa,7,.17,.9,6);
    const C=makeHero('student');S.add(C.root);C.bag(true);
    // 书塔
    const bs=[];const n=DROP.length+KEEP;let y=0;for(let i=0;i<n;i++){const k=n-1-i;const o=book(i*3+2);S.add(o);bs[k]=o;o.userData.y=y+o.userData.h/2;o.userData.jx=(hash(i,3)-.5)*.045;o.userData.jz=(hash(i,5)-.5)*.03;o.userData.jr=(hash(i,9)-.5)*.3;y+=o.userData.h}
    const op=openBook(4);S.add(op);
    // 落地扬灰
    const dg=canvasTex(64,64,(g)=>{const q=g.createRadialGradient(32,32,2,32,32,31);q.addColorStop(0,'rgba(190,200,215,.55)');q.addColorStop(1,'rgba(190,200,215,0)');g.fillStyle=q;g.fillRect(0,0,64,64)});
    const puffs=[];DROP.forEach((d,i)=>{for(let k=0;k<4;k++){const s=new THREE.Sprite(new THREE.SpriteMaterial({map:dg,transparent:true,depthWrite:false,opacity:0}));S.add(s);puffs.push({s,d,k,i})}});
    return{look:L.look,L,C,bs,op,puffs,H:y};
  },
  update(st,b,ctx){
    const{C,bs,op,puffs}=st,t=b*ctx.spb;
    // 身体：往前走，b=1 踩空，前扑一下，站住，看着地上
    const z=kf(b,[[0,-.70],[1,.02],[1.5,.26],[2.2,.30],[4,.30]],b<1?(k=>k):smooth);
    const ry=b<.8?PLAT:lerp(PLAT,0,Math.pow(seg(b,.8,1),2));
    const dip=-.10*outCubic(seg(b,.95,1.12))*(1-ss(b,1.25,2.0)); const bob=b<.8?.018*Math.sin(b*Math.PI*2):0;
    const jolt=ss(b,.8,1.1)*(1-ss(b,1.3,2.2)); const droop=ss(b,1.9,3.0);
    const lean=.30*jolt; const sway=kf(b,[[0,0],[.6,.02],[1.05,.17],[1.6,-.05],[2.1,0],[4,0]]);
    C.root.position.set(kf(b,[[0,0],[1,0],[1.5,.05],[4,.05]]),ry,z);
    setPose(C,addPose(P(C,'stand'),{y:1+(dip+bob)/C.dim.hipH-.015,hips:[.02,0,sway*.4],spine:[-.06+lean*.7+.14*droop,.05*Math.sin(b*3),sway*.5],chest:[.02+lean*.3+.12*droop,0,sway*.3],neck:[.05+.18*droop,-.06*(1-droop),0],head:[-.05+.10*jolt+.17*droop,.22*(1-ss(b,.8,1.1)),-sway*.5+.02*droop]},1));
    breathe(C,t,.8+droop);
    // 脚
    const A=C.dim.footH,hw=.095;const step=(b,b0,b1,p0,p1,h)=>{const k=seg(b,b0,b1),e=smooth(k);return[p0[0]+(p1[0]-p0[0])*e,lerp(p0[1],p1[1],k<.5?0:(k-.5)*2)+h*Math.sin(Math.PI*k),lerp(p0[2],p1[2],e),Math.sin(Math.PI*k)*.35*(1-k)]};
    const g=C.root.position.x;
    const Lf=b<1?step(b,.15,1,[hw,PLAT,-.72],[hw+.03,0,.24],.07):step(b,2.05,2.5,[hw+.03,0,.24],[hw+.05,0,.30],.025);
    const Rf=b<.1?step(b,-.6,.1,[-hw,PLAT,-.95],[-hw,PLAT,-.14],.06):step(b,1.05,1.5,[-hw,PLAT,-.14],[-hw-.04,0,.44],.10);
    ikLeg(C,'L',V(Lf[0],Lf[1]+A,Lf[2]),{pole:[.15,0,1],foot:Lf[3]});ikLeg(C,'R',V(Rf[0],Rf[1]+A,Rf[2]),{pole:[-.15,0,1],foot:Rf[3]});
    // 书塔底座在小臂上
    C.root.updateWorldMatrix(true,true);const ch=C.j.chest.getWorldPosition(new THREE.Vector3());
    const by=kf(b,[[0,-.20],[.9,-.20],[1.15,-.32],[1.8,-.26],[2.4,-.28],[4,-.34]]);const base=V(ch.x,ch.y+by,ch.z+.30+.05*jolt);
    const tilt=new THREE.Quaternion().setFromEuler(new THREE.Euler(.02+.34*ss(b,.75,1.15)*(1-ss(b,1.5,2.1))+.05*Math.sin(b*5)*(b<.8?.4:0),0,-.06*Math.sin(b*3.1)*(1-ss(b,.6,.8))-.42*kf(b,[[0,0],[.55,.05],[1.05,1],[1.5,.55],[2.1,0],[4,0]])));
    const inStack=o=>{const u=o.userData;const bend=1+.0*u.y;return V(u.jx,u.y,u.jz).multiplyScalar(bend).applyQuaternion(tilt).add(base)};
    bs.forEach((o,i)=>{const d=DROP[i],u=o.userData;const yq=new THREE.Quaternion().setFromAxisAngle(V(0,1,0),u.jr);
      if(!d||b<d.off){o.position.copy(inStack(o));o.quaternion.copy(tilt).multiply(yq);o.visible=true;return}
      // 抛落：起点取离手瞬间的近似位置，竖直按重力，落点固定
      const T=(d.hit-d.off)*ctx.spb,k=clamp((b-d.off)/(d.hit-d.off)),tt=k*T;const s0=V(base.x+.10*Math.sign(d.x)*.6,Math.max(.75,base.y+u.y*.93),base.z+.12);
      const g=9.8,y1=u.h/2+.004;const v0=(y1-s0.y+.5*g*T*T)/T;let yy=s0.y+v0*tt-.5*g*tt*tt;
      let px=lerp(s0.x,d.x,k),pz=lerp(s0.z,d.z,k);let ax=d.fx*Math.PI*k*2*.5*2,az=d.fz*Math.PI*k*2*.5*2;ax=d.fx*2*Math.PI*k;az=d.fz*2*Math.PI*k*(Math.abs(d.fz)===.5?2:1);
      if(k>=1){const q=(b-d.hit)*ctx.spb;const bt=.16;if(q<bt){const w=q/bt;yy=y1+.035*4*w*(1-w);az+=.10*Math.sin(Math.PI*w)}else yy=y1;const sl=outCubic(seg(q,0,.35));px+=Math.sign(d.x)*.05*sl;pz+=.06*sl}
      const sm=ss(b,d.off,d.off+.18);const p0=inStack(o);o.position.set(px,yy,pz);if(sm<1)o.position.lerpVectors(p0,o.position.clone(),sm);
      const fq=new THREE.Quaternion().setFromEuler(new THREE.Euler(ax,0,az));const yw=new THREE.Quaternion().setFromAxisAngle(V(0,1,0),lerp(u.jr,d.yaw,smooth(k)));o.quaternion.copy(yw).multiply(fq);
      if(sm<1)o.quaternion.slerp(tilt.clone().multiply(yq),1-sm);
      if(d.open){const hid=k>=1;o.visible=!hid;op.visible=hid;if(hid){op.position.set(px,0,pz);op.position.y=Math.max(0,yy-y1);op.rotation.set(0,d.yaw,0)}}
    });
    if(b<DROP[1].hit)op.visible=false;
    puffs.forEach(({s,d,k,i})=>{const q=seg(b,d.hit,d.hit+1.1);if(q<=0||q>=1){s.visible=false;return}s.visible=true;const a=k*1.57+i;const r=.10+.24*outCubic(q);s.position.set(d.x+Math.cos(a)*r,.05+.07*q,d.z+Math.sin(a)*r);s.scale.setScalar(.14+.26*q);s.material.opacity=.20*(1-q)});
    // 手臂：托着书；书掉光后僵在半空，慢慢垂下
    const hx=.12,drop2=ss(b,2.9,3.9);const hp=(s)=>V(s*hx,-.035,.03).applyQuaternion(tilt).add(base);
    const rl=hp(1),rr_=hp(-1);const grab=ss(b,1.05,1.35)*(1-ss(b,1.7,2.3));rl.add(V(.16*grab,.12*grab,.10*grab));
    ikArm(C,'L',rl,{pole:[.8,-.7,-.4]});ikArm(C,'R',rr_,{pole:[-.8,-.7,-.4]});
    C.face({blink:b>3.45&&b<3.6?1:(b>.95&&b<2.8?0:.18),lookX:b<.8?.4:0,lookY:b>1.1?-.9:-.2,brow:b>.9&&b<2.6?.7:lerp(-.3,-.85,ss(b,2.6,3.2)),smile:-.35,mouth:b>.95?.55*ss(b,.95,1.1)*(1-.65*ss(b,2.4,3.2)):0});
    C.setGlow(kf(b,[[0,.16],[1,.16],[1.3,.22],[3,.12],[4,.09]])+.012*Math.sin(t*7));
    const c=ctx.camera,k=seg(b,0,4);const sh=DROP.reduce((a,d)=>a+(b>=d.hit?.006*Math.exp(-(b-d.hit)*7)*Math.sin((b-d.hit)*40):0),0);
    cam(c,[.96-.14*k,.50-.03*k+sh,3.56-.10*k],[.06,.97-.20*ss(b,.7,2.0),.2],39);handheld(c,t,.01,5);
  }
}};
