import * as THREE from 'three';
import {kf,seg,ss,outBack,cam,handheld,mat,mesh,canvasTex,V,lerp,clamp,noise1,pulse,rng,KIDFONT,FONT} from '../util.js';
import {addLights,practical,spot} from '../look.js';
import {makeHero} from '../chars.js';
import {P as PO,setPose,addPose,ikArm,lookAt,breathe,walk,stepLen} from '../motion.js';
import {makeSpark,flyLight,makeDust,makeShaft} from '../fx.js';
import {rbox,kidNote,dadBag} from './_s3c.js';
const wp=(o)=>o.getWorldPosition(new THREE.Vector3());
// 老房子的门口：半截绿墙裙、防盗门贴福字、鞋柜、挂钩上的衣服、椅子上放着爸爸的包
function hall(s){ const g=new THREE.Group(); s.add(g); const add=(o)=>(g.add(o),o);
  const fl=canvasTex(1024,1024,(c,w,h)=>{const r=rng(3);for(let i=0;i<8;i++)for(let j=0;j<8;j++){const v=150+r()*22|0;c.fillStyle=`rgb(${v},${v-14},${v-34})`;c.fillRect(i*128,j*128,128,128);c.strokeStyle='rgba(60,50,40,.55)';c.lineWidth=5;c.strokeRect(i*128,j*128,128,128)}});fl.wrapS=fl.wrapT=THREE.RepeatWrapping;fl.repeat.set(2,2);
  const f=mesh(new THREE.PlaneGeometry(6,6),new THREE.MeshStandardMaterial({map:fl,roughness:.55}),0,0,1.6,false);f.rotation.x=-Math.PI/2;add(f);
  const wall=canvasTex(2048,1024,(c,w,h)=>{c.fillStyle='#d5d0bf';c.fillRect(0,0,w,h);c.fillStyle='#7fa390';c.fillRect(0,h*.6,w,h*.4);c.fillStyle='#5f8573';c.fillRect(0,h*.595,w,9);const r=rng(9);for(let i=0;i<240;i++){c.fillStyle=`rgba(${r()<.5?'70,60,45':'255,250,235'},${r()*.06})`;c.beginPath();c.ellipse(r()*w,r()*h,20+r()*90,8+r()*40,r()*3,0,7);c.fill()}
    c.strokeStyle='rgba(60,90,160,.5)';c.lineWidth=5;c.lineCap='round';for(let k=0;k<3;k++){c.beginPath();let x=520+k*90,y=h*.7;c.moveTo(x,y);for(let i=0;i<14;i++){x+=(r()-.5)*70;y+=(r()-.5)*60;c.lineTo(x,y)}c.stroke()}});
  add(mesh(new THREE.PlaneGeometry(5.6,2.8),new THREE.MeshStandardMaterial({map:wall,roughness:.85}),-.2,1.4,-.42,false)); add(mesh(rbox(5.6,.09,.02,.005),mat(0x6b4b36),-.2,.045,-.41));
  // 防盗门（右）
  const dg=new THREE.Group();dg.position.set(1.02,0,-.38);add(dg);dg.add(mesh(rbox(1.0,2.12,.06,.01),mat(0x5b2f28,{roughness:.45,metalness:.2}),0,1.06,0),mesh(rbox(.88,2.0,.05,.015),mat(0x7a4034,{roughness:.4,metalness:.2}),0,1.03,.03));for(const y of[.55,1.45])dg.add(mesh(rbox(.62,.66,.03,.03),mat(0x8b4c3d,{roughness:.4,metalness:.2}),0,y,.055));dg.add(mesh(rbox(.05,.22,.05,.02),mat(0xc7a868,{metalness:.7,roughness:.3}),-.36,1.02,.08));const hd=mesh(new THREE.CapsuleGeometry(.012,.1,4,8),mat(0xd8bb7a,{metalness:.7,roughness:.3}),-.31,1.05,.125);hd.rotation.z=Math.PI/2;dg.add(hd);
  const fu=mesh(new THREE.PlaneGeometry(.34,.34),new THREE.MeshStandardMaterial({map:canvasTex(400,400,(c)=>{c.fillStyle='#c0281f';c.fillRect(0,0,400,400);c.strokeStyle='#e7b34a';c.lineWidth=9;c.strokeRect(22,22,356,356);c.fillStyle='#efc35a';c.font='700 270px '+FONT;c.textAlign='center';c.textBaseline='middle';c.fillText('福',200,208)}),roughness:.8}),0,1.5,.075,false);fu.rotation.z=Math.PI/4;dg.add(fu); 
  const mt=mesh(rbox(.75,.015,.42,.006),mat(0x7d2f2a),1.0,.008,.02);add(mt);
  // 鞋柜（左后）和鞋
  const cb=new THREE.Group();cb.position.set(-1.35,0,-.24);add(cb);cb.add(mesh(rbox(.95,.82,.32,.015),mat(0xa77b50),0,.41,0));for(const s of[-1,1])cb.add(mesh(rbox(.44,.7,.02,.01),mat(0xb98a5c),s*.228,.42,.165),mesh(new THREE.SphereGeometry(.014,10,8),mat(0xddd0a8),s*.04,.45,.185));
  cb.add(mesh(new THREE.LatheGeometry([[0,0],[.06,0],[.1,.05],[.095,.05],[.055,.012],[0,.012]].map(p=>new THREE.Vector2(...p)),20),mat(0x6f94ad),-.22,.82,.02)); const pot=new THREE.Group();pot.position.set(.26,.82,0);pot.add(mesh(new THREE.CylinderGeometry(.06,.045,.09,16),mat(0xb0603c),0,.045,0));for(let i=0;i<9;i++){const l=mesh(new THREE.SphereGeometry(.05,10,8),mat(i%2?0x4f8a4e:0x67a35c),Math.cos(i*2.4)*.05,.13+i*.012,Math.sin(i*2.4)*.05);l.scale.set(1,.35,.6);l.rotation.set(i,i*2.1,.5);pot.add(l)}cb.add(pot);
  const shoe=(x,z,c,s=1,ry=0)=>{for(const d of[-.055,.055]){const o=mesh(new THREE.CapsuleGeometry(.038*s,.13*s,6,12),mat(c),x+d*s*1.05,.036*s,z);o.rotation.set(Math.PI/2,0,ry);o.scale.set(1,1,.82);add(o);const h=mesh(new THREE.SphereGeometry(.036*s,12,8),mat(c),x+d*s*1.05,.055*s,z-.05*s);add(h)}}; shoe(-1.62,.17,0x3a3f4a,1.15);shoe(-1.88,.2,0xd8dde4,.75,.1);shoe(-2.12,.15,0xb0584e,.95,-.1);shoe(.62,.1,0x2c2620,1.2,.05);
  // 挂钩和衣服、伞、孩子画
  add(mesh(rbox(1.0,.06,.025,.01),mat(0x8a6242),-1.3,1.62,-.4)); const coat=(x,c,h)=>{const o=mesh(new THREE.CapsuleGeometry(.13,h,8,18),mat(c),x,1.52-h/2-.1,-.33);o.scale.set(1.15,1,.45);add(o);const sl=mesh(new THREE.CapsuleGeometry(.045,h*.8,6,10),mat(c),x+.16,1.42-h/2,-.31);sl.rotation.z=.12;add(sl)};coat(-1.62,0x49607a,.5);coat(-1.18,0xb7736a,.42);
  const pic=mesh(new THREE.PlaneGeometry(.36,.27),new THREE.MeshStandardMaterial({map:canvasTex(540,400,(c)=>{c.fillStyle='#fbf6e6';c.fillRect(0,0,540,400);c.lineCap='round';c.lineWidth=12;c.strokeStyle='#57a05a';c.beginPath();c.moveTo(30,340);c.quadraticCurveTo(270,310,510,345);c.stroke();const pp=(x,h,k)=>{c.strokeStyle=k;c.beginPath();c.arc(x,335-h,26,0,7);c.stroke();c.beginPath();c.moveTo(x,361-h);c.lineTo(x,310);c.lineTo(x-18,338);c.moveTo(x,310);c.lineTo(x+18,338);c.moveTo(x-34,385-h);c.lineTo(x+34,385-h);c.stroke()};pp(150,190,'#8a5a3a');pp(270,120,'#e58a2a');pp(390,175,'#c04a5a');c.strokeStyle='#f0b030';c.beginPath();c.arc(470,70,36,0,7);c.stroke()}),roughness:.9}),-.18,1.42,-.415,false);pic.rotation.z=-.05;add(pic);
  add(mesh(rbox(.24,.3,.07,.01),mat(0xbfc4c2,{roughness:.5}),.3,1.86,-.39)); const um=mesh(new THREE.LatheGeometry([[0,-.36],[.006,-.36],[.008,-.31],[.036,.05],[.03,.12],[.012,.16],[.009,.3],[0,.3]].map(p=>new THREE.Vector2(...p)),14),mat(0x4a6a86,{roughness:.6}),.44,.38,-.34);um.rotation.z=.13;add(um);const uh=mesh(new THREE.TorusGeometry(.028,.009,8,16,Math.PI),mat(0x6b4128),.372,.68,-.34);uh.rotation.z=.13;add(uh);
  // 椅子：木头方椅
  const ch=new THREE.Group();ch.position.set(.02,0,-.06);add(ch);const wd=mat(0x9b6a3f,{roughness:.5});ch.add(mesh(rbox(.44,.035,.4,.012),wd,0,.43,0));for(const x of[-1,1])for(const z of[-1,1])ch.add(mesh(rbox(.035,z<0?.92:.42,.035,.008),wd,x*.19,z<0?.46:.21,z*.17));for(const y of[.62,.74,.86])ch.add(mesh(rbox(.4,.05,.018,.008),wd,0,y,-.17));
  const jk=mesh(rbox(.42,.34,.07,.035),mat(0x5a3b26),0,.76,-.185);add(jk);const jt=mesh(rbox(.45,.07,.12,.035),mat(0x5a3b26),.02,.93,-.225);add(jt);for(const s of[-1,1]){const q=mesh(new THREE.CapsuleGeometry(.045,.36,6,14),mat(0x4f3220),.02+s*.225,.70,-.19);q.rotation.z=s*.07;add(q);const cu=mesh(new THREE.CylinderGeometry(.047,.047,.03,16),mat(0x3a2517),.02+s*.241,.515,-.19);add(cu)}const cl=mesh(new THREE.TorusGeometry(.075,.022,8,20,Math.PI),mat(0x47301f),.02,.945,-.2);cl.rotation.x=-1.0;add(cl);
  return g }
