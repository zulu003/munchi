"""펭귄 옷 시안 3 (2026-12-21): 산타 모자와 하얀 콧수염.
모자는 머리 꼭대기의 흰 털 띠에서 빨간 끝이 오른쪽으로 꺾이고 방울이 달랑. 그림 칸을 위로 3줄 늘려요(펫의 skin["rise"]).
걸을 때 방울이 흔들, 들면 모자가 비뚤고 방울이 아래로, 미끄럼 땐 모자가 뒤로 날리고, 졸면 방울이 눈앞으로 축.
콧수염은 부리 밑에 동글동글 말린 하얀 수염(흰 배 위에서도 보이게 연회색 테).
    python penguin_santa_sian.py [out folder]"""
import os, runpy, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "옷-시안")
saved, sys.argv = sys.argv, [sys.argv[0], OUT]
C = runpy.run_path(os.path.join(HERE, "penguin_crown_sian.py"), run_name="lib")
sys.argv = saved
N, OUTLINE = C["N"], C["OUTLINE"]
T = 3
PAL = {"r": (214, 38, 48), "R": (146, 18, 32), "q": (250, 92, 92), "w": (252, 252, 252), "W": (206, 212, 226),
       "m": (196, 202, 216), "M": (112, 120, 142)}
BEAK = (255, 177, 0)
# the hat, 15 wide from the head's middle - 7; the last two rows are the fur trim on the head's top
HAT = {"up": ["......rR.......",
              ".....qrrRwwW...",
              "....qrrrrRWwW..",
              "...qrrrrrrR....",
              "..wwwwwwwwwwW..",
              "..WWWWWWWWWWW.."],
       "swing": [".......rR......",
                 "......qrR......",
                 "....qrrrRwwW...",
                 "...qrrrrrRWW...",
                 "..wwwwwwwwwwW..",
                 "..WWWWWWWWWWW.."],
       "tilt": ["..........wwW..",
                ".......qrrRwW..",
                ".....qrrrrrR...",
                "...qrrrrrrR....",
                "..wwwwwwwwwW...",
                "..WWWWWWWWWW..."],
       "droop": ["...............",
                 "...............",
                 "....qrrrrrrrR..",
                 "...qrrrrrrrrRR.",
                 "..wwwwwwwwwwwRw",
                 "..WWWWWWWWWWWWW"],
       "back": ["wwW............",
                "WWrR...........",
                "..qrrrR........",
                "...qrrrrrR.....",
                "....wwwwwwwW...",
                "....WWWWWWWW..."]}


def tall(img):
    return [[None] * N for _ in range(T)] + C["grid_of"](img)


def head(g):
    for y in range(T, T + N):
        xs = [x for x in range(N) if g[y][x] == OUTLINE]
        if xs:
            nxt = [x for x in range(N) if g[y + 1][x] == OUTLINE] or xs
            return y, (min(nxt) + max(nxt)) / 2
    return T + 1, 9


def put(g, x0, y0, rows):
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c != "." and 0 <= y0 + j < len(g) and 0 <= x0 + i < N:
                g[y0 + j][x0 + i] = PAL[c]


def moustache(g):
    """a white moustache curling out under the beak"""
    beak = [(x, y) for y in range(T + 4, T + 15) for x in range(N) if g[y][x] == BEAK]
    if not beak:
        return
    xs = [x for x, _ in beak]
    c, y = (min(xs) + max(xs)) // 2, max(y for _, y in beak)
    put(g, c - 5, y, ["w.........w",
                      "wM.mmmmm.Mw",
                      ".MmmmMmmmM.",
                      "..MMM.MMM.."])
    for (x, yy) in beak:  # the beak stays in front
        g[yy][x] = BEAK


def hat(g, kind, dx=0, dy=0):
    y0, cx = head(g)
    put(g, int(round(cx - 7)) + 1 + dx, y0 - 4 + dy, HAT[kind])


def dress(img, kind, i):
    g = tall(img)
    moustache(g)
    if kind == "slide":
        ys = [y for y in range(T, T + N) if any(c == OUTLINE for c in g[y][10:])]
        y0 = ys[0] if ys else T + 5
        xs = [x for x in range(10, N) if g[y0][x] == OUTLINE]
        put(g, (min(xs) if xs else 11) - 3, y0 - 4 + (i % 2), HAT["back"])
    elif kind == "held":
        hat(g, "tilt", dx=1, dy=i % 2)
    elif kind == "sleepy":
        hat(g, "droop", dy=1 + (i % 2))
    else:
        hat(g, ("up", "swing")[(i // 1) % 2] if kind == "walk" else "up")
    return g


def render(g, pad=6):
    h = len(g)
    img = Image.new("RGBA", (N + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    for y in range(h):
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
    COLS = [("걷기", "방울이 달랑달랑"), ("기쁨", "메리 크리스마스!"), ("들어 올리기", "모자가 비뚤"),
            ("미끄럼", "모자가 뒤로 휘날려"), ("졸림", "모자가 눈앞으로 축")]
    sheet, cell = C["sheet"], C["cell"]
    Z, CW = 8, 270
    W, H = CW * len(COLS), 130 + (N + T + 12) * Z + 10
    frames = []
    for t in range(20):
        i = (t // 2) % 5
        im = Image.new("RGB", (W, H), (255, 248, 236)); d = ImageDraw.Draw(im)
        d.text((18, 12), "펭귄 옷 시안 3: 산타 모자와 콧수염", font=F, fill=(40, 60, 80))
        pics = [dress(cell(sheet(""), i), "walk", i), dress(cell(sheet("_happy"), i), "mood", i),
                dress(cell(sheet("_held"), i), "held", i), dress(cell(sheet("_slide"), i % 4), "slide", i),
                dress(cell(sheet("_sleepy"), i), "sleepy", i)]
        for k, ((a, b), g) in enumerate(zip(COLS, pics)):
            if k:
                d.line((CW * k, 56, CW * k, H), fill=(220, 225, 235), width=2)
            d.text((CW * k + 14, 60), a, font=FM, fill=(40, 60, 80))
            d.text((CW * k + 14, 88), b, font=FS, fill=(100, 120, 140))
            p = render(g)
            big = p.resize((p.width * Z, p.height * Z), Image.NEAREST)
            im.paste(big, (CW * k + (CW - big.width) // 2, 118), big)
        frames.append(im)
    frames[0].save(os.path.join(OUT, "펭귄-산타-시안.gif"), save_all=True, append_images=frames[1:], duration=160, loop=0)
    frames[0].save(os.path.join(OUT, "펭귄-산타-시안.png"))
    print("saved")
