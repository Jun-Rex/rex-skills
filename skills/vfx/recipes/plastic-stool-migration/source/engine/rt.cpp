// 塑料凳专用光线追踪：Embree 4.3，薄透镜、快门运动模糊、体积尘土(视锥体素)、一次间接反弹。
#include <embree4/rtcore.h>
#include <omp.h>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <vector>
#include <algorithm>
#include <xmmintrin.h>
#include <pmmintrin.h>
typedef float F;
struct V{F x,y,z;V(F a=0):x(a),y(a),z(a){}V(F a,F b,F c):x(a),y(b),z(c){}};
static inline V operator+(V a,V b){return V(a.x+b.x,a.y+b.y,a.z+b.z);} static inline V operator-(V a,V b){return V(a.x-b.x,a.y-b.y,a.z-b.z);}
static inline V operator*(V a,V b){return V(a.x*b.x,a.y*b.y,a.z*b.z);} static inline V operator*(V a,F s){return V(a.x*s,a.y*s,a.z*s);} static inline V operator*(F s,V a){return a*s;}
static inline F dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} static inline V cross(V a,V b){return V(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
static inline V norm(V a){F l=dot(a,a);return l>0?a*(1.f/sqrtf(l)):V(0,0,1);} static inline V mix(V a,V b,F t){return a+(b-a)*t;} static inline F mix(F a,F b,F t){return a+(b-a)*t;}
static inline F cl(F x,F a=0,F b=1){return x<a?a:(x>b?b:x);} static inline F ss(F a,F b,F x){F t=cl((x-a)/(b-a));return t*t*(3-2*t);}
static inline uint32_t hs(uint32_t x){x^=x>>16;x*=0x7feb352dU;x^=x>>15;x*=0x846ca68bU;x^=x>>16;return x;}
static inline F hf(uint32_t x){return (hs(x)>>8)*(1.f/16777216.f);}
static inline F h3(int x,int y,int z){return hf((uint32_t)x*73856093u^(uint32_t)y*19349663u^(uint32_t)z*83492791u);}
static F noise(V p){int x=(int)floorf(p.x),y=(int)floorf(p.y),z=(int)floorf(p.z);F u=p.x-x,v=p.y-y,w=p.z-z;u=u*u*(3-2*u);v=v*v*(3-2*v);w=w*w*(3-2*w);
 return mix(mix(mix(h3(x,y,z),h3(x+1,y,z),u),mix(h3(x,y+1,z),h3(x+1,y+1,z),u),v),mix(mix(h3(x,y,z+1),h3(x+1,y,z+1),u),mix(h3(x,y+1,z+1),h3(x+1,y+1,z+1),u),v),w);}
static F fbm(V p,int o){F a=.5,s=0,n=0;for(int i=0;i<o;i++){s+=a*noise(p);n+=a;a*=.5;p=p*2.03f+V(17.1f,9.2f,5.3f);}return s/n;}
struct Mesh{RTCScene sc;std::vector<F>v;std::vector<unsigned>f;std::vector<F>n;std::vector<int>mat;std::vector<F>at;bool dyn;};
struct Batch{Mesh*m;const F*M0,*M1,*col,*wear,*dirt,*seed;};
enum{CX0=0,CX1=3,LK0=6,LK1=9,FOV=12,FOCUS,LENSR,ROLL,SUN=16,SUNC=19,SUNSZ=22,ZEN=23,HOR=26,GLO=29,GPOW=32,CLOUD=33,AMB=34,FOGD=35,FOGH=36,FOGC=37,FOGG=40,DEXT=41,DH=45,DCOL=46,DNOI=49,DWX=50,DWY=51,DSIG=52,CZ0=53,CZ1,CCOV,CSIG,WAMP=57,WSCL,WFX,WFY,FEXT=61,FARD=65,TIME=66,ROLL1=67,WCOL=68,NPAR=80};
struct Ctx{RTCDevice dev;std::vector<Mesh*>meshes;std::vector<Mesh*>dyn;std::vector<Batch>b;
 const F*P;const F*dust;int dnx,dny;const F*foam;int fnx,fny;RTCScene top;std::vector<F>fx;int nx,ny,nz;F zn,zf;V sunT_unused;};
struct Hit{F t;V p,ng,ns,lp;int mat;const Batch*b;int i;F a0,a1;};
static V g3(const F*p){return V(p[0],p[1],p[2]);}
static V sky(const Ctx&c,V d,bool disc,bool wide=false){const F*P=c.P;F z=std::max(d.z,0.f);V s=g3(P+SUN);V col=mix(g3(P+HOR),g3(P+ZEN),1-expf(-z*3.2f));F co=std::max(dot(d,s),0.f);
 F gl=.55f*powf(co,P[GPOW])+(wide?0:1.6f*powf(co,P[GPOW]*14))+(disc?5.f*powf(co,P[GPOW]*160):0);
 if(P[CLOUD]>0&&d.z>0.004f){F k=1.f/(d.z+.09f);V q(d.x*k*1.1f,d.y*k*1.1f,3.7f+P[TIME]*.004f);V q2(q.x*.45f+q.y*.2f,q.y*1.9f-q.x*.5f,q.z);F n=fbm(q2*1.3f,5);F m=ss(1-P[CLOUD]*.75f-.12f,1.12f-P[CLOUD]*.5f,n+.12f)*ss(0.004f,.09f,d.z);col=mix(col,g3(P+HOR)*1.15f+g3(P+GLO)*(.35f+.8f*powf(co,3)),m*.75f);gl*=1-.35f*m;}
 col=col+g3(P+GLO)*gl; if(d.z<0){col=mix(col,g3(P+HOR)*.35f,cl(-d.z*12));} if(disc&&co>cosf(P[SUNSZ]*.5f))col=col+g3(P+SUNC)*9.f; return col;}
static F gridAt(const F*g,int nx,int ny,const F*e,F x,F y){F u=(x-e[0])/(e[2]-e[0])*nx-.5f,v=(y-e[1])/(e[3]-e[1])*ny-.5f;if(u<0||v<0||u>=nx-1||v>=ny-1)return 0;int i=(int)u,j=(int)v;u-=i;v-=j;const F*q=g+j*nx+i;return mix(mix(q[0],q[1],u),mix(q[nx],q[nx+1],u),v);}
static F dustD(const Ctx&c,V p,int o){const F*P=c.P;F r=0;if(c.dust&&p.z<P[DH]*5&&p.z>-3){F g=gridAt(c.dust,c.dnx,c.dny,P+DEXT,p.x,p.y);if(g>.002f){F t=P[TIME];V q((p.x-P[DWX]*t)/P[DNOI],(p.y-P[DWY]*t)/P[DNOI],p.z/P[DNOI]*1.2f-t*.35f);F n=fbm(q,o);F hh=std::max(p.z,0.f)/P[DH];F prof=expf(-hh*hh*.9f)*ss(0,1,g*1.25f+n*.9f-hh*.35f-.35f);r+=P[DSIG]*g*prof*(.25f+2.2f*ss(.32f,.72f,n));}}
 return r;}
static F cloudD(const Ctx&c,V p,int o){const F*P=c.P;if(P[CSIG]<=0||p.z<P[CZ0]||p.z>P[CZ1])return 0;F tp=.30f+.95f*ss(.25f,.8f,fbm(V(p.x*.0042f+P[TIME]*.012f,p.y*.0042f,7.7f),3));F h=(p.z-P[CZ0])/((P[CZ1]-P[CZ0])*tp);if(h>1)return 0;V q(p.x*.0065f+P[TIME]*.02f,p.y*.0065f,p.z*.009f);F n=fbm(q,o);F pr=ss(0,.18f,h)*(1-ss(.45f,1.f,h));F d=ss(1-P[CCOV],1.25f-P[CCOV],n*.75f+pr*.42f);return P[CSIG]*d*ss(0,.12f,h);}
static void basis(const F*P,F tm,V&o,V&r,V&u,V&f){o=mix(g3(P+CX0),g3(P+CX1),tm);V l=mix(g3(P+LK0),g3(P+LK1),tm);f=norm(l-o);r=norm(cross(f,V(0,0,1)));u=cross(r,f);F a=mix(P[ROLL],P[ROLL1],tm),ca=cosf(a),sa=sinf(a);V r2=r*ca+u*sa,u2=u*ca-r*sa;r=r2;u=u2;}
static F hg(F c,F g){return (1-g*g)/powf(1+g*g-2*g*c,1.5f);}
static void froxels(Ctx&c,int w,int h){const F*P=c.P;c.nx=200;c.ny=std::max(16,200*h/w);c.nz=88;c.zn=.6f;c.zf=P[FARD];c.fx.assign((size_t)(c.nx+1)*(c.ny+1)*(c.nz+1)*5,0);V o,r,u,f;basis(P,.5f,o,r,u,f);F tx=tanf(P[FOV]*.5f),ty=tx*h/w;V s=g3(P+SUN);bool cl_=P[CSIG]>0;
 #pragma omp parallel for schedule(dynamic,2)
 for(int j=0;j<=c.ny;j++){_MM_SET_FLUSH_ZERO_MODE(_MM_FLUSH_ZERO_ON);for(int i=0;i<=c.nx;i++){V d0=f+r*((2.f*i/c.nx-1)*tx)+u*((1-2.f*j/c.ny)*ty);F il=sqrtf(dot(d0,d0));V d=d0*(1/il);F co=dot(d,s);V fogS=sky(c,V(d.x,d.y,cl(d.z,.01f,.05f)),false,true);if(P[FOGC]>=0)fogS=g3(P+FOGC);fogS=fogS+g3(P+GLO)*(P[FOGG]*.35f*powf(std::max(co,0.f),P[GPOW]*.6f));
  V sc=g3(P+SUNC),amb=mix(g3(P+HOR),g3(P+ZEN),.5f)*P[AMB];F ph=.55f*hg(co,.55f)+.30f*hg(co,-.15f)+.05f*hg(co,.85f);V dc=g3(P+DCOL);V acc(0);F T=1;F z0=0;F jit=.5f;F*q=&c.fx[((size_t)j*(c.nx+1)+i)*(c.nz+1)*5];q[3]=1;q[4]=1;F sT=1;
  for(int k=1;k<=c.nz;k++){F z1=c.zn*powf(c.zf/c.zn,(F)(k-1)/(c.nz-1));F zm=mix(z0,z1,jit);V p=o+d0*zm;F dl=(z1-z0)*il;F sf=P[FOGD]*expf(-std::max(p.z,0.f)/P[FOGH]);F sd=0,sk=0;if(T>.004f){sd=dustD(c,p,zm<P[DNOI]*60?4:3);if(cl_)sk=cloudD(c,p,5);}
   if(sd>1e-5f||k%6==0){F tau=0;if(c.dust&&p.z<P[DH]*2.5f){F st=P[DH]*.45f,x=st*.5f;for(int a=0;a<4;a++){tau+=dustD(c,p+s*x,2)*st;x+=st;st*=1.6f;}}sT=expf(-tau*.6f);}
   V S(0);S=S+fogS*sf;if(sd>0)S=S+dc*(sc*(ph*(sT*.75f+.25f*sqrtf(sT)))+amb*(.45f+.55f*cl(p.z/P[DH])))*sd;
   if(sk>0){F tau=0,x=8;for(int a=0;a<5;a++){tau+=cloudD(c,p+s*x,3)*x*.9f;x*=1.75f;}F e=.75f*expf(-tau*1.1f)+.25f*expf(-tau*.16f);F hh=(p.z-P[CZ0])/(P[CZ1]-P[CZ0]);V cs=sc*(e*(.42f+.35f*hg(co,.6f)))*.62f+amb*(.28f+.5f*cl(hh))*.8f;S=S+mix(fogS,cs,expf(-zm*il/3200.f))*sk;}
   F st=sf+sd+sk;F tr=expf(-st*dl);if(st>1e-9f)acc=acc+S*(T*(1-tr)/st);T*=tr;F*w_=q+k*5;w_[0]=acc.x;w_[1]=acc.y;w_[2]=acc.z;w_[3]=T;w_[4]=sT;z0=z1;}}}}
static void fxAt(const Ctx&c,F x,F y,F z,F ju,F*out){F u=cl(x*c.nx+(ju-.5f)*.9f,0,c.nx-.001f),v=cl(y*c.ny+(fmodf(ju*7.13f,1.f)-.5f)*.9f,0,c.ny-.001f);F k=z<c.zn?z/c.zn:1+logf(z/c.zn)/logf(c.zf/c.zn)*(c.nz-1);k=cl(k,0,c.nz-.001f);int i=(int)u,j=(int)v,l=(int)k;u-=i;v-=j;k-=l;int sx=(c.nz+1)*5,sy=(c.nx+1)*sx;const F*q=&c.fx[(size_t)j*sy+(size_t)i*sx+l*5];
 for(int a=0;a<5;a++){const F*e=q+a;F A=mix(mix(e[0],e[sx],u),mix(e[sy],e[sy+sx],u),v),B=mix(mix(e[5],e[sx+5],u),mix(e[sy+5],e[sy+sx+5],u),v);out[a]=mix(A,B,k);}}
static bool isect(const Ctx&c,V o,V d,F tn,F tf,F tm,Hit&h,bool coh){RTCRayHit r;r.ray.org_x=o.x;r.ray.org_y=o.y;r.ray.org_z=o.z;r.ray.dir_x=d.x;r.ray.dir_y=d.y;r.ray.dir_z=d.z;r.ray.tnear=tn;r.ray.tfar=tf;r.ray.time=tm;r.ray.mask=-1;r.ray.id=0;r.ray.flags=0;r.hit.geomID=RTC_INVALID_GEOMETRY_ID;r.hit.instID[0]=RTC_INVALID_GEOMETRY_ID;
 RTCIntersectArguments a;rtcInitIntersectArguments(&a);if(coh)a.flags=RTC_RAY_QUERY_FLAG_COHERENT;rtcIntersect1(c.top,&r,&a);if(r.hit.geomID==RTC_INVALID_GEOMETRY_ID)return false;
 const Batch&b=c.b[r.hit.instID[0]];int i=r.hit.instPrimID[0];const Mesh&m=*b.m;unsigned p=r.hit.primID;F u=r.hit.u,v=r.hit.v,w=1-u-v;const unsigned*f=&m.f[p*3];h.t=r.ray.tfar;h.p=o+d*h.t;h.mat=m.mat[p];h.b=&b;h.i=i;
 V lp=g3(&m.v[f[0]*3])*w+g3(&m.v[f[1]*3])*u+g3(&m.v[f[2]*3])*v;h.lp=lp;const F*n=&m.n[p*9];V nl=g3(n)*w+g3(n+3)*u+g3(n+6)*v;h.a0=m.at[f[0]*2]*w+m.at[f[1]*2]*u+m.at[f[2]*2]*v;h.a1=m.at[f[0]*2+1]*w+m.at[f[1]*2+1]*u+m.at[f[2]*2+1]*v;
 const F*A=b.M0+(size_t)i*12,*B=b.M1+(size_t)i*12;F M[12];for(int k=0;k<12;k++)M[k]=mix(A[k],B[k],tm);V r0(M[0],M[1],M[2]),r1(M[4],M[5],M[6]),r2(M[8],M[9],M[10]);V c0=cross(r1,r2),c1=cross(r2,r0),c2=cross(r0,r1);F det=dot(r0,c0)<0?-1.f:1.f;
 V ng(r.hit.Ng_x,r.hit.Ng_y,r.hit.Ng_z);h.ng=norm(V(dot(c0,ng),dot(c1,ng),dot(c2,ng))*det);h.ns=norm(V(dot(c0,nl),dot(c1,nl),dot(c2,nl))*det);if(dot(h.ns,h.ng)<0)h.ns=h.ns*-1.f;if(dot(h.ng,d)>0){h.ng=h.ng*-1.f;h.ns=h.ns*-1.f;}if(dot(h.ns,d)>-.02f)h.ns=norm(h.ns-d*(dot(h.ns,d)+.03f));return true;}
static bool occ(const Ctx&c,V o,V d,F tn,F tf,F tm){RTCRay r;r.org_x=o.x;r.org_y=o.y;r.org_z=o.z;r.dir_x=d.x;r.dir_y=d.y;r.dir_z=d.z;r.tnear=tn;r.tfar=tf;r.time=tm;r.mask=-1;r.flags=0;r.id=0;rtcOccluded1(c.top,&r,nullptr);return r.tfar<0;}
struct Mat{V alb,tr;F rough,f0;V spec;bool mirror;};
static Mat mat(const Ctx&c,Hit&h,F dist,bool full){const Batch&b=*h.b;V col=g3(b.col+(size_t)h.i*3);F wr=b.wear[h.i],dt=b.dirt[h.i];F sd=b.seed[h.i];uint32_t s0=(uint32_t)(int)(sd*7.31f)+h.i*0u;V lp=h.lp;V so(hf(s0+1)*31,hf(s0+2)*31,hf(s0+3)*31);Mat m;m.tr=V(0);m.rough=.6f;m.f0=.04f;m.spec=V(1);m.mirror=false;m.alb=col;
 switch(h.mat){
 case 0:{V bc=col;m.rough=.33f;F tr=.42f*h.a1;if(full&&dist<120){F n=fbm(lp*9+so,3),n2=noise(lp*V(60,60,14)+so),n3=noise(lp*150.f+so);bc=bc*(.86f+.28f*n);F e=ss(1.05f-.75f*wr,1.35f-.6f*wr,h.a0*.95f+(n2-.4f)*.55f);F scr=ss(.86f-.1f*wr,.93f,noise(lp*V(22,240,60)+so*3.f))*.35f*wr*2;e=cl(e*.8f+scr);bc=mix(bc,V(.66f,.33f,.27f)*(.6f+.6f*n3),e*.75f);m.rough=mix(.27f,.52f,cl(n*.8f+e*.5f+dt*.4f));F zz=lp.z<-.02f?cl(-lp.z*2.3f):0;F d=cl(ss(.95f-dt*.75f,1.15f-dt*.4f,n*.55f+n2*.25f+zz*.55f+(h.ns.z>.7f?.12f:0)));bc=mix(bc,V(.27f,.185f,.105f),d*.8f);tr*=1-.7f*d;m.rough+=.3f*d;}
  m.alb=bc*(1-tr*.6f);m.tr=V(std::min(1.f,bc.x*1.35f+.05f),bc.y*2.6f+.012f,bc.z*1.4f)*tr;break;}
 case 1:{F v=.75f+.5f*h.a0;{F lu=col.x*.35f+col.y*.5f+col.z*.15f;col=mix(col,V(lu),.2f)*V(.94f,.83f,.86f);}m.alb=col*v*.62f;m.tr=V(col.x*1.1f,col.y*1.08f,col.z*.7f)*v*.5f;m.rough=.55f;m.f0=.03f;break;}
 case 2:{V p=h.p;F n=fbm(V(p.x*.11f,p.y*.11f,0),4),n2=dist<200?fbm(V(p.x*1.7f,p.y*1.7f,1),4):.5f,n3=dist<40?noise(V(p.x*38,p.y*38,p.z*38)):.5f;V a=mix(V(.235f,.150f,.082f),V(.36f,.262f,.145f),ss(.3f,.7f,n*.6f+n2*.4f));a=mix(a,V(.36f,.29f,.14f),ss(.52f,.66f,n2)*.55f);m.alb=a*(.72f+.56f*n3)*col;m.f0=0;if(full&&dist<60){F e=.02f;F q=fbm(V(p.x*7,p.y*7,2),3);F qx=fbm(V((p.x+e)*7,p.y*7,2),3),qy=fbm(V(p.x*7,(p.y+e)*7,2),3);h.ns=norm(h.ns-V((qx-q)/e,(qy-q)/e,0)*.045f);}break;}
 case 3:{F n=fbm(lp*30+so,3);F ru=ss(.5f,.68f,n);m.alb=mix(V(.045f),V(.17f,.07f,.03f),ru)*col;m.rough=mix(.32f,.8f,ru);m.f0=mix(.35f,.04f,ru);break;}
 case 4:{F n=full?noise(lp*40+so):.5f;m.alb=V(.018f,.018f,.020f)*(.7f+.6f*n)+V(.05f,.035f,.02f)*(dt*.6f*n);m.rough=.38f+.2f*n;m.f0=.045f;break;}
 case 5:{m.alb=V(.022f,.022f,.024f);m.rough=.6f;m.tr=V(.03f);break;}
 case 6:{F g=fbm(V(lp.x*3,lp.y*46,lp.z*20)+so,4),g2=fbm(lp*5+so,3);m.alb=mix(V(.20f,.125f,.066f),V(.40f,.275f,.155f),ss(.3f,.7f,g))*(.65f+.6f*g2);m.rough=.55f;break;}
 case 8:{F n=full?fbm(h.p*6,3):.5f;F n2=full?fbm(h.p*V(1.6f,1.6f,.45f),3):.5f;m.alb=col*(.6f+.45f*n+.35f*n2);m.f0=0;break;}
 case 9:{m.alb=V(.05f);m.f0=.72f;m.rough=.18f;m.mirror=true;break;}
 case 10:{m.alb=V(.38f)*col;m.tr=V(.40f)*col;m.rough=.12f;m.f0=.06f;break;}
 }return m;}
static V quick(const Ctx&c,Hit&h,V d,F tm,V L,F sT,F dist){Mat m=mat(c,h,1e4,false);if(h.mat==7)m.alb=V(.1f,.075f,.04f);F nl=dot(h.ns,L);V o(0);V sc=g3(c.P+SUNC)*sT;if(nl>0){if(!occ(c,h.p+h.ng*.003f,L,.001f,200,tm))o=o+m.alb*sc*nl;}else if(m.tr.x>.01f)o=o+m.tr*sc*(-nl*.5f);
 V amb=mix(g3(c.P+HOR),g3(c.P+ZEN),.45f)*c.P[AMB];return o+(m.alb+m.tr)*amb*(.32f+.3f*h.ns.z);}
static V shade(const Ctx&c,Hit&h,V d,F tm,F dist,F sT,const F*u,V&aA,V&aN){const F*P=c.P;V L=g3(P+SUN);{V a=norm(cross(L,fabsf(L.z)<.9f?V(0,0,1):V(1,0,0))),b=cross(L,a);F r=sqrtf(u[0])*P[SUNSZ]*.5f,ph=6.2831853f*u[1];L=norm(L+a*(r*cosf(ph))+b*(r*sinf(ph)));}
 V sc=g3(P+SUNC)*sT;F eps=std::max(.0015f,dist*2e-5f);
 if(h.mat==7){V p=h.p;F t=P[TIME];F s=P[WSCL];V g(0);F a=P[WAMP];F fx=P[WFX]*t,fy=P[WFY]*t;F lod=cl(1.4f-dist/250.f,.25f,1);for(int k=0;k<7;k++){F an=k*2.399f+.4f,kk=6.283f/(s*powf(.66f,k)),am=a*powf(.62f,k);F dx=cosf(an),dy=sinf(an);F ph=(dx*(p.x-fx)+dy*(p.y-fy))*kk+t*sqrtf(9.81f*kk)*.8f+4*noise(V(p.x*.7f/s,p.y*.7f/s,k));F co=cosf(ph)*am*kk;g.x+=dx*co;g.y+=dy*co;}
  {F e=.03f*s,q=6/s;V pp((p.x-fx)*q,(p.y-fy)*q,t*1.6f);F n0=fbm(pp,3);g.x+=(fbm(pp+V(e*q,0,0),3)-n0)/e*a*.55f*lod;g.y+=(fbm(pp+V(0,e*q,0),3)-n0)/e*a*.55f*lod;}
  V n=norm(V(-g.x*lod,-g.y*lod,1));if(dot(n,d)>-.02f)n=norm(n-d*(dot(n,d)+.03f));F cs=-dot(n,d);F Fr=.02f+.98f*powf(1-cs,5);V rd=d+n*(2*cs);if(rd.z<.01f){rd.z=.01f+fabsf(rd.z)*.3f;rd=norm(rd);}V rc;Hit h2;if(isect(c,p+V(0,0,.004f),rd,.001f,400,tm,h2,false))rc=quick(c,h2,rd,tm,g3(P+SUN),sT,h2.t);else rc=sky(c,rd,false);F sp=powf(std::max(dot(rd,g3(P+SUN)),0.f),900)*22;bool sh=occ(c,p+V(0,0,.004f),L,.001f,120,tm);if(!sh)rc=rc+sc*std::min(sp,14.f);
  V amb=mix(g3(P+HOR),g3(P+ZEN),.5f)*P[AMB];V body=g3(P+WCOL)*(sc*(sh?.12f:.5f)*std::max(L.z,.15f)+amb*.8f);V o=body*(1-Fr)+rc*Fr;F fo=0;if(c.foam){fo=gridAt(c.foam,c.fnx,c.fny,P+FEXT,p.x,p.y);if(fo>.003f){F nn=fbm(V((p.x-fx*.6f)*5.5f,(p.y-fy*.6f)*5.5f,t*.9f),4);fo=ss(.72f-fo*.75f,.95f-fo*.6f,nn+.12f);}}
  if(fo>0)o=mix(o,V(.62f,.56f,.46f)*(sc*((sh?.05f:1)*std::max(dot(n,L),.12f))+amb*.85f),fo*.9f);aA=mix(V(.15f,.12f,.08f),V(.6f),fo);aN=n;return o;}
 if(h.mat==10){V n=h.ns;if(dot(n,d)>-.03f)n=norm(n-d*(dot(n,d)+.04f));F cs=-dot(n,d);F Fr=.02f+.98f*powf(1-cs,5);V Ls=g3(P+SUN);V amb=mix(g3(P+HOR),g3(P+ZEN),.5f)*P[AMB]; // 透明水珠：按球算进出两次折射，看见的是倒过来的天和地
  V t=d*.75f+n*(.75f*cs-sqrtf(1-.5625f*(1-cs*cs)));V n2=n-t*(2*dot(n,t));F c2=dot(t,n2);V e=norm(t*1.333f-n2*(1.333f*c2-sqrtf(std::max(0.f,1-1.777f*(1-c2*c2)))));V rd=d+n*(2*cs);Hit h2;V tc;if(isect(c,h.p,e,.045f,60,tm,h2,false)&&h2.mat!=10)tc=quick(c,h2,e,tm,Ls,sT,h2.t);else tc=sky(c,e,false);
  bool sh=occ(c,h.p,L,.045f,60,tm);if(!sh)tc=tc+sc*std::min(5.f*powf(std::max(dot(e,Ls),0.f),24),4.f);V rc=sky(c,rd,false);if(!sh)rc=rc+sc*std::min(60.f*powf(std::max(dot(rd,Ls),0.f),260),30.f);
  V o=tc*((1-Fr)*.92f)+rc*Fr;V w=(sc*(sh?.05f:.34f)+amb*.62f)*V(.93f,.95f,.96f);o=mix(o,w,.24f);aA=V(cl(o.x*.8f,.05f,1),cl(o.y*.8f,.05f,1),cl(o.z*.8f,.05f,1));aN=n;return o;}
 Mat m=mat(c,h,dist,true);aA=m.alb+m.tr;aN=h.ns;V o(0);F nl=dot(h.ns,L);V v=d*-1.f;F nv=std::max(dot(h.ns,v),.05f);
 if(nl>0&&dot(h.ng,L)>0){if(!occ(c,h.p+h.ng*eps,L,eps*.5f,400,tm)){o=o+m.alb*sc*nl;if(m.f0>0){V H=norm(L+v);F nh=std::max(dot(h.ns,H),0.f),a2=m.rough*m.rough;a2*=a2;F dd=nh*nh*(a2-1)+1;F D=a2/(dd*dd);F Fr=m.f0+(1-m.f0)*powf(1-std::max(dot(v,H),0.f),5);F k=m.rough*m.rough*.5f;F G=1/((nl*(1-k)+k)*(nv*(1-k)+k));o=o+sc*std::min(D*Fr*G*.25f*nl,h.mat==1?.4f:6.f);}}}
 else if(m.tr.x>.004f){F tn=h.mat==0?.011f:.003f;if(!occ(c,h.p,L,tn+eps,400,tm))o=o+m.tr*sc*(.25f+.75f*fabsf(nl));}
 F Fr=m.f0+(1-m.f0)*powf(1-nv,5)*(1-m.rough*.55f);F ps=m.f0>0?cl(Fr*1.6f,.12f,.85f):0;V bd;V thr;bool back=false;
 if(u[4]<ps){F a=m.rough*m.rough*.7f;V t=norm(cross(h.ns,fabsf(h.ns.z)<.9f?V(0,0,1):V(1,0,0))),b=cross(h.ns,t);F ct=sqrtf((1-u[2])/(1+(a*a-1)*u[2])),st=sqrtf(std::max(0.f,1-ct*ct)),ph=6.2831853f*u[3];V H=norm(t*(st*cosf(ph))+b*(st*sinf(ph))+h.ns*ct);bd=d-H*(2*dot(d,H));if(dot(bd,h.ng)<.01f)bd=norm(bd+h.ng*(.02f-dot(bd,h.ng)));thr=V(Fr/ps);}
 else{F q=(u[4]-ps)/(1-ps);F lt=dot(m.tr,V(.33f)),la=dot(m.alb,V(.33f));F pt=lt>.001f?lt/(lt+la):0;back=q<pt;V n=back?h.ns*-1.f:h.ns;V t=norm(cross(n,fabsf(n.z)<.9f?V(0,0,1):V(1,0,0))),b=cross(n,t);F r=sqrtf(u[2]),ph=6.2831853f*u[3];bd=norm(t*(r*cosf(ph))+b*(r*sinf(ph))+n*sqrtf(std::max(0.f,1-u[2])));thr=(back?m.tr*(1/pt):m.alb*(1/(1-pt)))*(1/(1-ps))*(1-Fr);}
 V in;if(h.mat==1){F ao=.30f+.70f*ss(0,.34f,h.lp.z);in=sky(c,V(bd.x,bd.y,fabsf(bd.z)),false)*ao*(bd.z>0?1.f:.55f);}else if(dist>260){in=sky(c,bd,false)*(bd.z>0?.62f:.4f);}else{Hit h2;F mx=dist>70?6.f:40.f;if(isect(c,back?h.p:h.p+h.ng*eps,bd,back?(h.mat==0?.011f:.003f):eps*.5f,mx,tm,h2,false))in=quick(c,h2,bd,tm,g3(P+SUN),sT,h2.t);else in=sky(c,bd,false);}
 V add=thr*in*P[AMB];F ml=std::max(add.x,std::max(add.y,add.z));if(ml>4)add=add*(4/ml);return o+add;}
extern "C"{
void*rt_new(){Ctx*c=new Ctx();c->dev=rtcNewDevice(nullptr);return c;}
static Mesh*mk(Ctx*c,int nv,const F*v,const F*v1,int nf,const unsigned*f,const F*n,const int*mt,const F*at){Mesh*m=new Mesh();m->v.assign(v,v+nv*3);m->v.push_back(0);m->f.assign(f,f+nf*3);m->n.assign(n,n+nf*9);m->mat.assign(mt,mt+nf);m->at.assign(at,at+nv*2);m->sc=rtcNewScene(c->dev);if(!v1)rtcSetSceneBuildQuality(m->sc,getenv("RTQ")?RTC_BUILD_QUALITY_MEDIUM:RTC_BUILD_QUALITY_HIGH);RTCGeometry g=rtcNewGeometry(c->dev,RTC_GEOMETRY_TYPE_TRIANGLE);if(!v1)rtcSetGeometryBuildQuality(g,getenv("RTQ")?RTC_BUILD_QUALITY_MEDIUM:RTC_BUILD_QUALITY_HIGH);if(v1)rtcSetGeometryTimeStepCount(g,2);memcpy(rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,12,nv),v,nv*12);if(v1)memcpy(rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,1,RTC_FORMAT_FLOAT3,12,nv),v1,nv*12);memcpy(rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,12,nf),f,nf*12);rtcCommitGeometry(g);rtcAttachGeometry(m->sc,g);rtcReleaseGeometry(g);rtcCommitScene(m->sc);return m;}
int rt_mesh(Ctx*c,int nv,const F*v,int nf,const unsigned*f,const F*n,const int*mt,const F*at){c->meshes.push_back(mk(c,nv,v,nullptr,nf,f,n,mt,at));return(int)c->meshes.size()-1;}
void rt_begin(Ctx*c){c->b.clear();for(auto m:c->dyn){rtcReleaseScene(m->sc);delete m;}c->dyn.clear();}
void rt_add(Ctx*c,int pid,const F*M0,const F*M1,const F*col,const F*w,const F*d,const F*s,int n){(void)n;Batch b{c->meshes[pid],M0,M1,col,w,d,s};c->b.push_back(b);}
void rt_dyn(Ctx*c,int nv,const F*v0,const F*v1,int nf,const unsigned*f,const F*n,const int*mt,const F*at,const F*M,const F*col,const F*w,const F*d,const F*s){Mesh*m=mk(c,nv,v0,v1,nf,f,n,mt,at);c->dyn.push_back(m);Batch b{m,M,M,col,w,d,s};c->b.push_back(b);}
int rt_render(Ctx*c,const int*cnt,int w,int h,int spp,const F*P,const F*dust,int dnx,int dny,const F*foam,int fnx,int fny,int frame,F*rgb,F*alb,F*nrm,F*dep){c->P=P;c->dust=dust;c->dnx=dnx;c->dny=dny;c->foam=foam;c->fnx=fnx;c->fny=fny;
 RTCScene top=rtcNewScene(c->dev);rtcSetSceneBuildQuality(top,c->b.size()&&getenv("RTL")?RTC_BUILD_QUALITY_LOW:RTC_BUILD_QUALITY_MEDIUM);for(size_t i=0;i<c->b.size();i++){Batch&b=c->b[i];RTCGeometry g=rtcNewGeometry(c->dev,RTC_GEOMETRY_TYPE_INSTANCE_ARRAY);rtcSetGeometryInstancedScene(g,b.m->sc);bool mb=b.M1!=b.M0;rtcSetGeometryTimeStepCount(g,mb?2:1);rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_TRANSFORM,0,RTC_FORMAT_FLOAT3X4_ROW_MAJOR,b.M0,0,48,cnt[i]);if(mb)rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_TRANSFORM,1,RTC_FORMAT_FLOAT3X4_ROW_MAJOR,b.M1,0,48,cnt[i]);rtcCommitGeometry(g);rtcAttachGeometryByID(top,g,(unsigned)i);rtcReleaseGeometry(g);}
 double t0=omp_get_wtime();rtcCommitScene(top);c->top=top;double t1=omp_get_wtime();int err=rtcGetDeviceError(c->dev);froxels(*c,w,h);double t2=omp_get_wtime();F tx=tanf(P[FOV]*.5f),ty=tx*h/w;
 static const F al[12]={.7548777f,.5698403f,.8191725f,.6710436f,.5497005f,.8566749f,.7338919f,.6287067f,.5385973f,.8812715f,.7766394f,.6844301f};
 #pragma omp parallel for schedule(dynamic,1) collapse(2)
 for(int by=0;by<(h+15)/16;by++)for(int bx=0;bx<(w+31)/32;bx++){_MM_SET_FLUSH_ZERO_MODE(_MM_FLUSH_ZERO_ON);_MM_SET_DENORMALS_ZERO_MODE(_MM_DENORMALS_ZERO_ON);
 for(int y=by*16;y<std::min(h,by*16+16);y++)for(int x=bx*32;x<std::min(w,bx*32+32);x++){uint32_t s0=hs(x+y*w*7+frame*1973u*0u+hs(frame*911u+13u));F of[12];for(int k=0;k<12;k++)of[k]=hf(s0+k*7919u);V C(0),A(0),N(0);F Z=0;
  for(int s=0;s<spp;s++){F u[12];for(int k=0;k<12;k++){F t=of[k]+(s+1)*al[k];u[k]=t-floorf(t);}F tm=u[0];V o,r,up,f;basis(P,tm,o,r,up,f);F jx=u[1]+u[2]-.5f,jy=u[3]+u[4]-.5f;F sx=(x+jx)/w,sy=(y+jy)/h;V d0=f+r*((2*sx-1)*tx)+up*((1-2*sy)*ty);
   if(P[LENSR]>0){F lr=sqrtf(u[5])*P[LENSR],la=6.2831853f*u[6];V lo=r*(lr*cosf(la))+up*(lr*sinf(la));V fp=o+d0*P[FOCUS];o=o+lo;d0=fp-o;d0=d0*(1/dot(d0,f));}
   F il=sqrtf(dot(d0,d0));V d=d0*(1/il);Hit h1;V col,a(0),n(0);F z;F base=0;V oo=o;bool hit=false;F rr=u[7];for(int k=0;k<6;k++){hit=isect(*c,oo,d,.001f,P[FARD]*4,tm,h1,true);if(!hit||h1.mat!=5)break;rr=rr*1.7f+.31f;rr-=floorf(rr);if(rr>.42f)break;base+=h1.t+.002f;oo=o+d*base;}
   F fx[5];if(hit){F dist=base+h1.t;z=dist/il;fxAt(*c,sx,sy,z,u[8],fx);F us[5]={u[8],u[9],u[10],u[11],hf(s0+s*131u+77u)};col=shade(*c,h1,d,tm,dist,fx[4],us,a,n);}else{z=P[FARD];fxAt(*c,sx,sy,z,u[8],fx);col=sky(*c,d,true);a=V(1);}
   col=col*fx[3]+V(fx[0],fx[1],fx[2]);a=a*fx[3]+V((1-fx[3])*.7f);F ml=std::max(col.x,std::max(col.y,col.z));if(!(ml<1e6f))col=V(0);else if(ml>14)col=col*(14/ml);C=C+col;A=A+a;N=N+n*fx[3];Z+=z;}
  F k=1.f/spp;size_t q=((size_t)y*w+x);rgb[q*3]=C.x*k;rgb[q*3+1]=C.y*k;rgb[q*3+2]=C.z*k;alb[q*3]=cl(A.x*k);alb[q*3+1]=cl(A.y*k);alb[q*3+2]=cl(A.z*k);nrm[q*3]=N.x*k;nrm[q*3+1]=N.y*k;nrm[q*3+2]=N.z*k;dep[q]=Z*k;}}
 if(getenv("RTV"))fprintf(stderr,"[rt] 建树 %.2f 体积 %.2f 追踪 %.2f 线程 %d\n",t1-t0,t2-t1,omp_get_wtime()-t2,omp_get_max_threads());rtcReleaseScene(top);return err;}
}
