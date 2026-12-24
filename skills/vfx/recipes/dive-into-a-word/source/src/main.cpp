// 主程序。搭场景(实例阵列) -> ISPC 追踪 -> OIDN 降噪 -> 后期 -> PNG
#include <embree4/rtcore.h>
#include <OpenImageDenoise/oidn.hpp>
#include <png.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <vector>
#include <string>
#include <map>
#include <thread>
#include <atomic>
#include <chrono>
#include <functional>
#include <algorithm>
#include "rt_ispc.h"
using namespace std;using ispc::Inst;using ispc::ScenePar;using ispc::Ctx;
enum{BOX=0,CYL=1,LAMP=2,DIG=3,SCR=14,NMESH=15};
enum{M_METAL=0,M_BLACK,M_LAMP,M_DIGIT,M_WIRE,M_PORTAL,M_GLOW,M_FLOOR,M_SCREEN};
static map<string,float> KV;static float P(const char*k,float d){auto i=KV.find(k);return i==KV.end()?d:i->second;}
static double now(){return chrono::duration<double>(chrono::steady_clock::now().time_since_epoch()).count();}
struct V3{float x,y,z;V3(float a=0,float b=0,float c=0):x(a),y(b),z(c){}V3 operator+(V3 b)const{return{x+b.x,y+b.y,z+b.z};}V3 operator-(V3 b)const{return{x-b.x,y-b.y,z-b.z};}V3 operator*(float s)const{return{x*s,y*s,z*s};}V3 operator*(V3 b)const{return{x*b.x,y*b.y,z*b.z};}};
static float dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}static V3 cross(V3 a,V3 b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}static V3 norm(V3 a){return a*(1/sqrtf(max(1e-20f,dot(a,a))));}
static void put(float*d,V3 a){d[0]=a.x;d[1]=a.y;d[2]=a.z;}
static uint32_t hs(uint32_t x){x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;x^=x>>16;return x;}
struct Rnd{uint32_t s;Rnd(uint32_t a):s(hs(a*2654435761u+17)){}float operator()(){s=s*1664525u+1013904223u;return (hs(s)>>8)/16777216.f;}float r(float a,float b){return a+(b-a)*(*this)();}};
static float h2(int x,int y,int k=0){return (hs(x*73856093u^y*19349663u^k*83492791u)>>8)/16777216.f;}
static float sst(float a,float b,float x){float t=min(1.f,max(0.f,(x-a)/(b-a)));return t*t*(3-2*t);}
static int NT=4;
static void par(int n,const function<void(int)>&f){atomic<int>k{0};vector<thread>t;for(int i=0;i<NT;i++)t.emplace_back([&]{int j;while((j=k++)<n)f(j);});for(auto&x:t)x.join();}
struct Mesh{vector<float>P,N;int n;};static vector<Mesh>meshes;static vector<float>triN;static vector<int>meshOff;static vector<unsigned char>glyph;
static RTCDevice dev;static RTCScene mscene[NMESH];
static const float ID9[9]={1,0,0,0,1,0,0,0,1};
struct SB{
  vector<Inst>v[NMESH];vector<Inst>flat;vector<int>base,mesh;vector<float>xf;RTCScene sc=nullptr;int baked=0;
  Inst&add(int m,V3 c,V3 h,V3 col,int mat,float rough,float emis=0,float seed=0,float par=0,float ex=0.18f,const float*R=ID9){Inst i;memset(&i,0,sizeof i);memcpy(i.r,R,36);put(i.p,c);put(i.h,h);put(i.col,col);i.emis=emis;i.rough=rough;i.seed=seed;i.par=par;i.mat=mat;i.ex=ex;v[m].push_back(i);return v[m].back();}
  size_t commit(){
    size_t n=0;for(auto&a:v)n+=a.size();flat.reserve(n);xf.resize(n*12);sc=rtcNewScene(dev);rtcSetSceneBuildQuality(sc,RTC_BUILD_QUALITY_MEDIUM);
    size_t k=0;for(int m=0;m<NMESH;m++)if(v[m].size()&&m==0){ // 方块直接烘成四边形, 省掉实例变换
      baked=k;size_t nb=v[0].size();for(auto&i:v[0]){flat.push_back(i);k++;}
      RTCGeometry g=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_QUAD);float*V=(float*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,12,nb*8);unsigned*X=(unsigned*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT4,16,nb*6);
      const int chunk=4096;par((nb+chunk-1)/chunk,[&](int ch){for(size_t j=(size_t)ch*chunk;j<min(nb,(size_t)(ch+1)*chunk);j++){auto&i=v[0][j];for(int q=0;q<8;q++){float s[3]={q&1?i.h[0]:-i.h[0],q&2?i.h[1]:-i.h[1],q&4?i.h[2]:-i.h[2]};for(int r=0;r<3;r++)V[(j*8+q)*3+r]=i.p[r]+i.r[r]*s[0]+i.r[3+r]*s[1]+i.r[6+r]*s[2];}
        static const int F[6][4]={{1,3,7,5},{0,4,6,2},{2,6,7,3},{0,1,5,4},{4,5,7,6},{0,2,3,1}};for(int f=0;f<6;f++)for(int c=0;c<4;c++)X[(j*6+f)*4+c]=j*8+F[f][c];}});
      rtcCommitGeometry(g);rtcAttachGeometryByID(sc,g,1000);rtcReleaseGeometry(g);vector<Inst>().swap(v[m]);
    }else if(v[m].size()){
      base.push_back(k);mesh.push_back(m);size_t k0=k;
      for(auto&i:v[m]){float*x=&xf[k*12];for(int c=0;c<3;c++)for(int r=0;r<3;r++)x[c*3+r]=i.r[c*3+r]*i.h[c];x[9]=i.p[0];x[10]=i.p[1];x[11]=i.p[2];flat.push_back(i);k++;}
      RTCGeometry g=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_INSTANCE_ARRAY);rtcSetGeometryInstancedScene(g,mscene[m]);
      rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_TRANSFORM,0,RTC_FORMAT_FLOAT3X4_COLUMN_MAJOR,xf.data(),k0*48,48,v[m].size());
      rtcSetGeometryMask(g,m==13?2:m==SCR?4:1);rtcCommitGeometry(g);rtcAttachGeometryByID(sc,g,base.size()-1);rtcReleaseGeometry(g);vector<Inst>().swap(v[m]);}
    rtcCommitScene(sc);return n;}
};
static void loadMeshes(const char*f){
  FILE*fp=fopen(f,"rb");int n;if(!fp||fread(&n,4,1,fp)!=1){puts("mesh?");exit(1);}
  meshes.resize(n+1);meshes[0].n=12;
  { // 方块
    static const float c[6][4][3]={{{1,-1,-1},{1,1,-1},{1,1,1},{1,-1,1}},{{-1,-1,-1},{-1,-1,1},{-1,1,1},{-1,1,-1}},{{-1,1,-1},{-1,1,1},{1,1,1},{1,1,-1}},{{-1,-1,-1},{1,-1,-1},{1,-1,1},{-1,-1,1}},{{-1,-1,1},{1,-1,1},{1,1,1},{-1,1,1}},{{-1,-1,-1},{-1,1,-1},{1,1,-1},{1,-1,-1}}};
    for(int f=0;f<6;f++){int t[6]={0,1,2,0,2,3};for(int q:t)for(int a=0;a<3;a++)meshes[0].P.push_back(c[f][q][a]);}meshes[0].N=meshes[0].P;}
  for(int i=1;i<=n;i++){int t;if(fread(&t,4,1,fp)!=1)exit(1);meshes[i].n=t;meshes[i].P.resize(t*9);meshes[i].N.resize(t*9);if(!fread(meshes[i].P.data(),36,t,fp)||!fread(meshes[i].N.data(),36,t,fp))exit(1);}
  fclose(fp);
  { // 单位球, 经纬 40x20, 平滑法线: 追加在最后, 网格号 SPH=13
    Mesh m;auto sp=[&](int i,int j){float a=i*6.2831853f/40,b=j*3.14159265f/20;float q[3]={sinf(b)*cosf(a),sinf(b)*sinf(a),cosf(b)};for(float c:q)m.P.push_back(c);};
    for(int j=0;j<20;j++)for(int i=0;i<40;i++){if(j<19){sp(i,j);sp(i,j+1);sp(i+1,j+1);}if(j>0){sp(i,j);sp(i+1,j+1);sp(i+1,j);}}
    m.N=m.P;m.n=m.P.size()/9;meshes.push_back(m);n++;meshes.push_back(Mesh(meshes[BOX]));n++;} // SCR=14：不挡灯光的屏幕板
  int o=0;for(int i=0;i<=n;i++){meshOff.push_back(o);o+=meshes[i].n;triN.insert(triN.end(),meshes[i].N.begin(),meshes[i].N.end());
    RTCScene s=rtcNewScene(dev);rtcSetSceneBuildQuality(s,RTC_BUILD_QUALITY_HIGH);RTCGeometry g=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_TRIANGLE);
    float*v=(float*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,12,meshes[i].n*3);memcpy(v,meshes[i].P.data(),meshes[i].n*36);
    unsigned*x=(unsigned*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,12,meshes[i].n);for(int k=0;k<meshes[i].n*3;k++)x[k]=k;
    rtcCommitGeometry(g);rtcAttachGeometry(s,g);rtcReleaseGeometry(g);rtcCommitScene(s);mscene[i]=s;}
  glyph.resize(320*180);fp=fopen("data/glyph.bin","rb");if(!fread(glyph.data(),1,57600,fp))exit(1);fclose(fp);
}
static vector<float>glowTex,uiTex;
static void mkGlow(){glowTex.assign(57600,0);vector<float>a(57600),b(57600);for(int i=0;i<57600;i++)a[i]=powf(glyph[i]/255.f,2.f);float sg=P("gsig",1.6f);int r=ceilf(sg*3);
  for(int y=0;y<180;y++)for(int x=0;x<320;x++){float s=0,w=0;for(int k=-r;k<=r;k++){int q=min(319,max(0,x+k));float e=expf(-k*k/(2*sg*sg));s+=e*a[y*320+q];w+=e;}b[y*320+x]=s/w;}
  for(int y=0;y<180;y++)for(int x=0;x<320;x++){float s=0,w=0;for(int k=-r;k<=r;k++){int q=min(179,max(0,y+k));float e=expf(-k*k/(2*sg*sg));s+=e*b[q*320+x];w+=e;}glowTex[y*320+x]=s/w;}}
