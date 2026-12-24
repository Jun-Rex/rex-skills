import * as THREE from 'three';
import {clamp,lerp,seg,ss,outBack,outCubic,kf,cam,handheld,mat,mesh,V,rng} from '../util.js';
import {addLights,practical} from '../look.js'; import {makeHero,makeExtra} from '../chars.js'; import * as M from '../motion.js';
import {makeSkyline,makeSky,makeTower} from '../city.js'; import {glowSprite,makeDust} from '../fx.js';
import {rb,cyl,ball,G,plant,monitor,mug,at} from './_s6.js';
const DY=.74, C0=[-.17,.16], R=.47; // 桌面高，擦桌弧线圆心和半径
const A0=.78,A1=-.62; const arc=(k,r=R)=>{const a=lerp(A0,A1,k);return V(C0[0]+Math.sin(a)*r,DY,C0[1]+Math.cos(a)*r)};
export const shots={ s6_girl:{ mb:3,
  cues:[{b:0,what:'切：女生在小公司擦桌子',sfx:'cloth',cut:true},{b:1,what:'一把擦到头，停，抬头笑',sfx:'sparkle'}],
  build(ctx){ const s=ctx.scene, L=addLights(s,'morning',{target:[-.2,.9,.2],size:3.2,dir:[-5,4.2,2.2],key:1.15,hemi:.85});
    const wall=0xf1e6d4,wood=0xc99b6a,white=0xf5efe6;
    // 屋子
    s.add(rb(9,.1,9,.02,0xb98f68,0,-.05,-.5,false));
    s.add(rb(6,3.2,.1,.01,wall,1.2,1.6,-2.9,false));
    // 左墙大窗
    const W=G(); W.position.set(-1.75,0,0);
    W.add(rb(.12,.82,7,.02,wall,0,.41,-.2,false),rb(.12,.5,7,.02,wall,0,2.75,-.2,false),rb(.26,.04,6.9,.015,white,.06,.84,-.2,false));
    for(let i=0;i<6;i++)W.add(rb(.07,1.7,.07,.02,white,0,1.67,-3.2+i*1.15)); W.add(rb(.05,.045,6.6,.015,white,0,2.12,-.2)); s.add(W);
    [[-1.9,.8],[-.75,1.15],[1.1,.9]].forEach(([z,k],i)=>W.add(at(plant(i+4,1.7*k,[0xd9734f,0xe9e2d6,0x7f9a8c][i]),.09,.86,z)));
    try{const sk=makeSky(s,{time:'morning',sunDir:[-5,2.4,1.2]});}catch(e){}
    // 窗外街对面的楼
    const r=rng(5); for(let i=0;i<7;i++){const h=9+r()*14,b=rb(4,h,4.4,.1,[0xe6c9a4,0xd8b896,0xcfc3b4,0xe9d6bb][i%4],-15-r()*8,h/2-7,-17+i*5.4,false);s.add(b);
      const wm=new THREE.MeshStandardMaterial({color:0xfff0d0,emissive:0xffd9a0,emissiveIntensity:.35,roughness:.4});for(let f=0;f<h/1.6-1;f++)for(let c=0;c<3;c++)b.add(rb(.05,.85,.9,.02,(f*3+c+i)%4?mat(0x8fa3b4):wm,2.01,-h/2+1.2+f*1.6,-1.35+c*1.35,false))}
    // 她的桌
    const deskM=new THREE.MeshStandardMaterial({color:0xd9ab78,roughness:.8}); s.add(rb(1.7,.04,.8,.018,deskM,.05,DY-.02,.62));
    [[-.72,.3],[.82,.3],[-.72,.95],[.82,.95]].forEach(([x,z])=>s.add(cyl(.022,.018,DY-.04,0xf5efe6,x,(DY-.04)/2,z)));
    s.add(at(plant(9,1.2,0xe07a55),.8,DY,.3),at(mug(0x6f93b5),-.66,DY,.5,2.4));
    const lap=G(rb(.36,.016,.25,.006,0xb9bec6,0,.008,0),rb(.36,.24,.012,.006,0xb9bec6,0,.125,.13)); lap.children[1].rotation.x=.28; s.add(at(lap,.52,DY,.5,-.62));
    const wet=mesh(new THREE.RingGeometry(R-.1,R+.1,64,1,Math.PI/2-A0,A0-A1),new THREE.MeshStandardMaterial({color:0xf2cd9a,roughness:.38,metalness:0,emissive:0xffc27a,emissiveIntensity:.14,transparent:true,opacity:.7}),C0[0],DY+.0015,C0[1],false); wet.rotation.x=-Math.PI/2; wet.scale.y=-1; wet.material.side=THREE.DoubleSide; s.add(wet);
    // 抹布
    const cl=G(rb(.19,.022,.15,.011,0xf7f1e4),rb(.13,.02,.1,.01,0xf0a77a,.015,.018,.01)); cl.children[1].rotation.y=.35; s.add(cl);
    // 椅子
    s.add(rb(.46,.07,.44,.03,0x4f7a86,0,.43,-.02),rb(.42,.42,.06,.03,0x4f7a86,0,.86,-.28),cyl(.025,.025,.36,0x3b3d42,0,.22,-.02),rb(.5,.04,.08,.02,0x3b3d42,0,.05,-.02),rb(.08,.04,.5,.02,0x3b3d42,0,.05,-.02));
    // 后面：同事、书架、白板、饮水机
    const sh=G(rb(1.5,2,.32,.02,0xdcb98c,0,1,0)); for(let k=0;k<4;k++){sh.add(rb(1.4,.4,.06,.01,0x8a6a4a,0,.3+k*.47,.14,false));let x=-.64;const q=rng(k+30);while(x<.6){const w=.03+q()*.05,h=.22+q()*.13;sh.add(rb(w,h,.2,.006,[0xd9734f,0x5e8aa0,0xefe5d2,0x7f9a6c,0xe0b04f,0x54627a][q()*6|0],x+w/2,.12+k*.47+h/2,.12));x+=w+.004+(q()>.85?.1:0)}} s.add(at(sh,.1,0,-2.65));
    const wb=G(rb(1.5,.95,.04,.015,0xffffff,0,0,0)); const q=rng(8); for(let i=0;i<9;i++)wb.add(rb(.16,.14,.008,.003,[0xffd36b,0xf5a37c,0x9fc9b0,0xa9c4e0][i%4],-.55+(i%5)*.26,.22-(i/5|0)*.28+q()*.05,.026)); s.add(at(wb,1.9,1.6,-2.82));
    s.add(rb(1.8,.04,.7,.015,deskM,1.75,DY-.02,-1.35),at(monitor(0xe4d7bd,.5),1.55,DY,-1.2,Math.PI+.2),rb(1.6,.7,.04,.01,0xe9ddc9,1.75,.36,-1.05));
    const co=makeExtra('office',3); s.add(co.root); co.root.position.set(.3,0,-1.75); co.root.rotation.y=-1.15; 
    const g=makeHero('girl'); s.add(g.root); g.bag&&g.bag(false); g.setGlow(1);
    const spk=glowSprite(0xfff0c8,.3); s.add(spk);
    const lampG=G(rb(.9,.05,.16,.02,0xffffff,0,0,0,false)); lampG.children[0].material=new THREE.MeshStandardMaterial({color:0xffffff,emissive:0xffe6c0,emissiveIntensity:1.2}); s.add(at(lampG,.4,2.9,-1.2));
    practical(s,[1.5,1.7,2],0xffd9b0,3.2,6);
    const dust=makeDust(s,{box:[3,2,3],n:60,seed:4,size:.012});
    return {look:{...L.look,exposure:1,bloom:.4},L,g,co,cl,wet,spk,dust}},
  update(st,b,ctx){ const t=b*ctx.spb,g=st.g,C=g;
    const k=b<1?lerp(.1,1,Math.pow(clamp(b),.85)*.35+ss(b,0,1)*.65):1, up=outBack(seg(b,1,1.6),1.4);
    const base=M.P(C,'sitChair'); M.setPose(C,M.addPose(base,{spine:[.1-.09*up,lerp(.18,-.12,k)*(1-up*.6),0],chest:[.09-.09*up,lerp(.12,-.14,k)*(1-up),0],neck:[.04,0,0],head:[.1-.17*up,.1+.22*up,-.05*up]},1));
    C.root.position.set(0,0,0); C.root.updateMatrixWorld(true); const hy=C.j.hips.getWorldPosition(V(0,0,0)); C.root.position.set(-hy.x,.575-hy.y,-.04-hy.z); C.root.updateMatrixWorld(true);
    const p=arc(k-.06*up,R-.07*up); st.cl.position.set(p.x+.02,p.y+.012,p.z-.07); st.cl.rotation.y=lerp(.6,-.7,k); st.cl.scale.set(1+.12*Math.sin(k*9),1,1);
    M.ikArm(C,'R',V(p.x,p.y+.032,p.z),{pole:[-.8,-.1,-.5],hand:[.9,0,0]}); M.ikArm(C,'L',V(.25,DY+.03,.4),{pole:[1,-.2,-.4],hand:[.8,0,0]});
    st.wet.geometry.setDrawRange(0,Math.max(0,Math.round(64*seg(k,.0,1)))*6); st.wet.material.opacity=.65-.3*ss(b,1.2,2);
    C.face({smile:lerp(.7,1,up),brow:lerp(.5,.75,up),lookX:lerp(-.2+.0,.35,up),lookY:lerp(-.7,.1,up),blink:Math.max(0,1-Math.abs(b-1.12)/.12),mouth:.25*up}); C.setGlow(.85+.12*up);
    M.setPose(st.co,{...M.P(st.co,'stand'),head:[.05,.15*Math.sin(b),0],elR:[-1.7,0,0],shR:[-.35,0,-.1]}); st.co.face({smile:.7});
    const sp=arc(.93); st.spk.position.set(sp.x+.12,DY+.05,sp.z+.03); const sk=clamp(1-Math.abs(b-1.12)/.35); st.spk.scale.setScalar(.01+.34*sk); st.spk.material.opacity=sk;
    st.dust.update(t);
    cam(ctx.camera,[lerp(.72,.6,b/2),1.16,lerp(1.72,1.6,b/2)],[-.1,1.0,.12],37); handheld(ctx.camera,t,.008,3);
  }}};
