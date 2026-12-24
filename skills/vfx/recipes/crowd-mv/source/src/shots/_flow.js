// 接管 makeCrowd 每个人的位置：先 set(i,x,z,ry) 再 crowd.update(b,{advance:0})，最后 turn() 补上转身。步子动画仍由它算
import * as THREE from 'three';
export function crowdDriver(crowd){const P=crowd.people;let pts=null;crowd.group.traverse(o=>{if(o.isPoints)pts=o});
  return{pts,set(i,x,z,ry,y=0){const p=P[i];p.x=x;p.z=z;p.ry=ry;p.y=y},turn(){for(const Q of crowd.lods){const E=Q.im.instanceMatrix.array;for(let i=0;i<Q.L.length;i++){const p=Q.L[i],m=i*16,c=Math.cos(p.ry)*p.s,s=Math.sin(p.ry)*p.s;E[m]=c;E[m+2]=-s;E[m+8]=s;E[m+10]=c;E[m+13]=p.y}Q.im.instanceMatrix.needsUpdate=true}}}}
