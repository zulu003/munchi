"""Frog hop drafts after the user's reference (2026-12-16, a side-view frog jump cycle): the whole body tilts up
on take-off, the back legs stretch out long behind with the feet trailing, the front arms reach forward, then the
body tips down and lands front paws first. Tilt is a column shear (keeps the dots crisp).
    python frog_jump_sian.py OUTDIR"""
import importlib.util, os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
_argv = sys.argv; sys.argv = [sys.argv[0]]
spec = importlib.util.spec_from_file_location("mk", os.path.join(HERE, "make_frog_new_skins.py"))
mk = importlib.util.module_from_spec(spec); spec.loader.exec_module(mk)
sys.argv = _argv
N, CX = mk.N, 12

# columns move together in bands that keep each eye and the mouth whole (eyes at x 11-12 and 18-19, mouth 15-18)
BANDS = [(0, 4), (5, 9), (10, 14), (15, 20), (21, 24)]
def shift_at(x, k):
    for a, b in BANDS:
        if a <= x <= b:
            return round(((a + b) / 2 - CX) * k)
def tilt(g, k):
    """k > 0: the front (right) goes up, k < 0: it tips down"""
    out = [["."] * N for _ in range(N)]
    for x in range(N):
        dy = shift_at(x, k)
        for y in range(N):
            if g[y][x] != "." and 0 <= y - dy < N:
                out[y - dy][x] = g[y][x]
    return out
def T(x, y, k, up):
    return x, y - shift_at(min(max(x, 0), N - 1), k) - up
def line(pts):
    cells = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            c = (round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n))
            if not cells or cells[-1] != c:
                cells.append(c)
    return cells
def limb(g, pts, fill="E", toes=None):
    """a leg one dot thick (two where it bends), outlined dark; toes: list of (dx, dy) from the last point"""
    cells = set(line(pts))
    cells = {(x, y) for x, y in cells if 0 <= x < N and 0 <= y < N}
    for x, y in cells:
        g[y][x] = fill
    out = set()
    for x, y in cells:
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if 0 <= x + a < N and 0 <= y + b < N and g[y + b][x + a] in ".A":
                out.add((x + a, y + b))
    for x, y in out:
        g[y][x] = "B"
    if toes:
        fx, fy = pts[-1]
        for a, b in toes:
            if 0 <= fx + a < N and 0 <= fy + b < N:
                g[fy + b][fx + a] = "B"
BACK_TOES = [(-1, 0), (-2, 0), (-2, 1), (-1, 1), (-3, 1)]  # a long webbed foot trailing behind
FRONT_TOES = [(1, 0), (1, 1), (0, 1), (-1, 1)]
def fold_away(g):
    """the light patch low at the front is the folded back leg (the user pointed it out, 2026-12-16): when the leg
    unfolds it leaves the body, so that patch turns into plain green body"""
    for y in range(16, N):
        for x in range(10, 22):
            if g[y][x] == "H":
                g[y][x] = "D"
    return g
def thigh(g, pts, toes):
    """the unfolded leg: two dots thick, green on top, the same light colour as the folded leg underneath"""
    cells = [(x, y) for x, y in line(pts) if 0 <= x < N and 0 <= y < N]
    body = set()
    for i, (x, y) in enumerate(cells):
        thin = i > len(cells) * 0.6  # the shin is thinner than the thigh
        body.add((x, y, "E"))
        if not thin and y + 1 < N:
            body.add((x, y + 1, "H"))
    for x, y, c in body:
        g[y][x] = c
    for x, y, c in body:
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if 0 <= x + a < N and 0 <= y + b < N and g[y + b][x + a] in ".A":
                g[y + b][x + a] = "B"
    fx, fy = pts[-1]
    for a, b in toes:
        if 0 <= fx + a < N and 0 <= fy + b < N:
            g[fy + b][fx + a] = "B"
def pose(mood, fi, k, up, s=0, back=None, front=None):
    g = mk.squash(mk.face(mood, fi), s)
    if back:
        g = fold_away(g)
    g = tilt(g, k)
    g = mk.lift(g, up)
    if back:
        thigh(g, back(g, k, up), BACK_TOES)
    if front:
        limb(g, [T(x, y, k, up) if j == 0 else (x, y) for j, (x, y) in enumerate(front(k, up))], fill="D", toes=FRONT_TOES)
    return mk.edge(g)
def bot(g, x):
    """the lowest body dot in column x (the leg hangs below it)"""
    return max((y for y in range(N) if g[y][x] not in ".A"), default=N - 1)
def under(g, k, up, knee, foot):
    """the unfolded leg: from the hip low at the front of the belly, out under the body: knee (x, below body),
    foot (x, below body)"""
    hx, hy = T(15, 21, k, up)
    kx, kd = knee; fx, fd = foot
    return [(hx, hy), (kx, min(N - 2, bot(g, kx) + kd)), (fx, min(N - 2, bot(g, fx) + fd))]
FRAMES = [
    dict(k=0, up=0),
    dict(k=0, up=0, s=-1),
    # take-off: body tilts up, the folded leg opens down and back, its foot still pushing the ground
    dict(k=0.18, up=2, back=lambda g, k, up: under(g, k, up, (11, 1), (5, 1)),
         front=lambda k, up: [(18, 22), (20, 23)]),
    # rising: the leg straight out behind and down, front arms reaching forward
    dict(k=0.28, up=4, back=lambda g, k, up: under(g, k, up, (10, 1), (2, 2)),
         front=lambda k, up: [(19, 21), (22, T(19, 21, k, up)[1] + 1)]),
    # top: body level, the leg trailing long behind
    dict(k=0.06, up=6, back=lambda g, k, up: under(g, k, up, (10, 1), (2, 2)),
         front=lambda k, up: [(19, 21), (21, T(19, 21, k, up)[1] + 2)]),
    # coming down: front tips down, arms reach for the ground, the leg folding back in
    dict(k=-0.2, up=3, back=lambda g, k, up: under(g, k, up, (11, 1), (7, 1)),
         front=lambda k, up: [(18, 22), (20, 23)]),
    dict(k=-0.08, up=0, s=-1),
    dict(k=0, up=0),
]
def sheet(mood=""):
    out = Image.new("RGBA", (N * len(FRAMES), N))
    for i, f in enumerate(FRAMES):
        f = dict(f); k, up, s = f.pop("k"), f.pop("up"), f.pop("s", 0)
        out.alpha_composite(mk.pic(pose(mood, i, k, up, s, f.get("back"), f.get("front"))), (i * N, 0))
    return out
if __name__ == "__main__":
    od = sys.argv[1]
    sh = sheet()
    sh.save(os.path.join(od, "개구리.png"))
    f = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 18)
    lab = ["앉음", "웅크림", "도약", "뻗기", "꼭대기", "내려오기", "착지", "앉음"]
    S = 180; im = Image.new("RGBA", (8 * S, S + 34), (255, 248, 236, 255)); d = ImageDraw.Draw(im)
    for i in range(8):
        im.alpha_composite(sh.crop((i * N, 0, i * N + N, N)).resize((S, S), Image.NEAREST), (i * S, 34))
        d.text((i * S + 10, 6), lab[i], fill=(50, 90, 50), font=f)
    im.save(os.path.join(od, "frames.png"))
