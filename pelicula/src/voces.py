"""Genera la narracion con ElevenLabs a partir de GUIONES.md, comprueba cada frase y la monta en los videos.
   python voces.py generar carpeta_voces [capitulos, p.ej. 1,2]
   python voces.py montar  carpeta_voces 1 video.mp4 salida.mp4
La clave nunca se escribe aqui: la pone el proxy de la sesion, o la variable ELEVENLABS_API_KEY si se usa en otro equipo.
Cada frase se guarda junto a un .json con el texto usado: al repetir, solo se generan las que falten o hayan cambiado."""
import sys, os, re, json, subprocess, tempfile, unicodedata, difflib, urllib.parse, numpy as np
import narrador as N
API=os.environ.get('ELEVEN_URL','https://api.elevenlabs.io'); CLAVE=os.environ.get('ELEVENLABS_API_KEY','')
VOZ=os.environ.get('ECO_VOZ','7TOiNISMahmVww93K9Xo'); NOMBRE=os.environ.get('ECO_VOZ_NOMBRE','Eva') # voz pedida
MODELOS=['eleven_v4','eleven_v3','eleven_multilingual_v2']; ESTAB=float(os.environ.get('ECO_ESTABILIDAD','.4'))
class Fallo(Exception): pass
def llama(met,ruta,cuerpo=None,forma=None,binario=False):
    with tempfile.NamedTemporaryFile() as f:
        c=['curl','-sS','-m','120','-X',met,API+ruta,*(['-H','xi-api-key: '+CLAVE] if CLAVE else []),'-o',f.name,'-w','%{http_code}']
        if cuerpo is not None: c+=['-H','Content-Type: application/json','--data-binary',json.dumps(cuerpo)]
        for k,v in (forma or {}).items(): c+=['-F',f'{k}=@{v[1:]}'] if v.startswith('@') else ['--form-string',f'{k}={v}']
        r=subprocess.run(c,capture_output=True,text=True); d=open(f.name,'rb').read()
    if r.returncode or not r.stdout.startswith('2'): raise Fallo(f'{met} {ruta.split("?")[0]} -> {r.stdout or "sin respuesta"} {d[:400].decode("utf8","replace")} {r.stderr[:200]}')
    return d if binario else json.loads(d)
def guion(): # los dos bloques ``` de GUIONES.md, una frase por linea
    s=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','GUIONES.md'),encoding='utf8').read(); B=re.findall(r'```\n(.*?)```',s,re.S); G={k+1:[l.strip() for l in b.strip().splitlines() if l.strip()] for k,b in enumerate(B)}
    for c,q in N.CUES.items(): assert len(G[c])==len(q),f'capitulo {c}: {len(G[c])} frases y {len(q)} tiempos'
    return G
limpio=lambda t:re.sub(r'\s+',' ',re.sub(r'\[[^\]]*\]','',t)).strip()
def palabras(t): t=''.join(x for x in unicodedata.normalize('NFD',limpio(t).lower()) if not unicodedata.combining(x)); return re.findall(r'[a-z0-9]+',t)
def parecido(a,b): return difflib.SequenceMatcher(None,''.join(palabras(a)),''.join(palabras(b))).ratio()
def voz(): # la voz pedida; si no esta en la cuenta se anade desde la biblioteca; si el plan no lo permite, avisa
    V=llama('GET','/v1/voices')['voices']; q=next((v for v in V if v['voice_id']==VOZ or v['name'].lower().split(' ')[0]==NOMBRE.lower()),None)
    if q: return q['voice_id'],q['name']
    try:
        S=llama('GET','/v1/shared-voices?'+urllib.parse.urlencode(dict(search=NOMBRE,language='es',gender='female',page_size=30)))['voices']; s=next((v for v in S if v['voice_id']==VOZ),None)
        if not s: raise Fallo(f'{NOMBRE} no aparece en la biblioteca')
        return llama('POST',f"/v1/voices/add/{s['public_owner_id']}/{s['voice_id']}",dict(new_name=s['name']))['voice_id'],s['name']
    except Fallo as e: print('AVISO: no se puede usar la voz',NOMBRE,'·',e)
    print('Voces de la cuenta:',' | '.join(f"{v['name']} ({v['voice_id']}, {(v.get('labels') or {}).get('gender','?')})" for v in V)); raise SystemExit('Elige una con ECO_VOZ=<id>')
def modelos():
    M=[m['model_id'] for m in llama('GET','/v1/models')]; L=[m for m in MODELOS if m in M]; assert L,f'sin modelos compatibles: {M}'; return L
def di(texto,v,modelo,semilla): # 1 toma en mp3
    t=texto if modelo!='eleven_multilingual_v2' else limpio(texto)
    return llama('POST',f'/v1/text-to-speech/{v}?output_format=mp3_44100_128',dict(text=t,model_id=modelo,language_code='es',seed=semilla,voice_settings=dict(stability=.5 if modelo=='eleven_v3' else ESTAB,similarity_boost=.8)) if modelo!='eleven_multilingual_v2' else dict(text=t,model_id=modelo,seed=semilla,voice_settings=dict(stability=ESTAB,similarity_boost=.8)),binario=True)
def oye(f): return llama('POST','/v1/speech-to-text',forma=dict(model_id='scribe_v1',language_code='es',tag_audio_events='false',file='@'+f))['text']
def generar(carpeta,caps,tomas=3):
    os.makedirs(carpeta,exist_ok=True); G=guion(); v,nom=voz(); mod=modelos()[0]; print(f'voz {nom} ({v}) · {mod}',flush=True); mal=[]
    for c in caps:
        for k,(tx,(a,b)) in enumerate(zip(G[c],N.CUES[c]),1):
            f=f'{carpeta}/c{c}_{k}.mp3'; ficha=dict(texto=tx,voz=v,modelo=mod)
            if os.path.exists(f) and os.path.exists(f+'.json') and all(json.load(open(f+'.json')).get(q)==w for q,w in ficha.items()): print(f'c{c}_{k} ya hecha'); continue
            T=[]
            for s in range(tomas): # se repite solo si no cabe o si no dice exactamente la frase
                g=f'{carpeta}/.toma{s}.mp3'; open(g,'wb').write(di(tx,v,mod,1000*c+10*k+s)); d=len(N.recorta(N.lee(g,1)[:,0]))/N.SR; oido=oye(g); p=parecido(tx,oido); T.append((p<.93,max(d-(b-a),0),-p,g,d,oido))
                if p>=.93 and d<=b-a+.2: break
            q=min(T); os.replace(q[3],f); json.dump({**ficha,'dura':round(q[4],2),'max':round(b-a,2),'oido':q[5],'parecido':round(-q[2],3)},open(f+'.json','w'),ensure_ascii=False,indent=1); ok=not q[0] and q[1]<=.2+.18*(b-a); mal+=[] if ok else [f'c{c}_{k}']
            print(f'c{c}_{k} {q[4]:.2f}/{b-a:.2f} s · {len(T)} toma(s) · {-q[2]:.2f} · "{q[5]}"'+('' if ok else '  <-- REVISAR'),flush=True)
            for t in T:
                if os.path.exists(t[3]): os.remove(t[3])
    print('Para revisar: '+', '.join(mal) if mal else 'Todas las frases correctas'); return mal
if __name__=='__main__':
    if sys.argv[1]=='generar': sys.exit(1 if generar(sys.argv[2],[int(x) for x in (sys.argv[3] if len(sys.argv)>3 else '1,2').split(',')]) else 0)
    else: N.main(int(sys.argv[3]),sys.argv[4],sys.argv[2],sys.argv[5])
