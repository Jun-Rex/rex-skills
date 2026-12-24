// ================= 第 3 站: 排线 -> 电路板 -> 主芯片
static const float BDZ=-12;                       // 板面高度
static const V3 bdMask(.006f,.030f,.020f),bdCer(.40f,.26f,.15f),bdTin(.80f,.82f,.85f),bdCu(.95f,.55f,.32f),bdAu(1.f,.72f,.34f);
static float bdFz(float y){float t=min(1.f,max(0.f,y/42));float k=t*t*t*(t*(6*t-15)+10);return -1.f-10.93f*k;}   // 瀑布曲线
// 沿 a(远端, y 大) -> b(近端) 的一段导线, 局部 +x 朝 b, 脉冲就朝镜头跑
static void bdSeg(SB&b,V3 a,V3 e,float hw,float hz,V3 col,int mat,float rough,float em,float seed,float par,float ex=.2f,float ext=0){
  V3 d=e-a;float L=sqrtf(dot(d,d));if(L<1e-4f)return;V3 x=d*(1/L),y=norm(cross(V3(0,0,1),x)),z=cross(x,y);float R[9]={x.x,x.y,x.z,y.x,y.y,y.z,z.x,z.y,z.z};
  b.add(BOX,(a+e)*.5f,V3(L*.5f+ext,hw,hz),col,mat,rough,em,seed,par,ex,R);}
static void bdVia(SB&b,float x,float y,float r,float se){b.add(CYL,V3(x,y,BDZ+.035f),V3(r,r,.035f),bdAu,M_METAL,.20f,0,se);b.add(CYL,V3(x,y,BDZ+.045f),V3(r*.52f,r*.52f,.035f),V3(.004f,.006f,.006f),M_BLACK,.5f,0,se);}
// 贴片电容/电阻: 陶瓷体 + 两端银色端头 + 焊锡坡
static void bdChipC(SB&b,float x,float y,float s,bool alongY,int kind,float se){
  float R90[9]={0,1,0,-1,0,0,0,0,1};const float*R=alongY?R90:ID9;V3 ax=alongY?V3(0,1,0):V3(1,0,0);float hz=kind==1?.20f*s:(.46f+.10f*se)*s,hw=.50f*s,hl=.95f*s;float z=BDZ+.08f+hz;
  V3 body=kind==1?V3(.012f,.013f,.016f):bdCer*(.75f+.5f*se);
  b.add(BOX,V3(x,y,z),V3(hl*.72f,hw,hz),body,M_BLACK,.32f,0,se,0,.12f,R);
  for(int q=-1;q<=1;q+=2){V3 c=V3(x,y,z)+ax*(q*hl*.80f);b.add(BOX,c,V3(hl*.24f,hw*1.05f,hz*1.06f),bdTin,M_METAL,.24f,0,se+q*.1f,0,.30f,R);
    b.add(BOX,V3(x,y,BDZ+.07f)+ax*(q*hl*1.02f),V3(hl*.36f,hw*1.22f,.07f),bdTin,M_METAL,.16f,0,se+q*.2f,0,.45f,R);
    b.add(BOX,V3(x,y,BDZ+.07f+hz*.28f)+ax*(q*hl*1.09f),V3(hl*.10f,hw*.95f,hz*.30f),bdTin,M_METAL,.16f,0,se+q*.3f,0,.6f,R);}}
