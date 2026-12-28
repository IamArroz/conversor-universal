"""Detalles de Marte y del portal: huellas, rocas, remolinos, polvo de cada paso, arcos electricos, particulas y refraccion."""
import numpy as np, cv2
from math import sin,cos,pi,exp,floor
from actuacion import pisadas,loc,proj,az,sm,ease,lerp,TP,PASO,V
from mundo import altura,cam_basis,nrm
C1=np.array([2048.,2600.,137.]); GIRO=.25
h2=lambda x,y,k=0:(np.sin(x*127.1+y*311.7+k*74.7)*43758.5453)%1.
# ------------------------------------------------------------ huellas
def camino(PL,n,t):
    """(origen, rumbo, tiempo de marcha, huellas de pie parado) del plano n"""
    if n=='S2': a,b=PL.tramo(); d=nrm(np.append(b-a,0))[:2]; return a+d*2-d*V*4*TP,float(np.degrees(np.arctan2(d[1],d[0]))),t+4*TP,None
    if n=='S3': off=PL.OF3; return np.array([1700.,1302.])-az(14)[:2]*V*off,14.,t+off,None
    if n=='S5': return PL.CB-az(88)[:2]*V*6*TP,88.,6*TP-.02,((-.095,V*6*TP-.012),(.112,V*6*TP+.045))
    if n in('S6','S7','S8'): # dos pasos de frenado: el ultimo junta los pies; en S8 la derecha retrocede
        q={'S6':t}.get(n,9.); _,o,p,_z=PL.cuerpo6(q); yf=V*4*TP; par=[]
        if q>2*TP*.5+1.06*TP: par.append((-.102,yf+.022))
        if q>TP+2.16*TP: par.append((.114,yf-.040))
        if n=='S8' and t>.95: par.append((.150,yf-.470))
        return o,float(PL.R6),min(q,TP)+2*TP,tuple(par)
    return None
def huellas(PL,n,t):
    c=camino(PL,n,t)
    if c is None: return []
    o,ru,T,par=c; L=[]
    for tk,pie,y,x in pisadas(T-34*TP,T):
        if tk>T+.01 or (par and n not in('S6','S7','S8') and tk>T-TP*.9): continue
        L.append((x,y+.045,1. if pie=='R' else -1.,tk,max(1-(T-tk)/.15,0)**2))      # lo que le falta a la punta para apoyar: la huella se forma del talon a la punta
    for q in(par or ()): L.append((q[0],q[1]+.045,1. if q[0]>0 else -1.,T,0.))
    H=[]
    for x,y,s,tk,f in L[-62:]: k=int(round(tk/TP)); w=loc(o,ru,(x+.012*(h2(k,1)-.5),y+.03*(h2(k,2)-.5),0)); H.append((float(w[0]),float(w[1]),np.radians(ru-s*(5+5*h2(k,3))),s*(1+min(f,1.))))
    return H
