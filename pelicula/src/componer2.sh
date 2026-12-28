#!/bin/bash
# Compone un capitulo vertical a 120 fps en 4 procesos (tramos de 1 s, GOP cerrado) y une con su sonido. Reanudable.
# uso: [DESDE=20 HASTA=32] componer2.sh planos1v|planos2 sonido.wav salida.mp4 [ancho]      (DESDE/HASTA en segundos: solo esos tramos)
cd "$(dirname "$0")"; export ECO_CAP=${1:?}; W=${4:-2160}; T=${ECO_OUT2:?}/$1/tramos$W; mkdir -p "$T"
for a in $(seq $((${DESDE:-0}*120)) 120 $((${HASTA:-50}*120-1))); do f=$(printf "$T/%04d.mp4" $a); [ -s "$f.ok" ] || echo "$a $((a+120)) $f"; done | xargs -r -P ${NP:-4} -L 1 sh -c 'python pelicula2.py comp $0 $1 $2 --w '$W' > $2.log 2>&1 && echo ok > $2.ok && rm -f $(dirname $2)/viejo/$(basename $2)'
n=$(ls $T/*.ok | wc -l); [ -n "$DESDE$HASTA" ] && { echo "tramos hechos: $n/50 $(date +%H:%M)"; exit 0; }; [ "$n" = 50 ] || { echo "faltan tramos: $n/50"; exit 1; }
ls $T/*.mp4 | sed "s/.*/file '&'/" > $T/lista.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i $T/lista.txt -i "$2" -map 0:v -map 1:a -c:v copy -tag:v hvc1 -c:a aac -b:a 320k -movflags +faststart -t 50 "$3"
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration -of compact "$3"
