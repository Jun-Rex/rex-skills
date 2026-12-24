// 角色造型：五个主角 makeHero + 八种路人 makeExtra。整个人是一张带骨骼的光滑网格（关节处连续），脸是一张会变形的小网格。
// 约定之外多给的：C.grip('L'|'R'|'both',0..1) 握拳；C.tail 马尾挂点(可转)；C.fg.L/R 手指骨。lookX 正 = 看向自己左边(+X)，lookY 正 = 往上看。
import * as THREE from 'three';
import {clamp,lerp,smooth,rng} from './util.js';
const PI=Math.PI, v3=(x,y,z)=>new THREE.Vector3(x,y,z), sm=(a,b,x)=>smooth((x-a)/(b-a)), sp=(s,e)=>Math.sign(s)*Math.pow(Math.abs(s),e);

let Q=1;const ev=n=>Math.max(8,Math.round(n*Q/2)*2),it=(n,m=1)=>Math.max(m,Math.round(n*Q)); // 面数倍率：主角 .84，路人 .62
// ---------- 几何工具 ----------
function curve(keys){ // [y,rx,rz,cx,cz,p]，按 y 光滑插值
  const K=keys.map(k=>[k[0],k[1],k[2]??k[1],k[3]||0,k[4]||0,k[5]||2]).sort((a,b)=>a[0]-b[0]),n=K.length;
  const M=K.map((k,i)=>{const a=K[Math.max(0,i-1)],b=K[Math.min(n-1,i+1)],d=(b[0]-a[0])||1;return k.map((_,j)=>(b[j]-a[j])/d)});
  const f=y=>{y=clamp(y,K[0][0],K[n-1][0]);let i=0;while(i<n-2&&y>K[i+1][0])i++;const a=K[i],b=K[i+1],h=b[0]-a[0]||1,t=(y-a[0])/h,t2=t*t,t3=t2*t;return a.map((_,j)=>j?(2*t3-3*t2+1)*a[j]+(t3-2*t2+t)*h*M[i][j]+(-2*t3+3*t2)*b[j]+(t3-t2)*h*M[i+1][j]:y)};
  f.K=K;return f}
const on=(f,a,y,off=0)=>{const c=f(y),e=2/c[5];return v3(c[3]+(c[1]+off)*sp(Math.sin(a),e),y,c[4]+(c[2]+off)*sp(Math.cos(a),e))};
const zOn=(f,x,y,s=1)=>{const c=f(y),q=clamp(Math.abs((x-c[3])/c[1]),0,.999);return c[4]+s*c[2]*Math.pow(1-Math.pow(q,c[5]),1/c[5])};
function grid(P,nr,nc,wrap,flip){const pos=new Float32Array(P.length*3);P.forEach((p,i)=>{pos[i*3]=p.x;pos[i*3+1]=p.y;pos[i*3+2]=p.z});const ix=[],w=wrap?nc:nc-1;
  for(let r=0;r<nr-1;r++)for(let c=0;c<w;c++){const a=r*nc+c,b=r*nc+(c+1)%nc,d=a+nc,e=b+nc;flip?ix.push(a,d,b,b,d,e):ix.push(a,b,d,b,e,d)}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(pos,3));g.setIndex(ix);g.computeVertexNormals();if(wrap)g.userData.nc=nc;return g}
// 竖着的旋转体。top/bot: 'round' 半球封 'fold' 往里翻边 'flat' 平封
function loft(keys,o={}){const f=typeof keys==='function'?keys:curve(keys),{top='round',bot='round',cap=1}=o,seg=ev(o.seg||20),sub=it(o.sub||3);const K=f.K,R=[];
  for(let i=0;i<K.length-1;i++)for(let s=0;s<sub;s++)R.push(f(lerp(K[i][0],K[i+1][0],s/sub)));R.push(f(K[K.length-1][0]));
  const end=(r,d,kind)=>{const [y,rx,rz,cx,cz,p]=r,h=Math.min(rx,rz)*cap;if(kind==='round')return[.35,.68,.9,1].map(t=>{const a=t*PI/2;return[y+d*h*Math.sin(a),rx*Math.max(.004,Math.cos(a)),rz*Math.max(.004,Math.cos(a)),cx,cz,p]});
    if(kind==='fold')return[[y+d*.003,rx*.97,rz*.97,cx,cz,p],[y,rx*.9,rz*.9,cx,cz,p],[y-d*.03,rx*.86,rz*.86,cx,cz,p]];
    return[[y+d*.004,rx*.96,rz*.96,cx,cz,p],[y+d*.005,rx*.5,rz*.5,cx,cz,p],[y+d*.005,rx*.004,rz*.004,cx,cz,p]]};
  const rows=[...end(R[0],-1,bot).reverse(),...R,...end(R[R.length-1],1,top)],P=[];
  for(const c of rows)for(let i=0;i<seg;i++){const a=i/seg*2*PI,e=2/c[5];P.push(v3(c[3]+c[1]*sp(Math.sin(a),e),c[0],c[4]+c[2]*sp(Math.cos(a),e)))}
  return grid(P,rows.length,seg,true)}
// 贴着身体的一片布（夹克、围裙、口袋）
function shell(f,o){const {y0,y1,a0,a1,off=.004,th=.012,flare}=o,na=it(o.na||20,3),ny=it(o.ny||14,2),A=x=>typeof x==='function'?x:()=>x,l=A(a0),r=A(a1),P=[];
  for(let j=-1;j<=ny+1;j++)for(let i=-1;i<=na+1;i++){const e=(j<0||j>ny||i<0||i>na),y=lerp(y0,y1,clamp(j/ny)),k=clamp(i/na);const y2=typeof y==='number'?y:0;P.push(on(f,lerp(l(y2),r(y2),k),y2,(e?off-.004:off+th)+(flare?flare(y2,lerp(l(y2),r(y2),k)):0)))}
  return grid(P,ny+3,na+3,false)}
// 沿路径扫一根管：pts Vector3[]，r 数字/函数(t)=>[宽,厚]，up 参考厚度方向
function tube(pts,r,o={}){const {up,ends=true,p=2}=o,seg=Math.max(5,Math.round((o.seg||10)*Math.min(1,Q*1.1))),n=it(o.n||(pts.length>2?pts.length*3:4),3),c=pts.length>2?new THREE.CatmullRomCurve3(pts,false,'centripetal'):new THREE.LineCurve3(pts[0],pts[1]);const R=typeof r==='function'?r:()=>[r,r],P=[];let N=up?null:null;const rows=[];
  let prev=null;for(let i=0;i<=n;i++){const t=i/n,q=c.getPoint(t),T=c.getTangent(t).normalize();let U=up?(typeof up==='function'?up(t,q):up).clone():(prev||(Math.abs(T.y)<.9?v3(0,1,0):v3(0,0,1))).clone();U.addScaledVector(T,-U.dot(T)).normalize();prev=U;const S=U.clone().cross(T).normalize();let w=R(t);if(!Array.isArray(w))w=[w,w];rows.push({q,T,U,S,w})}
  const put=(b,sh,k)=>{for(let i=0;i<seg;i++){const a=i/seg*2*PI,e=2/p;P.push(b.q.clone().addScaledVector(b.T,sh).addScaledVector(b.S,b.w[0]*k*sp(Math.cos(a),e)).addScaledVector(b.U,b.w[1]*k*sp(Math.sin(a),e)))}};
  let nr=0;const a=rows[0],z=rows[n];if(ends)for(const t of [1,.75,.4]){const h=Math.min(...a.w);put(a,-h*Math.sin(t*PI/2),Math.max(.01,Math.cos(t*PI/2)));nr++}
  for(const b of rows){put(b,0,1);nr++} if(ends)for(const t of [.4,.75,1]){const h=Math.min(...z.w);put(z,h*Math.sin(t*PI/2),Math.max(.01,Math.cos(t*PI/2)));nr++}
  return grid(P,nr,seg,true,true)}
const ell=(p,r,o={})=>{const g=new THREE.SphereGeometry(1,o.s||(Math.max(...r)<.02?8:14),o.t||(Math.max(...r)<.02?6:10));g.deleteAttribute('uv');g.scale(...r);if(o.rot)g.applyMatrix4(new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(...o.rot)));if(o.dir)g.applyMatrix4(new THREE.Matrix4().makeRotationFromQuaternion(new THREE.Quaternion().setFromUnitVectors(v3(0,0,1),o.dir.clone().normalize())));g.translate(p.x??p[0],p.y??p[1],p.z??p[2]);return g};
const torus=(p,R,r,dir,o={})=>{const g=new THREE.TorusGeometry(R,r,o.t||7,o.s||24,o.arc||2*PI);g.deleteAttribute('uv');if(o.sc)g.scale(...o.sc);if(o.rz)g.rotateZ(o.rz);g.applyMatrix4(new THREE.Matrix4().makeRotationFromQuaternion(new THREE.Quaternion().setFromUnitVectors(v3(0,0,1),dir.clone().normalize())));g.translate(p.x,p.y,p.z);return g};

// ---------- 材质：顶点色，色的第四位存粗糙度；边缘带一点软胶的柔光 ----------
let _body=null,_face=null;
function soft(){const m=new THREE.MeshStandardMaterial({color:0xffffff,vertexColors:true,roughness:.7,metalness:0});
  m.onBeforeCompile=s=>{s.fragmentShader=s.fragmentShader.replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\n roughnessFactor=min(vColor.a,1.);')
    .replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\n if(vColor.a>1.5)totalEmissiveRadiance+=vec3(.5);')
    .replace('#include <lights_fragment_end>','#include <lights_fragment_end>\n {float fz=pow(1.-clamp(dot(normal,normalize(vViewPosition)),0.,1.),2.5);reflectedLight.indirectDiffuse*=1.+1.1*fz;}')};
  m.customProgramCacheKey=()=>'soft1';return m}
const bodyMat=()=>_body||(_body=soft()), faceMat=()=>_face||(_face=soft());
const _col=new Map(),lin=h=>{if(!_col.has(h))_col.set(h,new THREE.Color(h));return _col.get(h)};

// ---------- 拼网格 ----------
const BN=['hips','spine','chest','neck','head','shL','elL','wrL','shR','elR','wrR','hipL','knL','anL','hipR','knR','anR','fgL','fgR','tail'],BI=Object.fromEntries(BN.map((n,i)=>[n,i]));
class Bld{constructor(){this.p=[];this.n=[];this.c=[];this.si=[];this.sw=[];this.ix=[]}
  // color: 0xhex 或 (x,y,z)=>hex 按面取色(边界利落)；o.vc:(x,y,z)=>THREE.Color 逐点渐变；skin: 骨名 或 (x,y,z)=>[[骨名,权重]..]；o.r 粗糙度
  add(g,color,skin,o={}){const P=g.attributes.position.array,N=g.attributes.normal.array,I=g.index.array,rough=o.r??.74,map=new Map();
    const emit=(i,h)=>{const k=i+'_'+h;let j=map.get(k);if(j!==undefined)return j;j=this.p.length/3;map.set(k,j);const x=P[i*3],y=P[i*3+1],z=P[i*3+2];this.p.push(x,y,z);this.n.push(N[i*3],N[i*3+1],N[i*3+2]);const c=o.vc?o.vc(x,y,z):lin(h);this.c.push(c.r,c.g,c.b,rough);
      const s=typeof skin==='string'?[[skin,1]]:skin(x,y,z).filter(q=>q[1]>.001).slice(0,4);let sum=0;for(const q of s)sum+=q[1];for(let a=0;a<4;a++){this.si.push(s[a]?BI[s[a][0]]:0);this.sw.push(s[a]?s[a][1]/sum:0)}return j};
    for(let t=0;t<I.length;t+=3){const a=I[t],b=I[t+1],d=I[t+2];const u=t-t%6,m=q=>{let r=0;for(let i=0;i<6;i++)r+=P[(I[u+i]??a)*3+q];return r/6};const h=typeof color==='function'?color(m(0),m(1),m(2),g.userData.nc?(t/6|0)%g.userData.nc/g.userData.nc*2*PI+PI/g.userData.nc:0):color;this.ix.push(emit(a,h),emit(b,h),emit(d,h))}return this}
  mesh(skel){const g=new THREE.BufferGeometry(),F=(a,n)=>new THREE.Float32BufferAttribute(a,n);g.setAttribute('position',F(this.p,3));g.setAttribute('normal',F(this.n,3));g.setAttribute('color',F(this.c,4));g.setAttribute('skinIndex',new THREE.Uint16BufferAttribute(this.si,4));g.setAttribute('skinWeight',F(this.sw,4));g.setIndex(this.ix);
    const m=new THREE.SkinnedMesh(g,bodyMat());m.bind(skel,new THREE.Matrix4());m.castShadow=m.receiveShadow=true;m.frustumCulled=false;return m}}

