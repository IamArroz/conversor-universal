#!/bin/bash
# Renderiza en paralelo todos los trabajos de Blender pendientes (reanudable: salta los ya hechos)
cd "$(dirname "$0")"; W=${1:-3840}
ls $ECO_OUT/jobs$W/*.json | xargs -P 4 -I{} sh -c 'python personajes.py {} > {}.log 2>&1'
echo LISTO $(ls $ECO_OUT/pers$W | wc -l)