export const shots={ s3_note:{ mb:1,
  cues:[{b:0,what:'孩子踮着脚走到门口',sfx:'step'},{b:2,what:'切：纸条特写「爸爸加油」',sfx:'paper',cut:true},{b:5,what:'切：把纸条对折',sfx:'paper',cut:true},{b:6,what:'纸条塞进爸爸的包，光跟着进去',sfx:'sparkle'},{b:7,what:'盖好，轻轻拍一下包',sfx:'tap'}],
  build(ctx){ const s=ctx.scene; hall(s); const L=addLights(s,'night_in',{target:[-.2,.7,.2],size:2.6,key:.75,hemi:1.0,dir:[3,4,4]});
    const kid=makeHero('kid'); s.add(kid.root); kid.bag(false); const bag=dadBag(); bag.group.position.set(.03,.45,0); bag.group.rotation.y=-.12; s.add(bag.group);
    const warm=spot(s,[-3.0,1.7,1.0],[-.2,.5,-.1],0xffbd78,13,.5,.7,7,false); const rim=spot(s,[1.6,2.2,.6],[-.5,.9,0],0x8fb0ff,5,.7,.8,6);
    const note=kidNote(); s.add(note.group); const nl=practical(s,[0,1,0],0xffb45a,.0,.9); const spark=makeSpark(s,{color:0xffb45a,size:.04,light:.14}); const dust=makeDust(s,{box:[2.4,1.6,1.4],n:50,seed:7,size:.006});
    return {look:L.look,L,kid,bag,note,nl,spark,dust,sl:stepLen(kid,'walk')} },
  update(s,b,ctx){ const t=b*ctx.spb,{kid,bag,note}=s;
    const x0=-1.5,x1=-.40; const d=kf(b,[[-8,0],[0,.22],[2,1.1],[2.01,1.1]],k=>k); const X=(b>=2&&b<5)?-.66:x0+Math.min(1.1,d);
    kid.root.position.set(X,0,.02); kid.root.rotation.set(0,Math.PI/2-.08,0); const c1=b<2;
    if(c1){ const w=walk(kid,d*1.0,{style:'kid',amp:.55}); let p=addPose(w,{spine:[.16,0,0],chest:[.08,0,0],neck:[-.06,0,0],anL:[.22,0,0],anR:[.22,0,0],shL:[0,0,.12],shR:[0,0,-.12]},1); setPose(kid,p); kid.root.position.y+=.022; }
    else {const q=b<5?0:1;setPose(kid,addPose(PO(kid,'stand'),{spine:[.1*q-.08*(1-q),0,0],chest:[.08*q-.06*(1-q),0,0],neck:[.04,0,0],head:[.05,0,0]},1))}
    kid.root.updateMatrixWorld(true);
    const fold=ss(b,5.05,5.45), dip=ss(b,5.5,6), outH=ss(b,6.25,6.65), pat=b>6.65?Math.max(0,Math.sin((b-6.75)*Math.PI*2))*.05*(b<7.5?1:0):0; const M=wp(bag.mouth);
    if(dip>0){ setPose(kid,addPose(PO(kid,'stand'),{spine:[.1+.16*dip*(1-outH*.7),0,0],chest:[.08+.08*dip*(1-outH*.6),0,0],neck:[.04,0,0],head:[.05,0,0]},1)); kid.root.updateMatrixWorld(true) }
    // 视线
    const eye=c1?V(lerp(.03,-2.5,ss(b,.7,1.0)*(1-ss(b,1.45,1.8))),lerp(.7,1.2,ss(b,.7,1.0)*(1-ss(b,1.45,1.8))),lerp(0,1.6,ss(b,.7,1.0)*(1-ss(b,1.45,1.8)))):b<5?V(X+.3,.8,.02):M.clone().lerp(V(.6,1.0,1.1),ss(b,6.9,7.25)*.55); lookAt(kid,eye,.8); breathe(kid,t,.6);
    // 纸条位置：胸前 -> 包口 -> 包里
    const ch=wp(kid.glowPos); const hold=V(X+(c1?.30:.33),c1?.80:lerp(.825,.84,Math.sin(b)*.5+.5),c1?.03:.05); let np=hold.clone(); if(dip>0){ np.lerp(M.clone().add(V(-.01,.09,0)),ss(b,5.5,5.85)); np.lerp(M.clone().add(V(0,-.09,0)),ss(b,5.82,6.12)) }
    note.group.position.copy(np); note.group.visible=b<6.2; const op=1-fold; note.set(c1?.12:Math.max(.02,op*(b<5?ss(b,2,2.35)*.88+.12:1)*.97)); note.group.scale.setScalar(c1?1:1.2-.2*ss(b,5.05,5.4));
    note.group.rotation.set(0,0,0); if(c1)note.group.rotation.set(-.2,-Math.PI/2+.5,0,'YXZ'); else note.group.rotation.set(lerp(-.72,-.1,ss(b,5.4,5.8)),-Math.PI/2+.30*(b<5?1:0)+dip*.5,.03*Math.sin(b*2),'YXZ');
    const n1=b<2?.08:kf(b,[[2,.03],[3,.045],[5,.055],[6,.12]]); note.glow(n1); s.nl.intensity=b<6.2?(b>=2&&b<5?.05:.2)*n1:0; s.nl.position.copy(np).add(V(-.08,.06,.05));
    // 手
    const ax=V(0,0,1).applyQuaternion(kid.root.quaternion); const side=V(1,0,0).applyQuaternion(kid.root.quaternion); const hw=note.W/2; const e=lerp(hw*.98,.035,Math.max(fold,c1?1:0));
    const fo=Math.max(fold,c1?1:0); let hl=note.grip(-1,fo), hr=note.grip(1,fo); if(b>=2&&b<5){const q=1-ss(b,2,2.35)*.88-.12; hl=note.grip(-1,q).add(V(.022,-.034,-.012)); hr=note.grip(1,q)} const hr1=hr.clone();
    if(b>=5.4){ const k=ss(b,5.4,5.7); hr=np.clone().add(V(-.02,.075,0)).lerp(hr1,1-k); const flapP=M.clone().add(V(-.17,.02,.1)); hl.lerp(flapP,k); 
      const ins=M.clone().add(V(-.02,.05-.05*Math.sin(Math.PI*seg(b,5.95,6.3)),0)); if(b>5.95)hr=ins; const top=M.clone().add(V(-.085,.012,.03)); hr.lerp(M.clone().add(V(-.12,.13,.02)),outH*(1-ss(b,6.6,6.75))); if(b>6.6)hr=M.clone().add(V(-.12,.13,.02)).lerp(top,ss(b,6.6,6.98)); if(b>7)hr=top.clone().add(V(0,Math.abs(Math.sin((b-7)*Math.PI))*(b<7.5?.05:.05),0)); hl.lerp(M.clone().add(V(-.2,-.06,.09)),ss(b,6.5,6.9)) }
    ikArm(kid,'L',hl,{pole:[-.5,-.8,-.6]}); ikArm(kid,'R',hr,b>6.6?{pole:[-.5,-.5,.6],hand:[.75*ss(b,6.6,6.9),0,0]}:{pole:[-.5,-.8,.6]});
    bag.set(kf(b,[[0,.92],[6.35,.92],[6.95,0]])); const inB=ss(b,5.95,6.25); bag.seam(inB*(.62+.16*Math.sin((b-6)*Math.PI)),1-ss(b,6.4,6.95)*.9);
    // 光：胸口 -> 纸条 -> 包里
    const gv=(b>=2&&b<5?.16:1)*kf(b,[[0,.6],[5,.7],[5.4,.8],[6.1,.6],[8,.66]]); kid.setGlow(gv); if(b>5.35&&b<6.25){const k=ss(b,5.35,6.15);flyLight(s.spark,[ch,ch.clone().lerp(np,.5).add(V(0,.05,.05)),np.clone().add(V(-.02,.02,.03)),M.clone().add(V(0,.05,.02)),M.clone().add(V(0,-.08,0))],k,.34)}else s.spark.hide();
    kid.face({blink:Math.max(pulse(b,1.9,.12),pulse(b,4,.12),pulse(b,6.55,.14),b>7.3?pulse(b,7.6,.18):0),lookX:c1?.35*ss(b,.7,1)*(1-ss(b,1.45,1.8)):0,lookY:c1?0:b<6.9?-.35:.05,brow:c1?.1:lerp(.25,.7,ss(b,6,6.6)),smile:c1?.1:lerp(.35,.95,ss(b,6.4,7)),mouth:c1?.08:b>6.8?.18*ss(b,6.8,7.1):.05});
    s.dust?.update?.(t); s.look.exposure=1.18;
    if(c1){ const k=b/2; cam(ctx.camera,[1.0-.05*k,.62,1.95-.1*k],[-.42+.1*k,.66,-.05],34); handheld(ctx.camera,t,.008,3) }
    else if(b<5){ const k=(b-2)/3; cam(ctx.camera,[X+.15+.02*k,1.17-.02*k,.40-.03*k],[X+.335,.835,.045],21.5,-.33); handheld(ctx.camera,t,.005,6); s.look.exposure=1.2 }
    else { const k=ss(b,5,8); cam(ctx.camera,[.86-.06*k,.98-.02*k,.98-.08*k],[-.17+.05*k,.80,0],34); handheld(ctx.camera,t,.007,9) }
  }}};
