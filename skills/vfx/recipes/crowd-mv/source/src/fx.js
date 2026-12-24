// 光点（小火苗）、拖尾、蒸汽、灰尘、光柱、光晕。全部只由传入的时间/位置算。
import * as THREE from 'three';
import {rng,clamp,lerp,smooth,hash,canvasTex} from './util.js';

const ADD={transparent:true,depthWrite:false,toneMapped:false,fog:false,blending:THREE.CustomBlending,blendSrc:THREE.OneFactor,blendDst:THREE.OneFactor};
const NOI=`float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1.,0.)),f.x),mix(h21(i+vec2(0.,1.)),h21(i+vec2(1.,1.)),f.x),f.y);}
float fb(vec2 p){return vn(p)*.5+vn(p*2.03+7.1)*.27+vn(p*4.1+3.3)*.15+vn(p*8.2+1.7)*.08;}`;

// ---------- 光晕 ----------
let _glowT=null;const glowTex=()=>_glowT||(_glowT=canvasTex(128,128,(g,w,h)=>{const d=g.createRadialGradient(64,64,0,64,64,64);for(let i=0;i<=16;i++){const t=i/16,a=Math.pow(1-t,2.4);d.addColorStop(t,`rgba(255,255,255,${a.toFixed(4)})`)}g.fillStyle=d;g.fillRect(0,0,w,h)}));
export function glowSprite(color=0xffb45a,size=1,v=1){const c=new THREE.Color(color),m=new THREE.SpriteMaterial({map:glowTex(),color:c.clone().multiplyScalar(v),transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,toneMapped:false,fog:false});const s=new THREE.Sprite(m);s.scale.setScalar(size);s.renderOrder=6;s.setV=(k,sz)=>{m.color.copy(c).multiplyScalar(Math.max(0,k));s.visible=k>.001;if(sz!=null)s.scale.setScalar(sz)};return s}

