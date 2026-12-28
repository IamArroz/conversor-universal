#!/bin/bash
# Compila el renderizador del mundo. Si algo falla, se conserva la biblioteca anterior.
cd "$(dirname "$0")"; T=$(mktemp -d)
ispc -O3 --opt=fast-math --target=${ISPC_TARGET:-avx512skx-x16} --pic mundo.ispc -o $T/m.o -h $T/m.h 2>&1 | grep -A3 "Error" | head -16
[ -f $T/m.o ] || { echo "FALLO ispc"; exit 1; }
g++ -O3 -march=native -ffast-math -shared -fPIC inter.cpp -o $T/libinter.so && g++ -O3 -march=native -ffast-math -shared -fPIC sombra.cpp -o $T/libsombra.so && g++ -O3 -march=native -ffast-math -shared -fPIC -pthread erosion.cpp -o $T/liberosion.so && g++ -shared -o $T/libmundo.so $T/m.o && mv -f $T/*.so . && echo OK
