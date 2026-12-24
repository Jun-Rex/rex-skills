// 总镜头：一条连续的路穿过四个世界。S0 屏幕和像素，S1 线路，S2 芯片，S3 数字海（和 S0 同一套坐标，所以能回到第 0 帧）
#if __has_include("board.h")
#include "board.h"
#define HAS_BOARD 1
#endif
#if __has_include("deep.h")
#include "deep.h"
#define HAS_DEEP 1
#endif
static map<string,float> KV0;
static void useKV(const char*s){KV=KV0;string a=s;size_t i=0;while(i<a.size()){size_t e=a.find(' ',i);if(e==string::npos)e=a.size();string t=a.substr(i,e-i);auto q=t.find('=');if(q!=string::npos&&!KV0.count(t.substr(0,q)))KV[t.substr(0,q)]=atof(t.c_str()+q+1);i=e+1;}}
static const char*KP="k0=4 k1=0 k2=26 k3=.32 k5=.035 k4=0 k6=.34 k7=.025 sb=2.2 gS=.05 lampE=26 lx=126 rmax=170";
static const char*KC="grain=26 gn=.035 sigE=80 p0=3.7 cg=.42 cb=.20 zs=1.8 sig=.2 hole=10 sk=.12 top=1.2 rim=2.5 key=1.2 r0=.07 r1=.18 sun=14 shaft=.03 fog=.014 fogc=.2 fogb=2 deep=.12";
static const char*KD="fogc=.35 shaft=.004 dr=.15 tr=.3 wa=7 wy=30 ww=34 w1=1.25 w2=.85 tilt=30 camx=-23.5 gS=.09 digE=13 side=.13 edge=.35 key=5 rim=1.7 xr=400";
struct Key{float f;int s;V3 p,d,u;float fov,foc,ap,roll;};
static vector<Key>K;static ispc::Portal PO[3];
static void setPortal(int i,float s,V3 c,V3 n,V3 u,V3 v,float hu,float hv,V3 T,const float R[9]){auto&p=PO[i];memset(&p,0,sizeof p);p.s=s;p.src=i;p.dst=i+1;put(p.n,n);put(p.c,c);put(p.u,u);put(p.v,v);p.hu=hu;p.hv=hv;for(int k=0;k<9;k++)p.M[k]=R[k]*s;V3 mc(p.M[0]*c.x+p.M[1]*c.y+p.M[2]*c.z,p.M[3]*c.x+p.M[4]*c.y+p.M[5]*c.z,p.M[6]*c.x+p.M[7]*c.y+p.M[8]*c.z);put(p.T,T-mc);}
static V3 pvi(const ispc::Portal&p,V3 a){float k=1/p.s;return{(p.M[0]*a.x+p.M[3]*a.y+p.M[6]*a.z)*k,(p.M[1]*a.x+p.M[4]*a.y+p.M[7]*a.z)*k,(p.M[2]*a.x+p.M[5]*a.y+p.M[8]*a.z)*k};}
static bool toScene(Key&k,int s){if(k.s==s)return true;if(k.s==s-1){auto&p=PO[k.s];k.p=pt(p,k.p);k.d=pv(p,k.d);k.u=pv(p,k.u);k.foc*=p.s;k.s=s;return true;}if(k.s==s+1){auto&p=PO[s];k.p=pinv(p,k.p);k.d=pvi(p,k.d);k.u=pvi(p,k.u);k.foc/=p.s;k.s=s;return true;}return false;}
static float pch(float t,float h0,float h1,float h2,float a,float b,float c,float d,bool l,bool r){ // 单调三次插值：不过冲，停留处自然慢下来
  float d1=(c-b)/h1,d0=l?(b-a)/h0:d1,d2=r?(d-c)/h2:d1;auto tg=[](float x,float y,float hx,float hy){if(x*y<=0)return 0.f;float w1=2*hy+hx,w2=hy+2*hx;return (w1+w2)/(w1/x+w2/y);};
  float m1=l?tg(d0,d1,h0,h1):d1,m2=r?tg(d1,d2,h1,h2):d1;float t2=t*t,t3=t2*t;return (2*t3-3*t2+1)*b+(t3-2*t2+t)*h1*m1+(-2*t3+3*t2)*c+(t3-t2)*h1*m2;}
