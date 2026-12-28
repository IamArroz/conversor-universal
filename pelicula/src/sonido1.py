"""ECO cap. 1 «La senal» — musica y efectos sincronizados con planos1v (pisadas, visor, rayos e impacto reales).
   python sonido1.py musica.wav efectos.wav     (dos pistas sin comprimir; la voz y la mezcla final se hacen en narrador.py)"""
import sys, soundfile as sf
from sintesis import *
import planos1v as PL, marte as MT
T=50.; X=Pista(T); M=Pista(T); N=X.N; t=np.arange(N)/SR; I=PL.INI; pon=X.pon; mus=M.pon; D=38; TP=PL.TP
C=lambda p,q=t:np.interp(q,[a[0] for a in p],[a[1] for a in p])
def lento(f,s): r=np.random.default_rng(s); k=int(T*f)+4; return np.interp(t*f,np.arange(k),r.random(k))
def donde(n,tt,p): # paneo y ganancia de un punto del mundo visto desde la camara
    s=PL.FN[n](tt)['cam']; x,y,z=PL.proj(s,2,1,p); d=float(np.linalg.norm(np.asarray(p)-s['pos'])); return float(np.clip((x-1)*.8 if z>0 else 0,-.85,.85)),1/(1+.16*max(d-1.5,0))
def st(x,p): an=(np.clip(p,-1,1)+1)*pi/4; return np.stack([x*np.cos(an),x*np.sin(an)],1)
# ================================================================ ESCENA 1: Marte desde la orbita. El meteorito entra en 1,30 s y toca el suelo en 5,55 s
T0,TI=MT.T0,MT.TI
q=q_(TI-T0); u=q/(TI-T0); K=np.linspace(0,1,60); PX=[]; AL=[]
for k in K: P=MT.meteoro_en(PL,T0+k*(TI-T0))[0]; PX.append(PL.proj(PL.S1(T0+k*(TI-T0))['cam'],2,1,P)[0]-1); AL.append(np.linalg.norm(P)-1)
px=np.interp(u,K,PX)*.8; roce=np.interp(u,K,[1-PL.sm(.030,.098,float(a)) for a in AL]) # roce con el aire: lo mismo que enciende la estela
ag=lambda f,s:1+.8*flt(np.random.default_rng(s).standard_normal(len(q)),f)*np.sqrt(SR/f)*.35
pon(np.sin(2*pi*np.cumsum(46-7*u+1.5*np.sin(q*9))/SR)*u**1.6*(.55+.45*roce),T0,.30)                               # presion grave que se acerca
pon(st(dobla(ruido(q[-1]+1/SR)[:len(q)],70,330)*u**1.8*ag(9,3)*1.5,px),T0,.55,.25,.1)                              # rugido lejano
pon(st(barrido(ruido(q[-1]+1/SR)[:len(q)],260+1500*roce**1.5-250*u,.8,'band')*roce**1.4*ag(17,4),px),T0,.36,.2)    # la estela arde
pon(st(granos(q[-1]+1/SR,lambda z:1400*np.interp(z,q,roce)**2,900,7000,8)[:len(q)]*roce,px),T0,.50,.2)             # chasquidos de roca al rojo
x=muestra('meteoro'); 
if x is not None: n_=min(len(x),len(q)); y=np.zeros(len(q)); y[-n_:]=nivel(x[-n_:],-16)*np.linspace(0,1,n_)**1.2; pon(st(y,px),T0,.9,.15)
def explosion(g=1.,p=0.): # golpe seco, onda de presion, cuerpo que se apaga, piedras y trueno que rueda
    d=6.; q=q_(d); gr=np.sin(2*pi*np.cumsum(34+140*np.exp(-q*12)+46*np.exp(-q*3.2))/SR)*np.exp(-q*1.9); cu=barrido(ruido(d),170+3600*np.exp(-q*6.)+700*np.exp(-q*1.3),.7)*(np.exp(-q*3.6)*1.2+.42*np.exp(-q*1.0)); ch=flt(ruido(d),[1400,9500],'band',1)*(np.exp(-q*80)*1.9+np.exp(-q*14)*.62+.10*np.exp(-q*3))
    ro=1+.75*flt(ruido(d),3.2)*62; tr=flt(ruido(d),[45,260],'band',1)*np.clip(q/.35,0,1)*np.exp(-q*.62)*ro*3.0; pi_=granos(d,lambda q:1500*np.exp(-np.maximum(q-.12,0)*1.9)*(q>.05),350,4200,10,.6)
    return pan(np.tanh((gr*1.05+cu*1.7+ch+tr*.60+pi_*.95)*1.35)*np.minimum(q/.0012,1)*np.minimum((d-q)/1.2,1),p)*g