// ---------- 光点：一团有温度的小火苗 + 柔拖尾 ----------
const TN=48;
export function makeSpark(scene,{color=0xffb45a,size=.09,light=1}={}){
  const group=new THREE.Group();scene.add(group);const C=new THREE.Color(color);
  const U={uC:{value:C},uV:{value:1},uT:{value:0},uS:{value:size},uL:{value:new THREE.Vector2()}};
  // 火苗：朝镜头的面片，圆底、尖头、会晃
  const q=new THREE.PlaneGeometry(2,2);const fm=new THREE.ShaderMaterial({...ADD,uniforms:U,vertexShader:`varying vec2 u;uniform float uS,uV;void main(){u=position.xy;vec4 mv=modelViewMatrix*vec4(0.,0.,0.,1.);float s=uS*7.*(.72+.28*min(uV,1.4));mv.xy+=position.xy*s;mv.z+=min(.06,-mv.z*.1);gl_Position=projectionMatrix*mv;}`,
    fragmentShader:NOI+`varying vec2 u;uniform vec3 uC;uniform float uV,uT;uniform vec2 uL;void main(){vec2 p=u*7.;float r=length(u);if(r>1.)discard;
     float up=max(0.,p.y+.1);vec2 f=p;f.x+=(fb(vec2(p.x*.7+3.,p.y*.9-uT*2.6))-.5)*up*1.15;f-=uL*up*up*.22;f.y=f.y>0.?f.y*.52:f.y*1.05;f.x*=1.+max(0.,f.y)*.55;
     float d=length(f);float body=smoothstep(1.12,.28,d),core=smoothstep(.62,.08,length(f*vec2(1.15,1.)+vec2(0.,.12)));
     float fl=.9+.1*sin(uT*9.)+.12*(vn(vec2(uT*5.,2.))-.5);
     float halo=pow(1.-r,3.2)*.5+pow(1.-r,9.)*.55;
     vec3 c=mix(uC,vec3(1.,.62,.26),.45)*halo+mix(uC*vec3(1.05,.72,.42),uC*vec3(1.,1.1,1.3),core)*body*1.15+vec3(1.,.84,.58)*core*2.1;gl_FragColor=vec4(c*uV*fl,1.);}`});
  const flame=new THREE.Mesh(q,fm);flame.frustumCulled=false;flame.renderOrder=8;group.add(flame);
  // 拖尾：朝镜头的带子
  const tg=new THREE.BufferGeometry(),tp=new THREE.BufferAttribute(new Float32Array(TN*6),3),tn=new THREE.BufferAttribute(new Float32Array(TN*6),3),ta=new Float32Array(TN*4),ix=[];
  for(let i=0;i<TN;i++){for(let s=0;s<2;s++){ta[(i*2+s)*2]=i/(TN-1);ta[(i*2+s)*2+1]=s?1:-1}if(i<TN-1){const a=i*2;ix.push(a,a+1,a+3,a,a+3,a+2)}}
  tg.setAttribute('position',tp);tg.setAttribute('aD',tn);tg.setAttribute('aK',new THREE.BufferAttribute(ta,2));tg.setIndex(ix);
  const tm=new THREE.ShaderMaterial({...ADD,side:THREE.DoubleSide,uniforms:U,vertexShader:`attribute vec3 aD;attribute vec2 aK;varying vec2 k;uniform float uS;void main(){k=aK;vec4 mv=modelViewMatrix*vec4(position,1.);vec3 d=(modelViewMatrix*vec4(aD,0.)).xyz;vec3 s=cross(d,mv.xyz);s=length(s)>1e-6?normalize(s):vec3(0.);mv.xyz+=s*aK.y*uS*1.9*pow(1.-aK.x,.75)*smoothstep(0.,.07,aK.x);gl_Position=projectionMatrix*mv;}`,
    fragmentShader:NOI+`varying vec2 k;uniform vec3 uC;uniform float uV,uT;void main(){float e=1.-abs(k.y);float n=.7+.6*fb(vec2(k.x*9.-uT*2.,k.y*1.4+4.));float a=pow(1.-k.x,1.7)*smoothstep(0.,.05,k.x);float g=pow(e,2.2)*.6*n+pow(e,9.)*1.1;gl_FragColor=vec4(mix(uC,vec3(1.,.8,.5),pow(e,8.)*a)*g*a*uV,1.);}`});
  const tail=new THREE.Mesh(tg,tm);tail.frustumCulled=false;tail.renderOrder=7;tail.visible=false;scene.add(tail);
  // 尾上掉下的小火星
  const EN=22,eg=new THREE.BufferGeometry(),ep=new THREE.BufferAttribute(new Float32Array(EN*3),3),ea=new THREE.BufferAttribute(new Float32Array(EN),1);eg.setAttribute('position',ep);eg.setAttribute('aA',ea);const _v=new THREE.Vector4();
  const EU={uC:U.uC,uV:U.uV,uS:U.uS,uH:{value:1080}};const em=new THREE.ShaderMaterial({...ADD,uniforms:EU,vertexShader:`attribute float aA;varying float a;uniform float uH,uS;void main(){a=aA;vec4 mv=modelViewMatrix*vec4(position,1.);gl_PointSize=clamp(uS*.62*uH*projectionMatrix[1][1]*.5/max(.05,-mv.z),1.5,60.);gl_Position=projectionMatrix*mv;}`,fragmentShader:`varying float a;uniform vec3 uC;uniform float uV;void main(){float r=length(gl_PointCoord*2.-1.);if(r>1.)discard;gl_FragColor=vec4((uC*pow(1.-r,2.)+vec3(1.,.8,.5)*smoothstep(.4,.05,r)*1.3)*a*uV,1.);}`});
  const emb=new THREE.Points(eg,em);emb.frustumCulled=false;emb.renderOrder=7;emb.visible=false;emb.onBeforeRender=r=>{r.getCurrentViewport(_v);EU.uH.value=_v.w;em.uniformsNeedUpdate=true};scene.add(emb);
  const pl=light?new THREE.PointLight(color,0,2.6*(light===true?1:light),1.7):null;if(pl)group.add(pl);
  const S={group,light:pl,size,
    // set(位置, 亮度, 拖尾[近→远], t秒 可选：给了火苗会自己跳)
    set(p,v=1,trail=null,t=null){const on=v>.002;group.visible=on;group.position.copy(p);U.uV.value=v;const T=(t??0)+(p.x*2.3+p.y*3.1+p.z*2.7);U.uT.value=T;if(pl)pl.intensity=on?1.5*v*(light===true?1:light)*(1+.06*Math.sin(T*9)):0;
      const has=on&&trail&&trail.length>1&&trail[0].distanceToSquared(trail[trail.length-1])>1e-6;tail.visible=emb.visible=!!has;U.uL.value.set(0,0);
      if(has){const m=trail.length-1,at=k=>{const f=clamp(k)*m,i=Math.min(m-1,Math.floor(f)),w=f-i,a=trail[Math.max(0,i-1)],b=trail[i],c=trail[i+1],d=trail[Math.min(m,i+2)];return new THREE.Vector3().set(cr(a.x,b.x,c.x,d.x,w),cr(a.y,b.y,c.y,d.y,w),cr(a.z,b.z,c.z,d.z,w))};
        const pts=[];for(let i=0;i<TN;i++)pts.push(at(i/(TN-1)));
        for(let i=0;i<TN;i++){const d=pts[Math.min(TN-1,i+1)].clone().sub(pts[Math.max(0,i-1)]);if(d.lengthSq()>0)d.normalize();for(let s=0;s<2;s++){tp.setXYZ(i*2+s,pts[i].x,pts[i].y,pts[i].z);tn.setXYZ(i*2+s,d.x,d.y,d.z)}}tp.needsUpdate=tn.needsUpdate=true;
        for(let i=0;i<EN;i++){const k=.08+.9*hash(i,3),c=at(k),r=size*(.35+1.7*k);ep.setXYZ(i,c.x+(hash(i,4)-.5)*2*r,c.y+(hash(i,5)-.62)*2*r-k*size*.7,c.z+(hash(i,6)-.5)*2*r);ea.setX(i,(1-k)*(.35+.65*hash(i,7))*(.65+.35*Math.sin(T*7+i*2.4)))}ep.needsUpdate=ea.needsUpdate=true}},
    hide(){group.visible=tail.visible=emb.visible=false;if(pl)pl.intensity=0}};
  S.hide();return S;
}
const cr=(a,b,c,d,t)=>.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t);
const curve=pts=>{const u=pts.filter((p,i)=>!i||p.distanceToSquared(pts[i-1])>1e-8);return u.length<2?null:new THREE.CatmullRomCurve3(u,false,'centripetal')};
export function sparkPath(points,k){const c=curve(points);return c?c.getPointAt(clamp(k)):points[0].clone()}
// 沿弧线飞；拖尾头尾自动收，k=0 和 k=1 时没有拖尾，能和胸口的光无缝接上
export function flyLight(spark,points,k,v=1,t=null,len=.34){k=clamp(k);const c=curve(points);if(!c){spark.set(points[0],v,null,t);return points[0].clone()}
  const p=c.getPointAt(k),L=len*smooth(Math.min(1,k*5))*smooth(Math.min(1,(1-k)*4.5));const tr=[];if(L>.005)for(let i=0;i<=14;i++)tr.push(c.getPointAt(clamp(k-L*i/14)));
  spark.set(p,v*(1+.35*Math.sin(Math.PI*k)),tr.length?tr:null,t);return p}

