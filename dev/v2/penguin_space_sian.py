"""펭귄 옷 시안 8 (2026-12-22): 우주비행사 펭귄. 머리를 감싼 동그란 유리 헬멧(위에 안테나), 목에 회색 고리,
흰 우주복, 등에 산소 배낭. 걸을 때 안테나 불빛이 깜빡, 기쁘면 둘레에 별이 반짝, 들면 무중력처럼 둥실(발을 동동),
미끄럼 땐 헬멧째 쭉, 졸면 헬멧 유리에 김이 서려요. 그림이 위로 2줄 더 커요(펫의 skin["rise"]).
    python penguin_space_sian.py [out folder]"""
import os, runpy, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "옷-시안")
saved, sys.argv = sys.argv, [sys.argv[0], OUT]
C = runpy.run_path(os.path.join(HERE, "penguin_crown_sian.py"), run_name="lib")
SANTA = runpy.run_path(os.path.join(HERE, "penguin_santa_sian.py"), run_name="lib")
sys.argv = saved
N, OUTLINE = C["N"], C["OUTLINE"]
T = 2
PAL = {"g": (150, 210, 255), "G": (240, 250, 255), "f": (222, 236, 248),
       "n": (150, 158, 176), "N": (96, 104, 124), "a": (120, 126, 146), "r": (255, 70, 80), "R": (150, 30, 40),
       "s": (255, 226, 90), "S": (255, 250, 200), "b": (60, 110, 220), "o": (255, 140, 40)}
BEAK = ((255, 177, 0), (224, 138, 0))
EMPTY = (None, (255, 255, 255))
BELLY = (244, 246, 248)
SUIT = {(84, 110, 122): (232, 236, 242), (58, 79, 90): (190, 198, 212), (122, 150, 163): (246, 248, 252)}


def tall(img):
    return [[None] * N for _ in range(T)] + C["grid_of"](img)


def solid(c):
    return c not in EMPTY


def put(g, x0, y0, rows):
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c != "." and 0 <= y0 + j < len(g) and 0 <= x0 + i < N:
                g[y0 + j][x0 + i] = PAL[c]


def neck_row(g):
    beak = [y for y in range(len(g)) for x in range(N) if g[y][x] in BEAK and y < len(g) - 5]
    return (max(beak) + 1) if beak else T + 10


def helmet(g, bottom, region=lambda x, y: True, fog=False):
    """a round glass bubble one pixel outside the head, rows above bottom: a pale rim with a shine"""
    H = len(g)
    inside = [[solid(g[y][x]) and y < bottom and region(x, y) for x in range(N)] for y in range(H)]
    ring = []
    for y in range(H):
        for x in range(N):
            if inside[y][x] or solid(g[y][x]) or y > bottom:
                continue
            near = [(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1)
                    if 0 <= x + a < N and 0 <= y + b < H and inside[y + b][x + a]]
            if near:
                ring.append((x, y))
    for x, y in ring:
        g[y][x] = PAL["g"]
    if ring:
        top = min(y for _, y in ring)
        right = [(x, y) for x, y in ring if y <= top + 2]
        for x, y in sorted(right, key=lambda p: -p[0])[:2]:
            g[y][x] = PAL["G"]
    if fog:  # steamed-up glass: pale dots over the face
        for y in range(bottom):
            for x in range(N):
                if inside[y][x] and g[y][x] == BELLY and (x + y) % 3 == 0:
                    g[y][x] = PAL["f"]
    return ring


def collar(g, y):
    xs = [x for x in range(N) if solid(g[y][x])]
    if xs:
        for x in range(min(xs), max(xs) + 1):
            g[y][x] = PAL["N"] if x in (min(xs), max(xs)) else PAL["n"]


def suit(g, y0, x1=N):
    for y in range(y0, len(g)):
        for x in range(x1):
            if g[y][x] in SUIT:
                g[y][x] = SUIT[g[y][x]]
    ys = [y for y in range(y0 + 1, len(g)) if any(g[y][x] == BELLY for x in range(N))]
    if ys and x1 == N:  # a little blue-and-orange badge on the chest (no logo)
        y = ys[0]
        xs = [x for x in range(N) if g[y][x] == BELLY]
        x = max(xs) - 1
        g[y][x], g[y][x - 1] = PAL["b"], PAL["o"]


def pack(g, y0):
    for j, row in enumerate(["NN", "nn", "nn", "nN", "NN"]):
        for i, c in enumerate(row):
            y = y0 + j
            if 0 <= y < len(g) and not solid(g[y][i]):
                g[y][i] = PAL[c]


