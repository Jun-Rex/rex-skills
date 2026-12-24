import * as THREE from 'three';
import {kf,seg,ss,outBack,cam,handheld,mat,mesh,V,lerp,clamp,noise1,pulse} from '../util.js';
import {addLights,practical,spot} from '../look.js';
import {makeHero} from '../chars.js';
import {P as PO,setPose,addPose,ikArm,lookAt,breathe} from '../motion.js';
import {makeSpark,flyLight,makeDust,glowSprite} from '../fx.js';
import {makeKidRoom,makeLibrary} from '../rooms.js';
import {rbox,liveMap,screenMat,callPhone,bubbleTex,pen,drawLines,liveCanvas,notebook,ndc} from './_s3c.js';
const FOV=30, smoothB=x=>x*x*(3-2*x);
function sit(C,seat,pose,dy=.09){setPose(C,pose);C.root.position.set(seat.x,0,seat.z);C.root.rotation.set(0,0,0);C.root.position.y=seat.y+dy-C.j.hips.position.y;C.root.updateMatrixWorld(true)}
const wp=(o)=>o.getWorldPosition(new THREE.Vector3());
export const shots={ s3_lesson:{ mb:1,
  cues:[{b:0,what:'大学生在手机连线里给孩子画线段图',sfx:'tap'},{b:2,what:'切：左右两边同屏',sfx:'none',cut:true},{b:3,what:'孩子突然懂了，眼睛一亮',sfx:'ding'},{b:5,what:'大学生合手贴脸：快睡',sfx:'cloth'},{b:6,what:'光顺着屏幕到了孩子胸口（切孩子）',sfx:'sparkle',cut:true},{b:7,what:'孩子关台灯',sfx:'click'}],
  build(ctx){ const sc=ctx.scene; const S=new THREE.Group(),K=new THREE.Group(),X=new THREE.Group(); sc.add(S,K,X);
    // —— 大学生：图书馆角落
    const lib=makeLibrary(); S.add(lib.group); lib.setLights?.(.4); lib.setLamp?.(.62); if(lib.props?.open)lib.props.open.visible=false; const ls=lib.a.seat,ld=lib.a.desk; const Ls=addLights(S,'night_in',{target:[ls.x,1,ls.z],size:3,key:.8,hemi:.8});
    const st=makeHero('student'); S.add(st.root); st.bag(false);
    const lampS=practical(S,[ls.x+.55,ld.y+.42,ls.z+.62],0xffc684,.0,3); const rimS=spot(S,[ls.x-1.2,2.3,ls.z-1.3],[ls.x,1.1,ls.z],0x86a8ff,9,.7,.8,6);
    const paperC=liveCanvas(840,560); const paper=new THREE.Mesh(new THREE.PlaneGeometry(.33,.22),new THREE.MeshStandardMaterial({map:paperC.tex,roughness:.9})); paper.rotation.set(-Math.PI/2,0,Math.PI); paper.position.set(ls.x+.0,ld.y+.004,ls.z+.47); paper.receiveShadow=true; S.add(paper);
    const phS=callPhone({w:.125,h:.25}); phS.group.position.set(ls.x+.2,ld.y+.128,ls.z+.72); phS.group.rotation.set(-.14,Math.PI-.18,0,'YXZ'); S.add(phS.group); const phLS=practical(S,[ls.x+.17,ld.y+.2,ls.z+.6],0xbfd6ff,.17,1.2);
    const penS=pen(0x2f6fb0); S.add(penS);
    // —— 孩子：小书桌
    const kr=makeKidRoom(); K.add(kr.group); if(kr.props?.dadBag)kr.props.dadBag.visible=false; const ks=kr.a.seat,kd=kr.a.desk; const Lk=addLights(K,'night_in',{target:[ks.x,1,ks.z],size:3,key:.75,hemi:.85});
    const kid=makeHero('kid'); K.add(kid.root); kid.bag(false); const kl=kr.a.lamp||V(kd.x-.4,kd.y+.4,kd.z);
    const lampK=practical(K,[kl.x,kl.y-.02,kl.z-.05],0xffc27a,.25,3.2); const rimK=spot(K,[ks.x+1.1,2.1,ks.z-1.2],[ks.x,.95,ks.z],0x86a8ff,8,.7,.8,6);
    const phK=callPhone({w:.1,h:.2}); phK.group.position.set(ks.x-.17,kd.y+.1,ks.z+.6); phK.group.rotation.set(-.14,Math.PI+.2,0,'YXZ'); K.add(phK.group); const phLK=practical(K,[ks.x-.1,kd.y+.18,ks.z+.45],0xbfd6ff,.3,1.1);
    const nb=notebook(0x3f7fb8,.14,.2); nb.group.position.set(ks.x+.02,kd.y+.003,ks.z+.36); K.add(nb.group); const penK=pen(0xe2a02c); K.add(penK);
    // —— 画中画：机位和两块斜切的画
    const camS=new THREE.PerspectiveCamera(30,1,.05,200),camK=new THREE.PerspectiveCamera(30,1,.05,200),camP=new THREE.PerspectiveCamera(30,phS.w/phS.h,.05,200);
    const vis=(s,k,x)=>{S.visible=s;K.visible=k;X.visible=x}; const save={v:[true,false,false]}; const back=()=>vis(...save.v);
    const D=2, poly=(x0,x1,tl,tr,br,bl)=>{const g=new THREE.BufferGeometry();const q=[[tl,1],[tr,1],[br,-1],[bl,-1]];const p=[],u=[];for(const[x,y]of q){const v=ndc(x,y,FOV,16/9,D);p.push(v.x,v.y,v.z);u.push((x-x0)/(x1-x0),(y+1)/2)}g.setAttribute('position',new THREE.Float32BufferAttribute(p,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(u,2));g.setIndex([0,3,1,1,3,2]);return g};
    const pS=new THREE.Mesh(poly(-1,.1,-1.02,.09,-.09,-1.02),screenMat()),pK=new THREE.Mesh(poly(-.1,1,.1,1.02,1.02,-.08),screenMat()); X.add(pS,pK); pS.userData.live=pK.userData.live=true;
    const size=(w,h)=>[Math.round(w*.55),h]; liveMap(pS,sc,camS,size,()=>vis(true,false,false),back); liveMap(pK,sc,camK,size,()=>vis(false,true,false),back);
    liveMap(phS.live,sc,camP,(w,h)=>[Math.round(h*.36),Math.round(h*.36/phS.w*phS.h)],()=>vis(false,true,false),back);
    const e0=ndc(.095,1.05,FOV,16/9,D-.004),e1=ndc(-.085,-1.05,FOV,16/9,D-.004); const line=new THREE.Mesh(new THREE.PlaneGeometry(.009,e0.distanceTo(e1)),screenMat({color:new THREE.Color(1.6,1.05,.5)})); line.position.copy(e0).lerp(e1,.5); line.rotation.z=-Math.atan2(e0.x-e1.x,e0.y-e1.y); X.add(line);
    const bub=new THREE.Mesh(new THREE.PlaneGeometry(.86,.86*220/1024),screenMat({map:bubbleTex(WORDS.bubble,'#fff3dc','#0d0703'),transparent:true,depthTest:false})); bub.renderOrder=20; bub.material.color.setScalar(.85); X.add(bub);
    const spark=makeSpark(X,{color:0xffb45a,size:.05,light:false}); const sparkK=makeSpark(K,{color:0xffb45a,size:.05,light:false}); const dust=makeDust(K,{box:[1.6,1.2,1.2],n:40,seed:4,size:.006}); if(dust?.group)dust.group.position.set(ks.x,1.2,ks.z+.2);
    return {look:Ls.look,S,K,X,vis,save,Ls,Lk,st,kid,ls,ld,ks,kd,kr,lib,lampS,lampK,lampK0:lampK.intensity,paperC,penS,penK,phS,phK,nb,camS,camK,camP,bub,spark,sparkK,dust,kl,phLK} },
  update(s,b,ctx){ const t=b*ctx.spb,{ls,ld,ks,kd,st,kid}=s;
    // 大学生
    const sleep=ss(b,4.35,5)*(1-ss(b,7.6,8)); const bob=Math.max(0,Math.sin((b-5)*Math.PI))*.03*sleep;
    let pose=addPose(PO(st,'sitChair'),{spine:[.16,0,0],chest:[.12,0,0],neck:[.05,0,0],head:[.08,0,0]},1);
    pose=addPose(pose,{spine:[-.12*sleep,0,0],chest:[-.1*sleep,0,.03*sleep],neck:[-.02,0,-.16*sleep],head:[.03*sleep,.06*sleep,-(.3+bob)*sleep]},1); sit(st,ls,pose);
    const draw=kf(b,[[0,.12],[1.9,.74],[2.6,.86],[3.2,1]],k=>k); s.paperC.paint(draw.toFixed(3),(g,w,h)=>drawLines(g,w,h,draw));
    // 笔尖跟着线走
    const tx=draw<.55?lerp(70,760,clamp((draw-.18)/.32)):draw<.8?lerp(70,760,(draw-.55)/.25):415, ty=draw<.55?290:draw<.8?375:450;
    const pt=V(ls.x+.0-(tx/840-.5)*.33, ld.y+.012+Math.abs(noise1(b*6,2))*.004, ls.z+.47+(.5-ty/560)*.22);
    if(sleep<.02||true){ const gz=V(ls.x+.2,ld.y+.16,ls.z+.72); const look=b<2.5?0:ss(b,2.5,2.9); lookAt(st,pt.clone().lerp(gz,look),(1-sleep)*.55); }
    breathe(st,t,.6);
    const hdS=wp(st.j.head); const hand0=pt.clone().add(V(-.03,.075,-.055)); const chk=(sd)=>st.j.head.localToWorld(V(st.dim.headR*(.98+(sd<0?.18:0)),st.dim.headR*.62,.03+st.dim.headR*.28+sd*.01));
    const rT=hand0.clone().lerp(chk(1),sleep).add(V(0,Math.sin(sleep*Math.PI)*.05,Math.sin(sleep*Math.PI)*.1)), lT=V(ls.x+.2,ld.y+.03,ls.z+.36).lerp(chk(-1),sleep).add(V(0,0,Math.sin(sleep*Math.PI)*.06));
    ikArm(st,'R',rT,{pole:[-1,-.6,-.1]}); ikArm(st,'L',lT,{pole:[1,-.7,-.1]}); st.grip?.('R',.6*(1-sleep)); st.grip?.('L',.15);
    s.penS.position.copy(pt).add(V(-.012,.068,-.028)); s.penS.rotation.set(-.42,0,.2); s.penS.visible=sleep<.15; 
    if(sleep>=.15){s.penS.visible=true;s.penS.position.set(ls.x-.24,ld.y+.012,ls.z+.5);s.penS.rotation.set(0,.5,Math.PI/2)}
    st.face({blink:Math.max(sleep*.96*(b<6.4?1:1),pulse(b,2.6,.18)),lookX:b<2.5?.1:-.25*(1-sleep),lookY:b<2.5?-.6:-.1,brow:.35,smile:lerp(.3,.75,ss(b,2.9,3.5)),mouth:b<4.2?.12+.22*Math.abs(noise1(b*4,8)):0});
    st.setGlow(kf(b,[[0,.6],[4,.66],[5.1,.78],[5.6,.68],[8,.62]]));
    // 孩子
    const got=outBack(seg(b,2.9,3.35),2.2), done=ss(b,6,6.5), off=ss(b,6.35,6.98);
    let kp=addPose(PO(kid,'sitChair'),{spine:[.18,0,0],chest:[.1,0,0],neck:[.06,0,.03],head:[.08,.06,.12]},1);
    kp=addPose(kp,{spine:[-.2,0,0],chest:[-.12,0,0],neck:[-.1,0,-.03],head:[-.1,-.04,-.14]},got); const nod=(pulse(b,5.4,.22)+pulse(b,5.85,.22)+pulse(b,6.35,.2)*.6); kp=addPose(kp,{head:[.15*nod,0,0],neck:[.05*nod,0,0]},1);
    const rl=off*(1-ss(b,7.15,7.7)); kp=addPose(kp,{spine:[.12+.12*rl,0,.16*rl],chest:[.05,0,.1*rl],head:[-.1*rl,0,-.12*rl]},done); sit(kid,ks,kp); breathe(kid,t,.7);kid.j.head.rotation.x+=.0;
    const phP=V(ks.x-.17,kd.y+.14,ks.z+.6); const write=ss(b,3.5,3.8)*(1-ss(b,5,5.3)); lookAt(kid,phP.clone().lerp(V(ks.x,kd.y,ks.z+.36),Math.max(write,done*(1-off))).lerp(s.kl,off*.55*(1-ss(b,7.1,7.5))).lerp(V(ks.x-.1,kd.y+.35,ks.z+1),ss(b,7.1,7.5)),.5); kid.j.head.rotation.x+=.1*nod; kid.j.neck.rotation.x+=.04*nod; kid.root.updateMatrixWorld(true);
    const mouthP=kid.j.head.localToWorld(V(-.03,kid.dim.headR*.5,kid.dim.headR*.95+.03)); const wr=V(ks.x-.05-.035*((b*1.7)%1),kd.y+.04+.006*Math.sin(b*22),ks.z+.36+.02*Math.sin(b*3));
    const bite=1-ss(b,2.85,3.12); const cl=ss(b,5.95,6.2);
    let kR=wr.clone().lerp(mouthP.clone().add(V(-.04,-.05,.045)),bite); kR.y+=.05*Math.sin(Math.PI*bite)*(bite<1?1:0); kR.lerp(V(ks.x-.12,kd.y+.035,ks.z+.33),cl*(1-off));
    // 合本子：左手（+X 边）掀过去；b=6→6.5 合上。关灯：离灯近的那只手去够开关
    const lp=s.kr.props?.lamp; if(lp){s.lp0??=lp.position.clone(); lp.position.copy(s.lp0); if(b>=6)lp.position.add(V(.10,0,-.10))} const lampSide=s.kl.x>ks.x?1:-1; const sw=V(s.kl.x-lampSide*.05,Math.min(s.kl.y+.02,kd.y+.36),s.kl.z-.12).add(V(.075,0,0)); const nbk=1-ss(b,6.0,6.42);
    let kL=V(ks.x+.15,kd.y+.035,ks.z+.33);
    const flip=V(ks.x+.02-.13*Math.cos((1-nbk)*Math.PI),kd.y+.03+.13*Math.sin((1-nbk)*Math.PI),ks.z+.34); kR.lerp(flip,cl); 
    const reach=off*(1-ss(b,7.15,7.7)); if(lampSide>0)kL.lerp(sw,reach);else kR.lerp(sw,reach);
    ikArm(kid,'R',kR,{pole:[-1,-.7,-.1]}); ikArm(kid,'L',kL,{pole:[1,-.7,-.1]}); s.nb.set(nbk);
    if(b<5.3){const hp=wp(kid.handR); s.penK.position.copy(hp).add(V(-.008,-.02,.012)).lerp(mouthP.clone().add(V(-.02,-.025,.045)),smoothB(bite)); s.penK.rotation.set(lerp(-.4,-1.0,bite),0,lerp(.2,-.9,bite))}else{s.penK.position.set(ks.x+.22,kd.y+.012,ks.z+.45);s.penK.rotation.set(0,.4,Math.PI/2)}
    const wow=ss(b,2.9,3.05)*(1-ss(b,4,4.6)); kid.face({blink:Math.max(pulse(b,2.8,.12),pulse(b,4.4,.14),b>6?pulse(b,7.45,.2)*.9:0),lookX:b<2.9?.3:0,lookY:b<2.9?-.4:write>.5?-.5:.05,brow:b<2.9?-.5:lerp(.45,1,wow),smile:b<2.9?-.25:lerp(.7,.9,wow),mouth:b<2.9?.12:.55*wow});
    const arrive=ss(b,5.75,6.2); kid.setGlow(kf(b,[[0,.12],[2.9,.12],[3.15,.2],[5.7,.18],[6.05,1.15],[6.7,.85],[8,.82]]));
    const on=b<7?1:0; s.lampK.intensity=s.lampK0*on; s.kr.setLamp?.(on*.34); s.Lk.hemi.intensity=.47*(on?1:.75); 
    s.dust?.update?.(t); s.phLK.intensity=.14*(1-ss(b,6.1,6.4));
    // 机位
    const lk=s.look; const S1=b<2,S2=b>=2&&b<6;
    s.phS.live.userData.live=S1; s.phK.live.userData.live=false;
    const kc=V(ks.x-.12,1.0,ks.z+.2); s.camP.fov=34; s.camP.position.set(ks.x-.16,kd.y+.3,ks.z+1.0); s.camP.lookAt(ks.x-.02,.93,ks.z+.1);s.camP.updateProjectionMatrix();s.camP.updateMatrixWorld();
    if(S1){ s.save.v=[true,false,false]; const k=b/2; cam(ctx.camera,[ls.x+.5-.05*k,ld.y+.6-.05*k,ls.z+.1+.04*k],[ls.x+.1,ld.y+.07,ls.z+.59],33); handheld(ctx.camera,t,.008,3) }
    else if(S2){ s.save.v=[false,false,true]; const k=ss(b,2,6),a=(16/9)*.55; const hy=hdS.y;
      s.camS.aspect=a;s.camS.fov=lerp(33,30,k);s.camS.position.set(ls.x-.34,hy+.1,ls.z+1.8);s.camS.lookAt(ls.x+.05,hy+.0,ls.z);s.camS.updateProjectionMatrix();s.camS.updateMatrixWorld();
      s.camK.aspect=a;s.camK.fov=lerp(31,28,k);s.camK.position.set(ks.x+.26,kd.y+.44,ks.z+1.6);s.camK.lookAt(ks.x-.05,kd.y+.2,ks.z);s.camK.updateProjectionMatrix();s.camK.updateMatrixWorld();
      cam(ctx.camera,[0,0,0],[0,0,-1],FOV);
      const prj=(o,c,x0,x1)=>{const v=(o.isVector3?o.clone():wp(o)).project(c);return ndc(lerp(x0,x1,(v.x+1)/2),v.y,FOV,16/9,1.95)};
      const A=prj(st.glowPos,s.camS,-1,.1),B=prj(kid.glowPos,s.camK,-.1,1); const M=A.clone().lerp(B,.5).add(V(0,.1,.05)); const fk=ss(b,5.02,5.98); if(b>5)flyLight(s.spark,[A,prj(s.phS.group,s.camS,-1,.1),M,prj(s.phK.group,s.camK,-.1,1),B],fk,1.25);else s.spark.hide();
      const bk=outBack(seg(b,3.75,4.05),2); s.bub.visible=b>3.75; s.bub.scale.setScalar(Math.max(.001,bk)); s.bub.position.copy(ndc(-.48,-.56,FOV,16/9,1.9)); }
    else { s.save.v=[false,true,false]; const k=ss(b,6,8); cam(ctx.camera,[ks.x+.40-.05*k,kd.y+.44-.02*k,ks.z+1.5-.12*k],[ks.x-.06,kd.y+.19,ks.z+.05],32); handheld(ctx.camera,t,.008,5); lk.exposure=b<7?1.05:1.2; }
    if(b<6)lk.exposure=1.0; s.sparkK.hide(); s.phS.group.visible=true; s.phK.group.visible=true; if(S1)s.phK.group.visible=false; s.vis(...s.save.v);
  }}};
