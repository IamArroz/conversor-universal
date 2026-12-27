"""Lectura de EXR: RGBA simple o multicapa de Blender (color, vectores de movimiento y profundidad)."""
import OpenEXR,numpy as np
def leer(fn):
    with OpenEXR.File(fn) as f:
        c=f.channels(); k=list(c)
        if len(k)==1: return np.asarray(c[k[0]].pixels,np.float32)
        return np.stack([np.asarray(c[x].pixels,np.float32) for x in 'RGBA'],-1)
def leer_capas(fn):
    with OpenEXR.File(fn) as f:
        C={}
        for p in f.parts:
            for k,v in p.channels.items():
                a=np.asarray(v.pixels,np.float32)
                if a.ndim==3:
                    for i,q in enumerate(k.split('.')[-1] if len(k.split('.')[-1])==a.shape[2] else 'RGBA'[:a.shape[2]]): C[k+'#'+q]=a[...,i]
                else: C[k]=a
    return C
