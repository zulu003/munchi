"""펭귄 옷 시안 7 (2026-12-22): 하와이안 피서 펭귄. 단추를 푼 꽃무늬 셔츠(흰 배가 보여요), 까만 선글라스, 얼음 음료.
걸을 때 음료가 찰랑, 기쁘면 음료를 번쩍 들고 반짝, 들면 선글라스가 코끝으로 미끄러져 눈이 빼꼼, 미끄럼 땐 셔츠 자락이
펄럭, 졸면 음료를 옆에 내려놓고 선글라스 쓴 채 꾸벅. 그림 칸은 펭귄 그대로(19칸).
    python penguin_hawaii_sian.py [out folder]"""
import os, runpy, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "옷-시안")
saved, sys.argv = sys.argv, [sys.argv[0], OUT]
C = runpy.run_path(os.path.join(HERE, "penguin_crown_sian.py"), run_name="lib")
sys.argv = saved
N, OUTLINE = C["N"], C["OUTLINE"]
PAL = {"h": (32, 178, 186), "H": (18, 120, 140), "p": (255, 110, 150), "y": (255, 214, 64), "l": (120, 220, 120),
       "k": (24, 24, 34), "K": (70, 72, 96), "G": (180, 230, 255),
       "c": (210, 240, 255), "C": (120, 170, 210), "o": (255, 150, 60), "r": (230, 50, 70), "s": (250, 250, 250),
       "w": (255, 240, 120)}
EYE, GLINT = (0, 0, 0), (255, 255, 255)
BEAK = ((255, 177, 0), (224, 138, 0))
EMPTY = (None, (255, 255, 255))
BELLY = (244, 246, 248)
FUR = {(84, 110, 122): "h", (58, 79, 90): "H", (122, 150, 163): "h"}
# a tall glass with ice, a pink straw and a little paper umbrella
DRINK = ["..rr.",
         ".rrrr",
         "..p..",
         "CccC.",
         "CooC.",
         "CooC.",
         ".CC.."]


def put(g, x0, y0, rows):
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c != "." and 0 <= y0 + j < N and 0 <= x0 + i < N:
                g[y0 + j][x0 + i] = PAL[c]


def eyes_of(g):
    plain = EMPTY + BEAK + (OUTLINE, BELLY) + tuple(FUR)
    eyes = [(x, y) for y in range(N) for x in range(N) if g[y][x] == EYE]
    return eyes or [(x, y) for y in range(4, 10) for x in range(4, N) if g[y][x] not in plain]


def shirt(g, flutter=-1):
    """the dark fur from the beak down turns into a flowery shirt, open over the white tummy"""
    beak = [y for y in range(N) for x in range(N) if g[y][x] in BEAK and y < N - 5]
    top = (max(beak) + 1) if beak else 10
    for y in range(top, N):
        for x in range(N):
            c = g[y][x]
            if c in FUR:
                g[y][x] = PAL[FUR[c]]
                if (x * 3 + y * 2) % 7 == 0:
                    g[y][x] = PAL["p"]
                elif (x * 3 + y * 2) % 7 == 3 and FUR[c] == "h":
                    g[y][x] = PAL["y"]
    for y in (top, top + 1):  # white collar points where the shirt opens
        for x in range(N):
            if g[y][x] == BELLY and (x - 1 >= 0 and g[y][x - 1] in (PAL["h"], PAL["H"], PAL["p"], PAL["y"])):
                g[y][x] = PAL["s"]
                break
    if flutter >= 0:  # the hem flaps out behind
        ys = [y for y in range(top, N) if any(g[y][x] in (PAL["h"], PAL["H"]) for x in range(N))]
        if ys:
            y = ys[-1] - flutter
            xs = [x for x in range(N) if g[y][x] not in EMPTY]
            if xs and xs[0] - 1 >= 0:
                g[y][xs[0] - 1] = PAL["h"]


SHADES = ["kkkkkkkkk",
          "kGkkkGkkk",
          "kkkk.kkkk",
          ".kk...kk."]


