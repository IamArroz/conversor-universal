"""ECO cap. 2 «Al otro lado» — musica y efectos sincronizados con planos2 (pisadas, camara, baliza y gestos reales).
   python sonido2.py musica.wav efectos.wav     (dos pistas sin comprimir; la voz y la mezcla final se hacen en narrador.py)"""
import sys, soundfile as sf
from sintesis import *
import planos2 as PL
T=50.; X=Pista(T); M=Pista(T); N=X.N; t=np.arange(N)/SR; I=PL.INI; pon=X.pon
C=lambda p:np.interp(t,[q[0] for q in p],[q[1] for q in p])
def lento(f,s): r=np.random.default_rng(s); k=int(T*f)+4; return np.interp(t*f,np.arange(k),r.random(k))
def donde(n,tt,p): # paneo y ganancia de un punto del mundo visto desde la camara
    s=PL.FN[n](tt)['cam']; x,y,z=PL.proj(s,2,1,p); d=float(np.linalg.norm(np.asarray(p)-s['pos'])); return float(np.clip((x-1)*.8 if z>0 else 0,-.85,.85)),1/(1+.16*max(d-1.5,0))
D=38
def st(x,p): an=(np.clip(p,-1,1)+1)*pi/4; return np.stack([x*np.cos(an),x*np.sin(an)],1)
# respiracion de Noa y pisadas en agua: tomas de la biblioteca si estan; si no, sintesis
RE=[(muestra('respira',a,b),e) for a,b,e in((.18,1.62,1),(1.74,3.52,0),(4.38,5.60,1),(5.86,7.22,0),(7.74,8.92,1),(9.10,10.34,0))] if muestra('respira') is not None else []
RE=[(nivel(flt(x,120,'high'),-21 if e else -19),e) for x,e in RE]
def respira(at,g=1.,prisa=1.):
    if RE: k=rng.integers(3); a,b=RE[2*k][0],RE[2*k+1][0]; v=prisa*rng.uniform(.97,1.04); f=lambda x:np.interp(np.arange(0,len(x)-1,v),np.arange(len(x)),x); a,b=f(a),f(b); pon(pan(a,0),at,.60*g,.05); pon(pan(b,0),at+len(a)/SR+.10/prisa,.60*g,.05)
    else: pon(aliento(.85/prisa,True,1.),at,.115*g,.03); pon(aliento(1.05/prisa,False,1.),at+.98/prisa,.120*g,.03)
def susto(at,g=1.):
    if RE: x=RE[4][0]; x=np.interp(np.arange(0,len(x)-1,1.9),np.arange(len(x)),x); pon(pan(x*env(len(x),.01,.12),0),at,1.0*g,.08)
    pon(aliento(.42,True,1.6),at,.10*g,.05)
AG=[m for k in range(12) if (m:=muestra(f'agua_{k}')) is not None]
def entra_pie(g,p,lejos=0.,tam=1.): # entra el pie en el agua
    x=chapoteo(1.,tam,p)
    if AG: m=AG[rng.integers(len(AG))]; v=rng.uniform(.93,1.05)/tam**.25; y=pan(nivel(np.interp(np.arange(0,len(m)-1,v),np.arange(len(m)),m),-14),p); n=max(len(x),len(y)); z=np.zeros((n,2)); z[:len(x)]+=x*.72; z[:len(y)]+=y; x=z
    return (flt(x,15000/(1+lejos/6),'low',1) if lejos>4 else x)*g
AS=[m for k in range(6) if (m:=muestra(f'arrastre_{k}')) is not None]
def saca_pie(g=1.,p=0.): # el pie sale arrastrando agua
    x=salida(1.,p)
    if AS: y=AS[rng.integers(len(AS))]; y=pan(nivel(np.interp(np.arange(0,len(y)-1,rng.uniform(1.,1.2)),np.arange(len(y)),y),-19),p); n=max(len(x),len(y)); z=np.zeros((n,2)); z[:len(x)]+=x*.7; z[:len(y)]+=y; x=z
    return x*g
