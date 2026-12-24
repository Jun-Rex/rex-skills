// 第 5 段大场面共用：成片的楼（合并成一块网格）、大路、树车路灯、太阳、胸口光点云
import * as THREE from 'three';
import {rng,canvasTex,lerp,clamp} from '../util.js';
const M=12.8; // 一张外墙贴图盖 12.8 米见方：4 开间 × 4 层
// 外墙：0 老居民楼(防盗窗/阳台/空调) 1 写字楼(玻璃) 2 新高层住宅(飘窗)
function facade(style,seed,emis,lit){return canvasTex(512,512,(g,w,h)=>{const r=rng(seed),c=w/4,f=h/4;
  const wall=[['#d8c4a8','#c98f78','#cfc6b8'][seed%3],'#8f9aa8','#d6c6b2'][style]; g.fillStyle=emis?'#000':wall;g.fillRect(0,0,w,h);
  if(!emis){for(let i=0;i<500;i++){g.fillStyle=`rgba(${r()<.5?'60,50,45':'255,245,230'},${r()*.06})`;g.fillRect(r()*w,r()*h,4+r()*30,3+r()*40)}
    if(style===0)for(let i=0;i<8;i++){g.fillStyle='rgba(70,60,55,.12)';g.fillRect(r()*w,0,5+r()*8,h)}}
  for(let y=0;y<4;y++)for(let x=0;x<4;x++){const X=x*c,Y=y*f,on=r()<lit,tone=r(),L=on?['#ffcf86','#ffc06a','#ffe2b0'][Math.floor(r()*3)]:'#000',G=['#3d4a5c','#465468','#34404f'][Math.floor(tone*3)];
    if(style===1){if(emis){if(on){for(let k=0;k<3;k++)if(r()<.62){g.globalAlpha=.35+r()*.5;g.fillStyle=L;g.fillRect(X+5+k*(c-6)/3,Y+14,(c-6)/3-5,f-46)}g.globalAlpha=1}}
      else{const q=g.createLinearGradient(0,Y,0,Y+f);q.addColorStop(0,'#7d93ad');q.addColorStop(1,G);g.fillStyle=q;g.fillRect(X,Y+10,c,f-36);g.fillStyle='rgba(255,255,255,'+(.04+tone*.14)+')';g.fillRect(X+2,Y+10,c-4,f-36);g.fillStyle='#c3c8ce';g.fillRect(X,Y+f-26,c,16);g.fillStyle='#8b95a1';for(let k=0;k<3;k++)g.fillRect(X+k*c/3,Y+8,3,f-32);g.fillStyle='#dfe2e6';g.fillRect(X-2,Y,5,f)}}
    else{const ww=style?c*.7:c*.56,wh=f*.52,wx=X+(c-ww)/2-(style?0:8),wy=Y+f*.2;
      if(!emis){g.fillStyle=style?'#efe6da':'#8d8378';g.fillRect(wx-5,wy-5,ww+10,wh+10)} g.fillStyle=emis?L:G;g.fillRect(wx,wy,ww,wh);
      if(!emis){g.fillStyle='rgba(255,255,255,.7)';g.fillRect(wx+ww/2-2,wy,4,wh);g.fillRect(wx,wy+wh*.3,ww,3);
        if(style===0){g.strokeStyle='rgba(150,155,160,.95)';g.lineWidth=2;for(let k=0;k<=8;k++){g.beginPath();g.moveTo(wx-4+k*(ww+8)/8,wy-4);g.lineTo(wx-4+k*(ww+8)/8,wy+wh+12);g.stroke()}g.fillStyle='#93897d';g.fillRect(wx-6,wy+wh+8,ww+12,6);
          if(r()<.65){g.fillStyle='#ece8e0';g.fillRect(X+c-27,wy+wh*.55,24,20);g.fillStyle='#9a9a98';g.beginPath();g.arc(X+c-17,wy+wh*.55+10,7,0,7);g.fill()}
          if(r()<.35){for(let k=0;k<4;k++){g.fillStyle=['#c4543f','#e8e4da','#4f78a8','#d9a441','#6f9a6a'][Math.floor(r()*5)];g.fillRect(wx+4+k*ww/4,wy+wh*.42,ww/4-4,wh*.45)}}}
        else {g.fillStyle='#b8a999';g.fillRect(X,Y+f-8,c,8)}}
      else if(style===0&&on){g.fillStyle='rgba(0,0,0,.6)';for(let k=0;k<=8;k++)g.fillRect(wx+k*ww/8,wy,2,wh)}}}
})}
const fm=(style,seed,lit,ei)=>{const t=facade(style,seed,false,lit),e=facade(style,seed,true,lit);for(const q of [t,e]){q.wrapS=q.wrapT=THREE.RepeatWrapping}
  return new THREE.MeshStandardMaterial({map:t,emissiveMap:e,emissive:0xffffff,emissiveIntensity:ei,roughness:style===1?.32:.85,metalness:style===1?.35:0})};
