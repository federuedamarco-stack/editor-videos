#!/bin/bash
PR="/home/user/editor-videos/Reels con Claude/Reels/2026-12-11 · KYLIN 3.0 niños"
L="$1"; N="KYLIN 3.0 - ${L#* }"
cd "$PR/$L/graficos" && npx hyperframes render . -o ../render.mp4 --fps 30 --quality looks >/dev/null 2>&1 || { echo "RENDER FALLÓ $L"; exit 1; }
ffmpeg -nostdin -v error -y -i ../render.mp4 -an -c:v copy -movflags +faststart "$PR/FINAL - $N.mp4"
ffmpeg -nostdin -v error -y -i "$PR/FINAL - $N.mp4" -an -c:v libx264 -preset slow -crf 23 -maxrate 6M -bufsize 12M -pix_fmt yuv420p -movflags +faststart "$PR/FINAL ligero - $N.mp4"
rm -f ../render.mp4
echo "LISTO $L $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$PR/FINAL - $N.mp4")"
