"""닭 옷 시안 (2026-12-22, 사용자가 고른 다섯 벌): 비둘기, 치킨버켓, 헤이헤이 느낌(멍한 수탉), 칠색조 느낌(무지개 새),
불닭 느낌(검은 매운 닭). 캐릭터·상표 이름과 로고는 넣지 않고 느낌만. 옷은 몸에 붙어 같이 움직여요(고양이 때 사용자가 정함:
따로 들썩이지 않게). 닭 칸은 19칸.
    python chicken_outfits_sian.py [out folder]"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.normpath(os.path.join(HERE, "..", "..", "desktop", "skins"))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "옷-시안")
N = 19
RING = (255, 255, 255)
OUTLINE, COMB, BODY, SHADE = (74, 48, 54), (232, 65, 79), (250, 246, 240), (217, 204, 196)
EYE, BEAK, ORANGE = (0, 0, 0), (255, 194, 51), (240, 138, 36)
FEATHER = (BODY, SHADE)
EMPTY = (None, RING)


def sheet(name):
    return Image.open(os.path.join(SK, f"닭{name}.png")).convert("RGBA")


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


def beak_row(g):
    b = find(g, BEAK)
    return min(y for _, y in b) if b else 9


def wing_cells(g):
    """the wing drawn on the body: the shade line rows under the beak, inside the body (x 5..12)"""
    by = beak_row(g)
    return [(x, y) for y in range(by + 1, by + 5) for x in range(5, 13) if g[y][x] == SHADE]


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


def no_comb(g):
    """take the red comb off: the head's top becomes a smooth outline"""
    cy = [y for _, y in find(g, COMB)]
    if not cy:
        return
    top = max(cy)  # the comb's bottom row is the head's top
    for y in range(0, top):
        for x in range(N):
            g[y][x] = None
    for x in range(N):
        if g[top][x] == COMB:
            g[top][x] = OUTLINE
    for x in range(N):  # the gap under the comb's lobes
        if g[top + 1][x] == RING and 2 < x < 16:
            g[top + 1][x] = BODY


# ---------------------------------------------------------------- 1. 비둘기
def pigeon(g, kind, i):
    head_c, body_c, shade_c, dark = (150, 158, 180), (182, 188, 202), (130, 136, 152), (86, 92, 108)
    green, purple = (86, 170, 140), (150, 100, 176)
    by = beak_row(g)
    no_comb(g)
    wing = set(wing_cells(g))
    for y in range(N):
        for x in range(N):
            c = g[y][x]
            if c == BODY:
                g[y][x] = head_c if y < by else body_c
            elif c == SHADE:
                g[y][x] = dark if (x, y) in wing else shade_c
            elif c == ORANGE and y > by + 3:
                g[y][x] = (214, 96, 110)  # pink-red feet
            elif c == ORANGE:
                g[y][x] = head_c  # no wattle
    for x, y in find(g, BEAK):
        g[y][x] = (70, 70, 82)
    bx = [x for x, y in find(g, (70, 70, 82)) if y == by]
    if bx:
        g[by - 1][min(bx)] = (236, 236, 240)  # the white bump above the beak
    for x, y in find(g, EYE):  # a thin orange rim on the eye's back side
        if 0 < x and g[y][x - 1] == head_c and g[y][x + 1] in (EYE, RING):
            g[y][x - 1] = (240, 150, 60)
    for y in (by + 1, by + 2):  # the shiny neck: green and purple on both sides
        for x in range(N):
            if g[y][x] == body_c and (x < 6 or x > 12):
                g[y][x] = green if y == by + 1 else purple
    wys = sorted({y for _, y in wing})
    if wys:  # two dark bars across the folded wing
        for x in range(6, 11):
            for y in (wys[0], wys[-1]):
                if g[y][x] == dark:
                    g[y][x] = (60, 62, 76)
            if g[wys[0] + 1][x] == body_c:
                g[wys[0] + 1][x] = shade_c
    return g


# ---------------------------------------------------------------- 2. 치킨버켓
BUCKET = ["OOOOOOOOOOOOOOOOO",
          "OwwwwwwwwwwwwwwwO",
          ".OrrwwrrwwrrwwrO.",
          ".OrrwwrllllrwwrO.",
          "..OrwwlllllwwrO..",
          "..OrwwrllllrwrO..",
          "..OrrwwrrwwrrwO..",
          "...OOOOOOOOOOO..."]
