"""The new bear on the bunny's bones (the bunny everyone likes): same body, eyes and light; round bear ears, brown fur,
a cream patch round the nose and on the tummy. python bear_bunny_sian.py <out>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
SK = os.path.expanduser("~/.claude/pixel-pet/skins")
bunny = Image.open(os.path.join(SK, "토끼.png")).convert("RGBA")
N = 25
OUTLINE, FUR, SHADE, PINK, BLACK = (74, 51, 70), (247, 241, 238), (210, 194, 206), (244, 163, 188), (0, 0, 0)
COLS = {
    "갈색": {"B": (70, 40, 26), "D": (178, 116, 78), "E": (142, 88, 58), "C": (208, 152, 110), "H": (240, 208, 170),
             "I": (232, 156, 140), "N": (60, 34, 24), "P": (244, 150, 154)},
    "꿀빛": {"B": (96, 56, 24), "D": (222, 160, 78), "E": (186, 122, 52), "C": (244, 196, 118), "H": (252, 232, 188),
             "I": (246, 180, 146), "N": (80, 44, 22), "P": (246, 140, 126)},
    "초코": {"B": (50, 30, 22), "D": (124, 80, 58), "E": (94, 58, 42), "C": (156, 106, 80), "H": (226, 192, 158),
             "I": (216, 146, 132), "N": (40, 22, 16), "P": (234, 132, 142)},
}
def letters(frame):
    """The bunny picture as letters: B outline, D fur, E shade, C highlight, G eye, W shine, A white edge."""
    px = frame.load(); g = [["."] * N for _ in range(N)]
    for y in range(N):
        for x in range(N):
            c = px[x, y]
            if c[3] == 0:
                continue
            rgb = c[:3]
            if rgb == OUTLINE: g[y][x] = "B"
            elif rgb == FUR: g[y][x] = "D"
            elif rgb == SHADE: g[y][x] = "E"
            elif rgb == BLACK: g[y][x] = "G"
            elif rgb == PINK: g[y][x] = "N"
            elif rgb == (255, 255, 255): g[y][x] = "A"
            else: g[y][x] = "D"
    # white inside the outline = highlight or eye shine
    for y in range(N):
        for x in range(N):
            if g[y][x] == "A" and 0 < x < N - 1 and g[y][x - 1] not in ".A" and g[y][x + 1] not in ".A":
                g[y][x] = "W" if "G" in (g[y][x - 1], g[y - 1][x]) else "C"
    return g
EARS = [  # rows 0-8: round bear ears (2x2 pink inside) instead of long bunny ones
    ".........................",
    ".........................",
    ".........................",
    ".........................",
    ".....AAAA....AAAA........",
    "....ABBBBA..ABBBBA.......",
    "...ABIIDDBAABDIIDBA......",
    "...ABIIDDBBBBDIIDDBA.....",
    "...ABEDDCCDDDDDDDDDDBA...",
]
# A bear's own body under the head: no neck, one chunky lump wider at the bottom, a round tail at the back,
# thick feet. Rows 16-24, drawn for standing; walking lifts one foot.
BODY = [
    "....ABEEDDDDDDDDDDDDBA...",
    "...ABEDDDDDDDDDDDDDDDBA..",
    "..ABEEDDDDDDDDDDDDDDDDBA.",
    "AABEEEDDDDDDDDDDDDDDDDBA.",
    "ABCBEDDDDDDDDDDDDDDDDDBA.",
    "ABDBEEDDDDDDDDDDDDDDDEBA.",
    ".ABBEEEDDDDDDDDDDDDDEEBA.",
    "..ABBEEDDBBBBBBBDDEEBBA..",
    "...ABBBBBA.....ABBBBBA...",
]
BODY_SLIM = [  # one dot slimmer on each side: chubby, not hefty
    "....ABEEDDDDDDDDDDDDBA...",
    "....ABEDDDDDDDDDDDDDBA...",
    "...ABEEDDDDDDDDDDDDDDBA..",
    ".AABEEDDDDDDDDDDDDDDDBA..",
    ".ABCBEDDDDDDDDDDDDDDDBA..",
    ".ABDBEEDDDDDDDDDDDDDEBA..",
    "..ABBEEDDDDDDDDDDDDEEBA..",
    "...ABBEEDBBBBBBBDEEBBA...",
    "....ABBBBA.....ABBBBA....",
]
def make(cols, face="idle", fi=0, body=None):
    g = letters(bunny.crop((fi * N, 0, fi * N + N, N)))
    # where's the face? the bunny's eyes and nose; the ears follow the head as it bobs and leans
    eyes = sorted({(x, y) for y in range(N) for x in range(N) if g[y][x] in "GW"})
    dx = min(x for x, _ in eyes) - 12; dy = min(y for _, y in eyes) - 12
    for y in range(0, 9 + dy):
        g[y] = ["."] * N
    for y, row in enumerate(EARS):
        for x, ch in enumerate(row):
            if 0 <= x + dx < N and 0 <= y + dy < N and (ch != "." or y < 8):
                g[y + dy][x + dx] = ch
    nose = [(x, y) for y in range(N) for x in range(N) if g[y][x] == "N"]
    nx, ny = nose[0] if nose else (16, 14)
    for y, row in enumerate(body or BODY_SLIM):  # picked 2026-12-16: 통통, not 듬직
        g[16 + dy + y if 16 + dy + y < N else N - 1] = list(row)
    if fi % 2 == 1:  # a step: one foot up
        g[N - 1] = list("....ABBBBA......ABBA....." if body else "...ABBBBBA......ABBBA....") if fi % 4 == 1 \
            else list(".....ABBA.......ABBBBA..." if body else "....ABBBA......ABBBBBA...")
    def paint(cells, ch):
        for x, y in cells:
            if g[y][x] in "DEC":
                g[y][x] = ch
    # a round cream snout patch with a 2-dot nose, flat in the face (no snout sticking out)
    paint([(nx + i, ny) for i in (-3, -2, 1, 2)] + [(nx + i, ny + 1) for i in range(-3, 3)]
          + [(nx + i, ny + 2) for i in range(-2, 2)], "H")
    g[ny][nx - 1] = g[ny][nx] = "N"
    # front paws: two soft shadow marks on the tummy
    for x in (nx - 7, nx + 2):
        if g[ny + 5][x] in "DH":
            g[ny + 5][x] = "E"
            g[ny + 4][x] = "E" if g[ny + 4][x] in "DH" else g[ny + 4][x]
    # pink cheeks under both eyes
    ex = min(x for x, _ in eyes); ex2 = max(x for x, _ in eyes); ey = max(y for _, y in eyes)
    paint([(ex - 1, ey + 1), (ex2 + 1, ey + 1)], "P")
    # an oval tummy
    paint([(nx + i, ny + 4) for i in range(-4, 0)] + [(nx + i, ny + 5) for i in range(-5, 1)] + [(nx + i, ny + 6) for i in range(-4, 0)], "H")
    if face == "happy":
        for x, y in eyes:
            g[y][x] = "D"
        for xs in ({x for x, _ in eyes if x < nx}, {x for x, _ in eyes if x > nx}):
            if not xs:
                continue
            x0, x1 = min(xs), max(xs); y0 = min(y for _, y in eyes)
            for x, y in ((x0 - 1, y0 + 1), (x0, y0), (x1, y0), (x1 + 1, y0 + 1)):
                if g[y][x] in "DEC":
                    g[y][x] = "G"  # black arches, like the bunny's smile
    if all(ch == "." for ch in g[0]):  # up one, so the feet get their white edge underneath
        g = g[1:] + [["A" if ch == "B" else "." for ch in g[-1]]]
    pal = dict(cols); pal.update({"A": (255, 255, 255), "G": (0, 0, 0), "W": (255, 255, 255)})
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0)); px = img.load()
    for y in range(N):
        for x in range(N):
            if g[y][x] in pal:
                px[x, y] = pal[g[y][x]] + (255,)
    return img
if __name__ == "__main__":
    Z = 8
    font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 24)
    small = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 16)
    W, H2 = 360, 320
    frames = []
    nf = bunny.width // N
    for t in range(32):
        im = Image.new("RGB", (W * 4, H2), (214, 228, 238)); d = ImageDraw.Draw(im)
        d.rectangle((0, H2 - 40, W * 4, H2), fill=(60, 66, 78))
        right = (t // 8) % 2 == 0
        fi = 1 + (t // 2) % (nf - 1)
        pics = [bunny.crop((fi * N, 0, fi * N + N, N))] + [make(c, "happy" if t % 16 >= 12 else "idle", fi) for c in COLS.values()]
        for i, (pic, name) in enumerate(zip(pics, ["토끼 (뼈대)"] + list(COLS))):
            if i:
                d.line((W * i, 0, W * i, H2 - 40), fill=(180, 196, 210), width=3)
            d.text((W * i + 16, 12), name, font=font, fill=(32, 32, 40))
            d.text((W * i + 16, 46), "→ 오른쪽" if right else "← 왼쪽", font=small, fill=(90, 100, 120))
            if not right:
                pic = pic.transpose(Image.FLIP_LEFT_RIGHT)
            big = pic.resize((N * Z, N * Z), Image.NEAREST)
            walk = (t % 8) * 5 if right else 35 - (t % 8) * 5
            im.paste(big, (W * i + W // 2 - N * Z // 2 - 18 + walk, H2 - 40 - N * Z), big)
        frames.append(im)
    frames[0].save(os.path.join(OUT, "새곰-토끼뼈대.gif"), save_all=True, append_images=frames[1:], duration=150, loop=0)
    still = Image.new("RGB", (W * 4, 230), (214, 228, 238))
    x = 10
    for c in COLS.values():
        for face in ("idle", "happy"):
            big = make(c, face).resize((N * 8, N * 8), Image.NEAREST)
            still.paste(big, (x, 15), big); x += N * 8 + 4
        x += 20
    still.save(os.path.join(OUT, "새곰-토끼뼈대-장면.png"))
    print("saved")
