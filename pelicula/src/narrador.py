"""Mezcla la voz del narrador con un capitulo ya terminado, sin recalcular el video.
   python narrador.py 1 video.mp4 carpeta_voces salida.mp4     (voces: c1_1.mp3, c1_2.mp3 ... segun GUIONES.md)"""
import sys, os, subprocess, numpy as np
from sintesis import SR, flt
CUES={1:[(1.9,5.8),(8.4,12.4),(14.7,19.2),(22.9,24.7),(27.8,31.4),(34.4,37.2),(39.5,42.8)],2:[(2.4,5.4),(9.4,13.2),(16.9,19.8),(21.2,24.4),(27.2,31.6),(32.8,35.6),(36.8,39.8),(42.0,43.4)]}
def lee(f,can=2): r=subprocess.run(['ffmpeg','-v','error','-i',f,'-vn','-ac',str(can),'-ar',str(SR),'-f','f32le','-'],capture_output=True); assert r.returncode==0,r.stderr.decode()[:300]; return np.frombuffer(r.stdout,np.float32).reshape(-1,can).astype(float)
def recorta(x,u=.012): e=np.abs(x)>u*max(np.abs(x).max(),1e-6); i=np.nonzero(e)[0]; return x[max(i[0]-int(.03*SR),0):i[-1]+int(.12*SR)] if len(i) else x
def main(cap,video,carpeta,sal,g=1.):
    mus=lee(video); N=len(mus); voz=np.zeros(N); 
    for k,(a,b) in enumerate(CUES[cap],1):
        f=next((q for e in('mp3','wav','m4a','ogg','flac') if os.path.exists(q:=f'{carpeta}/c{cap}_{k}.{e}')),None)
        if not f: print(f'falta c{cap}_{k}'); continue
        x=recorta(lee(f,1)[:,0]); d=len(x)/SR; av=''
        if d>b-a+.25: v=min(d/(b-a+.2),1.18); tmp=subprocess.run(['ffmpeg','-v','error','-i',f,'-af',f'atempo={v:.3f}','-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout; x=recorta(np.frombuffer(tmp,np.float32).astype(float)); av=f' (acelerada x{v:.2f})'
        x=flt(x,75,'high'); x+=.16*flt(x,[2800,6500],'band',1); x*=.115/max(np.sqrt((x[np.abs(x)>.02*np.abs(x).max()]**2).mean()),1e-6); x=np.tanh(x*1.6)/1.6; i=int(a*SR); x=x[:N-i]; voz[i:i+len(x)]+=x; print(f'c{cap}_{k}: {a:.1f}-{a+len(x)/SR:.1f} s{av}'+('  AVISO: pasa del limite %.1f'%b if a+len(x)/SR>b+.35 else ''))
    e=np.sqrt(np.maximum(flt(voz**2,5),0)); act=np.clip(e/.035,0,1); act=np.maximum(flt(act,2.2),0); duck=10**(-7.5*np.clip(act,0,1)/20) # la musica baja unos 7 dB bajo la voz
    med=flt(mus,[900,4200],'band',1) if mus.ndim==1 else np.stack([flt(mus[:,c],[900,4200],'band',1) for c in(0,1)],1); out=(mus-med*(.35*np.clip(act,0,1))[:,None])*duck[:,None]+voz[:,None]*g; p=np.abs(out).max(); out*=min(1,.89/p)
    ff=subprocess.run(['ffmpeg','-y','-v','error','-i',video,'-f','f32le','-ar',str(SR),'-ac','2','-i','-','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','320k','-movflags','+faststart',sal],input=out.astype(np.float32).tobytes()); print('OK' if ff.returncode==0 else 'ERROR',sal)
if __name__=='__main__': main(int(sys.argv[1]),*sys.argv[2:5])
