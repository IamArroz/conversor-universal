"""La voz de Noa: coloca cada frase en su segundo, la trata y la mezcla con el capitulo.
   python narrador.py mezcla 1 carpeta_voces musica.wav efectos.wav salida.wav     mezcla final a -14 LUFS, antes de unirla al video
   python narrador.py 1 video.mp4 carpeta_voces salida.mp4                         encima de un video ya terminado, sin recalcular la imagen
   (voces: c1_1.mp3, c1_2.mp3 ... segun GUIONES.md)"""
import sys, os, subprocess, numpy as np
from sintesis import SR, flt, reverb, master
# ventana de cada frase (entra, sale como mucho), en segundos del capitulo
CUES={1:[(1.3,4.6),(7.8,13.7),(14.1,19.6),(23.0,24.4),(27.8,31.7),(33.9,38.5),(39.6,43.4)],2:[(2.4,5.2),(8.4,13.5),(15.7,19.5),(20.5,25.9),(27.2,31.8),(32.9,35.2),(36.0,39.95),(42.1,43.4),(43.6,46.3)]}
# reparto de las tomas elegidas: duracion de la toma y trozos (desde, hasta, segundo en el que suena). Asi las pausas caen con la imagen. Con otra toma se usa la ventana
TROZOS={1:{1:(3.44,[(0,3.30,1.25)]),2:(5.76,[(.02,3.95,7.72),(4.06,5.72,12.21)]),3:(5.68,[(.05,1.42,14.05),(1.60,3.26,15.60),(3.30,4.55,17.32),(4.62,5.68,18.66)]),4:(1.52,[(0,1.45,22.90)]),5:(3.68,[(0,1.75,27.70),(1.85,3.68,29.95)]),6:(4.88,[(0,1.20,33.80),(1.30,2.50,35.10),(2.65,4.78,36.55)]),7:(2.96,[(0,1.98,39.50),(2.10,2.96,42.58)])},
 2:{1:(2.72,[(0,2.72,2.38)]),2:(7.36,[(0,.62,7.75),(1.20,2.45,8.33),(2.70,3.85,9.53),(4.42,5.22,10.93),(5.28,7.36,11.60)]),3:(4.0,[(0,2.25,15.65),(2.38,3.95,18.08)]),4:(6.4,[(.88,2.95,20.42),(3.25,6.38,22.90)]),5:(4.8,[(0,2.55,27.10),(2.85,4.80,29.95)]),6:(2.24,[(0,2.24,32.80)]),7:(4.08,[(0,4.08,35.96)]),8:(1.52,[(0,1.48,42.0)]),9:(2.96,[(0,1.42,43.50),(1.55,2.96,45.05)])}}
