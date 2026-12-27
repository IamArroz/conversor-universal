"""ECO — actuacion compartida por todos los capitulos: poses por objetivos (IK), marcha, gestos, PIX y utilidades de camara."""
from mundo import *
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
BASE=dict(pel=(0,0,.945),pr=(0,0,0),to=(-1,0,0),pe=(0,0,0),cu=(0,0,0),ca=(0,0,0),pL=(-.105,.0,.088),pLr=(0,0,6),pR=(.105,.02,.088),pRr=(0,0,-6),mL=(-.265,.055,.835),mR=(.265,.055,.835),mLr=None,mRr=None,pcL=(-.35,-1,-.15),pcR=(.35,-1,-.15),pkL=(-.10,1,.05),pkR=(.10,1,.05),dL=16,dR=16,puL=0,puR=0,dor=0,mir=(0,0),par=0,cej=0,cejr=0,abre=0,sonrie=0,gesto=0)
def E(**k): return {**BASE,**k}
def orienta(d,ab): # mano: dedos hacia d; ab = hacia donde se abre el abanico (eje y local)
    z=-nrm(d); y=np.asarray(ab,float); y=nrm(y-z*(y@z)); return np.stack([np.cross(y,z),y,z],1)
def mix(a,b,k):
    o={}
    for n in a:
        x,y=a[n],b[n]
        if x is None or y is None: o[n]=y if k>.5 else x
        elif np.ndim(x)==2: M=RG.mezcla({'q':{'r':RG.ieul(np.asarray(x))}},{'q':{'r':RG.ieul(np.asarray(y))}},k); o[n]=RG.eul(M['q']['r'])
        else: r=np.asarray(x,float)+(np.asarray(y,float)-np.asarray(x,float))*k; o[n]=tuple(r) if np.ndim(x) else float(r)
    return o
def pista(t,claves,retraso={}): # claves [(t0,t1,estado)]: transicion suave entre t0 y t1; retraso por canal = solapamiento
    s=dict(claves[0][2])
    for t0,t1,e in claves[1:]:
        if t<=t0: break
        o={}
        for n in s: r=retraso.get(n,0); k=ease(t0+r,t1+r,t); o[n]=mix({n:s[n]},{n:e[n]},k)[n]
        s=o
    return s
def parp(t,ts): return max([sm(-.075,-.01,t-q)*(1-sm(.035,.15,t-q)) for q in ts]+[0.])
DENS=[-.10,-.07,-.045,-.02,.0,.03,.06,.09,.13]
def vivo(s,t,a=1): # respiracion, micro-balanceo y movimientos sacadicos
    s=dict(s); b=sin(t*2*pi*.30); add=lambda n,v:s.__setitem__(n,tuple(np.asarray(s[n],float)+np.asarray(v,float)))
    add('pel',(.006*a*ondul(t*.7,1),.004*a*ondul(t*.6,3),-.002*a*(1+b))); add('pe',(1.3*a*b,.5*a*ondul(t*.6,5),.8*a*ondul(t*.5,7))); add('to',(.4*a*b,0,0)); add('ca',(-.8*a*b+.7*a*ondul(t*.8,2),.6*a*ondul(t*.7,6),1.0*a*ondul(t*.6,8)))
    if s['mLr'] is None: add('mL',(0,.004*ondul(t*.8,3),.003*b))
    if s['mRr'] is None: add('mR',(0,.004*ondul(t*.8,4),.003*b))
    k=np.floor(t*2.3+.4*sin(t)); r=np.random.default_rng(int(k)+5); add('mir',(1.6*(r.random()-.5),1.1*(r.random()-.5))); return s
def noa(s,xy=(0,0),rumbo=90,z=0.): # estado -> pose completa del esqueleto
    P={'root':{'l':[float(xy[0]),float(xy[1]),z],'r':[0,0,rumbo-90]}}; Rr=RG.eul((0,0,rumbo-90)); o=np.array([xy[0],xy[1],z]); w=lambda p:o+Rr@np.asarray(p,float); d=lambda v:Rr@np.asarray(v,float)
    P['pelvis']={'l':list(map(float,s['pel'])),'r':list(s['pr'])}; P['torso']={'r':list(s['to'])}; P['pecho']={'r':list(s['pe'])}; P['cuello']={'r':[.35*q for q in s['ca']]}; P['cabeza']={'r':[.65*a+b for a,b in zip(s['ca'],s['cu'])]}
    for q in'LR':
        r=s['p'+q+'r']; RG.pierna(P,q,w(s['p'+q]),d(s['pk'+q]),Rr@RG.eul((r[0],r[1],r[2]))); P['punta'+q]={'r':[float(np.clip(-r[0]*.62,0,38)) if r[0]<0 else 0,0,0]}
        M=s['m'+q+'r']; RG.brazo(P,q,w(s['m'+q]),d(s['pc'+q]),None if M is None else Rr@np.asarray(M)); 
        if M is None: P['mano'+q]={'r':[8,0,0]}
        x=-1 if q=='L' else 1; c=s['d'+q]
        for k in range(4): P[f'd{q}{k}']={'r':[0,x*(c*(.80+.12*k)),0]}; P[f'e{q}{k}']={'r':[0,x*(c*1.25+4*k),0]}
        P['pulgar'+q]={'r':[26-.2*c,x*(6+.35*c),0]}
        P['ojo'+q]={'r':[s['mir'][1],0,-s['mir'][0]]}; bl=s['par']; P['parp'+q]={'r':[-47*bl+.55*s['mir'][1]*(1-bl)+7*max(s['cej'],0),0,0]}; P['parpi'+q]={'r':[6*bl+.25*s['mir'][1]+5*s['sonrie'],0,0]}; P['ceja'+q]={'l':[x*.031,.0009*s['cej'],.047+.0052*s['cej']-.0018*s['gesto']],'r':[0,x*(-7*s['gesto']+5*s['cejr']),0]}
    P['dorado']={'r':[s['dor'],0,0]}; return P
