// Rasteriza la malla de los personajes vista desde una luz (proyeccion ortografica) para sus sombras.
#include <vector>
#include <cmath>
#include <algorithm>
typedef float f;
// V: vertices ya posados (n,3); T: triangulos (m,3); base U,V,S con centro C y semilado H. D: (N,N) profundidad hacia la luz (-1e9 = vacio)
extern "C" void rasteriza(const f*V,int n,const int*T,int m,const f*U,const f*W,const f*S,const f*C,f H,int N,f*D,f zmin,f zmax){
  std::vector<f> q((size_t)n*3); f e=N/(2*H);
  for(int i=0;i<n;i++){ f x=V[3*i]-C[0],y=V[3*i+1]-C[1],z=V[3*i+2]-C[2]; q[3*i]=(x*U[0]+y*U[1]+z*U[2]+H)*e; q[3*i+1]=(x*W[0]+y*W[1]+z*W[2]+H)*e; q[3*i+2]=x*S[0]+y*S[1]+z*S[2]; }
  std::fill(D,D+(size_t)N*N,-1e9f);
  for(int k=0;k<m;k++){ const int*t=T+3*k; f h=(V[3*t[0]+2]+V[3*t[1]+2]+V[3*t[2]+2])/3; if(h<zmin||h>zmax) continue;
    const f*a=&q[3*t[0]],*b=&q[3*t[1]],*c=&q[3*t[2]]; int x0=std::max(0,(int)floorf(std::min({a[0],b[0],c[0]})-.5f)),x1=std::min(N-1,(int)ceilf(std::max({a[0],b[0],c[0]})-.5f)),y0=std::max(0,(int)floorf(std::min({a[1],b[1],c[1]})-.5f)),y1=std::min(N-1,(int)ceilf(std::max({a[1],b[1],c[1]})-.5f));
    f ar=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]); if(fabsf(ar)<1e-9f) continue; f ia=1/ar;
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){ f X=x+.5f,Y=y+.5f; f w1=((X-a[0])*(c[1]-a[1])-(Y-a[1])*(c[0]-a[0]))*ia,w2=((b[0]-a[0])*(Y-a[1])-(b[1]-a[1])*(X-a[0]))*ia; if(w1<-.001f||w2<-.001f||w1+w2>1.001f) continue; f z=a[2]+(b[2]-a[2])*w1+(c[2]-a[2])*w2; f&d=D[(size_t)y*N+x]; if(z>d) d=z; } } }
