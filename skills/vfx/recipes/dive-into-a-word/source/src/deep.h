// ================= 第 4 站两头: 塑封小球层 + 城市最底下的开关层
#pragma once
static const int SPH=13;
static float dpBits=0;                 // 0..1: 开关上方的 0/1 长出来多少
static const float dpZeroH=.8f;        // 大「0」的半字高 (字高 1.6)
static char dpCode[25]="111001001011110110100000";  // E4 BD A0
static int dpZeroI=14;           // 从左数第 15 个, 是 0
static const float dpPitch=.80f;
static float dpCodeX(int i){return (i+.5f+.5f*(i/8)-12.5f)*dpPitch;}
static float dpFloorZ(){return LY[9].z-3.0f;}
static V3 dpZeroCenter(){return V3(dpCodeX(dpZeroI),0,dpFloorZ()+1.30f);}
static void dpFrame(V3 z,float*R){z=norm(z);V3 a=norm(cross(fabsf(z.z)<.9f?V3(0,0,1):V3(1,0,0),z)),b=cross(z,a);float q[9]={a.x,a.y,a.z,b.x,b.y,b.z,z.x,z.y,z.z};memcpy(R,q,36);}
static V3 dpAxis(float z){float u=(36-z)/29.f;return V3(7.5f*u,-9.5f*u,z);}   // 通道中心线
static V3 dpWire(float z,float rad=1.80f,float da=0){ // 贴着通道边慢慢绕下去的金线
  V3 c=dpAxis(z),d=norm(V3(7.5f,-9.5f,-29)),a=norm(cross(d,V3(0,0,1))),b=cross(d,a);float t=(36-z)/29.f;float an=2.5f+1.5f*t+.22f*sinf(t*7)+da;rad+=.16f*sinf(t*9+1);
  return c+a*(cosf(an)*rad)+b*(sinf(an)*rad);}