# ------------------------------------------------------------ rocas: reparto fijo en el mundo, seleccion fija por plano
DENS=dict(S2=.10,S3=.30,S5=1.,S6=1.,S8=1.); _R={}
def rocas(PL,n):
    if n not in DENS: return []
    if n in _R: return _R[n]
    ts=np.linspace(.05,PL.DUR[n]-.05,5); S=[PL.FN[n](float(q)) for q in ts]; cams=[s['cam'] for s in S]; X=np.array([s['noa']['root']['l'][:2] for s in S]); ce=X.mean(0); O=[]
    c=camino(PL,n,float(ts[-1])); d=az(c[1])[:2]; tail=loc(c[0],c[1],(0,V*c[2],0))[:2]; cola=tail-d*24
    for cel,r0,r1,pr,al in((1.5,.045,.20,.30,55),(5.5,.20,.62,.24,130),(24.,.7,1.9,.30,260)):
        g=np.arange(-al,al+cel,cel); gx,gy=np.meshgrid(np.floor((ce[0]+g)/cel),np.floor((ce[1]+g)/cel)); gx,gy=gx.ravel(),gy.ravel(); man=np.clip(1.6*h2(np.floor(gx*cel/17),np.floor(gy*cel/17),9)-.25,.15,1.2); k=h2(gx,gy,1)<pr*DENS[n]*man; gx,gy=gx[k],gy[k]; x=(gx+.15+.7*h2(gx,gy,2))*cel; y=(gy+.15+.7*h2(gx,gy,3))*cel; r=r0+(r1-r0)*h2(gx,gy,4)**2.4
        P=np.stack([x,y],1); u=np.clip(((P-cola)@d)/24,0,1.12)[:,None]; dc=np.linalg.norm(P-(cola+u*24*d),axis=1); ok=dc>r*1.2+.55
        for c_ in cams: ok&=np.linalg.norm(P-np.asarray(c_['pos'])[:2],axis=1)>r*1.5+1.7
        x,y,r,gx,gy=x[ok],y[ok],r[ok],gx[ok],gy[ok]
        if not len(x): continue
        z=altura(x,y); sl=np.hypot(altura(x+.7,y)-altura(x-.7,y),altura(x,y+.7)-altura(x,y-.7))/1.4; ok=sl<.40; m=np.zeros(len(x))
        for c_ in cams:
            fw,ri,up=cam_basis(c_['pos'],c_['tgt'],c_.get('roll',0)); q=np.stack([x,y,z+r*.4],1)-np.asarray(c_['pos']); zz=q@fw; tx=np.tan(np.radians(c_['fov'])/2); a=(q@ri)/(np.maximum(zz,.1)*tx); b=(q@up)/(np.maximum(zz,.1)*tx*16/9); e=r/np.maximum(zz,.1)/tx; m=np.maximum(m,np.where((zz>.5)&(abs(a)<1.02+e)&(abs(b)<1.02+e),e,0))
        for i in np.nonzero(ok&(m>.0022))[0]: a_=.50+.42*h2(gx[i],gy[i],6); O.append((float(m[i]),(float(x[i]),float(y[i]),float(z[i]+r[i]*a_*(.10+.30*h2(gx[i],gy[i],7))),float(r[i]),float(6.28*h2(gx[i],gy[i],5)),float(a_),float(int(900*h2(gx[i],gy[i],8))),0.)))
    O.sort(key=lambda q:-q[0]); _R[n]=[q for _,q in O[:64]]; return _R[n]
def _lejos(cam,x,d): fw,r,u=cam_basis(cam['pos'],cam['tgt'],0); tx=np.tan(np.radians(cam['fov'])/2); v=fw+r*(2*x-1)*tx; v=v[:2]/np.linalg.norm(v[:2]); return np.asarray(cam['pos'])[:2]+v*d
DEV=dict(S2=(.80,820,250,.85),S3=(.10,900,300,.8),S5=(.90,980,300,.8)); _D={}
# ------------------------------------------------------------ escena 1: el meteorito y su impacto
T0,TI=1.30,5.55; R0=.0023; _M={}      # entra en cuadro, toca el suelo, radio (radios planetarios)
def _rayo_cam(cam,x,y): fw,r,u=cam_basis(cam['pos'],cam['tgt'],cam.get('roll',0)); tx=np.tan(np.radians(cam['fov'])/2); return np.asarray(cam['pos'],float),nrm(fw+r*(2*x-1)*tx+u*(1-2*y)*tx*16/9)
def trayecto(PL): # recta 3D desde la esquina superior derecha hasta un punto real del suelo de Marte
    if not _M:
        o,d=_rayo_cam(PL.S1(TI)['cam'],.405,.722); b=d@o; _M['I']=nrm(o+d*(-b-np.sqrt(b*b-(o@o-1)))); o,d=_rayo_cam(PL.S1(T0)['cam'],1.045,.010); _M['S']=o+d*.125; _M['ph']=_rayo_cam(PL.S1(3.5)['cam'],.170,.262)[1]
    return _M['S'],_M['I']
def meteoro_en(PL,t):
    S,I=trayecto(PL); q=(min(t,TI)-T0)/(TI-T0); u=q**1.32 if q>0 else q*.4; v=1.32*max(q,.02)**.32/(TI-T0); return S+(I-S)*u,nrm(I-S),float(np.linalg.norm(I-S)*v)
def meteorito(PL,t):
    M,d,v=meteoro_en(PL,t); al=float(np.linalg.norm(M)-1); he=1-sm(.030,.098,al); return dict(marte=1,planetDir=_M['ph'],planetR=.050,metOn=1,metR=R0,metF=max(0.,.070-al)*20,met=(*M,*d,v,he*5.2*(1+.12*sin(t*61)+.08*sin(t*97+1)),*_M['I'],t-TI if t>=TI else -1.))
