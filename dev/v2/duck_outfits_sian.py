"""오리 옷 시안 (2026-12-22, 사용자가 고른 네 벌): 흰오리, 오리너구리, 목욕 오리(고무 오리), 북경오리(구운 오리, 쪽파, 접시째).
옷은 몸에 붙어 같이 움직여요(고양이 때 사용자가 정함). 오리 칸은 19칸이고 몸은 닭과 같아요.
원래 오리도 날개를 선으로만 그려서, 옷을 입히면 날개 안쪽을 옷 색으로 채워요(닭 옷 때 사용자 지적).
    python duck_outfits_sian.py [out folder]"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.normpath(os.path.join(HERE, "..", "next", "skins"))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "옷-시안")
N = 19
RING = (255, 255, 255)
OUTLINE, BODY, LIGHT, SHADE = (74, 53, 14), (255, 204, 75), (255, 230, 138), (211, 166, 53)
EYE, BILL, BILL_DK = (0, 0, 0), (255, 138, 46), (217, 96, 30)
EMPTY = (None, RING)


def sheet(name):
    return Image.open(os.path.join(SK, f"오리{name}.png")).convert("RGBA")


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


def bill_row(g):
    b = find(g, BILL)
    return min(y for _, y in b) if b else 9


def head_top(g):
    """the head's top outline row (under the tuft)"""
    for y in range(len(g)):
        if sum(1 for x in range(N) if g[y][x] == OUTLINE) >= 6:
            return y
    return 4


def wing_parts(g):
    """the folded wing's inside (body colour on the plain duck, so it looks empty on an outfit)"""
    by = bill_row(g)
    edge = [(x, y) for y in range(by + 1, by + 6) for x in range(5, 13) if g[y][x] == SHADE]
    inner = []
    for y in {y for _, y in edge}:
        xs = sorted(x for x, yy in edge if yy == y)
        if len(xs) >= 2 and xs[-1] - xs[0] > 1 and all(g[y][x] == BODY for x in range(xs[0] + 1, xs[-1])):
            inner += [(x, y) for x in range(xs[0] + 1, xs[-1])]
    return inner


def no_tuft(g):
    top = head_top(g)
    for y in range(top):
        for x in range(N):
            g[y][x] = None
    for x in range(N):
        if g[top][x] not in EMPTY and g[top][x] != OUTLINE:
            g[top][x] = OUTLINE
    return top


def recolour(g, pal):
    for y in range(len(g)):
        for x in range(N):
            if g[y][x] in pal:
                g[y][x] = pal[g[y][x]]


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


# ---------------------------------------------------------------- 1. 흰오리
def white(g, kind, i):
    recolour(g, {BODY: (250, 248, 244), LIGHT: (255, 255, 255), SHADE: (206, 204, 210), OUTLINE: (70, 66, 74)})
    for x, y in find(g, (255, 255, 255)):  # the light patch: a pale grey so it still reads as a highlight
        if y < len(g) - 3 and solid(g[y][x - 1]) and solid(g[y][x + 1]):
            g[y][x] = (236, 236, 242)
    return g


WINGS = {"white": (226, 226, 232)}


# ---------------------------------------------------------------- 2. 오리너구리
def platypus(g, kind, i):
    fur, fur_dk, fur_lt, line = (164, 108, 66), (122, 76, 44), (196, 142, 92), (60, 38, 24)
    bill, bill_dk = (62, 66, 80), (38, 40, 52)
    by = bill_row(g)
    no_tuft(g)
    recolour(g, {BODY: fur, LIGHT: fur_lt, SHADE: fur_dk, OUTLINE: line, BILL: bill, BILL_DK: bill_dk})
    # the bill: flat and wide like a paddle, poking out past the face, with a nostril
    for y in (by, by + 1):
        for x in range(10, N):
            if g[y][x] in (bill, bill_dk) or (x >= 10 and solid(g[y][x])) or x >= 15:
                g[y][x] = bill if y == by else bill_dk
        g[y][N - 1] = line
    for x in range(10, N - 1):
        g[by + 2][x] = line if g[by + 2][x] in EMPTY or x > 15 else g[by + 2][x]
    g[by - 1][N - 1] = None if g[by - 1][N - 1] in EMPTY else g[by - 1][N - 1]
    for x in range(15, N):
        if not solid(g[by - 1][x]):
            g[by - 1][x] = line
    g[by][16] = (20, 20, 26)
    # feet: dark webbed
    for x, y in find(g, (217, 96, 30)):
        g[y][x] = bill_dk
    # a flat beaver tail out the back, criss-crossed
    ty = by + 3
    put(g, 0, ty, ["LL.", "TtL", "tTL", "LL."], {"L": line, "T": (104, 64, 36), "t": (140, 90, 54)}, over=False)
    return g


WINGS["platypus"] = (146, 94, 56)


