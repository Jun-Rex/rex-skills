// 女生：出租屋地上，满地简历，又一封拒信。第 2 拍轻轻合上笔记本，肩膀落下去。
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {V,mat,mesh,canvasTex,cam,handheld,kf,ss,seg,rng,lerp,smooth,outCubic,noise1,FONT} from '../util.js';
import {addLights,practical,spot} from '../look.js';
import {makeHero} from '../chars.js';
import * as M from '../motion.js';
import {makeRental} from '../rooms.js';
import {makeDust} from '../fx.js';

function rejectUI(g,w,h){
  g.fillStyle='#dfe8f4';g.fillRect(0,0,w,h); g.fillStyle='#c3d0e2';g.fillRect(0,0,w,h*.085);
  g.fillStyle='#9fb0c8';[0,1,2].forEach(i=>{g.beginPath();g.arc(w*.03+i*w*.028,h*.043,w*.008,0,7);g.fill()});
  g.fillStyle='#cfdaea';g.fillRect(0,h*.085,w*.2,h); g.fillStyle='#b4c3d8';for(let i=0;i<6;i++){g.fillRect(w*.03,h*(.16+i*.12),w*(.13-.03*(i%2)),h*.032)}
  g.fillStyle='#fff';g.beginPath();g.roundRect(w*.235,h*.13,w*.73,h*.81,w*.014);g.fill();
  g.fillStyle='#26364f';g.font=`700 ${h*.30}px ${FONT}`;g.textAlign='left';g.textBaseline='middle';g.fillText(WORDS.reject,w*.268,h*.33);
  g.fillStyle='#b9c4d4';[.64,.58,.62,.4].forEach((k,i)=>{g.beginPath();g.roundRect(w*.28,h*(.565+i*.085),w*k,h*.036,h*.018);g.fill()});
}
function laptop(){ // 用的人在 -Z 侧
  const g=new THREE.Group(),body=mat(0x8d95a3,{roughness:.42,metalness:.35}),dark=mat(0x2a2f3a,{roughness:.6});
  g.add(mesh(new RoundedBoxGeometry(.36,.018,.25,3,.008),body,0,.009,0));
  const kb=mesh(new RoundedBoxGeometry(.31,.004,.105,2,.002),dark,0,.0195,.035);g.add(kb);
  const tp=mesh(new RoundedBoxGeometry(.11,.003,.065,2,.0015),mat(0x7b8391,{roughness:.4}),0,.0192,-.07);g.add(tp);
  const lid=new THREE.Group();lid.position.set(0,.022,.122);g.add(lid);
  lid.add(mesh(new RoundedBoxGeometry(.36,.245,.012,3,.006),body,0,.1225,.006));
  lid.add(mesh(new RoundedBoxGeometry(.348,.232,.004,2,.002),dark,0,.1225,-.0005));
  const sm=new THREE.MeshBasicMaterial({map:canvasTex(1024,672,rejectUI),color:0xffffff});
  const sc=new THREE.Mesh(new THREE.PlaneGeometry(.33,.216),sm);sc.rotation.y=Math.PI;sc.position.set(0,.123,-.0035);lid.add(sc);
  const tip=new THREE.Object3D();tip.position.set(0,.246,.004);lid.add(tip);
  return {g,lid,sm,tip,set(a){lid.rotation.x=lerp(-Math.PI/2+.012,.34,a)}}; // a 1开 0合
}
function resumeTex(seed){return canvasTex(256,362,(g,w,h)=>{const r=rng(seed);g.fillStyle='#eef1f5';g.fillRect(0,0,w,h);g.fillStyle='#4b5d7a';g.font=`700 26px ${FONT}`;g.textBaseline='top';g.fillText('个人简历',20,20);g.fillStyle='#4b5d7a';g.fillRect(20,56,150,3);
  g.fillStyle='#b8c3d3';g.fillRect(w-76,20,56,72);g.fillStyle='#8b99ae';g.beginPath();g.arc(w-48,46,13,0,7);g.fill();g.beginPath();g.arc(w-48,92,22,Math.PI,0);g.fill();
  let y=78;for(let s=0;s<4;s++){g.fillStyle='#7d8da6';g.fillRect(20,y,60,9);y+=18;const n=2+Math.floor(r()*2);for(let i=0;i<n;i++){g.fillStyle='#c4ccd8';g.fillRect(20,y,(s===0?120:150+r()*64),6);y+=13}y+=9}})}

