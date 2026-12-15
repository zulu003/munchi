"""The frisbee: thrown, Munchi runs, jumps, catches, brings it back. python frisbee_gif.py <out folder>"""
import math, os, sys
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
Z = 2  # everything is drawn at 2x
W, H, FLOOR = 520, 220, 180
font = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 11 * Z)
sheet = Image.open(os.path.expanduser("~/.claude/pixel-pet/skins/곰돌이.png")).convert("RGBA")
def outlined(fr):
    a = fr.split()[3]; out = Image.new("RGBA", fr.size, (0, 0, 0, 0))
    white = Image.new("RGBA", fr.size, (255, 255, 255, 255))
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        m = Image.new("L", fr.size, 0); m.paste(a, (dx, dy)); out.paste(white, (0, 0), m)
    out.alpha_composite(fr); return out
FR = [outlined(sheet.crop((i * 20, 0, i * 20 + 20, 20))).resize((20 * 3 * Z, 20 * 3 * Z), Image.NEAREST) for i in range(5)]
K, g, G, d = (58, 36, 24), (80, 190, 150), (150, 230, 200), (40, 130, 100)
SIDE = ["..KKKKKKKK..", ".KGGGGGGGGK.", "KggggggggggK", ".KKddddddKK."]
PAL = {"K": K, "g": g, "G": G, "d": d}
def disc(tilt=0):
    k = 3 * Z
    im = Image.new("RGBA", (len(SIDE[0]) * k, len(SIDE) * k), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    for j, row in enumerate(SIDE):
        for i, ch in enumerate(row):
            if ch in PAL: dr.rectangle((i * k, j * k, i * k + k - 1, j * k + k - 1), fill=PAL[ch])
    return im.rotate(tilt, resample=Image.NEAREST, expand=True)
def scene():
    im = Image.new("RGBA", (W * Z, H * Z), (196, 214, 226, 255)); dr = ImageDraw.Draw(im)
    dr.rectangle((0, FLOOR * Z, W * Z, H * Z), fill=(60, 66, 78))
    return im
def bubble(im, x, y, text):
    dr = ImageDraw.Draw(im); tw = dr.textlength(text, font=font)
    dr.rounded_rectangle((x * Z, y * Z, x * Z + tw + 20 * Z, y * Z + 24 * Z), 6 * Z, fill=(43, 37, 34))
    dr.text((x * Z + 10 * Z, y * Z + 4 * Z), text, font=font, fill=(244, 237, 232))
frames, BW = [], 60  # bear is 60 px wide
def put_bear(im, x, y, f, left=False):
    fr = FR[f].transpose(Image.FLIP_LEFT_RIGHT) if left else FR[f]
    im.alpha_composite(fr, (int(x * Z), int((y - 60) * Z)))
# 1. wind up: a hand throws from the left edge
start, land_x = (20, 110), 440
for t in range(8):
    im = scene(); put_bear(im, 70, FLOOR, 0)
    if t > 3: bubble(im, 60, 74, "던져 줘요!")
    im.alpha_composite(disc(10), (int(start[0] * Z), int(start[1] * Z))); frames.append(im)
# 2. flight (an arc, a little wobble) while Munchi runs after it
N = 26
path = []
for t in range(N):
    u = t / (N - 1)
    x = start[0] + (land_x - start[0]) * u
    y = start[1] - 50 * math.sin(math.pi * u * 0.9) + 40 * u
    path.append((x, y))
for t, (x, y) in enumerate(path):
    im = scene()
    for k in range(1, 4):  # a little trail
        if t - k * 2 >= 0:
            px, py = path[t - k * 2]
            ImageDraw.Draw(im).ellipse(((px + 18) * Z, (py + 6) * Z, (px + 22) * Z, (py + 10) * Z), fill=(230, 240, 248))
    bx = 70 + min(1, max(0, (t - 3) / (N - 9))) * 300
    jump = t >= N - 6
    by = FLOOR - (math.sin(math.pi * (t - (N - 6)) / 7) * 46 if jump else 0)
    put_bear(im, bx, by, 1 + (t // 2) % 4 if not jump else 2)
    if jump:  # the last bit: the frisbee comes right to Munchi's mouth
        q = (t - (N - 6)) / 5
        x, y = x + (bx + 40 - x) * q, y + (by - 34 - y) * q
    im.alpha_composite(disc(8 * math.sin(t * 0.9)), (int(x * Z), int(y * Z)))
    if t > N - 4:
        bubble(im, bx - 10, by - 92, "잡는다!")
    frames.append(im)
# 3. caught in the air, lands
caught_x = 70 + 300
for t in range(8):
    im = scene()
    by = FLOOR - max(0, math.sin(math.pi * (6 + t) / 7) * 46) if t < 2 else FLOOR
    put_bear(im, caught_x, by, 0)
    im.alpha_composite(disc(0), (int((caught_x + 40) * Z), int((by - 34) * Z)))
    bubble(im, caught_x - 40, by - 92, "나이스 캐치!")
    frames.append(im)
# 4. brings it back
for t in range(22):
    im = scene()
    bx = caught_x - 290 * t / 21
    put_bear(im, bx, FLOOR, 1 + (t // 2) % 4, left=True)
    im.alpha_composite(disc(0), (int((bx - 16) * Z), int((FLOOR - 34) * Z)))
    frames.append(im)
# 5. drops it at your feet
for t in range(14):
    im = scene(); bx = caught_x - 290
    put_bear(im, bx, FLOOR, 0, left=True)
    im.alpha_composite(disc(0), (int((bx - 40) * Z), int((FLOOR - 12) * Z)))
    bubble(im, bx - 30, FLOOR - 92, "또 던져 줘요~")
    frames.append(im)
rgb = [f.convert("RGB") for f in frames]
rgb[0].save(os.path.join(OUT, "원반-놀이.gif"), save_all=True, append_images=rgb[1:], duration=70, loop=0)
print(len(rgb), "frames")
