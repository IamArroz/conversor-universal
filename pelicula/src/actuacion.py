"""ECO — actuacion compartida por todos los capitulos: poses por objetivos (IK), marcha, gestos, PIX y utilidades de camara."""
from mundo import *
import hashlib, os
import rig as RG, copy
FPS=120; sin,cos,pi=np.sin,np.cos,np.pi
def sm(a,b,x): t=np.clip((x-a)/(b-a),0,1); return float(t*t*(3-2*t))
def ease(a,b,x): t=np.clip((x-a)/(b-a),0,1); return float(t*t*t*(t*(6*t-15)+10))
def rebote(a,b,x,s=1.6): # llega con un pequeno rebasamiento
    t=np.clip((x-a)/(b-a),0,1)-1; return float(t*t*((s+1)*t+s)+1)
def lerp(a,b,t): return np.asarray(a,float)+(np.asarray(b,float)-np.asarray(a,float))*t
def az(d,e=0): d,e=np.radians(d),np.radians(e); return np.array([cos(d)*cos(e),sin(d)*cos(e),sin(e)])
def ondul(t,s=0): return (sin(t*1.7+s)+.5*sin(t*3.1+2+s*2)+.25*sin(t*5.3+s*3))/1.75
def mano(t,a=1,s=0): return a*np.array([ondul(t,s),ondul(t*.9,s+4),ondul(t*1.1,s+9)])
# ------------------------------------------------------------ actuacion: estados con objetivos (IK)
# postura de reposo: peso en la pierna izquierda, rodilla derecha blanda, palmas algo giradas hacia atras
BASE=dict(pel=(-.016,.012,.938),pr=(-1,2.2,1.5),to=(-1,-2.4,-1),pe=(0,-.4,-.5),cu=(0,0,0),ca=(0,0,0),pL=(-.095,-.012,.088),pLr=(0,0,7),pR=(.112,.045,.088),pRr=(0,0,-12),muL=(5,-9,-24),muR=(5,9,24),deL=(0,0,0,0),deR=(0,0,0,0),mL=(-.268,.058,.894),mR=(.274,.078,.900),mLr=None,mRr=None,pcL=(-.35,-1,-.15),pcR=(.35,-1,-.15),pkL=(-.10,1,.05),pkR=(.10,1,.05),dL=16,dR=16,puL=0,puR=0,dor=0,mir=(0,0),par=0,cej=0,cejr=0,abre=0,sonrie=0,gesto=0)
def E(**k): return {**BASE,**k}
def orienta(d,ab): # mano: dedos hacia d; ab = hacia donde se abre el abanico (eje y local)
    z=-nrm(d); y=np.asarray(ab,float); y=nrm(y-z*(y@z)); return np.stack([np.cross(y,z),y,z],1)
def palma(q,d,n): # orientacion anatomica de la mano q: dedos hacia d, palma mirando a n (en ejes del cuerpo)
    d=nrm(d); n=np.asarray(n,float); n=nrm(n-d*(d@n)); x=-n if q=='R' else n; z=-d; return np.stack([x,np.cross(z,x),z],1)
def _or(x): # orientacion de la mano -> (matriz, peso): peso 0 = la muneca cuelga del antebrazo; 1 = orientada hacia algo
    return (None,0.) if x is None else x if isinstance(x,tuple) else (np.asarray(x,float),1.)
def mixor(x,y,k): # de colgar a orientarse (y al reves) sin saltos: cambia el peso, no solo la matriz
    if k<=0 or (x is None and y is None): return x
    if k>=1: return y
    (A,a),(B,b)=_or(x),_or(y); A=B if A is None else A; B=A if B is None else B
    M=RG.mezcla({'q':{'r':RG.ieul(A)}},{'q':{'r':RG.ieul(B)}},k); return (RG.eul(M['q']['r']),float(a+(b-a)*k))
def mix(a,b,k):
    o={}
    for n in a:
        x,y=a[n],b[n]
        if n in('mLr','mRr'): o[n]=mixor(x,y,k)
        elif np.ndim(x)==2: M=RG.mezcla({'q':{'r':RG.ieul(np.asarray(x))}},{'q':{'r':RG.ieul(np.asarray(y))}},k); o[n]=RG.eul(M['q']['r'])
        else: r=np.asarray(x,float)+(np.asarray(y,float)-np.asarray(x,float))*k; o[n]=tuple(r) if np.ndim(x) else float(r)
    return o