static int segOf(float f){int i=0;while(i+2<(int)K.size()&&K[i+1].f<=f)i++;return i;}
static V3 lerp3(V3 a,V3 b,float t){return a+(b-a)*t;}
static float OX=0,OY=0; // 换字时，冲进去的那一格跟着字的笔画挪
static const V3 SCR_P(10,-40,185),SCR_T(28,0,0),PIX_P(-34.3f,4.1f,.74f),PIX_T(-33.25f,6.2f,-.5f);
static Key pose(float f,int s){
  if(f<62){ // 从整块屏幕冲到一粒像素：离目标的距离按指数缩短，末尾留一点速度，不停死
    float t=min(1.f,max(0.f,(f-12)/50.f));float E=t*t*t*(10+t*(-15+6*t))-.04f*(1-t)*t*t*t;V3 a=SCR_P-SCR_T,b=PIX_P-PIX_T;float la=sqrtf(dot(a,a)),lb=sqrtf(dot(b,b))*1.03f;
    V3 T=lerp3(SCR_T,PIX_T+V3(OX,OY,0),sst(8,33,f));float w=sst(34,61,f);V3 o=norm(lerp3(norm(a),norm(b),w));float D=expf(logf(la)+(logf(lb)-logf(la))*E);D*=1-.02f*sst(0,20,f)*(1-E);
    float g=sst(34,60,f);Key k;k.f=f;k.s=0;k.p=T+o*D;k.d=norm(T-k.p);k.u=norm(lerp3(V3(0,1,0),V3(0,0,1),g));k.fov=40+22*sst(28,58,f);k.foc=D*(1-.49f*g);k.ap=.003f+.0074f*g;k.roll=-21*g;return k;}
  int i=segOf(f);Key k[4]={K[max(0,i-1)],K[i],K[i+1],K[min((int)K.size()-1,i+2)]};bool ok[4];for(int q=0;q<4;q++)ok[q]=toScene(k[q],s);
  bool l=i>0&&ok[0],r=i+2<(int)K.size()&&ok[3];float h0=k[1].f-k[0].f,h1=k[2].f-k[1].f,h2=k[3].f-k[2].f,t=(f-k[1].f)/h1;
  auto I=[&](function<float(const Key&)>g){return pch(t,h0,h1,h2,g(k[0]),g(k[1]),g(k[2]),g(k[3]),l,r);};
  Key o;o.f=f;o.s=s;o.p=V3(I([](const Key&k){return k.p.x;}),I([](const Key&k){return k.p.y;}),I([](const Key&k){return k.p.z;}));
  o.d=norm(V3(I([](const Key&k){return k.d.x;}),I([](const Key&k){return k.d.y;}),I([](const Key&k){return k.d.z;})));
  o.u=norm(V3(I([](const Key&k){return k.u.x;}),I([](const Key&k){return k.u.y;}),I([](const Key&k){return k.u.z;})));
  o.fov=I([](const Key&k){return k.fov;});o.foc=expf(I([](const Key&k){return logf(k.foc);}));o.ap=I([](const Key&k){return k.ap;});o.roll=I([](const Key&k){return k.roll;});return o;}
