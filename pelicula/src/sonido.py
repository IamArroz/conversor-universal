"""ECO — banda sonora y diseno de sonido 100% sintetizados (numpy). 48 kHz estereo, 50 s.
Bajo Re (D). Tempo libre; golpes sincronizados con los cortes de planos.py"""
import numpy as np, soundfile as sf, sys, os
from scipy.signal import butter, sosfilt, fftconvolve
SR=48000; T=50.0; N=int(SR*T); rng=np.random.default_rng(3); t=np.arange(N)/SR; L=np.zeros((N,2)); MUS=np.zeros((N,2)); REV=np.zeros((N,2))
CUT=dict(S1=0,S2=7,S3=14,S4=19.5,S5=25,S6=32,S7=39,S8=43.5,S9=46.5)
def flt(x,f,k='low',o=2):
    w=np.clip(np.atleast_1d(f)/(SR/2),1e-5,.99); return sosfilt(butter(o,w if len(w)>1 else w[0],k,output='sos'),x,axis=0)
def env(n,a,r,c=1.5):
    e=np.ones(n); a=min(int(a*SR),n); r=min(int(r*SR),n)
    if a: e[:a]*=np.linspace(0,1,a)**c
    if r: e[-r:]*=np.linspace(1,0,r)**c
    return e
def pan(x,p): a=(p+1)*np.pi/4; return np.stack([x*np.cos(a),x*np.sin(a)],1)
def put(b,x,at,g=1):
    if x.ndim==1: x=np.stack([x,x],1)
    i=int(at*SR); 
    if i<0: x=x[-i:]; i=0
    n=min(len(x),N-i)
    if n>0: b[i:i+n]+=x[:n]*g
def noise(d): return rng.standard_normal(int(d*SR))
def mtof(m): return 440*2**((m-69)/12)
def curva(p,n=N,tt=None): tt=t if tt is None else tt; return np.interp(tt,[q[0] for q in p],[q[1] for q in p])
def lento(f,seed): # ruido suave 0..1
    r=np.random.default_rng(seed); k=int(T*f)+4; return np.interp(t*f,np.arange(k),r.random(k))

# ---------- ambiente: viento en capas ----------
w=np.stack([noise(T),noise(T)],1); lo=flt(flt(w,420),60,'high'); mid=flt(w,[380,1100],'band',1); hi=flt(w,[2200,6500],'band',1)
g1=lento(.55,1)*.7+lento(1.7,2)*.3; g2=lento(.8,3)*.6+lento(2.3,4)*.4
wa=curva([(0,0),(6.6,0),(7.05,1),(13.9,1),(14.1,.75),(19.4,.8),(19.6,.38),(24.9,.42),(25.1,.75),(32,.8),(38.9,.85),(39.1,.3),(43.4,.4),(43.6,.9),(46.4,1.2),(46.52,0),(50,0)])
sil=np.stack([np.sin(2*np.pi*np.cumsum(560+240*g1)/SR+q)*flt(noise(T),9)*28 for q in(0,1.1)],1)
L+=(lo*(.30+.8*g1[:,None])*.55+mid*(.08+.42*g2[:,None]**2)*.30+hi*(g2[:,None]**3)*.055+sil*.010*(g1[:,None]**2))*wa[:,None]
# granos de arena
gr=np.zeros((N,2)); idx=rng.integers(int(7*SR),int(46*SR),2600)
for i in idx: gr[i]+=rng.standard_normal(2)*rng.random()**3
L+=flt(gr,3500,'high')*wa[:,None]*.30

# ---------- musica ----------
def cuerda(m,d,a=2.,r=2.,br=1500,det=.10,nv=7,seed=0): # seccion de cuerdas: sierras desafinadas + vibrato + filtro
    n=int(d*SR); q=np.arange(n)/SR; o=np.zeros((n,2)); r_=np.random.default_rng(seed+int(m*7))
    for v in range(nv):
        f=mtof(m+r_.normal()*det); vib=1+.0028*np.sin(2*np.pi*(4.6+r_.random()*1.2)*q+r_.random()*6)*np.minimum(q/1.5,1); ph=np.cumsum(f*vib)/SR+r_.random(); s=np.zeros(n); 
        for h in range(1,15):
            if f*h>9000: break
            s+=np.sin(2*np.pi*h*ph)/h**1.25
        o+=pan(s/nv**.5,r_.uniform(-.8,.8))
    return flt(o,br)*env(n,a,r)[:,None]
