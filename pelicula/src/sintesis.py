"""Biblioteca de sintesis: instrumentos, foley fisico y espacio. 48 kHz estereo.
Si ECO_SONIDOS apunta a una carpeta con efectos (respira.mp3, arena.mp3...), se usan esas tomas; si falta alguna, suena la version sintetizada."""
import os, subprocess
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, lfilter
from scipy.ndimage import maximum_filter1d, uniform_filter1d
SR=48000; rng=np.random.default_rng(21); pi=np.pi
def flt(x,f,k='low',o=2):
    w=np.clip(np.atleast_1d(f)/(SR/2),1e-5,.99); return sosfilt(butter(o,w if len(w)>1 else w[0],k,output='sos'),x,axis=0)
def barrido(x,fc,q=.7,k='low',B=480): # filtro con corte variable fc(n)
    o=np.zeros_like(x); z=None
    for i in range(0,len(x),B):
        f=float(np.clip(fc[min(i,len(fc)-1)],25,SR*.45)); so=butter(2,[f*(1-q*.4)/(SR/2),min(f*(1+q*.6)/(SR/2),.97)],'band',output='sos') if k=='band' else butter(2,f/(SR/2),k,output='sos'); z=np.zeros((so.shape[0],2)+x.shape[1:]) if z is None else z; o[i:i+B],z=sosfilt(so,x[i:i+B],axis=0,zi=z)
    return o
def env(n,a,r,c=1.5):
    e=np.ones(n); a=min(int(a*SR),n); r=min(int(r*SR),n)
    if a: e[:a]*=np.linspace(0,1,a)**c
    if r: e[-r:]*=np.linspace(1,0,r)**c
    return e
q_=lambda d:np.arange(int(d*SR))/SR
ruido=lambda d,c=1:rng.standard_normal((int(d*SR),c)) if c>1 else rng.standard_normal(int(d*SR))
def pan(x,p): a=(np.clip(p,-1,1)+1)*pi/4; return np.stack([x*np.cos(a),x*np.sin(a)],1)
class Pista:
    def __init__(s,T): s.N=int(T*SR); s.seco=np.zeros((s.N,2)); s.env=np.zeros((s.N,2)); s.largo=np.zeros((s.N,2))
    def pon(s,x,at,g=1,rev=0,lar=0):
        if x.ndim==1: x=np.stack([x,x],1)
        i=int(at*SR)
        if i<0: x=x[-i:]; i=0
        n=min(len(x),s.N-i)
        if n>0: s.seco[i:i+n]+=x[:n]*g; s.env[i:i+n]+=x[:n]*g*rev; s.largo[i:i+n]+=x[:n]*g*lar
mtof=lambda m:440*2**((m-69)/12)
# ------------------------------------------------ biblioteca de tomas
_MU={}
def muestra(n,ini=0.,fin=None,vel=1.,a=.008,r=.03,can=1): # trozo de una toma, con velocidad/tono y bordes suaves. None si no existe
    if n not in _MU:
        d=os.environ.get('ECO_SONIDOS',''); f=next((q for e in('wav','mp3','m4a','ogg') if d and os.path.exists(q:=f'{d}/{n}.{e}')),None)
        _MU[n]=None if f is None else np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,np.float32).reshape(-1,2).astype(float)
    x=_MU[n]
    if x is None: return None
    x=x[int(ini*SR):None if fin is None else int(fin*SR)]; x=x if can==2 else x.mean(1)
    if vel!=1: i=np.arange(0,len(x)-1,vel); x=np.stack([np.interp(i,np.arange(len(x)),x[:,c]) for c in(0,1)],1) if can==2 else np.interp(i,np.arange(len(x)),x)
    e=env(len(x),a,r); return x*(e if can==1 else e[:,None])
def nivel(x,db): m=np.abs(x); u=x[m>.05*m.max()] if m.max()>0 else x; return x*10**(db/20)/max(np.sqrt((u**2).mean()),1e-9) # iguala el volumen medio de la parte sonora
# ------------------------------------------------ instrumentos
def cuerda(m,d,a=2.,r=2.,br=1500,det=.10,nv=8,exp_=0):
    q=q_(d); n=len(q); o=np.zeros((n,2))
    for v in range(nv):
        f=mtof(m+rng.normal()*det); vib=1+.003*np.sin(2*pi*(4.6+rng.random()*1.2)*q+rng.random()*6)*np.minimum(q/1.5,1); ph=np.cumsum(f*vib)/SR+rng.random(); s=np.zeros(n)
        for h in range(1,16):
            if f*h>9500: break
            s+=np.sin(2*pi*h*ph)/h**1.22
        o+=pan((s+flt(ruido(d),[2000,6000],'band',1)*.03)/nv**.5,rng.uniform(-.85,.85))
    e=env(n,a,r)*(1+exp_*(q/d)**2); return flt(o,br)*e[:,None]
