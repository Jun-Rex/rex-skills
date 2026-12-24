import * as THREE from 'three';
export const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
export const lerp=(a,b,k)=>a+(b-a)*k;
export const smooth=k=>{k=clamp(k);return k*k*(3-2*k)};
export const seg=(b,b0,b1)=>clamp((b-b0)/(b1-b0));            // 线性 0..1
export const ss=(b,b0,b1)=>smooth(seg(b,b0,b1));              // 缓入缓出 0..1
export const outCubic=k=>{k=clamp(k);return 1-Math.pow(1-k,3)};
export const inCubic=k=>{k=clamp(k);return k*k*k};
export const outBack=(k,s=1.7)=>{k=clamp(k);return 1+(s+1)*Math.pow(k-1,3)+s*Math.pow(k-1,2)};
export const pulse=(b,at,w)=>Math.max(0,1-Math.abs(b-at)/w);
// 关键帧轨：kf(b,[[0,1],[2,5],...]) 数字或数组，段间 smooth
export function kf(b,keys,ease=smooth){ if(b<=keys[0][0])return keys[0][1]; for(let i=1;i<keys.length;i++){ if(b<=keys[i][0]){const k=ease((b-keys[i-1][0])/(keys[i][0]-keys[i-1][0]));const p=keys[i-1][1],q=keys[i][1];return Array.isArray(p)?p.map((v,j)=>lerp(v,q[j],k)):lerp(p,q,k);} } return keys[keys.length-1][1]; }
export function rng(seed){let a=(seed>>>0)||1;return()=>{a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
export const hash=(i,s=0)=>rng((i*374761393+s*668265263)|0)();
export const noise1=(x,s=0)=>{const i=Math.floor(x),f=x-i;return lerp(hash(i,s),hash(i+1,s),smooth(f))*2-1};
export const V=(x,y,z)=>new THREE.Vector3(x,y,z);
const _mc=new Map();
export function mat(color,o={}){const k=color+JSON.stringify(o);if(!_mc.has(k))_mc.set(k,new THREE.MeshStandardMaterial({color,roughness:.72,metalness:0,...o}));return _mc.get(k)} // 共享材质，别改它；要单独改就 .clone()
export function mesh(geo,m,x=0,y=0,z=0,cast=true){const o=new THREE.Mesh(geo,m);o.position.set(x,y,z);o.castShadow=cast;o.receiveShadow=true;return o}
export function canvasTex(w,h,draw){ // 只在浏览器里有效；node 里返回空贴图
  if(typeof document==='undefined')return new THREE.Texture(); const c=document.createElement('canvas');c.width=w;c.height=h;const g=c.getContext('2d');draw(g,w,h);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=4;return t}
export const FONT='"Noto Sans SC"', KIDFONT='"ZCOOL KuaiLe"';
// 机位：cam(camera, [x,y,z], [tx,ty,tz], fov, roll)
export function cam(c,p,t,fov=35,roll=0){c.fov=fov;c.position.set(...p);c.up.set(0,1,0);c.lookAt(...t);if(roll)c.rotateZ(roll);c.updateProjectionMatrix();c.updateMatrixWorld()}
// 手持呼吸：给机位加很小的晃动 handheld(camera,t,幅度米)
export function handheld(c,t,a=.012,s=0){c.position.x+=noise1(t*.9,s+1)*a;c.position.y+=noise1(t*1.1,s+2)*a*.8;c.rotation.z+=noise1(t*.7,s+3)*a*.25;c.rotation.x+=noise1(t*.8,s+4)*a*.2;c.updateMatrixWorld()}
