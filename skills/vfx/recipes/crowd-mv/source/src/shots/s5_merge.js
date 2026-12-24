// 五条街的人流像五条发光的河，汇进一条迎着日出的大路。b0~4 高处俯拍往前压，b4~8 贴着汇合口跟人流抬头看见太阳
import * as THREE from 'three';
import {rng,cam,lerp,ss,smooth,clamp,noise1,kf} from '../util.js';
import {addLights} from '../look.js';
import {makeCrowd} from '../crowd.js';
import {boxCity,road,props,goldSky,skylineRing,glowCloud,drawH} from './_avenue.js';
import {crowdDriver} from './_flow.js';
const D=Math.PI/180, ANG=[-56,-28,0,28,56].map(a=>a*D), R=38, Z2=36, HW=7, AW=42, SUN=[.03,.1,1], NP=900;
const LANE=k=>(k-2)*7;
// 人流的路：q<0 在自己街上往路口跑，0~LC 拐进来，之后沿大路往太阳跑
const paths=ANG.map((a,k)=>{const d=[Math.sin(a),-Math.cos(a)],P0=[d[0]*R,d[1]*R],P3=[LANE(k),Z2],P1=[d[0]*R*.38,d[1]*R*.38],P2=[LANE(k),2],pts=[];let L=0,px=P0[0],pz=P0[1];
  for(let i=0;i<=40;i++){const t=i/40,u=1-t,x=u*u*u*P0[0]+3*u*u*t*P1[0]+3*u*t*t*P2[0]+t*t*t*P3[0],z=u*u*u*P0[1]+3*u*u*t*P1[1]+3*u*t*t*P2[1]+t*t*t*P3[1];L+=Math.hypot(x-px,z-pz);px=x;pz=z;pts.push([L,x,z])}return{d,pts,L}});
function at(k,q,lat){const p=paths[k];let x,z,tx,tz;if(q<=0){x=p.d[0]*(R-q);z=p.d[1]*(R-q);tx=-p.d[0];tz=-p.d[1]}else if(q>=p.L){x=LANE(k);z=Z2+q-p.L;tx=0;tz=1}
  else{let i=1;while(p.pts[i][0]<q)i++;const a=p.pts[i-1],b=p.pts[i],f=(q-a[0])/(b[0]-a[0]);x=lerp(a[1],b[1],f);z=lerp(a[2],b[2],f);const l=Math.hypot(b[1]-a[1],b[2]-a[2]);tx=(b[1]-a[1])/l;tz=(b[2]-a[2])/l}
  return[x+tz*lat,z-tx*lat,Math.atan2(tx,tz)]}
