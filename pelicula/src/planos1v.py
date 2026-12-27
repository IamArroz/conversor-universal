"""ECO · Capitulo 1 «La senal» — version vertical 9:16 a 120 fps con los personajes realistas."""
from actuacion import *
from planos import PLANETA, ANILLO, giro, eco, cresta
PLANOS=[('S1',7.),('S2',7.),('S3',5.5),('S4',5.5),('S5',7.),('S6',7.),('S7',4.5),('S8',3.),('S9',3.5)]
INI,TOTAL,DUR,en=reloj(PLANOS)
SOL=dict(dir=nrm([-.80,.56,.205]),col=(1,.527,.235),E=11.5)
SUBS=[('S1',1.9,4.9,'Nos dijeron que aquí no había nadie.'),('S2',1.6,4.8,'Llevo tres días siguiendo una señal.'),('S3',1.5,4.4,'Solo repite una palabra.'),('S4',3.3,5.2,'Mi nombre.')]
TITULO=('CAPÍTULO UNO',(.30,.62,1.25))
hz=lambda x,y:float(np.mean([altura(x+i,y+j) for i in(-.6,0,.6) for j in(-.6,0,.6)]))
def suelo(s,o,ru,z): # apoya cada pie en la arena
    R_=RG.eul((0,0,ru-90)); s=dict(s)
    for q in'LR': p=np.asarray(s['p'+q],float); w=o+(R_@np.array([p[0],p[1],0]))[:2]; s['p'+q]=(p[0],p[1],p[2]+float(altura(*w))-z-.012)
    return s
def S1(t):
    k=t/7.; return dict(cam=dict(pos=(-.03+.05*k,-.18,1.118-.004*k),tgt=(.02+.05*k,1.,.985-.02*k),fov=43-2.5*k,roll=-.08+.03*k),world=dict(mode=1,sun=nrm([.10+.03*k,.95,-.445+.075*k]),planetDir=nrm([-.30,.8,.13]),planetR=.145,time=t),post=dict(fade=sm(.2,1.8,t),bloom=.13,streak=.75,thr=1.6,grain=.024),capsula=t)
_c=None
def tramo(): # recta sobre la cresta
    global _c
    if _c is None: C=cresta((1548,1371),(1600,1377)); _c=(C[8],C[-6])
    return _c
def S2(t):
    a,b=tramo(); d=nrm(np.append(b-a,0))[:2]; ru=float(np.degrees(np.arctan2(d[1],d[0]))); T=t+4*TP; o=a+d*2.0-d*V*4*TP; p=a+d*2.0+d*V*t; z=hz(*p); s=suelo(vivo(marcha(T,0),t,.4),o,ru,z); s.update(dor=88,gesto=.4); P=noa(s,o,ru,z); q=p+d*(1.6+.2*sin(t*.7))+np.array([-d[1],d[0]])*.5; B=pix(t,(*q,float(altura(*q))+1.95),ru-90,tilt=-12,al=.2,bl=parp(t,(2.2,4.9)))
    e=ease(-.3,7.4,t); f=a+d*5.; n=np.array([d[1],-d[0]]); cp=np.append(f+n*lerp(15.5,13.5,e)+d*lerp(3.5,1.0,e),0); cp[2]=z+lerp(1.9,5.2,e); tg=np.array([*(f-n*8+d*lerp(-1.2,.2,e)),z+lerp(3.4,2.9,e)]); return dict(cam=dict(pos=cp+mano(t,.012),tgt=tg,fov=36),world=dict(time=t,smokeOn=1,smoke=(1180,1980,0),dust=1.0,actor=(*p,z,1.86),actor2=(*q,float(altura(*q)),-2.05)),noa=P,exp_noa=expr(s),pix=B,ojo=(*AZUL,6),velo=.30,post=dict(tint=(1.02,1,.98),bloom=.13),motas=.5,hd='S2',claves=20,mundoE=1.05,escala=1.3)