BUCKET_PAL = {"O": (110, 30, 36), "w": (250, 246, 240), "r": (214, 40, 48), "l": (255, 252, 244)}


def bucket(g, kind, i):
    by = beak_row(g)
    top = by + 2
    if kind == "sleep":
        top = by + 1
    for y in range(top, N - 3):
        for x in range(N):
            g[y][x] = None
    put(g, 1, top, BUCKET, BUCKET_PAL)
    # the wing tips rest on the rim (up over it when happy)
    up = 1 if kind == "happy" else 0
    for x in (2, 16):
        g[top - up][x] = SHADE
        g[top - 1 - up][x] = OUTLINE if g[top - 1 - up][x] in EMPTY else g[top - 1 - up][x]
    return g


# ---------------------------------------------------------------- 3. 헤이헤이 느낌 (멍한 수탉)
def derp(g, kind, i):
    head_c, body_c, shade_c = (236, 158, 72), (196, 104, 56), (146, 70, 40)
    tail_a, tail_b = (34, 56, 48), (70, 120, 96)
    by = beak_row(g)
    for y in range(N):
        for x in range(N):
            c = g[y][x]
            if c == BODY:
                g[y][x] = head_c if y <= by + 1 else body_c
            elif c == SHADE:
                g[y][x] = shade_c
            elif c == ORANGE and y <= by + 2:
                g[y][x] = COMB  # a red wattle
            elif c == ORANGE:
                g[y][x] = BEAK  # yellow legs
    wx = [x for x, y in find(g, COMB) if y > by]
    if wx:
        g[by + 2][wx[0]] = COMB  # the wattle hangs a dot lower
    # the blank stare: big white eyes, each tiny pupil looking its own way
    eyes = find(g, EYE)
    if len(eyes) >= 4 and kind not in ("sleep",):
        xs = sorted({x for x, _ in eyes})
        ey = min(y for _, y in eyes)
        left = [x for x in xs if x < 11]
        right = [x for x in xs if x >= 11]
        for grp, (px, py) in ((left, (0, 1)), (right, (1, 0))):
            if len(grp) >= 2:
                a = min(grp)
                for dx in (0, 1):
                    for dy in (0, 1):
                        g[ey + dy][a + dx] = (252, 252, 252)
                g[ey + py][a + px] = EYE
    # dark tail feathers with a green sheen behind
    put(g, 0, by + 1, ["ab", "ba", ".a"], {"a": tail_a, "b": tail_b})
    return g


# ---------------------------------------------------------------- 4. 칠색조 느낌 (무지개 새)
def rainbow(g, kind, i):
    red, red_dk, gold, gold_dk, green, green_dk = (236, 84, 58), (186, 52, 40), (255, 204, 64), (214, 150, 30), (80, 182, 112), (40, 120, 76)
    by = beak_row(g)
    wing = set(wing_cells(g))
    for y in range(N):
        for x in range(N):
            c = g[y][x]
            if c == BODY:
                belly = y >= by + 3 and 7 <= x <= 13
                g[y][x] = gold if belly else red
            elif c == SHADE:
                g[y][x] = green_dk if (x, y) in wing else red_dk
            elif c == COMB:
                g[y][x] = gold if y < 4 else gold_dk
    for x, y in wing:  # the wing: green feathers with a gold edge
        for yy in (y,):
            if g[yy - 1][x] == red and y == min(wy for _, wy in wing):
                pass
    wy = sorted({y for _, y in wing})
    if wy:
        for x in range(5, 12):
            if g[wy[0] + 1][x] in (red, gold):
                g[wy[0] + 1][x] = green
    # a rainbow tail: green, gold and red feathers behind
    put(g, 0, by + 1, ["gy", "yr", ".g"], {"g": green, "y": gold, "r": red})
    if kind == "happy":  # a rainbow sparkle
        for k, (x, y, c) in enumerate(((1, 2, red), (2, 1, gold), (16, 1, green), (17, 3, gold))):
            if (i + k) % 2 == 0 and not solid(g[y][x]):
                g[y][x] = c
    return g


