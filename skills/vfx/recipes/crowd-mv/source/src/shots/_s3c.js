// s3_lesson / s3_note / s3_read 共用：画中画、连线手机、笔、本子、掌心反算
import * as THREE from 'three';
import {mat,mesh,canvasTex,rng,clamp,lerp,V,FONT} from '../util.js';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
export const rbox=(w,h,d,r=.01,s=3)=>new RoundedBoxGeometry(w,h,d,s,Math.min(r,w/2.01,h/2.01,d/2.01));
let busy=false;
// 画中画：mesh 被画到的时候，先把 before() 摆好的那一套用 cam 渲进自己的贴图
export function liveMap(msh,scene,cam,sizeOf,before,after){
  let rt=null; msh.frustumCulled=false;
  msh.onBeforeRender=(r)=>{ if(busy||!msh.userData.live)return; busy=true;
    const prev=r.getRenderTarget(); const [w,h]=sizeOf(prev?prev.width:1920,prev?prev.height:1080);
    if(!rt||rt.width!==w||rt.height!==h){rt?.dispose();rt=new THREE.WebGLRenderTarget(w,h,{type:THREE.HalfFloatType,samples:prev&&prev.samples?4:0,minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter});msh.material.map=rt.texture;msh.material.needsUpdate=true}
    const ac=r.autoClear;r.autoClear=true;const bg=scene.background; before();
    r.setRenderTarget(rt);r.clear();r.render(scene,cam);r.setRenderTarget(prev);after();scene.background=bg;r.autoClear=ac;busy=false; };
  // 先给一张空贴图，免得第一帧换程序
  msh.material.map=new THREE.DataTexture(new Uint8Array([10,14,22,255]),1,1);msh.material.map.needsUpdate=true;
}
export function screenMat(o={}){return new THREE.MeshBasicMaterial({color:0xffffff,toneMapped:false,fog:false,...o})}
// 连线手机（屏幕朝 +Z）。live=画面贴图的网格；ui=界面层
export function callPhone({w=.098,h=.2,bubble=false}={}){
  const g=new THREE.Group(); g.add(mesh(rbox(w,h,.009,.008),mat(0x1b2230,{roughness:.35})));
  const sw=w*.93,sh=h*.955; const live=new THREE.Mesh(new THREE.PlaneGeometry(sw,sh),screenMat());live.position.z=.0052;g.add(live);
  const uiT=canvasTex(512,1050,(c,W,H)=>{c.clearRect(0,0,W,H);
    c.fillStyle='rgba(12,20,34,.45)';c.beginPath();c.roundRect(24,H-190,W-48,150,70);c.fill();
    const btn=(x,col,f)=>{c.fillStyle=col;c.beginPath();c.arc(x,H-115,46,0,7);c.fill();c.strokeStyle='#fff';c.fillStyle='#fff';c.lineWidth=7;c.lineCap='round';f(x,H-115)};
    btn(120,'rgba(255,255,255,.22)',(x,y)=>{c.beginPath();c.roundRect(x-9,y-22,18,30,9);c.fill();c.beginPath();c.arc(x,y-4,18,.2,2.94);c.stroke();c.beginPath();c.moveTo(x,y+14);c.lineTo(x,y+22);c.stroke()});
    btn(256,'#e2574c',(x,y)=>{c.beginPath();c.arc(x,y+16,26,3.6,5.8);c.lineWidth=13;c.stroke()});
    btn(392,'rgba(255,255,255,.22)',(x,y)=>{c.beginPath();c.roundRect(x-24,y-14,32,28,6);c.fill();c.beginPath();c.moveTo(x+12,y);c.lineTo(x+24,y-12);c.lineTo(x+24,y+12);c.closePath();c.fill()});
  });
  const ui=new THREE.Mesh(new THREE.PlaneGeometry(sw,sh),screenMat({map:uiT,transparent:true}));ui.position.z=.0056;g.add(ui);
  const stand=mesh(rbox(w*.7,.05,.05,.01),mat(0xd8cdb8));stand.position.set(0,-h*.42,-.03);g.add(stand);
  return {group:g,live,ui,w:sw,h:sh};
}
export function bubbleTex(txt,bg='#fff3dc',fg='#4a3420'){return canvasTex(1024,220,(c,W,H)=>{c.clearRect(0,0,W,H);c.fillStyle=bg;c.beginPath();c.roundRect(8,8,W-16,170,80);c.fill();c.beginPath();c.moveTo(130,170);c.lineTo(110,214);c.lineTo(190,172);c.fill();c.fillStyle=fg;c.font='700 78px '+FONT;c.textAlign='center';c.textBaseline='middle';c.fillText(txt,W/2,96)})}
export function pen(col=0x2f6fb0){const g=new THREE.Group();const b=mesh(new THREE.CapsuleGeometry(.0055,.12,4,10),mat(col,{roughness:.4}));const t=mesh(new THREE.ConeGeometry(.005,.018,10),mat(0x222831));t.position.y=-.073;t.rotation.x=Math.PI;const c=mesh(new THREE.CapsuleGeometry(.0064,.02,4,10),mat(0xf0ede4));c.position.y=.052;g.add(b,t,c);return g}
// 线段图：k=画到哪
export function drawLines(c,W,H,k){c.fillStyle='#fbf7ec';c.fillRect(0,0,W,H);c.strokeStyle='rgba(120,150,190,.35)';c.lineWidth=2;for(let y=60;y<H;y+=46){c.beginPath();c.moveTo(20,y);c.lineTo(W-20,y);c.stroke()}
  const L=(x0,y0,x1,y1,a,b,col='#24324a',w=9)=>{const t=clamp((k-a)/(b-a));if(t<=0)return;c.strokeStyle=col;c.lineWidth=w;c.lineCap='round';c.beginPath();c.moveTo(x0,y0);c.lineTo(lerp(x0,x1,t),lerp(y0,y1,t));c.stroke()};
  L(70,150,300,150,0,.12);L(70,130,70,172,.1,.13);L(300,130,300,172,.12,.15);
  L(70,290,300,290,.18,.3);L(300,290,530,290,.3,.4);L(530,290,760,290,.4,.5);for(const[x,t]of[[70,.2],[300,.3],[530,.4],[760,.5]])L(x,268,x,314,t,t+.03);
  const t=clamp((k-.55)/.25);if(t>0){c.strokeStyle='#e07b2e';c.lineWidth=9;c.beginPath();c.moveTo(70,360);c.bezierCurveTo(70,360+50*t,lerp(70,415,t),350,lerp(70,415,t),390);c.stroke();if(t>.5){const u=(t-.5)*2;c.beginPath();c.moveTo(415,390);c.bezierCurveTo(415,350,lerp(415,760,u),410,lerp(415,760,u),360);c.stroke()}}
  if(k>.82){c.fillStyle='#e07b2e';c.font='700 70px '+FONT;c.textAlign='center';c.globalAlpha=clamp((k-.82)/.08);c.fillText('?',415,470);c.globalAlpha=1}}
