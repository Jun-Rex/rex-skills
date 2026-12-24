struct Shot{function<void(int,Ctx&)>frame;float pure=0;float fov=40,lens=0,focus=5;float bloom=.12f,bspread=.55f,streak=.1f,stTh=2,ghost=.01f,expo=1,contrast=1.1f,satu=1.15f,vig=.5f,ca=.004f,grain=.03f;V3 stCol{.6f,.8f,1},lift{0,0,0},gain{1,1,1};
  struct Dust{V3 p;float r;V3 c;int sc;};vector<Dust>dust;float dg[4]={1,1,1,1};int litScene=0;bool dustLit=false;V3 dustShade{.05f,.09f,.16f},dustSun{1.f,.72f,.42f};};
static void look(ispc::Cam&c,V3 o,V3 t,float roll){V3 f=norm(t-o),r=norm(cross(f,V3(0,0,1))),u=cross(r,f);float a=roll*M_PI/180,ca=cosf(a),sa=sinf(a);V3 r2=r*ca+u*sa,u2=u*ca-r*sa;put(c.o,o);put(c.f,f);put(c.r,r2);put(c.u,u2);}
// 空气里的尘埃: 按薄透镜弥散圆直接画光斑, 没有噪点
static void sprites(const Shot&s,const Ctx&C,vector<float>&img,const vector<float>&dep,const vector<float>&sid,int W,int H){
  V3 o(C.c0.o[0],C.c0.o[1],C.c0.o[2]),f(C.c0.f[0],C.c0.f[1],C.c0.f[2]),r(C.c0.r[0],C.c0.r[1],C.c0.r[2]),u(C.c0.u[0],C.c0.u[1],C.c0.u[2]);
  for(auto d:s.dust){if(s.dg[d.sc]<=0)continue;d.c=d.c*s.dg[d.sc];if(d.sc!=C.camScene){bool ok=false;for(int k=0;k<C.npo;k++)if(C.po[k].src==C.camScene&&C.po[k].dst==d.sc){d.p=pinv(C.po[k],d.p);d.r/=C.po[k].s;ok=true;}if(!ok)continue;}V3 q=d.p-o;float z=dot(q,f);if(z<C.focus*0.06f)continue;float sx=(dot(q,r)/z/C.tanx*.5f+.5f)*W,sy=(.5f-dot(q,u)/z/C.tany*.5f)*H;
    float k=H*.5f/C.tany;float coc=fabsf(C.lens*(z-C.focus)/(z*C.focus))*k;float rp=d.r/z*k;float R=sqrtf(coc*coc+rp*rp+.35f*.35f);float big=d.sc<2?1-sst(H*.010f,H*.017f,R):(R>H*.12f?0.f:1.f);if(big<=0)continue; // 前两站离镜头太近的灰尘淡掉，不然糊成一个大圆片
    if(sx<-R||sy<-R||sx>W+R||sy>H+R)continue;float e=min(1.f,rp*rp/(R*R))*big;float zz=sqrtf(dot(q,q));
    int x0=max(0,(int)(sx-R-1)),x1=min(W-1,(int)(sx+R+1)),y0=max(0,(int)(sy-R-1)),y1=min(H-1,(int)(sy+R+1));
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){if(dep[y*W+x]<zz||(int)sid[y*W+x]!=d.sc)continue;float dx=(x+.5f-sx)/.93f,dy=y+.5f-sy;float l=sqrtf(dx*dx+dy*dy);float m=min(1.f,max(0.f,R-l+.5f));if(m<=0)continue;float rim=.75f+.5f*(l/R)*(l/R);float*p=&img[(y*W+x)*3];p[0]+=d.c.x*e*m*rim;p[1]+=d.c.y*e*m*rim;p[2]+=d.c.z*e*m*rim;}}
}
static void sky(ScenePar&s,V3 t,V3 h,V3 b){s.skyD=P("skyD",1e5f);put(s.skyT,t);put(s.skyH,h);put(s.skyB,b);}

