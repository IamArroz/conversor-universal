// ECO — renderizador del mundo (dunas, cielo, anillo, energia). Compilar con ISPC.
typedef float<3> v3;
typedef float<2> v2;

struct Params {
  float cam[3], rgt[3], upv[3], fwd[3];
  float tanx, tany;          // medio-FOV
  float sun[3], sunCol[3];
  float time;
  float hmScale;             // metros por celda
  float hmax;
  float fog;                 // densidad de niebla
  float dust;                // polvo a ras de suelo
  float ringC[3]; float ringRot;   // centro y giro (rad) del anillo
  float ringVis;             // 1 = existe
  float ringA[2];            // giro de los anillos interiores
  float ringOn;              // 0..1 encendido por segmentos
  float portal;              // energia central
  float beam;                // rayo vertical
  float shock;               // radio de la onda (m), <0 = nada
  float exposure;
  float planetDir[3]; float planetR; // direccion y radio angular (rad)
  float smoke[3]; float smokeOn;     // columna de humo lejana
  float actor[4];  float actor2[4];  // xyz pies + altura, para sombra (altura 0 = nada)
  int W, H, hmN, mode, volSteps;     // mode 0 desierto, 1 orbita
};

static inline float sat(float x){ return clamp(x,0.f,1.f); }
static inline float mixf(float a,float b,float t){ return a+(b-a)*t; }
static inline v3 mix3(v3 a,v3 b,float t){ return a+(b-a)*t; }
static inline float dot3(v3 a,v3 b){ return a.x*b.x+a.y*b.y+a.z*b.z; }
static inline float len3(v3 a){ return sqrt(dot3(a,a)); }
static inline v3 nrm(v3 a){ return a*rsqrt(max(dot3(a,a),1e-12f)); }
static inline v3 cr(v3 a,v3 b){ v3 r={a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x}; return r; }
static inline float sst(float a,float b,float x){ float t=sat((x-a)/(b-a)); return t*t*(3-2*t); }
static inline v3 V(float x,float y,float z){ v3 r={x,y,z}; return r; }
static inline float fr(float x){ return x-floor(x); }

static inline float h2i(int x,int y){
  unsigned int n=(unsigned int)x*374761393u+(unsigned int)y*668265263u;
  n=(n^(n>>13))*1274126177u; n^=n>>16; return (float)(int)(n&0xffffff)*(1.f/16777215.f);
}
static inline float h3i(int x,int y,int z){ return h2i(x+z*1619,y+z*31337); }
static inline float vn2(float x,float y){
  float fx=floor(x),fy=floor(y); int ix=(int)fx,iy=(int)fy; x-=fx;y-=fy;
  float u=x*x*x*(x*(x*6-15)+10),v=y*y*y*(y*(y*6-15)+10);
  return mixf(mixf(h2i(ix,iy),h2i(ix+1,iy),u),mixf(h2i(ix,iy+1),h2i(ix+1,iy+1),u),v);
}
static inline float vn3(v3 p){
  float fx=floor(p.x),fy=floor(p.y),fz=floor(p.z); int ix=(int)fx,iy=(int)fy,iz=(int)fz;
  float x=p.x-fx,y=p.y-fy,z=p.z-fz; x=x*x*(3-2*x);y=y*y*(3-2*y);z=z*z*(3-2*z);
  float a=mixf(mixf(h3i(ix,iy,iz),h3i(ix+1,iy,iz),x),mixf(h3i(ix,iy+1,iz),h3i(ix+1,iy+1,iz),x),y);
  float b=mixf(mixf(h3i(ix,iy,iz+1),h3i(ix+1,iy,iz+1),x),mixf(h3i(ix,iy+1,iz+1),h3i(ix+1,iy+1,iz+1),x),y);
  return mixf(a,b,z);
}
static inline float fbm2(float x,float y,uniform int o){
  float a=.5f,s=0; for(uniform int i=0;i<o;i++){ s+=a*vn2(x,y); float nx=1.6f*x+1.2f*y+3.1f; y=-1.2f*x+1.6f*y+7.7f; x=nx; a*=.5f; } return s;
}
static inline float fbm3(v3 p,uniform int o){
  float a=.5f,s=0; for(uniform int i=0;i<o;i++){ s+=a*vn3(p); p=p*2.03f+V(11.3f,5.7f,3.1f); a*=.5f; } return s;
}

// --- terreno -----------------------------------------------------------
static inline float hBil(const uniform float hm[],uniform int N,uniform float is,float x,float y){
  x*=is;y*=is; float fx=floor(x),fy=floor(y); int ix=(int)fx,iy=(int)fy; x-=fx;y-=fy; uniform int m=N-1;
  int x0=ix&m,x1=(ix+1)&m,y0=(iy&m)*N,y1=((iy+1)&m)*N;
  #pragma ignore warning(perf)
  float a=hm[y0+x0],b=hm[y0+x1],c=hm[y1+x0],d=hm[y1+x1];
  return mixf(mixf(a,b,x),mixf(c,d,x),y);
}
// B-spline cubica: altura + gradiente
static inline v3 hCub(const uniform float hm[],uniform int N,uniform float is,float x,float y){
  x*=is;y*=is; float fx=floor(x),fy=floor(y); int ix=(int)fx,iy=(int)fy; x-=fx;y-=fy; uniform int m=N-1;
  float wx[4],wy[4],dx[4],dy[4];
  float o=1-x; wx[0]=o*o*o/6;wx[1]=(3*x*x*x-6*x*x+4)/6;wx[2]=(3*o*o*o-6*o*o+4)/6;wx[3]=x*x*x/6;
  dx[0]=-o*o/2;dx[1]=(9*x*x-12*x)/6;dx[2]=-(9*o*o-12*o)/6;dx[3]=x*x/2;
  o=1-y; wy[0]=o*o*o/6;wy[1]=(3*y*y*y-6*y*y+4)/6;wy[2]=(3*o*o*o-6*o*o+4)/6;wy[3]=y*y*y/6;
  dy[0]=-o*o/2;dy[1]=(9*y*y-12*y)/6;dy[2]=-(9*o*o-12*o)/6;dy[3]=y*y/2;
  float h=0,gx=0,gy=0;
  for(uniform int j=0;j<4;j++){ int yy=((iy+j-1)&m)*N; float r=0,q=0;
    for(uniform int i=0;i<4;i++){
      #pragma ignore warning(perf)
      float s=hm[yy+((ix+i-1)&m)]; r+=s*wx[i]; q+=s*dx[i]; }
    h+=r*wy[j]; gx+=q*wy[j]; gy+=r*dy[j]; }
  v3 r={h,gx*is,gy*is}; return r;
}

// --- astrolabio colosal: tres anillos anidados ---------------------------
#define RR 170.f
static const uniform float RI[3]={170.f,112.f,72.f}, NS[3]={36.f,26.f,18.f}, RW[3]={15.f,9.5f,7.f}, AW[3]={12.f,8.f,6.f};
static inline float sdBox3(v3 p,v3 b,float r){ v3 q={abs(p.x)-b.x+r,abs(p.y)-b.y+r,abs(p.z)-b.z+r};
  v3 m={max(q.x,0.f),max(q.y,0.f),max(q.z,0.f)}; return len3(m)+min(max(q.x,max(q.y,q.z)),0.f)-r; }
