"""ECO cap. 2 — personajes detallados: NOA (traje con tela deformable, visor doble y rostro), PIX v2 y el traje viejo.
uso: python personajes2.py TRABAJO.json"""
import bpy, json, sys, math, os, random, numpy as np
from mathutils import Vector, Matrix
from personajes import limpiar, Rig, R
import rig as RG
C=math.cos; S=math.sin; pi=math.pi
# ---------------------------------------------------------------- materiales
def mat(name,col,rough=.5,metal=0,emis=None,es=0,coat=0,suc=None,uso=None,bump=None,fino=None,sss=None,rip=0,ray=0):
    """suc=(escala,umbral,fuerza,color) suciedad | uso=(color,fuerza) aristas gastadas | bump=(escala,distancia) | fino=(escala,distancia)"""
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; L=nt.links; N=nt.nodes.new; I=b.inputs
    I['Base Color'].default_value=(*col,1); I['Roughness'].default_value=rough; I['Metallic'].default_value=metal; I['Coat Weight'].default_value=coat; I['Coat Roughness'].default_value=.10
    if emis: I['Emission Color'].default_value=(*emis,1); I['Emission Strength'].default_value=es
    if sss: I['Subsurface Weight'].default_value=sss[0]; I['Subsurface Radius'].default_value=(1,.35,.18); I['Subsurface Scale'].default_value=sss[1]
    tc=N('ShaderNodeTexCoord'); out=None
    def noise(sc,det,rg=.6): n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=det; n.inputs['Roughness'].default_value=rg; L.new(tc.outputs['Object'],n.inputs['Vector']); return n.outputs['Fac']
    def mr(x,a,b_,c,d): q=N('ShaderNodeMapRange'); q.inputs[1].default_value=a; q.inputs[2].default_value=b_; q.inputs[3].default_value=c; q.inputs[4].default_value=d; L.new(x,q.inputs[0]); return q.outputs[0]
    def mu(x,y): q=N('ShaderNodeMath'); q.operation='MULTIPLY'; L.new(x,q.inputs[0]); (L.new(y,q.inputs[1]) if not isinstance(y,float) else setattr(q.inputs[1],'default_value',y)); return q.outputs[0]
    def mixc(f,a,c): q=N('ShaderNodeMix'); q.data_type='RGBA'; L.new(f,q.inputs[0]); (L.new(a,q.inputs[6]) if not isinstance(a,tuple) else setattr(q.inputs[6],'default_value',(*a,1))); q.inputs[7].default_value=(*c,1); return q.outputs[2]
    cc=col; rr=None
    if suc: f=mr(noise(suc[0],5,.65),suc[1],suc[1]+.20,0,suc[2]); cc=mixc(f,cc,suc[3]); rr=mr(f,0,1,rough,min(rough+.4,.95))
    if uso: g=N('ShaderNodeNewGeometry'); f2=mu(mr(g.outputs['Pointiness'],.515,.56,0,1),mr(noise(38,3),.40,.62,0,uso[1])); cc=mixc(f2,cc,uso[0]); 
    if not isinstance(cc,tuple): L.new(cc,I['Base Color'])
    if rr is not None: L.new(rr,I['Roughness'])
    nr=None
    for q in(bump,fino):
        if q: bp=N('ShaderNodeBump'); bp.inputs['Strength'].default_value=1; bp.inputs['Distance'].default_value=q[1]; L.new(noise(q[0],4 if q is bump else 2),bp.inputs['Height']); (L.new(nr,bp.inputs['Normal']) if nr else None); nr=bp.outputs['Normal']
    if rip: # ripstop: cuadricula de hilo reforzado + trama
        I['Sheen Weight'].default_value=.30; I['Sheen Roughness'].default_value=.45; sp=N('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'],sp.inputs[0]); mxs=None
        for ej,fr_ in(('X',rip),('Z',rip),('X',rip*9),('Z',rip*9)):
            w=N('ShaderNodeMath'); w.operation='MULTIPLY'; w.inputs[1].default_value=fr_; L.new(sp.outputs[ej],w.inputs[0]); f=N('ShaderNodeMath'); f.operation='PINGPONG'; f.inputs[1].default_value=1; L.new(w.outputs[0],f.inputs[0]); g_=mr(f.outputs[0],.86 if fr_==rip else .3,1,0,1 if fr_==rip else .22)
            if mxs is None: mxs=g_
            else: a_=N('ShaderNodeMath'); a_.operation='MAXIMUM'; L.new(mxs,a_.inputs[0]); L.new(g_,a_.inputs[1]); mxs=a_.outputs[0]
        bp=N('ShaderNodeBump'); bp.inputs['Distance'].default_value=.00038; bp.inputs['Strength'].default_value=.8; L.new(mxs,bp.inputs['Height']); (L.new(nr,bp.inputs['Normal']) if nr else None); nr=bp.outputs['Normal']
    if ray: # aranazos finos en dos direcciones: cambian brillo y relieve
        ac=None
        for es_ in((420,14,30),(16,380,24)):
            mp=N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=es_; mp.inputs['Rotation'].default_value=(.3,.5,.4+es_[0]*.001); L.new(tc.outputs['Object'],mp.inputs[0]); n_=N('ShaderNodeTexNoise'); n_.inputs['Scale'].default_value=1; n_.inputs['Detail'].default_value=2; L.new(mp.outputs[0],n_.inputs['Vector']); v_=mr(n_.outputs['Fac'],.70,.76,0,1)
            if ac is None: ac=v_
            else: a_=N('ShaderNodeMath'); a_.operation='MAXIMUM'; L.new(ac,a_.inputs[0]); L.new(v_,a_.inputs[1]); ac=a_.outputs[0]
        ac=mu(ac,mr(noise(7,2),.42,.60,0,float(ray))); rb=I['Roughness'].links[0].from_socket if I['Roughness'].links else None; ad=N('ShaderNodeMath'); ad.operation='ADD'; ad.use_clamp=True; L.new(mu(ac,.30),ad.inputs[0]); (L.new(rb,ad.inputs[1]) if rb else setattr(ad.inputs[1],'default_value',rough)); L.new(ad.outputs[0],I['Roughness']); bp=N('ShaderNodeBump'); bp.inputs['Distance'].default_value=.00025; bp.invert=True; L.new(ac,bp.inputs['Height']); (L.new(nr,bp.inputs['Normal']) if nr else None); nr=bp.outputs['Normal']
    if nr: L.new(nr,I['Normal'])
    return m
def vidrio(name,tinte=(.93,.97,1),rough=.02,refl=1.0,grietas=False):
    """vidrio sin refraccion (transparente + reflejo Fresnel): limpio y rapido"""
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; L=nt.links; N=nt.nodes.new; nt.nodes.remove(nt.nodes['Principled BSDF']); o=nt.nodes['Material Output']; t=N('ShaderNodeBsdfTransparent'); t.inputs[0].default_value=(*tinte,1); g=N('ShaderNodeBsdfAnisotropic'); g.inputs['Roughness'].default_value=rough; f=N('ShaderNodeFresnel'); f.inputs[0].default_value=1.45; mx=N('ShaderNodeMixShader'); ma=N('ShaderNodeMath'); ma.operation='MULTIPLY'; ma.inputs[1].default_value=refl; L.new(f.outputs[0],ma.inputs[0]); fac=ma.outputs[0]
    tc0=N('ShaderNodeTexCoord'); n0=N('ShaderNodeTexNoise'); n0.inputs['Scale'].default_value=11; n0.inputs['Detail'].default_value=6; L.new(tc0.outputs['Object'],n0.inputs['Vector']); r0=N('ShaderNodeMapRange'); r0.inputs[1].default_value=.46; r0.inputs[2].default_value=.72; r0.inputs[3].default_value=rough; r0.inputs[4].default_value=rough+.13; L.new(n0.outputs['Fac'],r0.inputs[0]); L.new(r0.outputs[0],g.inputs['Roughness'])
    if grietas:
        tc=N('ShaderNodeTexCoord'); v=N('ShaderNodeTexVoronoi'); v.feature='DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value=15; L.new(tc.outputs['Object'],v.inputs['Vector']); r=N('ShaderNodeMapRange'); r.inputs[1].default_value=0; r.inputs[2].default_value=.018; r.inputs[3].default_value=.75; r.inputs[4].default_value=0; L.new(v.outputs['Distance'],r.inputs[0]); n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=9; L.new(tc.outputs['Object'],n.inputs['Vector']); r2=N('ShaderNodeMapRange'); r2.inputs[1].default_value=.45; r2.inputs[2].default_value=.62; r2.inputs[4].default_value=.55; L.new(n.outputs['Fac'],r2.inputs[0]); a=N('ShaderNodeMath'); a.operation='ADD'; L.new(fac,a.inputs[0]); a2=N('ShaderNodeMath'); a2.operation='MAXIMUM'; L.new(r.outputs[0],a2.inputs[0]); L.new(r2.outputs[0],a2.inputs[1]); L.new(a2.outputs[0],a.inputs[1]); a.use_clamp=True; fac=a.outputs[0]
        d=N('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(.10,.13,.11,1); mg=N('ShaderNodeMixShader'); mg.inputs[0].default_value=.6; L.new(g.outputs[0],mg.inputs[1]); L.new(d.outputs[0],mg.inputs[2]); g=mg
    L.new(fac,mx.inputs[0]); L.new(t.outputs[0],mx.inputs[1]); L.new(g.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],o.inputs['Surface']); return m
def emi(n,c,e): return mat(n,(.02,.02,.02),.4,emis=c,es=e)
# ---------------------------------------------------------------- ruido vectorizado para arrugas
_rt=np.random.default_rng(8).random((64,64,64)).astype(np.float32)
def vn(x,y,z):
    i,j,k=[np.floor(q).astype(int) for q in(x,y,z)]; f=[q-np.floor(q) for q in(x,y,z)]; u,v,w=[q*q*(3-2*q) for q in f]; g=lambda a,b,c:_rt[(i+a)&63,(j+b)&63,(k+c)&63]
    l=lambda a,b,t:a+(b-a)*t; return l(l(l(g(0,0,0),g(1,0,0),u),l(g(0,1,0),g(1,1,0),u),v),l(l(g(0,0,1),g(1,0,1),u),l(g(0,1,1),g(1,1,1),u),v),w)
