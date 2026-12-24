// 一个只管这部短片的光线追踪器：软胶小家伙 + 软阴影 + 一次弹射 + 景深 + 光束。每个像素只由 (帧, 像素, 采样序号) 决定。
#define RTC_GEOMETRY_INSTANCE_ARRAY
#include <embree4/rtcore.isph>
#undef PI
#define PI 3.14159265f
#define OBJF 64
#define MAT_RUBBER 0
#define MAT_MATTE 1
#define MAT_SCREEN 2
#define MAT_TINT 3   // 软胶，但 R 里存的是每个顶点的染色倍数（手用：指尖指节偏粉），部件 2 是指甲，更亮更滑
#define PART_NAIL 2
#define PART_BODY 0
#define PART_LIMB 1

struct Mesh { uniform float* uniform P; uniform float* uniform N; uniform float* uniform R; uniform int* uniform T; uniform uint8* uniform part; };
struct Light { float p[3]; float u[3]; float v[3]; float c[3]; float dir[3]; float cosO; float cosI; float vol; int disk; float reach; };
struct Tex { uniform float* uniform d; int w; int h; };
struct Scene {
  RTCScene scene; uniform Mesh* uniform mesh; uniform float* uniform obj; int nobj;
  uniform Light* uniform lights; int nl;
  float cam0[12]; float cam1[12]; float fx, fy, cx, cy; float lens; float focus;
  float skyT[3]; float skyH[3]; float skyB[3]; float amb;
  float fogc[3]; float fogd; float volD;
  uniform uint8* uniform glo; int gn, gw, gh; uniform uint8* uniform ghi; int hn, hw, hh; uniform int* uniform hmap;
  uniform Tex* uniform tex; int ntex;
  int w,h,spp,seed; float clampv; int gi; int refl;
};
typedef float<3> V3;
inline float dot3(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline V3 cross3(V3 a,V3 b){V3 r={a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};return r;}
inline V3 nrm(V3 a){return a*rsqrt(max(1e-20f,dot3(a,a)));}
inline V3 v3(float x,float y,float z){V3 r={x,y,z};return r;}
inline V3 mixv(V3 a,V3 b,float t){return a+(b-a)*t;}
inline float sat(float x){return clamp(x,0.f,1.f);}
inline float sst(float a,float b,float x){float t=sat((x-a)/(b-a));return t*t*(3-2*t);}
inline float fract(float x){return x-floor(x);}
inline unsigned int hsh(unsigned int x){x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;x^=x>>16;return x;}
struct Smp { unsigned int h; int s; int d; };
inline V3 rnd2(Smp &q){ // R2 序列加逐像素旋转
  unsigned int a=hsh(q.h+q.d*0x9e3779b9u); unsigned int b=hsh(a^0x5bd1e995u); q.d++;
  float s=q.s+1; V3 r={fract((a>>8)*(1.f/16777216.f)+s*0.7548776662f), fract((b>>8)*(1.f/16777216.f)+s*0.5698402910f),0}; return r; }
inline void basis(V3 n,V3 &t,V3 &b){float s=n.z>=0?1.f:-1.f;float a=-1/(s+n.z);float c=n.x*n.y*a;t=v3(1+s*n.x*n.x*a,s*c,-s*n.x);b=v3(c,s+n.y*n.y*a,-n.y);}
inline V3 sky(uniform Scene &S,V3 d){V3 T={S.skyT[0],S.skyT[1],S.skyT[2]},H={S.skyH[0],S.skyH[1],S.skyH[2]},B={S.skyB[0],S.skyB[1],S.skyB[2]};
  float u=d.z; return u>0?mixv(H,T,sqrt(max(0.f,u))):mixv(H,B,sqrt(max(0.f,-u)));}

inline float sampG(uniform uint8* uniform A,uniform int w,uniform int h,int id,float u,float v){ // SDF 双线性
  float x=clamp(u*w-.5f,0.f,w-1.001f),y=clamp(v*h-.5f,0.f,h-1.001f);int ix=(int)x,iy=(int)y;float fx=x-ix,fy=y-iy;
  int64 o=(int64)id*(w*h)+iy*w+ix;
  float a=A[o],b=A[o+1],c=A[o+w],d=A[o+w+1];
  return ((a*(1-fx)+b*fx)*(1-fy)+(c*(1-fx)+d*fx)*fy)*(1.f/255);}
inline V3 sampT(uniform Tex &t,float u,float v){float x=clamp(u*t.w-.5f,0.f,t.w-1.001f),y=clamp(v*t.h-.5f,0.f,t.h-1.001f);int ix=(int)x,iy=(int)y;float fx=x-ix,fy=y-iy;int o=(iy*t.w+ix)*3;
  V3 r; uniform int W=t.w*3;
  r.x=(t.d[o]*(1-fx)+t.d[o+3]*fx)*(1-fy)+(t.d[o+W]*(1-fx)+t.d[o+W+3]*fx)*fy;
  r.y=(t.d[o+1]*(1-fx)+t.d[o+4]*fx)*(1-fy)+(t.d[o+W+1]*(1-fx)+t.d[o+W+4]*fx)*fy;
  r.z=(t.d[o+2]*(1-fx)+t.d[o+5]*fx)*(1-fy)+(t.d[o+W+2]*(1-fx)+t.d[o+W+5]*fx)*fy;return r;}

struct Hit { V3 P,N,R; V3 alb; V3 emi; float rough,coat,sss,spec; float t; int obj; int mat; };

// 脸：眼睛、眼皮、腮红、嘴，全画在休止姿态坐标上（x 左右，z 高，正面朝 -y）
inline void face(uniform float* varying F,V3 R,V3 &alb,V3 &N,V3 xT,V3 zT,V3 &emi,float &rough,float &coat,V3 base){
  float ez=F[13],er=F[14],es=F[12]; if(er<=0) return;
  float sx=R.x>=0?1.f:-1.f; float ax=abs(R.x);
  // 腮红
  float bl=F[8]; { float dx=(ax-es-er*1.05f)/(er*.75f),dz=(R.z-(ez-er*1.15f))/(er*.45f); float b=bl*exp(-(dx*dx+dz*dz)); alb=mixv(alb,v3(1.f,.32f,.28f),sat(b)); }
  float rx=er*F[4]*.86f, rz=er*F[4]*1.12f;
  float x=(ax-es)/rx, z=(R.z-ez)/rz; float r2=x*x+z*z;
  float edge=sst(1.06f,.97f,sqrt(r2));
  if(r2<1.2f){
    // 上下眼皮：把椭圆裁掉一段
    float top=1.f-2.f*F[2]+F[5]*x*.55f - .18f*x*x; float bot=-1.f+2.f*F[3]-.35f*x*x*F[3];
    float open=sst(-.05f,.05f,top-z)*sst(-.05f,.05f,z-bot);
    float m=edge*open;
    V3 dark={.012f,.010f,.016f};
    V3 c=dark; 
    float gx=F[0]*sx, gz=F[1];
    if(F[15]>.5f){ // 眼白加瞳仁
      float px=(x-gx*.42f),pz=(z-gz*.42f); float pr=sqrt(px*px+pz*pz)/ (0.62f*F[9]);
      V3 wh={.86f,.86f,.84f}; V3 ir=mixv(v3(.20f,.10f,.05f),v3(.02f,.015f,.02f),sst(.75f,.5f,pr)); c=mixv(ir,wh,sst(.96f,1.04f,pr)); c=c*(1-.35f*sst(.3f,1.f,z)); }
    else { c=mixv(dark,v3(.10f,.075f,.11f),sst(.2f,-1.f,z)*.8f); }
    // 高光
    float h1=sqrt((x*sx+.30f-gx*sx*.25f)*(x*sx+.30f-gx*sx*.25f)+(z-.38f-gz*.2f)*(z-.38f-gz*.2f)); float h2=sqrt((x*sx-.28f-gx*sx*.25f)*(x*sx-.28f-gx*sx*.25f)+(z+.34f-gz*.2f)*(z+.34f-gz*.2f));
    float hl=sst(.27f,.21f,h1)+.55f*sst(.15f,.10f,h2)*(1+F[10]);
    alb=mixv(alb,c,m); emi=emi*(1-m)+v3(.9f,.95f,1.f)*(hl*m*F[11]); rough=rough*(1-m)+.08f*m; coat=max(coat,m);
    // 眼珠鼓起来的法线
    N=nrm(N+(xT*(x*sx)+zT*z)*(.45f*m));
    // 眼皮线
    float lid=edge*(1-open); float ln=edge*(sst(.10f,.03f,abs(z-top))*(F[2]>.02f?1.f:0.f)+sst(.10f,.03f,abs(z-bot))*(F[3]>.05f?1.f:0.f));
    alb=mixv(alb,base*.92f,lid*(1-sat(ln))); alb=mixv(alb,base*.22f,sat(ln)*.9f);
  }
  // 嘴
  if(F[7]>0||F[6]!=0){ float mw=er*(.55f+.25f*abs(F[6])),mz=ez-er*1.28f; float mx=R.x/mw; if(abs(mx)<1.15f){ float cv=mz+F[6]*er*.30f*(mx*mx-.5f); float dz=R.z-cv; float th=er*.075f;
      float ope=F[7]*er*.7f*sqrt(max(0.f,1-mx*mx)); float inside=sst(-.01f,.01f,dz+ope)*sst(.01f,-.01f,dz)*sst(1.02f,.95f,abs(mx))*(F[7]>.02f?1.f:0.f);
      float line=sst(th,th*.45f,abs(dz))*sst(1.08f,.95f,abs(mx)); alb=mixv(alb,base*.16f,line*.95f); alb=mixv(alb,v3(.16f,.02f,.03f),inside);} }
}

inline void shadeHit(uniform Scene &S,int oid,int pid,float u,float v,V3 rd,V3 &P,Hit &h,uniform bool full){
  uniform float* varying O=S.obj+oid*OBJF; int mid=(int)O[21]; h.mat=(int)O[20]; h.obj=oid;
  uniform Mesh* varying M=S.mesh+mid; int a=M->T[pid*3],b=M->T[pid*3+1],c=M->T[pid*3+2]; float w=1-u-v;
  V3 n; V3 R;
  n.x=M->N[a*3]*w+M->N[b*3]*u+M->N[c*3]*v; n.y=M->N[a*3+1]*w+M->N[b*3+1]*u+M->N[c*3+1]*v; n.z=M->N[a*3+2]*w+M->N[b*3+2]*u+M->N[c*3+2]*v;
  R.x=M->R[a*3]*w+M->R[b*3]*u+M->R[c*3]*v; R.y=M->R[a*3+1]*w+M->R[b*3+1]*u+M->R[c*3+1]*v; R.z=M->R[a*3+2]*w+M->R[b*3+2]*u+M->R[c*3+2]*v;
  V3 X={O[0],O[4],O[8]},Y={O[1],O[5],O[9]},Z={O[2],O[6],O[10]};
  V3 cx=cross3(Y,Z),cy=cross3(Z,X),cz=cross3(X,Y);
  V3 N=nrm(cx*n.x+cy*n.y+cz*n.z); if(dot3(N,rd)>0){ N=nrm(N-rd*(dot3(N,rd)*1.02f)); }
  V3 col={O[12],O[13],O[14]}; float glow=O[15]; V3 gc={O[16],O[17],O[18]};
  h.R=R; h.rough=O[19]; h.coat=O[24]; h.spec=O[25]; h.sss=O[26]; h.emi=v3(0,0,0); h.alb=col;
  int part=M->part[pid];
  if(h.mat==MAT_SCREEN){ int ti=(int)O[22]; V3 e=v3(0,0,0); if(S.ntex>0){ e=sampT(S.tex[extract(ti,0)],R.x,1-R.y); foreach_unique(q in ti){ if(q>=0&&q<S.ntex) e=sampT(S.tex[q],R.x,1-R.y);} } h.emi=e*glow; h.alb=v3(.02f,.02f,.02f); }
  else if(h.mat==MAT_RUBBER){
    float ndv=sat(-dot3(N,rd));
    uniform float* varying F=O+28;
    float gm=0;
    if(full && part==PART_BODY && R.y<0){
      face(F,R,h.alb,N,nrm(X),nrm(Z),h.emi,h.rough,h.coat,col);
      int gi=(int)O[22]; float gs=O[52],gz=O[53];
      if(gi>=0&&gs>0){ float gu=(R.x/gs)*.5f+.5f, gv=.5f-(R.z-gz)/gs; if(gu>0&&gu<1&&gv>0&&gv<1){
          int hi=S.hn>0?S.hmap[gi]:-1; float d; float k;
          if(hi>=0){d=sampG(S.ghi,S.hw,S.hh,hi,gu,gv);k=.03f;} else {d=sampG(S.glo,S.gw,S.gh,gi,gu,gv);k=.09f;}
          gm=sst(.5f-k,.5f+k,d); V3 ink={O[48],O[49],O[50]}; h.alb=mixv(h.alb,ink,gm); h.emi=h.emi+ink*(gm*O[51]); h.rough=h.rough+(.12f)*gm; } }
    }
    // 体内的灯：芯子亮，边上深
    float core=pow(ndv,1.6f); float belly=.55f+.45f*exp(-(R.z-.55f)*(R.z-.55f)*3.f);
    V3 g=mixv(gc*col*.55f,gc,core)*(glow*(.28f+.72f*core)*belly); h.emi=h.emi+g*(1-.75f*gm*(O[51]>0?0.f:1.f))*(sat(1-h.coat*0));
  } else if(h.mat==MAT_TINT){ h.alb=col*R; h.emi=gc*glow; if(part==PART_NAIL){ h.rough=h.rough*.55f; h.coat=max(h.coat,.9f); h.spec=h.spec*1.5f; } }
  else { h.emi=gc*glow; }
  h.N=N;
}

inline bool occl(uniform Scene &S,V3 P,V3 d,float tn,float tf){ RTCRay r; r.org_x=P.x;r.org_y=P.y;r.org_z=P.z;r.dir_x=d.x;r.dir_y=d.y;r.dir_z=d.z;r.tnear=tn;r.tfar=tf;r.time=0;r.mask=-1;r.flags=0;r.id=0;
  uniform RTCOccludedArguments a; rtcInitOccludedArguments(&a); a.feature_mask=(uniform RTCFeatureFlags)(RTC_FEATURE_FLAG_TRIANGLE|RTC_FEATURE_FLAG_INSTANCE_ARRAY); rtcOccludedV(S.scene,&r,&a); return r.tfar<0; }
inline bool isect(uniform Scene &S,V3 P,V3 d,float tn,float &t,int &oid,int &pid,float &u,float &v,uniform bool coh){ RTCRayHit q; q.ray.org_x=P.x;q.ray.org_y=P.y;q.ray.org_z=P.z;q.ray.dir_x=d.x;q.ray.dir_y=d.y;q.ray.dir_z=d.z;q.ray.tnear=tn;q.ray.tfar=1e9f;q.ray.time=0;q.ray.mask=-1;q.ray.flags=0;q.ray.id=0;q.hit.geomID=RTC_INVALID_GEOMETRY_ID;q.hit.instID[0]=RTC_INVALID_GEOMETRY_ID;
  uniform RTCIntersectArguments a; rtcInitIntersectArguments(&a); a.feature_mask=(uniform RTCFeatureFlags)(RTC_FEATURE_FLAG_TRIANGLE|RTC_FEATURE_FLAG_INSTANCE_ARRAY); if(coh)a.flags=RTC_RAY_QUERY_FLAG_COHERENT; rtcIntersectV(S.scene,&q,&a);
  t=q.ray.tfar; oid=q.hit.instPrimID[0]; pid=q.hit.primID; u=q.hit.u; v=q.hit.v; return q.hit.geomID!=RTC_INVALID_GEOMETRY_ID; }

inline V3 lightSample(uniform Light &l,V3 P,V3 r,V3 &L,float &dist){ // 返回未遮挡辐照（已含面积和距离）
  float a=r.x*2-1,b=r.y*2-1; if(l.disk){ float rr=sqrt(r.x),th=2*PI*r.y; a=rr*cos(th); b=rr*sin(th);} 
  V3 q={l.p[0]+l.u[0]*a+l.v[0]*b,l.p[1]+l.u[1]*a+l.v[1]*b,l.p[2]+l.u[2]*a+l.v[2]*b}; V3 d=q-P; float d2=dot3(d,d); dist=sqrt(d2); L=d*(1/dist);
  V3 ld={l.dir[0],l.dir[1],l.dir[2]}; float c=-dot3(L,ld); float s=l.cosO>-1?sst(l.cosO,l.cosI,c):1.f; float fall=1/(1+d2/(l.reach*l.reach)); // 可控衰减，远处不至于全黑
  V3 e={l.c[0],l.c[1],l.c[2]}; return e*(s*fall); }

inline V3 radiance(uniform Scene &S,V3 ro,V3 rd,Smp &q,V3 &aA,V3 &aN,float &aD){
  V3 out=v3(0,0,0); float t,u,v; int oid,pid; bool hit=isect(S,ro,rd,.001f,t,oid,pid,u,v,true);
  V3 fogc={S.fogc[0],S.fogc[1],S.fogc[2]};
  if(!hit){ out=sky(S,rd); aA=v3(sat(out.x),sat(out.y),sat(out.z)); aN=v3(0,0,0); aD=1e4f; t=400.f; }
  else {
    V3 P=ro+rd*t; Hit h; shadeHit(S,oid,pid,u,v,rd,P,h,true); aN=h.N; aD=t;
    V3 N=h.N, V=rd*-1.f; float ndv=max(.02f,dot3(N,V)); V3 Po=P+N*(.0015f*max(1.f,t*.15f));
    out=h.emi;
    aA=v3(sat(h.alb.x+h.emi.x),sat(h.alb.y+h.emi.y),sat(h.alb.z+h.emi.z));
    if(h.mat!=MAT_SCREEN){
      float al=h.rough*h.rough;
      for(uniform int i=0;i<S.nl;i++){ uniform Light &l=S.lights[i]; V3 L; float dist; V3 E=lightSample(l,P,rnd2(q),L,dist); float ndl=dot3(N,L); float w=h.sss*.55f; float df=max(0.f,(ndl+w)/(1+w)); 
        if(df>0 && (E.x+E.y+E.z)>1e-4f){ float tn=ndl<.05f?h.sss*.35f:.0f; if(!occl(S,Po,L,tn,dist-.01f)){
            V3 dc; V3 inv=(v3(1,1,1)-h.alb)*(h.sss*.55f); dc.x=pow(df,1+inv.x)/PI; dc.y=pow(df,1+inv.y)/PI; dc.z=pow(df,1+inv.z)/PI; // 明暗交界透出本色
            V3 H=nrm(L+V); float nh=sat(dot3(N,H)),vh=sat(dot3(V,H)); float a2=al*al; float d=nh*nh*(a2-1)+1; float D=a2/(PI*d*d); float nl=max(ndl,0.f); float G=.5f/max(.02f,2*nl*ndv*(1-al)+(nl+ndv)*al); float Fr=.04f+.96f*pow(1-vh,5.f);
            float sp=h.spec*D*G*Fr*max(ndl,0.f); out=out+E*(h.alb*dc+v3(sp,sp,sp)); } } }
      // 一次弹射：谁亮着，就照亮旁边的
      if(S.gi){ V3 r=rnd2(q); float ph=2*PI*r.x,sr=sqrt(r.y); V3 T,B; basis(N,T,B); V3 d=nrm(T*(sr*cos(ph))+B*(sr*sin(ph))+N*sqrt(max(.001f,1-r.y)));
        float t2,u2,v2;int o2,p2; V3 Li; if(isect(S,Po,d,.0f,t2,o2,p2,u2,v2,false)){ V3 P2=Po+d*t2; Hit g; shadeHit(S,o2,p2,u2,v2,d,P2,g,false); V3 E=v3(S.amb,S.amb,S.amb)*sky(S,g.N);
            for(uniform int i=0;i<S.nl;i++){V3 L;float ds;V3 r2={.5f,.5f,0};V3 e=lightSample(S.lights[i],P2,r2,L,ds);E=E+e*(max(0.f,dot3(g.N,L))*(.45f/PI));} Li=g.emi*(1-S.obj[o2*OBJF+27])+g.alb*E; float mx=max(Li.x,max(Li.y,Li.z)); if(mx>S.clampv)Li=Li*(S.clampv/mx); } else Li=sky(S,d);
        out=out+h.alb*Li; }
      if(S.refl){ V3 r=rnd2(q); float Fr=.04f+.96f*pow(1-ndv,5.f); Fr=Fr*max(h.coat,h.spec*.5f); if(Fr>.012f){ V3 R=rd+N*(2*ndv); V3 T,B; float ra=.10f+h.rough*.25f*(1-h.coat); float ph=2*PI*r.x,sr=ra*sqrt(r.y); basis(nrm(R),T,B); V3 d=nrm(R+T*(sr*cos(ph))+B*(sr*sin(ph))); if(dot3(d,N)<.01f)d=nrm(d+N*(.02f-dot3(d,N)));
          float t2,u2,v2;int o2,p2;V3 Li; if(isect(S,Po,d,0.f,t2,o2,p2,u2,v2,false)){V3 P2=Po+d*t2;Hit g;shadeHit(S,o2,p2,u2,v2,d,P2,g,false);V3 E=v3(S.amb,S.amb,S.amb)*sky(S,g.N);for(uniform int i=0;i<S.nl;i++){V3 L;float ds;V3 r2={.5f,.5f,0};V3 e=lightSample(S.lights[i],P2,r2,L,ds);E=E+e*(max(0.f,dot3(g.N,L))*(.45f/PI));}Li=g.emi+g.alb*E;} else Li=sky(S,d);
          float mx=max(Li.x,max(Li.y,Li.z)); if(mx>S.clampv)Li=Li*(S.clampv/mx); out=out+Li*Fr; } }
    }
    float f=1-exp(-S.fogd*max(0.f,t)); out=mixv(out,fogc,f);
  }
  // 空气里的光束：沿视线等角取一点
  for(uniform int i=0;i<S.nl;i++){ uniform Light &l=S.lights[i]; if(l.vol<=0) continue; V3 lp={l.p[0],l.p[1],l.p[2]}; float tm=min(t,300.f); float dl=dot3(lp-ro,rd); V3 c=ro+rd*dl-lp; float D=max(.3f,sqrt(dot3(c,c))); float ta=atan2(-dl,D),tb=atan2(tm-dl,D); V3 r=rnd2(q); float th=ta+(tb-ta)*r.x; float s=D*tan(th); float ipdf=(tb-ta)*(D*D+s*s)/D; V3 X=ro+rd*(dl+s); V3 L;float ds; V3 r2=rnd2(q); V3 E=lightSample(l,X,r2,L,ds); if(E.x+E.y+E.z>1e-4f){ if(!occl(S,X,L,.01f,ds-.02f)) { float fd=1/(1+ds*ds/(l.reach*l.reach)); out=out+E*(l.vol*S.volD*min(ipdf,60.f)*.08f);} } }
  return out; }

export void rt_tile(uniform Scene * uniform Sp,uniform int x0,uniform int y0,uniform int x1,uniform int y1,uniform float col[],uniform float alb[],uniform float nor[],uniform float dep[]){
  uniform Scene &S=*Sp; uniform float inv=1.f/S.spp;
  foreach_tiled(y=y0...y1,x=x0...x1){
    V3 C=v3(0,0,0),A=v3(0,0,0),Nn=v3(0,0,0); float D=0; unsigned int hp=hsh(x+y*8192u+hsh(S.seed)*3u);
    for(uniform int s=0;s<S.spp;s++){ Smp q; q.h=hp; q.s=s; q.d=0; V3 j=rnd2(q); V3 l=rnd2(q); V3 tr=rnd2(q); float tm=tr.x;
      // 像素内帐篷滤波
      float jx=j.x<.5f?sqrt(2*j.x)-1:1-sqrt(2-2*j.x), jy=j.y<.5f?sqrt(2*j.y)-1:1-sqrt(2-2*j.y);
      float px=(x+.5f+jx*.75f-S.cx)/S.fx,py=-(y+.5f+jy*.75f-S.cy)/S.fy; float rr=S.lens*sqrt(l.x),th=2*PI*l.y; float lx=rr*cos(th),ly=rr*sin(th);
      float dx=px*S.focus-lx,dy=py*S.focus-ly,dz=-S.focus;
      uniform float * uniform a=S.cam0,* uniform b=S.cam1; float c[12]; for(uniform int k=0;k<12;k++)c[k]=a[k]+(b[k]-a[k])*tm;
      V3 ro={c[0]*lx+c[1]*ly+c[3],c[4]*lx+c[5]*ly+c[7],c[8]*lx+c[9]*ly+c[11]}; V3 rd=nrm(v3(c[0]*dx+c[1]*dy+c[2]*dz,c[4]*dx+c[5]*dy+c[6]*dz,c[8]*dx+c[9]*dy+c[10]*dz));
      V3 aa,an; float ad; V3 L=radiance(S,ro,rd,q,aa,an,ad); L.x=min(L.x,40.f);L.y=min(L.y,40.f);L.z=min(L.z,40.f); C=C+L;A=A+aa;Nn=Nn+an;D+=ad; }
    int o=(y*S.w+x); col[o*3]=C.x*inv;col[o*3+1]=C.y*inv;col[o*3+2]=C.z*inv;alb[o*3]=A.x*inv;alb[o*3+1]=A.y*inv;alb[o*3+2]=A.z*inv;nor[o*3]=Nn.x*inv;nor[o*3+1]=Nn.y*inv;nor[o*3+2]=Nn.z*inv;dep[o]=D*inv; } }
