#!/bin/bash
# Renderiza los personajes de un capitulo (reanudable).  uso: render2.sh planos1v|planos2 [ancho]
cd "$(dirname "$0")"; D=${ECO_OUT2:?}/${1:?}; W=${2:-2160}
ls $D/jobs$W/*.json | xargs -P 4 -I{} sh -c 'python personajes2.py {} > {}.log 2>&1'
echo LISTO $1 $(ls $D/pers$W | wc -l) $(date +%H:%M)