// ---------- 蒸汽 ----------
export function makeSteam(scene,{pos=[0,0,0],size=.6,n=26,seed=1,color=0xe8edf5,rise=1.6,spread=.35,op=.32,wind=[.12,0,.03],period=3.4}={}){
  const g=new THREE.InstancedBufferGeometry().copy(new THREE.PlaneGeometry(2,2)),r=rng(seed*733+9),A=new Float32Array(n*4),B=new Float32Array(n*4);
  for(let i=0;i<n;i++){A.set([(r()-.5)*2,r(),(r()-.5)*2,r()],i*4);B.set([(i+r()*.6)/n,lerp(.75,1.3,r()),r()*6.28,lerp(.6,1.2,r())],i*4)}
  g.setAttribute('aA',new THREE.InstancedBufferAttribute(A,4));g.setAttribute('aB',new THREE.InstancedBufferAttribute(B,4));g.instanceCount=n;
  const U={uT:{value:0},uK:{value:1},uC:{value:new THREE.Color(color)},uS:{value:size},uR:{value:rise},uW:{value:new THREE.Vector3(...wind)},uP:{value:period},uSp:{value:spread},uO:{value:op}};
  const m=new THREE.ShaderMaterial({transparent:true,depthWrite:false,toneMapped:false,uniforms:U,vertexShader:`attribute vec4 aA,aB;uniform float uT,uS,uR,uP,uSp;uniform vec3 uW;varying vec2 u;varying float vK;varying float vS;varying float vH;
    void main(){float c=uT/(uP*aB.y)+aB.x;float k=fract(c);float id=floor(c);float j=fract(sin((id+aA.w)*91.7)*437.5);vS=aA.w*17.+id*3.1;vK=smoothstep(0.,.14,k)*pow(1.-k,1.5)*aB.w;
     vec3 p=vec3(aA.x*uSp*uS*(.6+j*.5),k*uR*uS*(.8+.4*aA.y),aA.z*uSp*uS*.7);float a=k*3.+aB.z+uT*.3;p.x+=sin(a)*.16*uS*k;p.z+=cos(a*1.3)*.1*uS*k;p+=uW*uP*k*k*uS;
     vec4 mv=modelViewMatrix*vec4(p,1.);float s=uS*(.13+.5*k)*(.8+.5*j);float ro=aB.z+k*(j-.5)*2.4;vec2 q=position.xy;u=q;vec3 of=vec3(q.x*cos(ro)-q.y*sin(ro),q.x*sin(ro)+q.y*cos(ro),0.)*s;mv.xyz+=of;vH=(p.y+dot(of,viewMatrix[1].xyz))/uS;gl_Position=projectionMatrix*mv;}`,
    fragmentShader:NOI+`varying vec2 u;varying float vK;varying float vS;varying float vH;uniform float uK,uO;uniform vec3 uC;void main(){float r=length(u);if(r>1.)discard;float n=fb(u*1.7+vS);float a=smoothstep(1.,.15,r+(n-.5)*.9)*smoothstep(1.,.75,r)*(.45+.9*n);gl_FragColor=vec4(uC*(.86+.28*n),a*vK*uO*uK*smoothstep(0.,.22,vH));}`});
  const mesh=new THREE.Mesh(g,m);mesh.frustumCulled=false;mesh.renderOrder=4;const group=new THREE.Group();group.add(mesh);if(pos.isVector3)group.position.copy(pos);else group.position.set(...pos);scene.add(group);
  return{group,color:U.uC.value,update(t,k=1){U.uT.value=t+100;U.uK.value=k;group.visible=k>.002}};
}

