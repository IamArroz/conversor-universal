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
  int W, H, hmN, mode, volSteps;     // mode 0 desierto, 1 orbita, 2 oceano, 3 tunel
  // --- capitulo 2
  float trees[64]; int nTrees;       // x,y,escala,fase
  float med[32]; int nMed;           // medusas: x,y,z,R
  float rip[128]; int nRip;          // ondas en el agua: x,y,edad,fuerza
  float gate[5];                     // aro de luz: x,y,z,R,intensidad
  float beacon[4];                   // baliza ambar: x,y,z,intensidad
  float aurora; float tun;           // intensidad de aurora; avance del tunel 0..1
  // --- sombras reales de los personajes (sombra.py): 0 = sol, 1 = astrolabio
  float smU[6], smV[6], smS[6], smC[6], smH[2], smK[2]; int nSm, smN;
  float aoC[2], aoH; int aoN;        // oclusion de contacto en planta
  // --- marte.py: huellas (x,y,angulo,pie), rocas (x,y,z,r,giro,alto,semilla,-), remolino (x,y,alto,fuerza)
  float hue[256]; int nHue; float hueB[4]; float senda[4]; float roca[512]; int nRoca; float dev[4]; float marte;
  const uniform float * uniform mon;   // montanas precalculadas (NM x NM, +-LM metros)
  const uniform float * uniform smD0; const uniform float * uniform smD1; const uniform float * uniform aoD;
  // --- orbita: meteorito (0-2 cabeza, 3-5 direccion, 6 rapidez, 7 incandescencia, 8-10 punto de impacto, 11 edad del impacto; <0 aun no)
  float met[12]; float metR, metF, metOn; const uniform float * uniform orb;   // relieve horneado con piramide
  const uniform unsigned int * uniform tsue; const uniform unsigned int * uniform tcan; const uniform unsigned int * uniform tond; uniform float suelo,arena;   // suelo horneado (arena.py) y fuerza de la arena volada
  const uniform unsigned int * uniform monl;   // pendiente y luz de las montanas (montana.py)
  const uniform float * uniform cie; uniform float azc,azr; uniform int cnA,cnE;   // aurora y via lactea del fotograma (azimut x elevacion, 8 valores)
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
static inline uniform float h2u(uniform int x,uniform int y){ uniform unsigned int n=(uniform unsigned int)x*374761393u+(uniform unsigned int)y*668265263u; n=(n^(n>>13))*1274126177u; n^=n>>16; return (uniform float)(uniform int)(n&0xffffff)*(1.f/16777215.f); }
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
// crateres sobre una esfera/plano 3D: altura con borde levantado
static inline float crat1(v3 p,uniform int sd){ float X=floor(p.x-.5f),Y=floor(p.y-.5f),Z=floor(p.z-.5f); float h=0; 
  for(uniform int k=0;k<8;k++){ float cx=X+(k&1),cy=Y+((k>>1)&1),cz=Z+(k>>2); int ix=(int)cx,iy=(int)cy,iz=(int)cz+sd; float h0=h3i(ix,iy,iz); float r=.10f+.36f*h0*h0; v3 c=V(cx+.5f+(h3i(ix+7,iy,iz)-.5f)*.3f,cy+.5f+(h3i(ix,iy+9,iz)-.5f)*.3f,cz+.5f+(h3i(ix,iy,iz+5)-.5f)*.3f); 
    float d=len3(p-c)/r; if(h3i(ix+3,iy+5,iz)>.45f&&d<1.8f){ float hu=d<1?(d*d-1)*.9f:0.f; h+=r*(max(hu,-.62f)+.34f*exp(-(d-1)*(d-1)*26.f)); } } return h; }
// crateres gastados: cuenco parabolico, borde bajo y ancho, cada uno con su edad
static inline float crat2(v3 p,uniform int sd,uniform float den){ float X=floor(p.x-.5f),Y=floor(p.y-.5f),Z=floor(p.z-.5f); float h=0; 
  for(uniform int k=0;k<8;k++){ float cx=X+(k&1),cy=Y+((k>>1)&1),cz=Z+(k>>2); int ix=(int)cx,iy=(int)cy,iz=(int)cz+sd; float h0=h3i(ix,iy,iz); float r=.07f+.40f*h0*h0*h0; v3 c=V(cx+.5f+(h3i(ix+7,iy,iz)-.5f)*.5f,cy+.5f+(h3i(ix,iy+9,iz)-.5f)*.5f,cz+.5f+(h3i(ix,iy,iz+5)-.5f)*.5f); 
    float d=len3(p-c)/r; if(h3i(ix+3,iy+5,iz)>den&&d<2.f){ float ed=h3i(ix+17,iy+2,iz); float pr=.16f+.50f*ed*ed; float bo=.022f+.085f*ed*ed; h+=r*(-pr*sst(1.f,.12f+.35f*(1-ed),d)+bo*exp(-(d-1.02f)*(d-1.02f)*mixf(9.f,24.f,ed))); } } return h; }
static inline float luna_h(v3 q){ v3 w=q+V(vn3(q*3.f),vn3(q*3.f+7.f),vn3(q*3.f+13.f))*.10f; float sur=vn2(w.x*17.f+w.y*6.f,w.z*1.3f+3.f)*sst(.35f,.65f,vn3(q*1.7f+4.f));
  return crat2(w*1.55f+V(.35f,.12f,.4f),3,.35f)*.62f+crat2(w*3.7f+V(3.3f,1.7f,9.1f),17,.40f)*.27f+crat2(w*8.3f+V(1.3f,7.7f,2.1f),41,.45f)*.125f+crat2(w*18.f+V(5.3f,2.7f,1.1f),67,.45f)*.058f+.085f*fbm3(q*4.f,7)-.012f*sur; }
// Fobos: luna irregular y craterizada. R = radio angular
static inline void fobos(const uniform Params &P,v3 rd,v3 dir,uniform float R,v3 &col,float &a){
  col=V(0,0,0); a=0; float b=dot3(rd,dir); if(b<1-R*R*1.3f) return; v3 e1=nrm(cr(V(0,0,1),dir)); v3 e2=cr(dir,e1); float u=dot3(rd,e1)/R,v=dot3(rd,e2)/R; uniform float ca=cos(.55f),sa=sin(.55f); float U=(ca*u+sa*v)/1.18f,W=(-sa*u+ca*v)/.90f; 
  float an=atan2(W,U); float sil=.92f+.045f*sin(an*2.f+.6f)+.030f*sin(an*3.f+2.f)+.018f*sin(an*5.f+1.f)+.010f*sin(an*9.f); float rh=sqrt(U*U+W*W)/sil; uniform float px=2*P.tanx/P.W/R; a=sat((1-rh)/(px*1.4f)+.5f); if(rh>1){ if(a>0) rh=.9995f; else return; }
  float z=sqrt(max(1-rh*rh,0.f)); v3 q=V(U/sil,W/sil,z); float e=.012f+px; float h=luna_h(q); v3 g=V(luna_h(q+V(e,0,0))-h,luna_h(q+V(0,e,0))-h,luna_h(q+V(0,0,e))-h)*(1.f/e); v3 n=nrm(q-(g-q*dot3(g,q))*1.15f); 
  v3 sun=V(P.sun[0],P.sun[1],P.sun[2]); v3 sl=V(dot3(sun,e1),dot3(sun,e2),-dot3(sun,dir)); sl=nrm(V(ca*sl.x+sa*sl.y,-sa*sl.x+ca*sl.y,max(sl.z,.18f))); 
  float nl=max(dot3(n,sl),0.f)*sst(-.10f,.18f,dot3(q,sl)); float t=fbm3(q*3.4f,4); col=mix3(V(.40f,.33f,.27f),V(.60f,.50f,.42f),t)*(nl*2.0f+.035f); }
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

// estrellas puntuales: tamano fijo en pixeles (no en grados), brillo por magnitud y color por temperatura
static inline v3 astros(const uniform Params &P,v3 rd,uniform float dens,uniform int sd,uniform float pr){
  float el=asin(clamp(rd.z,-1.f,1.f)); float ce=cos(el); float ay=el*dens; int iy=(int)floor(ay); float cf=cos(((float)iy+.5f)/dens); float ax=atan2(rd.y,rd.x)*dens*cf; int ix=(int)floor(ax); float h=h2i(ix+sd,iy-sd*3); v3 c=V(0,0,0);
  cif(h<pr){ uniform float px=2*P.tanx/P.W; float ox=.12f+.76f*h2i(ix+91,iy+sd),oy=.12f+.76f*h2i(ix+sd,iy+57); float dx=(fr(ax)-ox)/dens*ce/max(cf,.05f),dy=(fr(ay)-oy)/dens; float m=h2i(ix+7,iy+3+sd); float b=.055f/(.022f+m*m*1.9f)-.024f; uniform float w=px*max(.80f,P.W/2160.f*.95f),fl=min(1.f,(P.W/2160.f*1.19f)*(P.W/2160.f*1.19f)); float d2=(dx*dx+dy*dy)/(w*w); float tc=h2i(ix+13,iy+29);
    c=mix3(mix3(V(1.f,.66f,.42f),V(1.f,.93f,.84f),sat(tc*2.2f)),V(.68f,.80f,1.10f),sst(.55f,.95f,tc))*(fl*b*(exp(-d2*.5f)+.035f*b*exp(-d2*.045f))); }
  return c; }
static inline v3 skyBase(const uniform Params &P,v3 rd){ // sin sol ni planeta; se usa tambien como luz/niebla
  v3 sun=V(P.sun[0],P.sun[1],P.sun[2]); float z=max(rd.z,0.f); float hz=exp(-z*5.5f), hz2=exp(-z*17.f);
  float mu=dot3(rd,sun); float az=dot3(nrm(V(rd.x,rd.y,0)),nrm(V(sun.x,sun.y,0)))*.5f+.5f;
  v3 top=V(.028f,.060f,.115f); v3 mid=mix3(V(.13f,.20f,.27f),V(.42f,.30f,.22f),az*az); v3 low=mix3(V(.40f,.31f,.29f),V(1.25f,.62f,.27f),az*az*az);
  v3 c=mix3(top,mid,hz); c=mix3(c,low,hz2*.85f);
  float g=max(mu,0.f); c+=V(1.f,.52f,.20f)*(.55f*pow(g,14.f)+1.4f*pow(g,140.f)); return c; }
static inline v3 sky(const uniform Params &P,v3 rd){
  v3 sun=V(P.sun[0],P.sun[1],P.sun[2]); v3 c=skyBase(P,rd);
  float star=0; v3 as_=(astros(P,rd,70.f,3,.55f)*.30f+astros(P,rd,150.f,8,.50f)*.13f)*sst(.06f,.42f,rd.z); star=as_.y; c+=as_;
  v3 pc;float pa; if(P.marte>.5f){ v3 pd=V(P.planetDir[0],P.planetDir[1],P.planetDir[2]); fobos(P,rd,pd,P.planetR,pc,pa); v3 c2;float a2; fobos(P,rd,nrm(pd+V(-.30f,.10f,.17f)),P.planetR*.13f,c2,a2); if(a2>0){ pc=c2; pa=a2; } pc=pc*1.5f; } else gigante(P,rd,1.f,pc,pa); 
  // el planeta se ve a traves de la atmosfera
  float ex=1-exp(-max(rd.z,0.f)*7.f-.10f); c=c-as_*pa+pc*(pa*ex*.55f);
  // sol
  float mu=dot3(rd,sun); c+=V(1.f,.72f,.42f)*(60.f*sst(.99985f,.99993f,mu)+3.f*pow(max(mu,0.f),2400.f));
  // cirros
  if(rd.z>.015f){ float k=1.f/(rd.z+.06f); float cx=rd.x*k+P.time*.010f,cy=rd.y*k; 
    if(P.marte>.5f){ float wx=fbm2(cx*.31f+2.f,cy*.42f+5.f,3)-.5f,wy=fbm2(cx*.36f+9.f,cy*.36f+1.f,3)-.5f; float X=cx+wx*1.7f,Y=cy+wy*1.15f; float n=fbm2(X*.55f,Y*2.1f,5); float fi=fbm2(X*2.3f+4.f,Y*13.f+n*2.5f,4); float hb=fbm2(X*5.2f+1.f,Y*52.f+fi*3.f,3); uniform float sh_=1.f/max(sqrt(P.sun[0]*P.sun[0]+P.sun[1]*P.sun[1]),.01f); float n1=fbm2(X*.55f+P.sun[0]*sh_*.10f,Y*2.1f+P.sun[1]*sh_*.40f,4); float b=n*.74f+fi*.36f; float d=sst(.51f,.80f,b)*(.50f+1.0f*hb)*sst(.015f,.14f,rd.z); float li=sat(.5f+5.f*(n-n1)); float al2=sst(.46f,.75f,fbm2(X*.9f+11.f,Y*.7f+3.f,3))*sst(.30f,.75f,fbm2(X*7.f+Y*3.f,Y*24.f-X*2.f,4))*sst(.03f,.25f,rd.z)*.20f;
      v3 cc=mix3(V(.33f,.265f,.27f),V(1.5f,.78f,.42f),pow(max(mu,0.f)*.5f+.5f,3.f))*(.72f+.62f*li); float g=max(mu,0.f); cc+=V(1.6f,.85f,.42f)*(pow(g,22.f)*(1-.6f*sat(d))); c=mix3(c,cc,sat(d)*.64f); c=mix3(c,cc*1.05f,al2); }
    else { float n=fbm2(rd.x*k*.55f+P.time*.006f,cy*2.1f,5); float n2=fbm2(rd.x*k*1.9f+4.f,cy*6.f+n*2.f,4); float d=sst(.50f,.82f,n*.72f+n2*.38f)*sst(.015f,.14f,rd.z); v3 cc=mix3(V(.34f,.27f,.27f),V(1.5f,.78f,.42f),pow(max(mu,0.f)*.5f+.5f,3.f)); c=mix3(c,cc,d*.55f); } }
  return c; }

// mesetas lejanas
static inline float mesa(float az,uniform float seed,uniform float f){ float n=fbm2(az*f+seed,seed,4); float m=sst(.42f,.60f,n); return m*(.55f+.45f*vn2(az*f*2.3f+seed,3.f))+.12f*fbm2(az*f*9.f,seed,3); }

// --- montanas de Marte: macizos con crestas y estratos, desde 4 km. Altura en el punto (x,y)
static inline float monteB(float x,float y,uniform int oc,float &w_){ float dx=x-2048.f,dy=y-2600.f; float r=sqrt(dx*dx+dy*dy); float w=sst(3500.f,6000.f,r); float ir=1.f/max(r,1.f); 
  float m=.58f+.75f*sst(.36f,.64f,fbm2(dx*ir*2.3f+11.f,dy*ir*2.3f+4.f,3)); float X=x*.00034f+5.f,Y=y*.00034f+9.f; X+=.35f*vn2(X*1.7f,Y*1.7f); float a=.55f,s=0,pr=1; 
  for(uniform int i=0;i<oc;i++){ float v=1-abs(2*vn2(X,Y)-1.f); v*=v; s+=a*v*pr; pr=.25f+.75f*v; float nx=1.68f*X+1.26f*Y+3.1f; Y=-1.26f*X+1.68f*Y+7.7f; X=nx; a*=.48f; }
  m*=1+.80f*sst(.50f,.95f,dy*ir);
  float h=w*m*pow(s,1.25f)*2050.f*(.60f+.45f*sst(6000.f,11000.f,r)); w_=w; return h; }
static inline float monte(float x,float y,uniform int oc){ float w; float h=monteB(x,y,oc,w); float q=h/125.f; float f=fr(q); float te=125.f*(floor(q)+sst(.22f,.86f,f)); return mixf(h,te,.50f)-60.f*(1-w); }
#define NM 6144
#define LM 16000.f
export void hornea(uniform float o[],uniform int y0,uniform int y1){ for(uniform int y=y0;y<y1;y++) foreach(x=0 ... NM){ float X=2048.f+((x+.5f)/NM*2-1)*LM,Y=2600.f+((y+.5f)/NM*2-1)*LM; o[y*NM+x]=monte(X,Y,6); } }
export void hornea_base(uniform float o[],uniform int n,uniform int y0,uniform int y1,uniform int oc){ for(uniform int y=y0;y<y1;y++) foreach(x=0 ... n){ float X=2048.f+((x+.5f)/n*2-1)*LM,Y=2600.f+((y+.5f)/n*2-1)*LM; float w; o[y*n+x]=monteB(X,Y,oc,w); } }
static inline float monB(const uniform float * uniform m,float x,float y){ float u=clamp(((x-2048.f)/LM+1)*.5f*NM-.5f,0.f,NM-1.01f),v=clamp(((y-2600.f)/LM+1)*.5f*NM-.5f,0.f,NM-1.01f); int ix=(int)u,iy=(int)v; u-=ix; v-=iy; int k=iy*NM+ix;
  #pragma ignore warning(perf)
  return mixf(mixf(m[k],m[k+1],u),mixf(m[k+NM],m[k+NM+1],u),v); }
static inline void monL(const uniform unsigned int * uniform m,float x,float y,float &gx,float &gy,float &S,float &ao,float &se){ float u=clamp(((x-2048.f)/LM+1)*.5f*NM-.5f,0.f,NM-1.01f),v=clamp(((y-2600.f)/LM+1)*.5f*NM-.5f,0.f,NM-1.01f); int ix=(int)u,iy=(int)v; u-=ix; v-=iy; int k[4]; k[0]=2*(iy*NM+ix); k[1]=k[0]+2; k[2]=k[0]+2*NM; k[3]=k[2]+2; float w[4]; w[0]=(1-u)*(1-v); w[1]=u*(1-v); w[2]=(1-u)*v; w[3]=u*v; gx=0;gy=0;S=0;ao=0;se=0;
  for(uniform int i=0;i<4;i++){ int ki=k[i];
    #pragma ignore warning(perf)
    unsigned int A=m[ki];
    #pragma ignore warning(perf)
    unsigned int B=m[ki+1];
    float sx=(float)((int)(A&0xffff))*(2.f/65535.f)-1.f,sy=(float)((int)(A>>16))*(2.f/65535.f)-1.f,q=w[i]; gx+=q*6.f*sx*abs(sx); gy+=q*6.f*sy*abs(sy); S+=q*(1.f/255.f)*(float)((int)(B&255)); ao+=q*(1.f/255.f)*(float)((int)((B>>8)&255)); se+=q*(1.f/255.f)*(float)((int)((B>>16)&255)); } }