def S3(t):
    ru=14; d=az(ru)[:2]; b=np.array([1700.,1302.]); off=2*TP-.19; T=t+off; o=b-d*V*off; p=b+d*V*t; z=hz(*p); s=suelo(vivo(marcha(T,0),t,.5),o,ru,z); g=ease(2.4,3.1,t)*(1-ease(4.3,5.0,t)); s.update(dor=88,gesto=.62-.3*g,par=parp(t,(.85,2.35,4.2)),mir=(-9*g,9*g),abre=.18+.08*sin(t*2.4),cej=.2*g); s['ca']=tuple(np.asarray(s['ca'])+np.array([9*g-1,0,-9*g])); P=noa(s,o,ru,z)
    l=loc(p,ru,(.18,.66+.07*sin(t*.9),0)); B=pix(t,(l[0],l[1],z+2.02+.05*sin(t*1.2)),ru-90-8*sin(t*.8)-125*ease(1.9,2.6,t)*(1-ease(4.1,4.8,t)),tilt=-10+14*g,bl=parp(t,(1.1,2.3,3.7)),al=.25,ab=1.05,cur=.6*g,mir=(-.2*g,-.4)); cd=az(134); lat=az(44); k=ease(-.2,5.6,t)
    cp=np.array([*(p-cd[:2]*lerp(3.15,2.75,k)+lat[:2]*.42),z+1.46])+mano(t,.010); tg=np.array([*(p+lat[:2]*.20),z+lerp(1.42,1.52,k)])+mano(t,.008,3); return dict(cam=dict(pos=cp,tgt=tg,fov=32),world=dict(time=t+20,dust=1.0),noa=P,exp_noa=expr(s),pix=B,ojo=(*AZUL,5),cl_noa=.5,luces=[L((*(p+az(-40)[:2]*2.4),z+2.3),(*p,z+1.5),1.6,75,(1.,.80,.60))],foco=(float(np.linalg.norm(cp[:2]-p))-.1,2.8),desenfoque=11,post=dict(tint=(1.02,1,.98),bloom=.15),motas=1.,hd='S3',claves=20,mundoE=1.1,spp=8)
CB=np.array([1960.,1760.])
def S4(t):
    ru=92; z=hz(*CB); a=E(dor=88,ca=(6,3,30),pe=(0,0,5),mir=(11,12),gesto=.35,cej=.1,abre=.10,dL=22,dR=22); b={**a,'ca':(3,0,-2),'pe':(1,0,-2),'mir':(1,3),'gesto':0,'cej':.55,'cejr':.3,'abre':.30}; c={**b,'cej':1.,'cejr':.5,'abre':.62,'ca':(6,0,-1),'mir':(0,5)}; s=vivo(pista(t,[(0,0,a),(2.6,3.7,b),(3.9,4.7,c)],dict(ca=.10,mir=-.12)),t); s['par']=parp(t,(.7,2.72,4.75)); P=noa(suelo(s,CB,ru,z),CB,ru,z); al=sm(.7,1.2,t); gi=ease(2.4,3.6,t)
    l=loc(CB,ru,(-.27,.12,0)); B=pix(t+3,(l[0],l[1],z+2.02),ru-90-70*(1-gi)+4,tilt=-14*(1-gi)+6*gi,roll=5*al*(1-gi),bl=parp(t,(.45,1.95,4.6)),al=al,ab=1.1,iris=1.+.2*gi,mir=(0,-.6*(1-gi))); am=al*(1-.25*gi); en=lerp(5,1.8+3.*(.5+.5*sin(2*pi*2.6*t)),am); hc=np.array([*CB,z+1.70]); k=ease(0,5.5,t); cp=hc+az(74,-3)*lerp(1.78,1.34,k)+mano(t,.0038); tg=hc+np.array([0,0,lerp(-.02,.0,k)])+az(164)*lerp(.05,.02,k)+mano(t,.002,2)
    return dict(cam=dict(pos=cp,tgt=tg,fov=24),world=dict(time=t+30,dust=.8,**ANILLO),noa=P,exp_noa=expr(s),pix=B,ojo=(*lerp(AZUL,AMBAR,am),float(en)),cl_noa=.55,luces=[L(hc+az(25,18)*2.2,hc,1.4,34,(1.,.84,.66))],foco=(float(np.linalg.norm(cp-hc)-.12),2.6),desenfoque=20,post=dict(tint=(1.02,1,.98),bloom=.13),motas=.8,hd='pf',mundoE=1.05,claves=9,densos=[(q-.08,q+.14,42) for q in(.7,2.72,4.75)],escala=.85,spp=7)
