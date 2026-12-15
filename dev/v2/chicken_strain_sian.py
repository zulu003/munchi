"""The chicken struggling while it flaps down: two faces. python chicken_strain_sian.py <out>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
base = Image.open(os.path.expanduser("~/.claude/pixel-pet/skins/닭.png")).convert("RGBA").crop((0, 0, 19, 19))
A, B, D, E = (255, 255, 255, 255), (74, 48, 54, 255), (250, 246, 240, 255), (217, 204, 196, 255)
COL = {"A": A, "B": B, "C": (250, 246, 240, 255), "D": (255, 255, 255, 255), "E": E,
       "s": (120, 200, 255, 255), "S": (70, 150, 230, 255), "w": (235, 250, 255, 255),
       "p": (255, 140, 150, 255), "r": (232, 65, 79, 255), "R": (200, 40, 50, 255), "o": (255, 150, 60, 255),
       "g": (205, 205, 215, 255), "G": (160, 160, 175, 255), "k": (40, 30, 35, 255)}
def put(img, x, y, rows):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in COL and 0 <= x + i < img.width and 0 <= y + j < img.height:
                img.putpixel((x + i, y + j), COL[ch])
WING_UP = ["...AA", "..ABB", ".ABDB", "ABCCB", "ABCBA", ".AA.."]
WING_DOWN = [".AA..", "ABCBA", "ABCCB", ".ABDB", "..ABB", "...AA"]
OX, OY = 6, 7  # where the body sits on the bigger picture (room for wings, sweat, steam)
def body():
    b = base.copy()
    for y in range(10, 15):
        for x in range(5, 14):
            if b.getpixel((x, y))[:3] == E[:3]:
                b.putpixel((x, y), D)
    for x, y in [(8, 7), (9, 7), (8, 8), (9, 8), (13, 7), (14, 7), (13, 8), (14, 8)]:
        b.putpixel((x, y), D)  # the eyes go; new ones come below
    return b
def chicken(face, t):
    img = Image.new("RGBA", (31, 28), (0, 0, 0, 0))
    up = t % 2 == 0
    img.alpha_composite(body(), (OX, OY))
    if up:
        put(img, OX - 4, OY + 6, WING_UP); put(img, OX + 18, OY + 6, [r[::-1] for r in WING_UP])
    else:
        put(img, OX - 4, OY + 10, WING_DOWN); put(img, OX + 18, OY + 10, [r[::-1] for r in WING_DOWN])
    X, Y = OX, OY
    if face == "가":  # eyes squeezed shut > <, cheeks red
        put(img, X + 8, Y + 6, ["k.", ".k", "k."])
        put(img, X + 13, Y + 6, [".k", "k.", ".k"])
        put(img, X + 6, Y + 9, ["pp"]); put(img, X + 15, Y + 9, ["pp"])
    else:  # 나: eyes pressed into lines, brows up, beak open puffing
        put(img, X + 7, Y + 5, ["k..", ".k."]); put(img, X + 13, Y + 5, [".k.", "..k"][::-1][::-1])
        put(img, X + 7, Y + 7, ["kkk"]); put(img, X + 13, Y + 7, ["kkk"])
        put(img, X + 10, Y + 9, ["ooo", "kRk", ".o."])
        put(img, X + 6, Y + 9, ["pp"]); put(img, X + 16, Y + 9, ["p"])
    # cold sweat: a drop on the forehead and drops flying off
    put(img, X + 5, Y + 5, ["s", "S"])
    f = t % 4
    put(img, X + 19 + f // 2, Y + 3 + f, [".s", "sS", "SS"][: 3])
    put(img, X - 2 - f // 2, Y + 2 + f, ["s.", "Ss"])
    # heat: the comb glows and steam puffs rise off the head
    put(img, X + 7, Y + 1, ["RR..RR"])
    s = t % 3
    puff = [".gg.", "gwwg", "gwwG", ".GG."]
    put(img, X + 4, max(0, Y - 5 - s), puff)
    put(img, X + 12, max(0, Y - 6 - (s + 1) % 3), puff)
    put(img, X + 9, max(0, Y - 8 - (s + 2) % 3), [".g.", "gwG", ".G."])
    # hot head: a red glow across the forehead
    for x in range(X + 7, X + 16):
        if img.getpixel((x, Y + 5))[:3] == (250, 246, 240):
            img.putpixel((x, Y + 5), COL["p"])
    return img
Z = 7
font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 26)
small = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 19)
W, H = 520, 640
frames = []
for t in range(30):
    im = Image.new("RGB", (W * 2, H), (196, 214, 226)); d = ImageDraw.Draw(im)
    d.rectangle((0, H - 50, W * 2, H), fill=(60, 66, 78)); d.line((W, 0, W, H - 50), fill=(170, 190, 205), width=4)
    d.text((30, 20), "가. 질끈 감은 눈 > <", font=font, fill=(32, 32, 40))
    d.text((W + 30, 20), "나. 꾹 참는 눈, 헥헥 벌린 부리", font=font, fill=(32, 32, 40))
    d.text((30, 58), "식은땀 · 빨개진 볼 · 머리에서 김", font=small, fill=(90, 100, 120))
    d.text((W + 30, 58), "식은땀 · 빨개진 볼 · 머리에서 김", font=small, fill=(90, 100, 120))
    y = 100 + t * 12
    floor = H - 50 - 28 * Z
    for col, face in ((0, "가"), (1, "나")):
        pic = chicken(face, t).resize((31 * Z, 28 * Z), Image.NEAREST)
        im.paste(pic, (col * W + W // 2 - pic.width // 2, min(y, floor)), pic)
    frames.append(im)
frames[0].save(os.path.join(OUT, "닭-끙끙.gif"), save_all=True, append_images=frames[1:], duration=110, loop=0)
still = Image.new("RGB", (4 * 31 * 8 + 100, 28 * 8 + 40), (214, 228, 238))
for i, (face, t) in enumerate((("가", 0), ("가", 1), ("나", 0), ("나", 1))):
    pic = chicken(face, t).resize((31 * 8, 28 * 8), Image.NEAREST)
    still.paste(pic, (20 + i * (31 * 8 + 20) + (20 if i > 1 else 0), 20), pic)
still.save(os.path.join(OUT, "닭-끙끙-장면.png"))
print("saved")
