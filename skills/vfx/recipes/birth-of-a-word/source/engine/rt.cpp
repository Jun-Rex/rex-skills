// 光线追踪器的外壳：建网格、蒙皮、摆实例、分块渲染、降噪。给 Python 用 ctypes 调。
#define RTC_GEOMETRY_INSTANCE_ARRAY
#include <embree4/rtcore.h>
#include <OpenImageDenoise/oidn.h>
#include <tbb/parallel_for.h>
#include <tbb/blocked_range2d.h>
#include <tbb/global_control.h>
#include <vector>
#include <cmath>
#include <cstring>
#include <cstdint>
#include <cstdio>
#include <memory>
#include "rt_ispc.h"
using ispc::Mesh; using ispc::Light; using ispc::Tex; using ispc::Scene; using ispc::rt_tile;
static const int OBJF=72;
static RTCDevice dev; static OIDNDevice odev; static OIDNFilter flt; static int fw=0,fh=0;
struct M { std::vector<float>P,N,R; std::vector<int>T; std::vector<uint8_t>part; RTCScene sc=nullptr; RTCGeometry g=nullptr; bool dyn=false; int proto=-1; };
struct Proto { std::vector<float>P,N,R; std::vector<int>T; std::vector<uint8_t>part; std::vector<float>W; int nb; };
static std::vector<std::unique_ptr<M>> ms; static std::vector<std::unique_ptr<Proto>> ps; static std::vector<Mesh> view;
static std::vector<Tex> tex; static std::vector<std::vector<float>> texd;
static Scene S; static RTCScene top=nullptr; static std::vector<float> xf; static std::vector<RTCScene> scs; static std::vector<Light> lights;
static std::unique_ptr<tbb::global_control> gc;
extern "C" {
int rt_init(int threads){ if(dev) return 0; if(threads>0) gc.reset(new tbb::global_control(tbb::global_control::max_allowed_parallelism,threads)); char b[64]; snprintf(b,64,"threads=%d",threads); dev=rtcNewDevice(threads>0?b:""); odev=oidnNewDevice(OIDN_DEVICE_TYPE_CPU); if(threads>0) oidnSetDeviceInt(odev,"numThreads",threads); oidnSetDeviceBool(odev,"setAffinity",false); oidnCommitDevice(odev); memset(&S,0,sizeof(S)); return 1; }
static void commitMesh(M&m,RTCBuildQuality q){ if(!m.sc){ m.sc=rtcNewScene(dev); rtcSetSceneFlags(m.sc,(m.dyn&&q==RTC_BUILD_QUALITY_LOW)?RTC_SCENE_FLAG_DYNAMIC:RTC_SCENE_FLAG_NONE); m.g=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_TRIANGLE); rtcSetSharedGeometryBuffer(m.g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,m.P.data(),0,12,m.P.size()/3-1); rtcSetSharedGeometryBuffer(m.g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,m.T.data(),0,12,m.T.size()/3); rtcAttachGeometry(m.sc,m.g);} else rtcUpdateGeometryBuffer(m.g,RTC_BUFFER_TYPE_VERTEX,0); rtcSetSceneBuildQuality(m.sc,q); rtcSetGeometryBuildQuality(m.g,q); rtcCommitGeometry(m.g); rtcCommitScene(m.sc); }
int rt_mesh(int nv,const float*P,const float*N,const float*R,int nt,const int*T,const uint8_t*part){ auto m=std::make_unique<M>(); m->P.assign(P,P+nv*3); m->P.insert(m->P.end(),{0,0,0}); m->N.assign(N,N+nv*3); m->R.assign(R,R+nv*3); m->T.assign(T,T+nt*3); m->part.assign(part,part+nt); commitMesh(*m,RTC_BUILD_QUALITY_MEDIUM); ms.push_back(std::move(m)); return (int)ms.size()-1; }
void rt_mesh_update(int id,const float*P,const float*N){ M&m=*ms[id]; m.dyn=true; memcpy(m.P.data(),P,(m.P.size()-3)*4); memcpy(m.N.data(),N,m.N.size()*4); commitMesh(m,RTC_BUILD_QUALITY_LOW); }
void rt_mesh_free(int id){ if(id<0||id>=(int)ms.size()||!ms[id])return; if(ms[id]->g)rtcReleaseGeometry(ms[id]->g); if(ms[id]->sc)rtcReleaseScene(ms[id]->sc); ms[id].reset(); if(id==(int)ms.size()-1) ms.pop_back(); }
// W: nv*nb 稠密权重
int rt_proto(int nv,const float*P,const float*N,const float*R,int nt,const int*T,const uint8_t*part,int nb,const float*W){ auto p=std::make_unique<Proto>(); p->P.assign(P,P+nv*3);p->N.assign(N,N+nv*3);p->R.assign(R,R+nv*3);p->T.assign(T,T+nt*3);p->part.assign(part,part+nt);p->nb=nb;p->W.assign(W,W+nv*nb); ps.push_back(std::move(p)); return ps.size()-1; }
// 建 n 个可蒙皮的网格，返回首个编号（连续）
int rt_skins_new(int proto,int n){ int f=ms.size(); for(int i=0;i<n;i++){auto m=std::make_unique<M>(); Proto&p=*ps[proto]; m->P.resize(p.P.size()+3); m->N.resize(p.N.size()); m->R=p.R; m->T=p.T; m->part=p.part; m->proto=proto; m->dyn=true; ms.push_back(std::move(m));} return f; }
// B: n*nb*12 骨骼矩阵（3x4 行优先）
void rt_skins(int first,int n,const float*B,int quality){ tbb::parallel_for(0,n,[&](int i){ M&m=*ms[first+i]; Proto&p=*ps[m.proto]; int nb=p.nb; const float*b=B+(size_t)i*nb*12; int nv=p.P.size()/3; for(int v=0;v<nv;v++){ float A[12]={0}; const float*w=&p.W[(size_t)v*nb]; for(int k=0;k<nb;k++) if(w[k]>0){ const float*q=b+k*12; for(int j=0;j<12;j++)A[j]+=w[k]*q[j]; } float x=p.P[v*3],y=p.P[v*3+1],z=p.P[v*3+2]; m.P[v*3]=A[0]*x+A[1]*y+A[2]*z+A[3]; m.P[v*3+1]=A[4]*x+A[5]*y+A[6]*z+A[7]; m.P[v*3+2]=A[8]*x+A[9]*y+A[10]*z+A[11];
      float nx=p.N[v*3],ny=p.N[v*3+1],nz=p.N[v*3+2]; // 法线用余子式
      float c0=A[5]*A[10]-A[6]*A[9],c1=A[6]*A[8]-A[4]*A[10],c2=A[4]*A[9]-A[5]*A[8],c3=A[2]*A[9]-A[1]*A[10],c4=A[0]*A[10]-A[2]*A[8],c5=A[1]*A[8]-A[0]*A[9],c6=A[1]*A[6]-A[2]*A[5],c7=A[2]*A[4]-A[0]*A[6],c8=A[0]*A[5]-A[1]*A[4];
      float X=c0*nx+c1*ny+c2*nz,Y=c3*nx+c4*ny+c5*nz,Z=c6*nx+c7*ny+c8*nz; float l=1/std::sqrt(X*X+Y*Y+Z*Z+1e-20f); m.N[v*3]=X*l;m.N[v*3+1]=Y*l;m.N[v*3+2]=Z*l; } commitMesh(m,(RTCBuildQuality)quality); }); }
