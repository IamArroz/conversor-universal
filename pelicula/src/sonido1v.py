"""ECO cap. 1 (version vertical) — la partitura original + foley fisico nuevo, sincronizado con la nueva actuacion."""
import sys, os, soundfile as sf
from sintesis import *
import planos1v as PL
T=50.; X=Pista(T); N=X.N; t=np.arange(N)/SR; I=PL.INI; pon=X.pon
C=lambda p:np.interp(t,[q[0] for q in p],[q[1] for q in p])
base,_=sf.read(sys.argv[1]); base=np.pad(base,((0,max(0,N-len(base))),(0,0)))[:N]
def lento(f,s): r=np.random.default_rng(s); k=int(T*f)+4; return np.interp(t*f,np.arange(k),r.random(k))
def donde(n,tt,p): s=PL.FN[n](tt)['cam']; x,y,z=PL.proj(s,2,1,p); d=float(np.linalg.norm(np.asarray(p)-s['pos'])); return float(np.clip((x-1)*.8 if z>0 else 0,-.85,.85)),1/(1+.16*max(d-1.5,0))
def arena(g=1,p=0): # pisada en arena seca: compresion, crujido de granos y arrastre
    d=.52; q=q_(d); e=np.exp(-((q-.035)/.022)**2)+.8*np.exp(-((q-.13)/.05)**2)+.35*np.exp(-((q-.30)/.07)**2); x=flt(ruido(d),[320,2600],'band',1)*e*.75+flt(ruido(d),[3200,10500],'band',1)*e*.26; gr=np.zeros(len(q)); 
    for _ in range(170): i=int(min(abs(rng.normal(.10,.09)),d-.01)*SR); l=int(rng.uniform(20,110)); gr[i:i+l]+=rng.standard_normal(len(gr[i:i+l]))*np.hanning(l)[:len(gr[i:i+l])]*rng.random()**2
    return pan(x+flt(gr,[1500,9000],'band',1)*.55+np.sin(2*pi*np.cumsum(88*np.exp(-q*9)+42)/SR)*np.exp(-q*21)*.55,p)*g
# --- rafagas de viento con arena que cruza el estereo
for at,d,g in((7.4,2.6,.8),(11.0,2.8,.7),(14.6,2.4,1.),(17.4,2.0,.8),(25.4,3.0,.6),(33.0,3.0,.5),(44.0,2.4,1.5)):
    q=q_(d); u=q/d; e=np.sin(pi*u)**2; x=barrido(ruido(d),420+900*np.sin(pi*u)**1.5+160*np.sin(2*pi*1.7*q),.7,'band')*e+flt(ruido(d),5200,'high')*e**2*.16; p=np.interp(u,[0,1],[-.8,.8])*(1 if int(at)%2 else -1); an=(p+1)*pi/4; pon(np.stack([x*np.cos(an),x*np.sin(an)],1),at,.16*g,.12)
# --- pasos reales
def marcha_son(n,off,g):
    for q0,pie,y,x in PL.pisadas(0,off+PL.DUR[n]+1):
        at=q0-off
        if not -.02<at<PL.DUR[n]: continue
        if n=='S6' and at>2*PL.TP+.05: continue
        s=PL.FN[n](min(max(at,.01),PL.DUR[n]-.02)); p,gg=donde(n,min(max(at,.01),PL.DUR[n]-.02),PL.RG.mundo(s['noa'],'pie'+pie)[1]); pon(arena(.8+.25*rng.random(),p),I[n]+at,g*gg,.10); pon(tela(.34,.7,p*.6,80),I[n]+at+.20,.34*g*gg); pon(metal((640+90*rng.random(),1180,2050,3300),.14,.06,p*.5,42),I[n]+at+.04,1.1*g*gg,.15)
marcha_son('S2',4*PL.TP,.62); marcha_son('S3',2*PL.TP-.19,.66); marcha_son('S6',2*PL.TP,.70)
# --- respiracion y gestos
for at,g in((14.5,.6),(16.7,.6),(19.7,.8),(22.0,.8),(26.2,.7),(33.4,.6),(39.2,.9),(41.0,1.1)): pon(aliento(.85,True,g),at,.075,.03); pon(aliento(1.0,False,g),at+.97,.078,.03)
pon(aliento(.50,True,1.7),23.45,.12,.05); pon(aliento(.45,True,1.6),40.1,.12,.04); pon(tela(.9,.8,0,80),19.5+2.6,.22); pon(tela(1.1,.7,0,80),26.3,.16)
# --- PIX: rotor espacializado y voz
TT=np.arange(0,46.4,.05); Pn,Gn=[],[]
for x in TT:
    n,tt=PL.en(int(round(x*120))); s=PL.FN[n](tt); p,g=donde(n,tt,s['pix']['proot']['l']) if 'pix' in s else (0,0); Pn.append(p); Gn.append(g)
