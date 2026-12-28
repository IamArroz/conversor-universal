"""Esqueleto compartido: articulaciones, cinematica directa e inversa (numpy, sin Blender)."""
import numpy as np
AST={'root':(None,(0,0,0)),'pelvis':('root',(0,0,.95)),'torso':('pelvis',(0,0,.07)),'pecho':('torso',(0,0,.22)),'cuello':('pecho',(0,0,.285)),'cabeza':('cuello',(0,0,.04)),
 'dorado':('cabeza',(0,-.002,.148)),'cara':('cabeza',(0,.004,.128)),'cejaL':('cara',(-.031,0,.047)),'cejaR':('cara',(.031,0,.047))}
L1A,L2A,L1P,L2P=.275,.245,.42,.40; TOBILLO=.088
NUD=((0,.0305,-.0840),(0,.0105,-.0885),(0,-.0095,-.0860),(0,-.0290,-.0790))      # nudillos en arco: indice, corazon, anular, menique
FAL=((.0365,.0225,.0185),(.0400,.0250,.0195),(.0375,.0235,.0190),(.0300,.0180,.0170))  # largo de cada falange
for s,x in(('L',-1),('R',1)):
    AST.update({'hombro'+s:('pecho',(x*.195,0,.175)),'hombrera'+s:('pecho',(x*.195,0,.175)),'codo'+s:('hombro'+s,(0,0,-L1A)),'mano'+s:('codo'+s,(0,0,-L2A)),'cadera'+s:('pelvis',(x*.092,0,-.042)),'rodilla'+s:('cadera'+s,(0,0,-L1P)),'pie'+s:('rodilla'+s,(0,0,-L2P)),'punta'+s:('pie'+s,(0,.115,-.055)),
      'ojo'+s:('cara',(x*.0285,.0660,.0220)),'parp'+s:('ojo'+s,(0,0,0)),'parpi'+s:('ojo'+s,(0,0,0)),'pulgar'+s:('mano'+s,(-x*.004,.034,-.020)),'pulgab'+s:('pulgar'+s,(0,0,-.036))})
    for k in range(4): AST[f'd{s}{k}']=('mano'+s,NUD[k]); AST[f'e{s}{k}']=(f'd{s}{k}',(0,0,-FAL[k][0])); AST[f'f{s}{k}']=(f'e{s}{k}',(0,0,-FAL[k][1]))
PIX={'proot':(None,(0,0,0)),'pcuerpo':('proot',(0,0,0)),'pojo':('pcuerpo',(0,.118,.012)),'iris':('pojo',(0,.030,0)),'psup':('pcuerpo',(0,.060,.012)),'pinf':('pcuerpo',(0,.060,.012)),'antena':('pcuerpo',(.045,-.070,.128))}
for s,x in(('L',-1),('R',1)): PIX.update({'aleta'+s:('pcuerpo',(x*.150,-.015,.045)),'aletb'+s:('aleta'+s,(x*.030,-.030,.085)),'prop'+s:('pcuerpo',(x*.100,-.020,-.100)),'brazo'+s:('pcuerpo',(x*.085,.075,-.105)),'pinza'+s:('brazo'+s,(0,.055,-.020))})
def eul(r): # grados XYZ -> matriz (Rz Ry Rx)
    a,b,c=np.radians(r); ca,sa,cb,sb,cc,sc=np.cos(a),np.sin(a),np.cos(b),np.sin(b),np.cos(c),np.sin(c)
    return np.array([[cc*cb,cc*sb*sa-sc*ca,cc*sb*ca+sc*sa],[sc*cb,sc*sb*sa+cc*ca,sc*sb*ca-cc*sa],[-sb,cb*sa,cb*ca]])
def ieul(M): b=np.arcsin(np.clip(-M[2,0],-1,1)); return [float(np.degrees(q)) for q in(np.arctan2(M[2,1],M[2,2]),b,np.arctan2(M[1,0],M[0,0]))]
def mundo(P,n,J=AST): # (R,p) global de una articulacion segun la pose P
    R,p=np.eye(3),np.zeros(3); ch=[]
    while n: ch.append(n); n=J[n][0]
    for n in reversed(ch): d=P.get(n,{}); p=p+R@np.asarray(d.get('l',J[n][1]),float); R=R@eul(d.get('r',(0,0,0)))
    return R,p
