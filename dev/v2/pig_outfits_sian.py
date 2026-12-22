"""돼지 옷 시안 (2026-12-22): 돼지 저금통, 멧돼지, 황금 돼지, 피글린 느낌, 리본 돼지, 갑옷 돼지.
옷은 몸에 붙어 같이 움직여요(고양이 때 사용자가 정함). 돼지 칸은 23칸, 몸 하나가 통째로 둥근 모양이에요.
    python pig_outfits_sian.py [out folder]"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.normpath(os.path.join(HERE, "..", "..", "desktop", "skins"))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "옷-시안")
N = 23
RING = (255, 255, 255)
OUTLINE, LIGHT, PINK, EAR_IN, SHADE, EYE, SNOUT = (90, 43, 68), (255, 208, 222), (244, 166, 192), (231, 132, 159), (210, 115, 150), (0, 0, 0), (251, 195, 212)
EMPTY = (None, RING)
RING_EYE = (254, 254, 254)  # the white of an eye (the sticker ring is pure white)


def sheet(name):
    return Image.open(os.path.join(SK, f"돼지{name}.png")).convert("RGBA")


def cell(s, i):
    return s.crop((i * N, 0, i * N + N, N))


def grid_of(img):
    return [[img.getpixel((x, y))[:3] if img.getpixel((x, y))[3] else None for x in range(N)] for y in range(N)]


def solid(c):
    return c not in EMPTY


def put(g, x0, y0, rows, pal, over=True):
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            x, y = x0 + i, y0 + j
            if c != "." and 0 <= y < len(g) and 0 <= x < N and (over or not solid(g[y][x])):
                g[y][x] = pal[c]


def find(g, colour):
    return [(x, y) for y in range(len(g)) for x in range(N) if g[y][x] == colour]


def recolour(g, pal):
    for y in range(len(g)):
        for x in range(N):
            if g[y][x] in pal:
                g[y][x] = pal[g[y][x]]


def top_row(g):
    """the back's top outline row (between the ears)"""
    for y in range(len(g)):
        if sum(1 for x in range(N) if g[y][x] == OUTLINE) >= 4 and any(g[y + 1][x] == PINK for x in range(N)):
            return y
    return 7


def snout_box(g):
    s = find(g, SNOUT)
    if not s:
        return None
    return min(x for x, _ in s), min(y for _, y in s), max(x for x, _ in s), max(y for _, y in s)