// ================= 第 2 站: 灯阵
static void buildPixel(SB&b,ScenePar&s){
  s.unit=1;s.lampE=P("lampE",9);s.pulse=14;s.grain=26;put(s.amb,V3(.02f,.02f,.03f));
  {float k[8]={P("k0",16),P("k1",.10f),P("k2",16),P("k3",.4f),P("k4",.04f),P("k5",.06f),P("k6",.3f),P("k7",.03f)};memcpy(s.k,k,32);}
  int cx=P("gx",128),cy=P("gy",84);float rmax=P("rmax",95);
  const float sx[3]={-.285f,0,.285f};const V3 rgb[3]={{1.f,.022f,.012f},{.03f,1.f,.07f},{.02f,.085f,1.f}};
  const V3 blk(.045f,.045f,.050f);
  for(int y=0;y<180;y++)for(int x=0;x<320;x++){
    float X=x-160,Y=90-y;float dd=hypotf(x-cx,y-cy);float lv=powf(G(x,y)/255.f,2.0f);
    if(dd>rmax)continue;
    for(int k=0;k<3;k++)b.add(LAMP,V3(X+sx[k],Y,0),V3(1,1,1),rgb[k],M_LAMP,.03f,lv,h2(x,y,k));
    b.add(BOX,V3(X,Y+.5f,-.07f),V3(.5f,.045f,.055f),blk,M_BLACK,.24f,0,h2(x,y,5),0,.45f);
    b.add(BOX,V3(X+.5f,Y,-.07f),V3(.034f,.455f,.055f),blk,M_BLACK,.24f,0,h2(x,y,6),0,.45f);
    if(dd<48){
      for(int k=0;k<3;k++){float x0=X+sx[k];float se=h2(x,y,10+k);
        for(int q=-1;q<=1;q+=2)b.add(BOX,V3(x0,Y+q*.255f,-.135f),V3(.10f,.03f,.018f),SILVER,M_METAL,.20f,0,se,0,.4f);  // 托架
        b.add(CYL,V3(x0,Y+.255f,-.30f),V3(.030f,.030f,.155f),COPPER,M_METAL,.22f,0,se);
        b.add(BOX,V3(x0-.14f,Y,-.36f),V3(.026f,.5f,.022f),COPPER,M_METAL,.20f,0,se,0,.35f);
        b.add(BOX,V3(x0+.03f,Y+.36f,-.46f),V3(.075f,.045f,.012f),V3(.42f,.40f,.75f),M_METAL,.25f,0,se,0,.4f);
        b.add(BOX,V3(x0-.055f,Y+.36f,-.435f),V3(.03f,.055f,.02f),GOLD,M_METAL,.20f,0,se,0,.4f);
        b.add(BOX,V3(x0+.105f,Y+.36f,-.435f),V3(.026f,.055f,.02f),GOLD,M_METAL,.20f,0,se,0,.4f);
        b.add(BOX,V3(x0+.02f,Y-.10f,-.47f),V3(.085f,.19f,.012f),V3(.72f,.74f,.80f),M_METAL,.24f,0,se,0,.4f);
        b.add(CYL,V3(x0+.105f,Y+.25f,-.45f),V3(.02f,.02f,.03f),GOLD,M_METAL,.20f,0,se);
      }
      b.add(BOX,V3(X,Y+.435f,-.405f),V3(.5f,.030f,.02f),SILVER,M_METAL,.22f,0,h2(x,y,21),0,.35f);
      b.add(BOX,V3(X,Y+.30f,-.415f),V3(.5f,.018f,.015f),COPPER,M_METAL,.22f,0,h2(x,y,22),0,.35f);
      b.add(BOX,V3(X,Y-.42f,-.41f),V3(.5f,.055f,.02f),GOLD,M_METAL,.22f,0,h2(x,y,23),0,.3f);
    }
  }
  {int lx=P("lx",127);int lk=P("lk",2);float x0=lx-160+sx[lk]-.14f;float ly=P("ly",0);auto ln=[&](float y0,float y1,float w){b.add(BOX,V3(x0,(y0+y1)*.5f,-.325f),V3(w,(y1-y0)*.5f,w),V3(.25f,.80f,1),M_GLOW,.3f,P("line",6));};
   if(ly==0)ln(-95,95,.008f);else{const int n=12;float a=ly-1.1f;ln(-95,a,.008f);for(int i=0;i<n;i++)ln(a+1.1f*i/n,a+1.1f*(i+1)/n,.008f+(.0024f-.008f)*(i+1)/n);ln(ly,95,.0024f);}}
  b.add(BOX,V3(0,0,-.56f),V3(400,400,.06f),V3(.006f,.016f,.018f),M_BLACK,.20f);
}
static void pixelLight(ScenePar&s){
  sky(s,V3(.010f,.014f,.024f),V3(.006f,.008f,.014f),V3(.0f,.0f,.0f));
  soft(s,V3(.35f,.9f,P("se",.42f)),V3(0,0,1),.62f,.15f,.03f,V3(.80f,.92f,1.10f)*P("sb",2.2f));
  soft(s,V3(-.75f,.55f,P("se",.42f)),V3(0,0,1),.42f,.15f,.03f,V3(.50f,.74f,1.15f)*P("sb",2.2f));
  soft(s,V3(-.95f,.25f,.42f),V3(0,0,1),.12f,.6f,.06f,V3(.40f,.62f,1.10f)*P("sb",2.2f));
  soft(s,V3(.45f,.10f,1),V3(0,1,0),.05f,1.0f,.03f,V3(1.f,.95f,.88f)*P("sb",2.2f));
  s.fogS=P("fog",.010f);put(s.fogT,V3(.012f,.018f,.034f));put(s.fogB,V3(.012f,.018f,.034f));s.fogZ0=-1;s.fogZ1=1;s.glowS=P("gS",.05f);s.glowH=P("gH",.5f);s.glowMode=0;
}

