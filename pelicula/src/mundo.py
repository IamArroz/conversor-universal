"""Puente Python -> renderizador ISPC. Genera el terreno de dunas y dibuja fotogramas del mundo."""
import ctypes as C, numpy as np, os, cv2
from concurrent.futures import ThreadPoolExecutor
D=os.path.dirname(os.path.abspath(__file__))
CACHE=os.environ.get('ECO_CACHE','/tmp/eco_cache'); os.makedirs(CACHE,exist_ok=True)
f=C.c_float; i=C.c_int
class P(C.Structure):
    _fields_=[('cam',f*3),('rgt',f*3),('upv',f*3),('fwd',f*3),('tanx',f),('tany',f),('sun',f*3),('sunCol',f*3),('time',f),('hmScale',f),('hmax',f),
     ('fog',f),('dust',f),('ringC',f*3),('ringRot',f),('ringVis',f),('ringA',f*2),('ringOn',f),('portal',f),('beam',f),('shock',f),('exposure',f),
     ('planetDir',f*3),('planetR',f),('smoke',f*3),('smokeOn',f),('actor',f*4),('actor2',f*4),('W',i),('H',i),('hmN',i),('mode',i),('volSteps',i),
     ('trees',f*64),('nTrees',i),('med',f*32),('nMed',i),('rip',f*128),('nRip',i),('gate',f*5),('beacon',f*4),('aurora',f),('tun',f),
     ('smU',f*6),('smV',f*6),('smS',f*6),('smC',f*6),('smH',f*2),('smK',f*2),('nSm',i),('smN',i),('aoC',f*2),('aoH',f),('aoN',i),('hue',f*256),('nHue',i),('hueB',f*4),('senda',f*4),('roca',f*512),('nRoca',i),('dev',f*4),('marte',f),('mon',C.POINTER(f)),('smD0',C.POINTER(f)),('smD1',C.POINTER(f)),('aoD',C.POINTER(f)),('met',f*12),('metR',f),('metF',f),('metOn',f),('orb',C.POINTER(f)),('tsue',C.POINTER(C.c_uint32)),('tcan',C.POINTER(C.c_uint32)),('tond',C.POINTER(C.c_uint32)),('suelo',f),('arena',f),('monl',C.POINTER(C.c_uint32)),('cie',C.POINTER(f)),('azc',f),('azr',f),('cnA',i),('cnE',i)]
lib=C.CDLL(D+'/libmundo.so'); fp=C.POINTER(f)
lib.render_rows.argtypes=[C.POINTER(P),fp,fp,fp,fp,fp,i,i]; lib.aa_rows.argtypes=[C.POINTER(P),fp,fp,fp,fp,fp,i,i]; lib.aa_rows.restype=i; lib.mapa_cielo2.argtypes=[C.POINTER(P),fp,i,i]; lib.reproyecta.argtypes=[fp,fp,fp,i,i,fp,fp,fp,fp,fp,fp,i,i,f,fp,i,i,i,i,fp]
N=4096; CELL=1.0
def pnoise(rng,n,cells,oct=4,gain=.5):
    out=np.zeros((n,n),np.float32); a=1; tot=0
    for o in range(oct):
        c=cells*2**o
        if c>n//2: break
        g=rng.random((c,c)).astype(np.float32); pad=3; g=np.pad(g,pad,mode='wrap'); s=n//c
        r=cv2.resize(g,((c+2*pad)*s,)*2,interpolation=cv2.INTER_CUBIC)[pad*s:pad*s+n,pad*s:pad*s+n]
        out+=a*r; tot+=a; a*=gain
    return out/tot
def dune(phase):
    p=phase-np.floor(phase); k=.72; s=np.clip(p/k,0,1); t=np.clip((p-k)/(1-k),0,1)
    return np.where(p<k,s**1.75,(1-t)**1.7)
