"""Sombras reales de los personajes: su malla posada se proyecta desde cada luz en cada fotograma.
   Penumbra que crece con la distancia al suelo y oclusion de contacto bajo las botas."""
import os, ctypes as C, numpy as np, cv2, rig as RG
D=os.path.dirname(os.path.abspath(__file__)); fp=C.POINTER(C.c_float); ip=C.POINTER(C.c_int); CAC=os.environ.get('ECO_CACHE','/tmp/eco_cache')+'/sombra.npz'
L=C.CDLL(D+'/libsombra.so'); L.rasteriza.argtypes=[fp,C.c_int,ip,C.c_int,fp,fp,fp,fp,C.c_float,C.c_int,fp,C.c_float,C.c_float]
pf=lambda a:a.ctypes.data_as(fp); _M=None
def mallas():
    global _M
    if _M is None: z=np.load(CAC,allow_pickle=True); _M={k:{q:z[f'{k}_{q}'] for q in('v','t','j','w','n')} for k in('noa','viejo','pix')}
    return _M
def posa(k,P):
    """vertices en el mundo: mezcla lineal de hasta 3 huesos"""
    m=mallas()[k]; J=RG.PIX if k=='pix' else RG.AST; Rs,ps=zip(*[RG.mundo(P,str(n),J) for n in m['n']]); A=np.concatenate([np.array(Rs),np.array(ps)[:,:,None]],2).astype(np.float32); o=np.zeros((len(m['v']),3),np.float32)
    for c in range(3):
        w=m['w'][:,c]; i=np.nonzero(w>0)[0]; Q=A[m['j'][i,c]]; o[i]+=w[i,None]*(np.einsum('nij,nj->ni',Q[:,:,:3],m['v'][i,c])+Q[:,:,3])
    return o,m['t']
def _ras(V,T,U,W,S,c,H,N,z0=-1e9,z1=1e9):
    d=np.empty((N,N),np.float32); a=[np.ascontiguousarray(q,np.float32) for q in(U,W,S,c)]; L.rasteriza(pf(V),len(V),T.ctypes.data_as(ip),len(T),*[pf(q) for q in a],float(H),N,pf(d),z0,z1); return d
def mapa(V,T,luz,N=1024,niv=8,margen=.55):
    S=np.asarray(luz,float); S=S/np.linalg.norm(S); U=np.cross([0,0,1.],S); U/=np.linalg.norm(U); W=np.cross(S,U); B=np.stack([U,W,S],1); q=V@B.astype(np.float32); lo,hi=q.min(0),q.max(0); c=B@((lo+hi)/2); H=float(max(hi[0]-lo[0],hi[1]-lo[1])/2+margen)
    d=_ras(V,T,U,W,S,c,H,2*N); m=(d>-1e8).astype(np.float32); I=np.stack([m,np.where(m>0,d,0)],-1); I=cv2.resize(I,(N,N),interpolation=cv2.INTER_AREA); P=[]
    for _ in range(niv): P.append(I.reshape(-1)); I=cv2.pyrDown(I)
    return U,W,S,c,H,np.concatenate(P).astype(np.float32)
CAPAS=((.13,.018,.72),(.60,.075,.50),(9.,.26,.46))   # altura maxima, desenfoque (m), fuerza
def contacto(V,T,z,N=640,capas=CAPAS):
    lo,hi=V[:,:2].min(0),V[:,:2].max(0); c=(lo+hi)/2; H=float((hi-lo).max()/2+.85); o=np.ones((N,N),np.float32)
    for h,sg,a in capas:
        d=_ras(V,T,(1,0,0),(0,1,0),(0,0,-1),(*c,0),H,2*N,-1e9,z+h); m=cv2.resize((d>-1e8).astype(np.float32),(N,N),interpolation=cv2.INTER_AREA); s=sg*N/(2*H); o*=1-a*(cv2.GaussianBlur(m,(0,0),s) if s>.3 else m)
    return c,H,o.astype(np.float32)
def pon(p,s,suave=.0052):
    """anade al estado p (mundo.P) las sombras de los personajes del plano s"""
    oc=s.get('oculta',[]); X=[(k,s[k]) for k in('noa','viejo','pix') if k in s and k not in oc]
    if not X or p.mode not in(0,2): return
    G=[(k,)+posa(k,P) for k,P in X]; cu=[g for g in G if g[0]!='pix']; p.actor[3]=0; p.actor2[3]=0; guarda=[]
    def une(G): n=0; V=[];T=[]; [ (V.append(v),T.append(t+sum(len(q) for q in V[:-1]))) for _,v,t in G]; return np.concatenate(V),np.ascontiguousarray(np.concatenate(T),np.int32)
    if p.mode==0:
        V,T=une(G); Ls=[(np.array(p.sun[:]),suave)]
        if p.portal>.02 and cu: Ls.append((np.array(p.ringC[:])-cu[0][1].mean(0),.030))
        for i,(l,k) in enumerate(Ls):
            U,W,S,c,H,D_=mapa(V,T,l); guarda.append(D_)
            for a,v in((p.smU,U),(p.smV,W),(p.smS,S),(p.smC,c)):
                for q in range(3): a[3*i+q]=float(v[q])
            p.smH[i]=H; p.smK[i]=k
            if i==0: p.smD0=pf(D_)
            else: p.smD1=pf(D_)
        p.nSm=len(Ls); p.smN=1024
    if cu: V,T=une(cu); c,H,o=contacto(V,T,float(np.percentile(V[:,2],.2)) if p.mode==0 else 0.); guarda.append(o); p.aoC[0],p.aoC[1]=map(float,c); p.aoH=H; p.aoN=o.shape[0]; p.aoD=pf(o)
    p._sombra=guarda
