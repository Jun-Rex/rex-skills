// 墨块 —— 一个只画黑白灰红的硬边光线追踪器，底层 Embree 4
// 每条光线算出来的是「色块」，不是颜色：光照先过台阶，再靠多采样把边做干净。
#include <embree4/rtcore.h>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#include <algorithm>
#include <unordered_map>
#include <omp.h>
#include <pmmintrin.h>
#include <xmmintrin.h>
using std::vector; using std::min; using std::max;
struct V{float x,y,z;};
static inline V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};}
static inline V operator-(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
static inline V operator*(V a,float s){return{a.x*s,a.y*s,a.z*s};}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static inline V norm(V a){float l=dot(a,a);return l>0?a*(1.f/sqrtf(l)):a;}
static inline float clampf(float x,float a,float b){return x<a?a:(x>b?b:x);}
static inline float sstep(float a,float b,float x){x=clampf((x-a)/(b-a),0,1);return x*x*(3-2*x);}
static inline uint32_t h32(uint32_t x){x^=x>>16;x*=0x7feb352d;x^=x>>15;x*=0x846ca68b;x^=x>>16;return x;}
static inline float hf(uint32_t x){return (h32(x)>>8)*(1.f/16777216.f);}
static inline float hash2(int x,int y,int s){return hf((uint32_t)x*73856093u^(uint32_t)y*19349663u^(uint32_t)s*83492791u);}
static inline float hash3(int x,int y,int z,int s){return hf((uint32_t)x*73856093u^(uint32_t)y*19349663u^(uint32_t)z*4256249u^(uint32_t)s*83492791u);}
// 二维值噪声，返回值和梯度
static float vnoise(float x,float y,int s,float*gx=nullptr,float*gy=nullptr){
  float fx=floorf(x),fy=floorf(y);int ix=(int)fx,iy=(int)fy;float u=x-fx,v=y-fy;
  float a=hash2(ix,iy,s),b=hash2(ix+1,iy,s),c=hash2(ix,iy+1,s),d=hash2(ix+1,iy+1,s);
  float su=u*u*u*(u*(u*6-15)+10),sv=v*v*v*(v*(v*6-15)+10);
  float du=30*u*u*(u-1)*(u-1),dv=30*v*v*(v-1)*(v-1);
  float k=a-b-c+d;
  if(gx){*gx=du*((b-a)+k*sv);*gy=dv*((c-a)+k*su);}
  return a+(b-a)*su+(c-a)*sv+k*su*sv;
}
static float vnoise3(V p,int s){
  float fx=floorf(p.x),fy=floorf(p.y),fz=floorf(p.z);int ix=fx,iy=fy,iz=fz;float u=p.x-fx,v=p.y-fy,w=p.z-fz;
  u=u*u*(3-2*u);v=v*v*(3-2*v);w=w*w*(3-2*w);
  auto L=[](float a,float b,float t){return a+(b-a)*t;};
  float r[2];for(int k=0;k<2;k++)r[k]=L(L(hash3(ix,iy,iz+k,s),hash3(ix+1,iy,iz+k,s),u),L(hash3(ix,iy+1,iz+k,s),hash3(ix+1,iy+1,iz+k,s),u),v);
  return L(r[0],r[1],w);
}
static float fbm(float x,float y,int s,int o){float a=.5,r=0,n=0;for(int i=0;i<o;i++){r+=a*vnoise(x,y,s+i);n+=a;a*=.5;x=x*2.03f+17.1f;y=y*2.03f-9.3f;}return r/n;}
static float fbm3(V p,int s,int o){float a=.5,r=0,n=0;for(int i=0;i<o;i++){r+=a*vnoise3(p,s+i);n+=a;a*=.5;p=p*2.07f;}return r/n;}

struct Mesh{RTCScene sc=nullptr;vector<float> v,cn;vector<uint32_t> t;vector<int> tm;};
struct Group{int mesh;vector<float> xf;vector<int> mat;vector<float> lift;int layer;int lmask;};
struct Decal{vector<uint8_t> d;int w=0,h=0;float x0,y0,x1,y1;};
struct Scene{RTCDevice dev;RTCScene top=nullptr;vector<Mesh*> m;vector<Group> g;Decal dc;};
struct Mat{float f[24];};   // 见 mo.py 里的说明
struct Light{float f[24];};
struct Cam{float o[3],r[3],u[3],f[3];float sx,sy;};    // r、u 已乘好半幅宽高，sx sy 是镜头平移
struct Par{
  int w,h,s0,s1; int frame,nvol; int maxb,pad;
  float sky[4];        // 天空 上 下 台阶高度 指数
  float disc[8];       // 天上的大圆盘 方向xyz cos半径 亮度 条纹数 ...
  float fog[6];        // 浓度 色 起点 高度衰减 台阶 红的保留
  float t; float volsteps;
  float p[16];
};
enum{TOON=0,EMIT,WET,INVERT,FACADE,LENS,SMOKE,REDK};
struct Hit{float t;V p,n,ng,v;int gi,ii,prim;const Mat*m;int mi;float lift;int lmask,layer;bool back;V lp;float u,w;};

static inline V xfp(const float*m,V p){return{m[0]*p.x+m[3]*p.y+m[6]*p.z+m[9],m[1]*p.x+m[4]*p.y+m[7]*p.z+m[10],m[2]*p.x+m[5]*p.y+m[8]*p.z+m[11]};}
static inline V xfn(const float*m,V n){ // 逆转置（余子式）
  V a{m[0],m[1],m[2]},b{m[3],m[4],m[5]},c{m[6],m[7],m[8]};
  V r=cross(b,c)*n.x+cross(c,a)*n.y+cross(a,b)*n.z; if(dot(a,cross(b,c))<0)r=r*-1.f; return norm(r);}

struct R{ // 一次渲染的上下文
  Scene&S;const Mat*M;int nm;const Light*L;int nl;const Par&P;const Cam&C;
  RTCIntersectArguments ia;RTCOccludedArguments oa;
  R(Scene&s,const Mat*m,int nm,const Light*l,int nl,const Par&p,const Cam&c):S(s),M(m),nm(nm),L(l),nl(nl),P(p),C(c){
    rtcInitIntersectArguments(&ia);rtcInitOccludedArguments(&oa);
    ia.feature_mask=oa.feature_mask=(RTCFeatureFlags)(RTC_FEATURE_FLAG_TRIANGLE|RTC_FEATURE_FLAG_INSTANCE|RTC_FEATURE_FLAG_INSTANCE_ARRAY);}
  bool trace(V o,V d,float tn,float tf,unsigned mask,Hit&h){
    RTCRayHit q;q.ray.org_x=o.x;q.ray.org_y=o.y;q.ray.org_z=o.z;q.ray.dir_x=d.x;q.ray.dir_y=d.y;q.ray.dir_z=d.z;
    q.ray.tnear=tn;q.ray.tfar=tf;q.ray.time=0;q.ray.mask=mask;q.ray.id=0;q.ray.flags=0;q.hit.geomID=RTC_INVALID_GEOMETRY_ID;q.hit.instID[0]=RTC_INVALID_GEOMETRY_ID;
    rtcIntersect1(S.top,&q,&ia);
    if(q.hit.geomID==RTC_INVALID_GEOMETRY_ID)return false;
    h.t=q.ray.tfar;h.gi=q.hit.instID[0];h.ii=q.hit.instPrimID[0];h.prim=q.hit.primID;h.v=d*-1.f;h.p=o+d*h.t;
    const Group&g=S.g[h.gi];const Mesh&m=*S.m[g.mesh];const float*x=&g.xf[12*h.ii];
    V ng{q.hit.Ng_x,q.hit.Ng_y,q.hit.Ng_z};float u=q.hit.u,w=q.hit.v;
    h.ng=xfn(x,ng);
    const float*c=&m.cn[9*h.prim];float a=1-u-w;
    V n{a*c[0]+u*c[3]+w*c[6],a*c[1]+u*c[4]+w*c[7],a*c[2]+u*c[5]+w*c[8]};h.n=xfn(x,n);
    const uint32_t*t=&m.t[3*h.prim];const float*vv=m.v.data();
    V p0{vv[3*t[0]],vv[3*t[0]+1],vv[3*t[0]+2]},p1{vv[3*t[1]],vv[3*t[1]+1],vv[3*t[1]+2]},p2{vv[3*t[2]],vv[3*t[2]+1],vv[3*t[2]+2]};
    h.lp=p0*a+p1*u+p2*w;
    int mi=g.mat[h.ii]+(m.tm.empty()?0:m.tm[h.prim]);
    h.lift=g.lift[h.ii];h.lmask=g.lmask;h.layer=g.layer&255;h.back=false;
    if(dot(h.ng,h.v)<0){h.ng=h.ng*-1.f;h.n=h.n*-1.f;h.back=true;int bm=(int)M[mi].f[9];if(bm>=0)mi=bm;}
    h.mi=mi;h.m=&M[mi];return true;}
  bool occ(V o,V d,float tn,float tf,unsigned mk=2){
    RTCRay q;q.org_x=o.x;q.org_y=o.y;q.org_z=o.z;q.dir_x=d.x;q.dir_y=d.y;q.dir_z=d.z;q.tnear=tn;q.tfar=tf;q.time=0;q.mask=mk;q.id=0;q.flags=0;
    rtcOccluded1(S.top,&q,&oa);return q.tfar<0;}
  // 灯：0类型 1-3位置 4-6方向 7外锥cos 8强度 9最小ndl 10边光阈值 11灯组 12投影 13体积光 14范围 15衰减指数 16内锥cos 17烟噪声尺度 18噪声强度 19体积光参考距 20谁能挡它（0=所有投影物）
  // 返回这盏灯给的「强度」，过台阶之前
  inline float lit(const Light&l,V p,V n,V ng,V v,int lmask,float bias){
    const float*f=l.f; if(!((int)f[11]&lmask))return 0;
    V ld;float dist=1e9,I=f[8];
    if(f[0]==0){ld=V{-f[4],-f[5],-f[6]};if(f[14]>0)dist=f[14];}
    else{ld=V{f[1],f[2],f[3]}-p;dist=sqrtf(dot(ld,ld));if(f[14]>0&&dist>f[14])return 0;ld=ld*(1/dist);
      if(f[0]==2){float c=-(ld.x*f[4]+ld.y*f[5]+ld.z*f[6]);if(c<f[7])return 0;}
      if(f[15]==2)I*=1/(dist*dist);}
    float nl=dot(n,ld);if(nl<=f[9])return 0;
    if(f[10]>=0){if(1-fabsf(dot(n,v))<f[10])return 0;}
    if(dot(ng,ld)<=0)return 0;
    if(f[12]>0&&occ(p+ng*bias,ld,bias,dist*0.9995f-bias,f[20]>0?(unsigned)f[20]:2u))return 0;
    return I*nl;}
  static inline float ramp(const Mat&m,float x){return x>m.f[8]?m.f[5]:x>m.f[7]?m.f[4]:x>m.f[6]?m.f[3]:m.f[2];}
  void sky(V d,float&g,float&r){
    r=0;float z=clampf(d.z,0,1);float k=powf(1-z,P.sky[3]);g=P.sky[0]+(P.sky[1]-P.sky[0])*k;
    if(P.sky[2]>0)g=floorf(g*P.sky[2]+.5f)/P.sky[2];
    if(P.disc[4]>0){float c=d.x*P.disc[0]+d.y*P.disc[1]+d.z*P.disc[2];if(c>P.disc[3])g=P.disc[4];else if(c>P.disc[5]&&P.disc[6]>0)g=max(g,P.disc[6]);else if(c>P.disc[7]&&P.disc[6]>0)g=max(g,P.disc[6]*.33f);}
  }
  void shade(V o,V d,float tn,unsigned mask,int depth,float&g,float&r,float&tout,Hit*hh){
    Hit h;
    if(!trace(o,d,tn,1e9f,mask,h)){sky(d,g,r);tout=1e9;if(P.fog[0]>0&&P.fog[5]>0){}return;}
    if(hh)*hh=h; tout=h.t;
    const Mat&m=*h.m;int kind=(int)m.f[0];float bias=1e-4f+h.t*2e-5f;g=r=0;
    float val=0;
    if(kind==INVERT){ // 雨：黑底上白，白底上黑
      float g2=0,r2=0,t2;Hit h2;shade(h.p,d,1e-3f,mask&~4u,depth,g2,r2,t2,nullptr);
      float a=m.f[5]*h.lift; if(g2+r2*.6f>m.f[6]){g=g2*(1-m.f[4]*h.lift);r=r2*(1-m.f[4]*h.lift);} else {g=max(g2,a);r=r2*(1-a);}
      if(hh){h2.t=t2;} tout=t2;return;}
    if(kind==EMIT){val=m.f[5]*(h.lift>0?h.lift:1);}
    else if(kind==LENS){ // 镜片：白光斜切一刀
      float q=h.lp.x*m.f[10]+h.lp.z*m.f[11]+h.lp.y*m.f[12]+m.f[13];
      bool on=(q>m.f[14]&&q<m.f[15])||(q>m.f[16]&&q<m.f[17]);
      val=on?m.f[5]:m.f[2];}
    else if(kind==REDK){ // 红布：整块红，背着墨光的褶子是黑的。10-12 墨光方向 13 阈值 14 掠射变黑
      float q=h.n.x*m.f[10]+h.n.y*m.f[11]+h.n.z*m.f[12]; val=(q>m.f[13]&&fabsf(dot(h.n,h.v))>m.f[14])?1:0; if(val>0&&m.f[15]>0&&occ(h.p+h.ng*bias,V{m.f[10],m.f[11],m.f[12]},bias,m.f[15],m.f[16]>0?(unsigned)m.f[16]:2u))val=0;}
    else if(kind==WET){val=wet(h,d,depth,m,bias,r);}
    else{
      float x=0;V n=h.n;
      float nb=m.f[18];if(nb>0){float gx,gy;V q=h.p*m.f[19];float a1=vnoise3(q,3)-.5f,a2=vnoise3(q+V{31,7,5},4)-.5f,a3=vnoise3(q+V{3,57,15},5)-.5f;n=norm(n+V{a1,a2,a3}*nb);(void)gx;(void)gy;}
      for(int i=0;i<nl;i++)x=max(x,lit(L[i],h.p,n,h.ng,h.v,h.lmask,bias));
      val=ramp(m,x);
      if(kind==FACADE){ // 楼面窗格：10格宽 11格高 12窗宽比 13窗高比 14亮窗率 15亮窗色 16暗窗色系数 17种子
        // 实例缩放之后的世界尺寸
        const float*xf=&S.g[h.gi].xf[12*h.ii];
        float sx=sqrtf(xf[0]*xf[0]+xf[1]*xf[1]+xf[2]*xf[2]),sy=sqrtf(xf[3]*xf[3]+xf[4]*xf[4]+xf[5]*xf[5]),sz=sqrtf(xf[6]*xf[6]+xf[7]*xf[7]+xf[8]*xf[8]);
        const Mesh&ms=*S.m[S.g[h.gi].mesh];const float*cn=&ms.cn[9*h.prim];
        if(fabsf(cn[2])<.5f){
          float a=fabsf(cn[0])>.5f?h.lp.y*sy:h.lp.x*sx,b=h.lp.z*sz;int face=fabsf(cn[0])>.5f?(cn[0]>0?1:2):(cn[1]>0?3:4);
          float U=a/m.f[10],W=b/m.f[11];int iu=floorf(U),iw=floorf(W);float fu=U-iu,fw=W-iw;
          int sd=(int)m.f[17]*131+h.ii*7+face;
          if(fabsf(fu-.5f)<m.f[12]*.5f&&fabsf(fw-.5f)<m.f[13]*.5f){
            float q=hash2(iu,iw,sd),fl=hash2(iw,3,sd);
            if(q<m.f[14]*(fl<.25f?3.f:.6f))val=m.f[15];else val*=m.f[16];}
        }}
      if(h.lift>0&&val<h.lift)val=h.lift;
    }
    if(m.f[1]>0&&kind!=WET){r=val;g=0;}else if(kind!=WET)g=val;else g=val;
    if(P.fog[0]>0){ // 雾：随距离抬灰
      float q=max(0.f,tout-P.fog[2]);float a=1-expf(-q*P.fog[0]);
      if(P.fog[3]>0)a*=expf(-max(0.f,h.p.z-P.fog[5])*P.fog[3]);
      if(P.fog[4]>0)a=floorf(a*P.fog[4]+.5f)/P.fog[4];
      if(kind!=EMIT)g+=(P.fog[1]*(1-r)-g)*a;}
  }
  // 湿地：2-5灰阶 6-8台阶 10坑洼阈值 11沥青粗糙 12水面抖 13反射沥青 14反射水坑 15涟漪密度 16地砖尺寸 17缝宽 18漆亮 19漆暗 20坑洼尺度 21反射台阶
  float wet(Hit&h,V d,int depth,const Mat&m,float bias,float&red){
    V p=h.p;float cosv=max(.02f,h.v.z);float foot=h.t*C.r[0]; float px=sqrtf(C.r[0]*C.r[0]+C.r[1]*C.r[1]+C.r[2]*C.r[2])*2/P.w; foot=h.t*px/sqrtf(cosv);
    float ps=m.f[20];
    float w=fbm(p.x*ps+3.7f,p.y*ps,11,4);if(P.p[5]>0){float dx=(p.x-P.p[3])/P.p[5],dy=(p.y-P.p[4])/(P.p[5]*.8f);w+=.22f*expf(-(dx*dx+dy*dy));}bool pud=w>m.f[10];float edge=clampf((w-m.f[10])*14,0,1);
    float gx=0,gy=0,a,b;
    auto oct=[&](float fr,float am,int s){float fade=1-sstep(.25f,.9f,foot*fr);if(fade<=0)return;vnoise(p.x*fr,p.y*fr,s,&a,&b);gx+=a*am*fade;gy+=b*am*fade;};
    if(!pud){float R=m.f[11];oct(95,R*1.0f,21);oct(38,R*.8f,22);oct(13,R*.45f,23);oct(4,R*.2f,24);}
    else{float R=m.f[12];oct(9,R,31);oct(3.1f,R*1.3f,32);oct(1.3f,R,33);
      if(m.f[15]>0){ // 雨点圈，倒着收
        for(int k=0;k<2;k++){float cs=k?.55f:.9f;float X=p.x/cs+k*.37f,Y=p.y/cs+k*.71f;int ix=floorf(X),iy=floorf(Y);
          for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){float q=hash2(ix+i,iy+j,40+k);if(q>m.f[15])continue;
            float cx=ix+i+.2f+.6f*hash2(ix+i,iy+j,50+k),cy=iy+j+.2f+.6f*hash2(ix+i,iy+j,60+k);
            float ph=1-fmodf(P.t*1.1f+hash2(ix+i,iy+j,70+k),1.f);float rad=ph*.75f;float dx=X-cx,dy=Y-cy,D=sqrtf(dx*dx+dy*dy)+1e-5f;
            float q2=(D-rad)*cs;float wv=cosf(q2*170)*expf(-q2*q2*1800)*(1-ph)*.16f;gx+=wv*dx/D;gy+=wv*dy/D;}}}
    }
    V n=norm(V{-gx,-gy,1});
    // 漆面与地砖
    float paint=0;const Decal&D=S.dc;
    if(D.w){float U=(p.x-D.x0)/(D.x1-D.x0)*D.w-.5f,W=(p.y-D.y0)/(D.y1-D.y0)*D.h-.5f;
      if(U>=0&&W>=0&&U<D.w-1&&W<D.h-1){int i=U,j=W;float fu=U-i,fw=W-j;const uint8_t*q=&D.d[(size_t)j*D.w+i];
        paint=((q[0]*(1-fu)+q[1]*fu)*(1-fw)+(q[D.w]*(1-fu)+q[D.w+1]*fu)*fw)*(1/255.f);}
      if(paint>0){float wear=fbm(p.x*5.5f,p.y*5.5f,81,4);paint=paint>.5f&&wear>m.f[22]?1:0;}}
    float x=0;V dn=norm(V{-gx*.8f,-gy*.8f,1});
    for(int i=0;i<nl;i++)x=max(x,lit(L[i],p,dn,h.ng,h.v,h.lmask,bias));
    float base=ramp(m,x);
    if(paint>0&&!(pud&&edge>.5f))base=x>m.f[6]*.8f?m.f[18]:m.f[19];
    if(m.f[16]>0){float ts=m.f[16];float a=fabsf(p.x/ts-roundf(p.x/ts))*ts,b=fabsf(p.y/ts-roundf(p.y/ts))*ts;if(min(a,b)<m.f[17]&&!pud)base=0;}
    float rf=pud?m.f[13]+(m.f[14]-m.f[13])*edge:m.f[13];
    if(paint>0&&!pud)rf*=.35f;
    float fr=clampf(rf*(.35f+.65f*powf(1-cosv,2.f)*1.6f),0,rf);
    float g2=0,r2=0,t2;
    if(depth<P.maxb&&fr>.004f){V rd=d-n*(2*dot(d,n));if(rd.z<.01f){rd.z=.01f;rd=norm(rd);}
      shade(p+V{0,0,bias*2},rd,bias,1|((int)P.p[0]?4:0),depth+1,g2,r2,t2,nullptr);}
    if(m.f[21]>0){g2=floorf(g2*m.f[21]+.5f)/m.f[21];}
    red=r2*fr;
    return max(base*(1-red),g2*fr);
  }
  // 体积光
  float vol(V o,V d,float tmax,uint32_t seed){
    float s=0;int K=P.nvol;
    for(int i=0;i<nl;i++){const float*f=L[i].f;if(f[13]<=0)continue;
      float a=0,b=min(tmax,P.p[1]);
      if(f[0]==2){ // 光锥求交
        V co=o-V{f[1],f[2],f[3]},ax{f[4],f[5],f[6]};float c2=f[7]*f[7],dv=dot(d,ax),cv=dot(co,ax);
        float A=dv*dv-c2,Bq=2*(dv*cv-dot(d,co)*c2),Cq=cv*cv-dot(co,co)*c2;float disc=Bq*Bq-4*A*Cq;
        if(disc<=0){if(A<0)continue;else continue;}
        disc=sqrtf(disc);float t0=(-Bq-disc)/(2*A),t1=(-Bq+disc)/(2*A);if(t0>t1)std::swap(t0,t1);
        auto in=[&](float t){return cv+t*dv>0;};
        bool inside=cv>0&&cv*cv>dot(co,co)*c2;
        if(A<0){if(!in((t0+t1)*.5f))continue;a=max(a,t0);b=min(b,t1);}
        else{ if(inside){float e=1e9;if(t0>0&&in(t0))e=min(e,t0);if(t1>0&&in(t1))e=min(e,t1);b=min(b,e);}
              else{float e=1e9;if(t0>0&&in(t0))e=min(e,t0);if(t1>0&&in(t1))e=min(e,t1);if(e>=b)continue;a=max(a,e);} }
      }
      if(f[14]>0){V co=o-V{f[1],f[2],f[3]};float bq=dot(co,d),cq=dot(co,co)-f[14]*f[14];float dd=bq*bq-cq;if(dd<=0)continue;dd=sqrtf(dd);a=max(a,-bq-dd);b=min(b,-bq+dd);}
      if(b<=a)continue;
      float dt=(b-a)/K,j=hf(seed+i*977),q=0;
      for(int k=0;k<K;k++){V p=o+d*(a+(k+j)*dt);V ld;float dist=1e9,I=f[13];
        if(f[0]==0)ld=V{-f[4],-f[5],-f[6]};else{ld=V{f[1],f[2],f[3]}-p;dist=sqrtf(dot(ld,ld));ld=ld*(1/dist);if(f[15]>0)I*=1/(1+powf(dist/max(1.f,f[19]),f[15]));if(f[14]>0)I*=1-sstep(.5f,1,dist/f[14]);}
        if(f[18]>0){float nz=fbm3(p*f[17]+V{0,0,-P.t*.4f},91,3);I*=max(0.f,1+f[18]*(nz-.5f)*4);}
        if(P.p[7]>0)I*=expf(min(0.f,p.z-P.p[8])/P.p[7]);
        if(I>0&&!occ(p,ld,1e-3f,dist*.9995f))q+=I;}
      s+=q*dt;}
    return s;}
};
static const float SP[64][2]={ // R2 序列，前四个铺满像素
{.375f,.125f},{.875f,.375f},{.125f,.625f},{.625f,.875f}};
extern "C"{
void* mo_new(int threads){_MM_SET_FLUSH_ZERO_MODE(_MM_FLUSH_ZERO_ON);_MM_SET_DENORMALS_ZERO_MODE(_MM_DENORMALS_ZERO_ON);
  char c[64];snprintf(c,64,"threads=%d,set_affinity=0",threads);omp_set_num_threads(threads);auto*s=new Scene;s->dev=rtcNewDevice(c);return s;}
int mo_mesh(void*s_,const float*v,int nv,const uint32_t*t,int nt,const int*tm,float crease,int reuse){
  Scene&s=*(Scene*)s_;Mesh*m;int id;if(reuse>=0){m=s.m[reuse];id=reuse;if(m->sc)rtcReleaseScene(m->sc);}else{m=new Mesh;id=s.m.size();s.m.push_back(m);}
  m->v.assign(v,v+3*nv);m->v.push_back(0);m->t.assign(t,t+3*nt);if(tm)m->tm.assign(tm,tm+nt);else m->tm.clear();
  // 折角法线：夹角大于 crease 的边保持硬
  vector<V> fn(nt);auto gp=[&](uint32_t i){return V{v[3*i],v[3*i+1],v[3*i+2]};};
  for(int i=0;i<nt;i++){V a=gp(t[3*i]),b=gp(t[3*i+1]),c=gp(t[3*i+2]);fn[i]=cross(b-a,c-a);}
  m->cn.resize(9*(size_t)nt);
  if(crease>=1){for(int i=0;i<nt;i++){V n=norm(fn[i]);for(int k=0;k<3;k++){m->cn[9*i+3*k]=n.x;m->cn[9*i+3*k+1]=n.y;m->cn[9*i+3*k+2]=n.z;}}}
  else{vector<int> st(nv+1,0),ls(3*nt);for(int i=0;i<3*nt;i++)st[t[i]+1]++;for(int i=0;i<nv;i++)st[i+1]+=st[i];vector<int> cu(st.begin(),st.end()-1);
    for(int i=0;i<nt;i++)for(int k=0;k<3;k++)ls[cu[t[3*i+k]]++]=i;vector<V> un(nt);for(int i=0;i<nt;i++)un[i]=norm(fn[i]);
    #pragma omp parallel for schedule(static,4096)
    for(int i=0;i<nt;i++)for(int k=0;k<3;k++){uint32_t vi=t[3*i+k];V n{0,0,0};for(int q=st[vi];q<st[vi+1];q++)if(dot(un[ls[q]],un[i])>crease)n=n+fn[ls[q]];n=norm(n);if(dot(n,n)<.5f)n=un[i];m->cn[9*i+3*k]=n.x;m->cn[9*i+3*k+1]=n.y;m->cn[9*i+3*k+2]=n.z;}}
  m->sc=rtcNewScene(s.dev);RTCGeometry g=rtcNewGeometry(s.dev,RTC_GEOMETRY_TYPE_TRIANGLE);
  rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,m->v.data(),0,12,nv);
  rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,m->t.data(),0,12,nt);
  rtcSetGeometryMask(g,0xffffffff);rtcCommitGeometry(g);rtcAttachGeometry(m->sc,g);rtcReleaseGeometry(g);rtcCommitScene(m->sc);return id;}
