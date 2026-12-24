import * as THREE from 'three';
import {kf,seg,ss,outBack,outCubic,cam,handheld,mat,mesh,V,lerp,clamp,noise1,pulse} from '../util.js';
import {addLights,practical,spot} from '../look.js';
import {makeHero} from '../chars.js';
import * as M from '../motion.js';
import {makeSpark,flyLight,makeDust,makeShaft} from '../fx.js';
import {makeCarCabin} from '../rooms.js';
import {rbox,kidNote,dadBag} from './_s3c.js';
const wp=(o)=>o.getWorldPosition(new THREE.Vector3());
export const shots={ s3_read:{ mb:1,
  cues:[{b:0,what:'清晨车里，爸爸在包里翻东西',sfx:'cloth'},{b:1,what:'摸到纸条，停住',sfx:'paper'},{b:2,what:'切：展开纸条，光亮起来',sfx:'paper',cut:true},{b:4,what:'切：爸爸的脸，愣住',sfx:'none',cut:true},{b:5,what:'长出一口气，眉头松开',sfx:'breath'},{b:6,what:'纸条放进胸口，光亮了',sfx:'sparkle'},{b:7,what:'推开车门',sfx:'clunk'}],
  build(ctx){ const S=ctx.scene; const car=makeCarCabin({time:'predawn',reflect:.16}); S.add(car.group); const seat=car.a.seat.clone(),box=car.a.box.clone();
    const L=addLights(S,'dawn',{target:[seat.x*.5,1,seat.z+.2],size:2.4,dir:[5,2.2,5.2],key:1.15,hemi:1.55});
    const C=makeHero('dad'); S.add(C.root); const bag=dadBag(); bag.group.position.set(.0,.25,.13); bag.group.rotation.y=-Math.PI/2+.25; bag.group.scale.setScalar(.92); car.setLamp?.(.12); if(car.props?.charm)car.props.charm.visible=false; const door=ownDoor(car.group); S.add(door); S.add(bag.group);
    const note=kidNote(); S.add(note.group); const nl=practical(S,[0,1,0],0xffb45a,0,1.3); const fill=practical(S,[seat.x-.5,seat.y+.75,seat.z+.75],0xcfd8ee,.7,2.2);
    {const hz=new THREE.Mesh(new THREE.CylinderGeometry(6.2,6.2,16,40,1,true),new THREE.MeshBasicMaterial({color:0xe9b98f,transparent:true,opacity:.4,side:THREE.BackSide,depthWrite:false,fog:false}));hz.position.set(0,4,-1);hz.renderOrder=-1;S.add(hz);const hz2=new THREE.Mesh(new THREE.CylinderGeometry(3.4,3.4,12,40,1,true),new THREE.MeshBasicMaterial({color:0xf0c9a0,transparent:true,opacity:.16,side:THREE.BackSide,depthWrite:false,fog:false}));hz2.position.set(0,3,-1);S.add(hz2)} const flood=spot(S,[seat.x+2.0,seat.y+1.5,seat.z+1.3],[seat.x,seat.y+.55,seat.z+.05],0xffc880,0,.6,.8,6);
    const spark=makeSpark(S,{color:0xffb45a,size:.035,light:.25}); const dust=makeDust(S,{box:[1.3,.8,1.0],n:46,seed:11,size:.005,pos:[seat.x-.2,seat.y+.3,seat.z+.4]});
    return {look:{...L.look,vig:.4},L,C,car,seat,box,bag,note,door,nl,fill,flood,spark,dust} },
  update(st,b,ctx){ const {C,seat,box,bag,note}=st,t=b*ctx.spb; const w=(x,y,z)=>V(seat.x+x,seat.y+y,seat.z+z);
    const reach=1-ss(b,1.25,1.75), exh=ss(b,4.9,5.7), inh=ss(b,4.45,4.9)*(1-exh), put=ss(b,5.5,6), turn=ss(b,6.35,6.95), push=ss(b,6.72,7.05), out=ss(b,7,7.9);
    const base=M.P(C,'sitDrive'); const p={...base};
    p.spine=[-.06+.10*reach-.05*inh+.05*exh-.04*turn,-.1*reach+.12*turn+.12*out,.06*reach];p.chest=[.10+.05*reach-.07*inh+.05*exh-.12*put,-.16*reach+.14*turn+.12*out,.05*reach];p.neck=[.10,-.12*reach+.12*turn,0];p.head=[.10,-.1*reach,0];
    M.setPose(C,p); C.root.position.set(seat.x,0,seat.z);C.root.position.y=seat.y+.115-C.j.hips.position.y; C.root.position.x-=C.j.hips.position.x;C.root.position.z-=C.j.hips.position.z; C.root.updateWorldMatrix(true,true);
    const mouthB=wp(bag.mouth); const hold=w(-.0,.50,.36); // 纸条端在胸前
    let np=mouthB.clone().add(V(0,-.08,0)).lerp(mouthB.clone().add(V(.03,.1,.02)),ss(b,1.05,1.4)).lerp(hold,ss(b,1.35,1.95)); const pocket=C.j.chest.localToWorld(C.j.chest.worldToLocal(wp(C.glowPos)).add(V(.055,-.01,.012)));
    np.lerp(pocket,put); np.y+=.03*Math.sin(Math.PI*put);
    const ey=wp(C.j.head).add(V(0,.02,.05)); M.lookAt(C,b<4?mouthB.clone().lerp(np,ss(b,1.1,1.6)):np.clone().lerp(w(-.1,.62,1.2),ss(b,4.95,5.4)*(1-ss(b,5.5,5.7))*.6).lerp(w(.75,.64,1.8),turn),.72);
    M.breathe(C,t,.5);
    const open=ss(b,1.95,2.4)*(1-ss(b,5.35,5.7)); note.set(open*.97+.02); note.group.visible=b>1.0&&b<6.1; note.group.position.copy(np); note.group.rotation.set(lerp(-.62,-.15,put),Math.PI,.03*noise1(b*1.3,4)*(1-put),'YXZ'); note.group.scale.setScalar(1.25*(1-.45*ss(b,5.6,6))*(b<2?.95:1));
    const nv=kf(b,[[0,.3],[1.0,.6],[1.99,.6],[2.0,.02],[2.6,.06],[3.99,.065],[4,.3],[5.4,.26],[5.7,.1],[6,.1]]); note.glow(nv); st.nl.position.copy(np).add(V(0,.05,-.09)); st.nl.intensity=(b>1&&b<6.1?1:0)*nv*(b>=4?1.5*(1-.88*put):b>=2?.45:1.0)*ss(b,1,1.6);
    bag.set(.95); bag.seam((1-ss(b,1.1,1.6))*(.55+.2*Math.sin(b*Math.PI)),1);
    // 手
    const rum=V(Math.sin(b*7)*.03,Math.sin(b*11)*.02-.03,Math.cos(b*6)*.012); const e=lerp(.035,note.W/2*.98,open); const palmOff=V(0,-.045,-.028);
    const hr0=note.grip(1,1-open), hl0=note.grip(-1,1-open);
    let hr=b<1.05?mouthB.clone().add(rum.multiplyScalar(1-ss(b,.75,1))).add(V(0,.02,0)):np.clone().add(V(-.012,.115,-.02)).lerp(hr0,ss(b,1.45,1.95)); 
    let hl=w(.16,.30,.40).lerp(hl0,ss(b,1.4,1.95)); 
    const doorH=w(.44,.36,.42); hr.lerp(pocket.clone().add(V(-.055,-.035,.03)),ss(b,5.6,6)); hr.lerp(w(-.05,.33,.36),ss(b,6.08,6.6)); hl.lerp(w(.20,.32,.36),ss(b,5.4,5.8)).lerp(doorH.clone().add(V(.34*push+.1*out,0,.05*push)),turn);
    M.ikArm(C,'R',hr,{pole:[-.8,-.8,-.1]}); M.ikArm(C,'L',hl,{pole:[.8,-.8,-.1]});
    // 光：纸条 -> 胸口
    const g=kf(b,[[0,.16],[2,.13],[3.99,.14],[4,.32],[5.6,.34],[6.0,.36],[6.3,.72],[7,.78],[8,.82]]); C.setGlow(g); if(b>5.45&&b<6.15)flyLight(st.spark,[np.clone().add(V(0,.03,.03)),np.clone().lerp(wp(C.glowPos),.5).add(V(-.03,.05,.05)),wp(C.glowPos)],ss(b,5.45,6.05),.36);else st.spark.hide();
    C.face({blink:Math.max(pulse(b,.5,.12),pulse(b,4.62,.14),b>4.9?.5*Math.sin(Math.PI*seg(b,4.95,5.6)):0,pulse(b,6.3,.12)),lookX:b<1.2?-.5:b<6.3?0:.45*turn,lookY:b<4?-.45:lerp(-.45,-.1,ss(b,5,5.3)),brow:b<4?-.5:kf(b,[[4,-.55],[4.4,-.75],[4.95,-.7],[5.35,.3],[8,.4]]),smile:b<4?-.25:kf(b,[[4,-.1],[4.4,-.45],[4.9,-.4],[5.5,.1],[6.1,.42],[8,.5]]),mouth:b<4?0:kf(b,[[4,.16],[4.35,0],[4.95,0],[5.2,.3],[5.7,.04],[6,0]])});
    // 门和涌进来的光
    st.door.rotation.y=-(push*.55+out*.5); st.flood.intensity=11*push; st.look.exposure=lerp(1.12,1.14,push); st.look.bloom=lerp(.4,.42,push); st.dust?.update?.(t);
    const k1=b/2,k2=(b-2)/2,k3=ss(b,4,8);
    if(b<2){ cam(ctx.camera,[seat.x-.70+.05*k1,seat.y+.80,seat.z+.92-.05*k1],[seat.x-.13,seat.y+.52,seat.z+.12],50); handheld(ctx.camera,t,.006,3) }
    else if(b<4){ cam(ctx.camera,[seat.x-.07+.03*k2,seat.y+.86-.02*k2,seat.z+.12+.03*k2],[np.x,np.y+.005,np.z],32); handheld(ctx.camera,t,.004,6) }
    else { cam(ctx.camera,[seat.x-.58-.05*k3,seat.y+.80-.02*k3,seat.z+.86-.01*k3],[seat.x+.05+.08*turn,seat.y+.66,seat.z+.08],37); handheld(ctx.camera,t,.006,9) }
  }}};
