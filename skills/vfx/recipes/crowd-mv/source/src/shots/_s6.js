// 第六段共用的小零件
import * as THREE from 'three'; import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {mat,mesh,rng,clamp,lerp} from '../util.js';
export const rb=(w,h,d,r,m,x=0,y=0,z=0,cast=true)=>mesh(new RoundedBoxGeometry(w,h,d,3,Math.min(r,w/2.01,h/2.01,d/2.01)),typeof m==='number'?mat(m):m,x,y,z,cast);
export const cyl=(r0,r1,h,m,x=0,y=0,z=0,n=20)=>mesh(new THREE.CylinderGeometry(r0,r1,h,n),typeof m==='number'?mat(m):m,x,y,z);
export const ball=(r,m,x=0,y=0,z=0,s=[1,1,1])=>{const o=mesh(new THREE.SphereGeometry(r,20,14),typeof m==='number'?mat(m):m,x,y,z);o.scale.set(...s);return o};
export const G=(...a)=>{const g=new THREE.Group();a.forEach(o=>o&&g.add(o));return g};
// 小盆栽
export function plant(seed=1,s=1,pot=0xe9e2d6){const r=rng(seed),g=G(cyl(.05,.038,.085,pot,0,.042,0));for(let i=0;i<9;i++){const a=i/9*6.28+r()*.5,t=.35+r()*.5,l=ball(.034,i%2?0x6f9a5a:0x86ad62,Math.sin(a)*.05*t*1.6,.11+r()*.07,Math.cos(a)*.05*t*1.6,[.55,1.5,.3]);l.rotation.set(Math.cos(a)*t,a,-Math.sin(a)*t);g.add(l)}g.scale.setScalar(s);return g}
export function monitor(on=0xcfe0ee,w=.52){const h=w*.6;const g=G(rb(w,h,.03,.012,0x2b2e34,0,.13+h/2,0),rb(.04,.14,.03,.01,0x55585f,0,.08,-.02),rb(.2,.012,.14,.005,0x55585f,0,.006,-.02));const s=mesh(new THREE.PlaneGeometry(w-.03,h-.03),new THREE.MeshStandardMaterial({color:0x111111,emissive:on,emissiveIntensity:.55,roughness:.4}),0,.13+h/2,.0165,false);g.add(s);return g}
export function mug(c=0xd9734f){const h=mesh(new THREE.TorusGeometry(.026,.007,8,16),mat(c),.044,.045,0);return G(cyl(.04,.036,.09,c,0,.045,0),cyl(.034,.034,.004,0x4a2f20,0,.088,0),h)}
export const at=(o,x,y,z,ry=0)=>{o.position.set(x,y,z);o.rotation.y=ry;return o};