def shades(g, slip=0):
    """black sunglasses over both eyes with a shine; slip: slid down the beak, eyes peeking over"""
    eyes = eyes_of(g)
    if not eyes:
        return
    xs = [x for x, _ in eyes]
    c, y0 = (min(xs) + max(xs) + 1) // 2, min(y for _, y in eyes) - 1 + slip
    for j, row in enumerate(SHADES):
        for i, ch in enumerate(row):
            x, y = c - 4 + i, y0 + j
            if ch != "." and 0 <= x < N and 0 <= y < N and g[y][x] not in EMPTY + BEAK:
                g[y][x] = PAL[ch]
    x = c - 5
    while x >= 0 and g[y0][x] not in EMPTY:  # the arm back over the ear
        if g[y0][x] != OUTLINE:
            g[y0][x] = PAL["K"]
        x -= 1


def drink(g, dy=0, x=13, sparkle=False):
    rows = [y for y in range(N) if any(c not in EMPTY for c in g[y])]
    base = (rows[-1] - 8) if rows else 10
    put(g, x, base + dy, DRINK)
    if sparkle:
        put(g, x + 4 if x + 4 < N else x - 2, base + dy - 2, ["w"])


def dress(img, kind, i):
    g = C["grid_of"](img)
    if kind == "slide":
        shirt(g, flutter=i % 2)
        shades(g)
        return g
    shirt(g)
    if kind == "held":
        shades(g, slip=2)
        drink(g, dy=1 + i % 2)
    elif kind == "sleepy":
        shades(g)
        put(g, 15, N - 7, DRINK[2:] if False else ["CccC", "CooC", "CooC", ".CC."])
    elif kind == "happy":
        shades(g)
        drink(g, dy=-3 - i % 2, sparkle=i % 2 == 0)
    else:
        shades(g)
        drink(g, dy=(0, -1, 0, 1, 0)[i % 5] if kind == "walk" else 0)
    return g


if __name__ == "__main__":
    def font(size, bold=False):
        for f in (("C:/Windows/Fonts/malgunbd.ttf" if bold else "C:/Windows/Fonts/malgun.ttf"),
                  "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"):
            if os.path.exists(f):
                return ImageFont.truetype(f, size)
        return ImageFont.load_default()
    F, FM, FS = font(26, True), font(20, True), font(15)
    COLS = [("걷기", "음료 찰랑"), ("기쁨", "음료 번쩍, 반짝"), ("들어 올리기", "선글라스 주르륵, 눈 빼꼼"),
            ("미끄럼", "셔츠 자락 펄럭"), ("졸림", "음료 내려놓고 꾸벅")]
    sheet, cell = C["sheet"], C["cell"]
    Z, CW = 8, 270
    W, H = CW * len(COLS), 130 + (N + 12) * Z + 10
    frames = []
    for t in range(20):
        i = (t // 2) % 5
        im = Image.new("RGB", (W, H), (255, 246, 226)); d = ImageDraw.Draw(im)
        d.text((18, 12), "펭귄 옷 시안: 하와이안 피서 (꽃무늬 셔츠, 선글라스, 얼음 음료)", font=F, fill=(40, 60, 80))
        pics = [dress(cell(sheet(""), i), "walk", i), dress(cell(sheet("_happy"), i), "happy", i),
                dress(cell(sheet("_held"), i), "held", i), dress(cell(sheet("_slide"), i % 4), "slide", i),
                dress(cell(sheet("_sleepy"), i), "sleepy", i)]
        for k, ((a, b), g) in enumerate(zip(COLS, pics)):
            if k:
                d.line((CW * k, 56, CW * k, H), fill=(235, 220, 200), width=2)
            d.text((CW * k + 14, 60), a, font=FM, fill=(40, 60, 80))
            d.text((CW * k + 14, 88), b, font=FS, fill=(100, 120, 140))
            p = C["render"](g)
            big = p.resize((p.width * Z, p.height * Z), Image.NEAREST)
            im.paste(big, (CW * k + (CW - big.width) // 2, 118), big)
        frames.append(im)
    frames[0].save(os.path.join(OUT, "펭귄-하와이안-시안.gif"), save_all=True, append_images=frames[1:], duration=160, loop=0)
    frames[0].save(os.path.join(OUT, "펭귄-하와이안-시안.png"))
    print("saved")