export const shots={ s1_girl:{ mb:1,
  cues:[{b:0,what:'女生盯着屏幕上「很遗憾」',sfx:'click'},{b:1.4,what:'手搭上笔记本屏幕',sfx:'cloth'},{b:2,what:'笔记本轻轻合上（切正面）',sfx:'clunk',cut:true},{b:3,what:'肩膀落下，一口气叹出来',sfx:'breath'}],
  build(ctx){ const S=ctx.scene; const room=makeRental(); S.add(room.group); const F=(room.a&&room.a.floor?room.a.floor:V(0,0,0)).clone();
    room.setLamp&&room.setLamp(.32);
    const L=addLights(S,'night_in',{target:[F.x,.5,F.z+.3],size:2.6,dir:[-3,3.4,1.6],key:.95,hemi:.9});
    const G=new THREE.Group();G.position.copy(F);S.add(G);
    const C=makeHero('girl'); G.add(C.root); C.bag&&C.bag(false);
    // 当小桌用的纸箱
    const box=mesh(new RoundedBoxGeometry(.5,.24,.36,3,.012),mat(0xa8835c,{roughness:.9}),.0,.12,.60);box.rotation.y=.06;G.add(box);
    const tape=mesh(new RoundedBoxGeometry(.055,.246,.364,2,.008),mat(0xc9ad84,{roughness:.5}),.0,.12,.60);tape.rotation.y=.06;G.add(tape);
    const lap=laptop();lap.g.position.set(.02,.243,.565);lap.g.rotation.y=.5;G.add(lap.g);
    // 简历：身边、镜头前都有
    const tex=[1,2,3,4].map(resumeTex),pm=tex.map(t=>new THREE.MeshStandardMaterial({map:t,roughness:.85,side:THREE.DoubleSide})); const r=rng(77);
    const pg=new THREE.PlaneGeometry(.21,.297,8,8);pg.rotateX(-Math.PI/2);{const p=pg.attributes.position;for(let i=0;i<p.count;i++){const x=p.getX(i),z=p.getZ(i);p.setY(i,.012*Math.pow(Math.abs(x+z*.6)/.25,2)+.004)}pg.computeVertexNormals()}
    for(let i=0;i<30;i++){const a=r()*6.28,d=.62+r()*1.25;let x=Math.cos(a)*d,z=.35+Math.sin(a)*d*.95;if(Math.abs(x)<.34&&z>-.2&&z<.95)x+=x>0?.42:-.42;const m=mesh(pg,pm[i%4],x,.003+i*.0014,z);m.rotation.y=(r()-.5)*2.6+Math.PI;G.add(m)}
    // 半瓶水、手机
    G.add(mesh(new THREE.CylinderGeometry(.032,.034,.17,20),mat(0x9fc0d8,{roughness:.15,transparent:true,opacity:.55}),-.47,.085,.42));G.add(mesh(new THREE.CylinderGeometry(.016,.016,.02,16),mat(0x3f6fa8),-.47,.18,.42));
    const scr=spot(S,[F.x,.45,F.z+.62],[F.x,.92,F.z],0xa9c8ff,5,1.05,.8,3.2); const scr2=practical(S,[F.x,.42,F.z+.42],0x9fc0ff,.5,1.6);
    const rim=spot(S,[F.x-1.5,2.1,F.z-1.1],[F.x,.7,F.z],0x86a6dc,9,.6,.8,6);
    const lamp=practical(S,[F.x+1.4,1.7,F.z-1.0],0xffb877,1.1,4);
    const fill=spot(S,[F.x+.8,1.15,F.z+2.4],[F.x,.8,F.z],0xc3d2ee,3.2,.5,.9,6);
    let dust=null;try{dust=makeDust(S,{box:[2.4,1.6,2.0],n:60,seed:5,size:.008})}catch(e){}
    return {look:{...L.look,vig:.42,bloom:.4,exposure:1.2},C,G,F,lap,scr,scr2,fill,dust,room}; },
  update(st,b,ctx){ const {C,lap,F}=st,t=b*ctx.spb;
    // 开合：1.35 起，2 拍整合上
    const open=1-smooth(Math.pow(seg(b,1.3,2),1.25)); lap.set(open);
    const lum=Math.pow(open,.7); lap.sm.color.setScalar(.12+.66*lum); if(open<.02)lap.sm.color.setScalar(0);
    const shd=1-.62*ss(b,.95,1.35); st.scr.intensity=.95*lum*shd; st.scr2.intensity=.10*lum*shd; st.fill.intensity=lerp(2.2,6,ss(b,1.7,2.3));
    // 身体：先绷着 → 吸一小口 → 整个落下去
    const inh=kf(b,[[0,0],[1.7,.1],[2.35,1],[3.05,-1],[4,-1.12]]); const drop=ss(b,2.3,3.1);
    const rch=ss(b,.95,1.35)*(1-ss(b,1.75,2.15));
    const p={y:.13,off:[0,0],hips:[-.1+.10*rch,0,0],spine:[.2+.14*rch+.06*drop,0,0],chest:[.16-.05*inh+.07*drop,0,0],neck:[.12+.08*drop,0,0],head:[.06-.10*ss(b,1.9,2.4)+.05*drop+.03*Math.sin(b*1.4),-.22*(1-ss(b,1.9,2.4)),.03+.05*drop],
      shL:[-.35,0,.16],elL:[-.7,0,0],shR:[-.35,0,-.16],elR:[-.7,0,0],hipL:[-1.45,.75,.35],knL:[2.1,0,0],hipR:[-1.45,-.75,-.35],knR:[2.1,0,0]};
    M.setPose(C,p); C.root.updateWorldMatrix(true,true);
    const w=(x,y,z)=>V(F.x+x,F.y+y,F.z+z);
    // 盘腿
    M.ikLeg(C,'L',w(-.13,.075,.30),{pole:[1,.25,.55],foot:.5}); M.ikLeg(C,'R',w(.12,.07,.21),{pole:[-1,.25,.55],foot:.5});
    // 肩膀随呼吸提、落
    const up=.016*inh; C.j.shL.position.y+=0; 
    if(st.shY===undefined){st.shY=[C.j.shL.position.y,C.j.shR.position.y]} C.j.shL.position.y=st.shY[0]+up-.012*drop; C.j.shR.position.y=st.shY[1]+up-.012*drop;
    C.root.updateWorldMatrix(true,true); lap.g.updateWorldMatrix(true,true);
    // 左手搭在膝上；右手从触控板 → 屏幕上沿 → 按着合上 → 停在盖子上
    M.ikArm(C,'L',w(.24,.215+.004*inh,.24),{pole:[.35,-1,-.45],hand:[.25,0,0]});
    const pad=lap.g.localToWorld(V(-.09,.05,-.10)), tip=lap.lid.localToWorld(V(lerp(.02,.11,open),lerp(.13,.255,Math.pow(open,.5)),lerp(-.03,-.012,open)).setZ(lerp(.0,.0,open)-.03*(1-open))); const k=ss(b,.95,1.4); const h=pad.clone().lerp(tip,k); h.y+=.07*Math.sin(Math.PI*k)*(1-k*.4)+.012+.022*(1-open);
    M.ikArm(C,'R',h,{pole:[-.75,-.55,-.35],hand:[lerp(-.1,lerp(-.3,-.1,open),k),0,0]});
    M.breathe&&0;
    const bl=Math.max(b>.55&&b<.75?1-Math.abs(b-.65)/.1:0, ss(b,2.55,2.95)*.60*(1-ss(b,3.5,3.8)*.25));
    C.face({blink:bl,lookX:b<2?.15*Math.sin(b*3.1):0,lookY:b<2?-.25:-.7,brow:-.35-.35*drop,smile:-.35-.4*drop,mouth:.0+.32*ss(b,2.45,2.75)*(1-ss(b,3.1,3.6))});
    C.setGlow(.24-.09*drop+.018*noise1(t*7,3));
    st.dust&&st.dust.update(t);
    if(b<2){ const k=b/2; cam(ctx.camera,[F.x-.92+.05*k,F.y+.84-.02*k,F.z+.27+.03*k],[F.x+.12,F.y+.61,F.z+.36],39); }
    else { const k=(b-2)/2; cam(ctx.camera,[F.x+.58-.03*k,F.y+.70+.02*k,F.z+1.98-.13*outCubic(k)],[F.x+.04,F.y+.56-.015*k,F.z+.15],31); }
    handheld(ctx.camera,t,.006,2); }
}};
