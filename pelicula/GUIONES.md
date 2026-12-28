# ECO — Guiones para el narrador

Narra **Noa**, en primera persona, como un recuerdo. Voz baja, cercana y contenida; el miedo se nota en las pausas, no en el volumen.
En esta versión **Noa duda**: de la señal, de PIX y, al final, de sí misma. Las frases nuevas que siembran esa duda van marcadas con ◆.
Los tiempos son los de cada vídeo de 50 s. Cada frase va en un archivo aparte con el nombre de la tabla.

## Capítulo 1 — «La señal»

| Archivo | Entra | Sale (máx.) | Qué se ve | Texto |
|---|---|---|---|---|
| `c1_1.mp3` | 0:01,3 | 0:04,6 | Marte desde la órbita; un meteorito cae y estalla al tocar el suelo (0:05,55) | Nos dijeron que en Marte… no quedaba nadie. |
| `c1_2.mp3` | 0:07,8 | 0:13,7 | Noa cruza las dunas con PIX | Llevo tres días caminando detrás de una señal… que nadie más oye. ◆ |
| `c1_3.mp3` | 0:14,1 | 0:19,6 | Plano medio, camina | No pide ayuda. No da coordenadas. Solo repite… una palabra. |
| `c1_4.mp3` | 0:23,0 | 0:24,4 | Primer plano: algo la ha llamado | Mi nombre. |
| `c1_5.mp3` | 0:27,8 | 0:31,7 | Aparece el astrolabio | Esto ya estaba aquí… antes que nosotros. |
| `c1_6.mp3` | 0:33,9 | 0:38,5 | Los anillos se encienden | Y al verme… despertó. ¿O me estaba esperando? ◆ |
| `c1_7.mp3` | 0:39,6 | 0:43,4 | Baja el visor dorado; al encajar: «No corrí» | PIX me pidió que corriera. No corrí. |
| — | 0:43,5 | 0:50,0 | Rayo de luz y título | *(sin voz; al final, un susurro: «Noa»)* |

Con indicaciones para ElevenLabs:

```
[quietly, unsure] Nos dijeron que en Marte... no quedaba nadie.
[tired, breathing] Llevo tres días caminando detrás de una señal... [unsure] que nadie más oye.
[thoughtful] No pide ayuda. No da coordenadas. Solo repite... una palabra.
[whispers, hesitant] Mi nombre.
[in awe] Esto ya estaba aquí... antes que nosotros.
[whispers] Y al verme... despertó. [hesitant] ¿O me estaba esperando?
[quietly, tense] PIX me pidió que corriera. ... No corrí.
```

## Capítulo 2 — «Al otro lado»

| Archivo | Entra | Sale (máx.) | Qué se ve | Texto |
|---|---|---|---|---|
| `c2_1.mp3` | 0:02,4 | 0:05,2 | Cae por el túnel de luz | No hubo dolor. Solo luz. |
| `c2_2.mp3` | 0:08,4 | 0:13,5 | Se levanta en el océano | Y después… silencio. Agua… hasta donde alcanza la vista. |
| `c2_3.mp3` | 0:15,7 | 0:19,5 | Se sube el visor; PIX aparta la mirada | PIX dice que no me quite el casco. No me dice por qué. ◆ |
| `c2_4.mp3` | 0:20,5 | 0:25,9 | Sus pasos encienden el agua; a su lado aparecen otros, de color ámbar, sin nadie | Aquí, cada paso despierta algo. Y no todos los pasos… son míos. ◆ |
| `c2_5.mp3` | 0:27,2 | 0:31,8 | La medusa colosal | La señal ya no viene de un lugar. Suena en todas partes. |
| `c2_6.mp3` | 0:32,9 | 0:35,2 | Una baliza ámbar entre las raíces | Alguien llegó antes que yo. |
| `c2_7.mp3` | 0:36,0 | 0:39,95 | Encuentra el traje | Un traje igual al mío… cubierto de musgo. |
| `c2_8.mp3` | 0:42,1 | 0:43,4 | Limpia la placa: NOA | Con mi nombre. |
| `c2_9.mp3` | 0:43,6 | 0:46,3 | El casco se enciende: es ella | Entonces… ¿quién soy yo? ◆ |
| — | 0:46,3 | 0:50,0 | Abre los ojos y título | *(sin voz; al final, el mismo susurro: «Noa»)* |

Con indicaciones para ElevenLabs:

```
[distant, breathless] No hubo dolor. ... Solo luz.
[exhales] Y después... silencio. Agua... hasta donde alcanza la vista.
[softly] PIX dice que no me quite el casco. [suspicious] No me dice por qué.
[in wonder] Aquí, cada paso despierta algo. [uneasy] Y no todos los pasos... son míos.
[thoughtful] La señal ya no viene de un lugar. ... Suena en todas partes.
[uneasy] Alguien llegó antes que yo.
[slowly, afraid] Un traje igual al mío... cubierto de musgo.
[whispers, shaken] Con mi nombre.
[whispers, trembling] Entonces... ¿quién soy yo?
```

## Voz y mezcla

- Voz: **Eva** (ElevenLabs), modelo Eleven v4, idioma español, una toma por frase.
- `python src/voces.py generar carpeta_voces` genera las frases con la API; también valen las descargadas a mano con estos nombres.
- `python src/narrador.py mezcla 1 carpeta_voces musica.wav efectos.wav salida.wav` las coloca en su segundo, baja la música mientras habla y deja el conjunto a −14 LUFS.
- `python src/narrador.py 1 video.mp4 carpeta_voces salida.mp4` pone la voz encima de un vídeo ya terminado, sin recalcular la imagen.