function crown(seed,det){const r=rng(seed),P=[],N=[],C=[],I=[];let base=0;for(let i=0;i<14;i++){const a=i*2.4+r(),e=i<1?0:.6+r()*.7,q=i<1?1.15:.6+r()*.36,cx=Math.cos(a)*e,cz=Math.sin(a)*e,cy=(r()-.4)*1.15+(i<1?.45:0),g=new THREE.IcosahedronGeometry(q,det),p=g.attributes.position,k=.74+r()*.4+cy*.1;for(let j=0;j<p.count;j++){const x=p.getX(j),y=p.getY(j),z=p.getZ(j),l=1+.07*Math.sin(x*7+i)*Math.sin(z*8+y*6);P.push(cx+x*l,cy+y*.86*l,cz+z*l);const n=new THREE.Vector3(x+cx*.5,y+.2,z+cz*.5).normalize();N.push(n.x,n.y,n.z);C.push(k,k*1.02,k*.92);I.push(base++)}}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(P,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(N,3));g.setAttribute('color',new THREE.Float32BufferAttribute(C,3));return g}
class Bag{constructor(){this.p=[];this.n=[];this.u=[];this.c=[];this.i=[]}
  quad(a,b,c,d,n,uv,col){const k=this.p.length/3;for(const v of [a,b,c,d])this.p.push(...v);for(let q=0;q<4;q++){this.n.push(...n);this.c.push(...col)}this.u.push(...uv);this.i.push(k,k+1,k+2,k,k+2,k+3)}
  box(x,y,z,w,h,d,ry,col,um=0,uo=0,top=true,sides=true){const c=Math.cos(ry),s=Math.sin(ry),P=(a,b,e)=>[x+a*c+e*s,y+b,z-a*s+e*c],N=(a,e)=>[a*c+e*s,0,-a*s+e*c],hw=w/2,hd=d/2;
    const U=(l)=>um?[uo,0,uo+Math.max(1,Math.round(l/um*4))/4,0,uo+Math.max(1,Math.round(l/um*4))/4,h/um,uo,h/um]:[0,0,1,0,1,1,0,1];
    if(sides){this.quad(P(-hw,0,hd),P(hw,0,hd),P(hw,h,hd),P(-hw,h,hd),N(0,1),U(w),col);this.quad(P(hw,0,-hd),P(-hw,0,-hd),P(-hw,h,-hd),P(hw,h,-hd),N(0,-1),U(w),col);
      this.quad(P(hw,0,hd),P(hw,0,-hd),P(hw,h,-hd),P(hw,h,hd),N(1,0),U(d),col);this.quad(P(-hw,0,-hd),P(-hw,0,hd),P(-hw,h,hd),P(-hw,h,-hd),N(-1,0),U(d),col)}
    if(top)this.quad(P(-hw,h,hd),P(hw,h,hd),P(hw,h,-hd),P(-hw,h,-hd),[0,1,0],[0,0,1,0,1,1,0,1],col)}
  mesh(m,cast=true){const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(this.p,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(this.n,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(this.u,2));g.setAttribute('color',new THREE.Float32BufferAttribute(this.c,3));g.setIndex(this.i);const o=new THREE.Mesh(g,m);o.castShadow=cast;o.receiveShadow=true;return o}}
const C=(h,k=1)=>{const c=new THREE.Color(h);return[c.r*k,c.g*k,c.b*k]};
// 一片楼。list:[{x,z,ry(正面朝向),w,d,h,s}]；屋顶带女儿墙、水箱、太阳能热水器、彩钢瓦棚；底层带店招(无字)和雨棚
export function boxCity(scene,list,{seed=1,lit=.24,ei=1.05,roofs=true,shops=true}={}){
  const r=rng(seed),B=[new Bag,new Bag,new Bag,new Bag],plain=new Bag,shop=new Bag;
  for(const b of list){const s=b.s??0,k=.82+r()*.3,col=C(['#ffffff','#fff0e0','#f0f2ff','#ffe8e0'][Math.floor(r()*4)],k),bag=B[s===0?(r()<.5?0:3):s],base=shops&&!b.noshop?3.4:0;
    bag.box(b.x,base,b.z,b.w,b.h-base,b.d,b.ry,col,M,Math.floor(r()*4)/4,false);
    if(base)shop.box(b.x,0,b.z,b.w+.2,base,b.d+.2,b.ry,C('#ffffff',.9),M,Math.floor(r()*4)/4,true);
    const rc=C(s===0?'#8c8580':s===1?'#7d8590':'#a89a8c',.8+r()*.4);plain.box(b.x,b.h,b.z,b.w,.02,b.d,b.ry,rc,0,0,true,false);
    const c=Math.cos(b.ry),sn=Math.sin(b.ry),W=(a,e)=>[b.x+a*c+e*sn,b.z-a*sn+e*c];
    if(roofs){const par=C('#c9bcab',.9);for(const [a,e,w,d]of[[0,b.d/2,b.w,.3],[0,-b.d/2,b.w,.3],[b.w/2,0,.3,b.d],[-b.w/2,0,.3,b.d]]){const q=W(a,e);plain.box(q[0],b.h,q[1],w,.9,d,b.ry,par)}
      const n=s===0?6:3;for(let i=0;i<n;i++){const a=(r()-.5)*b.w*.8,e=(r()-.5)*b.d*.65,q=W(a,e),t=r();
        if(s===0&&t<.45){plain.box(q[0],b.h+.3,q[1],1.7,.12,1.5,b.ry,C('#2b3448'));plain.box(q[0],b.h+1,q[1],1.9,.45,.45,b.ry,C('#d9dde2'))}
        else if(t<.65){plain.box(q[0],b.h,q[1],2.6+r()*2,2.4,2.6,b.ry,C('#bdb0a0'))}
        else if(s===0&&t<.82){plain.box(q[0],b.h,q[1],4+r()*4,1.9,3+r()*2,b.ry,C(r()<.6?'#4f7fb0':'#b5563f'))}
        else plain.box(q[0],b.h,q[1],1.5,1.3,1.5,b.ry,C('#dfe3e6'))}}
    if(base)for(const sd of [1,-1])for(let a=-b.w/2+2;a<b.w/2-1.5;a+=3.6){const q=W(a+.3,sd*(b.d/2+.75));if(r()<.8)plain.box(q[0],2.75,q[1],3.1,.12,1.3,b.ry,C(['#b8483c','#3f6f9c','#d99a3a','#4f8a6a','#d8d2c6'][Math.floor(r()*5)]))}}
  const g=new THREE.Group(),mk=(s,sd)=>{const m=fm(s,sd,s===1?lit*.8:lit,ei);m.vertexColors=true;return m};
  [[0,3],[1,5],[2,9],[0,seed%2?7:8]].forEach(([s,sd],i)=>{if(B[i].i.length)g.add(B[i].mesh(mk(s,sd)))});
  if(plain.i.length)g.add(plain.mesh(new THREE.MeshStandardMaterial({vertexColors:true,roughness:.85})));
  if(shop.i.length){const dr=(emis)=>canvasTex(512,136,(q,w,h)=>{const z=rng(77);q.fillStyle=emis?'#000':'#a89c8e';q.fillRect(0,0,w,h);for(let i=0;i<4;i++){const X=i*128,on=z()<.6;q.fillStyle=emis?(on?'#ffcf8a':'#000'):(on?'#5a4a3c':'#9aa0a6');q.fillRect(X+6,44,116,92);if(!emis&&!on)for(let y=46;y<136;y+=6){q.fillStyle='rgba(60,60,70,.35)';q.fillRect(X+6,y,116,2)}q.fillStyle=emis?['#5a1f10','#143050','#5a3a08','#0f3a24'][i]:['#c4483a','#3f6fa4','#d8982e','#3f8a62'][i];q.fillRect(X+4,8,120,30);if(on){q.fillStyle=emis?'#000':'#2e2620';for(let k=0;k<3;k++)q.fillRect(X+14+k*36,78+z()*10,22,60)}}});
    const t=dr(false),e=dr(true);t.wrapS=e.wrapS=THREE.RepeatWrapping;t.repeat.y=e.repeat.y=M/3.4;g.add(shop.mesh(new THREE.MeshStandardMaterial({map:t,emissiveMap:e,emissive:0xffffff,emissiveIntensity:ei*.9,roughness:.8,vertexColors:true})))}
  scene.add(g);return g}
// 路面条：从 a 到 b，宽 w，带虚线、边线、人行道
export function road(scene,a,b,w,{lanes=2,y=0,walk=4,color=0x57555a,walkColor=0x9c9288}={}){const dx=b[0]-a[0],dz=b[1]-a[1],L=Math.hypot(dx,dz),g=new THREE.Group();g.position.set(a[0],y,a[1]);g.rotation.y=Math.atan2(dx,dz);
  // 路面沿长度切段：上千米的一整块三角形在贴地机位会被软件光栅裁丢一块，闪一帧
  const P=(w,l,x,z,h,m)=>{const o=new THREE.Mesh(new THREE.PlaneGeometry(w,l,1,Math.max(1,Math.ceil(l/16))),m);o.rotation.x=-Math.PI/2;o.position.set(x,h,z);o.receiveShadow=true;g.add(o);return o};
  P(w,L,0,L/2,.02,new THREE.MeshStandardMaterial({color,roughness:.75,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-1}));
  const wk=new THREE.MeshStandardMaterial({color:walkColor,roughness:.9});for(const s of[-1,1]){const o=new THREE.Mesh(new THREE.BoxGeometry(walk,.16,L,1,1,Math.max(1,Math.ceil(L/16))),wk);o.position.set(s*(w/2+walk/2),.05,L/2);o.receiveShadow=true;g.add(o)}
  const lm=new THREE.MeshStandardMaterial({color:0xf2ead8,roughness:.7,polygonOffset:true,polygonOffsetFactor:-3,polygonOffsetUnits:-3}),n=Math.floor(L/6),im=new THREE.InstancedMesh(new THREE.PlaneGeometry(.18,2.8).rotateX(-Math.PI/2),lm,n*(lanes-1)),m=new THREE.Matrix4();let k=0;
  for(let j=1;j<lanes;j++)for(let i=0;i<n;i++){m.makeTranslation(-w/2+j*w/lanes,.045,i*6+3);im.setMatrixAt(k++,m)}im.receiveShadow=true;im.frustumCulled=false;g.add(im);for(const s of[-1,1])P(.16,L,s*(w/2-.35),L/2,.045,lm);scene.add(g);return g}
// 行道树、路灯、共享单车、停着的车：给一串 [x,z,ry]
export function props(scene,{trees=[],lamps=[],bikes=[],cars=[],seed=3,lampOn=true,treeD=3}){const r=rng(seed),m=new THREE.Matrix4(),q=new THREE.Quaternion(),E=new THREE.Euler(),v=new THREE.Vector3(),s=new THREE.Vector3(),c=new THREE.Color();
  const inst=(geo,mt,arr,fn,cols)=>{if(!arr.length)return;const im=new THREE.InstancedMesh(geo,mt,arr.length);arr.forEach((p,i)=>{fn(p,i);im.setMatrixAt(i,m);if(cols)im.setColorAt(i,c.set(cols[Math.floor(r()*cols.length)]))});im.castShadow=im.receiveShadow=true;im.frustumCulled=false;scene.add(im);return im};
  const set=(x,y,z,ry,a=1,b=a,d=a)=>m.compose(v.set(x,y,z),q.setFromEuler(E.set(0,ry,0)),s.set(a,b,d));const S=(col,o={})=>new THREE.MeshStandardMaterial({color:col,roughness:.75,...o});
  const k=trees.map(()=>.8+r()*.5);inst(new THREE.CylinderGeometry(.12,.17,3.2,6).translate(0,1.6,0),S(0x6b5446),trees,(p,i)=>set(p[0],0,p[1],0,k[i]));
  const lc=['#7f8f52','#8f9a4e','#6d8450','#b09a4a'];for(const f of[0,1]){const T=trees.filter((_,i)=>i%2===f);inst(crown(5+f*8,treeD),S(0xffffff,{roughness:.95,vertexColors:true}),T,(p,i)=>set(p[0],4.1+.3*Math.sin(i*3.1),p[1],i*1.7,1.16+.22*Math.sin(i*5.3),.92+.14*Math.sin(i*2.9)),lc)}
  inst(new THREE.CylinderGeometry(.06,.1,7.5,6).translate(0,3.75,0),S(0x59606a),lamps,p=>set(p[0],0,p[1],p[2]));inst(new THREE.BoxGeometry(1.8,.08,.08).translate(.8,7.4,0),S(0x59606a),lamps,p=>set(p[0],0,p[1],p[2]));inst(new THREE.SphereGeometry(.22,10,6).scale(1.5,.6,1).translate(1.7,7.32,0),S(0xfff0d0,{emissive:0xffc070,emissiveIntensity:lampOn?2.2:.3}),lamps,p=>set(p[0],0,p[1],p[2]));
  const bg=[new THREE.TorusGeometry(.32,.035,5,14).rotateY(Math.PI/2).translate(0,.34,.52),new THREE.TorusGeometry(.32,.035,5,14).rotateY(Math.PI/2).translate(0,.34,-.52)];bg.forEach(g=>inst(g,S(0x2c2c30),bikes,p=>set(p[0],0,p[1],p[2])));
  const bc=['#e8b23a','#3f8fd0','#58b06a'];const br=r()*3|0;for(const [gg]of[[new THREE.BoxGeometry(.07,.09,1.0).translate(0,.55,0)],[new THREE.BoxGeometry(.06,.5,.07).translate(0,.75,-.25)],[new THREE.BoxGeometry(.18,.07,.28).translate(0,1,-.27)],[new THREE.BoxGeometry(.5,.05,.05).translate(0,1.05,.42)],[new THREE.BoxGeometry(.3,.22,.24).translate(0,.92,.62)]]){const im=inst(gg,S(0xffffff),bikes,p=>set(p[0],0,p[1],p[2]));bikes.forEach((p,i)=>im.setColorAt(i,c.set(bc[(Math.floor(i/7)+br)%3])))}
  const cc=['#e9e6e0','#2f343c','#a8adb4','#8c2f2a','#3a5878','#d8c7a4'];const cg=new THREE.CapsuleGeometry(.62,3.1,4,10).rotateX(Math.PI/2).scale(1.35,.8,1).translate(0,.68,0),ct=new THREE.CapsuleGeometry(.6,1.3,4,10).rotateX(Math.PI/2).scale(1.18,.95,1).translate(0,1.1,-.15);const cid=cars.map(()=>cc[Math.floor(r()*cc.length)]);const im=inst(cg,S(0xffffff,{roughness:.35}),cars,p=>set(p[0],0,p[1],p[2]));cid.forEach((h,i)=>im.setColorAt(i,c.set(h)));inst(ct,S(0x39434f,{roughness:.25}),cars,p=>set(p[0],0,p[1],p[2]));
  const wh=[];for(const p of cars)for(const a of[-.75,.75])for(const e of[-1.25,1.25])wh.push([p[0]+a*Math.cos(p[2])+e*Math.sin(p[2]),p[1]-a*Math.sin(p[2])+e*Math.cos(p[2]),p[2]]);inst(new THREE.CylinderGeometry(.33,.33,.2,12).rotateZ(Math.PI/2).translate(0,.33,0),S(0x1f1f22),wh,p=>set(p[0],0,p[1],p[2]))}
// 软光贴图
let _soft;export function softTex(){return _soft||(_soft=canvasTex(128,128,(g,w)=>{const q=g.createRadialGradient(w/2,w/2,0,w/2,w/2,w/2);q.addColorStop(0,'rgba(255,255,255,1)');q.addColorStop(.18,'rgba(255,255,255,.75)');q.addColorStop(.45,'rgba(255,255,255,.2)');q.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=q;g.fillRect(0,0,w,w)}))}
// 大太阳：一轮圆盘加几层光晕，放在天边。dir 单位向量
export function bigSun(scene,dir,{dist=480,r=26,k=1,color=0xffb050}={}){const g=new THREE.Group(),d=new THREE.Vector3(...dir).normalize();g.position.copy(d).multiplyScalar(dist);
  const disc=new THREE.Mesh(new THREE.CircleGeometry(r,48),new THREE.MeshBasicMaterial({color:new THREE.Color(0xffe2a0).multiplyScalar(1.9*k),fog:false,toneMapped:false,depthWrite:false}));disc.renderOrder=-5;g.add(disc);
  const h=[];for(const [s,o,c]of[[r*5,.75,0xffc060],[r*12,.38,color],[r*24,.2,0xff9a4a]]){const p=new THREE.Mesh(new THREE.PlaneGeometry(s,s),new THREE.MeshBasicMaterial({map:softTex(),color:new THREE.Color(c).multiplyScalar(k),transparent:true,opacity:o,blending:THREE.AdditiveBlending,depthWrite:false,fog:false}));p.renderOrder=-4;g.add(p);h.push(p)}
  scene.add(g);return{group:g,face(cam,follow=true){if(follow)g.position.copy(cam.position).addScaledVector(d,dist);g.quaternion.copy(cam.quaternion)}}}
// 胸口光点云：每人一颗，永远至少 min 像素大，走远了也还是一片光。set(i,x,y,z,v)
export function glowCloud(scene,n,{color=0xffb45a,size=.55,min=2.2,k=1,bias=.6}={}){const g=new THREE.BufferGeometry(),p=new Float32Array(n*3),v=new Float32Array(n);g.setAttribute('position',new THREE.BufferAttribute(p,3));g.setAttribute('v',new THREE.BufferAttribute(v,1));
  const u={H:{value:1080},size:{value:size},mn:{value:min},col:{value:new THREE.Color(color)},k:{value:k},bias:{value:bias}};
  const m=new THREE.ShaderMaterial({uniforms:u,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,vertexShader:`attribute float v;varying float a;varying float nr;uniform float H,size,mn,bias;void main(){vec4 q=modelViewMatrix*vec4(position,1.);if(q.z>-bias-.6){gl_Position=vec4(0.,0.,9.,1.);gl_PointSize=1.;a=0.;nr=1.;return;}q.xyz*=1.+bias/q.z;gl_Position=projectionMatrix*q;float s=size*projectionMatrix[1][1]*H*.5/-q.z,m=mn*H/1080.;nr=smoothstep(.022,.075,s/H);gl_PointSize=min(max(s,m),H*.2);a=v*min(1.,(s*s)/(m*m)+.35);}`,
    fragmentShader:`varying float a;varying float nr;uniform vec3 col;uniform float k;void main(){float r=length(gl_PointCoord-.5)*2.;if(r>1.)discard;float c=smoothstep(.34,.0,r)*1.7*(1.-nr*.93)+pow(1.-r,2.4)*mix(.55,.4,nr);gl_FragColor=vec4(mix(col,vec3(1.,.93,.75),smoothstep(.3,0.,r)*.75)*c*k*a,1.);}`});
  const o=new THREE.Points(g,m);o.frustumCulled=false;o.renderOrder=20;scene.add(o);return{o,u,set(i,x,y,z,a=1){p[i*3]=x;p[i*3+1]=y;p[i*3+2]=z;v[i]=a},done(H){u.H.value=H;g.attributes.position.needsUpdate=g.attributes.v.needsUpdate=true}}}
export const drawH=()=>typeof document==='undefined'?1080:(document.querySelector('canvas')?.height||1080);
export {rng,lerp,clamp};

// 日出的天：地平线暖金往上转淡蓝紫，太阳是看得清轮廓的一轮，云底被照亮。sun 方向单位化，r 太阳角半径(弧度)
export function goldSky(scene,{sun=[0,.1,1],r=.05,lo=[1,.5,.17],mid=[.86,.47,.27],hi=[.36,.4,.56],k=1,halo=1,disc=[5.2,3.7,1.7]}={}){const d=new THREE.Vector3(...sun).normalize(),c=v=>({value:new THREE.Vector3(...v)});
  const m=new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,fog:false,toneMapped:false,uniforms:{sd:{value:d},r:{value:r},lo:c(lo),mi:c(mid),hi:c(hi),k:{value:k},ha:{value:halo},dc:c(disc)},vertexShader:`varying vec3 v;void main(){v=position;gl_Position=projectionMatrix*viewMatrix*vec4(cameraPosition+position,1.);}`,
    fragmentShader:`varying vec3 v;uniform vec3 sd,lo,mi,hi,dc;uniform float r,k,ha;float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1.,0.)),f.x),mix(h(i+vec2(0.,1.)),h(i+vec2(1.,1.)),f.x),f.y);}float fb(vec2 p){float a=0.,w=.5;for(int i=0;i<4;i++){a+=n(p)*w;p=p*2.1+9.;w*=.5;}return a;}
    void main(){vec3 q=normalize(v);float y=max(q.y,0.),ca=dot(q,sd),an=acos(clamp(ca,-1.,1.));vec3 c=mix(lo,mi,smoothstep(.0,.2,y));c=mix(c,hi,smoothstep(.14,.62,y));c*=.62+.38*smoothstep(-.6,.9,ca);
     vec2 p=q.xz/(y+.12)*vec2(.75,1.5);float cl=smoothstep(.48,.76,fb(p+5.))*smoothstep(.03,.12,y)*(1.-smoothstep(.45,.8,y));vec3 cc=mix(vec3(.62,.36,.34),vec3(1.5,.78,.3),exp(-an*2.6));c=mix(c,cc,cl*.7);
     c+=ha*(vec3(1.,.55,.18)*exp(-an*5.)*.5+vec3(1.,.62,.24)*exp(-max(0.,an-r)*22.)*.7);c=mix(c,dc,smoothstep(r*1.03,r*.97,an));gl_FragColor=vec4(c*k,1.);}`});
  const o=new THREE.Mesh(new THREE.SphereGeometry(500,48,32),m);o.frustumCulled=false;o.renderOrder=-10;scene.add(o);return{group:o,m}}
