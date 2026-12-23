#!/usr/bin/env bash
# Joins the rendered segments, lays the end title over the last seconds and adds the music.
#   bash finish.sh segs/ assets/ out/
set -euo pipefail
SEGS=$1; ASSETS=$2; OUT=$3
mkdir -p "$OUT"
ls "$SEGS"/seg-*.mp4 | sort | sed "s|^|file '$(pwd)/|; s|$|'|" > list.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i list.txt -c copy master.mp4
ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 master.mp4 | tee frames.txt

python3 title.py "$ASSETS/font.ttf" title.png

# music: the opening 20 s, soft fade in, long fade out, normalised for social
ffmpeg -y -loglevel error -i "$ASSETS/music.mp3" -t 20 \
  -af "afade=t=in:st=0:d=0.6,afade=t=out:st=16.8:d=3.2,loudnorm=I=-16:TP=-1.5:LRA=11" -ar 48000 music.wav

# title fades in at 16.9 s; picture fades from black at the start and to black at the very end
ffmpeg -y -loglevel error -i master.mp4 -loop 1 -i title.png -i music.wav -filter_complex \
  "[1:v]format=rgba,fade=t=in:st=16.9:d=1.4:alpha=1[t];\
   [0:v][t]overlay=0:0:shortest=1,fade=t=in:st=0:d=0.5,fade=t=out:st=19.4:d=0.6,format=yuv420p[v]" \
  -map "[v]" -map 2:a -c:v libx264 -preset slow -crf 15 -profile:v high -pix_fmt yuv420p \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
  -c:a aac -b:a 256k -movflags +faststart -t 20 "$OUT/joshuasol-first-light.mp4"

# stills for checking by eye
for s in 1.5 3.5 6 8 10.5 12 14 16 18 19.2; do
  ffmpeg -y -loglevel error -ss $s -i "$OUT/joshuasol-first-light.mp4" -frames:v 1 -q:v 3 "$OUT/check-${s}s.jpg"
done
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate -of compact "$OUT/joshuasol-first-light.mp4" | tee "$OUT/probe.txt"
