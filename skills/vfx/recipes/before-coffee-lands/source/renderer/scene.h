// 静态场景: 面片(平行四边形, 带光照贴图)、静态网格(逐顶点光照)、材质、发光体、光照分组烘焙
#pragma once
#include "base.h"
#include <embree4/rtcore.h>
#include <omp.h>
#include <chrono>
static double 现在(){return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();}
struct Tex{int W=0,H=0,nl=0; std::vector<int> w,h; std::vector<size_t> of; std::vector<f16> d;
  void build(int W_,int H_,const float*rgba){W=W_;H=H_; std::vector<float> c(rgba,rgba+(size_t)W*H*4); int a=W,b=H; nl=0;w.clear();h.clear();of.clear();d.clear(); while(true){of.push_back(d.size());w.push_back(a);h.push_back(b);nl++; size_t o=d.size(); d.resize(o+(size_t)a*b*4); for(size_t i=0;i<(size_t)a*b*4;i++)d[o+i]=c[i]; if(a==1&&b==1)break; int a2=std::max(1,a/2),b2=std::max(1,b/2); std::vector<float> t((size_t)a2*b*4),r((size_t)a2*b2*4); static const float K[4]={.125f,.375f,.375f,.125f};
      #pragma omp parallel for
      for(int y=0;y<b;y++)for(int x=0;x<a2;x++)for(int k=0;k<4;k++){float s=0;for(int j=0;j<4;j++)s+=K[j]*c[((size_t)y*a+std::clamp(x*2-1+j,0,a-1))*4+k];t[((size_t)y*a2+x)*4+k]=s;}
      #pragma omp parallel for
      for(int y=0;y<b2;y++)for(int x=0;x<a2;x++)for(int k=0;k<4;k++){float s=0;for(int j=0;j<4;j++)s+=K[j]*t[((size_t)std::clamp(y*2-1+j,0,b-1)*a2+x)*4+k];r[((size_t)y*a2+x)*4+k]=s;}
      c.swap(r);a=a2;b=b2;}}
  inline __m128 tx(int l,int x,int y,bool rp)const{int a=w[l],b=h[l]; if(rp){x%=a;if(x<0)x+=a;y%=b;if(y<0)y+=b;}else{x=x<0?0:x>=a?a-1:x;y=y<0?0:y>=b?b-1:y;} return _mm_cvtph_ps(_mm_loadl_epi64((const __m128i*)&d[of[l]+((size_t)y*a+x)*4]));}
  inline __m128 bil(int l,float u,float v,bool rp)const{float x=u*w[l]-.5f,y=v*h[l]-.5f; int i=(int)floorf(x),j=(int)floorf(y); __m128 fx=_mm_set1_ps(x-i),fy=_mm_set1_ps(y-j),o=_mm_set1_ps(1); __m128 a=_mm_add_ps(_mm_mul_ps(tx(l,i,j,rp),_mm_sub_ps(o,fx)),_mm_mul_ps(tx(l,i+1,j,rp),fx)),b=_mm_add_ps(_mm_mul_ps(tx(l,i,j+1,rp),_mm_sub_ps(o,fx)),_mm_mul_ps(tx(l,i+1,j+1,rp),fx)); return _mm_add_ps(_mm_mul_ps(a,_mm_sub_ps(o,fy)),_mm_mul_ps(b,fy));}
  // texw: 采样脚印宽度(以 0 级纹素计)
  V3 at(float u,float v,float texw,bool rp,float*A=0)const{float l=clampf(log2f(std::max(texw,1e-3f)),0,nl-1.001f); int i=(int)l; float f=l-i; __m128 c=bil(i,u,v,rp); if(f>.01f)c=_mm_add_ps(_mm_mul_ps(c,_mm_set1_ps(1-f)),_mm_mul_ps(bil(i+1,u,v,rp),_mm_set1_ps(f))); alignas(16) float q[4]; _mm_store_ps(q,c); if(A)*A=q[3]; return V3(q[0],q[1],q[2]);}
  V3 平均(float u0,float v0,float u1,float v1)const{int l=0; while(l+1<nl&&(u1-u0)*w[l]>16)l++; V3 s(0); const int N=12; for(int j=0;j<N;j++)for(int i=0;i<N;i++){alignas(16) float q[4]; _mm_store_ps(q,bil(l,u0+(u1-u0)*(i+.5f)/N,v0+(v1-v0)*(j+.5f)/N,false)); s+=V3(q[0],q[1],q[2]);} return s/(N*N);}
};
static void 读贴图(Tex&t,const std::string&p){Npy a=读npy(p); if(a.sh.size()!=3)错("贴图要 (高,宽,3或4) "+p); int h=a.sh[0],w=a.sh[1],c=a.sh[2]; auto f=a.f(); std::vector<float> r((size_t)w*h*4,1.f); for(size_t i=0;i<(size_t)w*h;i++)for(int k=0;k<std::min(c,4);k++)r[i*4+k]=f[i*c+k]; t.build(w,h,r.data());}
struct Mat{std::string name; V3 col; float rough=.6,F0=.04; int tex=-1; float scale=1; bool vert=false;};
struct Quad{V3 o,u,v,n; float lu,lv; int mat,lw,lh,surf; int off;};
inline float 柔(float u,float v){float a=1-(2*u-1)*(2*u-1),b=1-(2*v-1)*(2*v-1); a*=b; return 2.6f*a*a;}   // 柔边灯：中间亮、边上渐暗，映在地上不露灯板
struct Emit{std::string name; int kind; V3 o,u,v,n; float r; V3 L; int nx=1,ny=1; bool tex=false,cam=true,sec=true,two=false,soft=false; int g0=0; float gain=1; V3 now;};
enum{M_ROOM=1,M_COF=2,M_DYN=4,M_ECAM=8,M_ESEC=16};
enum{G_QUAD=0,G_SMESH=1,G_EMIT=2,G_COF=3,G_DYN0=4};
struct SMesh{Mesh m; int mat; int off;};
struct FloodSurf{std::string name; int quad; int gx,gy,g0;};
struct Scene{std::string dir; std::vector<Mat> mats; std::vector<Tex> texs; std::vector<Quad> quads; std::vector<SMesh> sm; std::vector<Emit> em; std::vector<FloodSurf> fs; RTCDevice dev=0;
  int nP=0,nG=0,gV=0; int vx=5,vy=5,vz=4; V3 lo=V3(-1.9f,-2.6f,0),hi=V3(1.9f,1.05f,2.5f); std::vector<f16> E; // E[p*nG*3+g*3+c]
  std::vector<V3> pP,pN; std::vector<int> pM;
  int mid(const std::string&n){for(size_t i=0;i<mats.size();i++)if(mats[i].name==n)return i; 错("没有材质 "+n);}
  void 读(const std::string&p){J j=读json(p); size_t k=p.find_last_of('/'); dir=k==std::string::npos?"":p.substr(0,k+1); auto path=[&](const std::string&s){return s.size()&&s[0]=='/'?s:dir+s;};
    for(auto&m:j["材质"].a){Mat q; q.name=m["名"].str(); q.col=m["颜色"].v3(V3(.5f)); q.rough=m["粗糙"].f(.6f); q.F0=m["F0"].f(.04f); q.scale=m["贴图尺度"].f(1); q.vert=m["竖"].i(); if(m.has("贴图")){texs.emplace_back(); 读贴图(texs.back(),path(m["贴图"].str())); q.tex=texs.size()-1;} mats.push_back(q);}
    auto a=读npy(path(j["面片"].str())); auto f=a.f(); int c=a.sh[1]; for(int i=0;i<a.sh[0];i++){const float*q=&f[i*c]; Quad z; z.o=V3(q[0],q[1],q[2]);z.u=V3(q[3],q[4],q[5]);z.v=V3(q[6],q[7],q[8]);z.n=norm(cross(z.u,z.v));z.lu=len(z.u);z.lv=len(z.v);z.mat=q[9];z.lw=q[10];z.lh=q[11];z.surf=-1;z.off=nP;nP+=z.lw*z.lh;quads.push_back(z);}
    for(auto&m:j["静态网格"].a){SMesh s; s.m.v=读v3(path(m["顶点"].str())); s.m.f=读npy(path(m["面"].str())).u(); if(m.has("法线"))s.m.n=读v3(path(m["法线"].str())); else 算法线(s.m); s.mat=mid(m["材质"].str()); s.off=nP; nP+=s.m.v.size(); sm.push_back(std::move(s));}
    for(auto&e:j["发光体"].a){Emit q; q.name=e["名"].str(); q.kind=e["形"].str()==std::string("球"); if(q.kind){q.o=e["心"].v3();q.r=e["半径"].f();}else{q.o=e["原点"].v3();q.u=e["边u"].v3();q.v=e["边v"].v3();q.n=norm(cross(q.u,q.v));} q.L=e["辐射"].v3(V3(1)); q.tex=e["贴图"].i(); if(e.has("分格")){q.nx=e["分格"][0].i();q.ny=e["分格"][1].i();} q.cam=e["相机可见"].i(1);q.sec=e["次级可见"].i(1);q.two=e["双面"].i(0);q.soft=e["柔边"].i(0); q.g0=nG; nG+=q.nx*q.ny; em.push_back(q);}
    for(auto&s:j["铺开面"].a){FloodSurf z; z.name=s["名"].str(); z.quad=s["面片"].i(); Quad&q=quads[z.quad]; q.surf=fs.size(); z.gx=std::max(1,(int)ceilf(q.lu/.65f)); z.gy=std::max(1,(int)ceilf(q.lv/.65f)); z.g0=nG; nG+=z.gx*z.gy; fs.push_back(z);}
    gV=nG; nG+=vx*vy*vz;
    pP.resize(nP);pN.resize(nP);pM.resize(nP); for(auto&q:quads)for(int y=0;y<q.lh;y++)for(int x=0;x<q.lw;x++){int i=q.off+y*q.lw+x; pP[i]=q.o+q.u*((x+.5f)/q.lw)+q.v*((y+.5f)/q.lh); pN[i]=q.n; pM[i]=q.mat;} for(auto&s:sm)for(size_t k=0;k<s.m.v.size();k++){pP[s.off+k]=s.m.v[k];pN[s.off+k]=s.m.n[k];pM[s.off+k]=s.mat;}
  }
  V3 cellc(int g,V3 r)const{int x=g%vx,y=g/vx%vy,z=g/vx/vy; return lo+(hi-lo)*V3((x+r.x)/vx,(y+r.y)/vy,(z+r.z)/vz);}
  RTCGeometry 面片几何(){RTCGeometry g=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_QUAD); V3*v=(V3*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,12,quads.size()*4); u32*f=(u32*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT4,16,quads.size()); for(size_t i=0;i<quads.size();i++){Quad&q=quads[i]; v[i*4]=q.o;v[i*4+1]=q.o+q.u;v[i*4+2]=q.o+q.u+q.v;v[i*4+3]=q.o+q.v; for(int k=0;k<4;k++)f[i*4+k]=i*4+k;} rtcSetGeometryMask(g,M_ROOM); rtcCommitGeometry(g); return g;}
  // 静态网格合成一个几何体, 记每个三角属于谁
  std::vector<int> triOwner,ownTri0;
  RTCGeometry 静态网格几何(){size_t nv=0,nf=0; for(auto&s:sm){nv+=s.m.v.size();nf+=s.m.f.size()/3;} if(!nf)return 0; RTCGeometry g=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_TRIANGLE); V3*v=(V3*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,12,nv+1); u32*f=(u32*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,12,nf); size_t a=0,b=0; for(size_t k=0;k<sm.size();k++){auto&s=sm[k]; ownTri0.push_back(b); for(size_t i=0;i<s.m.v.size();i++)v[a+i]=s.m.v[i]; for(size_t i=0;i<s.m.f.size();i++)f[b*3+i]=s.m.f[i]+a; for(size_t i=0;i<s.m.f.size()/3;i++)triOwner.push_back(k); a+=s.m.v.size(); b+=s.m.f.size()/3;} rtcSetGeometryMask(g,M_ROOM); rtcCommitGeometry(g); return g;}
};
static Mesh 单位球(int nu=48,int nv=24){Mesh m; for(int j=0;j<=nv;j++)for(int i=0;i<=nu;i++){float t=PI*j/nv,p=2*PI*i/nu; m.v.push_back(V3(sinf(t)*cosf(p),sinf(t)*sinf(p),cosf(t)));} for(int j=0;j<nv;j++)for(int i=0;i<nu;i++){u32 a=j*(nu+1)+i; u32 q[6]={a,a+nu+1,a+1,a+1,a+nu+1,a+nu+2}; for(u32 x:q)m.f.push_back(x);} m.n=m.v; return m;}
static inline bool 遮(RTCScene s,V3 p,V3 d,float tf,int mask){RTCRay r; r.org_x=p.x;r.org_y=p.y;r.org_z=p.z;r.dir_x=d.x;r.dir_y=d.y;r.dir_z=d.z;r.tnear=1e-4f;r.tfar=tf;r.time=.5f;r.mask=mask;r.id=0;r.flags=0; rtcOccluded1(s,&r); return r.tfar<0;}
static inline void 射线(RTCRayHit&h,V3 p,V3 d,float tn,float tf,int mask,float time=.5f){h.ray.org_x=p.x;h.ray.org_y=p.y;h.ray.org_z=p.z;h.ray.dir_x=d.x;h.ray.dir_y=d.y;h.ray.dir_z=d.z;h.ray.tnear=tn;h.ray.tfar=tf;h.ray.time=time;h.ray.mask=mask;h.ray.id=0;h.ray.flags=0;h.hit.geomID=RTC_INVALID_GEOMETRY_ID;h.hit.instID[0]=RTC_INVALID_GEOMETRY_ID;}
// 单个发光体第 k 格对点(p,n)的照度(辐射=1), S*S 分层
static float 直射(const Emit&e,int k,V3 p,V3 n,RTCScene s,int mask,int S,V2 rot){float sum=0; if(e.kind){V3 w=e.o-p; float d=len(w); if(d<=e.r)return 0; w=w/d; float ct=sqrtf(std::max(0.f,1-e.r*e.r/(d*d))); V3 t,b; basis(w,t,b); int N=S*S; for(int i=0;i<N;i++){float x=(i+.5f)/N; float y=h01(rev(i)); y+=rot.y; y-=floorf(y); float c=1-x*(1-ct),sn=sqrtf(std::max(0.f,1-c*c)); V3 q=w*c+t*(sn*cosf(2*PI*y))+b*(sn*sinf(2*PI*y)); float cs=dot(q,n); if(cs<=0)continue; if(!遮(s,p,q,d-e.r*1.01f,mask))sum+=cs;} return sum/N*2*PI*(1-ct);}
  int gx=k%e.nx,gy=k/e.nx; V3 u=e.u/e.nx,v=e.v/e.ny,o=e.o+u*gx+v*gy; float A=len(cross(u,v)); for(int j=0;j<S;j++)for(int i=0;i<S;i++){float a=(i+rot.x)/S,b=(j+rot.y)/S; V3 w=o+u*a+v*b-p; float d2=dot(w,w); float d=sqrtf(d2); if(d<1e-5f)continue; w=w/d; float c=dot(w,n),cl=-dot(w,e.n); if(e.two)cl=fabsf(cl); if(c<=0||cl<=0)continue; if(!遮(s,p,w,d*.999f-1e-4f,mask))sum+=c*cl/std::max(d2,A/(S*S)*.3f);} return sum*A/(S*S);}
