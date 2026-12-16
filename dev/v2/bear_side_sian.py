"""The new bear's side view (3/4, facing right; flipped for walking left): three ways to place the eyes and snout.
python bear_side_sian.py <out>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
N = 23
PAL = {"A": (255, 255, 255), "B": (66, 36, 22), "D": (176, 112, 74), "C": (206, 150, 108), "E": (140, 86, 56),
       "H": (238, 202, 162), "I": (228, 150, 130), "G": (0, 0, 0), "W": (255, 255, 255), "N": (52, 30, 20), "P": (242, 146, 150)}
TOP = [
    ".......................",
    ".......................",
    ".......................",
    ".....AAA.......AAA.....",
    "....ABBBA.....ABBBA....",
    "...ABEIDBA...ABDIDBA...",
    "...ABEDDBBBBBBBDDDDBA..",
    "..ABECCCDDDDDDDDDDDDBA.",
    "..ABEDCDDDDDDDDDDDDDBA.",
]
BODY = [
    "....ABEEDDDDDDDDEBBA...",
    "...ABEDDDHHHHHDDDDDBA..",
    "..ABEDDDBHHHHHHBDDDBA..",
    "..ABEEDDDHHHHHDDDDDBA..",
    "...ABEEEDDDDDDDDEEBA...",
    "...AAABEEBBBBBBEEBA....",
    ".....ABBBAAAAAABBBA....",
    "......AAA......AAA.....",
]
SNOUT = [  # rows 12-14: a round snout poking out in front
    "..ABE" + "D" * 11 + "HHHH" + "NBA",
    "..ABEE" + "D" * 11 + "HHH" + "BBA",
    "..AABEE" + "D" * 12 + "BAA.",
]
PLAIN_CHIN = "..AABEE" + "D" * 12 + "BA.."
FACES = {
    "나1. 지금 그대로": [
        "..ABE" + "D" * 15 + "BA.",
        "..ABE" + "D" * 7 + "GG" + "DDD" + "GG" + "D" + "BA.",
        "..ABE" + "D" * 7 + "GW" + "DDD" + "GW" + "D" + "BA.",
        "..ABEDDDPPDDGGHNHGGDBA.",
        "..ABEE" + "D" * 8 + "HBH" + "DDD" + "BA.",
        PLAIN_CHIN,
    ],
    "나2. 앞쪽으로 살짝": [  # eyes and snout one step toward the front, like the cat
        "..ABE" + "D" * 15 + "BA.",
        "..ABE" + "D" * 8 + "GG" + "DDD" + "GG" + "BA.",
        "..ABE" + "D" * 8 + "GW" + "DDD" + "GW" + "BA.",
        "..ABEDDDDPPDDGGHNHGGBA.",
        "..ABEE" + "D" * 9 + "HBH" + "DD" + "BA.",
        PLAIN_CHIN,
    ],
    "나3. 큰 눈": [  # taller shiny eyes, a tiny snout tucked under them
        "..ABE" + "D" * 7 + "GG" + "DDD" + "GG" + "D" + "BA.",
        "..ABE" + "D" * 7 + "GW" + "DDD" + "GW" + "D" + "BA.",
        "..ABE" + "D" * 7 + "GG" + "DDD" + "GG" + "D" + "BA.",
        "..ABEDDDPPDDDHHNHHDDBA.",
        "..ABEE" + "D" * 8 + "HBH" + "DDD" + "BA.",
        PLAIN_CHIN,
    ],
}
def grid(face):
    rows = TOP + FACES[face] + BODY
    assert len(rows) == N and all(len(r) == N for r in rows), [(i, len(r)) for i, r in enumerate(rows)]
    return rows
def make(face, mood="idle", step=0):
    g = [list(r) for r in grid(face)]
    if mood == "happy":
        eyes = [(x, y) for y in range(N) for x in range(N) if g[y][x] in "GW"]
        for x, y in eyes:
            g[y][x] = "D"
        groups = {}
        for x, y in eyes:
            groups.setdefault(x // 3, []).append((x, y))
        for cells in groups.values():
            x0 = min(x for x, _ in cells); x1 = max(x for x, _ in cells); y0 = min(y for _, y in cells)
            for x, y in ((x0 - 1, y0 + 1), (x0, y0), (x1, y0), (x1 + 1, y0 + 1)):
                if g[y][x] == "D":
                    g[y][x] = "B"
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0)); px = img.load()
    for y in range(N):
        for x in range(N):
            if g[y][x] in PAL:
                px[x, y] = PAL[g[y][x]] + (255,)
    if step % 2:
        s = Image.new("RGBA", (N, N), (0, 0, 0, 0)); s.alpha_composite(img.crop((0, 0, N, N - 1)), (0, 1)); img = s
    return img
if __name__ == "__main__":
    Z = 8
    font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 22)
    small = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 16)
    W, H2 = 400, 300
    cat = Image.open(os.path.expanduser("~/.claude/pixel-pet/skins/고양이.png")).convert("RGBA")
    frames = []
    for t in range(32):
        im = Image.new("RGB", (W * 3, H2), (214, 228, 238)); d = ImageDraw.Draw(im)
        d.rectangle((0, H2 - 40, W * 3, H2), fill=(60, 66, 78))
        right = (t // 8) % 2 == 0  # walks right, then left (flipped), to show both sides
        for i, face in enumerate(FACES):
            if i:
                d.line((W * i, 0, W * i, H2 - 40), fill=(180, 196, 210), width=3)
            d.text((W * i + 16, 12), face, font=font, fill=(32, 32, 40))
            d.text((W * i + 16, 44), "→ 오른쪽" if right else "← 왼쪽 (뒤집기)", font=small, fill=(90, 100, 120))
            pic = make(face, "happy" if t % 16 >= 12 else "idle", (t // 2) % 4)
            if not right:
                pic = pic.transpose(Image.FLIP_LEFT_RIGHT)
            big = pic.resize((N * Z, N * Z), Image.NEAREST)
            walk = (t % 8) * 6 if right else 42 - (t % 8) * 6
            im.paste(big, (W * i + W // 2 - N * Z // 2 - 20 + walk, H2 - 40 - N * Z), big)
        frames.append(im)
    frames[0].save(os.path.join(OUT, "새곰-옆모습.gif"), save_all=True, append_images=frames[1:], duration=150, loop=0)
    # still: each face right and left, next to the cat for scale
    still = Image.new("RGB", (W * 3 + 220, 220), (214, 228, 238))
    still.paste(cat.crop((0, 0, 23, 23)).resize((23 * 8, 23 * 8), Image.NEAREST), (10, 18), cat.crop((0, 0, 23, 23)).resize((23 * 8, 23 * 8), Image.NEAREST))
    x = 220
    for face in FACES:
        for flip in (False, True):
            pic = make(face)
            if flip:
                pic = pic.transpose(Image.FLIP_LEFT_RIGHT)
            big = pic.resize((N * 8, N * 8), Image.NEAREST)
            still.paste(big, (x, 18), big); x += N * 8 + 4
        x += 24
    still.save(os.path.join(OUT, "새곰-옆모습-장면.png"))
    print("saved")
