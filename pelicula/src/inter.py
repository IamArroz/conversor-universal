"""Carga renders multicapa y produce cualquier instante intermedio (C1: usa la velocidad anterior y posterior)."""
import ctypes as C, numpy as np, os, cv2
from functools import lru_cache
from scipy.ndimage import distance_transform_edt
from exr import leer_capas
D=os.path.dirname(os.path.abspath(__file__)); fp=C.POINTER(C.c_float); L=C.CDLL(D+'/libinter.so'); L.interpola.argtypes=[fp,fp,fp,fp,fp,fp,C.c_int,C.c_int,C.c_float,fp,fp,fp]
p=lambda a:a.ctypes.data_as(fp)
L.limpia.argtypes=[fp,fp,fp,C.c_int,C.c_int]; L.sal.argtypes=[fp,fp,fp,C.c_int,C.c_int,C.c_float,C.c_float,C.c_float]
UMB=.3   # alfa minimo para fiarse del vector propio: conserva correas y antenas finas
DOF=False   # plano con profundidad de campo: los bordes desenfocados se tratan como parte del objeto cercano
def bordes_dof(V,Z,A):
    """con desenfoque, profundidad y vector son ruido en la franja del borde: se toman del interior limpio mas proximo, con preferencia por lo que esta delante"""
    m=(A[...,3]>.02)&(Z<1e6); z=np.where(m,Z,0).astype(np.float32); k=np.ones((5,5),np.uint8); hi=cv2.dilate(z,k); lo=cv2.erode(np.where(m,Z,1e9).astype(np.float32),k); puro=m&(hi-lo<.012*lo+.004); puro=cv2.erode(puro.astype(np.uint8),np.ones((3,3),np.uint8))>0
    if not puro.any() or puro[m].mean()>.995: return V,Z
    w=puro.astype(np.float32); g=lambda q:cv2.blur(q,(121,121)); med=g(z*w)/np.maximum(g(w),1e-4); fr=puro&(z<med*.985); at=puro&~fr; b=m&~puro
    if not at.any(): return V,Z
    da,ia=distance_transform_edt(~at,return_indices=True); y,x=ia[0],ia[1]
    if fr.any(): df,jf=distance_transform_edt(~fr,return_indices=True); u=(df<=1.7*da+5)&(df<70); y=np.where(u,jf[0],y); x=np.where(u,jf[1],x)
    V=V.copy(); Z=Z.copy(); V[b]=V[y[b],x[b]]; Z[b]=Z[y[b],x[b]]; return V,np.ascontiguousarray(Z)
FORRO=np.array([.016,.017,.020],np.float32)   # interior oscuro del casco
@lru_cache(maxsize=6)
def clave(fn,dof=False,cascos=()): # cascos: ((x,y,radio),...) en fraccion del ancho
    c=leer_capas(fn); g=lambda s:next(v for k,v in c.items() if s in k and 'Noisy' not in k); A=np.stack([g('Combined#'+q) for q in 'RGBA'],-1); al=A[...,3]; m=al>.004
    if not m.any(): return None
    ys,xs=np.where(m.any(1))[0],np.where(m.any(0))[0]; H,W=al.shape; e=12; y0,y1,x0,x1=max(ys[0]-e,0),min(ys[-1]+e+1,H),max(xs[0]-e,0),min(xs[-1]+e+1,W); S=np.s_[y0:y1,x0:x1]
    A=np.ascontiguousarray(A[S]); V=np.stack([g('Vector.'+q)[S] for q in 'XYZW'],-1); Z=np.ascontiguousarray(g('Depth')[S]); 
    # en los bordes (alfa parcial) el vector no es fiable: se copia del interior mas cercano
    ok=(A[...,3]>UMB)&(Z<1e6)&np.isfinite(V).all(-1); 
    if ok.any(): i=distance_transform_edt(~ok,return_distances=False,return_indices=True); V=V[i[0],i[1]]; Z=np.ascontiguousarray(Z[i[0],i[1]])
    for x,y,rr in cascos:
        cx,cy,R=x*W-x0,y*W-y0,rr*W; Q=R*1.25; b0,b1,a0,a1=max(int(cy-Q),0),min(int(cy+Q)+2,A.shape[0]),max(int(cx-Q),0),min(int(cx+Q)+2,A.shape[1])
        if b1<=b0 or a1<=a0: continue
        yy,xx=np.ogrid[b0:b1,a0:a1]; T=A[b0:b1,a0:a1]; r=np.hypot(xx-cx,yy-cy)/R; al=np.ascontiguousarray(T[...,3],np.float32); g=cv2.medianBlur(al,5); ru=np.clip(cv2.blur(((al>.004)&(al<.996)).astype(np.float32),(7,7))*3-.6,0,1)*(r<1.25)      # ru: el vidrio deja grano en la transparencia
        T[...,3]=np.where((r>.80)&(ru>0)&(np.abs(cv2.blur(al,(5,5))-g)<.22),g,al); h=np.clip((.93-r)/.06+.5,0,1)*(1-T[...,3]); T[...,:3]+=h[...,None]*FORRO; T[...,3]+=h      # tras el cristal no se ve el paisaje: el casco esta forrado
        C3=np.ascontiguousarray(T[...,:3],np.float32); C5=cv2.merge([cv2.medianBlur(q,5) for q in cv2.split(C3)]); C5=cv2.GaussianBlur(C5,(5,5),1.); ru=ru*(np.abs(cv2.blur(C3,(5,5))-C5).max(-1)<.12); T[...,:3]=C3+(C5-C3)*ru[...,None]
        V=np.ascontiguousarray(V,np.float32); Z=np.ascontiguousarray(Z,np.float32).copy(); L.sal(p(A),p(V),p(Z),A.shape[1],A.shape[0],cx,cy,R*1.12)
    if dof: # los contornos desenfocados salen con grano: se alisan solo donde el borde es ancho
        k=np.clip(cv2.blur(((A[...,3]>.004)&(A[...,3]<.996)).astype(np.float32),(7,7))*3-1.1,0,1); A=np.ascontiguousarray(A,np.float32); A=A+(cv2.GaussianBlur(A,(0,0),1.8)-A)*k[...,None]; V,Z=bordes_dof(V,Z,A)
    A=np.ascontiguousarray(np.nan_to_num(A)); V=np.ascontiguousarray(V,np.float32); Z=np.ascontiguousarray(Z,np.float32).copy(); L.limpia(p(A),p(V),p(Z),A.shape[1],A.shape[0])
    return dict(A=A,ant=np.stack([V[...,0],-V[...,1]],-1),sig=np.stack([-V[...,2],V[...,3]],-1),Z=Z,caja=(y0,y1,x0,x1),HW=(H,W))   # px, y hacia abajo
