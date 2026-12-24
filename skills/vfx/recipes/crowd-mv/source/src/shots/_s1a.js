// s1 前三镜共用：发光小片、窗里的人影、书堆、坐姿求解
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {mat,mesh,canvasTex,rng,clamp,lerp} from '../util.js';

let _gt=null;
function glowTex(){return _gt||(_gt=canvasTex(128,128,(g,w,h)=>{const r=g.createRadialGradient(w/2,h/2,0,w/2,h/2,w/2);r.addColorStop(0,'rgba(255,255,255,1)');r.addColorStop(.12,'rgba(255,255,255,.62)');r.addColorStop(.35,'rgba(255,255,255,.18)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,w,h)}))}
export function halo(color=0xffb45a,size=1){const m=new THREE.SpriteMaterial({map:glowTex(),color,transparent:true,blending:THREE.AdditiveBlending,depthWrite:false,fog:false});const s=new THREE.Sprite(m);s.scale.set(size,size,1);s.userData.c=new THREE.Color(color);s.setV=v=>{m.color.copy(s.userData.c).multiplyScalar(v)};return s}

// 一本书：封面 + 书页，躺平，书脊朝 +Z 可见
const COV=[0x7d3b36,0x2f4d63,0x5a6b4a,0xb08a4a,0x3d3a52,0x8a8f96,0x35565a,0xa35f3c,0xd2cbb8,0x4a4f5c,0x6d2f45,0xc2b27a];
export function stack(n,seed,{w=.26,d=.19,lean=.02,h0=.03,h1=.055}={}){
  const g=new THREE.Group(),r=rng(seed);let y=0;const page=mat(0xd9d2c0,{roughness:.95});
  for(let i=0;i<n;i++){const t=lerp(h0,h1,r()),bw=w*lerp(.82,1.06,r()),bd=d*lerp(.85,1.06,r());const b=new THREE.Group();const c=mat(COV[Math.floor(r()*COV.length)],{roughness:.6});
    const cv=new RoundedBoxGeometry(bw,.005,bd,1,.002);const top=mesh(cv,c,0,t-.0025,0),bot=mesh(cv,c,0,.0025,0);
    const flip=r()<.7?1:-1;const sp=mesh(new RoundedBoxGeometry(bw,t,.008,2,.003),c,0,t/2,flip*(bd/2-.003));const pg=mesh(new THREE.BoxGeometry(bw*.96,t-.01,bd*.95),page,0,t/2,-flip*.003);
    b.add(top,bot,sp,pg);
    if(flip>0){const lb=mesh(new THREE.PlaneGeometry(bw*.34,t*.46),mat(0xe8dfc6,{roughness:.8}),(r()-.5)*bw*.3,t/2,bd/2+.0016,false);b.add(lb)}
    b.position.set((r()-.5)*lean,y,(r()-.5)*lean);b.rotation.y=(r()-.5)*.28;y+=t;g.add(b)}
  g.userData.h=y;return g}

// 单调函数求根：找 k 使 f(k)=0（f 随 k 递减）
export function solve(f,a=0,b=1.6,n=22){for(let i=0;i<n;i++){const m=(a+b)/2;if(f(m)>0)a=m;else b=m}return(a+b)/2}
export const mixv=(a,b,k)=>a.map((v,i)=>lerp(v,b[i],k));
