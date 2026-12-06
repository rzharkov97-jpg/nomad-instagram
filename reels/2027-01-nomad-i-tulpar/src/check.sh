#!/bin/bash
# check.sh out/file.mp4 t1 t2 ... -> frames/chk_sheet.jpg (по 4 кадра в ряд).
# Каждый запуск стирает прежние frames/chk_*.jpg: нужный лист сразу копировать под другим именем.
f=$1; shift; i=0; mkdir -p frames; rm -f frames/chk_*.jpg
for t in "$@"; do ffmpeg -v error -y -ss $t -i $f -frames:v 1 -vf scale=270:-2 -q:v 4 frames/chk_$(printf %02d $i).jpg; i=$((i+1)); done
rows=$(( (i+3)/4 ))
ffmpeg -v error -y -pattern_type glob -i 'frames/chk_*.jpg' -vf "tile=4x$rows" -frames:v 1 -q:v 4 frames/chk_sheet.jpg