static inline float monteMarch(const uniform Params &P,v3 ro,v3 rd,float t0){ float t=t0,tp=max(t0*.985f,1900.f),res=-1.f; if(t0<1e8f)
  for(uniform int i=0;i<340;i++){ v3 p=ro+rd*t; if(p.z>2300.f&&rd.z>0) break; float d=p.z-monB(P.mon,p.x,p.y); if(d<0){ res=t; break; } tp=t; t+=max(d*.42f,t*.0021f); if(t>16500.f) break; }
  if(res>0){ float a=tp,b=res; for(uniform int k=0;k<8;k++){ float m=(a+b)*.5f; v3 p=ro+rd*m; if(p.z<monB(P.mon,p.x,p.y)) b=m; else a=m; } res=b; } return res; }
// relieve menudo de los acantilados: repisas de estrato y grietas verticales (metros hacia fuera). px: huella del pixel
static inline float detM(v3 p,float px,float &es){ float z=p.z+fbm2(p.x*.0012f,p.y*.0012f,2)*70.f; float a=vn2(z*.050f,3.f)+.55f*vn2(z*.117f+4.f,9.f)*sst(9.f,4.f,px)+.33f*vn2(z*.29f+2.f,5.f)*sst(4.f,1.6f,px); es=a*(1.f/1.88f); float g1=1-abs(2*vn3(V(p.x*.030f,p.y*.030f,p.z*.0075f))-1.f),g2=1-abs(2*vn3(V(p.x*.083f+7.f,p.y*.083f,p.z*.021f))-1.f),g3=vn3(V(p.x*.21f,p.y*.21f+3.f,p.z*.11f)); return 8.f*sst(.25f,.80f,es)-7.f*g1*g1*g1-3.2f*g2*g2*sst(7.f,3.f,px)+1.5f*g3*sst(4.f,1.5f,px); }
static inline v3 monteColor(const uniform Params &P,v3 ro,v3 rd,float t){ v3 p=ro+rd*t; v3 sun=V(P.sun[0],P.sun[1],P.sun[2]); v3 sc=V(P.sunCol[0],P.sunCol[1],P.sunCol[2]); float px=t*2*P.tanx/P.W; float gx,gy,sh,ao,se; monL(P.monl,p.x,p.y,gx,gy,sh,ao,se); v3 n0=nrm(V(-gx,-gy,1)); float sl=1-n0.z; float ro_=sst(.10f,.34f,sl); 
  float e=max(1.1f,px*1.1f); float s0,s1; v3 k1=V(1,-1,-1),k2=V(-1,-1,1),k3=V(-1,1,-1),k4=V(1,1,1); float d0=detM(p,px,s0); v3 g=(k1*detM(p+k1*e,px,s1)+k2*detM(p+k2*e,px,s1)+k3*detM(p+k3*e,px,s1)+k4*detM(p+k4*e,px,s1))*(.25f/e); g=g-n0*dot3(g,n0); v3 n=nrm(n0-g*(.10f+.75f*ro_)*sst(16.f,3.f,px)); 
  float b=fbm2(p.z*.030f+fbm2(p.x*.004f,p.y*.004f,3)*2.f,3.f,4); v3 al=mix3(V(.27f,.120f,.068f),V(.60f,.325f,.180f),sst(.28f,.68f,b*.55f+s0*.45f)); al=mix3(al,V(.20f,.095f,.062f),.36f*sst(.55f,.80f,vn3(V(p.x*.016f,p.y*.016f,p.z*.0022f)))*ro_); al=al*(.72f+.40f*sat((d0+7.f)*.075f)); v3 du=V(.62f,.345f,.190f)*(.92f+.16f*fbm2(p.x*.011f,p.y*.011f,3)); al=mix3(al,du,(1-ro_)*(.55f+.45f*se)); 
  float cav=sat(.55f+.05f*(d0+6.f)); v3 amb=skyBase(P,nrm(V(n.x*.6f,n.y*.6f,1.f)))*(1.75f*(.55f+.45f*n.z))+V(.05f,.085f,.15f)*.9f+V(.36f,.165f,.080f)*(.30f*(1-.6f*n.z)); v3 c=al*(sc*(max(dot3(n,sun),0.f)*sst(-.03f,.10f,dot3(n0,sun)+.02f)*sh)+amb*(ao*mixf(1.f,cav,ro_))); 
  float f=1-exp(-t*(.000060f+.000135f*exp(-max(p.z,0.f)/260.f))); float mu=max(dot3(rd,sun),0.f); v3 fc=skyBase(P,nrm(V(rd.x,rd.y,max(rd.z,0.f)*.4f+.035f)))*.92f+V(1.f,.50f,.20f)*(.35f*pow(mu,5.f)); return mix3(c,fc,f); }
// --- rocas: bloques angulosos trazados de verdad
static inline float sdRoca(v3 q,uniform float sd,uniform float al,uniform int oc){ q.z/=al; q.x*=.82f; float d=len3(q)-1.f; for(uniform int k=0;k<7;k++){ uniform int si=(uniform int)sd; uniform float a=h2u(si+k*13,5)*6.2832f,z=h2u(si+k*7,11)*1.7f-.6f; uniform float c=sqrt(max(1-min(z*z,1.f),0.f)); d=max(d,q.x*cos(a)*c+q.y*sin(a)*c+q.z*min(z,1.f)-(.50f+.30f*h2u(si+k,23))); } 
  d-=.16f*(fbm3(q*2.6f+V(sd,sd*.7f,0),oc)-.5f); return d*min(al,1.f)*.80f; }
static inline float pica(v3 q){ // relieve fino de basalto: aristas, poros de gas y grietas (positivo = saliente)
  float r=0,a=.5f; v3 k=q*4.3f+V(3.1f,7.7f,1.3f); for(uniform int i=0;i<5;i++){ float v=1-abs(2*vn3(k)-1.f); r+=a*v*v; a*=.52f; k=k*2.07f+V(1.7f,9.2f,4.4f); } float p1=vn3(q*21.f+5.f),p2=vn3(q*43.f+2.f); float po=sst(.66f,.80f,p1)*.8f+sst(.68f,.82f,p2)*.45f; float g=abs(vn3(q*2.2f+V(4,4,4))+.35f*vn3(q*6.1f)-.68f); return r*.075f-po*.030f-.05f*sst(.035f,.0f,g); }
static inline float rocaMarch(const uniform Params &P,v3 ro,v3 rd,float tmax,int &id){ float best=tmax; id=-1; 
  for(uniform int i=0;i<P.nRoca;i++){ uniform v3 c={P.roca[i*8],P.roca[i*8+1],P.roca[i*8+2]}; uniform float R=P.roca[i*8+3]; v3 o=ro-c; float b=dot3(o,rd),q=dot3(o,o)-R*R*1.7f; float D=b*b-q; 
    cif(D>0&&-b+sqrt(max(D,0.f))>0&&-b-sqrt(max(D,0.f))<best){ float sq=sqrt(D); float t=max(-b-sq,.05f),t1=min(-b+sq,best); uniform float cg=cos(P.roca[i*8+4]),sg=sin(P.roca[i*8+4]),iR=1.f/R; float px=t*2*P.tanx/P.W; v3 od=V((cg*o.x+sg*o.y)*iR,(-sg*o.x+cg*o.y)*iR,o.z*iR),rr=V((cg*rd.x+sg*rd.y)*iR,(-sg*rd.x+cg*rd.y)*iR,rd.z*iR);
      for(uniform int k=0;k<30;k++){ if(t>=t1) break; float d=sdRoca(od+rr*t,P.roca[i*8+6],P.roca[i*8+5],3)*R; if(d<px*.6f+.0006f){ best=t; id=i; break; } t+=max(d,.0025f*R+px*.3f); } } }
  return id>=0?best:-1.f; }
static inline float rocaSombra(const uniform Params &P,v3 p,float &ao){ uniform v3 s={P.sun[0],P.sun[1],P.sun[2]}; float r=1; ao=1; for(uniform int i=0;i<P.nRoca;i++){ uniform float R=P.roca[i*8+3]; v3 c=V(P.roca[i*8],P.roca[i*8+1],P.roca[i*8+2])-p; float tc=dot3(c,s); float d2=dot3(c,c); if(d2>R*R*120.f) continue; v3 q=c-s*tc; float d=sqrt(q.x*q.x+q.y*q.y+q.z*q.z/(P.roca[i*8+5]*P.roca[i*8+5]))/R; if(tc>0) r*=sst(.62f,.90f+tc*.022f/R,d); ao*=1-.50f*sst(1.75f,.75f,sqrt(d2)/R); } return r; }
// --- huella de bota: profundidad con reborde y dibujo de la suela. (u ancho, v largo)
static inline float huellaH(float u,float v){ float hw=.050f+.0085f*cos((v-.065f)*19.f)-.006f*sst(-.02f,-.06f,v)*0.f; float d=max(abs(u)-hw,abs(v)-.150f); { float cy=abs(v)-.105f; if(cy>0){ float ex=abs(u)/hw; d=max(d,(sqrt(ex*ex+(cy/.047f)*(cy/.047f))-1.f)*.045f); } }
  float hu=sst(.007f,-.010f,d); float tr=.0055f*sst(-.35f,.35f,sin(v*224.f+abs(u)*70.f))*sst(-.006f,-.016f,d); return hu*(-.030f+tr)+.0080f*exp(-(d-.018f)*(d-.018f)*(d>.018f?1300.f:4200.f))*(1-hu); }
static inline float huellas(const uniform Params &P,float x,float y){ float h=0; float ru=(vn2(x*85.f,y*85.f)-.5f)*.012f+(vn2(x*31.f,y*31.f)-.5f)*.010f; for(uniform int i=0;i<P.nHue;i++){ uniform float hx=P.hue[i*4],hy=P.hue[i*4+1],c=cos(P.hue[i*4+2]),s=sin(P.hue[i*4+2]); float dx=x-hx,dy=y-hy; if(dx*dx+dy*dy<.050f){ uniform float q=P.hue[i*4+3]; uniform float fa=abs(q)-1; float v=dx*c+dy*s,u=(dx*s-dy*c)*(q<0?-1.f:1.f); float e=huellaH(u-.010f*sst(-.05f,.12f,v)+ru,v+ru); if(fa>1e-4f) e*=clamp(1-5.3f*fa*(v+.15f),0.f,1.f); h=abs(e)>abs(h)?e:h; } } return h; }
// --- guijarros (solo sombreado): devuelve altura relativa del guijarro y su semilla
static inline float guijarro(const uniform Params &P,float x,float y,uniform float ce,uniform int sd,float &se){ float X=floor(x/ce),Y=floor(y/ce); int ix=(int)X+sd,iy=(int)Y; float h0=h2i(ix,iy); se=h0; float ma=sst(.46f,.66f,vn2(x*.11f+sd,y*.11f)); if(h0>.10f+.42f*ma) return 0.f; float r=ce*(.07f+.20f*h2i(ix+5,iy)); float cx=(X+.3f+.4f*h2i(ix,iy+3))*ce,cy=(Y+.3f+.4f*h2i(ix+9,iy))*ce; if(P.senda[2]!=0||P.senda[3]!=0){ float ds=abs((cx-P.senda[0])*P.senda[3]-(cy-P.senda[1])*P.senda[2]); if(ds<.26f+r) return 0.f; } float dx=x-cx,dy=y-cy; float an=atan2(dy,dx); float d=sqrt(dx*dx+dy*dy)/(r*(.84f+.16f*sin(an*3.f+h0*40.f)+.09f*sin(an*5.f+h0*90.f))); return d<1?r*.72f*sqrt(1-d*d):0.f; }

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

static inline float sunShadow(const uniform Params &P,const uniform float hm[],v3 p,uniform int steps,bool ring,float t0=.8f){ // t0: a lo lejos se arranca pegado al suelo y con pasos finos, o el rayo se salta la cresta y deja dientes de luz
  v3 s=V(P.sun[0],P.sun[1],P.sun[2]); uniform float is=1.f/P.hmScale; uniform float hz=sqrt(1-P.sun[2]*P.sun[2]); uniform float den=max(.8f*hz-P.sun[2],.08f);
  float t=t0,r=1; 
  for(uniform int i=0;i<steps;i++){ v3 q=p+s*t; float d=q.z-hBil(hm,P.hmN,is,q.x,q.y); if(d<-.15f){ r=0; break; } r=min(r,sat(.25f+55.f*d/t)); t+=max(d/den*.85f,(t0<.7f&&t<5.f?.16f:.5f)+t*.02f); if(q.z>P.hmax||t>1400.f) break; }
  if(P.ringVis>.5f&&ring&&r>.01f){ v3 ro=toRing(P,p); uniform float c=cos(P.ringRot),sn=sin(P.ringRot); v3 rd=V(c*s.x+sn*s.y,-sn*s.x+c*s.y,s.z); float mn; float h=ringMarch(P,ro,rd,2500.f,36,mn); if(h>0) r=0; else r*=sst(-.2f,2.2f,mn); }
  // sombras de los personajes (capsulas)
  for(uniform int k=0;k<2;k++){ uniform float ax,ay,az,ah; if(k==0){ax=P.actor[0];ay=P.actor[1];az=P.actor[2];ah=P.actor[3];}else{ax=P.actor2[0];ay=P.actor2[1];az=P.actor2[2];ah=P.actor2[3];}
    if(ah!=0){ uniform float rad=(ah>0)?.30f:.24f; uniform float hh=abs(ah); 
      v3 o=p-V(ax,ay,az); float a=s.x*s.x+s.y*s.y; float tt=-(o.x*s.x+o.y*s.y)/a; if(tt>0){ float z=o.z+s.z*tt; float ex=o.x+s.x*tt,ey=o.y+s.y*tt; float dd=sqrt(ex*ex+ey*ey); float lo=(ah>0)?0.f:(hh-.25f); float vz=max(max(lo+.1f-z,z-hh+.1f),0.f); dd=sqrt(dd*dd+vz*vz); r*=sst(rad*.72f,rad*1.12f+tt*.012f,dd); } } }
  return r; }

// --- sombras de los personajes: piramide (cobertura, cobertura*profundidad) vista desde la luz
static inline void smTex(const uniform float * uniform D,uniform int N,int l,float u,float v,float &m,float &z){
  int n=N>>l; int off=(4*(N*N-n*n))/3; float x=clamp(u*n-.5f,0.f,n-1.001f),y=clamp(v*n-.5f,0.f,n-1.001f); int ix=(int)x,iy=(int)y; x-=ix; y-=iy; int k=2*(off+iy*n+ix);
  #pragma ignore warning(perf)
  m=mixf(mixf(D[k],D[k+2],x),mixf(D[k+2*n],D[k+2*n+2],x),y);
  #pragma ignore warning(perf)
  z=mixf(mixf(D[k+1],D[k+3],x),mixf(D[k+2*n+1],D[k+2*n+3],x),y); }
static inline void smLod(const uniform float * uniform D,uniform int N,float lod,float u,float v,float &m,float &z){ lod=clamp(lod,0.f,6.99f); int l=(int)lod; float f=lod-l; float m1,z1; smTex(D,N,l,u,v,m,z); smTex(D,N,l+1,u,v,m1,z1); m=mixf(m,m1,f); z=mixf(z,z1,f); }
static inline float sombraP(const uniform Params &P,uniform int i,v3 p){
  if(i>=P.nSm) return 0.f; const uniform float * uniform D=i==0?P.smD0:P.smD1; v3 d=p-V(P.smC[3*i],P.smC[3*i+1],P.smC[3*i+2]); uniform float H=P.smH[i];
  float u=.5f+.5f*(d.x*P.smU[3*i]+d.y*P.smU[3*i+1]+d.z*P.smU[3*i+2])/H,v=.5f+.5f*(d.x*P.smV[3*i]+d.y*P.smV[3*i+1]+d.z*P.smV[3*i+2])/H,z=d.x*P.smS[3*i]+d.y*P.smS[3*i+1]+d.z*P.smS[3*i+2]; float o=0;
  if(u>0&&u<1&&v>0&&v<1){ uniform float q=P.smK[i]*P.smN/(2*H)/.62f; float m,a; smLod(D,P.smN,log(max(q*max(-z,.05f),1.f))*1.4427f+1.f,u,v,m,a);
    if(m>.0004f){ float t=max(a/m-z,0.f); smLod(D,P.smN,log(max(q*t,1.f))*1.4427f,u,v,m,a); if(m>.0004f) o=m*sst(.0f,.035f,a/m-z); } 
    o*=sst(0.f,.03f,min(min(u,1-u),min(v,1-v))); }
  return o; }
static inline float contactoP(const uniform Params &P,v3 p){ // 1 = libre
  if(P.aoN<=0) return 1.f; float u=.5f+.5f*(p.x-P.aoC[0])/P.aoH,v=.5f+.5f*(p.y-P.aoC[1])/P.aoH; float o=1; uniform int n=P.aoN;
  if(u>0&&u<1&&v>0&&v<1){ float x=clamp(u*n-.5f,0.f,n-1.001f),y=clamp(v*n-.5f,0.f,n-1.001f); int ix=(int)x,iy=(int)y; x-=ix; y-=iy; int k=iy*n+ix;
    #pragma ignore warning(perf)
    o=mixf(mixf(P.aoD[k],P.aoD[k+1],x),mixf(P.aoD[k+n],P.aoD[k+n+1],x),y); }
  return o; }

static inline float glowLine(v3 ro,v3 rd,float tmax,v3 c,float &tc){ // distancia minima rayo-eje vertical (z>c.z)
  float a=rd.x*rd.x+rd.y*rd.y; tc=-((ro.x-c.x)*rd.x+(ro.y-c.y)*rd.y)/max(a,1e-5f); tc=clamp(tc,0.f,tmax); v3 p=ro+rd*tc-c; float d=sqrt(p.x*p.x+p.y*p.y); if(p.z<0) d=len3(p); return d; }


// --- suelo horneado por arena.py: pendiente, albedo, luz propia, piedra y altura; piramide de medias
struct Tex { float gx,gy,al,S,ma,h; };
static inline Tex texN(const uniform unsigned int * uniform T,uniform int N,int l,float u,float v){
  Tex o; int n=N>>l; int off=2*((4*(N*N-n*n))/3); float x=(u-floor(u))*n-.5f,y=(v-floor(v))*n-.5f; float x0=floor(x),y0=floor(y); float fx=x-x0,fy=y-y0; int m=n-1,ix=(int)x0,iy=(int)y0; 
  int a=(iy&m)*n,b=((iy+1)&m)*n,c=ix&m,d=(ix+1)&m; int k[4]; k[0]=off+2*(a+c); k[1]=off+2*(a+d); k[2]=off+2*(b+c); k[3]=off+2*(b+d); float w[4]; w[0]=(1-fx)*(1-fy); w[1]=fx*(1-fy); w[2]=(1-fx)*fy; w[3]=fx*fy; o.gx=0;o.gy=0;o.al=0;o.S=0;o.ma=0;o.h=0;
  for(uniform int i=0;i<4;i++){ int ki=k[i];
    #pragma ignore warning(perf)
    unsigned int A=T[ki];
    #pragma ignore warning(perf)
    unsigned int B=T[ki+1];
    float sx=(float)((int)(A&0xffff))*(2.f/65535.f)-1.f,sy=(float)((int)(A>>16))*(2.f/65535.f)-1.f,q=w[i]; o.gx+=q*2.5f*sx*abs(sx); o.gy+=q*2.5f*sy*abs(sy); o.al+=q*(1.6f/255.f)*(float)((int)(B&255)); o.S+=q*(2.f/255.f)*(float)((int)((B>>8)&255)); o.ma+=q*(1.f/255.f)*(float)((int)((B>>16)&255)); o.h+=q*((1.f/255.f)*(float)((int)(B>>24))-.25f); }
  return o; }