# ---------------------------------------------------------------- 3. 목욕 오리 (고무 오리)
def bath(g, kind, i):
    yel, yel_dk, shine = (255, 214, 20), (232, 168, 0), (255, 250, 210)
    recolour(g, {BODY: yel, LIGHT: (255, 236, 120), SHADE: yel_dk, OUTLINE: (120, 76, 0)})
    top = head_top(g)
    for x, y in ((5, top + 2), (6, top + 2), (5, top + 3)):  # glossy shine on the head
        if g[y][x] in (yel, (255, 236, 120)):
            g[y][x] = shine
    # a little hill of foam on the head, over the tuft
    for y in range(top):
        for x in range(N):
            g[y][x] = None
    foam = ["...ww.ww...", "..wWWwWWw..", ".wWWWWWWWw.", "wWWWWWWWWWw"]
    put(g, 4, top - 3, foam, {"w": (176, 214, 236), "W": (246, 252, 255)})
    if kind == "happy":  # bubbles float up
        for k, (x, y) in enumerate(((2, 2), (16, 1), (17, 4))):
            if (i + k) % 2 == 0 and not solid(g[y][x]):
                g[y][x] = (150, 210, 245)
    # a water drop on the tail
    drop_y = bill_row(g) + 4
    put(g, 0, drop_y, ["b", "B"], {"b": (140, 200, 245), "B": (70, 140, 220)}, over=False)
    return g


WINGS["bath"] = (246, 190, 0)


# ---------------------------------------------------------------- 4. 북경오리 (구운 오리)
def peking(g, kind, i):
    skin, skin_dk, skin_lt, line = (204, 112, 40), (156, 74, 26), (236, 160, 72), (86, 40, 14)
    no_tuft(g)
    recolour(g, {BODY: skin, LIGHT: skin_lt, SHADE: skin_dk, OUTLINE: line})
    by = bill_row(g)
    top = head_top(g)
    for x, y in ((5, top + 1), (6, top + 1), (5, top + 2)):  # glossy roast shine
        if 0 <= y < len(g) and g[y][x] == skin:
            g[y][x] = (250, 200, 120)
    # green onions wrapped round the neck, the ends sticking out at the back
    for x in range(N):
        y = by + 1
        if g[y][x] in (skin, skin_dk, skin_lt):
            g[y][x] = (120, 196, 80) if x % 3 else (210, 240, 170)
    put(g, 0, by, ["gg", ".g"], {"g": (90, 170, 60)}, over=False)
    # fresh out of the oven: steam curls up off its back, the wisps wave a little each frame
    wisp = [["s.", ".s", "s.", ".s"], [".s", "s.", ".s", "s."]]
    for k, x in enumerate((5, 9, 13)):
        rows = wisp[(i + k) % 2]
        h = 4 if k == 1 else 3
        put(g, x, top - h, rows[:h], {"s": (176, 182, 198) if k % 2 else (198, 204, 218)}, over=False)
    # it walks on its plate: the feet stand on a white plate with a blue rim
    if kind != "held":
        base = len(g) - 2
        for y in range(base, len(g)):
            for x in range(N):
                if g[y][x] == RING:
                    g[y][x] = None
        put(g, 0, base, ["BPpPPPPPPPPPPPPPpPB", ".BBBBBBBBBBBBBBBBB."],
            {"P": (250, 250, 252), "p": (220, 226, 236), "B": (90, 130, 200)})
    return g


WINGS["peking"] = (180, 92, 32)


OUTFITS = [("흰오리", "하얀 깃털, 주황 부리", white), ("오리너구리", "갈색 털, 넓적한 부리, 비버 꼬리", platypus),
           ("목욕 오리", "반들반들 고무 오리, 머리에 거품", bath), ("북경오리", "노릇노릇 김 모락모락, 쪽파, 접시째", peking)]
COLS = [("걷기", "", "walk"), ("기쁨", "_happy", "happy"), ("들어 올리기", "_held", "held"), ("놀람", "_oops", "mood"),
        ("잠", "_sleep", "sleep")]


def frame(fn, name, kind, i):
    s = sheet(name)
    n = s.width // N
    g = grid_of(cell(s, i % n))
    inner = wing_parts(g)
    g = fn(g, kind, i)
    for x, y in inner:
        if solid(g[y][x]):
            g[y][x] = WINGS[fn.__name__]
    return g


if __name__ == "__main__":
    def font(size, bold=False):
        for f in (("C:/Windows/Fonts/malgunbd.ttf" if bold else "C:/Windows/Fonts/malgun.ttf"),
                  "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"):
            if os.path.exists(f):
                return ImageFont.truetype(f, size)
        return ImageFont.load_default()
    F, FM, FS = font(26, True), font(20, True), font(15)
    Z, CW, LW, RH = 7, 190, 240, (N + 12) * 7 + 16
    W, H = LW + CW * len(COLS), 100 + RH * len(OUTFITS)
    os.makedirs(OUT, exist_ok=True)
    frames = []
    for t in range(10):
        i = t % 5
        im = Image.new("RGB", (W, H), (255, 248, 236)); d = ImageDraw.Draw(im)
        d.text((18, 12), "오리 옷 시안: 흰오리, 오리너구리, 목욕 오리, 북경오리", font=F, fill=(40, 60, 80))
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
    frames[0].save(os.path.join(OUT, "오리-옷-시안.gif"), save_all=True, append_images=frames[1:], duration=200, loop=0)
    frames[0].save(os.path.join(OUT, "오리-옷-시안.png"))
    print("saved")