BAJA={1:{4:-1.5,6:-1.},2:{8:-1.5,9:.6}} # los susurros, un poco mas bajos (dB); el ultimo no, que compite con la tormenta
def lee(f,can=2): r=subprocess.run(['ffmpeg','-v','error','-i',f,'-vn','-ac',str(can),'-ar',str(SR),'-f','f32le','-'],capture_output=True); assert r.returncode==0,r.stderr.decode()[:300]; return np.frombuffer(r.stdout,np.float32).reshape(-1,can).astype(float)
def recorta(x,u=.012): e=np.abs(x)>u*max(np.abs(x).max(),1e-6); i=np.nonzero(e)[0]; return x[max(i[0]-int(.03*SR),0):i[-1]+int(.12*SR)] if len(i) else x
def borde(x,a=.006,r=.05): x=x.copy(); a,r=int(a*SR),min(int(r*SR),len(x)//2); x[:a]*=np.linspace(0,1,a); x[-r:]*=np.linspace(1,0,r)**1.5; return x
def pista(cap,carpeta,N): # -> voz mono tratada y lista de tramos hablados
    voz=np.zeros(N); S=[]
    for k,(a,b) in enumerate(CUES[cap],1):
        f=next((q for e in('mp3','wav','m4a','ogg','flac') if os.path.exists(q:=f'{carpeta}/c{cap}_{k}.{e}')),None)
        if not f: print(f'falta c{cap}_{k}'); continue
        x=lee(f,1)[:,0]; d0,P=TROZOS[cap].get(k,(0,[])); av=''
        if abs(len(x)/SR-d0)<.06: P=[(borde(x[int(p*SR):int(q*SR)]),at) for p,q,at in P]
        else:
            x=recorta(x); d=len(x)/SR
            if d>b-a+.25: v=min(d/(b-a+.2),1.18); tmp=subprocess.run(['ffmpeg','-v','error','-i',f,'-af',f'atempo={v:.3f}','-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout; x=recorta(np.frombuffer(tmp,np.float32).astype(float)); av=f' (acelerada x{v:.2f})'
            P=[(x,a)]; av+='  AVISO: pasa del limite %.1f'%b if a+len(x)/SR>b+.35 else ''
        z=np.concatenate([p for p,_ in P]); z=flt(z,75,'high'); u=np.abs(z)>.03*np.abs(z).max(); g=10**(BAJA[cap].get(k,0)/20)*.115/max(np.sqrt((z[u]**2).mean()),1e-6)
        for x,at in P: # limpia graves, iguala el volumen palabra a palabra, da presencia y redondea picos
            x=flt(x,75,'high')*g; e=np.sqrt(np.maximum(flt(x**2,7,'low',1),1e-10)); x=x*np.clip((.10/np.maximum(e,.012))**.38,.6,2.2); x=x-.22*flt(x,[180,420],'band',1)+.17*flt(x,[2600,6200],'band',1); x=np.tanh(x*1.5)/1.5; i=int(at*SR); x=x[:N-i]; voz[i:i+len(x)]+=x; S.append((k,at,at+len(x)/SR))
        print(f'c{cap}_{k}: '+' · '.join(f'{at:.2f}-{at+len(x)/SR:.2f}' for x,at in P)+av)
    return voz,S
def activa(voz): # 0..1 cuando habla; baja la musica un poco antes de la palabra y la suelta despacio
    e=np.sqrt(np.maximum(flt(voz**2,9,'low',1),0)); a=np.clip((e-.010)/.020,0,1); h=np.maximum.reduceat(a,np.arange(0,len(a),480)); g=np.zeros_like(h); v=0.
    fut=np.array([h[i:i+14].max() for i in range(len(h))])   # 0,14 s de anticipacion
    for i,x in enumerate(fut): v+=(x-v)*(.16 if x>v else .022); g[i]=v
    return np.interp(np.arange(len(voz)),np.arange(len(h))*480,g)
def funde(mus,efe,voz,dm=8.,de=4.5,S=(),obj=10.,vg=2.): # la musica cede sitio a la voz; los efectos, la mitad. Donde el fondo aprieta mas, baja mas (obj: ventaja de la voz en dB)
    a=activa(voz); bd=lambda x:flt(x if x.ndim==1 else x.mean(1),[300,4000],'band',2); bv,bm,be=bd(voz)*vg,bd(mus),bd(efe); K=np.ones(len(voz)); pw=lambda x,i,j:(x[i:j]**2).mean()+1e-12
    for _,p,r in S:
        i,j=int((p+.1)*SR),int((r-.1)*SR); x=1.
        while x<3.2 and 10*np.log10(pw(bv,i,j)*.64/(pw(bm,i,j)*.42*10**(-dm*x/10)+pw(be,i,j)*.58*10**(-de*x/10)))<obj: x+=.1
        K[max(int((p-.25)*SR),0):int((r+.30)*SR)]=x
    a=(a*flt(np.concatenate([np.full(4800,K[0]),K]),3.,'low',1)[4800:])[:,None]; dm,de=dm,de; q=lambda x,d,k:(x-k*np.minimum(a,1.4)*np.stack([flt(x[:,c],[700,4200],'band',1) for c in(0,1)],1))*10**(-d*a/20); eco=reverb(np.stack([voz,voz],1),((300,.9),(1500,.8),(5000,.5)),.014,1.2,31)*.11+reverb(np.stack([voz,voz],1),((300,2.6),(1500,2.4),(5000,1.3)),.045,3.,32)*.050
    return q(mus,dm,.40),q(efe,de,.25),np.stack([voz,voz],1)*.80+eco
def lufs(x): y=flt(x,38,'high')+.58*flt(x,1500,'high',1); b=int(.4*SR); p=np.array([(y[i:i+b]**2).mean(0).sum() for i in range(0,len(y)-b,b//4)]); l=-.691+10*np.log10(p+1e-12); return l
def mezcla(cap,carpeta,fm,fe,sal,ref=1.):
    m,e=lee(fm),lee(fe); N=len(m); voz,S=pista(cap,carpeta,N); m,e,v=funde(m*ref,e*ref,voz,S=S); out,l=master(m+e+v*2.0,None,-14.); import soundfile as sf; sf.write(sal,out.astype(np.float32),SR,subtype='PCM_24')
    bd=lambda x,a,b:10*np.log10((flt(x[int(a*SR):int(b*SR)].mean(1),[300,4000],'band',2)**2).mean()+1e-12); R=[(k,a,bd(v*2,a+.1,b-.1)-bd(m+e,a+.1,b-.1)) for k,a,b in S]; print('voz sobre el fondo, 300-4000 Hz (dB):',' '.join(f'c{cap}_{k}@{a:.1f}:{r:.0f}' for k,a,r in R)); print('LUFS',round(float(l),1),'pico',round(float(np.abs(out).max()),3)); return R
def main(cap,video,carpeta,sal): # sobre un video con su sonido ya mezclado
    mus=lee(video); N=len(mus); voz,_=pista(cap,carpeta,N); m,_,v=funde(mus,np.zeros_like(mus),voz,7.5); out=m+v; out*=min(1,.89/np.abs(out).max())
    ff=subprocess.run(['ffmpeg','-y','-v','error','-i',video,'-f','f32le','-ar',str(SR),'-ac','2','-i','-','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','320k','-movflags','+faststart',sal],input=out.astype(np.float32).tobytes()); print('OK' if ff.returncode==0 else 'ERROR',sal)
if __name__=='__main__':
    if sys.argv[1]=='mezcla': mezcla(int(sys.argv[2]),*sys.argv[3:7])
    else: main(int(sys.argv[1]),*sys.argv[2:5])
