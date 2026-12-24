#include <embree4/rtcore.isph>
typedef float<3> v3;
#undef PI
#define PI 3.14159265f
inline float lerp(float t,float a,float b){return a+(b-a)*t;}
inline float frac(float x){return x-floor(x);}
enum { M_METAL=0, M_BLACK=1, M_LAMP=2, M_DIGIT=3, M_WIRE=4, M_PORTAL=5, M_GLOW=6, M_FLOOR=7, M_SCREEN=8 };

struct Inst { float r[9]; float p[3]; float h[3]; float col[3]; float emis, rough, seed, par; int mat; float ex; };
struct Soft { float d[3], ux[3], uy[3], hx, hy, soft; float col[3]; };
struct ScenePar {
  RTCScene scene;
  Inst * uniform inst; int * uniform base; int * uniform mesh;     // 每个实例阵列的起始下标与网格号
  int nsoft; Soft softs[8];
  float skyT[3], skyH[3], skyB[3];
  float sunD[3], sunC[3], sunCone;
  float fogS, fogG; float fogT[3], fogB[3]; float fogZ0, fogZ1, shaft;
  float time, pulse; float grain, unit, amb[3];
  float lampE;float k[8];int baked;const float * uniform glow;float glowS,glowH;int glowMode;float skyD;const float * uniform ui;float scrA,cursor,scrOff;
};
struct Portal { float s; int src, dst; float n[3], c[3], u[3], v[3], hu, hv; float M[9], T[3]; };
struct Cam { float o[3], f[3], r[3], u[3]; };
struct Ctx {
  ScenePar sc[4]; int nsc;
  Portal po[4]; int npo;
  Cam c0, c1; int camScene;
  float tanx, tany, lens, focus; int W, H, spp, depth, frame;
  float * uniform triN; int * uniform meshOff;
  float * uniform rgb; float * uniform alb; float * uniform nor; float * uniform dep; float * uniform sid;
  float clampI; float blades;
};

