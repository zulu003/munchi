"""펭귄 옷 시안 2 (2026-12-21): 악당 펭귄 오마주. 빨간 고무장갑을 머리에 뒤집어써서 닭인 척 변장.
사용자 평(첫 그림): "고무장갑 느낌이 없다" -> 그림 칸을 위로 8줄 늘려 세웠더니 "너무 거대" -> 2줄만 늘리고 머리 크기에 맞춘 장갑(펫의 skin["rise"]).
손가락 넷이 활짝, 엄지는 옆으로, 손목은 잘록하고 머리를 덮는 부분은 불룩, 이마에 주름 밴드. 거의 검은 털, 큰 부리, 눈엔 모자이크.
걸을 때 장갑이 고무처럼 한 박자 늦게 흔들, 들면 크게 휘청, 미끄럼 땐 뒤로 젖혀지고, 졸면 손가락이 축 늘어져요.
캐릭터 이름은 쓰지 않아요.
    python penguin_glove_sian.py [out folder]"""
import os, runpy, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "옷-시안")
saved, sys.argv = sys.argv, [sys.argv[0], OUT]
C = runpy.run_path(os.path.join(HERE, "penguin_crown_sian.py"), run_name="lib")
sys.argv = saved
N, PAL = C["N"], C["PAL"]
PAL.update({"g": (226, 40, 48), "G": (150, 16, 30), "h": (255, 128, 118), "c": (178, 24, 36), "w": (255, 214, 210)})
OUTLINE = C["OUTLINE"]
HAND = 6  # the first rows are the hand (they sway); the rest sits on the head
SIZES = {
    # 2026-12-21 사용자: "닭벼슬 느낌" -> a real glove: a narrow wrist standing up out of a rolled cuff on top of the head,
    # the palm, four long fingers with round tips, the thumb out to the side, a white shine down it (rubber)
    "장갑": (5, ["hg..hg.hg..hg..",
                ".hg.hg.hg.hg...",
                "..hgwgggggG....",
                "..hgwggggggG.hG",
                "...hwgggggggGG.",
                "....hwggggG....",
                ".....hwggG.....",
                "....hgwgggG....",
                "...hhhhhhhhG...",
                "...cGcGcGcGc..."]),  # the user said the tall one (8 rows up) was too big: a small and a middle one to choose from
    "작게": (3, ["hg..hg.hg..hg..",
                ".hg.hg.hg.hg...",
                ".hgggggggggG.hG",
                "..hggggggggggG.",
                "...hggggggG....",
                "..hggggggggG...",
                "..hgggggggggG..",
                "..cGcGcGcGcGcG."]),
    "중간": (6, ["hg..hg.hg..hg..",
                ".hg.hg.hg.hg...",
                ".hg.hg.hg.hg...",
                ".hgggggggggG...",
                "..hggggggggG.hG",
                "..hgggggggggggG",
                "...hggggggggG..",
                "....hggggggG...",
                "...hggggggggG..",
                "..hgggggggggG..",
                "..cGcGcGcGcGcG."]),
}
T, GLOVE = SIZES["장갑"]
CUFF_DOWN = {"장갑": 2}  # how far below the head's top outline the cuff's bottom sits (it sits on top, eyes free)


SIZE = ["장갑"]


def use(size):
    global T, GLOVE
    T, GLOVE = SIZES[size]
    SIZE[0] = size


DARK = {(84, 110, 122): (44, 44, 54), (58, 79, 90): (28, 28, 36), (122, 150, 163): (84, 84, 98)}
BEAK, BEAK_D = (255, 177, 0), (224, 138, 0)


def tall(img):
    """the penguin's frame in a grid T rows taller, the penguin at the bottom"""
    g = [[None] * N for _ in range(T)] + C["grid_of"](img)
    return g


def head(g):
    for y in range(T, T + N):
        xs = [x for x in range(N) if g[y][x] == OUTLINE]
        if xs:
            nxt = [x for x in range(N) if g[y + 1][x] == OUTLINE] or xs
            return y, (min(nxt) + max(nxt)) / 2
    return T + 1, 9


