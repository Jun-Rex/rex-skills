// 早点铺：多塞一个鸡蛋。阿姨(z-)面朝 +Z，女生(z+)面朝 -Z，机位在 +X 一侧，近处的手：阿姨左手、女生右手
import * as THREE from 'three'; import {V,ss,seg,kf,lerp,cam,handheld,mat,mesh,clamp,noise1} from '../util.js';
import {addLights,practical} from '../look.js'; import {makeHero} from '../chars.js'; import {P,setPose,mixPose,addPose,walk,stepLen,lookAt,breathe} from '../motion.js';
import {makeSpark,makeSteam,makeDust} from '../fx.js'; import {makeSky,makeStreet,makeStall,makeSkyline,makeBike} from '../city.js'; import {makeEgg,makeBagHandheld} from '../rooms.js';
import {wp,passLight,glowUp,reach,inPalm,wave} from './_s3ab.js';
const grp=o=>o.group||o, ZA=-.6,ZG=.56, E=[.1,1.04,.03]; // 站位、鸡蛋交到手里的地方
export const shots={s3_egg:{mb:b=>b<2||(b>4.3&&b<5.1)?3:1,
 cues:[{b:0,what:'天蒙蒙亮，女生低着头走到早点铺',sfx:'step'},{b:1,what:'女生走最后一步',sfx:'step'},{b:2,what:'阿姨把袋子递过去，女生接住',sfx:'cloth'},{b:4,what:'切近景：阿姨抓起一个鸡蛋',sfx:'none',cut:true},{b:5,what:'鸡蛋塞进女生手心',sfx:'tap'},{b:6,what:'切两人：光从阿姨胸口出发，顺着手臂走',sfx:'sparkle',cut:true},{b:8,what:'切女生：光到她胸口',sfx:'ding',cut:true},{b:9,what:'女生抬头愣一下',sfx:'breath'},{b:10,what:'女生浅浅笑',sfx:'none'}],
 build(ctx){const {scene}=ctx;
  const L=addLights(scene,'predawn',{target:[0,1,0],size:3.2,dir:[6,6,1]});
  makeSky(scene,{time:'predawn'});
  const street=makeStreet({kind:'old',len:64,seed:5,time:'predawn'}); street.group.rotation.y=-Math.PI/2; street.group.position.set(12,-.16,3.05); scene.add(street.group);
  scene.add(mesh(new THREE.BoxGeometry(8.4,.16,3.3),mat(0x8b8780,{roughness:.9}),0,-.081,.72)); // 店门口铺出来的一块地
  for(let i=0;i<9;i++)scene.add(mesh(new THREE.BoxGeometry(.012,.003,3.3),mat(0x6d6a65),-3.6+i*.9,.001,.72,false));
  for(let i=0;i<3;i++)scene.add(mesh(new THREE.BoxGeometry(8.4,.003,.012),mat(0x6d6a65),0,.001,-.1+i*.9,false));
  const stall=makeStall({time:'predawn'}); scene.add(stall.group);
  const A=makeHero('aunt'),G=makeHero('girl'); scene.add(A.root,G.root); G.bag(true);
  const egg=grp(makeEgg({color:0xc4854f})),bag=grp(makeBagHandheld()); scene.add(egg,bag); egg.scale.setScalar(1.22); const eggM=[];egg.traverse(o=>{if(o.isMesh){o.material=o.material.clone();eggM.push(o.material)}});
  const spark=makeSpark(scene,{color:0xffb45a,size:.05,light:.1});
  const steam=[makeSteam(scene,{pos:[-1.28,1.42,0],size:1.0,n:26,seed:3,color:0xdfe6f0}),makeSteam(scene,{pos:[-.66,1.18,.05],size:.62,n:14,seed:9,color:0xf0e4d4,op:.22})];
  const fill=practical(scene,[1.7,1.75,.35],0xc9d6f2,3.2,4.5); practical(scene,[.5,1.7,-1.5],0xffd0a0,1.6,3); const lamp=practical(scene,[-.6,1.95,.2],0xffb468,4.5,5);
  return {look:{...L.look},L,A,G,egg,eggM,bag,spark,steam,lamp,fill,stall,street}},
 update(st,b,ctx){const {A,G,egg,bag}=st,c=ctx.camera,t=b*ctx.spb;
  if(b<4){const k=ss(b,0,4);cam(c,[lerp(2.45,2.1,k),1.4,lerp(1.1,.72,k)],[-.1,1.14,lerp(.2,.0,k)],37);handheld(c,t,.012,1)}
  else if(b<6){const k=seg(b,4,6);cam(c,[lerp(.95,.84,k),1.36,lerp(.4,.32,k)],[.09,1.035,.03],27);handheld(c,t,.006,2)}
  else if(b<8){const k=seg(b,6,8);cam(c,[lerp(1.62,1.5,k),1.3,lerp(-.12,.2,k)],[0,1.17,lerp(-.04,.12,k)],38);handheld(c,t,.008,3)}
  else{const k=ss(b,8,12);cam(c,[lerp(.62,.55,k),1.4,lerp(-.98,-.82,k)],[.02,1.24,.56],33);handheld(c,t,.008,4)}
  // ---- 女生：低头走来，站定
  const s=stepLen(G,'walk'),N=1.7*s,d=N*Math.min(b/2,1),up=ss(b,8.55,9.05),nd=ss(b,9.9,10.4);
  G.root.rotation.y=Math.PI; G.root.position.set(0,0,ZG+N-d); const low=1-up;
  let pg=b<2?mixPose(walk(G,d+.3*s,{style:'girl',tired:.55}),P(G,'stand'),ss(b,1.15,2)):P(G,'stand');
  pg=addPose(pg,{spine:[.05*low,0,0],chest:[.07*low,-.12*ss(b,3,3.8)*(1-ss(b,4.2,4.9)),0],neck:[.17*low,0,0],head:[.2*low+.05*nd*Math.max(0,1-(b-10.4)),0,.05*nd]},1); setPose(G,pg);
  // ---- 阿姨：身子前倾，看她一眼，转身抓鸡蛋，塞过去
  const take=ss(b,2.7,3.5)*(1-ss(b,4.1,4.8)),give=ss(b,4.1,5);
  A.root.position.set(0,0,ZA); setPose(A,addPose(P(A,'stand'),{spine:[.1+.08*give*(1-ss(b,8,9)),0,0],chest:[.08+.07*take,.32*take,0]},1));
  breathe(G,t,1);breathe(A,t+.7,1);G.root.updateMatrixWorld(true);A.root.updateMatrixWorld(true);
  const gh=wp(G.j.head),ah=wp(A.j.head);
  const eyeG=ss(b,1.6,2.2)*(1-ss(b,2.6,3.1))+ss(b,4.8,5.6); lookAt(A,[gh.x,gh.y+.02,gh.z],Math.min(1,eyeG)*.85); lookAt(A,[.4,.9,-.1],take*.8);
  lookAt(G,E,ss(b,4,4.8)*low*.7); lookAt(G,[ah.x,ah.y+.04,ah.z],up*.95);
  // ---- 袋子：阿姨右手递，女生左手接（离镜头远的那一侧）
  const bagT=kf(b,[[0,[-.14,1.17,-.14]],[1.1,[-.14,1.19,-.12]],[2,[-.14,1.21,.06]],[2.5,[-.16,1.2,.18]],[3,[-.3,.9,.48]],[3.7,[-.29,.705,.57]]]);
  reach(A,'R',bagT.map((v,i)=>i===1?v+.035:v),{f:[.25,-.35,1],n:[0,-1,.1],pole:[-1,-.5,-.3],k:1-ss(b,2.15,2.7)}); A.grip('R',.8*(1-ss(b,2,2.3)));
  reach(G,'L',bagT.map((v,i)=>i===1?v+.02:v),{f:[.1,-.5,-1],n:[.6,-.2,0],pole:[-1,-.6,b>2.6?1.5:.3],k:ss(b,1.1,1.9)}); G.grip('L',.2+.8*ss(b,1.9,2.2));
  bag.position.set(...bagT); if(b>2){const p=wp(G.handL);bag.position.lerp(p,ss(b,2,2.4))} bag.rotation.set(.12*Math.sin(b*2.2)*Math.exp(-Math.max(0,b-2)*.7),.3,0);
  // ---- 鸡蛋：阿姨左手抓、塞；右手从下面托住女生的手
  const basket=[.42,1.09,-.1],gone=ss(b,7.7,8.4);
  const al=kf(b,[[0,[-.05,1.16,-.14]],[.9,[-.03,1.13,-.12]],[1.6,[.04,1.06,-.12]],[2.4,[.14,1.0,-.16]],[3.5,basket],[4,[.38,1.06,-.14]],[4.55,[.2,1.13,-.02]],[5,[E[0],E[1]+.032,E[2]]],[5.25,[E[0],E[1]+.032,E[2]]],[5.75,[E[0]+.01,E[1]+.095,E[2]-.085]],[6.05,[E[0]+.01,E[1]+.08,E[2]-.06]],[6.5,[E[0],E[1]+.036,E[2]]],[7.6,[E[0],E[1]+.036,E[2]]],[8.5,[.2,.98,-.2]]]);
  reach(A,'L',al,{f:[-.25,-.12,1],n:[0,-1,.05],pole:[1,-.7,-.2]}); A.grip('L',b<3.4?.3:b<5?.55:lerp(.55,.3,ss(b,8,9)));
  const hold=ss(b,3.9,4.6);
  const gr=kf(b,[[3.5,[.18,1.07,.4]],[4.1,[.14,1.0,.23]],[4.5,[.12,.975,.14]],[5,[E[0],E[1]-.028,E[2]]],[5.18,[E[0],E[1]-.036,E[2]]],[5.5,[E[0],E[1]-.028,E[2]]],[8,[E[0],E[1]-.028,E[2]]],[9.4,[.05,1.05,.3]]]);
  reach(G,'R',gr,{f:[lerp(-.2,-.75,ss(b,8,9.4)),lerp(.05,.12,ss(b,8,9.4)),-1],n:[0,1,lerp(0,-.35,ss(b,8,9.4))],pole:[1,-.8,.2],k:ss(b,3.1,3.6)}); G.grip('R',b<5?.12:lerp(.12,.24,ss(b,5,5.5)));
  if(b>3.6&&b<9)reach(A,'R',[E[0]-.02,gr[1]-.045,gr[2]+.0],{f:[.5,-.05,1],n:[0,1,0],pole:[-1,-.7,-.2],k:ss(b,4,4.7)*(1-gone)});
  egg.visible=b>3.3;if(b<5){inPalm(A,'L',egg,.03,.012)}else{inPalm(G,'R',egg,.032,.012)} egg.rotation.set(1.35,.4,.2);
  // ---- 光
  st.steam.forEach((x,i)=>x.update(t+4,b<8?1:.8));
  const k=passLight(st.spark,c,A,'L',G,'R',b,5.85,8.02,t,.55);
  A.setGlow(b<5.5?.15+.05*Math.sin(b*1.7)*.3:b<6?lerp(.15,.42,ss(b,5.5,5.9)):lerp(.42,.27,ss(b,6,6.8))); G.setGlow(glowUp(b,7.95,.03,.42,.7,.75));
  if(b>=4&&b<6&&A.light)A.light.intensity*=.3;
  const eg=ss(b,6.6,7)*(1-ss(b,7.3,8.6)*.75);st.eggM.forEach(m=>{m.emissive.set(0xff9a3a);m.emissiveIntensity=eg*.6});
  st.L.hemi.intensity=st.L.hemi.intensity0??=st.L.hemi.intensity; st.look.warm=.2+.18*ss(b,6,10); st.look.exposure=1.08+.06*ss(b,7.8,9);
  st.fill.intensity=b<8?3.2:.9; st.lamp.intensity=b<8?4.5:2.6;
  // ---- 脸
  const bl=wave(b,[[1.2,.16],[3.1,.15],[8.75,.16],[10.9,.14]]);
  G.face({blink:clamp(.35*low+bl),lookX:0,lookY:-.5*low+.15*up,brow:lerp(-.6,ss(b,9.7,10.3)>.0?lerp(.7,.25,ss(b,9.7,10.3)):.7,up),smile:lerp(-.25,.75,ss(b,9.7,10.5)),mouth:.32*up*(1-ss(b,9.5,10))});
  A.face({blink:clamp(wave(b,[[.8,.14],[3.8,.15],[6.9,.15]])),lookY:-.25*take,brow:lerp(-.05,.3,ss(b,4.8,5.4)),smile:lerp(.25,.7,ss(b,4.6,5.5)),mouth:.18*wave(b,[[2.5,.4],[5.3,.5]])});
 }}};