inline v3 mk(float x,float y,float z){v3 r={x,y,z};return r;}
inline uniform v3 umk(const uniform float a[3]){uniform v3 r={a[0],a[1],a[2]};return r;}
inline float dot(v3 a,v3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline v3 cross(v3 a,v3 b){return mk(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
inline v3 norm(v3 a){return a*rsqrt(max(1e-20f,dot(a,a)));}
inline float sat(float x){return clamp(x,0.f,1.f);}
inline float sstep(float a,float b,float x){float t=sat((x-a)/(b-a));return t*t*(3-2*t);}
inline float sq(float x){return x*x;}
inline float p5(float x){x=clamp(x,0.f,1.f);float a=x*x;return a*a*x;}
inline float fin(float x){return ((intbits(x)&0x7f800000)==0x7f800000)?0.f:x;}
inline v3 mix3(v3 a,v3 b,float t){return a+(b-a)*t;}
inline float lum(v3 c){return 0.2126f*c.x+0.7152f*c.y+0.0722f*c.z;}
inline v3 exp3(v3 a){return mk(exp(a.x),exp(a.y),exp(a.z));}

// ---------- 随机
inline unsigned int hash(unsigned int x){x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;x^=x>>16;return x;}
inline unsigned int rev(unsigned int x){
  x=((x>>1)&0x55555555u)|((x&0x55555555u)<<1);x=((x>>2)&0x33333333u)|((x&0x33333333u)<<2);
  x=((x>>4)&0x0f0f0f0fu)|((x&0x0f0f0f0fu)<<4);x=((x>>8)&0x00ff00ffu)|((x&0x00ff00ffu)<<8);return (x>>16)|(x<<16);}
// Laine-Karras 打乱，常数出自 https://psychopath.io/post/2021_01_30_building_a_better_lk_hash
inline unsigned int owen(unsigned int x,unsigned int s){x=rev(x);x+=s;x^=x*0x6c50b47cu;x^=x*0xb82f1e52u;x^=x*0xc7afe638u;x^=x*0x8d22f6e6u;return rev(x);}
struct Rng{unsigned int px;unsigned int s;int dim;};
inline void rnd2(Rng &r,uniform int nmask,float &a,float &b){
  unsigned int h=hash(r.px+(unsigned int)r.dim*0x9e3779b9u);r.dim++;
  unsigned int i=(r.s^h)&nmask;unsigned int hi=r.s&~nmask;i|=hi;
  unsigned int y=0;unsigned int v=0x80000000u;unsigned int k=i;
  for(uniform int q=0;q<8;q++){y^=(k&1)?v:0;v^=v>>1;k>>=1;}
  unsigned int x0=owen(rev(i),hash(h+1)),x1=owen(y,hash(h+2));
  a=(x0>>8)*(1.f/16777216.f);b=(x1>>8)*(1.f/16777216.f);
}
inline float h3(int x,int y,int z){unsigned int h=hash((unsigned int)x*73856093u^(unsigned int)y*19349663u^(unsigned int)z*83492791u);return (h>>8)*(1.f/16777216.f);}
inline float vnoise(v3 p){
  float fx=floor(p.x),fy=floor(p.y),fz=floor(p.z);int x=(int)fx,y=(int)fy,z=(int)fz;
  float u=p.x-fx,v=p.y-fy,w=p.z-fz;u=u*u*(3-2*u);v=v*v*(3-2*v);w=w*w*(3-2*w);
  float a=lerp(u,h3(x,y,z),h3(x+1,y,z)),b=lerp(u,h3(x,y+1,z),h3(x+1,y+1,z));
  float c=lerp(u,h3(x,y,z+1),h3(x+1,y,z+1)),d=lerp(u,h3(x,y+1,z+1),h3(x+1,y+1,z+1));
  return lerp(w,lerp(v,a,b),lerp(v,c,d));
}
// 金属晶粒: 最近元胞编号
inline int voro(v3 p,float &edge){
  float fx=floor(p.x-0.5f),fy=floor(p.y-0.5f),fz=floor(p.z-0.5f);int bx=(int)fx,by=(int)fy,bz=(int)fz;
  float d1=9,d2=9;int id=0;
  for(uniform int k=0;k<8;k++){
    int x=bx+(k&1),y=by+((k>>1)&1),z=bz+((k>>2)&1);
    unsigned int h=hash((unsigned int)x*73856093u^(unsigned int)y*19349663u^(unsigned int)z*83492791u);
    float ox=x+0.5f+((h&1023)/1023.f-0.5f)*0.8f-p.x,oy=y+0.5f+(((h>>10)&1023)/1023.f-0.5f)*0.8f-p.y,oz=z+0.5f+(((h>>20)&1023)/1023.f-0.5f)*0.8f-p.z;
    float d=ox*ox+oy*oy+oz*oz;
    if(d<d1){d2=d1;d1=d;id=(int)hash(h+7);}else if(d<d2)d2=d;
  }
  edge=sqrt(d2)-sqrt(d1);return id;
}

inline float glowAt(const uniform ScenePar * uniform S,float x,float y){float fx=clamp(x+159.5f,0.f,318.9f),fy=clamp(89.5f-y,0.f,178.9f);int ix=(int)fx,iy=(int)fy;float u=fx-ix,v=fy-iy;int b=iy*320+ix;const uniform float * uniform G=S->glow;
  #pragma ignore warning(perf)
  return lerp(v,lerp(u,G[b],G[b+1]),lerp(u,G[b+320],G[b+321]));}
// ---------- 环境: 程序化柔光箱棚拍
v3 envl(const uniform ScenePar * uniform S,v3 d,bool boxes){
  float t=d.z;
  v3 a=mix3(umk(S->skyH),umk(S->skyT),sstep(0,0.55f,t));
  v3 c=mix3(a,umk(S->skyB),sstep(0,0.6f,-t));
  if(boxes)for(uniform int i=0;i<S->nsoft;i++){
    const uniform Soft &s=S->softs[i];
    float q=dot(d,umk(s.d));
    if(q>0.05f){
      float iq=1/q;float x=abs(dot(d,umk(s.ux))*iq),y=abs(dot(d,umk(s.uy))*iq);
      float m=sstep(s.hx+s.soft,s.hx-s.soft,x)*sstep(s.hy+s.soft,s.hy-s.soft,y);
      c=c+umk(s.col)*(m*(0.65f+0.35f*(1-sq(x/s.hx)*0.8f)));
    }
  }
  return c;
}
inline void onb(v3 n,v3 &t,v3 &b){float s=n.z>=0?1.f:-1.f;float a=-1/(s+n.z);float c=n.x*n.y*a;t=mk(1+s*n.x*n.x*a,s*c,-s*n.x);b=mk(c,s+n.y*n.y*a,-n.y);}
// GGX 可见法线采样
inline v3 vndf(v3 V,v3 N,float al,float u1,float u2){
  v3 T,B;onb(N,T,B);v3 ve=mk(dot(V,T),dot(V,B),max(1e-4f,dot(V,N)));
  v3 vh=norm(mk(al*ve.x,al*ve.y,ve.z));
  float l=vh.x*vh.x+vh.y*vh.y;v3 T1=l>1e-7f?mk(-vh.y,vh.x,0)*rsqrt(max(l,1e-7f)):mk(1,0,0);v3 T2=cross(vh,T1);
  float r=sqrt(u1),ph=2*PI*u2;float t1=r*cos(ph),t2=r*sin(ph);float s=0.5f*(1+vh.z);
  t2=(1-s)*sqrt(max(0.f,1-t1*t1))+s*t2;
  v3 nh=T1*t1+T2*t2+vh*sqrt(max(0.f,1-t1*t1-t2*t2));
  v3 h=norm(mk(al*nh.x,al*nh.y,max(1e-6f,nh.z)));
  return T*h.x+B*h.y+N*h.z;
}
inline float lam(float c,float a2){return sqrt(a2+(1-a2)*c*c);}
inline float ggxDG(float nl,float nv,float nh,float a){float a2=a*a;float d=nh*nh*(a2-1)+1;return a2/(PI*d*d)*0.5f/(nl*lam(nv,a2)+nv*lam(nl,a2)+1e-6f);}

inline v3 toLocal(varying Inst &I,v3 q){return mk(I.r[0]*q.x+I.r[1]*q.y+I.r[2]*q.z,I.r[3]*q.x+I.r[4]*q.y+I.r[5]*q.z,I.r[6]*q.x+I.r[7]*q.y+I.r[8]*q.z);}
inline v3 toWorld(varying Inst &I,v3 q){return mk(I.r[0]*q.x+I.r[3]*q.y+I.r[6]*q.z,I.r[1]*q.x+I.r[4]*q.y+I.r[7]*q.z,I.r[2]*q.x+I.r[5]*q.y+I.r[8]*q.z);}

inline float foldc(float x,float h,float &n){ // 把坐标折回盒内, 等于在玻璃侧壁上全反射
  float t=(x+h)/(2*h);float k=floor(t);n+=abs(k);float f=t-k;int ki=(int)k;f=(ki&1)?1-f:f;return (f*2-1)*h;}

// 灯体内部: 折射进去, 看见底部发光板, 侧壁全反射, 玻璃里有一层散射光
inline float glowDist(v3 p,v3 h){ // 到发光板(扁体育场形)的距离
  float cy=max(abs(p.y)-(h.y-h.x*1.25f),0.f);float r=max(sqrt(p.x*p.x+cy*cy)-h.x*0.42f,0.f);float z=p.z+0.62f*h.z;return sqrt(r*r+z*z);}
v3 lampInside(v3 q,v3 d,v3 h,v3 col,float lev,uniform float E,float det,const uniform float K[8]){
  float up=d.z>0?1.f:0.f;                       // 从灯底下往上看: 看到发光板背面漏下来的光
  uniform float zp=-0.60f;float z0=zp*h.z;
  float dz=abs(d.z)<0.05f?(d.z<0?-0.05f:0.05f):d.z;float t=(z0-q.z)/dz;if(t<0)t=0.4f;float nf=0;
  float x=foldc(q.x+d.x*t,h.x*0.96f,nf),y=foldc(q.y+d.y*t,h.y*0.985f,nf);
  float cy=max(abs(y)-(h.y-h.x),0.f);float r=sqrt(x*x+cy*cy)/h.x;float ed=1-r;
  float core=sstep(K[6],K[6]+0.07f,ed)+0.5f*sstep(0.035f,0.015f,abs(ed-K[6]*0.55f));             // 发光板有清楚的边, 外面留一圈透明玻璃
  float fil=exp(-min(r*r*K[0],30.f))+K[1]*exp(-min(r*r*3.f,30.f));           // 中间最烫的一条
  float mesh=1;
  if(det>0){ // 发光板上的细电极栅和颗粒
    float u=x/h.x*K[2],v=y/h.x*K[2]*0.5f;
    float gx=abs(frac(u+0.5f)-0.5f)*2,gy=abs(frac(v+0.5f)-0.5f)*2;
    float cell=0.70f+0.60f*h3((int)floor(u+0.5f),(int)floor(v+0.5f),7);
    mesh=lerp(det,1.f,(1-K[3]*sstep(0.45f,0.95f,max(gx,gy)))*cell*(1+0.5f*K[3]));
  }
  float tir=pow(0.50f,min(nf,6.f));float len=min(t,0.5f);
  v3 hotc=mix3(col,mk(1,1,1),K[7]*(0.3f+0.7f*exp(-min(r*r*9.f,30.f))));
  v3 L=(col*(K[4]*core)+hotc*(2.2f*fil*core))*(mesh*exp(-len*1.5f)*tir);
  float g=0;for(uniform int k=0;k<3;k++){float s=(k+0.5f)*0.3333f*len;v3 p=q+d*s;float a=0;p.x=foldc(p.x,h.x,a);p.y=foldc(p.y,h.y,a);float gd=glowDist(p,h)/h.x;g+=exp(-min(gd*3.0f,30.f));}
  L=L+col*(g*0.3333f*min(len/h.x,2.5f)*K[5]);
  v3 off=mix3(mk(0.020f,0.024f,0.034f),col*0.05f,0.5f)*((0.2f+0.8f*core*mesh)*tir);
  return L*(lev*E*(1-0.35f*up))+off*0.6f;
}

struct Hit{v3 p,n,ng;Inst I;v3 q;int mesh;v3 no;};

void fetch(const uniform Ctx * uniform C,const uniform ScenePar * uniform S,varying RTCRayHit &rh,Hit &H){
  int g=rh.hit.instID[0];int idx;int gm;if(g==-1){idx=S->baked+(int)(rh.hit.primID/6);gm=0;}else{idx=S->base[g]+(int)rh.hit.instPrimID[0];gm=S->mesh[g];}
  Inst I;I=S->inst[idx];H.I=I;H.mesh=gm;
  v3 o=mk(rh.ray.org_x,rh.ray.org_y,rh.ray.org_z),d=mk(rh.ray.dir_x,rh.ray.dir_y,rh.ray.dir_z);
  v3 p=o+d*rh.ray.tfar;
  v3 q=toLocal(I,p-mk(I.p[0],I.p[1],I.p[2]));v3 h=mk(I.h[0],I.h[1],I.h[2]);
  v3 n;v3 ng;v3 no;
  if(H.mesh==0){ // 方块: 解析圆倒角法线
    float r=min(min(h.x,h.y),h.z)*I.ex;
    v3 a=mk(abs(q.x),abs(q.y),abs(q.z));
    v3 e=mk(max(0.f,a.x-(h.x-r)),max(0.f,a.y-(h.y-r)),max(0.f,a.z-(h.z-r)));
    float dx=h.x-a.x,dy=h.y-a.y,dz=h.z-a.z;
    ng=mk(0,0,0);
    if(dx<=dy&&dx<=dz){ng.x=1;e.x=r;}else if(dy<=dz){ng.y=1;e.y=r;}else{ng.z=1;e.z=r;}
    v3 s=mk(q.x<0?-1.f:1.f,q.y<0?-1.f:1.f,q.z<0?-1.f:1.f);
    no=norm(e*s);ng=ng*s;
  }else{
    int k=(C->meshOff[H.mesh]+(int)rh.hit.primID)*9;float u=rh.hit.u;float v=rh.hit.v;float w=1-u-v;const uniform float * uniform T=C->triN;
    no=mk(T[k]*w+T[k+3]*u+T[k+6]*v,T[k+1]*w+T[k+4]*u+T[k+7]*v,T[k+2]*w+T[k+5]*u+T[k+8]*v);
    no=norm(no/h);ng=norm(mk(rh.hit.Ng_x,rh.hit.Ng_y,rh.hit.Ng_z)/h);
    if(dot(ng,no)<0)ng=ng*-1.f;
  }
  H.no=no;H.q=q;H.p=p;H.n=toWorld(I,no);H.ng=toWorld(I,ng);
}

inline bool occl(const uniform ScenePar * uniform S,v3 p,v3 d,float tmax){
  RTCRay r;r.org_x=p.x;r.org_y=p.y;r.org_z=p.z;r.dir_x=d.x;r.dir_y=d.y;r.dir_z=d.z;r.tnear=0;r.tfar=tmax;r.time=0;r.mask=p.z>6.5f?3:1;r.id=0;r.flags=0;
  rtcOccludedV(S->scene,&r);return r.tfar<0;
}
inline v3 cone(v3 d,uniform float ang,float a,float b){v3 T,B;onb(d,T,B);float r=sqrt(a)*ang,ph=2*PI*b;return norm(d+T*(r*cos(ph))+B*(r*sin(ph)));}

// 走线上的脉冲: 头亮尾长
inline float comet(float s,float seed,uniform float time,float per,float len){float ph=frac(time+seed-s/per);return exp(-min(ph*per/len,40.f))*sstep(0,0.01f,ph);}

v3 radiance(const uniform Ctx * uniform C,v3 o,v3 d,int scn,varying Rng &R,v3 &aAlb,v3 &aNor,float &aDep,int &aScn){
  v3 L=mk(0,0,0),T=mk(1,1,1);uniform int nm=C->spp-1;
  bool first=true;int bounce=0;float us=1;float tacc=0;aDep=1e6f;aScn=scn;
  uniform int guard=0;
  for(uniform int iter=0;iter<C->depth+3;iter++){
    if(bounce>C->depth)break;
    RTCRayHit rh;rh.ray.org_x=o.x;rh.ray.org_y=o.y;rh.ray.org_z=o.z;rh.ray.dir_x=d.x;rh.ray.dir_y=d.y;rh.ray.dir_z=d.z;
    rh.ray.tnear=0;rh.ray.tfar=1e6f;rh.ray.time=0;rh.ray.id=0;rh.ray.flags=0;
    rh.ray.mask=(scn==2&&bounce>0&&o.z<6.5f)?1:7;rh.hit.geomID=RTC_INVALID_GEOMETRY_ID;rh.hit.instID[0]=RTC_INVALID_GEOMETRY_ID;rh.hit.instPrimID[0]=0;
    uniform RTCIntersectArguments args;rtcInitIntersectArguments(&args);
    args.flags=iter==0?RTC_RAY_QUERY_FLAG_COHERENT:RTC_RAY_QUERY_FLAG_INCOHERENT;
    foreach_unique(si in scn){
      const uniform ScenePar * uniform S=&C->sc[si];
      rtcIntersectV(S->scene,&rh,&args);
      bool hit=rh.hit.geomID!=RTC_INVALID_GEOMETRY_ID;
      float t=hit?rh.ray.tfar:(first?S->skyD:0.f);
      // ---- 雾和光束
      if(S->fogS>0){
        float tr=exp(-min(S->fogS*t,40.f));
        float zm=o.z+d.z*min(t,1/S->fogS)*0.6f;float k=sat((zm-S->fogZ0)/(S->fogZ1-S->fogZ0));
        v3 fc=mix3(umk(S->fogB),umk(S->fogT),k);
        v3 Lf=fc*(1-tr);
        if(first&&S->shaft>0&&((R.s&1)==0)){
          float a,b;rnd2(R,nm,a,b);float tt=-log(max(1e-6f,1-a*(1-tr)))/S->fogS;
          v3 sp=o+d*tt;v3 sd=cone(umk(S->sunD),S->sunCone,b,a);
          bool oc=occl(S,sp,sd,1e5f);
          if(!oc){float c=dot(d,umk(S->sunD));uniform float g=0.55f;float ph=(1-g*g)/pow(1+g*g-2*g*c,1.5f);Lf=Lf+umk(S->sunC)*((1-tr)*2*S->shaft*ph);}
        }
        if(first&&S->glowS>0){ // 亮的地方上空有一层光雾: 读模糊过的同一张位图
          float a,b;rnd2(R,nm,a,b);v3 gs=mk(0,0,0);float te=min(t,160.f);
          if(S->glowMode==1){for(uniform int k=0;k<3;k++){float u=(k+a)*0.3333f;float back=-log(max(1e-3f,1-u*0.95f))*S->glowH;float tt=max(te-back,0.f);v3 q=o+d*tt;
              float g=glowAt(S,q.x,q.y);gs=gs+mk(g,g,g)*(hit?1.f:0.f);}
            L=L+T*mk(0.50f,0.72f,1.f)*(gs.x*0.3333f*S->glowS*min(1.f,te*0.06f));}
          else{float zt=S->glowH*3;float t0=0,t1=te;if(d.z<0&&o.z>zt)t0=min((zt-o.z)/d.z,t1);else if(d.z>0&&o.z<zt)t1=min(t1,(zt-o.z)/d.z);float dl=max(t1-t0,0.f);
            for(uniform int k=0;k<4;k++){float u=(k+a)*0.25f;float tt=t0+dl*u*u;v3 q=o+d*tt;float g=glowAt(S,q.x,q.y)*exp(-clamp(q.z/S->glowH,0.f,30.f))*2*u;gs=gs+mk(g,g,g);}
            L=L+T*mk(0.80f,0.86f,1.f)*(gs.x*0.25f*dl*S->glowS);}
        }
        L=L+T*Lf;T=T*tr;
      }
      if(!hit){
        v3 e=envl(S,d,!first);if(!first){float m=max(e.x,max(e.y,e.z));e=e*min(1.f,C->clampI/max(1e-6f,m));}
        L=L+T*e;
        if(first){aAlb=mk(0.05f,0.05f,0.05f);aNor=mk(0,0,0);first=false;}
        bounce=1000;
      }else{
        Hit H;fetch(C,S,rh,H);int mat=H.I.mat;v3 col=mk(H.I.col[0],H.I.col[1],H.I.col[2]);
        if(first){tacc+=t*us;aDep=tacc;aScn=scn;}
        if(mat==M_PORTAL){ // 传送门: 换坐标系, 继续走
          int k=(int)H.I.par;
          uniform Portal * uniform P=(uniform Portal * uniform)&C->po[0];
          v3 p2=mk(P[k].M[0]*H.p.x+P[k].M[1]*H.p.y+P[k].M[2]*H.p.z+P[k].T[0],P[k].M[3]*H.p.x+P[k].M[4]*H.p.y+P[k].M[5]*H.p.z+P[k].T[1],P[k].M[6]*H.p.x+P[k].M[7]*H.p.y+P[k].M[8]*H.p.z+P[k].T[2]);
          v3 d2=mk(P[k].M[0]*d.x+P[k].M[1]*d.y+P[k].M[2]*d.z,P[k].M[3]*d.x+P[k].M[4]*d.y+P[k].M[5]*d.z,P[k].M[6]*d.x+P[k].M[7]*d.y+P[k].M[8]*d.z);
          d=norm(d2);o=p2;scn=P[k].dst;us=us/P[k].s;bool dead=false;foreach_unique(q in scn){if((void * uniform)C->sc[q].scene==NULL)dead=true;}if(dead)bounce=1000;
        }else if(mat==M_SCREEN){ // 屏幕表面: 远看是一整块平滑画面, 近了按概率让开, 露出后面真的灯
          float a,b;rnd2(R,nm,a,b);
          if(!first||a>S->scrA){o=H.p+d*(0.03f*S->unit);iter=iter;}
          else{
            H.p.x=H.p.x-S->scrOff;H.p.y=H.p.y+S->scrOff;float ux=(H.p.x+160.5f)*8-0.5f,uy=(90.5f-H.p.y)*8-0.5f; // 数字那层的格子中心差半格，换画法时先对齐
            float fx=clamp(ux,0.f,2558.9f),fy=clamp(uy,0.f,1438.9f);int ix=(int)fx,iy=(int)fy;float fu=fx-ix,fv=fy-iy;int q=iy*2560+ix;const uniform float * uniform U=S->ui;
            #pragma ignore warning(perf)
            float g=lerp(fv,lerp(fu,U[q],U[q+1]),lerp(fu,U[q+2560],U[q+2561]));
            bool cur=H.p.x>43.f&&H.p.x<47.5f&&abs(H.p.y)<40.f;if(cur)g=g*S->cursor;
            float vx=(H.p.x-28)/170,vy=(H.p.y-4)/110;float vg=exp(-min(vx*vx*1.4f+vy*vy*1.6f,20.f));
            v3 bg=mk(0.0018f,0.0030f,0.0080f)+mk(0.0045f,0.010f,0.027f)*vg;
            // 输入框里面比外面亮一点点
            float bx=max(abs(H.p.x-31.5f)-76.f,0.f),by=max(abs(H.p.y)-26.f,0.f);float rd=sqrt(bx*bx+by*by);bg=bg+mk(0.0035f,0.006f,0.014f)*sstep(24.5f,23.5f,rd);
            v3 tint=cur?mk(0.35f,0.85f,1.f):mk(0.93f,0.97f,1.f);
            v3 e=bg+tint*(g*3.0f);
            v3 rr=mk(d.x,d.y,-d.z);float st=rr.x*0.86f+rr.y*0.52f;                                  // 玻璃上斜着的一道柔光
            float sh=sstep(0.10f,0.0f,abs(st+0.26f))*0.7f+sstep(0.030f,0.0f,abs(st+0.44f))*0.5f;e=e+mk(0.55f,0.75f,1.f)*(sh*0.018f);
            L=L+T*e;aAlb=mk(1,1,1);aNor=mk(0,0,1);aDep=t;first=false;bounce=1000;}
        }else{
          v3 n=H.n;v3 ng=H.ng;if(dot(ng,d)>0){ng=ng*-1.f;}
          if(dot(n,ng)<0)n=norm(n-ng*(1.02f*dot(n,ng)));
          v3 V=d*-1.f;
          float rough=H.I.rough;v3 q=H.q;v3 h=mk(H.I.h[0],H.I.h[1],H.I.h[2]);
          v3 emit=mk(0,0,0);v3 F0=mk(0.045f,0.045f,0.045f);v3 dif=mk(0,0,0);bool metal=false;
          float px=t*C->tany*2/C->H*2;                                    // 像素脚印, 用来关掉太细的纹理
          if(mat==M_METAL||mat==M_WIRE){
            metal=true;F0=col;
            float w=min(h.y,h.z);uniform float g=S->grain;
            float fr=g/max(w,1e-4f);float fade=sat(1.3f-px*fr*1.5f);
            if(fade>0&&bounce<=1){
              float ed;int id=voro(q*fr+mk(H.I.seed*17,0,0),ed);
              v3 rv=mk((id&1023)/1023.f-0.5f,((id>>10)&1023)/1023.f-0.5f,((id>>20)&1023)/1023.f-0.5f);
              n=norm(n+rv*(S->k[1]*fade));
              float tone=((id>>5)&255)/255.f;
              F0=F0*(1-S->k[2]*fade*tone);
              rough=rough*(1+0.5f*fade*(((id>>13)&255)/255.f-0.4f));
              float gr=sstep(0.055f,0.0f,ed)*fade;F0=F0*(1-0.30f*gr);
              // 抛光细划痕, 顺着线长
              float sc=vnoise(mk(q.x*fr*0.25f,q.y*fr*9,q.z*fr*9))-0.5f;v3 bt=toWorld(H.I,mk(0,1,0));
              n=norm(n+bt*(sc*0.10f*fade));
              // 氧化斑
              float oxi=vnoise(q*(fr*0.45f)+mk(9,H.I.seed*31,2));oxi=sstep(0.55f,0.95f,oxi)*fade*S->k[0];
              F0=F0*mix3(mk(1,1,1),mk(0.60f,0.45f,0.42f),oxi);rough=rough+0.16f*oxi;
            }
            if(H.I.emis>0){
              // 信号线: 导体顶面和侧面嵌一条细亮线, 脉冲在里面跑
              float m=max(sstep(0.11f,0.07f,abs(q.y)/h.y)*(abs(H.no.z)>0.8f?1.f:0.f),sstep(0.13f,0.08f,abs(q.z)/h.z)*(abs(H.no.y)>0.8f?1.f:0.f));
              float s=q.x+H.I.par;float c=comet(s,H.I.seed,S->time,S->pulse,S->pulse*0.055f)+0.35f*comet(s,H.I.seed*3.7f+0.31f,S->time*2,S->pulse*0.61f,S->pulse*0.03f);
              v3 pc=mix3(mk(0.10f,0.55f,1.0f),mk(0.62f,0.95f,1.0f),sat(c*1.6f));emit=pc*(H.I.emis*m*(c+0.004f));F0=F0*(1-0.8f*m);
            }
          }else if(mat==M_LAMP){
            float c=max(0.02f,-dot(n,d));uniform float eta=1/1.5f;float k=1-eta*eta*(1-c*c);
            v3 rd=norm(d*eta+n*(eta*c-sqrt(max(0.f,k))));
            float det=sat(1.4f-px*70);
            emit=lampInside(q,toLocal(H.I,rd),h,col,H.I.emis,S->lampE,det,S->k);
            float f=0.04f+0.96f*p5(1-c);emit=emit*(1-f);
            float sm=sstep(0.55f,0.8f,vnoise(q*mk(30,9,30)+mk(H.I.seed*50,0,0)))*sat(1.2f-px*30);rough=rough+0.13f*sm;
            // 纯镜面的一层玻璃皮
          }else if(mat==M_DIGIT){
            metal=true;F0=col;float f=sstep(0.55f,0.95f,H.no.z);
            float v=H.I.emis;
            float gl=0.80f+0.35f*vnoise(q*mk(9,9,9)+mk(H.I.seed*99,0,0));
            v3 cold=mix3(mk(0.42f,0.66f,1.0f),mk(0.90f,0.96f,1.0f),sat(v*1.1f));
            if(S->k[2]>0){v3 rgb=H.I.par<0.5f?mk(1,0.03f,0.02f):(H.I.par<1.5f?mk(0.03f,1,0.08f):mk(0.03f,0.12f,1.1f));cold=mix3(cold,rgb*1.7f,S->k[2]);}
            float ex=1-sstep(0.0f,0.9f,H.no.z);float gy=0.62f+0.55f*sat(0.5f-q.y/h.y*1.0f);   // 正面从下往上渐暗, 边沿更亮, 像厚玻璃里透光
            v3 side=mk(0.06f,0.30f,1.0f)*(S->k[0]*(0.04f+1.5f*pow(max(1e-3f,sat(q.z/h.z*3.3f+0.5f)),2.2f)))+mk(0.30f,0.72f,1.0f)*(S->k[1]*ex*sstep(0.05f,0.5f,H.no.z));
            emit=(cold*(f*gl*gy)+side*(1-f))*(S->lampE*v);
            float fr=S->grain;float fade=sat(1.3f-px*fr*2);
            if(fade>0){float ed;int id=voro(H.q*fr+mk(H.I.seed*17,0,0),ed);v3 rv=mk((id&1023)/1023.f-0.5f,((id>>10)&1023)/1023.f-0.5f,((id>>20)&1023)/1023.f-0.5f);
              n=norm(n+rv*(0.10f*fade));float sc=vnoise(mk(q.x*140,q.y*5,q.z*5))-0.5f;n=norm(n+toWorld(H.I,mk(1,0,0))*(sc*0.12f*sat(1.2f-px*140)));
              rough=rough*(1+0.6f*fade*(((id>>13)&255)/255.f-0.4f));}
          }else if(mat==M_GLOW){emit=col*H.I.emis;F0=mk(0,0,0);
          }else{ // 黑色隔墙 / 基板 / 底砖
            dif=col;float fr=S->grain;float fade=sat(1.3f-px*fr*2);
            float nz=vnoise(H.p*(fr*0.5f))*fade;rough=rough*(0.75f+0.6f*nz);
            float sc=(vnoise(H.p*(fr*6))-0.5f)*sat(1.2f-px*fr*6);n=norm(n+mk(sc,-sc*0.7f,sc*0.4f)*0.10f);
            F0=mk(0.05f,0.05f,0.055f);
            if(H.I.emis>0)emit=mk(0.55f,0.92f,1.0f)*H.I.emis;
          }
          if(first){aAlb=metal?F0:(mat==M_LAMP||mat==M_GLOW?mk(1,1,1):dif+0.05f);float le=max(emit.x,max(emit.y,emit.z));if(mat!=M_LAMP)aAlb=mix3(aAlb,mk(1,1,1),sat(le));aNor=n;}
          v3 e=emit;if(!first){float m=max(e.x,max(e.y,e.z));e=e*min(1.f,C->clampI/max(1e-6f,m));}
          L=L+T*e;
          first=false;
          if(mat==M_GLOW||bounce>=C->depth){
            // 最后一跳: 用环境近似代替再追
            if(mat!=M_GLOW)L=L+T*(metal?F0:dif)*umk(S->amb);
            bounce=1000;
          }else{
            float nv=max(0.02f,dot(n,V));float al=max(0.002f,rough*rough);float u1,u2;
            // ---- 主光直接照明, 一根阴影光线
            if(S->sunC[0]+S->sunC[1]+S->sunC[2]>0&&bounce<=1){
              rnd2(R,nm,u1,u2);v3 l=cone(umk(S->sunD),S->sunCone,u1,u2);float nl=dot(n,l);
              if(nl>0&&dot(ng,l)>0){
                v3 hh=norm(l+V);float nh=dot(n,hh),vh=sat(dot(V,hh));
                v3 F=F0+(mk(1,1,1)-F0)*p5(1-vh);v3 f=F*ggxDG(nl,nv,nh,max(al,0.03f))+dif*(1/PI);
                v3 c=T*f*umk(S->sunC)*nl;float m=max(c.x,max(c.y,c.z));
                if(m>1e-3f){if(!occl(S,H.p+ng*(1e-3f*S->unit),l,1e5f))L=L+c*min(1.f,C->clampI/m);}
              }
            }
            float ul,uu;rnd2(R,nm,ul,uu);rnd2(R,nm,u1,u2);
            float pd=metal||mat==M_LAMP?0.f:lum(dif)/(lum(dif)+0.06f+0.4f*p5(1-nv));pd=metal||mat==M_LAMP?0.f:clamp(pd,0.15f,0.6f);
            v3 nd;v3 w;
            if(ul<pd){v3 tt,bb;onb(n,tt,bb);float r=sqrt(u1),ph=2*PI*u2;nd=norm(tt*(r*cos(ph))+bb*(r*sin(ph))+n*sqrt(max(0.f,1-u1)));w=dif/pd;}
            else{
              v3 hh=vndf(V,n,al,u1,u2);nd=norm(hh*(2*dot(V,hh))-V);float nl=max(0.f,dot(n,nd));float a2=al*al;
              float g=2*nl*nv/(nl*lam(nv,a2)+nv*lam(nl,a2)+1e-6f);float g1=2*nv/(nv+lam(nv,a2));
              v3 F=F0+(mk(1,1,1)-F0)*p5(1-sat(dot(V,hh)));w=F*(min(1.f,g/max(1e-4f,g1))/(1-pd));if(nl<=0)w=mk(0,0,0);
            }
            float gn=dot(nd,ng);if(gn<0.0f)nd=norm(nd-ng*(1.98f*gn));
            T=T*w;d=nd;o=H.p+ng*(2e-4f*S->unit*(1+t*0.02f));bounce++;
            float m=max(T.x,max(T.y,T.z));
            if(m<0.015f)bounce=1000;
            else if(m<0.25f){float a,b;rnd2(R,nm,a,b);if(a>m*4)bounce=1000;else T=T/(m*4);}
          }
        }
      }
    }
  }
  return L;
}

export void renderTile(const uniform Ctx * uniform C,uniform int x0,uniform int y0,uniform int x1,uniform int y1){
  uniform int W=C->W,H=C->H;
  for(uniform int by=y0;by<y1;by+=4)for(uniform int bx=x0;bx<x1;bx+=4){
    int x=bx+(programIndex&3),y=by+(programIndex>>2);
    if(x<x1&&y<y1){
      int i=y*W+x;v3 A=mk(0,0,0),AA=mk(0,0,0),NN=mk(0,0,0);float dm=1e6f;int sid0=0;
      for(uniform int s=0;s<C->spp;s++){
        Rng R;R.px=hash((unsigned int)i*7919u+(unsigned int)C->frame*104729u);R.s=s;R.dim=0;
        float a,b,la,lb,tm,t2;rnd2(R,C->spp-1,a,b);rnd2(R,C->spp-1,la,lb);rnd2(R,C->spp-1,tm,t2);
        // 高斯样的像素滤波(帐篷核)
        float fx=a<0.5f?sqrt(2*a)-1:1-sqrt(2-2*a),fy=b<0.5f?sqrt(2*b)-1:1-sqrt(2-2*b);
        float sx=((x+0.5f+fx*0.85f)/W*2-1)*C->tanx,sy=(1-(y+0.5f+fy*0.85f)/H*2)*C->tany;
        v3 co=mix3(umk(C->c0.o),umk(C->c1.o),tm),cf=norm(mix3(umk(C->c0.f),umk(C->c1.f),tm)),cr=norm(mix3(umk(C->c0.r),umk(C->c1.r),tm)),cu=norm(mix3(umk(C->c0.u),umk(C->c1.u),tm));
        v3 dir=cf+cr*sx+cu*sy;
        // 圆光圈, 略偏边缘亮, 像老镜头
        float lr=pow(la,0.44f)*C->lens,lp=2*PI*lb;float lx=lr*cos(lp)*0.86f,ly=lr*sin(lp);
        v3 org=co+cr*lx+cu*ly;v3 fp=co+dir*C->focus;v3 dd=norm(fp-org);
        int scn=C->camScene;
        // 镜头面有一部分已经过门: 那些光线直接从门后的坐标系出发
        for(uniform int k=0;k<C->npo;k++){const uniform Portal * uniform P=&C->po[k];
          if(scn==P->src){v3 rel=org-umk(P->c);float sd=dot(rel,umk(P->n));
            if(sd<0&&sd>-P->hu*2&&abs(dot(rel,umk(P->u)))<P->hu&&abs(dot(rel,umk(P->v)))<P->hv){
              v3 p2=mk(P->M[0]*org.x+P->M[1]*org.y+P->M[2]*org.z+P->T[0],P->M[3]*org.x+P->M[4]*org.y+P->M[5]*org.z+P->T[1],P->M[6]*org.x+P->M[7]*org.y+P->M[8]*org.z+P->T[2]);
              v3 d2=mk(P->M[0]*dd.x+P->M[1]*dd.y+P->M[2]*dd.z,P->M[3]*dd.x+P->M[4]*dd.y+P->M[5]*dd.z,P->M[6]*dd.x+P->M[7]*dd.y+P->M[8]*dd.z);
              org=p2;dd=norm(d2);scn=P->dst;}}}
        v3 al,nn;al=mk(0,0,0);nn=mk(0,0,0);float dp;
        int si;v3 L=radiance(C,org,dd,scn,R,al,nn,dp,si);
        L=mk(fin(L.x),fin(L.y),fin(L.z));nn=mk(fin(nn.x),fin(nn.y),fin(nn.z));al=mk(fin(al.x),fin(al.y),fin(al.z));
        A=A+L;AA=AA+al;NN=NN+nn;dm=s==0?dp:min(dm,dp);if(s==0)sid0=si;
      }
      uniform float is=1.f/C->spp;
      #pragma ignore warning(perf)
      {C->rgb[i*3]=A.x*is;C->rgb[i*3+1]=A.y*is;C->rgb[i*3+2]=A.z*is;
      C->alb[i*3]=min(1.f,AA.x*is);C->alb[i*3+1]=min(1.f,AA.y*is);C->alb[i*3+2]=min(1.f,AA.z*is);
      C->nor[i*3]=NN.x*is;C->nor[i*3+1]=NN.y*is;C->nor[i*3+2]=NN.z*is;C->dep[i]=dm;C->sid[i]=sid0;}
    }
  }
}

// ---------- 调色: AgX
//
// 曲线和两个颜色矩阵来自 Minimal AgX：https://iolite-engine.com/blog_posts/minimal_agx_implementation
//
// MIT License
//
// Copyright (c) 2024 Missing Deadlines (Benjamin Wrensch)
//
// Permission is hereby granted, free of charge, to any person obtaining a copy
// of this software and associated documentation files (the "Software"), to deal
// in the Software without restriction, including without limitation the rights
// to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
// copies of the Software, and to permit persons to whom the Software is
// furnished to do so, subject to the following conditions:
//
// The above copyright notice and this permission notice shall be included in
// all copies or substantial portions of the Software.
//
// THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
// IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
// FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
// AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
// LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
// OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
// SOFTWARE.
inline float agxc(float x){float x2=x*x;float x4=x2*x2;return 15.5f*x4*x2-40.14f*x4*x+31.96f*x4-6.868f*x2*x+0.4298f*x2+0.1191f*x-0.00232f;}
struct Grade{float pure,expo,contrast,satu,vig,ca,grain;float lift[3],gain[3];int seed;};
export void tonemapRow(uniform float src[],uniform unsigned int8 out[],uniform int W,uniform int H,uniform int y,const uniform Grade &g){
  uniform float cy=(y+0.5f-H*0.5f)/(H*0.5f);
  foreach(x=0...W){
    float cx=(x+0.5f-W*0.5f)/(H*0.5f);float r2=(cx*cx+cy*cy)/(1+sq(W/(float)H));
    // 径向色散: 红绿蓝各取一处
    v3 c;
    for(uniform int k=0;k<3;k++){
      float s=1+(k-1)*g.ca*r2;float fx=clamp((cx*s)*(H*0.5f)+W*0.5f-0.5f,0.f,W-1.001f),fy=clamp((cy*s)*(H*0.5f)+H*0.5f-0.5f,0.f,H-1.001f);
      int ix=(int)fx,iy=(int)fy;float u=fx-ix,v=fy-iy;int b=(iy*W+ix)*3+k;
      #pragma ignore warning(perf)
      float val=lerp(v,lerp(u,src[b],src[b+3]),lerp(u,src[b+W*3],src[b+W*3+3]));
      if(k==0)c.x=val;else if(k==1)c.y=val;else c.z=val;
    }
    float vg=1/sq(1+g.vig*r2);c=c*(g.expo*vg);
    c=c*umk(g.gain)+umk(g.lift);c=mk(max(c.x,0.f),max(c.y,0.f),max(c.z,0.f));
    v3 a=mk(0.842479062253094f*c.x+0.0784335999999992f*c.y+0.0792237451477643f*c.z,0.0423282422610123f*c.x+0.878468636469772f*c.y+0.0791661274605434f*c.z,0.0423756549057051f*c.x+0.0784336f*c.y+0.879142973793104f*c.z);
    a=mix3(a,c,g.pure);
    uniform float lo=-12.47393f,hi=4.026069f;
    a=mk(sat((log(max(a.x,1e-10f))*1.442695f-lo)/(hi-lo)),sat((log(max(a.y,1e-10f))*1.442695f-lo)/(hi-lo)),sat((log(max(a.z,1e-10f))*1.442695f-lo)/(hi-lo)));
    a=mk(sat(agxc(a.x)),sat(agxc(a.y)),sat(agxc(a.z)));
    // look: 对比和饱和
    a=mk(pow(max(a.x,1e-5f),g.contrast),pow(max(a.y,1e-5f),g.contrast),pow(max(a.z,1e-5f),g.contrast));float l=lum(a);a=mk(l,l,l)+(a-mk(l,l,l))*g.satu;
    v3 o=mk(1.19687900512017f*a.x-0.0980208811401368f*a.y-0.0990297440797205f*a.z,-0.0528968517574562f*a.x+1.15190312990417f*a.y-0.0989611768448433f*a.z,-0.0529716355144438f*a.x-0.0980434501171241f*a.y+1.15107367264116f*a.z);
    o=mix3(o,a,g.pure);
    // 胶片颗粒: 中间调最重
    unsigned int hs=hash((unsigned int)(y*W+x)*31u+(unsigned int)g.seed*977u);float n1=(hs&1023)/1023.f+((hs>>10)&1023)/1023.f-1.f;float n2=((hs>>20)&1023)/1023.f-0.5f;
    float lm=sat(lum(o));float amp=g.grain*(0.35f+1.3f*sqrt(lm)*(1-lm));
    o=o+mk(n1+n2*0.5f,n1,n1-n2*0.5f)*amp;
    int R8=(int)(sat(o.x)*255+0.5f),G8=(int)(sat(o.y)*255+0.5f),B8=(int)(sat(o.z)*255+0.5f);
    uniform int row=y*W;
    #pragma ignore warning(perf)
    {out[(row+x)*3]=(unsigned int8)R8;out[(row+x)*3+1]=(unsigned int8)G8;out[(row+x)*3+2]=(unsigned int8)B8;}
  }
}
