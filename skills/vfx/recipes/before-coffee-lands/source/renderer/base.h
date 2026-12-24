// 数学、npy/ply/JSON 读写、采样序列、字形图集
#pragma once
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include <map>
#include <algorithm>
#include <stdexcept>
#include <immintrin.h>
typedef unsigned int u32; typedef _Float16 f16;
static const float PI=3.14159265358979f;
struct V3{float x,y,z; V3(){} V3(float a):x(a),y(a),z(a){} V3(float a,float b,float c):x(a),y(b),z(c){}
  float&operator[](int i){return (&x)[i];} float operator[](int i)const{return (&x)[i];}};
#define OP(o) static inline V3 operator o(V3 a,V3 b){return V3(a.x o b.x,a.y o b.y,a.z o b.z);} static inline V3 operator o(V3 a,float b){return V3(a.x o b,a.y o b,a.z o b);} static inline V3 operator o(float b,V3 a){return V3(b o a.x,b o a.y,b o a.z);}
OP(+) OP(-) OP(*) OP(/)
static inline V3 operator-(V3 a){return V3(-a.x,-a.y,-a.z);} static inline V3&operator+=(V3&a,V3 b){a=a+b;return a;} static inline V3&operator*=(V3&a,V3 b){a=a*b;return a;}
static inline float dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;} static inline V3 cross(V3 a,V3 b){return V3(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
static inline float len(V3 a){return sqrtf(dot(a,a));} static inline V3 norm(V3 a){float l=len(a);return l>0?a/l:a;}
static inline V3 vexp(V3 a){return V3(expf(a.x),expf(a.y),expf(a.z));} static inline float mx(V3 a){return std::max(a.x,std::max(a.y,a.z));}
static inline V3 lerp(V3 a,V3 b,float t){return a*(1-t)+b*t;} static inline float clampf(float x,float a,float b){return x<a?a:x>b?b:x;} static inline float lum(V3 a){return .2126f*a.x+.7152f*a.y+.0722f*a.z;}
static inline void basis(V3 n,V3&t,V3&b){float s=n.z>=0?1.f:-1.f,a=-1/(s+n.z),c=n.x*n.y*a; t=V3(1+s*n.x*n.x*a,s*c,-s*n.x); b=V3(c,s+n.y*n.y*a,-n.y);}
[[noreturn]] static void 错(const std::string&s){fprintf(stderr,"出错: %s\n",s.c_str());exit(2);}
// ---- npy ----
struct Npy{std::vector<int64_t> sh; std::string dt; std::vector<char> raw; int64_t n()const{int64_t r=1;for(auto s:sh)r*=s;return r;}
  std::vector<float> f()const{int64_t k=n(); std::vector<float> o(k); if(dt=="<f4")memcpy(o.data(),raw.data(),k*4); else if(dt=="<f2"){auto p=(const f16*)raw.data();for(int64_t i=0;i<k;i++)o[i]=p[i];} else if(dt=="<f8"){auto p=(const double*)raw.data();for(int64_t i=0;i<k;i++)o[i]=p[i];} else if(dt=="|u1"){auto p=(const uint8_t*)raw.data();for(int64_t i=0;i<k;i++)o[i]=p[i]/255.f;} else 错("npy 类型不支持 "+dt); return o;}
  std::vector<u32> u()const{int64_t k=n(); std::vector<u32> o(k); if(dt=="<i4"||dt=="<u4")memcpy(o.data(),raw.data(),k*4); else if(dt=="<i8"||dt=="<u8"){auto p=(const int64_t*)raw.data();for(int64_t i=0;i<k;i++)o[i]=p[i];} else 错("npy 要整数 "+dt); return o;}};
static Npy 读npy(const std::string&p){FILE*f=fopen(p.c_str(),"rb"); if(!f)错("打不开 "+p); unsigned char h[10]; if(fread(h,1,10,f)!=10||h[0]!=0x93)错("不是 npy "+p); u32 hl=h[8]|h[9]<<8; if(h[6]>1){unsigned char e[2]; if(fread(e,1,2,f)!=2)错(p); hl|=(u32)e[0]<<16|(u32)e[1]<<24;} std::string s(hl,0); if(fread(&s[0],1,hl,f)!=hl)错(p);
  Npy a; size_t i=s.find("'descr'"); i=s.find('\'',i+7); a.dt=s.substr(i+1,s.find('\'',i+1)-i-1); if(s.find("'fortran_order': True")!=std::string::npos)错("npy 要 C 顺序 "+p); i=s.find('(',s.find("'shape'")); size_t e=s.find(')',i); std::string q=s.substr(i+1,e-i-1); for(char*c=&q[0];*c;){char*z; long v=strtol(c,&z,10); if(z==c){c++;continue;} a.sh.push_back(v); c=z;}
  int es=a.dt.size()>2?atoi(a.dt.c_str()+2):1; a.raw.resize(a.n()*es); if(fread(a.raw.data(),1,a.raw.size(),f)!=a.raw.size())错("npy 不完整 "+p); fclose(f); return a;}
static void 写npy16(const std::string&p,int h,int w,int c,const float*d){char hd[256]; int n=snprintf(hd,256,"{'descr': '<f2', 'fortran_order': False, 'shape': (%d, %d, %d), }",h,w,c); int t=(10+n+1+63)/64*64; std::string s(hd,n); s.resize(t-10,' '); s.back()='\n'; std::string tmp=p+".tmp"; FILE*f=fopen(tmp.c_str(),"wb"); if(!f)错("写不了 "+p); unsigned char m[10]={0x93,'N','U','M','P','Y',1,0,(unsigned char)(s.size()&255),(unsigned char)(s.size()>>8)}; fwrite(m,1,10,f); fwrite(s.data(),1,s.size(),f); std::vector<f16> o((size_t)h*w*c); for(size_t i=0;i<o.size();i++)o[i]=std::min(d[i],60000.f); fwrite(o.data(),2,o.size(),f); fclose(f); rename(tmp.c_str(),p.c_str());}
// ---- 网格 ----
struct Mesh{std::vector<V3> v,n,vel; std::vector<u32> f;};
static void 算法线(Mesh&m){m.n.assign(m.v.size(),V3(0)); for(size_t i=0;i<m.f.size();i+=3){u32 a=m.f[i],b=m.f[i+1],c=m.f[i+2]; V3 A=m.v[a],B=m.v[b],C=m.v[c],N=cross(B-A,C-A); float l=len(N); if(l<=0)continue; N=N/l; auto ang=[&](V3 p,V3 q,V3 r){return acosf(clampf(dot(norm(q-p),norm(r-p)),-1,1));}; m.n[a]+=N*ang(A,B,C); m.n[b]+=N*ang(B,C,A); m.n[c]+=N*ang(C,A,B);} for(auto&n:m.n)n=norm(n);}
static Mesh 读ply(const std::string&p){FILE*f=fopen(p.c_str(),"rb"); if(!f)错("打不开 "+p); char ln[512]; Mesh m; size_t nv=0,nf=0; int st=0; struct P{std::string n;int s;char t;}; std::vector<P> ps; int cs=1,is=4; auto ts=[](const std::string&t)->std::pair<int,char>{if(t=="float"||t=="float32")return{4,'f'}; if(t=="double"||t=="float64")return{8,'d'}; if(t=="uchar"||t=="uint8"||t=="char"||t=="int8")return{1,'c'}; if(t=="short"||t=="ushort"||t=="int16"||t=="uint16")return{2,'s'}; return{4,'i'};};
  while(fgets(ln,512,f)){char a[64]="",b[64]="",c[64]="",d[64]="",e[64]=""; sscanf(ln,"%63s %63s %63s %63s %63s",a,b,c,d,e); if(!strcmp(a,"format")&&strcmp(b,"binary_little_endian"))错("ply 要二进制小端 "+p); if(!strcmp(a,"element")){st=!strcmp(b,"vertex")?1:!strcmp(b,"face")?2:3; if(st==1)nv=atoll(c); if(st==2)nf=atoll(c);} else if(!strcmp(a,"property")){if(st==1){auto t=ts(b); ps.push_back({c,t.first,t.second});} else if(st==2&&!strcmp(b,"list")){cs=ts(c).first; is=ts(d).first;}} else if(!strcmp(a,"end_header"))break;}
  int stp=0; std::map<std::string,int> of; for(auto&q:ps){of[q.n]=stp; stp+=q.s;} std::vector<char> r(nv*stp); if(fread(r.data(),1,r.size(),f)!=r.size())错("ply 不完整 "+p); m.v.resize(nv); auto g=[&](size_t i,const char*n){float x; memcpy(&x,&r[i*stp+of[n]],4); return x;}; bool hn=of.count("nx")&&of.count("nz"),hv=of.count("vx")&&of.count("vz"); if(hn)m.n.resize(nv); if(hv)m.vel.resize(nv);
  for(size_t i=0;i<nv;i++){m.v[i]=V3(g(i,"x"),g(i,"y"),g(i,"z")); if(hn)m.n[i]=V3(g(i,"nx"),g(i,"ny"),g(i,"nz")); if(hv)m.vel[i]=V3(g(i,"vx"),g(i,"vy"),g(i,"vz"));}
  std::vector<char> b(nf*(cs+3*is)); if(fread(b.data(),1,b.size(),f)!=b.size())错("ply 面不完整 "+p); m.f.resize(nf*3); for(size_t i=0;i<nf;i++)memcpy(&m.f[i*3],&b[i*(cs+3*is)+cs],12); fclose(f); if(!hn)算法线(m); return m;}
static std::vector<V3> 读v3(const std::string&p){auto a=读npy(p).f(); std::vector<V3> o(a.size()/3); memcpy(o.data(),a.data(),o.size()*12); return o;}
// ---- JSON ----
struct J{enum T{N,B,D,S,A,O}t=N; double d=0; std::string s; std::vector<J> a; std::map<std::string,J> o;
  bool has(const char*k)const{return o.count(k)>0;} const J&operator[](const char*k)const{static J z; auto i=o.find(k); return i==o.end()?z:i->second;} const J&operator[](int i)const{return a[i];}
  float f(float def=0)const{return t==D||t==B?(float)d:def;} int i(int def=0)const{return t==D||t==B?(int)d:def;} std::string str(const char*def="")const{return t==S?s:def;} V3 v3(V3 def=V3(0))const{return t==A&&a.size()>2?V3(a[0].f(),a[1].f(),a[2].f()):def;} size_t size()const{return a.size();}};
struct JP{const char*c; void ws(){while(*c&&strchr(" \t\r\n",*c))c++;} J v(){ws(); J r; if(*c=='{'){r.t=J::O;c++;ws();while(*c!='}'){J k=v();ws();if(*c!=':')错("JSON 缺冒号");c++;r.o[k.s]=v();ws();if(*c==',')c++;ws();if(!*c)错("JSON 没完");}c++;} else if(*c=='['){r.t=J::A;c++;ws();while(*c!=']'){r.a.push_back(v());ws();if(*c==',')c++;ws();if(!*c)错("JSON 没完");}c++;} else if(*c=='"'){r.t=J::S;c++;while(*c&&*c!='"'){if(*c=='\\'){c++; if(*c=='u')错("JSON 请用 ensure_ascii=False"); r.s+=*c=='n'?'\n':*c=='t'?'\t':*c;}else r.s+=*c;c++;}c++;} else if(!strncmp(c,"true",4)){r.t=J::B;r.d=1;c+=4;} else if(!strncmp(c,"false",5)){r.t=J::B;c+=5;} else if(!strncmp(c,"null",4))c+=4; else{char*e;r.d=strtod(c,&e);if(e==c)错(std::string("JSON 看不懂: ")+std::string(c).substr(0,30));r.t=J::D;c=e;}return r;}};
static J 读json(const std::string&p){FILE*f=fopen(p.c_str(),"rb"); if(!f)错("打不开 "+p); std::string s; char b[65536]; size_t n; while((n=fread(b,1,65536,f))>0)s.append(b,n); fclose(f); JP q{s.c_str()}; return q.v();}
// ---- 随机与低差异序列 ----
static inline u32 hashu(u32 x){x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;x^=x>>16;return x;}
static inline u32 hash2(u32 a,u32 b){return hashu(a^(hashu(b)+0x9e3779b9u+(a<<6)+(a>>2)));} static inline u32 hash3(u32 a,u32 b,u32 c){return hash2(hash2(a,b),c);} static inline float h01(u32 h){return (h>>8)*(1.f/16777216.f);}
static inline u32 rev(u32 x){x=__builtin_bswap32(x);x=(x&0x0f0f0f0fu)<<4|(x>>4&0x0f0f0f0fu);x=(x&0x33333333u)<<2|(x>>2&0x33333333u);return (x&0x55555555u)<<1|(x>>1&0x55555555u);}
static inline u32 lkp(u32 x,u32 s){x+=s;x^=x*0x6c50b47cu;x^=x*0xb82f1e52u;x^=x*0xc7afe638u;x^=x*0x8d22f6e6u;return x;}
static inline u32 owen(u32 x,u32 s){return rev(lkp(rev(x),s));}
static inline u32 sobol1(u32 i){u32 v=1u<<31,r=0;for(;i;i>>=1,v^=v>>1)if(i&1)r^=v;return r;}
struct V2{float x,y;};
struct 序表{u32 s1[1024]; uint16_t pm[64][256]; 序表(){for(u32 i=0;i<1024;i++)s1[i]=sobol1(i); for(int k=0;k<64;k++)for(u32 i=0;i<256;i++){u32 b=0; for(int t=0;t<8;t++){u32 hi=i>>(t+1); b|=((i>>t&1)^(t<4?hash3(k,t,hi)&1:0))<<t;} pm[k][i]=b;}}}; static const 序表 序;
// 第 i 个二维样本; 前 2^k 个互相分层, seed 不同则打乱次序和位置
static inline V2 sob2(u32 i,u32 seed){if(i<256)i=序.pm[hashu(seed)&63][i]; return {std::min(owen(rev(i),hash2(seed,1))*2.3283064e-10f,.9999999f),std::min(owen(i<1024?序.s1[i]:sobol1(i),hash2(seed,2))*2.3283064e-10f,.9999999f)};}
static inline V2 disc(V2 u){float a=2*u.x-1,b=2*u.y-1; if(a==0&&b==0)return{0,0}; float r,p; if(fabsf(a)>fabsf(b)){r=a;p=PI/4*b/a;}else{r=b;p=PI/2-PI/4*a/b;} return {r*cosf(p),r*sinf(p)};}
