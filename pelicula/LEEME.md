# ECO — película por capítulos, hecha con código

Capítulo 1 · 50 s · 3840×2160 (imagen 2,39:1) · 24 fps · sonido 48 kHz estéreo.

**Historia.** Una astronauta sigue desde hace tres días una señal en una luna desértica, con su dron PIX.
La señal solo repite una palabra: su nombre. Lo que la emite es un astrolabio colosal que despierta al verla.

## Cómo está hecho

| Pieza | Archivo | Técnica |
|---|---|---|
| Mundo (órbita, dunas, astrolabio, energía) | `src/mundo.ispc`, `src/mundo.py` | trazador de rayos propio, vectorizado con ISPC |
| Personajes | `src/personajes.py` | modelado, rig y luz en Blender / Cycles |
| Guion técnico: cámaras, actuación, luz | `src/planos.py` | un `def S1…S9(t)` por plano |
| Composición y acabado | `src/pelicula.py` | profundidad de campo, polvo, rocas, bloom, grano, rótulos |
| Música y efectos | `src/sonido.py` | síntesis en numpy, sin muestras externas |

## Repetirlo

```bash
sudo apt install ispc g++ ffmpeg
pip install -r requisitos.txt      # Python 3.13
./hacer.sh          # 4K completo
./hacer.sh 1920     # versión rápida
```

En procesadores sin AVX-512: `ISPC_TARGET=avx2-i32x8 ./hacer.sh`. Con 4 núcleos y sin GPU, el 4K completo tarda algo más de una hora.

Resolución: el mundo se dibuja en 4K nativo en los planos generales. En los primeros planos (S3, S4, S5, S7) los personajes se renderizan a media resolución y se amplían, y los fotogramas intermedios de los movimientos lentos se interpolan (tramos `RAPIDO` en `planos.py` = sin interpolar).

Voz: si pones `v1.wav`…`v4.wav` en una carpeta y la indicas con `ECO_VOZ=/ruta`, `sonido.py` las coloca y las filtra como radio.

Vista previa de fotogramas sueltos: `cd src && python pelicula.py foto 200,500,900 hoja.jpg`

## Siguiente capítulo

1. Copia `planos.py` y cambia la lista `PLANOS` y las funciones `S1…`. Personajes, mundo y acabado se reutilizan tal cual, así que mantienen el mismo aspecto.
2. Ajusta `SUBS` (subtítulos) en `pelicula.py` y los tiempos de `CUT` en `sonido.py`.
3. El capítulo 1 termina en el destello blanco: el 2 puede empezar saliendo de él.
