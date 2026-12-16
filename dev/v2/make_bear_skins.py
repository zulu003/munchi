"""Builds the new bear (picked 2026-12-16: honey colour, 통통 body, round ears, flat cream snout) for every picture the
pet uses: the walking sheet and each mood sheet, made from the bunny's sheets (its faces and steps), with the bear's own
ears, body, snout, cheeks and colours. The old bear's pictures are kept in bear_orig/ (the first time).
    python make_bear_skins.py [--out folder]   (default: the pet's skins folder)"""
import json, os, shutil, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.expanduser("~/.claude/pixel-pet/skins")
OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else SK
g0 = {"__file__": os.path.join(HERE, "bear_bunny_sian.py"), "__name__": "bear"}
exec(open(os.path.join(HERE, "bear_bunny_sian.py"), encoding="utf-8").read().split("if __name__")[0], g0)
N, EARS, BODY, COL = g0["N"], g0["EARS"], g0["BODY_SLIM"], g0["COLS"]["꿀빛"]
OUTLINE, FUR, SHADE, EARPINK, BLACK, WHITE = (74, 51, 70), (247, 241, 238), (210, 194, 206), (244, 163, 188), (0, 0, 0), (255, 255, 255)
NOSE = (232, 112, 143)
base = Image.open(os.path.join(SK, "토끼.png")).convert("RGBA")
def cells(frame):
    px = frame.load(); g = [["."] * N for _ in range(N)]
    for y in range(N):
        for x in range(N):
            c = px[x, y]
            if c[3] == 0:
                continue
            rgb = c[:3]
            g[y][x] = {OUTLINE: "B", FUR: "D", SHADE: "E", EARPINK: "I", BLACK: "G", WHITE: "A"}.get(rgb, rgb)
    for y in range(N):
        for x in range(1, N - 1):
            if g[y][x] == "A" and g[y][x - 1] not in (".", "A") and g[y][x + 1] not in (".", "A"):
                g[y][x] = "W" if "G" in (g[y][x - 1], g[y - 1][x], g[y][x + 1]) else "C"
    return g
def offset(fi):
    g = cells(base.crop((fi * N, 0, fi * N + N, N)))
    eyes = [(x, y) for y in range(N) for x in range(N) if g[y][x] == "G"]
    return min(x for x, _ in eyes) - 12, min(y for _, y in eyes) - 12
def bear(frame, fi):
    g = cells(frame)
    dx, dy = offset(fi)
    for y in range(0, 9 + dy):
        g[y] = ["."] * N
    for y, row in enumerate(EARS):
        for x, ch in enumerate(row):
            if 0 <= x + dx < N and 0 <= y + dy < N and (ch != "." or y < 8):
                g[y + dy][x + dx] = ch
    for y, row in enumerate(BODY):
        g[min(16 + dy + y, N - 1)] = list(row)
    if fi % 2 == 1:
        g[N - 1] = list("....ABBBBA......ABBA.....") if fi % 4 == 1 else list(".....ABBA.......ABBBBA...")
    nx, ny = 16 + dx, 14 + dy
    if g[ny][nx] == NOSE:
        g[ny][nx] = "D"
    def paint(cs, ch):
        for x, y in cs:
            if g[y][x] in ("D", "E", "C"):
                g[y][x] = ch
    paint([(nx + i, ny) for i in (-3, -2, 1, 2)] + [(nx + i, ny + 1) for i in range(-3, 3)]
          + [(nx + i, ny + 2) for i in range(-2, 2)], "H")
    for x in (nx - 1, nx):  # the bear's nose always shows (the bunny's pink mouth marks go just under it)
        if g[ny][x] not in ("G", "W", "B"):
            if isinstance(g[ny][x], tuple) and g[ny + 1][x] in ("D", "H"):
                g[ny + 1][x] = g[ny][x]
            g[ny][x] = "N"
    for x in (nx - 7, nx + 2):
        if g[ny + 5][x] in ("D", "H"):
            g[ny + 5][x] = "E"
            if g[ny + 4][x] in ("D", "H"):
                g[ny + 4][x] = "E"
    paint([(11 + dx, 14 + dy), (20 + dx, 14 + dy)], "P")
    paint([(nx + i, ny + 4) for i in range(-4, 0)] + [(nx + i, ny + 5) for i in range(-5, 1)]
          + [(nx + i, ny + 6) for i in range(-4, 0)], "H")
    if all(ch == "." for ch in g[0]):
        g = g[1:] + [["A" if ch == "B" else "." for ch in g[-1]]]
    pal = dict(COL); pal.update({"A": WHITE, "G": BLACK, "W": WHITE})
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0)); px = img.load()
    for y in range(N):
        for x in range(N):
            ch = g[y][x]
            if isinstance(ch, tuple):
                px[x, y] = ch + (255,)
            elif ch in pal:
                px[x, y] = pal[ch] + (255,)
    return img