def render(g, pad=6):
    img = Image.new("RGBA", (N + 2 * pad, len(g) + 2 * pad), (0, 0, 0, 0))
    for y in range(len(g)):
        for x in range(N):
            if g[y][x] and g[y][x] != RING:
                img.putpixel((x + pad, y + pad), g[y][x] + (255,))
    out = img.copy()
    for y in range(img.height):
        for x in range(img.width):
            if img.getpixel((x, y))[3] == 0 and any(0 <= x + a < img.width and 0 <= y + b < img.height
                                                     and img.getpixel((x + a, y + b))[3] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out.putpixel((x, y), (255, 255, 255, 255))
    return out


# ---------------------------------------------------------------- 1. 돼지 저금통
def bank(g, kind, i):
    body, body_d, body_l, shine = (248, 140, 172), (214, 96, 136), (255, 196, 214), (255, 250, 252)
    snout = box = snout_box(g)
    recolour(g, {PINK: body, SHADE: body_d, LIGHT: body_l, EAR_IN: (236, 100, 140), SNOUT: (255, 186, 206)})
    top = top_row(g)
    if kind != "sleep":
        # the coin slot on its back
        for x in range(8, 12):
            if g[top + 1][x] in (body, body_d, body_l):
                g[top + 1][x] = (70, 30, 50)
        # glaze shine on the round back
        for x, y in ((5, top + 3), (5, top + 4), (6, top + 3), (5, top + 6)):
            if g[y][x] in (body, body_d, body_l):
                g[y][x] = shine
        # a little painted flower on the side
        fy = top + 9
        put(g, 6, fy, [".w.", "wyw", ".w."], {"w": (255, 252, 240), "y": (255, 204, 60)})
        if kind == "happy":  # a coin drops into the slot
            cy = top - 3 + (i % 3)
            put(g, 8, cy, ["oOOo"], {"o": (200, 150, 30), "O": (255, 214, 70)}, over=False)
    else:
        for x, y in ((5, 9), (6, 9), (5, 10)):
            if g[y][x] in (body, body_d, body_l):
                g[y][x] = shine
        for x in range(8, 12):
            if g[8][x] in (body, body_d, body_l):
                g[8][x] = (70, 30, 50)
    return g


# ---------------------------------------------------------------- 2. 멧돼지
def boar(g, kind, i):
    fur, fur_d, fur_l, line = (150, 98, 62), (112, 70, 44), (178, 126, 84), (60, 36, 24)
    snout_c = (196, 140, 116)
    box = snout_box(g)
    recolour(g, {PINK: fur, SHADE: fur_d, LIGHT: fur_l, EAR_IN: (120, 76, 50), SNOUT: snout_c, OUTLINE: line})
    top = top_row(g) if kind != "sleep" else 7
    # a bristly dark mane down the back: spikes along the top outline
    for x in range(4, 14):
        if g[top][x] == line and x % 2 == 0 and top - 1 >= 0 and not solid(g[top - 1][x]):
            g[top - 1][x] = line
        if g[top + 1][x] in (fur, fur_l):
            g[top + 1][x] = fur_d
    # tusks: two little white ones curling up beside the snout
    if box and kind != "sleep":
        x0, y0, x1, y1 = box
        for x in (x0 - 1, x1):
            if 0 <= x < N and g[y1 + 1][x] in (fur, fur_d, fur_l, line):
                g[y1 + 1][x] = (250, 246, 230)
                if g[y1][x] in (fur, fur_d, fur_l):
                    g[y1][x] = (250, 246, 230)
    return g


# ---------------------------------------------------------------- 3. 황금 돼지
def gold(g, kind, i):
    au, au_d, au_l, line, shine = (250, 200, 60), (214, 150, 30), (255, 230, 130), (130, 80, 20), (255, 252, 220)
    recolour(g, {PINK: au, SHADE: au_d, LIGHT: au_l, EAR_IN: (230, 160, 40), SNOUT: (255, 222, 120), OUTLINE: line})
    top = top_row(g) if kind != "sleep" else 7
    for x, y in ((5, top + 3), (6, top + 2), (5, top + 4)):
        if g[y][x] in (au, au_d, au_l):
            g[y][x] = shine
    if kind in ("happy", "walk"):  # it glitters
        for k, (x, y) in enumerate(((1, 3), (21, 4), (0, 12))):
            if (i + k) % 3 == 0 and not solid(g[y][x]):
                g[y][x] = (255, 236, 120)
    return g


# ---------------------------------------------------------------- 4. 피글린 느낌 (금을 좋아하는 지하 돼지)
def piglin(g, kind, i):
    skin, skin_d, skin_l, line = (228, 150, 136), (184, 104, 98), (242, 182, 166), (84, 40, 44)
    spot, leather, leather_d, au, au_d = (200, 118, 110), (128, 84, 52), (96, 60, 36), (255, 208, 60), (210, 150, 30)
    box = snout_box(g)
    recolour(g, {PINK: skin, SHADE: skin_d, LIGHT: skin_l, EAR_IN: (200, 112, 110), SNOUT: (246, 178, 160), OUTLINE: line})
    top = top_row(g) if kind != "sleep" else 7
    bot = max(y for y in range(len(g)) for x in range(N) if g[y][x] in (skin, skin_d, skin_l))
    for x, y in ((7, top + 2), (8, top + 2), (15, top + 1), (6, top + 6), (11, top + 4)):  # mottled skin
        if 0 <= y < len(g) and g[y][x] == skin:
            g[y][x] = spot
    if kind != "sleep":
        # gold rings in the ears
        for x, y in ((5, top - 1), (14, top - 1)):
            if 0 <= y < len(g) and g[y][x] in (line, skin, skin_d, (200, 112, 110)):
                g[y][x] = au
        # two little tusks beside the snout
        if box:
            x0, y0, x1, y1 = box
            for x in (x0, x1):
                if g[y1 + 1][x] in (skin, skin_d, skin_l, line):
                    g[y1 + 1][x] = (250, 244, 224)
    # a brown leather tunic on the lower body with a gold-buckled belt
    for y in range(bot - 3, bot + 1):
        for x in range(N):
            if g[y][x] in (skin, skin_l, spot):
                g[y][x] = leather
            elif g[y][x] == skin_d:
                g[y][x] = leather_d
    by = bot - 3
    for x in range(N):
        if g[by][x] in (leather, leather_d):
            g[by][x] = (60, 36, 24)
    xs = [x for x in range(N) if g[by][x] == (60, 36, 24)]
    if xs:
        mid = (xs[0] + xs[-1]) // 2 + 2
        g[by][mid] = au
        g[by][mid + 1] = au_d
    if kind == "happy":  # it found gold! a nugget sparkles above
        put(g, 2, 2 + (i % 2), [".y.", "yYy", ".y."], {"y": au_d, "Y": au}, over=False)
    return g


# ---------------------------------------------------------------- 5. 리본 돼지
# a grumpy pig with a red sash wrapped round its middle and knotted on its back (no character copied: only the feel)
# the big bow tied at the back of the neck (the pig faces right, so its back is on the left):
# a loop standing up, a loop and a ribbon end hanging down, the knot on the band ("0" is the band's row)
BOW = [".OOO....",
       "OrrRO...",
       "OrRRRO..",
       "ORRRRKO.",
       ".OORRKO.",
       "...OKKO.",
       "...OKKO.",
       ".OORRKO.",
       "ORRRRKO.",
       "ORRRO.O.",
       ".OOO.OKO",
       ".....OO."]


def ribbon(g, kind, i):
    skin, skin_d, skin_l = (250, 202, 190), (226, 156, 150), (255, 226, 216)
    lid, red, red_d, hoof = (136, 106, 94), (220, 36, 44), (164, 20, 32), (96, 62, 48)
    top = top_row(g) if kind != "sleep" else 7
    bot = max(y for y in range(len(g)) for x in range(N) if g[y][x] in (PINK, SHADE, LIGHT))
    recolour(g, {PINK: skin, LIGHT: skin_l, SNOUT: (246, 150, 150)})
    # dark hooves: the feet's shaded bits on the bottom rows
    for y in range(bot - 1, len(g)):
        for x in range(N):
            if g[y][x] == SHADE:
                g[y][x] = hoof
    recolour(g, {SHADE: skin_d})
    # bored, half-shut eyes: grey-brown lids over the top of each open eye
    eyes = find(g, EYE)
    for x, y in eyes:
        if (x, y + 1) in eyes and (x, y - 1) not in eyes:
            g[y][x] = lid
            if g[y - 1][x] in (skin, skin_l, skin_d):
                g[y - 1][x] = lid
    for x, y in find(g, RING):  # the eyes' little white glints go too (sleepy look)
        if 0 < y < len(g) - 1 and 0 < x < N - 1 and (x, y + 1) not in eyes and any(g[yy][xx] == EYE for xx, yy in ((x - 1, y), (x, y - 1))):
            if all(solid(g[yy][xx]) for xx, yy in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))):
                g[y][x] = lid
    # a red ribbon wrapped snug round the neck (the crease under the face), two rows deep,
    # tied in a big bow at the back of the neck. Sleeping pictures are upside down, so the bow flips too.
    pal = {"O": (128, 18, 32), "r": (250, 96, 100), "R": (222, 38, 46), "K": (160, 22, 36)}
    up = kind != "sleep"
    b, d = (15, 1) if up else (11, -1)
    for k, col in ((0, red), (d, red_d)):
        y = b + k
        for x in range(4, N):
            if g[y][x] in (skin, skin_d, skin_l, lid, hoof):
                g[y][x] = col
            elif g[y][x] == OUTLINE:
                g[y][x] = pal["O"]
    for y in range(min(b, b + 4 * d), max(b, b + 4 * d) + 1):  # the curly tail goes behind the bow
        for x in range(0, 3):
            g[y][x] = None
    rows = BOW if up else BOW[::-1]
    put(g, 0, b - 5 if up else b - 6, rows, pal)
    return g

