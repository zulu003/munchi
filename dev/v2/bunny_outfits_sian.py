"""토끼 옷 시안 (2026-12-22, 사용자가 고른 다섯 벌): 달토끼(한복 조끼), 마술 모자 토끼, 당근 토끼, 시계 토끼, 경찰 토끼.
옷 입은 몸을 줄마다 찍어요(곰 멜빵바지 방식): 목 아래 몸통은 옷 색으로, 모자는 머리에 붙여서 같이 움직여요
(따로 들썩이지 않게, 고양이 때 사용자가 정함). 토끼 칸은 25칸. 캐릭터 이름·로고는 넣지 않아요.
    python bunny_outfits_sian.py [out folder]"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.normpath(os.path.join(HERE, "..", "next", "skins"))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "옷-시안")
N = 25
RING = (255, 255, 255)
OUTLINE, FUR, FUR_D, PINK, NOSE, EYE = (74, 51, 70), (247, 241, 238), (210, 194, 206), (244, 163, 188), (232, 112, 143), (0, 0, 0)
EMPTY = (None, RING)


def sheet(name):
    return Image.open(os.path.join(SK, f"토끼{name}.png")).convert("RGBA")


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


def head_top(g):
    """the row where the ears meet the head: the first row with a long run of outline"""
    for y in range(len(g)):
        if sum(1 for x in range(N) if g[y][x] == OUTLINE) >= 7:
            return y
    return 8


def bottom(g):
    return max(y for y in range(len(g)) for x in range(N) if g[y][x] in (FUR, FUR_D))


def body_rows(g, kind):
    """the rows of the body under the chin, down to the feet"""
    if kind == "sleep":
        return range(17, bottom(g) + 1)
    top = head_top(g) + 10
    return range(top, bottom(g) + 1)


def dress_body(g, kind, cloth, cloth_d, keep=()):
    for y in body_rows(g, kind):
        for x in range(N):
            if (x, y) in keep:
                continue
            if g[y][x] == FUR:
                g[y][x] = cloth
            elif g[y][x] == FUR_D:
                g[y][x] = cloth_d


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


def middle(g, y):
    xs = [x for x in range(N) if g[y][x] not in EMPTY and g[y][x] != OUTLINE]
    return (min(xs) + max(xs)) // 2 if xs else 13


# ---------------------------------------------------------------- 1. 달토끼 (우주비행사)
def moon(g, kind, i):
    """a moon-walking astronaut: white spacesuit, the ears in suit sleeves, a glass helmet round the head,
    a moon patch on the chest and an air pack on the back"""
    suit, suit_d, metal, metal_d = (232, 234, 242), (178, 184, 204), (150, 156, 172), (100, 106, 124)
    glass, shine, gold = (150, 200, 236), (236, 248, 255), (250, 206, 80)
    rows = list(body_rows(g, kind))
    dress_body(g, kind, suit, suit_d)
    if kind == "sleep":
        return g
    top = head_top(g)
    for y in range(0, top):  # the ears go into suit sleeves: no pink inside, a grey band at the base
        for x in range(N):
            if g[y][x] in (PINK, FUR):
                g[y][x] = suit
            elif g[y][x] == FUR_D:
                g[y][x] = suit_d
    for x in range(N):
        if g[top - 1][x] in (suit, suit_d):
            g[top - 1][x] = metal
    # the glass helmet: a pale blue ring just outside the head, a shine on the glass
    head = range(top, rows[0] if rows else top + 9)
    for y in head:
        xs = [x for x in range(N) if g[y][x] == OUTLINE]
        if len(xs) >= 2:
            for x in (min(xs), max(xs)):
                g[y][x] = glass
            for x in (min(xs) - 1, max(xs) + 1):
                if 0 <= x < N and not solid(g[y][x]):
                    g[y][x] = OUTLINE
    for x in range(N):
        if g[top][x] == OUTLINE:
            g[top][x] = glass
    for x, y in ((6, top + 2), (7, top + 1), (5, top + 3)):
        if g[y][x] in (FUR, FUR_D):
            g[y][x] = shine
    if rows:
        y0 = rows[0]
        for x in range(N):  # the metal neck ring holding the helmet
            if g[y0][x] in (suit, suit_d):
                g[y0][x] = metal if x % 3 else metal_d
        mx = middle(g, y0 + 1)
        put(g, mx + 2, y0 + 1, ["yy", "y."], {"y": gold})  # a moon patch
        put(g, mx - 2, y0 + 2, ["rb"], {"r": (230, 80, 80), "b": (80, 140, 230)})  # buttons on the chest box
        # the air pack on the back (left)
        bx = min(x for x in range(N) if g[y0 + 1][x] not in EMPTY)
        put(g, bx - 2, y0, ["OOO", "OmO", "OmO", "OOO"], {"O": OUTLINE, "m": metal})
    if kind == "happy":  # stars twinkle around
        for k, (x, y) in enumerate(((1, 3), (22, 2), (2, 10), (23, 8))):
            if (i + k) % 2 == 0 and not solid(g[y][x]):
                g[y][x] = gold
    return g


# ---------------------------------------------------------------- 2. 마술 모자 토끼
HAT = ["BBBBBBBBBBBBBBBBBBBBB",
       "BkkkkkkkkkkkkkkkkkkkB",
       ".BBBkkkkkkkkkkkkkBBB.",
       "...BrrrrrrrrrrrrrB...",
       "...BrrrrrrrrrrrrrB...",
       "...BkkkkkkkkkkkkkB...",
       "...BkkkkkkkkkkksKB...",
       "...BkkkkkkkkkkksKB...",
       "...BBBBBBBBBBBBBBB..."]


def magic(g, kind, i):
    top = head_top(g) if kind != "sleep" else 9
    brim = top + 7 if kind != "sleep" else 14
    for y in range(brim, len(g)):
        for x in range(N):
            g[y][x] = None
    put(g, 2, brim, HAT, {"B": (20, 18, 26), "k": (48, 44, 58), "r": (200, 40, 56), "s": (90, 84, 104), "K": (34, 30, 42)})
    if kind == "walk":  # little feet under the hat
        step = i % 2
        put(g, 7 + step, brim + 9, ["bb"], {"b": OUTLINE}, over=False)
        put(g, 15 - step, brim + 9, ["bb"], {"b": OUTLINE}, over=False)
    if kind == "happy":  # a sparkle of magic
        for k, (x, y) in enumerate(((2, 2), (22, 5), (1, 12))):
            if (i + k) % 2 == 0 and not solid(g[y][x]):
                g[y][x] = (255, 220, 90)
    return g


# ---------------------------------------------------------------- 3. 당근 토끼
def carrot(g, kind, i):
    rows = list(body_rows(g, kind))
    orange, orange_d, line = (246, 140, 50), (214, 100, 30), (176, 76, 20)
    dress_body(g, kind, orange, orange_d)
    for k, y in enumerate(rows[1:-1]):  # the carrot's little ridges
        xs = [x for x in range(N) if g[y][x] == orange]
        if xs and k % 2 == 0:
            x = xs[0] + 2 + (k % 4)
            if g[y][x] == orange:
                g[y][x] = line
                if g[y][x + 1] == orange:
                    g[y][x + 1] = line
    # green leaves sprout from between the ears
    if kind != "sleep":
        top = head_top(g)
        put(g, 10, top - 4, [".g..", "gGg.", ".gG.", "..g."], {"g": (90, 180, 70), "G": (60, 140, 50)}, over=False)
    else:
        put(g, 9, 6, ["g.g", "GgG", ".G."], {"g": (90, 180, 70), "G": (60, 140, 50)}, over=False)
    return g


# ---------------------------------------------------------------- 4. 시계 토끼
def clock(g, kind, i):
    rows = list(body_rows(g, kind))
    coat, coat_d, shirt, gold, gold_d, bow = (196, 56, 64), (150, 36, 48), (255, 250, 240), (250, 206, 80), (200, 150, 40), (40, 60, 120)
    dress_body(g, kind, coat, coat_d)
    if kind != "sleep" and rows:
        y0 = rows[0]
        mx = middle(g, y0 + 1)
        for y in rows[:-1]:  # the shirt's front between the waistcoat's sides, gold buttons
            for x in (mx, mx + 1):
                if g[y][x] in (coat, coat_d):
                    g[y][x] = shirt
        for y in rows[1:-1:2]:
            if g[y][mx - 1] in (coat, coat_d):
                g[y][mx - 1] = gold
        put(g, mx - 1, y0, ["bBb"], {"b": bow, "B": (70, 96, 170)})  # bow tie
        # the pocket watch on its chain
        wy = y0 + 2
        put(g, mx + 3, wy - 1, ["c..", ".oo", "oWo", ".oo"], {"c": gold_d, "o": gold, "W": (255, 255, 236) if kind != "happy" or i % 2 else (255, 255, 160)})
    return g


# ---------------------------------------------------------------- 5. 경찰 토끼
CAP = ["...nnnnnnnn...",
       "..nnnnnnnnnnn.",
       ".nnnnnYnnnnnnn",
       ".NNNNNNNNNNNNN",
       "..KKKKKKKKKKKKK"]


def police(g, kind, i):
    rows = list(body_rows(g, kind))
    navy, navy_d, gold, belt = (52, 70, 130), (36, 50, 100), (250, 206, 80), (30, 30, 40)
    dress_body(g, kind, navy, navy_d)
    if kind != "sleep" and rows:
        y0 = rows[0]
        mx = middle(g, y0 + 1)
        for x in range(mx - 1, mx + 2):  # light blue shirt collar and a navy tie
            if g[y0][x] in (navy, navy_d):
                g[y0][x] = (170, 200, 240)
        g[y0][mx] = navy_d
        if g[y0 + 1][mx] == navy:
            g[y0 + 1][mx] = navy_d
        put(g, mx + 3, y0 + 1, [".Y.", "YYY", ".Y."], {"Y": gold})  # the badge star
        by = rows[-2]
        for x in range(N):  # the belt
            if g[by][x] in (navy, navy_d):
                g[by][x] = belt
        g[by][mx] = gold
        # the cap on the forehead, its peak to the front (right); the ears come up through it
        top = head_top(g)
        for y in range(top - 1, top + 2):
            xs = [x for x in range(N) if g[y][x] not in EMPTY]
            if not xs:
                continue
            for x in range(min(xs) + 1, max(xs)):
                g[y][x] = (52, 70, 130) if y > top - 1 else (30, 40, 80)
            g[y][min(xs)] = g[y][max(xs)] = OUTLINE
        for x in range(N):  # the black peak, sticking out at the front
            if g[top + 2][x] not in EMPTY and x >= 9:
                g[top + 2][x] = (24, 24, 32)
        for x in range(N - 4, N - 2):
            if not solid(g[top + 2][x]):
                g[top + 2][x] = (24, 24, 32)
        put(g, middle(g, top) + 1, top, ["Y", "Y"], {"Y": gold})
    return g


OUTFITS = [("달토끼", "우주복, 유리 헬멧, 달 배지, 산소통", moon), ("마술 모자", "까만 마술 모자에 쏙", magic),
           ("당근", "주황 당근 옷, 귀 사이 잎", carrot), ("시계 토끼", "빨간 조끼, 나비넥타이, 회중시계", clock),
           ("경찰", "남색 제복, 배지, 모자", police)]
COLS = [("걷기", "", "walk"), ("기쁨", "_happy", "happy"), ("들어 올리기", "_held", "held"), ("세수", "_groom", "groom"),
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
    Z, CW, LW, RH = 6, 200, 250, (N + 12) * 6 + 16
    W, H = LW + CW * len(COLS), 100 + RH * len(OUTFITS)
    os.makedirs(OUT, exist_ok=True)
    frames = []
    for t in range(10):
        i = t % 5
        im = Image.new("RGB", (W, H), (255, 248, 236)); d = ImageDraw.Draw(im)
        d.text((18, 12), "토끼 옷 시안: 달토끼, 마술 모자, 당근, 시계 토끼, 경찰", font=F, fill=(40, 60, 80))
        for k, (a, _, _) in enumerate(COLS):
            d.text((LW + CW * k + 14, 60), a, font=FM, fill=(40, 60, 80))
        for r, (title, note, fn) in enumerate(OUTFITS):
            y = 96 + RH * r
            d.line((0, y, W, y), fill=(230, 220, 205), width=2)
            d.text((16, y + 30), title, font=FM, fill=(40, 60, 80))
            d.text((16, y + 60), note, font=FS, fill=(100, 120, 140))
            for k, (_, name, kind) in enumerate(COLS):
                p = render(frame(fn, name, kind, t if kind == "groom" else i))
                big = p.resize((p.width * Z, p.height * Z), Image.NEAREST)
                im.paste(big, (LW + CW * k + (CW - big.width) // 2, y + 6), big)
        frames.append(im)
    frames[0].save(os.path.join(OUT, "토끼-옷-시안.gif"), save_all=True, append_images=frames[1:], duration=200, loop=0)
    frames[0].save(os.path.join(OUT, "토끼-옷-시안.png"))
    print("saved")
