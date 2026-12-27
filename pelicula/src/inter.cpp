// ECO — interpolacion temporal de renders con vectores de movimiento + profundidad (para 120 fps).
// Reproyecta A y B al instante alfa, rellena huecos y mezcla respetando oclusiones.
#include <vector>
#include <cmath>
#include <algorithm>
#include <cstring>
using std::vector; typedef float f;
static inline f cr(f a,f b,f c,f d,f t){ return b+.5f*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a))); }
static void muestra(const f*I,int W,int H,f x,f y,f*o){ int X=(int)floorf(x),Y=(int)floorf(y); f u=x-X,v=y-Y; f r[4][4]; for(int j=0;j<4;j++){ int yy=std::min(std::max(Y-1+j,0),H-1); const f*p[4]; for(int i=0;i<4;i++) p[i]=I+4*((size_t)yy*W+std::min(std::max(X-1+i,0),W-1)); for(int c=0;c<4;c++) r[j][c]=cr(p[0][c],p[1][c],p[2][c],p[3][c],u); } for(int c=0;c<4;c++) o[c]=std::max(cr(r[0][c],r[1][c],r[2][c],r[3][c],v),0.f); o[3]=std::min(o[3],1.f); }
struct Campo{ vector<f> dx,dy,z; };
static void lanza(const f*V,const f*Z,const f*A,int W,int H,Campo&C){ // V: desplazamiento (dx,dy) hasta el instante pedido
  size_t N=(size_t)W*H; C.dx.assign(N,0);C.dy.assign(N,0);C.z.assign(N,1e9f);
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){ size_t k=(size_t)y*W+x; if(A[4*k+3]<.02f) continue; f tx=x+V[2*k],ty=y+V[2*k+1]; int X=(int)floorf(tx),Y=(int)floorf(ty); for(int j=0;j<2;j++)for(int i=0;i<2;i++){ int xx=X+i,yy=Y+j; if(xx<0||yy<0||xx>=W||yy>=H) continue; size_t q=(size_t)yy*W+xx; if(Z[k]<C.z[q]*.997f){ C.z[q]=Z[k]; C.dx[q]=V[2*k]; C.dy[q]=V[2*k+1]; } } }
  for(int it=0;it<2;it++){ vector<f> z=C.z; for(int y=1;y<H-1;y++)for(int x=1;x<W-1;x++){ size_t q=(size_t)y*W+x; if(z[q]<1e8f) continue; int n=0; f sx=0,sy=0,sz=0; for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){ size_t p=q+j*W+i; if(z[p]<1e8f){ n++; sx+=C.dx[p]; sy+=C.dy[p]; sz+=z[p]; } } if(n>=4){ C.dx[q]=sx/n; C.dy[q]=sy/n; C.z[q]=sz/n; } } } }
extern "C" void interpola(const f*A,const f*VA,const f*ZA,const f*B,const f*VB,const f*ZB,int W,int H,f al,f*O){
  Campo a,b; lanza(VA,ZA,A,W,H,a); lanza(VB,ZB,B,W,H,b);
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){ size_t q=(size_t)y*W+x; bool va=a.z[q]<1e8f,vb=b.z[q]<1e8f; f*o=O+4*q; o[0]=o[1]=o[2]=o[3]=0; if(!va&&!vb) continue; f ca[4],cb[4]; if(va) muestra(A,W,H,x-a.dx[q],y-a.dy[q],ca); if(vb) muestra(B,W,H,x-b.dx[q],y-b.dy[q],cb);
    // si el punto de origen pertenece a otra superficie (estaba tapado), esa muestra no vale
    if(va&&vb){ auto ocl=[&](const f*Z,const Campo&c){ int X=(int)lroundf(x-c.dx[q]),Y=(int)lroundf(y-c.dy[q]); if(X<0||Y<0||X>=W||Y>=H) return true; return fabsf(Z[(size_t)Y*W+X]-c.z[q])>.05f*c.z[q]; }; bool oa=ocl(ZA,a),ob=ocl(ZB,b); if(oa&&!ob){ for(int c=0;c<4;c++) o[c]=cb[c]; continue; } if(ob&&!oa){ for(int c=0;c<4;c++) o[c]=ca[c]; continue; } }
    if(va&&vb){ f d=a.z[q]-b.z[q],m=.03f*std::min(a.z[q],b.z[q])+.01f; f w=al; if(d>m) w=1; else if(d<-m) w=0; for(int c=0;c<4;c++) o[c]=ca[c]*(1-w)+cb[c]*w; }
    else { const f*c0=va?ca:cb; f w=va?1-al:al; f k=std::min(1.f,w*4.f+.15f); // aparece/desaparece en el borde: se desvanece solo al final
      for(int c=0;c<4;c++) o[c]=c0[c]*k; } } }