def cuad(ant,sig,t_1,t1,t): # parabola por (t_1,ant),(0,0),(t1,sig)
    if t_1 is None or t_1>=-1e-6: return sig*(t/t1) if t1 else ant*0
    if t1 is None or t1<=1e-6: return ant*(t/t_1)
    return ant*(t*(t-t1)/(t_1*(t_1-t1)))+sig*(t*(t-t_1)/(t1*(t1-t_1)))
def motas(O,V,HW): # trozos sueltos de pocos pixeles de una pose real (la luz de una antena, un cable): (y, x, area) alli donde estaran
    k,E,st,ce=cv2.connectedComponentsWithStats((O[...,3]>.22).astype(np.uint8),connectivity=4); L=[]
    for i in np.where(st[:,4]<max(6,HW[1]*.055))[0]:
        if i==0: continue
        x,y,w,h,n=st[i]; q=np.s_[y:y+h,x:x+w]; m=E[q]==i; d=V[q][m].mean(0); L.append((ce[i][1]+d[1],ce[i][0]+d[0],n))
    return L
def sin_motas(O,HW,reales=()): # quita fragmentos sueltos de pocos pixeles que deja el reproyectado. reales: los que tambien estan sueltos en las poses de partida
    k,E,st,ce=cv2.connectedComponentsWithStats((O[...,3]>.22).astype(np.uint8),connectivity=4); m=st[:,4]<max(6,HW[1]*.055); m[0]=False
    if len(reales):
        R=np.array(reales)
        for i in np.where(m)[0]: d=np.hypot(R[:,0]-ce[i][1],R[:,1]-ce[i][0]); m[i]=not ((d<2.5+.35*np.sqrt(R[:,2]))&(R[:,2]>st[i,4]*.3)).any()
    if m.any(): q=cv2.dilate(m[E].astype(np.uint8),np.ones((3,3),np.uint8))>0; g=cv2.dilate(((E>0)&~m[E]).astype(np.uint8),np.ones((3,3),np.uint8))>0; O[q&~g]=0
    return O
def instante(fA,tA,vA,fB,tB,vB,t,cA=(),cB=()): # vA, vB: (instante anterior, siguiente) a los que apuntan los vectores de cada clave
    a=clave(fA,DOF,cA) if fA and os.path.exists(fA) else None; b=clave(fB,DOF,cB) if fB and os.path.exists(fB) else None
    if a is None and b is None: return None
    if t-tA<1e-5 or b is None: return (a['A'],a['caja'],a['HW']) if a and t-tA<(tB-tA)*.5+1e-5 else None
    if a is None: return (b['A'],b['caja'],b['HW']) if tB-t<(tB-tA)*.5 else None
    y0=min(a['caja'][0],b['caja'][0]); y1=max(a['caja'][1],b['caja'][1]); x0=min(a['caja'][2],b['caja'][2]); x1=max(a['caja'][3],b['caja'][3]); h,w=y1-y0,x1-x0
    def pon(d,k,ch,fill=0):
        o=np.full((h,w,ch) if ch>1 else (h,w),fill,np.float32); c=d['caja']; o[c[0]-y0:c[1]-y0,c[2]-x0:c[3]-x0]=k; return np.ascontiguousarray(o)
    T=tB-tA; m=lambda k,t0,v,x:cuad(k['ant'],k['sig'],None if v[0] is None else v[0]-t0,None if v[1] is None else v[1]-t0,x).astype(np.float32); va,vb,fa,fb=m(a,tA,vA,t-tA),m(b,tB,vB,t-tB),m(a,tA,vA,T),m(b,tB,vB,-T)
    A,B=pon(a,a['A'],4),pon(b,b['A'],4); VA,VB=pon(a,va,2),pon(b,vb,2); ZA,ZB=pon(a,a['Z'],1,1e9),pon(b,b['Z'],1,1e9); O=np.empty((h,w,4),np.float32); L.interpola(p(A),p(VA),p(ZA),p(B),p(VB),p(ZB),w,h,(t-tA)/T,p(O),p(pon(a,fa,2)),p(pon(b,fb,2))); return sin_motas(O,a['HW'],motas(A,VA,a['HW'])+motas(B,VB,a['HW'])),(y0,y1,x0,x1),a['HW']
