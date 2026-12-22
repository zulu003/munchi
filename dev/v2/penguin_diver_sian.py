"""펭귄 옷 시안 6 (2026-12-21): 잠수부 펭귄. 물안경(유리 너머로 눈이 보임), 등에 노란 공기통, 옆으로 올라온 스노클,
발에는 파란 오리발. 걸을 때 오리발이 철퍽철퍽, 스노클에서 공기 방울이 뽀글, 기쁘면 방울이 왕창, 들면 물이 뚝뚝,
미끄럼은 헤엄치듯 방울이 뒤로 줄줄, 졸면 물안경을 이마로 올리고 꾸벅. 그림 칸은 펭귄 그대로(19칸).
    python penguin_diver_sian.py [out folder]"""
import os, runpy, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "옷-시안")
saved, sys.argv = sys.argv, [sys.argv[0], OUT]
C = runpy.run_path(os.path.join(HERE, "penguin_crown_sian.py"), run_name="lib")
sys.argv = saved
N, OUTLINE = C["N"], C["OUTLINE"]
PAL = {"g": (170, 228, 246), "G": (236, 252, 255), "f": (40, 58, 96), "s": (24, 30, 52),
       "y": (255, 210, 40), "Y": (214, 150, 10), "o": (255, 120, 40),
       "b": (54, 140, 255), "B": (24, 84, 190), "u": (150, 210, 255), "U": (90, 160, 230), "d": (110, 190, 255)}
EYE, GLINT = (0, 0, 0), (255, 255, 255)
BEAK = ((255, 177, 0), (224, 138, 0))
EMPTY = (None, (255, 255, 255))
BELLY = (244, 246, 248)
FUR = ((84, 110, 122), (58, 79, 90), (122, 150, 163))


def put(g, x0, y0, rows):
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c != "." and 0 <= y0 + j < len(g) and 0 <= x0 + i < N:
                g[y0 + j][x0 + i] = PAL[c]


def mask(g, up=False):
    """a diving mask round both eyes: dark frame, pale glass with the eyes still behind it, a strap to the back.
    up: pushed up onto the forehead (asleep)"""
    eyes = [(x, y) for y in range(N) for x in range(N) if g[y][x] == EYE]
    if not eyes:  # heart or star eyes: whatever is coloured on the face round the eyes
        plain = EMPTY + BEAK + (OUTLINE, BELLY) + FUR
        eyes = [(x, y) for y in range(4, 10) for x in range(4, N) if g[y][x] not in plain]
    if not eyes:
        return None
    keep = set(eyes)
    x0, x1 = min(x for x, _ in eyes) - 1, max(x for x, _ in eyes) + 1
    y0, y1 = min(y for _, y in eyes), max(y for _, y in eyes)
    if up:
        y0 = y1 = y0 - 2
        x0, x1 = x0 + 1, x1 - 1
    for y in range(y0 - 1, y1 + 2):
        for x in range(x0 - 1, x1 + 2):
            if not (0 <= y < N and 0 <= x < N) or g[y][x] in EMPTY or g[y][x] in BEAK:
                continue
            inside = y0 <= y <= y1 and x0 <= x <= x1
            if not inside:
                g[y][x] = PAL["f"]
            elif up or ((x, y) not in keep and g[y][x] != GLINT):
                g[y][x] = PAL["g"]
    for gx, gy in ((x1, y0), (x1 - 1, y0)):  # a shine on the glass
        if 0 <= gy < N and g[gy][gx] == PAL["g"]:
            g[gy][gx] = PAL["G"]
            break
    mid = (y0 + y1) // 2
    x = x0 - 2
    while x >= 0 and g[mid][x] not in EMPTY:  # strap back to the outline
        if g[mid][x] != OUTLINE:
            g[mid][x] = PAL["s"]
        x -= 1
    return x0, mid


def snorkel(g, top_x, top_y, bubbles=0, t=0):
    """a yellow tube up the side of the head, orange mouth on top, air bubbles out of it"""
    for y in range(top_y + 1, top_y + 6):
        if 0 <= y < N and 0 <= top_x < N:
            g[y][top_x] = PAL["y"]
            if 0 <= top_x - 1 < N and g[y][top_x - 1] in EMPTY:
                g[y][top_x - 1] = PAL["Y"]
    if 0 <= top_y < N:
        g[top_y][top_x] = PAL["o"]
        if top_x + 1 < N:
            g[top_y][top_x + 1] = PAL["o"]
    spots = [(1, -2), (3, -3), (2, -5), (4, -6)][:bubbles]
    for k, (dx, dy) in enumerate(spots):
        x, y = top_x + dx + (t + k) % 2, top_y + dy
        if 0 <= x < N and 0 <= y < N and g[y][x] in EMPTY:
            g[y][x] = PAL["u"]


def bubble(g, x, y, big=False):
    rows = [".u.", "uGu", ".u."] if big else ["u"]
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c != "." and 0 <= y + j < N and 0 <= x + i < N and g[y + j][x + i] in EMPTY:
                g[y + j][x + i] = PAL[c]


def tank(g):
    """a yellow air tank on the back (the left side), poking out past the outline"""
    rows = [y for y in range(N) if any(c not in EMPTY for c in g[y])]
    if not rows:
        return
    mid = (rows[0] + rows[-1]) // 2
    for j, row in enumerate([".o", "yY", "yY", "yY", "yY", "YY"]):
        y = mid - 2 + j
        for i, c in enumerate(row):
            if c != "." and 0 <= y < N and g[y][i] in EMPTY:
                g[y][i] = PAL[c]


