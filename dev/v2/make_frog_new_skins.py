"""Builds the new frog (picked 2026-12-16: small, compact, turned three-quarters, eyes up in two bumps) for every
picture the pet uses, dotted by hand in frog_new_sian.TURNED2: the hopping walk (8 frames), every mood sheet,
sleep, and its own moves (tongue, croak, crouch, stretch, land). The old asset frog is kept in frog_orig/.
    python make_frog_new_skins.py [--out folder]   (default: the pet's skins folder)"""
import importlib.util, json, os, shutil, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.expanduser("~/.claude/pixel-pet/skins")
OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else SK
spec = importlib.util.spec_from_file_location("frog_new_sian", os.path.join(HERE, "frog_new_sian.py"))
fs = importlib.util.module_from_spec(spec); spec.loader.exec_module(fs)
N = 25
PAL = dict(fs.PAL)
PAL.update({"R": (200, 70, 80), "K": (250, 205, 60), "T": (90, 170, 240), "S": (250, 226, 200),
            "Q": (240, 110, 140), "U": (200, 70, 100)})  # Q, U: the tongue, the same pinks the pet draws beside it
BASE = [list(r) for r in fs.TURNED2]
EYES = [(11, 14), (18, 14)]  # top-left of each 2x2 eye
MOUTH = (15, 16)             # top-left of the 4x2 mouth
# ----- faces: each mood's eyes (drawn over a cleared patch) and mouth
def clear(g, x0, y0, w, h):
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            if g[y][x] in "GWPRKT":
                g[y][x] = "D"
def put(g, x0, y0, rows):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != ".":
                g[y0 + j][x0 + i] = ch
def eyes(g, pat, dx=0, dy=0, both=None):
    for n, (x, y) in enumerate(EYES):
        clear(g, x - 1, y - 1, 4, 3)
        p = pat if both is None else both[n]
        put(g, x + dx, y + dy, p)
def mouth(g, pat):
    x, y = MOUTH
    for yy in (y, y + 1):
        for xx in range(x, x + 4):
            if g[yy][xx] in "BR" and (xx, yy) not in ((14, 16), (14, 17)):
                g[yy][xx] = "D"
    put(g, x, y, pat)
SMILE = ["B..B", ".BB."]
OPEN = ["BRRB", ".BB."]
FROWN = [".BB.", "B..B"]
FLAT = ["....", "BBBB"]
def face(mood, fi=0):
    g = [row[:] for row in BASE]
    if mood in ("", "idle"):
        return g
    if mood == "happy":
        eyes(g, [".GG.", "G..G"], dx=-1); mouth(g, OPEN)
    elif mood == "love":
        eyes(g, ["R.R", "RRR", ".R."], dy=-1); mouth(g, OPEN)
    elif mood == "star":
        eyes(g, [".K.", "KKK", ".K."], dy=-1); mouth(g, OPEN)
    elif mood == "dizzy":
        eyes(g, ["G.G", ".G.", "G.G"], dy=-1); mouth(g, ["....", "BBBB"] if fi % 2 else [".BB.", "B..B"])
    elif mood == "cry":
        eyes(g, ["GG", "GG"]); mouth(g, FROWN)
        for x, y in EYES:
            put(g, x, y + 2, ["T"]); put(g, x, y + 3 + fi % 2, ["T"])
    elif mood == "angry":
        eyes(g, None, both=[["G.", "GG"], [".G", "GG"]]); mouth(g, FROWN)
    elif mood == "meh":
        eyes(g, ["..", "GG"]); mouth(g, FLAT)
    elif mood == "sleepy":
        eyes(g, ["..", "GG"]); mouth(g, ["....", ".BB."])
    elif mood == "mischief":
        eyes(g, None, both=[["..", "GG"], ["GG", "GW"]]); mouth(g, ["...B", "BBB."])
    elif mood == "oops":
        eyes(g, ["WG", "GG"]); mouth(g, OPEN)
    elif mood == "confused":
        eyes(g, None, both=[["GG", "GW"], ["..", "GG"]]); mouth(g, ["....", "B.BB"])
    elif mood == "sneeze":
        eyes(g, None, both=[["G.", ".G"], [".G", "G."]]); mouth(g, OPEN if fi % 2 else ["....", ".BB."])
    elif mood == "eat":
        eyes(g, [".GG.", "G..G"], dx=-1); mouth(g, OPEN if fi % 2 else SMILE)
    elif mood == "bite":
        eyes(g, ["GG", "GG"]); mouth(g, ["BAAB", ".BB."])
    elif mood == "party":
        eyes(g, [".GG.", "G..G"], dx=-1); mouth(g, OPEN)
    elif mood == "held":
        eyes(g, ["WG", "GG"]); mouth(g, [".BB.", "BRRB"])
    return g
