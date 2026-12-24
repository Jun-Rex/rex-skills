// 收：和 s1_city 同一座城、同一个方向，天亮了，窗一扇扇亮起来
import * as THREE from 'three';
import {kf,ss,seg,smooth,lerp,clamp,cam,handheld,mat,mesh,V,rng,hash} from '../util.js';
import {addLights,practical} from '../look.js'; import {makeHero,makeExtra} from '../chars.js'; import * as M from '../motion.js';
import {makeSky,makeOldBlock,makeTower,makeSkyline,makeStall,makeBike,makeTree,makeLamp,makeCar} from '../city.js';
import {makeSteam} from '../fx.js'; import {halo} from './_s1a.js';
export const shots={ s7_city:{ mb:1,
  cues:[{b:0,what:'切：同一座城，天亮了，窗一扇接一扇亮起来',sfx:'sparkle',cut:true},{b:2,what:'一群鸽子飞进画面',sfx:'cloth'},{b:3,what:'整座城都亮了（字出现）',sfx:'ding'}],
  build(ctx){ const sc=ctx.scene, sun=[-7,3.4,-24], L=addLights(sc,'sunrise',{target:[0,5,6],size:30,dir:[-10,5.4,3.2],key:.95,hemi:1.35}); sc.fog=new THREE.Fog(0xfdd9a8,66,290);
    const r=rng(77), st={L,look:{...L.look,exposure:.98,bloom:.45,vig:.26,warm:.7,sat:1.12},ppl:[],cars:[],birds:[]};
    makeSky(sc,{time:'morning',sunDir:sun});
    const T=[[-34,-34,13,46,11],[-15,-42,15,58,12],[3,-36,12,40,13],[19,-46,16,66,14],[36,-34,14,44,15],[-52,-50,18,52,16],[54,-52,18,60,17]];
    for(const [x,z,w,h,s] of T){const q=makeTower({w,d:w*.8,h:h*.55,seed:s,lit:.3,time:'morning'});q.group.position.set(x,0,z);sc.add(q.group)}
    const sk=makeSkyline(sc,{time:'morning',seed:4,z:-120,width:320}); if(sk&&sk.group&&!sk.group.parent)sc.add(sk.group); sk.group.traverse(o=>{if(o.material)o.material.fog=true}); // 远楼也吃雾，前后才拉得开
    // 太阳和它的光晕（低低地从楼缝里出来）
    st.sun=halo(0xffd48a,64); st.sun.position.set(-25,46,-118); sc.add(st.sun); st.sun2=halo(0xfff0cc,22); st.sun2.position.copy(st.sun.position); sc.add(st.sun2);
    const B=[[-30,-17,17,8,31],[-11,-19,16,9,32],[8,-18,16,8,33],[27,-17,17,9,34],[-26,0,15,6,21],[-9.6,-.5,15,7,22],[7.2,0,14,6,23],[-41.5,-1,15,7,24],[-46,-19,16,9,25],[39.6,-.5,15,7,26],[45,-19,16,8,27],[-57,-2,15,6,28],[55.2,-2,15,6,29],[-72.5,-2,15,7,30],[-62.5,-19,16,9,41]];
    st.blocks=B.map(([x,z,w,f,s])=>{const o=makeOldBlock({w,floors:f,seed:s,lit:.05,time:'morning',warm:1});o.group.position.set(x,0,z);sc.add(o.group);return o});
    sc.updateMatrixWorld(true); const wins=[]; st.blocks.forEach((o,i)=>o.windows.forEach(w=>{const p=o.group.localToWorld(w.pos.clone());wins.push({p,w:w.w,h:w.h,i})}));
    // 每扇窗一片暖光，按从中间往外、带点随机的次序亮起来
    const n=wins.length, wm=new THREE.MeshBasicMaterial({color:0xffffff}); const im=new THREE.InstancedMesh(new THREE.PlaneGeometry(1,1),wm,Math.max(1,n)); const cr=new THREE.InstancedMesh(new THREE.PlaneGeometry(1,1),new THREE.MeshBasicMaterial({color:0xffffff,transparent:true,opacity:.42}),Math.max(1,n*2)); const mm=new THREE.Matrix4(), q0=new THREE.Quaternion();
    const pal=[0xffb258,0xffc476,0xffa347,0xffd08c].map(c=>new THREE.Color(c)); st.w=wins.map((q,i)=>{mm.compose(V(q.p.x,q.p.y,q.p.z+.035),q0,V(q.w*.96,q.h*.96,1));im.setMatrixAt(i,mm);
      [-1,1].forEach((sd,j)=>{const cw=q.w*(.16+.16*hash(i,5+j));mm.compose(V(q.p.x+sd*(q.w*.48-cw/2),q.p.y,q.p.z+.045),q0,V(cw,q.h*.94,1));cr.setMatrixAt(i*2+j,mm)});
      const d=Math.hypot(q.p.x+1,(q.p.y-7)*1.1)/30; return {on:r()<.13?-2:r()<.1?3.4+r()*9:.05+2.7*clamp(d*.6+r()*.45), c:pal[i%4], k:lerp(.95,1.6,r())}});
    im.frustumCulled=cr.frustumCulled=false; sc.add(im,cr); st.im=im; st.cr=cr;
    // 图书馆：右边的大玻璃楼
    const lib=new THREE.Group();lib.position.set(23.5,0,1);sc.add(lib);const lw=15,wall=mat(0xb9a68e,{roughness:.85}),fr=mat(0x8a7f74);
    lib.add(mesh(new THREE.BoxGeometry(lw,10.4,9),wall,0,5.2,-4.6),mesh(new THREE.BoxGeometry(lw+1,.5,10.6),fr,0,10.6,-4.2),mesh(new THREE.BoxGeometry(lw+.4,.35,1.4),fr,0,4.9,.4)); st.lib=[];
    for(let f=0;f<2;f++)for(let i=0;i<5;i++){const x=(i-2)*2.85,y=f?7.6:2.6,h=f?4:3.9;const g=new THREE.Mesh(new THREE.PlaneGeometry(2.6,h),new THREE.MeshBasicMaterial({color:0xffb866}));g.position.set(x,y,-.06);lib.add(g);st.lib.push({m:g.material,on:.3+f*.5+i*.36});
      const bk=rng(f*10+i);for(let k=0;k<3;k++)lib.add(mesh(new THREE.BoxGeometry(1.9,.05,.02),mat(0x9c6a3a),x,y-h*.32+k*.62,-.04,false));for(let k=0;k<14;k++)lib.add(mesh(new THREE.BoxGeometry(.09,.26+bk()*.18,.02),mat([0xa5583a,0x6d7a6a,0xcf9a4a,0x7a5a52][k%4]),x-.85+k*.13,y-h*.32+(k%3)*.62+.2,-.035,false));
      for(const dx of[-1.36,1.36])lib.add(mesh(new THREE.BoxGeometry(.12,h+.2,.22),fr,x+dx,y,0));lib.add(mesh(new THREE.BoxGeometry(2.7,.07,.14),fr,x,y+h*.22,0))}
    for(let i=0;i<4;i++)lib.add(mesh(new THREE.BoxGeometry(5,.16,1.6-i*.38),wall,0,.08+i*.16,1.2-i*.19));
    // 街面
    sc.add(mesh(new THREE.PlaneGeometry(190,10).rotateX(-Math.PI/2),mat(0x7d726c,{roughness:.7}),0,0,12),mesh(new THREE.BoxGeometry(190,.18,5.2),mat(0xc2b09a,{roughness:.9}),0,.09,4.4),mesh(new THREE.BoxGeometry(190,.2,.24),mat(0xe0d2be),0,.1,7.05),mesh(new THREE.PlaneGeometry(460,260).rotateX(-Math.PI/2),mat(0xa3937f,{roughness:.95}),0,-.02,-124),mesh(new THREE.BoxGeometry(190,1.6,1.6),mat(0xa8967f,{roughness:.9}),0,-.6,17.4));
    // 河：近处一片安静的水，留给后期压字
    const wat=new THREE.ShaderMaterial({uniforms:{t:{value:0}},vertexShader:'varying vec3 w;void main(){w=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}',fragmentShader:`varying vec3 w;uniform float t;float h(float n){return fract(sin(n*91.7)*4375.5);}float n1(float x){float i=floor(x),f=fract(x);return mix(h(i),h(i+1.),f*f*(3.-2.*f));}
      float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);float a=h(i.x+i.y*57.),b=h(i.x+1.+i.y*57.),c=h(i.x+(i.y+1.)*57.),d=h(i.x+1.+(i.y+1.)*57.);return mix(mix(a,b,f.x),mix(c,d,f.x),f.y);}
      void main(){float d=w.z-18.2;float r1=n2(vec2(w.x*.22+t*.25,w.z*1.5-t*.8)),r2=n2(vec2(w.x*.6-t*.3,w.z*3.6+t*1.2)),r3=n2(vec2(w.x*1.5+t*.4,w.z*8.-t*1.6));float rp=(r1-.5)*2.4+(r2-.5)*1.4+(r3-.5)*.7;float x=w.x+rp*(.8+d*.05);
       float c=n1(x*.5)*n1(x*.19+9.)*1.7;float fade=exp(-d*.075);vec3 col=mix(vec3(.075,.07,.075),vec3(.30,.2,.13),exp(-d*.055));col*=.8+.4*r1+.18*(r2-.5);col+=vec3(.5,.29,.11)*c*fade*(.3+.35*r2);
       float sun=exp(-pow((w.x+17.+rp*2.6)/(4.+d*.1),2.));col+=vec3(.7,.44,.2)*sun*(.12+.75*smoothstep(.45,.85,r2*.6+r3*.45));col+=vec3(.55,.36,.18)*smoothstep(.8,.97,r3*.55+r2*.5)*fade*.6;gl_FragColor=vec4(col*vec3(.62,.6,.62),1.);}`});
    const wt=new THREE.Mesh(new THREE.PlaneGeometry(260,90).rotateX(-Math.PI/2),wat);wt.position.set(0,-.9,63);sc.add(wt);st.wat=wat;
    const rl=mat(0xe2d3bc,{roughness:.7});sc.add(mesh(new THREE.BoxGeometry(190,.09,.12),rl,0,1.15,18),mesh(new THREE.BoxGeometry(190,.06,.08),rl,0,.75,18));{const pg=new THREE.InstancedMesh(new THREE.BoxGeometry(.13,1.05,.13),rl,96);const m4=new THREE.Matrix4();for(let i=0;i<96;i++){m4.makeTranslation(-95+i*2,.68,18);pg.setMatrixAt(i,m4)}sc.add(pg)}
    const ln=mat(0xf3e6d0,{roughness:.8});for(let i=-22;i<23;i++)sc.add(mesh(new THREE.BoxGeometry(2.2,.012,.14),mat(0xa8948a,{roughness:.8}),i*4,.008,11.1,false));for(let i=0;i<9;i++)sc.add(mesh(new THREE.BoxGeometry(.5,.012,3.6),ln,13.2+i*.95-4,.01,10.6,false));
    // 早点铺、阿姨、排队的人
    const sg=makeStall({time:'morning'});sg.group.position.set(-2.2,.18,5.2);sc.add(sg.group);sc.updateMatrixWorld(true);
    const bd=sg.anchors&&sg.anchors.board?sg.group.localToWorld(sg.anchors.board.clone()):V(-2.2,1,5.4);const A=makeHero('aunt',{light:false});A.root.position.set(bd.x,.18,bd.z-.48);A.setGlow(1.1);sc.add(A.root);st.A=A;
    const sp=sg.anchors&&sg.anchors.steam?sg.group.localToWorld(sg.anchors.steam.clone()):V(-1.2,1.3,5.5);st.steam=makeSteam(sc,{pos:sp,size:1.5,n:30,seed:3,color:0xfff0dc}); practical(sc,[bd.x,2.6,bd.z+.6],0xffc27a,5,7);
    const kinds=['courier','nurse','coder','office','musician','elder','teen','worker'];
    // 人行道上来来往往（按走过的距离定腿，不打滑）
    for(let i=0;i<13;i++){const e=makeExtra(kinds[i%8],40+i);sc.add(e.root);e.setGlow&&e.setGlow(1.1);const dir=i%2?1:-1;const h=halo(0xffb45a,.9);sc.add(h);st.ppl.push({e,h,dir,x0:-24+i*4.1+(r()-.5)*2,z:6.2-(i%3)*.75+(i%2?.2:0)+(Math.abs(-24+i*4.1+2)<5?.5:0),v:1.05+r()*.45})}
    const dt=(x,y,z,s)=>{const h=halo(0xffb45a,s);h.position.set(x,y,z);h.setV(.8);sc.add(h)};dt(bd.x,1.25,bd.z+.35,1.5);
    // 车
    [[0xc9563f,-46,12.4,1,5.2],[0xe9e2d4,34,9.4,-1,5.6],[0x5f8a96,66,9.5,-1,5],[0xd9a441,-74,12.6,1,5.4]].forEach(([c,x,z,d,v])=>{const k=makeCar({color:c});k.group.rotation.y=d*Math.PI/2;sc.add(k.group);st.cars.push({k,x,z,d,v})});
    const c3=makeCar({color:0xb9b2a6});c3.group.position.set(-20.4,0,9.5);c3.group.rotation.y=Math.PI/2;sc.add(c3.group);
    [[-19.5,6],[-7.8,6.2],[4.6,6],[12.4,6.2],[-31,6],[-40,6],[-49,6.1],[33,6],[42,6.1],[51,6],[-58,6],[60,6]].forEach(([x,z],i)=>{const q=makeTree(20+i);const g=q.group||q;g.position.set(x,.1,z);g.scale.setScalar(.8);sc.add(g)});
    [-44,-24,-4.8,9.4,30,48].forEach(x=>{const q=makeLamp('morning');const g=q.group||q;g.position.set(x,.1,6.7);sc.add(g)});
    for(let i=0;i<9;i++){const q=makeBike([0x2f9e8f,0xe0a12e,0x3f7fc4][i%3]);const g=q.group||q;g.position.set(5.6+i*.62,.18,5.9+(r()-.5)*.2);g.rotation.y=(r()-.5)*.25+.1;sc.add(g)}
    // 前景：河这边两栋矮楼的屋顶，太阳能热水器、天线、水箱、晾衣绳、树梢；中间让出来给字
    st.near=[[-21.8,63,19,3,51],[31.2,57,22,3,52]].map(([x,z,w,f,sd])=>{const o=makeOldBlock({w,floors:f,seed:sd,lit:.5,time:'morning',warm:1});o.group.position.set(x,0,z);sc.add(o.group);o.setLit(.8,1);return {o,x,z,w,H:o.height}});
    const dkm=mat(0x4b3f3a,{roughness:.7}),tk=mat(0xc9c3b8,{roughness:.35,metalness:.3}),tb=mat(0x2c2f3c,{roughness:.25,metalness:.4}),pt=mat(0x8f5a3c);
    const solar=()=>{const g=new THREE.Group();const c=mesh(new THREE.CylinderGeometry(.27,.27,2,18),tk,0,1.55,-.55);c.rotation.z=Math.PI/2;g.add(c);for(let i=0;i<11;i++){const q=mesh(new THREE.CylinderGeometry(.045,.045,1.9,8),tb,-.85+i*.17,.85,.12);q.rotation.x=-.75;g.add(q)}for(const e of[-.9,.9])g.add(mesh(new THREE.BoxGeometry(.05,1.5,.05),dkm,e,.75,-.6),mesh(new THREE.BoxGeometry(.05,.05,1.5),dkm,e,.1,.1));return g};
    const ant=h=>{const g=new THREE.Group();g.add(mesh(new THREE.CylinderGeometry(.025,.03,h,8),dkm,0,h/2,0));for(let i=0;i<6;i++)g.add(mesh(new THREE.BoxGeometry(1.1-i*.13,.03,.03),dkm,0,h-.1-i*.17,0));return g};
    st.near.forEach(({x,z,w,H},k)=>{const put=(o,dx,dz,ry=0,s=1)=>{o.position.set(x+dx,H,z+dz);o.rotation.y=ry;o.scale.setScalar(s);sc.add(o)};
      (k?[-8.2,-5.4,-2.2,1.2]:[7.6,4.8,1.6,-1.6]).forEach((dx,i)=>put(solar(),dx,-1.6-(i%2)*2.2,(i%3-1)*.12,1.12));put(ant(3.6),k?-9.6:8.9,-4.4,.5);put(ant(2.8),k?-3.6:3.1,-5,-.4);
      const wt2=new THREE.Group();wt2.add(mesh(new THREE.CylinderGeometry(.85,.85,1.7,24),tk,0,1.35,0),mesh(new THREE.CylinderGeometry(.3,.85,.3,24),tk,0,2.35,0),mesh(new THREE.BoxGeometry(1.7,.5,1.7),dkm,0,.25,0));put(wt2,k?4.4:-4.6,-3.4)});
    [[-11.3,63,.95,71],[19.4,58.5,.9,72],[-13,57,.8,73]].forEach(([x,z,s,sd])=>{const q=makeTree(sd);const g=q.group||q;g.position.set(x,-.9,z);g.scale.set(s,s*1.1,s);sc.add(g)});
    // 薄雾：几层很淡的横带
    st.mist=[[-9,3.2,-9,.34],[14,4.5,-26,.42],[-20,7,-30,.42],[6,2.2,1.5,.14]].map(([x,y,z,o],i)=>{const h=halo(0xffd9a4,1);h.scale.set(76,9+i*2,1);h.position.set(x,y,z);h.setV(o);sc.add(h);return {h,x}});
    // 鸽子
    const bm=mat(0x8d7f78,{roughness:.8}),bg=mat(0x5f5654,{roughness:.8}); const wg=new THREE.BufferGeometry(); wg.setAttribute('position',new THREE.Float32BufferAttribute([0,0,.09, 0,0,-.1, .24,0,.06, .24,0,-.07, .46,0,-.1],3)); wg.setIndex([0,2,1,1,2,3,2,4,3]); wg.computeVertexNormals(); const wmA=new THREE.MeshStandardMaterial({color:0x7d706a,side:THREE.DoubleSide,roughness:.8});
    for(let i=0;i<26;i++){const g=new THREE.Group(),bod=mesh(new THREE.SphereGeometry(.075,10,8),i%4?bm:bg);bod.scale.set(.85,.8,2.1);const hd=mesh(new THREE.SphereGeometry(.05,8,6),i%4?bm:bg,0,.045,.16);const tl=mesh(new THREE.BoxGeometry(.09,.012,.16),i%4?bm:bg,0,.01,-.2);const wl=mesh(wg,wmA),wr=mesh(wg,wmA);wr.scale.x=-1;g.add(bod,hd,tl,wl,wr);g.scale.setScalar(1.75);sc.add(g);
      st.birds.push({g,wl,wr,o:[(r()-.5)*7,(r()-.5)*3.2,(r()-.5)*7],ph:r()*6.28,f:4.3+r()*1.1,lag:r()*.5})}
    return st},
  update(st,b,ctx){ const t=b*ctx.spb, col=new THREE.Color();
    st.w.forEach((w,i)=>{const k=ss(b,w.on,w.on+.28), pop=1+.55*Math.max(0,1-Math.abs(b-w.on-.3)/.5)*(w.on>0?1:0); col.setRGB(.2,.17,.17).lerp(w.c,k).multiplyScalar(lerp(.8,w.k*pop,k)); st.im.setColorAt(i,col); col.setRGB(.34,.24,.17).lerp(new THREE.Color(1,.72,.42),k).multiplyScalar(lerp(.7,1,k)); st.cr.setColorAt(i*2,col); st.cr.setColorAt(i*2+1,col)}); if(st.im.instanceColor)st.im.instanceColor.needsUpdate=true; if(st.cr.instanceColor)st.cr.instanceColor.needsUpdate=true;
    st.lib.forEach(l=>{const k=ss(b,l.on,l.on+.3);l.m.color.setRGB(lerp(.2,.72,k),lerp(.18,.42,k),lerp(.18,.17,k))});
    const sr=ss(b,-2,16); st.sun.position.y=st.sun2.position.y=lerp(38,45,sr); st.sun.setV(lerp(.75,1.15,sr)); st.sun2.setV(1.3);
    st.ppl.forEach(({e,h,dir,x0,z,v},i)=>{const s=v*t+i*.31,x=x0+dir*v*t; e.root.rotation.set(0,dir*Math.PI/2,0); M.walk(e,s,{}); e.root.position.x=x; e.root.position.z=z; e.root.position.y=.18+(e.root.position.y>.1?0:e.root.position.y); h.position.set(x+dir*.12,1.2,z+.3); h.setV(.75)});
    const kn=Math.sin(b*Math.PI); M.setPose(st.A,{...M.P(st.A,'knead'),spine:[.2+.06*kn,0,0]}); st.A.face({smile:.8}); st.steam.update(t+20,1);
    st.cars.forEach(c=>c.k.group.position.set(c.x+c.d*c.v*t,0,c.z));
    st.birds.forEach((q,i)=>{const u=(b-.6-q.lag)/16, p=V(lerp(-24,34,u)+q.o[0]*(1+u*.6),lerp(15,36,Math.pow(clamp(u*1.05,0,1.5),.55))+q.o[1]+Math.sin(t*1.3+q.ph)*.25,lerp(42,58,u)+q.o[2]*.9+2.4*Math.sin(u*5)); q.g.visible=b>.5+q.lag; q.g.position.copy(p); const d=V(42,lerp(16,8,clamp(u)),-10+12*Math.cos(u*5)); q.g.rotation.set(0,0,0); q.g.rotation.y=Math.atan2(d.x,d.z); q.g.rotateX(-Math.atan2(d.y,Math.hypot(d.x,d.z))*.7); q.g.rotateZ(-.2*Math.sin(u*5+q.ph*.1)); const gl=smooth(clamp(Math.sin(t*.9+q.ph)*1.6-.6)); const f=Math.sin(t*q.f*6.283+q.ph)*lerp(.95,.1,gl)+.12; q.wl.rotation.z=f; q.wr.rotation.z=-f});
    st.mist.forEach((m,i)=>m.h.position.x=m.x+Math.sin(t*.12+i)*2+t*.25);
    st.wat.uniforms.t.value=t; const s=.72*(1-Math.exp(-Math.max(0,b)*Math.max(0,b)/5))+.28*b/19.2; cam(ctx.camera,[lerp(-.6,6,s),lerp(14,23,s),lerp(56,98,s)],[lerp(.2,-1.5,s),lerp(8.6,3.5,s),0],lerp(34,40,s)); handheld(ctx.camera,t+9,.015,5);
  }}};
