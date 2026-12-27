#!/bin/bash
# ECO — genera un capitulo vertical completo.  Uso: ./hacer.sh planos1v|planos2 [ancho=2160]
set -e
cd "$(dirname "$0")/src"; C=${1:?falta el capitulo}; W=${2:-2160}
export ECO_OUT=${ECO_OUT:-/tmp/eco_out} ECO_OUT2=${ECO_OUT2:-/tmp/eco_out2} ECO_CACHE=${ECO_CACHE:-/tmp/eco_cache} ECO_CAP=$C; mkdir -p "$ECO_OUT" "$ECO_OUT2" "$ECO_CACHE"
./datos_humanos.sh; ./build.sh
[ -d "$ECO_OUT/rocas" ] || python personajes.py rocas "$ECO_OUT/rocas" > "$ECO_OUT/rocas.log" 2>&1
[ -f "$ECO_CACHE/personajes2.blend" ] || python personajes2.py construye > "$ECO_CACHE/construye.log" 2>&1
[ -f "$ECO_CACHE/sombra.npz" ] || python personajes2.py mallas > "$ECO_CACHE/mallas.log" 2>&1
if [ "$C" = planos1v ]; then python sonido.py "$ECO_OUT/banda.wav"; python sonido1v.py "$ECO_OUT/banda.wav" "$ECO_OUT2/$C.wav"; else python sonido2.py "$ECO_OUT2/$C.wav"; fi
python pelicula2.py jobs --w $W --spp 9
./render2.sh $C $W
./componer2.sh $C "$ECO_OUT2/$C.wav" "$ECO_OUT2/ECO_$C.mp4" $W