static void loadUI(){uiTex.resize(2560*1440);vector<unsigned char>u(uiTex.size());FILE*fp=fopen("data/ui.bin","rb");if(!fread(u.data(),1,u.size(),fp))exit(1);fclose(fp);for(size_t i=0;i<u.size();i++)uiTex[i]=powf(u[i]/255.f,2.2f);}
static int G(int x,int y){return x<0||y<0||x>=320||y>=180?0:glyph[y*320+x];}
static void soft(ScenePar&s,V3 d,V3 up,float hx,float hy,float sf,V3 col){auto&b=s.softs[s.nsoft++];d=norm(d);V3 ux=norm(cross(up,d)),uy=cross(d,ux);put(b.d,d);put(b.ux,ux);put(b.uy,uy);b.hx=hx;b.hy=hy;b.soft=sf;put(b.col,col);}
static const V3 COPPER(0.955f,0.60f,0.46f),GOLD(1.0f,0.74f,0.36f),SILVER(0.86f,0.87f,0.89f),AMBER(0.98f,0.62f,0.34f);
static V3 pt(const ispc::Portal&p,V3 a){return{p.M[0]*a.x+p.M[1]*a.y+p.M[2]*a.z+p.T[0],p.M[3]*a.x+p.M[4]*a.y+p.M[5]*a.z+p.T[1],p.M[6]*a.x+p.M[7]*a.y+p.M[8]*a.z+p.T[2]};}
static V3 pv(const ispc::Portal&p,V3 a){return V3{p.M[0]*a.x+p.M[1]*a.y+p.M[2]*a.z,p.M[3]*a.x+p.M[4]*a.y+p.M[5]*a.z,p.M[6]*a.x+p.M[7]*a.y+p.M[8]*a.z}*(1/p.s);}
static V3 pinv(const ispc::Portal&p,V3 b){V3 a=b-V3(p.T[0],p.T[1],p.T[2]);float k=1/(p.s*p.s);return{(p.M[0]*a.x+p.M[3]*a.y+p.M[6]*a.z)*k,(p.M[1]*a.x+p.M[4]*a.y+p.M[7]*a.z)*k,(p.M[2]*a.x+p.M[5]*a.y+p.M[8]*a.z)*k};}
#include "scenes.h"