SLEEP = [  # curled up asleep: round ears on top, eyes shut, nose on a cream patch
    ".........................",
    ".........................",
    ".........................",
    ".........................",
    ".........................",
    ".........................",
    ".........................",
    ".........................",
    ".........................",
    ".........................",
    "........AAA...AAA........",
    ".......ABBBA.ABBBA.......",
    "......ABIIDBABIIDBA......",
    ".....ABEDDDBBBDDDDBA.....",
    "....ABEDDCCDDDDDDDDBA....",
    "....ABEDCDDDDDDDDDDBA....",
    "....ABEDDDDDDBBDBBDBA....",
    "....ABEDDDPDDHNNHPDBA....",
    "....ABEDDDDDDHHHHDEBA....",
    "....ABEDDDDDDDDDDEEBA....",
    "....ABEDDDDDDDDDEEEBA....",
    ".....ABEEDDDDDDEEEEBA....",
    "......ABBEEEEEEEEBBA.....",
    ".......AABBBBBBBBAA......",
    ".........AAAAAAAA........",
]
def sleep_pic():
    pal = dict(COL); pal.update({"A": WHITE, "G": BLACK, "W": WHITE})
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0)); px = img.load()
    for y, row in enumerate(SLEEP):
        assert len(row) == N, (y, len(row))
        for x, ch in enumerate(row):
            if ch in pal:
                px[x, y] = pal[ch] + (255,)
    return img
def sheet(src):
    s = Image.open(os.path.join(SK, src)).convert("RGBA")
    n = s.width // N
    out = Image.new("RGBA", (N * n, N))
    for fi in range(n):
        out.alpha_composite(bear(s.crop((fi * N, 0, fi * N + N, N)), fi), (fi * N, 0))
    return out
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    keep = os.path.join(HERE, "bear_orig")
    if OUT == SK and not os.path.isdir(keep):
        os.makedirs(keep)
        for f in os.listdir(SK):
            if f.startswith("곰돌이"):
                shutil.copy(os.path.join(SK, f), os.path.join(keep, f))
    for f in sorted(os.listdir(SK)):
        if f.startswith("토끼") and f.endswith(".png") and f != "토끼_sleep.png":
            sheet(f).save(os.path.join(OUT, "곰돌이" + f[2:]))
            print("made", "곰돌이" + f[2:])
    # asleep lying on its belly, chin on its paws (picked 2026-12-16 over the round ball, SLEEP above, and lying on its side)
    import importlib.util
    spec = importlib.util.spec_from_file_location("bear_sleep_sian", os.path.join(HERE, "bear_sleep_sian.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    m.belly_soft().save(os.path.join(OUT, "곰돌이_sleep.png"))
    # its own moves: honey pot (when the snack is honey), belly pat (full up), stretch-and-yawn
    spec = importlib.util.spec_from_file_location("bear_moves_sian", os.path.join(HERE, "bear_moves_sian.py"))
    mv = importlib.util.module_from_spec(spec); argv, sys.argv = sys.argv, sys.argv[:1] + [os.path.join(HERE, "out")]
    spec.loader.exec_module(mv); sys.argv = argv
    for name, sheet_img in mv.act_sheets().items():
        sheet_img.save(os.path.join(OUT, "곰돌이_" + name + ".png")); print("made", "곰돌이_" + name + ".png")  # the first one, edge fixed (the touch-up was liked less)