# ---------------------------------------------------------------- 5. 불닭 느낌 (검은 매운 닭)
def spicy(g, kind, i):
    black, black_dk, ink = (70, 66, 78), (46, 44, 54), (22, 18, 24)
    by = beak_row(g)
    for y in range(N):
        for x in range(N):
            c = g[y][x]
            if c == BODY:
                g[y][x] = black
            elif c == SHADE:
                g[y][x] = black_dk
            elif c == OUTLINE:
                g[y][x] = ink
            elif c == ORANGE and y <= by + 2:
                g[y][x] = COMB  # red wattle
    for x, y in find(g, EYE):  # a white of the eye on the back side so black eyes show on black feathers
        if g[y][x - 1] == black:
            g[y][x - 1] = (246, 246, 246)
    # hot cheeks and a drop of sweat
    for x in (6, 15):
        if g[by + 1][x] == black:
            g[by + 1][x] = (220, 60, 60)
    if kind in ("walk", "happy", "held"):
        put(g, 16, 3, ["s", "S"], {"s": (150, 210, 255), "S": (90, 160, 230)}, over=False)
    if kind == "happy":  # the comb catches fire: flames flicker up from it
        comb = find(g, COMB)
        top = min(y for _, y in comb)
        for x in sorted({x for x, y in comb if y == top}):
            h = 2 if (x + i) % 2 else 1
            for k in range(1, h + 1):
                if top - k >= 0 and not solid(g[top - k][x]):
                    g[top - k][x] = (255, 214, 70) if k == h else (255, 140, 40)
    return g


# ---------------------------------------------------------------- 6. 티라노 잠옷
# the onesie's dino head, on top of the chicken's head; its snout pokes forward (right) over the face
HOOD = ["......LLLLLL.......",
        "....LLGGGGGGLL.....",
        "...LGGGGGGWKGGLLL..",
        "..LGGGGGGGGKGGGGGL.",
        "..LDDDDDDDDDDDDDDL."]


def trex(g, kind, i):
    green, green_dk, belly, line = (112, 186, 92), (74, 140, 66), (236, 232, 170), (38, 78, 44)
    tooth, spike = (255, 255, 250), (246, 150, 60)
    by = beak_row(g)
    no_comb(g)
    top = min(y for y in range(N) for x in range(N) if g[y][x] == OUTLINE)
    eyes = find(g, EYE)
    ey = min(y for _, y in eyes) if eyes else by - 2
    # the face shows through the dino's open mouth: from the teeth row to the wattle
    f_top, f_bot = ey - 1, by + 1
    for y in range(N):
        for x in range(N):
            c = g[y][x]
            face = f_top <= y <= f_bot and 5 <= x <= 16
            if c == OUTLINE:
                g[y][x] = line
            elif c == BODY and not face:
                g[y][x] = belly if (y >= by + 3 and 8 <= x <= 14) else green
            elif c == SHADE and not face:
                g[y][x] = green_dk
            elif c == SHADE and face:
                g[y][x] = BODY
    for x in range(5, 17):  # upper teeth hang down, lower teeth point up
        if g[f_top][x] in (BODY, SHADE) and x % 2 == 0:
            g[f_top][x] = tooth
        if g[f_top][x] == BODY:
            g[f_top][x] = green_dk  # the hood's shadow between the teeth
        if g[f_bot + 1][x] in (green, green_dk, belly):
            g[f_bot + 1][x] = green_dk
        if g[f_bot][x] == BODY and x % 2 == 1 and not (10 <= x <= 12):
            g[f_bot][x] = tooth
    for y in (f_top, f_bot):  # the mouth's corners: green cheeks of the hood
        for x in (5, 16):
            if g[y][x] not in EMPTY and g[y][x] != line:
                g[y][x] = green
    # the hood
    for y in range(0, top + 1):
        for x in range(N):
            g[y][x] = None
    put(g, 0, top - 4, HOOD, {"L": line, "G": green, "D": green_dk, "K": (20, 20, 20), "W": (255, 255, 255)})
    # orange spikes down the back (left side)
    for y in (top - 2, top + 1, top + 4, top + 7):
        xs = [x for x in range(N) if 0 <= y < N and g[y][x] == line]
        if xs and xs[0] >= 2:
            x = xs[0]
            g[y][x - 1] = spike
            g[y][x - 2] = line
            if not solid(g[y - 1][x - 1]):
                g[y - 1][x - 1] = line
            if y + 1 < N and not solid(g[y + 1][x - 1]):
                g[y + 1][x - 1] = line
    # a thick tail out the back
    ty = by + 3
    put(g, 0, ty, ["L..", "GLL", "LGG"], {"L": line, "G": green}, over=False)
    return g


