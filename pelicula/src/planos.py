"""ECO · Capitulo 1 — guion tecnico. Cada plano devuelve camara, mundo, actuacion y acabado para el tiempo t (s)."""
from mundo import *
FPS=24; sin,cos,pi=np.sin,np.cos,np.pi
def sm(a,b,x): t=np.clip((x-a)/(b-a),0,1); return float(t*t*(3-2*t))
def ease(a,b,x): t=np.clip((x-a)/(b-a),0,1); return float(t*t*t*(t*(6*t-15)+10))
def lerp(a,b,t): return np.asarray(a,float)+(np.asarray(b,float)-np.asarray(a,float))*t
def az(d,e=0): d,e=np.radians(d),np.radians(e); return np.array([cos(d)*cos(e),sin(d)*cos(e),sin(e)])
def mano(t,a=1,s=0): # temblor organico de camara
    return a*np.array([sin(t*1.7+s)+.5*sin(t*3.1+2+s),sin(t*1.3+4+s)+.5*sin(t*2.9+s),sin(t*1.9+1+s)+.5*sin(t*3.7+5+s)])
PLANETA=dict(planetDir=az(64,19),planetR=.105); ANILLO=dict(ringC=(2048,2600,137),ringRot=.25,ringVis=1)
PLANOS=[('S1',168),('S2',168),('S3',132),('S4',132),('S5',168),('S6',168),('S7',108),('S8',72),('S9',84)]
INI={}; _a=0
for _n,_d in PLANOS: INI[_n]=_a; _a+=_d
TOTAL=_a

# ---------------- actuacion ----------------
def andar(t,f=.80,amp=1,ph=0):
    p=2*pi*f*t+ph; P={}; zs=[]
    for s,o in(('L',0),('R',pi)):
        q=p+o; h=5+23*amp*sin(q); k=-(9+42*amp*max(0,cos(q))**1.4); P['cadera'+s]={'r':[h,0,0]}; P['rodilla'+s]={'r':[k,0,0]}; fo=-(h+k)*.75-10*amp*max(0,-cos(q-.5)); P['pie'+s]={'r':[fo,0,0]}
        H,K=np.radians(h),np.radians(h+k); zs.append(.055+.42*cos(H)+.40*cos(K)+.083)
        P['hombro'+s]={'r':[2-17*amp*sin(q),(6 if s=='R' else -6),0]}; P['codo'+s]={'r':[20-9*amp*sin(q),0,0]}
        for j in range(4): P[f'd{s}{j}']={'r':[0,(16+4*j)*(1 if s=='R' else -1),0]}; P[f'e{s}{j}']={'r':[0,24*(1 if s=='R' else -1),0]}
    P['pelvis']={'l':[.018*amp*sin(p),0,max(zs)],'r':[0,2.2*amp*sin(p+.6),5*amp*sin(p)]}; P['torso']={'r':[-7*amp-2,0,-3*amp*sin(p)]}; P['pecho']={'r':[-2,-1.5*amp*sin(p+.6),-5*amp*sin(p)]}; P['cabeza']={'r':[6*amp+1.5*sin(2*p),0,3*amp*sin(p)]}
    return P
def quieto(t,yaw=0,pitch=0,roll=0):
    b=sin(t*2*pi*.27); P={'pelvis':{'l':[.006*sin(t*.9),0,.955]},'torso':{'r':[-2,0,yaw*.06]},'pecho':{'r':[-1.2-.9*b,0,yaw*.12]},'cabeza':{'r':[pitch+.6*b,roll,yaw*.82]}}
    for s,o in(('L',-1),('R',1)):
        P['hombro'+s]={'r':[3+1.2*b,o*8,0]}; P['codo'+s]={'r':[17,0,0]}; P['cadera'+s]={'r':[2,o*2,0]}; P['rodilla'+s]={'r':[-4,0,0]}
        for j in range(4): P[f'd{s}{j}']={'r':[0,(18+4*j)*o,0]}; P[f'e{s}{j}']={'r':[0,26*o,0]}
    return P
