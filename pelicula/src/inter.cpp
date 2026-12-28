// ECO — interpolacion temporal de renders con vectores de movimiento + profundidad (para 120 fps).
// Reproyecta A y B al instante alfa, rellena huecos y mezcla respetando oclusiones.
#include <vector>
#include <cmath>
#include <algorithm>
#include <cstring>
#include <cstdlib>
#include <cstddef>
using std::vector; typedef float f;
static inline f cr(f a,f b,f c,f d,f t){ return b+.5f*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a))); }
static void muestra(const f*I,int W,int H,f x,f y,f*o){ int X=(int)floorf(x),Y=(int)floorf(y); f u=x-X,v=y-Y; f r[4][4]; for(int j=0;j<4;j++){ int yy=std::min(std::max(Y-1+j,0),H-1); const f*p[4]; for(int i=0;i<4;i++) p[i]=I+4*((size_t)yy*W+std::min(std::max(X-1+i,0),W-1)); for(int c=0;c<4;c++) r[j][c]=cr(p[0][c],p[1][c],p[2][c],p[3][c],u); } for(int c=0;c<4;c++) o[c]=std::max(cr(r[0][c],r[1][c],r[2][c],r[3][c],v),0.f); o[3]=std::min(o[3],1.f); }
struct Campo{ vector<f> dx,dy,z; };
static void lanza(const f*V,const f*Z,const f*A,int W,int H,Campo&C){ // V: desplazamiento (dx,dy) hasta el instante pedido
  size_t N=(size_t)W*H; C.dx.assign(N,0);C.dy.assign(N,0);C.z.assign(N,1e9f);
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){ size_t k=(size_t)y*W+x; if(A[4*k+3]<.02f) continue; f tx=x+V[2*k],ty=y+V[2*k+1]; int X=(int)floorf(tx),Y=(int)floorf(ty); for(int j=0;j<2;j++)for(int i=0;i<2;i++){ int xx=X+i,yy=Y+j; if(xx<0||yy<0||xx>=W||yy>=H) continue; size_t q=(size_t)yy*W+xx; if(Z[k]<C.z[q]*.997f){ C.z[q]=Z[k]; C.dx[q]=V[2*k]; C.dy[q]=V[2*k+1]; } } }
  for(int it=0;it<3;it++){ vector<f> z=C.z,dx=C.dx,dy=C.dy; for(int y=1;y<H-1;y++)for(int x=1;x<W-1;x++){ size_t q=(size_t)y*W+x; int nc=0,nl=0,nv=0; f ax=0,ay=0,az=0,bx=0,by=0,bz=0; bool va=z[q]<1e8f; for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){ if(!i&&!j) continue; size_t p=q+j*W+i; if(z[p]>1e8f){ nv++; continue; } if(!va||z[p]<z[q]*.965f){ nc++; ax+=dx[p]; ay+=dy[p]; az+=z[p]; } else if(z[p]>z[q]*1.036f){ nl++; bx+=dx[p]; by+=dy[p]; bz+=z[p]; } }
      if(nc>=5){ C.dx[q]=ax/nc; C.dy[q]=ay/nc; C.z[q]=az/nc; } else if(va&&nl>=6){ C.dx[q]=bx/nl; C.dy[q]=by/nl; C.z[q]=bz/nl; } } }
  for(int it=0;it<2;it++){ vector<f> z=C.z; for(int y=1;y<H-1;y++)for(int x=1;x<W-1;x++){ size_t q=(size_t)y*W+x; if(z[q]<1e8f) continue; int n=0; f sx=0,sy=0,sz=0; for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){ size_t p=q+j*W+i; if(z[p]<1e8f){ n++; sx+=C.dx[p]; sy+=C.dy[p]; sz+=z[p]; } } if(n>=4){ C.dx[q]=sx/n; C.dy[q]=sy/n; C.z[q]=sz/n; } } } }
// En las fronteras entre superficies, el vector y la profundidad salen promediados ("pixeles voladores").
// A cada pixel frontera se le asigna el movimiento del vecino limpio de color mas parecido.
// Tambien es frontera el pixel cuyo movimiento queda a medio camino entre el de dos superficies contiguas, aunque casi no haya salto de profundidad (una pierna que pasa a un palmo de la otra)
static bool mezclado(const f*V,const f*A,int W,int H,int x,int y){
  auto cada=[&](int r,auto fn){ for(int j=-r;j<=r;j++)for(int i=-r;i<=r;i++){ int X=x+i,Y=y+j; if(X<0||Y<0||X>=W||Y>=H) continue; size_t q=(size_t)Y*W+X; if(A[4*q+3]>=.5f) fn(V+4*q); } };
  for(int c=0;c<4;c++){ f lo=1e9f,hi=-1e9f; cada(1,[&](const f*v){ lo=std::min(lo,v[c]); hi=std::max(hi,v[c]); }); f s=hi-lo; if(s<=1.5f) continue; f p=(V[4*((size_t)y*W+x)+c]-lo)/s; if(p<=.12f||p>=.88f) continue;
    f l=lo,h=hi; cada(4,[&](const f*v){ l=std::min(l,v[c]); h=std::max(h,v[c]); }); if(s<.8f*(h-l)) continue;      // un escalon, no una rotacion
    int nl=0,nh=0; f u=.2f*(h-l); cada(4,[&](const f*v){ nl+=v[c]<l+u; nh+=v[c]>h-u; }); if(std::min(nl,nh)>=8) return true; }      // y no una pieza fina (antenas, cables)
  return false; }
