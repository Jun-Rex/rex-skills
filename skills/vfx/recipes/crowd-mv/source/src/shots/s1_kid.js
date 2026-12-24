import * as THREE from 'three';
import {kf,ss,seg,smooth,lerp,clamp,outCubic,inCubic,outBack,pulse,cam,handheld,mat,mesh,V,FONT,canvasTex,rng} from '../util.js';
import {addLights,practical,spot} from '../look.js';
import {makeHero} from '../chars.js';
import {setPose,ikArm,breathe,P} from '../motion.js';
import {makeKidRoom,makePhone} from '../rooms.js';
import {makeDust} from '../fx.js';
import {solve} from './_s1a.js';

// 打卡界面：自己画，不写数字和名字。n=已打的格子数，pr=进度
function ui(g,w,h,n,press){
  const s=w/300;g.save();const bg=g.createLinearGradient(0,0,0,h);bg.addColorStop(0,'#cfe2ff');bg.addColorStop(1,'#eef5ff');g.fillStyle=bg;g.fillRect(0,0,w,h);
  const rr=(x,y,a,b,r,c)=>{g.fillStyle=c;g.beginPath();g.roundRect(x*s,y*s,a*s,b*s,r*s);g.fill()};
  rr(0,0,300,74,0,'#3f7de0');rr(18,26,34,34,17,'#ffd58a');g.fillStyle='#fff';g.font=`700 ${30*s}px ${FONT}`;g.textBaseline='middle';g.fillText('每日打卡',66*s,44*s);
  const H=h/s;rr(14,88,272,H*.42,16,'#ffffff');const cw=54,rows=4,ch=(H*.42-20)/rows;
  for(let i=0;i<rows*4;i++){const x=24+(i%4)*(cw+11),y=98+Math.floor(i/4)*ch,on=i<n;rr(x,y,cw,ch-9,10,on?'#43c078':'#dbe3ef');
    if(on){g.strokeStyle='#fff';g.lineWidth=7*s;g.lineCap='round';g.lineJoin='round';const cy=y+(ch-9)/2;g.beginPath();g.moveTo((x+15)*s,cy*s);g.lineTo((x+24)*s,(cy+9)*s);g.lineTo((x+41)*s,(cy-9)*s);g.stroke()}}
  const y1=88+H*.42+16;rr(14,y1,272,20,10,'#cdd8ea');rr(14,y1,272*(n/16),20,10,'#ff9d3c');
  rr(14,y1+34,272,H-y1-34-84,16,'#ffffff');for(let i=0;i<3;i++)rr(30,y1+50+i*24,[236,206,150][i],11,5,'#b9c6da');
  rr(40+(press?4:0),H-70+(press?3:0),220-(press?8:0),52-(press?6:0),26,press?'#2f62b8':'#3f7de0');g.fillStyle='#fff';g.font=`700 ${28*s}px ${FONT}`;g.textAlign='center';g.fillText('打 卡',150*s,(H-43)*s);g.restore()}

// 身体往下磕的姿势：d=0 撑着，1=额头碰桌（真正碰到多少由 build 里求出来）
const HEADC=.95; // 头心在 head 关节上方 headR*HEADC
function body(C,st,d,tilt=0){const base=P(C,'sitChair',{seat:st.seat.y});
  return {...base,hips:[.05,0,0],spine:[lerp(.1,.5,d),0,lerp(.02,.05,d)],chest:[lerp(.14,.46,d),0,0],neck:[lerp(.04,.36,d),0,0],head:[lerp(.02,.4,d),lerp(.05,.12,d),lerp(.03,.14,d)+tilt],
    hands:null}}
const _q=new THREE.Vector3();
function headLow(C){C.root.updateWorldMatrix(true,true);_q.set(0,C.dim.headR*HEADC,0);C.j.head.localToWorld(_q);return _q.y-C.dim.headR}