def arruga(a,s,sd,f=20.,c=.85):
    q=s*f+1.25*np.sin(a+sd)+.6*np.sin(2*a+sd*1.7); n=vn(np.cos(a)*c+sd*3.1+9,np.sin(a)*c+sd+9,q+40); n2=vn(np.cos(a)*1.9+sd+19,np.sin(a)*1.9+sd*2.3+19,q*2.1+80); return (1-np.abs(2*n-1))**1.7-.42+.38*((1-np.abs(2*n2-1))**1.5-.4)
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
# ---------------------------------------------------------------- utilidades de modelado
class Rig2(Rig):
    def __init__(s,J,pre=''):
        super().__init__(); s.J=J; s.pre=pre; s.w={}
        for n,(p,l) in J.items(): s.joint(n,l,p); s.w[n]=(s.w[p] if p else np.zeros(3))+np.asarray(l,float)
    def malla(s,V,F,mats,parent=None,mi=None,smooth=True,loc=(0,0,0),rot=(0,0,0)):
        me=bpy.data.meshes.new('m'); me.from_pydata([tuple(map(float,v)) for v in V],[],[tuple(map(int,f)) for f in F]); o=bpy.data.objects.new('m',me); s.sc.collection.objects.link(o)
        for m in(mats if isinstance(mats,(list,tuple)) else [mats]): me.materials.append(m)
        if mi is not None: me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
        me.polygons.foreach_set('use_smooth',np.full(len(me.polygons),smooth)); o.location=loc; o.rotation_euler=rot
        if parent: o.parent=s.j[parent]
        return o
    def rejilla(s,fn,nu,nv,cu=False): # fn(U,V)->xyz ; cu: cerrada en u
        u=np.arange(nu)/(nu if cu else nu-1); v=np.arange(nv)/(nv-1); U,VV=np.meshgrid(u,v); P=np.stack(fn(U,VV),-1).reshape(-1,3); F=[]; m=nu if cu else nu-1
        i,j=np.meshgrid(np.arange(m),np.arange(nv-1)); a=j*nu+i; b=j*nu+(i+1)%nu; return P,np.stack([a,b,b+nu,a+nu],-1).reshape(-1,4)
    def tubo(s,p,m,pts,r,cyc=False,smooth=True):
        cu=bpy.data.curves.new('t','CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=5; cu.use_fill_caps=True
        if smooth: sp=cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts)-1); [(setattr(b,'co',c),setattr(b,'handle_left_type','AUTO'),setattr(b,'handle_right_type','AUTO')) for b,c in zip(sp.bezier_points,pts)]
        else: sp=cu.splines.new('POLY'); sp.points.add(len(pts)-1); [setattr(b,'co',(*c,1)) for b,c in zip(sp.points,pts)]
        sp.use_cyclic_u=cyc; o=bpy.data.objects.new('t',cu); s.sc.collection.objects.link(o); cu.materials.append(m)
        if p: o.parent=s.j[p]
        return o
    def tira(s,p,m,pts,w,th,up): # cincha: cinta con grosor a lo largo de puntos; up=normal aproximada por punto
        P=np.array(pts,float); n=len(P); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; U=np.array(up,float); U=np.broadcast_to(U,P.shape); B=np.cross(T,U); B/=np.linalg.norm(B,axis=1)[:,None]; U=np.cross(B,T); V=np.concatenate([P-B*w/2,P+B*w/2,P+B*w/2+U*th,P-B*w/2+U*th]); F=[]
        for i in range(n-1):
            for a,b in((0,1),(1,2),(2,3),(3,0)): F.append((a*n+i,b*n+i,b*n+i+1,a*n+i+1))
        return s.malla(V,F,m,p)
    def texto(s,p,m,tx,loc,rot,size,ex=.0006,al='CENTER'):
        cu=bpy.data.curves.new('tx','FONT'); cu.body=tx; cu.size=size; cu.extrude=ex; cu.align_x=al; cu.align_y='CENTER'; o=bpy.data.objects.new('tx',cu); s.sc.collection.objects.link(o); cu.materials.append(m); o.location=loc; o.rotation_euler=rot; o.parent=s.j[p]; return o
    def tornillos(s,p,m,c,r,n,eje,rr=.0035,h=.003): # corona de tornillos alrededor de c, normal 'eje'
        e=Vector(eje).normalized(); a=e.orthogonal().normalized(); b=e.cross(a)
        for k in range(n): q=Vector(c)+(a*C(2*pi*k/n)+b*S(2*pi*k/n))*r; s.cyl(p,m,q,rr,h,e.to_track_quat('Z','Y').to_euler(),bev=.0008,seg=8)
    def esqueleto(s,js):
        ar=bpy.data.armatures.new('A'); o=bpy.data.objects.new('A',ar); s.sc.collection.objects.link(o); bpy.context.view_layer.objects.active=o; bpy.ops.object.mode_set(mode='EDIT')
        for n in js: b=ar.edit_bones.new(n); b.head=s.w[n]; b.tail=s.w[n]+np.array([0,.05,0]); b.roll=0
        bpy.ops.object.mode_set(mode='OBJECT')
        for n in js: c=o.pose.bones[n].constraints.new('COPY_TRANSFORMS'); c.target=s.j[n]
        o.hide_render=True; s.arm=o
    def piel(s,o,W): # W: {hueso: pesos por vertice}
        for n,w in W.items():
            g=o.vertex_groups.new(name=n); q=np.round(w,3)
            for val in np.unique(q):
                if val>0: g.add([int(i) for i in np.where(q==val)[0]],float(val),'REPLACE')
        m=o.modifiers.new('a','ARMATURE'); m.object=s.arm; m.use_deform_preserve_volume=True
    def manga(s,c,zr,W,mats,sx=1,sy=1,pl=.010,juntas=(),sd=0,nz=150,na=96,sector=None,oy=None): # miembro de tela en postura de reposo
        z=np.array([q[0] for q in zr]); r=np.array([q[1] for q in zr]); z0,z1=z[0],z[-1]; pz=lambda t:np.interp(t,(z-z0)/(z1-z0),r)
        def fn(U,V):
            a=U*2*pi; Z=z0+(z1-z0)*V; rr=pz(V); k=.46+sum(1.30*np.exp(-((Z-j)/.075)**2) for j in juntas); w=arruga(a,Z,sd)*pl*np.minimum(k,1.6)*np.minimum(1,np.minimum(V,1-V)*14)*1.22; w=w+pl*.75*(vn(np.cos(a)*1.1+sd,np.sin(a)*1.1+sd*2+9,Z*7.+30)-.5)*np.minimum(1,np.minimum(V,1-V)*10); rr=rr+w; dy=np.interp(V,(z-z0)/(z1-z0),oy) if oy is not None else 0; return c[0]+rr*np.cos(a)*sx,c[1]+rr*np.sin(a)*sy+dy,Z
        # suaviza el perfil
        zz=np.linspace(0,1,60); ker=np.ones(7)/7; rs=np.convolve(np.pad(pz(zz),3,mode='edge'),ker,'valid'); pz=lambda t:np.interp(t,zz,rs)
        P,F=s.rejilla(fn,na,nz,True); mi=None
        if sector is not None: a=np.arctan2(P[F].mean(1)[:,1]-c[1],P[F].mean(1)[:,0]-c[0]); mi=sector(a,P[F].mean(1)[:,2]).astype(int)
        o=s.malla(P,F,mats,None,mi); s.piel(o,W(P[:,2])); return o
# ---------------------------------------------------------------- rostro humano
import humano_bl as HB
def cabeza(g,vieja=False):
    """la misma mujer en los dos trajes; la version vieja, palida y fria"""
    H=g.j['cabeza']; o,obs,E,I=HB.cabeza_real(H,(0,.070,.150),edad=.10 if not vieja else .22,tono=(.93,.86,.82) if not vieja else (.80,.84,.86),frio=0 if not vieja else .55,semilla=3 if not vieja else 7)
    for s in'LR': # los globos oculares pasan a girar con las articulaciones del esqueleto
        e=E['ojo'+s]; j=g.j['ojo'+s]; c=np.array(e.location)-np.array(g.w['ojo'+s]-g.w['cabeza']); 
        for k in list(e.children): k.parent=j; k.location=tuple(c); g.desvio=max(getattr(g,'desvio',0),float(np.abs(c).max()))
        bpy.data.objects.remove(e)
    g.caras=[x for x in obs if x.type=='MESH' and x.data.shape_keys]; g.pelos=[x for x in obs if x not in g.caras]
    # auricular y microfono; cuello interior del traje
    mt=g.M['met']; osc=g.M['osc']; g.cyl('cabeza',osc,(.0775,.004,.138),.0155,.014,(0,R(90),0),bev=.004); g.tubo('cabeza',osc,[(.0790,.008,.132),(.0740,.050,.104),(.0480,.092,.090),(.0270,.1075,.0865)],.0014); g.sph('cabeza',osc,(.0245,.1085,.0862),(.0070,.0045,.0045),seg=20)
    P,F=g.rejilla(lambda U,V:((.062+.030*V**1.6)*np.cos(U*2*pi),(.066+.030*V**1.6)*np.sin(U*2*pi)+.004,.044-.050*V),60,14,True); ob=g.malla(P,F,g.M['graf'],'cabeza'); so=ob.modifiers.new('s','SOLIDIFY'); so.thickness=.004