# =============================================================== AMBIENTES
# tunel: tres vientos con efecto Doppler que cruzan de lado a lado
tw=ruido(T,2); e1=C([(0,.9),(.8,.55),(4.5,.75),(6.3,1.5),(6.5,0),(50,0)]); a=barrido(tw,260+700*lento(1.6,1)+900*C([(0,0),(6.5,1),(50,1)]),.9,'band'); pon(a*e1[:,None]*np.stack([.6+.4*np.sin(2*pi*.55*t),.6-.4*np.sin(2*pi*.55*t)],1),0,.34,.2)
for k in range(15): # rafagas que pasan rozando
    at=.15+k*.41+.12*rng.random(); d=.55+.3*rng.random(); q=q_(d); u=q/d; sg=(-1)**k; f=(420+500*rng.random()+130*k)*(1.45-.9*u); x=barrido(ruido(d),f,.6,'band')*np.exp(-((u-.45)/.17)**2)+np.sin(2*pi*np.cumsum(f*.5)/SR)*np.exp(-((u-.45)/.14)**2)*.18; p=sg*np.cos(pi*u); an=(p+1)*pi/4; pon(np.stack([x*np.cos(an),x*np.sin(an)],1),at,.50+.03*k,.35)
pon(shepard(6.6,1,.10)*env(int(6.6*SR),.3,.02)*np.interp(q_(6.6),[0,2.0,2.5,5.0,6.2],[1,.9,.40,.45,1]),0,1,.3); pon(sub(D-12,6.5,.4,.05),0,.34); pon(riser(3.1,140,1500,.75),3.38,.8,.3)
# oceano nocturno: aire inmenso, agua lamiendo, burbujas sueltas, insectos de cristal
am=C([(0,0),(6.5,0),(8.3,.12),(9.8,1),(46.8,1),(46.87,0),(50,0)]); w=ruido(T,2); g1=lento(.35,4); g2=lento(.8,5)
pon((flt(w,[90,520],'band',1)*(.35+.5*g1[:,None])*.42+flt(w,[500,1600],'band',1)*(.05+.22*g2[:,None]**2)*.30)*am[:,None],0,.62 if muestra('oceano') is None else .42)
oc=muestra('oceano',can=2)
if oc is not None: L=len(oc); f=int(.6*SR); y=np.zeros((N+3*L,2)); e=env(L,.6,.6,1.)[:,None]; k=0
while oc is not None and k*(L-f)<N: y[k*(L-f):k*(L-f)+L]+=oc*e; k+=1
if oc is not None: pon(nivel(y[:N],-17)*am[:,None],0,.80)
sw=.5+.5*np.sin(2*pi*(t/5.3+.25*np.sin(2*pi*t/17.)))
pon(flt(ruido(T,2),[110,620],'band',1)*((sw**2.2)*am)[:,None],0,.17,.1); pon(np.stack([granos(T,lambda q:260*np.interp(q,t[::4800],((sw**3)*am)[::4800]),380,2600,8,.9) for _ in(0,1)],1),0,.40,.3)     # el mar respira: olas largas y burbujeo en cada cresta
ol=barrido(ruido(T,2),420+520*lento(.9,6),.8,'band')*(lento(.9,7)[:,None]**3)*am[:,None]; pon(ol,0,.42,.12)
for at in np.sort(rng.uniform(9.2,46,150)): pon(pan(burbuja(rng.uniform(380,2100),1,rng.uniform(.1,.5)),rng.uniform(-.9,.9)),at,.018+.030*rng.random(),.6)
for at in np.sort(rng.uniform(9.8,46,34)): pon(gota(rng.choice([74,77,81,86,89]),1,rng.uniform(-.8,.8)),at,.030*rng.random()+.010,.9,.3)
for k in range(5): # coros de insectos: pulsos agudos con ritmo propio
    f=3300+430*k+90*rng.random(); r=5.5+1.7*k; ph=rng.random()*6; pu=np.clip(np.sin(2*pi*r*t+ph),0,1)**6*np.clip(np.sin(2*pi*(.21+.05*k)*t+ph),0,1); pon(pan(np.sin(2*pi*f*t+.6*np.sin(2*pi*f*.5*t))*pu*C([(0,0),(9.5,0),(12,1),(36,1),(39,.25),(43.5,0),(50,0)]),(-1)**k*(.35+.12*k)),0,.0075,.8)