// ---- 烘焙 ----
static void 烘焙(Scene&S,const std::string&out,int NR,int 反弹){double t0=现在(); RTCScene s=rtcNewScene(S.dev); rtcAttachGeometryByID(s,S.面片几何(),G_QUAD); if(auto g=S.静态网格几何())rtcAttachGeometryByID(s,g,G_SMESH); rtcSetSceneBuildQuality(s,RTC_BUILD_QUALITY_HIGH); rtcCommitScene(s);
  int G=S.nG; size_t G3=(size_t)G*3; std::vector<f16> D(G3*S.nP,(f16)0); fprintf(stderr,"光照点 %d, 分组 %d, %.0f MB\n",S.nP,G,D.size()*2/1e6);
  #pragma omp parallel for schedule(dynamic,64)
  for(int i=0;i<S.nP;i++){V3 n=S.pN[i],p=S.pP[i]+n*2e-4f; f16*d=&D[i*G3]; V2 rot{h01(hash2(i,11)),h01(hash2(i,12))}; for(auto&e:S.em)for(int k=0;k<e.nx*e.ny;k++){float x=直射(e,k,p,n,s,M_ROOM,e.kind?8:(e.nx>1?3:8),rot); int g=e.g0+k; d[g*3]=d[g*3+1]=d[g*3+2]=x;}
    for(int k=0;k<S.vx*S.vy*S.vz;k++){float a=0; for(int q=0;q<8;q++){V2 r=sob2(q,hash2(i,k)); V3 w=S.cellc(k,V3(r.x,r.y,(q+.5f)/8))-p; float d2=dot(w,w),l=sqrtf(d2); w=w/l; float c=dot(w,n); if(c<=0)continue; if(!遮(s,p,w,l,M_ROOM))a+=c/std::max(d2,.02f);} int g=S.gV+k; d[g*3]=d[g*3+1]=d[g*3+2]=a/8;}}
  fprintf(stderr,"直射 %.1f 秒\n",现在()-t0); std::vector<f16> P=D,Q(D.size());
  for(int b=0;b<反弹;b++){
    #pragma omp parallel
    {std::vector<float> ac(G3);
    #pragma omp for schedule(dynamic,64)
    for(int i=0;i<S.nP;i++){V3 n=S.pN[i],p=S.pP[i]+n*2e-4f,t,bb; basis(n,t,bb); std::fill(ac.begin(),ac.end(),0.f); for(int r=0;r<NR;r++){V2 u=sob2(r,hash2(i,77+b)); V2 q=disc(u); float z=sqrtf(std::max(0.f,1-q.x*q.x-q.y*q.y)); V3 w=t*q.x+bb*q.y+n*z; RTCRayHit h; 射线(h,p,w,1e-4f,1e9f,M_ROOM); rtcIntersect1(s,&h); if(h.hit.geomID==RTC_INVALID_GEOMETRY_ID)continue; V3 ng(h.hit.Ng_x,h.hit.Ng_y,h.hit.Ng_z); if(dot(ng,w)>0)continue; int pt; if(h.hit.geomID==G_QUAD){Quad&z=S.quads[h.hit.primID]; int x=std::min(z.lw-1,(int)(h.hit.u*z.lw)),y=std::min(z.lh-1,(int)(h.hit.v*z.lh)); pt=z.off+y*z.lw+x; if(z.surf>=0){auto&f=S.fs[z.surf]; int g=f.g0+std::min(f.gy-1,(int)(h.hit.v*f.gy))*f.gx+std::min(f.gx-1,(int)(h.hit.u*f.gx)); for(int c=0;c<3;c++)ac[g*3+c]+=PI/NR;}} else{int o=S.triOwner[h.hit.primID]; auto&m=S.sm[o]; float a=1-h.hit.u-h.hit.v; pt=m.off+m.m.f[(h.hit.primID-S.ownTri0[o])*3+(a>=h.hit.u&&a>=h.hit.v?0:h.hit.u>=h.hit.v?1:2)];}
          V3 al=S.mats[S.pM[pt]].col/(float)NR; const f16*e=&P[pt*G3]; __m512 A0=_mm512_setr_ps(al.x,al.y,al.z,al.x,al.y,al.z,al.x,al.y,al.z,al.x,al.y,al.z,al.x,al.y,al.z,al.x),A1=_mm512_setr_ps(al.y,al.z,al.x,al.y,al.z,al.x,al.y,al.z,al.x,al.y,al.z,al.x,al.y,al.z,al.x,al.y),A2=_mm512_setr_ps(al.z,al.x,al.y,al.z,al.x,al.y,al.z,al.x,al.y,al.z,al.x,al.y,al.z,al.x,al.y,al.z); size_t g=0; for(;g+48<=G3;g+=48){float*a=&ac[g]; _mm512_storeu_ps(a,_mm512_fmadd_ps(A0,_mm512_cvtph_ps(_mm256_loadu_si256((__m256i*)(e+g))),_mm512_loadu_ps(a))); _mm512_storeu_ps(a+16,_mm512_fmadd_ps(A1,_mm512_cvtph_ps(_mm256_loadu_si256((__m256i*)(e+g+16))),_mm512_loadu_ps(a+16))); _mm512_storeu_ps(a+32,_mm512_fmadd_ps(A2,_mm512_cvtph_ps(_mm256_loadu_si256((__m256i*)(e+g+32))),_mm512_loadu_ps(a+32)));} for(;g<G3;g++)ac[g]+=al[g%3]*(float)e[g];}
      f16*o=&Q[i*G3]; const f16*d=&D[i*G3]; for(size_t g=0;g<G3;g++)o[g]=(f16)(ac[g]+(float)d[g]);}}
    P.swap(Q); fprintf(stderr,"第 %d 次反弹 %.1f 秒\n",b+1,现在()-t0);}
  FILE*f=fopen(out.c_str(),"wb"); if(!f)错("写不了 "+out); int hd[4]={0x4c4d4731,S.nP,S.nG,0}; fwrite(hd,4,4,f); fwrite(P.data(),2,P.size(),f); fclose(f); fprintf(stderr,"写好 %s\n",out.c_str()); rtcReleaseScene(s);}
static void 读光照(Scene&S,const std::string&p){FILE*f=fopen(p.c_str(),"rb"); if(!f)错("没有光照文件, 先烘: "+p); int hd[4]; if(fread(hd,4,4,f)!=4||hd[1]!=S.nP||hd[2]!=S.nG)错("光照文件和场景对不上, 重新烘"); S.E.resize((size_t)S.nP*S.nG*3); if(fread(S.E.data(),2,S.E.size(),f)!=S.E.size())错("光照文件不完整"); fclose(f);}
