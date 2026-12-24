// 室外：天空、老楼、街道、早点铺、推车、坡道、车、跑道。全部合并几何，图案和窗灯在着色器里算，没有真灯（灯由镜头用 practical 放在 anchors.lamp）。
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {rng,clamp,lerp,smooth,canvasTex,FONT,V} from './util.js';

const TT={ // 每个时刻：窗灯比例、灯亮度、未亮玻璃颜色、远雾
  night  :{lit:.42,lamp:1,  glass:[.030,.046,.075],haze:0x1b2634,far:0x141c28,sign:.75,warmMul:1.15},
  predawn:{lit:.30,lamp:.85,glass:[.085,.12,.18],  haze:0x4d5c74,far:0x3c4960,sign:.85,warmMul:1.15},
  dawn   :{lit:.22,lamp:.4, glass:[.24,.29,.36],   haze:0xa8a5a8,far:0x8d8c96,sign:.75,warmMul:1.2},
  sunrise:{lit:.28,lamp:.25,glass:[.62,.44,.27],   haze:0xffbf80,far:0xd9935c,sign:.95,warmMul:1.5},
  morning:{lit:.14,lamp:0,  glass:[.42,.46,.48],   haze:0xf3d8b4,far:0xd2b698,sign:.9,warmMul:1.3},
};
const T_=t=>TT[t]||TT.night;
const _cc=new Map(),_tc=new THREE.Color();
function C(h,m=1){ if(Array.isArray(h))return m===1?h:h.map(v=>v*m); let a=_cc.get(h); if(!a){_tc.set(h);a=[_tc.r,_tc.g,_tc.b];_cc.set(h,a)} return m===1?a:a.map(v=>v*m) }
const pick=(R,a)=>a[Math.floor(R()*a.length)%a.length];
const HP=Math.PI/2;

// ---------- 材质 ----------
const PGLSL=`
varying float vPt;varying vec3 vO;varying vec3 vNo;uniform float uLitK;uniform vec3 uLitC;uniform vec3 uAmb;
float cH(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float cN(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(cH(i),cH(i+vec2(1.,0.)),f.x),mix(cH(i+vec2(0.,1.)),cH(i+vec2(1.,1.)),f.x),f.y);}
float cL(float x,float w){float d=fwidth(x)+1e-5;float f=abs(fract(x-.5)-.5);return mix(1.-smoothstep(w,w+d,f),w*2.,smoothstep(.25,.7,d));}
`;
const PMAIN=`
float pk=floor(vPt+.002),pf=max(0.,vPt-pk);vec3 pEm=vec3(0.);
vec2 q=abs(vNo.y)>.6?vO.xz:(abs(vNo.x)>abs(vNo.z)?vec2(vO.z,vO.y):vO.xy);
float gr0=cN(q*1.7)*.6+cN(q*6.3+9.)*.4;
if(pk<.5){diffuseColor.rgb*=.93+.14*gr0;}
else if(pk<1.5){vec2 t=vec2(q.x/.24,q.y/.12);t.x+=.5*mod(floor(t.y),2.);float g=max(cL(t.x,.03),cL(t.y,.05));float fd=1.-smoothstep(.3,1.,fwidth(t.y));
 diffuseColor.rgb*=(1.-.22*g)*(1.+(cH(floor(t))-.5)*.16*fd);float s=cN(vec2(q.x*2.3,q.y*.16))*cN(vec2(q.x*7.,q.y*.35+4.));diffuseColor.rgb*=mix(vec3(1.),vec3(.62,.62,.6),smoothstep(.26,.66,s)*.5);diffuseColor.rgb*=.86+.2*gr0;}
else if(pk<2.5){vec2 t=q/vec2(.5,.25);t.x+=.5*mod(floor(t.y),2.);float g=max(cL(t.x,.02),cL(t.y,.035));float fd=1.-smoothstep(.3,1.,fwidth(t.y));diffuseColor.rgb*=(1.-.32*g)*(1.+(cH(floor(t))-.5)*.3*fd)*(.8+.32*gr0);}
else if(pk<3.5){float n=cN(q*38.);float p=smoothstep(.55,.6,cN(q*.35+3.));float ck=smoothstep(.022,.0,abs(cN(q*1.3+7.)*.8+cN(q*5.)*.2-.5))*.22*smoothstep(.5,.75,cN(q*.23+11.));float fd=1.-smoothstep(.02,.12,fwidth(q.x));diffuseColor.rgb*=(.86+.28*n*fd+.12*cN(q*.6))*(1.-.16*p)*(1.-ck*fd);}
else if(pk<4.5){float w=q.x/.16;float fd=1.-smoothstep(.2,.8,fwidth(w));float s=sin(w*6.2831);diffuseColor.rgb*=(1.+.28*s*fd)*(.85+.22*gr0);float r=smoothstep(.62,.8,cN(q*vec2(1.6,.8)+2.));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.16,.08,.045),r*.35);}
else if(pk<5.5){float s=cN(vec2(q.x*1.6,q.y*.14))*.6+cN(vec2(q.x*5.,q.y*.3+4.))*.4;diffuseColor.rgb*=mix(1.03,.8,smoothstep(.4,.85,s))*(.87+.22*gr0);}
else if(pk<6.5){float w=q.y/.1;float fd=1.-smoothstep(.2,.8,fwidth(w));float f=fract(w);diffuseColor.rgb*=mix(.86,(.62+.55*smoothstep(0.,.35,f)*(1.-.45*smoothstep(.6,1.,f))),fd)*(.82+.28*gr0);}
else if(pk<8.5){float cv=pk>7.5?1.:0.;vec2 cs=mix(vec2(3.1,3.2),vec2(1.6,3.5),cv);vec2 t=q/cs;vec2 id=floor(t),f=fract(t);
 if(abs(vNo.y)>.6){diffuseColor.rgb*=.8;}else{
 vec2 m=mix(vec2(.24,.25),vec2(.05,.13),cv);vec2 aa=fwidth(t)+.001;float in1=smoothstep(m.x-aa.x,m.x+aa.x,f.x)*(1.-smoothstep(1.-m.x-aa.x,1.-m.x+aa.x,f.x))*smoothstep(m.y-aa.y,m.y+aa.y,f.y)*(1.-smoothstep(1.-m.y-aa.y,1.-m.y+aa.y,f.y));
 float h=cH(id+floor(vO.xz*0.)+vec2(vNo.x*7.,vNo.z*3.)+floor(diffuseColor.rg*97.));float row=cH(vec2(id.y,3.+cv));float th=pf*mix(1.,.55+row*.95,cv)*uLitK;float on=smoothstep(h-.01,h+.01,th)*step(.001,pf);
 vec3 gl=mix(diffuseColor.rgb*.45,uLitC*.0+diffuseColor.rgb*.62+vec3(.0,.012,.03),cv);
 diffuseColor.rgb=mix(diffuseColor.rgb*(.88+.2*gr0),gl,in1);float h2=cH(id+17.);vec3 lc=mix(vec3(1.,.62,.28),vec3(.92,.95,1.),step(mix(.8,.35,cv),h2));
 float inner=cv>.5?(.45+.55*smoothstep(.45,.95,f.y)):(.55+.45*smoothstep(.2,.8,f.y))*(.65+.35*smoothstep(.05,.2,abs(f.x-.5)));
 pEm=lc*on*in1*inner*(.45+.65*cH(id+5.));diffuseColor.rgb*=1.-on*in1*.7;}}
else if(pk<9.5){float s=step(.5,fract(q.x/.5));float fd=smoothstep(.3,.9,fwidth(q.x/.5));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.78,.74,.66),mix(s,.5,fd))*(.85+.2*gr0);}
else if(pk<10.5){vec2 t=q/.9;float g=max(cL(q.x/1.8,.02),cL(q.y/1.9,.03));float w=cN(q*vec2(.9,.35));diffuseColor.rgb*=(.7+.5*w)*(1.-.35*g);}
else if(pk<11.5){vec2 t=q/vec2(.21,.075);t.x+=.5*mod(floor(t.y),2.);float g=max(cL(t.x,.03),cL(t.y,.07));float fd=1.-smoothstep(.3,1.,fwidth(t.y));diffuseColor.rgb=mix(diffuseColor.rgb*(1.+(cH(floor(t))-.5)*.35*fd),vec3(.42,.38,.34),g*.6)*(.85+.22*gr0);}
else{vec2 t=q/vec2(.05,.05);float n=cN(q*22.);diffuseColor.rgb*=.88+.24*n;}
`;
function cityMat(o={},amb=null){ const u={value:1},uc={value:new THREE.Color(1,.7,.4)},ua={value:new THREE.Vector3(...(amb||[0,0,0]))}; const m=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.8,metalness:0,...o}); m.userData={litK:u,litC:uc};
  m.onBeforeCompile=s=>{ s.uniforms.uLitK=u; s.uniforms.uLitC=uc; s.uniforms.uAmb=ua;
    s.vertexShader='attribute float pt;varying float vPt;varying vec3 vO;varying vec3 vNo;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvPt=pt;vO=position;vNo=normal;');
    s.fragmentShader=PGLSL+s.fragmentShader.replace('#include <color_fragment>','#include <color_fragment>\n'+PMAIN).replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\ntotalEmissiveRadiance+=pEm+diffuseColor.rgb*uAmb*(.22+.78*exp(-max(0.,vO.y)*.23))*(.75+.25*vNo.y+.0);'); };
  m.customProgramCacheKey=()=>'city1'; return m }
const AMB={night:[.40,.27,.20],predawn:[.26,.19,.16],dawn:[.12,.08,.06],sunrise:[.16,.08,.03],morning:[.05,.04,.03]};
const _M={};
function M(k,time){ const kk=(k==='std'||k==='metal')?k+(time||''):k; if(_M[kk])return _M[kk]; let m;
  if(k==='std')m=cityMat({},AMB[time]); else if(k==='metal')m=cityMat({roughness:.32,metalness:.25},AMB[time]); else if(k==='far')m=cityMat({fog:false,roughness:1});
  else if(k==='glow')m=new THREE.MeshBasicMaterial({vertexColors:true});
  else if(k==='win')m=new THREE.MeshBasicMaterial({vertexColors:true,map:winAtlas()});
  else if(k==='sign')m=new THREE.MeshBasicMaterial({vertexColors:true,map:signAtlas()});
  else if(k==='add')m=new THREE.MeshBasicMaterial({vertexColors:true,map:radial(),blending:THREE.AdditiveBlending,transparent:true,depthWrite:false,fog:false});
  else if(k==='glass')m=new THREE.MeshStandardMaterial({color:0x9fb4c4,transparent:true,opacity:.16,roughness:.08,metalness:.1,depthWrite:false,side:THREE.DoubleSide});
  return _M[kk]=m }