# ---------------------------------------------------------------- NOA
def noa(vieja=False):
    g=Rig2(RG.AST); v=vieja; k=.55 if v else 1; ar=(.30,.18,.10) if not v else (.045,.070,.040); A=lambda s,u,f:(s,u-(.16 if v else 0),min(1,f+(.35 if v else 0)),ar); wc=(.32,.30,.28) if not v else (.16,.10,.06); q=lambda c:tuple(np.array(c)*(k if v else 1))
    M=g.M=dict(tela=mat('tela',q((.44,.43,.405)),.88,suc=A(5,.46,.75),bump=(17,.0060),fino=(420,.0005),rip=240),graf=mat('graf',(.048,.052,.060),.82,suc=A(6,.50,.55),bump=(17,.0050),fino=(420,.0005),rip=300),duro=mat('duro',q((.60,.585,.555)),.40,coat=.15 if not v else 0,suc=A(9,.48,.70),uso=(wc,1.),fino=(160,.0003),ray=1.),osc=mat('osc',(.026,.027,.031),.52,suc=A(12,.52,.50),uso=((.13,.125,.12),.9),fino=(220,.0004),ray=.7),
        met=mat('met',(.40,.39,.38),.27,1,suc=A(16,.52,.55),uso=((.62,.60,.57),.7),ray=1.),nar=mat('nar',q((.78,.175,.022)),.42,coat=.2 if not v else 0,suc=A(12,.48,.65),uso=((.42,.36,.30),1.),ray=.8),bl=mat('bl',q((.78,.77,.74)),.5,suc=A(14,.58,.4)),tx=mat('tx',(.02,.02,.024),.6),
        luz=emi('luz',(.32,.74,1.0),0 if v else 6),amb=emi('amb',(1,.36,.06),0 if v else 7),pant=emi('pant',(.10,.75,.95),0 if v else 3.2),bal=emi('bal',(1,.34,.05),14),lamp=emi('lamp',(.80,.92,1.),0 if v else 9))
    t,gr,d,o,mt,na,bl,tx=[M[x] for x in('tela','graf','duro','osc','met','nar','bl','tx')]
    g.esqueleto(['pelvis','torso','pecho']+[a+s for s in'LR' for a in('hombro','codo','mano','cadera','rodilla','pie')])
    zp,zt,zc=g.w['pelvis'][2],g.w['torso'][2],g.w['pecho'][2]
    # --- torso continuo de tela con paneles laterales oscuros
    def wt(z): a=ss(zt-.05,zt+.07,z); b=ss(zc-.09,zc+.06,z); return {'pelvis':1-a,'torso':a*(1-b),'pecho':a*b}
    g.manga((0,0),[(zp-.125,.060),(zp-.085,.128),(zp-.02,.160),(zp+.06,.150),(zp+.15,.133),(zp+.24,.142),(zp+.36,.166),(zp+.47,.168),(zp+.535,.135),(zp+.575,.088)],wt,[t,gr],1.09,.80,.0095,(zp+.08,zp+.20),2.3,150,128,lambda a,z:(np.abs(np.cos(a))>.80)&(z<zp+.43)&(z>zp-.05))
    for x in(-1,1): g.tubo('torso',o,[(x*.090,.118-.010*0,-.02),(x*.088,.106,.05),(x*.094,.112,.13)],.0022)
    # --- brazos y piernas de tela con piel
    for s,x in(('L',-1),('R',1)):
        S0,E0,W0=g.w['hombro'+s],g.w['codo'+s],g.w['mano'+s]
        def wa(z,S0=S0,E0=E0,W0=W0,s=s): p=ss(S0[2]-.005,S0[2]+.075,z); e=1-ss(E0[2]-.045,E0[2]+.045,z); m=1-ss(W0[2]-.02,W0[2]+.02,z); return {'pecho':p,'hombro'+s:(1-p)*(1-e),'codo'+s:e*(1-m),'mano'+s:e*m}
        g.manga((S0[0],S0[1]),[(S0[2]+.075,.030),(S0[2]+.050,.062),(S0[2],.071),(S0[2]-.10,.0605),(E0[2]+.03,.0545),(E0[2]-.03,.0555),(E0[2]-.10,.0540),(W0[2]+.03,.0410),(W0[2]-.012,.0400)],wa,[t,gr],1,1.04,.0088,(E0[2],E0[2]+.035,W0[2]+.045,S0[2]-.03),5+x,170,84,lambda a,z,x=x:(np.cos(a)*-x>.55)|((z<E0[2]+.028)&(z>E0[2]-.028)&(np.sin(a)>.1)))
        H0,K0,F0=g.w['cadera'+s],g.w['rodilla'+s],g.w['pie'+s]
        def wl(z,H0=H0,K0=K0,F0=F0,s=s): p=ss(H0[2]-.02,H0[2]+.085,z); e=1-ss(K0[2]-.06,K0[2]+.06,z); f=1-ss(F0[2]-.02,F0[2]+.05,z); return {'pelvis':p,'cadera'+s:(1-p)*(1-e),'rodilla'+s:e*(1-f),'pie'+s:e*f}
        g.manga((H0[0],0),[(H0[2]+.075,.050),(H0[2]+.045,.082),(H0[2]-.03,.0915),(H0[2]-.18,.0800),(K0[2]+.05,.0640),(K0[2]-.03,.0630),(K0[2]-.13,.0665),(K0[2]-.27,.0540),(F0[2]+.11,.0500),(F0[2]+.03,.0470)],wl,[t,gr],1,1.05,.0105,(K0[2],K0[2]+.05,F0[2]+.09,H0[2]-.02),13+x,200,96,lambda a,z,x=x:(np.cos(a)*-x>.62)|((z<K0[2]+.05)&(z>K0[2]-.055)&(np.sin(a)<-.25)),oy=[.0,.0,.0,.002,.004,0,-.008,-.004,-.001,0])
    # --- cadera: cinturon, bolsas y faldones
    zb=.088; el=lambda a,r=.157,sy=.80,z=zb:(r*1.09*C(a),r*sy*S(a),z)
    g.tira('pelvis',o,[el(2*pi*i/60) for i in range(61)],.046,.007,[(C(2*pi*i/60),S(2*pi*i/60),0) for i in range(61)])
    g.box('pelvis',mt,(0,.140,zb),(.062,.020,.046),bev=.005); g.box('pelvis',o,(0,.151,zb),(.040,.008,.028),bev=.003); g.tornillos('pelvis',mt,(0,.151,zb),.024,4,(0,1,0),.0025)
    for a,w,h in((62,.050,.070),(118,.050,.070),(28,.052,.080),(152,.052,.080)):
        p=el(R(a),.172,.80,zb-.022); ro=(0,0,R(a-90)); g.box('pelvis',gr,p,(w,.038,h),rot=ro,bev=.009); n=np.array([C(R(a)),S(R(a)),0]); g.box('pelvis',o,tuple(np.array(p)+n*.0195+[0,0,h*.27]),(w*.96,.008,h*.40),rot=ro,bev=.003); g.box('pelvis',na if w==.050 else mt,tuple(np.array(p)+n*.0245+[0,0,h*.13]),(w*.22,.004,h*.20),rot=ro,bev=.001)
    for a in(270,226,314): # placas traseras del faldon
        n=np.array([C(R(a)),S(R(a)),0]); p=np.array(el(R(a),.176,.86,-.028)); ro=(0,0,R(a-90)); g.box('pelvis',d,tuple(p),(.098,.020,.150),rot=ro,bev=.009); g.box('pelvis',o,tuple(p+n*.0105-[0,0,.030]),(.070,.006,.050),rot=ro,bev=.003); g.box('pelvis',na,tuple(p+n*.012+[0,0,.046]),(.060,.004,.009),rot=ro,bev=.001); g.tornillos('pelvis',mt,tuple(p+n*.0100+[0,0,.0]),.057,4,tuple(n),.0026)
    # --- peto y unidad de control
    Pc='pecho'; P,F=g.rejilla(lambda U,V:((.128-.030*V**3-.018*(1-V)**2)*np.sign(U-.5)*np.abs(2*U-1)**.85,.150-.042*(2*U-1)**4*(1)-.028*V**2.5-.012*(1-V)**2+.006*np.exp(-((V-.55)/.2)**2),-.085+.225*V),60,50); oc=g.malla(P,F,d,Pc); so=oc.modifiers.new('s','SOLIDIFY'); so.thickness=.016; so.offset=1; bv=oc.modifiers.new('b','BEVEL'); bv.width=.005; bv.segments=3; bv.limit_method='ANGLE'
    g.tubo(Pc,o,[(0,.1665,-.075),(0,.171,.02),(0,.166,.10),(0,.151,.165)],.0016); 
    for x in(-1,1): g.tubo(Pc,o,[(x*.050,.162,.105),(x*.085,.147,.112),(x*.106,.130,.120)],.0014); g.tornillos(Pc,mt,(x*.094,.1455,.020),.0,1,(x*.25,1,0),.0040); g.tornillos(Pc,mt,(x*.082,.1455,-.062),.0,1,(x*.2,1,0),.0040); g.tornillos(Pc,mt,(x*.078,.1450,.155),.0,1,(x*.2,1,.3),.0040)
    g.box(Pc,o,(0,.183,-.012),(.150,.034,.112),bev=.010); g.box(Pc,d,(0,.196,-.012),(.158,.014,.120),bev=.007); g.box(Pc,o,(-.022,.2030,.006),(.092,.006,.062),bev=.004)
    rnd=random.Random(2)
    for i in range(12): h=.006+.026*abs(S(i*.9+1))*(.5+.5*rnd.random()); g.box(Pc,M['pant'],(-.058+i*.0036,.2064,-.016+h/2),(.0022,.0010,h),bev=0)
    for i in range(4): g.box(Pc,M['pant'],(-.004+(.0045 if i%2 else 0),.2064,.026-i*.0085),(.024-(.009 if i%2 else 0),.0010,.0022),bev=0)
    g.texto(Pc,M['pant'],'O2 87',(-.041,.2064,.030),(R(90),0,R(180)),.0105,0); g.cyl(Pc,mt,(.052,.206,.018),.0145,.012,(R(90),0,0),bev=.002); g.tornillos(Pc,o,(.052,.2115,.018),.0105,10,(0,1,0),.0013,.004); g.cyl(Pc,na,(.052,.206,-.022),.0095,.012,(R(90),0,0),bev=.003)
    for i in range(3): g.box(Pc,(M['luz'],M['luz'],M['amb'])[i],(.034+i*.018,.2040,-.050),(.010,.003,.006),bev=.001)
    for i in range(5): g.box(Pc,o,(-.058+i*.012,.2035,-.050),(.007,.004,.010),bev=.0015)
    # placa del nombre
    pl=g.box(Pc,o,(0,.1560,.176),(.128,.010,.046),rot=(R(16),0,0),bev=.004); g.box(Pc,bl,(0,.1610,.177),(.118,.006,.036),rot=(R(16),0,0),bev=.002); g.texto(Pc,tx,'NOA',(0,.1655,.1790),(R(90-16),0,R(180)),.033,.0004); g.box(Pc,na,(0,.1672,.1640),(.108,.0030,.0035),rot=(R(16),0,0),bev=.0005)
    # cinchas de hombro con hebillas
    for x in(-1,1):
        pts=[(x*.098,.150,-.050),(x*.104,.152,.03),(x*.108,.140,.105),(x*.110,.105,.180),(x*.108,.045,.222),(x*.104,-.03,.226),(x*.100,-.10,.200)]; T=[]
        for i in range(len(pts)-1):
            for u in np.linspace(0,1,6,endpoint=False): T.append(tuple(np.array(pts[i])*(1-u)+np.array(pts[i+1])*u))
        T=np.array(T); ker=np.ones(5)/5; T=np.stack([np.convolve(np.pad(T[:,c],2,mode='edge'),ker,'valid') for c in range(3)],1); up=T-np.array([0,0,.06]); up[:,0]*=.4; g.tira(Pc,o,T,.036,.0055,up); g.box(Pc,mt,(x*.106,.158,.066),(.046,.010,.020),rot=(R(-8),0,0),bev=.002); g.box(Pc,na,(x*.104,.160,.022),(.022,.006,.030),rot=(R(-3),0,0),bev=.002)
    for x in(-1,1): g.tubo(Pc,o,[(x*.060,.188,-.066),(x*.105,.180,-.105),(x*.150,.090,-.110),(x*.165,-.02,-.075),(x*.130,-.14,-.05)],.0095); g.tubo(Pc,mt,[(x*.060,.186,-.060),(x*.066,.189,-.074)],.0130,smooth=False)
    # --- mochila de soporte vital
    B=Pc; g.box(B,d,(0,-.225,.045),(.330,.150,.440),bev=.045); g.box(B,gr,(0,-.150,.045),(.290,.050,.400),bev=.02); g.box(B,d,(0,-.300,.140),(.240,.040,.190),bev=.018); g.box(B,o,(0,-.3215,.150),(.200,.008,.130),bev=.006)
    for i in range(7): g.box(B,o,(0,-.306,-.012-i*.0165),(.180,.022,.0085),rot=(R(-28),0,0),bev=.002)
    g.box(B,na,(0,-.3265,.190),(.160,.004,.020),bev=.002); g.texto(B,bl,'ECO-3',(-.040,-.3280,.150),(R(90),0,0),.034,.0004); g.texto(B,bl,'SOPORTE VITAL',(0,-.3290,.190),(R(90),0,0),.0135,.0003); g.texto(B,bl,'N.07',(.066,-.3280,.150),(R(90),0,0),.018,.0003); g.box(B,M['amb'],(0,-.3265,.118),(.120,.004,.006),bev=.001)
    g.tornillos(B,mt,(0,-.3205,.140),.0,1,(0,-1,0)); 
    for x in(-1,1):
        for z in(.060,.222): g.tornillos(B,mt,(x*.105,-.3195,z),0,1,(0,-1,0),.0048,.004)
        g.cyl(B,mt,(x*.150,-.262,-.030),.038,.250,bev=.016); g.tor(B,o,(x*.150,-.262,.050),.0385,.0055); g.tor(B,o,(x*.150,-.262,-.095),.0385,.0055); g.cyl(B,na,(x*.150,-.262,.105),.016,.026,bev=.004); g.tubo(B,o,[(x*.150,-.262,.115),(x*.145,-.255,.170),(x*.120,-.235,.215),(x*.100,-.18,.262)],.0085)
        g.cyl(B,o,(x*.085,-.235,-.190),.028,.040,bev=.006); g.cyl(B,mt,(x*.085,-.235,-.206),.020,.018,bev=.003); g.tubo(B,mt,[(x*.055,-.21,.268),(x*.055,-.215,.300),(x*.040,-.215,.312)],.0060)
        g.box(B,gr,(x*.171,-.215,.115),(.022,.110,.130),bev=.008); g.box(B,bl,(x*.183,-.215,.130),(.003,.070,.040),bev=.001); g.texto(B,na,'EVA',(x*.1850,-.215,.130),(R(90),0,R(90)*x),.026,.0003)
    g.tubo(B,mt,[(-.040,-.215,.312),(.040,-.215,.312)],.0060,smooth=False); g.cyl(B,o,(.120,-.255,.300),.0060,.100); g.cyl(B,o,(.120,-.255,.400),.0028,.150); g.sph(B,M['bal'] if v else M['amb'],(.120,-.255,.478),(.0065,.0065,.0065),seg=16)
    # --- casco
    H='cabeza'; y0,z0=-.002,.148; prof=lambda x,X,n,rr:rr*np.maximum(1-(np.abs(x)/X)**n,0)**(1/n)
    def casq(x,th,X,n,rr,atras=1.0): r=prof(x,X,n,rr); c=np.cos(th); return x,y0+r*c*np.where(c<0,atras,1.0),z0+r*np.sin(th)
    def shell(U,V):
        x=.1575*np.sin((U-.5)*pi); th=R(-60)+R(300)*V; ax=np.abs(x); dt=np.degrees(th); cre=.0065*(1-ss(.020,.034,ax))*ss(52,66,dt)*(1-ss(205,222,dt)); gro=0
        for q_ in(62,104,152,200): gro=gro+np.exp(-((dt-q_)/.75)**2)*(dt>55)
        gro=gro+np.exp(-((ax-.074)/.0016)**2)*(dt>62)*(dt<230)+np.exp(-((ax-.120)/.0016)**2)*(dt>104)*(dt<152); return casq(x,th,.1585,2.5,.1720+cre-.0022*np.minimum(gro,1),1.07)
    P,F=g.rejilla(shell,190,300); U=np.arcsin(np.clip(P[:,0]/.1575,-1,1)); c=P[F].mean(1); th=np.degrees(np.arctan2(c[:,2]-z0,c[:,1]-y0)); hue=((np.abs(c[:,0])/.1215)**5+(np.abs(th-3)/38.5)**5<1); F=F[~hue]; c=c[~hue]; th=th[~hue]; mi=np.where((np.abs(c[:,0])<.0325)&(th>62)&(th<200),1,np.where((np.abs(c[:,0])>.074)&((th>104)&(th<152)),2,0)); os_=g.malla(P,F,[d,na,gr],H,mi); so=os_.modifiers.new('s','SOLIDIFY'); so.thickness=.007; so.offset=-1
    def bor(X,Tt,X2,n,rr,e=5,m=110): 
        o_=[]; 
        for i in range(m): a=2*pi*i/m; x=X*abs(C(a))**(2/e)*np.sign(C(a)); t_=R(3+Tt*abs(S(a))**(2/e)*np.sign(S(a))); o_.append(tuple(float(q) for q in casq(np.array(x),np.array(t_),X2,n,rr)))
        return o_
    g.tubo(H,o,bor(.1215,38.5,.1585,2.5,.1745),.0078,True,False); g.tubo(H,mt,bor(.1300,42.0,.1585,2.5,.1735),.0026,True,False)
    P,F=g.rejilla(lambda U,V:casq(.126*np.sin((U-.5)*pi),R(-38)+R(82)*V,.150,2.7,.1835),90,80); g.malla(P,F,vidrio('vidrio',(.95,.98,1.0),.015,.75 if not v else .9,v),H)
    if not v:   # visor dorado abatible
        G='dorado'; f2=lambda U,V:(lambda q:(q[0],q[1]-y0,q[2]-z0))(casq(.1335*np.sin((U-.5)*pi),R(-37)+R(80)*V,.1500,3.1,.1925)); P,F=g.rejilla(f2,100,90); g.malla(P,F,mat('dorado',(.95,.55,.18),.045,1,fino=(30,.00004)),G); bb=[(a,b-y0,c_-z0) for a,b,c_ in bor(.1345,40.5,.1500,3.1,.1925,7)]; g.tubo(G,d,bb,.0048,True,False)
        for x in(-1,1): g.box(G,d,(x*.150,.055,.012),(.012,.120,.034),rot=(0,0,x*R(12)),bev=.004); g.cyl(G,mt,(x*.1668,0,0),.020,.018,(0,R(90),0),bev=.003); g.tornillos(G,o,(x*.1763,0,0),.012,6,(1,0,0),.0020)      # la bisagra sobresale del auricular: al ras, las dos caras se peleaban por verse
    for x in(-1,1):
        g.cyl(H,o,(x*.1600,-.006,.148),.044,.026,(0,R(90),0),bev=.006); g.tornillos(H,mt,(x*.1730,-.006,.148),.036,8,(1,0,0),.0026); 
        g.box(H,d,(x*.166,-.052,.222),(.034,.074,.034),rot=(R(10),0,x*R(-6)),bev=.008); 
        for i in range(3): g.cyl(H,o,(x*(.156+i*.0100),-.0125,.2290),.0060,.008,(R(80),0,0),bev=.001,seg=20); g.sph(H,M['lamp'],(x*(.156+i*.0100),-.0085,.2297),(.0044,.0030,.0044),seg=16)
        g.box(H,M['luz'],(x*.1735,-.060,.186),(.003,.034,.005),bev=.001); g.tubo(H,o,[(x*.120,-.130,.080),(x*.135,-.175,.040),(x*.120,-.200,-.03),(x*.085,-.205,-.08)],.0100); g.box(H,bl,(x*.1525,-.075,.118),(.003,.048,.018),rot=(0,x*R(4),x*R(-14)),bev=.001)
    g.texto(H,tx,'NOA',(.1560,-.075,.118),(R(90),0,R(90-14)),.017,.0003); g.texto(H,tx,'NOA',(-.1560,-.075,.118),(R(90),0,R(-90+14)),.017,.0003)
    g.cyl(H,o,(-.120,-.110,.300),.0030,.130,(R(12),R(-8),0)); g.sph(H,M['amb'],(-.129,-.123,.364),(.0050,.0050,.0050),seg=14)
    for i in range(6): g.box(H,o,(0,-.1810+.004*abs(i-2.5),.095+i*.013),(.070,.012,.0065),rot=(R(18),0,0),bev=.002)
    # interior: acolchado, anillo de cuello, tiras de luz
    P,F=g.rejilla(lambda U,V:casq(.146*np.sin((U-.5)*pi),R(56)+R(180)*V,.1480,2.5,.1600,1.07),60,60); g.malla(P,F,gr,H); g.tor(H,mt,(0,.004,.018),.112,.0165,sc=(1,1.02,1)); g.tor(H,o,(0,.004,.036),.105,.0110,sc=(1,1.02,1)); g.tor('cuello',o,(0,.004,.022),.108,.0140); g.tor('cuello',mt,(0,.004,.004),.112,.0100); g.tornillos('cuello',o,(0,.004,.004),.121,16,(0,0,1),.0030,.012); g.cyl('cuello',gr,(0,0,-.030),.092,.070,bev=.01)
    lc=emi('tira',(.62,.86,1.0),0 if v else 5); g.lampM=lc; g.tubo(H,lc,[(x_*.098,.106-.4*x_*x_*0,.262) for x_ in(-1,-.5,0,.5,1)],.0022)
    al=bpy.data.lights.new('caraluz','AREA'); al.shape='RECTANGLE'; al.size=.15; al.size_y=.035; al.color=(.72,.88,1.0); al.energy=0; al.spread=R(110); ao=bpy.data.objects.new('caraluz',al); g.sc.collection.objects.link(ao); ao.parent=g.j[H]; ao.location=(.0,.118,.268); ao.rotation_euler=(R(-34),0,0); ao.visible_glossy=False; g.caraluz=al
    al2=bpy.data.lights.new('caraluz2','AREA'); al2.size=.07; al2.color=(.45,.75,1.0); al2.energy=0; a2=bpy.data.objects.new('caraluz2',al2); g.sc.collection.objects.link(a2); a2.parent=g.j[H]; a2.location=(-.075,.125,.060); a2.rotation_euler=(R(118),0,R(-34)); a2.visible_glossy=False; g.caraluz2=al2
    cabeza(g,v)
    # --- hombreras, codos, guantes, rodilleras, botas
    for s,x in(('L',-1),('R',1)):
        h='hombro'+s; hh='hombrera'+s
        def capa(rr,z1,z2,e): return lambda U,V:((rr+e*V)*np.cos(R(-122)+R(244)*U)*np.cos(R(82)*(1-V)+R(-18)*V)*x*1.0+x*.004,(rr+e*V)*1.06*np.sin(R(-122)+R(244)*U)*np.cos(R(82)*(1-V)+R(-18)*V),(rr)*np.sin(R(84)*(1-V)+R(-22)*V)*.98+.006)
        for rr,m,e in((.0800,d,.004),(.0745,o,.006)): P,F=g.rejilla(capa(rr,0,0,e),44,26); ob=g.malla(P+(np.array([0,0,-.022]) if m is o else 0),F,m,hh); so=ob.modifiers.new('s','SOLIDIFY'); so.thickness=.008; so.offset=1; bv=ob.modifiers.new('b','BEVEL'); bv.width=.0025; bv.segments=2; bv.limit_method='ANGLE'
        g.sph(hh,gr,(-x*.004,0,-.012),(.0705,.0745,.0700),seg=40); [g.tor(hh,gr,(-x*.004,0,-.030+q*.021),(.0715-.0035*abs(q)**1.7-.004*max(q,0)),.0042,sc=(1,1.05,1)) for q in(-1,0,1,2)]
        g.box(hh,na,(x*.092,0,.014),(.006,.050,.030),rot=(0,x*R(6),0),bev=.002); g.texto(hh,bl,'07',(x*.0962,0,.014),(R(90),0,R(90)*x),.024,.0003); g.tornillos(hh,mt,(x*.086,.040,.026),0,1,(x,.45,.2),.0035); g.tornillos(hh,mt,(x*.086,-.040,.026),0,1,(x,-.45,.2),.0035)
        g.tor(h,gr,(0,0,-.135),.0605,.0050,sc=(1,1.04,1)); g.box(h,bl,(x*.0600,.004,-.165),(.006,.036,.026),bev=.002); g.box(h,na,(x*.0628,.004,-.165),(.003,.026,.006),bev=.001)
        co='codo'+s; g.sph(co,o,(0,-.030,.0),(.040,.036,.048)); g.sph(co,d,(0,-.038,.0),(.030,.032,.036)); g.tornillos(co,mt,(0,-.0705,0),0,1,(0,-1,0),.0040); g.tor(co,o,(0,0,-.060),.0570,.0045); g.tor(co,mt,(0,0,-.226),.0435,.0095); g.tor(co,na,(0,0,-.210),.0425,.0050); g.tornillos(co,o,(0,0,-.226),.0520,10,(0,0,1),.0024,.010)
        g.box(co,o,(x*.006,.050,-.128),(.062,.020,.094),bev=.007); g.box(co,d,(x*.006,.058,-.128),(.056,.010,.086),bev=.004); g.box(co,M['pant'],(x*.006,.0632,-.118),(.040,.0015,.046),bev=.0005)
        for i in range(4): g.box(co,tx,(x*.006,.0642,-.102-i*.0105),(.030-.006*(i%2),.0010,.0030),bev=0)
        for i in range(3): g.box(co,(na,mt,mt)[i],(x*.006-.016+i*.016,.0640,-.156),(.010,.004,.008),bev=.001)
        # guante: palma con almohadillas, tres falanges por dedo, pliegues en cada articulacion y puntas de goma
        mn='mano'+s; P,F=g.rejilla(lambda U,V:((.0150+.0030*np.sin(V*pi)-.0030*V)*np.sign(np.cos(U*2*pi))*np.abs(np.cos(U*2*pi))**.72,.0008+(.0265+.0145*np.minimum(V*1.9,1)-.0020*V)*np.sign(np.sin(U*2*pi))*np.abs(np.sin(U*2*pi))**.8,.012-(.100-.010*np.abs(np.sin(U*2*pi)))*V),48,24,True); g.malla(P,F,gr,mn); g.box(mn,o,(x*.0165,.0,-.050),(.007,.060,.054),bev=.0035); g.box(mn,na,(x*.0205,0,-.034),(.003,.040,.006),bev=.001)
        g.sph(mn,gr,(-x*.0085,.0185,-.036),(.0135,.0175,.031),seg=26); g.sph(mn,gr,(-x*.0085,-.0190,-.040),(.0120,.0155,.033),seg=26); g.sph(mn,gr,(-x*.0065,.002,-.077),(.0130,.0340,.0135),seg=30)
        for i in range(4):
            a_,b_,c_=f'd{s}{i}',f'e{s}{i}',f'f{s}{i}'; l0,l1,l2=RG.FAL[i]; r=(.0101,.0104,.0099,.0089)[i]; n_=RG.NUD[i]; g.sph(mn,o,(x*.0035,n_[1],n_[2]+.001),(.0132,.0102,.0122),seg=22)
            g.perfil(a_,gr,[(.006,r*.98),(-.006,r*1.05),(-l0*.50,r*1.02),(-l0*.82,r*.95),(-l0-.001,r*.93)],seg=22,fine=3); g.box(a_,o,(x*.0077,0,-l0*.48),(.0055,.0122,l0*.56),bev=.002); g.tor(a_,gr,(0,0,-l0+.0035),r*.90,.0016); g.tor(a_,gr,(0,0,-l0*.10),r*.99,.0017)
            g.sph(b_,gr,(0,0,0),(r*.985,)*3,seg=20); g.sph(b_,o,(x*.0032,0,.0),(r*.86,r*.80,r*.92),seg=16); g.perfil(b_,gr,[(.001,r*.95),(-l1*.45,r*.97),(-l1*.85,r*.89),(-l1-.001,r*.87)],seg=22,fine=3); g.box(b_,o,(x*.0070,0,-l1*.52),(.0045,.0104,l1*.52),bev=.0018); g.tor(b_,gr,(0,0,-l1+.0025),r*.84,.0014)
            g.sph(c_,gr,(0,0,0),(r*.915,)*3,seg=18); g.perfil(c_,gr,[(.001,r*.88),(-l2*.45,r*.90),(-l2*.78,r*.80),(-l2*.96,r*.55),(-l2*1.04,r*.20)],seg=22,fine=3); g.perfil(c_,o,[(-l2*.30,r*.91),(-l2*.55,r*.925),(-l2*.82,r*.80),(-l2*1.0,r*.52),(-l2*1.075,r*.16)],seg=22,fine=3)
        pu,pb='pulgar'+s,'pulgab'+s; g.sph(pu,gr,(0,-.003,.003),(.0150,.0165,.0200),seg=26); g.perfil(pu,gr,[(.008,.0132),(-.010,.0136),(-.026,.0122),(-.037,.0112)],seg=24,fine=3); g.box(pu,o,(x*.0100,.0,-.018),(.0050,.0130,.0190),bev=.002); g.tor(pu,gr,(0,0,-.0325),.0108,.0017)
        g.sph(pb,gr,(0,0,0),(.0116,)*3,seg=20); g.perfil(pb,gr,[(.001,.0110),(-.012,.0114),(-.023,.0100),(-.0295,.0066),(-.0320,.0022)],seg=24,fine=3); g.perfil(pb,o,[(-.009,.0116),(-.015,.0117),(-.0238,.0102),(-.0305,.0064),(-.0330,.0020)],seg=24,fine=3)
        # muslo y rodilla
        ca='cadera'+s; zz=-.165; g.tira(ca,o,[(.0855*C(2*pi*i/40),.0885*S(2*pi*i/40),zz) for i in range(41)],.030,.0055,[(C(2*pi*i/40),S(2*pi*i/40),0) for i in range(41)]); g.box(ca,gr,(x*.095,.006,zz-.020),(.030,.080,.110),bev=.008); g.box(ca,o,(x*.111,.006,zz+.012),(.006,.080,.044),bev=.003); g.box(ca,mt,(x*.1145,.006,zz-.004),(.004,.018,.014),bev=.001)
        ro='rodilla'+s; P,F=g.rejilla(lambda U,V:(.058*np.sin(R(-72)+R(144)*U)*(1-.25*(2*V-1)**2),.058+.026*np.cos(R(-72)+R(144)*U)-.020*(2*V-1)**2,.075-.150*V),30,26); ob=g.malla(P,F,d,ro); so=ob.modifiers.new('s','SOLIDIFY'); so.thickness=.010; so.offset=1; bv=ob.modifiers.new('b','BEVEL'); bv.width=.003; bv.segments=2; bv.limit_method='ANGLE'
        g.box(ro,o,(0,.092,.0),(.044,.012,.060),bev=.005); g.box(ro,na,(0,.0985,.0),(.028,.004,.008),bev=.001); 
        for zq in(.045,-.050): g.tira(ro,o,[(.0665*C(2*pi*i/40),.0695*S(2*pi*i/40)-.002,zq) for i in range(41)],.018,.0040,[(C(2*pi*i/40),S(2*pi*i/40),0) for i in range(41)])
        P,F=g.rejilla(lambda U,V:(.044*np.sin(R(-66)+R(132)*U),.046+.020*np.cos(R(-66)+R(132)*U)-.012*V,-.115-.165*V),24,24); ob=g.malla(P,F,d,ro); so=ob.modifiers.new('s','SOLIDIFY'); so.thickness=.008; so.offset=1; g.box(ro,o,(0,.0745,-.195),(.030,.006,.090),bev=.003)
        # bota
        pi_='pie'+s; pt='punta'+s; cn=g.perfil(pi_,o,[(.115,.0620),(.108,.0660),(.060,.0600),(.010,.0560),(-.030,.0540),(-.052,.0500)],sy=1.10,seg=48); zl=-RG.L2P; g.tor('rodilla'+s,na,(0,.0,zl+.098),.0650,.0050,sc=(1,1.10,1)); g.tor('rodilla'+s,mt,(0,.0,zl+.055),.0620,.0055,sc=(1,1.10,1))
        zc=np.array([q.co[2] for q in cn.data.vertices]); cn.parent=None; cn.data.transform(Matrix.Translation(tuple(g.w[pi_]))); e_=ss(.002,.062,zc); g.piel(cn,{'rodilla'+s:e_,pi_:1-e_})      # la cana se dobla por el tobillo: arriba sigue a la espinilla (si no, el pantalon la atraviesa al andar) y abajo al pie
        P,F=g.rejilla(lambda U,V:(.0500*np.sign(np.cos(U*2*pi))*np.abs(np.cos(U*2*pi))**.7*(1-.10*V),-.045+.172*V+.0*U,-.022+(.034*(1-V)**1.3+.026)*np.sign(np.sin(U*2*pi))*np.abs(np.sin(U*2*pi))**.8-.012*V),44,24,True); g.malla(P,F,o,pi_); g.sph(pi_,o,(0,-.045,-.022),(.050,.034,.044)); g.sph(pt,o,(0,.004,.018),(.0500,.066,.034)); g.sph(pt,d,(0,.018,.021),(.0485,.058,.033)); 
        g.box(pi_,gr,(0,.024,-.071),(.108,.205,.030),bev=.010); g.box(pt,gr,(0,.030,-.016),(.108,.095,.030),bev=.012); 
        for i in range(6): g.box(pi_,o,(0,-.062+i*.034,-.0865),(.106,.017,.012),bev=.003)
        for i in range(2): g.box(pt,o,(0,.020+i*.032,-.0315),(.100,.017,.012),bev=.003)
        for i in range(3): g.tira(pi_,o,[(.056*np.sin(R(-95)+R(190)*u),.030+.022*i-.0*u,.030-.017*i-.050*(2*u-1)**4+.004) for u in np.linspace(0,1,17)],.014,.0045,[(np.sin(R(-95)+R(190)*u),0,np.cos(R(-95)+R(190)*u)) for u in np.linspace(0,1,17)]); g.box(pi_,mt,(0,.030+.022*i,.0385-.017*i),(.020,.0166,.006),bev=.0015)
    if v: maleza(g)
    return g