VOC=dict(a=((730,90,1),(1090,110,.5),(2440,170,.22)),o=((500,70,1),(850,90,.45),(2400,160,.12)),u=((325,55,1),(700,80,.28),(2530,170,.06)),i=((290,50,1),(2050,140,.30),(2960,200,.18)))
def coro(m,d,a=2,r=2,voc=('u','a'),nv=7):
    q=q_(d); n=len(q); o=np.zeros((n,2)); k=np.clip(q/d,0,1)
    for v in range(nv):
        f=mtof(m+rng.normal()*.11); ph=np.cumsum(f*(1+.0055*np.sin(2*pi*(5+rng.random())*q+rng.random()*6)*np.minimum(q,1)))/SR; s=np.zeros(n)
        for h in range(1,28):
            fh=f*h
            if fh>5200: break
            A=[sum(g*np.exp(-((fh-c)/b/1.6)**2) for c,b,g in VOC[x]) for x in voc]; s+=np.sin(2*pi*h*ph+rng.random()*6)*(A[0]*(1-k)+A[1]*k+.03/h)
        o+=pan(s,rng.uniform(-.95,.95))
    return (o+flt(ruido(d,2),[900,4000],'band',1)*.05)*env(n,a,r)[:,None]*.30
def sub(m,d,a=.5,r=1): q=q_(d); f=mtof(m); return (np.sin(2*pi*f*q)+.34*np.sin(4*pi*f*q+.4)+.12*np.sin(6*pi*f*q))*env(len(q),a,r)
def cristal(m,d=3.,g=1,p=0,idx=1.7,ra=3.51): q=q_(d); f=mtof(m); return pan((np.sin(2*pi*f*q+idx*np.exp(-q*3)*np.sin(2*pi*f*ra*q))+.35*np.sin(2*pi*f*2.003*q)*np.exp(-q*3))*np.exp(-q*2.2)*np.minimum(q/.004,1)*g,p)
def arpa(m,d=2.2,g=1,p=0): # cuerda pulsada Karplus-Strong
    f=mtof(m); L=int(SR/f); x=np.zeros(int(d*SR)); x[:L]=flt(rng.uniform(-1,1,L),5200); b=np.zeros(L+2); b[0]=1; a=np.zeros(L+2); a[0]=1; a[L]=-.4985; a[L+1]=-.4985; return pan(lfilter([1],a,x)*env(len(x),.001,.3)*g,p)
def braam(m,d,g=1):
    q=q_(d); n=len(q); o=np.zeros((n,2))
    for mm,aa in((m,1),(m+12,.8),(m+19,.42),(m+24,.30),(m-12,.7)):
        for v in range(5): f=mtof(mm+rng.normal()*.09); o+=pan((2*((f*q*(1-.004*np.exp(-q*5))+rng.random())%1)-1)*aa*.2,rng.uniform(-.7,.7))
    return np.tanh(barrido(o,300+3600*np.exp(-q*2.4)*np.minimum(q/.05,1))*2.4*g)*(np.minimum(q/.035,1)*np.exp(-q*2.3/d))[:,None]*.62
def impacto(g=1,d=4.,f0=95,f1=27): q=q_(d); k=np.sin(2*pi*np.cumsum(f1+(f0-f1)*np.exp(-q*11))/SR)*np.exp(-q*1.7); return np.tanh((k*1.25+flt(ruido(d),2600)*np.exp(-q*24)*.7+flt(ruido(d),190)*np.exp(-q*1.25)*1.6)*1.25)*g
def riser(d,f0,f1,g=1): q=q_(d); u=q/d; o=barrido(ruido(d,2),180*(7500/180)**u,.7,'band'); f=f0*(f1/f0)**(u**1.5); tn=sum(np.sin(2*pi*np.cumsum(f*k)/SR+k)/k for k in(1,1.5,2,3)); return (o*1.1+np.stack([tn,tn],1)*.16)*(u**2.3)[:,None]*g
def shepard(d,sube=1,g=1): # ascenso infinito
    q=q_(d); o=np.zeros(len(q))
    for k in range(8): x=(k+sube*q*.22)%8; f=36*2**x; o+=np.sin(2*pi*np.cumsum(f)/SR)*np.exp(-((x-4)/1.7)**2)
    return o*g