// ---------- 头面 ----------
function headFn(R,H){ // 方向 -> 头皮表面点（头心为原点）
  const {w=.95,h=1.06,d=.98,jaw=.16,cheek=.05}=H;return (dx,dy,dz)=>{const low=clamp(-dy),up=clamp(dy);let x=dx*w*(1-jaw*low*low*1.5+.02*up),y=dy*h,z=dz*d;if(dz>0){z*=1-.04*low;const e=Math.exp(-((Math.abs(dx)-.52)**2+(dy+.36)**2)/.05);x+=dx*cheek*e*1.3;z+=cheek*e*.7;const c=Math.exp(-((dx)**2+(dy+.86)**2)/.05);z+=.06*c}return v3(x*R,y*R,z*R)}}
const dirYP=(yaw,pit)=>[Math.sin(yaw)*Math.cos(pit),Math.sin(pit),Math.cos(yaw)*Math.cos(pit)];
// 头发壳：edge(phi)=发际线极角，th(phi,t)=厚度
function hairCap(F,edge,th,o={}){const na=ev(o.na||48),nr=it(o.nr||16,6),P=[];const rows=nr+4;for(let r=0;r<rows;r++)for(let i=0;i<na;i++){const ph=i/na*2*PI,E=edge(ph),t=Math.min(1,r/nr),k=r>nr?r-nr:0,te=E*Math.pow(Math.max(t,.002),.92)-(k===3?.12:0);const T=Math.max(0,th(ph,t));const h=k===0?T:k===1?T*.72:k===2?T*.2:-.006;const e2=k===1?te+.02:k===2?te+.012:te;const d=[Math.sin(e2)*Math.sin(ph),Math.cos(e2),Math.sin(e2)*Math.cos(ph)],p=F(...d);P.push(p.addScaledVector(v3(...d),h))}
  return grid(P,rows,na,true,true)}
class Face{ // 眼、眼皮、眉、嘴，一张动态网格
  constructor(F,R,S){this.F=F;this.R=R;this.S=S;this.pt=[];this.nv=0;this.ix=[];this.s={blink:0,lookX:0,lookY:0,brow:0,smile:0,mouth:0,wide:0};const G=(name,nu,nv)=>{const o=this.nv;for(let j=0;j<nv;j++)for(let i=0;i<nu;i++){const a=o+j*(nu+1)+i,b=a+1,c=a+nu+1,d=c+1;this.ix.push(a,b,c,b,d,c)}this.pt.push({name,nu,nv,o});this.nv+=(nu+1)*(nv+1)};
    for(const s of ['L','R']){G('eye'+s,14,8);G('lid'+s,14,5);G('hi'+s,6,4);G('hj'+s,5,3);G('brow'+s,10,3)}G('mouth',18,11);
    this.p=new Float32Array(this.nv*3);this.c=new Float32Array(this.nv*4);const g=this.g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(this.p,3));g.setAttribute('color',new THREE.BufferAttribute(this.c,4));g.setIndex(this.ix);
    this.mesh=new THREE.Mesh(g,faceMat());this.mesh.receiveShadow=true;this.mesh.frustumCulled=false;this.skin=lin(S.skin);this.lidc=this.skin.clone().lerp(lin(0xa85f4c),.2);this.draw()}
  at(yaw,pit,off){const d=dirYP(yaw,pit),p=this.F(...d);return p.addScaledVector(v3(...d),off)}
  fill(name,yaw,pit,fn){const q=this.pt.find(a=>a.name===name),R=this.R;let i=q.o;for(let j=0;j<=q.nv;j++)for(let k=0;k<=q.nu;k++,i++){const[x,y,off,c,ro]=fn(k/q.nu*2-1,j/q.nv);const p=this.at(yaw+x/R/Math.max(.6,Math.cos(pit)),pit+y/R,off);this.p.set([p.x,p.y,p.z],i*3);this.c.set([c.r,c.g,c.b,ro],i*4)}}
  set(o){Object.assign(this.s,o);this.draw()}
  draw(){const {R,S,s}=this,e=S.eye||{},rx=R*(e.w||.125),ry=R*(e.h||.17)*(1+.4*(s.wide||0)),ey=e.yaw||.4,ep=e.pitch??-.07,bl=clamp(s.blink),sq=clamp(s.smile)*.3,dark=lin(0x120b0a),br=lin(0x4a2a1c),white=lin(0xffffff),hair=lin(S.browCol??S.hairCol??0x1d1715);
    for(const n of ['L','R']){const sd=n==='L'?1:-1,yaw=sd*ey+s.lookX*.1,pit=ep+s.lookY*.08,H=u=>Math.sqrt(Math.max(0,1-u*u)),bulge=(u,y)=>R*.034*Math.sqrt(Math.max(0,1-u*u*.92-(y/ry)*(y/ry)*.92))+.0012;
      const cl=u=>ry*lerp(-.42,.3,sm(.25,.8,s.smile))*H(u),th=u=>ry*.085*Math.pow(H(u),.5),tilt=u=>-Math.min(0,s.brow)*-.12*ry*u*sd;
      const top0=u=>ry*H(u),bot0=u=>-ry*H(u)*(1-sq*1.1),top=u=>Math.max(lerp(top0(u),cl(u)+th(u),bl)+tilt(u)*(1-bl)*.8,lerp(bot0(u),cl(u)-th(u),bl)),bot=u=>lerp(bot0(u),cl(u)-th(u),bl);
      this.fill('eye'+n,yaw,pit,(u,v)=>{const y=lerp(bot(u),top(u),v);return[u*rx,y,bulge(u,y)+.0004,dark.clone().lerp(br,(1-bl)*Math.pow(1-clamp((y/ry+1)/2),2)*.9),.16]});
      this.fill('lid'+n,yaw,pit,(u,v)=>{const a=top(u),b=Math.max(a,top0(u)*1.06+ry*.05*H(u)),y=lerp(a,b,v),k=clamp(bl*3);return[u*rx*1.03,y,bulge(u,y)*lerp(.2,1,k)+(v<.01?0:.0009),this.lidc,.6]});
      const op=clamp((top(0)-bot(0))/(ry*1.9)),hs=clamp((op-.12)/.4),hiY=Math.min(ry*.42,top(0)-ry*.36);for(const[a,hx,hy,hr]of[['hi',.3,.42,.24],['hj',-.32,-.38,.11]]){const hh=a==='hi'?hs:clamp(1-bl*2.2);this.fill(a+n,yaw,pit,(u,v)=>{const q=v*2-1,w=Math.sqrt(Math.max(0,1-q*q)),x=rx*(hx+u*w*hr*1.25*hh),y=(a==='hi'?hiY:ry*hy)+ry*q*hr*hh;return[x,y,bulge(x/rx,y)+(hh>.02?.0018:-.004),white,2]})}
      const bw=R*(S.browW||.17),bt=R*(S.browT||.032),up=s.brow>0?s.brow*.1:s.brow*.0;this.fill('brow'+n,sd*(ey+.02),ep+(S.browY||.3)+up-bl*.02,(u,v)=>{const inn=-u*sd,ar=(1-u*u)*R*(.045+.03*Math.max(0,s.brow)),sl=s.brow<0?-s.brow*inn*R*.075:s.brow*inn*R*.034-inn*R*.018-(s.det||0)*(inn+.45)*R*.085,q=v*2-1,t=bt*(inn>0?1:1-.55*u*u)*Math.pow(Math.max(0,1-u*u*u*u),.4);return[u*bw-(s.brow<0?s.brow*0:0),ar+sl+q*t,R*.028*Math.sqrt(Math.max(0,1-q*q*.95))*Math.pow(Math.max(.0,1-u*u*u*u),.4)+.0008,hair,.85]})}
    const m=clamp(s.mouth),w=R*(.15+.075*Math.max(0,s.smile)-.03*m*(1-Math.max(0,s.smile))+.0*m),lip=lin(0x7d3a32),ins=lin(0x54181a),tong=lin(0xa8443f),teeth=lin(0xf4ece2);
    const H=u=>Math.sqrt(Math.max(0,1-u*u)),yc=u=>s.smile*R*(.085+.03*m)*(u*u-.4),T=R*(S.lip||.02);this.fill('mouth',0,S.mouthP??-.5,(u,v)=>{const h=H(u),hh=Math.pow(h,.45),t=yc(u)+T*hh*.6+m*R*.05*h*(1-.6*Math.max(0,s.smile)),b=yc(u)-T*hh*.6-m*R*.21*h,y=lerp(b,t,v);let c=lip;if(m>.12){c=v<.1||v>.96?lip:v<.34?tong:(v>.79&&s.smile>.1)?teeth:ins;if(s.grit&&v>=.12&&v<=.95)c=Math.abs(v-.52)<.045?ins:teeth}return[u*w,y,.0022*hh+R*.012*hh*(m>.12?(v<.1||v>.96?1:.02):Math.sin(v*PI)),c,.5]});
    const g=this.g;g.attributes.position.needsUpdate=g.attributes.color.needsUpdate=true;g.computeVertexNormals()}
}

