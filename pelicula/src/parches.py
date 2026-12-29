"""ECO — parches: trozos pequenos de los personajes calculados en cada fotograma, que se pegan sobre la interpolacion donde esta no puede acertar:
el parpado mecanico de PIX (se cierra en 8 fotogramas), la mano que cruza muy deprisa ante algo desenfocado, la bota que entra por el borde de la imagen, el guante que frota a un palmo de la camara,
el visor dorado mientras gira (su reflejo no se mueve con el cristal: interpolado se ve doble) y algun parpadeo de Noa."""
import numpy as np, cv2
import rig as RG, inter as IT
from actuacion import proj
TRAMOS={'planos1v':{'S3':[('pieL',4.88,4.965),('canas',0,5.5)],'S7':[('manoR',2.26,2.43),('manoR',2.82,3.26),('manoR',3.76,4.10),('visor',2.635,3.487)]},
        'planos2':{'S3':[('ojos',.53,.79),('visor',2.08,3.06)],'S4':[('canas',0,6)],'S6':[('canaR',.137,.222),('canaL',.752,.848),('canaR',1.385,1.472),('canaL',2.002,2.098),('canaR',2.635,2.722)],'S7':[('canaR',0,4)],'S8':[('guanteR',0,2.64)]}}      # (pieza, desde, hasta) en segundos del plano
_a=np.linspace(0,2*np.pi,28,endpoint=False)
OJO=np.concatenate([[(.104*np.cos(u),.150*np.sqrt(max(1-(.1/.150)**2*np.cos(u)**2-(.086/.139)**2*np.sin(u)**2,.01)),.012+.090*np.sin(u)) for u in _a],[(.066*np.cos(u),.142,.012+.057*np.sin(u)) for u in _a],[(0,.157,.012)]])      # aro y cupula de cristal
def _dedos(q): return [(f'mano{q}',(0,0,0)),(f'mano{q}',(0,.03,-.05)),(f'mano{q}',(0,-.03,-.05)),(f'pulgar{q}',(0,0,0)),(f'pulgab{q}',(0,0,0)),(f'pulgab{q}',(0,0,-.03))]+[(f'{l}{q}{k}',(0,0,0)) for l in 'def' for k in range(4)]+[(f'f{q}{k}',(0,0,-RG.FAL[k][2])) for k in range(4)]
def _guante(q): return [(j,np.add(v,d)) for j,v in _dedos(q) for d in np.vstack([np.eye(3),-np.eye(3)])*.0135]+[('codo'+q,(x,y,z)) for x in(-.052,.052) for y in(-.052,.052) for z in(0,-.12,-RG.L2A)]      # la mano, con su grosor, y la manga que la sigue
def _bota(q): return [('pie'+q,v) for v in((0,-.09,-.08),(-.05,-.06,-.08),(.05,-.06,-.08),(-.05,.17,-.08),(.05,.17,-.08),(0,.20,-.07),(0,.12,.0),(-.05,0,.10),(.05,0,.10),(0,-.08,.10))]+[('rodilla'+q,(0,0,-.22))]
def _cana(q): return [('pie'+q,(.078*x,.078*y,z)) for x,y in _oct for z in(-.03,.125)]+[('rodilla'+q,(.080*x,.080*y,z-RG.L2P)) for x,y in _oct for z in(.03,.20)]      # la cana de la bota y el bajo del pantalon
_oct=[(np.cos(u),np.sin(u)) for u in np.linspace(0,2*np.pi,8,endpoint=False)]
_OJOS=[('cara',(x,.055 if abs(x)>.05 else .07,z)) for x in(-.060,-.03,.03,.060) for z in(-.008,.052)]
_VISOR=[('dorado',(x,r*np.cos(a),r*np.sin(a))) for x in np.linspace(-.139,.139,9) for a in np.radians(np.linspace(-38.5,44.5,9)) for r in [.1955*max(1-(abs(x)/.151)**3.1,0)**(1/3.1)]]      # cristal y marco del visor abatible (personajes2.py)
def zonas(cap,n,t,s,W,H,ojo=True): # -> {nombre: (contorno convexo en px, holgura en px)}. ojo: si se quiere el de PIX en este instante
    O={}; cam=s['cam']; oc=s.get('oculta') or []; pr=lambda X:np.array([proj(cam,W,H,x) for x in X]); esc=lambda z:W/(2*z*np.tan(np.radians(cam['fov'])/2))
    if ojo and 'pix' in s and 'pix' not in oc:
        R,o=RG.mundo(s['pix'],'pcuerpo',RG.PIX); X=pr(o+OJO@R.T)
        if X[:,2].min()>.15 and np.ptp(X[:,0])>W*.022: O['ojo']=(X[:,:2],.004*esc(X[:,2].mean())+6)
    for z,a,b in TRAMOS.get(cap,{}).get(n,[]):
        if 'noa' in s and 'noa' not in oc and a-1e-6<=t<=b+1e-6:
            L,m=(_dedos(z[-1]),.024) if z[:4]=='mano' else (_guante(z[-1]),.007) if z[:6]=='guante' else (_bota(z[-1]),.035) if z[:3]=='pie' else (_cana('L')+_cana('R') if z=='canas' else _cana(z[-1]),.010) if z[:4]=='cana' else (_VISOR,.010) if z=='visor' else (_OJOS,.012)
            X=[]; [X.append(o+R@np.array(v)) for j,v in L for R,o in [RG.mundo(s['noa'],j)]]; X=pr(X)
            if X[:,2].min()>.15: O[z]=(X[:,:2],m*esc(X[:,2].mean())+10)
    O={k:(cv2.convexHull(P.astype(np.float32))[:,0],h) for k,(P,h) in O.items()}
    for k in [k for k in O if k[:6]=='guante']: P,h=O[k]; b=2*h+30; q=cv2.intersectConvexConvex(P,np.array([[-b,-b],[W+b,-b],[W+b,H+b],[-b,H+b]],np.float32))[1]; O.pop(k) if q is None else O.update({k:(q[:,0],h)})      # la manga sale de cuadro: solo cuenta lo que se ve
    return O
