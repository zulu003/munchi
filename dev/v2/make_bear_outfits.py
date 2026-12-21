"""곰돌이 전용 옷 여섯 벌(2026-12-21 사용자가 고름)을 곰의 모든 그림에 입혀요.
꿀벌, 빨간티, 봉제인형, 점프슈트(흰 곰), 볼빨간곰(검은 곰), 반반곰. 시안: bear_outfits_compare_sian.py.
멜빵바지처럼 옷 입은 몸(턱 아래 8줄)을 손으로 찍고 얼굴·발은 곰 그림에서 가져와요. 털 색을 바꾸는 옷은
마지막에 털을 통째로 바꿔요. 눈을 모자이크로 가리는 옷은 표정마다 눈을 찾아 그 위에 모자이크를 놓아요.
곰돌이@<옷>.png 와 곰돌이@<옷>_<표정·동작>.png 를 만들어요. 곰 그림을 다시 만들면 이것도 다시 돌려요.
    python make_bear_outfits.py [skins 폴더] [옷 이름 ...]   (기본: 펫의 skins 폴더, 여섯 벌 다)"""
import os, runpy, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
SK = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.claude/pixel-pet/skins")
ONLY = sys.argv[2:]
saved, sys.argv = sys.argv, [sys.argv[0], os.path.join(HERE, "옷-시안")]
S = runpy.run_path(os.path.join(HERE, "bear_overalls2_sian.py"), run_name="dress")
sys.argv = saved
N, PAL, put = S["N"], S["PAL"], S["put"]
PAL.update({
    "k": (58, 40, 30), "w": (232, 244, 255), "W": (150, 184, 226),                       # bee
    "r": (222, 56, 56), "R": (150, 28, 40),                                              # red tee
    "O": (240, 128, 40), "Q": (190, 86, 24), "N": (110, 50, 20), "X": (255, 255, 250),   # jumpsuit
    "u": (236, 120, 150), "U": (170, 70, 100), "p": (120, 160, 220), "P": (80, 110, 180),  # plush
    "b": (52, 62, 120), "c2": (104, 124, 196), "h": (236, 232, 220), "f": (196, 90, 120),
    "K1": (22, 22, 28), "K2": (48, 48, 56), "K3": (78, 78, 88),                          # dark mosaic
    "L1": (96, 96, 108), "L2": (150, 150, 162), "L3": (196, 196, 206),                   # grey mosaic
    "wB": (84, 92, 116), "wD": (246, 246, 250), "wE": (204, 210, 226), "wF": (255, 255, 255), "wI": (232, 236, 246),
    "wJ": (52, 52, 64), "kB": (20, 20, 26), "kD": (44, 42, 48), "kE": (30, 30, 36), "kF": (70, 68, 76),
    "kI": (250, 248, 244), "kJ": (14, 14, 18), "kR": (226, 40, 40), "kr": (255, 110, 100),
})
EAR = (246, 180, 146)  # the pink inside the ears is not in PAL, it comes as a colour
FUR = ["....aBEEDDDDDDIIIIDDBa...", "....aBEDDDDDDDDDDDDDBa...", "...aBEEDDEDDIIIIDDEDDBa..",
       ".aaBEEDDDEDIIIIIIDEDDBa..", ".aBFBEDDDDDDIIIIDDDDDBa..", ".aBDBEEDDDDDDDDDDDDDEBa..",
       "..aBBEEDDDDDDDDDDDDEEBa..", "...aBBEEDBBBBBBBDEEBBa..."]
BODIES = {
    "꿀벌": ["....aBEEDDDDDDIIIIDDBa...", "....aBkkkkkkkkkkkkkkBa...", "...aBYyyyYyyyyyyyyYyyBa..",
            ".aaBkkkkkkkkkkkkkkkkkBa..", ".aBFBYyyyyyyyyyyyyyyyBa..", ".aBDBkkkkkkkkkkkkkkkkBa..",
            "..aBBYyyyyyyyyyyyyyyYBa..", "...aBBEEDBBBBBBBDEEBBa..."],
    "빨간티": ["....aBEEDDDDDDIIIIDDBa...", "....aBrrrrrRRRRrrrrrBa...", "...aBRrrrRrrrrrrrrRrrBa..",
             ".aaBRrrrDDrrrrrrrDDrRBa..", ".aBFBEDDDDDDIIIIDDDDDBa..", ".aBDBEEDDDDDDDDDDDDDEBa..",
             "..aBBEEDDDDDDDDDDDDEEBa..", "...aBBEEDBBBBBBBDEEBBa..."],
    "봉제인형": FUR,
    "점프슈트": ["....aBEEDDDDDDIIIIDDBa...", "....aBQOOOOOOZOOOOOQBa...", "...aBQOOOQOOOZOXXOQOOBa..",
              ".aaBQOOODDOOOZOOODDOQBa..", ".aBFBNNNNNNNNyNNNNNNNBa..", ".aBDBQOOOOOOOZOOOOOOQBa..",
              "..aBBQOOOOOOOQOOOOOOQBa..", "...aNQOOONNNNNNNOOOQNa..."],
    "볼빨간곰": FUR,
    "반반곰": FUR,
}
PAL["Z"] = (250, 232, 200)
for k, rows in BODIES.items():
    assert all(len(r) == N for r in rows), k
