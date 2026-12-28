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
    n=int(round(d*FPS)); K=np.append(np.arange(0,n-1,2),n-1); T=K/FPS; dt=np.diff(T); r=relativo(F,T)/dt; q=np.convolve(np.pad(r,2,'edge'),np.ones(5)/5,'valid'); den=np.maximum(np.maximum(r,q)/s.get('salto',56),s.get('claves',8)); m=(T[1:]+T[:-1])/2
    for a,b,f in s.get('densos',[]): den[(m>a)&(m<b)]=np.maximum(den[(m>a)&(m<b)],f)
    c=np.concatenate([[0],np.cumsum(np.minimum(den,60)*dt)]); N=int(np.ceil(c[-1])); return [float(k)/FPS for k in sorted({int(round(np.interp(i*c[-1]/N,c,T)*FPS)) for i in range(N+1)})]
def completa(F,T,salto): # a una lista ya renderizada le intercala poses donde hay demasiado movimiento
    r=relativo(F,T); O=[]
    for a,b,q in zip(T[:-1],T[1:],r):
        m=int(np.ceil(q/salto)); O+=[round(np.round((a+(b-a)*i/m)*FPS)/FPS,6) for i in range(1,m)] if m>1 and b-a>1.6/FPS else []
    return sorted({*T,*[x for x in O if min(abs(x-y) for y in T)>.4/FPS]})