def terreno():
    fn=CACHE+'/hm6.npz'
    if os.path.exists(fn): z=np.load(fn); return z['h'],z['ao']
    r=np.random.default_rng(41); y,x=np.mgrid[0:N,0:N].astype(np.float32)*CELL; L=N*CELL
    w1=(pnoise(r,N,4,2,.4)-.5)*430; w2=(pnoise(r,N,11,2,.4)-.5)*95; am=np.clip(pnoise(r,N,6,2)*2.3-.55,.10,1.2)
    h=dune((y*14+x*3)/L+(w1+w2*.5)/292.)*44*am
    am2=np.clip(pnoise(r,N,16,2)*2.4-.8,0,1); h+=dune((y*43-x*11)/L+(w1*.5+w2)/95.)*8*am2
    am3=np.clip(pnoise(r,N,40,2)*2.2-.8,0,1); h+=dune((y*170+x*31)/L+(w2+w1*.3)/24.)*1.0*am3
    h+=(pnoise(r,N,4,2)-.5)*26
    d=np.hypot(x-2048,(y-2600)*.9); k=np.clip((d-190)/360,0,1); k=k*k*(3-2*k); h=9+(h-9)*(.10+.90*k)   # cuenca del astrolabio
    # angulo de reposo: limita la pendiente a ~32 grados (caras de avalancha)
    for it in range(56):
        for sh,di in(((1,0),1),((-1,0),1),((0,1),1),((0,-1),1),((1,1),1.4142),((-1,-1),1.4142),((1,-1),1.4142),((-1,1),1.4142)):
            np.minimum(h,np.roll(h,sh,(0,1))+.62*di*CELL,out=h)
    h=cv2.GaussianBlur(np.pad(h,8,mode='wrap'),(0,0),.8)[8:-8,8:-8]
    p=np.pad(h,256,mode='wrap'); ao=np.zeros_like(h)
    for s,wt in((6,.35),(22,.35),(70,.3)):
        b=cv2.GaussianBlur(p,(0,0),s)[256:-256,256:-256]; ao+=wt*np.clip(.72+(h-b)/(s*.42),0,1)
    h=h.astype(np.float32); ao=ao.astype(np.float32); np.savez(fn,h=h,ao=ao); return h,ao
HM,AO=terreno(); _h=HM.ctypes.data_as(fp); _a=AO.ctypes.data_as(fp)
def altura(x,y):
    x=np.asarray(x,float)/CELL; y=np.asarray(y,float)/CELL; x0=np.floor(x).astype(int); y0=np.floor(y).astype(int); fx=x-x0; fy=y-y0; m=N-1
    def b(t): return np.array([(1-t)**3/6,(3*t**3-6*t**2+4)/6,(3*(1-t)**3-6*(1-t)**2+4)/6,t**3/6])
    wx,wy=b(fx),b(fy); return sum(wx[a]*wy[c]*HM[(y0+c-1)&m,(x0+a-1)&m] for a in range(4) for c in range(4))
_mon=None
def montanas():
    """alturas, pendientes y luz de las montanas de Marte (montana.py); se calculan una vez y se comparten entre procesos"""
    global _mon
    if _mon is None:
        a,l=CACHE+'/montanas2.npy',CACHE+'/montluz2.npy'
        if not(os.path.exists(a) and os.path.exists(l)): import montana; montana.hornea(a,l)
        _mon=np.load(a,mmap_mode='r'),np.load(l,mmap_mode='r')
    return _mon[0].ctypes.data_as(fp),_mon[1].ctypes.data_as(C.POINTER(C.c_uint32))
