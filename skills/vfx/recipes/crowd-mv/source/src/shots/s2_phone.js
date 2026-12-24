// 第 2 段 女生：手机亮了一下，新闻推送，按灭。
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {pulse,kf,seg,ss,outCubic,outBack,lerp,clamp,cam,handheld,mat,mesh,canvasTex,FONT,V,noise1} from '../util.js';
import {addLights,practical,spot} from '../look.js';
import {makeHero} from '../chars.js';
import {P,setPose,addPose,mixPose,ikArm,breathe} from '../motion.js';
import {makeRental} from '../rooms.js';

const PW=.092,PH=.186,PD=.011;           // 手机尺寸（人偶手大，手机略放大）
function rr(g,x,y,w,h,r){g.beginPath();g.moveTo(x+r,y);g.arcTo(x+w,y,x+w,y+h,r);g.arcTo(x+w,y+h,x,y+h,r);g.arcTo(x,y+h,x,y,r);g.arcTo(x,y,x+w,y,r);g.closePath()}
function drawScreen(g,w,h){
  const bg=g.createLinearGradient(0,0,w*.5,h);bg.addColorStop(0,'#1d3354');bg.addColorStop(.45,'#28507a');bg.addColorStop(1,'#0d1a30');g.fillStyle=bg;g.fillRect(0,0,w,h);
  // 壁纸：几道柔的远山
  [['#234a72',.60,.05,3],['#1b3c61',.70,.06,5],['#14304f',.80,.05,4]].forEach(([c,y,a,f],k)=>{g.fillStyle=c;g.beginPath();g.moveTo(0,h);for(let i=0;i<=40;i++){const x=i/40;g.lineTo(x*w,h*(y+a*Math.sin(x*f+k*2.1)*.6))}g.lineTo(w,h);g.fill()});
  // 状态栏图标（没有数字）
  g.fillStyle='rgba(235,243,255,.85)';for(let i=0;i<4;i++)g.fillRect(w-250+i*16,62-i*7,10,14+i*7);rr(g,w-150,44,66,32,9);g.lineWidth=4;g.strokeStyle='rgba(235,243,255,.85)';g.stroke();rr(g,w-144,50,16,20,4);g.fillStyle='#ff7b62';g.fill();
  // 锁形小图标
  g.strokeStyle='rgba(235,243,255,.8)';g.lineWidth=9;g.beginPath();g.arc(w/2,190,26,Math.PI,0);g.stroke();g.fillStyle='rgba(235,243,255,.8)';rr(g,w/2-38,190,76,58,12);g.fill();
  // 推送卡片
  const cx=34,cy=520,cw=w-68,ch=560;g.shadowColor='rgba(0,0,0,.45)';g.shadowBlur=50;g.shadowOffsetY=18;rr(g,cx,cy,cw,ch,54);g.fillStyle='#e9eff8';g.fill();g.shadowColor='transparent';g.shadowBlur=0;g.shadowOffsetY=0;
  // 小报纸图标
  rr(g,cx+48,cy+46,72,72,18);g.fillStyle='#c4473c';g.fill();g.fillStyle='#fff';g.fillRect(cx+62,cy+62,44,12);g.fillRect(cx+62,cy+82,20,22);g.fillRect(cx+88,cy+82,18,6);g.fillRect(cx+88,cy+94,18,6);
  g.fillStyle='#5b6a80';g.textBaseline='middle';g.font=`700 42px ${FONT}`;g.textAlign='left';g.fillText('新闻推送',cx+142,cy+84);g.textAlign='right';g.font=`400 38px ${FONT}`;g.fillText('刚刚',cx+cw-50,cy+84);
  g.textAlign='left';g.fillStyle='#141c2a';
  const fit=(t,wt,max)=>{let s=140;do{s-=2;g.font=`${wt} ${s}px ${FONT}`}while(g.measureText(t).width>max);return s};
  fit(WORDS.news[0],700,cw-96);g.fillText(WORDS.news[0],cx+48,cy+215);
  fit(WORDS.news[1],700,cw-96);g.fillText(WORDS.news[1],cx+48,cy+358);
  g.fillStyle='#4f5d73';g.font=`400 46px ${FONT}`;g.fillText(WORDS.news[2],cx+50,cy+484);
  // 下面压着一封旧邮件
  rr(g,cx+24,cy+ch+34,cw-48,250,46);g.fillStyle='rgba(205,219,238,.42)';g.fill();g.fillStyle='rgba(12,20,34,.75)';g.font=`700 40px ${FONT}`;g.fillText('邮件',cx+74,cy+ch+104);g.font=`400 42px ${FONT}`;g.fillText('感谢投递，很遗憾通知您……',cx+74,cy+ch+184);
}
function phone(){
  const G=new THREE.Group();const body=mesh(new RoundedBoxGeometry(PW,PH,PD,5,.0052),mat(0x1a1f2a,{roughness:.32,metalness:.35}));G.add(body);
  const tex=canvasTex(1000,2020,drawScreen);if(tex)tex.anisotropy=8;
  const m=new THREE.MeshBasicMaterial({map:tex,color:0xffffff,fog:false});
  const s=new THREE.Shape(),w=PW*.95/2,h=PH*.965/2,r=.0085;s.moveTo(-w+r,-h);s.lineTo(w-r,-h);s.absarc(w-r,-h+r,r,-Math.PI/2,0);s.lineTo(w,h-r);s.absarc(w-r,h-r,r,0,Math.PI/2);s.lineTo(-w+r,h);s.absarc(-w+r,h-r,r,Math.PI/2,Math.PI);s.lineTo(-w,-h+r);s.absarc(-w+r,-h+r,r,Math.PI,Math.PI*1.5);
  const sg=new THREE.ShapeGeometry(s,10);const p=sg.attributes.position,uv=sg.attributes.uv;for(let i=0;i<p.count;i++)uv.setXY(i,(p.getX(i)+w)/(2*w),(p.getY(i)+h)/(2*h));
  const glass=new THREE.Mesh(sg,m);glass.position.z=PD/2+.0004;G.add(glass);
  const btn=mesh(new RoundedBoxGeometry(.0035,.024,.005,3,.0014),mat(0x59637a,{roughness:.35,metalness:.5}),PW/2+.001,.035,0);G.add(btn);
  return{G,glass,m,btn,lit(k){m.color.setRGB(.82*k+.006,.86*k+.008,.93*k+.012)}};
}
export const shots={s2_phone:{
  mb:1,
  cues:[{b:1,what:'女生的手机亮了，冷光打在脸上',sfx:'ding'},{b:2,what:'切：手机屏幕特写，「2027 届高校毕业生预计 1299 万人」',sfx:'none',cut:true},{b:6,what:'切回女生，把手机按灭',sfx:'click',cut:true},{b:7,what:'手机扣在地上',sfx:'thud'}],
  build(ctx){
    const S=ctx.scene;const L=addLights(S,'night_in',{target:[0,.5,0],size:3,key:.95,hemi:1.2});L.look={...L.look,exposure:1.12,bloom:.42,bloomTh:.95,sat:.86,vig:.5};
    const R=makeRental();S.add(R.group);R.setLamp(.05);
    const C=makeHero('girl');S.add(C.root);C.bag(false);const f=R.a.floor||V(0,0,0);C.root.position.set(f.x,0,f.z);
    const ph=phone();S.add(ph.G);
    const pl=practical(S,[f.x,.7,f.z+.4],0x9fc4ff,0,2.6);
    const rim=spot(S,[f.x-1.72,1.55,f.z+.5],[f.x,.55,f.z+.05],0x86abe8,13,.5,.7,7);
    const fill=spot(S,[f.x+1.0,.95,f.z+1.9],[f.x,.80,f.z+.05],0xa9c2f0,4.2,.24,.9,5);
    // 特写专用的手：两手端着，左拇指搭在边上，右拇指按侧键
    let skin=null;C.j.wrR.traverse(o=>{if(!skin&&o.isMesh)skin=o.material});skin=skin&&skin.color?new THREE.MeshStandardMaterial({color:skin.color.clone(),roughness:.6}):mat(0xe8b795,{roughness:.6});
    const fg=new THREE.Group();ph.G.add(fg);const cap=(r,l)=>new THREE.CapsuleGeometry(r,l,10,20);const nail=mat(0xecbfa4,{roughness:.32});
    const thumb=()=>{const th=new THREE.Group();const m=mesh(cap(.0098,.095),skin);m.position.y=-.0535;th.add(m);const n=mesh(new THREE.SphereGeometry(.0072,16,12),nail,-.001,-.0035,.0085);n.scale.set(.85,1.15,.45);th.add(n);fg.add(th);return th};
    const th=thumb(),tl=thumb();th.rotation.set(-.08,0,.30);tl.rotation.set(-.08,0,-.52);tl.position.set(-PW/2-.0035,-.010,.0135);
    return{look:L.look,L,R,C,ph,pl,rim,fill,f,fg,th,k0:L.key.intensity,h0:L.hemi.intensity};
  },
  update(st,b,ctx){
    const{C,ph,pl,f}=st,t=b*ctx.spb;const cl=b>=2&&b<6;
    const on=b<1?0:b<6?outCubic(seg(b,1,1.12)):1-outCubic(seg(b,6,6.18));
    // 姿势：累坐着，亮了抬一点头，看完肩膀沉下去
    const base=P(C,'sitFloor');const sig=ss(b,6.3,7.6),look=ss(b,1,1.7);
    const down=ss(b,6.35,7);
    setPose(C,addPose(base,{spine:[-.10+.10*sig,0,0],chest:[-.14+.09*sig,0,0],neck:[-.12+.06*sig,.06,0],head:[lerp(.22,.12,look)+.16*sig,.10-.06*sig,-.05*sig]},1));
    breathe(C,t,1);
    C.face({blink:b<1.15&&b>1?(b<1.07?.7:.35):(b>6.55?ss(b,6.6,7.4)*.62:(b>5&&b<5.2?1:.12)),lookX:.05,lookY:-1,brow:-.45-.4*sig,smile:-.35-.25*sig,mouth:b>6.5?.22*Math.sin(Math.PI*seg(b,6.5,7.7)):0});
    C.setGlow(kf(b,[[0,.13],[1,.13],[5,.12],[6,.12],[8,.08]])+.012*Math.sin(t*5));C.light.intensity*=.28;
    // 手机：两手端在胸前；按灭后扣到右腿外侧地上
    C.root.updateWorldMatrix(true,true);const head=new THREE.Vector3();C.j.head.getWorldPosition(head);const ch=new THREE.Vector3();C.j.chest.getWorldPosition(ch);
    const hold=V(f.x,ch.y+.0+.012*look,f.z+.40);hold.z=ch.z+.33;
    const lay=V(f.x-.46,.03,ch.z+.30);
    ph.G.position.lerpVectors(hold,lay,down);ph.G.position.y+=.24*Math.sin(Math.PI*down);
    const o=new THREE.Object3D();o.position.copy(hold);o.lookAt(head.x,head.y+.05,head.z+.05);const q1=o.quaternion.clone();
    const q2=new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI/2,0,.35));ph.G.quaternion.slerpQuaternions(q1,q2,down);
    ph.lit(on);ph.G.updateMatrixWorld(true);
    const at=(x,y,z)=>ph.G.localToWorld(V(x,y,z));
    st.at=at;
    const pr=ss(b,5.2,5.95);st.fg.visible=cl;C.j.shL.visible=C.j.shR.visible=!cl;st.th.position.set(PW/2+lerp(.0160,.0118,pr),lerp(.018,.036,pr),.003+.004*Math.sin(Math.PI*pr));ikArm(C,'R',cl?V(f.x-.42,.28,ch.z+.02):at(PW*.50,-.052,-.024),{pole:[-.7,-.8,-.2]});ph.btn.position.x=PW/2+.001-.0016*pulse(b,6,.18);
    const lrest=C.j.knL.getWorldPosition(new THREE.Vector3()).add(V(-.045,.055,.135));const lh=at(-PW*.44,-.060,-.028);if(down>0)lh.lerp(lrest,ss(b,6.35,7.1));
    if(cl)lh.set(f.x+.42,.28,ch.z+.02);
    const lk=down>0?ss(b,6.35,7.1):0;ikArm(C,'L',lh,{pole:[.7,-.8+.15*lk,-.2]});
    // 光
    const n=V(0,0,1).applyQuaternion(ph.G.quaternion);pl.position.copy(ph.G.position);if(cl)pl.position.addScaledVector(n,.09);else pl.position.lerp(head,.55).add(V(-.03,0,.20));pl.intensity=on*(cl?.03:.13);
    const dk=b<6?1:lerp(1,.8,outCubic(seg(b,6,6.3)));st.L.key.intensity=st.k0*dk*(b<1?.8:1);st.L.hemi.intensity=st.h0*dk;st.fill.intensity=cl?0:4.2*lerp(1,1.35,1-dk);st.rim.intensity=13*lerp(1,.6,1-dk);
    st.look.exposure=cl?1.0:1.12;st.look.bloom=cl?.16:.42;
    const c=ctx.camera;
    if(cl){const k=seg(b,2,6);const p=at(.002,.006,.150-.018*k),tg=at(.002,.006-.002*k,0);cam(c,[p.x,p.y,p.z],[tg.x,tg.y,tg.z],37,-.03);c.near=.02;c.updateProjectionMatrix();handheld(c,t,.0009,3)}
    else if(b<2){const k=seg(b,0,2);cam(c,[f.x+1.0-.05*k,.50,f.z+1.22-.10*k],[f.x+.05,.60,f.z+.06],37);handheld(c,t,.008,1)}
    else{const k=seg(b,6,8);cam(c,[f.x+.92+.12*k,.54+.03*k,f.z+1.22+.30*k],[f.x-.10,.47,f.z+.08],42);handheld(c,t,.008,2)}
  }
}};
