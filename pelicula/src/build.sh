#!/bin/bash
# Compila el renderizador del mundo
cd "$(dirname "$0")"
rm -f /tmp/eco_mundo.o
ispc -O3 --opt=fast-math --target=${ISPC_TARGET:-avx512skx-x16} --pic mundo.ispc -o /tmp/eco_mundo.o -h /tmp/eco_mundo.h 2>&1 | grep -A3 "Error"
g++ -O3 -march=native -ffast-math -shared -fPIC inter.cpp -o libinter.so
g++ -O3 -march=native -ffast-math -shared -fPIC sombra.cpp -o libsombra.so
g++ -shared -o libmundo.so /tmp/eco_mundo.o && echo OK