# =============================================================== MUSICA (Re menor, abierta)
def pads(L,at,d,g,br=1300,a=1.4,r=1.4,lar=.8): [M.pon(cuerda(m,d,a,r,br),at,g,.45,lar) for m in L]
M.pon(cuerda(D+12,6.6,.5,.05,2200,.2,8,1.5),0,.085,.4,.5); M.pon(cuerda(D+13,4.2,1.5,.05,2600,.2,8,2.),2.3,.050,.4,.5); M.pon(coro(D+24,4.,1.6,.05,('u','a')),2.5,.22,.4,.7); M.pon(coro(D+31,2.6,1.4,.05,('u','a')),3.9,.20,.4,.7)
pads((D-12+12,D+7,D+12),9.6,4.6,.062,900,2.2,1.6); pads((D+14,D+21),11.0,3.4,.045,1700,1.8,1.4); M.pon(coro(D+26,3.8,1.8,1.6,('u','o')),10.4,.12,.4,.9)
pads((D-2,D+5,D+10,D+17),13.7,3.6,.052,1000,1.2,1.2); pads((D-4,D+3,D+8,D+15),17.0,3.4,.055,1500,1.2,1.2) # S3: Do -> Sib
for k,m in enumerate((74,81,86,84,81,77,74,72)): M.pon(arpa(m,2.4,.5,(-1)**k*.45),16.6+k*.42,.16,.5,.7)
# S4: la melodia nace de los pasos (abajo). S5: el coro se abre con la medusa
pads((D,D+7,D+12,D+15),19.9,6.4,.050,1100,1.6,1.2); 
for L,at,d in(((D-4,D+3,D+8,D+12,D+19),25.9,3.3),((D-2,D+5,D+10,D+14,D+21),28.9,3.4)): pads(L,at,d,.066,2300,.9,1.1)
for m,at,d,g in((D+20,26.4,3.0,.17),(D+24,26.4,3.0,.17),(D+27,27.0,2.6,.15),(D+22,29.1,3.1,.18),(D+26,29.1,3.1,.18),(D+29,29.6,2.7,.17),(D+34,30.2,2.0,.12)): M.pon(coro(m,d,1.0,1.1,('o','a')),at,g,.4,1.)
M.pon(sub(D-16,3.2,.8,.8),25.9,.24); M.pon(sub(D-14,3.4,.6,1.),29.0,.26); [M.pon(arpa(m,2.6,.5,(-1)**k*.6),26.3+k*.355,.13,.5,.8) for k,m in enumerate((82,87,91,94,91,87,84,89,93,96,93,89,86,81))]
# S6-S9: la calidez se vacia, queda un pedal que se tuerce
pads((D,D+7),32.0,4.6,.055,700,1.0,1.4); M.pon(cuerda(D+20,4.4,2.,1.5,1500,.12),32.3,.036,.4,.7); M.pon(sub(D-12,11.,1.5,2.),32.2,.20)
pads((D-1,D+6),36.0,7.8,.050,620,1.5,1.5); M.pon(cuerda(D+25,7.2,3.,.6,1900,.18),36.6,.034,.4,.8); M.pon(cuerda(D+24,4.6,2.6,.4,2200,.18),39.2,.036,.4,.8); M.pon(coro(D+18,3.4,1.4,1.2,('u','u')),40.2,.12,.4,1.)
M.pon(cristal(74,3.5,.5,-.2),41.74,.20,.6,.9); M.pon(cristal(73,3.5,.5,.2),43.05,.15,.6,.9)
for m,at in((D+36,43.6),(D+37,44.4),(D+42,45.1),(D+43,45.5)): M.pon(cuerda(m,46.86-at,min(1.6,46.6-at),.02,3600,.22,8,2.2),at,.030,.4,.4)
M.pon(sub(D-13,3.3,1.,.02),43.55,.26); M.pon(riser(1.35,90,340,.50),44.95,.8,.2)
# titulo
M.pon(impacto(1.0,3.4,80,25),47.18,.80,.2,.25); M.pon(sub(D-12,3.0,.05,2.0),47.15,.30)
for m,at,g,p in((74,47.2,.16,0),(81,47.55,.13,-.4),(86,47.8,.12,.4),(89,48.2,.08,-.2),(93,48.6,.06,.3)): M.pon(cristal(m,2.8,g,p),at,1,.6,1.)
pads((D+12,D+19),47.0,3.1,.055,1300,.5,2.); M.pon(coro(D+24,2.9,.7,1.9,('u','o')),47.3,.12,.4,1.)
# =============================================================== EFECTOS
# llegada: golpe en el agua, oidos taponados, pitido que se disuelve y burbujas
pon(impacto(1.3,3.2,120,24),6.50,.95,.25,.2); pon(chapoteo(1.,3.2),6.50,1.05,.35,.2); pon(nube(1.9,190,120,1500,.30,lambda u:np.exp(-u*3.2),.9),6.55,.9,.3); pon(np.sin(2*pi*6150*q_(3.6))*np.exp(-q_(3.6)*1.1)*env(int(3.6*SR),.25,.4),6.62,.018)
for k in range(9): pon(gota(None,1,rng.uniform(-.7,.7)),7.5+k*.26+.1*rng.random(),.09*np.exp(-k*.14),.5)
# rayos del aro, sincronizados con la imagen
arcos(pon,I['S2'],0,2.8,lambda x:float(np.clip(1-(x-1.0)/1.9,0,1)),0.,2000,7.,8.,na=12,g=.17,umbral=.75)
# aro que se cierra
q=q_(2.9); pon(pan(np.tanh(np.sin(2*pi*np.cumsum(92*2**(1.7*q/2.9))/SR)*(1.4+np.sin(2*pi*31*q))+flt(ruido(2.9),[900,5200],'band',1)*.5)*np.interp(q,[0,.1,2.3,2.75,2.9],[1,1,.55,.75,0])*.20,.02),6.6,.62,.3); pon(cristal(98,1.6,.5,0),9.38,.22,.8,.6); pon(fuga(.5,.25,0),9.36,.5,.4)
# se incorpora: agua, tela, equipo
pon(salida(1.,.12),8.0,.62,.3); pon(tela(1.0,.9,.05,90),7.95,.32); pon(nube(1.0,24,900,5200,.16,lambda u:np.exp(-u*2),.3),8.15,.6,.4)      # la mano sale del agua, chorreando
pon(tela(1.4,1.,0,110),8.85,.36); pon(salida(1.1,.1),9.50,.80,.3); pon(metal((640,1110,1730,2890),.35,.10,-.1,22),9.62,.5,.4); pon(entra_pie(.75,.08),10.25,.66,.3); pon(nube(1.6,34,900,5200,.16,lambda u:np.exp(-u*2),.3),10.0,.55,.4); pon(tela(.9,.8,0,80),10.45,.24); pon(chapoteo(.3,.5,.05),11.0,.5,.3); pon(chapoteo(.22,.5,-.1),12.1,.4,.3)     # apoya la bota y se levanta
# respiracion de Noa
for at,g,v in((8.95,.65,1.),(13.62,.85,1.),(19.42,.55,1.1),(26.15,.5,1.),(31.9,.6,1.05),(35.0,.6,1.1),(40.1,.85,1.2),(41.0,.9,1.3)): respira(at,g,v)
susto(17.0,.9); susto(23.08,1.); susto(41.82,1.1)       # sorpresa: ve a PIX, oye los otros pasos, lee el nombre
# visor: mano, pestillo, motor, tope y despresurizacion
s3=I['S3']; pon(tela(.8,.9,-.35,90),s3+1.15,.42); pon(metal((420,890,1510),.18,.16,-.4,34),s3+1.98,.7,.2); pon(clic(1.,-.35),s3+2.06,.42,.3); pon(fuga(.42,.6,-.2),s3+2.09,.34,.2); pon(servo(.80,155,310,.85,-.15),s3+2.10,.42,.18); pon(metal((310,730,1290,2140,3470),.42,.26,-.1,20),s3+2.86,.62,.3); pon(clic(.8,.2),s3+2.90,.40,.3); pon(tela(.9,.8,-.3,80),s3+3.05,.34)
# PIX: zumbido espacializado con la posicion real + voz
hz=np.zeros((N,2)); TT=np.arange(0,47,.05); Pn,Gn=[],[]
for x in TT:
    n,tt=PL.en(min(int(round(x*120)),5639)); s=PL.FN[n](tt)
    if 'pix' in s and 'pix' not in s.get('oculta',[]): p,g=donde(n,tt,s['pix']['proot']['l']); 
    else: p,g=0,0
    Pn.append(p); Gn.append(g if n!='S1' else g*1.3)