def ik2(Rp,p0,obj,L1,L2,polo,sig): # dos huesos. polo: hacia donde apunta la articulacion media. sig: -1 rodilla, +1 codo
    v=np.asarray(obj,float)-p0; d=np.linalg.norm(v); d=min(max(d,abs(L1-L2)+.01),(L1+L2)*.9985); u=v/np.linalg.norm(v); q=np.asarray(polo,float); q=q-u*(q@u); q/=max(np.linalg.norm(q),1e-6)
    ca=(L1*L1+d*d-L2*L2)/(2*L1*d); a=np.arccos(np.clip(ca,-1,1)); t=u*np.cos(a)+q*np.sin(a); m=p0+t*L1; f=(p0+u*d)-m; f/=np.linalg.norm(f)
    z=-t; x=np.cross(t,f)*sig # eje de la bisagra hacia la derecha del cuerpo: el frente del miembro (y) mira al frente
    if np.linalg.norm(x)<1e-5: x=np.cross(q,u)*sig
    x/=np.linalg.norm(x); y=np.cross(z,x); G=np.stack([x,y,z],1); ang=np.degrees(np.arctan2(np.dot(np.cross(t,f),x),t@f)); return ieul(Rp.T@G),[float(ang),0,0],G@eul((ang,0,0))
def hombrera(P,s,k=.55): # la hombrera sigue solo una parte del giro del brazo, sin torsion
    M=eul(P['hombro'+s]['r']); a=np.array([0,0,-1.]); b=M@a; w=np.arccos(np.clip(a@b,-1,1)); e=np.cross(a,b); n=np.linalg.norm(e); l=P['hombro'+s].get('l')
    if n<1e-6: R=np.eye(3)
    else: e/=n; K=np.array([[0,-e[2],e[1]],[e[2],0,-e[0]],[-e[1],e[0],0]]); q=w*k; R=np.eye(3)+np.sin(q)*K+(1-np.cos(q))*K@K
    P['hombrera'+s]={'r':ieul(R),'l':l} if l else {'r':ieul(R)}
def pierna(P,s,tob,polo,Rpie): # coloca el tobillo en 'tob' (mundo) y orienta el pie
    R,p=mundo(P,'pelvis'); h=p+R@np.asarray(AST['cadera'+s][1]); a,b,G=ik2(R,h,tob,L1P,L2P,polo,-1); P['cadera'+s]={'r':a}; P['rodilla'+s]={'r':b}; P['pie'+s]={'r':ieul(G.T@Rpie)}
def brazo(P,s,mun,polo,Rmano=None): # coloca la muneca
    R,p=mundo(P,'pecho'); h=p+R@np.asarray(P.get('hombro'+s,{}).get('l',AST['hombro'+s][1])); mun=np.asarray(mun,float); v=mun-h; dm=float(np.linalg.norm(v)); L=L1A+L2A; a0,a1=.985*L,.0145*L
    if dm>a0: mun=h+v*(a0+a1*(1-np.exp(-(dm-a0)/a1)))/dm      # el codo se estira frenando, nunca se bloquea de golpe
    a,b,G=ik2(R,h,mun,L1A,L2A,polo,1); l=P.get('hombro'+s,{}).get('l'); P['hombro'+s]={'r':a,'l':l} if l else {'r':a}; P['codo'+s]={'r':b}
    if Rmano is not None: P['mano'+s]={'r':ieul(G.T@Rmano)}
def mezcla(A,B,k): # interpola dos poses (angulos por el camino corto via matrices + slerp)
    if k<=0: return A
    if k>=1: return B
    O={}
    for n in set(A)|set(B):
        a,b=A.get(n,{}),B.get(n,{}); o={}
        if 'r' in a or 'r' in b:
            Ma,Mb=eul(a.get('r',(0,0,0))),eul(b.get('r',(0,0,0))); D=Ma.T@Mb; w=np.arccos(np.clip((np.trace(D)-1)/2,-1,1))
            if w<1e-4: o['r']=list(a.get('r',b.get('r')))
            elif w>3.1: o['r']=[x+(y-x)*k for x,y in zip(a.get('r',(0,0,0)),b.get('r',(0,0,0)))]
            else: ax=np.array([D[2,1]-D[1,2],D[0,2]-D[2,0],D[1,0]-D[0,1]])/(2*np.sin(w)); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); q=w*k; o['r']=ieul(Ma@(np.eye(3)+np.sin(q)*K+(1-np.cos(q))*K@K))
        for c in('l','s'):
            if c in a or c in b: d=AST.get(n,PIX.get(n))[1] if c=='l' else (1,1,1); x=np.asarray(a.get(c,d),float); o[c]=list(x+(np.asarray(b.get(c,d),float)-x)*k)
        O[n]=o
    return O