static void dpTube(SB&b,V3 p,V3 q,float r,V3 col,int mat,float rough,float em,float seed){float R[9];V3 d=q-p;float l=sqrtf(dot(d,d));dpFrame(d,R);b.add(CYL,(p+q)*.5f,V3(r,r,l*.5f+r*.10f),col,mat,rough,em,seed,0,.18f,R);}
static void addEpoxy(SB&b){
  Rnd r(4141);V3 ax=norm(V3(7.5f,-9.5f,-29));
  const float cs=2.6f;const int GX=20,GZ=13;static vector<vector<pair<V3,float>>>g;g.assign(GX*GX*GZ,{});
  auto ci=[&](float v,int n,float o){return min(n-1,max(0,(int)floorf((v+o)/cs)));};
  vector<V3>lw;for(int i=0;i<=60;i++)lw.push_back(dpWire(37-i*.52f));
  auto place=[&](V3 p,float R,float ov){
    V3 q=p-dpAxis(36);float al=dot(q,ax);V3 pe=q-ax*al;float d=sqrtf(dot(pe,pe));
    if(d-R<1.60f-(R<.7f?.22f:0.f))return false;
    float dl=1e9f;if(d-R<4.5f){for(auto&w:lw){V3 e=p-w;dl=min(dl,sqrtf(dot(e,e)));}if(dl<R+.40f)return false;}else dl=d;
    int X=ci(p.x,GX,26),Y=ci(p.y,GX,26),Z=ci(p.z,GZ,-4);
    for(int z=max(0,Z-2);z<=min(GZ-1,Z+2);z++)for(int y=max(0,Y-2);y<=min(GX-1,Y+2);y++)for(int x=max(0,X-2);x<=min(GX-1,X+2);x++)for(auto&s:g[(z*GX+y)*GX+x]){V3 e=p-s.first;float m=(R+s.second)*ov;if(dot(e,e)<m*m)return false;}
    g[(Z*GX+Y)*GX+X].push_back({p,R});
    float near=expf(-max(0.f,dl-R)/1.6f);float em=0;if(r()<.30f+.35f*near)em=(.006f+.050f*near*r.r(.3f,1.f))*(R<.9f?1.f:.35f);
    float t=r();V3 c=t<.2f?V3(.55f,.62f,.70f):V3(.36f,.44f,.54f);
    if(t>.50f){float q=r();b.add(SPH,p,V3(R,R,R),q<.62f?V3(.42f,.54f,.68f):q<.90f?V3(.70f,.78f,.86f):V3(.72f,.54f,.36f),M_METAL,.05f,0,r());}       // 少数镜面石英, 把线光反得更亮
    else b.add(SPH,p,V3(R,R,R),c,M_BLACK,.05f,em,r());
    return true;};
  struct T{int n;float a,b,ov,rad;};
  const T ts[]={{1500,1.7f,2.6f,.97f,22},{5000,1.0f,1.7f,.97f,22},{9000,.6f,1.0f,.97f,20},{26000,.3f,.6f,.96f,8}};
  for(auto&k:ts)for(int i=0;i<k.n;i++){float an=r.r(0,6.2831853f),z=r.r(7.3f,35.7f),q=k.rad<21?1.5f+(k.rad-1.5f)*powf(r(),.75f):k.rad*sqrtf(r());float R=r.r(k.a,k.b);V3 c=k.rad<21?dpAxis(z):dpAxis(z)*V3(.5f,.5f,1);V3 p(c.x+cosf(an)*q,c.y+sinf(an)*q,z);if(z-R<6.6f)continue;place(p,R,k.ov);}
  // 球缝里的细小光点: 让每颗球面上都有东西可反
  for(int i=0;i<760;i++){float z=r.r(7.5f,36),an=r.r(0,6.2831853f),q=1.75f+6.f*powf(r(),1.7f);V3 c=dpAxis(z);V3 p(c.x+cosf(an)*q,c.y+sinf(an)*q,z);float R=r.r(.022f,.066f);
    int X=ci(p.x,GX,26),Y=ci(p.y,GX,26),Z=ci(p.z,GZ,-4);bool in=false;for(int zz=max(0,Z-1);zz<=min(GZ-1,Z+1)&&!in;zz++)for(int y=max(0,Y-1);y<=min(GX-1,Y+1)&&!in;y++)for(int x=max(0,X-1);x<=min(GX-1,X+1)&&!in;x++)for(auto&s:g[(zz*GX+y)*GX+x]){V3 e=p-s.first;if(dot(e,e)<s.second*s.second)in=true;}
    if(in)continue;b.add(SPH,p,V3(R,R,R),r()<.82f?V3(.35f,.80f,1.f):V3(1.f,.62f,.28f),M_GLOW,.3f,r.r(9,26),r());}
  // 金线和并排的亮线
  const int N=64;float s=0;
  for(int i=0;i<N;i++){float z0=37-i*33.f/N,z1=37-(i+1)*33.f/N;V3 p=dpWire(z0),q=dpWire(z1);dpTube(b,p,q,.35f,V3(1.f,.72f,.32f),M_METAL,.16f,0,.37f);
    V3 a=dpWire(z0,1.46f,.24f),c=dpWire(z1,1.46f,.24f),d=c-a;float l=sqrtf(dot(d,d));dpTube(b,a,c,.036f,V3(.55f,.90f,1.f),M_GLOW,.3f,40.f,0);
    float R[9],Rx[9];dpFrame(d,R);memcpy(Rx,R+6,12);memcpy(Rx+3,R,12);memcpy(Rx+6,R+3,12);V3 mid=(a+c)*.5f;b.add(BOX,mid,V3(l*.5f+.004f,.055f,.055f),V3(.8f,.86f,.95f),M_WIRE,.15f,90,.42f,s+l*.5f,.1f,Rx);s+=l;}
}
static void dpDigit(SB&b,V3 c,float h,float on,float gain,float seed){ // on: 1 -> 数字 1, 0 -> 数字 0, 中间缩一下换过去
  if(dpBits<=.001f)return;float g=sst(0,1,dpBits);float s1=sst(.45f,.85f,on),s0=1-sst(.15f,.55f,on);
  for(int k=0;k<2;k++){float s=(k?s1:s0)*g;if(s<.02f)continue;float hh=h*s;float w=k?1.f:.92f;b.add(DIG+k,V3(c.x,c.y,c.z-(1-g)*.3f),V3(hh*w,hh,h*.55f*s),k?V3(.30f,.42f,.58f):V3(.20f,.28f,.42f),M_DIGIT,.20f,(k?1.f:.12f)*gain*s,seed,0,.2f);}
}
static void addFloor(SB&b,ScenePar&s,float ph){
  float zb=dpFloorZ();s.fogZ0=zb;ph-=floorf(ph);Rnd r(7);const float F=17,py=.36f,px=.72f;
  const V3 SI(.30f,.40f,.58f),GATE(.62f,.68f,.76f),CY(.22f,.80f,1.f),GOLD2(1.f,.74f,.36f),CU(.96f,.52f,.30f);
  const float zx=dpCodeX(dpZeroI),wx=.30f,wy=.60f,band=1.08f;      // 大 0 下面的井口
  // 地板: 深色硅面, 井口留空
  auto slab=[&](float x0,float x1,float y0,float y1,float z,float hz,V3 c,int m,float ro,float e){b.add(BOX,V3((x0+x1)*.5f,(y0+y1)*.5f,z),V3((x1-x0)*.5f,(y1-y0)*.5f,hz),c,m,ro,e,.3f);};
  auto holed=[&](float X,float Y,float z,float hz,V3 c,int m,float ro,float e){slab(-X,zx-wx,-Y,Y,z,hz,c,m,ro,e);slab(zx+wx,X,-Y,Y,z,hz,c,m,ro,e);slab(zx-wx,zx+wx,-Y,-wy,z,hz,c,m,ro,e);slab(zx-wx,zx+wx,wy,Y,z,hz,c,m,ro,e);};
  holed(200,200,zb-.10f,.06f,V3(.016f,.030f,.055f),M_BLACK,.16f,0);
  for(int q=-1;q<=1;q+=2){b.add(BOX,V3(zx+q*(wx+.02f),0,zb-1.6f),V3(.02f,wy+.04f,1.55f),SI*.7f,M_METAL,.2f,0,.1f);b.add(BOX,V3(zx,q*(wy+.02f),zb-1.6f),V3(wx,.02f,1.55f),SI*.7f,M_METAL,.2f,0,.2f);
    b.add(BOX,V3(zx+q*(wx+.03f),0,zb+.03f),V3(.015f,wy+.045f,.015f),CY,M_GLOW,.3f,1.6f);b.add(BOX,V3(zx,q*(wy+.03f),zb+.03f),V3(wx+.045f,.015f,.015f),CY,M_GLOW,.3f,1.6f);}
  if(P("nobar",0)>0){float gx=(dpCodeX(15)+dpCodeX(16))*.5f;b.add(BOX,V3(gx,0,zb-.035f),V3(.24f,1.2f,.012f),V3(.003f,.004f,.006f),M_METAL,.6f,0,.3f);} // 两组中间盖一条黑，不让漏下来的阳光画出一块斑
  // 周围: 两条鳍一段栅极 = 一个开关
  int nf=F/py/2,ng=F/px;
  for(int i=-nf;i<=nf;i++){float yc=(i+.5f)*2*py;if(fabsf(yc)<band+.36f)continue;
    for(int q=-1;q<=1;q+=2)b.add(BOX,V3(0,yc+q*py*.5f,zb+.08f),V3(F,.050f,.14f),SI,M_METAL,.20f,0,r(),0,.3f);
    b.add(BOX,V3(0,yc+py,zb),V3(F,.035f,.05f),V3(.10f,.16f,.30f),M_METAL,.25f,0,r());
    for(int j=-ng;j<=ng;j++){float x=j*px;float off=h2(i,j,31),u=h2(i,j,32),len=.30f+.35f*h2(i,j,33);
      // 每周期开合一次: 相位固定, 开的时长各不相同
      float a=ph-off;a-=floorf(a);float on=sst(0,.09f,a)*(1-sst(len,len+.09f,a));
      float hy=.325f,xb=x+px*.5f;
      b.add(BOX,V3(x,yc,zb+.16f),V3(.085f,hy,.20f),GATE*(.85f+.3f*u),M_METAL,.18f,0,u,0,.3f);
      for(int q=-1;q<=1;q+=2)b.add(BOX,V3(x+q*.105f,yc,zb+.12f),V3(.018f,hy*.98f,.17f),V3(.16f,.24f,.42f),M_METAL,.3f,0,u);
      b.add(BOX,V3(x,yc,zb+.362f),V3(.034f,hy*.80f,.006f),V3(.05f,.10f,.16f)*(1-on)+CY*on,M_GLOW,.3f,.05f+5.0f*on,u);          // 一竖
      if(on>.02f)for(int q=-1;q<=1;q+=2)b.add(BOX,V3(x,yc+q*py*.5f,zb+.225f),V3(.175f,.056f,.008f),CY,M_GLOW,.3f,2.6f*on,u);   // 栅极两侧漏出来的沟道光
      for(int q=-1;q<=1;q+=2){float cv=h2(i*2+(q>0),j,34);if(cv<.80f){b.add(CYL,V3(xb,yc+q*py*.5f,zb+.30f),V3(.062f,.062f,.13f),cv<.3f?GOLD2:CU,M_METAL,.17f,0,cv);}}
      if(h2(i,j,35)<.5f)b.add(BOX,V3(xb,yc,zb+.445f),V3(.075f,.27f,.030f),h2(i,j,36)<.4f?GOLD2:CU,M_METAL,.17f,0,u,0,.3f);
      dpDigit(b,V3(x,yc,zb+.36f+.35f),.52f,on,1.1f,u);
    }}
  // 往上接进铜线城的接触柱, 只在远处和身后, 不挡中间
  {Rnd q(77);for(int i=0;i<420;i++){float x=(floorf(q.r(-23,23))+.5f)*px,y=(floorf(q.r(-23,23))+.5f)*2*py;float R=q.r(.05f,.11f);V3 c=q()<.5f?CU:SILVER*.85f;if(y<4.2f&&(y>-12.5f&&fabsf(x)<11))continue;b.add(CYL,V3(x,y,zb+1.75f),V3(R,R,1.35f),c,M_METAL,.2f,0,q());b.add(CYL,V3(x,y,zb+.52f),V3(R*1.7f,R*1.7f,.05f),GOLD2,M_METAL,.2f,0,q());}}
  // 正中一排: 24 个大开关, 三组, 写死的编码
  for(int g=0;g<3;g++){float x0=dpCodeX(g*8)-dpPitch*.5f,x1=dpCodeX(g*8+7)+dpPitch*.5f;
    auto seg=[&](float y,float hy,float z,float hz,V3 c,int m,float ro,float e){ // 井口处断开
      if(g==1&&fabsf(y)-hy<wy+.05f){b.add(BOX,V3((x0+zx-wx-.05f)*.5f,y,z),V3((zx-wx-.05f-x0)*.5f,hy,hz),c,m,ro,e,.5f);b.add(BOX,V3((x1+zx+wx+.05f)*.5f,y,z),V3((x1-zx-wx-.05f)*.5f,hy,hz),c,m,ro,e,.6f);}
      else b.add(BOX,V3((x0+x1)*.5f,y,z),V3((x1-x0)*.5f,hy,hz),c,m,ro,e,.7f);};
    for(int q=-1;q<=1;q+=2){seg(q*.36f,.10f,zb+.16f,.26f,SI*1.15f,M_METAL,.17f,0);seg(q*(band+.02f),.05f,zb+.10f,.20f,GOLD2,M_METAL,.16f,0);seg(q*(band-.10f),.016f,zb+.05f,.03f,CY,M_GLOW,.3f,1.2f);}}
  for(int i=0;i<24;i++){float x=dpCodeX(i);bool bit=dpCode[i]=='1';float d=.44f+.40f*i/23.f;float on=bit?min(1.f,1-sst(.20f+.06f*i/23.f,.28f+.06f*i/23.f,ph)+sst(d,d+.06f,ph)):0.f;
    if(i!=dpZeroI){
      b.add(BOX,V3(x,0,zb+.28f),V3(.17f,.74f,.38f),GATE*1.1f,M_METAL,.15f,0,h2(i,1,40),0,.25f);
      for(int q=-1;q<=1;q+=2)b.add(BOX,V3(x+q*.20f,0,zb+.22f),V3(.030f,.73f,.32f),V3(.16f,.24f,.42f),M_METAL,.28f,0,.2f);
      b.add(BOX,V3(x,0,zb+.664f),V3(.075f,.60f,.008f),V3(.05f,.10f,.16f)*(1-on)+V3(.42f,.90f,1.f)*on,M_GLOW,.3f,.04f+11.f*on,.1f);
      if(on>.02f)for(int q=-1;q<=1;q+=2)b.add(BOX,V3(x,q*.36f,zb+.425f),V3(.33f,.106f,.010f),CY,M_GLOW,.3f,5.f*on,.1f);}
    if((i%8)!=7)for(int q=-1;q<=1;q+=2){float xc=x+dpPitch*.5f;b.add(CYL,V3(xc,q*.80f,zb+.24f),V3(.10f,.10f,.34f),GOLD2,M_METAL,.15f,0,.3f);}
    bool z=i==dpZeroI;float h=z?dpZeroH*2:1.18f;dpDigit(b,z?dpZeroCenter():V3(x,0,zb+.67f+.38f),h,on,z?6.5f:(bit?2.4f:2.8f),h2(i,2,41));
  }
}