def pix(t,l,yaw,tilt=0,roll=0,ojo=(0,0),blink=0,alerta=0):
    b=.035*sin(t*2.3)+.012*sin(t*5.1); fl=6*sin(t*7.3)*(.4+alerta)
    return {'proot':{'l':[l[0],l[1],l[2]+b],'r':[tilt+2.5*sin(t*1.9),roll+2.5*sin(t*1.5+1),yaw]},'pojo':{'l':[ojo[0]*.030,.158-.012*(ojo[0]**2+ojo[1]**2),.012+ojo[1]*.024],'s':[1,1,max(.05,1-blink)]},'aletaL':{'r':[-16*alerta+fl,-14*alerta,0]},'aletaR':{'r':[-16*alerta-fl*.7,14*alerta,0]}}
def parpadeo(t,ts): return max([sm(-.07,0,t-q)*(1-sm(.03,.12,t-q)) for q in ts]+[0])
def en_mundo(P,xy,rumbo,z=None,k='root',l0=(0,0,0)): # coloca un personaje mirando a 'rumbo' (grados azimut)
    P.setdefault(k,{}); P[k]=dict(P[k]); P[k]['l']=[xy[0],xy[1],(float(altura(*xy)) if z is None else z)]; P[k]['r']=[0,0,rumbo-90]; return P
def local(base,rumbo,l): # posicion relativa (x derecha,y frente,z) -> mundo
    a=np.radians(rumbo-90); return np.array([base[0]+l[0]*cos(a)-l[1]*sin(a),base[1]+l[0]*sin(a)+l[1]*cos(a),base[2]+l[2]])

# cresta por la que caminan en S2 (ajustada maximizando la altura en perpendicular)
def cresta(p0,p1,n=40,ancho=9):
    P=[]; p0,p1=np.array(p0,float),np.array(p1,float); d=(p1-p0)/np.linalg.norm(p1-p0); nn=np.array([-d[1],d[0]]); o=np.linspace(-ancho,ancho,73)
    for k in range(n):
        c=p0+(p1-p0)*k/(n-1); h=altura(c[0]+nn[0]*o,c[1]+nn[1]*o); j=np.argmax(h-.012*o**2*0); P.append(c+nn*o[j])
    P=np.array(P); ker=np.ones(7)/7; Q=np.pad(P,((3,3),(0,0)),mode='edge'); return np.stack([np.convolve(Q[:,i],ker,'valid') for i in(0,1)],1)
CRESTA=None; S2C0,S2C1=(1622,1322,27.),(1617,1327,33.)
def en_cresta(m,A,B):
    global CRESTA
    if CRESTA is None: CRESTA=cresta(A,B)
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(CRESTA,axis=0),axis=1))]; g=lambda q:np.array([np.interp(q,s,CRESTA[:,0]),np.interp(q,s,CRESTA[:,1])]); a,b=g(m-.6),g(m+.6); return g(m),float(np.degrees(np.arctan2(b[1]-a[1],b[0]-a[0])))

# tramos de accion rapida (giros, parpadeos): aqui no se interpola, se renderizan todos los fotogramas
RAPIDO=dict(S3=[(.80,1.06),(1.85,2.76),(3.48,3.76),(4.05,4.95)],S4=[(.33,.62),(1.64,1.90),(2.02,3.25),(4.68,4.96)],S7=[(1.08,1.36),(2.78,3.06)])

# ---------------- planos ----------------
S2A,S2B=(1548,1371),(1600,1377)   # tramo de cresta (se afina en localizaciones)
def S1(t):
    T=7.; k=t/T; e=sm(0,1,k); sun=nrm([.30+.02*k,.95,-.445+.075*k]); cam=dict(pos=(-.03+.05*k,-.18,1.118-.004*k),tgt=(.10+.05*k,1.,.80),fov=60-3*k,roll=-.10+.03*k)
    return dict(cam=cam,world=dict(mode=1,sun=sun,planetDir=nrm([-.42+.0*k,.8,-.03]),planetR=.17,time=t),post=dict(fade=sm(.2,1.8,t),bloom=.13,streak=.75,thr=1.6,grain=.026),capsula=t)