// ================= 第 4 站: 铜线立交桥
struct LayerD{float p,w,t,z;};static vector<LayerD>LY;
static void buildChip(SB&b,ScenePar&s){
  s.unit=1;s.lampE=1;s.pulse=P("pulse",26);s.grain=P("grain",2.6f);put(s.amb,V3(.05f,.035f,.03f));
  {float k[8]={P("ox",.25f),P("gn",.045f),P("gt",.10f),0,0,0,0,0};memcpy(s.k,k,32);}
  const V3 COPPER(.96f,P("cg",.50f),P("cb",.29f)),AMBER(.98f,.60f,.30f),GOLD(1.f,.72f,.32f);
  float p=P("p0",4.6f),z=0;LY.clear();for(int k=0;k<10;k++){float w=p*.50f,t=p*.36f;LY.push_back({p,w,t,z});float pn=p*P("pr",.76f);z-=t*.5f+pn*.36f*.5f+p*.40f*P("zs",1.35f);p=pn;}
  float R0=P("R0",64);float hole=P("hole",9.5f);
  auto inHole=[&](float x,float y,float k){float a=atan2f(y,x);float r=hypotf(x*.80f,y)*(1+.16f*sinf(a*3+1.f+k*.5f));return r<hole*(1-.055f*k);};
  for(int k=0;k<10;k++){auto&L=LY[k];Rnd r(100+k);bool dx=k%2==0;float R=k<5?R0:min(R0,40.f);
    int n=R/L.p;
    for(int i=-n;i<=n;i++){float c=(i+.5f)*L.p;float a=-R;
      while(a<R){float len=L.p*r.r(5,k<3?18:30);float e=min(R,a+len);float gap=L.p*r.r(.5f,1.0f);bool skip=r()<.06f+.015f*k;
        // 按洞口切段
        float x0=a;auto emitSeg=[&](float s0,float s1){if(s1-s0<L.w*P("mins",3.f))return;bool sig=r()<P("sig",.10f);float cc=(s0+s1)*.5f,hl=(s1-s0)*.5f;V3 col=r()<.22f?AMBER:(r()<.12f?GOLD:COPPER);
          float ww=L.w*(r()<.15f?1.35f:1.f);
          float Rz[9]={0,1,0,-1,0,0,0,0,1};V3 pos=dx?V3(cc,c,L.z):V3(c,cc,L.z);
          bool drop=P("nobar",0)>0&&((fabsf(pos.x-2.66f)<.12f&&fabsf(pos.y+4.32f)<.12f&&fabsf(L.z+14.63f)<.9f)||(fabsf(pos.x+.47f)<.12f&&fabsf(pos.y+2.04f)<.12f&&fabsf(L.z+14.63f)<.9f)||(fabsf(pos.x-4.63f)<.12f&&fabsf(pos.y+4.32f)<.12f&&fabsf(L.z+14.20f)<.3f)); // 挡住编码的三根，让开
          b.add(BOX,pos,V3(hl,ww*.5f,L.t*.5f),col,sig?M_WIRE:M_METAL,r.r(P("r0",.13f),P("r1",.28f)),sig?P("sigE",9.f):0,r(),pos.x*0+cc,.16f,dx?ID9:Rz);if(drop)b.v[BOX].pop_back();
          // 过孔柱: 落到下一层
          if(k<9){auto&N=LY[k+1];float pv=N.p;int m0=ceilf(s0/pv-.5f),m1=floorf(s1/pv-.5f);
            for(int m=m0;m<=m1;m++){float q=(m+.5f)*pv;if(q<s0+L.w*.3f||q>s1-L.w*.3f)continue;if(r()>(k<3?.30f:.22f))continue;float zt=L.z-L.t*.5f,zb=N.z+N.t*.5f;float rv=min(N.w*.42f,L.w*.36f);
              V3 pp=dx?V3(q,c,(zt+zb)*.5f):V3(c,q,(zt+zb)*.5f);if(inHole(pp.x,pp.y,k+1)&&r()<.8f)continue;
              b.add(CYL,pp,V3(rv,rv,(zt-zb)*.5f+.02f),r()<.5f?SILVER*.9f:COPPER,M_METAL,.24f,0,r());if(drop)b.v[CYL].pop_back();
              if(k<4){b.add(CYL,V3(pp.x,pp.y,zb+.04f*L.p*.25f),V3(rv*1.28f,rv*1.28f,L.p*.018f),GOLD,M_METAL,.22f,0,r());}}}
          };
        if(!skip){bool bridge=r()<P("bridge",.10f);
          if(bridge)emitSeg(a,e);else{float st=L.p*.25f;float q=a;bool on=false;float so=a;for(;q<=e;q+=st){float X=dx?q:c,Y=dx?c:q;bool h=inHole(X,Y,k);if(!h&&!on){on=true;so=q;}if((h)&&on){on=false;emitSeg(so,q-st+r.r(-.5f,.3f)*L.p);}}if(on)emitSeg(so,e);}}
        a=e+gap;}
    }
  }

}
static void chipLight(ScenePar&s){
  sky(s,V3(.05f,.06f,.10f)*P("sk",1),V3(.030f,.040f,.085f)*P("sk",1),V3(.004f,.012f,.030f));
  soft(s,V3(-.75f,.35f,.62f),V3(0,0,1),.50f,.42f,.12f,V3(5.2f,3.9f,2.7f)*P("key",1));      // 暖主光
  soft(s,V3(.95f,-.25f,.35f),V3(0,0,1),.16f,.75f,.08f,V3(.55f,1.55f,4.6f)*P("rim",1));       // 冷轮廓光
  soft(s,V3(.1f,.3f,1),V3(0,1,0),1.1f,.10f,.05f,V3(2.4f,2.5f,2.7f)*P("top",1));             // 顶上长条灯
  soft(s,V3(.2f,1,.12f),V3(0,0,1),.8f,.10f,.08f,V3(.9f,1.4f,2.6f)*P("rim",1));
  put(s.sunD,norm(V3(-.52f,.30f,.80f)));put(s.sunC,V3(1.f,.80f,.58f)*P("sun",7));s.sunCone=.045f;
  s.fogS=P("fog",.013f);put(s.fogT,V3(.040f,.046f,.075f)*P("fogc",1));put(s.fogB,V3(.010f,.060f,.150f)*P("fogb",1));s.fogZ1=P("fz1",2);s.shaft=P("shaft",.05f);
}

