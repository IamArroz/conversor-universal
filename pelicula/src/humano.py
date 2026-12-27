"""Humanos fotorrealistas a partir de los datos CC0 de MakeHuman (paquete npm ara3d-data).
Los datos no se guardan en el repositorio: ./datos_humanos.sh los descarga."""
import gzip, json, os, numpy as np
RAIZ=os.environ.get('ECO_HUMANO','/tmp/eco_humano')+'/assets/'
def pack(f):
    b=gzip.decompress(open(RAIZ+f,'rb').read()); assert b[:4]==b'MHP1'; n=int.from_bytes(b[4:8],'little'); h=json.loads(b[8:8+n]); o=8+n; T=dict(Uint32Array='<u4',Float32Array='<f4',Uint8Array='u1',Int16Array='<i2',Uint16Array='<u2',Int32Array='<i4',Int8Array='i1')
    return h['meta'],{a['name']:np.frombuffer(b,T[a['type']],a['length'],o+a['offset']) for a in h['arrays']}
_t=None
def objetivo(n): # desplazamientos (19158,3) de un objetivo de forma
    global _t
    if _t is None: _t=pack('targets.pack')
    m,a=_t; s,c,e=m['targets'][n]; S=slice(s,s+c); d=np.zeros((19158,3),np.float32)
    def g(q): v=np.cumsum(a[q+'lo'][S].astype(np.int64)|(a[q+'hi'][S].astype(np.int64)<<8))&65535; return np.where(v>32767,v-65536,v).astype(np.float32)*e   # diferencias acumuladas de 16 bits
    d[np.cumsum(a['idx'][S].astype(np.int64))]=np.stack([g('x'),g('y'),g('z')],1); return d
EXPR=dict(cierraL=['eye-left-closure'],cierraR=['eye-right-closure'],abreojos=['eye-left-opened-up','eye-right-opened-up'],entorna=['eye-left-slit','eye-right-slit'],cejas=['eyebrows-left-up','eyebrows-right-up'],cejasin=['eyebrows-left-inner-up','eyebrows-right-inner-up'],cejasab=['eyebrows-left-down','eyebrows-right-down'],abre=['mouth-open'],separa=['mouth-parling'],sonrie=['mouth-corner-puller'],retrae=['mouth-retraction'],triste=['mouth-depression'],aletas=['nose-left-dilatation','nose-right-dilatation'],frunce=['nose-compression'],labios=['mouth-compression'])
def crea(edad=.35,rasgos=None):
    """malla de una mujer joven sintetica. edad 0=joven 1=mayor. Devuelve dict con vertices en ejes ECO (x dcha, y frente, z arriba; metros)"""
    m,a=pack('base.pack'); V=a['positions'].reshape(-1,3).copy(); add=lambda n,w:V.__iadd__(objetivo(n)*w) if w else None
    for r,w in(('caucasian',.62),('african',.13),('asian',.25)): add(f'macrodetails/{r}-female-young',w*(1-edad)); add(f'macrodetails/{r}-female-old',w*edad)
    for y,w in(('young',1-edad),('old',edad)): add(f'macrodetails/universal-female-{y}-averagemuscle-averageweight',w)
    for n,w in(rasgos or {}).items(): add(n,w)
    E={k:sum(objetivo('expression/units/caucasian/'+n) for n in L) for k,L in EXPR.items()}; return dict(m=m,a=a,V=V,E=E)
eje=lambda P:np.stack([-P[...,0],P[...,2],P[...,1]],-1)*.1
def proxy(f,H,dV=None): # ajusta una malla secundaria (ojos, pestanas...) al cuerpo
    m,a=pack('proxies/'+f); V=H['V'] if dV is None else H['V']+dV; r=a['refs'].reshape(-1,3); w=a['weights'].reshape(-1,3); s=np.array([abs(V[p,i]-V[q,i])/d for i,(p,q,d) in enumerate(m['scale'])]); return (V[r]*w[...,None]).sum(1)+a['offsets'].reshape(-1,3)*s
def caras(a): # lista de poligonos + UV por esquina
    if 'faceSizes' in a: n=a['faceSizes']; fv=a['faceVerts'].reshape(-1,4); fu=a['faceUVs'].reshape(-1,4)
    else: fv=a['faceVerts'].reshape(-1,4); fu=a['faceUVs'].reshape(-1,4); n=np.where(fv[:,3]==fv[:,0],3,4)
    return fv,fu,n,a['uvs'].reshape(-1,2)