def coro(m,d,a=2,r=2,seed=0): # voces "ah" por formantes
    n=int(d*SR); q=np.arange(n)/SR; o=np.zeros((n,2)); r_=np.random.default_rng(90+seed+int(m))
    for v in range(6):
        f=mtof(m+r_.normal()*.12); ph=np.cumsum(f*(1+.005*np.sin(2*np.pi*(5+r_.random())*q+r_.random()*6)))/SR; s=np.zeros(n)
        for h in range(1,26):
            fh=f*h
            if fh>5000: break
            s+=np.sin(2*np.pi*h*ph+r_.random()*6)*(np.exp(-((fh-620)/170)**2)+.55*np.exp(-((fh-1080)/210)**2)+.16*np.exp(-((fh-2650)/350)**2)+.05/h)
        o+=pan(s,r_.uniform(-.9,.9))
    return (o+flt(np.stack([noise(d),noise(d)],1),[900,3500],'band',1)*.05)*env(n,a,r)[:,None]*.28
def sub(m,d,a=.5,r=1): n=int(d*SR); q=np.arange(n)/SR; f=mtof(m); return (np.sin(2*np.pi*f*q)+.32*np.sin(4*np.pi*f*q+.4)+.10*np.sin(6*np.pi*f*q))*env(n,a,r)
def braam(m,d,g=1): # metal cinematografico
    n=int(d*SR); q=np.arange(n)/SR; o=np.zeros((n,2)); r_=np.random.default_rng(int(m*3))
    for mm,aa in((m,1),(m+12,.8),(m+19,.42),(m+24,.30),(m-12,.7)):
        for v in range(5):
            f=mtof(mm+r_.normal()*.09); s=2*((f*q*(1-.004*np.exp(-q*5))+r_.random())%1)-1; o+=pan(s*aa*.2,r_.uniform(-.7,.7))
    e=np.minimum(q/.035,1)*np.exp(-q*1.15/d*2.0); br=300+3600*np.exp(-q*2.4)*np.minimum(q/.05,1); out=np.zeros_like(o); B=960; z=None; 
    for i in range(0,n,B):
        so=butter(2,min(br[i]/(SR/2),.9),'low',output='sos'); z=np.zeros((so.shape[0],2,2)) if z is None else z; out[i:i+B],z=sosfilt(so,o[i:i+B],axis=0,zi=z)
    return np.tanh(out*2.4*g)*e[:,None]*.62
def impacto(g=1,d=4.,f0=95,f1=27): 
    n=int(d*SR); q=np.arange(n)/SR; k=np.sin(2*np.pi*np.cumsum(f1+(f0-f1)*np.exp(-q*11))/SR)*np.exp(-q*1.7); c=flt(noise(d),2600)*np.exp(-q*24)*.7; r=flt(noise(d),190)*np.exp(-q*1.25)*1.6; return np.tanh((k*1.25+c+r)*1.25)*g
def riser(d,f0,f1,g=1): 
    n=int(d*SR); q=np.arange(n)/SR; u=q/d; nz=np.stack([noise(d),noise(d)],1); o=np.zeros((n,2)); B=960; z=None
    for i in range(0,n,B):
        fc=180*(7500/180)**u[i]; so=butter(2,[fc*.7/(SR/2),min(fc*1.35/(SR/2),.95)],'band',output='sos'); z=np.zeros((so.shape[0],2,2)) if z is None else z; o[i:i+B],z=sosfilt(so,nz[i:i+B],axis=0,zi=z)
    f=f0*(f1/f0)**(u**1.5); tn=sum(np.sin(2*np.pi*np.cumsum(f*k)/SR+k)/k for k in(1,1.5,2,3)); return (o*1.1+np.stack([tn,tn],1)*.16)*(u**2.3)[:,None]*g
def brillo(m,d=3.,g=1,p=0): # campana de cristal FM
    n=int(d*SR); q=np.arange(n)/SR; f=mtof(m); return pan(np.sin(2*np.pi*f*q+1.7*np.exp(-q*3)*np.sin(2*np.pi*f*3.51*q))*np.exp(-q*2.1)*np.minimum(q/.004,1)*g,p)