// 天际线：几层剪影楼，越远越融进天光。at 方向(弧度,0=+Z)，dist 起始距离
export function skylineRing(scene,{at=0,spread=1.2,dist=420,layers=3,h=[18,80],near=0xb5835c,far=0xe8a868,haze=0xffbe78,seed=5,gap=.035}={}){const r=rng(seed),g=new THREE.Group();for(let l=layers-1;l>=0;l--){const B=new Bag,D=dist+l*110,col=C('#ffffff',1);for(let a=-spread/2;a<spread/2;){const w=12+r()*20,aw=w/D,m=a+aw/2,op=Math.min(1,Math.max(.22,(Math.abs(m)-gap)/.16)),H=(h[0]+(h[1]-h[0])*Math.pow(r(),1.7))*op*(1+l*.35);const t=at+m;B.box(Math.sin(t)*D,0,Math.cos(t)*D,w,H,w*.6,t,col);if(r()<.35)B.box(Math.sin(t)*D,H,Math.cos(t)*D,w*.45,4+r()*5,w*.3,t,col);if(r()<.14*op)B.box(Math.sin(t)*D,H,Math.cos(t)*D,.7,14,.7,t,col);a+=aw+(r()<.3?r()*8/D:.002)}
  const o=B.mesh(new THREE.MeshBasicMaterial({vertexColors:true,fog:false}),false);{const q=o.geometry.attributes,c1=new THREE.Color(near).lerp(new THREE.Color(far),l/(layers-1||1)),c0=new THREE.Color(haze),t=new THREE.Color();for(let i=0;i<q.position.count;i++){const k=Math.min(1,q.position.getY(i)/(h[1]*.75));t.copy(c0).lerp(c1,.12+.75*k);q.color.setXYZ(i,t.r,t.g,t.b)}};o.receiveShadow=false;g.add(o)}scene.add(g);return{group:g}}