def S2(t):
    k=t/7.; e=ease(-.25,1.15,k); cam=dict(pos=lerp(S2C0,S2C1,e),tgt=lerp((1520,1440,24.5),(1512,1440,23.5),e),fov=43)
    m=9+t*1.0; xy,ru=en_cresta(m,S2A,S2B); xy2,ru2=en_cresta(m+2.7,S2A,S2B); A=en_mundo(andar(t),xy,ru); l=np.array([xy2[0],xy2[1],float(altura(*xy2))+1.75]); B=pix(t,l,ru-90,tilt=-9)
    return dict(cam=cam,world=dict(time=t,smokeOn=1,smoke=(1010,2060,0),dust=1.0,actor=(*xy,float(altura(*xy)),1.86),actor2=(*xy2,float(altura(*xy2)),-1.9)),astro=A,robot=B,centro=(*xy,float(altura(*xy))+1),caja=3.4,post=dict(tint=(1.02,1,.98),bloom=.13),motas=.5)
def S3(t):
    z=float(altura(1700,1300)); b=np.array([1700.,1302.]); ru=14; d=az(ru)[:2]; xy=b+d*(t*1.0); gz=lambda q:float(np.mean([altura(q[0]+i,q[1]+j) for i in(-1,0,1) for j in(-1,0,1)])); g=gz(xy); A=en_mundo(andar(t+.3),xy,ru,g)
    gb=ease(1.9,2.7,t)*(1-ease(4.1,4.9,t)); yaw=-10*gb; A['cabeza']['r'][2]+=yaw; hd=np.array([*xy,g])
    B=pix(t,local(hd,ru,(.10,1.18+.08*sin(t*.9),1.70)),ru-90-8*sin(t*.8)-128*gb,tilt=-10*(1-gb),blink=parpadeo(t,(.9,2.35,3.6)),ojo=(-.3*gb,.1))
    cd=az(128); lat=az(38); cp=np.array([*(xy-cd[:2]*3.5+lat[:2]*(.62-.10*t/5.5)),g+1.42])+mano(t,.010); tg=np.array([*(xy+lat[:2]*.46),g+1.60])+mano(t,.008,3)
    return dict(cam=dict(pos=cp,tgt=tg,fov=40),world=dict(time=t+20,dust=1.0),astro=A,robot=B,foco=(3.35,1.6),desenfoque=11,post=dict(tint=(1.02,1,.98),bloom=.16),motas=1.0,hd='S3')
CB=np.array([1960.,1760.])
def S4(t):
    g=float(altura(*CB)); ru=92; hd=np.array([*CB,g]); gi=ease(2.7,4.3,t); A=en_mundo(quieto(t,yaw=30*(1-gi)-2*gi,pitch=1-2.5*gi,roll=3*(1-gi)),CB,ru,g); al=sm(.7,1.2,t)
    B=pix(t+3,local(hd,ru,(-.60-.04*gi,.20-.10*gi,1.70+.07*gi)),ru-90-62*(1-ease(2.2,3.2,t))+4,tilt=2+7*gi,roll=5*al*(1-gi),blink=parpadeo(t,(.45,1.75,2.15,4.8)),alerta=al,ojo=(0,.15*gi))
    pu=.5+.5*sin(2*pi*2.6*t); am=al*(1-.0*gi); oj=lerp((.20,.72,1.0),(1.,.30,.05),am); en=lerp(4.5,1.6+3.4*pu,am)
    hc=local(hd,ru,(0,.0,1.70)); cp=hc+az(73,-4)*lerp(1.80,1.38,ease(0,5.5,t))+mano(t,.0035); tg=lerp(local(hd,ru,(-.29,.06,1.70)),local(hd,ru,(-.13,.04,1.72)),ease(1.5,5.,t))+mano(t,.002,2)
    return dict(cam=dict(pos=cp,tgt=tg,fov=34),world=dict(time=t+30,dust=.8,**ANILLO),astro=A,robot=B,ojo=(*oj,float(en)),foco=(float(lerp(1.63,1.21,ease(0,5.5,t))),2.0),desenfoque=17,post=dict(tint=(1.02,1,.98),bloom=.13),motas=.8,hd='pf')
