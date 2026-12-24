// 光、调色、后期。shot 里用 addLights；st.look 控制调色。
import * as THREE from 'three';
export const LOOK0={warm:0,exposure:1,bloom:.35,bloomTh:.9,ao:1,vig:.35,sat:1,grain:.011,mb:1,lift:0,whip:0}; // whip：这一帧画面横移了多少个画面宽，横扫时填，补动态模糊的缝
const PRE={ // key=[色,强度,方向xyz] hemi=[天,地,强度] fog=[色,近,远] bg
  night_in :{key:[0x9db8e0,.9,[-3,4,2]], hemi:[0x5d7299,0x1c1e26,.55], bg:0x10151f, fog:[0x10151f,20,90], look:{warm:0,exposure:1.05,sat:.85}},
  night_out:{key:[0x9fb9e6,1.1,[-6,12,5]], hemi:[0x506a96,0x1a1d26,.7], bg:0x18222f, fog:[0x1b2634,18,140], look:{warm:.02,exposure:1.05,sat:.85}},
  predawn  :{key:[0xb9c8e8,1.3,[-7,9,4]], hemi:[0x7b92bb,0x2e2c30,.95], bg:0x4a5a74, fog:[0x4d5c74,20,150], look:{warm:.2,exposure:1.05,sat:.92}},
  dawn     :{key:[0xffd2a0,2.0,[8,5,4]], hemi:[0x9db0d0,0x4a4038,1.0], bg:0x9aa3b4, fog:[0xa8a5a8,22,170], look:{warm:.5,exposure:1.05,sat:1}},
  sunrise  :{key:[0xffbe88,3.3,[2,3.2,-10]], hemi:[0xffdfc0,0x80655a,1.2], bg:0xffc27a, fog:[0xffbf80,25,260], look:{warm:1,exposure:1.05,bloom:.6,sat:1.1}},
  morning  :{key:[0xffe0b0,3.0,[6,8,5]], hemi:[0xcfe0f5,0x8a7460,1.2], bg:0xf6d9b0, fog:[0xf3d8b4,30,280], look:{warm:.85,exposure:1.05,bloom:.45,sat:1.08}},
};
// addLights(scene,'night_in',{target:[x,y,z],size:阴影范围半径米,dir:[x,y,z]太阳来的方向,key:强度倍率,hemi:倍率}) -> {key,hemi,look}
export function addLights(scene,name,o={}){
  const p=PRE[name]; const key=new THREE.DirectionalLight(p.key[0],p.key[1]*(o.key??1)); const t=new THREE.Vector3(...(o.target||[0,1,0]));
  const d=new THREE.Vector3(...(o.dir||p.key[2])).normalize(); const S=o.size||6; key.position.copy(t).addScaledVector(d,S*3+4); key.target.position.copy(t);
  key.castShadow=true; key.shadow.mapSize.set(2048,2048); const c=key.shadow.camera; c.left=-S;c.right=S;c.top=S;c.bottom=-S;c.near=.1;c.far=S*6+10; key.shadow.bias=-.0004; key.shadow.normalBias=.02*Math.max(1,S/8); key.shadow.radius=3;
  scene.add(key,key.target); const hemi=new THREE.HemisphereLight(p.hemi[0],p.hemi[1],p.hemi[2]*(o.hemi??1)); scene.add(hemi);
  scene.background=new THREE.Color(p.bg); scene.fog=new THREE.Fog(p.fog[0],p.fog[1],p.fog[2]);
  return {key,hemi,look:{...LOOK0,...p.look},setTarget(x,y,z){key.target.position.set(x,y,z);key.position.set(x,y,z).addScaledVector(d,S*3+4)}};
}
// 实用灯：暖/冷点光。practical(scene,[x,y,z],色,强度,距离)
export function practical(scene,p,color=0xffc98a,i=6,dist=6){const l=new THREE.PointLight(color,i,dist,1.8);l.position.set(...p);scene.add(l);return l}
export function spot(scene,p,t,color=0xffffff,i=20,angle=.6,pen=.6,dist=12,shadow=false){const l=new THREE.SpotLight(color,i,dist,angle,pen,1.6);l.position.set(...p);l.target.position.set(...t);l.castShadow=shadow;if(shadow){l.shadow.mapSize.set(1024,1024);l.shadow.bias=-.0006;l.shadow.normalBias=.02}scene.add(l,l.target);return l}

