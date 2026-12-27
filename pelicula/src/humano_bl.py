"""Cabeza humana realista en Blender: piel fotografica + SSS, ojos con cornea, pestanas, cejas, pelo por hebras y expresiones."""
import bpy, math, numpy as np
from humano import *
from mathutils import Vector
R=math.radians; TX=RAIZ+'textures/'
RASGOS={'head/head-oval':.55,'eyes/l-eye-scale-incr':.14,'eyes/r-eye-scale-incr':.14,'nose/nose-scale-horiz-decr':.22,'nose/nose-point-up':.18,'nose/nose-width1-decr':.2,'nose/nose-hump-decr':.3,'mouth/mouth-upperlip-volume-incr':.22,'mouth/mouth-lowerlip-volume-incr':.20,'mouth/mouth-cupidsbow-incr':.2,'cheek/l-cheek-bones-incr':.30,'cheek/r-cheek-bones-incr':.27,'chin/chin-width-decr':.22,'chin/chin-prominent-decr':.1,'head/head-fat-decr':.12,'eyes/l-eye-corner2-up':.12,'eyes/r-eye-corner2-up':.10}
def imagen(nt,f,dato=False): n=nt.nodes.new('ShaderNodeTexImage'); n.image=bpy.data.images.load(f,check_existing=True); n.interpolation='Cubic'; (setattr(n.image.colorspace_settings,'is_data',True) if dato else None); return n
def nodo(nt,t,**k): n=nt.nodes.new('ShaderNode'+t); [setattr(n,a,v) for a,v in k.items()]; return n
def mapa(nt,x,a,b,c,d): n=nodo(nt,'MapRange'); [setattr(n.inputs[i+1],'default_value',v) for i,v in enumerate((a,b,c,d))]; nt.links.new(x,n.inputs[0]); return n.outputs[0]
def piel(nombre,tex,tono=(1,1,1),frio=0):
    m=bpy.data.materials.new(nombre); m.use_nodes=True; nt=m.node_tree; L=nt.links; b=nt.nodes['Principled BSDF']; I=b.inputs; im=imagen(nt,TX+tex); hs=nodo(nt,'HueSaturation'); hs.inputs['Saturation'].default_value=1.02-.45*frio; hs.inputs['Value'].default_value=.88-.18*frio; L.new(im.outputs[0],hs.inputs['Color']); mu=nodo(nt,'Mix',data_type='RGBA',blend_type='MULTIPLY'); mu.inputs[0].default_value=1; L.new(hs.outputs[0],mu.inputs[6]); mu.inputs[7].default_value=(*tono,1); tc=nodo(nt,'TexCoord')
    def ru(e,d,r=.6): n=nodo(nt,'TexNoise'); n.inputs['Scale'].default_value=e; n.inputs['Detail'].default_value=d; n.inputs['Roughness'].default_value=r; L.new(tc.outputs['Object'],n.inputs['Vector']); return n.outputs[0]
    # moteado sutil del tono (sangre bajo la piel)
    mo=nodo(nt,'Mix',data_type='RGBA'); L.new(mapa(nt,ru(34,4),.42,.70,0,.16),mo.inputs[0]); L.new(mu.outputs[2],mo.inputs[6]); mo.inputs[7].default_value=(.50*tono[0],.17*tono[1],.12*tono[2],1); L.new(mo.outputs[2],I['Base Color'])
    I['Subsurface Weight'].default_value=.55; I['Subsurface Radius'].default_value=(1.0,.36,.17); I['Subsurface Scale'].default_value=.0042; I['Specular IOR Level'].default_value=.46
    L.new(mapa(nt,ru(120,3),.3,.7,.36,.54),I['Roughness']); I['Coat Weight'].default_value=.07; I['Coat Roughness'].default_value=.22; I['Sheen Weight'].default_value=.10; I['Sheen Roughness'].default_value=.35
    # poros: voronoi fino + luminancia de la foto + arrugas de expresion
    vo=nodo(nt,'TexVoronoi'); vo.inputs['Scale'].default_value=1150; L.new(tc.outputs['Object'],vo.inputs['Vector']); b1=nodo(nt,'Bump'); b1.inputs['Distance'].default_value=.00016; b1.inputs['Strength'].default_value=.75; L.new(vo.outputs['Distance'],b1.inputs['Height']); b2=nodo(nt,'Bump'); b2.inputs['Distance'].default_value=.0011; b2.inputs['Strength'].default_value=.55; bw=nodo(nt,'RGBToBW'); L.new(im.outputs[0],bw.inputs[0]); L.new(bw.outputs[0],b2.inputs['Height']); L.new(b1.outputs[0],b2.inputs['Normal']); b3=nodo(nt,'Bump'); b3.inputs['Distance'].default_value=.0004; b3.inputs['Strength'].default_value=.5; L.new(ru(620,2),b3.inputs['Height']); L.new(b2.outputs[0],b3.inputs['Normal']); L.new(b3.outputs[0],I['Normal']); return m
