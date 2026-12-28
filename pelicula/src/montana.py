"""ECO — montanas de Marte: levantamiento e incision de rios + mesas y estratos de dureza variable + carcavas por gotas + derrubios.
  montanas2.npy : alturas 6144 x 6144 (32 km de lado)
  montluz2.npy  : 2 enteros por celda -> A: pendiente x,y (16+16)   B: sol directo, cielo visible, sedimento, libre (8x4)"""
import numpy as np, os, sys, time, cv2, ctypes as C
from concurrent.futures import ThreadPoolExecutor
AQ=os.path.dirname(os.path.abspath(__file__)); CACHE=os.environ.get('ECO_CACHE','/tmp/eco_cache'); NM=6144; LADO=32000.; SMAX=6.; SOL=np.array([-.80,.56,.205]); SOL/=np.linalg.norm(SOL)
fp=C.POINTER(C.c_float); P=lambda a:a.ctypes.data_as(fp)
def capas(rng,z0,z1,cima=None): # estratos: grosores y durezas al azar -> perfil monotono z -> z'. cima: techo de roca dura (mesas)
    z=[z0]; d=[]
    while z[-1]<z1: g=float(np.exp(rng.uniform(np.log(14),np.log(110)))); z.append(z[-1]+g); d.append(rng.choice([.30,.55,1.,1.9,3.2],p=[.26,.22,.18,.20,.14]))
    zz=np.arange(z0,z1,2.); k=np.clip(np.searchsorted(z,zz,side='right')-1,0,len(d)-1); s=np.array(d)[k].astype(np.float32); D=s.copy()
    if cima: s=np.where((zz>cima-150)&(zz<cima),4.2,np.where((zz>cima-420)&(zz<=cima-150),.42,s)); D=np.where((zz>cima-150)&(zz<cima),3.4,D)
    s=cv2.GaussianBlur(s[None],(0,0),1.6)[0]; m=cv2.GaussianBlur(np.pad(s,300,mode='reflect')[None],(0,0),95)[0][300:-300]; s=s/m
    if cima: s=np.where(zz>cima,.20+.25*np.clip((zz-cima)/700,0,1),s)
    T=np.cumsum(s)*2.; T=T-T[0]+z0; T-=(np.interp(200.,zz,T)-200.); return zz,T,D
