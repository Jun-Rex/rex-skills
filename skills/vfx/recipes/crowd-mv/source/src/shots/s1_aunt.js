// 阿姨：别人还没睡，她已经起来和面。一下一下压在拍上（0、1、2、3），中间抹把汗，最后揉揉腰。
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {V,mat,mesh,cam,handheld,kf,ss,seg,rng,lerp,smooth,outCubic,noise1,hash} from '../util.js';
import {addLights,practical,spot} from '../look.js';
import {makeHero} from '../chars.js';
import * as M from '../motion.js';
import {makeStall,makeOldBlock,makeBike} from '../city.js';
import {makeSteam} from '../fx.js';

export const shots={ s1_aunt:{ mb:1,
  cues:[{b:0,what:'阿姨压面第一下',sfx:'thud'},{b:1,what:'压面第二下',sfx:'thud'},{b:2,what:'压面第三下',sfx:'thud'},{b:2.5,what:'抬胳膊抹汗',sfx:'cloth'},{b:3,what:'压面第四下，另一只手扶腰',sfx:'thud'}],
  build(ctx){ const S=ctx.scene; const stall=makeStall({time:'night'}); S.add(stall.group);stall.group.traverse(o=>{if(o.isLight)o.intensity*=.5}); const A=stall.anchors||stall.a; const g3=o=>o&&o.isObject3D?o.getWorldPosition(V(0,0,0)):o.clone(); S.updateMatrixWorld(true);
    const B=g3(A.board),st0=g3(A.steam),lp=g3(A.lamp);
    const crate=mesh(new RoundedBoxGeometry(.7,.27,.5,2,.01),mat(0x3f6f8f,{roughness:.6}),B.x-.1,.135,B.z-.52);S.add(crate);
    const L=addLights(S,'night_out',{target:[B.x,1,B.z],size:3,key:.75,hemi:.9});
    const C=makeHero('aunt'); S.add(C.root); C.apron&&C.apron(true);
    const dm=new THREE.MeshStandardMaterial({color:0xf3e8d2,roughness:.8}); const dough=mesh(new THREE.SphereGeometry(.15,40,28),dm); S.add(dough);
    // 案板上的面粉、小面团、擀面杖
    const fl=new THREE.MeshStandardMaterial({color:0xf5efe2,roughness:1});const r=rng(12);for(let i=0;i<14;i++){const q=mesh(new THREE.SphereGeometry(.012+r()*.03,12,8),fl,B.x+(r()-.5)*.7,B.y+.001,B.z+(r()-.4)*.34,false);q.scale.y=.12;S.add(q)}
    const warm=practical(S,[lp.x,lp.y-.12,lp.z+.05],0xffcf9a,2.1,5); const face=spot(S,[B.x-.5,B.y+1.0,B.z+1.6],[B.x,B.y+.35,B.z-.3],0xffc88c,2.6,.55,.9,5); const rim=spot(S,[B.x-1.6,2.6,B.z-1.6],[B.x,1.2,B.z-.3],0x86a8e6,16,.6,.8,7);
    const steams=[makeSteam(S,{pos:[st0.x,st0.y,st0.z],size:.55,n:14,seed:4,color:0xffe2bd}),makeSteam(S,{pos:[B.x-.64,B.y+.17,B.z-.08],size:.42,n:16,seed:9,color:0xffdcae,op:.26})];
    for(const [x,z,ry,sd] of [[11.5,-11,-.75,3],[24,-9,-1.1,8]]){const bl=makeOldBlock({w:14,floors:7,seed:sd,lit:.12,time:'night',warm:.4});bl.group.position.set(x,0,z);bl.group.rotation.y=ry;S.add(bl.group)}
    S.add(mesh(new THREE.PlaneGeometry(90,60).rotateX(-Math.PI/2),mat(0x4a5058,{roughness:.8}),20,-.006,-8)); const kb=mesh(new THREE.BoxGeometry(.16,.12,30),mat(0x8b8f92),5.6,.06,-9);kb.rotation.y=-.75;S.add(kb);
    for(let i=0;i<6;i++){const k=makeBike([0xe2b02a,0x3f8fc4,0xe2b02a][i%3]),q=k.group||k;q.position.set(5.6+i*.62,0,-5.6+i*.5);q.rotation.y=.35+hash(i,3)*.25;S.add(q)}
    practical(S,[6.6,3.6,-5.4],0xffb878,9,9);
    return {look:{...L.look,warm:-.3,vig:.55,bloom:.32,exposure:.86,sat:.86},C,B,dough,warm,steams}; },
  update(st,b,ctx){ const {C,B,dough}=st,t=b*ctx.spb;
    // 压：整拍最低、最狠，之后回弹抬起
    const f=b-Math.floor(b); const press=f<.22?1-.12*(f/.22):(f<.62?lerp(.88,0,smooth((f-.22)/.4)):Math.pow(smooth((f-.62)/.38),1.6)); const pr=press; // 0 抬 1 压
    const wipe=ss(b,2.18,2.45)*(1-ss(b,2.72,2.98)); const waist=ss(b,2.85,3.12); const lean=pr*(1-.55*wipe);
    M.setPose(C,{y:.985-.035*lean,off:[0,-.03+.045*lean],hips:[.10+.10*lean,0,0],spine:[.12+.16*lean-.20*ss(b,3.35,3.9),0,-.05*waist],chest:[.08+.09*lean-.10*wipe-.16*ss(b,3.35,3.9),.10*wipe,0],neck:[.05,0,0],head:[.10+.02*lean-.18*wipe-.10*ss(b,3.35,3.9),.05,.06*wipe],
      hipL:[-.10-.05*lean,0,.06],hipR:[-.10-.05*lean,0,-.06],knL:[.10+.08*lean,0,0],knR:[.10+.08*lean,0,0],anL:[-.05,0,0],anR:[-.05,0,0]});
    C.root.position.set(B.x-.10,.27,B.z-.47); C.root.updateWorldMatrix(true,true);
    // 面团：压扁、摊开、往前推一点
    const sq=pr; dough.position.set(B.x-.10,B.y+lerp(.098,.066,sq),B.z-.03+.03*sq); dough.scale.set(lerp(1,1.22,sq),lerp(.68,.45,sq),lerp(.95,1.16,sq)); dough.rotation.y=Math.floor(b+.38)*.7;
    const X0=B.x-.10; const top=B.y+lerp(.212,.137,sq)+.008*(1-sq); const w=(x,y,z)=>V(X0+x,y,B.z+z);
    M.ikArm(C,'R',w(-.055,top,-.05+.05*sq),{pole:[-1,-.1,-.5],hand:[-.75,0,0]});
    const hp=C.j.head.getWorldPosition(V(0,0,0)); const R=C.dim.headR; const sw=ss(b,2.4,2.75); const brow=V(hp.x+lerp(-.03,.10,sw),hp.y+R*1.05,hp.z+R*1.02+.055); const kneadL=w(.055,top,-.05+.05*sq); const hip=C.j.hips.getWorldPosition(V(0,0,0)).add(V(C.dim.shoulderW*.62+.03,.07+.012*Math.sin(b*6.283*1.5)*waist,-.10));
    const tgt=kneadL.clone().lerp(brow,wipe).lerp(hip,waist); if(waist>0&&waist<1)tgt.add(V(.14*Math.sin(Math.PI*waist),0,.02));
    M.ikArm(C,'L',tgt,{pole:[1,wipe>.3?.2:-.1,waist>.5?-.6:-.3],hand:[lerp(lerp(-.75,.1,wipe),.3,waist),0,0]});
    const bl=Math.max(wipe*.95, .9*ss(b,3.4,3.6)*(1-ss(b,3.8,3.95)*.6)); C.face({blink:bl,lookX:.1,lookY:-.45+.3*waist,brow:-.25-.25*wipe-.2*waist,smile:-.08,mouth:.12*pr*(1-wipe)+.28*ss(b,3.3,3.55)});
    C.setGlow(.17+.03*pr+.018*noise1(t*7,5)); st.warm.intensity=2.1*(1+.05*noise1(t*9,8)); st.steams.forEach(s=>s.update(t+5,.9));
    const k=b/4; cam(ctx.camera,[X0-.92+.07*k,B.y+.50,B.z+1.12-.07*k],[X0+.15,B.y+.385,B.z-.36],38.5); handheld(ctx.camera,t,.007,6); }
}};