def maleza(g):
    """el traje viejo: musgo, setas luminosas y raices que lo abrazan"""
    mus=mat('musgo',(.030,.060,.028),.95,suc=(30,.45,.8,(.055,.085,.030)),bump=(120,.004)); hon=emi('hongo',(.10,.80,.72),2.6); hon2=emi('hongo2',(.45,.25,1.0),2.2); rz=mat('raiz',(.050,.050,.062),.7,bump=(40,.004),suc=(20,.5,.5,(.02,.09,.09))); rnd=random.Random(11); g.musgo=[]
    def mata(p,c,n,rad,tam,ancl=None):
        for _ in range(n):
            a=rnd.random()*6.28; r=rad*rnd.random()**.6; q=(c[0]+r*C(a),c[1]+(rnd.random()-.4)*.012,c[2]+r*S(a)*.6); s_=tam*(.5+rnd.random()); o=g.sph(p,mus,q,(s_,s_*.55,s_*.75),(rnd.random(),rnd.random(),rnd.random()),seg=14); (g.musgo.append((o,s_)) if ancl else None)
    mata('pecho',(0,.166,.176),46,.062,.0135,True); mata('pecho',(-.12,.09,.19),16,.05,.014); mata('pecho',(.13,.05,.20),20,.055,.016); mata('cabeza',(.04,.02,.325),18,.06,.015); mata('cabeza',(-.10,.02,.28),10,.04,.013); mata('rodillaL',(0,.085,.0),12,.04,.013); mata('caderaR',(.05,.07,-.10),14,.05,.014); mata('pelvis',(.05,.13,.05),12,.05,.014)
    def setas(p,L):
        for (x,y,z),h,m in L: g.cyl(p,m,(x,y,z+h/2),h*.09,h,seg=10,bev=.0005); o=g.sph(p,m,(x,y,z+h),(h*.42,h*.42,h*.22),seg=20)
    for p,c,n in(('pecho',(-.13,.07,.215),7),('pecho',(.14,.03,.215),8),('cabeza',(.06,.0,.330),5),('caderaR',(.03,.082,-.06),0),('pelvis',(.08,.12,.10),4)): setas(p,[((c[0]+rnd.uniform(-.045,.045),c[1]+rnd.uniform(-.04,.04),c[2]-abs(rnd.uniform(-.02,.02))),rnd.uniform(.018,.048),hon if rnd.random()<.7 else hon2) for _ in range(n)])
    for pts,r in(([(-.30,.10,-.25),(-.20,.17,-.08),(-.08,.205,.02),(.06,.215,-.06),(.20,.15,-.13),(.32,.05,-.28)],.011),([(.33,-.05,.10),(.24,.06,.20),(.13,.165,.09),(.05,.215,-.09),(-.10,.18,-.20)],.008),([(-.25,-.10,.30),(-.18,.05,.26),(-.115,.150,.10),(-.13,.150,-.08),(-.22,.06,-.22)],.0065)): g.tubo('pecho',rz,pts,r)
    # roca con musgo y raices donde se apoya
    P,F=g.rejilla(lambda U,V:(lambda x,y,z,k:(.66*x*k,-.72+.44*y*k,.40+.60*z*k))(np.sin(U*2*pi)*np.cos((V-.5)*pi),np.cos(U*2*pi)*np.cos((V-.5)*pi),np.sin((V-.5)*pi),.80+.46*vn(np.sin(U*2*pi)*np.cos((V-.5)*pi)*1.7+9,np.cos(U*2*pi)*np.cos((V-.5)*pi)*1.7+9,np.sin((V-.5)*pi)*1.7+9)+.14*vn(np.sin(U*2*pi)*np.cos((V-.5)*pi)*6+9,np.cos(U*2*pi)*np.cos((V-.5)*pi)*6+9,np.sin((V-.5)*pi)*6+9)),160,90,True); roc=mat('roca',(.055,.060,.072),.80,suc=(5,.46,.9,(.030,.060,.028)),bump=(26,.012),fino=(160,.0015)); g.malla(P,F,roc,'root')
    for pts,r in(([(-.95,-.55,-.05),(-.70,-.45,.35),(-.45,-.50,.78),(-.10,-.58,.98),(.30,-.62,.92),(.62,-.60,.45),(.85,-.70,-.05)],.045),([(-.80,-.20,-.05),(-.62,-.30,.22),(-.50,-.36,.50),(-.52,-.55,.85),(-.40,-.90,1.05)],.030),([(.95,-.25,-.05),(.70,-.33,.20),(.52,-.36,.55),(.42,-.55,.88)],.034),([(-1.1,.25,-.04),(-.75,.05,.05),(-.45,-.15,.06),(-.30,-.30,.18)],.026),([(1.05,.35,-.04),(.70,.10,.06),(.42,-.12,.07),(.30,-.30,.22)],.024)): g.tubo('root',rz,pts,r)
    for _ in range(26):
        a=rnd.uniform(-1.3,1.3); z=rnd.uniform(.15,.98); x=.60*S(a)*math.sqrt(max(1-((z-.40)/.66)**2,.05)); y=-.70+.42*C(a)*math.sqrt(max(1-((z-.40)/.66)**2,.05)); 
        if abs(x)<.30 and z<.85: continue
        h=rnd.uniform(.025,.075); m=hon if rnd.random()<.65 else hon2; g.cyl('root',m,(x,y,z+h/2),h*.08,h,seg=10,bev=.0005); g.sph('root',m,(x,y,z+h),(h*.45,h*.45,h*.22),seg=20)
    mata('root',(0,-.40,.86),70,.55,.030); mata('root',(0,-.35,.30),60,.62,.026)
