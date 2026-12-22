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
PAL = {"W": (246, 246, 250), "j": (120, 74, 40), "K": (190, 160, 60), "O": (176, 116, 14), "t": (214, 168, 108), "T": (168, 120, 66), "u": (236, 200, 146), "k": (120, 80, 40),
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
            if c != "." and 0 <= y < len(g) and 0 <= x < N and (over or not solid(g[y][x])):
                g[y][x] = PAL[c]


def rows_of(g):
    return [y for y in range(N) if any(solid(c) for c in g[y])]


def eyes_of(g):
    return [(x, y) for y in range(N) for x in range(N) if g[y][x] == EYE]


def head_top(g):
    """the top row of the head between the ears (the long outline across)"""
    for y in range(len(g)):
        xs = [x for x in range(N) if g[y][x] in (OUTLINE, BLACK_OUTLINE)]
        if len(xs) >= 6 and max(xs) - min(xs) >= 8 and all(g[y][x] in (OUTLINE, BLACK_OUTLINE) for x in range(min(xs) + 6, min(xs) + 9)):
            return y, min(xs), max(xs)
    return 7, 8, 14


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


# ---------------------------------------------------------------- 1. 상자
# a closed parcel box walking about with a cat inside: only the ear tips poke out of the top,
# two eyes shine in the dark handle hole, and the cat's feet patter along underneath
BOX_TOP, BOX_X = 7, 1
PAL.update({"e": (236, 214, 160), "E": (196, 170, 116), "h": (40, 28, 20), "l": (252, 250, 244), "L": (150, 150, 160)})


def parcel(h, slot="eyes", flap=0):
    w = 21
    rows = []
    for j in range(h):
        if j == 0:
            r = "." + "T" * (w - 2) + "."
        elif j == 1 + flap:
            r = "T" + "u" * 9 + "E" + "u" * 9 + "T"   # the top flaps, the seam taped down the middle
        elif j == h - 1:
            r = "T" * w
        else:
            r = "T" + "t" * (w - 2) + "T"
        rows.append(list(r))
    for j in range(2 + flap, min(5, h - 1)):  # the tape runs a little way down the front
        rows[j][10] = "e"
    if h >= 9:
        for k in range(6, 15):  # the handle hole
            rows[4][k] = "h"
            rows[5][k] = "h" if k not in (6, 14) else "t"
        if slot == "eyes":
            rows[4][8], rows[4][12] = "g", "g"
        elif slot == "happy":
            rows[4][7], rows[4][9], rows[4][11], rows[4][13] = "g", "g", "g", "g"
        for k, row in enumerate(["llll", "lLLl", "llll"]):  # the shipping label
            for m, c in enumerate(row):
                if 7 + k < h - 1:
                    rows[7 + k][14 + m] = c
    return ["".join(r) for r in rows]


def box(g, kind, i):
    if kind == "curl":
        feet = N - 1
    else:
        feet = max(y for y in range(N) if any(g[y][x] == OUTLINE for x in range(N))) - 1
    top = BOX_TOP + (1 if kind == "curl" else 0)
    bob = (i % 2) if kind == "walk" else 0
    dx = (0, 0, 1, 0, -1)[i % 5] if kind == "walk" else 0
    ears = {(x, y): g[y][x] for y in range(N) for x in range(N) if y < top and solid(g[y][x])}
    keep = {} if kind == "curl" else {(x, y): g[y][x] for y in range(feet, N) for x in range(N) if solid(g[y][x])}
    for y in range(N):
        for x in range(N):
            g[y][x] = None
    wig = (i % 2) if kind in ("happy", "knead") else 0
    for (x, y), c in ears.items():  # ear tips: a twitch when happy, flattened when asleep
        yy = y + bob + (2 if kind == "curl" else 0) + (wig if x > 11 else 0)
        if 0 <= yy < top + bob and 0 <= x + dx < N:
            g[yy][x + dx] = c
    for (x, y), c in keep.items():
        g[y][x] = c
    h = (feet - top - bob + 1) if kind != "curl" else N - top
    slot = {"happy": "happy", "curl": "shut"}.get(kind, "eyes")
    if kind == "held":
        slot = "eyes" if i % 2 else "happy"
    put(g, BOX_X + dx, top + bob, parcel(h, slot, flap=(i % 2) if kind == "knead" else 0))
    if kind == "curl":
        put(g, 19, 2, ["k.", ".k"], over=False)
    if kind == "happy":
        put(g, 20, 2 + i % 2, ["y"], over=False)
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
    swing = 0  # the bell stays put on the collar (2026-12-22 사용자: 들썩이기보다 붙어 있게)
    for x in (min(xs), max(xs)):  # the collar wraps round: darker at its ends
        if g[neck][x] == PAL["r"]:
            g[neck][x] = PAL["R"]
    bell = [".OYO.", "OwyyO", "OyyyO", ".OkO."]  # a round gold bell with a shine and the slit at the bottom
    if kind == "loaf":
        put(g, 11 + swing, neck + 1, bell)
        return g
    put(g, 11 + swing, neck + 1, bell)
    if kind == "happy":
        put(g, 1, 2 + i % 2, [".y.", "yYy", ".y."])
        put(g, 20, 1 + (i + 1) % 2, ["w"])
    return g


# ---------------------------------------------------------------- 3. 마녀 (검은 고양이)
BLACK_OUTLINE = (14, 12, 22)
BLACK = {LIGHT: (92, 88, 112), FUR: (52, 50, 66), DARK: (34, 32, 46), OUTLINE: (14, 12, 22), MUZZLE: (70, 66, 88)}
def witch(g, kind, i):
    """a black cat with yellow eyes under a big floppy witch's hat: a wide drooping brim over the head
    and a tall crumpled cone that bends over at the tip. The picture is T rows taller (skin["rise"])."""
    for y in range(N):
        for x in range(N):
            c = g[y][x]
            if c in BLACK:
                g[y][x] = BLACK[c]
            elif c == EYE:
                g[y][x] = PAL["g"]
    g = [[None] * N for _ in range(T_WITCH)] + g
    if kind == "curl":  # asleep under the hat like a little tent, the brim resting on its back
        put(g, 0, T_WITCH + 4, BIG_HAT[4:9] + [BIG_HAT[9], BIG_HAT[10], BIG_HAT[11]])
        return g
    y0, x0, x1 = head_top(g)
    hat = [r for r in BIG_HAT]
    put(g, 0, y0 - 10, hat)  # it sits on the head and goes with it (no bobbing of its own)
    for x in range(N):  # the brim's shadow on the forehead just under it
        y = y0 + 2
        if g[y][x] in BLACK.values() and g[y][x] != BLACK[OUTLINE]:
            g[y][x] = BLACK[DARK]
    if kind == "happy":  # sparkles off the hat
        for k, (sx, sy) in enumerate(((19, 1), (5, 3), (21, 6))):
            if (i + k) % 2 == 0:
                put(g, sx, sy, ["q"], over=False)
    return g


T_WITCH = 6
# 23 wide: the cone bends over to the right at the tip, a gold band, the wide brim (lighter on top) whose
# ends droop down beside the cheeks
BIG_HAT = ["..............pP.......",
           "............ppP........",
           "..........pppP.........",
           ".........ppppP.........",
           "........pppppP.........",
           "........ppppppP........",
           ".......pppppppP........",
           ".......yyyyygyy........",
           "...qqqqqqqqqqqqqqqq....",
           ".qqqqqqqqqqqqqqqqqqqqq.",
           "pppppppppppppppppppppPP",
           "pP...................PP"]
TIP_SWAY = (".............pP........", "...........ppP.........")
BRIM_UP = "......................."



# ---------------------------------------------------------------- 4. 닌자
def ninja(g, kind, i):
    """구름 망토, drawn the bear way: the cloaked body below the chin is drawn row by row (not recoloured fur).
    A high collar stands up beside the cheeks with its red lining, the cloak flares a dot at the hem so the
    silhouette changes, the front seam and two folds run down it, it is shaded dark at the back and lit at the
    front edge, the red clouds are printed on the cloth (cut by its edges, darker on the shaded side), the feet
    peek out under the hem and the tail out behind. The hem swings a step behind on a walk."""
    O, K, k, L = (14, 12, 22), (22, 22, 30), (38, 38, 50), (70, 70, 88)
    red, red_dk, white, white_dk = (214, 36, 44), (150, 22, 30), (246, 246, 250), (176, 176, 186)
    CLOTH = (K, k, L)
    if kind == "curl":
        for y in range(9, N):
            for x in range(N):
                if g[y][x] in FURS:
                    g[y][x] = {LIGHT: L, FUR: k, DARK: K}[g[y][x]]
                elif g[y][x] == OUTLINE and y > 9:
                    g[y][x] = O
        cloud_on(g, 4, 15, CLOTH, red, red_dk, white, white_dk)
        return g
    # where the body sits in this frame (some walk frames are a dot higher)
    dy = next((y for y in range(12, 18) if g[y][2] == OUTLINE and g[y][3] == OUTLINE), 15) - 15
    sway = 0  # the cloak goes with the body, no swinging of its own
    edges = {15: (4, 20), 16: (4, 20), 17: (4, 20), 18: (4, 20), 19: (3, 21), 20: (3 + min(0, sway), 21 + max(0, sway))}
    for y, (l, r) in edges.items():
        yy = y + dy
        for x in range(l, r + 1):
            if x in (l, r):
                c = O
            elif x == l + 1 or (x < 8 and y >= 18):
                c = K
            elif x == r - 1:
                c = L
            else:
                c = k
            if x == 11 and y >= 15 or x in (9,) and y >= 19:  # the front seam, a fold
                c = K
            g[yy][x] = c
    hem = 20 + dy
    for x in range(edges[20][0], edges[20][1] + 1):  # the hem's bottom edge, a dot of zigzag
        g[hem][x] = O if (x + i) % 4 else K
    if hem + 1 < N:
        for x in range(N):  # under the hem: only the feet
            if g[hem + 1][x] in FURS + (OUTLINE,) and not (5 <= x <= 9 or 14 <= x <= 18):
                g[hem + 1][x] = None
    # the high collar beside the cheeks, red lining inside
    for y, cells in ((13, {2: O, 3: K, 19: K, 20: O}), (14, {1: O, 2: K, 3: red_dk, 4: O, 18: O, 19: red_dk, 20: K, 21: O})):
        for x, c in cells.items():
            g[y + dy][x] = c
    cloud_on(g, 12, 16 + dy, CLOTH, red, red_dk, white, white_dk)   # the big cloud on the front
    cloud_on(g, 1 + (sway if kind == "walk" else 0), 17 + dy, CLOTH, red, red_dk, white, white_dk)  # one wrapping round the back
    # the headband with the scratched plate, its ends out behind
    eyes = eyes_of(g)
    ys = [y for _, y in eyes] or [10, 11]
    top = min(ys) - 2
    for y in (top, top + 1):
        for x in range(N):
            if g[y][x] in FURS:
                g[y][x] = PAL["N"] if y == top + 1 else PAL["n"]
        for x in range(12, 17):
            if g[y][x] in (PAL["n"], PAL["N"]):
                g[y][x] = (236, 238, 246) if y == top else (176, 180, 196)
    g[top][13], g[top][14], g[top + 1][15] = PAL["N"], PAL["N"], PAL["N"]
    put(g, 0, top, ["nn"], over=False)  # the knot's short ends, close to the head
    if kind == "knead":  # paws come out from under the cloak's front to knead
        px = 9 if i % 2 == 0 else 13
        for x in (px, px + 1):
            g[hem][x] = LIGHT
            g[hem + 1][x] = OUTLINE
    if kind == "happy":
        for px, py in ((0, 19 - i % 2), (20, 19 - (i + 1) % 2)):
            put(g, px, py, [".s.", "sSs"], over=False)
    return g


def cloud_on(g, x0, y0, cloth, red, red_dk, white, white_dk):
    """a red cloud edged in white printed on the cloak: cut off where the cloth ends, darker on its dark side"""
    shape = ["..WW...", ".WrrWW.", "WrrrrrW", ".WWWWW."]
    K = cloth[0]
    for j, row in enumerate(shape):
        for i, c in enumerate(row):
            x, y = x0 + i, y0 + j
            if c == "." or not (0 <= x < N and 0 <= y < N) or g[y][x] not in cloth:
                continue
            dark = g[y][x] == K
            g[y][x] = (red_dk if dark else red) if c == "r" else (white_dk if dark else white)


# ---------------------------------------------------------------- 5. 하치와레 (오마주)
HW_WHITE = {LIGHT: (252, 252, 255), FUR: (246, 246, 250), DARK: (214, 216, 228)}
HW_BLUE = {LIGHT: (128, 162, 214), FUR: (96, 132, 190), DARK: (70, 100, 156)}


def hachiware(g, kind, i):
    """an homage: a white cat with a blue cap of fur split down the middle of the forehead (the 'hachiware'
    coat), the split widening down to the eyes, blue ears and cheeks' sides, rosy cheeks. Fur only, so it moves
    with the body."""
    eyes = eyes_of(g)
    if eyes:
        ex = [x for x, _ in eyes]
        cx = (min(ex) + max(ex)) / 2
        etop, ebot = min(y for _, y in eyes), max(y for _, y in eyes)
    else:  # eyes shut (curl, sleepy): guess from the face
        cx, etop, ebot = 14.5, 10, 11
        if kind == "curl":
            cx, etop, ebot = 15, 13, 14
    head_row = head_top(g)[0] if kind != "curl" else 0
    split_top = max(etop - 3, head_row + 1)
    for y in range(N):
        for x in range(N):
            c = g[y][x]
            if c not in FURS:
                continue
            in_ears = y <= head_row  # the ears stay all blue: the split starts below them
            blue = y <= ebot and (in_ears or not (y >= split_top and abs(x + 0.5 - cx - 0.5) <= (y - split_top) * 0.7 + 0.5))
            if kind == "curl":
                blue = blue and y >= 6
            g[y][x] = (HW_BLUE if blue else HW_WHITE)[c]
    for y in range(N):  # the right ear is seen from its back at this angle: no pink inside, just blue
        for x in range(12, N):
            if g[y][x] == EAR_IN:
                g[y][x] = HW_BLUE[FUR]
    if kind != "curl":  # rosy cheeks under the eyes
        for x in (int(cx) - 5, int(cx) + 5):
            if 0 <= x < N and g[ebot + 2][x] in HW_WHITE.values():
                g[ebot + 2][x] = (250, 150, 170)
    return g


OUTFITS = [("상자", "상자 속에 쏙", box), ("마네키네코", "얼룩무늬, 빨간 목줄, 금방울", maneki),
           ("마녀", "검은 털, 노란 눈, 큰 마녀 모자", witch), ("닌자", "구름 망토, 머리띠", ninja),
           ("하치와레", "가운데가 갈라진 파란 머리털", hachiware)]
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
    Z, CW, LW, RH = 6, 200, 190, (N + 12 + T_WITCH) * 6 + 16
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
                im.paste(big, (LW + CW * k + (CW - big.width) // 2, y + 6 + T_WITCH * Z - (big.height - (N + 12) * Z)), big)
        frames.append(im)
    frames[0].save(os.path.join(OUT, "고양이-옷-시안.gif"), save_all=True, append_images=frames[1:], duration=200, loop=0)
    frames[0].save(os.path.join(OUT, "고양이-옷-시안.png"))
    print("saved")
