import * as THREE from 'three';
import {kf,ss,seg,smooth,lerp,pulse,cam,handheld,mat,mesh,V,rng,canvasTex} from '../util.js';
import {addLights,practical,spot} from '../look.js';
import {makeHero} from '../chars.js';
import {setPose,P} from '../motion.js';
import {makeSky,makeOldBlock,makeTower,makeSkyline,makeStall,makeBike,makeTree,makeLamp,makeCar} from '../city.js';
import {makeSteam} from '../fx.js';
import {halo} from './_s1a.js';

// 窗里的小场景：画在窗片上，一眼认得出是谁
function paint(kind,W,H){return canvasTex(W,H,(g,w,h)=>{const s=h/200,X=w/s;g.scale(s,s);
  const R=(x,y,a,b,c)=>{g.fillStyle=c;g.fillRect(x,y,a,b)},C=(x,y,r,c)=>{g.fillStyle=c;g.beginPath();g.arc(x,y,r,0,7);g.fill()},RR=(x,y,a,b,r,c)=>{g.fillStyle=c;g.beginPath();g.roundRect(x,y,a,b,r);g.fill()};
  const glow=(x,y,r,c0)=>{const q=g.createRadialGradient(x,y,0,x,y,r);q.addColorStop(0,c0);q.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=q;g.fillRect(0,0,X,200)};
  const chest=(x,y)=>{glow(x,y,34,'rgba(255,180,90,.85)');C(x,y,5,'#ffd9a0')};
  const m=X/2;
  if(kind==='kid'){R(0,0,X,200,'#4a3f3c');glow(m+10,110,150,'rgba(255,196,120,.42)');RR(m-78,22,40,52,2,'#6d5a48');RR(m-30,16,34,44,2,'#75604a');
    RR(m-34,96,66,90,26,'#33405c');C(m-2,82,31,'#c99672');C(m-13,95,3.4,'#15151a');C(m+9,95,3.4,'#15151a');g.fillStyle='#17181f';g.beginPath();g.arc(m-2,78,33,Math.PI,0);g.fill();RR(m-35,72,66,12,5,'#17181f');
    chest(m-2,130);glow(m+4,150,64,'rgba(150,200,255,.75)');R(0,160,X,40,'#241d1c');RR(m-12,138,30,24,4,'#cfe4ff')}
  if(kind==='girl'){R(0,0,X,200,'#3d3633');glow(m-20,90,170,'rgba(255,190,120,.36)');R(0,26,X,4,'#1d1a1c');for(let i=0;i<5;i++)RR(18+i*34,30,26,60-(i*17)%24,6,['#5d6a80','#7a5a4c','#8b8a80','#48586a','#6b4c58'][i]);
    RR(m-6,118,74,90,24,'#b99a72');C(m+30,100,24,'#e2b08c');RR(m+8,72,46,30,15,'#1c1719');RR(m+44,84,20,50,10,'#1c1719');chest(m+28,146);R(m-70,150,40,50,'#2a4a58')}
  if(kind==='lib'){R(0,0,X,200,'#2c3336');for(let i=0;i*30<X;i++){R(i*30,0,26,150,'#3b3027');for(let k=0;k<4;k++)for(let j=0;j<5;j++)R(i*30+2+j*4.6,8+k*36+(j*7%5),3.6,26-(j*7%5),['#6d4a3a','#44606a','#8a7a52','#4d4a62','#7a6d5a'][(i+j+k*3)%5])}
    glow(m,120,130,'rgba(255,205,130,.75)');R(0,158,X,42,'#1c1917');RR(m-30,112,60,60,22,'#2f4a3c');C(m,98,21,'#c08a66');RR(m-24,72,48,24,13,'#16161c');g.strokeStyle='#15151a';g.lineWidth=2.4;for(const e of[-9,9]){g.beginPath();g.arc(m+e,103,7,0,7);g.stroke();C(m+e,105,2.4,'#15151a')}chest(m,136);
    const st=(x,n)=>{for(let i=0;i<n;i++)RR(x+(i*13%5),150-i*9,40,8,2,['#8a4a3c','#3d6070','#b0924e','#54506a','#c9c2ae'][i%5])};st(m-84,12);st(m+44,11);R(m+26,120,4,38,'#46604e');RR(m+10,110,36,14,7,'#3f8060')}
  if(kind==='plain'){R(0,0,X,200,'#b99a74');g.globalAlpha=.55;for(let i=0;i<9;i++)R(i*X/9,0,X/18,200,'#8d7358');g.globalAlpha=1}
  if(kind==='cold'){R(0,0,X,200,'#b8c4cc');R(0,120,X,80,'#76828c');R(m-3,0,6,200,'#4a545c')}
  const v=g.createLinearGradient(0,0,0,200);v.addColorStop(0,'rgba(0,0,0,.4)');v.addColorStop(.4,'rgba(0,0,0,0)');g.fillStyle=v;g.fillRect(0,0,X,200)})}