RET=dict(mir=-.07,ca=-.03,cu=-.03,to=.02,pe=.02,mL=.03,mR=.05,mLr=.07,mRr=.09,muL=.08,muR=.10,pcL=.03,pcR=.05,dL=.10,dR=.12)   # cadena natural: ojos, cabeza, tronco, brazo, muneca, dedos
def alcance(a,b,x): # velocidad humana al alcanzar: arranca rapido y frena despacio (pico hacia el 42 %)
    t=np.clip((x-a)/(b-a),0,1)**.84; return float(t*t*t*(t*(6*t-15)+10))
def _arco(a,b,k,q,pel=(0,0,.93)): # la mano gira alrededor del hombro; si tiene que dar media vuelta, pasa por delante del cuerpo
    x=-1 if q=='L' else 1; c=np.array([x*.195,pel[1],pel[2]+.455]); a,b=np.asarray(a,float)-c,np.asarray(b,float)-c; ra,rb=max(np.linalg.norm(a),.05),max(np.linalg.norm(b),.05); ua,ub=a/ra,b/rb; w=max((1-float(ua@ub))/2,0)**1.3*2.4; m=ua+ub+w*np.array([x*.40,1.,-.05]); d=ua*(1-k)**2+m*k*(1-k)+ub*k*k; return tuple(c+nrm(d)*(ra*(1-k)+rb*k+.05*w*k*(1-k)))
def pista(t,claves,retraso={}): # claves [(t0,t1,estado)]: transicion suave entre t0 y t1; retraso por canal = solapamiento
    s=dict(claves[0][2]); R_={**RET,**retraso}
    for t0,t1,e in claves[1:]:
        if t<=t0-.2: break
        o={}; corto=min(1.,(t1-t0)/.8)
        for n in s:
            r=R_.get(n,0)*(corto if n not in retraso else 1); br=n in('mL','mR'); k=(alcance if br or n in('ca','mLr','mRr','dL','dR','muL','muR') else ease)(t0+r,t1+r,t); o[n]=_arco(s[n],e[n],k,n[1],s['pel']) if br and 0<k<1 else mix({n:s[n]},{n:e[n]},k)[n]
        s=o
    return s
def pisa(s,q,t,t0,t1,a,b,alto=.07,pit=-30): # paso suelto: el pie q despega, viaja en arco y apoya. Sale y llega con velocidad cero
    k=float(np.clip((t-t0)/(t1-t0),0,1)); e=ease(.06,.97,k); l=float(sin(pi*k**.88)**2)*(1.08-.08*k); a,b=np.asarray(a,float),np.asarray(b,float); v=a[:3]+(b[:3]-a[:3])*e; s['p'+q]=(float(v[0]),float(v[1]),float(v[2]+alto*l)); r=a[3:]+(b[3:]-a[3:])*sm(.0,1.,k); s['p'+q+'r']=(float(r[0]+pit*1.35*sin(pi*k**.62)**2*(1-k)**.45),0.,float(r[1])); return s