let _wa,_sa,_ra;
function radial(){ return _ra||(_ra=canvasTex(128,128,(g)=>{const r=g.createRadialGradient(64,64,0,64,64,64);r.addColorStop(0,'rgba(255,255,255,1)');r.addColorStop(.25,'rgba(150,150,150,1)');r.addColorStop(.6,'rgba(42,42,42,1)');r.addColorStop(1,'rgba(0,0,0,1)');g.fillStyle=r;g.fillRect(0,0,128,128)})) }
// 窗内 8 格：0 双开帘 1 整幅帘 2 屋里吊灯柜子 3 厨房 4 玻璃 5 半帘 6 货架 7 办公室
function winAtlas(){ return _wa||(_wa=canvasTex(1024,1024,(g)=>{ const R=rng(77);
  const cell=(i,f)=>{g.save();g.translate((i%4)*256,Math.floor(i/4)*256);g.beginPath();g.rect(0,0,256,256);g.clip();f();g.restore()};
  const bg=(a,b)=>{const l=g.createLinearGradient(0,0,0,256);l.addColorStop(0,a);l.addColorStop(1,b);g.fillStyle=l;g.fillRect(0,0,256,256)};
  const cur=(x0,x1,c1,c2)=>{for(let x=x0;x<x1;x+=16){const l=g.createLinearGradient(x,0,x+16,0);l.addColorStop(0,c1);l.addColorStop(.5,c2);l.addColorStop(1,c1);g.fillStyle=l;g.fillRect(x,0,17,250)}};
  cell(0,()=>{bg('#fff','#b9a894');g.fillStyle='#8a7a68';g.fillRect(70,150,60,106);g.fillStyle='#d9c8b0';g.fillRect(140,60,46,60);cur(0,70,'#9c8a78','#e6d6c2');cur(190,256,'#9c8a78','#e6d6c2')});
  cell(1,()=>{bg('#ddd','#aaa');cur(0,256,'#a8988a','#efe2d2');g.fillStyle='rgba(60,40,20,.25)';g.fillRect(0,215,256,41)});
  cell(2,()=>{bg('#f4ead8','#8f7f6c');const r=g.createRadialGradient(128,40,4,128,40,170);r.addColorStop(0,'#fff');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,256,256);g.fillStyle='#6d5a48';g.fillRect(12,90,70,166);g.fillStyle='#55463a';g.fillRect(170,170,86,86);g.fillStyle='#fff';g.beginPath();g.ellipse(128,30,30,12,0,0,7);g.fill()});
  cell(3,()=>{bg('#fff','#c9c4b6');g.fillStyle='#8b8577';g.fillRect(0,40,256,46);for(let i=0;i<9;i++){g.fillStyle=pick(R,['#5b6b55','#7a5544','#44546a','#a08a4a','#3c3c3c']);const h=24+R()*46;g.fillRect(8+i*27,256-h,18,h)}});
  cell(4,()=>{bg('#fff','#8d8d8d');g.fillStyle='rgba(255,255,255,.5)';g.beginPath();g.moveTo(30,256);g.lineTo(120,0);g.lineTo(170,0);g.lineTo(80,256);g.fill()});
  cell(5,()=>{bg('#e6dccb','#9b8b78');cur(0,140,'#8f7f70','#dccbb6');g.fillStyle='#6a5a4c';g.fillRect(180,120,60,136)});
  cell(6,()=>{bg('#fff','#cfc4b0');for(let r=0;r<4;r++){for(let x=6;x<246;){const w=9+R()*13,h=20+R()*22,c=pick(R,['#a8574a','#5f7f94','#b89a58','#6f8a68','#d8d2c2','#e4dccb','#b88a5a','#6a6a70','#cfc6b4']);g.fillStyle=c;const y=58+r*62-h;if(R()<.5){g.beginPath();g.ellipse(x+w/2,y+4,w*.28,4,0,0,7);g.fill();g.beginPath();g.roundRect(x+1,y+7,w-2,h-7,4);g.fill();g.fillStyle='rgba(255,255,255,.55)';g.fillRect(x+2,y+h*.5,w-4,6)}else{const k=1+Math.floor(R()*3);for(let q=0;q<k&&x+w<250;q++){g.fillStyle=c;g.fillRect(x,y,w,h);g.fillStyle='rgba(255,255,255,.4)';g.fillRect(x+2,y+h*.3,w-4,h*.25);if(q<k-1)x+=w+1}}x+=w+3+(R()<.15?14:0)}g.fillStyle='#8d7c68';g.fillRect(0,58+r*62,256,5)}});
  const lampG=(x,y,q)=>{const r=g.createRadialGradient(x,y,2,x,y,q);r.addColorStop(0,'#fff');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(x-q,y-q,q*2,q*2)};
  cell(8,()=>{bg('#f7efdc','#c9b898');g.fillStyle='#e9e4d6';g.fillRect(0,130,256,126);g.strokeStyle='#bdb5a2';g.lineWidth=2;for(let i=0;i<9;i++){g.strokeRect(i*30,130,30,30);g.strokeRect(i*30,160,30,30)}for(let i=0;i<4;i++){g.fillStyle=['#a8372a','#2f5f4a','#a8372a','#8a6a3a'][i];g.fillRect(18+i*58,46,44,58);g.fillStyle='rgba(255,240,210,.8)';for(let k=0;k<4;k++)g.fillRect(24+i*58,54+k*12,30-k*4,5)}g.fillStyle='#7a5636';g.fillRect(10,196,100,9);g.fillRect(146,196,100,9);g.fillStyle='#4a3524';[18,96,154,232].forEach(x=>g.fillRect(x,204,7,52));g.fillStyle='#b5483a';[44,74,176,210].forEach(x=>g.fillRect(x,222,18,34));lampG(64,24,60);lampG(192,24,60)});
  cell(9,()=>{bg('#fbf6ea','#c4bcae');for(let i=0;i<3;i++){g.fillStyle='#7d6a58';g.fillRect(12+i*82,44,68,100);g.fillStyle='#dfe9ee';g.fillRect(17+i*82,49,58,90);g.fillStyle='#fff';g.fillRect(17+i*82,49,16,90);g.fillStyle='#8a7560';g.fillRect(10+i*82,152,72,8);g.fillStyle='#2f3238';g.beginPath();g.roundRect(24+i*82,176,44,50,9);g.fill();g.fillRect(42+i*82,224,8,32);for(let k=0;k<4;k++){g.fillStyle=pick(R,['#a8574a','#5f7f94','#d8c27a','#5f8a70']);g.fillRect(18+i*82+k*12,138,7,15)}}lampG(128,16,90)});
  cell(10,()=>{bg('#fff','#dfe2dc');g.fillStyle='#e9efe9';g.fillRect(0,150,256,106);g.fillStyle='#4f8f74';g.fillRect(0,150,256,12);for(let r=0;r<3;r++)for(let i=0;i<14;i++){g.fillStyle=pick(R,['#dfe6e2','#9fc4b4','#e4c9b0','#c4d2e0','#f0ead8']);g.fillRect(6+i*18,20+r*42,15,30)}g.fillStyle='#b9c4bc';for(let r=0;r<3;r++)g.fillRect(0,51+r*42,256,4);lampG(128,8,110)});
  cell(11,()=>{bg('#fbf0dc','#c2ae92');g.fillStyle='#8a8f92';g.fillRect(0,60,256,4);for(let i=0;i<12;i++){const x=8+i*21,h=70+R()*50;g.fillStyle=pick(R,['#7a4a44','#4a5a70','#c9bfa8','#5f7060','#a88a5a','#8a7088','#33383f']);g.beginPath();g.moveTo(x+6,64);g.lineTo(x+19,76);g.lineTo(x+18,64+h);g.lineTo(x-4,64+h);g.lineTo(x-5,76);g.fill()}g.fillStyle='#8a6f52';g.fillRect(20,206,216,50);lampG(70,18,60);lampG(190,18,60)});
  cell(13,()=>{bg('#fffaf0','#a89c8a');g.fillStyle='#d9d0c0';g.fillRect(0,40,256,130);for(let i=0;i<2;i++){g.fillStyle='#8f979c';g.fillRect(24+i*118,70,86,122);g.fillStyle='#aeb6ba';g.fillRect(30+i*118,76,36,116);g.fillRect(68+i*118,76,36,116);g.fillStyle='#ffcf8a';g.fillRect(56+i*118,58,20,6)}g.fillStyle='#7b7266';g.fillRect(0,192,256,64);g.fillStyle='#5e564c';for(let i=0;i<5;i++)g.fillRect(20+i*48,206,12,34);for(let i=0;i<3;i++)lampG(44+i*84,14,46)});
  cell(14,()=>{bg('#fffaf0','#a89c8a');g.fillStyle='#c4b49a';g.fillRect(30,50,196,100);g.fillStyle='#6a5a48';g.fillRect(30,164,196,40);g.fillStyle='#8a7860';g.fillRect(24,158,208,9);g.fillStyle='#7b7266';g.fillRect(0,204,256,52);g.fillStyle='#4f7444';for(const x of[14,240]){g.beginPath();g.ellipse(x,150,20,40,0,0,7);g.fill()}for(let i=0;i<3;i++)lampG(44+i*84,14,46)});
  cell(12,()=>{bg('#fff2d8','#b89c78');g.fillStyle='#efe9da';g.fillRect(0,20,256,120);g.strokeStyle='#cfc4ae';g.lineWidth=2;for(let y=0;y<5;y++)for(let x=0;x<9;x++)g.strokeRect(x*30+(y%2)*15-15,20+y*24,30,24);g.fillStyle='#8a939a';g.fillRect(30,24,130,34);g.fillStyle='#a07a4a';g.fillRect(170,70,80,6);for(let i=0;i<5;i++){g.fillStyle=pick(R,['#a8574a','#d8d2c2','#6f8a68','#b89a58']);g.fillRect(174+i*15,48,11,22)}g.fillStyle='#9aa2a6';g.fillRect(0,164,256,92);g.fillStyle='#6f777b';g.fillRect(0,164,256,8);for(let i=0;i<4;i++){g.fillStyle=i%2?'#c49a5e':'#b98c50';g.fillRect(24,146-i*18,64,16)}g.fillStyle='#7d858a';g.beginPath();g.roundRect(120,124,54,40,6);g.fill();lampG(128,14,120)});
  cell(7,()=>{bg('#f6f8ff','#9aa2ad');g.fillStyle='#fff';for(let i=0;i<3;i++)g.fillRect(20+i*80,14+i*4,58,10);g.fillStyle='#5a6270';g.fillRect(0,176,256,80);for(let i=0;i<4;i++){g.fillStyle='#333a46';g.fillRect(14+i*62,140,40,30);g.fillStyle='#bcd2ee';g.fillRect(17+i*62,143,34,24)}});
})) }
const SIGNW=['早点','五金','理发','面馆','水果','超市','药房','修车','裁缝','米粉','包子','烟酒','打印','洗衣','快餐','饺子','茶庄','杂货','文具','粥铺','手机维修','麻辣烫','花店','眼镜','粮油','豆浆油条','便利店','家常菜','电动车','家纺','豆腐坊','书店'];
const SIGNV=['理发','面馆','住宿','烧烤','五金','药房','修车','快餐','水果','茶','网吧','饺子','粮油','打印','足疗','火锅','早点','裁缝','超市','米粉','烟酒','修鞋','杂货','干洗','馄饨','牙科','书店','花店','凉皮','配匙','文具','包子'];
const SBG=[['#c8352b','#fff3d8'],['#1f5fa8','#fff'],['#f0e9dc','#c22b22'],['#177a55','#fff6cf'],['#e0a020','#7a1d12'],['#7d2a22','#ffd98a'],['#2b3240','#ffcf7a'],['#d9632a','#fff']];
function signAtlas(){ return _sa||(_sa=canvasTex(2048,2048,(g)=>{ const R=rng(5);
  for(let i=0;i<32;i++){const x=(i%4)*512,y=Math.floor(i/4)*128,[a,c]=SBG[(i*5+Math.floor(i/4))%8];g.fillStyle=a;g.fillRect(x,y,512,128);g.fillStyle='rgba(255,255,255,.10)';g.fillRect(x,y,512,22);g.strokeStyle=c;g.globalAlpha=.55;g.lineWidth=4;g.strokeRect(x+8,y+8,496,112);g.globalAlpha=1;
    g.fillStyle=c;g.textBaseline='middle';g.textAlign='center';g.font=`700 ${SIGNW[i].length>3?74:86}px ${FONT}`;const s=SIGNW[i];const sp=s.length===2?150:s.length===3?120:96;[...s].forEach((ch,k)=>g.fillText(ch,x+256+(k-(s.length-1)/2)*sp,y+68));
    g.globalAlpha=.18;g.fillStyle='#2a2018';for(let k=0;k<5;k++)g.fillRect(x+R()*500,y,2+R()*6,40+R()*88);g.globalAlpha=1}
  for(let i=0;i<32;i++){const x=(i%16)*128,y=1024+Math.floor(i/16)*512,[a,c]=SBG[(i*3+2)%8];g.fillStyle=a;g.fillRect(x,y,128,512);g.strokeStyle=c;g.globalAlpha=.5;g.lineWidth=4;g.strokeRect(x+7,y+7,114,498);g.globalAlpha=1;g.fillStyle=c;g.textBaseline='middle';g.textAlign='center';g.font=`700 96px ${FONT}`;const s=SIGNV[i];[...s].forEach((ch,k)=>g.fillText(ch,x+64,y+262+(k-(s.length-1)/2)*170))}
})) }

// ---------- 合并器 ----------
const _g={}; const gg=(k,f)=>_g[k]||(_g[k]=f());
const cylG=(s,k=1)=>gg('c'+s+'_'+k,()=>new THREE.CylinderGeometry(k,1,1,s,1));
const sphG=(d)=>gg('s'+d,()=>new THREE.SphereGeometry(1,d*2,d));
const torG=(t,a,b)=>gg('t'+t+a+b,()=>new THREE.TorusGeometry(1,t,a,b));
const ballG=()=>gg('ball',()=>{const g=new THREE.IcosahedronGeometry(1,1);const n=g.attributes.normal,p=g.attributes.position;for(let i=0;i<p.count;i++)n.setXYZ(i,p.getX(i),p.getY(i),p.getZ(i));return g});
const icoG=()=>gg('ico',()=>{const s=new THREE.SphereGeometry(1,14,10);const p=s.attributes.position;for(let i=0;i<p.count;i++){const x=p.getX(i),y=p.getY(i),z=p.getZ(i);const k=1+.10*Math.sin(x*4.1+1)*Math.cos(z*3.7)+.08*Math.sin(y*5.3+z*2);p.setXYZ(i,x*k,y*k,z*k)}s.computeVertexNormals();return s});
// 一团树叶：里面一个暗芯，外面插一圈斜着的叶片，法线朝外所以受光柔和；k 是每片的明暗
const leafG=v=>gg('leaf'+v,()=>{const P=[],N=[],K=[],I=[];const core=new THREE.IcosahedronGeometry(.86,2).attributes.position;for(let i=0;i<core.count;i++){const x=core.getX(i),y=core.getY(i),z=core.getZ(i),l=Math.hypot(x,y,z);P.push(x,y,z);N.push(x/l,y/l,z/l);K.push(.62+.16*y);I.push(i)}
  const R=rng(500+v),n=210,U=new THREE.Vector3(),A=new THREE.Vector3(),B2=new THREE.Vector3(),c=new THREE.Vector3(),q=new THREE.Quaternion();for(let i=0;i<n;i++){const y=1-2*(i+.5)/n,r=Math.sqrt(1-y*y),a=i*2.39996+R()*.5;U.set(Math.cos(a)*r,y,Math.sin(a)*r).normalize();A.set(R()-.5,R()-.5,R()-.5).cross(U).normalize();B2.crossVectors(U,A);q.setFromAxisAngle(A,(R()-.35)*1.0);const u=A.clone(),w=B2.clone().applyQuaternion(q);const s=.15+R()*.10,l=s*1.55;c.copy(U).multiplyScalar(.86+R()*.17);const k=.80+R()*.38+.14*y;const b=P.length/3;
    for(const [e,f] of [[0,-l],[s,0],[0,l],[-s,0]]){P.push(c.x+u.x*e+w.x*f,c.y+u.y*e+w.y*f,c.z+u.z*e+w.z*f);const nx=U.x+u.x*e*1.2,ny=U.y+u.y*e*1.2+.15,nz=U.z+u.z*e*1.2,m=Math.hypot(nx,ny,nz);N.push(nx/m,ny/m,nz/m);K.push(k)}I.push(b,b+1,b+2,b,b+2,b+3)}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(P,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(N,3));g.setAttribute('k',new THREE.Float32BufferAttribute(K,1));g.setIndex(I);return g});
const FN=[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]];
const FC=[[[1,-1,1],[1,-1,-1],[1,1,-1],[1,1,1]],[[-1,-1,-1],[-1,-1,1],[-1,1,1],[-1,1,-1]],[[-1,1,1],[1,1,1],[1,1,-1],[-1,1,-1]],[[-1,-1,-1],[1,-1,-1],[1,-1,1],[-1,-1,1]],[[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],[[1,-1,-1],[-1,-1,-1],[-1,1,-1],[1,1,-1]]];
const _v=new THREE.Vector3(),_n=new THREE.Vector3(),_m=new THREE.Matrix4(),_m2=new THREE.Matrix4(),_q=new THREE.Quaternion(),_e=new THREE.Euler(),_s=new THREE.Vector3(),_nm=new THREE.Matrix3();
class B{
  constructor(time){this.time=time;this.b={};this.m=new THREE.Matrix4();this.st=[];this.bikes=[]}
  push(x,y,z,ry=0,s=1,rx=0,rz=0){this.st.push(this.m.clone());_m.compose(_v.set(x,y,z),_q.setFromEuler(_e.set(rx,ry,rz)),_s.set(s,s,s));this.m.multiply(_m);return this}
  pop(){this.m=this.st.pop();return this}
  buf(k){return this.b[k]||(this.b[k]={p:[],n:[],c:[],u:[],t:[],i:[],v:0})}
  // y 是底边高度；x,z 是中心
  box(w,h,d,x,y,z,col,o={}){const f=this.buf(o.k||'std'),pt=o.pt||0,c=C(col,o.mul||1);const L=_m2.copy(this.m);
    _m.compose(_v.set(x,y+h/2,z),_q.setFromEuler(_e.set(o.rx||0,o.ry||0,o.rz||0)),_s.set(1,1,1));L.multiply(_m);_nm.setFromMatrix4(L);const sk=o.skip||'';
    for(let a=0;a<6;a++){if(sk.includes(String(a)))continue;_n.set(...FN[a]).applyMatrix3(_nm).normalize();const nx=_n.x,ny=_n.y,nz=_n.z,v=f.v;for(const p of FC[a]){_v.set(p[0]*w/2,p[1]*h/2,p[2]*d/2).applyMatrix4(L);f.p.push(_v.x,_v.y,_v.z);f.n.push(nx,ny,nz);f.c.push(c[0],c[1],c[2]);f.u.push(0,0);f.t.push(pt)}f.i.push(v,v+1,v+2,v,v+2,v+3);f.v+=4}return this}
  geo(g,x,y,z,sx,sy,sz,col,o={}){const f=this.buf(o.k||'std'),pt=o.pt||0,c=C(col,o.mul||1);const L=_m2.copy(this.m);
    if(o.quat)_q.copy(o.quat);else _q.setFromEuler(_e.set(o.rx||0,o.ry||0,o.rz||0));_m.compose(_v.set(x,y,z),_q,_s.set(sx,sy,sz));L.multiply(_m);_nm.getNormalMatrix(L);
    const P=g.attributes.position,N=g.attributes.normal,U=g.attributes.uv,KK=g.attributes.k,v=f.v;for(let i=0;i<P.count;i++){_v.fromBufferAttribute(P,i).applyMatrix4(L);_n.fromBufferAttribute(N,i).applyMatrix3(_nm).normalize();f.p.push(_v.x,_v.y,_v.z);f.n.push(_n.x,_n.y,_n.z);const kk=KK?KK.getX(i):1;f.c.push(c[0]*kk,c[1]*kk,c[2]*kk);if(U)f.u.push(U.getX(i),U.getY(i));else f.u.push(0,0);f.t.push(pt)}
    if(g.index){const I=g.index.array;for(let i=0;i<I.length;i++)f.i.push(I[i]+v)}else for(let i=0;i<P.count;i++)f.i.push(i+v);f.v+=P.count;return this}
  cyl(r,h,x,y,z,col,o={}){return this.geo(cylG(o.seg||10,o.top??1),x,y+h/2,z,r,h,o.rz2||r,col,o)}
  sph(r,x,y,z,col,o={}){return this.geo(sphG(o.d||7),x,y,z,r*(o.sx||1),r*(o.sy||1),r*(o.sz||1),col,o)}
  tor(r,x,y,z,col,o={}){return this.geo(torG(o.t||.12,o.a||6,o.b||18),x,y,z,r,r,r,col,o)}
  rbox(w,h,d,x,y,z,col,o={}){const r=Math.min(o.r??.03,w/2.01,h/2.01,d/2.01);const k=`r${w.toFixed(3)}_${h.toFixed(3)}_${d.toFixed(3)}_${r}`;return this.geo(gg(k,()=>new RoundedBoxGeometry(w,h,d,o.sg||2,r)),x,y+h/2,z,1,1,1,col,o)}
  rod(a,b,r,col,o={}){const A=new THREE.Vector3(...a),D=new THREE.Vector3(...b).sub(A),l=D.length()||1e-4;const qu=new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0,1,0),D.clone().divideScalar(l));const c=A.addScaledVector(D,.5);return this.geo(cylG(o.seg||6),c.x,c.y,c.z,r,l,r,col,{...o,quat:qu})}
  wire(a,b,sag,r,col,n=8,o={}){let p=a;for(let i=1;i<=n;i++){const k=i/n;const q=[lerp(a[0],b[0],k),lerp(a[1],b[1],k)-sag*4*k*(1-k),lerp(a[2],b[2],k)];this.rod(p,q,r,col,{seg:3,...o});p=q}return this}
  // 四边形，面朝 +Z（或 ry/rx 转），x 中心 y 底边；uv=[u0,v0,u1,v1]
  quad(k,w,h,x,y,z,col,uv=[0,0,1,1],o={}){const f=this.buf(k),c=C(col,o.mul||1);const L=_m2.copy(this.m);_m.compose(_v.set(x,y+h/2,z),_q.setFromEuler(_e.set(o.rx||0,o.ry||0,o.rz||0)),_s.set(1,1,1));L.multiply(_m);_n.set(0,0,1).transformDirection(L);const nx=_n.x,ny=_n.y,nz=_n.z,v=f.v;
    [[-1,-1,uv[0],uv[1]],[1,-1,uv[2],uv[1]],[1,1,uv[2],uv[3]],[-1,1,uv[0],uv[3]]].forEach(p=>{_v.set(p[0]*w/2,p[1]*h/2,0).applyMatrix4(L);f.p.push(_v.x,_v.y,_v.z);f.n.push(nx,ny,nz);f.c.push(c[0],c[1],c[2]);f.u.push(p[2],p[3]);f.t.push(o.pt||0)});f.i.push(v,v+1,v+2,v,v+2,v+3);f.v+=4;return v}
  win(w,h,x,y,z,cell,col,o){const u=(cell%4)/4,v=1-Math.floor(cell/4)/4;return this.quad('win',w,h,x,y,z,col,[u+.004,v-.246,u+.246,v-.004],o)}
  sign(i,w,h,x,y,z,mul,o){const u=(i%4)/4,v=1-Math.floor(i/4)/16;return this.quad('sign',w,h,x,y,z,[1,1,1],[u+.001,v-.0615,u+.249,v-.001],{...o,mul})}
  vsign(i,w,h,x,y,z,mul,o){const u=(i%16)/16,v=.5-Math.floor(i/16)/4;return this.quad('sign',w,h,x,y,z,[1,1,1],[u+.001,v-.249,u+.0615,v-.001],{...o,mul})}
  pool(r,x,z,col,mul,y=.03,a=0){return this.quad('add',r*2,r*2,x,y-r,z,col,[0,0,1,1],{rx:-HP-a,mul})}
  halo(r,x,y,z,col,mul,ry=0){return this.quad('add',r*2,r*2,x,y-r,z,col,[0,0,1,1],{ry,mul})}
  done(group,o={}){const out={};for(const k in this.b){const f=this.b[k];if(!f.v)continue;const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(f.p,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(f.n,3));g.setAttribute('color',new THREE.Float32BufferAttribute(f.c,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(f.u,2));if(k==='std'||k==='metal'||k==='far')g.setAttribute('pt',new THREE.Float32BufferAttribute(f.t,1));
      g.setIndex(f.v>65535?new THREE.Uint32BufferAttribute(f.i,1):new THREE.Uint16BufferAttribute(f.i,1));const ms=new THREE.Mesh(g,(o.mats&&o.mats[k])||M(k,this.time));const solid=k==='std'||k==='metal';ms.castShadow=solid&&o.cast!==false;ms.receiveShadow=solid;if(k==='add')ms.renderOrder=5;if(k==='glass')ms.renderOrder=4;ms.name=k;group.add(ms);out[k]=ms}this.b={};
    if(this.bikes.length){const im=new THREE.InstancedMesh(bikeGeo(),M('std',this.time),this.bikes.length);this.bikes.forEach((b,i)=>{_m.compose(_v.set(b[0],0,b[1]),_q.setFromEuler(_e.set(0,b[2],b[4]||0,'YXZ')),_s.set(1,1,1));im.setMatrixAt(i,_m);im.setColorAt(i,new THREE.Color(b[3]))});im.castShadow=im.receiveShadow=true;im.frustumCulled=false;group.add(im);this.bikes=[]}
    return out}
}