# ----- the hop: how high it is and how squashed (-) or stretched (+), frame by frame
HOP = [(0, 0), (0, -1), (2, 0), (4, 1), (5, 1), (3, 0), (0, -1), (0, 0)]
GROW = 19  # the belly row that goes when squashed and doubles when stretched
def squash(g, s):
    g = [row[:] for row in g]
    for _ in range(-s):
        del g[GROW]; g.insert(0, ["."] * N)
    for _ in range(s):
        g.insert(GROW, g[GROW][:]); del g[0]
    return g
def lift(g, up):
    return [row[:] for row in g[up:]] + [["."] * N for _ in range(up)]
# ----- legs: off the ground the frog's legs come out of its body, so it doesn't hop on its knees
def edge(g):
    for y in range(N):
        for x in range(N):
            if g[y][x] == "." and any(0 <= x + a < N and 0 <= y + b < N and g[y + b][x + a] not in ".A"
                                      for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                g[y][x] = "A"
    return g
def leg(g, x0, y0, x1, y1):
    """a leg from the body at (x0, y0) to a webbed foot at (x1, y1): a dark outline either side of the green"""
    n = max(1, y1 - y0)
    for i in range(1, n):
        y = y0 + i; x = round(x0 + (x1 - x0) * i / n)
        for dx, ch in ((0, "B"), (1, "E"), (2, "B")):
            if 0 <= x + dx < N and g[y][x + dx] in ".A":
                g[y][x + dx] = ch
    for dx in (-1, 0, 1, 2, 3):
        if 0 <= x1 + dx < N and 0 <= y1 < N:
            g[y1][x1 + dx] = "B"
def draw(g, x0, y0, rows):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != "." and 0 <= x0 + i < N and 0 <= y0 + j < N and g[y0 + j][x0 + i] in ".A":
                g[y0 + j][x0 + i] = ch
def limb(g, pts, foot=True):
    """a thick leg through the joints pts [(x, y), ...]: two dots wide, outlined, a webbed foot at the end"""
    cells = set()
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            x = round(x0 + (x1 - x0) * i / n); y = round(y0 + (y1 - y0) * i / n)
            cells |= {(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)}
    cells = {(x, y) for x, y in cells if 0 <= x < N and 0 <= y < N and g[y][x] in ".A"}
    for x, y in cells:
        g[y][x] = "E" if (x, y + 1) not in cells else "D"
    for x, y in cells:
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if 0 <= x + a < N and 0 <= y + b < N and g[y + b][x + a] in ".A":
                g[y + b][x + a] = "B"
    if foot:  # three toes fanned at the end
        fx, fy = pts[-1]
        for a, b in ((-1, 0), (-1, 1), (-1, 2), (0, 2)):
            if 0 <= fx + a < N and 0 <= fy + b < N and g[fy + b][fx + a] in ".A":
                g[fy + b][fx + a] = "B"
def kick(g, i, up):
    """the jump, leg by leg (a frog's legs straighten out behind it, then fold back up):
    push = the back leg straightening down and back, still on the ground; reach = straight out behind, long;
    fold = bending back in at the knee; land = front paws reaching down. The body's bottom is at row 23 - up."""
    yb = 23 - up
    if i == 2:    # push off
        limb(g, [(6, yb - 1), (3, yb + 1), (1, 22)])
    elif i == 3:  # all the way out behind
        limb(g, [(6, yb - 1), (3, yb + 1), (0, yb + 3)])
    elif i == 4:  # folding: knee bends, foot comes forward under
        limb(g, [(6, yb - 1), (2, yb + 1), (5, yb + 3)])
    elif i == 5:  # coming down: front paws first
        limb(g, [(17, yb - 1), (18, 22)], foot=False)
    return edge(g)
LEGS = [None, None, True, True, True, True, None, None]  # per hop frame
def pic(g):
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0)); px = img.load()
    for y in range(N):
        for x in range(N):
            if g[y][x] in PAL:
                px[x, y] = PAL[g[y][x]] + (255,)
    return img