// ================= 第 5/6 站: 数字海
struct Wave{float a,cx,cy;};
static float seaA=1,seaTilt=1,seaAng=0;
static float seaH(float x,float y,float t){ // 近处小涌浪, 远处立起一道巨浪
  float h=P("w1",.55f)*sinf(.21f*y+.06f*x+t*1.5708f)+P("w2",.35f)*sinf(.33f*x-.13f*y+1.3f+t*1.5708f)+.12f*sinf(.8f*x+.5f*y+t*3.1416f);
  float yc=P("wy",40)+4*sinf(x*.035f+.5f);float d=(y-yc)/P("ww",26.f);float A=P("wa",26)*(1-.25f*sinf(x*.03f+2.f));
  h+=d<0?A*expf(-d*d*P("wf",1.6f)):A*expf(-d*d*3.2f);
  return h*seaA;}
static void buildSea(SB&b,ScenePar&s,float t){
  s.unit=1;s.lampE=P("digE",5.5f);s.grain=P("dgrain",22);s.pulse=20;put(s.amb,V3(.02f,.025f,.04f));
  {float k[8]={P("side",.05f),P("edge",.5f),0,0,0,0,0,0};memcpy(s.k,k,32);}
  float tilt=P("tilt",30)*M_PI/180*seaTilt;float dh=P("dh",.62f);
  for(int gy=0;gy<180;gy++)for(int gx=0;gx<320;gx++){
    float X=gx-160+.5f,Y=90-gy-.5f;if(abs(X-P("camx",-22))>P("xr",175))continue;int v=G(gx,gy);
    float e=.4f;float h=seaH(X,Y,t);V3 tx=norm(V3(2*e,0,seaH(X+e,Y,t)-seaH(X-e,Y,t))),ty=norm(V3(0,2*e,seaH(X,Y+e,t)-seaH(X,Y-e,t)));V3 nn=norm(cross(tx,ty));tx=norm(cross(ty,nn));
    float R[9]={tx.x,tx.y,tx.z,ty.x,ty.y,ty.z,nn.x,nn.y,nn.z};V3 c(X,Y,h);
    b.add(BOX,c-nn*.16f,V3(.475f,.475f,.12f),V3(.010f,.012f,.016f),M_BLACK,P("tr",.16f),0,h2(gx,gy),0,.30f,R);
    V3 y2=ty*cosf(tilt)+nn*sinf(tilt),n2=nn*cosf(tilt)-ty*sinf(tilt);float Rd[9]={tx.x,tx.y,tx.z,y2.x,y2.y,y2.z,n2.x,n2.y,n2.z};
    char q[8];int nd=snprintf(q,8,P("pad",0)>0?"%03d":"%d",v);float cw=nd==1?P("cw1",.80f):P("cw",.60f);float adv=.80f*dh*cw;float lv=powf(v/255.f,1.6f);float lift=.5f*dh*sinf(tilt)+.10f*dh*cosf(tilt)+.0f;
    
    for(int i=0;i<nd;i++){int slot=nd==3?i:(nd==2?i+1:1);V3 pp=c+tx*((i-(nd-1)*.5f)*adv)+nn*(lift+.0f)-ty*.04f;
      b.add(DIG+(q[i]-'0'),pp,V3(dh*cw,dh,dh),V3(.30f,.34f,.42f),M_DIGIT,P("dr",.24f),lv+(v==0?0.f:.02f),h2(gx,gy,i),slot,.2f,Rd);}
  }
}
static void seaLight(ScenePar&s){
  sky(s,V3(.004f,.007f,.016f),V3(.055f,.115f,.23f)*P("sk",1),V3(.002f,.003f,.006f));s.skyD=P("skyD",60);
  soft(s,V3(.15f,1,.22f),V3(0,0,1),1.1f,.10f,.05f,V3(1.6f,2.4f,3.8f)*P("key",2));        // 浪后面的逆光
  soft(s,V3(-.2f,-.55f,1),V3(0,1,0),1.3f,.09f,.03f,V3(1.5f,1.9f,2.5f)*P("top",1));       // 头顶长条灯, 扫过每个数字的正面
  soft(s,V3(.95f,.15f,.30f),V3(0,0,1),.25f,.35f,.12f,V3(3.4f,1.7f,.7f)*P("rim",1));      // 右侧一点暖光
  soft(s,V3(-1,-.1f,.35f),V3(0,0,1),.12f,.5f,.05f,V3(.6f,1.2f,2.6f)*P("rim",1));
  put(s.sunD,norm(V3(-.25f,.86f,.42f)));put(s.sunC,V3(.55f,.78f,1.1f)*P("sun",2));s.sunCone=.05f;
  s.fogS=P("fog",.010f);put(s.fogT,V3(.022f,.034f,.062f)*P("fogc",1));put(s.fogB,V3(.022f,.034f,.062f)*P("fogc",1));s.fogZ0=-1;s.fogZ1=30;s.glowS=P("gS",.25f);s.glowH=P("gH",2.5f);s.glowMode=1;s.shaft=P("shaft",.03f);
}

#include "film.h"
static void buildShot(const string&n,SB*sb,Ctx&C,Shot&sh){
  sh.pure=P("pure",.3f);sh.ca=P("ca",.0035f);sh.grain=P("gr",.035f);sh.vig=P("vig",.55f);
  if(n=="film"){filmShot(sb,C,sh);return;}
  printf("只有 film 这一个镜头\n");exit(1);
}
