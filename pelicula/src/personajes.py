"""ECO — astronauta (NOA) y robot (PIX) modelados, riggeados y renderizados con Blender/Cycles.
uso: python personajes.py TRABAJO.json   (lista de fotogramas con camara, poses y luces)"""
import bpy, json, sys, math, os, random
from mathutils import Vector, Matrix, Euler
R=math.radians
def limpiar():
    bpy.ops.wm.read_factory_settings(use_empty=True); return bpy.context.scene
def mat(name,col,rough=.5,metal=0,emis=None,es=0,bump=None,coat=0,dirt=None,spec=.5):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; L=nt.links
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.08; b.inputs['Specular IOR Level'].default_value=spec
    if emis: b.inputs['Emission Color'].default_value=(*emis,1); b.inputs['Emission Strength'].default_value=es
    tc=nt.nodes.new('ShaderNodeTexCoord')
    if bump:   # (escala, fuerza, distancia)
        n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=bump[0]; n.inputs['Detail'].default_value=5; L.new(tc.outputs['Object'],n.inputs['Vector'])
        bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump[1]; bp.inputs['Distance'].default_value=bump[2]; L.new(n.outputs['Fac'],bp.inputs['Height']); L.new(bp.outputs['Normal'],b.inputs['Normal'])
    if dirt:   # polvo de arena: ruido + zonas bajas
        n2=nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=dirt[0]; n2.inputs['Detail'].default_value=7; n2.inputs['Roughness'].default_value=.65; L.new(tc.outputs['Object'],n2.inputs['Vector'])
        cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position=dirt[1]; cr.color_ramp.elements[1].position=dirt[1]+.22; L.new(n2.outputs['Fac'],cr.inputs['Fac'])
        mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs[6].default_value=(*col,1); mx.inputs[7].default_value=(.36,.20,.11,1)
        mu=nt.nodes.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=dirt[2]; L.new(cr.outputs['Color'],mu.inputs[0]); L.new(mu.outputs[0],mx.inputs[0]); L.new(mx.outputs[2],b.inputs['Base Color'])
        ma=nt.nodes.new('ShaderNodeMapRange'); ma.inputs['To Min'].default_value=rough; ma.inputs['To Max'].default_value=min(rough+.35,.95); L.new(mu.outputs[0],ma.inputs['Value']); L.new(ma.outputs[0],b.inputs['Roughness'])
    return m