PI=float(px[-1]); pon(explosion(1.,PI*.6),TI,1.0,.22,.30)
x=muestra('explosion')
if x is not None: k=int(np.argmax(np.abs(x)>.25*np.abs(x).max())); y=x[max(k-60,0):]; y=y*env(len(y),.001,.8); pon(st(nivel(y,-13),PI*.6),TI-60/SR,1.,.15,.2)
q=q_(1.5); pon(st(barrido(ruido(1.5),300+2300*np.exp(-q*2.2),.6,'band')*np.sin(pi*np.clip(q/1.5,0,1))**1.4*np.exp(-q*.8),np.linspace(PI,-PI,len(q))),TI+.10,.30,.3)     # la onda corre por la superficie
for a,g in((.42,.20),(.71,.13),(1.06,.08)): pon(pan(impacto(1.,1.6,70,30),PI),TI+a,g,.3,.2)                                    # rocas que caen de vuelta
# el eco de ese trueno sigue bajo el viento de la escena 2
q=q_(4.2); pon(flt(ruido(4.2,2),95)*(np.exp(-q*.75)*(1+.6*flt(ruido(4.2),2.5)*60))[:,None],6.6,.85)
mus(sub(D-12,7.2,3,1.2),0,.26); mus(cuerda(D,TI+.02,3.2,.02,700),0,.085,.3,.4)
for m,at in((D+7,1.4),(D+12,2.4),(D+16,3.5),(D+19,4.2),(D+26,4.8)): mus(cuerda(m,TI+.02-at,min(1.8,(TI-at)*.7),.02,1800),at,.062,.4,.6)                       # el amanecer se abre... y la explosion lo corta
for m,at in((86,.9),(81,2.3),(89,3.6)): mus(cristal(m,3.2,.09,rng.uniform(-.7,.7)),at,1,.6,.9)
mus(cuerda(D+44,2.6,.02,2.3,6500,.25),TI+.05,.016,.4,.9)                                                                        # pitido que queda en el aire
# ================================================================ VIENTO DE MARTE (escenas 2 a 8), con rafagas de arena que cruzan
iv=[(0,0),(6.7,0),(7.05,1.),(13.95,.95),(14.05,.62),(19.45,.66),(19.55,.26),(24.95,.30),(25.05,.62),(32,.72),(38.95,.85),(39.05,.26),(42.5,.30),(43.5,.40),(43.7,1.1),(46.45,1.3),(46.52,0),(50,0)]
gus=((7.3,2.7,.8),(10.9,2.8,.7),(14.5,2.5,1.),(17.3,2.1,.8),(25.3,3.1,.6),(33.0,3.0,.5),(44.0,2.4,1.6)); ga=np.zeros(N)
for at,d,g in gus: ga+=g*np.sin(pi*np.clip((t-at)/d,0,1))**2
w=viento(T,lambda q:C(iv,q),11,lambda q:.22+.45*lento(.7,31)**2+.9*ga); vi=muestra('viento',can=2)
if vi is not None: r_=int(np.ceil(N/len(vi)))+1; f=int(.5*SR); y=np.zeros((N+len(vi)*2,2)); e=env(len(vi),.5,.5,1.)[:,None]; [y.__setitem__(slice(k*(len(vi)-f),k*(len(vi)-f)+len(vi)),y[k*(len(vi)-f):k*(len(vi)-f)+len(vi)]+vi*e) for k in range(r_) if k*(len(vi)-f)+len(vi)<=len(y)]; w=w*.55+nivel(y[:N],-19)*C(iv)[:,None]*1.0
pon(w,0,.50,.03)
for k,(at,d,g) in enumerate(gus): q=q_(d); u=q/d; e=np.sin(pi*u)**2; x=barrido(ruido(d),420+900*np.sin(pi*u)**1.5+160*np.sin(2*pi*1.7*q),.7,'band')*e+flt(ruido(d),5200,'high')*e**2*.16+granos(d,lambda z:2600*np.sin(pi*np.clip(z/d,0,1))**3,2500,11000,8)*.55; pon(st(x,np.interp(u,[0,1],[-.85,.85])*(-1)**k),at,.13*g,.10)
# ================================================================ PASOS REALES: talon, planta y puntera; el suelo cede y el traje acompana
AR=[(k,m) for k in range(12) if (m:=muestra(f'arena_{k}')) is not None]
def paso(g,p,fu,lejos=0.):
    x=bota(1.,p,fu); 
    if AR: m=AR[rng.integers(len(AR))][1]; v=rng.uniform(.94,1.06); y=np.interp(np.arange(0,len(m)-1,v),np.arange(len(m)),m); y=pan(nivel(y,-15),p); n=max(len(x),len(y)); z=np.zeros((n,2)); z[:len(x)]+=x*.55; z[:len(y)]+=y; x=z
    return (flt(x,16000/(1+lejos/5),'low',1) if lejos>4 else x)*g
