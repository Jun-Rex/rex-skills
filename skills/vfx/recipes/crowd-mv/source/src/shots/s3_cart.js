// 扶一把·修车：爸爸路过，挽袖子，蹲下，把坏轮子装正，拧三下，一转就顺溜。光从他的手到车、再到阿姨手里。
import * as THREE from 'three';
import {clamp,lerp,seg,ss,kf,outBack,outCubic,pulse,V,cam,handheld,mat,mesh,noise1} from '../util.js';
import {addLights,practical} from '../look.js';
import {makeHero} from '../chars.js';
import {setPose,mixPose,addPose,P,walk,ikArm,lookAt,breathe} from '../motion.js';
import {makeSpark,sparkPath,makeSteam,makeDust,makeShaft} from '../fx.js';
import {makeSky,makeSkyline,makeSlope,makeCart} from '../city.js';

const _a=V(0,0,0),_b=V(0,0,0);
// 让掌心真的落到目标点：先反算手腕，再按掌心误差补两次
export function palmTo(C,side,p,o={}){ const h=side==='L'?C.handL:C.handR; const t=p.clone(); for(let i=0;i<3;i++){ ikArm(C,side,t,o); C.root.updateMatrixWorld(true); h.getWorldPosition(_a); t.add(_b.copy(p).sub(_a)); } }
const wp=(o,v)=>{o.updateWorldMatrix(true,false);return o.getWorldPosition(v||V(0,0,0))};
// 左右互换一个姿势（换另一条腿跪）
function mirror(p){ const q={...p}; const sw=(a,b)=>{const A=p[a]||[0,0,0],B=p[b]||[0,0,0];q[a]=[B[0],-B[1],-B[2]];q[b]=[A[0],-A[1],-A[2]]}; for(const n of ['sh','el','wr','hip','kn','an'])sw(n+'L',n+'R'); for(const n of ['hips','spine','chest','neck','head'])if(p[n])q[n]=[p[n][0],-p[n][1],-p[n][2]]; if(p.off)q.off=[-p.off[0],p.off[1]];
  if(p.feet){const f=p.feet,m=a=>a&&[-a[0],...a.slice(1)];q.feet={L:m(f.R),R:m(f.L)}} return q }
// 真能撸上去的袖子：把小臂那截袖子的顶点往手肘挤，底下露出小臂
function rollable(C,skin){ const D=C.dim,g=C.mesh.geometry,P0=g.attributes.position,col=g.attributes.color,sx=g.attributes.skinIndex,sw=g.attributes.skinWeight; const eyB=D.shoulderY-D.upArm, wyB=eyB-D.foreArm; const sets={L:[],R:[]};   const bi=n=>C.skel.bones.indexOf(C.j[n]);
  for(let i=0;i<P0.count;i++){ const x=P0.getX(i),y=P0.getY(i),z=P0.getZ(i),S=x>0?'L':'R',cx=(x>0?1:-1)*D.shoulderW/2; const r=Math.hypot(x-cx,z); if(y<wyB-.03||y>eyB+.02||r>.11||r<.03)continue; if(col.getX(i)>.4)continue; if(y<wyB+.002&&r<.04)continue; let kx=0,ks=0; for(let k=0;k<4;k++){const w=sw.getComponent(i,k),id=sx.getComponent(i,k); if(id===bi('el'+S)||id===bi('wr'+S))kx+=w; if(id===bi('sh'+S))ks+=w} if(kx<.01||kx+ks<.97)continue; sets[S].push([i,cx,x-cx,y,z]);
    if(y<eyB-.05){sx.setXYZW(i,bi('el'+S),0,0,0);sw.setXYZW(i,1,0,0,0)} }
  sx.needsUpdate=sw.needsUpdate=true;
  for(const S of ['L','R']){ const pts=[];for(let i=0;i<=12;i++){const t=lerp(.27,1,i/12);pts.push(new THREE.Vector2(lerp(.050,.034,t)+.006*Math.sin(Math.PI*Math.min(1,t*1.3)),-t*(D.foreArm+.012)))} const m=mesh(new THREE.LatheGeometry(pts,18),new THREE.MeshStandardMaterial({color:skin,roughness:.6,side:THREE.DoubleSide})); m.scale.z=1.04; C.j['el'+S].add(m); }
  return (kR,kL)=>{ for(const [S,k] of [['L',kL],['R',kR]]){ const top=eyB+.0,L=D.foreArm; for(const [i,cx,dx,y,z] of sets[S]){ const t=clamp((top-y)/L,0,1.12), t2=t*lerp(1,.34,k), end=clamp((t-.55)/.45); const gr=1+k*(.05+.13*Math.sin(end*Math.PI)*(1)+.05*Math.sin(t*22)*end); P0.setXYZ(i,cx+dx*gr,top-t2*L,z*gr); } } P0.needsUpdate=true; } }