extern "C" void limpia(const f*A,f*V,f*Z,int W,int H){
  size_t N=(size_t)W*H; vector<char> e(N,0); vector<f> V0(V,V+4*N),Z0(Z,Z+N);
  for(int y=1;y<H-1;y++)for(int x=1;x<W-1;x++){ size_t k=(size_t)y*W+x; if(A[4*k+3]<.5f) continue; f a=1e9f,b=0; for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){ size_t q=k+j*W+i; if(A[4*q+3]<.5f) continue; a=std::min(a,Z0[q]); b=std::max(b,Z0[q]); } if(b-a>.03f*a+.008f||mezclado(V0.data(),A,W,H,x,y)) e[k]=1; }
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){ size_t k=(size_t)y*W+x; if(!e[k]) continue; f m=1e9f; size_t g=k; for(int j=-4;j<=4;j++)for(int i=-4;i<=4;i++){ int X=x+i,Y=y+j; if(X<0||Y<0||X>=W||Y>=H) continue; size_t q=(size_t)Y*W+X; if(e[q]||A[4*q+3]<.5f) continue; f d=0; for(int c=0;c<3;c++){ f u=sqrtf(A[4*k+c])-sqrtf(A[4*q+c]); d+=u*u; } d+=.0016f*(i*i+j*j); if(d<m){ m=d; g=q; } } if(g!=k){ for(int c=0;c<4;c++) V[4*k+c]=V0[4*g+c]; Z[k]=Z0[g]; } } }
// Dentro del casco, el cristal deja pixeles sueltos con la profundidad y el movimiento del vidrio: se sustituyen por los de su entorno
extern "C" void sal(const f*A,f*V,f*Z,int W,int H,f cx,f cy,f R){
  int x0=std::max(2,(int)(cx-R)),x1=std::min(W-2,(int)(cx+R)+1),y0=std::max(2,(int)(cy-R)),y1=std::min(H-2,(int)(cy+R)+1); if(x1<=x0||y1<=y0) return;
  for(int vuelta=0;vuelta<2;vuelta++){ size_t N=(size_t)W*H; vector<f> Z0(Z,Z+N),V0(V,V+4*N); vector<char> m(N,0);
    for(int y=y0;y<y1;y++)for(int x=x0;x<x1;x++){ size_t k=(size_t)y*W+x; int n=0; f z=Z0[k]; for(int j=-2;j<=2;j++)for(int i=-2;i<=2;i++) if((i||j)&&fabsf(Z0[k+(ptrdiff_t)j*W+i]-z)<.018f*z) n++; m[k]=n<9; }
    for(int y=y0;y<y1;y++)for(int x=x0;x<x1;x++){ size_t k=(size_t)y*W+x; if(!m[k]) continue; f b=1e9f; size_t g=k; for(int j=-4;j<=4;j++)for(int i=-4;i<=4;i++){ int X=x+i,Y=y+j; if(X<0||Y<0||X>=W||Y>=H) continue; size_t q=(size_t)Y*W+X; if(m[q]) continue; f d=0; for(int c=0;c<3;c++){ f u=sqrtf(A[4*k+c])-sqrtf(A[4*q+c]); d+=u*u; } d+=.0012f*(i*i+j*j); if(d<b){ b=d; g=q; } } if(g!=k){ Z[k]=Z0[g]; for(int c=0;c<4;c++) V[4*k+c]=V0[4*g+c]; } } } }
