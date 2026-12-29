"""ECO vertical 9:16 a 120 fps — orquestador. El capitulo se elige con ECO_CAP=planos1v | planos2.
  python pelicula2.py jobs [--w 3840] [--spp 10] [--planos S1,S2] [--ralo 1]   trabajos de Blender (claves + vectores)
  python pelicula2.py parches [--planos S7]                                     trabajos de los trozos calculados fotograma a fotograma (parches.py)
  python pelicula2.py comp A B salida.mp4 [--w 3840]                           compone [A,B) a 120 fps
  python pelicula2.py retoca A B salida.mp4 anterior.mp4                       rehace solo los fotogramas con parche de un tramo ya montado
  python pelicula2.py foto f1,f2,.. hoja.jpg [--w 960] [--col 3]"""
import sys, json, os, subprocess, glob, time
import importlib
CAP=os.environ.get('ECO_CAP','planos2'); PL=importlib.import_module(CAP); globals().update({k:v for k,v in vars(PL).items() if not k.startswith('_')})
import pelicula as P1, sombra as SB, marte as MT
from pelicula import disco, gauss, bokeh, pega, texto
dims=lambda W:(W,int(round(W*16/9/2))*2)   # vertical
import inter as IT, parches as PA
from ritmo import completa, afina
from inter import instante
arg=lambda k,d: type(d)(sys.argv[sys.argv.index(k)+1]) if k in sys.argv else d
OUT=os.environ.get('ECO_OUT2','/tmp/eco_out2')+'/'+CAP; NT=1
fclave=lambda W,n,t,r='':f'{OUT}/pers{W}/{n}_{int(round(t*12000)):06d}{r}.exr'      # el nombre es el instante (centesimas de fotograma)
findice=lambda W,n:f'{OUT}/pers{W}/{n}.json'      # instante -> [t, clave anterior, clave siguiente] con las que se calcularon sus vectores
ffirma=lambda W,n:f'{OUT}/pers{W}/firma_{n}.json'      # instante -> firma del estado con el que se mando renderizar
J=lambda o:json.loads(json.dumps(o,default=lambda q:np.asarray(q).tolist()))
LUZMUNDO=('mode','time','trees','med','planetDir','planetR','aurora','tun','exposure','gate','dust','ringC','ringRot','ringVis','ringA','ringOn','portal','smoke','smokeOn')
def puntos(s): # articulaciones visibles + holgura, para recortar el render
    Q=[]
    for n,JJ in(('noa',RG.AST),('viejo',RG.AST),('pix',RG.PIX)):
        if n in s and n not in s.get('oculta',[]):
            for j in(JJ if n!='pix' else ['pcuerpo']): Q.append((RG.mundo(s[n],j,JJ)[1],.36 if n=='viejo' else .34 if j in('pecho','pcuerpo','cabeza','cara') else .20))
    if 'viejo' in s:   # la roca donde se apoya
        R_,o=RG.mundo(s['viejo'],'root'); Q+=[(o+R_@np.array(v),.15) for v in((-1.05,.25,0),(1.05,.35,0),(-.8,-.9,.2),(.85,-.9,.2),(-.5,-.8,1.05),(.5,-.8,1.05))]
    return Q
def firma(s): # donde esta cada pieza (mm). Si luego cambia la actuacion, las poses ya hechas dejan de encajar con las nuevas y el personaje temblaria al pasar de unas a otras
    v=[1000*float(x) for n,JJ,Z in(('noa',RG.AST,('pelvis','pecho','cabeza','manoL','manoR','pieL','pieR')),('viejo',RG.AST,('pecho','cabeza','manoL','manoR')),('pix',RG.PIX,('pcuerpo','iris','aletbL','aletbR'))) if n in s for z in Z for x in RG.mundo(s[n],z,JJ)[1]]
    c=s['cam']; return [round(x,2) for x in v+[1000*float(x) for x in(*c['pos'],*c['tgt'])]+[10*float(c['fov'])]]
def caducadas(n,W,ya,F_): # aparta (.vieja) las poses hechas con otra actuacion
    V=[k for k,v in ya.items() if k in F_ and (lambda a,b:len(a)!=len(b) or max(abs(x-y) for x,y in zip(a,b))>.25)(F_[k],firma(FN[n](v[0])))]
    for k in V:
        for r in('','r'):
            f=fclave(W,n,ya[k][0],r)
            if os.path.exists(f): os.replace(f,f+'.vieja')
        del ya[k]
    if V: print(n,len(V),'poses de una actuacion anterior: se rehacen')
def espejo(cam): fw,r,u=cam_basis(cam['pos'],cam['tgt'],cam.get('roll',0)); M=np.array([1,1,-1.]); return np.asarray(cam['pos'])*M,fw*M,u*M
def caja(s,W,H,rf=False):
    cam=s['cam']; p,fw,u=(espejo(cam) if rf else (np.asarray(cam['pos']),*[cam_basis(cam['pos'],cam['tgt'],cam.get('roll',0))[i] for i in(0,2)])); r=np.cross(fw,u); tx=np.tan(np.radians(cam['fov'])/2); X=[];Y=[]
    for q,m in puntos(s):
        d=q-p; z=d@fw
        if z<.12: return 0,0,W,H
        k=W/(2*tx*z); x,y=W/2+(d@r)*k,H/2-(d@u)*k; X+=[x-m*k,x+m*k]; Y+=[y-m*k,y+m*k]
    return max(min(X),0),max(min(Y),0),min(max(X),W),min(max(Y),H)