# ---------------------------------------------------------------- PIX v2
def pix():
    g=Rig2(RG.PIX); w=mat('pw',(.62,.60,.565),.34,coat=.22,suc=(14,.48,.60,(.30,.18,.10)),uso=((.24,.23,.22),1.),fino=(140,.0003),ray=1.); k=mat('pk',(.020,.021,.025),.30,coat=.6,uso=((.12,.12,.12),.5)); m=mat('pm',(.42,.41,.39),.24,1,uso=((.65,.63,.6),.6)); n=mat('pn',(.80,.185,.025),.40,coat=.2,suc=(14,.55,.5,(.30,.18,.10)),uso=((.55,.47,.40),.8)); gr=mat('pg',(.075,.080,.090),.55,suc=(14,.6,.4,(.2,.13,.08)),uso=((.2,.2,.2),.7)); bl=mat('pb',(.78,.77,.74),.5); tx=mat('ptx',(.03,.03,.034),.6)
    g.ojoM=emi('pojo',(.20,.72,1.0),7); g.iriM=emi('piri',(.55,.90,1.0),11); th=emi('pth',(.25,.62,1.0),7); am=emi('pam',(1,.32,.05),9); B='pcuerpo'
    def cas(U,V): # carcasa con lineas de panel
        a=(U)*2*pi; e=(V-.5)*pi*.999; x,y,z=np.sin(a)*np.cos(e),np.cos(a)*np.cos(e),np.sin(e); gl=np.exp(-(z/.013)**2)*1.5; 
        for q in(35,145,215,325): gl=gl+np.exp(-(((np.degrees(a)-q+180)%360-180)/.95)**2)*(np.abs(z)>.05)*(np.abs(z)<.80)
        gl=gl+np.exp(-((z-.80)/.012)**2)+np.exp(-((z+.80)/.012)**2)+np.exp(-((z-.42)/.011)**2)*(np.abs(np.degrees(a)-180)<35); r=1-.024*np.minimum(gl,1.2); return .150*x*r,.150*y*r,.139*z*r
    P,F=g.rejilla(cas,300,180,True); c=P[F].mean(1); hu=(c[:,1]>0)&((c[:,0]/.100)**2+((c[:,2]-.012)/.086)**2<1); F=F[~hu]; c=c[~hu]; mi=np.where(np.abs(c[:,2])>.1112,2,np.where((c[:,1]<-.06)&(c[:,2]>.0)&(c[:,2]<.058)&(np.abs(c[:,0])<.085),1,0)); g.malla(P,F,[w,gr,n],B,mi)
    g.tor(B,k,(0,0,0),.1485,.0048)
    # cara: cuenco negro, aro metalico dentado, cristal
    P,F=g.rejilla(lambda U,V:(.100*V*np.cos(U*2*pi),.100-.030*(1-V**2)+.0*U,.012+.086*V*np.sin(U*2*pi)),90,24,True); g.malla(P,F,k,B); ar=[]
    for i in range(120): a=2*pi*i/120; x,z=.1000*C(a),.012+.0860*S(a); ar.append((x,.150*math.sqrt(max(1-(x/.150)**2-(z/.139)**2,.01))+.001,z))
    g.tubo(B,m,ar,.0068,True,False); g.tubo(B,k,[(x*.93,y-.004,.012+(z-.012)*.93) for x,y,z in ar],.0045,True,False)
    for i in range(0,120,10): x,y,z=ar[i]; q=Vector((x/.150**2,y/.150**2,z/.139**2)); g.tornillos(B,k,(x,y+.004,z),0,1,(q.x*.4,1,q.z*.4),.0026,.007)
    P,F=g.rejilla(lambda U,V:(.0930*V*np.cos(U*2*pi),.1050+.052*np.sqrt(np.maximum(1-V**2,0)),.012+.0800*V*np.sin(U*2*pi)),80,26,True); g.malla(P,F,vidrio('pvid',(.96,.98,1),.01,.8),B)
    # ojo: anillo de 28 LED, iris con laminas, pupila
    E='pojo'; g.cyl(E,k,(0,.006,0),.050,.020,(R(90),0,0),bev=.004); g.tor(E,m,(0,.016,0),.0475,.0030,rot=(R(90),0,0)); g.tor(E,gr,(0,.016,0),.0300,.0024,rot=(R(90),0,0))
    for i in range(28): a=2*pi*i/28; g.box(E,g.ojoM,(.0390*C(a),.0175,.0390*S(a)),(.0100,.0040,.0050),rot=(0,-a,0),bev=.001)
    I='iris'; g.cyl(I,k,(0,-.014,0),.0285,.006,(R(90),0,0),bev=.001); g.tor(I,g.iriM,(0,-.0095,0),.0150,.0030,rot=(R(90),0,0)); g.sph(I,g.iriM,(0,-.0095,0),(.0062,.0030,.0062),seg=24)
    for i in range(9): a=2*pi*i/9; g.box(I,gr,(.0220*C(a),-.0095,.0220*S(a)),(.0090,.0016,.0120),rot=(0,-a+R(28),0),bev=.0005)
    for x,z in((.060,.052),(-.062,-.026)): g.sph(B,g.iriM,(x,.093,.012+z*.8),(.0040,.0030,.0040),seg=12)
    # parpados mecanicos
    for nme,sg in(('psup',1),('pinf',-1)):
        P,F=g.rejilla(lambda U,V:(.0970*np.cos(R(180)*U),.0700*np.sin(R(180)*U)*np.cos(R(8)+R(80)*V)+.012,sg*.0860*np.sin(R(180)*U)**.6*np.sin(R(8)+R(80)*V)),60,20); 
        o=g.malla(P,F,w,nme); so=o.modifiers.new('s','SOLIDIFY'); so.thickness=.004; g.tubo(nme,k,[tuple(q) for q in P[:60]],.0028,smooth=False)
    # aletas articuladas con tiras de luz
    for s,x in(('L',-1),('R',1)):
        A,A2='aleta'+s,'aletb'+s; g.cyl(A,m,(x*-.004,0,0),.026,.030,(0,R(90),0),bev=.004); g.tornillos(A,k,(x*.0125,0,0),.017,6,(1,0,0),.0026); g.box(A,gr,(x*.020,-.016,.044),(.014,.034,.100),rot=(R(20),x*R(12),0),bev=.005); g.cyl(A2,m,(0,0,0),.012,.024,(0,R(90),0),bev=.002)
        for (y,z,a_,wd,ln,mt_) in((-.018,.042,24,.052,.100,w),(-.046,.030,40,.030,.080,gr),(.006,.034,12,.026,.074,n)): g.box(A2,mt_,(x*.004,y,z),(.0075,wd,ln),rot=(R(a_),x*R(6),0),bev=.0035)
        g.box(A2,th,(x*.0090,-.012,.040),(.0020,.005,.070),rot=(R(24),x*R(6),0),bev=.0005); g.texto(A2,tx,'7',(x*.0092,-.026,.066),(R(90),0,R(90)*x),.024,.0002)
        # impulsores
        q='prop'+s; ro=(0,x*R(-20),0); g.cyl(q,k,(0,0,0),.034,.046,ro,bev=.008); g.tor(q,m,(x*.006,0,-.018),.0330,.0045,rot=ro); g.tor(q,m,(x*-.004,0,.012),.0345,.0030,rot=ro); g.cyl(q,th,(x*.0078,0,-.0245),.0240,.004,ro); g.cyl(q,k,(x*.0085,0,-.0265),.0100,.006,ro)
        for i in range(8): a=2*pi*i/8; g.box(q,gr,(.0360*C(a),.0360*S(a),0),(.008,.003,.030),rot=(0,0,a),bev=.001)
        # bracitos plegados
        b='brazo'+s; g.cyl(b,m,(0,0,0),.0095,.022,(0,R(90),0),bev=.002); g.box(b,gr,(0,.028,-.010),(.0095,.056,.012),rot=(R(-20),0,0),bev=.003); c_='pinza'+s; g.cyl(c_,m,(0,0,0),.0075,.016,(0,R(90),0),bev=.002); g.box(c_,w,(0,.014,-.004),(.010,.026,.010),bev=.003)
        for z in(-1,1): g.box(c_,k,(0,.032,-.004+z*.006),(.006,.022,.0035),rot=(R(z*-12),0,0),bev=.001)
    # trasera: radiador, tobera, rotulos
    g.cyl(B,k,(0,-.140,-.010),.046,.030,(R(90),0,0),bev=.006); g.tor(B,m,(0,-.153,-.010),.0400,.0042,rot=(R(90),0,0)); g.cyl(B,am,(0,-.152,-.010),.0085,.012,(R(90),0,0),bev=.002)
    for i in range(10): a=2*pi*i/10; g.box(B,gr,(.0250*C(a),-.155,-.010+.0250*S(a)),(.022,.006,.0035),rot=(0,-a,0),bev=.001)
    for i in range(5): g.box(B,k,(0,-.1395+.005*i*0-.0,.070+i*.0),(.0,.0,.0)) if False else None
    g.texto(B,n,'PIX',(-.030,-.1500,.040),(R(80),0,R(-11)),.026,.0003); g.texto(B,bl,'7',(.034,-.1500,.040),(R(80),0,R(12)),.026,.0003)
    g.box(B,gr,(0,-.012,.139),(.070,.090,.012),bev=.005); g.box(B,n,(0,.004,.1455),(.050,.040,.005),bev=.002); g.tornillos(B,m,(0,-.012,.1455),.040,6,(0,0,1),.0028)
    T='antena'; g.cyl(T,k,(0,0,.010),.0075,.024,bev=.002); g.cyl(T,k,(0,0,.060),.0024,.090); g.cyl(T,m,(0,0,.066),.0042,.012,bev=.001); g.sph(T,am,(0,0,.108),(.0062,.0062,.0062),seg=16)
    return g