def S5(t):
    ru=88; z=hz(*CB); a=E(dor=88,ca=(4,0,3),dL=22,dR=22); b={**a,'ca':(11,0,-2),'pe':(3,0,0),'mL':(-.30,.10,.86),'mR':(.31,.12,.88),'dL':10,'dR':8}; s=vivo(pista(t,[(0,0,a),(1.2,4.2,b)]),t,1.2); P=noa(suelo(s,CB,ru,z),CB,ru,z); e=ease(.1,5.6,t); l=loc(CB,ru,(.62+.14*e,.45,0)); B=pix(t+5,(l[0],l[1],z+1.78+.30*e),ru-90-5,tilt=6+14*e,al=.8,ab=1.2); fw=az(ru+1.); la=az(ru-88.5); cp=np.array([*CB,z])+fw*lerp(-1.75,-4.6,e)+la*lerp(.10,.55,e)+np.array([0,0,float(lerp(1.52,1.72,e))])+mano(t,.007); tg=np.array([2040+8*(1-e),2600,z+lerp(46,196,e)])
    return dict(cam=dict(pos=cp,tgt=tg,fov=42),world=dict(time=t+40,dust=1.1,actor=(*CB,z,1.86),actor2=(l[0],l[1],float(altura(l[0],l[1])),-2.),**ANILLO),noa=P,exp_noa=expr(s),pix=B,ojo=(*AZUL,5),post=dict(bloom=.12),motas=.7,hd='S5',mundoE=1.25,claves=14)
S6P=np.array([2126.2,2214.5]); R6=101
def cuerpo6(t): # posicion y estado al pie del astrolabio
    d=az(R6)[:2]; n=2; tp=min(t,n*TP); off=2*TP; T=tp+off; o=S6P-d*V*off; p=S6P+d*V*tp; z=hz(*p); m=marcha(T,0); fin=E(dor=88,pel=(-.0,V*T+.05,.925),pL=(-.10,V*T+.12,.088),pR=(.11,V*T-.05,.088),mL=(-.27,V*T+.06,.86),mR=(.27,V*T+.06,.86),to=(-2,0,0),ca=(12,0,0),dL=14,dR=14); k=ease(n*TP-.35,n*TP+.55,t); s=mix(m,fin,k) if k<1 else fin; es={**fin,'mL':(-.13,V*T+.42,1.66),'mLr':orienta((.55,.25,.75),(.2,-1,.3)),'pcL':(-.9,-.2,-.5),'to':(4,0,3),'pe':(3,0,5),'ca':(17,0,4),'dL':8,'pel':(.0,V*T-.02,.915)}; q=ease(3.4,4.6,t); s=mix(s,es,q) if q>0 else s; s=vivo(s,t,.8); return s,o,p,z
def S6(t):
    s,o,p,z=cuerpo6(t); P=noa(suelo(s,o,R6,z),o,R6,z); re=sm(2.4,3.6,t); l=loc(p,R6,(.85,.3-.7*re,0)); B=pix(t,(l[0],l[1],z+1.95+.1*sin(t)),R6-90,tilt=18,al=1,ab=1.25,iris=1.3); d=az(R6)[:2]; la=az(R6-90)[:2]; e=ease(-1,8.,t); cp=np.array([*(S6P-d*lerp(6.6,5.6,e)+la*lerp(.95,.70,e)),z+lerp(1.05,1.55,e)])+mano(t,.010+.03*sm(3,7,t)); tg=np.array([2050,2600,126+16*e]); g_=eco(t)
    return dict(cam=dict(pos=cp,tgt=tg,fov=lerp(58,61,e)),world=dict(time=t,dust=1.2,ringA=giro(t),exposure=1-.16*sm(3,7,t),actor=(*p,z,1.86),**ANILLO,**g_),noa=P,exp_noa=expr(s),pix=B,ojo=(*AZUL,6),velo=.24,luces=[L((*(p+d*50),z+34),(*p,z+1),40,float(g_['portal']*48000+g_['ringOn']*9000),(.22,.62,1.))],post=dict(bloom=.14,streak=.55),motas=.5,rocas=sm(3.0,7,t),t_roca=t,hd='S6',mundoE=1.05,claves=20)