static inline v3 toRing(const uniform Params &P,v3 p){
  p.x-=P.ringC[0];p.y-=P.ringC[1];p.z-=P.ringC[2]; uniform float c=cos(P.ringRot),s=sin(P.ringRot);
  return V(c*p.x+s*p.y,-s*p.x+c*p.y,p.z); }
// giro propio de cada anillo interior (k=1: eje X, k=2: eje Z + X)
static inline v3 spin(const uniform Params &P,v3 p,uniform int k){
  if(k==0) return p; uniform float a=P.ringA[k-1]; uniform float c=cos(a),s=sin(a);
  if(k==1) return V(p.x,c*p.y+s*p.z,-s*p.y+c*p.z);
  uniform float c1=cos(.45f),s1=sin(.45f); v3 q=V(c*p.x+s*p.y,-s*p.x+c*p.y,p.z); return V(q.x,c1*q.y+s1*q.z,-s1*q.y+c1*q.z); }
static inline v3 unspinN(const uniform Params &P,v3 n,uniform int k){
  if(k==0) return n; uniform float a=P.ringA[k-1]; uniform float c=cos(a),s=sin(a);
  if(k==1) return V(n.x,c*n.y-s*n.z,s*n.y+c*n.z);
  uniform float c1=cos(.45f),s1=sin(.45f); v3 q=V(n.x,c1*n.y-s1*n.z,s1*n.y+c1*n.z); return V(c*q.x-s*q.y,s*q.x+c*q.y,q.z); }
static inline void segc(v3 p,uniform int k,v3 &q,float &id){
  float a=atan2(p.z,p.x)*(NS[k]/6.2831853f); id=floor(a+.5f); float f=a-id; float r=sqrt(p.x*p.x+p.z*p.z);
  q=V(f*(6.2831853f/NS[k])*r,p.y,r-RI[k]); if(id<0) id+=NS[k]; }
static inline float oneRing(v3 p,uniform int k){
  float r=sqrt(p.x*p.x+p.z*p.z)-RI[k]; float lb=sqrt(r*r+p.y*p.y)-(RW[k]*1.55f+AW[k]*.5f); if(all(lb>4.f)) return lb;
  v3 q; float id; segc(p,k,q,id); float h=h2i((int)id+k*50,7), h1=h2i((int)id+k*50,19);
  float hw=(6.2831853f/NS[k])*(RI[k]+q.z)*.5f-.35f;
  // seccion en "quilla": mas ancha en el centro, bisel hacia fuera
  float taper=.72f+.28f*sst(-1.f,.2f,q.z/RW[k]); float ax=AW[k]*taper*(.93f+.14f*h1); float rad=RW[k];
  v3 b2=q; b2.z-=(h-.5f)*1.6f; float d=sdBox3(b2,V(hw,ax,rad),1.1f);
  // contrafuertes: aleta cada 6 segmentos en el anillo exterior
  if(k==0){ float fin=(((int)id)%6==3)?1.f:0.f; cif(fin>.5f){ v3 f2=b2; f2.z-=rad+7.f; float w=2.6f+(1.f-sat((f2.z+9.f)/22.f))*5.f; d=min(d,sdBox3(f2,V(min(hw,w),ax*.55f,13.f),.8f)); } }
  float g=max(abs(b2.z-rad*.18f)-.75f, (ax-1.1f)-abs(b2.y)); d=max(d,-g);     // canal frontal unico
  float g2=max(abs(b2.y)-1.3f, b2.z+rad-1.4f); d=max(d,-g2);                  // canal interior
  float px=abs(fr(b2.x*.105f+.5f+h)-.5f)*9.5f, pz=abs(fr(b2.z*.13f+h1)-.5f)*7.6f;
  d+=.26f*sst(.40f,.12f,px)+.24f*sst(.36f,.1f,pz);
  return max(d*.92f,lb>4.f?lb:-1e9f); }
static inline float ringSD(const uniform Params &P,v3 p){
  float d=oneRing(p,0); d=min(d,oneRing(spin(P,p,1),1)); return min(d,oneRing(spin(P,p,2),2)); }
static inline float ringSeg(const uniform Params &P,float id,int k){
  uniform float f; float n=k==0?NS[0]:(k==1?NS[1]:NS[2]); float x=abs(id-n*.75f); x=min(x,n-x); // desde abajo hacia arriba
  float st=k*.28f; float u=sat((P.ringOn-st)/.42f)*(n*.5f+3.f); return sst(x,x+2.2f,u); }

// --- cielo -------------------------------------------------------------
static inline v3 bandas(v3 n,uniform float t){
  float la=n.z; float w=fbm2(la*7.f+3.f,atan2(n.y,n.x)*2.2f,4)*.5f; float tb=fbm2(la*26.f+w*5.f,atan2(n.y,n.x)*3.f+w*3.f+t*.004f,4);
  float s=.5f+.5f*sin(la*21.f+w*7.f+tb*2.2f);
  v3 c=mix3(V(.62f,.42f,.27f),V(.92f,.78f,.60f),s); c=mix3(c,V(.42f,.24f,.17f),sst(.52f,.8f,tb)*.8f);
  c=mix3(c,V(.80f,.55f,.42f),sst(.25f,.0f,abs(la+.28f))*.6f); return c; }
