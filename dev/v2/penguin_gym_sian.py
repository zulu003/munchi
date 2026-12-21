"""펭귄 옷 시안 5 (2026-12-21): 헬창 펭귄. 머리띠, 배에 식스팩, 아령.
걸을 때 아령을 들었다 놨다(컬), 기쁘면 번쩍 들어 올리고, 들면 아령이 대롱, 미끄럼 땐 머리띠 끈이 휘날리고,
졸면 아령을 내려놓고 꾸벅. 그림 칸은 펭귄 그대로(19칸).
    python penguin_gym_sian.py [out folder]"""
import os, runpy, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "옷-시안")
saved, sys.argv = sys.argv, [sys.argv[0], OUT]
C = runpy.run_path(os.path.join(HERE, "penguin_crown_sian.py"), run_name="lib")
sys.argv = saved
N, OUTLINE = C["N"], C["OUTLINE"]
PAL = {"r": (226, 44, 56), "R": (150, 20, 34), "w": (250, 250, 250), "a": (204, 210, 224), "A": (132, 142, 162),
       "k": (46, 46, 56), "K": (90, 92, 104), "s": (130, 200, 255)}
BELLY = (244, 246, 248)
BAND = "rrrrrrrrrrrrrrr"


def put(g, x0, y0, rows):
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c != "." and 0 <= y0 + j < len(g) and 0 <= x0 + i < N:
                g[y0 + j][x0 + i] = PAL[c]


def body_rows(g):
    return [y for y in range(N) if any(c is not None and c != (255, 255, 255) for c in g[y])]


def headband(g, flutter=0, back=False):
    """a red sweatband round the forehead, its two ends flying out behind"""
    eyes = [(x, y) for y in range(3, 14) for x in range(N) if g[y][x] == (0, 0, 0)]
    y = (min(y for _, y in eyes) - 2) if eyes else 5
    for x in range(N):
        if g[y][x] not in (None, (255, 255, 255)):
            g[y][x] = PAL["r"]
        if g[y + 1][x] not in (None, (255, 255, 255)) and g[y + 1][x] != (0, 0, 0):
            g[y + 1][x] = PAL["R"] if g[y + 1][x] == OUTLINE else g[y + 1][x]
    xs = [x for x in range(N) if g[y][x] == PAL["r"]]
    if xs:
        tail_x = min(xs) - 1
        tail = [(0, 0), (-1, flutter), (-2, flutter + 1)] if not back else [(0, 0), (-1, 0), (-2, -1), (-3, -1)]
        for dx, dy in tail:
            if 0 <= tail_x + dx < N and 0 <= y + dy < N:
                g[y + dy][tail_x + dx] = PAL["r"]
        if 0 <= tail_x - 1 < N and 0 <= y + 1 + flutter < N:
            g[y + 1 + flutter][tail_x - 1] = PAL["R"]


def abs_(g):
    """a six-pack on the white tummy: three pairs of blocks between grey lines, the chest curves over them"""
    cells = [(x, y) for y in range(N) for x in range(N) if g[y][x] == BELLY]
    if not cells:
        return
    ys = sorted({y for _, y in cells})
    top = ys[0] + 4
    xs = [x for x, y in cells if y == top + 2]
    if not xs:
        return
    beak = [x for y in range(N) for x in range(N) if g[y][x] == (255, 177, 0)]
    mid = round(sum(beak) / len(beak)) if beak else (min(xs) + max(xs)) // 2  # under the beak: the middle of its face
    PACK = [".aa.aa.",
            ".......",
            ".aa.aa.",
            ".......",
            ".aa.aa."]
    for j, row in enumerate(PACK):
        for i, c in enumerate(row):
            x, y = mid - 3 + i, top + j
            if c != "." and 0 <= y < N and g[y][x] == BELLY:
                g[y][x] = PAL["a"]


DUMB = ["kk...kk", "kkKKKkk", "kk...kk"]


def dumbbell(g, y_off, x0=None):
    rows = body_rows(g)
    base = rows[-1] - 5 if rows else 13
    put(g, 12 if x0 is None else x0, base + y_off, DUMB)


def sweat(g, t):
    if t % 2:
        put(g, 15, 2, ["s", "s"])


def dress(img, kind, i):
    g = C["grid_of"](img)
    abs_(g)
    if kind == "slide":
        headband(g, back=True)
        return g
    headband(g, flutter=i % 2)
    if kind == "walk":
        dumbbell(g, (0, -2, -4, -2, 0)[i % 5])
    elif kind == "happy":
        dumbbell(g, -8 + (i % 2))
        sweat(g, i)
    elif kind == "held":
        dumbbell(g, 3 + (i % 2))
    elif kind == "sleepy":
        put(g, 12, N - 3, DUMB)
    else:  # any other face: the dumbbell held at its side
        dumbbell(g, 0)
    return g


if __name__ == "__main__":
    def font(size, bold=False):
        for f in (("C:/Windows/Fonts/malgunbd.ttf" if bold else "C:/Windows/Fonts/malgun.ttf"),
                  "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"):
            if os.path.exists(f):
                return ImageFont.truetype(f, size)
        return ImageFont.load_default()
    F, FM, FS = font(26, True), font(20, True), font(15)
    COLS = [("걷기", "아령 들었다 놨다"), ("기쁨", "번쩍! 땀 송골"), ("들어 올리기", "아령이 대롱"),
            ("미끄럼", "머리띠 끈 휘날려"), ("졸림", "아령 내려놓고 꾸벅")]
    sheet, cell = C["sheet"], C["cell"]
    Z, CW = 8, 270
    W, H = CW * len(COLS), 130 + (N + 12) * Z + 10
    frames = []
    for t in range(20):
        i = (t // 2) % 5
        im = Image.new("RGB", (W, H), (255, 248, 236)); d = ImageDraw.Draw(im)
        d.text((18, 12), "펭귄 옷 시안: 헬창 펭귄 (머리띠, 식스팩, 아령)", font=F, fill=(40, 60, 80))
        pics = [dress(cell(sheet(""), i), "walk", i), dress(cell(sheet("_happy"), i), "happy", i),
                dress(cell(sheet("_held"), i), "held", i), dress(cell(sheet("_slide"), i % 4), "slide", i),
                dress(cell(sheet("_sleepy"), i), "sleepy", i)]
        for k, ((a, b), g) in enumerate(zip(COLS, pics)):
            if k:
                d.line((CW * k, 56, CW * k, H), fill=(220, 225, 235), width=2)
            d.text((CW * k + 14, 60), a, font=FM, fill=(40, 60, 80))
            d.text((CW * k + 14, 88), b, font=FS, fill=(100, 120, 140))
            p = C["render"](g)
            big = p.resize((p.width * Z, p.height * Z), Image.NEAREST)
            im.paste(big, (CW * k + (CW - big.width) // 2, 118), big)
        frames.append(im)
    frames[0].save(os.path.join(OUT, "펭귄-헬창-시안.gif"), save_all=True, append_images=frames[1:], duration=160, loop=0)
    frames[0].save(os.path.join(OUT, "펭귄-헬창-시안.png"))
    print("saved")