def antenna(g, ring, on=True, lean=0):
    if not ring:
        return
    top = min(y for _, y in ring)
    xs = [x for x, y in ring if y == top]
    x = (min(xs) + max(xs)) // 2 - 2
    if top - 1 >= 0:
        g[top - 1][x] = PAL["a"]
    if top - 2 >= 0:
        g[top - 2][x + lean] = PAL["r"] if on else PAL["R"]


def stars(g, t):
    for k, (x, y) in enumerate(((1, 3), (16, 1), (17, 9))):
        if (t + k) % 2 == 0 and not solid(g[y][x]):
            g[y][x] = PAL["s"]
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if 0 <= x + a < N and 0 <= y + b < len(g) and not solid(g[y + b][x + a]):
                    g[y + b][x + a] = PAL["S"]


def dress(img, kind, i):
    g = tall(img)
    if kind == "slide":  # lying on the tummy, head to the right: the bubble goes round the head end
        ys = [y for y in range(len(g)) if any(solid(c) for c in g[y])]
        bottom = ys[-1] - 2 if ys else T + 14
        ring = helmet(g, bottom, region=lambda x, y: x >= 10)
        suit(g, 0, x1=10)
        return g
    y = neck_row(g)
    ring = helmet(g, y, fog=(kind == "sleepy"))
    collar(g, y)
    suit(g, y + 1)
    pack(g, y)
    if kind == "walk":
        antenna(g, ring, on=i % 2 == 0)
    elif kind == "happy":
        antenna(g, ring)
        stars(g, i)
    elif kind == "held":
        antenna(g, ring, lean=(i % 2) * 2 - 1)
    elif kind == "sleepy":
        antenna(g, ring, on=False, lean=1)
    else:
        antenna(g, ring)
    return g


def kind_float(col, i):
    """in the sian only: the held column bobs up and down like zero gravity"""
    return col == 2 and i % 2 == 0


if __name__ == "__main__":
    def font(size, bold=False):
        for f in (("C:/Windows/Fonts/malgunbd.ttf" if bold else "C:/Windows/Fonts/malgun.ttf"),
                  "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"):
            if os.path.exists(f):
                return ImageFont.truetype(f, size)
        return ImageFont.load_default()
    F, FM, FS = font(26, True), font(20, True), font(15)
    COLS = [("걷기", "안테나 깜빡"), ("기쁨", "별이 반짝"), ("들어 올리기", "둥실, 안테나 흔들"),
            ("미끄럼", "헬멧째 쭉"), ("졸림", "유리에 김 서림")]
    sheet, cell = C["sheet"], C["cell"]
    Z, CW = 8, 270
    W, H = CW * len(COLS), 130 + (N + T + 12) * Z + 10
    frames = []
    for t in range(20):
        i = (t // 2) % 5
        im = Image.new("RGB", (W, H), (30, 34, 60)); d = ImageDraw.Draw(im)
        d.text((18, 12), "펭귄 옷 시안: 우주비행사 (유리 헬멧, 우주복, 산소 배낭)", font=F, fill=(235, 240, 255))
        pics = [dress(cell(sheet(""), i), "walk", i), dress(cell(sheet("_happy"), i), "happy", i),
                dress(cell(sheet("_held"), i), "held", i), dress(cell(sheet("_slide"), i % 4), "slide", i),
                dress(cell(sheet("_sleepy"), i), "sleepy", i)]
        for k, ((a, b), g) in enumerate(zip(COLS, pics)):
            if k:
                d.line((CW * k, 56, CW * k, H), fill=(60, 66, 100), width=2)
            d.text((CW * k + 14, 60), a, font=FM, fill=(235, 240, 255))
            d.text((CW * k + 14, 88), b, font=FS, fill=(170, 180, 210))
            p = SANTA["render"](g)
            big = p.resize((p.width * Z, p.height * Z), Image.NEAREST)
            dy = -Z * (2 if kind_float(k, i) else 0)
            im.paste(big, (CW * k + (CW - big.width) // 2, 118 + dy), big)
        frames.append(im)
    frames[0].save(os.path.join(OUT, "펭귄-우주비행사-시안.gif"), save_all=True, append_images=frames[1:], duration=160, loop=0)
    frames[0].save(os.path.join(OUT, "펭귄-우주비행사-시안.png"))
    print("saved")