// gigante gaseoso con anillos; devuelve color y alfa
static inline void gigante(const uniform Params &P,v3 rd,uniform float detail,v3 &col,float &a){
  uniform float D=1.f/sin(P.planetR); v3 c=V(P.planetDir[0],P.planetDir[1],P.planetDir[2])*D; v3 sun=V(P.sun[0],P.sun[1],P.sun[2]);
  col=V(0,0,0);a=0; float b=dot3(rd,c); float d2=D*D-b*b; 
  if(b<0||d2>8.5f) return;
  // eje inclinado de los anillos
  uniform float ax=.34f,ay=-.30f; uniform float az=sqrt(1-ax*ax-ay*ay); v3 A=V(ax,ay,az);
  float tp=1e9f;
  float edge=sqrt(max(d2,0.f));
  float px=D*P.tanx*2.f/P.W; float cov=sat((1.f-edge)/px+.5f);
  if(edge<1.f){ tp=b-sqrt(max(1-d2,0.f)); v3 n=nrm(rd*tp-c);
    v3 e1=nrm(cr(A,V(0,1,0))); v3 e2=cr(A,e1); v3 l=V(dot3(n,e1),dot3(n,e2),dot3(n,A));
    float nl=dot3(n,sun); float lit=sst(-.12f,.55f,nl); v3 k=bandas(l,P.time);
    // sombra del anillo
    float dn=dot3(sun,A); float ts=-dot3(n,A)/dn; if(ts>0){ float rr=len3(n+sun*ts); lit*=1-.65f*sst(1.35f,1.45f,rr)*sst(2.45f,2.35f,rr)*(.4f+.6f*vn2(rr*26.f,3.f)); }
    float rim=pow(1-sat(-dot3(n,rd)),3.f); col=k*(lit*1.05f)+V(.95f,.62f,.40f)*(rim*lit*.55f); a=cov; 
  }
  float den=dot3(rd,A); float tr=dot3(c,A)/den;
  if(tr>0&&tr<tp+(edge<1.f?0.f:1e9f)){ v3 q=rd*tr-c; float r=len3(q);
    if(r>1.3f&&r<2.6f){ float dn2=.35f+.65f*fbm2(r*38.f,1.5f,3)*1.6f; dn2*=sst(1.32f,1.45f,r)*sst(2.5f,2.36f,r)*(1-.92f*sst(.05f,.02f,abs(r-2.02f)))*(1-.5f*sst(.03f,.01f,abs(r-1.62f)));
      float sh=1; float bs=dot3(q,sun); if(bs<0){ float ds=sqrt(max(dot3(q,q)-bs*bs,0.f)); sh=sst(.96f,1.04f,ds); }
      float al=sat(dn2*.85f); v3 rc=mix3(V(.80f,.66f,.50f),V(.62f,.48f,.38f),vn2(r*17.f,9.f))*(.18f+.95f*sh);
      col=col*(1-al)*a+rc*al; a=a+(1-a)*al; if(a>1e-3f) col=col*(1.f/a); } }
}
static inline float estrellas(v3 rd,uniform float dens){
  float ax=atan2(rd.y,rd.x)*dens*cos(asin(clamp(rd.z,-1.f,1.f)))*1.f, ay=asin(clamp(rd.z,-1.f,1.f))*dens;
  int ix=(int)floor(ax),iy=(int)floor(ay); float h=h2i(ix,iy); float r=0;
  if(h>.90f){ float ox=.2f+.6f*h2i(ix+91,iy),oy=.2f+.6f*h2i(ix,iy+57); float dx=fr(ax)-ox,dy=fr(ay)-oy; float m=h2i(ix+7,iy+3); m*=m*m*m*m;
    r=exp(-(dx*dx+dy*dy)*170.f)*(.12f+3.f*m); } return r; }

static inline v3 skyBase(const uniform Params &P,v3 rd){ // sin sol ni planeta; se usa tambien como luz/niebla
  v3 sun=V(P.sun[0],P.sun[1],P.sun[2]); float z=max(rd.z,0.f); float hz=exp(-z*5.5f), hz2=exp(-z*17.f);
  float mu=dot3(rd,sun); float az=dot3(nrm(V(rd.x,rd.y,0)),nrm(V(sun.x,sun.y,0)))*.5f+.5f;
  v3 top=V(.028f,.060f,.115f); v3 mid=mix3(V(.13f,.20f,.27f),V(.42f,.30f,.22f),az*az); v3 low=mix3(V(.40f,.31f,.29f),V(1.25f,.62f,.27f),az*az*az);
  v3 c=mix3(top,mid,hz); c=mix3(c,low,hz2*.85f);
  float g=max(mu,0.f); c+=V(1.f,.52f,.20f)*(.55f*pow(g,14.f)+1.4f*pow(g,140.f)); return c; }
static inline v3 sky(const uniform Params &P,v3 rd){
  v3 sun=V(P.sun[0],P.sun[1],P.sun[2]); v3 c=skyBase(P,rd);
  float star=estrellas(rd,95.f)*.35f*sst(.10f,.5f,rd.z); c+=V(.8f,.9f,1.f)*star;
  v3 pc;float pa; gigante(P,rd,1.f,pc,pa); 
  // el planeta se ve a traves de la atmosfera
  float ex=1-exp(-max(rd.z,0.f)*7.f-.10f); c=c-V(.8f,.9f,1.f)*(star*pa)+pc*(pa*ex*.55f);
  // sol
  float mu=dot3(rd,sun); c+=V(1.f,.72f,.42f)*(60.f*sst(.99985f,.99993f,mu)+3.f*pow(max(mu,0.f),2400.f));
  // cirros
  if(rd.z>.015f){ float k=1.f/(rd.z+.06f); float cx=rd.x*k,cy=rd.y*k; float n=fbm2(cx*.55f+P.time*.006f,cy*2.1f,5); float n2=fbm2(cx*1.9f+4.f,cy*6.f+n*2.f,4);
    float d=sst(.50f,.82f,n*.72f+n2*.38f)*sst(.015f,.14f,rd.z); 
    v3 cc=mix3(V(.34f,.27f,.27f),V(1.5f,.78f,.42f),pow(max(mu,0.f)*.5f+.5f,3.f)); c=mix3(c,cc,d*.55f); }
  return c; }

// mesetas lejanas
static inline float mesa(float az,uniform float seed,uniform float f){ float n=fbm2(az*f+seed,seed,4); float m=sst(.42f,.60f,n); return m*(.55f+.45f*vn2(az*f*2.3f+seed,3.f))+.12f*fbm2(az*f*9.f,seed,3); }

static inline float fogAmt(const uniform Params &P,v3 ro,v3 rd,float t){ // niebla exponencial con altura
  uniform float b=.012f; float k=rd.z*b; float base=P.fog*exp(-max(ro.z-5.f,0.f)*b); float x=k*t; float I=abs(x)>1e-3f?(1-exp(-x))/k:t; return 1-exp(-base*I); }

static inline float ringMarch(const uniform Params &P,v3 ro,v3 rd,float tmax,uniform int steps,float &mn){
  // limites: esfera+losa
  mn=1e9f; float b=dot3(ro,rd); float c=dot3(ro,ro)-(RR+38.f)*(RR+38.f); float d=b*b-c; if(d<0) return -1.f; d=sqrt(d);
  float t0=max(-b-d,0.f),t1=min(-b+d,tmax);
  if(t0>=t1) return -1.f;
  float t=t0,res=-1.f;
  for(uniform int i=0;i<steps;i++){ v3 p=ro+rd*t; float s=ringSD(P,p); mn=min(mn,s); if(s<.0006f*t+.02f){ res=t; break; } t+=max(s,.05f); if(t>t1) break; }
  return res; }

