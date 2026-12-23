# joshuasol "First Light"

A 20 second, 16:9 (1920 x 1080, 24 fps) 3D film for the joshuasol perfume. No voice.

## Concept

"Sol" is the sun. The bottle sits in darkness and the first light of the day finds it:

| Time | Shot |
| --- | --- |
| 0 to 4 s | Macro on the shoulder. A line of dawn light climbs the glass edge. |
| 4 to 8.5 s | Slow track at liquid height. Backlight turns the perfume gold; the gold-foil JOSHUASOL print passes through focus. |
| 8.5 to 12.5 s | Close orbit of the cap, a polished gold sphere (the sun). |
| 12.5 to 20 s | Hero on black lacquer. A sun disc rises behind the bottle and fills it with gold. Title fades in. |

The bottle is an original design: a thick-walled rectangular glass block, amber perfume, gold collar,
gold sphere cap.

## How it is made

- `scene.py` builds the whole scene in Blender 4.2 (Cycles path tracing) and renders given frames.
- `.github/workflows/render.yml` renders on GitHub Actions (this laptop has no GPU):
  `mode=stills` renders a few key frames to judge the look; `mode=film` renders all 480 frames in
  parallel chunks and `finish.sh` joins them, adds the title (`title.py`) and the music.
- `fetch.sh` downloads the free assets.

## Credits (required by the licences)

- Music: "Gymnopedie No 1" by Kevin MacLeod (incompetech.com),
  licensed under Creative Commons: By Attribution 4.0 License
  (http://creativecommons.org/licenses/by/4.0/). Put this line in the post caption or description.
- Studio HDRI: Poly Haven (CC0, no credit needed).
- Font: Cormorant Garamond (SIL Open Font License).
