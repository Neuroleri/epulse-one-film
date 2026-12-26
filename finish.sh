#!/usr/bin/env bash
# Joins the rendered segments, fades to the end card and adds the music.
#   bash finish.sh parts/ assets/ final/
set -euo pipefail
SEGS=$1; ASSETS=$2; OUT=$3
mkdir -p "$OUT"
ls "$SEGS"/seg-*.mp4 | sort | sed "s|^|file '$(pwd)/|; s|$|'|" > list.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i list.txt -c copy master.mp4
echo "frames: $(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 master.mp4)"

# music: first 20 s, short fade in, fade out under the end card, social loudness
ffmpeg -y -loglevel error -i "$ASSETS/music.mp3" -t 20 \
  -af "afade=t=in:st=0:d=0.3,afade=t=out:st=17.6:d=2.4,loudnorm=I=-16:TP=-1.5:LRA=11" -ar 48000 music.wav
ffmpeg -hide_banner -i music.wav -af ebur128 -f null - 2>&1 | grep -E "^\s+I:" | head -1 || true

# end card fades in over the gate shot at 16 s and holds for the rest
ffmpeg -y -loglevel error -i master.mp4 -loop 1 -i card/endcard.png -i music.wav -filter_complex \
  "[0:v]scale=in_color_matrix=bt709:in_range=tv,format=gbrp,tpad=stop_mode=clone:stop_duration=5[b];[1:v]fps=24,format=gbrap,fade=t=in:st=16:d=0.6:alpha=1[c];[b][c]overlay=0:0:format=gbrp,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v]" \
  -map "[v]" -map 2:a -c:v libx264 -preset slow -crf 15 -profile:v high -pix_fmt yuv420p \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
  -c:a aac -b:a 256k -movflags +faststart -t 20 "$OUT/epulse-one-film.mp4"

for s in 1 2.4 3 5 6 8 9.8 10.6 11 11.8 12.7 13.5 15 16.3 18 19.5; do
  ffmpeg -y -loglevel error -ss $s -i "$OUT/epulse-one-film.mp4" -frames:v 1 -q:v 3 "$OUT/check-${s}s.jpg"
done
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate -of compact "$OUT/epulse-one-film.mp4" | tee "$OUT/probe.txt"