// ---------- 人的尺寸（米） ----------
const BASE={
 student:{H:1.78,hipH:.88,thigh:.42,shin:.385,footH:.075,footL:.27,footW:.052,hipX:.082,shY:1.345,shX:.186,upArm:.29,foreArm:.26,handL:.07,headR:.165,neckY:1.405,headY:1.455,nz:.012,hz:.028,neckR:.048,
  torso:[[.80,.163,.124],[.84,.172,.13],[.95,.161,.119],[1.1,.157,.118],[1.25,.174,.122],[1.33,.186,.108],[1.365,.158,.095],[1.392,.112,.082],[1.42,.066,.062]],arm:[.057,.05,.045,.041],leg:[.079,.068,.056,.054,.058]},
 girl:{H:1.65,hipH:.83,thigh:.395,shin:.37,footH:.065,footL:.235,footW:.044,hipX:.076,shY:1.25,shX:.16,upArm:.265,foreArm:.24,handL:.063,headR:.156,neckY:1.305,headY:1.35,nz:0,hz:.01,neckR:.04,
  torso:[[.79,.135,.112],[.84,.139,.113],[.92,.122,.1],[1.0,.11,.09],[1.1,.122,.1],[1.18,.142,.104],[1.24,.156,.092],[1.27,.132,.08],[1.293,.09,.068],[1.32,.05,.05]],arm:[.046,.041,.037,.033],leg:[.083,.068,.053,.052,.06]},
 dad:{H:1.74,hipH:.82,thigh:.39,shin:.355,footH:.075,footL:.28,footW:.058,hipX:.1,shY:1.29,shX:.238,upArm:.285,foreArm:.25,handL:.076,headR:.17,neckY:1.36,headY:1.405,nz:.01,hz:.02,neckR:.064,
  torso:[[.735,.19,.165,0,.012],[.79,.206,.182,0,.018],[.91,.216,.2,0,.028],[1.04,.213,.185,0,.018],[1.18,.222,.16],[1.275,.238,.138],[1.315,.2,.118],[1.348,.14,.1],[1.38,.08,.075]],arm:[.071,.064,.058,.05],leg:[.106,.09,.07,.066,.07]},
 aunt:{H:1.56,hipH:.68,thigh:.315,shin:.3,footH:.065,footL:.235,footW:.05,hipX:.094,shY:1.11,shX:.222,upArm:.25,foreArm:.225,handL:.066,headR:.166,neckY:1.17,headY:1.21,nz:.005,hz:.015,neckR:.056,
  torso:[[.59,.205,.185],[.66,.222,.2],[.78,.22,.2,0,.008],[.92,.207,.19,0,.012],[1.03,.203,.165,0,.006],[1.1,.212,.138],[1.135,.176,.115],[1.165,.12,.093],[1.195,.065,.062]],arm:[.066,.06,.055,.047],leg:[.105,.088,.068,.064,.068]},
 kid:{H:1.22,hipH:.54,thigh:.25,shin:.235,footH:.055,footL:.19,footW:.041,hipX:.062,shY:.85,shX:.134,upArm:.185,foreArm:.165,handL:.05,headR:.148,neckY:.89,headY:.922,nz:0,hz:.008,neckR:.036,
  torso:[[.465,.12,.106],[.5,.128,.112],[.6,.126,.11],[.7,.124,.105],[.78,.126,.1],[.838,.134,.086],[.863,.108,.072],[.882,.074,.06],[.9,.045,.045]],arm:[.044,.04,.037,.034],leg:[.067,.055,.046,.046,.05]},
};
const SKIN={kid:0xf6d2bb,student:0xefcdb5,girl:0xf7d8c5,dad:0xe6c0a4,aunt:0xecc7b0};

function build(name,S,dress,o={}){
  const D=BASE[S.body],J={},root=new THREE.Group();root.name=name;const g=(n,p,par)=>{const q=new THREE.Group();q.name=n;q.userData.w=p;const pw=par?par.userData.w:[0,0,0];q.position.set(p[0]-pw[0],p[1]-pw[1],p[2]-pw[2]);(par||root).add(q);return q};
  const h=D.hipH,sY=lerp(h,D.shY,.2),cY=lerp(h,D.shY,.52);
  J.hips=g('hips',[0,h,0]);J.spine=g('spine',[0,sY,0],J.hips);J.chest=g('chest',[0,cY,0],J.spine);J.neck=g('neck',[0,D.neckY,D.nz],J.chest);J.head=g('head',[0,D.headY,D.hz],J.neck);
  const X={};for(const[s,n]of[[1,'L'],[-1,'R']]){J['sh'+n]=g('sh'+n,[s*D.shX,D.shY,0],J.chest);J['el'+n]=g('el'+n,[s*D.shX,D.shY-D.upArm,0],J['sh'+n]);J['wr'+n]=g('wr'+n,[s*D.shX,D.shY-D.upArm-D.foreArm,0],J['el'+n]);
    J['hip'+n]=g('hip'+n,[s*D.hipX,h,0],J.hips);J['kn'+n]=g('kn'+n,[s*D.hipX,h-D.thigh,0],J['hip'+n]);J['an'+n]=g('an'+n,[s*D.hipX,D.footH,0],J['kn'+n]);X['fg'+n]=g('fg'+n,[s*D.shX,D.shY-D.upArm-D.foreArm-D.handL*1.32,0],J['wr'+n])}
  const HC=v3(0,D.headY+D.headR*.98,D.hz+.006);X.tail=g('tail',[0,HC.y-D.headR*.35,HC.z-D.headR*1.02],J.head);
  root.updateMatrixWorld(true);const all={...J,...X},bones=BN.map(n=>all[n]),skel=new THREE.Skeleton(bones);
  // 权重
  const arm=n=>(x,y)=>{const ey=D.shY-D.upArm,wy=ey-D.foreArm,b=D.arm[1]*.9,k=sm(ey+b,ey-b,y),w=sm(wy+.012,wy-.012,y);return[['sh'+n,1-k],['el'+n,k*(1-w)],['wr'+n,k*w]]};
  const leg=n=>(x,y)=>{const ky=h-D.thigh,b=D.leg[2]*1.0,k=sm(ky+b,ky-b,y);return[['hip'+n,1-k],['kn'+n,k]]};
  const tor=(x,y,z)=>{const k1=sm(sY-.07,sY+.07,y),k2=sm(cY-.09,cY+.07,y),lg=sm(h+.03,h-.12,y)*(z>0?.72:.4),l=sm(-.09,.09,x);const hp=(1-k1);return[['hips',hp*(1-lg)],['spine',k1*(1-k2)],['chest',k1*k2],['hipL',hp*lg*l],['hipR',hp*lg*(1-l)]].sort((a,b)=>b[1]-a[1])};
  const B=new Bld(),bag=new Bld(),apr=new Bld(),f=curve(D.torso),R=D.headR,F0=headFn(R,S.head||{}),F=(...d)=>F0(...d).add(HC),skin=S.skin;
  const ctx={D,J,B,bag,apr,f,R,F,HC,S,arm,leg,tor,h,sY,cY,skin};
  // 头、耳、鼻、脖子
  {const P=[],na=ev(42),nr=it(28);for(let r=0;r<=nr;r++)for(let i=0;i<na;i++){const t=clamp(r/nr*PI,.004,PI-.004),a=i/na*2*PI;P.push(F(Math.sin(t)*Math.sin(a),Math.cos(t),Math.sin(t)*Math.cos(a)))}
    const sk=lin(skin),bl=lin(skin).clone().lerp(lin(0xe0604a),S.blush??.42),st=lin(S.stubble||skin).clone(),dk=sk.clone().multiplyScalar(.86);
    B.add(grid(P,nr+1,na,true,true),skin,'head',{r:.58,vc:(x,y,z)=>{const dx=(x-HC.x)/R,dy=(y-HC.y)/R,dz=(z-HC.z)/R,c=sk.clone();const e=Math.exp(-((Math.abs(dx)-.56)**2+(dy+.32)**2)/.035)*(dz>0?1:0);c.lerp(bl,e*.8);if(S.stubble){const q=sm(-.28,-.5,dy)*sm(-.15,.2,dz)*(1-.75*Math.exp(-(dx*dx/.02+(dy+.45)**2/.004)));c.lerp(st,q*.55)}if(dy<-.8)c.lerp(dk,.4);return c}});
    for(const s of[1,-1]){const p=F(...dirYP(s*(PI/2+.06),-.1));B.add(ell(p,[R*.085,R*.2,R*.14],{rot:[.12,0,s*.12],s:12,t:9}),skin,'head',{r:.58});B.add(ell(p.clone().add(v3(s*R*.055,0,R*.03)),[R*.045,R*.12,R*.075],{rot:[.12,0,s*.12],s:8,t:6}),lin(skin).clone().lerp(lin(0xb0523f),.35).getHex(),'head',{r:.6})}
    const np=F(...dirYP(0,-.23));B.add(ell(np,[R*.095,R*.075,R*.1],{s:12,t:9}),lin(skin).clone().lerp(lin(0xe0705a),.16).getHex(),'head',{r:.5});
    B.add(loft([[D.shY-.01,D.neckR*1.15,D.neckR*1.1,0,D.nz*.6],[D.neckY,D.neckR,D.neckR,0,D.nz],[D.headY+R*.15,D.neckR*.95,D.neckR*.95,0,D.hz-.006]],{seg:16}),skin,(x,y)=>{const k=sm(D.neckY-.02,D.headY+.03,y);return[['chest',1-k],['head',k]]},{r:.6})}
  // 手：掌、拇指、并拢的四指
  for(const[s,n]of[[1,'L'],[-1,'R']]){const x=s*D.shX,wy=D.shY-D.upArm-D.foreArm,u=D.handL/.07,fy=wy-D.handL*1.32,W='wr'+n;
    B.add(loft([[wy+.03,.024*u,.026*u,x],[wy,.022*u,.026*u,x],[wy-.035*u,.0215*u,.037*u,x,.002],[wy-.07*u,.0205*u,.041*u,x,.002],[fy-.004,.0185*u,.0385*u,x,0,2.5]],{seg:14,sub:2}),skin,(a,y)=>{const k=sm(fy+.012*u,fy-.014*u,y);return[[W,1-k],['fg'+n,k]]},{r:.58});
    B.add(loft([[fy-.066*u,.012*u,.027*u,x-s*.007*u,.002,2.6],[fy-.045*u,.0148*u,.034*u,x-s*.003*u,.001,2.6],[fy-.015*u,.017*u,.0375*u,x,0,2.6],[fy+.006,.0175*u,.037*u,x,0,2.6]],{seg:14,sub:2}),skin,(a,y)=>{const k=sm(fy+.012*u,fy-.014*u,y);return[[W,1-k],['fg'+n,k]]},{r:.58});
    B.add(tube([v3(x,wy-.03*u,.022*u),v3(x-s*.008*u,wy-.058*u,.048*u),v3(x-s*.014*u,wy-.092*u,.053*u)],t=>lerp(.0165,.0125,t)*u,{seg:9,n:6}),skin,W,{r:.58})}
  dress(ctx);
  const body=B.mesh(skel);root.add(body);const mk=b=>{if(!b.ix.length)return null;const m=b.mesh(skel);root.add(m);return m};const bagM=mk(bag),aprM=mk(apr);
  // 脸
  const face=new Face(F0,R,S);face.mesh.position.set(HC.x,HC.y-D.headY,HC.z-D.hz);J.head.add(face.mesh);
  const C={root,name,j:J,fg:{L:X.fgL,R:X.fgR},tail:X.tail,mesh:body,skel,dim:{height:D.H,hipH:h,thigh:D.thigh,shin:D.shin,footH:D.footH,footL:D.footL,upArm:D.upArm,foreArm:D.foreArm,handL:D.handL,shoulderY:D.shY,shoulderW:D.shX*2,headR:R,eyeY:.98+1.04*Math.sin(S.eye?.pitch??-.07)}};
  for(const[s,n]of[[1,'L'],[-1,'R']]){const q=C['hand'+n]=new THREE.Group();q.name='hand'+n;q.position.set(-s*.014,-D.handL,.004);J['wr'+n].add(q)}
  C.back=new THREE.Group();C.back.position.set(0,lerp(cY,D.shY,.35)-cY,f(lerp(cY,D.shY,.35))[4]-f(lerp(cY,D.shY,.35))[2]-.01);J.chest.add(C.back);
  C.grip=(side,k)=>{if(side!=='R')X.fgL.rotation.z=-k*1.75;if(side!=='L')X.fgR.rotation.z=k*1.75};C.grip('both',.22);
  C.face=q=>face.set(q);C.face({});C.bag=v=>{if(bagM)bagM.visible=!!v};C.apron=v=>{if(aprM)aprM.visible=!!v};
  // 胸口的光
  const gy=lerp(cY,D.shY,S.glowK??.5),gz=zOn(f,0,gy)+(S.glowOff??.012),gp=C.glowPos=new THREE.Group();gp.position.set(0,gy-cY,gz);J.chest.add(gp);
  const am=new THREE.Color(0xffb45a),core=new THREE.Mesh(new THREE.SphereGeometry(.019,14,10),new THREE.MeshBasicMaterial({color:0xffffff,fog:false}));gp.add(core);
  const hm=new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,uniforms:{c:{value:am.clone()},k:{value:0},s:{value:.3}},vertexShader:`uniform float s;varying vec2 u;varying float f;void main(){u=position.xy*2.;vec4 m=modelViewMatrix*vec4(0.,0.,0.,1.);vec3 n=normalize((modelViewMatrix*vec4(0.,0.,1.,0.)).xyz);float d=length(m.xyz);f=smoothstep(-.3,.35,dot(n,-m.xyz/d));m.xy+=position.xy*2.*s;vec4 p=projectionMatrix*m;vec4 q=projectionMatrix*vec4(m.xyz*(1.-.2/max(d,.3)),1.);gl_Position=vec4(p.xy,q.z/q.w*p.w,p.w);}`,
    fragmentShader:`uniform vec3 c;uniform float k;varying vec2 u;varying float f;void main(){float r=length(u);if(r>1.)discard;float a=(exp(-r*r*7.)*.55+exp(-r*r*60.)*1.1)*(1.-r)*(1.-r*.4);gl_FragColor=vec4(c*a*k*f,a*k*f);}`});
  const halo=new THREE.Mesh(new THREE.PlaneGeometry(1,1),hm);halo.frustumCulled=false;halo.renderOrder=5;gp.add(halo);
  let pl=null;if(o.light!==false){pl=new THREE.PointLight(0xffb468,0,2.6,1.9);pl.position.set(0,.03,.2);gp.add(pl)}
  C.light=pl;C.setGlow=v=>{C.glow=v;const on=v>.002;core.visible=halo.visible=on;const q=Math.max(0,v);core.scale.setScalar(.38+.72*Math.min(1.2,Math.sqrt(q)));core.material.color.copy(am).lerp(new THREE.Color(1,.86,.6),clamp(q*.5)).multiplyScalar(.75+2.4*q);hm.uniforms.k.value=.3*Math.min(1,q*12)+q*.85;if(!on)hm.uniforms.k.value=0;hm.uniforms.s.value=.11+.32*Math.sqrt(q);if(pl){pl.intensity=.34*q;}};C.setGlow(0);
  return C}

