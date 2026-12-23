#!/usr/bin/env bash
# Free assets: Cormorant Garamond (OFL), Poly Haven studio HDRI (CC0),
# Kevin MacLeod "Gymnopedie No 1" (CC BY 4.0, credit in README).
set -euo pipefail
mkdir -p assets
get() { # url... -> first that answers 200
  local out=$1; shift
  for u in "$@"; do
    if curl -fsSL --retry 3 -m 120 -o "$out" "$u"; then echo "got $out from $u"; return 0; fi
  done
  echo "FAILED $out"; return 1
}
[ -s assets/font.ttf ] || get assets/font.ttf \
  "https://raw.githubusercontent.com/google/fonts/main/ofl/cormorantgaramond/CormorantGaramond%5Bwght%5D.ttf" \
  "https://raw.githubusercontent.com/google/fonts/main/ofl/cormorantgaramond/CormorantGaramond-Medium.ttf" \
  "https://raw.githubusercontent.com/google/fonts/main/ofl/cormorant/Cormorant%5Bwght%5D.ttf"
[ -s assets/studio.hdr ] || get assets/studio.hdr \
  "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/studio_small_09_2k.hdr" \
  "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/studio_small_08_2k.hdr"
if [ "${WITH_MUSIC:-0}" = 1 ]; then
  [ -s assets/music.mp3 ] || get assets/music.mp3 \
    "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Gymnopedie%20No%201.mp3"
fi
ls -la assets
