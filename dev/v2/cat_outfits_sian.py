"""고양이 옷 시안 (2026-12-22, 사용자가 고른 네 벌): 상자, 마네키네코, 마녀(검은 고양이), 닌자.
옷 입은 몸을 칸마다 찍어요(곰·펭귄과 같은 방식). 고양이 칸은 23칸, 머리 위 빈자리가 3줄.
동작: 걷기(5칸), 기쁨, 들어 올리기, 꾹꾹이(knead 6칸), 잠(curl, 웅크린 한 칸).
    python cat_outfits_sian.py [out folder]"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.normpath(os.path.join(HERE, "..", "..", "desktop", "skins"))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "옷-시안")
N = 23
RING = (255, 255, 255)
OUTLINE = (46, 48, 64)
LIGHT, FUR, DARK = (198, 202, 216), (158, 163, 181), (110, 115, 137)
EAR_IN = (242, 166, 184)
MUZZLE, NOSE, EYE = (244, 242, 246), (232, 112, 143), (0, 0, 0)
FURS = (LIGHT, FUR, DARK)
EMPTY = (None, RING)
PAL = {"t": (214, 168, 108), "T": (168, 120, 66), "u": (236, 200, 146), "k": (120, 80, 40),
       "r": (218, 40, 48), "R": (150, 20, 30), "y": (255, 206, 60), "Y": (200, 140, 20), "w": (255, 250, 200),
       "p": (104, 58, 150), "P": (64, 32, 100), "q": (150, 100, 200), "g": (255, 214, 70),
       "n": (40, 46, 84), "N": (24, 28, 54), "m": (70, 80, 128), "s": (200, 200, 210), "S": (150, 150, 165),
       "o": (255, 160, 60), "b": (40, 40, 48)}


def sheet(name):
    return Image.open(os.path.join(SK, f"고양이{name}.png")).convert("RGBA")


def cell(s, i):
    return s.crop((i * N, 0, i * N + N, N))


def grid_of(img):
    return [[img.getpixel((x, y))[:3] if img.getpixel((x, y))[3] else None for x in range(N)] for y in range(N)]


def solid(c):
    return c not in EMPTY


def put(g, x0, y0, rows, over=True):
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            x, y = x0 + i, y0 + j
            if c != "." and 0 <= y < N and 0 <= x < N and (over or not solid(g[y][x])):
                g[y][x] = PAL[c]


def rows_of(g):
    return [y for y in range(N) if any(solid(c) for c in g[y])]


def eyes_of(g):
    return [(x, y) for y in range(N) for x in range(N) if g[y][x] == EYE]


def head_top(g):
    """the top row of the head between the ears (the long outline across)"""
    for y in range(N):
        xs = [x for x in range(N) if g[y][x] == OUTLINE]
        if len(xs) >= 6 and max(xs) - min(xs) >= 8 and all(g[y][x] == OUTLINE for x in range(min(xs) + 6, min(xs) + 9)):
            return y, min(xs), max(xs)
    return 7, 8, 14


def render(g, pad=6):
    img = Image.new("RGBA", (N + 2 * pad, N + 2 * pad), (0, 0, 0, 0))
    for y in range(N):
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


# ---------------------------------------------------------------- 1. 상자
BOX = ["T.................T",
       ".Tt.............tT.",
       "..TTTTTTTTTTTTTTTT.",
       "..TttttttttttttttT.",
       "..TttttttttttttttT.",
       "..TtttttkkttttttT..",
       "..TttttktktttttT...",
       "..TtttttttttttT....",
       "..TTTTTTTTTTTT....."]
BOX = ["TT.................TT",
       ".TuT.............TuT.",
       "..TTTTTTTTTTTTTTTTT..",
       "..TtttttttttttttttT..",
       "..TtttttttttttttttT..",
       "..TtttttkkkttttttuT..",
       "..TtttttkttttttttuT..",
       "..TtttttttttttttttT..",
       "..TTTTTTTTTTTTTTTTT.."]


def box(g, kind, i):
    top = 14
    lift = 0
    if kind == "happy":  # the head pops up out of the box
        lift = 1
        for y in range(0, top):
            g[y] = g[y + 1][:]
    if kind == "curl":  # curled up inside: only the ears and a bit of head peek over
        for y in range(N):
            for x in range(N):
                if y >= 13:
                    g[y][x] = None
        top = 12
    if kind == "held":
        top = 15 + i % 2  # the box slipping down off the hips
    dx = (0, 0, 1, 0, -1)[i % 5] if kind == "walk" else 0
    for y in range(top, N):
        for x in range(N):
            g[y][x] = None
    put(g, dx, top, BOX)
    if kind == "held":
        for x in (7, 8, 14, 15):  # paws dangling under the box
            if top + 9 < N:
                g[min(N - 1, top + 9)][x] = FUR
    if kind == "knead":  # little paws over the rim, kneading the edge
        px = (7, 8) if i % 2 == 0 else (13, 14)
        for x in px:
            g[top + 2][x] = LIGHT
            g[top + 1][x] = LIGHT
    return g


# ---------------------------------------------------------------- 2. 마네키네코
CALICO = {LIGHT: (255, 255, 252), FUR: (248, 244, 236), DARK: (214, 206, 196)}


def maneki(g, kind, i):
    for y in range(N):
        for x in range(N):
            if g[y][x] in CALICO:
                g[y][x] = CALICO[g[y][x]]
    patches = {"o": [(x, y) for y in range(3, 10) for x in range(3, 9)],    # orange over the left ear and eye
               "b": [(x, y) for y in range(3, 8) for x in range(14, 19)]}   # black on the right ear
    for col, cells in patches.items():
        for x, y in cells:
            if g[y][x] in CALICO.values():
                g[y][x] = PAL[col]
    rows = rows_of(g)
    if kind == "curl":
        put(g, 14, 15, ["y", "Y"])
        return g
    neck = 14
    xs = [x for x in range(N) if solid(g[neck][x]) and g[neck][x] != OUTLINE]
    for x in range(min(xs), max(xs) + 1):  # red collar
        if g[neck][x] != OUTLINE:
            g[neck][x] = PAL["r"]
    bell_x = 13
    swing = (i % 2) if kind in ("walk", "held") else 0
    put(g, bell_x - 1 + swing, neck + 1, [".y.", "ywy", ".Y."])
    if kind == "loaf":
        return g
    # the raised paw beside the right cheek, on an arm from the shoulder: up, then folded down (beckoning)
    up = (i % 2 == 0) if kind in ("walk", "knead") else True
    W_ = (255, 255, 252)
    arm = ([".BBB", "BwwwB", "BwpwB", "BwwwB", ".BwwB", ".BwwB", ".BwwB", ".BwwB", ".BwwB"] if up else
           ["", "", ".BBB", "BwwwB", "BwpwB", "BwwwB", ".BwwB", ".BwwB", ".BwwB"])
    for j, row in enumerate(arm):
        for k, c in enumerate(row):
            x, y = 18 + k, 3 + j
            if c != "." and 0 <= x < N:
                g[y][x] = OUTLINE if c == "B" else W_ if c == "w" else EAR_IN
    if kind == "happy":
        put(g, 1, 2 + i % 2, [".y.", "yYy", ".y."])
        put(g, 20, 1 + (i + 1) % 2, ["w"])
    return g


# ---------------------------------------------------------------- 3. 마녀 (검은 고양이)
BLACK = {LIGHT: (92, 88, 112), FUR: (52, 50, 66), DARK: (34, 32, 46), OUTLINE: (14, 12, 22), MUZZLE: (70, 66, 88)}
HAT = {"up": ["......pP.....",
              ".....ppP.....",
              "....pppP.....",
              "....ppppP....",
              "...ppppppP...",
              "...yyygyyy...",
              "pppppppppppPP"],
       "tilt": [".........pP..",
                "........ppP..",
                ".......pppP..",
                "......ppppP..",
                "....ppppppP..",
                "...yyyyygyy..",
                ".ppppppppppPP"],
       "bend": [".........pP..",
                "........pP...",
                ".......ppP...",
                "....ppppP....",
                "...ppppppP...",
                "...yyygyyy...",
                "pppppppppppPP"]}


def witch(g, kind, i):
    for y in range(N):
        for x in range(N):
            c = g[y][x]
            if c in BLACK:
                g[y][x] = BLACK[c]
            elif c == EYE:
                g[y][x] = PAL["g"]
    if kind == "curl":  # the hat lies on the floor beside the curled-up cat
        put(g, 0, 17, ["..pP.", ".ppP.", "ppppP", "yygyy", "ppppPP"[:5]], over=False)
        return g
    y0, x0, x1 = head_top(g)
    c = (x0 + x1) // 2
    shape = "tilt" if kind == "held" else ("bend" if kind == "walk" and i % 2 else "up")
    put(g, c - 6, y0 - 6, HAT[shape])
    if kind == "happy":  # sparkles off the tip of the hat
        for k, (sx, sy) in enumerate(((c + 3, 0), (c - 5, 1), (c + 6, 3))):
            if (i + k) % 2 == 0:
                put(g, sx, sy, ["q"], over=False)
    return g


# ---------------------------------------------------------------- 4. 닌자
def ninja(g, kind, i):
    eyes = eyes_of(g)
    if kind == "curl":
        band = None
    else:
        ys = [y for _, y in eyes] or [10, 11]
        band = (min(ys) - 1, max(ys))
    hood_top, hood_bot = 0, N - 1
    for y in range(hood_top, hood_bot + 1):
        for x in range(N):
            c = g[y][x]
            if band and band[0] <= y <= band[1]:
                continue
            if c in FURS + (MUZZLE, NOSE):
                g[y][x] = PAL["m"] if c == LIGHT else PAL["N"] if c == DARK else PAL["n"]
    if kind == "curl":  # curled up: a hooded ball, the knot tails droop
        for y in range(8, N):
            for x in range(N):
                if g[y][x] in FURS:
                    g[y][x] = PAL["N"] if g[y][x] == DARK else PAL["n"]
        put(g, 0, 15, ["rr", ".r"], over=False)
        return g
    # the red knot at the back of the head and its two tails, streaming out behind
    ky = band[0] - 1 if band else 8
    flutter = (i % 2) if kind in ("walk", "knead") else 0
    put(g, 2, ky, ["R"])
    if kind == "held":
        put(g, 0, ky + 1, ["r.", "rr", ".r"], over=False)
    else:
        put(g, 0, ky - 1 + flutter, ["rr.", "..r"], over=False)
        put(g, 0, ky + 1 - flutter, ["r..", ".r."], over=False)
    if kind == "happy":  # poof! a puff of smoke
        for sx, sy in ((1, 18 - i % 2), (19, 19 - (i + 1) % 2), (0, 13), (20, 14)):
            put(g, sx, sy, [".s.", "sSs"], over=False)
    return g


OUTFITS = [("상자", "상자 속에 쏙", box), ("마네키네코", "방울 딸랑, 손짓 까딱", maneki),
           ("마녀", "검은 털, 노란 눈, 보라 고깔모자", witch), ("닌자", "복면, 빨간 매듭 휘날림", ninja)]
COLS = [("걷기", "", "walk"), ("기쁨", "_happy", "happy"), ("들어 올리기", "_held", "held"),
        ("꾹꾹이", "_knead", "knead"), ("잠", "_curl", "curl")]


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
    Z, CW, LW, RH = 6, 200, 190, (N + 12) * 6 + 16
    W, H = LW + CW * len(COLS), 100 + RH * len(OUTFITS)
    os.makedirs(OUT, exist_ok=True)
    frames = []
    for t in range(12):
        i = t % 6
        im = Image.new("RGB", (W, H), (255, 248, 236)); d = ImageDraw.Draw(im)
        d.text((18, 12), "고양이 옷 시안: 상자, 마네키네코, 마녀, 닌자", font=F, fill=(40, 60, 80))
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
    frames[0].save(os.path.join(OUT, "고양이-옷-시안.gif"), save_all=True, append_images=frames[1:], duration=200, loop=0)
    frames[0].save(os.path.join(OUT, "고양이-옷-시안.png"))
    print("saved")