// ---------- 空气里的灰尘 ----------
export function makeDust(scene,{box=[6,3,6],n=160,seed=1,size=.014,pos=[0,0,0],color=0xffe2b8,op=.36}={}){
  const r=rng(seed*917+3),g=new THREE.BufferGeometry(),P=new Float32Array(n*3),A=new Float32Array(n*4);for(let i=0;i<n;i++){P.set([(r()-.5)*box[0],r()*box[1],(r()-.5)*box[2]],i*3);A.set([r(),r(),r(),Math.pow(r(),2.2)],i*4)}
  g.setAttribute('position',new THREE.BufferAttribute(P,3));g.setAttribute('aA',new THREE.BufferAttribute(A,4));const _v=new THREE.Vector4();
  const U={uT:{value:0},uH:{value:1080},uS:{value:size},uC:{value:new THREE.Color(color)},uO:{value:op},uB:{value:new THREE.Vector3(...box)}};
  const m=new THREE.ShaderMaterial({...ADD,uniforms:U,vertexShader:`attribute vec4 aA;uniform float uT,uH,uS;uniform vec3 uB;varying float vA;void main(){vec3 p=position;p.x+=sin(uT*.31*(.5+aA.x)+aA.y*6.3)*.22+uT*.03*(aA.z-.3);p.y+=sin(uT*.23*(.6+aA.y)+aA.x*6.3)*.16+uT*.02*(aA.x-.4);p.z+=cos(uT*.27*(.5+aA.z)+aA.x*9.)*.2;
     p.x=mod(p.x+uB.x*.5,uB.x)-uB.x*.5;p.y=mod(p.y,uB.y);p.z=mod(p.z+uB.z*.5,uB.z)-uB.z*.5;vec3 e=smoothstep(vec3(0.),vec3(.08),min(p/uB+vec3(.5,0.,.5),vec3(.5,1.,.5)-p/uB));
     vec4 mv=modelViewMatrix*vec4(p,1.);float px=uS*(.5+1.8*aA.w)*uH*projectionMatrix[1][1]*.5/max(.1,-mv.z)*2.;px*=.75;float q=clamp(px,1.4,30.);vA=min(1.,px/q)*(px>30.?.35:1.)*e.x*e.y*e.z*(.45+.55*sin(uT*(.6+aA.z)+aA.x*20.))*smoothstep(.12,.7,-mv.z);gl_PointSize=q;gl_Position=projectionMatrix*mv;}`,
    fragmentShader:`varying float vA;uniform vec3 uC;uniform float uO;void main(){float r=length(gl_PointCoord*2.-1.);if(r>1.)discard;float a=pow(1.-r,1.6);gl_FragColor=vec4(uC*a*max(0.,vA)*uO,1.);}`});
  const p=new THREE.Points(g,m);p.frustumCulled=false;p.renderOrder=5;p.onBeforeRender=q=>{q.getCurrentViewport(_v);U.uH.value=_v.w;m.uniformsNeedUpdate=true};const group=new THREE.Group();group.add(p);if(pos.isVector3)group.position.copy(pos);else group.position.set(...pos);scene.add(group);
  return{group,color:U.uC.value,update(t,k=1){U.uT.value=t+50;U.uO.value=op*k;group.visible=k>.002}};
}

