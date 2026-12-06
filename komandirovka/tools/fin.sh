#!/bin/bash
# fin.sh N -> out/Snegovik_N_ru.mp4 -> final/Snegovik_N_ru.mp4
# Ограничитель пика (около -1.5 дБ), видео без перекодирования, отчёт: декодирование, LUFS, пик, длина и размер.
# Для другой серии поменять имя файла в строках i= и o=.
cd "$(dirname "$0")/.." 2>/dev/null || true
mkdir -p final
i=out/Snegovik_$1_ru.mp4; o=final/Snegovik_$1_ru.mp4
ffmpeg -nostdin -v error -y -i "$i" -c:v copy -af "alimiter=limit=0.84:attack=2:release=60:level=false" -c:a aac -b:a 192k -movflags +faststart "$o"
ffmpeg -nostdin -v error -i "$o" -f null - && echo DECODE_OK
ffmpeg -nostdin -i "$o" -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|Peak):" | tail -2
ffprobe -v error -show_entries format=duration,size -of csv=p=0 "$o"