def marcha_son(n,A,g):
    for at,pie,xy,fu in A:
        tt=min(max(at,.01),PL.DUR[n]-.02); s=PL.FN[n](tt); w_=PL.RG.mundo(s['noa'],'pie'+pie)[1]; p,gg=donde(n,tt,w_); d=float(np.linalg.norm(np.asarray(w_)-s['cam']['pos'])); gg=gg**.8
        pon(paso(.9+.2*rng.random(),p,fu,d),I[n]+at-.012,g*gg*(.45+.55*fu),.08); pon(tela(.36,.8,p*.6,90),I[n]+at+.18,.30*g*gg); pon(metal((640+90*rng.random(),1180,2050,3300),.14,.06,p*.5,42),I[n]+at+.03,.9*g*gg*fu,.15); pon(tela(.16,.7,p*.5,140),I[n]+at+.02,.20*g*gg*fu)
reg=lambda n,off:[(q0-off,pie,None,1.) for q0,pie,y,x in PL.pisadas(0,off+PL.DUR[n]+1) if -.02<q0-off<PL.DUR[n]-.05]
marcha_son('S2',reg('S2',4*TP),1.05); marcha_son('S3',reg('S3',PL.OF3),.80)
marcha_son('S6',[(.012,'L',None,1.),(TP,'R',None,1.),(2.06*TP,'L',None,.62),(3.16*TP,'R',None,.34)],.95)      # frena en dos pasos
# ================================================================ NOA: respiracion y traje
RE=[(muestra('respira',a,b),e) for a,b,e in((.18,1.62,1),(1.74,3.52,0),(4.38,5.60,1),(5.86,7.22,0),(7.74,8.92,1),(9.10,10.34,0))] if muestra('respira') is not None else []
RE=[(nivel(flt(x,120,'high'),-21 if e else -19),e) for x,e in RE]
def respira(at,g=1.,prisa=1.): # un ciclo: entra y sale
    if RE: k=rng.integers(3); a,b=RE[2*k][0],RE[2*k+1][0]; v=prisa*rng.uniform(.97,1.04); r_=lambda x:np.interp(np.arange(0,len(x)-1,v),np.arange(len(x)),x); a,b=r_(a),r_(b); pon(pan(a,0),at,.55*g,.05); pon(pan(b,0),at+len(a)/SR+.10/prisa,.55*g,.05)
    else: pon(aliento(.85/prisa,True,1.),at,.075*g,.03); pon(aliento(1./prisa,False,1.),at+.97/prisa,.078*g,.03)