// ---------- 衣服零件 ----------
const SIDES=[[1,'L'],[-1,'R']];
function sleeves(c,col,o={}){const {D,B,arm}=c,[r0,r1,r2,r3]=D.arm,k=o.k||1;for(const[s,n]of SIDES){const x=s*D.shX,ey=D.shY-D.upArm,wy=ey-D.foreArm,end=o.short?ey+D.upArm*(o.short===true?.35:o.short):wy+.012;
  const K=o.short<0?[[end,r1*1.24*k],[end+.018,r1*1.3*k],[end+.04,r1*1.2*k],[ey,r1*1.08*k],[ey+D.upArm*.25,r1*1.05*k],[ey+D.upArm*.5,r1*1.05*k],[D.shY-.055,r0*1.0*k],[D.shY-.016,r0*.94*k],[D.shY+r0*.16,r0*.7*k]]:o.short?[[end,r1*1.12*k],[D.shY-.06,r0*1.0*k],[D.shY-.016,r0*.94*k],[D.shY+r0*.16,r0*.7*k]]:[[end,r3*1.02*k,r3*1.05*k],[wy+D.foreArm*.4,r2*1.02*k],[ey,r1*k],[ey+D.upArm*.5,r1*1.05*k],[D.shY-.055,r0*1.0*k],[D.shY-.016,r0*.94*k],[D.shY+r0*.16,r0*.7*k]];
  B.add(loft(K.map(q=>[q[0],q[1],q[2]??q[1],x-s*r0*.42*Math.pow(clamp((q[0]-D.shY+.055)/(.055+r0*.16)),1.3)]),{seg:16,sub:2,bot:'fold',cap:.55}),typeof col==='function'?(a,y,z,q)=>col(a,y,z,s,x,Math.abs(q-(s>0?PI/2:PI*1.5))):col,arm(n));
  if(o.short){B.add(loft([[wy-.004,.025*D.handL/.07,.027*D.handL/.07,x],...(o.short<0?[[wy+D.foreArm*.5,r3*1.02,r3*1.02,x],[end+.02,r2*.98,r2*.98,x]]:[[wy+D.foreArm*.5,r3*.88,r3*.88,x],[ey,r2*.86,r2*.86,x],[end+.04,r1*.9,r1*.9,x]])],{seg:14}),c.skin,arm(n),{r:.6})}
  else{B.add(ell([x,ey,0],[r1*.95*k,r1*.95*k,r1*.95*k]),typeof col==='function'?col(x+s*.05,ey,0,s,x,1.5):col,'el'+n);
    if(o.cuff)B.add(loft([[wy+.002,r3*1.06*k,r3*1.08*k,x],[wy+.016,r3*1.13*k,r3*1.15*k,x],[wy+.034,r3*1.1*k,r3*1.12*k,x]],{seg:16,sub:2,bot:'fold',top:'fold'}),o.cuff,arm(n))}}}
function trousers(c,col,o={}){const {D,B,leg,h}=c,[r0,r1,r2,r3,r4]=D.leg,ky=h-D.thigh;const hem=D.footH+(o.up||.0);B.add(loft([[h-.075,D.hipX+r0*.55,r0*1.05],[h-.02,D.hipX+r0*.74,r0*1.14],[h+.05,D.hipX+r0*.72,r0*1.14],[h+.1,D.hipX+r0*.55,r0*1.0]],{seg:22,cap:.6}),col,'hips');
  for(const[s,n]of SIDES){const x=s*D.hipX;B.add(loft([[hem,r4,r4*1.08,x,-.004],[hem+.06,r4*.93,r4*1.0,x,-.004],[ky-D.shin*.35,r3*1.03,r3*1.07,x,-.006],[ky,r2,r2,x],[ky+D.thigh*.45,r1,r1*1.02,x],[h-.05,r0*.99,r0*1.06,x],[h,r0*.96,r0*1.04,x]],{seg:18,sub:3,bot:'fold'}),typeof col==='function'?(a,y,z,q)=>col(a,y,z,s,x,Math.abs(q-(s>0?PI/2:PI*1.5))):col,leg(n));
    B.add(ell([x,ky,.002],[r2*.95,r2*.95,r2*.95]),typeof col==='function'?col(x,ky,.05,s,x,1.5):col,'kn'+n);if(o.hem)B.add(loft([[hem-.001,r4*1.05,r4*1.13,x,-.004],[hem+.012,r4*1.09,r4*1.17,x,-.004],[hem+.028,r4*1.03,r4*1.1,x,-.004]],{seg:18,sub:2,bot:'fold',top:'fold'}),o.hem,leg(n))}}
function shoes(c,up,sole,o={}){const {D,B}=c,L=D.footL,w=D.footW,fh=D.footH;for(const[s,n]of SIDES){const x=s*D.hipX,z=L*.2,sh=o.sole||.026;
  B.add(loft([[.004,w*.98,L*.49,x,z,2.35],[sh*.5,w*1.06,L*.515,x,z,2.35],[sh,w*1.03,L*.505,x,z,2.35]],{seg:22,sub:2,bot:'flat',top:'flat'}),sole,'an'+n,{r:.8});
  B.add(loft([[sh-.004,w*.99,L*.485,x,z,2.25],[sh+fh*.32,w*.97,L*.465,x,z*.97,2.2],[sh+fh*.62,w*.86,L*.38,x,z*.66,2.1],[fh+.012,w*.7,L*.24,x,z*.14],[fh+.036,w*.64,L*.195,x,-.004]],{seg:22,sub:3,bot:'flat',top:'fold'}),o.toe?(a,y,q)=>q>z+L*.27?o.toe:up:up,'an'+n,{r:o.r??.7});
  B.add(loft([[fh-.02,w*.62,w*.72,x,-.004],[fh+.05,w*.58,w*.66,x,-.004],[fh+.12,w*.6,w*.68,x,-.004]],{seg:12,sub:2}),o.sock||0xe8e6e0,'kn'+n);
  if(o.lace)for(let i=0;i<3;i++){const y=sh+fh*(.5+.17*i),zz=z+L*(.17-.075*i);B.add(tube([v3(x-w*.42,y+.002,zz),v3(x,y+.011,zz+.004),v3(x+w*.42,y+.002,zz)],.0038,{seg:6,n:6}),o.lace,'an'+n)}}}
function collar(c,col,o={}){const {D,B,f}=c,{hh=.035,gap=.3,pt=.3,off=.008,rise=.014}=o,yT=f.K[f.K.length-1][0],tr=Math.max(f(yT)[1]*.98,D.neckR*1.1),na=it(30,12),P=[];
  const ring=(a,r,y)=>v3(Math.sin(a)*r,y,f(yT)[4]+Math.cos(a)*r);const N=[-1,...Array(na+1).keys(),na+1],rows=8;
  for(let k=0;k<rows;k++)for(const i of N){const e=i<0||i>na,a=lerp(gap,2*PI-gap,clamp(i/na)),fa=Math.min(a,2*PI-a),bk=(1-Math.cos(a))/2,rs=rise*(.35+.65*bk)-.004,dr=hh*(.62+(.35+pt*1.5)*Math.exp(-(((fa-gap)/.5)**2))),q=e?.0:1;
    P.push(k===0?ring(a,D.neckR*1.02,yT-.02):k===1?ring(a,D.neckR*1.06+(tr-D.neckR)*.3,yT+rs*.7*q):k===2?ring(a,lerp(D.neckR,tr,.75)+.003,yT+rs*q):k===3?ring(a,tr+.006*q,yT+rs*.55*q):on(f,a,yT-dr*[.3,.68,1,1.0][k-4],k===7||e?-.002:off))}
  B.add(grid(P,rows,N.length,false,true),col,'chest')}
// 西装/外套驳领：贴着衣面的一条
function lapel(c,fc,op,y0,y1,w,col,off=.008){for(const s of[1,-1]){const W=y=>{const t=(y-y0)/(y1-y0);return .03+w*sm(0,.62,t)*(1-.4*sm(.82,1,t))};c.B.add(shell(fc,{y0,y1,a0:s>0?y=>op(y)-.02:y=>-(op(y)+W(y)),a1:s>0?y=>op(y)+W(y):y=>-(op(y)-.02),off,th:.007,na:6,ny:18}),col,c.tor)}}
function pocket(c,a,y,w,hh,col,skin,o={}){const f=o.f||c.f;c.B.add(shell(f,{y0:y-hh/2,y1:y+hh/2,a0:a-w/2,a1:a+w/2,off:o.off??.001,th:o.th??.006,na:6,ny:5}),col,skin||c.tor)}
function zip(c,y0,y1,col,o={}){const {f,B,tor}=c,P=[];for(let i=0;i<=8;i++){const y=lerp(y0,y1,i/8);P.push(on(f,o.a||0,y,o.off??.002))}B.add(tube(P,[o.w||.006,o.th||.005].length?(()=>[o.w||.006,o.th||.005]):.005,{seg:8,n:16,up:v3(0,0,1),p:2.6}),col,tor)}
const solveTop=(f,x)=>{let y=f.K[f.K.length-1][0];for(let i=0;i<200&&f(y)[1]<x;i++)y-=.002;return y};
function strap(b,c,s,col,o={}){const {f,D}=c,x0=(o.x||.58)*f(D.shY-.08)[1],yT=solveTop(f,x0*1.02),lo=o.lo??c.cY-.02,P=[];for(let i=0;i<=16;i++){const q=i/16*2-1,y=yT-(yT-lo)*q*q,x=lerp(x0,(o.x1||.86)*f(y)[1],sm(.45,1,Math.abs(q)));P.push(v3(s*Math.min(x,f(y)[1]*.985),y,zOn(f,Math.min(x,f(y)[1]*.985),y,q>0?1:-1)))}
  const ctr=v3(0,yT-.12,0),N=P.map(p=>p.clone().sub(ctr).multiply(v3(.7,1,1.2)).normalize());P.forEach((p,i)=>p.addScaledVector(N[i],o.off??.0155));b.add(tube(P,()=>[o.w||.017,o.th||.006],{seg:10,n:30,p:2.8,up:(t)=>N[Math.round(t*16)]}),col,'chest')}