def parp(t,ts): return max([sm(-.075,-.01,t-q)*(1-sm(.035,.15,t-q)) for q in ts]+[0.])
DENS=[-.10,-.07,-.045,-.02,.0,.03,.06,.09,.13]
def vivo(s,t,a=1): # respiracion, micro-balanceo y movimientos sacadicos
    s=dict(s); b=sin(t*2*pi*.30); add=lambda n,v:s.__setitem__(n,tuple(np.asarray(s[n],float)+np.asarray(v,float)))
    add('pel',(.006*a*ondul(t*.7,1),.004*a*ondul(t*.6,3),-.002*a*(1+b))); add('pe',(1.3*a*b,.5*a*ondul(t*.6,5),.8*a*ondul(t*.5,7))); add('to',(.4*a*b,0,0)); add('ca',(-.8*a*b+.7*a*ondul(t*.8,2),.6*a*ondul(t*.7,6),1.0*a*ondul(t*.6,8)))
    w=ondul(t*.33,21); add('pel',(.011*a*w,0,-.0015*a*abs(w))); add('pr',(0,-1.1*a*w,.8*a*ondul(t*.4,23))); add('to',(0,1.0*a*w,0))
    g=1-_or(s['mLr'])[1]; add('mL',(.004*a*w*g,.007*g*ondul(t*.8,3),.003*g*b)); add('muL',(2.*ondul(t*.6,31),1.6*ondul(t*.5,33),0))
    g=1-_or(s['mRr'])[1]; add('mR',(.004*a*w*g,.007*g*ondul(t*.8,4),.003*g*b)); add('muR',(2.*ondul(t*.55,35),1.6*ondul(t*.6,37),0))
    for q,sd in(('L',41),('R',57)): add('de'+q,[3.0*ondul(t*.42+.5*k,sd+k*2.3)+1.2*ondul(t*1.3,sd+7*k) for k in range(4)])
    k=np.floor(t*2.3+.4*sin(t)); r=np.random.default_rng(int(k)+5); add('mir',(1.6*(r.random()-.5),1.1*(r.random()-.5))); return s
ABR=(5.5,1.4,-2.6,-7.0); MCF=(.72,.88,1.04,1.18); IFP=(1.22,1.38,1.48,1.52); IFD=(.62,.70,.76,.82)     # separacion y reparto del cierre: el indice el mas suelto, el menique el mas recogido
_AS=dict(b=None,n=[]); _ASC={}
def asentada(n,f,d): # escena f con la pelvis anticipando el terreno: lo que tiene que bajar en cada instante se conoce de antemano y se reparte con suavidad
    def g(t):
        if n not in _ASC:
            h=hashlib.md5(b''.join(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),q),'rb').read() for q in('actuacion.py','rig.py',os.environ.get('ECO_CAP','planos2')+'.py'))).hexdigest()[:12]; fn=f"{os.environ.get('ECO_CACHE','/tmp/eco_cache')}/asiento_{os.environ.get('ECO_CAP','planos2')}_{n}_{h}.npy"
            if os.path.exists(fn): _ASC[n]=np.load(fn)
            else:
                N=[]
                for i in range(int(round(d*120))+1): _AS.update(b=None,n=[]); f(i/120.); N.append(_AS['n'])
                m=max(map(len,N)); X=np.maximum(np.array([q+[-9.]*(m-len(q)) for q in N],float).reshape(len(N),m),0.); r=22; Y=np.pad(X,((2*r,2*r),(0,0)),'edge'); M=np.stack([Y[i:i+2*r+1].max(0) for i in range(len(Y)-2*r)]) if X.size else Y[r:-r]; w=1+np.cos(np.pi*np.arange(-r,r+1)/(r+1)); w/=w.sum()
                _ASC[n]=np.stack([(M[i:i+2*r+1]*w[:,None]).sum(0) for i in range(len(X))]); q=f'{fn[:-4]}.{os.getpid()}.npy'; np.save(q,_ASC[n]); os.replace(q,fn)
        B=_ASC[n]; x=min(max(t*120,0),len(B)-1.0001); i=int(x); _AS.update(b=B[i]*(1-x+i)+B[i+1]*(x-i),n=[])
        try: return f(t)
        finally: _AS['b']=None
    return g