// ---------- 脚下扬起的灰（跑步落地）：hits=[{b落地拍,pos:[x,y,z]}...]，update(b拍) ----------
export function makePuffs(scene,{hits=[],size=.35,color=0xd9c3a2,op=.3,life=2.2,per=4,seed=1}={}){
  const n=hits.length*per,g=new THREE.InstancedBufferGeometry().copy(new THREE.PlaneGeometry(2,2)),r=rng(seed*331+1),A=new Float32Array(n*4),B=new Float32Array(n*4);hits.forEach((h,i)=>{const p=h.pos.isVector3?h.pos.toArray():h.pos;for(let j=0;j<per;j++){const k=(i*per+j)*4;A.set([p[0],p[1],p[2],h.b],k);B.set([r()*6.283,lerp(.5,1.1,r()),lerp(.7,1.3,r()),r()*30],k)}});
  g.setAttribute('aA',new THREE.InstancedBufferAttribute(A,4));g.setAttribute('aB',new THREE.InstancedBufferAttribute(B,4));g.instanceCount=n;
  const U={uB:{value:0},uC:{value:new THREE.Color(color)},uS:{value:size},uO:{value:op},uL:{value:life}};
  const m=new THREE.ShaderMaterial({transparent:true,depthWrite:false,toneMapped:false,uniforms:U,vertexShader:`attribute vec4 aA,aB;uniform float uB,uS,uL;varying vec2 u;varying float vK;varying float vS;varying float vH;void main(){float k=(uB-aA.w)/(uL*aB.z);u=position.xy;vS=aB.w;vH=0.;if(k<0.||k>1.){vK=0.;gl_Position=vec4(2.,2.,2.,1.);return;}float e=1.-pow(1.-k,3.);vK=smoothstep(0.,.08,k)*pow(1.-k,1.6);vec3 p=aA.xyz+vec3(cos(aB.x)*aB.y*e,.12+.35*e*aB.y,sin(aB.x)*aB.y*e)*uS*1.5;vec4 mv=modelViewMatrix*vec4(p,1.);vec3 of=vec3(u*uS*(.3+.9*e),0.);mv.xyz+=of;vH=(p.y-aA.y+dot(of,viewMatrix[1].xyz))/uS;gl_Position=projectionMatrix*mv;}`,
    fragmentShader:NOI+`varying vec2 u;varying float vK;varying float vS;varying float vH;uniform float uO;uniform vec3 uC;void main(){float r=length(u);if(r>1.)discard;float n=fb(u*1.8+vS);float a=smoothstep(1.,.1,r+(n-.5)*.9)*smoothstep(1.,.75,r)*(.4+.9*n);gl_FragColor=vec4(uC,a*vK*uO*smoothstep(0.,.4,vH));}`});
  const mesh=new THREE.Mesh(g,m);mesh.frustumCulled=false;mesh.renderOrder=4;scene.add(mesh);return{group:mesh,color:U.uC.value,update(b,k=1){U.uB.value=b;U.uO.value=op*k}};
}