// 阿姨袖套口收紧，别露出空筒子
export function closeCuffs(C){ const f=C.dim.foreArm; for(const S of ['L','R']){ const pts=[[.022,-.012],[.030,-.013],[.040,-.008],[.050,.002],[.055,.014]].map(a=>new THREE.Vector2(...a)); const m=mesh(new THREE.LatheGeometry(pts,24),new THREE.MeshStandardMaterial({color:0xb98ad6,roughness:.75,side:THREE.DoubleSide}),0,-f+.008,0); C.j['el'+S].add(m); } }
const PAL=0xffb45a, ZC=11.8, LEN=26, RISE=4.2;

export const shots={ s3_cart:{
  mb:b=>b>10.08&&b<10.8?8:b>=10.8&&b<11.5?5:(b>9.85&&b<=10.2)||(b>4.6&&b<5.1)?3:1,
  cues:[
    {b:0,what:'爸爸下车走过来，看见阿姨的车卡在坡上',sfx:'step'},{b:1,what:'他停下看一眼',sfx:'step'},
    {b:2,what:'挽袖子',sfx:'cloth',cut:true},{b:3,what:'另一只袖子一撸',sfx:'cloth'},{b:4,what:'单膝蹲下',sfx:'thud'},
    {b:5,what:'把歪轮子敲正装上',sfx:'clunk',cut:true},{b:6,what:'拧扳手第一下',sfx:'wheel'},{b:7,what:'拧扳手第二下',sfx:'wheel'},{b:8,what:'拧扳手第三下，拧紧',sfx:'clunk'},
    {b:9,what:'切到两个人',sfx:'none',cut:true},{b:10,what:'一转轮子，轮子顺溜地转起来，光从手上流进车里',sfx:'sparkle'},{b:11,what:'他拍拍车，阿姨笑了，光到她手里',sfx:'ding'}],
  build(ctx){ const S=ctx.scene;
    const L=addLights(S,'dawn',{target:[0,1,ZC],size:7,dir:[1.5,3.0,-7],key:2.3,hemi:3.1});
    makeSky(S,{time:'sunrise',sunDir:[1.2,1.5,-10]});
    S.fog.color.set(0xe9b98c); S.fog.near=7; S.fog.far=74; S.background.set(0xf0c698);
    const slope=makeSlope({len:LEN,rise:RISE,width:7.4,time:'sunrise'}); S.add(slope.group);
    makeSkyline(S,{time:'sunrise',seed:21,z:-70,width:170});
    const H=z=>slope.heightAt(z), ang=Math.atan2(H(ZC+1)-H(ZC-1),2);
    const cart=makeCart(); const rig=new THREE.Group(); rig.position.set(0,H(ZC),ZC); rig.rotation.x=-ang; rig.add(cart.group); S.add(rig);
    const dad=makeHero('dad'), aunt=makeHero('aunt'); aunt.apron&&aunt.apron(true); S.add(dad.root,aunt.root);
    const spark=makeSpark(S,{color:PAL,size:.062,light:.4});
    const steam=makeSteam(S,{pos:[0,H(ZC)+1.35,ZC-.1],size:.55,n:12,seed:5});
    const dust=makeDust(S,{box:[6,3,8],n:70,seed:8,size:.012}); if(dust&&dust.group)dust.group.position.set(0,H(ZC)+1.4,ZC);
    // 冷补光压在脸的暗面，暖的逆光勾边
    const fill=practical(S,[2.6,H(ZC)+2.2,ZC+3.6],0xffe2c4,14,9);
    // 扳手：环口套在轮心上，柄沿 -Z
    const wg=new THREE.Group(), me=new THREE.MeshStandardMaterial({color:0xb4bcc2,roughness:.32,metalness:.55}), WL=.27;
    { const a=mesh(new THREE.TorusGeometry(.034,.013,10,20),me); a.rotation.y=Math.PI/2; const h=mesh(new THREE.CapsuleGeometry(.0125,WL-.05,6,12),me,0,0,-WL/2-.02); h.rotation.x=Math.PI/2; h.scale.z=1; const g=mesh(new THREE.CapsuleGeometry(.0185,.10,6,14),mat(0xc8452f,{roughness:.5}),0,0,-WL+.04); g.rotation.x=Math.PI/2; const n=mesh(new THREE.CylinderGeometry(.022,.022,.05,6),me); n.rotation.z=Math.PI/2; wg.add(a,h,g,n); } S.add(wg);
    // 垫在车底的木墩和砖
    const base=new THREE.Group(); base.position.copy(rig.position); base.rotation.x=-ang; S.add(base);
    const jack=new THREE.Group(); jack.add(mesh(new THREE.BoxGeometry(.24,.10,.15),mat(0x9b5a42),0,.05,0),mesh(new THREE.BoxGeometry(.22,.10,.14),mat(0xa8654a),.01,.15,.005),mesh(new THREE.BoxGeometry(.20,.075,.13),mat(0xb48a58),0,.24,0)); jack.children[1].rotation.y=.16; jack.position.set(.26,0,-.24); base.add(jack);
    // 地上摊开的工具布
    const kit=new THREE.Group(); kit.add(mesh(new THREE.BoxGeometry(.42,.008,.26),mat(0x46566a),0,.004,0,false)); for(let i=0;i<4;i++){const q=mesh(new THREE.CapsuleGeometry(.009,.13+.02*i,4,8),i%2?me:mat(0xd08a3a),-.14+i*.09,.018,.01);q.rotation.x=Math.PI/2;q.rotation.z=.12*(i-1.5);kit.add(q)} kit.position.set(.98,0,.42); kit.rotation.y=.35; base.add(kit);
    // 轮子上的一圈光
    const ring=new THREE.Mesh(new THREE.TorusGeometry(.200,.011,8,48),new THREE.MeshBasicMaterial({color:new THREE.Color(PAL).multiplyScalar(2.6),transparent:true,opacity:0,depthWrite:false,blending:THREE.AdditiveBlending,toneMapped:false,fog:false})); ring.rotation.y=Math.PI/2; ring.renderOrder=6; S.add(ring);
    const wl2=practical(S,[0,0,0],PAL,0,2.2);
    closeCuffs(aunt); const sleeve=rollable(dad,0xcf9870);
    cart.setWheel('ok','rl'); aunt.grip&&aunt.grip('both',.3); dad.grip&&dad.grip('both',.38);
    return {look:{...L.look,warm:.52,bloom:.4,exposure:1.16},L,H,ang,cart,rig,dad,aunt,spark,steam,dust,fill,wg,slope,jack,kit,ring,wl2,wl:WL,sleeve,wr:cart.wheelR,hubX:.062,sideX:.43,topY:.90};
  },
  update(st,b,ctx){
    const {cart,rig,dad,aunt,H,ang,spark,wg}=st, t=b*ctx.spb, h0=H(ZC), c=ctx.camera;
    // —— 车：坏轮子歪着，b=5 敲正，之后垫起来一点，b=10 转
    const hold=cart.holders.rl, w=hold, wheel=cart.wheels.rl;
    const fix=b<4.95?0:outBack(seg(b,4.95,5.13),2.6), bad=1-fix, jack=ss(b,4.05,4.7)*(1-ss(b,11.45,11.75));
    const nudge=pulse(b,4.6,.3)*.10+pulse(b,4.25,.2)*.05;
    rig.rotation.set(-ang,0,.04*jack); rig.position.y=h0+.012*pulse(b,5.05,.16)-.012*pulse(b,11,.16);
    hold.rotation.set(0,.35*bad,-(.42-nudge)*bad); hold.position.x=.44+.03*bad; hold.position.y=st.wr-.012*bad;
    cart.body.rotation.set(-.055*.45*bad*(1-jack),0,-.054*bad*(1-jack)); cart.body.position.y=-.016*bad*(1-jack);
    const rb=Math.max(0,b-9.92), spin=-(rb<=0?0:6.5*rb/(1+.10*rb))*Math.PI*.62; wheel.rotation.x=.4+spin;
    st.jack.visible=st.kit.visible=b>=2;
    rig.updateMatrixWorld(true);
    const hub=w.localToWorld(V(st.hubX,0,0)), R=st.wr;
    // —— 爸爸
    const kx=hub.x+.64;
    if(b<2){ // 走过来，站住
      const d=kf(b,[[0,0],[1.45,1.55],[2,1.62]],k=>1-Math.pow(1-k,1.6)); const z=ZC-3.25+d;
      dad.root.position.set(1.34,H(z),z); dad.root.rotation.set(0,-.85*ss(b,1.35,2),0);
      const pw=walk(dad,d,{style:'dad'}); setPose(dad,mixPose(pw,P(dad,'stand'),ss(b,1.15,1.7)));
      const lk=V(.2,H(ZC-1)+.55,ZC-.7); dad.root.updateMatrixWorld(true); lookAt(dad,lk,.9*ss(b,.5,1.05)); breathe(dad,t,1);
      dad.face({blink:pulse(b,.45,.12),lookX:-.4*ss(b,.5,1),lookY:-.25*ss(b,.5,1),brow:-.25+.35*ss(b,1,1.5),smile:-.1+.15*ss(b,1.3,2),mouth:.12*ss(b,1,1.4)});
      st.sleeve(0,0);
    } else {
      const zc=hub.z+.02, kn=ss(b,3.28,4.02), sq=b>=4?-.02*Math.exp(-(b-4)*5)*Math.cos((b-4)*9):0;
      const X=lerp(hub.x+.78,kx,kn), y=H(zc);
      dad.root.position.set(X,y,zc-.03); dad.root.rotation.set(0,-Math.PI/2+.10+.22*(1-kn),0);
      const roll1=ss(b,2.05,2.95), roll2=ss(b,2.95,3.35);
      const std=addPose(P(dad,'stand'),{spine:[.10,0,0],neck:[.14,0,0],head:[.2,0,0]},1);
      const effort=pulse(b,5,.35)+pulse(b,6,.3)+pulse(b,7,.3)+pulse(b,8,.3);
      const lean=b<5?0:.05*effort;
      const kneel=addPose(mirror(P(dad,'kneelOne')),{spine:[.10+lean,0,0],neck:[.05,0,0],head:[.08,0,0]},1);
      const pz=mixPose(std,kneel,kn); setPose(dad,pz); dad.root.position.y+=sq; breathe(dad,t,.7); dad.root.updateMatrixWorld(true);
      st.sleeve(roll1,roll2);
      const f=dad.root.localToWorld(V(0,0,1)).sub(dad.root.position).setY(0).normalize(); // 朝向
      const side=V(f.z,0,-f.x); // 他的左手边
      if(b<3.45){ // 挽袖子：一只手沿另一只小臂往上撸，换手再撸一次
        const ch=dad.j.chest.getWorldPosition(V(0,0,0));
        const rs=b<2.95, S1=rs?'R':'L', S2=rs?'L':'R', sg=rs?-1:1, k=rs?roll1:roll2;
        const fore=ch.clone().addScaledVector(f,.36).addScaledVector(side,sg*.10).add(V(0,-.10,0));
        ikArm(dad,S1,fore,{pole:[side.x*sg*.9,-1,side.z*sg*.9]}); dad.root.updateMatrixWorld(true);
        const e=wp(dad.j['el'+S1]), wr=wp(dad.j['wr'+S1]); const g=wr.clone().lerp(e,.10+.72*k).add(V(0,.05,0)).addScaledVector(f,.03);
        palmTo(dad,S2,g,{pole:[-side.x*sg,-.9,-side.z*sg]});
      } else if(b<5.5){ // 两手把住轮子两边，一推一敲
        const k=ss(b,3.6,4.25), push=-.05*(1-ss(b,4.7,4.98))+.10*Math.max(0,pulse(b,4.72,.2));
        const rim=(a)=>w.localToWorld(V(st.hubX*.55,Math.sin(a)*R*1.0,Math.cos(a)*R*1.0));
        const la=rim(.55),ra=rim(Math.PI-.55); la.x+=.03+push*.6; ra.x+=.03+push*.6;
        const rest=(sg)=>dad.root.localToWorld(V(sg*.2,.62,.38));
        palmTo(dad,'L',rest(1).lerp(la,k),{pole:[.6,-.6,.8]}); palmTo(dad,'R',rest(-1).lerp(ra,k),{pole:[.6,-.6,-.8]});
      }
      dad.root.updateMatrixWorld(true);
      // 扳手：柄绕轮心走，手抓着柄的末端
      const wa=b=>{ // 每拍往下拧一把，落在整拍；拍后松回来
        const one=(at)=>ss(b,at-.36,at); const back=(at)=>ss(b,at+.18,at+.55);
        return 1.02-1.05*(one(6)-back(6)+one(7)-back(7)+one(8)) };
      const show=b>=5&&b<9; wg.visible=show;
      if(show){ const a=wa(b)+ (b<5.7?.0:0), kIn=ss(b,5.0,5.4); const p=hub.clone(); p.x+=.035+.05*(1-kIn);
        wg.position.copy(p); wg.rotation.set(a,0,0); wg.updateMatrixWorld(true);
        const g=p.clone().add(V(.02,Math.sin(a)*st.wl*.86,-Math.cos(a)*st.wl*.86));
        const la=w.localToWorld(V(st.hubX*.6,Math.sin(.9)*R,Math.cos(.9)*R)); la.x+=.03;
        palmTo(dad,'R',g,{pole:[.5,-.4,-1]}); palmTo(dad,'L',la,{pole:[.6,-.6,.8]}); }
      if(b>=9){ // 一拨，拍拍车
        const swipe=ss(b,9.7,10.08), up=ss(b,9.1,9.6);
        const a=lerp(2.2,.35,swipe); const rimP=V(hub.x+.035,hub.y+Math.sin(a)*R*1.02,hub.z+Math.cos(a)*R*1.02);
        const pat=rig.localToWorld(V(st.sideX,st.topY,-.24)); rimP.x+=.07*ss(b,10.0,10.15); const kp=ss(b,10.12,10.72), tap=.10*Math.abs(Math.sin(Math.PI*seg(b,10.72,11.0)))*(b<11?1:0)+.05*Math.sin(Math.PI*seg(b,11.05,11.45));
        const rest=dad.root.localToWorld(V(.2,.55,.34)); const g=rest.lerp(rimP,up).lerp(pat,kp); g.y+=tap+.12*Math.sin(Math.PI*kp);
        palmTo(dad,'L',g,{pole:[.7,-.6,.5]}); const kneeR=dad.root.localToWorld(V(-.15,.52,.34)); palmTo(dad,'R',kneeR,{pole:[.6,-.3,-.8]}); }
      dad.root.updateMatrixWorld(true);
      if(b>=9){ lookAt(dad,hub.clone().lerp(V(.45,h0+1.05,ZC-.1),ss(b,10.3,10.9)),.8); }
      else if(b>=3.6) lookAt(dad,hub,.45*ss(b,3.6,4.2));
      const e=Math.max(pulse(b,4.95,.3),pulse(b,6,.3),pulse(b,7,.3),pulse(b,8,.3));
      dad.face({blink:Math.max(.55*e,pulse(b,2.5,.12),pulse(b,9.4,.12)),lookX:0,lookY:b<4?-.5:-.35,brow:b<9?(b<4?.05:-.25-.35*e):.45,smile:b<9?(b<4?.12:-.1):lerp(.1,.95,ss(b,9.9,10.5)),mouth:b<9?.2*e:.3*ss(b,10,10.5)});
    }
    // —— 阿姨：前面还在顶着车，后来探头看，最后笑开、托住光
    { const ha=[wp(cart.handle.L),wp(cart.handle.R)]; if(ha[0].x<ha[1].x)ha.reverse();
      const zh=(ha[0].z+ha[1].z)/2; const rel=ss(b,2,2.8), stand=ss(b,9.6,10.4);
      const push=b<2?.5+.5*Math.sin(b*Math.PI*1.0-.6):0;
      const za=zh-lerp(.56,.40,rel)+.03*push*(1-rel); const side=b>=9?1:0; const ax=lerp(lerp(0,.06,rel),1.32,side), az=lerp(za,ZC-1.62,side); aunt.root.position.set(ax,H(az),az); aunt.root.rotation.set(0,side?-.18:lerp(0,.42,ss(b,2,3)),0);
      const pp=P(aunt,'push'), sp=addPose(P(aunt,'stand'),{spine:[.12,0,0],chest:[.06,.05,0],neck:[.05,0,0],head:[.05,0,0]},1);
      setPose(aunt,mixPose(pp,mixPose(sp,P(aunt,'stand'),stand),rel)); breathe(aunt,t,b<3?2:1); aunt.root.updateMatrixWorld(true);
      const recv=ss(b,10.35,11), palm=0;
      if(!side){ palmTo(aunt,'R',ha[1],{pole:[-.7,-.8,-.2]}); palmTo(aunt,'L',ha[0],{pole:[.8,-.8,-.2]}); }
      else { // 从围裙前抬起两手，接住光
        const y0=aunt.dim.shoulderY; const lo=(sg)=>aunt.root.localToWorld(V(sg*.10,y0*.62,.27)), hi=(sg)=>aunt.root.localToWorld(V(sg*.055,y0*.80,.33));
        palmTo(aunt,'L',lo(1).lerp(hi(1),recv),{pole:[.9,-.75,-.2],hand:[0,1.15*recv,0]}); palmTo(aunt,'R',lo(-1).lerp(hi(-1),recv),{pole:[-.9,-.75,-.2],hand:[0,-1.15*recv,0]}); }
            aunt.root.updateMatrixWorld(true); st.palm=wp(aunt.handL).lerp(wp(aunt.handR),.5);
      const dh=dad.j.head.getWorldPosition(V(0,0,0));
      lookAt(aunt,b<1?V(.1,H(ZC)+.4,ZC+1.5):(b<9?(b<4.6?dh:hub):(b<10.9?hub.clone().lerp(dh,ss(b,10.1,10.7)):dh.clone().lerp(st.palm,ss(b,11.2,11.7)))),b<1?.5:b<9?.85:lerp(.85,.42,ss(b,11.2,11.7)));
      aunt.face({wide:.25*ss(b,10.9,11.2),blink:Math.max(b<1?.35:0,pulse(b,1.2,.12),pulse(b,3.1,.12),pulse(b,9.3,.12),.3*ss(b,10.3,10.7)*(1-ss(b,10.9,11.1))),lookX:.25*ss(b,1,1.6),lookY:-.2-.5*ss(b,11.2,11.6),brow:kf(b,[[0,-.6],[1,-.5],[1.6,.5],[4,.2],[9,.1],[10.2,.9],[12,.7]]),smile:kf(b,[[0,-.4],[1.6,-.1],[4,.1],[9.8,.2],[10.6,1],[12,1]]),mouth:kf(b,[[0,.25],[1.6,.25],[2.4,.05],[9.8,.1],[10.4,.9],[11.3,.95],[12,.7]])});
    }
    // —— 光：爸爸胸口 → 手 → 车 → 阿姨手里
    { const ch=wp(dad.glowPos), sh=wp(dad.j.shL).add(V(.05,-.08,.13)), el=wp(dad.j.elL).add(V(-.02,.02,.10)), hd=wp(dad.handL).add(V(0,.02,.05)), hub2=hub.clone().add(V(.05,0,0));
      dad.setGlow(b<2?.62:kf(b,[[2,.62],[8,.85],[9.3,1.05],[10.4,.75],[12,.8]])); aunt.setGlow(kf(b,[[0,.10],[1.5,.13],[9.5,.16],[11,.25],[11.6,.4],[12,.45]]));
      const v=kf(b,[[9.35,0],[9.7,.6],[10,1],[10.8,1],[11.4,.8],[12,.75]]);
      if(b<9.35)spark.hide(); else {
        const kH=seg(b,9.35,9.95), kC=seg(b,10,10.42), kA=ss(b,10.42,11);
        const side1=rig.localToWorld(V(st.sideX+.04,st.topY*.62,-.55)), hL=wp(cart.handle.L).add(V(0,.06,0));
        const onW=V(hub.x+.06,hub.y+Math.sin(-spin*.5+.35)*R*.8,hub.z+Math.cos(-spin*.5+.35)*R*.8);
        const pA=[ch,sh,el,hd], pB=[onW,side1,hL.clone().add(V(.10,.22,.05)),V(.88,h0+1.02,ZC-1.22),st.palm.clone().add(V(0,.09,.02))];
        const pos=k=>k; const at=(bb)=>{ if(bb<10)return sparkPath(pA,seg(bb,9.35,9.95)); if(bb<10.2)return hd.clone().lerp(onW,1); return sparkPath(pB,ss(bb,10.2,11)); };
        const p0=at(b), tr=[]; for(let i=0;i<9;i++)tr.push(at(Math.max(9.35,b-i*.07))); if(b>11.35)p0.y+=.008*Math.sin(t*5);
        spark.set(p0,v*(1+.5*pulse(b,10,.25)+.7*pulse(b,11,.25)),b<11.3?tr:undefined);
      }
      const rg=b<9.9?0:kf(b,[[9.9,0],[10.1,1],[11,.75],[12,.4]]); st.ring.visible=rg>.01; st.ring.material.opacity=rg*.45; st.ring.position.copy(hub).add(V(-.032,0,0)); st.wl2.intensity=rg*.6; st.wl2.position.copy(hub).add(V(.4,.1,.1));
    }
    st.steam.update(t,.55); st.dust&&st.dust.update(t);
    // —— 机位
    if(b<2){ const k=ss(b,0,2); cam(c,[2.06-.10*k,h0+1.25,ZC+1.6-.2*k],[.66,h0+.66,ZC-1.35],42); handheld(c,t,.012,1) }
    else if(b<5){ const k=ss(b,3.15,4.15), e=seg(b,2,5); cam(c,[hub.x+.62-.05*e,lerp(hub.y+1.28,hub.y+.40,k),hub.z+2.05-.18*e],[hub.x+.26,lerp(hub.y+.98,hub.y+.42,k),hub.z-.12],35); handheld(c,t,.012,2) }
    else if(b<9){ const e=seg(b,5,9), j=.010*(Math.exp(-Math.max(0,b-5)*6)*Math.sin((b-5)*26)); cam(c,[hub.x+.47-.05*e,hub.y+.30+j,hub.z+.86-.10*e],[hub.x+.07,hub.y+.045+j,hub.z-.05],36,.015); handheld(c,t,.006,3) }
    else { // 跟着光走：轮子 → 车 → 阿姨的脸
      const e=seg(b,9,10.5), m=ss(b,10.2,11.45), f=seg(b,11.2,12);
      const q0=[1.56-.05*e,h0+.72,ZC+1.12-.12*e], t0=[.76,h0+.50,ZC-1.0], q1=[1.66-.03*f,h0+1.02,ZC+.74-.10*f], t1=[1.03,H(ZC-1.62)+1.02,ZC-1.62];
      cam(c,q0.map((v,i)=>lerp(v,q1[i],m)),t0.map((v,i)=>lerp(v,t1[i],m)),lerp(37,36,m)); handheld(c,t,.010,4) }
    st.fill.position.set(c.position.x+.9,c.position.y+1.0,c.position.z+.6); st.fill.intensity=b>=5&&b<9?5:12;
  }
}};