def fins(g, slap=0, side=False):
    """the little orange feet become flat blue flippers that stick out past the feet"""
    feet = [(x, y) for y in range(N) for x in range(N) if g[y][x] in BEAK and (x < 6 if side else y >= N - 5)]
    for x, y in feet:
        g[y][x] = PAL["b"]
    if side:
        for x, y in feet:
            if 0 <= x - 1 < N and g[y][x - 1] in EMPTY:
                g[y][x - 1] = PAL["B"]
        return
    runs = []
    for x, y in sorted(feet, key=lambda p: (p[1], p[0])):
        if runs and runs[-1][2] == y and runs[-1][1] == x - 1:
            runs[-1][1] = x
        else:
            runs.append([x, x, y])
    centre = N // 2
    for a, b, y in runs:  # each flipper reaches out away from the body: light top, dark underside
        ext = 2 if slap else 1
        left = ext if (b < centre or len(runs) == 1) else 0
        right = ext if (a > centre or len(runs) == 1) else 0
        for x in range(a - left, b + right + 1):
            if not 0 <= x < N:
                continue
            g[y][x] = PAL["u"] if x in (a - left, b + right) and (left or right) and x not in range(a, b + 1) else PAL["b"]
            if y + 1 < N:
                g[y + 1][x] = PAL["B"]
            if y + 2 < N and g[y + 2][x] is None:
                g[y + 2][x] = (255, 255, 255)


def drip(g, t):
    for x, y in ((3, 16), (15, 17)):
        yy = y - 1 + t % 3
        if 0 <= yy < N and g[yy][x] in EMPTY:
            g[yy][x] = PAL["d"]


def dress(img, kind, i):
    g = C["grid_of"](img)
    if kind == "slide":  # swimming along: bubbles trail behind
        at = mask(g)
        fins(g, side=True)
        for k, (x, y) in enumerate(((1, 3), (3, 5), (5, 2))):
            bubble(g, x + (i + k) % 2, y - (i % 2), big=(k == i % 3))
        return g
    at = mask(g, up=(kind == "sleepy"))
    tank(g)
    if at:
        sx = max(1, at[0] - 3)
        snorkel(g, sx, 0 if kind != "sleepy" else 1, bubbles=(2 if kind == "walk" else 4 if kind == "happy" else 0), t=i)
    if kind == "walk":
        fins(g, slap=i % 2)
    elif kind == "happy":
        fins(g, slap=1)
        bubble(g, 15, 1 + i % 2, big=True)
    elif kind == "held":
        fins(g)
        drip(g, i)
    elif kind == "sleepy":
        fins(g)
        bubble(g, 15, 2 - i % 2, big=bool(i % 2))
    else:
        fins(g)
    return g


if __name__ == "__main__":
    def font(size, bold=False):
        for f in (("C:/Windows/Fonts/malgunbd.ttf" if bold else "C:/Windows/Fonts/malgun.ttf"),
                  "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"):
            if os.path.exists(f):
                return ImageFont.truetype(f, size)
        return ImageFont.load_default()
    F, FM, FS = font(26, True), font(20, True), font(15)
    COLS = [("걷기", "오리발 철퍽, 방울 뽀글"), ("기쁨", "방울 왕창"), ("들어 올리기", "물이 뚝뚝"),
            ("미끄럼", "헤엄치듯 방울 줄줄"), ("졸림", "물안경 이마로, 꾸벅")]
    sheet, cell = C["sheet"], C["cell"]
    Z, CW = 8, 270
    W, H = CW * len(COLS), 130 + (N + 12) * Z + 10
    frames = []
    for t in range(20):
        i = (t // 2) % 5
        im = Image.new("RGB", (W, H), (236, 246, 255)); d = ImageDraw.Draw(im)
        d.text((18, 12), "펭귄 옷 시안: 잠수부 펭귄 (물안경, 스노클, 공기통, 오리발)", font=F, fill=(40, 60, 80))
        pics = [dress(cell(sheet(""), i), "walk", i), dress(cell(sheet("_happy"), i), "happy", i),
                dress(cell(sheet("_held"), i), "held", i), dress(cell(sheet("_slide"), i % 4), "slide", i),
                dress(cell(sheet("_sleepy"), i), "sleepy", i)]
        for k, ((a, b), g) in enumerate(zip(COLS, pics)):
            if k:
                d.line((CW * k, 56, CW * k, H), fill=(210, 225, 240), width=2)
            d.text((CW * k + 14, 60), a, font=FM, fill=(40, 60, 80))
            d.text((CW * k + 14, 88), b, font=FS, fill=(100, 120, 140))
            p = C["render"](g)
            big = p.resize((p.width * Z, p.height * Z), Image.NEAREST)
            im.paste(big, (CW * k + (CW - big.width) // 2, 118), big)
        frames.append(im)
    frames[0].save(os.path.join(OUT, "펭귄-잠수부-시안.gif"), save_all=True, append_images=frames[1:], duration=160, loop=0)
    frames[0].save(os.path.join(OUT, "펭귄-잠수부-시안.png"))
    print("saved")