def duduk(notas,g=1.): # melodia ligada con soplo: [(nota,inicio,dur)], inicio relativo. El tono se desliza, el vibrato entra tarde y cada nota respira
    d=max(a+b for _,a,b in notas)+.5; q=q_(d); m=np.full(len(q),float(notas[0][0])); am=np.zeros(len(q)); vi=np.zeros(len(q))
    for k,(n,a,b) in enumerate(notas):
        i=int(a*SR); m[i:]=n; u=q-a; e=np.clip(u/.11,0,1)**1.3*np.clip((b+.14-u)/.24,0,1)**1.2*(.80+.20*np.sin(pi*np.clip(u/b,0,1))); am=np.maximum(am,e*(u>0)); vi=np.where((u>0)&(u<b+.2),np.clip((u-.32)*1.8,0,1),vi)
    m=flt(m-m[0],7,'low',1)+m[0]; m=m-.32*np.exp(-q*13)+.16*vi*np.sin(2*pi*np.cumsum(4.7+.4*np.sin(q*1.3))/SR); f=mtof(m); ph=2*pi*np.cumsum(f)/SR; s=np.zeros(len(q))
    for h in range(1,15): fh=f*h; s+=np.sin(h*ph+.35*h)*(np.exp(-((fh-520)/300)**2)+.62*np.exp(-((fh-1180)/340)**2)+.22*np.exp(-((fh-2700)/600)**2)+.10/h)
    so=flt(ruido(d),[500,3800],'band',1)*(.055+.05*np.exp(-q*9)); return np.tanh((s*.62*am+so*am**.7)*1.1)*g
# ------------------------------------------------ foley fisico
def granos(d,dens,f0=1500,f1=9000,nb=10,bw=.30): # polvo de impactos diminutos (arena, grava, crepitar): cada grano hace sonar una resonancia breve. dens: granos por segundo, fija o en funcion del tiempo
    q=q_(d); n=len(q); p=np.broadcast_to(np.asarray(dens(q) if callable(dens) else dens,float),(n,))/SR/nb; o=np.zeros(n)
    for k in range(nb): f=min(f0*(f1/f0)**((k+rng.random())/nb),SR*.45); e=(rng.random(n)<p)*rng.standard_normal(n)*rng.random(n)**2; r=np.exp(-pi*bw*f/SR); o+=lfilter([1-r*r],[1,-2*r*np.cos(2*pi*f/SR),r*r],e)*(f0/f)**.2
    return o
def modos(d,fs,dc,exc=None): # cuerpo resonante: fs frecuencias, dc caidas (1/s). exc: excitacion; sin ella, un golpe
    q=q_(d); o=np.zeros(len(q))
    for f,a in zip(fs,np.broadcast_to(dc,(len(fs),))):
        if exc is None: o+=np.sin(2*pi*f*q+f)*np.exp(-q*a)/(1+f/600)**.5
        else: r=np.exp(-a/SR); o+=lfilter([1-r],[1,-2*r*np.cos(2*pi*f/SR),r*r],exc)*2/(1+f/600)**.5
    return o
def piedra(d,vel,g=1.,gr=1.): # moles que rozan: agarre y resbalon irregulares sobre un cuerpo enorme. vel(q): velocidad 0..1
    q=q_(d); v=np.clip(vel(q),0,1); fr=5+26*v; ph=np.cumsum(fr*(1+.35*flt(ruido(d),5)*40))/SR; e=np.diff(np.floor(ph),prepend=0)*rng.uniform(.3,1.,len(q))*v; e=lfilter([1],[1,-.86],e); cu=modos(d,(47,63,88,121,167,233,318,451,640,905),(17,19,23,28,34,44,58,75,100,130),e*4.6+ruido(d)*.012*v)
    return np.tanh((cu*.9+flt(ruido(d),120)*v*2.2+flt(granos(d,lambda q:900*np.clip(vel(q),0,1)*gr,500,4200,8,.5),[350,5200],'band',1)*.55)*.9)*g