def noa(s,xy=(0,0),rumbo=90,z=0.): # estado -> pose completa del esqueleto
    P={'root':{'l':[float(xy[0]),float(xy[1]),z],'r':[0,0,rumbo-90]}}; Rr=RG.eul((0,0,rumbo-90)); o=np.array([xy[0],xy[1],z]); w=lambda p:o+Rr@np.asarray(p,float); d=lambda v:Rr@np.asarray(v,float)
    P['pelvis']={'l':list(map(float,s['pel'])),'r':list(s['pr'])}; P['torso']={'r':list(s['to'])}; P['pecho']={'r':list(s['pe'])}; P['cuello']={'r':[.35*q for q in s['ca']]}; P['cabeza']={'r':[.65*a+b for a,b in zip(s['ca'],s['cu'])]}
    R0=RG.eul(s['pr']); nec=-9. # si una pierna no llega, la pelvis baja (sin rodillas bloqueadas ni pies flotando)
    for q in'LR': h=np.asarray(s['pel'],float)+R0@np.asarray(RG.AST['cadera'+q][1]); v=np.asarray(s['p'+q],float)-h; dh=min(float(np.hypot(v[0],v[1])),.80); nec=max(nec,float(h[2]-s['p'+q][2]-np.sqrt(.8165**2-dh*dh)))
    if s['pel'][2]<=.3 or nec>.2: nec=-9.
    b=_AS['b']; baja=max(b[len(_AS['n'])],nec) if b is not None and len(_AS['n'])<len(b) and nec>-9 else nec if nec>.006 else (nec+.006)**2/.024 if nec>-.006 else 0.; _AS['n'].append(nec); P['pelvis']['l'][2]-=baja
    for q in'LR':
        r=s['p'+q+'r']; RG.pierna(P,q,w(s['p'+q]),d(s['pk'+q]),Rr@RG.eul((r[0],r[1],r[2]))); P['punta'+q]={'r':[float(np.clip(-r[0]*.62,0,38)) if r[0]<0 else 0,0,0]}
        M,pm=_or(s['m'+q+'r']); x=-1 if q=='L' else 1; hm=np.asarray(s['m'+q],float); su=sm(1.05,1.62,hm[2]); ad=sm(.22,.52,hm[1]-s['pel'][1]); c0=RG.AST['hombro'+q][1]; P['hombro'+q]={'l':[c0[0]-x*.010*su,c0[1]+.020*ad,c0[2]+.026*su+.004*ad],'r':[0,0,0]}   # la clavicula acompana al brazo
        RG.brazo(P,q,w(hm-np.array([0,0,baja*(1-pm)])),d(s['pc'+q]))
        RG.hombrera(P,q)
        P['mano'+q]={'r':list(map(float,s['mu'+q]))}
        if pm>0: P['mano'+q]=RG.mezcla({'q':P['mano'+q]},{'q':{'r':RG.ieul(RG.mundo(P,'codo'+q)[0].T@Rr@M)}},min(pm,1.))['q']   # entre colgar y orientarse
        c=s['d'+q]; sp=1-.7*sm(10,45,c)
        for k in range(4): ck=max(c+s['de'+q][k],-4.); P[f'd{q}{k}']={'r':[ABR[k]*sp,x*ck*MCF[k],0]}; P[f'e{q}{k}']={'r':[0,x*(ck*IFP[k]+3),0]}; P[f'f{q}{k}']={'r':[0,x*(ck*IFD[k]+2),0]}
        P['pulgar'+q]={'r':[24-.30*c,x*(8+.42*c),-x*14]}; P['pulgab'+q]={'r':[-4-.12*c,x*(7+.50*c),0]}
        P['ojo'+q]={'r':[s['mir'][1],0,-s['mir'][0]]}; bl=s['par']; P['parp'+q]={'r':[-47*bl+.55*s['mir'][1]*(1-bl)+7*max(s['cej'],0),0,0]}; P['parpi'+q]={'r':[6*bl+.25*s['mir'][1]+5*s['sonrie'],0,0]}; P['ceja'+q]={'l':[x*.031,.0009*s['cej'],.047+.0052*s['cej']-.0018*s['gesto']],'r':[0,x*(-7*s['gesto']+5*s['cejr']),0]}
    P['dorado']={'r':[s['dor'],0,0]}; return P
def expr(s): # estado -> unidades de accion facial
    p=s['par']; return dict(cierraL=p,cierraR=p,cejas=.55*max(s['cej'],0),cejasin=.06+.40*max(s['cejr'],0)+.18*max(s['cej'],0),cejasab=.55*max(s['gesto'],0),abreojos=.75*max(s['cej']-.35,0)*(1-p),entorna=.55*max(s['gesto'],0)*(1-p)+.22*s['sonrie']*(1-p),abre=.42*s['abre'],separa=.55*min(s['abre']*1.6,1)+.12*s['sonrie'],sonrie=.62*s['sonrie'],aletas=.25*s['abre'])