# ---------------------------------------------------------------- escena en cache: piezas fusionadas por articulacion
CACHE=os.environ.get('ECO_CACHE','/tmp/eco_cache')+'/personajes2.blend'
def fusiona(g,sueltos=()):
    bpy.ops.object.select_all(action='DESELECT'); suel={o.name for o in sueltos}; L=[]
    for n,e in g.j.items():
        for o in e.children:
            if o.type in('MESH','CURVE','FONT') and o.name not in suel and not(o.type=='MESH' and o.data.shape_keys): L.append(o)
    for o in L: o.select_set(True)
    bpy.context.view_layer.objects.active=L[0]; bpy.ops.object.convert(target='MESH'); por={}
    for n,e in g.j.items():
        q=[o for o in e.children if o.type=='MESH' and o.name not in suel and not o.data.shape_keys]
        if not q: continue
        b=bpy.data.objects.new('p_'+n,bpy.data.meshes.new('p_'+n)); g.sc.collection.objects.link(b); b.parent=e; bpy.ops.object.select_all(action='DESELECT')
        for o in q: o.select_set(True)
        b.select_set(True); bpy.context.view_layer.objects.active=b; bpy.context.view_layer.update(); bpy.ops.object.join(); por[n]=b
def construye():
    limpiar(); G=dict(noa=noa(),viejo=noa(True),pix=pix()); meta={}
    for n,g in G.items():
        mus=[o for o,_ in getattr(g,'musgo',[])]; fusiona(g,mus+getattr(g,'pelos',[])); m=dict(j={k:o.name for k,o in g.j.items()},musgo=[o.name for o in mus]); 
        obs=[c.name for e in g.j.values() for c in e.children if c.type!='EMPTY']+[o.name for o in g.sc.objects if o.type=='MESH' and any(q.type=='ARMATURE' and q.object==getattr(g,'arm',None) for q in o.modifiers)]; m['obs']=obs; m['arm']=g.arm.name if hasattr(g,'arm') else ''
        if n!='pix': m.update(caras=[c.name for c in g.caras],caraluz=g.caraluz.name,caraluz2=g.caraluz2.name,lampM=g.lampM.name,M={k:v.name for k,v in g.M.items()})
        else: m.update(ojoM=g.ojoM.name,iriM=g.iriM.name)
        meta[n]=m
    t=bpy.data.texts.new('meta'); t.write(json.dumps(meta)); os.makedirs(os.path.dirname(CACHE),exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=CACHE,compress=False); print('CACHE',len(bpy.data.objects),'objetos')