def S5(t):
    g=float(altura(*CB)); ru=88; hd=np.array([*CB,g]); e=ease(.1,5.6,t); A=en_mundo(quieto(t,yaw=2+4*sin(t*.4),pitch=2+7*e),CB,ru,g); B=pix(t+5,local(hd,ru,(.92+.25*e,.25,1.62+.16*e)),ru-90-6,tilt=6+6*e,alerta=.8)
    fw=az(ru+1.5); la=az(ru-88.5); cp=hd+fw*lerp(-1.45,-4.3,e)+la*lerp(.06,1.15,e)+np.array([0,0,float(lerp(1.50,1.92,e))])+mano(t,.007); tg=np.array([2036+18*(1-e),2600,g+lerp(40,104,e)])
    return dict(cam=dict(pos=cp,tgt=tg,fov=64),world=dict(time=t+40,dust=1.1,actor=(*hd,1.86),**ANILLO),astro=A,robot=B,post=dict(bloom=.12),motas=.7,hd='S5')
S6P=np.array([2126.2,2214.5])
def giro(t): return (.42+1.6*ease(1.4,8.5,t)+.22*max(t-3,0),.65+2.5*ease(1.8,8.5,t)+.34*max(t-3,0))
def eco(t): return dict(ringOn=sm(.0,1.,(t-.9)/4.4),portal=ease(2.6,6.8,t)*.92)
def S6(t):
    ru=101; v=1-sm(.9,1.7,t); xy=S6P+az(ru)[:2]*(.95*(min(t,1.7)-max(0,min(t,1.7)-.9)**2/1.6)); g=float(altura(*xy)); hd=np.array([*xy,g]); an=andar(t+.1,amp=max(v,.02)); q=quieto(t,pitch=14); A=an if v>.05 else q
    if v>.05:
        for n in an: 
            if n in q and 'r' in q[n]: an[n]['r']=[a*v+b*(1-v) for a,b in zip(an[n]['r'],q[n]['r'])]
        an['pelvis']['l'][2]=an['pelvis']['l'][2]*v+.955*(1-v)
    A=en_mundo(A,xy,ru,g); re=sm(2.4,3.6,t); B=pix(t,local(hd,ru,(1.25,.3-.9*re,1.75+.1*sin(t))),ru-90,tilt=8,alerta=1); c0=np.array([2130.,2203.]); e=ease(-1,8.,t); cp=np.array([c0[0]-1.5*e,c0[1]+4.*e,float(altura(*c0))+1.15+.7*e])+mano(t,.010+.03*sm(3,7,t)); tg=np.array([2056,2600,92+20*e])
    r=giro(t); return dict(cam=dict(pos=cp,tgt=tg,fov=76),world=dict(time=t,dust=1.2,ringA=r,exposure=1-.16*sm(3,7,t),actor=(*hd,1.86),**ANILLO,**eco(t)),astro=A,robot=B,centro=hd+[0,0,1.0],caja=3.2,eco=dict(e=float(eco(t)['portal']*52000+eco(t)['ringOn']*9000)),post=dict(bloom=.14,streak=.55),motas=.5,rocas=sm(3.0,7,t),t_roca=t,hd='S6')