void mo_clear(void*s_){((Scene*)s_)->g.clear();}
// vis 位：1 镜头看得见 2 投影子 4 雨（反射里可关）
void mo_inst(void*s_,int mesh,const float*xf,int n,const int*mat,const float*lift,int layer,int lmask,int vis){
  Scene&s=*(Scene*)s_;Group g;g.mesh=mesh;g.xf.assign(xf,xf+12*(size_t)n);g.mat.assign(mat,mat+n);if(lift)g.lift.assign(lift,lift+n);else g.lift.assign(n,0);g.layer=layer|(vis<<8);g.lmask=lmask;s.g.push_back(std::move(g));}
void mo_decal(void*s_,const uint8_t*d,int w,int h,float x0,float y0,float x1,float y1){Decal&c=((Scene*)s_)->dc;c.w=w;c.h=h;c.x0=x0;c.y0=y0;c.x1=x1;c.y1=y1;if(w)c.d.assign(d,d+(size_t)w*h);}
void mo_commit(void*s_){Scene&s=*(Scene*)s_;if(s.top)rtcReleaseScene(s.top);s.top=rtcNewScene(s.dev);rtcSetSceneBuildQuality(s.top,RTC_BUILD_QUALITY_MEDIUM);
  for(size_t i=0;i<s.g.size();i++){Group&g=s.g[i];int n=g.mat.size();RTCGeometry q=rtcNewGeometry(s.dev,RTC_GEOMETRY_TYPE_INSTANCE_ARRAY);
    rtcSetGeometryInstancedScene(q,s.m[g.mesh]->sc);rtcSetSharedGeometryBuffer(q,RTC_BUFFER_TYPE_TRANSFORM,0,RTC_FORMAT_FLOAT3X4_COLUMN_MAJOR,g.xf.data(),0,48,n);
    rtcSetGeometryMask(q,g.layer>>8);rtcCommitGeometry(q);rtcAttachGeometryByID(s.top,q,i);rtcReleaseGeometry(q);}
  rtcCommitScene(s.top);}
