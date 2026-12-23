# Epulse One "One basket" (20 s film)

A 20 second, 16:9 (1920 x 1080, 24 fps) 3D motion film for Epulse One. No voice.
(Started as a perfume brief by mistake; the founder corrected it on 2026-12-23: it is an ad for
Epulse One. Nothing of the perfume version is used.)

## Story

| Time | Shot |
| --- | --- |
| 0 to 2 s | Warm paper studio. The coral Epulse ring draws itself on a round plinth, the bead leading. |
| 2 to 6 s | A food bowl with a coral lid drops into the ring and settles. |
| 6 to 10 s | A rice sack and an oil bottle drop in (groceries amber). |
| 10 to 13 s | A power bank drops in (shop green). |
| 13 to 16.5 s | A coral paper bag with the ring-and-bead mark lands; everything hops into it; it lifts away while the bead laps the ring. |
| 16.5 to 18 s | Cut: the bag lands in front of a gate. Delivered. |
| 18 to 20 s | End card: the mark, e.one, one plain line, Google Play / App Store / epulse.ng/one. |

Evergreen like the promo images: no prices, no delivery fee, no hours, nothing about where we buy.

## Look

Soft matte 3D in One's palette: paper #f4f4f1, coral #e4643f, groceries amber #d08c07,
shop green #45982f, ink. No borders, no glow, no purple. Every object is modelled by `scene.py`.

## How it is made

- `scene.py` builds the whole scene in Blender 4.2 and renders the frames it is given (Cycles).
- `.github/workflows/render.yml` renders on GitHub Actions (the laptop has no GPU):
  `mode=stills` renders a few key frames to judge the look; `mode=film` renders all 480 frames in
  parallel chunks and `finish.sh` joins them, fades in `card/endcard.png` and adds the music.
- `card/endcard.html` is made from the promo kit (`../one/promo/kit/kit.css`) and rendered to
  `card/endcard.png` with Chrome.

## Credits (required by the licence)

Music: "Inspired" by Kevin MacLeod (incompetech.com), licensed under Creative Commons:
By Attribution 4.0 License (http://creativecommons.org/licenses/by/4.0/).
Put this line in the post caption or description wherever the film is posted.