static inline float sunShadow(const uniform Params &P,const uniform float hm[],v3 p,uniform int steps,bool ring){
  v3 s=V(P.sun[0],P.sun[1],P.sun[2]); uniform float is=1.f/P.hmScale; uniform float hz=sqrt(1-P.sun[2]*P.sun[2]); uniform float den=max(.8f*hz-P.sun[2],.08f);
  float t=.8f,r=1; 
  for(uniform int i=0;i<steps;i++){ v3 q=p+s*t; float d=q.z-hBil(hm,P.hmN,is,q.x,q.y); if(d<-.15f){ r=0; break; } r=min(r,sat(.25f+55.f*d/t)); t+=max(d/den*.85f,.5f+t*.02f); if(q.z>P.hmax||t>1400.f) break; }
  if(P.ringVis>.5f&&ring&&r>.01f){ v3 ro=toRing(P,p); uniform float c=cos(P.ringRot),sn=sin(P.ringRot); v3 rd=V(c*s.x+sn*s.y,-sn*s.x+c*s.y,s.z); float mn; float h=ringMarch(P,ro,rd,2500.f,36,mn); if(h>0) r=0; else r*=sst(-.2f,2.2f,mn); }
  // sombras de los personajes (capsulas)
  for(uniform int k=0;k<2;k++){ uniform float ax,ay,az,ah; if(k==0){ax=P.actor[0];ay=P.actor[1];az=P.actor[2];ah=P.actor[3];}else{ax=P.actor2[0];ay=P.actor2[1];az=P.actor2[2];ah=P.actor2[3];}
    if(ah!=0){ uniform float rad=(ah>0)?.30f:.24f; uniform float hh=abs(ah); 
      v3 o=p-V(ax,ay,az); float a=s.x*s.x+s.y*s.y; float tt=-(o.x*s.x+o.y*s.y)/a; if(tt>0){ float z=o.z+s.z*tt; float ex=o.x+s.x*tt,ey=o.y+s.y*tt; float dd=sqrt(ex*ex+ey*ey); float lo=(ah>0)?0.f:(hh-.25f); float vz=max(max(lo+.1f-z,z-hh+.1f),0.f); dd=sqrt(dd*dd+vz*vz); r*=sst(rad*.72f,rad*1.12f+tt*.012f,dd); } } }
  return r; }

static inline float glowLine(v3 ro,v3 rd,float tmax,v3 c,float &tc){ // distancia minima rayo-eje vertical (z>c.z)
  float a=rd.x*rd.x+rd.y*rd.y; tc=-((ro.x-c.x)*rd.x+(ro.y-c.y)*rd.y)/max(a,1e-5f); tc=clamp(tc,0.f,tmax); v3 p=ro+rd*tc-c; float d=sqrt(p.x*p.x+p.y*p.y); if(p.z<0) d=len3(p); return d; }

