// 那一下：光回到阿姨手里。她低头看，光从她手里出发，一个一个点亮这一圈人，最后又接回她手上。然后全静半拍。
import * as THREE from 'three';
import {clamp,lerp,seg,ss,kf,smooth,outBack,outCubic,pulse,V,cam,handheld,mat,mesh,noise1,hash} from '../util.js';
import {addLights,practical,spot} from '../look.js';
import {makeHero} from '../chars.js';
import {setPose,mixPose,addPose,P,walk,ikArm,lookAt,breathe} from '../motion.js';
import {makeSpark,makeSteam,makeDust,glowSprite} from '../fx.js';
import {makeSky,makeSkyline,makeOldBlock,makeStall,makeCart,makeTree,makeStreet} from '../city.js';
import {makeEgg,makeBook,makePhone,makeNote,makeWrench} from '../rooms.js';

import {closeCuffs} from './s3_cart.js';
const PAL=0xffb45a, _a=V(0,0,0),_b=V(0,0,0);
const wp=(o,v)=>{o.updateWorldMatrix(true,false);return o.getWorldPosition(v||V(0,0,0))};
function palmTo(C,side,p,o={}){ const h=side==='L'?C.handL:C.handR; const t=p.clone(); for(let i=0;i<3;i++){ ikArm(C,side,t,o); C.root.updateMatrixWorld(true); h.getWorldPosition(_a); t.add(_b.copy(p).sub(_a)); } }

// 半透明的金色小人：轮廓发亮，衣服的深浅还在，认得出是谁
function ghostMat(vc){ return new THREE.ShaderMaterial({transparent:true,depthWrite:true,toneMapped:false,fog:false,vertexColors:vc,uniforms:{k:{value:0},hot:{value:0},c:{value:new THREE.Color(PAL)}},
  vertexShader:`#include <common>
#include <color_pars_vertex>
#include <skinning_pars_vertex>
varying vec3 vN,vP;void main(){
#include <color_vertex>
#include <beginnormal_vertex>
#include <skinbase_vertex>
#include <skinnormal_vertex>
#include <defaultnormal_vertex>
#include <begin_vertex>
#include <skinning_vertex>
#include <project_vertex>
vN=normalize(transformedNormal);vP=-mvPosition.xyz;}`,
  fragmentShader:`#include <common>
#include <color_pars_fragment>
varying vec3 vN,vP;uniform float k,hot;uniform vec3 c;void main(){vec3 N=normalize(vN);float f=1.-abs(dot(N,normalize(vP)));float r=pow(f,2.);float up=.5+.5*N.y;vec3 b=vec3(.5);
#ifdef USE_COLOR_ALPHA
 b=vColor.rgb;
#endif
 float l=dot(b,vec3(.3,.6,.1));vec3 col=mix(c*(.10+1.15*pow(l,.55)),b*1.5,.34)*(.55+.6*up)+vec3(1.,.62,.26)*r*1.5;col*=.95+hot*1.3;gl_FragColor=vec4(col,k*mix(.84,1.,r));}`}); }
function ghostify(C,ms){ C.glowPos.clear(); C.root.traverse(x=>{ if(x.isMesh){ const vc=!!x.geometry.attributes.color; const m=ghostMat(vc); ms.push(m); x.material=m; x.castShadow=false;x.receiveShadow=false;x.renderOrder=3; } }); }