# ------------------------------------------------------------ marcha con apoyos fijos en el suelo
V,PASO,TP=.96,.60,.625; OFF,ANCHO,AP=.28,.074,.62     # m/s, longitud y duracion de paso; cuanto cae el pie por delante de la pelvis, media anchura, fraccion de apoyo
def _var(k,s): return float(np.random.default_rng(7000+int(k)*13+s).random()-.5)       # ningun paso es igual al anterior
def huella_k(k): # apoyo numero k: (y, x)
    return k*PASO+OFF+.022*_var(k,1),(-1 if k%2==0 else 1)*(ANCHO+.012*_var(k,2))
def pisadas(t0,t1): # (instante, pie, y, x)
    return [(k*TP,'L' if k%2==0 else 'R',*huella_k(k)) for k in range(int(np.floor(t0/TP))-1,int(np.ceil(t1/TP))+1)]
def _g2(y,z,a): a=np.radians(a); return y*cos(a)-z*sin(a),y*sin(a)+z*cos(a)
def apoyo(p): # sitio del tobillo respecto a la planta apoyada. p>0: sobre el talon; p<0: rueda sobre la puntera, que se dobla
    if p>=0: y,z=_g2(.045,.088,p); return y-.045,z
    h=-p; f=h-min(.62*h,38); jy,jz=_g2(-.075,.033,-f); ay,az_=_g2(-.115,.055,-h); return .19+jy+ay,jz+az_
def _her(k,K,Y,M): # interpolacion cubica por tramos con pendientes dadas
    i=int(np.clip(np.searchsorted(K,k,side='right')-1,0,len(K)-2)); d=K[i+1]-K[i]; u=(k-K[i])/d; return float((2*u**3-3*u*u+1)*Y[i]+(u**3-2*u*u+u)*d*M[i]+(3*u*u-2*u**3)*Y[i+1]+(u**3-u*u)*d*M[i+1])
def _pend(K,Y,m0,m1): return [m0]+[((Y[i+1]-Y[i])/(K[i+1]-K[i])*(K[i]-K[i-1])+(Y[i]-Y[i-1])/(K[i]-K[i-1])*(K[i+1]-K[i]))/(K[i+1]-K[i-1]) for i in range(1,len(K)-1)]+[m1]
ROLL=(.10,.3)      # duracion (fraccion de ciclo) y forma con que el pie baja del talon a la planta
P0,PF=15.,-57.      # cabeceo del pie al tocar con el talon y al despegar de puntillas
def _suelo_en(t,ts,te,A,pf): # pie apoyado: tobillo (y, z) y cabeceo; pf: cabeceo al despegar (None = no despega)
    u=(t-ts)/(2*TP); x=np.clip(u/ROLL[0],0,1); p=(P0*A[2])*(1-x)**2*(1+ROLL[1]*x); v=(te-t)/(2*TP)
    if pf is not None: p+=pf*(.20*(1-sm(.04,.25,v))+.80*np.clip((.15-v)/.15,0,1)**1.7)
    dy,z=apoyo(p); return A[0]+dy,z,p
def _angs(h,y,z,x): # cadera y tobillo -> muslo (respecto a la vertical, + adelante) y flexion de rodilla, en grados
    v=np.array([x,y,z],float)-h; d=min(float(np.linalg.norm(v)),RG.L1P+RG.L2P-1e-5); th=np.arccos(np.clip((d*d-RG.L1P**2-RG.L2P**2)/(2*RG.L1P*RG.L2P),-1,1)); return np.degrees([np.arctan2(v[1],-v[2])+np.arctan2(RG.L2P*sin(th),RG.L1P+RG.L2P*cos(th)),th])