static v3 desierto(const uniform Params &P,const uniform float hm[],const uniform float ao[],v3 ro,v3 rd,float tstart,float jit,float &outT){
  uniform float is=1.f/P.hmScale; v3 sun=V(P.sun[0],P.sun[1],P.sun[2]); v3 sc=V(P.sunCol[0],P.sunCol[1],P.sunCol[2]);
  float hzr=sqrt(max(1-rd.z*rd.z,1e-6f)); float den=max(.8f*hzr-rd.z,.04f);
  uniform float TM=9000.f; float t=tstart; float hit=0;
  if(ro.z+rd.z*t>P.hmax&&rd.z<0) t=max(t,(P.hmax-ro.z)/rd.z);
  float DT=1; v3 DA=V(0,0,0); float mu0=max(dot3(rd,sun),0.f); v3 dlit=sc*(.050f+.42f*pow(mu0,7.f))+skyBase(P,V(0,0,1))*.9f;
  uniform float gA=P.ringOn*.35f+P.portal*2.2f+P.beam*4.f; uniform v3 RC0={P.ringC[0],P.ringC[1],P.ringC[2]};
  if(!(rd.z>0&&ro.z>P.hmax)){
   for(uniform int i=0;i<150;i++){ v3 p=ro+rd*t; float d=p.z-hBil(hm,P.hmN,is,p.x,p.y); if(d<.00035f*t+.004f){ hit=1; break; } float st=max(d/den,.0012f*t+.01f)*.96f;
     cif(P.dust>0&&d<9.f&&t<1500.f){ v3 q=p+rd*(st*.5f); float hq=max(q.z-hBil(hm,P.hmN,is,q.x,q.y),0.f); float n=fbm3(V(q.x*.040f-P.time*.55f+q.y*.012f,q.y*.075f-P.time*.16f,hq*.20f+P.time*.05f),4); float cs=sst(.90f,.985f,hBil(ao,P.hmN,is,q.x-3.f,q.y-1.f));
       float dn=P.dust*(exp(-hq*.75f)*sst(.38f,.74f,n)*.030f+cs*exp(-hq*.60f)*sst(.32f,.68f,n)*.085f)*sst(1500.f,500.f,t); float kk=exp(-dn*min(st,14.f)); 
       v3 lc=dlit; if(gA>.001f&&P.ringVis>.5f){ v3 L=q-RC0; lc+=V(.16f,.62f,1.35f)*(gA*.30f*RR*RR/(dot3(L,L)+RR*RR*.2f)); }
       DA+=lc*(DT*(1-kk)); DT*=kk; }
     t+=st; if(t>TM||(rd.z>0&&p.z>P.hmax)) break; } }
  float tt=hit>0?t:TM; v3 col; float isRing=0;
  uniform v3 RC={P.ringC[0],P.ringC[1],P.ringC[2]}; uniform v3 BL={.16f,.62f,1.35f};
  uniform float actP=P.portal; uniform float glowAll=P.ringOn*.35f+P.portal*2.2f+P.beam*4.f;
  if(P.ringVis>.5f){ v3 r0=toRing(P,ro); uniform float c=cos(P.ringRot),s=sin(P.ringRot); v3 r1=V(c*rd.x+s*rd.y,-s*rd.x+c*rd.y,rd.z); float mn; float h=ringMarch(P,r0,r1,tt,110,mn);
    if(h>0){ tt=h; hit=1; isRing=1; v3 p=r0+r1*h; uniform float e=.12f; float ee=e+h*.0004f;
      v3 k1=V(1,-1,-1),k2=V(-1,-1,1),k3=V(-1,1,-1),k4=V(1,1,1);
      v3 n=nrm(k1*ringSD(P,p+k1*ee)+k2*ringSD(P,p+k2*ee)+k3*ringSD(P,p+k3*ee)+k4*ringSD(P,p+k4*ee));
      v3 nw=V(c*n.x-s*n.y,s*n.x+c*n.y,n.z); 
      float d0=oneRing(p,0),d1=oneRing(spin(P,p,1),1),d2=oneRing(spin(P,p,2),2); int kk=(d0<d1&&d0<d2)?0:((d1<d2)?1:2);
      v3 q;float id; v3 lp; if(kk==0){ lp=p; segc(lp,0,q,id);} else if(kk==1){ lp=spin(P,p,1); segc(lp,1,q,id);} else { lp=spin(P,p,2); segc(lp,2,q,id);} 
      float rw=kk==0?RW[0]:(kk==1?RW[1]:RW[2]),aw=kk==0?AW[0]:(kk==1?AW[1]:AW[2]); float h0=h2i((int)id+kk*50,7),h1=h2i((int)id+kk*50,19);
      float er=fbm3(lp*.09f,4),er2=fbm3(lp*.6f,3); nw=nrm(nw+V(vn3(lp*.8f)-.5f,vn3(lp*.8f+9.f)-.5f,vn3(lp*.8f+17.f)-.5f)*.28f);
      v3 wp=ro+rd*h; float sh=sunShadow(P,hm,wp+nw*.6f,30,false); { float m2; v3 sr=V(c*sun.x+s*sun.y,-s*sun.x+c*sun.y,sun.z); if(sh>.01f&&dot3(nw,sun)>0) { float hh=ringMarch(P,p+n*.9f,sr,420.f,56,m2); if(hh>0) sh=0; } }
      v3 alb=mix3(V(.075f,.070f,.072f),V(.17f,.14f,.118f),sst(.35f,.62f,er)); alb=mix3(alb,V(.42f,.27f,.16f),(kk==0?1.f:.5f)*sst(.35f,.95f,nw.z)*.75f+sst(.55f,.7f,er2)*.15f);
      float nl=max(dot3(nw,sun),0.f); v3 hv=nrm(sun-rd); float sp=pow(max(dot3(nw,hv),0.f),42.f)*1.5f*(.4f+er2);
      float occ=sat(.35f+ringSD(P,p+n*4.f)*.18f); v3 amb=skyBase(P,nrm(V(nw.x,nw.y,abs(nw.z)*.6f+.25f)))*.62f+V(.34f,.19f,.10f)*(.5f-.5f*nw.z)*.8f;
      col=alb*(sc*(nl*sh)+amb*occ)+sc*(sp*sh*nl*.14f);
      float fres=pow(1-max(-dot3(nw,rd),0.f),4.f); col+=skyBase(P,nrm(rd-nw*(2*dot3(rd,nw))))*(fres*.22f*occ);
      float bz=q.z-(h0-.5f)*1.6f,by=q.y; float axh=aw*(.72f+.28f*sst(-1.f,.2f,q.z/rw))*(.93f+.14f*h1);
      float ch=sst(.85f,.45f,abs(bz-rw*.18f))*sst(axh-.65f,axh-1.0f,abs(by)); float ci=sst(1.4f,.9f,abs(by))*sst(-rw+1.9f,-rw+1.2f,bz);
      // escritura: trazos largos tangenciales y radiales, no celdas
      float u0=q.x*.30f,w0=(bz-rw*.18f)*.55f; float row=floor(w0); float gh=h3i((int)floor(u0*.5f+h2i((int)row,(int)id)*3.f),(int)row,(int)id+kk*50); 
      float tr=sst(.16f,.08f,abs(fr(w0)-.5f))*(gh>.45f?1.f:0.f); float dt=sst(.20f,.12f,sqrt((fr(u0)-.5f)*(fr(u0)-.5f)*2.f+(fr(w0)-.5f)*(fr(w0)-.5f)))*(gh<.22f?1.f:0.f);
      float gl=max(tr,dt)*sst(rw*.72f,rw*.66f,abs(bz-rw*.18f))*sst(1.6f,2.2f,abs(bz-rw*.18f))*sst(axh-1.2f,axh-.6f,abs(by));
      float on=ringSeg(P,id,kk); float fl=.84f+.16f*sin(P.time*9.f+id*2.1f+q.x*.2f); float idle=.012f*(1.f-P.ringOn);
      col+=BL*((ch+ci*1.2f)*(on*fl*10.f+idle)+gl*on*fl*3.4f);
      v3 toC=nrm(V(-p.x,-p.y,-p.z)); float r2=dot3(p,p); float fall=90.f*90.f/(r2+30.f*30.f); col+=alb*BL*(max(dot3(n,toC),0.f)*(actP*16.f+P.beam*14.f)*fall+on*1.8f*sst(8.f,1.f,abs(bz-rw*.18f)));
      v3 h3=nrm(toC-r1); col+=BL*(pow(max(dot3(n,h3),0.f),30.f)*(actP*2.4f+P.beam*2.f)*fall);
    } }
  if(hit>0&&isRing<.5f){ v3 p=ro+rd*tt; v3 hg=hCub(hm,P.hmN,is,p.x,p.y);
    float gx=hg.y,gy=hg.z; float sl=sqrt(gx*gx+gy*gy);
    // ondulaciones de arena (ripples) que se desvanecen con la distancia
    float fp=tt*P.tanx*2.f/P.W/max(-dot3(rd,nrm(V(-gx,-gy,1))),.05f);
    float w1=fbm2(p.x*.045f,p.y*.045f,3)*9.f; float dirx=.42f,diry=.907f; float u=p.x*dirx+p.y*diry; float vv=p.x*diry-p.y*dirx;
    float am=sst(.62f,.35f,sl);
    { float f=11.5f; float ph=u*f+w1*3.4f+vn2(p.x*.5f,p.y*.5f)*3.2f; float k=sst(.28f,.06f,fp)*am; float sn,cs; sincos(ph,&sn,&cs); float dv=cs*(1.f+.55f*sn); gx+=dv*.115f*k*dirx; gy+=dv*.115f*k*diry; }
    { float f=2.3f; float ph=u*f+w1*2.2f+vn2(p.x*.16f+5.f,p.y*.16f)*4.f; float k=sst(1.4f,.35f,fp)*am; float sn,cs; sincos(ph,&sn,&cs); gx+=cs*.030f*k*dirx; gy+=cs*.030f*k*diry; }
    { float k=sst(9.f,2.f,fp); float e=1.3f; float a0=fbm2(p.x*.21f,p.y*.21f,3); gx+=(fbm2(p.x*.21f+.21f*e,p.y*.21f,3)-a0)*.16f*k; gy+=(fbm2(p.x*.21f,p.y*.21f+.21f*e,3)-a0)*.16f*k; }
    { float k=sst(.03f,.008f,fp); if(k>0){ gx+=(vn2(p.x*60.f,p.y*60.f)-.5f)*.22f*k; gy+=(vn2(p.x*60.f+31.f,p.y*60.f)-.5f)*.22f*k; } }
    v3 n=nrm(V(-gx,-gy,1)); v3 ng=nrm(V(-hg.y,-hg.z,1));
    float sh=sunShadow(P,hm,p+ng*.25f,46,true); float a=hBil(ao,P.hmN,is,p.x,p.y);
    float nl=max(dot3(n,sun),0.f)*sst(-.02f,.10f,dot3(ng,sun));
    float var=fbm2(p.x*.012f,p.y*.02f,4); v3 alb=mix3(V(.56f,.315f,.165f),V(.70f,.45f,.265f),sst(.3f,.7f,var)); alb=mix3(alb,V(.40f,.20f,.11f),sst(.42f,.7f,sl)*.35f);
    float gr=vn2(p.x*85.f,p.y*85.f); alb=alb*(1.f+(gr-.5f)*.34f*sst(.02f,.004f,fp));
    v3 amb=(skyBase(P,nrm(V(n.x*.8f,n.y*.8f,1.f)))*1.9f+V(.05f,.085f,.15f)*1.3f+skyBase(P,nrm(V(n.x,n.y,.12f)))*.75f)*(.35f+.65f*a)+V(.36f,.17f,.075f)*((1-a)*.5f+.10f);
    // retrodispersion + translucidez del borde
    float bk=pow(max(dot3(rd,sun),0.f),6.f); col=alb*(sc*(nl*sh*(1.f+.5f*bk))+amb); 
    // destellos de cuarzo
    v3 hv=nrm(sun-rd); float gs=pow(max(dot3(n,hv),0.f),16.f); float g0=h2i((int)floor(p.x*70.f),(int)floor(p.y*70.f)); col+=sc*(sh*(gs*.06f+(g0>.996f?1.f:0.f)*sst(.03f,.008f,fp)*1.6f*max(nl,.1f)));
    // luz azul del portal
    if(glowAll>.001f){ v3 L=RC-p; float d2=dot3(L,L); L=L*rsqrt(d2); float at=RR*RR/(d2+RR*RR*.12f); col+=alb*BL*(glowAll*2.1f*at*(max(dot3(n,L),0.f)*.8f+.12f)*(.4f+.6f*a)); 
      // reflejo rasante
      v3 h2=nrm(L-rd); col+=BL*(glowAll*.25f*at*pow(max(dot3(n,h2),0.f),24.f)); }
  }
  if(hit<.5f){ col=sky(P,rd); 
    // mesetas al fondo en 2 capas
    float az=atan2(rd.y,rd.x); float el=rd.z/hzr; v3 hc=skyBase(P,nrm(V(rd.x,rd.y,.02f)));
    float m1=mesa(az,3.7f,2.6f)*.052f-.004f, m2=mesa(az,8.1f,4.1f)*.036f-.004f; float px=2*P.tanx/P.W;
    float a1=sat((m1-el)/px+.5f),a2=sat((m2-el)/px+.5f); float st=.88f+.12f*vn2(el*420.f,az*12.f);
    col=mix3(col,(hc*.70f+V(.03f,.035f,.055f))*st,a1*.88f); col=mix3(col,(hc*.50f+V(.025f,.026f,.04f))*st,a2*.9f); tt=TM; }
  outT=hit>0?tt:1e6f;
  // --- atmosfera
  float ft=hit>0?tt:(rd.z<.02f?TM:min(TM,220.f/max(rd.z,.01f)));
  float f=fogAmt(P,ro,rd,ft); if(hit<.5f) f*=sst(.12f,-.01f,rd.z)*.85f; float mu=max(dot3(rd,sun),0.f);
  v3 fc=skyBase(P,nrm(V(rd.x,rd.y,max(rd.z,0.f)*.4f+.035f)))*.92f+V(1.f,.50f,.20f)*(.35f*pow(mu,5.f)); 
  if(glowAll>.001f&&P.ringVis>.5f){ v3 L=ro+rd*min(ft,700.f)-RC; fc+=BL*(glowAll*.10f*RR*RR/(dot3(L,L)+RR*RR)); }
  col=mix3(col,fc,f);
  col=col*DT+DA*(1-f*.6f);
  // columna de humo del accidente
  if(P.smokeOn>.01f){ v3 S=V(P.smoke[0],P.smoke[1],P.smoke[2]); float tc=((S.x-ro.x)*rd.x+(S.y-ro.y)*rd.y)/(hzr*hzr); if(tc>0&&tc<tt+60.f){ v3 p=ro+rd*tc-S; float side=p.x*(-rd.y/hzr)+p.y*(rd.x/hzr); side=(p.x*rd.y-p.y*rd.x)/hzr; float z=p.z; 
      if(z>-5.f&&z<900.f){ float drift=z*.30f+pow(max(z,0.f)*.01f,2.f)*9.f; float wd=5.f+z*.115f; float s=side-drift; float n=fbm3(V(s*.035f,z*.018f-P.time*.55f,1.f+P.time*.05f),5); float d=exp(-s*s/(wd*wd))*sst(.18f,.62f,n+.12f*exp(-s*s/(wd*wd)))*sst(-4.f,3.f,z)*exp(-z*.0026f); v3 k=mix3(V(.055f,.045f,.045f),V(.55f,.29f,.16f),sst(.3f,.75f,n)*.55f+.10f); k=mix3(k,fc,fogAmt(P,ro,rd,tc)); col=mix3(col,k,sat(d*1.15f*P.smokeOn)); } } }
  // --- polvo volumetrico a ras de suelo + onda expansiva
  if(P.volSteps>0&&P.shock>0){ float ve=min(tt,1100.f); float T=1; v3 ac=V(0,0,0); 
    float g=pow(mu,8.f); v3 dl=sc*(.055f+.55f*g)+skyBase(P,V(0,0,1))*.9f; float pt=0;
    for(uniform int i=0;i<P.volSteps;i++){ float u=(i+jit)/P.volSteps; float s=ve*u+.5f; float ds=s-pt; pt=s; v3 p=ro+rd*s; float h=p.z-hBil(hm,P.hmN,is,p.x,p.y); float dn=0;
      if(false){ float n=fbm3(V(p.x*.045f-P.time*.50f,p.y*.045f-P.time*.18f,h*.16f),3); dn=P.dust*exp(-max(h,0.f)*.34f)*sst(.34f,.72f,n)*.022f; float cs=sst(.90f,.985f,hBil(ao,P.hmN,is,p.x-3.f,p.y-1.f)); dn+=P.dust*cs*exp(-max(h,0.f)*.55f)*sst(.30f,.70f,n)*.055f; }
      v3 lc=dl; if(P.shock>0){ float r=sqrt((p.x-RC.x)*(p.x-RC.x)+(p.y-RC.y)*(p.y-RC.y)); float x=(r-P.shock)/38.f; float w=exp(-x*x*(x>0?3.2f:.35f)); float hh=36.f*(.55f+.75f*fbm3(V(p.x*.022f,p.y*.022f,P.time*.8f),3)); if(w>.01f&&h<hh*2.f){ float n=fbm3(V(p.x*.04f,p.y*.04f,p.z*.05f-P.time*1.4f),4); dn+=w*sst(hh*1.25f,hh*.2f,h)*sst(.30f,.62f,n)*.10f; lc=dl*.8f+V(.45f,.26f,.15f)*.35f+BL*(.55f*P.beam*(.4f+n)); } }
      if(glowAll>.001f&&P.ringVis>.5f){ v3 L=p-RC; lc+=BL*(glowAll*.35f*RR*RR/(dot3(L,L)+RR*RR*.2f)); }
      float k=exp(-dn*ds); ac+=lc*(T*(1-k)); T*=k; }
    col=col*T+ac; }
  // --- energia (aditiva)
  if(P.ringVis>.5f&&(actP>.001f||P.beam>.001f)){ v3 r0=toRing(P,ro); uniform float c=cos(P.ringRot),s=sin(P.ringRot); v3 r1=V(c*rd.x+s*rd.y,-s*rd.x+c*rd.y,rd.z); 
    float tb=max(dot3(RC-ro,rd),0.f); v3 q=ro+rd*tb-RC; float d=len3(q); float vis=sst(tt+18.f,tt-6.f,tb);
    v3 q1=V(c*q.x+s*q.y,-s*q.x+c*q.y,q.z); float an=atan2(q1.z,q1.x+q1.y*.4f); uniform float R0=6.f+15.f*P.portal; float x=d/R0;
    if(x<14.f){ float sx,cx; float tw=an+P.time*.35f+log(x+.3f)*.9f; sincos(tw,&sx,&cx); float n=fbm3(V(cx*2.6f,sx*2.6f,x*.45f-P.time*1.5f),5); float n2=fbm3(V(cx*7.f,sx*7.f,x*.8f-P.time*2.6f+7.f),4);
      float fil=pow(sat(1-abs(2.1f*n2-1.f)),9.f)*sst(13.f,1.f,x); float fil2=pow(sat(1-abs(2.f*n-.98f)),14.f)*sst(9.f,.8f,x);
      float core=exp(-x*x*1.1f); float cor=1.f/(1.f+x*x*1.4f);
      col+=(V(1.f,1.12f,1.3f)*(core*22.f)+BL*(cor*3.6f*(.5f+n))+BL*((fil*1.5f+fil2*3.2f)*(.25f+cor)))*(P.portal*vis); }
    // halo ambiental
    float tb2=min(tb,tt); v3 q2=ro+rd*tb2-RC; col+=BL*(P.portal*.05f*RR*RR/(dot3(q2,q2)+RR*RR*.12f)); 
    if(P.beam>.001f){ float tc; float d=glowLine(ro,rd,tt+20.f,RC,tc); v3 pp=ro+rd*tc; float n=.7f+.6f*fbm2(pp.z*.012f-P.time*7.f,d*.05f,3); float w=7.f+16.f*P.beam; col+=(V(.9f,1.05f,1.3f)*(8.f*exp(-d*d/(w*w)))+BL*(2.4f*n*w*w/(d*d+w*w)))*P.beam; }
  }
  return col; }

