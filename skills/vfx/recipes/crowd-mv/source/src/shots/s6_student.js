import * as THREE from 'three';
import {clamp,lerp,seg,ss,outBack,outCubic,inCubic,kf,cam,handheld,mat,mesh,V,rng} from '../util.js';
import {addLights,practical} from '../look.js'; import {makeHero,makeExtra} from '../chars.js'; import * as M from '../motion.js';
import {makeSky,makeTrack,makeTree} from '../city.js'; import {makeDust,glowSprite} from '../fx.js';
import {rb,cyl,ball,G,plant,mug,at} from './_s6.js';
const DY=.76, TX=60;
export const shots={ s6_student:{ mb:b=>b<1?3:4,
  cues:[{b:0,what:'切：大学生伸手合书',sfx:'paper',cut:true},{b:.5,what:'书合上',sfx:'thud'},{b:1,what:'切：他在操场跑起来，左脚落地',sfx:'step',cut:true}],
  build(ctx){ const s=ctx.scene, L=addLights(s,'morning',{target:[0,.9,.2],size:4,dir:[-5,4,3],hemi:.8}); makeSky(s,{time:'morning',sunDir:[-5,1.6,-7]});
    // A：白天的图书馆一角
    const A=G(); s.add(A); const wood=0x9c6b42;
    A.add(rb(12,.1,10,.02,0xa9805a,0,-.05,-1,false),rb(12,4,.1,.01,0xeadcc4,0,2,-4.6,false));
    A.add(rb(3.2,.05,.95,.02,0xb9824f,0,DY-.025,.62),rb(3,.12,.06,.02,wood,0,DY-.12,.2),rb(.08,DY-.05,.8,.02,wood,-1.4,(DY-.05)/2,.62),rb(.08,DY-.05,.8,.02,wood,1.4,(DY-.05)/2,.62));
    const pal=[0x8c4a3c,0x3f6272,0xd8c39a,0x5d7a56,0xc88b3f,0x47506b,0xa9584b,0xe3d5b8];
    const shelf=(x,z,sd)=>{const g=G(rb(2.3,3,.4,.02,wood,0,1.5,0)),q=rng(sd);for(let k=0;k<6;k++){g.add(rb(2.16,.4,.04,.005,0x5b3b23,0,.32+k*.47,.19,false));let xx=-1.06;while(xx<1){const w=.028+q()*.045,h=.24+q()*.12;const bk=rb(w,h,.2,.006,pal[q()*8|0],xx+w/2,.13+k*.47+h/2,.17,false);bk.rotation.z=q()>.9?.12:0;g.add(bk);xx+=w+.004+(q()>.93?.12:0)}}return at(g,x,0,z)};
    A.add(shelf(-1.55,-2.4,1),shelf(.95,-2.4,2),shelf(3.45,-2.4,3));
    const pile=(x,z,n,sd)=>{const g=G(),q=rng(sd);let y=DY;for(let i=0;i<n;i++){const h=.028+q()*.03;const bk=rb(.19+q()*.05,h,.26+q()*.03,.008,pal[(i+sd)%8],0,y+h/2,0);bk.rotation.y=(q()-.5)*.35;g.add(bk);y+=h}g.position.set(x,0,z);return g};
    A.add(pile(.62,.55,4,3),pile(-.72,.5,3,6),at(mug(0xe0a04f),.4,DY,.88,.4));
    // 绿罩台灯
    const lamp=G(cyl(.07,.08,.02,0xb48a3c,0,.01,0),cyl(.012,.012,.34,0xb48a3c,0,.18,0)); const sh=mesh(new THREE.CapsuleGeometry(.06,.18,8,16),mat(0x2f6b52,{roughness:.35}),0,.37,.02);sh.rotation.z=Math.PI/2;lamp.add(sh); A.add(at(lamp,-1.0,DY,.65,.3));
    // 椅背
    A.add(rb(.44,.05,.42,.02,wood,0,.44,-.04),rb(.42,.09,.04,.02,wood,0,.98,-.27),rb(.42,.07,.04,.02,wood,0,.8,-.27),rb(.04,1,.04,.015,wood,-.2,.5,-.27),rb(.04,1,.04,.015,wood,.2,.5,-.27));
    // 书：两半绕书脊转，书脊沿 Z
    const half=sg=>{const h=G(rb(.2,.008,.27,.003,0xc75b3f,sg*.1,.004,0),rb(.185,.024,.25,.004,0xf4ead6,sg*.095,.02,0));for(let i=0;i<6;i++)h.add(mesh(new THREE.PlaneGeometry(.13,.007),mat(0x9a8f7c),sg*.095,.0325,-.09+i*.035,false).rotateX(-Math.PI/2));return h}; const bL=half(1),bR=half(-1),bk=G(bL,bR); bk.position.set(0,DY+.002,.52); A.add(bk);
    const u=makeHero('student'); s.add(u.root); u.bag&&u.bag(false);
    const dust=makeDust(s,{box:[4,2.4,3],n:70,seed:7,size:.012});
    // B：操场
    const B=G(); s.add(B); B.position.set(TX,0,0); const tr=makeTrack({time:'morning'}); B.add(tr.group);
    const ex=[['nurse',5,-2.4,7,.95],['office',9,2.5,11.5,.9],['elder',4,3.8,3.6,.7]].map(([k,sd,x,z,sp])=>{const e=makeExtra(k,sd);B.add(e.root);e.setGlow&&e.setGlow(.8);return {e,x,z,sp}});
    return {look:{...L.look,exposure:1,bloom:.42},L,A,B,u,bL,bR,bk,dust,ex,tr}},
  update(st,b,ctx){ const t=b*ctx.spb,C=st.u,on=b>=1; st.A.visible=!on; st.B.visible=on; st.ex.forEach(o=>o.e.root.visible=on);
    if(!on){ st.L.setTarget(0,.9,.2);
      const k=b<.5?Math.pow(clamp((b+.12)/.62),1.6):1, up=outBack(seg(b,.5,.85),1.3); 
      M.setPose(C,M.addPose(M.P(C,'sitChair'),{spine:[.12-.08*up,0,0],chest:[.1-.12*up,.05,0],head:[.0-.1*up,.05+.12*up,0]},1));
      C.root.rotation.set(0,0,0);C.root.position.set(0,0,0);C.root.updateMatrixWorld(true);const h=C.j.hips.getWorldPosition(V(0,0,0));C.root.position.set(-h.x,.57-h.y,-.06-h.z);C.root.updateMatrixWorld(true);
      const a=k*Math.PI; st.bL.rotation.z=a; st.bL.position.y=.034*Math.sin(a/2)*1.6*.62; st.bR.rotation.z=0; st.bk.position.y=DY+.002; 
      const e=V(Math.cos(a)*.17,DY+.03+Math.sin(a)*.19+(k>=1?.03:0),.5); M.ikArm(C,'L',V(e.x+.02,e.y+.035,e.z-.02),{pole:[1,-.3,-.3],hand:[.7,0,lerp(0,.5,Math.sin(a))]}); M.ikArm(C,'R',V(-.27,DY+.05,.46),{pole:[-1,-.2,-.3],hand:[.8,0,0]});
      C.face({smile:lerp(.1,.9,up),brow:lerp(0,.6,up),lookX:.2*up,lookY:lerp(-.8,.1,up),blink:clamp(1-Math.abs(b-.52)/.12)}); C.setGlow(.85);
      st.dust.update(t); cam(ctx.camera,[.62-.04*b,1.3,1.95-.1*b],[.0,.99,.2],36); handheld(ctx.camera,t,.008,5);
    } else { const rb0=(b-1)*Math.max(1,Math.round(ctx.cutSec(1,2)*184/60)), sl=M.runStep?M.runStep(C):1.15, z=8+rb0*sl; C.root.position.set(TX,0,z); C.root.rotation.set(0,0,0); M.run(C,rb0,{style:'student',power:.75}); C.root.position.x=TX; C.root.position.z=z; C.face({smile:.9,brow:.5,lookX:.1,lookY:.1,blink:0,mouth:.45}); C.setGlow(1.05);
      st.ex.forEach(({e,x,z:z0,sp},i)=>{const bt=rb0*.92+i*.37,st2=M.runStep?M.runStep(e)*sp:1;e.root.position.set(x,0,z0-8+8+bt*st2);M.run(e,bt,{stepLen:st2,power:.45});e.root.position.x=x;e.root.position.z=z0+bt*st2;e.face&&e.face({smile:.6})});
      st.L.setTarget(TX,1,z); st.dust.update(t);
      cam(ctx.camera,[TX+1.75,.95,z+3.1-.25*rb0],[TX-.12,.99,z+.1],37); handheld(ctx.camera,t,.02,6);
    } }}};