// 驾驶位的门：把车壳那一块挖掉，换成自己这扇能开的
function ownDoor(car){ car.traverse(o=>{ if(!o.isMesh||!o.material?.isMeshStandardMaterial)return; const m=o.material.clone(); m.onBeforeCompile=s=>{ s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vWd;').replace('#include <project_vertex>','#include <project_vertex>\nvWd=(modelMatrix*vec4(transformed,1.)).xyz;'); s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 vWd;').replace('void main() {','void main() {\nif(vWd.x>.70&&vWd.x<.96&&vWd.y>.03&&vWd.y<.905&&vWd.z>-.33&&vWd.z<.92)discard;if(vWd.x>.78&&vWd.x<1.15&&vWd.y>.84&&vWd.y<1.05&&vWd.z>.55&&vWd.z<.9)discard;') }; m.customProgramCacheKey=()=>'cutdoor'; o.material=m });
  const g=new THREE.Group(); g.position.set(.82,0,.92); const out=mat(0x39506a,{roughness:.35}),inn=mat(0x4c463f),dk=mat(0x3a3632),mt=mat(0x9aa0a4,{roughness:.35,metalness:.6}); const A=(m,x,y,z)=>{g.add(mesh(m[0],m[1],x,y,z))};
  A([rbox(.05,.6,1.24,.02),out],.035,.52,-.62);A([rbox(.09,.62,1.22,.035),inn],-.03,.55,-.62);A([rbox(.09,.05,.5,.02),dk],-.085,.62,-.84);A([rbox(.05,.03,.12,.01),mt],-.08,.74,-.67);A([rbox(.1,.03,1.2,.012),dk],-.03,.87,-.62);A([rbox(.17,.12,.09,.04),out],.13,.93,-.2);
  const rod=(p,q,r,m)=>{const a=V(...p),b=V(...q);const o=mesh(new THREE.CylinderGeometry(r,r,a.distanceTo(b),10),m);o.position.copy(a).lerp(b,.5);o.quaternion.setFromUnitVectors(V(0,1,0),b.clone().sub(a).normalize());g.add(o)}; rod([-.05,.88,-.02],[-.165,1.39,-.52],.016,out);rod([-.165,1.39,-.52],[-.165,1.39,-1.3],.016,out);rod([-.165,1.39,-1.3],[-.03,.88,-1.23],.018,out); return g }