struct Post{int W,H;};
static void savePNG(const char*f,const unsigned char*d,int W,int H){FILE*fp=fopen(f,"wb");png_structp p=png_create_write_struct(PNG_LIBPNG_VER_STRING,0,0,0);png_infop i=png_create_info_struct(p);png_init_io(p,fp);png_set_compression_level(p,3);png_set_IHDR(p,i,W,H,8,PNG_COLOR_TYPE_RGB,PNG_INTERLACE_NONE,PNG_COMPRESSION_TYPE_DEFAULT,PNG_FILTER_TYPE_DEFAULT);png_set_filter(p,0,PNG_FILTER_SUB);png_write_info(p,i);vector<png_bytep>r(H);for(int y=0;y<H;y++)r[y]=(png_bytep)d+y*W*3;png_write_image(p,r.data());png_write_end(p,0);png_destroy_write_struct(&p,&i);fclose(fp);}
struct Img{int w,h;vector<float>d;Img(int a=0,int b=0):w(a),h(b),d((size_t)a*b*3){}};
static Img down(const Img&a){Img b((a.w+1)/2,(a.h+1)/2);par(b.h,[&](int y){for(int x=0;x<b.w;x++){float s[3]={0,0,0};
    static const float k[4]={1,3,3,1};for(int j=0;j<4;j++){int yy=min(a.h-1,max(0,y*2+j-1));for(int i=0;i<4;i++){int xx=min(a.w-1,max(0,x*2+i-1));float w=k[i]*k[j]/64;const float*q=&a.d[(yy*a.w+xx)*3];s[0]+=w*q[0];s[1]+=w*q[1];s[2]+=w*q[2];}}
    memcpy(&b.d[(y*b.w+x)*3],s,12);}});return b;}