def hop_sheet(mood):
    out = Image.new("RGBA", (N * len(HOP), N))
    for i, (up, s) in enumerate(HOP):
        g = lift(squash(face(mood, i), s), up)
        if LEGS[i]:
            g = kick(g, i, up)
        out.alpha_composite(pic(g), (i * N, 0))
    return out
def strip(pics):
    out = Image.new("RGBA", (N * len(pics), N))
    for i, p in enumerate(pics):
        out.alpha_composite(p, (i * N, 0))
    return out
# ----- its own moves
def tongue(k):
    """watch the fly, mouth open, the tongue out to the right edge (the pet draws the rest beside it), munch"""
    if k < 12:
        return pic(face(""))
    if k < 16:
        g = face("oops")
        reach = [4, 8, 11, 5][k - 12]
        for i in range(min(reach, N - 17)):
            if g[17][17 + i] != "." or i < 8:
                g[17][17 + i] = "Q"
                g[18][17 + i] = "U"
        return pic(g)
    return pic(face("eat", k))
def croak(k):
    """the throat puffs out and back, round and round"""
    g = face("happy" if k % 8 in (3, 4) else "")
    size = [0, 1, 2, 3, 3, 2, 1, 0][k % 8]
    if size:
        sac = {1: [".BB.", "BSSB", ".BB."], 2: [".BBBB.", "BSSSSB", "BSSSSB", ".BBBB."],
               3: ["..BBBB..", ".BSSSSB.", "BSSSSSSB", "BSSSSSSB", ".BBBBBB."]}[size]
        w = len(sac[0])
        put(g, 17 - w // 2, 17, sac)
        mouth(g, ["....", ".BB."])
    return pic(g)
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    keep = os.path.join(HERE, "frog_orig")
    if OUT == SK and not os.path.isdir(keep):
        os.makedirs(keep)
        for f in os.listdir(SK):
            if f.startswith("개구리"):
                shutil.copy(os.path.join(SK, f), os.path.join(keep, f))
    hop_sheet("").save(os.path.join(OUT, "개구리.png"))
    for m in ("angry", "bite", "confused", "cry", "dizzy", "eat", "happy", "held", "love", "meh", "mischief",
              "oops", "party", "sleepy", "sneeze", "star"):
        hop_sheet(m).save(os.path.join(OUT, f"개구리_{m}.png"))
    pic(squash(face("sleepy"), -1)).save(os.path.join(OUT, "개구리_sleep.png"))
    strip([tongue(k) for k in range(24)]).save(os.path.join(OUT, "개구리_tongue.png"))
    strip([croak(k) for k in range(16)]).save(os.path.join(OUT, "개구리_croak.png"))
    strip([pic(face("")), pic(squash(face(""), -1)), pic(squash(face("happy"), -2))]).save(os.path.join(OUT, "개구리_crouch.png"))
    strip([pic(kick(lift(squash(face("happy"), 2), 4), 3, 4))]).save(os.path.join(OUT, "개구리_stretch.png"))
    strip([pic(squash(face(""), -1))]).save(os.path.join(OUT, "개구리_land.png"))
    print("made in", OUT)
