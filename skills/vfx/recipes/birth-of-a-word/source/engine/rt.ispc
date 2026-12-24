// 一个只管这部短片的光线追踪器：软胶小家伙 + 软阴影 + 一次弹射 + 景深 + 光束。每个像素只由 (帧, 像素, 采样序号) 决定。
#define RTC_GEOMETRY_INSTANCE_ARRAY
#include <embree4/rtcore.isph>
#undef PI
#define PI 3.14159265f
#define OBJF 72
#define MAT_RUBBER 0
#define MAT_MATTE 1
#define MAT_SCREEN 2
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
inline float nexp(float x){return exp(-clamp(x,0.f,40.f));} // 快速数学库的 exp 遇到太大的负数会乱，统一夹住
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

// 脸：全画在休止姿态坐标上（x 左右，z 高，正面朝 -y）。F 指向物体表第 28 格。rl 是视线在脸面上的偏移，用来假装眼珠有深度。
// 方向约定：皮斜、眉斜都是「负=委屈（外低内高），正=凶（内低外高）」。视x 正 = 看向它自己的 +x 侧，视y 正 = 往上看。
inline void face(uniform float* varying F,V3 R,V3 &alb,V3 &N,V3 xT,V3 zT,V3 &emi,float &rough,float &coat,V3 base,V3 lampc,V3 rl){
  float ez=F[13],er=F[14],es=F[12]; if(er<=0) return;
  float sx=R.x>=0?1.f:-1.f; float ax=abs(R.x); V3 skE=emi; V3 lineC=base*.13f+v3(.012f,.006f,.02f);
  // 腮红：灯亮时会跟着透暖
  { float dx=(ax-es-er*.95f)/(er*.72f),dz=(R.z-(ez-er*1.32f))/(er*.42f); float b=sat(F[8]*nexp(dx*dx+dz*dz)); alb=mixv(alb,v3(.95f,.30f,.30f),b*.8f); emi=emi*(1.f-b*v3(.0f,.45f,.45f)); }
  // 眉毛
  if(F[32]>.01f){ float ca=cos(F[34]),sa=sin(F[34]); float bx=(ax-es*1.04f),bz=R.z-(ez+er*(1.12f*F[4]+.36f+F[33]+sx*F[36])); float px=bx*ca+bz*sa,pz=-bx*sa+bz*ca; pz-=F[35]*(1-(px*px)/(er*er*.42f))*er*.18f;
    float hl=er*.46f; float ex=max(0.f,abs(px)-hl); float d=sqrt(ex*ex+pz*pz)/(er*.135f*(1.f-.16f*clamp(px/hl,-1.f,1.f))); float m=sst(1.08f,.86f,d)*F[32]; alb=mixv(alb,base*.20f+v3(.01f,.005f,.02f),m); emi=emi*(1-.9f*m); }
  float rx=er*F[4]*.90f, rz=er*F[4]*1.14f; float x=(ax-es)/rx, z=(R.z-ez)/rz; float r2=x*x+z*z; float rr=sqrt(r2);
  float edge=sst(1.05f,.985f,rr);
  if(r2<1.45f){
    float up=F[2],lo=F[3];
    float top=1.02f-1.72f*up+F[5]*x*.50f-(.16f-.50f*up)*x*x; float bot=-1.02f+1.50f*lo-.42f*x*x*lo;
    float open=sst(-.035f,.035f,top-z)*sst(-.035f,.035f,z-bot)*(1-sst(.84f,.92f,up))*(1-sst(.82f,.92f,lo)); float m=edge*open; // 皮合到九成就算闭严
    float gx=F[0]*sx, gz=F[1]; float X=x*sx, GX=F[0]; // X 朝世界同一侧，两眼一致
    V3 c; V3 ce=v3(0,0,0);
    float ix=X-GX*.34f-rl.x*.16f, iz=z-gz*.34f-rl.z*.16f; float ir=.86f*F[9]; float pr=sqrt(ix*ix+iz*iz)/ir;
    // 眼白：上缘压暗，边上收
    V3 wh=v3(.93f,.93f,.95f)*((1-.42f*sst(.0f,.55f,z-top+.55f))*(1-.12f*r2*r2));
    // 眼仁：深靛色，下半圈有一弯光，灯亮时变成蜜色
    float cres=sst(.10f,-.85f,iz/ir)*sst(1.f,.80f,pr); V3 irc=mixv(v3(.026f,.020f,.060f),v3(.13f,.12f,.36f),cres*.85f);
    float pup=sst(.60f,.52f,pr); irc=mixv(irc,v3(.006f,.005f,.012f),pup); float inI=F[15]>.5f?sst(1.03f,.965f,pr):1.f;
    c=mixv(wh,irc,inI); ce=lampc*(F[19]*cres*(1-pup)*inI*.55f)+skE*((1-inI)*.42f);
    // 高光：主光点在左上，小的在右下；含泪时下眼睑多一道水光
    float qx=X-GX*.20f-rl.x*.10f,qz=z-gz*.20f-rl.z*.10f; float h1=sqrt((qx+.30f)*(qx+.30f)*1.15f+(qz-.40f)*(qz-.40f)),h2=sqrt((qx-.30f)*(qx-.30f)+(qz+.36f)*(qz+.36f));
    float hl=sst(.255f,.205f,h1)+.50f*sst(.130f,.085f,h2); float wet=F[10]; if(wet>0){ float bz2=z-max(bot,-sqrt(max(0.f,1.f-x*x))); hl+=wet*(.75f*sst(.10f,.055f,abs(bz2-.10f))*sst(.70f,.30f,abs(x))+.35f*sst(.10f,.06f,sqrt((qx+.02f)*(qx+.02f)+(qz+.52f)*(qz+.52f)))); }
    alb=mixv(alb,c,m); emi=emi*(1-m)+(ce+v3(.88f,.93f,1.f)*(hl*F[11]))*m; rough=rough*(1-m)+.07f*m; coat=max(coat*(1-m),m);
    N=nrm(N+(xT*X+zT*z)*(.42f*m));
    // 眼皮和眼线
    float lid=edge*(1-open); alb=mixv(alb,base*.95f,lid); emi=emi*(1-.15f*lid);
    float lt=(.115f+.05f*up), lb=.085f; float ed2=sst(1.10f,1.02f,rr);
    float ln=ed2*max(sst(lt,lt*.55f,abs(z-top))*sat(up*12.f),sst(lb,lb*.5f,abs(z-bot))*sat(lo*5.f-.4f));
    float rim=sst(1.13f,1.06f,rr)*sst(.90f,.97f,rr)*(.25f+.75f*sst(-.35f,.45f,z))*sst(-.04f,.04f,top-z)*sst(-.04f,.04f,z-bot); ln=max(ln,rim*.9f); // 上缘一道细眼线
    ln=sat(ln); alb=mixv(alb,lineC,ln); emi=emi*(1-.93f*ln); coat=coat*(1-ln);
  }
  // 嘴：嘴弯 正笑负撇；嘴开 0..1；嘴圆 0 是笑开的半圆，1 是「哦」
  { float mw=er*(.50f+.22f*abs(F[6]))*F[16], mz=ez-er*(1.42f-F[17]); float mx=R.x/mw; if(abs(mx)<1.25f){ float ar=sqrt(max(0.f,1-mx*mx)); float cv=mz+F[6]*er*.34f*(mx*mx-.5f); float dz=R.z-cv; float th=er*.085f; float O=F[18],op=F[7]*er*.95f;
      float hiE=op*O*.62f*ar, loE=-op*(1-.38f*O)*ar; float ins=op>er*.03f?sst(-.008f,.004f,dz-loE)*sst(.008f,-.004f,dz-hiE)*sst(1.01f,.96f,abs(mx)):0.f;
      float e1=abs(dz-hiE),e2=abs(dz-loE); float cap=max(0.f,abs(mx)-1.f)*mw; float dl=min(sqrt(e1*e1+cap*cap),op>er*.03f?sqrt(e2*e2+cap*cap):1e3f); float line=sst(th,th*.55f,dl);
      V3 inc=mixv(v3(.10f,.012f,.022f),v3(.62f,.13f,.13f),sst(.10f,-.30f,(dz-loE)/max(op,.001f)-.42f)*(1-O*.6f)); alb=mixv(alb,inc,ins); emi=emi*(1-.85f*ins); alb=mixv(alb,lineC,line*.95f*(1-.4f*ins)); emi=emi*(1-.9f*line);} }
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
    float ndv=sat(-dot3(N,rd)); uniform float* varying F=O+28; float gm=0;
    // 灯窗：肚皮上一块更奶白、更薄的软胶，字印在这里
    float win=0; if(O[55]>0 && R.y<0){ float wx=abs(R.x)/O[56],wz=abs(R.z-O[53])/O[57]; float w2=wx*wx*wx+wz*wz*wz; win=O[55]*sst(1.18f,.80f,w2); }
    V3 milk={.80f,.79f,.80f}; V3 base=col; h.alb=mixv(col,milk,win); 
    // 体内的灯：离灯芯越远、胶越厚，光越少也越红
    float d; { V3 q={R.x,R.y*1.05f,R.z-O[54]}; d=sqrt(dot3(q,q))/.40f; } float dd=max(0.f,d-1.f)*O[59]; float g1=1-ndv;
    V3 at={nexp(.75f*dd+.22f*g1),nexp(1.20f*dd+.62f*g1),nexp(2.5f*dd+1.7f*g1)}; float hot=nexp(max(0.f,d-.95f)*1.6f)*ndv; V3 tint=mixv(v3(1,1,1),col*1.5f,.18f*(1-win)); h.alb=mixv(h.alb,v3(.86f,.62f,.36f),.75f*sat(glow*.6f)*nexp(dd*.5f)); // 灯一亮，胶本来的颜色被灯色吃掉
    V3 g=(gc*at*tint+v3(.10f,.16f,.16f)*(hot*hot*(.5f+.5f*win)))*(glow*(.34f+.66f*pow(ndv,.8f))*(1+.30f*win)); 
    // 灯芯：头顶那一小截，平时留一点火种
    float wick=O[23]>0?sst(O[23]-.02f,O[23]+.24f,R.z):0.f; h.alb=mixv(h.alb,v3(.78f,.54f,.40f),wick*.50f); g=g+gc*v3(1.f,.80f,.55f)*(O[27]*wick*(.45f+.55f*ndv));
    h.emi=g;
    if(full && part==PART_BODY && R.y<0){
      V3 xT=nrm(X),zT=nrm(Z); V3 rl={dot3(rd,xT),0,dot3(rd,zT)};
      face(F,R,h.alb,N,xT,zT,h.emi,h.rough,h.coat,base,gc*min(glow+.25f*O[27],2.5f),rl);
      int gi=(int)O[22]; float gs=O[52],gz=O[53];
      if(gi>=0&&gs>0){ float gu=(R.x/gs)*.25f+.5f, gv=.5f-(R.z-gz)/gs*.5f; if(gu>0&&gu<1&&gv>0&&gv<1){
          int hi=S.hn>0?S.hmap[gi]:-1; float gd; float k;
          if(hi>=0){gd=sampG(S.ghi,S.hw,S.hh,hi,gu,gv);k=.035f;} else {gd=sampG(S.glo,S.gw,S.gh,gi,gu,gv);k=.09f;}
          gm=sst(.5f-k,.5f+k,gd); V3 ink={O[48],O[49],O[50]}; h.alb=mixv(h.alb,ink,gm); h.emi=h.emi*(1-.985f*gm)+ink*(gm*O[51]); h.rough=h.rough+.10f*gm; } }
    }
  } else { h.emi=gc*glow; }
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