def pie_en(t,ts,te,tn,A,B,agua,cad): # estado del pie entre su apoyo en ts (sitio A), el despegue en te y el apoyo siguiente en tn (sitio B). -> x,y,z,cabeceo ; cad(t): articulacion de la cadera
    esc=min(1.,abs(B[0]-A[0])/(2*PASO)) if B is not None else 0.; pf=PF*(.35+.65*esc) if B is not None else None
    if t<te or B is None: return (A[1],*_suelo_en(t,ts,te,A,pf))
    # en el aire se anima como una pierna real: muslo y rodilla siguen curvas suaves que empalman (posicion y velocidad) con el apoyo anterior y el siguiente
    k=float(np.clip((t-te)/(tn-te),0,1)); D=tn-te; e=.004; f0=_suelo_en(te,ts,te,A,pf); f9=_suelo_en(te-e,ts,te,A,pf); g0=_suelo_en(tn,tn,tn+9,B,None); g9=_suelo_en(tn+e,tn,tn+9,B,None)
    q0,q9,r0,r9=_angs(cad(te),*f0[:2],A[1]),_angs(cad(te-e),*f9[:2],A[1]),_angs(cad(tn),*g0[:2],B[1]),_angs(cad(tn+e),*g9[:2],B[1]); v0=(q0-q9)/e*D; v1=(r9-r0)/e*D
    pk=max(q0[1]+7,33+(30+5*agua)*esc); u1=max(v1[1],0.); mn=max(r0[1]-.5*u1*.10,11.); th=_her(k,[0,.235,.90,1.],[q0[1],pk,mn,r0[1]],[v0[1],0.,0.,v1[1]]) if v1[1]>0 else _her(k,[0,.235,1.],[q0[1],pk,r0[1]],[v0[1],0.,v1[1]])
    fl=_her(k,[0,.66,1.],[q0[0],r0[0]+(2.6+2.*agua)*esc,r0[0]],[v0[0],0.,v1[0]]); x=A[1]+(B[1]-A[1])*ease(0,1,k)+(-1 if A[1]<0 else 1)*.014*esc*sin(pi*k)**2
    h=cad(t); a,c=np.radians(fl),np.radians(fl-th); y=RG.L1P*sin(a)+RG.L2P*sin(c); z=-RG.L1P*cos(a)-RG.L2P*cos(c); q=np.sqrt(max(1-(x-h[0])**2/(y*y+z*z),.5))
    p1=g0[2]; Kp=[0,.09,.30,.52,.70,.87,1.]; Yp=[pf,pf*1.12,pf*.80,pf*.22,p1*.62,p1*1.12,p1]; pit=_her(k,Kp,Yp,_pend(Kp,Yp,(f0[2]-f9[2])/e*D,(g9[2]-g0[2])/e*D)); return x,h[1]+y*q,h[2]+z*q,pit
def brazo_fk(s,q,fl,ab,cd,rot=14): # brazo colgante: flexion del hombro, separacion y codo (grados) -> muneca y polo del codo
    P={'pelvis':{'l':list(s['pel']),'r':list(s['pr'])},'torso':{'r':list(s['to'])},'pecho':{'r':list(s['pe'])}}; R,p=RG.mundo(P,'pecho'); x=-1 if q=='L' else 1; h=p+R@np.asarray(RG.AST['hombro'+q][1]); yw=.55*np.arctan2(R[1,0],R[0,0]); Rz=np.array([[cos(yw),-sin(yw),0],[sin(yw),cos(yw),0],[0,0,1.]])
    f=np.radians(fl); d=nrm(Rz@np.array([x*np.tan(np.radians(ab)),sin(f),-cos(f)])); w=Rz@np.array([-x*sin(np.radians(rot)),cos(np.radians(rot)),0]); g=nrm(w-d*(w@d)); c=np.radians(cd); return tuple(h+d*RG.L1A+(d*cos(c)+g*sin(c))*RG.L2A),tuple(-g)
def avance(t,fin=None): # camino recorrido por el cuerpo; con fin, frena en dos pasos
    if fin is None or t<=fin*TP: return V*t
    q=min(t-fin*TP,2*TP); return V*fin*TP+V*(q-q*q/(4*TP))
def _fase(t,fin=None): # ciclo de la marcha en t: angulo, avance, amplitud (1 andando, 0 parada), paso, coseno con maximo en la fraccion f del ciclo (0 = apoya el izquierdo, .5 = el derecho), variacion del paso
    w=2*pi*t/(2*TP); k0=int(np.floor(t/TP)); q=t-fin*TP if fin is not None else -1.; am=1-ease(-.1,1.45,q) if q>-.1 else 1.
    return w,avance(t,fin),am,k0,(lambda f,n=1:cos(n*(w-2*pi*f))),1+.12*(_var(k0,4)+(_var(k0+1,4)-_var(k0,4))*sm(0,1,t/TP-k0))
