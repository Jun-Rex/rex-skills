// 人海：b0~4 五个人并排冲在最前（正面低机位），b4~8 侧面长焦，太阳在身后，b8 起升起来，几千人的光铺到天边（可一直延到 b=22）
import * as THREE from 'three';
import {rng,cam,handheld,lerp,ss,smooth,clamp,noise1,kf,outCubic,pulse} from '../util.js';
import {addLights} from '../look.js';
import {makeHero} from '../chars.js';
import {run,lookAt} from '../motion.js';
import {makeCrowd} from '../crowd.js';
import {boxCity,road,props,goldSky,skylineRing,glowCloud,drawH} from './_avenue.js';
import {crowdDriver} from './_flow.js';
// 行道树的树冠外面插一层斜叶片，近看才像树，不像硬块
function leafy(g){const r=rng(61),p=g.attributes.position,n=g.attributes.normal,c=g.attributes.color,P=[],N=[],C=[];for(let i=0;i<p.count;i++){P.push(p.getX(i),p.getY(i),p.getZ(i));N.push(n.getX(i),n.getY(i),n.getZ(i));C.push(c.getX(i)*.72,c.getY(i)*.72,c.getZ(i)*.72)}
  const U=new THREE.Vector3(),A=new THREE.Vector3(),B=new THREE.Vector3(),q=new THREE.Quaternion();for(let k=0;k<2600;k++){const i=Math.floor(r()*p.count);U.set(n.getX(i),n.getY(i),n.getZ(i)).normalize();A.set(r()-.5,r()-.5,r()-.5).cross(U).normalize();B.crossVectors(U,A).applyQuaternion(q.setFromAxisAngle(A,(r()-.35)*1.1));const s=.09+r()*.07,l=s*1.6,o=r()*.10,m=.82+r()*.42;
    const v=[[0,-l],[s,0],[0,l],[-s,0]].map(([e,f])=>[p.getX(i)+U.x*o+A.x*e+B.x*f,p.getY(i)+U.y*o+A.y*e+B.y*f,p.getZ(i)+U.z*o+A.z*e+B.z*f]);for(const j of[0,1,2,0,2,3]){P.push(...v[j]);N.push(U.x,U.y,U.z);C.push(c.getX(i)*m,c.getY(i)*m,c.getZ(i)*m)}}
  const h=new THREE.BufferGeometry();h.setAttribute('position',new THREE.Float32BufferAttribute(P,3));h.setAttribute('normal',new THREE.Float32BufferAttribute(N,3));h.setAttribute('color',new THREE.Float32BufferAttribute(C,3));return h}
