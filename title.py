# End title as a transparent 1920x1080 PNG with real letter spacing (ffmpeg drawtext has none).
#   python3 title.py assets/font.ttf title.png
import sys
from PIL import Image, ImageDraw, ImageFont

font_path, out = sys.argv[1], sys.argv[2]
W, H = 1920, 1080
IVORY = (240, 230, 214, 255)
img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(img)

def face(size, weight):
    f = ImageFont.truetype(font_path, size)
    try: f.set_variation_by_axes([weight])
    except Exception: pass
    return f

def tracked(text, f, tracking, y):
    widths = [d.textlength(ch, font=f) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    x = (W - total) / 2
    for ch, w in zip(text, widths):
        d.text((x, y), ch, font=f, fill=IVORY)
        x += w + tracking

tracked('JOSHUASOL', face(62, 500), 30, 900)
tracked('EAU DE PARFUM', face(19, 500), 11, 990)
img.save(out)
