#!/bin/bash
# prep_voice.sh in.mp3 out.wav [pitch]
# Обрезает тишину по краям, выравнивает громкость (средний уровень около -16 дБ),
# при pitch<1 понижает голос без изменения длины (0.87 = примерно на 2,5 полутона, голос Тулпара).
in=$1; out=$2; p=${3:-1}
R=48000
af="aresample=$R,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.03,areverse,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.08,areverse"
if [ "$p" != "1" ]; then af="$af,asetrate=$R*$p,aresample=$R,atempo=$(python3 -c "print(round(1/$p,5))")"; fi
ffmpeg -v error -y -i "$in" -af "$af" /tmp/_pv.wav
m=$(ffmpeg -i /tmp/_pv.wav -af volumedetect -f null - 2>&1 | grep -oE 'mean_volume: [-0-9.]+' | cut -d' ' -f2)
g=$(python3 -c "print(round(-16-($m),2))")
ffmpeg -v error -y -i /tmp/_pv.wav -af "volume=${g}dB,alimiter=limit=0.9" "$out"
printf "%s %.2fs gain %sdB\n" "$out" $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$out") "$g"