def S7(t):
    s0,o,p,z=cuerpo6(9.); ru=100; T=t+7.; a=E(dor=88,ca=(9,0,2),mir=(2,4),cej=.75,cejr=.35,abre=.38,dR=14); b={**a,'ca':(12,0,-2),'cej':1.,'abre':.60,'mir':(-2,7)}; s=pista(t,[(0,0,a),(.2,1.6,b)]); do=ease(2.55,3.55,t); s['dor']=88*(1-do)+2.5*sin(max(t-3.55,0)*30)*np.exp(-max(t-3.55,0)*8)*(t>3.55); f=np.radians(-34+s['dor']); hold=(.150,.205*cos(f)+.075,1.565+.148+.215*sin(f)-.030); hr=orienta((-.55,-.55*sin(f)-.25,.35+.5*cos(f)),(-.2,.6,.75)); up=ease(1.75,2.5,t); dn=ease(3.7,4.5,t); s['mR']=tuple(lerp(lerp((.27,.12,.90),hold,up),(.27,.16,1.05),dn)); s['mRr']=hr if up>.35 and dn<.6 else None; s['pcR']=tuple(lerp((.35,-1,-.15),(1.,-.2,-.5),up*(1-dn))); s['gesto']=.7*ease(1.5,2.4,t); s['cej']=s['cej']*(1-.6*ease(1.5,2.4,t)); s=vivo(s,t); s['par']=max(parp(t,(.9,2.0)),.35*ease(1.7,2.5,t)); P=noa(suelo(s,p,ru,z),p,ru,z); l=loc(p,ru,(-.30,-.34,0)); B=pix(t*1.3,(l[0],l[1],z+2.0),ru-90+6,tilt=12,al=1,ab=1.25,iris=1.35,bl=parp(t,(1.2,2.9)),mir=(.1,.3))
    hc=np.array([*p,z+1.70]); e=ease(-.5,4.8,t); fl=1+.10*sin(t*23)+.08*sin(t*37+1); cp=hc+az(ru-30,-6)*lerp(1.72,1.40,e)+mano(t,.005); tg=hc+az(ru-120)*-.02+np.array([0,0,lerp(-.03,.01,e)])+mano(t,.003,2); cc=np.array([2048,2600,137.]); dr=nrm(cc-hc)
    return dict(cam=dict(pos=cp,tgt=tg,fov=24),world=dict(time=T,dust=.9,ringA=giro(T),**ANILLO,ringOn=1,portal=.92+.08*sm(0,4,t),exposure=.84),noa=P,exp_noa=expr(s),pix=B,ojo=(.5,.85,1.,5),cl_noa=.4,luces=[L(hc+dr*6,hc,3.,float(480*fl*(.70+.95*e)),(.26,.66,1.))],foco=(float(np.linalg.norm(cp-hc)-.12),2.6),desenfoque=19,post=dict(bloom=.15,streak=.6),motas=.8,azul=1,sunE=6.5,hd='pf',mundoE=1.05,claves=9,densos=[(1.7,4.45,15)]+[(q-.08,q+.14,42) for q in(.9,2.0)],escala=.85,spp=7)
def S8(t):
    b=ease(.15,.55,t); T=t+11.5; sh=-1 if t<.35 else 30+(t-.35)*165; s0,o,p,z=cuerpo6(9.); d=az(R6)[:2]; la=az(R6-90)[:2]; a=E(dor=0,ca=(14,0,0),dL=16,dR=16); c=E(dor=0,pel=(0,-.10,.86),pr=(6,0,0),to=(-10,0,0),pe=(-8,0,0),ca=(-6,0,0),pL=(-.13,.24,.088),pR=(.14,-.36,.095),pRr=(-14,0,-10),mL=(-.10,.42,1.56),mR=(.12,.44,1.62),mLr=orienta((.5,.2,.8),(.2,-1,.2)),mRr=orienta((-.5,.2,.8),(.2,1,-.2)),pcL=(-.9,-.3,-.6),pcR=(.9,-.3,-.6),dL=6,dR=6); s=vivo(pista(t,[(0,0,a),(.5,1.35,c)]),t,2.); P=noa(suelo(s,p,R6,z),p,R6,z); k=ease(.6,1.7,t); l=loc(p,R6,(.80,-.3-1.5*k,0)); B=pix(t*2,(l[0],l[1],z+1.85),R6-90,tilt=8+30*k,roll=20*k*sin(t*9),al=1,ab=1.3)
    q=.02+.16*b; cp=np.array([*(p-d*(6.4+1.6*t)+la*.8),z+1.75+.5*t])+mano(t*6,q*.35); tg=np.array([2050,2600,132+12*b])+mano(t*7,q*8,2); wh=ease(2.05,2.95,t); return dict(cam=dict(pos=cp,tgt=tg,fov=63),world=dict(time=T,dust=1.2,ringA=(giro(T)[0]+t*.6*b,giro(T)[1]+t*.9*b),**ANILLO,ringOn=1,portal=1,beam=b,shock=sh,volSteps=64,exposure=.80-.18*b,actor=(*p,z,1.8)),noa=P,exp_noa=expr(s),pix=B,ojo=(*AZUL,6),velo=.24,tapa=sh,luces=[L((*(p+d*50),z+34),(*p,z+1),40,float(56000+90000*b),(.30,.68,1.))],post=dict(bloom=.16+.10*wh,streak=.65,white=wh*wh*7),motas=.8,rocas=1,t_roca=t+7.5,hd='S6',mundoE=1.05,claves=20)
def S9(t): return dict(titulo=t,blanco=True)
FN={n:globals()[n] for n,_ in PLANOS}
tiempos=lambda n:tiempos_de(FN[n](.01),DUR[n]) if 'noa' in FN[n](.01) else []
