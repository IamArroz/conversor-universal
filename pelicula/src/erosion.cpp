// ECO — erosion hidraulica por gotas sobre un mapa de alturas (alturas en unidades de celda). Determinista: losetas en 4 colores.
#include <vector>
#include <thread>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <algorithm>
struct Rng{ uint64_t s; float f(){ s^=s<<13; s^=s>>7; s^=s<<17; return (s>>40)*(1.f/16777216.f);} };
extern "C" void erosiona(float*h,const float*dur,int n,float porCelda,int pasos,int radio,float ero,float dep,float cap,float inercia,float evap,int semilla,int hilos){
  const int L=256; int m=n/L; std::vector<int> ox,oy; std::vector<float> ow; float sw=0;
  for(int y=-radio;y<=radio;y++)for(int x=-radio;x<=radio;x++){ float d=std::sqrt(float(x*x+y*y)); float w=std::max(0.f,radio+.5f-d); if(w>0){ ox.push_back(x); oy.push_back(y); ow.push_back(w); sw+=w; } } for(auto&w:ow) w/=sw; int nb=ow.size(); int vueltas=4;
  for(int v=0;v<vueltas;v++) for(int c=0;c<4;c++){ std::vector<int> T; for(int j=0;j<m;j++)for(int i=0;i<m;i++) if(((i&1)|((j&1)<<1))==c) T.push_back(j*m+i); std::atomic<int> k(0);
    auto fn=[&]{ for(;;){ int q=k++; if(q>=(int)T.size()) return; int tj=T[q]/m,ti=T[q]%m; Rng r{(uint64_t)(semilla+1)*0x9E3779B97F4A7C15ull^((uint64_t)T[q]*0xD1B54A32D192ED03ull)^((uint64_t)(v*7+c+1)<<32)}; for(int z=0;z<8;z++) r.f(); int gotas=(int)(porCelda*L*L/vueltas);
      for(int g=0;g<gotas;g++){ float x=(ti+r.f())*L,y=(tj+r.f())*L,dx=0,dy=0,vel=1,agua=1,sed=0; float x0=x,y0=y;
        for(int p=0;p<pasos;p++){ int ix=(int)x,iy=(int)y; if(ix<radio+1||iy<radio+1||ix>=n-radio-2||iy>=n-radio-2) break; if(std::fabs(x-x0)>L*.5f-radio-3||std::fabs(y-y0)>L*.5f-radio-3) break; float u=x-ix,w=y-iy; float*a=h+(size_t)iy*n+ix; float h00=a[0],h10=a[1],h01=a[n],h11=a[n+1];
          float gx=(h10-h00)*(1-w)+(h11-h01)*w,gy=(h01-h00)*(1-u)+(h11-h10)*u; float ho=h00*(1-u)*(1-w)+h10*u*(1-w)+h01*(1-u)*w+h11*u*w; dx=dx*inercia-gx*(1-inercia); dy=dy*inercia-gy*(1-inercia); float l=std::sqrt(dx*dx+dy*dy); if(l<1e-6f) break; dx/=l; dy/=l; float nx=x+dx,ny=y+dy; int jx=(int)nx,jy=(int)ny; if(jx<1||jy<1||jx>=n-2||jy>=n-2) break;
          float uu=nx-jx,ww=ny-jy; float*b=h+(size_t)jy*n+jx; float hn=b[0]*(1-uu)*(1-ww)+b[1]*uu*(1-ww)+b[n]*(1-uu)*ww+b[n+1]*uu*ww; float dh=hn-ho; float C=std::max(-dh*vel*agua*cap,.01f);
          if(sed>C||dh>0){ float q_=dh>0?std::min(dh,sed):(sed-C)*dep; sed-=q_; a[0]+=q_*(1-u)*(1-w); a[1]+=q_*u*(1-w); a[n]+=q_*(1-u)*w; a[n+1]+=q_*u*w; }
          else { float q_=std::min((C-sed)*ero,-dh); if(dur) q_*=dur[(size_t)iy*n+ix]; for(int o=0;o<nb;o++) h[(size_t)(iy+oy[o])*n+ix+ox[o]]-=q_*ow[o]; sed+=q_; }
          vel=std::sqrt(std::max(vel*vel-dh*1.6f,.01f)); if(vel>3.2f) vel=3.2f; agua*=1-evap; x=nx; y=ny; if(agua<.05f) break; } } } };
    std::vector<std::thread> H; for(int i=0;i<hilos;i++) H.emplace_back(fn); for(auto&t:H) t.join(); } }
