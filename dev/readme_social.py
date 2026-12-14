"""GitHub link preview (Settings -> Social preview): 1280x640, everything inside a 40px safe margin."""
import sys
from PIL import Image, ImageDraw
src = open("art.py", encoding="utf-8").read().split("banner(); parade()")[0]
exec(src)
W, H = 1280, 640
im = Image.new("RGBA", (W, H), PEACH)
d = ImageDraw.Draw(im)
for y in range(0, H, 32):  # soft checker like a picnic mat
    for x in range(0, W, 32):
        if (x // 32 + y // 32) % 2: d.rectangle((x, y, x + 31, y + 31), fill=(250, 212, 176))
c = card(W - 100, H - 100, r=40, border=8, shadow=12)
im.alpha_composite(c, (44, 44))
title = pixel_text("뭉치", 34, BROWN, 5)
im.alpha_composite(title, ((W - title.width) // 2, 96))
sub = pixel_text("바탕화면에서 함께 사는 작은 픽셀 친구들", 17, (122, 82, 54), 2)
im.alpha_composite(sub, ((W - sub.width) // 2, 96 + title.height + 20))
ground = H - 150
for x in range(110, W - 110, 26): d.rectangle((x, ground, x + 13, ground + 5), fill=SAND)
pets = []
for n in ORDER:
    f = trim(frames(n)[0]); pets.append(ring(up(f, zoom(n) * 2 - (1 if zoom(n) > 2 else 0)), 3))
scale = min(1.0, (W - 240) / (sum(p.width for p in pets) + 8 * 11))
if scale < 1: pets = [p.resize((int(p.width * scale), int(p.height * scale)), Image.NEAREST) for p in pets]
gap = (W - 240 - sum(p.width for p in pets)) / 11
x = 120
for p in pets:
    im.alpha_composite(p, (int(x), ground - p.height + 5)); x += p.width + gap
# a pill under the ground line
t = pixel_text("Windows 10 · 11   ·   무료   ·   Claude · ChatGPT · Gemini", 12, (255, 246, 229), 2)
pw, ph = t.width + 48, t.height + 24
px, py = (W - pw) // 2, ground + 34
d.rounded_rectangle((px + 4, py + 4, px + pw + 4, py + ph + 4), 22, fill=(60, 32, 16))
d.rounded_rectangle((px, py, px + pw, py + ph), 22, fill=BROWN)
im.alpha_composite(t, (px + 24, py + 12))
for (sx, sy, col) in [(250, 120, (224, 96, 90)), (990, 110, (242, 181, 58)), (1060, 200, (111, 138, 208)), (190, 220, (242, 181, 58))]:
    im.alpha_composite(pixel_text("★", 12, col, 4), (sx, sy))
im.convert("RGB").save(sys.argv[1], optimize=True)
print(im.size)