def pelvis_en(t,fin=None): # sitio y giro de la pelvis: sube, bascula y gira con la pierna que avanza
    w,y,am,k0,c,j=_fase(t,fin); return (-.023*c(.30)*am-.016*(1-am),y+.008*c(.08,2)*am+.012*(1-am),.9255-.0155*c(.03,2)*am+.0125*(1-am)),(-2.4-.8*c(.10,2)*am,(4.0*c(.16)+.7*c(.12,3))*am+2.2*(1-am),-5.2*c(.02)*am*j+1.5*(1-am))
def marcha(t,agua=1,fin=None):
    """Estado de Noa andando. t: tiempo de marcha. fin: numero de paso k en el que empieza a pararse (None = no para).
    Apoyos fijos, talon-planta-puntera, pelvis que sube, bascula y gira con la pierna que avanza, tronco y brazos en contra, cada paso algo distinto."""
    s=dict(BASE); w,y,am,k0,c,j=_fase(t,fin); s['pel'],s['pr']=pelvis_en(t,fin); hk=lambda k:(*huella_k(k),1.); tk=lambda k:k*TP
    if fin is not None: # frena en 2 pasos: el primero mas corto, el segundo junta los pies
        t0=fin*TP; yf=V*t0+V*TP; H=[(yf+.022,None,.75),(yf-.040,None,.25)]; hk0,tk0=hk,tk
        hk=lambda k:hk0(k) if k<=fin else ((H[k-fin-1][0],(-1 if k%2==0 else 1)*(.090+.012*(k-fin-1)),H[k-fin-1][2]) if k<=fin+2 else None); tk=lambda k:tk0(k) if k<=fin else t0+(0,1.06,2.16)[min(k-fin,2)]*TP+(max(k-fin-2,0)*99)
    for q,o in(('L',0),('R',1)):
        k=k0-((k0-o)%2); 
        while tk(k)>t: k-=2
        while tk(k+2)<=t: k+=2
        ts,tn=tk(k),tk(k+2); B=hk(k+2); te=min(ts+AP*2*TP,tn-.36) if B is not None else 1e9; x_,y_,z_,p_=pie_en(t,ts,te,tn,hk(k),B,agua,lambda T:(lambda P:np.asarray(P[0],float)+RG.eul(P[1])@np.asarray(RG.AST['cadera'+q][1],float))(pelvis_en(T,fin))); s['p'+q]=(x_,y_,z_); s['p'+q+'r']=(p_,0,(-1 if q=='R' else 1)*(6.5+1.5*_var(k,3)))
    s['to']=(-3.2-1.0*c(.09,2)*am,-2.9*c(.18)*am-2.4*(1-am),4.2*c(.05)*am-1*(1-am)); s['pe']=(-1.2-.6*c(.12,2)*am,-1.4*c(.22)*am,6.6*c(.09)*am*j)
    yaw=s['pr'][2]+s['to'][2]+s['pe'][2]; rol=s['pr'][1]+s['to'][1]+s['pe'][1]; s['ca']=(5.6+1.1*c(.16,2)*am,-.75*rol,-.86*yaw)
    for q,sg in(('L',-1),('R',1)): # brazo contrario a la pierna: el derecho adelante cuando apoya el izquierdo
        a=1.08 if q=='R' else .92; fl=-3.5+sg*a*(15.5*c(.035)+1.6*c(.10,2)*sg)*am*j; cd=(24+10.5*(1+sg*c(.115))*a)*am+15*(1-am); s['m'+q],s['pc'+q]=brazo_fk(s,q,fl,10.5+1.6*c(.5)*sg*am,cd,16); ve=sg*sin(w-2*pi*.06)*am
        s['mu'+q]=(5+6.5*ve,sg*(9+3.5*c(.17)*sg*am),sg*(24-4*ve)); s['d'+q]=19+4.0*sg*c(.22)*am; s['de'+q]=tuple(2.4*sg*c(.20+.022*(3-i))*am for i in range(4))
    return s