def susto(at,g=1.): # toma aire de golpe
    if RE: x=RE[4][0]; x=np.interp(np.arange(0,len(x)-1,1.9),np.arange(len(x)),x); pon(pan(x*env(len(x),.01,.12),0),at,.95*g,.08)
    pon(aliento(.46,True,1.6),at,.075*g,.05)
for at,g,v in((13.55,.45,1.),(19.62,.75,1.),(21.0,.55,1.02),(24.30,.95,1.35),(26.1,.6,1.),(32.2,.55,1.1),(38.45,.55,1.12)): respira(at,g,v)
susto(22.12,.9); susto(35.30,.8); pon(tela(.9,.8,0,90),19.5+2.6,.20); pon(tela(1.1,.7,0,80),26.3,.16); pon(tela(1.0,.9,-.1,110),I['S6']+2.3,.20); pon(tela(.95,1.,-.1,120),I['S6']+3.4,.32)
# ================================================================ PIX: rotor situado en su sitio y voz. Duda: sus frases acaban hacia arriba o se quedan a medias
TT=np.arange(0,46.4,.05); Pn,Gn=[],[]
for x in TT:
    n,tt=PL.en(int(round(x*120))); s=PL.FN[n](tt); p,g=donde(n,tt,s['pix']['proot']['l']) if 'pix' in s else (0,0); Pn.append(p); Gn.append(g)
Pn=np.interp(t,TT,np.convolve(Pn,np.ones(3)/3,'same')); Gn=np.interp(t,TT,Gn,right=0); vel=flt(np.abs(np.gradient(Pn))*SR,3); ph=2*pi*np.cumsum(128*(1+.10*np.clip(vel,0,2)+.02*np.sin(2*pi*.9*t)))/SR; z=(np.sin(ph)+.5*np.sin(2*ph+.3)+.34*np.sin(3.01*ph)+.20*np.sin(7.02*ph))*(1+.25*np.sin(ph/4))*.35+flt(ruido(T),[700,2600],'band',1)*.22; pon(st(z,Pn)*Gn[:,None],0,.034,.2)
def pix_(at,no,g=1): n,tt=PL.en(int(at*120)); s=PL.FN[n](tt); p,gg=donde(n,tt,s['pix']['proot']['l']); pon(voz_pix(no,g,p),at,.30*gg+.05,.30,.1)
pix_(7.35,((820,1250,.10,'o'),(1250,980,.08,'a'),(1100,1650,.14,'i')),.8); pix_(15.36,((760,1080,.10,'o'),(1000,1520,.18,'i')),.9); pix_(17.13,((980,1240,.09,'u'),(1240,1220,.12,'u')),.8)
for k in range(4): pix_(20.25+.34*k,((1480,1480,.07,'i'),(1980,1980,.08,'i')),.9)                                                   # alarma: las orejas se levantan
pix_(24.16,((640,900,.13,'u'),(900,820,.12,'o'),(820,1180,.20,'u')),1.1); pix_(26.75,((620,1500,.42,'o'),(1500,1250,.22,'a')),.9)
pix_(36.16,((900,1700,.10,'i'),(1700,760,.20,'a')),.8); pix_(41.34,((760,520,.17,'u'),(560,420,.24,'u')),1.1); pix_(44.3,((1900,900,.16,'a'),(1500,500,.26,'a')),1.)
# ================================================================ LA SENAL: tres notas (La-Re-Do) que llegan como por radio... y dicen su nombre
def senal(at,g,lado=0.):
    d=2.2; q=q_(d); x=np.zeros(len(q))
    for k,m in enumerate((69,74,72)): f=mtof(m)*(1+.0035*np.sin(2*pi*3.1*q+k)); i=int(k*.21*SR); y=np.sin(2*pi*np.cumsum(f)/SR+1.7*np.exp(-q*3)*np.sin(2*pi*np.cumsum(f*3.51)/SR))*np.exp(-q*2.4)*np.minimum(q/.004,1); x[i:]+=y[:len(q)-i]
    rad=flt(np.tanh(x*2.2),[520,3600],'band',1)+flt(ruido(d),[900,4200],'band',1)*(.020+.05*np.exp(-q*7)); pon(pan(x*.35+rad*.55,lado),at,g,.5,.9)