def armour(g, kind, i):
    """a boar-shaped steel helmet and plate armour; only the eyes and a big orange snout show"""
    steel, steel_d, steel_l, line = (150, 156, 172), (104, 108, 126), (206, 212, 226), (48, 50, 66)
    skin, snout, snout_d = (250, 214, 180), (240, 132, 96), (150, 56, 40)
    up = kind != "sleep"
    Y = (lambda wy: wy) if up else (lambda wy: 26 - wy)  # sleeping pictures are upside down
    orig = [row[:] for row in g]
    recolour(g, {PINK: steel, LIGHT: steel_l, SHADE: steel_d, EAR_IN: steel_d, OUTLINE: line})
    # pointed steel ears: a spike on top of each
    for ex in (6, 14):
        y = Y(5) - (1 if up else -1)
        if 0 <= y < len(g):
            g[y][ex] = line
        g[Y(5)][ex] = steel_l
    # the eye slot: skin only round the eyes, the brim a dark line over them
    for wy in (10, 11):
        for x in range(10, 20):
            if orig[Y(wy)][x] in (PINK, LIGHT, SHADE, EYE, RING):
                g[Y(wy)][x] = skin if orig[Y(wy)][x] != EYE else EYE
    plain = all(orig[y][x] == EYE for x in (11, 17) for y in (10, 11))
    if up and kind != "happy" and plain:  # plain open eyes get whites, the pupil looking ahead
        for ex in (11, 17):
            for wy in (10, 11):
                g[wy][ex - 1] = RING_EYE
                g[wy][ex] = RING_EYE
                g[wy][ex + 1] = EYE
    for x in range(9, 20):
        g[Y(9)][x] = line
    for x in range(10, 20):
        if g[Y(8)][x] == steel:
            g[Y(8)][x] = steel_l
    for wy in range(9, 15):
        g[Y(wy)][9] = line  # the helmet's cheek plate edge
    # a big snout poking out two pixels past the visor, a dark jaw guard under it
    for wy in (12, 13, 14):
        for x in range(13, 22):
            if 13 < x < 21 and (orig[Y(wy)][x] in (SNOUT, OUTLINE) or x >= 20):
                g[Y(wy)][x] = snout
        g[Y(wy)][13] = line
        g[Y(wy)][21] = snout_d
    for x in (16, 19):
        g[Y(13)][x] = snout_d
    for x in range(10, 21):
        if solid(g[Y(15)][x]):
            g[Y(15)][x] = line
    # plate seams on the body with rivets, and a neck plate
    for x in range(5, 10):
        if solid(g[Y(15)][x]):
            g[Y(15)][x] = steel_d
    for sx in (9, 14):
        for wy in (16, 17, 18):
            if g[Y(wy)][sx] in (steel, steel_l, steel_d):
                g[Y(wy)][sx] = steel_d
        if g[Y(16)][sx + 1] in (steel, steel_l):
            g[Y(16)][sx + 1] = steel_l
    # steel greaves on the feet
    for wy in (19, 20):
        for x in range(N):
            if g[Y(wy)][x] == steel_d:
                g[Y(wy)][x] = (84, 88, 104)
    return g