def villain(g):
    """almost black, with a big pointed beak"""
    beak = [(x, y) for y in range(T + 4, T + 14) for x in range(N) if g[y][x] == BEAK]
    for row in g:
        for x, c in enumerate(row):
            if c in DARK:
                row[x] = DARK[c]
    if beak:
        x0, x1, y0 = min(x for x, _ in beak), max(x for x, _ in beak), min(y for _, y in beak)
        for x in range(x0 - 1, x1 + 2):
            g[y0][x] = BEAK
        for x in range(x0, x1 + 1):
            g[y0 + 1][x] = BEAK if x < x1 else BEAK_D
        g[y0 + 2][(x0 + x1) // 2] = BEAK_D


def edged(rows):
    h, w = len(rows), max(len(r) for r in rows)
    rows = [r.ljust(w, ".") for r in rows]
    out = [list(r) for r in rows]
    for j in range(h):
        for i in range(w):
            if rows[j][i] in "gh" and any(not (0 <= j + b < h and 0 <= i + a < w) or rows[j + b][i + a] == "."
                                          for a, b in ((1, 0), (-1, 0), (0, -1), (0, 1))):
                out[j][i] = "G"
    return ["".join(r) for r in out]


def glove_rows(sway=0, wiggle=None, droop=0):
    """the glove: the hand rows swing by `sway` at the top (less further down), one finger bent (wiggle),
    droop: the top rows fold down to the side"""
    rows = [list(r) for r in GLOVE]
    if wiggle is not None:
        f = (0, 4, 7, 11)[wiggle % 4]
        if rows[0][f] == "h":  # one finger bends: its tip goes
            rows[0][f] = rows[0][f + 1] = "."
    rows = ["".join(r) for r in rows]
    if droop:  # the fingers fold over: their tips gone, the hand leans right over
        rows = ["...............", ".....hhhh......", "...hggggggG....", "...hggggggggG.."] + rows[4:] if SIZE[0] != "장갑" else \
            ["...............", "...............", "......hhhhg....", "....hgggggggG..", "...hwgggggG.hG.", "....hwggggG...."] + rows[5:]
    out = []
    for j, r in enumerate(rows):
        k = len(rows) - len(GLOVE)
        s = round(sway * max(0, HAND - (j - k)) / HAND) if j - k < HAND else 0
        out.append(("." * s + r) if s >= 0 else r[-s:] + "." * (-s))
    return out


def put(g, x0, y0, rows):
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c != "." and 0 <= y0 + j < len(g) and 0 <= x0 + i < N:
                g[y0 + j][x0 + i] = PAL[c]


def mosaic(g, t):
    eyes = [(x, y) for y in range(T + 3, T + 14) for x in range(N) if g[y][x] == (0, 0, 0)]
    if not eyes:
        return
    y1 = max(y for _, y in eyes)
    x0, x1 = min(x for x, _ in eyes) - 2, max(x for x, _ in eyes) + 2
    tones = ("K1", "K2", "K1", "K3", "K2", "K1", "L1")
    for y in (y1 - 1, y1):
        for x in range(max(0, x0), min(N, x1 + 1)):
            g[y][x] = PAL[tones[(x // 2 + (y - y1) * 3 + t) % 7]]


def dress(img, kind, i):
    g = tall(img)
    villain(g)
    if kind == "slide":  # lying on its tummy, head to the right: the glove streams back
        ys = [y for y in range(T, T + N) if any(c == OUTLINE for c in g[y][10:])]
        y0 = ys[0] if ys else T + 5
        xs = [x for x in range(10, N) if g[y0][x] == OUTLINE]
        rows = glove_rows(sway=-3 - (i % 2), wiggle=i)
        put(g, (min(xs) if xs else 11) - 4, y0 - len(rows) + 1 + CUFF_DOWN.get(SIZE[0], 3), rows)
    else:
        y0, cx = head(g)
        if kind == "held":
            rows = glove_rows(sway=(1, 2, 1, 0)[i % 4], wiggle=i)
        elif kind == "sleepy":
            rows = glove_rows(sway=2, droop=3)
        else:
            rows = glove_rows(sway=(0, 1, 0, -1, 0)[i % 5] if kind == "walk" else 0, wiggle=i if kind == "walk" else None)
        put(g, int(round(cx - 7)) + (1 if SIZE[0] == "장갑" else 0), y0 + CUFF_DOWN.get(SIZE[0], 4) - len(rows) + 1, rows)
    mosaic(g, i)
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
    COLS = [("걷기", "장갑이 고무처럼 흔들, 손가락 까딱"), ("기쁨", "변장 성공!"), ("들어 올리기", "장갑이 크게 휘청"),
            ("미끄럼", "뒤로 젖혀진 장갑"), ("졸림", "손가락이 축")]
    sheet, cell = C["sheet"], C["cell"]
    Z, CW = 7, 260
    ROWH = (N + 6 + 12) * Z + 40
    W, H = CW * len(COLS), 120 + 2 * ROWH
    frames = []
    for t in range(20):
        i = (t // 2) % 5
        im = Image.new("RGB", (W, H), (255, 248, 236)); d = ImageDraw.Draw(im)
        d.text((18, 12), "펭귄 옷 시안 2: 고무장갑 변장 (눈엔 모자이크)", font=F, fill=(40, 60, 80))
        for k, (a, b) in enumerate(COLS):
            if k:
                d.line((CW * k, 56, CW * k, H), fill=(220, 225, 235), width=2)
            d.text((CW * k + 14, 60), a, font=FM, fill=(40, 60, 80))
            d.text((CW * k + 14, 88), b, font=FS, fill=(100, 120, 140))
        for r, size in enumerate(("장갑", "중간")):
            use(size)
            y0 = 118 + r * ROWH
            d.rectangle((0, y0, W, y0 + 28), fill=(232, 238, 248))
            d.text((14, y0 + 4), f"{'새 장갑' if r == 0 else '아까 것(중간)'}: 머리 위로 {T}줄", font=FS, fill=(40, 60, 80))
            pics = [dress(cell(sheet(""), i), "walk", i), dress(cell(sheet("_happy"), i), "mood", i),
                    dress(cell(sheet("_held"), i), "held", i), dress(cell(sheet("_slide"), i % 4), "slide", i),
                    dress(cell(sheet("_sleepy"), i), "sleepy", i)]
            for k, g in enumerate(pics):
                p = render(g)
                big = p.resize((p.width * Z, p.height * Z), Image.NEAREST)
                im.paste(big, (CW * k + (CW - big.width) // 2, y0 + ROWH - big.height - 4), big)
        frames.append(im)
    frames[0].save(os.path.join(OUT, "펭귄-고무장갑-시안.gif"), save_all=True, append_images=frames[1:], duration=140, loop=0)
    frames[0].save(os.path.join(OUT, "펭귄-고무장갑-시안.png"))
    print("saved")