# ------------------------------------------------------------ PIX
def pix(t,l,yaw,tilt=0,roll=0,mir=(0,0),ab=1.,bl=0,al=0,iris=1.,cur=0,brazo=0):
    """ab: apertura de parpados 0..1 | bl: parpadeo | al: orejas alerta 0..1 | cur: curiosidad (ladea) | brazo: despliega el derecho"""
    b=.030*sin(t*2.1)+.010*sin(t*4.7+1); a=np.clip(ab*(1-bl),0,1.25); vb=1.6*sin(t*31)*al; f=4*sin(t*6.1)*(.35+al)
    P={'proot':{'l':[float(l[0]),float(l[1]),float(l[2]+b)],'r':[tilt+2.2*sin(t*1.7),roll+2.2*sin(t*1.3+1)+10*cur,yaw+1.5*sin(t*.9)]},'psup':{'r':[-3+50*a,3*cur,0]},'pinf':{'r':[2-43*a,0,0]},'bl':{'v':float(bl)},'pojo':{'l':[.022*mir[0],.118-.004*(mir[0]**2+mir[1]**2)-.022*sm(0,.45,bl),.012+.018*mir[1]],'r':[9*mir[1],0,-11*mir[0]]},'iris':{'s':[iris,1,iris],'r':[0,30*sin(t*.8),0]}}
    for q,x in(('L',-1),('R',1)): P['aleta'+q]={'r':[-8-20*al+f*(1 if x>0 else .7)+5*sin(t*1.9+x),x*(4+12*al),x*3*sin(t*1.4)]}; P['aletb'+q]={'r':[10-24*al+1.7*f*sin(t*.7+x)+vb,x*(5+16*al)+3*sin(t*2.4+x),0]}; P['prop'+q]={'r':[-tilt*1.1+4*sin(t*2.7+x),x*3*sin(t*2.1),0]}
    P['brazoL']={'r':[-22+4*sin(t*1.8),0,6]}; P['brazoR']={'r':[-22+58*brazo+4*sin(t*2.2),0,-6-10*brazo]}; P['pinzaR']={'r':[-30*brazo+10*sin(t*3)*(1-brazo),0,0]}; P['pinzaL']={'r':[8*sin(t*2.6),0,0]}; P['antena']={'r':[6*sin(t*7.3)*(.3+al)-tilt*.3,5*sin(t*6.1)*(.3+al),0]}; return P
def loc(xy,ru,l): a=np.radians(ru-90); return np.array([xy[0]+l[0]*cos(a)-l[1]*sin(a),xy[1]+l[0]*sin(a)+l[1]*cos(a),l[2]])
AZUL,AMBAR,VERDE=(.20,.72,1.0),(1.,.28,.04),(.25,1.,.55)
L=lambda p,t,s,e,c:dict(p=list(map(float,p)),t=list(map(float,t)),s=s,e=float(e),c=c)
def ondas(ev,t,am=1.): return [(x,y,t-q,am*a) for q,x,y,a in ev if 0<t-q<4.5][-30:]
_CB=[None,None]
def proj(cam,W,H,x):
    k=(*cam['pos'],*cam['tgt'],cam.get('roll',0),cam['fov'])
    if _CB[0]!=k: _CB[:]=[k,(*cam_basis(cam['pos'],cam['tgt'],cam.get('roll',0)),np.asarray(cam['pos'],float),np.tan(np.radians(cam['fov'])/2))]
    fw,r,u,p0,tx=_CB[1]; d=np.asarray(x,float)-p0; z=d@fw; return (.5+.5*(d@r)/(z*tx))*W,(.5-.5*(d@u)/(z*tx*H/W))*H,z
def tiempos_de(s,d): # instantes clave de los personajes
    T=set(np.round(np.arange(0,d+1e-6,1/s['claves']),4))|{round(d-1/FPS,4)}
    for a,b,f in s.get('densos',[]): T={x for x in T if not a<x<b}|set(np.round(np.arange(max(a,0),min(b,d)+1e-6,1/f),4))
    T=sorted(T); O=[T[0]]
    for x in T[1:]:
        if x-O[-1]>.006: O.append(x)
    return O
def reloj(PL): # -> INI, TOTAL, DUR, en()
    INI={}; a=0.
    for n,d in PL: INI[n]=a; a+=d
    def en(fr):
        t=fr/FPS
        for n,d in PL:
            if t<INI[n]+d-1e-6: return n,t-INI[n]
    return INI,int(round(a*FPS)),dict(PL),en