def expr(s): # estado -> unidades de accion facial
    p=s['par']; return dict(cierraL=p,cierraR=p,cejas=.55*max(s['cej'],0),cejasin=.06+.40*max(s['cejr'],0)+.18*max(s['cej'],0),cejasab=.55*max(s['gesto'],0),abreojos=.75*max(s['cej']-.35,0)*(1-p),entorna=.55*max(s['gesto'],0)*(1-p)+.22*s['sonrie']*(1-p),abre=.42*s['abre'],separa=.55*min(s['abre']*1.6,1)+.12*s['sonrie'],sonrie=.62*s['sonrie'],aletas=.25*s['abre'])
# ------------------------------------------------------------ marcha con apoyos fijos en el suelo
V,PASO,TP=.96,.60,.625     # m/s, longitud y duracion de paso
def pisadas(t0,t1): # (instante, pie, y, x)
    return [(k*TP,'L' if k%2==0 else 'R',k*PASO+.10,-.085 if k%2==0 else .085) for k in range(int(np.floor(t0/TP))-1,int(np.ceil(t1/TP))+1)]
def marcha(t,agua=1):
    s=dict(BASE); f=t/(2*TP); w=2*pi*f; c2=cos(2*w); 
    for q,o in(('L',0),('R',1)):
        n=np.floor((t/TP-o)/2); ts=(2*n+o)*TP; u=(t-ts)/(2*TP); y0=(2*n+o)*PASO+.10; x=-.085 if q=='L' else .085; ap=.60
        if u<ap:
            p=22*(1-sm(0,.10,u)); h=-46*sm(.36,ap,u)**1.4; y,z=y0,.088
            if h<0: a=np.radians(-h); y+=.115+.04-(.155*cos(a)-.0*sin(a))+.055*sin(a)*.0; z=.088+.150*sin(a)-.02*(1-cos(a)); 
            pit=p+h; z+=.040*sin(np.radians(max(p,0)))
        else:
            k=(u-ap)/(1-ap); a=np.radians(46); ya,za=y0+.155*(1-cos(a)),.088+.150*sin(a)-.02*(1-cos(a)); e=k*k*(3-2*k); y=ya+(y0+2*PASO-ya)*(e*.85+k*.15); z=za*(1-e)+(.088+.040*sin(np.radians(22)))*e+(.075+.055*agua)*sin(pi*k)**1.3; pit=-46*(1-sm(0,.55,k))+22*sm(.45,1,k)
        s['p'+q]=(x,y,z); s['p'+q+'r']=(pit,0,5 if q=='L' else -5)
    ly=sin(w); s['pel']=(-.024*cos(w-.35),V*t+.012*sin(2*w+.4),.902-.018*cos(2*w+.25)); s['pr']=(-3,2.6*cos(w-.2),6.5*cos(w)); s['to']=(-5+.8*sin(2*w),-1.6*cos(w-.3),-4.5*cos(w-.15)); s['pe']=(-1.5,-1.0*cos(w-.45),-8*cos(w-.30)); s['ca']=(5+.9*sin(2*w+1),-.8*cos(w),4.5*cos(w-.25))
    for q,x,sg in(('L',-1,-1),('R',1,1)): a=np.radians(21*cos(w-.38)*sg-1); b=.30+.10*cos(w-.9)*sg; s['m'+q]=(x*(.262+.012*sin(w)),V*t+.03+.52*sin(a)+.10*b,1.395-.50*cos(a)+.06*b); s['p'+'c'+q]=(x*.30,-1,-.25); s['d'+q]=20+5*sin(w+x)
    return s
# ------------------------------------------------------------ PIX
def pix(t,l,yaw,tilt=0,roll=0,mir=(0,0),ab=1.,bl=0,al=0,iris=1.,cur=0,brazo=0):
    """ab: apertura de parpados 0..1 | bl: parpadeo | al: orejas alerta 0..1 | cur: curiosidad (ladea) | brazo: despliega el derecho"""
    b=.030*sin(t*2.1)+.010*sin(t*4.7+1); a=np.clip(ab*(1-bl),0,1.25); vb=1.6*sin(t*31)*al; f=4*sin(t*6.1)*(.35+al)
    P={'proot':{'l':[float(l[0]),float(l[1]),float(l[2]+b)],'r':[tilt+2.2*sin(t*1.7),roll+2.2*sin(t*1.3+1)+10*cur,yaw+1.5*sin(t*.9)]},'psup':{'r':[-3+50*a,3*cur,0]},'pinf':{'r':[2-43*a,0,0]},'pojo':{'l':[.022*mir[0],.118-.004*(mir[0]**2+mir[1]**2),.012+.018*mir[1]],'r':[9*mir[1],0,-11*mir[0]]},'iris':{'s':[iris,1,iris],'r':[0,30*sin(t*.8),0]}}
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
