#!/bin/bash
# Compila el renderizador del mundo
cd "$(dirname "$0")"
ispc -O3 --opt=fast-math --target=${ISPC_TARGET:-avx512skx-x16} --pic mundo.ispc -o /tmp/eco_mundo.o -h /tmp/eco_mundo.h 2>&1 | grep -A3 "Error"
g++ -shared -o libmundo.so /tmp/eco_mundo.o && echo OK
