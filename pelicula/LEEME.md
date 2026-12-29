# ECO — película por capítulos, hecha con código

Vertical 9:16 · 2160×3840 · 120 fps · 50 s por capítulo · sonido 48 kHz estéreo.

**Capítulo 1, «La señal».** Noa sigue desde hace tres días una señal en Marte, con su dron PIX. La señal solo repite una palabra: su nombre. La emite un astrolabio colosal que despierta al verla.

**Capítulo 2, «Al otro lado».** Noa cruza a un océano nocturno de árboles colosales y medusas de luz. Entre las raíces encuentra un traje cubierto de musgo con su nombre. El casco se enciende: dentro está ella.

## Cómo está hecho

| Pieza | Archivo | Técnica |
|---|---|---|
| Mundos | `src/mundo.ispc`, `src/mundo.py` | trazador de rayos propio, vectorizado con ISPC |
| Noa | `src/humano.py`, `src/humano_bl.py` | humana sintética de MakeHuman (CC0): piel fotográfica, dispersión bajo la piel, córnea, pelo por hebras, unidades de acción facial |
| Trajes y PIX | `src/personajes2.py` | modelado y materiales en Blender / Cycles; tela, guantes y caña de la bota se doblan con las articulaciones |
| Actuación | `src/actuacion.py`, `src/rig.py` | cinemática inversa, mirada, parpadeo, gestos; marcha con apoyos fijos y curvas de muslo y rodilla humanas en el aire; la pelvis anticipa el desnivel del terreno |
| Guion técnico | `src/planos1v.py`, `src/planos2.py` | cámaras, luces y acciones, un `def S1…` por plano |
| 120 fps | `src/ritmo.py`, `src/inter.cpp`, `src/inter.py` | poses clave repartidas según el movimiento (hasta 120 por segundo donde es rápido) + vectores de movimiento + profundidad; se añaden poses hasta que dos vecinas coinciden al reconstruir lo de en medio |
| Parches | `src/parches.py`, `src/retocar2.sh` | donde interpolar no acierta (el párpado de PIX, una mano que cruza muy deprisa ante el casco, el guante que frota la placa a un palmo de la cámara, el visor dorado mientras gira, cuyo reflejo no se mueve con el cristal) se calcula ese trozo de imagen en cada fotograma y se pega encima; `retocar2.sh` rehace solo esos fotogramas en tramos ya montados (o los de una lista: `LISTA=fichero`) |
| Sombras | `src/sombra.py`, `src/sombra.cpp` | la malla posada se proyecta desde el sol y desde el astrolabio en cada fotograma; penumbra según la distancia y oclusión de contacto en arena y agua |
| Composición | `src/pelicula2.py` | reflejos, polvo, rocas, bloom, grano, rótulos |
| Revisión | `src/tiembla.py` | compara cada fotograma del vídeo con el que se obtiene moviendo sus vecinos y lista los instantes que no encajan |
| Sonido | `src/sintesis.py`, `src/sonido1.py`, `src/sonido2.py` | música y efectos programados, sincronizados con pisadas, gestos e impacto; admite una biblioteca de efectos grabados: carpeta `ECO_SONIDOS` con `respira`, `arena_0…`, `agua_0…`, `arrastre_0…`, `meteoro`, `explosion`, `piedra`, `viento`, `visor`, `oceano`, `noa` y `noa2` (wav o mp3); lo que falte se sintetiza |
| Narración | `GUIONES.md`, `src/voces.py`, `src/narrador.py` | voz de ElevenLabs colocada frase a frase; la música cede sitio al hablar; −14 LUFS |

Los personajes, la cámara y los efectos se calculan a 120 por segundo. El mundo se traza a 60 por segundo y los fotogramas intermedios se reconstruyen con la cámara, la profundidad y el movimiento del agua y del aro; donde se cruzan hilos muy finos (las medusas en primer plano) se calculan también los intermedios (`directo` en el plano). Los personajes se renderizan en poses clave (8–120 por segundo según la acción) a media resolución y se interpolan.

## Repetirlo

```bash
sudo apt install ispc g++ ffmpeg nodejs
pip install -r requisitos.txt        # Python 3.13
./hacer.sh planos1v                  # capítulo 1
./hacer.sh planos2                   # capítulo 2
```

En procesadores sin AVX-512: `ISPC_TARGET=avx2-i32x8`. Con 4 núcleos y sin GPU cada capítulo tarda entre cuatro y siete horas: la mayor parte son las poses de los primeros planos. Todo es reanudable: si se corta, el mismo comando sigue donde estaba. Si entre medias cambia la actuación, `pelicula2.py jobs` detecta las poses que ya no encajan (`firma_*.json`) y las rehace, para que el personaje no tiemble al pasar de una tanda a otra.
Vista previa: `cd src && ECO_CAP=planos2 python pelicula2.py foto 700,2400 hoja.jpg --w 540`

## Siguiente capítulo

Copia `planos2.py`, cambia `PLANOS`, las funciones `S1…`, `SUBS` y `TITULO`, y lánzalo con `./hacer.sh planos3`. Los personajes y los mundos se reutilizan.

La versión horizontal original del capítulo 1 (16:9, 24 fps) se conserva en `planos.py`, `pelicula.py` y `personajes.py`.

Datos humanos: MakeHuman, CC0 1.0 (paquete npm `ara3d-data`).
