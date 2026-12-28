"""ECO — poda.py px S3,S7...: quita de los trabajos pendientes las poses que se pueden reconstruir bien (menos de px de movimiento relativo entre vecinas). Lo ya renderizado se conserva."""
import sys, os, glob, json
import pelicula2 as Q
from ritmo import relativo
X=float(sys.argv[1]); W=2160
for n in sys.argv[2].split(','):
    for rf in('a','r'):
        FF=sorted(glob.glob(f'{Q.OUT}/jobs{W}/{n}_{rf}[0-9][0-9].json')); I=json.load(open(Q.findice(W,n))); D={}
        if not FF: continue
        CB=None
        for f in FF:
            J=json.load(open(f)); CB=CB or {k:v for k,v in J.items() if k!='frames'}
            for q in J['frames']: q.pop('fantasma',None); D[int(os.path.basename(q['out']).split('_')[1][:6])]=q
        K=sorted(D); T=[k/12000 for k in K]; r=relativo(Q.FN[n],T); dn=Q.FN[n](.01).get('densos',[]); hecha=[os.path.exists(D[k]['out']) for k in K]; S=[0]; m=0.
        if rf=='a':
            for i in range(1,len(K)):
                m+=r[i-1]; sig=r[i] if i<len(r) else 1e9
                if hecha[i] or i==len(K)-1 or m+sig>X or T[i]+1e-6<T[S[-1]] or (i+1<len(T) and T[i+1]-T[S[-1]]>.126) or any(a<T[i]<b for a,b,_ in dn if b-a<.5): S.append(i); m=0.
            VV=[K[i] for i in S]
        S=[i for i in range(len(K)) if K[i] in VV]; T_=[T[i] for i in S]; print(n,rf,len(K),'->',len(S),'poses;',sum(not hecha[i] for i in S),'por hacer')
        if rf=='a':
            N={}
            for a,i in enumerate(S):
                k=f'{K[i]:06d}'; N[k]=I[k] if hecha[i] else [I[k][0],None if a==0 else I[f'{K[S[a-1]]:06d}'][0],None if a==len(S)-1 else I[f'{K[S[a+1]]:06d}'][0]]
            json.dump(N,open(Q.findice(W,n),'w'))
        for f in FF: os.remove(f)
        nc=max(1,round(len(S)/(16 if rf=='a' else 26)))
        for c in range(nc):
            q=range(c*len(S)//nc,(c+1)*len(S)//nc); L=[{**D[K[S[i]]],**({} if i in q else {'fantasma':True})} for i in range(max(q[0]-1,0),min(q[-1]+2,len(S)))]; json.dump({**CB,'frames':L},open(f'{Q.OUT}/jobs{W}/{n}_{rf}{c:02d}.json','w'))
