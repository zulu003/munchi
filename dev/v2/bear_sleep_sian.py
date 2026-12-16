"""Drafts for the new bear's sleep picture (2026-12-16): lying on its belly, and lying on its side.
Shapes are ellipses, then outlined like the other pictures."""
import os, sys
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
g0 = {"__file__": os.path.join(HERE, "bear_bunny_sian.py"), "__name__": "bear"}
_argv, sys.argv = sys.argv, sys.argv[:1]
exec(open(os.path.join(HERE, "bear_bunny_sian.py"), encoding="utf-8").read().split("if __name__")[0], g0)
sys.argv = _argv
N, COL = 25, g0["COLS"]["꿀빛"]
def ell(cx, cy, rx, ry):
    return {(x, y) for y in range(N) for x in range(N) if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1}
def build(parts, shade_below, face):
    m = set().union(*[p for p, _ in parts])
    g = [["."] * N for _ in range(N)]
    for x, y in m:
        g[y][x] = "D"
    for p, ch in parts:  # filled parts painted after (ear pink, belly cream)
        if ch != "D":
            for x, y in p:
                g[y][x] = ch
    for x, y in m:
        if y >= shade_below(x) and g[y][x] == "D":
            g[y][x] = "E"
    for x, y in m:  # outline: any body cell next to outside
        if any((x + a, y + b) not in m for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            g[y][x] = "B"
    for y in range(N):  # white edge around
        for x in range(N):
            if g[y][x] == "." and any(0 <= x + a < N and 0 <= y + b < N and (x + a, y + b) in m for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                g[y][x] = "A"
    for (x, y), ch in face.items():
        g[y][x] = ch
    pal = dict(COL); pal.update({"A": (255, 255, 255), "G": (0, 0, 0)})
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0)); px = img.load()
    for y in range(N):
        for x in range(N):
            if g[y][x] in pal:
                px[x, y] = pal[g[y][x]] + (255,)
    return img
def eyes_shut(x0, y):
    """shut: a flat line of three dots"""
    return {(x0, y + 1): "G", (x0 + 1, y + 1): "G", (x0 + 2, y + 1): "G"}
def snout(nx, ny):
    f = {(nx + i, ny): "H" for i in (-2, 1)}
    f.update({(nx + i, ny + 1): "H" for i in range(-2, 2)})
    f[(nx - 1, ny)] = f[(nx, ny)] = "N"
    return f
def belly():
    """lying on its belly, chin on its front paws, facing right"""
    parts = [(ell(9.0, 19.0, 6.8, 4.9), "D"), (ell(17.0, 17.0, 6.2, 5.6), "D"),
             (ell(12.8, 12.2, 2.0, 2.0), "D"), (ell(21.2, 12.2, 2.0, 2.0), "D"),
             (ell(12.8, 12.2, 0.8, 0.8), "I"), (ell(21.2, 12.2, 0.8, 0.8), "I"),
             (ell(14.0, 22.2, 2.4, 1.3), "D"), (ell(20.0, 22.2, 2.4, 1.3), "D"),
             (ell(2.4, 18.0, 1.3, 1.3), "D")]
    face = eyes_shut(12, 17); face.update(eyes_shut(19, 17))
    face.update(snout(17, 19)); face.update({(12, 19): "P", (22, 19): "P"})
    face.update({(6, 16): "C", (7, 16): "C", (5, 17): "C"})
    return build(parts, lambda x: 22 if x < 12 else 24, face)
def side():
    """lying on its side, back to the top, cream tummy showing, feet out to the right"""
    parts = [(ell(14.0, 18.6, 8.0, 5.2), "D"), (ell(6.8, 17.6, 5.8, 5.4), "D"),
             (ell(3.4, 12.8, 2.0, 2.0), "D"), (ell(3.4, 12.8, 0.8, 0.8), "I"),
             (ell(22.2, 20.6, 1.8, 1.6), "D"), (ell(21.0, 16.4, 1.8, 1.4), "D"),
             (ell(15.0, 21.0, 5.2, 1.8), "H")]
    face = eyes_shut(3, 17); face.update(eyes_shut(8, 17))
    face.update(snout(7, 19)); face.update({(3, 19): "P", (11, 19): "P"})
    face.update({(13, 15): "C", (14, 15): "C", (12, 16): "C"})
    return build(parts, lambda x: 24, face)
if __name__ == "__main__":
    out = sys.argv[1]  # a picture file (bear_bunny_sian makes OUT a folder, so it is read after)
    old = Image.open(os.path.expanduser("~/.claude/pixel-pet/skins/곰돌이_sleep.png")).convert("RGBA")
    pics = [("지금 (공)", old), ("가: 엎드려 자기", belly()), ("나: 옆으로 누워 자기", side())]
    S = 200
    sheet = Image.new("RGBA", (len(pics) * (S + 20) + 20, S + 50), (255, 248, 236, 255)); d = ImageDraw.Draw(sheet)
    from PIL import ImageFont
    f = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 16)
    for i, (t, p) in enumerate(pics):
        sheet.alpha_composite(p.resize((S, S), Image.NEAREST), (20 + i * (S + 20), 40)); d.text((24 + i * (S + 20), 10), t, fill=(110, 70, 40), font=f)
    sheet.save(out)

# the belly sleep, touched up by hand (2026-12-16): round ears standing apart, head drawn in front of the body,
# two front paws under the chin with cream toes, shade along the bottom, a white edge all round
BELLY = [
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
    "............AAA....AAA...",
    "...........ABBBA..ABBBA..",
    "..........ABIIDBBBBDIIBA.",
    ".....AAAAAABCCDDDDDDDDBA.",
    "....ABBBBBBDDDDDDDDDDDDBA",
    "...ABCCDDDBDDDDDDDDDDDDBA",
    "..ABCDDDDDBDGGGDDDDGGGDBA",
    ".ABDDDDDDDBDPDDHNNHDDPDBA",
    ".ABDDDDDDDBDDDDHHHHDDDDBA",
    ".ABDDDDDDDDDDDDDDDDDDDDBA",
    ".ABDDDDDDDDBBDDBBBBDDBBBA",
    "..ABEEEEEEEEBHHBEEBHHBBA.",
    "...ABBBBBBBBBBBBBBBBBBBA.",
    "....AAAAAAAAAAAAAAAAAAA..",
    ".........................",
]
def belly_dots():
    pal = dict(COL); pal.update({"A": (255, 255, 255), "G": (0, 0, 0)})
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0)); px = img.load()
    for y, row in enumerate(BELLY):
        assert len(row) == N, (y, len(row))
        for x, ch in enumerate(row):
            if ch in pal:
                px[x, y] = pal[ch] + (255,)
    return img

def belly_soft():
    """the first belly sleep the person liked (the hand touch-up above came out worse), kept as it is but for two
    small things: the right cheek no longer covers the outline, and it sits one dot left so the white edge is whole"""
    img = belly()
    px = img.load()
    if px[22, 19][:3] == COL["P"]:  # the cheek on the outline: outline back, cheek one in
        px[22, 19] = COL["B"] + (255,); px[21, 19] = COL["P"] + (255,)
    out = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    out.alpha_composite(img.crop((1, 0, N, N)), (0, 0))
    o = out.load()
    for y in range(N):  # white edge down the right where it touched the side
        for x in range(N - 1):
            if o[x, y][3] and o[x, y][:3] == COL["B"] and o[x + 1, y][3] == 0:
                o[x + 1, y] = (255, 255, 255, 255)
    return out
