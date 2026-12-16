"""The new bear, facing front this time: three ways to lay out the face and body. python bear_front_sian.py <out>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
N = 23
PAL = {"A": (255, 255, 255), "B": (66, 36, 22), "D": (176, 112, 74), "C": (206, 150, 108), "E": (140, 86, 56),
       "H": (238, 202, 162), "I": (228, 150, 130), "G": (0, 0, 0), "W": (255, 255, 255), "N": (52, 30, 20), "P": (242, 146, 150)}
ROUND = [  # 가. one round lump, eyes wide apart
    ".......................",
    ".......................",
    ".......................",
    ".....AAA.......AAA.....",
    "....ABBBA.....ABBBA....",
    "...ABIIDBA...ABDIIBA...",
    "...ABEDDBBBBBBBDDEBA...",
    "..ABECCCCDDDDDDDDDEBA..",
    "..ABECDDDDDDDDDDDDEBA..",
    "..ABEDDGGDDDDDGGDDEBA..",
    "..ABEDDGWDDDDDGWDDEBA..",
    "..ABEDPPDDHHHDDPPDEBA..",
    "..ABEDDDDHHNHHDDDDEBA..",
    "..ABEEDDDDHBHDDDDEEBA..",
    "...ABEEDDDDDDDDDEEBA...",
    "...ABEDDDHHHHHDDDEBA...",
    "..ABEDDBHHHHHHHBDDEBA..",
    "..ABEDDDHHHHHHHDDDEBA..",
    "..ABEEDDDHHHHHDDDEEBA..",
    "...ABEEEDDDDDDDEEEBA...",
    "...AABEEBBBBBBBEEBAA...",
    ".....ABBBA...ABBBA.....",
    "......AAA.....AAA......",
]
CHIBI = [  # 나. big round head, little body, big eyes low in the face
    ".......................",
    ".......................",
    "....AAA.........AAA....",
    "...ABBBA.......ABBBA...",
    "..ABIIDBA.....ABDIIBA..",
    "..ABIDDBBBBBBBBBDDIBA..",
    ".ABECCCCCDDDDDDDDDDEBA.",
    ".ABECDDDDDDDDDDDDDDEBA.",
    ".ABEDDDDDDDDDDDDDDDEBA.",
    ".ABEDDGGDDDDDDDGGDDEBA.",
    ".ABEDDGWDDDDDDDGWDDEBA.",
    ".ABEDPGGDDHHHDDGGPDEBA.",
    ".ABEDPPDDHHNHHDDPPDEBA.",
    ".ABEEDDDDHHBHHDDDDEEBA.",
    "..ABEEDDDDDDDDDDDEEBA..",
    "...AABBEEEEEEEEEBBAA...",
    ".....ABEDHHHHHDEBA.....",
    "....ABEDBHHHHHBDEBA....",
    "....ABEDDHHHHHDDEBA....",
    "....ABEEDDDDDDDEEBA....",
    ".....ABBBAAAAABBBA.....",
    "......AAA.....AAA......",
    ".......................",
]
SOFT = [r for r in ROUND]  # 다. same lump, eyes closer together and lower: a gentle face
SOFT[9] = "..ABEDDDDDDDDDDDDDEBA.."
SOFT[10] = "..ABEDDDGGDDDGGDDDEBA.."
SOFT[11] = "..ABEDPPGWDDDGWPPDEBA.."
SOFT[12] = "..ABEDDDDDHNHDDDDDEBA.."
SOFT[13] = "..ABEEDDDDHBHDDDDEEBA.."
LAYOUTS = {"가. 정면 동글": ROUND, "나. 머리 큰 꼬마": CHIBI, "다. 순한 눈": SOFT}
def make(grid, face="idle", step=0):
    g = [list(r.ljust(N, ".")) for r in grid]
    if face == "happy":
        eyes = [(x, y) for y in range(N) for x in range(N) if g[y][x] in "GW"]
        for x, y in eyes:
            g[y][x] = "D"
        groups = {}
        for x, y in eyes:
            groups.setdefault(x // 6, []).append((x, y))
        for cells in groups.values():
            x0 = min(x for x, _ in cells); x1 = max(x for x, _ in cells); y0 = min(y for _, y in cells)
            g[y0 + 1][x0 - 1] = "B"; g[y0][x0] = "B"; g[y0][x1] = "B"; g[y0 + 1][x1 + 1] = "B"
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0)); px = img.load()
    for y in range(N):
        for x in range(N):
            if g[y][x] in PAL:
                px[x, y] = PAL[g[y][x]] + (255,)
    if step % 2:
        s = Image.new("RGBA", (N, N), (0, 0, 0, 0)); s.alpha_composite(img.crop((0, 0, N, N - 1)), (0, 1)); img = s
    return img
Z = 8
font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 24)
W, H2 = 330, 300
old = Image.open(os.path.expanduser("~/.claude/pixel-pet/skins/곰돌이.png")).convert("RGBA")
frames = []
for t in range(16):
    im = Image.new("RGB", (W * 4, H2), (214, 228, 238)); d = ImageDraw.Draw(im)
    d.rectangle((0, H2 - 40, W * 4, H2), fill=(60, 66, 78))
    pics = [old.crop(((t // 2 % 5) * 20, 0, (t // 2 % 5) * 20 + 20, 20))]
    pics += [make(gr, "happy" if t >= 12 else "idle", (t // 2) % 4) for gr in LAYOUTS.values()]
    for i, (pic, name) in enumerate(zip(pics, ["지금 곰"] + list(LAYOUTS))):
        if i:
            d.line((W * i, 0, W * i, H2 - 40), fill=(180, 196, 210), width=3)
        d.text((W * i + 20, 14), name, font=font, fill=(32, 32, 40))
        big = pic.resize((pic.width * Z, pic.height * Z), Image.NEAREST)
        im.paste(big, (W * i + W // 2 - big.width // 2, H2 - 40 - big.height), big)
    frames.append(im)
frames[0].save(os.path.join(OUT, "새곰-시안.gif"), save_all=True, append_images=frames[1:], duration=160, loop=0)
still = Image.new("RGB", (W * 4, 210), (214, 228, 238))
x = 10
for gr in LAYOUTS.values():
    for face in ("idle", "happy"):
        big = make(gr, face).resize((N * 8, N * 8), Image.NEAREST)
        still.paste(big, (x, 12), big); x += N * 8 + 6
    x += 24
still.save(os.path.join(OUT, "새곰-시안-장면.png"))
print("saved")
