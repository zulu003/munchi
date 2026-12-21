"""펭귄 옷 시안 1 (2026-12-21): 왕관 쓴 펭귄. 걷기·기쁨·들기·미끄럼·졸림.
왕관은 펭귄 머리 위에 얹지 않고 머리 꼭대기에 폭 눌러쓴 모양으로 칸마다 찍어요(그림 칸이 19칸이라 머리 위 자리가 없어요).
걸을 때 한 박자 늦게 기우뚱, 들면 비뚤어지고, 졸면 한쪽 눈 위로 흘러내리고, 미끄럼 땐 뒤로 젖혀져요.
    python penguin_crown_sian.py [out folder]     (저장소의 desktop/skins 그림만 읽어요)"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.normpath(os.path.join(HERE, "..", "..", "desktop", "skins"))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "옷-시안")
os.makedirs(OUT, exist_ok=True)
N = 19
PAL = {"o": (88, 52, 8), "y": (255, 204, 60), "Y": (218, 148, 24), "w": (255, 246, 190), "r": (226, 40, 70), "R": (150, 20, 50),
       "K1": (22, 22, 28), "K2": (60, 60, 70), "K3": (110, 110, 122), "L1": (150, 150, 162), "L2": (196, 196, 206)}
OUTLINE = (17, 17, 26)
# a small crown that sits on the head (no dark edge: just gold, darker on its shaded side)
CROWN = {"up": ["w.w.w", "yyryy", "YyyyY"],
         "tilt": ["w.w..", "yyw.w", "Yyryy", ".YyyY"],
         "slip": ["..w.w", "w.yyy", "yyryY", "YyyY."]}


def sheet(name):
    return Image.open(os.path.join(SK, f"펭귄{name}.png")).convert("RGBA")


def cell(s, i):
    return s.crop((i * N, 0, i * N + N, N))


def grid_of(img):
    return [[img.getpixel((x, y))[:3] if img.getpixel((x, y))[3] else None for x in range(N)] for y in range(N)]


def head(g):
    """the top row of the outline and the middle of the head under it"""
    for y in range(N):
        xs = [x for x in range(N) if g[y][x] == OUTLINE]
        if xs:
            nxt = [x for x in range(N) if g[y + 1][x] == OUTLINE] or xs
            return y, (min(nxt) + max(nxt)) / 2
    return 1, 9


def put(g, x0, y0, rows):
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c != "." and 0 <= y0 + j < N and 0 <= x0 + i < N:
                g[y0 + j][x0 + i] = PAL[c]


def ringed(rows):
    """the crown with a dark edge round it, so it reads on the white sticker ring"""
    h, w = len(rows) + 2, len(rows[0]) + 2
    out = [["." for _ in range(w)] for _ in range(h)]
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c != ".":
                out[j + 1][i + 1] = c
    for j in range(h):
        for i in range(w):
            if out[j][i] == "." and any(0 <= j + b < h and 0 <= i + a < w and out[j + b][i + a] not in (".", "o")
                                        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out[j][i] = "o"
    return ["".join(r) for r in out]


def eyes_of(g):
    return [(x, y) for y in range(3, 14) for x in range(N) if g[y][x] == (0, 0, 0)]


def mosaic(g, t):
    eyes = eyes_of(g)
    if not eyes:
        return
    y1 = max(y for _, y in eyes)
    x0, x1 = min(x for x, _ in eyes) - 2, max(x for x, _ in eyes) + 2
    tones = ("K1", "K2", "K1", "K3", "K2", "K1", "L1")
    for y in (y1 - 1, y1):
        for x in range(max(0, x0), min(N, x1 + 1)):
            g[y][x] = PAL[tones[(x // 2 + (y - y1) * 3 + t) % 7]]


def crown(g, kind="up", dx=0, dy=0):
    """sitting on the head: its bottom row on the head's top outline, a dot right of the middle"""
    y0, cx = head(g)
    rows = CROWN[kind]
    put(g, int(round(cx - len(rows[0]) / 2)) + 1 + dx, y0 - len(rows) + 1 + dy, rows)