function backpack(c,o){const {bag,f,D,cY}=c,W=o.w,Hh=o.h,dp=o.d,yb=o.y,zc=f(cY+.05)[4]-f(cY+.05)[2]-dp*.88-.012,p=3.4;
  bag.add(loft([[yb,W*.86,dp*.86,0,zc,p],[yb+Hh*.1,W*.98,dp*.98,0,zc,p],[yb+Hh*.45,W,dp,0,zc,p],[yb+Hh*.8,W*.94,dp*.9,0,zc+.004,3],[yb+Hh,W*.72,dp*.62,0,zc+.012,2.6]],{seg:28,sub:3,cap:.45}),o.col,'chest');
  if(o.pocket)bag.add(loft([[yb+Hh*.1,W*.72,dp*.5,0,zc-dp*.72,3],[yb+Hh*.28,W*.76,dp*.55,0,zc-dp*.74,3],[yb+Hh*.46,W*.7,dp*.5,0,zc-dp*.7,3]],{seg:20,sub:3,cap:.35}),o.pocket,'chest');
  if(o.pocket)bag.add(tube([v3(-W*.6,yb+Hh*.5,zc-dp*1.12),v3(0,yb+Hh*.515,zc-dp*1.2),v3(W*.6,yb+Hh*.5,zc-dp*1.12)],.004,{seg:6,n:8}),o.zip||0x333333,'chest');
  if(o.band)bag.add(loft([[yb+Hh*.6,W*1.012,dp*1.015,0,zc,p],[yb+Hh*.67,W*1.0,dp*1.0,0,zc,p]],{seg:28,sub:1,top:'fold',bot:'fold'}),o.band,'chest',{r:.4});
  if(o.lid)bag.add(torus(v3(0,yb+Hh+.02,zc+.01),W*.22,.007,v3(0,0,1),{arc:PI}),o.lid,'chest');
  for(const s of[1,-1])strap(bag,c,s,o.strap||o.col,{w:o.sw,lo:o.lo})}
const hemBand=(c,y0,y1,col,k=1.02)=>{const a=c.f(y0),b=c.f(y1);c.B.add(loft([[y0-.004,a[1]*k*.98,a[2]*k*.98,0,a[4]],[(y0+y1)/2,(a[1]+b[1])/2*k*1.012,(a[2]+b[2])/2*k*1.012,0,(a[4]+b[4])/2],[y1,b[1]*k,b[2]*k,0,b[4]]],{seg:28,sub:2,top:'fold',bot:'fold'}),col,c.tor)};
const torso=(c,col,o={})=>c.B.add(loft(c.f,{seg:o.seg||28,sub:3,bot:'fold',top:'flat'}),col,c.tor);
function glasses(c,col,r=.27,o={}){const {R,F,B,S}=c,ey=(S.eye?.yaw||.4),ep=(S.eye?.pitch??-.07);const Q=[];for(const s of[1,-1]){const d=dirYP(s*ey*1.04,ep-.01),p=F(...d).addScaledVector(v3(...d),R*.085);Q.push(p);const n=v3(d[0]*.55,d[1]*.4,1);B.add(torus(p,R*r,R*.024,n,{s:26,t:7,sc:o.sq?[1.12,.82,1]:[1,1,1]}),col,'head',{r:.3});
    const e=F(...dirYP(s*(PI/2),.02)).add(v3(s*.004,0,0));B.add(tube([p.clone().add(v3(s*R*r*.96,R*.05,-R*.05)),v3(e.x+s*.004,p.y+R*.08,lerp(p.z,e.z,.5)),e],.0035,{seg:6,n:8}),col,'head',{r:.3})}
  const m=Q[0].clone().add(Q[1]).multiplyScalar(.5);B.add(tube([Q[0].clone().add(v3(-R*r*.96,R*.03,.002)),m.clone().add(v3(0,R*.07,R*.03)),Q[1].clone().add(v3(R*r*.96,R*.03,.002))],.0036,{seg:6,n:8}),col,'head',{r:.3})}
// 发型：edge 由 正面/鬓角/耳上/后颈 四个极角光滑连
const edge4=(fr,te,ear,na)=>{const K=[[0,fr],[.62,te],[1.35,ear],[1.95,lerp(ear,na,.7)],[PI,na]];return ph=>{const a=Math.min(ph,2*PI-ph);let i=0;while(i<3&&a>K[i+1][0])i++;return lerp(K[i][1],K[i+1][1],smooth((a-K[i][0])/(K[i+1][0]-K[i][0])))}};
const hair=(c,e,th,col,o)=>c.B.add(hairCap(c.F,e,th,o),col,'head',{r:o?.r??.5});
const dot=(b,p,n,r,col,sk)=>b.add(ell(p,[r,r,r*.25],{dir:n,s:7,t:3}),col,sk);
function tuft(c,yaw,pit,len,r,bend,col,tp=.6){const d=v3(...dirYP(yaw,pit)),p=c.F(d.x,d.y,d.z),q=p.clone().addScaledVector(d,len).add(v3(...bend));c.B.add(tube([p.clone().addScaledVector(d,-.02),p.clone().lerp(q,.5).addScaledVector(d,len*.18),q],t=>[r*(1-t*tp),r*.7*(1-t*tp)],{seg:9,n:7}),col,'head',{r:.5})}

