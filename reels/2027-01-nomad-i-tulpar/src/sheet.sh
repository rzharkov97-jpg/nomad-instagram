#!/bin/bash
# sheet.sh name -> frames/name_sheet.jpg: 4 кадра клипа clips/name.mp4 в один ряд (для просмотра через image_paths)
f=clips/$1.mp4; d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 $f)
mkdir -p frames
ffmpeg -v error -y -i $f -vf "fps=4/$d,scale=270:-2,tile=4x1" -frames:v 1 -q:v 4 frames/$1_sheet.jpg
echo "$1 $d"