OUTFITS = [("비둘기", "회색 깃털, 초록·보라 목, 날개 줄무늬", pigeon), ("치킨버켓", "빨간 줄무늬 통에 쏙", bucket),
           ("헤이헤이 느낌", "멍한 눈의 수탉", derp), ("칠색조 느낌", "빨강·금색·초록 무지개 새", rainbow),
           ("불닭 느낌", "검은 닭, 땀 삐질, 기쁘면 볏에 불", spicy),
           ("티라노 잠옷", "초록 공룡 후드, 이빨, 등 가시, 꼬리", trex)]
COLS = [("걷기", "", "walk"), ("기쁨", "_happy", "happy"), ("들어 올리기", "_held", "held"), ("놀람", "_oops", "mood"),
        ("잠", "_sleep", "sleep")]


def wing_parts(g):
    """the folded wing on the side: its inside (drawn in body colour on the white hen, so on a coloured
    outfit it looked empty) and the white sticker gaps tucked between the wing and the back"""
    by = beak_row(g)
    edge = [(x, y) for y in range(by + 1, by + 6) for x in range(5, 13) if g[y][x] == SHADE]
    inner = []
    for y in {y for _, y in edge}:
        xs = sorted(x for x, yy in edge if yy == y)
        if len(xs) >= 2 and xs[-1] - xs[0] > 1 and all(g[y][x] == BODY for x in range(xs[0] + 1, xs[-1])):
            inner += [(x, y) for x in range(xs[0] + 1, xs[-1])]
    gaps = [(x, y) for y in range(by, by + 6) for x in range(1, N - 1)
            if g[y][x] == RING and solid(g[y][x - 1]) and solid(g[y][x + 1])
            and solid(g[y - 1][x]) | solid(g[y + 1][x])]
    return inner, gaps


# the wing's inside and the colour that fills a gap behind it, per outfit
WING = {"pigeon": ((130, 136, 152), (86, 92, 108)), "derp": ((168, 84, 46), (146, 70, 40)),
        "rainbow": ((80, 182, 112), (186, 52, 40)), "spicy": ((46, 44, 54), (46, 44, 54)),
        "trex": ((74, 140, 66), (74, 140, 66))}


def frame(fn, name, kind, i):
    s = sheet(name)
    n = s.width // N
    g = grid_of(cell(s, i % n))
    inner, gaps = wing_parts(g)
    g = fn(g, kind, i)
    if fn.__name__ in WING:
        fill, gap = WING[fn.__name__]
        for x, y in inner:
            if solid(g[y][x]):
                g[y][x] = fill
        for x, y in gaps:
            if g[y][x] == RING:
                g[y][x] = gap
    return g


if __name__ == "__main__":
    def font(size, bold=False):
        for f in (("C:/Windows/Fonts/malgunbd.ttf" if bold else "C:/Windows/Fonts/malgun.ttf"),
                  "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"):
            if os.path.exists(f):
                return ImageFont.truetype(f, size)
        return ImageFont.load_default()
    F, FM, FS = font(26, True), font(20, True), font(15)
    Z, CW, LW, RH = 7, 190, 230, (N + 12) * 7 + 16
    W, H = LW + CW * len(COLS), 100 + RH * len(OUTFITS)
    os.makedirs(OUT, exist_ok=True)
    frames = []
    for t in range(10):
        i = t % 5
        im = Image.new("RGB", (W, H), (255, 248, 236)); d = ImageDraw.Draw(im)
        d.text((18, 12), "닭 옷 시안: 비둘기, 치킨버켓, 헤이헤이 느낌, 칠색조 느낌, 불닭 느낌, 티라노", font=F, fill=(40, 60, 80))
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
    frames[0].save(os.path.join(OUT, "닭-옷-시안.gif"), save_all=True, append_images=frames[1:], duration=200, loop=0)
    frames[0].save(os.path.join(OUT, "닭-옷-시안.png"))
    print("saved")
