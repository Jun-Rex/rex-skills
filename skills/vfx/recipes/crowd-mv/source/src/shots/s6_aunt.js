import * as THREE from 'three';
import {clamp,lerp,seg,ss,smooth,outBack,outCubic,kf,cam,handheld,mat,mesh,V,rng} from '../util.js';
import {addLights,practical} from '../look.js'; import {makeHero,makeExtra} from '../chars.js'; import * as M from '../motion.js';
import {makeSky,makeStreet,makeCart,makeTree} from '../city.js'; import {makeSteam,makeDust,glowSprite} from '../fx.js';
import {rb,cyl,ball,G,at} from './_s6.js';
export const shots={ s6_aunt:{ mb:2,
  cues:[{b:0,what:'切：早点车换了新轮子，前面排着队',sfx:'none',cut:true},{b:1,what:'蒸笼盖一掀，一大团热汽',sfx:'whoosh'},{b:2,what:'阿姨把早点递到客人手里',sfx:'paper'},{b:3,what:'阿姨笑开了',sfx:'ding'}],
  build(ctx){ const s=ctx.scene, L=addLights(s,'morning',{target:[.3,.8,.2],size:5.5,dir:[5,4.6,3.2],hemi:.95}); s.fog=new THREE.Fog(0xf6d6a8,16,90);
    makeSky(s,{time:'morning',sunDir:[4,1.6,-6]});
    const st=makeStreet({kind:'old',len:56,seed:31,time:'morning'}); st.group.rotation.y=Math.PI*.95; st.group.position.set(2.0,-.02,7); s.add(st.group);
    
    ctx.camera.near=.7; const ct=makeCart({time:'morning'}); ct.group.rotation.y=-Math.PI/2; s.add(ct.group); ct.setWheel&&ct.setWheel('new'); s.updateMatrixWorld(true);
    const bb=new THREE.Box3().setFromObject(ct.group); 
    const a=makeHero('aunt'); s.add(a.root); a.setGlow(1); a.apron&&a.apron(true);
    const kinds=['courier','nurse','worker','coder','musician','elder','office','teen'];
    const q=kinds.map((k,i)=>{const e=makeExtra(k,60+i);s.add(e.root);e.setGlow&&e.setGlow(1);return e});
    const top=bb.max.y; // 蒸笼（自己的，叠在车上）
    const bam=mat(0xd9ad6c),bamD=mat(0xb5844a); const basket=(r,h)=>{const g=G(cyl(r,r,h,bam,0,h/2,0,36));for(const y of [.012,h-.012]){const t=mesh(new THREE.TorusGeometry(r,.009,8,40),bamD,0,y,0);t.rotation.x=Math.PI/2;g.add(t)}return g};
    const steam=makeSteam(s,{pos:[0,1.2,0],size:1.5,n:44,seed:8,color:0xfff2de,rise:1.5,spread:.36,op:.2,wind:[-1.0,0,-.35]});
    const lid=G(mesh(new THREE.SphereGeometry(.25,32,12,0,6.283,0,.95),bam,0,-.155,0),(()=>{const t=mesh(new THREE.TorusGeometry(.222,.014,8,40),bamD,0,.002,0);t.rotation.x=Math.PI/2;return t})(),ball(.022,bamD,0,.128,0)); lid.children[0].material=new THREE.MeshStandardMaterial({color:0xd9ad6c,roughness:.75,side:THREE.DoubleSide});
    const bk=G(); for(let i=0;i<3;i++){const o=basket(.225,.105);o.position.y=i*.108;bk.add(o)} for(let i=0;i<7;i++){const an=i?i/6*6.283:0,rr=i?.13:0;bk.add(ball(.058,0xfaf3e4,Math.sin(an)*rr,.325,Math.cos(an)*rr,[1,.72,1]))} s.add(lid);
    const bag=G(rb(.15,.18,.09,.022,0xdcb27a,0,0,0),rb(.156,.03,.096,.01,0xc99a60,0,.085,0),ball(.052,0xfdf6e8,0,.105,0,[1,.75,.75])); s.add(bag);
    const gl=glowSprite(0xffffff,.3); s.add(gl); const gl2=glowSprite(0xfff1cc,.22); s.add(gl2);
    practical(s,[-.9,1.9,1.8],0xffcf98,3.2,5); practical(s,[.35,1.55,1.15],0xffd4a0,2.6,3.2);
    const dust=makeDust(s,{box:[5,2.4,4],n:70,seed:6,size:.012});
    return {look:{...L.look,exposure:.98,bloom:.45},L,ct,bb,a,q,bk,lid,bag,gl,gl2,steam,dust}},
  update(st,b,ctx){ const t=b*ctx.spb,A=st.a,top=st.bb.max.y; const T={bk:[.2,1.135,-.16],aunt:[.4,.17,-.74],w:[-.52,.3,.5]};
    st.bk.position.set(...T.bk); const ly=T.bk[1]+.0;
    // 掀盖：b .55 抓住，b 1 掀到位；之后右手举着盖在身侧
    const u=outCubic(seg(b,.72,1.12)); const lidP=V(lerp(T.bk[0],T.bk[0]-.3,u),ly+.44*Math.sin(u*1.75)*(.6+.4*u),lerp(T.bk[2],T.bk[2]-.3,u)); st.lid.position.copy(lidP); st.lid.rotation.set(-1.0*u,0,.4*u);
    // 递东西：b1.15 拿起，b2 到客人手里
    const g=ss(b,1.2,2), smile=ss(b,2.1,3);
    M.setPose(A,{hips:[0,0,0],spine:[.14*(1-g)+.05+.05*g,lerp(-.05,.35,g)*(1-.5*smile),lerp(0,-.1,g)*(1-smile)],chest:[.06,lerp(0,.25,g)*(1-.4*smile),0],neck:[.02,0,0],head:[lerp(.2,-.04,ss(b,.9,1.5))-.06*smile,lerp(-.05,.35,g)*(1-.6*smile)-.0*smile,-.1*smile],hipL:[0,0,.05],hipR:[0,0,-.05]});
    A.root.position.set(...T.aunt); A.root.rotation.y=0; A.root.position.y+=.012*Math.abs(Math.sin(b*Math.PI))*smile; A.root.updateMatrixWorld(true);
    M.ikArm(A,'R',V(lidP.x+.05*u,lidP.y+.15-.02*u,lidP.z-.02-.2*u),{pole:[-1,-.2,-.4]});
    const c0=st.q[0]; const p0=V(.52,1.12,-.28), p1=V(.95,1.3,-.56); const bp=p0.clone().lerp(p1,g); bp.y+=.09*Math.sin(g*Math.PI); const back=ss(b,2.35,3.1); 
    // 队伍
    st.q.forEach((e,i)=>{const o=T.q?T.q[i]:[1.42+i*.6+(i?.12:0),0,-.64-i*.13+(i%2)*.1,-Math.PI/2-.1]; const sh=noiseStep(b,i); e.root.position.set(o[0],0,o[2]); e.root.rotation.y=o[3]; M.setPose(e,{spine:[.03+.03*Math.sin(b*1.1+i),.05*Math.sin(b*.8+i*2),.02*Math.sin(b*Math.PI*.5+i)],head:[.04*Math.sin(b*1.7+i*1.3),i%3===1?.5:(i%3===2?-.35:.12)*1,0],shL:[-.12,0,.06],shR:[-.12,0,-.06],elL:[-.35,0,0],elR:[-.35,0,0]}); e.face&&e.face({smile:.5+.3*(i%2),blink:clamp(1-Math.abs((b+i*.7)%3-1.5)/.1),lookX:0}); e.root.updateMatrixWorld(true)});
    // 客人伸手接，接过去抱回胸前
    const c1=M.chestPos(c0).add(V(-.24,-.08,.02)); const hand=bp.clone().lerp(c1,back); st.bag.position.copy(hand); st.bag.visible=b>.9||true; st.bag.rotation.y=.3; const rch=ss(b,1.3,1.95); M.ikArm(c0,'R',V(hand.x+.05,hand.y-.05,hand.z+.09*-1),{pole:[.3,-1,-.6],k:rch}); M.ikArm(c0,'L',V(hand.x+.06,hand.y-.06,hand.z-.0+.09),{pole:[.3,-1,.6],k:rch});
    const rel=ss(b,2.2,2.8), rest=V(.66,.97,-.36); const hl=V(bp.x-.09,bp.y+.0,bp.z-.02).lerp(rest,rel); M.ikArm(A,'L',hl,{pole:[.7,-.9,-.3]});
    A.face({smile:lerp(.6,1,smile),brow:lerp(.55,.8,smile),mouth:.4*smile,lookX:lerp(-.1,.6,g)*(1-.8*smile),lookY:lerp(-.35,0,ss(b,.9,1.5)),blink:clamp(1-Math.abs(b-2.35)/.13)}); A.setGlow(1+.15*smile);
    st.steam.group&&st.steam.group.position.set(T.bk[0]-.05,T.bk[1]+.02,T.bk[2]-.02); st.steam.update(3+t*1.6,lerp(.1,2.3,outCubic(seg(b,.75,1.15)))*lerp(1,.12,ss(b,1.35,2.3)));
    if(T.w){const sk=clamp(1-Math.abs(b-.4)/.5); st.gl.position.set(...T.w); st.gl.scale.setScalar(.01+.12*sk); st.gl2.visible=false}else{st.gl.visible=st.gl2.visible=false}
    st.dust.update(t);
    const pi=ss(b,.6,2.7); cam(ctx.camera,[lerp(-.15,.34,pi),lerp(1.5,1.5,pi),lerp(2.95,1.62,pi)],[lerp(.56,.64,pi),lerp(.85,1.27,pi),lerp(-.2,-.5,pi)],38); handheld(ctx.camera,t,.008,8);
  }}};
function noiseStep(){return 0}