export const shots={s1_kid:{
  mb:b=>(b>1.6&&b<2.6)?3:1,
  cues:[{b:0,what:'切到孩子',sfx:'none',cut:true},{b:1,what:'困着点一下打卡',sfx:'tap'},{b:2,what:'额头磕到桌子，惊醒',sfx:'thud'},{b:3,what:'抬手揉眼睛',sfx:'cloth'}],
  build(ctx){
    const sc=ctx.scene,L=addLights(sc,'night_in',{target:[0,.8,.2],size:2.6,dir:[-4,4.2,3.2],key:.75,hemi:.8});
    const R=makeKidRoom();sc.add(R.group);const a=R.a;
    const C=makeHero('kid');sc.add(C.root);C.bag(false);
    const seat=a.seat.clone(),desk=a.desk.clone();
    C.root.position.set(seat.x,0,seat.z);
    const st={L,look:{...L.look,bloom:.42,exposure:1.2},R,C,seat,desk,key:''};
    st.d1=solve(k=>{setPose(C,body(C,st,k));return headLow(C)-desk.y-.004},0,1.8);
    // 手机斜靠在桌上，屏幕朝着孩子也朝着镜头一点
    const ph=makePhone();sc.add(ph.group);st.ph=ph;
    const n=V(.1,.96,-.2).normalize(),u=V(.16,.2,.96);u.addScaledVector(n,-u.dot(n)).normalize();const x=new THREE.Vector3().crossVectors(u,n);
    ph.group.setRotationFromMatrix(new THREE.Matrix4().makeBasis(x,u,n));ph.group.scale.setScalar(1.3);ph.group.position.set(desk.x+.13,desk.y+.024,desk.z-.03);
    st.pl=practical(sc,[desk.x+.1,desk.y+.13,desk.z-.03],0x9cc4ff,.16,1.8);R.setLamp(.16);
    st.dust=makeDust(sc,{pos:[seat.x,.4,seat.z+.4],box:[2.4,1.6,2.4],n:60,seed:5,size:.006});
    return st},
  update(st,b,ctx){
    const {C,desk,ph}=st,t=b*ctx.spb;
    // 点头：0→1 慢慢沉一下，抬一点，2 拍整磕到，弹起来
    let d; if(b<1)d=lerp(.05,.3,ss(b,.1,1)); else if(b<1.35)d=lerp(.3,.2,ss(b,1,1.35)); else if(b<2)d=lerp(.2,1,Math.pow(seg(b,1.35,2),2.2)); else d=lerp(1,.02,outBack(seg(b,2.06,2.62),1.4));
    setPose(C,body(C,st,d*st.d1,b>2.6?-.05*ss(b,2.7,3.1)+.03*Math.sin((b-3)*7)*ss(b,2.9,3.1):0));
    breathe(C,t,.6);
    // 左手扶手机边，右手：点一下 → 滑在桌上 → 揉眼睛
    const pw=ph.group.position,hy=desk.y+.03;
    ikArm(C,'L',V(pw.x+.1,hy,pw.z-.09),{pole:[1,-.4,-.4]});
    const rest=V(desk.x-.16,hy,desk.z-.04),tap=V(pw.x-.025,hy+.03,pw.z-.045);
    C.root.updateWorldMatrix(true,true);const R=C.dim.headR;const eye=C.j.head.localToWorld(V(-R*.36+Math.sin(b*9)*.012,R*.95+Math.cos(b*9)*.01,R*1.08));
    const up=ss(b,2.45,3),k1=ss(b,.55,.95)*(1-ss(b,1.1,1.5));
    const hp=rest.clone().lerp(tap.clone().add(V(0,.03*(1-pulse(b,1,.22)),0)),k1);if(up>0){hp.lerp(eye,up);hp.z+=.05*Math.sin(up*Math.PI)}
    ikArm(C,'R',hp,{pole:[-1,lerp(-.4,-.7,up),-.3]});
    const wake=b>=2.05;
    C.face({blink:wake?(b<2.75?kf(b,[[2.05,0],[2.6,.05],[2.75,.3]]):kf(b,[[2.75,.3],[3,.92],[3.8,.9],[4,.6]])):kf(b,[[0,.55],[.6,.72],[1.05,.6],[1.5,.95],[2,1]]),lookX:wake?.1:.2,lookY:-.4,brow:wake?kf(b,[[2.05,.9],[2.7,.3],[3.2,-.5]]):-.5,smile:-.25,mouth:wake?kf(b,[[2.05,.35],[2.6,.15],[3,.05]]):.12});
    C.setGlow(.12+.03*Math.sin(b*2.1)*(b<2?1:.6)-.03*pulse(b,2,.25));
    const cnt=b>=1?11:10,pr=Math.abs(b-1.03)<.16,key=cnt+'|'+pr;if(st.key!==key){st.key=key;ph.draw((g,w,h)=>ui(g,w,h,cnt,pr))}
    st.pl.intensity=(.12+.04*pulse(b,1.05,.3))*(1-.68*k1);
    st.dust.update(t);
    const s=seg(b,0,4),H=desk.y;cam(ctx.camera,[desk.x+lerp(.36,.31,s),H+lerp(.5,.46,s),desk.z+lerp(.86,.8,s)],[desk.x+.02,H+.215,desk.z-.18],41);handheld(ctx.camera,t,.006,3);
    if(b>=2){const q=Math.exp(-(b-2)*5)*Math.sin((b-2)*16)*.006;ctx.camera.position.y-=q;ctx.camera.updateMatrixWorld()}
  }
}};
