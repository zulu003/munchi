"""The penguin's own moves: three drafts. python penguin_sian.py <out>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
sheet = Image.open(os.path.expanduser("~/.claude/pixel-pet/skins/펭귄.png")).convert("RGBA")
N = 19
base = sheet.crop((0, 0, N, N))
A, B, D, E, F = (255, 255, 255, 255), (17, 17, 26, 255), (84, 110, 122, 255), (58, 79, 90, 255), (244, 246, 248, 255)
H, I = (255, 177, 0, 255), (224, 138, 0, 255)
FISH, FISH2 = (106, 180, 232, 255), (60, 130, 200, 255)
PINK = (255, 150, 170, 255)
EMPTY = (0, 0, 0, 0)
COL = {"A": A, "B": B, "D": D, "E": E, "F": F, "f": FISH, "g": FISH2, "H": H}
def put(img, x, y, rows):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in COL and 0 <= x + i < img.width and 0 <= y + j < img.height:
                img.putpixel((x + i, y + j), COL[ch])
PAD = 4
def canvas():
    return Image.new("RGBA", (N + 2 * PAD, N + 8), (0, 0, 0, 0))
TOP = 8
# ----- 가. 뒤뚱뒤뚱: the whole body rocks from foot to foot (tipped a few degrees each way), a little bob in the middle
LEAN = [-4, 0, 4, 0]  # with the walking pictures' own steps: tip toward the foot that is down
WALK = [sheet.crop((i * N, 0, i * N + N, N)) for i in range(1, sheet.width // N)]
def waddle(t):
    img = canvas()
    k = (t // 3) % len(LEAN)
    big = canvas()
    big.alpha_composite(WALK[k % len(WALK)], (PAD, TOP))
    img.alpha_composite(big.rotate(LEAN[k], resample=Image.NEAREST, center=(PAD + N / 2, TOP + N - 0.5)))
    return img
# ----- 나. 파닥파닥: happy, flippers out at both sides, beating fast
FLIP_UP = ["..AA", ".ABB", "ABDB", "ABDB", "ABB.", ".AA."]
FLIP_DOWN = [".AA.", "ABBA", "ABDB", "ABDB", ".ABB", "..AA"]
def flap(t):
    img = canvas()
    img.alpha_composite(base, (PAD, TOP))
    up = (t // 2) % 2 == 0
    art = FLIP_UP if up else FLIP_DOWN
    y = TOP + (6 if up else 9)
    put(img, PAD - 3, y, art)
    put(img, PAD + N - 1, y, [r[::-1] for r in art])
    for x, yy in ((7, 7), (8, 7), (12, 7), (13, 7), (7, 8), (8, 8), (12, 8), (13, 8)):
        img.putpixel((x + PAD, yy + TOP), F)
    for x, yy in ((7, 8), (8, 7), (9, 8), (12, 8), (13, 7), (14, 8)):  # ^ ^ eyes
        img.putpixel((x + PAD, yy + TOP), B)
    img.putpixel((6 + PAD, 10 + TOP), PINK); img.putpixel((15 + PAD, 10 + TOP), PINK)
    hop = 1 if (t // 6) % 2 else 0
    if hop:
        img2 = canvas(); img2.alpha_composite(img, (0, -1)); img = img2
    return img
# ----- 다. 물고기 냠: tosses a little fish up and gulps it
FISH_ART = [".ff.f", "fffgf", ".ff.f"]
def fish(t):
    img = canvas()
    k = t % 24
    pic = base.copy()
    if k >= 16:  # gulped: happy eyes, puffed cheeks
        for x, y in ((7, 7), (8, 7), (12, 7), (13, 7), (7, 8), (8, 8), (12, 8), (13, 8)):
            pic.putpixel((x, y), F)
        for x, y in ((7, 8), (8, 7), (9, 8), (12, 8), (13, 7), (14, 8)):
            pic.putpixel((x, y), B)
        pic.putpixel((6, 10), PINK); pic.putpixel((15, 10), PINK)
    elif 4 <= k < 16:  # looking up at it
        for x, y in ((8, 8), (13, 8)):
            pic.putpixel((x, y), F)
        for x, y in ((8, 7), (13, 7)):
            pic.putpixel((x, y), (0, 0, 0, 255))
    img.alpha_composite(pic, (PAD, TOP))
    if k < 16:
        # up and down over the beak
        ys = [8, 6, 4, 2, 1, 0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
        put(img, PAD + 8, TOP - 8 + ys[k], FISH_ART if k % 4 < 2 else [r[::-1] for r in FISH_ART])
    return img
# ----- 라. 들어 올리면: up in the air, flippers going like mad, so happy
SPARK = ["..A..", ".AHA.", "AHHHA", ".AHA.", "..A.."]
def held(t):
    img = flap(t * 2)
    shake = 1 if t % 2 else -1
    out = canvas(); out.alpha_composite(img, (shake, 0))
    if (t // 3) % 2:
        put(out, 1, 1, SPARK); put(out, N + 2 * PAD - 6, 3, SPARK)
    return out
Z = 7
font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 24)
small = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 17)
W, H2 = 330, 360
titles = [("가. 뒤뚱뒤뚱", "몸 전체가 발에서 발로 흔들"),
          ("나. 파닥파닥", "신나면 날개 펴고 파닥, 깡총"),
          ("다. 물고기 냠", "물고기를 던졌다 꿀꺽"),
          ("라. 들어 올리면", "하늘이다! 신나서 마구 파닥")]
frames = []
for t in range(48):
    im = Image.new("RGB", (W * 4, H2), (214, 228, 238)); d = ImageDraw.Draw(im)
    d.rectangle((0, H2 - 40, W * 4, H2), fill=(60, 66, 78))
    for i, (a, b) in enumerate(titles):
        if i:
            d.line((W * i, 0, W * i, H2 - 40), fill=(180, 196, 210), width=3)
        d.text((W * i + 20, 14), a, font=font, fill=(32, 32, 40))
        d.text((W * i + 20, 48), b, font=small, fill=(90, 100, 120))
    for i, pic in enumerate((waddle(t), flap(t), fish(t), held(t))):
        big = pic.resize((pic.width * Z, pic.height * Z), Image.NEAREST)
        x = W * i + W // 2 - big.width // 2
        y = H2 - 40 - big.height
        if i == 0:
            x += (t * 2) % 100 - 50
        if i == 3:
            y = 70 + (t % 4 in (1, 2)) * 4
            d.text((W * 3 + W // 2 + 60, 100), "와아~ 하늘이다!", font=small, fill=(40, 90, 160))
        im.paste(big, (x, y), big)
    if t % 24 >= 16:
        d.text((W * 2 + W // 2 + 70, H2 - 170), "꿀꺽!", font=small, fill=(40, 90, 160))
    frames.append(im)
frames[0].save(os.path.join(OUT, "펭귄-시안.gif"), save_all=True, append_images=frames[1:], duration=110, loop=0)
still = Image.new("RGB", (10 * 27 * 6 + 220, (N + 8) * 6 + 30), (214, 228, 238))
x = 10
for pic in (waddle(0), waddle(3), waddle(6), waddle(9), flap(0), flap(2), fish(9), fish(18), held(0), held(3)):
    big = pic.resize((pic.width * 6, pic.height * 6), Image.NEAREST)
    still.paste(big, (x, 15), big); x += big.width + 20
still.save(os.path.join(OUT, "펭귄-시안-장면.png"))
print("saved")