def marco(s,out,A_,B_,rf,mapa,c=None): # un fotograma de un trabajo de Blender. c: recorte en px (si no, todo el personaje)
    cam=s['cam']; fw,r,u=cam_basis(cam['pos'],cam['tgt'],cam.get('roll',0)); p=np.asarray(cam['pos'],float)
    if rf: p,fw,u=espejo(cam)
    x0,y0,x1,y1=c or caja(s,A_,B_,rf); f=dict(out=out,cam=p,fwd=fw,up=u,tanx=float(np.tan(np.radians(cam['fov'])/2)),crop=[max(x0-3,0)/A_,1-min(y1+3,B_)/B_,min(x1+3,A_)/A_,1-max(y0-3,0)/B_])
    for k in('noa','viejo','pix','exp_noa','exp_viejo','oculta','cl_noa','cl_viejo','alta_viejo','baja_viejo','baliza','limpio','ojo','luces','sunE'): 
        if k in s: f[k]=s[k]
    if 'foco' in s and not rf: f['dof']=list(s['foco'])
    if s['hd']=='pf': f['hdri']=mapa
    return J(f)
def trabajo(s0,L,est,W,RW,RH,rf,spp): oc=s0.get('oculta',[]); return dict(res=list(dims(int(W*.40)//2*2)) if rf else [RW,RH],spp=max(spp-3,4) if rf else s0.get('spp',spp),hdri=next(f for f in L if not f.get('fantasma')).get('hdri',est),mundoE=s0.get('mundoE',2.3 if s0['world'].get('mode',0)==2 else 1),sun=list(map(float,SOL['dir'])),sunCol=list(SOL['col']),sunE=SOL['E'] if s0['world'].get('mode',0)!=3 else 0,noa='noa' in s0 and 'noa' not in oc,viejo='viejo' in s0,pix='pix' in s0 and 'pix' not in oc,frames=L)
def _cara(s,oc): k='noa' if 'noa' in s and 'noa' not in oc else 'viejo'; R_,p=RG.mundo(s[k],'cabeza'); return tuple(p+R_@np.array([0,.02,.148]))      # desde donde se mira el mundo para iluminar
def trabajos():
    W=arg('--w',2160); spp=arg('--spp',10); solo=arg('--planos',''); ralo=arg('--ralo',1); os.makedirs(f'{OUT}/pers{W}',exist_ok=True); os.makedirs(f'{OUT}/hdri',exist_ok=True); JD=f'{OUT}/jobs{W}'; os.makedirs(JD,exist_ok=True)
    for q in glob.glob(JD+'/*.json'):
        if not solo or os.path.basename(q).split('_')[0] in solo.split(','): os.remove(q)
    for n,d in PLANOS[:-1]:
        if (solo and n not in solo.split(',')) or 'noa' not in FN[n](.01) and 'viejo' not in FN[n](.01): continue
        ya=json.load(open(findice(W,n))) if os.path.exists(findice(W,n)) else {}; ya={k:v for k,v in ya.items() if os.path.exists(fclave(W,n,v[0]))}; vista=ralo>1 or '--en' in sys.argv; T=tiempos(n); F_=json.load(open(ffirma(W,n))) if os.path.exists(ffirma(W,n)) else {}
        if ya and not vista: caducadas(n,W,ya,F_)
        if ya and not vista: q=[v[0] for v in ya.values()]; T=completa(FN[n],sorted({*q,*[x for x in T if min(abs(x-y) for y in q)>.13 or x in(T[0],T[-1])]}),FN[n](.01).get('salto',72)*1.4)      # se aprovecha lo ya hecho
        if not vista: k=lambda t:f'{int(round(t*12000)):06d}'; T=[q[0] for q in afina(FN[n],[ya.get(k(t),[t,T[i-1] if i else None,T[i+1] if i+1<len(T) else None]) for i,t in enumerate(T)],arg('--px',5.))]      # y se anaden poses donde dos vecinas no coincidirian
        S=[FN[n](t) for t in T]; s0=FN[n](d*.5); RW,RH=dims(int(W*.5*s0.get('escala',1))//2*2);  oc=s0.get('oculta',[])
        hp=lambda s:_cara(s,oc)
        est=f'{OUT}/hdri/{s0["hd"]}.hdr'
        if s0['hd']!='pf' and (not os.path.exists(est) or s0['hd']==n): hdri(est,hp(s0),threads=4,**{k:v for k,v in s0['world'].items() if k in LUZMUNDO})
        mapa=lambda i:f'{OUT}/hdri/{n}_{int(round(T[i]*12000)):06d}.hdr'
        cuadro=lambda i,rf:marco(S[i],fclave(W,n,T[i],'r' if rf else ''),*(dims(int(W*.40)//2*2) if rf else (RW,RH)),rf,mapa(i))
        ii=[i for i in range(len(T)) if i%ralo==(ralo//2 if ralo>1 else 0)]
        if '--en' in sys.argv: ii=sorted({int(np.argmin(np.abs(np.array(T)-float(x)))) for x in sys.argv[sys.argv.index('--en')+1].split(',')})
        falta={rf:[i for i in ii if vista or not os.path.exists(fclave(W,n,T[i],'r' if rf else ''))] for rf in((False,True) if s0.get('refl') else (False,))}
        if s0['hd']=='pf':
            for i in sorted({i for q in falta.values() for i in q}): hdri(mapa(i),hp(S[i]),W=1024,n=360,threads=4,**{k:v for k,v in S[i]['world'].items() if k in LUZMUNDO})
        for rf,pd in falta.items():
            L=[i for i in range(len(T)) if not rf or vista or i%2==0 or i==len(T)-1]      # el reflejo, roto por las olas, lleva la mitad de poses
            if rf and not vista: json.dump({f'{int(round(T[i]*12000)):06d}':[T[i],T[L[k-1]] if k else None,T[L[k+1]] if k+1<len(L) else None] for k,i in enumerate(L)},open(findice(W,n+'r'),'w'))
            pd=[k for k,i in enumerate(L) if i in pd]
            if not pd: continue
            tam=(16 if not rf else 26) if ralo==1 and '--en' not in sys.argv else 99; nc=max(1,round(len(pd)/tam))
            for c in range(nc):
                q=pd[c*len(pd)//nc:(c+1)*len(pd)//nc]; L_=[]
                if ralo==1 and '--en' not in sys.argv:
                    for k in range(max(q[0]-1,0),min(q[-1]+2,len(L))): f=cuadro(L[k],rf); f['fantasma']=k not in q; L_.append(f)
                else: L_=[cuadro(L[k],rf) for k in q]
                json.dump(trabajo(s0,L_,est,W,RW,RH,rf,spp),open(f'{JD}/{n}_{"r" if rf else "a"}{c:02d}.json','w'))
        if not vista: json.dump({**{k:v for k,v in F_.items() if k in ya},**{q:firma(S[i]) for i in ii for q in[f'{int(round(T[i]*12000)):06d}'] if q not in ya}},open(ffirma(W,n),'w'))
        for i in ii: ya.setdefault(f'{int(round(T[i]*12000)):06d}',[T[i],None if vista or i==0 else T[i-1],None if vista or i==len(T)-1 else T[i+1]])
        json.dump(ya,open(findice(W,n),'w')); print(n,len(ii),'claves',sum(not os.path.exists(fclave(W,n,T[i])) for i in ii),'por hacer',RW,'+reflejo' if s0.get('refl') else '',flush=True)
def trabajos_parches():
    """trabajos de Blender de los parches (parches.py): un trozo pequeno por fotograma, sin vectores"""
    W=arg('--w',2160); spp=arg('--spp',10); solo=arg('--planos',''); JD=f'{OUT}/jobs{W}'+arg('--dir','p'); os.makedirs(JD,exist_ok=True); [os.remove(q) for q in glob.glob(JD+'/*.json')]
    for n,d in PLANOS[:-1]:
        if (solo and n not in solo.split(',')) or 'noa' not in FN[n](.01) and 'viejo' not in FN[n](.01): continue
        s0=FN[n](d*.5); RW,RH=dims(int(W*.5*s0.get('escala',1))//2*2); oc=s0.get('oculta',[]); est=f'{OUT}/hdri/{s0["hd"]}.hdr'; L=[]; hechos=0
        par=PA.parpadea(FN[n],claves(n,W)[0]); x=findice(W,n); enteras={round(v[0]*12000) for v in json.load(open(x)).values()} if os.path.exists(x) else set()
        for k in range(int(round(d*120))):
            t=k/120
            ent=round(t*12000) in enteras      # ahi ya hay (o habra) una pose completa: solo hacen falta las piezas que ese modelo no tenia (la cana flexible de la bota)
            if ent and not any(z[:4]=='cana' for z,_,_ in PA.TRAMOS.get(CAP,{}).get(n,[])): continue
            s=FN[n](t); mapa=f'{OUT}/hdri/{n}_{int(round(t*12000)):06d}.hdr'
            for z,(P,h) in PA.zonas(CAP,n,t,s,RW,RH,par(t)).items():
                if ent and z[:4]!='cana': continue
                c=PA.recorte(P,h,RW,RH); out=fclave(W,n,t,'_'+z)
                if c[2]-c[0]<20 or c[3]-c[1]<20: continue
                if os.path.exists(out): hechos+=1; continue
                if s0['hd']=='pf' and not os.path.exists(mapa): hdri(mapa,_cara(s,oc),W=1024,n=360,threads=arg('--hilos',4),**{k:v for k,v in s['world'].items() if k in LUZMUNDO})
                L.append(marco(s,out,RW,RH,False,mapa,c))
        nc=max(1,round(len(L)/arg('--tam',28))) if L else 0
        for c in range(nc): json.dump(trabajo(s0,L[c::nc],est,W,RW,RH,False,spp),open(f'{JD}/{n}_p{c:02d}.json','w'))
        if L or hechos: print(n,len(L),'parches por hacer',hechos,'hechos',flush=True)
_T={}
def claves(n,W,rf=''): # poses disponibles: (instantes, [anterior, siguiente], ancho)
    if (n,W,rf) not in _T:
        for w in(W,2160):
            x=findice(w,n+rf) if os.path.exists(findice(w,n+rf)) else findice(w,n); q=sorted(v for v in json.load(open(x)).values() if os.path.exists(fclave(w,n,v[0],rf))) if os.path.exists(x) else []
            if q: break
        _T[n,W,rf]=(np.array([v[0] for v in q]),q,w)
    return _T[n,W,rf]
_CS={}
def cascos(n,t,rf=''): # donde cae cada casco en pantalla: (x, y, radio) en fraccion del ancho
    if rf: return ()
    if (n,t) not in _CS:
        if len(_CS)>40: _CS.clear()
        s=FN[n](t); o=[]
        for k in('noa','viejo'):
            if k in s and k not in s.get('oculta',[]): R_,p=RG.mundo(s[k],'cabeza'); x,y,z=proj(s['cam'],1.,16/9,p+R_@np.array([0,.0,.150])); (o.append((round(float(x),5),round(float(y),5),round(float(.150/(2*z*np.tan(np.radians(s['cam']['fov'])/2))),5))) if z>.3 else None)
        _CS[n,t]=tuple(o)
    return _CS[n,t]
def personaje(n,t,W,rf=''):
    q=_personaje(n,t,W,rf)
    if rf or q is None: return q
    w=claves(n,W)[2]; H_,W_=q[2]
    for z,(P,h) in PA.zonas(CAP,n,t,FN[n](t),W_,H_).items():
        fn=fclave(w,n,t,'_'+z)
        if os.path.exists(fn): q=PA.pega(q,fn,P,h,cascos(n,t))
    return q
def _personaje(n,t,W,rf=''):
    T,q,w=claves(n,W,rf)
    if not len(T): return None
    i=int(np.clip(np.searchsorted(T,t+1e-6)-1,0,len(T)-1)); j=min(i+1,len(T)-1); g=lambda k:fclave(w,n,T[k],rf)
    if t<T[0]-1e-6 or T[j]-T[i]>.26 or (j==i and t-T[i]>.06) or q[i][1:]==[None,None]:   # vista previa: la clave mas cercana
        k=int(np.abs(T-t).argmin()); return instante(g(k),T[k],(None,None),None,T[k]+1,(None,None),T[k],cascos(n,T[k],rf)) if abs(T[k]-t)<(.6 if W<2000 else .05) else None
    return instante(g(i),T[i],q[i][1:],g(j) if j>i else None,T[j] if j>i else T[i]+1,q[j][1:],t,cascos(n,T[i],rf),cascos(n,T[j],rf))
# ------------------------------------------------------------ elementos
def reparte(tx,mx=27): # lineas equilibradas, sin palabras sueltas al final
    from itertools import combinations
    w=tx.split()
    for n in range(1,5):
        C=[[' '.join(w[a:b]) for a,b in zip((0,)+c,c+(len(w),))] for c in combinations(range(1,len(w)),n-1)]; C=[q for q in C if max(map(len,q))<=mx]
        if C: return min(C,key=lambda q:max(map(len,q))-min(map(len,q))-9*sum(l[-1] in '.,…' for l in q[:-1]))
    return [tx]
def subtitulos(out,n,t,W,H):
    for pl,a,b,tx,*alt in SUBS: # alt: altura y centro horizontal opcionales del texto (fracciones de H y de W), para no tapar a Noa
        if pl!=n or not a<t<b: continue
        al=sm(a,a+.35,t)*(1-sm(b-.35,b,t)); px=int(W*.046); L_=tx.split('\n') if '\n' in tx else reparte(tx)
        for i,l in enumerate(L_):
            m=texto(l,px,'SemiBold',W*.0004); h,w=m.shape; x=int(W*(alt[1] if len(alt)>1 else .5)-w/2); y=int(H*(alt[0] if alt else .735)+(i-(len(L_)-1)/2)*px*1.32)-h//2; q=26; sh=cv2.GaussianBlur(np.pad(m,q),(0,0),W*.0038); S=np.s_[y-q:y+h+q,x-q:x+w+q]; r=out[S].astype(np.float32); r*=1-np.clip(sh*1.15,0,.66)[...,None]*al; k=np.pad(m,q)[...,None]*al; out[S]=np.clip(r*(1-k)+np.array([248,246,240],np.float32)*k,0,255)
MB=np.random.default_rng(17).random((420,3)); MS=np.random.default_rng(18).random((420,4))
def luciernagas(s,W,H,t):
    b=np.zeros((H//2,W//2,3),np.float32); cam=s['cam']; p=np.asarray(cam['pos'],float); box=np.array([11.,11.,5.]); w=np.array([.10,.05,.07])*t; q=(MB*box+w+np.stack([.35*sin(t*.7+MS[:,0]*40),.35*sin(t*.6+MS[:,1]*40),.22*sin(t*.9+MS[:,2]*40)],1)-p+box/2)%box-box/2+p; zf=s.get('foco',(9,))[0]
    for k in range(int(420*s['motas'])):
        x,y,z=proj(cam,W/2,H/2,q[k])
        if z<.45 or q[k][2]<.03 or not(-30<x<W/2+30 and -30<y<H/2+30): continue
        r=max(W/2160*(1.3+1.2*MS[k,0]),W/2160*13*abs(1/z-1/zf)); 
        if r>W/2160*24: continue
        f=min(1,3.2/(r*2160/W)**1.5)*(.25+.75*max(sin(t*(1.2+1.6*MS[k,1])+MS[k,2]*50),0)**2)*min(1,(z-.45)*1.5)*min(1,8/z); c=np.array([.12,.95,.95]) if MS[k,3]<.62 else(np.array([.45,.35,1.2]) if MS[k,3]<.85 else np.array([.5,1.1,.45])); disco(b,x,y,r,c*f*2.6); 
        if r<W/2160*4: gauss(b,x,y,r*3.5,c*f*.22)
    return b
def salpica(img,s,n,t,W,H): # gotas balisticas en cada pisada
    E_=[]
    if CAP!='planos2': return
    if n=='S4': E_=[(q-4*TP,x,yy+40-V*4*TP,1.) for q,p,yy,x in pisadas(0,t+4*TP)]+[(q,x,y,1.15,(1.25,.62,.16)) for q,x,y in PL.FANT]   # las ajenas, en ambar
    if n=='S6': E_=[(q-2*TP,x+32.6,yy+174.5-V*2*TP,.8) for q,p,yy,x in pisadas(0,t+2*TP)]
    if n=='S2': E_=[(-.03,0,-.1,2.2),(-.03,.2,.3,1.4),(1.52,.24,.4,.5),(3.04,.12,-.42,.4),(3.76,.11,.1,.6)]
    b=None
    for i,(t0,x,y,am,*co) in enumerate(E_):
        a=t-t0; co=co[0] if co else (.25,.95,1.15)
        if not 0<a<.75: continue
        r=np.random.default_rng(int(1000+t0*97+i)); 
        if b is None: b=np.zeros((H//2,W//2,3),np.float32)
        for k in range(int(26*am)):
            an=r.random()*6.28; vh=(.25+.9*r.random())*am**.5; vz=(.5+1.5*r.random())*am**.5; p=np.array([x+cos(an)*(.06+vh*a),y+.05+sin(an)*(.09+vh*a),.01+vz*a-3.6*a*a])
            if p[2]<0: continue
            X,Y,z=proj(s['cam'],W/2,H/2,p); sz=(.0030+.0050*r.random()**2)*W/2/(2*z*np.tan(np.radians(s['cam']['fov'])/2)); f=(1-a/.75); disco(b,X,Y,max(sz,.5*W/2160+.3),np.array(co)*f*(.35+.9*r.random())*min(1,sz/(.5*W/2160+.3)))
    if b is not None: img+=cv2.resize(b,(W,H),interpolation=cv2.INTER_LINEAR)
def titulo(t,W,H,blanco=False):
    tx1,tin=TITULO; im=np.zeros((H,W,3),np.float32); w,h=W*2,H*2; g=np.zeros((h,w),np.uint8); k=w/1080.; cy=h*.420; Rr=100*k; th=max(1,int(8.5*k)); A=cv2.LINE_AA; X=[w/2-318*k,w/2,w/2+318*k]; t0=.45 if blanco else .55; e=ease(t0,t0+1.0,t); hz=int(H*.560)
    if blanco: q,_=render(params(W,H,dict(pos=(0,-1.3,1.6),tgt=(.3+.01*t,.2,2.6),fov=40),mode=1,sun=nrm([.3,-.9,-.5]),planetDir=nrm([0,-1,0]),planetR=.05),NT,False); im+=q*.55*sm(.5,1.8,t)
    for o,dl in((-1,0),(0,.10),(1,.20)): q=ease(t0+dl,t0+.75+dl,t); y=cy+o*(Rr-th/2); Lb=2*Rr*.86*(1 if o else .82); cv2.line(g,(int(X[0]-Rr*.86),int(y)),(int(X[0]-Rr*.86+Lb*q),int(y)),255,th,A) if q>0 else 0
    cv2.ellipse(g,(int(X[1]),int(cy)),(int(Rr-th/2),)*2,0,42,42+276*e,255,th,A) if e>0 else 0
    for rr,sx,ro in((1,1,0),(.66,.42+.5*abs(cos(t*.55+1.9)),-24-9*t),(.40,.36+.5*abs(cos(t*.8+.4)),38+14*t)): cv2.ellipse(g,(int(X[2]),int(cy)),(int((Rr-th/2)*rr),max(2,int((Rr-th/2)*rr*sx))),ro,-90,-90+360*e,255,max(1,int(th*(1 if rr==1 else .55))),A) if e>0 else 0
    g=(cv2.resize(g,(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)/255)[...,None]; xs=np.linspace(0,1,W,dtype=np.float32)[None,:,None]; sw=np.exp(-((xs-(-.1+1.25*sm(.7,2.2,t)))/.09)**2); im=im*(1-g)+g*np.array([.90,.97,1.0],np.float32)*(.75+2.6*sw)*sm(t0-.05,t0+.25,t); T_=np.array(tin); b=np.zeros((H//2,W//2,3),np.float32); fx,fy=X[2]/4,cy/4; f=(sm(1.1,1.7,t) if blanco else sm(.18,.50,t))*(1+.12*sin(t*19)); gauss(b,fx,fy,W/2160*5,(T_*6+8)*f); gauss(b,fx,fy,W/2160*30,T_*1.05*f); im+=cv2.resize(b,(W,H))
    if blanco: c=ease(0,.95,t); sg=W*(3.*(1-c)**3+.006); gx,gy=lerp((W/2,H/2),(fx*2,fy*2),ease(.2,.9,t)); yy,xx=np.ogrid[:H,:W]; im+=(np.exp(-((xx-gx)**2+(yy-gy)**2)/(2*sg*sg))*(1-sm(.8,1.15,t))*14).astype(np.float32)[...,None]*lerp((1,1,1),(.5,.85,1.3),sm(.1,.7,t)).astype(np.float32)
    else:
        yy=np.arange(hz,H,dtype=np.float32); d=(yy-hz)/(H-hz); xx=np.arange(W,dtype=np.float32); mx=np.broadcast_to(xx[None],(len(yy),W)).copy(); s_=2160/W; amp=(W*.0018+W*.0100*d)[:,None]; q=np.sin(yy[:,None]*.050*s_-t*5.+np.sin(xx[None]*.006*s_+t)*1.4)+.5*np.sin(yy[:,None]*.12*s_+t*7.3+xx[None]*.009*s_); mx+=amp*q; my=(hz-(yy-hz)*.95)[:,None]+amp*.5*q; rf=cv2.remap(im,mx,my.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT); im[hz:]+=rf*(.60*np.clip(1-d*1.6,0,1))[:,None,None]*np.array([.6,.95,1.05],np.float32); im+=np.array([.004,.012,.016],np.float32)
    dy=0 if not blanco else 0
    for tx,px,y,a,c in((tx1,.030,.512,sm(1.1+.2*blanco,1.7+.2*blanco,t),(1.,1.,1.)),('CONTINUARÁ',.026,(.585 if blanco else .800),sm(1.6+.3*blanco,2.1+.3*blanco,t),tuple(np.clip(T_,0,1)))): m=texto(tx,int(W*px),'Medium',W*px*.55); hh,ww=m.shape; y=int(H*y)-hh//2; x=(W-ww)//2; im[y:y+hh,x:x+ww]=im[y:y+hh,x:x+ww]*(1-m[...,None]*a)+m[...,None]*np.array(c,np.float32)*.85*a
    return im
mundo_w=lambda s,n,t:{**s['world'],**(MT.mundo(PL,n,t) if CAP=='planos1v' else {})}
reduce_=lambda s:4 if s.get('desenfoque',0)>=14 else 2 if s.get('desenfoque',0)>=5 else 1
_B={}   # mundos ya calculados (fotogramas pares) para reconstruir los impares
def calcula(fr,W):
    """Mundo de un fotograma (HDR, profundidad, camara) con los reflejos de los personajes en el agua y el desenfoque del plano"""
    n,t=en(fr); s=FN[n](t); _,H=dims(W); r=reduce_(s); bl=s.get('desenfoque',0); p=params(W//r,H//r,s['cam'],**mundo_w(s,n,t)); (SB.pon(p,s) if r<4 else None); ax=np.zeros((p.H,p.W,3),np.float32) if s.get('refl') else None; hdr,dep=render(p,NT,aux=ax); np.nan_to_num(hdr,copy=False,nan=0,posinf=60,neginf=0)
    if ax is not None:
        q=personaje(n,t,W,'r')
        if q is not None:
            A,(y0,y1,x0,x1),(h0,w0)=q; full=np.zeros((h0,w0,4),np.float32); full[y0:y1,x0:x1]=A; full=full[:,::-1]; k=w0/p.W; yy,xx=np.mgrid[:p.H,:p.W].astype(np.float32); K=p.W*.30/p.tanx; fw=np.array(p.fwd[:2]); fw/=np.linalg.norm(fw)+1e-6; rt=np.array(p.rgt[:2]); gx,gy=ax[...,1],ax[...,2]; mx=(xx+.5+(gx*rt[0]+gy*rt[1])*K)*k-.5; my=(yy+.5-(gx*fw[0]+gy*fw[1])*K)*k-.5; R_=cv2.remap(np.ascontiguousarray(full),mx.astype(np.float32),my.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT); Fz=ax[...,:1]; hdr=hdr*(1-R_[...,3:]*Fz*.92)+np.minimum(R_[...,:3],30)*Fz*p.exposure
    if bl: hdr=bokeh(np.minimum(hdr,18),bl*W/2700/r)
    if r>1: hdr=cv2.resize(hdr,(W,H),interpolation=cv2.INTER_CUBIC if r==2 else cv2.INTER_LINEAR); hdr=np.maximum(hdr,0)
    return hdr,dep,p
def mundo_en(fr,W):
    """El mundo se calcula a 60 imagenes/s; las intermedias se reconstruyen con la camara y la profundidad (los personajes van aparte, a 120)"""
    n,t=en(fr); s=FN[n](t)
    if reduce_(s)>1 or s.get('directo') or s['world'].get('mode',0) not in(0,2) or os.environ.get('ECO_DIRECTO'): return calcula(fr,W)   # directo: hilos translucidos muy cerca, que se mueven distinto que su fondo
    def par(k):
        if k not in _B:
            while len(_B)>1: _B.pop(min(_B))
            _B[k]=calcula(k,W)
        return _B[k]
    if fr%2==0: h,d,p=par(fr); return h.copy(),d,p
    if en(fr-1)[0]!=n or en(fr+1)[0]!=n: return calcula(fr,W)
    a,b=par(fr-1),par(fr+1); p=params(W,dims(W)[1],s['cam'],**mundo_w(s,n,t)); return *entre(a[2],a[:2],b[2],b[:2],p),p
def fotograma(fr,W,barras=True):
    n,t=en(fr); s=FN[n](t); _,H=dims(W); post=dict(s.get('post',{}))
    if 'titulo' in s: D_=DUR[n]; bl_=s.get('blanco',False); hdr=titulo(t,W,H,bl_); post=dict(fade=1-sm(D_-.38,D_-.04,t),bloom=.16,streak=.9,vig=.15,thr=1.3,grain=.018,streakTint=tuple(np.array(TITULO[1])))
    else:
        w=mundo_w(s,n,t); mar=w.get('mode',0)==2; hdr,dep,p=mundo_en(fr,W)
        if CAP=='planos1v': MT.portal1(hdr,dep,s,n,t,W,H); MT.polvo_pasos(hdr,PL,s,n,t,W,H,False)
        if s.get('rocas'): P1.S6P=PL.S6P; P1.rocas(hdr,dep,s,W,H)
        IT.DOF='foco' in s; q=personaje(n,t,W) if 'noa' in s or 'viejo' in s else None
        if q is not None:
            A,(y0,y1,x0,x1),(h0,w0)=q; k=W/w0; A=A.copy(); A[...,:3]=np.minimum(A[...,:3],40)*p.exposure
            if k>1.01: A=cv2.GaussianBlur(A,(0,0),.45); A=np.maximum(cv2.resize(A,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC),0)
            elif k<.99: A=cv2.resize(A,None,fx=k,fy=k,interpolation=cv2.INTER_AREA)
            if s.get('velo'): # polvo a ras de suelo sobre las botas
                hd=np.array(s['noa']['root']['l'])+0; pe=RG.mundo(s['noa'],'pelvis')[1]; ba=np.array([pe[0],pe[1],hd[2]]); _,yb,_z=proj(s['cam'],W,H,ba); _,yt,_z=proj(s['cam'],W,H,ba+[0,0,.55]); yy=np.arange(A.shape[0])+y0*k; A*=(1-s['velo']*np.clip((yy-yt)/max(yb-yt,1),0,1))[:,None,None].astype(np.float32)
                if 'tapa' in s: d_=np.hypot(*(ba[:2]-np.array([2048,2600]))); A*=1-.9*sm(d_-25,d_+30,s['tapa'])
            pega(hdr,A,int(round(x0*k)),int(round(y0*k)))
        if CAP=='planos1v': MT.polvo_pasos(hdr,PL,s,n,t,W,H,True)
        elif mar: MT.portal2(hdr,s,n,t,W,H)
        if s.get('motas') and mar: hdr+=cv2.resize(luciernagas(s,W,H,t+INI[n]),(W,H),interpolation=cv2.INTER_LINEAR)
        elif s.get('motas'): hdr+=cv2.resize(P1.motas(s,W,H,t+INI[n]),(W,H),interpolation=cv2.INTER_LINEAR)
        salpica(hdr,s,n,t,W,H)
        if 'capsula' in s: MT.chispas(hdr,s['cam'],t,W,H)
        src=None
        if 'capsula' in s: src=(proj(s['cam'],W,H,np.array(s['cam']['pos'])+np.array(w['sun'])*50),(1,.85,.7),1.)
        elif w.get('portal',0)>.05 and n!='S7': src=(proj(s['cam'],W,H,np.array(w['ringC'])),(.5,.8,1.2),w['portal']*.8)
        if src and 0<src[0][0]<W and 0<src[0][1]<H: x_,y_=int(src[0][0]),int(src[0][1]); q_=W//200; P1.destellos(hdr,x_,y_,W,H,src[1],float(np.clip(hdr[max(y_-q_,0):y_+q_,max(x_-q_,0):x_+q_].mean()/8,0,1))*src[2])
    out=acabado(hdr,fr//4+1,NT,**{**dict(lift=(.001,.009,.018),grain=.024),**post}); subtitulos(out,n,t,W,H)
    return out
def comp(a,b,sal):
    W=arg('--w',2160); H=dims(W)[1]; ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','120','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx265','-preset',arg('--preset','superfast'),'-crf',str(arg('--crf',16)),'-pix_fmt','yuv420p','-tag:v','hvc1','-x265-params','log-level=error:keyint=120:open-gop=0:pools=1:frame-threads=1:colorprim=bt709:transfer=bt709:colormatrix=bt709','-video_track_timescale','120000',sal],stdin=subprocess.PIPE); t0=time.time()
    for k in range(a,b):
        ff.stdin.write(fotograma(k,W).tobytes())
        if (k-a)%20==19: print(sal[-9:],k-a+1,'/',b-a,round((time.time()-t0)/(k-a+1),2),'s/f',flush=True)
    ff.stdin.close(); ff.wait(); print('FIN',sal,ff.returncode,flush=True); sys.exit(ff.returncode)
def retoca(a,b,sal,base):
    """Rehace en un tramo ya montado solo los fotogramas que llevan parche, o los de una lista (--lista fichero); los demas se copian del tramo anterior (sin pasar por RGB)"""
    L=arg('--lista',''); L={int(x) for x in open(L).read().split()} if L else None
    W=arg('--w',2160); H=dims(W)[1]; Y=W*H*3//2; crudo=['-f','rawvideo','-pix_fmt','yuv420p','-s',f'{W}x{H}']; dec=subprocess.Popen(['ffmpeg','-loglevel','error','-threads','1','-i',base,*crudo[:4],'-'],stdout=subprocess.PIPE)
    ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error',*crudo,'-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-r','120','-i','-','-c:v','libx265','-preset',arg('--preset','superfast'),'-crf',str(arg('--crf',14)),'-pix_fmt','yuv420p','-tag:v','hvc1','-x265-params','log-level=error:keyint=120:open-gop=0:pools=1:frame-threads=1:colorprim=bt709:transfer=bt709:colormatrix=bt709','-video_track_timescale','120000',sal],stdin=subprocess.PIPE); t0=time.time(); m=0
    for k in range(a,b):
        q=dec.stdout.read(Y); n,t=en(k); s=FN[n](t)
        if len(q)<Y: print('falta imagen',k,flush=True); sys.exit(2)
        if (k in L if L is not None else any(os.path.exists(fclave(claves(n,W)[2],n,t,'_'+z)) for z in PA.zonas(CAP,n,t,s,*dims(W)))): m+=1; q=subprocess.run(['ffmpeg','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv',*crudo[:4],'-'],input=fotograma(k,W).tobytes(),stdout=subprocess.PIPE).stdout; assert len(q)==Y
        ff.stdin.write(q)
    ff.stdin.close(); ff.wait(); dec.wait(); print('FIN',sal,ff.returncode,m,'rehechos',round(time.time()-t0),'s',flush=True); sys.exit(ff.returncode)
def pendientes():
    """tramos ya montados con algun parche calculado despues, o con algun fotograma de la lista (--lista fichero, un numero por linea)"""
    W=arg('--w',2160); S=set(); L=arg('--lista','')
    if L: print(*[a for a in sorted({int(x)//120*120 for x in open(L).read().split()}) for g in[f'{OUT}/tramos{W}/{a:04d}.mp4'] if os.path.exists(g+'.ok') and os.path.getmtime(L)>os.path.getmtime(g)],sep='\n'); return
    for f in glob.glob(f'{OUT}/pers{W}/*_*_*.exr'):
        n,i,_=os.path.basename(f).split('_'); a=(int(round(INI[n]*120))+int(i)//100)//120*120; g=f'{OUT}/tramos{W}/{a:04d}.mp4'
        if os.path.exists(g+'.ok') and os.path.getmtime(f)>os.path.getmtime(g): S.add(a)
    print(*sorted(S),sep='\n')
if __name__=='__main__':
    m=sys.argv[1]; cv2.setNumThreads(1)
    if m=='jobs': trabajos()
    elif m=='parches': trabajos_parches()
    elif m=='comp': comp(int(sys.argv[2]),int(sys.argv[3]),sys.argv[4])
    elif m=='pendientes': pendientes()
    elif m=='retoca': retoca(int(sys.argv[2]),int(sys.argv[3]),sys.argv[4],sys.argv[5])
    elif m=='foto':
        NT=4; W=arg('--w',540); I=[]; Lf=[int(q) for q in sys.argv[2].split(',')]
        for q in Lf: g=fotograma(q,W,False); cv2.putText(g,f'{en(q)[0]} {en(q)[1]:.2f}',(10,24),0,.6,(255,255,255),1,cv2.LINE_AA) if len(Lf)>1 else 0; I.append(g)
        c=arg('--col',min(6,len(Lf)))
        while len(I)%c: I.append(np.zeros_like(I[0]))
        g=np.vstack([np.hstack(I[k:k+c]) for k in range(0,len(I),c)]); e=arg('--esc',1.); cv2.imwrite(sys.argv[3],cv2.resize(g,None,fx=e,fy=e,interpolation=cv2.INTER_AREA) if e!=1 else g,[cv2.IMWRITE_JPEG_QUALITY,92])
