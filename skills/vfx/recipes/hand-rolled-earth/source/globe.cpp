// 地球→城市→楼 渲染器。局部坐标：目标城市为原点，x东 y北 z上，米，双精度求交。用法 globe bake目录 目标纬度 经度 帧列表.txt
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <vector>
#include <string>
#include <map>
#include <fstream>
#include <sstream>
#include <algorithm>
#include <omp.h>
using namespace std;
struct V{float x,y,z;V(float a=0):x(a),y(a),z(a){}V(float a,float b,float c):x(a),y(b),z(c){}};
struct D{double x,y,z;};
#define OP(o) static inline V operator o(V a,V b){return V(a.x o b.x,a.y o b.y,a.z o b.z);}
OP(+)OP(-)OP(*)OP(/)
static inline D operator+(D a,D b){return{a.x+b.x,a.y+b.y,a.z+b.z};}static inline D operator-(D a,D b){return{a.x-b.x,a.y-b.y,a.z-b.z};}static inline D operator*(D a,double b){return{a.x*b,a.y*b,a.z*b};}
static inline double dot(D a,D b){return a.x*b.x+a.y*b.y+a.z*b.z;}static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline D nrm(D a){return a*(1/sqrt(dot(a,a)));}static inline V nrm(V a){return a*V(1/sqrtf(dot(a,a)+1e-30f));}
static inline V tv(D a){return V(a.x,a.y,a.z);}static inline D td(V a){return{a.x,a.y,a.z};}
static inline D crs(D a,D b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static inline V vexp(V a){return V(expf(a.x),expf(a.y),expf(a.z));}
static inline float cl(float x,float a=0,float b=1){return x<a?a:x>b?b:x;}static inline float mix(float a,float b,float t){return a+(b-a)*t;}static inline V mix(V a,V b,float t){return a+(b-a)*V(t);}
static inline float ss(float a,float b,float x){x=cl((x-a)/(b-a));return x*x*(3-2*x);}
static inline float lum(V a){return .25f*a.x+.65f*a.y+.1f*a.z;}
const double R=6371000;
typedef unsigned u32;
// 下面这个散列是 Chris Wellons 的 lowbias32（github.com/skeeto/hash-prospector，Unlicense）
static inline u32 hu(u32 x){x^=x>>16;x*=0x7feb352d;x^=x>>15;x*=0x846ca68b;x^=x>>16;return x;}
static inline u32 h2(int a,int b,u32 s=0){return hu(hu(hu(a*73856093u)+b*19349663u)+s*83492791u);}
static inline float f01(u32 h){return (h>>8)*(1.f/16777216);}
// ---------- 贴图
struct Tex{int w=0,h=0,c=1;vector<float>f;vector<unsigned char>b;
 bool load(string p){FILE*F=fopen(p.c_str(),"rb");if(!F){fprintf(stderr,"no %s\n",p.c_str());return false;}char m[10];fread(m,1,10,F);int hl=(unsigned char)m[8]|((unsigned char)m[9]<<8);string H(hl,0);fread(&H[0],1,hl,F);
  bool fl=H.find("<f4")!=string::npos;auto k=H.find("(",H.find("shape"));c=1;sscanf(H.c_str()+k,"(%d, %d, %d",&h,&w,&c);size_t n=(size_t)w*h*c;if(fl){f.resize(n);fread(f.data(),4,n,F);}else{b.resize(n);fread(b.data(),1,n,F);}fclose(F);return true;}
 float at(int x,int y,int k=0)const{size_t i=((size_t)y*w+x)*c+k;return f.empty()?b[i]/255.f:f[i];}
 float geo(float u,float v,int k=0)const{u=u*w-.5f;v=cl(v*h-.5f,0,h-1.001f);int x=floorf(u),y=v;float a=u-x,e=v-y;x=(x%w+w)%w;int x2=x+1==w?0:x+1;return mix(mix(at(x,y,k),at(x2,y,k),a),mix(at(x,y+1,k),at(x2,y+1,k),a),e);}
 float geo3(float u,float v,int k)const{u=cl(u*w-.5f,0,w-1.001f);v=cl(v*h-.5f,0,h-1.001f);int x=u,y=v;float a=u-x,e=v-y;return mix(mix(at(x,y,k),at(x+1,y,k),a),mix(at(x,y+1,k),at(x+1,y+1,k),a),e);}
 float loc(float u,float v)const{u=cl(u*w-.5f,0,w-1.001f);v=cl(v*h-.5f,0,h-1.001f);int x=u,y=v;float a=u-x,e=v-y;return mix(mix(at(x,y),at(x+1,y),a),mix(at(x,y+1),at(x+1,y+1),a),e);}
 float cub(float u,float v,bool wr)const{u=u*w-.5f;v=v*h-.5f;int x=floorf(u),y=floorf(v);float a=u-x,e=v-y;auto W=[](float t,float*o){float t2=t*t,t3=t2*t;o[0]=(1-3*t+3*t2-t3)/6;o[1]=(4-6*t2+3*t3)/6;o[2]=(1+3*t+3*t2-3*t3)/6;o[3]=t3/6;};float p[4],q[4];W(a,p);W(e,q);float s=0;for(int j=0;j<4;j++){int yy=min(max(y-1+j,0),h-1);for(int i=0;i<4;i++){int xx=x-1+i;xx=wr?((xx%w)+w)%w:min(max(xx,0),w-1);s+=p[i]*q[j]*at(xx,yy);}}return s;}
};
struct Mip{vector<Tex>l;void make(Tex&t){l.push_back(t);while(l.back().w>32){Tex&a=l.back();Tex n;n.w=a.w/2;n.h=a.h/2;n.c=1;n.f.resize(n.w*n.h);for(int y=0;y<n.h;y++)for(int x=0;x<n.w;x++)n.f[y*n.w+x]=(a.at(2*x,2*y)+a.at(2*x+1,2*y)+a.at(2*x,2*y+1)+a.at(2*x+1,2*y+1))/4;l.push_back(n);}}
 float s(float u,float v,float lod)const{lod=cl(lod,0,l.size()-1.001f);int i=lod;return mix(l[i].loc(u,v),l[i+1].loc(u,v),lod-i);}};
Tex Tday,Tsdf,Tel,Tcl,Tli,sA,sB;Mip lA,lB,mCl;Tex plate;
// ---------- 噪声
static vector<float>N3;const int NN=64;
static float nz(float x,float y,float z){int X=floorf(x),Y=floorf(y),Z=floorf(z);float a=x-X,b=y-Y,c=z-Z;a=a*a*(3-2*a);b=b*b*(3-2*b);c=c*c*(3-2*c);auto g=[&](int i,int j,int k){return N3[(((Z+k)&63)<<12)|(((Y+j)&63)<<6)|((X+i)&63)];};
 return mix(mix(mix(g(0,0,0),g(1,0,0),a),mix(g(0,1,0),g(1,1,0),a),b),mix(mix(g(0,0,1),g(1,0,1),a),mix(g(0,1,1),g(1,1,1),a),b),c);}
static float fbm(V p,int o,float g=.5f){float s=0,a=1,n=0;for(int i=0;i<o;i++){s+=a*nz(p.x,p.y,p.z);n+=a;a*=g;p=p*V(2.03f)+V(17.3f,9.1f,4.7f);}return s/n;} // -1..1
static float wor(V p,float&f2,u32&id){int X=floorf(p.x),Y=floorf(p.y),Z=floorf(p.z);float a=9,b=9;for(int k=-1;k<2;k++)for(int j=-1;j<2;j++)for(int i=-1;i<2;i++){u32 h=hu(h2(X+i,Y+j,Z+k));V q(X+i+f01(h)-p.x,Y+j+f01(hu(h+1))-p.y,Z+k+f01(hu(h+2))-p.z);float d=dot(q,q);if(d<a){b=a;a=d;id=h;}else if(d<b)b=d;}f2=sqrtf(b);return sqrtf(a);}
// ---------- 参数
struct P{map<string,vector<double>>m;double g(const char*k,double d=0,int i=0)const{auto it=m.find(k);return it==m.end()||i>=(int)it->second.size()?d:it->second[i];}D v(const char*k,D d={0,0,0})const{auto it=m.find(k);return it==m.end()?d:D{it->second[0],it->second[1],it->second[2]};}};
D eX,eY,eZ;double LON0,LAT0; // 局部轴在地心系里的方向
static void lonlat(D n,float&u,float&v){double X=n.x*eX.x+n.y*eY.x+n.z*eZ.x,Y=n.x*eX.y+n.y*eY.y+n.z*eZ.y,Z=n.x*eX.z+n.y*eY.z+n.z*eZ.z;u=atan2(Y,X)/(2*M_PI)+.5;v=.5-asin(max(-1.,min(1.,Z)))/M_PI;}
static V ecef(D n){return V(n.x*eX.x+n.y*eY.x+n.z*eZ.x,n.x*eX.y+n.y*eY.y+n.z*eZ.y,n.x*eX.z+n.y*eY.z+n.z*eZ.z);}
// ---------- 城市
float YH=0;const float HZ=33.82f; // 主角窗：中心在 (0,YH,HZ)
static float sdfB(float x,float y){float d=sB.cub((x+200e3f)/400e3f,(200e3f-y)/400e3f,false);return d;}
static float coast(float x,float y){float d=sdfB(x,y);if(fabsf(d)<900)d+=38*fbm(V(x/420,y/420,3.3f),4,.55f);return d;}
struct Dis{float aw;u32 h;float sx,sy,ca,sa,bw,bh,edge,tx,ty;};
const float CS=1500;
static void disPar(int i,int j,Dis&d){u32 h=h2(i,j,77);d.h=h;d.sx=(i+.15f+.7f*f01(h))*CS;d.sy=(j+.15f+.7f*f01(hu(h+5)))*CS;float a=(f01(hu(h+9))-.5f)*1.5f;d.bw=95+75*f01(hu(h+11));d.bh=62+42*f01(hu(h+12));
 static int hi=1<<30,hj=0;if(hi==1<<30){}if(fabsf(d.sx)<CS*.75f&&fabsf(d.sy-YH)<CS*1.1f){a*=.12f;}d.ca=cosf(a);d.sa=sinf(a);}
Dis HD;bool haveHD=false;
static Dis dist(float x,float y){float wx=x+300*nz(x/2300,y/2300,.5f)+70*nz(x/640,y/640,3.5f),wy=y+300*nz(x/2300,y/2300,7.5f)+70*nz(x/640,y/640,9.5f);int X=floorf(wx/CS),Y=floorf(wy/CS);float a=1e18,b=1e18;Dis A,B;for(int j=-1;j<2;j++)for(int i=-1;i<2;i++){Dis d;disPar(X+i,Y+j,d);float q=(d.sx-wx)*(d.sx-wx)+(d.sy-wy)*(d.sy-wy);if(q<a){b=a;B=A;a=q;A=d;}else if(q<b){b=q;B=d;}}
 float L=hypotf(A.sx-B.sx,A.sy-B.sy);A.edge=(b-a)/(2*L);{float q=f01(hu((A.h^B.h)+3));A.aw=q<.45f?.22f+.3f*q:.55f+.9f*(q-.45f);}A.tx=-(B.sy-A.sy)/L;A.ty=(B.sx-A.sx)/L;return A;}
static float dens(float x,float y){float r=hypotf(x,y-YH-600);float d=expf(-powf(r/8500,1.5f))+.55f*expf(-(powf((x+9000)/5000,2)+powf((y-6500)/4200,2)))+.5f*expf(-(powf((x-11000)/4600,2)+powf((y-9000)/5200,2)));d*=.80f+.75f*nz(x/2100,y/2100,2.2f);if(x*x+y*y>25e6f){float l=lB.s((x+200e3f)/400e3f,(200e3f-y)/400e3f,3.6f);d=max(d,cl(l*1.15f*(.75f+.7f*nz(x/2100,y/2100,2.2f))));}return cl(d);}
static float cbd(float x,float y){return expf(-(powf((x-800)/600,2)+powf((y-YH+40)/600,2)))+.75f*expf(-(powf((x+2500)/800,2)+powf((y-YH-1700)/900,2)));}
struct B{float cx,cy,c,s,hx,hy,h;u32 id;int ty;};
vector<B>bl;const float GC=40,GR=15000;int GN;vector<int>gs;vector<int>gi;vector<float>gz;float HMAX=10;int hero=-1;
static void addB(B b){bl.push_back(b);HMAX=max(HMAX,b.h+2);}
static void build(){
 {float y=-9000;while(coast(0,y)<430&&y<9000)y+=5;YH=y;fprintf(stderr,"YH %.0f\n",YH);}
 int C=GR/CS+2;for(int J=-C;J<=C;J++)for(int I=-C;I<=C;I++){Dis d;disPar(I,J,d);if(hypotf(d.sx,d.sy)>GR+800||d.sy<-6500)continue;int nu=1500/d.bw+1,nv=1500/d.bh+1;
  for(int j=-nv;j<=nv;j++)for(int i=-nu;i<=nu;i++){u32 hb=h2(i,j,d.h);float iw=d.bw-15,ih=d.bh-15;bool park=f01(hb)<.055f;if(park)continue;float t0=f01(hu(hb+3));int nx=max(1,(int)roundf(iw/(t0<.35f?iw:t0<.7f?46:27))),ny=max(1,(int)roundf(ih/(t0<.35f?26:33)));
   for(int b=0;b<ny;b++)for(int a=0;a<nx;a++){u32 h=h2(a,b,hb);float lw=iw/nx,lh=ih/ny;float u=(i)*d.bw+7.5f+lw*(a+.5f),v=j*d.bh+7.5f+lh*(b+.5f);float x=d.sx+u*d.ca-v*d.sa,y=d.sy+u*d.sa+v*d.ca;
     if(fabsf(x)>GR-60||fabsf(y)>GR-60)continue;Dis e=dist(x,y);if(e.h!=d.h)continue;float hx=lw*.5f*(.72f+.2f*f01(hu(h+1))),hy=lh*.5f*(.6f+.25f*f01(hu(h+2)));if(e.edge<17+max(hx,hy)*.8f)continue;float cs=coast(x,y);if(cs<70)continue;float dn=dens(x,y);if(f01(hu(h+7))>.35f+dn*1.1f)continue;
     float cb=cbd(x,y);float r=f01(hu(h+4)),r2=f01(hu(h+6));B q;q.cx=x;q.cy=y;q.c=d.ca;q.s=d.sa;q.hx=hx;q.hy=hy;q.id=h;q.ty=0;q.h=9+22*r*(.4f+dn)+(t0<.35f?16*r2:0);
     if(r2<.10f+.55f*cl(cb)){q.h=45+55*r+cb*190*r*r2*1.8f+cb*45;q.ty=f01(hu(h+8))<.5f?1:0;q.hx=min(q.hx,11+9*r2+cb*8);q.hy=min(q.hy,10+8*r+cb*8);}
     // 主角楼的位置和前面的视线走廊
     if(fabsf(x)<19+hx+8&&fabsf(y-YH-8)<13+hy+10)continue;
     if(y<YH&&fabsf(x)<50+(YH-y)*.22f+hx){q.h=min(q.h,8.f+10*r);q.ty=0;}
     addB(q);if(q.h>26&&r>.3f){B p=q;p.hx*=.45f;p.hy*=.45f;p.h=q.h+3.5f+3*r2;p.id=hu(h+99);p.ty=3;addB(p);}
   }}}
 B q;q.cx=0;q.cy=YH+7.f;q.c=1;q.s=0;q.hx=17.1f;q.hy=7;q.h=57.6f;q.id=4242;q.ty=2;hero=bl.size();addB(q);B p=q;p.hx=4;p.hy=3;p.h=62;p.ty=3;addB(p);
 GN=2*GR/GC;vector<vector<int>>L(GN*GN);gz.assign(GN*GN,0);for(int k=0;k<(int)bl.size();k++){B&b=bl[k];float ex=fabsf(b.c)*b.hx+fabsf(b.s)*b.hy,ey=fabsf(b.s)*b.hx+fabsf(b.c)*b.hy;for(int y=(b.cy-ey+GR)/GC;y<=(b.cy+ey+GR)/GC;y++)for(int x=(b.cx-ex+GR)/GC;x<=(b.cx+ex+GR)/GC;x++)if(x>=0&&y>=0&&x<GN&&y<GN){L[y*GN+x].push_back(k);gz[y*GN+x]=max(gz[y*GN+x],b.h);}}
 gs.push_back(0);for(auto&v:L){for(int k:v)gi.push_back(k);gs.push_back(gi.size());}fprintf(stderr,"楼 %zu 最高 %.0f\n",bl.size(),HMAX);}
struct Hit{float t;int b;int f;float u,z,w;V n;}; // f:0顶 1..4侧
static bool trace(V o,V d,float tm,Hit&H){float t0=0,t1=tm;auto sl=[&](float o,float d,float a,float b){if(fabsf(d)<1e-9f)return o>a&&o<b;float p=(a-o)/d,q=(b-o)/d;if(p>q)swap(p,q);t0=max(t0,p);t1=min(t1,q);return t0<t1;};
 if(!sl(o.x,d.x,-GR+.5f,GR-.5f)||!sl(o.y,d.y,-GR+.5f,GR-.5f)||!sl(o.z,d.z,-1,HMAX))return false;V p=o+d*V(t0);int X=(p.x+GR)/GC,Y=(p.y+GR)/GC;int sx=d.x>0?1:-1,sy=d.y>0?1:-1;float ix=fabsf(d.x)<1e-9f?1e9f:1/fabsf(d.x),iy=fabsf(d.y)<1e-9f?1e9f:1/fabsf(d.y);
 float tx=t0+((sx>0?(X+1)*GC-GR-p.x:p.x-(X*GC-GR)))*ix,ty=t0+((sy>0?(Y+1)*GC-GR-p.y:p.y-(Y*GC-GR)))*iy;float t=t0;H.t=1e30f;
 while(X>=0&&Y>=0&&X<GN&&Y<GN){float te=min(min(tx,ty),t1);int c=Y*GN+X;float za=o.z+d.z*t,zb=o.z+d.z*te;if(min(za,zb)<gz[c]){for(int k=gs[c];k<gs[c+1];k++){const B&b=bl[gi[k]];float rx=o.x-b.cx,ry=o.y-b.cy;float ox=rx*b.c+ry*b.s,oy=-rx*b.s+ry*b.c,dx=d.x*b.c+d.y*b.s,dy=-d.x*b.s+d.y*b.c;float a0=(-b.hx-ox)/dx,a1=(b.hx-ox)/dx,b0=(-b.hy-oy)/dy,b1=(b.hy-oy)/dy,c0=(0-o.z)/d.z,c1=(b.h-o.z)/d.z;float xn=min(a0,a1),xf=max(a0,a1),yn=min(b0,b1),yf=max(b0,b1),zn=min(c0,c1),zf=max(c0,c1);float n=max(max(xn,yn),zn),f=min(min(xf,yf),zf);
    if(n<f&&n>1e-3f&&n<H.t){H.t=n;H.b=gi[k];if(n==zn&&d.z<0){H.f=0;H.n=V(0,0,1);H.u=ox+dx*n;H.w=oy+dy*n;}else if(n==xn){H.f=dx>0?1:2;float s=dx>0?-1:1;H.n=V(s*b.c,s*b.s,0);H.u=(oy+dy*n)*(-s)*-1+b.hy;H.w=b.hy*2;}else{H.f=dy>0?3:4;float s=dy>0?-1:1;H.n=V(-s*b.s,s*b.c,0);H.u=(ox+dx*n)*(-s)+b.hx;H.w=b.hx*2;}H.z=o.z+d.z*n;}}
   if(H.t<=te)return true;}
  if(te>=t1)break;t=te;if(tx<ty){X+=sx;tx+=GC*ix;}else{Y+=sy;ty+=GC*iy;}}
 return H.t<1e29f&&H.t<tm;}
static V lampc(u32 h){float r=f01(hu(h+31));return r<.62f?V(1.f,.50f,.16f):r<.85f?V(1.f,.72f,.42f):V(.80f,.90f,1.f);}
float gT=0,gMoon=0,gForm=0,gMg=1,gCool=1,gSea=1,gLand=1,gCld=1,gLit=1,KZ=0;V mDir(0,-.86f,.5f);V moonC(1.f,.86f,.66f);
static float covr(float d,float hw,float fw){fw=max(fw,.6f);return cl((hw+fw*.5f-d)/fw)*min(1.f,2*hw/fw);}
static V ground(float x,float y,float fw,float&cst){cst=coast(x,y);if(cst<0)return V(0);Dis d=dist(x,y);float dn=dens(x,y);
 // 高处往下看：城区之间不留亮边、灯色统一、按疏密成团，免得像地图上的分界线
 float hi=ss(1.f,5.f,fw),pt=1;if(hi>0){float q=.55f*nz(x/1150,y/1150,6.1f)+.30f*nz(x/420,y/420,8.3f)+.15f*nz(x/170,y/170,5.7f);pt=mix(1.f,.22f+2.3f*powf(cl((q+.42f)/.90f),1.7f),hi);d.aw=mix(d.aw,d.aw>.95f?.30f:.10f,hi);}
 V lc=mix(lampc(d.h),V(1.f,.62f,.29f),hi*.92f);float rx=x-d.sx,ry=y-d.sy,u=rx*d.ca+ry*d.sa,v=-rx*d.sa+ry*d.ca;u/=d.bw;v/=d.bh;int bi=floorf(u),bj=floorf(v);float du=fabsf(u-roundf(u))*d.bw,dv=fabsf(v-roundf(v))*d.bh;float au=v*d.bh,av=u*d.bw;
 float sh=fabsf(cst-42);float art=max(covr(d.edge,13,fw),covr(sh,9,fw));float inr=max(covr(du,5,fw),covr(dv,5,fw));if(fw>60){float k=ss(60,160,fw);inr=mix(inr,.205f,k);}if(cst<75)inr*=ss(45,75,cst);
 float k=1-ss(6,22,fw);// 灯杆的一滩滩光
 auto pool=[&](float s,float dd,float sp,float off){float q=(s/sp-roundf(s/sp))*sp;float e=expf(-(q*q+(dd-off)*(dd-off))/40.f);float c=covr(sqrtf(q*q+(dd-off)*(dd-off)),.8f,fw)*60;return e*2.2f+min(c,14.f);};
 float s=(x*d.tx+y*d.ty);float pa=mix(1.f,.32f+pool(s,d.edge,34,11),k),pi=mix(1.f,.25f+pool(du<dv?au:av,min(du,dv),30,4),k);if(cst<60)pa=mix(1.f,.32f+pool(x*.9f+y*.2f,sh,30,8),k);
 V c=lc*V(mix(art*d.aw,max(art*d.aw,covr(sh,9,fw)*(1-.6f*hi)),1)*pa*1.15f*(.3f+.7f*cl(dn*1.6f)))+lc*V(inr*pi*.60f*cl(dn*1.35f)*(1-min(1.f,art)*(1-.8f*hi)));c=c*V(pt);
 // 车流：往来两色
 if(fw<40){float lane=d.edge;if(lane<9){float dir=lane<4.5f?1:-1;float q=s/26.f+dir*gT*.5f+f01(d.h)*9;int ci=floorf(q);float fq=(q-ci)-.5f;if(f01(h2(ci,(int)dir,d.h))<.5f){float cc=covr(fabsf(fq)*26,2.f,fw)*covr(fabsf(lane-(dir>0?2.5f:6.5f)),1.1f,fw);c=c+(dir>0?V(1.f,.93f,.8f):V(1.f,.09f,.04f))*V(cc*3.5f);}}}
 // 地面本身：院子、树、草，靠城市的散光看见
 float tr=nz(x/9,y/9,1.5f)*.5f+nz(x/3.1f,y/3.1f,4.5f)*.5f;if(fw>8)tr*=8/fw;u32 hb=h2(bi,bj,d.h);bool park=f01(hb)<.055f;V alb=park?V(.05f,.085f,.04f):V(.10f,.095f,.085f);alb=alb*V(.8f+.6f*tr);V amb=V(.013f,.017f,.030f)+lc*V(.05f*dn+.95f*dn*expf(-min(du,dv)/9.f)+.8f*dn*d.aw*expf(-d.edge/24.f));if(gMoon>0)amb=amb+moonC*V(gMoon*.30f*mDir.z);c=c*V(.9f+.25f*tr)+alb*amb;
 // 楼的窗灯平均（远看时楼已看不清）
 if(fw>7){float kk=ss(7,42,fw);float bf=f01(hb);c=c+mix(V(1.f,.74f,.45f),V(.9f,.92f,1.f),f01(hu(hb+2))*.6f)*V(kk*dn*(.03f+.30f*bf*bf*bf+cbd(x,y)*.60f)*mix(.25f+3.f*powf(f01(h2(floorf(x/(fw*1.4f+30)),floorf(y/(fw*5.f+30)),9)),4.f),1.f,ss(150,500,fw)));}
 if(hi>0)c=c*V(1-.72f*hi*expf(-powf(d.edge/36.f,2.f))*(d.aw>.25f?.35f:1.f)); // 空地上没有楼挡着，会显出一条亮线，压到和楼群一样
 if(cst<34){V sand(.13f,.115f,.09f);c=mix(sand*(V(.03f,.036f,.055f)+V(.16f,.09f,.035f)*V(cl(cst/34)*dn)+moonC*V(gMoon*.2f)),c,ss(26,34,cst));}
 return c;}
static V bcol(u32 h){float r=f01(hu(h+41));V a=r<.4f?V(.46f,.41f,.35f):r<.7f?V(.40f,.38f,.37f):r<.88f?V(.50f,.37f,.29f):V(.30f,.34f,.38f);return a*V(.7f+.5f*f01(hu(h+42)));}
static float KW=2.6f,KH=1.4625f; // 贴片（Blender 屋内画面）在窗平面上的宽高
static V plateAt(float x,float z){float u=x/KW+.5f,v=.5f-(z-HZ-KZ)/KH;if(!plate.w||u<0||v<0||u>1||v>1)return V(.05f,.06f,.09f);return V(plate.geo3(u,v,0),plate.geo3(u,v,1),plate.geo3(u,v,2));}
static V winc(u32 h){float r=f01(hu(h+3)),q=f01(hu(h+4));V c=r<.52f?V(1.f,.66f,.33f):r<.82f?V(1.f,.83f,.60f):V(.74f,.88f,1.f);return c*V(.35f+1.5f*q*q);}
static float band(float x,float a,float b,float w){w=max(w,.012f);return cl((x-a)/w+.5f)*cl((b-x)/w+.5f);}
static V ambN(float dn){V a=V(.013f,.017f,.030f)+V(.034f,.018f,.0075f)*V(dn);if(gMoon>0)a=a+V(.005f,.0085f,.017f)*V(gMoon);return a;}
static V facade(const Hit&h,V p,V d,float fw,bool cheap){const B&b=bl[h.b];float dn=dens(b.cx,b.cy);if(gMoon>0)dn*=1-.45f*gMoon;V alb=bcol(b.id);V amb=ambN(dn);V L(0);float moonL=0;if(gMoon>0&&!cheap){float nl=dot(h.n,mDir);if(nl>0){Hit s;if(!trace(p+h.n*V(.05f),mDir,3000,s))moonL=nl*gMoon*.15f;}}
 if(h.f==0){float e=min(b.hx-fabsf(h.u),b.hy-fabsf(h.w));float t=nz(h.u/1.3f,h.w/1.3f,b.id&31);V c=V(.13f,.125f,.12f)*V(.8f+.5f*t)*(amb+moonC*V(moonL));c=c*V(e<.5f?2.0f:1.f);if(b.ty!=3&&fw<4){float m=nz(h.u/2.6f,h.w/2.6f,(b.id>>5)&63);if(m>.45f)c=c*V(1.7f);}
  if(b.h>85&&b.ty!=2){float r=hypotf(h.u,h.w);c=c+V(2.6f,.12f,.06f)*V(covr(r,1.1f,fw)*3);}return c;}
 int nb=max(1,(int)roundf(h.w/3.2f));float bay=h.w/nb;const float fh=3.2f;int cx=min(nb-1,max(0,(int)(h.u/bay))),cy=h.z/fh;float fu=h.u/bay-cx,fz=h.z/fh-cy;u32 id=h2(cx,cy,b.id+h.f*7919);
 bool gl=b.ty==1;V str=lampc(b.id>>3)*V(.34f*expf(-h.z/9.f)*(.3f+dn));V wal=amb*V(.8f+.3f*h.n.y*0)+str+moonC*V(moonL);
 float top=(b.h-h.z);bool solid=b.ty==3||top<1.1f||h.z<3.4f;
 float x0=gl?.03f:.20f,x1=1-x0,z0=gl?.10f:.30f,z1=gl?.95f:.84f;bool her=h.b==hero&&h.f==3;if(her){x0=.10f;x1=.90f;z0=.28f;z1=.86f;}
 float litp=b.ty==3?0:gl?(f01(h2(cy,5,b.id))<.4f?.75f:.10f):(her?.10f:.27f)*(.6f+.8f*f01(hu(b.id+77)));
 int kk=max(1,(int)exp2f(ceilf(log2f(max(1.f,fw/1.5f)))));u32 gi2=h2((int)(h.u/bay)/kk,(int)(h.z/fh)/kk,b.id*3+h.f+kk);float gv=f01(gi2);gv=.15f+3.4f*gv*gv*gv;V avg=mix(V(1.f,.62f,.30f),V(.86f,.92f,1.f),ss(.55f,1.f,f01(hu(gi2+3)))*.8f)*V(.95f*gv*litp*(x1-x0)*(z1-z0))+alb*wal*V(1-(x1-x0)*(z1-z0))+V(.0025f,.0035f,.006f);
 V c;float lod=ss(.45f,1.5f,fw/3.2f);
 if(solid){c=alb*wal;if(h.z<3.4f&&b.ty!=3){float sh=f01(h2(cx,1,b.id));if(sh<.45f)c=c+winc(id)*V(.9f*band(fu,.12f,.88f,fw/bay)*band(h.z,.5f,2.7f,fw));}
  if(gl&&top<1.1f)c=c+(f01(hu(b.id+5))<.5f?V(1.f,.75f,.45f):V(.6f,.85f,1.f))*V(1.4f);return c;}
 if(lod<1){float wu=fw/bay,wz=fw/fh;float m=band(fu,x0,x1,wu)*band(fz,z0,z1,wz);
  // 墙：瓷砖缝、雨痕、窗台、空调外机
  float wt=.86f+.16f*nz(h.u/.9f,h.z/5.f,b.id&15)+.10f*nz(h.u*2.3f,h.z*2.3f,3.f);if(fw<.03f){float ty=fabsf(h.z/.30f-roundf(h.z/.30f))*.30f,tx=fabsf(h.u/.60f-roundf(h.u/.60f))*.60f;wt*=1-.22f*max(covr(tx,.006f,fw),covr(ty,.006f,fw));}
  V w=alb*V(wt)*wal;float dz=(z0-fz)*fh;if(!gl){float led=band(fu,x0-.035f,x1+.035f,wu)*band(dz,0,.09f,fw);w=w*V(1+.7f*led-.45f*band(fu,x0-.03f,x1+.03f,wu)*band(dz,.09f,.26f,fw));float slab=band(fz,0,.035f,wz);w=w*V(1+.35f*slab);
   if(f01(hu(id+61))<.38f){float ax=(fu-.5f)*bay-((id&1)?.55f:-.55f),az=dz-.50f;float a=band(ax,-.42f,.42f,fw)*band(az,-.29f,.29f,fw);if(a>0){float g=hypotf(ax+.1f,az);float gr=band(g,.0f,.23f,fw)*(.55f+.25f*cosf(g*150)*(fw<.01f));w=mix(w,V(.55f,.55f,.53f)*wal*V(1.15f-.7f*gr),a);}w=w*V(1-.35f*band(ax,-.40f,.46f,fw)*band(az,.29f,.55f,fw));}}
  bool lit=f01(id)<litp;V in;
  if(her&&cx==nb/2&&cy==(int)(HZ/fh)){float X=-(h.u-h.w*.5f);in=plateAt(p.x,p.z);(void)X;lit=true;m=band(fu,x0,x1,wu)*band(fz,z0,z1,wz);c=mix(w,in,m);return c;}
  V wc=winc(id);if(her)wc=wc*V(.55f);
  if(!lit){float fr=.04f+.5f*powf(1-fabsf(dot(d,h.n)),4);in=V(.0022f,.0032f,.0062f)+V(.10f,.075f,.06f)*V(fr*.7f)+moonC*V(gMoon*.05f);if(f01(hu(id+9))<.4f)in=in+V(.006f,.005f,.0048f)*V(band(fu,x0,x0+.28f,wu));}
  else if(fw>.35f||cheap)in=wc*V(.62f);
  else{ // 屋子里真有进深
   V tg=nrm(V(-h.n.y,h.n.x,0));float du=dot(d,tg)*((h.f==1||h.f==4)?1.f:1.f),dn2=-dot(d,h.n),dz2=d.z;float sg=(h.f==3)?-1.f:1.f;du*=1;float X=fu*bay,Z=fz*fh,dep=3.6f+f01(hu(id+8))*1.6f;(void)sg;
   float tb=dep/max(dn2,1e-3f),tx=du>0?(bay-X)/du:-X/min(du,-1e-4f),tz=dz2>0?(fh-Z)/dz2:-Z/min(dz2,-1e-4f);float t=min(tb,min(tx,tz));float qx=X+du*t,qz=Z+dz2*t,qn=dn2*t;V wallc=mix(V(.85f,.78f,.68f),V(.62f,.68f,.72f),f01(hu(id+12)));if(t==tz&&dz2<0)wallc=V(.34f,.24f,.16f);
   float lx=bay*.5f-qx,lz=fh*.95f-qz,ln=dep*.5f-qn;float il=1.8f/(lx*lx+lz*lz+ln*ln+.7f);in=wallc*wc*V(il*.85f);if(t==tz&&dz2>0)in=in+wc*V(5*covr(hypotf(qx-bay*.5f,qn-dep*.5f),.26f,fw));
   if(t==tb){float px=qx-bay*(.25f+.5f*f01(hu(id+13)));if(fabsf(px)<.45f&&fabsf(qz-1.75f)<.3f)in=in*V(.45f,.5f,.6f);if(qz<.95f&&fabsf(px)<1.f)in=in*V(.4f,.34f,.3f);}
   float cu=f01(hu(id+15));float cw=(x1-x0)*(.10f+.36f*cu*cu);float fold=.75f+.25f*sinf(X*46);float cm=max(band(fu,x0,x0+cw,wu),band(fu,x1-cw*.8f,x1,wu));if(cu>.9f)cm=1;V cc=mix(V(.9f,.72f,.5f),V(.62f,.66f,.75f),f01(hu(id+16)));in=mix(in,cc*wc*V(.42f*fold),cm*.93f);}
  // 窗框
  float fr=1-band(fu,x0+.016f,x1-.016f,wu)*band(fz,z0+.016f,z1-.016f,wz);fr=max(fr,covr(fabsf(fu-.5f)*bay,.028f,fw)*(gl?0.6f:1.f));in=mix(in,V(.13f,.12f,.115f)*(wal*V(1.4f)+(lit?wc*V(.10f):V(0))),fr*(gl?.6f:1.f));
  c=mix(w,in,m);if(lit&&!gl){float ex=max(max(x0-fu,fu-x1)*bay,0.f),ez=max(max(z0-fz,fz-z1)*fh,0.f);c=c+wc*alb*V((1-m)*.10f*expf(-(ex*ex+ez*ez)/.10f));}
 }else c=avg;
 return mix(c,avg,lod);}
static float gAlt=0;
static V sky(V d){float z=max(d.z,0.f);float low=expf(-gAlt/15000);V c=mix(V(.020f,.021f,.034f),V(.0035f,.0050f,.0125f),powf(z,.45f))*V(.35f+.65f*low);c=c+V(.075f,.040f,.019f)*V(low*expf(-z*8));
 if(gMoon>0){float m=max(0.f,dot(d,mDir));c=c+(V(.007f,.024f,.074f)*V(1-.35f*z)+moonC*V(.045f*powf(m,18)+.20f*powf(m,160)+.35f*powf(m,900)))*V(gMoon);}
 if(d.z>.02f){V q=d*V(130);float f2;u32 id;float r=wor(q,f2,id);if(f01(hu(id+3))<.35f)c=c+V(.8f,.9f,1.f)*V(1.2f*expf(-r*r*900)*f01(hu(id+5))*ss(.02f,.3f,d.z)*(gMoon>0?.4f:1.f));}
 return c;}
static u32 rs(u32&s){s=hu(s+0x9E3779B9u);return s;}
static float gs1(u32&s){float a=max(1e-6f,f01(rs(s))),b=f01(rs(s));return sqrtf(-2*logf(a))*cosf(6.2832f*b);}
static V sea(V p,V d,float fw,u32&s,float cst){float sg=.045f;float a=cl(1-fw/3);float nx=a*(.10f*nz(p.x/6.3f,p.y/3.7f,gT*.4f)+.07f*nz(p.x/1.9f,p.y/1.3f,gT*.7f+9)),ny=a*(.12f*nz(p.x/5.7f,p.y/3.1f,gT*.4f+33)+.07f*nz(p.x/1.7f,p.y/1.2f,gT*.7f+5));const float nx0=nx,ny0=ny;nx+=sg*gs1(s)*(1.3f-a);ny+=sg*gs1(s)*(1.3f-a);V n=nrm(V(-nx,-ny,1));float c=max(.02f,-dot(d,n));V r=d+n*V(2*c);if(r.z<.01f)r.z=.01f;r=nrm(r);float F=.02f+.98f*powf(1-c,5);F=min(F,.75f);V R;
 Hit h;if(fw<60&&p.y>-GR&&trace(p,r,5000,h))R=facade(h,p+r*V(h.t),r,max(fw,2.f),true)*V(1.3f);else R=sky(r);
 V col=V(.0014f,.0032f,.0062f)+R*V(F);float dn=dens(p.x,p.y+900)+.25f*dens(p.x,p.y+2500);col=col+V(1.f,.58f,.26f)*V(.030f*dn*expf(cst/600.f));
 if(cst>-1500){float hr=hypotf(r.x,r.y);float tt=-cst*.9f;V q=p+V(r.x/hr,r.y/hr,0)*V(tt);float hh=r.z/hr*tt;Dis dd=dist(q.x,q.y+30);float s1=(q.x*.93f+q.y*.36f);float lp=powf(.5f+.5f*cosf(s1*6.2832f/30.f),6.f);float e=expf(-powf((hh-9)/9.f,2.f))*2.2f*lp+.5f*expf(-hh/16.f);col=col+lampc(dd.h)*V(e*(F+.03f)*2.4f*dens(q.x,q.y)*expf(cst/900.f)*ss(0.f,.35f,r.y/hr)*ss(14,5,fw));}
 if(gMoon>0){float G=0;const int K=10;for(int k=0;k<K;k++){float ax=nx0+1.25f*sg*gs1(s)*(1.3f-a),ay=ny0+1.25f*sg*gs1(s)*(1.3f-a);V nk=nrm(V(-ax,-ay,1));float ck=max(.02f,-dot(d,nk));V rk=d+nk*V(2*ck);if(rk.z<.01f)rk.z=.01f;rk=nrm(rk);float Fk=min(.02f+.98f*powf(1-ck,5),.75f),m=max(0.f,dot(rk,mDir));G+=(Fk+.02f)*(30*expf(-(1-m)*620)+.9f*expf(-(1-m)*110));}col=col+moonC*V(gMoon*G/K);} // 月光碎波取十个法线平均，不闪
 if(cst>-26)col=col+V(.10f,.09f,.075f)*V(.6f*dn*ss(-26,-2,cst)*(.5f+.5f*sinf(cst*.7f+4*nz(p.x/22,p.y/22,gT*.2f))));
 u32 q=h2(floorf(p.x/900),floorf(p.y/900),5);if(cst<-500&&f01(q)<.10f){float bx=(floorf(p.x/900)+.5f)*900,by=(floorf(p.y/900)+.5f)*900;float dd=hypotf(p.x-bx,p.y-by);col=col+V(1.f,.85f,.6f)*V(6*covr(dd,2.2f,fw)+.05f*expf(-dd/18));}
 return col;}
// ---------- 云
float ZB=1300,ZT=2900,CTH=.02f,CAX=0,CAY=0,CSL=1;bool HOLE=true;float CLR=0;D cam0;V cfw;D MP;
static float cden(V p,bool hi){float h=(p.z-ZB)/(ZT-ZB);if(h<0||h>1)return 0;float q=.62f*nz(p.x/3900+3.1f,p.y/3900+.4f,.7f)+.55f*nz(p.x/1500,p.y/1500,p.z/1300)+.10f;float pr=ss(0,.10f,h)*ss(1.05f,.35f,h);if(HOLE){float dx=p.x-0,dy=p.y-(YH-CSL*(p.z-HZ));float r2=(dx*dx+dy*dy*.6f);q-=.75f*expf(-r2/(620.f*620.f));}
 if(gMoon>0&&CLR>0){V a=p-V(0,YH,HZ);float il=1/sqrtf(dot(a,a));V m=nrm(mDir+V(-.085f,0,.035f));float c=dot(a,m)*il;q-=CLR*expf(-(1-c)*95.f);}
 float d=(q-CTH)*2.0f*pr;if(d<=-.05f)return 0;if(hi)d-=.42f*(.5f+.5f*fbm(p*V(1/330.f),4,.55f))*(1.1f-.4f*d);return cl(d*1.6f);}
static float cov2(float x,float y){float r=hypotf(x,y)/1000;float q=.62f*nz(x/3900+3.1f,y/3900+.4f,.7f)+.35f*nz(x/1500,y/1500,1.6f)+.10f-CTH-.1f;return cl(q*1.8f)*ss(150,60,r);}
static float hg(float c,float g){return (1-g*g)/powf(1+g*g-2*g*c,1.5f)*.0796f;}
static void clouds(D o,D d,double tmax,int N,u32 s,V&C,float&T,double*td){C=V(0);T=1;*td=1e18;double oz=o.z,dz=d.z;double t0,t1;if(fabs(dz)<1e-6)return;double a=(ZB-oz)/dz,b=(ZT-oz)/dz;t0=max(0.,min(a,b));t1=min(max(a,b),tmax);if(t1<=t0||t0>60000)return;t1=min(t1,t0+min(16000.,(ZT-ZB)*6.));double st=(t1-t0)/N,t=t0+st*f01(hu(s));V dv=tv(d);double acc=0;
 for(int i=0;i<N&&T>.02f;i++,t+=st){V p=tv(o+d*t);float dd=cden(p,true);if(dd<=0)continue;float sg=dd*.0095f;float h=(p.z-ZB)/(ZT-ZB);float glow=min(1.6f,lB.s((p.x+200e3f)/400e3f,(200e3f-p.y)/400e3f,5.2f)*1.5f+.55f*expf(-powf(hypotf(p.x,p.y-YH-1500)/5000,2.f)));float ab=cden(p+V(-60,40,190),false),be=cden(p-V(0,0,170),false);V L=V(1.f,.50f,.20f)*V(.34f*glow*expf(-h*2.0f)*expf(-be*1.5f)*(1-.4f*dd))+V(.020f,.027f,.047f)*V((.25f+1.5f*h)*expf(-ab*1.7f));
  if(gMoon>0){D q=MP-o-d*t;float ds=sqrt(dot(q,q));V ld=tv(q*(1./ds));float tau=0;float l=130;for(int k=0;k<4;k++){V z=p+ld*V(l*(k*k*.5f+.6f));if(l*(k*k*.5f+.6f)<ds)tau+=cden(z,k<2)*.0095f*l*(k+.6f);}float mu=dot(ld,dv);float ph=.75f*hg(mu,.72f)+.35f*hg(mu,-.15f)+.05f;float fo=min(4.5f,powf(2900/ds,2.f)+.12f);L=L+moonC*V(gMoon*1.9f*fo*ph*(.8f*expf(-tau)+.28f*expf(-tau*.22f)));L=L+V(.012f,.018f,.034f)*V(gMoon);}
  float a=1-expf(-sg*st);C=C+L*V(T*a);acc+=t*T*a;T*=1-a;}
 if(T<.999f)*td=acc/(1-T);
 if(oz>9000){float fa=1-(1-ss(60000,28000,t0))*ss(9000,25000,oz);C=C*V(fa);T=1-(1-T)*fa;}} // 从太空下来，云慢慢显出来，不一下子冒出来
// ---------- 大气与地球
// 太阳光斜着穿过大气的厚度，用 Christian Schüler 在 GPU Pro 3 里给的 Chapman 函数近似公式
static float chap(float X,float h,float c){float cc=sqrtf(X+h);if(c>=0)return cc/(cc*c+1)*expf(-h);float x0=sqrtf(max(0.f,1-c*c))*(X+h);float c0=sqrtf(x0);return 2*c0*expf(min(20.f,X-x0))-cc/(1-cc*c)*expf(-h);}
static const D CC={0,0,-R};
static bool sph(D o,D d,double r,double&a,double&b){D q=o-CC;double B=dot(q,d),c=dot(q,q)-r*r,h=B*B-c;if(h<0)return false;h=sqrt(h);a=-B-h;b=-B+h;return true;}
static V sunT(float hs,float c,float aS){float Xr=R/(8000*aS);V br=V(5.8e-6f,13.5e-6f,33.1e-6f)*V(8000);float o=chap(Xr,hs,c);return vexp(br*V(-o)-V(.03f)*V(o));}
static V atmos(D o,D d,double ta,double tb,V sun,float aS,V&Tr){const int N=14;V S(0);double st=(tb-ta)/N;V od(0);V br=V(5.8e-6f,13.5e-6f,33.1e-6f)*V(1/aS);float bm=4e-6f/aS;float mu=dot(tv(d),sun);float pr=.0597f*(1+mu*mu),pm=hg(mu,.76f);for(int i=0;i<N;i++){D p=o+d*(ta+st*(i+.5));D q=p-CC;double r=sqrt(dot(q,q));float h=(r-R)/(8000*aS);h=max(h,0.f);float c=dot(tv(q*(1/r)),sun);float dr=expf(-h),dm=expf(-h*4);V e=(br*V(dr)+V(bm*dm*1.1f))*V(st);od=od+e;V Ts=sunT(h,c,aS);S=S+Ts*vexp(od*V(-1.f)+e*V(.5f))*(br*V(dr*pr*1.6f)+V(bm*dm*pm))*V(st);}Tr=vexp(od*V(-1.f));return S;}
static V magma(V n,float mu,float T){ // 岩浆球
 V w=n*V(2.2f);V q=n+V(.16f)*V(fbm(w+V(3,1,7),4),fbm(w+V(11,5,2),4),fbm(w+V(1,9,4),4));float f2;u32 id;float a=wor(q*V(3.1f),f2,id);float e1=f2-a;u32 i2;float g2;float b=wor(q*V(8.5f)+V(5),g2,i2);float e2=g2-b;float big=fbm(n*V(1.7f)+V(4,2,T*.2f),4);float fine=fbm(q*V(22),4,.6f);
 float wd=cl(.55f+1.1f*fbm(n*V(2.6f)+V(9),3));float hot=(.30f+.75f*wd)*expf(-e1*(26-15*wd))+.34f*expf(-e2*15)*cl(big*1.3f+.42f)+.95f*ss(.20f,.62f,big+.20f*fine)*(1-.5f*cl(e1*1.6f));float pl=f01(hu(id+2));float cr=ss(-.55f,.75f,fine+.5f*(pl-.5f));hot*=.72f+.55f*cl(fine+.5f);hot=cl(hot+.07f*pl*pl*cl(1-e1*1.2f)+.02f);
 V c=V(3.0f,.40f,.028f)*V(powf(hot,1.7f)*1.35f)+V(3.6f,1.75f,.30f)*V(powf(cl(hot-.45f)*1.75f,2.2f))+V(2.2f,1.9f,1.2f)*V(powf(cl(hot-.86f)*5,2.f)*.6f);c=c+V(.022f,.014f,.012f)*V(.35f+1.1f*cr*cr)*V(.3f+1.2f*mu);c=c+V(1.3f,.20f,.016f)*V(powf(1-mu,2.6f)*.60f);return c;}
static float cellRev(V E,float k,float a){float q=.5f+.55f*fbm(E*V(3.1f)+V(2,7,1),4,.55f)+.10f*fbm(E*V(17),3);return ss(q-.10f,q+.10f,-.12f+1.24f*k)*a+(k>=1?1-a:0);}
struct F{int W,H,spp;D o,f,u;float fov,aS,cS,lk,melt,near;V sun;float sunI;int steps;Tex*lay;Tex*dep;};
static V earthSurf(D pg,V n,V d,float fw,const F&f){V E=ecef(td(n));float u=atan2f(E.y,E.x)/(2*M_PI)+.5f,v=.5f-asinf(cl(E.z,-1,1))/M_PI;
 double th=atan2(sqrt(pg.x*pg.x+pg.y*pg.y),pg.z+R);double rr=th*R,k=rr/max(1e-6,sqrt(pg.x*pg.x+pg.y*pg.y));float x=pg.x*k,y=pg.y*k;
 float sd,L=0;bool nearC=rr<100000&&fw<700;
 float gA=1.5f,gB=1.35f;
 if(rr<195e3){sd=sB.cub((x+200e3f)/400e3f,(200e3f-y)/400e3f,false);float lb=lB.s((x+200e3f)/400e3f,(200e3f-y)/400e3f,log2f(max(1.f,fw/98))),la=lA.s((x+1500e3f)/3e6f,(1500e3f-y)/3e6f,log2f(max(1.f,fw/732)));L=mix(gB*lb,gA*la,max(ss(140e3,195e3,rr),ss(900,2600,fw)));}
 else if(rr<1490e3){sd=sA.cub((x+1500e3f)/3e6f,(1500e3f-y)/3e6f,false);float la=lA.s((x+1500e3f)/3e6f,(1500e3f-y)/3e6f,log2f(max(1.f,fw/732)));float g=Tli.geo(u,v);g=max(0.f,g-.03f)*3.0f;L=mix(gA*la,g,max(ss(1100e3,1490e3,rr),ss(9000,22000,fw)));}
 else{sd=Tsdf.cub(u,v,true)*4886;float g=max(0.f,Tli.geo(u,v)-.03f)*3.0f;if(fw<15000){float s=.4f+1.5f*cl(.5f+nz(E.x*900,E.y*900,E.z*900)+.6f*nz(E.x*2100,E.y*2100,E.z*2100));g*=mix(s,1.f,ss(5000,15000,fw));}L=g;}
 if(rr<1490e3&&fw>9000){float s2=Tsdf.cub(u,v,true)*4886;sd=mix(sd,s2,ss(9000,16000,fw));}
 float land=cl(sd/max(fw,60.f)+.5f);if(gLand<1){float e0=Tel.geo(u,v);float th=mix(6200.f,-60.f,powf(gLand,.55f))+900*(1-gLand)*fbm(E*V(9),4);float r=ss(th-140,th+260,e0);land*=gLand>.98f?mix(r,1.f,(gLand-.98f)*50):r;}float ndl=dot(n,f.sun);
 V c(0);float night=ss(.06f,-.12f,ndl);
 // 白天
 if(ndl>-.25f){float el=Tel.geo(u,v);V day(Tday.geo(u,v,0),Tday.geo(u,v,1),Tday.geo(u,v,2));day=V(powf(day.x,2.0f),powf(day.y,2.0f),powf(day.z,2.05f))*V(1.45f);{float l=lum(day);day=V(l)+(day-V(l))*V(1.35f);day=V(max(0.f,day.x),max(0.f,day.y),max(0.f,day.z));}float du=1.f/8192,dv=1.f/4096;float cz=max(.15f,sqrtf(1-E.z*E.z));float gx=(Tel.geo(u+du,v)-Tel.geo(u-du,v))/(9772*cz),gy=(Tel.geo(u,v-dv)-Tel.geo(u,v+dv))/9772;V ee=nrm(V(-E.y,E.x,0)),nn=V(ee.y*0-E.z*ee.y,E.z*ee.x,E.x*ee.y-E.y*ee.x);nn=V(-E.z*ee.y*1.f,E.z*ee.x,0);nn=nrm(V(0,0,1)-E*V(E.z));V sE=ecef(td(f.sun));float rel=1-9.f*(gx*dot(ee,sE)+gy*dot(nn,sE))/max(.35f,ndl+.25f);rel=el>0?cl(rel,.35f,1.9f):1;
  float dep=cl(-el/4500);V oc=mix(V(.018f,.120f,.150f),V(.0035f,.020f,.070f),powf(dep,.33f));if(el>-1)oc=V(.020f,.115f,.150f);V alb=mix(oc,day*V(rel),land);float hs=0;V Ts=sunT(hs,ndl,f.aS);float dl=max(0.f,ndl);
  // 云影：沿太阳方向错开取云
  V tS=f.sun-n*V(ndl);D q=td(n+tS*V(f.cS/max(.2f,ndl+.15f)));q=nrm(q);float cu,cv;lonlat(q,cu,cv);float cs=mCl.s(cu,cv,log2f(max(1.f,fw/4886)));cs=ss(.10f,.65f,cs);c=alb*Ts*V(f.sunI*dl*(1-.72f*cs))+alb*V(.05f,.08f,.14f)*V(f.sunI*.25f*ss(-.12f,.2f,ndl));
  // 海面太阳光斑
  V hv=nrm(f.sun-d);float nh=dot(n,hv),a2=.032f;float dd=1.6f*a2/(3.1416f*powf(nh*nh*(a2-1)+1,2));float vh=max(0.f,dot(hv,f.sun));float Fr=.02f+.98f*powf(1-vh,5);c=c+Ts*V((1-land)*(1-.85f*cs)*f.sunI*dd*Fr*.40f*ss(0,.15f,dl)*3.1416f*.25f);}
 V alb2=mix(V(.0032f,.0065f,.0135f),V(.0085f,.0100f,.0130f),land);if(gMoon>0)alb2=alb2*V(1+.9f*gMoon);c=c+alb2*V(night);
 // 夜灯
 if(gLit<1){float q=.5f+.42f*fbm(E*V(4.2f)+V(5,1,3),3)+.22f*(f01(h2(floorf(E.x*46),floorf(E.y*46),(int)floorf(E.z*46)+77))-.5f);float r=ss(q-.05f,q+.03f,-.06f+1.14f*gLit);float fl=ss(q-.02f,q+.03f,-.06f+1.14f*gLit)*ss(q+.20f,q+.03f,-.06f+1.14f*gLit);L*=r*(1+.9f*fl);}
 V lc=mix(V(1.f,.52f,.18f),V(1.f,.80f,.55f),ss(.4f,1.6f,L));V city=lc*V(powf(max(L,0.f),1.12f)*f.lk*night);
 if(nearC){float cst;V p(x,y,0);V g=ground(x,y,fw,cst);float w=ss(95000,60000,rr)*ss(700,150,fw);w=max(w,ss(23000,12000,rr)*ss(700,300,fw));if(cst>0){{float hk=ss(25,220,fw);V g2=mix(g,lc*V(0)+V(1.f,.60f,.26f)*V(lum(g)*2.6f),hk*.75f)*V(1+1.6f*hk);city=mix(city,g2,w);}c=c*V(1-w);}else{city=city*V(1-w);}}
 return c+city;}
static float gcov(float u,float v,V E,float fw){float c=fw>9000?mCl.s(u,v,log2f(max(1.f,fw/4886))):mCl.l[0].cub(u,v,true);{float w1=fbm(E*V(7),4,.55f),n=fbm(E*V(46),5,.62f);c+=.16f*ss(-.15f,.55f,w1)*ss(-.05f,.45f,n)+.16f*n*cl(c*3.5f);}if(fw<20000){float n=fbm(E*V(260),4,.6f);c+=.12f*n*ss(20000,8000,fw)*cl(c*4);if(fw<4000)c+=.14f*fbm(E*V(1400),4,.6f)*cl(c*4)*ss(4000,1500,fw);}float o=powf(ss(.03f,.80f,c),1.15f);if(gCld<1){float q=.5f+.5f*fbm(E*V(3.3f)+V(1,4,2),4);o=ss(1-gCld,1.05f-.35f*gCld+.0f,o+.35f*gCld*q)*o;o*=ss(0,.15f,gCld);}return o;}
static void pix(const F&f,int X,int Y,float*out,double s,D rt,D up,D fw3){
 const double OZ=[&]{D q=f.o-CC;double a=sqrt(dot(q,q))-R;return a>1e6?a:f.o.z;}();
 V C(0);float A=0;int n=f.spp;double pa=2*s/f.H;u32 seed=h2(X,Y,(u32)(gT*24+.5)*31+7);
 // 云每像素走一次
 V cC(0);float cT=1;double cd=1e18,tmn=0;int tcn=0;
 float layA=0;V layC(0);double layD=1e18;V fC(0);float fT=1;double fd;if(f.lay){int i=0;layA=f.lay->at(X,Y,3);layC=V(f.lay->at(X,Y,0),f.lay->at(X,Y,1),f.lay->at(X,Y,2));layD=f.dep->at(X,Y);(void)i;if(layA>0){double px=((X+.5)/f.W*2-1)*s*f.W/f.H,py=(1-(Y+.5)/f.H*2)*s;D d=nrm(fw3+rt*px+up*py);clouds(f.o,d,layD,f.steps,seed,fC,fT,&fd);}}
 for(int j=0;j<n;j++)for(int i=0;i<n;i++){u32 rn=hu(seed+j*n+i+1);double px=((X+(i+f01(rn))/n)/f.W*2-1)*s*f.W/f.H,py=(1-(Y+(j+f01(hu(rn+9)))/n)/f.H*2)*s;D d=nrm(fw3+rt*px+up*py);V dv=tv(d);V c(0);float al=0;double ta,tb,ga,gb;double Ra=R+8000*f.aS*7;u32 rng=rn;
  bool hg=sph(f.o,d,R,ga,gb)&&gb>0;if(ga<0)ga=0;bool ha=sph(f.o,d,Ra,ta,tb)&&tb>0;ta=max(0.,ta);
  if(f.melt>0){if(hg){D p=f.o+d*ga;V nn=tv(nrm(p-CC));c=magma(ecef(td(nn)),max(0.f,-dot(nn,dv)),gT);al=1;}else{D q=f.o-CC;double B=-dot(q,d);double m=sqrt(max(0.,dot(q,q)-B*B))/R-1;c=V(1.5f,.36f,.05f)*V(.55f*expf(-m*9)+.10f*expf(-m*2.5f));al=cl(.25f*expf(-m*22));}C=C+c;A+=al;continue;}
  Hit h;bool bh=false;V bc;double tg=hg?ga:1e18;float dist2=0;V Tr(1);
  if(f.near>0&&OZ<1e6){ // 近处：平地+楼
   double zz=f.o.z;double te=zz>HMAX?(HMAX-zz)/d.z:0;if(te>=0&&te<9e4&&(zz<HMAX||d.z<0)){D e=f.o+d*te;D nz0=nrm(e-CC);double alt=0;(void)alt;D en=e;double rh=sqrt(e.x*e.x+e.y*e.y);if(zz>HMAX){en.z=HMAX;}V dl=dv;if(rh>2000){dl.z=dot(d,nz0);}if(trace(tv(en),dl,30000,h)){double t=te+h.t;float fww=t*pa*1.15f;bc=facade(h,tv(en)+dl*V(h.t),dl,fww,false);float bl2=ss(22,9,fww);bh=true;dist2=t;if(bl2<1){V g0;float cst;const B&b=bl[h.b];g0=ground(b.cx,b.cy,fww,cst);bc=mix(g0,bc,bl2);}c=bc;al=1;tg=t;}}}
  if(!bh&&hg){D p=f.o+d*ga;D nn=nrm(p-CC);float cosn=max(.03f,-dot(tv(nn),dv));float fw=ga*pa/powf(cosn,.6f);dist2=ga;al=1;
   bool lo=f.near>0&&OZ<1e6&&fw<120&&fabs(p.x)<40000&&fabs(p.y)<40000;
   if(lo){float cst=coast(p.x,p.y);if(cst<0){c=sea(V(p.x,p.y,0),dv,fw,rng,cst);float kf=max(ss(40,112,fw),max(ss(38e3,68e3,f.o.z),ss(26e3,39e3,max(fabs(p.x),fabs(p.y)))));if(kf>0)c=mix(c,earthSurf(p,tv(nn),dv,fw,f),kf);}else{c=earthSurf(p,tv(nn),dv,fw,f);if(gMoon>0){Hit sh;if(trace(V(p.x,p.y,.05f),mDir,900,sh))c=c*V(.72f);}}}
   else{c=earthSurf(p,tv(nn),dv,fw,f);}
   if((f.near<=0||OZ>1e6)||fw>40){ // 远处的云：球壳
    double sa,sb;double hc=mix(2200,9000,ss(2e4,2e6,ga));if(sph(f.o,d,R+hc,sa,sb)&&sa>0){D q=f.o+d*sa;D qn=nrm(q-CC);float u,v;lonlat(qn,u,v);V E=ecef(qn);float cc=gcov(u,v,E,fw);float loc=0;double rr=sqrt(q.x*q.x+q.y*q.y);if(rr<160e3&&q.z>-3e6&&fw<2500)loc=cov2(q.x,q.y)*ss(2500,900,fw);float w=f.steps>0?ss(40,110,fw):1;loc*=w;
      float ndl=dot(tv(qn),f.sun);V Ts=sunT(.6f,ndl,f.aS);V tS=f.sun-tv(qn)*V(ndl);float u2,v2;lonlat(nrm(qn+td(tS*V(.006f))),u2,v2);float c2=gcov(u2,v2,E,max(fw,5000.f));float rel=cl(.92f+1.5f*(cc-c2),.45f,1.35f);
      V lit=Ts*V(f.sunI*1.02f*rel*(.10f+1.15f*cl(ndl*1.25f+.02f))*ss(-.13f,.12f,ndl));float nt=ss(.05f,-.12f,ndl);lit=lit+V(.0120f,.0155f,.0260f)*V(nt);float Lb=0;if(rr<1400e3&&q.z>-3e6){float x=q.x,y=q.y;Lb=lA.s((x+1500e3f)/3e6f,(1500e3f-y)/3e6f,max(4.5f,log2f(fw/732)));}else Lb=max(0.f,Tli.geo(u,v)-.03f)*1.2f;lit=lit+V(1.f,.55f,.24f)*V(nt*.17f*Lb*f.lk);
      float op=.94f*cc;op=1-(1-op)*(1-.8f*loc);c=c*V(1-op)+lit*V(op);}}
  }
  if(!hg&&!bh){if(OZ<3e5){c=sky(dv)*V(ss(3e5,5e4,OZ));al=1;}}
  // 低空雾
  float wA=ss(34000,66000,OZ);V c0=c; // 大气和低空雾交叉着换，不在一帧里切
  if(OZ<66000&&al>0){double tt=min(tg,3e5);float Hf=900;float z0=f.o.z,dz=d.z;float od;float bt=1.f/26000;if(fabsf(dz)<1e-4)od=bt*tt*expf(-z0/Hf);else od=bt*Hf/dz*(expf(-z0/Hf)-expf(-max(0.f,min((float)(z0+dz*tt),60000.f))/Hf));od=fabsf(od);float T=expf(-od);V hz=V(.040f,.025f,.017f)+V(.008f,.013f,.026f)+(gMoon>0?V(.006f,.016f,.036f)*V(gMoon):V(0));if(gMoon>0)hz=hz*V(1-.35f*gMoon);if(tg<1e17)c=mix(c0,c*V(T)+hz*V(1-T),1-wA);}
  // 大气
  if(ha&&OZ>34000){double t1=min(tb,tg<1e17?tg:1e18);if(t1>ta){D m=f.o+d*((ta+t1)*.5);bool sunny=OZ>4e5||dot(tv(nrm(m-CC)),f.sun)>-.25f;if(sunny){V S=atmos(f.o,d,ta,t1,f.sun,f.aS,Tr);c=mix(c,c*Tr+S*V(f.sunI*3.1416f*1.15f*(hg?.40f:1.f)),wA);if(!hg)al=max(al,cl(lum(S)*3));}
    // 夜侧也留一圈很淡的气辉
    if(!hg&&OZ>1e5){D q=f.o-CC;double B=-dot(q,d);double m2=(sqrt(max(0.,dot(q,q)-B*B))-R)/(8000*f.aS);c=c+V(.010f,.024f,.045f)*V(1.3f*expf(-m2*.9f));}}}
  if(gForm>0){float heat=(1-gCool);
   if(hg){D p=f.o+d*ga;V nn=tv(nrm(p-CC));V E=ecef(td(nn));float mu=max(0.f,-dot(nn,dv));float ndl=max(0.f,dot(nn,f.sun));
    if(gSea<1){float ht=cl(heat*1.35f+.25f*heat*fbm(E*V(3.7f),4));V m=magma(E,mu,gT);float l0=lum(m);m=m*V(powf(ht,1.25f)*mix(.55f,1.f,ht));if(ht<1)m=m*mix(V(1.f,.55f,.35f),V(1.f),ht);(void)l0;
     float r1=fbm(E*V(14),5,.6f),r2=fbm(E*V(5),4);V crust=V(.105f,.082f,.070f)*V(.55f+.75f*cl(.5f+r1))*V(f.sunI*(.10f+1.25f*ndl))*V(cl(1-ht));m=m+crust;
     float u,v;lonlat(nn.x*0+1>0?nrm(p-CC):D{0,0,1},u,v);float el=Tel.geo(u,v)/9000.f*.55f+.28f*fbm(E*V(4.3f)+V(7),5,.55f)+.04f*r1;float lev=mix(-.75f,.80f,gSea);float w=ss(el-.012f,el+.012f,lev);
     c=mix(m,c,w);float ed=expf(-powf((lev-el)/.055f,2.f));float pf=cl(.55f+.9f*fbm(E*V(11)+V(0,0,gT*.8f),5,.6f));c=c+V(.90f,.94f,1.f)*V(ed*pf*(.16f+.75f*ndl)*ss(0,.06f,gSea)*ss(1,.86f,gSea)*.85f)+V(1.6f,.34f,.05f)*V(ed*.35f*heat);
     c=c+V(1.3f,.20f,.016f)*V(powf(1-mu,3.f)*.30f*heat);}
    if(gMg<1){float k=cellRev(E,gMg,1);float e=k*(1-k)*4;float gl0=heat*gMg*(1-k);c=c*V(k)+V(5.f,1.9f,.42f)*V(e*.55f)+V(1.5f,.42f,.07f)*V(gl0*(.22f+1.5f*powf(cl(.5f+.9f*fbm(E*V(4)+V(0,0,gT),5,.6f)),2.2f)));al*=cl(k+.5f*e+.3f*gl0);}
   }else{D q=f.o-CC;double B=-dot(q,d);float m=sqrt(max(0.,dot(q,q)-B*B))/R-1;float g=heat*gMg;V hc=V(1.5f,.36f,.05f)*V((.55f*expf(-m*9)+.10f*expf(-m*2.5f))*g);float aa=.25f*expf(-m*22)*g;c=c*V(gSea<1?gSea*gSea:1.f)+hc;al=max(al*(gSea<1?gSea*gSea:1.f),cl(aa));}
  }
  C=C+c;A+=al;tmn+=min(tg,1e9);tcn++;}
 {double px=((X+.5)/f.W*2-1)*s*f.W/f.H,py=(1-(Y+.5)/f.H*2)*s;D d=nrm(fw3+rt*px+up*py);if(f.steps>0&&f.melt<=0)clouds(f.o,d,tcn?tmn/tcn:1e9,f.steps,seed,cC,cT,&cd);}
 float k=1.f/(n*n);C=C*V(k);A*=k;
 V r=cC+C*V(cT);if(layA>0){V bg=C;float cTf=fT;V back=cC;float bT=cT; // 云前半+手+云后半
  float bt=bT/max(cTf,1e-3f);bt=min(bt,1.f);V bk=(back-fC)*V(1/max(cTf,1e-3f));bk=V(max(0.f,bk.x),max(0.f,bk.y),max(0.f,bk.z));V beh=bk+bg*V(bt);r=fC+(layC+beh*V(1-layA))*V(cTf);}
 out[0]=r.x;out[1]=r.y;out[2]=r.z;out[3]=max(A,1-cT);}
int main(int c,char**v){string bd=v[1];LAT0=atof(v[2])*M_PI/180;LON0=atof(v[3])*M_PI/180;eX={-sin(LON0),cos(LON0),0};eZ={cos(LAT0)*cos(LON0),cos(LAT0)*sin(LON0),sin(LAT0)};eY=crs(eZ,eX);
 N3.resize(NN*NN*NN);for(int i=0;i<(int)N3.size();i++)N3[i]=f01(hu(i+12345))*2-1;
 Tday.load(bd+"/day.npy");Tsdf.load(bd+"/gsdf.npy");Tel.load(bd+"/gelev.npy");Tcl.load(bd+"/gcloud.npy");Tli.load(bd+"/glight.npy");sA.load(bd+"/sdfA.npy");sB.load(bd+"/sdfB.npy");{Tex a,b;a.load(bd+"/litA.npy");b.load(bd+"/litB.npy");lA.make(a);lB.make(b);mCl.make(Tcl);}
 if(c>5)plate.load(v[5]);build();
 if(string(v[4])=="info"){printf("%f\n",YH);return 0;}
 ifstream is(v[4]);string line;while(getline(is,line)){if(line.empty())continue;P p;stringstream ss2(line);string tk;while(ss2>>tk){auto e=tk.find('=');string k=tk.substr(0,e);stringstream vs(tk.substr(e+1));string x;vector<double>a;if(k=="out"||k=="lay"||k=="dep"){p.m["_"+k]={0};p.m[k+":"+tk.substr(e+1)]={0};continue;}while(getline(vs,x,','))a.push_back(atof(x.c_str()));p.m[k]=a;}
  auto str=[&](string k){for(auto&q:p.m)if(q.first.rfind(k+":",0)==0)return q.first.substr(k.size()+1);return string();};string out=str("out");if(FILE*t=fopen(out.c_str(),"rb")){fclose(t);if(!p.g("force"))continue;}
  F f;f.W=p.g("w",1920);f.H=p.g("h",1080);f.spp=p.g("spp",2);f.o=p.v("o");f.f=p.v("f");f.u=p.v("u",{0,0,1});f.fov=p.g("fov",30);f.aS=p.g("as",1);f.cS=p.g("cs",.004);f.lk=p.g("lk",1);f.melt=p.g("melt");f.sunI=p.g("suni",1.6);f.steps=p.g("steps",0);f.lay=nullptr;Tex la,de;if(p.m.count("_lay")){la.load(str("lay"));de.load(str("dep"));f.lay=&la;f.dep=&de;}
  gT=p.g("t");gMoon=p.g("moon");ZB=p.g("zb",1300);ZT=p.g("zt",2900);CTH=p.g("cth",.02);CSL=p.g("csl",1);HOLE=p.g("hole",1)>0;gForm=p.g("form",0);gMg=p.g("mg",1);gCool=p.g("cool",1);gSea=p.g("sea",1);gLand=p.g("land",1);gCld=p.g("cld",1);gLit=p.g("lit",1);KZ=p.g("kz",0);MP=p.v("mp",{0,-4000,2500});if(gMoon>0)mDir=tv(nrm(MP-D{0,YH,HZ}));CLR=p.g("clr",0);KW=p.g("kw",2.6);KH=p.g("kh",1.4625);
  double sl=p.g("sun",230)*M_PI/180,sb=p.g("sun",8,1)*M_PI/180;D se={cos(sb)*cos(sl),cos(sb)*sin(sl),sin(sb)};f.sun=V(dot(se,eX),dot(se,eY),dot(se,eZ));
  f.near=(f.o.z<70000&&f.o.z>0)?1:0;gAlt=max(0.,f.o.z);D fw=nrm(f.f),rt=nrm(crs(fw,f.u)),up=crs(rt,fw);double s=tan(f.fov*M_PI/360);vector<float>im((size_t)f.W*f.H*4);double t0=omp_get_wtime();
  #pragma omp parallel for schedule(dynamic,4)
  for(int y=0;y<f.H;y++)for(int x=0;x<f.W;x++)pix(f,x,y,&im[((size_t)y*f.W+x)*4],s,rt,up,fw);
  FILE*o=fopen((out+".tmp").c_str(),"wb");char hd[128];int n=snprintf(hd+10,118,"{'descr': '<f4', 'fortran_order': False, 'shape': (%d, %d, 4), }",f.H,f.W);memset(hd+10+n,' ',118-n);hd[127]='\n';memcpy(hd,"\x93NUMPY\x01\x00",8);hd[8]=118;hd[9]=0;fwrite(hd,1,128,o);fwrite(im.data(),4,im.size(),o);fclose(o);rename((out+".tmp").c_str(),out.c_str());fprintf(stderr,"%s %.2fs\n",out.c_str(),omp_get_wtime()-t0);}
}