Pn=np.interp(t,TT,np.convolve(Pn,np.ones(3)/3,'same')); Gn=np.interp(t,TT,Gn); vel=np.abs(np.gradient(Pn))*SR; vel=flt(vel,3)
fr=128*(1+.10*np.clip(vel,0,2)+.02*np.sin(2*pi*.9*t)); ph=2*pi*np.cumsum(fr)/SR; z=(np.sin(ph)+.5*np.sin(2*ph+.3)+.34*np.sin(3.01*ph)+.20*np.sin(7.02*ph)+.10*np.sin(11*ph))*(1+.25*np.sin(ph/4))*.35+flt(ruido(T),[700,2600],'band',1)*.22; an=(np.clip(Pn,-1,1)+1)*pi/4; pon(np.stack([z*np.cos(an),z*np.sin(an)],1)*(Gn*np.where(t<6.5,.8,1))[:,None],0,.050,.25)
def pix_(at,notas,g=1): n,tt=PL.en(int(at*120)); s=PL.FN[n](tt); p,gg=donde(n,tt,s['pix']['proot']['l']); pon(voz_pix(notas,g,p),at,.32*gg+.06,.35,.15)
pix_(.7,((900,1900,.10,'i'),(1900,700,.22,'a'),(800,1500,.10,'o'),(1500,500,.26,'a')),.9); pix_(5.35,((1300,600,.18,'a'),(700,1500,.12,'i')),.8)
pix_(7.32,((420,700,.14,'u'),(700,600,.12,'o')),.7); pix_(10.50,((820,1250,.10,'o'),(1250,980,.08,'a'),(1100,1750,.16,'i')),.8)
pix_(s3+4.27,((700,640,.11,'u'),(640,800,.14,'u')),1.); pix_(s3+5.98,((900,700,.12,'u'),(700,540,.22,'u')),1.1)      # «no me dice por que»: esquiva la pregunta
pix_(I['S4']+2.42,((980,1320,.09,'a'),(1180,1600,.12,'i')),.9); pix_(I['S4']+5.90,((820,980,.10,'u'),(980,900,.10,'u')),.9); pix_(I['S5']+.55,((620,1500,.42,'o'),(1500,1250,.22,'a')),1.); pix_(I['S5']+3.56,((900,1300,.12,'u'),(1300,1050,.18,'u')),.8)
pix_(I['S6']+.40,((1750,1250,.07,'i'),(1750,1250,.07,'i'),(1750,1100,.12,'a')),1.2); pix_(I['S6']+3.05,((900,1550,.12,'o'),(1550,1950,.16,'i')),1.)
# pisadas reales: chapoteo + corona de cristal afinada (cada paso canta)
ESC=[62,69,74,77,81,84,79,76,74,81,86,89,84,81]
def marcha_son(n,t0,off,xo,dur,g,mus):
    k=0
    for q0,pie,y,x in PL.pisadas(0,t0+dur+1):
        at=q0-t0
        if not -.05<at<dur: continue
        p,gg=donde(n,min(max(at,0),dur-.01),(xo+x,y+off,0)); pon(entra_pie(.8+.25*rng.random(),p,0.,1.+.2*rng.random()),I[n]+at,g*gg,.22,.05); pon(saca_pie(.9,p*.8),I[n]+at+.38,g*gg*.62,.2); pon(tela(.36,.7,p*.6,70),I[n]+at+.22,.17*gg)
        pon(metal((710+60*rng.random(),1290,2210),.16,.05,p*.5,40),I[n]+at+.05,.5*gg,.2)
        if mus:
            m=ESC[k%len(ESC)]; k+=1; M.pon(cristal(m,2.6,.5,p*.7),I[n]+at+.02,.26*mus,.5,.9); [M.pon(cristal(m+dm,1.8,.3,p*.7+(-1)**j*.3),I[n]+at+.10+.085*j,.13*mus,.6,1.) for j,dm in enumerate((12,19,24))]