// ---------- 五个主角 ----------
const HERO={
 kid:{body:'kid',skin:SKIN.kid,hairCol:0x1b1614,blush:.55,head:{w:1.0,h:1.0,jaw:.1,cheek:.075},eye:{w:.145,h:.2,yaw:.42,pitch:-.13},browY:.33,browT:.028,browW:.15,mouthP:-.56,glowK:.42,
  dress(c){const {D,B,f,tor,h}=c,BL=0x2f66bd,WH=0xf1f2ee,DK=0x234f96,yS=c.cY+.06;
   trousers(c,(x,y,z,s,cx,q)=>s&&q<.42?WH:BL,{hem:DK});shoes(c,0xe2574b,0xf4f3ee,{lace:0xf4f3ee});
   torso(c,(x,y,z)=>y>yS+.028?BL:y>yS?0xe0483c:WH);hemBand(c,.462,.49,DK);sleeves(c,(x,y,z,s,cx,q)=>q<.62?WH:BL,{cuff:DK,k:1.04});
   zip(c,.475,.862,0xb9c1ca,{w:.006,off:.0065});collar(c,WH,{r:1.42,hh:.036,gap:.3,pt:.35,dip:.008,th:.008});
   pocket(c,.75,.56,.42,.045,0xdfe3e6);pocket(c,-.75,.56,.42,.045,0xdfe3e6);
   // 红领巾不做（避免指向），锅盖头
   hair(c,edge4(1.24,1.2,1.62,1.9),(ph,t)=>.012+.02*Math.pow(t,1.6)+.004*Math.sin(ph*2+1)*t,0x1b1614,{nr:18});hair(c,edge4(1.05,1.1,1.75,2.3),()=>.004,0x2a2220,{nr:10,na:36});
   tuft(c,2.7,1.35,.05,.016,[.022,.0,-.012],0x1b1614,.8);
   backpack(c,{w:.128,h:.31,d:.078,y:.515,col:0xf28a22,pocket:0xe06f14,zip:0xffd9a0,strap:0xd9660f,sw:.017,lid:0xd9660f,band:0xfff1d2})}},
 student:{body:'student',skin:SKIN.student,hairCol:0x231c1a,blush:.25,head:{w:.93,h:1.07,jaw:.11,cheek:.03},eye:{w:.105,h:.15,yaw:.39,pitch:-.07},browY:.34,browT:.03,mouthP:-.52,glowK:.42,glowOff:.012,
  dress(c){const {D,B,f,tor,h,R}=c,G=0x2f5d46,GD=0x254a38,GL=0x3d7458;trousers(c,0x4a4f5c,{hem:0x3d424e});shoes(c,0xe9e6de,0xf5f3ee,{lace:0x9aa3ae});
   torso(c,G);hemBand(c,.795,.845,GD,1.03);sleeves(c,G,{cuff:GD,k:1.08});
   // 袋鼠兜、抽绳、帽兜
   B.add(shell(f,{y0:.875,y1:1.0,a0:y=>-lerp(.98,.62,sm(.9,1.0,y)),a1:y=>lerp(.98,.62,sm(.9,1.0,y)),off:.001,th:.009,na:16,ny:8}),GL,tor);
   {const P=[];for(let i=0;i<=16;i++){const a=lerp(-2.75,2.75,i/16)+PI;P.push(v3(Math.sin(a)*(.078+.028*(1-Math.cos(a))/2),D.neckY-.012+.026*(1-Math.cos(a))/2-.022*(1+Math.cos(a))/2,D.nz-.006+Math.cos(a)*(.082+.03*(1-Math.cos(a))/2)))}B.add(tube(P,t=>{const k=Math.sin(t*PI);return[.02+.018*k,.016+.02*k*k]},{seg:12,n:36,up:(t,q)=>v3(q.x,.05,q.z-D.nz)}),GL,'chest');
    B.add(ell([0,D.neckY-.05,-.128],[.105,.075,.042]),G,'chest');for(const s of[1,-1]){const a=on(f,s*.24,1.375,.012),b=on(f,s*.2,1.24+(s>0?.02:0),.008);B.add(tube([a,a.clone().lerp(b,.5).add(v3(0,0,.004)),b],.0042,{seg:6,n:8}),0xe6e2d6,'chest');B.add(ell(b,[.006,.011,.006],{s:8,t:6}),0xc9c4b6,'chest')}}
   // 一头整块的乱发
   const z=(ph,k,p)=>Math.abs(((ph*k/PI+p)%1+1)%1*2-1);const E=edge4(1.0,1.12,1.6,2.12);hair(c,ph=>E(ph)+(ph<1.1||ph>5.2?.26*z(ph,2.6,.18)-.02:.09*z(ph,3,.3)),(ph,t)=>.024+.011*Math.sin(ph*3+1.2+t*2)*Math.sin(t*PI)+.018*Math.pow(Math.abs(Math.sin(ph*2.5+t*2.2+.6)),2.2)*Math.sin(t*PI*.95)+.010*Math.sin(t*PI*.9),0x231c1a,{nr:18,na:60});
   tuft(c,2.5,1.2,.062,.024,[.03,.004,-.022],0x231c1a,.85);tuft(c,-2.7,1.05,.055,.026,[-.03,-.004,-.024],0x231c1a,.85);tuft(c,1.5,.5,.03,.032,[.03,-.02,0],0x231c1a,.8);
   glasses(c,0x2b2524,.265);
   backpack(c,{w:.15,h:.42,d:.082,y:.9,col:0x7d838c,pocket:0x6a707a,zip:0x3a3e45,strap:0x565b64,sw:.019,lid:0x565b64})}},
 girl:{body:'girl',skin:SKIN.girl,hairCol:0x2a1a16,blush:.4,head:{w:.94,h:1.03,jaw:.13,cheek:.045},eye:{w:.125,h:.175,yaw:.41,pitch:-.09},browY:.33,browT:.022,mouthP:-.54,lip:.024,glowK:.48,glowOff:.014,
  dress(c){const {D,B,bag,f,tor,h,R,F,HC}=c,NV=0x27375c,CO=0xd3c8b6,CD=0xbcae98,WH=0xf6f3ec;trousers(c,NV,{});shoes(c,0x2a211f,0x18120f,{sole:.018,r:.35,sock:0xe9c5ab});
   torso(c,(x,y,z)=>y<.862?NV:WH);hemBand(c,.845,.872,0x4a2f22,1.012);B.add(ell(on(f,0,.86,.008),[.013,.012,.004]),0xd8b56a,'hips',{r:.3});
   // 米色外套：敞怀，肩线、翻领、下摆、口袋
   const yT=1.268,yB=.745,fc=curve([[.70,.176,.148],[.80,.166,.14],[.9,.146,.122],[1.0,.13,.11],[1.1,.137,.115],[1.18,.153,.115],[1.24,.167,.103],[1.27,.143,.091],[1.295,.098,.078],[1.32,.056,.056]]),op=y=>lerp(.62,.3,sm(.85,1.05,y))+.42*sm(1.12,1.27,y);
   B.add(shell(fc,{y0:yB,y1:yT+.018,a0:op,a1:y=>2*PI-op(y),off:.0,th:.008,na:40,ny:24}),CO,tor);
   lapel(c,fc,op,.99,1.296,.36,CD);for(const s of[1,-1]){
     pocket(c,s*1.12,.86,.5,.022,CD,tor,{f:fc,off:.008,th:.007});B.add(ell(on(fc,s*(op(.95)+.12),.955,.012),[.007,.007,.004]),0x7d5f3e,tor)}
   {const P=[];for(let i=0;i<=12;i++){const a=lerp(.95,2*PI-.95,i/12);P.push(v3(Math.sin(a)*.062,1.303+(1-Math.cos(a))*.004,Math.cos(a)*.064))}B.add(tube(P,()=>[.02,.007],{seg:10,n:22,p:2.6,up:(t,q)=>v3(q.x,.03,q.z)}),CD,'chest')}
   sleeves(c,CO,{cuff:CD,k:1.12});for(const[s,n]of SIDES)B.add(loft([[D.shY-D.upArm-D.foreArm-.008,.034,.036,s*D.shX],[D.shY-D.upArm-D.foreArm+.01,.034,.036,s*D.shX]],{seg:14,sub:1,bot:'fold',top:'fold'}),WH,'el'+n);
   collar(c,WH,{r:1.36,hh:.034,gap:.24,pt:.6,th:.006,dip:.012});for(let i=0;i<4;i++)B.add(ell(on(f,0,1.22-i*.085,.002),[.0055,.0055,.003],{s:8,t:6}),0xd6cfc0,tor);
   // 头发：侧分、鬓边包耳、低马尾
   const E=edge4(.92,1.2,1.78,2.1);hair(c,ph=>{const a=ph>PI?ph-2*PI:ph;return E(ph)-.12*Math.exp(-((a+.28)**2)/.02)+.1*Math.exp(-((a-.35)**2)/.12)},(ph,t)=>{const a=ph>PI?ph-2*PI:ph;return .017+.009*Math.sin(t*PI)-.007*Math.exp(-((a+.28)**2)/.012)*sm(.15,.6,t)+.006*Math.exp(-((Math.abs(a)-1.1)**2)/.12)*t},0x2a1a16,{na:60,nr:18});
   const t0=v3(0,HC.y-R*.42,HC.z-R*.96),tl=[t0,t0.clone().add(v3(0,-.012,-.05)),t0.clone().add(v3(0,-.09,-.082)),t0.clone().add(v3(0,-.19,-.07)),t0.clone().add(v3(0,-.26,-.045))];
   B.add(tube(tl,t=>{const k=.022+.026*Math.sin(Math.min(1,t*1.25)*PI*.72);return[k*(1-.55*sm(.7,1,t))*1.12,k*(1-.6*sm(.7,1,t))*.8]},{seg:14,n:20,up:v3(0,0,-1)}),0x2a1a16,'tail',{r:.45});B.add(torus(t0.clone().add(v3(0,-.004,-.018)),.022,.008,v3(0,-.25,-1)),0xb5473c,'head');
   // 帆布斜挎包
   {const zb=-.175,x=-.075;bag.add(loft([[.80,.098,.034,x,zb,3.4],[.83,.112,.043,x,zb,3.4],[.95,.116,.04,x,zb,3.4],[1.05,.113,.03,x,zb,3.4]],{seg:26,sub:3,top:'fold',cap:.4}),(X,y)=>y<.862?0x9c7a52:0xe9dfc8,'spine');bag.add(tube([v3(x-.105,1.045,zb),v3(x,1.052,zb-.033),v3(x+.105,1.045,zb)],.005,{seg:6,n:10}),0x9c7a52,'spine');
    const P=[[x+.1,1.04,zb+.006],[.045,1.17,-.125],[.085,1.268,-.07],[.092,1.302,.0],[.074,1.27,.085],[.02,1.17,.128],[-.07,1.03,.125],[-.142,.95,.03],[-.165,.98,-.09],[x-.1,1.04,zb+.004]].map(p=>v3(...p)),ct=v3(0,1.12,0);bag.add(tube(P,()=>[.012,.0045],{seg:8,n:40,p:2.8,up:(t,q)=>q.clone().sub(ct)}),0x9c7a52,(X,y)=>{const k=sm(1.0,1.12,y);return[['spine',1-k],['chest',k]]})}}},
 dad:{body:'dad',skin:SKIN.dad,hairCol:0x1e1a19,stubble:0x6f6058,blush:.25,head:{w:1.0,h:1.03,jaw:.07,cheek:.035},eye:{w:.1,h:.135,yaw:.38,pitch:-.05},browY:.3,browT:.042,browW:.19,mouthP:-.52,glowK:.5,glowOff:.014,
  dress(c){const {D,B,f,tor,h,R,F}=c,BR=0x5a3f2c,BD=0x452f20,BL=0x6d4e37,GR=0x74777c;trousers(c,GR,{hem:0x65686d});shoes(c,0x33291f,0x17120f,{lace:0x6b5a48,r:.45});
   torso(c,BR);hemBand(c,.725,.83,BD,1.085);sleeves(c,BR,c.S.rolled?{short:-.2,k:1.05}:{cuff:BD,k:1.05});
   // 夹克：敞开的领口露出蓝格衫，拉链、胸袋、斜插袋、肩章缝
   B.add(shell(f,{y0:1.05,y1:1.378,a0:y=>-lerp(.02,.5,sm(1.05,1.33,y)),a1:y=>lerp(.02,.5,sm(1.05,1.33,y)),off:.001,th:.003,na:20,ny:22}),(x,y)=>{const i=Math.floor(y*75)%4===0,j=Math.floor((x+1)*75)%4===0;return i&&j?0x48607f:i||j?0x6d86a4:0x9fb4ca},tor);
   for(const s of[1,-1]){const P=[];for(let i=0;i<=8;i++){const y=lerp(1.04,1.34,i/8);P.push(on(f,s*(lerp(.02,.5,sm(1.05,1.33,y))+.03),y,.006))}B.add(tube(P,()=>[.008,.006],{seg:8,n:16,p:2.6,up:(t,q)=>v3(q.x,.1,q.z)}),BL,'chest');
     pocket(c,s*.72,1.13,.36,.085,BL,tor,{th:.007});pocket(c,s*.72,1.17,.4,.026,BD,tor,{off:.006,th:.006});B.add(ell(on(f,s*.72,1.165,.016),[.006,.006,.004]),0xb8a07c,'chest',{r:.35});
     {const P2=[on(f,s*.95,.93,.004),on(f,s*.8,.85,.005)];B.add(tube([P2[0],P2[0].clone().lerp(P2[1],.5),P2[1]],.007,{seg:6,n:6}),BD,tor)}}
   zip(c,.745,1.06,0xc2a878,{w:.006,off:.003});collar(c,BL,{hh:.06,gap:.55,pt:.3,off:.016,rise:.012});collar(c,0x9fb4ca,{hh:.03,gap:.2,pt:.5,off:.008,rise:.02});
   // 寸头，发际线略高，两鬓推短
   const E=edge4(.84,.98,1.42,2.0);hair(c,ph=>{const a=Math.min(ph,2*PI-ph);return E(ph)+.1*Math.exp(-(a*a)/.05)+.12*Math.exp(-((a-1.18)**2)/.012)},(ph,t)=>.0135*(1-.62*sm(.55,1,t))+.006*Math.cos(ph)*Math.sin(t*PI)*.7,0x26211f,{nr:16,r:.85});
   // 工装裤皮带露一点、手表
   {const wy=D.shY-D.upArm-D.foreArm;B.add(loft([[wy-.012,.031,.034,D.shX],[wy-.001,.032,.035,D.shX]],{seg:14,sub:1,top:'fold',bot:'fold'}),0x2a211c,'wrL');B.add(ell([D.shX+.031,wy-.007,.0],[.006,.014,.015]),0xc9ccd0,'wrL',{r:.25})}}},
 aunt:{body:'aunt',skin:SKIN.aunt,hairCol:0x2b2625,blush:.62,head:{w:1.03,h:.99,jaw:.06,cheek:.085},eye:{w:.105,h:.14,yaw:.4,pitch:-.06},browY:.29,browT:.026,mouthP:-.54,glowK:.5,glowOff:.026,
  dress(c){const {D,B,apr,f,tor,h,R,F,HC}=c,BLU=0x8494a8,RED=0xc63a30,RD=0xa32a24,PU=0x7650a8,CR=0xf0e2c6;trousers(c,0x3a3f4d,{});shoes(c,0x23283a,0xe4ddd0,{sock:0xc9574c,sole:.02});
   torso(c,BLU);hemBand(c,.588,.612,0x707f93);sleeves(c,BLU,{k:1.0});collar(c,0x9aa9bb,{r:1.26,hh:.036,gap:.3,pt:.25,th:.008,dip:.01});
   // 紫底碎花袖套：两头松紧
   for(const[s,n]of SIDES){const x=s*D.shX,ey=D.shY-D.upArm,wy=ey-D.foreArm,r=D.arm[2];B.add(loft([[wy+.012,r*.93,r*.95,x],[wy+.03,r*1.16,r*1.17,x],[wy+D.foreArm*.5,r*1.2,r*1.2,x],[ey-.03,r*1.2,r*1.2,x],[ey+.012,r*1.24,r*1.24,x],[ey+.035,r*1.1,r*1.1,x]],{seg:18,sub:3,top:'fold',bot:'fold'}),PU,c.arm(n));
     B.add(ell([x,ey,0],[r*1.16,r*1.16,r*1.16]),PU,'el'+n);for(let i=0;i<22;i++){const a=i*2.4,y=lerp(wy+.035,ey-.04,(i+.5)/22),d=v3(Math.sin(a),0,Math.cos(a));dot(B,v3(x+d.x*r*1.195,y,d.z*r*1.195),d,.0075,i%3?0xf3dcec:0xffd873,'el'+n)}}
   // 红围裙：围兜 + 下摆 + 口袋 + 系带
   const fa=curve([[.36,.246,.226,0,.012],[.46,.236,.216,0,.01],[.59,.226,.206,0,.004],[.68,.226,.205],[.78,.222,.203,0,.008],[.92,.209,.193,0,.012],[1.03,.205,.168,0,.006],[1.1,.214,.141],[1.135,.178,.118],[1.165,.12,.093]]);
   const ap=(x,y,z)=>{const q=tor(x,y,z),lw=.8*sm(h+.0,h-.2,y),l=sm(-.1,.1,x);return y<h?[['hips',1-lw],['hipL',lw*l],['hipR',lw*(1-l)]]:q};
   const wd=y=>y<.8?1.28:lerp(1.28,.6,sm(.8,.94,y));apr.add(shell(fa,{y0:.40,y1:1.075,a0:y=>-wd(y),a1:wd,off:.004,th:.008,na:26,ny:26}),RED,ap);
   apr.add(shell(fa,{y0:.60,y1:.715,a0:-.52,a1:.52,off:.011,th:.008,na:14,ny:6}),RD,ap);apr.add(shell(fa,{y0:.703,y1:.722,a0:-.54,a1:.54,off:.017,th:.004,na:14,ny:2}),0xf2c14e,ap);
   apr.add(shell(fa,{y0:1.058,y1:1.082,a0:-.62,a1:.62,off:.009,th:.005,na:12,ny:2}),0xf2c14e,'chest');
   {const P=[];for(let i=0;i<=20;i++){const a=lerp(1.2,2*PI-1.2,i/20);P.push(on(f,a,.81,.01))}apr.add(tube(P,()=>[.011,.005],{seg:8,n:30,p:2.8,up:(t,q)=>v3(q.x,0,q.z)}),RD,tor);for(const s of[1,-1]){apr.add(tube([v3(0,.81,-.205),v3(s*.045,.835,-.228),v3(s*.06,.80,-.226),v3(0,.81,-.212)],()=>[.009,.004],{seg:7,n:14,up:v3(0,0,-1)}),RD,'spine');apr.add(tube([v3(0,.81,-.21),v3(s*.025,.75,-.226),v3(s*.034,.68,-.228)],()=>[.01,.004],{seg:7,n:10,up:v3(0,0,-1)}),RD,'hips')}
    for(const s of[1,-1]){const q=[];for(let i=0;i<=10;i++){const t=i/10,y=lerp(1.07,1.158,t);q.push(on(f,s*lerp(.55,1.05,t),y,.009+.006*t))}apr.add(tube([...q,on(f,s*1.4,1.166,.016),on(f,s*2.0,1.168,.014),on(f,s*2.7,1.166,.013),on(f,PI,1.165,.013)],()=>[.009,.0045],{seg:7,n:26,p:2.6,up:(t,p)=>v3(p.x,.12,p.z+.01)}),RD,'chest')}}
   // 头巾包着发髻，额前露一点头发
   hair(c,edge4(1.02,1.16,1.6,2.05),()=>.008,0x2b2625,{nr:10,na:40});
   const E=edge4(.82,.98,1.42,1.98),th=(ph,t)=>.02+.006*Math.sin(ph*7)*t*(ph>2&&ph<4.3?1:.25)+.004*Math.sin(t*PI);hair(c,E,th,CR,{na:52,nr:16,r:.85});
   const bn=HC.clone().add(v3(0,R*.72,-R*.78));B.add(ell(bn,[R*.5,R*.44,R*.46],{rot:[-.7,0,0],s:20,t:14}),CR,'head',{r:.85});B.add(torus(bn.clone().add(v3(0,-R*.17,R*.17)),R*.43,.009,v3(0,.7,-.72)),RED,'head');
   const kn=F(...dirYP(PI,-.32)).add(v3(0,0,-.016));B.add(ell(kn,[.02,.016,.016]),CR,'head');for(const s of[1,-1])B.add(tube([kn,kn.clone().add(v3(s*.03,-.012,-.022)),kn.clone().add(v3(s*.05,-.055,-.018))],t=>[.008+.012*t,.005],{seg:8,n:9,up:v3(0,0,-1)}),CR,'head');
   for(let i=0;i<34;i++){const ph=i*2.39996,t=Math.sqrt((i+1.5)/36)*.93,te=E(ph)*t,d=[Math.sin(te)*Math.sin(ph),Math.cos(te),Math.sin(te)*Math.cos(ph)],p=F(...d).addScaledVector(v3(...d),th(ph,t)+.0012);dot(B,p,v3(...d),.0082,i%2?RED:0x5b8f8a,'head')}
   for(let i=0;i<9;i++){const a=i*2.4,q=.35+.12*i,d=v3(Math.sin(a)*Math.sin(q),Math.cos(q),Math.cos(a)*Math.sin(q)).applyEuler(new THREE.Euler(-.7,0,0));dot(B,bn.clone().add(v3(d.x*R*.485,d.y*R*.445,d.z*R*.465)),d,.0082,i%2?RED:0x5b8f8a,'head')}
   for(const s of[1,-1])B.add(ell(F(...dirYP(s*(PI/2+.03),-.3)).add(v3(s*.012,0,.0)),[.005,.006,.005]),0xe5b94a,'head',{r:.25})}},
};
export function makeHero(name,o={}){Q=o.q??.78;const S=o.rolled?{...HERO[name],rolled:true}:HERO[name];const C=build(name,S,S.dress,o);C.bag(name==='kid'||name==='student'||name==='girl');return C}