// 直接取回蒙好皮的顶点，方便烘焙
void rt_mesh_get(int id,float*P,float*N){ M&m=*ms[id]; memcpy(P,m.P.data(),(m.P.size()-3)*4); memcpy(N,m.N.data(),m.N.size()*4); }
int rt_mesh_count(){ return ms.size(); }
void rt_mesh_trim(int n){ while((int)ms.size()>n){ int k=ms.size()-1; if(ms[k]){ if(ms[k]->g)rtcReleaseGeometry(ms[k]->g); if(ms[k]->sc)rtcReleaseScene(ms[k]->sc);} ms.pop_back(); } }   // 每帧画完把临时的皮扔掉
int rt_mesh_nv(int id){ return ms[id]->P.size()/3-1; }
void rt_glyph_lo(int n,int w,int h,uint8_t*d){ S.glo=d;S.gn=n;S.gw=w;S.gh=h; }
void rt_glyph_hi(int n,int w,int h,uint8_t*d,int*map){ S.ghi=d;S.hn=n;S.hw=w;S.hh=h;S.hmap=map; }
int rt_tex(int id,int w,int h,const float*d){ if(id<0){ id=tex.size(); tex.emplace_back(); texd.emplace_back(); } texd[id].assign(d,d+(size_t)w*h*3); tex[id].d=texd[id].data(); tex[id].w=w; tex[id].h=h; return id; }
void rt_objects(int n,float*obj){ if(top) rtcReleaseScene(top); top=rtcNewScene(dev); scs.clear(); std::vector<int> remap(ms.size(),-1); std::vector<uint32_t> idx(n); for(int i=0;i<n;i++){ int m=(int)obj[(size_t)i*OBJF+21]; if(remap[m]<0){ remap[m]=scs.size(); scs.push_back(ms[m]->sc);} idx[i]=remap[m]; }
  xf.resize((size_t)n*12); for(int i=0;i<n;i++) memcpy(&xf[(size_t)i*12],obj+(size_t)i*OBJF,48);
  RTCGeometry g=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_INSTANCE_ARRAY); rtcSetGeometryInstancedScenes(g,scs.data(),scs.size()); if(scs.size()>1){ uint32_t*q=(uint32_t*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT,4,n); memcpy(q,idx.data(),n*4);} rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_TRANSFORM,0,RTC_FORMAT_FLOAT3X4_ROW_MAJOR,xf.data(),0,48,n); rtcCommitGeometry(g); rtcAttachGeometry(top,g); rtcReleaseGeometry(g); rtcSetSceneBuildQuality(top,RTC_BUILD_QUALITY_MEDIUM); rtcCommitScene(top);
  view.resize(ms.size()); for(size_t i=0;i<ms.size();i++) if(ms[i]){ view[i].P=ms[i]->P.data();view[i].N=ms[i]->N.data();view[i].R=ms[i]->R.data();view[i].T=ms[i]->T.data();view[i].part=ms[i]->part.data(); }
  S.scene=(decltype(S.scene))top; S.mesh=view.data(); S.obj=obj; S.nobj=n; }
