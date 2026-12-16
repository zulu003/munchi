"""The frog drawn anew for 뭉치 (2026-12-16), no asset underneath: three body shapes to pick from.
    python frog_new_sian.py <picture file>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
N = 25
PAL = {"A": (255, 255, 255), "B": (38, 70, 40), "D": (122, 198, 92), "E": (86, 158, 74), "C": (176, 228, 124),
       "H": (238, 242, 176), "P": (246, 150, 140), "W": (255, 255, 255), "G": (0, 0, 0), "R": (200, 70, 80)}
def ell(cx, cy, rx, ry):
    return {(x, y) for y in range(N) for x in range(N) if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1}
def build(body, fills, face, shade_from):
    """body: the cells; fills: [(cells, letter)] painted inside; face: {(x, y): letter} last"""
    g = [["."] * N for _ in range(N)]
    for x, y in body:
        g[y][x] = "E" if y >= shade_from(x) else "D"
    for cells, ch in fills:
        for x, y in cells:
            if (x, y) in body:
                g[y][x] = ch
    for x, y in body:
        if any((x + a, y + b) not in body for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            g[y][x] = "B"
    for y in range(N):
        for x in range(N):
            if g[y][x] == "." and any((x + a, y + b) in body for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                g[y][x] = "A"
    for (x, y), ch in face.items():
        g[y][x] = ch
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0)); px = img.load()
    for y in range(N):
        for x in range(N):
            if g[y][x] in PAL:
                px[x, y] = PAL[g[y][x]] + (255,)
    return img
def eye(cx, cy, r, pupil):
    """a round white eye with a rim, the pupil looking right, a shine"""
    f = {}
    for x, y in ell(cx, cy, r, r):
        f[(x, y)] = "W"
    for x, y in ell(cx, cy, r + 1, r + 1) - ell(cx, cy, r, r):
        f[(x, y)] = "B"
    for x, y in pupil:
        f[(x, y)] = "G"
    return f
def smile(x0, x1, y):
    f = {(x, y): "B" for x in range(x0 + 1, x1)}
    f[(x0, y - 1)] = f[(x1, y - 1)] = "B"
    return f
def round_frog():
    """가. 동글이: a round body, two eyes up on top"""
    body = ell(12.5, 18.0, 9.6, 5.6) | ell(8.5, 12.0, 3.6, 3.4) | ell(16.5, 12.0, 3.6, 3.4) | ell(12.5, 14, 7, 3)
    body |= ell(5.0, 22.6, 2.6, 1.4) | ell(19.0, 22.6, 2.6, 1.4)
    fills = [(ell(13.0, 20.0, 5.4, 2.6), "H"), ({(6, 13), (7, 12), (15, 12), (14, 13)}, "C")]
    face = {}
    face.update(eye(8.5, 11.5, 1.6, {(9, 11), (10, 11), (9, 12), (10, 12)}))
    face.update(eye(16.5, 11.5, 1.6, {(17, 11), (18, 11), (17, 12), (18, 12)}))
    face.update({(9, 11): "W", (17, 11): "W"})
    face.update(smile(10, 17, 16)); face.update({(7, 15): "P", (8, 15): "P", (18, 15): "P", (19, 15): "P"})
    return build(body, fills, face, lambda x: 22)
def flat_frog():
    """나. 납작이: wide and low, sitting with its legs out"""
    body = ell(12.5, 19.5, 11.2, 4.2) | ell(7.0, 14.5, 3.2, 3.0) | ell(17.5, 14.5, 3.2, 3.0) | ell(12.5, 17, 8, 3)
    fills = [(ell(13.0, 21.0, 6.0, 2.0), "H"), ({(5, 14), (6, 13), (16, 13), (15, 14)}, "C")]
    face = {}
    face.update(eye(7.0, 14.0, 1.6, {(8, 14), (8, 15), (7, 15)}))
    face.update(eye(17.5, 14.0, 1.6, {(18, 14), (18, 15), (17, 15)}))
    face.update(smile(9, 17, 18)); face.update({(6, 17): "P", (19, 17): "P"})
    for x in (2, 3, 21, 22):  # toes
        face[(x, 23)] = "B"
    return build(body, fills, face, lambda x: 22)
def bigeye_frog():
    """다. 왕눈이: a smaller body under two big eyes"""
    body = ell(12.5, 18.8, 8.2, 5.0) | ell(8.0, 11.0, 4.2, 4.0) | ell(17.0, 11.0, 4.2, 4.0) | ell(12.5, 14, 7.6, 3)
    body |= ell(6.0, 23.0, 2.4, 1.2) | ell(18.5, 23.0, 2.4, 1.2)
    fills = [(ell(12.8, 20.4, 4.6, 2.4), "H")]
    face = {}
    face.update(eye(8.0, 11.0, 2.4, {(9, 10), (10, 10), (9, 11), (10, 11), (9, 12), (10, 12)}))
    face.update(eye(17.0, 11.0, 2.4, {(18, 10), (19, 10), (18, 11), (19, 11), (18, 12), (19, 12)}))
    face.update({(9, 10): "W", (18, 10): "W"})
    face.update({(11, 16): "B", (12, 17): "B", (13, 17): "B", (14, 16): "B"})  # a small ‿ smile
    face.update({(6, 15): "P", (7, 15): "P", (18, 15): "P", (19, 15): "P"})
    return build(body, fills, face, lambda x: 22)
if __name__ == "__main__":
    out = sys.argv[1]
    old = Image.open(os.path.expanduser("~/.claude/pixel-pet/skins/개구리.png")).convert("RGBA").crop((0, 0, 24, 24))
    pics = [("지금 (에셋)", old), ("가. 동글이", round_frog()), ("나. 납작이", flat_frog()), ("다. 왕눈이", bigeye_frog())]
    S = 200
    f = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 17)
    sheet = Image.new("RGBA", (len(pics) * (S + 20) + 20, S + 50), (255, 248, 236, 255)); d = ImageDraw.Draw(sheet)
    for i, (t, p) in enumerate(pics):
        sheet.alpha_composite(p.resize((S * p.width // N, S * p.height // N), Image.NEAREST), (20 + i * (S + 20), 40))
        d.text((24 + i * (S + 20), 10), t, fill=(60, 90, 50), font=f)
    sheet.save(out)

# ----- second try (2026-12-16, the first three were "역대급 개밤티"): dotted by hand in the friends' own style:
# dark outline, small black eyes with a shine, cheeks, the eyes up in two round bumps on its head, a soft grin,
# a pale belly, bent back legs at the sides
HAND = [
    ".........................",
    ".........................",
    ".........................",
    ".........................",
    ".........................",
    ".........................",
    ".........................",
    ".........AAAA...AAAA.....",
    "........ABBBBA.ABBBBA....",
    ".......ABCCDDBABCCDDBA...",
    "......ABCDDDDDBDDDDDDBA..",
    ".....ABDDDDGGDDDDDGGDDBA.",
    ".....ABDDDDGWDDDDDGWDDBA.",
    ".....ABDDPPDDDDDDDDDPPBA.",
    ".....ABDDDDDDBDDDDDBDDBA.",
    ".....ABEDDDDDDBBBBBDDDBA.",
    "....ABEDDDDDDDHHHHHHDDBA.",
    "...ABEDDDDDDHHHHHHHHDDBA.",
    "...ABEEDDDDDHHHHHHHHDDBA.",
    "..ABEEEDDDDDHHHHHHHHDDBA.",
    "..ABEEBDDDDDDHHHHHHDDDBA.",
    "..ABEEEBDDDDDDDDDDDDDEBA.",
    "...ABEEEEBBBBBBBBBEEEEBA.",
    "....ABBBBAAAAAAAAABBBBA..",
    ".....AAAA.........AAAA...",
]
HAND_V1 = None  # (the first hand try had the belly and legs to the left: face right, body left)
def hand_frog(grid=HAND):
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0)); px = img.load()
    for y, row in enumerate(grid):
        assert len(row) == N, (y, len(row))
        for x, ch in enumerate(row):
            if ch in PAL:
                px[x, y] = PAL[ch] + (255,)
    return img

# third hand try (2026-12-16; touched up: eyes off the bump rims, a smaller grin between them): squat and wide like a frog sits, the two eyes inside their own round bumps
HAND3 = [
    ".........................",
    ".........................",
    ".........................",
    ".........................",
    ".........................",
    ".........................",
    ".........................",
    ".........................",
    ".........................",
    ".......AAAAA..AAAAA......",
    "......ABBBBBAABBBBBA.....",
    ".....ABCCDDDBBCCDDDBA....",
    ".....ABCDGGDBBCDGGDBA....",
    "....ABCDDGGDDDDDGGDDBA...",
    "...ABDDDDGWDDDDDGWDDDBA..",
    "..ABDDDPPDDBDDDBDDPPDDBA.",
    "..ABDDDDDDDDBBBDDDDDDDBA.",
    "..ABEDDDDDDHHHHHHDDDDDBA.",
    ".ABEEDDDDDHHHHHHHHDDDDDBA",
    ".ABEEDDDDDHHHHHHHHDDDDDBA",
    ".ABEEEDDDDDHHHHHHDDDDDEBA",
    ".ABEEBDDDDDDDDDDDDDBEEBA.",
    ".ABEEEBEEDDDDDDDEEBEEEBA.",
    "..ABBBBBBBBBBBBBBBBBBBA..",
    "...AAAAAAAAAAAAAAAAAAA...",
]

# small and compact (2026-12-16, "작고 컴팩트했으면"): about the old frog's size, the same bumps-and-eyes face
SMALL = ["." * 25] * 12 + [
    ".......AAAA...AAAA.......",
    "......ABBBBA.ABBBBA......",
    ".....ABCDDDBABCDDDBA.....",
    "....ABDDGGDDBDDGGDDBA....",
    "....ABDDGWDDDDDGWDDBA....",
    "...ABDPPDDBDDBDDDPPDBA...",
    "...ABDDDDDDBBDDDDDDDBA...",
    "..ABEDDDDHHHHHHDDDDDBA...",
    "..ABEEDDHHHHHHHHDDDDBA...",
    "..ABEEBDDHHHHHHDDBEEBA...",
    "..ABEEEBDDDDDDDDBEEEBA...",
    "...ABBBBBBBBBBBBBBBBA....",
    "....AAAAAAAAAAAAAAAA.....",
]

# small, turned three-quarters to the right like the bunny and the bear (2026-12-16, "너무 2D"): the far eye bump
# smaller and further back, the near eye close to the front, the back and back leg out behind, shade on the far side
TURNED = ["." * 25] * 12 + [
    "..........AAA...AAAA.....",
    ".........ABBBA.ABBBBA....",
    "....AAAAABCDDBABCDDDBA...",
    "...ABBBBBDDGGDBDDDGGDBA..",
    "..ABCCDDDDDGWDDDDDGWDDBA.",
    "..ABCDDDDPPDDDDBDDBDPPBA.",
    ".ABEDDDDDDDDDDDDBBDDDDBA.",
    ".ABEDDDDDDDDDDHHHHHHDDBA.",
    ".ABEEDDDDDDDDHHHHHHHHDBA.",
    ".ABEEBDDDDDDDDHHHHHHDDBA.",
    ".ABEEEBDDDDDDDDDDBEEDBA..",
    "..ABBBBBBBBBBBBBBBBBBA...",
    "...AAAAAAAAAAAAAAAAAA....",
]

# turned, but shorter in the back and a little taller: compact again
TURNED2 = ["." * 25] * 11 + [
    "..........AAA...AAAA.....",
    ".........ABBBA.ABBBBA....",
    "......AAABCDDBABCDDDBA...",
    ".....ABBBDDGGDBDDDGGDBA..",
    "....ABCDDDDGWDDDDDGWDDBA.",
    "....ABCDDPPDDDDBDDBDPPBA.",
    "...ABEDDDDDDDDDDBBDDDDBA.",
    "...ABEDDDDDDDDHHHHHHDDBA.",
    "...ABEEDDDDDDHHHHHHHHDBA.",
    "..ABEEEDDDDDDHHHHHHHHDBA.",
    "..ABEEBDDDDDDDHHHHHHDDBA.",
    "..ABEEEBDDDDDDDDDBEEDBA..",
    "...ABBBBBBBBBBBBBBBBBA...",
    "....AAAAAAAAAAAAAAAAA....",
]