WHITE = {"B": "wB", "D": "wD", "E": "wE", "F": "wF", "I": "wI", "J": "wJ"}
BLACK = {"B": "kB", "D": "kD", "E": "kE", "F": "kF", "I": "kI", "J": "kJ", "H": "kR"}
HALF_W = {"B": "zB", "D": "wD", "E": "wE", "F": "wF", "I": "wD", "J": "kJ"}
HALF_K = {"B": "kB", "D": "kD", "E": "kE", "F": "kF", "I": "kI", "J": "kJ"}
PAL["zB"] = (40, 40, 48)
MOSAIC = {"빨간티": ("K1", "K2", "K1", "K3", "K2", "K1", "K3"), "볼빨간곰": ("L1", "L2", "L1", "L3", "L2", "L1", "L3"),
          "반반곰": ("L1", "L2", "L1", "L3", "L2", "L1", "L3")}
TAIL_X = 3  # left of this: the tail and the wings beside the body


def is_eye(c):
    return c == "G"


def head_top(g):
    for y, row in enumerate(g):
        if "B" in row[4:22]:
            return y
    return 4


def mosaic(g, name, t):
    """a mosaic bar over the eyes, wherever this face has them; the blocks shift a little with t"""
    tones = MOSAIC[name]
    eyes = [(x, y) for y in range(6, 17) for x in range(6, N) if y < len(g) and is_eye(g[y][x])]
    if not eyes:
        return
    y1 = max(y for _, y in eyes)
    x0, x1 = min(x for x, _ in eyes) - 3, max(x for x, _ in eyes) + 3
    for y in (y1 - 2, y1 - 1, y1):
        for x in range(max(0, x0), min(N, x1 + 1)):
            g[y][x] = tones[(x // 2 + (y - y1) * 3 + t) % 7]


def bee(g, R, t, sleeping=False):
    if sleeping:
        return
    d = head_top(g) - 4
    for (x, y) in ((10, 5), (9, 4), (9, 3), (8, 2), (11, 5), (12, 4), (12, 3), (13, 2)):  # feelers
        g[y + d][x] = "k"
    bob = t % 2
    for (x, y) in ((7, 1), (8, 1), (13, 1), (14, 1)):
        g[y + d - bob * 0][x] = "y"
    for (x, y) in ((7, 0), (8, 0), (13, 0), (14, 0), (6, 1), (15, 1)):
        if y + d >= 0:
            g[y + d][x] = "k"
    up = t % 2 == 1  # wings on its back, buzzing
    wing = ({(2, -8): "W", (1, -8): "W", (0, -7): "W", (1, -7): "w", (2, -7): "w", (3, -7): "w", (1, -6): "W", (2, -6): "w"} if up else
            {(1, -6): "W", (0, -5): "W", (1, -5): "w", (2, -5): "w", (2, -6): "w", (3, -6): "W", (1, -4): "W"})
    for (x, y), c in wing.items():
        if g[R + y][x] in (".", "a") or x < TAIL_X:
            g[R + y][x] = c
    g[R - 3][2] = g[R - 3][1] = "k"  # a tiny stinger where the tail was


def plush(g, R, t, sleeping=False):
    d = head_top(g) - 4
    eyes = [(x, y) for y in range(6, 17) for x in range(6, N) if y < len(g) and is_eye(g[y][x])]
    BTN = [".bb.", "bhcb", "bchb", ".bb."]
    if eyes and not sleeping:
        # a sewn-on button for each eye: the left eye and the right eye are the eye dots left and right of the middle
        xs = sorted({x for x, _ in eyes})
        y0 = min(y for _, y in eyes) - 1
        for x0 in (xs[0] - 1, xs[-1] - 2):
            put(g, x0, y0, BTN)
    elif eyes:  # asleep: the buttons stay, a stitched line under them
        for (x, y) in eyes:
            g[y][x] = "b"
    if not sleeping:
        put(g, 13, R - 6, [".UU.", "UhfU", "UfhU", ".UU."])  # a big pink button on the tummy
        for yy, row in enumerate(["pPpP", "PpPp", "pPpP"]):  # a checked cloth patch on the side
            for xx, c in enumerate(row):
                g[R - 4 + yy][6 + xx] = c
        for (x, y) in ((6, -5), (8, -5), (10, -4), (10, -2), (7, -1), (9, -1)):
            g[R + y][x] = "J"
    for (x, y) in () if sleeping else ((6, 5), (7, 6), (7, 5), (6, 6)):  # a cross stitch on one ear
        if 0 <= y + d:
            g[y + d][x] = "J" if (x + y) % 2 == 0 else "U"
    if not sleeping:
        g[3 + d][17] = "J"; g[2 + d][18] = "J"  # a loose thread on the other ear


def recolour(g, name, mid=15):
    for y, row in enumerate(g):
        for x, c in enumerate(row):
            if isinstance(c, tuple):
                if c == EAR and (name == "볼빨간곰" or (name == "반반곰" and x > mid)):
                    row[x] = "kE"
                continue
            if name == "점프슈트":
                row[x] = WHITE.get(c, c)
            elif name == "볼빨간곰":
                row[x] = BLACK.get(c, c)
            elif name == "반반곰":
                row[x] = (HALF_W if x <= mid else HALF_K).get(c, c)


def cheeks(g):
    """big round red cheeks where the little pink ones were"""
    spots = [(x, y) for y in range(8, 18) for x in range(N) if y < len(g) and g[y][x] == "H"]
    for (x, y) in spots:
        for (a, b) in ((0, 0), (0, 1), (-1, 0), (-1, 1), (1, 0), (1, 1)):
            xx, yy = x + a, y + b
            if 0 <= xx < N and g[yy][xx] in ("D", "E", "F"):
                g[yy][xx] = "H"
        g[y][x] = "kr"


EXTRA = {}  # more clothes from other scripts: name -> draw(g, R, t, sleeping), with BODIES[name]


def finish(g, name, R, t, sleeping=False):
    if name in EXTRA:
        EXTRA[name](g, R, t, sleeping)
    if name == "꿀벌":
        bee(g, R, t, sleeping)
    elif name == "봉제인형":
        plush(g, R, t, sleeping)
    elif name == "볼빨간곰":
        cheeks(g)
    if name in MOSAIC:
        mosaic(g, name, t)
    if name in ("점프슈트", "볼빨간곰", "반반곰"):
        recolour(g, name, mid=17 if sleeping else 15)
    return g


# ----- the moves, the same as the overalls' but in these clothes (no straps, no pockets)
def walk(name, frame, t):
    g, R = S["dressed"](frame)
    return finish(g, name, R, t)


def held(name, i):
    g, R = S["dressed"](S["cell"](S["HELD"], i))
    return finish(g, name, R, i)


def bulge(g, R):
    """the round tummy puffs out a dot: whatever it wears goes with it"""
    for y in (R - 2, R - 1):
        g[y][22], g[y][21] = g[y][21], g[y][20]


def pat(name, k):
    left, land = k % 4 < 2, k % 2 == 0
    g, R = S["dressed"](S["BASE"], paws="none")
    if land:
        bulge(g, R)
    lift = 0 if land else -1
    if left:
        put(g, 10, R - 4 + lift, S["PAW_ON"]["left"]); put(g, 17, R - 6, S["PAW_UP"])
    else:
        put(g, 15, R - 4 + lift, S["PAW_ON"]["right"]); put(g, 7, R - 6, S["PAW_UP"])
    S["face"](g, "happy", mouth=0 if k % 8 < 4 else 1)
    if land:
        put(g, 1 if left else 22, R - 7, ["K.", ".K"] if left else [".K", "K."])
    g = finish(g, name, R, k)
    if name == "봉제인형" and land:  # the tummy button bounces
        put(g, 13, R - 7, [".UU.", "UhfU", "UfhU", ".UU."]); g[R - 3][13] = g[R - 3][16] = "D"
    return g


def yawn(name, k):
    t = S["TALL"][k]
    g, R = S["dressed"](S["BASE"], tall=t)
    up = -t
    if 2 <= k < 12:
        S["face"](g, "squeeze", up, S["MOUTH"][k - 2])
        if k >= 6:
            g[13 + up][10] = (120, 190, 240)
    elif 12 <= k < 20:
        S["face"](g, "sleepy", up, 0 if k % 2 else 1)
    elif 20 <= k < 24:
        S["face"](g, "happy")
    return finish(g, name, R, k // 3)


def honey(name, k):
    g, R = S["dressed"](S["BASE"], paws="left" if k >= 3 else "both")
    g = finish(g, name, R, k // 3)
    for (x, y) in [(12, -4), (15, -4), (13, -4)][:0 if k < 10 else 1 if k < 14 else 2 if k < 18 else 3]:
        g[R + y][x], g[R + y + 1][x] = "Y", "y"
    put(g, 16, R - 5, S["POT"])
    if 3 <= k < 5:
        put(g, 18, R - 8, S["PAW_UP"])
    elif 5 <= k < 8:
        put(g, 18, R - 6, S["PAW_HONEY"])
    elif 8 <= k < 10:
        put(g, 18, R - 9, S["PAW_HONEY"]); g[R - 6][20] = "y"
    elif 10 <= k < 18:
        put(g, 17 + (k % 2), R - 9, S["PAW_HONEY"])
    if k >= 10:  # the face again on top: lick lick (and the mosaic over it)
        S["face"](g, "happy", mouth=(1 if k % 2 else 0) if k < 18 else 0)
        if name in MOSAIC:
            mosaic(g, name, k // 3)
        if name in ("점프슈트", "볼빨간곰", "반반곰"):
            recolour(g, name)
        if name == "봉제인형":
            plush(g, R, k)
            put(g, 16, R - 5, S["POT"])
    return g


SLEEP_BODY = {  # lying on its tummy, seen from the side: the body is x 0-10, the head to the right
    "꿀벌": lambda x, y, c: "k" if c == "B" else ("k" if x % 3 == 0 else "y"),
    "빨간티": lambda x, y, c: c if c == "B" or x < 6 else ("R" if y == 14 or x == 6 else "r"),
    "점프슈트": lambda x, y, c: "N" if c == "B" else ("N" if x == 5 else "O" if y < 21 else "Q"),
}


def sleep(name):
    g = S["grid_of"](S["cell"](S["SLEEP"], 0))
    src = [list(r) for r in g]
    paint = SLEEP_BODY.get(name)
    if paint:
        for y in range(14, 24):
            for x in range(0, 11):
                c = src[y][x]
                if c not in (".", "a"):
                    g[y][x] = paint(x, y, c)
    if name == "봉제인형":
        for yy, row in enumerate(["pPp", "PpP"]):
            for xx, c in enumerate(row):
                g[17 + yy][4 + xx] = c
        for (x, y) in ((3, 16), (5, 16), (7, 17), (3, 19), (5, 19)):
            if src[y][x] not in (".", "a"):
                g[y][x] = "J"
    return finish(g, name, 22, 0, sleeping=True)


def frame(g):
    return S["render"](g, pad=0).crop((0, 0, N, N))


def sheet(name):
    return Image.open(os.path.join(SK, f"곰돌이{name}.png")).convert("RGBA")


def save(key, name, frames):
    out = Image.new("RGBA", (N * len(frames), N), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        out.alpha_composite(f, (i * N, 0))
    out.save(os.path.join(SK, f"곰돌이@{key}{name}.png"))


def make(key):
    S["BODY"][:] = BODIES[key]
    for f in sorted(os.listdir(SK)):
        if not (f.startswith("곰돌이") and f.endswith(".png")) or "@" in f:
            continue
        name = f[len("곰돌이"):-4]
        if name in ("_honey", "_pat", "_yawn", "_sleep"):
            continue
        s = sheet(name)
        n = s.width // N
        if name == "_held":
            save(key, name, [frame(held(key, i)) for i in range(n)])
        else:
            save(key, name, [frame(walk(key, S["cell"](s, i), i)) for i in range(n)])
    save(key, "_honey", [frame(honey(key, k)) for k in range(sheet("_honey").width // N)])
    save(key, "_pat", [frame(pat(key, k)) for k in range(sheet("_pat").width // N)])
    save(key, "_yawn", [frame(yawn(key, k)) for k in range(sheet("_yawn").width // N)])
    save(key, "_sleep", [frame(sleep(key))])
    print("saved", key)


if __name__ == "__main__":
    walk_sheet = sheet("")
    S["WALK"], S["HELD"], S["SLEEP"] = walk_sheet, sheet("_held"), sheet("_sleep")
    S["BASE"] = S["cell"](walk_sheet, 0)
    keep = list(S["BODY"])
    for key in ONLY or list(BODIES):
        make(key)
    S["BODY"][:] = keep