def recorte(nombre,tex,color=(.02,.012,.008),rough=.5,fuerza=1.): # tarjetas con alfa (cejas, pestanas)
    m=bpy.data.materials.new(nombre); m.use_nodes=True; nt=m.node_tree; L=nt.links; b=nt.nodes['Principled BSDF']; im=imagen(nt,TX+tex); b.inputs['Base Color'].default_value=(*color,1); b.inputs['Roughness'].default_value=rough; q=nodo(nt,'Math',operation='MULTIPLY',use_clamp=True); q.inputs[1].default_value=fuerza; L.new(im.outputs['Alpha'],q.inputs[0]); L.new(q.outputs[0],b.inputs['Alpha']); return m
def malla(g,nombre,P,fv,fu,n,uv,mat,padre,claves=None,sel=None):
    if sel is not None: k=sel[fv[:, :]].all(1); fv,fu,n=fv[k],fu[k],n[k]; us=np.unique(fv); rm=np.full(len(P),-1); rm[us]=np.arange(len(us)); fv=rm[fv]; P=P[us]; claves={a:b[us] for a,b in(claves or {}).items()}
    me=bpy.data.meshes.new(nombre); F=[tuple(int(x) for x in f[:c]) for f,c in zip(fv,n)]; me.from_pydata([tuple(map(float,p)) for p in P],[],F); U=me.uv_layers.new(name='uv'); me.uv_layers.active=U; U.data.foreach_set('uv',np.concatenate([uv[f[:c]] for f,c in zip(fu,n)]).astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool)); me.materials.append(mat); o=bpy.data.objects.new(nombre,me); bpy.context.scene.collection.objects.link(o); o.parent=padre
    if claves:
        o.shape_key_add(name='Basis')
        for a,D in claves.items():
            if np.abs(D).max()>1e-6: k=o.shape_key_add(name=a); k.data.foreach_set('co',(P+D).astype(np.float32).ravel()); k.value=0
    return o