export const shots={s5_merge:{ mb:b=>b<4?3:2,
  cues:[{b:0,what:'高处看五条街的人流像五条光河',sfx:'whoosh',cut:true},{b:2,what:'五条河的头冲进路口汇到一起',sfx:'impact'},{b:4,what:'切低，跟着人流冲上大路',sfx:'whoosh',cut:true},{b:6,what:'抬头，太阳正对着大路',sfx:'sparkle'}],
  async build(ctx){const S=ctx.scene;ctx.camera.near=1;ctx.camera.far=1400;
    const L=addLights(S,'sunrise',{target:[0,0,10],size:170,dir:[.05,.36,1],key:1.1,hemi:1});L.hemi.color.set(0xf0d2b8);L.hemi.groundColor.set(0x8c6a56);L.hemi.intensity=2.1;L.key.shadow.mapSize.set(4096,4096);L.key.shadow.radius=2;S.fog.color.set(0xffbd80);S.fog.near=150;S.fog.far=760;
    const sky=goldSky(S,{sun:SUN,r:.052});S.fog.color.setRGB(.95,.5,.22);
    const g=new THREE.Mesh(new THREE.PlaneGeometry(1600,1600,32,32).rotateX(-Math.PI/2),new THREE.MeshStandardMaterial({color:0x8a857d,roughness:.95}));g.position.y=-.03;g.receiveShadow=true;S.add(g);
    // 路口广场和路
    const pz=new THREE.Mesh(new THREE.CircleGeometry(R+7,64).rotateX(-Math.PI/2),new THREE.MeshStandardMaterial({color:0x5a575b,roughness:.78}));pz.position.y=.24;pz.receiveShadow=true;S.add(pz);
    ANG.forEach((a,k)=>road(S,[Math.sin(a)*400,-Math.cos(a)*400],[Math.sin(a)*(R+3),-Math.cos(a)*(R+3)],HW*2,{lanes:4,walk:3.4,y:.01*k}));
    road(S,[0,R-6],[0,900],AW,{lanes:8,walk:6,y:.03});
    // 斑马线
    const zb=new THREE.MeshStandardMaterial({color:0xf0e8da,roughness:.7}),zi=new THREE.InstancedMesh(new THREE.PlaneGeometry(.55,4).rotateX(-Math.PI/2),zb,5*12+36),m=new THREE.Matrix4();let n=0;
    ANG.forEach(a=>{const r0=R+9;for(let i=0;i<12;i++){const l=(i-5.5)*1.15;m.makeRotationY(-a+Math.PI);m.setPosition(Math.sin(a)*r0+Math.cos(a)*l,.13,-Math.cos(a)*r0+Math.sin(a)*l);zi.setMatrixAt(n++,m)}});for(let i=0;i<36;i++){m.makeTranslation((i-17.5)*1.12,.1,R+12);zi.setMatrixAt(n++,m)}zi.receiveShadow=true;zi.frustumCulled=false;S.add(zi);
    // 楼：先贴着每条街排两排，再填空地
    const r=rng(51),list=[],sd=(x,z)=>{let m=1e9;ANG.forEach(a=>{const dx=Math.sin(a),dz=-Math.cos(a),t=x*dx+z*dz;if(t>0)m=Math.min(m,Math.abs(x*dz-z*dx)-HW)});if(z>0)m=Math.min(m,Math.abs(x)-AW/2-2);return Math.min(m,Math.hypot(x,z)-R-7)};
    const corners=(b)=>{const c=Math.cos(b.ry),s=Math.sin(b.ry),o=[];for(const u of[-.5,0,.5])for(const v of[-.5,0,.5]){const a=u*b.w,e=v*b.d;o.push([b.x+a*c+e*s,b.z-a*s+e*c])}return o};
    const put=(b,gap=4)=>{const cs=corners(b);if(cs.some(([x,z])=>sd(x,z)<gap))return;const rr=Math.hypot(b.w,b.d)/2;for(const q of list){const dx=q.x-b.x,dz=q.z-b.z;if(dx*dx+dz*dz<(rr+q.rr)**2){// 细查：用角点互相包含
        const inside=(p,o)=>{const c=Math.cos(o.ry),s=Math.sin(o.ry),x=p[0]-o.x,z=p[1]-o.z,a=x*c-z*s,e=x*s+z*c;return Math.abs(a)<o.w/2+1&&Math.abs(e)<o.d/2+1};if(cs.some(p=>inside(p,q))||corners(q).some(p=>inside(p,b)))return}}b.rr=rr;list.push(b)};
    ANG.forEach((a,k)=>{for(const sgn of[-1,1]){let s=R+12;while(s<330){const w=16+r()*20,d=11+r()*5,off=HW+4.6+d/2,st=[1,0,0,2,0][k],h=s<95?(st===1?16+r()*12:12+r()*8):s<180?(st===1?22+r()*26:15+r()*12):18+r()*34;const c=s+w/2;put({x:Math.sin(a)*c+Math.cos(a)*off*sgn,z:-Math.cos(a)*c+Math.sin(a)*off*sgn,ry:-a+(sgn>0?-Math.PI/2:Math.PI/2),w,d,h,s:r()<.75?st:0});s+=w+2+r()*5}}});
    for(const sgn of[-1,1]){let z=R+16;while(z<620){const w=20+r()*22,d=14+r()*8,h=z<150?24+r()*30:30+r()*60;put({x:sgn*(AW/2+7.5+d/2),z:z+w/2,ry:sgn>0?-Math.PI/2:Math.PI/2,w,d,h,s:r()<.6?1:2});z+=w+3+r()*6}}
    for(let i=0;i<2600;i++){const x=(r()-.5)*700,z=-330+r()*900,ns=Math.hypot(x,z+40);let a0=0,bm=9;if(z<0)ANG.forEach(a=>{const e=Math.abs(Math.atan2(x,-z)-a);if(e<bm){bm=e;a0=a}});put({x,z,ry:z<0?-a0+Math.PI/2:(r()<.5?0:Math.PI/2),w:18+r()*22,d:11+r()*6,h:(ns<140?12+r()*9:18+r()*(z>100?60:26)),s:r()<.62?0:(r()<.5?1:2),noshop:true},5)}
    boxCity(S,list,{seed:7,lit:.12,ei:1});
    // 树、灯、车、单车
    const tr=[],lp=[],bk=[],cr=[];ANG.forEach((a,k)=>{for(const g of[-1,1])for(let s=R+13;s<300;s+=8.5){const o=g*(HW+1.5),x=Math.sin(a)*s+Math.cos(a)*o,z=-Math.cos(a)*s+Math.sin(a)*o;if(sd(x,z)<0.4||Math.hypot(x,z)<R+9)continue;const h=r();if(h<.55)tr.push([x,z]);else if(h<.72)lp.push([x,z,-a+(g>0?Math.PI:0)]);else if(h<.86){for(let i=0;i<7;i++)bk.push([x-Math.sin(a)*i*.62+Math.cos(a)*g*1,z+Math.cos(a)*i*.62+Math.sin(a)*g*1,-a+Math.PI/2+.25])}else tr.push([x,z])}});
    for(const g of[-1,1])for(let z=R+14;z<420;z+=9){(z/9|0)%4===0?lp.push([g*(AW/2+1.2),z,g>0?Math.PI:0]):tr.push([g*(AW/2+3),z]);if(r()<.35&&z<200)for(let i=0;i<8;i++)bk.push([g*(AW/2+4.6),z+i*.62,Math.PI/2+.2])}
    for(let i=0;i<26;i++){const a=i*2.4;const x=Math.cos(a)*(R+4.5),z=Math.sin(a)*(R+4.5);if(sd(x,z)>-9&&z<R-10&&ANG.every(t=>Math.abs(Math.atan2(x,-z)-t)>.23))tr.push([x,z])}
    for(let i=0;i<900;i++){const x=(r()-.5)*420,z=-300+r()*330;if(sd(x,z)<7)continue;let ok=true;for(const q of list){const c=Math.cos(q.ry),s=Math.sin(q.ry),dx=x-q.x,dz=z-q.z;if(Math.abs(dx*c-dz*s)<q.w/2+1.6&&Math.abs(dx*s+dz*c)<q.d/2+1.6){ok=false;break}}if(ok){if(r()<.75)tr.push([x,z]);else cr.push([x,z,r()*6])}}
    props(S,{trees:tr,lamps:lp,bikes:bk,cars:cr,seed:12,treeD:1});
    skylineRing(S,{at:.06,spread:1.5,dist:700,h:[30,120],seed:5});
    // 人
    const N=NP*5,rr=rng(909),pp=[];for(let i=0;i<N;i++){const k=i%5,j=(i/5|0)/NP,u=Math.pow(rr(),.9);pp.push({k,q:-u*215+(rr()-.5)*9,lat:(rr()+rr()+rr()-1.5)/1.5*(HW-.6),v:.86+rr()*.28,s:.92+rr()*.2,w:rr()*6.28})}
    const crowd=makeCrowd({n:N,seed:31,place:(i)=>{const a=at(pp[i].k,pp[i].q,pp[i].lat);return{x:a[0],z:a[1],ry:a[2],scale:pp[i].s}},stepLen:1.2,glow:1,detail:2});S.add(crowd.group);const drive=crowdDriver(crowd);drive.pts.visible=false;
    const glow=glowCloud(S,N,{size:1.5,min:3.2,k:1.25,bias:1.2,color:0xffa83c});
    L.look.warm=.92;L.look.bloom=.62;L.look.bloomTh=.95;L.look.exposure=1.2;L.look.aoR=2.2;L.look.vig=.3;
    return{look:L.look,L,sky,crowd,drive,pp,glow,N}},
  update(st,b,ctx){const c=ctx.camera,H=drawH(),A=b<4,off=A?19+b*9.5:139+(b-4)*2;
    for(let i=0;i<st.N;i++){const p=st.pp[i],q=p.q+off*p.v,wd=clamp(q/60,0,1),a=at(p.k,q,p.lat*(1+.3*wd)+Math.sin(p.w+b*.35)*.25);st.drive.set(i,a[0],a[1],a[2],q>-7&&q<58?.24:.05);st.glow.set(i,a[0]+Math.sin(a[2])*.1,(A?1.5:1.1)*p.s+.05*Math.sin((b*.5+p.w)*6.283),a[1]+Math.cos(a[2])*.1,.75+.25*Math.sin(p.w*9))}
    st.crowd.update(A?b:b*1.4,{advance:0,glow:1,warm:1});st.drive.turn();st.glow.done(H);
    if(A){const k=b/4,e=lerp(k,smooth(k),.4);cam(c,[lerp(-16,6,e),lerp(128,84,e),lerp(-158,-112,e)],[lerp(4,0,e),0,lerp(-52,-8,e)],44,lerp(-.05,.02,e));st.glow.u.size.value=2.9}
    else{const k=(b-4)/4,e=lerp(k,smooth(k),.5),up=ss(b,4.6,7.4);cam(c,[lerp(-15,-3,e),lerp(18,14,e),lerp(-34,16,e)],[lerp(4,3,e),lerp(-2,11,up),lerp(26,130,e)],lerp(48,42,e),lerp(.05,0,e));st.glow.u.size.value=1.05}
    c.near=A?8:1.5;c.far=1400;c.updateProjectionMatrix();st.look.ao=A?0:.8}
}};
