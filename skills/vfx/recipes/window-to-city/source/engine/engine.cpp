// 灯城渲染器：Embree 光线追踪 + 大量窗户当灯 + 解析雾光 + OIDN 降噪。由 engine.py 用 ctypes 调。
// 单位米，z 向上。每一帧只由传进来的参数和种子决定，断了随便从哪帧接着渲。
#include <embree4/rtcore.h>
#include <OpenImageDenoise/oidn.h>
#include <vector>
#include <cmath>
#include <cstring>
#include <cstdint>
#include <cstdio>
#include <thread>
#include <atomic>
#include <mutex>
#include <algorithm>
#include <memory>
using namespace std;
struct V3{float x,y,z;V3(float a=0):x(a),y(a),z(a){}V3(int a):x(a),y(a),z(a){}V3(float a,float b,float c):x(a),y(b),z(c){}explicit V3(const float*p):x(p[0]),y(p[1]),z(p[2]){}};
static inline V3 operator+(V3 a,V3 b){return{a.x+b.x,a.y+b.y,a.z+b.z};}static inline V3 operator-(V3 a,V3 b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
static inline V3 operator*(V3 a,V3 b){return{a.x*b.x,a.y*b.y,a.z*b.z};}static inline V3 operator*(V3 a,float s){return{a.x*s,a.y*s,a.z*s};}static inline V3 operator*(float s,V3 a){return a*s;}
static inline V3 operator/(V3 a,float s){return a*(1.f/s);}static inline V3 operator-(V3 a){return{-a.x,-a.y,-a.z};}static inline V3&operator+=(V3&a,V3 b){a=a+b;return a;}
static inline float dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}static inline V3 cross(V3 a,V3 b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static inline float len(V3 a){return sqrtf(dot(a,a));}static inline V3 norm(V3 a){return a/max(len(a),1e-20f);}static inline float lum(V3 a){return .2126f*a.x+.7152f*a.y+.0722f*a.z;}
static inline V3 mix(V3 a,V3 b,float t){return a+(b-a)*t;}static inline float mixf(float a,float b,float t){return a+(b-a)*t;}static inline float clampf(float x,float a,float b){return x<a?a:(x>b?b:x);}
static inline float sstep(float a,float b,float x){float t=clampf((x-a)/(b-a),0,1);return t*t*(3-2*t);}
static const float PI=3.14159265f;
// 随机数用的是 PCG32，M.E. O'Neill，pcg-random.org，Apache-2.0
struct Rng{uint64_t s;float f(){s=s*6364136223846793005ull+1442695040888963407ull;uint32_t x=((s>>18)^s)>>27,r=s>>59;x=(x>>r)|(x<<((-r)&31));return (x>>8)*(1.f/16777216.f);}};
static inline uint64_t hash64(uint64_t x){x^=x>>33;x*=0xff51afd7ed558ccdull;x^=x>>33;x*=0xc4ceb9fe1a85ec53ull;x^=x>>33;return x;}
static inline float h1(uint32_t n){return (hash64(n*2654435761ull+17)&0xffffff)*(1.f/16777216.f);}

// ── 传入的结构，和 engine.py 里的 numpy dtype 一一对应 ──
struct Mat{float base[3],rough;float metal,spec,coat,sss;float emis[3],sssr;int tex;float p[7];};               // 20 个 4 字节
struct Win{float c[3],hw;float n[3],hh;float u[3],depth;float col[3],inten;float seed,mullx,mully,mullw;int kind,card,cardn,curtain;float px,pw,warm,pad;}; // 28 个
struct Light{float c[3],hw;float n[3],hh;float u[3],expo;float col[3],glow;};                                      // 16 个。col 是辐射亮度；expo>1 更聚光；glow 是雾里光晕倍率
struct Frame{
 float cam0[12],cam1[12];                     // 位置、右、上、前。快门开、合
 float tanx,aper,focus,blades;                // 横向半角正切、光圈半径、对焦距离
 int W,H,x0,y0;int x1,y1,spp,maxb;int seed,denoise,glowspp,flags;
 float time,period,clampv,pad0;
 float zen[3],starI;float hor[3],horPow;float moonD[3],moonSize;float moonC[3],moonI;float domeC[3],cloudI; // 天空
 float fogD,fogH,fogZ,fogN;float fogC[3],fogScale;float wind[3],glowI;float glowH,glowMax,fogMoon,fogFar;    // 雾
};
struct Tex{int w=0,h=0,ch=0;vector<uint8_t>d;};
struct G{
 RTCDevice dev=nullptr;RTCScene stat=nullptr,dyn=nullptr,top=nullptr;
 struct Mesh{vector<float>v,v1,n;vector<unsigned>i;vector<int>mat,win;}ms,md;
 vector<Mat>mats;vector<Win>wins;vector<Light>extra;Tex atlas;int acols=1,arows=1;
 vector<float>noise;
}g;
static const int NS=64;
static void initNoise(){g.noise.resize(NS*NS*NS);for(int i=0;i<NS*NS*NS;i++)g.noise[i]=(hash64(i*7919ull+5)&0xffffff)/16777216.f;}
static float n3(float x,float y,float z){float fx=floorf(x),fy=floorf(y),fz=floorf(z);int X=(int)fx,Y=(int)fy,Z=(int)fz;x-=fx;y-=fy;z-=fz;x=x*x*(3-2*x);y=y*y*(3-2*y);z=z*z*(3-2*z);
 const int m=NS-1;auto at=[&](int a,int b,int c){return g.noise[((Z+c)&m)*NS*NS+((Y+b)&m)*NS+((X+a)&m)];};
 float a=mixf(mixf(at(0,0,0),at(1,0,0),x),mixf(at(0,1,0),at(1,1,0),x),y),b=mixf(mixf(at(0,0,1),at(1,0,1),x),mixf(at(0,1,1),at(1,1,1),x),y);return mixf(a,b,z);}
static float fbm(V3 p,int o){float s=0,a=.5f,t=0;for(int i=0;i<o;i++){s+=a*n3(p.x,p.y,p.z);t+=a;a*=.5f;p=V3(p.x*2.03f+11.3f,p.y*2.03f+7.7f,p.z*2.03f+3.1f);}return s/t;}
// 周期流动的噪声：time 走一个 period 正好回到原样，循环段才接得上
static float fbmLoop(V3 p,V3 wind,float time,float P,int o){float ph=time/P;ph-=floorf(ph);float a=fbm(p-wind*(ph*P),o),b=fbm(p-wind*((ph-1)*P),o);float m=mixf(a,b,ph);return .5f+(m-.5f)/sqrtf(ph*ph+(1-ph)*(1-ph));}

extern "C"{
void eng_init(){if(!g.dev){g.dev=rtcNewDevice("");initNoise();}}
static RTCScene buildMesh(G::Mesh&m,bool motion,RTCBuildQuality q){RTCScene s=rtcNewScene(g.dev);rtcSetSceneBuildQuality(s,q);if(m.i.empty()){rtcCommitScene(s);return s;}
 auto ge=rtcNewGeometry(g.dev,RTC_GEOMETRY_TYPE_TRIANGLE);if(motion)rtcSetGeometryTimeStepCount(ge,2);
 rtcSetSharedGeometryBuffer(ge,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,m.v.data(),0,12,m.v.size()/3);if(motion)rtcSetSharedGeometryBuffer(ge,RTC_BUFFER_TYPE_VERTEX,1,RTC_FORMAT_FLOAT3,m.v1.data(),0,12,m.v1.size()/3);
 rtcSetSharedGeometryBuffer(ge,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,m.i.data(),0,12,m.i.size()/3);rtcSetGeometryBuildQuality(ge,q);rtcCommitGeometry(ge);rtcAttachGeometry(s,ge);rtcReleaseGeometry(ge);rtcCommitScene(s);return s;}
static void retop(){if(g.top)rtcReleaseScene(g.top);g.top=rtcNewScene(g.dev);RTCScene ss[2]={g.stat,g.dyn};for(int k=0;k<2;k++)if(ss[k]){auto in=rtcNewGeometry(g.dev,RTC_GEOMETRY_TYPE_INSTANCE);rtcSetGeometryInstancedScene(in,ss[k]);if(k==1)rtcSetGeometryTimeStepCount(in,1);float I[12]={1,0,0,0,1,0,0,0,1,0,0,0};rtcSetGeometryTransform(in,0,RTC_FORMAT_FLOAT3X4_COLUMN_MAJOR,I);rtcCommitGeometry(in);rtcAttachGeometryByID(g.top,in,k);rtcReleaseGeometry(in);}rtcCommitScene(g.top);}
static void fill(G::Mesh&m,const float*v,const float*v1,const float*n,int nv,const unsigned*i,const int*mat,const int*win,int nt){
 // Embree 读共享顶点会多读 4 字节，尾巴垫一个顶点
 m.v.assign(v,v+nv*3);m.v.resize(nv*3+3);if(v1){m.v1.assign(v1,v1+nv*3);m.v1.resize(nv*3+3);}else m.v1.clear();m.n.assign(n,n+nv*3);m.i.assign(i,i+nt*3);m.mat.assign(mat,mat+nt);m.win.assign(win,win+nt);}
void eng_static(const float*v,const float*n,int nv,const unsigned*i,const int*mat,const int*win,int nt){eng_init();if(g.stat)rtcReleaseScene(g.stat);fill(g.ms,v,nullptr,n,nv,i,mat,win,nt);g.stat=buildMesh(g.ms,false,RTC_BUILD_QUALITY_HIGH);retop();}
void eng_dynamic(const float*v,const float*v1,const float*n,int nv,const unsigned*i,const int*mat,const int*win,int nt){eng_init();if(g.dyn){rtcReleaseScene(g.dyn);g.dyn=nullptr;}if(nt>0){fill(g.md,v,v1,n,nv,i,mat,win,nt);g.dyn=buildMesh(g.md,true,RTC_BUILD_QUALITY_MEDIUM);}retop();}
void eng_mats(const Mat*m,int n){g.mats.assign(m,m+n);}
void eng_windows(const Win*w,int n){g.wins.assign(w,w+n);}
void eng_lights(const Light*l,int n){g.extra.assign(l,l+n);}
void eng_atlas(const uint8_t*d,int w,int h,int ch,int cols,int rows){g.atlas.w=w;g.atlas.h=h;g.atlas.ch=ch;g.atlas.d.assign(d,d+(size_t)w*h*ch);g.acols=cols;g.arows=rows;}
int eng_sizes(int k){return k==0?sizeof(Mat):k==1?sizeof(Win):k==2?sizeof(Light):sizeof(Frame);}
}

// ── 每帧的灯 ──
struct L{V3 c,n,u,v;float hw,hh,expo;V3 rad;float pw,glow;};
struct Cell{vector<int>id;vector<float>cdf;float rest=0,tot=0;};
struct LightGrid{vector<L>ls;vector<float>gcdf;float gtot=0;float cs=6;V3 lo;int nx=0,ny=0,nz=0;vector<Cell*>cells;vector<once_flag>fl;
 float est(const L&l,V3 p,float r)const{V3 d=p-l.c;float d2=dot(d,d),dist=sqrtf(d2);float c=dot(d,l.n);if(c<-r-l.hw*.1f)return 0;float cs_=clampf((c+r)/max(dist,1e-3f),.02f,1.f);return l.pw*cs_/max(d2,max(r*r*.5f,.05f));}
 void build(V3 a,V3 b){lo=a;V3 e=b-a;cs=6;while((e.x/cs+1)*(e.y/cs+1)*(e.z/cs+1)>4e6f)cs*=1.26f;nx=int(e.x/cs)+1;ny=int(e.y/cs)+1;nz=int(e.z/cs)+1;cells.assign((size_t)nx*ny*nz,nullptr);fl=vector<once_flag>((size_t)nx*ny*nz);gcdf.clear();gtot=0;for(auto&l:ls){gtot+=l.pw;gcdf.push_back(gtot);}}
 ~LightGrid(){for(auto c:cells)delete c;}
 Cell*get(V3 p){int x=clampf((p.x-lo.x)/cs,0,nx-1),y=clampf((p.y-lo.y)/cs,0,ny-1),z=clampf((p.z-lo.z)/cs,0,nz-1);size_t k=((size_t)z*ny+y)*nx+x;call_once(fl[k],[&]{auto c=new Cell;V3 q=lo+V3(x+.5f,y+.5f,z+.5f)*cs;float r=cs*.87f;vector<pair<float,int>>w;float t=0;for(size_t i=0;i<ls.size();i++){float e=est(ls[i],q,r);if(e>0){w.push_back({e,(int)i});t+=e;}}
   size_t K=min<size_t>(64,w.size());partial_sort(w.begin(),w.begin()+K,w.end(),[](auto&a,auto&b){return a.first>b.first;});float s=0;for(size_t i=0;i<K;i++){s+=w[i].first;c->id.push_back(w[i].second);c->cdf.push_back(s);}c->rest=max(t-s,0.f);c->tot=t;if(c->tot>0&&c->rest>0)c->rest=max(c->rest,.02f*t);c->tot=s+c->rest;cells[k]=c;});return cells[k];}
 int pick(Cell*c,float u,float u2,float&pdf){if(!c->tot)return -1;float x=u*c->tot;float s=c->cdf.empty()?0:c->cdf.back();if(x<s){int i=lower_bound(c->cdf.begin(),c->cdf.end(),x)-c->cdf.begin();i=min<int>(i,c->id.size()-1);pdf=(c->cdf[i]-(i?c->cdf[i-1]:0))/c->tot;if(c->rest>0)pdf+=c->rest/c->tot*ls[c->id[i]].pw/gtot;return c->id[i];}
  int i=lower_bound(gcdf.begin(),gcdf.end(),u2*gtot)-gcdf.begin();i=min<int>(i,ls.size()-1);pdf=c->rest/c->tot*ls[i].pw/gtot;for(size_t k=0;k<c->id.size();k++)if(c->id[k]==i)pdf+=(c->cdf[k]-(k?c->cdf[k-1]:0))/c->tot;return i;}
};

struct Hit{bool ok;float t;V3 p,ng,n;int mat,win;bool dyn;};
struct Ctx{const Frame&F;LightGrid&lg;const float*on;};
static Hit isect(V3 o,V3 d,float tn,float tf,float time){RTCRayHit h;h.ray.org_x=o.x;h.ray.org_y=o.y;h.ray.org_z=o.z;h.ray.dir_x=d.x;h.ray.dir_y=d.y;h.ray.dir_z=d.z;h.ray.tnear=tn;h.ray.tfar=tf;h.ray.time=time;h.ray.mask=-1;h.ray.flags=0;h.hit.geomID=h.hit.instID[0]=RTC_INVALID_GEOMETRY_ID;rtcIntersect1(g.top,&h);Hit r;r.ok=h.hit.geomID!=RTC_INVALID_GEOMETRY_ID;if(!r.ok){r.t=tf;return r;}
 r.t=h.ray.tfar;r.p=o+d*r.t;r.ng=norm(V3(h.hit.Ng_x,h.hit.Ng_y,h.hit.Ng_z));r.dyn=h.hit.instID[0]==1;auto&m=r.dyn?g.md:g.ms;unsigned k=h.hit.primID;r.mat=m.mat[k];r.win=m.win[k];const unsigned*i=&m.i[k*3];V3 a(&m.n[i[0]*3]),b(&m.n[i[1]*3]),c(&m.n[i[2]*3]);float u=h.hit.u,v=h.hit.v;V3 n=a*(1-u-v)+b*u+c*v;float l=len(n);r.n=l>.1f?n/l:r.ng;if(dot(r.ng,d)>0){r.ng=-r.ng;}if(dot(r.n,r.ng)<0)r.n=-r.n;return r;}
static bool occl(V3 o,V3 d,float tf,float time){RTCRay r;r.org_x=o.x;r.org_y=o.y;r.org_z=o.z;r.dir_x=d.x;r.dir_y=d.y;r.dir_z=d.z;r.tnear=1e-3f;r.tfar=tf;r.time=time;r.mask=-1;r.flags=0;rtcOccluded1(g.top,&r);return r.tfar<0;}
static void basis(V3 n,V3&t,V3&b){float s=n.z>=0?1.f:-1.f,a=-1/(s+n.z),c=n.x*n.y*a;t=V3(1+s*n.x*n.x*a,s*c,-s*n.x);b=V3(c,s+n.y*n.y*a,-n.y);}
static float ggxD(float nh,float a){float a2=a*a,d=nh*nh*(a2-1)+1;return a2/(PI*d*d);}
static float smithG(float nv,float nl,float a){float a2=a*a;return 2*nl*nv/(nl*sqrtf(a2+(1-a2)*nv*nv)+nv*sqrtf(a2+(1-a2)*nl*nl)+1e-7f);}
static float schlick(float f0,float c){float m=clampf(1-c,0,1),m2=m*m;return f0+(1-f0)*m2*m2*m;}

// ── 天 ──
static V3 sky(const Frame&F,V3 d,bool disc){float z=d.z;float h=powf(clampf(1-max(z,0.f),0,1),F.horPow);V3 c=mix(V3(F.zen),V3(F.hor),h);float hd=clampf(1-fabsf(z)*4.f,0,1);c+=V3(F.domeC)*(hd*hd);V3 m(F.moonD);float cm=dot(d,m);float glow=powf(clampf(cm,0,1),64)*.10f+powf(clampf(cm,0,1),900)*.5f;
 float cl=0;if(F.cloudI>0&&z>.01f){V3 q=d*(1.f/(z+.12f));V3 w(F.wind);cl=fbmLoop(V3(q.x*1.6f,q.y*1.6f,3.7f),V3(w.x,w.y,0)*.0025f,F.time,F.period,5);cl=sstep(.46f,.78f,cl)*sstep(.01f,.14f,z);c=mix(c,V3(F.moonC)*F.moonI*(.012f+.09f*powf(clampf(cm,0,1),6)+.5f*powf(clampf(cm,0,1),60)),cl*F.cloudI);}
 c+=V3(F.moonC)*F.moonI*glow*(1-.5f*cl);
 if(disc&&F.moonSize>0){float ang=acosf(clampf(cm,-1,1));float e=F.moonSize;float k=1-sstep(e*.96f,e*1.02f,ang);if(k>0){V3 t,b;basis(m,t,b);float u=dot(d,t)/e,v=dot(d,b)/e;float mar=fbm(V3(u*2.2f+9,v*2.2f+4,1.3f),4);float cr=fbm(V3(u*7+2,v*7,5.3f),3);float sh=.55f+.6f*sstep(.35f,.62f,mar)+.25f*(cr-.5f);c+=V3(F.moonC)*(F.moonI*3.2f*k*sh*(1-.85f*cl*F.cloudI));}}
 if(disc&&F.starI>0&&z>.02f&&cm<cosf(F.moonSize*1.05f)){V3 q=d*260.f;int X=floorf(q.x),Y=floorf(q.y),Z=floorf(q.z);uint64_t hh=hash64((uint64_t)(X+4096)*73856093ull^(uint64_t)(Y+4096)*19349663ull^(uint64_t)(Z+4096)*83492791ull);if((hh&1023)<5){V3 f(q.x-X-.5f,q.y-Y-.5f,q.z-Z-.5f);float r=dot(f,f);float s=expf(-r*38)*(.2f+((hh>>12)&255)/255.f);c+=V3(.8f,.9f,1.f)*(s*F.starI*(1-cl)*sstep(.02f,.3f,z));}}
 return c;}

// 雾的噪声每帧先烘成 128 立方、可平铺的一块，走步时查表
static const int FV=128;static vector<float> fogVol;
static float nTile(float x,float y,float z,int per){float fx=floorf(x),fy=floorf(y),fz=floorf(z);int X=(int)fx,Y=(int)fy,Z=(int)fz;x-=fx;y-=fy;z-=fz;x=x*x*(3-2*x);y=y*y*(3-2*y);z=z*z*(3-2*z);const int m=per-1;auto at=[&](int a,int b,int c){return g.noise[((Z+c)&m)*NS*NS+((Y+b)&m)*NS+((X+a)&m)];};
 return mixf(mixf(mixf(at(0,0,0),at(1,0,0),x),mixf(at(0,1,0),at(1,1,0),x),y),mixf(mixf(at(0,0,1),at(1,0,1),x),mixf(at(0,1,1),at(1,1,1),x),y),z);}
static float fbmTile(V3 p){return (.5f*nTile(p.x,p.y,p.z,16)+.25f*nTile(p.x*2+5,p.y*2+9,p.z*2+3,32)+.125f*nTile(p.x*4+1,p.y*4+7,p.z*4+2,64))/.875f;}
static void bakeFog(const Frame&F){V3 w=V3(F.wind)/F.fogScale;float ph=F.time/F.period;ph-=floorf(ph);fogVol.resize((size_t)FV*FV*FV);atomic<int>nz{0};vector<thread>th;for(int t=0;t<(int)max(1u,thread::hardware_concurrency());t++)th.emplace_back([&]{int z;while((z=nz++)<FV)for(int y=0;y<FV;y++)for(int x=0;x<FV;x++){V3 p=V3(x,y,z)*(16.f/FV);float a=fbmTile(p-w*(ph*F.period)),b=fbmTile(p-w*((ph-1)*F.period));float m=mixf(a,b,ph);fogVol[((size_t)z*FV+y)*FV+x]=.5f+(m-.5f)/sqrtf(ph*ph+(1-ph)*(1-ph));}});for(auto&t:th)t.join();}
static inline float fogTex(V3 p){float x=p.x*(FV/16.f),y=p.y*(FV/16.f),z=p.z*(FV/16.f);float fx=floorf(x),fy=floorf(y),fz=floorf(z);int X=(int)fx,Y=(int)fy,Z=(int)fz;x-=fx;y-=fy;z-=fz;const int m=FV-1;int X0=X&m,X1=(X+1)&m;size_t a=((size_t)(Z&m)*FV+(Y&m))*FV,b=((size_t)(Z&m)*FV+((Y+1)&m))*FV,c=((size_t)((Z+1)&m)*FV+(Y&m))*FV,d=((size_t)((Z+1)&m)*FV+((Y+1)&m))*FV;const float*q=fogVol.data();return mixf(mixf(mixf(q[a+X0],q[a+X1],x),mixf(q[b+X0],q[b+X1],x),y),mixf(mixf(q[c+X0],q[c+X1],x),mixf(q[d+X0],q[d+X1],x),y),z);}
// ── 雾：消光和月光散射沿光线走几步，窗光的光晕另算解析解 ──
static float fogRho(const Frame&F,V3 p){float h=expf(-max(p.z-F.fogZ,0.f)/F.fogH);if(h<.004f)return 0;float n=1;if(F.fogN>0){float q=fogTex(V3(p.x/F.fogScale,p.y/F.fogScale,p.z/(F.fogScale*.45f)));n=mixf(1.f,clampf((q-.36f)*4.2f,0,2.4f),F.fogN);}return F.fogD*h*n;}
static void fogMarch(const Frame&F,V3 o,V3 d,float t,float jit,V3&add,float&T){add=V3(0);T=1;if(F.fogD<=0)return;t=min(t,F.fogFar);const int N=10;float od=0;V3 amb(F.fogC);float cm=dot(d,V3(F.moonD));float ph=.6f+F.fogMoon*powf(clampf(.5f+.5f*cm,0,1),5);float pt=0;for(int i=0;i<N;i++){float a=(i+1.f)/N;float te=t*a*a;float ds=te-pt;V3 p=o+d*(pt+ds*jit);float r=fogRho(F,p)*ds;float tr=expf(-r);add+=amb*(ph*T*(1-tr));T*=tr;od+=r;pt=te;}}

// ── 亮灯的窗，里面是一间有景深的小屋：墙、地、天花、灯、窗帘、桌前的影子 ──
static float atlasA(int cell,float u,float v,float&lumi){lumi=0;if(g.atlas.d.empty()||u<0||v<0||u>1||v>1)return 0;int cw=g.atlas.w/g.acols,chh=g.atlas.h/g.arows;cell%=max(1,g.acols*g.arows);int cx=cell%g.acols*cw,cy=cell/g.acols*chh;float x=u*(cw-1),y=(1-v)*(chh-1);int X=min((int)x,cw-2),Y=min((int)y,chh-2);x-=X;y-=Y;int ch=g.atlas.ch;auto at=[&](int a,int b,int c){return (float)g.atlas.d[((size_t)(cy+Y+b)*g.atlas.w+cx+X+a)*ch+c];};auto bi=[&](int c){return mixf(mixf(at(0,0,c),at(1,0,c),x),mixf(at(0,1,c),at(1,1,c),x),y)/255.f;};lumi=ch>1?bi(1):0;return bi(0);}
static V3 room(const Frame&F,const Win&w,V3 p,V3 d){V3 c(w.c),n(w.n),u(w.u),up=cross(n,u);if(up.z<0)up=-up;V3 q=p-c;float x=dot(q,u),y=dot(q,up);V3 dl(dot(d,u),dot(d,up),-dot(d,n));dl.z=max(dl.z,1e-3f);
 uint32_t sd=(uint32_t)w.seed;float r1=h1(sd),r2=h1(sd+101),r3=h1(sd+202),r4=h1(sd+303);V3 col(w.col);
 // 窗棂
 float bar=1;if(w.mullx>0){float g1=(x/w.hw*.5f+.5f)*(w.mullx+1);float e=fabsf(g1-roundf(g1))*2*w.hw/(w.mullx+1);float k=roundf(g1);if(k>.5f&&k<w.mullx+.5f&&e<w.mullw)bar=.05f;}if(w.mully>0){float g1=(y/w.hh*.5f+.5f)*(w.mully+1);float e=fabsf(g1-roundf(g1))*2*w.hh/(w.mully+1);float k=roundf(g1);if(k>.5f&&k<w.mully+.5f&&e<w.mullw)bar=.05f;}
 if(bar<1)return col*.02f;
 // 窗帘：两边垂着，褶子透光
 float out=1;V3 acc(0);if(w.curtain){float open=w.curtain==2?.30f+.25f*r2:.62f+.25f*r2;float xx=(x+dl.x/dl.z*.08f)/w.hw;float side=w.curtain==3?(xx*(r3>.5f?1:-1)+1)*.5f*1.5f:fabsf(xx);if(side>open){float f=.55f+.45f*sinf(xx*w.hw*38+r1*9);float grad=.55f+.45f*clampf((y/w.hh+1)*.5f,0,1);return col*mix(V3(1.f,.86f,.68f),V3(1),r4)*(.34f*f*grad);}}
 float D=w.depth,rw=w.hw*(1.35f+.7f*r1),fl=-w.hh-(.35f+.5f*r2),ce=w.hh+.25f+.35f*r3;
 float tz=D/dl.z,tx=dl.x>0?(rw-x)/dl.x:(dl.x<0?(-rw-x)/dl.x:1e9f),ty=dl.y>0?(ce-y)/dl.y:(dl.y<0?(fl-y)/dl.y:1e9f);float t=min(tz,min(tx,ty));V3 h(x+dl.x*t,y+dl.y*t,dl.z*t);V3 lp((r3-.5f)*rw*1.1f,ce-.32f-.4f*r1,D*(.42f+.25f*r4));
 V3 nn=t==tz?V3(0,0,-1):(t==tx?V3(dl.x>0?-1:1,0,0):V3(0,dl.y>0?-1:1,0));V3 alb=t==ty?(dl.y>0?V3(.86f,.83f,.78f):V3(.42f,.29f,.19f)):mix(mix(V3(.88f,.80f,.68f),V3(.60f,.70f,.72f),sstep(.6f,.7f,r2)),V3(.80f,.52f,.40f),sstep(.82f,.86f,r4));
 // 后墙上的画和架子
 if(t==tz){float a=h.x/rw,b=(h.y-fl)/(ce-fl);float fx=fabsf(a-(r1-.5f)*.9f),fy=fabsf(b-.62f);if(fx<.16f+.1f*r2&&fy<.11f+.05f*r3){alb=alb*V3(.35f+.4f*r4,.35f+.3f*r2,.32f+.4f*r1);if(fx>.13f+.1f*r2||fy>.09f+.05f*r3)alb=alb*.35f;}float s=fabsf(a+(r1-.5f)*1.1f);if(r3>.4f&&s<.24f&&b<.72f){float k=b*7;float fr=k-floorf(k);alb=fr<.14f?V3(.25f,.17f,.10f):V3(.18f)+V3(.5f*h1(sd+int(a*31)+int(k)*57),.4f*h1(sd+int(a*31)+9+int(k)*57),.35f*h1(sd+int(a*31)+5+int(k)*57))*(fr<.8f?1.f:.2f);}}
 V3 ld=lp-h;float d2=dot(ld,ld);float ndl=max(dot(nn,ld)/sqrtf(d2),0.f);float e=.22f+1.7f*ndl/(d2*.55f+.35f);V3 L=alb*col*e;
 {V3 o(x,y,0);V3 oc=lp-o;float b=dot(oc,dl);V3 cl=o+dl*b-lp;float r=len(cl);if(b<t)L+=col*(sstep(.17f,.12f,r)*4.5f+.05f/(r*r+.05f));}
 // 桌前的影子：贴在屋里一张透明卡片上，随周期轻轻换姿势
 if(w.card>=0&&w.cardn>0){float cz=.5f+.35f*D*r1;float cx=x+dl.x/dl.z*cz,cy=y+dl.y/dl.z*cz;float sway=.018f*sinf(2*PI*(F.time/F.period*(1+int(r2*2))+r3));float size=w.pw>0?w.pw:w.hh*1.5f;float uu=(cx-w.px+sway*(cy+w.hh))/size+.5f,vv=(cy+w.hh)/size;float ph=(F.time/F.period*(1+int(r4*2.99f))+r1);ph=(ph-floorf(ph))*w.cardn;int k=(int)ph%w.cardn;float fr=sstep(.35f,.65f,ph-floorf(ph)),l0,l1;float a0=atlasA(w.card+k,uu,vv,l0),a1=atlasA(w.card+(k+1)%w.cardn,uu,vv,l1);float a=mixf(a0,a1,fr),l=mixf(l0,l1,fr);if(dl.z*t>cz)L=mix(L,col*(.03f+.9f*l),a);}
 return L*out;}

// ── 材质花纹 ──
struct Surf{V3 base;float rough,metal,spec,coat,sss,sssr;V3 emis,n;};
static void bump(Surf&s,V3 p,float sc,float amt,int o){float e=.35f;auto f=[&](V3 q){return fbm(q*sc,o);};float c=f(p);V3 gr((f(p+V3(e/sc,0,0))-c),(f(p+V3(0,e/sc,0))-c),(f(p+V3(0,0,e/sc))-c));s.n=norm(s.n-(gr-s.n*dot(gr,s.n))*(amt/e));}
static Surf surf(const Frame&F,const Hit&h,float dist){const Mat&m=g.mats[h.mat];Surf s{V3(m.base),m.rough,m.metal,m.spec,m.coat,m.sss,m.sssr,V3(m.emis),h.n};V3 p=h.p;const float*q=m.p;
 switch(m.tex){
 case 1:{float sc=q[0]>0?q[0]:1;float a=fbm(p*(.35f*sc),4),b=fbm(V3(p.x*2.2f,p.y*2.2f,p.z*.16f)*sc,3);s.base=s.base*(.72f+.42f*a)*(.80f+.32f*b);if(dist<140&&q[1]>0)bump(s,p,7*sc,q[1],3);}break; // 灰泥、水泥，带雨痕
 case 2:{V3 an(fabsf(h.ng.x),fabsf(h.ng.y),fabsf(h.ng.z));float a=an.x>an.y?p.y:p.x,b=an.z>.7f?p.y:p.z;float bw=q[0]>0?q[0]:.24f,bh=q[1]>0?q[1]:.075f;float r=floorf(b/bh);float c=a/bw+.5f*((int)r&1);float ic=floorf(c),fx=c-ic,fy=b/bh-r;float mt=min(min(fx,1-fx)*bw,min(fy,1-fy)*bh);float k=h1((uint32_t)((int)ic*7919+(int)r*104729));float far=sstep(30,90,dist);float mo=mixf(sstep(.004f,.009f,mt),.86f,far);s.base=mix(V3(.32f,.30f,.27f)*lum(s.base)*2.f,s.base*(.68f+.62f*mixf(k,.5f,far)),mo)*(.8f+.4f*fbm(p*.6f,3));s.rough=mixf(.95f,s.rough,mo);if(dist<60)bump(s,p,26,.05f,2);}break; // 砖
 case 3:{float pu=fbm(V3(p.x,p.y,0)*(q[0]>0?q[0]:.13f),4);float w=sstep(.44f,.56f,pu+(q[1]));s.rough=mixf(s.rough,.045f,w);s.base=s.base*mixf(.75f+.6f*fbm(p*3.f,3),.42f,w);s.spec=mixf(s.spec,.5f,w);if(dist<220){Surf t=s;bump(t,p,9,.30f*(1-w)+.004f,3);s.n=t.n;}}break; // 湿路面，低处积水
 case 4:{float T=2*PI*F.time/F.period;float A=q[0]>0?q[0]:.05f,sc=q[1]>0?q[1]:1;float gx=0,gy=0;for(int i=0;i<14;i++){float an=h1(i*3+1)*2*PI,k=sc*(.55f*powf(1.33f,i)),c=1+int(h1(i*3+2)*3+i*.35f),ph=h1(i*3+3)*6.28f;float dx=cosf(an),dy=sinf(an);float s1=cosf(k*(dx*p.x+dy*p.y)+T*c+ph)*A*(1.f/(1+i*.32f));gx+=dx*s1;gy+=dy*s1;}float cal=.35f+.9f*fbm(V3(p.x,p.y,2)*.035f,3);float fd=1/(1+dist*.0009f);s.n=norm(V3(-gx*cal*fd,-gy*cal*fd,1));}break; // 水面，周期起伏
 case 5:{float a=fbm(p*V3(1.2f,1.2f,9),4),b=n3(p.x*3,p.y*3,p.z*40);s.base=s.base*(.62f+.5f*a+.25f*b);}break; // 木头
 case 6:{float rw=q[0]>0?q[0]:.3f;float a=fabsf(h.ng.x)>fabsf(h.ng.y)?p.y:p.x;float along=fabsf(h.ng.x)>fabsf(h.ng.y)?p.x:p.y;float slope=p.z/rw+0*along;float fz=slope-floorf(slope),fx=a/rw-floorf(a/rw);float far=sstep(60,160,dist);float k=h1((uint32_t)((int)floorf(slope)*7919+(int)floorf(a/rw)*31));s.base=s.base*mixf((.7f+.5f*k)*(.55f+.45f*sstep(0,.25f,fz)),.86f,far);if(far<1){V3 t=norm(cross(V3(0,0,1),h.ng));s.n=norm(s.n+t*((fx-.5f)*.7f*(1-far)));}}break; // 瓦
 case 7:{float sn=fbm(p*.9f,3);s.base=s.base*(.92f+.1f*sn);if(dist<120)bump(s,p,5,.10f,4);}break; // 雪
 case 8:{float n=fbm(p*(q[0]>0?q[0]:14),3);s.rough=clampf(s.rough+(n-.5f)*.12f,.03f,1);if(dist<30)bump(s,p,(q[0]>0?q[0]:14)*3,q[1]>0?q[1]:.015f,2);}break; // 软胶、漆面的细微不平
 }return s;}

static V3 brdfCos(const Surf&s,V3 n,V3 v,V3 l,bool specOn){float nl=dot(n,l);if(nl<=0)return V3(0);float nv=max(dot(n,v),1e-3f);V3 r=s.base*((1-s.metal)/PI);if(specOn){V3 h=norm(v+l);float a=max(s.rough*s.rough,.002f),nh=max(dot(n,h),0.f),vh=max(dot(v,h),0.f);float D=ggxD(nh,a),Gm=smithG(nv,nl,a);float f=schlick(.08f*s.spec,vh);V3 fr=s.metal>0?mix(V3(f),s.base+(V3(1)-s.base)*schlick(0,vh),s.metal):V3(f);r+=fr*(D*Gm/(4*nv*nl+1e-6f));}return r*nl;}
static V3 lightAt(Ctx&C,Rng&r,V3 p,V3 ng,V3 n,V3 v,const Surf&s,bool specOn,float time,int M){V3 res(0);const Frame&F=C.F;
 if(!C.lg.ls.empty()){Cell*c=C.lg.get(p);if(c->tot>0){float ws=0,bt=0;V3 bf(0),bp;float u0=r.f();for(int k=0;k<M;k++){float pdf;int i=C.lg.pick(c,(k+u0)/M,r.f(),pdf);if(i<0||pdf<=0)continue;const L&l=C.lg.ls[i];V3 q=l.c+l.u*((r.f()*2-1)*l.hw)+l.v*((r.f()*2-1)*l.hh);V3 d=q-p;float d2=dot(d,d),ds=sqrtf(d2);d=d/ds;float cl=-dot(d,l.n);if(cl<=0||dot(ng,d)<=0)continue;V3 f=brdfCos(s,n,v,d,specOn)*l.rad;float e=l.expo>1?powf(cl,l.expo):cl;float G=e*4*l.hw*l.hh/max(d2,.0025f);f=f*G;float tg=lum(f);if(tg<=0)continue;float w=tg/pdf;ws+=w;if(r.f()*ws<w){bt=tg;bf=f;bp=q;}}
  if(bt>0){V3 d=bp-p;float ds=len(d);d=d/ds;if(!occl(p+ng*(1e-3f+ds*2e-5f),d,ds*.999f-.004f,time))res+=bf*(ws/(M*bt));}}}
 if(F.moonI>0){V3 m(F.moonD),t,b;basis(m,t,b);float a=r.f()*2*PI,q=sqrtf(r.f())*.012f;V3 d=norm(m+t*(cosf(a)*q)+b*(sinf(a)*q));if(dot(ng,d)>0){V3 f=brdfCos(s,n,v,d,specOn)*V3(F.moonC)*F.moonI;if(lum(f)>1e-6f&&!occl(p+ng*2e-3f,d,1e5f,time))res+=f;}}
 return res;}

struct Aov{V3 alb,nrm;float z;int win;};
static V3 path(Ctx&C,Rng&r,V3 o,V3 d,float time,Aov&av){const Frame&F=C.F;V3 Lo(0),T(1);bool spec=true,first=true,aovDone=false;float tot=0;float cl=1e9f;
 for(int b=0;b<=F.maxb;b++){Hit h=isect(o,d,b?1e-3f:.01f,1e6f,time);if(b==0){av.z=h.ok?h.t:1e6f;av.win=h.ok?h.win:-2;}
  if(first||spec){V3 a;float tr;fogMarch(F,o,d,h.t,r.f(),a,tr);Lo+=T*a;T=T*tr;}
  if(!h.ok){V3 s=sky(F,d,spec);if(!spec)s=V3(min(s.x,1.f),min(s.y,1.f),min(s.z,1.f));Lo+=T*s*(b>1&&!spec?1:1);if(!aovDone){V3 k=s;av.alb=V3(min(k.x,1.f),min(k.y,1.f),min(k.z,1.f));av.nrm=V3(0);}break;}
  tot+=h.t;V3 v=-d;
  if(h.win>=0){const Win&w=g.wins[h.win];float on=C.on[h.win];float nv=fabsf(dot(h.n,v));float fr=schlick(.045f,nv);V3 e(0);if(on>0&&spec)e=room(F,w,h.p,d)*(w.inten*on);else if(on<=0)e=V3(.0010f,.0012f,.0018f);
   Lo+=T*e*(1-fr);if(!aovDone){float k=lum(e)>1?1/lum(e):1;av.alb=e*k+V3(.03f);av.nrm=h.n;aovDone=true;}if(b==F.maxb||!spec)break;
   T=T*fr;if(lum(T)<.002f)break;V3 n=h.n;if(w.pad>0){float k=(fbm(h.p*.9f,2)-.5f)*w.pad;n=norm(n+V3(w.u)*k+V3(0,0,1)*k*.6f);}d=norm(d-n*(2*dot(d,n)));if(dot(d,h.ng)<=0)break;o=h.p+h.ng*2e-3f;first=false;continue;}
  Surf s=surf(F,h,tot);if(dot(s.n,v)<.02f){s.n=norm(s.n+v*(.02f-dot(s.n,v)+.01f));}
  if(lum(s.emis)>0&&(spec||b==0)){Lo+=T*s.emis;}
  if(!aovDone){av.alb=lum(s.emis)>0?V3(min(1.f,s.emis.x),min(1.f,s.emis.y),min(1.f,s.emis.z)):s.base;av.nrm=s.n;if(!(s.rough<.12f&&b==0&&lum(s.base)<.1f))aovDone=true;}
  if(b==F.maxb){break;}
  float nv=max(dot(s.n,v),1e-3f);
  // 清漆层
  if(s.coat>0){float fc=schlick(.04f,nv)*s.coat;float pc=clampf(fc,.05f*s.coat+.02f,.9f);if(spec&&r.f()<pc){T=T*(fc/pc);V3 n=s.n;float a=.08f*.08f;float u1=r.f(),u2=r.f();float ct=sqrtf((1-u1)/(1+(a*a-1)*u1)),st=sqrtf(max(0.f,1-ct*ct));V3 t,bb;basis(n,t,bb);V3 hh=norm(t*(st*cosf(2*PI*u2))+bb*(st*sinf(2*PI*u2))+n*ct);d=norm(d-hh*(2*dot(d,hh)));if(dot(d,h.ng)<=0)break;o=h.p+h.ng*2e-3f;first=false;continue;}if(spec)T=T*((1-fc)/(1-pc));}
  bool sharp=s.rough<.32f;float f0=.08f*s.spec;float fr=s.metal>0?mixf(schlick(f0,nv),lum(s.base),s.metal):schlick(f0,nv);
  if(sharp&&(spec||s.metal>.5f)){float ps=clampf(fr,.08f,.95f);if(s.metal>.95f)ps=1;if(r.f()<ps){float a=max(s.rough*s.rough,.0008f);V3 t,bb;basis(s.n,t,bb);V3 dir;V3 vl(dot(v,t),dot(v,bb),dot(v,s.n));V3 vh=norm(V3(a*vl.x,a*vl.y,vl.z));float lsq=vh.x*vh.x+vh.y*vh.y;V3 T1=lsq>0?V3(-vh.y,vh.x,0)/sqrtf(lsq):V3(1,0,0),T2=cross(vh,T1);float rr=sqrtf(r.f()),ph=2*PI*r.f();float t1=rr*cosf(ph),t2=rr*sinf(ph),sq=.5f*(1+vh.z);t2=(1-sq)*sqrtf(max(0.f,1-t1*t1))+sq*t2;V3 nh=T1*t1+T2*t2+vh*sqrtf(max(0.f,1-t1*t1-t2*t2));V3 hl=norm(V3(a*nh.x,a*nh.y,max(0.f,nh.z)));V3 hh=t*hl.x+bb*hl.y+s.n*hl.z;dir=norm(d-hh*(2*dot(d,hh)));if(dot(dir,h.ng)<=0)break;float nl=max(dot(s.n,dir),1e-4f),vhd=max(dot(v,hh),0.f);float a2=a*a;float g1=2*nl/(nl+sqrtf(a2+(1-a2)*nl*nl));V3 f=s.metal>0?mix(V3(schlick(f0,vhd)),s.base+(V3(1)-s.base)*schlick(0,vhd),s.metal):V3(schlick(f0,vhd));T=T*f*(g1/ps);o=h.p+h.ng*2e-3f;d=dir;first=false;if(s.rough>.2f)cl=F.clampv;continue;}
   T=T*(clampf(1-fr,0,1)/(1-ps));if(s.metal>.95f)break;}
  V3 sp=h.p,sn=s.n,sg=h.ng;
  // 软胶的次表面：换到附近一点去接光
  if(s.sss>0&&b==0&&r.f()<s.sss){float rad=-logf(max(1e-4f,1-r.f()*.97f))*s.sssr;float a=r.f()*2*PI;V3 t,bb;basis(h.ng,t,bb);V3 q=h.p+(t*cosf(a)+bb*sinf(a))*rad+h.ng*rad*1.2f;Hit k=isect(q,-h.ng,0,rad*3.f,time);if(k.ok&&k.mat==h.mat){sp=k.p;sn=k.n;sg=k.ng;if(dot(sg,h.ng)<0){sg=-sg;sn=-sn;}}s.metal=0;}
  V3 dl=lightAt(C,r,sp,sg,sn,v,s,!sharp,time,b==0?8:3)*T;float lm=lum(dl);float cc=b==0?F.clampv*4:min(cl,F.clampv);if(lm>cc)dl=dl*(cc/lm);Lo+=dl;
  // 漫反射再弹一次
  float u1=r.f(),u2=r.f();float rr=sqrtf(u1);V3 t,bb;basis(sn,t,bb);d=norm(t*(rr*cosf(2*PI*u2))+bb*(rr*sinf(2*PI*u2))+sn*sqrtf(max(0.f,1-u1)));if(dot(d,sg)<=0)break;T=T*s.base*(1-s.metal);if(lum(T)<.004f)break;o=sp+sg*2e-3f;spec=false;first=false;}
 return Lo;}

// 窗光在雾里的光晕：点光沿视线的散射有解析解，没有噪点。被前面的楼挡住的部分按深度切掉
struct GL{float x,y,z,nx,ny,nz,r,g,b,h2;float maxd;};
struct Pack{int n=0;vector<float>x,y,z,nx,ny,nz,r,g,b,h2,md;void clear(){n=0;for(auto v:{&x,&y,&z,&nx,&ny,&nz,&r,&g,&b,&h2,&md})v->clear();}void push(const GL&l){n++;x.push_back(l.x);y.push_back(l.y);z.push_back(l.z);nx.push_back(l.nx);ny.push_back(l.ny);nz.push_back(l.nz);r.push_back(l.r);g.push_back(l.g);b.push_back(l.b);h2.push_back(l.h2);md.push_back(l.maxd);}};
static inline float at01(float x){float a=fabsf(x);float inv=a>1?1/a:a;float s=inv*inv;float r=inv*(.99997726f+s*(-.33262347f+s*(.19354346f+s*(-.11643287f+s*(.05265332f+s*-.01172120f)))));r=a>1?1.57079633f-r:r;return x<0?-r:r;}
static V3 airlight(const Frame&F,const Pack&P,V3 o,V3 d,float tmax){float sr=0,sg=0,sb=0;const float*X=P.x.data(),*Y=P.y.data(),*Z=P.z.data(),*NX=P.nx.data(),*NY=P.ny.data(),*NZ=P.nz.data(),*R=P.r.data(),*Gc=P.g.data(),*B=P.b.data(),*H2=P.h2.data(),*MD=P.md.data();const float ke=F.fogD*.35f;
 #pragma GCC ivdep
 for(int i=0;i<P.n;i++){float ox=X[i]-o.x,oy=Y[i]-o.y,oz=Z[i]-o.z;float t0=ox*d.x+oy*d.y+oz*d.z;float d2=ox*ox+oy*oy+oz*oz-t0*t0;d2=d2>0?d2:0;float h=sqrtf(d2+H2[i]);float ih=1/h;float a=at01((tmax-t0)*ih)+at01(t0*ih);a=a>0?a:0;float tm=t0<0?0:(t0>tmax?tmax:t0);float px=-ox+d.x*tm,py=-oy+d.y*tm,pz=-oz+d.z*tm;float pl=sqrtf(px*px+py*py+pz*pz)+1e-4f;float c=(px*NX[i]+py*NY[i]+pz*NZ[i])/pl*.7f+.5f;c=c<0?0:(c>1?1:c);float w=.35f+.65f*c;float q=(h/MD[i]-.45f)*(1/.55f);q=q<0?0:(q>1?1:q);float fade=1-q*q*(3-2*q);float x=tm*ke;float ex=1/(1+x+x*x*.48f+x*x*x*.235f);float k=a*ih*w*fade*ex;sr+=R[i]*k;sg+=Gc[i]*k;sb+=B[i]*k;}
 return V3(sr,sg,sb);}

extern "C" int eng_render(const Frame*Fp,const float*on,const float*exI,float*out,float*glow,float*alb,float*nrm,float*depth,int*winid){
 const Frame F=*Fp;const int W=F.W,H=F.H,cw=F.x1-F.x0,ch=F.y1-F.y0;LightGrid lg;vector<GL>gl;
 for(size_t i=0;i<g.wins.size();i++)if(on[i]>0){const Win&w=g.wins[i];V3 n(w.n),u(w.u);L l;l.c=V3(w.c)+n*.03f;l.n=n;l.u=u;l.v=cross(n,u);l.hw=w.hw*.95f;l.hh=w.hh*.95f;l.expo=1;l.rad=V3(w.col)*(w.inten*on[i]*.62f);l.pw=lum(l.rad)*4*l.hw*l.hh;l.glow=1;if(l.pw>0)lg.ls.push_back(l);}
 for(size_t i=0;i<g.extra.size();i++){const Light&w=g.extra[i];float k=exI?exI[i]:1;if(k<=0)continue;L l;l.c=V3(w.c);l.n=V3(w.n);l.u=V3(w.u);l.v=cross(l.n,l.u);l.hw=w.hw;l.hh=w.hh;l.expo=w.expo;l.rad=V3(w.col)*k;l.pw=lum(l.rad)*4*l.hw*l.hh;l.glow=w.glow;if(l.pw>0)lg.ls.push_back(l);}
 if(F.fogD>0&&F.fogN>0)bakeFog(F);RTCBounds bb;rtcGetSceneBounds(g.top,&bb);lg.build(V3(bb.lower_x,bb.lower_y,bb.lower_z)-V3(1),V3(bb.upper_x,bb.upper_y,bb.upper_z)+V3(1));
 for(auto&l:lg.ls)if(l.glow>0&&F.glowI>0){float A=4*l.hw*l.hh;V3 p=l.c+l.n*(F.glowH*.3f);float dens=expf(-max(p.z-F.fogZ,0.f)/(F.fogH*2.5f));V3 k=l.rad*(A*F.glowI*l.glow*(.35f+.65f*dens));GL q{p.x,p.y,p.z,l.n.x,l.n.y,l.n.z,k.x,k.y,k.z,F.glowH*F.glowH,F.glowMax};gl.push_back(q);}
 Ctx C{F,lg,on};const int TS=24;int tx=(cw+TS-1)/TS,ty=(ch+TS-1)/TS;atomic<int>next{0};int nt=max(1u,thread::hardware_concurrency());vector<thread>th;
 V3 P0(F.cam0),R0(F.cam0+3),U0(F.cam0+6),D0(F.cam0+9),P1(F.cam1),R1(F.cam1+3),U1(F.cam1+6),D1(F.cam1+9);float tany=F.tanx*H/W;
 for(int k=0;k<nt;k++)th.emplace_back([&]{int q;Pack ids;while((q=next++)<tx*ty){int ax=F.x0+(q%tx)*TS,ay=F.y0+(q/tx)*TS,bx=min(ax+TS,F.x1),by=min(ay+TS,F.y1);
   // 这一块画面会用到哪些光晕
   ids.clear();{V3 pc=(P0+P1)*.5f,R=R0,U=U0,D=D0;float cx=((ax+bx)*.5f/W*2-1)*F.tanx,cy=(1-(ay+by)*.5f/H*2)*tany;V3 cd=norm(D+R*cx+U*cy);float ha=atanf(TS*1.0f/W*F.tanx*2)+.002f;for(size_t i=0;i<gl.size();i++){V3 o=V3(gl[i].x,gl[i].y,gl[i].z)-pc;float ds=len(o);float t0=dot(o,cd);float perp=sqrtf(max(ds*ds-t0*t0,0.f))-ds*ha;if(perp<gl[i].maxd)ids.push(gl[i]);}}
   for(int y=ay;y<by;y++)for(int x=ax;x<bx;x++){size_t o=(size_t)(y-F.y0)*cw+(x-F.x0);uint64_t hs=hash64((uint64_t)y*W+x+((uint64_t)F.seed<<32));Rng r{hs};float r0=r.f(),r1=r.f(),r2=r.f(),r3=r.f(),r4=r.f();V3 c(0),gs(0),a(0),n(0);float z=0;int gn=0;int best=-2;
     for(int s=0;s<F.spp;s++){float jx=r0+s*.7548776662f,jy=r1+s*.5698402910f,jt=r2+s*.6180339887f,lx=r3+s*.8191725134f,ly=r4+s*.6710436067f;jx-=floorf(jx);jy-=floorf(jy);jt-=floorf(jt);lx-=floorf(lx);ly-=floorf(ly);
      // 帐篷滤镜，边缘更干净
      auto tent=[](float u){return u<.5f?sqrtf(2*u)-1:1-sqrtf(2-2*u);};float px=((x+.5f+tent(jx)*.9f)/W*2-1)*F.tanx,py=(1-(y+.5f+tent(jy)*.9f)/H*2)*tany;
      V3 P=mix(P0,P1,jt),R=mix(R0,R1,jt),U=mix(U0,U1,jt),D=mix(D0,D1,jt);V3 d=norm(D+R*px+U*py);V3 org=P;if(F.aper>0){float a1=2*PI*lx,rr=sqrtf(ly)*F.aper;if(F.blades>2){float k=2*PI/F.blades;float m=a1-floorf(a1/k)*k-k*.5f;rr*=cosf(k*.5f)/cosf(m);}V3 fp=P+d*(F.focus/dot(d,D));org=P+R*(cosf(a1)*rr)+U*(sinf(a1)*rr);d=norm(fp-org);}
      Aov av;av.alb=av.nrm=V3(0);V3 L=path(C,r,org,d,jt,av);{float lm=L.x+L.y+L.z;if(!(lm>=0&&lm<1e9f))L=V3(0);else if(lm>40)L=L*(40/lm);}c+=L;a+=av.alb;n+=av.nrm;z+=min(av.z,1e5f);if(s==0)best=av.win;
      if(ids.n&&gn<F.glowspp){gs+=airlight(F,ids,org,d,min(av.z,F.fogFar));gn++;}}
     float k=1.f/F.spp;c=c*k;a=a*k;n=n*k;out[o*3]=c.x;out[o*3+1]=c.y;out[o*3+2]=c.z;alb[o*3]=a.x;alb[o*3+1]=a.y;alb[o*3+2]=a.z;nrm[o*3]=n.x;nrm[o*3+1]=n.y;nrm[o*3+2]=n.z;depth[o]=z*k;winid[o]=best;if(gn)gs=gs/gn;glow[o*3]=gs.x;glow[o*3+1]=gs.y;glow[o*3+2]=gs.z;}}});
 for(auto&t:th)t.join();
 if(F.denoise){static OIDNDevice dv=nullptr;if(!dv){dv=oidnNewDevice(OIDN_DEVICE_TYPE_CPU);oidnCommitDevice(dv);}size_t b=(size_t)cw*ch*12;OIDNBuffer bc=oidnNewBuffer(dv,b),ba=oidnNewBuffer(dv,b),bn=oidnNewBuffer(dv,b);memcpy(oidnGetBufferData(bc),out,b);memcpy(oidnGetBufferData(ba),alb,b);memcpy(oidnGetBufferData(bn),nrm,b);OIDNFilter f=oidnNewFilter(dv,"RT");oidnSetFilterImage(f,"color",bc,OIDN_FORMAT_FLOAT3,cw,ch,0,0,0);oidnSetFilterImage(f,"albedo",ba,OIDN_FORMAT_FLOAT3,cw,ch,0,0,0);oidnSetFilterImage(f,"normal",bn,OIDN_FORMAT_FLOAT3,cw,ch,0,0,0);oidnSetFilterImage(f,"output",bc,OIDN_FORMAT_FLOAT3,cw,ch,0,0,0);oidnSetFilterBool(f,"hdr",true);oidnSetFilterInt(f,"quality",F.denoise==2?OIDN_QUALITY_HIGH:OIDN_QUALITY_BALANCED);oidnCommitFilter(f);oidnExecuteFilter(f);const char*em;if(oidnGetDeviceError(dv,&em)!=OIDN_ERROR_NONE)fprintf(stderr,"oidn %s\n",em);memcpy(out,oidnGetBufferData(bc),b);oidnReleaseFilter(f);oidnReleaseBuffer(bc);oidnReleaseBuffer(ba);oidnReleaseBuffer(bn);}
 return (int)lg.ls.size();}