def mallas(sal): # malla simplificada de cada personaje para proyectar sus sombras
    bpy.ops.wm.open_mainfile(filepath=CACHE); meta=json.loads(bpy.data.texts['meta'].as_string()); O=bpy.data.objects; Z={}
    for k,m in meta.items():
        J=RG.PIX if k=='pix' else RG.AST; ns=list(J); inv={v:q for q,v in m['j'].items()}; w0={}
        for n,(pa,l) in J.items(): w0[n]=(w0[pa] if pa else np.zeros(3))+np.asarray(l,float)
        VV,TT,JJ,WW,b=[],[],[],[],0
        for on in m['obs']:
            if on not in O or on in m['musgo'] or O[on].type!='MESH': continue
            o=O[on]; me=o.data; sk=any(q.type=='ARMATURE' for q in o.modifiers)
            if not sk and not on.startswith('p_'): continue   # rostro, pelo, ojos: van dentro del casco
            me.calc_loop_triangles(); n=len(me.vertices); v=np.empty(n*3,np.float32); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); M=np.array(o.matrix_local if not sk else o.matrix_world); v=v@M[:3,:3].T+M[:3,3]; t=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',t); t=t.reshape(-1,3)
            _,ix,iv=np.unique(np.round(v/.0045).astype(np.int64),axis=0,return_index=True,return_inverse=True); iv=iv.reshape(-1); t=iv[t]; t=t[(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,0]!=t[:,2])]; t=np.unique(t,axis=0); q=len(ix); j=np.zeros((q,3),np.int32); w=np.zeros((q,3),np.float32); vv=np.zeros((q,3,3),np.float32)
            if sk:
                g=[ns.index(x.name) for x in o.vertex_groups]
                for a,i0 in enumerate(ix):
                    e=sorted(((x.weight,g[x.group]) for x in me.vertices[int(i0)].groups),reverse=True)[:3]; s=sum(x[0] for x in e) or 1
                    for c,(p,h) in enumerate(e): j[a,c]=h; w[a,c]=p/s; vv[a,c]=v[i0]-w0[ns[h]]
            else: j[:,0]=ns.index(inv[o.parent.name]); w[:,0]=1; vv[:,0]=v[ix]
            VV.append(vv); TT.append(t+b); JJ.append(j); WW.append(w); b+=q
        for a,d in(('v',np.concatenate(VV)),('t',np.concatenate(TT).astype(np.int32)),('j',np.concatenate(JJ)),('w',np.concatenate(WW)),('n',np.array(ns))): Z[f'{k}_{a}']=d
        print('SOMBRA',k,b,'vertices',len(Z[k+'_t']),'triangulos',flush=True)
    np.savez(sal,**Z)