def cerrojo(g=1.,p=0,to=1.): # bloqueo pesado de piedra y metal
    d=1.9; q=q_(d); return pan(np.tanh((modos(d,np.array((52,83,131,207,322,498,771,1160,1790))*to,(3.4,4,5,6,8,11,15,21,30))*.55+impacto(.8,d,86,30)*.8+flt(ruido(d),[900,6000],'band',1)*np.exp(-q*70)*.7+granos(d,lambda q:700*np.exp(-q*8),700,5000,6)*.5)*.9),p)*g
def bota(g=1.,p=0,sua=1.): # bota pesada en arena seca: talon, planta que compacta el suelo y puntera que lo arrastra al despegar
    d=1.02; q=q_(d); ta=np.exp(-((q-.022)/.014)**2); pl=np.clip((q-.035)/.05,0,1)*np.exp(-np.maximum(q-.10,0)/.060); pu=np.exp(-((q-.71)/.065)**2)*.42
    x=np.sin(2*pi*np.cumsum(46+52*np.exp(-q*26))/SR)*np.exp(-q*19)*np.minimum(q/.004,1)*.46*sua; x+=flt(ruido(d),[150,820],'band',1)*(ta*.60+pl*.95)*1.25+flt(ruido(d),[900,3600],'band',1)*(ta*.42+pl*.46+pu*.40)*1.25
    x+=flt(granos(d,lambda q:7000*(np.exp(-((q-.024)/.02)**2)+np.clip((q-.03)/.04,0,1)*np.exp(-np.maximum(q-.10,0)/.085)*1.2+.55*np.exp(-((q-.72)/.085)**2)+.10*np.exp(-np.maximum(q-.15,0)/.22)*(q>.15)),1300,9500,12),700,'high')*2.1; return pan(np.tanh(x)*g*np.minimum((d-q)/.05,1),p)
def viento(T,int_,sem=1,arena_=None): # viento con cuerpo, silbido que sube y baja y arena fina. int_(t) 0..1
    q=q_(T); r=np.random.default_rng(sem); L=lambda f:np.interp(q*f,np.arange(int(T*f)+4),r.random(int(T*f)+4)); I=np.clip(int_(q),0,2); g1=.35+.65*L(.55)*(.6+.4*L(1.9)); g2=L(.8)*.6+L(2.3)*.4; o=np.zeros((len(q),2))
    for c in(0,1): w=r.standard_normal(len(q)); o[:,c]=flt(flt(w,300),45,'high')*g1*.85+barrido(w,240+520*g2*g1+60*np.sin(q*(1.1+.2*c)),.55,'band')*g2*.62+barrido(r.standard_normal(len(q)),520+760*g1*g2,.16,'band')*(g2**2)*1.5
    ar=(np.clip(arena_(q),0,2) if arena_ else np.clip(g2*1.3-.25,0,1)); h=flt(np.stack([r.standard_normal(len(q)) for _ in(0,1)],1),[2800,9000],'band',1)*.13; h+=np.stack([granos(T,lambda q:np.interp(q,np.linspace(0,T,len(ar)),ar)*900,2200,11000,8) for _ in(0,1)],1)*.40; return o*I[:,None]+h*(ar*I)[:,None]
def dice(voc,d,g=1.): # un susurro hecho de viento: ruido que pasa por la forma de unas vocales, p. ej. 'oa'
    q=q_(d); u=q/d*(len(voc)-1); o=np.zeros(len(q)); w=ruido(d)
    for j in range(3):
        F=np.interp(u,range(len(voc)),[VOC[v][j][0]*1.12 for v in voc]); A=np.interp(u,range(len(voc)),[VOC[v][j][2] for v in voc]); o+=barrido(w,F,.22,'band',240)*A*(1.,1.3,1.6)[j]
    return o*np.sin(pi*np.clip(q/d,0,1))**1.2*g