const VS=`varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}`;
function pass(fs,un){return new THREE.ShaderMaterial({vertexShader:VS,fragmentShader:fs,uniforms:un,depthTest:false,depthWrite:false,toneMapped:false})}
export class Look{
  constructor(r,w,h,q='full'){ this.r=r;this.w=w;this.h=h;this.q=q; r.toneMapping=THREE.NoToneMapping; r.shadowMap.enabled=true; r.shadowMap.type=THREE.PCFShadowMap;
    const HF={type:THREE.HalfFloatType,minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter};
    this.rt=new THREE.WebGLRenderTarget(w,h,{...HF,samples:q==='draft'?0:4}); this.rt.depthTexture=new THREE.DepthTexture(w,h,THREE.UnsignedIntType);
    this.comb=new THREE.WebGLRenderTarget(w,h,HF); this.acc=new THREE.WebGLRenderTarget(w,h,{...HF,type:THREE.FloatType});
    const hw=w>>1,hh=h>>1; this.ao=new THREE.WebGLRenderTarget(hw,hh,HF); this.ao2=new THREE.WebGLRenderTarget(hw,hh,HF);
    this.bl=[];let bw=hw,bh=hh;for(let i=0;i<5;i++){this.bl.push([new THREE.WebGLRenderTarget(bw,bh,HF),new THREE.WebGLRenderTarget(bw,bh,HF)]);bw=Math.max(2,bw>>1);bh=Math.max(2,bh>>1)}
    this.qs=new THREE.Scene();this.qc=new THREE.OrthographicCamera(-1,1,1,-1,0,1);this.qm=new THREE.Mesh(new THREE.PlaneGeometry(2,2));this.qm.frustumCulled=false;this.qs.add(this.qm);
    const v2=()=>({value:new THREE.Vector2()}),n=x=>({value:x});
    this.mAO=pass(`varying vec2 u;uniform sampler2D d;uniform mat4 pi;uniform mat4 p;uniform vec2 px;uniform float R;
      vec3 P(vec2 c){c=(floor(c/px+.25)+.5)*px;float z=texture2D(d,c).x;vec4 q=pi*vec4(vec3(c,z)*2.-1.,1.);return q.xyz/q.w;}
      float h(vec2 c){vec2 i=mod(floor(c),4.);return mod(i.x*5.+i.y*4.,16.)/16.;}
      void main(){float z=texture2D(d,u).x;if(z>=.99999){gl_FragColor=vec4(1.);return;}vec3 o=P(u);
       vec3 r1=P(u+vec2(px.x,0.))-o,r2=o-P(u-vec2(px.x,0.)),t1=P(u+vec2(0.,px.y))-o,t2=o-P(u-vec2(0.,px.y));
       vec3 dx=(abs(r1.z)<abs(r2.z)&&u.x<1.-px.x)||u.x<px.x?r1:r2,dy=(abs(t1.z)<abs(t2.z)&&u.y<1.-px.y)||u.y<px.y?t1:t2;vec3 N=normalize(cross(dx,dy));
       float a=h(gl_FragCoord.xy)*6.2831,s=0.,rs=clamp(R*p[1][1]*.5/-o.z,.004,.16);
       for(int i=0;i<12;i++){float f=(float(i)+.5)/12.;float an=a+f*15.7;vec2 off=vec2(cos(an)*px.x/px.y,sin(an))*rs*f;off.x*=1.;vec2 sc=u+off;if(any(lessThan(sc,vec2(0.)))||any(greaterThan(sc,vec2(1.))))continue;vec3 q=P(sc)-o;float l=length(q);s+=max(0.,dot(N,q)/(l+1e-4)-.08)*smoothstep(R*1.6,0.,l);}
       gl_FragColor=vec4(vec3(clamp(1.-s/12.*2.6,0.,1.)),1.);}`,{d:n(null),pi:n(new THREE.Matrix4()),p:n(new THREE.Matrix4()),px:v2(),R:n(.45)});
    this.mAOb=pass(`varying vec2 u;uniform sampler2D t,d;uniform vec2 px;uniform float nr,fr;float L(vec2 c){float z=texture2D(d,c+px*.125).x;return nr*fr/(fr-z*(fr-nr));}
      void main(){float z0=L(u),s=0.,w=0.;for(int x=-2;x<=1;x++)for(int y=-2;y<=1;y++){vec2 c=u+vec2(x,y)*px;float k=exp(-abs(L(c)-z0)*6./max(1.,z0*.15));s+=texture2D(t,c).x*k;w+=k;}gl_FragColor=vec4(vec3(s/w),1.);}`,{t:n(null),d:n(null),px:v2(),nr:n(.1),fr:n(100)});
    this.mC=pass(`varying vec2 u;uniform sampler2D t,a;uniform float k;void main(){vec3 c=texture2D(t,u).rgb;float o=texture2D(a,u).x;o=mix(1.,o,k);float l=dot(c,vec3(.3,.6,.1));c*=mix(vec3(o),vec3(o*.92+.08,o,o),.3)*1.;gl_FragColor=vec4(mix(c,texture2D(t,u).rgb,smoothstep(1.2,3.,l)),1.);}`,{t:n(null),a:n(null),k:n(1)});
    this.mAdd=pass(`varying vec2 u;uniform sampler2D t;uniform float k,wh;void main(){vec3 s=vec3(0.);if(wh<.0008)s=min(texture2D(t,u).rgb,vec3(40.));else{for(int i=0;i<37;i++)s+=min(texture2D(t,vec2(clamp(u.x+(float(i)-18.)/36.*wh,0.,1.),u.y)).rgb,vec3(14.));s/=37.;}gl_FragColor=vec4(s*k,1.);}`,{t:n(null),k:n(1),wh:n(0)});this.mAdd.blending=THREE.CustomBlending;this.mAdd.blendSrc=THREE.OneFactor;this.mAdd.blendDst=THREE.OneFactor;this.mAdd.transparent=true;
    this.mBr=pass(`varying vec2 u;uniform sampler2D t;uniform float th;void main(){vec3 c=min(texture2D(t,u).rgb,vec3(12.));float l=max(c.r,max(c.g,c.b));gl_FragColor=vec4(c*smoothstep(th*.7,th*1.3,l),1.);}`,{t:n(null),th:n(.9)});
    this.mG=pass(`varying vec2 u;uniform sampler2D t;uniform vec2 d;void main(){vec3 s=vec3(0.);float w=0.;for(int i=-5;i<=5;i++){float k=exp(-float(i*i)/9.);s+=texture2D(t,u+d*float(i)).rgb*k;w+=k;}gl_FragColor=vec4(s/w,1.);}`,{t:n(null),d:v2()});
    this.mF=pass(`varying vec2 u;uniform sampler2D t,b0,b1,b2,b3,b4;uniform float ex,bl,vg,sa,wm,gr,sd,asp,lf;
      // Krzysztof Narkowicz 的 ACES 近似曲线，CC0 或 MIT，knarkowicz.wordpress.com 2016-01-06
      vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
      float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
      void main(){vec3 c=texture2D(t,u).rgb;vec3 g=texture2D(b0,u).rgb*.35+texture2D(b1,u).rgb*.3+texture2D(b2,u).rgb*.25+texture2D(b3,u).rgb*.2+texture2D(b4,u).rgb*.2;c+=g*bl;c*=ex;
       vec2 q=(u-.5)*vec2(min(asp,1.6),1.);c*=1.-vg*smoothstep(.25,1.,length(q));
       float hl=dot(c,vec3(.3,.55,.15));c=mix(c,vec3(hl)*vec3(1.06,1.,.9),.42*smoothstep(.9,4.,hl));c=aces(c*.92);c=pow(c,vec3(1./2.2));float l=dot(c,vec3(.2126,.7152,.0722));
       vec3 sh=mix(vec3(-.012,.004,.035),vec3(.03,.006,-.012),wm),hi=mix(vec3(-.025,.0,.02),vec3(.03,.006,-.022),wm);
       c+=sh*(1.-l)*(1.-l)*1.+hi*l*l;c+=lf*(1.-l);c=mix(vec3(l),c,sa*1.06);c=mix(c,c*c*(3.-2.*c),.22);
       c+=(h(gl_FragCoord.xy+sd)-.5)*gr;gl_FragColor=vec4(clamp(c,0.,1.),1.);}`,{t:n(null),b0:n(null),b1:n(null),b2:n(null),b3:n(null),b4:n(null),ex:n(1),bl:n(.4),vg:n(.3),sa:n(1),wm:n(0),gr:n(.02),sd:n(0),asp:n(w/h),lf:n(0)});
  }
  q2(m,target){this.qm.material=m;this.r.setRenderTarget(target);this.r.render(this.qs,this.qc)}
  scene1(scene,cam,L){const r=this.r;r.setRenderTarget(this.rt);r.clear();r.render(scene,cam);
    if(this.q==='draft'||!L.ao){this.mC.uniforms.k.value=0;this.mC.uniforms.a.value=null}else{
      const u=this.mAO.uniforms;u.d.value=this.rt.depthTexture;u.pi.value.copy(cam.projectionMatrixInverse);u.p.value.copy(cam.projectionMatrix);u.px.value.set(1/this.w,1/this.h);u.R.value=L.aoR||.45;this.q2(this.mAO,this.ao);
      const v=this.mAOb.uniforms;v.t.value=this.ao.texture;v.d.value=this.rt.depthTexture;v.px.value.set(2/this.w,2/this.h);v.nr.value=cam.near;v.fr.value=cam.far;this.q2(this.mAOb,this.ao2);
      this.mC.uniforms.k.value=L.ao;this.mC.uniforms.a.value=this.ao2.texture}
    this.mC.uniforms.t.value=this.rt.texture;this.q2(this.mC,this.comb)}
  // draw(k) 会把场景摆到快门里第 k/n 个时刻
  render(scene,cam,L0,seed,n,draw){const L={...LOOK0,...L0},r=this.r;let src=this.comb;r.autoClear=true;
    if(n<=1){draw(0);this.scene1(scene,cam,L)}else{r.setRenderTarget(this.acc);r.setClearColor(0,1);r.clear();for(let i=0;i<n;i++){draw(i/n);this.scene1(scene,cam,L);r.autoClear=false;this.mAdd.uniforms.t.value=this.comb.texture;this.mAdd.uniforms.k.value=1/n;this.mAdd.uniforms.wh.value=Math.abs(scene.userData.whip||0)*.4/n*1.15;this.q2(this.mAdd,this.acc);r.autoClear=true}src=this.acc}
    this.mBr.uniforms.t.value=src.texture;this.mBr.uniforms.th.value=L.bloomTh;this.q2(this.mBr,this.bl[0][0]);
    this.bl.forEach(([a,b],i)=>{if(i){this.mG.uniforms.t.value=this.bl[i-1][0].texture;this.mG.uniforms.d.value.set(0,0);this.q2(this.mG,a)}this.mG.uniforms.t.value=a.texture;this.mG.uniforms.d.value.set(1.2/a.width,0);this.q2(this.mG,b);this.mG.uniforms.t.value=b.texture;this.mG.uniforms.d.value.set(0,1.2/a.height);this.q2(this.mG,a)});
    const u=this.mF.uniforms;u.t.value=src.texture;this.bl.forEach((b,i)=>u['b'+i].value=b[0].texture);u.ex.value=L.exposure;u.bl.value=L.bloom;u.vg.value=L.vig;u.sa.value=L.sat;u.wm.value=L.warm;u.gr.value=L.grain;u.sd.value=(seed%97)*13.7;u.lf.value=L.lift;this.q2(this.mF,null)}
}