D=38 # Re2
# S1: pedal + cuerdas que se abren con el amanecer
put(MUS,sub(D-12,8.5,3,1.5),0,.30); put(MUS,cuerda(D,8.6,3.5,1.6,700),0,.10)
for m,at,d in((D+7,1.6,6.8),(D+12,2.6,6.),(D+16,3.8,4.8),(D+19,4.6,4.),(D+26,5.2,3.2)): put(REV,cuerda(m,d,2.,1.4,1700),at,.085)
for m,at in((86,1.0),(81,2.4),(89,3.9),(93,5.4)): put(REV,brillo(m,3.5,.09,rng.uniform(-.7,.7)),at)
# S2: impacto y tema en solitario
put(MUS,impacto(.9,4.5),7,.62); put(REV,impacto(.5,3),7,.20); put(MUS,sub(D-12,12.6,.3,2),7,.26)
for m,at,d in((D,7,7),(D+7,7,7),(D+15,7,3.6),(D+14,10.4,3.8),(D,14,5.6),(D+8,14,5.6),(D+15,14,5.6),(D+5,17,2.6)): put(REV,cuerda(m,d+.6,1.0,1.1,1250),at,.075)
def flauta(m,d,g=1): # duduk/flauta: tono con soplo
    n=int(d*SR); q=np.arange(n)/SR; f=mtof(m)*(1+.006*np.sin(2*np.pi*4.9*q)*np.clip((q-.35)*2,0,1)-.035*np.exp(-q*14)); ph=np.cumsum(f)/SR; s=np.sin(2*np.pi*ph)+.42*np.sin(4*np.pi*ph+.3)+.30*np.sin(6*np.pi*ph)+.09*np.sin(10*np.pi*ph); b=flt(noise(d),[mtof(m)*.9,mtof(m)*3.2],'band',1)*.22; return np.tanh((s+b)*.8)*env(n,.13,.30,1.2)*g
for m,at,d in((62,8.2,1.35),(65,9.5,.7),(64,10.15,1.6),(57,11.7,2.),(62,14.6,1.2),(65,15.8,.6),(69,16.35,1.7),(67,18.0,1.35)): put(REV,pan(flauta(m,d,.12),-.15),at,1.0)
# S4: tension — cluster y pulso de corazon
for m,at,d in((D+24,19.7,5.4),(D+25,20.6,4.5),(D+31,21.8,3.4)): put(REV,cuerda(m,d,1.6,.35,2600,.16),at,.050)
put(MUS,sub(D-11,5.4,1.2,.2),19.6,.20)
for k,at in enumerate((20.2,21.1,22.0,22.85,23.6,24.2,24.65)):
    for q,g in((0,1),(.17,.65)): put(MUS,impacto(.55*g,.6,70,38),at+q,.40+.03*k)
put(MUS,riser(2.2,150,620,.34),22.82)
# S5: revelacion
put(MUS,impacto(1.1,5.5,110,24),25.04,.82); put(MUS,braam(D-12,5.2),25.04,.62); put(REV,braam(D-12,4),25.04,.28); put(MUS,braam(D-9,3.6),28.6,.48); put(MUS,impacto(.7,3),28.6,.45); put(REV,braam(D-9,3),28.6,.20)
for m,at,d in((D+12,25.2,3.8),(D+19,25.2,3.8),(D+24,25.4,3.6),(D+15,28.6,3.8),(D+22,28.6,3.8),(D+27,28.6,3.8)): put(REV,coro(m,d+.7,.7,1.1,m),at,.20); put(REV,cuerda(m,d+.7,.7,1.,2300),at,.062)
# S6: construccion — ostinato acelerado
seq=[0,7,12,7,15,12,7,12]; at=32.6; k=0
while at<43.4:
    u=(at-32.6)/10.8; m=D+12+seq[k%8]+(3 if at>36.2 and at<39 else 0); d=.30; n=int(d*SR); q=np.arange(n)/SR; f=mtof(m); s=sum(np.sin(2*np.pi*f*h*q)/h**1.1 for h in range(1,12))*np.exp(-q*13)*np.minimum(q/.004,1); put(REV if k%2 else MUS,pan(flt(s,700+3800*u),.5*(-1)**k),at,.085*(.35+1.15*u)*(.6 if 39<at<43.4 else 1)); at+=.25-.085*u; k+=1