def S7(t):
    ru=100; xy=S6P+az(101)[:2]*1.1; g=float(altura(*xy)); hd=np.array([*xy,g]); T=t+7.; e=ease(-.5,4.8,t); fl=1+.10*sin(t*23)+.08*sin(t*37+1); A=en_mundo(quieto(t,yaw=-3+3*e,pitch=9),xy,ru,g)
    B=pix(t*1.3,local(hd,ru,(-.78-.05*e,-.22-.20*e,1.74)),ru-90+8,tilt=9,alerta=1,blink=parpadeo(t,(1.2,2.9)),ojo=(.1,.3)); hc=local(hd,ru,(0,0,1.70)); cp=hc+az(ru-31,-9)*lerp(1.62,1.22,e)+mano(t,.005); tg=lerp(local(hd,ru,(-.13,.05,1.715)),local(hd,ru,(-.03,.07,1.72)),e)+mano(t,.003,2)
    w=dict(time=T,dust=.9,ringA=giro(T),**ANILLO,ringOn=1,portal=.92+.08*sm(0,4,t),exposure=.84)
    return dict(cam=dict(pos=cp,tgt=tg,fov=34),world=w,astro=A,robot=B,ojo=(.5,.85,1.,9),eco=dict(e=float(82000*fl*(.75+.5*e))),foco=(float(lerp(1.45,1.05,e)),2.0),desenfoque=16,post=dict(bloom=.15,streak=.6),motas=.8,azul=1,sunE=7,hd='pf')
def S8(t):
    b=ease(.15,.55,t); T=t+11.5; sh=-1 if t<.35 else 30+ (t-.35)*165; c0=np.array([2133.,2196.]); g=float(altura(*c0)); a=.02+.20*b; cp=np.array([c0[0],c0[1]-2.2*t,g+2.4+.8*t])+mano(t*6,a*.35); tg=np.array([2050,2600,90+14*b])+mano(t*7,a*9,2)
    xy=S6P+az(101)[:2]*1.1; gg=float(altura(*xy)); hd=np.array([*xy,gg]); A=en_mundo(quieto(t,pitch=16),xy,101,gg); k=ease(.6,1.5,t)
    for s,o in(('L',-1),('R',1)): A['hombro'+s]['r']=[3+72*k,o*(8+10*k),0]; A['codo'+s]['r']=[17+62*k,0,0]
    A['torso']['r'][0]+=-9*k; A['cadera'+'R']['r'][0]-=18*k; A['cabeza']['r'][0]-=24*k; B=pix(t*2,local(hd,101,(1.1,-.6-1.4*k,1.7)),11,tilt=8+20*k,alerta=1)
    w=dict(time=T,dust=1.2,ringA=(giro(T)[0]+t*.6*b,giro(T)[1]+t*.9*b),**ANILLO,ringOn=1,portal=1,beam=b,shock=sh,volSteps=72,exposure=.80-.18*b); wh=ease(2.05,2.95,t)
    return dict(cam=dict(pos=cp,tgt=tg,fov=80),world=w,astro=A,robot=B,centro=hd+[0,0,1.0],caja=3.4,eco=dict(e=float(52000+80000*b)),post=dict(bloom=.16+.10*wh,streak=.65,white=wh*wh*7),motas=.8,rocas=1,t_roca=t+7.5,hd='S6')
def S9(t): return dict(titulo=t)
FN=dict(S1=S1,S2=S2,S3=S3,S4=S4,S5=S5,S6=S6,S7=S7,S8=S8,S9=S9)
def en(fr):
    for n,d in PLANOS:
        if fr<INI[n]+d: return n,(fr-INI[n])/FPS
# caja de recorte de los personajes en pantalla
def proj(p,W,H,x):
    fw,r,u=cam_basis(p['pos'],p['tgt'],p.get('roll',0)); d=np.asarray(x,float)-np.asarray(p['pos'],float); z=d@fw; tx=np.tan(np.radians(p['fov'])/2); return (.5+.5*(d@r)/(z*tx))*W,(.5-.5*(d@u)/(z*tx*H/W))*H,z
