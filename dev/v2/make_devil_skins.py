"""The devil's pictures (2026-12-16, the user picked all of them): made from the untouched ones in devil_orig/.
- both devils look where they walk: the top one's face a dot forward (the shine in its eyes at the back),
  the one below two dots forward; every sheet
- now and then one of them looks elsewhere: 데빌_glance_b.png (the one below looks back),
  데빌_glance_t.png (the top one looks back); walking frames, chosen by the pet
- 가. 끙차… 털썩: 데빌_revolt.png (an act) and 데빌_revolt_side.png (what falls off to the side, left of the frame)
- 다. 살금살금 왁!: 데빌_sneak.png (hunched, sly, walking frames) and 데빌_boo.png (an act)
(나. the tail and the wings are drawn by the pet itself: DEVIL_TAILS, DEVIL_WINGS)
    python make_devil_skins.py [--out folder]"""
import os, sys, shutil, json
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
ORIG = os.path.join(HERE, "devil_orig")
SK = os.path.expanduser("~/.claude/pixel-pet/skins")
OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else SK
N = 23
WHITE = (255, 255, 255)
RED = (232, 39, 39, 255)
OUTLINE, CHEEK, DROP, BLACK = (51, 16, 16), (250, 115, 62), (143, 211, 255), (0, 0, 0)
os.makedirs(ORIG, exist_ok=True)
for n in os.listdir(SK):
    made = ("_glance", "_revolt", "_sneak", "_boo", "_옷_")
    if n.startswith("데빌") and n.endswith(".png") and not any(m in n for m in made) and not os.path.exists(os.path.join(ORIG, n)):
        shutil.copy(os.path.join(SK, n), os.path.join(ORIG, n))