// ---------- 小零件 ----------
const LITC=[0xffc27a,0xffb45f,0xffd79a,0xffe8c4,0xdfeaff,0xffc888];
function litColor(R,T,warm=.8){const c=C(R()<warm?LITC[Math.floor(R()*4)]:LITC[4]);const k=(.62+.55*R())*T.warmMul;return [c[0]*k,c[1]*k,c[2]*k]}
const CLOTH=[0xb8c4cf,0x8a3f3a,0x3f5d86,0xd9d2c4,0xc99a4a,0x5b7a62,0x9a7fa0,0x2f3b4a,0xd58f7a,0x7fa0b5];
function laundry(b,x,y,w,z,R){b.rod([x-w/2,y,z],[x+w/2,y,z],.014,0x9aa0a4,{seg:4});let px=x-w/2+.18;while(px<x+w/2-.2){const c=pick(R,CLOTH),k=R();const rz=(R()-.5)*.08;
  if(k<.5){b.box(.4,.52,.045,px+.1,y-.56,z,c,{rz});b.box(.15,.3,.04,px-.13,y-.36,z,c,{rz:-.45});b.box(.15,.3,.04,px+.33,y-.36,z,c,{rz:.45});px+=.58}
  else if(k<.8){b.box(.15,.72,.045,px,y-.74,z,c,{rz:.03});b.box(.15,.72,.045,px+.17,y-.74,z,c,{rz:-.03});b.box(.33,.16,.05,px+.085,y-.18,z,c);px+=.46}
  else{b.box(.62,.78,.03,px+.22,y-.79,z,c,{rx:.03});px+=.82}}}
function acUnit(b,x,y,z,R){const c=pick(R,[0xd8d5cb,0xc9c6ba,0xbdb8a8]);b.rbox(.8,.54,.3,x,y,z+.2,c,{r:.03,sg:1});b.geo(cylG(14),x-.13,y+.27,z+.355,.21,.012,.21,0x3a3f42,{rx:HP});b.tor(.21,x-.13,y+.27,z+.362,0x8d8f8c,{t:.05,a:4,b:14});b.box(.1,.4,.01,x+.28,y+.07,z+.355,0xa9a79c);b.box(.04,.04,.36,x-.3,y-.04,z+.18,0x54504a);b.box(.04,.04,.36,x+.3,y-.04,z+.18,0x54504a);
  b.rod([x+.42,y+.1,z+.1],[x+.46,y-.9-R()*1.2,z+.03],.013,0xb9b6aa,{seg:4});b.rod([x+.4,y+.4,z+.15],[x+.5,y+.55,z],.02,0xcfcabb,{seg:5});b.box(.12,1.1,.004,x+.44,y-1.6,z+.006,0x6f675a,{pt:5})}
function plant(b,x,y,z,s,R){b.cyl(.09*s,.13*s,x,y,z,pick(R,[0xa0563c,0x7d7a72,0xd2cbbd]),{seg:8,top:1.15});const g=pick(R,[0x4f7a45,0x3f6a42,0x6d8b4a]);for(let i=0;i<4;i++)b.sph(.1*s*(.8+R()*.5),x+(R()-.5)*.14*s,y+(.2+R()*.18)*s,z+(R()-.5)*.12*s,g,{d:4,sy:1.25})}
function cage(b,x,y,w,h,R,z=0,full=true){const d=.45,c=pick(R,[0x9aa3a6,0x7a6552,0xb8bcba,0x6f8078,0x8d6a4c]);const r=.011,n=Math.max(5,Math.round(w/.17));
  const bar=(bw,bh,bd,bx,by,bz)=>b.box(bw,bh,bd,bx,by,bz,c,{skip:'5'});
  for(let i=0;i<=n;i++)bar(.018,h,.018,x-w/2+w*i/n,y,z+d);[0,.42,.8,1].forEach(k=>bar(w,.024,.024,x,y+h*k-.012,z+d));
  for(let s=-1;s<=1;s+=2){for(let i=1;i<3;i++)bar(.016,h,.016,x+s*w/2,y,z+d*i/3);[0,.42,1].forEach(k=>bar(.02,.022,d,x+s*w/2,y+h*k-.011,z+d/2))}
  b.box(w,.03,d,x,y-.03,z+d/2,c,{skip:'5'});if(full)b.box(w+.12,.03,d+.18,x,y+h+.02,z+d/2+.05,pick(R,[0x5b7f74,0x8a8f90,0x6d7f94,0xa08a68]),{rx:.12,pt:4});
  let q=x-w/2+.15;while(q<x+w/2-.15){const k=R();if(k<.3){plant(b,q,y,z+.26,1,R);q+=.3}else if(k<.5){const bw=.22+R()*.2;b.box(bw,.18+R()*.2,.24,q+bw/2-.08,y,z+.24,pick(R,[0xa88a5e,0x8a6f4a,0x4f6e8c,0xb8b2a4]));q+=bw+.1}else if(k<.62){b.cyl(.12,.24,q+.03,y,z+.25,pick(R,[0x3f6d9a,0xb04a3f,0xd8d4c8]),{seg:9,top:1.15});q+=.34}else q+=.25}}
function winFrame(b,w,h,x,y,z,col,mull=2){const t=.055;b.box(w,t,.07,x,y,z,col);b.box(w,t,.07,x,y+h-t,z,col);b.box(t,h,.07,x-w/2+t/2,y,z,col);b.box(t,h,.07,x+w/2-t/2,y,z,col);for(let i=1;i<mull;i++)b.box(.045,h,.06,x-w/2+w*i/mull,y,z,col);b.box(w-.06,.035,.05,x,y+h*.72,z,col)}
function awn(b,x,y,z,w,d,col,pt=4,a=.35){b.box(w,.035,d,x,y,z+d/2*Math.cos(a),col,{rx:a,pt});b.rod([x-w/2+.05,y-.45,z],[x-w/2+.05,y-.1,z+d*.8],.014,0x55585a,{seg:4});b.rod([x+w/2-.05,y-.45,z],[x+w/2-.05,y-.1,z+d*.8],.014,0x55585a,{seg:4})}
function ads(b,x,y,z,w,h,n,R){for(let i=0;i<n;i++){const aw=.12+R()*.16,ah=.08+R()*.16;b.box(aw,ah,.006,x+(R()-.5)*w,y+R()*h,z+.006+i*.0007,pick(R,[0xd8cfa8,0xc9d3d6,0xd9a5a0,0xe4dcc8,0xe6d267,0xaec2a4,0xd2d2cc]),{rz:(R()-.5)*.2,skip:'5'})}}

const WALL=[0xc3beb2,0xb0b6b0,0xc0b2a8,0xa6b5b6,0xcbc8bd,0xb3aca2,0xabb0b2,0xc4b69e];
// 老楼立面：原点底边中点，朝 +Z。返回窗表
function oldFacade(b,o){const {w,floors,R,T,shops=false,depth=9,detail=1,lit=T.lit,side=''}=o;const FH=2.9,y0=shops?3.5:.55,H=y0+floors*FH,W=[];const wall=o.wall||pick(R,WALL);
  b.box(w,H+.15,depth,0,0,-depth/2,wall,{pt:1,skip:'3'});b.box(w+.06,shops?.25:.55,depth+.06,0,0,-depth/2,0x6f6c66,{pt:5,skip:'3'});
  for(let f=0;f<=floors;f++)b.box(w+.04,.1,.1,0,y0+f*FH-.05,.03,0x8f897c,{pt:5,skip:'5'});
  b.box(w+.12,.55,.16,0,H,-.02,0x8b867a,{pt:5});b.box(w+.12,.55,.16,0,H,-depth+.1,0x8b867a,{pt:5});b.box(.16,.55,depth,w/2,H,-depth/2,0x8b867a,{pt:5});b.box(.16,.55,depth,-w/2,H,-depth/2,0x8b867a,{pt:5});
  const n=Math.max(1,Math.round(w/3.3)),bw=w/n,si=(!shops&&n>=2)?Math.floor(n/2):(shops&&n>=4?Math.floor(n/2):-1);const kinds=[];for(let i=0;i<n;i++)kinds.push(R()<.36?'bal':'win');
  const fr=pick(R,[0x6a7a72,0xc8cbc6,0x8a7258]);
  for(let i=0;i<n;i++){const x=-w/2+bw*(i+.5);
    if(i===si){ // 楼道
      b.box(1.5,H-y0+.0,.08,x,y0,.05,pick(R,[0x9a9384,0xa8a297]),{pt:5,skip:'5'});for(let f=0;f<floors;f++){const y=y0+f*FH+.9;const on=R()<lit*.9;const c=on?C(0xffd9a0,.75*T.warmMul):T.glass.map(v=>v*.6);const s=b.win(1.05,1.1,x,y,.10,on?2:4,c);W.push({x,y:y+.55,z:.1,w:1.05,h:1.1,s,th:R(),c:C(0xffd9a0,.8*T.warmMul),on});for(let k=0;k<4;k++)b.box(1.1,.05,.07,x,y+.1+k*.28,.13,0x8d887b,{skip:'5'});for(let k=0;k<3;k++)b.box(.05,1.1,.07,x-.32+k*.32,y,.13,0x8d887b,{skip:'5'})}
      continue}
    for(let f=0;f<floors;f++){const y=y0+f*FH;const on=R()<lit;const c=on?litColor(R,T):T.glass.map(v=>v*(.75+R()*.5));const rc=litColor(R,T);const cell=pick(R,[0,1,2,3,0,5]);const pers=R();
      if(kinds[i]==='bal'){const d=.95,ww=bw-.5;b.box(ww,1.0,d,x,y+.02,d/2,pers<.35?wall:pick(R,[0xc4bca9,0xa8b0ac,0xb09a86,0x9fb0b8]),{pt:pers<.6?1:5,skip:'5'});b.box(ww+.08,.1,d+.06,x,y-.06,d/2,0x8d887b,{skip:'5'});
        const s=b.win(ww-.1,1.45,x,y+1.02,d-.05,cell,c);b.win(d-.1,1.45,x+ww/2-.03,y+1.02,d/2,4,c.map(v=>v*.7),{ry:HP});b.win(d-.1,1.45,x-ww/2+.03,y+1.02,d/2,4,c.map(v=>v*.7),{ry:-HP});W.push({x,y:y+1.75,z:d-.05,w:ww-.1,h:1.45,s,th:R(),c:rc,on});
        winFrame(b,ww,1.5,x,y+1.0,d,fr,4);b.box(ww+.1,.09,d+.1,x,y+2.5,d/2,0x8d887b,{pt:5,skip:'5'});if(detail&&pers<.55)laundry(b,x,y+2.35,ww*.9,d+.4,R);if(pers<.55){b.rod([x-ww*.4,y+2.4,d],[x-ww*.4,y+2.36,d+.42],.012,0x77797a,{seg:4});b.rod([x+ww*.4,y+2.4,d],[x+ww*.4,y+2.36,d+.42],.012,0x77797a,{seg:4})}else if(pers<.75)cage(b,x,y+1.02,ww,1.42,R,d-.1,false);
        if(R()<.5)acUnit(b,x+ww/2+.5>w/2-.3?x-ww*.25:x+ww*.25,y+.2,d,R);
      }else{const ww=Math.min(1.75,bw-1.05),wh=1.5,yy=y+.85,xx=x-.18;b.box(ww+.16,wh+.16,.04,xx,yy-.08,.0,0x4a4a46,{skip:'5'});const s=b.win(ww,wh,xx,yy,.035,cell,c);W.push({x:xx,y:yy+wh/2,z:.035,w:ww,h:wh,s,th:R(),c:rc,on});winFrame(b,ww,wh,xx,yy,.06,fr,pers<.5?2:3);b.box(ww+.3,.07,.2,xx,yy-.1,.1,0x9b9585,{skip:'5'});
        if(pers<.62)cage(b,xx,yy-.05,ww+.22,wh+.12,R,.05);else{awn(b,xx,yy+wh+.3,.02,ww+.4,.6,pick(R,[0x4f7f70,0x6f86a0,0x9a5a46,0x8d8f8a]),4);if(detail&&pers<.85)laundry(b,xx,yy+wh-.1,ww*1.05,.72,R)}
        if(R()<.75)acUnit(b,xx+ww/2+.62>x+bw/2?xx+.1:xx+ww/2+.62,pers<.62&&R()<.5?yy+.45:y+.05,.02,R)}
    }}
  const px=w/2-.22;b.cyl(.055,H,px,0,.1,0xa39d8d,{seg:7});for(let f=0;f<floors;f++)b.cyl(.075,.09,px,y0+f*FH+.4,.1,0x8d877a,{seg:7});b.cyl(.04,H*.9,px-.2,0,.08,0x7e7c74,{seg:6});
  for(let k=0;k<3;k++){const y=y0+R()*FH*Math.max(1,floors-1);b.wire([-w/2,y,.1],[w/2,y+(R()-.5)*.6,.12],.18+R()*.3,.012,0x23262a,6)}
  if(!shops){const x=si>=0?-w/2+bw*(si+.5):0;unitDoor(b,x,R,T);ads(b,x+1.35,.9,.02,.9,1.0,6,R);ads(b,x-1.35,.8,.02,.9,1.0,4,R)
    for(let i=0;i<n;i++)if(i!==si&&w>6){const xx=-w/2+bw*(i+.5);if(R()<.7)b.rbox(.9,.55,.5,xx+(R()-.5),0,.5,pick(R,[0x7d6a50,0x6f7f88,0xa08a68]),{r:.03,sg:1});if(R()<.8)for(let k=0;k<4;k++)plant(b,xx-.9+k*.34,0,.4,1.4,R)}}
  // 屋顶：太阳能热水器、水箱、天线
  if(o.roof!==false){for(let i=0;i<Math.max(1,Math.round(w/5));i++){const x=-w/2+1.6+R()*(w-3.2),z=-1.6-R()*3;if(R()<.6){b.box(1.5,.04,1.4,x,H+.75,z,0x26303f,{rx:.6});b.cyl(.2,1.7,x,H+1.3-.85,z-.62,0xc9cdd0,{rz:HP,seg:9,k:'metal'});b.rod([x-.6,H,z-.5],[x-.6,H+1.2,z-.6],.025,0x70757a,{seg:4});b.rod([x+.6,H,z-.5],[x+.6,H+1.2,z-.6],.025,0x70757a,{seg:4})}else{b.cyl(.65,1.3,x,H+.5,z,0xb7bcc0,{seg:12,k:'metal'});b.box(1.2,.5,1.2,x,H,z,0x7c776c,{pt:5})}}
    b.rod([w*.3,H,-2],[w*.3,H+2.6,-2],.02,0x5a5d60,{seg:4});for(let k=0;k<4;k++)b.rod([w*.3-.4+k*.05,H+1.7+k*.22,-2],[w*.3+.4-k*.05,H+1.7+k*.22,-2],.01,0x5a5d60,{seg:3})}
  return {W,H}}