class Ref: pass
def abre_cache(quiero):
    if not os.path.exists(CACHE): construye()
    bpy.ops.wm.open_mainfile(filepath=CACHE); meta=json.loads(bpy.data.texts['meta'].as_string()); G={}; O=bpy.data.objects
    for n,m in meta.items():
        if n not in quiero:
            for q in m['obs']+list(m['j'].values())+([m['arm']] if m['arm'] else []):
                if q in O: O.remove(O[q],do_unlink=True)
            continue
        g=Ref(); g.J=RG.PIX if n=='pix' else RG.AST; g.j={k:O[v] for k,v in m['j'].items()}; g.obs=[O[q] for q in m['obs'] if q in O]; g.musgo=[(O[q],0) for q in m['musgo'] if q in O]
        if n!='pix': g.exp=[k for c in m['caras'] for k in O[c].data.shape_keys.key_blocks[1:]]; g.caraluz=bpy.data.lights[m['caraluz']]; g.caraluz2=bpy.data.lights[m['caraluz2']]; g.lampM=bpy.data.materials[m['lampM']]; g.M={a:bpy.data.materials[b] for a,b in m['M'].items() if b in bpy.data.materials}
        else: g.ojoM=bpy.data.materials[m['ojoM']]; g.iriM=bpy.data.materials[m['iriM']]
        G[n]=g
    return bpy.context.scene,G
# ---------------------------------------------------------------- claves y render
def aplica(g,P,extra,fr):
    for n,o in g.j.items():
        d=P.get(n,{}); o.rotation_euler=[R(a) for a in d.get('r',(0,0,0))]; o.location=d.get('l',g.J[n][1]); o.scale=d.get('s',(1,1,1))
        for c in('rotation_euler','location','scale'): o.keyframe_insert(c,frame=fr)
    if hasattr(g,'exp'):
        for s in g.exp: s.value=float(extra.get(s.name,0)); s.keyframe_insert('value',frame=fr)
def main(jf):
    J=json.load(open(jf)); sc,G=abre_cache([n for n,d in(('noa',True),('viejo',False),('pix',True)) if J.get(n,d)]); bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    r=sc.render; r.engine='CYCLES'; c=sc.cycles; c.device='CPU'; c.samples=J.get('spp',12); c.use_adaptive_sampling=True; c.adaptive_threshold=.05; c.use_denoising=True; c.denoising_prefilter='FAST'; c.max_bounces=4; c.diffuse_bounces=1; c.glossy_bounces=3; c.transmission_bounces=1; c.transparent_max_bounces=8; c.sample_clamp_indirect=5; c.use_light_tree=True; r.threads_mode='FIXED'; r.threads=J.get('hilos',1); r.film_transparent=True; r.use_persistent_data=True; r.use_motion_blur=False
    vl=sc.view_layers[0]; vl.use_pass_vector=True; vl.use_pass_z=True; im=r.image_settings
    try: im.media_type='MULTI_LAYER_IMAGE'
    except Exception: pass
    im.file_format='OPEN_EXR_MULTILAYER'; im.color_depth='16'; im.exr_codec='ZIP'
    try: sc.view_settings.view_transform='Raw'
    except Exception: pass
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']; e=nt.nodes.new('ShaderNodeTexEnvironment'); nt.links.new(e.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=J.get('mundoE',1); w.cycles.sampling_method='MANUAL'; w.cycles.sample_map_resolution=256
    def carga(f): v=e.image; e.image=bpy.data.images.load(f); e.image.colorspace_settings.is_data=True; (bpy.data.images.remove(v) if v else None)
    if J.get('hdri'): carga(J['hdri'])
    s=bpy.data.lights.new('sol','SUN'); so=bpy.data.objects.new('sol',s); sc.collection.objects.link(so); s.angle=R(2); so.rotation_euler=Vector(J['sun']).to_track_quat('Z','Y').to_euler(); s.color=J.get('sunCol',(1,1,1)); AL=[]
    for i in range(3): a=bpy.data.lights.new(f'a{i}','AREA'); a.shape='DISK'; o=bpy.data.objects.new(f'a{i}',a); sc.collection.objects.link(o); o.visible_glossy=False; AL.append((a,o))
    cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; cam.sensor_fit='HORIZONTAL'; cam.clip_start=.02; co.rotation_mode='QUATERNION'
    W,H=J['res']; r.resolution_x=W; r.resolution_y=H; r.resolution_percentage=100; r.use_border=True; r.use_crop_to_border=False; qp=None
    for i,f in enumerate(J['frames']):
        fr=i+1
        for n,g in G.items(): aplica(g,f.get(n,{}),f.get('exp_'+n,{}),fr)
        fw,up=Vector(f['fwd']),Vector(f['up']); q=Matrix((fw.cross(up),up,-fw)).transposed().to_quaternion(); 
        if qp and qp.dot(q)<0: q.negate()
        qp=q; co.location=f['cam']; co.rotation_quaternion=q; cam.angle=2*math.atan(f['tanx']); co.keyframe_insert('location',frame=fr); co.keyframe_insert('rotation_quaternion',frame=fr); cam.keyframe_insert('lens',frame=fr)
    for i,f in enumerate(J['frames']):
        if f.get('fantasma') or os.path.exists(f['out']): continue
        b=f.get('crop',(0,0,1,1))
        if (b[2]-b[0])*W<6 or (b[3]-b[1])*H<6: continue
        sc.frame_set(i+1); r.border_min_x,r.border_min_y,r.border_max_x,r.border_max_y=b
        if 'hdri' in f: carga(f['hdri'])
        s.energy=f.get('sunE',J.get('sunE',1)); cam.dof.use_dof='dof' in f
        if 'dof' in f: cam.dof.focus_distance,cam.dof.aperture_fstop=f['dof']
        for (a,o),d in zip(AL,list(f.get('luces',[]))+[None]*3):
            a.energy=d['e'] if d else 0; o.hide_render=not d
            if d: a.color=d['c']; a.size=d['s']; o.location=d['p']; o.rotation_euler=(Vector(d['p'])-Vector(d['t'])).to_track_quat('Z','Y').to_euler()
        for n in('noa','viejo'):
            if n in G: q=f.get('cl_'+n,(1.0 if n=='noa' else 0)); G[n].caraluz.energy=.62*q*f.get('alta_'+n,1.); G[n].caraluz2.energy=.16*q*f.get('baja_'+n,1.); G[n].lampM.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=5*q
            if n=='viejo' and n in G:
                G[n].M['lamp'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=9*f.get('cl_viejo',0); G[n].M['bal'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=16*f.get('baliza',1)
                for k,(o,sz) in enumerate(G[n].musgo): q=1-min(max(f.get('limpio',0)*1.35-(k*.618%1)*.35,0),1); o.scale=(q,)*3; o.hide_render=q<.03
        if 'pix' in G:
            oj=f.get('ojo',(.20,.72,1.0,7)); 
            for m,kk in((G['pix'].ojoM,1),(G['pix'].iriM,1.7)): z=m.node_tree.nodes['Principled BSDF'].inputs; z['Emission Color'].default_value=(*oj[:3],1); z['Emission Strength'].default_value=oj[3]*kk
        for n,g in G.items():
            h=n in f.get('oculta',[]); mus={o.name for o,_ in g.musgo}
            for o in g.obs:
                if o.name not in mus: o.hide_render=h
        r.filepath=f['out']; bpy.ops.render.render(write_still=True)
if __name__=='__main__': construye() if sys.argv[-1]=='construye' else mallas(os.path.dirname(CACHE)+'/sombra.npz') if sys.argv[-1]=='mallas' else main(sys.argv[-1])