def cabeza_real(padre,ojos_en=(0,.072,.150),edad=.12,rasgos=RASGOS,tex='skin_young_caucasian_female2_bare.jpg',iris='eyes_brown.png',tono=(.93,.86,.82),frio=0,pelo=True,color_pelo=(.86,.30),ceja='001',semilla=3):
    H=crea(edad,rasgos); J=H['m']['joints']; V=eje(H['V']); oL,oR=V[J['eye.L____head']].mean(0),V[J['eye.R____head']].mean(0); T=np.asarray(ojos_en)-(oL+oR)/2; P=V+T; cz=V[J['neck01____head']].mean(0)[2]+T[2]; reg=H['a']['regions']
    sel=(P[:,2]>cz-.045)&(np.abs(P[:,0])<.105)&(np.arange(len(P))<13380)   # solo cabeza y cuello del cuerpo
    fv,fu,n,uv=caras(H['a']); obs=[]; cl={k:eje(d) for k,d in H['E'].items()}; o=malla(None,'rostro',P,fv,fu,n,uv,piel('piel_'+str(semilla),tex,tono,frio),padre,cl,sel); s=o.modifiers.new('s','SUBSURF'); s.levels=0; s.render_levels=2; obs.append(o)
    base=lambda f,dV=None:eje(proxy(f,H,dV))+T
    for f,mat in(('eyelashes_eyelashes02.pack',recorte('pestanas','eyelashes_eyelashes02.png',(.012,.008,.006),.5,1.25)),(f'eyebrows_eyebrow{ceja}.pack',recorte('cejas',f'eyebrows_eyebrow{ceja}.png',(.045,.024,.014),.55,1.05))):
        B=base(f); m,a=pack('proxies/'+f); k={q:base(f,d)-B for q,d in H['E'].items()}; fv2,fu2,n2,uv2=caras(a); obs.append(malla(None,f[:9],B,fv2,fu2,n2,uv2,mat,padre,k))
    # dientes y lengua (se ven al entreabrir)
    for f,tx_ in(('teeth_teeth_base.pack','teeth_teeth_base.png'),('tongue_tongue01.pack','tongue_tongue01.jpg')):
        B=base(f); m,a=pack('proxies/'+f); mm=bpy.data.materials.new(f); mm.use_nodes=True; nt=mm.node_tree; q=imagen(nt,TX+tx_); nt.links.new(q.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color']); nt.nodes['Principled BSDF'].inputs['Roughness'].default_value=.18; obs.append(malla(None,f[:6],B,*caras(a),mm,padre,{q_:base(f,d)-B for q_,d in H['E'].items() if q_ in('abre','separa')}))
    # ojos: malla de alta resolucion girando en su centro
    mo=bpy.data.materials.new('ojo_'+iris); mo.use_nodes=True; nt=mo.node_tree; b=nt.nodes['Principled BSDF']; q=imagen(nt,TX+iris); nt.links.new(q.outputs[0],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.28; b.inputs['Subsurface Weight'].default_value=.12; b.inputs['Subsurface Radius'].default_value=(1,.5,.35); b.inputs['Subsurface Scale'].default_value=.0015; b.inputs['Coat Weight'].default_value=.6; b.inputs['Coat Roughness'].default_value=.02
    # la capa exterior de la malla (alfa 0 en la textura) es la cornea: transparente con reflejo
    tr=nodo(nt,'BsdfTransparent'); gl=nodo(nt,'BsdfAnisotropic'); gl.inputs['Roughness'].default_value=.012; fr=nodo(nt,'Fresnel'); fr.inputs[0].default_value=1.38; m1=nodo(nt,'MixShader'); nt.links.new(fr.outputs[0],m1.inputs[0]); nt.links.new(tr.outputs[0],m1.inputs[1]); nt.links.new(gl.outputs[0],m1.inputs[2]); m2=nodo(nt,'MixShader'); nt.links.new(mapa(nt,q.outputs['Alpha'],.4,.6,0,1),m2.inputs[0]); nt.links.new(m1.outputs[0],m2.inputs[1]); nt.links.new(b.outputs[0],m2.inputs[2]); nt.links.new(m2.outputs[0],nt.nodes['Material Output'].inputs['Surface'])
    f='eyes_high-poly.pack'; B=base(f); m,a=pack('proxies/'+f); fv2,fu2,n2,uv2=caras(a); G={}
    for s,c in(('L',oL+T),('R',oR+T)):
        k=np.where((B[:,0]<0) if s=='L' else (B[:,0]>0))[0]; se=np.zeros(len(B),bool); se[k]=True; ct=(B[k].min(0)+B[k].max(0))/2; e=bpy.data.objects.new('g_ojo'+s,None); bpy.context.scene.collection.objects.link(e); e.parent=padre; e.location=ct; oo=malla(None,'ojo'+s,B-ct,fv2,fu2,n2,uv2,mo,e,None,se); obs.append(oo); G['ojo'+s]=e
    info=dict(P=P,sel=sel,T=T,cz=cz,H=H)
    if pelo:
        h=cabello(padre,P,H,semilla,color_pelo); obs.append(h); n_=len(o.data.vertices); pv=np.empty(n_*3,np.float32); o.data.vertices.foreach_get('co',pv); pv=pv.reshape(-1,3); from scipy.spatial import cKDTree; ra=np.empty(len(h.data.points)*3,np.float32); h.data.attributes['position'].data.foreach_get('vector',ra); d,_=cKDTree(ra.reshape(-1,13,3)[:26000,0]).query(pv); w=np.clip(1-(d-.002)/.006,0,1); ca=o.data.color_attributes.new('cuero','FLOAT_COLOR','POINT'); ca.data.foreach_set('color',np.stack([1-w*.72]*3+[np.ones_like(w)],1).astype(np.float32).ravel())
        nt=o.data.materials[0].node_tree; b=nt.nodes['Principled BSDF']; sr=b.inputs['Base Color'].links[0].from_socket; vc=nodo(nt,'VertexColor'); vc.layer_name='cuero'; mx=nodo(nt,'Mix',data_type='RGBA',blend_type='MULTIPLY'); mx.inputs[0].default_value=1; nt.links.new(sr,mx.inputs[6]); nt.links.new(vc.outputs[0],mx.inputs[7]); nt.links.new(mx.outputs[2],b.inputs['Base Color'])
    return o,obs,G,info
def cabello(padre,P,H,sem=3,color=(.86,.30),n=26000): # recogido hacia atras: cada hebra nace en el cuero cabelludo y fluye hasta el mono
    r=np.random.default_rng(sem); fv,_,nn,_=caras(H['a']); J=H['m']['joints']; oj=(P[J['eye.L____head']].mean(0)+P[J['eye.R____head']].mean(0))/2; K=np.arange(len(P))<13380; cab=K&(P[:,2]>oj[2]-.10)&(np.abs(P[:,0])<.10); C=np.array([0,(P[cab&(P[:,2]>oj[2]+.02)][:,1].min()+P[cab&(P[:,2]>oj[2]+.02)][:,1].max())/2,oj[2]+.012])
    c=P[fv[:,:3]].mean(1); q=c-C; an=np.arctan2(np.abs(q[:,0]),q[:,1]); ok=cab[fv].all(1)
    # linea de nacimiento: frente alta, sienes, por encima de la oreja y nuca
    lim=np.interp(np.degrees(an),[0,18,35,52,66,80,100,125,180],[.047,.046,.040,.029,.002,-.024,-.030,-.048,-.062]); dentro=ok&(q[:,2]>lim)&(q[:,2]+C[2]>oj[2]-.085)
    ear=(np.abs(c[:,0])>.0715)&(np.abs(q[:,1]+.004)<.030)&(q[:,2]<.010)&(q[:,2]>-.060); dentro&=~ear; f=np.where(dentro)[0]; A,B_,D=P[fv[f,0]],P[fv[f,1]],P[fv[f,2]]; E=P[fv[f,3]]; ar=np.linalg.norm(np.cross(B_-A,D-A),axis=1)+np.linalg.norm(np.cross(D-A,E-A),axis=1); i=r.choice(len(f),n,p=ar/ar.sum()); u,v=r.random(n)[:,None],r.random(n)[:,None]; X=(A[i]*(1-u)+B_[i]*u)*(1-v)+(E[i]*(1-u)+D[i]*u)*v; N=np.cross(B_[i]-A[i],D[i]-A[i]); N/=np.linalg.norm(N,axis=1)[:,None]; N*=np.sign((N*(X-C)).sum(1))[:,None]
    from scipy.spatial import cKDTree
    sc=np.where(cab)[0]; tr=cKDTree(P[sc]); vn=np.zeros_like(P); 
    for t in((0,1,2),(0,2,3)): fn=np.cross(P[fv[:,t[1]]]-P[fv[:,t[0]]],P[fv[:,t[2]]]-P[fv[:,t[0]]]); [np.add.at(vn,fv[:,q_],fn) for q_ in t]
    vn/=np.linalg.norm(vn,axis=1)[:,None]+1e-9; vn[sc]*=np.sign((vn[sc]*(P[sc]-C)).sum(1))[:,None]
    bun=np.array([0,C[1]-.112,C[2]+.006]); M=13; L=np.zeros((n,M,3)); L[:,0]=X-N*.0008; p=X.copy(); tot=np.linalg.norm(bun-X,axis=1); alt=.0022+.0050*r.random(n)**1.5; 
    for k in range(1,M):
        d=bun-p; paso=tot/(M-1)*1.12; d/=np.linalg.norm(d,axis=1)[:,None]+1e-9; p=p+d*np.minimum(paso,np.linalg.norm(bun-p,axis=1))[:,None]; dist,j=tr.query(p,k=6); w=1/(dist+.002); w/=w.sum(1)[:,None]; q_=(P[sc][j]*w[...,None]).sum(1); nm=(vn[sc][j]*w[...,None]).sum(1); nm/=np.linalg.norm(nm,axis=1)[:,None]; h=((p-q_)*nm).sum(1); e=min(k/3,1); cerca=np.linalg.norm(p-bun,axis=1)<.030; p=np.where(cerca[:,None],p,p+nm*(alt*e+.0010-h)[:,None]); L[:,k]=p+r.normal(size=(n,3))*.00045*(k/M)
    # mono: hebras enrolladas
    nb=5200; th=r.random(nb)*6.283; ph=r.random(nb)*6.283; Bn=np.zeros((nb,M,3)); s=np.linspace(0,1.5,M)
    for k in range(M): a=th+s[k]*2.6; b_=ph+s[k]*1.1; rr=.0215+.0125*np.cos(b_)*(.9+.2*r.random(nb)); Bn[:,k]=bun+np.stack([rr*np.cos(a),-.010+.0125*np.sin(b_)*1.15,rr*np.sin(a)],1)
    # pelusilla de la frente
    fr=np.where((X[:,2]-C[2]<np.interp(np.degrees(np.arctan2(np.abs(X[:,0]),X[:,1]-C[1])),[0,18,35,52,66,80],[.056,.055,.049,.039,.012,-.010])))[0][:900]; Z=np.repeat(X[fr][:,None],M,1); t=np.linspace(0,1,M)[None,:,None]; dv=np.stack([r.normal(size=len(fr))*.5+np.sign(X[fr][:,0])*.25,-.35+r.normal(size=len(fr))*.5,.55+r.normal(size=len(fr))*.4],1); lg=(.006+.020*r.random(len(fr))**2)[:,None,None]; Z=Z+N[fr][:,None]*.0045*t+dv[:,None]*lg*t+np.stack([0*t[...,0],0*t[...,0],-t[...,0]**2],-1)*lg*.6
    T_=np.concatenate([L,Bn,Z]); rad=np.concatenate([np.full(n,.000095),np.full(nb,.000095),np.full(len(fr),.000032)]); cu=bpy.data.hair_curves.new('pelo'); cu.add_curves([M]*len(T_)); cu.attributes['position'].data.foreach_set('vector',T_.astype(np.float32).ravel()); ra=cu.attributes.get('radius') or cu.attributes.new('radius','FLOAT','POINT'); ra.data.foreach_set('value',(rad[:,None]*np.linspace(1,.55,M)[None]).astype(np.float32).ravel()); o=bpy.data.objects.new('pelo',cu); bpy.context.scene.collection.objects.link(o); o.parent=padre
    m=bpy.data.materials.new('pelo'); m.use_nodes=True; nt=m.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF']); h=nodo(nt,'BsdfHairPrincipled'); h.parametrization='MELANIN'; I=h.inputs; I['Melanin'].default_value=color[0]; I['Melanin Redness'].default_value=color[1]; I['Roughness'].default_value=.26; I['Radial Roughness'].default_value=.32; I['Random Color'].default_value=.22; I['Random Roughness'].default_value=.15; nt.links.new(h.outputs[0],nt.nodes['Material Output'].inputs['Surface']); cu.materials.append(m); return o
def expresion(obs,valores): # aplica las claves de forma a rostro, cejas y pestanas
    for o in obs:
        if o.type=='MESH' and o.data.shape_keys:
            for k in o.data.shape_keys.key_blocks[1:]: k.value=float(valores.get(k.name,0))