static void upadd(const Img&a,Img&b,float wa,float wb){par(b.h,[&](int y){float fy=(y+0.5f)*a.h/b.h-0.5f;int y0=floorf(fy);float v=fy-y0;int y1=min(a.h-1,y0+1);y0=max(0,y0);for(int x=0;x<b.w;x++){float fx=(x+0.5f)*a.w/b.w-0.5f;int x0=floorf(fx);float u=fx-x0;int x1=min(a.w-1,x0+1);x0=max(0,x0);
    const float*p=&a.d[(y0*a.w+x0)*3],*q=&a.d[(y0*a.w+x1)*3],*r=&a.d[(y1*a.w+x0)*3],*s=&a.d[(y1*a.w+x1)*3];float*o=&b.d[(y*b.w+x)*3];for(int c=0;c<3;c++)o[c]=o[c]*wb+wa*((p[c]*(1-u)+q[c]*u)*(1-v)+(r[c]*(1-u)+s[c]*u)*v);}});}

int main(int ac,char**av){
  string shot=ac>1?av[1]:"pixel",out=ac>2?av[2]:"out/t.png";for(int i=3;i<ac;i++){string s=av[i];auto e=s.find('=');if(e!=string::npos)KV[s.substr(0,e)]=atof(s.c_str()+e+1);}
  int W=P("W",960),H=P("H",540),spp=P("spp",8),f0=P("f",0),nf=P("n",1),fs=P("fstep",1);NT=P("nt",4);
  double t0=now();
  char cfg[64];snprintf(cfg,64,"threads=%d,set_affinity=0",NT);dev=rtcNewDevice(cfg);printf("raymask %d\n",(int)rtcGetDeviceProperty(dev,RTC_DEVICE_PROPERTY_RAY_MASK_SUPPORTED));loadMeshes("data/mesh.bin");mkGlow();loadUI();
  static Ctx C;memset(&C,0,sizeof C);C.triN=triN.data();C.meshOff=meshOff.data();
  static SB sb[4];Shot sh;buildShot(shot,sb,C,sh);
  for(int i=0;i<(shot=="film"?0:C.nsc);i++){size_t n=sb[i].commit();C.sc[i].scene=(decltype(C.sc[i].scene))sb[i].sc;C.sc[i].inst=sb[i].flat.data();C.sc[i].base=sb[i].base.data();C.sc[i].mesh=sb[i].mesh.data();C.sc[i].baked=sb[i].baked;C.sc[i].glow=glowTex.data();printf("scene %d: %zu instances\n",i,n);}
  if(sh.dustLit){auto&S=C.sc[sh.litScene];for(auto&d:sh.dust){if(d.sc!=sh.litScene)continue;RTCRay r;memset(&r,0,sizeof r);r.org_x=d.p.x;r.org_y=d.p.y;r.org_z=d.p.z;r.dir_x=S.sunD[0];r.dir_y=S.sunD[1];r.dir_z=S.sunD[2];r.tfar=1e5f;r.mask=-1;rtcOccluded1(sb[sh.litScene].sc,&r);d.c=r.tfar<0?d.c*sh.dustShade:d.c*sh.dustSun;}}
  double t1=now();printf("setup %.2fs\n",t1-t0);
  Img rgb(W,H),alb(W,H),nor(W,H),dn(W,H);vector<float>dep(W*H),sid(W*H);vector<unsigned char>o8(W*H*3);
  C.W=W;C.H=H;C.spp=spp;C.depth=P("depth",3);C.rgb=rgb.d.data();C.alb=alb.d.data();C.nor=nor.d.data();C.dep=dep.data();C.sid=sid.data();C.clampI=P("clamp",12);
  oidn::DeviceRef od=oidn::newDevice(oidn::DeviceType::CPU);od.set("numThreads",NT);od.set("setAffinity",false);od.commit();
  oidn::FilterRef flt=od.newFilter("RT");flt.setImage("color",rgb.d.data(),oidn::Format::Float3,W,H);flt.setImage("albedo",alb.d.data(),oidn::Format::Float3,W,H);flt.setImage("normal",nor.d.data(),oidn::Format::Float3,W,H);flt.setImage("output",dn.d.data(),oidn::Format::Float3,W,H);flt.set("hdr",true);flt.set("quality",P("oidnq",0)>0?oidn::Quality::High:oidn::Quality::Balanced);flt.commit();
  for(int fi=0;fi<nf;fi++){
    int fr=f0+fi*fs;double a=now();{char g[512];snprintf(g,512,out.c_str(),fr);if(P("skip",0)>0){FILE*q=fopen(g,"rb");if(q){fclose(q);continue;}}}
    sh.frame(fr,C);C.frame=fr+(int)P("seed",0);C.tany=tanf(sh.fov*0.5f*M_PI/180);C.tanx=C.tany*W/H;C.lens=sh.lens;C.focus=sh.focus;
    const int TS=32;int tx=(W+TS-1)/TS,ty=(H+TS-1)/TS;
    par(tx*ty,[&](int i){int x=i%tx*TS,y=i/tx*TS;ispc::renderTile(&C,x,y,min(W,x+TS),min(H,y+TS));});
    double b=now();
    if(P("dn",1)>0){flt.execute();const char*e;if(od.getError(e)!=oidn::Error::None)puts(e);}else dn.d=rgb.d;
    double c=now();
    sprites(sh,C,dn.d,dep,sid,W,H);
    // ---- 辉光金字塔
    {vector<Img>py;py.push_back(down(dn));int L=max(4,(int)(log2f(H)-2));for(int i=1;i<L;i++)py.push_back(down(py.back()));
      // 变形镜头横向拉丝: 四分之一分辨率, 只取很亮的
      Img st=py[1];float th=sh.stTh;par(st.h,[&](int y){float*q=&st.d[y*st.w*3];for(int x=0;x<st.w;x++){float m=max(q[x*3],max(q[x*3+1],q[x*3+2]));float k=max(0.f,m-th)/(m+1e-6f);for(int c=0;c<3;c++)q[x*3+c]=min(q[x*3+c]*k,40.f);}
        for(int c=0;c<3;c++){float dc=expf(-1.f/(st.w*0.055f)),g=(1-dc)*0.5f;vector<float>l(st.w);float s=0;for(int x=0;x<st.w;x++){s=s*dc+q[x*3+c];l[x]=s;}s=0;for(int x=st.w-1;x>=0;x--){s=s*dc+q[x*3+c];l[x]+=s;}for(int x=0;x<st.w;x++)q[x*3+c]=l[x]*g;}});
      float bs=sh.bspread;for(int i=L-1;i>0;i--)upadd(py[i],py[i-1],bs,1-bs);
      V3 sc=sh.stCol*sh.streak;for(size_t i=0;i<st.d.size();i+=3){float l=(st.d[i]+st.d[i+1]+st.d[i+2])/3;st.d[i]=sc.x*(l*0.6f+st.d[i]*0.4f);st.d[i+1]=sc.y*(l*0.6f+st.d[i+1]*0.4f);st.d[i+2]=sc.z*(l*0.6f+st.d[i+2]*0.4f);}
      upadd(py[0],dn,sh.bloom,1-sh.bloom);upadd(st,dn,1,1);
      // 镜头鬼影: 过中心翻转的淡淡色斑
      if(sh.ghost>0&&L>4){const Img&g=py[3];float gs[3]={-0.55f,-1.25f,0.42f};V3 gc[3]={{0.5f,0.8f,1.f},{1.f,0.6f,0.35f},{0.4f,1.f,0.7f}};
        par(H,[&](int y){for(int x=0;x<W;x++){float u=(x+0.5f)/W-0.5f,v=(y+0.5f)/H-0.5f;float*o=&dn.d[(y*W+x)*3];for(int k=0;k<3;k++){float a=u/gs[k]+0.5f,b=v/gs[k]+0.5f;if(a<=0||b<=0||a>=1||b>=1)continue;float fx=max(0.f,a*g.w-0.5f),fy=max(0.f,b*g.h-0.5f);int ix=min(g.w-2,(int)fx),iy=min(g.h-2,(int)fy);fx-=ix;fy-=iy;float e=min(1.f,4*min(min(a,1-a),min(b,1-b)))*sh.ghost;const float*q=&g.d[(iy*g.w+ix)*3],*r=q+g.w*3;float cc[3]={gc[k].x,gc[k].y,gc[k].z};for(int c=0;c<3;c++)o[c]+=e*cc[c]*((q[c]*(1-fx)+q[c+3]*fx)*(1-fy)+(r[c]*(1-fx)+r[c+3]*fx)*fy);}}});}
    }
    ispc::Grade g;memset(&g,0,sizeof g);g.expo=sh.expo;g.pure=sh.pure;g.contrast=sh.contrast;g.satu=sh.satu;g.vig=sh.vig;g.ca=sh.ca;g.grain=sh.grain;put(g.lift,sh.lift);put(g.gain,sh.gain);g.seed=fr;
    par(H,[&](int y){ispc::tonemapRow(dn.d.data(),o8.data(),W,H,y,g);});
    double d=now();
    char fn[512];snprintf(fn,512,out.c_str(),fr);{string tmp=string(fn)+".tmp";savePNG(tmp.c_str(),o8.data(),W,H);rename(tmp.c_str(),fn);}double e=now();
    if(P("raw",0)>0){string r=string(fn)+".raw";FILE*fp=fopen(r.c_str(),"wb");fwrite(rgb.d.data(),4,rgb.d.size(),fp);fclose(fp);}
    printf("%s trace %.2f denoise %.2f post %.2f png %.2f total %.2f  (%.1f Mpaths/s)\n",fn,b-a,c-b,d-c,e-d,e-a,W*(double)H*spp/(b-a)/1e6);fflush(stdout);
  }
  _Exit(0);
}