def chispas(img,cam,t,W,H): # escombros incandescentes que saltan del crater en arcos balisticos
    e=t-TI
    if not 0<e<1.6: return
    I=_M['I']; e1=nrm(np.cross(I,[0,1,0])); e2=np.cross(I,e1); r=np.random.default_rng(12); Q=r.random((420,6)); k=W/2160.; J=np.zeros((H,W,3),np.float32); g=.075; m=None
    for q in Q:
        an=q[0]*2*pi; el=.45+.95*q[1]; v=.010+.075*q[2]**2.6; vh,vz=v*cos(el),v*sin(el); vida=min(2*vz/g,1.5*(.3+q[3]))
        if e>vida: continue
        P=[]
        for a in np.linspace(max(e-.028-.030*q[4],0),e,5): p=I+(e1*cos(an)+e2*sin(an))*vh*a+I*(vz*a-g*a*a/2+.0010); P.append(proj(cam,W,H,p)[:2])
        P=np.array(P); c=np.exp(-e/(.13+.30*q[5])); f=(1-e/vida)**.5; col=np.array([1.,.34+.45*c,.05+.50*c*c])*(6.0*c+.05)*f; x0,y0=P.min(0)-6; x1,y1=P.max(0)+7
        if x0<0 or y0<0 or x1>=W or y1>=H: continue
        x0,y0,x1,y1=int(x0),int(y0),int(x1),int(y1); I_=np.zeros((y1-y0,x1-x0),np.uint8); cv2.polylines(I_,[np.round((P-[x0,y0])*16).astype(np.int32)],False,255,max(1,int(round((1.0+1.4*q[4]**2)*k))),cv2.LINE_AA,4); J[y0:y1,x0:x1]+=(I_.astype(np.float32)/255)[...,None]*col.astype(np.float32); m=(min(x0,m[0]),min(y0,m[1]),max(x1,m[2]),max(y1,m[3])) if m else (x0,y0,x1,y1)
    if m: x0,y0,x1,y1=max(m[0]-12,0),max(m[1]-12,0),min(m[2]+12,W),min(m[3]+12,H); Z=J[y0:y1,x0:x1]; img[y0:y1,x0:x1]+=Z*.75+cv2.GaussianBlur(Z,(0,0),2.4*k)*.9
def mundo(PL,n,t):
    """campos extra del renderizador para el plano n"""
    if n=='S1': return meteorito(PL,t)
    if n=='S9': return {}
    e=dict(marte=1,planetDir=az(75.5,29),planetR=.034 if n=='S5' else .046); H=huellas(PL,n,t); R=rocas(PL,n)
    c=camino(PL,n,t)
    if c is not None: v=az(c[1])[:2]; e['senda']=(float(c[0][0]),float(c[0][1]),float(v[0]),float(v[1]))
    if H: q=np.array(H); e.update(hue=H,hueB=(q[:,0].min()-.3,q[:,0].max()+.3,q[:,1].min()-.3,q[:,1].max()+.3))
    if R: e['roca']=R
    if n in DEV:
        x,d,h,f=DEV[n]
        if n not in _D: _D[n]=_lejos(PL.FN[n](PL.DUR[n]/2)['cam'],x,d)
        e['dev']=(*(_D[n]+np.array([5.5,-2.])*(t-3)),h,f)
    return e
# ------------------------------------------------------------ polvo que levanta cada bota
def _mancha(I,x,y,s,a):
    H,W=I.shape; R=int(2.6*s+2); x0,x1,y0,y1=max(int(x)-R,0),min(int(x)+R+1,W),max(int(y)-R,0),min(int(y)+R+1,H)
    if x0>=x1 or y0>=y1: return
    yy,xx=np.ogrid[y0:y1,x0:x1]; g=a*np.exp(-((xx-x)**2+(yy-y)**2)/(2*s*s)); I[y0:y1,x0:x1]=1-(1-I[y0:y1,x0:x1])*(1-g)