export const shots={ s4_back:{
  mb:1,
  cues:[
    {b:0,what:'光落回阿姨手心，两手捧着',sfx:'sparkle'},
    {b:3,what:'切到她的脸：低头看，光从手里出发',sfx:'none',cut:true},
    {b:3.5,what:'第一点亮：女生和那个鸡蛋',sfx:'ding'},{b:4,what:'第二点：大学生和书。她眼睛睁大，认出来了',sfx:'ding'},
    {b:4.5,what:'第三点：孩子和手机',sfx:'ding'},{b:5,what:'第四点：爸爸和纸条',sfx:'ding'},
    {b:6,what:'一圈合拢，接回她手里',sfx:'sparkle'},{b:7,what:'一圈收进手心，她抬头看前方',sfx:'riser'},{b:7.5,what:'全静半拍，光缩成最亮的一点',sfx:'none'}],
  build(ctx){ const S=ctx.scene;
    const L=addLights(S,'dawn',{target:[0,1,0],size:5,dir:[2.2,3.0,-7],key:1.7,hemi:1.5});
    makeSky(S,{time:'sunrise',sunDir:[1.6,1.3,-10]}); makeSkyline(S,{time:'sunrise',seed:9,z:-85,width:200});
    S.fog.color.set(0xeebd8c); S.fog.near=6; S.fog.far=70; S.background.set(0xf2c898);
    const street=makeStreet({kind:'old',len:52,seed:14,time:'sunrise'}); street.group.position.set(1.6,0,-48); S.add(street.group);
    const stall=makeStall({time:'sunrise',back:false,tables:false}); stall.group.position.set(-2.5,0,-2.5); stall.group.rotation.y=.42; S.add(stall.group); stall.group.updateMatrixWorld(true);
    const cart=makeCart(); cart.setWheel&&cart.setWheel('new'); cart.group.position.set(1.75,0,-1.9); cart.group.rotation.y=.55; S.add(cart.group);
    const aunt=makeHero('aunt'); aunt.apron&&aunt.apron(true); closeCuffs(aunt); aunt.grip&&aunt.grip('both',.34); S.add(aunt.root);
    const spark=makeSpark(S,{color:PAL,size:.066,light:.35});
    const A=stall.anchors||{}; const sp=A.steam?stall.group.localToWorld((A.steam.isVector3?A.steam:wp(A.steam)).clone()):V(-2,1.3,-2);
    const steam=makeSteam(S,{pos:[sp.x,sp.y,sp.z],size:.7,n:16,seed:3});
    const dust=makeDust(S,{box:[5,2.6,4],n:90,seed:4,size:.012,pos:[0,.2,0]});
    if(A.lamp){const lp=stall.group.localToWorld((A.lamp.isVector3?A.lamp:wp(A.lamp)).clone());practical(S,[lp.x,lp.y,lp.z],0xffb866,7,5)}
    // 手心往上照脸的光
    const under=spot(S,[0,1,.5],[0,1.4,0],0xffa850,0,.95,.9,2.2,false);
    // —— 一圈
    const ring=new THREE.Group(); S.add(ring); const CX=0,CY=1.30,CZ=.16,RX=.86,RY=.405;
    const pt=u=>{const a=-Math.PI/2-u*Math.PI*2;return V(CX+Math.cos(a)*RX,CY+Math.sin(a)*RY,0)}; // u=0 在她手心，顺时针走一圈
    const N=160, pos=new Float32Array((N+1)*2*3), uv=new Float32Array((N+1)*2*2), ix=[];
    for(let i=0;i<=N;i++){const u=i/N,p=pt(u),q=pt(u+.001),d=q.sub(p).normalize();for(let s=0;s<2;s++){const w=(s?1:-1)*.055;pos.set([p.x-d.y*w,p.y+d.x*w,0],(i*2+s)*3);uv.set([u,s?1:-1],(i*2+s)*2)}if(i<N){const a=i*2;ix.push(a,a+1,a+3,a,a+3,a+2)}}
    const rg=new THREE.BufferGeometry();rg.setAttribute('position',new THREE.BufferAttribute(pos,3));rg.setAttribute('uv',new THREE.BufferAttribute(uv,2));rg.setIndex(ix);
    const rm=new THREE.ShaderMaterial({transparent:true,depthWrite:false,side:THREE.DoubleSide,blending:THREE.AdditiveBlending,toneMapped:false,fog:false,uniforms:{h:{value:0},k:{value:0},t:{value:0},fl:{value:0},c:{value:new THREE.Color(PAL)}},
      vertexShader:`varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
      fragmentShader:`varying vec2 u;uniform float h,k,t,fl;uniform vec3 c;void main(){if(u.x>h)discard;float e=1.-abs(u.y);float back=h-u.x;float head=exp(-back*16.);float a=pow(e,2.4)*.42+pow(e,14.)*1.5;float fade=.62+.38*sin(u.x*60.-t*7.)*.25;
        gl_FragColor=vec4(mix(c,vec3(1.,.86,.6),pow(e,8.))*a*(fade+head*2.2+fl*1.6)*k,1.);}`});
    const line=new THREE.Mesh(rg,rm);line.renderOrder=5;line.frustumCulled=false;ring.add(line);
    // 四个小人，各拿着那一刻收到的东西
    const defs=[['girl',.185,3.5],['student',.375,4],['kid',.625,4.5],['dad',.815,5]], G=[];
    for(const [name,u,at] of defs){ const g=new THREE.Group(),ms=[],C=makeHero(name,{light:false}); C.setGlow(0); C.bag(name==='kid');
      const H=C.dim.height, sc=(name==='kid'?.35:.45)/H, sy=C.dim.shoulderY; ghostify(C,ms);
      const pose={girl:{spine:[.04,0,0],head:[.12,0,0]},student:{spine:[.10,0,0],neck:[.10,0,0],head:[.06,0,0]},kid:{head:[.10,0,0]},dad:{neck:[.12,0,0],head:[.16,0,0]}}[name];
      setPose(C,addPose(P(C,'stand'),pose,1)); C.root.updateMatrixWorld(true); const hz=C.dim.upArm*.55+.20, hy=sy*.80, hx={girl:.055,student:.12,kid:.07,dad:.12}[name];
      palmTo(C,'L',V(hx,hy,hz),{pole:[.8,-.9,-.2],hand:[0,name==='girl'?1.1:.3,0]}); palmTo(C,'R',V(-hx,hy,hz),{pole:[-.8,-.9,-.2],hand:[0,name==='girl'?-1.1:-.3,0]}); C.face({smile:.6,brow:.3});
      let tk; if(name==='girl')tk=makeEgg(); else if(name==='student')tk=makeBook(5); else if(name==='kid')tk=makePhone(); else {tk=makeNote(); tk.set&&tk.set(1);}
      const tg=tk.group||tk; tg.updateMatrixWorld(true); const box=new THREE.Box3().setFromObject(tg), sz=box.getSize(V(0,0,0)), cc=box.getCenter(V(0,0,0)); const holder=new THREE.Group(); tg.position.sub(cc); holder.add(tg);
      const want={girl:.36,student:.44,kid:.34,dad:.56}[name]; holder.scale.setScalar(want/Math.max(sz.x,sz.y,sz.z)); holder.position.set(0,hy+{girl:.19,student:-.02,kid:.0,dad:.0}[name],hz+.07); if(name==='student')holder.rotation.set(1.25,0,.10);
      tg.traverse(x=>{if(x.isMesh&&!x.material.isShaderMaterial){const o=x.material,m=new THREE.MeshBasicMaterial({map:o.map||null,color:name==='student'?new THREE.Color(1.25,.50,.22):name==='girl'?new THREE.Color(1.5,1.0,.62):o.map?new THREE.Color(.92,.84,.68):new THREE.Color(1.0,.82,.60),vertexColors:!!o.vertexColors,side:o.side,fog:false,toneMapped:false}); x.material=m}}); C.root.add(holder); holder.traverse(x=>{if(x.isMesh){x.castShadow=false;x.renderOrder=4}});
      if(name==='kid')tk.setScreen&&tk.setScreen((g,w,h)=>{g.fillStyle='#ffd9a0';g.fillRect(0,0,w,h);g.fillStyle='#fff6e6';g.beginPath();g.arc(w/2,h*.42,w*.26,0,7);g.fill();g.fillStyle='#ffd9a0';g.beginPath();g.arc(w*.60,h*.38,w*.22,0,7);g.fill()},1.2);
      const pv=new THREE.Group();pv.add(C.root);C.root.position.y=-sy*.88;g.add(pv);
      const dot=glowSprite(PAL,.20,1.2), core=glowSprite(0xffe2b0,.07,2); g.add(dot,core); dot.position.z=core.position.z=.05; ring.add(g);
      G.push({name,u,at,g,ms,C,H,sc,pv,dot,core,holder}); }
    // 时间停下来：身后的街暗一层，那一圈才看得清
    const veil=new THREE.Mesh(new THREE.PlaneGeometry(9,6),new THREE.MeshBasicMaterial({color:0x2a1a14,transparent:true,opacity:0,depthWrite:false,fog:false,toneMapped:false})); veil.position.set(0,1.3,-.62); veil.renderOrder=2; S.add(veil);
    const flash=glowSprite(0xffd9a0,1,0); S.add(flash); flash.material.depthTest=false;
    const cup=glowSprite(PAL,.5,0); S.add(cup);
    return {look:{...L.look,warm:.55,bloom:.5,vig:.42},L,key0:L.key.intensity,hemi0:L.hemi.intensity,ringZ:.10,veil,aunt,spark,steam,dust,under,ring,rm,pt,G,flash,cup,CZ};
  },
  update(st,b0,ctx){
    const b=Math.min(b0,7.5), t=b*ctx.spb, c=ctx.camera, {aunt,spark,ring,rm,pt,G}=st; // 7.5 之后全定住
    const D=aunt.dim, sy=D.shoulderY;
    // —— 阿姨
    const up=ss(b,6.55,7.3), rec=ss(b,3.75,4.35);
    aunt.root.position.set(0,0,0); aunt.root.rotation.set(0,0,0);
    const bow=1-up*.95;
    setPose(aunt,addPose(P(aunt,'stand'),{spine:[.05*bow,0,0],chest:[.08*bow-.05*rec*(1-up),0,0],neck:[.14*bow,0,0],head:[.16*bow,0,0]},1)); breathe(aunt,t,1.2);
    aunt.root.updateMatrixWorld(true);
    const lift=.02*ss(b,0,2)+.05*ss(b,3,4.2)-.03*up;
    const hc=V(0,sy*.80+lift,.31), gap=lerp(.052,.044,up);
    palmTo(aunt,'L',V(hc.x+gap,hc.y,hc.z),{pole:[.9,-.75,-.25],hand:[.05,1.25,.12]}); palmTo(aunt,'R',V(hc.x-gap,hc.y,hc.z),{pole:[-.9,-.75,-.25],hand:[.05,-1.25,-.12]});
    aunt.root.updateMatrixWorld(true);
    const hp=wp(aunt.handL).add(wp(aunt.handR)).multiplyScalar(.5).add(V(0,.075,.012));
    // 目光：先看手心，再顺着那一圈走，最后抬头看前面
    const gz=hp.clone().lerp(V(0,sy+.10,2.2),.42*ss(b,3.6,4.3)); lookAt(aunt,gz.lerp(V(0,sy+.36,4),up),.85);
    aunt.root.updateMatrixWorld(true);
    const uh=kf(b,[[3.1,0],[3.5,.185],[4,.375],[4.5,.625],[5,.815],[6,1]],k=>k);
    const f=pt(uh);
    aunt.face({blink:Math.max(pulse(b,1.6,.16),lerp(.28,0,rec),.9*pulse(b,6.75,.14)),lookX:b>3.4&&b<6.3?clamp(f.x/.9)*0+ (f.x/.9)*.55:0,lookY:lerp(lerp(-.55,(f.y-1.3)*.9-.05,b>3.4&&b<6.3?ss(b,3.4,4):0),.05,up),
      brow:kf(b,[[0,-.8],[3.5,-.7],[4.3,.95],[6.5,.8],[7.4,.55]]),smile:kf(b,[[0,.05],[4,.05],[5,.12],[6.2,.55],[7.4,.75]]),mouth:kf(b,[[0,0],[3.7,.02],[4.35,.42],[5.8,.35],[6.6,.12],[7.4,.05]])});
    aunt.face({wide:rec*(1-.4*up)});
    aunt.setGlow(kf(b,[[0,.07],[3,.08],[3.01,.3],[6,.6],[7.2,.35],[7.5,.10]]));
    // —— 光
    const small=ss(b,6.9,7.5), v=kf(b,[[0,.6],[.25,1.0],[1.2,.72],[3,.8],[5.9,1.0],[6.05,1.9],[6.6,1.5],[7.0,1.7],[7.5,1.5]]);
    const p=hp.clone(); if(b<3)p.y-=.022; if(b<.35){p.y+=.10*(1-ss(b,0,.35))}
    spark.set(p,v*(1-.25*small),undefined,t); spark.group.scale.setScalar(b<3?.72:lerp(1,.30,small)); if(spark.light)spark.light.intensity=(b<3?.16:lerp(.38,.20,small))*v;
    st.under.position.copy(p).add(V(0,.02,.10)); st.under.target.position.set(0,sy+.32,.05); st.under.intensity=((b<3?.30:.62)*v+.5*pulse(b,6,.4))*(1-.45*small);
    st.cup.position.copy(p); st.cup.setV&&st.cup.setV((b<3?.05:.13)*v*(1-small)+.06*small,lerp(.42,.16,small));
    // —— 一圈：长出来、接上、收进手心
    const inn=smooth(seg(b,6.45,7.12)), on=b>=3.05&&inn<1; ring.visible=on;
    if(on){ const sc=lerp(1,.03,inn*inn*(3-2*inn)); const base=V(0,0,0).copy(pt(0)); // 以手心为缩放中心
      ring.scale.setScalar(sc); const o=V(hp.x,hp.y,hp.z); ring.position.set(o.x-base.x*sc,o.y-base.y*sc,o.z+st.ringZ*(1-inn)); ring.rotation.set(0,0,0);
      rm.uniforms.h.value=uh; rm.uniforms.t.value=t; rm.uniforms.k.value=1.0*(1-.3*inn); rm.uniforms.fl.value=Math.exp(-Math.max(0,b-6)*3.2)*(b>=6?1:0);
      for(const o of G){ const k=outBack(seg(b,o.at-.14,o.at+.16),2.0), s=clamp(seg(b,o.at-.14,o.at+.10)); o.g.visible=s>0; const q=pt(o.u); o.g.position.copy(q); const hit=Math.exp(-Math.max(0,b-o.at)*3)*(b>=o.at-.05?1:0)+(b>=6?.7*Math.exp(-(b-6)*3):0);
        o.pv.scale.setScalar(o.sc*Math.max(.001,k)); for(const m of o.ms){m.uniforms.k.value=s;m.uniforms.hot.value=hit} o.pv.rotation.y=-.38*Math.sign(pt(o.u).x)+.10*Math.sin(t*1.3+o.u*9); o.pv.position.y=.008*Math.sin(t*2+o.u*7);
        o.dot.setV(.75+1.6*hit,.17+.14*hit); o.core.setV(1.6+1.2*hit,.055+.03*hit); } }
    st.veil.material.opacity=.62*ss(b,3,3.35)*(1-.35*ss(b,6.4,7.2)); st.veil.visible=b>=3;
    const fl=b>=6?Math.exp(-(b-6)*4):0; st.flash.position.copy(p).add(V(0,0,.05)); st.flash.setV(.35*fl,1.3);
    st.steam.update(t,.8); st.dust.update(t);
    // —— 机位
    if(b<3){ const k=seg(b,0,3); cam(c,[.07-.05*k,hp.y+.20-.015*k,hp.z+.60-.06*k],[.0,hp.y-.008,hp.z-.05],25,.02-.02*k); handheld(c,t,.004,1) }
    else { const k=ss(b,6.3,7.5), e=seg(b,3,6.3); cam(c,[.0+.10*(1-e)*(1-k),lerp(1.33,sy+.20,k),lerp(2.44-.10*e,1.62,k)],[0,lerp(1.355,sy+.12,k),.1],lerp(34.5,30,k)); handheld(c,t,.006*(1-k),2) }
    st.look.exposure=1.03-.22*small-.05*ss(b,3,3.6); st.look.bloom=.5-.12*small; st.look.vig=.42+.22*small; st.L.key.intensity=st.key0*(1-.35*small); st.L.hemi.intensity=st.hemi0*(1-.28*ss(b,2.95,3.4)-.18*small);
  }
}};