// 圆柱电解电容: 铝壳, 顶上压痕, 黑底座
static void bdCan(SB&b,float x,float y,float r,float h,float se){
  b.add(BOX,V3(x,y,BDZ+.35f),V3(r*1.08f,r*1.08f,.35f),V3(.012f,.012f,.014f),M_BLACK,.3f,0,se,0,.25f);
  b.add(CYL,V3(x,y,BDZ+.7f+h*.5f),V3(r,r,h*.5f),V3(.80f,.82f,.86f),M_METAL,.20f,0,se);
  b.add(CYL,V3(x,y,BDZ+1.25f),V3(r*1.03f,r*1.03f,.10f),V3(.55f,.57f,.60f),M_METAL,.25f,0,se);
  b.add(CYL,V3(x,y,BDZ+.7f+h+.02f),V3(r*.90f,r*.90f,.05f),V3(.70f,.72f,.76f),M_METAL,.30f,0,se);
  for(int q=-1;q<=1;q+=2)b.add(BOX,V3(x+q*r*1.2f,y,BDZ+.10f),V3(r*.30f,r*.28f,.10f),bdTin,M_METAL,.18f,0,se,0,.4f);}
// 一排海鸥翼引脚中的一根: p 在壳壁上, d 朝外
static void bdPin(SB&b,V3 p,V3 d,float w,float se,float out=1.f){
  V3 z(0,0,1);float zs=p.z,zf=BDZ+.17f;V3 a=p+d*(.95f*out),c=p+d*(1.65f*out),e=p+d*(3.3f*out);c.z=e.z=zf;
  bdSeg(b,p-d*.2f,a,w,.13f,bdTin,M_METAL,.16f,0,se,0,.35f,.05f);bdSeg(b,a,c,w,.13f,bdTin,M_METAL,.15f,0,se,0,.35f,.09f);bdSeg(b,c,e,w,.13f,bdTin,M_METAL,.16f,0,se,0,.35f,.05f);
  V3 m=(c+e)*.5f;m.z=BDZ+.05f;bdSeg(b,m-d*(1.05f*out),m+d*(1.15f*out),w*1.45f,.055f,bdTin,M_METAL,.14f,0,se,0,.4f);(void)zs;}
// 小芯片
static void bdIC(SB&b,float x,float y,float hx,float hy,float hz,float pit,float se){
  b.add(BOX,V3(x,y,BDZ+.30f+hz),V3(hx,hy,hz),V3(.010f,.011f,.013f),M_BLACK,.26f,0,se,0,.10f);b.add(CYL,V3(x-hx*.75f,y-hy*.75f,BDZ+.30f+2*hz),V3(hx*.07f,hx*.07f,.02f),V3(.05f,.05f,.055f),M_BLACK,.4f,0,se);
  int n=(hy*.92f)/pit;for(int i=-n;i<=n;i++)for(int q=-1;q<=1;q+=2)bdPin(b,V3(x+q*hx,y+i*pit,BDZ+.30f+hz*.8f),V3(q,0,0),pit*.26f,h2(i,q,(int)(se*999)),.55f);
  n=(hx*.92f)/pit;for(int i=-n;i<=n;i++)for(int q=-1;q<=1;q+=2)bdPin(b,V3(x+i*pit,y+q*hy,BDZ+.30f+hz*.8f),V3(0,q,0),pit*.26f,h2(i,q,(int)(se*999)+7),.55f);}