// ---------- 路人 ----------
const pick=(r,a)=>a[Math.floor(r()*a.length)%a.length];
const HAIRS={ // 男短、女短、女长、寸头、老人
  short:(c,col,r)=>{const E=edge4(.95,1.08,1.55,2.05),p=r()*6;hair(c,ph=>E(ph)+.1*Math.sin(ph*4+p)*(ph<1||ph>5.3?1:0),(ph,t)=>.02+.008*Math.sin(ph*3+p)*Math.sin(t*PI)+.008*Math.cos(ph)*Math.sin(t*PI),col,{nr:14,na:44})},
  bob:(c,col)=>{const E=edge4(1.12,1.28,2.0,2.2);hair(c,E,(ph,t)=>.02+.016*sm(.6,1,t),col,{nr:16,na:44})},
  pony:(c,col)=>{const E=edge4(.92,1.15,1.7,2.05),{HC,R,B}=c;hair(c,E,(ph,t)=>.018+.006*Math.sin(t*PI),col,{nr:14,na:44});const t0=v3(0,HC.y+R*.25,HC.z-R*1.02);B.add(tube([t0,t0.clone().add(v3(0,.02,-.05)),t0.clone().add(v3(0,-.07,-.095)),t0.clone().add(v3(0,-.2,-.07))],t=>.02+.022*Math.sin(Math.min(1,t*1.15)*PI*.85),{seg:11,n:14}),col,'tail',{r:.5});B.add(torus(t0.clone().add(v3(0,.004,-.016)),.02,.008,v3(0,.3,-1)),0xe08a3c,'head')},
  bun:(c,col)=>{const E=edge4(.92,1.15,1.6,2.05),{HC,R,B}=c;hair(c,E,(ph,t)=>.015+.005*Math.sin(t*PI),col,{nr:14,na:44});B.add(ell([0,HC.y-R*.1,HC.z-R*1.18],[R*.36,R*.34,R*.3]),col,'head',{r:.5})},
  buzz:(c,col)=>hair(c,edge4(.86,1.0,1.42,2.0),(ph,t)=>.011*(1-.55*sm(.6,1,t)),col,{nr:12,na:40,r:.85}),
  bald:(c,col)=>{const E=edge4(1.25,1.3,1.62,2.05);c.B.add(hairCap(c.F,ph=>E(ph),(ph,t)=>(ph>1.05&&ph<5.23&&t>.62?.014*sm(.62,.75,t):-.01),{nr:16,na:44}),col,'head',{r:.7})}};
function helmet(c,col,o={}){const {HC,R,B,F}=c;hair(c,edge4(1.02,1.12,1.45,1.72),(ph,t)=>.03+.012*Math.sin(t*PI)+(o.ridge&&Math.abs(Math.sin(ph))<.16?.008*(1-t):0),col,{na:44,nr:14,r:.32});if(o.brim){const P=[];for(let i=0;i<=16;i++){const a=lerp(-1.35,1.35,i/16),d=dirYP(a,.5-.1*Math.abs(a));P.push(F(...d).addScaledVector(v3(...d),.04))}B.add(tube(P,t=>[.03*Math.pow(Math.sin(clamp(t,.03,.97)*PI),.6),.006],{seg:8,n:24,p:2.4,up:(t,q)=>v3(q.x*.12,1,-.35)}),col,'head',{r:.32})}
  for(const s of[1,-1])B.add(tube([F(...dirYP(s*1.5,.12)).add(v3(s*.014,0,0)),F(...dirYP(s*1.3,-.65)).add(v3(s*.008,-.005,0)),F(...dirYP(s*.3,-1.12)).add(v3(0,-.01,0)),F(...dirYP(0,-1.2)).add(v3(0,-.01,0))],.0042,{seg:6,n:14}),o.str||0x2a2a2a,'head')}