def plasma(d,f,g=1.,sem=0): # energia viva: ruido que gira por un peine de retardo variable, zumbido inestable y brillo
    q=q_(d); fr=np.broadcast_to(np.asarray(f(q) if callable(f) else f,float),(len(q),)); o=np.zeros((len(q),2))
    for c in(0,1):
        w=flt(ruido(d),[160,7000],'band',1); de=.0011+.0009*np.sin(2*pi*(.23+.05*c)*q+c*2+sem)+.0005*np.sin(2*pi*.71*q+c); i=np.arange(len(q)); w=w+.82*np.interp(i-de*SR,i,w,left=0)-.45*np.interp(i-2.1*de*SR,i,w,left=0); ph=2*pi*np.cumsum(fr*(1+.004*c+.012*np.sin(2*pi*5.3*q+c)))/SR; o[:,c]=np.tanh((np.sin(ph)+.6*np.sin(1.498*ph+1)+.4*np.sin(2.01*ph)+.28*np.sin(3.97*ph))*(1.1+.7*np.sin(2*pi*26*q+3*np.sin(q*5))))*.55+w*.42
    return o*g
def dobla(x,f0,f1=None,k='low',B=480): return barrido(x,np.linspace(f0,f0 if f1 is None else f1,len(x)),.7,k,B)
def burbuja(f,g=1,sube=.25): # Minnaert: seno amortiguado cuyo tono sube al salir
    dc=.13*f**.5+.0072*f**1.05*.12; d=min(6/dc,.25); q=q_(d); return np.sin(2*pi*np.cumsum(f*(1+sube*q*18*(q<.12)))/SR)*np.exp(-q*dc*2.2)*np.minimum(q/.0008,1)*g
def nube(d,n,f0=350,f1=3800,g=1,forma=lambda u:np.exp(-u*5),ancho=.7): # nube de burbujas
    o=np.zeros((int((d+.3)*SR),2)); w=forma(np.linspace(0,1,200)); w/=w.sum()
    for _ in range(n): u=rng.choice(200,p=w)/200; f=f0*(f1/f0)**(rng.random()**1.25); b=pan(burbuja(f,(f0/f)**.45*(.25+.75*rng.random()**2),rng.uniform(.05,.6)),rng.uniform(-ancho,ancho)); i=int(u*d*SR); o[i:i+len(b)]+=b
    return o*g
def chapoteo(g=1,tam=1.,p=0): # pisada en agua somera: golpe + corona + burbujas + gotas que caen
    d=.95*tam**.4; q=q_(d); o=np.zeros((int((d+.3)*SR),2)); golpe=np.sin(2*pi*np.cumsum(120*np.exp(-q*16)+52)/SR)*np.exp(-q*19)*.55; cor=flt(ruido(d),[700,5200],'band',1)*(np.exp(-((q-.035)/.030)**2)+.42*np.exp(-np.maximum(q-.06,0)*9)*(q>.05))*.42; bris=flt(ruido(d),5200,'high')*np.exp(-np.maximum(q-.05,0)*7)*np.minimum(q/.05,1)*.11; o[:len(q)]+=pan(golpe+cor+bris,p)
    b=nube(.55*tam**.5,int(70*tam),280/tam**.3,3600,.20,lambda u:np.exp(-((u-.12)/.16)**2)+.25*np.exp(-u*2.5),.35); o[:len(b)]+=b[:len(o)]; dr=nube(.8,int(16*tam),900,5200,.12,lambda u:np.clip(u*3-.6,0,1)*np.exp(-u*1.5),.6); n=min(len(dr),len(o)); o[:n]+=dr[:n]; return o*g
def salida(g=1,p=0): # el pie abandona el agua: succion y goteo
    d=.42; q=q_(d); x=barrido(ruido(d),300+1500*(q/d)**1.4,.9,'band')*np.sin(pi*np.minimum(q/d,1))**1.5*.35; o=pan(x,p); b=nube(.35,18,500,4200,.10,lambda u:.3+u,.4); n=min(len(b),len(o)); o[:n]+=b[:n]; return o*g
def gota(m=None,g=1,p=0): f=mtof(m) if m else rng.uniform(700,2400); x=np.concatenate([burbuja(f*.8,.35,.1),np.zeros(int(.03*SR)),burbuja(f,1,.35)]); return pan(x*g,p)
def tela(d,g=1,p=0,den=60): # roce de tejido tecnico: granos cortos filtrados
    o=np.zeros(int(d*SR)+3000); 
    for _ in range(int(den*d)): l=int(rng.uniform(.004,.030)*SR); f=rng.uniform(900,4200); x=flt(rng.standard_normal(l),[f*.6,f*1.7],'band',1)*np.hanning(l)*rng.random()**1.6; i=rng.integers(0,int(d*SR)); o[i:i+l]+=x
    q=np.arange(len(o))/SR; return pan(o*np.sin(pi*np.clip(q/d,0,1))**.7*g,p)