export function liveCanvas(w,h){ if(typeof document==='undefined')return{tex:new THREE.Texture(),paint(){}};const c=document.createElement('canvas');c.width=w;c.height=h;const g=c.getContext('2d');const tex=new THREE.CanvasTexture(c);tex.colorSpace=THREE.SRGBColorSpace;tex.anisotropy=4;let last=null;return{tex,paint(key,f){if(key===last)return;last=key;f(g,w,h);tex.needsUpdate=true}}}
// 会合上的练习本：朝 +Y 摊开，书脊沿 Z；set(1)=摊开 0=合上
export function notebook(col=0x3f7fb8,W=.15,D=.21){const g=new THREE.Group();const page=canvasTex(300,420,(c,w,h)=>{c.fillStyle='#fbf8f0';c.fillRect(0,0,w,h);const r=rng(5);c.strokeStyle='rgba(110,140,185,.4)';c.lineWidth=2;for(let y=40;y<h;y+=30){c.beginPath();c.moveTo(16,y);c.lineTo(w-16,y);c.stroke()}c.strokeStyle='#3b4660';c.lineWidth=4;for(let y=34;y<h-90;y+=30){let x=26;while(x<w-60-r()*80){const l=8+r()*16;c.beginPath();c.moveTo(x,y-10*r());c.lineTo(x+l,y-12*r());c.moveTo(x+l*.4,y-18);c.lineTo(x+l*.5,y);c.stroke();x+=l+8}}});
  const pm=new THREE.MeshStandardMaterial({map:page,roughness:.85});
  const half=(s)=>{const p=new THREE.Group();const cov=mesh(rbox(W,.003,D,.002),mat(col));cov.position.set(s*W/2,.0015,0);const pg=mesh(rbox(W*.96,.007,D*.96,.002),mat(0xf2ede0));pg.position.set(s*W/2,.0065,0);const f=new THREE.Mesh(new THREE.PlaneGeometry(W*.95,D*.95),pm);f.rotation.x=-Math.PI/2;f.rotation.z=Math.PI;f.position.set(s*W/2,.0103,0);f.receiveShadow=true;p.add(cov,pg,f);return p};
  const a=half(1),b=half(-1);g.add(a,b);return{group:g,set(k){b.rotation.z=-(1-k)*Math.PI*.985;b.position.y=(1-k)*.021}}}