put(MUS,sub(D-12,11.6,1.5,.3),32,.27)
for m,at,d in((D+12,33,4),(D+19,34.,4),(D+15,36.2,3),(D+22,36.2,3),(D+24,37.0,2.4),(D+17,39,4.6),(D+24,39,4.6),(D+28,40.2,3.4),(D+31,41.4,2.2)): put(REV,coro(m,d+.3,1.4,.35,m+3),at,.17); put(REV,cuerda(m,d+.3,1.4,.35,2900),at,.070)
for at,g in((32.9,.4),(34.4,.5),(35.6,.6),(36.6,.75),(37.5,.8),(38.3,.9)): put(MUS,impacto(g,2.2,80,30),at,.50)
put(MUS,braam(D-12,3.2),36.2,.42); put(MUS,riser(4.6,90,900,.62),39.0)
# S8: explosion
put(MUS,impacto(1.4,5,130,22),43.72,1.0); put(MUS,braam(D-12,3.0,1.4),43.72,.80); put(REV,braam(D,2.6),43.72,.35)
for m in(D+12,D+19,D+24,D+28,D+31,D+36): put(REV,coro(m,2.8,.15,.10,m),43.75,.24); put(REV,cuerda(m,2.8,.15,.10,4200),43.75,.095)
put(MUS,riser(2.4,200,2400,.75),44.10)
# S9: titulo
put(MUS,impacto(1.0,3.5,85,25),47.15,.85); put(MUS,sub(D-12,3.3,.05,2.2),47.1,.34)
for m,at,g in((74,47.2,.16),(81,47.45,.13),(86,47.7,.11),(93,48.2,.07)): put(REV,brillo(m,2.8,g,rng.uniform(-.6,.6)),at)
put(REV,cuerda(D+12,3.2,.5,2.,1400),47.0,.08); put(REV,cuerda(D+19,3.2,.5,2.,1400),47.0,.06)

# ---------- efectos ----------
# capsula entrando en la atmosfera
n=int(5.*SR); q=np.arange(n)/SR; u=np.clip(q/4.6,0,1); r=flt(noise(5.),900)*(u**2.2)*np.exp(-np.maximum(q-4.62,0)*9)+flt(noise(5.),[1500,5000],'band',1)*(u**4)*.35*np.exp(-np.maximum(q-4.62,0)*14); r*=1+.35*np.sin(2*np.pi*17*q+3*np.sin(q*9)); pn=.75-.65*u; put(L,np.stack([r*np.cos((pn+1)*np.pi/4),r*np.sin((pn+1)*np.pi/4)],1),1.65,.34); put(REV,impacto(.8,2,60,28),6.25,.34)
# pasos en arena (S2 lejanos, S3 cercanos, S6)
def paso(g): 
    d=.34; n=int(d*SR); q=np.arange(n)/SR; e=np.exp(-((q-.05)/.030)**2)+.75*np.exp(-((q-.155)/.055)**2); s=flt(noise(d),[260,3200],'band',1)*e*(.7+.5*rng.random()); return (s+np.sin(2*np.pi*66*q)*np.exp(-q*26)*.45+flt(noise(d),[3500,9000],'band',1)*e*.22)*g
for k in range(11): put(L,pan(paso(.07),-.25+.02*k),7.3+k*.625)
for k in range(9): put(L,pan(paso(.36),-.18+.09*(-1)**k),14.19+k*.625); put(L,pan(flt(noise(.18),[900,2600],'band',1)*env(int(.18*SR),.05,.1)*.035,.1),14.4+k*.625)
for k in range(2): put(L,pan(paso(.14),0),32.3+k*.625)
# respiracion dentro del casco
def aire(d,f,g): n=int(d*SR); return flt(noise(d),[f*.55,f*1.8],'band',2)*np.sin(np.pi*np.arange(n)/n)**1.4*g
for at,g in((14.8,.035),(17.3,.035),(19.8,.11),(22.0,.12),(23.9,.15),(39.1,.14),(40.7,.17),(42.0,.20)): put(L,aire(.85,1500,g),at); put(L,aire(1.0,750,g*1.1),at+.95) if at<42 else None
# robot PIX: gorjeos y alarma
def chirp(ns,g=1,p=0,d=.075):
    o=[]; 
    for a,b in ns: n=int(d*SR); q=np.arange(n)/SR; f=a+(b-a)*q/d; ph=2*np.pi*np.cumsum(f)/SR; o.append(np.sin(ph+.9*np.sin(ph*2.01))*np.sin(np.pi*q/d)**.6); o.append(np.zeros(int(.018*SR)))
    return pan(np.concatenate(o)*g,p)