extern "C" void interpola(const f*A,const f*VA,const f*ZA,const f*B,const f*VB,const f*ZB,int W,int H,f al,f*O,const f*FA,const f*FB){ // FA, FB: desplazamiento completo hasta la otra clave
  Campo a,b; lanza(VA,ZA,A,W,H,a); lanza(VB,ZB,B,W,H,b); size_t N=(size_t)W*H; vector<f> CA(4*N,0),CB(4*N,0),P(N,-1); // P: peso de B donde ambas claves tienen dato
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){ size_t q=(size_t)y*W+x; bool va=a.z[q]<1e8f,vb=b.z[q]<1e8f; f*o=O+4*q; o[0]=o[1]=o[2]=o[3]=0; if(!va&&!vb) continue; f*ca=&CA[4*q],*cb=&CB[4*q]; if(va) muestra(A,W,H,x-a.dx[q],y-a.dy[q],ca); if(vb) muestra(B,W,H,x-b.dx[q],y-b.dy[q],cb);
    if(va&&vb){ // si el punto de origen pertenece a otra superficie (estaba tapado), esa muestra no vale
      auto ocl=[&](const f*Z,const Campo&c){ int X=(int)lroundf(x-c.dx[q]),Y=(int)lroundf(y-c.dy[q]); if(X<0||Y<0||X>=W||Y>=H) return true; f z=c.z[q],m=1e9f; for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){ int U=std::min(std::max(X+i,0),W-1),V=std::min(std::max(Y+j,0),H-1); m=std::min(m,fabsf(Z[(size_t)V*W+U]-z)); } return m>.045f*z; };
      bool oa=ocl(ZA,a),ob=ocl(ZB,b); if(oa!=ob){ P[q]=oa?1.f:0.f; continue; }
      // junto al borde de algo mas cercano el color viene mezclado: si la otra clave lo tiene limpio, se usa esa (si no, queda una linea fantasma)
      auto sucio=[&](const f*Z,const Campo&c){ int X=(int)lroundf(x-c.dx[q]),Y=(int)lroundf(y-c.dy[q]); f z=c.z[q]*(ca[3]>.9f&&cb[3]>.9f?.988f:.968f)-.004f; for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){ int U=std::min(std::max(X+i,0),W-1),V=std::min(std::max(Y+j,0),H-1); if(Z[(size_t)V*W+U]<z) return true; } return false; };
      f d=a.z[q]-b.z[q],m=.03f*std::min(a.z[q],b.z[q])+.01f; P[q]=d>m?1.f:d<-m?0.f:al; if(fabsf(d)<=m&&al>.02f&&al<.98f){ bool sa=sucio(ZA,a),sb=sucio(ZB,b); if(sa!=sb) P[q]=sa?1.f:0.f; } }
    else { // solo visible en una clave: en la otra tenia que estar tapado. Si alli hay vacio, es un pixel espurio
      const f*M=va?B:A,*D=va?FA:FB; const Campo&c=va?a:b; int U=(int)lroundf(x-c.dx[q]),R=(int)lroundf(y-c.dy[q]);
      if(D&&U>=0&&R>=0&&U<W&&R<H){ size_t k=2*((size_t)R*W+U); int X=(int)lroundf(U+D[k]),Y=(int)lroundf(R+D[k+1]),r=3; f e=va?(1-al)/std::max(al,.02f):al/std::max(1-al,.02f); // posicion del punto en la otra clave
        if(e<=1){ X=(int)lroundf(x+c.dx[q]*e); Y=(int)lroundf(y+c.dy[q]*e); r=2+(int)(.10f*e*hypotf(c.dx[q],c.dy[q])); r=std::min(r,8); }
        if(X>=r&&Y>=r&&X<W-r&&Y<H-r){ f m=0; for(int j=-r;j<=r;j++)for(int i=-r;i<=r;i++) m=std::max(m,M[4*((size_t)(Y+j)*W+X+i)+3]); if(m<.15f) continue; } }
      const f*c0=va?ca:cb; for(int c=0;c<4;c++) o[c]=c0[c]; } }
  // la eleccion entre una clave y otra cambia de forma gradual (5x5): sin bordes dentados
  static const f G[3]={.40f,.24f,.06f};
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){ size_t q=(size_t)y*W+x; if(P[q]<0) continue; f s=0,t=0; for(int j=-2;j<=2;j++)for(int i=-2;i<=2;i++){ int X=x+i,Y=y+j; if(X<0||Y<0||X>=W||Y>=H) continue; f p=P[(size_t)Y*W+X]; if(p<0) continue; f g=G[abs(i)]*G[abs(j)]; s+=g*p; t+=g; } f w=s/t; for(int c=0;c<4;c++) O[4*q+c]=CA[4*q+c]*(1-w)+CB[4*q+c]*w; }
  // huecos interiores sin dato en A ni en B (franjas recien destapadas): se rellenan con sus vecinos
  for(int it=0;it<4;it++){ vector<f> P(O,O+(size_t)W*H*4); for(int y=1;y<H-1;y++)for(int x=1;x<W-1;x++){ size_t q=(size_t)y*W+x; if(P[4*q+3]>.6f) continue; int n=0; f c[4]={0,0,0,0}; for(int v=-1;v<=1;v++)for(int u=-1;u<=1;u++){ size_t p=q+v*W+u; if(P[4*p+3]>.85f){ n++; for(int k=0;k<4;k++) c[k]+=P[4*p+k]; } } if(n>=5) for(int k=0;k<4;k++) O[4*q+k]=c[k]/n; } }
}