marcha_son('S4',4*PL.TP,40-PL.V*4*PL.TP,0,6.,.60,1.); marcha_son('S6',2*PL.TP,174.5-PL.V*2*PL.TP,32.6,4.,.52,.38)
# las pisadas que no son suyas: mas pesadas, a destiempo, y cada una toca una nota de la senal
for k,(q0,x,y) in enumerate(PL.FANT):
    p,gg=donde('S4',min(q0,5.95),(x,y,0)); at=I['S4']+q0; pon(entra_pie(1.15,p,5.,1.35),at,.80*gg+.10,.45,.35); pon(saca_pie(1.,p*.8),at+.45,.42*gg,.3,.2); m=(69,74,72)[k%3]; M.pon(cristal(m,3.0,.5,p,2.4),at+.03,.24,.6,1.1); M.pon(cristal(m-12+.35,2.4,.4,p,2.),at+.05,.16,.6,1.1); pon(impacto(.5,.5,70,34),at,.30,.1)
M.pon(cuerda(D+37,2.9,1.3,.5,2600,.14),I['S4']+3.1,.030,.4,.9); M.pon(cuerda(D+43,2.5,1.3,.5,2900,.14),I['S4']+3.5,.024,.4,.9)
# medusa colosal: pulso de campana, cantos y tentaculos que rozan el agua
s5=I['S5']; q=q_(6.6); pu=np.clip(np.sin((q+20)*1.15),0,1)**2; pon(pan(flt(ruido(6.6),150)*pu*3.2+np.sin(2*pi*41*q)*pu*.45,0)*np.interp(q,[0,.8,5.6,6.6],[0,1,.8,0])[:,None],s5-.3,.55,.2,.3)
for at,d,a_,b_,c_,g,p in((.1,2.6,43,50,45,1.,-.3),(2.5,3.1,45,53,41,1.1,.1),(4.3,2.2,57,62,55,.5,.45)): pon(pan(canto(d,a_,b_,c_,g),p),s5+at,.24,.7,1.1)
pon(pan(canto(2.8,40,46,38,1.),-.5),10.9,.055,.9,1.4); pon(pan(canto(3.,52,57,50,1.),.5),21.8,.045,.9,1.4)
for at in np.sort(rng.uniform(s5,s5+5.8,30)): pon(chapoteo(.22,.45,rng.uniform(-.7,.7)),at,.16*rng.random()+.05,.6,.3); pon(cristal(rng.choice([74,77,81,86,89,93]),1.8,.3,rng.uniform(-.8,.8)),at,.055,.7,1.)
# baliza: la senal (La-Re-Do) sincronizada con sus destellos
def bal(n,off,g):
    for k in range(-1,8):
        at=(k+.12)*1.35-off; f=I[n]+at
        if 0<=at<PL.DUR[n]: 
            for j,m in enumerate((69,74,72)): x=cristal(m,1.5,.5,.18); pon(x,f+j*.115,g,.6,.7)
            pon(clic(.5,.15),f,g*.9,.4); pon(metal((980,1960),.10,.18,.15,30),f,g,.4)
