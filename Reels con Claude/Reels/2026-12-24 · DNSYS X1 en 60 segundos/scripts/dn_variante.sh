#!/bin/bash
# uso: dn_variante.sh A|B|C  -> base.mp4 + gráficos + render + audio -> FINAL_<V>.mp4
V=$1; P="/home/user/editor-videos/Reels con Claude/Reels/2026-12-24 · DNSYS X1 en 60 segundos"; cd "$P"
printf "file '$P/trabajo/hooks/hook_$V.mp4'\nfile '$P/trabajo/cuerpo.mp4'\n" > trabajo/l_$V.txt
ffmpeg -nostdin -v error -y -threads 2 -f concat -safe 0 -i trabajo/l_$V.txt -c:v libx264 -preset fast -crf 15 -pix_fmt yuv420p -r 30 graficos/assets/base.mp4
python3 scripts/dn_graficos.py $V
cd graficos && npx hyperframes render -o "../trabajo/render_$V.mp4" 2>&1 | tail -3
cd .. && ffmpeg -nostdin -v error -y -i "trabajo/render_$V.mp4" -i trabajo/audio48k.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest "FINAL_$V.mp4"
ffmpeg -nostdin -v error -y -threads 2 -i "FINAL_$V.mp4" -c:v libx264 -preset medium -crf 23 -maxrate 6M -bufsize 12M -c:a aac -b:a 128k "FINAL_${V}_ligero.mp4"
ls -la FINAL_$V*.mp4