static void look2(ispc::Cam&c,const Key&k){V3 f=norm(k.d),r=norm(cross(f,k.u)),u=cross(r,f);float a=k.roll*M_PI/180,ca=cosf(a),sa=sinf(a);put(c.o,k.p);put(c.f,f);put(c.r,r*ca+u*sa);put(c.u,u*ca-r*sa);}
static void aim(float f,int s,V3 p,V3 t,V3 u,float fov,float foc,float ap,float roll){V3 d=t-p;if(foc<=0)foc=sqrtf(dot(d,d));K.push_back({f,s,p,norm(d),norm(u),fov,foc,ap,roll});}
struct Gr{float v[12];};
static const Gr GS={{1.0f,1.25f,1.12f,.14f,.55f,.10f,3,0,.5f,.0012f,.35f,.020f}},GP={{1.0f,1.45f,1.2f,.20f,.55f,.16f,3,0,.7f,.0018f,.55f,.026f}},GB={{1.1f,1.42f,1.15f,.16f,.55f,.20f,3,0,.7f,.0018f,.55f,.026f}},GC={{1.12f,1.62f,1.15f,.12f,.55f,.22f,4,.002f,.7f,.0018f,.55f,.026f}},GL={{.52f,1.42f,1.2f,.15f,.55f,.10f,3,0,.7f,.0018f,.55f,.026f}},GN={{.70f,1.42f,1.15f,.14f,.55f,.14f,3.5f,0,.7f,.0018f,.55f,.026f}},GE={{1.42f,1.58f,1.15f,.13f,.55f,.10f,4,0,.7f,.0018f,.50f,.026f}},GD={{1.0f,1.48f,1.22f,.24f,.55f,.14f,3,0,.45f,.0018f,.50f,.026f}};
static Gr grade(float f){static const struct{float f;const Gr*g;}G[]={{0,&GS},{30,&GS},{56,&GP},{101,&GP},{110,&GL},{116,&GL},{126,&GP},{140,&GB},{205,&GB},{212,&GN},{214,&GN},{222,&GE},{234,&GE},{246,&GC},{332,&GC},{348,&GD},{438,&GD},{474,&GS},{481,&GS}};int i=0;while(i<17&&G[i+1].f<=f)i++;float t=sst(G[i].f,G[i+1].f,f);Gr r;for(int k=0;k<12;k++)r.v[k]=G[i].g->v[k]*(1-t)+G[i+1].g->v[k]*t;return r;}
static float zF=-20;static V3 zeroC;static float zeroH=.8f;
static void filmKeys(){
  {float R[9]={1,0,0,0,1,0,0,0,1};setPortal(0,20,V3(-33.855f+OX,12.5f+OY,-.27f),V3(0,-1,0),V3(1,0,0),V3(0,0,1),.62f,.215f,V3(0,0,.1f),R);}
  {float R[9]={1,0,0, 0,0,1, 0,-1,0};setPortal(1,1,V3(0,107.9f,-8.6f),V3(0,-1,0),V3(1,0,0),V3(0,0,1),2.6f,1.9f,V3(0,0,36),R);}
  {float R[9]={1,0,0, 0,0,-1, 0,1,0};setPortal(2,8/max(.3f,zeroH*1.25f),zeroC-V3(0,0,.12f*zeroH),V3(0,0,1),V3(1,0,0),V3(0,1,0),zeroH*.27f,zeroH*.40f,V3(-27.0f,-57,5.4f),R);}
  K.clear();V3 X(1,0,0),Y(0,1,0),Z(0,0,1);V3 d0=norm(PIX_T-PIX_P);
  auto dirk=[&](float f,int s,V3 p,V3 d,V3 u,float fov,float foc,float ap,float roll){aim(f,s,p,p+d,u,fov,foc,ap,roll);};
  // 2 像素
  dirk(62,0,PIX_P-d0*.08f,d0,Z,62,1.35f,.0104f,-21);dirk(80,0,PIX_P,d0,Z,62,1.33f,.0104f,-21);dirk(98,0,PIX_P+d0*.07f,d0,Z,62,1.30f,.0104f,-20);
  dirk(106,0,V3(-33.98f,5.05f,.60f),V3(.10f,.62f,-.78f),Z,64,.8f,.010f,-10);dirk(113,0,V3(-33.8575f,5.98f,.17f),V3(.0f,.45f,-.9f),Z,68,.5f,.009f,-3);
  dirk(118,0,V3(-33.8575f,6.22f,-.175f),V3(0,.9f,-.36f),Z,70,.45f,.009f,0);dirk(123,0,V3(-33.8575f,8.3f,-.21f),V3(0,1,-.05f),Z,72,.9f,.008f,3);
  dirk(128,0,V3(-33.856f,11.35f,-.205f),V3(0,1,-.05f),Z,71,1.2f,.007f,2);dirk(134,0,V3(-33.855f,12.5f,-.2f),V3(0,1,-.06f),Z,70,1.5f,.006f,0);
  for(auto&k:K){k.p.x+=OX;k.p.y+=OY;}
  // 3 线路
  dirk(142,1,V3(1.5f,20,-1.9f),V3(-.06f,1,-.42f),Z,64,16,.004f,-3);dirk(151,1,V3(2.4f,50,-7.3f),V3(-.10f,1,-.10f),Z,62,14,.005f,4);
  {V3 h(7.6f,80.5f,-7.7f),hd=norm(V3(-1.6f,108,-9.9f)-h);dirk(157,1,V3(6.4f,68.3f,-7.35f),V3(-.20f,1,-.09f),Z,60,15.5f,.0043f,3);dirk(168,1,h-hd*2.0f+V3(.05f,0,.03f),hd,Z,56,18.6f,.0036f,1.6f);dirk(178,1,h,hd,Z,56,17.5f,.0036f,1);dirk(196,1,h+hd*3.2f,hd,Z,57,16,.0036f,0);}
  dirk(205,1,V3(2.6f,93.5f,-8.5f),V3(-.12f,1,-.01f),Z,62,12,.004f,-3);dirk(211,1,V3(.35f,101.8f,-8.6f),V3(-.02f,1,0),Z,66,8,.004f,-1);dirk(216,1,V3(0,107.9f,-8.6f),V3(0,1,0),Z,70,10,.004f,0);
  // 4 芯片。S1 的前方是 S2 的下方
  dirk(224,2,V3(1.7f,-2.1f,29.5f),V3(.18f,-.24f,-1),Y,72,9,.004f,8);dirk(234,2,V3(5.2f,-6.5f,15.5f),V3(.1f,-.05f,-1),Y,74,9,.004f,12);dirk(243,2,V3(7.55f,-9.55f,6.6f),V3(-.42f,.52f,-1),Y,74,14,.004f,10);
  V3 c4(7.5f,-9.5f,4.5f),d4=norm(V3(-1,1.5f,-10.5f)-c4);dirk(250,2,c4-d4*.1f,d4,Y,74,18,.0035f,8);dirk(268,2,c4+d4*.7f,d4,Y,74,18,.0035f,8);dirk(286,2,c4+d4*1.5f,d4,Y,74,17.5f,.0035f,7);
  dirk(296,2,V3(2.0f,-5.6f,-6.8f),V3(-.12f,.30f,-1),V3(0,.95f,.3f),73,9,.004f,3);
  dirk(305,2,V3(-.5f,-7.1f,zF+5.5f),V3(.03f,.83f,-.57f),V3(0,.5f,.86f),73,8.5f,.005f,-2);dirk(318,2,V3(.25f,-6.75f,zF+5.15f),V3(.03f,.83f,-.57f),V3(0,.5f,.86f),72,8.0f,.005f,-1);dirk(331,2,V3(1.75f,-2.3f,zF+3.0f),V3(.06f,.66f,-.76f),V3(0,.6f,.8f),66,2.9f,.006f,0);
  dirk(338,2,zeroC+V3(0,-.12f,1.05f*zeroH/.8f),V3(0,.08f,-1),Y,66,1.0f,.006f,0);dirk(342,2,V3(PO[2].c[0],PO[2].c[1],PO[2].c[2]),V3(0,0,-1),Y,64,1.2f,.006f,0);
  // 5 数字海
  useKV(KD);V3 o5(P("sx",-25.2f),P("sy",-40.f),0);o5.z=P("sz",2.1f)+seaH(o5.x,o5.y,370/24.f);V3 d5=norm(V3(P("dx",.10f),1,P("dz",-.10f)));float sf=P("sf",6);useKV("");
  dirk(352,3,o5-d5*1.3f,d5,Z,64,sf,.0042f,7);dirk(370,3,o5,d5,Z,64,sf,.0042f,7);dirk(388,3,o5+d5*1.4f,d5,Z,64,sf,.0042f,6);
  aim(397,3,V3(-24.5f,-43,8.5f),V3(-20,-12,1),V3(0,.10f,1),62,12,.0040f,5);aim(406,3,V3(-17,-42,30),V3(-9,-12,0),V3(0,.55f,.85f),60,0,.0034f,2);aim(414,3,V3(-6,-29,66),V3(-2,-5,0),V3(0,.9f,.35f),56,0,.003f,0);aim(421,3,V3(-1.0f,-17,87),V3(.6f,-1,0),Y,52,0,.003f,0);
  aim(433,3,V3(-.5f,-14.5f,91),V3(1.0f,-1,0),Y,51,0,.003f,0);aim(446,3,V3(.3f,-15,96),V3(2.0f,-1,0),Y,50,0,.003f,0);aim(458,3,V3(5.6f,-28,140),V3(15,-.6f,0),Y,46,0,.003f,0);aim(470,3,V3(9.6f,-39,181),V3(27,0,0),Y,40.8f,0,.003f,0);aim(480,3,SCR_P,SCR_T,Y,40,0,.003f,0);aim(490,3,SCR_P,SCR_T,Y,40,0,.003f,0);
}
struct Lp{float A;};static const float LA[7]={0,0,80,178,268,370,433};
static void bind(SB&b,Ctx&C,int i){b.commit();auto&S=C.sc[i];S.scene=(decltype(S.scene))b.sc;S.inst=b.flat.data();S.base=b.base.data();S.mesh=b.mesh.data();S.baked=b.baked;S.glow=glowTex.data();S.ui=uiTex.data();}
static void addPortalBox(SB&b,int i,float ex){auto&p=PO[i];V3 u(p.u[0],p.u[1],p.u[2]),v(p.v[0],p.v[1],p.v[2]),n(p.n[0],p.n[1],p.n[2]);V3 h(fabsf(u.x)*p.hu+fabsf(v.x)*p.hv+fabsf(n.x)*ex,fabsf(u.y)*p.hu+fabsf(v.y)*p.hv+fabsf(n.y)*ex,fabsf(u.z)*p.hu+fabsf(v.z)*p.hv+fabsf(n.z)*ex);b.add(BOX,V3(p.c[0],p.c[1],p.c[2])-n*ex,h,V3(1,1,1),M_PORTAL,1,0,0,i);}
static void filmShot(SB*sb,Ctx&C,Shot&sh){
  {FILE*q=fopen("data/char.txt","r");char b[40];if(q&&fscanf(q,"%24s %f %f",b,&OX,&OY)==3){
#ifdef HAS_DEEP
    strcpy(dpCode,b);int best=-1;for(int i=2;i<22;i++)if(b[i]=='0'&&(best<0||abs(i-14)<abs(best-14)))best=i;if(best>=0)dpZeroI=best;
#endif
  }if(q)fclose(q);}
  KV0=KV;C.nsc=0;C.npo=3;Shot*S=&sh;static int state[4]={0,0,0,0};static SB pool[5];int only=P("only",-1);
  // 芯片先搭一次，拿到开关层高度和那个「0」的位置
  useKV(KC);{static SB t;buildChip(t,C.sc[2]);zF=LY[9].z-3.0f;zeroC=V3(0,0,zF+.6f);}
#ifdef HAS_DEEP
  dpBits=1;zeroC=dpZeroCenter();zeroH=dpZeroH;
#endif
  useKV("");filmKeys();for(int i=0;i<3;i++)C.po[i]=PO[i];
  {Rnd r(5);for(int i=0;i<2500;i++){V3 p(PIX_P.x+OX+r.r(-7,9),PIX_P.y+OY+r.r(.2f,16),.16f+powf(r(),1.8f)*2.6f);float g=0;for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++)g+=glowTex[min(57599,max(0,(int)(90-p.y+b)*320+(int)(p.x+160+a)))]/9;int k=r()*3;V3 c=k==0?V3(1,.25f,.18f):k==1?V3(.3f,1,.4f):V3(.3f,.45f,1);c=c*.55f+V3(.45f,.5f,.6f)*.5f;sh.dust.push_back({p,r.r(.0006f,.0022f)*(r()<.06f?2.f:1.f),c*(34*(g*g+.03f)*r.r(.3f,1.4f)),0});}}
  {Rnd r(11);for(int i=0;i<2600;i++)sh.dust.push_back({V3(r.r(-46,46),r.r(20,112),-11.4f+powf(r(),1.6f)*14),r.r(.006f,.03f),V3(1,.78f,.5f)*(1.6f*r.r(.2f,1.5f)),1});}
  {Rnd r(9);for(int i=0;i<1500;i++)sh.dust.push_back({V3(r.r(-14,14),r.r(-14,14),r.r(-16,6)),r.r(.004f,.016f),(r()<.5f?V3(.25f,.45f,.8f):V3(1.f,.72f,.42f))*(1.6f*r.r(.2f,1.5f)),2});}
  {Rnd r(3);for(int i=0;i<6000;i++){float x=r.r(-60,50),y=r.r(-44,30);float g=glowTex[min(57599,max(0,(int)(90-y)*320+(int)(x+160)))];sh.dust.push_back({V3(x,y,seaH(x,y,370/24.f)+.9f+powf(r(),2.f)*7),r.r(.006f,.03f),V3(.55f,.80f,1.f)*((g+.03f)*r.r(.3f,1.6f)*4),3});}}
  sh.frame=[=](int fr,Ctx&C){
    int L=P("loop",0);float f=fr,cl=fr;Key k,k0,k1;int s;
    if(L>0){ // 停留循环：从锚点出发走一条闭合小路，出发和回来的速度都等于主片在锚点的速度
      float A=LA[L];f=A;cl=A+fr;s=A<62?0:K[segOf(A)+1].s;auto lp=[&](float q){Key a=pose(A+1e-3f,s);if(A>0){Key b=pose(A-.5f,s),c=pose(A+.5f,s);V3 v=c.p-b.p;float th=2*M_PI*q/96;float w=96/(2*M_PI)*sinf(th);V3 vd=c.d-b.d;float turn=L==3||L==6?1:0; // 这两站主片在转头和变焦，循环也要跟上
        V3 rr=norm(cross(a.d,a.u)),uu=cross(rr,a.d);float am=a.foc*(L==6?.010f:.016f);a.fov+=(c.fov-b.fov)*w*turn;a.roll+=(c.roll-b.roll)*w*turn;a.p=a.p+v*w+rr*(am*(1-cosf(th)))+uu*(am*.35f*(1-cosf(th))*.7f);a.d=norm(a.d+vd*(w*turn));}
        else{float th=2*M_PI*q/96;a.p=a.p+V3(3.2f*(1-cosf(th)),1.6f*(1-cosf(th)),-2.0f*(1-cosf(th)));a.d=norm(SCR_T-a.p);}return a;};
      k=lp(fr);k0=lp(fr-.25f);k1=lp(fr+.25f);
    }else{s=f<62?0:K[segOf(f)+1].s;float sh=.25f+.62f*sst(115,119,f)*(1-sst(128,132,f)); // 贴着线路飞那段快门拉长，灯和横线糊成流光，不然一格一闪
      k=pose(f,s);k0=pose(max(0.f,f-sh),s);k1=pose(min(480.f,f+sh),s);}
    C.camScene=s;C.nsc=4;look2(C.c0,k0);look2(C.c1,k1);
    S->fov=k.fov;S->focus=k.foc;S->lens=k.foc*k.ap;Gr g=grade(f);S->expo=g.v[0];S->contrast=g.v[1];S->satu=g.v[2];S->bloom=g.v[3];S->bspread=g.v[4];S->streak=g.v[5];S->stTh=g.v[6];S->ghost=g.v[7];S->pure=g.v[8];S->ca=g.v[9];S->vig=g.v[10];S->grain=g.v[11];
    float ph=fmodf(cl,96)/96;float cyc=cl/96.f;C.sc[0].cursor=C.sc[3].cursor=fmodf(cl,24)<12?1:0;if(L==0&&s==0&&f>18&&f<62)C.sc[0].cursor=1;float cur3=L==0&&f<468?1:C.sc[3].cursor; // 换画法的那几帧光标常亮，两层才对得上
    auto time0=cyc;
    // ---- 只搭这一帧用得到的世界
    if(s==0){float z=k.p.z;bool plane=z>45;int want=plane?1:2;float ln=1-sst(5,24,z);static float lastLn=-1;if(ln!=lastLn||(L==0&&fabsf(f-P("dopen",46))<1.5f)){state[0]=0;lastLn=ln;} // 灯背后那根亮线离近了才亮起来，不然远看像屏幕上一道划痕
     
      if(state[0]!=want){SB*b=new SB;ScenePar&Q=C.sc[0];float cu=Q.cursor;memset(&Q,0,sizeof Q);Q.cursor=cu;useKV(KP);KV["lx"]=126+OX;KV["line"]=P("line",6)*ln;KV["ly"]=12.5f+OY;KV["gx"]=128+OX;KV["gy"]=84-OY;buildPixel(*b,Q);pixelLight(Q);useKV("");
        if(plane)b->add(BOX,V3(0,0,1.6f),V3(900,900,.001f),V3(1,1,1),M_SCREEN,1);
        else{auto&p=PO[0];float wx=p.c[0],wy=p.c[1]+.03f,zb=p.c[2]-p.hv,zt=p.c[2]+p.hv;V3 bk(.02f,.022f,.028f);b->add(BOX,V3(wx-p.hu-30,wy,-.3f),V3(30,.03f,.24f),bk,M_BLACK,.3f);b->add(BOX,V3(wx+p.hu+30,wy,-.3f),V3(30,.03f,.24f),bk,M_BLACK,.3f);b->add(BOX,V3(wx,wy,zt+.03f),V3(p.hu,.03f,.03f),bk,M_BLACK,.3f);b->add(BOX,V3(wx,wy,zb-.1f),V3(p.hu,.03f,.1f),bk,M_BLACK,.3f);if(f>=P("dopen",46)||L>0)addPortalBox(*b,0,.0005f);else b->add(BOX,V3(wx,p.c[1]+.002f,p.c[2]),V3(p.hu,.0005f,p.hv),bk,M_BLACK,.3f);}
        bind(*b,C,0);state[0]=want;}
      auto&Q=C.sc[0];{Q.nsoft=0;useKV(KP);KV["sb"]=P("sb",2.2f)*ln*(1-.75f*sst(113,118,f)*(1-sst(131,134,f)));float gS=Q.glowS;pixelLight(Q);useKV("");(void)gS;} // 离远了不开柔光灯，不然铜线反光像屏幕脏了
      Q.time=time0;float kf=1-sst(6,40,z);Q.fogS=.010f*kf+1e-6f;Q.glowS=.05f*kf;Q.scrA=sst(58,150,z);S->dg[0]=1-sst(8,30,z);}
#ifdef HAS_BOARD
    if((s==0&&state[0]==2)||s==1){static SB*pb=nullptr;static float lastOp=-1;float op=s==1&&L==0?sst(194,204,f):0,ou=.05f*op+.95f*(s==1&&L==0?sst(197,211,f):0);if(op+ou!=lastOp)state[1]=0;lastOp=op+ou;if(!state[1]){SB*b=new SB;ScenePar&Q=C.sc[1];memset(&Q,0,sizeof Q);useKV("");static SB*bd=nullptr;static ScenePar QB;if(!bd){bd=new SB;memset(&QB,0,sizeof QB);buildBoard(*bd,QB);boardLight(QB);}for(int m=0;m<NMESH;m++)b->v[m]=bd->v[m];Q=QB;
        if(op>0){ispc::Portal sv=PO[1];PO[1].hu*=ou;PO[1].hv*=op;PO[1].c[2]-=sv.hv*(1-op);addPortalBox(*b,1,.002f);
          // 一圈往外凸的黑色门框，贴着洞口一道细青光：没有它，入口像贴了张照片
          {float u=PO[1].hu,v=PO[1].hv,cz=PO[1].c[2],w=.05f*op+.15f*ou,d=.12f*op+.43f*ou+.01f,g=.0035f*op+.002f*ou,y=PO[1].c[1];V3 fc(.06f,.062f,.07f),gc(.45f,.9f,1.f);
           for(int q=-1;q<=1;q+=2){b->add(BOX,V3(q*(u+w),y-d*.5f,cz),V3(w,d*.5f,v+2*w),fc,M_BLACK,.32f);b->add(BOX,V3(0,y-d*.5f,cz+q*(v+w)),V3(u,d*.5f,w),fc,M_BLACK,.32f);
            b->add(BOX,V3(q*(u-g),y-g,cz),V3(g,g,v),gc,M_GLOW,.3f,3);b->add(BOX,V3(0,y-g,cz+q*(v-g)),V3(u,g,g),gc,M_GLOW,.3f,3);}
            // 亮线从引脚翻过门框，接进洞里
            float yf=y-d-.012f,zp=-10.815f,zt=cz-v+.012f;b->add(BOX,V3(0,yf,(zp+zt)*.5f),V3(.07f,.012f,(zt-zp)*.5f),V3(.45f,.9f,1.f),M_GLOW,.3f,2.6f);b->add(BOX,V3(0,y-d*.5f,zt),V3(.07f,d*.5f+.012f,.012f),V3(.45f,.9f,1.f),M_GLOW,.3f,2.6f);}
          PO[1]=sv;}
        bind(*b,C,1);if(pb){rtcReleaseScene(pb->sc);delete pb;}pb=b;state[1]=1;}C.sc[1].time=time0;}
#endif
    if(s==1||s==2){bool live=s==2&&f>=250;bool rebuild=!state[2]||live||(L==4);
      if(rebuild){static SB*prev=nullptr;static SB*city=nullptr;static bool was=false;bool nb=L==0&&s==2&&f>=P("cut",293);SB*b=new SB;ScenePar Q;memset(&Q,0,sizeof Q);useKV(KC);KV["nobar"]=nb;if(nb!=was){delete city;city=nullptr;was=nb;}
        if(!city){city=new SB;buildChip(*city,Q);
          // 亮线接着走：顶层金属上拐两个弯，再沿一串过孔直下到开关层
          V3 lc(.45f,.9f,1.f);float zt=LY[0].z+LY[0].t*.5f+.08f;auto gl=[&](V3 a,V3 c2){V3 m=(a+c2)*.5f,h((fabsf(a.x-c2.x))*.5f+.07f,(fabsf(a.y-c2.y))*.5f+.07f,(fabsf(a.z-c2.z))*.5f+.07f);city->add(BOX,m,h,lc,M_GLOW,.3f,7);};
          gl(V3(9.2f,-10.6f,7),V3(9.2f,-10.6f,zt));gl(V3(9.2f,-10.6f,zt),V3(9.2f,2.6f,zt));gl(V3(9.2f,2.6f,zt),V3(3.4f,2.6f,zt));gl(V3(3.4f,2.6f,zt),V3(3.4f,2.6f,zF+.4f));}
        else{SB t2;}
        for(int m=0;m<NMESH;m++)b->v[m]=city->v[m];static ScenePar QC;static bool got=false;if(!got){QC=Q;got=true;}Q=QC;chipLight(Q);
#ifdef HAS_DEEP
        addEpoxy(*b);dpBits=(L==4||s==1||f<290)?0:sst(318,331,f);addFloor(*b,Q,fmodf(cl-322+960,96)/96);
#endif
        if(f>300)addPortalBox(*b,2,.001f);useKV("");
        C.sc[2]=Q;bind(*b,C,2);if(prev){rtcReleaseScene(prev->sc);delete prev;}prev=b;state[2]=1;}
      C.sc[2].time=time0*2;}
    if(s==3||(s==2&&f>=300)){static SB*prev=nullptr;SB*b=new SB;ScenePar Q;memset(&Q,0,sizeof Q);Q.cursor=cur3;useKV(KD);
      float z=s==3?k.p.z:5;float flat=L==5||L==0?1-sst(386,419,f):(L==6?0:1);if(L==6)flat=0;seaA=flat;seaTilt=flat;buildSea(*b,Q,cl/24.f);seaLight(Q);seaA=1;seaTilt=1;
      Q.k[2]=sst(440,462,f);if(s==3&&f>446)b->add(SCR,V3(0,0,.42f+1.18f*sst(459,474,f)),V3(900,900,.001f),V3(1,1,1),M_SCREEN,1);Q.scrA=f>446?sst(449,468,f):0;Q.scrOff=.5f*(1-sst(461,474,f));
      float kf=flat*flat;Q.fogS=.010f*kf+1e-6f;Q.glowS=.09f*kf;Q.shaft*=kf;for(int i=0;i<Q.nsoft;i++)for(int c=0;c<3;c++)Q.softs[i].col[c]*=.10f+.90f*kf;Q.lampE*=1-.45f*(1-flat);S->dg[3]=1-sst(380,392,f);
      useKV("");C.sc[3]=Q;bind(*b,C,3);if(prev){rtcReleaseScene(prev->sc);delete prev;}prev=b;}
  };
}