_orb=None
def relieve_orbital():
    """relieve de Marte visto desde la orbita (orbita.isph) con su piramide; se hornea una vez y se comparte entre procesos"""
    global _orb
    if _orb is None:
        fn=CACHE+'/marte_orbita2.npy'; w,h=8192,6912
        if not os.path.exists(fn):
            lib.hornea_orb.argtypes=[fp,i,i]; lib.reduce_orb.argtypes=[fp,fp,i,i,i]; tam=[(w>>l)*(h>>l) for l in range(5)]; o=np.empty(sum(tam),np.float32); pt=lambda k:C.cast(o.ctypes.data+4*k,fp)
            with ThreadPoolExecutor(4) as ex:
                list(ex.map(lambda y:lib.hornea_orb(pt(0),y,min(y+32,h)),range(0,h,32))); a=0
                for l in range(1,5): b=a+tam[l-1]; list(ex.map(lambda y:lib.reduce_orb(pt(a),pt(b),w>>l,y,min(y+64,h>>l)),range(0,h>>l,64))); a=b
            np.save(fn+f'.{os.getpid()}.npy',o); os.replace(fn+f'.{os.getpid()}.npy',fn)
        _orb=np.load(fn,mmap_mode='r')
    return _orb.ctypes.data_as(fp)
_sue=None
def suelo_horneado():
    """texturas de arena, grava y ondas de arena.py; se hornean una vez y se comparten entre procesos"""
    global _sue
    if _sue is None:
        _sue=[]
        for q in('suelo','cantos','ondas'):
            fn=f'{CACHE}/{q}2.npy'
            if not os.path.exists(fn): import arena; arena.hornea(q,fn)
            _sue.append(np.load(fn,mmap_mode='r'))
    return [q.ctypes.data_as(C.POINTER(C.c_uint32)) for q in _sue]
def nrm(v): v=np.asarray(v,float); return v/np.linalg.norm(v)
_CB={}
def cam_basis(pos,tgt,roll=0): # recuerda las ultimas camaras: se consulta por cada mota de polvo
    k=(*map(float,pos),*map(float,tgt),float(roll)); b=_CB.get(k)
    if b is None:
        if len(_CB)>99: _CB.clear()
        fw=nrm(np.subtract(tgt,pos)); r=nrm(np.cross(fw,[0,0,1])); u=np.cross(r,fw); c,s=np.cos(roll),np.sin(roll); b=_CB[k]=(fw,c*r+s*u,-s*r+c*u); [q.setflags(write=False) for q in b]
    return b
def setv(a,v): 
    for k,x in enumerate(v): a[k]=float(x)
def params(W,H,cam,**k):
    """cam: dict pos,tgt,fov(horizontal,grados),roll"""
    p=P(); fw,r,u=cam_basis(cam['pos'],cam['tgt'],cam.get('roll',0)); setv(p.cam,cam['pos']); setv(p.fwd,fw); setv(p.rgt,r); setv(p.upv,u)
    p.tanx=np.tan(np.radians(cam['fov'])/2); p.tany=p.tanx*H/W; p.W,p.H=W,H; p.hmN=N; p.hmScale=CELL; p.hmax=float(HM.max())+.5
    d=dict(sun=nrm([-.80,.56,.205]),sunCol=(5.6,2.95,1.28),time=0,fog=.00042,dust=1,ringC=(0,0,0),ringRot=0,ringVis=0,ringA=(.42,.65),ringOn=0,portal=0,beam=0,shock=-1,exposure=1,planetDir=nrm([.42,.86,.36]),planetR=.24,smoke=(0,0,0),smokeOn=0,actor=(0,0,0,0),actor2=(0,0,0,0),mode=0,volSteps=10,gate=(0,0,0,1,0),beacon=(0,0,0,0),aurora=1,tun=0)
    for a,n in(('trees','nTrees'),('med','nMed'),('rip','nRip'),('hue','nHue'),('roca','nRoca')):   # listas de tuplas de 4 (rocas: de 8)
        if a in k: L=k.pop(a)[:dict(rip=32,trees=16,med=8,hue=64,roca=64)[a]]; k[a]=[q for t in L for q in t]; k[n]=len(L)
    d.update(k)
    for a,v in d.items():
        if hasattr(getattr(p,a),'__len__'): setv(getattr(p,a),v)
        else: setattr(p,a,v)
    if p.marte>.5: p.mon,p.monl=montanas()
    if p.marte>.5 and p.mode==0: p.tsue,p.tcan,p.tond=suelo_horneado(); p.suelo=float(os.environ.get('ECO_SUELO','1')); p.arena=float(k.get('arena',1))
    if p.metOn>.5: p.orb=relieve_orbital()
    return p