static void buildBoard(SB&b,ScenePar&s){
  s.unit=1;s.lampE=1;s.pulse=26;s.grain=P("bgrain",40);put(s.amb,V3(.030f,.034f,.040f));
  {float k[8]={.22f,.045f,.10f,0,0,0,0,0};memcpy(s.k,k,32);}
  const V3 LINE(.42f,.88f,1.f);const float PIT=1.1f,LS=.37f;       // 引脚间距; 亮线的脉冲相位
  auto lineTop=[&](V3 a,V3 e,float hw){V3 u(0,0,.012f);bdSeg(b,a+u,e+u,hw,.012f,LINE,M_GLOW,.3f,P("bline",2.6f),0,0,.2f,.03f);};
  // ---- 排线
  float arcE=0;
  {const int N=130;float arc=0;const float fp=PIT/3;V3 pv(0,-1,bdFz(0));
    for(int i=1;i<=N;i++){float y=-1+45.5f*i/N;V3 c(0,y,bdFz(y));V3 d=c-pv;float L=sqrtf(dot(d,d));float am=-(arc+L*.5f);arc+=L;
      V3 nx=norm(cross(d*(1/L),V3(-1,0,0)));if(nx.z<0)nx=nx*-1.f;
      if(y<44.f)bdSeg(b,c-nx*.12f,pv-nx*.12f,7.6f,.085f,V3(.30f,.115f,.022f),M_BLACK,.17f,0,.3f,0,.002f,.0f);
      for(int k=-19;k<=19;k++){float x=k*fp;V3 o(x,0,0);bool sig=k!=0&&h2(k,3)<.22f;bool fin=y>40.5f;
        if(k==0){bdSeg(b,c+o,pv+o,.105f,.05f,bdCu,M_WIRE,.26f,P("lineE",16.f),LS,am,.02f,.0f);V3 u=nx*.052f;bdSeg(b,c+o+u,pv+o+u,.045f,.012f,LINE,M_GLOW,.3f,P("bline",2.6f),0,0,.2f,.03f);}
        else bdSeg(b,c+o,pv+o,fin?.13f:.105f,fin?.07f:.045f,fin?bdAu:bdCu,sig?M_WIRE:M_METAL,.30f,sig?6.f:0,h2(k,4),am,.02f,.0f);}
      for(int q=-1;q<=1;q+=2)bdSeg(b,c+V3(q*7.25f,0,0),pv+V3(q*7.25f,0,0),.16f,.03f,bdAu,M_METAL,.2f,0,.5f,0,.2f,.02f);   // 边上的屏蔽线
      pv=c;}
    arcE=arc;lineTop(V3(0,46.5f,BDZ+.14f),V3(0,44.2f,BDZ+.14f),.07f);
    for(int k=-19;k<=19;k++)if(k%3){float y=46.95f+(k&1)*.55f;b.add(BOX,V3(k*fp,(46.4f+y)*.5f,BDZ+.04f),V3(.07f,(y-46.4f)*.5f+.05f,.04f),bdCu,M_METAL,.18f,0,h2(k,10));bdVia(b,k*fp,y,.14f,h2(k,11));}
    for(int k=-19;k<=19;k++)b.add(BOX,V3(k*fp,45.4f,BDZ+.07f),V3(.14f,1.2f,.06f),bdTin,M_METAL,.15f,0,h2(k,9),0,.4f);
  }
  // ---- 板子和下方深处的另一块板
  b.add(BOX,V3(0,40+170,BDZ-.6f),V3(300,170,.6f),bdMask,M_BLACK,.25f,0,.1f,0,.02f);
  b.add(BOX,V3(0,40-.05f,BDZ-.6f),V3(300,.06f,.42f),V3(.20f,.14f,.05f),M_BLACK,.5f,0,.2f);
  b.add(BOX,V3(0,20,-56),V3(300,120,.6f),bdMask*.7f,M_BLACK,.25f,0,.2f,0,.02f);
  {Rnd r(71);for(int i=0;i<2600;i++){float x=r.r(-130,130),y=r.r(-40,60);float l=r.r(4,26);bool d=r()<.5f;b.add(BOX,V3(x,y,-55.3f),d?V3(l*.5f,.16f,.06f):V3(.16f,l*.5f,.06f),bdCu,M_METAL,.25f,0,r());
      if(i%3==0)b.add(BOX,V3(x,y,-54.6f),V3(r.r(.6f,3),r.r(.6f,3),r.r(.3f,1)),V3(.012f,.013f,.015f),M_BLACK,.3f,0,r());
      if(r()<.30f)b.add(BOX,V3(x+1,y,-54.9f),V3(.13f,.13f,.10f),r()<.6f?V3(1.f,.55f,.20f):LINE,M_GLOW,.3f,r.r(3,14),r());}}
  // ---- 中央走线: 九根直通主芯片引脚, 正中是亮线
  {float yA=46.4f,yB=106.f;const int M=6;for(int i=-4;i<=4;i++){float x=i*PIT;bool sig=i&1;for(int m=0;m<M;m++){V3 e(x,yA+(yB-yA)*m/M,BDZ+.05f),a(x,yA+(yB-yA)*(m+1)/M,BDZ+.05f);float am=-((e.y+a.y)*.5f-44.5f+arcE);
        if(i==0){bdSeg(b,a,e,.22f,.075f,bdCu,M_WIRE,.16f,P("lineE",16.f),LS,am,.2f,.01f);lineTop(a+V3(0,0,.07f),e+V3(0,0,.07f),.07f);}
        else bdSeg(b,a,e,.20f,.055f,bdCu,sig?M_WIRE:M_METAL,.18f,sig?6.f:0,h2(i,31),am,.2f,.01f);}}
    for(int q=-1;q<=1;q+=2)for(float y=47;y<103;y+=1.5f)bdVia(b,q*5.6f,y,.30f,h2((int)(y*2),q));}      // 两侧一串缝合过孔
  // ---- 主芯片
  const float CX=26,CY=24,YC=132,ZP=-10.95f;
  b.add(BOX,V3(0,YC,-8.6f),V3(CX,CY,3),V3(.0085f,.0090f,.0105f),M_BLACK,.24f,0,.7f,0,.05f);
  b.add(BOX,V3(0,YC,ZP),V3(CX+.07f,CY+.07f,.10f),V3(.016f,.016f,.018f),M_BLACK,.3f,0,.7f,0,.2f);
  b.add(CYL,V3(-CX+3.4f,YC-CY+3.4f,-5.6f),V3(1.2f,1.2f,.03f),V3(.035f,.035f,.04f),M_BLACK,.15f,0,.1f);
  {int n=22;for(int i=-n;i<=n;i++){float x=i*PIT;bdPin(b,V3(x,YC-CY,ZP),V3(0,-1,0),.29f,h2(i,41));bdPin(b,V3(x,YC+CY,ZP),V3(0,1,0),.29f,h2(i,42));}
    for(int i=-20;i<=20;i++)for(int q=-1;q<=1;q+=2)bdPin(b,V3(q*CX,YC+i*PIT,ZP),V3(q,0,0),.29f,h2(i,43+q));
    // 亮线顺着引脚往上爬进壳里
    V3 p(0,YC-CY,ZP+.135f),a=p+V3(0,-.95f,0),c(0,p.y-1.65f,BDZ+.31f),e(0,p.y-3.3f,BDZ+.31f);V3 sd=norm(c-a),sn=norm(cross(sd,V3(1,0,0)));if(sn.z<0)sn=sn*-1.f;a=a+sn*.085f;c=c+sn*.085f; // 斜的那段要沿斜面抬起来，不然埋在引脚里，亮线就断了
    bdSeg(b,p,a,.09f,.012f,LINE,M_GLOW,.3f,P("bline",2.6f),0,0,.2f,.03f);bdSeg(b,a,c,.09f,.012f,LINE,M_GLOW,.3f,P("bline",2.6f),0,0,.2f,.04f);bdSeg(b,c,e,.09f,.012f,LINE,M_GLOW,.3f,P("bline",2.6f),0,0,.2f,.03f);
    // 引脚扇出
    Rnd r(51);for(int i=-n;i<=n;i++)if(abs(i)>4){float x=i*PIT;float l=2.5f+((abs(i)*7)%5)*1.9f+(r()<.3f?5:0);float y1=YC-CY-2.6f,y0=y1-l;bool sg=r()<.3f;bdSeg(b,V3(x,y1,BDZ+.05f),V3(x,y0,BDZ+.05f),.17f,.05f,bdCu,sg?M_WIRE:M_METAL,.18f,sg?7.f:0,r(),-(y0+y1)*.5f);bdVia(b,x,y0,.36f,r());}
    for(int i=-20;i<=20;i++)for(int q=-1;q<=1;q+=2){float l=2.5f+((abs(i)*7)%5)*1.7f,x1=q*(CX+2.6f);bdSeg(b,V3(x1,YC+i*PIT,BDZ+.05f),V3(x1+q*l,YC+i*PIT,BDZ+.05f),.17f,.05f,bdCu,M_METAL,.18f,0,r(),0);bdVia(b,x1+q*l,YC+i*PIT,.36f,r());}}
  // ---- 去耦电容群: 山脚的村镇
  {Rnd r(61);static const float cn[4][4]={{-11.6f,86.5f,2.7f,7.4f},{-17.8f,88.f,2.7f,7.4f},{-24.f,89.5f,2.7f,7.4f},{22.f,88.5f,3.f,8.4f}};for(auto&k:cn)bdCan(b,k[0],k[1],k[2],k[3],h2((int)k[0],3));
    auto town=[&](float x,float y,bool ay){float z0=r();if(z0<.05f){if(z0<.022f){b.add(BOX,V3(x,y,BDZ+.25f),V3(.42f,.62f,.2f),V3(.5f,.5f,.48f),M_BLACK,.3f,0,z0);b.add(BOX,V3(x,y,BDZ+.47f),V3(.24f,.34f,.06f),z0<.016f?V3(1.f,.50f,.16f):LINE,M_GLOW,.3f,8,z0);}return;}for(auto&k:cn)if(fabsf(x-k[0])<k[2]+1.6f&&fabsf(y-k[1])<k[2]+1.6f)return;float u=r();bdChipC(b,x+r.r(-.08f,.08f),y+r.r(-.08f,.08f),u<.14f?1.12f:u<.62f?.95f:.74f,ay,r()<.16f?1:0,r());};
    for(int q=-1;q<=1;q+=2){for(float x=7.4f;x<50;x+=1.62f)for(int j=0;j<5;j++)town(q*x,94.4f-j*2.75f+(j==0?0:r.r(-.2f,.2f)),true);
      for(float y=101;y<164;y+=1.62f)for(int j=0;j<5;j++)town(q*(39.5f+j*3.1f),y,false);}
    for(float x=-46;x<47;x+=2.05f)for(int j=0;j<3;j++)town(x,170+j*3.1f,true);}
  // ---- 前景大件
  bdCan(b,-10.2f,71,2.9f,7.2f,.31f);bdCan(b,-17.2f,73,2.9f,7.2f,.52f);bdCan(b,12.8f,57.5f,3.3f,8.2f,.73f);bdCan(b,-24.4f,75,2.9f,7.2f,.91f);bdCan(b,20.6f,60,3.3f,8.2f,.12f);
  bdIC(b,17,75,5.4f,5.4f,.75f,.72f,.35f);bdIC(b,-15,56,4.6f,6.2f,.7f,.72f,.62f);
  auto big=[&](float x,float y){if(fabsf(x)<6.6f&&y<106)return true;if(fabsf(x)<56&&y>81&&y<182)return true;struct Q{float x,y,a,b;};static const Q q[]={{-17,73,11.5f,5},{16.7f,58.5f,9.5f,5},{17,75,7.8f,7.8f},{-15,56,7,8.4f}};for(auto&k:q)if(fabsf(x-k.x)<k.a&&fabsf(y-k.y)<k.b)return true;return false;};
  // 远处的大件: 芯片和电容群
  struct B2{float x,y,a,b;};vector<B2>fb;
  {Rnd r(81);for(int i=0;i<420;i++){float x=r.r(-185,185),y=r.r(50,335);if(y>186&&y<240&&fabsf(x)<124&&r()<.7f)continue;bool c=r()<.5f;float a=c?r.r(1.8f,3.6f):r.r(4,11),e=c?a:a*r.r(.7f,1.3f);if(big(x,y)||big(x-a-2,y-e)||big(x+a+2,y+e)||big(x+a+2,y-e)||big(x-a-2,y+e))continue;bool ok=true;for(auto&k:fb)if(fabsf(x-k.x)<k.a+a+2.5f&&fabsf(y-k.y)<k.b+e+2.5f)ok=false;if(!ok)continue;fb.push_back({x,y,a,e});if(c)bdCan(b,x,y,a,a*(y>185?r.r(3.f,6.5f):r.r(1.8f,3.4f)),r());else bdIC(b,x,y,a,e,r.r(.6f,1.3f),.8f,r());}}
  {Rnd r(83);for(int i=0;i<26;i++){float x=-118+i*9.4f+r.r(-1.5f,1.5f),y=r.r(192,212)+(i&1)*22,a=r.r(3.5f,5.2f);bool ok=true;for(auto&k:fb)if(fabsf(x-k.x)<k.a+a+.6f&&fabsf(y-k.y)<k.b+a+.6f)ok=false;if(!ok)continue;fb.push_back({x,y,a,a});bdCan(b,x,y,a,a*(4.2f+3.4f*powf(r(),1.3f)),r());}}   // 主芯片背后的高塔
  auto busy=[&](float x,float y){if(big(x,y))return true;for(auto&k:fb)if(fabsf(x-k.x)<k.a+1.9f&&fabsf(y-k.y)<k.b+1.9f)return true;return false;};
  // ---- 铺满全板: 每列一束平行线, 一会儿靠左一会儿靠右, 中间走 45 度; 让出来的地方摆元件
  const float CW=7.2f,WP=.44f,JOG=3.4f;Rnd r(91);
  for(int c=-24;c<24;c++){float X0=c*CW+.3f;float ax=fabsf(X0+CW*.5f);bool far=ax>95;int nw=far?6:8;float wp=far?WP*1.3f:WP;
    float y=43;int st=r()<.5f;struct Sp{float a,b;int s;};vector<Sp>sp;while(y<340){float l=r.r(9,34);sp.push_back({y,y+l,st});y+=l+JOG+1.4f;st^=1;}
    for(int w=0;w<nw;w++){bool sig=r()<.16f;float se=r();float cy=(w-nw*.5f)*wp*.414f;
      auto run=[&](V3 e,V3 a){ // 从近到远切成小段, 碰到大件就断开并收一个过孔
        V3 d=a-e;float L=sqrtf(dot(d,d));int n=max(1,(int)(L/1.6f));int s0=-1;for(int i=0;i<=n;i++){V3 m=e+d*((i+.5f)/n);bool h=i==n||busy(m.x,m.y);if(!h&&s0<0)s0=i;if(h&&s0>=0){V3 p=e+d*((float)s0/n),q=e+d*((float)i/n);bdSeg(b,q,p,wp*.27f,.05f,bdCu,sig?M_WIRE:M_METAL,.18f,sig?6.f:0,se,-(p.y+q.y)*.5f,.2f,.02f);if(i<n)bdVia(b,q.x,q.y,wp*.46f,se);if(s0>0)bdVia(b,p.x,p.y,wp*.46f,se);s0=-1;}}};
      for(size_t i=0;i<sp.size();i++){auto&S=sp[i];float x=X0+.3f+w*wp+(S.s?JOG:0);float sg=S.s?1:-1;                       // 折角错开, 保持线距
        float ya=S.a+(i?cy*sg*1.f:0),yb=S.b-cy*sg*1.f;V3 e(x,ya,BDZ+.05f),a(x,yb,BDZ+.05f);run(e,a);
        if(i+1<sp.size()){float x2=x+(S.s?-JOG:JOG);run(a,V3(x2,sp[i+1].a-cy*sg*1.f,BDZ+.05f));}}}
    // 让出来的半边: 电容、电阻、过孔、测试焊盘
    for(auto&S:sp)for(float yy=S.a+1.2f;yy<S.b-1.f;){float xl=X0+(S.s?.2f:nw*wp+.5f),xr=xl+CW-nw*wp-.4f;float xm=(xl+xr)*.5f;float u=r();float hgt=1.6f;if(busy(xm-1.3f,yy)||busy(xm+1.3f,yy)){yy+=1.5f;continue;}
        if(u<.46f){float sc=r.r(.62f,1.05f);bool ay=r()<.35f;int kd=r()<.25f;bdChipC(b,xm,yy+(ay?sc:0),sc,ay,kd,r());hgt=ay?2.3f*sc+.5f:1.25f*sc+.35f;}
        else if(u<.70f){for(int i=0;i<4;i++)bdVia(b,xl+.35f+i*.78f,yy,r.r(.24f,.34f),r());hgt=.95f;}
        else if(u<.86f){for(int i=0;i<3;i++)b.add(BOX,V3(xl+.5f+i*.95f,yy+.2f,BDZ+.05f),V3(.30f,.52f,.05f),r()<.5f?bdAu:bdTin,M_METAL,.16f,0,r(),0,.35f);hgt=1.6f;}
        else if(u<.90f){b.add(BOX,V3(xm,yy+.3f,BDZ+.25f),V3(.55f,.34f,.2f),V3(.5f,.5f,.48f),M_BLACK,.3f,0,r());b.add(BOX,V3(xm,yy+.3f,BDZ+.47f),V3(.30f,.20f,.05f),r()<.65f?V3(1.f,.50f,.16f):LINE,M_GLOW,.3f,r.r(3,9),r());hgt=1.5f;}
        else{for(int i=0;i<2;i++)for(int j=0;j<2;j++){b.add(CYL,V3(xm-.8f+i*1.6f,yy+j*1.5f,BDZ+.08f),V3(.5f,.5f,.08f),bdTin,M_METAL,.14f,0,r());}hgt=3.0f;}
        yy+=hgt+.25f;}
  }
}
static void boardLight(ScenePar&s){
  sky(s,V3(.006f,.009f,.018f),V3(.050f,.076f,.130f)*P("bsk",1),V3(.002f,.004f,.006f));
  soft(s,V3(-.90f,.55f,.26f),V3(0,0,1),.40f,.20f,.10f,V3(6.4f,3.7f,1.9f)*P("bkey",1));      // 贴着板面的暖主光
  soft(s,V3(.95f,.42f,.24f),V3(0,0,1),.26f,.34f,.10f,V3(.50f,1.45f,4.0f)*P("brim",1));       // 冷轮廓光
  soft(s,V3(.05f,.55f,1),V3(0,1,0),1.3f,.07f,.04f,V3(3.0f,3.3f,3.8f)*P("btop",1));         // 头顶长条灯
  soft(s,V3(.0f,-.35f,1),V3(0,1,0),1.1f,.06f,.04f,V3(1.8f,2.1f,2.6f)*P("btop",1));
  soft(s,V3(.1f,1,.16f),V3(0,0,1),1.0f,.09f,.08f,V3(.8f,1.4f,2.7f)*P("brim",1));             // 远处地平线
  soft(s,V3(-.42f,-1,.17f),V3(0,0,1),.60f,.055f,.09f,V3(6.5f,5.2f,4.0f)*P("bfill",1));         // 镜头背后的弱光, 让芯片正面有反光
  put(s.sunD,norm(V3(-.80f,.36f,.36f)));put(s.sunC,V3(1.f,.70f,.42f)*P("bsun",8));s.sunCone=.035f;
  s.fogS=P("bfog",.0060f);put(s.fogT,V3(.016f,.026f,.050f)*P("bfogc",1));put(s.fogB,V3(.030f,.042f,.055f)*P("bfogc",1));s.fogZ0=-14;s.fogZ1=2;s.shaft=P("bshaft",.0035f);
}