// 屏幕坐标(-1..1) -> 相机前方 d 处的点（相机在原点朝 -Z）
export const ndc=(x,y,fov,asp,d)=>{const t=Math.tan(fov*Math.PI/360)*d;return V(x*t*asp,y*t,-d)};
// 孩子写的纸条：正面朝 +Z，字正；set(k) 0=对折 1=展开；glow(v)
export function kidNote(W=.17,H=.125){ const g=new THREE.Group();
  const tex=canvasTex(1020,750,(c,w,h)=>{c.fillStyle='#fff6e0';c.fillRect(0,0,w,h);c.strokeStyle='rgba(120,150,195,.45)';c.lineWidth=3;for(let y=90;y<h;y+=92){c.beginPath();c.moveTo(0,y);c.lineTo(w,y);c.stroke()}c.strokeStyle='rgba(215,110,100,.5)';c.beginPath();c.moveTo(80,0);c.lineTo(80,h);c.stroke();
    c.textAlign='center';c.textBaseline='middle';const S=[[WORDS.note[0],215,215,-.13,300],[WORDS.note[1],520,250,.1,250],[WORDS.note[2],330,530,.08,275],[WORDS.note[3],655,500,-.12,320]];
    for(const[s,x,y,r,z]of S){c.save();c.translate(x,y);c.rotate(r);c.transform(1,.05*Math.sign(r),-.08,1,0,0);c.font=`400 ${z}px "ZCOOL KuaiLe"`;c.lineJoin='round';c.lineWidth=7;c.strokeStyle='#142c74';c.fillStyle='#142c74';c.fillText(s,0,0);c.strokeText(s,0,0);c.restore()}
    // 蜡笔小太阳
    c.strokeStyle='#ee8a2a';c.lineWidth=12;c.lineCap='round';c.beginPath();c.arc(850,200,58,.2,6.6);c.stroke();for(let i=0;i<9;i++){const a=i*.7+.1;c.beginPath();c.moveTo(850+82*Math.cos(a),200+82*Math.sin(a));c.lineTo(850+(108+i%3*8)*Math.cos(a),200+(108+i%3*8)*Math.sin(a));c.stroke()}
    c.lineWidth=7;c.beginPath();c.arc(850,205,26,.3,2.8);c.stroke();c.beginPath();c.arc(830,184,4,0,7);c.arc(870,184,4,0,7);c.stroke()});
  const m=new THREE.MeshStandardMaterial({map:tex,roughness:.9,side:THREE.FrontSide,emissive:0xffb45a,emissiveMap:tex,emissiveIntensity:0}); const bm=new THREE.MeshStandardMaterial({color:0xf3e6c8,roughness:.9,side:THREE.BackSide,emissive:0xffa040,emissiveIntensity:0});
  const half=(s)=>{const p=new THREE.Group();const q=new THREE.PlaneGeometry(W/2,H,6,1);q.translate(s*W/4,0,0);const u=q.attributes.uv,ps=q.attributes.position;for(let i=0;i<u.count;i++){u.setX(i,(ps.getX(i)+W/2)/W);ps.setZ(i,.006*Math.sin((ps.getX(i)/W+.5)*9))}q.computeVertexNormals();const a=new THREE.Mesh(q,m),b=new THREE.Mesh(q,bm);a.castShadow=true;p.add(a,b);return p};
  const a=half(-1),b=half(1);g.add(a,b);
  const grip=(s,o=0)=>{g.updateWorldMatrix(true,false);return g.localToWorld(V(s*lerp(W*.53,.03,o),lerp(-.042,-.028,o),lerp(-.05,-.032,o)))};return{group:g,W,H,grip,set(k){const f=(1-k)*Math.PI*.96;a.rotation.y=f*.5;b.rotation.y=-f*.5},glow(v){m.emissiveIntensity=v;bm.emissiveIntensity=v*.8}} }