def mapa_cielo(p,threads=1,paso=.10):
    """Aurora y via lactea del fotograma en un mapa (azimut x elevacion): cambian despacio y son lo mas caro del cielo"""
    fw,r,u=[np.array(a[:]) for a in(p.fwd,p.rgt,p.upv)]; q=np.array([fw+r*x*p.tanx+u*y*p.tany for x in np.linspace(-1,1,5) for y in np.linspace(-1,1,9)]); q/=np.linalg.norm(q,axis=1)[:,None]; az=np.degrees(np.arctan2(q[:,1],q[:,0])); c=np.degrees(np.arctan2(fw[1],fw[0])); da=(az-c+180)%360-180
    if q[:,2].max()>.93 or abs(da).max()>120: c,an=0.,360.
    else: a,b=da.min()-16,da.max()+16; c+=(a+b)/2; an=b-a
    p.azc,p.azr=np.radians(c),np.radians(an); p.cnA,p.cnE=int(an/paso),int(90/paso); m=np.empty((p.cnE,p.cnA,8),np.float32); o=m.ctypes.data_as(fp); ks=[(y,min(y+32,p.cnE)) for y in range(0,p.cnE,32)]; go=lambda k:lib.mapa_cielo2(C.byref(p),o,*k)
    if threads>1:
        with ThreadPoolExecutor(threads) as ex: list(ex.map(go,ks))
    else: [go(k) for k in ks]
    p.cie=o; return m
