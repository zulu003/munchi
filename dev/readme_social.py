"""GitHub link preview (Settings -> Social preview): 1280x640, everything inside a 40px safe margin.

python readme_social.py ../docs/readme/social-preview.png
Without Malgun Gothic (not on Windows) the lettering is kept from the picture already there; only the friends are redrawn."""
import os, sys
from PIL import Image, ImageDraw
from readme_art import BROWN, CREAM, ORDER, PEACH, SAND, card, frames, pixel_text, ring, trim, up, zoom

W, H = 1280, 640
GROUND = H - 150


def lettering():
    im = Image.new("RGBA", (W, H), PEACH)
    d = ImageDraw.Draw(im)
    for y in range(0, H, 32):  # soft checker like a picnic mat
        for x in range(0, W, 32):
            if (x // 32 + y // 32) % 2: d.rectangle((x, y, x + 31, y + 31), fill=(250, 212, 176))
    im.alpha_composite(card(W - 100, H - 100, r=40, border=8, shadow=12), (44, 44))
    title = pixel_text("뭉치", 34, BROWN, 5)
    im.alpha_composite(title, ((W - title.width) // 2, 96))
    sub = pixel_text("바탕화면에서 함께 사는 작은 픽셀 친구들", 17, (122, 82, 54), 2)
    im.alpha_composite(sub, ((W - sub.width) // 2, 96 + title.height + 20))
    # a pill under the ground line
    t = pixel_text("Windows 10 · 11   ·   무료   ·   Claude · ChatGPT · Gemini", 12, (255, 246, 229), 2)
    pw, ph = t.width + 48, t.height + 24
    px, py = (W - pw) // 2, GROUND + 34
    d.rounded_rectangle((px + 4, py + 4, px + pw + 4, py + ph + 4), 22, fill=(60, 32, 16))
    d.rounded_rectangle((px, py, px + pw, py + ph), 22, fill=BROWN)
    im.alpha_composite(t, (px + 24, py + 12))
    for (sx, sy, col) in [(250, 120, (224, 96, 90)), (990, 110, (242, 181, 58)), (1060, 200, (111, 138, 208)), (190, 220, (242, 181, 58))]:
        im.alpha_composite(pixel_text("★", 12, col, 4), (sx, sy))
    return im


out = sys.argv[1]
if os.path.exists("C:/Windows/Fonts/malgunbd.ttf"):
    im = lettering()
else:
    im = Image.open(out).convert("RGBA")
    ImageDraw.Draw(im).rectangle((60, 335, W - 72, GROUND + 14), fill=CREAM)
d = ImageDraw.Draw(im)
for x in range(84, W - 100, 26): d.rectangle((x, GROUND, x + 13, GROUND + 5), fill=SAND)
pets = [ring(up(trim(frames(n)[0]), zoom(n) * 2), 4) for n in ORDER]
gap = (W - 184 - sum(p.width for p in pets)) / (len(pets) - 1)
x = 88
for p in pets:
    im.alpha_composite(p, (int(x), GROUND - p.height + 6)); x += p.width + gap
im.convert("RGB").save(out, optimize=True)
print(im.size, "gap", round(gap))
