"""Clothes fitted to one friend, frame by frame (2026-12-16: the user wants clothes to follow each friend's body
and moves, not one picture laid on everyone). For every outfit it measures the friend's walking frames (where
its head bumps are, its eyes, how wide its body is under the cheeks), puts the pet's own clothes there, with
hand-drawn pieces where the shared ones don't suit (the frog's beanie, crown and scarf), and writes
skins/<friend>_옷_<outfit>.png: one column per walking frame, the head layer on top, the body layer below,
each frame OUTFIT_PAD dots bigger all round than the friend's, the white rim included. The pet uses these
instead of the shared clothes when they are there.
    python make_wear_fit.py 개구리 [--out folder]"""
import os, sys
from PIL import Image
PET = os.path.expanduser("~/.claude/pixel-pet/desktop_pet.pyw")
SK = os.path.expanduser("~/.claude/pixel-pet/skins")
FRIEND = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "개구리"
OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else SK
src = open(PET, encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
_argv = sys.argv; sys.argv = [PET]
pet = {"__name__": "wearfit", "__file__": PET}; exec(compile(src, "pet", "exec"), pet)
sys.argv = _argv
P = pet["OUTFIT_PAD"]

def art(rows, x0, y0, pal):
    return {(x0 + i, y0 + j): pal[c] for j, r in enumerate(rows) for i, c in enumerate(r) if c != "."}

# ----- the frog: hand-drawn on the sitting frog (top of its bumps at row 12), moved with its head
FROG_BEANIE = (8, 7, ["......WW......",
                      ".....WwwW.....",
                      "....ooooooo...",
                      "...orrhrrrso..",
                      "..orhrrrrrrso.",
                      ".oCwCwCwCwCwCo",
                      ".oCwCwCwCwCwCo"],
               {"o": "#5E1414", "r": "#C0392B", "s": "#8F2222", "h": "#E86A5C", "w": "#F2ECE4", "C": "#D8D0C4", "W": "#FFFFFF"})
FROG_CROWN = (7, 8, ["..y....yy....y..",
                     ".ogo..oggo..ogo.",
                     ".oggoogyygooggo.",
                     ".oGRGGGRRGGGRGo.",
                     ".oooooooooooooo."],
              {"o": "#8A5A10", "g": "#F4C542", "G": "#D39A2A", "y": "#FFF2B0", "R": "#E05050"})

# how far right the friend's own body goes, when it holds something beside it (the devil's trident, x 16-22):
# what it holds is left out of the measuring
BODY_W = {"데빌": 16}
class Frame:
    def __init__(self, im):
        self.im = im; self.n = im.height
        self.w = BODY_W.get(FRIEND, self.n)
        self.top = min(y for y in range(self.n) for x in range(self.w) if self.solid(x, y))
        xs = [x for x in range(self.w) if self.solid(x, self.top)]  # the head's top (both eye bumps, both horns)
        self.cx = (min(xs) + max(xs)) / 2
        self.eye = max(y for y in range(self.n) for x in range(self.w) if im.getpixel((x, y))[3] and im.getpixel((x, y))[:3] == (0, 0, 0))
    def solid(self, x, y):
        p = self.im.getpixel((x, y)) if 0 <= x < self.n and 0 <= y < self.n else (0, 0, 0, 0)
        return p[3] > 0 and p[:3] != (255, 255, 255)
    def row(self, y):
        xs = [x for x in range(self.w) if self.solid(x, y)]
        return (min(xs), max(xs)) if xs else (0, 0)

class BunnyFrame(Frame):
    """The bunny: measured by where it is (dx, dy from walking frame 0), not by its ears' tips. Its ears come out
    through any hat (ears: those dots), its paws and carrot stay in front of any neckwear (front)."""
    def __init__(self, im, base, dx=0, dy=0, ears=None, front=()):
        self.im = im; self.n = im.height; self.w = self.n
        self.base, self.dx, self.dy = base, dx, dy
        self.top, self.cx, self.eye = 8 + dy, 12.5 + dx, 13 + dy
        self.ears = ears if ears is not None else {(x, y) for y in range(9 + dy) for x in range(self.n) if im.getpixel((x, y))[3]}
        self.front = set(front)
    def row(self, y):
        a, z = self.base.row(y - self.dy)
        return a + self.dx, z + self.dx
BUNNY_ACTS = ("groom", "cover", "carrot")
BUNNY_SOFT = {"wear_beanie"}  # the ears come out through holes
def bunny_frames(walk):
    """walking frames (2 and 4 a row up), then every frame of its moves (make_bunny_skins.py)"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import make_bunny_skins as M
    n = walk.height
    base = Frame(walk.crop((0, 0, n, n)))
    frames = [BunnyFrame(walk.crop((i * n, 0, i * n + n, n)), base, 0, -1 if i in (2, 4) else 0) for i in range(walk.width // n)]
    starts = {}
    for act in BUNNY_ACTS:
        starts[act] = len(frames)
        for g, dx, dy, ears, front in M.act_frames(act):
            frames.append(BunnyFrame(M.b.image(g), base, dx, dy, ears, front))
    return frames, starts

def frog_scarf(f, o="#1F4D3A", b="#3FA36B", w="#F2ECE4", knot=None):
    """one soft band just under the cheeks, inside the body's edge, a little knot hanging at the front"""
    y = f.eye + 2
    a, z = f.row(y)
    px = {}
    for x in range(a + 1, z):
        px[(x, y)] = w if x % 3 == 0 else b
        px[(x, y + 1)] = o
    px.update(art(["obbo", "owbo", ".oo."], a + 3 if knot is None else knot(a, z), y + 1, {"o": o, "b": b, "w": w}))
    return px
def frog_band(f, trim, base, shade, clasp=("#F4C542", "#D39A2A"), dots=None):
    """a collar: a trimmed edge under the cheeks and a band below it, a clasp at the front"""
    y = f.eye + 2
    a, z = f.row(y)
    px = {(x, y): trim[(x - a) % len(trim)] for x in range(a - 1, z + 2)}
    a2, z2 = f.row(y + 1)
    px.update({(x, y + 1): (base if (x - a2) % 5 else shade) for x in range(a2, z2 + 1)})
    if dots:
        for x in range(a2 + 2, z2, 4):
            px[(x, y + 1)] = dots
    c = round(f.cx)
    px[(c + 3, y + 1)], px[(c + 2, y + 1)] = clasp
    return px
def frog_ermine(f):
    return frog_band(f, ["#FFFFFF", "#FFFFFF", "#2B1D1D", "#FFFFFF", "#FFFFFF", "#FFFFFF"], "#C0392B", "#8F2222")

HAT_DROP = {"개구리": 1}
NECK_DROP = {"데빌": 1, "토끼": 2}  # the bunny's neck is the narrow row under its round face (row 17), not under the cheeks
NECK_ROW_W = {"토끼"}
NECK_DX = {"토끼": int(os.environ.get("NECK_DX", 3))}  # the bunny's face is turned to the right: its neckwear goes with it  # its neckwear as wide as that row  # the devil's neckwear goes round the top one's bottom edge, below its mouth and fang
HORNS = {"데빌": 3}
# a hat's own width on this friend: the devil's soft hats fit between its horns, brimmed ones stay wide
# and the horns poke out through the brim
ITEM_W = {"데빌": {"wear_beanie": 10, "wear_santahat": 10}}  # rows of horn from the top: they poke out through any hat
ITEM_DROP = {"개구리": {"wear_witchhat": 2}}  # its wide brim floated over the frog's flat head  # the shared hats sat a dot above the frog's bumps
def frog_bow(pal):
    """a small bow just under the mouth, on top of the chin (the big one covered its mouth and cheek)"""
    def item(f, sit):
        nx = 17 + round(f.cx - sit.cx)
        return art(["oo.oo", "obkho", "oo.oo"], nx - 2, f.eye + 3, pal)
    return item
def devil_scarf(o, b, w):
    """the devil's: round the top one's last two rows (on its edge, so it goes up with it), the knot at the
    front, where it walks"""
    return lambda f: frog_scarf(f, o, b, w, knot=lambda a, z: z - 5)
def devil_band(trim, base, shade, clasp=("#F4C542", "#D39A2A"), dots=None):
    """a collar on the devil: a trim row and a band row, both inside its body's edge (nothing sticks out past it
    or into the trident), the clasp at the front"""
    def band(f):
        y = f.eye + 2
        a, z = f.row(y + 1)
        px = {(x, y): trim[(x - a) % len(trim)] for x in range(a + 1, z)}
        px.update({(x, y + 1): (base if (x - a) % 5 else shade) for x in range(a + 1, z)})
        if dots:
            for x in range(a + 3, z - 1, 4):
                px[(x, y + 1)] = dots
        px[(z - 4, y + 1)], px[(z - 5, y + 1)] = clasp
        return px
    return band
NOTHING = ("none", None)
EYE_DX = {"데빌": 1}  # the devil's face is turned a dot toward where it walks (make_devil_skins.py)

# ----- the devil holds a tool of its outfit instead of its trident (the pet takes the trident off: forkless)
def devil_tool(key, lift):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import devil_tools_sian as T
    return {k: "#%02X%02X%02X" % v[:3] for k, v in T.tool_px(key, lift).items()} if key in T.TOOLS else {}
def rotated_tool(key, tip, row):
    """the tool's top lying down, pointing right, its tip at x tip on row row; the shaft back to the body"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import devil_tools_sian as T
    if key not in T.TOOLS:
        return {}
    top, pal, shaft, foot, _ = T.TOOLS[key]
    art = top[:7]  # a long one (the pencil, the candy cane) only shows its end
    h, w = len(art), len(art[0])
    px = {}
    for j, r in enumerate(art):
        for i, c in enumerate(r):
            if c != ".":  # turned a quarter clockwise: the top row ends up on the right
                px[(tip - j, row - w // 2 + i)] = pal[c]
    stick = shaft if isinstance(shaft, str) else "#331010"
    for x in range(15, tip - h + 1):
        px.setdefault((x, row), stick)
    return px
def poke_spots():
    """where the trident is in each frame of the jab: ('up', lift) or ('out', tip x, row)"""
    im = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "devil_orig", "데빌_poke.png")).convert("RGBA")
    n = im.height
    out = []
    for i in range(im.width // n):
        dots = [(x, y) for x in range(16, n) for y in range(n) if im.getpixel((i * n + x, y))[3] and im.getpixel((i * n + x, y))[:3] != (255, 255, 255)]
        ys = [y for _, y in dots]
        if max(ys) - min(ys) > 10:  # standing up
            out.append(("up", 2 - min(ys) if min(ys) < 2 else 0))
        else:
            rows = {}
            for _, y in dots:
                rows[y] = rows.get(y, 0) + 1
            out.append(("out", max(x for x, _ in dots), max(rows, key=rows.get)))
    return out
def add_tool(out, col, c, f, px):
    """the tool on the body layer of column col, with its white rim (only the body counts as in the way)"""
    for (x, y), colour in list(px.items()):
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if q not in px and not (q[0] < 16 and f.solid(*q)):
                px[q] = "#FFFFFF"
    for (x, y), colour in px.items():
        if -P <= x < f.n + P and -P <= y < f.n + P:
            out.putpixel((col * c + x + P, c + y + P), tuple(int(colour[k:k + 2], 16) for k in (1, 3, 5)) + (255,))
FITS = {  # friend: {shared item to replace: its own}
    # the devil: the shared neckwear sat a dot off its body, and the bows floated: bands drawn on its own edge,
    # and no bows
    "데빌": {"wear_scarf": ("fn", devil_scarf("#1F4D3A", "#3FA36B", "#F2ECE4")),
             "wear_redscarf": ("fn", devil_scarf("#5E1414", "#2E8B57", "#FFFFFF")),
             "wear_kerchief": ("fn", devil_scarf("#4A2A17", "#F2ECE4", "#FFFFFF")),
             "wear_collar": ("fn", devil_band(["#FFFFFF", "#FFFFFF", "#2B1D1D"], "#7B4FC9", "#5A35A0")),
             "wear_starcape": ("fn", devil_band(["#F4C542", "#D39A2A"], "#3B3F8F", "#2A2D6A", ("#FFF2B0", "#F4C542"), dots="#FFF2B0")),
             "wear_raincoat": ("fn", devil_band(["#8A6A12"], "#F4C542", "#D9A520", ("#FFFFFF", "#FFFFFF"))),
             "wear_bowtie": NOTHING, "wear_orangebow": NOTHING},
    "개구리": {"wear_beanie": ("art", FROG_BEANIE), "wear_crown": ("art", FROG_CROWN),
             "wear_scarf": ("fn", frog_scarf), "wear_collar": ("fn", frog_ermine),
             # the shared neckwear is thick and covers the frog's face: thin bands under its cheeks instead
             "wear_redscarf": ("fn", lambda f: frog_scarf(f, "#5E1414", "#C0392B", "#FFFFFF")),
             "wear_kerchief": ("fn", lambda f: frog_scarf(f, "#8F2222", "#E05050", "#FFFFFF")),
             "wear_starcape": ("fn", lambda f: frog_band(f, ["#F4C542", "#D39A2A"], "#7B4FC9", "#5A35A0",
                                                         ("#FFF2B0", "#F4C542"), dots="#FFF2B0")),
             "wear_bowtie": ("fns", frog_bow({"o": "#1C2557", "b": "#4A63C9", "k": "#1C2557", "h": "#8FA3EE"})),
             "wear_orangebow": ("fns", frog_bow({"o": "#7A3A0A", "b": "#F29C38", "k": "#4B2E83", "h": "#FFD08A"})),
             "wear_raincoat": ("fn", lambda f: frog_band(f, ["#8A6A12"], "#F4C542", "#D9A520", ("#FFFFFF", "#FFFFFF")))},
}
# where the shared clothes go on the sitting friend (its json's wear spots), and the top row they were set on
def spots(f, spec, sit):
    w = spec["wear"]
    dx, dy = round(f.cx - sit.cx), f.top - sit.top
    a, z = f.row(f.eye + 2 + (NECK_DROP.get(FRIEND, 0) if FRIEND in NECK_ROW_W else 0))
    return {"head": (w["head"][0] + dx, w["head"][1] + dy + HAT_DROP.get(FRIEND, 0)), "head_w": int(w["head_w"]),
            "eyes": [(e[0] + dx + EYE_DX.get(FRIEND, 0), e[1] + dy) for e in w["eyes"]],
            "neck": (round(f.cx) - 1 + NECK_DX.get(FRIEND, 0), f.eye + 2 + NECK_DROP.get(FRIEND, 0)), "neck_w": max(6, z - a - 2),
            **{k: w[k] for k in ("tie", "rain") if k in w}}

def layer_px(f, spec, sit, key, layer):
    px = {}
    own = FITS.get(FRIEND, {})
    for item in pet["OUTFITS"][key][layer]:
        fit = own.get(item.__name__)
        if fit and fit[0] == "none":
            continue
        if fit and fit[0] == "art":
            x0, y0, rows, pal = fit[1]
            px.update({(x + round(f.cx - sit.cx), y + f.top - sit.top): c for (x, y), c in art(rows, x0, y0, pal).items()})
        elif fit and fit[0] == "fns":
            px.update(fit[1](f, sit))
        elif fit:
            px.update(fit[1](f))
        else:
            a = spots(f, spec, sit)
            drop = ITEM_DROP.get(FRIEND, {}).get(item.__name__, 0)
            a["head"] = (a["head"][0], a["head"][1] + drop)
            a["head_w"] = ITEM_W.get(FRIEND, {}).get(item.__name__, a["head_w"])
            px.update(item(a))
    if layer == 0 and FRIEND in HORNS:  # the horns come out through the hat
        for y in range(f.top, f.top + HORNS[FRIEND]):
            for x in range(f.w):
                if f.solid(x, y) and (x, y) in px:
                    px[(x, y)] = "#%02X%02X%02X" % f.im.getpixel((x, y))[:3]
    if isinstance(f, BunnyFrame):
        # the hat sits in front of the ears' roots; an ear flopped down over the face (hiding its eyes, licked)
        # is in front of the hat, and through a soft hat the ears poke out above its band; paws and its carrot
        # are in front of the neckwear
        soft = any(i.__name__ in BUNNY_SOFT for i in pet["OUTFITS"][key][0])
        flopped = {q for q in f.ears if q[1] >= 9 + f.dy}  # in front of the glasses too
        for q in (f.ears if layer == 0 else f.front | flopped):
            if layer == 1 or q[1] >= 9 + f.dy or (soft and q[1] < 7 + f.dy):
                px.pop(q, None)
    for (x, y) in list(px):  # the white rim, outside the friend
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if q not in px and not f.solid(*q):
                px[q] = "#FFFFFF"
    return px

def sheet(key, frames, spec):
    sit = frames[0]
    n = sit.n; c = n + 2 * P
    devil = FRIEND == "데빌"
    jabs = poke_spots() if devil else []
    # columns: one per walking frame; the devil also has one per frame of its jab (in its frame-0 clothes)
    cols = [(i, f) for i, f in enumerate(frames)] + [(0, frames[0])] * len(jabs)
    out = Image.new("RGBA", (c * len(cols), 2 * c), (0, 0, 0, 0))
    lift = spec.get("lift", [])
    for ci, (i, f) in enumerate(cols):
        for layer in (0, 1):
            for (x, y), col in layer_px(f, spec, sit, key, layer).items():
                x, y = int(round(x)), int(round(y))
                if -P <= x < n + P and -P <= y < n + P:
                    out.putpixel((ci * c + x + P, layer * c + y + P), tuple(int(col[k:k + 2], 16) for k in (1, 3, 5)) + (255,))
        if devil:
            if ci < len(frames):
                tool = devil_tool(key, lift[i] if i < len(lift) else 0)
            else:
                spot = jabs[ci - len(frames)]
                tool = devil_tool(key, spot[1]) if spot[0] == "up" else rotated_tool(key, spot[1], spot[2])
            add_tool(out, ci, c, f, tool)
    return out

if __name__ == "__main__":
    import json
    spec = json.load(open(os.path.join(SK, FRIEND + ".json"), encoding="utf-8"))
    walk = Image.open(os.path.join(SK, FRIEND + ".png")).convert("RGBA")
    n = walk.height
    frames = [Frame(walk.crop((i * n, 0, i * n + n, n))) for i in range(walk.width // n)]
    if FRIEND == "토끼":
        frames, starts = bunny_frames(walk)
        print("fit_acts", starts)
    os.makedirs(OUT, exist_ok=True)
    for key in pet["OUTFITS"]:
        if key in pet.get("SECRET_OUTFITS", ()) or key == "디바":  # the bear's own secret look stays the bear's
            continue
        sheet(key, frames, spec).save(os.path.join(OUT, f"{FRIEND}_옷_{key}.png"))
    print("made in", OUT)