for at,g,l in((3.0,.05,.5),(11.56,.17,-.45),(29.28,.14,.4),(32.75,.13,-.3),(47.78,.17,0)): senal(at,g,l)
def nombre(at,g,lado=0.): # «Noa», entre la voz y el viento; antes de sonar, su propio eco del reves
    x=muestra('noa'); 
    if x is None: x=np.concatenate([np.zeros(int(.02*SR)),dice('oa',.75)])
    x=nivel(flt(x,[420,5200],'band',1),-19); r=reverb(np.stack([np.concatenate([x[::-1],np.zeros(SR)])]*2,1),((300,1.6),(1500,1.8),(5000,1.2)),.001,2.,7)[::-1]; k=int(SR*.9)+len(x); r=r[-k-int(.1*SR):]; r*=np.linspace(0,1,len(r))[:,None]**1.5; pon(r/max(np.abs(r).max(),1e-6)*.16,at-len(r)/SR+.12,g,.3,.3); pon(pan(np.tanh(x*2.4)*.5,lado),at,g,.5,1.0); pon(pan(x*.5,-lado),at+.19,g*.35,.5,.8)
nombre(21.62,.80,.25); nombre(48.85,.55,-.2)
pon(pan(dice('oa',1.25),-.5),13.55,.30,.3,.4); pon(pan(dice('oa',1.1),.6),18.35,.16,.3,.4)     # el viento tambien parece llamarla
# ================================================================ DUDA (escena 4): el mundo se apaga, laten el corazon y dos notas que no encajan
for m,at,d in((D+24,19.7,5.35),(D+25,20.4,4.6),(D+31,21.9,3.1)): mus(cuerda(m,d,1.6,.06,2600,.16,8,1.2),at,.040,.4,.7)
mus(sub(D-11,5.45,1.2,.06),19.55,.17)
for k,at in enumerate((20.1,21.05,21.95,22.75,23.5,24.15,24.65)): pon(latido(.62),at,.40+.03*k,.05)
mus(riser(1.55,150,680,.40),23.48,1.,.2,.2)
# ================================================================ ESCENA 2-3: tema de Noa
mus(sub(D-12,12.6,.8,2),7,.22); mus(impacto(.55,3.2,60,27),7.0,.26,.2,.3)
for m,at,d in((D,7,7),(D+7,7,7),(D+15,7,3.6),(D+14,10.4,3.8),(D,14,5.6),(D+8,14,3.2),(D+15,14,5.6),(D+5,17,2.6),(D+10,17,2.6)): mus(cuerda(m,d+.6,1.0,1.1,1250),at,.060,.4,.7)
mus(pan(duduk([(62,0,1.25),(65,1.3,.62),(64,1.95,1.5),(57,3.6,2.3)],.13),-.15),7.55,1.,.5,.9); mus(pan(duduk([(62,0,1.1),(65,1.15,.55),(69,1.75,1.5),(67,3.35,.9),(68,4.3,.75)],.11),-.12),14.3,1.,.5,.9)   # acaba en una nota que no resuelve
# ================================================================ ESCENA 5: el astrolabio
mus(impacto(1.1,5.5,110,24),25.04,.80,.1,.2); mus(braam(D-12,4.4),25.04,.60,.3,.4); mus(braam(D-9,3.2),29.33,.46,.3,.5); mus(impacto(.7,3),29.33,.42,.1,.2)
for m,at,d in((D+12,25.2,4.4),(D+19,25.2,4.4),(D+24,25.4,4.2),(D+15,29.35,3.2),(D+22,29.35,3.2),(D+27,29.35,3.0)): mus(coro(m,d,.8,1.1,('o','a')),at,.155,.4,1.); mus(cuerda(m,d,.7,1.,2300),at,.048,.4,.7)
for at,d,f in((25.4,3.0,.45),(29.4,2.7,.55)): pon(st(piedra(d,lambda q:f*np.sin(pi*np.clip(q/d,0,1))**1.2,.8,.4),0.),at,.20,.3,.8)          # se oye moverse por dentro
# ================================================================ ESCENA 6: despierta
q=q_(7.); GR=lambda q:np.clip((q-1.2)/3.2,0,1)*.65+.35*np.clip((q-3.6)/3,0,1)
pie_=muestra('piedra'); x=piedra(7.,GR,1.,.9)*.9
if pie_ is not None: y=np.tile(pie_,int(np.ceil(7.2*SR/len(pie_))))[:len(x)]; x=x*.5+nivel(y,-14)*GR(q)
pon(np.stack([x,np.roll(x,int(.011*SR))],1),32.,.40,.2,.7); pon(np.stack([flt(ruido(14.4),95)]*2,1)*np.interp(q_(14.4),[0,1,6,7,11.3,11.6,14.2,14.4],[0,.25,.9,.35,.55,1.7,2.0,0])[:,None],32.1,.9)
for k in range(22): u=k/21; at=I['S6']+.9+4.4*u**.9; pon(pan(modos(.5,(150+46*k,212+70*k,390+110*k),(16,20,28))*.5+flt(ruido(.5),[900,5000],'band',1)*np.exp(-q_(.5)*80)*.4,(-1)**k*.55),at,.105*(.6+.6*u),.3,.5); mus(cristal(50+k*1.5,1.2,.030,(-1)**k*.6),at,1,.6,.9)       # cada simbolo del aro se enciende
pon(cerrojo(1.,-.3,1.15),33.00,.30,.2,.6); pon(cerrojo(1.,.3,1.),34.92,.42,.2,.6); pon(cerrojo(1.,0,.82),36.12,.62,.2,.7); pon(cerrojo(1.,.2,.9),37.9,.40,.2,.6)
seq=[0,7,12,7,15,12,7,12]; at=32.6; k=0
while at<42.45:
    u=(at-32.6)/10.8; m=D+12+seq[k%8]+(3 if 36.2<at<39 else 0); du=1. if at<36.6 else(.40 if at<38.5 else(1. if at<39 else .5)); d=.30; q=q_(d); s=sum(np.sin(2*pi*mtof(m)*h*q)/h**1.1 for h in range(1,12))*np.exp(-q*13)*np.minimum(q/.004,1); mus(pan(flt(s,700+3800*u),.5*(-1)**k),at,.080*(.35+1.15*u)*du,.3,.4); at+=.25-.085*u; k+=1