class Rig:
    def __init__(s): s.sc=bpy.context.scene; s.j={}
    def joint(s,n,loc,parent=None):
        e=bpy.data.objects.new(n,None); s.sc.collection.objects.link(e); e.location=loc; e.rotation_mode='XYZ'
        if parent: e.parent=s.j[parent]
        s.j[n]=e; return e
    def _fin(s,o,parent,m,loc,rot,sub,smooth=True,bevel=0):
        o.location=loc; o.rotation_euler=rot; o.parent=s.j[parent]; o.data.materials.append(m)
        if bevel: b=o.modifiers.new('b','BEVEL'); b.width=bevel; b.segments=3; b.limit_method='ANGLE'
        if sub: q=o.modifiers.new('s','SUBSURF'); q.levels=0; q.render_levels=sub
        if smooth:
            for p in o.data.polygons: p.use_smooth=True
        return o
    def sph(s,p,m,loc,sc,rot=(0,0,0),seg=48):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=seg//2,radius=1); o=bpy.context.object; o.scale=sc; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); return s._fin(o,p,m,loc,rot,0)
    def box(s,p,m,loc,sc,rot=(0,0,0),bev=.02,sub=0):
        bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object; o.scale=sc; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); return s._fin(o,p,m,loc,rot,sub,True,bev)
    def cyl(s,p,m,loc,r,h,rot=(0,0,0),bev=.006,seg=48):
        bpy.ops.mesh.primitive_cylinder_add(vertices=seg,radius=r,depth=h); o=bpy.context.object; return s._fin(o,p,m,loc,rot,0,True,bev)
    def tor(s,p,m,loc,r,t,rot=(0,0,0),sc=(1,1,1)):
        bpy.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=t,major_segments=64,minor_segments=16); o=bpy.context.object; o.scale=sc; return s._fin(o,p,m,loc,rot,0)
    def perfil(s,p,m,prof,loc=(0,0,0),rot=(0,0,0),sx=1,sy=1,folds=0,seed=0,seg=48,fine=6):
        """Solido de revolucion con pliegues de tela: prof=[(z,r)...]"""
        rnd=random.Random(seed); me=bpy.data.meshes.new('p'); V=[];F=[]; N=[]
        for a,b in zip(prof[:-1],prof[1:]):
            for k in range(fine): t=k/fine; t2=t*t*(3-2*t); N.append((a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t2))
        N.append(prof[-1]); z0,z1=N[0][0],N[-1][0]; ph=[rnd.random()*6.28 for _ in range(8)]
        for z,r in N:
            u=(z-z0)/(z1-z0); w=math.sin(math.pi*u)
            for k in range(seg):
                a=2*math.pi*k/seg; f=1
                if folds: j=.30+.70*abs(2*u-1)**1.5; f+=folds*w**.5*(math.sin(u*15+2.6*math.sin(a+ph[0])+ph[1])*.42*j+math.sin(u*27+3.4*math.sin(a*2+ph[2])+2*math.sin(a+ph[5])+ph[3])*.38*j+math.sin(a*2+u*7+ph[4])*.40+math.sin(a*4-u*11+ph[6])*.16)
                V.append((r*f*sx*math.cos(a),r*f*sy*math.sin(a),z))
        for i in range(len(N)-1):
            for k in range(seg): F.append((i*seg+k,i*seg+(k+1)%seg,(i+1)*seg+(k+1)%seg,(i+1)*seg+k))
        F.append(tuple(reversed(range(seg)))); F.append(tuple((len(N)-1)*seg+k for k in range(seg)))
        me.from_pydata(V,[],F); o=bpy.data.objects.new('p',me); s.sc.collection.objects.link(o); return s._fin(o,p,m,loc,rot,0)

def _marco(g,parent,m,c1,r1,c2,r2,grosor,y0=0,n=96):
    """tubo sobre la curva donde el elipsoide 2 (visor) asoma del elipsoide 1 (casco)"""
    P=[]
    for k in range(n):
        a=2*math.pi*k/n; lo,hi=0,math.pi/2
        def pt(t): return (c2[0]+r2[0]*math.sin(t)*math.cos(a),c2[1]+r2[1]*math.cos(t),c2[2]+r2[2]*math.sin(t)*math.sin(a))
        def dentro(t): p=pt(t); return sum(((p[i]-c1[i])/r1[i])**2 for i in range(3))<1
        for _ in range(26):
            mid=(lo+hi)/2
            if dentro(mid): hi=mid
            else: lo=mid
        P.append(pt(lo))
    cu=bpy.data.curves.new('marco','CURVE'); cu.dimensions='3D'; cu.bevel_depth=grosor; cu.bevel_resolution=6; sp=cu.splines.new('POLY'); sp.points.add(n-1); sp.use_cyclic_u=True
    for q,p in zip(sp.points,P): q.co=(*p,1)
    o=bpy.data.objects.new('marco',cu); g.sc.collection.objects.link(o); o.parent=g.j[parent]; cu.materials.append(m); return o