const SL=1.18, AW=42, SUN=[.03,.105,1], SUNB=[1,.07,.165];
// 五个人的站位（x 从他们右手到左手），谁和谁挨着是有讲究的：孩子挨着爸爸，女生在中间
// [名字, x, z, 侧面机位时的 x, z]（侧面要前后错开，五个侧影都看得见）
const LINE=[['dad',-1.95,-.3,-1.9,.85],['kid',-.98,.42,-1.2,2.0],['girl',0,.0,.1,-.2],['student',1.02,-.4,1.5,-2.35],['aunt',2.0,.15,.7,-1.3]];
export const shots={s5_sea:{ mb:b=>b<4?4:b<11?6:2,
  cues:[{b:0,what:'五个人并排冲在最前面，脸被日出照亮',sfx:'impact',cut:true},...[1,2,3].map(b=>({b,what:'五个人的脚步',sfx:'step'})),{b:2,what:'爸爸低头看孩子，孩子抬头看爸爸',sfx:'none'},{b:4,what:'切侧面长焦，太阳压在身后',sfx:'whoosh',cut:true},...[5,6,7].map(b=>({b,what:'五个人的脚步',sfx:'step'})),{b:8,what:'镜头从人群里升起来，看见整片光海',sfx:'riser',cut:true},{b:10,what:'光海铺到天边',sfx:'sparkle'}],
  async build(ctx){const S=ctx.scene;ctx.camera.far=1400;
    const L=addLights(S,'sunrise',{target:[0,0,0],size:15,dir:[.35,.42,1],key:1});S.fog.color.set(0xffc080);S.fog.near=45;S.fog.far=430;
    const fill=new THREE.DirectionalLight(0xffd9b0,.6);S.add(fill,fill.target);
    const skyA=goldSky(S,{sun:SUN,r:.062,mid:[.98,.57,.28],hi:[.6,.46,.48]}),skyB=goldSky(S,{sun:SUNB,r:.05,halo:.55,k:.85,disc:[3.4,2.2,.85]});S.fog.color.setRGB(.98,.55,.25);L.hemi.color.set(0xe6e2ea);L.hemi.groundColor.set(0xa5866c);
    const g=new THREE.Mesh(new THREE.PlaneGeometry(2400,2400,48,48).rotateX(-Math.PI/2),new THREE.MeshStandardMaterial({color:0x857a70,roughness:.95}));g.position.y=-.04;g.receiveShadow=true;S.add(g);
    road(S,[0,-420],[0,900],AW,{lanes:8,walk:7});
    const r=rng(77),city=new THREE.Group(),near=[],gapB=[];S.add(city);
    for(const sg of[-1,1]){let z=-400;while(z<640){const w=20+r()*22,d=14+r()*8,fz=clamp((z-60)/160),h=z<-60?24+r()*46:lerp(17+r()*26,12+r()*12,fz);near.push({x:sg*(AW/2+9+d/2+(r()<.3?3:0)+fz*14),z:z+w/2,ry:sg>0?-Math.PI/2:Math.PI/2,w,d,h,s:h<30||Math.abs(z)<80?(r()<.6?0:2):(r()<.55?1:2)});z+=w+3+r()*7}
      for(let i=0;i<70;i++){const zz=-380+i*15+r()*8;near.push({x:sg*(AW/2+46+r()*150),z:zz,ry:r()<.5?0:Math.PI/2,w:18+r()*16,d:12+r()*7,h:zz>60?14+r()*26:24+r()*60,s:r()<.4?0:(r()<.5?1:2),noshop:true})}}
    const main=boxCity(S,near,{seed:9,lit:.16,ei:.6});
    // 侧面机位专用的背景：路对面让出缺口看见太阳，楼退到后面
    const bl=[];for(let z=-190;z<240;){const w=20+r()*20;if(z+w>-9&&z<74){z=74;continue}bl.push({x:AW/2+16+r()*6,z:z+w/2,ry:-Math.PI/2,w,d:15,h:14+r()*14,s:r()<.7?0:1});z+=w+4}for(let i=0;i<70;i++){const x=80+r()*190,z=-190+i*7;if(Math.abs(z-20)<22+x*.18)continue;bl.push({x,z,ry:-Math.PI/2,w:18+r()*14,d:15,h:14+r()*30,s:r()<.6?0:1,noshop:true})}
    const back=boxCity(S,bl,{seed:19,lit:.16,ei:.6});
    const tr=[],lp=[],bk=[],cr=[];for(const s of[-1,1])for(let z=-300;z<430;z+=8.5){const q=Math.round(z/8.5)%4===0;q?lp.push([s*(AW/2+1.1),z,s>0?Math.PI:0]):(s>0&&z>6&&z<20)||tr.push([s*(AW/2+2.6),z+r()]);if(r()<.4&&Math.abs(z)<140)for(let i=0;i<8;i++)bk.push([s*(AW/2+5),z+i*.6,Math.PI/2+.2])}
    props(S,{trees:tr,lamps:lp,bikes:bk,seed:4});
    S.traverse(o=>{if(o.isInstancedMesh&&o.material.vertexColors&&o.material.roughness===.95)o.geometry=leafy(o.geometry)});
    const line=skylineRing(S,{at:.03,spread:1.7,dist:560,h:[24,130],seed:8,gap:.075}),lineB=skylineRing(S,{at:Math.PI/2-.15,spread:1.2,dist:420,h:[9,46],seed:18,gap:.05});
    // 五个主角
    const H=LINE.map(([n,x,z,xb,zb],i)=>{const c=makeHero(n,{light:false});c.p=[[x,z],[xb,zb],[x,z]];c.i=i;S.add(c.root);c.setGlow(1);c.bag&&c.bag(true);return c});
    const chest=new THREE.PointLight(0xffb45a,3,5,1.8);S.add(chest);
    // 近处的人（跟在五个人后面，楔形）
    const rn=rng(5),NA=760,crowdA=makeCrowd({n:NA,seed:4,near:[0,3],place:(i)=>{const f=i/NA,z=-2.1-Math.pow(f,1.35)*92,w=Math.min(18.5,5+f*60);for(let k=0;k<6;k++){const x=(rn()*2-1)*w,zz=z-Math.abs(x)*.16-rn()*1.2;if(zz<-2)return{x,z:zz,speed:.97+rn()*.07}}return null},stepLen:SL,glow:1,spread:.02});S.add(crowdA.group);
    const crowdB=makeCrowd({n:420,seed:14,near:[-6,0],place:(i)=>{const x=4.3+Math.pow(rn(),1.25)*15,z=1.5-Math.pow(rn(),.8)*44-(x-4)*.1;return{x,z,speed:.97+rn()*.06}},stepLen:SL,glow:1,spread:.02});S.add(crowdB.group);
    // 人海：镜头从中间升起，前后都是人
    const NS=4300,ps=[];const rs=rng(616);const sea=makeCrowd({n:NS,seed:24,near:[0,2],place:()=>{for(let k=0;k<9;k++){const u=rs(),z=-26+Math.pow(u,1.18)*372,x=(rs()*2-1)*19.6;const dz=z,cl=Math.abs(x)<4.3&&dz>-4.5&&dz<1.6;if(cl||(Math.abs(x)<1.7&&dz>-6.6&&dz<0))continue;ps.push(rs());return{x,z,speed:.975+rs()*.05}}return null},stepLen:SL,glow:.9,spread:.02});S.add(sea.group);
    const dr=crowdDriver(sea);dr.pts.visible=false;const glow=glowCloud(S,sea.count+5,{size:.62,min:5,k:1.75,bias:.75,color:0xffa63c});
    // 浮起来的光尘（升镜头时从人群里飘上去）
    const ND=260,dust=glowCloud(S,ND,{size:.2,min:2.6,k:1.5,bias:0,color:0xffc56a});const dp=[...Array(ND)].map(()=>[(rs()*2-1)*19,rs(),rs()*150-6,rs()*6.28,.5+rs()]);
    L.look.warm=1;L.look.bloom=.55;L.look.bloomTh=1;L.look.exposure=1;L.look.vig=.28;L.look.sat=1.06;
    return{look:L.look,L,fill,skyA,skyB,main,back,line,lineB,H,chest,crowdA,crowdB,sea,glow,dust,dp,ps}},
  update(st,b,ctx){const c=ctx.camera,t=b*ctx.spb,adv=b*SL,seg=b<4?0:b<8?1:2,h=drawH(),L=st.L;
    st.crowdA.group.visible=seg===0;st.crowdB.group.visible=seg===1;st.sea.group.visible=st.glow.o.visible=st.dust.o.visible=seg===2;st.skyB.group.visible=st.lineB.group.visible=st.back.visible=seg===1;st.skyA.group.visible=st.main.visible=seg!==1;st.line.group.visible=seg===2;
    // 主角跑
    for(const k of st.H){const i=k.i,[x0,z0]=k.p[seg],x=x0+.07*Math.sin(b*.42+i*1.7);k.root.position.set(x,0,adv+z0);k.root.rotation.set(0,0,0);run(k,b,{style:k.name,stepLen:SL,power:.92});k.root.position.set(x,k.root.position.y,adv+z0);
      const pair=ss(b,1.2,1.9)*(1-ss(b,3.1,3.8)),sm=.75+.15*Math.sin(b*.6+i);let bl=Math.max(0,1-Math.abs(((b*.6+i*1.37)%4.2)-.3)/.16);let lx=0,ly=.15,mo=.32+.12*Math.sin(b*Math.PI+i);
      if(k.name==='dad'||k.name==='kid'){lx=(k.name==='dad'?.6:-.6)*pair;ly=k.name==='dad'?-.5*pair:.55*pair;bl*=1-pair;k.j.head.rotation.y+=(k.name==='dad'?.6:-.42)*pair;k.j.head.rotation.x+=(k.name==='dad'?.26:-.25)*pair}
      if(k.name==='aunt'||k.name==='student'){const p2=ss(b,5,5.6)*(1-ss(b,7,7.6));k.j.head.rotation.y+=(k.name==='aunt'?-.4:.4)*p2;lx+=(k.name==='aunt'?-.5:.5)*p2}
      k.face({blink:bl,lookX:lx,lookY:ly,brow:k.name==='dad'?.1:.4,smile:sm,mouth:mo});k.setGlow(seg===0?.95:1)}
    st.chest.visible=seg<2;st.chest.position.set(0,1.1,adv+1.3);st.chest.intensity=2.2;
    // 灯跟着人走
    L.look.bloom=[.46,.26,.55][seg];L.key.shadow.radius=seg===2?1.3:2.5;L.key.shadow.bias=seg===2?-.0011:-.0005;L.key.shadow.normalBias=seg===2?.07:.035;
    const dir=seg===0?[.42,.5,1]:seg===1?[1,.36,.5]:[.12,.34,1],T=[0,.6,adv+(seg===2?10:-3)];L.key.target.position.set(...T);L.key.position.set(...T).addScaledVector(new THREE.Vector3(...dir).normalize(),60);const sc=L.key.shadow.camera,sz=seg===2?34:15;if(sc.right!==sz){sc.left=sc.bottom=-sz;sc.right=sc.top=sz;sc.far=150;sc.updateProjectionMatrix()}
    L.key.color.set(seg===0?0xffd6a4:0xffc07a);L.key.intensity=seg===0?2.7:seg===1?3.4:3.0;L.hemi.intensity=seg===0?1.15:seg===1?1.0:1.1;
    st.fill.position.set(seg===1?-20:seg===0?-9:0,seg===2?14:5,adv+(seg===2?-20:14));st.fill.target.position.set(0,1,adv);st.fill.intensity=seg===0?.45:seg===1?1.7:.35;
    if(seg===0){st.crowdA.update(b,{advance:1,glow:1,warm:.6});const k=b/4,z=adv;
      cam(c,[lerp(.95,-.7,smooth(k)),lerp(.55,.66,k),z+lerp(4.7,4.0,smooth(k))],[lerp(.08,-.06,k),lerp(1.2,1.24,k),z-.2],lerp(37.5,39,k),lerp(-.025,.02,k));handheld(c,t,.02,3);c.position.y+=.018*Math.abs(Math.cos(b*Math.PI));c.updateMatrixWorld()}
    else if(seg===1){st.crowdB.update(b,{advance:1,glow:1,warm:1});const k=(b-4)/4;cam(c,[-16,1.15,adv+lerp(-.9,.5,k)],[0,1.3,adv+lerp(-.75,.35,k)],lerp(15.2,14.4,k),0);handheld(c,t,.012,7)}
    else{const B=b-8,up=smooth(B/4.6)*.84+smooth(B/14)*.16,z=adv;
      
      st.sea.update(b,{advance:1,glow:.9,warm:1});const G=st.sea.group;const pa=st._pts||(G.traverse(o=>{if(o.isPoints)st._pts=o}),st._pts),A=pa.geometry.attributes.position.array,n=st.sea.count;
      for(let i=0;i<n;i++)st.glow.set(i,A[i*3],A[i*3+1]+.02,A[i*3+2],.8+.35*Math.sin(st.ps[i%st.ps.length]*40+b*.8));st.H.forEach((k,i)=>st.glow.set(n+i,k.root.position.x,k.dim.height*.69,k.root.position.z,1.35));
      st.glow.u.size.value=lerp(.5,1.0,up);st.glow.done(h);
      st.dp.forEach((d,i)=>{const u=((d[1]+B*.045*d[4])%1),y=.8+u*13;st.dust.set(i,d[0]+Math.sin(d[3]+b*.3)*.8,y,adv+d[2],ss(B,.5,3)*Math.sin(u*Math.PI)*.8)});st.dust.done(h);
      cam(c,[lerp(.55,-1.5,up)+Math.sin(B*.16)*.5,lerp(1.7,20.5,up),z+lerp(-5.4,-17,up)],[lerp(.1,.6,up),lerp(1.25,8.6,up),z+lerp(3,46,up)],lerp(38,43,up),0);handheld(c,t,.02,9)}
    c.near=.1;c.far=1400;c.updateProjectionMatrix()}
}};