mus(sub(D-12,10.4,1.5,.1),32,.24)
for m,at,d in((D+12,33,3.6),(D+19,34.,2.6),(D+15,36.15,2.9),(D+22,36.15,2.9),(D+17,39,3.55),(D+24,39,3.55),(D+28,40.2,2.35),(D+31,41.4,1.15)): mus(coro(m,d+.1,1.2,.12,('u','a')),at,.13,.4,.9); mus(cuerda(m,d+.1,1.2,.12,2900),at,.055,.4,.7)
for at,g in((32.9,.35),(34.4,.45),(35.6,.55),(37.6,.6),(38.35,.8)): mus(impacto(g,2.2,80,30),at,.46,.1,.2)
mus(braam(D-12,2.6),36.13,.46,.3,.4)
mus(cuerda(D+38,2.4,.9,.5,3200,.10),36.6,.030,.4,.9); mus(cuerda(D+44,2.0,1.1,.4,3600,.10),36.9,.024,.4,.9); pon(latido(.6),37.15,.42,.05); pon(latido(.6),38.0,.44,.05)      # «¿o me estaba esperando?»: tritono sin resolver
q=q_(10.6); e=C([(0,0),(3.6,.55),(4.6,.62),(7,.30),(10.5,.40),(10.6,0)],q); pon(plasma(10.6,lambda q:np.interp(q,[0,4.5,10.6],[62,150,205]),1.)*e[:,None],34.6-1.7,.085,.2,.4); arcos(pon,I['S6'],1.2,PL.DUR['S6'],lambda x:min(.35*np.clip((x-1.2)/2,0,1)+.75*np.clip((x-3)/3,0,1),1),0.,1000,g=.15)
for k in range(46): at=I['S6']+3.2+3.6*rng.random()**.7 if k<30 else I['S8']+2.6*rng.random(); pon(pan(flt(ruido(.05),[900+2500*rng.random(),7000],'band',1)*np.exp(-q_(.05)*90),rng.uniform(-.8,.8)),at,.05+.05*rng.random(),.2)      # piedras que flotan y chocan
# ================================================================ ESCENA 7: baja el visor dorado. Al cerrarse, el mundo queda fuera del casco
s7=I['S7']; mus(pan(shepard(3.6,1,.12)*env(int(3.6*SR),1.2,.05),0),39.,.5,.3); mus(riser(3.5,90,700,.42),39.05,1.,.2,.2); arcos(pon,s7,0,PL.DUR['S7'],lambda x:.45,7.,1000,g=.10)
for k,at in enumerate((39.35,40.2,41.0,41.75)): pon(latido(.6+.05*k),at,.42,.05)
VI=muestra('visor'); pon(tela(.8,.95,-.2,120),s7+1.75,.42); pon(modos(.22,(310,620,1150),(26,34,48))*.5,s7+2.47,.40,.2); pon(clic(1.,-.2),s7+2.53,.40,.3); pon(servo(1.0,290,150,.8,-.05),s7+2.55,.34,.12); pon(metal((180,290,690,1230,2040,3370),.50,.34,0,15),s7+3.54,.85,.25); pon(impacto(.7,.5,110,48),s7+3.545,.55); pon(clic(.9,.1),s7+3.58,.40,.3); pon(fuga(.45,.6,0),s7+3.60,.30,.1); pon(tela(.8,.7,-.2,90),s7+3.7,.20)
if VI is not None: pon(pan(nivel(VI,-17),-.05),s7+2.55-.05,.8,.1)
# ================================================================ ESCENA 8: el rayo y la onda que la alcanza
s8=I['S8']; pon(tela(.9,1.,0,120),s8+.45,.34); pon(bota(1.2,.1,1.1),s8+.97,.42,.1); pon(tela(1.2,.8,0,70),s8+1.3,.26)
mus(impacto(1.4,5,130,22),43.72,1.0,.1,.2); pon(explosion(.75),43.72,.55,.2,.2); mus(braam(D-12,2.74,1.4),43.72,.78,.2,.2); mus(braam(D,2.6),43.72,.26,.3,.3); pon(plasma(2.8,lambda q:140+90*q,1.)*np.interp(q_(2.8),[0,.05,2.4,2.8],[0,1,1.3,0])[:,None],43.70,.17,.2,.2)
for m in(D+12,D+19,D+24,D+28,D+31,D+36): mus(coro(m,2.78,.12,.03,('o','a')),43.74,.19,.4,.7); mus(cuerda(m,2.78,.12,.03,4200),43.74,.075,.4,.5)
mus(riser(2.45,200,2400,.75),44.07,1.,.1,.1); arcos(pon,I['S8'],0,2.9,lambda x:1.,11.5,1000,na=14,g=.20)
LL=np.linalg.norm(np.array([2050,2600.])-PL.S6P); tl=.35+(LL-30)/165; q=q_(3.0); u=np.clip(q/tl,0,1); pon(barrido(ruido(3.,2),220+2600*u**3,.9)*(u**3.2*1.7*np.exp(-np.maximum(q-tl,0)*2.2))[:,None],s8,.60,.1); pon(impacto(1.2,1.2,105,34),s8+tl,.75,.1); pon(pan(granos(1.1,lambda q:6000*np.exp(-np.maximum(q-.1,0)*4),1500,10000,10),0),s8+tl-.12,1.0)       # el frente de arena le da de lleno
# ================================================================ ESCENA 9: titulo. Queda la pregunta
q=q_(.9); pon(np.sin(2*pi*np.cumsum(1800*np.exp(-q*4.6)+40)/SR)*np.exp(-q*3.2)*.16,46.52,1,.3); mus(impacto(1.0,3.5,85,25),47.15,.80,.2,.25); mus(sub(D-12,2.8,.05,1.9),47.1,.30)
for m,at,g in((74,47.2,.15),(81,47.45,.12),(86,47.7,.10),(93,48.2,.06),(87,49.0,.05)): mus(cristal(m,2.6,g,rng.uniform(-.6,.6)),at,1,.6,1.)
mus(cuerda(D+12,2.9,.5,1.9,1400),47.0,.07,.4,.8); mus(cuerda(D+19,2.9,.5,1.9,1400),47.0,.055,.4,.8); mus(cuerda(D+25,1.6,.9,.7,1800),48.3,.026,.4,.9)
# ================================================================ PISTAS
R1=((300,1.4),(1200,1.3),(5000,.9),(10000,.5)); R2=((250,4.2),(1000,3.6),(4000,2.3),(9000,1.))
fx=X.seco+reverb(X.env,R1,.012,2.,3)*.55+reverb(X.largo,R2,.03,4.5,9)*.50; mu=M.seco+reverb(M.env,R1,.014,2.,4)*.55+reverb(M.largo,R2,.035,4.5,10)*.55
def casco(x,g): # desde que el visor encaja hasta el corte se oye desde dentro del casco
    a,b=int(42.50*SR),int(43.52*SR); y=barrido(x[a:b],np.interp(np.arange(b-a)/SR,[0,.07,.95,1.02],[16000,520,430,430]),.7); k=np.interp(np.arange(b-a)/SR,[0,.05],[0,1])[:,None]; x=x.copy(); x[a:b]=x[a:b]*(1-k)+y*k*g; return x