Pn=np.interp(t,TT,np.convolve(Pn,np.ones(3)/3,'same')); Gn=np.interp(t,TT,Gn,right=0); vel=flt(np.abs(np.gradient(Pn))*SR,3); ph=2*pi*np.cumsum(128*(1+.10*np.clip(vel,0,2)+.02*np.sin(2*pi*.9*t)))/SR; z=(np.sin(ph)+.5*np.sin(2*ph+.3)+.34*np.sin(3.01*ph)+.20*np.sin(7.02*ph))*(1+.25*np.sin(ph/4))*.35+flt(ruido(T),[700,2600],'band',1)*.22; an=(np.clip(Pn,-1,1)+1)*pi/4; pon(np.stack([z*np.cos(an),z*np.sin(an)],1)*Gn[:,None],0,.038,.2)
def pix_(at,no,g=1): n,tt=PL.en(int(at*120)); s=PL.FN[n](tt); p,gg=donde(n,tt,s['pix']['proot']['l']); pon(voz_pix(no,g,p),at,.26*gg+.05,.30,.1)
pix_(9.1,((820,1250,.10,'o'),(1250,980,.08,'a'),(1100,1650,.14,'i')),.7); pix_(16.6,((760,1080,.11,'o'),(1000,1480,.20,'i')),1.); pix_(18.1,((1250,1700,.07,'i'),(1700,1350,.07,'a'),(1450,1950,.12,'i')),.9)
pix_(20.3,((1750,1250,.08,'i'),(1750,1250,.08,'i'),(1750,1100,.14,'a')),1.1); pix_(21.4,((1500,1050,.10,'a'),(1500,900,.22,'a')),1.); pix_(27.0,((620,1500,.42,'o'),(1500,1250,.22,'a')),.9); pix_(35.0,((900,1900,.10,'i'),(1900,700,.22,'a')),.9); pix_(40.3,((760,520,.20,'u'),(560,430,.28,'u')),.9); pix_(44.3,((1900,900,.16,'a'),(1500,500,.26,'a')),1.)
# --- visor dorado: la mano lo baja cuando la luz ciega
s7=I['S7']; pon(tela(.8,.9,-.2,90),s7+1.75,.36); pon(metal((420,890,1510),.18,.16,-.2,34),s7+2.46,.55,.2); pon(clic(1.,-.2),s7+2.53,.34,.3); pon(servo(1.0,290,150,.8,-.05),s7+2.56,.32,.15); pon(metal((290,690,1230,2040,3370),.45,.30,0,18),s7+3.54,.62,.3); pon(clic(.9,.1),s7+3.58,.36,.3); pon(fuga(.45,.5,0),s7+3.60,.26,.2); pon(tela(.8,.7,-.2,80),s7+3.7,.28)
s8=I['S8']; pon(tela(.9,1.,0,110),s8+.45,.30); pon(arena(1.2,0),s8+.55,.35,.1)
# --- rayos del astrolabio, sincronizados con la imagen; piedrecillas que se levantan
arcos(pon,I['S6'],1.2,PL.DUR['S6'],lambda x:min(.35*np.clip((x-1.2)/2,0,1)+.75*np.clip((x-3)/3,0,1),1),0.,1000,g=.16); arcos(pon,I['S7'],0,PL.DUR['S7'],lambda x:.45,7.,1000,g=.10); arcos(pon,I['S8'],0,2.9,lambda x:1.,11.5,1000,na=14,g=.20)
for k in range(46): at=I['S6']+3.2+3.6*rng.random()**.7 if k<30 else I['S8']+2.6*rng.random(); pon(pan(flt(ruido(.05),[900+2500*rng.random(),7000],'band',1)*np.exp(-q_(.05)*90),rng.uniform(-.8,.8)),at,.05+.05*rng.random(),.2)
corto=reverb(X.env,((300,1.4),(1200,1.3),(5000,.9),(10000,.5)),.012,2.,3); ab=C([(0,1),(46.4,1),(46.55,0),(50,0)])[:,None]; sil=C([(0,1),(24.86,1),(24.93,.1),(25.03,.1),(25.04,1),(43.55,1),(43.62,.2),(43.71,.2),(43.72,1),(50,1)])[:,None]
out,l=master(base*.92+(X.seco+corto*.55)*ab*sil,None,-14.); sf.write(sys.argv[2],out.astype(np.float32),SR,subtype='PCM_24'); print('LUFS',round(float(l),1),'pico',round(float(np.abs(out).max()),3)); L_=list(I.items())+[('fin',50.)]; print(' | '.join(f"{n} {20*np.log10(np.sqrt((out[int(a*SR):int(b*SR)]**2).mean())+1e-9):.1f}" for (n,a),(_,b) in zip(L_[:-1],L_[1:])))