static inline Tex mezT(Tex a,Tex b,float f){ Tex o; o.gx=mixf(a.gx,b.gx,f); o.gy=mixf(a.gy,b.gy,f); o.al=mixf(a.al,b.al,f); o.S=mixf(a.S,b.S,f); o.ma=mixf(a.ma,b.ma,f); o.h=mixf(a.h,b.h,f); return o; }
static inline Tex texL(const uniform unsigned int * uniform T,uniform int N,uniform float mx,float lod,float u,float v){ lod=clamp(lod,0.f,mx-.01f); int l=(int)lod; return mezT(texN(T,N,l,u,v),texN(T,N,l+1,u,v),lod-l); }
static inline float altN(const uniform unsigned int * uniform T,uniform int N,int l,float u,float v){ int n=N>>l; int off=2*((4*(N*N-n*n))/3); float x=(u-floor(u))*n-.5f,y=(v-floor(v))*n-.5f; float x0=floor(x),y0=floor(y); float fx=x-x0,fy=y-y0; int m=n-1,ix=(int)x0,iy=(int)y0; int a=(iy&m)*n,b=((iy+1)&m)*n,c=ix&m,d=(ix+1)&m;
  #pragma ignore warning(perf)
  unsigned int A=T[off+2*(a+c)+1]; 
  #pragma ignore warning(perf)
  unsigned int B=T[off+2*(a+d)+1]; 
  #pragma ignore warning(perf)
  unsigned int C=T[off+2*(b+c)+1]; 
  #pragma ignore warning(perf)
  unsigned int D=T[off+2*(b+d)+1]; return mixf(mixf((float)((int)(A>>24)),(float)((int)(B>>24)),fx),mixf((float)((int)(C>>24)),(float)((int)(D>>24)),fx),fy)*(1.f/255.f)-.25f; }
static const uniform float EX=.349920f,EY=-.936785f;   // eje del viento (u) de las texturas en el mundo
// desplazamiento al azar de cada loseta para que no se repita el dibujo
static inline void azar(float x,float y,uniform float esc,float &a1,float &a2,float &b1,float &b2,float &f){ float k=vn2(x*esc+3.7f,y*esc+8.1f)*7.f; int i=(int)floor(k); f=k-i; a1=h2i(i,11); a2=h2i(i,47); b1=h2i(i+1,11); b2=h2i(i+1,47); }
static inline float relieve(const uniform Params &P,float x,float y,int la,int lc,float kA,float a1,float a2,float c1,float c2){ float U=x*EX+y*EY,V=-x*EY+y*EX; return .05f*kA*altN(P.tsue,4096,la,U*.125f+a1,V*.125f+a2)+.25f*altN(P.tcan,4096,lc,U*(1.f/24.f)+c1,V*(1.f/24.f)+c2); }

static inline float bucles(v3 q){ float s=0,a=.52f; for(uniform int i=0;i<5;i++){ s+=a*abs(2*vn3(q)-1.f); a*=.50f; q=q*2.06f+V(3.1f,1.7f,5.3f); } return s; }   // bultos redondeados de humo
// --- rejilla previa, un nudo cada 4x4 pixeles: tramo libre del haz, polvo integrado y comienzo de las montanas
#define GP 4
struct Rej { const uniform float * uniform g; uniform int w,y0,n; };
static void marchaPolvo(const uniform Params &P,const uniform float hm[],const uniform float ao[],v3 ro,v3 rd,float tstart,uniform float cono,float &tini,float &thit,float &DT,v3 &DA){
  uniform float is=1.f/P.hmScale; v3 sun=V(P.sun[0],P.sun[1],P.sun[2]); v3 sc=V(P.sunCol[0],P.sunCol[1],P.sunCol[2]); float hzr=sqrt(max(1-rd.z*rd.z,1e-6f)); float den=max(.8f*hzr-rd.z,.04f); uniform float TM=9000.f; float t=tstart; thit=TM; tini=-1;
  if(ro.z+rd.z*t>P.hmax&&rd.z<0) t=max(t,(P.hmax-ro.z)/rd.z);
  DT=1; DA=V(0,0,0); float mu0=max(dot3(rd,sun),0.f); v3 dlit=sc*(.050f+.42f*pow(mu0,7.f))+skyBase(P,V(0,0,1))*.9f; uniform float gA=P.ringOn*.35f+P.portal*2.2f+P.beam*4.f; uniform v3 RC0={P.ringC[0],P.ringC[1],P.ringC[2]};
  if(!(rd.z>0&&ro.z>P.hmax)){
   for(uniform int i=0;i<150;i++){ v3 p=ro+rd*t; float d=p.z-hBil(hm,P.hmN,is,p.x,p.y); if(tini<0&&d<cono*t+.004f) tini=t; if(d<.00035f*t+.004f){ thit=t; break; } float st=max(d/den,.0012f*t+.01f)*.96f;
     cif(P.dust>0&&d<9.f&&t<1500.f){ v3 q=p+rd*(st*.5f); float hq=max(q.z-hBil(hm,P.hmN,is,q.x,q.y),0.f); float n=fbm3(V(q.x*.040f-P.time*.55f+q.y*.012f,q.y*.075f-P.time*.16f,hq*.20f+P.time*.05f),4); float cs=sst(.90f,.985f,hBil(ao,P.hmN,is,q.x-3.f,q.y-1.f));
       float dn=P.dust*(exp(-hq*.75f)*sst(.38f,.74f,n)*.030f+cs*exp(-hq*.60f)*sst(.32f,.68f,n)*.085f)*sst(1500.f,500.f,t); float kk=exp(-dn*min(st,14.f)); 
       v3 lc=dlit; if(gA>.001f&&P.ringVis>.5f){ v3 L=q-RC0; lc+=V(.16f,.62f,1.35f)*(gA*.30f*RR*RR/(dot3(L,L)+RR*RR*.2f)); }
       DA+=lc*(DT*(1-kk)); DT*=kk; }
     t+=st; if(t>TM||(rd.z>0&&p.z>P.hmax)) break; } }
  if(tini<0) tini=t; }
static inline float monteIni(const uniform Params &P,v3 ro,v3 rd,uniform float cono){ float t=1900.f,res=1e9f; for(uniform int i=0;i<340;i++){ v3 p=ro+rd*t; if(p.z>2300.f&&rd.z>0) break; float d=p.z-monB(P.mon,p.x,p.y); if(d<cono*t){ res=t; break; } t+=max(d*.42f,t*.0021f); if(t>16500.f) break; } return res; }
static inline v3 rayo(const uniform Params &P,float fx,float fy){ float u=(fx/P.W*2-1)*P.tanx,v=(1-fy/P.H*2)*P.tany; return nrm(V(P.fwd[0]+P.rgt[0]*u+P.upv[0]*v,P.fwd[1]+P.rgt[1]*u+P.upv[1]*v,P.fwd[2]+P.rgt[2]*u+P.upv[2]*v)); }
static uniform float * uniform rejilla(const uniform Params &P,const uniform float hm[],const uniform float ao[],uniform int y0,uniform int y1,uniform Rej &R){
  R.w=P.W/GP+3; R.y0=y0/GP-1; uniform int gh=y1/GP-y0/GP+3; uniform float * uniform G=uniform new uniform float[R.w*gh*8]; R.g=G; uniform v3 ro={P.cam[0],P.cam[1],P.cam[2]}; uniform float px=2*P.tanx/P.W;
  for(uniform int gy=0;gy<gh;gy++) foreach(gx=0 ... R.w){ v3 rd=rayo(P,(gx-.5f)*GP,(gy+R.y0+.5f)*GP); float ti,th,DT; v3 DA; marchaPolvo(P,hm,ao,ro,rd,.3f,px*GP*1.15f,ti,th,DT,DA); float mt=1900.f; cif(P.marte>.5f&&th>1500.f){ if(rd.z<.33f) mt=monteIni(P,ro,rd,px*GP*2.7f); else mt=1e9f; } int o=(gy*R.w+gx)*8; G[o]=ti;G[o+1]=th;G[o+2]=DT;G[o+3]=DA.x;G[o+4]=DA.y;G[o+5]=DA.z;G[o+6]=mt; }
  return G; }
static inline void polvoRej(const uniform Rej &R,float fx,float fy,float t,float &DT,v3 &DA,float &peso){ float u=fx*(1.f/GP)+.5f,v=fy*(1.f/GP)-.5f-R.y0; int ix=(int)floor(u),iy=(int)floor(v); u-=ix; v-=iy; float lt=min(t,1500.f); float a=0,w0=0; v3 b=V(0,0,0);
  for(uniform int k=0;k<4;k++){ int o=((iy+(k>>1))*R.w+ix+(k&1))*8; float w=((k&1)?u:1-u)*((k>>1)?v:1-v);
    #pragma ignore warning(perf)
    float q=min(R.g[o+1],1500.f)/lt; q=max(q,1.f/q); w*=sst(3.2f,1.7f,q); w0+=w;
    #pragma ignore warning(perf)
    a+=w*R.g[o+2]; 
    #pragma ignore warning(perf)
    b+=V(R.g[o+3],R.g[o+4],R.g[o+5])*w; }
  peso=w0; float i=1.f/max(w0,1e-6f); DT=a*i; DA=b*i; }