def polvo_pasos(img,PL,s,n,t,W,H,delante):
    c=camino(PL,n,t)
    if c is None or n not in('S2','S3','S6'): return
    o,ru,T,_=c; I=np.zeros((H//4,W//4),np.float32); hay=False; tx=np.tan(np.radians(s['cam']['fov'])/2); lim=T if n!='S6' or t<2*TP else 4*TP
    for tk,pie,y,x in pisadas(t+(T-t if n!='S6' else 2*TP)-1.7,lim):
        a=(t+(T-t if n!='S6' else 2*TP))-tk
        if not 0<a<1.6 or tk>lim: continue
        b=loc(o,ru,(x,y+.05,0)); g=float(altura(b[0],b[1])); r=np.random.default_rng(int(round(tk/TP))+500)
        for k in range(16):
            an,v,up,sz,ca=r.random(5)
            if (ca>.62)!=delante: continue
            an*=6.28; q=np.array([b[0]+cos(an)*(.05+.34*v*(1-exp(-2.6*a)))+.30*a*(.6+.4*v),b[1]+sin(an)*(.05+.34*v*(1-exp(-2.6*a)))+.09*a,g+.015+(.05+.24*up)*(1-exp(-2.2*a))]); X,Y,z=proj(s['cam'],W/4,H/4,q)
            if z<.4: continue
            _mancha(I,X,Y,max((.030+.13*sz*a**.5+.05*a)*W/4/(2*z*tx),.5),.115*(1-a/1.6)**1.4*min(1,a*14)*(.5+sz)); hay=True
    if not hay or not I.any(): return
    f_,c_=np.flatnonzero(I.any(1)),np.flatnonzero(I.any(0)); f0,f1,c0,c1=max(f_[0]-3,0),min(f_[-1]+4,I.shape[0]),max(c_[0]-3,0),min(c_[-1]+4,I.shape[1]); I=cv2.resize(I[f0:f1,c0:c1],None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC); I=np.clip(I,0,.75)[...,None]; img=img[f0*4:f1*4,c0*4:c1*4]; fw,_,_=cam_basis(s['cam']['pos'],s['cam']['tgt']); mu=max(float(fw@nrm([-.80,.56,.205])),0); col=np.array([1.02,.55,.30],np.float32)*(.62+1.0*mu**2); img*=1-I; img+=I*col
# ------------------------------------------------------------ portal
def _rayo(r,a,b,am,n=5): # desplazamiento del punto medio en 3D
    P=np.array([a,b],float)
    for k in range(n): M=(P[1:]+P[:-1])/2+r.normal(size=(len(P)-1,3))*am; Q=np.empty((len(P)*2-1,3)); Q[::2]=P; Q[1::2]=M; P=Q; am*=.52
    return P
def _pl(I,cam,P,g,v): # polilinea proyectada con subpixel
    H,W=I.shape; q=[proj(cam,W,H,p) for p in P]
    if min(z for _,_,z in q)<.2: return
    cv2.polylines(I,[np.round(np.array([(x,y) for x,y,_ in q])*16).astype(np.int32)],False,int(255*min(v,1)),max(1,int(round(g))),cv2.LINE_AA,4)
def _a1(l,y,z): return C1+np.array([cos(GIRO)*l-sin(GIRO)*y,sin(GIRO)*l+cos(GIRO)*y,z])
PQ=np.random.default_rng(77).random((1100,7))
def refracta(img,dep,cam,t,W,H,C,R,f,lej):
    """el espacio se ondula alrededor del nucleo"""
    x,y,z=proj(cam,W,H,C); x2,y2,_=proj(cam,W,H,np.asarray(C)+[0,0,R]); Rs=max(abs(y2-y),8)
    if z<0 or f<.02: return
    m=int(Rs*1.25); x0,x1,y0,y1=max(int(x)-m,0),min(int(x)+m,W),max(int(y)-m,0),min(int(y)+m,H)
    if x1-x0<8 or y1-y0<8: return
    yy,xx=np.mgrid[y0:y1:4,x0:x1:4].astype(np.float32); dx,dy=(xx-x)/Rs,(yy-y)/Rs; q=np.sqrt(dx*dx+dy*dy)+1e-4; an=np.arctan2(dy,dx); am=W*.0016*f*np.exp(-((q-.50)/.34)**2); D=am*(np.sin(q*13-t*7+.9*np.sin(an*2+t*1.1))+.25*np.sin(q*37-t*13+an*3)); tw=am*.7*np.sin(q*8-t*4); mx,my=dx/q*D-dy/q*tw,dy/q*D+dx/q*tw
    if dep is not None: d=cv2.resize(dep,(W//4,H//4),interpolation=cv2.INTER_NEAREST); k=cv2.erode((d>lej).astype(np.float32),np.ones((9,9)))[y0//4:y0//4+mx.shape[0],x0//4:x0//4+mx.shape[1]]; k=np.pad(k,((0,mx.shape[0]-k.shape[0]),(0,mx.shape[1]-k.shape[1]))); k=cv2.GaussianBlur(k,(0,0),2.5); mx=mx*k; my=my*k
    s_=(x1-x0,y1-y0); mx=cv2.resize(mx.astype(np.float32),s_); my=cv2.resize(my.astype(np.float32),s_); Y,X=np.mgrid[y0:y1,x0:x1].astype(np.float32); img[y0:y1,x0:x1]=cv2.remap(img,X+mx,Y+my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def portal1(img,dep,s,n,t,W,H):
    """cap. 1: arcos entre los anillos, chispas que caen al nucleo en espiral y arena que se levanta hacia el"""
    w=s['world']; f=w.get('portal',0); on=w.get('ringOn',0); b_=w.get('beam',0)
    if n not in('S6','S8') or max(f,on*.4)<.03: return
    cam=s['cam']; T=w['time']; d0=float(np.linalg.norm(np.asarray(cam['pos'])-C1)); refracta(img,dep,cam,T,W,H,C1,170,min(f*1.0+b_*.6,1.5),d0-230); h,wd=H//2,W//2; I=np.zeros((h,wd),np.uint8); g=W/2160.
    for i in range(int(4+13*f+9*b_)): # arcos
        rt=5.+7*h2(i,1); u=T*rt+h2(i,2)*9; k=floor(u); fr=u-k; r=np.random.default_rng(1000*i+k); ty=r.random(); a=r.random()*2*pi; am=max(f,on*.45)*(1.0-fr)**.7*(.35+.65*r.random())
        if r.random()>.72: continue
        if ty<.42: A=_a1(158*cos(a),r.normal()*7,158*sin(a)); a2=a+(.25+.5*r.random())*(1 if r.random()>.5 else -1); B=_a1(150*cos(a2),r.normal()*7,150*sin(a2)); P=_rayo(r,A,B,9)
        elif ty<.80 and f>.12: A=_a1(9*cos(a),0,9*sin(a)); B=_a1((68+90*(r.random()>.6))*cos(a+.3),r.normal()*16,(68+90*(r.random()>.6))*sin(a+.3)); P=_rayo(r,A,B,13)
        else: a=pi*1.5+(r.random()-.5)*1.5; A=_a1(165*cos(a),0,165*sin(a)); G=_a1(165*cos(a)*1.15+r.normal()*22,-26-34*r.random(),0); G[2]=float(altura(G[0],G[1])); P=_rayo(r,A,G,8)
        _pl(I,cam,P,1.6*g,am)
        for _ in range(2): j=r.integers(4,len(P)-6); _pl(I,cam,_rayo(r,P[j],P[j]+r.normal(size=3)*26,5,4),1.*g,am*.55)
    E=cv2.GaussianBlur(I,(0,0),3.2*g); L_=(I.astype(np.float32)/255)**1.4*9.+E.astype(np.float32)/255*3.2
    J=np.zeros((h,wd),np.uint8)
    for k in range(int(1100*min(f*1.3,1))): # espiral hacia el nucleo
        q=PQ[k]; per=2.0+2.6*q[0]; u=((T+q[1]*per)/per)%1.; X_=[]
        for v in(u,max(u-.0025-.004*u,0),max(u-.005-.008*u,0),max(u-.0075-.012*u,0)): rr=6+215*(1-v)**1.25; an=q[2]*6.283+7.5*v*v*(1 if q[6]>.12 else -1); X_.append(_a1(rr*cos(an),(q[3]-.5)*150*(1-v),rr*sin(an)*(.55+.45*q[4])))
        _pl(J,cam,X_,1.,(.10+.80*u**3)*min(1,u*6)*(.4+.6*q[5])*min(f*1.5,1))
    L_+=(J.astype(np.float32)/255)**1.2*4.2; lej=cv2.resize(dep,(wd,h),interpolation=cv2.INTER_NEAREST)>d0-215; L_*=lej; img+=cv2.resize(L_,(W,H),interpolation=cv2.INTER_LINEAR)[...,None]*np.array([.42,.80,1.35],np.float32)
    K=np.zeros((h,wd,3),np.float32); tx=np.tan(np.radians(cam['fov'])/2); fw=(C1[:2]-np.asarray(cam['pos'])[:2]); fw/=np.linalg.norm(fw); la=np.array([-fw[1],fw[0]]) # arena que asciende
    for k in range(int(640*min(max(f-.05,0)*1.6,1))):
        q=PQ[k]; per=3.2+3.*q[1]; u=((T+q[0]*per)/per)%1.; g0=np.asarray(cam['pos'])[:2]+fw*(7+170*q[2]**1.8)+la*(q[3]-.5)*(10+190*q[2]**1.8); z0=float(altura(g0[0],g0[1])); e=u**2.1; p=np.array([*lerp(g0,C1[:2],.55*e),z0+.05+(1.2+30*q[2])*u**1.5+45*e*q[2]])+np.array([sin(T*2+q[4]*40),cos(T*1.7+q[4]*30),0])*(.10+1.2*q[2])*u
        X,Y,z=proj(cam,wd,h,p)
        if z<1.2 or not(2<X<wd-3 and 2<Y<h-3) or dep[min(int(Y*dep.shape[0]/h),dep.shape[0]-1),min(int(X*dep.shape[1]/wd),dep.shape[1]-1)]<z: continue
        rr=max((.004+.016*q[5]**2)*(1+3*q[2])*wd/(2*z*tx),.55*g); c=np.array([.95,.55,.30])*(1-.7*u)+np.array([.25,.75,1.35])*(.25+1.0*u)*f; c=c*min(1,u*7)*(1-u)**.6*min(1,rr/(.8*g))*1.1; R=int(rr*1.6+1); xi,yi=int(X),int(Y); yy,xx=np.ogrid[max(yi-R,0):min(yi+R+1,h),max(xi-R,0):min(xi+R+1,wd)]; K[max(yi-R,0):min(yi+R+1,h),max(xi-R,0):min(xi+R+1,wd)]+=np.exp(-((xx-X)**2+(yy-Y)**2)/(rr*rr*.8+.15))[...,None].astype(np.float32)*c.astype(np.float32)
    img+=cv2.resize(K,(W,H),interpolation=cv2.INTER_LINEAR)
def portal2(img,s,n,t,W,H):
    """cap. 2: el aro chisporrotea sobre el agua, lanza gotas de luz y se cierra"""
    gt=s['world'].get('gate',(0,0,0,0,0))
    if gt[4]<.02: return
    cam=s['cam']; C=np.array(gt[:3],float); R=float(gt[3]); f=min(gt[4]/2.4,1.2); refracta(img,None,cam,t,W,H,C,R,f*.9,0); h,wd=H//2,W//2; I=np.zeros((h,wd),np.uint8); g=W/2160.; pt=lambda a,r_,y=0.:C+np.array([r_*cos(a),y,r_*sin(a)])
    for i in range(int(6+12*f)):
        rt=7.+8*h2(i,1); u=t*rt+h2(i,2)*9; k=floor(u); fr=u-k; r=np.random.default_rng(2000*i+k+7); a=r.random()*2*pi; am=min(f*1.1,1)*(1-fr)**.7*(.4+.6*r.random())
        if r.random()>.75: continue
        if r.random()<.62: a2=a+(.3+.7*r.random())*(1 if r.random()>.5 else -1); P=_rayo(r,pt(a,R*(.96+.06*r.random())),pt(a2,R*(.95+.09*r.random())),.13*R)
        else: P=_rayo(r,pt(a,R),pt(a+.4*r.normal(),R*(1.22+.30*r.random()),r.normal()*.3),.09*R)
        if P[:,2].min()<-.02: P[:,2]=np.maximum(P[:,2],.0)
        _pl(I,cam,P,1.7*g,am)
    E=cv2.GaussianBlur(I,(0,0),4*g); L_=(I.astype(np.float32)/255)**1.3*8+E.astype(np.float32)/255*3; J=np.zeros((h,wd),np.uint8)
    for k in range(int(420*min(f,1))): # chispas tangenciales con gravedad
        q=PQ[k]; per=.55+.8*q[0]; u=((t+q[1]*per)/per)%1.*per; a=q[2]*6.283+floor((t+q[1]*per)/per)*2.4; v0=(.6+2.2*q[3]); tg=np.array([-sin(a),(q[4]-.5)*.9,cos(a)])*v0+np.array([cos(a),0,sin(a)])*.6*q[5]; X_=[]
        for uu in(u,max(u-.016,0)): p=pt(a,R)+tg*uu+np.array([0,0,-2.6*uu*uu]); p[2]=max(p[2],.0); X_.append(p)
        if X_[0][2]<=0: continue
        _pl(J,cam,X_,1.*g,(1-u/per)**1.2*(.3+.7*q[6]))
    L_+=(J.astype(np.float32)/255)**1.2*5; img+=cv2.resize(L_,(W,H),interpolation=cv2.INTER_LINEAR)[...,None]*np.array([.50,.92,1.25],np.float32)