// --- escena orbital ------------------------------------------------------
static v3 orbita(const uniform Params &P,v3 ro,v3 rd){
  v3 sun=V(P.sun[0],P.sun[1],P.sun[2]); v3 c=V(.55f,.65f,.95f)*estrellas(rd,120.f)*1.0f+V(1.f,.8f,.6f)*estrellas(nrm(rd+V(.31f,.12f,.07f)),70.f)*.9f;
  float neb=fbm3(rd*3.1f+V(2.f,0,0),5); c+=V(.030f,.020f,.040f)*sst(.42f,.75f,neb)+V(.012f,.018f,.030f)*neb; 
  v3 pc;float pa; gigante(P,rd,1.f,pc,pa); c=c*(1-pa)+pc*pa*.85f;
  // luna desertica: esfera radio 1 en el origen
  float b=dot3(ro,rd),q=dot3(ro,ro)-1.f; float d=b*b-q; float tca=-b; v3 pm=ro+rd*max(tca,0.f); float alt=len3(pm)-1.f; v3 up=nrm(pm);
  float sd=dot3(up,sun); float mu=dot3(rd,sun); 
  if(d>0&&b<0){ float t=-b-sqrt(d); v3 n=ro+rd*t; float nl=dot3(n,sun);
    float e=.0016f; v3 pp=n*9.f; float w=fbm3(pp*.8f,4); v3 qv=pp+V(w,w*.7f,-w)*1.8f; float h=fbm3(qv*2.2f,7); float hx=fbm3((qv+V(.03f,0,0))*2.2f,7),hy=fbm3((qv+V(0,.03f,0))*2.2f,7),hz=fbm3((qv+V(0,0,.03f))*2.2f,7);
    v3 g=V(hx-h,hy-h,hz-h)*(1.f/.03f); v3 nn=nrm(n-(g-n*dot3(g,n))*.30f); float du=.5f+.5f*sin(qv.x*40.f+fbm3(qv*6.f,3)*18.f);
    v3 al=mix3(V(.46f,.25f,.13f),V(.72f,.47f,.28f),sst(.32f,.62f,h)); al=mix3(al,V(.20f,.12f,.09f),sst(.55f,.72f,w)*.8f); al=al*(1.f-.13f*du*sst(.3f,.5f,h));
    float day=sst(-.03f,.12f,nl); v3 lc=mix3(V(1.f,.38f,.14f),V(1.f,.90f,.78f),sst(.0f,.28f,nl)); 
    float cl=sst(.52f,.78f,fbm3(V(n.x*7.f+w,n.y*18.f,n.z*7.f)*1.6f,6)); v3 s=al*lc*(max(dot3(nn,sun),0.f)*day*3.0f)+al*V(.010f,.014f,.022f); s=mix3(s,lc*(max(nl,0.f)*2.3f*day)+V(.004f,.005f,.008f),cl*.55f);
    float vd=max(-dot3(n,rd),0.f); float at=pow(1-vd,3.2f); v3 ac=mix3(V(1.1f,.42f,.14f),V(.42f,.55f,.80f),sst(-.02f,.30f,nl)); s=mix3(s,ac*(1.5f*sst(-.16f,.16f,nl)),sat(at*.92f+.05f)); c=s; }
  else if(b<0){ // halo atmosferico
    float a1=exp(-max(alt,0.f)*160.f),a2=exp(-max(alt,0.f)*48.f); float li=sst(-.20f,.12f,sd); v3 ac=V(1.35f,.52f,.17f)*(a1*1.7f)+V(.28f,.50f,.95f)*(a2*.42f); float fw=.30f+2.6f*pow(max(mu,0.f),10.f)+9.f*pow(max(mu,0.f),220.f); c=c*(1-sat(a1*.9f))+ac*(li*fw); 
  }
  float vis=(d>0&&b<0)?0.f:sst(-.0002f,.004f,alt); if(b>0) vis=1; 
  c+=V(1.f,.90f,.78f)*(vis*(90.f*sst(.99990f,.99996f,mu)+5.f*pow(max(mu,0.f),5000.f)+.5f*pow(max(mu,0.f),260.f)));
  return c; }

