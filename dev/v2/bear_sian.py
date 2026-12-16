"""The bear's own moves: three drafts. python bear_sian.py <out>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
sheet = Image.open(os.path.expanduser("~/.claude/pixel-pet/skins/곰돌이.png")).convert("RGBA")
N = 20
base = sheet.crop((0, 0, N, N))
PAL = {"A": (255, 255, 255, 255), "B": (95, 50, 30, 255), "C": (181, 114, 83, 255), "D": (135, 77, 50, 255),
       "E": (71, 35, 18, 255), "F": (0, 0, 0, 255), "G": (160, 96, 66, 255), "H": (209, 140, 107, 255),
       "R": (150, 40, 55, 255), "T": (240, 110, 140, 255), "J": (130, 75, 20, 255), "Y": (245, 175, 40, 255),
       "O": (255, 232, 150, 255), "K": (255, 214, 90, 255), "W": (120, 190, 240, 255), "P": (245, 150, 160, 255)}
EMPTY = (0, 0, 0, 0)
PADL, PADR, PADT = 9, 4, 4
def canvas():
    return Image.new("RGBA", (PADL + N + PADR, PADT + N), EMPTY)
def put(img, x, y, rows):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in PAL and 0 <= PADL + x + i < img.width and 0 <= PADT + y + j < img.height:
                img.putpixel((PADL + x + i, PADT + y + j), PAL[ch])
def bear(pic=None):
    img = canvas(); img.alpha_composite(pic or base, (PADL, PADT)); return img
def happy_eyes(img):
    for ex in (8, 13):  # ^ ^
        put(img, ex - 1, 8, ["CCCC", "CCCC"])
        put(img, ex - 1, 8, [".EE.", "E..E"])
def shut_eyes(img):  # > <, squeezed
    put(img, 7, 8, ["CCCC", "CCCC"]); put(img, 12, 8, ["CCCC", "CCCC"])
    put(img, 7, 8, ["EE..", "..EE"]); put(img, 12, 8, ["..EE", "EE.."])
def cheeks(img):
    put(img, 6, 10, ["P"]); put(img, 15, 10, ["P"])
def mouth(img, size):
    put(img, 10, 10, [["EE"], ["EEE", "ERE"], ["EEE", "ERE", "ETE"], [".EE.", "ERRE", "ERRE", "ETTE"]][size] if size < 4 else [])
PAW = [".EE.", "EHHE", "EHHE", ".EE."]
GOLD_PAW = [".EE.", "EYYE", "EHHE", ".EE."]
NO_PAW = ["CC", "DD"]
def arm(img, x0, y0, x1, y1):
    """A fat furry arm from the shoulder to the paw."""
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(n + 1):
        x = round(x0 + (x1 - x0) * i / n); y = round(y0 + (y1 - y0) * i / n)
        put(img, x, y, ["CC", "DD"])
POT = ["..JJJ..", ".JKKKJ.", "JYYYYYJ", "JYOOOYJ", "JYOOOYJ", "JYYYYYJ", ".JJJJJ."]
# ----- 가. 꿀단지 냠냠
def honey(t):
    k = t % 24
    img = bear()
    put(img, -8, 12, POT)
    if k < 4:
        return img
    put(img, 5, 14, NO_PAW)
    if k < 6:  # reaching over
        arm(img, 4, 14, 1, 13); put(img, -1, 12, PAW)
    elif k < 8:  # paw in the pot
        arm(img, 4, 14, -2, 12); put(img, -6, 10, GOLD_PAW); put(img, -8, 14, POT[2:])
    elif k < 10:  # up it comes, dripping
        arm(img, 4, 14, 3, 12); put(img, 2, 9, GOLD_PAW); put(img, 3, 13, ["Y"])
    elif k < 18:  # at its mouth: lick lick
        happy_eyes(img); cheeks(img)
        mouth(img, 2 if k % 2 else 1)
        arm(img, 4, 14, 5, 13); put(img, 6 + (k % 2), 10, GOLD_PAW)
    else:
        happy_eyes(img); cheeks(img)
        put(img, 3, 13, PAW)
        put(img, 10, 10, ["EE", ".Y"])  # honey on its chin
    return img
# ----- 나. 배 통통
def belly(t):
    k = t % 16
    img = bear()
    happy_eyes(img); cheeks(img)
    put(img, 10, 10, ["EE"] if k % 8 < 4 else [".E", "E."])
    put(img, 5, 14, NO_PAW)
    left = k % 4 < 2
    put(img, 6 if left else 3, 13, PAW)
    put(img, 11 if not left else 14, 13, PAW)
    side = 3 if left else 16
    if k % 2 == 0:  # little 통! marks
        put(img, side - 1 if left else side, 13, ["K.", ".K"] if left else [".K", "K."])
    return img
# ----- 다. 기지개 하품
def stretch_tall(pic, extra):
    g = [[pic.getpixel((x, y)) for x in range(N)] for y in range(N)]
    rows = list(range(N))
    for _ in range(extra):
        rows.insert(rows.index(13), 13)
    rows = rows[extra:]
    out = Image.new("RGBA", (N, N), EMPTY)
    for y, r in enumerate(rows):
        for x in range(N):
            out.putpixel((x, y), g[r][x])
    return out
def yawn(t):
    k = t % 28
    tall = [0, 0, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 1, 1] + [0] * 14
    img = bear(stretch_tall(base, tall[k]))
    up = -tall[k]
    shift = lambda rows: rows
    if 2 <= k < 12:  # eyes squeezed, mouth opening wide: 하아암~
        tmp = bear(); tmp = canvas()
        layer = canvas(); layer.alpha_composite(img)
        shut_eyes_at(img, up)
        size = [1, 1, 2, 2, 3, 3, 3, 3, 2, 1][k - 2]
        put(img, 10, 10 + up, [["EE"], ["EEE", "ERE"], ["EEE", "ERE", "ETE"], [".EE.", "ERRE", "ERRE", "ETTE"]][size])
        if k >= 6:
            put(img, 6, 9 + up, ["W"])  # a little tear
    elif 12 <= k < 20:  # sleepy eyes, smacking its lips: 쩝쩝
        put(img, 7, 8, ["CCCC", "CCCC"]); put(img, 12, 8, ["CCCC", "CCCC"])
        put(img, 7, 9, ["EEE"]); put(img, 12, 9, ["EEE"])
        put(img, 10, 10, ["EE"] if k % 2 else [".E", "E."])
    elif 20 <= k < 24:
        happy_eyes(img)
    return img
def shut_eyes_at(img, up):
    put(img, 7, 8 + up, ["CCCC", "CCCC"]); put(img, 12, 8 + up, ["CCCC", "CCCC"])
    put(img, 7, 8 + up, ["EE..", "..EE"]); put(img, 12, 8 + up, ["..EE", "EE.."])
Z = 7
font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 24)
small = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 17)
W, H2 = 360, 330
titles = [("가. 꿀단지 냠냠", "앞발로 꿀을 찍어 쪽쪽"),
          ("나. 배 통통", "배부르면 배를 통통 두드려요"),
          ("다. 기지개 하품", "쭉 늘어나며 하아암~, 눈 비비기")]
frames = []
for t in range(56):
    im = Image.new("RGB", (W * 3, H2), (214, 228, 238)); d = ImageDraw.Draw(im)
    d.rectangle((0, H2 - 40, W * 3, H2), fill=(60, 66, 78))
    for i, (a, b) in enumerate(titles):
        if i:
            d.line((W * i, 0, W * i, H2 - 40), fill=(180, 196, 210), width=3)
        d.text((W * i + 20, 14), a, font=font, fill=(32, 32, 40))
        d.text((W * i + 20, 48), b, font=small, fill=(90, 100, 120))
    for i, pic in enumerate((honey(t), belly(t), yawn(t))):
        big = pic.resize((pic.width * Z, pic.height * Z), Image.NEAREST)
        im.paste(big, (W * i + W // 2 - (PADL + N // 2) * Z, H2 - 40 - big.height), big)
    if 10 <= t % 24 < 18:
        d.text((W // 2 + 40, 100), "츄릅~", font=small, fill=(190, 120, 20))
    if t % 16 < 12:
        d.text((W + W // 2 + 50, 100), "통통~ 배부르다", font=small, fill=(150, 90, 50))
    if 4 <= t % 28 < 12:
        d.text((2 * W + W // 2 + 40, 100), "하아암~", font=small, fill=(90, 100, 140))
    frames.append(im)
frames[0].save(os.path.join(OUT, "곰-시안.gif"), save_all=True, append_images=frames[1:], duration=120, loop=0)
pics = [honey(4), honey(6), honey(8), honey(12), honey(19), belly(0), belly(2), yawn(8), yawn(14), yawn(21)]
still = Image.new("RGB", (sum(p.width for p in pics) * 8 + 160, (PADT + N) * 8 + 20), (214, 228, 238))
x = 10
for pic in pics:
    big = pic.resize((pic.width * 8, pic.height * 8), Image.NEAREST)
    still.paste(big, (x, 10), big); x += big.width + 20
still.save(os.path.join(OUT, "곰-시안-장면.png"))
print("saved")
