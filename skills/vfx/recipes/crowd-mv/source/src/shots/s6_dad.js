import * as THREE from 'three';
import {clamp,lerp,seg,ss,outBack,outCubic,kf,cam,handheld,mat,mesh,V,rng} from '../util.js';
import {addLights,practical} from '../look.js'; import {makeHero} from '../chars.js'; import * as M from '../motion.js';
import {makeSky,makeStreet} from '../city.js'; import {makeDust} from '../fx.js';
import {rb,cyl,ball,G,plant,mug,at} from './_s6.js';
const H=2.5, SL=.1, N=27; // 门洞高、门片高
export const shots={ s6_dad:{ mb:4,
  cues:[{b:0,what:'切：爸爸把卷帘门往上推',sfx:'wheel',cut:true},{b:1,what:'卷帘门哗啦到顶，晨光灌满铺子',sfx:'clunk'}],
  build(ctx){ const s=ctx.scene, L=addLights(s,'morning',{target:[0,.6,-.6],size:5,dir:[1.6,3.4,5.2],key:1.5,hemi:.5}); s.fog=new THREE.Fog(0xffdcae,14,90);
    makeSky(s,{time:'morning',sunDir:[1.6,1.4,6]});
    try{const st=makeStreet({kind:'old',len:46,seed:21,time:'morning',width:9});st.group.position.set(-.6,-.06,1.6);s.add(st.group)}catch(e){console.error('street',e)}
    ctx.camera.near=1; const DW=1.16; const steel=new THREE.MeshStandardMaterial({color:0xaab0b5,roughness:.32,metalness:.75}),dark=mat(0x4a4d52),wall=mat(0xd9c8ac),wood=mat(0xa87445);
    s.add(rb(5,.1,5,.01,0x9a9286,0,-.05,-2.1,false),rb(6,.12,1.6,.02,0xa59d92,0,-.07,.9,false));
    s.add(rb(.14,3.1,5,.01,wall,-2.05,1.5,-2.2),rb(.14,3.1,5,.01,wall,2.05,1.5,-2.2),rb(4.4,.14,5,.01,0xcbbba2,0,3.05,-2.2),rb(.86,3.1,.2,.02,wall,-1.63,1.5,.06),rb(.86,3.1,.2,.02,wall,1.63,1.5,.06),rb(4.2,.62,.2,.02,wall,0,2.8,.06));
    const drum=cyl(.16,.16,2.5,steel,0,2.66,-.14); drum.rotation.z=Math.PI/2; s.add(drum); s.add(rb(.07,2.6,.1,.01,dark,-DW-.03,1.25,-.03),rb(.07,2.6,.1,.01,dark,DW+.03,1.25,-.03));
    // 门片
    const slats=[]; const sg=new THREE.CylinderGeometry(SL*.56,SL*.56,2.3,14); for(let i=0;i<N;i++){const o=G(mesh(new THREE.BoxGeometry(2.3,SL*1.02,.006),steel,0,0,0)); const c=mesh(sg,steel,0,0,0); c.rotation.z=Math.PI/2; c.scale.set(1,1,.4); c.receiveShadow=false;c.castShadow=false; o.add(c); s.add(o); slats.push(o)}
    const bar=G(rb(2.32,.07,.05,.015,0x5a5f66,0,0,0),rb(.26,.035,.06,.015,0xd9734f,-.3,-.01,.045),rb(.26,.035,.06,.015,0xd9734f,.3,-.01,.045)); s.add(bar);
    // 工具墙（左右两面都挂满）
    const red=mat(0xd2543a,{roughness:.4}),yel=mat(0xe7ae3a,{roughness:.4}),blu=mat(0x3f7396,{roughness:.4});
    const wrench=(l,m=steel)=>{const g=G(rb(.03,l,.014,.006,m,0,0,0));const a=mesh(new THREE.TorusGeometry(.03,.012,8,16,4.6),m,0,l/2+.025,0);a.rotation.z=-.75;const c=mesh(new THREE.TorusGeometry(.024,.011,8,18),m,0,-l/2-.02,0);g.add(a,c);return g};
    const driver=(l,m)=>G(cyl(.017,.021,.11,m,0,l/2,0,12),cyl(.006,.006,l,steel,0,-.02,0,8));
    const hammer=m=>G(cyl(.014,.017,.34,wood,0,-.05,0,10),rb(.15,.045,.045,.012,m,0,.13,0));
    const plier=m=>{const g=G();[-1,1].forEach(k=>{const a=rb(.02,.2,.018,.008,m,k*.026,-.07,0);a.rotation.z=k*.16;const c=rb(.018,.09,.018,.006,steel,k*.01,.075,0);c.rotation.z=-k*.12;g.add(a,c)});return g};
    const saw=()=>G(rb(.4,.075,.006,.003,steel,.05,0,0),rb(.13,.12,.03,.02,yel,-.2,0,0));
    const tyre=(r,m=mat(0x33353a))=>{const g=G(mesh(new THREE.TorusGeometry(r,.05,12,32),m,0,0,0),mesh(new THREE.TorusGeometry(r-.05,.013,8,32),steel,0,0,0),mesh(new THREE.SphereGeometry(.035,12,8),steel,0,0,0));for(let i=0;i<14;i++){const c=cyl(.0025,.0025,r-.05,steel,0,0,0,5);const p=new THREE.Group();c.position.y=(r-.05)/2;p.add(c);p.rotation.z=i/14*6.283;g.add(p)}return g};
    for(const sd of [-1,1]){const bd=G(rb(2.9,1.35,.03,.01,sd<0?0xc79a62:0xc79a62,0,1.75,0,false)); const q=rng(sd+9); let i=0;
      for(let row=0;row<3;row++)for(let x=-1.3;x<1.3;){const k=q()*6|0;const y=2.2-row*.44;let o,w; if(k<2){o=wrench(.2+q()*.12);w=.12}else if(k===2){o=driver(.16+q()*.08,[red,yel,blu][i%3]);w=.09}else if(k===3){o=hammer(i%2?dark:red);w=.2}else if(k===4){o=plier([red,blu,yel][i%3]);w=.14}else{o=saw();o.rotation.z=.05;w=.42;if(x+w>1.3)break;o.position.x=.2}
        const h=G(o); h.position.set(x+w/2-(k===5?.0:0),y,.04); bd.add(h); x+=w+.05;i++}
      bd.position.set(sd*1.965,0,-1.85); bd.rotation.y=-sd*Math.PI/2; s.add(bd)}
    // 门两边朝里的墙：洞洞板，正对镜头
    for(const sd of [-1,1]){const bd=G(rb(.74,1.5,.025,.01,sd<0?0x5b8794:0xc79a62,0,0,0,false));const L2=[[wrench(.3),-.27,.42],[wrench(.24),-.15,.45],[wrench(.18),-.05,.48],[hammer(red),.13,.44],[plier(red),.29,.46],[driver(.2,yel),-.28,-.02],[driver(.17,red),-.19,-.02],[driver(.2,blu),-.1,-.02],[driver(.15,yel),-.02,-.02],[plier(blu),.12,.0],[plier(yel),.27,.0],[saw(),.02,-.34],[wrench(.26,red),-.26,-.55],[hammer(dark),-.08,-.56],[wrench(.22),.12,-.56],[driver(.18,red),.25,-.55]];L2.forEach(([o,x,y])=>{const h=G(o);h.position.set(sd<0?x:-x,y,.035);bd.add(h)});bd.position.set(sd*1.62,1.62,-.06);bd.rotation.y=Math.PI;s.add(bd)}
    // 工作台、轮胎、工具箱、修好的小推车轮
    const bench=G(rb(.62,.06,2.4,.015,wood,0,.84,0),rb(.05,.82,.05,.01,dark,-.24,.41,1.1),rb(.05,.82,.05,.01,dark,.24,.41,1.1),rb(.05,.82,.05,.01,dark,.24,.41,-1.1),rb(.56,.04,2.2,.01,wood,0,.3,0)); s.add(at(bench,-1.62,0,-1.7));
    s.add(at(G(rb(.3,.2,.46,.03,red,0,.1,0),rb(.05,.04,.26,.015,dark,0,.235,0)),-1.6,.87,-1.15),at(mug(0xf1e4cf),-1.5,.87,-.78),at(plant(3,1.15,0x7f9a8c),-1.68,.87,-.52));
    const vise=G(rb(.12,.1,.16,.02,blu,0,.06,0),rb(.13,.07,.05,.01,blu,0,.14,-.05),rb(.13,.07,.05,.01,blu,0,.14,.06)); s.add(at(vise,-1.42,.87,-1.75));
    for(let i=0;i<4;i++){const y=tyre(.3);y.rotation.x=Math.PI/2;y.position.set(1.5+(i%2)*.04,.07+i*.105,-.75);s.add(y)}
    const w1=tyre(.31);w1.position.set(1.84,.36,-1.75);w1.rotation.y=Math.PI/2-.12;s.add(w1); const w2=tyre(.24);w2.position.set(1.2,2.72,-.75);w2.rotation.y=.25;s.add(w2);const w3=tyre(.24);w3.position.set(-1.15,2.72,-.6);w3.rotation.y=-.2;s.add(w3);
    // 前景：架子上一只车轮挡一角
    const fg=tyre(.34); fg.position.set(1.02,.42,-2.25); fg.rotation.y=-.35; s.add(fg);
    const d=makeHero('dad'); s.add(d.root); d.setGlow(1);
    const fill=practical(s,[-.7,1.75,-1.7],0xffcf96,0,5.5), fill2=practical(s,[.9,2.2,-2.6],0xffd9ae,0,6);
    const dust=makeDust(s,{box:[3,2.4,3],n:110,seed:3,size:.014}); dust.group&&dust.group.position.set(0,0,-1.2);
    return {look:{...L.look,exposure:.95,bloom:.55},L,d,slats,bar,fill,fill2,dust}},
  update(st,b,ctx){ const t=b*ctx.spb,C=st.d;
    // 0~.72 用手推，之后一甩，门自己哗啦卷到顶（第 1 拍）
    const top=1.93,hi=2.46, yh=lerp(.98,top,1-Math.pow(1-clamp(b/.72),1.5)); const y=b<.72?yh:b<1?lerp(top,hi,outCubic((b-.72)/.28)*.35+(b-.72)/.28*.65):hi-.035*Math.exp(-(b-1)*4)*Math.abs(Math.sin((b-1)*14));
    st.slats.forEach((o,i)=>{const yy=y+.08+i*SL; o.visible=yy<H+.1; o.position.set(0,yy,-.02)}); st.bar.position.set(0,y+.02,-.02);
    const u=ss(yh,.98,top), dn=ss(b,.86,1.3);
    M.setPose(C,{y:lerp(.93,1,ss(u,0,.7)),off:[0,0],hips:[lerp(.12,0,u),0,0],spine:[lerp(.26,-.05,u),0,0],chest:[lerp(.14,-.08,u),0,0],neck:[lerp(-.1,-.05,u),0,0],head:[lerp(-.05,-.02,u)-.14*ss(b,.6,1)+.16*ss(b,1.05,1.5),lerp(0,.1,ss(b,1.05,1.6)),0],hipL:[lerp(-.36,-.04,u),0,.1],knL:[lerp(.5,.03,u),0,0],anL:[lerp(-.2,0,u),0,0],hipR:[lerp(-.36,.05,u),0,-.1],knR:[lerp(.5,.02,u),0,0],anR:[lerp(-.2,0,u),0,0]});
    C.root.rotation.set(0,Math.PI,0); C.root.position.set(0,0,lerp(.86,.32,ss(u,0,.85))); C.root.updateMatrixWorld(true);
    // 贴地
    const a1=C.j.anL.getWorldPosition(V(0,0,0)),a2=C.j.anR.getWorldPosition(V(0,0,0)); C.root.position.y+=C.dim.footH-Math.min(a1.y,a2.y); C.root.updateMatrixWorld(true);
    // 面朝 -Z：他的左手在世界 -X
    for(const [sd,x] of [['L',-.3],['R',.3]]) M.ikArm(C,sd,V(x*lerp(1,1.35,ss(b,.72,1)),yh-.02+.03*ss(b,.72,.95),.045).lerp(V(Math.sign(x)*.27,.99,.3),dn).add(V(Math.sign(x)*.12*Math.sin(Math.PI*dn),0,.04*Math.sin(Math.PI*dn))),{pole:[Math.sign(x)*1,-.4+.5*dn,.35+.35*dn],hand:[lerp(-.5*u,.2,dn),0,0]});
    C.face({smile:lerp(.1,1,ss(b,.6,1.2)),brow:lerp(-.1,.6,u),lookY:lerp(.5,.1,ss(b,1,1.4)),lookX:0,blink:clamp(1-Math.abs(b-1.25)/.12),mouth:.35*ss(b,.9,1.2)}); C.setGlow(1+.12*ss(b,.8,1.1));
    st.L.hemi.intensity=lerp(.28,1.15,u); st.fill.intensity=lerp(.8,6.5,u); st.fill2.intensity=lerp(.3,4,u); st.dust.update(t);
    cam(ctx.camera,[lerp(.5,.42,b/2),lerp(1.05,1.15,b/2),lerp(-2.85,-2.7,b/2)],[.0,lerp(1.2,1.33,ss(b,0,1.2)),0],37); handheld(ctx.camera,t,.008,4);
  }}};
