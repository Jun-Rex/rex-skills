// 第 2 段 阿姨：天没亮推早点车上坡，轮子歪了，肩膀顶上去，还是往回滑，拿身子顶住。
import * as THREE from 'three';
import {kf,seg,ss,outCubic,inCubic,outBack,lerp,clamp,smooth,cam,handheld,mat,mesh,canvasTex,V,noise1,hash} from '../util.js';
import {addLights,practical,spot} from '../look.js';
import {makeHero} from '../chars.js';
import {P,setPose,addPose,ikArm,ikLeg,breathe} from '../motion.js';
import {makeSky,makeSlope,makeCart} from '../city.js';
import {makeSteam} from '../fx.js';

const LEN=26,RISE=4.2,Z0=11;
export const shots={s2_slope:{
  mb:b=>(b>2.9&&b<3.3)||(b>5&&b<6.6)?3:1,
  cues:[{b:0,what:'阿姨推车上坡，一步',sfx:'step'},{b:1,what:'一步，慢了',sfx:'step'},{b:2,what:'切：轮子特写',sfx:'step',cut:true},{b:3,what:'一个轮子歪掉卡死',sfx:'clunk'},{b:4,what:'切：她把肩膀顶上去',sfx:'cloth',cut:true},{b:5,what:'肩膀发力再推',sfx:'thud'},{b:6,what:'推不动，车往回滑',sfx:'wheel'},{b:6.5,what:'用身子顶住，喘气',sfx:'breath'}],
  build(ctx){
    const S=ctx.scene;const L=addLights(S,'night_out',{target:[0,2.6,Z0],size:6,dir:[-5,8,4],key:1.15,hemi:1.1});L.look={...L.look,exposure:1.14,bloom:.45,sat:.84,warm:-.25,vig:.4};
    const sky=makeSky(S,{time:'predawn'});const sl=makeSlope({len:LEN,rise:RISE,width:9,time:'predawn'});S.add(sl.group);
    // 水泥防滑坡面：一圈圈防滑环、补丁、裂缝、油渍
    const ct=canvasTex(1024,1024,(g,w,h)=>{g.fillStyle='#6d7a8c';g.fillRect(0,0,w,h);for(let i=0;i<2600;i++){const v=hash(i,1);g.fillStyle=v>.5?`rgba(210,218,226,${.03+.07*hash(i,2)})`:`rgba(24,28,36,${.03+.09*hash(i,2)})`;const r=1+hash(i,3)*4;g.fillRect(hash(i,4)*w,hash(i,5)*h,r*1.6,r)}
      for(let i=0;i<9;i++){const x=hash(i,11)*w,y=hash(i,12)*h,r=40+hash(i,13)*110;const G=g.createRadialGradient(x,y,4,x,y,r);G.addColorStop(0,'rgba(30,34,42,.30)');G.addColorStop(1,'rgba(30,34,42,0)');g.fillStyle=G;g.fillRect(x-r,y-r,2*r,2*r)}
      g.fillStyle='rgba(96,104,114,.9)';g.fillRect(120,300,210,150);g.fillStyle='rgba(150,156,162,.5)';g.fillRect(620,700,260,120);
      const n=18,c=w/n;for(let i=0;i<n;i++)for(let j=0;j<n;j++){const x=(i+.5+(j%2)*.5)%n*c,y=(j+.5)*c,wear=.35+.65*hash(i+j*31,17);g.lineWidth=7;g.strokeStyle=`rgba(22,27,36,${.62*wear})`;for(const dx of[0,-w]){g.beginPath();g.arc(x+dx,y,c*.36,0,7);g.stroke()}g.lineWidth=2.5;g.strokeStyle=`rgba(214,224,236,${.30*wear})`;for(const dx of[0,-w]){g.beginPath();g.arc(x+dx,y+4,c*.36+2,0,7);g.stroke()}}
      g.fillStyle='rgba(20,24,32,.6)';g.fillRect(0,0,w,6);
      g.strokeStyle='rgba(22,26,34,.7)';g.lineWidth=2.5;for(let c=0;c<3;c++){g.beginPath();let x=hash(c,21)*w,y=0;g.moveTo(x,y);while(y<h){y+=26+hash(y|0,c)*30;x+=(hash(y|0,c+5)-.5)*46;g.lineTo(x,y)}g.stroke()}});
    ct.wrapS=ct.wrapT=THREE.RepeatWrapping;const rl=Math.hypot(LEN,RISE);ct.repeat.set(7.3/1.9,rl/1.9);
    const rd=mesh(new THREE.PlaneGeometry(7.3,rl),new THREE.MeshStandardMaterial({map:ct,roughness:.86}),sl.roadX??-.75,RISE/2+.011,LEN/2,false);rd.rotation.x=-Math.PI/2-Math.atan2(RISE,LEN);S.add(rd);
    const K=makeCart();S.add(K.group);K.setWheel('ok');
    const C=makeHero('aunt');S.add(C.root);
    const st={look:L.look,L,sl,K,C,sky,H:z=>sl.heightAt(z)};
    st.ang=Math.atan2(RISE,LEN);
    st.lamp=practical(S,[0,0,0],0xffd9ac,2.4,3.2);st.face=spot(S,[-3.2,st.H(Z0)+2.6,Z0+1.4],[0,st.H(Z0)+.7,Z0-.8],0xc4d6ff,26,.55,.7,9);
    st.gc=L.hemi.groundColor.getHex();st.warm=practical(S,[2.2,st.H(Z0+2)+3.2,Z0+4.5],0xffd2a0,1.3,8);
    st.steam=makeSteam(S,{pos:[0,0,0],size:.62,n:24,seed:4,op:.42,color:0xfff0dc});
    K.group.updateMatrixWorld(true);const lp=o=>{const v=new THREE.Vector3();o.getWorldPosition(v);return v};
    st.wr=K.wheelR;st.hz=lp(K.handle.L).z;st.hx=Math.abs(lp(K.handle.L).x);
    st.top=.95;
    return st;
  },
  update(st,b,ctx){
    const{K,C,H,ang}=st,t=b*ctx.spb;
    // 车走过的距离
    const s=kf(b,[[0,0],[.75,.42],[1,.46],[1.8,.76],[2,.79],[2.85,.99],[3,1.0],[3.12,.965],[5,.965],[5.45,1.09],[5.75,1.09],[6.45,.80],[6.6,.825],[8,.81]],b<5?smooth:(b<5.75?outCubic:smooth));
    const cz=Z0+s;K.group.position.set(0,H(cz)+.014,cz);
    const brk=b>=3;const bk=outBack(seg(b,3,3.22),2.2);const shake=(b>5&&b<6.6?.006*Math.sin(b*46)*Math.sin(Math.PI*seg(b,5,6.6)):0)+(b>3&&b<3.8?.02*Math.exp(-(b-3)*6)*Math.sin((b-3)*30):0);
    K.group.rotation.set(-ang+shake,0,shake*.6);
    K.group.updateMatrixWorld(true);
    // 轮子：按路程滚；b=3 右后轮歪掉、卡死，车身往那边一沉
    const W=K.wheels,R=st.wr,BW='rr';const bv=brk?bk:0;for(const k in W){const w=W[k];const roll=(k===BW?Math.min(s,1):s)/R;w.rotation.order='YZX';w.rotation.set(roll,k===BW?-.26*bv:0,k===BW?.46*bv:0);if(k===BW)w.position.set(-.04*bv,-.012*bv,0)}
    K.body.rotation.set(-.028*bv,0,.062*bv);K.body.position.y=-.02*bv;K.group.updateMatrixWorld(true);
    const A=C.dim.footH,on=(x,z,h=0)=>V(x,H(z)+A*.96+h,z);
    const hd=n=>K.handle[n].getWorldPosition(new THREE.Vector3());const hl=hd('L'),hr=hd('R');const bz=(hl.z+hr.z)/2,by=(hl.y+hr.y)/2,B0=Z0+st.hz;
    const gl=kf(b,[[0,.26],[3,.26],[3.3,.17],[5,.2],[5.5,.34],[6.4,.15],[8,.12]])+.012*Math.sin(t*6);const F=C.root.position;
    if(b<4){ // 双手推把，身子往前压，一步比一步慢
      const push=.5+.5*Math.sin((b%1)*Math.PI*2-1);const lean=.50+.06*push+ss(b,3.1,3.6)*.06;const rz=bz-.62;const rock=.05*Math.sin(b*Math.PI);
      C.root.rotation.set(0,0,0);F.set(0,H(rz)-.02,rz);
      setPose(C,addPose(P(C,'stand'),{y:.93,off:[rock*.5,0],hips:[lean*.42,rock,rock*.5],spine:[lean*.40,0,-rock*.4],chest:[lean*.18,-rock,0],neck:[-.20,-.24,0],head:[-.24+.30*ss(b,3.05,3.4),-.36-.12*ss(b,3.1,3.5),0]},1));breathe(C,t,1.2);
      const stp=(b0,b1,z0,z1)=>{const k=seg(b,b0,b1);return[lerp(z0,z1,smooth(k)),.07*Math.sin(Math.PI*k),.5*(1-k)*Math.sin(Math.PI*k)]};
      const Lz=b<1.2?stp(.35,1,B0-.95,B0-.28):stp(2.35,3,B0-.28,B0+.18),Rz=b<.2?[B0-.55,0,0]:stp(1.3,2,B0-.55,B0+.0-.02);
      ikLeg(C,'L',on(.12,Lz[0],Lz[1]),{pole:[.25,0,1],foot:Lz[2]+.0-st.ang});ikLeg(C,'R',on(-.12,Rz[0],Rz[1]),{pole:[-.25,0,1],foot:Rz[2]-st.ang});
      ikArm(C,'L',hl,{pole:[.8,-.7,-.1]});ikArm(C,'R',hr,{pole:[-.8,-.7,-.1]});
      C.face({blink:.4+(b>3&&b<3.3?-.4:0),lookX:-.5*ss(b,3.1,3.4),lookY:-.5*ss(b,3.1,3.5),brow:-.55,smile:-.45,mouth:.25+.12*push});
    }else{ // 左肩顶住横把，脸朝镜头，整个身子压上去
      const near=ss(b,4,4.7),pant=b>6.4?Math.sin((b-6.4)*Math.PI*2)*ss(b,6.4,6.8):0;const strain=ss(b,4.8,5.05)*(1-ss(b,5.85,6.3));
      const th=-1.12,al=lerp(.20,.50,near)+.13*strain-.05*ss(b,6.6,7.4);
      C.root.rotation.set(al,th,0,'XYZ');F.set(0,H(bz-.5),bz-.55);
      setPose(C,addPose(P(C,'stand'),{y:.86,hips:[.06,0,0],spine:[.12+.018*pant+.05*strain,0,.06],chest:[.08-.02*pant,0,.05],neck:[.02,0,-.12],head:[-.10-.06*strain+.20*ss(b,6.4,7.2)-.05*pant,.10,-.16-.05*strain]},1));breathe(C,t,b>6.3?2.4:1.2);
      C.root.updateWorldMatrix(true,true);const sh=C.j.shL.getWorldPosition(new THREE.Vector3());
      // 肩头贴住横把；差多少挪多少
      F.x+=(.05-sh.x);F.z+=(bz-.115-.16*(1-near)-sh.z);F.y+=clamp(by+.03+.05*(1-near)-sh.y,-.5,.3);
      const sl=Math.min(0,s-.965);
      const lift=.05*Math.sin(Math.PI*seg(b,4,4.5));const f1=B0+.965-.70+sl*.95,f2=B0+.965-1.10+sl*.85;
      C.root.updateWorldMatrix(true,true);
      ikLeg(C,'L',on(.02,f1,lift),{pole:[-1,0,.5],foot:-st.ang*.4});ikLeg(C,'R',on(-.04,f2),{pole:[-1,0,.4],foot:.18});
      // 脚掌踩平在坡面上（身子是斜的，脚不能跟着斜）
      const flat=(n,yaw,tip)=>{const j=C.j[n];C.root.updateWorldMatrix(true,true);const pq=j.parent.getWorldQuaternion(new THREE.Quaternion()).invert();j.quaternion.copy(pq.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(-st.ang,0,0)).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(0,yaw,tip,'YZX')))))};
      flat('anL',-.75,0);flat('anR',-1.15,0);
      const k2=ss(b,4.05,4.6);const pL=K.body.localToWorld(V(-.12,.80,-.80));ikArm(C,'L',hl.clone().lerp(pL,k2),{pole:[-.4,-1,-.2]});ikArm(C,'R',hr.clone().add(V(-.02,0,-.01)),{pole:[-.5,-.9,-.5]});
      C.face({blink:Math.min(1,.15+.8*strain+(b>7.1&&b<7.35?1:0)),lookX:.55,lookY:-.85,brow:-.55-.35*strain,smile:-.5,mouth:strain>.3?.16:.30+.28*Math.max(0,pant)});
    }
    C.setGlow(gl);const cu=b>=2&&b<4;if(cu)C.light.intensity*=.2;st.warm.intensity=cu?.2:1.3;st.L.hemi.groundColor.set(cu?0x2c3442:st.gc);
    // 灯、蒸汽
    const top=K.group.localToWorld(V(0,st.top+.75,0));st.lamp.position.copy(top);st.lamp.intensity=(st.lamp0??=st.lamp.intensity)*(b>=2&&b<4?.35:1);K.anchors.steam.getWorldPosition(st.steam.group.position);st.steam.update(t,1);
    (st.pools??=(()=>{const L=[];st.sl.group.traverse(o=>{if(o.material&&o.material.transparent&&o.material.blending===THREE.AdditiveBlending)L.push(o)});return L})()).forEach(o=>o.visible=!cu);
    const c=ctx.camera,h=H(cz);
    if(b<2){const k=seg(b,0,2);cam(c,[-2.75,h+1.30,cz+1.0-.12*k],[.05,h+.68,cz-.88],29);handheld(c,t,.012,1)}
    else if(b<4){const k=seg(b,2,4);const p=K.group.localToWorld(V(-.44,0,-.52));const j=b>=3?.02*Math.exp(-(b-3)*5)*Math.sin((b-3)*32):0;cam(c,[p.x-.96+.08*k,p.y+.24+j,p.z+.56],[p.x+.08,p.y+.125+j,p.z-.13],36);handheld(c,t,.006,2)}
    else{const k=seg(b,4,8);const hz0=Z0+.95+st.hz;cam(c,[-2.55+.2*k,h+.80,hz0+.30],[.05,h+.60,hz0-.16],37,-.02*k);handheld(c,t,.012,3)}
  }
}};
