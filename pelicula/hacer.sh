#!/bin/bash
# ECO — genera el capitulo completo en 4K desde cero.  Uso: ./hacer.sh [ancho=3840]
set -e
cd "$(dirname "$0")/src"; W=${1:-3840}
export ECO_OUT=${ECO_OUT:-/tmp/eco_out} ECO_CACHE=${ECO_CACHE:-/tmp/eco_cache}; mkdir -p "$ECO_OUT" "$ECO_CACHE"
./build.sh
[ -d "$ECO_OUT/rocas" ] || python personajes.py rocas "$ECO_OUT/rocas" > "$ECO_OUT/rocas.log" 2>&1
python pelicula.py jobs --w $W --spp 10
./render_personajes.sh $W
python sonido.py "$ECO_OUT/banda.wav"
./componer.sh $W "$ECO_OUT/ECO_cap1_4K.mp4"
