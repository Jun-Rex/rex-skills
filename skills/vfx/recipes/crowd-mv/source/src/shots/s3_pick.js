// 蹲下来捡书。大学生面朝 +Z 蹲着，女生从 z- 跑来越过他、停、折回，面朝 -Z 蹲下。机位在 -X 一侧（马路上），近处的手：大学生右手、女生左手
import * as THREE from 'three'; import {V,ss,seg,kf,lerp,cam,handheld,mat,mesh,clamp,hash,canvasTex} from '../util.js';
import {addLights,practical} from '../look.js'; import {makeHero} from '../chars.js'; import {P,setPose,mixPose,addPose,walk,run,stepLen,breathe} from '../motion.js';
import {makeSpark,makeDust} from '../fx.js'; import {makeSky,makeStreet} from '../city.js'; import {makeBook,makePaper} from '../rooms.js';
import {wp,passLight,glowUp,reach,gaze,wave} from './_s3ab.js';
const knee=(C,sd)=>{const p=wp(C.j['kn'+sd]),f=new THREE.Vector3(0,0,1).applyQuaternion(C.root.quaternion);p.addScaledVector(f,-.02);p.y+=.068;reach(C,sd,p,{f:[f.x*.8,-.22,f.z],n:[0,-1,0],pole:[Math.sign(p.x||1),.1,-f.z]})};
const grp=o=>o.group||o, SL=1.45, PI=Math.PI;
// 地上的书 [x,z,转角]；0 号是两人同时碰到的那本，1 号女生先捡，2 号大学生先捡
const GB=[[-.27,0,.08],[-.4,.36,1.1],[-.3,-.42,.2],[.34,.12,2.1],[.12,.62,.7],[.5,-.1,-.5],[.42,-.5,1.7],[-.75,-.55,.3],[-1.2,.95,2.4],[.55,.7,.1]];
const PILE=[-.5,.52]; // 摞书的地方：靠镜头一侧
export const shots={s3_pick:{mb:b=>b<2.4||b>9.8?3:1,
 cues:[{b:0,what:'女生赶路跑来（左脚落地）',sfx:'step'},{b:1,what:'从大学生身边跑过去',sfx:'step'},{b:2,what:'刹住脚，回头看',sfx:'step'},{b:3,what:'折回来',sfx:'step'},{b:4,what:'切近：蹲在他对面，一起捡',sfx:'cloth',cut:true},{b:5,what:'她摞上一本',sfx:'books'},{b:6,what:'两只手碰到同一本书，光传过去',sfx:'sparkle'},{b:8,what:'切正面：光到他胸口，她把书摞好递给他',sfx:'ding',cut:true},{b:9,what:'他把书抱稳',sfx:'books'},{b:10,what:'女生转过身，从镜头边跑过去',sfx:'step'},{b:11,what:'女生已跑出画，大学生抱着书目送',sfx:'step'}],
 build(ctx){const {scene}=ctx;
  const L=addLights(scene,'dawn',{target:[0,.7,.3],size:4.2,dir:[-1.6,3.4,6],hemi:1.35});
  makeSky(scene,{time:'dawn'}); practical(scene,[-2.4,1.5,.2],0xffe0c0,3.4,5);
  const street=makeStreet({kind:'campus',len:80,seed:11,time:'dawn'}); street.group.position.set(-2.7,0,-24); scene.add(street.group);
  const S=makeHero('student'),G=makeHero('girl'); scene.add(S.root,G.root); G.bag(true); S.bag(true);
  const books=GB.map((p,i)=>{const o=makeBook(i*3+2),w=new THREE.Group();w.add(grp(o));w.userData.h=o.h||.034;scene.add(w);return w});
  const nt=[0,1].map(q=>canvasTex(300,424,(g,w,h)=>{g.fillStyle='#f4f1e6';g.fillRect(0,0,w,h);g.strokeStyle='#a9bccb';g.lineWidth=1.5;for(let y=40;y<h-20;y+=24){g.beginPath();g.moveTo(22,y);g.lineTo(w-22,y);g.stroke()}g.strokeStyle=q?'#33517e':'#3b3f48';g.lineWidth=3;for(let r=0;r<13;r++){if(q?r>6&&r<12:r>1&&r<6)continue;g.beginPath();const n=8+hash(r,q)*14|0;for(let i=0;i<=n*3;i++)g.lineTo(28+i*3.7,34+r*24-Math.abs(Math.sin(i*1.7+hash(i,r)*3))*11);g.stroke()}
    const y0=q?330:140;g.strokeStyle='#b0483c';g.beginPath();g.moveTo(50,y0-90);g.lineTo(50,y0);g.lineTo(240,y0);g.stroke();g.beginPath();for(let i=0;i<=40;i++)g.lineTo(50+i*4.4,y0-10-70*Math.exp(-(((i-20)/8)**2)));g.stroke()})); // 课堂笔记，手写体线条加一张小图
  const papers=[]; for(let i=0;i<7;i++){const po=makePaper(i+1),k=grp(po);if(po.sheet)po.sheet.material=new THREE.MeshStandardMaterial({map:nt[i%2],roughness:.9,side:THREE.DoubleSide});const w=new THREE.Group();k.rotation.x=-PI/2;w.add(k);w.position.set(-.9+hash(i,3)*1.9,.012+i*.001,-1+hash(i,5)*2.3);w.rotation.y=hash(i,7)*6;scene.add(w);papers.push(w)}
  const flap=mesh(new THREE.SphereGeometry(1,28,18),mat(0xd3c8b6),-.125,.318,.818);flap.scale.set(.036,.078,.054);flap.rotation.set(-.35,0,0);scene.add(flap); // 蹲下时衣摆的边角
  const glowM=[];books[0].traverse(o=>{if(o.isMesh){o.material=Array.isArray(o.material)?o.material.map(m=>m.clone()):o.material.clone();[].concat(o.material).forEach(m=>m.emissive&&glowM.push(m))}});
  const spark=makeSpark(scene,{color:0xffb45a,size:.05,light:.14}); const dust=makeDust(scene,{box:[5,2.4,7],n:70,seed:4,size:.014});
  return {look:{...L.look},L,S,G,books,papers,spark,dust,street,glowM,flap}},
 update(st,b,ctx){const {S,G,books}=st,c=ctx.camera,t=b*ctx.spb;
  if(b<4){const k=ss(b,.2,2.4),k2=ss(b,2.6,4);cam(c,[-3.7+.6*k2,1.05-.15*k2,lerp(-.75,.5,k)-.2*k2],[.1,.82-.12*k2,lerp(-.6,.55,k)-.2*k2],33);handheld(c,t,.02,1)}
  else if(b<8){const k=ss(b,4,8);cam(c,[lerp(-2.2,-1.9,k),lerp(.62,.56,k),lerp(.1,-.02,k)],[0,lerp(.5,.52,k),0],37);handheld(c,t,.009,2)}
  else{const k=ss(b,8,12);cam(c,[lerp(.72,.56,k),lerp(1.3,1.34,k),lerp(4.0,2.95,ss(b,10.2,12))],[lerp(-.04,.14,k),lerp(1.16,1.24,k),-.1],27);handheld(c,t,.012,3)}
  const wS=(p)=>p; let sFace={},gFace={};
  // ---- 大学生
  if(b<8){ S.root.position.set(0,0,-.65);S.root.rotation.y=-.3;
    const u=.5+.5*Math.sin(b*PI*.5-.6); let p=P(S,'crouch'); p=addPose(p,{spine:[.1,0,0],chest:[.12*(1-ss(b,6.2,7.6)),b<4?.12*u:0,0]},1); setPose(S,p); breathe(S,t,1.2);
    if(b<4){ // 一个人慢慢捡：伸手、捡起、放到腿边
      const h=kf(b,[[0,[-.3,.12,-.4]],[.8,[-.3,.07,-.42]],[1.6,[-.4,.2,-.15]],[2.2,[-.5,.12,-.05]],[3.2,[-.3,.16,-.1]],[4,[-.2,.2,-.05]]]);
      reach(S,'R',h,{f:[-.3,-.6,1],n:[0,-1,-.4],pole:[-1,.2,-.3]}); knee(S,'L');
      gaze(S,h,.8); const n=ss(b,2.5,3.1);const gh=[G.root.position.x,1.2,1.3];gaze(S,[-.4,1.25,1.5],n*.8);
      sFace={brow:lerp(-.7,-.1,n),lookY:-.4*(1-n),smile:-.3,mouth:.15*n,blink:wave(b,[[2.4,.15],[1,.14]])};
    }else{
      const h=kf(b,[[4,[-.4,.2,-.36]],[4.5,[-.3,.07,-.42]],[5.1,[-.38,.24,-.18]],[5.4,[-.36,.22,-.16]],[6,[-.27,.07,-.085]],[7.4,[-.27,.072,-.085]],[8,[-.26,.16,-.085]]]);
      reach(S,'R',h,{f:[-.05,-.35,1],n:[0,-1,-.25],pole:[-1,.25,-.3]}); knee(S,'L');
      const e=ss(b,6.5,7.1),gh=wp(G.j.head).add(V(-.45,.12,0)); gaze(S,h,.62);gaze(S,gh,e);
      sFace={brow:lerp(-.65,.45,ss(b,6.5,7.2)),lookY:-.35*(1-e),smile:lerp(-.3,.15,ss(b,7,8)),mouth:.22*ss(b,6.6,7)*(1-ss(b,7.4,8)),blink:wave(b,[[5.2,.14],[6.6,.15]])};
    }
  }else{ S.root.position.set(.24,0,-.3);S.root.rotation.y=-.06; const up=ss(b,8.2,10.6);
    setPose(S,addPose(P(S,'stand'),{spine:[-.05*up,0,0],chest:[-.13*up,0,0],neck:[-.06*up,0,0]},1));breathe(S,t,1.1);
    const gp=G.root.position; const e=ss(b,8.4,9); gaze(S,b<9.2?[-.1,1.45,.55]:[lerp(-.1,-.75,ss(b,9.4,11.4)),1.42,lerp(.55,3.0,ss(b,9.4,11.2))],lerp(.4,.9,e));
    sFace={brow:lerp(.5,.2,ss(b,9,10.4)),smile:lerp(.1,.72,ss(b,9.6,11)),lookY:0,mouth:.12*ss(b,8.2,8.6)*(1-ss(b,9.4,10)),blink:wave(b,[[8.9,.15],[10.7,.15]])};
  }
  // ---- 女生
  if(b<4){ const u=b<1.25?b:1.25+.75*(1-Math.pow(1-clamp((b-1.25)/1.1),2.2)), z=-1.75+u*SL; // 刹车时步子跟着位移走
    const back=ss(b,2.45,3.5),down=ss(b,3.25,4.15); const x=lerp(-.72,-.02,back),zz=lerp(z,.62,back);
    G.root.position.set(x,0,zz); G.root.rotation.y=-(PI-.3)*ss(b,2.3,3.25);
    let p; if(b<2.3){p=run(G,u,{style:'girl',stepLen:SL,power:lerp(.95,.35,ss(b,1.3,2.1))});const brake=ss(b,1.55,2.05);p=mixPose(p,addPose(P(G,'stand'),{y:.955,hips:[-.12,0,0],spine:[.1,0,0],shL:[-.1,0,.3],shR:[-.02,0,-.34],elL:[-.55,0,0],elR:[-.5,0,0]},1),brake*.75)}
    else p=mixPose(mixPose(run(G,2,{style:'girl',stepLen:SL,power:.35}),addPose(P(G,'stand'),{y:.955,hips:[-.12,0,0],spine:[.1,0,0],shL:[-.1,0,.3],shR:[-.02,0,-.34],elL:[-.55,0,0],elR:[-.5,0,0]},1),.75),walk(G,(b-2.3)*1.0,{style:'girl'}),ss(b,2.3,2.6));
    p=mixPose(p,P(G,'crouch'),down); setPose(G,p);
    gaze(G,[0,.75,-.5],ss(b,1.85,2.3)*.95);
    gFace={brow:lerp(-.2,.35,ss(b,1.9,2.4)),lookX:b<2.6?-.7*ss(b,1.7,2):0,lookY:-.2,smile:0,mouth:.25*(1-ss(b,3,3.6)),blink:wave(b,[[2.35,.14]])};
  }else if(b<8){ G.root.position.set(-.02,0,.62);G.root.rotation.y=-(PI-.3);
    setPose(G,addPose(P(G,'crouch'),{spine:[.12,0,0],chest:[.1,0,0]},1));breathe(G,t+.4,1.6);
    const h=kf(b,[[4,[-.4,.12,.38]],[4.35,[-.4,.078,.38]],[4.7,[-.44,.27,.46]],[5,[PILE[0],.155,PILE[1]+.04]],[5.3,[-.42,.24,.34]],[6,[-.27,.07,.085]],[7.4,[-.27,.072,.085]],[8,[-.26,.16,.085]]]);
    reach(G,'L',h,{f:[-.05,-.35,-1],n:[0,-1,.25],pole:[-1,.25,.3]}); knee(G,'R');
    const e=ss(b,6.3,6.9),sh=wp(S.j.head).add(V(-.45,.1,0));gaze(G,h,.6);gaze(G,sh,e*.95);
    gFace={brow:lerp(0,.35,e),lookY:-.3*(1-e),smile:lerp(.05,.75,ss(b,6.6,7.4)),blink:wave(b,[[4.6,.14],[6.35,.14]])};
  }else{ const u=b-10,go=ss(b,9.35,10.05),r0=-(PI+.12); // 递过去、转身、跑
    const adv=b<10?0:u*SL; G.root.position.set(lerp(-.4,-.55,go)-.16*Math.max(0,u),0,.5+.12*go+adv); G.root.rotation.y=lerp(r0,-2*PI-.09,go);
    let p=P(G,'stand'); p=addPose(p,{spine:[.08*(1-go),0,0],chest:[.06*(1-go),0,0]},1); if(b>9.35)p=mixPose(p,run(G,b<10?-(10-b)*.9:u,{style:'girl',stepLen:SL,power:lerp(.3,.95,ss(b,9.6,10.8))}),ss(b,9.4,10)); setPose(G,p);
    const sh=wp(S.j.head);gaze(G,sh,(1-ss(b,9.2,9.8))*.9);
    gFace={brow:.3,smile:.7,mouth:.12*ss(b,10,10.6),blink:wave(b,[[8.6,.14],[9.6,.2]])};
  }
  S.root.updateMatrixWorld(true);G.root.updateMatrixWorld(true);
  st.flap.visible=b>=4&&b<8;
  // ---- 书
  const hh=i=>books[i].userData.h, half=i=>hh(i)/2;
  books.forEach((k,i)=>{const [x,z,r]=GB[i];k.visible=true;k.position.set(x,half(i)+.004,z);k.rotation.set(0,r,0)});
  if(b<8){ // 1 号：女生摞上；2 号：大学生先前捡的
    if(b<4){const a=b<.8?0:1;if(a&&b<2.2){const h=wp(S.handR);books[2].position.set(h.x,h.y-.03,h.z)}else if(b>=2.2)books[2].position.set(-.5,half(2)+.004,-.05)}else books[2].position.set(PILE[0],half(2)+.004,PILE[1]);
    if(b>=4.35&&b<5){const h=wp(G.handL);books[1].position.set(h.x,h.y-.035,h.z);books[1].rotation.y=lerp(1.1,.35,ss(b,4.35,5))}else if(b>=5){books[1].position.set(PILE[0]+.01,.004+hh(2)+half(1),PILE[1]+.01);books[1].rotation.y=.35}
    if(b>7.4){const y=.08*ss(b,7.4,8);books[0].position.y+=y}
  }else{ // 摞成一叠，从她手里到他手里
    const n=6,hand=ss(b,8.1,9),by=kf(b,[[8,1.0],[9,.98],[9.15,.955],[9.5,.975]])-.06,cx=lerp(-.14,.215,hand),cz=lerp(.17,.02,hand),ry=lerp(.35,-.06,hand);
    let yy=by;for(let i=0;i<books.length;i++){if(i<n){const j=(hash(i,9)-.5)*.03;books[i].position.set(cx+j,yy+half(i),cz+(hash(i,8)-.5)*.02);yy+=hh(i)+.001;books[i].rotation.y=PI/2+ry+(hash(i,4)-.5)*.25}else books[i].visible=false}
    const side=.115;
    for(const [sd,s] of [['L',1],['R',-1]]){ reach(S,sd,[cx+s*side,by-.012,cz-.02],{f:[-s*.5,.05,1],n:[0,1,0],pole:[s,-.7,-.4],k:ss(b,7.9,8.7)}); }
    const rel=1-ss(b,8.95,9.4); for(const [sd,s] of [['L',-1],['R',1]])reach(G,sd,[cx+s*.1,by+.0,cz+.05],{f:[-s*.4,.05,-1],n:[0,1,0],pole:[s,-.7,.4],k:rel});
  }
  // ---- 光
  st.dust.update(t+3,1);
  passLight(st.spark,c,G,'L',S,'R',b,6.02,8.02,t,.62,.09);
  G.setGlow(b<5.6?.35:b<6.05?lerp(.35,.6,ss(b,5.6,6.05)):lerp(.6,.26,ss(b,6.05,7))); S.setGlow(b<8?.05+.0*b:glowUp(b,7.95,.1,.55,.8,.6));
  const eg=ss(b,6.7,7.05)*(1-ss(b,7.3,8.3)*.85);st.glowM.forEach(m=>{m.emissive.set(0xff9a3a);m.emissiveIntensity=eg*.3});
  st.look.warm=lerp(.42,.62,ss(b,5,11)); st.look.exposure=1.14+.06*ss(b,6,9);
  S.face(sFace);G.face(gFace);
 }}};
