"""ECO — en que instantes se renderizan los personajes: muchas poses clave donde hay movimiento, pocas donde no.
El criterio es el movimiento RELATIVO en pantalla entre piezas vecinas (mano sobre pecho, cara dentro del casco...): es lo que obliga a inventar imagen entre dos poses."""
from mundo import *
import rig as RG
from actuacion import proj, FPS
CARA=dict(nariz=(0,.115,.130),frente=(0,.095,.215),menton=(0,.095,.055),pomI=(-.062,.075,.135),pomD=(.062,.075,.135),sienI=(-.075,.02,.18),sienD=(.075,.02,.18))
CASCO=dict(aroI=(-.115,.095,.15),aroD=(.115,.095,.15),aroS=(0,.13,.27),aroB=(0,.13,.03),nuca=(0,-.15,.15),copa=(0,0,.31),fondo=(0,-.11,.15),ladoI=(-.165,0,.15),ladoD=(.165,0,.15))
def referencias(s): # puntos del cuerpo que se vigilan
    P={}; pon=lambda k,R,o,q,v:P.__setitem__(f'{k}.{q}',o+R@np.array(v,float))
    for k in('noa','viejo'):
        if k not in s or k in(s.get('oculta') or []): continue
        R,o=RG.mundo(s[k],'cabeza'); [pon(k,R,o,n,v) for d in(CARA,CASCO) for n,v in d.items()]
        for n in('pecho','torso','pelvis','hombroL','hombroR','codoL','codoR','manoL','manoR','rodillaL','rodillaR','pieL','pieR','dorado'):
            R,o=RG.mundo(s[k],n); E=[(0,0,0)]
            if n[:4]=='mano': E+=[(0,.03,-.17),(0,-.03,-.16)]
            if n[:3]=='pie': E+=[(0,.17,-.05)]
            if n=='pecho': E+=[(0,.16,.08),(.1,.15,0),(-.1,.15,0)]
            if n=='dorado': E+=[(0,.17,0)]
            [pon(k,R,o,f'{n}{i}',v) for i,v in enumerate(E)]
    if 'pix' in s and 'pix' not in(s.get('oculta') or []):
        for n in('pcuerpo','pojo','iris','aletaL','aletaR','aletbL','aletbR','brazoL','brazoR','pinzaL','pinzaR','antena'):
            R,o=RG.mundo(s['pix'],n,RG.PIX); E=[(0,0,0)]+([(0,0,.10)] if n[:5]=='aletb' or n=='antena' else [(.15,0,0),(-.15,0,0),(0,0,.14),(0,0,-.13),(0,.14,0),(0,-.14,0)] if n=='pcuerpo' else []); [pon('pix',R,o,f'{n}{i}',v) for i,v in enumerate(E)]
    return P
def _pant(s,W,H): P=referencias(s); return list(P),np.array([proj(s['cam'],W,H,v) for v in P.values()])
def relativo(F,T,W=2160,H=3840,R=660): # px (a 4K) que se mueve una pieza respecto a otra vecina entre instantes consecutivos
    D=[]; k0,X0=_pant(F(T[0]),W,H)
    for b in T[1:]:
        k1,X1=_pant(F(b),W,H); m=0.
        if k0==k1:
            v=(X0[:,2]>.15)&(X1[:,2]>.15)&(X0[:,0]>-60)&(X0[:,0]<W+60)&(X0[:,1]>-60)&(X0[:,1]<H+60); P=X0[v,:2]; d=X1[v,:2]-P
            if len(P)>1: E=np.linalg.norm(P[:,None]-P[None],axis=2); r=np.linalg.norm(d[:,None]-d[None],axis=2); m=float(np.where((E<R/np.maximum(X0[v,2],.5)[:,None])&(E>0),r,0).max())
        D.append(m); k0,X0=k1,X1
    return np.array(D)
def tiempos(F,d): # -> instantes clave (en fotogramas exactos). s['salto']: px por pose; s['claves']: minimo por segundo; s['densos']: tramos con mas (parpadeos)
    s=F(.01)
    if 'noa' not in s and 'viejo' not in s: return []
    n=int(round(d*FPS)); K=np.append(np.arange(0,n-1,2),n-1); T=K/FPS; dt=np.diff(T); r=relativo(F,T)/dt; q=np.convolve(np.pad(r,2,'edge'),np.ones(5)/5,'valid'); den=np.maximum(np.maximum(r,q)/s.get('salto',72),s.get('claves',8)); m=(T[1:]+T[:-1])/2
    for a,b,f in s.get('densos',[]): den[(m>a)&(m<b)]=np.maximum(den[(m>a)&(m<b)],f)
    c=np.concatenate([[0],np.cumsum(np.minimum(den,FPS)*dt)]); N=int(np.ceil(c[-1])); return [float(k)/FPS for k in sorted({int(round(np.interp(i*c[-1]/N,c,T)*FPS)) for i in range(N+1)})]
