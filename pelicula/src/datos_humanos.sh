#!/bin/bash
# Descarga los datos CC0 de MakeHuman (100 MB) que usa humano.py
D=${ECO_HUMANO:-/tmp/eco_humano}; [ -d "$D/assets" ] && exit 0; mkdir -p "$D" && cd "$D" && npm pack ara3d-data@1.4.0 --silent && tar xzf ara3d-data-1.4.0.tgz && mv package/assets . && rm -rf package *.tgz && echo "datos en $D"
