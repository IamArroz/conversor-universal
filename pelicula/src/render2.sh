#!/bin/bash
# Renderiza los personajes de un capitulo (reanudable).  uso: [NP=4] [JOBS=p] render2.sh planos1v|planos2 [ancho] [S4,S7]      (JOBS=p: los parches)
cd "$(dirname "$0")"; D=${ECO_OUT2:?}/${1:?}; W=${2:-2160}; P=${3:-S}
for s in ${P//,/ }; do ls $D/jobs$W$JOBS/$s*.json 2>/dev/null; done | python -c "import sys,json,os; [print(f) for f in sys.stdin.read().split() if any(not q.get('fantasma') and not os.path.exists(q['out']) for q in json.load(open(f))['frames'])]" | xargs -r -P ${NP:-4} -I{} sh -c 'python personajes2.py {} > {}.log 2>&1'
echo LISTO $1 $P $(ls $D/pers$W/*.exr | wc -l) $(date +%H:%M)