export void render_rows(const uniform Params &P,const uniform float hm[],const uniform float ao[],uniform float rgb[],uniform float depth[],uniform int y0,uniform int y1){
  uniform int W=P.W,H=P.H; uniform v3 ro={P.cam[0],P.cam[1],P.cam[2]};
  for(uniform int y=y0;y<y1;y++){ foreach(x=0...W){
      float u=((x+.5f)/W*2-1)*P.tanx, v=(1-(y+.5f)/H*2)*P.tany;
      v3 rd=nrm(V(P.fwd[0]+P.rgt[0]*u+P.upv[0]*v,P.fwd[1]+P.rgt[1]*u+P.upv[1]*v,P.fwd[2]+P.rgt[2]*u+P.upv[2]*v));
      float t=1e6f; v3 c; float jit=h3i(x,y,(int)(P.time*24.f)&255);
      if(P.mode==1) c=orbita(P,ro,rd); else c=desierto(P,hm,ao,ro,rd,.3f,jit,t);
      c=c*P.exposure; int k=(y*W+x);
      rgb[k*3]=c.x; rgb[k*3+1]=c.y; rgb[k*3+2]=c.z; depth[k]=t; } }
}
// segunda pasada: antialias solo en bordes (diferencias de profundidad o luminancia)
export uniform int aa_rows(const uniform Params &P,const uniform float hm[],const uniform float ao[],const uniform float src[],const uniform float depth[],uniform float rgb[],uniform int y0,uniform int y1){
  uniform int W=P.W,H=P.H; uniform v3 ro={P.cam[0],P.cam[1],P.cam[2]}; int cnt=0;
  for(uniform int y=max(y0,1);y<min(y1,H-1);y++){ foreach(x=1...W-1){ int k=y*W+x;
      float d=depth[k]; float m=0; float l=src[k*3+1];
      m=max(max(abs(depth[k-1]-d),abs(depth[k+1]-d)),max(abs(depth[k-W]-d),abs(depth[k+W]-d)))/(d+1.f);
      float ml=max(max(abs(src[(k-1)*3+1]-l),abs(src[(k+1)*3+1]-l)),max(abs(src[(k-W)*3+1]-l),abs(src[(k+W)*3+1]-l)))/(l+.06f);
      cif(m>.06f||ml>.45f){ cnt++; v3 s=V(src[k*3],src[k*3+1],src[k*3+2]); s=s*(1.f/(1.f+s.y)); float ws=1;
        for(uniform int j=0;j<3;j++){ uniform float ox=(j==0)?-.33f:((j==1)?.33f:.02f), oy=(j==0)?-.18f:((j==1)?-.2f:.36f);
          float u=((x+.5f+ox)/W*2-1)*P.tanx, v=(1-(y+.5f+oy)/H*2)*P.tany; v3 rd=nrm(V(P.fwd[0]+P.rgt[0]*u+P.upv[0]*v,P.fwd[1]+P.rgt[1]*u+P.upv[1]*v,P.fwd[2]+P.rgt[2]*u+P.upv[2]*v));
          float t=0; v3 c; if(P.mode==1) c=orbita(P,ro,rd); else c=desierto(P,hm,ao,ro,rd,.3f,h3i(x,y,(int)(P.time*24.f)&255),t); c=c*P.exposure; s+=c*(1.f/(1.f+c.y)); }
        s=s*.25f; s=s*(1.f/max(1.f-s.y,.002f)); rgb[k*3]=s.x;rgb[k*3+1]=s.y;rgb[k*3+2]=s.z; } } }
  return reduce_add(cnt); }

