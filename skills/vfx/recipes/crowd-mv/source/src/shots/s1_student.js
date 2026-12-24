import * as THREE from 'three';
import {kf,ss,seg,lerp,pulse,cam,handheld,mat,mesh,V,rng,hash} from '../util.js';
import {addLights,practical,spot} from '../look.js';
import {makeHero} from '../chars.js';
import {setPose,ikArm,breathe,palm,P} from '../motion.js';
import {makeLibrary,makePaper} from '../rooms.js';
import {makeDust} from '../fx.js';
import {stack} from './_s1a.js';

export const shots={s1_student:{
  mb:1,
  cues:[{b:0,what:'切到大学生',sfx:'none',cut:true},{b:2,what:'身后一排灯熄灭，他抬头',sfx:'click'},{b:3.25,what:'低头接着写',sfx:'paper'}],
  build(ctx){
    const sc=ctx.scene,L=addLights(sc,'night_in',{target:[0,1,-1],size:4,dir:[-4,5,3],key:.6,hemi:.7});
    const R=makeLibrary();sc.add(R.group);const a=R.a;const seat=a.seat.clone(),desk=a.desk.clone();
    if(R.books)R.books.forEach(o=>{o.visible=false});
    const C=makeHero('student');sc.add(C.root);C.bag(false);C.root.position.set(seat.x,0,seat.z);
    const st={L,look:{...L.look,bloom:.4},R,C,seat,desk};
    // 书堆：两边比人头还高，中间留一条缝看他
    const S=(x,z,n,seed,ry=0,o)=>{const s=stack(n,seed,o);s.position.set(desk.x+x,desk.y,desk.z+z);s.rotation.y=ry;sc.add(s);return s};
    st.st=[S(-.42,.16,19,21,.12),S(.31,.2,18,34,-.16),S(-.72,.08,14,45,.3),S(.62,.14,22,52,.1),S(-.5,.46,9,63,-.2),S(-1.02,.1,20,81,-.1),S(.95,.05,15,90,.2)];
    const pen=new THREE.Group();pen.add(mesh(new THREE.CylinderGeometry(.0055,.0055,.13,12),mat(0x2f62b8,{roughness:.35}),0,.085,0),mesh(new THREE.CylinderGeometry(.0055,.0012,.02,12),mat(0xd8dde2,{roughness:.3}),0,.01,0),mesh(new THREE.CylinderGeometry(.0058,.0058,.022,12),mat(0xd8dde2,{roughness:.3}),0,.155,0));pen.quaternion.setFromUnitVectors(V(0,1,0),V(-.3,.86,.12).normalize());sc.add(pen);st.pen=pen;
    R.setLamp(.2);st.face=practical(sc,[desk.x+.03,desk.y+.42,desk.z+.30],0xffdcb0,.36,2.2);st.cool=practical(sc,[desk.x-.5,desk.y+.75,desk.z+.5],0x9fc0ee,.35,2.4);
    st.top=spot(sc,[desk.x-.4,3,desk.z-1.4],[desk.x,1.1,desk.z-.5],0xc6dcff,9,.7,.8,6);
    st.dust=makeDust(sc,{pos:[seat.x,.4,seat.z-.3],box:[3,2,3],n:80,seed:8,size:.006});
    st.h0=L.hemi.intensity;st.k0=L.key.intensity;return st},
  update(st,b,ctx){
    const {C,desk}=st,t=b*ctx.spb;const off=ss(b,2,2.08);
    const up=ss(b,2.12,2.55)*(1-ss(b,2.95,3.35));
    setPose(C,{...P(C,'sitChair',{seat:st.seat.y}),hands:null,hips:[.05,0,0],spine:[lerp(.24,.14,up),0,0],chest:[lerp(.26,.18,up),lerp(0,.06,up),0],neck:[lerp(.16,-.04,up),lerp(0,.12,up),0],head:[lerp(.06,-.22,up),lerp(-.04,.22,up),lerp(.03,-.05,up)]});
    breathe(C,t,.6);
    const w=1-up,hy=desk.y+.04;
    ikArm(C,'R',V(desk.x-.12+.035*((b*.5)%1)*w+.006*Math.sin(b*17)*w,hy+.004*Math.sin(b*23)*w,desk.z-.12+.008*Math.sin(b*13)*w),{pole:[-1,-.5,-.3]});
    ikArm(C,'L',V(desk.x+.15,hy-.005,desk.z-.1),{pole:[1,-.5,-.3]});
    const q=palm(C,'R');st.pen.position.set(q.x+.052,desk.y+.012,q.z+.035);
    C.face({blink:kf(b,[[0,.4],[1.2,.45],[1.4,1],[1.6,.42],[2.1,.4],[2.3,.05],[2.9,.15],[3.2,.5],[4,.45]]),lookX:.4*up,lookY:lerp(-.7,.7,up),brow:lerp(-.35,.25,up),smile:-.2,mouth:.05+.12*up});
    C.setGlow(.12+.03*Math.sin(b*2+1)-.03*off);
    st.R.setLights(lerp(lerp(.84,.67,ss(b,0,.08)),.17,off));
    st.top.intensity=lerp(9,1.2,off);st.cool.intensity=lerp(.42,.1,off);st.L.hemi.intensity=st.h0*lerp(1,.5,off);st.L.key.intensity=st.k0*lerp(1,.45,off);
    st.dust.update(t);
    const s=seg(b,0,4),H=desk.y;cam(ctx.camera,[desk.x+lerp(-.3,-.26,s),H+lerp(.3,.29,s),desk.z+lerp(1.5,1.4,s)],[desk.x-.01,H+.305,desk.z-.4],30);handheld(ctx.camera,t,.006,9);
  }
}};