// out: h*w*4  灰 红 体积光 深度 ; cov: h*w*4 四个图层的覆盖率
double mo_render(void*s_,const Cam*cam,const Mat*mats,int nm,const Light*L,int nl,const Par*par,float*out,float*cov,uint8_t*cnt){
  Scene&s=*(Scene*)s_;const Par&P=*par;const Cam&C=*cam;int W=P.w,H=P.h;
  float sp[64][2];for(int i=0;i<64;i++){if(i<4){sp[i][0]=SP[i][0];sp[i][1]=SP[i][1];}else{double a=.5+(i-3)*0.7548776662,b=.5+(i-3)*0.5698402910;sp[i][0]=a-floor(a);sp[i][1]=b-floor(b);}}
  vector<float> mn((size_t)W*H*2),mx((size_t)W*H*2);
  V O{C.o[0],C.o[1],C.o[2]},Rr{C.r[0],C.r[1],C.r[2]},U{C.u[0],C.u[1],C.u[2]},F{C.f[0],C.f[1],C.f[2]};
  long total=0;
  auto one=[&](R&r,int x,int y,int i,float*o,float*c,float&g,float&rd){
    float a=(2*(x+sp[i][0])/W-1)+C.sx,b=(1-2*(y+sp[i][1])/H)+C.sy;V d=norm(F+Rr*a+U*b);float t;Hit h;h.layer=-1;
    r.shade(O,d,1e-3f,5,0,g,rd,t,&h);
    o[0]+=g;o[1]+=rd;o[3]+=min(t,1e6f);int vs=(int)P.p[6];if(P.nvol>0&&(vs<=1?1:(i==0&&x%vs==0&&y%vs==0)))o[2]+=(vs>1?1e0f:1.f)*r.vol(O,d,t,h32(x*7919u+y*104729u+i*31u+P.frame*7u));
    if(h.layer>=0&&h.layer<4)c[h.layer]+=1;};
  #pragma omp parallel for schedule(dynamic,2) reduction(+:total)
  for(int ty=0;ty<(H+15)/16;ty++){_MM_SET_FLUSH_ZERO_MODE(_MM_FLUSH_ZERO_ON);R r(s,mats,nm,L,nl,P,C);
    for(int y=ty*16;y<min(H,ty*16+16);y++)for(int x=0;x<W;x++){size_t k=(size_t)y*W+x;float*o=out+4*k,*c=cov+4*k;o[0]=o[1]=o[2]=o[3]=0;c[0]=c[1]=c[2]=c[3]=0;
      float a=1e9,b=-1e9,a2=1e9,b2=-1e9;for(int i=0;i<P.s0;i++){float g,q;one(r,x,y,i,o,c,g,q);a=min(a,g);b=max(b,g);a2=min(a2,q);b2=max(b2,q);}
      mn[2*k]=a;mx[2*k]=b;mn[2*k+1]=a2;mx[2*k+1]=b2;cnt[k]=P.s0;total+=P.s0;}}
  float th=P.p[2]>0?P.p[2]:.03f;
  if(P.s1>P.s0)
  #pragma omp parallel for schedule(dynamic,8) reduction(+:total)
  for(int y=0;y<H;y++){_MM_SET_FLUSH_ZERO_MODE(_MM_FLUSH_ZERO_ON);R r(s,mats,nm,L,nl,P,C);
    for(int x=0;x<W;x++){size_t k=(size_t)y*W+x;float a=mn[2*k],b=mx[2*k],a2=mn[2*k+1],b2=mx[2*k+1];
      for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){if(i&&j)continue;int X=x+i,Y=y+j;if(X<0||Y<0||X>=W||Y>=H)continue;size_t q=(size_t)Y*W+X;a=min(a,mn[2*q]);b=max(b,mx[2*q]);a2=min(a2,mn[2*q+1]);b2=max(b2,mx[2*q+1]);}
      // 感知上的差：暗处更敏感
      float d1=sqrtf(max(0.f,b))-sqrtf(max(0.f,a)),d2=sqrtf(max(0.f,b2))-sqrtf(max(0.f,a2));
      if(max(d1,d2)>th*2){float*o=out+4*k,*c=cov+4*k;for(int i=P.s0;i<P.s1;i++){float g,q;one(r,x,y,i,o,c,g,q);}cnt[k]=P.s1;total+=P.s1-P.s0;}
    }}
  #pragma omp parallel for
  for(size_t k=0;k<(size_t)W*H;k++){float q=1.f/cnt[k];for(int i=0;i<4;i++){if(!(i==2&&P.p[6]>1))out[4*k+i]*=q;cov[4*k+i]*=q;}}
  return (double)total;}
}
