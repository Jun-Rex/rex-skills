// 2022「那一下」：什么都没了，一块亮净的底、一个空输入框、一个和老电脑一模一样的方块光标。整屏画，没有透视，三维里的大屏接的就是这一张。
import { T, clamp } from '/util.mjs';
export const GREEN = '#22DC5E';
export function make(E) {
  const s = new T.Scene(), m = new T.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { on: { value: 1 }, k: { value: 0 }, g: { value: new T.Color(GREEN) }, asp: { value: E.W / E.H } }, vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,.5,1.);}', fragmentShader: `varying vec2 u;uniform float on,k,asp;uniform vec3 g;
vec3 S(float r,float g,float b){return pow(vec3(r,g,b)/255.,vec3(2.2));}
float sd(vec2 q,vec2 b,float r){q=abs(q)-b+r;return length(max(q,0.))+min(max(q.x,q.y),0.)-r;}
void main(){ vec2 p=(u-.5)*vec2(asp,1.); float r=length(p*vec2(.62,1.)); float bu=k*exp(-r*r*26.); vec2 q=p*(1.-.62*bu); // 中间往外鼓
 vec3 c=mix(S(250.,252.,255.),S(214.,226.,244.),smoothstep(.05,1.05,length(q*vec2(.75,1.)-vec2(-.10,.16)))); c=mix(c,S(255.,246.,232.),.5*smoothstep(.95,.0,length(q-vec2(-.75,.55))));
 vec2 hb=vec2(.555,.075); float w=1.4/1080.; float sh=sd(q-vec2(0.,-.020),hb,.036); c*=1.-.16*exp(-max(sh,0.)*26.)*step(0.,sh+.02); float sh2=sd(q-vec2(0.,-.004),hb,.036); c*=1.-.10*exp(-max(sh2,0.)*120.);
 float d=sd(q,hb,.036); float in_=smoothstep(w,-w,d); c=mix(c,S(255.,255.,255.),in_); float ed=smoothstep(w,-w,abs(d+.0012)-.0014); c=mix(c,S(150.,170.,205.),ed);
 vec2 cs=vec2(.0288,.0540)*.94; vec2 cc=q-vec2(-hb.x+.066,0.); vec2 a=abs(cc)-cs; float ins=smoothstep(w,-w,max(a.x,a.y)); float gl=exp(-length(max(a,0.))*34.); float ln=.86+.14*smoothstep(0.,.35,abs(fract(q.y*150.)-.5)*2.); c=mix(c,c*mix(vec3(1.),g*1.35+.1,.55),gl*on*(1.-ins)); c=mix(c,g*ln,ins*on);
 vec2 n=52.*bu*p*vec2(.38,1.); float li=dot(n,normalize(vec2(-.5,.8))); c*=1.+clamp(li*.16,-.30,.05); c+=vec3(1.)*smoothstep(.0,1.,bu)*smoothstep(.055,.0,length(p-vec2(-.045,.075)))*.35*k;
 c+=(fract(sin(dot(floor(gl_FragCoord.xy),vec2(12.9898,78.233)))*43758.5453)-.5)*.010; gl_FragColor=vec4(c,1.);}` });
  const q = new T.Mesh(new T.PlaneGeometry(2, 2), m); q.frustumCulled = false; s.add(q);
  return { s, update: (b, st) => { m.uniforms.on.value = st.cur ?? (((b + 1e-6) % 1) < .5 ? 1 : 0); m.uniforms.k.value = st.bulge || 0; }, msaa: 0 };
}
