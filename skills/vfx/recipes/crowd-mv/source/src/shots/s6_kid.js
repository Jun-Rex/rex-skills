import * as THREE from 'three';
import {clamp,lerp,seg,ss,smooth,outBack,cam,handheld,mat,mesh,V,rng,noise1,canvasTex} from '../util.js';
import {addLights,practical,spot} from '../look.js'; import {makeHero} from '../chars.js'; import * as M from '../motion.js'; import {makeDust,glowSprite} from '../fx.js';
import {rb,cyl,ball,G,plant,at} from './_s6.js';
const TOP=.5; // 床面高
export const shots={ s6_kid:{ mb:1,
  cues:[{b:0,what:'切：孩子睡着了，手机扣在床头',sfx:'breath',cut:true},{b:1,what:'往被子里一蹭，嘴角笑，胸口光一亮',sfx:'cloth'}],
  build(ctx){ const s=ctx.scene, L=addLights(s,'night_in',{target:[-.5,.6,0],size:2.6,dir:[1.6,3.2,-1.6],key:1.15,hemi:1.1}); s.background=new THREE.Color(0x1a2236);
    const r=rng(12), wood=mat(0xb98a5c), wallM=mat(0x7f8aa0);
    s.add(rb(6,.1,5,.01,0x8a6a4c,0,-.05,0,false),rb(1.95,3,.12,.01,wallM,-2.08,1.5,-1.05,false),rb(3,3,.12,.01,wallM,1.95,1.5,-1.05,false),rb(6,.98,.12,.01,wallM,0,.49,-1.05,false),rb(6,.7,.12,.01,wallM,0,2.72,-1.05,false),rb(.12,3,5,.01,wallM,-2.35,1.5,1,false));
    // 窗：深蓝夜、月亮、对面几盏灯，防盗窗
    const sky=mesh(new THREE.PlaneGeometry(9,6),new THREE.MeshBasicMaterial({fog:false,map:canvasTex(900,600,(g,w,h)=>{const q=g.createLinearGradient(0,0,0,h);q.addColorStop(0,'#16244a');q.addColorStop(1,'#43577f');g.fillStyle=q;g.fillRect(0,0,w,h);const z=rng(3);for(let i=0;i<70;i++){g.fillStyle=`rgba(255,250,230,${.25+z()*.6})`;g.beginPath();g.arc(z()*w,z()*h*.6,.7+z()*1.3,0,7);g.fill()}
      let x=0;while(x<w){const ww=60+z()*70,hh=150+z()*170;g.fillStyle='#1b2740';g.fillRect(x,h-hh,ww,hh);for(let a=0;a<ww/18-1;a++)for(let c=0;c<hh/20-1;c++)if(z()<.22){g.fillStyle=z()<.8?'#f2b768':'#9fb9d8';g.fillRect(x+8+a*18,h-hh+8+c*20,9,11)}x+=ww+6}})}),0,1.75,-4.2,false); s.add(sky);
    const moon=glowSprite(0xfff3d2,.75); moon.position.set(.62,2.28,-3.6); s.add(moon); const mb=mesh(new THREE.CircleGeometry(.13,32),new THREE.MeshBasicMaterial({color:0xfff6de,fog:false}),.62,2.28,-3.7,false); s.add(mb);
    const fr=mat(0xe8e2d6); s.add(rb(1.62,.07,.16,.02,fr,-.35,.99,-.98),rb(1.62,.06,.14,.02,fr,-.35,2.4,-1),rb(.06,1.42,.14,.02,fr,-1.13,1.69,-1),rb(.06,1.42,.14,.02,fr,.43,1.69,-1),rb(.05,1.4,.09,.02,fr,-.35,1.69,-1)); const bar=mat(0x5a6272,{metalness:.4,roughness:.5});for(let i=0;i<11;i++)s.add(cyl(.008,.008,1.42,bar,-1.08+i*.146,1.69,-1.18,8));s.add(rb(1.6,.016,.016,.004,bar,-.35,1.42,-1.18),rb(1.6,.016,.016,.004,bar,-.35,2,-1.18));
    // 窗帘
    const cur=(x,w)=>{const g=new THREE.PlaneGeometry(w,1.75,40,8);const p=g.attributes.position;for(let i=0;i<p.count;i++){const u=p.getX(i)/w+.5,v=p.getY(i);p.setZ(i,Math.sin(u*Math.PI*7)*.035*(1+.25*Math.sin(v*2)))}g.computeVertexNormals();return mesh(g,new THREE.MeshStandardMaterial({color:0xe2b780,roughness:.9,side:THREE.DoubleSide}),x,1.6,-.88)}; s.add(cur(-1.22,.46),cur(.56,.5));const rod=cyl(.014,.014,2.5,wood,-.33,2.5,-.88,10);rod.rotation.z=Math.PI/2;s.add(rod);
    // 床
    s.add(rb(2.1,.2,1.12,.04,wood,-.35,.22,-.12),rb(2.04,.2,1.06,.08,0xe9e4da,-.35,TOP-.1,-.12),rb(.09,.86,1.16,.04,wood,-1.42,.5,-.12)); const pl=ball(.3,0xf6f1e6,-1.08,TOP+.07,-.1,[.8,.32,1.15]); s.add(pl); [[.6,-.55],[.6,.35],[-1.3,.35]].forEach(([x,z])=>s.add(rb(.07,.24,.07,.015,wood,x,.12,z)));
    // 床头柜、小夜灯、扣着的手机、水杯、作业本和笔
    const nt=G(rb(.46,.5,.44,.025,0xc79d6e,0,.25,0),rb(.4,.18,.02,.01,0xdab588,0,.36,.22),rb(.4,.18,.02,.01,0xdab588,0,.15,.22),ball(.016,0xf4e3c4,0,.36,.24),ball(.016,0xf4e3c4,0,.15,.24)); s.add(at(nt,-1.2,.08,.8));
    const lm=new THREE.MeshStandardMaterial({color:0xfff0d0,emissive:0xffb868,emissiveIntensity:1.5,roughness:.6}); const nl=G(cyl(.05,.06,.03,0xd9c4a4,0,.015,0),mesh(new THREE.SphereGeometry(.078,24,18),lm,0,.105,0,false),mesh(new THREE.ConeGeometry(.024,.07,12),lm,-.045,.185,0,false),mesh(new THREE.ConeGeometry(.024,.07,12),lm,.045,.185,0,false)); s.add(at(nl,-1.33,.58,.72,.3)); // 小猫夜灯
    const ph=G(rb(.076,.01,.158,.005,0x2d3440,0,.005,0),rb(.024,.004,.03,.002,0x15181f,-.018,.0115,-.055),ball(.006,0x59667c,-.018,.0135,-.06,[1,.4,1]),ball(.006,0x59667c,-.018,.0135,-.047,[1,.4,1])); s.add(at(ph,-1.1,.58,.86,.5)); s.add(at(G(cyl(.032,.028,.09,0x9fc4d6,0,.045,0)),-1.18,.58,.7));
    // 墙上的画和奖状
    const pic=(x,y,w,h,fn,rz)=>{const m=mesh(new THREE.PlaneGeometry(w,h),new THREE.MeshStandardMaterial({map:canvasTex(256,Math.round(256*h/w),fn),roughness:.9}),x,y,-.985,false);m.rotation.z=rz;s.add(m)};
    pic(.98,1.72,.42,.32,(g,w,h)=>{g.fillStyle='#f3ead2';g.fillRect(0,0,w,h);g.fillStyle='#ffb648';g.beginPath();g.arc(200,46,26,0,7);g.fill();g.strokeStyle='#4f86b8';g.lineWidth=7;g.beginPath();g.moveTo(10,160);g.lineTo(246,152);g.stroke();for(const [x,k,c] of [[70,1.25,'#8a5a3a'],[125,.8,'#3f74b0'],[178,1.1,'#d2607a']]){g.strokeStyle=c;g.lineWidth=8;g.beginPath();g.moveTo(x,155);g.lineTo(x,155-50*k);g.moveTo(x-22,155-34*k);g.lineTo(x+22,155-34*k);g.stroke();g.fillStyle='#f0c39a';g.beginPath();g.arc(x,155-64*k,15,0,7);g.fill()}},.03);
    pic(1.42,1.5,.3,.36,(g,w,h)=>{g.fillStyle='#e9d9b0';g.fillRect(0,0,w,h);g.fillStyle='#4a86b0';g.beginPath();g.moveTo(128,30);g.lineTo(170,120);g.lineTo(170,210);g.lineTo(86,210);g.lineTo(86,120);g.fill();g.fillStyle='#e0603e';g.beginPath();g.moveTo(98,212);g.lineTo(128,285);g.lineTo(158,212);g.fill();g.fillStyle='#fff';g.beginPath();g.arc(128,120,20,0,7);g.fill()},-.05);
    // 书包挂在床尾
    const k=makeHero('kid'); k.bag&&k.bag(false); const W=new THREE.Group(); W.rotation.set(-.38,0,Math.PI/2); W.position.set(.16,TOP+.155,-.1); W.add(k.root); s.add(W);
    // 被子
    const qt=canvasTex(1024,1024,(g,w,h)=>{g.fillStyle='#5b7fae';g.fillRect(0,0,w,h);const z=rng(6);for(let i=0;i<7;i++)for(let j=0;j<6;j++){const x=(i+1+(j%2)*.5)*w/7,y=(j+.5)*h/7;g.fillStyle=['#f6d58e','#f2ede0','#f0a878'][(i+j*2)%3];g.beginPath();if((i+j)%3===0){g.arc(x,y,24,0,7);g.fill();g.fillStyle='#5b7fae';g.beginPath();g.arc(x+11,y-7,21,0,7)}else for(let q=0;q<10;q++){const a=q*Math.PI/5+z()*0,rr=q%2?10:23;g[q?'lineTo':'moveTo'](x+Math.sin(a)*rr,y-Math.cos(a)*rr)}g.fill()}g.fillStyle='#f4efe2';g.fillRect(0,0,w*.075,h);g.fillStyle='#e8c98a';g.fillRect(w*.075,0,w*.008,h)}); const qg=new THREE.PlaneGeometry(1.42,1.34,64,56); qg.rotateX(-Math.PI/2); const Q=mesh(qg,new THREE.MeshStandardMaterial({map:qt,roughness:.92,side:THREE.DoubleSide}),0,0,0); s.add(Q); st0.q0=qg.attributes.position.array.slice();
    const roll=mesh(new THREE.CapsuleGeometry(.062,.78,10,24),new THREE.MeshStandardMaterial({color:0xf0ebdf,roughness:.92}),0,0,0); s.add(roll);
    k.j.knL.visible=k.j.knR.visible=false; const nlp=practical(s,[-1.28,.86,.62],0xffae62,1.7,3.4), fill=practical(s,[-.5,1.7,1.7],0xffc48a,1.9,4.5); spot(s,[.6,2.4,-2.6],[-.7,.5,.1],0xa9c4ff,16,.5,.7,8);
    const dust=makeDust(s,{box:[2.4,1.6,1.6],n:40,seed:5,size:.008});
    return {look:{...L.look,warm:.55,exposure:1.12,sat:1.02,bloom:.5},L,k,W,Q,q0:st0.q0,roll,dust,lm,nlp}},
  update(st,b,ctx){ const t=b*ctx.spb,C=st.k, br=.5+.5*Math.sin((b-.25)*Math.PI*.75-Math.PI*.1), sn=ss(b,.72,1.12);
    M.setPose(C,{spine:[.2+.1*sn,0,0],chest:[.16+.05*sn,0,0],neck:[.06,0,0],head:[.02-.2*sn,0,.08-.05*sn],hipL:[-.62,0,0],knL:[.75,0,0],anL:[.3,0,0],hipR:[-.42,0,0],knR:[.6,0,0],anR:[.3,0,0],shL:[-.9,0,-.12],elL:[-1.2,0,0],shR:[-1.0,0,.1],elR:[-1.5,0,0]});
    C.root.position.set(0,0,0); C.root.updateWorldMatrix(true,true);
    const ch=C.glowPos.getWorldPosition(V(0,0,0)); 
    M.ikArm(C,'L',V(ch.x+.16-.03*sn,TOP+.20,ch.z+.10),{pole:[.25,.12,-1],hand:[.3,0,0]}); M.ikArm(C,'R',V(ch.x-.09,TOP+.06,ch.z+.2),{pole:[.6,-.1,.8],hand:[.3,0,0]});
    C.face({blink:1,smile:lerp(.5,1,sn),brow:.25,mouth:0,lookX:0,lookY:0}); C.setGlow(.55+.3*br*(.6+.4*sn)+.1*sn);
    // 被子随呼吸起伏
    const p=st.Q.geometry.attributes.position,a=st.q0; const x0=ch.x+.02; for(let i=0;i<p.count;i++){const u=(a[i*3]/1.42+.5),v=a[i*3+2]/1.34; const x=x0+u*1.16, z=-.08+v*1.34; const c=lerp(.05,-.05,smooth(u))+.05*Math.sin(u*3), wd=.35+.1*Math.sin(u*2.6); const body=Math.exp(-Math.pow(Math.abs(z-c)/(z<c?wd*1.35:wd),3.2)); const H=lerp(.29,.17,smooth(u*1.05))+.03*Math.sin(u*7+1); let y=TOP+.045+body*(H+.016*br*(1-u))+.014*Math.sin(u*17+v*9)*(.4+body*.6)+.011*Math.sin(v*21-u*6)+.008*noise1(u*9+v*13,4); const ed=smooth((Math.abs(z+.1)-.5)/.1); y=lerp(y,TOP-.22-.03*Math.sin(u*14),ed); y-=.075*Math.pow(1-clamp(u/.05),2); p.setXYZ(i,x+(.02*Math.sin(v*11)+.012*Math.sin(v*23+1))*Math.pow(1-u,6),y,z+(z>.38?.05*ed+.012*Math.sin(u*19)*ed:0))} p.needsUpdate=true; st.Q.geometry.computeVertexNormals();
    st.roll.visible=false;
    st.dust.update(t); st.nlp.intensity=1.2+.1*br;
    cam(ctx.camera,[lerp(-.6,-.66,b/2),lerp(1.2,1.16,b/2),lerp(1.92,1.82,b/2)],[-.84,.63,-.05],32); handheld(ctx.camera,t,.006,7);
  }}};
const st0={};