function unitDoor(b,x,R,T){b.box(1.9,2.75,.16,x,0,.06,0x8a8478,{pt:5,skip:'5'});b.box(1.3,2.15,.06,x,.12,.15,0x3f5a50);b.box(.03,2.1,.03,x,.14,.19,0x2a3a35);for(let i=0;i<5;i++)b.box(.02,1.0,.02,x-.52+i*.26,1.05,.19,0xa9b0ac);b.box(1.5,.12,.5,x,0,.35,0x7d7a72,{pt:5});b.box(2.3,.12,1.1,x,2.75,.6,0x8d887b,{pt:5});b.box(.16,.26,.05,x+.82,1.3,.16,0x9aa0a0);b.sph(.09,x,2.62,.5,0xffd9a0,{k:'glow',d:5,mul:.3+T.lamp*1.6});if(T.lamp>.2)b.halo(.9,x,2.5,.62,0xffb060,.28*T.lamp);ads(b,x,.6,.19,1.0,1.2,7,R);b.box(.7,.5,.08,x-1.35,1.55,.05,0x4f6a5c)}

// 店面：宽 w 高 3.5，朝 +Z
function shop(b,w,R,T,o={}){const open=o.open??(R()<(T.lamp>.8?.5:.62));const si=o.sign??Math.floor(R()*32);const col=pick(R,[0xc9c2b2,0xa8a69c,0xb8a58c,0x8e9a98]);
  b.box(.28,3.5,.3,-w/2+.14,0,.05,col,{pt:1});b.box(.28,3.5,.3,w/2-.14,0,.05,col,{pt:1});b.box(w,.18,.5,0,0,.12,0x86827a,{pt:5});const iw=w-.56,ih=2.55;
  if(open){const L=C(R()<.65?0xffe0b0:0xeaf2ff,.95*(T.lamp>.3?1:.75));const d=1.6;const cl=({'理发':9,'面馆':8,'饺子':8,'快餐':8,'粥铺':8,'麻辣烫':8,'米粉':8,'家常菜':8,'豆浆油条':12,'包子':12,'早点':12,'豆腐坊':12,'药房':10,'眼镜':10,'手机维修':10,'裁缝':11,'洗衣':11,'家纺':11,'茶庄':10})[SIGNW[si]]||6;b.win(iw,ih,0,.18,-d+.9,cl,L);b.win(d,ih,-iw/2,.18,.9-d/2,6,L.map(v=>v*.75),{ry:HP});b.win(d,ih,iw/2,.18,.9-d/2,6,L.map(v=>v*.75),{ry:-HP});b.quad('glow',iw,d,0,.2-d/2,.9-d/2,0x8a7a66,undefined,{rx:-HP,mul:.5});b.quad('glow',iw,d,0,.18+ih-d/2,.9-d/2,L.map(v=>v*1.0),undefined,{rx:HP});
    b.box(iw,.35,.32,0,.18+ih-.1,.12,0x7f8486,{pt:6});const k=R();if(k<.5){b.box(iw*.45,.8,.45,-iw*.2,.18,.15,0xb9b2a2,{pt:0});for(let i=0;i<5;i++)b.box(.2,.16,.2,-iw*.38+i*.24,.98,.15,pick(R,CLOTH))}else{b.box(.05,ih,.05,0,.18,.05,0x9aa0a4);b.box(iw,.05,.05,0,1.15,.05,0x9aa0a4)}
    if(T.lamp>.2){b.pool(2.6,0,1.6,0xffb868,.22*T.lamp,.17)}
  }else{b.box(iw,ih,.05,0,.18,-.02,pick(R,[0x8e9698,0x7d8f9a,0x9a9484,0x6f8a80]),{pt:6});b.box(iw,.12,.1,0,.18,.02,0x6a6f72);ads(b,0,.7,.02,iw*.8,1.3,5,R)}
  b.box(w-.08,.82,.2,0,2.74,.32,0x50504c);b.sign(si,w-.16,.72,0,2.79,.425,T.sign*(open?1.25:.55)*(T.lamp>.8&&!open?.35:1));if(open&&T.lamp>.5)b.halo(1.5,0,3.15,.5,C(SBG[(si*5+Math.floor(si/4))%8][0]),.35);
  if(R()<.45)awn(b,0,2.72,.25,w-.1,1.5,pick(R,[0xb0463a,0x3f6f9a,0x4f8060,0xc08a3a]),9,.3);if(R()<.5)acUnit(b,w*.28,3.62,.0,R)}
function vsignBox(b,x,y,z,R,T){const i=Math.floor(R()*32);b.box(.16,1.9,.62,x,y,z,0x4a4a48);b.vsign(i,.56,1.8,x+.085,y+.05,z,T.sign*(T.lamp>.3?1.35:.9),{ry:HP});b.vsign(i,.56,1.8,x-.085,y+.05,z,T.sign*(T.lamp>.3?1.35:.9),{ry:-HP});b.box(.05,.05,.5,x,y+1.6,z-.4,0x555);b.box(.05,.05,.5,x,y+.3,z-.4,0x555)}

let _bg;
function bikeGeo(){ if(_bg)return _bg;const b=new B();const w=0x17181a,F=0xffffff,D=0x2a2c2e;
  for(const z of[-.52,.52]){b.tor(.31,0,.33,z,w,{t:.085,a:6,b:20,ry:HP});b.tor(.27,0,.33,z,0xb0b4b8,{t:.04,a:4,b:18,ry:HP});b.cyl(.035,.12,0,.27,z,0x6a6d70,{rz:HP,seg:8});for(let i=0;i<5;i++)b.box(.012,.52,.02,0,.07,z,0xa8adb0,{rx:i*Math.PI/5})}
  const r=.024;b.rod([0,.33,-.52],[0,.36,-.08],r*.8,F);b.rod([0,.36,-.08],[0,.82,-.2],r*1.2,F,{seg:8});b.rod([0,.38,-.08],[0,.78,.36],r*1.6,F,{seg:8});b.rod([0,.33,-.52],[0,.7,-.18],r*.7,F);b.rod([0,.33,.52],[0,1.0,.33],r*1.1,F,{seg:8});b.rod([-.28,1.04,.24],[.28,1.04,.24],.016,D);b.rod([0,1.0,.33],[0,1.04,.24],.02,D);b.sph(.03,-.28,1.04,.22,D,{d:4,sz:2});b.sph(.03,.28,1.04,.22,D,{d:4,sz:2});
  b.rbox(.17,.07,.27,0,.83,-.22,D,{r:.03});b.rbox(.34,.2,.24,0,.78,.56,0x9a9ea2,{r:.03,sg:1});b.box(.29,.02,.19,0,.965,.56,0x33363a);b.geo(torG(.12,4,12),0,.33,-.52,.35,.35,.35,F,{ry:HP});b.rbox(.07,.1,.14,0,.52,-.36,D,{r:.02});b.cyl(.085,.03,0,.34,-.08,D,{rz:HP,seg:10});
  const g=new THREE.Group();const o=b.done(g);_bg=o.std.geometry;return _bg}
const BIKEC=[0xe2b02a,0x3f8fc4,0x58b06a,0xe2b02a,0x3f8fc4];
function bikeRow(b,x,z0,n,dir,R,run=.52){const c=pick(R,BIKEC);for(let i=0;i<n;i++){const col=R()<.7?c:pick(R,BIKEC);b.bikes.push([x+(R()-.5)*.12,z0+i*run,dir+(R()-.5)*.22,col,(R()-.5)*.08+.07])}}
function ebike(b,x,z,ry,col,R){b.push(x,0,z,ry);for(const q of[-.55,.58]){b.tor(.2,0,.22,q,0x17181a,{t:.24,a:6,b:14,ry:HP});b.cyl(.1,.1,0,.17,q,0x9a9da0,{rz:HP,seg:8})}b.rbox(.26,.32,.6,0,.38,-.42,col,{r:.1});b.rbox(.24,.12,.55,0,.68,-.35,0x22242a,{r:.05});b.rbox(.24,.08,.5,0,.24,.1,0x33363a,{r:.03});b.rbox(.3,.5,.12,0,.32,.4,col,{r:.05,rx:-.25});b.rod([0,.3,.55],[0,.98,.36],.03,0x2a2c30);b.rod([-.32,1.0,.3],[.32,1.0,.3],.018,0x2a2c30);b.sph(.07,0,.88,.47,0xe8e4d4,{d:5});b.rbox(.3,.26,.26,0,.72,-.78,pick(R,[0x2f333a,0x6a4a3a,0x3f5f7a]),{r:.04});b.pop()}
function bin(b,x,z,ry,R){b.push(x,0,z,ry);[0x3f7a4c,0x5a5e62].forEach((c,i)=>{const q=(i-.5)*.62;b.rbox(.5,.82,.52,q,.1,0,c,{r:.05});b.rbox(.54,.09,.58,q,.92,.02,c,{r:.03,mul:.8});b.cyl(.09,.08,q-.18,.06,-.22,0x1a1a1a,{rz:HP,seg:8});b.box(.2,.14,.01,q,.5,.265,0xd8d4c4)});b.pop()}
function lampPost(b,x,z,s,T,h=6.2,arm=1.8,tilt=0){b.cyl(.09,h,x,0,z,0x5d666c,{seg:8,top:.7});b.cyl(.16,.5,x,0,z,0x4d555a,{seg:8});b.rod([x,h-.1,z],[x-s*arm,h+.45,z],.045,0x5d666c);b.rbox(.62,.1,.24,x-s*(arm+.15),h+.38,z,0x50585d,{r:.03,sg:1});if(T.lamp>.05){b.box(.5,.03,.18,x-s*(arm+.15),h+.35,z,0xffcf90,{k:'glow',mul:1+2.6*T.lamp});b.halo(1.5,x-s*(arm+.15),h+.35,z,0xffa850,.5*T.lamp);b.halo(1.5,x-s*(arm+.15),h+.35,z,0xffa850,.5*T.lamp,Math.PI);b.pool(5.2,x-s*(arm+.2),z,0xffa04a,.5*T.lamp,.035,tilt)}else b.box(.5,.03,.18,x-s*(arm+.15),h+.35,z,0xd8d8d0)}
function elecPole(b,x,z,s,h=8.5,R){b.cyl(.15,h,x,0,z,0x9a968c,{seg:9,top:.65,pt:5});for(let k=0;k<2;k++){b.box(1.7,.09,.09,x,h-.5-k*.8,z,0x54565a);for(let i=0;i<4;i++)b.cyl(.04,.12,x-.7+i*.46,h-.41-k*.8,z,0x7a4a36,{seg:6})}b.rbox(.45,.6,.3,x,2.6,z+.2,0x8d949a,{r:.03,sg:1});if(R()<.5){b.cyl(.34,.85,x+s*.45,h-2.6,z,0x7a8488,{seg:12});b.box(.8,.06,.6,x+s*.3,h-2.7,z,0x54565a)}b.tor(.25,x,h-1.9,z,0x1c1e22,{t:.18,a:4,b:12,rx:HP});ads(b,x,1.0,z+.14,.12,.8,3,R)}
function tree(b,x,z,R,o={}){const h=o.h||4.2+R()*1.2,s=o.s||1;b.push(x,0,z,R()*6);const bark=0xa79f88;b.rod([0,0,0],[.06,h*.5,.03],.17*s,bark,{seg:9,pt:5});b.sph(.2*s,0,.06,0,bark,{sy:.6});b.rod([.06,h*.48,.03],[.0,h*.8,-.05],.12*s,bark,{seg:7,pt:5});for(let i=0;i<4;i++){const a=i*1.57+R(),r=(.9+R()*.7)*s;b.rod([.04,h*(.45+.08*i),.0],[Math.cos(a)*r,h*(.78+.08*R()),Math.sin(a)*r],.07*s,bark,{seg:6,pt:5})}
  const cs=o.leaf||[0x6f8a45,0x86964a,0x5a7a42,0xa3984a];const n=o.n||9;for(let i=0;i<n;i++){const a=i*2.4+R()*.8,r=(i===0?0:.65+R()*1.15)*s;const q=(.75+R()*.5)*s;b.geo(leafG(i%3),Math.cos(a)*r,h*(.88+.0)+(R()*1.35-.25)*s+(i===0?.9:0),Math.sin(a)*r,q*1.15,q*.82,q*1.1,pick(R,cs),{ry:R()*6,pt:0,mul:.85+R()*.3})}b.pop()}
function stoolSet(b,x,z,R){b.push(x,0,z,R()*.4);b.rbox(.8,.04,.8,0,.7,0,0xc9b48c,{r:.015,sg:1});for(const[a,c]of[[-1,-1],[1,-1],[1,1],[-1,1]])b.rod([a*.33,0,c*.33],[a*.3,.7,c*.3],.018,0x8a9094,{seg:5});[[.75,0],[-.75,.1],[.1,.75]].forEach(([q,r])=>{const c=pick(R,[0xb8433a,0x3f6fa8,0xb8433a]);b.cyl(.17,.05,q,.42,r,c,{seg:12});for(let i=0;i<4;i++){const a=i*HP+.78;b.rod([q+Math.cos(a)*.18,0,r+Math.sin(a)*.18],[q+Math.cos(a)*.13,.43,r+Math.sin(a)*.13],.018,c,{seg:4})}});b.pop()}
function crate(b,x,y,z,w,d,col,fill,R){b.box(w,.24,d,x,y,z,col,{pt:4});for(let i=0;i<10;i++){const q=.072+R()*.022;b.geo(ballG(),x+((i%5)-2)*(w-.16)/4.4+(R()-.5)*.04,y+.23+R()*.05,z+(i<5?-1:1)*(d*.22)+(R()-.5)*.05,q,q*.92,q,fill,{ry:R()*6,mul:.88+R()*.24})}}

function wheelGeoGroup(kind){const g=new THREE.Group(),b=new B();const nw=kind==='new';b.tor(.185,0,0,0,nw?0x1b1c1f:0x2d2b29,{t:.21,a:8,b:22,ry:HP});b.tor(.145,0,0,0,nw?0xd8dde0:0x7a6a58,{t:.09,a:5,b:20,ry:HP,k:'metal'});for(let i=0;i<4;i++)b.box(.022,.29,.03,0,-.145,0,nw?0xd23c2e:0x7d6d5a,{rx:i*Math.PI/4,k:'metal'});b.cyl(.045,.11,0,-.055,0,nw?0xe8b44a:0x5a5048,{rz:HP,seg:10,k:'metal'});b.done(g);return g}