def frames_of(sheet):
    return [sheet.crop((i * N, 0, i * N + N, N)) for i in range(sheet.width // N)]
def sheet_of(frames):
    s = Image.new("RGBA", (N * len(frames), N), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        s.alpha_composite(f, (i * N, 0))
    return s
def px(img, x, y):
    return img.getpixel((x, y)) if 0 <= x < img.width and 0 <= y < img.height else (0, 0, 0, 0)
def solid(img, x, y):
    p = px(img, x, y)
    return p[3] > 0 and p[:3] != WHITE
def horn_top(fr):
    return min(y for y in range(N) for x in range(16) if solid(fr, x, y))

# ----- turning the faces
def turn_top(fr, dx):
    """the top devil's face moved dx dots (its inside only, x 3-13), the shine of plain eyes put at the back"""
    out = fr.copy()
    t = horn_top(fr)
    y0, y1 = t + 4, t + 9  # from the row under its forehead to its fang
    for y in range(y0, y1 + 1):
        row = [px(fr, x, y) for x in range(3, 14)]
        for i in range(11):
            j = i - dx
            if 0 <= j < 11:
                out.putpixel((3 + i, y), row[j])
            else:  # the side it moved away from: plain skin (its shading kept)
                c = row[i]
                out.putpixel((3 + i, y), c if c[:3] not in (OUTLINE, CHEEK, BLACK, WHITE) else RED)
    ey = t + 5
    for x in range(3, 13):  # plain 2x2 eyes: black, black / black, shine
        a, b, c, d = px(out, x, ey), px(out, x + 1, ey), px(out, x, ey + 1), px(out, x + 1, ey + 1)
        if a[:3] == BLACK and b[:3] == BLACK and c[:3] == BLACK and d[:3] == WHITE:
            back = x if dx > 0 else x + 1
            for xx in (x, x + 1):
                for yy in (ey, ey + 1):
                    out.putpixel((xx, yy), (255, 255, 255, 255) if (xx, yy) == (back, ey) else (0, 0, 0, 255))
    return out

def turn_bottom(fr, dx):
    """the devil below: its > < eyes, gritted mouth and cheeks moved dx dots, its drop to the back of its head"""
    out = fr.copy()
    feats = {}
    for y in range(14, 19):
        for x in range(3, 14):
            c = px(fr, x, y)
            if c[3] and c[:3] in (OUTLINE, CHEEK, DROP):
                feats[(x, y)] = c
                out.putpixel((x, y), RED)
    for (x, y), c in feats.items():
        if c[:3] == DROP:
            out.putpixel((3 if dx > 0 else 12, y), c)
        elif 3 <= x + dx <= 13:
            out.putpixel((x + dx, y), c)
    return out

def turned(fr, top=1, bottom=2):
    return turn_bottom(turn_top(fr, top), bottom)

# ----- parts, for the moves (from the lifted walking frame: top rows 0-10, below rows 12-22, trident x 16-22)
walk0 = Image.open(os.path.join(ORIG, "데빌.png")).convert("RGBA")
WALK = frames_of(walk0)
def strip(img, box):
    x0, y0, x1, y1 = box
    return {(x - x0, y - y0): px(img, x, y)[:3] for x in range(x0, x1) for y in range(y0, y1)
            if px(img, x, y)[3] and px(img, x, y)[:3] != WHITE}
TOP = strip(WALK[2], (0, 0, 16, 11)); TOP.update({(6, 7): WHITE, (11, 7): WHITE, (9, 9): WHITE})
BOT = strip(WALK[2], (0, 12, 16, 23))
FORK = strip(WALK[2], (16, 0, 23, 23))
PAL = {"O": OUTLINE, "e": RED[:3], "g": BLACK, "h": CHEEK, "i": (126, 16, 48), "j": DROP, "W": WHITE, "p": (255, 150, 170)}

class Pic:
    def __init__(self, w, h):
        self.w, self.h, self.px = w, h, {}
    def add(self, part, x, y):
        for (a, b), c in part.items():
            self.px[(a + x, b + y)] = c
    def put(self, x, y, rows):
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch in PAL:
                    self.px[(x + i, y + j)] = PAL[ch]
    def image(self):
        img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        for (x, y), c in self.px.items():
            if c == WHITE:
                continue
            for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if q not in self.px and 0 <= q[0] < self.w and 0 <= q[1] < self.h:
                    img.putpixel(q, (255, 255, 255, 255))
        for (x, y), c in self.px.items():
            if 0 <= x < self.w and 0 <= y < self.h:
                img.putpixel((x, y), c + (255,))
        return img

def top_face(p, x, y, kind):
    """faces for the top devil (the part's own dots: eyes x 5-6 and 10-11, rows 6-7), a dot forward"""
    p.put(x + 4, y + 5, ["eeeeeeeee", "eeeeeeeee", "eeeeeeeee", "eeeeeeeee"])
    p.put(x + 5, y + 8, ["h"]); p.put(x + 13, y + 8, ["h"])
    if kind == "plain":  # looking ahead: the shine at the back of each eye
        p.put(x + 6, y + 6, ["Wg...Wg", "gg...gg"]); p.put(x + 8, y + 8, ["OOO", "..W"])
    elif kind == "oops":   # > <, a little o
        p.put(x + 6, y + 5, ["g....g", ".g..g.", "g....g"]); p.put(x + 8, y + 8, ["OO", "OO"])
    elif kind == "sly":  # half shut, a smirk
        p.put(x + 6, y + 6, ["OOO..OOO", ".gg...gg"]); p.put(x + 8, y + 8, ["...O", "OOO."])
    elif kind == "boo":  # wide eyes, big open mouth
        p.put(x + 6, y + 5, ["gg...gg", "gg...gg", "gW...gW"]); p.put(x + 7, y + 8, ["OOOO", "OiiO", "OppO", ".OO."])
    elif kind == "grin":  # ^ ^ and the fang
        p.put(x + 6, y + 6, [".g...g.", "g.g.g.g"]); p.put(x + 8, y + 8, ["OOO", "..W"])
def bot_face(p, x, y, kind):
    p.put(x + 4, y + 2, ["eeeeeeeeee"] * 5)
    if kind == "phew":
        p.put(x + 6, y + 3, [".O....O.", "O.O..O.O"]); p.put(x + 8, y + 5, ["O..O", ".OO."])
        p.put(x + 5, y + 4, ["h"]); p.put(x + 13, y + 4, ["h"])
    elif kind == "worn":
        p.put(x + 6, y + 3, ["OO...OO"]); p.put(x + 9, y + 5, ["OO", "OO"]); p.put(x + 3, y + 2, ["j", "j"])
    else:  # "strain": the usual > < and gritted teeth, two dots forward
        p.put(x + 6, y + 2, ["O......O", ".O....O.", "O......O"]); p.put(x + 7, y + 5, ["..O.O", ".O.O.O"])
        p.put(x + 3, y + 2, ["j", "j"])

SIDE = 16             # the room left of the frame the falling devil needs
W, H = SIDE + N, N
def devil(p, top=(0, 0), bot=(0, 0), tf=None, bf="strain", fork=True, feet=None):
    bx, by = SIDE + bot[0], 12 + bot[1]
    p.add(BOT if feet is None else strip(WALK[feet], (0, 12, 16, 23)), bx, by)
    bot_face(p, bx, by, bf)
    if fork:
        p.add(FORK, SIDE + 16, 0)
    if top is not None:
        tx, ty = SIDE + top[0], 2 + top[1]
        p.add(TOP, tx, ty)
        top_face(p, tx, ty, tf or "plain")
def lone_top(p, x, y, kind):
    p.add(TOP, SIDE + x, 2 + y); top_face(p, SIDE + x, 2 + y, kind)

def revolt(k):
    """44 frames: wobble, slip off to the left, the one below sighs, the top one hops back on, 히히"""
    p = Pic(W, H)
    if k < 10:
        s = [0, 1, 0, -1, 0, 1, 2, 1, -1, -2][k]
        devil(p, bot=(s // 2, 0), top=(s, 0), tf="oops" if k >= 7 else "plain")
    elif k < 14:
        path = [(-4, 1), (-8, 4), (-12, 8), (-14, 10)][k - 10]
        devil(p, top=None, bf="worn"); lone_top(p, *path, "oops")
    elif k < 24:
        up = [-1, -2, -2, -2, -2, -1, 0, 0, 0, 0][k - 14]
        devil(p, top=None, bot=(0, up), bf="phew"); lone_top(p, -14, 10, "oops" if k < 18 else "sly")
    elif k < 32:
        path = [(-14, 10), (-13, 6), (-11, 1), (-8, -2), (-5, -2), (-2, -1), (0, 0), (0, 0)][k - 24]
        devil(p, top=None, bf="phew" if k < 30 else "strain"); lone_top(p, *path, "grin")
    else:
        devil(p, tf="grin" if k < 38 else "plain")
    return p.image()

def sneak(i):
    """hunched: the top one a dot lower, sly eyes; the feet of walking frame i"""
    p = Pic(W, H)
    devil(p, top=(0, 1), tf="sly", feet=i)
    return p.image()
def boo(k):
    """12 frames: a breath in, 왁! (up two dots, mouth wide), then a grin"""
    p = Pic(W, H)
    if k < 2:
        devil(p, top=(0, 1), tf="sly")
    elif k < 8:
        devil(p, top=(0, [-2, -2, -2, -1, -1, 0][k - 2]), tf="boo")
    else:
        devil(p, tf="grin")
    return p.image()

def centre(img):
    return img.crop((SIDE, 0, SIDE + N, N))
def side(img):
    return img.crop((0, 0, SIDE, N))

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    plain_top = {}
    for n in sorted(os.listdir(ORIG)):
        if not n.endswith(".png"):
            continue
        sheet = Image.open(os.path.join(ORIG, n)).convert("RGBA")
        if sheet.height != N:
            continue
        sheet_of([turned(f) for f in frames_of(sheet)]).save(os.path.join(OUT, n))
    sheet_of([turned(f, 1, -2) for f in WALK]).save(os.path.join(OUT, "데빌_glance_b.png"))
    sheet_of([turned(f, -1, 2) for f in WALK]).save(os.path.join(OUT, "데빌_glance_t.png"))
    rv = [revolt(k) for k in range(44)]
    sheet_of([centre(f) for f in rv]).save(os.path.join(OUT, "데빌_revolt.png"))
    s = Image.new("RGBA", (SIDE * 44, N), (0, 0, 0, 0))
    for k, f in enumerate(rv):
        s.alpha_composite(side(f), (k * SIDE, 0))
    s.save(os.path.join(OUT, "데빌_revolt_side.png"))
    sheet_of([centre(sneak(i)) for i in range(5)]).save(os.path.join(OUT, "데빌_sneak.png"))
    sheet_of([centre(boo(k)) for k in range(12)]).save(os.path.join(OUT, "데빌_boo.png"))
    print("made in", OUT)