def completa(F,T,salto): # a una lista ya renderizada le intercala poses donde hay demasiado movimiento
    r=relativo(F,T); O=[]
    for a,b,q in zip(T[:-1],T[1:],r):
        m=int(np.ceil(q/salto)); O+=[round(np.round((a+(b-a)*i/m)*FPS)/FPS,6) for i in range(1,m)] if m>1 and b-a>1.6/FPS else []
    return sorted({*T,*[x for x in O if min(abs(x-y) for y in T)>.4/FPS]})
def _cuad(a,b,ta,tb,x): # misma curva que usa inter.py: parabola por la clave anterior, la propia y la siguiente
    if a is None: return b*(x/tb)
    if b is None: return a*(x/ta)
    c=(b/tb-a/ta)/(tb-ta); return (b/tb-c*tb)*x+c*x*x
def desfase(F,Q,W=2160,H=3840): # Q: [t, anterior, siguiente] de cada clave -> px que discrepan las dos claves vecinas al reconstruir los fotogramas de en medio (se veria doble)
    C={}
    def X(t):
        t=round(t,6)
        if t not in C: C[t]=_pant(F(t),W,H)
        return C[t]
    D=[]
    for A,B in zip(Q[:-1],Q[1:]):
        T=B[0]-A[0]; m=0.
        if T>1.5/FPS:
            for u in((.5,) if T<.05 else (.3,.5,.7)):
                t=round((A[0]+u*T)*FPS)/FPS; k,Y=X(t); p=[]; vel=np.maximum(np.linalg.norm(X(B[0])[1][:,:2]-X(A[0])[1][:,:2],axis=1)/(T*FPS)/16,1)      # en lo que va muy deprisa se tolera algo mas
                for K in(A,B):
                    k0,Y0=X(K[0]); va=None if K[1] is None else X(K[1])[1][:,:2]-Y0[:,:2]; vb=None if K[2] is None else X(K[2])[1][:,:2]-Y0[:,:2]; p.append(Y0[:,:2]+_cuad(va,vb,None if K[1] is None else K[1]-K[0],None if K[2] is None else K[2]-K[0],t-K[0]))
                v=(Y[:,2]>.35)&(Y[:,0]>-20)&(Y[:,0]<W+20)&(Y[:,1]>-20)&(Y[:,1]<H+20)
                if v.any(): e=lambda a,b:float((np.linalg.norm(a-b,axis=1)/vel)[v].max()); m=max(m,e(p[0],p[1]),e(p[0],Y[:,:2]),e(p[1],Y[:,:2]))
        D.append(m)
    return np.array(D)
def afina(F,Q,px=5.): # intercala poses hasta que ninguna pareja de vecinas discrepe mas de px al reconstruir lo de en medio. Q: [[t, anterior, siguiente],...]; devuelve la lista ampliada
    Q=[list(q) for q in Q]
    for _ in range(8):
        D=desfase(F,Q); N=[]
        for A,B,e in zip(Q[:-1],Q[1:],D):
            n=int(round((B[0]-A[0])*FPS))
            if e>px and n>=2:
                m=min(n-1,1 if e<px*7 else 2 if e<px*24 else 3); f0=int(round(A[0]*FPS)); K=sorted({f0+int(round(n*(i+1)/(m+1))) for i in range(m)}-{f0,f0+n}); T=[A[0]]+[k/FPS for k in K]+[B[0]]; N+=[[T[i],T[i-1],T[i+1]] for i in range(1,len(T)-1)]
        if not N: break
        Q=sorted(Q+N,key=lambda q:q[0])
        for i,q in enumerate(Q): # las poses nuevas apuntan a sus vecinas definitivas
            if len(q)==3 and any(q is x for x in N) or len(q)==4: Q[i]=[q[0],Q[i-1][0],Q[i+1][0],1]
    return [q[:3] for q in Q]