// desprendimientos: el material suelto rueda hasta el angulo de reposo (tan = rep)
extern "C" void talud(float*h,int n,int vueltas,float rep,float k,int hilos){ std::vector<float> d((size_t)n*n);
  for(int v=0;v<vueltas;v++){ auto fila=[&](int y0,int y1){ static const int DX[8]={1,-1,0,0,1,1,-1,-1},DY[8]={0,0,1,-1,1,-1,1,-1}; for(int y=std::max(y0,1);y<std::min(y1,n-1);y++) for(int x=1;x<n-1;x++){ size_t i=(size_t)y*n+x; float s=0; for(int q=0;q<8;q++){ float L=q<4?1.f:1.41421f; float f=h[i+(ptrdiff_t)DY[q]*n+DX[q]]-h[i]; float m=std::fabs(f)-rep*L; if(m>0) s+=(f>0?m:-m)*(q<4?1.f:.7f); } d[i]=s*k*.125f; } }; std::vector<std::thread> H; for(int i=0;i<hilos;i++) H.emplace_back(fila,n*i/hilos,n*(i+1)/hilos); for(auto&t:H) t.join(); H.clear(); auto suma=[&](int y0,int y1){ for(int y=std::max(y0,1);y<std::min(y1,n-1);y++) for(int x=1;x<n-1;x++) h[(size_t)y*n+x]+=d[(size_t)y*n+x]; }; for(int i=0;i<hilos;i++) H.emplace_back(suma,n*i/hilos,n*(i+1)/hilos); for(auto&t:H) t.join(); } }
// relieve por levantamiento + incision de rios (potencia de corriente, solucion implicita). fijo=1: nivel de base
#include <queue>
extern "C" void rios(float*h,const float*U,const float*K,const uint8_t*fijo,int n,float dx,int pasos,float dt,float m,float difu,float smax){
  size_t N=(size_t)n*n; std::vector<float> f(N),A(N); std::vector<int> orden(N),rec(N); std::vector<uint8_t> v(N); static const int DX[8]={1,-1,0,0,1,1,-1,-1},DY[8]={0,0,1,-1,1,-1,1,-1}; typedef std::pair<float,int> Q; 
  for(int p=0;p<pasos;p++){ std::fill(v.begin(),v.end(),0); std::priority_queue<Q,std::vector<Q>,std::greater<Q>> c; for(size_t i=0;i<N;i++) if(fijo[i]){ f[i]=h[i]; rec[i]=(int)i; v[i]=1; c.push(Q(f[i],(int)i)); } size_t k=0;
    while(!c.empty()){ Q q=c.top(); c.pop(); int i=q.second; orden[k++]=i; int x=i%n,y=i/n; if(!fijo[i]){ float mejor=0; int r=rec[i]; for(int o=0;o<8;o++){ int X=x+DX[o],Y=y+DY[o]; if(X<0||Y<0||X>=n||Y>=n) continue; int j=Y*n+X; if(v[j]!=2) continue; float s=(f[i]-f[j])/(o<4?1.f:1.41421f); if(s>mejor){ mejor=s; r=j; } } rec[i]=r; } v[i]=2;
      for(int o=0;o<8;o++){ int X=x+DX[o],Y=y+DY[o]; if(X<0||Y<0||X>=n||Y>=n) continue; int j=Y*n+X; if(v[j]) continue; v[j]=1; f[j]=std::max(h[j],f[i]+1e-3f); rec[j]=i; c.push(Q(f[j],j)); } }
    std::fill(A.begin(),A.end(),dx*dx); for(size_t q=k;q-->0;){ int i=orden[q]; if(rec[i]!=i) A[rec[i]]+=A[i]; }
    for(size_t q=0;q<k;q++){ int i=orden[q]; if(fijo[i]) continue; int r=rec[i]; float L=dx*((i%n!=r%n&&i/n!=r/n)?1.41421f:1.f); float F=K[i]*dt*std::pow(A[i],m)/L; h[i]=(h[i]+dt*U[i]+F*h[r])/(1+F); if(h[i]>h[r]+smax*L) h[i]=h[r]+smax*L; }
    if(difu>0){ for(int y=1;y<n-1;y++) for(int x=1;x<n-1;x++){ size_t i=(size_t)y*n+x; f[i]=fijo[i]?0.f:difu*(h[i-1]+h[i+1]+h[i-n]+h[i+n]-4*h[i]); } for(int y=1;y<n-1;y++) for(int x=1;x<n-1;x++) h[(size_t)y*n+x]+=f[(size_t)y*n+x]; } } }