def astronauta():
    """Mira hacia +Y local, 1.86 m con casco"""
    g=Rig(); tela=mat('tela',(.56,.53,.48),.86,bump=(13,.75,.020),dirt=(3.2,.47,.75)); duro=mat('duro',(.74,.70,.63),.34,bump=(60,.10,.002),coat=.25,dirt=(4.5,.52,.65)); osc=mat('osc',(.028,.028,.032),.55,bump=(90,.25,.002),dirt=(5,.60,.4))
    met=mat('metal',(.42,.40,.38),.28,1,dirt=(9,.58,.5)); nar=mat('naranja',(.80,.20,.028),.42,coat=.2,dirt=(6,.55,.6)); vis=mat('visor',(.95,.56,.20),.045,1); luz=mat('luz',(.2,.6,1),.3,emis=(.25,.68,1.0),es=7); amb=mat('ambar',(1,.4,.1),.3,emis=(1,.36,.06),es=9)
    g.joint('root',(0,0,0)); g.joint('pelvis',(0,0,.96),'root'); g.joint('torso',(0,0,.06),'pelvis'); g.joint('pecho',(0,0,.22),'torso'); g.joint('cuello',(0,.005,.32),'pecho'); g.joint('cabeza',(0,0,.03),'cuello')
    g.perfil('pelvis',tela,[(-.115,.075),(-.075,.140),(.01,.180),(.10,.172)],sx=1.05,sy=.86,folds=.03,seed=1)
    g.perfil('torso',tela,[(-.02,.170),(.08,.166),(.17,.190),(.26,.20)],sx=1.04,sy=.84,folds=.05,seed=2)
    g.tor('pelvis',osc,(0,0,.085),.176,.021,sc=(1.05,.88,1)); g.box('pelvis',met,(0,.165,.085),(.07,.03,.05),bev=.008)
    for x in(-.125,.125): g.box('pelvis',osc,(x,.135,.075),(.075,.055,.085),rot=(0,0,-x*3.2),bev=.014)
    g.box('pelvis',osc,(.195,0,-.01),(.06,.12,.15),bev=.02)
    # faldon de proteccion: placas colgadas del cinturon
    g.perfil('pelvis',osc,[(-.215,.196),(-.12,.194),(.0,.190),(.075,.184)],sx=1.10,sy=.93,folds=.02,seed=21)
    g.box('pelvis',duro,(0,-.186,-.060),(.200,.036,.235),rot=(R(-5),0,0),bev=.022); g.box('pelvis',nar,(0,-.206,-.135),(.120,.012,.018),rot=(R(-5),0,0),bev=.004)
    for x in(-1,1): g.box('pelvis',duro,(x*.158,-.118,-.066),(.105,.034,.215),rot=(R(-3),0,x*R(48)),bev=.020); g.box('pelvis',duro,(x*.205,.02,-.075),(.034,.135,.190),rot=(0,x*R(-5),0),bev=.018)
    # peto rigido
    g.perfil('pecho',duro,[(-.13,.155),(-.09,.198),(.05,.222),(.17,.212),(.25,.165),(.285,.125)],sx=1.10,sy=.82,seg=64)
    g.box('pecho',duro,(0,.158,.045),(.20,.07,.15),bev=.024); g.box('pecho',osc,(0,.193,.062),(.155,.018,.075),bev=.007); g.box('pecho',nar,(.0,.196,-.008),(.155,.012,.014),bev=.004)
    for k,x in enumerate((-.05,-.018,.014)): g.box('pecho',luz if k<2 else amb,(x,.204,.080),(.022,.006,.010),bev=.002)
    g.cyl('pecho',met,(.052,.203,.056),.018,.014,(R(90),0,0)); g.cyl('pecho',osc,(-.052,.203,.045),.010,.014,(R(90),0,0))
    g.box('pecho',nar,(-.165,.105,.145),(.075,.05,.030),rot=(R(-12),0,R(38)),bev=.008)
    # cinchas
    for x in(-.115,.115): g.box('pecho',osc,(x,.120,.165),(.042,.024,.20),rot=(R(24),0,-x*1.3),bev=.006); g.box('pecho',met,(x,.158,.13),(.052,.014,.026),rot=(R(20),0,0),bev=.004)
    # mochila de soporte vital
    g.box('pecho',duro,(0,-.255,.045),(.40,.21,.54),bev=.055); g.box('pecho',osc,(0,-.366,.06),(.27,.022,.36),bev=.012); g.box('pecho',nar,(0,-.378,.205),(.18,.010,.028),bev=.003)
    for x in(-.075,.075): g.cyl('pecho',met,(x,-.385,-.02),.040,.26,(0,0,0),bev=.018); g.tor('pecho',osc,(x,-.385,.05),.041,.006); g.tor('pecho',osc,(x,-.385,-.09),.041,.006)
    g.box('pecho',amb,(0,-.382,.125),(.10,.008,.012),bev=.002); g.cyl('pecho',osc,(.155,-.26,.41),.006,.30); g.sph('pecho',amb,(.155,-.26,.565),(.010,.010,.010),seg=16)
    for x in(-1,1):   # mangueras
        cu=bpy.data.curves.new('hose','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.0155; cu.bevel_resolution=5; sp=cu.splines.new('BEZIER'); pts=[(x*.14,-.17,.27),(x*.215,.02,.265),(x*.15,.165,.10),(x*.085,.185,.02)]; sp.bezier_points.add(3)
        for bp,c in zip(sp.bezier_points,pts): bp.co=c; bp.handle_left_type=bp.handle_right_type='AUTO'
        o=bpy.data.objects.new('hose',cu); g.sc.collection.objects.link(o); o.parent=g.j['pecho']; cu.materials.append(osc)
    # cuello y casco
    g.tor('pecho',met,(0,.005,.292),.135,.021); g.tor('pecho',osc,(0,.005,.318),.128,.016)
    H='cabeza'; g.sph(H,duro,(0,-.006,.155),(.172,.186,.182),seg=96)
    # visor: elipsoide adelantado + marco
    g.sph(H,vis,(0,.036,.150),(.146,.168,.132),seg=128)
    _marco(g,H,osc,(0,-.006,.155),(.172,.186,.182),(0,.036,.150),(.146,.168,.132),.0105); _marco(g,H,nar,(0,-.006,.155),(.1705,.1845,.1805),(0,.028,.150),(.158,.168,.144),.0050)
    for x in(-1,1):
        g.cyl(H,met,(x*.170,-.012,.145),.050,.030,(0,R(90),0),bev=.008); g.cyl(H,osc,(x*.186,-.012,.145),.034,.016,(0,R(90),0),bev=.004); g.box(H,duro,(x*.150,.055,.275),(.052,.085,.040),rot=(R(12),x*R(-24),0),bev=.012); g.box(H,luz,(x*.150,.101,.283),(.036,.006,.020),rot=(R(12),x*R(-24),0),bev=.003)
    g.box(H,nar,(0,-.035,.336),(.050,.20,.014),rot=(R(-4),0,0),bev=.006); g.cyl(H,osc,(-.176,-.05,.24),.005,.17,(R(-14),0,0))
    # brazos
    for sd,x in(('L',-1),('R',1)):
        g.joint('hombro'+sd,(x*.238,0,.175),'pecho'); g.sph('hombro'+sd,tela,(0,0,0),(.088,.092,.090)); g.sph('hombro'+sd,duro,(x*.012,0,.016),(.094,.104,.080)); g.tor('hombro'+sd,osc,(x*.012,0,-.018),.097,.008,rot=(0,x*R(8),0)); g.box('hombro'+sd,nar,(x*.108,0,.012),(.012,.075,.045),rot=(0,x*R(12),0),bev=.005)
        g.perfil('hombro'+sd,tela,[(0,.076),(-.12,.070),(-.24,.063),(-.29,.060)],folds=.085,seed=5+x); g.joint('codo'+sd,(0,0,-.285),'hombro'+sd); g.sph('codo'+sd,tela,(0,0,0),(.063,.066,.064)); g.sph('codo'+sd,duro,(0,-.030,0),(.045,.044,.056))
        g.perfil('codo'+sd,tela,[(0,.061),(-.10,.062),(-.20,.052),(-.235,.050)],folds=.075,seed=9+x); g.tor('codo'+sd,met,(0,0,-.232),.050,.012); g.box('codo'+sd,osc,(x*.018,.056,-.135),(.070,.022,.10),bev=.008); g.box('codo'+sd,luz,(x*.018,.0685,-.128),(.046,.003,.050),bev=.001)
        g.joint('mano'+sd,(0,0,-.25),'codo'+sd); g.box('mano'+sd,osc,(0,.004,-.055),(.050,.088,.095),bev=.022)
        for k in range(4): 
            y=-.032+k*.0225; g.joint(f'd{sd}{k}',(0,y,-.098),'mano'+sd); g.perfil(f'd{sd}{k}',osc,[(.01,.0125),(-.035,.0125),(-.066,.0095)],seg=16,fine=3); g.joint(f'e{sd}{k}',(0,0,-.038),f'd{sd}{k}'); g.perfil(f'e{sd}{k}',osc,[(.006,.0122),(-.03,.0105),(-.040,.005)],seg=16,fine=3)
        g.perfil('mano'+sd,osc,[(0,.016),(-.05,.0145),(-.075,.007)],loc=(0,.047,-.045),rot=(R(34),0,0),seg=16,fine=3)
        # piernas
        g.joint('cadera'+sd,(x*.102,0,-.055),'pelvis'); g.sph('cadera'+sd,tela,(0,0,.012),(.106,.120,.122)); g.perfil('cadera'+sd,tela,[(.02,.108),(-.15,.104),(-.32,.086),(-.42,.076)],folds=.075,seed=13+x); g.joint('rodilla'+sd,(0,0,-.42),'cadera'+sd); g.sph('rodilla'+sd,tela,(0,0,0),(.072,.076,.074)); g.box('rodilla'+sd,duro,(0,.062,.0),(.095,.045,.125),rot=(R(4),0,0),bev=.022)
        g.box('cadera'+sd,osc,(x*.088,0,-.17),(.030,.10,.13),bev=.012); g.tor('cadera'+sd,osc,(0,0,-.13),.108,.010)
        g.perfil('rodilla'+sd,tela,[(0,.071),(-.12,.074),(-.25,.062),(-.31,.064)],folds=.075,seed=17+x); g.perfil('rodilla'+sd,osc,[(-.27,.071),(-.33,.073),(-.40,.066)],seg=40); g.tor('rodilla'+sd,nar,(0,0,-.275),.071,.007)
        g.joint('pie'+sd,(0,0,-.40),'rodilla'+sd); g.box('pie'+sd,osc,(0,.052,-.030),(.105,.27,.085),bev=.034); g.box('pie'+sd,mat('suela'+sd,(.10,.09,.085),.8),(0,.052,-.068),(.112,.285,.030),bev=.010)
    return g

def robot():
    """PIX: dron companero, 34 cm, un ojo expresivo. Mira hacia +Y"""
    g=Rig(); w=mat('rb',(.78,.74,.67),.30,coat=.4,bump=(50,.08,.002),dirt=(9,.50,.6)); k=mat('rk',(.022,.022,.026),.32,coat=.5); m=mat('rm',(.45,.42,.38),.25,1); n=mat('rn',(.80,.20,.028),.42,dirt=(9,.55,.5)); 
    e=mat('ojo',(.1,.6,1),.3,emis=(.20,.72,1.0),es=16); e2=mat('ojo2',(1,1,1),.2,emis=(.75,.95,1),es=30); th=mat('tob',(.2,.6,1),.3,emis=(.25,.6,1.),es=10)
    g.joint('proot',(0,0,0)); g.joint('pcuerpo',(0,0,0),'proot'); B='pcuerpo'
    g.sph(B,w,(0,0,0),(.150,.150,.138),seg=96); g.tor(B,k,(0,0,0),.1505,.0075); g.sph(B,k,(0,.038,.012),(.118,.125,.100),seg=96); _marco(g,B,m,(0,0,0),(.150,.150,.138),(0,.038,.012),(.118,.125,.100),.0065)
    g.joint('pojo',(0,.158,.012),B); g.tor('pojo',e,(0,0,0),.036,.0085,rot=(R(90),0,0)); g.sph('pojo',e2,(0,-.002,0),(.017,.008,.017),seg=32)
    g.sph(B,e2,(.062,.128,.048),(.006,.004,.006),seg=12)
    for x in(-1,1):   # aletas-orejas articuladas
        g.joint('aleta'+('L' if x<0 else 'R'),(x*.142,-.01,.045),B); A='aleta'+('L' if x<0 else 'R'); g.cyl(A,m,(x*.012,0,0),.026,.034,(0,R(90),0)); g.box(A,w,(x*.036,-.045,.058),(.016,.075,.16),rot=(R(28),x*R(14),0),bev=.007); g.box(A,n,(x*.039,-.076,.112),(.018,.055,.024),rot=(R(28),x*R(14),0),bev=.005)
        g.cyl(B,k,(x*.100,-.02,-.105),.036,.05,(0,x*R(-24),0),bev=.012); g.cyl(B,th,(x*.111,-.02,-.131),.026,.006,(0,x*R(-24),0))
    g.cyl(B,k,(0,-.150,.02),.055,.03,(R(90),0,0),bev=.01); g.box(B,n,(0,-.02,.139),(.06,.10,.012),bev=.005); g.cyl(B,k,(.05,-.075,.18),.0035,.12); g.sph(B,mat('ant',(1,.3,.05),.3,emis=(1,.3,.05),es=14),(.05,-.075,.243),(.008,.008,.008),seg=16)
    return g,e,e2

def pose(g,d):
    for n,v in d.items():
        o=g.j[n]
        if 'r' in v: o.rotation_euler=[R(a) for a in v['r']]
        if 'l' in v: o.location=v['l']
        if 's' in v: o.scale=v['s']
def montar(job):
    sc=limpiar(); A=astronauta(); B,ojo,ojo2=robot(); sc.render.engine='CYCLES'; c=sc.cycles; c.device='CPU'; c.samples=job.get('spp',24); c.use_adaptive_sampling=True; c.adaptive_threshold=.05; c.use_denoising=True; c.denoising_prefilter='FAST'; c.max_bounces=3; c.diffuse_bounces=1; c.glossy_bounces=3; sc.render.threads_mode='FIXED'; sc.render.threads=job.get('hilos',1); c.transmission_bounces=0; c.sample_clamp_indirect=6
    sc.render.film_transparent=True; sc.render.use_persistent_data=True; sc.render.image_settings.file_format='OPEN_EXR'; sc.render.image_settings.color_mode='RGBA'; sc.render.image_settings.color_depth='16'; sc.render.use_motion_blur=False
    try: sc.view_settings.view_transform='Raw'
    except Exception: pass
    # mundo: panorama del propio renderizador para iluminar y reflejar
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']; im=nt.nodes.new('ShaderNodeTexEnvironment'); im.image=bpy.data.images.load(job['hdri']); im.image.colorspace_settings.is_data=True; nt.links.new(im.outputs[0],bg.inputs[0]); w.cycles.sampling_method='MANUAL'; w.cycles.sample_map_resolution=512
    s=bpy.data.lights.new('sol','SUN'); so=bpy.data.objects.new('sol',s); sc.collection.objects.link(so); s.angle=R(1.2); d=Vector(job['sun']); so.rotation_euler=d.to_track_quat('Z','Y').to_euler(); s.color=job.get('sunCol',(1,.55,.25)); s.energy=job.get('sunE',11)
    pl=bpy.data.lights.new('eco','AREA'); po=bpy.data.objects.new('eco',pl); sc.collection.objects.link(po); pl.color=(.22,.62,1.); pl.size=9; pl.energy=0; po.visible_glossy=False
    cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; cam.sensor_fit='HORIZONTAL'
    return sc,A,B,ojo,ojo2,so,s,po,pl,co,cam,im
def main(jf):
    job=json.load(open(jf)); sc,A,B,ojo,ojo2,so,s,po,pl,co,cam,im=montar(job); W,H=job['res']; sc.render.resolution_x=W; sc.render.resolution_y=H; sc.render.resolution_percentage=100; sc.render.use_border=True; sc.render.use_crop_to_border=False
    eb=ojo.node_tree.nodes['Principled BSDF']; eb2=ojo2.node_tree.nodes['Principled BSDF']
    for fr in job['frames']:
        out=fr['out']; 
        if os.path.exists(out): continue
        for g in(A,B):
            for n,o in g.j.items(): o.rotation_euler=(0,0,0)
        pose(A,fr.get('astro',{})); pose(B,fr.get('robot',{}))
        vA=fr.get('verA',True); vB=fr.get('verB',True)
        for g,v in((A,vA),(B,vB)):
            for r in g.j.values():
                for o in r.children: 
                    if o.type!='EMPTY': o.hide_render=not v
        if 'hdri' in fr:
            v=im.image; im.image=bpy.data.images.load(fr['hdri']); im.image.colorspace_settings.is_data=True; bpy.data.images.remove(v)
        co.location=fr['cam']; fw=Vector(fr['fwd']); up=Vector(fr['up']); rt=fw.cross(up); co.matrix_world=Matrix.Translation(fr['cam'])@Matrix((rt,up,-fw)).transposed().to_4x4(); cam.angle=2*math.atan(fr['tanx']); cam.clip_start=.02
        if 'dof' in fr: cam.dof.use_dof=True; cam.dof.focus_distance=fr['dof'][0]; cam.dof.aperture_fstop=fr['dof'][1]
        ec=fr.get('ojo',(.20,.72,1.0,16)); eb.inputs['Emission Color'].default_value=(*ec[:3],1); eb.inputs['Emission Strength'].default_value=ec[3]; eb2.inputs['Emission Strength'].default_value=ec[3]*1.9; eb2.inputs['Emission Color'].default_value=(.4+.6*ec[0],.4+.6*ec[1],.4+.6*ec[2],1)
        q=fr.get('eco'); pl.energy=q['e'] if q else 0
        if q: po.location=q['p']; po.rotation_euler=(Vector(q['p'])-Vector(q['t'])).to_track_quat('Z','Y').to_euler(); pl.size=q.get('s',9)
        s.energy=fr.get('sunE',job.get('sunE',11)); b=fr.get('crop',(0,0,1,1)); r=sc.render; r.border_min_x,r.border_min_y,r.border_max_x,r.border_max_y=b
        if (b[2]-b[0])*W<4 or (b[3]-b[1])*H<4: continue
        bpy.context.view_layer.update(); r.filepath=out; bpy.ops.render.render(write_still=True)
def rocas(dst):
    """6 rocas x 24 giros: sprites para la levitacion"""
    from mathutils import noise
    sc=limpiar(); os.makedirs(dst,exist_ok=True); sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=12; sc.cycles.use_denoising=True; sc.render.film_transparent=True; sc.render.resolution_x=sc.render.resolution_y=128; sc.render.image_settings.file_format='OPEN_EXR'; sc.render.image_settings.color_mode='RGBA'
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.16,.15,.17,1); m=mat('roca',(.20,.12,.075),.9,bump=(5,.9,.05)); 
    for d,c,e in(((-.9,.35,.25),(1,.53,.24),9),((-.05,.9,.45),(.2,.6,1.3),7)):
        l=bpy.data.lights.new('l','SUN'); o=bpy.data.objects.new('l',l); sc.collection.objects.link(o); o.rotation_euler=Vector(d).to_track_quat('Z','Y').to_euler(); l.color=[min(q,1) for q in c]; l.energy=e
    cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=2.7; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); co.location=(0,-6,0); co.rotation_euler=(R(90),0,0); sc.camera=co
    for k in range(6):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5,radius=1); o=bpy.context.object; o.data.materials.append(m); sx=(1,.7+.05*k,.62+.06*(k%3))
        for v in o.data.vertices:
            n=v.co.normalized(); f=1+.55*noise.noise(n*1.3+Vector((k*7,0,0)))+.22*noise.noise(n*3.3+Vector((0,k*5,0)))+.07*noise.noise(n*9)
            for a in range(9):   # facetas
                q=Vector((noise.noise((a*3.1,k,1)),noise.noise((a*2.3,k,5)),noise.noise((a*1.7,k,9)))).normalized(); f=min(f,.86/max(n.dot(q),.05)) if n.dot(q)>0 else f
            v.co=Vector((n.x*f*sx[0],n.y*f*sx[1],n.z*f*sx[2]))
        for j in range(24):
            o.rotation_euler=(2*math.pi*j/24,.5+k,2*math.pi*j/24*(1 if k%2 else -1)); sc.render.filepath=f'{dst}/r{k}_{j:02d}.exr'; bpy.ops.render.render(write_still=True)
        o.hide_render=True
if __name__=='__main__': rocas(sys.argv[2]) if sys.argv[1]=='rocas' else main(sys.argv[-1])