hum=np.sin(2*np.pi*np.cumsum(172+5*np.sin(t*2.3))/SR)*.5+np.sin(2*np.pi*np.cumsum(345+9*np.sin(t*2.1+1))/SR)*.3; L+=pan(hum*curva([(0,0),(7,0),(7.1,.10),(13.9,.10),(14.1,.55),(19.4,.6),(19.6,.8),(24.9,.8),(25.1,.5),(30,.2),(39,.1),(39.2,.45),(43.4,.4),(43.6,0),(50,0)]),.35)*.030
for at,ns,g in((9.0,((900,1300),(1300,1100)),.030),(15.1,((1100,1500),(1500,1250),(1700,2100)),.075),(16.35,((1900,1300),(1200,1650)),.085),(18.4,((1400,1900),(2100,1700),(1500,2300)),.075),(19.75,((1500,1100),(1000,900)),.07),(25.6,((1700,900),(1100,600)),.05),(39.6,((2100,1500),(2300,1300),(2500,1000)),.07),(41.8,((1500,800),(900,500)),.06)): x=chirp(ns,g,.4); put(L,x,at); put(REV,x,at,.35)
at=20.25
while at<23.0: x=chirp(((1480,1480),(1980,1980)),.085,.45,.085); put(L,x,at); put(REV,x,at,.5); at+=.385
# servo del cuello + revelado del reflejo
s_=np.sin(2*np.pi*np.cumsum(np.linspace(210,330,int(1.5*SR)))/SR)*env(int(1.5*SR),.3,.5)*.018; put(L,s_,22.3); put(REV,pan(brillo(98,2,.06)[:,0],-.1),23.7)
# la SENAL: tres notas que se repiten (motivo de ECO)
def senal(g,at): 
    for k,m in enumerate((69,74,72)): x=brillo(m,1.6,g,(-.5,.5,0)[k]); put(REV,x,at+k*.21); put(L,x,at+k*.21,.4)
for at,g in((10.9,.05),(16.9,.07),(23.05,.10),(29.9,.12),(33.0,.16),(47.75,.12)): senal(g,at)
# despertar del astrolabio: piedra colosal, metal y energia
def gemido(d,f,g): n=int(d*SR); q=np.arange(n)/SR; o=sum(np.sin(2*np.pi*np.cumsum(f*k*(1+.05*np.sin(2*np.pi*(.31+.13*j)*q+j)+.10*q/d))/SR)*(1/(j+1)) for j,k in enumerate((1,1.47,2.09,2.76,3.9))); return np.tanh(o*(1+flt(noise(d),14)*22)*.7)*env(n,.5,.9)*g
for at,d,f,g in((32.6,3.2,41,.15),(34.0,4.,58,.17),(36.1,3.,47,.16),(43.6,2.8,36,.22)): x=pan(gemido(d,f,g),rng.uniform(-.4,.4)); put(L,x,at); put(REV,x,at,.6)
rs=flt(noise(14.4),110)*1.9; put(L,rs*np.interp(np.arange(len(rs))/SR,[0,1,6,7,11.3,11.6,14.2,14.4],[0,.2,.55,.25,.4,1.2,1.4,0]),32.2,.62)
for k in range(18): x=pan(flt(noise(.22),[180+60*k,900+190*k],'band',1)*np.exp(-np.arange(int(.22*SR))/SR*17)*.30+0,(-1)**k*.55); put(L,x,32.95+k*.115,.55); put(REV,brillo(50+k*1.5,1.2,.030,(-1)**k*.6),32.95+k*.115)
e_=np.sin(2*np.pi*np.cumsum(np.interp(t,[34.5,39,43.6,46.5],[70,150,240,520]))/SR); e_=np.tanh((e_+.6*np.sin(2*np.pi*np.cumsum(np.interp(t,[34.5,43.6,46.5],[141,482,1046]))/SR))*(1.2+.8*np.sin(2*np.pi*27*t+3*np.sin(t*5)))); L+=pan(e_*curva([(0,0),(34.5,0),(38.9,.55),(39.1,.22),(43.5,.38),(43.7,1),(46.3,1.2),(46.5,0),(50,0)]),0)*.055
for _ in range(46): # chasquidos electricos
    at=35.2+rng.random()**.7*11.; d=.05+.1*rng.random(); n=int(d*SR); x=flt(noise(d),2500,'high')*np.exp(-np.arange(n)/SR*45)*(rng.random(n)>.55); put(L,pan(x,rng.uniform(-.9,.9)),at,.045*(.5+(at-35)/11)); put(REV,pan(x,rng.uniform(-.9,.9)),at,.05)