def parpadea(f,K): # f: estado del plano en t. K: instantes de sus poses clave -> funcion que dice si en t hay parpado en marcha, o lo hay en alguna de las dos poses entre las que se interpola
    c=lambda t:f(t).get('pix',{}).get('bl',{}).get('v',0)>1e-4; B=[c(float(t)) for t in K]
    def g(t): i=int(np.clip(np.searchsorted(K,t+1e-6)-1,0,len(K)-1)) if len(K) else 0; return c(t) or bool(len(K)) and (B[i] or abs(K[i]-t)>1e-6 and B[min(i+1,len(K)-1)])
    return g
def recorte(P,h,W,H,m=14): return max(int(P[:,0].min()-h-m),0),max(int(P[:,1].min()-h-m),0),min(int(P[:,0].max()+h+m)+1,W),min(int(P[:,1].max()+h+m)+1,H)
def _pon(A,c,C): o=np.zeros((C[1]-C[0],C[3]-C[2],4),np.float32); y0,y1,x0,x1=max(c[0],C[0]),min(c[1],C[1]),max(c[2],C[2]),min(c[3],C[3]); (o.__setitem__(np.s_[y0-C[0]:y1-C[0],x0-C[2]:x1-C[2]],A[y0-c[0]:y1-c[0],x0-c[2]:x1-c[2]]) if y1>y0 and x1>x0 else None); return o
def pega(q,fn,P,h,cas): # sustituye esa zona de q=(imagen, caja, tamano) por el calculo directo, con el borde fundido
    A,c,(H,W)=q; x0,y0,x1,y1=recorte(P,h,W,H); b=IT.clave(fn,IT.DOF,cas); C=(min(c[0],y0),max(c[1],y1),min(c[2],x0),max(c[3],x1)); B=_pon(b['A'],b['caja'],C) if b else np.zeros((C[1]-C[0],C[3]-C[2],4),np.float32); A=_pon(A,c,C); Q=np.round((P-[C[2],C[0]])*16).astype(np.int32)
    m=np.zeros(A.shape[:2],np.uint8); cv2.fillConvexPoly(m,Q,255,cv2.LINE_AA,4); cv2.polylines(m,[Q],True,255,max(int(1.5*h),1),cv2.LINE_AA,4); m=cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),max(h*.16,1.))[...,None]
    v=np.zeros(A.shape[:2],bool); v[y0-C[0]:y1-C[0],x0-C[2]:x1-C[2]]=True; m[~v]=0; return A+(B-A)*m,C,(H,W)
