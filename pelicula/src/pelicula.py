"""ECO — orquestador.
  python pelicula.py jobs  [--w 3840] [--paso 1] [--spp 16]   -> trabajos de Blender (personajes)
  python pelicula.py comp  A B salida.mp4 [--w 3840]          -> compone fotogramas [A,B) y los codifica
  python pelicula.py foto  f1,f2,... salida.jpg [--w 960]     -> hoja de contactos"""
import sys, json, os, subprocess, glob, time
import planos as PL
from planos import *
from exr import leer
from PIL import Image, ImageDraw, ImageFont
arg=lambda k,d: type(d)(sys.argv[sys.argv.index(k)+1]) if k in sys.argv else d
OUT=os.environ.get('ECO_OUT','/tmp/eco_out'); ASP=1608/3840
FINO={'S3','S4','S5','S7'}   # planos cercanos: personajes a media resolucion del master
def dims(W): return W,int(round(W*ASP/2))*2
def fexr(W,fr): return f'{OUT}/pers{W}/{fr:04d}.exr'

# ------------------------------------------------ trabajos Blender
def mundo_para_luz(s): return {k:v for k,v in s['world'].items() if k not in('actor','actor2','volSteps','shock')}
def trabajos():
    W=arg('--w',3840); paso=arg('--paso',1); spp=arg('--spp',16); os.makedirs(f'{OUT}/pers{W}',exist_ok=True); os.makedirs(f'{OUT}/hdri',exist_ok=True); os.makedirs(f'{OUT}/jobs{W}',exist_ok=True)
    solo=arg('--planos','')
    for q in glob.glob(f'{OUT}/jobs{W}/*.json'):
        if not solo or os.path.basename(q)[:2] in solo.split(','): os.remove(q)
    for n,d in PLANOS:
        if n in('S1','S9') or (solo and n not in solo.split(',')): continue
        RW,RH=dims(W//2 if n in FINO else W); F=[]; st=None
        s0=FN[n](d/FPS*.55); est=f'{OUT}/hdri/{n}.hdr'
        if s0.get('hd')!='pf': c=s0.get('centro'); c=np.array(c if c is not None else s0['astro']['root']['l'])+[0,0,(0 if c is not None else 1.5)]; hdri(est,tuple(c),threads=4,**mundo_para_luz(s0))
        for j in range(paso//2 if paso>1 else 0,d,paso):
            if paso==1 and n in FINO and j%2 and j<d-1 and not any(x<=j/FPS<=y for x,y in RAPIDO.get(n,[])): continue   # a doses: el intermedio sale por flujo optico
            s=FN[n](j/FPS); fr=INI[n]+j; cam=s['cam']; fw,r,u=cam_basis(cam['pos'],cam['tgt'],cam.get('roll',0)); hd=np.array(s['astro']['root']['l']); rb=np.array(s['robot']['proot']['l'])
            pts=[hd+[a,b,c] for a in(-.62,.62) for b in(-.62,.62) for c in(-.1,2.08)]+[rb+[a,b,c] for a in(-.3,.3) for b in(-.3,.3) for c in(-.25,.32)]; q=[proj(cam,RW,RH,p) for p in pts]; q=[a for a in q if a[2]>.05]
            x0,x1=max(min(a[0] for a in q)-4,0),min(max(a[0] for a in q)+4,RW); y0,y1=max(min(a[1] for a in q)-4,0),min(max(a[1] for a in q)+4,RH)
            if n in('S4','S7'): x0,y0,x1,y1=0,0,RW,RH
            f=dict(out=fexr(W,fr),cam=[float(a) for a in cam['pos']],fwd=list(map(float,fw)),up=list(map(float,u)),tanx=float(np.tan(np.radians(cam['fov'])/2)),astro=s['astro'],robot=s['robot'],crop=[x0/RW,1-y1/RH,x1/RW,1-y0/RH],sunE=s.get('sunE',12.5),ojo=s.get('ojo',(.20,.72,1.0,6)))
            if arg('--faltan',0) and os.path.exists(f['out']): continue
            if s.get('hd')=='pf': f['hdri']=f'{OUT}/hdri/{fr:04d}.hdr'; st=(tuple(hd+[0,0,1.7]),mundo_para_luz(s)); hdri(f['hdri'],st[0],threads=4,**st[1])
            if 'foco' in s: f['dof']=list(s['foco'])
            if 'eco' in s: dr=nrm(np.array([2048,2600,137])-hd); f['eco']=dict(p=list(map(float,hd+dr*60)),t=list(map(float,hd+[0,0,1])),s=46,e=s['eco']['e'])
            if arg('--faltan',0) and os.path.exists(f['out']): continue
            F.append(json.loads(json.dumps(f,default=lambda o:np.asarray(o).tolist())))
        n_ch=max(1,round(len(F)/14)) if paso==1 else 1
        for c in range(n_ch):
            fr=F[c*len(F)//n_ch:(c+1)*len(F)//n_ch]; json.dump(dict(res=[RW,RH],spp=spp,hdri=fr[0].get('hdri',est),sun=list(map(float,nrm([-.80,.56,.205]))),sunCol=(1,.527,.235),frames=fr),open(f'{OUT}/jobs{W}/{n}_{c:02d}.json','w'))
        print(n,len(F),'fotogramas',RW,flush=True)

# ------------------------------------------------ elementos 2D/3D de composicion
RNG=np.random.default_rng(7); MB=RNG.random((900,3)); MS=RNG.random((900,3))
def disco(buf,x,y,r,col):
    H,W=buf.shape[:2]; R=int(np.ceil(r+1.5)); x0,y0=int(x)-R,int(y)-R; x1,y1=x0+2*R+1,y0+2*R+1; a,b,c,d=max(x0,0),max(y0,0),min(x1,W),min(y1,H)
    if a>=c or b>=d: return
    yy,xx=np.ogrid[b:d,a:c]; q=np.sqrt((xx-x)**2+(yy-y)**2); m=np.clip(r-q+.5,0,1) if r>2.5 else np.exp(-q*q/(r*r*.7+.2)); buf[b:d,a:c]+=m[...,None].astype(np.float32)*np.asarray(col,np.float32)
def gauss(buf,x,y,s,col): 
    H,W=buf.shape[:2]; R=int(3*s+2); a,b,c,d=max(int(x)-R,0),max(int(y)-R,0),min(int(x)+R+1,W),min(int(y)+R+1,H)
    if a>=c or b>=d: return
    yy,xx=np.ogrid[b:d,a:c]; buf[b:d,a:c]+=np.exp(-((xx-x)**2+(yy-y)**2)/(2*s*s))[...,None].astype(np.float32)*np.asarray(col,np.float32)
def motas(s,W,H,t):
    """polvo en suspension iluminado a contraluz, con desenfoque por distancia"""
    b=np.zeros((H//2,W//2,3),np.float32); cam=s['cam']; p=np.asarray(cam['pos']); box=np.array([9.,9.,5.]); w=np.array([1.5,.45,.10])*t if not s.get('azul') else np.array([.3,.1,.42])*t
    if s.get('rocas') and not s.get('azul'): w=w+np.array([0,0,.8])*t
    q=(MB*box+w+np.stack([.12*sin(t*1.3+MS[:,0]*40),.12*sin(t*1.1+MS[:,1]*40),.10*sin(t*1.7+MS[:,2]*40)],1)-p+box/2)%box-box/2+p
    sun=nrm([-.80,.56,.205]); zf=s.get('foco',(12,))[0]; fw,_,_=cam_basis(cam['pos'],cam['tgt']); ph=max(fw@sun,0)**2
    for k in range(int(900*min(s.get('motas',.5),1))):
        x,y,z=proj(cam,W/2,H/2,q[k])
        if z<.35 or not(-40<x<W/2+40 and -40<y<H/2+40): continue
        r=max(W/3840*(1.0+.8*MS[k,0]), W/3840*17*abs(1/z-1/zf)); f=min(1,2.6/(r*3840/W)**1.55)*(.3+.7*MS[k,1])*(W/3840*2/max(r,.3))**.0
        if r>W/3840*30: continue
        a=(.10+1.5*ph)*f*min(1,(z-.35)*2); c=np.array([1.3,.80,.42])*a
        if s.get('azul') or s.get('rocas'): c=c*.5+np.array([.28,.75,1.4])*f*(1.1*s['world'].get('portal',0))
        disco(b,x,y,r,c)
    return b
ROC=None
def rocas(img,dep,s,W,H):
    global ROC
    if ROC is None: ROC=[leer(q) for q in sorted(glob.glob(f'{OUT}/rocas/*.exr'))]
    if not ROC: return
    r=np.random.default_rng(12); cam=s['cam']; t=s['t_roca']; c0=S6P; L=[]
    for k in range(260):
        an,ds,v,sz,rt,t0,sp=r.random(7); a=np.radians(101+(an-.5)*120); d=4+75*ds**1.4; x=c0[0]-8*cos(a)*0+cos(a)*(d-14)+6*(an-.5); y=c0[1]-26+sin(a)*d; b=3.0+2.6*t0+d*.012
        if t<b: continue
        u=t-b; z=float(altura(x,y))+(.5+1.3*v)*(u*u/(u+1.2))*1.25+.08*sin(u*2+k); L.append((proj(cam,W,H,(x,y,z)),.07+.42*sz**3+(.5 if sz>.95 else 0),int(rt*6),(rt*97+u*(.10+.35*sp))%1,min(u*3,1)))
    for (x,y,z),sz,k,ro,al in sorted(L,key=lambda q:-q[0][2]):
        if z<1.2 or not(-300<x<W+300 and -300<y<H+300): continue
        px=sz/(2*z*np.tan(np.radians(cam['fov'])/2))*W; n=int(px*1.35)
        if n<2 or n>900: continue
        xi,yi=int(np.clip(x,0,W-1)),int(np.clip(y,0,H-1))
        if dep[yi,xi]<z-.4: continue
        im=cv2.resize(ROC[k*24+int(ro*24)%24],(n,n),interpolation=cv2.INTER_AREA if n<160 else cv2.INTER_CUBIC); bl=max(0,(1/z-1/16)*26*W/3840)
        if bl>.8: im=cv2.GaussianBlur(cv2.copyMakeBorder(im,int(bl*3),int(bl*3),int(bl*3),int(bl*3),cv2.BORDER_CONSTANT),(0,0),bl); n=im.shape[0]
        pega(img,im*al,int(x-n/2),int(y-n/2))
def pega(img,im,x,y):
    H,W=img.shape[:2]; h,w=im.shape[:2]; a,b,c,d=max(x,0),max(y,0),min(x+w,W),min(y+h,H)
    if a>=c or b>=d: return
    q=im[b-y:d-y,a-x:c-x]; img[b:d,a:c]=img[b:d,a:c]*(1-np.clip(q[...,3:4],0,1))+q[...,:3]
def bokeh(im,r):
    if r<1: return im
    n=int(r)*2+1; yy,xx=np.mgrid[:n,:n]-int(r); k=(np.clip(r+.5-np.hypot(xx,yy*1.0),0,1)).astype(np.float32); k/=k.sum(); return cv2.filter2D(im,-1,k,borderType=cv2.BORDER_REPLICATE)
def destellos(img,x,y,W,H,col,f):
    b=np.zeros((H//4,W//4,3),np.float32); cx,cy=W/8,H/8; x,y=x/4,y/4; k=W/3840
    for d,r,a,c in((-.35,34,.035,(.5,.8,1.2)),(-.62,14,.07,(1,.6,.3)),(-1.05,62,.022,(.4,.9,.8)),(-1.5,22,.05,(.7,.6,1.3)),(.45,18,.045,(1,.75,.4)),(-2.,90,.016,(.5,.7,1.3))): disco(b,cx+(x-cx)*-d*-1 if d>0 else cx+(x-cx)*d,cy+(y-cy)*(d if d<0 else d),r*k,np.array(c)*a*f)
    img+=cv2.resize(cv2.GaussianBlur(b,(0,0),1.2*k+.3),(W,H))*np.asarray(col,np.float32)
def capsula(img,t,W,H):
    if t<1.6: return
    b=np.zeros((H//2,W//2,3),np.float32); w,h=W/2,H/2; k=W/3840
    def pos(q): u=np.clip((q-1.6)/4.7,0,1); v=1-(1-u)**1.5; return w*(1.02-.46*v),h*(-.03+.565*v+.05*v*v),u
    x,y,u=pos(t); fin=1-sm(6.15,6.45,t); heat=sm(.15,.8,u); per=1.25-.85*u; r=np.random.default_rng(int(t*24))
    ru=np.convolve(r.random(420),np.ones(9)/9,'same')
    for i in range(400):
        j=i*.275; q=t-j*.0135*(1+j*.012); 
        if q<1.6: break
        a,c,_=pos(q); f=np.exp(-j/ (18+22*heat)); s=(1.4+j*.045)*k*per; n=(.55+.9*ru[i])*.30; gauss(b,a,c,max(s,.7),np.array([2.6,1.15+.7*np.exp(-j/6),.45+1.6*np.exp(-j/5)])*f*n*(.12+1.3*heat)*fin)
    gauss(b,x,y,3.0*k*per+.4,np.array([9,8,8.])*(.25+2.2*heat)*fin); gauss(b,x,y,16*k*per,np.array([1.0,.55,.35])*(heat*.9)*fin)
    for _ in range(14):
        q=t-r.random()*.7; a,c,_=pos(max(q,1.6)); gauss(b,a+r.normal()*5*k,c+r.normal()*4*k,.9*k+.3,np.array([3,1.5,.6])*heat*r.random()*fin)
    fl=sm(6.2,6.42,t)*(1-sm(6.45,6.98,t)); X,Y,_=pos(6.3)
    if fl>0: gauss(b,X,Y,20*k,np.array([10,6.5,4.])*fl); gauss(b,X,Y,80*k,np.array([.9,.45,.25])*fl)
    img+=cv2.resize(b,(W,H),interpolation=cv2.INTER_LINEAR)

# ------------------------------------------------ rotulos
FD=[q for q in subprocess.run(['fc-list',':family=Inter Display','file','style'],capture_output=True,text=True).stdout.splitlines()]
def fuente(st,px):
    ff=subprocess.run(['fc-match','-f','%{file}|%{index}',f'Inter Display:style={st}'],capture_output=True,text=True).stdout.split('|'); f=ImageFont.truetype(ff[0],px)
    try: f.set_variation_by_name(st)
    except Exception: pass
    return f
_tc={}
def texto(txt,px,st='Regular',tr=0):
    k=(txt,px,st,tr)
    if k in _tc: return _tc[k]
    f=fuente(st,px); w=sum(f.getlength(c)+tr for c in txt)-tr; im=Image.new('L',(int(w)+px,int(px*1.7)),0); d=ImageDraw.Draw(im); x=px/2
    for c in txt: d.text((x,px*.25),c,font=f,fill=255); x+=f.getlength(c)+tr
    _tc[k]=np.asarray(im,np.float32)/255; return _tc[k]
SUBS=[(1.9,4.9,'S1','Nos dijeron que aquí no había nadie.'),(1.6,4.8,'S2','Llevo tres días siguiendo una señal.'),(1.5,4.4,'S3','Solo repite una palabra.'),(3.3,5.2,'S4','Mi nombre.')]
def subtitulos(out,n,t,W,H):
    for a,b,pl,tx in SUBS:
        if pl!=n or not a<t<b: continue
        al=sm(a,a+.35,t)*(1-sm(b-.35,b,t)); m=texto(tx,int(W*.0165),'Medium',W*.0002); h,w=m.shape; x=(W-w)//2; y=int(H*.865)-h//2; sh=cv2.GaussianBlur(np.pad(m,20),(0,0),W*.0016); r=out[y-20:y+h+20,x-20:x+w+20].astype(np.float32); r*=1-np.clip(sh*1.1,0,.62)[...,None]*al; r=r*(1-np.pad(m,20)[...,None]*al)+np.array([236,242,246],np.float32)*np.pad(m,20)[...,None]*al; out[y-20:y+h+20,x-20:x+w+20]=np.clip(r,0,255)
def titulo(t,W,H):
    p=params(W,H,dict(pos=(0,-1.3,1.6),tgt=(.3+.01*t,.2,2.6),fov=52),mode=1,sun=nrm([.3,-.9,-.5]),planetDir=nrm([0,-1,0]),planetR=.05); im,_=render(p,NT,False); im*=.55*sm(.5,1.8,t)
    w,h=W*2,H*2; g=np.zeros((h,w),np.uint8); k=w/1920.; cy=h*.455; R=118*k; th=max(1,int(9*k)); e=ease(.45,1.7,t); gl=np.zeros_like(g)
    X=[w/2-430*k,w/2,w/2+430*k]; A=cv2.LINE_AA
    for j,(o,dl) in enumerate(((-1,0),(0,.12),(1,.24))): # E: tres barras
        q=ease(.45+dl,1.35+dl,t); y=cy+o*(R-th/2); L=2*R*.86*(1 if o else .82); cv2.line(g,(int(X[0]-R*.86),int(y)),(int(X[0]-R*.86+L*q),int(y)),255,th,A)
    cv2.ellipse(g,(int(X[1]),int(cy)),(int(R-th/2),)*2,0,42,42+276*e,255,th,A)                                                     # C
    for rr,sx,ro in((1,1,0),(.66,.42+.5*abs(cos(t*.55+.6)),24+9*t),(.40,.36+.5*abs(cos(t*.8+2)),-38-14*t)): cv2.ellipse(g,(int(X[2]),int(cy)),(int((R-th/2)*rr),max(2,int((R-th/2)*rr*sx))),ro,-90,-90+360*e,255,max(1,int(th*(1 if rr==1 else .55))),A)     # O = astrolabio
    g=(cv2.resize(g,(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)/255)[...,None]; xs=np.linspace(0,1,W,dtype=np.float32)[None,:,None]; sw=np.exp(-((xs-(-.1+1.25*sm(.5,2.6,t)))/.07)**2); im=im*(1-g)+g*np.array([.92,.96,1.0],np.float32)*(.75+2.6*sw)*sm(.4,.8,t)
    b=np.zeros((H//2,W//2,3),np.float32); fx=X[2]*W/w/2; fy=cy*H/h/2; f=sm(1.1,1.7,t)*(1+.12*sin(t*19)); gauss(b,fx,fy,W/3840*5,np.array([9,12,16.])*f); gauss(b,fx,fy,W/3840*26,np.array([.35,.8,1.6])*f); im+=cv2.resize(b,(W,H))
    # el destello blanco se contrae hasta la estrella de la O
    c=ease(0,.95,t); sg=W*(1.6*(1-c)**3+.004); gx,gy=lerp((W/2,H/2),(fx*2,fy*2),ease(.2,.9,t)); yy,xx=np.ogrid[:H,:W]; im+=(np.exp(-((xx-gx)**2+(yy-gy)**2)/(2*sg*sg))*(1-sm(.8,1.15,t))*14).astype(np.float32)[...,None]*lerp((1,1,1),(.5,.85,1.3),sm(.1,.7,t)).astype(np.float32)
    for tx,px,y,a,c in(('CAPÍTULO UNO',.0125,.70,sm(1.3,1.9,t),(1.0,1.0,1.0)),('CONTINUARÁ',.0085,.80,sm(1.9,2.4,t),(.30,.62,1.0))):
        m=texto(tx,int(W*px),'Medium',W*px*.62); hh,ww=m.shape; y=int(H*y)-hh//2; x=(W-ww)//2; im[y:y+hh,x:x+ww]+=m[...,None]*np.array(c,np.float32)*.85*a
    return im

def intermedio(a,b):
    """fotograma a mitad de camino entre dos renders (flujo optico bidireccional sobre RGBA premultiplicado)"""
    m=np.maximum(a[...,3],b[...,3])>.002; ys=np.where(m.any(1))[0]; xs=np.where(m.any(0))[0]; y0,y1,x0,x1=ys[0],ys[-1]+1,xs[0],xs[-1]+1; A,B=a[y0:y1,x0:x1],b[y0:y1,x0:x1]
    g=lambda q:(np.clip(filmico(q[...,:3]).mean(-1)*.72+q[...,3]*.28,0,1)*255).astype(np.uint8); d=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); ga,gb=g(A),g(B); f=d.calc(ga,gb,None); r=d.calc(gb,ga,None); h,w=ga.shape; yy,xx=np.mgrid[:h,:w].astype(np.float32)
    wa=cv2.remap(A,xx-.5*f[...,0],yy-.5*f[...,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); wb=cv2.remap(B,xx-.5*r[...,0],yy-.5*r[...,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); o=np.zeros_like(a); o[y0:y1,x0:x1]=np.maximum((wa+wb)*.5,0); return o
def personaje(W,fr):
    f=next((q for q in(fexr(W,fr),fexr(3840,fr)) if os.path.exists(q)),None)
    if f: return leer(f)
    for w in(W,3840):
        if os.path.exists(fexr(w,fr-1)) and os.path.exists(fexr(w,fr+1)): return intermedio(leer(fexr(w,fr-1)),leer(fexr(w,fr+1)))
    return None

# ------------------------------------------------ fotograma final
NT=1
def fotograma(fr,W,barras=True):
    n,t=en(fr); s=FN[n](t); Wd,H=dims(W); post=dict(s.get('post',{}))
    if n=='S9': hdr=titulo(t,W,H); post=dict(white=0,fade=1-sm(3.12,3.46,t),bloom=.16,streak=.9,vig=.2,thr=1.3,grain=.020)
    else:
        bl=s.get('desenfoque',0); r=2 if bl else 1; p=params(W//r,H//r,s['cam'],**s['world']); hdr,dep=render(p,NT)
        if bl: hdr=bokeh(np.minimum(hdr,18),bl*W/3840/r*1.0); hdr=cv2.resize(hdr,(W,H),interpolation=cv2.INTER_LINEAR); dep=cv2.resize(dep,(W,H),interpolation=cv2.INTER_NEAREST)
        if s.get('rocas'): rocas(hdr,dep,s,W,H)
        c=personaje(W,fr) if 'astro' in s else None
        if c is not None:
            m=c[...,3]>.002
            if m.any():
                ys=np.where(m.any(1))[0]; xs=np.where(m.any(0))[0]; k=W/c.shape[1]; y0,y1,x0,x1=max(ys[0]-3,0),min(ys[-1]+4,c.shape[0]),max(xs[0]-3,0),min(xs[-1]+4,c.shape[1]); q=c[y0:y1,x0:x1].copy(); q[...,:3]=np.minimum(q[...,:3],40)*p.exposure
                if n in FINO: q=cv2.GaussianBlur(q,(0,0),.55)   # suaviza el borde antes de ampliar
                if abs(k-1)>1e-3: q=cv2.resize(q,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC if k>1 else cv2.INTER_AREA); q=np.maximum(q,0)
                if n in('S2','S6','S8'):   # el polvo cubre las botas
                    hd=np.array(s['astro']['root']['l']); _,yb,z=proj(s['cam'],W,H,hd); _,yt,_=proj(s['cam'],W,H,hd+[0,0,.55]); yy=np.arange(q.shape[0])+y0*k; q*=(1-.26*np.clip((yy-yt)/max(yb-yt,1),0,1))[:,None,None].astype(np.float32)
                    if n=='S8':
                        sh=s['world']['shock']; d=np.hypot(*(hd[:2]-np.array([2048,2600]))); q*=1-.9*sm(d-25,d+30,sh)
                pega(hdr,q,int(round(x0*k)),int(round(y0*k)))
        if s.get('motas'): hdr+=cv2.resize(motas(s,W,H,t+INI[n]),(W,H),interpolation=cv2.INTER_LINEAR)
        if 'capsula' in s: capsula(hdr,t,W,H)
        src=None
        if n=='S1': d=nrm(np.array(s['world']['sun'])); src=(proj(s['cam'],W,H,np.array(s['cam']['pos'])+d*50),(1,.85,.7),1.)
        elif s['world'].get('portal',0)>.05 and n!='S7': src=(proj(s['cam'],W,H,np.array(ANILLO['ringC'])),(.5,.8,1.2),s['world']['portal']*.8)
        if src and 0<src[0][0]<W and 0<src[0][1]<H:
            x,y=int(src[0][0]),int(src[0][1]); q=W//240; v=float(np.clip(hdr[max(y-q,0):y+q,max(x-q,0):x+q].mean()/8,0,1)); destellos(hdr,x,y,W,H,src[1],v*src[2])
    out=acabado(hdr,fr+1,NT,**post); subtitulos(out,n,t,W,H)
    if barras: B=(int(W*9/16)-H)//2; out=cv2.copyMakeBorder(out,B,B,0,0,cv2.BORDER_CONSTANT)
    return out
def comp(a,b,sal):
    W=arg('--w',3840); H=int(W*9/16); crf=arg('--crf',20); ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','24','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-preset',arg('--preset','fast'),'-crf',str(crf),'-pix_fmt','yuv420p','-g','48','-threads','2','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-video_track_timescale','24000',sal],stdin=subprocess.PIPE); t0=time.time()
    for k in range(a,b):
        ff.stdin.write(fotograma(k,W).tobytes())
        if (k-a)%12==11: print(sal[-9:],k-a+1,'/',b-a,round((time.time()-t0)/(k-a+1),2),'s/f',flush=True)
    ff.stdin.close(); ff.wait(); print('FIN',sal,ff.returncode,flush=True)
if __name__=='__main__':
    m=sys.argv[1]; cv2.setNumThreads(1)
    if m=='jobs': trabajos()
    elif m=='comp': comp(int(sys.argv[2]),int(sys.argv[3]),sys.argv[4])
    elif m=='foto':
        NT=4; W=arg('--w',960); L=[int(q) for q in sys.argv[2].split(',')]; I=[]
        for q in L: g=fotograma(q,W,False); cv2.putText(g,f'{en(q)[0]} {q}',(10,24),0,.6,(255,255,255),1,cv2.LINE_AA) if len(L)>1 else 0; I.append(g)
        c=arg('--col',min(3,len(L))); 
        while len(I)%c: I.append(np.zeros_like(I[0]))
        g=np.vstack([np.hstack(I[k:k+c]) for k in range(0,len(I),c)]); e=arg('--esc',1.); cv2.imwrite(sys.argv[3],cv2.resize(g,None,fx=e,fy=e,interpolation=cv2.INTER_AREA) if e!=1 else g,[cv2.IMWRITE_JPEG_QUALITY,92])