def walk(i, look=""):
    g = grid_of(cell(sheet(look), i))
    lag = (0, 0, -1, 0, 1)[i % 5] if look == "" else 0  # a beat behind the waddle
    crown(g, dx=lag)
    pass  # no mosaic: just a penguin in a crown (2026-12-21 사용자)
    return g


def held(i):
    g = grid_of(cell(sheet("_held"), i))
    crown(g, "tilt", dx=1, dy=0 if i % 2 else 1)
    pass  # no mosaic: just a penguin in a crown (2026-12-21 사용자)
    return g


def sleepy(i):
    g = grid_of(cell(sheet("_sleepy"), i))
    crown(g, "slip", dx=2, dy=3 + (i % 2))  # slipping down over one eye
    pass  # no mosaic: just a penguin in a crown (2026-12-21 사용자)
    return g


def slide(i):
    g = grid_of(cell(sheet("_slide"), i))
    # lying on its tummy, head to the right: the crown tips back, held on by a flipper
    ys = [y for y in range(N) if any(c == OUTLINE for c in g[y][10:])]
    y0 = ys[0] if ys else 5
    xs = [x for x in range(10, N) if g[y0][x] == OUTLINE]
    put(g, (min(xs) if xs else 11) + 1, y0 - 3 + (i % 2), CROWN["tilt"])
    pass  # no mosaic: just a penguin in a crown (2026-12-21 사용자)
    return g


def render(g, pad=6):
    img = Image.new("RGBA", (N + 2 * pad, N + 2 * pad), (0, 0, 0, 0))
    for y in range(N):
        for x in range(N):
            if g[y][x] and g[y][x] != (255, 255, 255):
                img.putpixel((x + pad, y + pad), g[y][x] + (255,))
    out = img.copy()
    for y in range(img.height):
        for x in range(img.width):
            if img.getpixel((x, y))[3] == 0 and any(0 <= x + a < img.width and 0 <= y + b < img.height
                                                     and img.getpixel((x + a, y + b))[3] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out.putpixel((x, y), (255, 255, 255, 255))
    return out


if __name__ == "__main__":
    def font(size, bold=False):
        for f in (("C:/Windows/Fonts/malgunbd.ttf" if bold else "C:/Windows/Fonts/malgun.ttf"),
                  "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"):
            if os.path.exists(f):
                return ImageFont.truetype(f, size)
        return ImageFont.load_default()
    F, FM, FS = font(26, True), font(20, True), font(15)
    COLS = [("걷기", "한 박자 늦게 기우뚱"), ("기쁨", "왕관도 반짝"), ("들어 올리기", "왕관이 비뚤"),
            ("미끄럼", "뒤로 젖혀진 왕관"), ("졸림", "한쪽 눈 위로 스르르")]
    Z, CW = 8, 270
    W, H = CW * len(COLS), 130 + (N + 12) * Z + 10
    frames = []
    for t in range(20):
        i = (t // 2) % 5
        im = Image.new("RGB", (W, H), (255, 248, 236)); d = ImageDraw.Draw(im)
        d.text((18, 12), "펭귄 옷 시안 1: 왕관 쓴 펭귄", font=F, fill=(40, 60, 80))
        pics = [walk(i), walk(i, "_happy"), held(i), slide(i % 4), sleepy(i)]
        for k, ((a, b), g) in enumerate(zip(COLS, pics)):
            if k:
                d.line((CW * k, 56, CW * k, H), fill=(220, 225, 235), width=2)
            d.text((CW * k + 14, 60), a, font=FM, fill=(40, 60, 80))
            d.text((CW * k + 14, 88), b, font=FS, fill=(100, 120, 140))
            p = render(g)
            big = p.resize((p.width * Z, p.height * Z), Image.NEAREST)
            im.paste(big, (CW * k + (CW - big.width) // 2, 118), big)
        frames.append(im)
    frames[0].save(os.path.join(OUT, "펭귄-왕관-시안.gif"), save_all=True, append_images=frames[1:], duration=140, loop=0)
    frames[0].save(os.path.join(OUT, "펭귄-왕관-시안.png"))
    print("saved")