void rt_lights(int n,const float*d){ lights.resize(n); for(int i=0;i<n;i++) { memcpy(&lights[i],d+i*20,18*4); lights[i].disk=(int)d[i*20+18]; lights[i].reach=d[i*20+19]; } S.lights=lights.data(); S.nl=n; }
void rt_env(const float*d){ memcpy(S.skyT,d,9*4); S.amb=d[9]; memcpy(S.fogc,d+10,12); S.fogd=d[13]; S.volD=d[14]; S.clampv=d[15]; }
void rt_camera(const float*c0,const float*c1,float fx,float fy,float cx,float cy,float lens,float focus){ memcpy(S.cam0,c0,48);memcpy(S.cam1,c1,48);S.fx=fx;S.fy=fy;S.cx=cx;S.cy=cy;S.lens=lens;S.focus=focus; }
void rt_render(int w,int h,int spp,int seed,int gi,int refl,float*col,float*alb,float*nor,float*dep){ S.w=w;S.h=h;S.spp=spp;S.seed=seed;S.gi=gi;S.refl=refl;S.tex=tex.data();S.ntex=tex.size(); const int B=32; tbb::parallel_for(tbb::blocked_range2d<int>(0,(h+B-1)/B,1,0,(w+B-1)/B,1),[&](const tbb::blocked_range2d<int>&r){ for(int y=r.rows().begin();y<r.rows().end();y++)for(int x=r.cols().begin();x<r.cols().end();x++) rt_tile(&S,x*B,y*B,std::min(w,x*B+B),std::min(h,y*B+B),col,alb,nor,dep); }); }
int rt_denoise(int w,int h,float*col,float*alb,float*nor,float*out,int quality){ OIDNFilter f=oidnNewFilter(odev,"RT"); oidnSetSharedFilterImage(f,"color",col,OIDN_FORMAT_FLOAT3,w,h,0,0,0); oidnSetSharedFilterImage(f,"albedo",alb,OIDN_FORMAT_FLOAT3,w,h,0,0,0); oidnSetSharedFilterImage(f,"normal",nor,OIDN_FORMAT_FLOAT3,w,h,0,0,0); oidnSetSharedFilterImage(f,"output",out,OIDN_FORMAT_FLOAT3,w,h,0,0,0); oidnSetFilterBool(f,"hdr",true); oidnSetFilterInt(f,"quality",quality); oidnCommitFilter(f); oidnExecuteFilter(f); const char*e; int r=oidnGetDeviceError(odev,&e); if(r) fprintf(stderr,"oidn %s\n",e); oidnReleaseFilter(f); return r; }
const char* rt_error(){ static char b[32]; snprintf(b,32,"%d",(int)rtcGetDeviceError(dev)); return b; }
}