const pane=(w,h,tex,k)=>{const m=new THREE.MeshBasicMaterial({map:tex,color:new THREE.Color(k,k,k)});return new THREE.Mesh(new THREE.PlaneGeometry(w,h),m)};

export const shots={s1_city:{
  mb:1,
  cues:[{b:0,what:'深夜的城，又一批窗黑下去',sfx:'thud',cut:true},{b:2,what:'再黑一批，只剩五点快灭的光',sfx:'thud'}],
  build(ctx){
    const sc=ctx.scene,L=addLights(sc,'night_out',{target:[0,5,4],size:26,dir:[-7,8,8],key:.95,hemi:1.25});
    const st={L,look:{...L.look,bloom:.5,vig:.45,exposure:1.25,sat:.84,warm:-.35},dots:[],offs:[]};const r=rng(77);
    makeSky(sc,{time:'night'});
    // 后面：写字楼和更远的城
    const T=[[-32,-40,13,36,11],[-15,-46,14,47,12],[1.5,-38,11,31,13],[15,-44,15,43,14],[31,-32,14,33,15],[-52,-54,18,44,16],[50,-52,18,48,17]];
    for(const [x,z,w,h,s] of T){const q=makeTower({w,d:w*.8,h,seed:s,lit:.2,time:'night'});q.group.position.set(x,0,z);sc.add(q.group)}
    const sk=makeSkyline(sc,{time:'night',seed:4,z:-120,width:320});if(sk&&sk.group&&!sk.group.parent)sc.add(sk.group);
    // 第二排、第一排老楼
    const B=[[-31,-17,17,7,31],[-13,-19,14,6,32],[4,-20,14,7,33],[-22.8,0,15,5,21],[-7.6,-.5,15,6,22],[5.3,0,10.4,5,23]];
    st.blocks=B.map(([x,z,w,f,s],i)=>{const o=makeOldBlock({w,floors:f,seed:s,lit:i>=3&&i<=5?0:.05,time:'night',warm:.4});o.group.position.set(x,0,z);sc.add(o.group);return o});
    sc.updateMatrixWorld(true);
    const wins=[];st.blocks.forEach((o,i)=>{for(const w of o.windows){const p=w.pos.clone();o.group.localToWorld(p);wins.push({p,w:w.w,h:w.h,i})}});
    const near=(x,y,i)=>wins.filter(q=>q.i===i&&!q.used&&q.w>1.35).sort((a,b)=>a.p.distanceToSquared(V(x,y,0))-b.p.distanceToSquared(V(x,y,0)))[0];
    const dot=(x,y,z,s,v,ph)=>{const h=halo(0xffa850,s);h.position.set(x,y,z);sc.add(h);st.dots.push({h,v,ph});return h};
    const hero=(kind,x,y,i,ph)=>{const q=near(x,y,i);q.used=1;const W=Math.max(1.5,q.w*1.02),H=Math.max(1.35,q.h*1.02);const m=pane(W,H,paint(kind,Math.round(256*W/H),256),1.3);m.position.copy(q.p);m.position.z+=.05;sc.add(m);dot(q.p.x,q.p.y-H*.16,q.p.z+.5,2.1,.75,ph);return {m,q}};
    st.kid=hero('kid',-6.5,11,4,0);st.girl=hero('girl',4.6,8.3,5,1.7);
    // 其他还亮着的窗：一批批黑下去
    const tx=[paint('plain',256,256),paint('cold',256,256)];const pool=wins.filter(q=>!q.used).map(q=>({q,k:r()})).sort((a,b)=>a.k-b.k).slice(0,46);
    pool.forEach(({q},i)=>{const m=pane(q.w*.96,q.h*.96,tx[r()<.6?0:1],1);m.position.copy(q.p);m.position.z+=.03;sc.add(m);st.offs.push({m,at:[-6,-4,-2,0,0,2,2,2][i%8],k:i%8===7?.6:lerp(.5,1,r())})});
    // 图书馆：右边一栋大玻璃楼
    const lib=new THREE.Group();lib.position.set(17.4,0,1);sc.add(lib);const lw=13.6,wall=mat(0x5d6672,{roughness:.85}),dk=mat(0x1b232e,{roughness:.25,metalness:.3}),fr=mat(0x39424d);
    lib.add(mesh(new THREE.BoxGeometry(lw,10.4,9),wall,0,5.2,-4.6));lib.add(mesh(new THREE.BoxGeometry(lw+1,.5,10.6),fr,0,10.6,-4.2));lib.add(mesh(new THREE.BoxGeometry(lw+.4,.35,1.4),fr,0,4.9,.4));
    for(let f=0;f<2;f++)for(let i=0;i<5;i++){const x=(i-2)*2.62,y=f?7.6:2.6,h=f?4:3.9;const isL=f===1&&i===0;const g=isL?pane(2.4,h,paint('lib',Math.round(300*2.4/h),300),1.05):mesh(new THREE.PlaneGeometry(2.4,h),dk,0,0,0,false);g.position.set(x,y,-.06);lib.add(g);
      for(const dx of[-1.26,1.26])lib.add(mesh(new THREE.BoxGeometry(.12,h+.2,.22),fr,x+dx,y,0));lib.add(mesh(new THREE.BoxGeometry(2.5,.07,.14),fr,x,y+h*.22,0))}
    for(let i=0;i<4;i++)lib.add(mesh(new THREE.BoxGeometry(5-i*.0,.16,1.6-i*.38),wall,0,.08+i*.16,1.2-i*.19));
    dot(17.4-5.24,7.3,1.9,2.8,.85,3.1);
    // 街面
    const road=mesh(new THREE.PlaneGeometry(130,17).rotateX(-Math.PI/2),mat(0x2b313b,{roughness:.62}),0,0,15.5);sc.add(road);
    sc.add(mesh(new THREE.BoxGeometry(130,.18,5.2),mat(0x59616c,{roughness:.9}),0,.09,4.4));sc.add(mesh(new THREE.BoxGeometry(130,.2,.24),mat(0x8b929b),0,.1,7.05));sc.add(mesh(new THREE.PlaneGeometry(200,60).rotateX(-Math.PI/2),mat(0x2a3038,{roughness:.95}),0,-.02,-24));
    sc.add(mesh(new THREE.BoxGeometry(130,.18,8),mat(0x4c545f,{roughness:.9}),0,.09,28));
    const ln=mat(0xb9bfc4,{roughness:.8});for(let i=-16;i<17;i++)sc.add(mesh(new THREE.BoxGeometry(2.2,.012,.14),ln,i*4,.008,15.4,false));for(let i=0;i<9;i++)sc.add(mesh(new THREE.BoxGeometry(.5,.012,3.6),ln,9+i*.95,.01,10.6,false));
    // 早点铺 + 阿姨
    const sg=makeStall({time:'night'});sg.group.position.set(-2.2,.18,5.2);sc.add(sg.group);sc.updateMatrixWorld(true);st.stall=sg;
    const A=makeHero('aunt',{light:false});const bd=sg.anchors&&sg.anchors.board?sg.group.localToWorld(sg.anchors.board.clone()):V(-2.2,1,5.4);A.root.position.set(bd.x-.05,.42,bd.z-.46);sc.add(A.root);st.A=A;st.bd=bd;
    st.sl=practical(sc,[bd.x,2.6,bd.z+.6],0xffb86a,7,7);const sp=sg.anchors&&sg.anchors.steam?sg.group.localToWorld(sg.anchors.steam.clone()):V(-1.2,1.3,5.5);st.steam=makeSteam(sc,{pos:[sp.x,sp.y,sp.z],size:1.2,n:26,seed:3,color:0xffe2c0});
    dot(bd.x-.05,1.42,bd.z+.4,1.7,.7,4.4);
    // 停着的车，里头的爸爸
    const car=makeCar({color:0x55606c});car.group.position.set(-7.2,0,8.7);car.group.rotation.y=Math.PI/2*.97;sc.add(car.group);st.car=car;
    const D=makeHero('dad',{light:false});D.root.position.set(.37,0,-.2);D.root.scale.setScalar(.9);car.group.add(D.root);const dp=P(D,'sitDrive',{seat:.46,wheel:[0,.94,.62]});setPose(D,{...dp,spine:[.26,0,0],chest:[.28,0,0],neck:[.2,0,0],head:[.16,0,0]});D.setGlow(.15);D.face({blink:.6,brow:-.6,lookY:-.6});sc.updateMatrixWorld(true);const dc=D.glowPos.getWorldPosition(V(0,0,0));dot(dc.x+.05,1.13,9.75,1.5,.55,5.6);st.cl=practical(sc,[dc.x+.35,1.3,dc.z+.1],0xffb46a,3.2,2.6);
    const c2=makeCar({color:0x7a3c38});c2.group.position.set(7.4,0,8.7);c2.group.rotation.y=-Math.PI/2;sc.add(c2.group);const c3=makeCar({color:0xa9b0b6});c3.group.position.set(-13,0,8.7);c3.group.rotation.y=Math.PI/2;sc.add(c3.group);
    // 树、路灯、单车、电线
    [[-19.5,6],[-9.6,6.2],[2.6,6],[9.6,6.2],[-31,6]].forEach(([x,z],i)=>{const q=makeTree(20+i);const g=q.group||q;g.position.set(x,.1,z);g.scale.setScalar(.8);g.traverse(o=>{if(o.isMesh&&o.material&&o.material.color){o.material=o.material.clone();o.material.color.multiply(new THREE.Color(.42,.50,.66))}});sc.add(g)});
    [-16,-5.6,6.6,22].forEach((x,i)=>{const q=makeLamp('night');const g=q.group||q;g.position.set(x,.1,6.7);sc.add(g);if(i===1||i===2)practical(sc,[x,5.4,7.6],0xffcf9a,9,12)});
    for(let i=0;i<9;i++){const q=makeBike([0x2f9e8f,0xe0a12e,0x3f7fc4][i%3]);const g=q.group||q;g.position.set(5.6+i*.62,.18,5.9+(r()-.5)*.2);g.rotation.y=(r()-.5)*.25+.1;sc.add(g)}
    const wm=mat(0x232a34,{roughness:.8}),pole=mat(0x4c5159);const wire=(a,b,sag,rad=.016)=>{const c=new THREE.CatmullRomCurve3([a,a.clone().lerp(b,.25).add(V(0,-sag*.75,0)),a.clone().lerp(b,.5).add(V(0,-sag,0)),a.clone().lerp(b,.75).add(V(0,-sag*.75,0)),b]);sc.add(mesh(new THREE.TubeGeometry(c,28,rad,5),wm,0,0,0,false))};
    for(const x of[-17,15.5]){sc.add(mesh(new THREE.CylinderGeometry(.13,.17,10,14),pole,x,5,22));for(const y of[9.4,8.7])sc.add(mesh(new THREE.BoxGeometry(2.4,.12,.12),pole,x,y,22))}
    for(let i=0;i<3;i++)wire(V(-17-1.1+i*.55,i%2?9.5:8.8,22),V(15.5-1.1+i*.55,i%2?9.5:8.8,22),.9+i*.16);
    for(let i=0;i<3;i++){wire(V(-17,9.3-i*.2,22),V(-60,9-i*.3,24),1.4);wire(V(15.5,9.3-i*.2,22),V(60,9-i*.3,24),1.4)}
    return st},
  update(st,b,ctx){
    const t=b*ctx.spb;
    for(const o of st.offs){const k=o.k*(1-ss(b,o.at,o.at+.12));o.m.material.color.setRGB(k,k*.94,k*.86);o.m.visible=k>.002}
    st.dots.forEach((d,i)=>{const f=.82+.18*Math.sin(b*1.7+d.ph)+.08*Math.sin(b*5.3+d.ph*2)-.25*pulse(b,2,.35)-.2*pulse(b,0,.35);d.h.setV(d.v*Math.max(.25,f))});
    const kp=P(st.A,'knead',{b:b*.5+8,h:st.bd.y-.42});setPose(st.A,{...kp,neck:[.06,0,0],head:[.04,.1,0]});st.A.face({blink:.35,lookY:-.6,brow:-.2});st.A.setGlow(.14);
    st.steam.update(t+20,1);
    const s=seg(b,-7.4,4.2);cam(ctx.camera,[lerp(-1.6,.5,s),lerp(15,3.9,s),lerp(40,29.5,s)],[lerp(-.6,.5,s),lerp(9.8,5.9,s),0],35);handheld(ctx.camera,t+9,.02,5);
  }
}};