def suave(rng,n,q): return cv2.resize(rng.standard_normal((q+3,q+3)).astype(np.float32),(n,n),interpolation=cv2.INTER_CUBIC)
CIELO=[(-180,7),(-150,8),(-128,7.0),(-120,9.5),(-112,4.6),(-104,6.6),(-98,9.0),(-60,9),(-20,9),(30,9.5),(58,9.5),(66,11.5),(73,13.0),(79,15.5),(84,14.0),(89,10.5),(94,8.2),(98,9.8),(104,7.2),(110,6.0),(116,7.8),(122,6.6),(128,8.6),(134,6.6),(139,4.4),(146,3.4),(152,7.4),(158,9.0),(170,8),(180,7)]   # perfil del horizonte (azimut, elevacion en grados) que piden los encuadres
def sube(a,n): return np.maximum(cv2.resize(a,(n,n),interpolation=cv2.INTER_CUBIC),-1e4)
def hornea(fa,fl,vista=None):
    import mundo; lib=mundo.lib; er=C.CDLL(AQ+'/liberosion.so'); er.erosiona.argtypes=[fp,fp,C.c_int,C.c_float,C.c_int,C.c_int]+[C.c_float]*5+[C.c_int]*2; er.talud.argtypes=[fp,C.c_int,C.c_int,C.c_float,C.c_float,C.c_int]; er.rios.argtypes=[fp,fp,fp,C.POINTER(C.c_uint8),C.c_int,C.c_float,C.c_int]+[C.c_float]*4; lib.hornea_base.argtypes=[fp]+[C.c_int]*4
    t0=time.time(); log=lambda *a:print(f'{time.time()-t0:5.1f}s',*a,flush=True); rng=np.random.default_rng(4); ex=ThreadPoolExecutor(4)
    def base(n,oc): o=np.empty((n,n),np.float32); list(ex.map(lambda y:lib.hornea_base(P(o),n,y,min(y+32,n),oc),range(0,n,32))); return o
    def gotas(h,cel,por,pasos,radio,ero,dep,cap,sem,dur=None): h/=cel; er.erosiona(P(h),P(dur) if dur is not None else None,h.shape[0],por,pasos,radio,ero,dep,cap,.12,.018,sem,4); h*=cel; return h
    n=768; ce0=LADO/n; g=((np.arange(n,dtype=np.float32)+.5)/n*2-1)*LADO/2; X,Y=np.meshgrid(g,g); R=np.hypot(X,Y); az=np.degrees(np.arctan2(Y,X)); rb=3500+420*suave(rng,n,9)+260*suave(rng,n,22); borde=np.maximum(np.abs(X),np.abs(Y))>LADO/2-900
    fijo=((R<rb)|borde).astype(np.uint8); U=np.clip(.52+.52*suave(rng,n,8)+.42*suave(rng,n,17),.06,2.0)*np.clip((R-rb)/1500,.25,1); K=np.exp(.45*suave(rng,n,10)); h=(rng.random((n,n))*6).astype(np.float32); h[fijo>0]=0; U=np.ascontiguousarray(U.astype(np.float32)); K=np.ascontiguousarray(K.astype(np.float32)*2.2e-3)
    er.rios(P(h),P(U),P(K),fijo.ctypes.data_as(C.POINTER(C.c_uint8)),n,ce0,46,34.,.5,.035,1.15); log('rios',float(h.max()))
    # perfil del horizonte: factor suave por azimut
    e=np.degrees(np.arctan2(h,np.maximum(R,1))); ia=((az+180)/2).astype(int)%180; pe=np.array([np.percentile(e[(ia==k)&(R>3600)],99.4) for k in range(180)]); ca=np.arange(180)*2-179.; ob=np.interp(ca,[q[0] for q in CIELO],[q[1] for q in CIELO]); f=ob/np.maximum(pe,.6); kr=np.exp(-.5*(np.arange(-12,13)/3.)**2); kr/=kr.sum(); f=np.exp(np.convolve(np.log(np.r_[f[-12:],f,f[:12]]),kr,'valid')); h*=np.interp(az,np.r_[ca[-1]-360,ca,ca[0]+360],np.r_[f[-1],f,f[0]]).astype(np.float32); log('horizonte',float(h.max()))
    n=1536; h=sube(h,n); h=gotas(h,LADO/n,.9,80,3,.26,.25,2.6,1); log('valles')
    n=3072; h=sube(h,n); b=np.zeros((n,n),np.float32)
    for q,a in((3,40.),(7,20.),(16,10.),(38,16.),(85,11.)): b+=suave(rng,n,q)*a      # los estratos ondulan y buzan
    y,x=np.mgrid[0:n,0:n].astype(np.float32)/n; b+=(x-.5)*150+(y-.5)*-90; h+=(base(n,8)-base(n,6))*.5*np.clip((h-30)/200,0,1)
    z1,T1,D1=capas(rng,-200.,4200.); z2,T2,D2=capas(rng,-200.,4200.,cima=940.); z3,T3,D3=capas(rng,-200.,4200.,cima=1480.); me=np.clip(.12+.9*suave(rng,n,9),0,.85); alto=np.clip((h_r:=cv2.GaussianBlur(cv2.resize(h,(192,192),interpolation=cv2.INTER_AREA),(0,0),7)),0,None); alto=cv2.resize(np.clip((alto-420)/260,0,1),(n,n),interpolation=cv2.INTER_CUBIC); fu=np.clip(.75+.30*suave(rng,n,12),.35,1.)*np.clip((h-40)/140,0,1); hb=h+b; h=h+fu*((np.interp(hb,z1,T1)*(1-me)+(np.interp(hb,z2,T2)*(1-alto)+np.interp(hb,z3,T3)*alto)*me).astype(np.float32)-hb); dur=(np.interp(hb,z1,D1)*(1-me)+(np.interp(hb,z2,D2)*(1-alto)+np.interp(hb,z3,D3)*alto)*me).astype(np.float32); log('estratos')
    h=gotas(h,LADO/n,.5,80,2,.28,.28,2.4,2,np.clip(1.4/np.sqrt(dur),.5,2.2).astype(np.float32)); log('barrancos')
    n=NM; h=sube(h,n); dur=cv2.resize(dur,(n,n),interpolation=cv2.INTER_LINEAR); h=gotas(h,LADO/n,.40,64,2,.26,.30,2.4,3,np.clip(1.4/np.sqrt(dur),.5,2.2)); log('carcavas'); cel=LADO/n; h/=cel; er.talud(P(h),n,8,1.25,.8,4); h*=cel; log('derrubios')
    g=((np.arange(n,dtype=np.float32)+.5)/n*2-1)*LADO/2; r=np.hypot(g[None],g[:,None]); w=np.clip((r-3000)/900,0,1); h=h*w*w*(3-2*w)-60*(1-np.clip((h-5)/60,0,1)); h=np.ascontiguousarray(h.astype(np.float32)); np.save(fa+f'.{os.getpid()}.npy',h); os.replace(fa+f'.{os.getpid()}.npy',fa); log('alturas',float(h.max()))
    gx=np.zeros_like(h); gy=np.zeros_like(h); gx[:,1:-1]=(h[:,2:]-h[:,:-2])/(2*cel); gy[1:-1]=(h[2:]-h[:-2])/(2*cel)
    # sol directo con penumbra y cielo visible
    hz=np.hypot(SOL[0],SOL[1]); tg=SOL[2]/hz; di=SOL[:2]/hz; q=cv2.resize(h,(n//2,n//2),interpolation=cv2.INTER_AREA); m=n//2; ce=cel*2
    def marcha(k): M=np.array([[1,0,di[0]*k],[0,1,di[1]*k]],np.float32); return .5-(cv2.warpAffine(h if k<24 else q,M if k>=24 else M,(n,n) if k<24 else (m,m),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)-(h if k<24 else q)-k*(cel if k<24 else ce)*tg)/(k*(cel if k<24 else ce)*.022+1.6)
    V=np.ones_like(h); k=1.
    while k<24: np.minimum(V,np.clip(marcha(k),0,1),out=V); k=k+1 if k<6 else k*1.17
    V2=np.ones((m,m),np.float32); ks=[]; k=24.
    while k*ce*tg<2600: ks.append(k); k*=1.045
    for r_ in ex.map(lambda k:np.clip(marcha(k),0,1),ks): np.minimum(V2,r_,out=V2)
    V=np.minimum(V,cv2.resize(V2,(n,n),interpolation=cv2.INTER_LINEAR)); log('sombras'); ao=np.ones_like(h)
    for sg,wt in((2.5,.42),(8,.40),(26,.34),(80,.22)):
        f=max(int(sg//4),1); a=cv2.resize(h,None,fx=1/f,fy=1/f,interpolation=cv2.INTER_AREA) if f>1 else h; bl=cv2.GaussianBlur(a,(0,0),sg/f); bl=cv2.resize(bl,(n,n),interpolation=cv2.INTER_LINEAR) if f>1 else bl; ao-=wt*np.clip((bl-h)/(sg*cel*.50),-.25,1)
    ao=np.clip(ao,.12,1); lis=np.clip(1-np.hypot(gx,gy)/.75,0,1); se=cv2.GaussianBlur(lis,(0,0),2); enc=lambda s:(np.clip(np.sign(s)*np.sqrt(np.abs(s)/SMAX)*.5+.5,0,1)*65535+.5).astype(np.uint32); by=lambda v:(np.clip(v,0,1)*255+.5).astype(np.uint32)
    o=np.stack([enc(gx)|(enc(gy)<<16),by(V)|(by(ao)<<8)|(by(se)<<16)],-1); np.save(fl+f'.{os.getpid()}.npy',o); os.replace(fl+f'.{os.getpid()}.npy',fl); log('luz')
    if vista: nz=1/np.sqrt(1+gx*gx+gy*gy); l=np.maximum((-gx*SOL[0]-gy*SOL[1]+SOL[2])*nz,0)*V; I=(np.clip(l*1.5+.35*ao*nz,0,1)**.6*255).astype(np.uint8); cv2.imwrite(vista,np.hstack([cv2.resize(I,(1500,1500),interpolation=cv2.INTER_AREA),I[4300:5800,3000:4500]]),[1,90])
if __name__=='__main__': hornea(CACHE+'/montanas2.npy',CACHE+'/montluz2.npy',sys.argv[1])
