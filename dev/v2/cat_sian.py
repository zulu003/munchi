"""The cat's own move: three drafts. python cat_sian.py <out>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
sheet = Image.open(os.path.expanduser("~/.claude/pixel-pet/skins/고양이.png")).convert("RGBA")
N = 23
base = sheet.crop((0, 0, N, N))
A, B, C, D, E = (255, 255, 255, 255), (46, 48, 64, 255), (198, 202, 216, 255), (158, 163, 181, 255), (110, 115, 137, 255)
PINK = (255, 150, 170, 255)
EMPTY = (0, 0, 0, 0)
def grid(img):
    return [[img.getpixel((x, y)) for x in range(img.width)] for y in range(img.height)]
def image(g):
    im = Image.new("RGBA", (len(g[0]), len(g)))
    for y, row in enumerate(g):
        for x, c in enumerate(row):
            im.putpixel((x, y), c)
    return im
def outline(g):
    """White edge round anything dark that touches the outside."""
    h, w = len(g), len(g[0])
    add = []
    for y in range(h):
        for x in range(w):
            if g[y][x][3] == 0 and any(0 <= y + dy < h and 0 <= x + dx < w and g[y + dy][x + dx][:3] == B[:3]
                                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                add.append((x, y))
    for x, y in add:
        g[y][x] = A
    return g
def eyes(g, kind):
    for x, y in ((11, 10), (12, 10), (11, 11), (12, 11), (17, 10), (18, 10), (17, 11), (18, 11)):
        g[y][x] = D
    if kind == "^":
        for x, y in ((10, 11), (11, 10), (12, 11), (16, 11), (17, 10), (18, 11)):
            g[y][x] = B
    elif kind == "-":
        for x, y in ((11, 11), (12, 11), (17, 11), (18, 11)):
            g[y][x] = B
    elif kind == "o":
        for x, y in ((11, 10), (12, 10), (11, 11), (12, 11), (17, 10), (18, 10), (17, 11), (18, 11)):
            g[y][x] = (0, 0, 0, 255)
        g[11][12] = g[11][18] = A
def cheeks(g):
    g[12][10] = PINK; g[12][19] = PINK
# ----- 가. 식빵 굽기: paws tucked in, sitting low, eyes shut contentedly
def loaf(t):
    g = grid(base)
    rows = g[:20]
    bottom = [list(r) for r in rows[19:20]]
    close = [B if c[3] and c[:3] != A[:3] else EMPTY for c in rows[19]]
    g = [[EMPTY] * N] * 2 + [list(r) for r in rows[:19]] + [close, [EMPTY] * N]
    g = [list(r) for r in g][:N]
    for x in range(N):  # fill the new last row of fur above the outline
        if g[20][x][3] and g[20][x][:3] == B[:3] and 4 < x < 18:
            g[20][x] = B
    blink = False
    eyes2 = [r for r in g]
    # the eyes moved down two rows with the body
    for x, y in ((11, 12), (12, 12), (11, 13), (12, 13), (17, 12), (18, 13), (17, 13), (18, 12)):
        g[y][x] = D
    for x, y in (((11, 13), (12, 13), (17, 13), (18, 13)) if not blink else ((11, 12), (12, 13), (17, 12), (18, 13))):
        g[y][x] = B
    g[14][10] = PINK; g[14][19] = PINK
    return image(outline(g))
# ----- 나. 꼬리 살랑: the tail stands up and sways
PATHS = [[(2, 17), (1, 16), (0, 15), (-1, 14), (-1, 13), (-1, 12), (-1, 11), (0, 10), (1, 9)],
         [(2, 17), (1, 16), (0, 15), (0, 14), (0, 13), (0, 12), (0, 11), (0, 10), (1, 9)],
         [(2, 17), (1, 16), (0, 15), (-1, 14), (-1, 13), (-1, 12), (-1, 11), (0, 10), (1, 9)],
         [(2, 17), (1, 16), (0, 16), (-1, 15), (-2, 14), (-3, 13), (-3, 12), (-3, 11), (-2, 10)]]
def swish(t):
    P = 5
    g = [[EMPTY] * (N + P) for _ in range(N)]
    src = grid(base)
    for y in range(N):
        for x in range(N):
            g[y][x + P] = src[y][x]
    for y, xs in ((15, range(0, 5)), (16, range(0, 4)), (17, range(0, 4)), (18, range(0, 2))):
        for x in xs:
            g[y][x + P] = EMPTY
    g[18][2 + P] = A; g[18][3 + P] = B
    path = PATHS[(t // 3) % 4]
    fill = set()
    for x, y in path:
        fill |= {(x + P, y), (x + P + 1, y)}
    for x, y in fill:
        if g[y][x][3] == 0 or (x - P) < 5:
            g[y][x] = D
    tip = path[-1]
    g[tip[1]][tip[0] + P] = C; g[tip[1]][tip[0] + P + 1] = C
    for x, y in fill:  # dark edge round the tail, but not over the body
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            xx, yy = x + dx, y + dy
            if (xx, yy) not in fill and 0 <= yy < N and 0 <= xx < N + P and g[yy][xx][3] == 0:
                g[yy][xx] = B
    if (t // 12) % 2:  # an ear twitches now and then
        g[5][5 + P] = D
    return image(outline(g))
# ----- 다. 꾹꾹이: kneading with the front paws, eyes shut happily
def knead(t):
    g = grid(base)
    eyes(g, "^"); cheeks(g)
    side = (t // 3) % 2
    xs = range(4, 10) if side == 0 else range(14, 20)
    for x in xs:
        for y in (20, 21, 22):
            if g[y][x][3]:
                g[y - 2][x] = g[y][x]
        g[21][x] = EMPTY; g[22][x] = EMPTY
    return image(outline(g))
Z = 7
font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 24)
small = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 17)
W, H = 360, 330
titles = [("가. 식빵 굽기", "쉴 때 앞발을 접고 납작 앉아 눈을 감아요"),
          ("나. 꼬리 살랑", "꼬리를 세워 살랑살랑, 귀도 가끔 쫑긋"),
          ("다. 꾹꾹이", "기분 좋을 때 앞발로 꾹꾹 눌러요")]
frames = []
for t in range(36):
    im = Image.new("RGB", (W * 3, H), (214, 228, 238)); d = ImageDraw.Draw(im)
    d.rectangle((0, H - 40, W * 3, H), fill=(60, 66, 78))
    for i, (a, b) in enumerate(titles):
        if i:
            d.line((W * i, 0, W * i, H - 40), fill=(180, 196, 210), width=3)
        d.text((W * i + 20, 14), a, font=font, fill=(32, 32, 40))
        d.text((W * i + 20, 48), b, font=small, fill=(90, 100, 120))
    for i, pic in enumerate((loaf(t), swish(t), knead(t))):
        big = pic.resize((pic.width * Z, pic.height * Z), Image.NEAREST)
        im.paste(big, (W * i + W // 2 - (N * Z) // 2 - (pic.width - N) * Z, H - 40 - big.height - ((Z if (t // 12) % 2 else 0) if i == 0 else 0)), big)
    if (t // 3) % 2 == 0:
        d.text((W * 2 + W // 2 + 70, H - 200), "꾹", font=font, fill=(200, 90, 120))
    else:
        d.text((W * 2 + W // 2 - 110, H - 200), "꾹", font=font, fill=(200, 90, 120))
    if (t // 8) % 2 == 0:
        d.text((W // 2 + 80, H - 220), "골골…", font=small, fill=(90, 100, 120))
    frames.append(im)
frames[0].save(os.path.join(OUT, "고양이-시안.gif"), save_all=True, append_images=frames[1:], duration=110, loop=0)
still = Image.new("RGB", (8 * 30 * 6, N * 6 + 30), (214, 228, 238))
x = 10
for pic in (base, loaf(0), loaf(18), swish(0), swish(9), knead(0), knead(3)):
    big = pic.resize((pic.width * 6, pic.height * 6), Image.NEAREST)
    still.paste(big, (x, 15), big); x += big.width + 20
still.save(os.path.join(OUT, "고양이-시안-장면.png"))
print("saved")