def metal(fs,d=.5,g=1,p=0,dc=16): q=q_(d); return pan(sum(np.sin(2*pi*f*q+k)*np.exp(-q*(dc+k*7))/(1+k*.5) for k,f in enumerate(fs))*g+flt(ruido(d),3000,'high')*np.exp(-q*240)*g*.8,p)
clic=lambda g=1,p=0:metal((2350,3910,5480,7620),.12,g*.5,p,70)
def servo(d,f0,f1,g=1,p=0): # motor pequeno con engranajes
    q=q_(d); u=q/d; v=np.minimum(np.minimum(u*9,(1-u)*7),1); f=f0+(f1-f0)*np.sin(pi*np.clip(u,0,1))**.5*v; ph=2*pi*np.cumsum(f)/SR; x=np.tanh(1.6*(np.sin(ph)+.55*np.sin(2.01*ph)+.42*np.sin(5.03*ph+.6*np.sin(ph*.25))+.22*np.sin(11.*ph)))*.30+flt(ruido(d),[1800,6500],'band',1)*(.10+.06*np.sin(ph*.5)); return pan(x*v*(1+.15*np.sin(2*pi*13*q))*g,p)
def fuga(d,g=1,p=0): q=q_(d); return pan(flt(ruido(d),3200,'high')*np.exp(-q*5/d)*np.minimum(q/.006,1)*g+flt(ruido(d),[600,1700],'band',1)*np.exp(-q*8/d)*g*.4,p)
def aliento(d,entra,g=1): # respiracion con resonancia de casco
    q=q_(d); u=q/d; e=np.sin(pi*u**(.75 if entra else .55))**1.6; x=ruido(d); y=flt(x,[(1100 if entra else 420),(3600 if entra else 1500)],'band',1)*.8+flt(x,[(480 if entra else 260),(760 if entra else 520)],'band',2)*.55; y=y*e*(1+.18*flt(ruido(d),18)*9); c=int(.0021*SR); z=y.copy(); z[c:]+=.38*y[:-c]; z[2*c:]+=.16*y[:-2*c]; return z*g
def latido(g=1): return np.concatenate([impacto(g,.26,74,40),impacto(g*.62,.34,64,36)])
def voz_pix(notas,g=1,p=0): # [(f0,f1,dur,vocal)]: chirrido vocal con formantes y FM
    o=[]
    for f0,f1,d,vo in notas:
        q=q_(d); u=q/d; f=f0*(f1/f0)**(u**.8)*(1+.018*np.sin(2*pi*28*q)*u); ph=2*pi*np.cumsum(f)/SR; s=sum(np.sin(h*ph+.8*np.sin(ph*.5)*(h==1))*(.10/h+sum(a*np.exp(-((f*h-c*1.55)/(b*3.2))**2) for c,b,a in VOC[vo])) for h in range(1,9)); s+=.25*np.sin(2.76*ph)*np.exp(-u*3); o+=[np.tanh(s*1.4)*np.sin(pi*u)**.45,np.zeros(int(.016*SR))]
    return pan(np.concatenate(o)*g*.5,p)
def canto(d,m0,m1,m2,g=1): # criatura colosal: glissando con formantes y temblor
    q=q_(d); u=q/d; m=np.interp(u,[0,.28,.62,1],[m0,m1,m1-.6,m2])+.22*np.sin(2*pi*3.1*q)*u; f=mtof(m); ph=2*pi*np.cumsum(f)/SR; k=.5+.5*np.sin(2*pi*.45*q); s=np.zeros(len(q))
    for h in range(1,16): s+=np.sin(h*ph+.5*np.sin(ph*.5))*(np.exp(-((f*h-(380+420*k))/170)**2)+.45*np.exp(-((f*h-(1100+300*k))/240)**2)+.25/h**1.4)
    return (s*.4+flt(ruido(d),[300,1400],'band',1)*.05)*np.sin(pi*u)**.8*g
