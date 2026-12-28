#!/bin/bash
# Rehace, en los tramos ya montados, solo los fotogramas con parche nuevo (parches.py). Reanudable.  uso: [NP=4] [LISTA=fichero] retocar2.sh planos1v|planos2 [ancho]      (LISTA: rehace esos fotogramas en vez de los que llevan parche)
cd "$(dirname "$0")"; export ECO_CAP=${1:?}; W=${2:-2160}; T=${ECO_OUT2:?}/$1/tramos$W; mkdir -p "$T/viejo"
for a in $(python pelicula2.py pendientes --w $W ${LISTA:+--lista $LISTA}); do n=$(printf %04d $a); cp -p "$T/$n.mp4" "$T/viejo/$n.mp4"; rm -f "$T/$n.mp4.ok"; echo > "$T/viejo/$n.falta"; done
for q in $(ls "$T"/viejo/*.falta 2>/dev/null); do n=$(basename $q .falta); a=$((10#$n)); echo "$a $((a+120)) $T/$n.mp4 $T/viejo/$n.mp4"; done | xargs -r -P ${NP:-4} -L 1 sh -c 'python pelicula2.py retoca $0 $1 $2 $3 --w '$W' '"${LISTA:+--lista $LISTA}"' > $2.log 2>&1 && echo ok > $2.ok && rm -f ${3%.mp4}.falta'
ls "$T"/*.ok | wc -l
