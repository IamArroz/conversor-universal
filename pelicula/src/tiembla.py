"""ECO — revision: busca fotogramas que no encajan con sus vecinos (parpadeos, bordes rotos).  python tiembla.py video.mp4 [segundo inicial=0] [umbral=6] [cuantos=40]
Cada fotograma se compara con el que se obtiene moviendo sus dos vecinos con flujo optico hasta su instante; se mide lo que sobresale."""
import sys,subprocess,numpy as np,cv2
f=sys.argv[1]; t0=float(sys.argv[2]) if len(sys.argv)>2 else 0; U=float(sys.argv[3]) if len(sys.argv)>3 else 6; N=int(sys.argv[4]) if len(sys.argv)>4 else 40; w,h,b=540,960,12; cv2.setNumThreads(2)
r=subprocess.Popen(['ffmpeg','-v','error','-threads','2','-i',f,'-vf',f'scale={w}:{h}:flags=area,format=gray','-f','rawvideo','-'],stdout=subprocess.PIPE); V=[]; E=[]; i=0; D=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST); yy,xx=np.mgrid[:h,:w].astype(np.float32); K=np.ones((5,5),np.uint8)
W=lambda I,F,k:cv2.remap(I,xx+F[...,0]*k,yy+F[...,1]*k,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
while True:
    q=r.stdout.read(w*h)
    if len(q)<w*h: break
    V.append(np.frombuffer(q,np.uint8).reshape(h,w)); i+=1
    if len(V)<3: continue
    a,c,d=V[-3:]; V=V[-2:]; F1=D.calc(c,a,None); F2=D.calc(c,d,None); lo=np.full((h,w),255,np.uint8); hi=np.zeros((h,w),np.uint8)
    for m in(W(a,F1,1),W(d,F2,1)): lo=np.minimum(lo,cv2.erode(m,K)); hi=np.maximum(hi,cv2.dilate(m,K))
    c=c.astype(np.float32); e=np.maximum(np.maximum(c-hi,lo-c),0); e[:3]=e[-3:]=0; e[:,:3]=e[:,-3:]=0; s=cv2.resize(e,(w//b,h//b),interpolation=cv2.INTER_AREA); y,x=np.unravel_index(s.argmax(),s.shape); E.append((float(s.max()),i-2,int(x),int(y),int((s>U*.5).sum())))
G=[]; print('fotogramas',i,'sospechosos',sum(q[0]>U for q in E),'mediana %.2f'%np.median([q[0] for q in E]))
for q in sorted([q for q in E if q[0]>U],key=lambda q:q[1]):
    if G and q[1]-G[-1][-1][1]<=6: G[-1].append(q)
    else: G.append([q])
G.sort(key=lambda g:-max(q[0] for q in g))
for g in G[:N]: m=max(g); print(f"{t0+g[0][1]/120:7.3f}-{t0+g[-1][1]/120:7.3f} ({len(g)} fot) maximo {m[0]:5.1f} en t={t0+m[1]/120:.3f} pos ({(m[2]+.5)*b/w:.2f},{(m[3]+.5)*b/h:.2f}) bloques {m[4]}")