bal('S6',.35,.17); bal('S7',4.35,.20); bal('S8',8.35,.17)
at=I['S9']+((9)*1.35+.12*1.35-11.85); [pon(cristal(m-12,1.6,.5,0,2.6),at+.2+j*.16,.20,.5,.8) for j,m in enumerate((69,74,72)) if at+.2<I['S9']+1.3]
# se arrodilla y limpia el musgo
s7=I['S7']; pon(tela(1.5,1.,-.2,110),s7+.0,.42); pon(chapoteo(.55,.9,-.15),s7+.85,.42,.3); pon(metal((330,760,1240,1980),.3,.12,-.2,24),s7+1.0,.5,.3); pon(tela(1.0,.9,.0,90),s7+1.4,.36)
q=q_(3.55); f0=np.abs(np.cos((q)*2*pi*1.55))*np.interp(q,[0,.3,3.2,3.55],[0,1,1,0]); fr_=barrido(ruido(3.55),700+1500*f0,.9,'band')*f0*.8+flt(ruido(3.55),3800,'high')*f0**2*.16; pon(pan(fr_,.12),s7+2.45,.40,.12)
for at in np.sort(rng.uniform(s7+2.6,s7+5.7,46)): pon(pan(flt(ruido(.03),[400,2600],'band',1)*np.hanning(int(.03*SR)),rng.uniform(-.2,.4)),at,.20*rng.random(),.2); 
for at in np.sort(rng.uniform(s7+2.8,s7+5.6,9)): pon(gota(None,1,.2),at,.05,.4)
pon(tela(.9,.9,.0,80),I['S8']+2.0,.32); pon(impacto(.9,2.6,72,34),I['S8']+1.72,.66,.2,.4); [pon(latido(.8),I['S8']+2.35+k*.62,.42) for k in range(2)]
# el casco viejo: zumbido, rele, fluorescente que arranca y ojos
s9=I['S9']; [pon(latido(.7+.06*k),s9+.25+k*.60,.46+.05*k) for k in range(4)]
for a,b,g in((1.30,1.36,.8),(1.52,1.62,.6),(1.80,1.86,.9),(2.02,3.36,.55)): pon(clic(1.,.05),s9+a,.50,.35); x=buzz(b-a,1.); pon(x*np.minimum(np.arange(len(x))/60,1),s9+a,.13*g,.12)
pon(pan(np.sin(2*pi*np.cumsum(60+1900*np.minimum(q_(1.3)/1.1,1)**3)/SR)*env(int(1.3*SR),.4,.05)*.05,0),s9+2.04,.55,.2); pon(metal((180,410,930,1700),1.2,.20,-.05,6),s9+2.55,.55,.3); pon(tela(.6,.6,.0,50),s9+2.55,.20)
pon(np.concatenate([burbuja(300,.5,.1),np.zeros(200),flt(ruido(.05),[1500,5000],'band',1)*np.hanning(int(.05*SR))*.8]),s9+2.80,.42,.2); M.pon(braam(D+11,.60,1.2),s9+2.80,.62,.2); pon(impacto(1.2,.60,150,40),s9+2.80,.85); M.pon(cuerda(D+49,.58,.01,.01,7000,.30),s9+2.80,.085,.3); M.pon(cuerda(D+48,.58,.01,.01,7000,.30),s9+2.80,.085,.3); pon(aliento(.42,True,2.),s9+2.86,.22)
# titulo: gota que cae y despierta la estrella
pon(gota(74,1.,.4),47.12,.42,.7,.8); pon(gota(81,.6,-.3),48.55,.18,.8,.9); pon(gota(69,.5,.1),49.15,.12,.8,.9); pon(riser(.5,300,900,.18),46.72 if False else 47.0,.0)
def nombre(at,g,lado=0.): # «Noa», la misma voz de la senal; llega precedida por su propio eco del reves
    x=muestra('noa2'); x=muestra('noa') if x is None else x                      # en el primer capitulo era un susurro; aqui ya tiene voz
    if x is None: x=np.concatenate([np.zeros(int(.02*SR)),dice('oa',.75)])
    x=nivel(flt(x,[420,5200],'band',1),-19); r=reverb(np.stack([np.concatenate([x[::-1],np.zeros(SR)])]*2,1),((300,1.6),(1500,1.8),(5000,1.2)),.001,2.,7)[::-1]; k=int(SR*.9)+len(x); r=r[-k-int(.1*SR):]; r=r*np.linspace(0,1,len(r))[:,None]**1.5; pon(r/max(np.abs(r).max(),1e-6)*.16,at-len(r)/SR+.12,g,.3,.3); pon(pan(np.tanh(x*2.4)*.5,lado),at,g,.5,1.0); pon(pan(x*.5,-lado),at+.19,g*.35,.5,.8)