// ---------- 天空 ----------
const SKY={night:[0x070b16,0x15203a,0x2b3a52,0x3a4658,0x9fb4e0],predawn:[0x1d2b48,0x3f547c,0x8d8a9c,0xd7a184,0xffb890],dawn:[0x4e6d9c,0x91a4be,0xe6c0a0,0xffc890,0xffd9a0],sunrise:[0x7fa3c4,0xf0bd94,0xffc590,0xffd3a0,0xfff0cc],morning:[0x6fa0cc,0xb4cad6,0xf5dcb8,0xffe3b8,0xfff3d8]};
export function makeSky(scene,o={}){const time=o.time||'night',c=SKY[time]||SKY.night;const defDir={night:[-6,8,10],predawn:[2,.35,-10],dawn:[8,1.4,4],sunrise:[2,1.1,-10],morning:[6,5,5]}[time]||[0,1,-5];const sd=new THREE.Vector3(...(o.sunDir?(o.sunDir.toArray?o.sunDir.toArray():o.sunDir):defDir)).normalize();
  const u={};['a','b','c','d','s'].forEach((k,i)=>u[k]={value:new THREE.Color(c[i])});u.sd={value:sd};u.st={value:time==='night'?1:time==='predawn'?.25:0};u.sn={value:{night:0,predawn:.35,dawn:.7,sunrise:1.6,morning:.9}[time]??0};u.t={value:0};
  const m=new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,fog:false,uniforms:u,vertexShader:`varying vec3 v;void main(){v=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,fragmentShader:`varying vec3 v;uniform vec3 a,b,c,d,s,sd;uniform float st,sn,t;
   float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1.,0.)),f.x),mix(h(i+vec2(0.,1.)),h(i+vec2(1.,1.)),f.x),f.y);}
   float fb(vec2 p){float r=0.,k=.5;for(int i=0;i<4;i++){r+=n(p)*k;p=p*2.03+7.;k*=.5;}return r;}
   void main(){vec3 r=normalize(v);float y=r.y;vec3 k=mix(d,c,smoothstep(-.02,.09,y));k=mix(k,b,smoothstep(.07,.3,y));k=mix(k,a,smoothstep(.25,.8,y));float sa=max(0.,dot(r,sd));vec2 hz=normalize(r.xz+1e-5);float az=max(0.,dot(hz,normalize(sd.xz+1e-5)));
    k*=mix(.95,1.2,az*min(1.,sn+.3));if(sn>1.)k*=mix(vec3(1.1),vec3(1.12,.98,.80),pow(az,4.)*(1.-smoothstep(.0,.5,y)));
    vec2 p=r.xz/(max(y,.0)+.16);float cl=smoothstep(.5,.82,fb(p*vec2(.9,1.7)+vec2(t,3.)))*smoothstep(.0,.1,y)*(1.-smoothstep(.5,.95,y));vec3 cc=mix(b*1.25+.02,s*1.05,pow(sa,3.)*.7*min(1.,sn)+.15*min(1.,sn));k=mix(k,cc,cl*.55);
    k+=s*vec3(1.,.82,.55)*sn*(pow(sa,8.)*.08+pow(sa,70.)*.22+pow(sa,900.)*1.1)+s*sn*7.*smoothstep(.9988,.9994,sa);
    if(st>0.){vec2 q=vec2(atan(r.z,r.x)*70.,y*90.);vec2 id=floor(q);float e=h(id);vec2 f=fract(q)-.5-(vec2(h(id+3.),h(id+9.))-.5)*.6;k+=vec3(.8,.9,1.)*step(.955,e)*smoothstep(.11,.0,length(f))*smoothstep(.12,.45,y)*st*(.4+h(id+5.))*(1.-cl);}
    gl_FragColor=vec4(k,1.);}`});
  const group=new THREE.Group();const ms=new THREE.Mesh(new THREE.SphereGeometry(480,48,32),m);ms.renderOrder=-10;ms.frustumCulled=false;group.add(ms);scene&&scene.add(group);return {group,sunDir:sd,update(t){u.t.value=t*.01}}}

// ---------- 远景 ----------
function farTowers(b,z,width,seed,T,o={}){const R=rng(seed);const hz=new THREE.Color(T.haze),fc=new THREE.Color(T.far);const s=Math.sign(z)||1;const rows=o.rows||3;for(let r=rows-1;r>=0;r--){const zz=z+s*r*26;const k=(r+.4)/(rows+.6);let x=-width/2;while(x<width/2){const w=7+R()*11,mid=Math.abs(x+w/2);const gap=o.gap||0;if(mid<gap+w/2){x+=w;continue}const h=(9+R()*R()*46+r*7)*(o.hk||1)*(gap?clamp(.35+mid/40,0,1.2):1);const c=fc.clone().lerp(hz,k*.75);const v=.9+R()*.2;const lit=clamp((o.lit??T.lit)*(.55+R()*.8),0,.95);const col=[c.r*v,c.g*v,c.b*v];const pt=(R()<.55?7:8)+lit;const d=8+R()*6;b.box(w,h,d,x+w/2,0,zz-s*d*0,col,{k:'far',pt,ry:0,skip:'3'});if(R()<.5)b.box(w*.5,2+R()*3,d*.5,x+w/2,h,zz,col,{k:'far'});if(R()<.18)b.box(.3,7,.3,x+w/2,h,zz,col,{k:'far'});x+=w+(R()<.4?R()*5:.6)}}}
function farMat(T){const m=cityMat({fog:false,roughness:1});return m}
export function makeSkyline(scene,o={}){const T=T_(o.time),z=o.z??-140,b=new B(),group=new THREE.Group();const m=farMat(T);farTowers(b,z,o.width||320,o.seed||3,T,{lit:o.lit,gap:o.gap||0,hk:o.hk||1,rows:o.rows||4});const r=b.done(group,{mats:{far:m},cast:false});scene&&scene.add(group);return {group,setLit(k){m.userData.litK.value=k}}}
export function makeTower(o={}){const T=T_(o.time),w=o.w||22,d=o.d||18,h=o.h||60,R=rng(o.seed||1),b=new B(),group=new THREE.Group();tower(b,w,d,h,R,T,o.lit);const m=cityMat({},AMB[o.time||'night']);b.done(group,{mats:{std:m}});return {group,setLit(k){m.userData.litK.value=k}}}
function tower(b,w,d,h,R,T,lit=T.lit){const c=pick(R,[0x5c6b7a,0x6a7076,0x7c7f80,0x566a70,0x8a8478]);const cv=R()<.65?8:7;b.box(w,h-5,d,0,5,-d/2,c,{pt:cv+clamp(lit*(.8+R()*.5),0,.95),skip:'3'});b.box(w-.8,5,d-.8,0,0,-d/2,0x3a4048,{skip:'3'});
  const L=C(0xffe6c0,.95*(T.lamp>.3?1:.7));for(let i=0;i<Math.floor(w/3);i++){const x=-w/2+1.9+i*3;if(x>w/2-1.2)break;const lk=R()<.75?1:.35;b.win(2.8,4,x,.3,-.38,13+(i%3===1?1:0),L.map(v=>v*lk));b.box(.1,4.4,.12,x+1.45,0,-.34,0x8b9298)}
  for(let i=0;i<=Math.floor(w/6);i++)b.box(.6,5.1,.6,-w/2+.3+i*(w-.6)/Math.floor(w/6),0,-.2,0xa9a59c,{pt:5});b.box(w+.5,.5,1.2,0,4.75,0,0x8a8d8e,{pt:0});b.box(4.4,.22,2.6,0,3.5,1.2,0x7d8488);
  const n=Math.floor(w/3.2);for(let i=0;i<=n;i++)b.box(.16,h-5,.22,-w/2+i*w/n,5,.06,0x9aa2a8,{skip:'5'});for(let y=8.5;y<h;y+=7)b.box(w+.1,.22,.16,0,y,.04,0x8f969c,{skip:'5'});b.box(w+.3,1.4,d+.3,0,h,-d/2,0x6d7276);b.box(w*.4,3,d*.4,0,h+1.4,-d/2,0x646a6e);b.sph(.18,w*.3,h+1.7,-1,0xff4a3a,{k:'glow',d:5,mul:T.lamp*2+.2})}

// ---------- 街道 ----------
const MARK=0xc9c6ba;
function roadBase(b,len,W,sw,T,o={}){const rw=W-sw*2;const z0=-24,z1=len+24;const step=12;for(let z=z0;z<z1;z+=step){b.quad('std',rw+.02,step,0,-step/2+.0,z+step/2,o.road||0x4a4d52,undefined,{rx:-HP,pt:o.rpt||3});for(const s of[-1,1]){b.box(sw,.16,step,s*(W/2-sw/2),0,z+step/2,o.walk||0x8d8880,{pt:o.wpt||2,skip:'35'});b.box(.14,.18,step,s*(rw/2),0,z+step/2,0xa09c92,{pt:5,skip:'3'})}}
  if(o.lines!==0){for(let z=z0+1;z<z1;z+=6)b.box(.14,.006,2.6,0,.004,z+1.3,o.lines||MARK,{skip:'3'});for(const s of[-1,1])if(o.edge!==false)b.box(.1,.006,z1-z0,s*(rw/2-.35),.004,(z0+z1)/2,MARK,{skip:'3'})}
  const R=rng(9);for(let z=4;z<len;z+=17){b.cyl(.36,.012,(R()-.5)*rw*.5,0,z+R()*5,0x3a3c3f,{seg:16});b.box(.5,.012,.3,rw/2-.3,0,z+3,0x2c2e30)}}
function zebra(b,z,rw){for(let x=-rw/2+.5;x<rw/2-.3;x+=.95)b.box(.48,.007,2.6,x+.24,.005,z,0xd2cfc4,{skip:'3'})}
function sideRun(len,R,wfn,f){let z=-22,i=0;while(z<len+22){const w=wfn(R,i);f(z+w/2,w,i++);z+=w}}
export function makeStreet(o={}){const kind=o.kind||'old',len=o.len||100,seed=o.seed||1,T=T_(o.time);const W=o.width||({old:12.5,office:16,campus:14,market:12.5,site:14}[kind]);const sw=Math.min(W*.22,{old:2.4,office:3.2,campus:2.8,market:2.6,site:2}[kind]);const rw=W-sw*2,X=W/2;const group=new THREE.Group();
  const CH=32,chunks=new Map();const ck=z=>{const k=Math.floor(z/CH);if(!chunks.has(k))chunks.set(k,new B(o.time||'night'));return chunks.get(k)};
  const base=new B(o.time||'night');
  const at=(z,s,f,x=X)=>{const b=ck(z);b.push(s*x,0,z,s>0?-HP:HP);f(b);b.pop()};
  const lamps=(gap,off,h,x=rw/2+.45)=>{let i=0;for(let z=off;z<len+10;z+=gap,i++){const s=i%2?1:-1;lampPost(ck(z),s*x,z,s,T,h)}};
  const poles=(s,x,gap,R,h=8.5)=>{const zs=[];for(let z=-8;z<len+14;z+=gap)zs.push(z);zs.forEach((z,i)=>{const b=ck(z);elecPole(b,s*x,z,s,h,R);if(i<zs.length-1){for(let k=0;k<2;k++)for(let j=0;j<4;j++)b.wire([s*x-.7+j*.46,h-.3-k*.8,z],[s*x-.7+j*.46,h-.3-k*.8,zs[i+1]],.45+R()*.3,.012,0x1d2024,7);for(let j=0;j<3;j++)b.wire([s*x,h-1.9-j*.12,z],[s*x,h-1.9-j*.12,zs[i+1]],.7+R()*.6,.022,0x1a1c20,7)}
      for(let j=0;j<3;j++)b.wire([s*x,h-1.2-R(),z],[(R()<.45?-s:s)*(X-.05),4+R()*4.5,z+(R()-.5)*14],.3+R()*.6,.013,0x1d2024,8)})};
  if(kind==='old'||kind==='market'){
    roadBase(base,len,W,sw,T,{road:kind==='market'?0x5a564f:0x4c4e52,rpt:3,lines:kind==='market'?0:MARK,edge:kind!=='market'});
    for(const s of[-1,1]){const R=rng(seed*31+(s>0?7:3)+(kind==='market'?100:0));sideRun(len,R,r=>pick(r,[7.2,10.8,14.4]),(z,w)=>at(z,s,b=>{const fl=kind==='market'?2+Math.floor(R()*2):3+Math.floor(R()*3);oldFacade(b,{w:w-.12,floors:fl,R,T,shops:true,depth:9});const n=Math.round(w/3.6);for(let i=0;i<n;i++){b.push(-w/2+3.6*(i+.5),0,.06);shop(b,3.56,R,T);b.pop();if(R()<.4)vsignBox(b,-w/2+3.6*i+.1,3.9+R()*1.2,.75,R,T)}}));
      // 人行道上的东西
      for(let z=2;z<len+6;z+=2.6+R()*2.2){const b=ck(z),x=s*(rw/2+.55),k=R();if(k<.2)ebike(b,x,z,s*HP+(R()-.5)*.4,pick(R,[0xb8433a,0x3f6fa8,0x2c3038,0xd8d4c8,0x4f8060]),R);else if(k<.34&&kind==='old'){bikeRow(b,x,z,4+Math.floor(R()*3),s*HP+Math.PI*0,R);z+=2.2}else if(k<.42)bin(b,x,z,-s*HP,R);else if(k<.56)stoolSet(b,s*(rw/2+1.15),z,R);else if(k<.68){for(let q=0;q<3;q++)plant(b,x+(R()-.5)*.4,.16,z+q*.4,2,R)}else if(k<.8){b.cyl(.15,.4,x,.16,z,0x4f8ab0,{seg:10});b.cyl(.15,.4,x+.1,.16,z+.35,0x4f8ab0,{seg:10});b.rbox(.5,.4,.4,x,.16,z+.9,0xa88a5e,{r:.02,sg:1})}else if(k<.9){b.rbox(.6,.95,.06,x,.16,z,0x3b3f45,{r:.02,ry:.2});b.box(.5,.7,.01,x,.3,z+.04,pick(R,[0xd9b44a,0xb8433a,0xe4dcc8]),{ry:.2})}}}
    poles(1,rw/2+.35,24,rng(seed+5));if(kind==='old')poles(-1,rw/2+.35,33,rng(seed+6),7.6);lamps(22,6,5.8);
    if(kind==='old'){const R=rng(seed+44);for(let z=12;z<len;z+=30){tree(ck(z),-(rw/2+.7),z,R,{h:4.6,n:8})}for(let z=9;z<len;z+=21){const q=ck(z),y=5.2+R();q.wire([-X+.1,y,z],[X-.1,y+R(),z+2],.5,.012,0x1d2024,9);laundry(q,-X+1.2,y-1.2,1.8,z,R)}}
    if(kind==='market'){const R=rng(seed+70);const F=[0x6f9a4a,0xc8463a,0xd99a3a,0xd8d0b8,0x7a4a7a,0x4f8048,0xd8b84a];
      for(const s of[-1,1])for(let z=3;z<len+4;z+=3.3){if(R()<.14)continue;const b=ck(z),x=s*(rw/2+.15);const cc=pick(R,[0xb0463a,0x3f6f9a,0x4f8060,0xc98a3a,0x6a5a86]);b.push(x,0,z,s>0?-HP:HP);b.box(2.7,.07,1.2,0,.72,.0,0x8a7352);for(const q of[-1.25,1.25])for(const r of[-.5,.5])b.box(.06,.72,.06,q,0,r,0x6a5a44);for(const q of[-1.35,1.35]){b.cyl(.025,2.45,q,0,.62,0x9aa0a4,{seg:6});b.cyl(.025,2.75,q,0,-.6,0x9aa0a4,{seg:6})}b.box(3.0,.035,1.9,0,2.52,.12,cc,{pt:9,rx:.18});b.box(3.0,.22,.02,0,2.14,1.06,cc,{pt:9});
        for(let i=0;i<3;i++){crate(b,-.88+i*.88,.79,.25,.8,.52,pick(R,[0x3f7a8c,0x7a5a3a,0xb8433a]),pick(R,F),R);crate(b,-.88+i*.88,.93,-.28,.8,.45,pick(R,[0x3f7a8c,0x7a5a3a]),pick(R,F),R)}if(R()<.7)crate(b,-.7+R()*1.2,.0,.95,.7,.5,0x4f6a8c,pick(R,F),R);
        b.rod([.2,2.45,.3],[.2,2.0,.3],.008,0x222,{seg:3});b.sph(.065,.2,1.95,.3,0xffd9a0,{k:'glow',d:5,mul:.6+T.lamp*2.4});if(T.lamp>.1){b.halo(.8,.2,1.95,.36,0xffa850,.4*T.lamp);b.pool(1.6,0,.7,0xffa850,.35*T.lamp)}b.pop();
        if(R()<.5){for(let q=0;q<2;q++)b.cyl(.2,.35,x-s*(.9+q*.1),0,z+.9+q*.5,pick(R,[0x8a7352,0xb8433a,0x3f6fa8]),{seg:10,top:1.2})}}
      for(let z=6;z<len;z+=9){const b=ck(z);b.wire([-X+.1,4.4,z],[X-.1,4.4,z+1],.7,.012,0x222428,10);for(let i=1;i<7;i++){const k=i/7,y=4.4-.7*4*k*(1-k);const lx=lerp(-X,X,k),r=.17;b.geo(sphG(7),lx,y-.26,z+k,r,r*.86,r,0xc23428);b.cyl(.075,.04,lx,y-.13,z+k,0xd9a83a,{seg:8});b.cyl(.075,.04,lx,y-.43,z+k,0xd9a83a,{seg:8});b.box(.03,.16,.03,lx,y-.6,z+k,0xc23428);if(T.lamp>.3)b.halo(.42,lx,y-.26,z+k+.18,0xff5a30,.35*T.lamp)}}}
  }else if(kind==='office'){
    roadBase(base,len,W,sw,T,{road:0x474b52,walk:0x9a9a98});for(const s of[-1,1]){base.box(1.1,.006,len+48,s*(rw/2-.62),.005,len/2,0x4f7a5c,{pt:3,skip:'3'})}zebra(base,14,rw);zebra(base,62,rw);
    for(const s of[-1,1]){const R=rng(seed*17+(s>0?5:2));sideRun(len,R,r=>pick(r,[16,20,24]),(z,w)=>at(z,s,b=>{tower(b,w-1.4,16,26+R()*46,R,T,T.lit*1.7);b.box(1.4,7,8,w/2-.05,0,-6,0x6a7076,{pt:7+.3})},X+.8));
      for(let z=1,i=0;z<len+8;z+=7,i++){const b=ck(z),x=s*(rw/2+.7);if(i%2===0){b.box(1.1,.02,1.1,x,.15,z,0x54483c);tree(b,x,z,R,{h:4.8,n:8,leaf:[0x5f8048,0x6f8a4a,0x4f7444]})}else{b.rbox(1.5,.5,.6,x+s*1.4,.16,z,0x8a8d8e,{r:.05});for(let q=0;q<4;q++)b.sph(.3,x+s*1.4-.5+q*.34,.75,z,0x4f7444,{d:5})}for(let q=0;q<3;q++)b.cyl(.06,.75,s*(rw/2+.25),.16,z+1+q*1.6,0x6d7276,{seg:8})}
      bikeRow(ck(6),s*(rw/2+.8),s>0?3:9,9,s*HP,R);bikeRow(ck(30),s*(rw/2+.8),s>0?28:36,10,s*HP,R);bikeRow(ck(56),s*(rw/2+.8),s>0?52:58,9,s*HP,R);bin(ck(20),s*(rw/2+.6),21,-s*HP,R);
      const z=s>0?42:24,b=ck(z);b.push(s*(rw/2+1.4),.16,z,s>0?-HP:HP);b.box(5,.12,1.6,0,2.5,0,0x5a6670);for(const q of[-2.3,0,2.3])b.box(.1,2.5,.1,q,0,-.6,0x7d8890);b.box(4.6,1.7,.04,0,.5,-.62,0x6f8a98);b.quad('glow',1.3,1.8,1.6,.45,-.58,0xcfe0ea,undefined,{mul:.35+T.lamp*.7});b.quad('glow',1.0,.7,1.6,.95,-.57,0xd98a4a,undefined,{mul:.5+T.lamp*.6});b.rbox(2.2,.08,.4,-.9,.45,-.25,0x8a9298,{r:.03,sg:1});b.pop();
      const zz=s>0?16:12;const q=ck(zz);q.cyl(.09,6,s*(rw/2+.3),0,zz,0x5a6268,{seg:8});q.rod([s*(rw/2+.3),5.8,zz],[s*1.4,5.9,zz],.06,0x5a6268);q.rbox(.95,.36,.2,s*1.7,5.6,zz,0x22262a,{r:.05});for(const f of[-.13,.13]){q.sph(.1,s*1.7+.3,5.78,zz+f,s>0?0x3fd07a:0x1f3a2c,{k:'glow',d:6,mul:s>0?1.5:.5});q.sph(.1,s*1.7-.3,5.78,zz+f,s>0?0x3a1a18:0xff4a38,{k:'glow',d:6,mul:s>0?.5:1.6})}}
    lamps(20,8,7.2);
  }else if(kind==='campus'){
    roadBase(base,len,W,sw,T,{road:0x5b5c5e,walk:0x9c7f6c,edge:false,lines:0});
    for(const s of[-1,1]){const R=rng(seed*23+(s>0?4:1));sideRun(len,R,r=>pick(r,[24,30]),(z,w,i)=>at(z,s,b=>campusBld(b,w-3,4+(i%2),R,T,i%2?0x9a4a38:0xc2b7a2),X+4.5));
      for(let z=-3;z<len+8;z+=6.2){const b=ck(z);b.box(1.2,.03,1.2,s*(rw/2+.75),.15,z,0x54483c);tree(b,s*(rw/2+.75),z,R,{h:5.4+R()*.8,s:1.25,n:11,leaf:[0x8a9444,0xb09a40,0x6f8a42,0xc0943c]})}
      for(let z=-22;z<len+22;z+=4)ck(z).box(1.0,.62,3.9,s*(X+.4),.0,z+2,0x4a6a3c,{pt:12});for(let z=-22;z<len+22;z+=8)ck(z).box(4,.08,8,s*(X+2.6),0,z+4,0x5a7040,{pt:12});
      for(let z=s>0?8:20;z<len;z+=26){const b=ck(z);noticeBoard(b,s*(rw/2+2.0),z,s>0?-HP:HP,R,T)}bikeRow(ck(z0c(s)),s*(rw/2+1.9),s>0?18:3,10,s*HP,R,.48);bikeRow(ck(44),s*(rw/2+1.9),s>0?44:34,9,s*HP,R,.48);for(let z=13;z<len;z+=24){const b=ck(z);b.push(s*(rw/2+1.7),.16,z+4,s>0?-HP:HP);b.rbox(1.7,.07,.45,0,.42,0,0x9a6a42,{r:.02});b.rbox(1.7,.3,.05,0,.62,-.24,0x9a6a42,{r:.02,rx:-.15});for(const q of[-.7,.7])b.box(.07,.45,.4,q,0,0,0x3f4448);b.pop()}}
    lamps(19,5,4.6);const R=rng(3);for(let i=0;i<260;i++){const z=R()*len,b=ck(z);b.box(.1+R()*.06,.006,.09,(R()<.5?-1:1)*(rw/2-R()*R()*2.6),.006+R()*.004,z,pick(R,[0xb8893a,0xa06a34,0xc9a24a]),{ry:R()*6,skip:'3'})}
    for(let z=22;z<len;z+=40){const b=ck(z);b.box(rw+2.6,.75,.03,0,5.1,z,0xb82f28);for(let i=0;i<8;i++)b.box(.42,.4,.035,-3.4+i*.97,5.28,z,0xf2dfae);b.rod([-rw/2-1.3,5.8,z],[-rw/2-1.3,0,z],.04,0x6a6f72);b.rod([rw/2+1.3,5.8,z],[rw/2+1.3,0,z],.04,0x6a6f72)}
  }else{ // site
    roadBase(base,len,W,sw,T,{road:0x605a52,walk:0x857c70,wpt:5,lines:0xa8a294});
    for(const s of[-1,1]){const R=rng(seed*41+(s>0?6:2));for(let z=-22,i=0;z<len+22;z+=3,i++){const b=ck(z),x=s*(X-.1);b.box(.06,2.5,2.96,x,.35,z+1.5,i%5===4?0xd6d8d6:0x4286c0,{pt:4});b.box(.36,.36,3,x,0,z+1.5,0xa8a49a,{pt:5});b.box(.09,2.6,.09,x-s*.06,.3,z,0xd8d8d2);b.box(.12,.1,3,x,2.85,z+1.5,0xe0a92e);if(i%5===4){b.quad('std',1.7,1.2,x-s*.04,1.0,z+1.5,pick(R,[0x3f8a5a,0xd9a83a,0xc8463a]),undefined,{ry:s>0?-HP:HP});b.quad('std',1.3,.2,x-s*.045,1.75,z+1.5,0xf0ead8,undefined,{ry:s>0?-HP:HP});b.quad('std',1.1,.12,x-s*.045,1.45,z+1.5,0xf0ead8,undefined,{ry:s>0?-HP:HP})}if(i%3===0){b.box(.1,.12,.1,x,2.95,z,0x333);b.sph(.07,x,3.12,z,0xff5a38,{k:'glow',d:5,mul:.4+T.lamp*2.2});if(T.lamp>.2)b.halo(.5,x-s*.1,3.12,z,0xff5030,.4*T.lamp,s>0?-HP:HP)}}
      sideRun(len,R,r=>pick(r,[18,22,26]),(z,w,i)=>at(z,s,b=>siteBld(b,w-2.5,3+Math.floor(R()*5),R,T,i),X+3.5));
      for(let z=5;z<len;z+=4.5+R()*4){const b=ck(z),x=s*(rw/2+.7),k=R();if(k<.25){b.push(x,.16,z,s*.1);for(let i=0;i<7;i++)b.cyl(.07,3,-.3+(i%4)*.15+(i>3?.07:0),i>3?.2-1.43:.07-1.43,0,0x8a7a68,{rx:HP,seg:7,k:'metal'});b.pop();z+=2}else if(k<.5){for(let i=0;i<3;i++){b.cyl(.17,.55,x-s*.2,.16,z+i*.8,0xe0582a,{seg:10,top:.18});b.cyl(.135,.12,x-s*.2,.36,z+i*.8,0xe8e4da,{seg:10,top:.8});b.box(.42,.04,.42,x-s*.2,.16,z+i*.8,0xb84a24)}z+=1.4}else if(k<.68){for(let i=0;i<3;i++)for(let j=0;j<3-i;j++)b.rbox(.62,.16,.4,x,.16+i*.15,z+j*.42+i*.2,0xa89c86,{r:.06});}else if(k<.82){b.push(x,.16,z,-s*HP);b.box(1.8,.9,.05,0,.2,0,0xe0a92e,{pt:9});b.box(.06,1.1,.4,-.8,0,0,0x54565a);b.box(.06,1.1,.4,.8,0,0,0x54565a);b.pop()}else b.geo(icoG(),x+s*.2,.2,z,.9,.5,1.1,0xa08d6c,{pt:12})}}
    lamps(24,10,6);crane(ck(20),X+1.9,34,34,-1.9,T);crane(ck(60),-X-1.9,66,40,1.1,T);crane(ck(100),X+1.9,98,48,-1.2,T);
  }
  // 两头的城市
  const ends=new B();if(o.ends!==false){farTowers(ends,len+46,220,seed+9,T,{gap:X+(kind==='office'?4:1),rows:3,lit:T.lit*1.1});farTowers(ends,-46,220,seed+12,T,{gap:X+(kind==='office'?4:1),rows:3,lit:T.lit*1.1});base.quad('std',240,60,0,-30-.02,len+50,0x55565a,undefined,{rx:-HP,pt:3});base.quad('std',240,60,0,-30-.02,-50,0x55565a,undefined,{rx:-HP,pt:3})}
  base.done(group,{cast:false});ends.done(group,{cast:false});for(const b of chunks.values())b.done(group);
  return {group,width:W,sideX:X,roadW:rw,walkX:rw/2+sw/2,len}}
const z0c=s=>s>0?18:3;
function campusBld(b,w,fl,R,T,col){const FH=3.4,H=fl*FH+.6,d=11;b.box(w,H+.8,d-2,0,0,-d/2-1,col,{pt:col===0x9a4a38?11:1,skip:'3'});b.box(w+.3,.3,d+.4,0,H+.6,-d/2,0xb8b2a4,{pt:5});const n=Math.round(w/3.2),bw=w/n;
  for(let f=0;f<fl;f++){const y=.6+f*FH;b.box(w,.22,2.1,0,y-.22,-1.0,0xc9c2b2,{pt:5});b.box(w,1.0,.14,0,y,-.02,f%2?0xd2cbbb:col,{pt:5});b.box(w,.07,.2,0,y+1.0,-.02,0xe0dacb);for(let i=0;i<n;i++){const x=-w/2+bw*(i+.5),on=R()<T.lit*1.3;b.win(1.9,1.7,x-.3,y+.95,-1.96,on?7:4,on?C(0xfff0d0,(.7+.4*R())*T.warmMul):T.glass);b.box(.8,2.3,.05,x+1.1,y,-1.95,0x6f5540)}}
  for(let i=0;i<=n;i++)b.box(.42,H,.42,-w/2+i*w/n,0,-.05,0xd6cfbf,{pt:5});b.box(5,3.6,1.2,0,0,.4,0xc9c2b2,{pt:5});b.win(2.6,2.6,0,.3,1.02,7,C(0xffe6c0,.8));b.box(5.6,.3,2.2,0,3.5,.8,0xb0a998);for(let i=0;i<3;i++)b.box(4.4,.15*(3-i),.35,0,0,1.15+i*.35,0x9a958a,{pt:5})}
function noticeBoard(b,x,z,ry,R,T){b.push(x,.16,z,ry);for(const q of[-1.7,1.7])b.box(.1,2.3,.1,q,0,0,0x8a9094);b.box(3.5,1.4,.12,0,.75,0,0x9a2f28);b.box(3.3,1.12,.02,0,.8,.065,0xe8e2d2);b.box(3.3,.12,.02,0,1.96,.065,0xe0b04a);let i=0;for(let q=-1.4;q<1.5;q+=.48){for(let k=0;k<2;k++){const h=.3+R()*.14;b.box(.38,h,.01,q,1.42-k*.52,.08,pick(R,[0x8fb0c4,0xd9a08a,0xe0c47a,0xa4c09a,0xc9c4d6,0xd86a5a]),{rz:(R()-.5)*.05});b.box(.26,.04,.012,q,1.5-k*.52,.084,0x5a5f66)}}b.box(3.9,.08,.8,0,2.3,.15,0x4f7a86,{rx:.12});if(T.lamp>.2){b.box(3.2,.04,.06,0,2.12,.2,0xfff0d0,{k:'glow',mul:1.6*T.lamp});b.halo(1.7,0,1.5,.16,0xffe0b0,.2*T.lamp)}b.pop()}
function siteBld(b,w,fl,R,T,i){const FH=3.2,d=13;const net=R()<.6;for(let f=0;f<=fl;f++){b.box(w,.24,d,0,f*FH,-d/2-1,0xa29c90,{pt:5});if(f<fl){const n=Math.round(w/4);for(let k=0;k<=n;k++)for(const z of[-1.3,-d/2-1,-d-.6])b.box(.45,FH,.45,-w/2+.3+k*(w-.6)/n,f*FH,z,0x9a9488,{pt:5});if(R()<.5)b.box(w*.5,FH,.2,(R()-.5)*w*.4,f*FH,-3.2,0xa08872,{pt:11});if(T.lamp>.3&&R()<.5){const x=(R()-.5)*w*.8;b.sph(.12,x,f*FH+2.7,-2,0xfff0d0,{k:'glow',d:5,mul:2.4*T.lamp});b.halo(2.6,x,f*FH+2.5,-1.7,0xffc070,.4*T.lamp)}}}
  const H=fl*FH;for(let k=0;k<6;k++)b.rod([-w/2+.3+k*(w-.6)/5,H,-1.3],[-w/2+.3+k*(w-.6)/5,H+1.5,-1.3],.02,0x7a4a34,{seg:4});
  const nh=net?H*(.55+R()*.4):H*.35;b.box(w+.6,nh,.05,0,0,.35,0x63ad82,{pt:10});for(let x=-w/2;x<=w/2+.1;x+=w/Math.round(w/1.9)){b.box(.055,H+1.2,.055,x,0,.5,0xb0903a,{skip:'5'});}for(let y=1.8;y<H+1;y+=1.9){b.box(w+.4,.05,.05,0,y,.5,0xb0903a,{skip:'5'});if(y<H)b.box(w+.2,.05,.9,0,y-.1,-.05,0x8a7a5a,{skip:'5'})}for(let k=0;k<3;k++)b.rod([-w/2+k*w/3,0,.55],[-w/2+(k+1)*w/3,H*.8,.55],.028,0xb0903a,{seg:4})}
function crane(b,x,z,h,ry,T){b.push(x,0,z,ry);const c=0xd9a032,t=.09;for(const q of[-.8,.8])for(const r of[-.8,.8])b.box(t*1.6,h,t*1.6,q,0,r,c);for(let y=0;y<h;y+=2){for(const q of[-.8,.8]){b.rod([q,y,-.8],[q,y+2,.8],.05,c,{seg:3});b.rod([-.8,y,q],[.8,y+2,q],.05,c,{seg:3})}}b.box(2.2,.4,2.2,0,h,0,c);b.rbox(1.3,1.8,1.4,1.3,h-1.4,.6,0xd8d4c4,{r:.1});const L=34;for(const q of[-.55,.55])b.box(.12,.12,L,q,h+.6,L/2-2,c);b.box(.12,.12,L-2,0,h+1.8,L/2-2,c);for(let q=-1;q<L-3;q+=1.7){b.rod([-.55,h+.65,q],[0,h+1.85,q+.85],.045,c,{seg:3});b.rod([.55,h+.65,q],[0,h+1.85,q+.85],.045,c,{seg:3});b.rod([0,h+1.85,q+.85],[-.55,h+.65,q+1.7],.045,c,{seg:3})}for(const q of[-.55,.55])b.box(.12,.12,11,q,h+.6,-6.5,c);b.box(1.6,2,2.4,0,h-.9,-10.6,0x8d8a82,{pt:5});b.box(.2,6,.2,0,h+.6,0,c);b.rod([0,h+6.5,0],[0,h+1.9,20],.04,0x55585a,{seg:3});b.rod([0,h+6.5,0],[0,h+.8,-11],.04,0x55585a,{seg:3});b.rod([0,h+.6,18],[0,h-14,18],.03,0x3a3c3e,{seg:3});b.box(.5,.7,.3,0,h-14.6,18,0xd9a032);b.sph(.22,0,h+6.8,0,0xff4030,{k:'glow',d:5,mul:.4+2*T.lamp});b.sph(.2,0,h+2.1,L-3,0xff4030,{k:'glow',d:5,mul:.4+2*T.lamp});b.pop()}

// ---------- 老小区楼 ----------
export function makeOldBlock(o={}){const T=T_(o.time),R=rng(o.seed||1),b=new B(o.time||'night'),group=new THREE.Group();const w=o.w||14;const f=oldFacade(b,{w,floors:o.floors||6,R,T,shops:!!o.shops,depth:o.depth||9,lit:o.lit??T.lit});if(o.shops){const n=Math.round(w/3.6),sw=w/n;for(let i=0;i<n;i++){b.push(-w/2+sw*(i+.5),0,.06);shop(b,sw-.04,R,T);b.pop()}}
  const m=b.done(group),col=m.win&&m.win.geometry.attributes.color;const off=T.glass;const base=f.W.map(q=>[col.getX(q.s),col.getY(q.s),col.getZ(q.s)]);const wm=C(o.warm!==undefined&&typeof o.warm==='number'&&o.warm>1?o.warm:0xffb45a);
  const setLit=(k,warm=0)=>{f.W.forEach((q,i)=>{const a=smooth(clamp((k*1.08-q.th)/.06));const wk=clamp(+warm||0);const l=.299*q.c[0]+.587*q.c[1]+.114*q.c[2];const j=off.map((v,n)=>lerp(v*(.8+.4*((i*7%5)/5)),lerp(q.c[n],wm[n]*1.6*(.7+.6*((i*3%7)/7)),wk),a));for(let n=0;n<4;n++)col.setXYZ(q.s+n,j[0],j[1],j[2])});col.needsUpdate=true};
  return {group,windows:f.W.map(q=>({pos:V(q.x,q.y,q.z),w:q.w,h:q.h})),setLit,height:f.H}}

// ---------- 早点铺 ----------
function steamer(b,x,y,z,r,n){for(let i=0;i<n;i++){const yy=y+i*.115;b.cyl(r,.1,x,yy,z,0xc99f62,{seg:22});b.tor(r,x,yy+.1,z,0xa87c44,{t:.045,a:5,b:22,rx:HP});b.tor(r,x,yy+.015,z,0xdab878,{t:.035,a:4,b:22,rx:HP})}const t=y+n*.115;return t}
function lid(b,x,y,z,r){b.geo(sphG(8),x,y,z,r,r*.32,r,0xc4975a);b.tor(r,x,y,z,0xa87c44,{t:.05,a:5,b:22,rx:HP});b.sph(.035,x,y+r*.34,z,0x8a5f34,{d:5})}
const bunB=(b,x,y,z,s=1)=>{b.geo(sphG(7),x,y+.028*s,z,.062*s,.045*s,.062*s,0xf3e9d6);b.sph(.014*s,x,y+.072*s,z,0xe6d8be,{d:4})};
function eggs(b,x,y,z,R){b.cyl(.17,.09,x,y,z,0x9a7444,{seg:32,top:1.15});for(let i=0;i<9;i++){const a=i*2.4,r=i?.05+.022*Math.sqrt(i)*2:.0;b.geo(sphG(11),x+Math.cos(a)*r,y+.105+(i<4?.03:0),z+Math.sin(a)*r,.03,.038,.03,0xd9a679,{rx:R()*1.5,rz:R()})}}
function gas(b,x,y,z){b.cyl(.155,.42,x,y+.05,z,0x8494a0,{seg:16});b.geo(sphG(7),x,y+.47,z,.155,.09,.155,0x8494a0);b.geo(sphG(7),x,y+.06,z,.155,.06,.155,0x8494a0);b.tor(.09,x,y+.6,z,0x6f7d88,{t:.12,a:4,b:14,rx:HP});b.cyl(.025,.12,x,y+.53,z,0xc9a040,{seg:8,k:'metal'});b.box(.012,.1,.012,x+.09,y+.52,z,0x6f7d88);b.box(.012,.1,.012,x-.09,y+.52,z,0x6f7d88)}
function bagHang(b,x,y,z){b.box(.17,.26,.05,x,y-.3,z,0xe4dfd4,{rz:.05});b.box(.15,.24,.05,x+.05,y-.29,z+.03,0xd98a7a,{rz:-.06})}
export function makeStall(o={}){const T=T_(o.time||'predawn'),R=rng(o.seed||4),b=new B(o.time||'predawn'),group=new THREE.Group();const H=.84;
  // 柜台（不锈钢，大板）
  b.rbox(3.5,.05,.72,0,H-.05,0,0xc4cacd,{r:.015,k:'metal'});b.box(3.4,.68,.03,0,.1,.32,0xa9b1b5,{k:'metal'});b.box(3.4,.03,.6,0,.18,0,0x8d959a,{k:'metal'});for(const x of[-1.7,-.6,.6,1.7])for(const z of[-.31,.31])b.box(.05,H-.05,.05,x,0,z,0x9aa2a6,{k:'metal'});b.box(1.55,.34,.012,0,.32,.342,0xb83a2c);b.sign(0,1.5,.32,0,.33,.352,.75);
  for(let i=0;i<2;i++){b.box(.7,.5,.01,-1.25+i*2.5,.2,.338,0x9aa4a8,{k:'metal'})}
  // 灶 + 蒸笼
  b.cyl(.31,.09,-1.28,H,0,0x3a3d40,{seg:20});let t=steamer(b,-1.28,H+.09,0,.29,4);lid(b,-1.28,t,0,.29);const t2=steamer(b,-.66,H,.05,.24,2);for(let i=0;i<7;i++){const a=i*1.047;bunB(b,-.66+(i?Math.cos(a)*.145:0),t2-.03,.05+(i?Math.sin(a)*.145:0),1)}
  // 案板、面粉、面团、擀面杖
  b.rbox(1.02,.045,.62,1.12,H,-.02,0xc79a62,{r:.012});b.geo(cylG(20),1.08,H+.048,-.04,.36,.004,.22,0xf1ebdf);b.rod([.75,H+.075,.2],[1.15,H+.075,.24],.021,0xb98a54,{seg:9});for(let i=0;i<4;i++)b.geo(sphG(6),1.38+(i%2)*.11,H+.07,-.2+Math.floor(i/2)*.12,.045,.036,.045,0xf0e6d2);b.cyl(.15,.13,1.48,H,.17,0xd9dcdc,{seg:16,top:1.25,k:'metal'});b.geo(cylG(16),1.48,H+.125,.17,.17,.01,.17,0xf4efe4);
  // 茶叶蛋锅、豆浆桶
  b.cyl(.15,.17,.44,H,-.12,0x8f979b,{seg:36,k:'metal'});for(let i=0;i<6;i++){const a=i*1.05;b.geo(sphG(10),.44+Math.cos(a)*.075,H+.17,-.12+Math.sin(a)*.075,.032,.03,.032,0x9a6238)}eggs(b,.42,H,.22,R);
  for(let i=0;i<3;i++)b.cyl(.035,.1,-.26+i*.085,H,.27,0xe9e2d2,{seg:10,top:1.2});
  gas(b,-1.45,.2,-.02);b.rod([-1.45,.75,0],[-1.3,H,0],.012,0xb04a30,{seg:5});b.cyl(.2,.42,-.9,.21,0,0xc4cacd,{seg:16,k:'metal'});for(let i=0;i<3;i++)b.rbox(.5,.16,.4,.95,.21+i*.16,0,0xe2dac8,{r:.06});
  // 棚架、雨棚、灯
  const TP=2.42;for(const x of[-1.85,1.85]){b.cyl(.028,TP+.2,x,0,-.55,0x8d959a,{seg:8});b.cyl(.028,TP-.2,x,0,1.25,0x8d959a,{seg:8});b.rod([x,TP+.2,-.55],[x,TP-.2,1.25],.022,0x8d959a)}b.rod([-1.85,TP-.2,1.25],[1.85,TP-.2,1.25],.022,0x8d959a);b.box(4.1,.03,2.25,0,TP+.03,.42,0xb23c30,{pt:9,rx:.22});b.box(4.1,.24,.02,0,TP-.45,1.51,0xb23c30,{pt:9});
  b.rod([-1.85,TP-.02,.35],[1.85,TP-.02,.35],.014,0x44484a,{seg:4});const lx=.15,ly=2.02;b.rod([lx,TP,.3],[lx,ly+.1,.3],.007,0x222,{seg:3});b.geo(cylG(16,.25),lx,ly+.09,.3,.17,.1,.17,0x3f6a58);b.sph(.055,lx,ly,.3,0xffd9a0,{k:'glow',d:7,mul:1.2+3.4*T.lamp});if(T.lamp>.05){b.halo(1.0,lx,ly,.36,0xffa040,.55*T.lamp);b.pool(2.6,0,1.1,0xffa040,.4*T.lamp,.02)}
  bagHang(b,1.3,TP-.05,.35);bagHang(b,1.55,TP-.05,.35);b.rod([-.3,TP,.35],[-.3,2.05,.35],.006,0x333,{seg:3});b.box(.22,.32,.02,-.3,1.76,.35,0xd9c9a4);
  // 身后：店面
  if(o.back!==false){b.box(6.4,3.9,.3,0,0,-2.75,0xb3a58c,{pt:1});b.box(6.5,.5,.32,0,0,-2.74,0x7a766c,{pt:5});b.win(3.0,2.3,-.7,.1,-2.55,12,C(0xffd8a0,.5+.3*T.lamp));b.box(3.2,.35,.3,-.7,2.4,-2.5,0x7f8486,{pt:6});for(const x of[-2.25,.85])b.box(.1,2.4,.15,x,0,-2.53,0x6d7276);b.box(3.6,.8,.16,-.4,2.86,-2.5,0x50504c);b.sign(0,3.5,.72,-.4,2.9,-2.41,T.sign*1.1);
    // 价目板（只写品名）
    const tx=canvasTex(256,320,(g,w,h)=>{g.fillStyle='#24423a';g.fillRect(0,0,w,h);g.strokeStyle='#b08a54';g.lineWidth=14;g.strokeRect(0,0,w,h);g.fillStyle='#efe6d0';g.font=`700 44px ${FONT}`;g.textAlign='center';['包子','豆浆','油条','鸡蛋','小米粥'].forEach((s,i)=>g.fillText(s,w/2,66+i*54))});const bd=new THREE.Mesh(new THREE.PlaneGeometry(.72,.9),new THREE.MeshStandardMaterial({map:tx,roughness:.9}));bd.position.set(1.65,1.75,-2.58);group.add(bd);
    b.box(1.3,.04,.4,1.75,1.05,-2.4,0x9a7a50);for(let i=0;i<5;i++)b.cyl(.05,.12+R()*.1,1.25+i*.24,1.09,-2.4,pick(R,[0xb8433a,0xd8d0b8,0x4f7a5a,0xc99a4a]),{seg:8});b.cyl(.27,.62,1.55,0,-2.1,0x4f86a8,{seg:16,top:1.08});b.cyl(.27,.5,2.2,0,-2.15,0xc8463a,{seg:16,top:1.1});for(let i=0;i<3;i++)b.rbox(.62,.17,.42,2.75,.0+i*.165,-2.2,0xe2dac8,{r:.06});acUnit(b,2.5,2.9,-2.6,R);b.rod([-3.0,3.4,-2.5],[3.1,3.2,-2.5],.014,0x222428,{seg:4});ads(b,-2.75,.9,-2.6,.6,1.1,6,R);b.cyl(.05,3.9,3.05,0,-2.52,0xa39d8d,{seg:7})}
  if(o.tables!==false){stoolSet(b,2.75,1.5,R);stoolSet(b,-2.95,1.7,R)}
  b.done(group);return {group,anchors:{steam:V(-1.28,t+.1,0),steam2:V(-.66,t2+.06,.05),board:V(1.08,H+.05,-.04),counter:V(.02,H,.08),lamp:V(lx,ly,.3),aunt:V(.1,0,-.72),customer:V(.05,0,.85),eggs:V(.42,H+.12,.22)},counterH:H}}

// ---------- 推车 ----------
export function makeCart(o={}){const group=new THREE.Group(),body=new THREE.Group();group.add(body);const T=T_(o.time||'night'),R=rng(6),b=new B();const L=1.5,Wd=.8,H=.86,wr=.225,by=.34;
  // 底盘
  b.box(Wd,.05,L,0,by,0,0x5f676c,{k:'metal'});for(const x of[-.36,.36])b.box(.05,.06,L+.1,x,by-.05,0,0x4a5257);
  for(const x of[-.37,.37])for(const z of[-.7,.7])b.box(.045,H-by,.045,x,by,z,0x9aa2a6,{k:'metal'});
  // 下层侧板（留开口看见煤气罐）
  b.box(.02,.4,.72,.39,by+.05,.36,0xb4bbbf,{k:'metal'});b.box(.02,.4,.72,-.39,by+.05,.36,0xb4bbbf,{k:'metal'});b.box(.76,.4,.02,0,by+.05,.72,0xb23c30);b.sign(0,.7,.2,0,by+.17,.733,.85);b.box(.01,.16,.6,.402,by+.17,.36,0xb23c30);b.box(.01,.16,.6,-.402,by+.17,.36,0xb23c30);
  gas(b,.14,by+.03,-.4);b.rod([.14,by+.6,-.4],[.05,H-.02,-.1],.011,0xb04a30,{seg:5});b.rbox(.26,.3,.3,-.2,by+.05,-.42,0x4f86a8,{r:.03});
  // 台面
  b.rbox(Wd+.06,.045,L+.06,0,H,0,0xcfd5d8,{r:.012,k:'metal'});b.box(.02,.05,L,.41,H+.04,0,0xaab2b6,{k:'metal'});b.box(.02,.05,L,-.41,H+.04,0,0xaab2b6,{k:'metal'});const y=H+.045;
  b.cyl(.27,.07,.05,y,.36,0x3a3d40,{seg:18});const t=steamer(b,.05,y+.07,.36,.265,4);lid(b,.05,t,.36,.265);const t2=steamer(b,-.16,y,-.2,.2,2);for(let i=0;i<7;i++){const a=i*1.047;bunB(b,-.16+(i?Math.cos(a)*.12:0),t2-.03,-.2+(i?Math.sin(a)*.12:0),.85)}
  b.cyl(.13,.27,.23,y,-.14,0xc4cacd,{seg:16,k:'metal'});b.geo(sphG(6),.23,y+.27,-.14,.13,.035,.13,0xb0b8bc,{k:'metal'});b.sph(.018,.23,y+.315,-.14,0x222,{d:4});eggs(b,.2,y,-.52,R);for(let i=0;i<3;i++)b.cyl(.033,.09,-.3+i*.08,y,-.56,0xe9e2d2,{seg:9,top:1.2});
  // 雨棚
  const TP=1.98;for(const x of[-.37,.37])for(const z of[-.7,.7])b.cyl(.017,TP-H,x,H,z,0x9aa2a6,{seg:7});b.box(.62,.025,L+.5,.27,TP+.05,0,0xb23c30,{pt:9,rz:-.28});b.box(.62,.025,L+.5,-.27,TP+.05,0,0xb23c30,{pt:9,rz:.28});for(const x of[-.565,.565])b.box(.015,.13,L+.5,x,TP-.13,0,0xb23c30,{pt:9});b.rod([0,TP+.14,-L/2-.22],[0,TP+.14,L/2+.22],.014,0x8a9094,{seg:5});for(const z of[-.7,.7])b.rod([-.37,TP-.01,z],[.37,TP-.01,z],.012,0x8a9094,{seg:5});
  b.rod([0,TP+.1,-.1],[0,TP-.2,-.1],.006,0x222,{seg:3});b.sph(.045,0,TP-.25,-.1,0xffd9a0,{k:'glow',d:7,mul:.7+3*T.lamp});if(T.lamp>.05){b.halo(.55,0,TP-.25,-.06,0xffa040,.4*T.lamp);b.halo(.55,0.02,TP-.25,-.1,0xffa040,.4*T.lamp,HP)}bagHang(b,.33,TP-.03,-.55);b.box(.2,.28,.05,-.4,H-.36,-.5,0xd8b85a);b.box(.02,.02,.3,-.4,H-.08,-.5,0x777);
  // 推把（-Z 端）
  const hz=-L/2-.3,hy=.98;for(const x of[-.33,.33]){b.rod([x,by+.05,-L/2],[x,hy-.12,-L/2-.12],.019,0x8a9094,{seg:7});b.rod([x,hy-.12,-L/2-.12],[x,hy,hz],.019,0x8a9094,{seg:7})}b.rod([-.36,hy,hz],[.36,hy,hz],.021,0x8a9094,{seg:8});for(const x of[-.27,.27])b.rod([x-.08,hy,hz],[x+.08,hy,hz],.027,0xb23c30,{seg:9});
  // 轮轴
  b.rod([-.42,wr,.52],[.42,wr,.52],.018,0x4a5257,{seg:6});b.rod([-.42,wr,-.52],[.42,wr,-.52],.018,0x4a5257,{seg:6});for(const x of[-.34,.34])for(const z of[-.52,.52])b.box(.04,by-wr+.05,.06,x,wr-.02,z,0x4a5257);
  b.done(body);
  const wheels={},hold={},old={},neu={};for(const[k,x,z]of[['fl',.44,.52],['fr',-.44,.52],['rl',.44,-.52],['rr',-.44,-.52]]){const h=new THREE.Group(),w=new THREE.Group();h.position.set(x,wr,z);h.add(w);group.add(h);old[k]=wheelGeoGroup('old');neu[k]=wheelGeoGroup('new');neu[k].visible=false;w.add(old[k],neu[k]);wheels[k]=w;hold[k]=h}
  const handle={L:new THREE.Object3D(),R:new THREE.Object3D()};handle.L.position.set(.27,hy,hz);handle.R.position.set(-.27,hy,hz);body.add(handle.L,handle.R);const lamp=new THREE.Object3D();lamp.position.set(0,TP-.25,-.1);body.add(lamp);const steam=new THREE.Object3D();steam.position.set(.05,t+.1,.36);body.add(steam);
  let mode='ok',tk=0,bw='fl',named=false;const apply=()=>{const sg=hold[bw].position.x>0?1:-1,fz=hold[bw].position.z>0?1:-1;const drop=(mode==='broken'?.45:mode==='off'?.62:0)+tk;body.rotation.set(fz*.055*drop,0,-sg*.12*drop);body.position.set(0,-.035*drop,0);for(const k in hold){const h=hold[k];h.rotation.set(0,0,0);h.position.y=wr;h.position.x=Math.sign(h.position.x)*.44;old[k].visible=!(mode==='new'&&(k===bw||!named));neu[k].visible=!old[k].visible;wheels[k].visible=true}
    if(mode==='broken'){hold[bw].rotation.set(0,sg*.35,sg*-.42);hold[bw].position.x=sg*.47;hold[bw].position.y=wr-.012}if(mode==='off')wheels[bw].visible=false};
  apply();
  return {group,body,wheels,holders:hold,setWheel(m,which){if(which){bw=which;named=true}mode=m;apply()},tilt(k){tk=k;apply()},roll(d){for(const k in wheels)wheels[k].rotation.x=d/wr},handle,len:L,wheelR:wr,anchors:{lamp,steam,counterY:y},width:Wd}}

// ---------- 坡道 ----------
export function makeSlope(o={}){const len=o.len||16,rise=o.rise??2.4,W=o.width||7,T=T_(o.time||'night'),R=rng(o.seed||8),group=new THREE.Group(),b=new B(o.time||'night');const heightAt=z=>rise*clamp(z/len);const a=Math.atan2(rise,len),sl=Math.hypot(len,rise);const z0=-22,z1=len+44,X=W/2,sw=1.5,rw=W-sw;
  // 路面：平 - 坡 - 平；左侧(+X)是台阶人行道
  const seg3=(zz0,zz1,y,rx,l)=>{const c=(zz0+zz1)/2;b.quad('std',W,l,0,y-l/2,c,0x55575a,undefined,{rx:-HP-rx,pt:3})};seg3(z0,0,0,0,-z0);seg3(0,len,rise/2,a,sl);seg3(len,z1,rise,0,z1-len);
  for(let i=0;i<len/.55;i++){const z=i*.55+.27;b.box(rw-.5,.008,.05,-sw/2,heightAt(z)+.001,z,0x3f4144,{rx:-a,skip:'3'})}// 防滑槽
  const n=Math.round(rise/.16);for(let i=0;i<n;i++){const z=len*i/n;b.box(sw,heightAt(z+len/n)+.02+.3,len/n,X-sw/2,-.3+.12*0,z+len/n/2,0x99948a,{pt:5});b.box(sw,.02,.05,X-sw/2,heightAt(z+len/n)+.02,z+.03,0x7a766c)}b.box(sw,.14,-z0,X-sw/2,0,z0/2,0x8d8880,{pt:2});b.box(sw,.14,z1-len,X-sw/2,rise,(z1+len)/2,0x8d8880,{pt:2});
  for(let i=0;i<=8;i++){const z=len*i/8,y=heightAt(z);b.cyl(.025,.95,X-sw+.06,y,z,0x7a8488,{seg:6})}b.rod([X-sw+.06,.95,0],[X-sw+.06,rise+.95,len],.028,0x7a8488);b.rod([X-sw+.06,.5,0],[X-sw+.06,rise+.5,len],.018,0x7a8488);
  // 两边老楼，逐栋抬高
  const lamps=[];for(const s of[-1,1]){let z=z0,i=0;while(z<z1){const w=pick(R,[7.2,8.5,10.8]);const zc=z+w/2;const y=heightAt(z);b.push(s*X,y-.02,zc,s>0?-HP:HP);const sh=(i+(s>0?1:0))%3===1&&(z>len-1||z+w<1);oldFacade(b,{w:w-.15,floors:3+Math.floor(R()*3),R,T,shops:sh,depth:8,lit:T.lit});if(sh){const q=Math.round(w/3.6);for(let k=0;k<q;k++){b.push(-w/2+w/q*(k+.5),0,.06);shop(b,w/q-.04,R,T);b.pop()}}b.box(w,rise+1,7.9,0,-rise-1,-4,0x857f72,{pt:11,skip:'3'});b.pop();
      if(heightAt(z+w)-y>.3){b.push(s*X,y,zc,s>0?-HP:HP);b.pop()}z+=w;i++}}
  for(const[z,s]of[[-9,1],[len*.42,-1],[len+7,1],[len+24,-1]]){b.push(0,heightAt(z),0);lampPost(b,s*(X-.35),z,s,T,5.2,1.3,z>0&&z<len?a:0);b.pop();lamps.push(V(s*(X-1.8),heightAt(z)+5.5,z))}
  const ps=[[-16,0],[-1.5,0],[len*.75,0],[len+14,0],[len+32,0]].map(p=>p[0]);ps.forEach((z,i)=>{const y=heightAt(z);b.push(0,y,0);elecPole(b,-X+.4,z,-1,7.6,R);b.pop();if(i<ps.length-1){const y2=heightAt(ps[i+1]);for(let j=0;j<4;j++)b.wire([-X-.3+j*.46,y+7.2,z],[-X-.3+j*.46,y2+7.2,ps[i+1]],.4+R()*.3,.012,0x1d2024,7);for(let j=0;j<3;j++)b.wire([-X+.4,y+5.7-j*.1,z],[-X+.4,y2+5.7-j*.1,ps[i+1]],.6+R()*.5,.02,0x1a1c20,7)}for(let j=0;j<3;j++)b.wire([-X+.4,y+6+R(),z],[X-.05,y+4+R()*3,z+(R()-.5)*8],.4+R()*.4,.013,0x1d2024,8)});
  // 杂物：花盆、电动车、垃圾桶、单车
  for(let i=0;i<4;i++)plant(b,-X+.3,heightAt(3+i*.4),3+i*.4,1.8,R);b.push(-X+.55,heightAt(len+3),0);ebike(b,0,len+3,.2,0x3f6fa8,R);b.pop();ebike(b,-X+.6,-4,.15,0xb8433a,R);bin(b,-X+.45,-7,HP,R);bikeRow(b,-X+.75,-14,5,-.9,R);b.push(-X+.5,heightAt(len*.6),0);b.rbox(.5,.4,.45,0,0,len*.6,0xa88a5e,{r:.02,rx:-a});b.pop();plant(b,-X+.35,heightAt(len*.6+1),len*.6+1,2.2,R);
  const wy=5.6;b.wire([-X+.1,wy,len*.2],[X-.1,wy+.4,len*.24],.35,.012,0x222428,8);laundry(b,-X+1.4,wy-.6,1.7,len*.21,R);
  farTowers(b,z1+16,200,21,T,{gap:0,rows:3,hk:.9});farTowers(b,z0-24,200,24,T,{gap:0,rows:3});b.quad('std',220,40,0,-20-.03,z0-20,0x55565a,undefined,{rx:-HP,pt:3});
  b.done(group);return {group,heightAt,angle:a,lamps,width:W,roadX:-sw/2,len,rise}}

// ---------- 单件 ----------
export function makeBike(color=0xe2b02a){const g=new THREE.Group();const m=new THREE.InstancedMesh(bikeGeo(),M('std'),1);m.setMatrixAt(0,new THREE.Matrix4());m.setColorAt(0,new THREE.Color(color));m.castShadow=m.receiveShadow=true;m.frustumCulled=false;g.add(m);g.group=g;return g}
export function makeTree(seed=1,o={}){const g=new THREE.Group(),b=new B();tree(b,0,0,rng(seed),{h:5,s:1.15,n:11,...o});b.done(g);g.group=g;return g}
export function makeLamp(time='night'){const g=new THREE.Group(),b=new B();lampPost(b,0,0,1,T_(time));b.done(g);g.userData.lamp=V(-1.95,6.5,0);g.group=g;return g}
export function makeCar(o={}){const g=new THREE.Group(),b=new B(),col=o.color||0x7d8a94,T=T_(o.time||'night');const W=1.74;
  const ex=(pts,w,x,c,k,bev=.05)=>{const s=new THREE.Shape();pts.forEach((p,i)=>i?s.lineTo(p[0],p[1]):s.moveTo(p[0],p[1]));s.closePath();const e=new THREE.ExtrudeGeometry(s,{depth:w-bev*2,bevelEnabled:true,bevelThickness:bev,bevelSize:bev*.8,bevelSegments:3,curveSegments:8});e.translate(0,0,-(w-bev*2)/2);b.geo(e,x,0,0,1,1,1,c,{ry:-HP,k})};
  // 侧面轮廓：x 轴 = 车头方向(+Z)
  const arch=(cx,r,n=9)=>{const a=[];for(let i=0;i<=n;i++){const t=Math.PI*(1-i/n);a.push([cx+Math.cos(t)*r,.3+Math.sin(t)*r])}return a};
  const low=[[-2.1,.36],[-1.72,.26],...arch(-1.32,.37),[-.9,.24],[.95,.24],...arch(1.36,.37),[1.78,.26],[2.12,.36],[2.16,.62],[2.05,.76],[1.1,.92],[.8,.95],[-1.55,.98],[-2.05,.95],[-2.16,.8]];ex(low,W,0,col,'metal',.07);
  b.box(W-.24,.1,2.3,0,.24,-.2,0x2a2c30);
  const rail=(x,p)=>{for(let i=0;i<p.length-1;i++)b.rod([x*p[i][2],p[i][1],p[i][0]],[x*p[i+1][2],p[i+1][1],p[i+1][0]],.035,col,{seg:7,k:'metal'})};
  const pr=[[.98,.92,1],[.32,1.42,.82],[-.95,1.45,.82],[-1.68,.98,.98]];rail(.78,pr);rail(-.78,pr);for(const s of[-1,1])b.rod([s*.77,.94,-.32],[s*.65,1.43,-.32],.032,0x24282c,{seg:6});b.rbox(1.34,.06,1.36,0,1.41,-.32,col,{r:.03,k:'metal'});b.rod([-.64,1.42,.32],[.64,1.42,.32],.034,col,{seg:6,k:'metal'});b.rod([-.64,1.44,-.95],[.64,1.44,-.95],.034,col,{seg:6,k:'metal'});
  const gm=M('glass');const pane=(p)=>{const gq=new THREE.BufferGeometry();gq.setAttribute('position',new THREE.Float32BufferAttribute([...p[0],...p[1],...p[2],...p[3]],3));gq.setIndex([0,1,2,0,2,3]);gq.computeVertexNormals();const m=new THREE.Mesh(gq,gm);m.renderOrder=4;g.add(m)};pane([[-.76,.94,.96],[.76,.94,.96],[.63,1.41,.33],[-.63,1.41,.33]]);pane([[.76,.99,-1.66],[-.76,.99,-1.66],[-.63,1.43,-.96],[.63,1.43,-.96]]);for(const s of[-1,1])pane([[s*.775,.95,.9],[s*.76,.97,-1.6],[s*.645,1.42,-.95],[s*.645,1.41,.32]]);
  // 内饰
  b.rbox(1.46,.2,.36,0,.78,.72,0x2b2e33,{r:.06});for(const x of[-.37,.37]){b.rbox(.5,.16,.52,x,.42,-.12,0x4a4640,{r:.06});b.rbox(.48,.6,.14,x,.52,-.42,0x4a4640,{r:.06,rx:-.2});b.rbox(.26,.16,.1,x,1.13,-.53,0x4a4640,{r:.04})}b.rbox(1.3,.16,.45,0,.42,-1.05,0x4a4640,{r:.05});b.rbox(1.3,.52,.13,0,.5,-1.36,0x4a4640,{r:.05,rx:-.25});b.tor(.17,.37,.88,.42,0x1c1e20,{t:.09,a:6,b:20,rx:-.45});b.sph(.05,.37,.88,.43,0x1c1e20,{d:5});
  for(const z of[1.36,-1.32])for(const s of[-1,1]){b.tor(.235,s*.8,.3,z,0x1a1b1d,{t:.27,a:8,b:22,ry:HP});b.cyl(.2,.13,s*.8,.3-.065,z,0xa8aeb2,{rz:HP,seg:16,k:'metal'});for(let i=0;i<5;i++)b.box(.02,.3,.05,s*.87,.15,z,0x6d7276,{rx:i*Math.PI/5})}
  for(const s of[-1,1]){b.rbox(.4,.13,.1,s*.6,.62,2.12,0xf4ead0,{r:.04,ry:s*.22,k:'metal'});b.rbox(.34,.14,.08,s*.64,.76,-2.16,0xb02a22,{r:.03});b.rbox(.1,.12,.18,s*.94,.98,.72,col,{r:.04});b.box(.02,.03,.14,s*.885,.8,-.18,0x9aa0a4)}b.rbox(.9,.14,.05,0,.44,2.18,0x22262a,{r:.02});b.box(.44,.13,.02,0,.42,2.215,0x3f6fae);b.box(.44,.13,.02,0,.55,-2.225,0x3f6fae);
  b.done(g);return {group:g,seat:V(.37,.58,-.12),passenger:V(-.37,.58,-.12),wheel:V(.37,.88,.42),lights:[V(.6,.68,2.2),V(-.6,.68,2.2)],len:4.32,width:W}}
export function makeRollDoor(o={}){const w=o.w||3,h=o.h||2.6,g=new THREE.Group(),b=new B();b.box(.1,h+.05,.12,-w/2-.05,0,0,0x6d7276,{k:'metal'});b.box(.1,h+.05,.12,w/2+.05,0,0,0x6d7276,{k:'metal'});b.rbox(w+.24,.36,.36,0,h,-.05,0x8a9296,{r:.03,sg:1});b.done(g);const sh=.1,n=Math.ceil(h/sh);const sb=new B();sb.rbox(w,.094,.035,0,-.047,0,o.color||0x8e9aa0,{r:.016,k:'metal'});const tmp=new THREE.Group(),sg=sb.done(tmp).metal.geometry;const im=new THREE.InstancedMesh(sg,M('metal'),n+1);im.castShadow=im.receiveShadow=true;im.frustumCulled=false;g.add(im);const bar=new THREE.Group(),bb=new B();bb.rbox(w,.09,.06,0,0,.01,0x50585d,{r:.015});bb.rbox(.3,.03,.05,0,.03,.055,0x2c3034,{r:.01});bb.done(bar);g.add(bar);
  const set=k=>{const y0=clamp(k)*(h-.12);bar.position.y=y0;for(let i=0;i<=n;i++){const y=y0+.09+sh*(i+.5);const s=y<h+.12?1:0;_m.compose(_v.set(0,Math.min(y,h+.1),0),_q.identity(),_s.set(s||1e-4,s||1e-4,s||1e-4));im.setMatrixAt(i,_m)}im.instanceMatrix.needsUpdate=true};set(0);return {group:g,set,bar,w,h}}
export function makeTrack(o={}){const T=T_(o.time||'morning'),b=new B(),g=new THREE.Group(),len=o.len||110,R=rng(12);const lw=1.22,n=6,W=lw*n;for(let z=-30;z<len;z+=14){b.quad('std',W+.4,14,0,-7,z+7,0x9c4a38,undefined,{rx:-HP,pt:12});b.quad('std',60,14,-W/2-30.2,-7,z+7,0x6c7f4e,undefined,{rx:-HP,pt:12});b.quad('std',30,14,W/2+15.2,-7,z+7,0x8d8880,undefined,{rx:-HP,pt:2})}
  for(let i=0;i<=n;i++)b.box(.055,.006,len+30,-W/2+i*lw,.003,len/2-15,0xe9e4d8,{skip:'3'});b.box(W,.007,.07,0,.004,6,0xe9e4d8,{skip:'3'});b.box(.08,.06,len+30,-W/2-.1,0,len/2-15,0xd8d4c8);
  for(let z=-26;z<len;z+=3){const x=W/2+4;b.cyl(.03,2.6,x,0,z,0x4f7a62,{seg:6})}for(const y of[.1,1.3,2.55])b.box(.035,.035,len+26,W/2+4,y,len/2-14,0x4f7a62);for(let z=-26;z<len;z+=.5)b.box(.012,2.5,.012,W/2+4,.05,z,0x6a8a78,{skip:'23'});
  for(let i=0;i<5;i++){b.box(.7,.42*(i+1),44,W/2+7+i*.7,0,26,i%2?0x9a958a:0xaaa599,{pt:5});b.box(.35,.05,43,W/2+6.95+i*.7,.42*(i+1),26,[0x3f7aa8,0xd9a83a][i%2])}for(let z=6;z<50;z+=8)b.cyl(.09,5.4,W/2+10.3,0,z,0xb8b8b2,{seg:8});b.box(5,.14,46,W/2+8.8,5.3,26,0x4f86a8,{rz:-.08});
  for(let z=-24,i=0;z<len;z+=7.5,i++)tree(b,W/2+(z>2&&z<50?14:7),z,R,{h:5.4,s:1.3,n:9});for(let z=-24;z<len+20;z+=9)tree(b,-W/2-46,z,R,{h:6,s:1.6,n:9});
  b.push(-W/2-16,0,24,0);for(const q of[-3.6,3.6])b.cyl(.06,2.44,q,0,0,0xf0ece0,{seg:8});b.rod([-3.6,2.44,0],[3.6,2.44,0],.06,0xf0ece0);for(let i=0;i<12;i++)b.rod([-3.6+i*.654,2.44,0],[-3.6+i*.654,0,1.6],.008,0xd8d8d0,{seg:3});b.pop();
  b.push(-W/2-54,0,20,HP);campusBld(b,46,5,R,T,0xc2b7a2);b.pop();b.push(-W/2-54,0,78,HP);campusBld(b,40,4,R,T,0x9a4a38);b.pop();b.push(W/2+20,0,74,-HP);campusBld(b,36,5,R,T,0x9a4a38);b.pop();for(const z of[-10,60]){b.cyl(.16,13,W/2+5.4,0,z,0x8a9298,{seg:8,top:.7});b.box(2.4,1.3,.25,W/2+5.4,12.8,z,0x5a6268);for(let i=0;i<8;i++)b.sph(.16,W/2+4.6+(i%4)*.55,13.1+Math.floor(i/4)*.6,z+.15,0xfff4e0,{k:'glow',d:5,mul:T.lamp>.3?3:1})}
  farTowers(b,len+40,260,31,T,{rows:4});farTowers(b,-70,260,33,T,{rows:3});b.quad('std',300,120,0,-60-.03,len/2,0x6a7a50,undefined,{rx:-HP,pt:12});b.done(g);return {group:g,laneW:lw,lanes:n,width:W}}