inline float O_velvet(uniform Scene &S,int oid){ uniform float* varying O=S.obj+oid*OBJF; return ((int)O[20])==MAT_RUBBER?O[58]:0.f; }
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
      float al=h.rough*h.rough; float yb=sst(62.f,34.f,t); bool nr=true; if(yb<1){ V3 rz=rnd2(q); nr=rz.x<yb; }   // 远处的小点不再单独算弹射、反射和逆光
      for(uniform int i=0;i<S.nl;i++){ uniform Light &l=S.lights[i]; V3 L; float dist; V3 E=lightSample(l,P,rnd2(q),L,dist); float ndl=dot3(N,L); float w=h.sss*.55f; float df=max(0.f,(ndl+w)/(1+w)); 
        if(df>0 && (E.x+E.y+E.z)>.0025f){ float tn=ndl<.05f?h.sss*.35f:.0f; if(!occl(S,Po,L,tn,dist-.01f)){
            V3 dc; V3 inv=(v3(1,1,1)-h.alb)*(h.sss*.55f); dc.x=pow(df,1+inv.x)/PI; dc.y=pow(df,1+inv.y)/PI; dc.z=pow(df,1+inv.z)/PI; // 明暗交界透出本色
            V3 H=nrm(L+V); float nh=sat(dot3(N,H)),vh=sat(dot3(V,H)); float a2=al*al; float d=nh*nh*(a2-1)+1; float D=a2/(PI*d*d); float nl=max(ndl,0.f); float G=.5f/max(.02f,2*nl*ndv*(1-al)+(nl+ndv)*al); float Fr=.04f+.96f*pow(1-vh,5.f);
            float sp=h.spec*D*G*Fr*max(ndl,0.f); float vel=O_velvet(S,h.obj)*pow(1-ndv,4.f)*df*.30f; out=out+E*(h.alb*(dc+v3(vel,vel,vel))+v3(sp,sp,sp)); } }
        // 逆光：光从背后穿过薄的地方（手、灯芯、身体边缘），越厚越红越暗
        if(h.sss>0 && ndl<.15f && t<24.f && nr && (E.x+E.y+E.z)>.05f){ float te,ue,ve;int oe,pe; V3 Pi=P-N*.012f; if(isect(S,Pi,L,.0f,te,oe,pe,ue,ve,false)&&te<.9f){ V3 tr={nexp(te*3.6f),nexp(te*5.2f),nexp(te*7.0f)}; if(tr.x>.03f&&!occl(S,Pi+L*(te+.012f),L,.0f,dist-te-.04f)) out=out+E*h.alb*tr*(h.sss*.42f*sst(.15f,-.15f,ndl)*(.4f+.6f*ndv)); } } }
      // 一次弹射：谁亮着，就照亮旁边的
      if(S.gi && !nr) out=out+h.alb*sky(S,N)*(S.amb*.75f);
      if(S.gi && nr){ V3 r=rnd2(q); float ph=2*PI*r.x,sr=sqrt(r.y); V3 T,B; basis(N,T,B); V3 d=nrm(T*(sr*cos(ph))+B*(sr*sin(ph))+N*sqrt(max(.001f,1-r.y)));
        float t2,u2,v2;int o2,p2; V3 Li; if(isect(S,Po,d,.0f,t2,o2,p2,u2,v2,false)){ V3 P2=Po+d*t2; Hit g; shadeHit(S,o2,p2,u2,v2,d,P2,g,false); V3 E=v3(S.amb,S.amb,S.amb)*sky(S,g.N);
            for(uniform int i=0;i<S.nl;i++){V3 L;float ds;V3 r2={.5f,.5f,0};V3 e=lightSample(S.lights[i],P2,r2,L,ds);E=E+e*(max(0.f,dot3(g.N,L))*(.45f/PI));} Li=g.emi+g.alb*E; float mx=max(Li.x,max(Li.y,Li.z)); if(mx>S.clampv)Li=Li*(S.clampv/mx); } else Li=sky(S,d);
        out=out+h.alb*Li; }
      if(S.refl && nr){ V3 r=rnd2(q); float Fr=.04f+.96f*pow(1-ndv,5.f); Fr=Fr*max(h.coat,h.spec*.5f); if(Fr>.022f){ V3 R=rd+N*(2*ndv); V3 T,B; float ra=.10f+h.rough*.25f*(1-h.coat); float ph=2*PI*r.x,sr=ra*sqrt(r.y); basis(nrm(R),T,B); V3 d=nrm(R+T*(sr*cos(ph))+B*(sr*sin(ph))); if(dot3(d,N)<.01f)d=nrm(d+N*(.02f-dot3(d,N)));
          float t2,u2,v2;int o2,p2;V3 Li; if(isect(S,Po,d,0.f,t2,o2,p2,u2,v2,false)){V3 P2=Po+d*t2;Hit g;shadeHit(S,o2,p2,u2,v2,d,P2,g,false);V3 E=v3(S.amb,S.amb,S.amb)*sky(S,g.N);for(uniform int i=0;i<S.nl;i++){V3 L;float ds;V3 r2={.5f,.5f,0};V3 e=lightSample(S.lights[i],P2,r2,L,ds);E=E+e*(max(0.f,dot3(g.N,L))*(.45f/PI));}Li=g.emi+g.alb*E;} else Li=sky(S,d);
          float mx=max(Li.x,max(Li.y,Li.z)); if(mx>S.clampv)Li=Li*(S.clampv/mx); out=out+Li*Fr; } }
    }
    float f=1-nexp(S.fogd*max(0.f,t)); out=mixv(out,fogc,f);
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