mu,fx=casco(mu,.9),casco(fx,1.)
for at,g,v in((42.52,1.15,1.15),): respira(at,g,v)                                                                                # su aliento, dentro
X2=Pista(T); X.seco,sec=X2.seco,X.seco; pon(latido(.8),43.06,.62)
fx=fx+(X.seco)
sil=C([(0,1),(5.44,1),(5.50,.42),(5.546,.42),(5.55,1),(24.86,1),(24.93,.08),(25.03,.08),(25.04,1),(43.53,1),(43.59,.14),(43.71,.14),(43.72,1),(46.44,1),(46.54,.45),(47.0,.8),(47.15,1),(49.2,1),(49.95,0),(50,0)])[:,None]      # vacio justo antes de cada golpe
am=C([(0,-3),(5.5,0),(5.6,-5),(7,-2),(14,-3),(19.4,-3.5),(19.6,-5),(22.6,-7),(23.3,-6),(24.9,0),(25.04,2),(28,0),(32,-3.5),(36,-.5),(39,-3),(43.5,-2),(43.72,3),(46.4,3.5),(46.6,-3),(47.15,0),(50,-1)]); ax=C([(0,-2),(1.3,-1),(5.5,1.5),(5.549,1.5),(5.55,8.5),(6.0,7),(7,0),(14,0),(19.5,0),(25.04,1),(32,-1),(39,0),(43.5,0),(43.72,2.5),(46.4,3),(46.6,0),(50,0)])
mu,fx=flt(mu,34,'high'),flt(fx,34,'high'); mu*=sil*(10**(am/20))[:,None]; fx*=sil*(10**(ax/20))[:,None]
sf.write(sys.argv[1],mu.astype(np.float32),SR,subtype='FLOAT'); sf.write(sys.argv[2],fx.astype(np.float32),SR,subtype='FLOAT')
L_=list(I.items())+[('fin',50.)]; db=lambda x,a,b:20*np.log10(np.sqrt((x[int(a*SR):int(b*SR)]**2).mean())+1e-9)
print('plano: musica / efectos (dB)',' | '.join(f"{n} {db(mu,a,b):.0f}/{db(fx,a,b):.0f}" for (n,a),(_,b) in zip(L_[:-1],L_[1:])),'· onda de arena en %.2f s'%(s8+tl))
