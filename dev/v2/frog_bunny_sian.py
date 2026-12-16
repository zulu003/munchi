"""The frog drawn anew on the friends' own skeleton (2026-12-16), the way the new bear came out well: the bunny's
faces and steps underneath, two round eye bumps on top instead of ears, a green coat, a soft grin, a pale belly,
the bent back leg where the bear has its tail.
    python frog_bunny_sian.py <picture file>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
_argv, sys.argv = sys.argv, sys.argv[:1]
mb = {"__file__": os.path.join(HERE, "make_bear_skins.py"), "__name__": "mb"}
exec(open(os.path.join(HERE, "make_bear_skins.py"), encoding="utf-8").read().split('if __name__ == "__main__":')[0], mb)
sys.argv = _argv
N, cells, offset, BODY = mb["N"], mb["cells"], mb["offset"], mb["BODY"]
NOSE = mb["NOSE"]
COLS = {
    "풀빛": {"B": (40, 72, 38), "D": (124, 198, 92), "E": (88, 160, 72), "C": (178, 228, 128), "H": (236, 242, 180),
             "P": (246, 150, 140), "R": (200, 70, 80)},
    "연두": {"B": (52, 80, 30), "D": (164, 214, 84), "E": (120, 176, 64), "C": (206, 238, 140), "H": (246, 244, 196),
             "P": (246, 150, 140), "R": (200, 70, 80)},
    "초록": {"B": (24, 60, 40), "D": (78, 168, 98), "E": (52, 128, 76), "C": (128, 206, 136), "H": (226, 240, 190),
             "P": (240, 140, 140), "R": (200, 70, 80)},
}
TOP = [  # rows 0-10: a low head (two rows lower than the bunny's), two round eye bumps rising over the eyes
    ".........................",
    ".........................",
    ".........................",
    ".........................",
    ".........................",
    ".........................",
    "...........AAAA..AAAA....",
    "..........ABBBBAABBBBA...",
    ".........ABCCDDBBCCDDBA..",
    "....AAAAAABDDDDDDDDDDBA..",
    "...ABBBBBBDDDDDDDDDDDBA..",
]
def frog(frame, fi, cols):
    g = cells(frame)
    dx, dy = offset(fi)
    for y in range(0, 11 + dy):
        g[y] = ["."] * N
    for y, row in enumerate(TOP):
        for x, ch in enumerate(row):
            if 0 <= x + dx < N and 0 <= y + dy < N and (ch != "." or y < 10):
                g[y + dy][x + dx] = ch
    for y, row in enumerate(BODY):
        g[min(16 + dy + y, N - 1)] = list(row)
    if fi % 2 == 1:
        g[N - 1] = list("....ABBBBA......ABBA.....") if fi % 4 == 1 else list(".....ABBA.......ABBBBA...")
    nx, ny = 16 + dx, 14 + dy
    if g[ny][nx] == NOSE:  # no nose: a frog
        g[ny][nx] = "D"
    def paint(cs, ch):
        for x, y in cs:
            if g[y][x] in ("D", "E", "C") or isinstance(g[y][x], tuple):
                g[y][x] = ch
    # a soft wide grin: ends up, the line just under
    if not any(isinstance(g[ny + k][x], tuple) for k in (0, 1) for x in range(nx - 3, nx + 3)):
        paint([(nx - 3, ny), (nx + 2, ny)] + [(nx + i, ny + 1) for i in range(-2, 2)], "B")
    paint([(11 + dx, 14 + dy), (20 + dx, 14 + dy)], "P")
    for x in (nx - 7, nx + 2):  # front feet marks
        if g[ny + 5][x] in ("D", "H"):
            g[ny + 5][x] = "E"
            if g[ny + 4][x] in ("D", "H"):
                g[ny + 4][x] = "E"
    paint([(nx + i, ny + 4) for i in range(-4, 0)] + [(nx + i, ny + 5) for i in range(-5, 1)]
          + [(nx + i, ny + 6) for i in range(-4, 0)], "H")
    if all(ch == "." for ch in g[0]):
        g = g[1:] + [["A" if ch == "B" else "." for ch in g[-1]]]
    pal = dict(cols); pal.update({"A": (255, 255, 255), "G": (0, 0, 0), "W": (255, 255, 255)})
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0)); px = img.load()
    for y in range(N):
        for x in range(N):
            ch = g[y][x]
            if isinstance(ch, tuple):
                px[x, y] = ch + (255,)
            elif ch in pal:
                px[x, y] = pal[ch] + (255,)
    return img
SK = os.path.expanduser("~/.claude/pixel-pet/skins")
def frame_of(name, fi=0):
    s = Image.open(os.path.join(SK, name)).convert("RGBA")
    return s.crop((fi * N, 0, fi * N + N, N))
if __name__ == "__main__":
    out = sys.argv[1]
    f = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 17)
    pics = [(k, frog(frame_of("토끼.png"), 0, c)) for k, c in COLS.items()]
    pics.append(("풀빛 (웃음)", frog(frame_of("토끼_happy.png"), 0, COLS["풀빛"])))
    for nm in ("토끼.png", "곰돌이.png"):
        pics.append((nm[:-4], frame_of(nm)))
    Z = 8; W = N * Z + 20
    s = Image.new("RGBA", (len(pics) * W + 20, N * Z + 50), (255, 248, 236, 255)); d = ImageDraw.Draw(s)
    for i, (t, p) in enumerate(pics):
        s.alpha_composite(p.resize((N * Z, N * Z), Image.NEAREST), (20 + i * W, 40)); d.text((24 + i * W, 10), t, fill=(60, 90, 50), font=f)
    s.save(out)