OUTFITS = [("돼지 저금통", "반들반들 도자기, 등에 동전 구멍, 꽃 그림", bank), ("멧돼지", "갈색 털, 등 갈기, 작은 엄니", boar),
           ("황금 돼지", "온몸 금빛, 반짝반짝", gold),
           ("피글린 느낌", "얼룩 피부, 금귀걸이, 엄니, 가죽 옷", piglin),
           ("리본 돼지", "목에 감은 빨간 리본, 목 뒤 큰 리본, 심드렁한 눈", ribbon),
           ("갑옷 돼지", "강철 투구와 갑옷, 리벳, 얼굴과 코만 쏙", armour)]
COLS = [("걷기", "", "walk"), ("기쁨", "_happy", "happy"), ("들어 올리기", "_held", "held"), ("놀람", "_oops", "mood"),
        ("잠", "_sleep", "sleep")]


def frame(fn, name, kind, i):
    s = sheet(name)
    n = s.width // N
    return fn(grid_of(cell(s, i % n)), kind, i)


if __name__ == "__main__":
    def font(size, bold=False):
        for f in (("C:/Windows/Fonts/malgunbd.ttf" if bold else "C:/Windows/Fonts/malgun.ttf"),
                  "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"):
            if os.path.exists(f):
                return ImageFont.truetype(f, size)
        return ImageFont.load_default()
    F, FM, FS = font(26, True), font(20, True), font(15)
    Z, CW, LW, RH = 6, 200, 260, (N + 12) * 6 + 16
    W, H = LW + CW * len(COLS), 100 + RH * len(OUTFITS)
    os.makedirs(OUT, exist_ok=True)
    frames = []
    for t in range(10):
        i = t % 5
        im = Image.new("RGB", (W, H), (255, 248, 236)); d = ImageDraw.Draw(im)
        d.text((18, 12), "돼지 옷 시안: 돼지 저금통, 멧돼지, 황금 돼지, 피글린 느낌, 리본 돼지", font=F, fill=(40, 60, 80))
        for k, (a, _, _) in enumerate(COLS):
            d.text((LW + CW * k + 14, 60), a, font=FM, fill=(40, 60, 80))
        for r, (title, note, fn) in enumerate(OUTFITS):
            y = 96 + RH * r
            d.line((0, y, W, y), fill=(230, 220, 205), width=2)
            d.text((16, y + 30), title, font=FM, fill=(40, 60, 80))
            d.text((16, y + 60), note, font=FS, fill=(100, 120, 140))
            for k, (_, name, kind) in enumerate(COLS):
                p = render(frame(fn, name, kind, i))
                big = p.resize((p.width * Z, p.height * Z), Image.NEAREST)
                im.paste(big, (LW + CW * k + (CW - big.width) // 2, y + 6), big)
        frames.append(im)
    frames[0].save(os.path.join(OUT, "돼지-옷-시안.gif"), save_all=True, append_images=frames[1:], duration=200, loop=0)
    frames[0].save(os.path.join(OUT, "돼지-옷-시안.png"))
    print("saved")