// --- acabado: aberracion cromatica, bloom, streak, vineta, tono, grano ------
static inline float smp(const uniform float a[],uniform int W,uniform int H,float x,float y,uniform int c){
  x=clamp(x,0.f,W-1.001f); y=clamp(y,0.f,H-1.001f); int ix=(int)x,iy=(int)y; x-=ix;y-=iy; int k=(iy*W+ix)*3+c;
  #pragma ignore warning(perf)
  return mixf(mixf(a[k],a[k+3],x),mixf(a[k+W*3],a[k+W*3+3],x),y); }
struct Post { int W,H,bW,bH; float bloom,streak,vig,ca,grain,sat,contrast,fade,white; int seed; float tint[3]; float lift[3]; };
export void post_rows(const uniform Post &Q,const uniform float hdr[],const uniform float bl[],const uniform float stk[],uniform unsigned int8 out[],uniform int y0,uniform int y1){
  uniform int W=Q.W,H=Q.H; uniform float cx=W*.5f,cy=H*.5f; uniform float sx=(float)Q.bW/W,sy=(float)Q.bH/H;
  for(uniform int y=y0;y<y1;y++){ foreach(x=0...W){
    float dx=x+.5f-cx,dy=y+.5f-cy; float r2=(dx*dx+dy*dy)/(cx*cx); float k=Q.ca*r2; int id=(y*W+x)*3; v3 c;
    c.x=smp(hdr,W,H,x+dx*k,y+dy*k,0); c.y=hdr[id+1]; c.z=smp(hdr,W,H,x-dx*k,y-dy*k,2);
    float bx=(x+.5f)*sx-.5f,by=(y+.5f)*sy-.5f; v3 b,s; b.x=smp(bl,Q.bW,Q.bH,bx,by,0);b.y=smp(bl,Q.bW,Q.bH,bx,by,1);b.z=smp(bl,Q.bW,Q.bH,bx,by,2); s.x=smp(stk,Q.bW,Q.bH,bx,by,0);s.y=smp(stk,Q.bW,Q.bH,bx,by,1);s.z=smp(stk,Q.bW,Q.bH,bx,by,2);
    c=c*(1-Q.bloom)+b*Q.bloom+s*Q.streak; c=c*(1-Q.vig*sst(.15f,1.35f,r2)); c+=V(1,1,1)*Q.white; c=c*Q.fade;
    c=V(c.x*Q.tint[0],c.y*Q.tint[1],c.z*Q.tint[2]);
    v3 v=V(.59719f*c.x+.35458f*c.y+.04823f*c.z,.076f*c.x+.90834f*c.y+.01566f*c.z,.0284f*c.x+.13383f*c.y+.83777f*c.z);
    v3 n=V(v.x*(v.x+.0245786f)-.000090537f,v.y*(v.y+.0245786f)-.000090537f,v.z*(v.z+.0245786f)-.000090537f); v3 d=V(v.x*(.983729f*v.x+.432951f)+.238081f,v.y*(.983729f*v.y+.432951f)+.238081f,v.z*(.983729f*v.z+.432951f)+.238081f);
    v=V(n.x/d.x,n.y/d.y,n.z/d.z); c=V(1.60475f*v.x-.53108f*v.y-.07367f*v.z,-.10208f*v.x+1.10813f*v.y-.00605f*v.z,-.00327f*v.x-.07276f*v.y+1.07602f*v.z);
    c=V(pow(sat(c.x),.4545f),pow(sat(c.y),.4545f),pow(sat(c.z),.4545f));
    float l=.2126f*c.x+.7152f*c.y+.0722f*c.z; c=V(l,l,l)+(c-V(l,l,l))*Q.sat; c=V(sat(c.x),sat(c.y),sat(c.z));
    // contraste en S + tono frio en sombras
    v3 cs=V(c.x*c.x*(3-2*c.x),c.y*c.y*(3-2*c.y),c.z*c.z*(3-2*c.z)); c=mix3(c,cs,Q.contrast); float sh=(1-l)*(1-l)*(1-l)*Q.fade; c+=V(Q.lift[0],Q.lift[1],Q.lift[2])*sh;
    float g=(vn2(x*.62f+Q.seed*17.13f,y*.62f+Q.seed*9.7f)-.5f)*1.1f+(h3i(x,y,Q.seed)-.5f)*.75f; float ga=Q.grain*(.35f+1.5f*l*(1-l)*2.f)*(l>.003f?1.f:0.f); 
    float gc=(h3i(x,y,Q.seed+99)-.5f)*Q.grain*.35f; c+=V(g*ga+gc,g*ga,g*ga-gc);
    float di=h3i(y,x,Q.seed+5)-.5f;
    int R=(int)(clamp(c.z*255.f+.5f+di*.9f,0.f,255.f)),G=(int)(clamp(c.y*255.f+.5f+di*.9f,0.f,255.f)),B=(int)(clamp(c.x*255.f+.5f+di*.9f,0.f,255.f));
    out[id]=(unsigned int8)R; out[id+1]=(unsigned int8)G; out[id+2]=(unsigned int8)B; } } }