static v3 desierto(const uniform Params &P,const uniform float hm[],const uniform float ao[],v3 ro,v3 rd,float tstart,float jit,float &outT,const uniform Rej &RJ,float fx,float fy){
  uniform float is=1.f/P.hmScale; v3 sun=V(P.sun[0],P.sun[1],P.sun[2]); v3 sc=V(P.sunCol[0],P.sunCol[1],P.sunCol[2]);
  float hzr=sqrt(max(1-rd.z*rd.z,1e-6f)); float den=max(.8f*hzr-rd.z,.04f);
  uniform float TM=9000.f; float t=tstart; float hit=0;
  int nudo=(((int)(fy*(1.f/GP))-RJ.y0)*RJ.w+(int)(fx*(1.f/GP))+1)*8; 
  #pragma ignore warning(perf)
  t=max(t,RJ.g[nudo]);
  if(ro.z+rd.z*t>P.hmax&&rd.z<0) t=max(t,(P.hmax-ro.z)/rd.z);
  if(!(rd.z>0&&ro.z>P.hmax)) for(uniform int i=0;i<150;i++){ v3 p=ro+rd*t; float d=p.z-hBil(hm,P.hmN,is,p.x,p.y); if(d<.00035f*t+.004f){ hit=1; break; } t+=max(d/den,.0012f*t+.01f)*.96f; if(t>TM||(rd.z>0&&p.z>P.hmax)) break; }
  // punto exacto de contacto (Newton): no depende de por donde empezo la marcha, asi la textura no baila
  cif(hit>0&&t<2500.f) for(uniform int i=0;i<3;i++){ v3 p=ro+rd*t; v3 g=hCub(hm,P.hmN,is,p.x,p.y); float v=min(rd.z-g.y*rd.x-g.z*rd.y,-.012f); t-=clamp((p.z-g.x)/v,-.02f*t-.05f,.02f*t+.05f); }
  float DT=1; v3 DA=V(0,0,0); cif(P.dust>0){ float ps; polvoRej(RJ,fx,fy,hit>0?t:TM,DT,DA,ps); cif(ps<.10f){ float q1,q2; marchaPolvo(P,hm,ao,ro,rd,tstart,0.f,q1,q2,DT,DA); } }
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
  if(hit>0&&isRing<.5f){ v3 p=ro+rd*tt; v3 hg=hCub(hm,P.hmN,is,p.x,p.y); Tex TX; TX.gx=0;TX.gy=0;TX.al=1;TX.S=1;TX.ma=0;TX.h=0; float kA=1;
    if(P.suelo>.5f){ float sl0=sqrt(hg.y*hg.y+hg.z*hg.z); float am0=sst(.62f,.40f,sl0); kA=am0*(.35f+.85f*sst(.30f,.62f,vn2(p.x*.031f+1.7f,p.y*.031f))); v3 nb=nrm(V(-hg.y,-hg.z,1)); float cb=max(-dot3(rd,nb),.035f); float pw=tt*P.tanx*2.f/P.W; float a1,a2,b1,b2,fa; azar(p.x,p.y,.105f,a1,a2,b1,b2,fa); float c1,c2,d1,d2,fc_; azar(p.x+50.f,p.y,.030f,c1,c2,d1,d2,fc_); c1=fc_<.5f?c1:d1; c2=fc_<.5f?c2:d2; float kC=sst(0.f,.06f,abs(fc_-.5f));
      if(fa>.5f){ float q1=a1,q2=a2; a1=b1; a2=b2; b1=q1; b2=q2; fa=1-fa; }
      // relieve de cerca: el rayo choca con las piedras y las crestas, que tapan lo de detras
      cif(tt<34.f&&pw<.012f){ uniform int NP=18; float Hm=.115f*kC+.012f; float dt=min(Hm/cb,.9f+tt*.02f)/NP; float th=sqrt(max(1-cb*cb,0.f))*dt; int la=(int)clamp(log(max(max(th*.6f,pw)*512.f,1.f))*1.4427f+.4f,0.f,9.f),lc=(int)clamp(log(max(max(th*.6f,pw)*170.67f,1.f))*1.4427f+.4f,0.f,9.f); float e0=1.f,sr=0; bool hallado=false;
        for(uniform int i=0;i<=NP+3;i++){ if(!hallado){ float s1=-dt*(NP-i); v3 q=p+rd*s1; float h=relieve(P,q.x,q.y,la,lc,kA,a1,a2,c1,c2)*sst(34.f,20.f,tt); float e=-s1*cb-h; if(e<=0){ float w=e0/max(e0-e,1e-5f); sr=(i==0)?s1:(s1-dt+dt*w); hallado=true; } e0=e; } }
        if(hallado){ tt+=sr; p=ro+rd*tt; } }
      float ra=1.f/cb; float fm=pw*pow(min(ra,24.f),.50f); float lA=log(max(fm*512.f,1e-4f))*1.4427f,lC=log(max(fm*170.67f,1e-4f))*1.4427f; v3 dg=V(rd.x+hg.y*0.f,rd.y,0); dg=dg*(pw*ra*.27f/max(sqrt(dg.x*dg.x+dg.y*dg.y),1e-4f)); dg=dg*min(1.f,1.2f/max(pw*ra*.27f,1e-4f));
      float gu=0,gv=0; uniform float nt=.5f; TX.al=0; TX.S=0; 
      for(uniform int j=0;j<2;j++){ uniform float sg=j==0?-1.f:1.f; float x=p.x+dg.x*sg,y=p.y+dg.y*sg; float U=x*EX+y*EY,W=-x*EY+y*EX; Tex A; A.gx=0;A.gy=0;A.al=.955f;A.S=1;A.ma=0;A.h=0;
        cif(lA<7.f){ A=texL(P.tsue,4096,9.f,lA,U*.125f+a1,W*.125f+a2); float zb=fa-.5f; cif(zb>-.16f){ Tex B=texL(P.tsue,4096,9.f,lA,U*.125f+b1,W*.125f+b2); float w=sst(-.05f,.05f,zb+(B.h-A.h)*.35f)*sst(-.16f,-.06f,zb); A=mezT(A,B,w); } }
        Tex C; C.gx=0;C.gy=0;C.al=1;C.S=1;C.ma=0;C.h=0; cif(lC<7.f) C=texL(P.tcan,4096,9.f,lC,U*(1.f/24.f)+c1,W*(1.f/24.f)+c2);
        float cA=kA*(1-C.ma); gu+=nt*(A.gx*mixf(cA,1.f,A.ma)*(1-C.ma)+C.gx*kC); gv+=nt*(A.gy*mixf(cA,1.f,A.ma)*(1-C.ma)+C.gy*kC); TX.al+=nt*mixf(1.f,A.al,1-C.ma)*mixf(1.f,C.al,kC); TX.S+=nt*mixf(1.f,A.S,mixf(cA,1.f,A.ma)*(1-C.ma))*mixf(1.f,C.S,kC); TX.ma+=nt*max(A.ma,C.ma*kC); }
      float ks=.30f+.70f*sst(.0f,.16f,dot3(nb,sun));
      { float U=p.x*EX+p.y*EY,W=-p.x*EY+p.y*EX; float lo=log(max(fm*(2048.f/92.f),1e-4f))*1.4427f; float r1=ks*am0*sst(.36f,.66f,vn2(p.x*.013f+4.f,p.y*.013f+2.f)); cif(lo<7.f&&r1>.01f){ Tex O=texL(P.tond,2048,8.f,lo,U*(1.f/92.f)+.13f,W*(1.f/92.f)); gu+=O.gx*r1; gv+=O.gy*r1; TX.S*=mixf(1.f,O.S,r1); TX.al*=mixf(1.f,O.al,r1); }
        float l2=log(max(fm*(2048.f/640.f),1e-4f))*1.4427f; float r2=ks*sst(.42f,.24f,sl0)*sst(25.f,140.f,tt)*.80f; cif(l2<7.f&&r2>.01f){ Tex O=texL(P.tond,2048,8.f,l2,U*(1.f/640.f)+.41f,W*(1.f/640.f)+.77f); gu+=O.gx*r2; gv+=O.gy*r2; TX.S*=mixf(1.f,O.S,r2); TX.al*=mixf(1.f,O.al,r2); } }
      TX.gx=gu*EX-gv*EY; TX.gy=gu*EY+gv*EX; hg=hCub(hm,P.hmN,is,p.x,p.y); }
    float gx=hg.y,gy=hg.z; float sl=sqrt(gx*gx+gy*gy);
    float pw_=tt*P.tanx*2.f/P.W; float fp=pw_/max(-dot3(rd,nrm(V(-gx,-gy,1))),.05f);
    if(P.suelo>.5f){ gx+=TX.gx; gy+=TX.gy; float k=sst(9.f,2.f,fp); float e=1.3f; float a0=fbm2(p.x*.21f,p.y*.21f,3); gx+=(fbm2(p.x*.21f+.21f*e,p.y*.21f,3)-a0)*.10f*k; gy+=(fbm2(p.x*.21f,p.y*.21f+.21f*e,3)-a0)*.10f*k; }
    else {
    // ondulaciones de arena (ripples) que se desvanecen con la distancia
    float w1=fbm2(p.x*.045f,p.y*.045f,3)*9.f; float dirx=.42f,diry=.907f; float u=p.x*dirx+p.y*diry; float vv=p.x*diry-p.y*dirx;
    float am=sst(.62f,.35f,sl);
    { float f=11.5f; float ph=u*f+w1*3.4f+vn2(p.x*.5f,p.y*.5f)*3.2f; float k=sst(.28f,.06f,fp)*am; float sn,cs; sincos(ph,&sn,&cs); float dv=cs*(1.f+.55f*sn); gx+=dv*.115f*k*dirx; gy+=dv*.115f*k*diry; }
    { float f=2.3f; float ph=u*f+w1*2.2f+vn2(p.x*.16f+5.f,p.y*.16f)*4.f; float k=sst(1.4f,.35f,fp)*am; float sn,cs; sincos(ph,&sn,&cs); gx+=cs*.030f*k*dirx; gy+=cs*.030f*k*diry; }
    { float k=sst(9.f,2.f,fp); float e=1.3f; float a0=fbm2(p.x*.21f,p.y*.21f,3); gx+=(fbm2(p.x*.21f+.21f*e,p.y*.21f,3)-a0)*.16f*k; gy+=(fbm2(p.x*.21f,p.y*.21f+.21f*e,3)-a0)*.16f*k; }
    { float k=sst(.03f,.008f,fp); if(k>0){ gx+=(vn2(p.x*60.f,p.y*60.f)-.5f)*.22f*k; gy+=(vn2(p.x*60.f+31.f,p.y*60.f)-.5f)*.22f*k; } }
    }
    float hs=1,peb=0,pse=0; // sombra propia de huellas y guijarros
    cif(P.nHue>0&&fp<.012f&&p.x>P.hueB[0]&&p.x<P.hueB[1]&&p.y>P.hueB[2]&&p.y<P.hueB[3]){ float e=max(.0022f,fp*.5f); float h0=huellas(P,p.x,p.y); 
      cif(h0!=0){ float kh=sst(.0005f,.0042f,abs(h0)); TX.S=mixf(TX.S,1.f,kh); TX.ma*=1-kh; TX.al=mixf(TX.al,1.f,.6f*kh); float q0=(vn2(p.x*140.f,p.y*140.f)-.5f)*.30f*kh*sst(.006f,.002f,fp),q1=(vn2(p.x*140.f+31.f,p.y*140.f)-.5f)*.30f*kh*sst(.006f,.002f,fp); gx=hg.y+(gx-hg.y)*(1-.78f*kh)+q0+(huellas(P,p.x+e,p.y)-h0)/e; gy=hg.z+(gy-hg.z)*(1-.78f*kh)+q1+(huellas(P,p.x,p.y+e)-h0)/e; uniform float sh_=sqrt(P.sun[0]*P.sun[0]+P.sun[1]*P.sun[1]); uniform float te=P.sun[2]/sh_; for(uniform int k=1;k<=7;k++){ uniform float q=.007f*k*(1+.35f*k); float hk=huellas(P,p.x+P.sun[0]/sh_*q,p.y+P.sun[1]/sh_*q); hs=min(hs,sst(.0060f,-.0015f,hk-h0-q*te)); } hs=.10f+.90f*hs; } }
    cif(P.marte>.5f&&P.suelo<.5f&&tt<46.f){ uniform float ce[2]={.62f,.19f}; float fd0=sst(46.f,24.f,tt); for(uniform int L=0;L<2;L++){ float s1; float fd=fd0*sst(ce[L]*.13f,ce[L]*.035f,fp); if(fd<=0) continue; float g0=guijarro(P,p.x,p.y,ce[L],L*77,s1); uniform float e=ce[L]*.012f; 
        cif(g0>0){ float qx=(guijarro(P,p.x+e,p.y,ce[L],L*77,s1)-g0)/e,qy=(guijarro(P,p.x,p.y+e,ce[L],L*77,s1)-g0)/e; gx=mixf(gx,clamp(qx,-1.6f,1.6f),fd); gy=mixf(gy,clamp(qy,-1.6f,1.6f),fd); peb=fd; pse=s1; } 
        else { uniform float ih=1.f/sqrt(P.sun[0]*P.sun[0]+P.sun[1]*P.sun[1]); float o=0; for(uniform int k=1;k<=4;k++){ uniform float q=ce[L]*.11f*k; float s2; float g=guijarro(P,p.x+P.sun[0]*ih*q,p.y+P.sun[1]*ih*q,ce[L],L*77,s2); o=max(o,sst(0.f,ce[L]*.03f,g-q*P.sun[2]*ih)); } hs*=1-.80f*o*fd; } } }
    v3 n=nrm(V(-gx,-gy,1)); v3 ng=nrm(V(-hg.y,-hg.z,1));
    float lj=P.suelo>.5f?sst(45.f,150.f,tt):0.f; float sh=sunShadow(P,hm,p+ng*(.25f-.17f*lj),52,true,.8f-.62f*lj); float a=hBil(ao,P.hmN,is,p.x,p.y); float cp=contactoP(P,p); sh*=(1-sombraP(P,0,p))*hs*TX.S; a*=cp; if(P.nRoca>0){ float ra; sh*=rocaSombra(P,p,ra); a*=ra; cp*=ra; }
    float nl=max(dot3(n,sun),0.f)*(P.suelo>.5f?sst(.012f,.13f,dot3(ng,sun)):sst(-.02f,.10f,dot3(ng,sun)));
    float var=fbm2(p.x*.012f,p.y*.02f,4); v3 alb=mix3(V(.56f,.315f,.165f),V(.70f,.45f,.265f),sst(.3f,.7f,var)); alb=mix3(alb,V(.40f,.20f,.11f),sst(.42f,.7f,sl)*.35f); if(P.marte>.5f){ alb=V(alb.x*.99f,alb.y*.90f,alb.z*.86f); if(peb>0) alb=mix3(alb,mix3(V(.17f,.095f,.065f),V(.36f,.20f,.125f),fr(pse*37.f)),peb*(.55f+.45f*sst(.75f,.35f,n.z))); }
    if(P.suelo>.5f){ float lu=alb.x*.35f+alb.y*.5f+alb.z*.15f; alb=mix3(alb,V(lu*1.18f,lu*.98f,lu*.86f),TX.ma*.42f)*TX.al; float tr=abs(fbm2(p.x*.0046f+3.f,p.y*.0031f+9.f,3)-.5f); alb=alb*(1-.17f*sst(.0085f,.0020f,tr)*sst(.30f,.60f,vn2(p.x*.004f,p.y*.004f+3.f))); }   /* rastros de remolinos */
    else { float gr=vn2(p.x*85.f,p.y*85.f); alb=alb*(1.f+(gr-.5f)*.34f*sst(.02f,.004f,fp)); }
    v3 amb=(skyBase(P,nrm(V(n.x*.8f,n.y*.8f,1.f)))*1.9f+V(.05f,.085f,.15f)*1.3f+skyBase(P,nrm(V(n.x,n.y,.12f)))*.75f)*(.35f+.65f*a)+V(.36f,.17f,.075f)*((1-a)*.5f+.10f); amb=amb*cp;
    // retrodispersion + translucidez del borde
    float bk=pow(max(dot3(rd,sun),0.f),6.f); col=alb*(sc*(nl*sh*(1.f+.5f*bk))+amb); 
    // destellos de cuarzo
    v3 hv=nrm(sun-rd); float gs=pow(max(dot3(n,hv),0.f),16.f); col+=sc*(sh*gs*.05f); cif(tt<60.f){ float lg=log(max(pw_*1.15f,.0011f))*1.4427f; float l0=floor(lg); float fg=lg-l0; float gl=0; for(uniform int k=0;k<2;k++){ float ce=pow(2.f,l0+k); float X=floor(p.x/ce); float Y=floor(p.y/ce); int ix=(int)X+(int)(l0+k)*131; int iy=(int)Y; float a=h2i(ix,iy); cif(a>.9972f){ float th=6.2832f*h2i(ix+7,iy),zz=h2i(ix,iy+9)*2-1; float rr=sqrt(1-zz*zz); float dx=p.x/ce-X-.5f,dy=p.y/ce-Y-.5f; float fa=dot3(hv,V(cos(th)*rr,sin(th)*rr,zz)); float br=pow(.5f+.5f*sin(fa*95.f+a*9e4f),14.f); gl+=(k==0?1-fg:fg)*br*sat(1.25f-2.f*sqrt(dx*dx+dy*dy)); } } col+=sc*(gl*sh*max(nl,.12f)*1.5f*sst(60.f,25.f,tt)); }
    // velos de arena que corren a ras de suelo
    cif(P.suelo>.5f&&tt>2.5f){ float U=p.x*EX+p.y*EY-P.time*6.5f,W=-p.x*EY+p.y*EX; W+=.9f*vn2(U*.06f,W*.10f+3.f); float f0=fbm2(U*.085f+7.f,W*.62f,4),f1=fbm2(U*.30f,W*2.1f+5.f,3); float ra=sst(.42f,.70f,vn2(p.x*.021f-P.time*.16f,p.y*.021f+P.time*.30f)); float v=sst(.44f,.74f,f0*.72f+f1*.32f)*ra; float od=v*.075f/max(-dot3(rd,ng),.055f)*sst(2.5f,9.f,tt)*sst(700.f,120.f,tt)*P.arena; float k=(1-exp(-od))*.72f; float mu_=max(dot3(rd,sun),0.f); v3 ac=V(.62f,.345f,.19f)*(sc*(.17f+.55f*mu_*mu_*mu_*mu_)*(.06f+.94f*sh)+skyBase(P,V(0,0,1))*.9f); col=mix3(col,ac,k); }
    // luz azul del portal
    if(glowAll>.001f){ v3 L=RC-p; float d2=dot3(L,L); L=L*rsqrt(d2); float at=RR*RR/(d2+RR*RR*.12f); float sp=1-.90f*sombraP(P,1,p); at*=sp; col+=alb*BL*(glowAll*2.1f*at*(max(dot3(n,L),0.f)*.8f+.12f)*(.4f+.6f*a)); 
      // reflejo rasante
      v3 h2=nrm(L-rd); col+=BL*(glowAll*.25f*at*pow(max(dot3(n,h2),0.f),24.f)); }
  }
  if(P.nRoca>0&&isRing<.5f){ int id; float h=rocaMarch(P,ro,rd,tt,id); if(h>0){ tt=h; hit=1; col=V(0,0,0); v3 p=ro+rd*h; 
      foreach_unique(i in id){ if(i>=0){ uniform v3 c={P.roca[i*8],P.roca[i*8+1],P.roca[i*8+2]}; uniform float R=P.roca[i*8+3]; uniform float cg=cos(P.roca[i*8+4]),sg=sin(P.roca[i*8+4]),iR=1.f/R,sd=P.roca[i*8+6],al=P.roca[i*8+5]; v3 o=p-c; v3 q=V((cg*o.x+sg*o.y)*iR,(-sg*o.x+cg*o.y)*iR,o.z*iR); float e=.012f+h*2*P.tanx/P.W*iR; v3 k1=V(1,-1,-1),k2=V(-1,-1,1),k3=V(-1,1,-1),k4=V(1,1,1);
        float kp=sst(.05f,.012f,e); float dt0=pica(q); v3 m=nrm(k1*(sdRoca(q+k1*e,sd,al,5)-kp*pica(q+k1*e))+k2*(sdRoca(q+k2*e,sd,al,5)-kp*pica(q+k2*e))+k3*(sdRoca(q+k3*e,sd,al,5)-kp*pica(q+k3*e))+k4*(sdRoca(q+k4*e,sd,al,5)-kp*pica(q+k4*e))); v3 n=V(cg*m.x-sg*m.y,sg*m.x+cg*m.y,m.z);
        float sh=sunShadow(P,hm,p+n*.10f,22,true)*(1-sombraP(P,0,p)); float g=hBil(hm,P.hmN,is,p.x,p.y); float b=fbm3(q*3.1f+sd,4); v3 alb=mix3(V(.155f,.085f,.060f),V(.34f,.185f,.115f),sst(.3f,.7f,b)); alb=alb*(.55f+.9f*sat(dt0*14.f+.35f)); float du=sst(.50f,.95f,n.z+.30f*(b-.5f)-dt0*4.f); alb=mix3(alb,V(.58f,.31f,.165f),max(du*.75f,sst(.10f,.0f,(p.z-g)*iR)*.9f)); float a=.45f+.55f*sst(-.1f,.6f,(p.z-g)*iR);
        v3 amb=(skyBase(P,nrm(V(n.x*.8f,n.y*.8f,abs(n.z)+.35f)))*1.9f+V(.05f,.085f,.15f)*1.2f)*(.4f+.6f*sat(n.z*.5f+.5f))+V(.36f,.17f,.075f)*(.30f*sat(.5f-.5f*n.z)); col=alb*(sc*(max(dot3(n,sun),0.f)*sh)+amb*a); 
        if(glowAll>.001f){ v3 L=RC-p; float d2=dot3(L,L); L=L*rsqrt(d2); col+=alb*BL*(glowAll*2.1f*RR*RR/(d2+RR*RR*.12f)*(max(dot3(n,L),0.f)*.9f+.06f)); } } } } }
  float mt=-1; if(P.marte>.5f&&rd.z<.30f&&(hit<.5f||(tt>2400.f&&isRing<.5f))){
    #pragma ignore warning(perf)
    float mt0=RJ.g[nudo+6]; mt=monteMarch(P,ro,rd,mt0); if(mt>0&&mt<tt){ hit=2; tt=mt; col=monteColor(P,ro,rd,mt); } }
  if(hit<.5f&&P.marte>.5f){ col=sky(P,rd); tt=TM; }
  else if(hit<.5f){ col=sky(P,rd); 
    // mesetas al fondo en 2 capas
    float az=atan2(rd.y,rd.x); float el=rd.z/hzr; v3 hc=skyBase(P,nrm(V(rd.x,rd.y,.02f)));
    float m1=mesa(az,3.7f,2.6f)*.052f-.004f, m2=mesa(az,8.1f,4.1f)*.036f-.004f; float px=2*P.tanx/P.W;
    float a1=sat((m1-el)/px+.5f),a2=sat((m2-el)/px+.5f); float st=.88f+.12f*vn2(el*420.f,az*12.f);
    col=mix3(col,(hc*.70f+V(.03f,.035f,.055f))*st,a1*.88f); col=mix3(col,(hc*.50f+V(.025f,.026f,.04f))*st,a2*.9f); tt=TM; }
  outT=hit>0?tt:1e6f;
  // --- atmosfera
  float ft=hit>0?tt:(rd.z<.02f?TM:min(TM,220.f/max(rd.z,.01f)));
  float f=fogAmt(P,ro,rd,ft); if(hit>1.5f&&hit<2.5f) f=0; if(hit<.5f) f*=sst(.12f,-.01f,rd.z)*.85f; float mu=max(dot3(rd,sun),0.f);
  v3 fc=skyBase(P,nrm(V(rd.x,rd.y,max(rd.z,0.f)*.4f+.035f)))*.92f+V(1.f,.50f,.20f)*(.35f*pow(mu,5.f)); 
  if(glowAll>.001f&&P.ringVis>.5f){ v3 L=ro+rd*min(ft,700.f)-RC; fc+=BL*(glowAll*.10f*RR*RR/(dot3(L,L)+RR*RR)); }
  col=mix3(col,fc,f);
  col=col*DT+DA*(1-f*.6f);
  // columna de humo del accidente
  if(P.smokeOn>.01f){ v3 S=V(P.smoke[0],P.smoke[1],P.smoke[2]); float tc=((S.x-ro.x)*rd.x+(S.y-ro.y)*rd.y)/(hzr*hzr); if(tc>0&&tc<tt+60.f){ v3 p=ro+rd*tc-S; float side=p.x*(-rd.y/hzr)+p.y*(rd.x/hzr); side=(p.x*rd.y-p.y*rd.x)/hzr; float z=p.z; 
      if(z>-5.f&&z<1500.f){ float zz=max(z,0.f); float drift=zz*.30f+pow(zz*.01f,2.f)*7.f; float wd=5.f+zz*.135f; drift+=wd*1.1f*(vn2(zz*.011f-P.time*.025f,4.f)-.5f); float s=(side-drift)/wd; if(abs(s)<2.f){ float ci=sqrt(max(1-min(s*s,1.f),0.f)); float v=log(wd)*8.f-P.time*.42f; v3 q=V(s*1.25f+3.f,v*1.10f,ci*1.25f+P.time*.05f); float e=.05f; float b0=bucles(q),bx=bucles(q+V(e,0,0)),bz=bucles(q+V(0,e,0)); float R=.30f+1.15f*b0; float so=.34f+.70f*sst(30.f,420.f,z); float d=sst(R+so*.5f,R-so*.5f,abs(s))*sst(-4.f,3.f,z)*exp(-zz*.0030f)*(.90f-.35f*sst(60.f,420.f,z)*(1-b0));
          v3 nn=nrm(V(s*.9f-(bx-b0)/e*.55f,.25f-(bz-b0)/e*.55f,ci+.15f)); float lx=(sun.x*rd.y-sun.y*rd.x)/hzr,ld=-(sun.x*rd.x+sun.y*rd.y)/hzr; float li=sat((nn.x*lx+nn.y*sun.z+nn.z*ld)*.75f+.28f); float mu2=max(dot3(rd,sun),0.f); float fino=sst(R-.45f,R,abs(s)); v3 al=mix3(V(.27f,.17f,.125f),V(.60f,.355f,.23f),sst(.15f,.55f,b0)*.7f+.4f*sst(60.f,420.f,z)); v3 k=al*(sc*(li*li*.62f+fino*mu2*mu2*.30f)+skyBase(P,V(0,0,1))*(1.6f*(.45f+.9f*b0))+V(.10f,.055f,.035f)); k=mix3(k,fc,fogAmt(P,ro,rd,tc)*.85f); col=mix3(col,k,sat(d*P.smokeOn)); } } } }
  if(P.dev[3]>.01f){ v3 S=V(P.dev[0],P.dev[1],hBil(hm,P.hmN,is,P.dev[0],P.dev[1])-4.f); float tc=((S.x-ro.x)*rd.x+(S.y-ro.y)*rd.y)/(hzr*hzr); if(tc>0&&tc<tt+30.f){ v3 p=ro+rd*tc-S; float z=p.z; uniform float H=P.dev[2]; if(z>0&&z<H){ float side=(p.x*rd.y-p.y*rd.x)/hzr; float sw=sin(z*.020f-P.time*.35f)*(3.f+z*.05f)+z*.10f; float w=2.6f+z*.052f+9.f*exp(-z*.12f); float x=(side-sw)/w; if(abs(x)<2.2f){ float an=asin(clamp(x,-1.f,1.f)); float n=fbm3(V(cos(an)*1.6f+P.time*1.7f,z*.045f-P.time*.9f,an*1.4f-z*.03f),5),n2=fbm3(V(x*2.f-P.time*2.6f,z*.11f-P.time*1.3f,7.f),4); float d=exp(-x*x*1.5f)*sst(.22f,.66f,n*.7f+n2*.4f)*sst(H,H*.55f,z)*sst(0.f,3.f,z+2.f); v3 k=fc*(.92f+.42f*sst(-.9f,.9f,-x)*n2)+sc*(.018f+.03f*n);  col=mix3(col,k,sat(d*P.dev[3])); } } } }
  // --- polvo volumetrico a ras de suelo + onda expansiva
  if(P.volSteps>0&&P.shock>0){ float ve=min(tt,1100.f); float T=1; v3 ac=V(0,0,0); 
    float g=pow(mu,8.f); v3 dl=sc*(.055f+.55f*g)+skyBase(P,V(0,0,1))*.9f; float pt=0;
    for(uniform int i=0;i<P.volSteps;i++){ float u=(i+jit)/P.volSteps; float s=ve*u+.5f; float ds=s-pt; pt=s; v3 p=ro+rd*s; float r=sqrt((p.x-RC.x)*(p.x-RC.x)+(p.y-RC.y)*(p.y-RC.y)); float x=(r-P.shock)*(1.f/38.f); float w=exp(-x*x*(x>0?3.2f:.35f));
      cif(w>.01f){ float h=p.z-hBil(hm,P.hmN,is,p.x,p.y); cif(h<94.f){ float hh=36.f*(.55f+.75f*fbm3(V(p.x*.022f,p.y*.022f,P.time*.8f),3)); cif(h<hh*2.f){ float n=fbm3(V(p.x*.04f,p.y*.04f,p.z*.05f-P.time*1.4f),4); float dn=w*sst(hh*1.25f,hh*.2f,h)*sst(.30f,.62f,n)*.10f; v3 lc=dl*.8f+V(.45f,.26f,.15f)*.35f+BL*(.55f*P.beam*(.4f+n));
        if(glowAll>.001f&&P.ringVis>.5f){ v3 L=p-RC; lc+=BL*(glowAll*.35f*RR*RR/(dot3(L,L)+RR*RR*.2f)); }
        float k=exp(-dn*ds); ac+=lc*(T*(1-k)); T*=k; } } } }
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
#include "orbita.isph"
static v3 orbita(const uniform Params &P,v3 ro,v3 rd){
  v3 sun=V(P.sun[0],P.sun[1],P.sun[2]); v3 vl=nrm(V(.62f,-.18f,.60f)); float bl=dot3(rd,vl)+.10f*(fbm3(rd*2.2f+5.f,4)-.47f); float via=exp(-bl*bl*20.f); float np=fbm3(rd*7.f+V(1.f,4.f,2.f),6); float os=sst(.44f,.62f,fbm3(rd*11.f+V(6.f,2.f,3.f),5))*exp(-bl*bl*90.f);
  v3 c=(astros(P,rd,64.f,0,.20f)*1.10f+astros(P,nrm(rd+V(.31f,.12f,.07f)),150.f,411,.16f)*(.32f+.50f*via)+astros(P,nrm(rd+V(.11f,.27f,.17f)),330.f,97,.26f)*(.035f+.26f*via));
  float neb=fbm3(rd*3.1f+V(2.f,0,0),5); c+=V(.020f,.014f,.030f)*sst(.42f,.75f,neb)+V(.008f,.012f,.020f)*neb+(V(.060f,.050f,.066f)*sst(.30f,.72f,np)+V(.030f,.016f,.012f))*(via*(1-.80f*os)); 
  v3 pc;float pa; if(P.marte>.5f) fobos(P,rd,V(P.planetDir[0],P.planetDir[1],P.planetDir[2]),P.planetR,pc,pa); else gigante(P,rd,1.f,pc,pa); c=c*(1-pa)+pc*pa*.85f;
  // luna desertica: esfera radio 1 en el origen
  float b=dot3(ro,rd),q=dot3(ro,ro)-1.f; float d=b*b-q; float tca=-b; v3 pm=ro+rd*max(tca,0.f); float alt=len3(pm)-1.f; v3 up=nrm(pm);
  float sd=dot3(up,sun); float mu=dot3(rd,sun); 
  float tsu=1e9f;
  if(d>0&&b<0&&P.metOn>.5f){ float t=-b-sqrt(d); tsu=t; v3 n=ro+rd*t; float nl=dot3(n,sun); v3 s=sueloImpacto(P,n,sueloMarte(P,n,rd,t));
    float vd=max(-dot3(n,rd),0.f); float at=pow(1-vd,4.2f); v3 ac=mix3(V(1.15f,.45f,.16f),V(.50f,.52f,.62f),sst(-.02f,.30f,nl)); s=mix3(s,ac*(1.35f*sst(-.14f,.17f,nl)),sat(at*.88f+.035f)); c=s; }
  else if(d>0&&b<0){ float t=-b-sqrt(d); v3 n=ro+rd*t; float nl=dot3(n,sun);
    float e=.0016f; v3 pp=n*9.f; float w=fbm3(pp*.8f,4); v3 qv=pp+V(w,w*.7f,-w)*1.8f; float h=fbm3(qv*2.2f,7); float hx=fbm3((qv+V(.03f,0,0))*2.2f,7),hy=fbm3((qv+V(0,.03f,0))*2.2f,7),hz=fbm3((qv+V(0,0,.03f))*2.2f,7);
    v3 g=V(hx-h,hy-h,hz-h)*(1.f/.03f); v3 nn=nrm(n-(g-n*dot3(g,n))*.30f); float du=.5f+.5f*sin(qv.x*40.f+fbm3(qv*6.f,3)*18.f);
    if(P.marte>.5f){ v3 cp=n*26.f; float e2=.035f; float c0=crat1(cp,5)+.42f*crat1(cp*2.7f+V(3.1f,1.f,2.f),29); v3 gc=V(crat1(cp+V(e2,0,0),5)+.42f*crat1((cp+V(e2,0,0))*2.7f+V(3.1f,1.f,2.f),29)-c0,crat1(cp+V(0,e2,0),5)+.42f*crat1((cp+V(0,e2,0))*2.7f+V(3.1f,1.f,2.f),29)-c0,crat1(cp+V(0,0,e2),5)+.42f*crat1((cp+V(0,0,e2))*2.7f+V(3.1f,1.f,2.f),29)-c0)*(1.f/e2); nn=nrm(nn-(gc-n*dot3(gc,n))*.62f); }
    v3 al=mix3(V(.46f,.25f,.13f),V(.72f,.47f,.28f),sst(.32f,.62f,h)); if(P.marte>.5f) al=V(al.x*.98f,al.y*.80f,al.z*.68f); al=mix3(al,V(.20f,.12f,.09f),sst(.55f,.72f,w)*.8f); al=al*(1.f-.13f*du*sst(.3f,.5f,h));
    float day=sst(-.03f,.12f,nl); v3 lc=mix3(V(1.f,.38f,.14f),V(1.f,.90f,.78f),sst(.0f,.28f,nl)); 
    float cl=sst(.52f,.78f,fbm3(V(n.x*7.f+w,n.y*18.f,n.z*7.f)*1.6f,6)); v3 s=al*lc*(max(dot3(nn,sun),0.f)*day*3.0f)+al*V(.010f,.014f,.022f); s=mix3(s,lc*(max(nl,0.f)*2.3f*day)+V(.004f,.005f,.008f),cl*.55f);
    float vd=max(-dot3(n,rd),0.f); float at=pow(1-vd,3.2f); v3 ac=mix3(V(1.1f,.42f,.14f),V(.42f,.55f,.80f),sst(-.02f,.30f,nl)); s=mix3(s,ac*(1.5f*sst(-.16f,.16f,nl)),sat(at*.92f+.05f)); c=s; }
  else if(b<0){ // halo atmosferico
    float a1=exp(-max(alt,0.f)*160.f),a2=exp(-max(alt,0.f)*48.f); float li=sst(-.20f,.12f,sd); v3 ac=V(1.35f,.52f,.17f)*(a1*1.7f)+V(.28f,.50f,.95f)*(a2*.42f); float fw=.30f+2.6f*pow(max(mu,0.f),10.f)+9.f*pow(max(mu,0.f),220.f); c=c*(1-sat(a1*.9f))+ac*(li*fw); 
  }
  float vis=(d>0&&b<0)?0.f:sst(-.0002f,.004f,alt); if(b>0) vis=1; 
  c+=V(1.f,.90f,.78f)*(vis*(90.f*sst(.99990f,.99996f,mu)+5.f*pow(max(mu,0.f),5000.f)+.5f*pow(max(mu,0.f),260.f)));
  if(P.metOn>.5f) meteoro(P,ro,rd,tsu,c);
  return c; }

static inline float length2(float a,float b){ return sqrt(a*a+b*b); }

// =========================== CAPITULO 2: oceano nocturno ===========================
#define TH 58.f
#define TR 31.f
static inline float troncoR(float z){ return 1.9f+6.2f*exp(-z*.30f)+1.1f*exp((z-TH)*.16f); }
static inline float sdArbol(v3 p,uniform float ph,uniform int fino){ // arbol-paraguas en escala 1
  float bx=2.4f*sin(p.z*.055f+ph)-2.4f*sin(ph),by=2.0f*sin(p.z*.047f+ph*2.f)-2.0f*sin(ph*2.f); float x=p.x-bx,y=p.y-by; float rho=sqrt(x*x+y*y); 
  float a=atan2(y,x); float tw=a+p.z*.035f; float rt=troncoR(p.z); float fl=.5f+.5f*sin(tw*7.f+ph); float r=rt*(1.f+(.13f+.30f*exp(-p.z*.22f))*(fl-.5f)*1.6f+.05f*sin(tw*17.f-p.z*.3f));
  float d1=(rho-r)*.62f; d1=max(d1,p.z-TH-1.f);
  // sombrero: casquete con borde ondulado
  float R=TR*(1.f+.055f*sin(a*5.f+ph)+.030f*sin(a*11.f+ph*3.f)); float k=rho/R; float top=TH+9.5f*sqrt(max(1.f-k*k,0.f))+.7f*sin(a*6.f+ph)*k; float bot=TH-2.2f+5.2f*(1.f-k*k)-2.6f*k*k*k*k+.7f*sin(a*6.f+ph)*k;
  float dv=max(p.z-top,bot-p.z); float da=dv*.62f,db=(rho-R)*.7f; float hm=max(2.0f-abs(da-db),0.f); float d2=max(da,db)+hm*hm*.125f;
  // estante secundario
  float zs=TH*.62f+2.f*sin(ph*5.f); float R2=9.5f*(1.f+.08f*sin(a*4.f+ph)); float k2=rho/R2; float d3=max(max(p.z-(zs+2.2f*sqrt(max(1-k2*k2,0.f))),(zs-1.2f+1.4f*(1-k2*k2))-p.z)*.6f,(rho-R2)*.7f);
  float d=min(d1,min(d2,d3)); float h=sat(.5f+.5f*(d2-d1)/3.f); d=min(d,mixf(d2,d1,h)-1.5f*h*(1-h)); 
  if(fino>0){ d-=.16f*(fbm3(V(p.x*.5f,p.y*.5f,p.z*.22f),3)-.5f)*1.4f; float bj=sst(TH-1.f,TH-6.f,p.z)*sst(13.f,9.5f,rho); float g1=1-abs(2*vn3(V(p.x*1.05f+3.f,p.y*1.05f,p.z*.13f))-1.f),g2=1-abs(2*vn3(V(p.x*2.7f,p.y*2.7f+5.f,p.z*.40f))-1.f); d+=bj*(.30f*g1*g1*g1*g1+.13f*g2*g2*g2-.05f); } return d; }
static inline v3 tono(uniform float ph){ uniform float s=.5f+.5f*sin(ph*7.3f); v3 a=V(.05f,.62f,.95f),b=V(.52f,.16f,1.0f),c=V(.06f,.90f,.58f); return s<.5f?mix3(a,b,s*1.7f):mix3(a,c,(s-.5f)*1.7f); }

static inline v3 cielo2base(const uniform Params &P,v3 rd){ float z=max(rd.z,0.f); float hz=exp(-z*4.2f),h2=exp(-z*15.f); float az=.5f+.5f*(rd.x*P.planetDir[0]+rd.y*P.planetDir[1])/max(sqrt(rd.x*rd.x+rd.y*rd.y),1e-3f);
  v3 c=mix3(V(.0050f,.0085f,.026f),V(.016f,.036f,.078f),hz); c=mix3(c,mix3(V(.034f,.034f,.098f),V(.040f,.125f,.165f),az),h2*.9f); 
  v3 mo=V(P.planetDir[0],P.planetDir[1],P.planetDir[2]); float mu=max(dot3(rd,mo),0.f); c+=V(.20f,.30f,.40f)*(.07f*pow(mu,12.f)+.30f*pow(mu,110.f)); return c; }
static inline void luna(v3 rd,v3 dir,float R,v3 sun,v3 tint,uniform float seed,uniform float px,v3 &col,float &a){
  float c=dot3(rd,dir); if(c<.8f) return; float s=sqrt(max(1-c*c,0.f))/sin(R); float cov=sat((1-s)*sin(R)/px+.5f); if(cov<=0) return; 
  v3 u=nrm(cr(dir,V(0,0,1))); v3 w=cr(u,dir); float x=dot3(rd,u)/sin(R),y=dot3(rd,w)/sin(R); float z=sqrt(max(1-x*x-y*y,0.f)); v3 n=u*x+w*y-dir*z; 
  float m=fbm3(V(x,y,z)*2.6f+seed,5); float cr1=fbm3(V(x,y,z)*7.f+seed*3.f,4); float nl=dot3(n,sun)+(cr1-.5f)*.25f; float lit=sst(-.06f,.5f,nl); v3 al=tint*(.55f+.75f*sst(.35f,.65f,m)-.25f*sst(.55f,.62f,cr1));
  v3 k=al*(lit*1.25f+.018f); col=col*(1-cov)+k*cov+V(.25f,.4f,.55f)*(pow(1-z,3.f)*lit*.35f*cov); a=max(a,cov); }
static inline v3 aurora(const uniform Params &P,v3 rd,uniform int N){ v3 s=V(0,0,0); if(rd.z<.03f||P.aurora<=0) return s; float iz=1.f/(rd.z+.16f);
  for(uniform int i=0;i<N;i++){ uniform float f=(uniform float)i/N; float h=1.f+f*.95f; float x=rd.x*iz*h,y=rd.y*iz*h; float w=fbm2(x*.55f+P.time*.010f,y*.55f+3.f,2); float q=fbm2(x*.75f+w*2.4f+P.time*.022f,y*.42f+w*1.3f-P.time*.012f,3); float r=1-abs(2.15f*q-1.f)*1.25f; r=max(r,0.f); r*=r;r*=r;r*=r; r=r*r*(.35f+.65f*r)*sst(.30f,.62f,fbm2(x*.33f+7.f,y*.33f-P.time*.006f,2))*2.1f;
    float ray=.55f+.45f*vn2(x*9.f+w*14.f+P.time*.10f,y*3.f); v3 c=mix3(V(.05f,.85f,.52f),V(.46f,.12f,.85f),sst(.05f,.62f,f)); s+=c*(r*ray*exp(-f*2.1f)); }
  return s*(P.aurora*3.0f/N*sst(.03f,.22f,rd.z)); }
// via lactea: gas, polvo y densidad de estrellas (vb)
static inline v3 lactea(v3 rd,float &vb){ v3 bn=nrm(V(-.291f,.781f,.554f)); float bd=dot3(rd,bn); bd+=(fbm3(rd*2.2f+3.f,3)-.5f)*.22f; float b=exp(-bd*bd*11.f),b1=exp(-bd*bd*60.f); float nb=fbm3(rd*5.f,5),nf=fbm3(rd*16.f+7.f,4); float pol=sst(.40f,.66f,fbm3(rd*7.5f+V(5,1,9),5))*exp(-bd*bd*120.f); vb=b*sst(.30f,.70f,nb); v3 g=V(.070f,.085f,.165f)*(b*sst(.34f,.76f,nb*.7f+nf*.3f)*1.6f)+V(.200f,.150f,.190f)*(b1*(.25f+1.1f*nf))+V(.085f,.024f,.075f)*(b*b*sst(.50f,.78f,fbm3(rd*9.f+4.f,4))); return g*((1-.72f*pol)*sst(.0f,.22f,rd.z)); }
// aurora y via lactea cambian despacio: se calculan una vez por fotograma en un mapa de azimut x elevacion
export void mapa_cielo2(const uniform Params &P,uniform float o[],uniform int y0,uniform int y1){ for(uniform int y=y0;y<y1;y++){ uniform float el=(y+.5f)/P.cnE*1.5707963f; uniform float ce=cos(el),se=sin(el); foreach(x=0 ... P.cnA){ float az=P.azc+((x+.5f)/P.cnA-.5f)*P.azr; v3 rd=V(ce*cos(az),ce*sin(az),se); float vb; v3 g=lactea(rd,vb),u=aurora(P,rd,26); int k=(y*P.cnA+x)*8; o[k]=g.x;o[k+1]=g.y;o[k+2]=g.z;o[k+3]=u.x;o[k+4]=u.y;o[k+5]=u.z;o[k+6]=vb; } } }
static inline void cieloMapa(const uniform Params &P,v3 rd,uniform bool refl,v3 &g,v3 &au,float &vb){ g=V(0,0,0); au=V(0,0,0); vb=0; if(P.cie==NULL){ if(!refl) g=lactea(rd,vb); au=aurora(P,rd,refl?14:26); return; } if(rd.z<=0) return;
  float az=atan2(rd.y,rd.x)-P.azc; az-=6.2831853f*floor(az*.15915494f+.5f); float u=(az/P.azr+.5f)*P.cnA-.5f,v=asin(min(rd.z,1.f))*.63661977f*P.cnE-.5f; u=clamp(u,0.f,P.cnA-1.002f); v=clamp(v,0.f,P.cnE-1.002f); int ix=(int)u,iy=(int)v; u-=ix; v-=iy; int k=(iy*P.cnA+ix)*8; float a=(1-u)*(1-v),b=u*(1-v),c=(1-u)*v,d=u*v; uniform int W=P.cnA*8;
  #pragma ignore warning(perf)
  au=V(P.cie[k+3],P.cie[k+4],P.cie[k+5])*a+V(P.cie[k+11],P.cie[k+12],P.cie[k+13])*b+V(P.cie[k+W+3],P.cie[k+W+4],P.cie[k+W+5])*c+V(P.cie[k+W+11],P.cie[k+W+12],P.cie[k+W+13])*d;
  if(!refl){
    #pragma ignore warning(perf)
    g=V(P.cie[k],P.cie[k+1],P.cie[k+2])*a+V(P.cie[k+8],P.cie[k+9],P.cie[k+10])*b+V(P.cie[k+W],P.cie[k+W+1],P.cie[k+W+2])*c+V(P.cie[k+W+8],P.cie[k+W+9],P.cie[k+W+10])*d;
    #pragma ignore warning(perf)
    vb=P.cie[k+6]*a+P.cie[k+14]*b+P.cie[k+W+6]*c+P.cie[k+W+14]*d; } }
static inline v3 tono2(float ph){ float s=.5f+.5f*sin(ph*7.3f); v3 a=V(.05f,.62f,.95f),b=V(.52f,.16f,1.0f),c=V(.06f,.90f,.58f); return s<.5f?mix3(a,b,s*1.7f):mix3(a,c,(s-.5f)*1.7f); }
static inline v3 cielo2(const uniform Params &P,v3 rd,uniform bool refl){ v3 c=cielo2base(P,rd); uniform float px=2*P.tanx/P.W*(refl?2.f:1.f); v3 sun=nrm(V(-.55f,-.62f,.20f));
  float vb=0; v3 au=V(0,0,0); { v3 g; cieloMapa(P,rd,refl,g,au,vb); if(!refl) c+=g; }
  v3 st=astros(P,rd,64.f,3,.60f)*.62f+astros(P,rd,130.f,8,.62f)*.30f; if(!refl) st+=astros(P,rd,250.f,5,.75f)*(.20f*(.35f+2.2f*vb)); v3 mc=V(0,0,0); float ma=0; 
  luna(rd,V(P.planetDir[0],P.planetDir[1],P.planetDir[2]),P.planetR,sun,V(.78f,.88f,1.0f),2.f,px,mc,ma); luna(rd,nrm(V(P.planetDir[0]*.75f-P.planetDir[1]*.42f,P.planetDir[1]*.75f+P.planetDir[0]*.42f,P.planetDir[2]+.16f)),P.planetR*.27f,sun,V(1.f,.55f,.34f),9.f,px,mc,ma);
  c+=st*((1-ma)*sst(.02f,.25f,rd.z)); c+=mc*.95f; c+=au*(1-ma*.8f);
  // bruma baja con vetas
  if(rd.z<.35f&&rd.z>0){ float az=atan2(rd.y,rd.x); float n=fbm2(az*3.f+P.time*.008f,rd.z*22.f,4); c=mix3(c,V(.060f,.125f,.165f),sst(.44f,.80f,n)*exp(-rd.z*13.f)*.7f); }
  // bosque lejano: capas de setas luminosas separadas por bruma
  float hr=sqrt(max(1-rd.z*rd.z,1e-6f)); float el=rd.z/hr,az2=atan2(rd.y,rd.x); v3 hz_=cielo2base(P,nrm(V(rd.x,rd.y,.03f)));
  if(el<.12f) for(uniform int L=0;L<4;L++){ uniform float H=.022f+.0075f*L,F=26.f-5.6f*L,li=.35f+.65f*L/3.f; float u=az2*F+L*5.3f; float m=H*(.12f+.42f*fbm2(u*.7f,L*3.f,3))+.0030f*fbm2(u*9.f,L*7.f,3)+.0012f*vn2(u*46.f,L*5.f); v3 br=V(0,0,0); float al=sat((m-el)/px+.5f); v3 k=V(.010f,.022f,.034f)*(1.f+.5f*sat(el/max(m,1e-3f))); 
    for(uniform int j=-1;j<=1;j++){ float cc=floor(u*1.35f)+j; int ic=(int)cc; float h=h2i(ic,31+L),h2=h2i(ic,77+L),h3=h2i(ic,113+L); if(h>.34f){ float x=(u*1.35f-cc-.22f-.56f*h2)/(1.35f*F); float top=H*(.95f+1.9f*(h-.34f)); float wd=top*(.34f+.30f*h3); float z=x/wd; float z2=z*z; v3 T=tono2(h3*9.f+L); 
        float cz=top*.86f; float cu=cz+top*.13f*sqrt(max(1-z2,0.f)),cd=cz-top*.045f+top*.050f*(1-z2)+top*.014f*sin(z*9.f+h*40.f); float ap=max(px,1e-5f); float cap=sat((cu-el)/ap+.5f)*sat((el-cd)/ap+.5f)*sat((1-abs(z))*wd/ap+.5f); float sw=top*(.030f+.055f*sst(.40f,.0f,el/top)+.03f*sst(.7f,.9f,el/top)); float st_=sat((sw-abs(x+top*.02f*sin(el/top*5.f+h*20.f)))/ap+.5f)*sat((cz-el)/ap+.5f); 
        float un=sat((cd-el)/(top*.30f)); br+=T*((el<cd?exp(-un*4.2f):0.f)*sst(1.05f,.35f,abs(z))*.050f*li); float bo=exp(-(el-cd)*(el-cd)/(max(ap*ap*1.4f,top*top*.00012f)))*sat((1.f-abs(z))*8.f); v3 kc=V(.008f,.018f,.030f)+T*(.030f*sst(.0f,1.f,(el-cd)/(top*.15f)))+V(.05f,.08f,.10f)*(exp(-(cu-el)*(cu-el)/(top*top*.0009f))*.55f); float ve=pow(.5f+.5f*sin(x/sw*7.f+el/top*3.f),6.f); v3 ks=V(.007f,.015f,.024f)+T*(.05f*ve+.10f*exp(-un*5.f)); 
        k=mix3(k,ks,st_); al=max(al,st_); k=mix3(k,kc,cap); al=max(al,cap); br+=mix3(T,V(.7f,1.f,1.f),.35f)*(bo*.34f*li); } }
    float gd=h2i((int)floor(az2*900.f),(int)floor(el*900.f)+L*91); k+=V(.05f,.42f,.48f)*(sst(.970f,.995f,gd)*.45f*li*sst(.3f,.7f,fbm2(az2*11.f,L*7.f,2))*sst(m*1.05f,m*.7f,el)); 
    c=mix3(c,k,al*(.62f+.10f*L)); c+=br; float ni=fbm2(az2*(5.f+3.f*L)+P.time*.010f*(L+1),el*60.f+L*3.f,3); c=mix3(c,hz_*1.25f+V(.004f,.016f,.020f),(.52f-.07f*L)*exp(-max(el,0.f)*(105.f-14.f*L))*(.45f+1.1f*ni)); }
  return c; }

static inline void medusa(const uniform Params &P,uniform int i,v3 ro,v3 rd,float tmax,v3 &add,float &tr){
  uniform v3 c={P.med[i*4],P.med[i*4+1],P.med[i*4+2]}; uniform float R=P.med[i*4+3]; uniform float ph=i*2.399f; uniform float pu=sin(P.time*1.15f+ph); uniform float Rx=R*(1+.075f*pu),Rz=R*.74f*(1-.11f*pu);
  v3 oc=c-ro; float b=dot3(oc,rd); v3 cl=ro+rd*max(b,0.f)-c; if(b<-R*6.f) return; float hzr=max(sqrt(rd.x*rd.x+rd.y*rd.y),1e-4f); float lat=abs(oc.x*rd.y-oc.y*rd.x)/hzr; bool cerca=lat<R*2.05f; { float te=(oc.x*rd.x+oc.y*rd.y)/(hzr*hzr); float zc=ro.z+rd.z*te-c.z; float ho=R*2.3f*abs(rd.z)/hzr; cerca=cerca&&zc<R*1.3f+ho&&zc>-R*4.9f-ho; }
  v3 T=mix3(V(.10f,.75f,1.0f),V(.70f,.22f,1.0f),.5f+.5f*sin(ph*3.1f)); uniform float px=2*P.tanx/P.W; float hz=exp(-max(b,0.f)*.0016f);
  cif(cerca){
  // campana
  v3 o=V((ro.x-c.x)/Rx,(ro.y-c.y)/Rx,(ro.z-c.z)/Rz),d=V(rd.x/Rx,rd.y/Rx,rd.z/Rz); float A=dot3(d,d),B=dot3(o,d),C=dot3(o,o)-1.f; float D=B*B-A*C; 
  if(D>0){ float sq=sqrt(D); for(uniform int k=0;k<2;k++){ float t=(-B+(k==0?-sq:sq))/A; if(t>.1f&&t<tmax){ v3 q=o+d*t; float a=atan2(q.y,q.x); float mz=-.30f+.055f*sin(a*14.f+P.time*1.3f)+.03f*sin(a*5.f-P.time); float ed=sst(mz,mz+.05f,q.z); if(ed>0){ v3 n=nrm(V(q.x/Rx,q.y/Rx,q.z/Rz)); float f=1-abs(dot3(n,rd)); float fr2=f*f*f; float lo=1.f-sat(q.z);
        float rib=pow(.5f+.5f*cos(a*16.f),9.f)*(.12f+.88f*lo)*sst(1.f,.86f,q.z); float vein=pow(1-abs(2*fbm3(q*5.f+ph,4)-1.f),9.f)*lo; float sp=sst(.30f,.18f,length2(fr(a*5.1f+q.z*3.f)-.5f,fr(q.z*7.f+a*.8f)-.5f))*sst(.70f,.25f,abs(q.z-.45f)); float w=fr(P.time*.22f+ph)*1.7f-.35f; float pl=exp(-(q.z-(1-w))*(q.z-(1-w))*90.f); float rim=sst(mz+.13f,mz+.02f,q.z);
        float I=.030f+.62f*fr2+.30f*rib+.34f*vein+.30f*sp+.40f*pl+.55f*rim; add+=mix3(T,V(.75f,.95f,1.f),sat(fr2*.7f+rim*.4f))*(I*ed*tr*hz*.62f); tr*=1.f-ed*(.10f+.35f*fr2); } } } 
    // organos: cuatro lobulos luminosos
    v3 q=cl*(1.f/R); float g=0; for(uniform int k=0;k<4;k++){ uniform float a=k*1.5708f+P.time*.12f+ph; v3 e=q-V(.27f*cos(a),.27f*sin(a),.18f); g+=exp(-dot3(e,e)*26.f); } if(b<tmax) add+=mix3(V(1.f,.45f,.75f),T,.35f)*(g*.50f*hz*(.75f+.25f*pu)); } }
  // halo
  if(b>0&&b<tmax+R){ float q=dot3(cl,cl)/(R*R); add+=T*(.050f*hz/(1.f+q*q*1.6f)); }
  // tentaculos: cortina de curvas orientada a camara
  cif(cerca){ v3 m=nrm(V(ro.x-c.x,ro.y-c.y,0)); v3 h=V(-m.y,m.x,0); float dn=dot3(rd,m); if(abs(dn)>1e-3f){ float t=dot3(c-ro,m)/dn; if(t>.1f&&t<tmax){ v3 q=ro+rd*t-c; float u=dot3(q,h)/R,s=(-q.z-.22f*Rz)/R; if(s>-.05f&&s<4.3f&&abs(u)<1.9f){ float g=0,g2=0; float wp=t*px/R; 
      for(uniform int k=0;k<20;k++){ uniform float a=k*.31416f+ph+P.time*.05f; uniform float f=k*1.7f+ph; uniform float Ln=2.1f+1.7f*(.5f+.5f*sin(f*5.f)); float uu=.90f*(Rx/R)*cos(a)*(1.f-.13f*s)+(.035f+.085f*s)*sin(s*2.1f-P.time*1.15f+f)+.030f*s*sin(s*5.3f-P.time*2.0f+f*2.f); float w0=.0065f*(1.f-.17f*s); float w=max(w0,wp*.75f); float e=(u-uu)/w; float bd=.45f+.55f*pow(.5f+.5f*sin(s*15.f-P.time*3.2f+f*3.f),4.f); g+=exp(-e*e)*(w0/w)*sst(Ln,Ln*.45f,s)*bd*(.55f+.45f*sin(a)); }
      for(uniform int k=0;k<5;k++){ uniform float f=k*2.1f+ph; float uu=.26f*sin(k*1.9f+ph+P.time*.1f)*(1.f+.15f*s)+(.05f+.10f*s)*sin(s*1.7f-P.time*.9f+f); float n=vn2(s*6.f-P.time*1.1f+f*9.f,f); float w=(.085f-.018f*s)*(.55f+.75f*n)+wp; float e=(u-uu)/w; float edge=exp(-(abs(e)-1.f)*(abs(e)-1.f)*9.f); g2+=(exp(-e*e*1.5f)*.16f+edge*.30f)*sst(2.5f,.5f,s); }
      float up=sst(-.05f,.10f,s); add+=(T*(g*.85f)+mix3(T,V(1.f,.55f,.85f),.55f)*(g2*.55f))*(up*hz*tr); } } } } }

static inline void limCil(v3 o,v3 rd,uniform float cx,uniform float cy,uniform float R,uniform float z0,uniform float z1,float &a,float &b){ float ox=o.x-cx,oy=o.y-cy; float A=max(rd.x*rd.x+rd.y*rd.y,1e-9f),B=ox*rd.x+oy*rd.y,C=ox*ox+oy*oy-R*R; float D=B*B-A*C; float q=sqrt(max(D,0.f)); a=(-B-q)/A; b=(-B+q)/A; float iz=1.f/(abs(rd.z)<1e-5f?1e-5f:rd.z); float u=(z0-o.z)*iz,v=(z1-o.z)*iz; a=max(a,min(u,v)); b=min(b,max(u,v)); if(D<=0||b<=a||b<0){ a=1e9f; b=-1e9f; } }
static inline void limArbol(v3 o,v3 rd,uniform float ph,float &t0,float &t1){ uniform float cx=2.4f*sin(TH*.055f+ph)-2.4f*sin(ph),cy=2.0f*sin(TH*.047f+ph*2.f)-2.0f*sin(ph*2.f); float a,b,c,d; limCil(o,rd,cx,cy,TR*1.085f+1.6f,TH-6.5f,TH+12.f,a,b); limCil(o,rd,0.f,0.f,16.f,-2.f,TH,c,d); t0=min(a,c); t1=max(b,d); }
#define GA 8
static inline float arbolIni(const uniform Params &P,uniform int i,v3 ro,v3 rd,uniform float cono){ uniform float s=P.trees[i*4+2],ph=P.trees[i*4+3]; v3 o=V((ro.x-P.trees[i*4])/s,(ro.y-P.trees[i*4+1])/s,ro.z/s); v3 oc=V(o.x,o.y,o.z-34.f); float dc=len3(oc); float b=dot3(oc,rd); float rr=47.5f+cono*dc; float D=b*b-dc*dc+rr*rr; if(D<=0) return 1e9f; float q=sqrt(D); float t=max(-b-q,.02f),t1=-b+q; if(t1<=0) return 1e9f; if(rd.z<0) t1=min(t1,(-1.5f-cono*dc-o.z)/rd.z); float res=1e9f;
  for(uniform int k=0;k<72;k++){ if(t>=t1) break; float d=sdArbol(o+rd*t,ph,0)-.30f; float R=cono*t; if(d<R||k==71){ res=max(t-R*1.4f-.15f,.02f)*s; break; } t+=max((d-R)*.85f,.05f); } return res; }
static uniform float * uniform rejillaA(const uniform Params &P,uniform int y0,uniform int y1,uniform Rej &R){ R.w=(P.W+GA-1)/GA; R.y0=y0/GA; R.n=P.nTrees; uniform int gh=(y1+GA-1)/GA-R.y0; uniform float * uniform G=uniform new uniform float[max(R.w*gh*R.n,1)]; R.g=G; uniform v3 ro={P.cam[0],P.cam[1],P.cam[2]}; uniform float px=2*P.tanx/P.W; 
  for(uniform int gy=0;gy<gh;gy++) for(uniform int i=0;i<R.n;i++) foreach(gx=0 ... R.w) G[(gy*R.w+gx)*R.n+i]=arbolIni(P,i,ro,rayo(P,(gx+.5f)*GA,(gy+R.y0+.5f)*GA),px*GA*.80f); return G; }
// luces cercanas sin cuerpo (aro y baliza): se suman despues de la niebla del horizonte, que esta mucho mas lejos
static v3 halos2(const uniform Params &P,v3 ro,v3 rd,float tt,uniform float px){ v3 col=V(0,0,0);
  // aro de luz (plano xz)
  if(P.gate[4]>.001f){ uniform v3 G={P.gate[0],P.gate[1],P.gate[2]}; uniform float Rg=P.gate[3]; v3 oc=ro-G; float t=-oc.y/(abs(rd.y)<1e-4f?1e-4f:rd.y); v3 q=oc+rd*t; float r=sqrt(q.x*q.x+q.z*q.z); if(t>0&&t<tt){ float a=atan2(q.z,q.x); float n=fbm3(V(cos(a)*3.f,sin(a)*3.f,P.time*1.7f),4); float e=(r-Rg*(1+.10f*(n-.5f))); float w=.030f*Rg+t*px; float fil=pow(1-abs(2*fbm3(V(cos(a+r*.4f)*4.f,sin(a+r*.4f)*4.f,r*1.2f-P.time*2.f),4)-1.f),8.f)*exp(-abs(e)*1.3f/Rg*3.f); col+=(V(.85f,1.f,1.15f)*(exp(-e*e/(w*w))*3.2f)+V(.12f,.65f,1.2f)*(.35f/(1.f+e*e*18.f/(Rg*Rg))+fil*.9f)+V(.9f,.5f,.2f)*(exp(-r*r/(Rg*Rg)*1.5f)*.30f))*P.gate[4]; } 
    float b=clamp(dot3(G-ro,rd),0.f,tt); v3 q2=ro+rd*b-G; col+=V(.10f,.45f,.85f)*(P.gate[4]*.16f*Rg*Rg/(dot3(q2,q2)+Rg*Rg)); }
  if(P.beacon[3]>.001f){ uniform v3 G={P.beacon[0],P.beacon[1],P.beacon[2]}; float b=dot3(G-ro,rd); if(b>0&&b<tt+1.5f){ v3 q=ro+rd*b-G; float d2=dot3(q,q); float w=max(.05f,b*px*1.6f); col+=V(1.f,.42f,.08f)*(P.beacon[3]*(5.f*exp(-d2/(w*w))+.10f/(1.f+d2*1.2f)+.0045f*b*b*.0004f/(d2*.02f+.02f))); } }
  return col; }
// negro: el rayo acaba en el agua, solo interesa lo que brilla por delante
static v3 escena2(const uniform Params &P,v3 ro,v3 rd,float tmax,uniform bool refl,bool negro,float &outT,const uniform Rej &RJ,float fx,float fy){
  int nudo=((int)(fy*(1.f/GA))-RJ.y0)*RJ.w+(int)(fx*(1.f/GA)); float tt=tmax; int id=-1; uniform float px=2*P.tanx/P.W*(refl?1.8f:1.f);
  for(uniform int i=0;i<P.nTrees;i++){ uniform float x=P.trees[i*4],y=P.trees[i*4+1],s=P.trees[i*4+2],ph=P.trees[i*4+3]; v3 o=V((ro.x-x)/s,(ro.y-y)/s,ro.z/s); float t,t1; limArbol(o,rd,ph,t,t1); t=max(t,.02f);
    if(!refl){
      #pragma ignore warning(perf)
      float ti=RJ.g[nudo*RJ.n+i]; if(ti>1e8f) t1=-1; t=max(t,ti/s); }
    t1=min(t1,tt/s); if(rd.z<0) t1=min(t1,(-1.5f-o.z)/rd.z);
    cif(t<t1){ for(uniform int k=0;k<(refl?42:84);k++){ if(t>=t1) break; float d=sdArbol(o+rd*t,ph,0); if(d<px*t*.6f+.004f){ tt=t*s; id=i; break; } t+=max(d,.03f+t*.0006f); } } }
  v3 col; 
  if(id<0){ col=V(0,0,0); cif(!negro) col=cielo2(P,rd,refl); }
  else { v3 p=ro+rd*tt; col=V(0,0,0); 
    foreach_unique(ii in id){ uniform float x=P.trees[ii*4],y=P.trees[ii*4+1],s=P.trees[ii*4+2],ph=P.trees[ii*4+3]; v3 q=V((p.x-x)/s,(p.y-y)/s,p.z/s); float e=.05f+tt/s*px; uniform int fi=refl?0:1; v3 k1=V(1,-1,-1),k2=V(-1,-1,1),k3=V(-1,1,-1),k4=V(1,1,1);
      v3 n=nrm(k1*sdArbol(q+k1*e,ph,fi)+k2*sdArbol(q+k2*e,ph,fi)+k3*sdArbol(q+k3*e,ph,fi)+k4*sdArbol(q+k4*e,ph,fi)); v3 T=tono(ph); float rho=sqrt(q.x*q.x+q.y*q.y),a=atan2(q.y,q.x); float nzl; { float e2=max(e,.35f); v3 m=nrm(k1*sdArbol(q+k1*e2,ph,0)+k2*sdArbol(q+k2*e2,ph,0)+k3*sdArbol(q+k3*e2,ph,0)+k4*sdArbol(q+k4*e2,ph,0)); nzl=mixf(n.z,m.z,sst(TH-9.f,TH-5.f,q.z)); }

      v3 mo=V(P.planetDir[0],P.planetDir[1],P.planetDir[2]); float nl=max(dot3(n,mo),0.f); float bark=fbm3(V(q.x*.9f,q.y*.9f,q.z*.35f),4); float dcl=sst(150.f,14.f,tt); if(dcl>0){ float b2=fbm3(V(q.x*5.f,q.y*5.f,q.z*1.6f),5); float b3=pow(1-abs(2*fbm3(V(q.x*9.f,q.y*9.f,q.z*2.2f),4)-1.f),3.f); bark=mixf(bark,b2*.75f+b3*.45f,dcl*.8f); n=nrm(n+V(vn3(q*14.f)-.5f,vn3(q*14.f+9.f)-.5f,vn3(q*14.f+17.f)-.5f)*(.55f*dcl)+V(b2-.5f,.3f*(b2-.5f),b3-.4f)*(.7f*dcl)); } v3 al=mix3(V(.020f,.030f,.045f),V(.060f,.070f,.095f),bark);
      float topc=sst(TH-1.f,TH+3.f,q.z)*sst(-.1f,.4f,nzl); float under=sst(.22f,-.42f,nzl)*sst(TH-8.f,TH-3.f,q.z); al=mix3(al,mix3(T*.10f,V(.05f,.10f,.13f),.4f),topc);
      v3 amb=cielo2base(P,nrm(V(n.x,n.y,abs(n.z)+.2f)))*2.6f; float rim=pow(1-max(-dot3(n,rd),0.f),3.f); float onT0=sst(TH-2.f,TH-9.f,q.z); float gv=1-abs(2*vn3(V(q.x*1.05f+3.f,q.y*1.05f,q.z*.13f))-1.f); float hue=1-.80f*onT0*gv*gv*gv; float lq=fbm3(q*.55f+ph,4),lq2=vn3(q*3.7f+2.f); float liq=onT0*sst(.50f,.60f,lq*.72f+lq2*.28f)*(.35f+.65f*dcl); al=mix3(al,V(.085f,.170f,.150f)*(.55f+.9f*lq2),liq*.75f); { float ra_=.5f+.5f*sin(a*46.f+sin(rho*.6f)*2.f); al=al*(1-.45f*topc*ra_*sst(TR*.15f,TR*.8f,rho)); } v3 am2=amb*(.35f+.65f*hue);
      col=al*((V(.55f,.72f,.95f)*(nl*1.5f)+am2*1.7f+T*(.9f*exp(-abs(q.z-TH+3.f)*.10f)+.20f*exp(-q.z*.22f)))*hue)+V(.16f,.26f,.36f)*(rim*.17f*hue*(.35f+1.1f*bark))+T*(rim*.05f*hue);
      // laminillas bajo el sombrero
      float gi=pow(.5f+.5f*cos(a*64.f+sin(rho*.4f)*1.5f),3.f); float wv=.55f+.45f*sin(rho*.42f-P.time*1.1f+ph); col+=T*(under*(.10f+.75f*gi)*(.35f+.9f*wv)*sst(TR*1.02f,TR*.55f,rho)*1.05f); col+=mix3(T,V(.8f,1.f,1.f),.5f)*(under*exp(-(rho-TR*.97f)*(rho-TR*.97f)*.55f)*1.0f);
      // motas y manchas del sombrero
      float sp=fbm3(V(q.x*.42f,q.y*.42f,3.f+ph),3); col+=T*(topc*sst(.60f,.72f,sp)*.42f); 
      // venas del tronco con pulsos que suben
      float tw=a+q.z*.035f; float ve=pow(.5f+.5f*sin(tw*7.f+ph-1.5708f+(vn3(V(q.x*.45f,q.y*.45f,q.z*.30f))-.5f)*.9f),46.f)*(.35f+1.3f*vn3(V(q.x*.8f,q.y*.8f,q.z*.5f)))+.50f*pow(1-abs(2*fbm3(V(cos(tw)*3.f,sin(tw)*3.f,q.z*.16f+ph),4)-1.f),13.f); ve*=mixf(1.f,.10f+1.1f*sat(bark*1.6f-.35f),dcl); float pul=.30f+.95f*pow(.5f+.5f*sin(q.z*.26f-P.time*1.7f+ph),4.f); float onT=sst(TH-2.f,TH-9.f,q.z); col+=mix3(T,V(.5f,1.f,1.f),.25f)*(ve*pul*onT*1.05f); col+=T*(exp(-q.z*2.2f)*.16f*(.6f+.4f*sin(P.time*.8f+ph)))*(.4f+1.2f*bark); { v3 g_=q*2.6f; float gx_=floor(g_.x),gy_=floor(g_.y),gz_=floor(g_.z); int c_=(int)gx_+(int)gz_*157,d_=(int)gy_; float o1=h2i(c_,d_),o2=h2i(c_+13,d_),o3=h2i(c_,d_+17),o4=h2i(c_+31,d_+5); v3 dd=V(g_.x-gx_-.3f-.4f*o1,g_.y-gy_-.3f-.4f*o2,g_.z-gz_-.3f-.4f*o3); float ra=.09f+.10f*o4; float pt=sst(ra*ra,ra*ra*.25f,dot3(dd,dd))*(o4>.35f?1.f:0.f); col+=mix3(V(.10f,.85f,.75f),V(.55f,.95f,.55f),o1)*(pt*sat(liq*1.4f+.35f*exp(-q.z*.35f))*(.55f+.45f*sin(P.time*(.7f+o2)+o3*40.f))*.32f*dcl*onT0); } } }
  // filamentos colgantes + halo de cada arbol
  for(uniform int i=0;i<P.nTrees;i++){ uniform float x=P.trees[i*4],y=P.trees[i*4+1],s=P.trees[i*4+2],ph=P.trees[i*4+3]; v3 T=tono(ph); v3 cc=V(x-ro.x,y-ro.y,(TH-3.f)*s-ro.z); float b=clamp(dot3(cc,rd),0.f,tt); v3 q=rd*b-cc; float R=TR*s; float hd=dot3(q,q)/(R*R); col+=T*(.030f*exp(-b*.0022f)/(.35f+hd*hd*2.2f)); 
    float ox=ro.x-x,oy=ro.y-y; float A=rd.x*rd.x+rd.y*rd.y,B=ox*rd.x+oy*rd.y; 
    for(uniform int L=0;L<(refl?1:2);L++){ uniform float Rf=TR*s*(L==0?.90f:.62f); float C=ox*ox+oy*oy-Rf*Rf; float D=B*B-A*C; if(D>0&&A>1e-5f){ float sq=sqrt(D); for(uniform int k=0;k<2;k++){ float t=(-B+(k==0?-sq:sq))/A; float z=(ro.z+rd.z*t)/s; cif(t>.05f&&t<tt&&z>TH-37.f&&z<TH){ float a=atan2(oy+rd.y*t,ox+rd.x*t); uniform float NF=L==0?90.f:52.f; float cz=TH-2.5f-(L==0?2.2f:0.f); float aa=a*NF/6.2831853f+.10f*sin(z*.35f+P.time*.8f+a*3.f); float ce=floor(aa); float h=h2i((int)ce,i*13+L); float len=6.f+26.f*h*h; float v=(cz-z)/len; if(v>0&&v<1){ float w0=.045f*s; float cw=6.2831853f*Rf/NF; float w=max(w0,t*px*.8f); float e=(aa-ce-.5f)*cw/w; float bd=.35f+1.6f*pow(.5f+.5f*sin(z*1.9f+P.time*1.3f+h*40.f),10.f); col+=mix3(T,V(.7f,1.f,1.f),.35f)*(exp(-e*e)*(w0/w)*(1-v)*bd*.95f*exp(-t*.002f)*(h>.25f?1.f:0.f)); } } } } } }
  // niebla
  if(id>=0){ float f=1-exp(-tt*.0019f); col=mix3(col,cielo2base(P,nrm(V(rd.x,rd.y,.05f)))*1.15f+V(.004f,.014f,.018f),f); }
  float tr=1; v3 ad=V(0,0,0); for(uniform int i=0;i<P.nMed;i++) medusa(P,i,ro,rd,tt,ad,tr); col=col*tr+ad;
  if(refl) col+=halos2(P,ro,rd,tt,px);
  outT=tt; return col; }

static inline v3 neblina(const uniform Params &P,v3 ro,v3 rd,float tt,v3 c){ uniform float h=1.5f; float z1=max(ro.z+rd.z*tt,0.f); float e0=exp(-max(ro.z,0.f)/h),e1=exp(-z1/h); float I=abs(rd.z)>1e-4f?h*abs(e0-e1)/abs(rd.z):tt*e0; I=min(I,tt); if(I<4.f) return c; float n=0; for(uniform int i=0;i<3;i++){ float s=min(tt,min(I*3.f,420.f))*(.12f+.36f*i); v3 q=ro+rd*s; n+=fbm2(q.x*.055f+P.time*.045f+i*3.f,q.y*.035f-P.time*.020f,3)*(i==1?.4f:.3f); } float od=I*.0100f*(.12f+sst(.36f,.64f,n)); float f=1-exp(-od); v3 k=cielo2base(P,nrm(V(rd.x,rd.y,.05f)))*1.7f+V(.006f,.030f,.036f); float s0=min(tt,60.f); v3 m=ro+rd*s0; for(uniform int i=0;i<P.nTrees;i++){ float dx=m.x-P.trees[i*4],dy=m.y-P.trees[i*4+1]; k+=tono(P.trees[i*4+3])*(.050f*exp(-(dx*dx+dy*dy)*.0011f)); } return mix3(c,k,f*.80f); }
// oleaje: trenes de ondas cortas en varias direcciones, con zonas en calma
static inline void olas(float x,float y,uniform float t,float fp,float &gx,float &gy){ static const uniform float Lo[7]={2.9f,1.63f,.97f,.58f,.345f,.205f,.125f}, Am[7]={.010f,.014f,.019f,.025f,.028f,.026f,.020f}, An[7]={.35f,1.25f,-.55f,.95f,2.05f,-.10f,1.60f}; float ca=sst(.36f,.66f,fbm2(x*.050f+t*.014f,y*.065f-t*.009f,3)); float w1=vn2(x*.33f+t*.05f,y*.33f),w2=vn2(x*.9f+4.f,y*.9f-t*.08f); 
  for(uniform int k=0;k<7;k++){ uniform float K=6.2832f/Lo[k]; uniform float w=sqrt(9.8f*K+.000074f*K*K*K)*.62f,cx=cos(An[k]),cy=sin(An[k]); float f=sst(Lo[k]*.70f,Lo[k]*.18f,fp); float ph=K*(x*cx+y*cy)-w*t+(w1*5.5f+w2*(3.2f+.35f*K))*(k&1?1.f:-1.f)+k*1.9f; float g=cos(ph); float gr=vn2(x*K*.085f+k*7.3f+t*.05f,y*K*.060f-k*3.1f); g=g*(1+.35f*sin(ph))*Am[k]*f*(.20f+.95f*ca)*(.22f+1.55f*gr); gx+=g*cx; gy+=g*cy; } }
static v3 oceano(const uniform Params &P,v3 ro,v3 rd,float &outT,v3 &aux,const uniform Rej &RJ,float fx,float fy){
  aux=V(0,0,0); float tw=rd.z<-1e-4f?-ro.z/rd.z:1e6f; if(tw>5000.f) tw=1e6f; float th; v3 c=escena2(P,ro,rd,min(tw,6000.f),false,tw<1e6f,th,RJ,fx,fy); 
  if(tw>=1e6f||th<tw*.9999f){ outT=(th<5999.f)?th:1e6f; return neblina(P,ro,rd,min(th,900.f),c)+halos2(P,ro,rd,th,2*P.tanx/P.W); }
  v3 delante=c;
  v3 p=ro+rd*tw; outT=tw; uniform float px=2*P.tanx/P.W; float fp=tw*px/max(-rd.z,.02f);
  float gx=0,gy=0; v3 E=V(0,0,0);
  olas(p.x,p.y,P.time,fp,gx,gy);
  // plancton: puntos que se encienden al paso de la onda
  float cx=floor(p.x*9.f),cy=floor(p.y*9.f); float hh=h2i((int)cx,(int)cy); float ddx=fr(p.x*9.f)-.2f-.6f*h2i((int)cx+7,(int)cy),ddy=fr(p.y*9.f)-.2f-.6f*h2i((int)cx,(int)cy+9); float dot=exp(-(ddx*ddx+ddy*ddy)*(90.f/(1.f+fp*fp*200.f)))/(1.f+fp*8.f)*(hh>.45f?1.f:0.f); float nz=fbm2(p.x*1.7f,p.y*1.7f+P.time*.1f,3);
  for(uniform int i=0;i<P.nRip;i++){ uniform float ag=P.rip[i*4+2],am0=P.rip[i*4+3]; if(ag<=0||am0==0) continue; uniform bool otro=am0<0; uniform float am=abs(am0); uniform v3 ka={.04f,.62f,1.0f},kb={.20f,1.f,.80f}; if(otro){ ka.x=1.35f; ka.y=.30f; ka.z=.02f; kb.x=1.5f; kb.y=.62f; kb.z=.10f; }   // fuerza negativa: pisada de otra persona, en ambar
    float x=p.x-P.rip[i*4],y=p.y-P.rip[i*4+1]; float d=sqrt(x*x+y*y); uniform float R=1.25f*ag+.10f; if(any(d<R+1.f)){ uniform float dec=exp(-ag*.75f)*am; float w=.045f+.030f*ag+fp*.5f; float e=(d-R)/w; float e2=(d-R*.62f)/(w*1.2f),e3=(d-R*.30f)/(w*1.4f); float ring=exp(-e*e)+.45f*exp(-e2*e2)+.22f*exp(-e3*e3); float br=.45f+1.1f*sst(.35f,.70f,nz); 
      float tail=(d<R?exp(-(R-d)*1.5f):0.f); E+=mix3(ka,kb,sat(nz*1.6f-.4f))*(dec*(ring*br*1.55f+tail*(.10f+2.6f*dot))); if(otro){ float x1=x/.056f,y1=(y-.062f)/.098f,x2=x/.046f,y2=(y+.100f)/.052f; float pl=x1*x1+y1*y1,ta=x2*x2+y2*y2; float hu=sat(1.35f-pl)+sat(1.35f-ta); E+=kb*(min(hu*2.2f,1.f)*2.4f*exp(-ag*.62f)*sst(0.f,.05f,ag)+.55f*exp(-(x*x+y*y)*9.f-ag*1.1f)); } float ir=1.f/max(d,.05f); float s,cs; sincos((d-R)*34.f,&s,&cs); float g=cs*exp(-e*e*.35f)*dec*.16f*sst(.06f,.01f,fp)+dec*.05f*cos((d-R)*9.f)*exp(-(d-R)*(d-R)*1.5f); gx+=g*x*ir; gy+=g*y*ir; } }
  E+=V(.05f,.55f,.80f)*(dot*.10f*sst(.45f,.7f,fbm2(p.x*.11f,p.y*.11f+P.time*.02f,3))*(.6f+.4f*sin(P.time*1.4f+hh*50.f)));
  // luz en la base de los troncos
  for(uniform int i=0;i<P.nTrees;i++){ uniform float s=P.trees[i*4+2]; float x=p.x-P.trees[i*4],y=p.y-P.trees[i*4+1]; float d=max(sqrt(x*x+y*y)-8.1f*s,0.f); E+=tono(P.trees[i*4+3])*(.16f*exp(-d*.55f)*(.55f+.45f*sin(d*2.2f-P.time*1.5f+nz*5.f))+.035f*exp(-d*.06f)); }
  v3 n=nrm(V(-gx,-gy,1)); v3 rr=rd-n*(2*dot3(rd,n)); if(rr.z<.004f){ rr.z=.004f; rr=nrm(rr); } float c0=max(-dot3(rd,n),0.f); float F=.045f+.955f*pow(1-c0,3.6f); float t2; v3 rf=escena2(P,p+V(0,0,.01f),rr,5000.f,true,false,t2,RJ,fx,fy);
  float bt=fbm2(p.x*.9f,p.y*.9f,4); float cau=pow(1-abs(2*fbm2(p.x*1.4f+P.time*.12f,p.y*1.4f-P.time*.09f,3)-1.f),6.f); v3 un=mix3(V(.0030f,.012f,.018f),V(.010f,.026f,.030f),bt)+V(.010f,.030f,.034f)*(cau*exp(-tw*.05f));
  // bajo el agua: nubes de plancton y red de raices luminosas, con paralaje de refraccion
  cif(tw<90.f){ float k_=sqrt(max(1-(1-c0*c0)*.5653f,.01f)); float ix=(rd.x+n.x*c0)*.752f/k_,iy=(rd.y+n.y*c0)*.752f/k_; float ab=sst(90.f,12.f,tw); float x1=p.x+ix*.55f,y1=p.y+iy*.55f,x2=p.x+ix*1.7f,y2=p.y+iy*1.7f; float q1=fbm2(x2*.16f+P.time*.015f,y2*.16f-P.time*.012f,3); float nu=.16f+.95f*sst(.44f,.72f,q1*.65f+fbm2(x2*.75f-P.time*.03f,y2*.75f,3)*.40f); un+=mix3(V(.004f,.085f,.115f),V(.045f,.028f,.130f),sst(.35f,.65f,vn2(x2*.09f+7.f,y2*.09f)))*(nu*ab*.95f);
    float wx=fbm2(x1*.42f+3.f,y1*.42f,3)*2.2f,wy=fbm2(x1*.42f,y1*.42f+9.f,3)*2.2f; float r1=1-abs(2*fbm2(x1*.36f+wx,y1*.36f+wy,2)-1.f),r2=1-abs(2*vn2(x1*1.15f+wx*1.6f+5.f,y1*1.15f+wy*1.6f)-1.f); float f1=fp*1.6f; float g1=pow(r1,mixf(46.f,16.f,sat(f1*4.f))),g2=pow(r2,mixf(40.f,12.f,sat(f1*6.f)))*.42f*sst(.35f,.62f,r1); float ce=0; v3 tc=V(0,0,0); for(uniform int i=0;i<P.nTrees;i++){ float dx=x1-P.trees[i*4],dy=y1-P.trees[i*4+1]; float w=exp(-sqrt(dx*dx+dy*dy)*.030f); ce+=w; tc+=tono(P.trees[i*4+3])*w; } tc=mix3(V(.05f,.75f,.85f),tc*(1.f/max(ce,.02f)),.65f); float pu=.30f+1.0f*pow(.5f+.5f*sin(wx*3.f+wy*2.f+(x1+y1)*.5f-P.time*1.5f),3.f); un+=tc*((g1+g2)*pu*sat(ce*1.2f+.38f)*ab*.62f); }
  { float cp=contactoP(P,p); E=E*(.06f+.94f*cp*cp); un=un*cp; }   // los cuerpos tapan el brillo del agua
  c=un*(1-F)+rf*F+E; float f=1-exp(-tw*.0019f); c=mix3(c,cielo2base(P,nrm(V(rd.x,rd.y,.05f)))*1.15f+V(.004f,.014f,.018f),f); 
  aux=V(F*(1-f),gx,gy); return neblina(P,ro,rd,tw,c+delante)+halos2(P,ro,rd,tw,px); }

// =========================== tunel de luz ===========================
static v3 tunel(const uniform Params &P,v3 ro,v3 rd){ // eje +y; delante el mundo nuevo, detras el desierto
  float s=rd.y; float rr=sqrt(rd.x*rd.x+rd.z*rd.z); float a=atan2(rd.z,rd.x); float dir=s>=0?1.f:-1.f; float dep=min(abs(s)/max(rr,1e-3f),60.f); uniform float T=P.time; float z=dep*dir+T*7.f; float tw=a+.10f*dep*dir+T*.35f+.35f*sin(z*.11f); float cx,sx; sincos(tw,&sx,&cx);
  float n=fbm3(V(cx*1.8f,sx*1.8f,z*.16f),5); float n2=fbm3(V(cx*6.5f+n*1.5f,sx*6.5f,z*.10f+3.f),4); float n3=fbm3(V(cx*15.f,sx*15.f,z*.07f+9.f),3); float fil=pow(sat(1-abs(2.1f*n2-1.03f)),11.f),fi2=pow(sat(1-abs(2.f*n3-.98f)),16.f);
  v3 A=mix3(V(.10f,.45f,1.25f),V(.62f,.20f,1.15f),sst(.35f,.65f,n)); v3 fr0=V(.10f,.85f,.85f),bk=V(1.25f,.52f,.16f); v3 B=mix3(mix3(A,bk,sat(.75f-P.tun*.6f)*.65f),mix3(A,fr0,sat(P.tun*1.1f)*.7f),sst(-.6f,.6f,s)); // de atras a delante sin costura
  float fd=exp(-dep*.050f); float puls=.7f+.3f*sin(z*.35f-T*2.f); v3 c=B*((.012f+.30f*sst(.42f,.80f,n))*fd*puls)+mix3(B,V(1.1f,1.2f,1.3f),.22f)*((fil*1.05f*sst(.25f,.65f,n)+fi2*.62f)*(.15f+.60f*fd));
  float band=pow(sat(.5f+.5f*sin(z*.55f)),26.f); c+=B*(band*.25f*fd);
  float an=rr/max(abs(s),1e-3f); if(dir>0){ float k=.05f+.55f*P.tun*P.tun*P.tun; c+=V(.75f,1.15f,1.20f)*(3.6f*exp(-an*an/(k*k)))+V(.10f,.60f,.70f)*(.75f/(1.f+an*an*22.f/(k+.05f))*(.35f+P.tun)); } else { float k=.20f*(1.f-.8f*P.tun)+.01f; c+=V(1.5f,.85f,.42f)*(3.2f*exp(-an*an/(k*k)))+V(1.f,.45f,.15f)*(.55f*(1-P.tun*.8f)/(1.f+an*an*20.f)); }
  return c; }

export void render_rows(const uniform Params &P,const uniform float hm[],const uniform float ao[],uniform float rgb[],uniform float depth[],uniform float auxb[],uniform int y0,uniform int y1){
  uniform int W=P.W; uniform v3 ro={P.cam[0],P.cam[1],P.cam[2]}; uniform Rej R; uniform float * uniform G=NULL; if(P.mode==0) G=rejilla(P,hm,ao,y0,y1,R); else if(P.mode==2) G=rejillaA(P,y0,y1,R);
  for(uniform int y=y0;y<y1;y++){ foreach(x=0...W){ v3 rd=rayo(P,x+.5f,y+.5f); float t=1e6f; v3 c; v3 aux=V(0,0,0); 
      if(P.mode==1) c=orbita(P,ro,rd); else if(P.mode==2) c=oceano(P,ro,rd,t,aux,R,x+.5f,y+.5f); else if(P.mode==3) c=tunel(P,ro,rd); else c=desierto(P,hm,ao,ro,rd,.3f,h3i(x,y,(int)(P.time*24.f)&255),t,R,x+.5f,y+.5f);
      c=c*P.exposure; int k=(y*W+x); if(auxb!=NULL){ auxb[k*3]=aux.x; auxb[k*3+1]=aux.y; auxb[k*3+2]=aux.z; }
      rgb[k*3]=c.x; rgb[k*3+1]=c.y; rgb[k*3+2]=c.z; depth[k]=t; } }
  if(G!=NULL) delete[] G; }
// segunda pasada: antialias solo en bordes (diferencias de profundidad o luminancia). Los pixeles elegidos se compactan para llenar los vectores
export uniform int aa_rows(const uniform Params &P,const uniform float hm[],const uniform float ao[],const uniform float src[],const uniform float depth[],uniform float rgb[],uniform int y0,uniform int y1){
  uniform int W=P.W,H=P.H; uniform v3 ro={P.cam[0],P.cam[1],P.cam[2]}; uniform int n=0; uniform int * uniform L=uniform new uniform int[(y1-y0)*W+64];
  for(uniform int y=max(y0,1);y<min(y1,H-1);y++) foreach(x=1...W-1){ int k=y*W+x;
      float d=depth[k]; float l=src[k*3+1];
      float m=max(max(abs(depth[k-1]-d),abs(depth[k+1]-d)),max(abs(depth[k-W]-d),abs(depth[k+W]-d)))/(d+1.f);
      float ml=max(max(abs(src[(k-1)*3+1]-l),abs(src[(k+1)*3+1]-l)),max(abs(src[(k-W)*3+1]-l),abs(src[(k+W)*3+1]-l)))/(l+.06f);
      if(m>.06f||ml>.45f) n+=packed_store_active(&L[n],k); }
  if(n>0){ uniform Rej R; uniform float * uniform G=NULL; if(P.mode==0) G=rejilla(P,hm,ao,y0,y1,R); else if(P.mode==2) G=rejillaA(P,y0,y1,R);
    foreach(i=0 ... n){ int k=L[i]; int y=k/W; int x=k-y*W; 
      #pragma ignore warning(perf)
      v3 s=V(src[k*3],src[k*3+1],src[k*3+2]); s=s*(1.f/(1.f+s.y));
      for(uniform int j=0;j<3;j++){ uniform float ox=(j==0)?-.33f:((j==1)?.33f:.02f), oy=(j==0)?-.18f:((j==1)?-.2f:.36f); float fx=x+.5f+ox,fy=y+.5f+oy; v3 rd=rayo(P,fx,fy);
        float t=0; v3 c,ax; if(P.mode==1) c=orbita(P,ro,rd); else if(P.mode==2) c=oceano(P,ro,rd,t,ax,R,fx,fy); else if(P.mode==3) c=tunel(P,ro,rd); else c=desierto(P,hm,ao,ro,rd,.3f,h3i(x,y,(int)(P.time*24.f)&255),t,R,fx,fy); c=c*P.exposure; s+=c*(1.f/(1.f+c.y)); }
      s=s*.25f; s=s*(1.f/max(1.f-s.y,.002f)); 
      #pragma ignore warning(perf)
      rgb[k*3]=s.x;
      #pragma ignore warning(perf)
      rgb[k*3+1]=s.y;
      #pragma ignore warning(perf)
      rgb[k*3+2]=s.z; }
    if(G!=NULL) delete[] G; }
  delete[] L; return n; }

// --- fotograma intermedio: se reproyectan los dos vecinos a la camara del instante pedido (camara: pos,fwd,rgt,upv,tanx,tany = 14 valores)
static inline v3 rayoC(const uniform float * uniform c,uniform float iW,uniform float iH,float x,float y){ float u=(x*iW*2-1)*c[12],v=(1-y*iH*2)*c[13]; return nrm(V(c[3]+c[6]*u+c[9]*v,c[4]+c[7]*u+c[10]*v,c[5]+c[8]*u+c[11]*v)); }
static inline void proyC(const uniform float * uniform c,uniform float W,uniform float H,v3 X,float &x,float &y){ v3 v=V(X.x-c[0],X.y-c[1],X.z-c[2]); float z=max(v.x*c[3]+v.y*c[4]+v.z*c[5],1e-3f); x=((v.x*c[6]+v.y*c[7]+v.z*c[8])/(z*c[12])+1)*.5f*W; y=(1-(v.x*c[9]+v.y*c[10]+v.z*c[11])/(z*c[13]))*.5f*H; }
static inline void cr4(float t,uniform float A,float w[4]){ float a=t*t; float b=a*t; w[0]=A*(b-2*a+t); w[1]=(A+2)*b-(A+3)*a+1; w[2]=-(A+2)*b+(2*A+3)*a-A*t; w[3]=A*(a-b); }
static inline v3 cubica(const uniform float I[],uniform int W,uniform int H,float x,float y,uniform float A){ x=clamp(x-.5f,0.f,W-1.001f); y=clamp(y-.5f,0.f,H-1.001f); int ix=(int)x,iy=(int)y; float wx[4],wy[4]; cr4(x-ix,A,wx); cr4(y-iy,A,wy); v3 s=V(0,0,0),lo=V(1e9f,1e9f,1e9f),hi=V(-1e9f,-1e9f,-1e9f);
  for(uniform int j=0;j<4;j++){ int yy=clamp(iy+j-1,0,H-1)*W; v3 r=V(0,0,0); for(uniform int i=0;i<4;i++){ int k=(yy+clamp(ix+i-1,0,W-1))*3;
      #pragma ignore warning(perf)
      v3 q=V(I[k],I[k+1],I[k+2]); r+=q*wx[i]; if((i==1||i==2)&&(j==1||j==2)){ lo=V(min(lo.x,q.x),min(lo.y,q.y),min(lo.z,q.z)); hi=V(max(hi.x,q.x),max(hi.y,q.y),max(hi.z,q.z)); } } s+=r*wy[j]; }
  return V(clamp(s.x,lo.x*.85f,hi.x*1.15f),clamp(s.y,lo.y*.85f,hi.y*1.15f),clamp(s.z,lo.z*.85f,hi.z*1.15f)); }
export void reproyecta(const uniform float C0[],const uniform float C1[],const uniform float CM[],uniform int W,uniform int H,const uniform float I0[],const uniform float D0[],const uniform float I1[],const uniform float D1[],uniform float O[],uniform float OD[],uniform int y0,uniform int y1,uniform float nit,const uniform float * uniform F,uniform int fx0,uniform int fy0,uniform int fw,uniform int fh,const uniform float esf[]){
  // F: medio camino del flujo a mitad de resolucion, solo en la caja (fx0,fy0,fw,fh). esf: centro y radio del anillo; radio<0 = plano del agua
  uniform float iW=1.f/W,iH=1.f/H;
  for(uniform int y=y0;y<y1;y++) foreach(x=0 ... W){ float fx=x+.5f,fy=y+.5f; v3 rd=rayoC(CM,iW,iH,fx,fy); v3 so=V(0,0,0); float sw=0,sd=0; bool mide=false; float ux=0,uy=0; if(F!=NULL){ v3 X=V(CM[0],CM[1],CM[2])+rd*D0[y*W+x]; float gx=fx*.5f-.5f-fx0,gy=fy*.5f-.5f-fy0; float r2=(X.x-esf[0])*(X.x-esf[0])+(X.y-esf[1])*(X.y-esf[1])+(X.z-esf[2])*(X.z-esf[2]); mide=(esf[3]<0?(X.z<.05f&&rd.z<0):(r2<esf[3]*esf[3]&&r2>36.f&&D0[y*W+x]<5e3f))&&gx>=0&&gy>=0&&gx<fw-1.01f&&gy<fh-1.01f; cif(mide){ int ix=(int)gx,iy=(int)gy; gx-=ix; gy-=iy; int k=(iy*fw+ix)*2;
        #pragma ignore warning(perf)
        ux=mixf(mixf(F[k],F[k+2],gx),mixf(F[k+fw*2],F[k+fw*2+2],gx),gy);
        #pragma ignore warning(perf)
        uy=mixf(mixf(F[k+1],F[k+3],gx),mixf(F[k+fw*2+1],F[k+fw*2+3],gx),gy); } }
    for(uniform int k=0;k<2;k++){ const uniform float * uniform c=k==0?C0:C1; const uniform float * uniform D=k==0?D0:D1; float d=min(D[y*W+x],2e4f); float sx,sy; proyC(c,W,H,V(CM[0],CM[1],CM[2])+rd*d,sx,sy); float ex=0,ey=0,dd=d; if(mide){ sx=fx+(k==0?-ux:ux); sy=fy+(k==0?-uy:uy); }
      cif(!mide) for(uniform int i=0;i<3;i++){ int q=clamp((int)floor(sy),0,H-1)*W+clamp((int)floor(sx),0,W-1);
        #pragma ignore warning(perf)
        dd=min(D[q],2e4f); float mx,my; proyC(CM,W,H,V(c[0],c[1],c[2])+rayoC(c,iW,iH,sx,sy)*dd,mx,my); ex=fx-mx; ey=fy-my; if(i<2){ sx+=ex; sy+=ey; } }
      float fuera=max(max(-sx,sx-W),max(-sy,sy-H)); float w=1.f/(1.f+(ex*ex+ey*ey)*9.f)*(fuera>0?1e-3f:1.f)+1e-6f; so+=cubica(k==0?I0:I1,W,H,sx,sy,nit)*w; sd+=dd*w; sw+=w; }
    float i=1.f/sw; O[(y*W+x)*3]=so.x*i; O[(y*W+x)*3+1]=so.y*i; O[(y*W+x)*3+2]=so.z*i; OD[y*W+x]=sd*i; } }

// --- acabado: aberracion cromatica, bloom, streak, vineta, tono, grano ------
static inline float smp(const uniform float a[],uniform int W,uniform int H,float x,float y,uniform int c){
  x=clamp(x,0.f,W-1.001f); y=clamp(y,0.f,H-1.001f); int ix=(int)x,iy=(int)y; x-=ix;y-=iy; int k=(iy*W+ix)*3+c;
  #pragma ignore warning(perf)
  return mixf(mixf(a[k],a[k+3],x),mixf(a[k+W*3],a[k+W*3+3],x),y); }
struct Post { int W,H,bW,bH; float bloom,streak,vig,ca,grain,sat,contrast,fade,white; int seed; float tint[3]; float lift[3]; };
export void post_rows(const uniform Post &Q,const uniform float hdr[],const uniform float bl[],const uniform float stk[],uniform unsigned int8 out[],uniform int y0,uniform int y1){
  uniform int W=Q.W,H=Q.H; uniform float cx=W*.5f,cy=H*.5f; uniform float sx=(float)Q.bW/W,sy=(float)Q.bH/H;
  for(uniform int y=y0;y<y1;y++){ foreach(x=0...W){
    float dx=x+.5f-cx,dy=y+.5f-cy; float r2=(dx*dx+dy*dy)/(cx*cx); float k=Q.ca*(dx*dx+dy*dy)/(cx*cx+cy*cy); /* aberracion normalizada a la diagonal: 1.5 px en la esquina */ int id=(y*W+x)*3; v3 c;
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
