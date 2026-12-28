"""ECO — suelo marciano horneado por codigo: rizaduras de viento con bifurcaciones (ecuacion de Swift-Hohenberg), granos,
grava angulosa y sombras propias para el sol fijo del capitulo 1. Se calcula una vez y se guarda en la cache.
  suelo.npy  4096 px /  8 m : rizaduras de 12 cm, granos y grava
  cantos.npy 4096 px / 24 m : piedras de 3 a 20 cm con su sombra y la arena arrimada
  ondas.npy  2048 px / 40 crestas : ondas grandes, sin escala fija
Formato (piramide): 2 enteros de 32 bits por texel -> A: pendiente x,y (16+16)   B: albedo, luz propia, piedra, altura (8x4)"""
import numpy as np, os, sys, cv2
from scipy import fft as sf
CACHE=os.environ.get('ECO_CACHE','/tmp/eco_cache')
N=4096; LADO=8.0; VIENTO=np.array([.35,-.937]); VIENTO/=np.linalg.norm(VIENTO)      # texeles, metros por loseta, direccion del viento en el mundo (eje u de la textura)
SMAX=2.5; LMAX=2.0; SOL=np.array([-.80,.56,.205]); SOL/=np.linalg.norm(SOL)
def ruido(rng,n,k0,k1,exp=0.): # ruido periodico con energia entre k0 y k1 ciclos por loseta
    f=sf.fftfreq(n)*n; kx,ky=np.meshgrid(f[:n//2+1],f); k=np.hypot(kx,ky); w=np.exp(-(np.log(np.maximum(k,1e-3)/np.sqrt(k0*k1))/max(np.log(k1/k0)/2,.2))**2*1.2)*np.maximum(k,1.)**(-exp); w[0,0]=0
    z=rng.standard_normal((n,n//2+1))+1j*rng.standard_normal((n,n//2+1)); r=sf.irfft2(z*w,s=(n,n),workers=4).astype(np.float32); return (r-r.mean())/r.std()
def rizaduras(rng,n,ondas,pasos=170,dt=.35,r=.34,aniso=.16,perfil=.68,curva=.9): # crestas sinuosas con uniones en Y y perfil asimetrico (0..1), mas su amplitud local
    f=sf.fftfreq(n)*n/ondas; kx,ky=np.meshgrid(f[:n//2+1],f); k2=kx*kx+ky*ky; L=r-(k2-1)**2-aniso*ky*ky; D=1/(1-dt*L); u=(rng.standard_normal((n,n))*.10).astype(np.float32); U=sf.rfft2(u,workers=3)
    for i in range(pasos): U=(U-dt*sf.rfft2(u*u*u,workers=3))*D; u=sf.irfft2(U,s=(n,n),workers=3).astype(np.float32)
    K=sf.fft2(u); fx=sf.fftfreq(n)[None]; z=sf.ifft2(np.where(fx>0,2*K,np.where(fx==0,K,0))); am=np.abs(z); am=np.clip(am/np.percentile(am,60),0,1.15); s=(np.angle(z)/(2*np.pi))%1.
    if curva: # las crestas serpentean: deformacion suave y periodica del dominio
        yy,xx=np.mgrid[0:n,0:n].astype(np.float32); la=n/ondas; dx=la*curva*(ruido(rng,n,2,5)*.75+ruido(rng,n,6,15)*.22); dy=la*curva*.5*ruido(rng,n,2,6); cx,sx=[cv2.remap(np.pad(f_(2*np.pi*s).astype(np.float32),((0,1),(0,1)),mode='wrap'),(xx+dx)%n,(yy+dy)%n,cv2.INTER_LINEAR) for f_ in(np.cos,np.sin)]; am=cv2.remap(np.pad(am.astype(np.float32),((0,1),(0,1)),mode='wrap'),(xx+dx)%n,(yy+dy)%n,cv2.INTER_LINEAR); s=(np.arctan2(sx,cx)/(2*np.pi))%1.
    p=np.where(s<perfil,.5-.5*np.cos(np.pi*(s/perfil)**1.15),(.5+.5*np.cos(np.pi*((s-perfil)/(1-perfil))**.92))); return cv2.GaussianBlur(np.pad(p,16,mode='wrap'),(0,0),n/ondas*.028)[16:-16,16:-16].astype(np.float32),am.astype(np.float32)
def amplia(a,n): # remuestreo periodico
    m=a.shape[0]; e=n//m; p=np.pad(a,4,mode='wrap'); q=cv2.resize(p,((m+8)*e,)*2,interpolation=cv2.INTER_CUBIC); return cv2.GaussianBlur(q,(0,0),e*.55)[4*e:4*e+n,4*e:4*e+n]   # sin la cuadricula del remuestreo
def sombra_sol(H,px,su,tope): # visibilidad del sol recorriendo el relieve; penumbra creciente con la distancia
    n=H.shape[0]; hz=np.hypot(*su[:2]); tg=su[2]/hz; di=np.asarray(su[:2])/hz; m=int(tope/tg/px)+4; q=np.pad(H,m,mode='wrap'); vis=np.ones_like(H); k=1.
    while k*px*tg<tope: g=cv2.warpAffine(q,np.array([[1,0,-(m+di[0]*k)],[0,1,-(m+di[1]*k)]],np.float32),(n,n),flags=cv2.INTER_LINEAR); dd=k*px; np.minimum(vis,np.clip(.5-(g-H-dd*tg)/(dd*.030+px*.2),0,1),out=vis); k=k+1 if k<8 else k*1.13
    return vis
def piedras(rng,h,n,lado,cuantas,r0,r1,pot=2.6,junta=None): # cantos angulosos: elipsoide aplanado cortado por planos al azar, medio enterrado
    px=lado/n; alt=np.full_like(h,-1e3); tin=np.zeros_like(h); u=rng.random(cuantas); R=(r0**(1-pot)+u*(r1**(1-pot)-r0**(1-pot)))**(1/(1-pot)); R=np.sort(R)[::-1]; 
    if junta is not None: pr=np.clip(junta,0,None).ravel()+1e-6; c=np.cumsum(pr); idx=np.searchsorted(c,rng.random(cuantas)*c[-1]); cy,cx=np.divmod(idx,junta.shape[0]); e=n//junta.shape[0]; cx=(cx+rng.random(cuantas))*e; cy=(cy+rng.random(cuantas))*e
    else: cx,cy=rng.random((2,cuantas))*n
    for i in range(cuantas):
        r=R[i]; q=max(int(np.ceil(r*1.5/px)),2); ix,iy=int(cx[i]),int(cy[i]); g=np.arange(-q,q+1); X,Y=np.meshgrid((g+ix+.5-cx[i])*px/r,(g+iy+.5-cy[i])*px/r); a=rng.random()*np.pi; c,s=np.cos(a),np.sin(a); U,V=(c*X+s*Y)/rng.uniform(.85,1.35),(-s*X+c*Y)/rng.uniform(.60,1.0); d=U*U+V*V; al=rng.uniform(.45,.85); z=al*np.sqrt(np.maximum(1-d,0))
        m=rng.integers(3,8) if r>px*4 else 3; z=z+(.07*np.sin(U*5.1+i)*np.cos(V*4.3+i*2)+.045*np.sin(U*11.3-V*7.9+i)*np.sin(V*13.1+U*4.7+i*3) if r>px*5 else 0)
        for _ in range(m): b=rng.random()*2*np.pi; inc=rng.uniform(.10,1.05); nn=(np.cos(b)*np.sin(inc),np.sin(b)*np.sin(inc),np.cos(inc)); z=np.minimum(z,(rng.uniform(.46,.86)-nn[0]*U-nn[1]*V)/max(nn[2],.30))
        z=np.where(d<1,z,-9)-rng.uniform(.05,.30)*al; J=np.ix_((g+iy)%n,(g+ix)%n); base=h[iy%n,ix%n]; zz=base+z*r; o=alt[J]; k=(zz>o)&(zz>h[J]); alt[J]=np.where(k,zz,o); tin[J]=np.where(k,.25+.75*rng.random(),tin[J])
    return alt,tin
def empaca(fn,H,plano,masc,alb,px,su,hmax,tope,log): # luz propia, oclusion y piramide
    n=H.shape[0]; gx=(np.roll(H,-1,1)-np.roll(H,1,1))/(2*px); gy=(np.roll(H,-1,0)-np.roll(H,1,0))/(2*px); vis=sombra_sol(H,px,su,tope); nz=1/np.sqrt(1+gx*gx+gy*gy); luz=np.maximum((su[2]-gx*su[0]-gy*su[1])*nz,0)*vis; ao=np.ones_like(H)
    for sg,wt in((3,.5),(9,.5),(24,.4)): ao-=wt*np.clip((cv2.GaussianBlur(np.pad(H,96,mode='wrap'),(0,0),sg)[96:-96,96:-96]-H)/(sg*px*.55),0,.75)
    alb=alb*(.55+.45*np.clip(ao,.25,1)); L=[tuple(q.astype(np.float32) for q in(gx,gy,alb,luz,masc,H-plano))]; log(fn.split('/')[-1],'luz')
    while L[-1][0].shape[0]>8: L.append(tuple(cv2.resize(q,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA) for q in L[-1]))
    out=[]; by=lambda v:(np.clip(v,0,1)*255+.5).astype(np.uint32); enc=lambda s:(np.clip(np.sign(s)*np.sqrt(np.abs(s)/SMAX)*.5+.5,0,1)*65535+.5).astype(np.uint32)
    for gx_,gy_,al,lu,ma,hh in L: S=np.clip(lu/np.maximum((su[2]-gx_*su[0]-gy_*su[1])/np.sqrt(1+gx_**2+gy_**2),.02),0,LMAX)/LMAX; out.append(np.stack([enc(gx_)|(enc(gy_)<<16),by(al/1.6)|(by(S)<<8)|(by(ma)<<16)|(by(hh/hmax+.25)<<24)],-1).reshape(-1))
    o=np.concatenate(out).astype(np.uint32); np.save(fn+f'.{os.getpid()}.npy',o); os.replace(fn+f'.{os.getpid()}.npy',fn); log(fn.split('/')[-1],round(o.nbytes/1e6),'MB'); return alb,luz
def ejes(): e1=VIENTO; e2=np.array([-e1[1],e1[0]]); return np.array([SOL[:2]@e1,SOL[:2]@e2,SOL[2]])
def color(H,pie,plano,px,rng): # piedra oscura con polvo en las caras altas
    gx=(np.roll(H,-1,1)-np.roll(H,1,1))/(2*px); gy=(np.roll(H,-1,0)-np.roll(H,1,0))/(2*px); nz=1/np.sqrt(1+gx*gx+gy*gy); osc=.34+.62*pie**1.3; du=np.clip((nz-.74)/.26,0,1)*.42; return np.where(pie>0,osc+(1-osc)*du,1.)
def hornea(que,fn):
    import time; t0=time.time(); log=lambda *a:print(f'{time.time()-t0:5.1f}s',*a,flush=True); su=ejes()
    if que=='suelo':
        rng=np.random.default_rng(77); px=LADO/N; m=1024; P,a=rizaduras(rng,m,64); Q,b=rizaduras(rng,m,150,pasos=160,aniso=.04); log('rizaduras'); am=np.clip(.80+.34*ruido(rng,m,1.5,6),.12,1.3)*a; w2=np.clip(ruido(rng,m,2,9)*.8-.30,0,1)*b
        h=amplia((.0072*(P-.4)*am+.0016*(Q-.4)*w2+.0035*ruido(rng,m,1.2,6)).astype(np.float32),N); cres=amplia(((P-.45)*am).astype(np.float32),N); h+=.00034*ruido(rng,N,60,240)+.000085*ruido(rng,N,300,1100); log('relieve')
        val=np.clip(.60-1.0*(P-.4)*am,.03,2)*np.clip(1+.9*ruido(rng,m,2,10),.02,4); H=h.copy(); pie=np.zeros_like(h)
        for c,r0,r1,pt,j in((60000,.0022,.0072,2.4,val),(2300,.0072,.022,2.8,val)):
            s_,t_=piedras(rng,h,N,LADO,c,r0,r1,pt,j); k=s_>H; H=np.where(k,s_,H); pie=np.where(k,t_,pie)
        log('grava'); masc=(pie>0).astype(np.float32); H+=(1-masc)*np.clip(cv2.GaussianBlur(np.pad(masc,64,mode='wrap'),(0,0),7)[64:-64,64:-64],0,.5)*.0022; g1=ruido(rng,N,420,1500); g2=ruido(rng,N,110,420); sal=rng.random((N,N)).astype(np.float32); alb=1+.075*g1+.040*g2-.13*np.clip(cres,0,1)+.09*np.clip(-cres,0,1); alb*=np.where(sal<.022,.50,np.where(sal>.993,1.42,1.))
        alb=alb*color(H,pie,h,px,rng); pl=cv2.blur(np.pad(h,64,mode='wrap'),(65,65))[64:-64,64:-64]; return H,empaca(fn,H,pl,masc,alb,px,su,.05,.034,log)
    if que=='cantos':
        rng=np.random.default_rng(91); lado=24.; px=lado/N; h=(.004*ruido(rng,N,6,40)).astype(np.float32); m=512; val=np.clip(.15+ruido(rng,m,2,8)*.8,.02,4); H=h.copy(); pie=np.zeros_like(h)
        for c,r0,r1,pt,j in((3200,.014,.034,2.5,val),(420,.034,.066,2.8,val)):
            s_,t_=piedras(rng,h,N,lado,c,r0,r1,pt,j); k=s_>H; H=np.where(k,s_,H); pie=np.where(k,t_,pie)
        log('cantos'); masc=(pie>0).astype(np.float32); d=np.pad(masc,96,mode='wrap'); dep=cv2.GaussianBlur(d,(0,0),5)[96:-96,96:-96]*.010; K=np.zeros((1,81),np.float32); K[0,:41]=np.exp(-np.arange(41)/13.)[::1]; K/=K.sum(); gr_=np.pad(((H-h)>.022).astype(np.float32),96,mode='wrap'); est=cv2.GaussianBlur(cv2.filter2D(gr_,-1,K),(0,0),3.5)[96:-96,96:-96]*.024   # arena arrimada y estela a sotavento
        H+=(1-masc)*(dep+est); alb=(1+.10*ruido(rng,N,300,1400)*masc)*color(H,pie*.72,h,px,rng); return H,empaca(fn,H,h,masc,alb,px,su,.25,.20,log)
    if que=='ondas':
        rng=np.random.default_rng(123); n=2048; m=1024; P,a=rizaduras(rng,m,40,pasos=230,aniso=.06,perfil=.64); am=np.clip(.72+.42*ruido(rng,m,1.5,6),.05,1.4)*a; px=40/n   # la cresta mide 1 unidad
        H=amplia((.046*(P-.4)*am+.010*ruido(rng,m,3,14)).astype(np.float32),n); H=cv2.GaussianBlur(np.pad(H,16,mode='wrap'),(0,0),1.2)[16:-16,16:-16]; cres=amplia(((P-.45)*am).astype(np.float32),n); alb=1-.16*np.clip(cres,0,1)+.10*np.clip(-cres,0,1)+.03*ruido(rng,n,200,800); return H,empaca(fn,H,np.zeros_like(H),np.zeros_like(H),alb,px,su,.25,.060,log)
def ve(alb,luz,f,z): v=np.clip(alb[...,None]*np.array([.15,.30,.56])*(luz[...,None]*np.array([.235,.527,1.])*11+.35),0,None); v=(np.clip(v/(1+v*.35),0,1)**(1/2.2)*255).astype(np.uint8); cv2.imwrite(f,np.hstack([cv2.resize(v,(1000,1000),interpolation=cv2.INTER_AREA),v[1000:1000+z,1000:1000+z]]),[1,92])
if __name__=='__main__': q=sys.argv[1]; H,(alb,luz)=hornea(q,f'{CACHE}/{q}2.npy'); ve(alb,luz,sys.argv[2],1000)