const EX={
 courier:r=>({body:pick(r,['student','dad']),hs:null,dress(c){const {f,B,tor}=c,T=0x1f9c86,TD=0x157766,RF=0xe9eef0,yh=c.cY;trousers(c,0x2f343d,{hem:0x272b33});shoes(c,0x3c4048,0xf0efe9,{lace:0xf0efe9});torso(c,(x,y)=>y>yh-.05&&y<yh-.0?RF:T);hemBand(c,f.K[0][0]-.004,f.K[1][0],TD);sleeves(c,(x,y,z,s,cx)=>{const e=c.D.shY-c.D.upArm;return y<e+.09&&y>e+.045?RF:T},{cuff:TD,k:1.05});zip(c,f.K[0][0]+.02,c.D.shY+.02,0xe9eef0,{w:.005});collar(c,TD,{r:1.35,hh:.05,gap:.25,th:.01});helmet(c,T,{});
   HAIRS.buzz(c,0x201a18);const w=.19,h=.4,y=c.cY-.17,z=f(c.cY)[4]-f(c.cY)[2]-.17;c.bag.add(loft([[y,w,.148,0,z,6],[y+h*.5,w,.15,0,z,6],[y+h,w,.148,0,z,6]],{seg:36,sub:2,cap:.12}),(x,q)=>q>y+h*.62&&q<y+h*.78?RF:T,'chest');c.bag.add(loft([[y+h-.02,w*1.03,.155,0,z,6],[y+h+.012,w*1.03,.155,0,z,6]],{seg:36,sub:1,cap:.1}),TD,'chest');for(const s of[1,-1])strap(c.bag,c,s,TD,{w:.02})}}),
 nurse:r=>({body:'girl',dress(c){const {f,B,tor,D,F,HC,R}=c,W=0xf2f6f7,BL=0x9cc8d6;trousers(c,0xeef3f4,{});shoes(c,0xffffff,0xe7ecee,{});torso(c,W);const fc=curve(f.K.map(k=>[k[0],k[1]+.014,k[2]+.014,0,k[4],k[5]]));B.add(shell(fc,{y0:.66,y1:.86,a0:.02,a1:2*PI-.02,off:0,th:.006,na:36,ny:8,flare:y=>.02*sm(.86,.66,y)}),W,tor);hemBand(c,.875,.905,BL,1.05);sleeves(c,W,{cuff:BL,k:1.1,short:.12});collar(c,BL,{r:1.35,hh:.036,gap:.28,pt:.4});zip(c,.68,1.27,0xc9dde3,{w:.004,off:.006});pocket(c,.6,1.13,.42,.06,0xe3ecee);pocket(c,.75,.78,.6,.09,0xe3ecee,null,{f:fc,off:.018});
   B.add(tube([on(f,.42,1.14,.008),on(f,.55,1.24,.01),v3(.055,1.31,-.01),v3(0,1.315,-.06),v3(-.055,1.31,-.01),on(f,-.55,1.24,.01),on(f,-.3,1.1,.01)],.0045,{seg:6,n:36}),0x3d5a66,'chest');B.add(ell(on(f,-.3,1.09,.012),[.014,.014,.006]),0xcfd6da,'chest',{r:.25});
   HAIRS.bun(c,0x241a18);B.add(loft([[HC.y+R*.86,R*.62,R*.4,0,HC.z+R*.08,2.6],[HC.y+R*1.06,R*.66,R*.44,0,HC.z+R*.02,2.6],[HC.y+R*1.28,R*.6,R*.34,0,HC.z-R*.05,2.6]],{seg:24,sub:2,cap:.4}),W,'head');B.add(loft([[HC.y+R*1.0,R*.668,R*.446,0,HC.z+R*.035,2.6],[HC.y+R*1.08,R*.67,R*.448,0,HC.z+R*.02,2.6]],{seg:24,sub:1,top:'fold',bot:'fold'}),BL,'head')}}),
 worker:r=>({body:'dad',stubble:0x6f6058,skin:0xc08a63,dress(c){const {f,B,tor,D}=c,O=0xf0701c,RF=0xe8ecd8,NV=0x36506f;trousers(c,(x,y)=>NV,{hem:0x2b4059});shoes(c,0x6b4a2c,0x2a1e15,{lace:0xd8b98a,r:.8});torso(c,NV);sleeves(c,NV,{cuff:0x2b4059,k:1.02});collar(c,NV,{r:1.3,hh:.045,gap:.3,pt:.3});
   const y0=.80,y1=1.33,op=y=>.05+.38*sm(1.14,1.33,y),b=y=>(y>.92&&y<.965)||(y>1.05&&y<1.095);B.add(shell(f,{y0,y1,a0:op,a1:y=>2*PI-op(y),off:.004,th:.008,na:40,ny:26}),(x,y,z)=>b(y)||(Math.abs(Math.abs(x)-.115)<.018&&y>1.095)?RF:O,tor,{r:.6});helmet(c,0xf5c21b,{brim:1,ridge:1});HAIRS.buzz(c,0x221c1a);for(const[s,n]of SIDES){const wy=D.shY-D.upArm-D.foreArm;B.add(loft([[wy-.004,.036,.036,s*D.shX],[wy+.03,.04,.04,s*D.shX]],{seg:12,sub:1,top:'fold',bot:'fold'}),0xe6ded0,'el'+n)}}}),
 coder:r=>({body:'student',eye:{w:.1,h:.13,yaw:.39,pitch:-.07},glowOff:.014,dress(c){const {f,B,tor,D}=c,a=pick(r,[[0x48658c,0x2f4666,0xd8dbe0],[0x8c4640,0x5c2a2a,0xe3d8cc],[0x5b6470,0x3d454f,0xd9dde2]]),pl=(u,y)=>{const i=Math.abs(Math.floor(u*15))%3===0,j=Math.abs(Math.floor(y*22))%3===0;return i&&j?a[1]:i||j?lin(a[0]).clone().lerp(lin(a[1]),.5).getHex():a[0]};trousers(c,0x2f3a4f,{hem:0x263044});shoes(c,0x8d949e,0xf3f2ee,{lace:0xf3f2ee});torso(c,(x,y,z)=>pl(Math.atan2(x,z)/2,y));sleeves(c,(x,y,z,s,cx)=>pl(Math.atan2(x-cx,z)/3,y),{cuff:a[1],k:1.08});collar(c,a[0],{r:1.34,hh:.04,gap:.26,pt:.5});zip(c,.82,1.37,a[1],{w:.012,th:.004});
   B.add(tube([v3(0,1.40,-.07),v3(.07,1.385,.02),on(f,.28,1.27,.01),on(f,.03,1.12,.012)],()=>[.006,.0025],{seg:6,n:22,up:(t,q)=>v3(q.x,.2,q.z)}),0xe07a2c,'chest');B.add(tube([v3(0,1.40,-.07),v3(-.07,1.385,.02),on(f,-.28,1.27,.01),on(f,-.03,1.12,.012)],()=>[.006,.0025],{seg:6,n:22,up:(t,q)=>v3(q.x,.2,q.z)}),0xe07a2c,'chest');B.add(shell(f,{y0:1.02,y1:1.115,a0:-.24,a1:.24,off:.008,th:.005,na:6,ny:5}),0xf4f4f1,'chest');
   HAIRS.short(c,0x1d1917,r);glasses(c,0x22262c,.25,{sq:1});const P=[];for(let i=0;i<=14;i++){const t=lerp(.75,2*PI-.75,i/14);P.push(v3(Math.sin(t)*.098,1.405+.02*(1-Math.cos(t))/2,Math.cos(t)*.09))}B.add(tube(P,.009,{seg:8,n:26}),0x23262b,'chest',{r:.4});for(const s of[1,-1])B.add(ell([s*.075,1.375,.075],[.034,.038,.02],{rot:[0,s*.5,0]}),0x30353c,'chest',{r:.4});
   backpack(c,{w:.15,h:.4,d:.075,y:.9,col:0x2e3138,pocket:0x3a3e46,zip:0x8a8f98,strap:0x24272c})}}),
 musician:r=>({body:pick(r,['girl','student']),dress(c){const {f,D,B}=c,col=pick(r,[0xd9a441,0x8a5fa8,0xc96f5a]);trousers(c,0x3b4a63,{hem:0x8295b0});shoes(c,0xc94f45,0xf4f1ea,{lace:0xf4f1ea});torso(c,(x,y)=>Math.floor((y-.02)*18)%3===0?0xf2ead9:col);hemBand(c,f.K[0][0]-.003,f.K[1][0]-.005,col);sleeves(c,col,{cuff:0xf2ead9,k:1.1});collar(c,0xf2ead9,{r:1.28,hh:.03,gap:.05,th:.01});D===BASE.girl?HAIRS.pony(c,0x33211a):HAIRS.short(c,0x33211a,r);
   const y=c.cY-.28,z=f(c.cY)[4]-f(c.cY)[2]-.085,K=0x2b2f3a;c.bag.add(loft([[y,.13,.052,0,z,2.4],[y+.09,.168,.062,0,z,2.4],[y+.24,.118,.058,0,z,2.4],[y+.37,.13,.056,0,z,2.4],[y+.48,.07,.05,0,z,2.4],[y+.62,.044,.04,0,z,2.6],[y+.80,.05,.036,0,z,2.8],[y+.88,.05,.032,0,z,2.8]],{seg:28,sub:4,cap:.6}),K,'chest',{r:.55});c.bag.add(loft([[y+.09,.1715,.03,0,z,2.4],[y+.24,.1215,.028,0,z,2.4],[y+.37,.1335,.028,0,z,2.4]],{seg:28,sub:4,cap:.1}),0x9aa1ad,'chest',{r:.4});c.bag.add(ell([0,y+.13,z-.06],[.05,.04,.008]),0xd9853c,'chest');for(const s of[1,-1])strap(c.bag,c,s,0x1f222a,{w:.018})}}),
 teen:r=>({body:pick(r,['girl','student']),dress(c){const {f,D}=c,M=pick(r,[0xc23b3b,0x2f7d5b,0x3a5fa8]),W=0xf3f2ee,y=c.cY+.08;trousers(c,(x,y,z,s,cx,q)=>s&&q<.4?W:0x2b3350,{});shoes(c,0xf3f2ee,0xdfe1e4,{lace:M});torso(c,(x,q)=>q>y?W:q>y-.03?0x2b3350:M);hemBand(c,f.K[0][0]-.003,f.K[1][0]-.01,0x2b3350);sleeves(c,(x,q,z,s,cx,w)=>w<.6?W:M,{cuff:0x2b3350,k:1.08});collar(c,M,{r:1.35,hh:.04,gap:.3,pt:.3});zip(c,f.K[0][0]+.02,D.shY+.02,0xd5d8dc);D===BASE.girl?HAIRS[pick(r,['pony','bob'])](c,0x1f1816):HAIRS.short(c,0x1f1816,r);backpack(c,{w:.14,h:.36,d:.07,y:D.shY-.4,col:pick(r,[0x4c7fb8,0x8f5a9c,0x4e8a6a]),pocket:0xe7dcc4,strap:0x3a4350})}}),
 elder:r=>({body:pick(r,['aunt','dad']),skin:0xd3a07c,browCol:0x9b9894,dress(c){const {f,D}=c,K=pick(r,[0x6d7f6a,0x8b5a52,0x5d6b82]);trousers(c,0x4b4a4c,{});shoes(c,0x26241f,0xe9e4d8,{sock:0xe9e4d8});torso(c,K);hemBand(c,f.K[0][0]-.003,f.K[1][0]-.03,K);sleeves(c,K,{cuff:lin(K).clone().multiplyScalar(.7).getHex(),k:1.05});
   c.B.add(shell(f,{y0:D.shY-.2,y1:D.shY+.035,a0:y=>-.45*sm(D.shY-.2,D.shY+.03,y)-.02,a1:y=>.45*sm(D.shY-.2,D.shY+.03,y)+.02,off:.001,th:.003,na:10,ny:8}),0xece6da,c.tor);collar(c,0xece6da,{r:1.25,hh:.035,gap:.3,pt:.3});zip(c,f.K[0][0]+.02,D.shY-.19,0xd9cfae,{w:.004});for(let i=0;i<4;i++)c.B.add(ell(on(f,.05,D.shY-.22-i*.09,.005),[.009,.009,.005],{s:8,t:6}),0xd9cfae,c.tor);for(const s of[1,-1])pocket(c,s*.72,D.hipH+.09,.45,.085,lin(K).clone().multiplyScalar(.85).getHex());D===BASE.aunt?HAIRS.bob(c,0xb9b6b0):HAIRS.bald(c,0xc9c6c0);glasses(c,0x6b5a48,.24)}}),
 office:r=>({body:pick(r,['student','girl','dad']),dress(c){const {f,D,B,tor}=c,K=pick(r,[0x2c3550,0x3c3f46,0x5a4a52]),w=D===BASE.girl;trousers(c,K,{});shoes(c,0x1d1917,0x120f0e,{sole:.018,r:.32,sock:0x2b2b2f});torso(c,(x,y)=>y<D.hipH+.03?K:0xf1f1ee);const fc=curve(f.K.map(k=>[k[0]-(k===f.K[0]?.03:0),k[1]+.012,k[2]+.012,0,k[4],k[5]])),y0=f.K[0][0]-.02,yb=D.hipH+.16,op=y=>y<yb?.06+.25*sm(yb,y0,y):.06+.55*sm(yb,D.shY+.01,y);B.add(shell(fc,{y0,y1:D.shY+.022,a0:op,a1:y=>2*PI-op(y),off:0,th:.008,na:40,ny:24}),K,tor);sleeves(c,K,{k:1.08});
   lapel(c,fc,op,yb,D.shY+.024,.36,lin(K).clone().multiplyScalar(1.35).getHex());
   collar(c,0xf1f1ee,{r:1.25,hh:.036,gap:.22,pt:.5});if(!w){const P=[];for(let i=0;i<=6;i++)P.push(on(f,0,lerp(D.shY+.025,yb+.0,i/6),.006));const tc=pick(r,[0x9c3b36,0x3d6a8a,0xb8893b]);B.add(tube(P,t=>[lerp(.009,.02,t),.004],{seg:8,n:14,up:v3(0,0,1),p:2.6}),tc,'chest');B.add(ell(on(f,0,D.shY+.022,.01),[.014,.012,.009]),tc,'chest')}w?HAIRS.bob(c,0x2a1c18):HAIRS.short(c,0x1e1917,r);
   backpack(c,{w:.13,h:.32,d:.05,y:D.shY-.36,col:0x4a3b30,strap:0x3a2d24})}}),
};
export function makeExtra(kind,seed=1,o={}){Q=o.q??.62;const r=rng(seed*7919+kind.length*131+17);const S=EX[kind](r);S.skin=S.skin||pick(r,[0xeec6a8,0xf3cdb2,0xe6b898,0xeabfa2]);S.hairCol=0x1f1917;S.head={w:lerp(.92,1.02,r()),h:lerp(1.0,1.08,r()),jaw:lerp(.06,.2,r()),cheek:lerp(.02,.06,r())};S.blush=.3;
  if(!S.eye)S.eye={w:lerp(.1,.13,r()),h:lerp(.135,.175,r()),yaw:lerp(.38,.42,r()),pitch:-.07};S.browT=lerp(.024,.036,r());S.glowOff=S.glowOff??.018;const C=build(kind,S,S.dress,{light:false,...o});const k=lerp(.95,1.04,r());C.root.scale.setScalar(1);C.kind=kind;C.bag(true);C.scaleHint=k;return C}
