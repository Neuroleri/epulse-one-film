#!/usr/bin/env bash
# Music: Kevin MacLeod "Inspired" (incompetech.com), CC BY 4.0, credit in README.
set -euo pipefail
mkdir -p assets
[ -s assets/music.mp3 ] || curl -fsSL --retry 3 -m 120 -o assets/music.mp3 \
  "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Inspired.mp3"
ls -la assets