nombre(48.75,.85,.3)
# =============================================================== MEZCLA
R1=((300,1.6),(1200,1.5),(5000,1.0),(10000,.5)); R2=((250,4.4),(1000,4.0),(4000,2.6),(9000,1.1)); du=1-.28*np.clip(flt(np.abs(X.seco).max(1),4,'low',1)*3,0,1)
fx=X.seco+reverb(X.env,R1,.012,2.2,3)*.55+reverb(X.largo,R2,.035,5.,9)*.52; mu=M.seco*du[:,None]+reverb(M.env,R1,.014,2.2,4)*.55+reverb(M.largo,R2,.04,5.,10)*.52; fx,mu=flt(fx,34,'high'),flt(mu,34,'high')
# tras el golpe el mundo suena bajo el agua y se va abriendo
ab=C([(0,20000),(6.52,20000),(6.62,380),(8.0,650),(9.4,2600),(10.4,18000),(50,18000)]); i0,i1=int(6.52*SR),int(10.5*SR)
for x in(fx,mu): x[i0:i1]=barrido(x[i0:i1],ab[i0:i1])
sil=C([(0,1),(46.24,1),(46.28,.12),(46.297,.12),(46.30,1),(46.855,1),(46.862,0),(47.0,0),(47.05,1),(49.3,1),(49.97,0),(50,0)])
aut=C([(0,-3),(3,-2),(5.8,2),(6.48,3.5),(6.56,3),(7.6,-4),(9.5,-6),(13,-3),(13.5,-1),(16,0),(20,-.5),(22.7,-1),(23,-2),(25.5,-1),(27,.5),(30.5,2),(32.3,-1.5),(36,-2),(40,-3),(41.6,-2.5),(43.4,-5),(45.2,-3),(46.28,1),(46.30,5),(46.86,5),(47.1,0),(50,-1)])
for x,g in((mu,0),(fx,1.)): x*=(sil*10**((aut+g)/20))[:,None]
sf.write(sys.argv[1],mu.astype(np.float32),SR,subtype='FLOAT'); sf.write(sys.argv[2],fx.astype(np.float32),SR,subtype='FLOAT')
L_=list(PL.INI.items())+[('fin',50.)]; db=lambda x,a,b:20*np.log10(np.sqrt((x[int(a*SR):int(b*SR)]**2).mean())+1e-9); print('plano: musica / efectos (dB)',' | '.join(f"{n} {db(mu,a,b):.0f}/{db(fx,a,b):.0f}" for (n,a),(_,b) in zip(L_[:-1],L_[1:])))