def buzz(d,g=1): q=q_(d); x=np.sign(np.sin(2*pi*100*q))*.3+np.sin(2*pi*100*q)*.4+.25*np.sin(2*pi*200*q+1)+flt(ruido(d),[2500,8000],'band',1)*.35*(np.sin(2*pi*100*q)>.6); return flt(x,6000)*g
# ------------------------------------------------ espacio y master
def chispa(g=1,p=0,d=.28,gr=1.): # arco electrico: chasquido, crepitar irregular y zumbido que se apaga
    q=q_(d); n=len(q); k=(rng.random(n)<.0022*np.exp(-q*9)+.0002)*rng.uniform(-1,1,n); cr=np.convolve(k,np.exp(-np.arange(220)/28.)*np.sin(np.arange(220)*.9))[:n]; x=flt(ruido(d),[1400,9000],'band',1)*(np.exp(-q*70)*1.1+.16*np.exp(-q*14))+cr*1.5+np.sign(np.sin(2*pi*118*q))*np.exp(-q*17)*.13+np.sin(2*pi*np.cumsum(60+90*np.exp(-q*40))/SR)*np.exp(-q*26)*.5*gr; return pan(np.tanh(x*1.3)*np.minimum(q/.0006,1)*np.minimum((d-q)/.02,1),p)*g
def arcos(pon,ini,t0,t1,fz,mundo0=0.,sem=1000,rt0=5.,rt1=7.,na=8,g=.2,umbral=.72): # mismos instantes que los rayos dibujados en marte.py
    h2=lambda x,y:(np.sin(x*127.1+y*311.7)*43758.5453)%1.
    for i in range(na):
        rt=rt0+rt1*h2(i,1); k=int(np.floor((mundo0+t0)*rt+h2(i,2)*9))
        while True:
            at=(k-h2(i,2)*9)/rt-mundo0
            if at>t1: break
            r=np.random.default_rng(sem*i+k); r.random(); a=r.random()*2*pi
            if at>=t0 and fz(at)>.03 and r.random()<umbral*.55: f=fz(at); pon(chispa(1,.75*np.cos(a),.16+.22*rng.random(),rng.random()),ini+at,g*f*(.35+.65*rng.random()),.28,.1)
            k+=1
def reverb(src,rt=((250,3.0),(1000,2.6),(4000,1.7),(9000,.8)),pre=.022,d=4.,sem=5):
    r=np.random.default_rng(sem); n=int(d*SR); q=np.arange(n)/SR; ir=np.zeros((n,2)); lo=40
    for f,t in rt: b=r.standard_normal((n,2)); ir+=flt(b,[lo,f],'band',1)*np.exp(-6.9*q/t)[:,None]; lo=f*.9
    ir*=np.minimum(q/.030,1)[:,None]
    for k in range(9): i=int((.007+.052*r.random())*SR); ir[i]+=r.uniform(-1,1,2)*7*(1-k*.08)
    ir/=np.sqrt((ir**2).sum(0)); o=np.stack([fftconvolve(src[:,c],ir[:,c])[:len(src)] for c in(0,1)],1); p=int(pre*SR); return np.concatenate([np.zeros((p,2)),o[:-p]])
def master(mix,aut=None,obj=-14.):
    mix=flt(mix,24,'high'); mix=mix-.45*flt(mix,75,'low',1)+.22*flt(mix,[1200,5000],'band',1)
    if aut is not None: mix=mix*(10**(aut/20))[:,None]
    e=np.sqrt(flt((mix**2).mean(1),6,'low',1).clip(1e-9)); ref=np.percentile(e,97); thr=ref*.62; mix=mix*np.where(e>thr,(thr/e)**.35,1)[:,None]
    def lim(x): pk=np.abs(x).max(1); w=int(.004*SR); g=np.minimum(1,.80/np.maximum(maximum_filter1d(pk,2*w+1),1e-6)); return np.clip(x*uniform_filter1d(g,2*w+1)[:,None],-.82,.82)
    def lufs(x): # K-weighting aproximado con puerta
        y=flt(x,38,'high')+.58*flt(x,1500,'high',1); b=int(.4*SR); p=np.array([(y[i:i+b]**2).mean(0).sum() for i in range(0,len(y)-b,b//4)]); l=-.691+10*np.log10(p+1e-12); p=p[l>-70]; l=l[l>-70]; g=10*np.log10(p.mean())-.691-10; return -.691+10*np.log10(p[l>g].mean())
    g=1.
    for _ in range(4): o=lim(mix*g); g*=10**((obj-lufs(o))/20)
    o=lim(mix*g); return o,lufs(o)
