"""The new bear's own moves (2026-12-16), drawn on the new 25-dot bear: honey pot, belly pat, stretch-and-yawn.
    python bear_moves_sian.py <out folder>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
SK = os.path.expanduser("~/.claude/pixel-pet/skins")
N = 25
base = Image.open(os.path.join(SK, "곰돌이.png")).convert("RGBA").crop((0, 0, N, N))
PAL = {"A": (255, 255, 255), "B": (96, 56, 24), "D": (222, 160, 78), "E": (186, 122, 52), "C": (244, 196, 118),
       "H": (252, 232, 188), "N": (80, 44, 22), "P": (246, 140, 126), "G": (0, 0, 0),
       "R": (150, 40, 55), "T": (240, 110, 140), "W": (120, 190, 240),
       "J": (130, 75, 20), "Y": (245, 175, 40), "O": (255, 232, 150), "K": (255, 214, 90)}
PADL, PADR, PADT = 4, 10, 4
def canvas():
    return Image.new("RGBA", (PADL + N + PADR, PADT + N), (0, 0, 0, 0))
def put(img, x, y, rows):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in PAL and 0 <= PADL + x + i < img.width and 0 <= PADT + y + j < img.height:
                img.putpixel((PADL + x + i, PADT + y + j), PAL[ch] + (255,))
def bear(pic=None):
    img = canvas(); img.alpha_composite(pic or base, (PADL, PADT)); return img
# the face, on the standing frame: eyes at x 12-13 and 18-19 (rows 11-12), nose 15-16 on row 13, snout cream rows 13-15
def clear_eyes(img, up=0):
    put(img, 11, 11 + up, ["DDDD", "DDDD"]); put(img, 17, 11 + up, ["DDDD", "DDDD"])
def happy_eyes(img, up=0):  # ^ ^
    clear_eyes(img, up)
    put(img, 11, 11 + up, [".GG.", "G..G"]); put(img, 17, 11 + up, [".GG.", "G..G"])
def squeeze_eyes(img, up=0):  # > <
    clear_eyes(img, up)
    put(img, 11, 11 + up, ["GG..", "..GG"]); put(img, 17, 11 + up, ["..GG", "GG.."])
def sleepy_eyes(img, up=0):  # - -
    clear_eyes(img, up)
    put(img, 11, 12 + up, ["GGG"]); put(img, 18, 12 + up, ["GGG"])
MOUTHS = [["B..B", ".BB."], ["B..B", ".TT."], ["BRRB", ".BB."], [".RR.", "BRRB", "BTTB", ".BB."], [".RR.", "BRRB", "BRRB", "BTTB", ".BB."]]  # a little ω under the nose; then open
def mouth(img, size, up=0):
    put(img, 14, 14 + up, MOUTHS[size])
PAW = ["EDDE", "DDDD", "BHHB", ".BB."]  # fur on fur: the underside and a cream pad show it
GOLD_PAW = ["EYYE", "DYYD", "BHHB", ".BB."]
def arm(img, x0, y0, x1, y1):
    """a fat furry arm from the shoulder to the paw"""
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(n + 1):
        x = round(x0 + (x1 - x0) * i / n); y = round(y0 + (y1 - y0) * i / n)
        put(img, x, y, ["DD", "EE"])
def no_paws(img):  # the two paw marks on the tummy go: the paws are busy
    put(img, 9, 17, ["D"]); put(img, 18, 17, ["D"])
POT = ["..JJJJ..", ".JKKKKJ.", "JYYYYYYJ", "JYOOOOYJ", "JYOOOOYJ", "JYYYYYYJ", ".JJJJJJ."]
# ----- 가. 꿀단지 냠냠: the pot in front of it, paw in, paw to its mouth, lick lick
def honey(t):
    k = t % 26
    img = bear()
    put(img, 22, 16, POT)
    if k < 4:
        return img
    no_paws(img)
    if k < 6:  # reaching over
        arm(img, 18, 17, 21, 15); put(img, 21, 13, PAW)
    elif k < 9:  # paw in the pot
        arm(img, 18, 17, 22, 16); put(img, 23, 14, GOLD_PAW); put(img, 22, 18, POT[2:])
    elif k < 11:  # up it comes, dripping
        arm(img, 18, 17, 19, 15); put(img, 19, 12, GOLD_PAW); put(img, 20, 16, ["Y"])
    elif k < 19:  # at its mouth: lick lick
        happy_eyes(img)
        mouth(img, 1 if k % 2 else 0)
        arm(img, 18, 17, 18, 15); put(img, 18 + (k % 2), 13, GOLD_PAW)
    else:  # all gone: happy, a drop of honey on its chin
        happy_eyes(img); mouth(img, 0)
        put(img, 16, 15, ["Y"])
    return img
# ----- 나. 배 통통: full up, both paws pat the tummy in turn
def belly(t):
    k = t % 16
    img = bear()
    happy_eyes(img)
    mouth(img, 0 if k % 8 < 4 else 1)
    no_paws(img)
    left = k % 4 < 2
    put(img, 11 if left else 9, 16 if left else 15, PAW)
    put(img, 15 if not left else 17, 16 if not left else 15, PAW)
    if k % 2 == 0:  # little 통! marks by the paw that lands
        put(img, 7, 19, ["K.", ".K"]) if left else put(img, 21, 19, [".K", "K."])
    return img
# ----- 다. 기지개 하품: grows tall, eyes squeezed, mouth wide, a tear; then sleepy eyes and smacking lips
def stretch_tall(pic, extra):
    g = [[pic.getpixel((x, y)) for x in range(N)] for y in range(N)]
    rows = list(range(N))
    for _ in range(extra):
        rows.insert(rows.index(16), 16)
    rows = rows[extra:]
    out = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    for y, r in enumerate(rows):
        for x in range(N):
            out.putpixel((x, y), g[r][x])
    return out
def yawn(t):
    k = t % 28
    tall = [0, 0, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 1, 1] + [0] * 14
    up = -tall[k]
    img = bear(stretch_tall(base, tall[k]))
    if 2 <= k < 12:
        squeeze_eyes(img, up)
        mouth(img, [2, 2, 3, 3, 4, 4, 4, 4, 3, 2][k - 2], up)
        if k >= 6:
            put(img, 10, 13 + up, ["W"])  # a little tear
    elif 12 <= k < 20:  # sleepy eyes, smacking its lips
        sleepy_eyes(img)
        mouth(img, 0 if k % 2 else 1)
    elif 20 <= k < 24:
        happy_eyes(img)
    return img
if __name__ == "__main__":
    Z = 7
    font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 24)
    small = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 17)
    W, H2 = 360, 330
    titles = [("가. 꿀단지 냠냠", "앞발로 꿀을 찍어 쪽쪽"), ("나. 배 통통", "배부르면 배를 통통 두드려요"),
              ("다. 기지개 하품", "쭉 늘어나며 하아암~")]
    frames = []
    for t in range(56):
        im = Image.new("RGB", (W * 3, H2), (255, 248, 236)); d = ImageDraw.Draw(im)
        d.rectangle((0, H2 - 30, W * 3, H2), fill=(225, 205, 175))
        for i, (a, b) in enumerate(titles):
            if i:
                d.line((W * i, 0, W * i, H2 - 30), fill=(230, 215, 195), width=3)
            d.text((W * i + 20, 14), a, font=font, fill=(90, 55, 30))
            d.text((W * i + 20, 48), b, font=small, fill=(140, 100, 70))
        for i, pic in enumerate((honey(t), belly(t), yawn(t))):
            big = pic.resize((pic.width * Z, pic.height * Z), Image.NEAREST)
            im.paste(big, (W * i + W // 2 - (PADL + N // 2) * Z, H2 - 30 - big.height + 7), big)
        if 11 <= t % 26 < 19:
            d.text((W // 2 + 60, 90), "츄릅~", font=small, fill=(190, 120, 20))
        if t % 16 < 12:
            d.text((W + W // 2 + 30, 90), "통통~ 배부르다", font=small, fill=(150, 90, 50))
        if 4 <= t % 28 < 12:
            d.text((2 * W + W // 2 + 40, 90), "하아암~", font=small, fill=(90, 100, 140))
        frames.append(im)
    frames[0].save(os.path.join(OUT, "새곰-동작-시안.gif"), save_all=True, append_images=frames[1:], duration=120, loop=0)
    pics = [honey(5), honey(7), honey(9), honey(13), honey(20), belly(0), belly(2), yawn(7), yawn(14)]
    still = Image.new("RGB", (len(pics) * (canvas().width * 6 + 10) + 10, canvas().height * 6 + 20), (255, 248, 236))
    x = 10
    for pic in pics:
        big = pic.resize((pic.width * 6, pic.height * 6), Image.NEAREST)
        still.paste(big, (x, 10), big); x += big.width + 10
    still.save(os.path.join(OUT, "새곰-동작-장면.png"))
    print("saved")

# ----- the pictures the pet uses (25x25 frames): the pot sits right in front of the bear, inside its own frame
def honey_in(t):
    k = t
    img = bear()
    px, py = 16, 17
    put(img, px, py, POT)
    if k < 3:
        return img
    no_paws(img)
    if k < 5:  # reaching over the pot
        arm(img, 17, 16, 18, 14); put(img, 18, 12, PAW)
    elif k < 8:  # paw in the honey
        put(img, 18, 15, GOLD_PAW); put(img, px, py + 2, POT[2:])
    elif k < 10:  # up it comes, dripping
        put(img, 18, 12, GOLD_PAW); put(img, 19, 16, ["Y"])
    elif k < 18:  # at its mouth: lick lick
        happy_eyes(img)
        mouth(img, 1 if k % 2 else 0)
        put(img, 18 + (k % 2), 13, GOLD_PAW)
    else:  # all gone: happy, a drop of honey on its chin
        happy_eyes(img); mouth(img, 0)
        put(img, 16, 16, ["Y"])
    return img
def frame(pic):
    return pic.crop((PADL, PADT, PADL + N, PADT + N))
def act_sheets():
    """name -> sheet: honey (20 frames, once), pat (16, round and round), yawn (24, once)"""
    out = {}
    for name, fn, n in (("honey", honey_in, 20), ("pat", belly, 16), ("yawn", yawn, 24)):
        s = Image.new("RGBA", (N * n, N), (0, 0, 0, 0))
        for i in range(n):
            s.alpha_composite(frame(fn(i)), (i * N, 0))
        out[name] = s
    return out