// 爸爸的公文包：底在 y=0，正面朝 +Z；set(k) 掀盖；seam(v) 包缝透光；mouth=包口
export function dadBag(){ const g=new THREE.Group(),L=mat(0x6b4128,{roughness:.55}),D=mat(0x4d2e1c,{roughness:.6}),G=mat(0xc9a45c,{roughness:.35,metalness:.5}); const W=.38,H=.25,T=.11;
  const side=(z)=>g.add(mesh(rbox(W,H,.014,.007),L,0,H/2,z)); side(-T/2);side(T/2); for(const s of[-1,1])g.add(mesh(rbox(.014,H*.97,T,.006),D,s*(W/2-.008),H*.485,0)); g.add(mesh(rbox(W,.016,T+.012,.007),D,0,.008,0)); const inn=mesh(new THREE.BoxGeometry(W*.94,.01,T*.9),mat(0x20140d),0,H*.35,0);g.add(inn);
  g.add(mesh(rbox(W*.62,H*.42,.02,.01),L,-.0,H*.3,T/2+.012)); for(const s of[-1,1])g.add(mesh(rbox(.028,H*.98,.006,.003),D,s*W*.32,H/2,T/2+.01));
  // 里头的文件
  const paps=[0xe9e2d0,0xcfd8e2,0xe6d9b8];paps.forEach((c,i)=>g.add(mesh(new THREE.BoxGeometry(W*.8-i*.03,H*.8,.006),mat(c),-.01+i*.012,H*.52+i*.006,-.03+i*.014)));
  const flap=new THREE.Group();flap.position.set(0,H+.002,-T/2);const top=mesh(rbox(W*1.01,.012,T+.02,.006),L,0,0,(T+.012)/2);const fr=mesh(rbox(W*1.01,H*.44,.012,.006),L,0,-H*.21,T+.022);const cl=mesh(rbox(.045,.035,.012,.004),G,0,-H*.36,T+.03);flap.add(top,fr,cl);g.add(flap);
  const handle=mesh(new THREE.TorusGeometry(.055,.009,8,20,Math.PI),D,0,H+.004,0);handle.scale.y=.8;g.add(handle);
  const sm=new THREE.MeshBasicMaterial({color:new THREE.Color(0,0,0),transparent:true,blending:THREE.AdditiveBlending,depthWrite:false,fog:false});const seams=new THREE.Group();const mk=(w,h,d,x,y,z)=>{const o=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),sm);o.position.set(x,y,z);seams.add(o)};mk(W*.94,.003,.004,0,H*.555,T/2+.026);for(const s of[-1,1]){mk(.002,.003,T*.9,s*W*.507,H-.006,0);}g.add(seams);
  const pl=new THREE.PointLight(0xffa84a,0,.9,1.6);pl.position.set(0,H*.62,T/2+.09);g.add(pl);const pin=new THREE.PointLight(0xffa84a,0,.6,1.5);pin.position.set(0,H*.9,0);g.add(pin); const mouth=new THREE.Object3D();mouth.position.set(0,H+.01,0);g.add(mouth);
  return{group:g,W,H,T,mouth,set(k){flap.rotation.x=-k*1.95},seam(v,open=0){const c=v*(1-.95*open);sm.color.setRGB(1.15*c,.46*c,.1*c);pl.intensity=.3*v;pin.intensity=.35*v*open}} }
