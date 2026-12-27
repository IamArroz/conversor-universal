#!/bin/bash
# Compone y codifica en 4 procesos (tramos repartidos por igual) y une todo con el sonido
set -e
cd "$(dirname "$0")"; W=${1:-3840}; SAL=${2:-$ECO_OUT/final.mp4}; T=$ECO_OUT/tramos$W; mkdir -p "$T"
# tramos de 48 fotogramas = GOP cerrado: se concatenan sin recomprimir
for a in $(seq 0 48 1199); do b=$((a+48)); [ $b -gt 1200 ] && b=1200; f=$(printf "$T/%04d.mp4" $a); [ -s "$f.ok" ] || echo "$a $b $f"; done | xargs -P 4 -L 1 sh -c 'python pelicula.py comp $0 $1 $2 --w '$W' > $2.log 2>&1 && echo ok > $2.ok'
ls $T/*.mp4 | sed "s/.*/file '&'/" > $T/lista.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i $T/lista.txt -i "$ECO_OUT/banda.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k -movflags +faststart -t 50 "$SAL"
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration -of compact "$SAL"