def _cam(p): return np.array([*p.cam,*p.fwd,*p.rgt,*p.upv,p.tanx,p.tany],np.float32)
NITIDO=-1.0   # nucleo cubico algo mas vivo que Catmull-Rom: compensa lo que se ablanda al promediar dos fotogramas
_F={}
def _gris(h): x=np.maximum(cv2.resize(h,(h.shape[1]//2,h.shape[0]//2),interpolation=cv2.INTER_AREA)@np.array([.3,.55,.15],np.float32),0); return (255*np.sqrt(x/(x+.12))).astype(np.uint8)
def entre(p0,a,p1,b,pm):
    """Fotograma intermedio: a=(img,prof) visto con p0 y b con p1 -> visto con la camara pm. Lo quieto se reproyecta con su profundidad; el agua y el anillo, que se mueven solos, con el movimiento medido en la imagen"""
    H,W=a[1].shape; o=np.empty((H,W,3),np.float32); d=np.empty((H,W),np.float32); q=[_cam(x) for x in(p0,p1,pm)]; F=None; cx=(0,0,0,0); es=np.zeros(4,np.float32); fw,r,u=[np.array(v[:]) for v in(pm.fwd,pm.rgt,pm.upv)]
    py=lambda v:(1-(v@u)/(max(v@fw,1e-3)*pm.tany))*.5*H; px=lambda v:((v@r)/(max(v@fw,1e-3)*pm.tanx)+1)*.5*W; caja=None
    if pm.mode==2: hz=np.array([fw[0],fw[1],0]); hz=hz/np.linalg.norm(hz); caja=(0,min(py(hz+r*s*pm.tanx*np.array([1,1,0])) for s in(-1,1))-40,W,H); es[3]=-1
    elif pm.ringVis>.5 and pm.ringOn>.01:
        c=np.array(pm.ringC[:])-np.array(pm.cam[:]); R=212.; es[:]=(*pm.ringC,R); z=c@fw
        caja=(0,0,W,H) if z<R*1.2 else (px(c)-R/z/pm.tanx*.56*W,py(c)-R/z/pm.tany*.56*H,px(c)+R/z/pm.tanx*.56*W,py(c)+R/z/pm.tany*.56*H)
    if caja is not None:
        x0,y0,x1,y1=[int(np.clip(v,0,m))//32*32 for v,m in zip(caja,(W,H,W+31,H+31))]; x1,y1=min(x1,W),min(y1,H)
        if x1-x0>=128 and y1-y0>=128:
            dis=_F.setdefault('d',cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)); g=dis.calc(_gris(a[0][y0:y1,x0:x1]),_gris(b[0][y0:y1,x0:x1]),None); F=np.ascontiguousarray(cv2.GaussianBlur(g,(0,0),2.),np.float32); cx=(x0//2,y0//2,F.shape[1],F.shape[0])
    lib.reproyecta(*[x.ctypes.data_as(fp) for x in q],W,H,*[x.ctypes.data_as(fp) for x in(a[0],a[1],b[0],b[1],o,d)],0,H,NITIDO,F.ctypes.data_as(fp) if F is not None else None,*cx,es.ctypes.data_as(fp)); return np.maximum(o,0,out=o),d
def render(p,threads=4,aa=True,aux=None):
    """aux: matriz (H,W,3) opcional que recibe (fresnel, pendiente x, pendiente y) del agua"""
    W,H=p.W,p.H; ax=aux.ctypes.data_as(fp) if aux is not None else None; rgb=np.empty((H,W,3),np.float32); dep=np.empty((H,W),np.float32); a=rgb.ctypes.data_as(fp); d=dep.ctypes.data_as(fp); b=16
    rows=[(y,min(y+b,H)) for y in range(0,H,b)]
    if p.mode==2: cie=mapa_cielo(p,threads)
    def go(q): lib.render_rows(C.byref(p),_h,_a,a,d,ax,*q)
    if threads>1:
        with ThreadPoolExecutor(threads) as ex: list(ex.map(go,rows))
    else: [go(q) for q in rows]
    if not aa: return rgb,dep
    out=rgb.copy(); o=out.ctypes.data_as(fp)
    def g2(q): return lib.aa_rows(C.byref(p),_h,_a,a,d,o,*q)
    if threads>1:
        with ThreadPoolExecutor(threads) as ex: c=sum(ex.map(g2,rows))
    else: c=sum(g2(q) for q in rows)
    m=~np.isfinite(out[...,1])
    if m.any(): out[m]=np.nan_to_num(rgb[m],nan=0,posinf=60,neginf=0)
    return out,dep
def filmico(x):
    """Curva filmica tipo ACES con desaturacion suave en altas luces"""
    x=np.maximum(x,0); M=np.array([[.59719,.35458,.04823],[.076,.90834,.01566],[.0284,.13383,.83777]],np.float32); Q=np.array([[1.60475,-.53108,-.07367],[-.10208,1.10813,-.00605],[-.00327,-.07276,1.07602]],np.float32)
    v=x@M.T; v=(v*(v+.0245786)-.000090537)/(v*(.983729*v+.4329510)+.238081); v=np.clip(v@Q.T,0,1); return np.where(v<=.0031308,12.92*v,1.055*v**(1/2.4)-.055)

class Post(C.Structure):
    _fields_=[('W',i),('H',i),('bW',i),('bH',i),('bloom',f),('streak',f),('vig',f),('ca',f),('grain',f),('sat',f),('contrast',f),('fade',f),('white',f),('seed',i),('tint',f*3),('lift',f*3)]
lib.post_rows.argtypes=[C.POINTER(Post),fp,fp,fp,C.POINTER(C.c_uint8),i,i]
def acabado(hdr,seed,threads=1,bloom=.10,streak=.5,vig=.42,ca=.0007,grain=.030,sat=1.06,contrast=.28,fade=1,white=0,tint=(1,1,1),lift=(.000,.010,.020),thr=2.2,streakTint=(.30,.62,1.25)):
    """Optica + revelado. hdr float32 RGB -> uint8 BGR"""
    H,W=hdr.shape[:2]; s=max(1,(W if W>=H else H)//960); bW,bH=W//s,H//s; q=np.minimum(cv2.resize(hdr,(bW,bH),interpolation=cv2.INTER_AREA),40)
    b=np.zeros_like(q); tot=0; im=q
    for k,w in enumerate((.9,1.,1.,.9,.75,.5)):
        im=cv2.GaussianBlur(im,(0,0),2.2); b+=w*cv2.resize(im,(bW,bH),interpolation=cv2.INTER_LINEAR if k else cv2.INTER_NEAREST); tot+=w
        if min(im.shape[:2])>16: im=cv2.resize(im,(im.shape[1]//2,im.shape[0]//2),interpolation=cv2.INTER_AREA)
    b/=tot; hi=np.maximum(q-thr,0); hi=np.minimum(hi,14); hi=cv2.GaussianBlur(hi,(0,0),.8)
    st=np.zeros_like(q)
    for sg,w,k in((10,.45,1),(45,.35,3),(150,.30,10)):   # destello anamorfico: los desenfoques anchos se hacen con menos columnas
        r=cv2.GaussianBlur(hi if k==1 else cv2.resize(hi,(max(bW//k,8),bH),interpolation=cv2.INTER_AREA),(0,0),sigmaX=sg/k,sigmaY=.75,borderType=cv2.BORDER_CONSTANT); st+=w*(r if k==1 else cv2.resize(r,(bW,bH),interpolation=cv2.INTER_LINEAR))
    st*=np.array(streakTint,np.float32); hdr=np.ascontiguousarray(hdr,np.float32); b=np.ascontiguousarray(b,np.float32); st=np.ascontiguousarray(st,np.float32)
    p=Post(); d=dict(W=W,H=H,bW=bW,bH=bH,bloom=bloom,streak=streak,vig=vig,ca=ca,grain=grain,sat=sat,contrast=contrast,fade=fade,white=white,seed=seed,tint=tint,lift=lift)
    for a,v in d.items(): setv(getattr(p,a),v) if hasattr(v,'__len__') else setattr(p,a,v)
    out=np.empty((H,W,3),np.uint8); o=out.ctypes.data_as(C.POINTER(C.c_uint8)); g=lambda y:lib.post_rows(C.byref(p),hdr.ctypes.data_as(fp),b.ctypes.data_as(fp),st.ctypes.data_as(fp),o,y,min(y+32,H))
    if threads>1:
        with ThreadPoolExecutor(threads) as ex: list(ex.map(g,range(0,H,32)))
    else: [g(y) for y in range(0,H,32)]
    return out
def hdri(fn,pos,W=1024,n=384,threads=1,clip=12,**k):
    p0=np.array(pos,float); u,v=np.meshgrid((np.arange(W)+.5)/W,(np.arange(W//2)+.5)/(W//2)); ph=(u-.5)*2*np.pi; th=(.5-v)*np.pi
    d=np.stack([np.cos(th)*np.cos(ph),-np.cos(th)*np.sin(ph),np.sin(th)],-1).astype(np.float32); out=np.zeros((W//2,W,3),np.float32)
    for f3 in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,1e-3,1),(0,1e-3,-1)):
        q=params(n,n,dict(pos=pos,tgt=tuple(p0+np.array(f3)),fov=91),**k); im,_=render(q,threads,False); fw,r,uu=[np.array(a[:],np.float32) for a in(q.fwd,q.rgt,q.upv)]
        z=d@fw; a=(d@r)/np.maximum(z,1e-6)/q.tanx; b=(d@uu)/np.maximum(z,1e-6)/q.tany; m=(z>0)&(abs(a)<=1)&(abs(b)<=1)
        s=cv2.remap(im,((a+1)/2*n-.5).astype(np.float32),((1-b)/2*n-.5).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); out[m]=s[m]
    cv2.imwrite(fn,np.minimum(out,clip)[...,::-1])