# onda expansiva que alcanza la camara
wv=np.stack([noise(3.),noise(3.)],1); q=np.arange(len(wv))/SR; L_=flt(wv,1500)*np.interp(q,[0,.4,2.2,2.85,3],[0,.18,1.1,1.6,0])[:,None]; put(L,L_,43.65,.62)
# succion al blanco -> contraccion a la estrella
n=int(.9*SR); q=np.arange(n)/SR; put(L,np.sin(2*np.pi*np.cumsum(1800*np.exp(-q*4.6)+40)/SR)*np.exp(-q*3.2)*.16,46.52); put(REV,flt(noise(.9),3000)*np.exp(-q*6)*.30,46.5)

# ---------- voz (opcional): si existen pistas voz/*.wav se colocan con filtro de radio ----------
VOZ={'v1.wav':2.0,'v2.wav':8.7,'v3.wav':15.6,'v4.wav':22.95}; vd=os.environ.get('ECO_VOZ',''); duck=np.ones(N)
for f,at in VOZ.items():
    p=os.path.join(vd,f)
    if vd and os.path.exists(p):
        x,sr=sf.read(p); x=x if x.ndim==1 else x.mean(1); x=np.interp(np.arange(int(len(x)*SR/sr))*sr/SR,np.arange(len(x)),x); x=x/np.abs(x).max(); y=flt(flt(x,170,'high'),5200); y=np.tanh(y*1.7)*.5+flt(x,[500,2600],'band',1)*.12; put(L,y,at,.62); put(REV,y,at,.09); i=int(at*SR); duck[max(i-4000,0):i+len(y)+6000]=.62
duck=flt(duck[:, None]-1,6)+1
# ---------- espacio: reverberacion de convolucion sintetica ----------
rn=int(3.6*SR); q=np.arange(rn)/SR; ir=rng.standard_normal((rn,2))*np.exp(-q*1.75)[:,None]*np.minimum(q/.02,1)[:,None]; ir=flt(ir,5200); ir/=np.sqrt((ir**2).sum(0)); src=REV+MUS*.12+L*.05
wet=np.stack([fftconvolve(src[:,c],ir[:,c])[:N] for c in(0,1)],1); mus=(MUS+REV*.62+wet*.80)*duck; mix=mus+L
# silencio dramatico justo antes de la revelacion y tras el blanco
mix*=curva([(0,1),(24.80,1),(24.92,.10),(25.02,.10),(25.04,1),(43.52,1),(43.60,.18),(43.70,.18),(43.72,1),(46.46,1),(46.56,.55),(47.0,.8),(47.15,1),(49.1,1),(49.95,0),(50,0)])[:,None]
mix=flt(mix,24,'high'); mix=mix-.46*flt(mix,75,'low',1)+.22*flt(mix,[1200,5000],'band',1)   # menos subgrave, mas presencia (moviles)
# automatizacion dinamica por plano (dB): intro intima -> revelacion -> calma tensa -> climax
aut=curva([(0,-7),(4,-6),(6.6,-3.5),(7,-1.5),(9,-5),(13.9,-5.5),(14.2,-6.5),(19.4,-7),(19.7,-9),(22.5,-7.5),(24.9,-3),(25.03,2.2),(28,0),(31.9,-3),(32.2,-6.5),(35,-4),(38.8,0),(39.1,-7.5),(41.5,-4.5),(43.5,-.5),(43.72,4),(46.4,4.5),(46.6,-3),(47.15,0),(50,-1)])
mix*=(10**(aut/20))[:,None]
e=np.sqrt(flt((mix**2).mean(1),6,'low',1).clip(1e-9)); thr=.30; gn=np.where(e>thr,(thr/e)**.35,1); mix*=gn[:,None]; mix*=1.12/np.percentile(np.abs(mix),99.9)
# limitador con anticipacion (4 ms) sin saturar
pk=np.abs(mix).max(1); w=int(.004*SR); from scipy.ndimage import maximum_filter1d,uniform_filter1d
g=np.minimum(1,.84/np.maximum(maximum_filter1d(pk,2*w+1),1e-6)); g=uniform_filter1d(g,2*w+1); mix=np.clip(mix*g[:,None],-.86,.86)
out=sys.argv[1] if len(sys.argv)>1 else 'banda.wav'; sf.write(out,mix.astype(np.float32),SR,subtype='PCM_24'); print('pico',np.abs(mix).max(),'rms',np.sqrt((mix**2).mean()))
for n_,a in CUT.items(): b=min([v for v in CUT.values() if v>a]+[50]); seg=mix[int(a*SR):int(b*SR)]; print(n_,'rms dB',round(20*np.log10(np.sqrt((seg**2).mean())+1e-9),1))
