"""The frog's own moves: three drafts. python frog_sian.py <out>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
sheet = Image.open(os.path.expanduser("~/.claude/pixel-pet/skins/개구리.png")).convert("RGBA")
N = 24
base = sheet.crop((0, 0, N, N))
A, B, C, D, F, G = (255, 255, 255, 255), (32, 47, 17, 255), (165, 211, 63, 255), (106, 190, 48, 255), (75, 105, 47, 255), (16, 24, 8, 255)
T, T2 = (240, 110, 140, 255), (200, 70, 100, 255)
S, S2 = (232, 245, 176, 255), (200, 225, 130, 255)
FLY, WING = (40, 40, 50, 255), (150, 175, 215, 255)
EMPTY = (0, 0, 0, 0)
PADL, PADR, PADT = 2, 14, 6
def canvas():
    return Image.new("RGBA", (PADL + N + PADR, PADT + N), EMPTY)
def put(img, x, y, rows, pal):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in pal and 0 <= x + i < img.width and 0 <= y + j < img.height:
                img.putpixel((x + i, y + j), pal[ch])
R = (110, 30, 50, 255)  # inside the mouth
# A frog's mouth is wide: a grin from cheek to cheek that opens downward
MOUTH = {0: None,
         1: [".GGGGGG.", "..GRRG.."],                          # just open
         2: [".GGGGGG.", "GRRRRRRG", "GRTTTTRG", ".GGGGGG."],  # wide open, tongue inside
         3: [".GGGGGG."],                                      # shut, a happy grin (chewing beat)
         4: ["..GGGG..", ".GRRRRG.", "..GGGG.."]}              # round, "개굴"
def mouth(img, size):
    art = MOUTH[size]
    if art:
        put(img, PADL + 9, PADT + 17, art, {"G": G, "T": T, "R": R})
FLY_ART = ["ww.ww", ".wkw.", "..k.."]
FLY_ART2 = [".....", "wwkww", "..k.."]
def fly(img, x, y, t):
    put(img, x - 1, y - 1, FLY_ART if t % 2 else FLY_ART2, {"w": WING, "k": FLY})
# ----- 가. 혀로 날벌레 잡기
def tongue(t):
    img = canvas()
    img.alpha_composite(base, (PADL, PADT))
    k = t % 24
    fx, fy = PADL + 27, PADT + 14
    if k < 12:  # a fly buzzes about, the frog watches
        fly(img, fx + (k % 4 in (1, 2)), fy - (k % 3), k)
        if k >= 10:
            mouth(img, 1)  # about to: the mouth opens
    elif k < 16:  # wide open, the tongue shoots out and back
        mouth(img, 2)
        reach = [4, 8, 11, 5][k - 12]
        for i in range(reach):
            img.putpixel((PADL + 16 + i, PADT + 19), T)
            img.putpixel((PADL + 16 + i, PADT + 20), T2)
        img.putpixel((PADL + 16 + reach, PADT + 18), T); img.putpixel((PADL + 16 + reach, PADT + 19), T)
        if k < 14:
            fly(img, fx, fy, k)
        elif k == 15:
            put(img, PADL + 20, PADT + 17, ["w.w", ".k."], {"w": WING, "k": FLY})  # the fly, stuck on the tip
    else:  # gulped: eyes shut happily, mouth munching
        for x, y in ((8, 15), (9, 15), (16, 15), (17, 15)):
            img.putpixel((PADL + x, PADT + y), D)
        if k < 22:
            mouth(img, 3 if k % 2 == 0 else 1)
    return img
# ----- 나. 목 풍선 개굴
SAC = [None,
       ["..FFF..", ".FSSSF.", "..FFF.."],
       [".FFFFF.", "FSSSSSF", "FSwSSSF", ".FFFFF."],
       ["..FFFF..", ".FSSSSF.", "FSwSSSSF", "FSSSSSSF", ".FSSSSF.", "..FFFF.."]]
def croak(t):
    img = canvas()
    img.alpha_composite(base, (PADL, PADT))
    k = t % 16
    size = [0, 1, 2, 3, 3, 3, 2, 1, 0, 1, 2, 3, 3, 2, 1, 0][k]
    mouth(img, 1 if size == 1 else 4 if size >= 2 else 0)
    if size:
        art = SAC[size]
        w = len(art[0])
        put(img, PADL + 13 - w // 2 + (w % 2 == 0), PADT + 19, art, {"F": F, "S": S, "w": A})
    return img
# ----- 다. 쭈그렸다 쭉! 점프
def squash(pic, rows):
    """Fewer rows in the middle of the body (squashed) or doubled ones (stretched)."""
    g = [[pic.getpixel((x, y)) for x in range(N)] for y in range(N)]
    body = list(range(N))
    if rows < 0:
        for r in (18, 17)[: -rows]:
            body.remove(r)
        body = [0] * (-rows) + body
        out = [g[r] if i >= -rows else [EMPTY] * N for i, r in enumerate(body)]
    else:
        for r in (18, 17)[:rows]:
            body.insert(body.index(r), r)
        out = [g[r] for r in body[rows:]]
    img = Image.new("RGBA", (N, N), EMPTY)
    for y, row in enumerate(out):
        for x, c in enumerate(row):
            img.putpixel((x, y), c)
    return img
def leap(t):
    img = canvas()
    k = t % 20
    if k < 6:
        pic, up = squash(base, -2 if k >= 2 else -1 if k else 0), 0
    elif k < 14:
        pic, up = squash(base, 2), [4, 9, 12, 13, 12, 9, 5, 1][k - 6]
    else:
        pic, up = squash(base, -1 if k < 16 else 0), 0
    big = canvas(); big.alpha_composite(pic, (PADL, PADT))
    img.alpha_composite(big, (0, 0))
    out = canvas(); out.alpha_composite(img, (0, 0)); out = out.crop((0, 0, out.width, out.height))
    return out, up
Z = 6
font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 24)
small = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 17)
W, H2 = 380, 380
titles = [("가. 혀로 날벌레 잡기", "윙윙 날벌레를 혀로 낼름, 꿀꺽"),
          ("나. 목 풍선 개굴", "목을 부풀리며 개굴~ 개굴~"),
          ("다. 쭈그렸다 쭉!", "점프 전 웅크렸다 쭉 늘어나며 폴짝")]
frames = []
for t in range(48):
    im = Image.new("RGB", (W * 3, H2), (214, 228, 238)); d = ImageDraw.Draw(im)
    d.rectangle((0, H2 - 40, W * 3, H2), fill=(60, 66, 78))
    for i, (a, b) in enumerate(titles):
        if i:
            d.line((W * i, 0, W * i, H2 - 40), fill=(180, 196, 210), width=3)
        d.text((W * i + 20, 14), a, font=font, fill=(32, 32, 40))
        d.text((W * i + 20, 48), b, font=small, fill=(90, 100, 120))
    lp, up = leap(t)
    for i, (pic, lift) in enumerate(((tongue(t), 0), (croak(t), 0), (lp, up))):
        big = pic.resize((pic.width * Z, pic.height * Z), Image.NEAREST)
        im.paste(big, (W * i + W // 2 - (PADL + N // 2) * Z, H2 - 40 - big.height - lift * Z), big)
    if t % 24 >= 16:
        d.text((W // 2 + 30, 110), "냠!", font=small, fill=(200, 70, 100))
    if t % 16 in (3, 4, 5, 11, 12):
        d.text((W + W // 2 + 60, 120), "개굴~", font=small, fill=(60, 120, 40))
    frames.append(im)
frames[0].save(os.path.join(OUT, "개구리-시안.gif"), save_all=True, append_images=frames[1:], duration=110, loop=0)
pics = [tongue(5), tongue(11), tongue(13), tongue(15), tongue(18), croak(1), croak(4), leap(3)[0], leap(8)[0]]
still = Image.new("RGB", (sum(p.width for p in pics) * 5 + 140, (PADT + N) * 5 + 30), (214, 228, 238))
x = 10
for pic in pics:
    big = pic.resize((pic.width * 5, pic.height * 5), Image.NEAREST)
    still.paste(big, (x, 15), big); x += big.width + 20
still.save(os.path.join(OUT, "개구리-시안-장면.png"))
print("saved")