// ---------- 光柱：从 pos 沿 dir 射出 len 米，r=[起,止]半径或一个数 ----------
export function makeShaft(scene,{pos=[0,3,0],dir=[0,-1,0],len=4,r=.6,color=0xffd9a0,op=.35}={}){
  const [r0,r1]=Array.isArray(r)?r:[r*.55,r];const g=new THREE.CylinderGeometry(r0,r1,len,32,1,true).translate(0,-len/2,0);const U={uC:{value:new THREE.Color(color)},uO:{value:op},uT:{value:0}};
  const m=new THREE.ShaderMaterial({...ADD,side:THREE.DoubleSide,uniforms:U,vertexShader:`varying vec3 n,v;varying vec2 u;void main(){u=uv;vec4 mv=modelViewMatrix*vec4(position,1.);n=normalize(normalMatrix*vec3(normal.x,0.,normal.z));v=normalize(-mv.xyz);gl_Position=projectionMatrix*mv;}`,
    fragmentShader:NOI+`varying vec3 n,v;varying vec2 u;uniform vec3 uC;uniform float uO,uT;void main(){float f=abs(dot(normalize(n),v));float a=pow(f,1.8)*pow(smoothstep(0.,.75,u.y),1.4)*smoothstep(1.,.9,u.y)*(.75+.5*fb(vec2(u.x*14.+uT*.05,u.y*1.5-uT*.06)));gl_FragColor=vec4(uC*a*uO*.38,1.);}`});
  const mesh=new THREE.Mesh(g,m);mesh.renderOrder=5;mesh.frustumCulled=false;const group=new THREE.Group();group.add(mesh);if(pos.isVector3)group.position.copy(pos);else group.position.set(...pos);const d=dir.isVector3?dir.clone():new THREE.Vector3(...dir);group.quaternion.setFromUnitVectors(new THREE.Vector3(0,-1,0),d.normalize());scene.add(group);
  return{group,update(t=0,k=1){U.uT.value=t;U.uO.value=op*k;group.visible=k>.002},set(k){U.uO.value=op*k;group.visible=k>.002}};
}
